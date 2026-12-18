#!/usr/bin/env python3
"""Shadow-mode AdSense publish gate for the WordPress path.

Wraps content_quality_gate.evaluate_article and adds the two checks the
2026-12-18 audit found missing on WordPress: title/body language match and
duplicate search-intent titles. Shadow mode only records; it never blocks
publication until the owner flips enforce=True after measuring block rates.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

try:
    from content_quality_gate import evaluate_article
except Exception:  # pragma: no cover
    evaluate_article = None

HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")


def _lang(text: str) -> str:
    h, l = len(HANGUL.findall(text or "")), len(LATIN.findall(text or ""))
    if h == 0 and l == 0:
        return "unknown"
    return "ko" if h > l else "en"


def _intent_key(title: str) -> set[str]:
    stop = {"the", "a", "an", "in", "for", "to", "of", "and", "2026", "2027", "guide", "korea"}
    return {w for w in re.findall(r"[0-9a-z가-힣]{2,}", (title or "").lower()) if w not in stop}


@dataclass
class ShadowResult:
    would_block: bool
    reasons: list[str] = field(default_factory=list)
    quality_score: int | None = None


def check(title: str, body_html: str, site_url: str = "",
          recent_titles: list[str] | None = None, enforce: bool = False) -> ShadowResult:
    reasons: list[str] = []
    plain = re.sub(r"<[^>]+>", " ", body_html or "")
    t_lang, b_lang = _lang(title), _lang(plain[:2000])
    if t_lang != "unknown" and b_lang != "unknown" and t_lang != b_lang:
        reasons.append(f"title/body language mismatch: title={t_lang} body={b_lang}")
    key = _intent_key(title)
    for other in recent_titles or []:
        okey = _intent_key(other)
        if key and okey and len(key & okey) / max(len(key | okey), 1) >= 0.6:
            reasons.append(f"duplicate search intent vs existing title: {other!r}")
            break
    score = None
    if evaluate_article is not None:
        gate = evaluate_article(title, body_html, site_url)
        score = gate.score
        reasons.extend(gate.blockers)
    return ShadowResult(would_block=bool(reasons) and enforce, reasons=reasons, quality_score=score)
