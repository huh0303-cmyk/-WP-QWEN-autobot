"""9:16 rendering: Pillow composes every text layer (no libass/drawtext
dependency, Korean-safe), ffmpeg adds a slow zoom per scene and muxes audio.

Timing is frame-exact: each scene lasts round(clip+gap)*FPS frames and its
audio is padded to exactly that length, so subtitles and voice stay locked.
"""
from __future__ import annotations

import os
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import config
from .tts import Clip, run

W, H, FPS = config.WIDTH, config.HEIGHT, config.FPS

# Shorts UI covers the bottom ~380px and a right strip; keep text above/left.
SAFE_X = 70
SUB_CENTER_Y = 1360
CARD_BOX = (860, 740)
CARD_CENTER_Y = 810

FONT_CANDIDATES = [
    # (path, ttc index for Korean)
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc", 1),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-{w}.ttc", 1),
    ("/usr/share/fonts/truetype/nanum/NanumGothic{nw}.ttf", 0),
    ("C:/Windows/Fonts/malgun{mw}.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
    ("/Library/Fonts/AppleGothic.ttf", 0),
]


def find_font(bold: bool) -> tuple[str, int]:
    env = os.getenv("SHORTS_FONT_BOLD" if bold else "SHORTS_FONT")
    if env and Path(env).is_file():
        return env, int(os.getenv("SHORTS_FONT_INDEX", "0"))
    for pattern, idx in FONT_CANDIDATES:
        path = pattern.format(w="Bold" if bold else "Regular", nw="Bold" if bold else "", mw="bd" if bold else "")
        if Path(path).is_file():
            return path, idx
    raise RuntimeError("Korean font not found. Install fonts-noto-cjk (Linux) or set SHORTS_FONT/SHORTS_FONT_BOLD.")


