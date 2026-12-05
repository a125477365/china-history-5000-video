"""Test: does the 1279.0 south beige/green pattern persist past the boundary year?
Renders 1279.5 and 1280 (segment 1279-1351, event 1279, rulers 元)."""
import json, os, sys, time
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine
with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}
def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers"), s
    return None, None, None
outdir = "/tmp/test_boundary"
os.makedirs(outdir, exist_ok=True)
for year in [1279.5, 1280]:
    t1 = time.time()
    ev, rulers, seg = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    name = ("y1279_5" if year == 1279.5 else "y1280")
    img.save(os.path.join(outdir, name + ".png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} rulers={rulers} seg={seg['start']}-{seg['end']}", flush=True)
print("saved to", outdir)
