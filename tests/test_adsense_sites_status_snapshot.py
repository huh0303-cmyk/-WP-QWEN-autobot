import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("snap", ROOT / "scripts" / "adsense_sites_status_snapshot.py")
snap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snap)


def test_parse_and_summarize_by_platform():
    payload = {"sites": [
        {"domain": "k-health365.com", "state": "READY", "autoAdsEnabled": True},
        {"domain": "K-Visa365.blogspot.com", "state": "GETTING_READY"},
        {"domain": "huh0303.tistory.com", "state": "NEEDS_ATTENTION"},
        {"domain": "", "state": "READY"},
        {"domain": "x.blogspot.com"},
    ]}
    sites = snap.parse_sites(payload)
    assert sites["k-health365.com"] == {"state": "READY", "label": "준비됨", "platform": "domain", "auto_ads": True}
    assert sites["k-visa365.blogspot.com"]["platform"] == "blogspot"
    assert sites["huh0303.tistory.com"]["label"] == "주의 필요"
    assert sites["x.blogspot.com"]["label"] == "미확인"
    assert len(sites) == 4
    summary = snap.summarize(sites)
    assert summary["blogspot"] == {"GETTING_READY": 1, "STATE_UNSPECIFIED": 1}
    assert summary["tistory"] == {"NEEDS_ATTENTION": 1}
