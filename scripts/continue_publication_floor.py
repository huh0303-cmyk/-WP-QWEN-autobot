"""Request one successor only when a completed bounded floor batch left due work."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import time
from datetime import timedelta
sys.path.insert(0, str(Path(__file__).resolve().parent))
from daily_publication_floor import GitHub, KST


def backlog(reports, now):
    due=set()
    for report in reports:
        platform=report.get('platform')
        if report.get('day_kst')!=now.date().isoformat() or platform not in {'wordpress','blogger'}:continue
        # A successful dispatch must have advanced this batch; otherwise stop.
        # This avoids a loop when all due sites are blocked/read errors/conflicts.
        if int(report.get('dispatched',0))<1:continue
        for row in report.get('sites',[]):
            if row.get('status')!='DUE':continue
            try:
                hh,mm=map(int,row['slot_kst'].split(':'))
                if not(0<=hh<=23 and 0<=mm<=59):continue
            except (KeyError,ValueError,TypeError):continue
            if (hh,mm)<=(now.hour,now.minute):due.add(platform)
    return due


# 2026-12-12: GitHub drops most cron ticks of this repo (the floor's 34 daily
# ticks produced only ~2-3 runs a day, all before 07:00 KST), so sites whose
# random slot came later were never dispatched and whole days went unpublished.
# When nothing is due right now, this job now waits for the next slot itself
# (bounded below GitHub's 6 h job limit) and then requests one successor run,
# so the chain no longer depends on cron. Public repo: runner time is free.
MAX_WAIT_SECONDS = int(os.getenv('FLOOR_MAX_WAIT_SECONDS', str(330 * 60)))
NEXT_DAY_START = (6, 10)  # KST; first floor pass of a new day
RETRY_STATUSES = {'READ_ERROR', 'RECONCILIATION_ERROR', 'DISPATCHED', 'RUNNING', 'AWAITING_PUBLIC', 'CLAIMED'}


def next_wake(reports, now):
    """Earliest future slot of a still-DUE site today, else tomorrow's start."""
    future = []
    for report in reports:
        if report.get('day_kst') != now.date().isoformat():
            continue
        for row in report.get('sites', []):
            if row.get('status') != 'DUE':
                continue
            try:
                hh, mm = map(int, row['slot_kst'].split(':'))
                slot = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            except (KeyError, ValueError, TypeError):
                continue
            if slot > now:
                future.append(slot)
    # 2026-12-20: a site whose public read failed or that is still waiting for a retry
    # is not finished; look again in ~20 minutes instead of sleeping until tomorrow.
    retry = any(r.get('status') in RETRY_STATUSES for rep in reports if rep.get('day_kst') == now.date().isoformat()
                for r in rep.get('sites', []))
    if retry:
        future.append(now + timedelta(minutes=19))
    if future:
        return min(future) + timedelta(minutes=1)
    tomorrow = (now + timedelta(days=1)).replace(hour=NEXT_DAY_START[0], minute=NEXT_DAY_START[1], second=0, microsecond=0)
    return tomorrow


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True)
    args=parser.parse_args()
    reports=[json.loads(path.read_text(encoding='utf-8')) for path in args.input.rglob('daily-publication-floor-*.json')]
    due=backlog(reports,datetime.now(KST))
    result={'due_platforms':sorted(due),'successor_run_id':None,'publication_claimed':False}
    api=GitHub(os.environ['GITHUB_REPOSITORY'],os.environ['GH_DISPATCH_TOKEN'])
    if due:
        # 2026-12-12 owner: never fire the backlog all at once. Space each
        # catch-up publication by a random 9-23 minutes so days never look alike.
        import random
        gap=random.randint(9*60, 23*60)
        result['spread_wait_seconds']=gap
        print(json.dumps({'spread_wait_seconds': gap}), flush=True)
        time.sleep(gap)
        # 2026-12-20: always run both platforms. Passing 'wordpress' alone skipped the
        # Blogger job for the rest of 12-19 (kfinance365, theseouljournal got no post).
        result['successor_run_id']=api.dispatch('daily-publication-floor.yml',{'platform':''})
    elif os.getenv('FLOOR_SELF_SCHEDULE', 'true').lower() == 'true':
        now=datetime.now(KST)
        wake=next_wake(reports, now)
        wait=max(0, min(MAX_WAIT_SECONDS, int((wake-now).total_seconds())))
        result['waited_seconds']=wait
        result['wake_target_kst']=wake.isoformat()
        print(json.dumps({'self_schedule_wait_seconds': wait, 'wake_target_kst': wake.isoformat()}), flush=True)
        time.sleep(wait)
        result['successor_run_id']=api.dispatch('daily-publication-floor.yml',{'platform':''})
    out=Path('artifacts/daily-floor-continuation.json');out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
