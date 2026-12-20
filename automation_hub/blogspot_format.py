"""Blogspot post format v2 (source of truth: huh0303-cmyk/london-2027 blogspot/post_format.py) (AdSense + search). Pure functions: no network, no secrets.

Adds what the current Blogger publisher lacks, without touching the article prose:
  1. add_toc()        - table of contents after the intro, with anchor ids on every <h2>
  2. related_block()  - 3 links to earlier posts on the same blog (internal links help Google crawl/index)
  3. image_alt()      - descriptive ALT text (subject + topic), not just the title
  4. pick_labels()    - 1 fixed category label from the blog's own list + 1 topic label
  5. lead_summary_ok()- first paragraph works as the search snippet (keyword + 80-160 chars)
The Coupang / SeoulMall box stays as it is (owner decision 2026-12-12) and is placed last.
"""
from __future__ import annotations

import html
import re

TOC_TITLE = {"ko": "목차", "en": "In this article"}
RELATED_TITLE = {"ko": "함께 읽으면 좋은 글", "en": "Related reading"}

# One small, stable label set per blog -> clean label pages Google can crawl.
CATEGORY_LABELS = {
    "ktrip365": ["Seoul Travel", "Korea Transport", "Korea Food", "Travel Tips"],
    "kvisa365": ["Work Visa", "Student Visa", "Family Visa", "Immigration Rules"],
    "kfinance365": ["Banking", "Taxes", "Money Transfer", "Personal Finance"],
    "kinvest365": ["Korean Stocks", "ETFs", "Market Data", "Investing Basics"],
    "kinsurance365": ["Health Insurance", "Car Insurance", "Life Insurance", "Claims"],
    "kcrypto365": ["Exchanges", "Crypto Tax", "Regulation", "Market Notes"],
    "krealestate": ["Renting", "Buying", "Housing Policy", "Neighborhoods"],
    "koreataxlaw": ["Income Tax", "Business Tax", "Legal Basics", "Expat Law"],
    "koreawedding": ["Wedding Costs", "Wedding Halls", "Marriage Visa", "Family Life"],
    "studyinkorea": ["Admissions", "Scholarships", "Student Life", "Korean Language"],
    "kstudy365": ["Admissions", "Scholarships", "TOPIK", "Campus Life"],
    "seoul_intl_school_guide": ["International Schools", "Admissions", "Fees", "School Life"],
    "jobinkorea": ["Job Search", "Work Visa", "Workplace", "Salaries"],
    "jobglobal": ["Job Search", "Resumes", "Workplace", "Salaries"],
    "kmedical_job_center": ["Healthcare Jobs", "Licenses", "Training", "Careers"],
    "ktech365": ["Korean Tech", "Gadgets", "AI and Software", "Startups"],
    "kworld365": ["Seoul Life", "Culture", "Events", "Local Guides"],
    "kworld365_kpop": ["K-pop", "K-drama", "Fan Guides", "Concerts"],
    "korea365": ["Living in Korea", "Practical Guides", "Public Services", "Culture"],
    "korea_life_support365": ["Daily Life", "Public Services", "Housing", "Health Care"],
    "koreamedicaltour1": ["Medical Tourism", "Hospitals", "Procedures", "Costs"],
    "khealth365": ["Health", "Nutrition", "Fitness", "Wellness"],
    "kskin365": ["Skin Care", "K-Beauty", "Ingredients", "Routines"],
    "kwellness_lab": ["Wellness", "Nutrition", "Sleep", "Fitness"],
    "kieca": ["Korean Universities", "Admissions", "Scholarships", "Student Support"],
    "kikorea": ["Korea Insights", "Education", "Culture", "Business"],
    "ksa": ["Student Life", "Admissions", "Housing", "Part-time Work"],
    "sis": ["Korean Language", "TOPIK", "Courses", "Study in Korea"],
    "koreanews": ["Korea News", "Economy", "Society", "Policy"],
    "seouljournal": ["Politics", "Economy", "Society", "Opinion"],
}


