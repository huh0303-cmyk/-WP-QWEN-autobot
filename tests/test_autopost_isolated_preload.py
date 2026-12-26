import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import autopost_mega


def test_isolated_publish_preloads_only_target_history(monkeypatch):
    sites = [
        {"url": "https://first.example", "theme": "first", "wp_pass_env": "FIRST_TEST_PASS"},
        {"url": "https://second.example", "theme": "second", "wp_pass_env": "SECOND_TEST_PASS"},
    ]
    monkeypatch.setattr(autopost_mega, "SITES_CONFIG", sites)
    monkeypatch.setenv("WP_AUTOPUBLISH_ENABLED", "true")
    monkeypatch.setenv("TARGET_SITE_URL", "https://second.example")
    monkeypatch.delenv("SITE_FILTER_URL", raising=False)
    monkeypatch.delenv("NEWSROOM_REQUIRE_PUBLICATION", raising=False)
    monkeypatch.setenv("FIRST_TEST_PASS", "unused")
    monkeypatch.setenv("SECOND_TEST_PASS", "unused")

    preloaded = []
    checked = []
    monkeypatch.setattr(autopost_mega, "fetch_recent_wp_titles", lambda url, _: preloaded.append(url))
    monkeypatch.setattr(autopost_mega, "is_site_reachable", lambda url: checked.append(url) or False)
    monkeypatch.setattr(autopost_mega, "log", lambda *args: None)
    monkeypatch.setattr(autopost_mega, "flush_log", lambda: None)
    monkeypatch.setattr(autopost_mega, "_log_buf", [])

    autopost_mega.main()

    assert preloaded == ["https://second.example"]
    assert checked == ["https://second.example"]
