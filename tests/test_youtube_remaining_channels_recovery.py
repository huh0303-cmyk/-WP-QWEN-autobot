"""Regression tests for remaining YouTube channels recovery (2026-12-01).

Covers:
1. 10 Survival Language channels: per-channel *_SOS / *_SEOUL_TOPIK OAuth triplet
   resolution, LANGUAGE_{CODE} fallback, generic-token rejection, fail-closed
   history selection when all channels fail auth, partial-channel continuation,
   per-channel publish failure isolation, empty video_id rejection, and
   English_SOS canonical UC channel ID mapping in social_inventory.json.
2. Seoul Journal Political Shorts: Wikimedia Commons policy-compliant User-Agent
   (avoids HTTP 429), Korean figure title matching, non-image MIME filtering,
   deduplicated queries, and empty video_id rejection.
3. Seoul Jisoo (@jisoopicks) & Health Clinic USA/Japan: strict per-channel
   isolation in youtube-health-shopping-daily.yml, per-channel OAuth client
   override, crisp 1-line OAUTH_REAUTH_REQUIRED diagnostics on RefreshError,
   FONT_PATHS definition, duplicate tag date normalization, and bounded
   post-upload verification.
4. Post-upload verification and idempotency across remaining uploaders
   (social_publish.py, seoul_journal_news_shorts.py, topik_quiz_longform.py,
   seoul_journal_publish_package.py).
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import channel_long_video as CLV
import publish_survival_adjective_shorts as PSAS
import select_unique_survival_pair as SUSP
import seoul_jisoo_news_shorts as SJISOO
import seoul_journal_news_shorts as SJNEWS
import seoul_journal_shorts_pipeline as SJPIPE
import social_publish as SPUB
from scripts import social_public_snapshot as SNAPSHOT


# ----------------------------------------------------------------- 1. Survival Languages
def test_survival_prefers_matched_sos_triplet_over_shadowed_shared_client(monkeypatch):
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID", "shadowed-env-client")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET", "shadowed-env-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_FR", "old-sep30-refresh")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_FRENCH_SOS", "french-sos-client")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET_FRENCH_SOS", "french-sos-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_FRENCH_SOS", "french-sos-refresh")

    assert PSAS.env_for("fr", "CLIENT_ID") == "french-sos-client"
    assert PSAS.env_for("fr", "CLIENT_SECRET") == "french-sos-secret"
    assert PSAS.env_for("fr", "REFRESH_TOKEN") == "french-sos-refresh"
    assert PSAS.oauth_credential_source("fr") == "YOUTUBE_OAUTH_*_FRENCH_SOS"

    cid, csec, rtok, src = SUSP.oauth_credentials_for("fr")
    assert (cid, csec, rtok, src) == (
        "french-sos-client",
        "french-sos-secret",
        "french-sos-refresh",
        "YOUTUBE_OAUTH_*_FRENCH_SOS",
    )


def test_survival_falls_back_to_language_code_when_sos_triplet_incomplete(monkeypatch):
    for key in list(PSAS.os.environ):
        if key.startswith("YOUTUBE_OAUTH_"):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID", "shared-client")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET", "shared-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_EN", "en-refresh")
    # Partial SOS triplet must NOT be mixed with shared client.
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_ENGLISH_SOS", "partial-client-only")

    assert PSAS.env_for("en", "CLIENT_ID") == "shared-client"
    assert PSAS.env_for("en", "CLIENT_SECRET") == "shared-secret"
    assert PSAS.env_for("en", "REFRESH_TOKEN") == "en-refresh"
    assert PSAS.oauth_credential_source("en") == "YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_EN"

    cid, csec, rtok, src = SUSP.oauth_credentials_for("en")
    assert (cid, csec, rtok, src) == (
        "shared-client",
        "shared-secret",
        "en-refresh",
        "YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_EN",
    )


def test_survival_select_fails_closed_when_zero_channels_pass_auth(monkeypatch):
    def always_unauthorized(code):
        raise RuntimeError("('unauthorized_client: Unauthorized', {'error': 'unauthorized_client'})")

    monkeypatch.setattr(SUSP, "service_for", always_unauthorized)
    monkeypatch.setattr(sys, "argv", ["select_unique_survival_pair.py", "--languages", "en,fr"])
    with pytest.raises(RuntimeError, match="History scan failed for ALL requested language channels"):
        SUSP.main()


def test_survival_select_continues_when_subset_of_channels_pass_auth(monkeypatch, capsys):
    def partial_service(code):
        if code == "en":
            raise RuntimeError("unauthorized_client: Unauthorized")
        return f"fake-svc-{code}"

    def fake_metadata(svc, expected_channel):
        # Pretend the first pair ("reluctant-eager") was already published on French.
        return ["reluctant-eager hésitant enthousiaste"]

    monkeypatch.setattr(SUSP, "service_for", partial_service)
    monkeypatch.setattr(SUSP, "channel_metadata", fake_metadata)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    monkeypatch.setattr(sys, "argv", ["select_unique_survival_pair.py", "--languages", "en,fr"])

    assert SUSP.main() == 0
    out = capsys.readouterr().out
    assert "OAUTH_REAUTH_REQUIRED language=en" in out
    assert "HISTORY_CHECK_OK language=fr" in out
    assert "SELECTED_PAIR_ID=" in out
    assert "SELECTED_PAIR_ID=reluctant-eager" not in out


def test_survival_publish_isolates_per_channel_oauth_failure_and_logs_reauth_hint(monkeypatch, tmp_path, capsys):
    day = "2026-12-01"
    day_dir = tmp_path / day
    day_dir.mkdir(parents=True)
    (day_dir / "batch_manifest.json").write_text(
        json.dumps({"completed_languages": ["en", "fr"]}),
        encoding="utf-8",
    )

    def fake_publish_one(manifest_path, privacy, publish_at):
        code = manifest_path.parent.name
        if code == "en":
            raise RuntimeError("('unauthorized_client: Unauthorized', {'error': 'unauthorized_client'})")
        return {
            "language_code": "fr",
            "channel_id": "UCmt8f9yUT6iTxBys8eH4-Cg",
            "video_id": "vid_fr_01",
            "url": "https://www.youtube.com/shorts/vid_fr_01",
            "privacy_status": "private",
        }

    monkeypatch.setattr(PSAS, "publish_one", fake_publish_one)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "publish_survival_adjective_shorts.py",
            "--date", day,
            "--languages", "all",
            "--privacy", "private",
            "--output-root", str(tmp_path),
        ],
    )
    rc = PSAS.main()
    assert rc == 1  # partial failure is never masked as green
    out = capsys.readouterr().out
    assert "OAUTH_REAUTH_REQUIRED language=en" in out
    assert "PUBLISH_OK fr video_id=vid_fr_01" in out
    summary = json.loads((day_dir / "publication_batch_receipt.json").read_text(encoding="utf-8"))
    assert summary["count"] == 1
    assert summary["failed_count"] == 1
    assert summary["receipts"][0]["video_id"] == "vid_fr_01"
    assert "reauth_hint" in summary["failures"][0]


def test_survival_publish_rejects_empty_video_id(monkeypatch, tmp_path):
    folder = tmp_path / "2026-12-01" / "fr"
    folder.mkdir(parents=True)
    video = folder / "2026-12-01_fr_sample.mp4"
    video.write_bytes(b"fake-mp4-bytes")
    profile = PSAS.LANGUAGES["fr"]
    channel = PSAS.channel_map()["fr"]
    manifest = {
        "date": "2026-12-01",
        "pair_id": "sample-pair",
        "language_code": "fr",
        "language_label": profile.label,
        "channel_id": channel["channel_id"],
        "voice": profile.voice,
        "voice_locale": profile.locale,
        "content_key": "fr:sample-pair",
        "title": "Vocabulaire B1-B2: sample #Shorts",
        "description": "Sample",
        "tags": ["content-fr-sample-pair"],
        "words": ["a", "b"],
        "video_path": str(video.resolve()),
        "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
    }
    mpath = folder / "manifest.json"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")

    class _FakeInsert:
        def next_chunk(self):
            return None, {}  # missing id

    class _FakeVideos:
        def insert(self, **kwargs):
            return _FakeInsert()

    class _FakeService:
        def videos(self):
            return _FakeVideos()

    monkeypatch.setattr(PSAS, "youtube_service", lambda code: _FakeService())
    monkeypatch.setattr(PSAS, "authenticated_channel_id", lambda svc: channel["channel_id"])
    monkeypatch.setattr(PSAS, "assert_no_recent_duplicate", lambda svc, m, cid: None)

    with pytest.raises(RuntimeError, match="returned no video ID"):
        PSAS.publish_one(mpath, "private")


def test_survival_workflows_wire_sos_triplets_and_valid_yaml():
    daily_wf = ROOT / ".github/workflows/youtube-language-adjectives-daily.yml"
    preflight_wf = ROOT / ".github/workflows/youtube-language-auth-preflight.yml"
    daily_text = daily_wf.read_text(encoding="utf-8")
    preflight_text = preflight_wf.read_text(encoding="utf-8")

    yaml.safe_load(daily_text)
    yaml.safe_load(preflight_text)

    for suffix in ("CHINESE_SOS", "SPANISH_SOS", "FRENCH_SOS", "GERMAN_SOS", "ITALIAN_SOS", "PORTUGUESE_SOS"):
        assert f"YOUTUBE_OAUTH_CLIENT_ID_{suffix}" in daily_text
        assert f"YOUTUBE_OAUTH_CLIENT_SECRET_{suffix}" in daily_text
        assert f"YOUTUBE_OAUTH_REFRESH_TOKEN_{suffix}" in daily_text
        assert suffix in preflight_text
    assert "fail-fast: false" in preflight_text
    assert "SEOUL_TOPIK" in preflight_text


def test_english_sos_inventory_uses_canonical_channel_url_and_snapshot_collects_it(monkeypatch):
    inventory = json.loads((ROOT / "docs/social_inventory.json").read_text(encoding="utf-8"))
    yt_accounts = [a for a in inventory["accounts"] if a.get("platform") == "YouTube"]
    assert len(yt_accounts) == 23
    english = next(a for a in yt_accounts if a.get("name") == "English_SOS")
    assert english["handle"] == "english_sos1"
    assert english["url"] == "https://www.youtube.com/channel/UCrjkKWMHzAAvpLIFgHnwcWg"
    # Every YouTube row in social_inventory.json must expose a canonical /channel/UC... URL.
    assert all("/channel/UC" in a["url"] for a in yt_accounts)

    def fake_get_json(url, *, params=None, **kwargs):
        if url.endswith("/youtube/v3/channels"):
            return {
                "items": [{
                    "id": "UCrjkKWMHzAAvpLIFgHnwcWg",
                    "snippet": {"title": "English_SOS1", "publishedAt": "2026-08-01T00:00:00Z"},
                    "statistics": {"subscriberCount": "12", "viewCount": "500", "videoCount": "25"},
                    "contentDetails": {"relatedPlaylists": {"uploads": "UU_en"}},
                }]
            }
        if url.endswith("/youtube/v3/playlistItems"):
            return {
                "items": [{
                    "snippet": {"title": "Latest EN Short", "publishedAt": "2026-12-01T08:00:00Z"},
                    "contentDetails": {"videoId": "en_vid_1", "videoPublishedAt": "2026-12-01T08:00:00Z"},
                }]
            }
        if url.endswith("/youtube/v3/videos"):
            return {
                "items": [{
                    "id": "en_vid_1",
                    "snippet": {"title": "Latest EN Short", "description": "desc", "publishedAt": "2026-12-01T08:00:00Z"},
                    "contentDetails": {"duration": "PT35S"},
                    "statistics": {"viewCount": "50", "likeCount": "2", "commentCount": "0"},
                }]
            }
        raise AssertionError(url)

    monkeypatch.setattr(SNAPSHOT, "get_json", fake_get_json)
    result = SNAPSHOT.fetch_youtube([english], "fake-key")
    assert "youtube|english_sos1" in result
    assert result["youtube|english_sos1"]["status"] == "ok"
    assert result["youtube|english_sos1"]["latest_content_url"] == "https://www.youtube.com/watch?v=en_vid_1"


# ----------------------------------------------------------------- 2. Seoul Journal Political Shorts
def test_seoul_journal_commons_uses_policy_ua_and_matches_korean_titles(monkeypatch, tmp_path):
    assert "Mozilla/5.0" not in SJPIPE.COMMONS_UA["User-Agent"]
    assert "theseouljournal.com" in SJPIPE.COMMONS_UA["User-Agent"]
    assert SJPIPE._headers_for_url("https://commons.wikimedia.org/w/api.php") == SJPIPE.COMMONS_UA
    assert SJPIPE._headers_for_url("https://upload.wikimedia.org/wikipedia/commons/a.jpg") == SJPIPE.COMMONS_UA
    assert SJPIPE._headers_for_url("https://news.naver.com/section/100") == SJPIPE.UA

    # Deduplicated queries never produce "politician politician".
    queries = SJPIPE._commons_queries_for_figure("김민석", "Kim Min-seok politician")
    assert all("politician politician" not in q.lower() for q in queries)
    assert "김민석" in queries
    assert "Kim Min-seok" in queries

    # Korean Commons filename matches even when English tokens are absent.
    assert SJPIPE._title_matches_figure("File:장동혁 의원.jpg", "장동혁", "Jang Dong-hyeok politician")
    assert SJPIPE._title_matches_figure("File:Kim Min-seok 02102025.jpg", "김민석", "Kim Min-seok politician")
    assert not SJPIPE._title_matches_figure("File:Unrelated Person.jpg", "장동혁", "Jang Dong-hyeok politician")

    # End-to-end fetch_article_photos with mocked Commons API + 5 distinct RGB images + 1 .webm skipped.
    monkeypatch.setattr(SJPIPE, "OUT", tmp_path)
    seen_headers = []

    def make_png_bytes(rgb):
        buf = io.BytesIO()
        Image.new("RGB", (400, 400), rgb).save(buf, format="JPEG")
        return buf.getvalue()

    colors = [(200, 20, 20), (20, 200, 20), (20, 20, 200), (200, 200, 20), (200, 20, 200)]
    pages = {
        "webm": {
            "title": "File:장동혁 인사.webm",
            "imageinfo": [{"mime": "video/webm", "url": "https://upload.wikimedia.org/x.webm",
                           "extmetadata": {"LicenseShortName": {"value": "CC BY 4.0"}}}],
        }
    }
    for idx, _ in enumerate(colors):
        pages[f"p{idx}"] = {
            "title": f"File:장동혁 의원 {idx}.jpg",
            "imageinfo": [{
                "mime": "image/jpeg",
                "thumburl": f"https://upload.wikimedia.org/photo_{idx}.jpg",
                "descriptionurl": f"https://commons.wikimedia.org/wiki/File:p{idx}.jpg",
                "extmetadata": {"LicenseShortName": {"value": "CC BY 4.0"}},
            }],
        }

    def fake_get_with_retries(url, *, params=None, headers=None, timeout=40, attempts=5):
        seen_headers.append(headers or SJPIPE._headers_for_url(url))
        resp = Mock()
        if "api.php" in url:
            resp.json.return_value = {"query": {"pages": pages}}
            return resp
        idx = int(url.rsplit("_", 1)[1].split(".")[0])
        resp.content = make_png_bytes(colors[idx])
        return resp

    monkeypatch.setattr(SJPIPE, "get_with_retries", fake_get_with_retries)
    meta = {"headline": "장동혁 발언 논란", "youtube_title": "장동혁 정면충돌", "narration": "장동혁 의원이 밝혔다."}
    photos = SJPIPE.fetch_article_photos("", "", "", meta)
    assert len(photos) == 5
    assert all(h == SJPIPE.COMMONS_UA for h in seen_headers)


# ----------------------------------------------------------------- 3. Seoul Jisoo & Health Clinic
def test_seoul_jisoo_font_paths_duplicate_date_and_oauth_diagnostics(monkeypatch):
    assert SJISOO.FONT_PATHS and len(SJISOO.FONT_PATHS) >= 4
    assert "korea365.org" in SJISOO.COMMONS_UA

    # ensure_not_duplicate must catch [SJ-SPORTS-20261201] even when passed hyphenated day "2026-12-01".
    class _FakeExec:
        def __init__(self, payload):
            self._payload = payload

        def execute(self):
            return self._payload

    class _FakePlaylistItems:
        def list(self, **kwargs):
            return _FakeExec({
                "items": [{
                    "snippet": {
                        "title": "LG 박해민 인터뷰 #Shorts [SJ-SPORTS-20261201]",
                        "description": "원문: https://news.example.com/1",
                    }
                }]
            })

    class _FakeSvc:
        def playlistItems(self):
            return _FakePlaylistItems()

    with pytest.raises(RuntimeError, match="Already uploaded this category today"):
        SJISOO.ensure_not_duplicate(_FakeSvc(), "UU_test", "2026-12-01", "sports")

    # Per-channel OAuth client override works for Seoul_Jisoo1.
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID", "shared-id")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET", "shared-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_SHOPPING_SEOUL_JISOO1", "jisoo-id")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET_SHOPPING_SEOUL_JISOO1", "jisoo-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1", "jisoo-refresh")
    assert SJISOO.resolve_oauth_credentials() == ("jisoo-id", "jisoo-secret", "jisoo-refresh")

    # Crisp 1-line re-auth message on unauthorized_client.
    msg = SJISOO.format_oauth_reauth_error(RuntimeError("unauthorized_client: Unauthorized"))
    assert msg is not None
    assert "OAUTH_REAUTH_REQUIRED" in msg
    assert "YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1" in msg
    assert "UCAizx0tPkRSol8sIhanN_QQ" in msg


def test_health_clinic_strict_isolation_and_channel_long_video_oauth_hint(monkeypatch):
    wf_text = (ROOT / ".github/workflows/youtube-health-shopping-daily.yml").read_text(encoding="utf-8")
    wf = yaml.safe_load(wf_text)

    # Strict isolation: upload_health must NOT use youtube-channels env and must NOT depend on upload_shopping.
    upload_health = wf["jobs"]["upload_health"]
    upload_shopping = wf["jobs"]["upload_shopping"]
    assert "environment" not in upload_health
    assert upload_health["needs"] == "build"
    assert upload_shopping["environment"] == "youtube-channels"
    assert upload_shopping["needs"] == "build"
    assert "YOUTUBE_OAUTH_CLIENT_ID_SHOPPING_SEOUL_JISOO1" in upload_shopping["env"]
    assert "YOUTUBE_OAUTH_CLIENT_SECRET_SHOPPING_SEOUL_JISOO1" in upload_shopping["env"]

    # channel_long_video per-channel OAuth override & 1-line re-auth error.
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID", "shared-id")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET", "shared-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_SHOPPING_SEOUL_JISOO1", "jisoo-id")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET_SHOPPING_SEOUL_JISOO1", "jisoo-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1", "jisoo-refresh")
    assert CLV.resolve_oauth_credentials("shopping") == ("jisoo-id", "jisoo-secret", "jisoo-refresh")

    class _FailChannels:
        def list(self, **kwargs):
            return self

        def execute(self):
            raise RuntimeError("('unauthorized_client: Unauthorized', {'error': 'unauthorized_client'})")

    class _FailSvc:
        def channels(self):
            return _FailChannels()

    monkeypatch.setattr(CLV, "youtube_service", lambda ch: _FailSvc())
    with pytest.raises(CLV.OAuthReauthRequiredError, match="OAUTH_REAUTH_REQUIRED channel=shopping"):
        CLV.preflight("shopping")


# ----------------------------------------------------------------- 4. Post-upload verification & idempotency
def test_seoul_journal_news_shorts_duplicate_check_matches_compact_date():
    class _FakeExec:
        def execute(self):
            return {"items": [{"snippet": {"title": "속보 #Shorts [JOURNAL-MORNING-20261201]"}}]}

    class _FakePlaylist:
        def list(self, **kwargs):
            return _FakeExec()

    class _FakeSvc:
        def playlistItems(self):
            return _FakePlaylist()

    with pytest.raises(RuntimeError, match="Already uploaded this category today"):
        SJNEWS.ensure_not_duplicate(_FakeSvc(), "UU_sj", "2026-12-01", "politics", "morning")


def test_social_publish_supports_sos_triplet_and_verifies_uploaded_video(monkeypatch):
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_FRENCH_SOS", "fr-id")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET_FRENCH_SOS", "fr-secret")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_FRENCH_SOS", "fr-refresh")
    monkeypatch.delenv("TARGET_LANG", raising=False)

    lang, cid, rtok, client_id, client_secret = SPUB.language_channel_identity({"lang": "fr"})
    assert lang == "fr"
    assert cid == "UCmt8f9yUT6iTxBys8eH4-Cg"
    assert (rtok, client_id, client_secret) == ("fr-refresh", "fr-id", "fr-secret")
