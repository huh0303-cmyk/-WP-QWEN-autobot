#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Interactive OAuth refresh token renovator with automatic GitHub Secret updates."""
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

CLIENT_CONFIG_PATH = r"C:\Users\huh03\Downloads\client_secret_886253028121-p9t51uqhefjtirpvfljq4pn1buvjvk0b.apps.googleusercontent.com.json"
REPO = "huh0303-cmyk/-WP-QWEN-autobot"
SCOPE = "https://www.googleapis.com/auth/youtube"

CHANNEL_SECRETS = {
    "invention": ("YOUTUBE_OAUTH_REFRESH_TOKEN_INVENTION_TIMES", "UCgNj-yS93A_fOHXXvG49fww", "Invention Times (INVENTION_TV2 / @INVENTION_STORY1)"),
    "silent_era": ("YOUTUBE_OAUTH_REFRESH_TOKEN_SILENT_ERA_TIMES", "UCLvy6kSpC8-7o3hnSrfQ47g", "Silent Era Times (@OLD_HOLLYWOOD1)"),
    "retro_reels": ("YOUTUBE_OAUTH_REFRESH_TOKEN_RETRO_REELS_TIMES", "UCwh49EokdWFJqYFE_zA6XDQ", "Retro Reels Times (@RETRO_USA1)"),
    "history": ("YOUTUBE_OAUTH_REFRESH_TOKEN_HISTORY_TODAY_TIMES", "UCVBvZwodUF4s57KeNicxQ3w", "History Today Times (@HISTORY_TV_TODAY)"),
    "nasa": ("YOUTUBE_OAUTH_REFRESH_TOKEN_NASA_SPACE_TIMES", "UCtNLZO07Oh3UnXPI2CjOgNg", "NASA & Space Times (@NASA_XFILES)"),
    "starbucks": ("YOUTUBE_OAUTH_REFRESH_TOKEN_STARBUCKS", "UC_e-sbLkVgwJNYEeobolNog", "스타벅스바이브-노동요 (@Starbucksvibes)"),
    "kpop": ("YOUTUBE_OAUTH_REFRESH_TOKEN_KPOP", "UCKZsfAWyCmY0jckf4IWZrqw", "Kpop (@kpop_studio7)"),
    "mbb": ("YOUTUBE_OAUTH_REFRESH_TOKEN_MBB", "UC7jOhyMa-FIrzZuea97z1Pw", "카페 모짜르트 (@cafe_mozart)"),
    "healing": ("YOUTUBE_OAUTH_REFRESH_TOKEN_HEALING", "UC7yEsLM-HoXudngrD-4FIqg", "힐링카페 (@cafe_healing1)"),
    "globalmusic": ("YOUTUBE_OAUTH_REFRESH_TOKEN_GLOBALMUSIC", "UCbJfEtsffpgI5MsKkB7BYvQ", "카페로맨틱 (@cafe_romantic)"),
    "seoul_journal": ("SEOUL_JOURNAL_YOUTUBE_OAUTH_REFRESH_TOKEN", "UChRUdHZlXSjftAqBtdDNEWA", "서울저널 (The Seoul Journal)"),
}


