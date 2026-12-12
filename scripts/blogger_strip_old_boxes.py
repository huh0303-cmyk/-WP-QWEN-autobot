#!/usr/bin/env python3
"""Blogger only: remove Coupang / SeoulMall product boxes from EXISTING live posts.

2026-12-12 owner decision: the boxes drew 7,000+ Coupang clicks and no sales while
weighing on AdSense review (the same 13 banner/logo images on all 2,267 posts of the
32 blogs). New posts already end with one SeoulShop line (apply_footer, #399).
Rules: only the product boxes go; article text, title, labels, URL and LIVE status stay.
Nothing is deleted or unpublished. Every original body is saved to the artifact
(kept 90 days) before it is changed. Default is a dry run.
Env: APPLY_CHANGES, SITE_KEY (optional), LIMIT (0 = all), BLOGGER_GOOGLE_* secrets.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from automation_hub.adsense_preapproval import strip_affiliate  # noqa: E402

APPLY = os.environ.get("APPLY_CHANGES", "false").lower() == "true"
SITE_KEY = os.environ.get("SITE_KEY", "").strip().lower()
LIMIT = int(os.environ.get("LIMIT", "0") or 0)
OUT = ROOT / "artifacts" / "blogger-strip-old-boxes"
BOX_SIGNS = re.compile(r"coupangcdn\.com|link\.coupang\.com|influencers\.coupang\.com|seoulmall-|LONDON-COUPANG|"
                       r"LONDON-AFFILIATE|corp\.oliveyoung\.com/img|Trip\.com_logo|news\.coupang\.com", re.I)


def visible(s: str) -> str:
    s = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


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
            yield row["site_key"], str(b["destination_id"])


def live_posts(h, blog_id):
    items, page = [], None
    while True:
        p = {"maxResults": 200, "fetchBodies": "true", "status": "LIVE"}
        if page:
            p["pageToken"] = page
        r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts", headers=h, params=p, timeout=60)
        r.raise_for_status()
        d = r.json()
        items += d.get("items", [])
        page = d.get("nextPageToken")
        if not page:
            return items


def clean_body(raw: str) -> tuple[str, str]:
    """Return (new_body, problem). problem == '' means safe to write."""
    new, removed = strip_affiliate(raw)
    if not removed:
        return raw, "no_box"
    if BOX_SIGNS.search(new):
        return raw, "box_traces_left"
    before, after = visible(raw), visible(new)
    if len(after) < 1200:
        return raw, f"text_too_short_after:{len(after)}"
    # the article text itself must survive: its first and last 300 visible chars stay
    head = visible(re.split(r"<!--\s*LONDON-|<!--\s*seoulmall", raw, maxsplit=1)[0])
    if head[:300] not in after or head[-300:] not in after:
        return raw, "article_text_changed"
    return new, ""


def main():
    h = {"Authorization": f"Bearer {token()}"}
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"apply": APPLY, "site": SITE_KEY or "all", "seen": 0, "with_box": 0, "updated": 0, "skipped": {}, "failed": []}
    log = []
    for site, bid in destinations():
        backups = []
        for post in live_posts(h, bid):
            summary["seen"] += 1
            raw = post.get("content", "")
            new, problem = clean_body(raw)
            if problem == "no_box":
                continue
            summary["with_box"] += 1
            rec = {"site": site, "id": post["id"], "url": post.get("url", ""), "title": post.get("title", ""),
                   "chars_before": len(visible(raw)), "chars_after": len(visible(new))}
            if problem:
                rec["status"] = "skipped:" + problem
                summary["skipped"][problem] = summary["skipped"].get(problem, 0) + 1
            elif LIMIT and summary["updated"] >= LIMIT:
                rec["status"] = "not_reached_limit"
            elif APPLY:
                backups.append({"id": post["id"], "url": post.get("url", ""), "title": post.get("title", ""), "content": raw})
                (OUT / f"backup_{site}.json").write_text(json.dumps(backups, ensure_ascii=False), encoding="utf-8")
                r = requests.patch(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/{post['id']}",
                                   headers=h, json={"content": new}, timeout=60)
                ok = False
                if r.ok:
                    # view=ADMIN: the default reader view omits "status", which made every
                    # successful update read as failed on the first pilot (2026-12-12).
                    v = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/{post['id']}",
                                     headers=h, params={"view": "ADMIN"}, timeout=40).json()
                    ok = (v.get("title") == post.get("title") and str(v.get("status", "")).upper() == "LIVE"
                          and not BOX_SIGNS.search(v.get("content", "")))
                rec["status"] = "updated" if ok else f"failed HTTP {r.status_code}"
                if ok:
                    summary["updated"] += 1
                else:
                    summary["failed"].append(post["id"])
                time.sleep(0.8)
            else:
                rec["status"] = "dry_run"
                summary["updated"] += 1
            log.append(rec)
            if len(summary["failed"]) >= 5:
                break
        print(f"{site}: done ({sum(1 for r in log if r['site'] == site)} with box)", flush=True)
        (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        if len(summary["failed"]) >= 5:
            print("stopping: 5 failures", flush=True)
            break
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
