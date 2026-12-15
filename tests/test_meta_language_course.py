import importlib
import json
import sys
from pathlib import Path
from unittest.mock import patch
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import meta_language_course as c
from meta_12_daily_schedule import plan


def test_rejected_public_topic_does_not_advance_and_cannot_be_reused(tmp_path):
    config=tmp_path/'config.json';cache=tmp_path/'lessons.json'
    config.write_text(json.dumps({'last_verified_lesson':{'english_sos1':4}}))
    bad={'account_key':'english_sos1','status':'PUBLISHED','lesson_number':5,'quality_status':'REJECTED_TOPIC_MISMATCH'}
    seen=[]
    def generate(account,*args):
        seen.append(account['topic'])
        return {'card_text':'Sorry · sorry\n쏘리 | 미안\nSorry\n\nExcuse me · excuse me\n익스큐즈 미 | 실례\nExcuse me\n\nI am late · ai am layt\n아이 앰 레이트 | 늦었어\nI am late','model':'test'}
    with patch.object(c,'CONFIG',config),patch.object(c,'CACHE',cache),patch.object(c,'receipts',return_value=[bad]):
        post=c.lesson_post({'key':'english_sos1'},'threads',{'date_kst':'2026-12-08'},generate)
        assert post['lesson_number']==5 and 'Apologizing' in seen[0]
        d=json.loads(cache.read_text(encoding='utf-8'));d['2026-12-08:english_sos1']['quality_status']='REJECTED_TOPIC_MISMATCH'
        cache.write_text(json.dumps(d),encoding='utf-8')
        with pytest.raises(RuntimeError,match='topic mismatch'):
            c.lesson_post({'key':'english_sos1'},'instagram',{'date_kst':'2026-12-08'},generate)


def test_actual_apple_generation_is_blocked_before_cache_or_publication(tmp_path):
    config=tmp_path/'config.json';cache=tmp_path/'lessons.json'
    config.write_text(json.dumps({'last_verified_lesson':{'chinese_sos1':4}}))
    apple={'card_text':'苹果 · pingguo\n핑궈 | 사과\nApple\n\n这个苹果 · zhege pingguo\n쩌거 핑궈 | 이 사과\nThis apple\n\n我想吃一个苹果 · wo xiang chi yige pingguo\n워 시앙 츠 이거 핑궈 | 먹고 싶다\nI want an apple','model':'test'}
    with patch.object(c,'CONFIG',config),patch.object(c,'CACHE',cache),patch.object(c,'receipts',return_value=[]):
        with pytest.raises(RuntimeError,match='fruit topic'):
            c.lesson_post({'key':'chinese_sos1'},'threads',{'date_kst':'2026-12-08'},lambda *args:apple)
    assert not cache.exists()


def test_only_verified_exact_native_topik_receipt_advances_course(tmp_path):
    folder = tmp_path/'data'; folder.mkdir()
    base = {'status':'PUBLISHED','platform':'tiktok','brand_id':7080348,
            'target_handle':'seoultopik','public_url':'https://www.tiktok.com/@seoultopik/video/123','lesson_number':4}
    (folder/'sns_native_publication_receipts.json').write_text(json.dumps({
        'good':base, 'pending':dict(base,status='SCHEDULED',lesson_number=5),
        'wrong':dict(base,target_handle='another'), 'foreign':dict(base,brand_id=1)}))
    with patch.object(c,'ROOT',tmp_path):
        rows = c.receipts()
    assert len(rows) == 1 and rows[0]['account_key'] == 'korean_sos1'
    assert rows[0]['lesson_number'] == 4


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



def test_legacy_null_counter_does_not_break_progression(tmp_path):
    config=tmp_path/'config.json'
    config.write_text(json.dumps({'last_verified_lesson':{'english_sos1':2}}))
    content={'card_text':'Hello · heh-loh\n헬로 | 안녕\nHello\n\nHi · hai\n하이 | 안녕\nHi\n\nGood day · gud day\n굿 데이 | 좋은 하루\nGood day'}
    with patch.object(c,'CONFIG',config),patch.object(c,'CACHE',tmp_path/'cache.json'),patch.object(c,'receipts',return_value=[{'account_key':'english_sos1','status':'PUBLISHED','lesson_number':None}]):
        assert c.lesson_post({'key':'english_sos1'},'threads',{'date_kst':'2026-12-03'},lambda *args:content)['lesson_number']==3


