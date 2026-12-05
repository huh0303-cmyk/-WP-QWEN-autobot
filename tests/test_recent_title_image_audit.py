import sys
from pathlib import Path
from unittest.mock import Mock
import pytest
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import audit_recent_title_images as audit

def test_failed_site_cannot_appear_as_zero_duplicates(monkeypatch):
    response=Mock(status_code=401)
    response.raise_for_status.side_effect=requests.HTTPError('rejected')
    monkeypatch.setattr(audit.requests,'get',lambda *a,**k:response)
    with pytest.raises(requests.HTTPError):audit.wp_inventory({'url':'https://example.org'})

def test_missing_featured_embedding_requires_reconciliation(monkeypatch):
    response=Mock(status_code=200)
    response.json.return_value=[{'id':1,'featured_media':9,'title':{'rendered':'A title'},'content':{'rendered':''}}]
    monkeypatch.setattr(audit.requests,'get',lambda *a,**k:response)
    with pytest.raises(ValueError,match='Featured-media extraction incomplete'):audit.wp_inventory({'url':'https://example.org'})

def test_featured_photo_is_included_in_actual_inventory(monkeypatch):
    response=Mock(status_code=200)
    response.json.return_value=[{'id':1,'featured_media':9,'title':{'rendered':'A title'},'date':'2026-12-05T00:00:00','link':'https://example.org/article','content':{'rendered':'<img src="https://example.org/body.jpg">'},'_embedded':{'wp:featuredmedia':[{'source_url':'https://example.org/hero.jpg'}]}}]
    def read(*args,**kwargs):
        assert '_fields' not in kwargs['params']
        return response
    monkeypatch.setattr(audit.requests,'get',read)
    row=audit.wp_inventory({'url':'https://example.org'})[0]
    assert row['featured']=='https://example.org/hero.jpg'
    assert row['inline']==['https://example.org/body.jpg']
