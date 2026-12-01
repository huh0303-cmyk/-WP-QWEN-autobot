import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import pytest

from apps.london_web_publisher import app as web
from apps.london_web_publisher import publishing as pub

SITE={'id':'site1','url':'https://example.com','name':'여행정보','username':'author','password':'private-wp-password',
      'language':'ko','can_publish':True,'can_upload':True,'categories':[{'id':3,'name':'여행'}]}
PAYLOAD={'site_id':'site1','category_id':3,'keyword':'서울 여행 코스','image_count':0,'provider':'gemini','mode':'publish'}


class MemoryVault:
    def __init__(self,sites=None):self.data={'sites':copy.deepcopy(sites if sites is not None else [SITE]),'defaults':{}}
    def read(self):return copy.deepcopy(self.data)
    def write(self,data):self.data=copy.deepcopy(data)
    def update(self,fn):
        data=self.read();value=fn(data);self.write(data);return value


class DeferredExecutor:
    def __init__(self):self.calls=[]
    def submit(self,*args):self.calls.append(args)


@pytest.fixture
def setup(tmp_path):
    vault,executor=MemoryVault(),DeferredExecutor()
    app=web.create_app(tmp_path,vault=vault,ai=SimpleNamespace(),executor=executor)
    app.testing=True
    client=app.test_client()
    token=app.extensions['london_token']
    client.get('/?access='+token,base_url=web.ORIGIN)
    return client,token,vault,executor


def request(client,token,path,data=None,key=None,**kw):
    headers={'X-London-CSRF':token}
    if key:headers['Idempotency-Key']=key
    return client.open(path,method='POST' if data is not None else 'GET',json=data,
                       base_url=web.ORIGIN,headers=headers,**kw)


def test_nonce_and_host_are_required(tmp_path):
    app=web.create_app(tmp_path,vault=MemoryVault(),executor=DeferredExecutor())
    client=app.test_client()
    assert client.get('/',base_url=web.ORIGIN).status_code==401
    assert client.get('/health',base_url='http://evil.example:8847').status_code==403
    assert client.get('/?access=wrong',base_url=web.ORIGIN).status_code==401


def test_credentials_never_returned_to_browser(setup):
    client,token,_,_=setup
    response=request(client,token,'/api/bootstrap')
    assert response.status_code==200
    assert SITE['password'] not in response.get_data(as_text=True)
    assert 'password' not in response.json['sites'][0]


def test_cross_origin_and_missing_csrf_are_rejected(setup):
    client,token,_,_=setup
    assert client.post('/api/jobs',base_url=web.ORIGIN,json=PAYLOAD).status_code==403
    assert client.post('/api/jobs',base_url=web.ORIGIN,json=PAYLOAD,
                       headers={'X-London-CSRF':token,'Origin':'https://evil.example'}).status_code==403


@pytest.mark.parametrize('change',[{'image_count':True},{'image_count':5},{'category_id':4},{'site_id':'other'},
                                    {'provider':'unknown'},{'mode':'delete'},{'keyword':'<script>'}])
def test_invalid_job_is_not_scheduled(setup,change):
    client,token,_,executor=setup
    assert request(client,token,'/api/jobs',{**PAYLOAD,**change},'1234567890abcdef').status_code==400
    assert not executor.calls


def test_double_click_schedules_once(setup):
    client,token,_,executor=setup
    first=request(client,token,'/api/jobs',PAYLOAD,'1234567890abcdef')
    second=request(client,token,'/api/jobs',PAYLOAD,'1234567890abcdef')
    assert first.status_code==202 and second.status_code==200
    assert first.json['id']==second.json['id'] and second.json['recovered']
    assert len(executor.calls)==1
    assert request(client,token,'/api/jobs',{**PAYLOAD,'keyword':'다른 주제'},'1234567890abcdef').status_code==409


def test_active_job_blocks_other_submissions(setup):
    client,token,_,executor=setup
    request(client,token,'/api/jobs',PAYLOAD,'1234567890abcdef')
    assert request(client,token,'/api/jobs',PAYLOAD,'1234567890abcdeg').status_code==409
    assert request(client,token,'/api/sites',{'url':'https://example.org'}).status_code==409
    assert len(executor.calls)==1


