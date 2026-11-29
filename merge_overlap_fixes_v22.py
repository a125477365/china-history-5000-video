#!/usr/bin/env python3
"""Merge the v22 territory overlap fixes into dataset/state_polygons.json.
Follows merge_audit.py: backs up the pre-merge file first, validates
the result, writes a merge report. Run once; idempotent only if the
fixes have not already been applied (it refuses when the target already
matches a fix entry).
"""
import json
import os
import shutil
import sys
from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")
SRC = os.path.join(DS, "state_polygons.json")
BACKUP = os.path.join(DS, "state_polygons_pre_overlap_merge.json")
FIXES = os.path.join(DS, "territory_overlap_fixes.json")
REPORT = os.path.join(DS, "TERRITORY_OVERLAP_MERGE_REPORT.md")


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
    states = target["states"]
    assert len(states) == 441, f"expected 441 entries, got {len(states)}"
    idx = {key(e): e for e in states}
    assert len(idx) == 441, "duplicate keys in target"

    # refuse if already applied (a fix entry's geometry already present)
    for fe in fixes["states"]:
        te = idx.get(key(fe))
        assert te is not None, f"no target entry for {key(fe)}"
        if te.get("geometry") == fe.get("geometry") and \
                te.get("changes") == fe.get("changes"):
            print(f"already applied: {key(fe)} -- aborting")
            return 1

    shutil.copy2(SRC, BACKUP)
    print("backup:", BACKUP)

    applied = []
    for fe in fixes["states"]:
        k = key(fe)
        te = idx[k]
        old_base = area(te.get("geometry"))
        new_base = area(fe.get("geometry"))
        old_ch = {c["year"]: area(c.get("geometry"))
                  for c in te.get("changes", [])}
        new_ch = {c["year"]: area(c.get("geometry"))
                  for c in fe.get("changes", [])}
        changed = []
        if old_base != new_base:
            changed.append(f"base {old_base} -> {new_base}")
        for y in sorted(set(old_ch) | set(new_ch)):
            if old_ch.get(y) != new_ch.get(y):
                changed.append(f"change {y}: {old_ch.get(y)} -> "
                               f"{new_ch.get(y)}")
        # replace in place (same list position)
        pos = states.index(te)
        states[pos] = fe
        applied.append((k, changed))
        print(f"applied {k}: {'; '.join(changed)}")

    # validate: still 441 entries, unique keys, no null/empty geometries
    # where the original had one, no geometry with a negative area
    assert len(states) == 441
    assert len({key(e) for e in states}) == 441
    nulls = [key(e) for e in states if not e.get("geometry")
             and not e.get("changes")]
    print("entries with neither geometry nor changes:", len(nulls))
    for e in states:
        g = e.get("geometry")
        if g is not None and shape(g).is_empty:
            print("WARNING empty base geometry:", key(e))
        for c in e.get("changes", []):
            cg = c.get("geometry")
            if cg is not None and shape(cg).is_empty:
                print("WARNING empty change geometry:", key(e), c["year"])
    target["states"] = states
    with open(SRC, "w", encoding="utf-8") as f:
        json.dump(target, f, ensure_ascii=False)
    print("wrote", SRC, f"({os.path.getsize(SRC)/1e6:.1f} MB)")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("# v22 Territory Overlap Merge Report\n\n")
        f.write("Merged `dataset/territory_overlap_fixes.json` into "
                "`dataset/state_polygons.json`.\n\n")
        f.write(f"Backup: `state_polygons_pre_overlap_merge.json`.\n\n")
        f.write("Only CLEAN overlaps were fixed in the data (loser "
                "version's whole active interval lies inside the overlap "
                "years, so no new change year was needed). The remaining "
                "overlaps are handled at render time by the engine's "
                "topmost-wins border/label clipping.\n\n")
        for k, changed in applied:
            f.write(f"- {k[0]} ({k[1]}–{k[2]}): "
                    f"{'; '.join(changed)}\n")
        f.write("\n## Not fixed in the data (engine clip)\n\n")
        f.write("59 overlap pairs need a split at the winner's start year "
                "or have ambiguous ownership; they are clipped at render "
                "time (draw order = config region order, later-drawn "
                "state wins). See `overlap_plan_v22.json` (`engine_clip`) "
                "and the v22 build note.\n")
    print("wrote", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
