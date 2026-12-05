import ast,copy,hashlib,os,sys,types
from pathlib import Path
from unittest.mock import Mock
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import apply_reviewed_title_image_repair as repair

def test_only_reviewed_image_tag_changes():
    before='<p>Keep this text.</p><img src="https://old/photo.jpg" alt="old"><p><img src="https://other/photo.jpg"></p>'
    after=repair.replace_image_tag(before,'https://old/photo.jpg','https://new/photo.jpg','Visible subject')
    assert '<p>Keep this text.</p>' in after and 'https://other/photo.jpg' in after and 'https://old/photo.jpg' not in after
    assert 'alt="Visible subject"' in after

def test_multiple_matching_image_tags_require_review():
    with pytest.raises(ValueError,match='EXACTLY_ONE'):repair.replace_image_tag('<img src="https://old"><img src="https://old">','https://old','https://new','alt')

def test_title_correction_preserves_body_and_url(monkeypatch,tmp_path):
    row={'id':'123','blog_id':'456','expected_title':'Old heading','new_title':'Specific institution roles'}
    before={'id':'123','blog':{'id':'456'},'title':'Old heading','content':'<p>Original article</p>','url':'https://blog.example/original','labels':['topic'],'published':'2026-12-01','status':'LIVE'}
    after=dict(before,title=row['new_title'])
    monkeypatch.setattr(repair,'OUT',tmp_path);monkeypatch.setattr(repair,'get',Mock(side_effect=[before,after]))
    patch=Mock(return_value=Mock());monkeypatch.setattr(repair.requests,'patch',patch)
    result=repair.blogger_title(row,{'Authorization':'Bearer fake'})
    assert result['body_url_labels_state_preserved']
    assert patch.call_args.kwargs['json']=={'title':row['new_title']}
    assert (tmp_path/'title-123-backup.json').exists()

def test_wrong_blogger_id_cannot_be_rewritten(monkeypatch):
    monkeypatch.setattr(repair,'get',lambda *a,**k:{'id':'wrong','blog':{'id':'456'}})
    patch=Mock();monkeypatch.setattr(repair.requests,'patch',patch)
    with pytest.raises(ValueError,match='EXACT_BLOGGER_ID'):repair.blogger_title({'id':'123','blog_id':'456'}, {})
    patch.assert_not_called()

def publisher_namespace(monkeypatch,source_url):
    source=Path(__file__).resolve().parents[1]/'scripts/autopost_mega.py'
    tree=ast.parse(source.read_text(encoding='utf-8'))
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ensure_featured_media')
    request=Mock();request.get.return_value=Mock(content=b'photo',status_code=200,headers={'Content-Type':'image/jpeg'})
    monkeypatch.setitem(sys.modules,'stock_image_provider',types.SimpleNamespace(find_stock_image=lambda *a,**k:source_url))
    namespace={'requests':request,'WP_USER':'user','_uploaded_media_ids':{},'hashlib':hashlib,'os':os,'_wp_photo_key':lambda *args:'item'}
    exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),namespace)
    namespace['_reserve_wp_photo']=Mock(side_effect=ValueError('GLOBAL_IMAGE_DUPLICATE'))
    return namespace,request

def test_primary_wp_image_duplicate_is_rejected_before_media_post(monkeypatch):
    namespace,request=publisher_namespace(monkeypatch,None)
    assert namespace['ensure_featured_media']('https://example.org','password','https://photos/first.jpg','Title')==0
    request.post.assert_not_called()

def test_fallback_wp_image_cannot_bypass_shared_guard(monkeypatch):
    namespace,request=publisher_namespace(monkeypatch,'https://photos/fallback.jpg')
    assert namespace['ensure_featured_media']('https://example.org','password','','Title')==0
    request.post.assert_not_called()

def test_orphan_replacement_media_never_overwrites_a_later_editorial_change(monkeypatch,tmp_path):
    import hashlib
    row={'id':1,'repair_key':'wp_test:1','title':'Reviewed heading','url':'https://site/old.jpg','image_sha256':hashlib.sha256(b'photo').hexdigest()}
    before={'id':1,'title':{'raw':'Reviewed heading'},'featured_media':99}
    monkeypatch.setattr(repair,'OUT',tmp_path)
    monkeypatch.setattr(repair,'approved_bytes',lambda _:b'photo')
    monkeypatch.setattr(repair,'get',Mock(side_effect=[before,[{'id':7,'source_url':'https://site/prior-repair.jpg'}],{'source_url':'https://site/manually-selected-later.jpg'}]))
    monkeypatch.setenv('WP_TEST','secret')
    post=Mock();monkeypatch.setattr(repair.requests,'post',post)
    with pytest.raises(ValueError,match='FEATURED_IMAGE_CHANGED_SINCE_REVIEW'):repair.wp_photo(row,{'url':'https://site','secret_name':'WP_TEST'})
    post.assert_not_called()
