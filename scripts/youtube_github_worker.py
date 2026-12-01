#!/usr/bin/env python3
"""Run one YouTube generation/render/upload job on a GitHub Actions runner."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from automation_hub.youtube_calendar import KST, READY, TAB, read_calendar, select_due, select_next_ready, update_row
from automation_hub.youtube_registry import load_channels
from automation_hub.youtube_github_runtime import enqueue, queue_root, cost_hold_active, check_cost_hold
from gsheets_direct import get_sheets_service


def _run(command: list[str], env: dict[str, str], log_handle) -> None:
    subprocess.run(command, cwd=ROOT, env=env, stdout=log_handle, stderr=subprocess.STDOUT, check=True)


def _state_path(group: str) -> Path:
    return ROOT / "data" / f"bulk_publish_state_{group}.json"


def _update_dashboard(job: dict, status: str, conclusion=None, reason="") -> None:
    path = _state_path(job["state_group"])
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {"status": "polling", "started_at": None, "finished_at": None, "items": []}
    for item in state.get("items", []):
        if item.get("job_id") == job["job_id"]:
            item.update(status=status, conclusion=conclusion, reason=reason)
            break
    items = state.get("items", [])
    if items and all(item.get("status") == "done" for item in items):
        state.update(status="done", finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
    else:
        state["status"] = "polling"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _prepare_history_today(service, spreadsheet_id, now) -> None:
    from pick_knowledge_topic import history_today

    topic = history_today(now)
    cells = [""] * 15
    cells[0] = f"HISTORY-{now:%Y%m%d}"
    cells[1] = now.strftime("%Y-%m-%d %H:%M KST")
    cells[2:4] = ["YouTube Knowledge", "history"]
    cells[5] = "en"
    cells[7] = topic
    cells[12] = READY
    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id, range=f"'{TAB}'!A:O",
        valueInputOption="RAW", insertDataOption="INSERT_ROWS",
        body={"values": [cells]},
    ).execute()


def _prepare_invention_today(service, spreadsheet_id, now) -> None:
    from pick_knowledge_topic import invention_today

    topic = invention_today(now)
    cells = [""] * 15
    cells[0] = f"INVENTION-{now:%Y%m%d}"
    cells[1] = now.strftime("%Y-%m-%d %H:%M KST")
    cells[2:4] = ["YouTube Knowledge", "invention"]
    cells[5] = "en"
    cells[7] = topic
    cells[12] = READY
    try:
        service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id, range=f"'{TAB}'!A:O",
            valueInputOption="RAW", insertDataOption="INSERT_ROWS",
            body={"values": [cells]},
        ).execute()
    except Exception as exc:
        print(f"Warning: append invention row to Sheet failed: {exc}", flush=True)


PLAYLIST_FALLBACK_TOPICS: dict[str, tuple[str, ...]] = {
    "globalmusic": (
        "Warm French & Japanese Acoustic Cafe Love Songs for a Quiet Evening",
        "Parisian Terrace Acoustic Romance for Late Night Coffee & Reading",
        "Soft Kyoto & Paris Cafe Chanson Melodies for Rainy Afternoon Calm",
        "Gentle Acoustic Guitar & Piano Love Songs by the Window",
        "Candlelit European Cafe Acoustic Ballads for Slow Evenings",
        "Tender Sunset Romantic Cafe Playlist for Unwinding After Work",
        "Timeless Bistro Love Songs & Soft Jazz for Peaceful Nights",
    ),
    "mbb": (
        "Mozart, Bach & Beethoven Piano Masterpieces for Deep Focus and Study",
        "Gentle Classical Piano & Chamber Sonatas by Mozart for Reading",
        "Bach Prelude & Fugue Classics for Calm Morning Concentration",
        "Beethoven Moonlight & Peaceful Adagios for Evening Relaxation",
        "Vienna Study Hall Classical Piano Works by Mozart & Beethoven",
        "Quiet Baroque & Classical Instrumental Pieces for Productive Work",
        "Timeless Classical Solo Piano Collection for Restful Reflection",
    ),
    "starbucks": (
        "Cozy Autumn Coffeehouse Vibes with Warm Jazz and Rain",
        "Morning Espresso Bar Acoustic Jazz & Smooth Coffeehouse Beats",
        "Rainy Window Cafe Jazz & Bossa Nova for Focus and Study",
        "Warm Roastery Acoustic Guitar & Soft Piano Coffeehouse Session",
        "Afternoon Corner Cafe Instrumental Jazz for Reading & Writing",
        "Evening Coffeehouse Lounge Jazz & Mellow Acoustic Melodies",
        "Weekend Brunch Cafe Jazz Vibes & Gentle Warm Rhythm",
    ),
    "kpop": (
        "Gentle Korean Acoustic Pop Ballads for a Calm Evening",
        "Seoul Night Cafe Soft K-Pop Acoustic Guitar & Piano Playlist",
        "Warm Korean Indie & Acoustic Pop Songs for Study and Coffee",
        "Peaceful Rainy Day Seoul Cafe K-Acoustic Melodies",
        "Late Night Korean Acoustic Vocals & Soft Cafe Ballads",
        "Sunny Morning Seoul Coffeehouse K-Pop Acoustic Vibes",
        "Dreamy Korean Acoustic Lounge Songs for Relaxing Unwind",
    ),
    "healing": (
        "Peaceful Nature Ambience for Deep Sleep and Focus",
        "Gentle Forest Rain & Calm Wind Sounds for Stress Relief",
        "Crackling Fireplace & Quiet Night Ambience for Deep Rest",
        "Soft Mountain Temple Bells & Dawn Birdsong for Meditation",
        "Calm Woodland Breeze & Distant Stream for Mindful Study",
        "Warm Cozy Cabin Rainstorm Ambience for Restful Sleep",
        "Serene Morning Forest Birds & Soft Nature Soundscape",
    ),
}


def pick_playlist_fallback_topic(channel_key: str, now: dt.datetime) -> str:
    pool = PLAYLIST_FALLBACK_TOPICS.get(channel_key, ())
    if not pool:
        return f"Relaxing {channel_key} Cafe Playlist"
    return pool[now.timetuple().tm_yday % len(pool)]


def _claim(job: dict) -> tuple[object, str]:
    sid = os.environ["SHEET_ID"]
    service = get_sheets_service()
    channels = {channel.channel_key: channel for channel in load_channels() if channel.enabled}
    settings = service.spreadsheets().values().get(
        spreadsheetId=sid, range="'자동화_유튜브채널'!A1:R20"
    ).execute().get("values", [])
    if not settings or settings[0][:7] != ["channel_key", "channel_type", "display_name", "channel_id", "secret_profile", "workflow", "enabled"]:
        raise RuntimeError("YouTube settings header mismatch")
    sheet_enabled = {row[0] for row in settings[1:] if len(row) >= 7 and row[6] in {"ON", "TRUE", "1"}}
    requested = job.get("channel_key", "")
    enabled = ({requested} if requested else set(channels)) & sheet_enabled
    if requested and requested not in enabled:
        raise RuntimeError(f"YouTube channel is disabled in the control Sheet: {requested}")
    rows = read_calendar(service, sid)
    selector = select_next_ready if job.get("run_now") and requested else select_due
    now = dt.datetime.now(KST)
    if requested == "history" and job.get("run_now"):
        if not any(row["key"] == "history" and row["when"].date() == now.date() for row in rows):
            _prepare_history_today(service, sid, now)
            rows = read_calendar(service, sid)
        today_rows = [row for row in rows if row["key"] == "history" and row["when"].date() == now.date()]
        if len(today_rows) == 1:
            previous = today_rows[0]
            if (previous["status"] == "실패" and not previous["url"]
                    and "[yt-worker:" in previous["notes"] and "[yt-upload:" not in previous["notes"]):
                retained_notes = "\n".join(
                    line for line in previous["notes"].splitlines()
                    if "[yt-calendar:" not in line and "[yt-worker:" not in line
                )
                update_row(service, sid, previous, READY, "", retained_notes)
                rows = read_calendar(service, sid)
    elif requested == "invention":
        if not any(row["key"] == "invention" and row.get("status") == READY for row in rows):
            _prepare_invention_today(service, sid, now)
            rows = read_calendar(service, sid)
    rows = [
        row for row in rows
        if row["key"] != "history" or row["when"].date() == now.date()
    ]
    selected, _ = selector(rows, now, enabled, 1)
    if not selected:
        knowledge_channels = ("nasa", "history", "invention", "silent_era", "retro_reels")
        playlist_channels = tuple(PLAYLIST_FALLBACK_TOPICS)
        if requested in knowledge_channels or requested in playlist_channels:
            if requested in knowledge_channels:
                from pick_knowledge_topic import pick_topic_for_channel
                ctype, clang = "YouTube Knowledge", "en"
                topic_text = pick_topic_for_channel(requested, now)
            else:
                ctype, clang = "YouTube Playlist", "en"
                topic_text = pick_playlist_fallback_topic(requested, now)
            row = {
                "id": f"{requested.upper()}-{now:%Y%m%d}",
                "when": now,
                "type": ctype,
                "key": requested,
                "language": clang,
                "topic": topic_text,
                "status": READY,
                "url": "",
                "notes": "Operator GitHub Actions instant production fallback",
            }
            token = uuid.uuid4().hex
            return row, token
        raise RuntimeError(
            f"CALENDAR_NOT_READY: No eligible calendar row for {requested or 'current due channels'}. "
            "Create/enable a channel calendar entry with a unique topic, valid date, "
            "and READY status before retrying. Do not publish an old episode."
        )
    row = selected[0]
    token = uuid.uuid4().hex
    marker = f"[yt-calendar:{row['id']}:{token}]"
    note = "운영자 GitHub Actions 즉시 제작·공개 요청" if job.get("run_now") else "GitHub Actions 예약 제작·즉시 공개 요청"
    update_row(service, sid, row, "자료수집", "", row["notes"] + f"\n{marker} {note}; 업로드 상태 PUBLIC")
    return row, token


def _playlist(env: dict[str, str], log_handle) -> str:
    upper = env['CHANNEL_KEY'].upper()
    for key in ('CLIENT_ID', 'CLIENT_SECRET', 'REFRESH_TOKEN'):
        value = env.get(f'YOUTUBE_OAUTH_{key}_{upper}', '') or env.get(f'YOUTUBE_OAUTH_{key}', '')
        if value:
            env[f'YOUTUBE_OAUTH_{key}'] = value
    if not env.get('YOUTUBE_OAUTH_CLIENT_ID') and env.get('GOOGLE_OAUTH_CLIENT_ID'):
        env['YOUTUBE_OAUTH_CLIENT_ID'] = env['GOOGLE_OAUTH_CLIENT_ID']
    if not env.get('YOUTUBE_OAUTH_CLIENT_SECRET') and env.get('GOOGLE_OAUTH_CLIENT_SECRET'):
        env['YOUTUBE_OAUTH_CLIENT_SECRET'] = env['GOOGLE_OAUTH_CLIENT_SECRET']

    # Preflight OAuth check before running expensive rendering
    rf_token = env.get('YOUTUBE_OAUTH_REFRESH_TOKEN', '')
    c_id = env.get('YOUTUBE_OAUTH_CLIENT_ID', '')
    c_sec = env.get('YOUTUBE_OAUTH_CLIENT_SECRET', '')
    if rf_token and c_id and c_sec:
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            c = Credentials(token=None, refresh_token=rf_token, token_uri="https://oauth2.googleapis.com/token",
                            client_id=c_id, client_secret=c_sec)
            c.refresh(Request())
            log_handle.write(f"[PREFLIGHT] YouTube OAuth refresh verified for {env['CHANNEL_KEY']}\n")
            log_handle.flush()
        except Exception as exc:
            msg = f"PREFLIGHT_AUTH_FAILED for {env['CHANNEL_KEY']}: {exc}"
            log_handle.write(f"[PREFLIGHT_ERROR] {msg}\n")
            log_handle.flush()
            raise RuntimeError(msg) from exc

    if env['CHANNEL_KEY'] == 'healing':
        env.update(HEALING_VARIANT='sequential', ROOM_RESULT_SOURCE='artifacts/youtube_playlist_result.json')
        _run([sys.executable, 'scripts/healing_motion.py'], env, log_handle)
        return 'artifacts/youtube_playlist_result.json'
    output = ROOT / "playlist_output"
    if output.exists():
        shutil.rmtree(output)
    env.update(AUTO_TOPIC="false", TOPIC_KEYWORD=env["TOPIC"], LANGUAGE_KEYWORD=env.get("LANGUAGE", ""),
               PLAYLIST_VIDEO_GENERATION_ENABLED="true", ROOM_RESULT_SOURCE="artifacts/youtube_playlist_result.json")
    if env["CHANNEL_KEY"] == "globalmusic":
        # CAFE_ROMANTIC uses only owner-approved music and free Pexels photos.
        # Never invoke paid Gemini image generation in this channel's playlist path.
        env.update(
            PLAYLIST_MUSIC_SOURCE=env.get("PLAYLIST_MUSIC_SOURCE", "owner_drive"),
            PLAYLIST_IMAGE_SOURCE="pexels_api",
            PLAYLIST_PAID_API_ENABLED="false",
            GEMINI_API_KEY="",
            CAPTION_TEXT=env.get("CAPTION_TEXT", "French and Japanese love songs for a quiet cafe evening."),
        )
    elif env["CHANNEL_KEY"] == "mbb":
        env.update(
            PLAYLIST_MUSIC_SOURCE=env.get("PLAYLIST_MUSIC_SOURCE", "owner_local"),
            PLAYLIST_IMAGE_SOURCE="pexels_api",
            PLAYLIST_PAID_API_ENABLED="false",
            GEMINI_API_KEY="",
            CAPTION_TEXT=env.get("CAPTION_TEXT", "Masterpieces by Mozart, Bach, and Beethoven for study and relaxation."),
        )
    elif env["CHANNEL_KEY"] == "starbucks":
        env.update(
            PLAYLIST_MUSIC_SOURCE=env.get("PLAYLIST_MUSIC_SOURCE", "owner_library"),
            PLAYLIST_IMAGE_SOURCE="pexels_api",
            PLAYLIST_PAID_API_ENABLED="false",
            GEMINI_API_KEY="",
            CAPTION_TEXT=env.get("CAPTION_TEXT", "Cozy coffeehouse acoustic jazz and ambient coffee vibes."),
        )
    elif env["CHANNEL_KEY"] == "kpop":
        env.update(
            PLAYLIST_MUSIC_SOURCE=env.get("PLAYLIST_MUSIC_SOURCE", "owner_library"),
            PLAYLIST_IMAGE_SOURCE="pexels_api",
            PLAYLIST_PAID_API_ENABLED="false",
            GEMINI_API_KEY="",
            CAPTION_TEXT=env.get("CAPTION_TEXT", "Gentle Korean acoustic pop songs for a peaceful evening."),
        )
    _run([sys.executable, "scripts/youtube_playlist_maker.py"], env, log_handle)
    meta = json.loads((output / "upload_meta.json").read_text(encoding="utf-8"))
    thumbnails = list(output.glob("thumbnail.*"))
    env.update(VIDEO_DRIVE_ID=meta["video_drive_id"], THUMB_DRIVE_ID=meta.get("thumb_drive_id", ""),
               YT_TITLE=meta["title"], YT_DESCRIPTION=meta["description"], YT_TAGS=",".join(meta.get("tags") or []),
               LOCAL_VIDEO_PATH=str(output / "final.mp4"), LOCAL_THUMB_PATH=str(thumbnails[0]) if thumbnails else "")
    _run([sys.executable, "scripts/youtube_calendar_result.py", "upload-start"], env, log_handle)
    _run([sys.executable, "scripts/youtube_publish_approved.py"], env, log_handle)
    return "artifacts/youtube_playlist_result.json"


def _knowledge(env: dict[str, str], log_handle) -> str:
    # Fish is preferred, not mandatory: the shared free TTS engine falls
    # through to locally configured Qwen3 and finally Edge TTS.
    channel = env["CHANNEL_KEY"]
    if channel == "history":
        import datetime as _dt
        from pick_knowledge_topic import history_today, KST
        today = _dt.datetime.now(KST)
        if env.get("EPISODE_DATE") != today.date().isoformat():
            raise RuntimeError("HISTORY_DATE_MISMATCH: History Today must publish an event for today's KST date; do not reuse a past episode")
        env["TOPIC"] = history_today(today)
        env["TOPIC_KEYWORD"] = env["TOPIC"]
    output = ROOT / "curio_longform_output" / channel / "en"
    if output.exists():
        shutil.rmtree(output)
    env.update(CH=channel, ROOM_RESULT_SOURCE="artifacts/youtube_curio_result.json")
    command = ([sys.executable, "scripts/nasa_archive_longform.py"] if channel == "nasa" else
               [sys.executable, "scripts/archive_footage_longform.py", env["TOPIC"], "en", "", channel])
    _run(command, env, log_handle)
    _run([sys.executable, "scripts/youtube_calendar_result.py", "upload-start"], env, log_handle)
    _run([sys.executable, "scripts/curio_upload.py", channel, "en"], env, log_handle)
    return "artifacts/youtube_curio_result.json"


def run_job(job: dict) -> None:
    check_cost_hold(job.get("channel_key", ""))
    _update_dashboard(job, "running")
    log_dir = queue_root() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    result_path = ""
    claimed = False
    try:
        row, token = _claim(job)
        channel = next(c for c in load_channels() if c.channel_key == row["key"])
        env.update(CHANNEL_KEY=row["key"], TOPIC=row["topic"], LANGUAGE=row.get("language", ""),
                   TOPIC_KEYWORD=row["topic"], LANGUAGE_KEYWORD=row.get("language", ""), SCHEDULE_ID=row["id"],
                   EPISODE_DATE=row["when"].date().isoformat(),
                   CLAIM_TOKEN=token, GITHUB_JOB_ID=job["job_id"], WORKER_WORKFLOW="youtube-github-worker")
        result_path = "artifacts/youtube_playlist_result.json" if channel.channel_type == "playlist" else "artifacts/youtube_curio_result.json"
        target = ROOT / result_path
        target.unlink(missing_ok=True)
        with (log_dir / f"{job['job_id']}.log").open("a", encoding="utf-8") as log_handle:
            _run([sys.executable, "scripts/youtube_calendar_result.py", "start"], env, log_handle)
            claimed = True
            result_path = _playlist(env, log_handle) if channel.channel_type == "playlist" else _knowledge(env, log_handle)
            _run([sys.executable, "scripts/youtube_calendar_result.py", "finish", "--result", result_path], env, log_handle)
        _update_dashboard(job, "done", "success", "")
    except Exception as exc:
        if claimed:
            try:
                with (log_dir / f"{job['job_id']}.log").open("a", encoding="utf-8") as log_handle:
                    _run([sys.executable, "scripts/youtube_calendar_result.py", "finish", "--result", result_path], env, log_handle)
            except Exception:
                pass
        _update_dashboard(job, "done", "failure", str(exc)[:500])
        raise


def process_one() -> bool:
    root = queue_root()
    for name in ("pending", "running", "completed", "failed", "logs"):
        (root / name).mkdir(parents=True, exist_ok=True)
    lock_path = root / "worker.lock"
    with lock_path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        pending = sorted((root / "pending").glob("*.json"))
        if not pending:
            return False
        job = json.loads(pending[0].read_text(encoding="utf-8"))
        check_cost_hold(job.get("channel_key", ""))
        source = pending[0]
        running = root / "running" / source.name
        os.replace(source, running)
        job = json.loads(running.read_text(encoding="utf-8"))
        try:
            run_job(job)
        except Exception:
            os.replace(running, root / "failed" / running.name)
            raise
        else:
            os.replace(running, root / "completed" / running.name)
        return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--daemon", action="store_true")
    parser.add_argument("--enqueue-due", action="store_true")
    parser.add_argument("--enqueue-channel", choices=[channel.channel_key for channel in load_channels()])
    args = parser.parse_args()
    if args.enqueue_due:
        try:
            enqueue("", "예약 YouTube 작업", "youtube_scheduler", run_now=False)
        except RuntimeError:
            pass
        return 0
    if args.enqueue_channel:
        channel = next(item for item in load_channels() if item.channel_key == args.enqueue_channel)
        enqueue(channel.channel_key, channel.official_name or channel.display_name,
                f"youtube_{channel.channel_key}", run_now=True)
        if not process_one():
            raise RuntimeError("GitHub worker did not claim the newly enqueued job")
        return 0
    # 2026-11-22: one channel's job failing (e.g. the history channel finding no
    # usable public-domain footage) must not stop every other queued channel.
    # The failed job is already recorded (queue/failed + dashboard); move on to the next one.
    failed_jobs = 0
    while True:
        try:
            worked = process_one()
        except Exception as exc:
            failed_jobs += 1
            print(f"YOUTUBE_JOB_FAILED (continuing with next queued job): {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            if args.daemon:
                time.sleep(3)
                continue
            if failed_jobs >= 5:
                return 1
            continue
        if not args.daemon:
            # Exit non-zero only when jobs failed and nothing succeeded, so a red run still means "nothing published".
            return 1 if (failed_jobs and not worked) else 0
        if not worked:
            time.sleep(3)


if __name__ == "__main__":
    raise SystemExit(main())
