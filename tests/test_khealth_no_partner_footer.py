from automation_hub.coupang_partners import apply_footer


def test_disease_article_gets_no_commerce_links():
    for site in ("khealth365", "wp_khealth365"):
        out = apply_footer("<p>본문</p>", "당뇨 초기증상 확인", site, "ko")
        assert "coupang.com" not in out, site


def test_supplement_article_gets_only_store_card():
    out = apply_footer("<p>본문</p>", "비타민 선택 기준", "wp_khealth365", "ko")
    assert "influencers.coupang.com/s/seoulshop" in out
    assert "link.coupang.com" not in out
