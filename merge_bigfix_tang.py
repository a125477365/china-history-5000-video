#!/usr/bin/env python3
"""Bigfix merge 1: Tang dynasty (C1 F1 + C2 A1/B5).
Run: python3 merge_bigfix_tang.py  (refuses to run twice)
Report: dataset/TERRITORY_TANG_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "dataset", "TERRITORY_TANG_MERGE_REPORT.md")


def main():
    data = load_polys()
    tm = load_tm()
    tang = get_entry(data, "唐朝", 618, 907)
    old_base = base_geom(tang)
    old619 = change_geom(tang, 619)
    old621 = change_geom(tang, 621)
    old623 = change_geom(tang, 623)
    old628 = change_geom(tang, 628)
    assert abs(old_base.area - 122.71) < 0.05, "Tang base already changed? %.2f" % old_base.area
    assert not any(c["year"] == 622 for c in tang["changes"]), "622 change already exists"
    nx_counties = []
    for f in load_counties():
        if str(f["properties"]["adcode"]).startswith("64"):
            from shapely.geometry import shape as _sh
            if old_base.intersection(_sh(f["geometry"])).area > 0.01:
                nx_counties.append(f["properties"]["name"])
    print("Ningxia counties in Tang base:", nx_counties)
    print("PT Guyuan in base:", point_in(old_base, 106.27, 36.02),
          "PT Lingwu in base:", point_in(old_base, 106.32, 38.10),
          "PT Wuzhong in base:", point_in(old_base, 106.20, 37.99))
    guyuan = counties_union([("PREF:6404",)])
    lingwu = counties_union([("灵武市",)])
    print("Guyuan area %.2f in-base %.2f; Lingwu area %.2f in-base %.2f"
          % (guyuan.area, old_base.intersection(guyuan).area,
             lingwu.area, old_base.intersection(lingwu).area))
    longdong = counties_union([("PREF:6210",), ("PREF:6208",), ("PREF:6205",)])
    hexi = counties_union([("PREF:6209",), ("PREF:6207",), ("PREF:6206",),
                           ("PREF:6203",), ("CITY:嘉峪关市",)])
    print("Longdong %.2f Hexi %.2f" % (longdong.area, hexi.area))
    assert longdong.difference(old_base).area < 0.05, "Longdong not in old base"
    assert hexi.difference(old_base).area < 0.05, "Hexi not in old base"
    base_shaanxi = clean(old_base.intersection(province_geom("陕西省")))
    base_shanxi = clean(old_base.intersection(province_geom("山西省")))
    print("base∩Shaanxi %.2f base∩Shanxi %.2f" % (base_shaanxi.area, base_shanxi.area))
    new_base = clean(unary_union([base_shaanxi, base_shanxi, longdong, guyuan]))
    assert 34 < new_base.area < 39, "new base %.2f outside 35-38" % new_base.area
    assert guyuan.difference(new_base).area < 0.01
    assert longdong.difference(new_base).area < 0.01
    assert base_shaanxi.difference(new_base).area < 0.01
    assert base_shanxi.difference(new_base).area < 0.01
    assert new_base.intersection(province_geom("四川省")).area < 0.01
    assert new_base.intersection(province_geom("重庆市")).area < 0.01
    assert new_base.intersection(lingwu).area < 0.01, "Lingwu still in new base!"
    print("Tang base: %.2f -> %.2f" % (old_base.area, new_base.area))
    luoyi = clean(old619.difference(old_base))
    print("Luoyi addition (619-618): %.2f" % luoyi.area)
    new619 = clean(unary_union([new_base, luoyi, hexi]))
    for g, nm in [(new_base, "new base"), (luoyi, "Luoyi"), (hexi, "Hexi")]:
        assert g.difference(new619).area < 0.01, "%s missing in new619" % nm
    print("Tang 619: %.2f -> %.2f" % (old619.area, new619.area))
    gain621 = clean(old621.difference(old619))
    print("621 gains (old621-old619): %.2f" % gain621.area)
    sichuan_part = clean(old_base.intersection(
        unary_union([province_geom("四川省"), province_geom("重庆市")])))
    print("Bashu part (old base ∩ Sichuan+Chongqing): %.2f" % sichuan_part.area)
    new621 = clean(unary_union([new619, gain621, province_geom("湖北省"),
                                province_geom("湖南省"), sichuan_part]))
    for g, nm in [(new619, "new619"), (gain621, "621 gains"),
                  (province_geom("湖北省"), "Hubei"), (province_geom("湖南省"), "Hunan"),
                  (sichuan_part, "Bashu")]:
        assert g.difference(new621).area < 0.01, "%s missing in new621" % nm
    print("Tang 621: %.2f -> %.2f" % (old621.area, new621.area))
    gain623 = clean(old623.difference(old621))
    print("623 gains (old623-old621): %.2f" % gain623.area)
    yunnan_e = counties_union([("PREF:5301",), ("PREF:5303",), ("PREF:5304",)])
    guizhou_e = counties_union([("PREF:5206",), ("PREF:5226",)])
    print("East Yunnan %.2f East Guizhou %.2f" % (yunnan_e.area, guizhou_e.area))
    tmp = clean(unary_union([new621, gain623]))
    tmp = clean(tmp.difference(province_geom("云南省")))
    tmp = clean(tmp.difference(province_geom("贵州省")))
    new622 = clean(unary_union([tmp, yunnan_e, guizhou_e]))
    assert yunnan_e.difference(new622).area < 0.01
    assert guizhou_e.difference(new622).area < 0.01
    assert new622.intersection(province_geom("云南省")).area < yunnan_e.area + 0.05
    assert new622.intersection(province_geom("贵州省")).area < guizhou_e.area + 0.05
    assert new621.difference(new622).area < 0.01, "new622 loses new621 land"
    print("Tang 623->622: %.2f -> %.2f" % (old623.area, new622.area))
    gain628 = clean(old628.difference(old623))
    print("628 gains (old628-old623): %.2f" % gain628.area)
    new628 = clean(unary_union([new622, gain628]))
    assert new622.difference(new628).area < 0.01
    assert gain628.difference(new628).area < 0.01
    print("Tang 628: %.2f -> %.2f" % (old628.area, new628.area))
    assert point_in(new628, 108.79, 37.59), "Xiazhou not in new628"
    assert point_in(new628, 106.32, 38.10), "Lingzhou not in new628"
    set_base(tang, new_base)
    set_change(tang, 619, new619)
    set_change(tang, 621, new621)
    del_change(tang, 623)
    set_change(tang, 622, new622)
    set_change(tang, 628, new628)
    tang["note"] = (tang.get("note") or "") + (
    " 基底 122.71→%.2f (陕西 16.29+山西 13.88+陇东 5.23+固原 1.06);"
    " 619 加河西五郡; 621 加萧铣故地湖北/湖南/四川; 623 改 622 年 (岭南冯盎降,"
    " 云南缩滇东/贵州缩黔东); 628 加夏州+灵州。只用已有几何并集/差集。"
    " 详见 dataset/TERRITORY_TANG_MERGE_REPORT.md。" % new_base.area)
    save_polys(data)
    t = tm_entry(tm, "唐朝", 618)
    t["units"] = ["陕西省", "山西省", "甘肃省", "宁夏回族自治区"]
    t["note"] = (t.get("note") or "") + (
    " 基底已修正为 618 年实控: 陕西省 (除夏州五州, 梁师都) +"
    " 山西省 + 甘肃省陇东 (庆阳/平凉/天水) + 宁夏固原 (原州, 唐属);"
    " 四川属萧铣梁国、河西属李轨凉国、灵州属梁师都, 均不在 618 年基底内。"
    " (注: 旧基底宁夏 1.06 实测为固原五县, 非灵州, 故保留。)")
    tm_set_change(t, 619, ["陕西省", "山西省", "甘肃省", "宁夏回族自治区", "辽宁省", "河北省"],
    "619 年二月擒李轨, 得河西五郡; 罗艺降唐, 得幽州/营州。")
    tm_set_change(t, 621, ["陕西省", "山西省", "甘肃省", "宁夏回族自治区", "辽宁省", "河北省", "山东省",
    "河南省", "安徽省", "江苏省", "湖北省", "湖南省", "四川省", "重庆市"],
    "621 年平萧铣, 得其故地 (湖北/湖南/四川); 平王世充/窦建德, 得河南/山东/河北。")
    tm_set_change(t, 622, ["陕西省", "山西省", "甘肃省", "宁夏回族自治区", "辽宁省", "河北省", "山东省",
    "河南省", "安徽省", "江苏省", "湖北省", "湖南省", "四川省", "重庆市",
    "江西省", "福建省", "浙江省", "广东省", "广西壮族自治区", "海南省",
    "云南省", "贵州省"],
    "622 年冯盎降, 岭南归唐 (原 623 变化改年); 云南仅滇东羁縻、贵州仅黔东。")
    tm_set_change(t, 628, ["陕西省", "山西省", "甘肃省", "宁夏回族自治区", "辽宁省", "河北省", "山东省",
    "河南省", "安徽省", "江苏省", "湖北省", "湖南省", "四川省", "重庆市",
    "江西省", "福建省", "浙江省", "广东省", "广西壮族自治区", "海南省",
    "云南省", "贵州省", "宁夏回族自治区"],
    "628 年灭梁师都, 得朔方/夏州/灵州。")
    save_tm(tm)
    print("RESULT base %.2f 619 %.2f 621 %.2f 622 %.2f 628 %.2f"
          % (new_base.area, new619.area, new621.area, new622.area, new628.area))
    print("RESULT hexi %.2f luoyi %.2f sichuan %.2f yunnan_e %.2f guizhou_e %.2f gain628 %.2f"
          % (hexi.area, luoyi.area, sichuan_part.area, yunnan_e.area, guizhou_e.area, gain628.area))
    print("RESULT nx_counties=%s guyuan_in=%s lingwu_in=%s newbase_lingwu=%s"
          % (nx_counties, point_in(old_base, 106.27, 36.02),
             point_in(old_base, 106.32, 38.10), point_in(new_base, 106.32, 38.10)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
