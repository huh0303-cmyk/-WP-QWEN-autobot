"""Write library/<city>.json from a review's <city>_cands.json and a list of picks.

Usage (after looking at the review contact sheets):
  python city_walk/make_library.py <city>_cands.json picks.json city_walk/library/<city>.json
picks.json = [["pexels_123", "night", "Fifth Avenue, New York", 1], ["pexels_456", "day"], ...]
  [key, light(day|dusk|night), optional verified place caption ("" = none), optional hero rank (1 = opening scene)]
Only give a place caption when the clip title names the place AND the frames match.
"""
import json, sys


def make(cands_path, picks, out_path, existing=None):
    C = json.load(open(cands_path))
    lib = json.load(open(existing)) if existing else []
    have = {c["key"] for c in lib}
    for p in picks:
        k = p[0]
        if k in have:
            continue
        c = C[k]
        e = dict(key=k, src=c["src"], id=c["id"], title=c["title"], dur=c["dur"], dl=c["dl"], page=c["page"],
                 user=c["user"], ok=True, light=p[1], start=0.5)
        if len(p) > 2 and p[2]:
            e["loc"] = p[2]
            e["loc_ev"] = "clip title names it: '%s'; frames checked" % c["title"]
        if len(p) > 3 and p[3]:
            e["hero"] = True
            e["hero_rank"] = p[3]
        if c["dur"] > 30:
            e["start"] = 3.0
        lib.append(e)
    json.dump(lib, open(out_path, "w"), ensure_ascii=False, indent=1)
    tot = sum(min(16, c["dur"] - c["start"] - 0.3) - 1 for c in lib)
    print(out_path, len(lib), "clips, ~%.1f min usable (build needs >= 6)" % (tot / 60))


if __name__ == "__main__":
    make(sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3])
