"""Request one successor only when a completed bounded floor batch left due work."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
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


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True)
    args=parser.parse_args()
    reports=[json.loads(path.read_text(encoding='utf-8')) for path in args.input.rglob('daily-publication-floor-*.json')]
    due=backlog(reports,datetime.now(KST))
    result={'due_platforms':sorted(due),'successor_run_id':None,'publication_claimed':False}
    if due:
        platform=next(iter(due)) if len(due)==1 else ''
        api=GitHub(os.environ['GITHUB_REPOSITORY'],os.environ['GH_DISPATCH_TOKEN'])
        result['successor_run_id']=api.dispatch('daily-publication-floor.yml',{'platform':platform})
    out=Path('artifacts/daily-floor-continuation.json');out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
