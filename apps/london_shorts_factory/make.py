# -*- coding: utf-8 -*-
"""런던 AI 쇼츠 공장 — 명령 모음 (보통은 '런던AI쇼츠공장.bat' 메뉴로 실행).

python make.py check                       설치·키·음성 엔진 점검 (값은 출력 안 함)
python make.py store                       서울샵 상품 목록 새로 읽기
python make.py script jobs/대본.json        대본 1개로 영상 1편
python make.py auto --category travel      무료 AI 작가가 대본까지 써서 1편
python make.py daily                       settings.json 의 하루 생산 계획대로 (자동 생산용)
업로드는 하지 않는다. 합격한 영상만 '업로드대기' 폴더로 간다.
"""
import argparse
import json
import os
import platform
import sys
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factory import modes, pipeline, reference, store, tts, writer  # noqa: E402
from factory.common import DATA, READY, ROOT, FactoryError, env_key, load_json, save_json  # noqa: E402

LOG = ROOT / "logs"


def settings():
    f = ROOT / "settings.json"
    s = load_json(f) if f.exists() else {}
    if str(s.get("tts", {}).get("engine", "system")).lower() in tts.FORBIDDEN:
        raise FactoryError("settings.json: Edge TTS 는 사용 금지입니다.")
    return s


def catalog():
    try:
        return load_json(DATA / "seoulshop_catalog.json")
    except FileNotFoundError:
        return {"widgets": []}


def history():
    try:
        return load_json(DATA / "history.json")
    except FileNotFoundError:
        return {"made": []}


def log(msg):
    LOG.mkdir(exist_ok=True)
    with open(LOG / f"{datetime.now():%Y%m%d}.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%H:%M:%S} {msg}\n")
    print(msg)


def cmd_check(_):
    import shutil
    ok = True
    for b in ("ffmpeg", "ffprobe"):
        print(f"{b:10s}", "있음" if shutil.which(b) else "없음 ← 설치 필요")
        ok &= bool(shutil.which(b))
    for k in (("PEXELS_API_KEY",), ("PIXABAY_API_KEY", "PIXABAY_KEY"), ("GEMINI_API_KEY",), ("GROQ_API_KEY",)):
        print(f"{k[0]:18s}", "있음" if env_key(*k) else "없음")
    engine = settings().get("tts", {}).get("engine", "system")
    print("기본 음성 엔진  ", engine)
    if engine == "qwen":
        try:
            print("Qwen3-TTS 파이썬 ", tts.qwen_python())
            tts.qwen_env()
        except FactoryError as e:
            ok = False
            print("Qwen3-TTS        ", e)
    elif engine == "system" and platform.system() != "Windows":
        ok = False
        print("Windows 한국어 음성은 Windows PC에서만 사용 가능합니다")
    print("업로드대기 폴더  ", READY)
    return 0 if ok else 1


def cmd_store(_):
    return store.main()


def run_script(script, s):
    project, dest = pipeline.produce(script, s)
    h = history()
    h["made"].append({"id": project["id"], "category": project.get("category"), "title": project["title"],
                      "pass": project["qc"]["pass"], "at": datetime.now().isoformat(timespec="seconds")})
    save_json(DATA / "history.json", h)
    log(f"{'합격' if project['qc']['pass'] else '불합격'} {project['id']} → {dest}")
    return project


def cmd_script(a):
    script = load_json(a.file)
    script.setdefault("id", Path(a.file).stem)
    run_script(script, settings())
    return 0


def recent_topics(category, n=12):
    return [f"{m['title']['line1']} {m['title']['line2']}" for m in history()["made"] if m.get("category") == category][-n:]


def cmd_auto(a):
    s = settings()
    for _ in range(a.count):
        script = writer.write(a.category, catalog(), recent_topics(a.category), validate=pipeline.validate,
                              topic=getattr(a, "topic", ""))
        if getattr(a, "reference_report", None):
            modes.apply_reference(script, load_json(a.reference_report))
        (DATA / "scripts").mkdir(parents=True, exist_ok=True)
        save_json(DATA / "scripts" / f"{script['id']}.json", script)
        run_script(script, s)
    return 0


def cmd_modes(_):
    for key, p in modes.all_profiles().items():
        print(f"{key:14s} {p['label']:12s} → {p['destination']}")
    return 0


