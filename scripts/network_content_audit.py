"""Read-only quality audit of recent posts on every WordPress site and Blogspot blog.

Prints one line per flagged post to the job log (site | id | date | title | reasons)
and saves artifacts/content_audit.json. Nothing is written to any site.
Checks reuse automation_hub.publish_quality_guard (the pre-publish gate), plus:
near-duplicate titles on one site, thin text, leftover Coupang product links,
missing featured image (WordPress) and Korean/English language mismatch.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from html import unescape
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from automation_hub.publish_quality_guard import body_issues, title_issues  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (London Project audit)"}
DAYS = int(os.environ.get("AUDIT_DAYS", "21"))
KST = timezone(timedelta(hours=9))
since = datetime.now(timezone.utc) - timedelta(days=DAYS)


def text_of(html: str) -> str:
    html = re.sub(r"(?s)<(style|script).*?</\1>", " ", html or "")
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def lang_of(text: str) -> str:
    ko = len(re.findall(r"[가-힣]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    return "ko" if ko > en * 0.3 else "en"


def check(site: str, lang: str, posts: list[dict]) -> list[dict]:
    flagged = []
    for i, p in enumerate(posts):
        title = unescape(re.sub(r"<[^>]+>", "", p["title"]))
        body = p["html"]
        txt = text_of(body)
        when = p["date"].astimezone(KST)
        reasons = title_issues(title, lang, now=when) + body_issues(body)
        if len(txt) < (900 if lang == "ko" else 2200):
            reasons.append(f"thin text ({len(txt)} chars)")
        n_cp = len(re.findall(r"link\.coupang\.com", body))
        if n_cp:
            reasons.append(f"{n_cp} Coupang product links left")
        if lang_of(txt) != lang:
            reasons.append(f"body language {lang_of(txt)} on a {lang} site")
        if p.get("featured") == 0:
            reasons.append("no featured image")
        for q in posts[i + 1:]:
            qt = unescape(re.sub(r"<[^>]+>", "", q["title"]))
            if SequenceMatcher(None, title.lower(), qt.lower()).ratio() >= 0.72:
                reasons.append(f"near-duplicate of {q['id']} ({qt[:60]})")
                break
        if reasons:
            flagged.append({"site": site, "id": p["id"], "date": when.strftime("%m-%d %H:%M"),
                            "title": title, "link": p.get("link", ""), "reasons": reasons,
                            "start": txt[:240]})
    return flagged


def wp_posts(url: str) -> list[dict]:
    out, page = [], 1
    while page <= 5:
        r = None
        for attempt in range(4):
            try:
                r = requests.get(f"{url}/wp-json/wp/v2/posts", headers=UA, timeout=(20, 60), params={
                    "per_page": 50, "page": page, "after": since.strftime("%Y-%m-%dT%H:%M:%S"),
                    "_fields": "id,date_gmt,title,content,link,featured_media"})
                break
            except requests.RequestException:
                time.sleep(15 * (attempt + 1))
        if r is None:
            raise RuntimeError("unreachable")
        if r.status_code == 400:
            break
        r.raise_for_status()
        for p in r.json():
            out.append({"id": p["id"], "title": p["title"]["rendered"], "html": p["content"]["rendered"],
                        "link": p["link"], "featured": p.get("featured_media", 0),
                        "date": datetime.fromisoformat(p["date_gmt"]).replace(tzinfo=timezone.utc)})
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            break
        page += 1
    return sorted(out, key=lambda p: p["date"], reverse=True)


def main() -> int:
    report, errors = [], {}
    cfg = json.loads((ROOT / "config/automation_hub_sites.json").read_text(encoding="utf-8"))
    cfg = cfg if isinstance(cfg, list) else cfg["sites"]
    for s in cfg:
        if s["platform"] != "wordpress" or not s.get("enabled", True):
            continue
        try:
            posts = wp_posts(s["url"].rstrip("/"))
        except Exception as exc:  # noqa: BLE001
            errors[s["site_id"]] = type(exc).__name__
            continue
        flagged = check(s["site_id"], (s.get("language") or "en")[:2], posts)
        print(f"== {s['site_id']} posts={len(posts)} flagged={len(flagged)}", flush=True)
        report += flagged

    if os.environ.get("BLOGGER_GOOGLE_REFRESH_TOKEN"):
        tok = requests.post("https://oauth2.googleapis.com/token", timeout=25, data={
            "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
            "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"],
            "grant_type": "refresh_token"}).json()["access_token"]
        head = {"Authorization": f"Bearer {tok}"}
        prof = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))
        for row in prof["profiles"]:
            bid = (row.get("blogspot") or {}).get("destination_id")
            if not bid:
                continue
            key = f"blogger_{row['site_key']}"
            try:
                r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts", headers=head, timeout=60,
                                 params={"maxResults": 60, "status": "LIVE", "orderBy": "published",
                                         "startDate": since.isoformat(), "fields": "items(id,published,title,content,url)"})
                r.raise_for_status()
                posts = [{"id": p["id"], "title": p.get("title", ""), "html": p.get("content", ""),
                          "link": p.get("url", ""),
                          "date": datetime.fromisoformat(p["published"].replace("Z", "+00:00"))}
                         for p in r.json().get("items", [])]
            except Exception as exc:  # noqa: BLE001
                errors[key] = type(exc).__name__
                continue
            lang = lang_of(" ".join(text_of(p["html"])[:400] for p in posts[:5]))
            flagged = check(key, lang, posts)
            print(f"== {key} lang={lang} posts={len(posts)} flagged={len(flagged)}", flush=True)
            report += flagged

    print("\n### FLAGGED POSTS")
    for f in report:
        print(f"{f['site']} | {f['id']} | {f['date']} | {f['title'][:110]} | {'; '.join(f['reasons'])}")
    print("\n### OPENINGS OF POSTS WITH CONTENT PROBLEMS")
    for f in report:
        if any(k in r for r in f["reasons"] for k in ("placeholder", "cells", "glued", "mixed", "headline written", "language", "duplicate")):
            print(f"{f['site']} {f['id']} {f['link']}\n   {f['start']}")
    print(f"\nERRORS {json.dumps(errors)}")
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/content_audit.json").write_text(json.dumps({"errors": errors, "flagged": report},
                                                               ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
