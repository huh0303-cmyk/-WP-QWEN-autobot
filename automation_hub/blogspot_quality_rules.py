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
_SMALL = set("a an the and or of to in on for with from by at as is are vs into about amid than via per "
             "your our their its how why what when where who new".split())
# "What jobs Mounting evidence reveals": a keyword stuck in front of a sentence.
PLACEHOLDER = re.compile(
    r"\b(?:Major\s+)?(?:Company|Label|Brand|Hospital|University|Agency|Firm|Group|Artist|Clinic|Bank|Store|Exchange)\s+[A-D]\b(?![\w'’-])"
    r"|\[(?:[Ii]nsert|[Nn]ame|[Dd]ate|[Ll]ink|[Pp]laceholder)[^\]]*\]|\bTBD\b|\b[Ll]orem ipsum\b|○○|OO(?:병원|대학|회사|은행)|XX월")


def _glued(t: str) -> bool:
    words = t.split()
    for i in range(1, len(words) - 1):
        a, b, c = words[i], words[i + 1], words[i + 2] if i + 2 < len(words) else ""
        if (re.fullmatch(r"[a-z]{3,}", a) and a not in _SMALL and re.fullmatch(r"[A-Z][a-z]{2,}", b)
                and re.fullmatch(r"[a-z]{3,}", c or "x") and c not in _SMALL):
            return True
    return False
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
        letters = re.findall(r"[A-Za-z가-힣]", t)
        latin = sum(1 for c in letters if c.isascii())
        if letters and latin / len(letters) >= 0.5:
            out.append("english_in_korean_title")
    else:
        if HANGUL.search(t):
            out.append("hangul_in_english_title")
        if _glued(t):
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
    if len(wa & wb) / len(wa | wb) >= threshold:
        return True
    # 2026-12-20 audit: reworded twins ("Domestic Job Boards Versus Multinational Networks" /
    # "Domestic Job Portals Versus Global Networks") slipped under the word overlap test.
    from difflib import SequenceMatcher
    return SequenceMatcher(None, html.unescape(a).casefold(), html.unescape(b).casefold()).ratio() >= 0.72


def korean_share(body_html: str) -> float:
    letters = re.findall(r"[A-Za-z가-힣]", plain(body_html))
    return sum(1 for c in letters if "가" <= c <= "힣") / max(1, len(letters))


# --- Blog language guard (2026-12-20) ---------------------------------------
# 35 English articles sat on the 7 Korean Blogspot blogs (all published 2026-10-05..10).
# Cause: the Korean-only check was added to publish_blogger_33_now.py on 2026-10-06 20:37
# KST, but (1) posts from before that had none, and (2) the VPS runner kept publishing
# from its own older copy of the script until 10-10. Other writers (platform queue
# adapter, one-off publishers, rewrite scripts) never had the check at all.
# Every code path that creates or rewrites a Blogger post now calls this guard.
_LANG_BY_BLOG: dict[str, str] | None = None


def blog_language(blog_id: str) -> str:
    """'ko' or 'en' for a Blogger blog id, from config/content_engine_profiles.json."""
    global _LANG_BY_BLOG
    if _LANG_BY_BLOG is None:
        import json
        from pathlib import Path
        _LANG_BY_BLOG = {}
        try:
            prof = json.loads((Path(__file__).resolve().parents[1] / "config/content_engine_profiles.json")
                              .read_text(encoding="utf-8"))["profiles"]
            for r in prof:
                bid = str(r.get("blogspot", {}).get("destination_id", "") or "")
                if bid:
                    _LANG_BY_BLOG[bid] = "ko" if str(r.get("language", "")).lower().startswith("ko") else "en"
        except (OSError, ValueError, KeyError):
            pass
    return _LANG_BY_BLOG.get(str(blog_id), "")


def language_guard_issues(blog_id: str, title: str, body_html: str) -> list[str]:
    """Reasons a post must not be written to this blog because of its language."""
    lang = blog_language(blog_id)
    if not lang:
        return []
    out = []
    share = korean_share(body_html) if body_html else None
    if lang == "ko":
        if share is not None and share < 0.5:
            out.append(f"Korean blog: article body is only {share:.0%} Korean")
        if title and not HANGUL.search(title):
            out.append("Korean blog: title has no Korean")
    else:
        if title and HANGUL.search(title):
            out.append("English blog: title contains Korean")
        if share is not None and share > 0.2:
            out.append(f"English blog: article body is {share:.0%} Korean")
    return out


class BlogLanguageError(RuntimeError):
    pass


def assert_blog_language(blog_id: str, title: str, body_html: str) -> None:
    issues = language_guard_issues(blog_id, title, body_html)
    if issues:
        raise BlogLanguageError("language guard: " + "; ".join(issues))
