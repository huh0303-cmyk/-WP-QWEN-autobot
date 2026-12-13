# -*- coding: utf-8 -*-
"""AI 연출 이미지 (무료). 저작권 걱정되는 상품 사진 대신, 실제 사람·브랜드를 닮지 않은 연출 사진을 만든다.

순서: Pollinations(FLUX, 무료·키 없음) → Hugging Face FLUX.1-schnell(HF_TOKEN 있을 때) → 실패하면 None
규칙: 실제 연예인·실존 인물 이름, 브랜드 로고·상표 글자를 프롬프트에 넣지 않는다 (NEGATIVE 고정).
"""
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .common import env_key

STYLE = ("premium editorial commercial photography, soft natural light, shallow depth of field, clean composition, "
         "high-end Korean beauty magazine look, photorealistic, 8k detail")
NEGATIVE = "no text, no letters, no logo, no brand name, no watermark, not a real celebrity, unbranded packaging"
BANNED_WORDS = ["jennie", "iu ", "suzy", "jisoo", "rose", "lisa", "karina", "wonyoung", "bts", "blackpink", "celebrity"]


def _clean(prompt):
    p = prompt.lower()
    for w in BANNED_WORDS:
        if w in p:
            raise ValueError(f"AI 이미지 프롬프트에 실존 인물/연예인 단어 금지: {w}")
    return f"{prompt}, {STYLE}, {NEGATIVE}"


def _ok_image(path: Path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            return w >= 700 and h >= 1200
    except Exception:
        return False


def pollinations(prompt, out: Path, seed=7, w=1088, h=1920):
    q = urllib.parse.quote(_clean(prompt))
    url = (f"https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&model=flux&nologo=true&private=true"
           f"&enhance=false&seed={seed}")
    tok = env_key("POLLINATIONS_TOKEN")
    headers = {"User-Agent": "london-shorts-factory/1.0"}
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            out.write_bytes(data)
            if _ok_image(out):
                return out
            print(f"    [AI 이미지] 크기·형식 이상 (시도 {k + 1})")
        except Exception as e:
            print(f"    [AI 이미지] pollinations 실패 {k + 1}: {str(e)[:120]}")
            if "402" in str(e) or "401" in str(e):  # 무료로 안 됨 → 바로 포기
                return None
        time.sleep(15 + 10 * k)
    return None


def huggingface(prompt, out: Path, seed=7):
    tok = env_key("HF_TOKEN", "HUGGINGFACE_TOKEN", "HUGGING_FACE_HUB_TOKEN")
    if not tok:
        return None
    import json
    body = json.dumps({"inputs": _clean(prompt), "parameters": {"width": 768, "height": 1344, "seed": seed}}).encode()
    for model in ("black-forest-labs/FLUX.1-schnell", "stabilityai/stable-diffusion-xl-base-1.0"):
        try:
            req = urllib.request.Request(f"https://router.huggingface.co/hf-inference/models/{model}", data=body,
                                         headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                                                  "Accept": "image/png"})
            with urllib.request.urlopen(req, timeout=180) as r:
                out.write_bytes(r.read())
            if _ok_image(out):
                return out
        except Exception as e:
            print(f"    [AI 이미지] HF {model} 실패: {str(e)[:120]}")
    return None


def make(prompt, out: Path, seed=7):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and _ok_image(out):
        return out
    return pollinations(prompt, out, seed) or huggingface(prompt, out.with_suffix(".png"), seed)
