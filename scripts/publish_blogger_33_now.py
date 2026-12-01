#!/usr/bin/env python3
"""Publish at most one verified article to each of 33 approved Blogger destinations."""
from __future__ import annotations

import html
import json
import os
import re
import time
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from blogger_free_text import blogger_generate_with_fallback  # noqa: E402
from automation_hub.blogger_search_description import build_search_description, validate_search_description
from automation_hub.editorial_language_policy import body_cliches, language_mismatch_fields, title_cliches, scrub_body_cliches
from automation_hub.kinvest_title_guard import kinvest_title_issues
from review_sheet import append_review_rows
from repair_blogger_images import stabilize_html_images
from blogger_free_image import pick_image, insert_image
from blogger_adsense_structure import repair_official_source_links, rules_for, structure_issues
from automation_hub.editorial_readability import format_article, validate_article_length

RESULT = ROOT / "artifacts" / "blogger-33-public-results.json"
BLOGGER_SEO_MIN_SCORE = 70


def load_sites() -> list[dict]:
    profiles = json.loads((ROOT / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]
    sites = [{
        "key": p["site_key"], "id": str(p["blogspot"]["destination_id"]),
        "url": p["blogspot"]["url"], "language": p["language"],
        "theme": p["blogspot"].get("theme") or p["wordpress"]["theme"], "persona": p["blogspot"]["persona"],
        "tone": p["blogspot"]["tone"],
    } for p in profiles if p["blogspot"].get("ready_for_automation")]
    if len(sites) != 33 or len({s["id"] for s in sites}) != 33 or len({s["url"].rstrip('/').lower() for s in sites}) != 33:
        raise RuntimeError("scope guard: exactly 33 unique Blogger IDs and URLs are required")
    priority = {"kwellness_lab": 0, "kskin365": 1}
    return sorted(sites, key=lambda s: (priority.get(s["key"], 2), s["key"]))


def access_token() -> str:
    response = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }, timeout=30)
    response.raise_for_status()
    return response.json()["access_token"]


import re as _re
_HANGUL = r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]"


def strip_hangul_parentheticals(text: str) -> str:
    """English articles: drop '(경복궁)' style Hangul glosses; the romanization before them stays."""
    text = _re.sub(r"\s*[\(（][^()（）]*" + _HANGUL + r"[^()（）]*[\)）]", "", text)
    text = _re.sub(r"\s*[\[「『][^\]」』]*" + _HANGUL + r"[^\]」』]*[\]」』]", "", text)
    return text


def validate_non_empty_title(title: str) -> str:
    """Block empty, whitespace-only, or tag-only titles before publish."""
    cleaned = str(title or "").strip()
    visible = html.unescape(re.sub(r"<[^>]*>", " ", cleaned)).strip()
    if not cleaned or not visible:
        raise RuntimeError("title quality gate: empty title blocked")
    return cleaned


def _strip_affiliate_blocks(content_html: str) -> str:
    """Remove affiliate/commerce blocks so image verification inspects editorial images only."""
    cleaned = str(content_html or "")
    for start_m, end_m in (
        ("<!-- LONDON-COUPANG-PARTNERS-START -->", "<!-- LONDON-COUPANG-PARTNERS-END -->"),
        ("<!-- LONDON-AFFILIATE-HEADER-START -->", "<!-- LONDON-AFFILIATE-HEADER-END -->"),
        ("<!-- KHEALTH365-COUPANG-START -->", "<!-- KHEALTH365-COUPANG-END -->"),
        ("<!-- LONDON-SEOULMALL-WIDGET-START -->", "<!-- LONDON-SEOULMALL-WIDGET-END -->"),
    ):
        cleaned = re.sub(re.escape(start_m) + r".*?" + re.escape(end_m), "", cleaned, flags=re.S)
    cleaned = re.sub(r'<section\b[^>]*class=["\'][^"\']*london-coupang-wrap[^"\']*["\'][^>]*>[\s\S]*?</section>', "", cleaned, flags=re.I)
    cleaned = re.sub(r'<div\b[^>]*class=["\'][^"\']*london-affiliate-partner-strip[^"\']*["\'][^>]*>[\s\S]*?</div>', "", cleaned, flags=re.I)
    return cleaned


