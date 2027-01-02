from __future__ import annotations

import re
from html.parser import HTMLParser

MIN_CHARS = 100
MAX_CHARS = 119


def validate_search_description(value: str) -> str:
    normalized = " ".join(str(value or "").split())
    if not MIN_CHARS <= len(normalized) <= MAX_CHARS:
        raise ValueError(f"Blogger search description must be {MIN_CHARS}-{MAX_CHARS} characters")
    return normalized


def build_search_description(*, title: str, topic: str, language: str) -> str:
    title = " ".join(str(title).split())
    topic = " ".join(str(topic).split())
    if language.lower().startswith("ko"):
        text = f"{title}: {topic}의 핵심 기준과 확인 순서, 실용적인 체크리스트를 신뢰할 수 있는 출처 중심으로 알기 쉽게 정리합니다."
        filler = " 최신 기준과 주의사항도 함께 확인하세요."
    else:
        text = f"{title}: practical, source-aware guidance on {topic}, with clear steps, useful checks, and cautions for informed decisions."
        filler = " Review the latest official guidance before acting."
    while len(text) < MIN_CHARS:
        text = text.rstrip(".") + filler
    if len(text) > MAX_CHARS:
        clipped = text[: MAX_CHARS - 1].rstrip(" ,;:-")
        clipped = re.sub(r"\s+\S*$", "", clipped) if language.lower().startswith("en") else clipped
        text = clipped.rstrip(".") + "."
    return validate_search_description(text)


class _HeadDescriptionParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.saw_head = False
        self.values = []

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = self.saw_head = True
        elif tag == "body":
            self.in_head = False
        elif self.in_head and tag == "meta":
            fields = dict(attrs)
            if str(fields.get("name") or "").casefold() == "description":
                self.values.append(" ".join(str(fields.get("content") or "").split()))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def public_search_description_receipt(*, html_source="", http_status=None, page_identity_verified=False,
                                      expected="", editor_url=""):
    """Read post HEAD only; never claim that API insert saved the editor field.

    An SEO defect is not a publication failure. Retain the exact existing post
    and hand the editor URL to the repair reviewer rather than creating another.
    """
    expected = " ".join(str(expected or "").split())
    result = {
        "search_description": expected,
        "search_description_length": len(expected),
        "search_description_editor_url": editor_url,
        "search_description_api_support": "editor_field_not_exposed_by_v3",
        "search_description_public_verified": False,
        "search_description_ui_required": True,
        "search_description_status": "public_head_unverified",
    }
    if http_status != 200 or not page_identity_verified:
        return result
    parser = _HeadDescriptionParser()
    try:
        parser.feed(html_source or "")
    except (ValueError, AssertionError):
        return result
    if not parser.saw_head:
        return result
    values = parser.values
    result["public_description_tag_count"] = len(values)
    result["public_description"] = values[0] if len(values) == 1 else ""
    if not values:
        result["search_description_status"] = "missing_public_description"
    elif len(values) != 1:
        result["search_description_status"] = "duplicate_public_description"
    elif not values[0]:
        result["search_description_status"] = "empty_public_description"
    elif not expected:
        result["search_description_status"] = "present_expected_unavailable"
    elif values[0] != expected:
        result["search_description_status"] = "public_description_mismatch"
    else:
        result.update(search_description_status="verified_public_head",
                      search_description_public_verified=True,
                      search_description_ui_required=False)
    return result
