"""서울저널 원음 쇼츠: 작업 저장, 원본 확보, 음성 인식, 자막 구성, 렌더링."""
import difflib
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HOME = Path(os.getenv("SJ_HOME") or Path.home() / "SeoulJournalStudio")
JOBS = HOME / "jobs"
APP_DIR = Path(__file__).resolve().parent
W, H = 1080, 1920

STYLES = {
    # 영상 패널 위치(y, 높이), 확대율, 제목 두 줄 색
    "A": {"name": "A 얼굴 클로즈업", "y": 490, "h": 1150, "zoom": 1.12, "c1": "#FFD400", "c2": "#2EE6D6"},
    "B": {"name": "B 질문·답변 넓은 구도", "y": 520, "h": 720, "zoom": 1.0, "c1": "#FFFFFF", "c2": "#FFB38A"},
    "C": {"name": "C 인물 중심", "y": 490, "h": 1080, "zoom": 1.05, "c1": "#7CF5C4", "c2": "#5AA9FF"},
}
CAPTION_Y = 1330  # 화면 중앙(960)보다 아래
AUTO_KEY = re.compile(r"\d|실격|정정|사과|없|아니|않|못|반대|찬성|사퇴|거짓|과장")
END_LINES = ["여러분의 생각은 어떠십니까?", "1번 찬성 · 2번 반대", "댓글로 남겨주세요."]


# ---------- 작업 저장 ----------

def job_dir(job_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", job_id or ""):
        raise ValueError("잘못된 작업 ID")
    return JOBS / job_id


def load(job_id):
    return json.loads((job_dir(job_id) / "job.json").read_text(encoding="utf-8"))


def save(job):
    d = job_dir(job["id"])
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "job.tmp"
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(d / "job.json")
    return job


def all_jobs():
    if not JOBS.exists():
        return []
    jobs = [json.loads(p.read_text(encoding="utf-8")) for p in JOBS.glob("*/job.json")]
    return sorted(jobs, key=lambda j: j.get("created", ""), reverse=True)


def next_style():
    """A → B → C 순환."""
    f = HOME / "style_counter.txt"
    n = int(f.read_text()) if f.exists() else 0
    HOME.mkdir(parents=True, exist_ok=True)
    f.write_text(str(n + 1))
    return "ABC"[n % 3]


def parse_time(v):
    """'4:12:45', '1:05.5', 65.5 → 초."""
    if v in (None, ""):
        return None
    sec = 0.0
    for part in str(v).strip().split(":"):
        sec = sec * 60 + float(part)
    if sec < 0:
        raise ValueError("시간은 0 이상이어야 합니다")
    return sec


def fmt_time(s):
    h, rem = divmod(float(s), 3600)
    m, sec = divmod(rem, 60)
    return f"{int(h)}:{int(m):02}:{sec:04.1f}" if h else f"{int(m)}:{sec:04.1f}"


YT_URL = re.compile(r"^https://(www\.|m\.)?(youtube\.com/(watch\?v=|shorts/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})")


def video_id(url):
    m = YT_URL.match(url or "")
    if not m:
        raise ValueError("YouTube 영상 주소(https://www.youtube.com/watch?v=...)만 지원합니다")
    return m.group(4)


def new_job(data):
    url = (data.get("url") or "").strip()
    vid = video_id(url)
    job = {
        "id": f"{vid}-{int(time.time() * 1000) % 10**9}",
        "created": datetime.now().isoformat(timespec="seconds"),
        "url": f"https://www.youtube.com/watch?v={vid}",
        "slot": data.get("slot") or "④",
        "speaker": data.get("speaker", ""),
        "speech_date": data.get("speech_date", ""),
        "upload_date": data.get("upload_date", ""),
        "source_name": data.get("source_name", ""),
        "context": data.get("context", ""),
        "title": data.get("title", ""),
        "question": data.get("question", ""),
        "keywords": data.get("keywords", ""),
        "in": parse_time(data.get("in")),
        "out": parse_time(data.get("out")),
        "style": data.get("style") or next_style(),
        "focus_x": None,
        "rights": data.get("rights") or "재게시 허가 미확인",
        "status": {"link": True, "file": False, "mp4": False, "upload": False},
        "errors": {},
        "cues": [],
    }
    return save(job)


# ---------- 원본 확보 ----------

def run(cmd, timeout=1800):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, env={**os.environ, "PYTHONUTF8": "1"})
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout or "").strip()[-600:])
    return r.stdout


