"""Render an original Korean beginner lesson with free narration and owned cards.

No publication or account operation occurs here. Failed narration stops the build.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/topik-sns-2026-12-02"
SCENES = [
    ("한국어가 너무 빠를 때", "다시 듣고 싶을 때 쓰는 3문장", "3 useful Korean phrases\nListen • repeat • try the quiz", "한국어가 너무 빨라서 놓쳤다면? 이 세 문장으로 다시 말해 달라고 부탁해 봐."),
    ("01  속도를 낮춰 달라고", "천천히 말해 주세요.", "cheoncheonhi malhae juseyo\nPlease speak slowly.", "첫 번째, 천천히 말해 주세요. 상대방에게 말하는 속도를 낮춰 달라고 부탁하는 표현이야. 천천히 말해 주세요."),
    ("한 번 따라 말해 봐", "천천히 말해 주세요.", "Your turn: say it aloud.\nPlease speak slowly.", "이제 네 차례야. 천천히 말해 주세요. 소리 내서 한 번 따라 말해 봐."),
    ("02  한 번 더 듣고 싶을 때", "다시 말해 주세요.", "dasi malhae juseyo\nPlease say it again.", "두 번째, 다시 말해 주세요. 놓친 말을 한 번 더 듣고 싶을 때 써. 다시 말해 주세요."),
    ("03  잘 이해하지 못했을 때", "잘 모르겠어요.", "jal moreugesseoyo\nI’m not sure.", "세 번째, 잘 모르겠어요. 잘 이해하지 못했거나 아직 확신이 없을 때 쓸 수 있어. 잘 모르겠어요."),
    ("잠깐, 복습 퀴즈", "상대가 너무 빨리 말한다면?", "How would you ask them\nto speak more slowly?", "복습 퀴즈야. 상대방이 너무 빨리 말하면 뭐라고 부탁할까? 잠깐 생각해 봐. 천천히 말해 주세요."),
    ("오늘 한 문장만 기억해도 돼", "천천히 말해 주세요.\n다시 말해 주세요.\n잘 모르겠어요.", "Pick one phrase and try it today.\n@seoultopik  ·  @korean_sos1", "오늘은 천천히 말해 주세요, 다시 말해 주세요, 잘 모르겠어요. 이 중 하나를 골라 댓글로 써 봐."),
]


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True, encoding="utf-8")


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)]).stdout)


def font(size, bold=False):
    names = (["C:/Windows/Fonts/malgunbd.ttf"] if bold else ["C:/Windows/Fonts/malgun.ttf"]) + ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
    path = next((p for p in names if Path(p).is_file()), None)
    if not path:
        raise RuntimeError("Korean font missing")
    return ImageFont.truetype(path, size)


def wrapped(text, face, width):
    lines = []
    for paragraph in text.splitlines():
        current = ""
        for word in paragraph.split(" "):
            candidate = current + (" " if current else "") + word
            if current and face.getlength(candidate) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return lines


def card(index, scene, target):
    im = Image.new("RGB", (720, 1280), "#09263a")
    draw = ImageDraw.Draw(im)
    for y in range(1280):
        draw.line((0, y, 720, y), fill=(9 + y//100, 38 + y//70, 58 + y//75))
    draw.rounded_rectangle((40, 110, 680, 1120), radius=28, fill="#123b52", outline="#527c91", width=2)
    draw.text((70, 160), "KOREAN SOS | TOPIK", font=font(27, True), fill="#d7eced")
    draw.text((70, 230), scene[0], font=font(31, True), fill="#b9e0d3")
    face = font(48, True)
    lines = wrapped(scene[1], face, 560)
    y = 355
    for line in lines:
        draw.text((70, y), line, font=face, fill="#ffe38a")
        y += 77
    draw.line((70, y+35, 650, y+35), fill="#527c91", width=2)
    y = max(680, y+90)
    for line in wrapped(scene[2], font(31), 560):
        draw.text((70, y), line, font=font(31), fill="#f1f6f6")
        y += 53
    if y > 1080:
        raise RuntimeError("Lesson text would overlap the footer")
    draw.text((70, 1170), "SEOUL INTERNATIONAL UNIVERSITY · 한국어 학습", font=font(19), fill="#c3d3db")
    draw.text((620, 1170), f"{index+1}/7", font=font(24), fill="#ffe38a")
    im.save(target)


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    clips = []
    for index, scene in enumerate(SCENES):
        image = OUT / f"scene-{index:02d}.png"
        audio = OUT / f"scene-{index:02d}.mp3"
        clip = OUT / f"scene-{index:02d}.mp4"
        card(index, scene, image)
        if not audio.is_file():
            await asyncio.wait_for(edge_tts.Communicate(scene[3], "ko-KR-SunHiNeural", rate="-10%").save(str(audio)), timeout=45)
        audio_seconds = duration(audio)
        if audio_seconds < 2 or audio.stat().st_size < 1000:
            raise RuntimeError("Narration is missing or too short")
        seconds = max(9.2, audio_seconds + 0.8)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "24", "-i", str(image), "-i", str(audio), "-t", str(seconds), "-vf", "format=yuv420p", "-af", "apad", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(clip)])
        clips.append(clip)
        manifest.append({"scene": index+1, "title": scene[0], "narration": scene[3], "audio_seconds": audio_seconds, "seconds": seconds})
        print(f"SCENE_READY={index+1} seconds={seconds:.2f}", flush=True)
    listing = OUT / "concat.txt"
    listing.write_text("\n".join("file '" + p.as_posix() + "'" for p in clips), encoding="utf-8")
    output = OUT / "topik-speak-slowly-20261202.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(output)])
    seconds = duration(output)
    if seconds < 61 or output.stat().st_size > 45*1024*1024:
        raise RuntimeError("Final duration/file-size check failed")
    (OUT / "manifest.json").write_text(json.dumps({"original_content": True, "generated_voice": "ko-KR-SunHiNeural", "paid_calls": 0, "duration_seconds": seconds, "bytes": output.stat().st_size, "scenes": manifest}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VIDEO_READY={output} seconds={seconds:.2f} bytes={output.stat().st_size}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
