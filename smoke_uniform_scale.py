"""Smoke frames for the 2026-12-02 uniform-scale change.
Verifies: strict linear 10px/year timeline (dynamic clamp removed),
year-label de-overlap at 10px-apart division points (-771/-770,
-223/-222/-221), wide spacing on long segments.
Renders one PNG per year with Engine.render_frame (same engine as the
full render, PNG only, no video assembly — the project's established
smoke pattern, cf. smoke_fixbatch_final.py).
Run locally: python3 smoke_uniform_scale.py
"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, "
      f"{len(cfg['events'])} events, "
      f"dynamic_timeline_scale={cfg.get('dynamic_timeline_scale')}", flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
print(f"dynamic_scale={eng.dynamic_scale} _seg_keys={eng._seg_keys}", flush=True)

# --- linearity check on strip_x (strip coordinates, px) ---
for a, b in [(-771, -770), (-770, -403), (-223, -222), (-222, -221),
             (-1600, -1046), (-2600, 1912)]:
    xa, xb = eng.strip_x(a), eng.strip_x(b)
    print(f"strip_x({a})={xa:.1f} strip_x({b})={xb:.1f} "
          f"diff={xb-xa:.1f}px for {b-a} years "
          f"({(xb-xa)/(b-a):.2f} px/year)", flush=True)
# spot-check 1-year steps across the range
bad = []
for y in range(-2600, 1912, 37):
    d = eng.strip_x(y + 1) - eng.strip_x(y)
    if abs(d - 10.0) > 1e-6:
        bad.append((y, d))
print("1-year-step check (every 37y):",
      "ALL 10.0px" if not bad else f"BAD {bad}", flush=True)

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers"), s
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"), None)


YEARS = [-770, -403, -1323, -222]
outdir = os.path.join(BASE, "smoke_uniform_scale")
os.makedirs(outdir, exist_ok=True)
for year in YEARS:
    t1 = time.time()
    ev, rulers, seg = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"lines={ev.get('lines')} rulers={rulers} "
          f"seg={seg['start']}-{seg['end'] if seg else '?'}", flush=True)
print("saved to", outdir)
