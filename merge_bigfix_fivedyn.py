#!/usr/bin/env python3
"""Bigfix merge 6: 五代河北裸地 + 前蜀汉中 (C3).
三镇 = 石家庄/保定/邢台/邯郸/衡水/安阳/聊城 - 涿州市 (幽云十六州之一).
Report: dataset/TERRITORY_FIVEDYN_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def main():
    data = load_polys()
    tm = load_tm()
    sanzhen = counties_union([("PREF:1301",), ("PREF:1306",), ("PREF:1305",),
                              ("PREF:1304",), ("PREF:1311",), ("PREF:4105",),
                              ("PREF:3715",)])
    zhuozhou = county_by_name("涿州市")
    sanzhen = clean(sanzhen.difference(zhuozhou))
    print("河北三镇 %.2f (涿州 %.2f 已除)" % (sanzhen.area, zhuozhou.area))
    assert abs(sanzhen.area - 8.66) < 0.1, "三镇 %.2f" % sanzhen.area
    hl = get_entry(data, "后梁", 907, 923)
    oldb = base_geom(hl)
    assert abs(oldb.area - 35.42) < 0.05, "后梁 base %.2f" % oldb.area
    print("后梁 changes:", [c["year"] for c in hl.get("changes", [])])
    newb = clean(unary_union([oldb, sanzhen]))
    set_base(hl, newb)
    print("后梁 base: %.2f -> %.2f" % (oldb.area, newb.area))
    c910 = clean(oldb.difference(sanzhen))
    assert not point_in(c910, 114.54, 36.61), "邯郸 still in 后梁910"
    set_change(hl, 910, c910)
    print("后梁 910 (new, = 旧基底-三镇): %.2f" % c910.area)
    jin = get_entry(data, "晋", 896, 923)
    oldb = base_geom(jin)
    assert abs(oldb.area - 16.0) < 0.05, "晋 base %.2f" % oldb.area
    print("晋 changes:", [c["year"] for c in jin.get("changes", [])])
    new910 = clean(unary_union([oldb, sanzhen]))
    assert point_in(new910, 114.54, 36.61), "邯郸 not in 晋910"
    assert point_in(new910, 114.51, 38.04), "石家庄 not in 晋910"
    set_change(jin, 910, new910)
    print("晋 910 (new): %.2f" % new910.area)
    old913 = change_geom(jin, 913)
    new913 = clean(unary_union([new910, old913.difference(oldb)]))
    assert point_in(new913, 114.54, 36.61), "邯郸 not in 晋913"
    set_change(jin, 913, new913)
    print("晋 913: %.2f -> %.2f" % (old913.area, new913.area))
    for nm, st, en, expect in [("后晋", 936, 947, 61.39), ("后汉", 947, 951, 64.93),
                               ("后周", 951, 960, 34.06)]:
        e = get_entry(data, nm, st, en)
        oldb = base_geom(e)
        assert abs(oldb.area - expect) < 0.05, "%s base %.2f" % (nm, oldb.area)
        newb = clean(unary_union([oldb, sanzhen]))
        assert point_in(newb, 114.51, 38.04), "石家庄 not in %s base" % nm
        assert point_in(newb, 115.46, 38.87), "保定 not in %s base" % nm
        set_base(e, newb)
        print("%s base: %.2f -> %.2f" % (nm, oldb.area, newb.area))
        for c in list(e.get("changes", [])):
            oldc = change_geom(e, c["year"])
            newc = clean(unary_union([newb, oldc.difference(oldb)]))
            assert sanzhen.difference(newc).area < 0.01, "三镇 not in %s %d" % (nm, c["year"])
            set_change(e, c["year"], newc)
            print("%s %d: %.2f -> %.2f" % (nm, c["year"], oldc.area, newc.area))
    qs = get_entry(data, "前蜀", 907, 925)
    oldb = base_geom(qs)
    assert abs(oldb.area - 54.95) < 0.05, "前蜀 base %.2f" % oldb.area
    hanzhong = counties_union([("PREF:6107",)])
    print("汉中市 %.2f; 前蜀base内汉中 %.2f"
          % (hanzhong.area, oldb.intersection(hanzhong).area))
    newb = clean(unary_union([oldb, hanzhong]))
    assert hanzhong.difference(newb).area < 0.01
    set_base(qs, newb)
    print("前蜀 base: %.2f -> %.2f" % (oldb.area, newb.area))
    for c in list(qs.get("changes", [])):
        oldc = change_geom(qs, c["year"])
        newc = clean(unary_union([newb, oldc.difference(oldb)]))
        assert hanzhong.difference(newc).area < 0.01
        set_change(qs, c["year"], newc)
        print("前蜀 %d: %.2f -> %.2f" % (c["year"], oldc.area, newc.area))
    liao = get_entry(data, "辽", 907, 1125)
    l936 = change_geom(liao, 936)
    print("辽 936: %.2f; 河北 counties in 辽936:" % l936.area)
    from shapely.geometry import shape as _sh
    for f in load_counties():
        if str(f["properties"]["adcode"]).startswith("13"):
            a = l936.intersection(make_valid(_sh(f["geometry"]))).area
            if a > 0.01:
                print("  河北 %s %.2f" % (f["properties"]["name"], a))
    save_polys(data)
    hl = get_entry(data, "后梁", 907, 923)
    t = tm_entry(tm, "后梁", 907)
    tm_set_change(t, 910, ["山东省", "河南省", "安徽省", "江苏省"],
    "910 年柏乡之战后河北三镇倒向晋, 后梁失河北三镇 (仅余邯郸一带亦失); 915 年邯郸不再双重绘制, 以晋为准。")
    t["note"] = (t.get("note") or "") + " 基底加河北三镇 (907–910 属后梁); 加 910 变化。"
    t = tm_entry(tm, "晋", 896)
    tm_set_change(t, 910, ["山西省", "河北省", "河南省", "陕西省", "内蒙古自治区"],
    "910 年河北三镇归晋。")
    t["note"] = (t.get("note") or "") + " 加 910 变化 (河北三镇); 913 变化重建。"
    for nm, st in [("后晋", 936), ("后汉", 947), ("后周", 951)]:
        t = tm_entry(tm, nm, st)
        t["note"] = (t.get("note") or "") + " 基底补河北中南部 (除幽云十六州)。"
    t = tm_entry(tm, "前蜀", 907)
    t["note"] = (t.get("note") or "") + " 基底/变化补汉中全境 (903 年王建取山南西道)。"
    t = tm_entry(tm, "辽", 907)
    t["note"] = (t.get("note") or "") + " 936 变化只加幽云十六州, 不含河北中南部 (河北 7.08 为幽云/沿边, 北京/涿州/石家庄/保定/邯郸/大同均 OUT)。"
    save_tm(tm)
    print("RESULT sanzhen %.2f" % sanzhen.area)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
