"""한 상품과 한 작품의 수동 검수 기록을 묶어 로컬 쇼츠를 만든다."""
import hashlib
import json
import math
import re
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from . import links, qc, render, tts
from .common import READY, WORK, FactoryError, need, probe_duration, run, save_json

PRODUCT_HOSTS = {"www.coupang.com", "coupang.com", "m.coupang.com"}
PRODUCT_PATH = re.compile(r"/(?:vp|vm)/products/([0-9]+)/?")
SAMPLE_LABEL = "테스트 샘플 · 제휴 미검증"


def web_url(value):
    try:
        url = urlsplit(value)
        if (url.scheme in {"https", "http"} and url.hostname and url.username is None
                and url.password is None and "\\" not in value and not re.search(r"[\s\x00-\x1f]", value)):
            return url
    except ValueError:
        pass
    raise FactoryError("브라우저에서 확인할 수 있는 웹 주소를 입력하세요.")


def product_id(value, sample=False):
    url = web_url(value)
    hosts = {"shop.example.invalid"} if sample else PRODUCT_HOSTS
    match = PRODUCT_PATH.fullmatch(url.path)
    if url.scheme != "https" or url.netloc.lower() not in hosts or not match:
        raise FactoryError("선택한 옵션의 쿠팡 개별 상품 URL이 필요합니다.")
    query = parse_qs(url.query, keep_blank_values=True)
    ids = []
    for key in ("itemId", "vendorItemId"):
        values = query.get(key, [])
        if values and (len(values) != 1 or not re.fullmatch(r"[0-9]+", values[0])):
            raise FactoryError("상품 URL의 옵션 식별자를 확인하세요.")
        ids.append(values[0] if values else None)
    return (match[1], *ids)


def affiliate_link(value, sample=False):
    if not value:
        raise FactoryError("개별 제휴 링크 없음. 공식 상품 링크 화면에서 생성한 URL이 필요합니다.")
    url = web_url(value)
    host = url.netloc.lower()
    valid = (host == ("links.example.invalid" if sample else "link.coupang.com")
             and re.fullmatch(r"/(?:a/[a-zA-Z0-9]+|re/(?:AFF|SHARE)[a-zA-Z0-9/_-]*)/?", url.path))
    if not sample and host == "coupa.ng":
        valid = re.fullmatch(r"/[a-zA-Z0-9]+/?", url.path)
    if url.scheme != "https" or not valid:
        raise FactoryError("공식 파트너스 개별 상품 링크 형식을 확인하세요.")


def required(record, names, message):
    if any(not str(record.get(k) or "").strip() for k in names):
        raise FactoryError(message)


def local_file(value, message):
    p = Path(value.strip('"'))
    if not p.is_absolute() or str(p).startswith(("\\\\", "//")) or not p.is_file() or not p.stat().st_size:
        raise FactoryError(message)
    return p.resolve()


def rights_check(job):
    asset = job["asset"]
    if asset.get("permitted") is not True:
        raise FactoryError("사용권 미확인. 권리자에게 이 작품의 편집·상업적 제휴 쇼츠 이용 허락을 요청하세요.")
    required(asset, ("origin", "owner", "scope", "evidence"), "사용권 미확인. 원본 URL·권리자·허락 범위·증빙 파일이 필요합니다.")
    proof = local_file(asset["evidence"], "사용권 미확인. 이 작품의 로컬 증빙 파일이 필요합니다.")
    if proof.suffix.lower() not in {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".txt", ".eml", ".docx"}:
        raise FactoryError("사용권 미확인. 허락 문서·메일·화면 캡처를 첨부하세요.")
    if proof.suffix.lower() == ".txt":
        content = proof.read_text(encoding="utf-8-sig", errors="replace").strip()
        if not re.sub(r"https?://\S+", "", content).strip():
            raise FactoryError("사용권 미확인. 발견 페이지 주소만으로는 증빙할 수 없습니다.")
    if (not job["model"] or not job["option"] or asset.get("matches") is not True
            or (asset.get("model"), asset.get("option")) != (job["model"], job["option"])):
        raise FactoryError("시연 소스의 실물 모델·옵션 불일치 또는 미확인.")
    clip = local_file(asset.get("clip", ""), "확인된 로컬 MP4를 제공하세요.")
    if clip.suffix.lower() != ".mp4":
        raise FactoryError("제품 시연에는 로컬 MP4가 필요합니다.")
    if asset["origin"] != clip.as_uri():
        web_url(asset["origin"])
    return clip, proof


