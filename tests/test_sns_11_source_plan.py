import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sns_11_source_plan import MANIFEST, PLATFORMS, make_plan, read_json, validate_manifest, validate_source, load_receipts, main

def sample(brand='seoul_topik'):
    sid='review-20261224-01'
    return {'brand':brand,'source_id':sid,'asset_sha256':'a'*64,'date_kst':'2026-12-24',
            'editorial_approved':True,'rights_cleared':True,'affiliate':False,
            'variants':{
                p:{'brand':brand,'source_id':sid,
                   'format':'video' if p=='tiktok' else 'reel' if p=='instagram' else 'text',
                   'caption':'오늘의 표현을 배워요.\n따라 말해 봐요!' if p=='threads' else '오늘의 수업',
                   'media':['https://example.invalid/review.mp4'],'variant_sha256':'b'*64}
                for p in PLATFORMS}}

class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.manifest=read_json(MANIFEST)
        self.packet=sample()

    def test_55_slots_and_18_gap(self):
        grouped=validate_manifest(self.manifest)
        self.assertEqual(len(grouped),11)
        self.assertEqual(sum(map(len,grouped.values())),55)
        self.assertEqual(55-sum(self.manifest['owner_reported_open_counts'].values()),18)

    def test_missing_duplicate_slot_fails(self):
        self.manifest['destinations'].append(self.manifest['destinations'][0])
        with self.assertRaises(ValueError):
            validate_manifest(self.manifest)

    def test_duplicate_handle_fails(self):
        a=next(x for x in self.manifest['destinations'] if x['platform']=='instagram' and x['brand']=='english_express')
        a['handle']='seoultopik1'
        with self.assertRaises(ValueError):
            validate_manifest(self.manifest)

    def test_duplicate_fixed_id_fails(self):
        a=next(x for x in self.manifest['destinations'] if x['platform']=='instagram' and x['brand']=='english_express')
        a['account_id']='17841410825136018'
        with self.assertRaises(ValueError):
            validate_manifest(self.manifest)

    def test_paid_and_metricool_forbidden(self):
        for v in ['metricool_allowed','paid_allowed']:
            m=copy.deepcopy(self.manifest)
            m[v]=True
            with self.assertRaises(ValueError):
                validate_manifest(m)

    def test_immutable_source_packet_native_fanout(self):
        plan=make_plan(self.manifest,self.packet,[])
        self.assertEqual(len(plan['destinations']),5)
        self.assertEqual({x['brand'] for x in plan['destinations']},{'seoul_topik'})
        self.assertEqual(len({x['receipt_key'] for x in plan['destinations']}),5)
        self.assertFalse(plan['publication_attempted'])
        self.assertFalse(plan['dispatch_enabled'])
        self.assertEqual(plan['paid_calls'],0)
        self.assertEqual({x['asset_sha256'] for x in plan['destinations']},{'a'*64})

    def test_cross_brand_packet_rejected(self):
        self.packet['variants']['instagram']['brand']='english_express'
        with self.assertRaises(ValueError):
            make_plan(self.manifest,self.packet,[])

    def test_mismatched_source_rejected(self):
        self.packet['variants']['instagram']['source_id']='some-other-source'
        with self.assertRaises(ValueError):
            make_plan(self.manifest,self.packet,[])

    def test_missing_approval_or_rights_fails(self):
        for field in ('editorial_approved','rights_cleared'):
            p=copy.deepcopy(self.packet)
            p[field]=False
            with self.assertRaises(ValueError):
                validate_source(p)

    def test_medical_source_required(self):
        p=sample('k_health365')
        with self.assertRaises(ValueError):
            validate_source(p)
        p['sources']=['https://example.invalid/health-source']
        self.assertEqual(validate_source(p),'k_health365')

    def test_disclosure_required(self):
        self.packet['affiliate']=True
        with self.assertRaises(ValueError):
            validate_source(self.packet)

    def test_unknown_route_not_guessed(self):
        p=make_plan(self.manifest,sample('k_drama365'),[])
        self.assertEqual({d['status'] for d in p['destinations']},{'BLOCKED_EXACT_IDENTITY','BLOCKED_NATIVE_API_ID_OR_AUTH'})
        self.assertTrue(all(d['handle'] is None for d in p['destinations']))

    def test_legacy_existing_publication_skips_exact_destination(self):
        rec={'account_key':'korean_sos1','platform':'instagram','status':'PUBLISHED',
             'at_kst':'2026-12-24T14:00:00+09:00','public_url':'https://www.instagram.com/p/test/'}
        d={x['platform']:x for x in make_plan(self.manifest,self.packet,[rec])['destinations']}
        self.assertEqual(d['instagram']['status'],'SKIP_EXISTING_PUBLICATION')
        self.assertNotEqual(d['threads']['status'],'SKIP_EXISTING_PUBLICATION')
        other=[x for x in make_plan(self.manifest,sample('english_express'),[rec])['destinations'] if x['platform']=='instagram'][0]
        self.assertNotEqual(other['status'],'SKIP_EXISTING_PUBLICATION')

    def test_reservation_blocks_even_if_same_source_new_copy(self):
        rec={'brand':'seoul_topik','platform':'threads','source_id':self.packet['source_id'],
             'status':'ATTEMPT_RESERVED','date_kst':'2026-12-23'}
        self.packet['variants']['threads']['caption']='새 문장\n그래도 같은 원본'
        d={x['platform']:x for x in make_plan(self.manifest,self.packet,[rec])['destinations']}
        self.assertEqual(d['threads']['status'],'BLOCKED_RECONCILE_EXISTING')

    def test_asset_duplicate_blocks_same_brand(self):
        rec={'brand':'seoul_topik','platform':'instagram','source_id':'older-source','asset_sha256':'a'*64,
             'status':'NEEDS_RECONCILIATION','date_kst':'2026-12-23'}
        d={x['platform']:x for x in make_plan(self.manifest,self.packet,[rec])['destinations']}
        self.assertEqual(d['instagram']['status'],'BLOCKED_RECONCILE_EXISTING')

    def test_readiness_honesty(self):
        plan=make_plan(self.manifest,self.packet,[])
        d={x['platform']:x['status'] for x in plan['destinations']}
        self.assertEqual(d['instagram'],'REVIEW_PACKET_ONLY_NEEDS_LIVE_AUTH_AND_ADAPTER_INPUT')
        self.assertEqual(d['threads'],'BLOCKED_NATIVE_API_ID_OR_AUTH')
        self.assertEqual(d['tiktok'],'BLOCKED_FIXED_ID_AND_AUTH')
        self.assertEqual(d['x'],'BLOCKED_FIXED_ID_AND_AUTH')

    def test_facebook_managed_ids_are_not_grant(self):
        rows=[x for x in self.manifest['destinations'] if x['platform']=='facebook']
        self.assertEqual(len(rows),11)
        self.assertTrue(all(x['id_kind']=='META_MANAGED_PAGE_ID' for x in rows))
        self.assertEqual(next(x for x in rows if x['brand']=='seoul_topik')['legacy_account_id'],'1128119143729384')
        plan=make_plan(self.manifest,self.packet,[])
        self.assertEqual(next(x for x in plan['destinations'] if x['platform']=='facebook')['status'],'BLOCKED_NATIVE_API_ID_OR_AUTH')

    def test_threads_handle_mismatch_is_not_routable(self):
        data=next(x for x in self.manifest['destinations'] if x['brand']=='global_pick365' and x['platform']=='threads')
        self.assertEqual(data['observed_handle'],'seoul_journal1')
        self.assertIsNone(data['handle'])
        self.assertEqual(data['account_id'],'17841455278645989')
        self.assertEqual(next(x for x in make_plan(self.manifest,sample('global_pick365'),[])['destinations'] if x['platform']=='threads')['status'],'BLOCKED_HANDLE_NORMALIZATION')
        data['handle']='seoul_journal1'
        with self.assertRaises(ValueError):
            validate_manifest(self.manifest)

    def test_threads_old_and_new_numeric_ids_distinct(self):
        data=next(x for x in self.manifest['destinations'] if x['brand']=='japanese_express' and x['platform']=='threads')
        self.assertEqual(data['account_id'],'17841413573916402')
        self.assertEqual(data['legacy_account_id'],'29215504688106894')
        self.assertNotEqual(data['account_id'],data['legacy_account_id'])

    def test_owner_claim_does_not_become_routable_handle(self):
        data=next(x for x in self.manifest['destinations'] if x['brand']=='japanese_express' and x['platform']=='instagram')
        self.assertEqual(data['claimed_handle'],'japanese_express365')
        self.assertIsNone(data['handle'])
        self.assertIsNone(data['account_id'])
        self.assertEqual(next(x for x in make_plan(self.manifest,sample('japanese_express'),[])['destinations'] if x['platform']=='instagram')['status'],'BLOCKED_EXACT_IDENTITY')

    def test_threads_and_instagram_separate_variants(self):
        self.packet['variants']['threads']['caption']='one line'
        with self.assertRaises(ValueError):
            validate_source(self.packet)

if __name__=='__main__':
    unittest.main()