def extract_editorial_images(content_html: str) -> list[dict[str, str]]:
    """Return editorial <img> tags (src, alt) outside affiliate blocks."""
    cleaned = _strip_affiliate_blocks(content_html)
    images: list[dict[str, str]] = []
    for tag in re.findall(r"<img\b[^>]*>", cleaned, flags=re.I):
        src_m = re.search(r'\bsrc\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, flags=re.I)
        alt_m = re.search(r'\balt\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, flags=re.I)
        src = html.unescape((src_m.group(1) or src_m.group(2) or "").strip()) if src_m else ""
        alt = html.unescape((alt_m.group(1) or alt_m.group(2) or "").strip()) if alt_m else ""
        if src:
            images.append({"src": src, "alt": alt})
    return images


def validate_editorial_images(content_html: str, *, require_image: bool = True, expected_image_url: str = "") -> list[str]:
    """Check editorial image presence and non-empty ALT attributes."""
    images = extract_editorial_images(content_html)
    issues: list[str] = []
    if require_image and not images:
        issues.append("missing_editorial_image")
        return issues
    if expected_image_url:
        matched = [img for img in images if img["src"] == expected_image_url]
        if not matched:
            issues.append("expected_image_url_missing")
        elif not any(img["alt"].strip() for img in matched):
            issues.append("missing_image_alt")
    if any(not img["alt"].strip() for img in images) and "missing_image_alt" not in issues:
        issues.append("missing_image_alt")
    return issues


def verify_blogger_publication(
    post: dict,
    *,
    endpoint: str,
    headers: dict,
    title: str,
    marker: str,
    require_image: bool = True,
    expected_image_url: str = "",
    sleep_fn=None,
) -> tuple[bool, dict]:
    """Verify published Blogger URL, post ID, LIVE status, non-empty title, image, and ALT."""
    _sleep = sleep_fn or time.sleep
    issues: list[str] = []
    post_id = str(post.get("id") or "").strip()
    url = str(post.get("url") or "").strip()
    title_clean = str(title or "").strip()
    api_status = str(post.get("status") or "").strip().upper()
    api_title = str(post.get("title") or "").strip()
    api_content = str(post.get("content") or "")

    if not post_id:
        issues.append("missing_post_id")
    if not re.match(r"^https?://[^\s/]+", url, re.I):
        issues.append("missing_or_invalid_url")
    if not title_clean:
        issues.append("empty_title")
    elif "title" in post and not api_title:
        issues.append("empty_api_title")

    http_status = 0
    public_html = ""
    public_ok = False
    if re.match(r"^https?://[^\s/]+", url, re.I):
        try:
            check = requests.get(url, timeout=30)
            for _n in range(3):  # Blogger throttles shared runner IPs (429) and lags briefly (404)
                if check.status_code == 200:
                    break
                _sleep(8 * (_n + 1))
                check = requests.get(url, timeout=30)
            http_status = int(check.status_code)
            public_html = str(check.text or "")
            title_found = bool(title_clean) and (
                title_clean in public_html
                or html.escape(title_clean, quote=True) in public_html
                or title_clean in html.unescape(public_html)
            )
            public_ok = http_status == 200 and marker in public_html and title_found
        except requests.RequestException as exc:
            issues.append(f"public_fetch_error:{type(exc).__name__}")

    need_api_lookup = bool(post_id) and (
        not api_status
        or not api_content
        or (not public_ok and http_status in (404, 429))
    )
    if need_api_lookup:
        try:
            api_resp = requests.get(f"{endpoint}/{post_id}", headers=headers, timeout=30)
            if api_resp.ok:
                api_data = api_resp.json() or {}
                api_status = str(api_data.get("status") or api_status).strip().upper()
                api_title = str(api_data.get("title") or api_title).strip()
                api_content = str(api_data.get("content") or api_content)
                url = str(api_data.get("url") or url).strip()
        except (requests.RequestException, ValueError):
            pass

    if api_status != "LIVE":
        issues.append(f"post_status_not_live:{api_status or 'unknown'}")
    if api_title == "" and post_id:
        if "empty_api_title" not in issues:
            issues.append("empty_api_title")

    if not public_ok:
        if http_status in (404, 429) and api_status == "LIVE" and bool(post_id) and bool(api_title):
            print(f"verify fallback: public HTTP {http_status}, api status {api_status}")
        else:
            issues.append(f"public_page_verification_failed:http_{http_status}")

    content_for_images = api_content or public_html
    img_issues = validate_editorial_images(
        content_for_images,
        require_image=require_image,
        expected_image_url=expected_image_url,
    )
    issues.extend(img_issues)

    image_verified = (not require_image) or ("missing_editorial_image" not in img_issues and "expected_image_url_missing" not in img_issues)
    alt_verified = "missing_image_alt" not in img_issues and image_verified
    ok = len(issues) == 0
    return ok, {
        "url": url,
        "post_id": post_id,
        "http": http_status,
        "api_status": api_status,
        "image_verified": image_verified,
        "alt_verified": alt_verified,
        "issues": issues,
    }


def blogger_seo_score(site: dict, title: str, body: str, labels: list[str], description: str) -> tuple[int, list[str]]:
    """Deterministic pre-publication SEO readiness score (not a Google metric)."""
    score, failures = 0, []
    title = str(title or "").strip()
    if not title:
        failures.append("empty title blocked")
        return 0, failures
    theme_terms = set(re.findall(r"[A-Za-z0-9가-힣]{3,}", str(site.get("theme", "")).casefold()))
    title_terms = set(re.findall(r"[A-Za-z0-9가-힣]{3,}", title.casefold()))
    if theme_terms & title_terms:
        score += 15
    else:
        failures.append("title does not reflect the site topic")
    if 20 <= len(title) <= 90:
        score += 10
    else:
        failures.append("title length must be 20-90 characters")
    visible = html.unescape(re.sub(r"<[^>]*>", " ", body))
    visible_chars = len(re.sub(r"\s+", "", visible))
    if 2500 <= visible_chars <= 6000:
        score += 20
    else:
        failures.append(f"body length {visible_chars} is outside 2500-6000")
    if 80 <= len(description) <= 160:
        score += 15
    else:
        failures.append("search description length must be 80-160 characters")
    if 1 <= len(labels) <= 3:
        score += 10
    else:
        failures.append("labels must contain 1-3 relevant terms")
    headings = len(re.findall(r"(?is)<h[23](?:\s[^>]*)?>", body))
    if headings >= 4:
        score += 10
    elif headings >= 3:
        score += 7
    else:
        failures.append("at least three useful H2/H3 headings are required")
    if not structure_issues(body, site["theme"], site["language"]):
        score += 10
    else:
        failures.append("article structure check failed")
    if not title_cliches(title) and not body_cliches(body):
        score += 10
    else:
        failures.append("title/body formula check failed")
    return min(score, 100), failures


def auto_trim_body(body: str, max_chars: int = 6000) -> str:
    """Safely trim excess paragraphs from middle sections if body exceeds max_chars."""
    visible = html.unescape(re.sub(r"<[^>]*>", " ", body))
    curr_len = len(re.sub(r"\s+", "", visible))
    if curr_len <= max_chars:
        return body

    protected_re = re.compile(
        r"<h2[^>]*>\s*(핵심\s*요약|key\s*takeaways|자주\s*묻는\s*질문|frequently\s*asked\s*questions|faq|확인할\s*사항|before\s*you\s*decide)",
        re.I
    )
    parts = re.split(r"(?=<h2[\s>])", body, flags=re.I)
    if len(parts) <= 1:
        return body

    for idx in range(len(parts) - 1, 0, -1):
        sec = parts[idx]
        if protected_re.search(sec):
            continue
        p_matches = list(re.finditer(r"<p\b[^>]*>[\s\S]*?</p>", sec, re.I))
        while len(p_matches) > 1 and curr_len > max_chars:
            last_p = p_matches.pop()
            p_text = html.unescape(re.sub(r"<[^>]*>", " ", last_p.group(0)))
            p_len = len(re.sub(r"\s+", "", p_text))
            if curr_len - p_len >= 2500:
                parts[idx] = parts[idx][:last_p.start()] + parts[idx][last_p.end():]
                curr_len -= p_len
                sec = parts[idx]
                p_matches = list(re.finditer(r"<p\b[^>]*>[\s\S]*?</p>", sec, re.I))
            else:
                break
        if curr_len <= max_chars:
            break

    return "".join(parts)


def generate(site: dict, hint: str = "", recent_titles: list[str] | None = None) -> tuple[str, str, list[str], str, str, int, list[str]]:
    if str(site["language"]).lower().startswith("ko"):
        lang_rule = ("반드시 한국어로만 작성하세요. 제목·본문·소제목·라벨 전부 한글이어야 하며 영어 문장은 절대 쓰지 않습니다 "
                     "(고유명사·약어만 예외). 본문 분량은 HTML 태그와 공백을 제외한 한글 3000~4500자(목표 3200~4000자)를 안정적으로 생성하세요. 2500자 미만이나 6000자 초과는 폐기됩니다. 영어로 쓰면 폐기됩니다. "
                     "image_subject 만 영어 단어 2~5개로 씁니다.")
    else:
        lang_rule = ("English: write an in-depth, high-value guide. Aim for 850-1100 words (approx. 3500-5500 visible characters excluding spaces and HTML tags, count them carefully); under 2500 or over 6000 visible characters is rejected. Keep every required H2 section, including the three-question FAQ, key takeaways and verification sources, concise and complete. For English articles use Latin script only: "
                     "write Korean names and terms in romanization (e.g. Gyeongbokgung), with no Hangul characters anywhere in title, body or labels.")
    requested_topic = os.environ.get("BLOGGER_TOPIC_HINT", "").strip()
    topic = requested_topic or site["theme"]
    prompt = f"""Write one original evergreen article for {site['url']}.
Topic: {topic}. Site theme: {site['theme']}. Persona: {site['persona']}. Tone: {site['tone']}.
Language: {site['language']}. Return JSON only with title, content_html, labels, image_subject (2-5 plain English words describing one concrete photographable subject for the article, e.g. 'Seoul palace autumn').
{rules_for(site['language'], site['theme'])}
Cautious source-aware wording and no invented facts.
Never start titles with generic gerunds such as Understanding, Navigating, Managing, Preparing, Exploring, Discovering, Learning, Choosing, Building, Improving, Protecting, Avoiding, Comparing, Using, Making, Handling, Planning, Creating, Developing, Evaluating, Addressing, Maintaining, Reducing, Preventing, Traveling, Living, Working, Investing, Saving, Applying, or Starting. Lead with the concrete subject, finding, decision, or reader outcome. Vary headline structures across articles.
Never begin any English title with the generic country-first phrase “South Korean”. Lead with the actual company, market instrument, policy, event, data point, or reader decision; mention South Korea later only when it adds necessary context.
Recent titles from this blog that must not be reused or lightly reworded:
{chr(10).join("- " + x for x in (recent_titles or [])[:40]) or "- none available"}
Write in a natural editorial voice with varied sentence structure. Never mention AI, language models,
automatic generation, prompts, or how the article was produced.
{lang_rule}
Provide 1-3 short, highly relevant labels only.{hint}"""
    raw = blogger_generate_with_fallback(prompt, temperature=0.5, language=site["language"]).strip()
    try:
        import gemini_text
        print(f"writer engine for {site['key']}: {gemini_text.last_writer_model}")
    except Exception:
        pass
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].removeprefix("json").strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # Models occasionally return a literal backslash in otherwise valid JSON.
        # Preserve the character instead of losing the whole site's draft.
        data = json.loads(re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', raw))
    title = validate_non_empty_title(data.get("title") or "")
    body = str(data.get("content_html") or "").strip()
    if not body:
        raise RuntimeError("quality gate: model JSON must include non-empty title and content_html")
    if site["key"] == "kinvest365":
        prefix_issues = kinvest_title_issues(title)
        if prefix_issues:
            raise RuntimeError("title quality gate: " + "; ".join(prefix_issues) + "; regenerate with the concrete subject first")
    raw_labels = data.get("labels")
    if not isinstance(raw_labels, list) or not raw_labels:
        raw_labels = [site["theme"]]
    labels = [str(x).strip()[:80] for x in raw_labels if str(x).strip()][:3]
    if str(site["language"]).lower().startswith("en"):
        title = validate_non_empty_title(strip_hangul_parentheticals(title))
        body = strip_hangul_parentheticals(body)
        labels = [strip_hangul_parentheticals(x).strip() for x in labels if strip_hangul_parentheticals(x).strip()]
    if str(site["language"]).lower().startswith("ko"):
        import re as _r2
        _t = _r2.sub(r"<[^>]+>", "", body)
        if len(_r2.findall(r"[가-힣]", _t)) < 0.5 * max(1, len(_r2.findall(r"[A-Za-z가-힣]", _t))) or not _r2.search(r"[가-힣]", title):
            raise RuntimeError("language mismatch: Korean site produced non-Korean output")
    title_issues = title_cliches(title)
    if title_issues:
        raise RuntimeError("title quality gate: mass-produced/repetitive headline rejected: " + "; ".join(title_issues))
    body = scrub_body_cliches(body)  # remove removable AI lead-ins before the hard gate
    body_issues = body_cliches(body)
    if body_issues:
        raise RuntimeError("body quality gate: AI filler phrasing rejected: " + "; ".join(body_issues[:5]))
    body = auto_trim_body(body, max_chars=6000)
    visible_body = html.unescape(re.sub(r"<[^>]*>", " ", body))
    visible_chars = len(re.sub(r"\s+", "", visible_body))
    if not (2500 <= visible_chars <= 6000):
        raise RuntimeError(f"body length quality gate: {visible_chars} visible characters; required 2500-6000")
    if not title or not (1 <= len(labels) <= 3):
        raise RuntimeError("Gemini Flash output failed quality gate")
    body = repair_official_source_links(body, site["theme"], site["language"])
    issues = structure_issues(body, site["theme"], site["language"])
    if issues:
        raise RuntimeError("adsense structure gate: " + "; ".join(issues))
    disclosure_phrases = (
        "as an ai", "ai-generated", "generated by ai", "language model",
        "인공지능으로 생성", "ai가 작성", "ai로 작성", "자동 생성된 글",
    )
    visible_copy = f"{title}\n{body}".casefold()
    if any(phrase in visible_copy for phrase in disclosure_phrases):
        raise RuntimeError("editorial output contains a generation disclosure phrase")
    mismatches = language_mismatch_fields(
        language=site["language"], title=title, meta_description="",
        content=body, labels=labels,
    )
    if mismatches:
        for m in list(_re.finditer(_HANGUL + r"+", body))[:4]:
            print("hangul context:", repr(body[max(0, m.start() - 40):m.end() + 20]))
        raise RuntimeError("language mismatch: English output contains Korean text in " + ", ".join(mismatches))
    description = build_search_description(title=title, topic=site["theme"], language=site["language"])
    validate_search_description(description)
    image_subject = str(data.get("image_subject") or "").strip()[:100]
    seo_score, seo_failures = blogger_seo_score(site, title, body, labels, description)
    if seo_score < BLOGGER_SEO_MIN_SCORE:
        raise RuntimeError(f"SEO readiness gate: {seo_score}/{BLOGGER_SEO_MIN_SCORE}; " + "; ".join(seo_failures))
    return title, body, labels, description, image_subject, seo_score, seo_failures


def normalize_title(value: str) -> str:
    return re.sub(r"[^a-z0-9가-힣]+", "", str(value or "").casefold())


def main() -> int:
    draft_mode = os.environ.get("BLOGGER_REVIEW_DRAFT_MODE", "false").strip().lower() == "true"
    if not draft_mode and os.environ.get("BLOGGER_33_BACKUP_AND_TEST_VERIFIED", "").strip() != "true":
        raise SystemExit("BLOCKED: 33-site backups, ownership, OAuth and test publication must be verified before public publishing")
    run_key = os.environ.get("REVIEW_RUN_KEY" if draft_mode else "PUBLIC_RUN_KEY", "").strip()
    if not run_key:
        raise SystemExit("PUBLIC_RUN_KEY is required")
    token = access_token()
    headers = {"Authorization": f"Bearer {token}"}
    sites = load_sites()
    # Affiliate commerce must never be the single point of failure for editorial
    # publication. Expired/unverified offers are omitted, never silently reused.
    from automation_hub.coupang_partners import select_products
    affiliate_footer_enabled = True
    try:
        select_products("Korean beauty and health", "Korean beauty health products", sites[0]["key"], limit=10)
    except Exception as exc:
        affiliate_footer_enabled = False
        print(f"BLOGGER_AFFILIATE_FOOTER_OMITTED: {type(exc).__name__}: {exc}")
    requested_site = os.environ.get("BLOGGER_SITE_KEY", "").strip()
    if requested_site:
        sites = [site for site in sites if site["key"] == requested_site]
        if len(sites) != 1:
            raise SystemExit(f"unknown BLOGGER_SITE_KEY: {requested_site}")
    expected_count = len(sites)
    results, failed = [], False
    run_image_urls = set()
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    pace = float(os.environ.get("BLOGGER_PACE_SECONDS", "0") or 0)
    for site_no, site in enumerate(sites):
        if pace and site_no:
            time.sleep(pace)  # keeps free-tier writers under their per-minute token limits
        site_key = str((site or {}).get("key") or f"site_{site_no}")
        found = None
        try:
            marker = f"blogger33-{'review' if draft_mode else 'public'}:{run_key}:{site['key']}"
            endpoint = f"https://www.googleapis.com/blogger/v3/blogs/{site['id']}/posts"
            existing = requests.get(endpoint, params={"status": ["draft", "live", "scheduled"], "view": "ADMIN", "fetchBodies": "true", "maxResults": 100}, headers=headers, timeout=30)
            existing.raise_for_status()
            existing_items = existing.json().get("items", [])
            recent_titles = [str(p.get("title", "")).strip() for p in existing_items if str(p.get("title", "")).strip()]
            recent_title_keys = {normalize_title(x) for x in recent_titles}
            recent_image_urls = {u for p in existing_items for u in re.findall(r"https?://[^\\\"'<> ]+\\.(?:jpg|jpeg|png|webp)(?:\\?[^\\\"'<> ]*)?", str(p.get("content", "")), flags=re.I)}
            match = next((p for p in existing_items if marker in str(p.get("content", ""))), None)
            if match:
                if draft_mode:
                    review_url = f"https://www.blogger.com/blog/post/edit/{site['id']}/{match.get('id', '')}"
                    queued = append_review_rows([{
                        "platform": "Blogspot", "channel": site["key"],
                        "title": match.get("title", ""), "review_url": review_url,
                        "status": "비공개 초안", "decision": "검토대기",
                        "note": "33개 Blogger 검토 초안 (기존 초안 복구)",
                    }])
                    if not queued:
                        raise RuntimeError("control-room review queue sync failed")
                    results.append({"site": site["key"], "status": "drafted_existing",
                                    "review_url": review_url, "post_id": match.get("id", "")})
                else:
                    results.append({"site": site["key"], "status": "existing", "url": match.get("url", ""), "post_id": match.get("id", "")})
                RESULT.write_text(json.dumps({"run_key": run_key, "updated_at": datetime.now(timezone.utc).isoformat(), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
                continue
            hint = ""
            for attempt in range(4):
                try:
                    title, body, labels, description, image_subject, seo_score, seo_failures = generate(site, hint, recent_titles)
                    title = validate_non_empty_title(title)
                    validate_article_length(body, min_chars=2500, max_chars=6000)
                    if normalize_title(title) in recent_title_keys:
                        raise RuntimeError("duplicate title gate: exact or normalized duplicate title")
                    break
                except (RuntimeError, ValueError) as gate_exc:  # ValueError covers JSONDecodeError (empty/non-JSON model output)
                    retriable = isinstance(gate_exc, ValueError) or any(
                        k in str(gate_exc) for k in ("adsense structure gate", "language mismatch", "quality gate", "duplicate title gate", "ARTICLE_LENGTH_BLOCKED", "SEO readiness gate"))
                    if not retriable or attempt == 3:
                        raise
                    print(f"generation retry {attempt + 1} for {site['key']}: {str(gate_exc)[:120]}")
                    _msg = str(gate_exc)
                    _m = _re.search(r"(\d{3,5}) (?:visible )?characters", _msg)
                    _n = int(_m.group(1)) if _m else 0
                    if ("ARTICLE_LENGTH_BLOCKED" in _msg or "length quality gate" in _msg) and _n and _n < 2500:
                        hint = (f"\nIMPORTANT: your previous draft had only {_n} visible characters. Write a clearly LONGER article "
                                "of 850-1100 English words (3500-5500 visible characters excluding spaces and HTML) in either language, "
                                "with fuller paragraphs of practical detail under every heading.")
                    elif ("ARTICLE_LENGTH_BLOCKED" in _msg or "length quality gate" in _msg) and _n > 6000:
                        hint = (f"\nIMPORTANT: your previous draft had {_n} visible characters, exceeding the 6000 character limit. Rewrite it TIGHTER at "
                                "850-1100 English words (3500-5000 visible characters excluding spaces and HTML): fewer sections, no repetition, no filler. "
                                "Keep the required FAQ and all required headings concise, not omitted. Preserve required sources and practical details. Never exceed 6000 characters.")
                    elif "adsense structure gate" in _msg and "too short" in _msg:
                        _w = _re.search(r"too short \((\d+)", _msg)
                        w_cnt = _w.group(1) if _w else "too few"
                        hint = (f"\nIMPORTANT: your previous draft had only {w_cnt} visible characters/words. Write at least 2500 visible characters (target 850-1100 English words, 3500-5500 visible characters). Keep the required FAQ, key takeaways, and official sources complete with concrete facts.")
                    else:
                        hint = "\nIMPORTANT: your previous draft failed a deterministic editorial quality gate. Correct this exact issue before returning new JSON: " + str(gate_exc) + ". Use a concrete subject-led title; never use a generic gerund opener or stock AI phrasing. Return one valid JSON object only."
            image_policy = os.environ.get("BLOGGER_IMAGE_POLICY", "auto_free").strip().lower()
            require_image = image_policy != "none"
            try:
                used_images = recent_image_urls | run_image_urls
                found = None if not require_image else pick_image(
                    image_subject or site['theme'],
                    alternates=[site['theme']],
                    site_key=site['key'],
                    destination_id=site['id'],
                    used_urls=used_images,
                )
                # Free-only rule: relevant free stock/AI image or approved internal stock; never a generic topic card.
                if found and found.get("url") in used_images:
                    print(f"duplicate image blocked for {site['key']}; retrying image selection without reused URL")
                    found = None
                if found and found.get("url"):
                    body = insert_image(body, found, title)
            except Exception as exc:
                print(f"image step error for {site['key']}: {type(exc).__name__}: {exc}")
            # Final pre-publish quality gates: never publish blank titles or missing editorial image/ALT
            title = validate_non_empty_title(title)
            pre_img_issues = validate_editorial_images(
                body,
                require_image=require_image,
                expected_image_url=(found or {}).get("url", "") if require_image else "",
            )
            if pre_img_issues:
                raise RuntimeError("image quality gate: " + "; ".join(pre_img_issues))
            if found and found.get("url"):
                run_image_urls.add(found["url"])
            body = format_article(body, site["url"])
            body = f"<!-- {marker} -->\n{body}"
            schedule_at_raw = os.environ.get("BLOGGER_SCHEDULE_AT", "").strip()
            scheduled_kst = None
            if schedule_at_raw:
                try:
                    candidate = datetime.strptime(schedule_at_raw[:16], "%Y-%m-%dT%H:%M").replace(
                        tzinfo=timezone(timedelta(hours=9))
                    )
                    now_kst = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=9)))
                    if candidate > now_kst:
                        scheduled_kst = candidate
                except ValueError:
                    scheduled_kst = None
            schedule_mode = bool(scheduled_kst) and not draft_mode
            insert_is_draft = draft_mode or schedule_mode
            if affiliate_footer_enabled:
                try:
                    from automation_hub.coupang_partners import apply_footer
                    affiliate_lang = "ko" if re.search(r"[가-힣]", body) else "en"
                    body = apply_footer(body, title, site.get("key", ""), affiliate_lang)
                except Exception as aff_exc:
                    print(f"affiliate footer attachment failed for {site['key']}: {aff_exc}")
            response = requests.post(endpoint, params={"isDraft": "true" if insert_is_draft else "false"}, headers=headers,
                                     json={"kind": "blogger#post", "title": title, "content": body, "labels": labels}, timeout=30)
            response.raise_for_status()
            post = response.json(); url = post.get("url", "")
            if schedule_mode:
                publish_endpoint = f"{endpoint}/{post.get('id', '')}/publish"
                publish_date = scheduled_kst.replace(tzinfo=timezone(timedelta(hours=9))).astimezone(timezone.utc).isoformat().replace("+00:00","Z")
                scheduled = requests.post(publish_endpoint, params={"publishDate": publish_date}, headers=headers, timeout=30)
                scheduled.raise_for_status()
                post = scheduled.json()
                sched_img_issues = validate_editorial_images(
                    str(post.get("content") or body),
                    require_image=require_image,
                    expected_image_url=(found or {}).get("url", "") if require_image else "",
                )
                ok = (
                    bool(str(post.get("id") or "").strip())
                    and str(post.get("status", "")).upper() == "SCHEDULED"
                    and bool(str(post.get("title") or title).strip())
                    and not sched_img_issues
                )
                results.append({"site": site["key"], "status": "scheduled" if ok else "verification_failed",
                                "url": post.get("url", url), "post_id": post.get("id", ""),
                                "scheduled_at": scheduled_kst.strftime("%Y-%m-%dT%H:%M"),
                                "image_verified": (not require_image) or ("missing_editorial_image" not in sched_img_issues and "expected_image_url_missing" not in sched_img_issues),
                                "alt_verified": "missing_image_alt" not in sched_img_issues,
                                "verification_issues": sched_img_issues,
                                "seo_readiness_score": seo_score, "seo_check_failures": seo_failures})
            elif draft_mode:
                review_url = f"https://www.blogger.com/blog/post/edit/{site['id']}/{post.get('id', '')}"
                queued = append_review_rows([{
                    "platform": "Blogspot", "channel": site["key"], "title": title,
                    "review_url": review_url, "status": "비공개 초안", "decision": "검토대기",
                    "note": f"검색 설명(붙여넣기용): {description}",
                }])
                ok = bool(post.get("id")) and queued
                if not queued:
                    raise RuntimeError("draft created but control-room review queue sync failed")
                results.append({"site": site["key"], "status": "drafted" if ok else "verification_failed",
                                "review_url": review_url, "post_id": post.get("id", ""),
                                "search_description": description,
                                "search_description_length": len(description),
                                "search_description_status": "required_in_blogger_editor",
                                "seo_readiness_score": seo_score, "seo_check_failures": seo_failures})
            else:
                ok, verification = verify_blogger_publication(
                    post,
                    endpoint=endpoint,
                    headers=headers,
                    title=title,
                    marker=marker,
                    require_image=require_image,
                    expected_image_url=(found or {}).get("url", "") if require_image else "",
                )
                results.append({
                    "site": site["key"],
                    "status": "published" if ok else "verification_failed",
                    "image_engine": (found or {}).get("provider", "none"),
                    "url": verification["url"] or url,
                    "post_id": verification["post_id"] or post.get("id", ""),
                    "post_status": verification["api_status"],
                    "http": verification["http"],
                    "image_verified": verification["image_verified"],
                    "alt_verified": verification["alt_verified"],
                    "verification_issues": verification["issues"],
                    "seo_readiness_score": seo_score,
                    "seo_check_failures": seo_failures,
                })
            failed = failed or not ok
        except Exception as exc:
            failed = True
            results.append({"site": site_key, "status": "failed", "error": str(exc)[:500]})
        RESULT.write_text(json.dumps({"run_key": run_key, "updated_at": datetime.now(timezone.utc).isoformat(), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    expected = {"drafted", "drafted_existing"} if draft_mode else ({"scheduled"} if os.environ.get("BLOGGER_SCHEDULE_AT", "").strip() else {"published", "existing"})
    exact_complete = len(results) == expected_count and len({r.get("site") for r in results}) == expected_count and all(r.get("status") in expected for r in results)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if failed or not exact_complete else 0


if __name__ == "__main__":
    raise SystemExit(main())