def _text(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def _slug(s: str, used: set[str]) -> str:
    base = re.sub(r"[^0-9a-z가-힣]+", "-", _text(s).lower()).strip("-")[:40] or "section"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def add_toc(body: str, lang: str = "ko") -> str:
    """Give every <h2> an id and insert a linked table of contents after the first paragraph."""
    if 'class="post-toc"' in body:
        return body
    used: set[str] = set()
    items: list[tuple[str, str]] = []

    def tag(m):
        attrs, inner = m.group(1) or "", m.group(2)
        if re.search(r'\bid=', attrs):
            sid = re.search(r'\bid=["\']([^"\']+)', attrs).group(1)
            new = m.group(0)
        else:
            sid = _slug(inner, used)
            new = f'<h2 id="{sid}"{attrs}>{inner}</h2>'
        items.append((sid, _text(inner)))
        return new

    body = re.sub(r"<h2(\s[^>]*)?>(.*?)</h2>", tag, body, flags=re.I | re.S)
    if len(items) < 3:
        return body
    lis = "".join(f'<li><a href="#{sid}">{html.escape(t)}</a></li>' for sid, t in items)
    toc = (f'<nav class="post-toc" style="margin:1.2rem 0;padding:1rem 1.2rem;border:1px solid #e2e8f0;'
           f'border-radius:8px;background:#fafafa"><p style="margin:0 0 .5rem;font-weight:700">'
           f'{TOC_TITLE.get(lang, TOC_TITLE["en"])}</p><ol style="margin:0;padding-left:1.3rem;line-height:1.8">'
           f'{lis}</ol></nav>')
    m = re.search(r"</p>", body, re.I)
    return body[:m.end()] + "\n" + toc + body[m.end():] if m else toc + body


def related_block(posts: list[dict], current_title: str, lang: str = "ko", limit: int = 3) -> str:
    """posts: earlier LIVE posts of the same blog [{'title','url','labels'}], newest first."""
    picks = [p for p in posts if p.get("url") and p.get("title") and p["title"].strip() != current_title.strip()][:limit]
    if not picks:
        return ""
    lis = "".join(f'<li><a href="{html.escape(p["url"], quote=True)}">{html.escape(p["title"])}</a></li>' for p in picks)
    return (f'<section class="post-related" style="margin:2rem 0;padding:1rem 1.2rem;border-top:2px solid #e2e8f0">'
            f'<p style="margin:0 0 .5rem;font-weight:700">{RELATED_TITLE.get(lang, RELATED_TITLE["en"])}</p>'
            f'<ul style="margin:0;padding-left:1.2rem;line-height:1.8">{lis}</ul></section>')


def choose_related(posts: list[dict], current_title: str, limit: int = 3, seed: str = "") -> list[dict]:
    """2026-12-20 indexing: pick internal links that spread over the whole blog, not only the newest 3.

    - up to 2 posts that share the most content words with the new title (topic links Google can follow)
    - 1 older post (not among the newest 5) so older, uncrawled posts also get a fresh inbound link
    posts: earlier LIVE posts [{'title','url'}], newest first. Deterministic for a given seed.
    """
    import random
    from automation_hub.blogspot_quality_rules import content_words
    pool = [p for p in posts if p.get("url") and p.get("title") and p["title"].strip() != current_title.strip()]
    if not pool:
        return []
    want = content_words(current_title)
    scored = sorted(((len(want & content_words(p["title"])), -i, p) for i, p in enumerate(pool)), key=lambda t: (t[0], t[1]), reverse=True)
    picks = [p for score, _, p in scored if score > 0][: max(0, limit - 1)]
    rng = random.Random(seed or current_title)
    older = [p for p in pool[5:] if p not in picks]
    if older:
        picks.append(rng.choice(older))
    for p in pool:
        if len(picks) >= limit:
            break
        if p not in picks:
            picks.append(p)
    return picks[:limit]


def image_alt(subject: str, title: str, lang: str = "ko") -> str:
    """ALT describes what is in the picture, then ties it to the topic. Max 120 chars."""
    subject = re.sub(r"\s+", " ", (subject or "").strip())
    alt = f"{subject} - {title}" if subject and subject.lower() not in title.lower() else title
    return alt[:120]


def pick_labels(site_key: str, title: str, body: str, model_labels: list[str]) -> list[str]:
    """1 fixed category (best word overlap) + up to 2 topic labels from the writer (3 max)."""
    cats = CATEGORY_LABELS.get(site_key, [])
    text = (title + " " + _text(body)).lower()
    best = max(cats, key=lambda c: sum(text.count(w) for w in c.lower().split()), default="")
    out = [best] if best else []
    for lab in model_labels:
        lab = lab.strip()[:40]
        if lab and lab.lower() not in {x.lower() for x in out}:
            out.append(lab)
        if len(out) >= 3:
            break
    return out[:3] or model_labels[:3]


def lead_summary_ok(body: str, keyword: str) -> list[str]:
    """Blogger cannot set a meta description by API, so the first paragraph is the snippet."""
    m = re.search(r"<p[^>]*>(.*?)</p>", body, re.I | re.S)
    lead = _text(m.group(1)) if m else ""
    issues = []
    if not (80 <= len(lead) <= 220):
        issues.append(f"lead paragraph {len(lead)} chars (want 80-220)")
    if keyword and keyword.lower().split()[0] not in lead.lower():
        issues.append("lead paragraph misses the main keyword")
    return issues


def assemble(body: str, *, lang: str, related: str = "", shop_box: str = "") -> str:
    """Final order: article (with TOC) -> related reading -> shopping box last."""
    return add_toc(body, lang) + ("\n" + related if related else "") + ("\n" + shop_box if shop_box else "")
