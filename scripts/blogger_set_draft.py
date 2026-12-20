#!/usr/bin/env python3
"""Blogger only: switch the posts in config/blogger_draft_queue.json from LIVE to DRAFT.

Run only after the owner's yes (2026-12-20 list: the same topic posted again, and English
articles on Korean blogs). Drafting is reversible (publish again in Blogger); nothing is
deleted. Each post's title, URL and body are saved to the artifact first. Default dry run.
Env: APPLY_CHANGES, LIMIT (0 = all), REASON_PREFIX (optional filter), BLOGGER_GOOGLE_*.
"""
from __future__ import annotations

import json
import re
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
APPLY = os.environ.get("APPLY_CHANGES", "false").lower() == "true"
LIMIT = int(os.environ.get("LIMIT", "0") or 0)
PREFIX = os.environ.get("REASON_PREFIX", "").strip()
ROUND = int(os.environ.get("ROUND", "0") or 0)
OUT = ROOT / "artifacts" / "blogger-set-draft"


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"], "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def blog_ids():
    prof = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    return {r["site_key"]: str(r["blogspot"]["destination_id"]) for r in prof
            if r.get("blogspot", {}).get("destination_id")}


def main():
    h = {"Authorization": f"Bearer {token()}"}
    ids = blog_ids()
    queue = json.loads((ROOT / "config/blogger_draft_queue.json").read_text(encoding="utf-8"))["posts"]
    queue = [q for q in queue if (not PREFIX or q["reason"].startswith(PREFIX)) and (not ROUND or q.get("round", 1) == ROUND)]
    OUT.mkdir(parents=True, exist_ok=True)
    log, backups, done = [], [], 0
    for q in queue:
        if LIMIT and done >= LIMIT:
            break
        bid = ids.get(q["site"])
        rec = dict(q)
        if not bid:
            rec["status"] = "skipped:no_blog_id"
            log.append(rec)
            continue
        r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/bypath", headers=h,
                         params={"path": urlparse(q["url"]).path, "view": "ADMIN"}, timeout=40)
        if not r.ok:
            rec["status"] = f"skipped:not_found HTTP {r.status_code}"
            log.append(rec)
            continue
        post = r.json()
        if str(post.get("status", "")).upper() != "LIVE":
            rec["status"] = "skipped:already_" + str(post.get("status", "")).lower()
            log.append(rec)
            continue
        # which publisher made it: the hidden marker comment it left at the top
        m = re.search(r"<!--\s*((?:blogger33|automation-job|london|chrisbot|platform)[^>]{0,80}?)\s*-->", post.get("content", ""), re.I)
        rec["origin"] = m.group(1).split(":")[0] if m else "no_marker"
        rec["published_at"] = post.get("published", "")
        if not APPLY:
            rec["status"] = "dry_run"
            done += 1
            log.append(rec)
            continue
        backups.append({"site": q["site"], "id": post["id"], "url": post.get("url"), "title": post.get("title"),
                        "content": post.get("content", ""), "labels": post.get("labels", [])})
        (OUT / "backup.json").write_text(json.dumps(backups, ensure_ascii=False), encoding="utf-8")
        rv = requests.post(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts/{post['id']}/revert", headers=h, timeout=40)
        ok = rv.ok and str(rv.json().get("status", "")).upper() == "DRAFT"
        rec["status"] = "drafted" if ok else f"failed HTTP {rv.status_code}"
        done += int(ok)
        log.append(rec)
        time.sleep(0.8)
        if sum(1 for x in log if x["status"].startswith("failed")) >= 3:
            break
    (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(json.dumps({"apply": APPLY, "queue": len(queue), "done": done,
                      "statuses": Counter(x["status"].split(" ")[0] for x in log)}, ensure_ascii=False))
    for x in log:
        print(x["status"], x["site"], x.get("origin", ""), x.get("published_at", "")[:16], x["url"])
    if any(x["status"].startswith("failed") for x in log):
        sys.exit(1)


if __name__ == "__main__":
    main()
