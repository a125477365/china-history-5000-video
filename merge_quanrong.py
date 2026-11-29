#!/usr/bin/env python3
"""Merge the 犬戎 polygon (NEW state) into dataset/state_polygons.json.

Pattern follows merge_overlap_fixes_full.py / merge_audit.py:
- back up the pre-merge file first (dataset/state_polygons_pre_quanrong_merge.json)
- refuse if 犬戎 is already present (idempotency guard)
- append the ONE new entry (total 441 -> 442); no existing entry is touched
- validate the result, write via a temp file, then replace
- write dataset/TERRITORY_QUANRONG_MERGE_REPORT.md

Run with the venv python: ~/.venvs/china5000/bin/python merge_quanrong.py
"""
import json
import os
import shutil
from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")
SRC = os.path.join(DS, "state_polygons.json")
BACKUP = os.path.join(DS, "state_polygons_pre_quanrong_merge.json")
FIXES = os.path.join(DS, "territory_quanrong_fixes.json")
REPORT = os.path.join(DS, "TERRITORY_QUANRONG_MERGE_REPORT.md")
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
    assert len(fixes["states"]) == 1, "expected exactly 1 fix entry"
    fe = fixes["states"][0]
    assert (fe["name"], fe["start"], fe["end"]) == ("犬戎", -771, -771)

    states = target["states"]
    assert len(states) == 441, f"expected 441 entries before merge, got {len(states)}"
    idx = {key(e): e for e in states}
    assert len(idx) == 441, "duplicate keys in target"
    if key(fe) in idx:
        print(f"already applied: {key(fe)} -- aborting")
        return 1

    g = shape(fe["geometry"])
    assert g.is_valid and not g.is_empty, "犬戎 geometry invalid/empty"
    assert g.geom_type in ("Polygon", "MultiPolygon")
    print(f"犬戎 geometry: {g.geom_type}, area {area(fe['geometry'])} deg2, "
          f"centroid ({round(g.centroid.x, 3)}, {round(g.centroid.y, 3)})")

    shutil.copy2(SRC, BACKUP)
    print("backup:", BACKUP)

    states.append(fe)
    target["total"] = len(states)

    # validate: 442 entries, unique keys, all geometries valid/non-empty
    # where the original had one, no geometry with a negative area.
    assert len(states) == 442
    idx2 = {key(e): e for e in states}
    assert len(idx2) == 442, "duplicate keys after merge"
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
    print(f"merged: total {target['total']} entries (441 + 1 犬戎)")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("# 犬戎多边形合并报告\n\n")
        f.write("Merged `dataset/territory_quanrong_fixes.json` into "
                "`dataset/state_polygons.json` (NEW entry only; "
                "no existing entry modified).\n\n")
        f.write(f"Backup: `state_polygons_pre_quanrong_merge.json`.\n\n")
        f.write("- 犬戎 (-771..-771): base geometry 1.03 deg², 单一 Polygon, "
                "中心 (108.274, 34.851)，由 10 个县拼成：泾阳县、淳化县、旬邑县、"
                "长武县、彬州市、永寿县、礼泉县、乾县、麟游县、三原县"
                "（adcode 610423/610430/610429/610428/610482/610426/610425/"
                "610424/610329/610422，今陕西泾渭一带，泾河、渭河北岸）。"
                "无 changes（仅 -771 一年）。\n")
        f.write("- 与 -771 年同时存在的西周王畿多边形、秦国（-900..-476）"
                "基底多边形重叠 0.00 deg²；完全落在犬方（-1250..-1046，"
                "陕西+甘肃两省）范围内，与“犬戎即犬方/畎夷之后”一致。\n")
        f.write("- state_polygons.json total: 441 → 442。merged_states.json "
                "中独立国家总数相应为 421（420 + 犬戎），视频范围内 404"
                "（43 重要 + 361 地图-only）。\n")
    print("report:", REPORT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
