#!/usr/bin/env python3
"""Map three-questions fix (2026-12-03), executed in order Q1 -> Q2 -> Q3.

Q1: 外蒙古补清 1691-1910 (GADM v4.1 蒙古国边界, dataset/gadm41_MNG_0.json).
    - new change 1691 = 1683 change UNION MNG
    - 12 changes after 1691, before 1911 (1720,1724,1759,1851,1853,1860,
      1863,1864,1867,1870,1877,1895) each UNION MNG
    - 1911 change untouched here (Q2 deletes it)
    - 清 note updated (外蒙古 no longer "超出覆盖范围")
Q2: 1911/1912 七省归清.
    - delete 清 1911 change (the 7-province carve); 清 1911-1912 keeps the
      1895 geometry (post-Q1: 1895 UNION MNG)
    - 清 note appended
Q3: 南宋澎湖起始 1127 -> 1171.
    - base minus the 5 澎湖 polygons (centroids 119.44-119.62E, 23.21-23.66N)
    - 1141 change minus the same 5 polygons
    - new change 1171 = old base geometry (with 澎湖, no 台湾本岛, no 钓/彭)
    - event note: 1171年汪大猷屯戍澎湖（乾道七年），澎湖隶晋江县
      (NOT "设巡检司" — that is Yuan 1281)
    - 1235/1253/1276 untouched (after 1171, 澎湖 IN is correct)
    - 南宋 note appended; territory_map.json 南宋 note appended
    - 台湾岛 is NOT added to 南宋 in any year

Also updates dataset/territory_map.json notes for 清 and 南宋.
Writes dataset/state_polygons.json + dataset/territory_map.json once.
Backups: backups/20261203-map-three-q/ (taken before this run).
Report: dataset/MAP_THREE_Q_FIX_REPORT.md (written by this run).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *
from shapely.geometry import box as sbox

KULUN = (106.92, 47.92)
PENGHU_PT = (119.57, 23.57)
TAIPEI = (121.56, 25.03)
HAIKOU = (110.35, 20.02)
Q1_YEARS = [1720, 1724, 1759, 1851, 1853, 1860, 1863, 1864, 1867, 1870, 1877, 1895]
PROV_CENTERS = {
    "桂": (108.79, 23.82), "滇": (101.49, 24.97), "粤": (113.42, 23.31),
    "黔": (106.88, 26.81), "湘": (111.71, 27.61), "陕": (108.87, 35.19),
    "晋": (112.30, 37.57),
}


def main():
    data = load_polys()
    tm = load_tm()
    log = []

    # ---------------- Q1: 外蒙古补清 ----------------
    with open(os.path.join(BASE, "dataset", "gadm41_MNG_0.json"),
              encoding="utf-8") as f:
        gadm = json.load(f)
    assert len(gadm["features"]) == 1, "GADM MNG features != 1"
    mng = shape(gadm["features"][0]["geometry"])
    assert mng.is_valid and not mng.is_empty, "MNG invalid/empty"
    assert abs(mng.area - 184.83) < 0.05, "MNG area %.2f" % mng.area
    log.append("Q1 GADM MNG: valid, area %.2f deg2" % mng.area)

    qing = get_entry(data, "清", 1636, 1912)
    assert [c["year"] for c in qing["changes"]] == [
        1644, 1645, 1647, 1659, 1662, 1678, 1680, 1681, 1683, 1720, 1724,
        1759, 1851, 1853, 1860, 1863, 1864, 1867, 1870, 1877, 1895, 1911], \
        "清 changes unexpected: %s" % [c["year"] for c in qing["changes"]]
    g1683 = change_geom(qing, 1683)
    assert not point_in(g1683, *KULUN), "库伦 in 清1683 (unexpected)"
    g1911_old = change_geom(qing, 1911)
    assert abs(g1911_old.area - 817.74) < 0.05, "清1911 area %.2f" % g1911_old.area
    assert not point_in(g1911_old, *KULUN), "库伦 in 清1911 pre-fix"

    new1691 = clean(unary_union([g1683, mng]))
    assert point_in(new1691, *KULUN), "库伦 not in new 1691"
    set_change(qing, 1691, new1691)
    c1691 = [c for c in qing["changes"] if c["year"] == 1691][0]
    c1691["event"] = "1691年多伦会盟，喀尔喀蒙古归附清"
    c1691["note"] = ""
    log.append("Q1 new change 1691: 1683 (%.2f) UNION MNG (184.83) = %.2f "
               "(overlap 0.29)" % (g1683.area, new1691.area))

    for yr in Q1_YEARS:
        old = change_geom(qing, yr)
        new = clean(unary_union([old, mng]))
        assert point_in(new, *KULUN), "库伦 not in 清%d post-union" % yr
        set_change(qing, yr, new)
        log.append("Q1 change %d: %.2f -> %.2f (UNION MNG)" % (yr, old.area, new.area))
    assert abs(change_geom(qing, 1911).area - 817.74) < 0.05, "1911 changed by Q1!"
    assert [c["year"] for c in qing["changes"]] == [
        1644, 1645, 1647, 1659, 1662, 1678, 1680, 1681, 1683, 1691, 1720,
        1724, 1759, 1851, 1853, 1860, 1863, 1864, 1867, 1870, 1877, 1895,
        1911], "清 changes after Q1"
    log.append("Q1 done: 23 changes (1691 added); 1911 untouched at %.2f"
               % change_geom(qing, 1911).area)

    old_note = qing["note"]
    old_sent = ("外蒙古（喀尔喀 1691 年多伦会盟归附）、外东北（1858/1860 年割让）、"
                "外西北（1864 年割让）均超出文件覆盖范围，未列几何；香港 1842 年割让"
                "仅 0.11 度²，未单列；外蒙古 1911 年宣布独立亦在覆盖范围外。")
    assert old_sent in old_note, "清 note 外蒙古 sentence not found"
    new_sent = ("外蒙古 1691 年多伦会盟归附，1691–1910 年属清：【三问修复 2026-12-03】"
                "新增 1691 年变化（1683 年版 ∪ GADM v4.1 蒙古国边界 "
                "dataset/gadm41_MNG_0.json，184.83 平方度），1691 年之后、1911 年之前"
                "的 12 个变化（1720、1724、1759、1851、1853、1860、1863、1864、1867、"
                "1870、1877、1895）亦各自 ∪ 蒙古国边界；1911 年 12 月外蒙古独立，见"
                "“外蒙古”1911–1949 条目。外东北（1858/1860 年割让）、外西北（1864 年"
                "割让）仍超出文件覆盖范围，未列几何；香港 1842 年割让仅 0.11 度²，"
                "未单列。")
    qing["note"] = old_note.replace(old_sent, new_sent)
    log.append("Q1 清 note: 外蒙古'超出覆盖范围'说法已改")

    # ---------------- Q2: 删清 1911 变化 ----------------
    g1895_new = change_geom(qing, 1895)
    for nm, pt in PROV_CENTERS.items():
        assert point_in(g1895_new, *pt), "%s心 not in 清1895 post-Q1" % nm
    del_change(qing, 1911)
    assert [c["year"] for c in qing["changes"]] == [
        1644, 1645, 1647, 1659, 1662, 1678, 1680, 1681, 1683, 1691, 1720,
        1724, 1759, 1851, 1853, 1860, 1863, 1864, 1867, 1870, 1877, 1895], \
        "清 changes after Q2"
    gov1911 = version_geom(qing, 1911)
    assert abs(gov1911.area - g1895_new.area) < 0.01, \
        "1911 governing %.2f != 1895 %.2f" % (gov1911.area, g1895_new.area)
    for nm, pt in PROV_CENTERS.items():
        assert point_in(gov1911, *pt), "%s心 not in 清1911 governing" % nm
    assert point_in(gov1911, *KULUN), "库伦 not in 清1911 governing (has MNG)"
    qing["note"] = qing["note"] + (
        "【三问修复 2026-12-03 Q2】删除 1911 年变化：1911 年广西、云南、广东、"
        "贵州、湖南、山西、陕西七省军阀管控但仍属中国，不与清分开，清 1911–1912 "
        "年沿用 1895 年版几何（七省在内）。")
    log.append("Q2 清 1911 change deleted; 22 changes left; 1911 governing "
               "geometry = 1895版 %.2f (含七省，含外蒙古——见终报残留)"
               % gov1911.area)

    # ---------------- Q3: 南宋澎湖 1127 -> 1171 ----------------
    ns = get_entry(data, "南宋", 1127, 1279)
    assert [c["year"] for c in ns["changes"]] == [1141, 1235, 1253, 1276], \
        "南宋 changes unexpected"
    old_base = base_geom(ns)
    assert point_in(old_base, *PENGHU_PT), "澎湖 not in 南宋 base pre-fix"
    assert not point_in(old_base, *TAIPEI), "台北 in 南宋 base pre-fix"
    assert point_in(old_base, *HAIKOU), "海口 not in 南宋 base pre-fix"
    parts = list(old_base.geoms) if old_base.geom_type == "MultiPolygon" \
        else [old_base]
    ph_parts = [p for p in parts
                if 119.3 < p.centroid.x < 119.8 and 23.1 < p.centroid.y < 23.8]
    assert len(ph_parts) == 5, "澎湖 parts %d != 5" % len(ph_parts)
    cents = sorted((round(p.centroid.x, 2), round(p.centroid.y, 2))
                   for p in ph_parts)
    assert cents == [(119.44, 23.21), (119.5, 23.36), (119.51, 23.59),
                     (119.59, 23.65), (119.62, 23.56)], "澎湖 centroids %s" % cents
    penghu = clean(unary_union(ph_parts))
    assert abs(penghu.area - 0.0119) < 0.002, "澎湖 area %.4f" % penghu.area
    # cross-check: 台湾省几何切出的澎湖部分应与这 5 个多边形一致
    tw = province_geom("台湾省")
    mainland = clean(tw.intersection(sbox(119.9, 18.0, 122.5, 25.5)))
    penghu_tw = clean(tw.difference(mainland))
    assert abs(penghu.intersection(penghu_tw).area - penghu.area) < 1e-6, \
        "台湾省澎湖部分与南宋 base 澎湖不一致"
    log.append("Q3 澎湖: 5 polygons, area %.4f, centroids %s; 与台湾省几何切出"
               "的澎湖部分一致" % (penghu.area, cents))

    old_1141 = change_geom(ns, 1141)
    parts1141 = list(old_1141.geoms) if old_1141.geom_type == "MultiPolygon" \
        else [old_1141]
    cents1141 = sorted((round(p.centroid.x, 2), round(p.centroid.y, 2))
                       for p in parts1141
                       if 119.3 < p.centroid.x < 119.8
                       and 23.1 < p.centroid.y < 23.8)
    assert cents1141 == cents, "1141 澎湖 centroids differ: %s" % cents1141
    new_base = clean(old_base.difference(penghu))
    new_1141 = clean(old_1141.difference(penghu))
    assert not point_in(new_base, *PENGHU_PT), "澎湖 still in new base"
    assert not point_in(new_1141, *PENGHU_PT), "澎湖 still in new 1141"
    assert not point_in(new_base, *TAIPEI), "台北 in new base"
    assert point_in(new_base, *HAIKOU), "海口 not in new base"
    assert abs(new_base.area - (old_base.area - penghu.area)) < 0.01
    assert abs(new_1141.area - (old_1141.area - penghu.area)) < 0.01
    log.append("Q3 base %.2f -> %.2f; 1141 %.2f -> %.2f (各减澎湖 %.4f)"
               % (old_base.area, new_base.area, old_1141.area, new_1141.area,
                  penghu.area))

    set_change(ns, 1171, old_base)
    c1171 = [c for c in ns["changes"] if c["year"] == 1171][0]
    c1171["event"] = "1171年汪大猷屯戍澎湖（乾道七年），澎湖隶晋江县"
    c1171["note"] = ""
    assert point_in(change_geom(ns, 1171), *PENGHU_PT), "澎湖 not in 1171"
    assert not point_in(change_geom(ns, 1171), *TAIPEI), "台北 in 1171"
    set_base(ns, new_base)
    set_change(ns, 1141, new_1141)
    assert [c["year"] for c in ns["changes"]] == [1141, 1171, 1235, 1253, 1276]
    for yr in (1235, 1253, 1276):
        assert point_in(change_geom(ns, yr), *PENGHU_PT), \
            "澎湖 not in 南宋%d (should be IN, post-1171)" % yr
        assert not point_in(change_geom(ns, yr), *TAIPEI), \
            "台北 in 南宋%d" % yr
    ns["note"] = ns["note"] + (
        "【三问修复 2026-12-03 Q3】base/1141 去澎湖（1171 年前不属南宋）；新增 "
        "1171 年变化：1171 年汪大猷屯戍澎湖（乾道七年），澎湖隶晋江县（几何为 base "
        "原版，含澎湖、已去台湾本岛、已剔钓/彭）；1235/1253/1276 变化在 1171 年"
        "之后，含澎湖不动。台湾岛任何年份均不属南宋。来源：《宋史》卷400、楼钥"
        "《攻愧集·汪大猷行状》、赵汝适《诸蕃志》。")
    log.append("Q3 done: changes [1141,1171,1235,1253,1276]; 1171 area %.2f "
               "(= old base)" % change_geom(ns, 1171).area)

    # ---------------- territory_map.json notes ----------------
    t_qing = tm_entry(tm, "清", 1636)
    old_tq = ("按 period 文件的 territory_provinces（31 个省级单位）照录；全盛疆域还"
              "包括外蒙古、外东北、外西北等地，已超出文件覆盖范围，仅在注中说明；"
              "1895 年《马关条约》割让台湾，故列该年 changes（去台湾省）。")
    assert old_tq in t_qing["note"], "tm 清 note not found"
    t_qing["note"] = t_qing["note"].replace(
        old_tq,
        "按 period 文件的 territory_provinces（31 个省级单位）照录；全盛疆域还包括"
        "外蒙古（1691–1910 年属清，几何已补：1691 年变化 ∪ GADM 蒙古国边界；1911 "
        "年独立见“外蒙古”条目）、外东北、外西北等地（已超出文件覆盖范围，仅在注"
        "中说明）；1895 年《马关条约》割让台湾，故列该年 changes（去台湾省）。")
    t_ns = tm_entry(tm, "南宋", 1127)
    t_ns["note"] = t_ns["note"] + " base/1141去澎湖（1171年前不属南宋），1171年起含澎湖。"
    log.append("territory_map.json notes updated for 清 and 南宋")

    save_polys(data)
    save_tm(tm)
    print("\n".join(log))
    with open(os.path.join(BASE, "dataset", "MAP_THREE_Q_FIX_REPORT.md"),
              "w", encoding="utf-8") as f:
        f.write("# 地图三问修复记录 (2026-12-03)\n\n")
        for line in log:
            f.write("- %s\n" % line)
    print("saved state_polygons.json + territory_map.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
