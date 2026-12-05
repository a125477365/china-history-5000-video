"""Smoke frames for the 2026-11-30 -228 data fix (A1/B1-B14/C32):
  -228  new segment: intro 秦灭赵国, 秦国 ruler panel
  -226  KEY: former Zhao territory — Qin fill or bare-terrain hole?
        (Qin -249 geometry may not cover Handan; -225 version may)
  -222  intro 秦灭燕国、代国, no Zhao highlight
  -1033 Jin ruler table with 晋侯缗 inserted, no gap at -677
  407   北燕 founding event + highlight
  -205  regression: 西楚/汉 unchanged
  8/9/10 B14: Western Han base (year 8) vs Xin base (years 9-10) handover
Saves to smoke_fix1130/ in the project dir. Run: python3 smoke_fix1130.py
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

print(f"config: {len(cfg['segments'])} segments, "
      f"{len(cfg['events'])} events", flush=True)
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


outdir = os.path.join(BASE, "smoke_fix1130")
os.makedirs(outdir, exist_ok=True)
for year in (-228, -226, -222, -1033, 407, -205, 8, 9, 10):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB"))
    white = (a[:, :, 0] == 255) & (a[:, :, 1] == 255) & (a[:, :, 2] == 255)
    box = int(white[250:550, 950:1350].sum())
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} white_box950-1350/250-550={box}", flush=True)
print("saved to", outdir)
