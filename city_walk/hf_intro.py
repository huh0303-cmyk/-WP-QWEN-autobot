"""Opening title card rendered with HyperFrames (HTML -> video), the travel-magazine cover.

0.0-2.6 s  the cover is on screen from frame 0 (letters settle in the first 0.5 s), hero footage slowly pushing in
2.6-6.0 s  light sweep, then the title grows and dissolves with a soft blur into the walk
Returns the rendered MP4 path, or None (the caller then falls back to the PNG cover in overlays.py).
Needs Node >= 22 and Chrome (both present on GitHub's ubuntu runners); `npx hyperframes` is free/open source.
"""
import html
import sys
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DUR = 6.0

TEMPLATE = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
  @font-face { font-family: "CityTitle"; src: url('assets/fonts/title.ttf'); font-weight: 100 900; }
  @font-face { font-family: "CitySmall"; src: url('assets/fonts/small.ttf'); }
  #root { position: absolute; inset: 0; background: #000; overflow: hidden; }
  #bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  #shade { position: absolute; inset: 0;
    background: radial-gradient(ellipse 70% 55% at 50% 50%, rgba(5,5,8,0.55) 0%, rgba(5,5,8,0.25) 55%, rgba(5,5,8,0.6) 100%); }
  #topfade { position: absolute; left: 0; right: 0; top: 0; height: 180px;
    background: linear-gradient(rgba(0,0,0,0.55), rgba(0,0,0,0)); }
  #block { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%); text-align: center; }
  #title { font-family: "CityTitle"; font-weight: __WEIGHT__; font-variation-settings: __FVS__; color: #fff; font-size: __SIZE__px; line-height: 1; letter-spacing: 0.06em;
    white-space: nowrap; text-shadow: 0 6px 30px rgba(0,0,0,0.55); }
  #title span { display: inline-block; }
  #country { margin-top: 34px; font-family: "CitySmall"; color: #e4c88c; font-size: 46px; letter-spacing: 0.42em;
    display: flex; align-items: center; justify-content: center; gap: 40px; }
  .rule { width: 150px; height: 3px; background: #e4c88c; transform-origin: center; }
  #kicker { position: absolute; top: 46px; left: 0; right: 0; text-align: center; font-family: "CitySmall";
    color: rgba(255,255,255,0.92); font-size: 27px; letter-spacing: 0.35em; }
  #sweep { position: absolute; top: 0; bottom: 0; width: 520px; left: -700px;
    background: linear-gradient(100deg, rgba(255,240,210,0) 0%, rgba(255,240,210,0.28) 50%, rgba(255,240,210,0) 100%);
    mix-blend-mode: screen; }
  #grain { position: absolute; inset: 0; opacity: 0.07; background-image: url('assets/grain.png'); }
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="__DUR__" data-width="1920" data-height="1080">
  <video id="bg" class="clip" src="assets/hero.mp4" data-start="0" data-duration="__DUR__" muted playsinline></video>
  <div id="shade" class="clip" data-start="0" data-duration="__DUR__"></div>
  <div id="topfade" class="clip" data-start="0" data-duration="__DUR__"></div>
  <div id="kicker" class="clip" data-start="0" data-duration="__DUR__">__KICKER__</div>
  <div id="block" class="clip" data-start="0" data-duration="__DUR__">
    <div id="title">__LETTERS__</div>
    <div id="country"><div class="rule" id="ruleL"></div><div id="ctext">__COUNTRY__</div><div class="rule" id="ruleR"></div></div>
  </div>
  <div id="sweep" class="clip" data-start="0" data-duration="__DUR__"></div>
  <div id="grain" class="clip" data-start="0" data-duration="__DUR__"></div>
