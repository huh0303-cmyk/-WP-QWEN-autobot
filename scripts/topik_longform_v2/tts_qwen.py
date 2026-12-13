"""Qwen3-TTS (CustomVoice) narration for a lesson JSON, with automatic listening check.

usage: python tts_qwen.py <lesson.json> <out_dir> [--size 0.6B] [--batch 4] [--qc]

Writes one WAV per line (id = sha1 of voice+text) plus lines.json and bench.json.
With --qc every clip is transcribed with faster-whisper; clips that are too long,
too short or do not match the text are regenerated (new seed / text variant).
Words that still fail are dropped from the lesson (max 3); any other failure
stops the job so nothing broken is uploaded.
"""
import argparse, difflib, hashlib, json, os, re, sys, time

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel


def collect_lines(lesson):
    """(speaker, text, kind, word_index)"""
    v = lesson["voices"]
    out = []

    def add(voice_key, text, kind, wi=None):
        out.append((v.get(voice_key, voice_key), text, kind, wi))

    add(lesson["intro"]["voice"], lesson["intro"]["text"], "intro")
    for i, w in enumerate(lesson["words"]):
        add("teacher", w["ko"] + ".", "word", i)
        add("teacher", w["example"], "example", i)
    for ln in lesson["dialogue"]["lines"]:
        add(ln["voice"], ln["ko"], "dialogue")
    for q in lesson["quiz"]:
        add(q["instruction_voice"], q["instruction"], "quiz")
        add(q["prompt_voice"], q["prompt"], "quiz")
        add(q["instruction_voice"], q["answer_text"], "quiz")
    add(lesson["outro"]["voice"], lesson["outro"]["text"], "outro")
    return out


def line_id(spk, text):
    return hashlib.sha1(f"{spk}|{text}".encode("utf-8")).hexdigest()[:12]


def norm(s):
    s = s.replace("1번", "일번").replace("2번", "이번").replace("3번", "삼번").replace("4번", "사번")
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def hangul_len(s):
    return len(re.sub(r"[^가-힣A-Za-z0-9]", "", s))


def duration_ok(text, dur):
    n = max(1, hangul_len(text))
    return 0.2 <= dur <= max(2.2, 0.32 * n + 1.2)


def text_ok(target, heard):
    t, h = norm(target), norm(heard)
    if not t:
        return True
    if len(t) <= 4:  # single word: must be heard, little else
        return t in h and len(h) <= len(t) + 3
    return difflib.SequenceMatcher(None, t, h).ratio() >= 0.62


def trim(w, sr):
    nz = np.where(np.abs(w) > 0.01)[0]
    if len(nz):
        w = w[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.08 * sr)]
    return w


