#!/usr/bin/env python3
"""Bigfix merge 3: 秦 -230/-228, 魏删 -230 (C4).
秦 -230 = 秦-249 ∪ 韩-249 (韩末版, 韩亡于 -230 无更晚版);
秦 -228 = 新-230 ∪ 赵-230 (已修正版 55.71);
秦 -225/-223: 若旧版已含新-228 则保留, 否则用旧版增量重建.
Report: dataset/TERRITORY_QINWEI_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def main():
    data = load_polys()
    tm = load_tm()
    qin = get_entry(data, "秦国", -770, -221)
    assert not any(c["year"] == -230 for c in qin["changes"]), "-230 already exists"
    q249 = change_geom(qin, -249)
    q256 = change_geom(qin, -256)
    assert point_in(q256, 112.45, 34.62), "洛阳 not in 秦-256 (核对失败)"
    han = get_entry(data, "韩国", -403, -230)
    han230 = change_geom(han, -249)
    print("秦-249 %.2f 韩-249 %.2f" % (q249.area, han230.area))
    new230 = clean(unary_union([q249, han230]))
    assert q249.difference(new230).area < 0.01
    assert han230.difference(new230).area < 0.01
    assert point_in(new230, 112.45, 34.62), "洛阳 not in 秦-230"
    assert point_in(new230, 113.43, 34.60), "新郑 not in 秦-230"
    print("秦 -230 (new): %.2f" % new230.area)
    zhao = get_entry(data, "赵国", -403, -222)
    z230 = change_geom(zhao, -230)
    print("赵-230 (corrected): %.2f" % z230.area)
    new228 = clean(unary_union([new230, z230]))
    assert new230.difference(new228).area < 0.01
    assert z230.difference(new228).area < 0.01
    print("秦 -228 (new): %.2f (old %.2f)" % (new228.area, change_geom(qin, -228).area))
    old228 = change_geom(qin, -228)
    old225 = change_geom(qin, -225)
    old223 = change_geom(qin, -223)
    if new228.difference(old225).area < 0.01:
        new225, new223 = old225, old223
        print("秦 -225/-223 kept as-is (already contain new -228)")
    else:
        new225 = clean(unary_union([new228, old225.difference(old228)]))
        new223 = clean(unary_union([new225, old223.difference(old225)]))
        print("秦 -225 rebuilt %.2f -> %.2f; -223 rebuilt %.2f -> %.2f"
              % (old225.area, new225.area, old223.area, new223.area))
    assert new228.difference(new225).area < 0.01, "new -225 lacks new -228"
    assert new225.difference(new223).area < 0.01, "new -223 lacks new -225"
    for yr, g in [(-230, new230), (-228, new228), (-225, new225), (-223, new223)]:
        assert point_in(g, 112.45, 34.62), "洛阳 not in 秦 %d" % yr
        assert point_in(g, 113.43, 34.60), "新郑 not in 秦 %d" % yr
    assert point_in(new228, 114.48, 38.04), "邯郸 not in 秦-228"
    assert point_in(new228, 114.52, 37.07), "邢台 not in 秦-228"
    assert point_in(new228, 114.57, 40.01), "代地/蔚县 not in 秦-228"
    set_change(qin, -230, new230)
    set_change(qin, -228, new228)
    set_change(qin, -225, new225)
    set_change(qin, -223, new223)
    wei = get_entry(data, "魏国", -403, -225)
    w306 = change_geom(wei, -306)
    w230 = change_geom(wei, -230)
    print("魏 -306 %.2f -230 %.2f; 洛阳 in -306: %s, in -230: %s"
    % (w306.area, w230.area, point_in(w306, 112.45, 34.62),
    point_in(w230, 112.45, 34.62)))
    del_change(wei, -230)
    print("魏 -230 deleted; changes now %s" % [c["year"] for c in wei["changes"]])
    qin["note"] = (qin.get("note") or "") + (
    " 加 -230 变化 (韩故地入秦, 含洛阳/新郑);"
    " -228 重建 (新-230 ∪ 已修正赵-230)。")
    wei["note"] = (wei.get("note") or "") + (
    " 删 -230 变化 (洛阳/新郑 -230 年属秦, 非魏;"
    " -230..-226 年洛阳不再画为魏)。")
    save_polys(data)
    t = tm_entry(tm, "秦国", -770)
    prov230 = sorted(province_overlap_pg(new230).keys())
    prov228 = sorted(province_overlap_pg(new228).keys())
    tm_set_change(t, -230, prov230, "-230 年灭韩, 得韩故地 (洛阳/新郑/上党)。")
    tm_set_change(t, -228, prov228, "-228 年灭赵, 得邯郸/代地; -228 几何已按修正后赵 -230 重建。")
    t = tm_entry(tm, "魏国", -403)
    t["note"] = (t.get("note") or "") + " -230 变化已删 (洛阳属秦)。"
    save_tm(tm)
    print("RESULT qin230 %.2f qin228 %.2f qin225 %.2f qin223 %.2f"
    % (new230.area, new228.area, new225.area, new223.area))
    print("RESULT prov230=%s prov228=%s" % (prov230, prov228))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
