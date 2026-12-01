import json
import sys
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(sys.platform == 'win32', reason='Production worker uses Linux fcntl; run in GitHub CI')


def test_dashboard_inserts_a_job_when_no_item_exists(monkeypatch, tmp_path):
    from scripts import youtube_github_worker as worker
    monkeypatch.delenv('GITHUB_TOKEN', raising=False)
    monkeypatch.setattr(worker, '_state_path', lambda group: tmp_path / 'dashboard.json')
    worker._update_dashboard({'job_id': 'job1', 'state_group': 'youtube_healing', 'channel_key': 'healing'}, 'done', 'failure', 'blocked')
    state = json.loads((tmp_path / 'dashboard.json').read_text())
    assert state['status'] == 'done'
    assert state['items'][0]['conclusion'] == 'failure'


def test_oauth_failure_blocks_calendar_claim_and_render(monkeypatch, tmp_path):
    from scripts import youtube_github_worker as worker
    from automation_hub.youtube_private_check import CheckFailure
    monkeypatch.setattr(worker, 'check_cost_hold', lambda *_: None)
    monkeypatch.setattr(worker, '_update_dashboard', Mock())
    monkeypatch.setattr(worker, 'queue_root', lambda: tmp_path)
    monkeypatch.setattr(worker, 'authenticate', Mock(side_effect=CheckFailure('invalid_grant')))
    claim = Mock(); render = Mock()
    monkeypatch.setattr(worker, '_claim', claim)
    monkeypatch.setattr(worker, '_playlist', render)
    with pytest.raises(CheckFailure):
        worker.run_job({'job_id': 'job1', 'state_group': 'youtube_healing', 'channel_key': 'healing'})
    claim.assert_not_called(); render.assert_not_called()
    assert worker._update_dashboard.call_args.args[2] == 'failure'
