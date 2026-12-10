import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import k365_card_shorts as k  # noqa: E402

WORKFLOW = ROOT / ".github" / "workflows" / "k365-daily-card-shorts.yml"
EXPECTED = {
    "globalpick": ("UCDzwab28u621kYJ2AfBKOQQ", "GLOBALPICK365"),
    "klife": ("UCH1NozWpSV5fHiEK3hAhhgA", "KLIFE365"),
    "khealth": ("UCDEOzxqqeGxJTHKm9KTK4HQ", "KHEALTH365"),
    "ktrip": ("UCiZ3ICOVk7W7p5vWeX9OJ7A", "KTRIP365"),
    "kbeauty": ("UCqxL3ZXZzOpVYaGQj8CUqMQ", "KBEAUTY365"),
    "seoul_jisoo": ("UCAizx0tPkRSol8sIhanN_QQ", "SHOPPING_SEOUL_JISOO1"),
}


def test_config_locks_six_channels_ids_and_profiles():
    data = k.load_config()
    got = {c["key"]: (c["channel_id"], c["secret_profile"]) for c in data["channels"]}
    assert got == EXPECTED
    assert data["environment"] == "youtube-channels-2"
    assert data["privacy"] == "private"


def test_ids_match_token_registry():
    reg = json.loads((ROOT / "config" / "youtube_token_only_channels.json").read_text(encoding="utf-8"))
    for row in reg["channels"]:
        assert EXPECTED[row["key"]] == (row["channel_id"], row["secret_profile"])
        assert row["environment"] == "youtube-channels-2"


def test_every_scheduled_cron_maps_to_one_channel_and_avoids_exact_hour():
    data = k.load_config()
    text = WORKFLOW.read_text(encoding="utf-8")
    crons = re.findall(r'cron: "([^"]+)"', text)
    assert len(crons) == 6
    assert {k.channel_for_cron(data, c)["key"] for c in crons} == set(EXPECTED)
    for c in crons:
        assert not c.startswith("0 ")


def test_kst_time_matches_cron():
    for c in k.load_config()["channels"]:
        minute, hour = (int(x) for x in c["cron_utc"].split()[:2])
        kst = (dt.datetime(2026, 1, 1, hour, minute) + dt.timedelta(hours=9)).strftime("%H:%M")
        assert kst == c["kst_time"], c["key"]


def test_workflow_uses_env2_and_all_secret_names():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "environment: youtube-channels-2" in text
    for _, profile in EXPECTED.values():
        for part in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
            name = f"YOUTUBE_OAUTH_{part}_{profile}"
            assert f"{name}: ${{{{ secrets.{name} }}}}" in text


def test_old_seoul_jisoo_schedule_retired():
    text = (ROOT / ".github" / "workflows" / "seoul-jisoo-daily-shorts.yml").read_text(encoding="utf-8")
    assert "schedule:" not in text


def test_seoulmall_store_link_on_every_channel():
    data = k.load_config()
    store = k.shared_store(data)
    assert store == {"title": "SEOULMALL", "url": "https://influencers.coupang.com/s/seoulshop"}
    items = [{"title": "기사 제목", "source": "연합뉴스", "link": "https://n/1"}] * 3
    for c in data["channels"]:
        desc = k.build_description(c, items, "20261210", k.affiliate_picks(c, "20261210"), store)
        assert store["url"] in desc and k.AD_DISCLOSURE in desc


def test_affiliate_links_are_verified_coupang_for_every_channel():
    for c in k.load_config()["channels"]:
        picks = k.affiliate_picks(c, "20261210")
        assert picks or c["key"] == "globalpick", c["key"]
        assert all(p["url"].startswith("https://link.coupang.com/a/") for p in picks)
        assert len({p["url"] for p in picks}) == len(picks)


def test_affiliate_rotation_changes_by_day():
    c = k.channel_by_key(k.load_config(), "kbeauty")
    assert k.affiliate_picks(c, "20261210") != k.affiliate_picks(c, "20261211")


def _rss(items):
    body = "".join(
        f"<item><title>{t} - {s}</title><link>https://news.example/{i}</link>"
        f"<pubDate>{p}</pubDate><source>{s}</source></item>"
        for i, (t, s, p) in enumerate(items)
    )
    return f"<rss><channel>{body}</channel></rss>".encode()


def test_parse_feed_filters_and_prefers_distinct_outlets():
    now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
    fresh = "Thu, 10 Dec 2026 10:00:00 GMT"
    old = "Mon, 01 Dec 2026 10:00:00 GMT"
    xml = _rss([
        ("올리브영 겨울 선크림 판매량 1위 등극", "연합뉴스", fresh),
        ("올리브영 겨울 선크림 판매량 1위 등극 화제", "연합뉴스", fresh),
        ("[포토] 신상 립스틱 출시 행사 현장", "뉴스1", fresh),
        ("다이소 5천원 화장품 품절 대란 이어져", "연합뉴스", fresh),
        ("편의점 겨울 신상 간식 판매 급증했다", "KBS", fresh),
        ("오래된 기사 제목은 제외되어야 합니다", "SBS", old),
        ("쿠션 팩트 신제품 사전 예약 완판 소식", "MBC", fresh),
    ])
    rows = k.parse_feed(xml, now=now)
    assert len(rows) == 3
    assert {r["source"] for r in rows} == {"연합뉴스", "KBS", "MBC"}
    assert all("[포토]" not in r["title"] for r in rows)


def test_description_has_disclosure_sources_and_tag():
    c = k.channel_by_key(k.load_config(), "khealth")
    items = [{"title": f"기사 제목 {i}", "source": "연합뉴스", "link": f"https://n/{i}"} for i in range(3)]
    picks = k.affiliate_picks(c, "20261210")
    desc = k.build_description(c, items, "20261210", picks)
    assert k.AD_DISCLOSURE in desc
    assert "https://www.mfds.go.kr" in desc and "https://www.kdca.go.kr" in desc
    assert "[K365-KHEALTH-20261210]" in desc
    assert all(p["url"] in desc for p in picks)
    assert len(k.build_title(c, items)) <= 100


def test_upload_refuses_without_secrets(monkeypatch):
    pytest.importorskip("googleapiclient")
    c = k.channel_by_key(k.load_config(), "klife")
    for part in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
        monkeypatch.delenv(f"YOUTUBE_OAUTH_{part}_KLIFE365", raising=False)
    with pytest.raises(RuntimeError, match="unavailable"):
        k.youtube_service(c)


def test_relevance_filter_drops_off_topic_and_advertorial():
    data = k.load_config()
    ex = data["exclude_words"]
    gp = k.channel_by_key(data, "globalpick")
    assert not k.relevant(gp, {"title": "티모시 샬라메 인생 연기 터졌다…'듄: 파트 3' 해외 극찬"}, ex)
    assert k.relevant(gp, {"title": "BTS 인기 이 정도라니..아프리카 외딴섬서도 해외 팬 등장"}, ex)
    kh = k.channel_by_key(data, "khealth")
    assert not k.relevant(kh, {"title": "혈당 건강기능식품 부문 대상 수상"}, ex)
    kt = k.channel_by_key(data, "ktrip")
    assert not k.relevant(kt, {"title": "회엽서로 본 일제강점기 일상…제주항일기념관"}, ex)
    for c in data["channels"]:
        assert len(c["queries"]) >= 5 and all(q.endswith("when:2d") for q in c["queries"])
