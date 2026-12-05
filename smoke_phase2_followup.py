#!/usr/bin/env python3
"""Phase 2 smoke follow-up batch (2026-12-05):
- 477 CE (阴平国; the earlier y-477 frame was -477 BCE, wrong year)
- -1041 (邶/鄘 present just before the -1040 half-open cut)
- 1670 (re-render: run-1 file is truncated/corrupt, 458KB, undecodable)
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

OUT = os.path.join(BASE, "smoke_phase2")
TARGETS = [
    (477, "yinping-477ce"),
    (-1041, "bei-yong-before-cut"),
    (1670, "taiwan-1670-rerun"),
]
with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    for s in segs:
        if s["start"] == s["end"] == year:
            return s
    for s in segs:
        if s["start"] <= year < s["end"]:
            return s
    return None

for year, tag in TARGETS:
    s = seg_for(year)
    assert s is not None, year
    ev = events[s["event_year"]]
    img = eng.render_frame(float(year), ev, s["rulers"])
    out = os.path.join(OUT, f"y{year}-{tag}.png")
    img.save(out)
    print("saved", out, img.size, "seg", s["event_year"], "rulers", s["rulers"], flush=True)
print("done")