def test_restart_marks_unknown_work_for_reconciliation(setup,tmp_path):
    client,token,vault,_=setup
    job=request(client,token,'/api/jobs',PAYLOAD,'1234567890abcdef').json['id']
    replacement=web.create_app(tmp_path,vault=vault,executor=DeferredExecutor())
    new=replacement.test_client();nonce=replacement.extensions['london_token']
    new.get('/?access='+nonce,base_url=web.ORIGIN)
    result=request(new,nonce,'/api/jobs/'+job).json
    assert result['status']=='verification_required'


def test_password_retention_does_not_expose_plaintext(setup,monkeypatch):
    client,token,_,_=setup
    captured=[]
    monkeypatch.setattr(pub,'connect_site',lambda data:(captured.append(data.copy()) or SITE.copy()))
    response=request(client,token,'/api/sites',{'url':SITE['url'],'username':'author','password':''})
    assert response.status_code==200 and captured[0]['password']==SITE['password']
    assert SITE['password'] not in response.get_data(as_text=True)


def test_draft_only_wordpress_user_cannot_publish():
    with pytest.raises(ValueError):pub.validate_job(PAYLOAD,{'sites':[{**SITE,'can_publish':False}]})


@pytest.mark.parametrize('value',['http://example.com','https://user:pass@example.com','https://example.com?a=b','https://localhost'])
def test_unsafe_wordpress_urls_rejected(value):
    with pytest.raises(ValueError):pub.normalize_site(value)


def test_content_is_sanitized_and_length_checked():
    body='<script>bad()</script>'+'<h2>여행 코스</h2><p>'+('실용적인 여행 안내입니다. '*250)+'</p><h2>교통</h2><p>안내</p><h2>FAQ</h2>'
    article=pub.check_article({'title':'서울 주말 여행 코스 안내','content_html':body,'tags':['여행'],
                             'image_prompts':[],'review_required':False},0)
    assert 'script' not in article['content_html'] and 2500<=article['chars']<=4000
    with pytest.raises(ValueError):pub.check_article({'title':'짧은 글','content_html':'짧음'},1)


def test_sensitive_topic_requires_draft_review():
    article={'title':'한국 비자 신청 절차 안내','content_html':'<h2>절차</h2><p>'+('실용적인 신청 안내입니다. '*250)+'</p><h2>준비</h2><h2>FAQ</h2>',
             'tags':[],'image_prompts':[],'review_required':False}
    assert pub.check_article(article,0)['review_required'] is True


def test_uncertain_post_creation_does_not_auto_retry(monkeypatch):
    calls=[]
    def wp(site,method,path,**kwargs):
        calls.append((method,path))
        if method=='GET':return []
        raise TimeoutError()
    monkeypatch.setattr(pub,'wp',wp)
    with pytest.raises(pub.Uncertain):
        pub.publish(SITE,'id',PAYLOAD,{'title':'서울 주말 여행 코스 안내','content_html':'<p>내용</p>','tags':[]},[],lambda **kw:None)
    assert calls.count(('POST','posts'))==1


def test_failed_public_verification_is_not_reported_as_completed(monkeypatch):
    def wp(site,method,path,**kwargs):
        if method=='GET':return []
        return {'id':7,'link':'https://example.com/post'}
    monkeypatch.setattr(pub,'wp',wp)
    monkeypatch.setattr(pub,'verify',lambda *a:(_ for _ in ()).throw(RuntimeError('verify failed')))
    with pytest.raises(pub.Uncertain):
        pub.publish(SITE,'id',PAYLOAD,{'title':'서울 주말 여행 코스 안내','content_html':'<p>내용</p>','tags':[]},[],lambda **kw:None)


def test_windows_vault_roundtrip(tmp_path):
    from apps.london_web_publisher.vault import Vault
    import os
    if os.name!='nt':pytest.skip('Windows only')
    vault=Vault(tmp_path)
    secret={'sites':[SITE],'defaults':{}}
    vault.write(secret)
    assert vault.read()==secret
    assert SITE['password'].encode() not in vault.path.read_bytes()
