#!/usr/bin/env python3
"""Qin-transition + Hainan geometry merge (2026-11-30).

Fixes the bare-terrain holes left by the 2026-11-30 A1 fix (Zhao end
-222 -> -228) and the Hainan gap in the Xin dynasty geometry. Only
uses geometry already present in the dataset (unions of existing
versions) -- no invented territory.

  Qin (-770..-221, later slice):
    - new change -228 = Qin -249 union Zhao -230 (63.48 deg2).
      History: Qin took Handan in -228, Zhao fell. Covers the
      -228..-225 hole (Zhao -230 minus Qin -249 = 45.93 deg2 bare
      at -227/-226).
    - change -225 := old -225 union new -228 union Wei -230
      (30.36 deg2). Otherwise the -225 version shrinks back and
      former Wei land (Wei -230 minus Qin -225 old = 28.76 deg2)
      stays bare.
    - new change -223 = new -225 union Chu -256 (75.74 deg2).
      Chu fell in -223; Chu -256 minus Qin -225 old = 75.73 deg2
      bare at -223/-222 otherwise.
  Xin (9..23):
    - Hainan main island (3.19 deg2, bounds 108.59,18.14-111.07,20.16)
      taken from Western Han change -28 (governing geometry at year
      9; Western Han base itself has no Hainan -- the island entered
      the data with the -111 Nanyue change). Unioned into BOTH the
      base and the change-14 geometry (changes are full replacements,
      so a base-only patch would be undone at year 14). The 5 tiny
      South-China-Sea specks in the same Western Han geometry
      (lat ~7-8, 0.06 deg2 total) are NOT copied -- only the main
      island. Before: Xin base and change 14 both had 0 Hainan parts
      (min latitude 20.21); at years 9-10 the island showed in
      Western Han magenta instead of Xin grey.

Also updates merged_states.json (Qin later slice changes_used
+= -228, -223; role text) -- a change year only takes effect if it
is listed there (territories.py: versions come from changes_used).
Zhao polygons end stays -222: the builder uses merged_states
applies_to [-403,-228] for the control span, not the polygons end.

Run: python3 merge_qin_transition.py
Refuses to run twice (checks the -228 change does not exist yet).
Backup: dataset/state_polygons_pre_qin_transition_merge.json
        merged_states_pre_qin_transition_merge.json
"""
import json, os, sys

from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")
MERGED = os.path.join(BASE, "merged_states.json")


def clean(geom):
    if geom is None or geom.is_empty:
        raise ValueError("empty geometry in union")
    g = make_valid(geom)
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        g = unary_union(parts)
    assert g.geom_type in ("Polygon", "MultiPolygon"), g.geom_type
    assert g.is_valid and not g.is_empty, "invalid/empty after clean"
    return g


def get_entry(data, name, start, end):
    for s in data["states"]:
        if s["name"] == name and s["start"] == start and s["end"] == end:
            return s
    raise KeyError((name, start, end))


def change_geom(entry, year):
    for c in entry.get("changes", []):
        if c["year"] == year:
            return shape(c["geometry"])
    raise KeyError("no change %s in %s" % (year, entry["name"]))


