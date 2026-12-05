#!/usr/bin/env python3
"""Hainan merge for Gengshi Han + Eastern Han (2026-11-30).

User decision 2026-11-30 17:29: Hainan is added ONLY to Gengshi Han
and Eastern Han, NOT to Qin; and only from the year it was formally
incorporated into the Chinese polity. Verified history:
  - Hainan was formally incorporated in -110 (Western Han, Emperor
    Wu, Yuanfeng 1: Zhuya + Dan'er commanderies).
  - Qin (-221..-207) never controlled Hainan (only nominal "remote
    rule" outside Xiang Commandery) -> Qin NOT patched.
  - Gengshi Han (23..25) and Eastern Han (25..220) both begin after
    -110, so Hainan belongs in their geometry from their founding,
    i.e. in their base geometry.
Same source and method as the Xin Hainan merge
(merge_qin_transition.py, 2026-11-30): the Hainan main island
(3.19 deg2, bounds 108.59,18.14-111.07,20.16) taken from the
Western Han change -28 geometry (the island entered the data with
the -111 Nanyue change; Western Han base itself has no Hainan).
The 5 tiny South-China-Sea specks in the same geometry are NOT
copied -- only the main island. Only existing geometry is unioned
(unary_union + make_valid); nothing is invented.

  Gengshi Han (23..25): base only (no changes). 63.46 -> ~66.65 deg2.
  Eastern Han (25..220): base + ALL 6 changes (29, 34, 36, 48, 91, 216).
    Changes are FULL replacements (base 64.33 -> change 29 is
    249.5 deg2), so a base-only patch would lose Hainan at year 29.
    merged_states.json changes_used for Eastern Han already lists all
    six years, so no merged_states change is needed (no new change
    year is added).

Run: python3 merge_hainan_gengshi_donghan.py
Refuses to run twice (checks no target geometry already has Hainan).
Backup: dataset/state_polygons_pre_hainan_gengshi_donghan_merge.json
"""
import json
import os

from shapely.geometry import mapping, shape
from shapely import make_valid
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")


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
    gengshi = get_entry(data, "更始汉", 23, 25)
    donghan = get_entry(data, "东汉", 25, 220)
    xihan = get_entry(data, "西汉", -202, 9)

    # Hainan main island, same source/method as the Xin merge.
    xh28 = change_geom(xihan, -28)
    parts = list(xh28.geoms) if xh28.geom_type == "MultiPolygon" else [xh28]
    hn = [p for p in parts
          if 108.5 < p.centroid.x < 111.1 and 18.0 < p.centroid.y < 20.3]
    assert len(hn) == 1, "expected exactly 1 Hainan main-island part, got %d" % len(hn)
    hainan = hn[0]
    assert abs(hainan.area - 3.19) < 0.02, "Hainan area %.2f != 3.19" % hainan.area
    b = [round(v, 2) for v in hainan.bounds]
    assert b == [108.59, 18.14, 111.07, 20.16], "Hainan bounds %s" % b
    print("Hainan main island from Western Han -28: %.2f deg2, bounds %s" % (hainan.area, b))

    # Refuse to run twice: no target may already contain Hainan.
    targets = [("Gengshi base", shape(gengshi["geometry"])),
               ("Eastern Han base", shape(donghan["geometry"]))]
    for c in donghan.get("changes", []):
        targets.append(("Eastern Han change %d" % c["year"], shape(c["geometry"])))
    for label, g in targets:
        assert g.intersection(hainan).area < 0.01, "%s already has Hainan?" % label

    # 1. Gengshi Han base.
    gs_base = shape(gengshi["geometry"])
    gs_new = clean(unary_union([gs_base, hainan]))
    assert gs_base.difference(gs_new).area < 0.01, "new Gengshi loses old land"
    assert hainan.difference(gs_new).area < 0.01, "new Gengshi loses Hainan"
    print("Gengshi base: %.2f -> %.2f deg2" % (gs_base.area, gs_new.area))
    gengshi["geometry"] = mapping(gs_new)
    gengshi["note"] = (gengshi.get("note") or "") + (
        " [Hainan patch 2026-11-30] base merged with Hainan main island "
        "(%.2f deg2, from Western Han change -28 main-island part; "
        "South-China-Sea specks not taken); Hainan formally incorporated "
        "in -110, Gengshi founded after that, so Hainan is included from "
        "its founding. Qin NOT patched (Qin never controlled Hainan). See "
        "dataset/TERRITORY_HAINAN_GENGSHI_DONGHAN_MERGE_REPORT.md."
        % hainan.area)

    # 2. Eastern Han base + all 6 changes (full replacements).
    dh_base = shape(donghan["geometry"])
    dh_base_new = clean(unary_union([dh_base, hainan]))
    assert dh_base.difference(dh_base_new).area < 0.01, "new EH base loses old land"
    assert hainan.difference(dh_base_new).area < 0.01, "new EH base loses Hainan"
    print("Eastern Han base: %.2f -> %.2f deg2" % (dh_base.area, dh_base_new.area))
    donghan["geometry"] = mapping(dh_base_new)
    for c in donghan.get("changes", []):
        old = shape(c["geometry"])
        new = clean(unary_union([old, hainan]))
        assert old.difference(new).area < 0.01, \
            "new EH change %d loses old land" % c["year"]
        assert hainan.difference(new).area < 0.01, \
            "new EH change %d loses Hainan" % c["year"]
        print("Eastern Han change %d: %.2f -> %.2f deg2"
              % (c["year"], old.area, new.area))
        c["geometry"] = mapping(new)
    donghan["note"] = (donghan.get("note") or "") + (
        " [Hainan patch 2026-11-30] base and all 6 changes "
        "(29/34/36/48/91/216) merged with Hainan main island "
        "(%.2f deg2, from Western Han change -28 main-island part; "
        "South-China-Sea specks not taken); changes are full replacements, "
        "so all must be patched or Hainan would vanish at the first change "
        "year (29). Hainan formally incorporated in -110, Eastern Han "
        "founded after that, so Hainan is included from its founding. Qin "
        "NOT patched (Qin never controlled Hainan). See "
        "dataset/TERRITORY_HAINAN_GENGSHI_DONGHAN_MERGE_REPORT.md."
        % hainan.area)

    with open(POLY, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote %s (%.1f MB, total still %s)"
          % (POLY, os.path.getsize(POLY) / 1e6, data["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
