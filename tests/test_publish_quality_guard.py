from datetime import datetime, timedelta, timezone

from automation_hub.publish_quality_guard import body_issues, keyword_issues, recent_duplicate, title_issues

KST = timezone(timedelta(hours=9))
NOW = datetime(2026, 12, 20, 10, 0, tzinfo=KST)


def test_found_bad_keywords():
    assert keyword_issues("jobs Mounting evidence")
    assert keyword_issues("K-Pop Group")
    assert not keyword_issues("E-9 visa quota changes")
    assert not keyword_issues("Seoul palace hopping")
    assert keyword_issues("Korean chip export records August 2026", NOW)
    assert keyword_issues("visa rules 2025", NOW)
    assert not keyword_issues("K-Pass tourist benefits", NOW)


def test_found_bad_titles():
    assert title_issues("What jobs Mounting evidence reveals about securing employment in Korea", "en", NOW)
    assert title_issues("Accredited international schools in Korea curriculum standards 분석과 대학 유치 연계 전략", "ko", NOW)
    assert title_issues("Seoul Autumn Foliage Guide for September 2026", "en", NOW)
    assert title_issues("AI Chips Outlook August 2026", "en", NOW)
    assert not title_issues("Targeting Technical and Corporate Roles in Korea's Diversifying Labor Market", "en", NOW)
    assert not title_issues("Seoul Winter Festivals to Plan for December", "en", NOW)
    assert not title_issues("비오틴과 맥주효모, 탈모 영양제 고르는 기준", "ko", NOW)
    assert not title_issues("Dermatologist picks Korean skincare for barrier repair", "en", NOW)
    assert title_issues("Student stress management programs Korea ease academic pressure", "en", NOW)


def test_placeholders_and_empty_tables():
    assert body_issues("<table><tr><td>Major Label A</td><td></td></tr><tr><td></td><td>-</td></tr></table>")
    assert not body_issues("<table><tr><td>HYBE</td><td>Jan 5</td></tr></table>")
    assert not body_issues("<p>Ask the store a question before you buy.</p>")
    checklist = "<table><tr><th>항목</th><th>여부</th><th>메모</th></tr>" + "<tr><td>걷기</td><td><input type=\"checkbox\"></td><td></td></tr>" * 5 + "</table>"
    assert not body_issues(checklist)
    schedule = "<table><tr><td>오전</td><td></td><td>휴식</td></tr><tr><td>오후</td><td>걷기</td><td></td></tr></table>"
    assert not body_issues(schedule)
    assert body_issues("<table><tr><td>A</td><td>B</td></tr><tr><td></td><td></td></tr></table>")
    assert body_issues("<p>Group B and Label C announced dates.</p>")


def test_recent_duplicate():
    recent = [{"title": "Labels Outline New Studio Album Timelines for K-Pop Group", "date_gmt": "2026-12-20T00:59:55"}]
    assert recent_duplicate("Anything", recent, NOW)  # 5 seconds ago
    old = [{"title": "Labels Outline New Studio Album Timelines for K-Pop Group", "date_gmt": "2026-12-18T00:00:00"}]
    assert recent_duplicate("Labels Outline New Studio Album Timelines for K-Pop Groups", old, NOW)
    assert not recent_duplicate("Seoul Winter Festivals to Plan", old, NOW)


def test_blogger_reworded_twins_are_same_topic():
    from automation_hub.blogspot_quality_rules import same_topic
    assert same_topic("Domestic Job Boards Versus Multinational Networks: Selecting Hiring Channels for Professional Roles",
                      "Domestic Job Portals Versus Global Networks: Comparing Channels for Professional Roles")
    assert not same_topic("Seven-Day Independent Seoul and Sokcho Coastal Route With Express Buses and Seafood Stops",
                          "Ten-Day Independent Seoul, Jeonju, and Busan Route With Rail Passes")
