import copy
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from history_tv_pipeline import validate_package, aligned_captions, stamp
from history_tv_upload import upload_one


def package():
    return json.loads((Path(__file__).resolve().parents[1]/'config/history_episodes/2026-12-05.json').read_text(encoding='utf-8'))


def test_reviewed_package_has_exact_date_and_identity():
    validate_package(package(),'2026-12-05')


@pytest.mark.parametrize('change',[
    lambda p:p.update(channel_id='UCwrong'),
    lambda p:p.update(episode_date='2026-12-04'),
    lambda p:p.update(event_date='1955-12-01'),
    lambda p:p['review'].update(status='DRAFT'),
    lambda p:p['assets'][0].update(license='CC BY-NC 4.0'),
    lambda p:p['assets'][0].update(commercial_use=False),
    lambda p:p['scenes'][0].update(source_ids=['invented']),
    lambda p:p.update(short_scene_indexes=[99]),
])
def test_rejects_unreviewed_wrong_date_wrong_channel_noncommercial_or_unsourced(change):
    p=package();change(p)
    with pytest.raises(ValueError):validate_package(p,'2026-12-05')


def test_captions_use_actual_speech_times_and_canonical_text():
    words=[{'word':w,'start':i+.4,'end':i+.9} for i,w in enumerate('A one day boycott became a long protest'.split())]
    score,caps=aligned_captions('A one-day boycott became a long protest.',words,9)
    assert score==1
    score,caps=aligned_captions('A one day boycott became a long protest.',words,9)
    assert score==1 and caps[0][0]==.4 and caps[0][1]==7.9
    assert caps[0][2].endswith('protest.')
    assert stamp(61.234)=='00:01:01,234'


def test_wrong_speech_is_not_certified():
    words=[{'word':'unrelated','start':0,'end':1}]
    with pytest.raises(RuntimeError,match='SPEECH_SCRIPT_MISMATCH'):
        aligned_captions('Montgomery residents organized a bus boycott.',words,4)


def test_uncertain_upload_stops_before_network(tmp_path):
    class Store:
        def write(self,*a):raise AssertionError('must not create another reservation')
    state={'formats':{'long':{'status':'UPLOAD_RESERVED'}}}
    with pytest.raises(RuntimeError,match='RECONCILIATION_REQUIRED'):
        upload_one(None,tmp_path,{},'long',{},Store(),state,'old','private')


def test_existing_video_is_verified_without_upload(monkeypatch,tmp_path):
    import history_tv_upload as mod
    monkeypatch.setattr(mod,'verify_video',lambda *a:{'video_id':'abcdefghijk','post_upload_verified':True})
    class Store:
        def write(self,*a):return 'new-sha'
    state={'formats':{'short':{'video_id':'abcdefghijk','privacy_status':'private','thumbnail_status':'SET'}}}
    out,sha=upload_one(None,tmp_path,{},'short',{},Store(),state,'old','private')
    assert sha=='new-sha' and out['formats']['short']['status']=='VERIFIED_PRIVATE'


def test_retry_rechecks_required_private_visibility(monkeypatch,tmp_path):
    import history_tv_upload as mod
    seen=[]
    def verify(channel,vid,headers,privacy):
        seen.append(privacy)
        raise RuntimeError('VIDEO_IDENTITY_PRIVACY_MISMATCH')
    monkeypatch.setattr(mod,'verify_video',verify)
    state={'formats':{'long':{'video_id':'abcdefghijk','privacy_status':'public'}}}
    with pytest.raises(RuntimeError,match='PRIVACY_MISMATCH'):
        upload_one(None,tmp_path,{},'long',{},None,state,'old','private')
    assert seen==['private']


def test_owner_deferred_thumbnail_never_posts_or_requires_image(monkeypatch,tmp_path):
    import history_tv_upload as mod
    monkeypatch.setattr(mod,'load_policy',lambda:{'custom_thumbnail_upload':False})
    assert mod.set_thumbnail(tmp_path,'abcdefghijk',{})=='SKIPPED_OWNER_DEFERRED_PHONE_VERIFICATION'


