#!/usr/bin/env python3
"""Window check for fix 1: the 川西 member must be absent at 210 and 290."""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine, proj
with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
os.makedirs(os.path.join(BASE, "smoke_fix1"), exist_ok=True)
for year in (210, 290):
    img = eng.render_frame_plain(year)
    img.save(os.path.join(BASE, "smoke_fix1", f"frame_{year}.png"))
    px = img.load()
    for name, lon, lat in (("甘孜县", 100.0, 31.5), ("阿坝县", 102.2, 33.0),
                           ("成都/蜀汉", 104.06, 30.57)):
        x, y = proj(lon, lat)
        print(f"  {year} {name:10s} RGB {px[int(round(x)), int(round(y))][:3]}")
    print(f"saved frame_{year}.png", flush=True)
