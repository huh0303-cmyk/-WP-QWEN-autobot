"""Preview or remove Coupang/SeoulMall product boxes from live Blogger posts.

Owner decision 2026-12-12: old posts keep their text and stay public; only the
product boxes go. Every changed post's original HTML is saved to artifacts/
before any write. Env: MODE=preview|apply, SITE_KEY (blank = all blogs).
"""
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

MODE = os.environ.get("MODE", "preview")
ONLY = os.environ.get("SITE_KEY", "").strip()
OUT = ROOT / "artifacts"
OUT.mkdir(exist_ok=True)


def visible(html):
    html = re.sub(r"(?s)<(style|script).*?</\1>", " ", html or "")
    return len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html)))


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"], "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=25)
    r.raise_for_status()
    return r.json()["access_token"]


def main():
    headers = {"Authorization": f"Bearer {token()}"}
    profiles = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    blogs = [(row["site_key"], str(row["blogspot"]["destination_id"])) for row in profiles
             if (row.get("blogspot") or {}).get("destination_id") and (not ONLY or row["site_key"] == ONLY)]
    if ONLY and not blogs:
        raise SystemExit(f"unknown SITE_KEY: {ONLY}")
    summary = {"mode": MODE, "blogs": {}, "updated": 0, "failed": []}
    backup = []
    for key, blog_id in blogs:
        posts, page = [], None
        while True:
            params = {"maxResults": 100, "fetchBodies": "true", "status": "LIVE", "fields": "nextPageToken,items(id,url,content)"}
            if page:
                params["pageToken"] = page
            r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts", headers=headers, params=params, timeout=60)
            r.raise_for_status()
            data = r.json()
            posts += data.get("items", [])
            page = data.get("nextPageToken")
            if not page:
                break
        plan, kept = [], 0
        for post in posts:
            new, removed = strip_affiliate(post.get("content", ""))
            if not removed:
                continue
            if visible(new) < 400:
                kept += 1
                continue
            plan.append((post, new))
        summary["blogs"][key] = {"live": len(posts), "to_change": len(plan), "kept_too_short": kept}
        for post, new in plan:
            backup.append({"blog": key, "blog_id": blog_id, "id": post["id"], "url": post.get("url"), "content": post["content"]})
        (OUT / "blogger_strip_backup.json").write_text(json.dumps(backup, ensure_ascii=False), encoding="utf-8")
        if MODE != "apply":
            continue
        for post, new in plan:
            u = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/{post['id']}"
            r = requests.patch(u, headers=headers, json={"content": new}, timeout=60)
            if r.ok:
                summary["updated"] += 1
            else:
                summary["failed"].append({"blog": key, "id": post["id"], "status": r.status_code})
                if len(summary["failed"]) >= 5:
                    break
            time.sleep(1.0)
        if len(summary["failed"]) >= 5:
            break
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
