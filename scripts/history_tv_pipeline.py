"""Source/rights-gated HISTORY TV production. Never upload from this module.

Dated reviewed packages are deliberate: absence of a factual/rights review stops
production instead of letting a language model certify its own invented claims.
"""
from __future__ import annotations
import argparse
import datetime as dt
import difflib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import textwrap
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
KST = dt.timezone(dt.timedelta(hours=9))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def run(args, **kw):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, **kw)
    if p.returncode:
        raise RuntimeError('Media operation failed: ' + p.stderr[-2000:])
    return p.stdout


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path]))


def duration(path):
    return float(probe(path)['format']['duration'])


def load_policy():
    return json.loads((ROOT/'config/history_tv_policy.json').read_text(encoding='utf-8'))


def duration_bounds(kind):
    return load_policy()['longform_seconds' if kind=='long' else 'shorts_seconds']


def norm(text):
    return re.findall(r"[a-z0-9]+", unicodedata.normalize('NFKD', text).casefold())


def validate_package(p, day):
    if p.get('episode_date') != day or p.get('language') != 'en':
        raise ValueError('HISTORY_DATE_OR_LANGUAGE_MISMATCH')
    if p.get('channel_id') != 'UCVBvZwodUF4s57KeNicxQ3w':
        raise ValueError('HISTORY_CHANNEL_MISMATCH')
    if p.get('review', {}).get('status') != 'SOURCE_CHECKED':
        raise ValueError('WAITING_SOURCE_REVIEW')
    if p.get('event_date', '')[5:] != day[5:]:
        raise ValueError('EVENT_MONTH_DAY_MISMATCH')
    sources = {s['id'] for s in p['sources']}
    if len(sources) < 2 or not p.get('scenes') or not p.get('short_texts'):
        raise ValueError('INSUFFICIENT_SOURCE_OR_SCRIPT')
    for s in p['scenes']:
        if not s['text'].strip() or not set(s['source_ids']) <= sources:
            raise ValueError('UNSOURCED_SCENE')
    for a in p['assets']:
        if a.get('commercial_use') is not True or a.get('license') not in {'Public Domain', 'CC0', 'CC BY 4.0'}:
            raise ValueError('ASSET_NOT_COMMERCIALLY_CLEARED')
        if a['source_id'] not in sources:
            raise ValueError('ASSET_RIGHTS_SOURCE_MISSING')
    if len(p['short_texts']) != len(p['short_scene_indexes']):
        raise ValueError('SHORT_SCENE_MAPPING_INVALID')
    if any(i < 0 or i >= len(p['scenes']) for i in p['short_scene_indexes']):
        raise ValueError('SHORT_SCENE_INDEX_INVALID')


def check_sources(p, folder):
    import requests
    from bs4 import BeautifulSoup
    evidence = []
    session = requests.Session()
    session.headers['User-Agent'] = 'HistoryTVSourceVerifier/1.0'
    for s in p['sources']:
        r = session.get(s['url'], timeout=45)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, 'html.parser')
        for x in soup(['script', 'style', 'nav', 'footer']):
            x.decompose()
        text = ' '.join(soup.get_text(' ', strip=True).split())
        missing = [t for t in s['required_terms'] if t.casefold() not in text.casefold()]
        if missing:
            raise RuntimeError('SOURCE_CHANGED_REVIEW_REQUIRED: ' + s['id'] + ' missing ' + repr(missing))
        evidence.append({'id': s['id'], 'url': s['url'], 'http_status': r.status_code,
                         'checked_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                         'sha256': hashlib.sha256(r.content).hexdigest(),
                         'required_terms_found': s['required_terms'], 'reviewed_claims': s['claims']})
        # Source text is kept in the private Actions artifact for review, not committed.
        (folder / ('source-' + s['id'] + '.txt')).write_text(text, encoding='utf-8')
    for a in p['assets']:
        target = folder / (a['id'] + '.jpg')
        r = session.get(a['url'], timeout=60)
        r.raise_for_status()
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(r.content)); im.verify()
        target.write_bytes(r.content)
        evidence.append({**a, 'sha256': hashlib.sha256(r.content).hexdigest(), 'bytes': len(r.content)})
    save(folder / 'source-rights-evidence.json', evidence)


