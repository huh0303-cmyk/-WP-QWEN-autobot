"""One product -> one upload-ready bundle. Every step is recorded in manifest.json.

Bundle (out/<YYYYMMDD>_<product-id>/):
  video.mp4 · thumbnail.jpg · subtitles.srt · description.txt · script.json · manifest.json
Status: READY (all gates passed) · NEEDS_REVIEW (offline robot voice used) · FAILED (reason recorded)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import traceback
from dataclasses import dataclass
from pathlib import Path

from . import config, quality, render, script_writer, tts
from .product import Product, fetch_images

KST = dt.timezone(dt.timedelta(hours=9))


@dataclass
class Options:
    out_root: Path
    use_llm: bool = True
    voice: str = config.DEFAULT_VOICE
    rate: str = config.DEFAULT_RATE
    max_seconds: float = config.DEFAULT_MAX_SECONDS
    allow_offline_voice: bool = False
    bgm: Path | None = None
    force: bool = False
    dry_run: bool = False
    dedupe_days: int = 7
    keep_work: bool = False


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ledger(out_root: Path) -> list[dict]:
    p = out_root / "ledger.jsonl"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def description(product: Product, script: script_writer.Script) -> str:
    summary = " ".join(x if x[-1:] in ".!?…" else x + "." for x in script.body[:3])
    parts = [script.title, "", summary]
    if product.affiliate_url:
        parts += ["", f"▶ 제품 정보 보기: {product.affiliate_url}"]
    parts.append("")
    if "coupang" in product.affiliate_url:
        parts.append(config.COUPANG_DISCLOSURE)
    elif product.affiliate_url:
        parts.append("이 영상에는 제휴 링크가 포함되어 있으며, 링크를 통해 구매하면 수수료를 받을 수 있습니다.")
    parts.append(config.PRICE_NOTE)
    if product.is_health:
        parts.append(config.HEALTH_DISCLAIMER)
    tags = []
    for t in script.hashtags + product.hashtags + ["#shorts"]:
        if t.lower() not in [x.lower() for x in tags]:
            tags.append(t)
    parts += ["", " ".join(tags[:8])]
    return "\n".join(parts).strip() + "\n"


def _fit_length(script: script_writer.Script, clips: list[tts.Clip], max_seconds: float, log):
    """Drop trailing body lines (never hook/CTA) until the video fits."""
    def total():
        return sum(c.duration + config.LINE_GAP for c in clips) + config.TAIL_HOLD
    dropped = []
    while total() > max_seconds and len(script.body) > config.BODY_MIN:
        idx = len(script.body)  # clip index of the last body line (hook is 0)
        dropped.append(script.body.pop())
        clips.pop(idx)
    if dropped:
        log(f"[fit] dropped {len(dropped)} line(s) to stay under {max_seconds}s")
    if total() > max_seconds:
        raise RuntimeError(f"narration {total():.1f}s exceeds {max_seconds}s even at minimum length")
    return dropped


def make_short(product: Product, opt: Options, log=print) -> dict:
    today = dt.datetime.now(KST)
    job = opt.out_root / f"{today:%Y%m%d}_{product.id}"
    manifest: dict = {"product_id": product.id, "product_name": product.name, "source": product.source,
                      "created_at": today.isoformat(timespec="seconds"), "status": "FAILED", "steps": {}}
    ledger = _ledger(opt.out_root)
    if not opt.force:
        cutoff = (today - dt.timedelta(days=opt.dedupe_days)).isoformat()
        recent = [r for r in ledger if r.get("product_id") == product.id and r.get("created_at", "") >= cutoff
                  and r.get("status") in ("READY", "NEEDS_REVIEW")]
        if recent:
            log(f"[skip] {product.id}: already made within {opt.dedupe_days} days ({recent[-1]['bundle']})")
            return {"status": "SKIPPED_DUPLICATE", "product_id": product.id, "bundle": recent[-1]["bundle"]}
    if job.exists():
        shutil.rmtree(job)
    work = job / "_work"
    work.mkdir(parents=True)
    try:
        images = fetch_images(product, work / "images")
        manifest["steps"]["images"] = {"count": len(images), "sources": product.images}

        previous = [r.get("script_text", "") for r in ledger if r.get("script_text")]
        script = script_writer.write_script(product, use_llm=opt.use_llm, previous=previous, log=log)
        manifest["steps"]["script"] = {"engine": script.engine, "attempts": script.attempts}
        (job / "script.json").write_text(json.dumps(script.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        if opt.dry_run:
            manifest["status"] = "SCRIPT_ONLY"
            return manifest

        clips = tts.synthesize(script.lines, work / "tts", voice=opt.voice, rate=opt.rate,
                               allow_offline=opt.allow_offline_voice, log=log)
        engines = sorted({c.engine for c in clips})
        manifest["steps"]["tts"] = {"engines": engines, "voice": opt.voice, "rate": opt.rate}
        dropped = _fit_length(script, clips, opt.max_seconds, log)
        if dropped:
            manifest["steps"]["fit"] = {"dropped_lines": dropped}
            (job / "script.json").write_text(json.dumps(script.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

        video = job / "video.mp4"
        price = product.price if (product.show_price and product.price) else ""
        manifest["steps"]["render"] = render.render(
            script_lines=script.lines, header=product.short_name, clips=clips, images=images,
            workdir=work / "render", out_video=video, price=price, health=product.is_health,
            bgm=opt.bgm, seed=int(hashlib.sha1(product.id.encode()).hexdigest()[:8], 16), log=log)

        errs, stats = quality.check_video(video, opt.max_seconds)
        manifest["steps"]["quality"] = {"errors": errs, **stats}
        if errs:
            raise RuntimeError("video quality gate failed: " + "; ".join(errs))

        (job / "description.txt").write_text(description(product, script), encoding="utf-8")
        manifest["upload"] = {"title": script.title, "description_file": "description.txt",
                              "tags": [t.lstrip("#") for t in script.hashtags],
                              "privacy_recommendation": "private_first_then_owner_review"}
        manifest["files"] = {n: _sha256(job / n) for n in ("video.mp4", "thumbnail.jpg", "subtitles.srt", "description.txt")}
        reasons = []
        if "espeak_ng" in engines:
            reasons.append("offline robotic voice used (Edge TTS unavailable)")
        reasons += script.flags
        manifest["status"] = "NEEDS_REVIEW" if reasons else "READY"
        if reasons:
            manifest["review_reasons"] = reasons
        with open(opt.out_root / "ledger.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"product_id": product.id, "created_at": manifest["created_at"],
                                "status": manifest["status"], "bundle": str(job),
                                "script_text": " ".join(script.lines)}, ensure_ascii=False) + "\n")
        log(f"[done] {manifest['status']}: {video} ({stats['duration']}s)")
        return manifest
    except Exception as exc:  # noqa: BLE001 - record failure, let batch continue
        manifest["error"] = f"{type(exc).__name__}: {exc}"
        manifest["traceback"] = traceback.format_exc()[-3000:]
        log(f"[fail] {product.id}: {manifest['error']}")
        return manifest
    finally:
        manifest["bundle"] = str(job)
        (job / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        if not opt.keep_work and manifest.get("status") in ("READY", "NEEDS_REVIEW", "SCRIPT_ONLY"):
            shutil.rmtree(work, ignore_errors=True)
