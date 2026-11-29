#!/usr/bin/env python3
"""Spot-check #1 for Verification B: verify the merged
dataset/state_polygons.json actually contains the audit fixes and the
v22 overlap fixes. Prints measured area vs expected for each headline
value. Read-only.
"""
import json, os, sys
from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")

with open(os.path.join(DS, "state_polygons.json"), encoding="utf-8") as f:
    data = json.load(f)
idx = {(e["name"], e["start"], e["end"]): e for e in data["states"]}

def area(geom):
    if geom is None:
        return None
    return round(shape(geom).area, 2)

def check(name, start, end, which, expected, tol=0.05):
    e = idx.get((name, start, end))
    if e is None:
        print(f"FAIL  {name} ({start}~{end}): entry MISSING")
        return False
    if which == "base":
        got = area(e.get("geometry"))
    else:
        got = None
        for c in e.get("changes", []):
            if c["year"] == which:
                got = area(c.get("geometry"))
        if got is None:
            print(f"FAIL  {name} ({start}~{end}) change {which}: MISSING")
            return False
    ok = got is not None and abs(got - expected) <= max(tol, expected * 0.01)
    print(f"{'PASS' if ok else 'FAIL'}  {name} ({start}~{end}) "
          f"{'base' if which=='base' else 'change '+str(which)}: "
          f"measured {got} expected {expected}")
    return ok

results = []
# Audit headline values (TERRITORY_AUDIT.md / TERRITORY_MERGE_REPORT.md)
results.append(check("唐朝", 618, 907, "base", 122.71))  # was 130.49 (audit);
# full-range carve: 唐 base wrongly included 吐谷浑's 青海/甘肃 (5.68)
# and 东突厥's 山西北部 (2.10) in 618
results.append(check("金", 1115, 1234, "base", 8.75))
results.append(check("清", 1636, 1912, "base", 220.83))
results.append(check("西汉", -202, 9, "base", 242.07))  # was 264.14 (audit);
# full-range carve: 西汉 base wrongly included the southwestern states
# (冉駹/邛都/筰都/徙/南越/东瓯 etc., 22.07) in -202
results.append(check("元", 1271, 1368, "base", 760.28))  # was 801.48 (audit);
# full-range carve: 元 base wrongly included 南宋's 江南 1271-1276
# (overlap 41.20); restore at 1276 (change 1276 = 801.48)
results.append(check("刘宋", 420, 479, 423, 227.29))  # was 231.54 (audit);
# full-range carve: 刘宋 423 wrongly included 松潘 (2.78, 吐谷浑's from
# 414) and 后仇池 (1.47)
results.append(check("刘宋", 420, 479, 451, 223.87))  # was 226.65; -松潘 2.78
results.append(check("刘宋", 420, 479, 469, 212.16))  # was 214.94; -松潘 2.78
# 外蒙古: find the entry (1911-1949 per FULL_SCOPE)
for k, e in idx.items():
    if k[0] == "外蒙古":
        print(f"  info 外蒙古 entry {k} base area {area(e.get('geometry'))}")
        results.append(abs(area(e.get("geometry")) - 184.83) <= 1.85)
        print(f"{'PASS' if results[-1] else 'FAIL'}  外蒙古 base: "
              f"measured {area(e.get('geometry'))} expected 184.83 (GADM)")
# v22 overlap fixes (TERRITORY_OVERLAP_MERGE_REPORT.md)
results.append(check("前凉", 301, 376, 324, 175.97))
results.append(check("前赵", 304, 329, 316, 35.70))
results.append(check("前赵", 304, 329, 323, 38.26))
results.append(check("后燕", 384, 407, 394, 84.98))
results.append(check("后秦", 384, 417, 405, 30.27))
results.append(check("成汉", 304, 347, 334, 90.39))  # was 87.61 (v22 carve);
# full-range reversal: 吐谷浑 did not reach 龙涸 until 414, so 成汉_334
# is restored to its pre-v22 geometry (90.39)
results.append(check("西燕", 384, 394, 386, 15.17))

# Tile versions wired into territories.py?
import re
src = open(os.path.join(BASE, "territories.py"), encoding="utf-8").read()
wired = "tile_versions_v22.json" in src and "build_three_kingdoms_extended" in src
print(f"{'PASS' if wired else 'FAIL'}  territories.py loads "
      f"tile_versions_v22.json in build_three_kingdoms_extended: {wired}")
results.append(wired)
tv = json.load(open(os.path.join(DS, "tile_versions_v22.json"), encoding="utf-8"))
print(f"  info tile_versions_v22.json: {len(tv['regions'])} regions")
tc = json.load(open(os.path.join(BASE, "tile_control_v22.json"), encoding="utf-8"))
print(f"  info tile_control_v22.json keys: {list(tc.keys())[:5]} ... "
      f"({len(tc)} top-level keys)")
# tile control referenced by the v22 config?
cfg = json.load(open(os.path.join(BASE, "trial_threekingdoms_v22_config.json"), encoding="utf-8"))
tile_regs = [r for r in cfg["regions"] if "_v" in r or r.startswith("魏_") or r.startswith("蜀_") or r.startswith("吴_")]
print(f"  info v22 config regions: {len(cfg['regions'])} total; "
      f"tile-version regions present: {len([r for r in cfg['regions'] if r in tv['regions']])} "
      f"of {len(tv['regions'])} tile versions")
results.append(all(r in cfg["regions"] for r in tv["regions"]))

print(f"\n{sum(results)}/{len(results)} checks PASS")