def link_check(job, sample):
    affiliate_link(job.get("affiliate", ""), sample)
    target = product_id(job["product_url"], sample)
    if job.get("input_kind") == "product":
        initial = product_id(job["input"], sample)
        if initial[0] != target[0] or any(a and a != b for a, b in zip(initial[1:], target[1:])):
            raise FactoryError("입력한 상품과 선택한 모델·옵션이 다릅니다.")
    landed = product_id(job["landing"], sample)
    if (job.get("link_reviewed") is not True or target[0] != landed[0]
            or any(a and a != b for a, b in zip(target[1:], landed[1:]))
            or (job["model"], job["option"]) != (job.get("landing_model"), job.get("landing_option"))):
        raise FactoryError("제휴 링크 최종 도착 상품·모델·옵션 불일치 또는 미확인.")


def default_lines(job):
    return [f"{job['name']}, 어떤 모습인지 살펴볼게요.",
            f"영상에 나온 모델은 {job['model']}입니다.",
            f"지금 보고 계신 옵션은 {job['option']}입니다.",
            "화면에 보이는 제품과 선택한 옵션을 함께 확인해 보세요.",
            "주문 전에는 상품 페이지에서 모델과 옵션을 다시 확인하세요."]


def checked_script(job):
    lines = job.get("lines", [])
    if job.get("facts_reviewed") is not True or len(lines) != 5 or not all(
        isinstance(s, str) and s.strip() for s in lines
    ):
        raise FactoryError("편집한 다섯 장면의 대본과 입력 사실을 확인하세요.")
    for value in [job["name"], job["model"], job["option"], *lines]:
        if any(c in value for c in "\\{}\r\n"):
            raise FactoryError("자막에 줄바꿈·중괄호·역슬래시를 사용할 수 없습니다.")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def new_work(sample=False):
    pid = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid4().hex[:10]
    path = WORK / ("상품시험" if sample else "상품") / pid
    path.mkdir(parents=True)
    return path


def cut_request(work, job, reason):
    path = work / "컷요청서.txt"
    a = job.get("asset", {})
    path.write_text(f"상품 {job.get('name', '')}\n모델 {job.get('model', '')} / 옵션 {job.get('option', '')}\n"
                    f"입력 {job.get('input', '')}\n원본 {a.get('origin', '')}\n보류 사유 {reason}\n"
                    "요청 컷: 해당 옵션과 모델 식별이 가능한 전체 모습과 실제 작동 장면.\n"
                    "함께 받을 자료: 권리자, 원본 URL, 해당 영상의 편집·상업용 쇼츠 이용 허락 증빙.\n", encoding="utf-8-sig")
    return path


