"""Build only the exact, visually reviewed 2026-12-05 repair set."""
import datetime as dt,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def instant(text):
    value=dt.datetime.fromisoformat(text.replace('Z','+00:00'))
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
def main():
    audit=json.loads((ROOT/'reports/title-image-audit-20261205.json').read_text(encoding='utf-8'))
    all_replace={0,3,4,5,6,8}
    targets=[]
    for index,group in enumerate(audit['images']['duplicate_groups']):
        posts=sorted(group['posts'],key=lambda p:instant(p['date']))
        for post in (posts if index in all_replace else posts[1:]):
            targets.append(dict(post,group=index,reason='broken placeholder card' if index==0 else ('irrelevant/geographically misleading stock image plus duplicate reuse' if index in all_replace else 'visually confirmed duplicate photo reuse')))
    queries={
      'wp_khealth365:16691':('senior walking park','Older adults walking outdoors'),
      'wp_khealth365:16693':('ginseng root','Ginseng roots displayed on a surface'),
      'wp_kfinance365:5017':('stock market financial screen','Financial market data on a computer screen'),
      'wp_ktech365:5760':('computer semiconductor circuit board','Components on an electronic circuit board'),
      'wp_koreanews:675438':('content creator desk camera','Camera equipment at a content creator workspace'),
      'wp_krealestate:1423':('Seoul apartment buildings','Apartment buildings in an urban residential district'),
      'wp_kskin365:4421':('skincare serum dropper bottle','A skincare serum bottle with a dropper'),
      'wp_medicaltour:2812':('doctor patient consultation','A doctor discussing paperwork with a patient'),
      'wp_kieca:1988':('university students campus','Students on a university campus'),
      'wp_jobinkorea:1650':('job interview office desk','A candidate and interviewer at an office desk'),
      'wp_jobinkorea:1652':('employment contract signing','A person reviewing and signing a document'),
      'wp_jobinkorea:1654':('business interview meeting room','A professional discussion in a meeting room'),
      'wp_jobglobal:2752':('factory production workers','Workers at an industrial production facility'),
      'wp_korea365:4346':('semiconductor chip technology','A computer chip on a circuit board'),
      'wp_kstudy365:2284':('university lecture hall students','Students in a university lecture hall'),
      'wp_koreawedding:2823':('wedding rings document','Wedding rings and marriage paperwork'),
      'wp_kvisa365:3794':('professional training classroom','Adults taking part in a training session'),
      'wp_koreawedding:2821':('legal documents stamp','Documents prepared for administrative verification'),
      'wp_krealestate:1505':('Seoul residential architecture','Residential buildings in an urban neighborhood'),
      'wp_studyinkorea:4664':('student dormitory room','A furnished student bedroom with a study desk'),
      'wp_kcrypto365:4282':('financial compliance computer','Financial information displayed on a computer'),
      'wp_koreawedding:2665':('wedding ceremony couple','A couple at a wedding ceremony'),
      'blogger_korea365:1728895978075391529':('person filling application form','A person completing an application form'),
      'blogger_kcrypto365:7790867916231441894':('computer financial dashboard','Financial data on a computer dashboard'),
      'blogger_kikorea:3769682568727130886':('bank service counter','A service counter inside a bank'),
    }
    for row in targets:
        row['repair_key']=row['site']+':'+str(row['id'])
        row['query'],row['proposed_alt']=queries[row['repair_key']]
    assert len(targets)==25 and len({r['repair_key'] for r in targets})==25
    plan={'task_id':'title-image-corrections-20261205','audit_run_id':'47475842951','source_window_days':14,'visually_confirmed':True,'image_replacements':targets,'title_changes':[{'site':'blogger_kikorea','blog_id':'2490110552890683078','id':'4212771396861602932','expected_title':"Korea's Foreign Exchange Bank Designation for International Investors",'new_title':'Foreign Exchange Bank Roles, Eligibility, and Investor Responsibilities','reason':'Near-title Jaccard0.86 but body similarity0.226; distinguish institution roles from investor procedure without changing body, slug or publication state. Factual review remains separate.'}],'unavailable_sites':[r for r in audit['sites'] if r['status']!='OK'],'paid_generation_allowed':False,'production_changes_performed':False}
    (ROOT/'config/title_image_repair_20261205.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Exact plan prepared:25 image proposals,1 title correction; no production writes')
if __name__=='__main__':main()
