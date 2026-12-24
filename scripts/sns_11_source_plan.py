#!/usr/bin/env python3
"""Network-free, one-source/5-platform review packet. Never dispatch a publisher."""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'config/sns_11_brand_manifest.json'
PLATFORMS = ('facebook', 'instagram', 'threads', 'tiktok', 'x')
BRANDS = ('seoul_topik', 'english_express', 'japanese_express', 'chinese_express',
          'k_health365', 'k_beauty365', 'k_life365', 'k_trip365',
          'global_pick365', 'k_drama365', 'seoul_journal')
LEGACY_RECEIPTS = ('meta_12_publishing_receipts.json',
                   'threads_6_publishing_receipts.json', 'facebook_daily_receipts.json',
                   'sns_native_publication_receipts.json')
FORMAT = {
    'facebook': {'reel', 'image', 'text'},
    'instagram': {'reel', 'carousel', 'image'},
    'threads': {'text', 'image', 'carousel'},
    'tiktok': {'video'},
    'x': {'text', 'image', 'video'},
}
MAX_CAPTION = {'facebook': 2000, 'instagram': 2200, 'threads': 180, 'tiktok': 150, 'x': 280}
RECONCILE = {'ATTEMPT_RESERVED', 'NEEDS_RECONCILIATION', 'INIT_RESERVED',
             'INITIALIZED', 'PROCESSING', 'SCHEDULED', 'DISPATCHED', 'RUNNING',
             'QUEUED', 'UPLOADED', 'PRIVATE', 'DRAFT'}
HEX = re.compile(r'^[a-f0-9]{64}$')
SAFE_KEY = re.compile(r'^[A-Za-z0-9_.:-]{1,128}$')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def key(brand, platform, source_id):
    return sha256(json.dumps([brand, platform, source_id], separators=(',', ':')).encode()).hexdigest()


def validate_manifest(manifest):
    if manifest.get('metricool_allowed') is not False or manifest.get('paid_allowed') is not False or manifest.get('native_only') is not True:
        raise ValueError('Only no-paid native preparation is allowed')
    brands = [x['key'] for x in manifest['brands']]
    if brands != list(BRANDS) or manifest['platforms'] != list(PLATFORMS):
        raise ValueError('Brand/platform scope changed')
    expected = {(b,p) for b in BRANDS for p in PLATFORMS}
    rows = manifest['destinations']
    pairs = [(x['brand'], x['platform']) for x in rows]
    if set(pairs) != expected or len(pairs) != len(expected):
        raise ValueError('Exactly 55 unique destination slots required')
    handles, ids = set(), set()
    for row in rows:
        p = row['platform']
        h, i = row.get('handle'), row.get('account_id')
        if h:
            if not isinstance(h, str) or not re.fullmatch(r'[a-zA-Z0-9_.]+', h):
                raise ValueError('Unsafe handle')
            if (p,h.casefold()) in handles:
                raise ValueError('Handle would route to two brands')
            handles.add((p,h.casefold()))
        if i:
            if not isinstance(i,str) or not i.isdigit() or (p,i) in ids:
                raise ValueError('Account id malformed or assigned to two brands')
            ids.add((p,i))
        if row.get('identity') in {'UNKNOWN','OWNER_REPORTED_NOT_VERIFIED','OWNER_REPORTED_MISSING',
                                     'OWNER_REPORTED_AMBIGUOUS','OWNER_PROFILE_ROLE_UNCONFIRMED'} and (h or i):
            raise ValueError('Unverified slot cannot contain routable identity')
        if row.get('identity') == 'OWNER_HANDLE_MISMATCH_BLOCKED' and h:
            raise ValueError('Wrong-brand handle cannot be routable')
        if row.get('id_kind') == 'META_MANAGED_PAGE_ID' and row.get('identity') != 'OWNER_META_PROFILE_ID_ONLY':
            raise ValueError('Page-center ID is not proof of Graph API ID/write scope')
        if row.get('legacy_adapter') and 'metricool' in row['legacy_adapter'].casefold():
            raise ValueError('Metricool adapter forbidden')
    return {b: [x for x in rows if x['brand']==b] for b in brands}


def is_https(url):
    if not isinstance(url, str):
        return False
    p = urlsplit(url)
    return bool(p.scheme == 'https' and p.hostname and not p.username and not p.password)


