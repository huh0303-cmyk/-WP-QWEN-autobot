import json
import sys
from pathlib import Path
import re
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.blogger_adsense_structure import structure_issues
import scripts.publish_blogger_33_now as pub33
from scripts.publish_blogger_33_now import (
    auto_trim_body,
    blogger_seo_score,
    extract_editorial_images,
    validate_editorial_images,
    validate_non_empty_title,
    verify_blogger_publication,
)
from automation_hub.editorial_readability import validate_article_length
from automation_hub.coupang_partners import select_products, apply_footer, DISCLOSURE
from scripts.blogger_free_image import pick_image, pick_internal_stock_image, insert_image


def test_english_in_depth_article_passes_both_gates():
    # 860-word English article (~5,000 visible characters)
    body = (
        "<p>This guide explains foreign investment procedures in Korea clearly.</p>"
        "<h2>Key takeaways</h2><ul><li>Takeaway 1</li><li>Takeaway 2</li><li>Takeaway 3</li></ul>"
        + "".join(f"<h2>Section {i} Detailed Guide</h2><p>{'practical insight analysis market data ' * 30}</p>" for i in range(5))
        + "<h2>Frequently asked questions</h2><p><strong>Q1: What are the requirements?</strong> A1.</p><p><strong>Q2: How long does it take?</strong> A2.</p><p><strong>Q3: Who is eligible?</strong> A3.</p>"
        "<h2>Before you decide</h2><ul><li><a href='https://www.gov.kr/'>Gov Korea</a></li><li><a href='https://www.fsc.go.kr/'>Financial Services Commission</a></li></ul>"
        "<p><em>Informational only, not professional advice; consult a qualified professional.</em></p>"
    )
    issues = structure_issues(body, "Investment in Korea", "en")
    assert issues == [], f"structure_issues failed: {issues}"

    count = validate_article_length(body, min_chars=2500, max_chars=6000)
    assert 2500 <= count <= 6000

    site = {"theme": "Investment in Korea", "language": "en"}
    score, failures = blogger_seo_score(site, "Foreign Investment Procedures in Korea: Key Guidelines", body, ["Investment"], "Complete guide to foreign investment procedures, legal compliance, and tax incentives in South Korea.")
    assert score >= 70
    assert not any("body length" in f for f in failures)


def test_auto_trim_body_safely_condenses_oversized_draft():
    # Draft with >6000 characters
    body = (
        "<p>Intro paragraph answering the main question directly.</p>"
        "<h2>Key takeaways</h2><ul><li>Point 1</li><li>Point 2</li><li>Point 3</li></ul>"
        + "".join(f"<h2>Section {i}</h2><p>{'detail ' * 150}</p><p>{'extra filler detail ' * 120}</p>" for i in range(5))
        + "<h2>Frequently asked questions</h2><p><strong>Q1</strong> A1</p><p><strong>Q2</strong> A2</p><p><strong>Q3</strong> A3</p>"
        "<h2>Before you decide</h2><ul><li><a href='https://www.gov.kr/'>Gov</a></li><li><a href='https://www.korea.kr/'>Korea</a></li></ul>"
        "<p><em>Informational only, not professional advice; consult a qualified professional.</em></p>"
    )
    trimmed = auto_trim_body(body, max_chars=6000)
    trimmed_len = validate_article_length(trimmed, min_chars=2500, max_chars=6000)
    assert 2500 <= trimmed_len <= 6000

    # Ensure all protected sections are fully preserved
    assert "Key takeaways" in trimmed
    assert "Frequently asked questions" in trimmed
    assert "Before you decide" in trimmed
    assert "Informational only, not professional advice" in trimmed


