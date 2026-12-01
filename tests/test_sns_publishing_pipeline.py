"""Regression tests for SNS publishing isolation, Gemini fallback, metrics, and OAuth helpers."""
from __future__ import annotations

import io
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


class _FakeHTTPResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._body = json.dumps(payload).encode("utf-8")
        self.status = status

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_meta12_gemini_models_use_verified_chain_and_env_override(monkeypatch):
    import meta_12_publisher as m

    monkeypatch.setenv("META_GEMINI_FREE_MODEL", "gemini-2.5-flash-lite")
    models = m.gemini_models_for("Korean")
    assert models[0] == "gemini-2.5-flash-lite"
    assert "gemini-2.5-flash" in models
    assert "gemini-3.5-flash-lite" in models
    assert "gemini-1.5-flash" not in models
    assert "gemini-1.5-flash-8b" not in models


def test_meta12_generate_uses_header_key_strips_fences_and_falls_back(monkeypatch):
    import meta_12_publisher as m

    monkeypatch.setenv("GEMINI_API_KEY", "FAKE_GEMINI_KEY_123")
    monkeypatch.delenv("GEMINI_API_KEY_2", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_3", raising=False)
    monkeypatch.setenv("META_GEMINI_FREE_MODEL", "gemini-2.5-flash-lite")
    monkeypatch.setattr(m.time, "sleep", lambda *_: None)

    seen_requests = []

    def fake_urlopen(req, timeout=40):
        seen_requests.append((req.full_url, dict(req.header_items())))
        if "gemini-2.5-flash-lite" in req.full_url:
            raise HTTPError(req.full_url, 429, "Rate Limited", {}, io.BytesIO(b""))
        return _FakeHTTPResponse({
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": '```json\n{"caption": "Hello Seoul!", "image_title": "SEOUL TIP", "image_subtitle": "Daily guide"}\n```'
                    }]
                }
            }]
        })

    monkeypatch.setattr(m.urllib.request, "urlopen", fake_urlopen)
    account = next(a for a in m.POLICY["accounts"] if a["key"] == "seoul_jisoo1")
    slot = {"slot_id": "2026-12-01:threads:seoul_jisoo1:1", "date_kst": "2026-12-01"}
    post = m.generate(account, "threads", slot, None)

    assert post["caption"] == "Hello Seoul!"
    assert post["model"] == "gemini-2.5-flash"
    assert all("FAKE_GEMINI_KEY_123" not in url for url, _ in seen_requests)
    assert all(headers.get("X-goog-api-key") == "FAKE_GEMINI_KEY_123" for _, headers in seen_requests)


def test_verify_public_permalink_enforces_exact_id_and_official_host():
    import meta_12_publisher as m

    assert m.verify_public_permalink(
        "threads", "12345", {"id": "12345", "permalink": "https://www.threads.com/@seoul_jisoo1/post/abc"}
    ) == "https://www.threads.com/@seoul_jisoo1/post/abc"

    assert m.verify_public_permalink(
        "instagram", "999", {"id": "999", "permalink": "https://www.instagram.com/p/xyz/"}
    ) == "https://www.instagram.com/p/xyz/"

    with pytest.raises(RuntimeError, match="permalink verification failed"):
        m.verify_public_permalink("threads", "12345", {"id": "wrong", "permalink": "https://www.threads.com/@a/post/b"})

    with pytest.raises(RuntimeError, match="permalink verification failed"):
        m.verify_public_permalink("threads", "12345", {"id": "12345", "permalink": "https://evil.example.com/post/b"})


