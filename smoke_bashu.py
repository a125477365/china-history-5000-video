"""Smoke frames for the Bashu restore + Badong proxy (619/621 only).
Renders full frames plus Sichuan/Badong crops into smoke_bashu/.
Run: python3 smoke_bashu.py
"""
import json, os, sys, time

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, {len(cfg['events'])} events", flush=True)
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


outdir = os.path.join(BASE, "smoke_bashu")
os.makedirs(outdir, exist_ok=True)
for year in (619, 621):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} intro={ev['lines']}", flush=True)
    # Sichuan + Chongqing (Badong) crops.
    img.crop((700, 300, 1300, 780)).save(os.path.join(outdir, f"crop_sichuan_{year}.png"))
    img.crop((950, 400, 1300, 750)).save(os.path.join(outdir, f"crop_badong_{year}.png"))
print("saved to", outdir)
