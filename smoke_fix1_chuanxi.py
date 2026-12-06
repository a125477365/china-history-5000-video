#!/usr/bin/env python3
"""Smoke check for 2026-12-05 user-feedback fix 1 (川西高原淡色版 + 武陵缝）.

Renders one plain frame at year 250 (Three Kingdoms, 蜀汉/东吴 alive)
and pixel-probes the plateau, the Wuling seam and controls. Plain render
means no highlight: KEY states are opaque in their own colours; the
map-only member gets the X6 light fill (host colour 40% toward white,
dim alpha). Saves smoke_fix1/frame_250.png.
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine, proj
from PIL import Image

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
img = eng.render_frame_plain(250)
os.makedirs(os.path.join(BASE, "smoke_fix1"), exist_ok=True)
out = os.path.join(BASE, "smoke_fix1", "frame_250.png")
img.save(out)
print("saved", out, img.size)

px = img.load()
def probe(name, lon, lat):
    x, y = proj(lon, lat)
    xi, yi = int(round(x)), int(round(y))
    print(f"  {name:12s} ({lon},{lat}) -> px ({xi},{yi}) RGB {px[xi, yi][:3]}")

probe("康定/川西", 101.96, 30.05)
probe("甘孜县", 100.0, 31.5)
probe("阿坝县", 102.2, 33.0)
probe("成都/蜀汉", 104.06, 30.57)
probe("重庆/蜀汉", 106.55, 29.56)
probe("缝-黎平", 109.3, 26.0)
probe("缝- centroid", 108.82, 26.2)
probe("长沙/东吴", 112.9, 28.2)
probe("广州/东吴", 113.27, 23.13)
probe("台湾/裸地", 121.0, 23.5)
probe("洛阳/曹魏", 112.45, 34.62)