def test_threads_6_per_account_isolation_and_cross_receipt_dedup(monkeypatch, tmp_path):
    import meta_12_publisher as m
    import threads_6_publisher as t6

    threads_state = tmp_path / "threads_6.json"
    meta12_state = tmp_path / "meta_12.json"
    # korean_sos1 was already published by meta_12_publisher -> must not duplicate.
    meta12_state.write_text(json.dumps({
        "2026-12-01:threads:korean_sos1:1": {"status": "PUBLISHED", "public_url": "https://www.threads.com/@korean_sos1/post/1"}
    }), encoding="utf-8")

    monkeypatch.setattr(t6, "STATE", threads_state)
    monkeypatch.setattr(t6, "META_12_STATE", meta12_state)
    monkeypatch.setattr(t6, "ROOT", tmp_path)
    monkeypatch.setattr(m, "ROOT", tmp_path)
    monkeypatch.setattr(m, "commit", lambda paths, msg: None)
    monkeypatch.setattr(m, "wait_for_container", lambda *a, **kw: None)
    monkeypatch.setenv("THREADS_6_LIVE", "true")
    monkeypatch.setenv("FORCE_NOW", "false")
    monkeypatch.setenv("DRY_RUN", "false")

    # Account 1 (english_sos1): missing token -> skipped
    # Account 2 (japanese_sos1): invalid/401 token -> skipped
    # Account 3 (korean_sos1): already in meta_12 receipts -> skipped (no duplicate)
    # Account 4 (seoul_jisoo1): healthy token -> MUST publish cleanly!
    monkeypatch.delenv("META_THREADS_ENGLISH_SOS1_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("META_THREADS_JAPANESE_SOS1_ACCESS_TOKEN", "BAD_JP_TOKEN")
    monkeypatch.setenv("META_THREADS_KOREAN_SOS1_ACCESS_TOKEN", "GOOD_KR_TOKEN")
    monkeypatch.setenv("META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN", "GOOD_JISOO_TOKEN")

    due_slots = [
        {"slot_id": "2026-12-01:threads:english_sos1:1", "date_kst": "2026-12-01", "account_key": "english_sos1", "platform": "threads", "expected_handle": "english_sos1", "time_kst": "10:00"},
        {"slot_id": "2026-12-01:threads:japanese_sos1:1", "date_kst": "2026-12-01", "account_key": "japanese_sos1", "platform": "threads", "expected_handle": "japanese_sos1", "time_kst": "10:05"},
        {"slot_id": "2026-12-01:threads:korean_sos1:1", "date_kst": "2026-12-01", "account_key": "korean_sos1", "platform": "threads", "expected_handle": "korean_sos1", "time_kst": "10:10"},
        {"slot_id": "2026-12-01:threads:seoul_jisoo1:1", "date_kst": "2026-12-01", "account_key": "seoul_jisoo1", "platform": "threads", "expected_handle": "seoul_jisoo1", "time_kst": "10:15"},
    ]
    monkeypatch.setattr(t6, "select_slots", lambda now, force: due_slots)

    def fake_api(url, token, method="GET", form=None):
        if token == "BAD_JP_TOKEN":
            raise RuntimeError("Meta API HTTP 401")
        if url.endswith("/me?fields=id,username"):
            return {"id": "17841472145325611", "username": "seoul_jisoo1"}
        if url.endswith("/threads") and method == "POST":
            return {"id": "cid_1"}
        if url.endswith("/threads_publish") and method == "POST":
            return {"id": "pid_1"}
        if "/pid_1?fields=id,permalink" in url:
            return {"id": "pid_1", "permalink": "https://www.threads.com/@seoul_jisoo1/post/OK1"}
        raise AssertionError(f"Unexpected API call: {method} {url}")

    monkeypatch.setattr(m, "api", fake_api)
    monkeypatch.setattr(m, "generate", lambda acct, plat, slot, src: {
        "caption": "서울 쇼핑 팁", "image_title": "SEOUL", "image_subtitle": "TIP", "model": "gemini-2.5-flash-lite"
    })

    t6.main()
    saved = json.loads(threads_state.read_text(encoding="utf-8"))
    assert list(saved.keys()) == ["2026-12-01:threads:seoul_jisoo1:1"]
    assert saved["2026-12-01:threads:seoul_jisoo1:1"]["status"] == "PUBLISHED"
    assert saved["2026-12-01:threads:seoul_jisoo1:1"]["public_url"] == "https://www.threads.com/@seoul_jisoo1/post/OK1"


def test_social_public_snapshot_handles_youtube_handle_threads_failure_tiktok_epoch_and_optional_accounts(monkeypatch, tmp_path):
    from scripts import social_public_snapshot as snap

    # 1. TikTok Unix epoch create_time -> YYYY-MM-DD
    assert snap.date_part(1764547200) == "2025-12-01"

    # 2. YouTube @handle resolution via forHandle
    def fake_yt_get_json(url, *, params=None, **kwargs):
        if url.endswith("/youtube/v3/channels") and params.get("forHandle") == "English_SOS1":
            return {
                "items": [{
                    "id": "UC0000000000000000000001",
                    "snippet": {"publishedAt": "2026-01-01T00:00:00Z"},
                    "statistics": {"subscriberCount": "15", "viewCount": "250", "videoCount": "4"},
                    "contentDetails": {"relatedPlaylists": {}},
                }]
            }
        raise AssertionError((url, params))

    monkeypatch.setattr(snap, "get_json", fake_yt_get_json)
    yt = snap.fetch_youtube([{"platform": "YouTube", "handle": "english_sos1", "url": "https://www.youtube.com/@English_SOS1"}], "FAKE_KEY")
    assert yt["youtube|english_sos1"]["status"] == "ok"
    assert yt["youtube|english_sos1"]["subscribers"] == 15

    # 3. Threads API failure must NOT falsely return status="ok"
    def failing_get_json(*args, **kwargs):
        raise RuntimeError("HTTP 401: Invalid OAuth access token")

    monkeypatch.setattr(snap, "get_json", failing_get_json)
    with pytest.raises(RuntimeError, match="HTTP 401"):
        snap.fetch_threads({"platform": "Threads", "handle": "seoul_jisoo"}, {"user_id": "123", "access_token": "BAD"})

    # 4. Malformed SOCIAL_METRICS_AUTH_JSON degrades cleanly without crashing collect()
    inv = tmp_path / "inv.json"
    inv.write_text(json.dumps({
        "accounts": [
            {"platform": "Facebook", "name": "Uncreated Shop", "handle": "", "url": "", "exists": False},
            {"platform": "Instagram", "name": "Seoul Jisoo", "handle": "seoul_jisoo", "url": "https://www.instagram.com/seoul_jisoo/", "exists": True},
        ]
    }), encoding="utf-8")
    monkeypatch.setattr(snap, "INVENTORY_PATH", inv)
    monkeypatch.setattr(snap, "OUTPUT_PATH", tmp_path / "out.json")
    monkeypatch.setattr(snap, "ROOT", tmp_path)
    monkeypatch.setenv("SOCIAL_METRICS_AUTH_JSON", "{not-valid-json")
    result = snap.collect()
    assert result["total_accounts"] == 2
    assert "auth_config_warning" in result
    assert result["platform_status_counts"]["Facebook"]["not_created_or_unverified"] == 1
    assert result["platform_status_counts"]["Instagram"]["auth_needed"] == 1


def test_preflight_allow_incomplete_and_three_facebook_pages(monkeypatch, tmp_path):
    from scripts import facebook_page_preflight as fb_pre
    from scripts import meta_account_preflight as meta_pre

    assert [key for key, _, _ in fb_pre.PAGES] == ["korean_topik", "english", "language"]
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    for _, id_env, tok_env in fb_pre.PAGES:
        monkeypatch.delenv(id_env, raising=False)
        monkeypatch.delenv(tok_env, raising=False)

    monkeypatch.setattr(sys, "argv", ["facebook_page_preflight.py", "--report-path", str(tmp_path / "fb.json"), "--allow-incomplete"])
    assert fb_pre.main() == 0
    assert "korean_topik" in summary.read_text(encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["meta_account_preflight.py", "--report-path", str(tmp_path / "meta.json"), "--allow-incomplete"])
    assert meta_pre.main() == 0


def test_meta_and_tiktok_oauth_helpers_enforce_identity_and_never_leak_tokens(monkeypatch):
    import meta_oauth_helper as meta_helper
    import tiktok_oauth_helper as tt_helper

    # Auth URL generation
    ig_url = meta_helper.build_auth_url("instagram", app_id="12345", state="st1")
    th_url = meta_helper.build_auth_url("threads", app_id="12345", state="st2")
    fb_url = meta_helper.build_auth_url("facebook", app_id="12345", state="st3")
    assert "instagram.com/oauth/authorize" in ig_url
    assert "threads.net/oauth/authorize" in th_url
    assert "facebook.com/v25.0/dialog/oauth" in fb_url

    # Identity mismatch blocked cleanly
    monkeypatch.setattr(meta_helper, "_http_get_json", lambda url, headers=None: (200, {"id": "999", "username": "wrong_handle"}))
    bad = meta_helper.verify_token_identity("threads", "SUPER_SECRET_TOKEN", {"expected_handle": "seoul_jisoo1"})
    assert bad["ok"] is False
    assert bad["status"] == "HANDLE_MISMATCH"
    assert "SUPER_SECRET_TOKEN" not in json.dumps(bad)

    # Exact Facebook page match passes
    monkeypatch.setattr(meta_helper, "_http_get_json", lambda url, headers=None: (200, {"id": "61592457107609", "name": "서울국제대학 SIS-ENGLISH Center"}))
    good_fb = meta_helper.verify_token_identity("facebook", "SECRET_FB_TOKEN", {"expected_page_ids": ["61592457107609"]})
    assert good_fb["ok"] is True
    assert good_fb["resolved_id"] == "61592457107609"
    assert "SECRET_FB_TOKEN" not in json.dumps(good_fb)

    # TikTok PKCE auth URL + handle check
    tt_auth = tt_helper.build_tiktok_auth_url("tt_client_key_1", state="tt_st")
    assert "tiktok.com/v2/auth/authorize" in tt_auth["oauth_url"]
    assert "code_challenge_method=S256" in tt_auth["oauth_url"]

    monkeypatch.setattr(
        tt_helper.urllib.request,
        "urlopen",
        lambda req, timeout=25: _FakeHTTPResponse({"data": {"user": {"open_id": "oid1", "username": "sis_topik", "display_name": "SIS"}}, "error": {"code": "ok"}}),
    )
    ok_tt = tt_helper.verify_tiktok_token("SECRET_TT_TOKEN", "sis_topik")
    assert ok_tt["ok"] is True
    assert "SECRET_TT_TOKEN" not in json.dumps(ok_tt)
    bad_tt = tt_helper.verify_tiktok_token("SECRET_TT_TOKEN", "sis_languagecenter")
    assert bad_tt["ok"] is False
    assert bad_tt["status"] == "HANDLE_MISMATCH"


def test_social_publish_tiktok_brand_isolation_and_redaction(monkeypatch):
    import social_publish as sp

    monkeypatch.setenv("SOCIAL_BRAND", "ENGLISH")
    monkeypatch.setenv("TIKTOK_ACCESS_TOKEN", "TOPIK_SECRET_1")
    monkeypatch.setenv("TIKTOK_ACCESS_TOKEN_ENGLISH", "ENGLISH_SECRET_2")
    assert sp.tiktok_credentials() == "ENGLISH_SECRET_2"

    monkeypatch.delenv("TIKTOK_ACCESS_TOKEN_ENGLISH", raising=False)
    assert sp.tiktok_credentials() == ""

    redacted = sp.sanitize_error("Failed with TOPIK_SECRET_1 and access_token=RAW_TOK")
    assert "TOPIK_SECRET_1" not in redacted
    assert "RAW_TOK" not in redacted
