"""Build trial_threekingdoms_v14_config.json from the v13 config.

v14 changes (user 2026-11-29 11:29): map labels only. NOTHING else
changes — same 22 events / 21 segments, same highlights, colours,
ruler panels, timeline, dimming.
- (1) Every state's name sits at the CENTRE of its territory
  (polylabel = centre of the largest inscribed circle of the
  largest component), not at representative_point() which can sit
  on an edge (v13: 蜀 at 250, 后赵 at 320).
- (2) Font size fits INSIDE the shape (sampled against the polygon,
  not just the bounding-box width) and is capped at ~75% of the
  bbox width / ~55% of the bbox height, so a label never dominates
  its state (v13: 北魏's label overflowed its tiny territory at
  390; 于阗国 at 84px filled its whole territory).
- (3) A state too small to fit even the 24px label inside gets its
  name OUTSIDE, joined by a thin leader line to the nearest free
  spot (v13: 北凉/南凉/西秦/后仇池/宕昌 had no label at all at
  420). Leader lines never cross another label's TEXT or the fixed
  overlays (ruler panel / event text / title / current-year label);
  they may pass within 4px of a label's edge. Leader spots: 8
  directions x 3 rings (gap 14/30/50), smallest states first.
- (4) Labels still never overlap (largest first). The SIZE is set
  by the polylabel centre; alternative centres (grid-sampled
  fattest spots inside the same territory) are used ONLY to
  relocate a label that would otherwise cover a neighbouring
  small state's anchor — never to inflate the size (the first
  alt-centre build let 吐谷浑 claim 84px, far too big).
- (5) A big state's label must not cover another drawn state's
  anchor (its label centre): a label sitting on a small neighbour
  buries it, so no leader line can reach it (v14: 后秦@390 covered
  宕昌/后仇池）.
Engine flag: "map_labels_v14": true.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "trial_threekingdoms_v13_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v14"
cfg["output"] = "trial_threekingdoms_v14.mp4"
cfg["preview"] = "trial_threekingdoms_v14_preview.mp4"
cfg["map_labels_v14"] = True
cfg["label_settings"] = {
    "centre": "polylabel (largest inscribed circle of largest "
              "component)",
    "in_state_tiers": [84, 60, 42, 30, 24],
    "in_state_width_cap": 0.75,
    "in_state_height_cap": 0.55,
    "leader_sizes": [30, 24, 18],
    "leader_gap_px": [14, 30, 50],
    "leader_line_width": 2,
    "leader_order": "smallest first",
    "leader_line_test": "must not cross another label's TEXT "
                       "(placed boxes shrunk by 6px)",
    "alt_centres": "grid-sampled fattest spots inside the same "
                   "territory; relocation only, never to inflate size",
    "anchor_rule": "a label must not cover another drawn state's "
                   "anchor (label centre)",
}

cfg.pop("_rules_v13", None)
cfg["_rules_v14"] = {
    "map_labels": "v14 only: labels at the territory centre "
                  "(polylabel), size fitted inside the shape "
                  "(<=75% bbox width, <=55% bbox height) and set "
                  "by the polylabel centre (alt centres relocate "
                  "only, never inflate size); a label must not "
                  "cover another drawn state's anchor; leader "
                  "lines for states too small to fit a label "
                  "inside (smallest first, 8 directions x 3 rings "
                  "gap 14/30/50, lines never cross another "
                  "label's text or the fixed overlays), no "
                  "overlaps. Everything else identical to v13: 22 "
                  "events / 21 segments, equal heights, geographic "
                  "stacking, per-piece labels, transparent ruler "
                  "panel, fixed triangle x=960, 1yr=10px, "
                  "DIM_ALPHA 180, v12 colour assignment; 304 "
                  "前赵-above-西晋 stacking kept (central-dynasty "
                  "override still undecided).",
}

with open(os.path.join(BASE, "trial_threekingdoms_v14_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)

# sanity: identical to v13 except name/output/preview/label settings
with open(os.path.join(BASE, "trial_threekingdoms_v13_config.json"),
          encoding="utf-8") as f:
    v13 = json.load(f)
diff = {}
for k in set(list(cfg) + list(v13)):
    if cfg.get(k) != v13.get(k):
        diff[k] = (v13.get(k), cfg.get(k))
print("events:", len(cfg["events"]),
      "segments:", len(cfg["segments"]))
print("keys differing from v13:", sorted(diff))
for k in sorted(diff):
    if k.startswith("_rules"):
        continue
    print(" ", k, "->", diff[k][1])
assert cfg["events"] == v13["events"]
assert cfg["segments"] == v13["segments"]
assert cfg["colors"] == v13["colors"]
assert cfg["lanes"] == v13["lanes"]
assert cfg["control"] == v13["control"]
assert cfg["regions"] == v13["regions"]
print("events/segments/colors/lanes/control/regions identical to v13 OK; "
      "duration =", len(cfg["segments"]) * 4 + 4, "s =",
      (len(cfg["segments"]) * 4 + 4) * 24, "frames")
