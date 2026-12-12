"""Strict stock-photo selection before paid generation. No paid matching calls."""
from __future__ import annotations
import hashlib
import html
import json
import os
from pathlib import Path
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse
import requests

CACHE = Path(os.getenv("STOCK_IMAGE_CACHE_DIR", "data/stock_image_cache"))
METADATA = {}
# Persist this file across CI runs (artifact/cache or repository commit) for cross-run protection.
USAGE_LEDGER = Path(os.getenv("STOCK_IMAGE_USAGE_LEDGER", "data/stock_image_usage.json"))

LEDGER_DAYS = 14  # policy: 14-day global duplicate protection
HOSTED_DIR = Path(os.getenv("STOCK_HOSTED_DIR", "assets/tistory_images"))


def _already_hosted(image_key):
    """Cross-run dedup that survives fresh CI checkouts: every stock photo ever used was
    committed as assets/tistory_images/stock-<provider>-<id>-<digest>.jpg, so its presence in
    the checkout means the photo was already published on some site."""
    provider, _, pid = image_key.partition(":")
    try:
        return any(HOSTED_DIR.glob(f"stock-{provider}-{pid}-*"))
    except OSError:
        return False


def _recent_image_ids(days=LEDGER_DAYS):
    try:
        data = json.loads(USAGE_LEDGER.read_text(encoding="utf-8"))
        cutoff = time.time() - days * 86400
        return {str(x["key"]) for x in data if float(x.get("at", 0)) >= cutoff}
    except (OSError, ValueError, TypeError, KeyError):
        return set()

