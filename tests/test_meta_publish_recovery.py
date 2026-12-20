import importlib
import json
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock


def test_delayed_shopping_keeps_gap_and_holds_uncertain_destination(publisher):
    from meta_12_daily_schedule import plan
    from datetime import timedelta
    slots=[s for s in plan('2026-12-07') if s['platform']=='threads' and s['account_key']=='seoul_jisoo1']
    now=datetime(2026,12,7,22,15,tzinfo=publisher.KST)
    selected=publisher.selected_slots(slots,{},now,'due')
    assert len(selected)==1
    assert publisher.selected_slots(slots,{},now.replace(hour=22,minute=51),'due')==[]
    row={'platform':'threads','account_key':'seoul_jisoo1','status':'PUBLISHED','published_at_kst':now.isoformat()}
    state={selected[0]['slot_id']:row}
    assert publisher.selected_slots(slots,state,now+timedelta(minutes=14),'due')==[]
    assert len(publisher.selected_slots(slots,state,now+timedelta(minutes=16),'due'))==1
    row['readback_observed_at_kst']=(now+timedelta(minutes=3)).isoformat()
    assert publisher.selected_slots(slots,state,now+timedelta(minutes=16),'due')==[]
    row['status']='NEEDS_RECONCILIATION'
    assert publisher.selected_slots(slots,state,now+timedelta(hours=1),'due')==[]

import pytest


@pytest.mark.parametrize('quality_status', ['REJECTED_TOPIC_MISMATCH', 'REJECTED_PRONUNCIATION_FORMAT'])
def test_reviewed_rejected_lesson_correction_uses_card_content(publisher, quality_status):
    import hashlib
    post={'caption':'Chinese lesson5','card_text':'对不起。','lesson_number':5,'model':'reviewed-lesson-005'}
    row={'platform':'threads','account_key':'chinese_sos1','status':'PUBLISHED','quality_status':quality_status,'lesson_number':5,'card_text':'苹果','content_sha256':hashlib.sha256(post['caption'].encode()).hexdigest()}
    check=lambda p:publisher.duplicate_content('chinese_sos1','threads',p,{'prior':row})
    assert not check(post)
    assert check(dict(post,card_text='苹果'))
    assert check(dict(post,model='unreviewed-model'))
    row['quality_status']='ACCEPTED'
    assert check(post)
    row['quality_status']=quality_status;row['status']='ATTEMPT_RESERVED'
    assert check(post)


