"""Short-form script: free LLM chain -> fact/claim gates -> deterministic fallback.

Order: Gemini (keys 1..3, Korean model chain) -> Groq -> OpenRouter(:free)
-> Cerebras -> template built only from operator facts. A script that fails
any gate is discarded and the next engine is tried, so the job never stalls
on one provider and never ships an unchecked claim.
"""
from __future__ import annotations

import difflib
import json
import os
import re
from dataclasses import dataclass, field

from . import config
from .product import Product

# Always rejected: unverifiable superlatives, guarantees and false urgency.
BANNED = [
    "최저가", "역대급", "무조건", "100%", "백퍼", "완치", "특효", "기적", "부작용 없", "부작용이 없",
    "효과 보장", "보장합니다", "의사 추천", "의사가 추천", "약사 추천", "전문가 추천", "품절 임박",
    "오늘만", "마감 임박", "단 하루", "평생", "영구", "공짜", "무료로 드",
]
# Allowed only when the operator's own facts contain the same word.
SENSITIVE = [
    "치료", "예방", "개선", "완화", "질병", "암", "당뇨", "고혈압", "혈압", "혈당", "다이어트", "체지방",
    "면역", "해독", "디톡스", "주름", "미백", "탈모", "1위", "인증", "특허", "임상", "FDA", "식약처",
    "판매량", "리뷰", "후기", "별점", "할인", "세일", "특가", "가격",
]

# Josa helpers ---------------------------------------------------------------

def _has_batchim(word: str) -> bool:
    for ch in reversed(word.strip()):
        if "가" <= ch <= "힣":
            return (ord(ch) - 0xAC00) % 28 != 0
        if ch.isdigit():
            return ch in "013678"
        if ch.isalpha():
            return ch.lower() in "lmnr"
    return False


def josa(word: str, pair: str) -> str:
    """josa('상품', '이에요/예요') -> '상품이에요'."""
    a, b = pair.split("/")
    return word + (a if _has_batchim(word) else b)


# Script model ---------------------------------------------------------------

@dataclass
class Script:
    hook: str
    body: list[str]
    cta: str
    title: str
    hashtags: list[str]
    engine: str = "template"
    attempts: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)

    @property
    def lines(self) -> list[str]:
        return [self.hook, *self.body, self.cta]

    def to_dict(self) -> dict:
        return {"hook": self.hook, "body": self.body, "cta": self.cta, "title": self.title,
                "hashtags": self.hashtags, "engine": self.engine, "attempts": self.attempts,
                "flags": self.flags}


def spoken_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def _norm_num(s: str) -> str:
    return s.replace(",", "")


def validate(script: Script, product: Product, previous: list[str] | None = None) -> list[str]:
    """Return a list of gate failures (empty = pass)."""
    errs: list[str] = []
    facts = product.facts_text()
    joined = " ".join(script.lines + [script.title])
    if not script.hook or len(script.hook) > config.HOOK_MAX:
        errs.append(f"hook length must be 1..{config.HOOK_MAX}")
    if not (config.BODY_MIN <= len(script.body) <= config.BODY_MAX):
        errs.append(f"body must have {config.BODY_MIN}..{config.BODY_MAX} lines")
    for ln in script.lines:
        if len(ln) > config.LINE_MAX:
            errs.append(f"line too long ({len(ln)}>{config.LINE_MAX}): {ln}")
    total = sum(spoken_len(x) for x in script.lines)
    if not (config.SPOKEN_MIN <= total <= config.SPOKEN_MAX):
        errs.append(f"spoken length {total} outside {config.SPOKEN_MIN}..{config.SPOKEN_MAX}")
    if not script.title or len(script.title) > 60:
        errs.append("title must be 1..60 chars")
    for w in BANNED:
        if w.lower() in joined.lower():
            errs.append(f"banned expression: {w}")
    for w in SENSITIVE:
        if w.lower() in joined.lower() and w.lower() not in facts.lower():
            errs.append(f"unsupported claim word (not in facts): {w}")
    fact_nums = {_norm_num(n) for n in re.findall(r"\d[\d,\.]*", facts)}
    for n in re.findall(r"\d[\d,\.]*", joined):
        if _norm_num(n).rstrip(".") not in {x.rstrip(".") for x in fact_nums}:
            errs.append(f"number not in facts: {n}")
    if re.search(r"[぀-ヿ一-鿿]", joined):
        errs.append("contains Chinese/Japanese characters")
    hangul = len(re.findall(r"[가-힣]", joined))
    if hangul < 0.6 * len(re.sub(r"[\s\d\W]", "", joined) or "x"):
        errs.append("script is not primarily Korean")
    if product.is_health and not product.features:
        # Without operator facts a health script may only describe, never claim.
        for w in ("효과", "좋아요", "도움"):
            if w in joined:
                errs.append(f"health product without facts cannot say: {w}")
    if max_similarity(script, previous) >= config.SIMILARITY_LIMIT:
        errs.append(f"too similar to a previous script (>= {config.SIMILARITY_LIMIT})")
    return errs