def test_coupang_partners_footer_and_ftc_disclosure_attached():
    products = select_products("Investment Guide", "Article body", "kinvest365", limit=10)
    assert len(products) == 10

    sample_html = "<p>First paragraph.</p><h2>Section</h2><p>Content.</p>"
    rendered = apply_footer(sample_html, "Korean Stock Investment Guide", "kinvest365", "en")

    # Coupang links and cards present
    assert "https://link.coupang.com/" in rendered
    assert "Shop on Coupang" in rendered or "Coupang" in rendered

    # FTC 공정위 mandatory disclosure present
    assert "이 게시물에는 쿠팡 파트너스 제휴 링크가 포함되어 있습니다" in rendered
    assert "attributable" in rendered.lower() or "commission" in rendered.lower()

    # Three partner logos present
    assert "london-affiliate-partner-strip" in rendered
    assert "Coupang Partners company logo" in rendered or "Coupang" in rendered
    assert "OLIVE YOUNG company logo" in rendered
    assert "Trip.com company logo" in rendered


def test_internal_stock_fallback_for_previously_empty_sites():
    # jobglobal, kikorea, kinvest365 must always receive a valid representative image
    for site_key, dest_id, theme in [
        ("jobglobal", "5264943720375052759", "Recruitment"),
        ("kikorea", "2490110552890683078", "Korea Investment"),
        ("kinvest365", "4890361213499831195", "Investment"),
    ]:
        img = pick_internal_stock_image(theme, site_key=site_key, destination_id=dest_id)
        assert img is not None, f"Failed to pick internal stock for {site_key}"
        assert img["url"].startswith("https://raw.githubusercontent.com/")
        assert img["provider"] == "internal_stock"

        # Image insertion test
        article_html = "<p>Opening paragraph.</p><p>Second paragraph.</p>"
        with_img = insert_image(article_html, img, f"Headline for {site_key}")
        assert f'alt="Headline for {site_key}"' in with_img
        assert img["url"] in with_img
        assert with_img.index("<img") > with_img.index("Opening paragraph.")


def test_empty_title_blocked_across_validators_and_generate(monkeypatch):
    for bad in ("", "   ", "\n\t ", "<span>   </span>"):
        with pytest.raises(RuntimeError, match="empty title"):
            validate_non_empty_title(bad)

    site = {"key": "kinvest365", "url": "https://kinvest365.blogspot.com", "theme": "Investment in Korea", "language": "en", "persona": "editor", "tone": "clear"}
    score, failures = blogger_seo_score(site, "   ", "<p>Body</p>", ["Investment"], "x" * 100)
    assert score == 0
    assert any("empty title" in f for f in failures)

    # English title consisting solely of Hangul parenthetical becomes empty after stripping and must be blocked
    monkeypatch.setattr(
        pub33,
        "blogger_generate_with_fallback",
        lambda *a, **k: json.dumps({
            "title": "(한국어 제목만)",
            "content_html": "<p>Valid body</p>",
            "labels": ["Investment"],
            "image_subject": "Seoul office",
        }),
    )
    with pytest.raises(RuntimeError, match="empty title"):
        pub33.generate(site)


def test_editorial_image_check_ignores_affiliate_footer_images():
    sample_html = "<p>First paragraph.</p><h2>Section</h2><p>Content without editorial image.</p>"
    with_affiliate_only = apply_footer(sample_html, "Korean Stock Investment Guide", "kinvest365", "en")
    assert "<img" in with_affiliate_only
    assert extract_editorial_images(with_affiliate_only) == []
    assert "missing_editorial_image" in validate_editorial_images(with_affiliate_only, require_image=True)

    with_editorial = insert_image(
        sample_html,
        {"url": "https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/assets/blogger_images/test.jpg"},
        "Korean Stock Investment Guide",
    )
    with_both = apply_footer(with_editorial, "Korean Stock Investment Guide", "kinvest365", "en")
    assert validate_editorial_images(with_both, require_image=True) == []

    missing_alt = '<p>Intro</p><img src="https://example.com/photo.jpg" alt="   "/>'
    assert "missing_image_alt" in validate_editorial_images(missing_alt, require_image=True)


