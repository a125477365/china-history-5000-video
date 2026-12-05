"""Smoke frames for the v31 map-only no-white change (user 2026-11-30 14:00):
  -600   Spring and Autumn (central plain, many small states — KEY check:
         no white blocks, names + leader lines only, bare terrain shows)
  -300   Warring States
  -770   Eastern Zhou founding (vertical line + ruler table still there)
Saves to smoke_v31/ in the project dir. Run: python3 smoke_v31.py
"""
import json, os, sys, time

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


outdir = os.path.join(BASE, "smoke_v31")
os.makedirs(outdir, exist_ok=True)
for year in (-600, -300, -770):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers}", flush=True)
print("saved to", outdir)
