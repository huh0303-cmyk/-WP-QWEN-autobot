"""Original visible-browser adapters; no API keys or private AI endpoints.

Only opens an app-owned persistent Chrome profile. Users authenticate in the normal
provider UI. No passwords, cookies or tokens are read/exported by this application.
All methods must be called on the same worker thread that owns Playwright.
"""
from __future__ import annotations
import base64
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse

URLS = {'gemini': 'https://gemini.google.com/app', 'chatgpt': 'https://chatgpt.com/'}


class BrowserAI:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.playwright = self.context = None

    def ensure(self):
        if self.context:
            try:
                if self.context.browser and self.context.browser.is_connected():
                    return
                self.context = None
            except Exception:
                self.context = None
        from playwright.sync_api import sync_playwright
        if not self.playwright:
            self.playwright = sync_playwright().start()
        self.context = self.playwright.chromium.launch_persistent_context(
            str(self.folder / 'ai-browser-profile'), channel='chrome', headless=False,
            viewport={'width': 1120, 'height': 820}, accept_downloads=False,
        )

    def open(self, provider):
        if provider not in URLS:
            raise ValueError('지원하지 않는 AI입니다.')
        self.ensure()
        expected = urlparse(URLS[provider]).hostname
        page = next((p for p in self.context.pages if urlparse(p.url).hostname == expected), None)
        if page is None:
            page = self.context.new_page()
            page.goto(URLS[provider], wait_until='domcontentloaded', timeout=45000)
        page.bring_to_front()
        return page

    @staticmethod
    def editor(page, provider):
        selector = ('#prompt-textarea,[contenteditable="true"][data-placeholder]'
                    if provider == 'chatgpt' else
                    'rich-textarea .ql-editor[contenteditable="true"],rich-textarea [contenteditable="true"],textarea[aria-label]')
        return page.locator(selector).filter(visible=True).first

    @staticmethod
    def responses(page, provider):
        return page.locator('[data-message-author-role="assistant"]' if provider == 'chatgpt'
                            else 'model-response')

    @staticmethod
    def active(page, provider):
        selector = ('button[data-testid="stop-button"],button[aria-label="Stop generating"],button[aria-label="생성 중지"]'
                    if provider == 'chatgpt' else
                    'button[aria-label="Stop response"],button[aria-label="응답 중지"],button.stop-button')
        return page.locator(selector).filter(visible=True).count() > 0

    def generate(self, provider, prompt, image=False):
        page = self.open(provider)
        # Create our own fresh conversation, avoiding existing personal conversations.
        page.goto(URLS[provider], wait_until='domcontentloaded', timeout=45000)
        editor = self.editor(page, provider)
        try:
            editor.wait_for(state='visible', timeout=20000)
        except Exception as exc:
            raise RuntimeError('AI 브라우저에서 처음 한 번 로그인한 뒤 다시 실행해 주세요.') from exc
        previous_count = self.responses(page, provider).count()
        old_images = set(page.locator('img').evaluate_all('(xs)=>xs.map(x=>x.currentSrc||x.src)'))
        editor.fill(prompt)
        if provider == 'chatgpt':
            send = page.locator('button[data-testid="send-button"],button[aria-label="Send prompt"],button[aria-label="프롬프트 보내기"]').filter(visible=True).first
        else:
            send = page.locator('button.send-button,button[aria-label="Send message"],button[aria-label="메시지 보내기"],button[aria-label="보내기"]').filter(visible=True).first
        try:
            send.wait_for(state='visible', timeout=10000)
            send.click(timeout=15000)
        except Exception as exc:
            # Do not resubmit automatically: a click may already have reached the service.
            raise RuntimeError('AI 요청 전송 결과를 확인하지 못했습니다. AI 창을 확인해 주세요.') from exc
        deadline, stable, last = time.monotonic() + 300, 0, None
        while time.monotonic() < deadline:
            page.wait_for_timeout(1500)
            responses = self.responses(page, provider)
            if responses.count() <= previous_count:
                continue
            latest = responses.last
            text = latest.inner_text()
            pictures = latest.locator('img').evaluate_all('''(xs)=>xs.filter(x=>x.complete && x.naturalWidth>=256 && x.naturalHeight>=128).map(x=>x.currentSrc||x.src)''')
            pictures = [src for src in dict.fromkeys(pictures) if src not in old_images]
            signature = (text, tuple(pictures))
            if self.active(page, provider) or (not pictures if image else not text.strip()):
                stable = 0
                last = signature
                continue
            stable = stable + 1 if signature == last else 0
            last = signature
            if stable < 3:
                continue
            if image:
                return self.download(page, pictures[-1])
            code = latest.locator('pre code')
            raw = code.last.inner_text() if code.count() == 1 else text
            raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw.strip(), flags=re.I)
            start, end = raw.find('{'), raw.rfind('}')
            try:
                return json.loads(raw[start:end + 1])
            except (ValueError, TypeError) as exc:
                raise RuntimeError('AI 응답을 글 형식으로 읽지 못했습니다. 자동 게시하지 않았습니다.') from exc
        raise RuntimeError('AI 생성 대기시간을 초과했습니다. 이용 한도·로그인·AI 창을 확인해 주세요.')

    def download(self, page, source):
        parsed = urlparse(source)
        allowed = ('googleusercontent.com', 'usercontent.google.com', 'gstatic.com', 'oaiusercontent.com', 'openai.com', 'chatgpt.com')
        if source.startswith('data:image/'):
            raw = source.split(',', 1)[1]
            if len(raw) > 17_000_000:
                raise RuntimeError('이미지가 너무 큽니다.')
            content = base64.b64decode(raw, validate=True)
        elif source.startswith('blob:'):
            raw = page.evaluate('''async (url)=>{const r=await fetch(url);const b=await r.blob();if(b.size>12000000)throw Error('too large');return await new Promise((resolve,reject)=>{const f=new FileReader();f.onload=()=>resolve(f.result);f.onerror=reject;f.readAsDataURL(b)})}''', source)
            content = base64.b64decode(raw.split(',', 1)[1], validate=True)
        elif parsed.scheme == 'https' and any(parsed.hostname == h or str(parsed.hostname).endswith('.' + h) for h in allowed):
            response = self.context.request.get(source, timeout=45000, max_redirects=0)
            if response.status != 200:
                raise RuntimeError('생성 이미지 다운로드를 확인하지 못했습니다.')
            content = response.body()
        else:
            raise RuntimeError('생성 이미지의 출처를 확인하지 못했습니다.')
        if len(content) > 12_000_000:
            raise RuntimeError('이미지가 너무 큽니다.')
        from io import BytesIO
        from PIL import Image, ImageOps
        with Image.open(BytesIO(content)) as original:
            if original.width * original.height > 32_000_000:
                raise RuntimeError('이미지 해상도가 너무 큽니다.')
            resized = ImageOps.exif_transpose(original).convert('RGB')
            resized.thumbnail((1920, 1920))
            output = BytesIO()
            resized.save(output, 'JPEG', quality=90)
        data = output.getvalue()
        return {'data': data, 'sha256': hashlib.sha256(data).hexdigest()}
