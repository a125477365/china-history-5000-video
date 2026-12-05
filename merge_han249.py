#!/usr/bin/env python3
"""韩国 -249 change (2026-12-01, 二周合并的后续).
Why (see dataset/TERRITORY_ZHOU_STATES_MERGE_REPORT.md):
  秦 -249 change correctly contains 东周国故地 E (巩义+偃师 0.166 deg2),
  but 韩国 -375 also contains E, and the overlap plan (秦国||韩国,
  CLIP, winner 韩国) draws 韩国 on top -- so -248 rendered 巩义 as
  韩国, not 秦. Flipping the plan winner to 秦国 was tried and REVERTED:
  it creates a draw-order cycle (秦->魏 via 秦国||魏国 CARVE winner 魏国,
  魏->韩 via 韩国||魏国 CARVE winner 韩国, 韩->秦 via the flip) and the
  builder dropped 30 smallest-area edges (cycles 0 -> 30), leaving the
  order unchanged.
  The data fix instead: 韩国 loses E at -249, the year 秦 destroyed
  东周国. New change -249 = old -375 minus E (full replacement).
  -250 and earlier: 韩国 -375 (with E) -> 巩义 renders 韩国 (correct:
  韩国 held it; 东周国 label sits on top).
  -249..-230: 韩国 -249 (without E) -> 巩义 renders 秦 -249 (correct).
  No draw-order change needed (after -249 the two states no longer
  overlap at E; before -249 秦 does not claim E).
Refuses to run twice (asserts no -249 change exists yet).
Backup: dataset/state_polygons_pre_han249_merge.json (sha256-verified).
"""
import json, os

from shapely.geometry import shape, mapping
from shapely import make_valid
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")


def clean(geom):
    g = make_valid(geom)
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        g = unary_union(parts)
    assert g.geom_type in ("Polygon", "MultiPolygon"), g.geom_type
    assert g.is_valid and not g.is_empty
    return g


def main():
    with open(POLY, encoding="utf-8") as f:
        data = json.load(f)
    han = next(s for s in data["states"]
               if s["name"] == "韩国" and s["start"] == -403
               and s["end"] == -230)
    assert not any(c["year"] == -249 for c in han.get("changes", [])), \
        "韩国 -249 change already exists -- refusing to run twice"
    dong = next(s for s in data["states"] if s["name"] == "东周国")
    E = shape(dong["geometry"])
    ch375 = next(c for c in han["changes"] if c["year"] == -375)
    g375 = shape(ch375["geometry"])
    assert g375.intersection(E).area > 0.1, \
        "韩国 -375 does not contain 东周国? (precondition changed)"
    new249 = clean(g375.difference(E))
    assert new249.intersection(E).area < 0.01, "新 -249 仍含东周国?"
    removed = g375.difference(new249)
    assert removed.symmetric_difference(E).area < 0.01, \
        "删掉的部分 != 东周国 (symdiff %.3f)" % \
        removed.symmetric_difference(E).area
    print("韩国 -375: %.2f -> -249: %.2f deg2 (removed %.3f = 东周国)"
          % (g375.area, new249.area, removed.area))
    han["changes"].append({"year": -249, "geometry": mapping(new249)})
    han["changes"].sort(key=lambda c: c["year"])
    han["note"] = (han.get("note") or "") + (
        " 【二周合并 2026-12-01】新增 change -249 (= -375 减东周国故地"
        "巩义+偃师 0.166 deg2): 秦前249年灭东周国，巩归秦；韩国 -249 起"
        "不再含巩义/偃师（此前韩国据有，-250 年帧仍为韩国色，东周国"
        "名字标于其上）。不改绘制顺序（改判胜方会在秦-魏-韩之间成环，"
        "已试过并撤销）。详见 dataset/TERRITORY_ZHOU_STATES_MERGE_REPORT.md。")
    with open(POLY, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote %s (%.1f MB)" % (POLY, os.path.getsize(POLY) / 1e6))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
