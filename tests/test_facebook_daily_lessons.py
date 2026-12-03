import importlib
import json
from pathlib import Path
from unittest.mock import Mock
import pytest


@pytest.fixture
def fb(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts'))
    return importlib.import_module('facebook_daily_lessons')


def test_destinations_preserve_all_three_page_roles(fb):
    rows=fb.destinations('2026-12-03')
    assert [r['page_asset_id'] for r in rows]==['1247951015067104','1236641259534475']
    assert rows[0]['source_account']=='english_sos1'
    assert rows[1]['source_account'] in {'japanese_sos1','chinese_sos1'}
    assert not any(r['page_asset_id']=='1128119143729384' for r in rows)


@pytest.mark.parametrize('payload',[
    {'id':'999_123','permalink_url':'https://www.facebook.com/posts/123'},
    {'id':'123_456','permalink_url':'https://example.com/fake'},
    {'id':'123_456','permalink_url':'http://facebook.com/posts/123'}])
def test_wrong_page_or_permalink_never_passes(fb,payload):
    with pytest.raises(RuntimeError):fb.public_receipt(payload,'123')


def test_todays_existing_post_satisfies_daily_floor_without_new_write(fb,monkeypatch):
    request=Mock(return_value={'data':[{'id':'123_456',
        'permalink_url':'https://www.facebook.com/posts/456','created_time':'2026-12-03T01:00:00+0000'}]})
    monkeypatch.setattr(fb,'api',request)
    assert fb.today_publication('123','PRIVATE','2026-12-03')['id']=='123_456'
    assert request.call_count==1


def test_ambiguous_write_is_never_repeated_and_other_page_still_processed(fb,monkeypatch,tmp_path):
    monkeypatch.setattr(fb,'ROOT',tmp_path)
    state=tmp_path/'state.json';monkeypatch.setattr(fb,'STATE',state)
    pages=[{'key':'english','page_asset_id':'123','suffix':'_ENGLISH'},
           {'key':'sis_language_center','page_asset_id':'789','suffix':'_LANGUAGE'}]
    monkeypatch.setattr(fb,'destinations',lambda day:pages)
    day=fb.datetime.now(fb.KST).date().isoformat()
    state.write_text(json.dumps({day+':facebook:english':{'status':'ATTEMPT_RESERVED'}}))
    monkeypatch.setenv('FB_PAGE_ACCESS_TOKEN_ENGLISH','PRIVATE')
    monkeypatch.setenv('FB_PAGE_ACCESS_TOKEN_LANGUAGE','PRIVATE')
    monkeypatch.delenv('FB_PAGE_ID_ENGLISH',raising=False);monkeypatch.delenv('FB_PAGE_ID_LANGUAGE',raising=False)
    monkeypatch.setattr(fb,'inspect_page',lambda key,pid,token:{'resolved_page_id':pid})
    request=Mock();monkeypatch.setattr(fb,'api',request)
    checked=[]
    monkeypatch.setattr(fb,'today_publication',lambda pid,token,date:checked.append(pid) or {'id':'789_456','public_url':'https://www.facebook.com/posts/456'})
    monkeypatch.setattr('sys.argv',['facebook','--operation','bootstrap'])
    with pytest.raises(SystemExit):fb.main()
    assert checked==['789']
    request.assert_not_called()


def test_reviewed_lesson_card_and_facebook_caption_render(fb,monkeypatch,tmp_path):
    # Reuse checked lesson content; no model or public endpoint may be called.
    from PIL import Image
    realroot=fb.ROOT
    from meta_language_course import lesson_post
    page=fb.destinations('2026-12-03')[0]
    monkeypatch.setattr(fb,'ROOT',tmp_path)
    reviewed=json.loads((realroot/'config/meta_language_reviewed_lessons.json').read_text(encoding='utf-8'))['3']['english_sos1']
    monkeypatch.setattr(fb,'generate',lambda *args:dict(reviewed,lesson_number=3,image_title='오늘의 영어 초급'))
    row=fb.build(page,'2026-12-03')
    with Image.open(tmp_path/row['image_path']) as image:assert image.format=='JPEG' and image.size==(1080,1350)
    assert '3강/100강' in row['caption'] and row['page_id']==page['page_asset_id']
