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
from automation_hub.blogger_search_description import build_search_description, validate_search_description, public_search_description_receipt
from automation_hub.editorial_language_policy import body_cliches, language_mismatch_fields, title_cliches, scrub_body_cliches
from automation_hub.repetition_guard import repetition_issues
from automation_hub.kinvest_title_guard import kinvest_title_issues
from review_sheet import append_review_rows
from repair_blogger_images import stabilize_html_images
from blogger_free_image import pick_image, insert_image
from blogger_adsense_structure import repair_official_source_links, rules_for, structure_issues, HEADING_VARIANT_COUNT
from automation_hub.blogspot_format import add_toc, related_block, image_alt, pick_labels, choose_related
from automation_hub.blogspot_quality_rules import same_topic, assert_blog_language
import random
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


def blogger_seo_score(site: dict, title: str, body: str, labels: list[str], description: str) -> tuple[int, list[str]]:
    """Deterministic pre-publication SEO readiness score (not a Google metric)."""
    score, failures = 0, []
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
    if 2500 <= visible_chars <= 4500:
        score += 20
    else:
        failures.append(f"body length {visible_chars} is outside 2500-4500")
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


class RejectedBloggerDraft(RuntimeError):
    """Keep a rejected draft available for the next bounded regeneration attempt."""

    def __init__(self, message: str, draft: dict):
        super().__init__(message)
        self.draft = dict(draft)

    def repair_context(self) -> str:
        return ("\nRevise this exact rejected draft instead of starting another article. "
                "Preserve its concrete subject, factual qualifications, required headings, FAQ and official sources. "
                "Correct the stated length/language issue without dropping required sections or inventing facts. "
                "Return the same JSON schema only. Rejected draft JSON:\n"
                + json.dumps(self.draft, ensure_ascii=False))


_PLAN_CACHE: dict = {}


