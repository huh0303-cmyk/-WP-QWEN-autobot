"""Stock-first image step for Blogger posts.
Stock search order: Pexels -> Pixabay. Paid fallback is delegated to the shared image gateway after both stock sources fail.
Stock photos and generated images are permanently hosted. Failure returns None."""
from __future__ import annotations
import html, json, os, re
from pathlib import Path
from urllib.parse import urlparse
import requests

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get("ARTICLE_RUNTIME_CONFIG", ROOT / "config" / "article-runtime.json"))
UA = {"User-Agent": "Korea365-Control/1.0"}
STOP = set("a an the of in on at for and with to your you guide complete best how what why korea korean".split())


def _key(name: str) -> str:
    v = os.getenv(name, "").strip()
    if v:
        return v
    try:
        return str(json.loads(RUNTIME.read_text(encoding="utf-8")).get(name, "")).strip()
    except (OSError, ValueError):
        return ""


def _words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


def _relevant(query: str, description: str) -> bool:
    """Relaxed: at least one meaningful query word appears in the photo description."""
    q = _words(query)
    return bool(q) and bool(q & _words(description))


def _is_image(url: str) -> bool:
    try:
        r = requests.get(url, headers=UA, timeout=25, stream=True)
        ok = r.status_code == 200 and r.headers.get("content-type", "").lower().startswith("image/")
        r.close()
        return ok
    except requests.RequestException:
        return False



_USED_CACHE: dict = {}


def photo_id_from_url(url: str) -> str:
    m = re.search(r"pexels-photo-(\d+)|/photos/(\d+)/", url or "")
    return (m.group(1) or m.group(2)) if m else ""


def used_photo_ids() -> set[str]:
    """Photo ids already used on any of our Blogger blogs (live scan, cached per process, fail-open).
    Prevents the 'first search hit' picker from putting the same photo on many posts/sites."""
    if "ids" in _USED_CACHE:
        return _USED_CACHE["ids"]
    ids: set[str] = set()
    try:
        cid, sec, ref = (os.environ.get(k) for k in ("BLOGGER_GOOGLE_CLIENT_ID", "BLOGGER_GOOGLE_CLIENT_SECRET", "BLOGGER_GOOGLE_REFRESH_TOKEN"))
        if cid and sec and ref:
            tok = requests.post("https://oauth2.googleapis.com/token", data={"client_id": cid, "client_secret": sec,
                                "refresh_token": ref, "grant_type": "refresh_token"}, timeout=20).json()["access_token"]
            root = Path(__file__).resolve().parents[1]
            prof = json.loads((root / "config/content_engine_profiles.json").read_text(encoding="utf-8"))
            for row in prof["profiles"]:
                bid = (row.get("blogspot") or {}).get("destination_id")
                if not bid:
                    continue
                r = requests.get(f"https://www.googleapis.com/blogger/v3/blogs/{bid}/posts", headers={"Authorization": f"Bearer {tok}"},
                                 params={"maxResults": 500, "fetchBodies": "false", "fetchImages": "true", "status": "LIVE"}, timeout=30)
                if r.ok:
                    for post in r.json().get("items", []):
                        ids.update(filter(None, (photo_id_from_url(i.get("url", "")) for i in post.get("images", []))))
    except Exception as exc:  # never block publishing on the dedup scan
        print(f"used-photo scan unavailable ({type(exc).__name__})")
    _USED_CACHE["ids"] = ids
    return ids


def _pexels_square(p: dict) -> str:
    """Pexels serves imgix-resized files: ask for a centred 1:1 crop directly (no hosting needed)."""
    base = (p.get("src", {}).get("original") or p.get("src", {}).get("large") or "").split("?")[0]
    return f"{base}?auto=compress&cs=tinysrgb&fit=crop&w=1080&h=1080" if base else ""


def _pexels(query: str, exclude=frozenset()):
    key = _key("PEXELS_API_KEY")
    if not key:
        return None
    ordered = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2 and w not in STOP]
    variants = [query, " ".join(ordered[:3]), " ".join(ordered[:2]), (ordered[0] if ordered else "")]
    for q in dict.fromkeys(v for v in variants if v):  # full query first, then progressively looser retries
        r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                         params={"query": q, "per_page": 30}, timeout=15)  # any orientation: the 1:1 crop handles it
        r.raise_for_status()
        for p in r.json().get("photos", []):
            if str(p.get("id")) in exclude or min(p.get("width", 0), p.get("height", 0)) < 800:
                continue
            url = _pexels_square(p)
            if urlparse(url).hostname == "images.pexels.com" and _relevant(q, p.get("alt", "")) and _is_image(url):
                return {"url": url, "provider": "Pexels", "id": str(p["id"]), "desc": p.get("alt", "")}
    return None


