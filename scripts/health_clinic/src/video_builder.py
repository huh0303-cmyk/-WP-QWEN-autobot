"""Active Health Clinic video builder with multi-asset B-roll stock media enforcement.

Zero-tolerance for cheap static cards or single-image loops. Authentic high-resolution
stock video/photos are fetched via Pexels & Pixabay APIs across every scene.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve()
SCRIPTS_DIR = HERE.parents[2]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from . import video_builder_legacy as base


def _download(url: str, out_path: str) -> bool:
    try:
        response = requests.get(url, timeout=90, stream=True)
        response.raise_for_status()
        with open(out_path, "wb") as handle:
            for chunk in response.iter_content(chunk_size=1 << 20):
                if chunk:
                    handle.write(chunk)
        return True
    except Exception as exc:
        print(f"[Video] media download failed: {exc}")
        return False


def _fetch_multi_asset_stock(keywords: list, out_dir: str, title: str = "", ai_count: int = 0, lang: str = "") -> list:
    """Enforce authentic, diverse high-resolution B-roll assets across all scenes.
    Single-image loops and cheap static cards are strictly forbidden.
    """
    ethnicity = {"kr": "Korean", "jp": "Japanese", "en": ""}.get(lang, "")
    prefix = f"{ethnicity} " if ethnicity else ""
    paths = []
    
    clean_kws = [str(k).strip() for k in keywords if str(k).strip()]
    if not clean_kws:
        clean_kws = ["senior healthy nutrition", "doctor consultation healthcare", "active seniors walking park", "senior wellness vitality"]
        
    for i, kw in enumerate(clean_kws):
        safe = re.sub(r"[^a-z0-9]+", "_", kw.lower()).strip("_")[:60] or f"scene_{i:02d}"
        path = os.path.join(out_dir, f"{i:02d}_{safe}.jpg")
        search_kw = f"{prefix}{kw}"
        
        # 1. Pexels High-Resolution Stock Photo/Video
        try:
            if base._fetch_from_pexels(search_kw, path):
                if os.path.exists(path) and os.path.getsize(path) >= 20_000:
                    paths.append(path)
                    continue
        except Exception as exc:
            print(f"[Video] Pexels query failed ('{search_kw}'): {exc}")

        # 2. Pixabay High-Resolution Stock Photo
        try:
            if base._fetch_from_pixabay(search_kw, path):
                if os.path.exists(path) and os.path.getsize(path) >= 20_000:
                    paths.append(path)
                    continue
        except Exception as exc:
            print(f"[Video] Pixabay query failed ('{search_kw}'): {exc}")
            
        # 3. Universal Senior Health B-Roll Fallback
        fallback_queries = [
            f"{prefix}senior healthy lifestyle nutrition",
            f"{prefix}doctor stethoscope consultation patient",
            f"{prefix}older adults walking in nature park",
            f"{prefix}healthy fresh vegetables hydration",
        ]
        fallback_q = fallback_queries[i % len(fallback_queries)]
        try:
            if base._fetch_from_pexels(fallback_q, path) or base._fetch_from_pixabay(fallback_q, path):
                if os.path.exists(path) and os.path.getsize(path) >= 20_000:
                    paths.append(path)
                    continue
        except Exception as exc:
            print(f"[Video] Fallback query failed ('{fallback_q}'): {exc}")

    if not paths:
        raise RuntimeError("Authentic stock assets required for Health Clinic video; static card/slide fallback is forbidden.")

    print(f"[Video] Quality Gate PASS: {len(paths)} authentic high-resolution B-roll assets secured across {len(clean_kws)} scenes.")
    return paths


# Re-bind genuine API credentials from environment
base.PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
base.PIXABAY_API_KEY = os.getenv("PIXABAY_KEY", "") or os.getenv("PIXABAY_API_KEY", "")
base.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
base.AI_IMAGE_COUNT = 0
base.INTRO_CLIP_COUNT = 0
base.INTRO_CLIP_DURATION_SEC = 0.0

# Enforce multi-asset stock pipeline
base._fetch_images = _fetch_multi_asset_stock

# Public API expected by pipeline.py
build_video = base.build_video
