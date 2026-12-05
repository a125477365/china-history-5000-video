#!/usr/bin/env python3
"""Which counties are in residual ∩ Feng Ang (2.75)? And what does
Feng Ang's polygon cover? Also check Tang 622 coverage of residual."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *
from shapely.strtree import STRtree

data = load_polys()
tang = get_entry(data, "唐朝", 618, 907)
xiao = get_entry(data, "梁（萧铣）", 617, 621)
feng = get_entry(data, "冯盎", 618, 622)
tang621 = change_geom(tang, 621)
tang622 = change_geom(tang, 622)
xiao_base = base_geom(xiao)
feng_g = base_geom(feng)
resid = clean(xiao_base.difference(tang621))
ov = clean(resid.intersection(feng_g))
print("residual %.2f ; residual∩Feng %.2f ; residual - Feng %.2f" % (
    resid.area, ov.area, resid.difference(feng_g).area))
print("residual ⊆ Tang 622? leftover %.3f" % resid.difference(tang622).area)
print("Feng base %.2f bounds %s" % (feng_g.area, [round(v, 2) for v in feng_g.bounds]))
print("Feng prov breakdown:", province_overlap_pg(feng_g))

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
        print("  %-12s adcode=%s area=%.2f" % (p["name"], p["adcode"], inter.area))
    print("  sum %.2f" % tot)

counties_in(ov, "Counties in residual ∩ Feng Ang (disputed border)")
counties_in(resid.difference(feng_g), "Counties in residual minus Feng Ang (Xiao Xian only)")