def refresh_channel(channel_key: str):
    info = CHANNEL_SECRETS.get(channel_key)
    if not info:
        print(f"Unknown channel: {channel_key}. Available: {list(CHANNEL_SECRETS.keys())}")
        return False

    secret_name, expected_id, expected_title = info

    from google_auth_oauthlib.flow import InstalledAppFlow

    with open(CLIENT_CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    port = 8085
    redirect_uri = f"http://localhost:{port}/"
    flow = InstalledAppFlow.from_client_config(cfg, scopes=[SCOPE], redirect_uri=redirect_uri)
    auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent select_account")

    print(f"\n=======================================================")
    print(f"🎯 갱신 목표 채널: [{expected_title}]")
    print(f"🎯 기대 채널 ID:   {expected_id}")
    print(f"🎯 GitHub Secret:  {secret_name}")
    print(f"=======================================================")
    print(f"구글 로그인 창이 브라우저에서 열립니다.")
    print(f"⚠️ 중요 안내: 브라우저 화면에서 계정 로그인 후,")
    print(f"   [채널 선택 / Choose a channel] 화면이 나오면 반드시:")
    print(f"   👉 [{expected_title}] 채널을 클릭해 주세요!")
    print(f"=======================================================\n")
    print(f"OAuth 인증 URL: {auth_url}\n")
    import webbrowser
    webbrowser.open(auth_url)

    auth_code = None

    class OAuthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            nonlocal auth_code
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            if "code" in qs:
                auth_code = qs["code"][0]
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<h1>[Korea365] Google OAuth authentication successful! You can close this window.</h1><script>setTimeout(window.close, 3000);</script>")
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Failed to capture auth code.")

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("localhost", port), OAuthHandler)
    server.timeout = 180
    print("브라우저에서 로그인 및 승인(Allow)을 대기 중입니다 (타임아웃 3분)...")
    while not auth_code:
        server.handle_request()

    server.server_close()

    if not auth_code:
        print("❌ 인증 코드를 받지 못했습니다.")
        return False

    print("인증 코드 수신 완료. 리프레시 토큰 교환 중...")
    flow.fetch_token(code=auth_code)
    creds = flow.credentials

    if not creds.refresh_token:
        print("⚠️ refresh_token이 수신되지 않았습니다 (이미 승인된 경우 prompt=consent 재확인 필요).")
        return False

    refresh_token = creds.refresh_token
    print(f"✅ 새 Refresh Token 획득 성공!")

    # Verify channel via API
    actual_cid = None
    actual_title = None
    try:
        from googleapiclient.discovery import build
        service = build("youtube", "v3", credentials=creds)
        res = service.channels().list(part="snippet", mine=True).execute()
        items = res.get("items", [])
        if items:
            actual_title = items[0]["snippet"]["title"]
            actual_cid = items[0]["id"]
            print(f"   실제 인증된 유튜브 채널: [{actual_title}] (채널 ID: {actual_cid})")
    except Exception as e:
        print(f"   (채널 조회 경고: {e})")

    # Match check
    if actual_cid and actual_cid != expected_id:
        print(f"\n⚠️ 채널 불일치 감지!")
        print(f"   기대 채널: [{expected_title}] ({expected_id})")
        print(f"   실제 선택: [{actual_title}] ({actual_cid})")
        
        # If it was Seoul Journal, update SEOUL_JOURNAL secret
        if actual_cid == "UChRUdHZlXSjftAqBtdDNEWA":
            print(f"   👉 '서울저널' 채널이 선택되었으므로 SEOUL_JOURNAL_YOUTUBE_OAUTH_REFRESH_TOKEN 시크릿을 갱신합니다.")
            subprocess.run(["gh", "secret", "set", "SEOUL_JOURNAL_YOUTUBE_OAUTH_REFRESH_TOKEN", "-b", refresh_token, "-R", REPO], check=False)
            print(f"   💡 [안내] Invention Times 채널로 갱신하려면, 브라우저 채널 선택 목록에서 Invention Times를 골라 다시 실행해 주세요.")
        else:
            print(f"   👉 다른 채널({actual_title})이 선택되었습니다. 시크릿에 저장할지 여부를 확인해 주세요.")

    # Update target GitHub secret
    print(f"\nGitHub Secret [{secret_name}] 갱신 중...")
    proc = subprocess.run(
        ["gh", "secret", "set", secret_name, "-b", refresh_token, "-R", REPO],
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        print(f"🎉 GitHub Secret [{secret_name}] 갱신 완료!")
        return True
    else:
        print(f"❌ GitHub Secret 갱신 실패: {proc.stderr}")
        return False


if __name__ == "__main__":
    ch = sys.argv[1] if len(sys.argv) > 1 else "invention"
    refresh_channel(ch)
