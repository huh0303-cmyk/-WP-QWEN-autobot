# -*- coding: utf-8 -*-
"""project.json → 세로 쇼츠 1080x1920 MP4.

화면 구성 (서울샵 쇼핑 쇼츠 기본형):
  위   : 카테고리 꿀템 박스 로고(고정) + 굵은 2줄 제목(흰색 / 노란색 강조)
  가운데: 장면 영상 (세로 스톡 우선, 가로 영상은 흐린 배경 위에 맞춤)
  아래 : 큰 자막 (강조어 노란색), 마지막 장면은 상품 이름 + 서울샵 안내 + 쿠팡 파트너스 문구
"""
import random
import zlib
import re
import shutil
from pathlib import Path

from .common import FactoryError, font, need, probe_duration, probe_size, run
from .common import need as need_bin

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}
W, H, FPS = 1080, 1920, 30


# ------------------------------------------------------------------ ASS helpers
def ass_time(t):
    t = max(0.0, t)
    h, m = int(t // 3600), int((t % 3600) // 60)
    return f"{h}:{m:02d}:{t - h * 3600 - m * 60:05.2f}"


def bgr(hex_rgb, alpha="00"):
    h = hex_rgb.lstrip("#")
    return f"&H{alpha}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def font_family(path):
    try:
        from fontTools.ttLib import TTFont, TTCollection
        f = TTCollection(path).fonts[0] if path.lower().endswith(".ttc") else TTFont(path)
        for rec in f["name"].names:
            if rec.nameID == 1:
                try:
                    return rec.toUnicode()
                except Exception:
                    continue
    except Exception:
        pass
    stem = Path(path).stem.lower()
    table = {"blackhansans-regular": "Black Han Sans", "blackhansans": "Black Han Sans",
             "notosanskr": "Noto Sans KR", "notosanskr-bold": "Noto Sans KR", "malgunbd": "Malgun Gothic",
             "malgun": "Malgun Gothic", "notosanscjk-bold": "Noto Sans CJK KR", "pretendard-extrabold": "Pretendard ExtraBold"}
    return table.get(stem, "Noto Sans KR")


def chunk_text(text, max_chars):
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?,…~])\s+", text)
    out = []
    for part in parts:
        cur = ""
        for w in part.split(" "):
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= max_chars:
                cur += " " + w
            else:
                out.append(cur)
                cur = w
        if cur:
            out.append(cur)
    return out or [text]


def style_chunk(chunk, emphasis, hl):
    out = chunk.replace("{", "(").replace("}", ")")
    for word in sorted(emphasis or [], key=len, reverse=True):
        if word and word in out:
            out = out.replace(word, "{\\c" + bgr(hl) + "&}" + word + "{\\c&HFFFFFF&}", 1)
    return out


