#!/usr/bin/env python3
"""v22 overlap planner: compute EVERY pairwise territory overlap in the
trial range at every control-interval year, WITH the overlap geometry,
and decide winner/loser by config draw order (later-drawn region wins
-- this matches the fill rendering, where a later region's fill covers
an earlier one's).

Outputs:
  - overlap_plan_v22.json: machine-readable plan
      tile_carves: {tile: [{start,end,carve:[region keys]}]}  (loser=tile)
      state_carves: [{loser_region, start, end, winner, area}] (loser=state)
      engine_clip: pairs that need render-time clipping (split needed or
                   ambiguous ownership)
  - prints a human-readable summary.

A state-vs-state carve is "clean" (no new change year needed) when the
loser region's whole active interval lies inside the overlap years.
Otherwise the loser would need a split at the winner's start year --
those go to engine_clip.
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.ops import unary_union
from shapely.geometry import mapping

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    cfg_path = os.path.join(BASE, "trial_threekingdoms_v21_config.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    from territories import BUILDERS
    territories = BUILDERS[cfg["territory_builder"]]()
    regions = cfg["regions"]
    control = cfg["control"]
    y0, y1 = cfg["year_start"], cfg["year_end"]
    ridx = {r: i for i, r in enumerate(regions)}
    TILES = {"魏", "蜀", "吴", "辽东", "山东"}

    def controller(region, year):
        for s, e, state in control.get(region, []):
            if s <= year < e:
                return state
        return None

    # active interval of each region (union of its control entries)
    region_active = {}
    for r in regions:
        ivs = [(s, e) for s, e, _ in control.get(r, [])]
        region_active[r] = ivs

    bounds = {y0, y1 + 1}
    for segs in control.values():
        for s, e, _ in segs:
            bounds.add(s)
            bounds.add(e)
    bounds = sorted(b for b in bounds if y0 <= b <= y1 + 1)

    # per (pair of STATES) -> list of (year, overlap geom, winner, loser,
    #   winner_regions, loser_regions)
    pair_rows = defaultdict(list)
    for i in range(len(bounds) - 1):
        y = bounds[i]
        by_state = defaultdict(list)   # state -> [(region, geom)]
        for r in regions:
            st = controller(r, y)
            if st is None:
                continue
            g = territories.get(r)
            if g is None or g.is_empty:
                continue
            by_state[st].append((r, g))
        unions = {}
        for st, rgs in by_state.items():
            u = unary_union([g for _, g in rgs])
            if u is not None and not u.is_empty:
                unions[st] = u
        sts = sorted(unions)
        for a in range(len(sts)):
            for b in range(a + 1, len(sts)):
                s1, s2 = sts[a], sts[b]
                inter = unions[s1].intersection(unions[s2])
                if inter is None or inter.is_empty or inter.area < 0.01:
                    continue
                # winner = state whose overlapping regions have the
                # higher max draw-order index
                def max_idx(st):
                    return max(ridx[r] for r, g in by_state[st]
                               if g.intersects(inter))
                i1, i2 = max_idx(s1), max_idx(s2)
                winner, loser = (s1, s2) if i1 > i2 else (s2, s1)
                w_regs = [r for r, g in by_state[winner] if g.intersects(inter)]
                l_regs = [r for r, g in by_state[loser] if g.intersects(inter)]
                pair_rows[(s1, s2)].append(
                    (y, inter, winner, loser, w_regs, l_regs))

    # ---- classify ----
    tile_carves = defaultdict(list)   # tile -> [(start,end,carve region)]
    state_carves = []                 # clean data carves
    engine_clip = []                  # needs render-time clipping
    for (s1, s2), rows in sorted(pair_rows.items()):
        # group consecutive years with the same (winner, loser, regions)
        groups = []
        for y, geom, w, l, wr, lr in rows:
            if groups and groups[-1]["end"] == y and \
                    groups[-1]["winner"] == w and groups[-1]["loser"] == l and \
                    groups[-1]["w_regs"] == wr and groups[-1]["l_regs"] == lr:
                groups[-1]["end"] = y + (bounds[bounds.index(y) + 1] - y) \
                    if False else groups[-1]["end"]
                # extend: end = next bound after y
                groups[-1]["end"] = bounds[bounds.index(y) + 1]
                groups[-1]["geoms"].append(geom)
                groups[-1]["years"].append(y)
            else:
                groups.append({"start": y,
                               "end": bounds[bounds.index(y) + 1],
                               "winner": w, "loser": l, "w_regs": wr,
                               "l_regs": lr, "geoms": [geom],
                               "years": [y]})
        for g in groups:
            area = max(x.area for x in g["geoms"])
            rec = {"states": [s1, s2], "winner": g["winner"],
                   "loser": g["loser"], "w_regs": g["w_regs"],
                   "l_regs": g["l_regs"], "start": g["start"],
                   "end": g["end"], "max_area": round(area, 2),
                   "years": g["years"]}
            if g["loser"] in TILES or any(r in TILES for r in g["l_regs"]):
                # loser is a tile region (or the losing side's regions
                # include a tile): tile carve
                for r in g["l_regs"]:
                    if r in TILES:
                        tile_carves[r].append(
                            {"start": g["start"], "end": g["end"],
                             "carve": sorted(set(g["w_regs"])),
                             "area": round(area, 2)})
            else:
                # state-vs-state: clean iff every losing region's whole
                # active interval lies inside [start, end)
                clean = True
                for r in g["l_regs"]:
                    for (s, e) in region_active.get(r, []):
                        if s < g["start"] or e > g["end"]:
                            clean = False
                rec["clean"] = clean
                if clean:
                    state_carves.append(rec)
                else:
                    engine_clip.append(rec)

    # merge consecutive tile-carve entries with identical carve sets
    tile_plan = {}
    for tile, entries in tile_carves.items():
        entries.sort(key=lambda e: e["start"])
        merged = []
        for e in entries:
            if merged and merged[-1]["end"] == e["start"] and \
                    merged[-1]["carve"] == e["carve"]:
                merged[-1]["end"] = e["end"]
                merged[-1]["area"] = max(merged[-1]["area"], e["area"])
            else:
                merged.append(dict(e))
        tile_plan[tile] = merged

    plan = {"tile_carves": tile_plan,
            "state_carves_clean": state_carves,
            "engine_clip": engine_clip}
    with open(os.path.join(BASE, "overlap_plan_v22.json"), "w",
              encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)

    print(f"pairs: {len(pair_rows)}")
    print(f"\n== TILE CARVES ({sum(len(v) for v in tile_plan.values())} intervals) ==")
    for tile, entries in tile_plan.items():
        print(f"  {tile}: {len(entries)} versions")
        for e in entries:
            print(f"    [{e['start']},{e['end']}) carve {e['carve']} "
                  f"(max {e['area']} deg2)")
    print(f"\n== STATE CARVES, CLEAN, no split needed ({len(state_carves)}) ==")
    for r in state_carves:
        print(f"  {r['loser']} loses to {r['winner']} "
              f"[{r['start']},{r['end']}) via {r['l_regs']} "
              f"(max {r['max_area']} deg2)")
    print(f"\n== ENGINE CLIP (split needed / ambiguous) ({len(engine_clip)}) ==")
    for r in engine_clip:
        print(f"  {r['loser']} vs {r['winner']} "
              f"[{r['start']},{r['end']}) loser regs {r['l_regs']} "
              f"(max {r['max_area']} deg2)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
