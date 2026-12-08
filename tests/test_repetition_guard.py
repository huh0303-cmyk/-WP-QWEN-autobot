import pytest
from automation_hub.repetition_guard import title_repeats, repetition_issues, clean_opening, opening, fetch_wp_history
from automation_hub.content_identity import is_similar_content

def test_reported_investment_template():
    assert title_repeats("How to evaluate Korean AI Digital Finance exposure in listed stocks and ETFs: data, drivers and investor access", "How to evaluate South Korea ESG ETF investment: market snapshot, drivers, risks and access for foreign investors")

def test_distinct_factual_headlines_are_allowed():
    assert not title_repeats("Foreign investors face new ETF disclosure requirements", "Bank earnings rise as credit losses decline")

def test_html_entities_and_case():
    assert title_repeats("Costs &amp; risks of foreign ETF investing", "Costs & risks of foreign ETF investing")

def test_remove_only_exact_leading_title():
    body = clean_opening("ETF disclosure changes", "<h1>ETF disclosure changes</h1><p>Investors must check the revised documents before placing their order.</p><h2>Fees</h2>")
    assert '<h1>' not in body
    assert '<h2>Fees</h2>' in body
    assert opening(body).startswith('Investors')

def test_different_title_cannot_hide_copied_opening():
    lead = '<p>Investors must check the revised documents before placing an order because the disclosure rules have changed.</p>'
    assert repetition_issues('Bank costs explained', lead, [{'title': 'ETF disclosure changes', 'content_html': lead}])

def test_cross_site_history_does_not_block():
    assert not is_similar_content({'site_id':'other', 'title':'How to evaluate Korean stocks'}, site_id='target', title='How to evaluate Korean ETFs', content_html='')

def test_same_site_template_is_blocked():
    assert is_similar_content({'site_id':'target', 'title':'How to evaluate Korean stocks'}, site_id='target', title='How to evaluate Korean ETFs', content_html='')

def test_history_errors_fail_closed():
    class Response:
        status_code = 503
        def raise_for_status(self): raise RuntimeError('unavailable')
    class Session:
        def get(self, *a, **k): return Response()
    with pytest.raises(RuntimeError): fetch_wp_history(Session(), 'https://example.com', None)


def test_different_how_words_still_rejected():
    assert repetition_issues("How Goldman Sachs affects Korea", "<p>Specific body.</p>", [])
    assert repetition_issues("How Korean regulators treat gifts", "<p>Specific body.</p>", [])
    assert not repetition_issues("Crypto gifts: transfer records and recipient checks", "<p>Specific body.</p>", [])


def test_wordpress_health_regex_regressions(monkeypatch):
    from scripts import wp_health_audit as audit
    assert audit.plain("<p>One\n   two &amp; three</p>") == "One two & three"
    posts = [
        {"title": {"rendered": "New workforce rules"}, "content": {"rendered": "Detailed reporting. " * 40}, "featured_media": 1, "date": "2026-12-01"},
        {"title": {"rendered": "Lower wage costs"}, "content": {"rendered": "Detailed reporting. " * 40 + " [Image Prompt: draft]"}, "featured_media": 2, "date": "2026-12-01"},
    ]
    class Response:
        status_code = 200
        def json(self): return posts
    monkeypatch.setattr(audit, "fetch", lambda *args, **kwargs: Response())
    result = audit.inspect({"site": "example.test", "url": "https://example.test"})
    assert "error" not in result
    assert result["posts_checked"] == 2
    assert result["exact_duplicate_titles"] == 0
    assert result["content_flags"] == 1
    assert result["status"] == "red"

@pytest.fixture
def blogger_content_patch():
    # Load only helpers, without registry/OAuth side effects.
    import ast
    import html
    import re
    from pathlib import Path
    source_path = Path(__file__).resolve().parents[1] / "scripts/backfill_coupang_all_existing_posts.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    names = {"clean_title", "patch_blogger_content"}
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert len(nodes) == 2
    namespace = {"html": html, "re": re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source_path), "exec"), namespace)
    return namespace["patch_blogger_content"]


def blogger_patch_session(before, after):
    class Response:
        def __init__(self, data): self.data = data
        def raise_for_status(self): pass
        def json(self): return self.data
    class Session:
        def __init__(self): self.reads = 0; self.writes = []
        def get(self, *args, **kwargs):
            self.reads += 1
            assert kwargs["params"] == {"view": "ADMIN"}
            return Response(before if self.reads == 1 else after)
        def patch(self, url, **kwargs):
            self.writes.append((url, kwargs))
            return Response({})
    return Session()


