#!/usr/bin/env python3
"""v22 tile versions (fixed): for each tile and each year IN WHICH THE
TILE HAS A CONTROLLER, compute the set of state regions that must be
carved out of it: region R is carved out of tile T at year Y iff
  - (R_geom ∩ T).area > 0.01 deg2 (a real overlap, not edge touching),
  - R's controller at Y differs from T's controller at Y.
Consecutive years with the same carve set become one version.
Version geometry = base tile minus union(R_geom ∩ tile).
Tiles with no non-empty carve version are left unversioned.
Output: dataset/tile_versions_v22.json {region_key: GeoJSON geometry}
        tile_control_v22.json {tile: [(version_key, start, end, state)]}
Region keys: "<tile>_<start_year>".
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.ops import unary_union
from shapely.geometry import mapping

BASE = os.path.dirname(os.path.abspath(__file__))
MIN_AREA = 0.01


def main():
    with open(os.path.join(BASE, "trial_threekingdoms_v21_config.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    from territories import BUILDERS
    territories = BUILDERS[cfg["territory_builder"]]()
    regions = cfg["regions"]
    control = cfg["control"]
    y0, y1 = cfg["year_start"], cfg["year_end"]
    TILES = ["魏", "蜀", "吴", "辽东", "山东"]

    def controller(region, year):
        for s, e, state in control.get(region, []):
            if s <= year < e:
                return state
        return None

    bounds = {y0, y1 + 1}
    for segs in control.values():
        for s, e, _ in segs:
            bounds.add(s)
            bounds.add(e)
    bounds = sorted(b for b in bounds if y0 <= b <= y1 + 1)

    out_geoms = {}
    ctrl = {}
    for tile in TILES:
        base = territories[tile]
        per_year = []
        for i in range(len(bounds) - 1):
            y = bounds[i]
            tc = controller(tile, y)
            if tc is None:
                continue  # tile not drawn this year: no version needed
            carve = []
            for r in regions:
                if r in TILES:
                    continue
                st = controller(r, y)
                if st is None or st == tc:
                    continue
                g = territories.get(r)
                if g is None or g.is_empty:
                    continue
                inter = g.intersection(base)
                if not inter.is_empty and inter.area > MIN_AREA:
                    carve.append(r)
            per_year.append((y, bounds[i + 1], tuple(sorted(carve))))
        versions = []
        for (s, e, carve) in per_year:
            if versions and versions[-1][2] == carve and versions[-1][1] == s:
                versions[-1] = (versions[-1][0], e, carve)
            else:
                versions.append((s, e, carve))
        need = any(c for _, _, c in versions)
        print(f"{tile}: {len(versions)} versions, "
              f"{'NEEDS versioning' if need else 'no carve -- leave as-is'}")
        if not need:
            continue
        entries = []
        for (s, e, carve) in versions:
            key = f"{tile}_{s}"
            if not carve:
                geom = base
            else:
                subs = []
                for r in carve:
                    inter = territories[r].intersection(base)
                    if not inter.is_empty:
                        subs.append(inter)
                geom = base.difference(unary_union(subs)) if subs else base
            out_geoms[key] = mapping(geom)
            print(f"  {key} [{s},{e}) carve {list(carve)} "
                  f"area {geom.area:.2f} (base {base.area:.2f})")
            # controller(s) of the base tile over [s,e)
            for (cs, ce, cst) in control.get(tile, []):
                a, b = max(s, cs), min(e, ce)
                if a < b:
                    entries.append((key, a, b, cst))
        ctrl[tile] = entries

    with open(os.path.join(BASE, "dataset", "tile_versions_v22.json"),
              "w", encoding="utf-8") as f:
        json.dump({"title": "v22 tile versions (base tile minus overlapping "
                            "state regions, per carve set)",
                   "total": len(out_geoms),
                   "regions": out_geoms}, f, ensure_ascii=False)
    print(f"\nwrote {len(out_geoms)} tile versions")
    with open(os.path.join(BASE, "tile_control_v22.json"), "w",
              encoding="utf-8") as f:
        json.dump(ctrl, f, ensure_ascii=False, indent=1)
    print("control entries:")
    for tile, entries in ctrl.items():
        for (key, a, b, cst) in entries:
            print(f"  {key}: [{a},{b}) {cst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
