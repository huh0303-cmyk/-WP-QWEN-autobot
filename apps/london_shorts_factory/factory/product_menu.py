"""브라우저 수동 검수와 편집 가능한 무료 대본."""
import re
import webbrowser
from urllib.parse import quote_plus

from . import product
from .common import FactoryError, save_json


def ask(label, default=""):
    hint = f" [{default}]" if default else ""
    return input(f"{label}{hint}: ").strip() or default


def yes(label):
    return ask(label + " (y/N)").casefold() in {"y", "yes", "예"}


def browser(label, url):
    product.web_url(url)
    print(f"{label}\n{url}")
    if yes("기본 브라우저에서 열까요?"):
        if not webbrowser.open(url):
            print("위 주소를 브라우저에 붙여넣어 주세요.")


def route(value):
    if not value:
        raise FactoryError("상품명 또는 URL을 입력하세요.")
    if not re.match(r"(?i)^https?://", value):
        if "://" in value or re.match(r"(?i)^(?:www\.|[a-z0-9.-]+\.[a-z]{2,}/)", value):
            raise FactoryError("URL은 https:// 로 시작하는 전체 주소를 입력하세요.")
        return "name", "https://www.coupang.com/np/search?q=" + quote_plus(value)
    u = product.web_url(value)
    if u.hostname in product.PRODUCT_HOSTS:
        product.product_id(value)
        return "product", value
    if u.hostname in {"link.coupang.com", "coupa.ng"}:
        return "short_product", value
    return "video", value


def collect(work):
    value = ask("상품명, 쿠팡 상품 URL 또는 제품 영상 URL")
    kind, url = route(value)
    browser({"name": "쿠팡 후보에서 상품을 선택하세요.", "product": "정확한 모델과 옵션을 확인하세요.",
             "short_product": "링크를 열고 쿠팡 도착 상품과 옵션을 확인하세요.",
             "video": "영상 원본의 출처와 시연 모델·옵션을 확인하세요."}[kind], url)
    job = {"input": value, "input_kind": kind, "asset": {}}
    job["name"] = ask("상품 페이지에서 확인한 상품명", value if kind == "name" else "")
    if kind == "video":
        browser("같은 모델의 쿠팡 후보를 확인하세요.", "https://www.coupang.com/np/search?q=" + quote_plus(job["name"]))
    job["product_url"] = ask("선택한 옵션의 쿠팡 개별 상품 주소", value if kind == "product" else "")
    product.product_id(job["product_url"])
    job["model"] = ask("상품 페이지의 정확한 모델명")
    job["option"] = ask("선택한 색상·규격 등 옵션 (단일 옵션이면 '단일')")
    product.required(job, ("name", "model", "option"), "상품명·정확한 모델·옵션을 입력하세요.")
    a = job["asset"]
    a["origin"] = ask("작품 원본 URL (직접 촬영한 파일은 '직접 촬영')", value if kind == "video" else "")
    a["permitted"] = yes("이 작품의 권리자가 편집 및 제휴 광고용 쇼츠 사용을 허락했고 증빙이 있습니까?")
    if a["permitted"]:
        a["owner"] = ask("권리자")
        a["scope"] = ask("증빙에서 확인한 허락 범위·기간·표기 조건")
        a["evidence"] = ask("이 작품의 허락 문서·메일·캡처 파일 경로 (발견 페이지 주소만으로는 접수 불가)").strip('"')
        a["model"] = ask("영상에서 독립적으로 확인한 실물 모델명")
        a["option"] = ask("영상에서 확인한 실물 옵션")
        a["matches"] = yes("로컬 영상 속 실물이 선택 상품·옵션과 일치합니까?")
        if a["matches"]:
            a["clip"] = ask("확인한 로컬 MP4의 전체 경로").strip('"')
            if a["origin"] == "직접 촬영":
                a["origin"] = product.local_file(a["clip"], "직접 촬영한 MP4의 전체 경로가 필요합니다.").as_uri()
    try:
        clip, proof = product.rights_check(job)
        a["reviewed_clip_sha256"] = product.digest(clip)
        a["reviewed_evidence_sha256"] = product.digest(proof)
    except FactoryError as exc:
        save_json(work / "입력기록.json", job)
        raise FactoryError(f"{exc}\n컷 요청서 → {product.cut_request(work, job, exc)}") from exc

    browser("쿠팡 파트너스 공식 상품 링크 생성 화면", "https://partners.coupang.com/#affiliate/ws/link")
    job["affiliate"] = ask("공식 화면에서 이 상품용으로 생성한 파트너스 URL")
    product.affiliate_link(job["affiliate"])
    browser("생성한 링크를 열어 최종 도착 모델과 선택 옵션을 대조하세요.", job["affiliate"])
    job["landing"] = ask("브라우저 최종 도착 상품 URL")
    job["landing_model"] = ask("최종 도착 화면의 모델명")
    job["landing_option"] = ask("최종 도착 화면의 선택 옵션")
    job["link_reviewed"] = yes("붙여넣은 링크의 공식 생성과 최종 상품·옵션 일치를 직접 확인했습니까?")
    product.link_check(job, False)

    print("\n장면별 대본을 편집하세요. Enter로 기본 문장을 사용합니다. 상품 페이지·영상에서 확인한 사실만 쓰세요.")
    job["lines"] = [ask(f"장면 {i}", line) for i, line in enumerate(product.default_lines(job), 1)]
    print("\n" + "\n".join(job["lines"]))
    job["facts_reviewed"] = yes("다섯 문장을 검토했고 모든 상품 설명이 확인한 사실과 일치합니까?")
    return job


def main(settings):
    work = product.new_work()
    try:
        job = collect(work)
        dest = product.produce(job, settings, work)
    except (KeyboardInterrupt, EOFError):
        raise FactoryError("상품 작업을 취소했습니다.") from None
    print(f"검수 합격 → {dest}")
    return 0
