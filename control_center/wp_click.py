"""Staff-scoped WordPress submission API. No WordPress/AI secrets leave the server."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import re
import sqlite3
import uuid
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests
from flask import Blueprint, g, jsonify, request

ROOT = Path(__file__).resolve().parents[1]
KST = timezone(timedelta(hours=9))
TERMINAL = {"published_verified", "draft_verified", "review_required", "failed", "dispatch_uncertain", "verification_required"}


def staff_config():
    path = os.environ.get("WP_CLICK_STAFF_CONFIG", "/etc/korea365/wp-click-staff.json")
    try:
        rows = json.loads(Path(path).read_text(encoding="utf-8"))["staff"]
        return [row for row in rows if row.get("enabled", True)]
    except (OSError, ValueError, KeyError, TypeError):
        return []  # An unconfigured deployment grants nobody access.


def database():
    path = Path(os.environ.get("WP_CLICK_DB", ROOT / "data/wp-click.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS wp_click_jobs (
        job_id TEXT PRIMARY KEY, staff_id TEXT NOT NULL, request_key TEXT NOT NULL,
        payload TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
        result TEXT NOT NULL DEFAULT '{}', UNIQUE(staff_id, request_key))""")
    return db


def catalog():
    from scripts.london_site_catalog import content_sites
    return [s for s in content_sites() if s.get("platform") == "wordpress" and s.get("enabled")]


def allowed_sites(staff):
    permitted = set(staff.get("sites") or [])
    return [s for s in catalog() if s["site_id"] in permitted or "*" in permitted]


def validate_submission(data, staff):
    if not isinstance(data, dict):
        raise ValueError("올바른 발행 요청이 아닙니다.")
    sites = {s["site_id"]: s for s in allowed_sites(staff)}
    site = sites.get(data.get("site_id"))
    if not site:
        raise ValueError("담당 사이트를 선택해 주세요.")
    category = str(data.get("category") or "").strip()
    if not category or category not in site.get("categories", []):
        raise ValueError("선택한 사이트의 카테고리를 선택해 주세요.")
    keyword = str(data.get("keyword") or "").strip()
    if not 2 <= len(keyword) <= 120 or any(c in keyword for c in "<>\r\n"):
        raise ValueError("주제 키워드를 2~120자로 입력해 주세요.")
    count = data.get("image_count")
    if type(count) is not int or not 0 <= count <= 4:
        raise ValueError("이미지 수는 0~4장입니다.")
    mode = data.get("publish_mode", "draft")
    if mode not in {"draft", "publish"}:
        raise ValueError("발행 방식을 선택해 주세요.")
    if mode == "publish" and not staff.get("can_publish", False):
        raise ValueError("이 직원 계정은 초안 저장 권한만 있습니다.")
    return dict(site_id=site["site_id"], category=category, keyword=keyword,
                image_count=count, publish_mode=mode)


