"""Step 2 (automatic): build one long city-walk video from approved, unused library clips. No AI involved.

usage: python build.py <city> <out_dir> [--minutes 10] [--preview]
inputs : cities.json, library/<city>.json (curated clips), library/music.json (public domain / CC0), used.json
outputs: <out_dir>/video.mp4, thumbnail.jpg (1280x720), thumbnail_1920.jpg, preview_720p.mp4, credits.txt, meta.json
Exit codes: 0 ok, 2 no unused hero clip, 3 not enough unused clips for MIN_OK minutes.
The caller marks clips as used only after the upload is verified (see upload.py / mark_used()).
"""
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import overlays as OV  # noqa: E402

MIN_OK = 6.0
SEG_MAX, SEG_MIN, XF = 16.0, 7.0, 1.0
COVER_HOLD, COVER_OUT = 2.6, 3.4
UA = {"User-Agent": "city-walk-video/1.0 (personal channel tooling; contact via repository owner)"}
GRADE = "eq=contrast=1.03:saturation=%.2f,colorbalance=rs=0.012:bs=-0.015:rh=0.02:bh=-0.025"


def run(a):
    r = subprocess.run(a, capture_output=True, text=True, errors="replace")
    if r.returncode:
        print("FAIL", " ".join(a[:8]), r.stderr[-2500:], flush=True)
        raise SystemExit(1)
    return r


def probe(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout.strip())