def main():
    with open(POLY, encoding="utf-8") as f:
        data = json.load(f)
    qin = get_entry(data, "秦国", -770, -221)
    assert not any(c["year"] == -228 for c in qin.get("changes", [])), \
        "-228 change already exists -- refusing to run twice"
    assert not any(c["year"] == -223 for c in qin.get("changes", [])), \
        "-223 change already exists -- refusing to run twice"
    zhao = get_entry(data, "赵国", -403, -222)
    wei = get_entry(data, "魏国", -403, -225)
    chu = get_entry(data, "楚国", -1046, -223)
    xin = get_entry(data, "新朝", 9, 23)
    xihan = get_entry(data, "西汉", -202, 9)

    qin249 = change_geom(qin, -249)
    qin225old = change_geom(qin, -225)
    zhao230 = change_geom(zhao, -230)
    wei230 = change_geom(wei, -230)
    chu256 = change_geom(chu, -256)
    print("inputs: 秦-249 %.2f  秦-225旧 %.2f  赵-230 %.2f  魏-230 %.2f  楚-256 %.2f"
          % (qin249.area, qin225old.area, zhao230.area, wei230.area, chu256.area))

    # ---- 1. 秦 -228 = 秦 -249 ∪ 赵 -230 ----
    new228 = clean(unary_union([qin249, zhao230]))
    assert zhao230.difference(new228).area < 0.01, "new -228 misses Zhao land"
    assert qin249.difference(new228).area < 0.01, "new -228 misses Qin land"
    print("秦 -228 新: %.2f deg2 (秦-249 %.2f + 赵-230 %.2f - 重叠 %.2f)"
          % (new228.area, qin249.area, zhao230.area,
             qin249.intersection(zhao230).area))

    # ---- 2. 秦 -225 := 旧 -225 ∪ 新 -228 ∪ 魏 -230 ----
    new225 = clean(unary_union([qin225old, new228, wei230]))
    assert wei230.difference(new225).area < 0.01, "new -225 misses Wei land"
    assert new228.difference(new225).area < 0.01, "new -225 shrinks vs -228"
    assert qin225old.difference(new225).area < 0.01, "new -225 loses old land"
    print("秦 -225 改: %.2f -> %.2f deg2 (+魏-230 %.2f, 旧重叠 %.2f)"
          % (qin225old.area, new225.area, wei230.area,
             qin225old.intersection(wei230).area))

    # ---- 3. 秦 -223 = 新 -225 ∪ 楚 -256 ----
    new223 = clean(unary_union([new225, chu256]))
    assert chu256.difference(new223).area < 0.01, "new -223 misses Chu land"
    assert new225.difference(new223).area < 0.01, "new -223 shrinks vs -225"
    print("秦 -223 新: %.2f deg2 (新-225 %.2f + 楚-256 %.2f - 重叠 %.2f)"
          % (new223.area, new225.area, chu256.area,
             new225.intersection(chu256).area))

    # ---- 4. 新朝补海南岛 (base + change 14) ----
    xh28 = change_geom(xihan, -28)
    parts = list(xh28.geoms) if xh28.geom_type == "MultiPolygon" else [xh28]
    hn = [p for p in parts
          if 108.5 < p.centroid.x < 111.1 and 18.0 < p.centroid.y < 20.3]
    assert len(hn) == 1, "expected exactly 1 Hainan main-island part, got %d" % len(hn)
    hainan = hn[0]
    print("海南主岛来源 西汉-28: %.2f deg2, bounds %s"
          % (hainan.area, [round(v, 2) for v in hainan.bounds]))
    xin_base = shape(xin["geometry"])
    xin14 = change_geom(xin, 14)
    assert xin_base.intersection(hainan).area < 0.01, "新朝 base 已含海南?"
    assert xin14.intersection(hainan).area < 0.01, "新朝 change 14 已含海南?"
    xin_base_new = clean(unary_union([xin_base, hainan]))
    xin14_new = clean(unary_union([xin14, hainan]))
    print("新朝 base: %.2f -> %.2f deg2" % (xin_base.area, xin_base_new.area))
    print("新朝 change 14: %.2f -> %.2f deg2" % (xin14.area, xin14_new.area))

    # ---- apply to 秦国 changes (keep sorted by year) ----
    changes = {c["year"]: c for c in qin.get("changes", [])}
    changes[-228] = {"year": -228, "geometry": mapping(new228)}
    changes[-223] = {"year": -223, "geometry": mapping(new223)}
    changes[-225]["geometry"] = mapping(new225)
    qin["changes"] = [changes[y] for y in sorted(changes)]
    qin["note"] = (qin.get("note") or "") + (
        " 【秦过渡合并 2026-11-30】新增 change -228 = 秦 -249 ∪ 赵 -230 "
        "(邯郸, %.2f deg2); change -225 改为旧 -225 ∪ 新 -228 "
        "∪ 魏 -230 (%.2f deg2); 新增 change -223 = 新 -225 ∪ "
        "楚 -256 (%.2f deg2)。只用已有几何做并集, 未造新数据。"
        " 详见 dataset/TERRITORY_QIN_TRANSITION_MERGE_REPORT.md。"
        % (new228.area, new225.area, new223.area))

    # ---- apply to 新朝 ----
    xin["geometry"] = mapping(xin_base_new)
    for c in xin["changes"]:
        if c["year"] == 14:
            c["geometry"] = mapping(xin14_new)
    xin["note"] = (xin.get("note") or "") + (
        " 【海南岛补 2026-11-30】base 与 change 14 均并入海南主岛 "
        "(%.2f deg2, 取自西汉 change -28 的海南主岛分量, "
        "南海诸岛细碎分量未取); 此前两者皆无海南 (最低纬 20.21), "
        "9-10 年海南岛错显西汉品红。详见 "
        "dataset/TERRITORY_QIN_TRANSITION_MERGE_REPORT.md。"
        % hainan.area)

    with open(POLY, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote %s (%.1f MB, total still %s)"
          % (POLY, os.path.getsize(POLY) / 1e6, data["total"]))

    # ---- merged_states.json: 秦国 later slice changes_used ----
    with open(MERGED, encoding="utf-8") as f:
        merged = json.load(f)
    for st in merged["states"]:
        if st["merged_key"] != "秦国":
            continue
        for use in st["polygons"]["use"]:
            if use["source_key"] == ["秦国", -770, -221]:
                assert -228 not in use["changes_used"], "merged already has -228"
                use["changes_used"] = sorted(use["changes_used"] + [-228, -223])
                use["role"] = (
                    "governing geometry at -475 is base (9.56 deg2); then "
                    "changes [-328, -316, -315, -312, -300, -272, -256, -249, "
                    "-228, -225, -223] in order "
                    "(2026-11-30 Qin-transition merge: -228 = 秦 -249 ∪ 赵 -230; "
                    "-225 |= 魏 -230; -223 = -225 ∪ 楚 -256)")
                print("merged 秦国 changes_used ->", use["changes_used"])
    with open(MERGED, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=1)
    print("wrote %s" % MERGED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