def _record_image_id(key):
    try:
        data = json.loads(USAGE_LEDGER.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            data = []
    except (OSError, ValueError):
        data = []
    cutoff = time.time() - LEDGER_DAYS * 86400
    data = [x for x in data if isinstance(x, dict) and float(x.get("at", 0)) >= cutoff]
    data.append({"key": key, "at": time.time()})
    USAGE_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    temp = USAGE_LEDGER.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    temp.replace(USAGE_LEDGER)

STOP = set("a an the of in on at for and with photo photograph image scene editorial realistic beautiful natural lighting composition close up view illustration about related".split())
SENSITIVE = re.compile(r"\b(war|strike|attack|casualty|cancer|disease|patient|diagnosis|crime|arrest)\b|전쟁|공습|환자|질병|범죄", re.I)


def terms(text):
    return {w.rstrip("s") for w in re.findall(r"[a-zA-Z0-9가-힣]+", text.lower()) if len(w) > 2 and w not in STOP}


def matches(subject, description):
    """Topic relevance check.

    2026-11-22: the old rule required EVERY query term to appear in the photo's
    short alt/tag text, which almost never happens, so both free stages returned
    nothing and articles went out image-less. Now short queries (1-2 terms) must
    match fully, longer ones need at least half of their terms (minimum two).
    A single shared word is never enough ("Seoul skyline" != "New York skyline").
    """
    required = terms(subject)
    if not required:
        return False
    hits = len(required & terms(description))
    needed = len(required) if len(required) <= 2 else max(2, (len(required) + 1) // 2)
    return hits >= needed


def condense_query(query, max_terms=5):
    """Reduce a long 'keyword + full title' string to a short, searchable query."""
    words, seen = [], set()
    for w in re.findall(r"[a-zA-Z0-9가-힣]+", query):
        key = w.lower().rstrip("s")
        if len(w) <= 2 or w.lower() in STOP or key in seen:
            continue
        seen.add(key)
        words.append(w)
        if len(words) >= max_terms:
            break
    return " ".join(words)


def query_variants(query):
    """Full query, then progressively shorter ones (3 words, 2 words, first word)."""
    words = re.findall(r"[a-zA-Z0-9가-힣]+", query)
    out = [query]
    for n in (3, 2, 1):
        if len(words) > n:
            out.append(" ".join(words[:n]))
    # 2026-12-12: prefix-only variants keep the rare place/name word ("Seoul
    # Yeouido", "legal document") that photo alt text almost never contains, so
    # both free providers returned nothing and articles lost the 10 image points
    # of the 70-point gate. Also try other two-word pairs of the query; each pair
    # is still matched strictly on both of its words, so no off-subject photos.
    keep = [w for w in words if len(w) > 2 and w.lower() not in STOP]
    pairs = [f"{a} {b}" for i, a in enumerate(keep[:6]) for b in keep[i + 1:6]]
    for pair in pairs[:15]:
        out.insert(len(out) - 1 if len(words) > 1 else len(out), pair)
    return list(dict.fromkeys(out))


def _search(provider, query, key):
    cache_key = hashlib.sha256(f"{provider}:{query}".encode()).hexdigest()
    path = CACHE / (cache_key + ".json")
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - cached["at"] < 86400:
            return cached["items"]
    except (OSError, ValueError, KeyError):
        pass
    if provider == "Pexels":
        response = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
            params={"query": query, "orientation": "landscape", "size": "large", "per_page": 30}, timeout=12)
        response.raise_for_status()
        items = []
        for p in response.json().get("photos", []):
            w, h = p.get("width", 0), p.get("height", 0)
            if h <= 0 or w < 1000:
                continue
            ratio = w / h
            if ratio < 1.35 or ratio > 2.2:
                continue  # Reject vertical, square, or extreme panorama images
            items.append({
                "id": str(p["id"]), "description": p.get("alt", ""),
                "url": p.get("src", {}).get("large2x") or p.get("src", {}).get("large", ""),
                "source": p.get("url", ""), "author": p.get("photographer", ""),
                "width": w, "height": h
            })
    elif provider == "Pixabay":
        response = requests.get("https://pixabay.com/api/", params={
            "key": key, "q": query, "image_type": "photo", "orientation": "horizontal",
            "safesearch": "true", "min_width": 1000, "min_height": 550, "per_page": 40
        }, timeout=12)
        response.raise_for_status()
        items = []
        for p in response.json().get("hits", []):
            w, h = p.get("imageWidth", 0), p.get("imageHeight", 0)
            if h <= 0 or w < 1000:
                continue
            ratio = w / h
            if ratio < 1.35 or ratio > 2.2:
                continue  # Reject square or vertical images
            items.append({
                "id": str(p["id"]), "description": p.get("tags", ""),
                "url": p.get("largeImageURL", ""), "source": p.get("pageURL", ""),
                "author": p.get("user", ""), "width": w, "height": h
            })
    else:
        response = requests.get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search",
            "gsrnamespace": 6, "gsrsearch": f"filetype:bitmap {query}", "gsrlimit": 20,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600,
        }, headers={"User-Agent": "Korea365-Control/1.0"}, timeout=15)
        response.raise_for_status()
        items = []
        for page in (response.json().get("query", {}).get("pages", {}) or {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            license_name = str((meta.get("LicenseShortName") or {}).get("value") or "").lower()
            if license_name not in {"cc0", "public domain", "pdm"}:
                continue
            items.append({
                "id": str(page.get("pageid") or ""),
                "description": " ".join(filter(None, [str(page.get("title") or "").removeprefix("File:"), str((meta.get("ImageDescription") or {}).get("value") or "")])),
                "url": info.get("thumburl") or info.get("url") or "",
                "source": info.get("descriptionurl") or "",
                "author": str((meta.get("Artist") or {}).get("value") or ""),
                "width": info.get("thumbwidth") or info.get("width") or 0,
                "height": info.get("thumbheight") or info.get("height") or 0,
                "license": str((meta.get("LicenseUrl") or {}).get("value") or "https://creativecommons.org/publicdomain/mark/1.0/"),
            })
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"at": time.time(), "items": items}), encoding="utf-8")
    return items