def ytdlp(*args, timeout=1800):
    return run([sys.executable, "-m", "yt_dlp", "--no-warnings", *args], timeout)


FORMATS = [
    ["-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]"],
    ["-f", "b[height<=1080]/bv*[height<=1080]+ba", "-S", "res:1080,proto:m3u8"],
]


def download(job):
    """필요한 구간(앞뒤 3초 여유)만 내려받는다. 403 등이 나면 다른 형식으로 다시 시도."""
    d = job_dir(job["id"])
    if job["in"] is None or job["out"] is None or job["out"] <= job["in"]:
        raise ValueError("시작·끝 타임코드를 먼저 지정하세요")
    start = max(0, job["in"] - 3)
    errors = []
    for i, fmt in enumerate(FORMATS, 1):
        try:
            for old in d.glob("source*"):
                old.unlink()
            ytdlp(*fmt, "--download-sections", f"*{start}-{job['out'] + 3}", "--force-keyframes-at-cuts",
                  "--merge-output-format", "mp4", "--write-info-json", "-o", str(d / "source.%(ext)s"),
                  "--", job["url"])
            src = d / "source.mp4"
            if not has_audio(src):
                raise RuntimeError("받은 파일에 음성이 없습니다")
            break
        except Exception as e:  # 다음 형식 시도
            errors.append(f"방식{i}: {str(e)[-250:]}")
    else:
        raise RuntimeError("원본 다운로드 실패 → " + " | ".join(errors))
    info_file = d / "source.info.json"
    if info_file.exists():
        info = json.loads(info_file.read_text(encoding="utf-8"))
        u = info.get("upload_date") or ""
        job["upload_date"] = f"{u[:4]}-{u[4:6]}-{u[6:]}" if u else job["upload_date"]
        job["source_name"] = job["source_name"] or info.get("channel", "")
    job["offset"] = start
    job["status"].update(file=True, mp4=False)
    job["cues"] = []
    return save(job)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "stream=codec_type,width,height,duration:format=duration", "-of", "json", str(path)])
    return json.loads(out)


def has_audio(path):
    return Path(path).exists() and any(s["codec_type"] == "audio" for s in probe(path)["streams"])


# ---------- 자막 ----------

def transcribe(job):
    from faster_whisper import WhisperModel

    d = job_dir(job["id"])
    wav = d / "clip.wav"
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(job["in"] - job["offset"]), "-t", str(job["out"] - job["in"]),
         "-i", str(d / "source.mp4"), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    model = WhisperModel(os.getenv("SJ_WHISPER", "small"), device="cpu", compute_type="int8")
    hint = " ".join(x for x in [job["speaker"], job["keywords"], job["context"]] if x)
    segments, _ = model.transcribe(str(wav), language="ko", word_timestamps=True, vad_filter=True,
                                   initial_prompt=hint or None, condition_on_previous_text=False)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
             for seg in segments for w in seg.words if w.word.strip()]
    if not words:
        raise RuntimeError("음성 인식 결과가 비었습니다")
    job["cues"] = make_cues(words)
    job["status"]["mp4"] = False
    return save(job)


def make_cues(words, max_chars=26, max_gap=0.7):
    cues, cur = [], []
    for w in words:
        if cur:
            length = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            if length > max_chars or w["s"] - cur[-1]["e"] > max_gap or re.search(r"[.?!]$", cur[-1]["w"]):
                cues.append(cur)
                cur = []
        cur.append(w)
    if cur:
        cues.append(cur)
    return [{"s": c[0]["s"], "e": c[-1]["e"], "text": " ".join(x["w"] for x in c), "words": c} for c in cues]


