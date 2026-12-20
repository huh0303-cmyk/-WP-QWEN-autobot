"""Blogspot quality rules shared by the audit, the title fixer and the publish gate.

2026-12-20 owner request: find every problem on the 32 Blogspot blogs, fix it and stop it
from coming back. One set of rules is used everywhere so the gate blocks exactly what the
audit reports. Pure functions, no network.
"""
from __future__ import annotations

import html
import re
from datetime import date

HANGUL = re.compile(r"[가-힣]")
_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}
_MONTHS.update({k[:3]: v for k, v in list(_MONTHS.items())})
_EN_MONTH_YEAR = re.compile(r"\b(" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?\s+(20\d\d)\b", re.I)
_KO_MONTH_YEAR = re.compile(r"(20\d\d)\s*년\s*(\d{1,2})\s*월")
_PAST_YEAR = re.compile(r"\b(20(?:1\d|2[0-5]))\b")
# "What jobs Mounting evidence reveals": a keyword stuck in front of a sentence.
_GLUED = re.compile(r"\b[a-z]{3,}\s+(?!I\b)[A-Z][a-z]{2,}\s+[a-z]{3,}\b")
PLACEHOLDER = re.compile(
    r"\b(?:Major\s+)?(?:Company|Label|Brand|Hospital|University|Agency|Firm|Group|Artist|Clinic|Bank|Store)\s+[A-D]\b(?![\w'’])"
    r"|\[(?:insert|name|date|link|placeholder)[^\]]*\]|\bTBD\b|\blorem ipsum\b|○○|OO(?:병원|대학|회사|은행)|XX월",
    re.I)
STOP = set("a an the and or of to in on for with from by at as is are your you how what why when vs about "
           "korea korean seoul 2026 guide tips new best this that their its into after before".split())


def plain(s: str) -> str:
    s = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def content_words(title: str) -> set[str]:
    words = re.findall(r"[0-9a-z가-힣]+", html.unescape(title or "").casefold())
    return {w.rstrip("s") if len(w) > 4 else w for w in words if w not in STOP and len(w) > 1}


def title_problems(title: str, language: str, on: date) -> list[str]:
    """Problems in a title for a post published (or about to be published) on `on`."""
    t = html.unescape(title or "").strip()
    out = []
    ko = str(language).lower().startswith("ko")
    if _PAST_YEAR.search(t):
        out.append("past_year")
    for m in _EN_MONTH_YEAR.finditer(t):
        if (int(m.group(2)), _MONTHS[m.group(1).lower()]) < (on.year, on.month):
            out.append("past_month")
    for m in _KO_MONTH_YEAR.finditer(t):
        if (int(m.group(1)), int(m.group(2))) < (on.year, on.month):
            out.append("past_month")
    if ko:
        latin_words = re.findall(r"\b[A-Za-z][A-Za-z'’\-]+\b", t)
        if len(latin_words) >= 3:
            out.append("english_in_korean_title")
    else:
        if HANGUL.search(t):
            out.append("hangul_in_english_title")
        if _GLUED.search(t):
            out.append("keyword_glued_to_sentence")
    if PLACEHOLDER.search(t):
        out.append("placeholder_name")
    return list(dict.fromkeys(out))


def body_problems(body_html: str) -> list[str]:
    text = plain(body_html)
    out = []
    m = PLACEHOLDER.search(text)
    if m:
        out.append("placeholder_name:" + m.group(0))
    return out


def same_topic(a: str, b: str, threshold: float = 0.5) -> bool:
    """Two titles that share most of their content words cover the same topic."""
    wa, wb = content_words(a), content_words(b)
    if len(wa) < 3 or len(wb) < 3:
        return False
    return len(wa & wb) / len(wa | wb) >= threshold
