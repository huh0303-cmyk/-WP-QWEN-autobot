"""Final file gate: the video must be a real, playable 9:16 short with audible voice."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import config
from .tts import run


def probe(path: Path) -> dict:
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate",
               "-of", "json", str(path)]).stdout
    return json.loads(out)


def loudness(path: Path) -> tuple[float, float]:
    err = run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"]).stderr
    mean = float(re.search(r"mean_volume:\s*(-?[\d.]+)", err).group(1))
    peak = float(re.search(r"max_volume:\s*(-?[\d.]+)", err).group(1))
    return mean, peak


def check_video(path: Path, max_seconds: float) -> tuple[list[str], dict]:
    errs: list[str] = []
    if not path.is_file() or path.stat().st_size < 50_000:
        return ["video file missing or too small"], {}
    info = probe(path)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(info.get("format", {}).get("duration", 0))
    if not v:
        errs.append("no video stream")
    else:
        if (v.get("width"), v.get("height")) != (config.WIDTH, config.HEIGHT):
            errs.append(f"resolution {v.get('width')}x{v.get('height')} != 1080x1920")
        if v.get("codec_name") != "h264" or v.get("pix_fmt") != "yuv420p":
            errs.append(f"video codec {v.get('codec_name')}/{v.get('pix_fmt')} != h264/yuv420p")
        if v.get("r_frame_rate") != f"{config.FPS}/1":
            errs.append(f"fps {v.get('r_frame_rate')} != {config.FPS}")
    if not a:
        errs.append("no audio stream")
    if not (config.MIN_SECONDS <= dur <= max_seconds + 0.05):
        errs.append(f"duration {dur:.2f}s outside {config.MIN_SECONDS}..{max_seconds}")
    mean = peak = None
    if a:
        mean, peak = loudness(path)
        if mean < -35:
            errs.append(f"audio too quiet (mean {mean} dB)")
        if peak > -0.1:
            errs.append(f"audio clipping (peak {peak} dB)")
    return errs, {"duration": round(dur, 3), "mean_volume_db": mean, "max_volume_db": peak,
                  "size_bytes": path.stat().st_size}
