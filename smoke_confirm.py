"""Final confirmation smoke frames (all 3 code fixes in, current config):
  -300  white patch fixed (Wei teal / Han dark teal / Song red)
  24    Gengshi Han fills the 23-24 gap
  -205  Xi Chu / Han double band (Qin-Han gap)
  -600  9 vassal bands + map-only states name-only
Saves to smoke_confirm/ in the project dir. Run: python3 smoke_confirm.py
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


outdir = os.path.join(BASE, "smoke_confirm")
os.makedirs(outdir, exist_ok=True)
for year in (-300, 24, -205, -600):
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
