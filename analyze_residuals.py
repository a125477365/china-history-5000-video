#!/usr/bin/env python3
"""Geometric analysis for Verification B residuals/adjudications.
Read-only. Loads state_polygons.json once and reports:
  - slice diffs 蜀/燕/宋 at -476 (intersection, A-only, B-only,
    containment checks for the proposed fixes)
  - overlap locations for 后秦-西燕, 吐谷浑-成汉, 代国 pairs
    (centroid/bounds, so the adjudication can name the place)
  - 北魏_439 vs 汉中/安康 county geometry (pref 6107/6109)
  - 河南/辽东 contents of 北魏_397/_439 (for residual (d))
"""
import json, os, sys
from shapely.geometry import shape
from shapely.ops import unary_union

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

def area(g):
    return round(g.area, 2) if g is not None and not g.is_empty else 0.0

def diff_report(label, A, B):
    inter = A.intersection(B)
    a_only = A.difference(B)
    b_only = B.difference(A)
    print(f"\n== {label} ==")
    print(f"  A area {area(A)}  B area {area(B)}  "
          f"intersection {area(inter)}")
    print(f"  A-only {area(a_only)} centroid "
          f"{(round(a_only.centroid.x,2), round(a_only.centroid.y,2)) if not a_only.is_empty else None} "
          f"bounds {tuple(round(v,2) for v in a_only.bounds) if not a_only.is_empty else None}")
    print(f"  B-only {area(b_only)} centroid "
          f"{(round(b_only.centroid.x,2), round(b_only.centroid.y,2)) if not b_only.is_empty else None} "
          f"bounds {tuple(round(v,2) for v in b_only.bounds) if not b_only.is_empty else None}")
    print(f"  A contains B: {A.contains(B)}  B contains A: {B.contains(A)}")

# --- slice diffs at -476 ---
shu_p02 = idx[("蜀国", -1046, -476)]
shu_p03 = idx[("蜀国", -1000, -316)]
diff_report("蜀国 P02 base (5.10) vs P03 base (9.27)",
             geom(shu_p02), geom(shu_p03))
yan_p02 = idx[("燕国", -1046, -476)]
yan_p03 = idx[("燕国", -1046, -222)]
diff_report("燕国 P02 -660 change (11.77) vs P03 base (16.59)",
             geom(yan_p02, -660), geom(yan_p03))
print(f"  P03 -300 change area {area(geom(yan_p03, -300))}; "
      f"contains P02 -660 geom: "
      f"{geom(yan_p03, -300).contains(geom(yan_p02, -660))}; "
      f"contains P03 base: {geom(yan_p03, -300).contains(geom(yan_p03))}")
song_p02 = idx[("宋国", -1040, -476)]
song_p03 = idx[("宋国", -1040, -286)]
diff_report("宋国 P02 -700 change (4.20) vs P03 base (3.41)",
             geom(song_p02, -700), geom(song_p03))

# --- adjudication pair locations ---
def overlap_report(label, g1, g2):
    inter = g1.intersection(g2)
    c = inter.centroid
    print(f"\n== {label} ==\n  overlap {area(inter)} deg2  "
          f"centroid lon {c.x:.2f} lat {c.y:.2f}  "
          f"bounds {tuple(round(v,2) for v in inter.bounds)}")

hq = idx[("后秦", 384, 417)]
xy = idx[("西燕", 384, 394)]
overlap_report("后秦 base vs 西燕 base (384-385, 关中?)",
               geom(hq), geom(xy))
overlap_report("后秦 base vs 前秦_383 (16.16 in v22 plan)",
               geom(hq), geom(idx[("前秦", 351, 394)], 383))
overlap_report("西燕 base vs 前秦_383 (5.44 in v22 plan)",
               geom(xy), geom(idx[("前秦", 351, 394)], 383))
th = idx[("吐谷浑", 313, 663)]
ch = idx[("成汉", 304, 347)]
overlap_report("吐谷浑_329 vs 成汉_314 (松潘?)",
               geom(th, 329), geom(ch, 314))
