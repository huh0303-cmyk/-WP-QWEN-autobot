"""Step 1 (curation helper): search free clips for a city, apply the hard quality rules, and make contact sheets
for a human/Claude visual check. Nothing is published.

Hard rules (automatic):
  - landscape, source file >= 1920 px wide, clip >= 8 s
  - recent uploads only: Pexels id >= 14,000,000 (about 2023+), Pixabay id >= 150,000  -> no COVID-era footage
  - the clip's own title/tags must name the city or a place in it (an unnamed clip can be another city)
  - no off-season / unwanted words (summer, beach, mask, covid, drone, timelapse ...)
Visual rules (Claude, from the sheets): winter clothes (tropical cities excepted), no masks, sharp and clean image,
the place really is that city; a location caption is written only when the title names it AND the frames match.

usage: python review.py <city> <out_dir>      env: PEXELS_API_KEY, PIXABAY_API_KEY
"""
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_PEXELS_ID = 14_000_000
MIN_PIXABAY_ID = 150_000
BAD = re.compile(r"summer|beach|spring|cherry|blossom|sakura|autumn|foliage|swim|pool|mask|covid|pandemic|lockdown|"
                 r"drone|aerial|timelapse|time-lapse|time lapse|hyperlapse|birds-eye|bird s eye", re.I)
UA = {"User-Agent": "Mozilla/5.0 (city-walk-curation)"}


