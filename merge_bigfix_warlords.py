#!/usr/bin/env python3
"""Bigfix merge 7: 军阀内蒙古示意改为察绥/热河 (C1).
晋系 -> 察哈尔+绥远; 奉系 -> 热河+察哈尔; 国民军(冯玉祥) -> 察哈尔+绥远+热河.
内蒙古全省包络先减去, 再并回指定区域 (指定区多为内蒙古自治区子集, 不先减则无变化).
Report: dataset/TERRITORY_WARLORDS_MERGE_REPORT.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def main():
    data = load_polys()
    tm = load_tm()
    nm = province_geom("内蒙古自治区")
    chahar = counties_union([("PREF:1307",), ("PREF:1525",)])
    suiyuan = counties_union([("PREF:1501",), ("PREF:1502",), ("PREF:1509",)])
    rehe = counties_union([("PREF:1308",), ("PREF:1504",), ("PREF:2113",)])
    print("察哈尔 %.2f 绥远 %.2f 热河 %.2f" % (chahar.area, suiyuan.area, rehe.area))
    sets = {"晋系": clean(unary_union([chahar, suiyuan])),
            "奉系": clean(unary_union([rehe, chahar])),
            "国民军（冯玉祥）": clean(unary_union([chahar, suiyuan, rehe]))}
    for nm2, g in sets.items():
        print(nm2, "replacement %.2f" % g.area)
    for name, repl in sets.items():
        hits = [s for s in data["states"] if s["name"] == name]
        assert len(hits) == 1, (name, len(hits))
        e = hits[0]
        print("%s %d-%d changes %s" % (name, e["start"], e["end"],
                                        [c["year"] for c in e.get("changes", [])]))
        vers = [("base", None)] + [("change", c["year"]) for c in e.get("changes", [])]
        for kind, yr in vers:
            old = base_geom(e) if yr is None else change_geom(e, yr)
            ov = old.intersection(nm).area
            if ov < 1.0:
                print("  %s: 内蒙古 overlap %.2f, skip" % (yr or "base", ov))
                continue
            new = clean(unary_union([old.difference(nm), repl]))
            assert repl.difference(new).area < 0.01, "repl missing in %s %s" % (name, yr)
            assert new.intersection(nm).area < repl.intersection(nm).area + 0.05
            if yr is None:
                set_base(e, new)
            else:
                set_change(e, yr, new)
            print("  %s: %.2f -> %.2f (内蒙古 %.2f -> %.2f)"
                  % (yr or "base", old.area, new.area, ov, new.intersection(nm).area))
    save_polys(data)
    for name, st, note in [
    ("晋系", None, " 内蒙古全省包络改为察哈尔+绥远一带示意。"),
    ("奉系", None, " 内蒙古全省包络改为热河+察哈尔一带示意。"),
    ("国民军（冯玉祥）", None, " 内蒙古全省包络改为察哈尔+绥远+热河一带示意。")]:
        hits = [s for s in tm["states"] if s["name"] == name]
        assert len(hits) == 1, (name, len(hits))
        hits[0]["note"] = (hits[0].get("note") or "") + note
        print("TM note added:", name, hits[0]["start"])
    save_tm(tm)
    print("RESULT done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
