#!/usr/bin/env python3
"""GitHub Actions scheduler for one due YouTube calendar row per run."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from automation_hub.youtube_calendar import KST, read_calendar, select_due
from automation_hub.youtube_registry import load_channels
from automation_hub.youtube_github_runtime import check_cost_hold, enqueue
from gsheets_direct import get_sheets_service
from youtube_github_worker import process_one


def quarantined_channels(status_path: Path, expected: dict[str, str]) -> set[str]:
    """Exclude only exact-ID auth failures until a later successful audit replaces them."""
    try:
        state = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # The worker still performs its own exact-channel preflight.
        return set()
    rows = state.get("channels", {}) if isinstance(state, dict) else {}
    if not isinstance(rows, dict):
        return set()
    auth_errors = {"invalid_grant", "invalid_client", "unauthorized_client", "missing_credentials",
                   "channel_identity_mismatch", "identity_scope_or_api_rejected", "upload_scope_unverified"}
    return {key for key, row in rows.items()
            if isinstance(row, dict) and row.get("channel_id") == expected.get(key)
            and row.get("status") == "blocked" and row.get("error_code") in auth_errors}


def find_due_channel(channel_filter: str = "") -> str:
    """Return the exact enabled channel key for the next due calendar row."""
    spreadsheet_id = os.environ.get("SHEET_ID", "").strip()
    if not spreadsheet_id:
        raise RuntimeError("SHEET_ID is required for the GitHub YouTube scheduler")

    service = get_sheets_service()
    channels = {channel.channel_key: channel for channel in load_channels() if channel.enabled}
    settings = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range="'자동화_유튜브채널'!A1:R20",
    ).execute().get("values", [])
    expected_header = [
        "channel_key", "channel_type", "display_name", "channel_id",
        "secret_profile", "workflow", "enabled",
    ]
    if not settings or settings[0][:7] != expected_header:
        raise RuntimeError("YouTube settings header mismatch")
    sheet_enabled = {
        row[0] for row in settings[1:]
        if len(row) >= 7 and row[6] in {"ON", "TRUE", "1"}
    }
    enabled = set(channels) & sheet_enabled
    isolated = quarantined_channels(ROOT / "docs/youtube_workflow_status.json",
                                    {key: channel.channel_id for key, channel in channels.items()})
    enabled -= isolated
    if isolated:
        print("OAuth-isolated channels (others remain enabled): " + ", ".join(sorted(isolated)))
    from seed_playlist_calendar import seed as seed_playlists
    seed_playlists(service, spreadsheet_id, enabled)
    from seed_knowledge_calendar import seed
    seed(service, spreadsheet_id, enabled)
    today = dt.datetime.now(KST).date().isoformat()
    if 'history' in enabled and not (ROOT / 'config/history_episodes' / f'{today}.json').is_file():
        # Missing editorial evidence must not monopolize the next-due slot and
        # starve all the otherwise healthy channels behind History.
        enabled.remove('history')
        print('HISTORY_WAITING_REVIEWED_PACKAGE: ' + today + '; other channels remain eligible')
        if os.environ.get('GITHUB_TOKEN'):
            from automation_hub.youtube_private_check import StatusStore
            try:
                StatusStore().write('production', 'history', {
                    'channel_key':'history', 'channel_id':channels['history'].channel_id,
                    'status':'blocked', 'error_code':'WAITING_REVIEWED_PACKAGE', 'episode_date':today,
                    'checked_at':dt.datetime.now(dt.timezone.utc).isoformat(),
                    'run_url':f"https://github.com/{os.getenv('GITHUB_REPOSITORY','')}/actions/runs/{os.getenv('GITHUB_RUN_ID','')}"})
            except Exception:
                print('HISTORY_BLOCK_DASHBOARD_SYNC_FAILED; local diagnostic preserved')
    if channel_filter:
        if channel_filter not in channels:
            raise ValueError(f"Unknown YouTube channel key: {channel_filter}")
        enabled &= {channel_filter}
    selected, _ = select_due(
        read_calendar(service, spreadsheet_id),
        dt.datetime.now(KST),
        enabled,
        1,
    )
    return selected[0]["key"] if selected else ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default="", help="Optionally restrict dispatch to one locked channel key")
    parser.add_argument("--select-only", action="store_true", help="Select without claiming; emit workflow output")
    args = parser.parse_args()

    channel_key = find_due_channel(args.channel)
    if args.select_only:
        output = os.environ.get('GITHUB_OUTPUT')
        if output:
            with open(output, 'a', encoding='utf-8') as stream:
                stream.write(f'channel={channel_key}\n')
        print('SELECTED_CHANNEL=' + (channel_key or 'none'))
        return 0
    if not channel_key:
        print(f"No due YouTube calendar row for {args.channel or 'enabled channels'}; no job enqueued.")
        return 0

    # Check the actual selected channel, not an empty scheduler placeholder.
    # This is required for narrowly scoped free-only exceptions during cost hold.
    check_cost_hold(channel_key)
    enqueue(channel_key, "Scheduled YouTube calendar item", f"youtube_{channel_key}", run_now=False)
    if not process_one():
        raise RuntimeError("GitHub scheduler did not process the due calendar row")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
