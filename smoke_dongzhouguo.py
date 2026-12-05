"""Smoke for the v26 东周国 leader-label exception (user 2026-12-01):
  -250  巩义一带 (东周国, map-only) MUST show the name '东周国'
        (leader label allowed on a neighbour's fill when no bare
        terrain exists within the 110px search rings).
  -300, -600  regression check: no other label changes vs the
        pre-change frames smoke_v33/y-300.png, smoke_v33/y-600.png
        (and smoke_v31 equivalents).
Saves to smoke_dongzhouguo/. Run: python3 smoke_dongzhouguo.py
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


def dongzhou_report():
    """Where did 东周国 land in the latest label reports?"""
    hits = []
    for key, rep in eng._label_reports.items():
        for kind in ("in", "leader"):
            for st, size in rep[kind]:
                if st == "东周国":
                    hits.append((key[0], kind, size))
        if "东周国" in rep["none"]:
            hits.append((key[0], "none", None))
    return hits


outdir = os.path.join(BASE, "smoke_dongzhouguo")
os.makedirs(outdir, exist_ok=True)
for year in (-250, -300, -600):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB")).astype(int)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"highlight={ev['highlight_states']}", flush=True)
    print(f"  东周国 label report: {dongzhou_report()}", flush=True)
    if year == -250:
        print(f"  巩义 probe (1142,439) = "
              f"{tuple(int(v) for v in a[439, 1142])}", flush=True)
        # crop around 巩义 for a close look at the label
        img.crop((950, 300, 1400, 620)).save(
            os.path.join(outdir, "y-250_gongyi_crop.png"))
        print("  saved y-250_gongyi_crop.png (950,300)-(1400,620)",
              flush=True)
print("saved to", outdir)
