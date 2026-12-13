"""Write the next SeoulTopik long-form lesson (JSON) with a free LLM.

usage: python write_lesson.py <state.json> <out_lesson.json> [--series 12|34|56] [--words 18]

Series rotate by Korean weekday (Mon/Thu 12, Tue/Fri 34, Wed/Sat 56, Sun 12)
unless --series is given. Continues the channel's proven
"[TOPIK1급-2급] 어휘 N강 - Vocabulary - Lesson N | Từ vựng tiếng Hàn ... bài N" format.
"""
import argparse, datetime as dt, json, os, re, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

SERIES = {
    "12": {"label": "TOPIK1급-2급", "label_sp": "TOPIK 1급-2급", "vi": "sơ cấp", "en": "Beginner", "topik": "TOPIK I",
           "level": "TOPIK I level 1-2 (beginner)"},
    "34": {"label": "TOPIK 3급-4급", "label_sp": "TOPIK 3급-4급", "vi": "Trung cấp", "en": "Intermediate", "topik": "TOPIK II",
           "level": "TOPIK II level 3-4 (intermediate)"},
    "56": {"label": "TOPIK5급-6급", "label_sp": "TOPIK 5급-6급", "vi": "cao cấp", "en": "Advanced", "topik": "TOPIK II",
           "level": "TOPIK II level 5-6 (advanced)"},
}
WEEKDAY_SERIES = {0: "12", 1: "34", 2: "56", 3: "12", 4: "34", 5: "56", 6: "12"}
SINO = ["영", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구"]


def sino_number(n):
    if n == 0:
        return "영"
    out = ""
    for unit, name in ((1000, "천"), (100, "백"), (10, "십")):
        d, n = divmod(n, unit)
        if d:
            out += ("" if d == 1 else SINO[d]) + name
    if n:
        out += SINO[n]
    return out


PROMPT = """You write one lesson for a Korean-learning YouTube channel whose viewers are mostly Vietnamese learners.
Level: {level}. Lesson number: {num}.
Write {nwords} useful, real TOPIK vocabulary words for this level around ONE everyday or exam theme of your choice.
Do NOT use any of these words already taught: {used}.

Return ONLY JSON (no markdown) with this exact shape:
{{
 "theme_ko": "short Korean theme, e.g. 카페에서 쓰는 한국어",
 "theme_en": "English theme",
 "theme_vi": "Vietnamese theme",
 "words": [
   {{"ko": "dictionary form", "rom": "romanization with hyphens between syllables", "en": "short English meaning",
     "vi": "short Vietnamese meaning", "example": "natural Korean example sentence using the word",
     "highlight": "the exact substring of example that is the word as used", "example_en": "English translation",
     "example_vi": "Vietnamese translation"}}
 ],
 "dialogue": {{"title_ko": "실전 회화", "title_en": "short English place/situation",
   "role_a": "Korean role name (2-3 letters, e.g. 직원)", "role_a_en": "English role",
   "role_b": "Korean role name (e.g. 손님)", "role_b_en": "English role",
   "lines": [{{"role": "a or b", "ko": "Korean line", "en": "English", "vi": "Vietnamese"}}]}},
 "quiz": [
   {{"prompt": "one Korean sentence the learner hears", "options": ["4 short Korean answers"], "answer": 1}}
 ],
 "next_theme_ko": "Korean theme for the next lesson"
}}
Rules:
- exactly {nwords} words, 6 dialogue lines alternating a,b,a,b,a,b, exactly 4 quiz items with 4 options each.
- quiz items follow the TOPIK listening type "다음을 듣고 알맞은 대답을 고르십시오": prompt is a question or remark, the correct option is the natural reply. Use the lesson words. Original sentences only, never copy real TOPIK exam questions.
- Write every number in Korean text in Hangul words, never digits.
- Korean must be natural and correct for the level. Vietnamese must be correct with full diacritics.
- Keep each Korean example under 22 characters and each meaning under 28 characters.
"""


def call_gemini(prompt):
    from gemini_text import gemini_generate_text
    return gemini_generate_text(prompt, temperature=0.6, language="en")


def call_groq(prompt):
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GROQ_API_KEY missing")
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=120,
                      headers={"Authorization": f"Bearer {key}"},
                      json={"model": "llama-3.3-70b-versatile", "temperature": 0.6,
                            "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])


HANGUL = re.compile(r"[가-힣]")


def validate(d, nwords, used):
    errs = []
    words = d.get("words", [])
    if len(words) < nwords - 2:
        errs.append(f"words {len(words)}")
    seen = set()
    for w in words:
        for k in ("ko", "en", "vi", "example", "example_en", "example_vi"):
            if not str(w.get(k, "")).strip():
                errs.append(f"missing {k} in {w.get('ko')}")
        if w.get("ko") in seen or w.get("ko") in used:
            errs.append(f"duplicate {w.get('ko')}")
        seen.add(w.get("ko"))
        if not HANGUL.search(w.get("example", "")):
            errs.append("example not Korean")
        if re.search(r"\d", w.get("example", "")):
            errs.append("digit in example")
    lines = d.get("dialogue", {}).get("lines", [])
    if len(lines) < 4:
        errs.append("dialogue short")
    q = d.get("quiz", [])
    if len(q) < 3:
        errs.append("quiz short")
    for it in q:
        if len(it.get("options", [])) != 4 or int(it.get("answer", 0)) not in (1, 2, 3, 4):
            errs.append("bad quiz item")
    return errs


def fix_highlight(w):
    ex, hl = w["example"], (w.get("highlight") or "").strip()
    if hl and hl in ex:
        return hl
    stem = w["ko"][:-1] if w["ko"].endswith("다") and len(w["ko"]) > 1 else w["ko"]
    for n in range(len(stem), 0, -1):
        if stem[:n] in ex:
            i = ex.index(stem[:n])
            j = i + n
            while j < len(ex) and HANGUL.match(ex[j]) and j - i < n + 2:
                j += 1
            return ex[i:j]
    return ""


def romanize(ko):
    try:
        from hangul_romanize import Transliter
        from hangul_romanize.rule import academic
        return Transliter(academic).translit(ko)
    except Exception:
        return ""


def build_lesson(d, series, num, nwords):
    s = SERIES[series]
    words = d["words"][:nwords]
    for w in words:
        w["highlight"] = fix_highlight(w)
        if not w.get("rom"):
            w["rom"] = romanize(w["ko"])
    dl = d["dialogue"]
    roles = {"a": (dl.get("role_a", "A"), dl.get("role_a_en", "")), "b": (dl.get("role_b", "B"), dl.get("role_b_en", ""))}
    lines = []
    for i, ln in enumerate(dl["lines"][:6]):
        r = "a" if str(ln.get("role", "a")).lower().startswith("a") else "b"
        lines.append({"role": roles[r][0], "role_en": roles[r][1], "voice": "staff" if r == "a" else "guest",
                      "side": "left" if r == "a" else "right", "ko": ln["ko"], "en": ln.get("en", ""), "vi": ln.get("vi", "")})
    quiz = []
    for it in d["quiz"][:4]:
        ans = int(it["answer"])
        quiz.append({"instruction": "다음을 듣고 알맞은 대답을 고르십시오.", "instruction_voice": "teacher",
                     "prompt": it["prompt"], "prompt_voice": "staff", "options": it["options"], "answer": ans,
                     "answer_text": f"정답은 {SINO[ans]} 번입니다. {it['options'][ans - 1]}"})
    num_ko = sino_number(num)
    level_ko = {"12": "일급 이급", "34": "삼급 사급", "56": "오급 육급"}[series]
    title = f"[{s['label']}] 어휘 {num}강 - Vocabulary - Lesson {num} | Từ vựng tiếng Hàn {s['vi']} bài {num}"
    return {
        "id": f"topik{series}_vocab_{num:03d}",
        "series_key": series,
        "lesson": num,
        "channel": "서울국제대학-TOPIK센터",
        "series": f"[{s['label_sp']}] 어휘",
        "episode_label": f"어휘 {num}강 · Lesson {num}",
        "thumb_label": f"[{s['label_sp']}] 어휘 {num}강",
        "title_ko": d["theme_ko"],
        "title_en": d.get("theme_en", ""),
        "title_vi": f"Từ vựng tiếng Hàn {s['vi']} bài {num}",
        "theme_vi": d.get("theme_vi", ""),
        "youtube_title": title[:100],
        "quiz_label": f"{s['topik']} 듣기 유형",
        "next_title": f"다음 시간: 어휘 {num + 1}강 · {d.get('next_theme_ko', '')}".rstrip(" ·"),
        "voices": {"teacher": "sohee", "staff": "sohee", "guest": "ryan"},
        "intro": {"voice": "teacher",
                  "text": f"안녕하세요. 서울국제대학 토픽센터입니다. 토픽 {level_ko} 어휘 {num_ko} 강. 오늘의 주제는 {d['theme_ko']}입니다."},
        "words": words,
        "dialogue": {"title": dl.get("title_ko", "실전 회화"), "title_en": dl.get("title_en", ""), "lines": lines},
        "sentence_drill": True,
        "review": True,
        "quiz": quiz,
        "outro": {"voice": "teacher", "text": "오늘 배운 단어, 꼭 소리 내어 따라 해 보세요. 다음 시간에 또 만나요."},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("out")
    ap.add_argument("--series", default="")
    ap.add_argument("--words", type=int, default=18)
    a = ap.parse_args()
    state = json.load(open(a.state, encoding="utf-8"))
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    series = a.series or WEEKDAY_SERIES[kst.weekday()]
    num = state["next_lesson"][series]
    used = state["used_words"].get(series, [])
    prompt = PROMPT.format(level=SERIES[series]["level"], num=num, nwords=a.words, used=", ".join(used[-400:]) or "(none)")
    last = None
    for attempt, fn in enumerate([call_gemini, call_gemini, call_groq, call_groq]):
        try:
            d = parse_json(fn(prompt))
            errs = validate(d, a.words, set(used))
            if errs:
                raise ValueError("; ".join(errs[:6]))
            break
        except Exception as e:  # retry with next provider
            last = e
            print(f"writer attempt {attempt + 1} failed: {str(e)[:300]}", flush=True)
            time.sleep(5)
    else:
        raise SystemExit(f"lesson writer failed: {last}")
    lesson = build_lesson(d, series, num, a.words)
    lesson["written_at_kst"] = kst.isoformat()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(lesson, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"series": series, "lesson": num, "theme": lesson["title_ko"], "words": len(lesson["words"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
