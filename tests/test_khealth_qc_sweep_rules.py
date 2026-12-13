import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from khealth_qc_sweep_rules import sweep_html  # noqa: E402


def test_persona_intro_removed_and_clause_stripped():
    html = ('<p>안녕하세요, 20년 임상 경력의 내과 전문의 오승현입니다. 혹시 요즘 가슴이 쓰리나요?</p>'
            '<p>30년 임상 경험을 가진 의사로서, 건강기능식품은 보조적인 수단이며 생활 습관이 가장 중요합니다.</p>')
    out, changes = sweep_html(html, {})
    assert "전문의" not in out and "의사로서" not in out
    assert "혹시 요즘 가슴이 쓰리나요?" in out
    assert "건강기능식품은 보조적인 수단이며" in out
    assert changes


def test_seo_advice_paragraph_removed_health_kept():
    html = ('<h3>6. 본론 2: 전문적인 심층 분석 및 C-Rank 회복을 위한 혈당 관리 전략</h3>'
            '<p>운영자님께서는 알고리즘의 신뢰를 다시 얻어야 합니다.</p>'
            '<p>제2형 당뇨병은 생활 습관 교정이 핵심입니다.</p>')
    out, _ = sweep_html(html, {})
    assert "운영자님" not in out and "C-Rank" not in out
    assert "인슐린 저항성 이해와 혈당 관리 전략" in out
    assert "제2형 당뇨병은 생활 습관 교정이 핵심입니다." in out


def test_related_link_titles_rewritten_not_removed():
    html = '<li><a href="/x">당신의 발걸음, 왜 아플까? 족저근막염 원인, 20년 임상 의사가 밝힙니다</a></li>'
    out, _ = sweep_html(html, {"당신의 발걸음, 왜 아플까? 족저근막염 원인, 20년 임상 의사가 밝힙니다": "족저근막염 원인과 발뒤꿈치 통증 관리법"})
    assert out == '<li><a href="/x">족저근막염 원인과 발뒤꿈치 통증 관리법</a></li>'


def test_clean_post_unchanged():
    html = "<p>혈압은 정기적으로 측정하세요. 이상하면 진료를 받으세요.</p>"
    out, changes = sweep_html(html, {})
    assert out == html and not changes


def test_internal_link_placeholder_removed_paragraph_kept():
    html = "<p>야간뇨는 숙면을 방해합니다. (내부 링크: 야간뇨의 원인과 치료법)</p><p>위 체류 시간을 늘리는 고지방 음식</p>"
    out, _ = sweep_html(html, {})
    assert out == "<p>야간뇨는 숙면을 방해합니다.</p><p>위 체류 시간을 늘리는 고지방 음식</p>"


def test_json_ld_left_alone():
    html = '<p><script type="application/ld+json">{"text":"20년 경력의 내과 전문의입니다."}</script></p>'
    out, _ = sweep_html(html, {})
    assert out == html