def get(url, headers=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(30 * (i + 1))
                continue
            raise


def slug_title(u):
    m = re.search(r"/video/([^/]+?)-\d+/?$", u or "")
    return m.group(1).replace("-", " ") if m else ""


def harvest(city, cfg):
    out, drop = {}, {"old": 0, "small": 0, "short": 0, "bad": 0, "unnamed": 0}
    named = lambda t: any(w in (" " + t.lower() + " ") for w in cfg["words"])
    key = os.environ.get("PEXELS_API_KEY", "")
    for q, page in [(q, p) for q in cfg["queries"] for p in (1, 2)]:
        try:
            d = get("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
                {"query": q, "per_page": 80, "page": page, "orientation": "landscape"}), {"Authorization": key})
        except Exception as e:
            print("pexels err", q, e, flush=True)
            continue
        if page == 2 and not d.get("videos"):
            continue
        for v in d.get("videos", []):
            k = "pexels_%d" % v["id"]
            if k in out:
                continue
            title = slug_title(v.get("url"))
            if v["id"] < cfg.get("min_pexels_id", MIN_PEXELS_ID): drop["old"] += 1; continue
            if v["duration"] < 8: drop["short"] += 1; continue
            if BAD.search(title): drop["bad"] += 1; continue
            if not named(title): drop["unnamed"] += 1; continue
            files = [f for f in v["video_files"] if (f.get("width") or 0) >= 1920 and (f.get("height") or 0) > 0
                     and f["width"] > f["height"] and f.get("file_type") == "video/mp4"]
            if not files: drop["small"] += 1; continue
            best = sorted(files, key=lambda f: (abs(f["width"] - 2560), -(f.get("fps") or 0)))[0]
            pics = [p["picture"] for p in sorted(v.get("video_pictures", []), key=lambda p: p["nr"])]
            out[k] = dict(key=k, src="pexels", id=v["id"], title=title, dur=v["duration"], w=best["width"],
                          h=best["height"], fps=best.get("fps"), dl=best["link"], page=v["url"],
                          user=v["user"]["name"], pics=[pics[i] for i in (0, len(pics) // 2, -1)] if pics else [v["image"]])
        time.sleep(1.0)
    for vid in cfg.get("extra_pexels_ids", []):      # clips already checked by eye in an earlier project
        try:
            v = get("https://api.pexels.com/videos/videos/%d" % vid, {"Authorization": key})
        except Exception as e:
            print("pexels id err", vid, e, flush=True)
            continue
        files = [f for f in v["video_files"] if (f.get("width") or 0) >= 1920 and f.get("file_type") == "video/mp4"]
        if not files:
            continue
        best = sorted(files, key=lambda f: (abs(f["width"] - 2560), -(f.get("fps") or 0)))[0]
        pics = [p["picture"] for p in sorted(v.get("video_pictures", []), key=lambda p: p["nr"])]
        out["pexels_%d" % vid] = dict(key="pexels_%d" % vid, src="pexels", id=vid, title=slug_title(v.get("url")) or "(checked earlier)",
                                      dur=v["duration"], w=best["width"], h=best["height"], fps=best.get("fps"), dl=best["link"],
                                      page=v["url"], user=v["user"]["name"],
                                      pics=[pics[i] for i in (0, len(pics) // 2, -1)] if pics else [v["image"]])
        time.sleep(0.5)
    pkey = os.environ.get("PIXABAY_KEY") or os.environ.get("PIXABAY_API_KEY", "")
    for q in cfg["px_queries"]:
        try:
            d = get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
                {"key": pkey, "q": q, "per_page": 200, "video_type": "film"}))
        except Exception as e:
            print("pixabay err", q, e, flush=True)
            continue
        for v in d.get("hits", []):
            k = "pixabay_%d" % v["id"]
            if k in out:
                continue
            tags = v.get("tags", "")
            if v["id"] < MIN_PIXABAY_ID: drop["old"] += 1; continue
            if v["duration"] < 8: drop["short"] += 1; continue
            if BAD.search(tags): drop["bad"] += 1; continue
            if not named(tags): drop["unnamed"] += 1; continue
            best = None
            for s in ("large", "medium"):
                f = v["videos"].get(s) or {}
                if f.get("url") and f.get("width", 0) >= 1920 and f["width"] > f.get("height", 0):
                    best = f
                    break
            if not best: drop["small"] += 1; continue
            out[k] = dict(key=k, src="pixabay", id=v["id"], title=tags, dur=v["duration"], w=best["width"],
                          h=best["height"], fps=None, dl=best["url"], page=v["pageURL"], user=v["user"],
                          pics=[best.get("thumbnail")])
        time.sleep(1.0)
    print(city, "kept", len(out), "dropped", drop, flush=True)
    return out


def sheets(city, cands, out_dir, used):
    keys = [k for k in cands if k not in used]
    street = re.compile(r"walk|street|people|pedestrian|crowd|night|snow|winter|christmas|pov|road|market|alley|square|"
                        r"avenue|crossing|shopping|traffic|bus|downtown|district|gate|palace|plaza|light", re.I)
    keys.sort(key=lambda k: (0 if street.search(cands[k]["title"]) else 1, -cands[k]["id"]))
    TW, TH, ROWS = 300, 169, 8
    try:
        fnt = ImageFont.truetype(os.path.join(HERE, "fonts", "JosefinSans.ttf"), 18)
    except Exception:
        fnt = ImageFont.load_default()

    def fetch(u):
        try:
            req = urllib.request.Request(u, headers=UA)
            return Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read())).convert("RGB").resize((TW, TH))
        except Exception:
            return Image.new("RGB", (TW, TH), (60, 0, 0))

    jobs = [(k, u) for k in keys for u in cands[k]["pics"][:3]]
    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(lambda x: fetch(x[1]), jobs))
    imgs = {}
    for (k, _), im in zip(jobs, res):
        imgs.setdefault(k, []).append(im)
    index = {}
    for s in range(0, len(keys), ROWS):
        chunk = keys[s:s + ROWS]
        sheet = Image.new("RGB", (TW * 3 + 10, ROWS * (TH + 26)), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for r, k in enumerate(chunk):
            y = r * (TH + 26)
            c = cands[k]
            d.text((4, y + 3), "%s  %ds %dp | %s" % (k, c["dur"], c["h"], c["title"][:72]), font=fnt, fill=(255, 230, 120))
            for j, im in enumerate(imgs.get(k, [])):
                sheet.paste(im, (j * (TW + 5), y + 24))
        name = "%s_%02d.jpg" % (city, s // ROWS)
        sheet.save(os.path.join(out_dir, name), quality=78)
        index[name] = chunk
    json.dump(index, open(os.path.join(out_dir, city + "_sheets.json"), "w"), indent=1)
    print(city, len(keys), "unused clips ->", len(index), "sheets", flush=True)


def main():
    city, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    cfg = json.load(open(os.path.join(HERE, "cities.json"), encoding="utf-8"))[city]
    used_p = os.path.join(HERE, "used.json")
    used = json.load(open(used_p)) if os.path.exists(used_p) else {}
    lib_p = os.path.join(HERE, "library", city + ".json")
    known = {c["key"] for c in json.load(open(lib_p))} if os.path.exists(lib_p) else set()
    cands = harvest(city, cfg)
    json.dump(cands, open(os.path.join(out_dir, city + "_cands.json"), "w"), ensure_ascii=False, indent=1)
    sheets(city, {k: v for k, v in cands.items() if k not in known}, out_dir, used)


if __name__ == "__main__":
    main()
