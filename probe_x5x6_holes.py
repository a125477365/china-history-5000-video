#!/usr/bin/env python3
"""Hole/enclave analysis: which map-only states sit inside a hole of a
key state's polygon (their pale fill is erased by the main loop's
hole-erase when the pale block runs BEFORE the main loop)?

Also samples the NEW frame at each target's representative point
(guaranteed inside its own geometry, unlike a bbox centroid).
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from PIL import Image
from shapely.geometry import Point, Polygon
from timeline_engine import Engine

OLD = "/tmp/baseline_x5x6"
NEW = os.path.join(BASE, "smoke_x5x6")

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)


def parts(geom):
    if geom is None or geom.is_empty:
        return
    if geom.geom_type == "MultiPolygon":
        yield from geom.geoms
    elif geom.geom_type == "Polygon":
        yield geom


def rep_point(region):
    g = eng.territories.get(region)
    if g is None or g.is_empty:
        return None
    return g.representative_point()


for year in [-200, 700, 1700, 1410, -1000, 650, 300, 1912]:
    key_at = eng._key_states_at(year)
    # hole polygons of key regions: (host state, Polygon)
    holes = []
    for r in cfg["regions"]:
        st = eng.controller(r, year)
        if st is None or st not in key_at:
            continue
        g = eng.territories.get(r)
        if g is None:
            continue
        for p in parts(g):
            for ring in p.interiors:
                holes.append((st, r, Polygon(ring.coords)))
    # map-only states whose representative point falls in a key hole
    enclaves = []
    for r in cfg["regions"]:
        st = eng.controller(r, year)
        if st is None or st in key_at:
            continue
        rp = rep_point(r)
        if rp is None:
            continue
        for hst, hr, hp in holes:
            if hp.contains(rp) or hp.covers(rp):
                enclaves.append((st, r, hst, hr))
                break
    print(f"y{year:5d} map-only enclaves in key holes: {enclaves}")

print()
# representative-point sampling on new vs baseline frames
for year, state in [(700, "于阗国"), (700, "渤海国"), (1410, "帕竹政权"),
                    (1410, "乌斯藏都司"), (1410, "哈密卫"), (1410, "鞑靼"),
                    (1410, "东察合台汗国"), (-1000, "巴国"), (-1000, "义渠"),
                    (650, "安北都护府"), (300, "西域长史府"),
                    (-200, "匈奴"), (1700, "准噶尔汗国"), (1700, "和硕特汗国")]:
    regs = [r for r in cfg["regions"] if eng.controller(r, year) == state]
    rp = None
    for r in regs:
        rp = rep_point(r)
        if rp is not None:
            break
    if rp is None:
        print(f"y{year:5d} {state}: no geometry")
        continue
    from timeline_engine import proj
    x, y = proj(rp.x, rp.y)
    x, y = int(round(x)), int(round(y))
    old = Image.open(os.path.join(OLD, f"y{year}.png")).convert("RGB")
    new = Image.open(os.path.join(NEW, f"y{year}.png")).convert("RGB")
    o, n = old.getpixel((x, y))[:3], new.getpixel((x, y))[:3]
    d = sum(abs(int(a) - int(b)) for a, b in zip(o, n))
    print(f"y{year:5d} {state:10s} rep=({x},{y}) {o} -> {n} d={d}")