def validate_source(packet):
    b = packet.get('brand')
    if b not in BRANDS:
        raise ValueError('Unknown source brand')
    source_id = packet.get('source_id')
    if not isinstance(source_id,str) or not SAFE_KEY.fullmatch(source_id):
        raise ValueError('Required immutable source_id')
    if not HEX.fullmatch(str(packet.get('asset_sha256',''))):
        raise ValueError('Required original asset SHA-256')
    stamp = packet.get('date_kst')
    if date.fromisoformat(str(stamp)).isoformat() != stamp:
        raise ValueError('Invalid KST schedule date')
    if packet.get('editorial_approved') is not True or packet.get('rights_cleared') is not True:
        raise ValueError('Editorial approval and rights clearance required')
    if b in {'k_health365','seoul_journal'} and not (packet.get('sources') and all(is_https(s) for s in packet['sources'])):
        raise ValueError('Health/current affairs requires reviewed source links')
    variants = packet.get('variants')
    if not isinstance(variants, dict) or set(variants) != set(PLATFORMS):
        raise ValueError('One reviewed native variant required per platform')
    for p, variant in variants.items():
        if variant.get('brand') != b or variant.get('source_id') != source_id:
            raise ValueError('Cross-brand/source variant rejected')
        f = variant.get('format')
        cap = variant.get('caption')
        if f not in FORMAT[p] or not isinstance(cap, str) or not cap.strip() or len(cap) > MAX_CAPTION[p]:
            raise ValueError('Native format/caption invalid: '+p)
        media = variant.get('media')
        if f != 'text':
            if not isinstance(media, list) or not media or any(not is_https(x) for x in media):
                raise ValueError('Review media must use HTTPS: '+p)
            if f == 'carousel' and len(media) < 2:
                raise ValueError('Carousel needs multiple reviewed cards')
            if not isinstance(variant.get('variant_sha256'), str) or not HEX.fullmatch(variant['variant_sha256']):
                raise ValueError('Review variant digest required: '+p)
        if p == 'threads' and not 2 <= len([x for x in cap.splitlines() if x.strip()]) <= 4:
            raise ValueError('Threads requires 2–4 short lines')
        if packet.get('affiliate') and variant.get('affiliate_disclosure') is not True:
            raise ValueError('Affiliate disclosure missing: '+p)
    return b


def existing_receipt(receipts, destination, packet):
    b,p = destination['brand'],destination['platform']
    for rec in receipts:
        rec_p = str(rec.get('platform','')).lower()
        if rec_p != p:
            continue
        # Exact brand only; legacy logical keys are not permitted for another brand.
        exact_legacy = destination.get('legacy_key')
        # Legacy Facebook receipts use page_key, Meta receipts account_key.
        rec_legacy = rec.get('page_key') if p == 'facebook' else rec.get('account_key')
        h = str(rec.get('expected_handle') or rec.get('target_handle') or '').lstrip('@').lower()
        identity_match = ((rec.get('brand') == b) or
                          (bool(exact_legacy) and rec_legacy == exact_legacy) or
                          (bool(destination.get('account_id')) and rec.get('account_id') == destination['account_id']) or
                          (bool(destination.get('handle')) and h == destination['handle'].lower()))
        if not identity_match:
            continue
        if rec.get('status') == 'PREVIEW':
            continue
        matches_source = (rec.get('source_id') == packet['source_id'] or
                          rec.get('asset_sha256') == packet['asset_sha256'])
        rec_day = str(rec.get('at_kst') or rec.get('published_at_kst') or rec.get('date_kst') or '')[:10]
        # Legacy schedules own the day's content; no extra dispatch during coexistence.
        if not (matches_source or rec_day == packet['date_kst']):
            continue
        status = rec.get('status', '')
        if status == 'PUBLISHED' and is_https(rec.get('public_url')):
            return 'SKIP_EXISTING_PUBLICATION'
        # Every uncertain/unknown reservation is blocked, not retried.
        return 'BLOCKED_RECONCILE_EXISTING'
    return None


