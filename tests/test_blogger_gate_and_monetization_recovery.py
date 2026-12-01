import sys
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.blogger_adsense_structure import structure_issues
from scripts.publish_blogger_33_now import auto_trim_body, blogger_seo_score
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
