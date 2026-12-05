"""Smoke frames for the 2026-11-30 Hainan merge (Gengshi Han + Eastern Han):
  23    Gengshi Han founding year: Hainan must be Gengshi dark teal
  24    settled: Hainan must follow Gengshi mainland dark teal
  25    Eastern Han founding year: Hainan must be Eastern Han bright green
  100   mid Eastern Han (change 91 version): Hainan must follow Eastern Han
  220   Eastern Han fall year: Hainan must be Eastern Han bright green
  -300  regression: Qin -300 version unchanged
  -600  regression: pre-Qin frame unchanged
Saves to smoke_hainan_gengshi_donghan/ in the project dir.
Hainan island centre in frame coords (lon 109.83, lat 19.15):
  x = (109.83-60)/89*1920 ~ 1075, y = (55-19.15)/50*1080 ~ 774.
Run: python3 smoke_hainan_gengshi_donghan.py
"""
import json
import os
import sys
import time

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print("config: %d segments, %d events, %d regions"
      % (len(cfg["segments"]), len(cfg["events"]), len(cfg["regions"])),
      flush=True)
t0 = time.time()
eng = Engine(cfg)
print("Engine init: %.1fs" % (time.time() - t0), flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}

# dynasty colours from the audit (full-strength fill values)
COLOURS = {"更始汉": (25, 107, 120), "东汉": (0, 211, 61)}
HN_CENTRE = (1075, 774)  # Hainan island centre, frame coords
HN_BOX = (1048, 752, 1102, 796)  # Hainan island bounding box, frame coords


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


def hainan_check(a, expect):
    """Sample the Hainan island box: centre pixel + share of pixels
    close to the expected dynasty colour (tolerance 40/channel)."""
    x0, y0, x1, y1 = HN_BOX
    box = a[y0:y1, x0:x1, :].astype(int)
    exp = np.array(expect)
    close = (np.abs(box - exp).max(axis=2) <= 40).mean()
    cx, cy = HN_CENTRE
    return tuple(int(v) for v in a[cy, cx]), round(float(close), 3)


outdir = os.path.join(BASE, "smoke_hainan_gengshi_donghan")
os.makedirs(outdir, exist_ok=True)
for year, dynasty in ((23, "更始汉"), (24, "更始汉"), (25, "东汉"),
                      (100, "东汉"), (220, "东汉"),
                      (-300, None), (-600, None)):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, "y%d.png" % year))
    a = np.asarray(img.convert("RGB"))
    white = (a[:, :, 0] == 255) & (a[:, :, 1] == 255) & (a[:, :, 2] == 255)
    box = int(white[250:550, 950:1350].sum())
    line = ("year %d (%.1fs): event=%s rulers=%s white_box950-1350/250-550=%d"
            % (year, time.time() - t1, ev["year"], rulers, box))
    if dynasty:
        centre, share = hainan_check(a, COLOURS[dynasty])
        line += (" | Hainan centre=%s expect=%s close_share=%.3f"
                 % (centre, COLOURS[dynasty], share))
    print(line, flush=True)
print("saved to", outdir)
