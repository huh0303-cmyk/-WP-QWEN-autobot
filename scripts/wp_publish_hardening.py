"""WordPress publishing hardening: quality gates, per-site failure isolation, and post-publish verification.

Applied automatically by scripts/autopost_current.py (the active entrypoint for all
WordPress and Koreanews365 publishing workflows).
"""
from __future__ import annotations

import html as html_lib
import os
import random
import re
import time
from pathlib import Path

import requests

from automation_hub.editorial_readability import format_article
from automation_hub.public_verifier import verify_publication

WP_MIN_VISIBLE_CHARS = 1500
WP_ACCEPT_MAX = 4500
WP_MIN_H2_BLOG = 2
WP_MIN_H2_NEWSROOM = 1
KOREANEWS_URLS = {"https://koreanews365.com", "http://koreanews365.com"}


def _strip_wp_affiliate_blocks(content_html: str) -> str:
    cleaned = str(content_html or "")
    for start_m, end_m in (
        ("<!-- LONDON-COUPANG-PARTNERS-START -->", "<!-- LONDON-COUPANG-PARTNERS-END -->"),
        ("<!-- LONDON-AFFILIATE-HEADER-START -->", "<!-- LONDON-AFFILIATE-HEADER-END -->"),
        ("<!-- KHEALTH365-COUPANG-START -->", "<!-- KHEALTH365-COUPANG-END -->"),
        ("<!-- LONDON-SEOULMALL-WIDGET-START -->", "<!-- LONDON-SEOULMALL-WIDGET-END -->"),
    ):
        cleaned = re.sub(re.escape(start_m) + r".*?" + re.escape(end_m), "", cleaned, flags=re.S)
    cleaned = re.sub(
        r'<section\b[^>]*class=["\'][^"\']*london-coupang-wrap[^"\']*["\'][^>]*>[\s\S]*?</section>',
        "",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(
        r'<div\b[^>]*class=["\'][^"\']*london-affiliate-partner-strip[^"\']*["\'][^>]*>[\s\S]*?</div>',
        "",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", cleaned)
    return cleaned


def extract_wp_editorial_images(content_html: str) -> list[dict[str, str]]:
    """Extract editorial <img> tags (src, alt) outside affiliate/commerce blocks."""
    cleaned = _strip_wp_affiliate_blocks(content_html)
    images: list[dict[str, str]] = []
    for tag in re.findall(r"<img\b[^>]*>", cleaned, flags=re.I):
        src_m = re.search(r'\bsrc\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, flags=re.I)
        alt_m = re.search(r'\balt\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, flags=re.I)
        src = html_lib.unescape((src_m.group(1) or src_m.group(2) or "").strip()) if src_m else ""
        alt = html_lib.unescape((alt_m.group(1) or alt_m.group(2) or "").strip()) if alt_m else ""
        if src:
            images.append({"src": src, "alt": alt})
    return images


def validate_wp_content_quality(
    title: str,
    body_html: str,
    *,
    is_newsroom: bool = False,
    min_chars: int = WP_MIN_VISIBLE_CHARS,
    max_chars: int | None = None,
    min_h2: int | None = None,
) -> tuple[bool, list[str], dict]:
    """Strict WP pre-publish quality gate: non-empty title, >=1,500 visible chars, and H2 structure."""
    issues: list[str] = []
    title_clean = str(title or "").strip()
    title_visible = html_lib.unescape(re.sub(r"<[^>]*>", " ", title_clean)).strip()
    if not title_clean or not title_visible:
        issues.append("empty_title")

    editorial_html = _strip_wp_affiliate_blocks(body_html)
    plain = html_lib.unescape(re.sub(r"<[^>]*>", " ", editorial_html))
    visible_chars = len(re.sub(r"\s+", "", plain))
    if visible_chars < min_chars:
        issues.append(f"thin_content:{visible_chars}<{min_chars}")
    if max_chars is not None and not is_newsroom and visible_chars > max_chars:
        issues.append(f"content_too_long:{visible_chars}>{max_chars}")

    required_h2 = min_h2 if min_h2 is not None else (WP_MIN_H2_NEWSROOM if is_newsroom else WP_MIN_H2_BLOG)
    h2_headings = [
        html_lib.unescape(re.sub(r"<[^>]*>", " ", m)).strip()
        for m in re.findall(r"(?is)<h2\b[^>]*>(.*?)</h2>", editorial_html)
    ]
    h2_count = sum(1 for h in h2_headings if h)
    if h2_count < required_h2:
        issues.append(f"missing_h2_structure:{h2_count}<{required_h2}")

    return len(issues) == 0, issues, {
        "visible_chars": visible_chars,
        "h2_count": h2_count,
        "required_min_chars": min_chars,
        "required_h2": required_h2,
    }


def verify_wp_post_publication(
    site_url: str,
    wp_user: str,
    wp_pass: str,
    *,
    post_id,
    post_url: str,
    expected_title: str,
    expected_status: str = "publish",
    expected_featured_media_id: int = 0,
    require_image: bool = True,
    content_html: str = "",
    rest_post: dict | None = None,
    requests_mod=None,
    verify_pub_fn=None,
) -> tuple[bool, dict]:
    """Post-publish verification requiring live URL, post ID, published status, image, and ALT."""
    req = requests_mod or requests
    verifier = verify_pub_fn or verify_publication
    issues: list[str] = []

    pid_str = str(post_id or "").strip()
    url_clean = str(post_url or "").strip()
    title_clean = str(expected_title or "").strip()
    if not pid_str or pid_str == "0":
        issues.append("missing_post_id")
    if not re.match(r"^https?://[^\s/]+", url_clean, re.I):
        issues.append("missing_or_invalid_url")
    if not title_clean:
        issues.append("empty_title")

    api_post = rest_post if isinstance(rest_post, dict) else {}
    if not api_post and pid_str and pid_str != "0":
        try:
            vr = req.get(
                f"{site_url.rstrip('/')}/wp-json/wp/v2/posts/{pid_str}",
                auth=(wp_user, wp_pass),
                timeout=15,
            )
            if vr.status_code == 200:
                api_post = vr.json() or {}
            else:
                issues.append(f"rest_post_fetch_http_{vr.status_code}")
        except (requests.RequestException, OSError, ValueError) as exc:
            issues.append(f"rest_post_fetch_error:{type(exc).__name__}")

    verified_status = str(api_post.get("status") or "").strip().lower()
    if verified_status != expected_status:
        issues.append(f"post_status_mismatch:{verified_status or 'missing'}!={expected_status}")

    raw_api_title = api_post.get("title")
    api_title = (
        raw_api_title.get("rendered", "") if isinstance(raw_api_title, dict) else str(raw_api_title or "")
    )
    api_title_visible = html_lib.unescape(re.sub(r"<[^>]*>", " ", api_title)).strip()
    if not api_title_visible:
        issues.append("empty_published_title")

    public_ver = verifier(url_clean, title_clean, site_url=site_url)
    if not public_ver.ok:
        issues.append(f"public_verification_failed:{public_ver.error_code or 'unknown'}")

    featured_id = int(api_post.get("featured_media") or expected_featured_media_id or 0)
    featured_image_url = ""
    featured_alt_text = ""
    featured_ok = False
    featured_alt_ok = False
    if featured_id > 0:
        try:
            mr = req.get(
                f"{site_url.rstrip('/')}/wp-json/wp/v2/media/{featured_id}",
                auth=(wp_user, wp_pass),
                timeout=15,
            )
            if mr.status_code == 200:
                media_data = mr.json() or {}
                featured_image_url = str(media_data.get("source_url") or "").strip()
                featured_alt_text = str(media_data.get("alt_text") or "").strip()
                featured_ok = bool(re.match(r"^https?://[^\s/]+", featured_image_url, re.I))
                featured_alt_ok = bool(featured_alt_text)
                if not featured_ok:
                    issues.append("featured_media_missing_source_url")
                if not featured_alt_ok:
                    issues.append("featured_media_missing_alt")
            else:
                issues.append(f"featured_media_fetch_http_{mr.status_code}")
        except (requests.RequestException, OSError, ValueError) as exc:
            issues.append(f"featured_media_fetch_error:{type(exc).__name__}")

    raw_api_content = api_post.get("content")
    api_content_html = (
        raw_api_content.get("rendered", "") if isinstance(raw_api_content, dict) else str(raw_api_content or "")
    )
    body_images = extract_wp_editorial_images(api_content_html or content_html)
    body_has_image = bool(body_images)
    body_missing_alt = any(not img["alt"].strip() for img in body_images)
    if body_missing_alt:
        issues.append("body_image_missing_alt")

    image_verified = (not require_image) or featured_ok or body_has_image
    if require_image and not (featured_ok or body_has_image):
        issues.append("missing_featured_and_body_image")
    alt_verified = (not require_image) or (
        ((featured_ok and featured_alt_ok) or (body_has_image and not body_missing_alt))
        and not body_missing_alt
        and (not featured_ok or featured_alt_ok)
    )
    if (
        require_image
        and not alt_verified
        and "featured_media_missing_alt" not in issues
        and "body_image_missing_alt" not in issues
    ):
        issues.append("missing_image_alt")

    ok = len(issues) == 0
    return ok, {
        "ok": ok,
        "post_id": post_id,
        "url": public_ver.final_url or url_clean,
        "status": verified_status,
        "featured_media_id": featured_id,
        "featured_image_url": featured_image_url,
        "featured_alt_text": featured_alt_text,
        "body_image_count": len(body_images),
        "image_verified": image_verified,
        "alt_verified": alt_verified,
        "public": public_ver.to_dict(),
        "issues": issues,
    }


def make_hardened_wp_post(base_module, original_wp_post):
    """Wrap autopost_mega.wp_post with strict quality gate and real post-publish verification."""

    def _hardened_wp_post(site, title, body_html, meta, tags, faq, images, keyword, score, reporter, category_hint=""):
        site_url = str((site or {}).get("url") or "").rstrip("/")
        is_koreanews = site_url.lower() in KOREANEWS_URLS
        is_newsroom = (site or {}).get("mode") in ("news", "news_en") or is_koreanews
        quality_ok, quality_issues, quality_metrics = validate_wp_content_quality(
            title,
            body_html,
            is_newsroom=is_newsroom,
            min_chars=WP_MIN_VISIBLE_CHARS,
            max_chars=None if is_newsroom else WP_ACCEPT_MAX,
        )
        if not quality_ok:
            return {
                "ok": False,
                "error": "WP_QUALITY_GATE_BLOCKED: " + "; ".join(quality_issues),
                "quality": quality_metrics,
            }
        if not is_koreanews:
            print(
                f"EDITORIAL_LENGTH_OK: {quality_metrics['visible_chars']} characters, "
                f"H2={quality_metrics['h2_count']} (accept {WP_MIN_VISIBLE_CHARS}-{WP_ACCEPT_MAX}, target 3000-3500)"
            )
            body_html = format_article(body_html, site_url, include_faq=False)
        else:
            print(
                f"NEWSROOM_QUALITY_OK: {quality_metrics['visible_chars']} characters, "
                f"H2={quality_metrics['h2_count']} (min {WP_MIN_VISIBLE_CHARS} chars)"
            )

        result = original_wp_post(site, title, body_html, meta, tags, faq, images, keyword, score, reporter, category_hint)
        if not isinstance(result, dict) or not result.get("ok"):
            return result
        if str(result.get("status") or "").strip().lower() != "publish":
            return result

        pw = os.getenv(site.get("wp_pass_env", ""), "")
        ver_ok, ver_details = verify_wp_post_publication(
            site_url,
            base_module.WP_USER,
            pw,
            post_id=result.get("post_id"),
            post_url=result.get("url", ""),
            expected_title=result.get("title", title),
            expected_status="publish",
            expected_featured_media_id=int(result.get("featured_media_id") or 0),
            require_image=True,
            content_html=body_html,
            requests_mod=base_module.requests,
            verify_pub_fn=base_module.verify_publication,
        )
        if not ver_ok:
            return {
                "ok": False,
                "post_id": result.get("post_id"),
                "status": result.get("status"),
                "url": result.get("url", ""),
                "error": "WP_POST_PUBLISH_VERIFICATION_FAILED: " + "; ".join(ver_details["issues"]),
                "verification": ver_details,
            }
        enriched = dict(result)
        enriched["url"] = ver_details["url"] or result.get("url", "")
        enriched["featured_media_id"] = ver_details["featured_media_id"]
        enriched["verification"] = ver_details
        return enriched

    return _hardened_wp_post


def run_isolated_wp_main(base_module) -> None:
    """Drop-in replacement for autopost_mega.main() with strict per-site failure isolation."""
    if os.getenv("WP_AUTOPUBLISH_ENABLED", "false").strip().lower() != "true":
        print("⛔ WordPress 자동발행 전면 중지: WP_AUTOPUBLISH_ENABLED=true가 아니므로 종료합니다.")
        print("   현재 운영 모드: 색인·품질 감사 우선 / 신규 발행 금지")
        return

    print(f"\n{'='*60}")
    print(f"🚀 autopost_current.py (isolated) — SLOT {base_module.RUN_SLOT} | {base_module.now_kst().strftime('%Y-%m-%d %H:%M:%S')} KST")
    print(f"   QUALITY_FLOOR: min_chars={WP_MIN_VISIBLE_CHARS}, H2 required (all WP sites)")
    print(f"   PER_SITE_ISOLATION: enabled (DNS/SSL/API failures never block healthy sites)")
    print(f"{'='*60}\n")

    ok = fail = skip = 0
    target_site_url = os.getenv("TARGET_SITE_URL", "").strip()
    site_filter_url = os.getenv("SITE_FILTER_URL", "").strip()

    print("📋 대상 사이트 최근 발행 제목 사전 로드 (중복 주제 방지)...")
    for s in base_module.SITES_CONFIG:
        s_url = str((s or {}).get("url") or "")
        if site_filter_url and s_url != site_filter_url:
            continue
        if target_site_url and s_url != target_site_url:
            continue
        pw = os.getenv(s.get("wp_pass_env", ""), "")
        if pw:
            try:
                base_module.fetch_recent_wp_titles(s_url, pw)
            except Exception as preload_exc:
                print(f"  ⚠️ 최근 제목 사전 로드 실패({s_url}): {type(preload_exc).__name__}: {preload_exc}")

    for site in base_module.SITES_CONFIG:
        url = str((site or {}).get("url") or "")
        theme = str((site or {}).get("theme") or "")
        if site_filter_url and url != site_filter_url:
            continue
        if target_site_url:
            if url != target_site_url:
                continue
            n = 1
        else:
            try:
                n = base_module.get_slot_posts(site, base_module.RUN_SLOT)
            except Exception as slot_exc:
                detail = f"{type(slot_exc).__name__}: {slot_exc}"[:500]
                print(f"  ❌ 슬롯 계산 오류({url}): {detail}")
                base_module.log(url, theme, "—", "", "", 0, 0, "❌ site_slot_error", detail)
                fail += 1
                continue
            if n == 0:
                print(f"⏭  {url} — 이번 슬롯 없음")
                continue

        print(f"\n{'─'*50}")
        print(f"🌐 {url} [{theme}] 슬롯{base_module.RUN_SLOT} → {n}건")

        try:
            if not base_module.is_site_reachable(url):
                print("  ⚠️ 연결 불가 → 스킵")
                for _ in range(n):
                    base_module.log(url, theme, "—", "", "", 0, 0, "⚠️ skip_unreachable")
                skip += n
                continue

            for i in range(n):
                kw = ""
                try:
                    force_kw = os.getenv("FORCE_KEYWORD", "").strip()
                    if force_kw and target_site_url:
                        kw = force_kw
                    else:
                        kw = (
                            "__news__"
                            if site["mode"] in ("news", "news_en")
                            else base_module.load_live_general_keyword(site)
                            or base_module.load_keyword(site["keywords_file"], url, f"{theme} guide 2026")
                        )
                    if site["mode"] not in ("news", "news_en"):
                        kw = base_module.sanitize_keyword(kw, f"{theme} guide 2026")
                        from editorial_topic_scope import choose_scoped_keyword

                        source_pool = Path(site["keywords_file"])
                        candidates = source_pool.read_text(encoding="utf-8-sig").splitlines() if source_pool.exists() else []
                        candidates = [c for c in candidates if not base_module._keyword_recently_covered(c, url)]
                        kw = choose_scoped_keyword(url, kw, candidates)
                    if base_module.process_one(site, kw):
                        ok += 1
                    else:
                        fail += 1
                except Exception as exc:
                    detail = f"{type(exc).__name__}: {exc}"[:500]
                    print(f"  ❌ 처리 중 예외({url}): {detail}")
                    base_module.log(url, theme, kw or "—", "", "", 0, 0, "❌ unhandled_exception", detail)
                    fail += 1
                if i < n - 1:
                    time.sleep(random.uniform(10, 18))
        except Exception as site_exc:
            detail = f"{type(site_exc).__name__}: {site_exc}"[:500]
            print(f"  ❌ 사이트 격리 예외({url}): {detail}")
            base_module.log(url, theme, "—", "", "", 0, 0, "❌ site_isolated_error", detail)
            fail += 1

    failed_records = [r for r in base_module._log_buf if r.get("status") not in {"✅ OK", "✅ DRAFT"}]
    for record in failed_records:
        detail = record.get("error") or record.get("status") or "unknown failure"
        detail = str(detail).replace("\n", " ").replace("\r", " ")[:500]
        print(f"::error title=WordPress gate::{record.get('site')} | {record.get('status')} | {detail}")
    base_module.flush_log()
    print(f"\n{'='*60}")
    print(f"✅ 완료 — 성공:{ok} / 실패:{fail} / 스킵:{skip}")
    print(f"{'='*60}\n")
    if os.getenv("NEWSROOM_REQUIRE_PUBLICATION", "false").strip().lower() == "true" and (fail or skip) and not ok:
        print(f"::error title=Publication failed::No post was published; failed={fail}, skipped={skip}. See newsroom_publish_result.json")
        raise SystemExit(1)


def install_wp_hardening(base_module):
    """Install quality gates, per-site isolation, and post-publish verification on autopost_mega."""
    base_module.WP_ACCEPT_MIN = WP_MIN_VISIBLE_CHARS

    orig_reachable = base_module.is_site_reachable

    def _safe_is_site_reachable(site_url, timeout=12):
        try:
            return orig_reachable(site_url, timeout=timeout)
        except (requests.RequestException, OSError) as exc:
            print(f"  ⚠️ REST 연결 확인 예외({site_url}): {type(exc).__name__}: {exc}")
            return False

    base_module.is_site_reachable = _safe_is_site_reachable
    hardened_wp_post = make_hardened_wp_post(base_module, base_module.wp_post)
    base_module.wp_post = hardened_wp_post
    base_module.main = lambda: run_isolated_wp_main(base_module)
    return hardened_wp_post
