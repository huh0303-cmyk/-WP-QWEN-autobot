# one-off probe: find how the storefront loads each collection's products
import json, re, sys, urllib.request, os
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "ko-KR"}
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def get(u, acc=None):
    h = dict(UA)
    if acc: h["Accept"] = acc
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=30)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", -1), str(e)
st, html = get("https://influencers.coupang.com/s/seoulshop")
print("landing", st, len(html))
open(f"{out}/landing.html", "w").write(html)
log = open(f"{out}/probe.txt", "w")
chunks = sorted(set(re.findall(r'(https://partners\.coupangcdn\.com/creator_mystore/[^"]+?\.js)', html)))
for c in chunks:
    s, js = get(c)
    for m in re.finditer(r'rendering|/api/v1|widgets?Id|widgetId|fetch\(', js):
        log.write(f"## {c.rsplit('/',1)[-1]} :: {js[max(0,m.start()-300):m.end()+300]}\n\n")
tries = ["https://influencers.coupang.com/api/v1/storefronts/rendering/landing?storefrontNo=seoulshop",
         "https://influencers.coupang.com/api/v1/storefronts/rendering/landing?storefrontId=1016499",
         "https://influencers.coupang.com/api/v1/storefronts/seoulshop/rendering/landing",
         "https://influencers.coupang.com/api/v1/storefronts/1016499/widgets/1044941",
         "https://influencers.coupang.com/api/v1/storefronts/rendering/widgets/1044941?storefrontId=1016499"]
for u in tries:
    s, b = get(u, "application/json")
    log.write(f"TRY {u} -> {s} {b[:3000]}\n\n"); print(u, s, len(b))
log.close()
