from automation_hub.adsense_preapproval import is_preapproval, strip_affiliate
from automation_hub.coupang_partners import apply_footer
from automation_hub.seoulmall_widget import append_card_safe

BOX = ('<!-- LONDON-COUPANG-PARTNERS-START --><section class="london-coupang-wrap">'
       '<a href="https://link.coupang.com/a/x">p</a></section><!-- LONDON-COUPANG-PARTNERS-END -->')
CARD = ('<!-- seoulmall-store-widget:v2 --><section class="seoulmall-card-container">'
        '<a href="https://influencers.coupang.com/s/seoulshop">s</a></section>')
RELATED = '<div class="kh-related"><a href="https://korea365.org/a/">a</a></div>'


def test_strip_removes_boxes_and_keeps_article_and_related_links():
    clean, removed = strip_affiliate("<h2>T</h2><p>Body</p>" + BOX + CARD + RELATED)
    assert clean == "<h2>T</h2><p>Body</p>" + RELATED
    assert len(removed) == 2


def test_untouched_content_is_returned_unchanged():
    assert strip_affiliate("<p>Body</p>\n") == ("<p>Body</p>\n", [])


def test_new_posts_on_preapproval_sites_get_no_product_box():
    assert is_preapproval("https://korea365.org") and not is_preapproval("https://k-health365.com")
    out = apply_footer("<p>Body</p>", "Title", "https://korea365.org", "en")
    # 2026-12-12 policy: no product boxes anywhere; one plain SeoulShop line only.
    assert "link.coupang.com" not in out and out.count("SEOULSHOP-LINE-START") == 1
    assert append_card_safe("<p>Body</p>", "k-visa365.com", force=True) == "<p>Body</p>"


def test_older_card_formats_are_removed_too():
    v1 = ('<p><!-- seoulmall-store-widget:v1 --></p>\n<section class="seoulmall-widget">'
          '<a href="https://influencers.coupang.com/s/seoulshop">s</a></section>')
    fleet = ('<!-- LONDON_COUPANG_PARTNERS_FLEET_START --><section class="lp-coupang-wrap">'
             '<a href="https://link.coupang.com/a/y">p</a></section><!-- LONDON_COUPANG_PARTNERS_FLEET_END -->')
    clean, _ = strip_affiliate("<p>Body</p>" + v1 + fleet + "<p>End</p>")
    assert clean == "<p>Body</p><p>End</p>"
