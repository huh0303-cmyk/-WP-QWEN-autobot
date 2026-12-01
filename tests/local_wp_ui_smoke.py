"""Isolated real Chrome/HTTP UI smoke; all WordPress and AI work is mocked."""
from pathlib import Path
import json
import sqlite3
import sys
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tests'))
from test_local_wp_publisher import MemoryVault,DeferredExecutor,SITE
from apps.london_web_publisher import app as web
from apps.london_web_publisher import publishing
from waitress import create_server
from playwright.sync_api import sync_playwright,expect


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        vault,executor=MemoryVault(sites=[]),DeferredExecutor()
        app=web.create_app(folder,vault=vault,executor=executor)
        publishing.connect_site=lambda data:SITE.copy()
        server=create_server(app,host='127.0.0.1',port=8847)
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(channel='chrome',headless=True,timeout=15000)
                page=browser.new_page(viewport={'width':1280,'height':1000},device_scale_factor=1)
                page.set_default_timeout(15000)
                page.goto(web.ORIGIN+'/?access='+app.extensions['london_token'])
                assert page.locator('#settings').is_visible()
                page.fill('#site-name','여행정보 · 화면 검증용')
                page.fill('#site-url','https://example.com')
                page.fill('#username','test-author')
                page.fill('#password','test-only-password')
                page.click('#save-site')
                expect(page.locator('#publish-fields')).to_be_enabled()
                assert page.locator('#password').input_value()==''
                page.fill('#keyword','서울 주말 여행 코스와 교통편')
                page.select_option('#count','2')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                target=ROOT/'artifacts/local-wp-publisher-preview.png'
                target.parent.mkdir(exist_ok=True)
                page.screenshot(path=str(target),full_page=True)
                page.click('#publish')
                expect(page.locator('#job-status')).to_have_text('접수 완료')
                assert len(executor.calls)==1
                payload=executor.calls[0][2]
                assert payload['keyword']=='서울 주말 여행 코스와 교통편' and payload['image_count']==2
                with sqlite3.connect(folder/'jobs.sqlite3') as db:
                    row=db.execute('SELECT id,result FROM jobs').fetchone()
                    result={**json.loads(row[1]),'status':'published','stage':'done','title':'서울 주말 여행 코스',
                        'chars':3100,'image_count':2,'url':'https://example.com/test-only','message':'모의 게시 검증 완료'}
                    db.execute('UPDATE jobs SET status=?,result=? WHERE id=?',('published',json.dumps(result),row[0]))
                db.close()
                expect(page.locator('#job-status')).to_have_text('공개 발행 확인')
                assert page.locator('#post-link').is_visible()
                page.reload()
                expect(page.locator('#job-status')).to_have_text('공개 발행 확인')
                page.click('#new-job')
                assert page.locator('#publish').is_enabled()
                page.set_viewport_size({'width':390,'height':900})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                browser.close()
        finally:
            server.close()
            thread.join(timeout=3)
    print('Local web UI smoke passed: first setup, secret clearing, dropdowns, exact payload, result link, reload/recovery, next article, mobile layout. No real publication.')


if __name__=='__main__':
    main()
