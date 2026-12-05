#!/usr/bin/env python3
"""Bigfix merge 4: 北魏/刘宋/南齐/梁/东晋 (C1 汉中451/北魏439/南阳498 + C2 A2/A3/A5/B7).
Report: dataset/TERRITORY_WEISONG_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def main():
    data = load_polys()
    tm = load_tm()
    nyxy = counties_union([("宛城区",), ("邓州市",), ("唐河县",), ("内乡县",),
                           ("淅川县",), ("西峡县",), ("卢氏县",), ("固始县",),
                           ("罗山县",), ("商城县",), ("光山县",), ("息县",),
                           ("潢川县",), ("淮滨县",), ("新县",)])
    shi2 = counties_union([("新野县",), ("商州区",), ("洛南县",), ("丹凤县",),
                           ("郧西县",), ("丹江口市",), ("淅川县",)])
    hzak = counties_union([("PREF:6107",), ("PREF:6109",)])
    xu8 = counties_union([("丰县",), ("沛县",), ("铜山区",), ("睢宁县",),
                          ("邳州市",), ("萧县",), ("砀山县",), ("埇桥区",)])
    print("南阳/信阳15 %.2f 十二郡 %.2f 汉中/安康 %.2f 徐州8县 %.2f"
          % (nyxy.area, shi2.area, hzak.area, xu8.area))
    bw = get_entry(data, "北魏", 386, 534)
    henan = province_geom("河南省")
    liaoning = province_geom("辽宁省")
    shandong = province_geom("山东省")
    old397 = change_geom(bw, 397)
    new397 = clean(old397.difference(henan).difference(liaoning))
    assert new397.intersection(henan).area < 0.01
    assert new397.intersection(liaoning).area < 0.01
    set_change(bw, 397, new397)
    print("北魏 397: %.2f -> %.2f" % (old397.area, new397.area))
    old410 = change_geom(bw, 410)
    new410 = clean(old410.difference(henan).difference(liaoning))
    assert new410.intersection(henan).area < 0.01
    assert new410.intersection(liaoning).area < 0.01
    set_change(bw, 410, new410)
    print("北魏 410: %.2f -> %.2f" % (old410.area, new410.area))
    old436 = change_geom(bw, 436)
    assert old436.equals(change_geom(bw, 397)) or abs(old436.area - old397.area) < 0.01
    liaoxi = clean(change_geom(bw, 439).intersection(liaoning))
    print("辽西走廊 (北魏439∩辽宁): %.2f" % liaoxi.area)
    new436 = clean(unary_union([new410, liaoxi]))
    assert liaoxi.difference(new436).area < 0.01
    set_change(bw, 436, new436)
    print("北魏 436: %.2f -> %.2f" % (old436.area, new436.area))
    old439 = change_geom(bw, 439)
    new439 = clean(old439.difference(shandong).difference(nyxy).difference(xu8))
    assert new439.intersection(shandong).area < 0.01
    assert new439.intersection(nyxy).area < 0.01
    assert new439.intersection(xu8).area < 0.01
    assert point_in(new439, 112.45, 34.62), "洛阳 not in 北魏439"
    assert point_in(new439, 115.78, 33.84), "亳州 not in 北魏439"
    assert point_in(new439, 115.81, 32.89), "阜阳 not in 北魏439"
    assert not point_in(new439, 112.14, 32.68), "邓州(南阳) should not be in 北魏439"
    assert not point_in(new439, 116.93, 34.19), "徐州/萧县 should not be in 北魏439"
    set_change(bw, 439, new439)
    print("北魏 439: %.2f -> %.2f" % (old439.area, new439.area))
    old443 = change_geom(bw, 443)
    new443 = clean(unary_union([new439, old443.difference(old439)]))
    assert new439.difference(new443).area < 0.01
    set_change(bw, 443, new443)
    print("北魏 443: %.2f -> %.2f" % (old443.area, new443.area))
    old451 = change_geom(bw, 451)
    print("北魏 451 (to delete): %.2f; 汉中 in it: %s"
          % (old451.area, point_in(old451, 107.02, 33.07)))
    del_change(bw, 451)
    new469 = clean(unary_union([new443, shandong,
                                counties_union([("PREF:3203",), ("PREF:3413",),
                                                ("PREF:3406",)])]))
    assert point_in(new469, 117.00, 36.65), "济南 not in 北魏469"
    assert point_in(new469, 116.93, 34.19), "徐州 not in 北魏469"
    assert not point_in(new469, 112.14, 32.68), "邓州(南阳) should not be in 北魏469"
    set_change(bw, 469, new469)
    print("北魏 469 (new): %.2f" % new469.area)
    new498 = clean(unary_union([new469, nyxy]))
    assert point_in(new498, 112.14, 32.68), "邓州(南阳) not in 北魏498"
    assert point_in(new498, 114.53, 32.20), "罗山(信阳) not in 北魏498"
    set_change(bw, 498, new498)
    print("北魏 498 (new): %.2f" % new498.area)
    new505 = clean(unary_union([new498, hzak]))
    assert point_in(new505, 107.02, 33.07), "汉中 not in 北魏505"
    assert point_in(new505, 109.01, 32.68), "安康 not in 北魏505"
    set_change(bw, 505, new505)
    print("北魏 505 (new): %.2f" % new505.area)
    ls = get_entry(data, "刘宋", 420, 479)
    old423 = change_geom(ls, 423)
    new423 = clean(unary_union([old423, shandong, nyxy]))
    assert point_in(new423, 117.00, 36.65), "济南 not in 刘宋423"
    assert point_in(new423, 112.14, 32.68), "邓州(南阳) not in 刘宋423"
    assert point_in(new423, 114.53, 32.20), "罗山(信阳) not in 刘宋423"
    set_change(ls, 423, new423)
    print("刘宋 423: %.2f -> %.2f" % (old423.area, new423.area))
    old443 = change_geom(ls, 443)
    new443s = clean(unary_union([old443, shandong, nyxy]))
    assert point_in(new443s, 107.02, 33.07), "汉中 not in 刘宋443"
    set_change(ls, 443, new443s)
    print("刘宋 443: %.2f -> %.2f" % (old443.area, new443s.area))
    old451s = change_geom(ls, 451)
    set_change(ls, 451, new443s)
    print("刘宋 451 set to new443 geometry: %.2f (old %.2f)"
          % (new443s.area, old451s.area))
    old469 = change_geom(ls, 469)
    new469s = clean(unary_union([old469, hzak, nyxy]))
    assert point_in(new469s, 107.02, 33.07), "汉中 not in 刘宋469"
    assert not point_in(new469s, 117.00, 36.65), "济南 should not be in 刘宋469"
    set_change(ls, 469, new469s)
    print("刘宋 469: %.2f -> %.2f" % (old469.area, new469s.area))
    nq = get_entry(data, "南齐", 479, 502)
    oldb = base_geom(nq)
    newb = clean(unary_union([oldb, hzak, nyxy]))
    assert point_in(newb, 107.02, 33.07), "汉中 not in 南齐 base"
    assert point_in(newb, 112.14, 32.68), "邓州(南阳) not in 南齐 base"
    set_base(nq, newb)
    print("南齐 base: %.2f -> %.2f" % (oldb.area, newb.area))
    liang = get_entry(data, "梁", 502, 557)
    oldb = base_geom(liang)
    newb = clean(unary_union([oldb, hzak]))
    assert point_in(newb, 107.02, 33.07), "汉中 not in 梁 base"
    assert not point_in(newb, 112.14, 32.68), "邓州(南阳) should not be in 梁 base"
    set_base(liang, newb)
    print("梁 base: %.2f -> %.2f" % (oldb.area, newb.area))
    set_change(liang, 505, oldb)
    print("梁 505 (new, = old base 216.40): %.2f" % oldb.area)
    dj = get_entry(data, "东晋", 317, 420)
    for yr in (405, 410, 413):
        old = change_geom(dj, yr)
        new = clean(unary_union([old, nyxy, shi2]))
        assert point_in(new, 112.14, 32.68), "邓州(南阳) not in 东晋 %d" % yr
        assert point_in(new, 109.93, 33.87), "商州 not in 东晋 %d" % yr
        assert not point_in(new, 112.45, 34.62), "洛阳 should not be in 东晋 %d" % yr
        set_change(dj, yr, new)
        print("东晋 %d: %.2f -> %.2f" % (yr, old.area, new.area))
    save_polys(data)
    def units(g, thr=1.0):
        return sorted([k for k, v in province_overlap_pg(g).items() if v > thr])
    t = tm_entry(tm, "北魏", 386)
    tm_set_change(t, 439, units(new439), "439 年灭北凉, 但山东属刘宋、南阳/信阳属南朝、徐州属刘宋, 均已删除; 保留河南三镇与辽西走廊。")
    tm_set_change(t, 469, units(new469), "469 年得山东 (刘宋失青州) 与徐州/淮北。")
    tm_set_change(t, 498, units(new498), "498 年得南阳/信阳。")
    tm_set_change(t, 505, units(new505), "505 年得汉中/安康 (此前 451 年转移是错的, 451 变化已删)。")
    t["note"] = (t.get("note") or "") + " 397/410 删河南+辽宁全省包络; 436=新410+辽西走廊; 443=新439+仇池; 451 变化删除。"
    t = tm_entry(tm, "刘宋", 420)
    tm_set_change(t, 423, units(new423), "423 年青州城属宋, 山东全省+南阳/信阳归宋 (上一轮称 423 正确是错的, 按本轮改)。")
    tm_set_change(t, 443, units(new443s), "443 年山东/南阳/信阳/汉中均属宋。")
    tm_set_change(t, 451, units(new443s), "451 年汉中仍属宋 (451 转移撤销, 几何同 443 版)。")
    tm_set_change(t, 469, units(new469s), "469 年失山东 (归北魏), 但汉中/南阳/信阳仍属宋。")
    t = tm_entry(tm, "南齐", 479)
    t["units"] = units(base_geom(nq))
    t["note"] = (t.get("note") or "") + " 基底加汉中/安康+南阳/信阳 (479 年均属南齐)。"
    t = tm_entry(tm, "梁", 502)
    t["units"] = units(base_geom(liang))
    tm_set_change(t, 505, units(oldb), "505 年失汉中/安康 (归北魏), 几何回到旧基底。")
    t["note"] = (t.get("note") or "") + " 基底加汉中/安康 (502 年属梁); 河南 0.02 正确不动 (南阳 498 已失)。"
    t = tm_entry(tm, "东晋", 317)
    for yr in (405, 410, 413):
        tm_set_change(t, yr, units(change_geom(dj, yr)),
    "%d 年加南阳/信阳+十二郡 (新野/商州/洛南/丹凤/郧西/丹江口/淅川)。" % yr)
    save_tm(tm)
    print("RESULT bw397 %.2f bw410 %.2f bw436 %.2f bw439 %.2f bw443 %.2f bw469 %.2f bw498 %.2f bw505 %.2f"
    % (new397.area, new410.area, new436.area, new439.area, new443.area, new469.area, new498.area, new505.area))
    print("RESULT ls423 %.2f ls443 %.2f ls469 %.2f nq %.2f liang %.2f"
    % (new423.area, new443s.area, new469s.area, base_geom(nq).area, base_geom(liang).area))
    return 0
    
    
if __name__ == "__main__":
    raise SystemExit(main())
