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
from factory import pipeline, store, tts, writer  # noqa: E402
from factory.common import DATA, READY, ROOT, FactoryError, env_key, load_json, save_json  # noqa: E402

LOG = ROOT / "logs"


def settings():
    f = ROOT / "settings.json"
    s = load_json(f) if f.exists() else {}
    if str(s.get("tts", {}).get("engine", "qwen")).lower() in tts.FORBIDDEN:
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
    try:
        print("Qwen3-TTS 파이썬 ", tts.qwen_python())
        tts.qwen_env()
        print("Qwen3-TTS 모델   준비됨")
    except FactoryError as e:
        ok = False
        print("Qwen3-TTS        ", e)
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
        script = writer.write(a.category, catalog(), recent_topics(a.category), validate=pipeline.validate)
        (DATA / "scripts").mkdir(parents=True, exist_ok=True)
        save_json(DATA / "scripts" / f"{script['id']}.json", script)
        run_script(script, s)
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
    sub.add_parser("check")
    sub.add_parser("store")
    p = sub.add_parser("script")
    p.add_argument("file")
    p = sub.add_parser("auto")
    p.add_argument("--category", required=True, choices=list(writer.CATEGORIES))
    p.add_argument("--count", type=int, default=1)
    sub.add_parser("daily")
    a = ap.parse_args()
    try:
        return {"check": cmd_check, "store": cmd_store, "script": cmd_script, "auto": cmd_auto, "daily": cmd_daily}[a.cmd](a)
    except FactoryError as e:
        log(f"[멈춤] {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
