import copy
from datetime import datetime
from pathlib import Path
import sys
from unittest.mock import Mock
import requests
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import daily_publication_floor as floor

NOW=datetime(2026,9,12,10,tzinfo=floor.KST)
WP={'site_id':'wp_example','platform':'wordpress','url':'https://example.org','secret_name':'EXAMPLE_PASS'}
BLOG={'site_id':'blogger_example','site_key':'example','platform':'blogger','url':'https://example.blogspot.com'}

class API:
    def __init__(self,state=None,runs=None,handoff=None):
        self.state=state or {};self.runs=runs or {};self.saved=[];self.sent=[];self.child=handoff
    def load(self,sid):return copy.deepcopy(self.state),'sha'
    def save(self,sid,state,sha):self.saved.append(copy.deepcopy(state));return 'next-sha'
    def run(self,rid):return self.runs[rid]
    def handoff(self,rid,sid):return self.child
    def dispatch(self,workflow,inputs):
        assert self.saved[-1]['status']=='CLAIMED'
        self.sent.append((workflow,inputs));return 123

def test_all_active_wp_and_33_blogger_are_in_daily_scope():
    assert len(floor.sites_for('wordpress'))==22
    assert len(floor.sites_for('blogger'))==33
    assert len(floor.sites_for('newsroom'))==1
    assert all(site.get('site_key') for site in floor.sites_for('blogger'))

def test_already_public_site_never_dispatches():
    api=API()
    row,used=floor.reconcile(WP,{'status':'PUBLISHED','url':'https://example.org/post','published_at':NOW.isoformat()},api,NOW,True)
    assert row['status']=='PUBLISHED' and not used and not api.sent

def test_due_wp_claims_before_public_dispatch(monkeypatch):
    monkeypatch.setenv('EXAMPLE_PASS','test-not-real')
    api=API()
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW,True)
    assert used and row['status']=='DISPATCHED'
    assert api.sent[0][1]['publication_approved']=='true'
    assert api.saved[-1]['run_id']==123

def test_unknown_dispatch_is_never_replayed():
    api=API({'status':'CLAIMED','day':'2026-09-12','attempts':1,'claimed_at':NOW.isoformat()})
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW,True)
    assert row['status']=='DISPATCH_UNCERTAIN' and not used and not api.sent

def test_timeout_leaves_claim_and_consumes_batch_slot(monkeypatch):
    monkeypatch.setenv('EXAMPLE_PASS','test-not-real')
    api=API();api.dispatch=Mock(side_effect=requests.Timeout())
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW,True)
    assert used and row['status']=='DISPATCH_UNCERTAIN'
    assert api.saved[-1]['status']=='CLAIMED'

def test_read_failure_does_not_trigger_generation():
    api=API()
    row,used=floor.reconcile(WP,{'status':'READ_ERROR'},api,NOW,True)
    assert row['status']=='READ_ERROR' and not used and not api.saved

def test_finished_failed_worker_can_retry_once(monkeypatch):
    monkeypatch.setenv('EXAMPLE_PASS','test-not-real')
    api=API({'status':'DISPATCHED','day':'2026-09-12','attempts':1,'run_id':1}, {1:{'status':'completed','conclusion':'failure'}})
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW,True)
    assert used and row['attempts']==2

def test_successful_draft_is_not_counted_or_duplicated():
    api=API({'status':'DISPATCHED','day':'2026-09-12','attempts':1,'run_id':1}, {1:{'status':'completed','conclusion':'success','updated_at':NOW.isoformat()}})
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW,True)
    assert row['status']=='AWAITING_PUBLIC' and not used and not api.sent

def test_blogger_dispatches_exact_single_site_worker():
    api=API()
    row,used=floor.reconcile(BLOG,{'status':'DUE'},api,NOW,True)
    workflow, inputs = api.sent[0]
    assert used and workflow == 'blogger-single-publish.yml'
    assert inputs['site_key'] == 'example' and inputs['publication_approved'] == 'true'

def test_failed_blogger_worker_retries_the_same_site():
    api=API({'status':'DISPATCHED','day':'2026-09-12','attempts':1,'run_id':2},
            {2:{'status':'completed','conclusion':'failure'}})
    row,used=floor.reconcile(BLOG,{'status':'DUE'},api,NOW,True)
    assert used and api.sent[0][0]=='blogger-single-publish.yml'
    assert api.sent[0][1]['site_key']=='example'

def test_no_more_than_two_generation_attempts_per_site_day():
    api=API({'status':'FAILED','day':'2026-09-12','attempts':2})
    row,used=floor.reconcile(BLOG,{'status':'DUE'},api,NOW,True)
    assert row['status']=='REPAIR_REQUIRED' and not used and not api.sent


