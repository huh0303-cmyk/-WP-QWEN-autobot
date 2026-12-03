"""Compare photo content, not URLs, before a WP hero can be reused."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
import hashlib
from urllib.parse import urlparse
from datetime import datetime, timedelta, timezone
from bs4 import BeautifulSoup
import requests
from PIL import Image, ImageOps, ImageStat


def fingerprint(data):
    with Image.open(BytesIO(data)) as original:
        rgb=ImageOps.exif_transpose(original).convert("RGB")
        gray=rgb.convert("L")
        small=list(gray.resize((9,8)).getdata())
        dh=sum((small[y*9+x] > small[y*9+x+1]) << (y*8+x) for y in range(8) for x in range(8))
        pixels=list(gray.resize((8,8)).getdata()); mean=sum(pixels)/64
        ah=sum((p > mean) << i for i,p in enumerate(pixels))
        return {"sha":hashlib.sha256(data).hexdigest(),"dhash":dh,"ahash":ah,"spread":ImageStat.Stat(gray.resize((32,32))).stddev[0]}


def same_photo(a,b):
    if a["sha"] == b["sha"]: return True
    return min(a["spread"],b["spread"]) > 5 and (a["dhash"]^b["dhash"]).bit_count() <= 6 and (a["ahash"]^b["ahash"]).bit_count() <= 6


@lru_cache(maxsize=512)
def image_fingerprint(url):
    if urlparse(url).scheme not in ("http","https"): raise ValueError("Invalid image URL")
    with requests.get(url,timeout=15,stream=True) as response:
        response.raise_for_status()
        if not response.headers.get("Content-Type","").startswith("image/"): raise ValueError("Not an image")
        data=bytearray()
        for chunk in response.iter_content(65536):
            data.extend(chunk)
            if len(data)>12_000_000: raise ValueError("Oversized image")
    return fingerprint(bytes(data))


def recent_posts(site, auth=None):
    """Fetch ALL published posts within the last fifteen days, not just page one."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=15)
    posts = []
    for page in range(1, 101):
        # NOTE: Do NOT pass _fields when requesting _embed: in WordPress Core REST API,
        # specifying _fields strips _embedded sub-resources, making wp:featuredmedia empty!
        r = requests.get(site.rstrip('/') + '/wp-json/wp/v2/posts', auth=auth,
            params={"per_page": 100, "page": page, "status": "publish",
                    "after": cutoff.isoformat(), "_embed": "true"}, timeout=30)
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        batch = r.json()
        if not isinstance(batch, list):
            raise ValueError("Unexpected WordPress post response")
        posts.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Recent post scan exceeded safety page limit")
    # Prevent deadlock when the only post(s) in the 15-day window have no images:
    # widen to the latest 20 published posts so the duplicate-image radar calibrates
    # against real historical editorial photos instead of failing closed forever.
    if posts and not historical_photo_urls(posts):
        r = requests.get(
            site.rstrip('/') + '/wp-json/wp/v2/posts',
            auth=auth,
            params={"per_page": 20, "page": 1, "status": "publish", "_embed": "true"},
            timeout=30,
        )
        if r.ok:
            wider = r.json()
            if isinstance(wider, list) and wider:
                return wider
    return posts

def photo_url(post):
    return next((m.get("source_url","") for m in post.get("_embedded",{}).get("wp:featuredmedia",[]) if isinstance(m,dict)),"")


def historical_photo_urls(posts):
    """Inspect both featured images and editorial inline images, not affiliate product cards."""
    urls = []
    for post in posts:
        featured = photo_url(post)
        if featured:
            urls.append(featured)
        content = post.get("content", {})
        markup = content.get("rendered", "") if isinstance(content, dict) else str(content or "")
        soup = BeautifulSoup(markup, "html.parser")
        for tag in soup.find_all("img"):
            # Product/affiliate image blocks are not editorial hero photos.
            if tag.find_parent(class_=lambda cls: bool(cls and any(
                word in str(cls).lower() for word in ("affiliate", "product", "seoul-mall", "coupang")
            ))):
                continue
            src = tag.get("src", "")
            if src.startswith(("https://", "http://")):
                urls.append(src)
    return list(dict.fromkeys(urls))


