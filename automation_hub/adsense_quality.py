"""AdSense recovery layer for the sites rejected as "low value content" (2026-12-22).

Sits between the publisher and WordPress: a site-specific writing brief is added to
the persona, and the repeated template blocks are removed from the outgoing post.
koreanews365.com is a newsroom with its own pipeline and is not covered here.
"""
import json
import re

import requests

SITES = {
    "korea365.org": "Stay on practical daily life for foreigners in Korea (housing, bills, ID, banking, public services, visas). No religion, politics or general news.",
    "jobkoreaglobal.com": "Cover one specific job type or visa step per article: who qualifies, documents, order of steps, common rejection reasons.",
    "koreainsurance365.com": "Cover one concrete insurance situation per article: who is eligible, what is paid and excluded, how to claim. Never offer personal consultation.",
    "koreawedding365.com": "Cover marriage procedure, documents, costs and ceremony practice. Do not promote matching, introductions or meeting people.",
    "oliveyoungkorea.com": "Compare products by stated ingredients, skin type and price. This is an independent site, not Olive Young. Never claim to have tested a product.",
}

BRIEF = (
    " EDITORIAL RULES: Answer the reader's exact question in the first paragraph. "
    "Then give what only a careful local guide would: concrete conditions, steps in order, "
    "documents, costs or deadlines, one worked example clearly labelled as an example, "
    "and a comparison table when options differ. "
    "Cite at least two official pages with links and say when they were checked. "
    "Never invent numbers, quotes, personal experience or credentials; leave out what you cannot source. "
    "Write headings specific to this topic, not a reusable template. No filler, no sales language. "
    "Write entirely in English, including every heading."
)

_REPEATED_BLOCKS = ("cta-box", "author-bio")
_DIV_RE = re.compile(r"<(/?)div\b[^>]*>", re.I)


def _host(url):
    return re.sub(r"^https?://(www\.)?", "", (url or "").strip().lower()).split("/")[0]


def apply_brief(sites, personas):
    for site in sites:
        focus = SITES.get(_host(site.get("url")))
        if not focus:
            continue
        persona = personas.setdefault(site["url"], {})
        persona["tone"] = f"{persona.get('tone', '')}.{BRIEF} SITE FOCUS: {focus}"


def _remove_div(html, class_name):
    opening = re.compile(r'<div\b[^>]*class=["\'][^"\']*\b%s\b[^>]*>' % re.escape(class_name), re.I)
    while True:
        start = opening.search(html)
        if not start:
            return html
        depth = 0
        for tag in _DIV_RE.finditer(html, start.start()):
            depth += -1 if tag.group(1) else 1
            if depth == 0:
                html = html[:start.start()] + html[tag.end():]
                break
        else:
            return html  # unbalanced markup: leave it untouched


def clean_content(html):
    for class_name in _REPEATED_BLOCKS:
        html = _remove_div(html, class_name)
    return html.replace("자주 묻는 질문 (FAQ)", "Frequently Asked Questions")


def clean_post(payload):
    payload = dict(payload)
    if isinstance(payload.get("content"), str):
        payload["content"] = clean_content(payload["content"])
    if isinstance(payload.get("tags"), list):
        payload["tags"] = payload["tags"][:5]
    return payload


def _clean_kwargs(url, kwargs):
    if _host(url) not in SITES or "/wp-json/wp/v2/posts" not in url:
        return kwargs
    kwargs = dict(kwargs)
    if isinstance(kwargs.get("json"), dict):
        kwargs["json"] = clean_post(kwargs["json"])
    elif isinstance(kwargs.get("data"), (str, bytes)):
        try:
            body = json.loads(kwargs["data"])
        except ValueError:
            return kwargs
        if isinstance(body, dict):
            kwargs["data"] = json.dumps(clean_post(body)).encode("utf-8")
    return kwargs


def install():
    """Filter every WordPress post write made through requests."""
    original = requests.sessions.Session.request
    if getattr(original, "_adsense_quality", False):
        return

    def request(self, method, url, *args, **kwargs):
        if str(method).upper() in {"POST", "PUT", "PATCH"}:
            kwargs = _clean_kwargs(str(url), kwargs)
        return original(self, method, url, *args, **kwargs)

    request._adsense_quality = True
    requests.sessions.Session.request = request
