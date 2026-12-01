"""One staff-authorized WordPress job. Creates a draft, verifies, then publishes."""
from __future__ import annotations

import copy
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "scripts"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from scripts import london_four_agent_pipeline as pipeline


class UncertainPublication(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def validate(payload):
    from scripts.london_site_catalog import content_sites
    if not isinstance(payload, dict):
        raise ValueError("invalid request")
    site = next((s for s in content_sites() if s["site_id"] == payload.get("site_id")
                 and s.get("platform") == "wordpress" and s.get("enabled")), None)
    if not site or payload.get("category") not in site.get("categories", []):
        raise ValueError("invalid destination/category")
    if type(payload.get("image_count")) is not int or not 0 <= payload["image_count"] <= 4:
        raise ValueError("image_count must be 0..4")
    keyword = str(payload.get("keyword") or "")
    if not 2 <= len(keyword) <= 120 or any(c in keyword for c in "<>\r\n"):
        raise ValueError("invalid keyword")
    if payload.get("publish_mode") not in {"draft", "publish"}:
        raise ValueError("invalid publish mode")
    return site


def research(job_id, payload, profile):
    """Collect evidence for the employee's exact keyword, rather than replacing it."""
    from scripts.direct_topic_research import collect
    from scripts.collect_keyword_search_demand import demand_context
    targeted = copy.deepcopy(profile)
    targeted["wordpress"]["theme"] = payload["keyword"]
    evidence = collect(targeted, demand_context(profile["wordpress"]["url"]))
    state = {"run_id": job_id, "site_id": payload["site_id"], "platform": "wordpress",
             "category": payload["category"], "publish_mode": payload["publish_mode"],
             "created_at": now(), "writer_model": "auto_free", "image_model": "auto_free",
             "research": {"keyword": payload["keyword"], "provider": "staff-keyword+direct-evidence",
                          "evidence": json.dumps(evidence, ensure_ascii=False)},
             "stage_status": {"research": "ok"}}
    pipeline._write_state(state)
    return state


def prepare_images(state, count, profile):
    from scripts import replicate_image_provider as provider
    from scripts.editorial_image_guard import filter_wp_images, image_fingerprint, same_photo
    from scripts.stock_image_provider import METADATA
    from scripts.budget_guard import check_and_record
    settings = profile["wordpress"]
    auth = ("huh0303@gmail.com", os.environ[settings["secret_name"]])
    os.environ["WP_SITE_URL"] = settings["url"]
    article = state["article"]
    queries = article.get("image_queries") or [article["title"]]
    images, fingerprints = [], []
    for index in range(count):
        check_and_record(0.01, label=f"wp-click-image:{state.get('site_id', '')}:{index}")
        subject = str(queries[index % len(queries)])
        if index >= len(queries):
            subject += f", distinct editorial angle {index + 1}, {state['research']['keyword']}"
        url = provider.generate_image_url(subject, theme=article["title"], mode="auto_free")
        if not url or not filter_wp_images(settings["url"], [url], auth=auth):
            raise RuntimeError("요청한 수만큼 적합한 이미지를 준비하지 못했습니다. 발행을 중단했습니다.")
        fp = image_fingerprint(url)
        if any(same_photo(fp, old) for old in fingerprints):
            raise RuntimeError("같은 이미지가 중복되어 발행을 중단했습니다.")
        fingerprints.append(fp)
        images.append({"url": url, "alt": subject[:180], "model": provider.last_image_model,
                       "provenance": METADATA.get(url) or {"provider": provider.last_image_model},
                       "sha256": fp["sha"]})
    state["images"] = images
    state["stage_status"]["image"] = "ok"
    pipeline._write_state(state)
    return images


def clean_content(content):
    """Do not let generated active markup or unverified remote images reach WordPress."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(str(content), "html.parser")
    allowed = {"p", "h2", "h3", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td",
               "strong", "em", "blockquote", "a", "br"}
    for tag in list(soup.find_all(True)):
        if tag.parent is None:
            continue
        if tag.name in {"script", "style", "iframe", "object", "embed", "form", "img"}:
            tag.decompose()
        elif tag.name not in allowed:
            tag.unwrap()
        else:
            href = tag.get("href")
            tag.attrs = {}
            if tag.name == "a" and href and urlparse(href).scheme == "https":
                tag["href"] = href
                tag["rel"] = "noopener"
    return str(soup)


def wp_call(method, settings, suffix, **kwargs):
    response = requests.request(method, settings["url"].rstrip("/") + "/wp-json/wp/v2/" + suffix,
        auth=("huh0303@gmail.com", os.environ[settings["secret_name"]]), timeout=45,
        allow_redirects=False, **kwargs)
    response.raise_for_status()
    if response.status_code not in {200, 201}:
        raise RuntimeError("Unexpected WordPress response")
    return response.json()


def upload(settings, image, slug, index):
    from scripts.editorial_image_guard import guard_media_upload
    existing = wp_call("GET", settings, "media", params={"slug": f"{slug}-{index}", "context": "edit"})
    if existing:
        media = existing[0]
    else:
        parsed = urlparse(image["url"])
        allowed = {"images.pexels.com", "pixabay.com", "cdn.pixabay.com", "replicate.delivery", "pbxt.replicate.delivery"}
        if parsed.scheme != "https" or not (parsed.hostname in allowed or str(parsed.hostname).endswith(".replicate.delivery")):
            raise RuntimeError("이미지 공급자 주소를 확인할 수 없습니다.")
        with requests.get(image["url"], timeout=40, stream=True, allow_redirects=False) as response:
            response.raise_for_status()
            kind = response.headers.get("Content-Type", "").split(";")[0]
            if response.status_code != 200 or kind not in {"image/jpeg", "image/png", "image/webp"}:
                raise RuntimeError("invalid image response")
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > 12_000_000:
                    raise RuntimeError("image too large")
        guard_media_upload(settings["url"], bytes(data), auth=("huh0303@gmail.com", os.environ[settings["secret_name"]]))
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[kind]
        media = wp_call("POST", settings, "media", data=bytes(data), headers={
            "Content-Type": kind, "Content-Disposition": f'attachment; filename="{slug}-{index}.{ext}"'})
    updated = wp_call("POST", settings, f"media/{int(media['id'])}",
                      json={"alt_text": image["alt"], "slug": f"{slug}-{index}"})
    if updated.get("alt_text") != image["alt"] or urlparse(updated.get("source_url", "")).netloc != urlparse(settings["url"]).netloc:
        raise RuntimeError("WordPress image/ALT verification failed")
    return updated


def verify_post(settings, post, payload, media):
    from bs4 import BeautifulSoup
    remote = wp_call("GET", settings, f"posts/{int(post['id'])}", params={"context": "edit"})
    category_id = int(payload["category_id"])
    if category_id not in remote.get("categories", []):
        raise RuntimeError("카테고리 검증 실패")
    if payload["image_count"]:
        if int(remote.get("featured_media", 0)) != int(media[0]["id"]):
            raise RuntimeError("대표 이미지 검증 실패")
        body = remote.get("content", {}).get("raw", "")
        for image in media[1:]:
            if html.escape(image["source_url"], quote=True) not in body and image["source_url"] not in body:
                raise RuntimeError("본문 이미지 검증 실패")
    expected = "publish" if payload["publish_mode"] == "publish" else "draft"
    if remote.get("status") != expected:
        raise RuntimeError("발행 상태 검증 실패")
    if expected == "publish":
        url = remote.get("link", "")
        if urlparse(url).netloc != urlparse(settings["url"]).netloc or urlparse(url).scheme != "https":
            raise RuntimeError("게시 URL 검증 실패")
        public = requests.get(url, timeout=30, allow_redirects=False)
        public.raise_for_status()
        soup = BeautifulSoup(public.text, "html.parser")
        title = BeautifulSoup(remote.get("title", {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)
        if public.status_code != 200 or title not in soup.get_text(" ", strip=True):
            raise RuntimeError("공개 페이지 제목 검증 실패")
        public_images = " ".join(str(tag) for tag in soup.find_all("img"))
        for image in media:
            # Themes may choose resized variants; the original file stem must appear.
            stem = Path(urlparse(image["source_url"]).path).stem
            if stem not in public_images:
                raise RuntimeError("공개 페이지 이미지 검증 실패")
    return remote


def publish(state, payload, profile):
    settings = profile["wordpress"]
    slug = state["run_id"]
    existing = wp_call("GET", settings, "posts", params={"slug": slug, "status": "any", "context": "edit"})
    if existing:
        raise UncertainPublication("동일 작업의 글이 이미 있습니다. 관리자가 기존 글을 확인해야 합니다.")
    media = [upload(settings, image, slug, i) for i, image in enumerate(state["images"])]
    body = clean_content(state["article"]["content_html"])
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(body, "html.parser")
    sections = soup.find_all("h2")
    for i, image in enumerate(media[1:]):
        figure = soup.new_tag("figure")
        tag = soup.new_tag("img", src=image["source_url"], alt=state["images"][i + 1]["alt"])
        figure.append(tag)
        if i < len(sections):
            sections[i].insert_before(figure)
        else:
            soup.append(figure)
    from automation_hub.coupang_partners import apply_footer
    body = apply_footer(str(soup), state["article"]["title"], state["site_id"], profile.get("language", "en"))
    from scripts.create_manual_wp_draft import resolve_tag_ids
    tags = resolve_tag_ids(settings["url"], os.environ[settings["secret_name"]], state["article"].get("labels") or [])
    category_id = state["category_assignment"]["id"]
    post_data = {"slug": slug, "title": state["article"]["title"], "content": body, "status": "draft",
                 "categories": [category_id], "tags": tags, "featured_media": media[0]["id"] if media else 0,
                 "comment_status": "closed", "ping_status": "closed",
                 "meta": {"rank_math_description": state["article"].get("meta_description", "")}}
    try:
        post = wp_call("POST", settings, "posts", json=post_data)
    except Exception as exc:
        raise UncertainPublication("초안 저장 결과가 불확실합니다. 같은 작업을 재실행하지 마세요.") from exc
    state["remote_post_id"] = post["id"]
    pipeline._write_state(state)
    try:
        verify_post(settings, post, dict(payload, category_id=category_id, publish_mode="draft"), media)
        if payload["publish_mode"] == "publish":
            post = wp_call("POST", settings, f"posts/{int(post['id'])}", json={"status": "publish"})
        verified = verify_post(settings, post, dict(payload, category_id=category_id), media)
    except Exception as exc:
        raise UncertainPublication("글이 저장되었으나 최종 검증이 필요합니다. 관리자에게 기존 글 확인을 요청하세요.") from exc
    return {"url": verified["link"], "post_id": verified["id"], "title": state["article"]["title"],
            "verified_at": now(), "image_count": len(media), "category_verified": True,
            "category": payload["category"], "media_ids": [m["id"] for m in media]}


def run(job_id, payload):
    result = None
    for stage in ("research", "write", "image", "publish"):
        result = run_stage(job_id, payload, stage)
        if result["status"] == "review_required":
            return result
    return result


def run_stage(job_id, payload, stage):
    validate(payload)
    if not re.fullmatch(r"wpc-[a-f0-9]{32}", job_id):
        raise ValueError("invalid job id")
    if os.environ.get("PIPELINE_COST_HOLD", "true").lower() != "false":
        raise RuntimeError("기존 제작비용 보류 설정이 켜져 있습니다.")
    _, profile = pipeline._profile(payload["site_id"])
    if not os.environ.get(profile['wordpress']['secret_name']):
        raise RuntimeError("WordPress credential missing")
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    if stage == "research":
        if pipeline._state_path(job_id).exists():
            raise UncertainPublication("동일 작업의 재실행은 관리자 확인이 필요합니다.")
        state = research(job_id, payload, profile)
        state["wp_click_payload_hash"] = digest
        pipeline._write_state(state)
    else:
        state = pipeline._read_state(job_id)
        if state.get("wp_click_payload_hash") != digest:
            raise ValueError("job inputs changed")
        if stage == "write":
            pipeline.stage_write(job_id)
        elif payload["publish_mode"] == "publish" and state.get("source_review_required"):
            return {"job_id": job_id, "status": "review_required", "message": "출처 검토가 필요한 주제입니다. 자동 게시하지 않았습니다."}
        elif stage == "image":
            prepare_images(state, payload["image_count"], profile)
        elif stage == "publish":
            receipt = publish(state, payload, profile)
            return {"job_id": job_id, "status": "published_verified" if payload["publish_mode"] == "publish" else "draft_verified",
                    "receipt": receipt, "stages": {s: "ok" for s in ("research", "write", "image", "upload", "verify")}}
        else:
            raise ValueError("invalid stage")
    return {"job_id": job_id, "status": "running"}


def main():
    job_id = os.environ.get("WP_CLICK_JOB_ID", "")
    result = {"job_id": job_id, "status": "failed", "message": "작업을 시작하지 못했습니다."}
    try:
        payload = json.loads(os.environ.get("WP_CLICK_REQUEST_JSON", "{}"))
        stage = os.environ.get("WP_CLICK_STAGE", "")
        result = run_stage(job_id, payload, stage) if stage else run(job_id, payload)
    except UncertainPublication:
        result.update(status="verification_required", message="저장·발행 결과가 불확실합니다. 재발행하지 말고 관리자에게 확인해 주세요.")
    except Exception as exc:
        # Do not publish provider responses, keys, request URLs, or tracebacks to staff.
        result.update(message="제작 조건·인증·이미지 또는 품질 검증을 통과하지 못했습니다. 관리자에게 확인해 주세요.",
                      error_type=type(exc).__name__)
    output = ROOT / "artifacts/wp-click/result.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if re.fullmatch(r"wpc-[a-f0-9]{32}", job_id) and pipeline._state_path(job_id).exists():
        (output.parent / "audit.json").write_text(pipeline._state_path(job_id).read_text(encoding="utf-8"), encoding="utf-8")
    print(json.dumps({"job_id": job_id, "status": result["status"]}))
    return 0 if result["status"] in {"running", "published_verified", "draft_verified", "review_required"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