def _pixabay(query: str, exclude=frozenset()):
    key = _key("PIXABAY_KEY")
    if not key:
        return None
    ordered = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2 and w not in STOP]
    variants = [query, " ".join(ordered[:3]), " ".join(ordered[:2]), (ordered[0] if ordered else "")]
    for q in dict.fromkeys(v for v in variants if v):
        r = requests.get("https://pixabay.com/api/", params={"key": key, "q": q[:100], "image_type": "photo",
                         "safesearch": "true", "min_width": 800, "min_height": 800, "per_page": 40}, timeout=15)
        r.raise_for_status()
        for p in r.json().get("hits", []):
            if str(p.get("id")) in exclude:
                continue
            url = p.get("largeImageURL", "")
            if urlparse(url).hostname == "pixabay.com" or str(urlparse(url).hostname).endswith(".pixabay.com"):
                if _relevant(q, p.get("tags", "")):  # hosting step centre-crops to 1:1
                    return {"url": url, "provider": "Pixabay", "id": str(p["id"]), "desc": p.get("tags", ""), "needs_hosting": True}
    return None


_pexels.accepts_exclude = True
_pixabay.accepts_exclude = True


def pick_internal_stock_image(query: str, site_key: str = "", destination_id: str = "", used_urls: set | None = None) -> dict | None:
    """Internal free stock fallback: select an approved repository asset."""
    used = set(used_urls or ())
    repo = os.getenv("GITHUB_REPOSITORY", "huh0303-cmyk/-WP-QWEN-autobot")
    base_url = f"https://raw.githubusercontent.com/{repo}/main"

    # 1. Check site's dedicated folder in assets/blogger_images/{destination_id}
    if destination_id:
        site_folder = ROOT / "assets" / "blogger_images" / str(destination_id)
        if site_folder.is_dir():
            candidates = sorted(site_folder.glob("*.*"))
            for cand in candidates:
                if cand.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                    url = f"{base_url}/assets/blogger_images/{destination_id}/{cand.name}"
                    if url not in used:
                        print(f"image_engine_used=internal_stock_dedicated;hosted=true")
                        return {"url": url, "provider": "internal_stock", "id": cand.stem, "desc": query or site_key}

    # 2. Match theme/subject keywords against assets/blogger_images top-level files
    search_words = {w.lower() for w in re.findall(r"[a-z0-9]+", f"{query} {site_key}") if len(w) > 2 and w.lower() not in STOP}
    blogger_dir = ROOT / "assets" / "blogger_images"
    if blogger_dir.is_dir():
        candidates = sorted(blogger_dir.glob("*.*"))
        for cand in candidates:
            if cand.is_file() and cand.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                cand_words = {w.lower() for w in re.findall(r"[a-z0-9]+", cand.name) if len(w) > 2}
                if search_words & cand_words:
                    url = f"{base_url}/assets/blogger_images/{cand.name}"
                    if url not in used:
                        print(f"image_engine_used=internal_stock_theme;hosted=true")
                        return {"url": url, "provider": "internal_stock", "id": cand.stem, "desc": query or site_key}

    # 3. Check assets/tistory_images
    tistory_dir = ROOT / "assets" / "tistory_images"
    if tistory_dir.is_dir():
        candidates = sorted(tistory_dir.glob("*.jpg"))
        for cand in candidates:
            url = f"{base_url}/assets/tistory_images/{cand.name}"
            if url not in used:
                print(f"image_engine_used=internal_stock_general;hosted=true")
                return {"url": url, "provider": "internal_stock", "id": cand.stem, "desc": query or site_key}

    return None


_internal_stock = pick_internal_stock_image


def pick_image(query: str, alternates=(), *, site_key: str = "", destination_id: str = "", used_urls: set | None = None, allow_paid_fallback: bool = True):
    """Use the shared randomized four-provider gateway; fallback to internal stock if external engines return none."""
    from replicate_image_provider import generate_image_url
    import replicate_image_provider as gateway
    from stable_image_hosting import host_permanently
    queries = [q for q in (query, *alternates) if _words(str(q or ""))]
    if not queries:
        return None
    used = set(used_urls or ())
    theme_context = alternates[0] if alternates else (query or "Blogger article")

    # 1. External stock/AI provider search
    for q in queries:
        try:
            source_url = generate_image_url(q, theme=theme_context, mode="auto")
            if not source_url:
                continue
            provider = gateway.last_image_model
            asset_key = "blogger-" + re.sub(r"[^a-z0-9]+", "-", q.lower())[:45] + "-" + __import__("hashlib").sha256(source_url.encode()).hexdigest()[:12]
            hosted = host_permanently(source_url, asset_key=asset_key, folder="blogger_images")
            if hosted and hosted not in used:
                print(f"image_engine_used={provider};hosted=true")
                return {"url": hosted, "provider": provider, "id": asset_key, "desc": q}
        except Exception as exc:
            print(f"image_engine_error={type(exc).__name__}")

    # 2. Internal free stock fallback (repository assets)
    internal = pick_internal_stock_image(query, site_key=site_key, destination_id=destination_id, used_urls=used)
    if internal:
        return internal

    return None


def insert_image(body_html: str, found: dict, alt_text: str) -> str:
    """Place the figure after the first paragraph (or at top). ALT = article title; no visible licence copy."""
    fig = ('<div class="separator" style="clear:both;text-align:center;margin:0 0 1.2em">'
           f'<img src="{html.escape(found["url"], quote=True)}" alt="{html.escape(alt_text, quote=True)}" '
           'style="max-width:100%;height:auto;aspect-ratio:1/1" loading="lazy" width="1080" height="1080"/></div>')
    m = re.search(r"</p>", body_html, re.I)
    return body_html[:m.end()] + "\n" + fig + body_html[m.end():] if m else fig + "\n" + body_html
