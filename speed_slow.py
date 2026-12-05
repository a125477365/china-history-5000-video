"""Measure steady-state per-frame cost in a SLOW segment (Spring & Autumn,
-770 segment) by rendering 5 consecutive years. Tells whether consecutive
frames in the same segment benefit from caching, and the true slow-segment
rate for extrapolating the full render.
Run: python3 speed_slow.py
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


# -600 segment is the -770 segment (Spring & Autumn, many small states).
# Render 5 consecutive years to measure steady-state per-frame cost.
for year in (-600, -599, -598, -597, -596):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    print(f"year {year}: {time.time()-t1:.1f}s", flush=True)
print("done")
