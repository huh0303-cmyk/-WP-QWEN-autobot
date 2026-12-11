import json
import shutil
import subprocess
from pathlib import Path

import pytest

from shopping_shorts import config, pipeline, render, script_writer, tts
from shopping_shorts.product import ProductError, from_dict, load_from_catalog, load_products

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples"
REPO = HERE.parents[1]


def sample():
    return load_products(EXAMPLES / "sample_product.json")[0]


def test_josa():
    assert script_writer.josa("텀블러", "이라면/라면") == "텀블러라면"
    assert script_writer.josa("직장인", "이라면/라면") == "직장인이라면"
    assert script_writer.josa("500ml", "이에요/예요") == "500ml이에요"


def test_template_passes_gates():
    p = sample()
    s = script_writer.template_script(p)
    assert script_writer.validate(s, p) == []
    assert s.hook == "출퇴근길 커피를 챙기는 분이라면 주목하세요"


def test_template_without_features_still_valid():
    p = from_dict({"name": "무선 미니 가습기", "images": [str(EXAMPLES / "sample_tumbler_1.png")]})
    s = script_writer.template_script(p)
    assert script_writer.validate(s, p) == []


def test_health_template_makes_no_claims():
    p = from_dict({"name": "유산균 30포", "category": "health", "images": [str(EXAMPLES / "sample_tumbler_1.png")]})
    s = script_writer.template_script(p)
    assert script_writer.validate(s, p) == []
    text = " ".join(s.lines)
    for w in ("효과", "치료", "예방", "면역"):
        assert w not in text


@pytest.mark.parametrize("bad, reason", [
    ("이건 최저가예요", "banned"),
    ("3일 만에 달라져요", "number not in facts"),
    ("면역에 좋아요", "unsupported claim"),
    ("日本で人気です", "Chinese/Japanese"),
])
def test_validate_rejects(bad, reason):
    p = sample()
    s = script_writer.template_script(p)
    s.body[1] = bad
    errs = script_writer.validate(s, p)
    assert any(reason in e for e in errs), errs


def test_numbers_from_facts_are_allowed():
    p = sample()
    s = script_writer.template_script(p)
    assert any("500" in x for x in s.lines)
    assert not any("number" in e for e in script_writer.validate(s, p))


def test_similarity_gate():
    p = sample()
    s = script_writer.template_script(p)
    errs = script_writer.validate(s, p, previous=[" ".join(s.lines)])
    assert any("similar" in e for e in errs)


def test_llm_chain_falls_through_to_first_passing_engine(monkeypatch):
    p = sample()
    good = {"hook": "커피 식는 게 싫다면", "body": ["이중 진공 구조라 보온과 보냉이 오래 유지돼요",
            "500ml 용량이라 커피 한 잔이 넉넉하게 들어가요", "뚜껑을 분리해서 구석까지 세척할 수 있어요",
            "가방에 쏙 들어가는 슬림한 원통형이에요"], "cta": config.DEFAULT_CTA,
            "title": "출근길 커피 지키는 진공 텀블러", "hashtags": ["#텀블러"]}
    bad = dict(good, body=["역대급 최저가예요"] + good["body"][1:])

    def engines(prompt):
        yield "broken", lambda: (_ for _ in ()).throw(RuntimeError("down"))
        yield "liar", lambda: json.dumps(bad, ensure_ascii=False)
        yield "good", lambda: "```json\n" + json.dumps(good, ensure_ascii=False) + "\n```"

    monkeypatch.setattr(script_writer, "_engines", engines)
    s = script_writer.write_script(p, log=lambda *_: None)
    assert s.engine == "good"
    assert s.attempts[0].startswith("broken") and "gate fail" in s.attempts[1]
    assert "#shorts" in s.hashtags


def test_llm_all_fail_uses_template(monkeypatch):
    monkeypatch.setattr(script_writer, "_engines", lambda prompt: iter([("x", lambda: "not json")]))
    s = script_writer.write_script(sample(), log=lambda *_: None)
    assert s.engine == "template"