@pytest.mark.parametrize('card,reason', [
    ('괜찮아요.\n관차나요 | 괜찮음\nIt is okay.', 'Latin romanization'),
    ('괜찮아요. · gwaenchanayo\n괜차나G | 괜찮음\nIt is okay.', 'pronunciation/meaning'),
    ('괜찮아요. · gwaenchanayo\n괜차나요 | 괜찮음\nIt is okay.\nExtra line', 'three content lines'),
])
def test_bad_phrase_is_blocked_before_cache_and_on_cache_read(tmp_path, card, reason):
    config=tmp_path/'config.json'; cache=tmp_path/'cache.json'
    config.write_text(json.dumps({'last_verified_lesson':{'korean_sos1':6}}))
    bad={'card_text':'\n\n'.join([card]*3),'lesson_number':7}
    with patch.object(c,'CONFIG',config),patch.object(c,'CACHE',cache),patch.object(c,'receipts',return_value=[]):
        with pytest.raises(RuntimeError,match=reason):
            c.lesson_post({'key':'korean_sos1'},'instagram',{'date_kst':'2026-12-16'},lambda *args:bad)
        assert not cache.exists()
        cache.write_text(json.dumps({'2026-12-16:korean_sos1':bad}))
        with pytest.raises(RuntimeError,match=reason):
            c.lesson_post({'key':'korean_sos1'},'threads',{'date_kst':'2026-12-16'},None)


def test_rejected_pronunciation_does_not_advance_and_blocks_cache(tmp_path):
    config=tmp_path/'config.json'; cache=tmp_path/'cache.json'
    config.write_text(json.dumps({'last_verified_lesson':{'korean_sos1':6}}))
    bad={'account_key':'korean_sos1','status':'PUBLISHED','lesson_number':7,
         'quality_status':'REJECTED_PRONUNCIATION_FORMAT'}
    good={'card_text':'\n\n'.join(['괜찮아요. · gwaenchanayo\n괜차나요 | 괜찮음\nIt is okay.']*3)}
    with patch.object(c,'CONFIG',config),patch.object(c,'CACHE',cache),patch.object(c,'receipts',return_value=[bad]):
        post=c.lesson_post({'key':'korean_sos1'},'instagram',{'date_kst':'2026-12-16'},lambda *args:good)
        assert post['lesson_number']==7
        cache.write_text(json.dumps({'2026-12-16:korean_sos1':dict(post,**{'quality_status':bad['quality_status']})}))
        with pytest.raises(RuntimeError,match='pronunciation format'):
            c.lesson_post({'key':'korean_sos1'},'threads',{'date_kst':'2026-12-16'},None)


def test_reviewed_lesson_three_has_all_languages_and_renders(tmp_path):
    from meta_language_card import render_language_card
    from PIL import Image
    reviewed=json.loads((Path(__file__).resolve().parents[1]/'config/meta_language_reviewed_lessons.json').read_text(encoding='utf-8'))['3']
    assert set(reviewed)==set(c.LANGUAGES)
    for key,item in reviewed.items():
        assert len(item['card_text'].split('\n\n'))==3
        post=dict(item,lesson_number=3,image_title=f'오늘의 {c.LANGUAGES[key]} 초급')
        output=tmp_path/f'{key}.png'
        render_language_card(output,{'key':key,'instagram':key},{'platform':'instagram'},post)
        assert Image.open(output).size==(1080,1350)


def test_audio_video_requires_actual_generated_files(tmp_path):
    from meta_language_audio_video import build
    with pytest.raises(ValueError,match='required'):
        build(tmp_path/'absent.png',[],tmp_path/'out.mp4')
