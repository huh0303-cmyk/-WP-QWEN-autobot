from io import BytesIO
from PIL import Image
import pytest
from scripts.editorial_image_guard import fingerprint, same_photo, filter_wp_images, guard_media_upload

def data(kind, fmt):
    im = Image.new('RGB', (120, 80)); p = im.load()
    for y in range(80):
        for x in range(120): p[x, y] = ((x * 2, y * 3, (x + y) % 255) if kind == 1 else (y * 3, 255 - x * 2, (x * y) % 255))
    out = BytesIO(); im.save(out, format=fmt); return out.getvalue()

def test_reencoded_same_photo_blocked():
    assert same_photo(fingerprint(data(1, 'PNG')), fingerprint(data(1, 'JPEG')))

def test_different_image_allowed():
    assert not same_photo(fingerprint(data(1, 'PNG')), fingerprint(data(2, 'PNG')))

def test_image_guard_integrity_assertion_when_known_empty(monkeypatch):
    # Simulate site having recent posts but failing to extract featured media URLs (known == 0)
    monkeypatch.setattr('scripts.editorial_image_guard.recent_posts', lambda site, auth: [{'id': 101, 'content': {'rendered': 'test'}}])
    monkeypatch.setattr('scripts.editorial_image_guard.historical_photo_urls', lambda posts: [])
    
    with pytest.raises(AssertionError, match="IMAGE_GUARD_DIAGNOSTIC_FAILURE"):
        filter_wp_images("https://test.site", ["https://example.com/img1.jpg"])

    with pytest.raises(AssertionError, match="IMAGE_GUARD_DIAGNOSTIC_FAILURE"):
        guard_media_upload("https://test.site", data(1, 'PNG'))

def test_guard_media_upload_duplicate_blocked(monkeypatch):
    img_bytes = data(1, 'PNG')
    # Mock recent posts yielding a photo with the same fingerprint
    monkeypatch.setattr('scripts.editorial_image_guard.recent_posts', lambda site, auth: [{'id': 102}])
    monkeypatch.setattr('scripts.editorial_image_guard.historical_photo_urls', lambda posts: ['https://test.site/img.jpg'])
    monkeypatch.setattr('scripts.editorial_image_guard.image_fingerprint', lambda url: fingerprint(img_bytes))

    with pytest.raises(ValueError, match="IMAGE_DUPLICATE_VIOLATION"):
        guard_media_upload("https://test.site", img_bytes)

def test_guard_media_upload_unique_allowed(monkeypatch):
    img1 = data(1, 'PNG')
    img2 = data(2, 'PNG')
    monkeypatch.setattr('scripts.editorial_image_guard.recent_posts', lambda site, auth: [{'id': 103}])
    monkeypatch.setattr('scripts.editorial_image_guard.historical_photo_urls', lambda posts: ['https://test.site/img1.jpg'])
    monkeypatch.setattr('scripts.editorial_image_guard.image_fingerprint', lambda url: fingerprint(img1))

    # Candidate img2 is different from img1
    assert guard_media_upload("https://test.site", img2) is True
