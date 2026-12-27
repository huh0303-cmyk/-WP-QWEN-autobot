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


def test_foreigner_initial_registration_guard():
    bad = """<p>Newly arrived foreign nationals who plan to stay long-term must visit
    their local community service center to complete resident registration and receive
    an official identification number.</p><p>Submit your application at the district office.</p>"""
    assert any("jurisdictional immigration office" in issue for issue in body_issues(bad))
    assert any("guide must state" in issue for issue in body_issues(bad))
    source = '<a href="https://www.immigration.go.kr/bbs/moj/189/559234/artclView.do">Official source</a>'
    correct = """<h2>Initial foreigner registration for new arrivals</h2>
    <p>Foreign nationals intending to stay more than 90 days must register within 90 days of entry, unless exempt.
    Book an appointment via HiKorea and apply at the jurisdictional immigration office.</p>
    <p>Do not apply at a community service center for initial foreigner registration.
    Do not apply for a Korean resident registration number.</p>
    <p>Report a change of address at a community service center if eligible.</p>""" + source
    assert not body_issues(correct)
    assert any("not a Korean resident registration number" in issue for issue in
               body_issues(correct + "<p>Apply for a Korean resident registration number.</p>"))
    assert any("not a community/district office" in issue for issue in
               body_issues(correct + "<p>Visit the neighborhood administrative center to submit registration.</p>"))
    korean = """<h2>입국 후 최초 외국인등록</h2>
    <p>90일을 초과하여 체류하려는 외국인은 예외가 없다면 입국한 날부터 90일 이내에
    하이코리아에서 방문예약 후 체류지 관할 출입국·외국인관서에 신청합니다.</p>
    <p>최초 외국인등록은 주민센터에서 신청할 수 없습니다.</p>
    <p>체류지 변경 신고는 주민센터에서도 가능합니다.</p>""" + source
    assert not body_issues(korean)
    assert any("not a community/district office" in issue for issue in
               body_issues(korean + "<p>신규 외국인 등록은 주민센터에 방문해 신청합니다.</p>"))
    assert not body_issues("<h2>Foreign resident address change</h2><p>Newly arrived foreign nationals with a foreigner registration card can report a change of address at their community service center.</p>")
    assert not body_issues("<p>Apply for a resident registration certificate at the community center if you are a Korean citizen.</p>")
    assert not body_issues("<h2>Housing and leases</h2><p>Foreign students should choose campus accommodation and budget for rent.</p><p>After arrival, students should obtain a residence card within 90 days of entry.</p>")
