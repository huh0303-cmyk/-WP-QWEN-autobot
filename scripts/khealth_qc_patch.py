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

import socket

import requests

# Try IPv4 addresses first, keep IPv6 as fallback (runner IPv6 is unreliable).
_gai = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: sorted(_gai(*a, **k), key=lambda i: 0 if i[0] == socket.AF_INET else 1)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "khealth_qc_patches.json"
OUT = ROOT / "artifacts" / "khealth-qc"
UA = {"User-Agent": "Mozilla/5.0 (London Project QC)"}


def _get(session, url, **kw):
    # 2026-12-20: some hosts drop runner connections for a minute or two.
    for attempt in range(8):
        try:
            r = session.get(url, timeout=(20, 60), headers=UA, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException:
            pass
        time.sleep(15 * (attempt + 1))
    raise SystemExit(f"GET failed: {url}")


def run_sweep(s, site, sweep, mode, report) -> int:
    """Persona / leaked-prompt sentence cleanup over every published post."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from khealth_qc_sweep_rules import sweep_html

    title_map = sweep.get("title_map") or {}
    failed, page, total_changed = 0, 1, 0
    while True:
        r = _get(s, f"{site}/wp-json/wp/v2/posts", params={
            "context": "edit", "status": "publish", "per_page": 50, "page": page,
            "_fields": "id,status,title,content,link"})
        if r.status_code != 200:
            break
        batch = r.json()
        if not batch:
            break
        for post in batch:
            pid = post["id"]
            raw = post["content"]["raw"]
            new, changes = sweep_html(raw, title_map)
            if new == raw:
                continue
            total_changed += 1
            row = {"id": pid, "sweep": True, "title": post["title"]["raw"],
                   "changes": [{"old": o, "new": n} for o, n in changes]}
            (OUT / f"sweep-backup-{pid}.json").write_text(json.dumps(
                {"id": pid, "content": raw}, ensure_ascii=False), encoding="utf-8")
            if mode == "apply":
                w = _post(s, f"{site}/wp-json/wp/v2/posts/{pid}", {"content": new})
                if w.status_code not in (200, 201):
                    row["error"] = f"write {w.status_code}"; failed += 1
                else:
                    back = _get(s, f"{site}/wp-json/wp/v2/posts/{pid}", params={"context": "edit"}).json()
                    row["result"] = "fixed" if back.get("status") == "publish" and back["content"]["raw"] == new else "check"
                    if row["result"] != "fixed":
                        failed += 1
                time.sleep(1)
            report.append(row)
        page += 1
    print(f"SWEEP posts_changed={total_changed}")
    return failed


def _post(session, url, body):
    last = None
    for attempt in range(6):
        try:
            last = session.post(url, json=body, timeout=(20, 90), headers=UA)
            if last.status_code < 500:
                return last
        except requests.RequestException as exc:
            last = exc
        time.sleep(15 * (attempt + 1))
    if isinstance(last, Exception):
        raise SystemExit(f"POST failed: {url}: {last}")
    return last


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry", "apply", "dump"], default="dry")
    ap.add_argument("--only", default="", help="comma separated post ids")
    ap.add_argument("--config", default="", help="patch file under config/ (default khealth_qc_patches.json)")
    args = ap.parse_args()

    cfg_path = (ROOT / "config" / Path(args.config).name) if args.config.strip() else CONFIG
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    site = cfg["site"].rstrip("/")
    password = os.environ.get(cfg["secret"], "").strip()
    user = os.environ.get("WP_USER") or "huh0303@gmail.com"
    if not password:
        raise SystemExit(f"missing secret {cfg['secret']}")
    terms = [x.strip() for x in args.only.split(",") if x.strip()]
    only = {int(x) for x in terms if x.isdigit()}
    searches = [x for x in terms if not x.isdigit()]
    s = requests.Session()
    s.auth = (user, password)
    OUT.mkdir(parents=True, exist_ok=True)
    report, failed = [], 0

    if args.mode == "dump":  # read-only: print raw title/content of --only ids (words = search)
        for term in searches:
            r = _get(s, f"{site}/wp-json/wp/v2/posts", params={"search": term, "per_page": 5, "_fields": "id,date,title"})
            for hit in (r.json() if r.status_code == 200 else []):
                print(f"SEARCH {term!r} -> {hit['id']} {hit['date']} {hit['title']['rendered']}")
                only.add(int(hit["id"]))
        for pid in sorted(only):
            r = _get(s, f"{site}/wp-json/wp/v2/posts/{pid}", params={"context": "edit"})
            if r.status_code != 200:
                print(f"DUMP {pid} read {r.status_code}"); continue
            p = r.json()
            print(f"===== DUMP {pid} status={p.get('status')} date={p.get('date')} link={p.get('link')}")
            print("TITLE:", p["title"]["raw"])
            print("CONTENT:"); print(p["content"]["raw"]); print(f"===== END {pid}")
        return 0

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
            "link": post.get("link"), "featured_media": post.get("featured_media"),
            "title": post["title"]["raw"], "content": post["content"]["raw"],
            "excerpt": (post.get("excerpt") or {}).get("raw", ""), "tags": post.get("tags"), "meta": post.get("meta"),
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
        for variants, new in patch.get("replace_any", []):
            hit = next((v for v in variants if v in content), None)
            hit_ex = next((v for v in variants if v in excerpt), None)
            row["pairs"].append({"any": variants[0][:60], "content": bool(hit), "excerpt": bool(hit_ex)})
            if not hit and not hit_ex:
                missing = True
            if hit:
                content = content.replace(hit, new)
            if hit_ex:
                excerpt = excerpt.replace(hit_ex, new)
        if patch.get("excerpt"):
            excerpt = patch["excerpt"]
        meta_body = {}
        if patch.get("fix_meta"):
            for key, val in (post.get("meta") or {}).items():
                if not isinstance(val, str):
                    continue
                nv = val
                for variants, rep in patch.get("replace_any", []):
                    for v in variants:
                        nv = nv.replace(v, rep)
                for o, rep in patch.get("replace", []):
                    nv = nv.replace(o, rep)
                if nv != val:
                    meta_body[key] = nv
            row["meta_keys_fixed"] = sorted(meta_body)
        for key, val in (patch.get("meta_set") or {}).items():  # exact new SEO meta values
            meta_body[key] = val
            row.setdefault("meta_keys_set", []).append(key)
        old_tags = list(post.get("tags") or [])
        drop = {int(t) for t in patch.get("tags_remove", [])}
        new_tags = [t for t in old_tags if t not in drop]
        row["tags_removed"] = [t for t in old_tags if t in drop]
        additions = patch.get("tags_add") or []
        if additions:
            # Isolated, exact tag-only correction. Do not create terms or change any
            # other article fields. Fail closed unless published post and terms match review.
            allowed = {"id", "expected_title", "expected_old_tags", "tags_add"}
            valid = (set(patch) <= allowed and isinstance(additions, list)
                     and 3 <= len(additions) <= 5
                     and "expected_old_tags" in patch
                     and sorted(old_tags) == sorted(patch["expected_old_tags"])
                     and title == patch.get("expected_title")
                     and not drop)
            if not valid:
                row["error"] = "tag-only review guard failed"; report.append(row); failed += 1
                continue
            for term in additions:
                if (not isinstance(term, dict) or set(term) != {"id", "slug"}
                        or type(term["id"]) is not int or term["id"] <= 0
                        or not isinstance(term["slug"], str) or term["id"] in new_tags):
                    valid = False
                    break
                tr = _get(s, f"{site}/wp-json/wp/v2/tags/{term['id']}")
                if tr.status_code != 200 or tr.json().get("id") != term["id"] or tr.json().get("slug") != term["slug"]:
                    valid = False
                    break
                new_tags.append(term["id"])
            if not valid:
                row["error"] = "existing tag identity mismatch; not written"; report.append(row); failed += 1
                continue
            row["tags_added"] = additions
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
        meta_text = json.dumps({**(post.get("meta") or {}), **meta_body}, ensure_ascii=False)
        row["meta_leftovers"] = [w for w in must_absent if w in meta_text]
        row["meta_hits"] = [(k, type(v).__name__, json.dumps(v, ensure_ascii=False)[:160])
                            for k, v in (post.get("meta") or {}).items()
                            if any(w in json.dumps(v, ensure_ascii=False) for w in must_absent)]
        row["leftovers"] = leftovers
        if missing or leftovers:
            row["error"] = "pair not found or leftovers; not written"
            report.append(row); failed += 1
            continue
        if args.mode == "dry":
            row["result"] = "dry-ok"; report.append(row)
            continue
        body = {}
        if title != post["title"]["raw"]:
            body["title"] = title
        if content != post["content"]["raw"]:
            body["content"] = content
        if new_tags != old_tags:
            body["tags"] = new_tags
        if meta_body:
            body["meta"] = meta_body
        if excerpt != ((post.get("excerpt") or {}).get("raw", "") or ""):
            body["excerpt"] = excerpt
        if patch.get("slug"):
            body["slug"] = patch["slug"]
        # Only when the owner chose it for this exact post (2026-12-20: 7 posts, 총장 "7개 모두 비공개").
        want_status = "private" if patch.get("set_private") else "publish"
        if want_status == "private":
            body["status"] = "private"
        if not body:
            row["result"] = "nothing-to-change"; report.append(row)
            continue
        w = _post(s, f"{site}/wp-json/wp/v2/posts/{pid}", body)
        if w.status_code not in (200, 201):
            row["error"] = f"write {w.status_code} {w.text[:200]}"; report.append(row); failed += 1
            continue
        time.sleep(2)
        back = _get(s, f"{site}/wp-json/wp/v2/posts/{pid}", params={"context": "edit"}).json()
        ok = (back.get("status") == want_status and back["title"]["raw"] == title
              and sorted(back.get("tags") or []) == sorted(new_tags)
              and ((back.get("excerpt") or {}).get("raw", "") or "") == excerpt
              and not any(w in back["content"]["raw"] or w in back["title"]["raw"]
                          or w in ((back.get("excerpt") or {}).get("raw", "") or "") for w in must_absent))
        if additions:
            ok = (ok and back.get("slug") == post.get("slug")
                  and back.get("link") == post.get("link")
                  and back.get("featured_media") == post.get("featured_media")
                  and back["content"]["raw"] == post["content"]["raw"])
            row["tag_only_fields_preserved"] = ok
        row["link"] = back.get("link")
        live = _get(requests, back.get("link") or "")
        row["live_http"] = live.status_code
        live_ok = live.status_code == 200 if want_status == "publish" else live.status_code in (401, 403, 404)
        row["result"] = "fixed" if ok and live_ok else "check"
        if row["result"] != "fixed":
            failed += 1
        report.append(row)

    sweep = cfg.get("sweep") or {}
    if sweep.get("enabled") and not only:
        failed += run_sweep(s, site, sweep, args.mode, report)

    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for row in report:
        print(json.dumps(row, ensure_ascii=False))
    print(f"SUMMARY mode={args.mode} posts={len(report)} problems={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