def make_plan(manifest, packet, receipts):
    registry = validate_manifest(manifest)
    b = validate_source(packet)
    destinations = []
    for row in registry[b]:
        p = row['platform']
        existing = existing_receipt(receipts, row, packet)
        if row['identity'] in {'OWNER_HANDLE_MISMATCH_BLOCKED','OWNER_PROFILE_ROLE_UNCONFIRMED'}:
            status = 'BLOCKED_HANDLE_NORMALIZATION'
        elif existing:
            status = existing
        elif row['identity'] == 'OWNER_META_PROFILE_ID_ONLY':
            status = 'BLOCKED_NATIVE_API_ID_OR_AUTH'
        elif not row.get('handle') and not row.get('account_id'):
            status = 'BLOCKED_EXACT_IDENTITY'
        elif not row.get('account_id') or row['identity'] not in {'OWNER_LOCKED_API_HISTORY','HISTORICAL_PAGE_ID'}:
            status = 'BLOCKED_FIXED_ID_AND_AUTH'
        elif row['adapter_status'] not in {'LEGACY_SCHEDULE_ONLY','LEGACY_MANUAL_DRAFT_ONLY','LEGACY_MANUAL_REVIEW_ONLY'}:
            status = 'BLOCKED_NATIVE_ADAPTER'
        else:
            status = 'REVIEW_PACKET_ONLY_NEEDS_LIVE_AUTH_AND_ADAPTER_INPUT'
        destinations.append(dict(brand=b,platform=p,handle=row.get('handle'),account_id=row.get('account_id'),id_kind=row.get('id_kind'),
                     claimed_handle=row.get('claimed_handle'),observed_handle=row.get('observed_handle'),
                     legacy_account_id=row.get('legacy_account_id'),
                     adapter=row.get('legacy_adapter'),adapter_status=row['adapter_status'],legacy_key=row.get('legacy_key'),
                     source_id=packet['source_id'],asset_sha256=packet['asset_sha256'],
                     receipt_key=key(b,p,packet['source_id']),date_kst=packet['date_kst'],
                     status=status,variant=packet['variants'][p],publication_attempted=False))
    return {'mode':'PLAN_ONLY','brand':b,'source_id':packet['source_id'],
            'native_only':True,'paid_calls':0,'publication_attempted':False,
            'dispatch_enabled':False,'destinations':destinations}


def load_receipts(root):
    out=[]
    for fname in LEGACY_RECEIPTS:
        path=root/'data'/fname
        if not path.is_file():
            # Absence is not proof that the legacy job never ran; no live dispatch in this planner.
            continue
        data=read_json(path)
        if not isinstance(data,dict) or any(not isinstance(x,dict) for x in data.values()):
            raise ValueError('Invalid receipt ledger: '+fname)
        for slot_id, row in data.items():
            row=dict(row)
            if not row.get('date_kst') and re.match(r'^\d{4}-\d{2}-\d{2}:',slot_id):
                row['date_kst']=slot_id[:10]
            if not row.get('platform') and fname=='facebook_daily_receipts.json':
                row['platform']='facebook'
            if not row.get('platform') and fname=='threads_6_publishing_receipts.json':
                row['platform']='threads'
            out.append(row)
    return out


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--manifest',type=Path,default=MANIFEST)
    ap.add_argument('--source',type=Path)
    ap.add_argument('--receipts-root',type=Path,default=ROOT)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args(argv)
    manifest=read_json(args.manifest)
    registry=validate_manifest(manifest)
    if args.source:
        result=make_plan(manifest,read_json(args.source),load_receipts(args.receipts_root))
    else:
        total=sum(manifest['owner_reported_open_counts'].values())
        result={'mode':'INVENTORY_ONLY','brand_count':len(registry),'destination_slots':len(BRANDS)*len(PLATFORMS),
                'owner_reported_open_counts':manifest['owner_reported_open_counts'],
                'owner_reported_open_total':total,'owner_reported_gap':55-total,
                'fixed_account_id_rows':sum(bool(x.get('account_id')) for x in manifest['destinations']),
                'official_meta_profile_id_rows':sum(str(x.get('id_kind','')).startswith('META_') and bool(x.get('account_id')) for x in manifest['destinations']),
                'unassigned_observed_profile_ids':sum(bool(x.get('observed_profile_id')) and not x.get('account_id') for x in manifest['destinations']),
                'owner_claimed_handle_only_rows':sum(bool(x.get('claimed_handle')) and not x.get('handle') for x in manifest['destinations']),
                'handle_mismatch_or_unconfirmed_role_rows':sum(x.get('identity') in {'OWNER_HANDLE_MISMATCH_BLOCKED','OWNER_PROFILE_ROLE_UNCONFIRMED'} for x in manifest['destinations']),
                'known_handle_rows':sum(bool(x.get('handle')) for x in manifest['destinations']),
                'verified_current_write_count':0,'publication_attempted':False,'dispatch_enabled':False,'paid_calls':0}
    rendered=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(rendered,encoding='utf-8')
    print(rendered,end='')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
