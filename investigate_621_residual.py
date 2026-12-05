#!/usr/bin/env python3
"""Investigate the 621 Xiao Xian residual (9.64 sq deg, Yuebei/Guidong).

1. Entries for Tang, Xiao Xian, Zheng, Xia, Feng Ang, Chu (Lin Shihong):
   start/end, change years, areas.
2. residual = Xiao Xian base - Tang 621 change: area/bounds/centroid.
3. Which counties make up the residual (district-level, counties/).
4. Overlap of residual with Feng Ang / Chu geometry at 621.
5. territory_map.json units for Feng Ang / Xiao Xian / Tang 621.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

data = load_polys()
tm = load_tm()

for name, s, e in [("唐朝", 618, 907), ("梁（萧铣）", 617, 621),
                   ("郑（王世充）", 619, 621), ("夏（窦建德）", 617, 621),
                   ("冯盎", None, None), ("楚（林士弘）", 617, 622)]:
    try:
        ent = get_entry(data, name, s, e)
    except KeyError as ex:
        print("MISS", name, ex)
        continue
    print("== %s start=%s end=%s base=%.2f changes=%s" % (
        name, ent["start"], ent["end"], base_geom(ent).area,
        [(c["year"], round(shape(c["geometry"]).area, 2))
         for c in ent.get("changes", [])]))
    print("   note:", (ent.get("note") or "")[-200:])

tang = get_entry(data, "唐朝", 618, 907)
xiao = get_entry(data, "梁（萧铣）", 617, 621)
tang621 = change_geom(tang, 621)
xiao_base = base_geom(xiao)
resid = clean(xiao_base.difference(tang621))
print("\nRESIDUAL area=%.2f bounds=%s centroid=%s" % (
    resid.area, [round(v, 2) for v in resid.bounds],
    (round(resid.centroid.x, 2), round(resid.centroid.y, 2))))
print("prov breakdown (province geom):", province_overlap_pg(resid))
print("prov breakdown (county file):", province_overlap(resid))

# Which counties? intersect residual with district-level counties.
from shapely.strtree import STRtree
counties = load_counties()
geoms = [shape(f["geometry"]) for f in counties]
tree = STRtree(geoms)
print("\nCounties intersecting residual:")
tot = 0.0
for idx in tree.query(resid, predicate="intersects"):
    f = counties[idx]
    p = f["properties"]
    try:
        inter = resid.intersection(geoms[idx])
    except Exception:
        continue
    if inter.is_empty or inter.area < 0.01:
        continue
    tot += inter.area
    print("  %-12s adcode=%s area_in_resid=%.2f full_area=%.2f" % (
        p["name"], p["adcode"], inter.area, geoms[idx].area))
print("sum of county pieces: %.2f (residual %.2f)" % (tot, resid.area))

# Feng Ang / Chu overlap at 621
for name in ["冯盎", "楚（林士弘）"]:
    try:
        ent = get_entry(data, name)
    except KeyError:
        print(name, "not found by name alone")
        continue
    g621 = version_geom(ent, 621)
    print("%s 621 geom area=%.2f overlap_with_residual=%.2f "
          "overlap_with_xiao_base=%.2f" % (
              name, g621.area, g621.intersection(resid).area,
              g621.intersection(xiao_base).area))

# territory_map units
for name in ["梁（萧铣）", "冯盎", "唐朝"]:
    try:
        t = tm_entry(tm, name)
    except KeyError as ex:
        print("TM MISS", name, ex)
        continue
    print("\nTM %s start=%s units=%s" % (name, t["start"], t.get("units")))
    print("   note:", (t.get("note") or "")[:400])
    for c in t.get("changes", []):
        print("   change %s units=%s note=%s" % (
            c["year"], c.get("units"), (c.get("note") or "")[:150]))
