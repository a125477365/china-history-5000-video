#!/usr/bin/env python3
"""Partition the 621 residual by competing claims: Feng Ang and Chu
(Lin Shihong). Also: Chu entry years, Xiao Xian merged interval,
and county centroids for the new point tests."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *
from shapely.strtree import STRtree

data = load_polys()
tm = load_tm()
merged = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "merged_states.json"), encoding="utf-8"))
tang = get_entry(data, "唐朝", 618, 907)
xiao = get_entry(data, "梁（萧铣）", 617, 621)
feng = get_entry(data, "冯盎", 618, 622)
chu = get_entry(data, "楚（林士弘）")
print("Chu entry: start=%s end=%s base=%.2f changes=%s" % (
    chu["start"], chu["end"], base_geom(chu).area,
    [(c["year"], round(shape(c["geometry"]).area, 2)) for c in chu.get("changes", [])]))
print("Chu TM:", tm_entry(tm, "楚（林士弘）").get("units"))
for s in merged["states"]:
    if s["name"] in ("梁（萧铣）", "冯盎", "楚（林士弘）", "唐朝"):
        print("merged %s intervals=%s" % (s["name"], s.get("intervals")))

tang621 = change_geom(tang, 621)
xiao_base = base_geom(xiao)
feng_g = base_geom(feng)
chu_g = version_geom(chu, 621)
resid = clean(xiao_base.difference(tang621))
only = resid.difference(feng_g).difference(chu_g)
f_only = resid.intersection(feng_g).difference(chu_g)
c_only = resid.intersection(chu_g).difference(feng_g)
both = resid.intersection(feng_g).intersection(chu_g)
print("\npartition of residual %.2f:" % resid.area)
print("  Xiao Xian only: %.2f" % only.area)
print("  +Feng Ang only: %.2f" % f_only.area)
print("  +Chu only:      %.2f" % c_only.area)
print("  +Feng AND Chu:  %.2f" % both.area)
print("  check sum: %.2f" % (only.area + f_only.area + c_only.area + both.area))
print("Chu 621 overlap with residual: %.2f ; Chu visible at 621 after fix: %.2f" % (
    chu_g.intersection(resid).area,
    chu_g.difference(clean(unary_union([tang621, resid]))).area))
print("Feng visible at 621 after fix: %.2f" % (
    feng_g.difference(clean(unary_union([tang621, resid]))).area))

counties = load_counties()
geoms = [shape(f["geometry"]) for f in counties]
tree = STRtree(geoms)

def counties_in(geom, label):
    print("\n%s:" % label)
    tot = 0.0
    for idx in tree.query(geom, predicate="intersects"):
        f = counties[idx]
        p = f["properties"]
        try:
            inter = geom.intersection(geoms[idx])
        except Exception:
            continue
        if inter.is_empty or inter.area < 0.01:
            continue
        tot += inter.area
        c = geoms[idx].centroid
        print("  %-12s adcode=%s area=%.2f centroid=(%.2f, %.2f)" % (
            p["name"], p["adcode"], inter.area, c.x, c.y))
    print("  sum %.2f" % tot)

counties_in(c_only, "Counties in residual ∩ Chu only (disputed border)")
counties_in(both, "Counties in residual ∩ Feng AND Chu")
counties_in(only, "Counties in Xiao-Xian-only part (unambiguous)")
