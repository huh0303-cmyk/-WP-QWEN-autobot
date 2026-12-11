"""Sites still waiting for AdSense approval carry no product boxes (owner goal, 2026-12-11)."""
import json
import re
from pathlib import Path
from urllib.parse import urlparse

PREAPPROVAL_DOMAINS = frozenset("""
korea365.org jobkoreaglobal.com kworld365.com ktech365.com jobkorea365.com
koreainsurance365.com koreainvest365.com studyinkorea365.com koreataxnlaw.com
koreawedding365.com koreamedicaltour.com oliveyoungkorea.com k-trip365.com kskin365.com
kfinance365.com koreacrypto365.com jobinkorea365.com krealestate365.com k-visa365.com
kstudy365.com kieca-korea.org koreanews365.com
""".split())

_SITES = Path(__file__).resolve().parents[1] / "config/automation_hub_sites.json"
_BLOCKS = (
    ("<!-- LONDON-COUPANG-PARTNERS-START -->", "<!-- LONDON-COUPANG-PARTNERS-END -->"),
    ("<!-- LONDON-AFFILIATE-HEADER-START -->", "<!-- LONDON-AFFILIATE-HEADER-END -->"),
    ("<!-- KHEALTH365-COUPANG-START -->", "<!-- KHEALTH365-COUPANG-END -->"),
    ("<!-- seoulmall-store-widget:v2 -->", "</section>"),
)
_AFFILIATE = re.compile(r"coupang|seoulmall|affiliate|trip\.com|oliveyoung", re.I)


def _host(url):
    return urlparse(url).netloc.lower().removeprefix("www.")


def is_preapproval(site):
    raw = str(site or "").strip()
    if not raw:
        return False
    lowered = raw.lower()
    if "://" in lowered:
        return _host(lowered) in PREAPPROVAL_DOMAINS
    if lowered.removeprefix("www.") in PREAPPROVAL_DOMAINS:
        return True
    data = json.loads(_SITES.read_text(encoding="utf-8"))
    rows = data.get("sites", data) if isinstance(data, dict) else data
    key = lowered.removeprefix("wp_")
    for row in rows:
        if str(row.get("site_id", "")).lower().removeprefix("wp_") == key:
            return _host(str(row.get("url", ""))) in PREAPPROVAL_DOMAINS
    return False


def strip_affiliate(html):
    """Return (clean_html, removed_blocks). Only blocks that look affiliate are removed."""
    removed = []

    def drop(match):
        if not _AFFILIATE.search(match.group(0)):
            return match.group(0)
        removed.append(match.group(0))
        return ""

    clean = html or ""
    for start, end in _BLOCKS:
        clean = re.sub(re.escape(start) + r".*?" + re.escape(end), drop, clean, flags=re.S)
    from .coupang_partners import _remove_managed_affiliate_blocks
    after = _remove_managed_affiliate_blocks(clean)
    if after != clean:
        removed.append("[unmarked affiliate container]")
    return (after.rstrip() if removed else html), removed
