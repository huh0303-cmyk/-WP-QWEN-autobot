#!/usr/bin/env python3
"""AdSense '가치가 별로 없는 콘텐츠' 원인 점검 (읽기 전용).

공개 WordPress REST(/wp-json/wp/v2/posts)만 읽는다. 로그인·발행 권한을 쓰지 않고,
글을 고치거나 지우지 않는다. 결과는 글마다 플래그와 권장 조치(KEEP/IMPROVE/MERGE/
UNPUBLISH_CANDIDATE)를 CSV로, 사이트 요약을 JSON으로 남긴다.

권장 조치는 후보일 뿐이다. 비공개·삭제·병합은 총장 확인 후에만 한다.

사용:
  python scripts/wordpress/adsense_value_audit.py --sites koreainsurance365.com korea365.org
  python scripts/wordpress/adsense_value_audit.py --all --out reports/adsense-value-audit
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / "config/wordpress/wp_site_profiles.json"
POLICY = ROOT / "config/wordpress/wp_role_policy.json"

UA = "Mozilla/5.0 (compatible; LondonProjectAdsenseValueAudit/1.0)"

# AI 티가 나는 제목 표현. 근거: 2026-12-06 실측(가치 없음 4곳 제목의 20~30%가 해당).
AI_TITLE_PATTERNS = [
    r"\bcomprehensive\b", r"\bultimate\b", r"\bessential\b", r"\bnavigat(e|ing)\b",
    r"\bunlock(ing)?\b", r"\bin-depth\b", r"\bcomplete guide\b", r"\beverything you need\b",
    r"\bkey insights?\b", r"\bdeep dive\b", r"\bregulatory\b", r"\bframework\b",
    r"\bstandards?\b", r"\bcompliance\b", r"\binstitutional\b", r"\blandscape\b",
    r"\bstatutory\b", r"\bprovisions?\b", r"\bdemystif", r"\bmaster(ing)?\b",
    r"완벽 가이드", r"총정리", r"모든 것", r"알아보자",
]
AI_BODY_PATTERNS = [
    r"in conclusion", r"it is important to note", r"it's worth noting",
    r"navigat(e|ing) the", r"in today's", r"\bdelve\b", r"plays a crucial role",
    r"a testament to", r"결론적으로", r"살펴보겠습니다",
]
OFFICIAL_LINK = re.compile(
    r"\.go\.kr|\.gov\b|\.gov/|\.or\.kr|\.ac\.kr|\.re\.kr|who\.int|oecd\.org|"
    r"law\.go\.kr|nhis\.or\.kr|hikorea|immigration|fss\.or\.kr|krx\.co\.kr|bok\.or\.kr",
    re.I,
)
AFFILIATE_WIDGET = re.compile(r"coupang|london-coupang|seoulmall-widget|link\.coupang\.com", re.I)
YEAR = re.compile(r"\b20[2-3][0-9]\b|20[2-3][0-9]년")
HANGUL = re.compile(r"[가-힣]")


def strip_html(raw: str) -> str:
    raw = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()


def norm_title(t: str) -> str:
    return re.sub(r"[^0-9a-z가-힣 ]", "", t.lower()).strip()


def tokens(t: str) -> set[str]:
    stop = {"the", "a", "an", "and", "of", "in", "for", "to", "on", "korea", "korean",
            "foreign", "residents", "foreigners", "your", "how", "what", "with", "is"}
    return {w for w in norm_title(t).split() if len(w) > 2 and w not in stop}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def fetch_posts(domain: str, session, max_pages: int = 10) -> tuple[int, list[dict]]:
    posts: list[dict] = []
    total = 0
    for page in range(1, max_pages + 1):
        url = (f"https://{domain}/wp-json/wp/v2/posts?per_page=100&page={page}"
               "&_fields=id,date,link,title,content,featured_media,categories,status")
        r = session.get(url, timeout=40, headers={"User-Agent": UA})
        if r.status_code == 400:  # page past the end
            break
        r.raise_for_status()
        total = int(r.headers.get("X-WP-Total", "0") or 0)
        batch = r.json()
        posts.extend(batch)
        if len(batch) < 100:
            break
    return total, posts


def fetch_pages(domain: str, session) -> list[str]:
    r = session.get(f"https://{domain}/wp-json/wp/v2/pages?per_page=100&_fields=slug",
                    timeout=30, headers={"User-Agent": UA})
    if not r.ok:
        return []
    return [p.get("slug", "") for p in r.json()]


def site_topic_regex(profile: dict) -> re.Pattern | None:
    """사이트 주제와 맞는지 보는 아주 거친 기준. 카테고리 이름·must_include에서 단어를 뽑는다."""
    words: set[str] = set()
    for c in profile.get("categories", {}).get("allowed", []):
        words |= {w.lower() for w in re.findall(r"[A-Za-z]{4,}|[가-힣]{2,}", c)}
    words -= {"korea", "korean", "guide", "life", "in"}
    extra = profile.get("topic_keywords") or []
    words |= {w.lower() for w in extra}
    if not words:
        return None
    return re.compile("|".join(re.escape(w) for w in sorted(words)), re.I)


def audit_site(domain: str, profile: dict, policy: dict, session) -> tuple[dict, list[dict]]:
    lang = profile.get("language", "en")
    ymyl = bool(profile.get("ymyl"))
    min_chars = int(policy.get("roles", {}).get("writer", {}).get("length", {}).get("min_chars", 2300))
    topic_re = site_topic_regex(profile)
    total, posts = fetch_posts(domain, session)
    pages = fetch_pages(domain, session)

    rows: list[dict] = []
    seen_titles: list[tuple[int, set[str], str]] = []
    prefix_count: dict[str, int] = {}
    for p in posts:
        t = strip_html(p.get("title", {}).get("rendered", ""))
        prefix = " ".join(norm_title(t).split()[:3])
        prefix_count[prefix] = prefix_count.get(prefix, 0) + 1

    month_count: dict[str, int] = {}
    for p in posts:
        m = p.get("date", "")[:7]
        month_count[m] = month_count.get(m, 0) + 1

    for p in sorted(posts, key=lambda x: x.get("date", "")):
        title = strip_html(p.get("title", {}).get("rendered", ""))
        body_html = p.get("content", {}).get("rendered", "")
        body = strip_html(body_html)
        hangul = len(HANGUL.findall(body))
        latin = len(re.findall(r"[A-Za-z]", body))
        links = re.findall(r'href="(https?://[^"]+)"', body_html)
        ext = [u for u in links if domain not in u]
        official = [u for u in ext if OFFICIAL_LINK.search(u)]
        flags: list[str] = []

        if not p.get("featured_media"):
            flags.append("NO_FEATURED_IMAGE")
        if len(body) < min_chars:
            flags.append("UNDER_MIN_CHARS")
        # 언어 판정은 본문 다수 문자 기준. 영어 글 안의 한국어 블록(제휴 위젯 등)은 별도 플래그.
        if lang == "en" and hangul > latin:
            flags.append("WRONG_LANGUAGE_KO_ON_EN")
        elif lang == "en" and hangul > 300:
            flags.append("KOREAN_BLOCK_ON_EN")
        # 한국어 글은 출처명·영문 고유명사가 많아 비율 판정이 틀린다(koreanews365 155/161 오탐). 한글 300자 미만만.
        if lang == "ko" and hangul < 300:
            flags.append("WRONG_LANGUAGE_EN_ON_KO")
        if AFFILIATE_WIDGET.search(body_html):
            flags.append("AFFILIATE_WIDGET")
        if lang == "en" and re.search(r"%[0-9A-F]{2}%[0-9A-F]{2}", p.get("link", "")):
            flags.append("KOREAN_SLUG_ON_EN")
        if YEAR.search(title):
            flags.append("YEAR_IN_TITLE")
        if any(re.search(pat, title, re.I) for pat in AI_TITLE_PATTERNS):
            flags.append("AI_SOUNDING_TITLE")
        if (lang == "en" and len(title) > 75) or (lang == "ko" and len(title) > 45):
            flags.append("TITLE_TOO_LONG")
        prefix = " ".join(norm_title(title).split()[:3])
        if prefix and prefix_count.get(prefix, 0) >= 3:
            flags.append("REPEATED_TITLE_PREFIX")
        if sum(1 for pat in AI_BODY_PATTERNS if re.search(pat, body, re.I)) >= 2:
            flags.append("AI_BOILERPLATE_BODY")
        if ymyl and len(official) < 2:
            flags.append("YMYL_OFFICIAL_LINKS_LT2")
        if topic_re is not None and not topic_re.search(title + " " + body[:600]):
            flags.append("POSSIBLY_OFF_TOPIC")

        tok = tokens(title)
        dup_of = ""
        for pid, other_tok, other_title in seen_titles:
            if norm_title(other_title) == norm_title(title):
                dup_of = str(pid)
                flags.append("EXACT_DUPLICATE_TITLE")
                break
            if jaccard(tok, other_tok) >= 0.6:
                dup_of = str(pid)
                flags.append("NEAR_DUPLICATE_TITLE")
                break
        seen_titles.append((p["id"], tok, title))

        hard = {"WRONG_LANGUAGE_KO_ON_EN", "WRONG_LANGUAGE_EN_ON_KO", "EXACT_DUPLICATE_TITLE",
                "UNDER_MIN_CHARS"}
        # POSSIBLY_OFF_TOPIC은 카테고리 단어 기반의 거친 신호라 오탐이 많다(2026-12-06 실행에서
        # k-health365 390/396). 비공개 후보 판단에는 쓰지 않고 사람이 확인할 참고 플래그로만 둔다.
        if hard & set(flags):
            action = "UNPUBLISH_CANDIDATE"
        elif "NEAR_DUPLICATE_TITLE" in flags:
            action = "MERGE"
        elif flags:
            action = "IMPROVE"
        else:
            action = "KEEP"

        rows.append({
            "site": domain, "post_id": p["id"], "date": p.get("date", "")[:10],
            "link": p.get("link", ""), "title": title, "title_len": len(title),
            "body_chars": len(body), "official_links": len(official),
            "featured_media": p.get("featured_media", 0), "flags": ";".join(flags),
            "duplicate_of": dup_of, "recommended_action": action,
        })

    def count(flag: str) -> int:
        return sum(1 for r in rows if flag in r["flags"].split(";"))

    lens = sorted(r["body_chars"] for r in rows) or [0]
    burst = {m: c for m, c in month_count.items() if c >= 40}
    required = {"about", "contact", "privacy-policy"}
    summary = {
        "site": domain, "language": lang, "ymyl": ymyl, "total_posts": total,
        "fetched": len(rows), "median_chars": lens[len(lens) // 2],
        "pages": pages, "missing_required_pages": sorted(required - set(pages)),
        "posts_per_month": dict(sorted(month_count.items())), "burst_months_ge40": burst,
        "flag_counts": {f: count(f) for f in [
            "NO_FEATURED_IMAGE", "UNDER_MIN_CHARS", "WRONG_LANGUAGE_KO_ON_EN",
            "WRONG_LANGUAGE_EN_ON_KO", "KOREAN_SLUG_ON_EN", "YEAR_IN_TITLE",
            "AI_SOUNDING_TITLE", "TITLE_TOO_LONG", "REPEATED_TITLE_PREFIX",
            "AI_BOILERPLATE_BODY", "YMYL_OFFICIAL_LINKS_LT2", "POSSIBLY_OFF_TOPIC",
            "KOREAN_BLOCK_ON_EN", "AFFILIATE_WIDGET",
            "EXACT_DUPLICATE_TITLE", "NEAR_DUPLICATE_TITLE"]},
        "actions": {a: sum(1 for r in rows if r["recommended_action"] == a)
                    for a in ["KEEP", "IMPROVE", "MERGE", "UNPUBLISH_CANDIDATE"]},
    }
    return summary, rows


def main() -> int:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", nargs="*", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default="reports/adsense-value-audit")
    args = ap.parse_args()

    profiles_doc = json.loads(PROFILES.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    by_domain = {s["domain"]: s for s in profiles_doc["sites"]}
    # 뉴스룸은 profiles의 sites 밖에 있다. 애드센스 대상이라 점검은 한다.
    by_domain.setdefault("koreanews365.com", {"domain": "koreanews365.com", "language": "ko",
                                               "ymyl": False, "categories": {"allowed": []}})
    domains = list(by_domain) if args.all else args.sites
    if not domains:
        ap.error("--sites 또는 --all 필요")

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    summaries = []
    for d in domains:
        prof = by_domain.get(d, {"domain": d, "language": "en", "ymyl": True})
        try:
            s, rows = audit_site(d, prof, policy, session)
        except Exception as e:  # noqa: BLE001 — 사이트 하나가 죽어도 나머지는 계속
            summaries.append({"site": d, "error": f"{type(e).__name__}: {str(e)[:200]}"})
            print(f"[FAIL] {d}: {type(e).__name__}", file=sys.stderr)
            continue
        summaries.append(s)
        with (out / f"{d}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["site"])
            w.writeheader()
            w.writerows(rows)
        print(f"[OK] {d}: {s['fetched']} posts, actions={s['actions']}")
        print(f"     flags={ {k: v for k, v in s['flag_counts'].items() if v} }")

    (out / "summary.json").write_text(json.dumps({
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "read_only": True, "sites": summaries}, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
