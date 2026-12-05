import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.autopost_current as current_wp
import scripts.autopost_mega as mega
import scripts.daily_publication_floor as floor
import scripts.wp_health_audit as wp_audit
import scripts.wp_publish_hardening as wp_hard
from automation_hub.public_verifier import PublicationVerification


def _make_valid_body(chars_per_section=850, sections=2):
    parts = ["<p>Opening summary explaining the core regulatory procedure in South Korea.</p>"]
    for idx in range(1, sections + 1):
        parts.append(
            f"<h2>Section {idx}: Key Requirements</h2>"
            f"<p>{'detailed policy guidance ' * (chars_per_section // 20)}</p>"
        )
    return "".join(parts)


def test_wp_quality_gate_blocks_empty_title_thin_content_and_zero_h2():
    good_body = _make_valid_body()

    # Empty / whitespace / HTML-only titles blocked
    for bad_title in ("", "   ", "<span>   </span>"):
        ok, issues, _ = wp_hard.validate_wp_content_quality(bad_title, good_body, is_newsroom=False)
        assert not ok
        assert "empty_title" in issues

    # Exact regression for koreanews365.com 294-char / 66-word / H2=0 thin post
    thin_koreanews = "<p>" + ("속보 요약 기사 본문입니다. " * 22) + "</p>"
    ok_news, issues_news, metrics_news = wp_hard.validate_wp_content_quality(
        "국회 본회의 주요 법안 처리 속보",
        thin_koreanews,
        is_newsroom=True,
    )
    assert not ok_news
    assert metrics_news["visible_chars"] < 1500
    assert metrics_news["h2_count"] == 0
    assert any(i.startswith("thin_content:") for i in issues_news)
    assert any(i.startswith("missing_h2_structure:") for i in issues_news)

    # >= 1,500 chars without H2 still blocked
    no_h2_long = "<p>" + ("substantive regulatory detail " * 90) + "</p>"
    ok_h2, issues_h2, metrics_h2 = wp_hard.validate_wp_content_quality(
        "Korea Tax Filing Requirements for Foreign Residents",
        no_h2_long,
        is_newsroom=False,
    )
    assert not ok_h2
    assert metrics_h2["visible_chars"] >= 1500
    assert metrics_h2["h2_count"] == 0
    assert any(i.startswith("missing_h2_structure:") for i in issues_h2)

    # Affiliate blocks must not inflate a thin post past 1,500 chars
    inflated = (
        "<h2>Overview</h2><h2>Steps</h2><p>Short article text.</p>"
        "<!-- LONDON-COUPANG-PARTNERS-START -->"
        + ("<p>Affiliate filler product text " * 200)
        + "<!-- LONDON-COUPANG-PARTNERS-END -->"
    )
    ok_aff, issues_aff, _ = wp_hard.validate_wp_content_quality("Valid Title Here", inflated, is_newsroom=False)
    assert not ok_aff
    assert any(i.startswith("thin_content:") for i in issues_aff)

    # Valid >= 1,500 char article with H2 passes for both standard WP and koreanews365
    ok_blog, issues_blog, m_blog = wp_hard.validate_wp_content_quality(
        "Foreign Resident Tax Filing Checklist in Seoul",
        good_body,
        is_newsroom=False,
    )
    assert ok_blog and issues_blog == [] and m_blog["visible_chars"] >= 1500 and m_blog["h2_count"] >= 2

    news_body = _make_valid_body(chars_per_section=1650, sections=1)
    ok_kr, issues_kr, m_kr = wp_hard.validate_wp_content_quality(
        "정부 외국인 체류 제도 개편안 발표",
        news_body,
        is_newsroom=True,
    )
    assert ok_kr and issues_kr == [] and m_kr["visible_chars"] >= 1500 and m_kr["h2_count"] >= 1


