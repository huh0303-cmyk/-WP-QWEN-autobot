#!/usr/bin/env python3
"""Blogger only: add one free photo (with ALT text) to recent LIVE posts that have no image.

2026-12-12: every post published that day before PR #409 went out without a photo
(the publish workflows lacked Pillow). This fills them in place: the post stays LIVE,
title/labels/URL stay, only one <img> block is inserted after the first paragraph.
Free sources only (Pexels/Pixabay); the workflow passes no Replicate token.
Every original body is saved to the artifact before it is changed. Default is a dry run.
Env: APPLY_CHANGES, SINCE_KST (YYYY-MM-DD, default today KST), SITE_KEY (optional), LIMIT.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from blogger_free_image import pick_image, insert_image  # noqa: E402
from automation_hub.blogspot_format import image_alt  # noqa: E402

KST = timezone(timedelta(hours=9))
APPLY = os.environ.get("APPLY_CHANGES", "false").lower() == "true"
SITE_KEY = os.environ.get("SITE_KEY", "").strip().lower()
LIMIT = int(os.environ.get("LIMIT", "0") or 0)
SINCE = os.environ.get("SINCE_KST", "").strip() or datetime.now(KST).strftime("%Y-%m-%d")
OUT = ROOT / "artifacts" / "blogger-add-missing-images"
IMG = re.compile(r"<img\b", re.I)


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"], "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def destinations():
    prof = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    for row in prof:
        b = row.get("blogspot", {})
        if b.get("destination_id") and b.get("ready_for_automation") and (not SITE_KEY or row["site_key"].lower() == SITE_KEY):
            theme = b.get("theme") or row.get("wordpress", {}).get("theme") or row["site_key"]
            lang = "ko" if str(row.get("language", "")).lower().startswith("ko") else "en"
            yield row["site_key"], str(b["destination_id"]), theme, lang


def recent_live(h, blog_id):
    start = datetime.fromisoformat(SINCE).replace(tzinfo=KST).isoformat()
    r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts", headers=h,
                     params={"maxResults": 50, "fetchBodies": "true", "status": "LIVE", "startDate": start}, timeout=60)
    r.raise_for_status()
    return r.json().get("items", [])


# Korean blogs have Korean themes, which the stock search can't use (it matches Latin words).
KO_QUERIES = {
    "koreanews": ["Seoul city news", "Korea city street"],
    "kieca": ["university campus students", "international education"],
    "ksa": ["international students campus", "university students studying"],
    "khealth365": ["healthy food nutrition", "balanced meal vegetables"],
    "kwellness_lab": ["morning exercise wellness", "healthy sleep relaxation"],
    "kmedical_job_center": ["nurse hospital training", "medical education"],
    "korea_life_support365": ["family home budget", "community support"],
}


def query_for(title: str, lang: str, theme: str, site: str = "") -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]{2,}", title)
    q = [" ".join(words[:5])] if lang == "en" and words else []
    return q + KO_QUERIES.get(site, []) + [str(theme), "Korea lifestyle"]


def main():
    h = {"Authorization": f"Bearer {token()}"}
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"apply": APPLY, "since_kst": SINCE, "site": SITE_KEY or "all", "seen": 0, "no_image": 0,
               "updated": 0, "skipped": {}, "failed": []}
    log, backups = [], []
    for site, bid, theme, lang in destinations():
        for post in recent_live(h, bid):
            summary["seen"] += 1
            raw = post.get("content", "")
            if IMG.search(raw):
                continue
            summary["no_image"] += 1
            title = post.get("title", "")
            rec = {"site": site, "id": post["id"], "url": post.get("url", ""), "title": title}
            if LIMIT and summary["updated"] >= LIMIT:
                rec["status"] = "not_reached_limit"
                log.append(rec)
                continue
            qs = query_for(title, lang, theme, site)
            found = pick_image(qs[0], alternates=qs[1:], allow_paid_fallback=False,
                               publication_key=f"blogger:{bid}:fill-{post['id']}") if APPLY else {"url": "dry-run", "desc": qs[0]}
            if not found or not found.get("url"):
                rec["status"] = "skipped:no_free_image"
                summary["skipped"]["no_free_image"] = summary["skipped"].get("no_free_image", 0) + 1
                log.append(rec)
                continue
            new = insert_image(raw, found, image_alt(found.get("desc") or qs[0], title, lang))
            if not APPLY:
                rec["status"] = "dry_run"
                summary["updated"] += 1
                log.append(rec)
                continue
            backups.append({"id": post["id"], "url": post.get("url", ""), "title": title, "content": raw})
            (OUT / "backup.json").write_text(json.dumps(backups, ensure_ascii=False), encoding="utf-8")
            r = requests.patch(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/{post['id']}",
                               headers=h, json={"content": new}, timeout=60)
            ok = False
            if r.ok:
                v = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/{post['id']}",
                                 headers=h, params={"view": "ADMIN"}, timeout=40).json()
                ok = (v.get("title") == title and str(v.get("status", "")).upper() == "LIVE"
                      and found["url"] in v.get("content", ""))
            rec.update(status="updated" if ok else f"failed HTTP {r.status_code}", image=found["url"])
            if ok:
                summary["updated"] += 1
            else:
                summary["failed"].append(post["id"])
            log.append(rec)
            time.sleep(0.8)
            if len(summary["failed"]) >= 3:
                break
        if len(summary["failed"]) >= 3:
            print("stopping: 3 failures", flush=True)
            break
    (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    for rec in log:
        print(rec["site"], rec["status"], rec["url"])
    if summary["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
