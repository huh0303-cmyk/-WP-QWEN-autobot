"""Fixed settings. Everything that may change at runtime is overridable by env."""
from __future__ import annotations

import os

WIDTH, HEIGHT, FPS = 1080, 1920, 30
AUDIO_RATE = 48000

# Pacing (seconds)
LINE_GAP = 0.18          # silence after each spoken line
TAIL_HOLD = 0.6          # extra hold on the final CTA scene
DEFAULT_MAX_SECONDS = 58.0
MIN_SECONDS = 12.0

# Korean voices on Microsoft Edge TTS (free). Verified at runtime, not assumed.
VOICES = {
    "female": "ko-KR-SunHiNeural",
    "male": "ko-KR-InJoonNeural",
}
DEFAULT_VOICE = os.getenv("SHORTS_TTS_VOICE", VOICES["female"])
DEFAULT_RATE = os.getenv("SHORTS_TTS_RATE", "+8%")

# Free text engines, tried in order. Model ids are checked at runtime; a
# missing/retired model simply falls through to the next one.
GEMINI_MODELS_KO = tuple(
    m.strip() for m in os.getenv(
        "SHORTS_GEMINI_MODELS",
        "gemini-3.0-flash-lite,gemini-3.1-flash-lite,gemini-3.0-flash,gemini-2.0-flash,gemini-3.6-flash,gemini-3.8-flash",
    ).split(",") if m.strip()
)
GROQ_MODEL = os.getenv("SHORTS_GROQ_MODEL", "llama-3.3-70b-versatile")
OPENROUTER_MODEL = os.getenv("SHORTS_OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
CEREBRAS_MODEL = os.getenv("SHORTS_CEREBRAS_MODEL", "llama-3.3-70b")

# Coupang Partners requires this exact disclosure sentence on posts.
COUPANG_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
AD_BADGE = "광고 · 제휴 링크 수수료를 받을 수 있어요"
HEALTH_DISCLAIMER = "건강기능식품은 질병의 예방 및 치료를 위한 의약품이 아닙니다."
PRICE_NOTE = "가격·재고·혜택은 시점에 따라 달라질 수 있어요."
DEFAULT_CTA = "자세한 정보는 설명란 링크에서 확인하세요."

# Script shape
HOOK_MAX = 24
LINE_MAX = 42
BODY_MIN, BODY_MAX = 3, 7
SPOKEN_MIN, SPOKEN_MAX = 90, 330   # Hangul-weighted characters
SIMILARITY_LIMIT = 0.85             # duplicate-script gate (project policy)

HEALTH_CATEGORIES = {"health", "health_functional_foods", "supplement", "supplements", "건강", "건강기능식품"}
