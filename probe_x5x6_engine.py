#!/usr/bin/env python3
"""Engine-based probe: sample each target state at the centroid of its
own pixel polygons (robust against hand-picked points landing outside
the geometry or on labels), and list regions with no geometry.
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from PIL import Image
from timeline_engine import Engine

OLD = "/tmp/baseline_x5x6"
NEW = os.path.join(BASE, "smoke_x5x6")

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)

TARGETS = [
    (-200, "匈奴"), (-200, "南越"), (-200, "闽越"),
    (700, "吐蕃"), (700, "后突厥"), (700, "于阗国"),
    (650, "吐蕃"), (650, "安北都护府"),
    (300, "西域长史府"),
    (1410, "帕竹政权"), (1410, "东察合台汗国"), (1410, "乌斯藏都司"),
    (1410, "朵甘都司"), (1410, "哈密卫"), (1410, "瓦剌"), (1410, "鞑靼"),
    (1700, "准噶尔汗国"), (1700, "和硕特汗国"),
    (-1000, "巴国"), (-1000, "义渠"), (-1000, "徐国"),
    (1912, "中华民国"), (1912, "清"),
]

for year, state in TARGETS:
    regs = [r for r in cfg["regions"] if eng.controller(r, year) == state]
    no_geom = [r for r in regs if r not in eng.pixel_polys]
    with_geom = [r for r in regs if r in eng.pixel_polys]
    # centroid of the largest polygon part
    best = None
    for r in with_geom:
        for ext, ints in eng.pixel_polys[r]:
            xs = [p[0] for p in ext]; ys = [p[1] for p in ext]
            area = (max(xs) - min(xs)) * (max(ys) - min(ys))
            if best is None or area > best[0]:
                best = (area, sum(xs) / len(xs), sum(ys) / len(ys), r)
    if best is None:
        print(f"y{year:5d} {state:10s} regions={regs} NO GEOMETRY at all")
        continue
    _, cx, cy, r = best
    x, y = int(round(cx)), int(round(cy))
    old = Image.open(os.path.join(OLD, f"y{year}.png")).convert("RGB")
    new = Image.open(os.path.join(NEW, f"y{year}.png")).convert("RGB")
    o, n = old.getpixel((x, y))[:3], new.getpixel((x, y))[:3]
    d = sum(abs(int(a) - int(b)) for a, b in zip(o, n))
    print(f"y{year:5d} {state:10s} region={r} no_geom={no_geom} "
          f"centroid=({x},{y}) {o} -> {n} d={d}")

# regions with no geometry at each smoke year (controller not None)
print()
for year in [-200, 700, 1700, 1410, -1000, 650, 300, 1912]:
    missing = sorted({eng.controller(r, year) for r in cfg["regions"]
                      if eng.controller(r, year) is not None
                      and r not in eng.pixel_polys})
    print(f"y{year:5d} states with geometry-less regions: {missing}")
