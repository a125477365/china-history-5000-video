#!/usr/bin/env python3
"""Bigfix merge 8: 26 new entries (隋末群雄21 + 日本 + 北元 + 代国 + 高句丽/夫余续接)
+ 辽改名 (907->916, 若 base 即 907-916 契丹本部) + TM 辽/东突厥/吐谷浑同步.
Spec: new_entries_geometry_spec.json. Report: dataset/TERRITORY_NEW_ENTRIES_MERGE_REPORT.md
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *
from shapely.geometry import mapping


def main():
    data = load_polys()
    tm = load_tm()
    assert len(data["states"]) == 446, "polygons total %d" % len(data["states"])
    spec = json.load(open(os.path.join(BASE, "new_entries_geometry_spec.json"),
                          encoding="utf-8"))
    entries = spec["entries"]
    assert len(entries) == 26, len(entries)
    geoms = {}
    for e in entries[:21]:
        nm = e["name"]
        assert not any(s["name"] == nm and s["start"] == e["start"]
                       for s in data["states"]), "duplicate %s" % nm
        if nm == "秦（薛仁杲）":
            continue
        specs = []
        for c in e["key_counties"]:
            if c in ("北京市", "天津市", "上海市", "重庆市"):
                specs.append(("PROV:" + c,))
            elif nm == "秦（薛举）" and c == "城关区":
                specs.append((c, "62"))
            else:
                specs.append((c,))
        g = counties_union(specs)
        geoms[nm] = g
        print("群雄 %-10s %d-%d area %.2f (%d 县)"
              % (nm, e["start"], e["end"], g.area, len(e["key_counties"])))
    geoms["秦（薛仁杲）"] = geoms["秦（薛举）"]
    print("秦（薛仁杲） = 秦（薛举） geometry, area %.2f" % geoms["秦（薛仁杲）"].area)
    taiwan = province_geom("台湾省")
    geoms["日本"] = taiwan
    print("日本 1895-1945 = 台湾省 %.2f" % taiwan.area)
    assert abs(taiwan.area - 3.39) < 0.05
    waimeng = get_entry(data, "外蒙古", 1911, 1949)
    waimeng_g = base_geom(waimeng)
    print("外蒙古 base %.2f" % waimeng_g.area)
    assert abs(waimeng_g.area - 184.83) < 0.05
    by = [e for e in entries if e["name"] == "北元"][0]
    by_g = counties_union([(c,) for c in by["key_counties"]])
    geoms["北元"] = clean(unary_union([waimeng_g, by_g]))
    assert by_g.difference(geoms["北元"]).area < 0.01
    assert waimeng_g.difference(geoms["北元"]).area < 0.01
    print("北元 1368-1402 = 外蒙古 %.2f + 10县 %.2f -> %.2f"
          % (waimeng_g.area, by_g.area, geoms["北元"].area))
    dg = [e for e in entries if e["name"] == "代国（赵嘉）"][0]
    zhao = get_entry(data, "赵国", -403, -222)
    z230 = change_geom(zhao, -230)
    dg_union = counties_union([(c,) for c in dg["key_counties"]])
    dg_inter = clean(z230.intersection(dg_union))
    print("代国: 县并集 %.2f; 赵-230∩县并集 %.2f; 交集占并集 %.1f%%"
          % (dg_union.area, dg_inter.area, 100 * dg_inter.area / dg_union.area))
    geoms["代国（赵嘉）"] = dg_inter
    assert dg_inter.area > 0.5, "代国 too small"
    gj = [e for e in entries if e["name"] == "高句丽"][0]
    gj_old = get_entry(data, "高句丽", -37, 220)
    gj220 = change_geom(gj_old, 56)
    gj_new = counties_union([(c,) for c in gj["key_counties"]])
    geoms["高句丽"] = clean(unary_union([gj220, gj_new]))
    assert gj220.difference(geoms["高句丽"]).area < 0.01
    print("高句丽 220-668 = 56版 %.2f + 25县 %.2f -> %.2f"
          % (gj220.area, gj_new.area, geoms["高句丽"].area))
    fy = [e for e in entries if e["name"] == "夫余"][0]
    fy_old = get_entry(data, "夫余", -200, 220)
    fy220 = base_geom(fy_old)
    fy_new = counties_union([(c,) for c in fy["key_counties"]])
    geoms["夫余"] = clean(unary_union([fy220, fy_new]))
    assert fy220.difference(geoms["夫余"]).area < 0.01
    print("夫余 220-494 = 原base %.2f + 24县 %.2f -> %.2f"
          % (fy220.area, fy_new.area, geoms["夫余"].area))
    kinds = {"日本": "provinces", "北元": "mixed", "高句丽": "mixed", "夫余": "mixed"}
    for e in entries:
        nm = e["name"]
        g = geoms[nm]
        kind = kinds.get(nm, "counties")
        note = ("【大修2026-12-01 新增】%s, %s, 都城 %s; 来源 %s; 疆域 %s。"
        % (e["founder"], e["notes"], e["capital"], e["source"], e["territory"]))
        data["states"].append({
        "name": nm, "start": e["start"], "end": e["end"], "kind": kind,
        "geometry": mapping(clean(g)), "changes": [], "note": note})
        print("ADD polygons (%s, %d, %d) kind=%s area %.2f"
        % (nm, e["start"], e["end"], kind, g.area))
    data["total"] = len(data["states"])
    assert data["total"] == 472, data["total"]
    save_polys(data)
    print("polygons total now", data["total"])
    liao = get_entry(data, "辽", 907, 1125)
    lb = base_geom(liao)
    l913 = change_geom(liao, 913)
    l911 = change_geom(liao, 911)
    print("辽 base %.2f; 911 %.2f; 913 %.2f; base==913: %s; base==911: %s"
    % (lb.area, l911.area, l913.area, lb.equals(l913), lb.equals(l911)))
    if lb.equals(l913):
        liao["start"] = 916
        del_change(liao, 911)
        del_change(liao, 913)
        print("辽 BRANCH A: base 即 913 版 (907-916 契丹本部), 起年改为 916; 删 911/913 变化 (均 <916, 913 与基底重复)")
        liao_branch = "A-rename-916"
    else:
        set_change(liao, 916, l913)
        print("辽 BRANCH B: base (%.2f) 与 913 (%.2f) 有别, 加 916 变化 (=913 几何); 起年保留 907"
        % (lb.area, l913.area))
        liao_branch = "B-add-916"
    liao["note"] = (liao.get("note") or "") + (
    " merged 起年 916; 911 列入 ignored (governing 为 913)。"
    " 本批分支 %s。" % liao_branch)
    save_polys(data)
    import bisect
    starts = [s["start"] for s in tm["states"]]
    assert starts == sorted(starts), "TM not sorted"
    for e in entries:
        nm = e["name"]
        kind = {"日本": "provinces", "北元": "mixed",
        "高句丽": "mixed", "夫余": "mixed"}.get(nm, "counties")
        units = ["台湾省"] if nm == "日本" else list(e["key_counties"])
        row = {"name": nm, "start": e["start"], "kind": kind, "units": units,
        "note": ("【大修2026-12-01 新增】%s, 都城 %s; 来源 %s; 疆域 %s。"
        % (e["founder"], e["capital"], e["source"], e["territory"]))}
        pos = bisect.bisect_right([s["start"] for s in tm["states"]], e["start"])
        tm["states"].insert(pos, row)
        print("ADD TM (%s, %d) kind=%s units=%d" % (nm, e["start"], kind, len(units)))
    tm["total"] = len(tm["states"])
    assert tm["total"] == 469, tm["total"]
    t = tm_entry(tm, "辽", 907)
    t["start"] = 916
    t["note"] = (t.get("note") or "") + (
    " 行起点 907→916 (merged 起年 916, 契丹建国);"
    " 911 变化列入 ignored, governing 为 913。")
    print("TM 辽行 907->916; changes:", [c["year"] for c in t.get("changes", [])])
    t = tm_entry(tm, "东突厥", 552)
    print("TM 东突厥行 changes:", [c["year"] for c in t.get("changes", [])])
    t["start"] = 583
    t["note"] = (t.get("note") or "") + (
    " 行起点 552→583 (merged 起年 583); governing 变化为 581,"
    " 555/577 已在跨度外 (ignored)。")
    if any(c["year"] in (555, 577) for c in t.get("changes", [])):
        t["changes"] = [c for c in t.get("changes", []) if c["year"] not in (555, 577)]
        print("TM 东突厥行 555/577 变化已删")
    th1 = get_entry(data, "吐谷浑", 313, 663)
    th2 = get_entry(data, "吐谷浑", 329, 589)
    print("吐谷浑 (313,663) changes:", [c["year"] for c in th1.get("changes", [])])
    print("吐谷浑 (329,589) changes:", [c["year"] for c in th2.get("changes", [])],
    "405==base:", base_geom(th2).equals(change_geom(th2, 405)))
    assert [c["year"] for c in th1.get("changes", [])] == [329, 414, 500]
    assert not any(c["year"] in (371, 405) for c in th1.get("changes", []))
    print("吐谷浑确认: (313,663) 无 371/405 变化; (329,589) 已废弃不用, 不动")
    t = tm_entry(tm, "吐谷浑", 313)
    t["note"] = (t.get("note") or "") + (
    " (313,663) 条目 changes 为 [329,414,500], 无 371/405 断点;"
    " (329,589) 条目已废弃 (其 405 变化与基底相同, 无实际变化), 不动。")
    save_tm(tm)
    print("RESULT liao_branch=%s tm_total=%d" % (liao_branch, tm["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
