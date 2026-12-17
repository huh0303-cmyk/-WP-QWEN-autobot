from PIL import Image, ImageFilter, ImageEnhance, ImageOps
import json, os
SRC = "/home/user/kd/pc"; OUT = "/home/user/kd/munmu/assets/img"
def find(n):
    for d in ("commons", "commons2"):
        p = os.path.join(SRC, d, n)
        if os.path.exists(p): return p
    raise FileNotFoundError(n)
def grade(im):
    im = ImageEnhance.Color(im).enhance(0.78)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Brightness(im).enhance(0.86)
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.05 + 4))); b = b.point(lambda v: int(v * 0.92))
    return Image.merge("RGB", (r, g, b))
def make(name, out, gy=0.5, zoom=1.0, gx=0.5):
    im = Image.open(find(name)).convert("RGB"); W, H = 1920, 1080
    w, h = im.size
    if w / h >= 1.25:
        s = max(W / w, H / h) * zoom; im2 = im.resize((int(w*s)+1, int(h*s)+1), Image.LANCZOS)
        x = int((im2.width - W) * gx); y = int((im2.height - H) * gy)
        fr = im2.crop((x, y, x+W, y+H))
    else:
        bg = ImageOps.fit(im, (W, H), centering=(0.5, gy)).filter(ImageFilter.GaussianBlur(40))
        bg = ImageEnhance.Brightness(bg).enhance(0.45)
        s = H*zoom / h; fg = im.resize((int(w*s), int(h*s)), Image.LANCZOS)
        if fg.height > H:
            y = int((fg.height - H) * gy); fg = fg.crop((0, y, fg.width, y+H))
        bg.paste(fg, ((W - fg.width)//2, (H - fg.height)//2)); fr = bg
    grade(fr).save(os.path.join(OUT, out), quality=90)
PLAN = {
 0: [("sword_1.jpg", .85, 1.15)], 1: [("gyeongju_1.jpg", .5, 1.0)], 2: [("sword_0.jpg", .5, 1.1)], 3: [("wolji_2.jpg", .5, 1.0)],
 4: [("gyeongju_0.jpg", .5, 1.0)], 5: [("crown_0.jpg", .3, 1.0)], 6: [("wolji_0.jpg", .5, 1.0)],
 7: [("gyeongju_2.jpg", .5, 1.0)], 8: [("changan_0.jpg", .5, 1.0)], 9: [("cheomseongdae_0.jpg", .5, 1.0)],
 10: [("goguryeo_2.jpg", .5, 1.0)], 11: [("crown_1.jpg", .3, 1.0)],
 12: [("daewangam_0.jpg", .5, 1.0)], 13: [("crown_2.jpg", .3, 1.0)], 14: [("yusin_0.jpg", .5, 1.0)], 15: [("goguryeo_0.jpg", .5, 1.0)],
 16: [("jeongnimsa_1.jpg", .5, 1.0)], 17: [("goguryeo_3.jpg", .5, 1.0)], 18: [("goguryeo_1.jpg", .5, 1.0)],
 19: [("baekje_0.jpg", .4, 1.0), ("jeongnimsa_0.jpg", .5, 1.0)], 20: [("taizong_1.jpg", .15, 1.0)],
 21: [("armor_0.jpg", .4, 1.0)], 22: [("armor_2.jpg", .4, 1.0)], 23: [("sword_1.jpg", .85, 1.4)],
 24: [("taizong_0.jpg", .08, 1.6)], 25: [("goguryeo_2.jpg", .5, 1.3)], 26: [("woljeonggyo_0.jpg", .5, 1.0)],
 27: [("armor_1.jpg", .4, 1.0)], 28: [("palace_0.jpg", .5, 1.0)], 29: [("cheomseongdae_2.jpg", .4, 1.0)],
 30: [("daewangam_0.jpg", .5, 1.0)], 31: [("daewangam_0.jpg", .6, 1.4)], 32: [("wolji_1.jpg", .5, 1.0)], 33: [("wolji_2.jpg", .5, 1.0)],
}
images = {}; used = {}
for i, lst in PLAN.items():
    images[str(i)] = []
    for k, (n, gy, z) in enumerate(lst):
        out = f"l{i:02d}_{k}.jpg"; make(n, out, gy, z); images[str(i)].append(f"assets/img/{out}"); used[out] = n
json.dump(images, open("/home/user/kd/munmu/images.json", "w"), indent=0)
json.dump(used, open("/home/user/kd/munmu/img_sources.json", "w"), indent=0)
print("ok", len(used))
