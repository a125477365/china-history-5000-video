"""Smoke frames for the 2026-11-30 axis style v29: division-point ticks only, white F_AXIS labels (user 2026-11-30 13:04).

Renders 3 frames with the regenerated full config:
  -600   春秋时期 (6 vassal bands: 齐楚燕秦晋宋 — was 13)
  -300   战国时期 (8 bands: 齐楚燕秦韩赵魏宋 — was 10)
  -221   秦朝建立 (秦朝 only — 卫国 reverted to map-only)
Saves to smoke_v29/ in the project dir. Run: python3 smoke_v29.py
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
print(f"Engine init: {time.time()-t0:.1f}s "
      f"(strip {eng.timeline_strip.size if eng.timeline_strip else None})",
      flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_v29")
os.makedirs(outdir, exist_ok=True)
for year in (-600, -300, -221):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    imp_span = {}
    for lane in cfg["lanes"]:
        for s, e, st, _lbl in lane:
            imp_span[st] = (min(imp_span[st][0], s),
                            max(imp_span[st][1], e)) if st in imp_span \
                else (s, e)
    alive = sorted(st for st, (s, e) in imp_span.items() if s <= year < e)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} alive_important={len(alive)} {alive}",
          flush=True)
print("saved to", outdir)