def build_ass(project, timeline, fam_title, fam_body, fam_en=None):
    fam_en = fam_en or fam_body
    look = project.get("look", {})
    hl = look.get("highlight", "FFE14D")
    box = look.get("badge_color", "FFC21A")
    sub_fs = look.get("sub_size", 92)
    sub_y = look.get("sub_margin_v", 600)
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
         "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
         "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
         "MarginR, MarginV, Encoding",
         # 꿀템 박스 로고 (불투명 박스)
         f"Style: Badge,{fam_title},62,&H00111111,&H000000FF,{bgr(box)},{bgr(box)},0,0,0,0,100,100,1,0,3,14,0,8,0,0,70,1",
         f"Style: Title,{fam_title},112,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,8,3,8,40,40,190,1",
         f"Style: Sub,{fam_title},{sub_fs},&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,8,3,2,60,60,{sub_y},1",
         f"Style: Chip,{fam_body},62,&H00111111,&H000000FF,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,16,0,5,80,80,0,1",
         f"Style: Shop,{fam_title},86,{bgr(hl)},&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,7,2,2,60,60,330,1",
         f"Style: Small,{fam_body},34,&H00EEEEEE,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,3,1,2,70,70,90,1",
         f"Style: SubEn,{fam_en},{look.get('en_size', 50)},&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,5,2,2,70,70,{sub_y - 95},1",
         f"Style: TitleEn,{fam_en},{look.get('title_en_size', 50)},{bgr(look.get('title_en_color', 'FFFFFF'))},&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,5,2,8,40,40,{look.get('title_en_y', 455)},1",
         f"Style: Cover,{fam_title},{look.get('cover_size', 138)},&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,10,4,5,50,50,0,1",
         f"Style: CoverEn,{fam_en},{look.get('cover_en_size', 54)},&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,6,2,5,60,60,0,1",
         f"Style: Tag,{fam_body},30,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,3,8,0,9,30,30,{look.get('tag_y', 530)},1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    total = timeline[-1]["end"]
    badge = project.get("badge", "서울샵 꿀템")
    t1, t2 = project["title"]["line1"], project["title"]["line2"]
    cov = [s for s in timeline if s["scene"].get("role") == "cover"]
    t0 = cov[0]["end"] if cov else 0.0
    if cov:  # 썸네일용 표지: 큰 제목이 화면 가운데에 나왔다가 사라진다
        ce = cov[0]["end"]
        def halves(x, lim=10):
            if len(x) <= lim or " " not in x:
                return [x]
            sp = [i for i, ch in enumerate(x) if ch == " "]
            k = min(sp, key=lambda i: abs(i - len(x) / 2))
            return [x[:k], x[k + 1:]]
        a, b = halves(t1), halves(t2)
        longest = max(len(x) for x in a + b)
        fs = int(min(look.get("cover_size", 160), 1030 / max(1, longest)))
        lines = [x for x in a] + ["{\\c" + bgr(hl) + "&}" + x for x in b]
        n = len(lines)
        hgt = n * fs * 1.12
        cy = 860
        L.append(f"Dialogue: 7,{ass_time(0)},{ass_time(ce)},Badge,,0,0,0,,{badge}")
        L.append(f"Dialogue: 7,{ass_time(0)},{ass_time(ce)},Cover,,0,0,0,,{{\\fs{fs}\\pos(540,{cy})\\fad(0,450)}}"
                 + "\\N".join(lines))
        if project["title"].get("en"):
            ey = int(cy + hgt / 2 + 70)
            L.append(f"Dialogue: 7,{ass_time(0)},{ass_time(ce)},CoverEn,,0,0,0,,{{\\q0\\pos(540,{ey})\\fad(0,450)}}{project['title']['en']}")
    L.append(f"Dialogue: 3,{ass_time(t0)},{ass_time(total)},Badge,,0,0,0,,{{\\fad(250,0)}}{badge}")
    L.append(f"Dialogue: 2,{ass_time(t0)},{ass_time(total)},Title,,0,0,0,,"
             f"{{\\fad(150,0)}}{t1}\\N{{\\c{bgr(hl)}&}}{t2}")
    if project["title"].get("en"):
        L.append(f"Dialogue: 2,{ass_time(t0)},{ass_time(total)},TitleEn,,0,0,0,,{{\\q0\\fad(150,0)}}{project['title']['en']}")
    for seg in timeline:  # 장면별 작은 표시: AI 연출 이미지 / 출처
        sc = seg["scene"]
        tag = sc.get("tag") or ("AI 연출 이미지 · AI image" if sc.get("ai_image") else "")
        if tag:
            L.append(f"Dialogue: 6,{ass_time(seg['start'])},{ass_time(seg['end'])},Tag,,0,0,0,,{tag}")
        if sc.get("en") and sc.get("role") not in ("cta", "cover"):
            L.append(f"Dialogue: 1,{ass_time(seg['start'])},{ass_time(seg['end'])},SubEn,,0,0,0,,{{\\q0\\fad(80,0)}}{sc['en']}")
    for seg in timeline:
        sc = seg["scene"]
        if sc.get("role") in ("cta", "cover"):
            continue
        chunks = chunk_text(sc["text"], int(look.get("sub_max_chars", 13)))
        speak = seg["voice_len"] or (seg["end"] - seg["start"])
        n = sum(len(c) for c in chunks) or 1
        t = seg["start"]
        for i, c in enumerate(chunks):
            end = seg["end"] if i == len(chunks) - 1 else t + speak * len(c) / n
            pop = "{\\fscx115\\fscy115\\t(0,100,\\fscx100\\fscy100)}"
            L.append(f"Dialogue: 1,{ass_time(t)},{ass_time(end)},Sub,,0,0,0,,{pop}{style_chunk(c, sc.get('emphasis'), hl)}")
            t = end
    # 마지막 CTA 장면: 상품 칩 + 서울샵 안내 + 쿠팡 파트너스 문구
    cta = [s for s in timeline if s["scene"].get("role") == "cta"]
    if cta:
        s = cta[-1]
        prods = project.get("cta_chips") or [p.get("short") or p["name"] for p in project.get("products_shown", [])]
        prods = prods[:4]
        y = 700
        for name in prods:
            L.append(f"Dialogue: 4,{ass_time(s['start'])},{ass_time(s['end'])},Chip,,0,0,0,,"
                     f"{{\\pos(540,{y})\\fad(120,0)}}{name}")
            y += 108
        L.append(f"Dialogue: 4,{ass_time(s['start'])},{ass_time(s['end'])},Sub,,0,0,0,,"
                 f"{{\\fad(120,0)}}" + "\\N".join(style_chunk(c, s['scene'].get('emphasis'), hl)
                                         for c in chunk_text(s['scene']['text'], int(look.get('sub_max_chars', 13)))))
        L.append(f"Dialogue: 4,{ass_time(s['start'])},{ass_time(s['end'])},Shop,,0,0,0,,"
                 f"{{\\fad(120,0)}}{project.get('cta_line', '서울샵 링크는 프로필·고정댓글')}")
        if project.get("cta_line_en"):
            L.append(f"Dialogue: 4,{ass_time(s['start'])},{ass_time(s['end'])},SubEn,,0,0,0,,"
                     f"{{\\q0\\fad(120,0)\\pos(540,{H - 250})}}{project['cta_line_en']}")
    disc = project.get("disclosure_short", "쿠팡 파트너스 활동으로 수수료를 받을 수 있습니다")
    L.append(f"Dialogue: 5,{ass_time(max(0, total - 6))},{ass_time(total)},Small,,0,0,0,,{disc}")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ scenes