def github(method, suffix, **kwargs):
    token = (os.environ.get("LONDON_PROJECT_GITHUB_TOKEN") or os.environ.get("GH_DISPATCH_TOKEN")
             or os.environ.get("GITHUB_TOKEN"))
    if not token:
        raise RuntimeError("서버의 GitHub 연결을 설정해야 합니다.")
    repo = os.environ.get("LONDON_PROJECT_GITHUB_REPO", "huh0303-cmyk/-WP-QWEN-autobot")
    response = requests.request(method, f"https://api.github.com/repos/{repo}/{suffix}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        timeout=25, **kwargs)
    response.raise_for_status()
    return response


def dispatch(job_id, payload):
    github("POST", "actions/workflows/wp-click-publish.yml/dispatches", json={
        "ref": os.environ.get("WP_CLICK_GITHUB_REF", "main"),
        "inputs": {"job_id": job_id, "request_json": json.dumps(payload, ensure_ascii=False)},
    })


def read_remote_result(job):
    """Only a validated publication receipt counts as completion, never a green workflow."""
    runs = github("GET", "actions/workflows/wp-click-publish.yml/runs?event=workflow_dispatch&per_page=100").json()
    run = next((r for r in runs.get("workflow_runs", [])
                if r.get("display_title") == f"WP Click {job['job_id']}"), None)
    if not run:
        return {"status": "queued", "message": "작업 배정을 기다리고 있습니다."}
    if run.get("status") != "completed":
        details = github("GET", f"actions/runs/{int(run['id'])}/jobs").json().get("jobs", [])
        names = {"Research topic": ("research",), "Write article": ("write",),
                 "Prepare images": ("image",), "Publish and verify": ("upload", "verify")}
        stages = {}
        for detail in details:
            for step in detail.get("steps", []):
                value = ("ok" if step.get("conclusion") == "success" else
                         "running" if step.get("status") == "in_progress" else "waiting")
                for name in names.get(step.get("name"), ()):
                    stages[name] = value
        return {"status": "running", "stages": stages,
                "message": "창을 닫아도 서버에서 작업을 계속합니다."}
    artifacts = github("GET", f"actions/runs/{int(run['id'])}/artifacts").json().get("artifacts", [])
    artifact = next((a for a in artifacts if a.get("name") == f"wp-click-{job['job_id']}" and not a.get("expired")), None)
    if not artifact:
        return {"status": "verification_required", "message": "작업은 종료됐지만 결과 파일을 확인할 수 없습니다. 재발행하지 말고 관리자에게 확인해 주세요."}
    if int(artifact.get("size_in_bytes", 0)) > 3_000_000:
        raise ValueError("result artifact too large")
    with github("GET", f"actions/artifacts/{int(artifact['id'])}/zip", stream=True) as response:
        chunks, size = [], 0
        for chunk in response.iter_content(65536):
            size += len(chunk)
            if size > 3_000_000:
                raise ValueError("result artifact too large")
            chunks.append(chunk)
    with zipfile.ZipFile(io.BytesIO(b"".join(chunks))) as archive:
        info = archive.getinfo("result.json")
        if info.file_size > 1_000_000:
            raise ValueError("result too large")
        result = json.loads(archive.read(info))
    if result.get("job_id") != job["job_id"]:
        raise ValueError("receipt identity mismatch")
    payload = json.loads(job["payload"])
    receipt = result.get("receipt") or {}
    if result.get("status") in {"published_verified", "draft_verified"}:
        from urllib.parse import urlparse
        site = next(s for s in catalog() if s["site_id"] == payload["site_id"])
        expected = "published_verified" if payload["publish_mode"] == "publish" else "draft_verified"
        parsed, destination = urlparse(receipt.get("url", "")), urlparse(site["url"])
        if (result["status"] != expected or not receipt.get("post_id")
                or not receipt.get("verified_at") or receipt.get("image_count") != payload["image_count"]
                or parsed.scheme != "https" or parsed.netloc != destination.netloc
                or not receipt.get("category_verified")):
            raise ValueError("incomplete receipt")
    elif result.get("status") not in {"failed", "review_required", "verification_required"}:
        raise ValueError("unknown receipt status")
    return result


def install(app):
    bp = Blueprint("wp_click", __name__, url_prefix="/api/wp-click")

    @bp.before_request
    def authenticate():
        origin = request.headers.get("Origin", "")
        if origin and origin != request.host_url.rstrip("/") and not re.fullmatch(r"chrome-extension://[a-p]{32}", origin):
            return jsonify(error="허용되지 않은 요청입니다."), 403
        if request.method == "OPTIONS":
            return "", 204
        auth = request.headers.get("Authorization", "")
        token = auth.removeprefix("Bearer ") if auth.startswith("Bearer ") else ""
        digest = hashlib.sha256(token.encode()).hexdigest()
        g.wp_staff = next((s for s in staff_config() if token and
                          hmac.compare_digest(str(s.get("token_sha256", "")), digest)), None)
        if not g.wp_staff:
            return jsonify(error="직원 접속 코드를 확인해 주세요."), 401

    @bp.after_request
    def headers(response):
        origin = request.headers.get("Origin", "")
        if re.fullmatch(r"chrome-extension://[a-p]{32}", origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type, Idempotency-Key"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers["Vary"] = "Origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @bp.get("/bootstrap")
    def bootstrap():
        return jsonify(staff={"name": g.wp_staff.get("name", g.wp_staff["id"]),
                              "can_publish": bool(g.wp_staff.get("can_publish"))},
                       sites=[{k: s.get(k) for k in ("site_id", "label", "url", "categories")}
                              for s in allowed_sites(g.wp_staff)])

    @bp.post("/jobs")
    def create_job():
        try:
            payload = validate_submission(request.get_json(silent=True), g.wp_staff)
        except (ValueError, TypeError):
            return jsonify(error="사이트·카테고리·키워드·이미지 수와 발행 권한을 확인해 주세요."), 400
        key = request.headers.get("Idempotency-Key", "")
        if not re.fullmatch(r"[a-zA-Z0-9-]{16,80}", key):
            return jsonify(error="작업 식별자가 필요합니다."), 400
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        staff_id = g.wp_staff["id"]
        with database() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM wp_click_jobs WHERE staff_id=? AND request_key=?", (staff_id, key)).fetchone()
            if prior:
                if prior["payload"] != encoded:
                    return jsonify(error="이미 접수한 작업의 입력값이 바뀌었습니다."), 409
                return jsonify(job_id=prior["job_id"], status=prior["status"], recovered=True), 200
            today = datetime.now(KST).date().isoformat()
            used = db.execute("SELECT COUNT(*) FROM wp_click_jobs WHERE staff_id=? AND substr(created_at,1,10)=?",
                              (staff_id, today)).fetchone()[0]
            if used >= int(g.wp_staff.get("daily_limit", 10)):
                return jsonify(error="오늘의 작업 한도에 도달했습니다."), 429
            job_id = "wpc-" + uuid.uuid4().hex
            db.execute("INSERT INTO wp_click_jobs(job_id,staff_id,request_key,payload,status,created_at) VALUES(?,?,?,?,?,?)",
                       (job_id, staff_id, key, encoded, "dispatching", datetime.now(KST).isoformat()))
        status = "queued"
        try:
            dispatch(job_id, payload)
        except Exception:
            # A timed-out dispatch may have succeeded. Never submit it a second time.
            status = "dispatch_uncertain"
        with database() as db:
            db.execute("UPDATE wp_click_jobs SET status=? WHERE job_id=?", (status, job_id))
        return jsonify(job_id=job_id, status=status), 202

    @bp.get("/jobs")
    def jobs():
        with database() as db:
            rows = db.execute("SELECT job_id,status,created_at FROM wp_click_jobs WHERE staff_id=? ORDER BY created_at DESC LIMIT 20",
                              (g.wp_staff["id"],)).fetchall()
        return jsonify(jobs=[dict(row) for row in rows])

    @bp.get("/jobs/<job_id>")
    def job_status(job_id):
        with database() as db:
            row = db.execute("SELECT * FROM wp_click_jobs WHERE job_id=? AND staff_id=?",
                             (job_id, g.wp_staff["id"])).fetchone()
        if not row:
            return jsonify(error="작업을 찾을 수 없습니다."), 404
        # Revocation applies even to old job results.
        if json.loads(row["payload"])["site_id"] not in {s["site_id"] for s in allowed_sites(g.wp_staff)}:
            return jsonify(error="사이트 접근 권한이 변경되었습니다."), 403
        result = json.loads(row["result"])
        if row["status"] not in TERMINAL or row["status"] == "dispatch_uncertain":
            try:
                result = read_remote_result(row)
                with database() as db:
                    db.execute("UPDATE wp_click_jobs SET status=?,result=? WHERE job_id=?",
                               (result["status"], json.dumps(result, ensure_ascii=False), job_id))
            except Exception:
                result = {"status": row["status"], "message": "상태 확인이 지연되고 있습니다. 같은 작업을 재발행하지 마세요."}
        return jsonify(job_id=job_id, **result)

    app.register_blueprint(bp)