def test_blogger_patch_changes_only_content(blogger_content_patch):
    original = {"title": "Original &amp; exact title", "etag": '"revision-1"', "status": "LIVE", "published": "2026-11-14T01:00:00Z"}
    updated = dict(original, content="new body")
    session = blogger_patch_session(original, updated)
    assert blogger_content_patch(session, "https://example.test/posts", "test-placeholder", "42", "new body") == updated
    assert len(session.writes) == 1
    url, request = session.writes[0]
    assert url == "https://example.test/posts/42"
    assert request["json"] == {"content": "new body"}
    assert request["headers"]["If-Match"] == '"revision-1"'


@pytest.mark.parametrize("title", [None, "", "   ", "<b></b>"])
def test_blogger_patch_holds_missing_title_without_write(blogger_content_patch, title):
    session = blogger_patch_session({"title": title}, {})
    with pytest.raises(ValueError, match="title missing"):
        blogger_content_patch(session, "https://example.test/posts", "test-placeholder", "42", "new body")
    assert session.writes == []


@pytest.mark.parametrize("field,value", [("title", ""), ("status", "DRAFT"), ("published", "2026-12-03T01:00:00Z")])
def test_blogger_patch_rejects_metadata_drift(blogger_content_patch, field, value):
    original = {"title": "Original title", "status": "LIVE", "published": "2026-11-14T01:00:00Z"}
    updated = dict(original)
    updated[field] = value
    session = blogger_patch_session(original, updated)
    with pytest.raises(ValueError, match="changed during content-only update"):
        blogger_content_patch(session, "https://example.test/posts", "test-placeholder", "42", "new body")

@pytest.mark.parametrize("language", ["en", "en-US"])
@pytest.mark.parametrize("theme", ["general", "finance", "crypto", "visa", "health", "jobs", "education", "금융"])
def test_blogger_english_structure_prompt_has_no_hangul(language, theme):
    import re
    from scripts.blogger_adsense_structure import rules_for
    prompt = rules_for(language, theme)
    assert not re.search(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]", prompt)
    assert "As of: <verified month and year>" not in prompt
    assert "never invent an \"As of\"" in prompt
    assert "기준일" not in prompt
    assert "<h2>Key takeaways</h2>" in prompt
    assert "<h2>Frequently asked questions</h2>" in prompt
    assert "<h2>Before you decide</h2>" in prompt
    assert "{AS_OF}" not in prompt and "{BAD_TITLE_EXAMPLES}" not in prompt


def test_blogger_korean_structure_prompt_preserves_localized_examples():
    from scripts.blogger_adsense_structure import rules_for
    prompt = rules_for("ko-KR", "finance")
    assert "기준일: <확인한 월과 연도>" not in prompt
    assert "never invent an \"As of\"" in prompt
    assert "...: 7가지" in prompt
    assert "<h2>핵심 요약</h2>" in prompt
    assert "<h2>자주 묻는 질문</h2>" in prompt
    assert "<h2>확인할 사항</h2>" in prompt
    assert "{AS_OF}" not in prompt and "{BAD_TITLE_EXAMPLES}" not in prompt


def test_blogger_structure_language_fix_does_not_relax_gates():
    from scripts.blogger_adsense_structure import structure_issues
    issues = structure_issues("<p>Short copy.</p>", "finance", "en")
    assert "fewer than 6 <h2> sections" in issues
    assert any("minimum 2500" in issue for issue in issues)
    assert "YMYL topic missing disclaimer note" in issues

@pytest.fixture
def rejected_blogger_draft_class():
    import ast
    import json
    from pathlib import Path
    source = Path(__file__).resolve().parents[1] / "scripts" / "publish_blogger_33_now.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "RejectedBloggerDraft")
    namespace = {"json": json, "__name__": "draft_retry_test"}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), "exec"), namespace)
    return namespace["RejectedBloggerDraft"]


def test_blogger_retry_keeps_rejected_draft_and_original_error(rejected_blogger_draft_class):
    import json
    draft = {"title": "Foreign exchange bank designation", "content_html": "<h2>FAQ</h2><p>기준일: 2026</p>", "labels": ["investment"]}
    error = rejected_blogger_draft_class("body length quality gate: 5327 visible characters; required 2500-4500", draft)
    draft["title"] = "Unrelated replacement"
    assert isinstance(error, RuntimeError)
    assert str(error) == "body length quality gate: 5327 visible characters; required 2500-4500"
    context = error.repair_context()
    recovered = json.loads(context.split("Rejected draft JSON:\n", 1)[1])
    assert recovered["title"] == "Foreign exchange bank designation"
    assert recovered["content_html"] == draft["content_html"]
    assert "required headings, FAQ and official sources" in context
    assert "without dropping required sections or inventing facts" in context


