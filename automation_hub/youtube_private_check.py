"""Read-only channel audit and an explicitly confirmed, private diagnostic upload.

Only allowlisted status fields leave this process. Never serialize HTTP errors,
credential responses, request headers, or resumable session URLs.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import re
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import requests

from .youtube_registry import load_channels

ROOT = Path(__file__).resolve().parents[1]
STATUS_PATH = "docs/youtube_workflow_status.json"
UPLOAD_SCOPES = {"https://www.googleapis.com/auth/youtube",
                 "https://www.googleapis.com/auth/youtube.upload",
                 "https://www.googleapis.com/auth/youtube.force-ssl"}


def language_audit_channels():
    """Use the existing eight-language runtime credentials, without enabling executors."""
    data = json.loads((ROOT / 'config/survival_language_channels.json').read_text(encoding='utf-8'))
    return [SimpleNamespace(channel_key='language_' + row['language_code'],
                            secret_profile='LANGUAGE_' + row['language_code'].upper(),
                            channel_id=row['channel_id'], official_name=row['series_name'],
                            display_name=row['series_name'])
            for row in data['languages'] if row['language_code'] not in {'ko', 'ja'}]


def supplementary_audit_channels():
    master = json.loads((ROOT / 'config/YOUTUBE_23_CHANNEL_MASTER_LOCK_2026-09-27.json').read_text(encoding='utf-8'))
    profiles = {'ko': 'LANGUAGE_KO', 'ja': 'LANGUAGE_JA', 'shopping': 'SHOPPING_SEOUL_JISOO1'}
    return [SimpleNamespace(channel_key=r['key'], secret_profile=profiles[r['key']], channel_id=r['channel_id'],
                            official_name=r.get('official_name', r['key']), display_name=r.get('official_name', r['key']))
            for rows in master['groups'].values() for r in rows if r['key'] in profiles]


def current_public_identity(channel_id):
    path = ROOT / 'config/youtube_public_identities_2026-12-01.json'
    if not path.is_file():
        return {}
    rows = json.loads(path.read_text(encoding='utf-8')).get('channels', [])
    return next((r for r in rows if r['channel_id'] == channel_id and r.get('status') == 'verified_public_page'), {})


class CheckFailure(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def credentials_for(channel, env=None):
    env = os.environ if env is None else env
    profile = channel.secret_profile
    fields = {}
    for key in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
        value = env.get(f"YOUTUBE_OAUTH_{key}_{profile}", "")
        # Never borrow another channel's refresh token.
        if not value and (key != "REFRESH_TOKEN" or channel.channel_key == "globalmusic"):
            value = env.get(f"YOUTUBE_OAUTH_{key}", "")
        fields[key] = value
    if not all(fields.values()):
        raise CheckFailure("missing_credentials")
    return fields


def authenticate(channel, http=requests):
    fields = credentials_for(channel)
    try:
        response = http.post("https://oauth2.googleapis.com/token", data={
            "client_id": fields["CLIENT_ID"], "client_secret": fields["CLIENT_SECRET"],
            "refresh_token": fields["REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
        data = response.json()
        if not response.ok:
            code = data.get("error")
            raise CheckFailure(code if code in {"invalid_grant", "invalid_client", "unauthorized_client"} else "oauth_rejected")
        token = data.get("access_token")
        if not token:
            raise CheckFailure("oauth_response_invalid")
        if not set(data.get("scope", "").split()).intersection(UPLOAD_SCOPES):
            raise CheckFailure("upload_scope_unverified")
        headers = {"Authorization": "Bearer " + token}
        response = http.get("https://www.googleapis.com/youtube/v3/channels",
                            params={"part": "id", "mine": "true"}, headers=headers, timeout=30)
        if not response.ok:
            raise CheckFailure("identity_scope_or_api_rejected")
        if [item.get("id") for item in response.json().get("items", [])] != [channel.channel_id]:
            raise CheckFailure("channel_identity_mismatch")
        return headers
    except (requests.RequestException, ValueError, KeyError, TypeError):
        raise CheckFailure("oauth_transport_or_response_error") from None


class StatusStore:
    """CAS writes preserve other channels and survive ephemeral runner loss."""
    def __init__(self):
        self.token = os.environ.get("GITHUB_TOKEN", "")
        self.repo = os.environ.get("GITHUB_REPOSITORY", "huh0303-cmyk/-WP-QWEN-autobot")
        self.url = f"https://api.github.com/repos/{self.repo}/contents/{STATUS_PATH}"

    def read(self):
        response = requests.get(self.url, params={"ref": "main"}, headers=self.headers(), timeout=30)
        if response.status_code == 404:
            return {"schema_version": 1, "channels": {}, "private_checks": {}}, None
        if not response.ok:
            raise CheckFailure("dashboard_read_failed")
        item = response.json()
        return json.loads(base64.b64decode(item["content"])), item["sha"]

    def headers(self):
        return {"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json"}

    def write(self, section, key, row):
        if not self.token:
            raise CheckFailure("dashboard_write_token_missing")
        for attempt in range(6):
            if attempt:
                time.sleep(2 * attempt)
            state, sha = self.read()
            state.setdefault(section, {})[key] = row
            state["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
            body = {"message": "data: record sanitized YouTube verification [skip ci]", "branch": "main",
                    "content": base64.b64encode(json.dumps(state, ensure_ascii=False, indent=2).encode()).decode()}
            if sha:
                body["sha"] = sha
            response = requests.put(self.url, headers=self.headers(), json=body, timeout=30)
            if response.status_code in {200, 201}:
                return
            if response.status_code in {401, 403, 404}:
                break
        raise CheckFailure("dashboard_write_failed")


def render_diagnostic(path):
    """Four seconds of original color bars and silence; no external/paid assets."""
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24",
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "4",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-movflags", "+faststart", str(path)], check=True, capture_output=True, timeout=60)
    except FileNotFoundError:
        raise CheckFailure("render_tool_missing") from None
    except (OSError, subprocess.SubprocessError):
        raise CheckFailure("render_failed") from None


def upload_private(channel, path, headers, marker, http=requests):
    try:
        response = http.post("https://www.googleapis.com/upload/youtube/v3/videos",
            params={"uploadType": "resumable", "part": "snippet,status"}, headers={**headers,
                "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(path.stat().st_size)},
            json={"snippet": {"title": "PRIVATE workflow diagnostic " + marker,
                               "description": "Owner-authorized private technical test. Original color bars and silence. Not an editorial episode.",
                               "categoryId": "22"},
                  "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}, timeout=30)
        if not response.ok or not response.headers.get("Location"):
            raise CheckFailure("upload_initialization_rejected")
        # No retry on an ambiguous upload. Session URL is held only in memory.
        with path.open("rb") as video:
            uploaded = http.put(response.headers["Location"], headers={**headers, "Content-Type": "video/mp4"},
                                data=video, timeout=120)
        if not uploaded.ok:
            raise CheckFailure("upload_reconciliation_required")
        video_id = uploaded.json().get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise CheckFailure("upload_reconciliation_required")
        return video_id
    except (requests.RequestException, ValueError, KeyError):
        raise CheckFailure("upload_reconciliation_required") from None


def verify_private(channel, video_id, headers, http=requests):
    for attempt in range(12):
        try:
            response = http.get("https://www.googleapis.com/youtube/v3/videos",
                params={"part": "snippet,status,processingDetails", "id": video_id}, headers=headers, timeout=30)
            if not response.ok:
                raise CheckFailure("post_upload_api_rejected")
            items = response.json().get("items", [])
            if len(items) != 1:
                raise CheckFailure("uploaded_video_unavailable")
            video = items[0]
            if (video.get("id") != video_id or video.get("snippet", {}).get("channelId") != channel.channel_id
                    or video.get("status", {}).get("privacyStatus") != "private"):
                raise CheckFailure("post_upload_identity_or_privacy_mismatch")
            processing = video.get("processingDetails", {}).get("processingStatus")
            if processing == "succeeded":
                return
            if processing in {"failed", "terminated"} or video.get("status", {}).get("uploadStatus") in {"failed", "rejected", "deleted"}:
                raise CheckFailure("youtube_processing_failed")
            if attempt < 11:
                time.sleep(5)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            raise CheckFailure("post_upload_transport_or_response_error") from None
    raise CheckFailure("processing_pending_reconciliation_required")


def check_channel(channel, store, *, canary=False, output=None, audit_section='channels'):
    now = dt.datetime.now(dt.timezone.utc)
    marker = now.astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat() + ":" + channel.channel_key
    row = {"channel_key": channel.channel_key, "channel_id": channel.channel_id,
           "display_name": channel.official_name or channel.display_name,
           "checked_at": now.isoformat(), "stage": "oauth", "status": "running", "private_only": True,
           "run_url": f"https://github.com/{store.repo}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"}
    public_identity = current_public_identity(channel.channel_id)
    if public_identity:
        row.update(display_name=public_identity['title'], handle=public_identity['handle'])
    section = "private_checks" if canary else audit_section
    video_id = None
    upload_attempted = False
    try:
        if canary:
            previous = store.read()[0].get("private_checks", {}).get(channel.channel_key, {})
            # A pending/ambiguous previous upload blocks even across Korea dates.
            if previous.get("upload_attempted") and (previous.get("status") != "verified" or previous.get("publication_key") == marker):
                raise CheckFailure("prior_upload_requires_reconciliation_or_already_verified")
            row["publication_key"] = marker
        headers = authenticate(channel)
        row.update(stage="identity_verified", status="verified")
        store.write(audit_section, channel.channel_key, dict(row))
        if canary:
            row.update(stage="render", status="running")
            store.write(section, channel.channel_key, row)
            output = output or ROOT / "artifacts" / "youtube-private-diagnostic.mp4"
            output.parent.mkdir(parents=True, exist_ok=True)
            render_diagnostic(output)
            row.update(stage="upload_attempted", upload_attempted=True)
            # Durable marker MUST precede the external upload call.
            store.write(section, channel.channel_key, row)
            upload_attempted = True
            video_id = upload_private(channel, output, headers, marker)
            row.update(video_id=video_id, stage="uploaded_private", studio_url=f"https://studio.youtube.com/video/{video_id}/edit")
            store.write(section, channel.channel_key, row)
            verify_private(channel, video_id, headers)
            row.update(stage="post_upload_verified", status="verified", privacy_status="private", processing_status="succeeded")
            store.write(section, channel.channel_key, row)
    except Exception as exc:
        code = exc.code if isinstance(exc, CheckFailure) else "internal_or_transport_error"
        # Do not overwrite the durable receipt when a duplicate invocation is blocked.
        if code == "prior_upload_requires_reconciliation_or_already_verified":
            return {**row, "status": "blocked", "error_code": code}
        row.update(status="reconciliation_required" if upload_attempted else "blocked", error_code=code)
        if video_id:
            row["video_id"] = video_id
        try:
            store.write(section, channel.channel_key, row)
        except Exception:
            row["dashboard_error"] = "status_write_failed"
    return row


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["audit", "language_audit", "supplementary_audit", "private_canary"], default="audit")
    parser.add_argument("--channel", default="healing", choices=[c.channel_key for c in load_channels()])
    args = parser.parse_args()
    if args.mode == "private_canary" and (os.environ.get("CONFIRM_PRIVATE_UPLOAD") != "true" or os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1"):
        raise SystemExit("Private test confirmation required; reruns cannot upload")
    store = StatusStore()
    channels = language_audit_channels() if args.mode == 'language_audit' else load_channels()
    if args.mode == 'supplementary_audit':
        channels = supplementary_audit_channels()
    if args.mode == "private_canary":
        channels = [c for c in channels if c.channel_key == args.channel]
    results = [check_channel(c, store, canary=args.mode == "private_canary",
                             audit_section={'language_audit': 'language_channels', 'supplementary_audit': 'additional_channels'}.get(args.mode, 'channels')) for c in channels]
    path = ROOT / "artifacts" / "youtube-private-check.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=True))
    return 0 if all(r["status"] == "verified" and not r.get("dashboard_error") for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
