import base64,datetime as dt,json,sys
from pathlib import Path
from unittest.mock import Mock
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import global_editorial_image_registry as guard
NOW=dt.datetime(2026,12,5,tzinfo=dt.timezone.utc)
FP={'sha':'first','dhash':1000,'ahash':1000,'spread':50}
def state(entries,sha='one'):
    return Mock(status_code=200,json=lambda:{'sha':sha,'content':base64.b64encode(json.dumps({'schema_version':1,'entries':entries}).encode()).decode()})
def entry(owner='other',when=None,fp=FP):
    return {'owner_key':owner,'reserved_at':(when or NOW).isoformat(),'fingerprint':fp,'source_key':''}
@pytest.fixture(autouse=True)
def credentials(monkeypatch):
    monkeypatch.setenv('GH_ASSET_TOKEN','test-token-not-printed')
    monkeypatch.setenv('GITHUB_REPOSITORY','owner/repo')
    monkeypatch.setattr(guard.time,'sleep',lambda _:None)
def test_content_duplicate_blocks_write():
    http=Mock();http.get.return_value=state([entry()])
    with pytest.raises(ValueError,match='GLOBAL_IMAGE_DUPLICATE'):guard.reserve_photo(FP,'new-content',http=http,now=NOW)
    http.put.assert_not_called()
def test_reencoded_photo_blocks_other_site():
    fp=dict(FP,sha='new-encoding')
    http=Mock();http.get.return_value=state([entry()])
    with pytest.raises(ValueError,match='GLOBAL_IMAGE_DUPLICATE'):guard.reserve_photo(fp,'other-site',http=http,now=NOW)
def test_same_content_reservation_is_idempotent():
    import hashlib
    http=Mock();http.get.return_value=state([entry(owner=hashlib.sha256(b'item').hexdigest())])
    assert guard.reserve_photo(FP,'item',http=http,now=NOW)['status']=='ALREADY_RESERVED_FOR_THIS_CONTENT'
    http.put.assert_not_called()
def test_compare_and_swap_conflict_rechecks_competing_photo():
    http=Mock();http.get.side_effect=[state([]),state([entry()],sha='two')];http.put.return_value=Mock(status_code=409)
    with pytest.raises(ValueError,match='GLOBAL_IMAGE_DUPLICATE'):guard.reserve_photo(FP,'loser',http=http,now=NOW)
    assert http.put.call_count==1
def test_expired_fourteen_day_record_does_not_block():
    http=Mock();http.get.return_value=state([entry(when=NOW-dt.timedelta(days=15))]);http.put.return_value=Mock(status_code=200)
    assert guard.reserve_photo(FP,'new-day',http=http,now=NOW)['status']=='RESERVED'
    saved=json.loads(base64.b64decode(http.put.call_args.kwargs['json']['content']))
    assert len(saved['entries'])==1
def test_history_read_failure_never_becomes_empty():
    http=Mock();http.get.return_value=Mock(status_code=404)
    with pytest.raises(ValueError,match='READ_UNAVAILABLE'):guard.reserve_photo(FP,'item',http=http,now=NOW)
    http.put.assert_not_called()
def test_uncertain_write_prevents_upload_permission():
    http=Mock();http.get.return_value=state([]);http.put.return_value=Mock(status_code=503)
    with pytest.raises(ValueError,match='WRITE_UNCERTAIN'):guard.reserve_photo(FP,'item',http=http,now=NOW)
def test_missing_credential_is_explicit(monkeypatch):
    for key in ['GH_ASSET_TOKEN','GITHUB_TOKEN','GH_TOKEN']:monkeypatch.delenv(key,raising=False)
    with pytest.raises(ValueError,match='CREDENTIAL_MISSING'):guard.reserve_photo(FP,'item',http=Mock(),now=NOW)

def test_own_reservation_never_hides_later_other_owner_match():
    import hashlib
    own=entry(owner=hashlib.sha256(b'item').hexdigest())
    http=Mock();http.get.return_value=state([own,entry(owner='other-content')])
    with pytest.raises(ValueError,match='GLOBAL_IMAGE_DUPLICATE'):guard.reserve_photo(FP,'item',http=http,now=NOW)
    http.put.assert_not_called()
