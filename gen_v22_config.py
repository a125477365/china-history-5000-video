#!/usr/bin/env python3
"""Build trial_threekingdoms_v22_config.json from the v21 config:
- versioned tiles (魏/蜀/吴) replace the plain tiles in `regions`
  (first, so tiles are still drawn bottom) and in `control`
  (entries from tile_control_v22.json);
- 辽东/山东 unchanged;
- name/output/preview updated; _rules_v22 note added.
Everything else is copied verbatim from v21.
"""
import json
import os
import sys
from collections import OrderedDict

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    with open(os.path.join(BASE, "trial_threekingdoms_v21_config.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(BASE, "tile_control_v22.json"),
              encoding="utf-8") as f:
        tile_ctrl = json.load(f)
    with open(os.path.join(BASE, "dataset", "tile_versions_v22.json"),
              encoding="utf-8") as f:
        tv = json.load(f)

    version_keys = {"魏": [], "蜀": [], "吴": []}
    for k in tv["regions"]:
        for t in ("魏", "蜀", "吴"):
            if k.startswith(t + "_"):
                version_keys[t].append(k)
    for t in version_keys:
        version_keys[t].sort(key=lambda k: int(k.split("_")[1]))

    # regions: versioned tiles first, then 辽东/山东, then state regions
    # (v21 order minus the three plain tiles)
    new_regions = []
    for t in ("魏", "蜀", "吴"):
        new_regions.extend(version_keys[t])
    for r in cfg["regions"]:
        if r in ("魏", "蜀", "吴"):
            continue
        new_regions.append(r)
    cfg["regions"] = new_regions

    # control: replace the three tiles with versioned entries
    new_control = OrderedDict()
    for r, entries in cfg["control"].items():
        if r in ("魏", "蜀", "吴"):
            continue
        new_control[r] = entries
    for tile, entries in tile_ctrl.items():
        per_key = OrderedDict()
        for (key, a, b, cst) in entries:
            per_key.setdefault(key, []).append([a, b, cst])
        for key, ents in per_key.items():
            new_control[key] = ents
    # keep the tile versions at the front of the control dict (cosmetic)
    ordered = OrderedDict()
    for t in ("魏", "蜀", "吴"):
        for k in version_keys[t]:
            if k in new_control:
                ordered[k] = new_control[k]
    for r, entries in new_control.items():
        if r not in ordered:
            ordered[r] = entries
    cfg["control"] = ordered

    cfg["name"] = "trial_threekingdoms_v22"
    cfg["output"] = "trial_threekingdoms_v22.mp4"
    cfg["preview"] = "trial_threekingdoms_v22_preview.mp4"
    cfg.pop("_rules_v21", None)
    cfg["_rules_v22"] = {
        "fix1_ink_centring": "v22 FIX 1 (RULES.md §3): ALL band and map "
            "labels are centred by the visible INK box (textbbox), not "
            "the font EM box -- the EM box sits ~28-30% of the font size "
            "above the ink (28px -> 8px low, 84px -> 24px low). Engine "
            "helper _ink_metrics/_ink_centre_y; _fits uses the ink box. "
            "Top-anchored text (axis years, event text, titles, current "
            "year) is unaffected.",
        "fix2_no_dark_bar": "v22 FIX 2 (RULES.md §3): the dark "
            "(60,50,20) strip below the timeline bands is removed in "
            "all three precompute paths; the axis moves up to TY1+10 so "
            "no blank band is left. The soft shadow under the timeline "
            "was evaluated on a rendered frame (see the v22 build note "
            "for the verdict).",
        "fix3_timing_unchanged": "v22 FIX 3: timing UNCHANGED -- 4 s "
            "per segment (96 frames), 21 segments + 96-frame hold = "
            "2112 frames = 88.0 s. Frame-verified in v21 (event text, "
            "ruler panel and highlight all switch on the segment "
            "boundary).",
        "fix4_no_overlap_lines": "v22 FIX 4 (RULES.md §8): territory "
            "overlaps no longer draw a border line inside a country. "
            "Three layers: (a) 11 clean state-vs-state overlaps fixed "
            "in the data (dataset/territory_overlap_fixes.json merged "
            "into state_polygons.json; backup "
            "state_polygons_pre_overlap_merge.json); (b) the three tiles "
            "are versioned per carve set (dataset/tile_versions_v22.json, "
            "29 versions: 魏 9, 蜀 17, 吴 3; 辽东/山东 need none) so a "
            "state inside a tile is cut out of the tile; (c) the engine "
            "clips borders and label anchors to the visible (topmost-"
            "wins) geometry at render time for the remaining 59 "
            "overlaps, which need a split at the winner's start year "
            "or have ambiguous ownership (see overlap_plan_v22.json).",
        "fix5_labels_on_own_fill": "v22 FIX 5 (RULES.md §8): every map "
            "label sits inside its own state's visible fill (anchors "
            "computed on the visible geometry after draw order) and "
            "leader-line placement rejects any position whose label "
            "box would sit on a neighbouring state's fill.",
        "kept_from_v21": "Everything else from v21 is kept: full "
            "'name + years' label centred on the whole band, 后赵 bare "
            "names only (no full label), non-key states name-only (no "
            "fill), three-tier map labels, pure-white band labels "
            "capped ~28px, white playhead line crossing the text, "
            "22 events / 21 segments, period titles, colours, "
            "dim_fill_alpha=150, base_brightness=0.85, bottom-right "
            "gold current-year label, map-continuity mechanism.",
    }

    with open(os.path.join(BASE, "trial_threekingdoms_v22_config.json"),
              "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    print("regions:", len(cfg["regions"]))
    print("tile versions:", {t: len(v) for t, v in version_keys.items()})
    print("wrote trial_threekingdoms_v22_config.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