def find_stock_image(subject, theme="", *, force=False, selected_provider="auto"):
    if not force and os.getenv("STOCK_IMAGES_ENABLED", "false").lower() != "true":
        return None
    # Stock cannot document a particular breaking event or identify a patient.
    if "NEWS ILLUSTRATION ONLY" in theme or SENSITIVE.search(subject + " " + theme):
        return None
    from editorial_topic_scope import stock_query
    query = " ".join(stock_query(subject, theme).split())
    # Callers pass "keyword + full title"; searching with that whole string (and
    # rejecting anything over 100 chars) meant the free stages never ran at all.
    if len(query) > 100 or len(terms(query)) > 6:
        query = condense_query(query)
    if not query or not terms(query):
        print("stock search skipped: no usable query terms")
        return None
    # 2026-11-10 user directive: keep a fixed stock-first order and do not add
    # Wikimedia or any other provider to the four-stage fallback chain.
    providers = [
        ("Pexels", os.getenv("PEXELS_API_KEY", ""), "images.pexels.com", "https://www.pexels.com/license/"),
        ("Pixabay", os.getenv("PIXABAY_KEY", ""), "pixabay.com", "https://pixabay.com/service/license-summary/"),
    ]
    for provider, key, domain, license_url in providers:
        if selected_provider != "auto" and provider.lower() != selected_provider:
            continue
        if not key:
            print(f"stock search unavailable: {provider} key missing")
            continue
        try:
            if True:  # full query first, then shorter variants; each variant must still match strictly (no off-subject photos)
                for q in query_variants(query):
                    for item in _search(provider, q, key):
                        host = urlparse(item["url"]).hostname or ""
                        source_host = urlparse(item["source"]).hostname or ""
                        source_domain = {"Pexels": "pexels.com", "Pixabay": "pixabay.com"}[provider]
                        if not (host == domain or host.endswith("." + domain)):
                            continue
                        if not (source_host == source_domain or source_host.endswith("." + source_domain)):
                            continue
                        if not item["url"].startswith("https://") or not item["source"].startswith("https://"):
                            continue
                        # 1:1 crop makes orientation irrelevant; only require a usable short side.
                        if min(item["width"], item["height"]) < 800:
                            continue
                        # Each query variant is judged by its own terms (2+ terms), so a
                        # shorter, more concrete variant can actually find photos. A
                        # single-word variant is never trusted: it must satisfy the full query.
                        _judge = q if len(terms(q)) >= 2 else query
                        if not matches(_judge, item["description"]):
                            continue
                        image_key = f"{provider.lower()}:{item['id']}"
                        if image_key in _recent_image_ids() or _already_hosted(image_key):
                            continue
                        from stable_image_hosting import host_permanently  # also centre-crops to 1:1
                        stable = host_permanently(item["url"], asset_key=f"stock-{provider.lower()}-{item['id']}")
                        metadata = {**item, "provider": provider, "license": item.get("license") or license_url,
                                    "query": q, "estimated_image_cost_usd": 0, "hosted_url": stable}
                        _record_image_id(image_key)
                        METADATA[stable] = metadata
                        receipt = Path("artifacts/stock-image-receipts.jsonl")
                        receipt.parent.mkdir(parents=True, exist_ok=True)
                        with receipt.open("a", encoding="utf-8") as handle:
                            handle.write(json.dumps(metadata, ensure_ascii=False) + "\n")
                        print(f"stock photo selected: {provider} {item['id']}; image API estimate $0")
                        return stable
        except Exception as exc:
            # Never log the request URL: Pixabay's query includes its secret key.
            status = getattr(getattr(exc, "response", None), "status_code", None)
            print(f"stock search/hosting unavailable: {provider} ({type(exc).__name__}; http_status={status or 'n/a'})")
            continue
        print(f"stock search found no matching photo: {provider} query={query!r}")
    return None


PUBLIC_PHOTO_NOTICE = re.compile(
    r"illustrative\s+stock\s+photo|photo\s+license|"
    r"not\s+a\s+photograph\s+of\s+a\s+specific\s+event|"
    r"stock\s+photo\s*/\s*자료사진|class=[\"']?photo-credit",
    re.I,
)


def contains_public_photo_credit(content):
    """True when internal stock/licensing provenance leaked into reader-visible copy."""
    return bool(PUBLIC_PHOTO_NOTICE.search(html.unescape(str(content or ""))))


def credit_html(url):
    """Never expose stock-provider/licence operations in reader-visible article HTML.

    Rights/source provenance is already persisted by find_stock_image() in
    artifacts/stock-image-receipts.jsonl and must remain internal.  Keeping
    this function as a no-op makes every legacy caller safe without requiring
    each publishing path to remember the rule independently.
    """
    return ""