def variants(text, kind):
    if kind == "word":
        base = text.rstrip(".")
        return [base + ".", base + "!", base + "...", base, base + "."]
    return [text, text, text.rstrip(".") + ".", text, text]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("out_dir")
    ap.add_argument("--size", default=os.getenv("QWEN_SIZE", "0.6B"))
    ap.add_argument("--batch", type=int, default=int(os.getenv("QWEN_BATCH", "4")))
    ap.add_argument("--qc", action="store_true")
    ap.add_argument("--attempts", type=int, default=6)
    a = ap.parse_args()

    lesson = json.load(open(a.lesson, encoding="utf-8"))
    os.makedirs(a.out_dir, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    uniq = {}
    for spk, text, kind, wi in collect_lines(lesson):
        lid = line_id(spk, text)
        if lid not in uniq:
            uniq[lid] = {"speaker": spk, "text": text, "kind": kind, "wi": wi, "file": f"{lid}.wav"}

    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-{a.size}-CustomVoice", device_map="cpu", dtype=torch.float32)
    load_s = round(time.time() - t0, 1)
    asr = None
    if a.qc:
        from faster_whisper import WhisperModel
        asr = WhisperModel(os.getenv("QC_WHISPER", "small"), device="cpu", compute_type="int8")

    def synth(items, seed):
        """items: list of (lid, spk, text), one speaker per call."""
        torch.manual_seed(seed)
        np.random.seed(seed)
        longest = max(hangul_len(t) for _, _, t in items)
        mnt = int(min(1024, 40 + longest * 7))
        wavs, sr = model.generate_custom_voice(text=[t for _, _, t in items], language="Korean", speaker=items[0][1],
                                               non_streaming_mode=True, max_new_tokens=mnt)
        for (lid, _, _), w in zip(items, wavs):
            w = trim(np.asarray(w, dtype=np.float32), sr)
            sf.write(os.path.join(a.out_dir, f"{lid}.wav"), w, sr)

    def check(lid):
        meta = uniq[lid]
        p = os.path.join(a.out_dir, meta["file"])
        dur = sf.info(p).duration
        meta["dur"] = round(dur, 3)
        if not duration_ok(meta["text"], dur):
            meta["qc"] = f"duration {dur:.1f}s"
            return False
        if asr is None:
            meta["qc"] = "not checked"
            return True
        segs, _ = asr.transcribe(p, language="ko", beam_size=5, vad_filter=False, condition_on_previous_text=False)
        heard = " ".join(s.text for s in segs).strip()
        meta["heard"] = heard
        ok = text_ok(meta["text"], heard)
        meta["qc"] = "ok" if ok else "mismatch"
        return ok

    gen_s = 0.0
    # first pass: long lines batched by speaker, short lines one by one
    todo = sorted(uniq.items(), key=lambda kv: (kv[1]["speaker"], len(kv[1]["text"])))
    i = 0
    while i < len(todo):
        lid, m = todo[i]
        chunk = [(lid, m["speaker"], m["text"])]
        if hangul_len(m["text"]) > 6:
            while i + len(chunk) < len(todo) and len(chunk) < a.batch:
                nl, nm = todo[i + len(chunk)]
                if nm["speaker"] != m["speaker"] or hangul_len(nm["text"]) <= 6:
                    break
                chunk.append((nl, nm["speaker"], nm["text"]))
        t1 = time.time()
        synth(chunk, 1234)
        gen_s += time.time() - t1
        i += len(chunk)
    print(f"first pass {gen_s:.0f}s for {len(uniq)} lines", flush=True)

    failed = [lid for lid in uniq if not check(lid)]
    print(f"qc first pass: {len(failed)} to redo: {[uniq[l]['text'] for l in failed]}", flush=True)
    for attempt in range(1, a.attempts):
        if not failed:
            break
        still = []
        for lid in failed:
            m = uniq[lid]
            txt = variants(m["text"], m["kind"])[attempt % 5]
            t1 = time.time()
            synth([(lid, m["speaker"], txt)], 1234 + attempt * 97)
            gen_s += time.time() - t1
            if check(lid):
                print(f"fixed on attempt {attempt}: {m['text']}", flush=True)
            else:
                still.append(lid)
        failed = still
        print(f"qc attempt {attempt}: {len(failed)} left", flush=True)

    dropped = []
    if failed:
        bad_other = [uniq[l]["text"] for l in failed if uniq[l]["kind"] not in ("word", "example")]
        bad_words = sorted({uniq[l]["wi"] for l in failed if uniq[l]["kind"] in ("word", "example")})
        json.dump(uniq, open(os.path.join(a.out_dir, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if bad_other or len(bad_words) > 3:
            raise SystemExit(f"listening check failed; not uploading. lines={bad_other} words={len(bad_words)}")
        dropped = [lesson["words"][wi]["ko"] for wi in bad_words]
        lesson["words"] = [w for k, w in enumerate(lesson["words"]) if k not in bad_words]
        json.dump(lesson, open(a.lesson, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"dropped words that failed the listening check: {dropped}", flush=True)

    audio_s = sum(m.get("dur", 0) for m in uniq.values())
    json.dump(uniq, open(os.path.join(a.out_dir, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bench = {"size": a.size, "cpu": os.cpu_count(), "lines": len(uniq), "load_s": load_s, "gen_s": round(gen_s, 1),
             "audio_s": round(audio_s, 1), "rtf": round(gen_s / audio_s, 2) if audio_s else None,
             "qc": bool(asr), "dropped_words": dropped}
    json.dump(bench, open(os.path.join(a.out_dir, "bench.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(bench, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.exit(main())