def voice(p, folder):
    """One stock Qwen voice per episode; atomic cached WAVs; no paid fallback."""
    import numpy as np
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    model_id = 'Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice'
    tts = Qwen3TTSModel.from_pretrained(model_id, device_map='cpu', dtype=torch.float32,
                                      attn_implementation='sdpa')
    rows = []
    texts = [('long', i, s['text']) for i, s in enumerate(p['scenes'])]
    texts += [('short', i, t) for i, t in enumerate(p['short_texts'])]
    for kind, index, text in texts:
        target = folder / f'{kind}-{index}.wav'
        cache_key = hashlib.sha256((model_id + ':Ryan:' + text).encode()).hexdigest()
        cache = target.with_suffix('.json')
        cached = cache.exists() and target.exists() and json.loads(cache.read_text())['cache_key'] == cache_key
        if not cached:
            torch.manual_seed(20261205 + index)
            wavs, sr = tts.generate_custom_voice(text=text, language='English', speaker='Ryan',
                non_streaming_mode=True, max_new_tokens=1024, do_sample=False)
            wav = np.asarray(wavs[0])
            if not np.isfinite(wav).all() or not 2 < len(wav) / sr < 90 or np.sqrt(np.mean(wav**2)) < .002:
                raise RuntimeError('QWEN_AUDIO_WAVEFORM_REJECTED')
            tmp = target.with_suffix('.tmp.wav')
            sf.write(tmp, wav, sr); tmp.replace(target)
            save(cache, {'cache_key': cache_key, 'provider': 'qwen3_tts', 'speaker': 'Ryan', 'model': model_id})
        seconds = duration(target)
        rows.append({'kind': kind, 'index': index, 'text': text, 'path': target.name, 'seconds': seconds,
                     'provider': 'qwen3_tts', 'speaker': 'Ryan', 'model': model_id, 'cache_key': cache_key})
        save(folder / 'voice.json', rows)
        print(f'QWEN_SPEECH_READY {kind} {index} {seconds:.2f}s', flush=True)
    del tts
    import gc
    gc.collect()
    return rows