def max_similarity(script: Script, previous: list[str] | None) -> float:
    text = " ".join(script.lines)
    return max((difflib.SequenceMatcher(None, text, p).ratio() for p in previous or [] if p), default=0.0)


# Template fallback ----------------------------------------------------------

def template_script(product: Product) -> Script:
    name = product.short_name
    if product.target:
        hook = f"{josa(product.target, '이라면/라면')} 주목하세요"
        if len(hook) > config.HOOK_MAX:
            hook = "이 제품, 한번 보세요"
    else:
        hook = f"{name} 살펴볼게요" if len(name) <= config.HOOK_MAX - 7 else "이 제품, 한번 보세요"
    body = [f"오늘 소개할 제품은 {name}입니다"]
    for f in product.features[: config.BODY_MAX - 2]:
        f = f.rstrip(". ")
        if len(f) > config.LINE_MAX:
            f = f[: config.LINE_MAX - 1].rstrip() + "…"
        body.append(f)
    if product.target and len(body) < config.BODY_MAX:
        line = f"{product.target}에게 잘 어울리는 구성이에요"
        if len(line) <= config.LINE_MAX:
            body.append(line)
    if len(body) < config.BODY_MAX:
        body.append("구성과 상세 정보는 꼭 직접 비교해 보세요")
    if product.show_price and product.price and len(body) < config.BODY_MAX:
        body.append(f"게시 시점 가격은 {product.price}였어요")
    generic = ["사용 방법과 주의사항도 함께 확인해 보세요",
               "상세 페이지에서 구성과 용량을 먼저 확인해 보세요",
               "나에게 필요한 제품인지 천천히 따져 보세요"]
    spoken = lambda: sum(spoken_len(x) for x in [hook, *body, config.DEFAULT_CTA])  # noqa: E731
    for line in generic:
        if len(body) >= config.BODY_MAX:
            break
        if len(body) < config.BODY_MIN or spoken() < config.SPOKEN_MIN:
            body.append(line)
    title = f"{name} 핵심만 정리"
    tags = product.hashtags[:3] or [f"#{re.sub(r'\s+', '', name)[:15]}"]
    return Script(hook=hook, body=body, cta=config.DEFAULT_CTA, title=title,
                  hashtags=tags + ["#쇼핑", "#추천템", "#shorts"], engine="template")


# LLM engines ----------------------------------------------------------------

def build_prompt(product: Product, retry_note: str = "") -> str:
    facts = "\n".join(f"- {f}" for f in product.features) or "- (추가 정보 없음: 제품명과 카테고리만 사용)"
    price = f"\n가격(언급 허용): {product.price}" if product.show_price and product.price else "\n가격: 언급 금지"
    health = ("\n이 제품은 건강기능식품/건강 관련 상품이다. 질병의 예방·치료·완화 표현, 효능 단정 금지. "
              "아래 사실에 적힌 기능성 문구만 그대로 사용할 수 있다.") if product.is_health else ""
    return f"""너는 한국어 쇼핑 쇼츠(30~45초) 대본 작가다. 아래 '사실'에 있는 정보만 사용해 대본을 쓴다.

제품명: {product.name}
짧은 이름: {product.short_name}
카테고리: {product.category or '미지정'}
추천 대상: {product.target or '미지정'}{price}{health}
사실:
{facts}

규칙:
- 사실에 없는 숫자, 순위, 판매량, 후기, 할인, 인증, 효능을 절대 만들지 않는다.
- 금지 표현: 최저가, 역대급, 무조건, 100%, 완치, 기적, 부작용 없음, 오늘만, 품절 임박, 전문가/의사 추천.
- hook: 첫 2초에 멈추게 하는 질문이나 상황 한 문장(24자 이내).
- body: {config.BODY_MIN}~{config.BODY_MAX}문장, 문장당 40자 이내, 말하듯 자연스러운 해요체.
- cta: "{config.DEFAULT_CTA}" 그대로.
- title: 60자 이내, 과장 없이 구체적으로. 연도 넣지 않기.
- hashtags: 3~5개, '#'로 시작, 공백 없음.
- 한글로만 작성(브랜드 영문 표기는 허용). 한자·일본어 금지.
{retry_note}
JSON 하나만 출력: {{"hook": "...", "body": ["..."], "cta": "...", "title": "...", "hashtags": ["#..."]}}"""


