"""Fail-closed randomized publisher for six Instagram and six Threads accounts."""
import hashlib,json,os,re,subprocess,sys,time,urllib.error,urllib.parse,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from meta_12_identity import validated_user_id
from meta_system_instagram import FB_BASE, instagram_ids, known_ids, system_token
ROOT=Path(__file__).resolve().parents[1];POLICY=json.loads((ROOT/'config/meta_12_account_daily_policy.json').read_text(encoding='utf-8'))
STATE=ROOT/'data/meta_12_publishing_receipts.json';READINESS=ROOT/'data/meta_12_destination_readiness.json';QUEUE=ROOT/'data/meta_12_seoul_journal_queue.json';KST=timezone(timedelta(hours=9));REPO='huh0303-cmyk/-WP-QWEN-autobot'

def api(url,token,method='GET',form=None):
    body=urllib.parse.urlencode(form).encode() if form is not None else None
    headers={'Authorization':'Bearer '+token,'User-Agent':'LondonProject-Meta12-Publisher/1.0'}
    if body:headers['Content-Type']='application/x-www-form-urlencoded'
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=headers,method=method),timeout=40) as r:return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:raise RuntimeError('Meta API HTTP '+str(e.code)) from None
    except Exception as e:raise RuntimeError('Meta API request failed: '+type(e).__name__) from None

def ready_gate():
    data=json.loads(READINESS.read_text(encoding='utf-8'));rows=data.get('targets',[])
    by={(x.get('platform'),x.get('account_key')):x for x in rows}
    expected={(p,a['key']) for a in POLICY['accounts'] for p in POLICY['platforms']}
    if set(by)!=expected:return False,'readiness registry does not contain exactly 12 destinations'
    pending=[f'{p}:{k}' for (p,k),r in by.items() if not(r.get('identity_verified') and r.get('write_scope_verified') and str(r.get('test_public_url','')).startswith('https://'))]
    return (not pending),('all 12 destination tests verified' if not pending else 'readiness incomplete: '+','.join(sorted(pending)))

# Known blocked states are an operations/token problem, not a code failure.
# They must be reported as SKIPPED so one expired token does not fail the
# whole scheduled workflow (and its failure email) every ten minutes.
# Anything not matching these patterns still fails the run.
KNOWN_BLOCKED_PATTERNS=(
    ('Meta API HTTP 401','token_invalid_or_expired'),
    ('Meta API HTTP 403','token_scope_or_permission'),
    ('identity mismatch','identity_mismatch'),
    ('source-backed reviewed queue item required','reviewed_queue_missing'),
    ('No registered Instagram ID','identity_mismatch'),
    ('missing_token','missing_token'),
)

def known_blocked_reason(message):
    text=str(message)
    for pattern,reason in KNOWN_BLOCKED_PATTERNS:
        if pattern in text:return reason
    return None

def readiness_map():
    """Per-destination readiness from data/meta_12_destination_readiness.json."""
    try:data=json.loads(READINESS.read_text(encoding='utf-8'))
    except Exception:return {},None
    rows=data.get('targets',[])
    by={(x.get('platform'),x.get('account_key')):x for x in rows}
    return by,data.get('updated_at_kst')

def destination_ready(row):
    return bool(row and row.get('identity_verified') and row.get('write_scope_verified'))

def token_health_warnings(by,updated_at_kst,now=None):
    """Early warnings for token renewal; never includes token values.

    Long-lived / system-user tokens are the target state, so a destination
    blocked on 401/missing token is surfaced as a renewal warning in every
    run summary until it is re-verified, instead of failing the workflow.
    """
    warnings=[]
    renewal=[f"{p}:{k}" for (p,k),r in sorted(by.items())
             if known_blocked_reason(r.get('current_readiness','')) in
             {'token_invalid_or_expired','token_scope_or_permission','missing_token'}]
    if renewal:
        warnings.append('TOKEN_RENEWAL_NEEDED destinations='+','.join(renewal)
                        +' action=renew as long-lived/system-user token, then re-verify readiness')
    if updated_at_kst:
        try:
            stamp=datetime.fromisoformat(str(updated_at_kst))
            age=(now or datetime.now(KST))-stamp
            if age>timedelta(days=7):
                warnings.append(f'READINESS_STALE updated_at_kst={updated_at_kst} age_days={age.days} action=rerun destination readiness check')
        except ValueError:
            warnings.append(f'READINESS_TIMESTAMP_UNPARSEABLE updated_at_kst={updated_at_kst}')
    return warnings