def test_existing_ids_keep_thumbnail_error_when_owner_defers(monkeypatch,tmp_path):
    import history_tv_upload as mod
    monkeypatch.setattr(mod,'load_policy',lambda:{'custom_thumbnail_upload':False})
    monkeypatch.setattr(mod,'verify_video',lambda *a:{'video_id':'abcdefghijk','post_upload_verified':True})
    class Store:
        def write(self,*a):return 'new-sha'
    state={'formats':{'long':{'video_id':'abcdefghijk','thumbnail_status':'FAILED_HTTP_403:forbidden'}}}
    out,sha=mod.upload_one(None,tmp_path,{},'long',{},Store(),state,'old','private')
    assert out['formats']['long']['previous_thumbnail_error']=='FAILED_HTTP_403:forbidden'
    assert out['formats']['long']['thumbnail_status']=='SKIPPED_OWNER_DEFERRED_PHONE_VERIFICATION'


@pytest.mark.parametrize('seconds,accepted',[(50,True),(840,True),(49.9,False),(840.1,False)])
def test_current_long_duration_limits_gate_upload(monkeypatch,tmp_path,seconds,accepted):
    import hashlib
    import history_tv_upload as mod
    p=package()
    for name in ('long.mp4','short.mp4','thumbnail.jpg','long.srt','short.srt'):
        (tmp_path/name).write_bytes(b'media')
        p['media_review']['sha256'][name]=hashlib.sha256(b'media').hexdigest()
    (tmp_path/'package.json').write_text(json.dumps(p),encoding='utf-8')
    (tmp_path/'production.json').write_text(json.dumps({'source_rights_gate':True,'speech_verified':True}))
    monkeypatch.setattr(mod,'duration',lambda path:seconds if path.name=='long.mp4' else 42)
    if accepted:mod.check_review(p,tmp_path)
    else:
        with pytest.raises(RuntimeError,match='DURATION_GATE_FAILED'):mod.check_review(p,tmp_path)


def test_public_release_preserves_status_and_never_uploads(monkeypatch):
    from types import SimpleNamespace
    import requests
    import history_tv_upload as mod
    channel=SimpleNamespace(channel_id='UCexpected')
    class Response:
        def raise_for_status(self):pass
        def json(self):return {'items':[{'snippet':{'channelId':'UCexpected'},'processingDetails':{'processingStatus':'succeeded'},'status':{'privacyStatus':'private','license':'creativeCommon','embeddable':False,'publicStatsViewable':False,'selfDeclaredMadeForKids':False,'uploadStatus':'processed'}}]}
    seen=[]
    monkeypatch.setattr(requests,'get',lambda *a,**kw:Response())
    monkeypatch.setattr(requests,'put',lambda *a,**kw:seen.append(kw['json']) or Response())
    monkeypatch.setattr(requests,'post',lambda *a,**kw:pytest.fail('new upload forbidden'))
    monkeypatch.setattr(mod,'verify_video',lambda *a:{'video_id':a[1],'privacy_status':a[3]})
    result=mod.release_existing_video(channel,'abcdefghijk',{})
    assert result['privacy_status']=='public'
    assert seen==[{'id':'abcdefghijk','status':{'privacyStatus':'public','license':'creativeCommon','embeddable':False,'publicStatsViewable':False,'selfDeclaredMadeForKids':False}}]


def test_public_release_rejects_wrong_channel_before_update(monkeypatch):
    from types import SimpleNamespace
    import requests
    import history_tv_upload as mod
    class Response:
        def raise_for_status(self):pass
        def json(self):return {'items':[{'snippet':{'channelId':'UCwrong'}}]}
    monkeypatch.setattr(requests,'get',lambda *a,**kw:Response())
    monkeypatch.setattr(requests,'put',lambda *a,**kw:pytest.fail('wrong channel mutation'))
    with pytest.raises(RuntimeError,match='RELEASE_VIDEO_IDENTITY_MISMATCH'):
        mod.release_existing_video(SimpleNamespace(channel_id='UCexpected'),'abcdefghijk',{})
