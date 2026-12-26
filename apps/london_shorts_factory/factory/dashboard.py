"""Local-only dashboard for the existing London Shorts Factory."""
import json
import re
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import modes, pipeline, reference
from .common import DATA, ROOT, WORK, FactoryError, load_json, save_json

WEB = ROOT / "web" / "index.html"
JOBS = DATA / "dashboard_jobs"
RENDER_LOCK = threading.Lock()
HOST = "127.0.0.1"


def _draft(category, topic, ref=None):
    p, template = modes.profile(category), modes.template(category)
    script = {"category": category, "mode": "click", "topic": str(topic)[:160],
              "title": {"line1": "", "line2": ""}, "products_shown": [], "hashtags": [],
              "upload_summary": "", "source_date": "", "rights": {},
              "scenes": [{"role": "hook" if i == 0 else "cta" if i == 7 else "body",
                          "text": "", "visual": []} for i in range(8)],
              "template": template, "review_required": p["media_policy"] == "licensed_original"}
    modes.apply_profile(script)
    if ref:
        modes.apply_reference(script, ref)
    return script


def _render_job(job_id, script):
    path = JOBS / f"{job_id}.json"
    try:
        save_json(path, {"id": job_id, "status": "running"})
        settings = load_json(ROOT / "settings.json")
        project, dest = pipeline.produce(script, settings)
        save_json(path, {"id": job_id, "status": "passed" if project["qc"]["pass"] else "qc_failed",
                         "qc": project["qc"], "output": str(dest), "video": str(Path(dest) / f"{job_id}.mp4")})
    except Exception as exc:
        # Backend exceptions can include credential-bearing request URLs.
        message = str(exc)[:300] if isinstance(exc, FactoryError) else "Render failed; check the local factory log"
        save_json(path, {"id": job_id, "status": "failed", "error": message,
                         "error_type": type(exc).__name__})
    finally:
        RENDER_LOCK.release()


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        if self.headers.get("Content-Type", "").split(";", 1)[0] != "application/json":
            raise FactoryError("JSON request required")
        n = int(self.headers.get("Content-Length", "0"))
        if n <= 0 or n > 1_000_000:
            raise FactoryError("Request must be 1 MB or less")
        value = json.loads(self.rfile.read(n).decode("utf-8"))
        if not isinstance(value, dict):
            raise FactoryError("JSON object required")
        return value

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            body = WEB.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/modes":
            self._json(200, {"modes": modes.all_profiles(), "templates": load_json(modes.TEMPLATES)})
        elif re.fullmatch(r"/api/job/[0-9a-f]{32}", path):
            job = JOBS / f"{path.rsplit('/', 1)[-1]}.json"
            self._json(200, load_json(job) if job.is_file() else {"status": "unknown"})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        origin = self.headers.get("Origin")
        expected = f"http://{HOST}:{self.server.server_port}"
        if origin and origin != expected:
            self._json(403, {"error": "local origin required"})
            return
        try:
            data = self._read_json()
            path = urlsplit(self.path).path
            if path == "/api/reference":
                report = reference.analyze(str(data.get("url", "")))
                ref_id = uuid.uuid4().hex
                save_json(DATA / "reference_reports" / f"{ref_id}.json", report)
                self._json(200, {"id": ref_id, "report": report})
            elif path == "/api/draft":
                ref = data.get("reference")
                self._json(200, {"script": _draft(str(data.get("category", "")), data.get("topic", ""), ref)})
            elif path == "/api/preview":
                script = data.get("script")
                if not isinstance(script, dict):
                    raise FactoryError("Edited script JSON is required")
                if script.get("category") not in modes.all_profiles():
                    raise FactoryError("Choose one of the nine modes")
                if not RENDER_LOCK.acquire(blocking=False):
                    self._json(409, {"error": "Another private render is in progress"})
                    return
                job_id = uuid.uuid4().hex
                script["id"] = job_id
                modes.apply_profile(script)
                JOBS.mkdir(parents=True, exist_ok=True)
                save_json(JOBS / f"{job_id}.json", {"id": job_id, "status": "queued"})
                try:
                    threading.Thread(target=_render_job, args=(job_id, script), daemon=True).start()
                except Exception:
                    RENDER_LOCK.release()
                    raise
                self._json(202, {"id": job_id, "status": "queued"})
            else:
                self._json(404, {"error": "not found"})
        except (FactoryError, ValueError, KeyError, TypeError) as exc:
            self._json(400, {"error": str(exc)[:500]})
        except Exception:
            self._json(500, {"error": "Internal factory error"})

    def log_message(self, format, *args):
        pass


def serve(port=8765, open_browser=True):
    server = ThreadingHTTPServer((HOST, port), Handler)
    address = f"http://{HOST}:{server.server_port}/"
    print("런던 AI 쇼츠 공장 로컬 화면:", address, flush=True)
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    finally:
        server.server_close()