def test_autopost_current_blocks_koreanews_thin_draft_and_empty_title_before_api_write(monkeypatch):
    monkeypatch.setenv("KOREANEWS365COM", "dummy-pass")
    post_called = False

    def fail_if_called(*args, **kwargs):
        nonlocal post_called
        post_called = True
        raise AssertionError("WordPress POST API must never be called for thin/H2=0/blank-title content")

    monkeypatch.setattr(mega.requests, "post", fail_if_called)

    koreanews_site = {
        "url": "https://koreanews365.com",
        "theme": "Breaking News",
        "wp_pass_env": "KOREANEWS365COM",
        "mode": "news",
        "lang": "ko",
    }
    thin_html = "<p>" + ("짧은 속보 본문 " * 30) + "</p>"

    # autopost_current installs hardened wp_post onto autopost_mega.wp_post
    res_thin = current_wp.base.wp_post(
        koreanews_site, "속보 제목", thin_html, "메타 설명", ["속보"], [], [], "속보", 80, {"name": "Desk"}
    )
    assert res_thin["ok"] is False
    assert "WP_QUALITY_GATE_BLOCKED" in res_thin["error"]
    assert post_called is False

    res_blank = current_wp.base.wp_post(
        koreanews_site, "   ", _make_valid_body(1650, 1), "메타 설명", ["속보"], [], [], "속보", 80, {"name": "Desk"}
    )
    assert res_blank["ok"] is False
    assert "empty_title" in res_blank["error"]
    assert post_called is False
    assert current_wp.base.WP_ACCEPT_MIN == 1500


def test_wp_post_publish_verification_requires_url_id_status_image_and_alt():
    site_url = "https://k-health365.com"
    post_url = "https://k-health365.com/senior-vitamin-d-guide/"
    title = "Senior Vitamin D Screening Guide in Korea"

    class FakeResp:
        def __init__(self, status_code=200, payload=None):
            self.status_code = status_code
            self._payload = payload or {}

        def json(self):
            return self._payload

    class FakeRequests:
        def __init__(self, handler):
            self._handler = handler

        def get(self, url, **kw):
            return self._handler(url, **kw)

    def ok_public(u, t, site_url=""):
        return PublicationVerification(True, u, final_url=u, http_status=200, title=t, attempt=1)

    # 1. Full valid verification passes
    def handle_ok(url, **kw):
        if "/wp-json/wp/v2/posts/42" in url:
            return FakeResp(200, {
                "id": 42,
                "status": "publish",
                "title": {"rendered": title},
                "featured_media": 77,
                "content": {"rendered": "<p>Article body</p>"},
            })
        if "/wp-json/wp/v2/media/77" in url:
            return FakeResp(200, {
                "id": 77,
                "source_url": "https://k-health365.com/wp-content/uploads/2026/12/vitamin.jpg",
                "alt_text": title,
            })
        raise AssertionError(f"Unexpected GET {url}")

    ok, details = wp_hard.verify_wp_post_publication(
        site_url, "user", "pw",
        post_id=42, post_url=post_url, expected_title=title,
        expected_status="publish", expected_featured_media_id=77,
        requests_mod=FakeRequests(handle_ok), verify_pub_fn=ok_public,
    )
    assert ok is True
    assert details["issues"] == []
    assert details["image_verified"] is True
    assert details["alt_verified"] is True

    # 2. Missing ALT text on featured media must FAIL verification
    def handle_no_alt(url, **kw):
        if "/wp-json/wp/v2/posts/42" in url:
            return FakeResp(200, {
                "id": 42,
                "status": "publish",
                "title": {"rendered": title},
                "featured_media": 77,
                "content": {"rendered": "<p>Article body</p>"},
            })
        if "/wp-json/wp/v2/media/77" in url:
            return FakeResp(200, {
                "id": 77,
                "source_url": "https://k-health365.com/wp-content/uploads/2026/12/vitamin.jpg",
                "alt_text": "   ",
            })
        raise AssertionError(f"Unexpected GET {url}")

    ok_alt, details_alt = wp_hard.verify_wp_post_publication(
        site_url, "user", "pw",
        post_id=42, post_url=post_url, expected_title=title,
        expected_status="publish", expected_featured_media_id=77,
        requests_mod=FakeRequests(handle_no_alt), verify_pub_fn=ok_public,
    )
    assert ok_alt is False
    assert "featured_media_missing_alt" in details_alt["issues"]
    assert details_alt["alt_verified"] is False

    # 3. Draft status or missing featured + body image (affiliate logos only) must FAIL
    def handle_draft_no_img(url, **kw):
        return FakeResp(200, {
            "id": 42,
            "status": "draft",
            "title": {"rendered": title},
            "featured_media": 0,
            "content": {
                "rendered": (
                    "<p>Body</p><!-- LONDON-COUPANG-PARTNERS-START -->"
                    '<img src="https://example.com/logo.png" alt="Coupang Partners company logo"/>'
                    "<!-- LONDON-COUPANG-PARTNERS-END -->"
                )
            },
        })

    ok_bad, details_bad = wp_hard.verify_wp_post_publication(
        site_url, "user", "pw",
        post_id=42, post_url=post_url, expected_title=title,
        expected_status="publish", expected_featured_media_id=0,
        requests_mod=FakeRequests(handle_draft_no_img), verify_pub_fn=ok_public,
    )
    assert ok_bad is False
    assert any("post_status_mismatch" in i for i in details_bad["issues"])
    assert "missing_featured_and_body_image" in details_bad["issues"]


