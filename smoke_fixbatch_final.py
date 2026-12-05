"""Smoke frames for the 2026-12-02 fix batch (final acceptance).
Targeted spot-checks for the extension items + 1279 record frame.
Renders one PNG per year with Engine.render_frame (same engine as the
full render, PNG only, no video assembly — the project's established
smoke pattern, cf. smoke_bigfix.py / smoke_fix1201.py).
Run on the Mac: python3 smoke_fixbatch_final.py
"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, "
      f"{len(cfg['events'])} events", flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers"), s
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"), None)


YEARS = [557, 559, 936, 938, 1141, 1235, 1253, 1276, 1279]
outdir = os.path.join(BASE, "smoke_fixbatch_final")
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