def cmd_mode(a):
    p = modes.profile(a.category)
    if a.script:
        script = load_json(a.script)
        if script.get("category") not in (None, a.category):
            raise FactoryError("대본 카테고리와 선택한 모드가 다릅니다")
        script["category"] = a.category
        script.setdefault("id", Path(a.script).stem)
        modes.apply_profile(script)
        if a.reference_report:
            modes.apply_reference(script, load_json(a.reference_report))
        run_script(script, settings())
        return 0
    if p["media_policy"] == "licensed_original":
        packet = {"category": a.category, "topic": a.topic, "destination": p["destination"],
                  "status": "review_required", "required": ["권리자와 허락 증빙", "원본 영상의 로컬 파일",
                  "원음 보존", "정확한 자막", "출처·날짜", "사람 검수"],
                  "template": modes.template(a.category)}
        path = DATA / "scripts" / f"{a.category}_review_required.json"
        save_json(path, packet)
        print(f"원본 영상·권리·자막 검수 대기: {path}")
        return 2
    if not env_key("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GROQ_API_KEY"):
        draft = {"category": a.category, "topic": a.topic, "destination": p["destination"],
                 "status": "script_required", "template": modes.template(a.category),
                 "title": {"line1": "", "line2": ""},
                 "products_shown": [], "scenes": [{"role": "hook" if i == 0 else "cta" if i == 7 else "body",
                 "text": "", "visual": []} for i in range(8)],
                 "note": "검증된 사실과 영상 검색어를 채운 뒤 --script로 실행하세요. 자동 원고 API가 설정되지 않았습니다."}
        path = DATA / "scripts" / f"{a.category}_editable_draft.json"
        save_json(path, draft)
        print("자동 원고 API 없음. 편집용 대본 저장:", path)
        return 2
    a.count = 1
    return cmd_auto(a)


def cmd_reference(a):
    report = reference.analyze(a.url, a.file)
    path = DATA / "reference_reports" / (datetime.now().strftime("%Y%m%d_%H%M%S") + ".json")
    save_json(path, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("분석 저장:", path)
    return 0


def cmd_compare(a):
    ref = load_json(a.reference_report)
    output = reference.measure_local(a.output_video)
    comparison = reference.compare(ref, output)
    path = DATA / "reference_reports" / (datetime.now().strftime("%Y%m%d_%H%M%S") + "_comparison.json")
    save_json(path, comparison)
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    print("비교 저장:", path)
    return 0


def cmd_ui(a):
    from factory.dashboard import serve
    try:
        serve(port=a.port, open_browser=not a.no_browser)
    except KeyboardInterrupt:
        print("로컬 화면 종료")
    return 0


def cmd_daily(_):
    s = settings()
    plan = s.get("daily", {})
    done = 0
    for cat, n in plan.items():
        for _ in range(int(n)):
            try:
                script = writer.write(cat, catalog(), recent_topics(cat), validate=pipeline.validate)
                save_json(DATA / "scripts" / f"{script['id']}.json", script)
                if run_script(script, s)["qc"]["pass"]:
                    done += 1
            except Exception as e:  # 한 편이 실패해도 다음 편 계속
                log(f"[실패] {cat}: {e}")
                traceback.print_exc()
    log(f"오늘 생산 끝: 합격 {done}편")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("product", help="상품 1개로 쇼츠 만들기")
    sub.add_parser("check")
    sub.add_parser("store")
    p = sub.add_parser("script")
    p.add_argument("file")
    p = sub.add_parser("auto")
    p.add_argument("--category", required=True, choices=list(writer.CATEGORIES))
    p.add_argument("--topic", default="")
    p.add_argument("--reference-report", help="reference 명령의 분석 JSON")
    p.add_argument("--count", type=int, default=1)
    sub.add_parser("modes")
    p = sub.add_parser("mode")
    p.add_argument("--category", required=True, choices=list(modes.all_profiles()))
    p.add_argument("--topic", default="")
    p.add_argument("--script", help="검토한 대본 JSON 경로")
    p.add_argument("--reference-report", help="reference 명령의 분석 JSON")
    p = sub.add_parser("reference")
    p.add_argument("url")
    p.add_argument("--file", help="권한 있는 로컬 원본 영상")
    p = sub.add_parser("compare")
    p.add_argument("reference_report")
    p.add_argument("output_video")
    p = sub.add_parser("ui")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    sub.add_parser("daily")
    a = ap.parse_args()
    try:
        if a.cmd == "product":
            from factory import product_menu
            return product_menu.main(settings())
        return {"check": cmd_check, "store": cmd_store, "script": cmd_script, "auto": cmd_auto,
                "daily": cmd_daily, "modes": cmd_modes, "mode": cmd_mode, "reference": cmd_reference,
                "compare": cmd_compare, "ui": cmd_ui}[a.cmd](a)
    except FactoryError as e:
        log(f"[멈춤] {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
