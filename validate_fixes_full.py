#!/usr/bin/env python3
"""Validate the merged full-range fixes (read-only).
Checks the adjudicated fixes' invariants against the merged
dataset/state_polygons.json, plus a sample of generic carves.
Run with the venv python.
"""
import json
import os
from shapely.geometry import shape
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["states"]


def active(entry, year):
    if year < entry["start"] or year >= entry["end"]:
        return None
    g = entry.get("geometry")
    for c in sorted(entry.get("changes", []), key=lambda c: c["year"]):
        if c["year"] <= year:
            g = c.get("geometry")
        else:
            break
    return shape(g) if g else None


def name_active(by_name, name, year):
    gs = []
    for e in by_name.get(name, []):
        g = active(e, year)
        if g is not None and not g.is_empty:
            gs.append(g)
    return unary_union(gs) if gs else None


def get_version(entry, vy):
    if vy is None:
        return shape(entry["geometry"])
    for c in entry.get("changes", []):
        if c["year"] == vy:
            return shape(c["geometry"])
    return None


def main():
    states = load(os.path.join(DS, "state_polygons.json"))
    assert len(states) == 441
    by_name = {}
    idx = {}
    for e in states:
        by_name.setdefault(e["name"], []).append(e)
        idx[(e["name"], e["start"], e["end"])] = e
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        print(f"{'PASS' if cond else 'FAIL'}  {label} {detail}")
        ok = ok and cond

    # --- 汉中+安康 union (rebuild from county files)
    hz_parts = []
    for fn in ("counties/pref_610700_full.json",
               "counties/pref_610900_full.json"):
        with open(os.path.join(BASE, fn), encoding="utf-8") as f:
            cj = json.load(f)
        feats = cj["features"] if isinstance(cj, dict) else cj
        for ft in feats:
            g = shape(ft["geometry"])
            if not g.is_empty:
                hz_parts.append(g)
    hz = unary_union(hz_parts)
    bw = idx[("北魏", 386, 534)]
    ch439 = get_version(bw, 439)
    ch451 = get_version(bw, 451)
    check("北魏_439 excludes 汉中+安康",
          ch439.intersection(hz).area < 0.01,
          f"(overlap {ch439.intersection(hz).area:.2f})")
    check("北魏_439 area 134.62 (= 146.45 - 汉中 4.87 - 宕昌 3.64 - "
          "后仇池 2.68 - other 0.64)",
          abs(ch439.area - 134.62) < 0.1,
          f"(got {ch439.area:.2f})")
    check("北魏 new change 451 exists and = 140.24 (= 146.45 - 宕昌 3.64 "
          "- other 2.57; includes 汉中, excludes 宕昌)",
          ch451 is not None and abs(ch451.area - 140.24) < 0.1,
          f"(got {ch451.area:.2f} if present)")
    check("北魏_451 includes 汉中+安康",
          ch451 is not None and ch451.intersection(hz).area > 4.5,
          f"(overlap {ch451.intersection(hz).area:.2f})")
    check("北魏_451 excludes 宕昌", ch451 is not None and
          ch451.intersection(name_active(by_name, "宕昌", 451)).area < 0.01,
          f"(overlap {ch451.intersection(name_active(by_name, '宕昌', 451)).area:.2f})")
    ls423 = get_version(idx[("刘宋", 420, 479)], 423)
    ov_ls = ch439.intersection(ls423)
    check("北魏_439 ∩ 刘宋_423 = 7.47 (residual (d): 山东徐州 6.80 + "
          "河南东部 0.67; 汉中 is 0)",
          abs(ov_ls.area - 7.47) < 0.1 and ov_ls.intersection(hz).area < 0.01,
          f"(overlap {ov_ls.area:.2f}, of which 汉中 "
          f"{ov_ls.intersection(hz).area:.2f})")

    # --- 后秦-西燕
    hq = idx[("后秦", 384, 417)]
    hq_base = shape(hq["geometry"])
    hq386 = get_version(hq, 386)
    xy = idx[("西燕", 384, 394)]
    xy_base = shape(xy["geometry"])
    check("后秦 base 10.72", abs(hq_base.area - 10.72) < 0.1,
          f"(got {hq_base.area:.2f})")
    check("后秦 base ∩ 西燕 base = 0",
          hq_base.intersection(xy_base).area < 0.01,
          f"(overlap {hq_base.intersection(xy_base).area:.2f})")
    check("后秦 new change 386 = 16.16",
          hq386 is not None and abs(hq386.area - 16.16) < 0.1,
          f"(got {hq386.area:.2f} if present)")

    # --- 吐谷浑-成汉 (松潘)
    ch = idx[("成汉", 304, 347)]
    ch334 = get_version(ch, 334)
    check("成汉_334 restored to 90.39", abs(ch334.area - 90.39) < 0.1,
          f"(got {ch334.area:.2f})")
    t329 = name_active(by_name, "吐谷浑", 329)
    t414 = name_active(by_name, "吐谷浑", 414)
    t500 = name_active(by_name, "吐谷浑", 500)
    ch314 = get_version(ch, 314)
    patch = t329.intersection(ch314) if False else None
    # patch = (original 吐谷浑@329) ∩ 成汉_314; recompute from the backup
    orig = load(os.path.join(DS, "state_polygons_pre_overlap_full_merge.json"))
    obn = {}
    for e in orig:
        obn.setdefault(e["name"], []).append(e)
    ot329 = name_active(obn, "吐谷浑", 329)
    och314 = None
    for e in obn["成汉"]:
        for c in e.get("changes", []):
            if c["year"] == 314:
                och314 = shape(c["geometry"])
    patch = ot329.intersection(och314)
    # keep only the real polygon (drop zero-area slivers)
    from shapely import make_valid
    if patch.geom_type == "GeometryCollection":
        parts = [p for p in patch.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and p.area > 1e-6]
        patch = unary_union(parts)
    check("松潘 patch removed from 吐谷浑@329",
          t329.intersection(patch).area < 0.01,
          f"(overlap {t329.intersection(patch).area:.2f})")
    check("松潘 patch present in 吐谷浑@414",
          t414.intersection(patch).area > 2.7,
          f"(overlap {t414.intersection(patch).area:.2f} of 2.78)")
    check("松潘 patch present in 吐谷浑@500",
          t500.intersection(patch).area > 2.7,
          f"(overlap {t500.intersection(patch).area:.2f} of 2.78)")
    check("成汉_334 ∩ 吐谷浑@334 = 0 (成汉 holds 松潘 334-347)",
          ch334.intersection(name_active(by_name, "吐谷浑", 334)).area < 0.01,
          f"(overlap {ch334.intersection(name_active(by_name, '吐谷浑', 334)).area:.2f})")
    # 414 changes exist in both 吐谷浑 entries?
    n414 = sum(1 for e in by_name["吐谷浑"]
               if any(c["year"] == 414 for c in e.get("changes", [])))
    check("吐谷浑 has 414 changes in both entries", n414 == 2,
          f"(found {n414})")

    # --- 代国
    dai = name_active(by_name, "代国", 350)
    hz329 = get_version(idx[("后赵", 319, 351)], 329)
    qy352 = get_version(idx[("前燕", 337, 370)], 352)
    qq370 = get_version(idx[("前秦", 351, 394)], 370)
    check("后赵_329 ∩ 代国 = 0", hz329.intersection(dai).area < 0.01,
          f"(overlap {hz329.intersection(dai).area:.2f})")
    check("前燕_352 ∩ 代国 = 0", qy352.intersection(dai).area < 0.01,
          f"(overlap {qy352.intersection(dai).area:.2f})")
    check("前秦_370 ∩ 代国 = 0", qq370.intersection(dai).area < 0.01,
          f"(overlap {qq370.intersection(dai).area:.2f})")

    # --- 蜀/燕 slice jumps
    shu02 = shape(idx[("蜀国", -1046, -476)]["geometry"])
    shu03 = shape(idx[("蜀国", -1000, -316)]["geometry"])
    check("蜀 -476 jump = 0 (P02 base == P03 base)",
          shu02.symmetric_difference(shu03).area < 0.05,
          f"(P02 {shu02.area:.2f} vs P03 {shu03.area:.2f}, "
          f"symdiff {shu02.symmetric_difference(shu03).area:.2f})")
    yan02_660 = get_version(idx[("燕国", -1046, -476)], -660)
    yan03_base = shape(idx[("燕国", -1046, -222)]["geometry"])
    yan03_300 = get_version(idx[("燕国", -1046, -222)], -300)
    check("燕 -476 jump ~0 (P02 -660 == P03 base)",
          yan02_660.symmetric_difference(yan03_base).area < 0.1,
          f"(P02 -660 {yan02_660.area:.2f} vs P03 base {yan03_base.area:.2f}, "
          f"symdiff {yan02_660.symmetric_difference(yan03_base).area:.2f})")
    check("燕 P03 -300 = 22.53 (= 24.16 - 中山国 1.63, which held its land "
          "until -296)",
          abs(yan03_300.area - 22.53) < 0.2,
          f"(got {yan03_300.area:.2f})")
    check("燕 P03 -300 ∩ 中山国@-300 = 0",
          yan03_300.intersection(name_active(by_name, "中山国", -300)).area < 0.01,
          f"(overlap {yan03_300.intersection(name_active(by_name, '中山国', -300)).area:.2f})")

    # --- sample generic carves (from the merged data)
    tang640 = get_version(idx[("唐朝", 618, 907)], 640)
    xue = name_active(by_name, "薛延陀", 640)
    check("唐_640 ∩ 薛延陀@640 = 0", tang640.intersection(xue).area < 0.01,
          f"(overlap {tang640.intersection(xue).area:.2f})")
    qing1644 = get_version(idx[("清", 1636, 1912)], 1644)
    dashun = name_active(by_name, "大顺", 1644)
    check("清_1644 ∩ 大顺 = 0", qing1644.intersection(dashun).area < 0.01,
          f"(overlap {qing1644.intersection(dashun).area:.2f})")
    jin1141 = get_version(idx[("金", 1115, 1234)], 1141)
    xixia = name_active(by_name, "西夏", 1141)
    check("金_1141 ∩ 西夏@1141 = 0", jin1141.intersection(xixia).area < 0.01,
          f"(overlap {jin1141.intersection(xixia).area:.2f})")
    yuan_base = shape(idx[("元", 1271, 1368)]["geometry"])
    nansong1235 = get_version(idx[("南宋", 1127, 1279)], 1235)
    check("元 base ∩ 南宋_1235 = 0",
          yuan_base.intersection(nansong1235).area < 0.01,
          f"(overlap {yuan_base.intersection(nansong1235).area:.2f})")

    print(f"\n{'ALL VALIDATION CHECKS PASS' if ok else 'SOME CHECKS FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
