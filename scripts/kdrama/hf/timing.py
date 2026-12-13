import json, re, sys, os
# usage: timing.py script.json [lines.json tts_dir]  -> munmu/timing.json (+ narration.wav if tts)
P = "/home/user/kd/munmu"
sc = json.load(open(sys.argv[1], encoding="utf-8"))["lines"]
durs = None
if len(sys.argv) > 2:
    lj = json.load(open(sys.argv[2], encoding="utf-8")); durs = {r["i"]: r for r in lj}
TEMPO = 1.06
out = []; t = 0.8
for i, ln in enumerate(sc):
    n = len(re.sub(r"[^가-힣0-9A-Za-z]", "", ln["t"]))
    d = (durs[i]["dur"] / TEMPO) if durs else n * 0.165
    nxt = sc[i+1]["s"] if i + 1 < len(sc) else None
    gap = 0.35
    if nxt and nxt != ln["s"]: gap = 0.75
    if i == 3: gap = 1.6        # hold the title card
    if ln["s"] == "twist" and i < len(sc)-1 and sc[i+1]["s"] == "twist": gap = 0.6
    out.append({"i": i, "s": ln["s"], "t": ln["t"], "start": round(t, 3), "dur": round(d, 3), "gap": gap})
    t += d + gap
json.dump(out, open(f"{P}/timing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("narration end", round(t, 1))