def credentials():
    found={};missing=[]
    for a in POLICY['accounts']:
        for p in POLICY['platforms']:
            prefix=f"META_{p.upper()}_{a['key'].upper()}";token=os.environ.get(prefix+'_ACCESS_TOKEN','').strip();uid=os.environ.get(prefix+'_USER_ID','').strip()
            if p=='instagram' and system_token():token=system_token()
            if not token:missing.append(prefix)
            found[(p,a['key'])]=(token,uid)
    return found,missing

def authenticated_identity(platform,token,uid,handle,system_ids):
    if platform=='instagram' and system_token() and token==system_token():
        ig_id=system_ids.get(handle.lower(),'') or uid or known_ids().get(handle.lower(),'')
        if not ig_id:raise RuntimeError('No registered Instagram ID for system-user check')
        found=api(f'{FB_BASE}/{ig_id}?fields=id,username',token)
        me={'user_id':found.get('id',''),'username':found.get('username','')}
    else:
        endpoint='https://graph.instagram.com/v25.0/me?fields=user_id,username' if platform=='instagram' else 'https://graph.threads.net/v1.0/me?fields=id,username'
        me=api(endpoint,token)
    return validated_user_id(platform,me,handle,uid)

def source_for(slot):
    if not next(a for a in POLICY['accounts'] if a['key']==slot['account_key']).get('source_required'):return None
    data=json.loads(QUEUE.read_text(encoding='utf-8')) if QUEUE.exists() else {'items':{}}
    item=data.get('items',{}).get(slot['slot_id'])
    if not item or item.get('reviewed') is not True or not str(item.get('source_url','')).startswith('https://') or not item.get('verified_facts'):raise RuntimeError('source-backed reviewed queue item required')
    return item

def caption_matches_platform(caption,platform):
    limit=POLICY.get('platform_style',{}).get('threads',{}).get('caption_max_chars',180) if platform=='threads' else 1700
    if not caption or len(caption)>limit:return False
    if platform=='threads':
        if not re.search('[가-힣]',caption):return False
        # Check every prose sentence, including sentences followed by hashtags
        # or emojis. Quoted lesson examples may legitimately be polite.
        prose=re.sub(r'["“「][^"”」]*["”」]','',caption)
        nouns={'필요','수요','개요','동요','주요','중요','가요'}
        for word in re.findall('[가-힣]+',prose):
            if word.endswith(('습니다','합니다','니다')):return False
            if word.endswith('요') and word not in nouns:return False
    return True


def duplicate_content(account_key, platform, post, state):
    digest=hashlib.sha256(post['caption'].encode()).hexdigest()
    for row in state.values():
        if row.get('platform')!=platform or row.get('account_key')!=account_key:continue
        if row.get('content_sha256')!=digest:continue
        # A rejected lesson may share its numbered caption with a reviewed
        # correction on a later day. The actual card must be different.
        correction=(row.get('status')=='PUBLISHED'
                    and row.get('quality_status') in {'REJECTED_TOPIC_MISMATCH','REJECTED_PRONUNCIATION_FORMAT'}
                    and row.get('lesson_number')==post.get('lesson_number')
                    and str(post.get('model','')).startswith('reviewed-lesson-')
                    and bool(row.get('card_text')) and bool(post.get('card_text'))
                    and row['card_text']!=post['card_text'])
        if not correction:return True
    return False