_font_cache: dict = {}


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key not in _font_cache:
        path, idx = find_font(bold)
        _font_cache[key] = ImageFont.truetype(path, size, index=idx)
    return _font_cache[key]


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    """Greedy wrap by words, falling back to characters for long Korean runs."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in word:
            if draw.textlength(cur + ch, font=fnt) <= max_w:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines


def fit_text(draw, text: str, max_w: int, size: int, min_size: int, max_lines: int, bold=True):
    while True:
        fnt = font(size, bold)
        lines = wrap(draw, text, fnt, max_w)
        if len(lines) <= max_lines or size <= min_size:
            return fnt, lines[:max_lines] if size > min_size else lines
        size -= 4


def _cover(img: Image.Image, w: int, h: int) -> Image.Image:
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * s)), max(h, round(img.height * s))), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def _contain(img: Image.Image, w: int, h: int) -> Image.Image:
    s = min(w / img.width, h / img.height)
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


def base_frame(product_img: Path) -> Image.Image:
    """Blurred backdrop + product on a rounded white card with soft shadow."""
    src = Image.open(product_img)
    rgb = src.convert("RGB")
    bg = _cover(rgb, W, H).filter(ImageFilter.GaussianBlur(45))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (12, 12, 16)), 0.55)
    prod = _contain(src.convert("RGBA"), CARD_BOX[0] - 60, CARD_BOX[1] - 60)
    cw, ch = prod.width + 60, prod.height + 60
    cx, cy = (W - cw) // 2, CARD_CENTER_Y - ch // 2
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((cx + 6, cy + 18, cx + cw + 6, cy + ch + 18), 44, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    frame = bg.convert("RGBA")
    frame.alpha_composite(shadow)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((cx, cy, cx + cw, cy + ch), 44, fill=(255, 255, 255, 255))
    frame.alpha_composite(card)
    frame.alpha_composite(prod, (cx + 30, cy + 30))
    return frame.convert("RGB")


def _text(draw, xy, text, fnt, fill, stroke=0, stroke_fill=(0, 0, 0), anchor="mm"):
    draw.text(xy, text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor)


def overlay_frame(*, header: str, subtitle: str, is_hook: bool, is_last: bool, price: str,
                  health: bool) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Ad disclosure badge, visible for the whole video (Korean FTC guideline)
    bf = font(30, True)
    label = config.AD_BADGE
    tw = d.textlength(label, font=bf)
    d.rounded_rectangle((SAFE_X, 70, SAFE_X + tw + 44, 124), 27, fill=(0, 0, 0, 150))
    _text(d, (SAFE_X + 22, 97), label, bf, (255, 255, 255), anchor="lm")
    # Header: product short name (hook scene shows the hook big and yellow)
    if is_hook:
        hf, hl = fit_text(d, header, W - 2 * SAFE_X, 84, 60, 2)
        y = 215
        for ln in hl:
            _text(d, (W // 2, y), ln, hf, (255, 226, 64), stroke=8)
            y += hf.size + 18
    else:
        hf, hl = fit_text(d, header, W - 2 * SAFE_X, 68, 48, 1)
        _text(d, (W // 2, 240), hl[0], hf, (255, 255, 255), stroke=7)
    # Price badge (only when the operator enabled it)
    if price:
        pf = font(46, True)
        pw = d.textlength(price, font=pf)
        y0 = CARD_CENTER_Y + CARD_BOX[1] // 2 - 20
        d.rounded_rectangle((W // 2 - pw / 2 - 34, y0, W // 2 + pw / 2 + 34, y0 + 78), 39, fill=(230, 40, 60, 235))
        _text(d, (W // 2, y0 + 39), price, pf, (255, 255, 255))
    # Subtitle box (the last scene shows the CTA button in its place)
    if subtitle and not is_last:
        sf, sl = fit_text(d, subtitle, W - 2 * SAFE_X - 80, 64, 46, 3)
        lh = sf.size + 16
        bh = lh * len(sl) + 50
        top = SUB_CENTER_Y - bh // 2
        d.rounded_rectangle((SAFE_X, top, W - SAFE_X, top + bh), 30, fill=(0, 0, 0, 175))
        y = top + 25 + lh // 2
        for ln in sl:
            _text(d, (W // 2, y), ln, sf, (255, 255, 255))
            y += lh
    if is_last:
        cf, cl = fit_text(d, subtitle or "설명란 링크에서 확인하세요", W - 2 * SAFE_X - 100, 62, 46, 2)
        lh = cf.size + 14
        bh = lh * len(cl) + 56
        top = SUB_CENTER_Y - bh // 2
        d.rounded_rectangle((SAFE_X, top, W - SAFE_X, top + bh), 40, fill=(255, 226, 64, 248))
        y = top + 28 + lh // 2
        for ln in cl:
            _text(d, (W // 2, y), ln, cf, (20, 20, 20))
            y += lh
        if health:
            nf = font(28, False)
            for i, ln in enumerate(wrap(d, config.HEALTH_DISCLAIMER, nf, W - 2 * SAFE_X)):
                _text(d, (W // 2, top + bh + 45 + i * 38), ln, nf, (235, 235, 235), stroke=3)
    return ov


@dataclass
class Scene:
    text: str
    image: Path
    frames: int
    audio: Path


def plan_scenes(clips: list[Clip], images: list[Path]) -> list[Scene]:
    scenes = []
    for i, c in enumerate(clips):
        hold = config.LINE_GAP + (config.TAIL_HOLD if i == len(clips) - 1 else 0)
        frames = max(FPS, round((c.duration + hold) * FPS))
        scenes.append(Scene(text=c.text, image=images[i % len(images)], frames=frames, audio=c.path))
    return scenes


def encode_scene(base: Path, overlay: Path, frames: int, out: Path, zoom_in: bool) -> None:
    secs = frames / FPS
    z = f"(1+0.07*t/{secs:.3f})" if zoom_in else f"(1.07-0.07*t/{secs:.3f})"
    vf = (f"[0:v]scale=w='2*trunc(540*{z})':h=-2:eval=frame:flags=bicubic,"
          f"crop={W}:{H},setsar=1[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(base),
         "-loop", "1", "-framerate", str(FPS), "-i", str(overlay), "-filter_complex", vf, "-map", "[v]",
         "-frames:v", str(frames), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-an", str(out)])


def pad_audio(src: Path, frames: int, out: Path) -> None:
    secs = frames / FPS
    run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"apad=whole_dur={secs:.4f}",
         "-t", f"{secs:.4f}", "-ac", "1", "-ar", str(config.AUDIO_RATE), "-c:a", "pcm_s16le", str(out)])


def _concat(files: list[Path], out: Path, extra: list[str]) -> None:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in files), encoding="utf-8")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *extra, str(out)])


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_srt(scenes: list[Scene], clips: list[Clip]) -> str:
    out, t = [], 0.0
    for i, (sc, c) in enumerate(zip(scenes, clips), 1):
        out.append(f"{i}\n{srt_time(t)} --> {srt_time(t + c.duration)}\n{sc.text}\n")
        t += sc.frames / FPS
    return "\n".join(out)


def render(*, script_lines: list[str], header: str, clips: list[Clip], images: list[Path],
           workdir: Path, out_video: Path, price: str = "", health: bool = False,
           bgm: Path | None = None, seed: int = 0, log=print) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    scenes = plan_scenes(clips, images)
    bases: dict[Path, Path] = {}
    segs, auds = [], []
    for i, sc in enumerate(scenes):
        if sc.image not in bases:
            bp = workdir / f"base_{len(bases):02d}.png"
            base_frame(sc.image).save(bp)
            bases[sc.image] = bp
        ov = overlay_frame(header=script_lines[0] if i == 0 else header, subtitle="" if i == 0 else sc.text,
                           is_hook=i == 0, is_last=i == len(scenes) - 1, price=price, health=health)
        ovp = workdir / f"overlay_{i:02d}.png"
        ov.save(ovp)
        seg = workdir / f"seg_{i:02d}.mp4"
        encode_scene(bases[sc.image], ovp, sc.frames, seg, zoom_in=rng.random() < 0.6 if i else True)
        aud = workdir / f"aud_{i:02d}.wav"
        pad_audio(sc.audio, sc.frames, aud)
        segs.append(seg)
        auds.append(aud)
        log(f"[render] scene {i + 1}/{len(scenes)} {sc.frames / FPS:.2f}s")
    video_only = workdir / "video_only.mp4"
    _concat(segs, video_only, ["-c", "copy"])
    voice = workdir / "voice.wav"
    _concat(auds, voice, ["-c", "copy"])
    total = sum(s.frames for s in scenes) / FPS
    # Loudness to -14 LUFS (platform target); optional BGM ducked well under voice.
    if bgm and Path(bgm).is_file():
        fc = (f"[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[v];"
              f"[2:a]volume=0.12,afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5[m];"
              f"[v][m]amix=inputs=2:duration=first:dropout_transition=0,alimiter=limit=0.89[a]")
        inputs = ["-i", str(video_only), "-i", str(voice), "-stream_loop", "-1", "-i", str(bgm)]
    else:
        fc = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
        inputs = ["-i", str(video_only), "-i", str(voice)]
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(config.AUDIO_RATE), "-t", f"{total:.4f}",
         "-movflags", "+faststart", str(out_video)])
    (out_video.parent / "subtitles.srt").write_text(make_srt(scenes, clips), encoding="utf-8")
    thumb = Image.open(bases[scenes[0].image]).convert("RGBA")
    thumb.alpha_composite(Image.open(workdir / "overlay_00.png"))
    thumb.convert("RGB").save(out_video.parent / "thumbnail.jpg", quality=92)
    return {"scenes": len(scenes), "duration": round(total, 3),
            "scene_seconds": [round(s.frames / FPS, 3) for s in scenes]}
