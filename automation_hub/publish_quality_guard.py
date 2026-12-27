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



# Korea immigration registration rule (2026-12-27). Source:
# https://www.immigration.go.kr/bbs/moj/189/559234/artclView.do
# Limit this to first-registration guides, not routine address changes or
# requests for certificates, which may legitimately mention a community centre.
_FOREIGN_REG = re.compile(r"\b(?:foreigner|foreign(?:er| resident| national)|alien) registration\b|\b(?:resident registration(?: number)?|residence card|ARC)\b|외국인\s*등록(?:증|번호)?|외국인\s*거주\s*등록", re.I)
_INITIAL = re.compile(r"\b(?:newly arriv(?:ed|ing)|new arrivals?|after (?:your |their )?arrival|initial registration|first(?:-time| time)? registration|first (?:residence card|ARC)|within 90 days of (?:entry|arrival))\b|최초\s*(?:외국인\s*)?등록|신규\s*(?:외국인\s*)?등록|입국(?:한 날|일)?(?:로부터|부터| 후| 이후)|처음\s*(?:외국인\s*)?등록", re.I)
_FOREIGNERS = re.compile(r"\bforeign(?:er[s]?| nationals?| residents?| students?| workers?)\b|\baliens?\b|외국인|유학생", re.I)
_LOCAL = re.compile(r"\b(?:community (?:service )?cent(?:er|re)|neighbou?rhood (?:administrative )?cent(?:er|re)|district office|municipal office|local government office|town hall)\b|주민\s*센터|행정\s*복지\s*센터|읍[·ㆍ.]?면[·ㆍ.]?동\s*(?:사무소|주민센터)|구청|시청|동사무소", re.I)
_IMMIGRATION = re.compile(r"\b(?:immigration (?:office|branch|service)|immigration authorities|Korea Immigration Service)\b|출입국\s*(?:[·ㆍㆍㆍ.・/]\s*)?(?:외국인\s*)?(?:관서|사무소|청|출장소)", re.I)
_APPLY = re.compile(r"\b(?:apply|application|submit|visit|file|register|registration|issue|obtain|go to|bring|receive)\b|신청|접수|방문|제출|등록|발급", re.I)
_ADDRESS_ONLY = re.compile(r"\b(?:change of (?:address|residence|place of stay)|address change|moving(?:-in| in) report|report (?:a |your )?new address|certificate of (?:alien|foreigner) registration)\b|체류지\s*변경|주소\s*변경|전입\s*신고|외국인\s*등록\s*사실증명", re.I)
_NEGATION = re.compile(r"\b(?:not|never|cannot|can't|do not|don't|instead of|rather than|as opposed to|wrong|incorrect|myth)\b|아니|않|없|불가|아님|잘못|대신|혼동", re.I)
_REG_NUM = re.compile(r"\b(?:Korean )?resident registration number\b|주민\s*등록\s*번호", re.I)
_DEADLINE = re.compile(r"(?:within|in)\s+(?:90|ninety)\s+days(?:\s+(?:of|from|after))?\s+(?:the date of |your |their )?(?:entry|arrival)|입국(?:한 날|일)?\s*(?:로부터|부터|후|이후)?\s*90\s*일\s*이내", re.I)
_LONG_STAY = re.compile(r"(?:more than|longer than|over|exceed(?:ing|s)?)\s+(?:90|ninety)\s+days|90\s*일\s*(?:을|이)?\s*(?:초과|넘|보다 길)", re.I)
_EXEMPTION = re.compile(r"\b(?:exemptions?|exempt|exceptions?|unless)\b|면제|예외", re.I)
_APPOINTMENT = re.compile(r"\b(?:appointment|book(?:ing)?|reserv(?:e|ation))\b|방문\s*예약|예약", re.I)
_OFFICIAL_LINK = re.compile(r"""href\s*=\s*["']https?://(?:www\.)?(?:immigration\.go\.kr|hikorea\.go\.kr)(?:/|["'])""", re.I)


def foreigner_registration_issues(article_html: str) -> list[str]:
    """Guard primary initial-registration instructions; return actionable rewrite hints."""
    # Preserve boundaries so a legitimate address-change note is not fused with
    # an adjacent initial-registration paragraph.
    from html import unescape
    markup = str(article_html or "").replace("\r", " ").replace("\n", " ")
    text = unescape(re.sub(r"</(?:p|li|h[1-6]|td|th|div|tr)>|<br\s*/?>", "\n", markup, flags=re.I))
    text = re.sub(r"<[^>]+>", " ", text)
    # Scope the strict source/deadline requirement to the opening two blocks of
    # a registration how-to, not an incidental ARC mention in a housing guide.
    blocks = [block.strip() for block in text.splitlines() if block.strip()]
    intro = " ".join(blocks[:2])
    if not (_FOREIGN_REG.search(intro) and _INITIAL.search(intro) and _FOREIGNERS.search(intro)):
        return []
    # An address-change or certificate-only article is not an initial how-to
    # simply because it refers to a card and a newcomer's arrival.
    lead = intro
    if _ADDRESS_ONLY.search(lead) and not re.search(
            r"\binitial (?:foreigner |foreign resident |alien )?registration\b|\bfirst(?:-time| time)? (?:foreigner |foreign resident |alien )?registration\b|최초\s*(?:외국인\s*)?등록|신규\s*(?:외국인\s*)?등록", lead, re.I):
        return []
    problems = []
    sentences = re.split(r"[\n.!?。！？;]+", text)
    for sentence in sentences:
        if _ADDRESS_ONLY.search(sentence) or _NEGATION.search(sentence):
            continue
        if _LOCAL.search(sentence) and _APPLY.search(sentence):
            problems.append("initial foreigner registration must be at the jurisdictional immigration office, not a community/district office; address-change reports are separate")
            break
    for sentence in sentences:
        if _REG_NUM.search(sentence) and _APPLY.search(sentence) and not _NEGATION.search(sentence):
            problems.append("initial foreigner registration gives a foreigner registration number/card, not a Korean resident registration number")
            break
    if not (_IMMIGRATION.search(text) and _DEADLINE.search(text) and _LONG_STAY.search(text)
            and _EXEMPTION.search(text) and _APPOINTMENT.search(text) and re.search(r"\bhi\s*korea\b|하이코리아", text, re.I)
            and _OFFICIAL_LINK.search(markup)):
        problems.append("initial foreigner registration guide must state: intended stay over 90 days, register within 90 days of entry unless exempt; book via HiKorea and apply at jurisdictional immigration office; cite https://www.immigration.go.kr/bbs/moj/189/559234/artclView.do")
    return problems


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
    out.extend(foreigner_registration_issues(text))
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