overlap_report("吐谷浑_329 vs 成汉_334 (松潘?)",
               geom(th, 329), geom(ch, 334))
dg = idx[("代国", 310, 376)]
hz = idx[("后赵", 319, 351)]
qy = idx[("前燕", 337, 370)]
qq = idx[("前秦", 351, 394)]
qz = idx[("前赵", 304, 329)]
overlap_report("代国 vs 后赵_329", geom(dg), geom(hz, 329))
overlap_report("代国 vs 前燕_352", geom(dg), geom(qy, 352))
overlap_report("代国 vs 前秦_370", geom(dg), geom(qq, 370))
overlap_report("代国 vs 前秦_371", geom(dg), geom(qq, 371))
overlap_report("代国 vs 前秦_373", geom(dg), geom(qq, 373))
overlap_report("代国 vs 前赵 base", geom(dg), geom(qz))
overlap_report("代国 vs 前赵_316", geom(dg), geom(qz, 316))

# --- 北魏 439 vs 汉中/安康 counties ---
def load_pref(code):
    p = os.path.join(BASE, "counties", f"pref_{code}_full.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    feats = d["features"] if isinstance(d, dict) else d
    gs = []
    for ft in feats:
        g = shape(ft["geometry"])
        if not g.is_empty:
            gs.append(g)
    return unary_union(gs), len(feats)

hz_geom, n1 = load_pref("610700")
ak_geom, n2 = load_pref("610900")
hanzhong_ankang = unary_union([hz_geom, ak_geom])
print(f"\n== 汉中 (6107, {n1} units) + 安康 (6109, {n2} units) =="
      f"\n  union area {area(hanzhong_ankang)} deg2  "
      f"bounds {tuple(round(v,2) for v in hanzhong_ankang.bounds)}")
bw = idx[("北魏", 386, 534)]
bw439 = geom(bw, 439)
bw397 = geom(bw, 397)
print(f"  北魏_439 area {area(bw439)}; overlap with 汉中+安康 "
      f"{area(bw439.intersection(hanzhong_ankang))}")
print(f"  北魏_397 area {area(bw397)}; overlap with 汉中+安康 "
      f"{area(bw397.intersection(hanzhong_ankang))}")
print(f"  北魏_439 minus 汉中+安康 = "
      f"{area(bw439.difference(hanzhong_ankang))}")
ls = idx[("刘宋", 420, 479)]
print(f"  刘宋 423 change area {area(geom(ls,423))}; overlap with "
      f"汉中+安康 {area(geom(ls,423).intersection(hanzhong_ankang))}")
print(f"  刘宋 451 change area {area(geom(ls,451))}; overlap with "
      f"汉中+安康 {area(geom(ls,451).intersection(hanzhong_ankang))}")
# 河南 / 辽东 in 北魏 versions
prov = {}
with open(os.path.join(BASE, "china_provinces.json"),
          encoding="utf-8") as f:
    for ft in json.load(f)["features"]:
        g = shape(ft["geometry"])
        if not g.is_empty:
            prov[ft["properties"]["name"]] = g
for label, g in [("北魏_397", bw397), ("北魏_439", bw439)]:
    print(f"  {label}: 河南 overlap "
          f"{area(g.intersection(prov['河南省'])):.2f} (河南全省 "
          f"{area(prov['河南省']):.2f}); 辽宁 overlap "
          f"{area(g.intersection(prov['辽宁省'])):.2f} (辽宁全省 "
          f"{area(prov['辽宁省']):.2f})")
ny = idx.get(("南燕", 398, 410))
if ny:
    print(f"  南燕 base area {area(geom(ny))}; "
          f"河南 overlap {area(geom(ny).intersection(prov['河南省'])):.2f}")
dj = idx.get(("东晋", 317, 420))
if dj:
    print(f"  东晋_410 change area {area(geom(dj,410))}; "
          f"河南 overlap {area(geom(dj,410).intersection(prov['河南省'])):.2f}")
