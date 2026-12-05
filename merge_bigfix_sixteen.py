#!/usr/bin/env python3
"""Bigfix merge 2: 前赵/后赵/后燕/赵国/大西/前凉/后秦.
Run: python3 merge_bigfix_sixteen.py (refuses to run twice)
Report: dataset/TERRITORY_SIXTEEN_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    data = load_polys()
    tm = load_tm()
    qz = get_entry(data, "前赵", 304, 329)
    old = base_geom(qz)
    assert abs(old.area - 16.0) < 0.05, "前赵 base %.2f" % old.area
    lishi = counties_union([("离石区",), ("柳林县",), ("中阳县",), ("方山县",),
                            ("交口县",), ("石楼县",), ("临县",), ("兴县",)])
    assert lishi.difference(old).area < 0.01, "离石 not in old 前赵 base"
    set_base(qz, lishi)
    print("前赵 base: %.2f -> %.2f" % (old.area, lishi.area))
    hz = get_entry(data, "后赵", 319, 351)
    old = base_geom(hz)
    assert abs(old.area - 18.9) < 0.05, "后赵 base %.2f" % old.area
    xiangguo = counties_union([("PREF:1305",), ("PREF:1304",)])
    assert xiangguo.difference(old).area < 0.01, "襄国 not in old 后赵 base"
    set_base(hz, xiangguo)
    print("后赵 base: %.2f -> %.2f" % (old.area, xiangguo.area))
    hy = get_entry(data, "后燕", 384, 407)
    old = base_geom(hy)
    assert abs(old.area - 70.65) < 0.05, "后燕 base %.2f" % old.area
    jzn_lx = counties_union([("PREF:1301",), ("PREF:1305",), ("PREF:1304",),
                             ("定州市",), ("PREF:4105",), ("PREF:2113",),
                             ("PREF:2114",)])
    sliver = jzn_lx.difference(old).area
    print("后燕 border slivers vs old base: %.4f (province-built old borders)" % sliver)
    assert sliver < 0.05, "冀中南+辽西 not in old 后燕 base"
    jzn_lx = clean(jzn_lx.intersection(old))
    set_base(hy, jzn_lx)
    print("后燕 base: %.2f -> %.2f" % (old.area, jzn_lx.area))
    zg = get_entry(data, "赵国", -403, -222)
    remove = counties_union([("PREF:6101",), ("PREF:6104",), ("PREF:6105",),
                             ("PREF:6103",), ("PREF:6110",), ("镇坪县",),
                             ("宁陕县",), ("佛坪县",), ("留坝县",)])
    print("赵国待删关中+汉中北: %.2f" % remove.area)
    vers = [("base", None)] + [("change", c["year"]) for c in zg.get("changes", [])]
    for kind, yr in vers:
        old = base_geom(zg) if yr is None else change_geom(zg, yr)
        new = clean(old.difference(remove))
        drop = old.area - new.area
        assert new.intersection(remove).area < 0.01, "remove left in %s" % yr
        assert 0 <= drop < 8.5, "drop %.2f in %s" % (drop, yr)
        if yr is None:
            set_base(zg, new)
        else:
            set_change(zg, yr, new)
        print("赵国 %s: %.2f -> %.2f (drop %.2f)" % (yr or "base", old.area, new.area, drop))
    assert not point_in(base_geom(zg), 108.94, 34.34), "西安 still in 赵 base"
    assert not point_in(base_geom(zg), 108.71, 34.33), "咸阳 still in 赵 base"
    dx = get_entry(data, "大西", 1644, 1647)
    old = base_geom(dx)
    assert abs(old.area - 91.42) < 0.05, "大西 base %.2f" % old.area
    sichuan = clean(unary_union([province_geom("四川省"), province_geom("重庆市")]))
    assert sichuan.difference(old).area < 0.01, "川渝 not in old 大西 base"
    set_base(dx, sichuan)
    print("大西 base: %.2f -> %.2f" % (old.area, sichuan.area))
    ql = get_entry(data, "前凉", 301, 376)
    oldb = base_geom(ql)
    old324 = change_geom(ql, 324)
    assert abs(old324.area - 175.97) < 0.05, "前凉 324 %.2f" % old324.area
    jimi = counties_union([("高昌区",), ("鄯善县",), ("托克逊县",), ("库车市",),
                           ("焉耆回族自治县",), ("轮台县",), ("尉犁县",), ("和静县",)])
    assert jimi.difference(old324).area < 0.01, "羁縻8县 not in old 前凉324"
    new324 = clean(unary_union([oldb, jimi]))
    assert jimi.difference(new324).area < 0.01
    assert new324.intersection(province_geom("新疆维吾尔自治区")).area < jimi.area + 0.05
    set_change(ql, 324, new324)
    print("前凉 324: %.2f -> %.2f" % (old324.area, new324.area))
    hq = get_entry(data, "后秦", 384, 417)
    old386 = change_geom(hq, 386)
    assert abs(old386.area - 16.16) < 0.05, "后秦 386 %.2f" % old386.area
    qin = get_entry(data, "秦国", -770, -221)
    luoyang = clean(change_geom(qin, -256).difference(change_geom(qin, -272)))
    print("洛阳 (秦-256 minus 秦-272): %.2f" % luoyang.area)
    new400 = clean(unary_union([old386, luoyang]))
    assert luoyang.difference(new400).area < 0.01
    set_change(hq, 400, new400)
    print("后秦 400 (new): %.2f" % new400.area)
    chenggu = county_by_name("城固县")
    new405 = clean(unary_union([new400, chenggu]))
    assert chenggu.difference(new405).area < 0.01
    old405 = change_geom(hq, 405)
    set_change(hq, 405, new405)
    print("后秦 405: %.2f -> %.2f" % (old405.area, new405.area))
    assert point_in(new405, 112.45, 34.62), "洛阳 not in 后秦405"
    assert not point_in(new405, 107.02, 33.07), "汉中 should not be in 后秦405"
    assert not point_in(new405, 109.01, 32.68), "安康 should not be in 后秦405"
    save_polys(data)
    t = tm_entry(tm, "前赵", 304)
    t["units"] = ["离石区", "柳林县", "中阳县", "方山县", "交口县", "石楼县", "临县", "兴县"]
    t["note"] = (t.get("note") or "") + " 基底缩为离石一带 1.49 (304 年刘渊初据离石)。"
    t = tm_entry(tm, "后赵", 319)
    t["units"] = ["邢台市", "邯郸市"]
    t["note"] = (t.get("note") or "") + " 基底缩为襄国/冀南 2.48 (319 年石勒初据襄国)。"
    t = tm_entry(tm, "后燕", 384)
    t["units"] = ["石家庄市", "邢台市", "邯郸市", "定州市", "安阳市", "朝阳市", "葫芦岛市"]
    t["note"] = (t.get("note") or "") + " 基底缩为冀中南+辽西 8.04 (384 年慕容垂初据中山/辽西)。"
    t = tm_entry(tm, "赵国", -403)
    t["note"] = (t.get("note") or "") + " 基底及全部变化删关中五市+汉中北四县 (赵国从未据关中, 关中属秦)。"
    t = tm_entry(tm, "大西", 1644)
    t["units"] = ["四川省", "重庆市"]
    t["note"] = (t.get("note") or "") + " 基底缩为四川+重庆 53.49 (1644 年张献忠只占四川; 旧基底 91.42 含陕西/湖北是错的)。"
    t = tm_entry(tm, "前凉", 301)
    tm_set_change(t, 324, ["甘肃省", "高昌区", "鄯善县", "托克逊县", "库车市",
                            "焉耆回族自治县", "轮台县", "尉犁县", "和静县"],
                  "324 年前凉羁縻西域仅及高昌/鄯善/龟兹/焉耆一带 8 县 (21.12), 非新疆全省 128.03。")
    t = tm_entry(tm, "后秦", 384)
    tm_set_change(t, 400, ["陕西省", "河南省"],
                  "400 年后秦得洛阳 (秦-256 减秦-272 的三川郡 1.07)。")
    tm_set_change(t, 405, ["陕西省", "河南省", "城固县"],
                  "405 年后秦割地收缩: 汉中/安康仅留成固一县 (0.21), 其余割予东晋; 徐州 1.92 删除。")
    save_tm(tm)
    print("RESULT lishi %.2f xiangguo %.2f jzn_lx %.2f sichuan %.2f new324 %.2f new400 %.2f new405 %.2f"
          % (lishi.area, xiangguo.area, jzn_lx.area, sichuan.area, new324.area, new400.area, new405.area))
    print("RESULT luoyang %.2f chenggu %.2f" % (luoyang.area, chenggu.area))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
