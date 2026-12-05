from unittest.mock import Mock
from scripts.tiktok_post_status import fetch_status
from scripts.tiktok_publishing_preflight import inspect


def response(data, http=200):
    return Mock(status_code=http, json=lambda: {'error': {'code': 'ok'}, 'data': data})


def test_upload_processing_is_not_publication():
    session=Mock();session.post.return_value=response({'status':'PROCESSING_UPLOAD'})
    row=fetch_status('PRIVATE','p1','PUBLIC_TO_EVERYONE',session=session,attempts=1)
    assert not row['ok'] and not row['published'] and row['publish_id']=='p1'


def test_processing_complete_without_public_id_is_still_pending():
    session=Mock();session.post.return_value=response({'status':'PUBLISH_COMPLETE'})
    row=fetch_status('PRIVATE','p1','PUBLIC_TO_EVERYONE',session=session)
    assert not row['ok'] and row['status']=='AWAITING_PUBLIC_MODERATION'


def test_private_complete_is_never_labelled_public():
    session=Mock();session.post.return_value=response({'status':'PUBLISH_COMPLETE'})
    row=fetch_status('PRIVATE','p1','SELF_ONLY',session=session)
    assert row['ok'] and not row['published']


def test_public_complete_requires_post_id():
    session=Mock();session.post.return_value=response({'status':'PUBLISH_COMPLETE','publicaly_available_post_id':['123']})
    row=fetch_status('PRIVATE','p1','PUBLIC_TO_EVERYONE',session=session)
    assert row['ok'] and row['published'] and row['public_post_ids']==['123']


def test_http_failure_preserves_publish_id():
    session=Mock();session.post.return_value=response({},401)
    row=fetch_status('PRIVATE','p1','PUBLIC_TO_EVERYONE',session=session)
    assert not row['ok'] and row['publish_id']=='p1' and row['needs_reconciliation']


def test_wrong_creator_never_passes():
    session=Mock();session.post.return_value=response({'creator_username':'other','privacy_level_options':['PUBLIC_TO_EVERYONE']})
    assert inspect('seoultopik','PRIVATE',session)['status']=='IDENTITY_MISMATCH'


def test_existing_receipt_is_queried_without_reupload(monkeypatch, tmp_path):
    import hashlib
    import json
    from scripts import social_publish as publisher
    from scripts import tiktok_post_status
    video=tmp_path/'video.mp4';video.write_bytes(b'fixture')
    receipt={'sha256':hashlib.sha256(b'fixture').hexdigest(),'publish_id':'p1','privacy_level':'SELF_ONLY'}
    (tmp_path/'video.mp4.tiktok-receipt.json').write_text(json.dumps(receipt))
    monkeypatch.setattr(publisher,'TIKTOK_ACCESS_TOKEN','PRIVATE')
    check=Mock(return_value={'ok':False,'publish_id':'p1','status':'PENDING'})
    monkeypatch.setattr(tiktok_post_status,'fetch_status',check)
    upload=Mock(side_effect=AssertionError('must not initialize or upload'))
    monkeypatch.setattr(publisher.requests,'post',upload)
    assert publisher.publish_tiktok(str(video),{})['publish_id']=='p1'
    check.assert_called_once_with('PRIVATE','p1','SELF_ONLY')
    upload.assert_not_called()


def test_unknown_init_receipt_blocks_repeated_upload(monkeypatch,tmp_path):
    import hashlib
    import json
    import pytest
    from scripts import social_publish as publisher
    video=tmp_path/'video.mp4';video.write_bytes(b'fixture')
    (tmp_path/'video.mp4.tiktok-receipt.json').write_text(json.dumps({'sha256':hashlib.sha256(b'fixture').hexdigest(),'publish_id':None}))
    monkeypatch.setattr(publisher,'TIKTOK_ACCESS_TOKEN','PRIVATE')
    with pytest.raises(RuntimeError,match='uncertain'):
        publisher.publish_tiktok(str(video),{})
