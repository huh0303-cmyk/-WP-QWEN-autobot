import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from blogger_adsense_structure import verification_date_issues, rules_for, structure_issues

@pytest.mark.parametrize('claim', ['As of: February 2025', 'as of March 2026', 'Last checked: December 2026', 'Last verified: 2026-12-05', '기준일: 2024년 5월', '최종 확인일: 2026년 12월'])
def test_generated_verification_claim_requires_real_receipt(claim):
    assert verification_date_issues('<p>'+claim+'</p>')

@pytest.mark.parametrize('text', ['The event took place in 2025.', 'Published: December 5, 2026', '2024년에 제도가 변경되었습니다.'])
def test_ordinary_historical_and_publication_dates_remain_valid(text):
    assert not verification_date_issues('<p>'+text+'</p>')

def test_rules_do_not_solicit_a_fabricated_review_date():
    for language in ['en', 'ko']:
        rules=rules_for(language, 'Korea travel')
        assert '<verified month and year>' not in rules
        assert 'No verified review date has been supplied' in rules
        assert "Do not replace an invented date with today's date" in rules

def test_gate_rejects_invented_current_date_too():
    assert any('verification date' in issue for issue in structure_issues('<p>As of: December 2026</p>', 'Korea travel', 'en'))
