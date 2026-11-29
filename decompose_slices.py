#!/usr/bin/env python3
"""Decompose the 蜀/燕/宋 slice diffs by prefecture (first 4 digits of
the county adcode) using china_counties_all.json. Read-only.
For each pair: which prefectures' counties fall in A-only / B-only.
"""
import json, os, sys
from collections import defaultdict
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely import make_valid

def clean(g):
    if g is None or g.is_empty:
        return g
    try:
        g = make_valid(g)
    except Exception:
        pass
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        g = unary_union(parts) if parts else g
    try:
        g = g.buffer(0)
    except Exception:
        pass
    return g

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")

with open(os.path.join(DS, "state_polygons.json"), encoding="utf-8") as f:
    data = json.load(f)
idx = {(e["name"], e["start"], e["end"]): e for e in data["states"]}

def geom(e, year=None):
    if year is None:
        return shape(e["geometry"]) if e.get("geometry") else None
    for c in e.get("changes", []):
        if c["year"] == year:
            return shape(c["geometry"])
    return None

print("loading counties...", flush=True)
with open(os.path.join(BASE, "china_counties_all.json"),
          encoding="utf-8") as f:
    cj = json.load(f)
feats = cj["features"] if isinstance(cj, dict) else cj
print(f"counties: {len(feats)}", flush=True)
counties = []
for ft in feats:
    props = ft["properties"]
    ad = str(props.get("adcode", props.get("code", "")))
    name = props.get("name", "?")
    g = shape(ft["geometry"])
    if g.is_empty:
        continue
    counties.append((ad, name, g))

def decompose(label, A, B):
    a_only = clean(A.difference(B))
    b_only = clean(B.difference(A))
    print(f"\n== {label} ==")
    for tag, diff in [("A-only (P02 has, P03 lacks)", a_only),
                      ("B-only (P03 has, P02 lacks)", b_only)]:
        print(f"  {tag}: {diff.area:.2f} deg2")
        by_pref = defaultdict(float)
        by_pref_names = defaultdict(list)
        for ad, name, g in counties:
            try:
                inter = g.intersection(diff)
            except Exception:
                try:
                    inter = clean(g).intersection(diff)
                except Exception:
                    continue
            if inter.is_empty or inter.area < 0.01:
                continue
            pref = ad[:4]
            by_pref[pref] += inter.area
            by_pref_names[pref].append(f"{name}({inter.area:.2f})")
        for pref in sorted(by_pref, key=lambda p: -by_pref[p]):
            print(f"    pref {pref}: {by_pref[pref]:.2f} deg2 :: "
                  f"{', '.join(by_pref_names[pref][:12])}")

shu_p02 = idx[("蜀国", -1046, -476)]
shu_p03 = idx[("蜀国", -1000, -316)]
decompose("蜀国 P02 base vs P03 base", geom(shu_p02), geom(shu_p03))
yan_p02 = idx[("燕国", -1046, -476)]
yan_p03 = idx[("燕国", -1046, -222)]
decompose("燕国 P02 -660 vs P03 base", geom(yan_p02, -660), geom(yan_p03))
song_p02 = idx[("宋国", -1040, -476)]
song_p03 = idx[("宋国", -1040, -286)]
decompose("宋国 P02 -700 vs P03 base", geom(song_p02, -700), geom(song_p03))