def reviewed_editorial_post(account, platform, slot, previous_captions=()):
    """Use only an exact-slot original editorial item; never synthesize news facts."""
    day = slot.get('date_kst', '')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
        return None
    path = ROOT / 'config' / f'meta_reviewed_editorial_{day}.json'
    if not path.is_file() or account.get('source_required'):
        return None
    queue = json.loads(path.read_text(encoding='utf-8'))
    expected = f"{slot.get('date_kst', '')}:{platform}:{account['key']}:{slot.get('slot', '')}"
    if queue.get('date_kst') != slot.get('date_kst') or expected != slot.get('slot_id'):
        return None
    item = queue.get('posts', {}).get(expected)
    if item is None:
        return None
    if item.get('editorially_checked') is not True or item.get('expected_handle') != account[platform]:
        raise RuntimeError('Reviewed editorial identity/quality check failed')
    post = {key: str(item.get(key, '')).strip() for key in ('caption', 'card_text', 'image_title', 'image_subtitle')}
    if not caption_matches_platform(post['caption'], platform) or post['caption'] in previous_captions:
        raise RuntimeError('Reviewed editorial caption style/duplicate check failed')
    if not post['image_title'] or not post['card_text'] or len(post['card_text']) > 650 or len(post['card_text'].splitlines()) > 15:
        raise RuntimeError('Reviewed editorial card check failed')
    post['model'] = 'original-editorial-' + day
    return post


