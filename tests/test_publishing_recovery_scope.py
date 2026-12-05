from scripts.editorial_topic_scope import choose_scoped_keyword, topic_fits


def test_foreign_worker_keywords_do_not_pass_korean_jobs_scope():
    for domain in ('jobinkorea365.com', 'jobkorea365.com'):
        assert not topic_fits('https://'+domain, 'UK Skilled Worker minimum pay periods')
        assert not topic_fits('https://'+domain, 'US work visa extension fees')
        assert topic_fits('https://'+domain, 'Korea foreign worker employment contracts')


def test_scoped_fallback_skips_another_wrong_jurisdiction():
    result = choose_scoped_keyword('https://jobinkorea365.com', 'US work visa fees',
                                  ['UK Skilled Worker minimum pay periods', 'Korea hiring interviews'])
    assert result == 'Korea hiring interviews'


def test_in_scope_visa_comparison_remains_eligible():
    assert topic_fits('https://k-visa365.com', 'Korean work visa documents for UK citizens')
    assert not topic_fits('https://k-visa365.com', 'UK Skilled Worker visa fees')
