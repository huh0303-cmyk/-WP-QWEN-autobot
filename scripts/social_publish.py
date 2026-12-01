#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish generated shorts to selected platforms.
YouTube/Facebook retain private/draft behavior. Instagram/Threads publish through
Meta APIs when META_PUBLISH_ENABLED=true; otherwise report preparation as skipped.
See docs/META_PUBLISHING_SETUP.md for credentials and persistent receipt storage.
"""

import os
import sys
import json
import time
import hashlib
import re
from datetime import datetime, timedelta, timezone

import requests

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

WORKDIR = "topik_quiz_output"

YOUTUBE_OAUTH_CLIENT_ID = os.environ.get("YOUTUBE_OAUTH_CLIENT_ID", "")
YOUTUBE_OAUTH_CLIENT_SECRET = os.environ.get("YOUTUBE_OAUTH_CLIENT_SECRET", "")
YOUTUBE_OAUTH_REFRESH_TOKEN = os.environ.get("YOUTUBE_OAUTH_REFRESH_TOKEN", "")

TIKTOK_ACCESS_TOKEN = os.environ.get("TIKTOK_ACCESS_TOKEN", "")
TIKTOK_PRIVACY_LEVEL = os.environ.get("TIKTOK_PRIVACY_LEVEL") or "SELF_ONLY"

FB_PAGE_ACCESS_TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN", "")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "")

GMAIL_USER = "huh0303@gmail.com"
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

GRAPH_VERSION = os.environ.get("META_GRAPH_API_VERSION", "v25.0").strip() or "v25.0"
SEOULMALL_STORE_URL = "https://influencers.coupang.com/s/seoulshop"


def log(msg):
    print(msg, flush=True)


def sanitize_error(error):
    """Keep credentials out of logs, emails, and uploaded result artifacts."""
    message = str(error)
    for secret in (
        YOUTUBE_OAUTH_CLIENT_ID,
        YOUTUBE_OAUTH_CLIENT_SECRET,
        YOUTUBE_OAUTH_REFRESH_TOKEN,
        TIKTOK_ACCESS_TOKEN,
        os.environ.get("TIKTOK_ACCESS_TOKEN", ""),
        os.environ.get("TIKTOK_ACCESS_TOKEN_TOPIK", ""),
        os.environ.get("TIKTOK_ACCESS_TOKEN_ENGLISH", ""),
        os.environ.get("TIKTOK_ACCESS_TOKEN_LANGUAGE", ""),
        FB_PAGE_ACCESS_TOKEN,
        os.environ.get("FB_PAGE_ACCESS_TOKEN", ""),
        os.environ.get("FB_PAGE_ACCESS_TOKEN_ENGLISH", ""),
        os.environ.get("FB_PAGE_ACCESS_TOKEN_LANGUAGE", ""),
    ):
        if secret:
            message = message.replace(secret, "[REDACTED]")
    return re.sub(r"(?i)(access_token=)[^&\s'\"]+", r"\1[REDACTED]", message)


def send_email(subject, body):
    if os.environ.get("NORMAL_COMPLETION_EMAIL_ENABLED", "false").strip().lower() not in {"1", "true", "yes", "on"}:
        log("normal SNS completion email suppressed; use the CEO control room")
        return
    if not GMAIL_APP_PASSWORD:
        return
    import smtplib
    from email.mime.text import MIMEText

    msg = MIMEText(body, _charset="utf-8")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = GMAIL_USER
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s:
            s.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            s.sendmail(GMAIL_USER, [GMAIL_USER], msg.as_string())
    except Exception as e:
        log(f"   ⚠️ 이메일 발송 실패(무시): {e}")


def platform_copy(meta, platform, max_hashtags=8):
    native = (meta.get("platform_copy") or {}).get(platform) or {}
    tags = " ".join(f"#{h}" for h in native.get("hashtags", [])[:max_hashtags])
    parts = [native.get("hook", ""), native.get("caption", ""), native.get("cta", "")]
    caption = "\n".join(part.strip() for part in parts if part and part.strip())
    rendered = f"{caption}\n\n{tags}".strip()
    # Social platforms do not support an HTML product-card footer.  Keep the
    # storefront CTA explicit, once-only, and at the end of the native copy.
    if SEOULMALL_STORE_URL not in rendered:
        rendered = (rendered + "\n\n인기 상품 모아보기: " + SEOULMALL_STORE_URL +
                    "\n쿠팡 파트너스 활동으로 일정액의 수수료를 받을 수 있습니다.").strip()
    return {"title": native.get("title", "").strip(), "caption": rendered}


def content_fingerprint(meta, platform):
    identity = {"platform": platform, "video": meta.get("public_video_url") or meta.get("video_path"),
                "copy": (meta.get("platform_copy") or {}).get(platform),
                "youtube_title": meta.get("youtube_title") if platform == "youtube" else None}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def recommended_publish_times(meta):
    """Deterministic stagger suggestions; no simultaneous mechanical publishing."""
    created = datetime.fromisoformat(meta["created_at"]) if meta.get("created_at") else datetime.now(timezone.utc)
    offsets = {"youtube": 37, "tiktok": 83, "instagram": 149, "facebook": 221, "threads": 307}
    seed = int(hashlib.sha256((meta.get("youtube_title") or "content").encode()).hexdigest()[:8], 16)
    return {name: (created + timedelta(minutes=minutes + seed % 23)).isoformat() for name, minutes in offsets.items()}


# ════════════════════════════════════════════════════════════
# YouTube Shorts
# ════════════════════════════════════════════════════════════
def language_channel_identity(meta):
    """Resolve language-tagged content to its exact registered YouTube channel."""
    lang = str(meta.get("lang", "")).strip().lower()
    if not lang:
        return None
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root / "config" / "survival_language_channels.json").read_text(encoding="utf-8"))
    matches = [row for row in registry.get("languages", []) if row.get("language_code") == lang]
    if len(matches) != 1 or not matches[0].get("upload_enabled", True):
        raise RuntimeError(f"No unique enabled channel for language={lang!r}")
    channel_id = matches[0].get("channel_id", "")
    if not channel_id.startswith("UC") or len(channel_id) != 24:
        raise RuntimeError(f"Invalid registered channel ID for language={lang}")
    requested = os.environ.get("TARGET_LANG", "").strip().lower()
    if requested and requested != lang:
        raise RuntimeError(f"Content language mismatch: metadata={lang}, TARGET_LANG={requested}")
    secret_name = f"YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_{lang.upper()}"
    refresh = os.environ.get(secret_name, "").strip()
    if not refresh:
        raise RuntimeError(f"Missing {secret_name}; generic OAuth fallback is forbidden")
    return lang, channel_id, refresh


def publish_youtube(video_path, meta):
    identity = language_channel_identity(meta)
    if identity:
        lang, expected_channel, refresh_token = identity
        if not all([YOUTUBE_OAUTH_CLIENT_ID, YOUTUBE_OAUTH_CLIENT_SECRET]):
            return {"ok": False, "skipped": True, "reason": "YouTube OAuth client credentials missing"}
    else:
        if not all([YOUTUBE_OAUTH_CLIENT_ID, YOUTUBE_OAUTH_CLIENT_SECRET, YOUTUBE_OAUTH_REFRESH_TOKEN]):
            return {"ok": False, "skipped": True, "reason": "YOUTUBE_OAUTH_* 시크릿 없음"}
        refresh_token = YOUTUBE_OAUTH_REFRESH_TOKEN
        expected_channel = None

    from google.oauth2.credentials import Credentials

    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_OAUTH_CLIENT_ID,
        client_secret=YOUTUBE_OAUTH_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    service = build("youtube", "v3", credentials=creds)
    if expected_channel:
        mine = service.channels().list(part="id", mine=True).execute().get("items", [])
        actual = [row.get("id", "") for row in mine]
        if len(actual) != 1 or actual[0] != expected_channel:
            raise RuntimeError(f"Language/channel mismatch blocked: lang={lang}, expected={expected_channel}, actual={actual}")

    title = meta.get("youtube_title", "TOPIK Word Quiz")[:100]
    description = (meta.get("youtube_description", "") + "\n\n#Shorts").strip()
    if SEOULMALL_STORE_URL not in description:
        description += ("\n\n인기 상품 모아보기: " + SEOULMALL_STORE_URL +
                        "\n쿠팡 파트너스 활동으로 일정액의 수수료를 받을 수 있습니다.")

    body = {
        "snippet": {"title": title, "description": description, "categoryId": "27"},  # Education
        # 비공개로 업로드만 해둔다 — 실제 공개(퍼블리시)는 사용자가 유튜브 스튜디오에서
        # 검수 후 직접 누른다. 자동화가 공개 버튼까지 누르지 않는다.
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(video_path, resumable=True, chunksize=5 * 1024 * 1024, mimetype="video/mp4")
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    retries = 0
    while response is None:
        try:
            _, response = request.next_chunk(num_retries=0)
        except Exception as e:
            retries += 1
            if retries >= 3:
                raise
            time.sleep(min(2 ** retries, 8))

    video_id = response["id"]
    if expected_channel:
        rows = service.videos().list(part="snippet,status", id=video_id).execute().get("items", [])
        if len(rows) != 1:
            raise RuntimeError(f"Uploaded video {video_id} could not be verified; automatic retry is forbidden")
        video = rows[0]
        actual_channel = video.get("snippet", {}).get("channelId")
        actual_privacy = video.get("status", {}).get("privacyStatus")
        if actual_channel != expected_channel or actual_privacy != "private":
            raise RuntimeError(f"Post-upload verification failed: expected {expected_channel}/private, got {actual_channel}/{actual_privacy}")
    return {"ok": True, "note": "비공개 업로드 완료 — 스튜디오에서 검수 후 직접 공개 필요",
            "url": f"https://studio.youtube.com/video/{video_id}/edit",
            "channel_id": expected_channel, "language": meta.get("lang")}


# ════════════════════════════════════════════════════════════
# TikTok — Content Posting API v2
# ════════════════════════════════════════════════════════════
def tiktok_credentials():
    """Brand-scoped TikTok OAuth token lookup without cross-account fallback."""
    brand = os.environ.get("SOCIAL_BRAND", "TOPIK").upper()
    if brand not in {"TOPIK", "ENGLISH", "LANGUAGE"}:
        raise ValueError("Unknown SOCIAL_BRAND")
    if brand == "TOPIK":
        return (
            os.environ.get("TIKTOK_ACCESS_TOKEN_TOPIK", "").strip()
            or os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()
            or TIKTOK_ACCESS_TOKEN.strip()
        )
    return os.environ.get(f"TIKTOK_ACCESS_TOKEN_{brand}", "").strip()


def publish_tiktok(video_path, meta):
    token = tiktok_credentials()
    if not token:
        return {"ok": False, "skipped": True, "reason": "TIKTOK_ACCESS_TOKEN 없음"}

    size = os.path.getsize(video_path)
    copy = platform_copy(meta, "tiktok")
    init_body = {
        "post_info": {
            "title": (copy["title"] or copy["caption"])[:150],
            "privacy_level": TIKTOK_PRIVACY_LEVEL,
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
            "video_cover_timestamp_ms": 1000,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": size,
            "chunk_size": size,
            "total_chunk_count": 1,
        },
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    r = requests.post("https://open.tiktokapis.com/v2/post/publish/video/init/",
                       headers=headers, json=init_body, timeout=30)
    r.raise_for_status()
    payload = r.json()
    api_err = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(api_err, dict) and str(api_err.get("code") or "ok").lower() not in {"ok", "0", "none", ""}:
        raise RuntimeError(f"틱톡 init 오류: {api_err.get('code')}: {str(api_err.get('message') or '')[:200]}")
    data = payload.get("data", {}) if isinstance(payload, dict) else {}
    upload_url = data.get("upload_url")
    publish_id = data.get("publish_id")
    if not upload_url or not publish_id:
        raise RuntimeError(f"틱톡 init 실패: upload_url/publish_id 누락 ({r.text[:300]})")

    with open(video_path, "rb") as f:
        video_bytes = f.read()
    up = requests.put(
        upload_url,
        data=video_bytes,
        headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"},
        timeout=120,
    )
    up.raise_for_status()

    publish_status = None
    try:
        status_resp = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/status/fetch/",
            headers=headers,
            json={"publish_id": publish_id},
            timeout=20,
        )
        if status_resp.ok:
            status_data = status_resp.json().get("data", {})
            publish_status = status_data.get("status")
            if str(publish_status or "").upper() == "FAILED":
                fail_reason = status_data.get("fail_reason") or "unknown"
                raise RuntimeError(f"틱톡 게시 검증 실패: {fail_reason}")
    except RuntimeError:
        raise
    except Exception:
        pass

    note = "" if TIKTOK_PRIVACY_LEVEL == "PUBLIC_TO_EVERYONE" else " (앱 미감사 상태 — 본인 계정 비공개 초안으로만 올라감)"
    result = {"ok": True, "publish_id": publish_id, "note": note.strip()}
    if publish_status:
        result["publish_status"] = publish_status
    return result


# ════════════════════════════════════════════════════════════
# Facebook — Reels
# ════════════════════════════════════════════════════════════
def facebook_page_credentials():
    """Brand-suffixed lookup, matching meta_publish.account()'s convention:
    TOPIK uses the bare FB_PAGE_ACCESS_TOKEN/FB_PAGE_ID names, ENGLISH/
    LANGUAGE use those names with the brand appended - never mixed across
    brands, since each is a different Facebook Page."""
    brand = os.environ.get("SOCIAL_BRAND", "TOPIK").upper()
    if brand not in {"TOPIK", "ENGLISH", "LANGUAGE"}:
        raise ValueError("Unknown SOCIAL_BRAND")
    suffix = "" if brand == "TOPIK" else "_" + brand
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN" + suffix, "")
    page_id = os.environ.get("FB_PAGE_ID" + suffix, "")
    return token, page_id


def publish_facebook(video_path, meta):
    fb_token, fb_page_id = facebook_page_credentials()
    if not all([fb_token, fb_page_id]):
        return {"ok": False, "skipped": True, "reason": "FB_PAGE_ACCESS_TOKEN/FB_PAGE_ID 없음"}

    base = f"https://graph.facebook.com/{GRAPH_VERSION}/{fb_page_id}"
    caption = platform_copy(meta, "facebook")["caption"]

    start = requests.post(f"{base}/video_reels",
                           params={"upload_phase": "start", "access_token": fb_token},
                           timeout=30)
    start.raise_for_status()
    start_data = start.json()
    video_id = start_data["video_id"]
    upload_url = start_data["upload_url"]

    size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        video_bytes = f.read()
    up = requests.post(
        upload_url,
        headers={
            "Authorization": f"OAuth {fb_token}",
            "offset": "0",
            "file_size": str(size),
        },
        data=video_bytes,
        timeout=180,
    )
    up.raise_for_status()

    # DRAFT로 올려두고 실제 게시는 Meta Business Suite에서 사용자가 직접 누른다.
    finish = requests.post(f"{base}/video_reels", params={
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "DRAFT",
        "description": caption,
        "access_token": fb_token,
    }, timeout=30)
    finish.raise_for_status()
    finish_payload = finish.json() if finish.content else {}
    if isinstance(finish_payload, dict) and finish_payload.get("error"):
        err = finish_payload["error"]
        raise RuntimeError(f"Facebook Reels finish 오류: {err.get('code')}: {str(err.get('message', ''))[:180]}")

    return {"ok": True, "note": "초안(DRAFT) 업로드 완료 — Meta Business Suite에서 직접 게시 필요",
            "video_id": video_id, "draft_state": "DRAFT",
            "verified": bool(finish_payload.get("success", True))}


# ════════════════════════════════════════════════════════════
# Instagram / Threads — actual publishing is explicitly enabled by the caller.
def publish_instagram(meta):
    from meta_publish import publish
    return publish("instagram", meta, platform_copy(meta, "instagram")["caption"])


def publish_threads(meta):
    from meta_publish import publish
    return publish("threads", meta, platform_copy(meta, "threads", max_hashtags=3)["caption"])


PLATFORMS = {
    "youtube": lambda video_path, meta: publish_youtube(video_path, meta),
    "tiktok": lambda video_path, meta: publish_tiktok(video_path, meta),
    "facebook": lambda video_path, meta: publish_facebook(video_path, meta),
    "instagram": lambda video_path, meta: publish_instagram(meta),
    "threads": lambda video_path, meta: publish_threads(meta),
}


def main():
    # 인자가 meta json 경로 그대로면(예: health_shorts_output/meta.json) 그걸 바로 쓰고,
    # 아니면 기존 단어퀴즈 방식대로 "언어 코드"로 보고 topik_quiz_output/meta_{lang}.json을 찾는다.
    arg = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TARGET_LANG", "ko")
    if arg.endswith(".json"):
        meta_path = arg
        label = os.path.dirname(meta_path) or arg
    else:
        meta_path = os.path.join(WORKDIR, f"meta_{arg}.json")
        label = arg

    if not os.path.exists(meta_path):
        log(f"❌ {meta_path} 없음 — 먼저 생성 스크립트를 실행해야 함")
        raise SystemExit(1)

    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    publish_times = recommended_publish_times(meta)
    video_path = meta.get("video_path") or os.path.join(os.path.dirname(meta_path), "final.mp4")
    if not os.path.exists(video_path) and os.getenv("SOCIAL_PUBLISH_PLATFORM") not in {"instagram", "threads"}:
        log(f"❌ 영상 파일 없음: {video_path}")
        raise SystemExit(1)

    # 2026-09-04: 통제실의 "이 플랫폼만 지금 발행" 버튼용 — 비우면 기존처럼 5개
    # 전부 시도하고, 하나로 좁히면 그 플랫폼만 시도한다(나머지는 건드리지 않음).
    only_platform = os.environ.get("SOCIAL_PUBLISH_PLATFORM", "").strip().lower()
    platforms = PLATFORMS
    if only_platform:
        if only_platform not in PLATFORMS:
            log(f"❌ 알 수 없는 플랫폼: {only_platform} (선택지: {', '.join(PLATFORMS)})")
            raise SystemExit(1)
        platforms = {only_platform: PLATFORMS[only_platform]}

    if "youtube" in platforms:
        if os.environ.get("TARGET_LANG") and not meta.get("lang"):
            raise RuntimeError("TARGET_LANG is set but language metadata is missing; YouTube upload blocked")
        if meta.get("lang"):
            language_channel_identity(meta)  # exact language/channel preflight

    log(f"게시 시작 — {label}, 영상: {video_path}, 대상: {', '.join(platforms)}")
    results = {}
    state_path = os.path.join(os.path.dirname(meta_path) or WORKDIR, "social_publish_state.json")
    try:
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    for name, fn in platforms.items():
        log(f"  → {name} 게시 중...")
        fingerprint = content_fingerprint(meta, name)
        if name not in {"instagram", "threads"} and state.get(name) == fingerprint:
            result = {"ok": False, "skipped": True, "reason": "동일 플랫폼 중복 콘텐츠 차단"}
            results[name] = result
            log(f"     ⏭️  건너뜀: {result['reason']}")
            continue
        try:
            result = fn(video_path, meta)
        except Exception as e:
            result = {"ok": False, "error": sanitize_error(e)}
        results[name] = result
        result["recommended_publish_at"] = publish_times[name]
        if result.get("ok"):
            state[name] = fingerprint
        if result.get("skipped"):
            log(f"     ⏭️  건너뜀: {result.get('reason')}")
        elif result.get("ok"):
            log(f"     ✅ {result.get('note') or '완료'} — {result.get('url') or result.get('video_id') or result.get('publish_id') or result.get('media_id') or ''}")
        else:
            log(f"     ❌ 실패: {result.get('error')}")

    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

    result_path = os.path.join(os.path.dirname(meta_path) or WORKDIR, f"publish_result_{os.path.basename(meta_path)}")
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    ok_count = sum(1 for r in results.values() if r.get("ok"))
    skip_count = sum(1 for r in results.values() if r.get("skipped"))
    fail_count = len(results) - ok_count - skip_count

    summary_lines = [f"[{label}] {meta.get('youtube_title', '')}", "", "※ 플랫폼별 결과를 확인하세요. Meta published는 공개 게시 완료입니다.", ""]
    for name, r in results.items():
        if r.get("ok"):
            line = f"✅ {name}: {r.get('note') or '완료'}"
            if r.get("url"):
                line += f"\n   {r['url']}"
            if r.get("caption"):
                line += f"\n   영상: {r.get('video_url')}\n   캡션:\n   {r['caption']}"
            summary_lines.append(line)
        elif r.get("skipped"):
            summary_lines.append(f"⏭️ {name}: 스킵 ({r.get('reason')})")
        else:
            summary_lines.append(f"❌ {name}: {r.get('error')}")
    send_email(
        f"[쇼츠 게시 결과] {label} — 성공 {ok_count} / 스킵 {skip_count} / 실패 {fail_count}",
        "\n".join(summary_lines),
    )

    log(f"완료 — 성공 {ok_count} / 스킵 {skip_count} / 실패 {fail_count}")
    # 플랫폼은 독립적으로 끝까지 시도하되, 실제 실패가 하나라도 있으면
    # 워크플로도 실패시켜 실패를 성공으로 기록하지 않는다.
    if fail_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