def test_blogger_draft_retry_keeps_attempt_budget_and_quality_thresholds():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "scripts" / "publish_blogger_33_now.py").read_text(encoding="utf-8")
    assert "BLOGGER_SEO_MIN_SCORE = 70" in source
    assert "for attempt in range(4):" in source
    assert "if not (2500 <= visible_chars <= 4500):" in source
    assert "raise RejectedBloggerDraft(f\"body length quality gate:" in source
    assert "raise RejectedBloggerDraft(\"language mismatch:" in source
    assert "hint += gate_exc.repair_context()" in source

@pytest.fixture
def dashboard_public_metadata_functions():
    import ast
    import datetime as dt
    from pathlib import Path
    source = Path(__file__).resolve().parents[1] / "scripts" / "daily_dashboard.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {"kst_publish_date", "content_metadata"}]
    namespace = {"dt": dt, "KST": dt.timezone(dt.timedelta(hours=9))}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)
    return namespace


@pytest.mark.parametrize("value,expected", [
    ("2026-12-02T17:36:57.195-08:00", "2026-12-03"),
    ("2026-12-03T10:36:52.671+09:00", "2026-12-03"),
    ("2026-11-30T16:00:00Z", "2026-12-01"),
    ("2026-12-03T01:12:25+00:00", "2026-12-03"),
    ("2026-12-03", "2026-12-03"),
    ("", None), (None, None), ("not-a-date", None),
])
def test_public_publish_date_is_normalized_before_date_slice(dashboard_public_metadata_functions, value, expected):
    assert dashboard_public_metadata_functions["kst_publish_date"](value) == expected


def test_wordpress_naive_gmt_uses_utc(dashboard_public_metadata_functions):
    assert dashboard_public_metadata_functions["kst_publish_date"]("2026-11-30T16:00:00", assume_utc=True) == "2026-12-01"


@pytest.mark.parametrize("published", [
    {"$t": "2026-12-02T17:36:57.195-08:00"},
    [{"$t": "2026-12-02T17:36:57.195-08:00"}],
    [{"$t": "invalid"}, {"$t": "2026-12-02T17:36:57.195-08:00"}],
])
def test_blogger_metadata_keeps_count_and_kst_date(dashboard_public_metadata_functions, published):
    from types import SimpleNamespace
    namespace = dashboard_public_metadata_functions
    response = SimpleNamespace(ok=True, json=lambda: {"feed": {"openSearch$totalResults": {"$t": "66"}, "entry": [{"published": published}]}})
    namespace["requests"] = SimpleNamespace(get=lambda *args, **kwargs: response)
    assert namespace["content_metadata"]("https://example.blogspot.com", "blogspot") == {"content_count": 66, "latest_publish_date": "2026-12-03"}


def test_wordpress_metadata_prefers_explicit_gmt(dashboard_public_metadata_functions):
    from types import SimpleNamespace
    namespace = dashboard_public_metadata_functions
    calls = []
    response = SimpleNamespace(ok=True, headers={"X-WP-Total": "105"}, json=lambda: [{"date": "2026-11-30T16:00:00", "date_gmt": "2026-11-30T16:00:00"}])
    def get(url, **kwargs):
        calls.append(url)
        return response
    namespace["requests"] = SimpleNamespace(get=get)
    assert namespace["content_metadata"]("https://example.test", "wordpress") == {"content_count": 105, "latest_publish_date": "2026-12-01"}
    assert "_fields=id,date,date_gmt" in calls[0]

def test_control_elapsed_badge_uses_zero_based_kst_days():
    import json
    import re
    import subprocess
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "docs" / "index.html").read_text(encoding="utf-8")
    function = re.search(r"function publishElapsedFor\(r\)\{[\s\S]+?\n\}", source).group(0)
    script = "global.window={WP_VERIFIED_PUBLISH_DATES:{}};function esc(v){return String(v)};Date.now=()=>Date.parse('2026-12-03T01:45:00Z');\n" + function
    script += "\nconsole.log(JSON.stringify([null,'invalid','2026-12-03','2026-12-02','2026-12-01','2026-12-02T17:36:57.195-08:00'].map(v=>publishElapsedFor({site:'example.test',latest_publish_date:v}))));"
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    values = json.loads(result.stdout)
    assert all("미확인" in value for value in values[:2])
    assert 'class="good"' in values[2] and "오늘 발행" in values[2]
    assert 'class="warn"' in values[3] and "1일 경과" in values[3]
    assert 'class="danger"' in values[4] and "2일 경과" in values[4]
    assert 'class="good"' in values[5] and "24시간 이내" in values[5]
