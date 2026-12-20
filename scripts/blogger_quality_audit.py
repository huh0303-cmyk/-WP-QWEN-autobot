#!/usr/bin/env python3
"""Blogger only, READ-ONLY: check every LIVE post of the 32 Blogspot blogs for the problems
the owner asked to remove on 2026-12-20, and count posts per day so a silent blog is caught.

Checks: title problems (past month/year, keyword glued to a sentence, wrong language,
placeholder names), placeholder names in the body, leftover product boxes, missing photo,
very short body, the same topic posted again within 21 days, and days with no post.
Prints one JSON summary per blog and writes artifacts/blogger-quality-audit.json.
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from automation_hub.blogspot_quality_rules import title_problems, body_problems, same_topic, plain  # noqa: E402
from blogger_strip_old_boxes import BOX_SIGNS  # noqa: E402
from automation_hub.coupang_partners import SEOULSHOP_START, SEOULSHOP_END  # noqa: E402


def without_shop_line(body: str) -> str:
    """The one SeoulShop line on every new post is intended, not a leftover box."""
    return re.sub(re.escape(SEOULSHOP_START) + r".*?" + re.escape(SEOULSHOP_END), "", body or "", flags=re.S)

KST = timezone(timedelta(hours=9))
OUT = ROOT / "artifacts" / "blogger-quality-audit.json"
TOPIC_DAYS = int(os.environ.get("TOPIC_DAYS", "21"))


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
        if b.get("destination_id") and b.get("ready_for_automation"):
            yield row["site_key"], str(b["destination_id"]), b.get("url", ""), row.get("language", "en")


def live_posts(h, blog_id):
    items, page = [], None
    while True:
        p = {"maxResults": 500, "fetchBodies": "true", "status": "LIVE"}
        if page:
            p["pageToken"] = page
        r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts", headers=h, params=p, timeout=90)
        r.raise_for_status()
        d = r.json()
        items += d.get("items", [])
        page = d.get("nextPageToken")
        if not page:
            return items


def main():
    h = {"Authorization": f"Bearer {token()}"}
    now = datetime.now(KST)
    report = {"generated_kst": now.isoformat(), "blogs": {}}
    totals = collections.Counter()
    for site, bid, url, lang in destinations():
        posts = live_posts(h, bid)
        rows = []
        for x in posts:
            pub = datetime.fromisoformat(x["published"]).astimezone(KST)
            body = x.get("content", "")
            issues = title_problems(x.get("title", ""), lang, pub.date())
            issues += body_problems(body)
            if BOX_SIGNS.search(without_shop_line(body)):
                issues.append("product_box_left")
            if not re.search(r"<img\b", body, re.I):
                issues.append("no_photo")
            text = plain(body)
            if len(text) < 1200:
                issues.append("short_body")
            if str(lang).lower().startswith("ko"):
                letters = re.findall(r"[A-Za-z가-힣]", text)
                ko_share = round(sum(1 for c in letters if "가" <= c <= "힣") / max(1, len(letters)), 2)
                if ko_share < 0.5:
                    issues.append(f"english_body_on_korean_blog:{ko_share}")
            rows.append({"id": x["id"], "url": x.get("url", ""), "title": x.get("title", ""),
                         "published": pub.isoformat(), "issues": issues})
        rows.sort(key=lambda r: r["published"])
        # same topic again within TOPIC_DAYS: the newer post is the repeat
        recent = [r for r in rows if datetime.fromisoformat(r["published"]) >= now - timedelta(days=60)]
        for i, r in enumerate(recent):
            t = datetime.fromisoformat(r["published"])
            for q in recent[:i]:
                if t - datetime.fromisoformat(q["published"]) <= timedelta(days=TOPIC_DAYS) and same_topic(r["title"], q["title"]):
                    r["issues"].append("same_topic_as:" + q["url"])
                    break
        per_day = collections.Counter(datetime.fromisoformat(r["published"]).date().isoformat() for r in rows)
        last7 = [(now - timedelta(days=d)).date().isoformat() for d in range(7, 0, -1)]
        flagged = [r for r in rows if r["issues"]]
        kinds = collections.Counter(i.split(":")[0] for r in flagged for i in r["issues"])
        totals.update(kinds)
        report["blogs"][site] = {"url": url, "language": lang, "live_posts": len(rows),
                                 "last_post_kst": rows[-1]["published"] if rows else None,
                                 "posts_last7": {d: per_day.get(d, 0) for d in last7},
                                 "issue_counts": dict(kinds), "flagged": flagged}
        print(json.dumps({"blog": site, "live": len(rows), "last": rows[-1]["published"][:16] if rows else None,
                          "last7": [per_day.get(d, 0) for d in last7], "issues": dict(kinds)}, ensure_ascii=False), flush=True)
    report["totals"] = dict(totals)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TOTALS " + json.dumps(dict(totals)))
    # 2026-12-20: daily watch. A post from the last 3 days that breaks a rule fails the run,
    # so a new problem shows up red the next morning instead of piling up for weeks.
    recent_cut = (now - timedelta(days=3)).isoformat()
    serious = ("english_body_on_korean_blog", "english_in_korean_title", "hangul_in_english_title", "past_month",
               "past_year", "placeholder_name", "product_box_left", "keyword_glued_to_sentence", "same_topic_as")
    fresh = [(site, r) for site, b in report["blogs"].items() for r in b["flagged"]
             if r["published"] >= recent_cut and any(i.startswith(serious) for i in r["issues"])]
    silent = [site for site, b in report["blogs"].items()
              if not b["last_post_kst"] or b["last_post_kst"] < (now - timedelta(days=2)).isoformat()]
    for site, r in fresh:
        print("NEW_PROBLEM", site, r["published"][:16], "|", r["title"][:90], "|", ";".join(r["issues"]), "|", r["url"])
    for site in silent:
        print("SILENT_2_DAYS", site, report["blogs"][site]["last_post_kst"])
    for site, b in report["blogs"].items():
        for r in b["flagged"]:
            if any(not i.startswith(("no_photo", "short_body")) for i in r["issues"]):
                print("FLAG", site, r["published"][:10], "|", r["title"][:90], "|", ";".join(i[:90] for i in r["issues"]), "|", r["url"])

    if os.environ.get("FAIL_ON_NEW", "") == "true" and (fresh or silent):
        sys.exit(1)


if __name__ == "__main__":
    main()
