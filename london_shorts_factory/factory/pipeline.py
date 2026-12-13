# -*- coding: utf-8 -*-
"""대본(JSON) 1개 → 완성 쇼츠 1편 (영상 찾기 → 음성 → 렌더 → 품질검사 → 업로드 문구).

대본 형식 (jobs/*.json 또는 writer.py 결과):
{
  "id": "20261213_travel_liquids", "category": "travel", "badge": "여행 꿀템",
  "title": {"line1": "기내 반입 액체", "line2": "100ml 넘으면 못 가요"},
  "products_shown": [{"name": "서울샵 상품명 그대로", "short": "화면용 짧은 이름"}],
  "scenes": [{"text": "자막=내레이션", "tts_text": "(선택) 읽는 법", "emphasis": ["100ml"],
              "visual": ["영어 검색어 1", "검색어 2"], "role": "hook|body|cta", "sfx": "whoosh|pop|ding"}],
  "upload_summary": "설명 첫 줄", "hashtags": ["#여행꿀템"]
}
"""
import shutil
import zlib
import time
from pathlib import Path

from . import aiimage, links, qc, render, stock, tts
from .common import READY, SFX, WORK, FactoryError, load_json, need, run, save_json

CATALOG_CHECK = True


def ensure_sfx():
    """효과음이 없으면 직접 합성 (저작권 걱정 없음)."""
    SFX.mkdir(parents=True, exist_ok=True)
    recipes = {
        "whoosh": "anoisesrc=d=0.45:c=pink:a=0.6,highpass=f=300,lowpass=f=4000,"
                  "afade=t=in:d=0.18,afade=t=out:st=0.2:d=0.25,volume=0.9",
        "pop": "sine=f=900:d=0.09,afade=t=out:st=0.02:d=0.07,volume=0.7",
        "ding": "sine=f=1318:d=0.6,afade=t=out:st=0.05:d=0.55,volume=0.5",
    }
    for name, expr in recipes.items():
        f = SFX / f"{name}.wav"
        if not f.exists():
            run([need("ffmpeg"), "-y", "-f", "lavfi", "-i", expr, "-ar", "48000", "-ac", "2", f])
    return {k: str(SFX / f"{k}.wav") for k in recipes}


def validate(script):
    problems = []
    if not script.get("title", {}).get("line1") or not script.get("title", {}).get("line2"):
        problems.append("제목 2줄 없음")
    sc = script.get("scenes", [])
    if not 6 <= len(sc) <= 12:
        problems.append(f"장면 수 {len(sc)} (6~12)")
    if sc and sc[-1].get("role") != "cta":
        problems.append("마지막 장면이 구매 안내(cta)가 아님")
    for i, s in enumerate(sc, 1):
        if s.get("image_prompt") and not s.get("visual"):
            problems.append(f"장면 {i} AI 이미지 실패 시 쓸 화면 검색어 없음")
        if len(s.get("text", "")) > 40:
            problems.append(f"장면 {i} 문장이 너무 김")
        if not s.get("visual"):
            problems.append(f"장면 {i} 화면 검색어 없음")
    banned = ["100%", "완치", "치료", "부작용 없", "무조건 효과", "의학적", "최저가 보장", "1위"]
    full = " ".join(s.get("text", "") for s in sc)
    if script.get("sources"):  # 출처가 적힌 공식 판매 순위는 허용 (설명란에 출처 표기)
        banned = [b for b in banned if b != "1위"]
    for b in banned:
        if b in full:
            problems.append(f"과장·금지 표현: '{b}'")
    # 영상 속 상품 이름은 서울샵 목록에 있는 이름이어야 한다
    try:
        cat = load_json(Path(__file__).resolve().parent.parent / "data" / "seoulshop_catalog.json")
        names = {it["name"] for w in cat["widgets"] for it in w["items"]}
        for p in script.get("products_shown", []):
            if names and p["name"] not in names:
                problems.append(f"서울샵 목록에 없는 상품: {p['name']}")
    except FileNotFoundError:
        pass
    if problems:
        raise FactoryError("대본 검사 불합격: " + " / ".join(problems))


