#!/usr/bin/env python3
"""Render X5+X6 smoke frames (one Engine init, many frames).

Usage: python3 smoke_x5x6.py [outdir]   (default: smoke_x5x6)
Renders render_frame_plain for the 8 check years.
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "smoke_x5x6")
os.makedirs(OUT, exist_ok=True)
YEARS = [int(a) for a in sys.argv[2:]] or [-200, 700, 1700, 1410, -1000, 650, 300, 1912]

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)
for y in YEARS:
    img = eng.render_frame_plain(y)
    out = os.path.join(OUT, f"y{y}.png")
    img.save(out)
    print("saved", out, img.size, flush=True)
print("done")
