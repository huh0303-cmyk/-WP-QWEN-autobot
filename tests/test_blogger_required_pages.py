import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pages", ROOT / "scripts" / "blogger_required_pages.py")
pages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pages)


def test_missing_roles_matches_korean_and_english_titles():
    assert pages.missing_roles([]) == ["about", "contact", "privacy", "disclaimer"]
    lab = ["문의(contact)", "소개(about)", "면책조항(Disclaimer)", "개인정보처리방침(Privacy Policy)"]
    assert pages.missing_roles(lab) == []
    assert pages.missing_roles(["About us", "Privacy Policy"]) == ["contact", "disclaimer"]


def test_page_content_language_and_required_adsense_disclosures():
    en = {"title": "K-Visa365", "language": "en", "topic": "Korean visas", "description": "Visa guides"}
    ko = {"title": "한국생활지원정보", "language": "ko", "topic": "정부지원금", "description": "지원금 안내"}
    title, body = pages.page_content("privacy", en, "")
    assert title == "Privacy Policy" and "adssettings.google.com" in body and "{{CONTACT_EMAIL}}" in body
    title, body = pages.page_content("disclaimer", en, "a@b.c")
    assert "official authority" in body  # visa is YMYL
    title, body = pages.page_content("privacy", ko, "a@b.c")
    assert title == "개인정보처리방침" and "Google 애드센스" in body and "a@b.c" in body
    title, body = pages.page_content("about", ko, "a@b.c")
    assert "사칭" in body