def dl(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r, open(path + ".part", "wb") as f:
                shutil.copyfileobj(r, f)
            os.replace(path + ".part", path)
            return path
        except Exception as e:
            print("download retry", i, url[:80], e, flush=True)
    raise SystemExit(1)


def plan_clips(lib, used, minutes, rng):
    avail = [c for c in lib if c.get("ok") and c["key"] not in used]
    heroes = [c for c in avail if c.get("hero")]
    if not heroes:
        return None, avail
    hero = sorted(heroes, key=lambda c: c.get("hero_rank", 9))[0]
    groups = {}
    order = {"day": 0, "dusk": 1, "night": 2}
    for c in avail:
        if c is not hero:
            groups.setdefault(order.get(c.get("light", "day"), 0), []).append(c)
    for g in groups.values():
        rng.shuffle(g)
    seq = [hero] + [c for k in sorted(groups) for c in groups[k]]
    plan, t = [], 0.0
    for c in seq:
        L = min(SEG_MAX, c["dur"] - c.get("start", 0.5) - 0.3)
        if L < SEG_MIN:
            continue
        plan.append(dict(c, L=round(L, 2)))
        t += L - (XF if len(plan) > 1 else 0)
        if t >= minutes * 60:
            break
    return plan, avail


def xfade_graph(labels, lens, trans=None):
    fil, prev, t = [], labels[0], lens[0]
    for i in range(1, len(lens)):
        off = t - XF
        out = "x%d" % i
        tr = trans[i - 1] if trans else "fade"
        fil.append("[%s][%s]xfade=transition=%s:duration=%.2f:offset=%.3f[%s]" % (prev, labels[i], tr, XF, off, out))
        prev, t = out, off + lens[i]
    return fil, prev, t


def main():
    city, outd = sys.argv[1], sys.argv[2]
    minutes = float(sys.argv[sys.argv.index("--minutes") + 1]) if "--minutes" in sys.argv else 10.0
    preview = "--preview" in sys.argv
    cfg = json.load(open(os.path.join(HERE, "cities.json"), encoding="utf-8"))[city]
    lib = json.load(open(os.path.join(HERE, "library", city + ".json"), encoding="utf-8"))
    music = json.load(open(os.path.join(HERE, "library", "music.json"), encoding="utf-8"))[city]
    used_p = os.path.join(HERE, "used.json")
    used = json.load(open(used_p)) if os.path.exists(used_p) else {}
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%Y%m%d")
    rng = random.Random(today + city)
    work = os.path.join(outd, "work")
    raw = os.path.join(outd, "raw")

    plan, avail = plan_clips(lib, used, minutes, rng)
    if plan is None:
        print("NO_HERO", city, "unused", len(avail))
        raise SystemExit(2)
    est = sum(c["L"] for c in plan) - XF * (len(plan) - 1)
    print("plan", len(plan), "clips", round(est / 60, 2), "min; unused available", len(avail), flush=True)
    if est < MIN_OK * 60:
        print("NOT_ENOUGH", city, round(est / 60, 2))
        raise SystemExit(3)
    if "--dry" in sys.argv:
        raise SystemExit(0)

    for d in (outd, work, raw):
        os.makedirs(d, exist_ok=True)
    for c in plan:
        c["raw"] = dl(c["dl"], os.path.join(raw, c["key"] + ".mp4"))
        d = probe(c["raw"])
        if c.get("start", 0.5) + c["L"] > d - 0.1:
            c["start"] = max(0.0, d - c["L"] - 0.15)
    md = os.path.join(outd, "music")
    os.makedirs(md, exist_ok=True)
    tracks, need = [], est + 8
    december = today[4:6] == "12"
    xmas = [m for m in music if m.get("xmas")] if december else []
    rest = [m for m in music if not m.get("xmas")]
    rng.shuffle(rest)
    pool = xmas + rest          # December: a Christmas jazz track opens the video, then the city's own mood
    while need > 0:
        for m in pool:
            if need <= 0:
                break
            p = dl(m["url"], os.path.join(md, m["file"]))
            tracks.append(dict(m, path=p))
            need -= probe(p) - 3
    print("music", [m["title"] for m in tracks], flush=True)

    # opening title card with HyperFrames (falls back to the PNG cover overlay if it cannot render)
    intro = None
    kicker = cfg.get("kicker", "CITY WALK  ·  2026")
    if os.environ.get("CITY_WALK_HF", "1") == "1":
        import hf_intro
        h0 = plan[0]
        intro = hf_intro.render(work, h0["raw"], h0.get("start", 0.5), cfg["title"], cfg["country"], kicker, cfg["font"])
        if intro:
            shift = hf_intro.DUR - XF
            h0["start"] = h0.get("start", 0.5) + shift
            h0["L"] = round(max(SEG_MIN, h0["L"] - shift + 2.0), 2)
            if h0["start"] + h0["L"] > probe(h0["raw"]) - 0.1:
                h0["L"] = round(probe(h0["raw"]) - h0["start"] - 0.15, 2)
    print("intro:", "hyperframes" if intro else "png cover fallback", flush=True)

    # stage 1: chunks of up to 8 clips, normalised to 1080p30, graded, crossfaded (near-lossless intermediate)
    chunk_files, chunk_lens = [], []
    for ci in range(0, len(plan), 8):
        ch = plan[ci:ci + 8]
        a, fil = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"], []
        for i, c in enumerate(ch):
            a += ["-ss", "%.3f" % c.get("start", 0.5), "-t", "%.3f" % (c["L"] + 0.05), "-i", c["raw"]]
            dirn = 1 if (ci + i) % 2 == 0 else -1          # slow lateral drift, alternating direction
            fil.append(("[%d:v]scale=2112:1188:force_original_aspect_ratio=increase:flags=lanczos,crop=2112:1188,fps=30,"
                        "setsar=1,crop=1920:1080:x='(iw-ow)*(0.5+%.2f*(t/%.3f-0.5))':y='(ih-oh)/2'," % (i, 0.9 * dirn, c["L"]))
                       + GRADE % c.get("sat", 0.95)
                       + ",trim=duration=%.3f,setpts=PTS-STARTPTS,format=yuv420p[v%d]" % (c["L"], i))
        trans = []
        for i in range(1, len(ch)):
            trans.append("fadeblack" if ch[i].get("light", "day") != ch[i - 1].get("light", "day") else "fade")
        xf, last, tl = xfade_graph(["v%d" % i for i in range(len(ch))], [c["L"] for c in ch], trans)
        out = os.path.join(work, "chunk_%02d.mp4" % (ci // 8))
        a += ["-filter_complex", ";".join(fil + xf), "-map", "[%s]" % last, "-c:v", "libx264", "-preset", "veryfast",
              "-crf", "24" if preview else "14", "-pix_fmt", "yuv420p", "-an", out]
        run(a)
        chunk_files.append(out)
        chunk_lens.append(tl)
        print("chunk", ci // 8, round(tl, 1), "s", flush=True)

    if intro:
        chunk_files.insert(0, intro)
        chunk_lens.insert(0, probe(intro))
    starts, t = [], (chunk_lens[0] - XF if intro else 0.0)
    for c in plan:
        starts.append(t)
        t += c["L"] - XF
    total = sum(chunk_lens) - XF * (len(chunk_lens) - 1)

    # overlays: centre cover, verified small location labels, big ending
    cap = os.path.join(work, "caps")
    os.makedirs(cap, exist_ok=True)
    # Opening title card (Chairman 2026-12-13): the cover is fully on screen from frame 0 so YouTube's auto thumbnail
    # can be picked from it (the channel cannot upload custom thumbnails); held HOLD s, then a ~3.5 s push-in fade-out.
    caps = [dict(png=OV.cover(os.path.join(cap, "cover.png"), cfg["title"], cfg["country"], kicker, cfg["font"]),
                 start=0.0, end=COVER_HOLD + COVER_OUT, kind="cover")]
    cover_png = caps[0]["png"]
    if intro:
        caps = []                       # the HyperFrames intro already carries the title card
    last_lab, last_txt = -99.0, None
    for i, c in enumerate(plan):
        lab = c.get("loc")
        if not lab or i == 0 or i == len(plan) - 1:
            continue
        s = starts[i] + XF + 0.8
        if s - last_lab < 22 or lab == last_txt:
            continue
        caps.append(dict(png=OV.label(os.path.join(cap, "lab_%02d.png" % i), lab.upper()), start=s, end=s + 4.6))
        last_lab, last_txt = s, lab
    # shop cards (lower right) pointing to the description links; YouTube cards cannot carry shopping links
    shop = json.load(open(os.path.join(HERE, "library", "shop_links.json"), encoding="utf-8"))
    common = shop["common"][:]
    fixed = [c for c in common if "정동진" in c["label"]]
    others = [c for c in common if c not in fixed]
    rng.shuffle(others)
    picks = shop["city"].get(city, [])[:1] + fixed + others[:2] + [shop["seoulshop"]]
    t_card, k = 32.0, 0
    while t_card + 7 < total - 20:
        it = picks[k % len(picks)]
        caps.append(dict(png=OV.shop_card(os.path.join(cap, "card_%02d.png" % k),
                                          "여행 준비 추천  ·  TRAVEL PICK" if it is not shop["seoulshop"] else "SEOUL SHOP",
                                          it["card"]), start=t_card, end=t_card + 6.5))
        t_card += 115.0
        k += 1
    caps.append(dict(png=OV.ending(os.path.join(cap, "ending.png"), cfg.get("ending", "SEE YOU IN " + cfg["title"]),
                                   cfg["country"], cfg["font"]), start=total - 8.5, end=total - 0.4))

    # stage 2: join chunks + overlays + music
    a, fil = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"], []
    for p in chunk_files:
        a += ["-i", p]
    xf, last, _ = xfade_graph(["%d:v" % i for i in range(len(chunk_files))], chunk_lens)
    fil += xf
    fil.append("[%s]vignette=angle=PI/7,noise=alls=4:allf=t,fade=t=out:st=%.2f:d=2.5[base]" % (last, total - 2.5))
    n, cur = len(chunk_files), "base"
    for j, c in enumerate(caps):
        D = c["end"] - c["start"]
        a += ["-loop", "1", "-framerate", "30", "-t", "%.3f" % D, "-i", c["png"]]
        if c.get("kind") == "cover":
            # full from frame 0, hold, then grow 0 -> 14 % while fading out (a strong push-in exit)
            fil.append(("[%d:v]format=rgba,scale=w='trunc(1920*(1+0.14*pow(clip((t-%.2f)/%.2f,0,1),1.6))/2)*2':h=-2:"
                        "eval=frame:flags=bicubic,fade=t=out:st=%.2f:d=%.2f:alpha=1,setpts=PTS-STARTPTS[c%d]")
                       % (n + j, COVER_HOLD, COVER_OUT, COVER_HOLD, COVER_OUT, j))
            fil.append("[%s][c%d]overlay=x='(W-w)/2':y='(H-h)/2':eval=frame:eof_action=pass[o%d]" % (cur, j, j))
        else:
            fil.append("[%d:v]format=rgba,fade=t=in:st=0:d=0.9:alpha=1,fade=t=out:st=%.3f:d=0.9:alpha=1,"
                       "setpts=PTS-STARTPTS+%.3f/TB[c%d]" % (n + j, D - 0.9, c["start"], j))
            fil.append("[%s][c%d]overlay=0:0:eof_action=pass[o%d]" % (cur, j, j))
        cur = "o%d" % j
    fil.append("[%s]format=yuv420p[vout]" % cur)
    mi, alab = n + len(caps), []
    for k, m in enumerate(tracks):
        a += ["-i", m["path"]]
        fil.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[m%d]" % (mi + k, k))
        alab.append("m%d" % k)
    prev = alab[0]
    for k in range(1, len(alab)):
        fil.append("[%s][%s]acrossfade=d=3:c1=tri:c2=tri[ma%d]" % (prev, alab[k], k))
        prev = "ma%d" % k
    fil.append("[%s]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=%.3f:d=4,"
               "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[aout]" % (prev, total, total - 4))
    fs = os.path.join(work, "final_filter.txt")
    open(fs, "w", encoding="utf-8").write(";\n".join(fil))
    video = os.path.join(outd, "video.mp4")
    a += ["-filter_complex_script", fs, "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264",
          "-preset", "veryfast" if preview else "medium", "-crf", "26" if preview else "19", "-profile:v", "high",
          "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
          "-t", "%.3f" % total, video]
    run(a)
    got = probe(video)
    print("video", round(got, 1), "s", flush=True)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", video, "-vf", "scale=1280:720", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "30", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
         os.path.join(outd, "preview_720p.mp4")])

    # thumbnail = the opening scene + the same centre cover
    h = plan[0]
    fr = os.path.join(work, "thumb_frame.png")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % (h.get("start", 0.5) + h.get("thumb_t", 2.0)),
         "-i", h["raw"], "-frames:v", "1", "-vf",
         "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,"
         + GRADE % h.get("sat", 0.95) + ",vignette=angle=PI/7", fr])
    im = Image.open(fr).convert("RGBA")
    im.alpha_composite(Image.open(cover_png).convert("RGBA"))
    im = im.convert("RGB")
    im.save(os.path.join(outd, "thumbnail_1920.jpg"), quality=93)
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(outd, "thumbnail.jpg"), quality=90)

    lic = {"pexels": "Pexels License", "pixabay": "Pixabay Content License"}
    lines = ["%s city walk %s - %.1f min, 1920x1080 30fps" % (cfg["title"], today, got / 60), "", "VIDEO CLIPS (in order)"]
    for i, c in enumerate(plan):
        lines.append("%02d %d:%02d %s | %s by %s | %s" % (i + 1, *divmod(int(starts[i]), 60), c["key"], c["page"],
                                                         c.get("user", "?"), lic[c["src"]]))
        lines.append("    caption: %s | evidence: %s" % (c.get("loc") or "(none)", c.get("loc_ev", "-")))
    lines += ["", "MUSIC"] + ["- %s | %s | %s | %s" % (m["title"], m["artist"], m["license"], m["source"]) for m in tracks]
    open(os.path.join(outd, "credits.txt"), "w", encoding="utf-8").write("\n".join(lines))
    chapters = []
    for i, c in enumerate(plan):
        if c.get("loc") and (not chapters or chapters[-1][1] != c["loc"]):
            chapters.append(("%d:%02d" % divmod(int(starts[i] if i else 0), 60), c["loc"]))
    meta = dict(city=city, date_kst=today, seconds=round(got, 1), clips=[c["key"] for c in plan],
                music=[dict(title=m["title"], artist=m["artist"], license=m["license"], source=m["source"]) for m in tracks],
                clip_credits=[dict(key=c["key"], page=c["page"], user=c.get("user", ""), license=lic[c["src"]]) for c in plan],
                chapters=chapters, preview=preview,
                shop=[dict(label=c["label"], url=c["url"]) for c in picks], disclosure=shop["disclosure"])
    json.dump(meta, open(os.path.join(outd, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(work, ignore_errors=True)
    print("DONE", outd, flush=True)


def mark_used(city, meta, video_id):
    used_p = os.path.join(HERE, "used.json")
    used = json.load(open(used_p)) if os.path.exists(used_p) else {}
    for k in meta["clips"]:
        used[k] = "%s:%s:%s" % (city, meta["date_kst"], video_id)
    json.dump(used, open(used_p, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