def test_hardened_wp_post_wrapper_rejects_unverified_post_after_publish(monkeypatch):
    site = {
        "url": "https://k-health365.com",
        "theme": "Health",
        "wp_pass_env": "KHEALTH365COM",
        "mode": "blog",
        "lang": "en",
    }
    monkeypatch.setenv("KHEALTH365COM", "dummy-pass")

    def fake_orig_wp_post(*args, **kwargs):
        return {
            "ok": True,
            "post_id": 101,
            "url": "https://k-health365.com/sample-post/",
            "status": "publish",
            "title": "Valid Title",
        }

    class FakeResp:
        status_code = 200

        def json(self):
            return {
                "id": 101,
                "status": "publish",
                "title": {"rendered": "Valid Title"},
                "featured_media": 0,
                "content": {"rendered": "<p>No editorial image here</p>"},
            }

    monkeypatch.setattr(mega.requests, "get", lambda *a, **k: FakeResp())
    monkeypatch.setattr(
        mega,
        "verify_publication",
        lambda u, t, site_url="": PublicationVerification(True, u, final_url=u, http_status=200, title=t, attempt=1),
    )

    wrapped = wp_hard.make_hardened_wp_post(mega, fake_orig_wp_post)
    res = wrapped(site, "Valid Title", _make_valid_body(), "meta", ["tag"], [], [], "kw", 85, {"name": "Desk"})
    assert res["ok"] is False
    assert "WP_POST_PUBLISH_VERIFICATION_FAILED" in res["error"]
    assert "missing_featured_and_body_image" in res["verification"]["issues"]


