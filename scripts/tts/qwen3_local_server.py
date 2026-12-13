#!/usr/bin/env python3
"""Local Qwen3-TTS HTTP server for GitHub Actions (free, CPU, no Edge TTS).

Loads Qwen3-TTS CustomVoice once and answers POST / with MP3 bytes, so scripts that
call QWEN3_TTS_URL (e.g. scripts/channel_long_video.py) can narrate scene by scene
without reloading the model.

Request JSON: {"text": str, "language": "English"|"Japanese"|"Korean"|..., "speaker": str, "instruct": str}
The speaker is mapped to a built-in CustomVoice speaker by language and gender
(gender read from the speaker name or the word "female"/"male" in instruct).
Override with env QWEN3_SPEAKER_<LANG>_<MALE|FEMALE>, e.g. QWEN3_SPEAKER_EN_FEMALE=serena.

Usage:  python scripts/tts/qwen3_local_server.py --port 8765 [--size 0.6B]
Health check: GET /health -> 200 "ok" once the model is loaded.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Built-in CustomVoice speakers (lower-case ids as used by scripts/topik_longform_v2).
DEFAULTS = {
    ("english", "male"): ["ryan", "aiden"],
    ("english", "female"): ["serena", "vivian"],
    ("japanese", "female"): ["ono_anna"],
    ("japanese", "male"): ["ryan"],
    ("korean", "female"): ["sohee"],
    ("korean", "male"): ["ryan"],
}

MODEL = None
LOCK = threading.Lock()
COUNTER = {"n": 0}


def pick_speaker(language: str, requested: str, instruct: str) -> str:
    lang = (language or "english").strip().lower()
    req = (requested or "").strip().lower()
    for pool in DEFAULTS.values():
        if req in pool:
            return req
    text = f"{req} {instruct or ''}".lower()
    gender = "female" if "female" in text or "woman" in text else "male"
    env = os.getenv(f"QWEN3_SPEAKER_{lang[:2].upper()}_{gender.upper()}", "").strip()
    if env:
        return env
    pool = DEFAULTS.get((lang, gender)) or DEFAULTS[("english", gender)]
    COUNTER["n"] += 1
    return pool[COUNTER["n"] % len(pool)]


def synth(text: str, language: str, speaker: str) -> bytes:
    import numpy as np
    import soundfile as sf
    import torch

    with LOCK:
        torch.manual_seed(1234)
        wavs, sr = MODEL.generate_custom_voice(text=[text], language=language.capitalize(), speaker=speaker)
    wav = np.asarray(wavs[0], dtype=np.float32)
    with tempfile.TemporaryDirectory() as td:
        wav_path, mp3_path = Path(td) / "a.wav", Path(td) / "a.mp3"
        sf.write(str(wav_path), wav, sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-b:a", "160k", str(mp3_path)], check=True)
        return mp3_path.read_bytes()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep CI logs short
        pass

    def do_GET(self):
        ok = MODEL is not None
        self.send_response(200 if ok else 503)
        self.end_headers()
        self.wfile.write(b"ok" if ok else b"loading")

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            text = (body.get("text") or "").strip()
            if not text:
                raise ValueError("empty text")
            language = body.get("language") or "English"
            speaker = pick_speaker(language, body.get("speaker", ""), body.get("instruct", ""))
            audio = synth(text, language, speaker)
            print(f"qwen3_local_server: {language} speaker={speaker} chars={len(text)} bytes={len(audio)}", flush=True)
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)
        except Exception as exc:  # report, never fall back to another engine here
            msg = json.dumps({"error": type(exc).__name__, "detail": str(exc)[:300]}).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(msg)


def main():
    global MODEL
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--size", default=os.getenv("QWEN_SIZE", "0.6B"))
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    import torch
    from qwen_tts import Qwen3TTSModel

    torch.set_num_threads(os.cpu_count() or 2)
    MODEL = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-{a.size}-CustomVoice", device_map="cpu", dtype=torch.float32)
    print(f"qwen3_local_server ready on 127.0.0.1:{a.port} (size {a.size})", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