def editorial_plan(site_key: str) -> tuple[dict, dict]:
    """2026-12-12: per-blog angle, reader, format, length and rest days (config/blogspot_editorial_plan.json)."""
    if not _PLAN_CACHE:
        try:
            _PLAN_CACHE.update(json.loads((ROOT / "config/blogspot_editorial_plan.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            _PLAN_CACHE.update({"formats": {}, "blogs": {}})
    return _PLAN_CACHE.get("blogs", {}).get(site_key, {}), _PLAN_CACHE.get("formats", {})


NEWS_BRIEF = ("A fast, sharp Korea news brief in the style of a wire-service explainer: open with the news itself in the first "
              "sentence (who, what, when), then why it matters, the background in two short paragraphs, what happens next, "
              "and how readers abroad are affected. Attribute every fact to the outlet or institution that reported it "
              "(for example 'Yonhap reported', 'the Ministry said'); never invent quotes, numbers or reactions; no opinion "
              "dressed as fact; no sensational words. Use the exact news event given as the topic.")


def news_topic(site: dict) -> str:
    """Pick today's most-covered Korea headline for a news-brief blog; '' if none can be verified."""
    try:
        from automation_hub.blogger_topic_router import fetch_today_headlines, rank_topics
        heads = fetch_today_headlines()
        profile = {"site_key": site["key"], "language": site["language"],
                   "blogspot": {"theme": site["theme"], "persona": site["persona"]}}
        ranked = rank_topics(heads, profile=profile)
        for cand in ranked[:5]:
            items = [f"{o}: {t}" for (o, t, u) in getattr(cand, "evidence_items", ())[:3]] or [cand.evidence_text[:300]]
            if cand.outlet_count >= 2 or cand.mention_count >= 2:
                return (f"Today's Korea news event: {cand.keyword}. Reported by: " + " | ".join(items)
                        + ". Write about this event only, using only what these reports support.")
    except Exception as exc:  # noqa: BLE001 - a failed news fetch falls back to the evergreen theme
        print(f"news topic unavailable: {type(exc).__name__}: {str(exc)[:120]}")
    return ""


def generate(site: dict, hint: str = "", recent_titles: list[str] | None = None) -> tuple[str, str, list[str], str, str, int, list[str]]:
    if str(site["language"]).lower().startswith("ko"):
        lang_rule = ("반드시 한국어로만 작성하세요. 제목·본문·소제목·라벨 전부 한글이어야 하며 영어 문장은 절대 쓰지 않습니다 "
                     "(고유명사·약어만 예외). 본문 분량은 HTML 태그와 공백을 제외한 한글 3000~3500자를 목표로 하되 3800자를 절대 넘기지 마세요(섹션당 2~3개 짧은 문단). 2500자 미만이나 4500자 초과는 폐기됩니다. 영어로 쓰면 폐기됩니다. "
                     "image_subject 만 영어 단어 2~5개로 씁니다.")
    else:
        lang_rule = ("English: write 480-540 words TOTAL across headings and body, aiming for 3000-3500 visible characters excluding spaces and HTML tags and never above 3800; under 2500 or over 4500 is rejected. Keep every required H2 section, including the three-question FAQ, key takeaways and verification sources, concise. The word budget includes ALL sections, lists and the closing note. Count words before returning JSON. For English articles use Latin script only: "
                     "write Korean names and terms in romanization (e.g. Gyeongbokgung), with no Hangul characters anywhere in title, body or labels.")
    plan, formats = editorial_plan(site["key"])
    lo, hi = (plan.get("chars") or [3000, 3500])[:2]
    cap = min(4400, max(3800, hi + 400))
    # The word budget includes headings, lists and FAQ. The old 6.3-character
    # divisor repeatedly produced 4,500+ visible characters on legal articles,
    # even after the length-repair retries. Keep the explicit character gate;
    # this is only a more realistic first-draft budget for English prose.
    english_words = f"{int(lo / 8)}-{int(hi / 8)} words"
    lang_rule = (lang_rule.replace("3000-3500", f"{lo}-{hi}").replace("3000~3500", f"{lo}~{hi}")
                 .replace("3800", str(cap)).replace("480-540 words", english_words))
    fmt = plan.get("format", "")
    fmt_rule = NEWS_BRIEF if fmt == "news_brief" else formats.get(fmt, "")
    requested_topic = os.environ.get("BLOGGER_TOPIC_HINT", "").strip()
    if not requested_topic and fmt == "news_brief":
        requested_topic = news_topic(site)
    topic = requested_topic or plan.get("angle") or site["theme"]
    if plan:
        hint = (f"\nThis blog's own angle: {plan.get('angle', site['theme'])}. Reader: {plan.get('reader', '')}. "
                f"Article format for this blog: {fmt_rule} Write for that reader in that format, so this blog reads "
                f"differently from other sites on similar subjects.") + hint
    prompt = f"""Write one original evergreen article for {site['url']}.
Topic: {topic}. Site theme: {site['theme']}. Persona: {site['persona']}. Tone: {site['tone']}.
Language: {site['language']}. Return JSON only with title, content_html, labels, image_subject (2-5 plain English words describing one concrete photographable subject for the article, e.g. 'Seoul palace autumn').
{rules_for(site['language'], site['theme'], variant=random.randrange(HEADING_VARIANT_COUNT))}
Cautious source-aware wording and no invented facts.
Never start titles with generic gerunds such as Understanding, Navigating, Managing, Preparing, Exploring, Discovering, Learning, Choosing, Building, Improving, Protecting, Avoiding, Comparing, Using, Making, Handling, Planning, Creating, Developing, Evaluating, Addressing, Maintaining, Reducing, Preventing, Traveling, Living, Working, Investing, Saving, Applying, or Starting. Lead with the concrete subject, finding, decision, or reader outcome. Vary headline structures across articles.
Never begin any English title with the generic country-first phrase “South Korean”. Lead with the actual company, market instrument, policy, event, data point, or reader decision; mention South Korea later only when it adds necessary context.
Pick ONE specific subtopic inside the topic above that none of the recent titles below already covers
(a different question, place, document, product type, step or reader situation). Do not write the same
subject again with a reworded title; if the obvious subtopic is taken, choose another concrete one.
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
    title, body = str(data.get("title") or "").strip(), str(data.get("content_html") or "").strip()
    if not title or not body:
        raise RuntimeError("quality gate: model JSON must include non-empty title and content_html")
    # 2026-12-20 network QC: same headline/placeholder checks as WordPress.
    from automation_hub.publish_quality_guard import body_issues, title_issues
    _qc_lang = "ko" if str(site.get("language", "")).lower().startswith("ko") else "en"
    _qc = title_issues(title, _qc_lang) + body_issues(body)
    if _qc:
        raise RuntimeError("quality gate: " + "; ".join(_qc) + "; regenerate")
    if site["key"] == "kinvest365":
        prefix_issues = kinvest_title_issues(title)
        if prefix_issues:
            raise RuntimeError("title quality gate: " + "; ".join(prefix_issues) + "; regenerate with the concrete subject first")
    raw_labels = data.get("labels")
    if not isinstance(raw_labels, list) or not raw_labels:
        raw_labels = [site["theme"]]
    labels = [str(x).strip()[:80] for x in raw_labels if str(x).strip()][:3]
    # 2026-12-12 format v2: one stable category label per blog + topic labels (max 3)
    labels = pick_labels(site.get("key", ""), title, body, labels) or labels
    if str(site["language"]).lower().startswith("en"):
        title, body = strip_hangul_parentheticals(title), strip_hangul_parentheticals(body)
        labels = [strip_hangul_parentheticals(x) for x in labels]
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
    visible_body = html.unescape(re.sub(r"<[^>]*>", " ", body))
    visible_chars = len(re.sub(r"\s+", "", visible_body))
    if not (2500 <= visible_chars <= 4500):
        raise RejectedBloggerDraft(f"body length quality gate: {visible_chars} visible characters; required 2500-4500", data)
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
        raise RejectedBloggerDraft("language mismatch: English output contains Korean text in " + ", ".join(mismatches), data)
    description = build_search_description(title=title, topic=site["theme"], language=site["language"])
    validate_search_description(description)
    image_subject = str(data.get("image_subject") or "").strip()[:100]
    seo_score, seo_failures = blogger_seo_score(site, title, body, labels, description)
    if seo_score < BLOGGER_SEO_MIN_SCORE:
        raise RuntimeError(f"SEO readiness gate: {seo_score}/{BLOGGER_SEO_MIN_SCORE}; " + "; ".join(seo_failures))
    return title, body, labels, description, image_subject, seo_score, seo_failures


def same_topic_issues(title: str, items: list, days: int = 21) -> list[str]:
    """A new title that shares most content words with a post from the last `days` days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    out = []
    for p in items:
        try:
            when = datetime.fromisoformat(str(p.get("published") or p.get("updated") or ""))
        except ValueError:
            continue
        if when >= cutoff and same_topic(title, str(p.get("title", ""))):
            out.append("REPETITION: same topic as a post from the last %d days: %s" % (days, p.get("title", "")))
    return out[:2]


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
        marker = f"blogger33-{'review' if draft_mode else 'public'}:{run_key}:{site['key']}"
        endpoint = f"https://www.googleapis.com/blogger/v3/blogs/{site['id']}/posts"
        try:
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
                    # Recover the same post, never create another for metadata repair.
                    match_url = match.get("url", "")
                    editor_url = f"https://www.blogger.com/blog/post/edit/{site['id']}/{match.get('id', '')}"
                    receipt = public_search_description_receipt(editor_url=editor_url)
                    if str(match.get("status", "")).upper() == "LIVE" and match_url:
                        try:
                            meta_read = requests.get(match_url, timeout=30)
                            receipt = public_search_description_receipt(
                                html_source=meta_read.text, http_status=meta_read.status_code,
                                page_identity_verified=marker in meta_read.text and str(match.get("title", "")) in meta_read.text,
                                editor_url=editor_url)
                        except requests.RequestException:
                            pass
                    results.append({"site": site["key"], "status": "existing", "url": match_url,
                                    "post_id": match.get("id", ""), **receipt})
                RESULT.write_text(json.dumps({"run_key": run_key, "updated_at": datetime.now(timezone.utc).isoformat(), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
                continue
            hint = ""
            for attempt in range(6):
                try:
                    title, body, labels, description, image_subject, seo_score, seo_failures = generate(site, hint, recent_titles)
                    validate_article_length(body)
                    duplicate_issues = repetition_issues(title, body, existing_items)
                    # 2026-12-20 owner request: no blog may post the same topic again with a
                    # reworded title (seoulintlschoolguide, krealestate365, koreamedicaltour1).
                    duplicate_issues += same_topic_issues(title, existing_items)
                    if normalize_title(title) in recent_title_keys or duplicate_issues:
                        raise RuntimeError("duplicate title gate: " + ("; ".join(duplicate_issues[:3]) or "exact or normalized duplicate title"))
                    break
                except (RuntimeError, ValueError) as gate_exc:  # ValueError covers JSONDecodeError (empty/non-JSON model output)
                    retriable = isinstance(gate_exc, ValueError) or any(
                        k in str(gate_exc) for k in ("adsense structure gate", "language mismatch", "quality gate", "duplicate title gate", "ARTICLE_LENGTH_BLOCKED", "SEO readiness gate"))
                    if not retriable or attempt == 5:
                        raise
                    print(f"generation retry {attempt + 1} for {site['key']}: {str(gate_exc)[:120]}")
                    _msg = str(gate_exc)
                    _m = _re.search(r"(\d{3,5}) (?:visible )?characters", _msg)
                    _n = int(_m.group(1)) if _m else 0
                    if ("ARTICLE_LENGTH_BLOCKED" in _msg or "length quality gate" in _msg) and _n and _n < 2500:
                        hint = (f"\nIMPORTANT: your previous draft had only {_n} visible characters. Write a clearly LONGER article "
                                "of 3000-3500 visible characters (excluding spaces and HTML) in either language, "
                                "with fuller paragraphs of practical detail under every heading.")
                    elif ("ARTICLE_LENGTH_BLOCKED" in _msg or "length quality gate" in _msg) and _n > 4500:
                        _cut = max(1, round((_n - 3300) * 100 / _n))
                        hint = (f"\nIMPORTANT: your previous draft had {_n} visible characters, far too long (limit 4500, target 3300). Cut roughly {_cut}% of the text: shorten every paragraph, merge or trim sections and drop examples. Rewrite it TIGHTER at "
                                "3000-3500 visible characters (excluding spaces and HTML): fewer sections, no repetition, no filler. "
                                "Never exceed 3800. For English, use only 480-540 words TOTAL including headings and lists; "
                                "Keep the required FAQ and all required headings concise, not omitted. Preserve required sources and practical details.")
                    else:
                        hint = "\nIMPORTANT: your previous draft failed a deterministic editorial quality gate. Correct this exact issue before returning new JSON: " + str(gate_exc) + ". Use a concrete subject-led title; never use a generic gerund opener or stock AI phrasing. Return one valid JSON object only."
                    if _msg.startswith(("title quality gate:", "duplicate title gate:")):
                        # Repeating the same broad editorial angle after a title rejection
                        # can reproduce the same headline frame even with a generic repair hint.
                        headline_moves = (
                            "Lead with one named document, question or step the reader can check before deciding.",
                            "Choose a different concrete decision within the assigned topic and lead with its practical consequence.",
                            "Take a fresh reader situation within the assigned topic and start with the specific outcome, not an action verb.",
                            "Pick a narrower subtopic that no recent title covers (a different place, product type, rule or cost) and name it first.",
                            "Write about a question readers ask that none of the recent titles answers, and put that question's subject first.",
                        )
                        hint += ("\nHeadline retry " + str(attempt + 1) + ": " + headline_moves[min(attempt, len(headline_moves) - 1)]
                                 + " Avoid how-to, versus/comparison, and generic country-first framing. "
                                   "Do not recycle any recent title's premise. Align the new body with the headline; "
                                   "do not add unverified facts or change the requested topic.")
                    if isinstance(gate_exc, RejectedBloggerDraft):
                        hint += gate_exc.repair_context()
            try:  # free image chain; failure must never block publication
                image_policy = os.environ.get("BLOGGER_IMAGE_POLICY", "auto_free").strip().lower()
                found = None if image_policy == "none" else pick_image(image_subject or site['theme'], alternates=[site['theme']], publication_key=f"blogger:{site['id']}:{marker}")
                # Free-only rule: relevant free stock/AI image or no image; never a generic topic card.
                if found and found.get("url") in recent_image_urls:
                    print(f"duplicate image blocked for {site['key']}; publishing without reused image")
                    found = None
                if found and found.get("url"):
                    _lang = "ko" if str(site["language"]).lower().startswith("ko") else "en"
                    body = insert_image(body, found, image_alt(image_subject or site["theme"], title, _lang))
            except Exception as exc:
                print(f"image step skipped: {type(exc).__name__}")
            body = format_article(body, site["url"])
            # 2026-12-12 format v2: linked table of contents + 3 internal links to earlier live posts
            _lang = "ko" if str(site["language"]).lower().startswith("ko") else "en"
            body = add_toc(body, _lang)
            _live = [{"title": str(p.get("title", "")), "url": str(p.get("url", ""))}
                     for p in existing_items if str(p.get("status", "LIVE")).upper() == "LIVE" and p.get("url")]
            _rel = related_block(choose_related(_live, title, seed=marker), title, _lang)
            if _rel:
                body = body + "\n" + _rel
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
                from automation_hub.coupang_partners import apply_footer
                affiliate_lang = "ko" if re.search(r"[가-힣]", body) else "en"
                body = apply_footer(body, title, site.get("key", ""), affiliate_lang)
            assert_blog_language(site["id"], title, body)  # 2026-12-20: last check before the post is created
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
                ok = bool(post.get("id")) and str(post.get("status", "")).upper() == "SCHEDULED"
                results.append({"site": site["key"], "status": "scheduled" if ok else "verification_failed",
                                "url": post.get("url", url), "post_id": post.get("id", ""),
                                "scheduled_at": scheduled_kst.strftime("%Y-%m-%dT%H:%M"),
                                "seo_readiness_score": seo_score, "seo_check_failures": seo_failures,
                                **public_search_description_receipt(expected=description,
                                    editor_url=f"https://www.blogger.com/blog/post/edit/{site['id']}/{post.get('id', '')}"),
                                "search_description_status": "required_in_blogger_editor_before_publication"})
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
                import time as _t
                check = requests.get(url, timeout=30)
                for _n in range(3):  # Blogger throttles shared runner IPs (429) and lags briefly (404)
                    if check.status_code == 200:
                        break
                    _t.sleep(8 * (_n + 1))
                    check = requests.get(url, timeout=30)
                ok = check.status_code == 200 and marker in check.text and title in check.text
                if not ok and check.status_code in (404, 429):
                    # public page unreachable from this IP: confirm through the authenticated API instead
                    api_status = str(post.get("status", ""))  # insert response already reports LIVE
                    try:
                        api_post = requests.get(f"{endpoint}/{post.get('id', '')}", headers=headers, timeout=30)
                        if api_post.ok:
                            api_status = str(api_post.json().get("status", api_status))
                    except requests.RequestException:
                        pass
                    ok = api_status == "LIVE" and bool(post.get("id"))
                    print(f"verify {site['key']}: public HTTP {check.status_code}, api status {api_status}")
                metadata = public_search_description_receipt(
                    html_source=check.text, http_status=check.status_code,
                    page_identity_verified=marker in check.text and bool(title) and title in check.text,
                    expected=description, editor_url=f"https://www.blogger.com/blog/post/edit/{site['id']}/{post.get('id', '')}")
                results.append({"site": site["key"], "status": "published" if ok else "verification_failed", "image_engine": (found or {}).get("provider", "none") if "found" in locals() else "none", "url": url, "post_id": post.get("id", ""), "http": check.status_code, "seo_readiness_score": seo_score, "seo_check_failures": seo_failures, "seo_readiness_scope": "generated_draft_not_public_metadata", **metadata})
            failed = failed or not ok
        except Exception as exc:
            failed = True
            results.append({"site": site["key"], "status": "failed", "error": str(exc)[:500]})
        RESULT.write_text(json.dumps({"run_key": run_key, "updated_at": datetime.now(timezone.utc).isoformat(), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    expected = {"drafted", "drafted_existing"} if draft_mode else ({"scheduled"} if os.environ.get("BLOGGER_SCHEDULE_AT", "").strip() else {"published", "existing"})
    exact_complete = len(results) == expected_count and len({r.get("site") for r in results}) == expected_count and all(r.get("status") in expected for r in results)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if failed or not exact_complete else 0


if __name__ == "__main__":
    raise SystemExit(main())
