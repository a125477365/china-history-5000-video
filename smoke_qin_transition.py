"""Smoke frames for the 2026-11-30 Qin-transition + Hainan merge:
  -228  new 秦 -228 version (秦-249 ∪ 赵-230); conquest year, 赵 still drawn
  -226  KEY: former Zhao land must be 秦 green (no bare hole)
  -225  new 秦 -225 version (∪ 魏-230); conquest year, 魏 still drawn
  -224  settled: former Wei land must be 秦 green (no shrink)
  -223  new 秦 -223 version (∪ 楚-256); conquest year, 楚 still drawn
  -222  settled: former Chu land must be 秦 green (no bare hole)
  8     西汉 (Hainan magenta, correct - 西汉 still rules)
  9     handover year: mainland 新朝, Hainan should be 新朝 grey (not magenta)
  10    change year: crossfade residue possible; 12 confirms settled state
  12    settled: Hainan must follow 新朝 mainland grey
  -300  regression: 秦 -300 version unchanged
  -600  regression: pre-Qin frame unchanged
Saves to smoke_qin_transition/ in the project dir.
Run: python3 smoke_qin_transition.py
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
      f"{len(cfg['events'])} events, {len(cfg['regions'])} regions", flush=True)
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


outdir = os.path.join(BASE, "smoke_qin_transition")
os.makedirs(outdir, exist_ok=True)
for year in (-228, -226, -225, -224, -223, -222, 8, 9, 10, 12, -300, -600):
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
