"""서울저널 원음 쇼츠 제작실 — 이 PC에서만 열리는 웹앱 (http://127.0.0.1:8765)."""
import json
import os
import sys
import threading
import webbrowser
from datetime import date

from flask import Flask, abort, jsonify, request, send_file

import core
import sources
import youtube_upload

PORT = int(os.getenv("SJ_PORT", "8765"))
app = Flask(__name__, static_folder=None)
busy = {}          # job_id -> 진행 중 단계
lock = threading.Lock()
heavy = threading.Semaphore(1)  # 음성 인식·렌더링은 한 번에 하나


@app.before_request
def only_local():
    # 다른 웹사이트가 이 앱을 몰래 조작하지 못하게 한다
    if request.host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
        abort(403)
    if request.method != "GET":
        origin = request.headers.get("Origin", "")
        ok_origin = (not origin or origin.startswith("chrome-extension://")
                     or origin in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"))
        if request.headers.get("X-SJ") != "1" or not ok_origin:
            abort(403)


def fail(e, code=400):
    return jsonify(error=str(e)), code


@app.errorhandler(ValueError)
@app.errorhandler(RuntimeError)
def known_error(e):
    return fail(e)


@app.errorhandler(FileNotFoundError)
def missing(e):
    return fail("없는 작업 또는 파일입니다", 404)


@app.get("/")
def index():
    return send_file(core.APP_DIR / "static" / "index.html")


def view(job):
    flags = [core.review_flags(c, job) for c in job["cues"]]
    return {**job, "busy": busy.get(job["id"]), "old": core.is_old(job), "flags": flags}


@app.get("/api/jobs")
def jobs():
    return jsonify([view(j) for j in core.all_jobs()])


@app.post("/api/jobs")
def create():
    return jsonify(view(core.new_job(request.get_json(force=True))))


EDITABLE = ("slot", "speaker", "speech_date", "source_name", "context", "title", "question", "keywords",
            "style", "rights")


@app.post("/api/jobs/<job_id>")
def update(job_id):
    data = request.get_json(force=True)
    with lock:
        if job_id in busy:
            return fail("작업이 진행 중입니다. 끝난 뒤 수정하세요", 409)
        job = core.load(job_id)
        before = json.dumps(job, ensure_ascii=False, sort_keys=True)
        for k in EDITABLE:
            if k in data:
                job[k] = str(data[k])
        if job["style"] not in core.STYLES:
            raise ValueError("구도는 A, B, C 중 하나입니다")
        if "focus_x" in data:
            job["focus_x"] = None if data["focus_x"] in (None, "") else min(1, max(0, float(data["focus_x"])))
        span = tuple(core.parse_time(data[k]) if k in data else job[k] for k in ("in", "out"))
        if span != (job["in"], job["out"]):
            job["in"], job["out"] = span
            job["cues"] = []
            job["status"].update(file=False, mp4=False)
        if "captions" in data and len(data["captions"]) == len(job["cues"]):
            job["cues"] = [core.retime(c, t) for c, t in zip(job["cues"], data["captions"])]
        if json.dumps(job, ensure_ascii=False, sort_keys=True) != before:
            job["status"]["mp4"] = False  # 고쳤으면 다시 만들어야 함
        core.save(job)
    return jsonify(view(job))


def make(job):
    """확보 → 자막 → (검수 후) MP4."""
    if not job["status"]["file"]:
        busy[job["id"]] = "원본 받는 중"
        job = run_step(job, "file", core.download)
    if not job["cues"]:
        busy[job["id"]] = "자막 초벌 만드는 중(Whisper)"
        job = run_step(job, "subtitle", core.transcribe)
    busy[job["id"]] = "MP4 만드는 중"
    return run_step(job, "mp4", core.render)


STEPS = {"file": lambda j: run_step(j, "file", core.download),
         "subtitle": lambda j: run_step(j, "subtitle", core.transcribe),
         "mp4": lambda j: run_step(j, "mp4", core.render),
         "make": make,
         "upload": lambda j: run_step(j, "upload", youtube_upload.upload),
         "confirm": lambda j: run_step(j, "upload", youtube_upload.confirm)}


def run_step(job, name, fn):
    try:
        job = fn(job)
        job["errors"].pop(name, None)
        return core.save(job)
    except Exception as e:
        latest = core.load(job["id"])
        latest["errors"][name] = str(e)[:900]
        core.save(latest)
        raise


@app.post("/api/jobs/<job_id>/<step>")
def start(job_id, step):
    if step not in STEPS:
        abort(404)
    data = request.get_json(silent=True) or {}
    with lock:
        if job_id in busy:
            return fail("이미 진행 중입니다", 409)
        job = core.load(job_id)
        if step == "upload" and data.get("reviewed") is not True:
            return fail("MP4 재생과 자막 원음 대조를 확인한 뒤 올리세요")
        busy[job_id] = "대기 중"

    def work():
        try:
            with heavy:
                busy[job_id] = {"file": "원본 받는 중", "subtitle": "자막 초벌 만드는 중(Whisper)",
                                "mp4": "MP4 만드는 중", "upload": "비공개 업로드 중"}.get(step, "진행 중")
                STEPS[step](core.load(job_id))
        except Exception as e:
            print(f"[{job_id}] {step} 실패: {e}", file=sys.stderr)
        finally:
            busy.pop(job_id, None)

    threading.Thread(target=work, daemon=True).start()
    return jsonify(ok=True)


@app.get("/api/jobs/<job_id>/video")
def video(job_id):
    return send_file(core.job_dir(job_id) / "short.mp4", mimetype="video/mp4", conditional=True)


@app.post("/api/locate")
def locate():
    data = request.get_json(force=True)
    return jsonify(sources.find_in(sources.subtitle_lines(data.get("url", "")), data.get("words", "")))


@app.get("/api/headlines")
def headlines():
    src, items = sources.headlines()
    return jsonify(source=src, items=items)


@app.get("/api/search")
def search():
    return jsonify(sources.search_videos(request.args.get("q", "")))


def seed():
    """처음 실행할 때 후보 목록을 넣는다."""
    if core.all_jobs():
        return
    for row in reversed(json.loads((core.APP_DIR / "candidates.json").read_text(encoding="utf-8"))):
        core.new_job(row)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "collect":
        out = core.HOME / "reports" / f"{date.today().isoformat()}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sources.morning_report() + "\n## 제작 현황\n\n" + core.report(core.all_jobs()) + "\n",
                       encoding="utf-8")
        print(out)
    elif cmd == "make":
        job = core.load(sys.argv[2])
        make(job)
        print(core.job_dir(job["id"]) / "short.mp4")
    elif cmd == "report":
        print(core.report(core.all_jobs()))
    else:
        seed()
        if "--no-browser" not in sys.argv:
            threading.Timer(1, webbrowser.open, [f"http://127.0.0.1:{PORT}"]).start()
        app.run(host="127.0.0.1", port=PORT, threaded=True)


if __name__ == "__main__":
    main()
