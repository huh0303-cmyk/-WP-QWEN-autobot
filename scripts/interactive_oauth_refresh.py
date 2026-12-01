#!/usr/bin/env python3
"""Repair an exact locked channel; credentials travel only in memory and stdin."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from automation_hub.youtube_registry import load_channels

CLIENT_CONFIG_PATH = Path.home() / "Downloads" / "client_secret_886253028121-p9t51uqhefjtirpvfljq4pn1buvjvk0b.apps.googleusercontent.com.json"
REPO = "huh0303-cmyk/-WP-QWEN-autobot"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]


def save_verified_credentials(channel, creds):
    from googleapiclient.discovery import build
    service = build("youtube", "v3", credentials=creds)
    items = service.channels().list(part="snippet", mine=True).execute().get("items", [])
    if [item.get("id") for item in items] != [channel.channel_id]:
        print(json.dumps({"expected_channel_id": channel.channel_id,
                          "actual_channels": [{"id": i.get("id"), "title": i.get("snippet", {}).get("title")} for i in items]}), flush=True)
        raise RuntimeError("channel_identity_mismatch_no_secrets_saved")
    if not creds.refresh_token:
        raise RuntimeError("missing_refresh_token_no_secrets_saved")
    # Replace the matching client pair too; an unrelated client cannot refresh this token.
    for suffix, value in (("CLIENT_ID", creds.client_id), ("CLIENT_SECRET", creds.client_secret), ("REFRESH_TOKEN", creds.refresh_token)):
        name = f"YOUTUBE_OAUTH_{suffix}_{channel.secret_profile}"
        result = subprocess.run(["gh", "secret", "set", name, "--env", "youtube-channels", "--repo", REPO],
                                input=value, text=True, capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError("github_secret_write_failed_check_partial_update")
    return channel.channel_id


def authorize_channel(channel, config_path=CLIENT_CONFIG_PATH, timeout=1200):
    from google_auth_oauthlib.flow import InstalledAppFlow
    import webbrowser
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if "installed" not in cfg:
        raise RuntimeError("existing_installed_client_required")
    flow = InstalledAppFlow.from_client_config(cfg, scopes=SCOPES)
    captured = {}
    expected_state = None

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            query = parse_qs(urlparse(self.path).query)
            valid = query.get("state", [None])[0] == expected_state
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b'<script>history.replaceState(null,"","/oauth-received");</script><h1>Korea365: authorization received. Exact channel verification is running.</h1>' if valid else b"Invalid authorization state.")
            if valid:
                captured.update(code=query.get("code", [None])[0], error=query.get("error", [None])[0])
        def log_message(self, *_):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 0.2
        flow.redirect_uri = f"http://localhost:{server.server_port}/"
        mapping = json.loads((ROOT / 'config/youtube_oauth_brand_mapping.json').read_text(encoding='utf-8'))
        account_hint = mapping.get('channels', {}).get(channel.channel_key, {}).get('google_account', '')
        hints = {'login_hint': account_hint} if account_hint else {}
        auth_url, expected_state = flow.authorization_url(access_type="offline", prompt="consent select_account", **hints)
        if not webbrowser.open(auth_url):
            raise RuntimeError("owner_browser_open_failed")
        print(f"AUTH_SCREEN_READY channel={channel.channel_key} expected_id={channel.channel_id}", flush=True)
        deadline = time.monotonic() + timeout
        while not captured and time.monotonic() < deadline:
            server.handle_request()
    if not captured.get("code"):
        raise RuntimeError("owner_authorization_incomplete")
    flow.fetch_token(code=captured["code"])
    save_verified_credentials(channel, flow.credentials)
    return {"channel_key": channel.channel_key, "channel_id": channel.channel_id, "status": "verified_and_saved",
            "environment": "youtube-channels", "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("channel", nargs="?", default="history")
    parser.add_argument("--channels", nargs="+")
    parser.add_argument("--client-config", type=Path, default=CLIENT_CONFIG_PATH)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()
    channels = {c.channel_key: c for c in load_channels()}
    selected = args.channels or [args.channel]
    if any(key not in channels for key in selected):
        raise SystemExit("Unsupported or retired channel")
    receipts = []
    output = ROOT / ".local" / "youtube-oauth-repair-status.json"
    output.parent.mkdir(exist_ok=True)
    for key in selected:
        try:
            receipt = authorize_channel(channels[key], args.client_config, args.timeout)
        except Exception as exc:
            # Do not print OAuth/HTTP exception bodies or callback URLs.
            allowed = {"channel_identity_mismatch_no_secrets_saved", "missing_refresh_token_no_secrets_saved",
                       "github_secret_write_failed_check_partial_update", "owner_authorization_incomplete"}
            receipt = {"channel_key": key, "status": "blocked", "error_code": str(exc) if str(exc) in allowed else type(exc).__name__}
        receipts.append(receipt)
        output.write_text(json.dumps(receipts, indent=2), encoding="utf-8")
        print(json.dumps(receipt), flush=True)
        if receipt["status"] != "verified_and_saved":
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