def test_product_validation():
    with pytest.raises(ProductError):
        from_dict({"name": "이미지 없음"})
    with pytest.raises(ProductError):
        from_dict({"name": "http", "images": ["http://example.com/a.jpg"]})
    with pytest.raises(ProductError):
        from_dict({"name": "링크", "images": [str(EXAMPLES / "sample_tumbler_1.png")], "affiliate_url": "http://x"})


def test_catalog_adapter_uses_only_verified_items():
    cat = REPO / "config/affiliate/global-weekly-10.json"
    if not cat.exists():
        pytest.skip("catalog not present")
    items = load_from_catalog(cat, allow_expired=True)
    assert items and all(p.affiliate_url.startswith("https://link.coupang.com/") for p in items)
    assert all(p.images and p.images[0].startswith("https://") for p in items)


def test_catalog_lock_window(tmp_path):
    cat = tmp_path / "c.json"
    cat.write_text(json.dumps({"set_id": "old", "lock_window": {"starts_at": "2020-01-01T00:00:00+09:00",
                   "ends_at": "2020-01-08T00:00:00+09:00"}, "items": []}), encoding="utf-8")
    with pytest.raises(ProductError, match="outside its lock window"):
        load_from_catalog(cat)


def test_srt_time():
    assert render.srt_time(3723.456) == "01:02:03,456"


def test_description_has_disclosures():
    p = from_dict({"name": "유산균", "category": "health", "affiliate_url": "https://link.coupang.com/a/x",
                   "images": [str(EXAMPLES / "sample_tumbler_1.png")]})
    d = pipeline.description(p, script_writer.template_script(p))
    assert config.COUPANG_DISCLOSURE in d and config.HEALTH_DISCLAIMER in d and "#shorts" in d


needs_media = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")


def _fake_edge(text, out, voice, rate):
    secs = 1.0 + len(text) * 0.08
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={secs}",
                    "-ac", "1", "-c:a", "libmp3lame", "-b:a", "64k", str(out)], check=True)


@needs_media
def test_end_to_end_bundle(tmp_path, monkeypatch):
    try:
        render.find_font(True)
    except RuntimeError:
        pytest.skip("no Korean font")
    monkeypatch.setattr(tts, "_edge", _fake_edge)
    opt = pipeline.Options(out_root=tmp_path, use_llm=False)
    m = pipeline.make_short(sample(), opt, log=lambda *_: None)
    assert m["status"] == "READY", m.get("error")
    job = Path(m["bundle"])
    for f in ("video.mp4", "thumbnail.jpg", "subtitles.srt", "description.txt", "script.json", "manifest.json"):
        assert (job / f).is_file(), f
    assert not (job / "_work").exists()
    q = m["steps"]["quality"]
    assert q["errors"] == [] and config.MIN_SECONDS <= q["duration"] <= config.DEFAULT_MAX_SECONDS
    assert abs(q["duration"] - m["steps"]["render"]["duration"]) < 0.1
    srt = (job / "subtitles.srt").read_text(encoding="utf-8")
    assert srt.count("-->") == len(json.loads((job / "script.json").read_text(encoding="utf-8"))["body"]) + 2
    # same product again within 7 days is skipped, not re-made
    again = pipeline.make_short(sample(), opt, log=lambda *_: None)
    assert again["status"] == "SKIPPED_DUPLICATE"


@needs_media
def test_fit_length_drops_body_lines_only():
    p = sample()
    s = script_writer.template_script(p)
    n = len(s.lines)
    clips = [tts.Clip(text=t, path=Path("x"), duration=9.0, engine="edge_tts") for t in s.lines]
    with pytest.raises(RuntimeError):
        pipeline._fit_length(s, clips, 40, log=lambda *_: None)
    assert len(s.body) == config.BODY_MIN and len(clips) == config.BODY_MIN + 2 < n
    assert s.lines[0] == clips[0].text and s.lines[-1] == clips[-1].text
