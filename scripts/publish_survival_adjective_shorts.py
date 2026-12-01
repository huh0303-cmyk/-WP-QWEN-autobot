#!/usr/bin/env python3
"""Publish generated adjective Shorts with exact-channel verification and receipts."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import hashlib
import time
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from survival_adjective_short import LANGUAGES, channel_map


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "artifacts" / "youtube" / "language-adjectives"

# Per-channel OAuth secret suffix aliases stored in the `youtube-channels`
# GitHub environment (migrated 2026-11-12 with dedicated per-channel OAuth
# client IDs/secrets alongside legacy LANGUAGE_{CODE} refresh tokens).
SOS_SECRET_SUFFIXES: dict[str, str] = {
    "ko": "SEOUL_TOPIK",
    "en": "ENGLISH_SOS",
    "ja": "JAPANESE_SOS",
    "zh": "CHINESE_SOS",
    "vi": "VIETNAMESE_SOS",
    "es": "SPANISH_SOS",
    "fr": "FRENCH_SOS",
    "de": "GERMAN_SOS",
    "it": "ITALIAN_SOS",
    "pt": "PORTUGUESE_SOS",
}


def env_for(code: str, name: str) -> str:
    code_lower = code.strip().lower()
    suffix = f"LANGUAGE_{code_lower.upper()}"
    sos_suffix = SOS_SECRET_SUFFIXES.get(code_lower, "")
    # Prefer a complete per-channel SOS/TOPIK triplet when all three secrets are
    # configured so a rotated environment-level shared CLIENT_ID never breaks
    # channels that already have dedicated credentials.
    if sos_suffix:
        triplet = (
            os.environ.get(f"YOUTUBE_OAUTH_CLIENT_ID_{sos_suffix}", "").strip(),
            os.environ.get(f"YOUTUBE_OAUTH_CLIENT_SECRET_{sos_suffix}", "").strip(),
            os.environ.get(f"YOUTUBE_OAUTH_REFRESH_TOKEN_{sos_suffix}", "").strip(),
        )
        if all(triplet):
            return os.environ[f"YOUTUBE_OAUTH_{name}_{sos_suffix}"].strip()
    # Refresh tokens must be language-specific. The OAuth application client ID
    # and secret are shared safely; exact channel identity is verified separately.
    value = os.environ.get(f"YOUTUBE_OAUTH_{name}_{suffix}", "").strip()
    # Existing channel secrets store the shared OAuth client ID/secret once;
    # refresh tokens remain strictly language-specific to prevent wrong-channel auth.
    if not value and name in {"CLIENT_ID", "CLIENT_SECRET"}:
        value = os.environ.get(f"YOUTUBE_OAUTH_{name}", "").strip()
    if not value:
        raise RuntimeError(f"Missing YOUTUBE_OAUTH_{name}_{suffix}")
    return value


def oauth_credential_source(code: str) -> str:
    code_lower = code.strip().lower()
    sos_suffix = SOS_SECRET_SUFFIXES.get(code_lower, "")
    if sos_suffix and all(
        os.environ.get(f"YOUTUBE_OAUTH_{part}_{sos_suffix}", "").strip()
        for part in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN")
    ):
        return f"YOUTUBE_OAUTH_*_{sos_suffix}"
    return f"YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_{code_lower.upper()}"


def format_oauth_reauth_hint(code: str, channel_id: str, exc: Exception) -> str | None:
    """Return a crisp 1-line owner re-auth hint when a refresh grant fails."""
    text = str(exc)
    lowered = text.casefold()
    error_code = next(
        (key for key in ("unauthorized_client", "invalid_grant", "invalid_client") if key in lowered),
        None,
    )
    if not error_code:
        return None
    code_lower = code.strip().lower()
    sos_suffix = SOS_SECRET_SUFFIXES.get(code_lower, f"LANGUAGE_{code_lower.upper()}")
    source = oauth_credential_source(code_lower)
    return (
        f"OAUTH_REAUTH_REQUIRED language={code_lower} channel_id={channel_id} "
        f"error={error_code} secret={source} "
        f"action=\"Re-authorize channel {channel_id} with the active OAuth client and update "
        f"YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_{code_lower.upper()} "
        f"(or dedicated triplet YOUTUBE_OAUTH_{{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN}}_{sos_suffix}) "
        f"in GitHub env youtube-channels\""
    )


def youtube_service(code: str):
    credentials = Credentials(
        token=None,
        refresh_token=env_for(code, "REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=env_for(code, "CLIENT_ID"),
        client_secret=env_for(code, "CLIENT_SECRET"),
        scopes=None,
    )
    return build("youtube", "v3", credentials=credentials, cache_discovery=False)


def authenticated_channel_id(service) -> str:
    result = service.channels().list(part="id", mine=True).execute().get("items", [])
    if len(result) != 1:
        raise RuntimeError(f"Expected exactly one authenticated YouTube channel, received {len(result)}")
    return result[0]["id"]


def verified_video(service, video_id: str, expected_channel_id: str, expected_privacy: str,
                   expected_publish_at: str | None = None) -> dict:
    rows = service.videos().list(part="snippet,status,processingDetails", id=video_id).execute().get("items", [])
    if len(rows) != 1:
        raise RuntimeError(f"Uploaded video {video_id} is not readable")
    video = rows[0]
    actual_channel = video.get("snippet", {}).get("channelId")
    actual_privacy = video.get("status", {}).get("privacyStatus")
    if actual_channel != expected_channel_id:
        raise RuntimeError(f"Wrong-channel upload blocked: expected {expected_channel_id}, got {actual_channel}")
    if actual_privacy != expected_privacy:
        raise RuntimeError(f"Privacy verification failed: expected {expected_privacy}, got {actual_privacy}")
    if expected_publish_at:
        actual_publish_at = video.get("status", {}).get("publishAt")
        if not actual_publish_at:
            raise RuntimeError(f"Scheduled publish time missing for {video_id}")
        expected = dt.datetime.fromisoformat(expected_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        actual = dt.datetime.fromisoformat(actual_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        if actual != expected:
            raise RuntimeError(f"Scheduled publish time mismatch for {video_id}: expected {expected.isoformat()}, got {actual.isoformat()}")
    return video


def wait_for_verified_video(service, video_id: str, expected_channel_id: str, expected_privacy: str,
                            expected_publish_at: str | None = None) -> dict:
    """Allow YouTube's videos.list index to catch up after insert.

    Never repeat an upload on an ambiguous verification result: that can create
    duplicate public videos. Retry only the read, then fail closed.
    """
    last_error = None
    for attempt in range(8):
        try:
            return verified_video(service, video_id, expected_channel_id, expected_privacy, expected_publish_at)
        except RuntimeError as exc:
            message = str(exc)
            if "is not readable" not in message:
                raise
            last_error = exc
            if attempt < 7:
                time.sleep(2)
    raise RuntimeError(f"Uploaded video {video_id} still not readable after bounded checks: {last_error}")


def make_old_video_private(service, video_id: str, expected_channel_id: str) -> dict:
    rows = service.videos().list(part="snippet,status", id=video_id).execute().get("items", [])
    if len(rows) != 1 or rows[0].get("snippet", {}).get("channelId") != expected_channel_id:
        raise RuntimeError("Replacement target does not belong to the exact authenticated channel")
    old_status = rows[0].get("status", {})
    body_status = {
        key: old_status[key]
        for key in ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids")
        if key in old_status
    }
    body_status["privacyStatus"] = "private"
    service.videos().update(part="status", body={"id": video_id, "status": body_status}).execute()
    last_error = None
    for _ in range(8):
        try:
            verified_video(service, video_id, expected_channel_id, "private")
            break
        except RuntimeError as exc:
            last_error = exc
            time.sleep(2)
    else:
        raise RuntimeError(f"Old video privacy did not converge to private: {last_error}")
    return {"video_id": video_id, "privacy_status": "private"}



def normalized_title(value: str) -> str:
    """Normalize titles for conservative duplicate detection."""
    import re
    import unicodedata
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"#shorts?\b", "", value)
    return re.sub(r"[^\w]+", "", value, flags=re.UNICODE)


def recent_channel_videos(service, channel_id: str, limit: int | None = None) -> list[dict]:
    """Read channel upload history for duplicate audit; limit=None checks the full playlist."""
    channels = service.channels().list(part="contentDetails", id=channel_id).execute().get("items", [])
    if len(channels) != 1:
        raise RuntimeError(f"Cannot resolve uploads playlist for channel {channel_id}")
    playlist_id = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = []
    page_token = None
    while limit is None or len(ids) < limit:
        page_size = 50 if limit is None else min(50, limit - len(ids))
        result = service.playlistItems().list(
            part="contentDetails", playlistId=playlist_id, maxResults=page_size,
            pageToken=page_token,
        ).execute()
        ids.extend(row["contentDetails"]["videoId"] for row in result.get("items", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    videos = []
    for offset in range(0, len(ids), 50):
        result = service.videos().list(part="snippet,statistics,status", id=",".join(ids[offset:offset+50])).execute()
        videos.extend(result.get("items", []))
    return videos


def assert_no_recent_duplicate(service, manifest: dict, channel_id: str) -> None:
    """Block duplicate title, pair ID, or same vocabulary pair on this channel."""
    import re
    import unicodedata
    title_key = normalized_title(manifest["title"])
    pair_id = str(manifest.get("pair_id", "")).strip().casefold()
    words = [str(w).strip().casefold() for w in manifest.get("words", []) if str(w).strip()]
    # Scan the complete uploads playlist, not just the latest 500 videos, so an
    # old pair cannot silently reappear after the catalog cycles.
    rows = recent_channel_videos(service, channel_id, limit=None)
    duplicates = []
    for video in rows:
        snippet = video.get("snippet", {})
        old_title = snippet.get("title", "")
        old_description = snippet.get("description", "")
        old_key = normalized_title(old_title)
        old_text = unicodedata.normalize("NFKC", old_title + " " + old_description).casefold()
        old_tags = " ".join(str(tag) for tag in snippet.get("tags", [])).casefold()
        combined_key = normalized_title(old_title + " " + old_description + " " + old_tags)
        exact_title = bool(title_key and old_key == title_key)
        # New uploads carry a stable semantic content key in both description
        # and tags. Pair IDs also catch older uploads that predate that marker.
        content_key = str(manifest.get("content_key", "")).strip().casefold()
        content_key_match = bool(content_key and content_key in old_text + " " + old_tags)
        pair_in_text = bool(pair_id and (pair_id in old_text or pair_id in old_tags))
        # Compare both words against the full metadata, not title only: title
        # templates differ by language/category and cannot be the sole guard.
        normalized_words = [normalized_title(word) for word in words]
        both_words_in_metadata = len(normalized_words) >= 2 and all(
            word and word in combined_key for word in normalized_words
        )
        if exact_title or content_key_match or pair_in_text or both_words_in_metadata:
            stats = video.get("statistics", {})
            duplicates.append({
                "video_id": video.get("id"),
                "title": old_title,
                "views": int(stats.get("viewCount", 0)),
                "published_at": snippet.get("publishedAt", ""),
                "privacy_status": video.get("status", {}).get("privacyStatus", "unknown"),
                "match_reason": "title" if exact_title else ("content_key" if content_key_match else ("pair_id" if pair_in_text else "word_pair")),
            })
    if duplicates:
        duplicates.sort(key=lambda row: (-row["views"], row["published_at"]))
        raise RuntimeError(
            "Duplicate upload blocked for safety. Existing matching video(s): "
            + json.dumps(duplicates[:10], ensure_ascii=False)
        )

def validate_language_asset(manifest_path: Path, manifest: dict) -> tuple[str, str, Path]:
    """Bind language, canonical channel, voice, asset path and bytes before upload."""
    registry = channel_map()
    code = str(manifest.get("language_code", "")).strip()
    if code not in LANGUAGES or code not in registry:
        raise RuntimeError(f"Unsupported or unregistered language code: {code!r}")
    profile = LANGUAGES[code]
    canonical = registry[code]
    manifest_path = manifest_path.resolve()
    if manifest_path.parent.name != code:
        raise RuntimeError(
            f"Language folder mismatch: manifest is under {manifest_path.parent.name!r}, expected {code!r}"
        )
    if manifest.get("channel_id") != canonical["channel_id"]:
        raise RuntimeError(
            f"Manifest channel mismatch for {code}: expected {canonical['channel_id']}, "
            f"got {manifest.get('channel_id')!r}"
        )
    if manifest.get("language_label") != profile.label:
        raise RuntimeError(f"Language label mismatch for {code}")
    if manifest.get("voice") != profile.voice or manifest.get("voice_locale") != profile.locale:
        raise RuntimeError(
            f"Voice/locale mismatch for {code}: expected {profile.voice}/{profile.locale}"
        )
    if not str(manifest.get("content_key", "")).startswith(f"{code}:"):
        raise RuntimeError(f"Content key does not match language {code}")
    tags = [str(tag).casefold() for tag in manifest.get("tags", [])]
    if not any(tag.startswith(f"content-{code}-") for tag in tags):
        raise RuntimeError(f"Language-specific content tag missing for {code}")
    video_path = Path(manifest.get("video_path", "")).resolve()
    try:
        video_path.relative_to(manifest_path.parent)
    except ValueError:
        raise RuntimeError("Video asset must be inside its language-specific manifest folder")
    expected_prefix = f"{manifest.get('date', '')}_{code}_"
    if not video_path.name.startswith(expected_prefix) or video_path.suffix.lower() != ".mp4":
        raise RuntimeError(
            f"Video filename does not match language/date: expected prefix {expected_prefix!r}, "
            f"got {video_path.name!r}"
        )
    if not video_path.is_file():
        raise FileNotFoundError(video_path)
    expected_hash = str(manifest.get("video_sha256", "")).strip().lower()
    if len(expected_hash) != 64:
        raise RuntimeError("Manifest has no valid video SHA-256; regenerate this language asset")
    actual_hash = hashlib.sha256(video_path.read_bytes()).hexdigest()
    if actual_hash != expected_hash:
        raise RuntimeError("Video bytes changed after language-specific rendering; upload blocked")
    return code, canonical["channel_id"], video_path


def publish_one(manifest_path: Path, privacy: str, publish_at: str | None = None) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    code, expected_channel, video_path = validate_language_asset(manifest_path, manifest)
    receipt_path = manifest_path.with_name("publication_receipt.json")
    service = youtube_service(code)
    mine = authenticated_channel_id(service)
    if mine != expected_channel:
        raise RuntimeError(f"Authenticated channel mismatch for {code}: expected {expected_channel}, got {mine}")
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        verified_video(service, receipt["video_id"], expected_channel, privacy, publish_at)
        return receipt
    # Fail closed if duplicate content is detected on this channel.
    assert_no_recent_duplicate(service, manifest, expected_channel)
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if publish_at:
        if privacy != "private":
            raise RuntimeError("YouTube scheduled videos must be uploaded as private")
        status["publishAt"] = publish_at
    request = service.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": manifest["title"][:100],
                "description": manifest["description"],
                "tags": manifest["tags"],
                "categoryId": "27",
                "defaultLanguage": code if code != "zh" else "zh-Hans",
            },
            "status": status,
        },
        media_body=MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024),
    )
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = str((response or {}).get("id") or "").strip()
    if not video_id:
        raise RuntimeError(f"YouTube upload returned no video ID for {code}; refusing to claim success")
    video = wait_for_verified_video(service, video_id, expected_channel, privacy, publish_at)
    receipt = {
        "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "language_code": code,
        "channel_id": expected_channel,
        "video_id": video_id,
        "url": f"https://www.youtube.com/shorts/{video_id}",
        "privacy_status": video["status"]["privacyStatus"],
        "processing_status": video.get("processingDetails", {}).get("processingStatus"),
        "pair_id": manifest["pair_id"],
        "scheduled_publish_at": video.get("status", {}).get("publishAt"),
    }
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest["publication_status"] = "verified_public" if privacy == "public" else f"verified_{privacy}"
    manifest["publication_receipt"] = str(receipt_path.resolve())
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=dt.date.today().isoformat())
    parser.add_argument("--languages", default="all")
    parser.add_argument("--privacy", choices=("public", "private", "unlisted"), default="public")
    parser.add_argument("--publish-at", help="Schedule publication time as an ISO-8601 timestamp; uploads privately")
    parser.add_argument("--replace-video-id", help="With exactly one language, make this old video private after the corrected upload is public")
    parser.add_argument("--replace-video-ids", help="Comma-separated language:oldVideoId map for a corrected batch")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    root = Path(args.output_root).resolve() / args.date
    batch = json.loads((root / "batch_manifest.json").read_text(encoding="utf-8"))
    codes = batch["completed_languages"] if args.languages == "all" else [v.strip() for v in args.languages.split(",") if v.strip()]
    if args.replace_video_id and len(codes) != 1:
        raise RuntimeError("--replace-video-id requires exactly one language")
    replace_map = {}
    if args.replace_video_ids:
        for item in args.replace_video_ids.split(","):
            code, separator, video_id = item.strip().partition(":")
            if not separator or code not in codes or not video_id:
                raise RuntimeError(f"Invalid replacement mapping: {item}")
            replace_map[code] = video_id
    if args.replace_video_id:
        replace_map[codes[0]] = args.replace_video_id
    receipts = []
    failures = []
    registry = channel_map()
    for code in codes:
        print(f"PUBLISH {code} auth_source={oauth_credential_source(code)}", flush=True)
        try:
            receipt = publish_one(root / code / "manifest.json", args.privacy, args.publish_at)
            receipts.append(receipt)
            print(f"PUBLISH_OK {code} video_id={receipt.get('video_id', '')} url={receipt.get('url', '')}", flush=True)
        except Exception as exc:
            # Fail closed for this language only. Duplicate detection and channel-ID
            # checks remain intact, but one channel must not prevent the other nine
            # independent channels from being processed.
            channel_id = registry.get(code, {}).get("channel_id", "unknown")
            reauth_hint = format_oauth_reauth_hint(code, channel_id, exc)
            failure = {
                "language_code": code,
                "channel_id": channel_id,
                "auth_source": oauth_credential_source(code),
                "error_type": type(exc).__name__,
                "error": str(exc)[:1200],
            }
            if reauth_hint:
                failure["reauth_hint"] = reauth_hint
                print(reauth_hint, flush=True)
            failures.append(failure)
            print(f"PUBLISH_FAILED {code}: {type(exc).__name__}: {str(exc)[:500]}", flush=True)

    for code, old_video_id in replace_map.items():
        receipt = next((row for row in receipts if row.get("language_code") == code), None)
        if receipt is None:
            failures.append({"language_code": code, "error_type": "ReplacementSkipped",
                             "error": "Old video was not changed because the corrected upload was not verified."})
            print(f"REPLACEMENT_SKIPPED {code}: corrected upload not verified", flush=True)
            continue
        if args.privacy != "public":
            failures.append({"language_code": code, "error_type": "ReplacementSkipped",
                             "error": "Old video replacement is allowed only after a verified public corrected upload."})
            print(f"REPLACEMENT_SKIPPED {code}: corrected upload is not public", flush=True)
            continue
        try:
            service = youtube_service(code)
            expected_channel = json.loads((root / code / "manifest.json").read_text(encoding="utf-8"))["channel_id"]
            receipt["replaced_old_video"] = make_old_video_private(service, old_video_id, expected_channel)
        except Exception as exc:
            failures.append({"language_code": code, "error_type": type(exc).__name__, "error": str(exc)[:1200]})
            print(f"REPLACEMENT_FAILED {code}: {type(exc).__name__}: {str(exc)[:500]}", flush=True)

    summary = {"date": args.date, "privacy": args.privacy, "count": len(receipts),
               "failed_count": len(failures), "receipts": receipts, "failures": failures}
    (root / "publication_batch_receipt.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    # Return a failure status if any language failed, while retaining receipts for
    # successes and allowing every independent language to finish its own attempt.
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
