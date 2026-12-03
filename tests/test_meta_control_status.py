import importlib
import json
from pathlib import Path


def test_missing_reports_never_produce_verified_identity(monkeypatch,tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts'))
    module=importlib.import_module('export_meta_daily_status')
    report=module.build(tmp_path)
    assert len(report['accounts'])==15
    assert not any(r['identity_verified'] for r in report['accounts'])
    assert all(r['cadence']=='일1회' for r in report['accounts'] if r['platform'] in {'instagram','threads'} and r['handle']=='english_sos1')


def test_scheduled_reservation_is_not_a_publication(monkeypatch,tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts'))
    module=importlib.import_module('export_meta_daily_status')
    config=tmp_path/'config';config.mkdir()
    (config/'SOCIAL_ACCOUNT_MASTER_2026-12-02.json').write_text(json.dumps({'accounts':[
        {'platform':'Instagram','key':'english_sos','handle':'@english_sos1','url':'https://www.instagram.com/english_sos1/'}]}))
    data=tmp_path/'data';data.mkdir()
    (data/'meta_12_publishing_receipts.json').write_text(json.dumps({'day:instagram:english_sos1':{
        'platform':'instagram','expected_handle':'english_sos1','status':'SCHEDULED','public_url':'https://www.instagram.com/p/FAKE/'}}))
    monkeypatch.setattr(module,'ROOT',tmp_path)
    row=module.build(tmp_path)['accounts'][0]
    assert row['receipt_status']=='NO_PUBLIC_RECEIPT' and row['last_public_url'] is None