def scene_video_filter(clip: Path, dur, zoom, seed):
    """입력 0번 → [v] 1080x1920. 세로는 꽉 채우기, 가로는 흐린 배경 + 가운데 맞춤."""
    if clip.suffix.lower() in IMG_EXT:
        frames = int(dur * FPS) + 2
        rnd = random.Random(seed)
        dx = rnd.choice(["iw/2-(iw/zoom/2)", "0", "iw-iw/zoom"])
        return (f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                f"zoompan=z='min(1.0+0.0010*on,1.14)':x='{dx}':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}[v]")
    w, h = probe_size(clip)
    if h >= w * 1.2:  # 세로
        f = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        if zoom > 1.0:
            f += f",scale=iw*{zoom}:ih*{zoom},crop={W}:{H}"
        return f + "[v]"
    # 가로/정사각: 확대 크롭(4:5 느낌) 위주, 흐린 배경
    return (f"[0:v]split=2[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"gblur=sigma=30,eq=brightness=-0.08[bg];"
            f"[b]scale={W}:-2,scale=iw*1.25:ih*1.25,crop={W}:ih[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-60[v]")


def render_scene(i, sc, pdir: Path, parts: Path, seed):
    voice = pdir / sc["audio"]
    vlen = probe_duration(voice)
    dur = max(float(sc.get("hold") or 0), vlen + float(sc.get("pad_after", 0.15)), 0.8)
    clip = Path(sc["clip"]) if Path(sc["clip"]).is_absolute() else pdir / sc["clip"]
    if not clip.exists():
        raise FactoryError(f"장면 {i}: 클립 없음 {clip}")
    out = parts / f"scene_{i:02d}.mp4"
    cmd = [need("ffmpeg"), "-y", "-hide_banner"]
    if clip.suffix.lower() in IMG_EXT:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", clip]
    else:
        src_len = probe_duration(clip)
        start = float(sc.get("clip_start", -1))
        if start < 0:
            room = max(0.0, src_len - dur - 0.3)
            start = random.Random(seed).uniform(0, room) if room > 0.5 else 0.0
        if src_len and src_len - start < dur * float(sc.get("speed", 1.0)):
            cmd += ["-stream_loop", "-1"]
        cmd += ["-ss", f"{start:.3f}", "-i", clip]
    cmd += ["-i", voice]
    vf = scene_video_filter(clip, dur, float(sc.get("zoom", 1.0)), seed)
    speed = float(sc.get("speed", 1.0))
    post = f"[v]setpts=PTS/{speed},fps={FPS},format=yuv420p,setsar=1,trim=0:{dur:.3f},setpts=PTS-STARTPTS[vout]"
    afil = [f"[1:a]aresample=48000,apad[va]"]
    mix = ["[va]"]
    idx = 2
    sfx = sc.get("sfx")
    if sfx and Path(sfx).exists():
        cmd += ["-i", sfx]
        afil.append(f"[{idx}:a]aresample=48000,volume={sc.get('sfx_volume', 0.5)},apad[sa]")
        mix.append("[sa]")
        idx += 1
    amix = (f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,atrim=0:{dur:.3f},"
            f"aformat=sample_rates=48000:channel_layouts=stereo[aout]")
    fc = vf + ";" + post + ";" + ";".join(afil) + ";" + amix
    cmd += ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out]
    run(cmd)
    return out, probe_duration(out), vlen


def auto_bgm_start(bgm, need):
    """조용한 도입부를 건너뛰고, 곡이 충분히 살아나는 첫 지점부터 쓴다 (그 뒤로 need 초가 남아야 함)."""
    import subprocess
    import numpy as np
    raw = subprocess.run([need_bin("ffmpeg"), "-v", "error", "-i", str(bgm), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if len(x) < 8000 * 10:
        return 0.0
    hop = 4000  # 0.5초
    rms = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2) + 1e-9) for i in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(rms)
    target = np.percentile(db, 75) - 4
    total = len(x) / 8000
    for k in range(len(db) - 8):
        t0 = k * 0.5
        if t0 + need + 2 > total:
            break
        if db[k:k + 8].mean() >= target:
            return round(t0, 2)
    return 0.0


