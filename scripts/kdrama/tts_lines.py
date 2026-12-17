"""Qwen3-TTS narration for a simple script JSON {speaker, lines:[{t}]}, with whisper listening check.
usage: python tts_lines.py script.json out_dir
Writes NNN.wav per line + lines.json (text, file, dur, heard, ok)."""
import difflib, json, os, re, sys, time
import numpy as np, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel

def norm(s): return re.sub(r"[^0-9A-Za-z가-힣]", "", s)
def hlen(s): return max(1, len(norm(s)))
def trim(w, sr):
    nz = np.where(np.abs(w) > 0.01)[0]
    return w[max(0, nz[0]-int(.03*sr)): nz[-1]+int(.12*sr)] if len(nz) else w

def main():
    script, out = sys.argv[1], sys.argv[2]
    d = json.load(open(script, encoding="utf-8")); os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)
    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu", dtype=torch.float32)
    from faster_whisper import WhisperModel
    asr = WhisperModel("small", device="cpu", compute_type="int8")
    spk = d.get("speaker", "sohee")
    res = []
    for i, ln in enumerate(d["lines"]):
        text = ln["t"]; best = None
        for att in range(4):
            torch.manual_seed(1000 + i*10 + att)
            wavs, sr = model.generate_custom_voice(text=[text], language="Korean", speaker=spk,
                                                   non_streaming_mode=True, max_new_tokens=int(min(2048, 60 + hlen(text)*8)))
            w = trim(np.asarray(wavs[0], dtype=np.float32), sr)
            dur = len(w)/sr
            fn = os.path.join(out, f"{i:03d}.wav"); sf.write(fn, w, sr)
            segs, _ = asr.transcribe(fn, language="ko", beam_size=1)
            heard = "".join(s.text for s in segs).strip()
            ratio = difflib.SequenceMatcher(None, norm(text), norm(heard)).ratio()
            okdur = 0.12*hlen(text) <= dur <= 0.30*hlen(text) + 1.5
            score = ratio + (0.2 if okdur else 0)
            print(f"[{i:02d} a{att}] dur={dur:.1f}s ratio={ratio:.2f} okdur={okdur} | {heard}", flush=True)
            if best is None or score > best[0]:
                best = (score, w.copy(), dur, heard, ratio, okdur)
            if ratio >= 0.85 and okdur: break
        _, w, dur, heard, ratio, okdur = best
        sf.write(os.path.join(out, f"{i:03d}.wav"), w, sr)
        res.append({"i": i, "s": ln.get("s"), "t": text, "file": f"{i:03d}.wav", "dur": round(dur, 3), "heard": heard, "ratio": round(ratio, 3), "ok": bool(ratio >= 0.8 and okdur)})
        json.dump(res, open(os.path.join(out, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("total", round(time.time()-t0), "s; audio", round(sum(r["dur"] for r in res)), "s; bad", [r["i"] for r in res if not r["ok"]])

if __name__ == "__main__": main()
