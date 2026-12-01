import hashlib
import io
import json
import zipfile
from types import SimpleNamespace

import pytest
from flask import Flask

from control_center import wp_click as api
from scripts import wp_click_worker as worker

TOKEN = 'test-only-staff-code-with-sufficient-entropy'
SITE = {'site_id': 'wp_trip', 'platform': 'wordpress', 'enabled': True,
        'url': 'https://example.com', 'label': 'Travel', 'categories': ['Travel']}
PAYLOAD = dict(site_id='wp_trip', category='Travel', keyword='서울 주말 여행', image_count=1, publish_mode='publish')


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv('WP_CLICK_DB', str(tmp_path / 'jobs.sqlite3'))
    monkeypatch.setattr(api, 'staff_config', lambda: [{'id': 'employee', 'name': '직원', 'sites': ['wp_trip'],
        'token_sha256': hashlib.sha256(TOKEN.encode()).hexdigest(), 'can_publish': True, 'daily_limit': 2}])
    monkeypatch.setattr(api, 'catalog', lambda: [SITE, dict(SITE, site_id='wp_other')])
    app = Flask(__name__)
    api.install(app)
    return app.test_client()


def headers(key='1234567890abcdef'):
    return {'Authorization': 'Bearer ' + TOKEN, 'Idempotency-Key': key}


def test_no_access_without_staff_code(client):
    assert client.get('/api/wp-click/bootstrap').status_code == 401


def test_staff_only_sees_assigned_sites(client):
    result = client.get('/api/wp-click/bootstrap', headers=headers()).json
    assert [s['site_id'] for s in result['sites']] == ['wp_trip']
    assert 'token_sha256' not in json.dumps(result)


@pytest.mark.parametrize('change', [dict(site_id='wp_other'), dict(category='Other'), dict(image_count=True),
    dict(image_count=5), dict(keyword='<script>'), dict(publish_mode='delete')])
def test_invalid_input_never_dispatches(client, monkeypatch, change):
    monkeypatch.setattr(api, 'dispatch', lambda *args: pytest.fail('must not dispatch'))
    assert client.post('/api/wp-click/jobs', json={**PAYLOAD, **change}, headers=headers()).status_code == 400


def test_draft_only_staff_cannot_publish(monkeypatch):
    monkeypatch.setattr(api, 'catalog', lambda: [SITE])
    with pytest.raises(ValueError):
        api.validate_submission(PAYLOAD, {'sites': ['wp_trip'], 'can_publish': False})


def test_duplicate_click_dispatches_once(client, monkeypatch):
    calls = []
    monkeypatch.setattr(api, 'dispatch', lambda *args: calls.append(args))
    first = client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers())
    second = client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers())
    assert first.json['job_id'] == second.json['job_id']
    assert second.json['recovered'] is True
    assert len(calls) == 1
    conflict = client.post('/api/wp-click/jobs', json={**PAYLOAD, 'keyword': '다른 주제'}, headers=headers())
    assert conflict.status_code == 409


def test_dispatch_timeout_never_auto_retries(client, monkeypatch):
    calls = []
    def dispatch(*args):
        calls.append(args)
        raise TimeoutError()
    monkeypatch.setattr(api, 'dispatch', dispatch)
    first = client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers())
    second = client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers())
    assert first.json['status'] == second.json['status'] == 'dispatch_uncertain'
    assert len(calls) == 1


def test_job_ownership_and_daily_limit(client, monkeypatch):
    monkeypatch.setattr(api, 'dispatch', lambda *args: None)
    for i in range(2):
        assert client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers(f'1234567890abcde{i}')).status_code == 202
    assert client.post('/api/wp-click/jobs', json=PAYLOAD, headers=headers('newrequest1234567')).status_code == 429
    assert client.get('/api/wp-click/jobs/not-mine', headers=headers()).status_code == 404


def test_arbitrary_web_origin_is_denied(client):
    assert client.get('/api/wp-click/bootstrap', headers={**headers(), 'Origin': 'https://evil.example'}).status_code == 403


def test_revoked_access_is_effective_immediately(client, monkeypatch):
    monkeypatch.setattr(api, 'staff_config', lambda: [])
    assert client.get('/api/wp-click/jobs', headers=headers()).status_code == 401


def test_green_workflow_without_receipt_is_not_success(monkeypatch):
    monkeypatch.setattr(api, 'github', lambda *a, **k: SimpleNamespace(json=lambda:{'workflow_runs':[
        {'display_title': 'WP Click wpc-test', 'id': 42, 'status': 'completed', 'conclusion': 'success'}]}
        if 'workflow' in a[1] else {'artifacts': []}))
    assert api.read_remote_result({'job_id':'wpc-test'})['status'] == 'verification_required'


def test_result_receipt_requires_matching_image_count(monkeypatch):
    result={'job_id':'wpc-test','status':'published_verified', 'receipt':{'url':'https://example.com/post',
        'post_id': 2,'verified_at':'today','image_count':0,'category_verified':True}}
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,'w') as archive:
        archive.writestr('result.json',json.dumps(result))
    class Response:
        def __init__(self,data):self.data=data
        def json(self):return self.data
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def iter_content(self,*args):yield raw.getvalue()
    def github(method,path,**kwargs):
        if path.endswith('/zip'):return Response(None)
        if 'artifacts' in path:return Response({'artifacts':[{'name':'wp-click-wpc-test','id':5}]})
        return Response({'workflow_runs':[{'display_title':'WP Click wpc-test','id':42,'status':'completed'}]})
    monkeypatch.setattr(api,'github',github)
    monkeypatch.setattr(api,'catalog',lambda:[SITE])
    with pytest.raises(ValueError,match='incomplete receipt'):
        api.read_remote_result({'job_id':'wpc-test','payload':json.dumps(PAYLOAD)})


