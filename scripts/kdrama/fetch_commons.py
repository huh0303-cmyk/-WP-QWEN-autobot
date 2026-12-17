"""Download freely licensed images/audio from Wikimedia Commons with license manifest.
usage: python fetch_commons.py queries.json out_dir"""
import json, os, re, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "kdrama-sample-builder/1.0 (GitHub Actions; contact via repository)"}
OK = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? ?[0-9.]*|cc-by(-sa)?-[0-9.]+)", re.I)
def get(url):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            print("retry", url[:90], e); time.sleep(3 + 3*k)
    return None
def clean(h): return re.sub(r"<[^>]+>", "", h or "").strip()
def main():
    q = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    man = []; seen = set()
    for item in q:
        mime = item.get("mime", "image")
        params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6", "gsrlimit": str(item.get("n", 4)*3),
                  "gsrsearch": item["q"] + (" filemime:audio" if mime == "audio" else " filetype:bitmap"),
                  "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": "1920"}
        raw = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params))
        if not raw: continue
        pages = sorted(json.loads(raw).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        got = 0
        for p in pages:
            if got >= item.get("n", 4): break
            ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
            lic = clean(md.get("LicenseShortName", {}).get("value"))
            if not OK.match(lic) or p["title"] in seen: continue
            if mime == "image" and ii.get("width", 0) < 1200: continue
            if mime == "audio" and ii.get("size", 0) > 25_000_000: continue
            url = ii.get("thumburl") if mime == "image" else ii.get("url")
            data = get(url)
            if not data: continue
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
            fn = f"{item['tag']}_{got}{ext}"
            open(os.path.join(out, fn), "wb").write(data); seen.add(p["title"]); got += 1
            man.append({"file": fn, "tag": item["tag"], "title": p["title"], "license": lic,
                        "author": clean(md.get("Artist", {}).get("value"))[:160],
                        "desc": clean(md.get("ImageDescription", {}).get("value"))[:200],
                        "page": ii.get("descriptionurl"), "w": ii.get("width"), "h": ii.get("height")})
            time.sleep(0.5)
        print(item["tag"], got)
    json.dump(man, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main()