def render(project, pdir: Path, out_mp4: Path):
    parts = pdir / "_parts"
    if parts.exists():
        shutil.rmtree(parts, ignore_errors=True)
    parts.mkdir(parents=True)
    timeline, files, t = [], [], 0.0
    cover_len = float(project.get("cover_seconds", 1.6))
    if cover_len > 0 and project["scenes"]:
        silent = parts / "cover_silence.wav"
        run([need("ffmpeg"), "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{cover_len:.2f}", silent])
        first = project["scenes"][0]
        csc = {"role": "cover", "clip": first["clip"], "audio": str(silent), "hold": cover_len, "pad_after": 0,
               "zoom": 1.06, "clip_start": first.get("clip_start", 0)}
        f, d, vlen = render_scene(0, csc, pdir, parts, seed=zlib.crc32(f"{project.get('id')}cover".encode()))
        files.append(f)
        timeline.append({"scene": csc, "start": 0.0, "end": d, "voice_len": 0})
        t = d
        print(f"  표지 ({d:.2f}초) 썸네일용")
    for i, sc in enumerate(project["scenes"], 1):
        f, d, vlen = render_scene(i, sc, pdir, parts, seed=zlib.crc32(f"{project.get('id')}{i}".encode()))
        files.append(f)
        timeline.append({"scene": sc, "start": t, "end": t + d, "voice_len": vlen})
        sc["t_start"], sc["t_end"] = round(t, 3), round(t + d, 3)
        t += d
        print(f"  장면 {i:02d} ({d:.2f}초) {sc['text'][:24]}")
    (parts / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in files), encoding="utf-8")
    run([need("ffmpeg"), "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "body.mp4"], cwd=parts)

    ft, fb = font("title"), font("body")
    fe = font("en") if project.get("look", {}).get("en_font", True) else fb
    fdir = parts / "fonts"
    fdir.mkdir()
    for f in {ft, fb, fe}:
        shutil.copy(f, fdir / Path(f).name)
    (parts / "subs.ass").write_text(build_ass(project, timeline, font_family(ft), font_family(fb), font_family(fe)),
                                    encoding="utf-8-sig")

    look = project.get("look", {})
    # 위쪽 제목이 잘 보이도록 위 22%를 살짝 어둡게, 마지막 CTA 장면은 전체를 더 어둡게
    cta = [s for s in timeline if s["scene"].get("role") == "cta"]
    dim = ""
    if cta:
        dim = f",drawbox=x=0:y=0:w=iw:h=ih:color=black@0.45:t=fill:enable='gte(t,{cta[-1]['start']:.2f})'"
    covs = [s for s in timeline if s["scene"].get("role") == "cover"]
    if covs:
        ce = covs[0]["end"]
        dim += f",drawbox=x=0:y=0:w=iw:h=ih:color=black@0.40:t=fill:enable='lt(t,{ce:.2f})'"
        top_en = f":enable='gte(t,{ce:.2f})'"
    else:
        top_en = ""
    vf = (f"[0:v]drawbox=x=0:y=0:w=iw:h={look.get('top_dim_h', 500)}:color=black@{look.get('top_dim', 0.30)}:t=fill{top_en}{dim},"
          f"ass=subs.ass:fontsdir=fonts[v]")
    cmd = [need("ffmpeg"), "-y", "-i", "body.mp4"]
    bgm = project.get("bgm")
    if bgm and Path(bgm).exists():
        cmd += ["-stream_loop", "-1", "-i", bgm]
        bs = project.get("bgm_start", 0)
        if bs == "auto":
            try:
                bs = auto_bgm_start(bgm, t)
            except Exception as e:
                print("  배경음악 시작점 자동 선택 실패:", e)
                bs = 0.0
            project["bgm_start_used"] = bs
            print(f"  배경음악 시작 {bs}초부터")
        cmd[-2:-2] = ["-ss", f"{float(bs):.2f}"]
        af = (f"[1:a]aresample=48000,volume={project.get('bgm_volume', 0.10)},afade=t=in:d=0.6,afade=t=out:st={max(0, t - 1.6):.2f}:d=1.6[bg];"
              f"[0:a]asplit=2[m][sc];[bg][sc]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck];"
              f"[m][duck]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]")
    else:
        af = "[0:a]alimiter=limit=0.95[a]"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd += ["-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]", "-t", f"{t:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4.resolve())]
    run(cmd, cwd=parts)
    shutil.rmtree(parts, ignore_errors=True)
    project["length"] = round(t, 2)
    return out_mp4
