import importlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest


@pytest.fixture
def health(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts'))
    return importlib.import_module('instagram_three_daily_health')


def account(h,key='english_sos1'):
    return next(a for a in h.POLICY['accounts'] if a['key']==key)


def test_missing_token_is_not_replaced_by_another_accounts_token(health,monkeypatch):
    monkeypatch.delenv('META_INSTAGRAM_CHINESE_SOS1_ACCESS_TOKEN',raising=False)
    monkeypatch.setenv('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','PRIVATE_ENGLISH')
    query=Mock();monkeypatch.setattr(health,'query',query)
    row=health.check_account(account(health,'chinese_sos1'),{},datetime.now(health.KST),True)
    assert row['status']=='MISSING_CREDENTIALS' and row['expected_handle']=='chinese.sos1'
    query.assert_not_called()


def test_rejected_auth_does_not_try_refresh_or_write_secrets(health,monkeypatch):
    monkeypatch.setenv('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','PRIVATE_TOKEN')
    query=Mock(return_value=({}, {'http_status':401,'error_code':190}))
    monkeypatch.setattr(health,'query',query)
    save=Mock();monkeypatch.setattr(health,'save_secret',save)
    row=health.check_account(account(health),{},datetime.now(health.KST),True)
    assert row['status']=='AUTH_REJECTED' and query.call_count==1
    assert 'PRIVATE_TOKEN' not in json.dumps(row)
    save.assert_not_called()


def test_successful_refresh_verifies_same_identity_before_encrypted_save(health,monkeypatch):
    monkeypatch.setenv('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','OLD_TOKEN')
    monkeypatch.setenv('INSTAGRAM_SECRET_MAINTENANCE_TOKEN','ADMIN_TEST')
    monkeypatch.delenv('META_INSTAGRAM_ENGLISH_SOS1_USER_ID',raising=False)
    identity={'user_id':'123','username':'english_sos1'}
    monkeypatch.setattr(health,'query',Mock(side_effect=[(identity,{'http_status':200}),
        ({'access_token':'NEW_PRIVATE_TOKEN','expires_in':5184000},{'http_status':200})]))
    monkeypatch.setattr(health,'api',Mock(return_value=identity))
    save=Mock();monkeypatch.setattr(health,'save_secret',save)
    row=health.check_account(account(health),{},datetime.now(health.KST),True)
    assert row['token_renewal']=='REFRESHED_AND_SAVED'
    save.assert_called_once_with('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','NEW_PRIVATE_TOKEN')
    assert 'TOKEN' not in json.dumps(row)


def test_refresh_mismatch_never_overwrites_a_working_secret(health,monkeypatch):
    monkeypatch.setenv('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','OLD')
    monkeypatch.setenv('INSTAGRAM_SECRET_MAINTENANCE_TOKEN','ADMIN')
    monkeypatch.delenv('META_INSTAGRAM_ENGLISH_SOS1_USER_ID',raising=False)
    monkeypatch.setattr(health,'query',Mock(side_effect=[
        ({'user_id':'123','username':'english_sos1'},{'http_status':200}),
        ({'access_token':'WRONG','expires_in':5184000},{'http_status':200})]))
    monkeypatch.setattr(health,'api',Mock(return_value={'user_id':'999','username':'japanese_sos1'}))
    save=Mock();monkeypatch.setattr(health,'save_secret',save)
    row=health.check_account(account(health),{},datetime.now(health.KST),True)
    assert row['token_renewal']=='REFRESH_NOT_PERSISTED'
    save.assert_not_called()


def test_recent_refresh_is_not_repeated(health,monkeypatch):
    monkeypatch.setenv('META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN','OLD')
    monkeypatch.delenv('META_INSTAGRAM_ENGLISH_SOS1_USER_ID',raising=False)
    query=Mock(return_value=({'user_id':'123','username':'english_sos1'},{'http_status':200}))
    monkeypatch.setattr(health,'query',query)
    now=datetime.now(health.KST)
    row=health.check_account(account(health),{'resolved_user_id':'123',
        'last_refreshed_at_kst':(now-timedelta(days=2)).isoformat()},now,True)
    assert row['token_renewal']=='NOT_DUE' and query.call_count==1


def test_one_failed_account_does_not_stop_remaining_checks(health,monkeypatch,tmp_path):
    monkeypatch.setattr(health,'STATUS',tmp_path/'status.json')
    monkeypatch.setattr(health,'STATE',tmp_path/'receipts.json')
    monkeypatch.setattr(health,'check_account',Mock(side_effect=[RuntimeError('fail'),
        {'account_key':'japanese_sos1','expected_handle':'japanese_sos1','identity_verified':True,'status':'IDENTITY_VERIFIED'},
        {'account_key':'chinese_sos1','expected_handle':'chinese.sos1','identity_verified':False,'status':'MISSING_CREDENTIALS'}]))
    monkeypatch.setattr(health,'commit',Mock())
    monkeypatch.setattr('sys.argv',['health'])
    with pytest.raises(SystemExit,match='INCOMPLETE'):health.main()
    rows=json.loads((tmp_path/'status.json').read_text())['accounts']
    assert len(rows)==3 and rows[1]['identity_verified'] is True
    assert all(r['publication_status']=='NO_PUBLICATION_RECEIPT' for r in rows)


def test_due_slot_catches_up_after_four_hours_without_duplicate(health):
    from meta_12_publisher import selected_slots
    from meta_12_daily_schedule import plan
    slots=[s for s in plan('2026-12-03') if s['platform']=='instagram']
    now=datetime(2026,12,3,23,59,tzinfo=health.KST)
    state={slots[0]['slot_id']:{'status':'NEEDS_RECONCILIATION'}}
    selected=selected_slots(slots,state,now,'due')
    assert len(selected)==len(slots)-1
    assert slots[0] not in selected


def test_instagram_card_is_real_jpeg_and_threads_remains_png(health,tmp_path):
    from PIL import Image
    from meta_12_publisher import make_image
    post={'image_title':'English SOS','caption':'Practice today','card_text':'Hello. Nice to meet you.'}
    acc=account(health)
    for platform,extension,fmt in [('instagram','jpg','JPEG'),('threads','png','PNG')]:
        path=tmp_path/('card.'+extension)
        make_image(path,acc,{'platform':platform,'date_kst':'2026-12-03'},post)
        with Image.open(path) as image:assert image.format==fmt and image.size==(1080,1350)


def test_publisher_completes_healthy_account_before_reporting_other_failures(health,monkeypatch,tmp_path):
    import meta_12_publisher as p
    import meta_language_course as course
    monkeypatch.setattr(p,'ROOT',tmp_path)
    monkeypatch.setattr(p,'STATE',tmp_path/'receipts.json')
    monkeypatch.setenv('META_LIVE_PUBLISH','true')
    monkeypatch.setenv('META_PUBLISH_OPERATION','bootstrap')
    monkeypatch.setenv('META_BOOTSTRAP_DESTINATIONS',','.join('instagram:'+k for k in health.KEYS))
    monkeypatch.setattr(course,'receipts',lambda:[])
    monkeypatch.setattr(p,'credentials',lambda:({
        ('instagram','english_sos1'):('',''),
        ('instagram','japanese_sos1'):('GOOD_TOKEN',''),
        ('instagram','chinese_sos1'):('REJECTED_TOKEN','')},[]))
    calls=[]
    def api(url,token,method='GET',form=None):
        calls.append((url,token))
        if token=='REJECTED_TOKEN':raise RuntimeError('Meta API HTTP 401')
        if '/me?' in url:return {'user_id':'123','username':'japanese_sos1'}
        if 'fields=status_code' in url:return {'status_code':'FINISHED'}
        if 'fields=id,permalink' in url:return {'id':'456','permalink':'https://www.instagram.com/p/VERIFIED/'}
        return {'id':'456'}
    monkeypatch.setattr(p,'api',api)
    monkeypatch.setattr(p,'generate',lambda *args:{'caption':'Japanese practice','model':'reviewed','card_text':'phrases'})
    monkeypatch.setattr(p,'make_image',Mock())
    monkeypatch.setattr(p,'commit',Mock())
    with pytest.raises(SystemExit,match='INCOMPLETE_PUBLICATION'):p.main()
    report=json.loads((tmp_path/'reports/meta_12_publish_run.json').read_text())
    assert sorted(r['status'] for r in report['destinations'])==['MISSING_CREDENTIALS','PREPARATION_FAILED','PUBLISHED']
    assert len(json.loads((tmp_path/'receipts.json').read_text()))==1
    assert 'TOKEN' not in json.dumps(report)
    assert not any('/media' in url and token!='GOOD_TOKEN' for url,token in calls)
