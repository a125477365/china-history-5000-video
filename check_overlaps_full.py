#!/usr/bin/env python3
"""Full-range territory overlap inventory (-2600..1912) for Verification B.

Works directly from dataset/state_polygons.json (single source of truth
for the full video, RULES.md §8). At every control year (every distinct
start/end/change year in [-2600, 1912]) each polity's ACTIVE geometry
(base, replaced by the latest change <= year; full-replacement
semantics). Slices of one name (21 pairs, e.g. 楚国 P02/P03) are unioned
— they are the same polity cut at a period boundary; the -476 jump is
a separate residual, not an overlap. Pairwise intersections via
STRtree, threshold 0.01 deg2 (same as v22). Read-only.

v2: versions precomputed once (no per-year unary_union); only slice
duplicates are unioned per year.
"""
import json, os, sys, time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")
Y0, Y1 = -2600, 1912

KEY_NAMES = {
    "三皇五帝", "夏朝", "商朝", "西周", "东周", "秦朝", "西汉", "新朝",
    "东汉", "曹魏", "蜀汉", "东吴", "西晋", "前赵", "东晋", "后赵",
    "前燕", "前秦", "后燕", "后秦", "北魏", "刘宋", "南齐", "梁", "陈",
    "北周", "隋朝", "唐朝", "后梁", "辽", "后唐", "后晋", "后汉",
    "后周", "北宋", "西夏", "金", "南宋", "大蒙古国", "元", "明", "清",
    "中华民国",
}

def main():
    t0 = time.time()
    with open(os.path.join(DS, "state_polygons.json"), encoding="utf-8") as f:
        data = json.load(f)
    states = data["states"]
    print(f"entries: {len(states)}", flush=True)

    # versions: (name, vstart, vend, geom); also collect control years
    versions = []  # (name, vs, ve, geom)
    bounds = {Y0, Y1}
    for e in states:
        base = shape(e["geometry"]) if e.get("geometry") else None
        ch = sorted((c["year"], shape(c["geometry"]))
                    for c in e.get("changes", []) if c.get("geometry"))
        # version intervals: [start, c1), [c1, c2), ..., [ck, end)
        cuts = [e["start"]] + [y for y, _ in ch] + [e["end"]]
        geoms = [base] + [g for _, g in ch]
        for i in range(len(cuts) - 1):
            g = geoms[i]
            if g is None or g.is_empty:
                continue
            versions.append((e["name"], cuts[i], cuts[i + 1], g))
        if Y0 <= e["start"] <= Y1:
            bounds.add(e["start"])
        if Y0 <= e["end"] <= Y1:
            bounds.add(e["end"])
        for y, _ in ch:
            if Y0 <= y <= Y1:
                bounds.add(y)
    print(f"versions: {len(versions)}", flush=True)
    # index versions by start year for fast per-year lookup: sort by vs
    versions.sort(key=lambda v: v[1])
    years = sorted(bounds)
    print(f"control years sampled: {len(years)} "
          f"({years[0]}..{years[-1]})", flush=True)

    found = {}
    max_alive = 0
    max_alive_year = None
    for yi, y in enumerate(years):
        active = {}
        for name, vs, ve, g in versions:
            if vs <= y < ve:
                if name in active:
                    active[name].append(g)
                else:
                    active[name] = [g]
        unions = {}
        for name, gs in active.items():
            u = unary_union(gs) if len(gs) > 1 else gs[0]
            if u is not None and not u.is_empty:
                unions[name] = u
        if len(unions) > max_alive:
            max_alive, max_alive_year = len(unions), y
        if unions:
            names = sorted(unions)
            geoms = [unions[n] for n in names]
            tree = STRtree(geoms)
            idx_i, idx_j = tree.query(geoms, predicate="intersects")
            for a, b in zip(idx_i, idx_j):
                if a >= b:
                    continue
                inter = geoms[a].intersection(geoms[b])
                if inter is None or inter.is_empty:
                    continue
                ar = inter.area
                if ar < 0.01:
                    continue
                key = (names[a], names[b])
                c = inter.centroid
                bb = inter.bounds
                rec = found.setdefault(key, {"years": {}, "max_area": 0.0,
                                             "max_year": y,
                                             "max_centroid": None,
                                             "max_bounds": None})
                rec["years"][y] = round(ar, 2)
                if ar > rec["max_area"]:
                    rec["max_area"] = round(ar, 2)
                    rec["max_year"] = y
                    rec["max_centroid"] = (round(c.x, 2), round(c.y, 2))
                    rec["max_bounds"] = tuple(round(v, 2) for v in bb)
        if (yi + 1) % 25 == 0 or yi == len(years) - 1:
            print(f"  ... year {y} ({yi+1}/{len(years)}), "
                  f"pairs so far: {len(found)}, "
                  f"{time.time()-t0:.0f}s", flush=True)

    print(f"\nmax simultaneously alive: {max_alive} at year "
          f"{max_alive_year}", flush=True)
    print(f"overlapping pairs: {len(found)}", flush=True)

    out = {"sample_years": len(years), "max_alive": max_alive,
           "max_alive_year": max_alive_year, "pairs": {}}
    for (s1, s2), rec in sorted(
            found.items(), key=lambda kv: -kv[1]["max_area"]):
        yrs = sorted(rec["years"])
        tag = []
        if s1 in KEY_NAMES:
            tag.append("KEY:" + s1)
        if s2 in KEY_NAMES:
            tag.append("KEY:" + s2)
        out["pairs"][f"{s1}||{s2}"] = {
            "states": [s1, s2],
            "key": tag,
            "max_area": rec["max_area"],
            "max_year": rec["max_year"],
            "max_centroid": rec["max_centroid"],
            "max_bounds": rec["max_bounds"],
            "years": yrs,
            "year_areas": {str(y): rec["years"][y] for y in yrs},
            "year_span": [yrs[0], yrs[-1]],
        }

    with open(os.path.join(BASE, "overlap_inventory_full.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    lines = []
    lines.append("Full-range overlap inventory (-2600..1912)")
    lines.append(f"control years sampled: {len(years)}")
    lines.append(f"max simultaneously alive: {max_alive} at "
                 f"{max_alive_year}")
    lines.append(f"overlapping pairs: {len(found)}")
    n_key = sum(1 for p in out["pairs"].values() if p["key"])
    n_keykey = sum(1 for p in out["pairs"].values() if len(p["key"]) == 2)
    lines.append(f"pairs touching a KEY state: {n_key} "
                 f"(of which key-key: {n_keykey})")
    lines.append("")
    for pk, p in sorted(out["pairs"].items(),
                        key=lambda kv: -kv[1]["max_area"]):
        s1, s2 = p["states"]
        kt = " [KEY]" if p["key"] else ""
        lines.append(f"{s1} -- {s2}: max {p['max_area']:.2f} deg2 "
                     f"@ {p['max_year']} (span {p['year_span'][0]}.."
                     f"{p['year_span'][1]}, {len(p['years'])} sampled "
                     f"years){kt}")
        lines.append(f"    centroid {p['max_centroid']} bounds "
                     f"{p['max_bounds']}")
    with open(os.path.join(BASE, "overlap_inventory_full.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote overlap_inventory_full.json + .txt "
          f"({len(found)} pairs, {n_key} touch KEY); "
          f"total {time.time()-t0:.0f}s", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
