#!/usr/bin/env python3
"""Exact, reviewed in-place quality fixes for published WordPress posts.

Reads config/khealth_qc_patches.json. Each patch names one post id, an optional
new title/slug and exact (old, new) text pairs for the raw post content.

Safety rules (owner, 2026-12-12): posts stay published; nothing is deleted or
set private. Every post is backed up (raw title/content/slug) to
artifacts/khealth-qc/ before any write, the write never sends `status`, and
each post is read back and checked after the write.

--mode dry   : only report which pairs match (no writes)
--mode apply : write, then read back
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "khealth_qc_patches.json"
OUT = ROOT / "artifacts" / "khealth-qc"
UA = {"User-Agent": "Mozilla/5.0 (London Project QC)"}


def _get(session, url, **kw):
    for attempt in range(4):
        try:
            r = session.get(url, timeout=60, headers=UA, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (attempt + 1))
    raise SystemExit(f"GET failed: {url}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry", "apply"], default="dry")
    ap.add_argument("--only", default="", help="comma separated post ids")
    args = ap.parse_args()

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    site = cfg["site"].rstrip("/")
    password = os.environ.get(cfg["secret"], "").strip()
    user = os.environ.get("WP_USER") or "huh0303@gmail.com"
    if not password:
        raise SystemExit(f"missing secret {cfg['secret']}")
    only = {int(x) for x in args.only.split(",") if x.strip()}
    s = requests.Session()
    s.auth = (user, password)
    OUT.mkdir(parents=True, exist_ok=True)
    report, failed = [], 0

    for patch in cfg["patches"]:
        pid = int(patch["id"])
        if only and pid not in only:
            continue
        r = _get(s, f"{site}/wp-json/wp/v2/posts/{pid}", params={"context": "edit"})
        if r.status_code != 200:
            report.append({"id": pid, "error": f"read {r.status_code}"}); failed += 1
            continue
        post = r.json()
        (OUT / f"backup-{pid}.json").write_text(json.dumps({
            "id": pid, "status": post.get("status"), "slug": post.get("slug"),
            "title": post["title"]["raw"], "content": post["content"]["raw"],
            "excerpt": (post.get("excerpt") or {}).get("raw", ""), "meta": post.get("meta"),
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        row = {"id": pid, "status": post.get("status"), "old_title": post["title"]["raw"], "pairs": []}
        if post.get("status") != "publish":
            row["error"] = "not published; skipped"; report.append(row); failed += 1
            continue
        content = post["content"]["raw"]
        title = post["title"]["raw"]
        excerpt = (post.get("excerpt") or {}).get("raw", "") or ""
        for old, new in patch.get("replace", []):
            excerpt = excerpt.replace(old, new)
        for old, new in patch.get("excerpt_replace", []):
            excerpt = excerpt.replace(old, new)
        missing = False
        for old, new in patch.get("replace", []):
            n = content.count(old)
            row["pairs"].append({"old": old[:60], "count": n})
            if n == 0:
                missing = True
            content = content.replace(old, new)
        for old, new in patch.get("title_replace", []):
            if old not in title:
                missing = True
                row["pairs"].append({"title_old": old, "count": 0})
            title = title.replace(old, new)
        if patch.get("title"):
            title = patch["title"]
        row["new_title"] = title
        must_absent = patch.get("must_absent", [])
        leftovers = [w for w in must_absent if w in content or w in title or w in excerpt]
        meta_text = json.dumps(post.get("meta") or {}, ensure_ascii=False)
        row["meta_leftovers"] = [w for w in must_absent if w in meta_text]
        row["leftovers"] = leftovers
        if missing or leftovers:
            row["error"] = "pair not found or leftovers; not written"
            report.append(row); failed += 1
            continue
        if args.mode == "dry":
            row["result"] = "dry-ok"; report.append(row)
            continue
        body = {"title": title, "content": content}
        if excerpt != ((post.get("excerpt") or {}).get("raw", "") or ""):
            body["excerpt"] = excerpt
        if patch.get("slug"):
            body["slug"] = patch["slug"]
        w = s.post(f"{site}/wp-json/wp/v2/posts/{pid}", json=body, timeout=90, headers=UA)
        if w.status_code not in (200, 201):
            row["error"] = f"write {w.status_code} {w.text[:200]}"; report.append(row); failed += 1
            continue
        time.sleep(2)
        back = _get(s, f"{site}/wp-json/wp/v2/posts/{pid}", params={"context": "edit"}).json()
        ok = (back.get("status") == "publish" and back["title"]["raw"] == title
              and not any(w in back["content"]["raw"] or w in back["title"]["raw"] for w in must_absent))
        row["link"] = back.get("link")
        live = _get(requests, back.get("link") or "")
        row["live_http"] = live.status_code
        row["result"] = "fixed" if ok and live.status_code == 200 else "check"
        if row["result"] != "fixed":
            failed += 1
        report.append(row)

    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for row in report:
        print(json.dumps(row, ensure_ascii=False))
    print(f"SUMMARY mode={args.mode} posts={len(report)} problems={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