def test_wp_isolated_main_continues_when_dns_ssl_or_keyword_fails(monkeypatch, tmp_path):
    sites = [
        {"url": "https://jobkorea365.com", "theme": "Jobs", "wp_pass_env": "JOBKOREA365COM", "mode": "blog", "lang": "ko", "keywords_file": str(tmp_path / "missing.txt")},
        {"url": "https://kstudy365.com", "theme": "Study", "wp_pass_env": "KSTUDY365COM", "mode": "blog", "lang": "ko", "keywords_file": str(tmp_path / "missing.txt")},
        {"url": "https://k-health365.com", "theme": "Health", "wp_pass_env": "KHEALTH365COM", "mode": "blog", "lang": "ko", "keywords_file": str(tmp_path / "missing.txt")},
    ]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WP_AUTOPUBLISH_ENABLED", "true")
    monkeypatch.setenv("TARGET_SITE_URL", "")
    monkeypatch.setenv("SITE_FILTER_URL", "")
    monkeypatch.setenv("NEWSROOM_REQUIRE_PUBLICATION", "false")
    monkeypatch.setenv("JOBKOREA365COM", "p1")
    monkeypatch.setenv("KSTUDY365COM", "p2")
    monkeypatch.setenv("KHEALTH365COM", "p3")

    monkeypatch.setattr(mega, "SITES_CONFIG", sites)
    monkeypatch.setattr(mega, "_log_buf", [])
    monkeypatch.setattr(mega, "get_slot_posts", lambda site, slot: 1)
    monkeypatch.setattr(
        mega,
        "fetch_recent_wp_titles",
        lambda u, pw: (_ for _ in ()).throw(OSError("NXDOMAIN")) if "jobkorea365" in u else set(),
    )

    def fake_reachable(u, timeout=12):
        if "jobkorea365" in u:
            raise OSError("DNS lookup failed: NXDOMAIN")
        return True

    monkeypatch.setattr(mega, "is_site_reachable", fake_reachable)
    monkeypatch.setattr(
        mega,
        "load_live_general_keyword",
        lambda site: "korean red ginseng benefits"
        if "k-health365" in site["url"]
        else (_ for _ in ()).throw(RuntimeError("SSL handshake error")),
    )

    published_sites = []

    def fake_process_one(site, kw):
        published_sites.append((site["url"], kw))
        mega.log(site["url"], site["theme"], kw, "Valid Title", site["url"] + "/post/", 85, 1, "✅ OK")
        return True

    monkeypatch.setattr(mega, "process_one", fake_process_one)
    wp_hard.run_isolated_wp_main(mega)

    assert [u for u, _ in published_sites] == ["https://k-health365.com"]
    receipt = json.loads((tmp_path / "newsroom_publish_result.json").read_text(encoding="utf-8"))
    statuses = {r["site"]: r["status"] for r in receipt["records"]}
    assert statuses["https://jobkorea365.com"] == "❌ site_isolated_error"
    assert statuses["https://kstudy365.com"] == "❌ unhandled_exception"
    assert statuses["https://k-health365.com"] == "✅ OK"