def generate_unsequenced(account,platform,slot,source,previous_captions=()):
    editorial = None if 'Beginner lesson ' in account.get('topic', '') else reviewed_editorial_post(account, platform, slot, previous_captions)
    if editorial is not None:
        return editorial
    keys=[k for k in [os.environ.get('GEMINI_API_KEY','').strip(),
                      os.environ.get('GEMINI_API_KEY_2','').strip(),
                      os.environ.get('GEMINI_API_KEY_3','').strip()] if k]
    if not keys:raise RuntimeError('content-generation secret missing')
    if source:
        brief='Verified source URL: '+source['source_url']+'\nVerified facts: '+json.dumps(source['verified_facts'],ensure_ascii=False)
        content_rule='Use only the listed verified facts. Include the source URL. Do not add claims.'
    elif account['key'] in ('english_sos1','japanese_sos1','chinese_sos1','korean_sos1'):
        brief='Put exactly three short practical beginner phrases: first two very simple, third a useful daily-life sentence. Use numbered blocks ① ② ③. Choose a coherent new beginner theme. Put these phrases in '+account['language']+' on card_text. Include original script, Latin romanization, Korean phonetic reading, Korean meaning and English meaning. Use three short blocks of three lines each, at most 15 lines and 650 characters total.'
        content_rule='Educational content only; follow the exact requested numbered course topic, never choose a different theme. Do not invent facts or reuse a prior phrase. Use a short title in the language of the lesson.'
    elif account['key']=='seoul_jisoo1':
        brief='Create one concrete, useful shopping checklist in Korean about checking product sizes, options, packaging or preparing a return. Avoid generic hidden-shop exploration advice.'
        content_rule='No current prices, health treatment promises, fake rankings, or invented links. Do not assert legal return/refund rights or say a receipt is always mandatory. Recommend checking the seller instructions and keeping order records.'
    else:
        brief='Create one concise neutral Korean politics/current-affairs post from the provided source brief.'
        content_rule='No unsupported claims, predictions, polling numbers or partisan insults.'
    limit=POLICY.get('platform_style',{}).get('threads',{}).get('caption_max_chars',180) if platform=='threads' else 1700
    style=('Threads caption: Korean casual banmal only, 2-4 very short conversational lines, one concrete relatable idea and a light question. Every narration sentence must use casual endings such as 해, 봐, 어, 까. Never use 안녕하세요, 가져왔어요, 배워볼까요, 주세요, 습니다 or other formal yo/seumnida narration. No generic clickbait, no fabricated first-person experience. Do not copy the full card lesson into the caption. Use at most two hashtags. ' if platform=='threads' else 'Instagram: visual-first native content with a concise supporting caption. ')
    prompt=(f"Return strict JSON with keys caption, card_text, image_title, image_subtitle. Account={account['key']}; platform={platform}; slot={slot['slot_id']}. "
      f"Topic={account['topic']}. {brief} {content_rule} Caption <= {limit} characters. image_title <= 24 characters; image_subtitle <= 70 characters. Original, useful, no markdown fences. "
      +style+'card_text is the actual useful lesson/checklist printed on the image, at most 650 characters and 15 lines. No markdown syntax in any string. '
      'Do not repeat these previous captions: '+json.dumps(list(previous_captions)[-6:],ensure_ascii=False))
    # Honor the existing configured free model. Retired hardcoded 1.5/2.0
    # models caused repeated HTTP 404 before any reservation or publication.
    models=[os.environ.get('META_GEMINI_FREE_MODEL','').strip() or 'gemini-2.5-flash-lite']
    last_err=None
    for k in keys:
        for m in models:
            for attempt in range(2):
                url=f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent'
                req=urllib.request.Request(url,data=json.dumps({'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'temperature':0.6,'responseMimeType':'application/json'}}).encode(),headers={'Content-Type':'application/json','x-goog-api-key':k,'User-Agent':'LondonProject-Meta12-Content/1.0'},method='POST')
                try:
                    with urllib.request.urlopen(req,timeout=40) as r:payload=json.loads(r.read().decode())
                    raw=''.join(part.get('text','') for c in payload.get('candidates',[]) for part in c.get('content',{}).get('parts',[]))
                    post=json.loads(raw)
                    caption=str(post.get('caption','')).strip();title=str(post.get('image_title','')).strip();subtitle=str(post.get('image_subtitle','')).strip()
                    card_text=(str(post.get('card_text','')).strip() or caption).replace('**','')
                    if caption_matches_platform(caption,platform) and len(card_text)<=650 and len(card_text.splitlines())<=15:
                        return {'caption':caption,'card_text':card_text,'image_title':title[:24],'image_subtitle':subtitle[:70],'model':m}
                    last_err='content failed platform style or card length validation'
                except urllib.error.HTTPError as e:
                    last_err='content API HTTP '+str(e.code)
                    if e.code==429:
                        time.sleep(2)
                        continue
                    break
                except Exception as e:
                    last_err='content generation failed: '+type(e).__name__
                    time.sleep(1)
                    continue
    raise RuntimeError(last_err or 'content generation exhausted all keys and models')

def generate(account,platform,slot,source,previous_captions=()):
    from meta_language_course import LANGUAGES, lesson_post
    if account['key'] in LANGUAGES:
        return lesson_post(account, platform, slot, generate_unsequenced)
    return generate_unsequenced(account,platform,slot,source,previous_captions)

def wrap_card_text(text,font,width):
    lines=[]
    for paragraph in text.splitlines():
        line=''
        for token in re.findall(r'\S+|\s+', paragraph):
            if font.getlength(token)>width:
                pieces=list(token)
            else:
                pieces=[token]
            for piece in pieces:
                if line and font.getlength(line+piece)>width:
                    lines.append(line.rstrip());line=''
                line+=piece.lstrip() if not line else piece
        lines.append(line.rstrip())
    return lines


def make_image(path,account,slot,post):
    if post.get("lesson_number"):
        from meta_language_card import render_language_card
        render_language_card(path,account,slot,post)
        if slot['platform']=='instagram':
            with Image.open(path) as source:
                image=source.convert('RGB')
            image.save(path,format='JPEG',quality=95,subsampling=0)
        return
    w,h=1080,1350;colors={'english_sos1':(18,38,74),'japanese_sos1':(106,29,51),'chinese_sos1':(120,36,33),'korean_sos1':(24,72,104),'seoul_jisoo1':(102,53,119),'seoul_journal1':(45,55,69)}
    im=Image.new('RGB',(w,h),colors[account['key']]);d=ImageDraw.Draw(im)
    font_path=next((p for p in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','C:/Windows/Fonts/malgun.ttf'] if Path(p).is_file()),None)
    if not font_path:raise RuntimeError('Multilingual card font missing; publication blocked')
    font=ImageFont.truetype(font_path,40);big=ImageFont.truetype(font_path,60);small=ImageFont.truetype(font_path,28)
    d.rounded_rectangle((70,75,1010,1275),radius=46,outline=(255,255,255),width=4)
    brand=account['key'].replace('_',' ').upper();d.text((115,145),brand,font=font,fill=(255,255,255))
    d.line((115,220,965,220),fill=(255,255,255),width=3)
    title=post['image_title'].strip() or account['topic']
    for index,line in enumerate(wrap_card_text(title,big,840)[:2]):
        d.text((115,270+index*80),line,font=big,fill=(255,224,105))
    if post.get('lesson_number'):
        blocks = re.split(r'\n\s*\n', post['card_text'].strip())
        if len(blocks) != 3:
            raise RuntimeError('Language card requires exactly three separated phrase blocks')
        d.text((115,405),post['image_subtitle'],font=font,fill=(255,224,105))
        for index, block in enumerate(blocks):
            top = 490 + index * 225
            d.rounded_rectangle((100,top,980,top+205),radius=22,fill=(246,248,255))
            for size in range(32,21,-2):
                body_font=ImageFont.truetype(font_path,size)
                lines=wrap_card_text(block,body_font,810)
                if len(lines)*(size+10)<=180:break
            else:raise RuntimeError('Phrase block does not fit')
            for line_index,line in enumerate(lines):
                d.text((130,top+12+line_index*(size+10)),line,font=body_font,fill=(25,40,65))
    else:
        for size in range(38,23,-2):
            body_font=ImageFont.truetype(font_path,size)
            lines=wrap_card_text(post.get('card_text') or post['caption'],body_font,840)
            step=size+14
            if len(lines)*step<=690:break
        else:raise RuntimeError('Card text does not fit; publication blocked')
        y=470
        for line in lines:d.text((120,y),line,font=body_font,fill=(255,255,255));y+=step
    d.text((115,1200),'@'+account[slot['platform']]+'  |  '+slot['date_kst'],font=small,fill=(205,218,238))
    path.parent.mkdir(parents=True,exist_ok=True)
    if slot['platform']=='instagram':im.save(path,format='JPEG',quality=95,subsampling=0)
    else:im.save(path,format='PNG',optimize=True)

def commit(paths,message):
    if not paths:return
    subprocess.run(['git','config','user.name','london-meta-bot'],cwd=ROOT,check=False)
    subprocess.run(['git','config','user.email','actions@users.noreply.github.com'],cwd=ROOT,check=False)
    subprocess.run(['git','add',*paths],cwd=ROOT,check=True,capture_output=True)
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode==0:return
    subprocess.run(['git','commit','-m',message],cwd=ROOT,check=True,capture_output=True)
    # Multiple isolated publishers write receipts to main. Retry ordinary
    # non-fast-forward races without dropping the local atomic receipt commit.
    last_error=''
    for attempt in range(5):
        push=subprocess.run(['git','push','origin','HEAD:main'],cwd=ROOT,text=True,capture_output=True)
        if push.returncode==0:return
        last_error=push.stderr[-500:].strip()
        if attempt==4:break
        time.sleep(min(2**attempt,8))
        fetch=subprocess.run(['git','fetch','origin','main'],cwd=ROOT,text=True,capture_output=True)
        if fetch.returncode!=0:
            raise RuntimeError('GitHub receipt push failed; fetch failed: '+fetch.stderr[-500:].strip())
        rebase=subprocess.run(['git','rebase','origin/main'],cwd=ROOT,text=True,capture_output=True)
        if rebase.returncode!=0:
            subprocess.run(['git','rebase','--abort'],cwd=ROOT,capture_output=True)
            raise RuntimeError('GitHub receipt push failed; rebase conflict: '+rebase.stderr[-500:].strip())
    raise RuntimeError('GitHub receipt push failed after bounded safe retries: '+last_error)


def selected_slots(slots,state,now,operation,destinations=''):
    if operation not in {'due','preview','bootstrap'}:raise ValueError('Unknown publishing operation')
    if operation in {'preview','bootstrap'}:
        selected={x.strip() for x in destinations.split(',') if x.strip()}
        known={f"{s['platform']}:{s['account_key']}" for s in slots}
        if not selected or not selected.issubset(known):raise ValueError('Explicit current destinations required')
        result=[]
        for destination in sorted(selected):
            group=[s for s in slots if f"{s['platform']}:{s['account_key']}"==destination]
            # A repeat bootstrap must not take the second daily slot or retry an
            # uncertain attempt merely because the first bootstrap was interrupted.
            if any(s['slot_id'] in state for s in group):continue
            result.append(group[0])
        return result
    result=[]
    selected_destinations=set()
    end=POLICY['daily_cadence']['random_window_kst']['end']
    if now.strftime('%H:%M') > end:return result
    gap=timedelta(minutes=POLICY['daily_cadence'].get('minimum_gap_minutes_per_destination',15))
    for slot in slots:
        if slot['slot_id'] in state:continue
        destination=(slot['platform'],slot['account_key'])
        if destination in selected_destinations:continue
        recent=[]
        for row in state.values():
            if (row.get('platform'),row.get('account_key')) != destination:continue
            if row.get('status') in {'ATTEMPT_RESERVED','NEEDS_RECONCILIATION','SCHEDULED'}:
                recent.append(now)
            elif row.get('status') == 'PUBLISHED':
                stamp=row.get('readback_observed_at_kst',row.get('published_at_kst',row.get('at_kst','')))
                if stamp:
                    try:
                        parsed=datetime.fromisoformat(stamp)
                        recent.append(parsed if parsed.tzinfo is not None else now)
                    except ValueError:recent.append(now)
        if any(now < stamp+gap for stamp in recent):continue
        hh,mm=map(int,slot['time_kst'].split(':'))
        target=now.replace(hour=hh,minute=mm,second=0,microsecond=0)
        # Recover delayed runners/repaired credentials throughout the same KST day.
        # Existing receipts still prevent replay, including uncertain writes.
        if now>=target:
            result.append(slot)
            selected_destinations.add(destination)
    return result


def save_run_report(now, operation, outcomes, warnings=()):
    path=ROOT/'reports/meta_12_publish_run.json';path.parent.mkdir(exist_ok=True)
    # Only unexpected failures fail the workflow. Known blocked destinations
    # (expired/missing token, identity mismatch, missing reviewed queue) are
    # SKIPPED_BLOCKED and stay visible here and in the step summary.
    failed=sum(r['status'] in {'PREPARATION_FAILED','NEEDS_RECONCILIATION'} for r in outcomes)
    skipped=sum(r['status']=='SKIPPED_BLOCKED' for r in outcomes)
    report={'checked_at_kst':now.isoformat(),'operation':operation,'destinations':outcomes,
            'failed':failed,'skipped_blocked':skipped,'blocked_or_failed':failed,
            'warnings':list(warnings)}
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    summary=os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary,'a',encoding='utf-8') as output:
            output.write('\n## Account publication results\n\n')
            output.writelines(f"- {r['slot_id']}: {r['status']}"
                              +(f" ({r['reason']})" if r.get('reason') else '')+'\n'
                              for r in outcomes)
            if warnings:
                output.write('\n## Token / readiness warnings\n\n')
                output.writelines(f'- {w}\n' for w in warnings)
    return report


def main():
    operation=os.environ.get('META_PUBLISH_OPERATION','due')
    if operation!='preview' and os.environ.get('META_LIVE_PUBLISH','false').lower()!='true':print('RESULT=BLOCKED_LIVE_SWITCH_OFF');return
    registry=ROOT/'config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json'
    if registry.is_file():
        approved={(r['platform'].lower(),r.get('handle','').lstrip('@').lower()) for r in json.loads(registry.read_text(encoding='utf-8'))['accounts'] if r['platform'] in ('Instagram','Threads')}
        requested={(p,a[p].lower().lstrip('@')) for a in POLICY['accounts'] for p in POLICY['platforms']}
        if approved!=requested:raise RuntimeError('Current SNS account master mismatch; publication blocked')
    creds,missing=credentials()
    sys_ig={}
    if system_token():
        try:sys_ig=instagram_ids(system_token())
        except RuntimeError as e:print(str(e),flush=True)
    if missing:print('MISSING_CREDENTIALS '+','.join(missing),flush=True)
    from meta_12_daily_schedule import plan
    now=datetime.now(KST);today=now.date().isoformat();state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    due=[];assets=[];changed=False;outcomes=[]
    slots=selected_slots(plan(today),state,now,operation,os.environ.get('META_BOOTSTRAP_DESTINATIONS',''))
    readiness,readiness_updated=readiness_map()
    warnings=token_health_warnings(readiness,readiness_updated,now)
    for warning in warnings:print('WARNING '+warning,flush=True)
    gate_ok,gate_detail=ready_gate()
    ready_destinations=sorted(f'{p}:{k}' for (p,k),r in readiness.items() if destination_ready(r))
    print(f'READINESS ready={len(ready_destinations)}/{len(readiness)} '
          f'destinations={",".join(ready_destinations) or "none"} detail={gate_detail}',flush=True)
    # Only verified destinations are attempted. Set META_12_IGNORE_READINESS=true
    # for a deliberate reactivation test after token renewal + re-verification.
    enforce_readiness=not (operation=='preview' and os.environ.get('META_12_IGNORE_READINESS','false').lower()=='true')
    eligible=0
    for slot in slots:
        if os.environ.get('META_PUBLISH_PLATFORM') and slot['platform'] != os.environ['META_PUBLISH_PLATFORM']:continue
        from meta_language_course import daily_already_attempted, receipts
        if daily_already_attempted(slot, receipts()):continue
        account=next(x for x in POLICY['accounts'] if x['key']==slot['account_key'])
        row=readiness.get((slot['platform'],slot['account_key']))
        if enforce_readiness and not destination_ready(row):
            reason=(row or {}).get('current_readiness') or 'readiness_unknown'
            print(f"SKIPPED_SLOT={slot['slot_id']} REASON=not_ready:{reason}",flush=True)
            outcomes.append({'slot_id':slot['slot_id'],'status':'SKIPPED_BLOCKED',
                             'reason':known_blocked_reason(reason) or 'not_ready','detail':reason})
            continue
        eligible+=1
        token,uid=creds.get((slot['platform'],slot['account_key']),('',''))
        if not token:
            print(f"SKIPPED_SLOT={slot['slot_id']} REASON=missing_token",flush=True)
            outcomes.append({'slot_id':slot['slot_id'],'status':'SKIPPED_BLOCKED','reason':'missing_token'})
            continue
        try:
            uid=authenticated_identity(slot['platform'],token,uid,slot['expected_handle'],sys_ig)
            previous=[r.get('caption','') for r in state.values() if r.get('account_key')==account['key']]
            source=source_for(slot);post=generate(account,slot['platform'],slot,source,previous)
            if not caption_matches_platform(post['caption'],slot['platform']):
                raise RuntimeError('Final caption style gate failed; Threads requires short Korean banmal')
            digest=hashlib.sha256(post['caption'].encode()).hexdigest()
            if duplicate_content(account['key'],slot['platform'],post,state):raise RuntimeError('Duplicate content blocked')
            row={'status':'PREVIEW' if operation=='preview' else 'ATTEMPT_RESERVED','platform':slot['platform'],'account_key':account['key'],'expected_handle':slot['expected_handle'],'at_kst':now.isoformat(),'content_sha256':digest,'content_model':post['model'],'operation':operation}
            row['account_id']=uid
            if slot['platform'] in ('instagram','threads'):
                extension='jpg' if slot['platform']=='instagram' else 'png'
                asset=f"demo_assets/meta_12/{slot['slot_id'].replace(':','_')}.{extension}";asset_path=ROOT/asset;make_image(asset_path,account,slot,post);row['image_path']=asset
                row['image_url']=f'https://raw.githubusercontent.com/{REPO}/main/{asset}'
                assets.append(asset)
            row['tts']=post.get('tts');row['lesson_number']=post.get('lesson_number');row['caption']=post['caption'];row['card_text']=post.get('card_text',post['caption']);state[slot['slot_id']]=row;due.append((slot,token,uid,row));changed=True
        except Exception as e:
            reason=known_blocked_reason(e)
            print(f"SKIPPED_SLOT={slot['slot_id']} REASON={str(e)[:100]}",flush=True)
            if reason:
                outcomes.append({'slot_id':slot['slot_id'],'status':'SKIPPED_BLOCKED',
                                 'reason':reason,'error':str(e)[:100]})
            else:
                outcomes.append({'slot_id':slot['slot_id'],'status':'PREPARATION_FAILED','error':str(e)[:100]})
    if operation=='preview':
        output=ROOT/'reports/meta_12_publish_preview.json';output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps({'publication_attempted':False,'posts':[{'slot_id':s['slot_id'],**row} for s,_,_,row in due]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(f'RESULT=PREVIEW_READY destinations={len(due)} eligible={eligible} '
              f'skipped_blocked={sum(r["status"]=="SKIPPED_BLOCKED" for r in outcomes)} publication_attempted=false')
        if len(due)!=eligible:raise RuntimeError('Preview incomplete for eligible destinations; no publication attempted')
        return
    if changed:
        STATE.parent.mkdir(parents=True,exist_ok=True);STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');commit(assets+(['data/meta_language_lessons.json'] if (ROOT/'data/meta_language_lessons.json').exists() else [])+[str(STATE.relative_to(ROOT))],'meta: reserve verified 12-target slots and images')
    for slot,token,uid,row in due:
        try:
            if slot['platform']=='instagram':
                base=FB_BASE if system_token() and token==system_token() else 'https://graph.instagram.com/v25.0';container=api(f'{base}/{uid}/media',token,'POST',{'image_url':row['image_url'],'caption':row['caption']});cid=str(container.get('id',''))
                if not cid:raise RuntimeError('Instagram container missing')
                for _ in range(36):
                    status=api(f'{base}/{cid}?fields=status_code',token).get('status_code')
                    if status=='FINISHED':break
                    if status not in ('IN_PROGRESS',):raise RuntimeError('Instagram container processing failed')
                    time.sleep(5)
                else:raise RuntimeError('Instagram media processing timeout')
                result=api(f'{base}/{uid}/media_publish',token,'POST',{'creation_id':cid});pid=str(result.get('id',''))
                verified=api(f'{base}/{pid}?fields=id,permalink,timestamp',token);url=str(verified.get('permalink',''))
            else:
                base='https://graph.threads.net/v1.0';container=api(f'{base}/{uid}/threads',token,'POST',{'media_type':'IMAGE','image_url':row['image_url'],'text':row['caption']});cid=str(container.get('id',''))
                if not cid:raise RuntimeError('Threads container missing')
                time.sleep(5);result=api(f'{base}/{uid}/threads_publish',token,'POST',{'creation_id':cid});pid=str(result.get('id',''))
                verified=api(f'{base}/{pid}?fields=id,permalink',token);url=str(verified.get('permalink',''))
            if not pid or str(verified.get('id',''))!=pid or not url.startswith('https://'):raise RuntimeError('Public permalink verification failed')
            state[slot['slot_id']].update({'status':'PUBLISHED','id':pid,'public_url':url,'published_at_kst':datetime.now(KST).isoformat()});print(f"PUBLISHED destination={slot['platform']}:{slot['expected_handle']} url={url}",flush=True)
        except Exception as e:
            state[slot['slot_id']].update({'status':'NEEDS_RECONCILIATION','error':str(e)[:120]});print(f"NEEDS_RECONCILIATION destination={slot['platform']}:{slot['expected_handle']} error={str(e)[:100]}",flush=True)
        STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');changed=True
    if changed:commit([str(STATE.relative_to(ROOT))],'meta: record 12-target publication receipts')
    outcomes.extend({'slot_id':slot['slot_id'],'status':state[slot['slot_id']]['status'],
                     'public_url':state[slot['slot_id']].get('public_url','')} for slot,_,_,_ in due)
    report=save_run_report(now,operation,outcomes,warnings)
    print(f"RESULT=DISPATCH_FINISHED reserved={len(due)} live_posts_attempted={len(due)} "
          f"skipped_blocked={report['skipped_blocked']} failed={report['failed']}")
    if report['failed']:
        raise SystemExit('INCOMPLETE_PUBLICATION: unexpected failures in per-account results; other accounts were processed')
if __name__=='__main__':main()

