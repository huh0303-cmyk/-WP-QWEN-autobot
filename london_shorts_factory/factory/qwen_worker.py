# -*- coding: utf-8 -*-
"""Qwen3-TTS 작업자 (별도 파이썬에서 실행: PC는 Pinokio 가상환경, 서버는 Actions 파이썬).

python qwen_worker.py job.json
job.json = {"out_dir": "...", "speaker": "sohee", "size": "0.6B", "qc": true,
            "lines": [{"id": "s01_ab12", "text": "읽을 문장"}], "attempts": 5}
결과: out_dir/<id>.wav, out_dir/report.json  (실패한 줄이 있으면 종료코드 3)
"""
import difflib
import json
import os
import re
import sys
import time

import numpy as np
import soundfile as sf
import torch


def norm(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def hlen(s):
    return len(norm(s))


def text_ok(target, heard):
    t, h = norm(target), norm(heard)
    if not t:
        return True, 1.0
    r = difflib.SequenceMatcher(None, t, h).ratio()
    if len(t) <= 5:
        return (t in h and len(h) <= len(t) + 4), r
    return r >= 0.75, r


def dur_ok(text, d):
    n = max(1, hlen(text))
    # 한국어 보통 속도: 글자당 0.13~0.30초 (+앞뒤 여유)
    return 0.10 * n <= d <= 0.36 * n + 1.0


def trim(w, sr):
    nz = np.where(np.abs(w) > 0.012)[0]
    if len(nz):
        w = w[max(0, nz[0] - int(0.04 * sr)): nz[-1] + int(0.10 * sr)]
    return w


def main():
    job = json.load(open(sys.argv[1], encoding="utf-8"))
    out = job["out_dir"]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)
    from qwen_tts import Qwen3TTSModel
    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-{job.get('size', '0.6B')}-CustomVoice",
                                          device_map="cpu", dtype=torch.float32)
    print(f"model loaded {time.time() - t0:.0f}s", flush=True)
    asr = None
    if job.get("qc", True):
        try:
            from faster_whisper import WhisperModel
            asr = WhisperModel(job.get("whisper", "small"), device="cpu", compute_type="int8")
        except Exception as e:  # PC에 whisper 가 없으면 길이 검사만
            print(f"[알림] 듣기 검사기 없음 ({e}) → 길이 검사만 합니다", flush=True)

    spk = job.get("speaker", "sohee")
    report = {}
    gen_s = 0.0

    def synth(text, seed):
        torch.manual_seed(seed)
        np.random.seed(seed)
        mnt = int(min(1400, 60 + hlen(text) * 8))
        wavs, sr = model.generate_custom_voice(text=[text], language="Korean", speaker=spk,
                                               non_streaming_mode=True, max_new_tokens=mnt)
        return trim(np.asarray(wavs[0], dtype=np.float32), sr), sr

    def check(path, text):
        d = sf.info(path).duration
        if not dur_ok(text, d):
            return False, {"dur": round(d, 2), "why": "길이 이상"}
        if asr is None:
            return True, {"dur": round(d, 2), "why": "길이만 확인"}
        segs, _ = asr.transcribe(path, language="ko", beam_size=5, vad_filter=False,
                                 condition_on_previous_text=False)
        heard = " ".join(s.text for s in segs).strip()
        ok, r = text_ok(text, heard)
        return ok, {"dur": round(d, 2), "heard": heard, "match": round(r, 3), "why": "ok" if ok else "발음 불일치"}

    failed = []
    for ln in job["lines"]:
        path = os.path.join(out, f"{ln['id']}.wav")
        best = None
        for k in range(int(job.get("attempts", 5))):
            text = ln["text"] if k < 3 else ln["text"].rstrip(".!?") + "."
            t1 = time.time()
            w, sr = synth(text, 1234 + k * 101)
            gen_s += time.time() - t1
            tmp = path + f".try{k}.wav"
            sf.write(tmp, w, sr)
            ok, info = check(tmp, ln["text"])
            info["attempt"] = k + 1
            score = (1 if ok else 0, info.get("match", 0))
            if best is None or score > best[0]:
                if best:
                    os.remove(best[1])
                best = (score, tmp, info)
            else:
                os.remove(tmp)
            if ok:
                break
        os.replace(best[1], path)
        report[ln["id"]] = {"text": ln["text"], "ok": best[0][0] == 1, **best[2]}
        print(f"  {ln['id']} {'OK ' if best[0][0] else 'BAD'} {best[2]}", flush=True)
        if not best[0][0]:
            failed.append(ln["id"])
    audio_s = sum(v["dur"] for v in report.values())
    json.dump({"speaker": spk, "lines": report, "failed": failed, "gen_s": round(gen_s, 1),
               "audio_s": round(audio_s, 1), "rtf": round(gen_s / audio_s, 2) if audio_s else None},
              open(os.path.join(out, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 3 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
