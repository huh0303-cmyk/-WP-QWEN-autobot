"""Reconcile each site's public daily minimum before claiming a bounded worker.

Public pages, not dispatch responses, satisfy the daily target. Claims are
durable GitHub content records written before dispatch; uncertain outcomes are
never blindly replayed. One site's error cannot stop the rest of the network.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import io
import json
import os
import hashlib
import random
import socket
from pathlib import Path
import sys
import uuid
import zipfile

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publication_health_audit import check
from automation_hub.public_verifier import verify_publication

KST = timezone(timedelta(hours=9))

def force_ipv4_dns():
    """Avoid GitHub runner AAAA routes that cannot reach the WordPress fleet."""
    original = socket.getaddrinfo
    def ipv4_only(host, port, family=0, type=0, proto=0, flags=0):
        rows = original(host, port, socket.AF_INET, type, proto, flags)
        if not rows:
            raise OSError(f"no IPv4 address for {host}")
        return rows
    socket.getaddrinfo = ipv4_only


def sites_for(platform):
    sites = json.loads((ROOT/'config/automation_hub_sites.json').read_text(encoding='utf-8'))['sites']
    if platform == 'newsroom':
        return [dict(s, platform='newsroom') for s in sites if s['platform']=='wordpress' and s.get('enabled', True) and s.get('content_type') in {'news_ko','news_en'}]
    selected = [s for s in sites if s['platform'] == platform and s.get('enabled', True)
                and (platform != 'wordpress' or s.get('content_type') == 'blog')]
    if platform == 'blogger':
        profiles = json.loads((ROOT/'config/content_engine_profiles.json').read_text(encoding='utf-8'))['profiles']
        by_url = {
            p['blogspot']['url'].rstrip('/').lower(): p['site_key']
            for p in profiles if p.get('blogspot', {}).get('ready_for_automation')
        }
        selected = [dict(site, site_key=by_url.get(site['url'].rstrip('/').lower(), '')) for site in selected]
        missing = [site['site_id'] for site in selected if not site['site_key']]
        if missing:
            raise RuntimeError('Blogger site_key mapping missing: ' + ', '.join(missing))
    return selected


def public_status(site, now):
    # WordPress fleet: prefer the same authenticated REST channel as publishing,
    # but fall back to the public REST inventory when the site allows it.
    # A read-only inventory failure must not suppress a due publication when
    # the public WordPress endpoint is healthy.
    if site.get('platform') == 'wordpress':
        base = site['url'].rstrip('/') + '/wp-json/wp/v2/posts'
        secret = os.getenv(site.get('secret_name', ''), '').strip()
        user = os.getenv('WP_USER', 'huh0303@gmail.com')
        params = {
            'status': 'publish', 'per_page': 1, 'orderby': 'date',
            'order': 'desc', '_fields': 'id,link,date_gmt,title'
        }
        result = None
        last_error = 'wordpress_inventory_failed'
        attempts = []
        if secret:
            attempts.append(('authenticated', {'auth': (user, secret)}))
        attempts.append(('public', {}))
        for source, kwargs in attempts:
            try:
                response = requests.get(
                    base,
                    headers={'User-Agent': 'Korea365-Control/1.1'},
                    params=params,
                    timeout=15,
                    **kwargs,
                )
                response.raise_for_status()
                posts = response.json()
                if not isinstance(posts, list):
                    raise ValueError('invalid WordPress post inventory')
                result = {
                    'status': 'public_post_found' if posts else 'no_public_post_in_response',
                    'latest_url': posts[0].get('link','') if posts else '',
                    'latest_published': (posts[0].get('date_gmt','') + 'Z') if posts and posts[0].get('date_gmt') else None,
                    'latest_title': ((posts[0].get('title') or {}).get('rendered','')) if posts else '',
                    'inventory_source': source,
                }
                break
            except (requests.RequestException, ValueError, TypeError) as exc:
                last_error = f'{source}_inventory_failed:{type(exc).__name__}'
        if result is None:
            return {'status': 'READ_ERROR', 'reason': last_error}
    else:
        result = check(site)
        if result['status'] not in {'public_post_found', 'no_public_post_in_response'}:
            return {'status': 'READ_ERROR', 'reason': result['status']}
    raw = result.get('latest_published')
    try:
        published = datetime.fromisoformat(raw.replace('Z', '+00:00')) if raw else None
        today = published and published.astimezone(KST).date() == now.date() and published <= now
    except (ValueError, TypeError):
        return {'status': 'READ_ERROR', 'reason': 'invalid_publication_date'}
    if today:
        if not result.get('latest_title'):
            return {'status': 'READ_ERROR', 'reason': 'missing_public_title'}
        verified = verify_publication(result['latest_url'], result['latest_title'], site_url=site['url'], attempts=1, timeout=12)
        if not verified.ok:
            return {'status': 'READ_ERROR', 'reason': verified.error_code}
        return {'status': 'PUBLISHED', 'url': verified.final_url, 'published_at': raw}
    if site.get('platform') == 'wordpress':
        queued = queued_today(site, now)
        if queued:
            return queued
    return {'status': 'DUE'}


def queued_today(site, now):
    """Weekly queue (config/wordpress/wp_weekly_queue_qc.json): a post already scheduled
    (or, in pending mode, awaiting owner review) for today means the floor must not
    write a second one.

    A scheduled post whose time passed without WordPress publishing it (WP-Cron missed
    schedule) is published as already approved. Any read failure returns None so the
    floor keeps its existing behaviour instead of silently skipping a day.
    """
    try:
        sys.path.insert(0, str(ROOT / 'scripts' / 'wordpress'))
        import wp_client
        policy = wp_client.load_policy()
        cfg = policy.get('queue', {})
        if not cfg.get('enabled'):
            return None
        mode = wp_client.site_mode(policy, site['site_id'])
        client = wp_client.WP(site)
        if not client.has_auth:
            return None
        start, end = wp_client.kst_day_bounds(now.date())
        posts = client.queued_between(start, end, wp_client.filling_statuses(mode))
    except Exception as exc:  # inventory problems must not block the floor
        print(f"weekly-queue check skipped for {site.get('site_id')}: {type(exc).__name__}")
        return None
    if not posts:
        return None
    post = sorted(posts, key=lambda p: p.get('date_gmt') or '')[0]
    when = wp_client.parse_gmt(post.get('date_gmt'))
    grace = timedelta(minutes=int(cfg.get('missed_schedule_grace_minutes', 20)))
    row = {'status': 'QUEUED', 'post_id': post.get('id'), 'queue_status': post.get('status'),
           'scheduled_kst': when.astimezone(KST).strftime('%H:%M') if when else None, 'mode': mode}
    if post.get('status') == 'future' and when and when + grace <= now:
        try:
            done = client.publish_missed(post)
            row.update(queue_status='missed_schedule_published', url=done.get('link'))
        except Exception as exc:
            row.update(queue_status='missed_schedule_publish_failed', error_type=type(exc).__name__)
    return row

# --- Randomized per-site daily publication slots ------------------------------
# One post per site per KST day. Slots are deterministic for (day, site) so every
# hourly/sub-hourly run agrees, evenly spread (>= ~30 min apart across the fleet),
# never on an exact hour or a 5-minute multiple, and different on every day.
# After SLOT_END the slot gate is lifted so a missed site is still filled the same day.
SLOT_START_MIN = 6 * 60          # 06:00 KST
SLOT_END_MIN = 22 * 60 + 30      # 22:30 KST (catch-up: no gate after this)
SLOT_JITTER_MIN = 5.0


def daily_slots(site_ids, day, namespace='wordpress'):
    """Return {site_id: aware datetime} for one KST day."""
    ids = sorted(site_ids)
    if not ids:
        return {}
    rng = random.Random(f'{namespace}-daily-slots:' + day.isoformat())
    order = ids[:]
    rng.shuffle(order)
    if len(order) == 1:
        minute = rng.randint(SLOT_START_MIN, SLOT_END_MIN - 1)
        if minute % 60 == 0 or minute % 5 == 0:
            minute += 1 if (minute + 1) % 5 else 2
        return {order[0]: datetime(day.year, day.month, day.day, tzinfo=KST) + timedelta(minutes=minute)}
    step = (SLOT_END_MIN - SLOT_START_MIN) / len(order)
    slots = {}
    for index, sid in enumerate(order):
        minute = SLOT_START_MIN + (index + 0.5) * step + rng.uniform(-SLOT_JITTER_MIN, SLOT_JITTER_MIN)
        minute = int(round(minute))
        if minute % 60 == 0 or minute % 5 == 0:
            minute += 1 if (minute + 1) % 5 else 2   # land on a non-multiple-of-5 minute
        slots[sid] = datetime(day.year, day.month, day.day, tzinfo=KST) + timedelta(minutes=minute)
    return slots


def slot_open(slot, now):
    """True once the site's slot has arrived, or once the catch-up window starts."""
    catch_up = datetime(now.year, now.month, now.day, tzinfo=KST) + timedelta(minutes=SLOT_END_MIN)
    return now >= slot or now >= catch_up