def test_generated_markup_has_no_script_or_unverified_images():
    cleaned=worker.clean_content('<script><b>bad</b></script><p onclick="bad()">hello<img src="https://evil.test/a"></p><a href="javascript:bad()">link</a>')
    assert 'script' not in cleaned and 'onclick' not in cleaned and '<img' not in cleaned and 'javascript:' not in cleaned
    assert 'hello' in cleaned and 'link' in cleaned


def test_failed_lookup_never_creates_another_post(monkeypatch):
    calls=[]
    def wp_call(method,*args,**kwargs):
        calls.append(method)
        raise TimeoutError()
    monkeypatch.setattr(worker,'wp_call',wp_call)
    with pytest.raises(TimeoutError):worker.publish({'run_id':'id'},PAYLOAD,{'wordpress':{}})
    assert calls==['GET']


def test_existing_job_post_requires_reconciliation(monkeypatch):
    monkeypatch.setattr(worker,'wp_call',lambda *a,**k:[{'id':1}])
    with pytest.raises(worker.UncertainPublication):
        worker.publish({'run_id':'id'},PAYLOAD,{'wordpress':{}})


def test_missing_requested_image_stops_publication(monkeypatch):
    from scripts import replicate_image_provider
    from scripts import london_four_agent_pipeline
    from scripts import budget_guard
    monkeypatch.setattr(budget_guard, 'check_and_record', lambda *a, **k: None)
    monkeypatch.setenv('TEST_WP_SECRET','test')
    monkeypatch.setattr(replicate_image_provider,'generate_image_url',lambda *a,**k:None)
    state={'article':{'title':'Travel'},'research':{'keyword':'Travel'},'stage_status':{}}
    with pytest.raises(RuntimeError,match='이미지'):
        worker.prepare_images(state,2,{'wordpress':{'url':'https://example.com','secret_name':'TEST_WP_SECRET'}})


def test_extension_does_not_request_browser_content_or_cookies():
    from pathlib import Path
    manifest=json.loads((Path(__file__).resolve().parents[1]/'extensions/london-wp-click/manifest.json').read_text(encoding='utf-8'))
    assert set(manifest['permissions'])=={'sidePanel','storage'}
    assert manifest['host_permissions']==['https://control.korea365.org/*']


@pytest.mark.parametrize('count', [0, 1, 2, 4])
def test_requested_images_and_category_survive_draft_then_publish(monkeypatch, count):
    from scripts import create_manual_wp_draft
    from automation_hub import coupang_partners
    from bs4 import BeautifulSoup
    calls=[]
    monkeypatch.setenv('TEST_WP_SECRET','test')
    monkeypatch.setattr(worker,'upload',lambda settings,image,slug,i:{'id':i+10,'source_url':f'https://example.com/image-{i}.jpg'})
    monkeypatch.setattr(coupang_partners,'apply_footer',lambda body,*a:body)
    monkeypatch.setattr(create_manual_wp_draft,'resolve_tag_ids',lambda *a:[])
    monkeypatch.setattr(worker.pipeline,'_write_state',lambda *a:None)
    def wp_call(method,settings,suffix,**kwargs):
        calls.append((method,suffix,kwargs.get('json')))
        if method=='GET':return []
        return {'id':20,'link':'https://example.com/post'}
    monkeypatch.setattr(worker,'wp_call',wp_call)
    checks=[]
    def verify(settings,post,payload,media):
        checks.append(payload['publish_mode'])
        return post
    monkeypatch.setattr(worker,'verify_post',verify)
    state={'run_id':'wpc-test','site_id':'wp_trip','category_assignment':{'id':8},
           'article':{'title':'여행 코스','content_html':'<h2>교통</h2><p>내용</p><h2>식사</h2><p>내용</p>'},
           'images':[{'alt':f'사진 {i}'} for i in range(count)]}
    receipt=worker.publish(state,{**PAYLOAD,'image_count':count}, {'wordpress':{'url':'https://example.com','secret_name':'TEST_WP_SECRET'}})
    body=calls[1][2]
    assert body['status']=='draft' and body['categories']==[8]
    assert len(BeautifulSoup(body['content'],'html.parser').find_all('img'))==max(0,count-1)
    assert body['featured_media']==(10 if count else 0)
    assert calls[2][2]=={'status':'publish'}
    assert checks==['draft','publish']
    assert receipt['image_count']==count


def test_source_review_gate_does_not_generate_images_or_publish(monkeypatch):
    payload={**PAYLOAD}
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
    monkeypatch.setenv('PIPELINE_COST_HOLD','false')
    monkeypatch.setenv('TEST_WP_SECRET','test')
    monkeypatch.setattr(worker,'validate',lambda p:SITE)
    monkeypatch.setattr(worker.pipeline,'_profile',lambda s:('wordpress',{'wordpress':{'secret_name':'TEST_WP_SECRET'}}))
    monkeypatch.setattr(worker.pipeline,'_read_state',lambda s:{'wp_click_payload_hash':digest,'source_review_required':True})
    monkeypatch.setattr(worker,'prepare_images',lambda *a:pytest.fail('review gate must prevent generation'))
    monkeypatch.setattr(worker,'publish',lambda *a:pytest.fail('review gate must prevent publication'))
    assert worker.run_stage('wpc-'+'a'*32,payload,'image')['status']=='review_required'
    assert worker.run_stage('wpc-'+'a'*32,payload,'publish')['status']=='review_required'
