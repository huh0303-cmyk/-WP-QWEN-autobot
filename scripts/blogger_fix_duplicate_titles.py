#!/usr/bin/env python3
"""Blogger only: give duplicate / near-duplicate post titles a new title written from the post's own text.

2026-12-12 (owner request): Google reads repeated titles across the 32 Blogspot blogs as
duplicate / mass-produced content. Rules:
  - The OLDEST post of each duplicate group keeps its title; newer ones get a new title.
  - Only the title changes (PATCH title). Body, URL, labels and LIVE status stay as they are.
  - Nothing is deleted or unpublished. Old titles are saved to artifacts first.
  - Default is a dry run. APPLY_CHANGES=true writes. LIMIT caps the number of posts written.
Env: APPLY_CHANGES, LIMIT (0 = all), SITE_KEY (optional), BLOGGER_GOOGLE_* secrets, free LLM keys.
"""
from __future__ import annotations

import collections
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
sys.path.insert(0, str(ROOT / "scripts"))
import economy_text  # noqa: E402
from automation_hub.editorial_language_policy import title_cliches  # noqa: E402
from automation_hub.blogspot_quality_rules import title_problems, korean_share  # noqa: E402
from datetime import datetime

APPLY = os.environ.get("APPLY_CHANGES", "false").lower() == "true"
LIMIT = int(os.environ.get("LIMIT", "0") or 0)
SITE_KEY = os.environ.get("SITE_KEY", "").strip().lower()
OUT = ROOT / "artifacts" / "blogger-duplicate-title-fix.json"
HANGUL = re.compile(r"[가-힣]")
STOP = set("a an the and or of to in on for with from by at as is are your you how what vs about korea korean 2026".split())
BANNED_OPEN = re.compile(r"(?i)^\s*(?:how\s+(?:to|do|does|can)|a\s+guide\s+to|understanding|navigating|managing|preparing|exploring|discovering)\b")


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"], "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def plain(s: str) -> str:
    s = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", s or "")
    for a, b in (("<!-- LONDON-COUPANG-PARTNERS-START -->", "<!-- LONDON-COUPANG-PARTNERS-END -->"),):
        s = re.sub(re.escape(a) + ".*?" + re.escape(b), " ", s, flags=re.S)
    s = re.sub(r"(?is)<!-- seoulmall-store-widget.*", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def norm(t: str) -> str:
    return re.sub(r"[^0-9a-z가-힣]+", "", html.unescape(t or "").casefold())


def words(t: str) -> set[str]:
    return {w for w in re.findall(r"[0-9a-z가-힣]+", html.unescape(t or "").casefold()) if w not in STOP and len(w) > 1}


def destinations():
    prof = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    for row in prof:
        b = row.get("blogspot", {})
        if b.get("destination_id") and b.get("ready_for_automation") and (not SITE_KEY or row["site_key"].lower() == SITE_KEY):
            yield row["site_key"], str(b["destination_id"]), b.get("url", ""), row.get("language", "en")


def live_posts(h, blog_id):
    items, page = [], None
    while True:
        p = {"maxResults": 500, "fetchBodies": "true", "status": "LIVE"}
        if page:
            p["pageToken"] = page
        r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts", headers=h, params=p, timeout=60)
        r.raise_for_status()
        d = r.json()
        items += d.get("items", [])
        page = d.get("nextPageToken")
        if not page:
            return items


def flag(posts):
    """posts sorted oldest first -> {post_key: reason}; oldest of each group keeps its title."""
    out, seen_exact, seen_blog = {}, {}, collections.defaultdict(list)
    for p in posts:
        k = (p["site"], p["id"])
        n = norm(p["title"])
        if n and n in seen_exact:
            out[k] = "exact_duplicate_of:" + seen_exact[n]
        else:
            w = words(p["title"])
            for q in seen_blog[p["site"]]:
                wq = words(q["title"])
                if len(w) >= 3 and len(wq) >= 3 and len(w & wq) / len(w | wq) >= 0.8:
                    out[k] = "near_duplicate_of:" + q["url"]
                    break
        if k not in out:
            # 2026-12-20: also retitle titles that break the shared quality rules
            # (past month/year, keyword glued to a sentence, wrong language, placeholder).
            # A Korean blog post whose whole body is English is left for the owner's draft list.
            ko_blog = str(p.get("lang", "")).lower().startswith("ko")
            if not (ko_blog and korean_share(p.get("content", "")) < 0.5):
                when = datetime.fromisoformat(p["published"]).date() if p.get("published") else datetime.now().date()
                probs = title_problems(p["title"], p.get("lang", "en"), when)
                if probs:
                    out[k] = "title_rule:" + ",".join(probs)
        seen_exact.setdefault(n, p["url"])
        seen_blog[p["site"]].append(p)
    return out


def is_ko(p):
    lang = str(p.get("lang", "")).lower()
    return lang.startswith("ko") if lang else bool(HANGUL.search(p["title"]))


def new_title(p, avoid):
    ko = is_ko(p)
    text = plain(p["content"])[:1800]
    heads = [plain(h) for h in re.findall(r"(?is)<h2[^>]*>(.*?)</h2>", p["content"])][:8]
    limit = "38 Korean characters" if ko else "62 characters, Title Case"
    prompt = f"""You are the editor of the blog {p['blog_url']}. This published article needs a new title: its current one duplicates another article or breaks a title rule (wrong language, a keyword stuck in front of a sentence, an old month or year).
Write ONE new title that names what THIS article specifically covers, based only on its text below.
Rules: language {'Korean' if ko else 'English'}; at most {limit}; put the main keyword first; no clickbait, no colon lists like "7 things";
do not start with How to, A guide to, Understanding, Navigating, Managing, Preparing, Exploring; no year other than 2026 (prefer none);
no quotes; do not invent facts or numbers that are not in the text; for news, keep it factual like a headline.
It must be clearly different from these existing titles: {' | '.join(avoid[:25])}
Current title: {p['title']}
Section headings: {' / '.join(heads)}
Article text: {text}
Return only the title."""
    raw = economy_text.generate_text(prompt, temperature=0.6, language="ko" if ko else "en")
    t = re.sub(r"\s+", " ", plain(str(raw)).strip().strip('"“”\'').split("\n")[0]).strip(" .")
    return t


def valid(t, p, used):
    ko = is_ko(p)
    if not t or len(t) < 8 or len(t) > (40 if ko else 70) or bool(HANGUL.search(t)) != ko:
        return "length_or_language"
    if norm(t) in used or norm(t) == norm(p["title"]):
        return "not_unique"
    if BANNED_OPEN.search(t) or re.search(r"\b20(?!26)\d\d\b", t):
        return "banned_opening_or_year"
    nums_old = set(re.findall(r"\d+", plain(p["content"]) + " " + p["title"]))
    if set(re.findall(r"\d+", t)) - nums_old - {"2026"}:
        return "invented_number"
    issues = title_cliches(t)
    if issues:
        return "cliche:" + issues[0][:60]
    probs = title_problems(t, p.get("lang", "ko" if ko else "en"), datetime.now().date())
    return "rule:" + probs[0] if probs else ""


def main():
    h = {"Authorization": f"Bearer {token()}"}
    posts = []
    for site, bid, url, lang in destinations():
        for x in live_posts(h, bid):
            posts.append({"site": site, "blog_id": bid, "blog_url": url, "lang": lang, "id": x["id"], "title": x.get("title", ""),
                          "url": x.get("url", ""), "published": x.get("published", ""), "content": x.get("content", "")})
        time.sleep(0.3)
    posts.sort(key=lambda p: p["published"])
    flagged = flag(posts)
    print(json.dumps({"posts": len(posts), "flagged": len(flagged), "apply": APPLY, "limit": LIMIT}), flush=True)
    used = {norm(p["title"]) for p in posts}
    by_site = collections.defaultdict(list)
    for p in posts:
        by_site[p["site"]].append(p["title"])
    log, written = [], 0
    for p in posts:
        k = (p["site"], p["id"])
        if k not in flagged:
            continue
        if LIMIT and written >= LIMIT:
            break
        rec = {"site": p["site"], "id": p["id"], "url": p["url"], "old": p["title"], "reason": flagged[k]}
        title, why = "", "no_attempt"
        for _ in range(3):
            try:
                title = new_title(p, by_site[p["site"]])
                why = valid(title, p, used)
                if not why:
                    break
            except Exception as exc:  # noqa: BLE001
                why = f"llm_error:{type(exc).__name__}"
                time.sleep(4)
        rec["new"] = title
        if why:
            rec["status"] = "skipped:" + why
        elif APPLY:
            r = requests.patch(f"https://www.googleapis.com/blogger/v3/blogs/{p['blog_id']}/posts/{p['id']}",
                               headers=h, json={"title": title}, timeout=40)
            ok = r.ok and r.json().get("title") == title and str(r.json().get("status", "LIVE")).upper() == "LIVE"
            rec["status"] = "updated" if ok else f"failed HTTP {r.status_code}"
            written += int(ok)
            time.sleep(1.0)
        else:
            rec["status"] = "dry_run"
            written += 1
        if not rec["status"].startswith("skipped"):
            used.add(norm(title))
            by_site[p["site"]].append(title)
        log.append(rec)
        print(f"{rec['status']:<12} {p['site']:<22} {p['title'][:50]} -> {title[:50]}", flush=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps({"apply": APPLY, "results": log}, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"apply": APPLY, "results": log}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"flagged": len(flagged), "done": written, "skipped": sum(r["status"].startswith("skipped") for r in log),
                      "failed": sum(r["status"].startswith("failed") for r in log)}))
    if any(r["status"].startswith("failed") for r in log):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