class GitHub:
    def __init__(self, repo, token):
        self.base = 'https://api.github.com/repos/' + repo
        self.session = requests.Session()
        self.session.headers.update({'Authorization': 'Bearer '+token, 'Accept': 'application/vnd.github+json',
                                     'X-GitHub-Api-Version': '2026-03-10'})

    def request(self, method, path, **kwargs):
        return self.session.request(method, self.base+'/'+path, timeout=25, **kwargs)

    def load(self, site_id):
        r = self.request('GET', 'contents/data/daily-publication/'+site_id+'.json')
        if r.status_code == 404:
            return {}, None
        r.raise_for_status()
        item = r.json()
        return json.loads(base64.b64decode(item['content'])), item['sha']

    def save(self, site_id, state, sha):
        body = {'message': 'Daily publication receipt '+site_id+' [skip ci]', 'branch': 'main',
                'content': base64.b64encode(json.dumps(state, ensure_ascii=False).encode()).decode()}
        if sha:
            body['sha'] = sha
        r = self.request('PUT', 'contents/data/daily-publication/'+site_id+'.json', json=body)
        r.raise_for_status()  # conflicting claims cannot dispatch
        return r.json()['content']['sha']

    def run(self, run_id):
        r = self.request('GET', 'actions/runs/'+str(int(run_id)))
        r.raise_for_status()
        result = r.json()
        if result.get('status') == 'completed' and result.get('conclusion') == 'success':
            # A successful selector/summary must not hide a failed publisher.
            jobs = self.request('GET', f'actions/runs/{int(run_id)}/jobs?per_page=100')
            jobs.raise_for_status()
            failed = {'failure', 'cancelled', 'timed_out', 'startup_failure'}
            if any(job.get('conclusion') in failed for job in jobs.json().get('jobs', [])):
                result = dict(result, conclusion='failure', reported_run_conclusion='success',
                              reconciliation_reason='publisher_job_failed')
        return result

    def handoff(self, run_id, site_id):
        r = self.request('GET', f'actions/runs/{int(run_id)}/artifacts')
        r.raise_for_status()
        artifact = next((a for a in r.json()['artifacts'] if a['name'] == f'control-handoff-{run_id}' and not a['expired']), None)
        if not artifact:
            return None
        r = self.request('GET', f'actions/artifacts/{artifact["id"]}/zip')
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
            item = next((x for x in archive.infolist() if x.filename.endswith('control-handoff.json') and x.file_size < 100_000), None)
            if not item:
                return None
            data = json.loads(archive.read(item))
        if str(data.get('parent_run_id')) != str(run_id) or data.get('site_id') != site_id:
            raise ValueError('Mismatched publication handoff')
        return data

    def dispatch(self, workflow, inputs):
        r = self.request('POST', 'actions/workflows/'+workflow+'/dispatches',
                         json={'ref': 'main', 'return_run_details': True, 'inputs': inputs})
        r.raise_for_status()
        data = r.json()
        if not isinstance(data.get('workflow_run_id'), int):
            raise ValueError('Dispatch accepted without exact run receipt')
        return data['workflow_run_id']


