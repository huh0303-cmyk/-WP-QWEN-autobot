import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import blogger_free_image as b


def test_relevance_requires_shared_word():
    assert b._relevant("Seoul palace autumn", "Gyeongbokgung palace in autumn")
    assert not b._relevant("Seoul palace autumn", "a bowl of soup")


def test_insert_after_first_paragraph_with_alt():
    out = b.insert_image("<p>one</p><p>two</p>", {"url": "https://images.pexels.com/x.jpg"}, 'Title "q"')
    assert out.index("<img") > out.index("one") and out.index("<img") < out.index("two")
    assert 'alt="Title &quot;q&quot;"' in out


def test_fallback_order_and_none(monkeypatch):
    monkeypatch.setattr(b, "pick_internal_stock_image", lambda *a, **k: None)
    import replicate_image_provider as rip
    monkeypatch.setattr(rip, "generate_image_url", lambda *a, **k: None)
    assert b.pick_image("Seoul palace autumn") is None


def test_exception_falls_through(monkeypatch):
    import replicate_image_provider as rip
    def boom(*a, **k): raise RuntimeError("network error")
    monkeypatch.setattr(rip, "generate_image_url", boom)
    monkeypatch.setattr(b, "pick_internal_stock_image", lambda *a, **k: {"url": "https://raw.githubusercontent.com/test.jpg", "provider": "internal_stock", "id": "1", "desc": "d"})
    res = b.pick_image("Seoul palace autumn")
    assert res is not None
    assert res["provider"] == "internal_stock"


def test_internal_stock_fallback():
    # Dedicated site folder should provide an image even with generic query
    res = b.pick_internal_stock_image("Recruitment", site_key="jobglobal", destination_id="5264943720375052759")
    assert res is not None
    assert res["provider"] == "internal_stock"
    assert "assets/blogger_images" in res["url"]


def test_empty_query_none():
    assert b.pick_image("") is None