def test_post_publish_verification_requires_url_id_live_status_image_and_alt(monkeypatch):
    img_url = "https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/assets/blogger_images/ok.jpg"
    title = "Seoul Semiconductor Export Rules for Foreign Investors"
    marker = "blogger33-public:run1:kinvest365"
    good_html = f'<!-- {marker} --><p>{title}</p><img src="{img_url}" alt="{title}"/>'

    class FakeResp:
        def __init__(self, status_code=200, text="", payload=None):
            self.status_code = status_code
            self.text = text
            self._payload = payload or {}
            self.ok = 200 <= status_code < 300

        def json(self):
            return self._payload

    monkeypatch.setattr(pub33.requests, "get", lambda url, **kw: FakeResp(200, text=good_html))
    ok, info = verify_blogger_publication(
        {"id": "999", "url": "https://kinvest365.blogspot.com/2026/12/test.html", "status": "LIVE", "title": title, "content": good_html},
        endpoint="https://www.googleapis.com/blogger/v3/blogs/1/posts",
        headers={"Authorization": "Bearer tok"},
        title=title,
        marker=marker,
        require_image=True,
        expected_image_url=img_url,
        sleep_fn=lambda _: None,
    )
    assert ok is True
    assert info["image_verified"] is True
    assert info["alt_verified"] is True
    assert info["issues"] == []

    # Missing ALT must fail verification
    no_alt_html = f'<!-- {marker} --><p>{title}</p><img src="{img_url}" alt=""/>'
    monkeypatch.setattr(pub33.requests, "get", lambda url, **kw: FakeResp(200, text=no_alt_html))
    ok_alt, info_alt = verify_blogger_publication(
        {"id": "999", "url": "https://kinvest365.blogspot.com/2026/12/test.html", "status": "LIVE", "title": title, "content": no_alt_html},
        endpoint="https://www.googleapis.com/blogger/v3/blogs/1/posts",
        headers={"Authorization": "Bearer tok"},
        title=title,
        marker=marker,
        require_image=True,
        expected_image_url=img_url,
        sleep_fn=lambda _: None,
    )
    assert ok_alt is False
    assert "missing_image_alt" in info_alt["issues"]

    # Non-LIVE status must fail verification
    ok_draft, info_draft = verify_blogger_publication(
        {"id": "999", "url": "https://kinvest365.blogspot.com/2026/12/test.html", "status": "DRAFT", "title": title, "content": good_html},
        endpoint="https://www.googleapis.com/blogger/v3/blogs/1/posts",
        headers={"Authorization": "Bearer tok"},
        title=title,
        marker=marker,
        require_image=True,
        expected_image_url=img_url,
        sleep_fn=lambda _: None,
    )
    assert ok_draft is False
    assert any("post_status_not_live" in i for i in info_draft["issues"])

    # Missing post_id and invalid URL must fail verification
    ok_missing, info_missing = verify_blogger_publication(
        {"id": "", "url": "", "status": "LIVE", "title": title, "content": good_html},
        endpoint="https://www.googleapis.com/blogger/v3/blogs/1/posts",
        headers={"Authorization": "Bearer tok"},
        title=title,
        marker=marker,
        require_image=True,
        expected_image_url=img_url,
        sleep_fn=lambda _: None,
    )
    assert ok_missing is False
    assert "missing_post_id" in info_missing["issues"]
    assert "missing_or_invalid_url" in info_missing["issues"]


