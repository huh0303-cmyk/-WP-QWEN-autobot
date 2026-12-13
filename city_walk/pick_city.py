"""Pick today's city: the one uploaded longest ago (rotation order breaks ties) that still has enough unused clips."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, "config.json")))
last = {}
for f in sorted(os.listdir(os.path.join(HERE, "receipts"))):
    if f.endswith(".json"):
        r = json.load(open(os.path.join(HERE, "receipts", f)))
        last[r["city"]] = max(last.get(r["city"], ""), r["date_kst"])
order = sorted(cfg["rotation"], key=lambda c: (last.get(c, ""), cfg["rotation"].index(c)))
for c in order:
    if not os.path.exists(os.path.join(HERE, "library", c + ".json")):
        continue
    r = subprocess.run([sys.executable, os.path.join(HERE, "build.py"), c, "/tmp/cw_dry", "--dry"], capture_output=True, text=True)
    if r.returncode == 0:
        print(c); raise SystemExit(0)
print("NONE")