def produce(script, settings, out_root: Path = None):
    t0 = time.time()
    validate(script)
    pid = script["id"]
    pdir = WORK / pid
    pdir.mkdir(parents=True, exist_ok=True)
    project = dict(script)
    project["disclosure_short"] = links.DISCLOSURE_SHORT
    sfx = ensure_sfx()

    # 1) 장면 영상 고르기 (겹치지 않게)
    taken, credits = set(), []
    for i, sc in enumerate(project["scenes"], 1):
        if sc.get("clip") and Path(sc["clip"]).exists():
            continue
        if sc.get("image_prompt") and settings.get("ai_images", False):  # AI 연출 이미지 (실패하면 무료 스톡으로)
            img = aiimage.make(sc["image_prompt"], pdir / "clips" / f"ai_{i:02d}.jpg",
                               seed=zlib.crc32(f"{pid}{i}".encode()) % 100000)
            if img:
                sc["clip"], sc["clip_key"], sc["ai_image"] = str(img), f"ai_{pid}_{i}", True
                sc["clip_info"] = {"src": "ai", "prompt": sc["image_prompt"]}
                if sc.get("sfx") in sfx:
                    sc["sfx"] = sfx[sc["sfx"]]
                print(f"  장면 {i:02d} AI 이미지 OK")
                continue
            print(f"  장면 {i:02d} AI 이미지 실패 → 무료 스톡으로 대체")
        got = stock.pick_clip(sc["visual"], pdir / "clips", taken, seed=zlib.crc32(f"{pid}{i}".encode()),
                               must=sc.get("must"), avoid=sc.get("avoid"))
        if not got:  # 한 번 더: 꼭 들어갈 단어 조건을 풀고, 대본의 예비 검색어까지
            got = stock.pick_clip(sc["visual"] + sc.get("visual_fallback", []) + project.get("fallback_visual", []),
                                  pdir / "clips", taken, seed=zlib.crc32(f"{pid}{i}b".encode()),
                                  must=None, avoid=sc.get("avoid"))
        if not got:
            raise FactoryError(f"장면 {i}: 맞는 무료 영상을 찾지 못함 ({sc['visual']})")
        taken.add(got["key"])
        sc["clip"], sc["clip_key"] = got["file"], got["key"]
        sc["clip_info"] = {k: got.get(k) for k in ("src", "credit", "page", "query", "w", "h")}
        credits.append(f"{got['src']}:{got.get('credit')}")
        if sc.get("sfx") in sfx:
            sc["sfx"] = sfx[sc["sfx"]]
        print(f"  장면 {i:02d} 영상: {got['src']} {got.get('w')}x{got.get('h')} '{got['query']}'")
    project["credits"] = credits
    if project.get("bgm_url") and not project.get("bgm"):  # 무료(퍼블릭 도메인·CC0) 배경음악
        import urllib.request
        ext = Path(project["bgm_url"].split("?")[0]).suffix or ".mp3"
        bf = pdir / f"bgm{ext}"
        if not bf.exists():
            req = urllib.request.Request(project["bgm_url"], headers={"User-Agent": "london-shorts-factory/1.0 (personal project)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                bf.write_bytes(r.read())
        project["bgm"] = str(bf)
        print(f"  배경음악: {project.get('bgm_credit', project['bgm_url'])}")
    save_json(pdir / "project.json", project)

    # 2) 음성 (Qwen3-TTS + 듣기 검사)
    tts.make_voice(project, pdir, settings)
    save_json(pdir / "project.json", project)

    # 3) 렌더
    out_mp4 = pdir / f"{pid}.mp4"
    render.render(project, pdir, out_mp4)

    # 4) 품질 검사 + 미리보기 한 장
    report = qc.check(out_mp4, project, tuple(settings.get("length_limits", [18, 50])))
    qc.contact_sheet(out_mp4, project, pdir / f"{pid}_장면미리보기.jpg")
    pack = links.upload_pack(project)
    (pdir / "업로드문구.txt").write_text(links.pack_text(pack), encoding="utf-8")
    project["qc"] = report
    project["upload_pack"] = pack
    project["made_seconds"] = round(time.time() - t0)
    save_json(pdir / "project.json", project)

    dest_root = out_root or READY
    dest = dest_root / pid if report["pass"] else pdir
    if report["pass"]:
        dest.mkdir(parents=True, exist_ok=True)
        for f in (out_mp4, pdir / "업로드문구.txt", pdir / f"{pid}_장면미리보기.jpg", pdir / "project.json"):
            shutil.copy(f, dest / f.name)
        stock.remember(list(taken))
    print(f"[{'합격' if report['pass'] else '불합격'}] {pid}  {report['length']}초  {report['lufs']} LUFS")
    for p in report["problems"]:
        print("   문제:", p)
    for n in report["notes"]:
        print("   참고:", n)
    return project, dest
