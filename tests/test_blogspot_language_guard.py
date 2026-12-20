import json
from pathlib import Path

from automation_hub.blogspot_quality_rules import language_guard_issues

PROFILES = json.loads((Path(__file__).resolve().parents[1] / "config/content_engine_profiles.json").read_text(encoding="utf-8"))["profiles"]


def _bid(key):
    return next(p["blogspot"]["destination_id"] for p in PROFILES if p["site_key"] == key)


def test_english_article_is_blocked_on_a_korean_blog():
    issues = language_guard_issues(_bid("kieca"), "Core Principles of International Academic Exchanges",
                                   "<p>This article is written entirely in English.</p>")
    assert issues and any("Korean blog" in i for i in issues)


def test_korean_article_with_terms_passes_on_a_korean_blog():
    assert language_guard_issues(_bid("ksa"), "TOPIK 준비부터 D-2 비자까지 유학 절차",
                                 "<p>TOPIK 점수와 D-2 비자 서류를 차례로 정리했습니다. 대학별 마감일도 확인하세요.</p>") == []


def test_korean_title_is_blocked_on_an_english_blog():
    assert language_guard_issues(_bid("ktrip365"), "서울 여행 코스", "<p>A rail trip from Seoul.</p>")


def test_unknown_blog_is_not_blocked():
    assert language_guard_issues("0", "anything", "<p>anything</p>") == []