def retime(cue, text):
    """자막 글자를 고쳐도 단어 발화 시점은 최대한 유지."""
    tokens = text.split()
    old = cue["words"]
    if not tokens:
        return {**cue, "text": "", "words": []}
    times = [None] * len(tokens)
    sm = difflib.SequenceMatcher(a=[w["w"] for w in old], b=tokens, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(j2 - j1):
                times[j1 + k] = (old[i1 + k]["s"], old[i1 + k]["e"])
    for j, t in enumerate(times):  # 새로 생긴 단어는 앞뒤 시점 사이
        if t is None:
            prev = times[j - 1][1] if j else cue["s"]
            nxt = next((x[0] for x in times[j + 1:] if x), cue["e"])
            times[j] = (prev, max(prev, min(nxt, prev + 0.3)))
    return {**cue, "text": " ".join(tokens),
            "words": [{"w": t, "s": s, "e": e} for t, (s, e) in zip(tokens, times)]}


def keyword_set(job):
    return [k for k in re.split(r"[,\s]+", job.get("keywords", "")) if k]


def is_key(word, keywords):
    return bool(AUTO_KEY.search(word)) or any(k in word for k in keywords)


def review_flags(cue, job):
    """원음 대조가 필요한 항목: 숫자·이름·부정어."""
    flags = []
    if re.search(r"\d", cue["text"]):
        flags.append("숫자")
    if re.search(r"없|아니|않|못|안 ", cue["text"]):
        flags.append("부정어")
    names = [n for n in re.split(r"[,\s·]+", job.get("speaker", "")) if len(n) >= 2]
    if any(n in cue["text"] for n in names + keyword_set(job)):
        flags.append("이름·핵심어")
    return flags


def ass_time(t):
    cs = int(round(max(0, t) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def wrap_index(tokens, limit=14):
    """두 줄로 나눌 위치(토큰 번호). 한 줄이면 None."""
    if len(" ".join(tokens)) <= limit or len(tokens) < 2:
        return None
    return min(range(1, len(tokens)),
               key=lambda i: abs(len(" ".join(tokens[:i])) - len(" ".join(tokens[i:]))))


def build_ass(cues, keywords, font):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,{font},78,&H00FFFFFF,&H00000000,&H80000000,1,1,6,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Text
"""
    events = []
    for i, c in enumerate(cues):
        words = c["words"]
        if not words:
            continue
        end = c["e"] + 0.25
        if i + 1 < len(cues):
            end = min(end, cues[i + 1]["s"])
        keys = [is_key(w["w"], keywords) for w in words]
        marks = sorted({c["s"], *[w["s"] for w, k in zip(words, keys) if k and c["s"] < w["s"] < end]})
        split = wrap_index([w["w"] for w in words])
        for a, b in zip(marks, marks[1:] + [end]):
            parts = []
            for n, (w, k) in enumerate(zip(words, keys)):
                t = w["w"].replace("\\", "").replace("{", "(").replace("}", ")")
                if k and w["s"] <= a + 0.001:  # 발화한 순간부터 노란색, 크기는 고정
                    t = "{\\c&H00D4FF&}" + t + "{\\c&HFFFFFF&}"
                parts.append(("\\N" if n == split else " " if n else "") + t)
            events.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},C,{{\\pos({W // 2},{CAPTION_Y})}}{''.join(parts)}")
    return head + "\n".join(events) + "\n"


# ---------- 화면 ----------

def font_path():
    for p in [os.getenv("SJ_FONT"), "C:/Windows/Fonts/malgunbd.ttf",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
              "/System/Library/Fonts/AppleSDGothicNeo.ttc"]:
        if p and Path(p).exists():
            return p
    raise RuntimeError("한글 글꼴을 찾지 못했습니다 (SJ_FONT에 경로 지정)")


def ass_font():
    return os.getenv("SJ_ASS_FONT") or ("Malgun Gothic" if os.name == "nt" else "Noto Sans CJK KR")


def fit_font(draw, text, size, max_w=1010):
    while size > 30:
        f = ImageFont.truetype(font_path(), size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 4
    return ImageFont.truetype(font_path(), size)


def center_text(draw, y, text, size, color, stroke=5):
    f = fit_font(draw, text, size)
    draw.text((W / 2, y), text, font=f, fill=color, anchor="mm", stroke_width=stroke, stroke_fill="#000000")


def draw_logo(img):
    custom = Path(os.getenv("SJ_LOGO") or Path.home() / "seoul_journal_maker" / "assets" / "logo.png")
    if custom.exists():
        logo = Image.open(custom).convert("RGBA")
        logo.thumbnail((260, 90))
        img.alpha_composite(logo, (40, 70))
        return
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 70, 300, 149), radius=16, fill="#C22033")
    d.text((170, 110), "서울저널", font=ImageFont.truetype(font_path(), 46), fill="white", anchor="mm")


def overlay_png(job, path):
    st = STYLES[job["style"]]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    draw_logo(img)
    lines = [x.strip() for x in job["title"].split("\n") if x.strip()][:2]
    if len(lines) == 1:
        center_text(d, 300, lines[0], 100, st["c1"])
    else:
        center_text(d, 248, lines[0], 96, st["c1"])
        center_text(d, 370, lines[1], 96, st["c2"])
    label = " · ".join(x for x in [job["speaker"], job["speech_date"], "자료화면" if is_old(job) else ""] if x)
    if label:
        center_text(d, 455, label, 38, "#FFFFFF", 3)
    center_text(d, 1700, f"출처: {job['source_name'] or 'YouTube'}", 32, "#C9CDD6", 2)
    img.save(path)


def end_png(job, path):
    st = STYLES[job["style"]]
    img = Image.new("RGBA", (W, H), "#10131A")
    d = ImageDraw.Draw(img)
    draw_logo(img)
    if job["question"]:
        center_text(d, 610, job["question"], 62, "#FFFFFF")
    center_text(d, 840, END_LINES[0], 72, st["c1"])
    center_text(d, 990, END_LINES[1], 80, st["c2"])
    center_text(d, 1130, END_LINES[2], 62, "#FFFFFF")
    img.save(path)


def is_old(job, today=None):
    try:
        said = date.fromisoformat(job["speech_date"])
    except (ValueError, KeyError):
        return False
    return ((today or date.today()) - said).days > 2


def detect_focus(src, at):
    """얼굴 가로 위치(0~1). OpenCV가 없거나 못 찾으면 화면 중앙."""
    try:
        import cv2
    except ImportError:
        return 0.5
    try:
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if cascade.empty():
            return 0.5
    except (AttributeError, cv2.error):
        return 0.5
    cap = cv2.VideoCapture(str(src))
    xs = []
    for k in range(8):
        cap.set(cv2.CAP_PROP_POS_MSEC, (at + k * 4) * 1000)
        ok, frame = cap.read()
        if not ok:
            continue
        faces = cascade.detectMultiScale(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 1.15, 6, minSize=(90, 90))
        if len(faces):
            x, _, w, _ = max(faces, key=lambda f: f[2])
            xs.append((x + w / 2) / frame.shape[1])
    cap.release()
    return round(sorted(xs)[len(xs) // 2], 3) if xs else 0.5


def crop_box(sw, sh, style, focus):
    st = STYLES[style]
    aspect = W / st["h"]
    ch = sh / st["zoom"]
    cw = ch * aspect
    if cw > sw:
        cw, ch = sw, sw / aspect
    x = min(max(focus * sw - cw / 2, 0), sw - cw)
    y = (sh - ch) * 0.35  # 머리 쪽을 조금 더 남김
    return int(cw) // 2 * 2, int(ch) // 2 * 2, int(x), int(y)


def check_ready(job):
    missing = []
    if not job["status"]["file"]:
        missing.append("원본 파일")
    if not job["cues"]:
        missing.append("자막")
    if not job["title"].strip():
        missing.append("상단 제목")
    if not job["question"].strip():
        missing.append("마지막 화면의 찬반 질문")
    if not job["speech_date"]:
        missing.append("실제 발언일")
    if missing:
        raise ValueError("먼저 필요합니다: " + ", ".join(missing))


def render(job, end_seconds=3.5):
    check_ready(job)
    d = job_dir(job["id"])
    src = d / "source.mp4"
    rel, dur = job["in"] - job["offset"], job["out"] - job["in"]
    video = next(s for s in probe(src)["streams"] if s["codec_type"] == "video")
    if job.get("focus_x") is None:
        job["focus_x"] = detect_focus(src, rel)
    st = STYLES[job["style"]]
    cw, ch, x, y = crop_box(video["width"], video["height"], job["style"], job["focus_x"])
    overlay_png(job, d / "overlay.png")
    end_png(job, d / "end.png")
    (d / "captions.ass").write_text(build_ass(job["cues"], keyword_set(job), ass_font()), encoding="utf-8-sig")
    graph = (
        f"color=c=0x10131A:s={W}x{H}:r=30:d={dur}[bg];"
        f"[0:v]fps=30,crop={cw}:{ch}:{x}:{y},scale={W}:{st['h']},setsar=1[v];"
        f"[bg][v]overlay=0:{st['y']}:shortest=1[a];[a][1:v]overlay=0:0,ass=captions.ass,format=yuv420p[main];"
        f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[ma];"  # 음량만 맞춤(원음 유지)
        f"[2:v]fps=30,format=yuv420p,setsar=1,trim=duration={end_seconds}[end];"
        f"[3:a]atrim=duration={end_seconds}[ea];"
        f"[main][ma][end][ea]concat=n=2:v=1:a=1[outv][outa]"
    )
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(rel), "-t", str(dur), "-i", "source.mp4",
           "-i", "overlay.png", "-loop", "1", "-t", str(end_seconds), "-i", "end.png",
           "-f", "lavfi", "-t", str(end_seconds), "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex", graph, "-map", "[outv]", "-map", "[outa]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", "short.mp4"]
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    if r.returncode:
        raise RuntimeError("렌더링 실패: " + r.stderr[-600:])
    job["check"] = verify_mp4(d / "short.mp4", dur + end_seconds)
    job["status"]["mp4"] = True
    write_delivery(job)
    return save(job)


def verify_mp4(path, expected):
    info = probe(path)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if (v["width"], v["height"]) != (W, H) or a is None:
        raise RuntimeError("결과 파일 검사 실패: 해상도 또는 음성 트랙")
    total = float(info["format"]["duration"])
    drift = abs(float(v["duration"]) - float(a["duration"]))
    if abs(total - expected) > 1 or drift > 0.25:
        raise RuntimeError(f"결과 파일 검사 실패: 길이 {total:.2f}s(예상 {expected:.2f}), 영상·음성 차 {drift:.2f}s")
    return {"duration": round(total, 2), "av_gap": round(drift, 3), "size": f"{W}x{H}"}


def metadata(job):
    title = " ".join(job["title"].split())[:90] + " #Shorts"
    desc = "\n".join(filter(None, [
        job["context"],
        f"발언자: {job['speaker']}" if job["speaker"] else "",
        f"실제 발언일: {job['speech_date']}" + (" (자료화면)" if is_old(job) else ""),
        f"출처: {job['source_name']} {job['url']}",
        f"원본 구간: {fmt_time(job['in'])} ~ {fmt_time(job['out'])}",
        f"원본 게시일: {job['upload_date']}" if job["upload_date"] else "",
        "",
        job["question"],
        "1번 찬성 · 2번 반대, 댓글로 남겨주세요.",
        "",
        "#서울저널 #정치뉴스",
    ]))
    return title, desc.replace("<", "(").replace(">", ")")


def write_delivery(job):
    title, desc = metadata(job)
    text = f"제목: {title}\n\n{desc}\n\n권리 상태: {job['rights']}\n"
    (job_dir(job["id"]) / "제목_설명_출처.txt").write_text(text, encoding="utf-8")


def report(jobs):
    mark = lambda j, k: "O" if j["status"].get(k) else "X"
    rows = ["| 칸 | 제목 | 링크 발견 | 파일 확보 | 자막 MP4 | 비공개 업로드 | 막힌 이유 |",
            "|---|---|---|---|---|---|---|"]
    for j in jobs:
        err = "; ".join(f"{k}: {v.splitlines()[0][:80]}" for k, v in j["errors"].items() if v)
        rows.append(f"| {j['slot']} | {' '.join(j['title'].split()) or j['url']} | {mark(j, 'link')} | "
                    f"{mark(j, 'file')} | {mark(j, 'mp4')} | {mark(j, 'upload')} | {err.replace('|', '/')} |")
    return "\n".join(rows)
