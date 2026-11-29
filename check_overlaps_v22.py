#!/usr/bin/env python3
"""Compute ALL pairwise territory overlaps in the trial range, at every
control-interval year (not just the 6 sampled years in ANALYSIS_V22_CYF.md).
Uses the engine's own territories + control map. Prints every pair of
states whose drawn territories overlap, with area, centroid and bounds
of the overlap polygon, so the v22 fix can decide ownership per pair.

Usage: python3 check_overlaps_v22.py [config.json]
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        BASE, "trial_threekingdoms_v21_config.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    # Build territories without constructing the full Engine (which
    # precomputes masks/borders/timeline — slow). Import the builder.
    from territories import BUILDERS
    territories = BUILDERS[cfg["territory_builder"]]()
    regions = cfg["regions"]
    control = cfg["control"]
    y0, y1 = cfg["year_start"], cfg["year_end"]

    def controller(region, year):
        for s, e, state in control.get(region, []):
            if s <= year < e:
                return state
        return None

    # control-boundary years: every interval start in the trial
    bounds = {y0, y1 + 1}
    for segs in control.values():
        for s, e, _ in segs:
            bounds.add(s)
            bounds.add(e)
    bounds = sorted(b for b in bounds if y0 <= b <= y1 + 1)
    print(f"control intervals: {len(bounds)-1}  bounds={bounds}")

    # key states (on the timeline) — overlaps touching a key fill are
    # the visible "line inside a country" cases.
    key_states = {s for lane in cfg.get("lanes", [])
                  for _, _, s, _ in lane}

    # (pair) -> {year: area}
    found = {}
    for i in range(len(bounds) - 1):
        y = bounds[i]
        by_state = defaultdict(list)
        for r in regions:
            st = controller(r, y)
            if st is None:
                continue
            g = territories.get(r)
            if g is None or g.is_empty:
                continue
            by_state[st].append(g)
        unions = {}
        for st, gs in by_state.items():
            u = unary_union(gs)
            if u is not None and not u.is_empty:
                unions[st] = u
        sts = sorted(unions)
        for a in range(len(sts)):
            for b in range(a + 1, len(sts)):
                s1, s2 = sts[a], sts[b]
                inter = unions[s1].intersection(unions[s2])
                if inter is None or inter.is_empty:
                    continue
                ar = inter.area
                if ar < 0.01:
                    continue
                key = (s1, s2)
                c = inter.centroid
                bb = inter.bounds
                found.setdefault(key, []).append(
                    (y, round(ar, 2), round(c.x, 2), round(c.y, 2),
                     tuple(round(v, 2) for v in bb)))
    print(f"\noverlapping pairs: {len(found)}")
    for (s1, s2), rows in sorted(found.items(),
                                 key=lambda kv: -max(r[1] for r in kv[1])):
        keytag = ""
        if s1 in key_states or s2 in key_states:
            keytag = "  <-- touches KEY fill"
        print(f"\n{s1} -- {s2} (max {max(r[1] for r in rows):.2f} deg2){keytag}")
        for y, ar, cx, cy, bb in rows:
            print(f"   year {y}: {ar:.2f} deg2  centroid lon {cx} lat {cy}  "
                  f"bounds lon {bb[0]}-{bb[2]} lat {bb[1]}-{bb[3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
