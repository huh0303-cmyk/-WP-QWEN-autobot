import importlib
import json
import sys
from pathlib import Path
from unittest.mock import patch
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import meta_language_course as c
from meta_12_daily_schedule import plan


def test_language_one_daily_shopping_politics_two():
    slots = plan('2026-12-03')
    for platform in ('threads', 'instagram'):
        for key in c.LANGUAGES:
            assert len([s for s in slots if s['platform'] == platform and s['account_key'] == key]) == 1
        for key in ('seoul_jisoo1', 'seoul_journal1'):
            assert len([s for s in slots if s['platform'] == platform and s['account_key'] == key]) == 2
    assert slots == plan('2026-12-03')
    assert slots != plan('2026-12-04')


def test_cross_platform_shared_lesson_and_verified_progress(tmp_path):
    config = tmp_path/'config.json'
    cache = tmp_path/'lessons.json'
    config.write_text(json.dumps({'last_verified_lesson': {'english_sos1': 2}}))
    account = {'key':'english_sos1'}
    slot = {'date_kst':'2026-12-03'}
    calls = []
    def generate(*args):
        calls.append(args)
        return {'caption':'old', 'card_text':'Hello · hello\n헬로 | 안녕\nHello\n\nThanks · thanks\n땡스 | 고마워\nThanks\n\nPlease help · please help\n플리즈 헬프 | 도와주세요\nPlease help', 'model':'test'}
    with patch.object(c,'CONFIG',config), patch.object(c,'CACHE',cache), patch.object(c,'receipts',return_value=[]):
        a = c.lesson_post(account, 'instagram', slot, generate)
        b = c.lesson_post(account, 'threads', slot, generate)
        assert len(calls) == 1
        assert a == b and a['lesson_number'] == 3
        assert '3강/100강' in a['caption']
    with patch.object(c,'CONFIG',config), patch.object(c,'CACHE',cache), patch.object(c,'receipts',return_value=[{'account_key':'english_sos1','status':'PUBLISHED','lesson_number':3}]):
        assert c.lesson_post(account,'threads',{'date_kst':'2026-12-04'},generate)['lesson_number'] == 4


def test_unknown_baseline_blocks_without_reset(tmp_path):
    config = tmp_path/'config.json'
    config.write_text(json.dumps({'last_verified_lesson':{'english_sos1':None}}))
    with patch.object(c,'CONFIG',config), pytest.raises(RuntimeError, match='refusing to reset'):
        c.lesson_post({'key':'english_sos1'},'threads',{'date_kst':'2026-12-03'},None)


def test_uncertain_and_manual_attempts_count_toward_daily_cap():
    slot={'account_key':'english_sos1','platform':'threads','date_kst':'2026-12-03'}
    row=dict(slot, at_kst='2026-12-03T09:10:00+09:00',status='NEEDS_RECONCILIATION')
    assert c.daily_already_attempted(slot,[row])
    assert not c.daily_already_attempted(dict(slot,platform='instagram'),[row])
    assert not c.daily_already_attempted(slot,[dict(row,status='PREVIEW')])
