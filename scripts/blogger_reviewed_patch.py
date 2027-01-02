#!/usr/bin/env python3
"""Exact, reviewed in-place fixes for live Blogger posts (same rules as WordPress).

Config (config/blogger_patches.json): {"patches": [{"site_key", "post_id", "title"?,
"replace": [[old, new], ...], "must_absent": [...]}]}

Posts stay LIVE; nothing is deleted or reverted to draft. Each post's original title
and HTML are saved to artifacts/blogger-patch/ before a write, and read back after.
--mode dump  : print raw title/content of --only "site_key:post_id,..." (read-only)
--mode dry   : report which pairs match, no writes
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
OUT = ROOT / "artifacts" / "blogger-patch"


def token() -> str:
    r = requests.post("https://oauth2.googleapis.com/token", timeout=25, data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def blog_ids() -> dict[str, str]:
    prof = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    return {row["site_key"]: str(row["blogspot"]["destination_id"]) for row in prof
            if (row.get("blogspot") or {}).get("destination_id")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dump", "dry", "apply"], default="dry")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    head = {"Authorization": f"Bearer {token()}"}
    ids = blog_ids()
    OUT.mkdir(parents=True, exist_ok=True)

    def url(key, pid):
        if key not in ids:
            raise SystemExit(f"unknown site_key {key}")
        return f"https://www.googleapis.com/blogger/v3/blogs/{ids[key]}/posts/{pid}"

    if args.mode == "dump":
        for item in [x.strip() for x in args.only.split(",") if x.strip()]:
            key, pid = item.split(":", 1)
            r = requests.get(url(key, pid), headers=head, timeout=60, params={"view": "ADMIN"})
            if not r.ok:
                print(f"DUMP {item} read {r.status_code}")
                continue
            p = r.json()
            print(f"===== DUMP {pid} site={key} status={p.get('status')} published={p.get('published')} link={p.get('url')}")
            print("TITLE:", p.get("title", ""))
            print("CONTENT:")
            print(p.get("content", ""))
            print(f"===== END {pid}")
        return 0

    cfg = json.loads((ROOT / "config/blogger_patches.json").read_text(encoding="utf-8"))
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    report, failed = [], 0
    for patch in cfg["patches"]:
        key, pid = patch["site_key"], str(patch["post_id"])
        if only and f"{key}:{pid}" not in only and pid not in only:
            continue
        r = requests.get(url(key, pid), headers=head, timeout=60, params={"view": "ADMIN"})
        row = {"site_key": key, "id": pid}
        if not r.ok:
            row["error"] = f"read {r.status_code}"; report.append(row); failed += 1
            continue
        post = r.json()
        (OUT / f"backup-{key}-{pid}.json").write_text(json.dumps(
            {"title": post.get("title"), "content": post.get("content"), "status": post.get("status"), "labels": post.get("labels") or [], "url": post.get("url"), "published": post.get("published")},
            ensure_ascii=False), encoding="utf-8")
        if post.get("status") != "LIVE":
            row["error"] = "not live; skipped"; report.append(row); failed += 1
            continue
        label_only = "labels" in patch
        labels = patch.get("labels", [])
        old_labels = post.get("labels") or []
        if label_only:
            if (key != "jobkorea365" or patch.get("title") or patch.get("replace") or
                not isinstance(labels, list) or not (1 <= len(labels) <= 3) or len(set(labels)) != len(labels) or
                not all(isinstance(x, str) and x.strip() == x and x for x in labels) or
                patch.get("expected_labels") != [] or old_labels != [] or
                post.get("title") != patch.get("expected_title") or post.get("url") != patch.get("expected_url")):
                row["error"] = "labels-only precondition failed; no write"; report.append(row); failed += 1
                continue
            row.update(old_labels=old_labels, new_labels=labels, link=post.get("url"))
        title, content = post.get("title", ""), post.get("content", "")
        missing = False
        row["pairs"] = []
        for old, new in patch.get("replace", []):
            n = content.count(old)
            row["pairs"].append({"old": old[:60], "count": n})
            missing = missing or n == 0
            content = content.replace(old, new)
        if patch.get("title"):
            title = patch["title"]
        leftovers = [w for w in patch.get("must_absent", []) if w in content or w in title]
        row.update(old_title=post.get("title"), new_title=title, leftovers=leftovers)
        if missing or leftovers:
            row["error"] = "pair not found or leftovers; not written"; report.append(row); failed += 1
            continue
        if args.mode == "dry":
            row["result"] = "dry-ok"; report.append(row)
            continue
        body = {}
        if title != post.get("title"):
            body["title"] = title
        if content != post.get("content"):
            body["content"] = content
        if label_only:
            body["labels"] = labels
        if not body:
            row["result"] = "nothing-to-change"; report.append(row)
            continue
        w = requests.patch(url(key, pid), headers=head, json=body, timeout=60)
        if not w.ok:
            row["error"] = f"write {w.status_code} {w.text[:200]}"; report.append(row); failed += 1
            continue
        time.sleep(2)
        back = requests.get(url(key, pid), headers=head, timeout=60, params={"view": "ADMIN"}).json()
        ok = back.get("status") == "LIVE" and back.get("title") == title and not any(
            w in back.get("content", "") for w in patch.get("must_absent", []))
        if label_only:
            ok = ok and sorted(back.get("labels") or []) == sorted(labels) and all(back.get(k) == post.get(k) for k in ("title", "content", "url", "published", "status"))
            row["readback_labels"] = back.get("labels") or []
            row["preserved"] = all(back.get(k) == post.get(k) for k in ("title", "content", "url", "published", "status"))
        row["link"] = back.get("url")
        row["result"] = "fixed" if ok else "check"
        failed += 0 if ok else 1
        report.append(row)
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for row in report:
        print(json.dumps(row, ensure_ascii=False))
    print(f"SUMMARY mode={args.mode} posts={len(report)} problems={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
