"""Free-only Korean narration, one audio clip per script line.

Per-line synthesis gives exact subtitle timing from real clip lengths, so
subtitles never drift, whichever engine produced the voice.

Order: Microsoft Edge TTS (free, natural Korean; 3 retries with backoff)
-> espeak-ng (offline, robotic; only when explicitly allowed, and the job is
then marked NEEDS_REVIEW). Paid TTS is intentionally unsupported.
"""
from __future__ import annotations

import asyncio
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from . import config


class TTSError(RuntimeError):
    pass


@dataclass
class Clip:
    text: str
    path: Path          # normalized mono 48 kHz WAV, silence-trimmed
    duration: float
    engine: str


def run(cmd: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed ({proc.returncode}): {proc.stderr[-800:]}")
    return proc


def probe_duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).stdout
    return float(out.strip() or 0)


def _edge(text: str, out: Path, voice: str, rate: str) -> None:
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, voice, rate=rate).save(str(out))

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(go())
    else:  # called from inside an event loop
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            pool.submit(asyncio.run, go()).result()


def _espeak(text: str, out: Path, voice: str, rate: str) -> None:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise TTSError("espeak-ng not installed")
    run([exe, "-v", "ko", "-s", "165", "-w", str(out), text], timeout=60)


def _normalize(src: Path, dst: Path) -> None:
    # mono 48k, trim leading/trailing silence so pacing stays tight
    af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
          "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ac", "1",
         "-ar", str(config.AUDIO_RATE), "-c:a", "pcm_s16le", str(dst)])


def _line(fn, name: str, tries: int, text: str, workdir: Path, idx: int, voice: str, rate: str, log) -> Clip:
    last: Exception | None = None
    for attempt in range(1, tries + 1):
        raw = workdir / f"line_{idx:02d}_{name}.{'mp3' if name == 'edge_tts' else 'wav'}"
        try:
            fn(text, raw, voice, rate)
            if not raw.exists() or raw.stat().st_size < 1000:
                raise TTSError("empty audio")
            wav = workdir / f"line_{idx:02d}.wav"
            _normalize(raw, wav)
            dur = probe_duration(wav)
            if dur < 0.3:
                raise TTSError(f"audio too short ({dur:.2f}s)")
            return Clip(text=text, path=wav, duration=dur, engine=name)
        except Exception as exc:  # noqa: BLE001
            last = exc
            log(f"[tts] {name} line {idx} attempt {attempt} failed: {type(exc).__name__}")
            if attempt < tries:
                time.sleep(2 ** attempt)
    raise TTSError(f"{name}: {type(last).__name__}: {str(last)[:160]}")


def synthesize(lines: list[str], workdir: Path, *, voice: str = config.DEFAULT_VOICE,
               rate: str = config.DEFAULT_RATE, allow_offline: bool = False, log=print) -> list[Clip]:
    """All lines come from ONE engine so the voice never changes mid-video.
    If an engine fails on any line, every line is redone with the next engine."""
    workdir.mkdir(parents=True, exist_ok=True)
    engines = [("edge_tts", _edge, 3)]
    if allow_offline:
        engines.append(("espeak_ng", _espeak, 1))
    errors: list[str] = []
    for name, fn, tries in engines:
        try:
            return [_line(fn, name, tries, t, workdir, i, voice, rate, log) for i, t in enumerate(lines)]
        except TTSError as exc:
            errors.append(str(exc))
            log(f"[tts] engine {name} failed, trying next free engine")
    hint = "" if allow_offline else " (use --allow-offline-voice to permit the espeak-ng fallback)"
    raise TTSError("all free TTS engines failed: " + " | ".join(errors) + hint)
