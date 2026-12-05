"""Smoke frames for the four-change batch (2026-12-03): Western Zhou vassals,
merged -770 panel, Qing+Outer Mongolia, 7 provinces back to Qing, Southern
Song+Penghu. Renders -1000, -770, -600, 1790, 1911, 1171, 1276 into
smoke_four_changes/ using the current full_video_v1_config.json.
Run: python3 smoke_four_changes.py  (Engine init ~2 min)
"""
import json, os, sys, time

BASE = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
sys.path.insert(0, BASE)

from timeline_engine import Engine

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8"))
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

outdir = os.path.join(BASE, "smoke_four_changes")
os.makedirs(outdir, exist_ok=True)
for year in (-1000, -770, -600, 1790, 1911, 1171, 1276):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s) event={ev['year']} "
          f"intro={ev.get('lines')} hl={ev.get('highlight_states')} "
          f"rulers={rulers}", flush=True)
print("saved to", outdir)