def filter_wp_images(site, images, auth=None):
    if not images: return []
    try:
        posts = recent_posts(site, auth)
        urls = historical_photo_urls(posts)
        if posts and not urls:
            raise AssertionError(
                f"IMAGE_GUARD_DIAGNOSTIC_FAILURE: {len(posts)} recent posts found on {site}, "
                f"but 0 historical photo URLs extracted. Radar uncalibrated."
            )
        with ThreadPoolExecutor(max_workers=6) as pool:
            known=list(pool.map(image_fingerprint,urls))
        if posts and not known:
            raise AssertionError(
                f"IMAGE_GUARD_DIAGNOSTIC_FAILURE: {len(posts)} recent posts found on {site}, "
                f"but known fingerprint cache is 0. Radar uncalibrated."
            )
        accepted=[]
        for url in images:
            candidate=image_fingerprint(url)
            if any(same_photo(candidate,old) for old in known):
                print("IMAGE_DUPLICATE_BLOCKED: matching recent photo; continue without this image")
                continue
            accepted.append(url);known.append(candidate)
        return accepted
    except AssertionError:
        raise
    except Exception as exc:
        print(f"IMAGE_CHECK_UNAVAILABLE: {type(exc).__name__}; no unchecked image attached")
        return []


def guard_media_upload(site, image_data, auth=None):
    """Hard gate: verify image bytes or URL against 15-day historical photos.

    Enforces dHash (distance <= 6) and aHash (distance <= 6) check.
    Raises ValueError on duplicate match to completely block REST media upload.
    """
    if isinstance(image_data, (bytes, bytearray)):
        candidate = fingerprint(bytes(image_data))
    elif isinstance(image_data, str) and image_data.startswith(("http://", "https://")):
        candidate = image_fingerprint(image_data)
    else:
        raise ValueError("Invalid image_data: expected bytes or HTTP(S) URL")

    posts = recent_posts(site, auth)
    urls = historical_photo_urls(posts)
    if posts and not urls:
        raise AssertionError(
            f"IMAGE_GUARD_DIAGNOSTIC_FAILURE: {len(posts)} recent posts found on {site}, "
            f"but 0 historical photo URLs extracted. Pre-upload radar uncalibrated."
        )
    with ThreadPoolExecutor(max_workers=6) as pool:
        known = list(pool.map(image_fingerprint, urls))

    if posts and not known:
        raise AssertionError(
            f"IMAGE_GUARD_DIAGNOSTIC_FAILURE: {len(posts)} recent posts found on {site}, "
            f"but known fingerprint cache is 0. Pre-upload radar uncalibrated."
        )

    for old in known:
        if same_photo(candidate, old):
            raise ValueError(
                f"IMAGE_DUPLICATE_VIOLATION: candidate matches recent photo ({old.get('sha', '')[:12]}) "
                f"within 15-day window on {site} (dHash <= 6, aHash <= 6)"
            )
    return True




def strip_leading_inline_image_block(content):
    """Remove a body-leading image-only block when the theme already shows featured_media.

    Limited to the first content block: later editorial and product images remain.
    """
    import re
    if not content:
        return content
    source = content.lstrip()
    patterns = (
        r"^(<figure\b[^>]*>.*?</figure>\s*)",
        r"^(<p\b[^>]*>\s*<img\b[^>]*>\s*</p>\s*)",
        r"^(<img\b[^>]*>\s*)",
    )
    for pattern in patterns:
        match = re.match(pattern, source, flags=re.IGNORECASE | re.DOTALL)
        if match and re.search(r"<img\b", match.group(1), flags=re.IGNORECASE):
            leading_ws = len(content) - len(content.lstrip())
            return content[:leading_ws] + source[match.end():].lstrip()
    return content


def strip_title_duplicate_lead_image(content, title):
    """Remove only a leading inline hero whose ALT exactly matches the post title.

    WordPress themes render featured_media separately. Some article generators
    already embed the same lead image in body HTML, producing two hero images.
    This deliberately narrow rule preserves all later editorial/product images.
    """
    import html
    import re

    if not content or not title:
        return content
    title_key = " ".join(html.unescape(re.sub(r"<[^>]+>", "", str(title))).split()).casefold()
    source = content.lstrip()
    # Only inspect the very first content block; never sweep the full article.
    patterns = (
        r"^(<figure\b[^>]*>.*?</figure>\s*)",
        r"^(<p\b[^>]*>\s*<img\b[^>]*>\s*</p>\s*)",
        r"^(<img\b[^>]*>\s*)",
    )
    for pattern in patterns:
        match = re.match(pattern, source, flags=re.IGNORECASE | re.DOTALL)
        if not match:
            continue
        block = match.group(1)
        image = re.search(r"<img\b[^>]*>", block, flags=re.IGNORECASE | re.DOTALL)
        if not image:
            return content
        alt = re.search(r"""\balt\s*=\s*(['"])(.*?)\1""", image.group(0),
                        flags=re.IGNORECASE | re.DOTALL)
        if not alt:
            return content
        alt_key = " ".join(html.unescape(alt.group(2)).split()).casefold()
        if alt_key == title_key:
            leading_ws = len(content) - len(content.lstrip())
            return content[:leading_ws] + source[match.end():].lstrip()
        return content
    return content