def produce(job, settings, work, *, sample=False):
    save_json(work / "입력기록.json", job)
    try:
        clip, proof = rights_check(job)
    except FactoryError as exc:
        raise FactoryError(f"{exc}\n컷 요청서 → {cut_request(work, job, exc)}") from exc
    link_check(job, sample)
    checked_script(job)
    # 고정된 사본으로 렌더하고 증빙 해시와 동일한 작품임을 기록한다.
    source = work / "원본.mp4"
    shutil.copyfile(clip, source)
    evidence = work / ("사용권증빙" + proof.suffix.lower())
    shutil.copyfile(proof, evidence)
    source_hash, proof_hash = digest(source), digest(evidence)
    for key, actual in (("reviewed_clip_sha256", source_hash), ("reviewed_evidence_sha256", proof_hash)):
        if key in job["asset"] and job["asset"][key] != actual:
            reason = "확인한 후 영상 또는 증빙 파일이 변경되었습니다. 사용권과 모델을 다시 확인하세요."
            raise FactoryError(f"{reason}\n컷 요청서 → {cut_request(work, job, reason)}")
    fmt = json.loads(run([need("ffprobe"), "-v", "error", "-show_entries",
                          "format=format_name:stream=codec_type", "-of", "json", source]).stdout)
    if ("mp4" not in fmt["format"]["format_name"].split(",")
            or not any(s["codec_type"] == "video" for s in fmt["streams"])):
        raise FactoryError("MP4 영상 스트림을 읽을 수 없습니다.")
    duration = probe_duration(source)
    if not math.isfinite(duration) or duration <= 0:
        raise FactoryError("시연 영상 길이를 확인할 수 없습니다.")
    project = {"id": work.name, "voice": {"engine": "qwen", "qc": True, "readonly_cpu": True},
               "badge": SAMPLE_LABEL if sample else "상품 시연 · 제휴 광고",
               "title": {"line1": job["name"] if len(job["name"]) <= 10 else "상품 시연",
                         "line2": job["model"] if len(job["model"]) <= 10 else "모델과 옵션 확인"},
               "products_shown": [{"name": job["name"]}], "disclosure_short": links.DISCLOSURE_SHORT,
               "look": {"sub_max_chars": 13}, "scenes": []}
    for i, line in enumerate(job["lines"]):
        project["scenes"].append({"text": line, "clip": str(source), "clip_start": i * duration / 5,
                                  "hold": 5.3, "role": "body"})
    tts.make_voice(project, work, settings)
    predicted = sum(max(s["duration"] + .15, s["hold"]) for s in project["scenes"])
    if predicted > 34.8:
        # 긴 장면의 말끝을 보존하면서 짧은 장면의 여백만 줄인다.
        spoken = sum(max(.8, s["duration"] + .15) for s in project["scenes"])
        if spoken > 34.8:
            raise FactoryError("대본 음성이 35초를 넘습니다. 문장을 줄여 다시 만드세요.")
        fraction = (34.8 - spoken) / (predicted - spoken)
        for s in project["scenes"]:
            minimum = max(.8, s["duration"] + .15)
            s["hold"] = minimum + max(0, s["hold"] - minimum) * fraction
    video = work / ("테스트_상품쇼츠.mp4" if sample else "상품쇼츠.mp4")
    render.render(project, work, video)
    report = qc.check(video, project, (25, 35))
    save_json(work / "검수.json", report)
    if not report["pass"]:
        raise FactoryError("영상 검수 불합격: " + " / ".join(report["problems"]))
    preview = work / "장면미리보기.jpg"
    qc.contact_sheet(video, project, preview)
    record = {**job["asset"], "clip_sha256": source_hash, "evidence_sha256": proof_hash,
              "evidence_copy": evidence.name, "sample": sample}
    rights = work / "권리증빙목록.json"
    save_json(rights, [record])
    review = work / "상품검수.json"
    save_json(review, {k: v for k, v in job.items() if k != "asset"} |
              {"검수방식": SAMPLE_LABEL if sample else "운영자 브라우저 대조", "영상QC": report,
               "음성검수": [s.get("tts_check") for s in project["scenes"]]})
    label = (SAMPLE_LABEL + "\n") if sample else ""
    copy = work / "업로드문구.txt"
    copy.write_text(label + f"[제목]\n{job['name']} | {job['model']} {job['option']} 시연\n\n"
                    f"[설명]\n{links.DISCLOSURE}\n{job['name']}의 {job['option']} 옵션을 확인하세요.\n"
                    f"영상 제공: {job['asset']['owner']}\n\n[개별 제휴 URL]\n{job['affiliate']}\n\n"
                    "[배치 안내]\n쇼츠 댓글·설명의 일반 URL은 클릭 경로로 안내하지 마세요.\n",
                    encoding="utf-8-sig")
    urls = work / "개별상품URL.txt"
    urls.write_text(label + f"상품\n{job['product_url']}\n제휴\n{job['affiliate']}\n도착\n{job['landing']}\n",
                    encoding="utf-8-sig")
    # 작업 폴더에서 묶음을 완성한 다음 같은 볼륨에서 한 번에 노출한다.
    staging = work / "완성묶음"
    staging.mkdir()
    for f in (video, preview, copy, rights, evidence, urls, review):
        shutil.copyfile(f, staging / f.name)
    dest = (WORK / "테스트샘플" if sample else READY / "개별상품") / work.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    staging.rename(dest)
    return dest
