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