def _parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in response")
    return json.loads(m.group(0))


def _to_script(data: dict, engine: str) -> Script:
    body = [str(x).strip() for x in data.get("body", []) if str(x).strip()]
    tags = [("#" + str(t).lstrip("#").replace(" ", "")) for t in data.get("hashtags", []) if str(t).strip()]
    if "#shorts" not in [t.lower() for t in tags]:
        tags.append("#shorts")
    return Script(hook=str(data.get("hook", "")).strip(), body=body,
                  cta=str(data.get("cta") or config.DEFAULT_CTA).strip(),
                  title=str(data.get("title", "")).strip(), hashtags=tags[:6], engine=engine)


def _post(url: str, headers: dict, payload: dict, timeout: int = 90) -> dict:
    import requests

    r = requests.post(url, headers=headers, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()


def _gemini(prompt: str):
    keys = [os.getenv(k, "").strip() for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GOOGLE_API_KEY")]
    for ki, key in enumerate(k for k in keys if k):
        for model in config.GEMINI_MODELS_KO:
            def call(key=key, model=model):
                data = _post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    {"x-goog-api-key": key},
                    {"contents": [{"parts": [{"text": prompt}]}],
                     "generationConfig": {"temperature": 0.8, "maxOutputTokens": 2048,
                                          "responseMimeType": "application/json"}},
                )
                cand = (data.get("candidates") or [{}])[0]
                return "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
            yield f"gemini:{model}:key{ki + 1}", call


def _openai_compatible(name: str, url: str, env: str, model: str, prompt: str):
    key = os.getenv(env, "").strip()
    if not key:
        return
    def call():
        data = _post(url, {"Authorization": f"Bearer {key}"},
                     {"model": model, "temperature": 0.8,
                      "messages": [{"role": "user", "content": prompt}]})
        return data["choices"][0]["message"]["content"]
    yield f"{name}:{model}", call


def _engines(prompt: str):
    yield from _gemini(prompt)
    yield from _openai_compatible("groq", "https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", config.GROQ_MODEL, prompt)
    yield from _openai_compatible("openrouter", "https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", config.OPENROUTER_MODEL, prompt)
    yield from _openai_compatible("cerebras", "https://api.cerebras.ai/v1/chat/completions", "CEREBRAS_API_KEY", config.CEREBRAS_MODEL, prompt)


def write_script(product: Product, *, use_llm: bool = True, previous: list[str] | None = None,
                 log=print) -> Script:
    attempts: list[str] = []
    if use_llm:
        for label, call in _engines(build_prompt(product)):
            try:
                text = call()
                script = _to_script(_parse_json(text), label)
                errs = validate(script, product, previous)
                if not errs:
                    script.attempts = attempts + [f"{label}: ok"]
                    log(f"[script] {label} passed all gates")
                    return script
                attempts.append(f"{label}: gate fail ({'; '.join(errs[:4])})")
                log(f"[script] {label} rejected by gates: {errs[:4]}")
            except Exception as exc:  # noqa: BLE001 - provider failure -> next provider
                status = getattr(getattr(exc, "response", None), "status_code", None)
                attempts.append(f"{label}: {type(exc).__name__}{f' {status}' if status else ''}")
                log(f"[script] {label} failed: {type(exc).__name__} {status or ''}".rstrip())
        if not attempts:
            attempts.append("no free LLM key configured")
    script = template_script(product)
    errs = validate(script, product, None)
    if errs:
        raise RuntimeError("template script failed gates (fix product facts): " + "; ".join(errs))
    sim = max_similarity(script, previous)
    if sim >= config.SIMILARITY_LIMIT:
        # Fact-only template is safe but formulaic: never block, always flag for human review.
        script.flags.append(f"similar_to_previous_script:{sim:.2f}")
    script.attempts = attempts + ["template: ok"]
    log("[script] using fact-only template script")
    return script
