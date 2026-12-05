#!/usr/bin/env python3
"""Find the Xiao Xian sliver left visible at 621 after the residual fix:
exact-geometry difference, its location, and which borders it sits on.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

data = load_polys()
tang = get_entry(data, "唐朝", 618, 907)
xiao = get_entry(data, "梁（萧铣）", 617, 621)
feng = get_entry(data, "冯盎", 618, 622)
chu = get_entry(data, "楚（林士弘）")
tang621 = change_geom(tang, 621)
xiao_base = base_geom(xiao)
sliver = xiao_base.difference(tang621)
print("sliver area: %.6f" % sliver.area)
print("sliver bounds:", [round(v, 3) for v in sliver.bounds])
print("sliver centroid: (%.3f, %.3f)" % (sliver.centroid.x, sliver.centroid.y))
print("sliver prov breakdown:", province_overlap_pg(sliver))
print("sliver geom type:", sliver.geom_type)
if sliver.geom_type in ("Polygon", "MultiPolygon"):
    parts = list(sliver.geoms) if sliver.geom_type == "MultiPolygon" else [sliver]
    print("n parts:", len(parts))
    for p in sorted(parts, key=lambda p: -p.area)[:10]:
        print("  part area %.6f bounds %s centroid (%.3f, %.3f)" % (
            p.area, [round(v, 3) for v in p.bounds], p.centroid.x, p.centroid.y))
# Where does the sliver sit relative to Feng/Chu/Tang619?
print("sliver ∩ Feng: %.6f" % sliver.intersection(base_geom(feng)).area)
print("sliver ∩ Chu: %.6f" % sliver.intersection(version_geom(chu, 621)).area)
print("sliver ∩ Tang619: %.6f" % sliver.intersection(change_geom(tang, 619)).area)
print("sliver ∩ Chongqing prov: %.6f" % sliver.intersection(province_geom("重庆市")).area)
print("sliver ∩ Sichuan prov: %.6f" % sliver.intersection(province_geom("四川省")).area)
print("sliver ∩ Hunan prov: %.6f" % sliver.intersection(province_geom("湖南省")).area)
print("sliver ∩ Hubei prov: %.6f" % sliver.intersection(province_geom("湖北省")).area)
print("sliver ∩ Guangdong prov: %.6f" % sliver.intersection(province_geom("广东省")).area)
print("sliver ∩ Guangxi prov: %.6f" % sliver.intersection(province_geom("广西壮族自治区")).area)
# Also: what does the OLD (pre-fix) Tang 621 leave uncovered?
old = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "dataset", "state_polygons.json.bak_before_621residual"),
                     encoding="utf-8"))
old_tang = get_entry(old, "唐朝", 618, 907)
old621 = change_geom(old_tang, 621)
old_left = xiao_base.difference(old621)
print("\npre-fix uncovered: %.2f (== residual 9.64)" % old_left.area)
# Is the sliver part of the residual or elsewhere?
print("sliver ⊆ residual? sliver - (xiao-old621) area: %.6f" % sliver.difference(old_left).area)