def stamp(seconds):
    ms = round(seconds * 1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def aligned_captions(text, words, seconds):
    """Match canonical script words to measured ASR times, interpolate omissions."""
    expected = text.replace('-', ' ').split()
    expanded = []
    for w in words:
        token = w['word'].strip().strip('.,;:!?')
        if re.fullmatch(r'\d+(st|nd|rd|th)?', token):
            from num2words import num2words
            number = int(re.match(r'\d+', token)[0])
            mode = 'ordinal' if not token.isdigit() else ('year' if 1800 <= number <= 2099 else 'cardinal')
            token = num2words(number, to=mode)
        tokens = token.replace('-', ' ').split()
        for i, word in enumerate(tokens):
            width = (float(w['end'])-float(w['start'])) / len(tokens)
            expanded.append({'word':word, 'start':float(w['start'])+i*width,
                             'end':float(w['start'])+(i+1)*width})
    words = expanded
    clean = lambda w: ''.join(norm(w))
    actual = [clean(w['word']) for w in words]
    matcher = difflib.SequenceMatcher(None, [clean(w) for w in expected], actual, autojunk=False)
    matched = sum(b.size for b in matcher.get_matching_blocks())
    coverage = matched / max(1, len(expected))
    if coverage < .87:
        raise RuntimeError(f'SPEECH_SCRIPT_MISMATCH coverage={coverage:.3f}')
    starts, ends = {}, {}
    for b in matcher.get_matching_blocks():
        for k in range(b.size):
            starts[b.a+k] = float(words[b.b+k]['start'])
            ends[b.a+k] = float(words[b.b+k]['end'])
    for i in range(len(expected)):
        if i not in starts:
            left = max([j for j in starts if j < i], default=-1)
            right = min([j for j in starts if j > i], default=len(expected))
            a = ends.get(left, 0.0); z = starts.get(right, seconds)
            starts[i] = a + (z-a) * (i-left-1) / (right-left)
            ends[i] = a + (z-a) * (i-left) / (right-left)
    captions = []
    for i in range(0, len(expected), 8):
        j = min(i+8, len(expected))-1
        captions.append((max(0, starts[i]), min(seconds, max(ends[j], starts[i]+.12)), ' '.join(expected[i:j+1])))
    return coverage, captions


def verify_speech(rows, folder):
    import whisper
    verifier = whisper.load_model('tiny', device='cpu')
    for row in rows:
        transcript = verifier.transcribe(str(folder/row['path']), language='en', fp16=False,
            temperature=0, word_timestamps=True, condition_on_previous_text=False)
        words = [w for s in transcript['segments'] for w in s.get('words', [])]
        score, captions = aligned_captions(row['text'], words, row['seconds'])
        row.update(transcript=transcript['text'], script_word_coverage=score, captions=captions)
        save(folder/'speech-verification.json', rows)
        print(f'SPEECH_VERIFIED {row["kind"]} {row["index"]} {score:.3f}', flush=True)
    return rows


def font(size, bold=False):
    from PIL import ImageFont
    paths = ['C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
    for path in paths:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise RuntimeError('READABLE_FONT_MISSING')


def board(p, scene, folder, target, portrait=False):
    from PIL import Image, ImageDraw, ImageOps
    w,h = (1080,1920) if portrait else (1280,720)
    im = Image.new('RGB',(w,h),'#111b26'); d=ImageDraw.Draw(im)
    gold='#efc16d'; white='#f7f2e8'; muted='#9aaabb'
    margin=64; top=310 if portrait else 195; bottom=1390 if portrait else 495
    d.rectangle((0,0,w,155 if not portrait else 240),fill='#1d2c3d')
    day=dt.date.fromisoformat(p['episode_date'])
    d.text((margin,30 if not portrait else 65),day.strftime('%B %d').upper(),font=font(64 if not portrait else 82,True),fill=gold)
    d.text((margin,108 if not portrait else 173),'HISTORY TV  /  '+p['event_date'][:4],font=font(23 if not portrait else 29),fill=white)
    visual=scene['visual']; cy=(top+bottom)//2
    if visual in {a['id'] for a in p['assets']}:
        with Image.open(folder/(visual+'.jpg')) as photo:
            # Contain, never crop historical subjects out of the credited source.
            photo=ImageOps.contain(photo.convert('RGB'),(w-2*margin,bottom-top))
            im.paste(photo,((w-photo.width)//2,top))
    elif visual in {'bus','seats'}:
        x=margin+25; y=cy-90
        d.rounded_rectangle((x,y,w-margin-25,y+180),radius=22,fill=gold)
        for k in range(7):
            xx=x+25+k*((w-2*x-65)//7)
            d.rectangle((xx,y+22,xx+65,y+86),fill='#253c50')
        for xx in [x+100,w-x-100]:d.ellipse((xx-34,y+144,xx+34,y+212),fill='#05090f',outline=white,width=5)
        if visual=='seats':
            d.text((margin,top-8),'SEGREGATED SEATING',font=font(29,True),fill=white)
            d.line((w//2,top+40,w//2,bottom-2),fill='#d96a65',width=5)
    elif visual=='leaflets':
        for k in range(3):
            x=margin+35+k*(w-2*margin)//3; y=cy-115+(k%2)*35
            d.rectangle((x,y,x+210,y+230),fill=white)
            d.text((x+18,y+30),'DEC 5',font=font(35,True),fill='#172334')
            d.text((x+18,y+94),'BOYCOTT',font=font(24,True),fill='#172334')
            for q in range(3):d.line((x+18,y+150+q*20,x+185,y+150+q*20),fill='#586575',width=3)
    elif visual=='routes':
        points=[(margin+70,cy-80),(w//2,cy+80),(w-margin-70,cy-80)]
        d.line(points,fill=gold,width=12)
        for x,y in points:
            d.ellipse((x-20,y-20,x+20,y+20),fill=white)
        for (x,y),label in zip(points,['HOME','CARPOOL','WORK']):
            d.text((x,y-65),label,font=font(26,True),fill=white,anchor='mm')
    else:
        points=[(margin+110,cy),(w//2,cy),(w-margin-110,cy)]
        d.line(points,fill=gold,width=8)
        for (x,y),label in zip(points,['DEC 1955','NOV 1956','DEC 1956']):
            d.ellipse((x-14,y-14,x+14,y+14),fill=white)
            d.text((x,y+50),label,font=font(23,True),fill=white,anchor='mm')
    heading_y=bottom+32 if portrait else 520
    lines=textwrap.wrap(scene['heading'],width=25 if portrait else 49)
    for i,line in enumerate(lines):d.text((margin,heading_y+i*48),line,font=font(37 if portrait else 28,True),fill=white)
    # Shorts keep captions below the illustration, clear of app controls.
    label_y=365 if portrait else 165
    for i,line in enumerate(textwrap.wrap(scene['label'],width=42 if portrait else 95)):
        d.text((margin,label_y+i*29),line,font=font(22 if portrait else 18),fill=muted)
    d.text((margin,h-64),'SOURCES & IMAGE CREDITS IN DESCRIPTION',font=font(20 if portrait else 16),fill=muted)
    im.save(target)


def thumbnail(p, folder):
    from PIL import Image, ImageDraw, ImageOps
    im=Image.new('RGB',(1280,720),'#111b26'); d=ImageDraw.Draw(im)
    with Image.open(folder/(p['assets'][0]['id']+'.jpg')) as src:
        photo=ImageOps.contain(src.convert('RGB'),(610,425)); im.paste(photo,(650,250))
    d.text((55,30),dt.date.fromisoformat(p['episode_date']).strftime('%B %d').upper(),font=font(100,True),fill='#efc16d')
    d.text((59,155),p.get('thumbnail_context',p['event_date'][:4]+'  /  MONTGOMERY'),font=font(32,True),fill='#f7f2e8')
    for i,line in enumerate(p['thumbnail_hook'].splitlines()):
        d.text((55,300+i*110),line,font=font(77,True),fill='#f7f2e8')
    d.text((55,640),p.get('thumbnail_subtitle','THE BOYCOTT THAT CHANGED AMERICA'),font=font(26,True),fill='#efc16d')
    d.text((670,688),p.get('thumbnail_credit','Parks at a 1999 ceremony | National Archives'),font=font(17),fill='#aebac8')
    im.save(folder/'thumbnail.jpg',quality=94)


def render(p, rows, folder):
    records=[]
    for kind in ('long','short'):
        offset=0.; all_caps=[]; videos=[]
        for row in [r for r in rows if r['kind']==kind]:
            index=row['index']; scene=p['scenes'][index if kind=='long' else p['short_scene_indexes'][index]]
            still=folder/f'{kind}-{index}.png'; out=folder/f'{kind}-{index}.mp4'
            board(p,scene,folder,still,kind=='short')
            srt=folder/f'{kind}-{index}.srt'
            srt.write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{t}' for i,(a,b,t) in enumerate(row['captions']))+'\n',encoding='utf-8')
            # Relative paths make the subtitles filter portable to Windows/Unix.
            style='FontName=DejaVu Sans,FontSize=18,Outline=2,Shadow=0,MarginV=24'
            if kind=='short':style='FontName=DejaVu Sans,FontSize=8.5,Outline=1,Shadow=0,MarginV=32'
            vf=f"scale=iw*1.04:ih*1.04,crop={1080 if kind=='short' else 1280}:{1920 if kind=='short' else 720}:x='(iw-ow)*t/{row['seconds']:.6f}':y='(ih-oh)/2',subtitles={srt.name}:force_style='{style}'"
            run(['ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','24','-i',still.name,
                 '-i',row['path'],'-vf',vf,'-t',f'{row["seconds"]:.6f}','-c:v','libx264','-preset','veryfast',
                 '-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','24000','-movflags','+faststart',out.name],cwd=folder)
            videos.append(out.name)
            all_caps.extend((a+offset,b+offset,t) for a,b,t in row['captions']); offset+=row['seconds']
            records.append({'kind':kind,'scene':index,'seconds':row['seconds'],'source_ids':scene['source_ids'],
                            'visual':scene['visual'],'historical_visual_label':scene['label']})
        listing=folder/f'{kind}-concat.txt'; listing.write_text(''.join(f"file '{v}'\n" for v in videos),encoding='utf-8')
        final=folder/f'{kind}.mp4'
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',listing.name,
             '-c','copy','-movflags','+faststart',final.name],cwd=folder)
        sec=duration(final); low,high=duration_bounds(kind)
        if not low <= sec <= high:
            raise RuntimeError(f'{kind.upper()}_DURATION_REJECTED {sec:.3f} seconds')
        (folder/f'{kind}.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{t}' for i,(a,b,t) in enumerate(all_caps))+'\n',encoding='utf-8')
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(sec/2),'-i',final,'-frames:v','1',folder/f'{kind}-review.jpg'])
        print(f'RENDER_VERIFIED {kind} {sec:.3f}s',flush=True)
    thumbnail(p,folder)
    save(folder/'scene-manifest.json',records)


def main():
    a=argparse.ArgumentParser(); a.add_argument('--date',default=dt.datetime.now(KST).date().isoformat())
    a.add_argument('--sources-only',action='store_true'); a.add_argument('--render-only',action='store_true')
    args=a.parse_args(); package=ROOT/'config/history_episodes'/f'{args.date}.json'
    if not package.is_file():raise RuntimeError('WAITING_REVIEWED_PACKAGE: '+args.date)
    p=json.loads(package.read_text(encoding='utf-8')); validate_package(p,args.date)
    folder=ROOT/'artifacts/history_tv'/p['episode_id']; folder.mkdir(parents=True,exist_ok=True)
    save(folder/'package.json',p)
    if args.render_only:
        rows=json.loads((folder/'speech-verification.json').read_text())
    else:
        check_sources(p,folder)
        if args.sources_only:return
        rows=verify_speech(voice(p,folder),folder)
    render(p,rows,folder)
    save(folder/'production.json',{'episode_id':p['episode_id'],'episode_date':p['episode_date'],
        'status':'RENDERED_PENDING_VISUAL_AUDIO_REVIEW','tts':'qwen3_tts','paid_calls':0,
        'source_rights_gate':True,'speech_verified':True,'long_seconds':duration(folder/'long.mp4'),
        'short_seconds':duration(folder/'short.mp4'),'review_required':True})


if __name__=='__main__':main()
