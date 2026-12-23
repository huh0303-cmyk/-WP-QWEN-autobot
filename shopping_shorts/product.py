"""Product spec loading, validation and image preparation.

Product facts come only from the operator (JSON file) or from the project's
verified Coupang Partners catalog. Nothing is scraped from shopping sites.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from . import config

ALLOWED_IMAGE_SCHEMES = {"https"}
MIN_IMAGE_SIDE = 300
MAX_IMAGE_BYTES = 15 * 1024 * 1024


class ProductError(ValueError):
    """The product spec is unusable; the job must stop before any rendering."""


@dataclass
class Product:
    id: str
    name: str
    short_name: str
    category: str = ""
    features: list[str] = field(default_factory=list)
    target: str = ""
    price: str = ""
    show_price: bool = False
    affiliate_url: str = ""
    images: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)
    notes: str = ""
    source: str = "operator"

    @property
    def is_health(self) -> bool:
        return self.category.strip().lower() in config.HEALTH_CATEGORIES

    def facts_text(self) -> str:
        """Every fact the script is allowed to rely on."""
        parts = [self.name, self.short_name, self.category, self.target, self.notes, *self.features]
        if self.show_price and self.price:
            parts.append(self.price)
        return "\n".join(p for p in parts if p)


def _slug(text: str) -> str:
    s = re.sub(r"[^0-9A-Za-z가-힣_-]+", "-", text).strip("-").lower()
    return s[:60] or hashlib.sha1(text.encode()).hexdigest()[:10]


def _short_name(name: str, limit: int = 16) -> str:
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) <= limit:
        return name
    words, out = name.split(" "), ""
    for w in words:
        if len((out + " " + w).strip()) > limit:
            break
        out = (out + " " + w).strip()
    return out or name[:limit]


def from_dict(raw: dict, base_dir: Path | None = None) -> Product:
    if not isinstance(raw, dict):
        raise ProductError("product must be a JSON object")
    name = str(raw.get("name") or raw.get("title") or "").strip()
    if not name:
        raise ProductError("product.name is required")
    features = [str(x).strip() for x in (raw.get("features") or []) if str(x).strip()]
    images = [str(x).strip() for x in (raw.get("images") or []) if str(x).strip()]
    if raw.get("image_url"):
        images.append(str(raw["image_url"]).strip())
    if not images:
        raise ProductError(f"{name}: at least one product image is required (local path or https URL)")
    resolved = []
    for img in images:
        if re.match(r"^[a-z]+://", img, re.I):
            if urlparse(img).scheme.lower() not in ALLOWED_IMAGE_SCHEMES:
                raise ProductError(f"{name}: image URL must be https: {img}")
            resolved.append(img)
        else:
            p = Path(img)
            if not p.is_absolute() and base_dir is not None:
                p = (base_dir / p).resolve()
            if not p.is_file():
                raise ProductError(f"{name}: image file not found: {p}")
            resolved.append(str(p))
    url = str(raw.get("affiliate_url") or raw.get("url") or "").strip()
    if url and not url.startswith("https://"):
        raise ProductError(f"{name}: affiliate_url must start with https://")
    tags = [("#" + str(t).lstrip("#").replace(" ", "")) for t in (raw.get("hashtags") or []) if str(t).strip()]
    return Product(
        id=_slug(str(raw.get("id") or name)),
        name=name,
        short_name=str(raw.get("short_name") or _short_name(name)).strip(),
        category=str(raw.get("category") or "").strip(),
        features=features,
        target=str(raw.get("target") or "").strip(),
        price=str(raw.get("price") or "").strip(),
        show_price=bool(raw.get("show_price", False)),
        affiliate_url=url,
        images=resolved,
        hashtags=tags,
        notes=str(raw.get("notes") or "").strip(),
        source=str(raw.get("source") or "operator"),
    )


def load_products(path: Path) -> list[Product]:
    """Accepts a single product object, a list, or {"products": [...]}."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ProductError(f"cannot read product file {path}: {exc}") from exc
    rows = data.get("products") if isinstance(data, dict) and "products" in data else data
    rows = rows if isinstance(rows, list) else [rows]
    return [from_dict(r, Path(path).resolve().parent) for r in rows]


def load_from_catalog(catalog_path: Path, item_id: str | None = None, *, allow_expired: bool = False) -> list[Product]:
    """Adapter for config/affiliate/global-weekly-10.json (verified partner links only).

    The weekly set is only valid inside its lock_window; outside it the owner
    must rotate the set first (or pass allow_expired for a test render)."""
    import datetime as dt

    data = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    window = data.get("lock_window") or {}
    if window and not allow_expired:
        try:
            start = dt.datetime.fromisoformat(window["starts_at"])
            end = dt.datetime.fromisoformat(window["ends_at"])
        except (KeyError, ValueError) as exc:
            raise ProductError(f"catalog lock_window invalid: {exc}") from exc
        now = dt.datetime.now(start.tzinfo)
        if not (start <= now < end):
            raise ProductError(
                f"catalog set {data.get('set_id')} is outside its lock window ({window['starts_at']} ~ "
                f"{window['ends_at']}); rotate the weekly set first, or use --allow-expired-catalog for a test")
    out = []
    for raw in data.get("items", []):
        if item_id and raw.get("id") != item_id:
            continue
        if raw.get("enabled") is not True or raw.get("affiliate_confirmed") is not True:
            continue
        url = str(raw.get("url") or "")
        if not url.startswith("https://link.coupang.com/"):
            continue
        cat = str(raw.get("category") or "")
        out.append(from_dict({
            "id": raw.get("id"),
            "name": raw.get("title") or raw.get("display_title_en"),
            "category": "health" if "health" in cat else ("beauty" if "beauty" in cat else cat),
            "features": raw.get("features_ko") or [],
            "images": [raw.get("image_url")],
            "affiliate_url": url,
            "source": f"catalog:{data.get('set_id', Path(catalog_path).name)}",
        }))
    if item_id and not out:
        raise ProductError(f"catalog item not found or not verified: {item_id}")
    return out


def fetch_images(product: Product, dest: Path, timeout: int = 30) -> list[Path]:
    """Download/copy and validate every image. Unusable images are skipped;
    zero usable images is a hard error."""
    from PIL import Image

    dest.mkdir(parents=True, exist_ok=True)
    good: list[Path] = []
    errors: list[str] = []
    for i, src in enumerate(product.images):
        try:
            if src.startswith("https://"):
                import requests

                r = requests.get(src, timeout=timeout, headers={"User-Agent": "shopping-shorts/1.0"})
                r.raise_for_status()
                if len(r.content) > MAX_IMAGE_BYTES:
                    raise ProductError("image too large")
                blob = r.content
            else:
                blob = Path(src).read_bytes()
            img = Image.open(io.BytesIO(blob))
            img.load()
            if min(img.size) < MIN_IMAGE_SIDE:
                raise ProductError(f"image too small {img.size}")
            img = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
            out = dest / f"img_{i:02d}.png"
            img.save(out)
            good.append(out)
        except Exception as exc:  # noqa: BLE001 - record and continue with other images
            errors.append(f"{src}: {type(exc).__name__}: {exc}")
    if not good:
        raise ProductError("no usable product image: " + "; ".join(errors))
    return good
