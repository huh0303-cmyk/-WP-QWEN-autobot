#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NASA archival longform with a fresh Gemini-generated thumbnail source."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import nasa_archive_longform_legacy as base
import classic_reads_longform as narration_engine
from gemini_media_provider import generate_thumbnail
from knowledge_narrator import select_documentary_narrator


def _select_narrator() -> None:
    narrator = select_documentary_narrator("nasa")
    narration_engine.VOICE_ID = narrator["voice_id"]
    base.log(f"   narrator: {narrator['name']} ({narrator['accent']}, {narrator['gender']}) for NASA & Space Times")


def _gemini_thumbnail(topic: str, hero_frame_path: str, workdir: str):
    source_path = None
    if hero_frame_path and Path(hero_frame_path).is_file():
        source_path = hero_frame_path
    else:
        try:
            episode_date = os.environ.get("EPISODE_DATE", "").strip()
            if not episode_date:
                raise RuntimeError("WAITING_ASSETS: EPISODE_DATE is required for a unique NASA image")
            root = Path(os.environ.get(
                "KNOWLEDGE_OWNER_IMAGE_ROOT",
                str(Path(__file__).resolve().parents[1] / "assets" / "youtube" / "knowledge" / episode_date),
            )).resolve()
            source = (root / "nasa-source.png").resolve()
            if source.parent != root or not source.is_file():
                raise RuntimeError("WAITING_ASSETS: reviewed NASA image is missing")
            source_path = os.path.join(workdir, "nasa-source.png")
            shutil.copyfile(source, source_path)
        except Exception as exc:
            base.log(f"   [thumbnail] Pre-reviewed image unavailable ({exc}), generating via Gemini...")
            gemini_out = os.path.join(workdir, "thumbnail_gemini_source.jpg")
            prompt = (
                f"Create a completely original photorealistic 16:9 documentary thumbnail source image about '{topic}'. "
                "Editorial direction: NASA deep space science documentary, Apollo and planetary exploration, "
                "one unmistakable focal subject, strong depth, historically and scientifically plausible details, "
                "clean space for later title typography, no text, no logo, no watermark, no copied image."
            )
            try:
                generate_thumbnail(prompt, gemini_out)
                source_path = gemini_out
            except Exception as gerr:
                base.log(f"   [thumbnail] Gemini generation failed ({gerr}), falling back to emergency background...")
                source_path = os.path.join(workdir, "thumbnail_fallback.jpg")
                from PIL import Image
                Image.new("RGB", (1280, 720), (10, 15, 30)).save(source_path, quality=90)

    return base._legacy_build_thumbnail(topic, source_path, workdir)


# Keep original renderer for text/layout, replace only its image source.
base._legacy_build_thumbnail = base.build_thumbnail
base.build_thumbnail = _gemini_thumbnail

# Re-export helpers imported by archive_footage_longform.py.
normalize_clip = base.normalize_clip
build_visual_track = base.build_visual_track
extract_hero_frame = base.extract_hero_frame
W = base.W
H = base.H
CLIP_TRIM_SECONDS = base.CLIP_TRIM_SECONDS

if __name__ == "__main__":
    _select_narrator()
    base.main()
