"""Optional Playwright UI smoke. All API responses are fixtures; never publishes."""
from pathlib import Path
import json
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.london_site_catalog import content_sites


def main():
    sites = [{k: s.get(k) for k in ('site_id', 'label', 'url', 'categories')}
             for s in content_sites() if s['platform'] == 'wordpress' and s.get('enabled')][:4]
    submissions = []
    with sync_playwright() as p:
        print('Launching isolated headless Chrome', flush=True)
        browser = p.chromium.launch(channel='chrome', headless=True, timeout=15000)
        page = browser.new_page(viewport={'width': 420, 'height': 1100}, device_scale_factor=1)
        page.set_default_timeout(12000)
        page.add_init_script("""window.chrome={storage:{local:{get:async()=>({}),set:async()=>{},remove:async()=>{}},
            session:{get:async()=>({}),set:async()=>{},remove:async()=>{}}};""")
        def respond(route):
            req = route.request
            path = req.url.split('/api/wp-click')[-1]
            if req.method == 'OPTIONS':
                route.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'})
                return
            if path == '/bootstrap':
                data = {'staff': {'name': '화면 검증용 직원', 'can_publish': True}, 'sites': sites}
            elif path == '/jobs' and req.method == 'POST':
                submissions.append(req.post_data_json)
                data = {'job_id': 'wpc-ui-fixture', 'status': 'queued'}
            elif path.startswith('/jobs/'):
                data = {'status': 'published_verified', 'receipt': {'url': sites[0]['url'] + '/ui-test-only',
                         'post_id': 123, 'image_count': 2}}
            else:
                data = {'jobs': []}
            route.fulfill(status=200, content_type='application/json',
                          headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(data))
        page.route('https://control.korea365.org/api/wp-click/**', respond)
        print('Opening local panel with mocked network', flush=True)
        page.goto((ROOT / 'extensions/london-wp-click/panel.html').as_uri())
        page.fill('#access-code', 'test-only-ui-access-code')
        page.click('#connect')
        page.select_option('#site', sites[0]['site_id'])
        page.select_option('#category', sites[0]['categories'][0])
        page.fill('#keyword', '서울 주말 여행 코스와 교통편')
        page.select_option('#image-count', '2')
        page.select_option('#mode', 'publish')
        assert page.locator('#submit').is_enabled()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        (ROOT / 'artifacts').mkdir(exist_ok=True)
        page.screenshot(path=str(ROOT / 'artifacts/wp-click-ui-preview.png'), full_page=True)
        page.click('#submit')
        page.wait_for_function("document.querySelector('#job-state').textContent === '공개 발행 확인'")
        assert submissions[0]['image_count'] == 2
        assert submissions[0]['keyword'] == '서울 주말 여행 코스와 교통편'
        assert page.locator('#result-link').is_visible()
        page.click('#new-job')
        assert page.locator('#submit').is_enabled()
        browser.close()
    print('UI smoke passed: connection, destination, exact keyword/image count, receipt and next job. Fixtures only.', flush=True)


if __name__ == '__main__':
    main()
