# -*- coding: utf-8 -*-
"""자동 생산용 대본 작가 (무료 모델만: Gemini 무료 → Groq).

카테고리와 서울샵 실제 상품 목록을 주면 pipeline 형식의 대본 JSON 을 돌려준다.
- 상품 이름은 목록에 있는 이름만 쓴다 (없으면 상품 없이 정보형 + 서울샵 코너 안내).
- 효능 단정·가짜 후기·없는 수치 금지. 상품명에 적힌 사실(용량, SPF 등)만 쓴다.
- 결과는 pipeline.validate 를 통과해야 하며, 실패하면 다음 모델로 넘어간다.
"""
import json
import random
import re
import urllib.request
from datetime import datetime

from . import modes
from .common import FactoryError, env_key

CATEGORIES = {
    "celeb": {"badge": "연예인 꿀템", "collection": "K-Beauty", "angle": "연예인 공항패션·대기실처럼 따라 하기 쉬운 뷰티 루틴 (실제 연예인이 썼다고 말하지 말 것)"},
    "shopping": {"badge": "생활 쇼핑", "collection": "K-Life", "angle": "실제 상품의 이름과 용도를 정확히 확인하는 생활 쇼핑"},
    "beauty": {"badge": "K-Beauty", "collection": "K-Beauty", "angle": "화장품 표시사항과 사용 방법을 확인하는 뷰티 정보"},
    "health": {"badge": "건강 꿀팁", "collection": "K-Health", "angle": "건강기능식품·생활 건강 고르는 법 (효능 단정 금지, 공식 표시·섭취량·상담 같은 확인 가능한 사실)"},
    "travel": {"badge": "여행 꿀템", "collection": "K-Trip", "angle": "출국·기내·여행지에서 바로 쓰는 준비 요령과 여행용 상품"},
    "hotel": {"badge": "호텔·트립 꿀팁", "collection": "K-Hotels", "angle": "호텔·숙소 예약할 때 손해 안 보는 확인 요령"},
    "travel_hotel": {"badge": "여행·호텔", "collection": "K-Trip", "angle": "여행 준비와 숙소 예약 조건을 공식 정보로 확인하는 방법"},
    "animals": {"badge": "동물 이야기", "collection": None, "angle": "동물의 관찰 가능한 행동을 정확히 설명하고 출처를 표시"},
}

PROMPT = """너는 10년차 한국어 쇼핑 쇼츠 작가다. 아래 조건으로 25~35초 세로 쇼츠 대본을 JSON 하나로만 답하라.
카테고리: {badge} / 방향: {angle} / 요청 주제: {topic}
쓸 수 있는 서울샵 상품(이름 그대로만 사용, 0~3개 선택, 맞는 게 없으면 비워라):
{products}
최근 다룬 주제(겹치지 말 것): {recent}

규칙
- 첫 장면 훅 공식: {formula}. "안녕하세요", "오늘은" 금지.
- 권장 장면 역할 순서: {roles}
- 카테고리별 추가 규칙: {rules}
- 장면 8~10개, 한 장면 한 문장 25자 안팎, 구어체 존댓말.
- 사실만: 상품명에 적힌 정보, 널리 확인되는 규칙·상식. 효능 단정·100%·1위·최저가·가짜 후기 금지.
- 숫자·영문은 tts_text 에 한글 읽는 법을 따로 적는다 (예: "100ml" → "백 밀리리터").
- 마지막 장면 role 은 "cta", 담백하게 {cta}.
- 각 장면 visual 은 Pexels/Pixabay 에서 찾을 영어 검색어 2개 (대사와 화면이 정확히 맞게, 사람 얼굴 클로즈업보다 손·제품·장소 위주).
- emphasis 는 자막에서 노란색으로 강조할 핵심 단어 1개.
- must 는 그 장면 영상의 제목·태그에 꼭 들어가야 할 영어 단어 1~3개 (예: ["sunscreen"]).

JSON 형식:
{{"title": {{"line1": "9자 이내", "line2": "10자 이내 강조"}},
 "products_shown": [{{"name": "목록의 이름 그대로", "short": "화면용 12자 이내"}}],
 "scenes": [{{"text": "...", "tts_text": "...", "emphasis": ["..."], "visual": ["...", "..."], "must": ["..."], "role": "hook|body|cta", "sfx": "whoosh|pop|ding|"}}],
 "upload_summary": "설명 첫 줄 1문장", "hashtags": ["#..."]}}"""


def _post(url, body, headers, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _gemini(prompt):
    for name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        key = env_key(name)
        if not key:
            continue
        for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
            try:
                d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                          {"contents": [{"parts": [{"text": prompt}]}],
                           "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"}}, {})
                yield f"gemini:{model}", d["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                print(f"  [작가] {model} 실패: {str(e)[:120]}")


def _groq(prompt):
    key = env_key("GROQ_API_KEY")
    if not key:
        return
    try:
        d = _post("https://api.groq.com/openai/v1/chat/completions",
                  {"model": "llama-3.3-70b-versatile", "temperature": 0.8, "response_format": {"type": "json_object"},
                   "messages": [{"role": "user", "content": prompt}]}, {"Authorization": f"Bearer {key}"})
        yield "groq:llama-3.3-70b", d["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"  [작가] groq 실패: {str(e)[:120]}")


def write(category, catalog, recent=(), validate=None, topic=""):
    if category not in CATEGORIES:
        raise FactoryError(f"카테고리는 {list(CATEGORIES)} 중 하나")
    c = CATEGORIES[category]
    template = modes.template(category)
    items = []
    for w in catalog.get("widgets", []):
        if c["collection"] and c["collection"].lower() in w["title"].lower():
            items += [it["name"] for it in w["items"]]
    random.shuffle(items)
    cta = "관련 상품이 있다면 서울샵에서 확인하도록 안내" if c["collection"] else "원본과 출처를 설명에서 확인하도록 안내"
    prompt = PROMPT.format(badge=c["badge"], angle=c["angle"], topic=topic or "자유 선택",
                           cta=cta, products="\n".join(f"- {n}" for n in items[:25]) or "(없음)",
                           formula=template["hook_formula"], roles=" → ".join(template["scene_roles"]),
                           rules=" / ".join(template["editorial_rules"]),
                           recent=", ".join(recent) or "(없음)")
    errors = []
    for gen in (_gemini, _groq):
        for engine, text in gen(prompt):
            try:
                s = json.loads(re.sub(r"^```(json)?|```$", "", text.strip()))
                s["category"] = category
                s["badge"] = c["badge"]
                s["id"] = datetime.now().strftime("%Y%m%d_%H%M") + f"_{category}"
                s["writer"] = engine
                for sc in s.get("scenes", []):
                    if not sc.get("tts_text"):
                        sc.pop("tts_text", None)
                if validate:
                    validate(s)
                return s
            except Exception as e:
                errors.append(f"{engine}: {str(e)[:160]}")
                print(f"  [작가] {engine} 대본 불합격 → 다음 모델: {str(e)[:160]}")
    raise FactoryError("무료 작가 모델이 모두 실패했습니다: " + " | ".join(errors[-4:]))
