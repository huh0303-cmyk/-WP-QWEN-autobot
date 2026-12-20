"""Preview or remove product boxes from one pre-approval WordPress site. Originals are saved first."""
import json
import os
import re
import sys
import time
from html import unescape
from pathlib import Path
from urllib.parse import unquote

import socket

import requests

# 2026-12-20: seven sites failed on 2026-12-12 with "Network is unreachable"
# on their IPv6 route, and forcing IPv4 only then timed out on three others.
# Try IPv4 addresses first but keep IPv6 as a fallback, and retry connects.
_getaddrinfo = socket.getaddrinfo


def _ipv4_first(host, port, family=0, type=0, proto=0, flags=0):
    infos = _getaddrinfo(host, port, family, type, proto, flags)
    return sorted(infos, key=lambda i: 0 if i[0] == socket.AF_INET else 1)


socket.getaddrinfo = _ipv4_first

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automation_hub.adsense_preapproval import PREAPPROVAL_DOMAINS, strip_affiliate

domain = os.environ["SITE"].strip().lower()
mode = os.environ.get("MODE", "preview")
# 2026-12-12 owner decision: product boxes come off every WordPress site,
# including the already-approved K-Health365.
if domain not in PREAPPROVAL_DOMAINS and domain != "k-health365.com":
    raise SystemExit(f"{domain} is not a WordPress site covered by the product-box cleanup")
if not os.environ.get("WP_USER") or not os.environ.get("WP_PASS"):
    raise SystemExit("WP_USER or the site password secret is missing")
base = f"https://{domain}/wp-json/wp/v2/posts"
session = requests.Session()
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
session.mount("https://", HTTPAdapter(max_retries=Retry(total=6, connect=6, read=2, status=0,
                                                         backoff_factor=10, allowed_methods=None)))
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
                                  "_fields": "id,link,content"}, timeout=(20, 90))
    if r.status_code == 400 and page > 1:
        break
    r.raise_for_status()
    posts += r.json()
    if page >= int(r.headers.get("X-WP-TotalPages", 1)):
        break
    page += 1



def norm(url):
    url = unescape(url).split("#")[0].split("?")[0]
    return unquote(url).rstrip("/").lower().replace("http://", "https://").replace("://www.", "://")


def public_links(kind):
    found, page = set(), 1
    while True:
        r = requests.get(f"https://{domain}/wp-json/wp/v2/{kind}",
                         params={"per_page": 100, "page": page, "_fields": "link"}, timeout=90)
        r.raise_for_status()
        found |= {norm(x["link"]) for x in r.json()}
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            return found
        page += 1


known = {norm(p["link"]) for p in posts} | {norm(f"https://{domain}")}
for kind in ("pages", "categories", "tags"):
    known |= public_links(kind)
internal = re.compile(r"https?://(?:www\.)?" + re.escape(domain) + r"(?:/|$)")
anchor = re.compile(r"""<a\b[^>]*?\bhref=(["'])(.*?)\1[^>]*>(.*?)</a>""", re.I | re.S)
status = {}


def is_broken(href):
    url = unescape(href)
    if not internal.match(url) or norm(url) in known:
        return False
    if url not in status:
        try:
            status[url] = requests.get(url, timeout=60).status_code
        except requests.RequestException:
            status[url] = 0
        time.sleep(0.3)
    return status[url] in (404, 410)


plan, skipped = [], []
for p in posts:
    raw = p["content"]["raw"]
    new, removed = strip_affiliate(raw)
    # 2026-12-20: short news briefs (koreanews365) keep a real summary of 140-650 chars;
    # MIN_CHARS lets those lose the box too. Posts left with no text stay untouched.
    if removed and visible(new) < int(os.environ.get("MIN_CHARS") or 800):
        skipped.append({"id": p["id"], "reason": "boxes kept: remaining text too short", "chars": visible(new)})
        new, removed = raw, []
    dead = []

    def unlink(match):
        if not is_broken(match.group(2)):
            return match.group(0)
        dead.append(match.group(2))
        return match.group(3)

    new = anchor.sub(unlink, new)
    if not removed and not dead:
        continue
    plan.append({"id": p["id"], "link": p["link"], "before": raw, "after": new,
                 "boxes": bool(removed), "dead": dead})

(out / f"backup_{domain}.json").write_text(
    json.dumps([{"id": x["id"], "link": x["link"], "content": x["before"]} for x in plan], ensure_ascii=False),
    encoding="utf-8")
summary = {"site": domain, "mode": mode, "published": len(posts), "to_change": len(plan), "skipped": skipped,
           "box_posts": sum(x["boxes"] for x in plan), "broken_links_removed": sum(len(x["dead"]) for x in plan),
           "coupang_links_before": sum(links(x["before"]) for x in plan),
           "coupang_links_after": sum(links(x["after"]) for x in plan),
           "min_chars_after": min((visible(x["after"]) for x in plan), default=None), "updated": 0, "failed": []}
if mode == "apply":
    # 2026-12-12: the host dropped the connection partway through korea365's
    # 189 writes. Retry each write with backoff and pace writes more slowly;
    # a re-run is safe because only posts that still carry boxes are planned.
    for x in plan:
        r = None
        for attempt in range(4):
            try:
                r = session.post(f"{base}/{x['id']}", json={"content": x["after"]}, timeout=90)
                if r.status_code < 500 and r.status_code != 429:
                    break
            except requests.RequestException:
                r = None
            time.sleep(10 * (attempt + 1))
        if r is not None and r.ok:
            summary["updated"] += 1
        else:
            summary["failed"].append({"id": x["id"], "status": getattr(r, "status_code", "connection")})
        if len(summary["failed"]) >= 5:
            break
        time.sleep(2)
print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
if summary["failed"]:
    raise SystemExit(1)
