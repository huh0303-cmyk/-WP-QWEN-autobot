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
