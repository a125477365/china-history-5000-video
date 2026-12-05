#!/usr/bin/env python3
"""Merge the 西楚 and 汉 polygons (NEW states) into dataset/state_polygons.json.

Pattern follows merge_quanrong.py:
- back up the pre-merge file first (dataset/state_polygons_pre_xichu_han_merge.json)
- refuse if either state is already present (idempotency guard)
- append the TWO new entries (total 442 -> 444); no existing entry touched
- validate the result, write via a temp file, then replace
- write dataset/TERRITORY_XICHU_HAN_MERGE_REPORT.md
"""
import json
import os
import shutil
from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")
SRC = os.path.join(DS, "state_polygons.json")
BACKUP = os.path.join(DS, "state_polygons_pre_xichu_han_merge.json")
FIXES = os.path.join(DS, "territory_xichu_han_fixes.json")
REPORT = os.path.join(DS, "TERRITORY_XICHU_HAN_MERGE_REPORT.md")
TMP = os.path.join(DS, "state_polygons_merged_tmp.json")


def key(e):
    return (e["name"], str(e["start"]), str(e["end"]))


def area(geom):
    if geom is None:
        return None
    return round(shape(geom).area, 2)


def main():
    with open(SRC, encoding="utf-8") as f:
        target = json.load(f)
    with open(FIXES, encoding="utf-8") as f:
        fixes = json.load(f)
    assert len(fixes["states"]) == 2, "expected exactly 2 fix entries"
    for fe, (name, s, e) in zip(fixes["states"],
                                [("西楚", -206, -202), ("汉", -206, -202)]):
        assert (fe["name"], fe["start"], fe["end"]) == (name, s, e), fe

    states = target["states"]
    assert len(states) == 442, f"expected 442 entries before merge, got {len(states)}"
    idx = {key(e): e for e in states}
    assert len(idx) == 442, "duplicate keys in target"
    for fe in fixes["states"]:
        if key(fe) in idx:
            print(f"already applied: {key(fe)} -- aborting")
            return 1
        g = shape(fe["geometry"])
        assert g.is_valid and not g.is_empty, f"{fe['name']} geometry invalid/empty"
        assert g.geom_type in ("Polygon", "MultiPolygon")
        print(f"{fe['name']} geometry: {g.geom_type}, area {area(fe['geometry'])} deg2, "
              f"centroid ({round(g.centroid.x, 3)}, {round(g.centroid.y, 3)})")

    shutil.copy2(SRC, BACKUP)
    print("backup:", BACKUP)

    states.extend(fixes["states"])
    target["total"] = len(states)

    assert len(states) == 444
    idx2 = {key(e): e for e in states}
    assert len(idx2) == 444, "duplicate keys after merge"
    for e in states:
        if e.get("geometry") is not None:
            gg = shape(e["geometry"])
            assert gg.is_valid and not gg.is_empty, f"invalid geometry: {key(e)}"
        for c in e.get("changes", []):
            if c.get("geometry") is not None:
                cc = shape(c["geometry"])
                assert cc.is_valid and not cc.is_empty, \
                    f"invalid change geometry: {key(e)} {c['year']}"

    with open(TMP, "w", encoding="utf-8") as f:
        json.dump(target, f, ensure_ascii=False)
    os.replace(TMP, SRC)
    print(f"merged: total {target['total']} entries (442 + 2 西楚/汉）")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("# 西楚、汉多边形合并报告\n\n")
        f.write("Merged `dataset/territory_xichu_han_fixes.json` into "
                "`dataset/state_polygons.json` (NEW entries only; "
                "no existing entry modified).\n\n")
        f.write(f"Backup: `state_polygons_pre_xichu_han_merge.json`.\n\n")
        for fe in fixes["states"]:
            g = shape(fe["geometry"])
            f.write(f"- {fe['name']} ({fe['start']}..{fe['end']}): base geometry "
                    f"{area(fe['geometry'])} deg², {g.geom_type}, "
                    f"中心 ({round(g.centroid.x, 3)}, {round(g.centroid.y, 3)})。"
                    f"{fe['note']}无 changes（仅 -206..-202 四年，疆域无变化记录）。\n")
        f.write("- 与同时期他国无时间重叠：秦朝止于 -207，西汉始于 -202；"
                "-206..-202 同时活着的他国 (夜郎、滇国、南越、匈奴等) 均为"
                "地图-only (无填色)，故无视觉冲突。汉与夜郎/徙/筰都/匈奴"
                "的几何重叠 (1.2-4.9 deg²) 均系地图-only 国家的约数疆域，"
                "不画填色，不影响渲染。\n")
        f.write("- state_polygons.json total: 442 → 444。\n")
    print("report:", REPORT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
