"""Preview or remove product boxes from one pre-approval WordPress site. Originals are saved first."""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automation_hub.adsense_preapproval import PREAPPROVAL_DOMAINS, strip_affiliate

domain = os.environ["SITE"].strip().lower()
mode = os.environ.get("MODE", "preview")
if domain not in PREAPPROVAL_DOMAINS:
    raise SystemExit(f"{domain} is not a pre-approval site")
if not os.environ.get("WP_USER") or not os.environ.get("WP_PASS"):
    raise SystemExit("WP_USER or the site password secret is missing")
base = f"https://{domain}/wp-json/wp/v2/posts"
session = requests.Session()
session.auth = (os.environ["WP_USER"], os.environ["WP_PASS"])
out = Path("artifacts")
out.mkdir(exist_ok=True)


def links(html):
    return len(re.findall(r"link\.coupang\.com|influencers\.coupang\.com", html))


def visible(html):
    html = re.sub(r"(?s)<(style|script).*?</\1>", " ", html)
    return len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html)))


posts, page = [], 1
while True:
    r = session.get(base, params={"context": "edit", "status": "publish", "per_page": 50, "page": page,
                                  "_fields": "id,link,content"}, timeout=90)
    if r.status_code == 400 and page > 1:
        break
    r.raise_for_status()
    posts += r.json()
    if page >= int(r.headers.get("X-WP-TotalPages", 1)):
        break
    page += 1

plan, skipped = [], []
for p in posts:
    raw = p["content"]["raw"]
    new, removed = strip_affiliate(raw)
    if not removed:
        continue
    if visible(new) < 800:
        skipped.append({"id": p["id"], "reason": "remaining text too short", "chars": visible(new)})
        continue
    plan.append({"id": p["id"], "link": p["link"], "before": raw, "after": new})

(out / f"backup_{domain}.json").write_text(
    json.dumps([{"id": x["id"], "link": x["link"], "content": x["before"]} for x in plan], ensure_ascii=False),
    encoding="utf-8")
summary = {"site": domain, "mode": mode, "published": len(posts), "to_change": len(plan), "skipped": skipped,
           "coupang_links_before": sum(links(x["before"]) for x in plan),
           "coupang_links_after": sum(links(x["after"]) for x in plan),
           "min_chars_after": min((visible(x["after"]) for x in plan), default=None), "updated": 0, "failed": []}
if mode == "apply":
    for x in plan:
        r = session.post(f"{base}/{x['id']}", json={"content": x["after"]}, timeout=90)
        if r.ok:
            summary["updated"] += 1
        else:
            summary["failed"].append({"id": x["id"], "status": r.status_code})
        if len(summary["failed"]) >= 5:
            break
        time.sleep(0.5)
print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
if summary["failed"]:
    raise SystemExit(1)
