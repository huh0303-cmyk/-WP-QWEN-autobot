import importlib
import json
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import meta_system_user as msu  # noqa: E402

PAGES = {"data": [
    {"id": "111", "name": "TOPIK", "access_token": "page-tok-111",
     "instagram_business_account": {"id": "17841410825136018", "username": "korean_sos1"}},
    {"id": "222", "name": "New", "access_token": "page-tok-222"},
]}


def test_instagram_ids_maps_lowercase_username():
    with mock.patch.object(msu, "_get", return_value=PAGES):
        assert msu.instagram_ids("sys") == {"korean_sos1": "17841410825136018"}


def test_page_token_only_for_assigned_page():
    with mock.patch.object(msu, "_get", return_value=PAGES):
        assert msu.page_token("sys", "222") == "page-tok-222"
        assert msu.page_token("sys", "999") == ""


def test_credentials_prefer_system_token_for_instagram_only(monkeypatch):
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", "sys")
    monkeypatch.setenv("META_THREADS_KOREAN_SOS1_ACCESS_TOKEN", "threads-old")
    monkeypatch.setenv("META_INSTAGRAM_KOREAN_SOS1_ACCESS_TOKEN", "ig-old")
    pub = importlib.import_module("meta_12_publisher")
    found, _ = pub.credentials()
    assert found[("instagram", "korean_sos1")][0] == "sys"
    assert found[("threads", "korean_sos1")][0] == "threads-old"


def test_check_never_prints_token(monkeypatch, capsys):
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", "secret-value-xyz")
    chk = importlib.import_module("meta_system_user_check")
    def fake(path, token, **params):
        if path == "/debug_token":
            return {"data": {"is_valid": True, "expires_at": 0, "type": "SYSTEM_USER", "scopes": chk.NEEDED}}
        if path == "/me/accounts":
            return PAGES
        return {}
    monkeypatch.setattr(chk, "_get", fake)
    monkeypatch.setattr(chk, "assigned_pages", lambda t: PAGES["data"])
    code = chk.main()
    out = capsys.readouterr().out
    assert "secret-value-xyz" not in out and "page-tok" not in out
    report = json.loads(out)
    assert report["expires"] == "NEVER" and code == 1  # five accounts not linked yet


def test_known_ids_cover_all_six_handles():
    ids = msu.known_ids()
    for h in ["korean_sos1", "english_sos1", "japanese_sos1", "chinese.sos1", "seoul_jisoo1", "seoul_journal1"]:
        assert ids.get(h, "").isdigit()
