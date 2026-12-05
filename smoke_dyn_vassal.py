"""Dyn-vassal smoke test (2026-11-30 change).

Renders 3 frames from the Spring-Autumn / Warring States era
(-700, -500, -300) with the regenerated full config and saves them
to dyn_vassal_smoke/ in the project dir.

Check visually per frame:
  - timeline shows multiple vassal bands (13 at -700, ~12 at -500,
    ~10 at -300), no large blank stretch;
  - band labels do not overlap each other;
  - axis ticks are sparse and even (no dense comb of teeth);
  - year labels do not overlap.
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
      f"(strip {eng.timeline_strip.size if eng.timeline_strip else None})")
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "dyn_vassal_smoke")
os.makedirs(outdir, exist_ok=True)
for year in (-700, -500, -300):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    # count alive important states at this year (bands in the strip)
    imp_span = {}
    for lane in cfg["lanes"]:
        for s, e, st, _lbl in lane:
            imp_span[st] = (min(imp_span[st][0], s),
                            max(imp_span[st][1], e)) if st in imp_span \
                else (s, e)
    alive = sorted(st for st, (s, e) in imp_span.items() if s <= year < e)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} alive_important={len(alive)} {sorted(alive)}")
print("saved to", outdir)
