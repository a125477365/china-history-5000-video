#!/usr/bin/env python3
"""v22 state carves (rewritten): for each CLEAN state-vs-state overlap
(from overlap_plan_v22.json), compute the overlap geometry and subtract
it from the loser's geometry version. Groups carves by state entry
first, so a state with several carved versions gets ONE fix entry with
all of them applied. Writes dataset/territory_overlap_fixes.json in the
audit fixes format (full state entries replacing the matching
(name,start,end) entry). Does NOT touch state_polygons.json.
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.ops import unary_union
from shapely.geometry import mapping, shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")


def main():
    with open(os.path.join(BASE, "trial_threekingdoms_v21_config.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(BASE, "overlap_plan_v22.json"),
              encoding="utf-8") as f:
        plan = json.load(f)
    with open(os.path.join(DS, "state_polygons.json"),
              encoding="utf-8") as f:
        data = json.load(f)

    from territories import BUILDERS, V5_STATE_REGIONS
    territories = BUILDERS[cfg["territory_builder"]]()

    # region key -> (name, start, end, version year or None)
    region_info = {}
    for name, start, end, splits in V5_STATE_REGIONS:
        region_info[name] = (name, start, end, None)
        for y in splits:
            region_info[f"{name}_{y}"] = (name, start, end, y)

    # loser region -> {winner region: overlap geom}
    carve_by_region = defaultdict(list)
    for rec in plan["state_carves_clean"]:
        for lr in rec["l_regs"]:
            for wr in rec["w_regs"]:
                lg = territories.get(lr)
                wg = territories.get(wr)
                if lg is None or wg is None:
                    continue
                inter = lg.intersection(wg)
                if not inter.is_empty and inter.area > 0.01:
                    carve_by_region[lr].append((wr, inter))

    # group by state entry
    idx = {(e["name"], e["start"], e["end"]): e for e in data["states"]}
    by_entry = defaultdict(list)   # (name,start,end) -> [(vyear, sub)]
    for lr, items in sorted(carve_by_region.items()):
        info = region_info.get(lr)
        if info is None:
            print(f"  !! unknown region {lr} -- SKIPPED")
            continue
        name, start, end, vyear = info
        key = (name, start, end)
        if key not in idx:
            print(f"  !! no state entry for {lr} {key} -- SKIPPED")
            continue
        sub = unary_union([g for _, g in items])
        winners = sorted({w for w, _ in items})
        by_entry[key].append((vyear, sub, winners, lr))
        print(f"  {lr} loses {sub.area:.2f} deg2 to {winners}")

    fixes = []
    for key, items in sorted(by_entry.items()):
        entry = idx[key]
        new_entry = json.loads(json.dumps(entry))  # deep copy
        for vyear, sub, winners, lr in items:
            if vyear is None:
                old = shape(entry["geometry"]) if entry.get("geometry") else None
                new = old.difference(sub) if old is not None else None
                print(f"  {key[0]} base {old.area:.2f} -> {new.area:.2f}")
                new_entry["geometry"] = mapping(new)
            else:
                done = False
                for c in new_entry.get("changes", []):
                    if c["year"] == vyear:
                        old = shape(c["geometry"])
                        new = old.difference(sub)
                        print(f"  {key[0]} change {vyear} {old.area:.2f} "
                              f"-> {new.area:.2f}")
                        c["geometry"] = mapping(new)
                        done = True
                if not done:
                    print(f"  !! {key[0]} has no change year {vyear} "
                          f"-- SKIPPED that carve")
        note = entry.get("note", "")
        carved = ", ".join(f"{lr} (-{sub.area:.2f} deg2)"
                           for vyear, sub, winners, lr in items)
        note += (f" [V22-OVERLAP: carved the overlap with a later-drawn "
                 f"state out of {carved}; the overlap drew a border line "
                 f"inside the neighbour's fill.]")
        new_entry["note"] = note
        fixes.append(new_entry)

    out = {"title": "中国5000年历史视频 — v22 重叠疆域修正 "
                    "(territory overlap fixes)",
           "total": len(fixes),
           "convention": "Change geometries are FULL territories at "
                         "their year (replacement semantics). A carved "
                         "version = original version minus the overlap "
                         "with a later-drawn state (draw order = config "
                         "region order); the later state keeps the land.",
           "note": "Only CLEAN overlaps are fixed here (loser version's "
                   "whole active interval lies inside the overlap years, "
                   "so no new change year is needed). The remaining "
                   "overlaps are handled at render time by the engine's "
                   "topmost-wins border/label clipping.",
           "states": fixes}
    with open(os.path.join(DS, "territory_overlap_fixes.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"\nwrote {len(fixes)} fix entries to "
          f"dataset/territory_overlap_fixes.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
