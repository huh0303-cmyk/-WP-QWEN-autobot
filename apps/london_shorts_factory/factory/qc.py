# -*- coding: utf-8 -*-
"""완성 영상 품질 검사. 불합격이면 업로드대기로 보내지 않는다."""
import re
from pathlib import Path

from .common import need, probe_duration, probe_size, run


def blackdetect(mp4):
    res = run([need("ffmpeg"), "-hide_banner", "-i", mp4, "-vf", "blackdetect=d=0.3:pix_th=0.08", "-an", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"black_duration:([\d.]+)", res.stderr)]


def loudness(mp4):
    res = run([need("ffmpeg"), "-hide_banner", "-i", mp4, "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", res.stderr)
    return float(m[-1]) if m else None


def contact_sheet(mp4, project, out_jpg: Path):
    """장면마다 한 장씩 뽑아 한 장짜리 미리보기 (사람·Claude 눈 검사용)."""
    times = [round((s["t_start"] + s["t_end"]) / 2, 2) for s in project["scenes"]]
    tmp = out_jpg.parent / "_frames"
    tmp.mkdir(parents=True, exist_ok=True)
    files = []
    for k, t in enumerate(times):
        f = tmp / f"f{k:02d}.jpg"
        run([need("ffmpeg"), "-y", "-ss", str(t), "-i", mp4, "-frames:v", "1", "-vf", "scale=270:480", f])
        files.append(f)
    cols = 5
    rows = (len(files) + cols - 1) // cols
    inputs = []
    for f in files:
        inputs += ["-i", f]
    pads = cols * rows - len(files)
    layout = "|".join(f"{(k % cols) * 270}_{(k // cols) * 480}" for k in range(len(files) + pads))
    fc = "".join(f"color=c=black:s=270x480:d=1[p{k}];" for k in range(pads))
    fc += "".join(f"[{k}:v]" for k in range(len(files))) + "".join(f"[p{k}]" for k in range(pads))
    fc += f"xstack=inputs={len(files) + pads}:layout={layout}[o]"
    run([need("ffmpeg"), "-y"] + inputs + ["-filter_complex", fc, "-map", "[o]", "-frames:v", "1", out_jpg])
    for f in files:
        f.unlink()
    tmp.rmdir()
    return out_jpg


def check(mp4, project, limits=(18, 50)):
    problems, notes = [], []
    d = probe_duration(mp4)
    w, h = probe_size(mp4)
    if (w, h) != (1080, 1920):
        problems.append(f"해상도 {w}x{h} (1080x1920 아님)")
    if not (limits[0] <= d <= limits[1]):
        problems.append(f"길이 {d:.1f}초 (권장 {limits[0]}~{limits[1]}초)")
    blacks = blackdetect(mp4)
    if sum(blacks) > 0.5:
        problems.append(f"검은 화면 {sum(blacks):.1f}초")
    lu = loudness(mp4)
    if lu is None or not (-20 <= lu <= -9):
        problems.append(f"음량 {lu} LUFS (-20~-9 권장)")
    keys = [s.get("clip_key") for s in project["scenes"] if s.get("clip_key")]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        problems.append(f"같은 영상 반복: {sorted(dup)}")
    for i, s in enumerate(project["scenes"], 1):
        tc = s.get("tts_check") or {}
        if tc.get("why") not in (None, "ok", "길이만 확인", "elevenlabs"):
            notes.append(f"장면 {i} 음성 확인 필요: '{s['text']}' → 들린 말 '{tc.get('heard')}' ({tc.get('match')})")
    if not project.get("products_shown") and project.get("category") in {"celeb", "shopping"}:
        notes.append("영상에 이름이 나온 상품이 없어 서울샵 전체 링크만 붙였습니다")
    return {"pass": not problems, "problems": problems, "notes": notes, "length": round(d, 2), "lufs": lu}
