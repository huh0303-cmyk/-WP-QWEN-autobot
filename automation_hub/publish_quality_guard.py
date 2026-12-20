"""Pre-publication checks for problems found on the live network (2026-12-20).

Each check returns a list of plain reasons; an empty list means the item passes.
Found on 2026-12-19/20 and covered here:
  * headline fragments used as keywords ("jobs Mounting evidence", "K-Pop Group")
  * titles that glue a keyword onto a sentence, mix English and Korean, or carry
    a stale month/year ("September 2026" in December)
  * placeholder names left in tables ("Major Label A") and empty table cells
  * the same site publishing twice within minutes
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

KST = timezone(timedelta(hours=9))
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
_SMALL = {"and", "or", "of", "for", "in", "on", "the", "to", "with", "a", "an", "at",
          "by", "vs", "from", "into", "about", "amid", "as", "is", "are", "how", "why",
          "what", "when", "where", "who", "your", "our", "new", "than"}
_GENERIC = {"k-pop", "kpop", "group", "groups", "news", "korea", "korean", "update",
            "updates", "official", "today", "latest", "report", "jobs", "job", "issue",
            "issues", "story", "trend", "trends", "video", "photo", "photos"}
# The letter after the noun must be a capital ("Label A"), never "store a copy".
PLACEHOLDER = re.compile(
    r"\b(?:[Mm]ajor\s+)?(?:Label|Company|Brand|Agency|Group|Artist|Firm|Bank|Hospital|University|School|Product|Store)\s+[A-Z]\b(?![''’]|\.\w)"
    r"|(?i:\[(?:TBD|TBA|placeholder|insert[^\]]*)\]|\bLorem ipsum\b)|\bXX(?:월|일|년)|\bOO(?:병원|대학|회사|기업)")
# Proper adjectives/nouns that may follow a lowercase word in a normal headline.
_PROPER_OK = {"Korean", "Koreans", "K-Pop", "K-pop", "K-Beauty", "K-beauty", "K-Drama", "English",
              "Seoul", "Busan", "Jeju", "Incheon", "Asian", "American", "Chinese", "Japanese", "Vietnamese",
              "TOPIK", "AI", "Hallyu"}


def _now(now=None):
    return (now or datetime.now(KST)).astimezone(KST)


def keyword_issues(keyword: str, now=None) -> list[str]:
    kw = " ".join(str(keyword or "").split())
    if not kw:
        return []
    out = []
    words = kw.split()
    for a, b in zip(words, words[1:]):
        if re.fullmatch(r"[a-z]{3,}", a) and a not in _SMALL and re.fullmatch(r"[A-Z][a-z]{2,}", b):
            out.append("keyword looks like a cut-off headline fragment")
            break
    n = _now(now)
    allowed = {n.month, (n.month % 12) + 1}
    for i, name in enumerate(MONTHS, 1):
        if re.search(rf"\b{name}\b", kw, re.I) and i not in allowed:
            out.append(f"keyword carries a stale month ({name.title()})")
    for y in re.findall(r"(?<!\d)(20\d{2})(?!\d)", kw):
        if int(y) < n.year:
            out.append(f"keyword carries a past year ({y})")
    meaningful = [w for w in re.findall(r"[A-Za-z가-힣0-9-]+", kw.lower()) if w not in _SMALL]
    if meaningful and all(w in _GENERIC for w in meaningful):
        out.append("keyword is too generic to write a specific article")
    return out


def title_issues(title: str, lang: str = "en", now=None) -> list[str]:
    t = " ".join(str(title or "").split())
    out = []
    if not t:
        return ["empty title"]
    words = t.split()
    for a, b, c in zip(words, words[1:], words[2:] + [""]):
        if (re.fullmatch(r"[a-z]{3,}", a) and a not in _SMALL and re.fullmatch(r"[A-Z][a-z]{2,}", b)
                and b not in _PROPER_OK and words.index(a) > 0 and re.fullmatch(r"[a-z]+", c or "x")):
            out.append("keyword glued into the headline")
            break
    has_ko = bool(re.search(r"[가-힣]", t))
    if str(lang).lower().startswith("en") and has_ko:
        out.append("Korean text in an English headline")
    if str(lang).lower().startswith("ko") and re.search(r"(?:\b[A-Za-z][A-Za-z'-]+\b\s+){4,}", t) and has_ko:
        out.append("English phrase mixed into a Korean headline")
    if str(lang).lower().startswith("ko") and not has_ko:
        out.append("Korean site headline written in English")
    n = _now(now)
    allowed = {n.month, (n.month % 12) + 1}
    for i, name in enumerate(MONTHS, 1):
        if re.search(rf"\b{name}\b", t, re.I) and i not in allowed:
            out.append(f"stale month in headline ({name.title()})")
    for m in re.findall(r"(?<!\d)(\d{1,2})월", t):
        if int(m) not in allowed:
            out.append(f"stale month in headline ({m}월)")
    for y in re.findall(r"(?<!\d)(20\d{2})(?!\d)", t):
        if int(y) < n.year:
            out.append(f"past year in headline ({y})")
    return out


def body_issues(html: str) -> list[str]:
    out = []
    text = str(html or "")
    hits = sorted(set(m.group(0) for m in PLACEHOLDER.finditer(text)))
    if hits:
        out.append("placeholder names: " + ", ".join(hits[:5]))
    # A checkbox or a memo column left blank on purpose is fine; a fully blank row or a
    # mostly blank table is not (jobinkorea365 1656: 15 of 15 blank; 1729: one blank row).
    def _blank(cell):
        return "<input" not in cell.lower() and not re.sub(r"<[^>]+>|&nbsp;|\s|-|—|N/?A|TBD", "", cell, flags=re.I)
    cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", text, re.I | re.S)
    empty = [c for c in cells if _blank(c)]
    rows = [re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.I | re.S)
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.I | re.S)]
    blank_rows = [r for r in rows if r and all(_blank(c) for c in r)]
    if blank_rows or (cells and len(empty) * 2 >= len(cells) and len(cells) >= 4):
        out.append(f"{len(empty)} of {len(cells)} table cells are empty ({len(blank_rows)} blank rows)")
    return out


def recent_duplicate(title: str, recent: list[dict], now=None, minutes: int = 180, ratio: float = 0.6) -> list[str]:
    """recent: [{'title': str, 'date_gmt': 'YYYY-MM-DDTHH:MM:SS'}] newest first."""
    n = _now(now).astimezone(timezone.utc)
    out = []
    for row in recent or []:
        try:
            when = datetime.fromisoformat(str(row.get("date_gmt", "")).replace("Z", "")).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        age = (n - when).total_seconds() / 60
        if age < 0 or age > 60 * 24 * 14:
            continue
        other = re.sub(r"<[^>]+>", "", str(row.get("title", "")))
        if age <= minutes:
            out.append(f"site already published {int(age)} minutes ago")
            break
        if SequenceMatcher(None, title.lower(), other.lower()).ratio() >= ratio:
            out.append("near-identical headline published in the last 14 days")
            break
    return out
