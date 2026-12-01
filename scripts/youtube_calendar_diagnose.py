"""Read-only current-date/channel calendar reconciliation; never mutate Sheets."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse, parse_qs
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from automation_hub.youtube_calendar import KST, TAB, READY, channel_key


def safe_video_url(value):
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme != 'https':
        return 'existing_non_youtube_url_requires_review'
    if parsed.hostname == 'youtu.be' and re.fullmatch(r'/[A-Za-z0-9_-]{11}', parsed.path):
        return 'https://youtu.be' + parsed.path
    if parsed.hostname in {'www.youtube.com', 'youtube.com'}:
        vid = parse_qs(parsed.query).get('v', [''])[0]
        if re.fullmatch(r'[A-Za-z0-9_-]{11}', vid):
            return 'https://www.youtube.com/watch?v=' + vid
    if parsed.hostname == 'studio.youtube.com' and re.fullmatch(r'/video/[A-Za-z0-9_-]{11}/edit', parsed.path):
        return 'https://studio.youtube.com' + parsed.path
    return 'existing_non_youtube_url_requires_review'


def summarize_rows(rows, selected_channel, selected_date):
    ids = Counter(str(r[0]) for r in rows if r)
    results = []
    for index, raw in enumerate(rows, 2):
        row = [str(v or '') for v in raw] + [''] * max(0, 15-len(raw))
        if not row[2].startswith('YouTube') or channel_key(row[3]) != selected_channel or row[1][:10] != selected_date:
            continue
        notes = row[14]
        results.append({'row': index, 'schedule_id': row[0], 'date': row[1], 'channel_key': selected_channel,
                        'status': row[12], 'existing_url': safe_video_url(row[13]),
                        'has_worker_claim': '[yt-worker:' in notes,
                        'has_upload_attempt': '[yt-upload:' in notes,
                        'duplicate_id_count': ids[row[0]]})
    for row in results:
        row['ready_unclaimed'] = (row['status'] == READY and not row['existing_url'] and not row['has_worker_claim']
                                  and not row['has_upload_attempt'] and row['duplicate_id_count'] == 1)
    return {'channel_key': selected_channel, 'kst_date': selected_date, 'matching_rows': results,
            'existing_output_or_upload_attempt': any(r['existing_url'] or r['has_upload_attempt'] for r in results),
            'read_only': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--channel', default='history')
    parser.add_argument('--date', default='')
    args = parser.parse_args()
    selected = channel_key(args.channel)
    if not selected:
        raise RuntimeError('Unknown registered channel')
    day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(KST).date()
    from gsheets_direct import get_sheets_service
    service = get_sheets_service()
    rows = service.spreadsheets().values().get(spreadsheetId=os.environ['SHEET_ID'], range="'"+TAB+"'!A2:O").execute().get('values', [])
    print(json.dumps(summarize_rows(rows, selected, day.isoformat()), ensure_ascii=True))


if __name__ == '__main__':
    main()
