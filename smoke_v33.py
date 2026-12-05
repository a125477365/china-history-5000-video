"""Smoke frames for the v33 sliver-gate border fix (user 2026-11-30):
  -300   Warring States white block (must be gone; Wei teal / Han dark
         teal / Song red fills visible)
  -350   same segment, other year
  -250   same era, other segment
  -600   Spring and Autumn (regression: small-state borders/labels)
  -403   segment event year (highlighted Han/Zhao/Wei)
  -221   Qin founding (regression: big compact states keep borders)
Saves to smoke_v33/ in the project dir. Run: python3 smoke_v33.py
Also prints pure-white pixel counts in the map area (y<750) and the
-300 probe pixels, for before/after comparison with smoke_v31.
"""
import json, os, sys, time

import numpy as np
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


outdir = os.path.join(BASE, "smoke_v33")
os.makedirs(outdir, exist_ok=True)
probes = [(1050, 400), (1150, 450), (1200, 400), (1100, 420), (1000, 380)]
for year in (-300, -350, -250, -600, -403, -221):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB"))
    white = (a[:, :, 0] == 255) & (a[:, :, 1] == 255) & (a[:, :, 2] == 255)
    # white block box for -300-era frames
    box = int(white[250:550, 950:1350].sum())
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} white_y<750={int(white[:750].sum())} "
          f"white_box950-1350/250-550={box}", flush=True)
    if year == -300:
        for px, py in probes:
            print(f"   probe ({px},{py}): {tuple(a[py, px])}", flush=True)
print("saved to", outdir)