</div>
<script>
  const tl = gsap.timeline({ paused: true });
  tl.fromTo("#bg", { scale: 1.0 }, { scale: 1.09, duration: __DUR__, ease: "none" }, 0);
  // fully readable from frame 0 (YouTube auto-thumbnail); only a gentle settle in tracking and depth
  tl.fromTo("#title span", { y: 10 }, { y: 0, duration: 1.2, ease: "power2.out", stagger: 0.04 }, 0);
  tl.fromTo("#title", { letterSpacing: "0.09em", scale: 1.03 }, { letterSpacing: "0.06em", scale: 1.0, duration: 2.4, ease: "power2.out" }, 0);
  tl.fromTo(".rule", { scaleX: 0.55 }, { scaleX: 1, duration: 1.4, ease: "power3.out" }, 0);
  tl.fromTo("#ctext", { letterSpacing: "0.5em" }, { letterSpacing: "0.42em", duration: 1.6, ease: "power2.out" }, 0);
  tl.fromTo("#sweep", { x: 0 }, { x: 3200, duration: 1.3, ease: "power2.inOut" }, 1.4);
  tl.to("#block", { scale: 1.14, opacity: 0, filter: "blur(10px)", duration: 3.2, ease: "power2.in" }, 2.6);
  tl.to("#kicker", { opacity: 0, duration: 1.4, ease: "power1.in" }, 2.8);
  tl.to("#shade", { opacity: 0.35, duration: 3.0, ease: "power1.inOut" }, 2.8);
  window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


def _grain(path):
    import random
    from PIL import Image
    rng = random.Random(7)
    im = Image.new("L", (512, 512))
    im.putdata([128 + int(rng.gauss(0, 48)) for _ in range(512 * 512)])
    im.convert("RGB").save(path)


def render(work, hero_raw, hero_start, title, country, kicker, title_font_spec):
    """title_font_spec as in overlays.font(): 'File.ttf[@Instance[@opsz]]'."""
    parts = title_font_spec.split("@")
    title_font_file = parts[0]
    weight = {"Black": 900, "ExtraBold": 800, "Bold": 700}.get(parts[1], 400) if len(parts) > 1 else 400
    fvs = '"opsz" %s' % parts[2] if len(parts) > 2 else "normal"
    import overlays as OV
    size = OV.fit(title_font_spec, title, 1500, track=0, maxh=280)
    proj = os.path.join(work, "hf_intro")
    shutil.rmtree(proj, ignore_errors=True)
    os.makedirs(os.path.join(proj, "assets", "fonts"))
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % hero_start, "-t", "%.2f" % (DUR + 0.3),
                    "-i", hero_raw, "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
                    os.path.join(proj, "assets", "hero.mp4")], check=True)
    shutil.copy(os.path.join(HERE, "fonts", title_font_file), os.path.join(proj, "assets", "fonts", "title.ttf"))
    shutil.copy(os.path.join(HERE, "fonts", "JosefinSans.ttf"), os.path.join(proj, "assets", "fonts", "small.ttf"))
    _grain(os.path.join(proj, "assets", "grain.png"))
    letters = "".join("<span>%s</span>" % ("&nbsp;" if ch == " " else html.escape(ch)) for ch in title)
    doc = (TEMPLATE.replace("__DUR__", "%.1f" % DUR).replace("__SIZE__", str(size)).replace("__WEIGHT__", str(weight)).replace("__FVS__", fvs)
           .replace("__LETTERS__", letters).replace("__COUNTRY__", html.escape(country)).replace("__KICKER__", html.escape(kicker)))
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(doc)
    out = os.path.abspath(os.path.join(work, "intro.mp4"))  # npx runs with cwd=proj
    try:
        r = subprocess.run(["npx", "--yes", "hyperframes@latest", "render", "--quality", "delivery", "-o", out],
                           cwd=proj, capture_output=True, text=True, timeout=1200)
        print("hyperframes:", (r.stdout + r.stderr)[-1500:], flush=True)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 100000:
            return out
    except Exception as e:
        print("hyperframes failed:", e, flush=True)
    return None
