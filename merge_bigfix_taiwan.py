#!/usr/bin/env python3
"""Bigfix merge 5: 台湾 (C1 民国/C2 A4 南宋/B4 明郑/B1 西汉 + C5 七点复核).
Report: dataset/TERRITORY_TAIWAN_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *
from shapely.geometry import box as sbox


def main():
    data = load_polys()
    tm = load_tm()
    taiwan = province_geom("台湾省")
    print("台湾省 %.2f" % taiwan.area)
    roc = get_entry(data, "中华民国", 1912, 1949)
    oldb = base_geom(roc)
    assert abs(oldb.area - 964.23) < 0.05, "民国 base %.2f" % oldb.area
    newb = clean(oldb.difference(taiwan))
    assert not point_in(newb, 121.56, 25.03), "台北 still in 民国 base"
    assert not point_in(newb, 119.57, 23.57), "澎湖 still in 民国 base"
    set_base(roc, newb)
    print("民国 base: %.2f -> %.2f" % (oldb.area, newb.area))
    old45 = change_geom(roc, 1945)
    new45 = clean(unary_union([newb, taiwan]))
    assert point_in(new45, 121.56, 25.03), "台北 not in 民国1945"
    assert abs(new45.area - old45.area) < 0.05, "民国1945 %.2f vs old %.2f"
    set_change(roc, 1945, new45)
    print("民国 1945: %.2f -> %.2f" % (old45.area, new45.area))
    mainland = clean(taiwan.intersection(sbox(119.9, 18.0, 122.5, 25.5)))
    penghu = clean(taiwan.difference(mainland))
    print("台湾本岛 %.2f 澎湖 %.2f" % (mainland.area, penghu.area))
    assert abs(mainland.area - 3.38) < 0.05, "本岛 %.2f" % mainland.area
    assert penghu.area < 0.05, "澎湖 %.2f" % penghu.area
    ns = get_entry(data, "南宋", 1127, 1279)
    for yr in (None, 1141, 1235, 1253):
        old = base_geom(ns) if yr is None else change_geom(ns, yr)
        new = clean(old.difference(mainland))
        assert not point_in(new, 121.56, 25.03), "台北 in 南宋 %s" % yr
        assert point_in(new, 119.57, 23.57), "澎湖 not in 南宋 %s" % yr
        if yr is None:
            set_base(ns, new)
        else:
            set_change(ns, yr, new)
        print("南宋 %s: %.2f -> %.2f" % (yr or "base", old.area, new.area))
    old1276 = change_geom(ns, 1276)
    assert not point_in(old1276, 121.56, 25.03), "台北 in 南宋1276"
    assert not point_in(old1276, 119.57, 23.57), "澎湖 in 南宋1276 (1276版已失澎湖, 不动)"
    mz = get_entry(data, "明郑（东宁）", 1661, 1683)
    oldb = base_geom(mz)
    assert abs(oldb.area - 3.41) < 0.05, "明郑 base %.2f" % oldb.area
    tainan = clean(mainland.intersection(sbox(120.0, 22.4, 120.7, 23.4)))
    print("台南一带 %.2f" % tainan.area)
    assert abs(tainan.area - 0.53) < 0.05, "台南 %.2f" % tainan.area
    assert point_in(tainan, 120.20, 22.99), "台南 not in 台南一带"
    assert not point_in(tainan, 121.56, 25.03), "台北 in 台南一带"
    set_base(mz, tainan)
    print("明郑 base (1661): %.2f -> %.2f" % (oldb.area, tainan.area))
    set_change(mz, 1662, oldb)
    assert point_in(oldb, 121.56, 25.03), "台北 not in 明郑1662"
    print("明郑 1662 (new, = old base): %.2f" % oldb.area)
    xh = get_entry(data, "西汉", -202, 9)
    old111 = change_geom(xh, -111)
    old110 = change_geom(xh, -110)
    g28 = change_geom(xh, -28)
    parts = list(g28.geoms) if g28.geom_type == "MultiPolygon" else [g28]
    hainan = clean(unary_union([p for p in parts
                                if 108.5 < p.centroid.x < 111.2 and 18.0 < p.centroid.y < 20.2]))
    print("海南主岛 (西汉-28 海南岛部分): %.2f bounds %s"
          % (hainan.area, tuple(round(v, 2) for v in hainan.bounds)))
    assert abs(hainan.area - 3.19) < 0.05, "海南 %.2f" % hainan.area
    new111 = clean(old111.difference(hainan))
    assert not point_in(new111, 110.35, 20.02), "海口 still in 西汉-111"
    assert point_in(old110, 110.35, 20.02), "海口 not in 西汉-110"
    set_change(xh, -111, new111)
    print("西汉 -111: %.2f -> %.2f; -110 kept %.2f" % (old111.area, new111.area, old110.area))
    qing = get_entry(data, "清", 1636, 1912)
    q1895 = change_geom(qing, 1895)
    checks = [
    ("T1 南宋base 台北OUT", not point_in(base_geom(ns), 121.56, 25.03)),
    ("T1b 南宋base 澎湖IN", point_in(base_geom(ns), 119.57, 23.57)),
    ("T2 民国base 台北OUT", not point_in(base_geom(roc), 121.56, 25.03)),
    ("T2b 民国1945 台北IN", point_in(change_geom(roc, 1945), 121.56, 25.03)),
    ("T3 明郑1661 台北OUT/台南IN",
    (not point_in(base_geom(mz), 121.56, 25.03)) and point_in(base_geom(mz), 120.20, 22.99)),
    ("T3b 明郑1662 台北IN", point_in(change_geom(mz, 1662), 121.56, 25.03)),
    ("T4 西汉-111 海口OUT", not point_in(change_geom(xh, -111), 110.35, 20.02)),
    ("T4b 西汉-110 海口IN", point_in(change_geom(xh, -110), 110.35, 20.02)),
    ("T5 清1895 台北OUT", not point_in(q1895, 121.56, 25.03)),
    ("T6 唐base 台北OUT", not point_in(base_geom(get_entry(data, "唐朝", 618, 907)), 121.56, 25.03)),
    ("T7 民国1949 台湾IN", point_in(change_geom(roc, 1949), 121.56, 25.03)),
    ]
    for nm, ok in checks:
        print("CHECK %s: %s" % (nm, "PASS" if ok else "FAIL"))
        assert ok, nm
    roc["note"] = (roc.get("note") or "") + " 基底去台湾 (1912 年台湾属日本, 964.23→960.84); 1945 变化加回台湾。"
    ns["note"] = (ns.get("note") or "") + " base/1141/1235/1253 去台湾本岛 3.38, 保留澎湖 (1171 年后属南宋)。"
    mz["note"] = (mz.get("note") or "") + " 1661 版只含台南一带 0.53; 加 1662 变化得全岛 3.41。"
    xh["note"] = (xh.get("note") or "") + " -111 变化去海南主岛 3.19 (前 110 年正式纳入, -110 版含海南不动)。"
    save_polys(data)
    t = tm_entry(tm, "中华民国", 1912)
    if "台湾省" in t.get("units", []):
        t["units"] = [u for u in t["units"] if u!= "台湾省"]
    t["note"] = (t.get("note") or "") + " 基底去台湾 (1912 年台湾属日本); 1945 年光复台湾。"
    tm_set_change(t, 1945, sorted(set(t.get("units", [])) | {"台湾省"}),
    "1945 年抗战胜利, 台湾光复。")
    t = tm_entry(tm, "南宋", 1127)
    t["note"] = (t.get("note") or "") + " base/1141/1235/1253 去台湾本岛, 保留澎湖。"
    t = tm_entry(tm, "明郑（东宁）", 1661)
    tm_set_change(t, 1662, ["台湾省"], "1662 年郑成功得全台 (1661 年仅台南一带)。")
    t["note"] = (t.get("note") or "") + " 1661 版只含台南一带; 加 1662 变化。"
    t = tm_entry(tm, "西汉", -202)
    t["note"] = (t.get("note") or "") + " -111 变化去海南主岛 (前 110 年正式纳入)。"
    save_tm(tm)
    print("RESULT roc_base %.2f roc1945 %.2f mainland %.2f penghu %.2f tainan %.2f hainan %.2f"
    % (newb.area, new45.area, mainland.area, penghu.area, tainan.area, hainan.area))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
