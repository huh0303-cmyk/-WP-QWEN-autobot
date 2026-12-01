from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import uuid

from flask import Flask, abort, jsonify, redirect, request, send_from_directory, session

try:
    from .vault import Vault
    from .browser_ai import BrowserAI
    from . import publishing
except ImportError:
    from vault import Vault
    from browser_ai import BrowserAI
    import publishing

HERE = Path(__file__).resolve().parent
PORT = 8847
ORIGIN = f'http://127.0.0.1:{PORT}'


def create_app(folder=None, vault=None, ai=None, executor=None):
    folder = Path(folder or (Path(os.environ['LOCALAPPDATA']) / 'LondonPublisherData'))
    folder.mkdir(parents=True, exist_ok=True)
    vault = vault or Vault(folder)
    ai = ai or BrowserAI(folder)
    app = Flask(__name__, static_folder='static')
    app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=100_000,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
    launch_token = secrets.token_urlsafe(32)
    executor = executor or ThreadPoolExecutor(max_workers=1, thread_name_prefix='london-ai')
    ai_status = {'state':'idle', 'message':''}
    state_lock = threading.RLock()

    @contextmanager
    def db():
        connection = sqlite3.connect(folder / 'jobs.sqlite3', timeout=20)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, request_key TEXT UNIQUE,
            payload TEXT NOT NULL, result TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS images(hash TEXT PRIMARY KEY, dhash TEXT,
            site_id TEXT NOT NULL, created_at TEXT NOT NULL)''')
        interrupted = conn.execute("SELECT id,result FROM jobs WHERE status IN ('queued','running')").fetchall()
        for row in interrupted:
            result = {**json.loads(row['result']), 'status':'verification_required',
                      'message':'발행기 실행이 중단되었습니다. 재발행 전에 기존 글을 확인하세요.'}
            conn.execute('UPDATE jobs SET status=?,result=? WHERE id=?',
                         ('verification_required',json.dumps(result,ensure_ascii=False),row['id']))

    def update_job(job_id, **changes):
        with state_lock, db() as conn:
            row = conn.execute('SELECT result FROM jobs WHERE id=?',(job_id,)).fetchone()
            result = {**json.loads(row['result']), **changes}
            conn.execute('UPDATE jobs SET result=?,status=? WHERE id=?',
                         (json.dumps(result,ensure_ascii=False),result['status'],job_id))

    def run_job(job_id, payload, site):
        update = lambda **changes: update_job(job_id,**changes)
        try:
            update(status='running',stage='write',message='AI 브라우저에서 글을 작성하고 있습니다.')
            article = publishing.check_article(ai.generate(payload['provider'],publishing.prompt_for(site,payload)),payload['image_count'])
            (folder / f'article-{job_id}.json').write_text(json.dumps(article,ensure_ascii=False),encoding='utf-8')
            update(stage='image',title=article['title'],chars=article['chars'],message='주제에 맞는 이미지를 만들고 있습니다.')
            images = []
            cutoff = (datetime.now(timezone.utc)-timedelta(days=14)).isoformat()
            with db() as conn:
                history = conn.execute('SELECT hash,dhash FROM images WHERE site_id=? AND created_at>?',
                                       (site['id'],cutoff)).fetchall()
            known = [(r['hash'],int(r['dhash'])) for r in history]
            for index, prompt in enumerate(article['image_prompts']):
                update(message=f'이미지 {index+1}/{payload["image_count"]}장을 만들고 있습니다.')
                picture = ai.generate(payload['provider'],
                    'Create one actual editorial image, not a text description. No text, logos or fake documents. '
                    'Do not fabricate documentary evidence of a real event. Image brief: '+prompt,image=True)
                fingerprint = publishing.image_fingerprint(picture['data'])
                if any(picture['sha256']==old or (fingerprint ^ dh).bit_count()<=6 for old,dh in known):
                    raise ValueError('최근 사용한 이미지 또는 같은 이미지와 중복되어 발행을 중단했습니다.')
                known.append((picture['sha256'],fingerprint))
                picture['dhash'] = fingerprint
                images.append(picture)
            receipt = publishing.publish(site,job_id,payload,article,images,update)
            with db() as conn:
                for image in images:
                    conn.execute('INSERT OR REPLACE INTO images VALUES(?,?,?,?)',
                                 (image['sha256'],str(image['dhash']),site['id'],datetime.now(timezone.utc).isoformat()))
            update(**receipt,stage='done',message='게시 결과를 확인했습니다.' if receipt['status']=='published'
                   else '출처 검토가 필요해 초안으로 저장했습니다.' if receipt['status']=='review_required' else '초안을 저장하고 확인했습니다.')
        except publishing.Uncertain as exc:
            update(status='verification_required',message=str(exc))
        except (RuntimeError, ValueError) as exc:
            update(status='failed',message=str(exc)[:350])
        except Exception:
            update(status='failed',message='연결 또는 화면 처리에 실패했습니다. AI 창과 워드프레스 상태를 확인해 주세요.')

    def has_job():
        with db() as conn:
            return conn.execute("SELECT id FROM jobs WHERE status IN ('queued','running') LIMIT 1").fetchone() is not None

    @app.before_request
    def local_access():
        if request.host != f'127.0.0.1:{PORT}':
            abort(403)
        origin = request.headers.get('Origin')
        if (origin and origin != ORIGIN) or request.headers.get('Sec-Fetch-Site') == 'cross-site':
            abort(403)
        if request.path == '/health':
            return None
        if request.path == '/' and hmac.compare_digest(request.args.get('access',''),launch_token):
            session.clear()
            session['authorized'] = True
            return redirect('/')
        if not session.get('authorized'):
            return ('바탕화면의 런던 웹 발행기 아이콘으로 실행해 주세요.',401)
        if request.method != 'GET' and request.method != 'HEAD':
            if request.mimetype != 'application/json' or not hmac.compare_digest(request.headers.get('X-London-CSRF',''),launch_token):
                abort(403)

    @app.after_request
    def security_headers(response):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        return response

    @app.errorhandler(Exception)
    def error(exc):
        from werkzeug.exceptions import HTTPException
        if isinstance(exc,HTTPException):
            return jsonify(error='요청 권한 또는 형식을 확인해 주세요.'),exc.code
        if isinstance(exc,(ValueError,RuntimeError)):
            return jsonify(error=str(exc)[:350]),400
        return jsonify(error='요청을 처리하지 못했습니다. 연결 상태를 확인해 주세요.'),500

    @app.get('/health')
    def health():
        return jsonify(application='london-local-publisher',version='0.2.0',busy=has_job())

    @app.get('/')
    def home():
        return send_from_directory(HERE/'static','index.html')

    @app.get('/api/bootstrap')
    def bootstrap():
        config = vault.read()
        public = [{k:s.get(k) for k in ('id','name','url','language','categories','can_publish','can_upload')} for s in config['sites']]
        seeds = json.loads((HERE/'site_choices.json').read_text(encoding='utf-8')) if (HERE/'site_choices.json').exists() else []
        return jsonify(csrf=launch_token,sites=public,defaults=config.get('defaults',{}),site_choices=seeds,ai=ai_status)

    @app.post('/api/sites')
    def add_site():
        if has_job():
            return jsonify(error='진행 중인 작업을 마친 뒤 접속정보를 변경해 주세요.'),409
        data = request.get_json()
        if not isinstance(data,dict):
            raise ValueError('접속정보를 확인해 주세요.')
        url = publishing.normalize_site(data.get('url'))
        previous = next((s for s in vault.read()['sites'] if s['url']==url),None)
        if not data.get('password') and previous:
            data['password']=previous['password']
        site = publishing.connect_site(data)
        def save(config):
            config['sites']=[s for s in config['sites'] if s['id']!=site['id']]+[site]
        vault.update(save)
        return jsonify(ok=True,site_id=site['id'])

    @app.post('/api/sites/<site_id>/refresh')
    def refresh(site_id):
        if has_job():
            return jsonify(error='진행 중인 작업이 있습니다.'),409
        def change(config):
            site=next((s for s in config['sites'] if s['id']==site_id),None)
            if not site:
                raise ValueError('등록한 사이트를 찾을 수 없습니다.')
            site['categories']=publishing.categories(site)
        vault.update(change)
        return jsonify(ok=True)

    @app.post('/api/sites/<site_id>/delete')
    def remove(site_id):
        if has_job():
            return jsonify(error='진행 중인 작업이 있습니다.'),409
        vault.update(lambda config:config.update(sites=[s for s in config['sites'] if s['id']!=site_id]))
        return jsonify(ok=True)

    @app.post('/api/ai/open')
    def open_ai():
        provider=(request.get_json() or {}).get('provider')
        if provider not in {'gemini','chatgpt'}:
            raise ValueError('AI를 선택하세요.')
        if has_job() or ai_status['state']=='opening':
            return jsonify(error='진행 중인 작업을 먼저 확인해 주세요.'),409
        ai_status.update(state='opening',message='AI 브라우저를 열고 있습니다.')
        def open_window():
            try:
                ai.open(provider)
                ai_status.update(state='opened',message='별도 AI 창에서 로그인해 주세요. 이미 로그인되어 있으면 그대로 사용합니다.')
            except Exception:
                ai_status.update(state='failed',message='Chrome을 열지 못했습니다. 설치한 Chrome과 다른 AI 창을 확인하세요.')
        executor.submit(open_window)
        return jsonify(ok=True)

    @app.get('/api/ai/status')
    def get_ai_status():
        return jsonify(ai_status)

    @app.get('/api/jobs')
    def jobs():
        with db() as conn:
            rows=conn.execute('SELECT id,result,created_at FROM jobs ORDER BY created_at DESC LIMIT 25').fetchall()
        return jsonify(jobs=[dict(id=r['id'],created_at=r['created_at'],**json.loads(r['result'])) for r in rows])

    @app.get('/api/jobs/<job_id>')
    def job(job_id):
        with db() as conn:
            row=conn.execute('SELECT result FROM jobs WHERE id=?',(job_id,)).fetchone()
        if not row:
            abort(404)
        return jsonify(id=job_id,**json.loads(row['result']))

    @app.post('/api/jobs')
    def submit():
        config=vault.read()
        payload,site=publishing.validate_job(request.get_json(),config)
        key=request.headers.get('Idempotency-Key','')
        if not re.fullmatch(r'[a-zA-Z0-9-]{16,80}',key):
            raise ValueError('작업 식별자가 필요합니다.')
        encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False)
        with state_lock,db() as conn:
            conn.execute('BEGIN IMMEDIATE')
            previous=conn.execute('SELECT id,payload,result FROM jobs WHERE request_key=?',(key,)).fetchone()
            if previous:
                if previous['payload']!=encoded:
                    return jsonify(error='이전에 접수한 작업의 입력이 바뀌었습니다.'),409
                return jsonify(id=previous['id'],recovered=True,**json.loads(previous['result']))
            if conn.execute("SELECT id FROM jobs WHERE status IN ('queued','running') LIMIT 1").fetchone():
                return jsonify(error='이미 다른 글을 작성하고 있습니다. 진행상황을 확인해 주세요.'),409
            job_id=uuid.uuid4().hex
            result={'status':'queued','stage':'write','keyword':payload['keyword'],'site_name':site['name'],
                    'message':'작업을 접수했습니다. PC와 AI 브라우저를 켜 두세요.'}
            conn.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?)',(job_id,key,encoded,json.dumps(result,ensure_ascii=False),'queued',datetime.now(timezone.utc).isoformat()))
        vault.update(lambda c:c.update(defaults={k:v for k,v in payload.items() if k!='keyword'}))
        executor.submit(run_job,job_id,payload,site)
        return jsonify(id=job_id,**result),202

    app.extensions.update(london_token=launch_token,london_executor=executor,london_vault=vault)
    return app


def main():
    from waitress import serve
    folder=Path(os.environ.get('LONDON_PUBLISHER_DATA',str(Path(os.environ['LOCALAPPDATA'])/'LondonPublisherData')))
    app=create_app(folder)
    record={'application':'london-local-publisher','pid':os.getpid(),'url':ORIGIN+'/?access='+app.extensions['london_token']}
    (folder/'runtime.json').write_text(json.dumps(record),encoding='utf-8')
    logging.getLogger('werkzeug').disabled=True
    serve(app,host='127.0.0.1',port=PORT,threads=6)


if __name__=='__main__':
    main()