def test_wp_slots_are_unique_spread_and_not_on_regular_minutes():
    from datetime import date
    ids=['wp_%02d'%i for i in range(25)]
    slots=floor.daily_slots(ids,date(2026,10,5))
    assert set(slots)==set(ids)
    times=sorted(slots.values())
    assert all(t.minute%5 for t in times)                       # never :00 / multiples of 5
    assert all((b-a).total_seconds()>=25*60 for a,b in zip(times,times[1:]))
    assert times[0].hour>=5 and times[-1].hour<=23
    assert floor.daily_slots(ids,date(2026,10,5))==slots        # deterministic within a day
    assert floor.daily_slots(ids,date(2026,10,6))!=slots        # different next day


def test_platform_namespaces_receive_independent_daily_slots():
    from datetime import date
    ids=['same_1','same_2','same_3']
    assert floor.daily_slots(ids,date(2026,11,25),'wordpress') != floor.daily_slots(ids,date(2026,11,25),'blogger')


def test_slot_gate_waits_then_catches_up_late_evening():
    from datetime import date,timedelta
    slot=datetime(2026,10,5,14,17,tzinfo=floor.KST)
    assert not floor.slot_open(slot,datetime(2026,10,5,14,16,tzinfo=floor.KST))
    assert floor.slot_open(slot,datetime(2026,10,5,14,18,tzinfo=floor.KST))
    late=datetime(2026,10,5,23,5,tzinfo=floor.KST)
    assert floor.slot_open(datetime(2026,10,5,23,0,tzinfo=floor.KST)+timedelta(minutes=30),late)


def test_failed_publisher_job_cannot_hide_behind_successful_run_summary():
    api=floor.GitHub('fixture','PRIVATE')
    responses=[Mock(json=lambda:{'status':'completed','conclusion':'success'}),
               Mock(json=lambda:{'jobs':[{'conclusion':'success'},{'conclusion':'failure'}]})]
    api.request=Mock(side_effect=responses)
    result=api.run(123)
    assert result['conclusion']=='failure'
    assert result['reconciliation_reason']=='publisher_job_failed'


def test_successful_jobs_remain_awaiting_public_verification():
    api=floor.GitHub('fixture','PRIVATE')
    api.request=Mock(side_effect=[Mock(json=lambda:{'status':'completed','conclusion':'success'}),
                                 Mock(json=lambda:{'jobs':[{'conclusion':'success'}]})])
    assert api.run(123)['conclusion']=='success'


def test_active_run_never_needs_completed_job_reconciliation():
    api=floor.GitHub('fixture','PRIVATE')
    api.request=Mock(return_value=Mock(json=lambda:{'status':'in_progress','conclusion':None}))
    assert api.run(123)['status']=='in_progress'
    assert api.request.call_count==1

@pytest.mark.parametrize('site',[WP,BLOG])
@pytest.mark.parametrize('inventory',[{'status':'DUE'},{'status':'READ_ERROR','reason':'timeout'}])
def test_same_day_public_receipt_survives_inventory_regression(site,inventory):
    receipt={'day':NOW.date().isoformat(),'status':'PUBLISHED','public_url':site['url']+'/post','published_at':NOW.isoformat()}
    api=API(receipt)
    row,used=floor.reconcile(site,inventory,api,NOW,True)
    assert row['status']=='PUBLISHED_INVENTORY_UNCONFIRMED' and row['inventory_status']==inventory['status']
    assert row['receipt_url']==receipt['public_url'] and row['receipt_published_at']==receipt['published_at']
    assert not used and not api.sent and not api.saved and api.state==receipt

def test_same_day_incomplete_published_receipt_blocks_ambiguous_retry():
    api=API({'day':NOW.date().isoformat(),'status':'PUBLISHED'})
    row,used=floor.reconcile(BLOG,{'status':'DUE'},api,NOW,True)
    assert row['status']=='PUBLISHED_RECEIPT_AMBIGUOUS' and not used and not api.sent and not api.saved

def test_next_day_public_receipt_does_not_block_due_site(monkeypatch):
    from datetime import timedelta
    monkeypatch.setenv('EXAMPLE_PASS','test-not-real')
    api=API({'day':NOW.date().isoformat(),'status':'PUBLISHED','public_url':WP['url']+'/post','published_at':NOW.isoformat()})
    row,used=floor.reconcile(WP,{'status':'DUE'},api,NOW+timedelta(days=1),True)
    assert used and row['status']=='DISPATCHED' and api.sent
    assert api.saved[-1]['day']==(NOW+timedelta(days=1)).date().isoformat()

def test_current_public_verification_still_updates_receipt():
    api=API({'day':NOW.date().isoformat(),'status':'PUBLISHED','public_url':WP['url']+'/previous','published_at':NOW.isoformat()})
    row,used=floor.reconcile(WP,{'status':'PUBLISHED','url':WP['url']+'/actual','published_at':NOW.isoformat()},api,NOW,True)
    assert row['status']=='PUBLISHED' and not used and not api.sent
    assert api.saved[-1]['public_url']==WP['url']+'/actual'
