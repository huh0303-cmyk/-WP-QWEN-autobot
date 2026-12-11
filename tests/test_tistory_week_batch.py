import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import tistory_week_batch as batch  # noqa: E402

PLAN = ROOT / "data" / "tistory-week" / "plan" / "2026-12-12.txt"


def good(title="전입신고 처리가 멈췄을 때 확인 순서"):
    body = "확인 순서를 차분히 설명합니다. " * 40
    return {"title": title, "summary": ["a", "b", "c"], "closing": "끝", "tags": ["전입신고"],
            "sections": [{"h2": "소제목" + "가나다라"[i], "paragraphs": [body], "bullets": ["x"]} for i in range(4)],
            "faq": [{"q": "q", "a": "a"}] * 3}


def test_plan_gives_three_posts_per_blog_per_day():
    rows = batch.assign_slots(batch.read_plan(PLAN), date(2026, 12, 12))
    assert len(rows) == 105
    assert set(Counter((r["blog"], r["date"]) for r in rows).values()) == {3}
    assert len({batch.post_path(r).name for r in rows}) == 105


def test_invented_amounts_are_rejected_and_known_ones_pass():
    row = {"topic": "문화누리카드", "facts": "1인당 연 15만 원", "blog": "huh0303"}
    art = good()
    art["closing"] = "지원금은 15만원입니다."
    assert batch.check(art, row, []) == []
    art["closing"] = "지원금은 33만원입니다."
    assert any("not in FACTS" in i for i in batch.check(art, row, []))


def test_end_to_end_writes_and_resumes(tmp_path, monkeypatch):
    import economy_text
    monkeypatch.setattr(batch, "WEEK", tmp_path)
    monkeypatch.setattr(batch, "history", lambda blog: [])
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    monkeypatch.delenv("PIXABAY_KEY", raising=False)
    monkeypatch.setenv("BATCH_PAUSE", "0")
    titles = iter(["전입신고가 멈췄을 때 확인 순서", "겨울 보일러 점검에서 먼저 볼 것"])
    monkeypatch.setattr(economy_text, "generate_text", lambda *a, **k: json.dumps(good(next(titles)), ensure_ascii=False))
    monkeypatch.setattr(sys, "argv", ["x", "--plan", str(PLAN), "--limit", "1"])
    assert batch.main() == 0
    assert batch.main() == 0
    assert len(json.loads((tmp_path / "SCHEDULE.json").read_text(encoding="utf-8"))) == 2


def test_invented_year_and_phone_are_rejected():
    row = {"topic": "건강검진", "facts": "고객센터 1577-1000, 2026년 12월 31일까지", "blog": "huh0303"}
    art = good()
    art["closing"] = "2026년 12월 31일 전에 1577-1000에 확인하세요."
    assert batch.check(art, row, []) == []
    art["closing"] = "2024년 대상은 1544-3771로 확인하세요."
    assert any("not in FACTS" in i for i in batch.check(art, row, []))
