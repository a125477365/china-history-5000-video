"""Final visual confirmation after Fix D/D2/D3 (刘宋+继承者贵州).
Renders 423 (刘宋) and 502 (梁) with the current polygons.
Run: python3 smoke_rerender423_502_final.py
"""
import json, os, sys, time

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_bigfix")
for year in (423, 502):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}_fixed2.png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} intro={ev['lines']}", flush=True)
print("saved to", outdir)
