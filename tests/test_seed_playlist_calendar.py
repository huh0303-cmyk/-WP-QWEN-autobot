from datetime import datetime
from unittest.mock import Mock
import pytest
from scripts import seed_playlist_calendar as planner


def test_missing_playlist_horizon_is_future_only_and_idempotent():
    service=Mock();values=service.spreadsheets.return_value.values.return_value
    stored=[planner.HEADERS.copy()]
    values.get.return_value.execute.side_effect=lambda:{'values':stored}
    def append(**kwargs):
        stored.extend(kwargs['body']['values'])
        return Mock(execute=lambda:{})
    values.append.side_effect=append
    assert planner.seed(service,'fixture',{'globalmusic'})>0
    today=datetime.now(planner.KST).date().isoformat()
    assert all(row[1][:10]>today for row in stored[1:])
    assert all(row[2]=='YouTube Playlist' for row in stored[1:])
    assert planner.seed(service,'fixture',{'globalmusic'})==0
    assert values.append.call_count==1


def test_invalid_header_never_appends():
    service=Mock();values=service.spreadsheets.return_value.values.return_value
    values.get.return_value.execute.return_value={'values':[['bad header']]}
    with pytest.raises(RuntimeError,match='header'):
        planner.seed(service,'fixture',{'globalmusic'})
    values.append.assert_not_called()


def test_disabled_or_nonplaylist_selection_does_not_seed():
    service=Mock();values=service.spreadsheets.return_value.values.return_value
    values.get.return_value.execute.return_value={'values':[planner.HEADERS]}
    assert planner.seed(service,'fixture',{'history'})==0
    values.append.assert_not_called()


def test_weekly_limit_and_existing_future_rows_are_preserved():
    import datetime as dt
    from collections import Counter
    channel=next(r for r in planner.load_channels() if r.channel_key=='globalmusic')
    today=dt.date(2026,12,5)
    output=planner.planned_rows([],today,[channel])
    weeks=Counter(dt.date.fromisoformat(r[1][:10]).isocalendar()[:2] for r in output)
    assert max(weeks.values())<=3
    assert planner.planned_rows(output,today,[channel])==[]
    assert all(r[3]=='globalmusic' and r[12]==planner.READY for r in output)