def worker(site, attempt, claim_id, state):
    if site['platform'] == 'newsroom':
        return 'newsrooms-daily-publisher.yml', {'newsroom': 'koreanews365' if site['url'].rstrip('/')=='https://koreanews365.com' else 'theseouljournal'}
    if site['platform'] == 'wordpress':
        return 'daily-network-publish.yml', {'target_site_url': site['url'], 'room_id': claim_id,
                                            'publication_approved': 'true', 'force_keyword': ''}
    return 'blogger-single-publish.yml', {
        'site_key': site['site_key'], 'schedule_at': '', 'publication_approved': 'true',
        'image_policy': 'auto_free', 'random_seed': claim_id,
    }


def reconcile(site, public, api, now, allow_dispatch, max_attempts=2):
    sid = site['site_id']
    row = {'site_id': sid, 'url': site['url'], **public}
    if public['status'] == 'READ_ERROR':
        return row, False
    state, sha = api.load(sid)
    day = now.date().isoformat()

    # A previous calendar day's orphaned claim must never block today's
    # required publication. If it has a real run that is still active, keep
    # waiting for that run; otherwise start today's state cleanly.
    if state.get('day') and state.get('day') != day:
        old_run_id = state.get('child_run_id') or state.get('run_id')
        if old_run_id:
            try:
                old_run = api.run(old_run_id)
            except (requests.RequestException, ValueError, KeyError):
                old_run = {'status': 'completed'}
            if old_run.get('status') != 'completed':
                return {**row, 'status': 'RUNNING_PREVIOUS_DAY', 'run_id': old_run_id}, False
        state = {}

    # A same-day CLAIMED record without a run id can be left behind when a
    # dispatch is rejected before GitHub assigns a run. After a short grace
    # period, allow the bounded retry instead of blocking the site all day.
    if state.get('status') in {'CLAIMED', 'DISPATCH_UNCERTAIN'} and not (state.get('child_run_id') or state.get('run_id')):
        try:
            claimed = datetime.fromisoformat(str(state.get('claimed_at') or '').replace('Z', '+00:00'))
            if claimed.tzinfo is None:
                claimed = claimed.replace(tzinfo=KST)
            if now - claimed.astimezone(KST) >= timedelta(minutes=5):
                state['status'] = 'FAILED'
        except (ValueError, TypeError):
            state['status'] = 'FAILED'

    if public['status'] == 'PUBLISHED':
        updated = {'day': day, 'status': 'PUBLISHED', 'public_url': public['url'], 'published_at': public['published_at']}
        if state != updated:
            api.save(sid, updated, sha)
        return row, False
    if state.get('status') in {'CLAIMED', 'DISPATCHED', 'AWAITING_PUBLIC', 'DISPATCH_UNCERTAIN'}:
        run_id = state.get('child_run_id') or state.get('run_id')
        if not run_id:
            return {**row, 'status': 'DISPATCH_UNCERTAIN'}, False
        run = api.run(run_id)
        if run['status'] != 'completed':
            return {**row, 'status': 'RUNNING', 'run_id': run_id}, False
        if run.get('conclusion') == 'success':
            # Success may mean a draft or delayed verification. Do not create another article.
            completed = datetime.fromisoformat(run['updated_at'].replace('Z', '+00:00')).astimezone(KST)
            if completed.date() == now.date():
                return {**row, 'status': 'AWAITING_PUBLIC', 'run_id': run_id}, False
            state = {'day': day, 'attempts': 0, 'status': 'NEW_DAY'}
        elif run.get('conclusion') not in {'failure', 'cancelled', 'timed_out', 'startup_failure'}:
            return {**row, 'status': 'RUN_UNCONFIRMED', 'run_id': run_id}, False
        state['status'] = 'FAILED'
    attempts = int(state.get('attempts', 0)) if state.get('day') == day else 0
    if attempts >= max_attempts:
        return {**row, 'status': 'REPAIR_REQUIRED', 'attempts': attempts}, False
    if not allow_dispatch:
        return row, False
    if site['platform'] in {'wordpress','newsroom'} and not os.getenv(site.get('secret_name', ''), '').strip():
        return {**row, 'status': 'CREDENTIAL_REQUIRED'}, False
    claim = 'daily-'+day+'-'+sid+'-'+uuid.uuid4().hex[:8]
    workflow, inputs = worker(site, attempts+1, claim, state)
    state = {'day': day, 'status': 'CLAIMED', 'attempts': attempts+1, 'claim': claim,
             'claimed_at': now.isoformat(), 'run_id': None, 'child_run_id': None,
             'child_job_id': state.get('child_job_id'), 'workflow': workflow}
    sha = api.save(sid, state, sha)
    try:
        run_id = api.dispatch(workflow, inputs)
    except (requests.RequestException, ValueError):
        # Keep the pre-dispatch claim; an accepted request may have lost its response.
        return {**row, 'status': 'DISPATCH_UNCERTAIN', 'claim': claim}, True
    state.update(status='DISPATCHED', run_id=run_id)
    try:
        api.save(sid, state, sha)
    except requests.RequestException:
        return {**row, 'status': 'DISPATCH_UNCERTAIN', 'run_id': run_id, 'claim': claim}, True
    return {**row, 'status': 'DISPATCHED', 'run_id': run_id, 'attempts': attempts+1}, True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--platform', choices=['wordpress', 'blogger', 'newsroom'], required=True)
    parser.add_argument('--max-dispatch', type=int, default=4)
    args = parser.parse_args()
    force_ipv4_dns()
    now = datetime.now(KST)
    sites = sites_for(args.platform)
    api = GitHub(os.environ['GITHUB_REPOSITORY'], os.environ['GH_DISPATCH_TOKEN'])
    with ThreadPoolExecutor(max_workers=8) as pool:
        public = list(pool.map(lambda site: public_status(site, now), sites))
    pairs = list(zip(sites, public))
    # Every platform gets independent per-site random slots. Public inventory is
    # checked first, so an earlier publisher is satisfied instead of duplicated.
    slots = daily_slots([site['site_id'] for site in sites], now.date(), args.platform)
    pairs.sort(key=lambda pair: slots[pair[0]['site_id']])
    rows, dispatched = [], 0
    for site, result in pairs:
        try:
            gate = slot_open(slots[site['site_id']], now) if slots else True
            if result.get('status') == 'QUEUED':
                # Weekly queue already holds today's post; never generate a second one.
                row, used = {'site_id': site['site_id'], 'url': site['url'], **result}, False
            else:
                row, used = reconcile(site, result, api, now, gate and dispatched < args.max_dispatch)
            if slots:
                row['slot_kst'] = slots[site['site_id']].strftime('%H:%M')
            dispatched += int(used)
        except (requests.RequestException, ValueError, KeyError) as exc:
            row = {'site_id': site['site_id'], 'url': site['url'], 'status': 'RECONCILIATION_ERROR', 'error_type': type(exc).__name__}
        rows.append(row)
    report = {'day_kst': now.date().isoformat(), 'platform': args.platform, 'target': len(sites),
              'public_verified': sum(r['status']=='PUBLISHED' for r in rows), 'dispatched': dispatched, 'sites': rows}
    Path('artifacts').mkdir(exist_ok=True)
    Path(f'artifacts/daily-publication-floor-{args.platform}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    main()
