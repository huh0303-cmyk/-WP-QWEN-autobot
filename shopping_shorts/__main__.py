"""CLI.

  python -m shopping_shorts make  --product products.json [--out output]
  python -m shopping_shorts catalog --catalog config/affiliate/global-weekly-10.json [--item ID]
  python -m shopping_shorts check            # environment self-check (ffmpeg, font, TTS, LLM keys)

Exit code: 0 = every product READY/NEEDS_REVIEW/SKIPPED, 1 = at least one FAILED, 2 = bad input.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from . import config
from .pipeline import Options, make_short
from .product import ProductError, load_from_catalog, load_products


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--out", default="output/shopping_shorts", help="output root folder")
    p.add_argument("--voice", default=config.DEFAULT_VOICE, help="Edge TTS voice (ko-KR-SunHiNeural / ko-KR-InJoonNeural)")
    p.add_argument("--rate", default=config.DEFAULT_RATE, help="speaking rate, e.g. +8%%")
    p.add_argument("--max-seconds", type=float, default=config.DEFAULT_MAX_SECONDS)
    p.add_argument("--no-llm", action="store_true", help="skip LLMs; use the fact-only template script")
    p.add_argument("--allow-offline-voice", action="store_true",
                   help="if Edge TTS fails, use espeak-ng (robotic; bundle marked NEEDS_REVIEW)")
    p.add_argument("--bgm", type=Path, help="optional background music file you hold rights to")
    p.add_argument("--force", action="store_true", help="ignore the 7-day same-product guard")
    p.add_argument("--dry-run", action="store_true", help="write script.json only, no audio/video")
    p.add_argument("--keep-work", action="store_true", help="keep intermediate files for debugging")


def _check() -> int:
    ok = True
    for exe in ("ffmpeg", "ffprobe"):
        found = shutil.which(exe)
        print(f"{exe:10s} {'OK ' + found if found else 'MISSING'}")
        ok &= bool(found)
    try:
        from .render import find_font
        print(f"{'font':10s} OK {find_font(True)[0]}")
    except RuntimeError as exc:
        print(f"{'font':10s} MISSING ({exc})")
        ok = False
    try:
        import edge_tts  # noqa: F401
        print(f"{'edge-tts':10s} installed")
    except ImportError:
        print(f"{'edge-tts':10s} MISSING (pip install edge-tts)")
        ok = False
    print(f"{'espeak-ng':10s} {'installed (offline fallback)' if shutil.which('espeak-ng') else 'not installed (optional)'}")
    keys = [k for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GROQ_API_KEY",
                        "OPENROUTER_API_KEY", "CEREBRAS_API_KEY") if os.getenv(k)]
    print(f"{'llm keys':10s} {', '.join(keys) if keys else 'none (template script will be used)'}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="shopping_shorts", description="쇼핑쇼츠 자동 생성기")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make", help="make shorts from a product JSON file")
    m.add_argument("--product", required=True, type=Path)
    _common(m)
    c = sub.add_parser("catalog", help="make shorts from the verified Coupang weekly catalog")
    c.add_argument("--catalog", default="config/affiliate/global-weekly-10.json", type=Path)
    c.add_argument("--item", help="catalog item id (default: every enabled item)")
    c.add_argument("--allow-expired-catalog", action="store_true", help="test render outside the weekly lock window")
    _common(c)
    sub.add_parser("check", help="check the local environment")
    a = ap.parse_args(argv)

    if a.cmd == "check":
        return _check()
    try:
        products = load_products(a.product) if a.cmd == "make" else load_from_catalog(a.catalog, a.item, allow_expired=a.allow_expired_catalog)
    except (ProductError, OSError, ValueError) as exc:
        print(f"[input error] {exc}", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    opt = Options(out_root=out, use_llm=not a.no_llm, voice=a.voice, rate=a.rate, max_seconds=a.max_seconds,
                  allow_offline_voice=a.allow_offline_voice, bgm=a.bgm, force=a.force, dry_run=a.dry_run,
                  keep_work=a.keep_work)
    results = [make_short(p, opt) for p in products]
    summary = [{"product_id": r.get("product_id"), "status": r.get("status"), "bundle": r.get("bundle"),
                "error": r.get("error")} for r in results]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    (out / "last_run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if any(r.get("status") == "FAILED" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
