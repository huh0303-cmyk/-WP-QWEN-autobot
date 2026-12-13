"""Qwen3-TTS (CustomVoice) narration for a lesson JSON.

usage: python tts_qwen.py <lesson.json> <out_dir> [--size 0.6B] [--batch 4]

Writes one WAV per line (id = sha1 of voice+text, so the same sentence is
never synthesised twice) plus lines.json (id -> file, duration) and
bench.json (load time, generation time, real-time factor).
"""
import argparse, hashlib, json, os, sys, time

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel


def collect_lines(lesson):
    v = lesson["voices"]
    out = []

    def add(voice_key, text):
        spk = v.get(voice_key, voice_key)
        out.append((spk, text))

    add(lesson["intro"]["voice"], lesson["intro"]["text"])
    for w in lesson["words"]:
        add("teacher", w["ko"] + ".")
        add("teacher", w["example"])
    for ln in lesson["dialogue"]["lines"]:
        add(ln["voice"], ln["ko"])
    for q in lesson["quiz"]:
        add(q["instruction_voice"], q["instruction"])
        add(q["prompt_voice"], q["prompt"])
        add(q["instruction_voice"], q["answer_text"])
    add(lesson["outro"]["voice"], lesson["outro"]["text"])
    return out


def line_id(spk, text):
    return hashlib.sha1(f"{spk}|{text}".encode("utf-8")).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("out_dir")
    ap.add_argument("--size", default=os.getenv("QWEN_SIZE", "0.6B"))
    ap.add_argument("--batch", type=int, default=int(os.getenv("QWEN_BATCH", "4")))
    a = ap.parse_args()

    lesson = json.load(open(a.lesson, encoding="utf-8"))
    os.makedirs(a.out_dir, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)
    torch.manual_seed(1234)
    np.random.seed(1234)

    # unique lines only (cache: skip files that already exist)
    seen, todo, index = set(), [], {}
    for spk, text in collect_lines(lesson):
        lid = line_id(spk, text)
        index[lid] = {"speaker": spk, "text": text, "file": f"{lid}.wav"}
        if lid in seen:
            continue
        seen.add(lid)
        if not os.path.exists(os.path.join(a.out_dir, f"{lid}.wav")):
            todo.append((lid, spk, text))

    bench = {"size": a.size, "batch": a.batch, "cpu": os.cpu_count(), "lines": len(seen), "to_generate": len(todo)}
    t0 = time.time()
    model = None
    if todo:
        model = Qwen3TTSModel.from_pretrained(
            f"Qwen/Qwen3-TTS-12Hz-{a.size}-CustomVoice", device_map="cpu", dtype=torch.float32
        )
    bench["load_s"] = round(time.time() - t0, 1)
    print("load", bench["load_s"], flush=True)

    gen_s, audio_s = 0.0, 0.0
    # group by speaker so each batch has one speaker; sort by length for even batches
    todo.sort(key=lambda x: (x[1], len(x[2])))
    i = 0
    while i < len(todo):
        spk = todo[i][1]
        chunk = [todo[i]]
        while i + len(chunk) < len(todo) and len(chunk) < a.batch and todo[i + len(chunk)][1] == spk:
            chunk.append(todo[i + len(chunk)])
        t1 = time.time()
        wavs, sr = model.generate_custom_voice(
            text=[c[2] for c in chunk], language="Korean", speaker=spk,
            non_streaming_mode=True, max_new_tokens=1024,
        )
        dt = time.time() - t1
        for (lid, _, text), w in zip(chunk, wavs):
            w = np.asarray(w, dtype=np.float32)
            # trim leading/trailing near-silence
            nz = np.where(np.abs(w) > 0.01)[0]
            if len(nz):
                w = w[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.08 * sr)]
            sf.write(os.path.join(a.out_dir, f"{lid}.wav"), w, sr)
            audio_s += len(w) / sr
        gen_s += dt
        print(f"batch {len(chunk)} {spk} {dt:.1f}s", flush=True)
        i += len(chunk)

    for lid, meta in index.items():
        p = os.path.join(a.out_dir, meta["file"])
        meta["dur"] = round(sf.info(p).duration, 3)
    json.dump(index, open(os.path.join(a.out_dir, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    bench.update(gen_s=round(gen_s, 1), audio_s=round(audio_s, 1),
                 rtf=round(gen_s / audio_s, 2) if audio_s else None)
    json.dump(bench, open(os.path.join(a.out_dir, "bench.json"), "w"), indent=1)
    print(json.dumps(bench), flush=True)


if __name__ == "__main__":
    sys.exit(main())