def test_daily_publication_floor_isolates_site_dns_and_reconcile_errors(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_REPOSITORY", "huh0303-cmyk/-WP-QWEN-autobot")
    monkeypatch.setenv("GH_DISPATCH_TOKEN", "dummy")
    monkeypatch.setenv("KHEALTH365COM", "dummy-pass")
    sites = [
        {"site_id": "wp_jobkorea365", "platform": "wordpress", "url": "https://jobkorea365.com", "secret_name": "JOBKOREA365COM"},
        {"site_id": "wp_kstudy365", "platform": "wordpress", "url": "https://kstudy365.com", "secret_name": "KSTUDY365COM"},
        {"site_id": "wp_khealth365", "platform": "wordpress", "url": "https://k-health365.com", "secret_name": "KHEALTH365COM"},
    ]
    monkeypatch.setattr(floor, "force_ipv4_dns", lambda: None)
    monkeypatch.setattr(floor, "sites_for", lambda platform: sites)
    monkeypatch.setattr(floor, "slot_open", lambda slot, now: True)

    def fake_public_status(site, now):
        if site["site_id"] == "wp_jobkorea365":
            raise OSError("NXDOMAIN")
        return {"status": "DUE"}

    monkeypatch.setattr(floor, "public_status", fake_public_status)

    dispatched_sites = []

    class FakeGitHub:
        def __init__(self, repo, token):
            pass

        def load(self, sid):
            if sid == "wp_kstudy365":
                raise RuntimeError("transient state corruption")
            return {}, "sha1"

        def save(self, sid, state, sha):
            return "sha2"

        def dispatch(self, workflow, inputs):
            dispatched_sites.append(inputs["target_site_url"])
            return 999

    monkeypatch.setattr(floor, "GitHub", FakeGitHub)
    monkeypatch.setattr(sys, "argv", ["daily_publication_floor.py", "--platform", "wordpress", "--max-dispatch", "4"])

    floor.main()

    assert dispatched_sites == ["https://k-health365.com"]
    report = json.loads((tmp_path / "artifacts/daily-publication-floor-wordpress.json").read_text(encoding="utf-8"))
    by_id = {row["site_id"]: row["status"] for row in report["sites"]}
    assert by_id["wp_jobkorea365"] == "READ_ERROR"
    assert by_id["wp_kstudy365"] == "RECONCILIATION_ERROR"
    assert by_id["wp_khealth365"] == "DISPATCHED"


def test_wp_health_audit_regex_fixes_whitespace_w_titles_and_template_leak(monkeypatch):
    # L21: plain() must collapse whitespace (spaces, tabs, newlines) after stripping HTML
    assert wp_audit.plain("<p>Hello   world\n\tfrom\r\nKorea</p>") == "Hello world from Korea"

    # L47 & L56: distinct English titles containing 'w' must NOT collapse to 'w'/'ww' false duplicates,
    # and template_leak regex must compile cleanly without re.error.
    long_body = "<p>" + ("Substantive editorial reporting from Seoul. " * 20) + "</p>"
    distinct_w_posts = [
        {"id": 1, "date": "2026-12-01T09:00:00", "link": "https://example.com/1", "featured_media": 101,
         "title": {"rendered": "Seoul Winter Transit Pass Guide"}, "content": {"rendered": long_body}},
        {"id": 2, "date": "2026-11-30T09:00:00", "link": "https://example.com/2", "featured_media": 102,
         "title": {"rendered": "Korea Work Visa Renewal Checklist"}, "content": {"rendered": long_body}},
        {"id": 3, "date": "2026-11-29T09:00:00", "link": "https://example.com/3", "featured_media": 103,
         "title": {"rendered": "Weekend Weather Advisory in Busan"}, "content": {"rendered": long_body}},
        {"id": 4, "date": "2026-11-28T09:00:00", "link": "https://example.com/4", "featured_media": 104,
         "title": {"rendered": "Wellness Clinic Screening Overview"}, "content": {"rendered": long_body}},
    ]

    class FakeResp:
        def __init__(self, status_code=200, payload=None):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

    def fake_fetch(url, params=None):
        if "/wp-json/wp/v2/posts" in url:
            return FakeResp(200, distinct_w_posts)
        return FakeResp(200, {})

    monkeypatch.setattr(wp_audit, "fetch", fake_fetch)
    res_clean = wp_audit.inspect({"site": "wp_example", "url": "https://example.com"})
    assert res_clean["status"] == "green"
    assert res_clean["exact_duplicate_titles"] == 0
    assert res_clean["content_flags"] == 0
    assert "error" not in res_clean

    # Genuine punctuation-variant duplicates and template leaks must still be detected as red
    bad_posts = [
        {"id": 10, "date": "2026-12-01T09:00:00", "link": "https://example.com/10", "featured_media": 201,
         "title": {"rendered": "Korea Work Visa: Renewal Steps"}, "content": {"rendered": long_body}},
        {"id": 11, "date": "2026-11-30T09:00:00", "link": "https://example.com/11", "featured_media": 202,
         "title": {"rendered": "Korea Work Visa - Renewal Steps!"}, "content": {"rendered": long_body + "<p>[Image Prompt: Seoul street]</p>"}},
    ]
    monkeypatch.setattr(
        wp_audit,
        "fetch",
        lambda url, params=None: FakeResp(200, bad_posts) if "/wp-json/wp/v2/posts" in url else FakeResp(200, {}),
    )
    res_bad = wp_audit.inspect({"site": "wp_example", "url": "https://example.com"})
    assert res_bad["status"] == "red"
    assert res_bad["exact_duplicate_titles"] == 1
    assert res_bad["content_flags"] == 1

