"""Build trial_threekingdoms_v17_config.json from the v16 config.

v17 changes (user 2026-11-29 15:04, two fixes; RULES.md §§7-8):
- FIX 1 (map changes continuously with time): rebuild the trial's
  territory control from the CURRENT merged dataset/state_polygons.json
  (post-audit merge 2026-11-29 13:40; v16 was built from PRE-audit
  data). The split list in territories.py V5_STATE_REGIONS is now
  EVERY change year in (220, 420] for the per-state regions, so the
  control map gains 17 new split regions (前凉_324, 前赵_323,
  成汉_314, 成汉_334, 吐谷浑_329, 前秦_371, 前秦_373, 前秦_376,
  后燕_394, 后秦_405, 西燕_386, 后凉_397, 后凉_400, 北凉_411,
  西凉_405, 北燕_410, 夏_418) and the corrected bases (后秦 16.16,
  前凉 50.16, 西燕 5.45, 桓楚 226.13). 北魏's 397 change (68.70)
  is verified still present in the merged file. The v16 山东 fix is
  kept (东晋 [410,420), 刘宋 [420,421)). One boundary correction:
  前秦_383 now starts at 383 (the data's change year), not 384 —
  v16's 384 was the only split that did not follow the "change at Y
  -> active from Y" convention the other five splits use.
  The tiles (魏/蜀/吴/辽东） keep their v16 control exactly (their
  geometries are hand-built, not from the dataset; 东晋's dataset
  changes 347/405/413/417/418 are expressed through the regions
  ending / the 山东 region, not through the tiles).
- FIX 2 (highlight): engine-side only (timeline_engine.py) — the
  config's events/highlight_states, colours and lanes are unchanged.
  The dim layer (DIM_ALPHA) is gone; the map now fills ONLY the
  highlighted state(s) (opaque) with a bright border.

NOTHING else changes: same 22 events / 21 segments, same
highlight_states, ruler panels, timeline, period titles, and the
FROZEN v15/v16 colours (political_map_palette stays off).
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
Y0, Y1 = 220, 421  # trial range, half-open [220, 421)

with open(os.path.join(BASE, "trial_threekingdoms_v16_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)
with open(os.path.join(BASE, "trial_threekingdoms_v15_config.json"),
          encoding="utf-8") as f:
    v15 = json.load(f)

cfg["name"] = "trial_threekingdoms_v17"
cfg["output"] = "trial_threekingdoms_v17.mp4"
cfg["preview"] = "trial_threekingdoms_v17_preview.mp4"

# ---- rebuild control + regions for the per-state regions ----
# Import the v17 split list (same file the engine's builder uses).
import sys
sys.path.insert(0, BASE)
from territories import V5_STATE_REGIONS

# Tile regions keep their v16 control EXACTLY (hand-built geometries).
TILES = ("魏", "蜀", "吴", "辽东", "山东")
tile_control = {r: cfg["control"][r] for r in TILES}

new_control = dict(tile_control)
new_regions = ["魏", "蜀", "吴", "辽东"]
for name, start, end, splits in V5_STATE_REGIONS:
    splits = sorted(splits)
    # versions: base [start, y1), NAME_y1 [y1, y2), ... last [yk, end)
    bounds = [start] + splits + [end]
    for i in range(len(bounds) - 1):
        s, e = bounds[i], bounds[i + 1]
        region = name if i == 0 else f"{name}_{bounds[i]}"
        # clip to the trial range; drop empty intervals
        cs, ce = max(s, Y0), min(e, Y1)
        if cs < ce:
            new_control.setdefault(region, []).append([cs, ce, name])
        new_regions.append(region)
    # 山东 is painted right after 南燕 (v16 paint order: it must cover
    # 南燕 where they overlap in Shandong province).
    if name == "南燕":
        new_regions.append("山东")

# sanity: every region the builder creates is in the control map, and
# every control region is in the regions list
from territories import build_three_kingdoms_extended
built = build_three_kingdoms_extended()
built_regions = set(built)
assert set(new_control) == set(new_regions), (
    "control/regions mismatch",
    set(new_control) ^ set(new_regions))
assert built_regions == set(new_regions), (
    "builder/config regions mismatch",
    built_regions ^ set(new_regions))
# every split version's geometry must exist in the builder output
for name, start, end, splits in V5_STATE_REGIONS:
    for y in splits:
        assert f"{name}_{y}" in built, f"missing region {name}_{y}"

cfg["control"] = new_control
cfg["regions"] = new_regions

cfg.pop("_rules_v16", None)
cfg["_rules_v17"] = {
    "fix1_continuous_map": "v17 FIX 1 (RULES.md §8): territory control "
        "rebuilt from the audit-merged state_polygons.json (2026-11-29 "
        "13:40). 17 new split regions (every change year in (220,420] "
        "for the per-state regions): 前凉_324, 前赵_323, 成汉_314, "
        "成汉_334, 吐谷浑_329, 前秦_371, 前秦_373, 前秦_376, 后燕_394, "
        "后秦_405, 西燕_386, 后凉_397, 后凉_400, 北凉_411, 西凉_405, "
        "北燕_410, 夏_418. Corrected bases land automatically "
        "(后秦 16.16, 前凉 50.16, 西燕 5.45, 桓楚 226.13). 北魏 397 "
        "(68.70) verified still in the merged file. 山东 fix kept "
        "(东晋 [410,420), 刘宋 [420,421)). One boundary correction: "
        "前秦_383 starts at 383 (the data's change year), not 384 — "
        "v16's 384 was the only split not following 'change at Y -> "
        "active from Y'. Tiles (魏/蜀/吴/辽东） control unchanged. "
        "西秦 409 skipped (identical to base, no-op). Engine "
        "crossfades ~12 frames (0.5 s) centred on each change year.",
    "fix2_highlight": "v17 FIX 2 (RULES.md §7): engine-side only. The "
        "DIM_ALPHA dim layer is removed; the map now fills ONLY the "
        "highlighted state(s) (fully saturated, opaque) with a bright "
        "border, and leaves every other state unfilled (bare terrain, "
        "thin white border, dimmed small label). Events, "
        "highlight_states, colours, lanes unchanged.",
}

with open(os.path.join(BASE, "trial_threekingdoms_v17_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)

# ---- verification: diff vs v16, and change-year coverage ----
with open(os.path.join(BASE, "trial_threekingdoms_v16_config.json"),
          encoding="utf-8") as f:
    v16 = json.load(f)
diff = {}
for k in set(list(cfg) + list(v16)):
    if cfg.get(k) != v16.get(k):
        diff[k] = (v16.get(k), cfg.get(k))
print("events:", len(cfg["events"]),
      "segments:", len(cfg["segments"]))
print("keys differing from v16:", sorted(diff))
assert cfg["events"] == v16["events"]
assert cfg["segments"] == v16["segments"]
assert cfg["lanes"] == v16["lanes"]
assert cfg["period_titles"] == v16["period_titles"]
assert cfg["colors"] == v16["colors"]
assert cfg["political_map_palette"] is False
assert cfg["control"]["山东"] == [[410, 420, "东晋"], [420, 421, "刘宋"]]
assert cfg["control"]["北魏"] == [[386, 397, "北魏"]]
assert cfg["control"]["北魏_397"] == [[397, 421, "北魏"]]
assert cfg["control"]["前秦_383"] == [[383, 394, "前秦"]]
for r in TILES:
    assert cfg["control"][r] == v16["control"][r], r
print("events/segments/lanes/period_titles/colors identical to v16 OK; "
      "tiles control identical OK; 北魏 397 + 山东 kept OK")

# change-year coverage: every change year in (220,420] for a drawn
# state must be a control boundary (a region start/end in the map)
bounds = {Y0, Y1}
for region, segs in cfg["control"].items():
    for s, e, _ in segs:
        bounds.add(s)
        bounds.add(e)
from shapely.geometry import shape
data = json.load(open(os.path.join(BASE, "dataset",
                                   "state_polygons.json")))
drawn = {n for n, _, _, _ in V5_STATE_REGIONS}
drawn |= {"曹魏", "蜀汉", "东吴", "西晋", "东晋", "刘宋"}
missing = []
covered = []
for s in data["states"]:
    if s["name"] not in drawn:
        continue
    if not (s["start"] < Y1 and s["end"] > Y0):
        continue
    for c in s.get("changes", []):
        y = c["year"]
        if Y0 < y <= 420 and c.get("geometry"):
            # 西秦 409 is a no-op (geometry identical to its base,
            # 2.97 deg^2): nothing moves, so it is intentionally
            # NOT a control boundary.
            if (s["name"], s["start"], y) == ("西秦", 385, 409):
                continue
            if y in bounds:
                covered.append((s["name"], y))
            else:
                missing.append((s["name"], y))
print(f"change years in (220,420] covered as control boundaries: "
      f"{len(covered)}; missing: {missing}")
# 西秦 409 is a no-op (identical geometry) and is intentionally not a
# boundary; 吐谷浑 329-slice 405 belongs to the skipped duplicate
# slice; 东晋's tile changes are expressed via region ends / 山东.
assert not missing, missing
print("regions:", len(cfg["regions"]), "control entries:",
      len(cfg["control"]), "map bounds:", len(bounds))
print("duration =", len(cfg["segments"]) * 4 + 4, "s =",
      (len(cfg["segments"]) * 4 + 4) * 24, "frames")