def test_per_site_exception_isolation_continues_remaining_sites(monkeypatch, tmp_path):
    sites = [
        {"key": "site_broken_api", "id": "101", "url": "https://broken.blogspot.com", "language": "en", "theme": "Investment in Korea", "persona": "ed", "tone": "clear"},
        {"key": "site_empty_title", "id": "102", "url": "https://empty.blogspot.com", "language": "en", "theme": "Investment in Korea", "persona": "ed", "tone": "clear"},
        {"key": "site_healthy", "id": "103", "url": "https://healthy.blogspot.com", "language": "en", "theme": "Investment in Korea", "persona": "ed", "tone": "clear"},
    ]
    valid_body = (
        "<p>This guide explains foreign investment procedures in Korea clearly.</p>"
        "<h2>Key takeaways</h2><ul><li>Takeaway 1</li><li>Takeaway 2</li><li>Takeaway 3</li></ul>"
        + "".join(f"<h2>Section {i} Detailed Guide</h2><p>{'practical insight analysis market data ' * 30}</p>" for i in range(5))
        + "<h2>Frequently asked questions</h2><p><strong>Q1: What?</strong> A1.</p><p><strong>Q2: How?</strong> A2.</p><p><strong>Q3: Who?</strong> A3.</p>"
        "<h2>Before you decide</h2><ul><li><a href='https://www.gov.kr/'>Gov Korea</a></li><li><a href='https://www.fsc.go.kr/'>FSC</a></li></ul>"
        "<p><em>Informational only, not professional advice; consult a qualified professional.</em></p>"
    )
    img_url = "https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/assets/blogger_images/healthy.jpg"
    result_file = tmp_path / "blogger-results.json"

    monkeypatch.setenv("BLOGGER_REVIEW_DRAFT_MODE", "false")
    monkeypatch.setenv("BLOGGER_33_BACKUP_AND_TEST_VERIFIED", "true")
    monkeypatch.setenv("PUBLIC_RUN_KEY", "iso-test-20261201")
    monkeypatch.setenv("BLOGGER_SITE_KEY", "")
    monkeypatch.setenv("BLOGGER_SCHEDULE_AT", "")
    monkeypatch.setenv("BLOGGER_IMAGE_POLICY", "auto_free")
    monkeypatch.setattr(pub33, "RESULT", result_file)
    monkeypatch.setattr(pub33, "access_token", lambda: "fake-token")
    monkeypatch.setattr(pub33, "load_sites", lambda: sites)
    monkeypatch.setattr(pub33, "pick_image", lambda *a, **k: {"url": img_url, "provider": "internal_stock", "id": "h1", "desc": "office"})

    def fake_generate(site, hint="", recent_titles=None):
        if site["key"] == "site_empty_title":
            return "   ", valid_body, ["Investment"], "d" * 100, "office", 90, []
        return "Foreign Investment Filing Checklist in Seoul", valid_body, ["Investment"], "d" * 100, "office", 95, []

    monkeypatch.setattr(pub33, "generate", fake_generate)

    class FakeResp:
        def __init__(self, status_code=200, text="", payload=None):
            self.status_code = status_code
            self.text = text
            self._payload = payload or {}
            self.ok = 200 <= status_code < 300

        def raise_for_status(self):
            if not self.ok:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._payload

    posted_payloads = []

    def fake_get(url, **kw):
        if "/blogs/101/posts" in url:
            raise pub33.requests.ConnectionError("DNS resolution failed for site 1")
        if "/blogs/" in url:
            return FakeResp(200, payload={"items": []})
        return FakeResp(200, text=posted_payloads[-1]["content"])

    def fake_post(url, **kw):
        payload = kw["json"]
        posted_payloads.append(payload)
        return FakeResp(200, payload={
            "id": "post-103",
            "url": "https://healthy.blogspot.com/2026/12/investment.html",
            "status": "LIVE",
            "title": payload["title"],
            "content": payload["content"],
        })

    monkeypatch.setattr(pub33.requests, "get", fake_get)
    monkeypatch.setattr(pub33.requests, "post", fake_post)

    rc = pub33.main()
    assert rc == 1  # overall exit code reflects partial failures
    saved = json.loads(result_file.read_text(encoding="utf-8"))
    by_site = {r["site"]: r for r in saved["results"]}
    assert set(by_site.keys()) == {"site_broken_api", "site_empty_title", "site_healthy"}
    assert by_site["site_broken_api"]["status"] == "failed"
    assert by_site["site_empty_title"]["status"] == "failed"
    assert "empty title" in by_site["site_empty_title"]["error"]
    assert by_site["site_healthy"]["status"] == "published"
    assert by_site["site_healthy"]["post_id"] == "post-103"
    assert by_site["site_healthy"]["image_verified"] is True
    assert by_site["site_healthy"]["alt_verified"] is True
    assert len(posted_payloads) == 1  # empty-title site never called POST
