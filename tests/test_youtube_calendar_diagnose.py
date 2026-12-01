from scripts.youtube_calendar_diagnose import summarize_rows, safe_video_url
from automation_hub.youtube_calendar import READY


def row(identifier='HISTORY-20261201', date='2026-12-01 12:00 KST', channel='history', status=READY, url='', notes=''):
    cells = [''] * 15
    cells[0:4] = [identifier, date, 'YouTube Knowledge', channel]
    cells[12:15] = [status, url, notes]
    return cells


def test_forensic_checks_requested_date_and_channel_without_old_row_index():
    result = summarize_rows([row(date='2026-11-30 12:00 KST'), row(channel='invention'), row()], 'history', '2026-12-01')
    assert len(result['matching_rows']) == 1
    assert result['matching_rows'][0]['row'] == 4
    assert result['read_only'] is True


def test_duplicate_and_upload_markers_never_report_ready():
    values = [row(notes='[yt-worker:abc]\n[yt-upload:abc]'), row()]
    result = summarize_rows(values, 'history', '2026-12-01')
    assert result['existing_output_or_upload_attempt'] is True
    assert all(not x['ready_unclaimed'] for x in result['matching_rows'])


def test_non_video_query_data_is_not_printed():
    assert 'SENSITIVE' not in safe_video_url('https://example.com/?token=SENSITIVE')
    assert safe_video_url('https://studio.youtube.com/video/abcdefghijk/edit?token=SENSITIVE') == 'https://studio.youtube.com/video/abcdefghijk/edit'