@pytest.fixture
def publisher(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('meta_12_publisher')


def test_configured_model_is_used_and_key_is_absent_from_url(publisher, monkeypatch):
    monkeypatch.setenv('META_GEMINI_FREE_MODEL', 'configured-free-model')
    monkeypatch.setenv('GEMINI_API_KEY', 'PRIVATE_TEST_KEY')
    post={'caption':'옵션, 끝까지 확인해? 받기 전에 사이즈부터 봐.','image_title':'구매 전 확인','image_subtitle':'옵션 체크'}
    payload={'candidates':[{'content':{'parts':[{'text':json.dumps(post)}]}}]}
    response=Mock()
    response.__enter__=Mock(return_value=response)
    response.__exit__=Mock(return_value=False)
    response.read.return_value=json.dumps(payload).encode()
    open_request=Mock(return_value=response)
    monkeypatch.setattr(publisher.urllib.request,'urlopen',open_request)
    account=next(a for a in publisher.POLICY['accounts'] if a['key']=='seoul_jisoo1')
    result=publisher.generate(account,'threads',{'slot_id':'today'},None)
    request=open_request.call_args.args[0]
    assert '/models/configured-free-model:generateContent' in request.full_url
    assert 'PRIVATE_TEST_KEY' not in request.full_url
    assert result['model']=='configured-free-model'
    assert result['image_title']=='구매 전 확인'


@pytest.mark.parametrize('status',['PUBLISHED','ATTEMPT_RESERVED','NEEDS_RECONCILIATION'])
def test_repeat_bootstrap_never_takes_second_slot_or_retries_uncertainty(publisher,status):
    from meta_12_daily_schedule import plan
    slots=plan('2026-12-02')
    group=[s for s in slots if s['platform']=='threads' and s['account_key']=='korean_sos1']
    state={group[0]['slot_id']:{'status':status}}
    assert publisher.selected_slots(slots,state,datetime(2026,12,2,1,tzinfo=publisher.KST),'bootstrap','threads:korean_sos1')==[]


def test_bootstrap_is_explicit_and_normal_schedule_stays_inside_windows(publisher):
    from meta_12_daily_schedule import plan
    slots=plan('2026-12-02')
    now=datetime(2026,12,2,1,tzinfo=publisher.KST)
    assert publisher.selected_slots(slots,{},now,'due')==[]
    selected=publisher.selected_slots(slots,{},now,'bootstrap','threads:korean_sos1,threads:seoul_jisoo1')
    assert len(selected)==2
    assert all(s['slot']==1 for s in selected)
    with pytest.raises(ValueError):
        publisher.selected_slots(slots,{},now,'bootstrap','threads:retired_handle')


@pytest.mark.parametrize('reverify',[False,True])
def test_preview_does_not_commit_or_call_any_publication_endpoint(publisher,monkeypatch,tmp_path,reverify):
    import meta_language_course
    monkeypatch.setattr(meta_language_course,'receipts',lambda:[])
    monkeypatch.setenv('META_PUBLISH_OPERATION','preview')
    monkeypatch.setenv('META_BOOTSTRAP_DESTINATIONS','threads:korean_sos1')
    monkeypatch.setenv('META_12_IGNORE_READINESS','true' if reverify else 'false')
    monkeypatch.setattr(publisher,'ROOT',tmp_path)
    monkeypatch.setattr(publisher,'STATE',tmp_path/'absent-state.json')
    readiness=tmp_path/'readiness.json'
    readiness.write_text(json.dumps({'targets':[{'platform':'threads','account_key':'korean_sos1',
                                                'identity_verified':not reverify,'write_scope_verified':not reverify}]}))
    monkeypatch.setattr(publisher,'READINESS',readiness)
    monkeypatch.setattr(publisher,'credentials',lambda:({('threads','korean_sos1'):('PRIVATE_TEST_TOKEN','')},[]))
    handle=next(a for a in publisher.POLICY['accounts'] if a['key']=='korean_sos1')['threads']
    api=Mock(return_value={'id':'123','username':handle})
    commit=Mock(side_effect=AssertionError('Preview must not commit'))
    monkeypatch.setattr(publisher,'api',api)
    monkeypatch.setattr(publisher,'commit',commit)
    monkeypatch.setattr(publisher,'make_image',Mock())
    monkeypatch.setattr(publisher,'generate',lambda *args:{'caption':'인사 한마디, 같이 해 봐!','image_title':'인사','image_subtitle':'Hello','model':'configured-free-model'})
    publisher.main()
    commit.assert_not_called()
    assert api.call_count==1
    assert api.call_args.args[0].endswith('/me?fields=id,username')
    report=tmp_path/'reports/meta_12_publish_preview.json'
    data=json.loads(report.read_text(encoding='utf-8'))
    assert data['publication_attempted'] is False
    assert data['posts'][0]['status']=='PREVIEW'
    assert 'PRIVATE_TEST_TOKEN' not in report.read_text(encoding='utf-8')
    assert not (tmp_path/'absent-state.json').exists()


@pytest.mark.parametrize('operation',['due','bootstrap'])
def test_identity_recheck_flag_never_bypasses_live_readiness(publisher,monkeypatch,tmp_path,operation):
    import meta_language_course
    monkeypatch.setattr(meta_language_course,'receipts',lambda:[])
    monkeypatch.setenv('META_PUBLISH_OPERATION',operation)
    monkeypatch.setenv('META_LIVE_PUBLISH','true')
    monkeypatch.setenv('META_12_IGNORE_READINESS','true')
    monkeypatch.setattr(publisher,'ROOT',tmp_path)
    monkeypatch.setattr(publisher,'STATE',tmp_path/'state.json')
    readiness=tmp_path/'readiness.json'
    readiness.write_text(json.dumps({'targets':[{'platform':'threads','account_key':'korean_sos1',
                                                'identity_verified':False,'write_scope_verified':False}]}))
    monkeypatch.setattr(publisher,'READINESS',readiness)
    slot={'slot_id':'2026-12-21:threads:korean_sos1:1','account_key':'korean_sos1','platform':'threads','date_kst':'2026-12-21'}
    monkeypatch.setattr(publisher,'selected_slots',lambda *args:[slot])
    monkeypatch.setattr(publisher,'credentials',lambda:({('threads','korean_sos1'):('TEST_ONLY','')},[]))
    monkeypatch.setattr(publisher,'system_token',lambda:'')
    api=Mock(side_effect=AssertionError('Blocked live target must not reach API'))
    commit=Mock(side_effect=AssertionError('No live reservation permitted'))
    monkeypatch.setattr(publisher,'api',api)
    monkeypatch.setattr(publisher,'commit',commit)
    publisher.main()
    api.assert_not_called();commit.assert_not_called()
    report=json.loads((tmp_path/'reports/meta_12_publish_run.json').read_text(encoding='utf-8'))
    assert report['destinations'][0]['status']=='SKIPPED_BLOCKED'
    assert not (tmp_path/'state.json').exists()


@pytest.mark.parametrize('caption',['옵션을 확인하세요.','오늘의 소식입니다. 감사합니다.','길'*181,'Only English caption','안녕하세요! 일본어 꿀팁 가져왔어요. 같이 배워볼까요? 😉 #일본어'])
def test_threads_rejects_formal_long_and_non_korean_narration(publisher,caption):
    assert not publisher.caption_matches_platform(caption,'threads')


def test_threads_short_banmal_and_polite_quoted_lesson_are_allowed(publisher):
    assert publisher.caption_matches_platform('인사 한마디로 분위기가 달라져.\n"감사합니다"\n오늘 누구에게 전하고 싶어?','threads')
    assert publisher.caption_matches_platform('사이즈 비교가 필요? 집에 있는 옷부터 봐.','threads')


def test_reviewed_editorial_is_exact_date_slot_and_never_calls_model(publisher, monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.delenv('GEMINI_API_KEY_2', raising=False)
    monkeypatch.delenv('GEMINI_API_KEY_3', raising=False)
    monkeypatch.setattr(publisher.urllib.request, 'urlopen', Mock(side_effect=AssertionError('Editorial must not call model')))
    from meta_12_daily_schedule import plan
    slots = [s for s in plan('2026-12-03') if s['account_key'] == 'seoul_jisoo1']
    assert len(slots) == 4
    for slot in slots:
        account = next(a for a in publisher.POLICY['accounts'] if a['key'] == slot['account_key'])
        post = publisher.generate(account, slot['platform'], slot, None)
        assert post['model'] == 'original-editorial-2026-12-03'
        assert publisher.caption_matches_platform(post['caption'], slot['platform'])
        assert 0 < len(post['card_text']) <= 650
        with pytest.raises(RuntimeError, match='duplicate'):
            publisher.reviewed_editorial_post(account, slot['platform'], slot, [post['caption']])


def test_reviewed_editorial_cannot_supply_another_day_or_news(publisher):
    from meta_12_daily_schedule import plan
    slot = next(s for s in plan('2026-12-03') if s['platform'] == 'threads' and s['account_key'] == 'korean_sos1')
    account = next(a for a in publisher.POLICY['accounts'] if a['key'] == 'korean_sos1')
    assert publisher.reviewed_editorial_post(account, 'threads', slot) is None
    assert publisher.reviewed_editorial_post({'source_required': True}, 'threads', slot) is None


def test_reviewed_editorial_rejects_unreviewed_or_wrong_handle(publisher, monkeypatch, tmp_path):
    from meta_12_daily_schedule import plan
    slot = next(s for s in plan('2026-12-02') if s['platform'] == 'threads' and s['account_key'] == 'korean_sos1')
    account = next(a for a in publisher.POLICY['accounts'] if a['key'] == 'korean_sos1')
    path = tmp_path / 'config/meta_reviewed_editorial_2026-12-02.json'
    path.parent.mkdir()
    monkeypatch.setattr(publisher, 'ROOT', tmp_path)
    path.write_text(json.dumps({'date_kst': '2026-12-02', 'posts': {slot['slot_id']: {'expected_handle': 'another_account', 'editorially_checked': True}}}))
    with pytest.raises(RuntimeError, match='identity'):
        publisher.reviewed_editorial_post(account, 'threads', slot)
