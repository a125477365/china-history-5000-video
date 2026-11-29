"""Build trial_threekingdoms_v16_config.json from the v15 config.

v16 changes (user 2026-11-29 12:18 "Beiwei so small?"): Beiwei's
territory data only. NOTHING else changes - same 22 events / 21
segments, same highlights, ruler panels, timeline, period titles,
dimming, map labels, and COLOURS.
- (1) state_polygons.json: Beiwei gains a 397 intermediate change
  (68.70 deg^2, full territory after taking Later Yan in 396-397;
  see build_beiwei_397.py). Before, Beiwei had only the 386 base
  (3.0 deg^2) and the 439 change (146.45), so the video kept it tiny
  all the way to 420.
- (2) territories.py V5_STATE_REGIONS: Beiwei splits [397], so the
  builder creates a Beiwei_397 region (full 397 territory).
- (3) This config: control['Beiwei'] shortens to [386,397),
  control['Beiwei_397'] = [397,421); 'Beiwei_397' inserted into
  regions immediately after 'Beiwei' (same paint layer: after Later
  Qin, before Southern Yan / Northern Yan, so Henan shows Beiwei's
  from 397 and Shandong/Longcheng still show Southern/Northern Yan's).
- (4) COLOUR FREEZE: the palette algorithm (political_map_palette)
  would reassign 4 states (Northern Yan, Southern Yan, Xia,
  Huan Chu) because Beiwei_397 changes the adjacency graph, and the
  task requires colours unchanged. So the v15 engine's FINAL colours
  (computed by instantiating the Engine on the v15 config) are pinned
  into this config's "colors" and political_map_palette is turned
  OFF. Verified safe: none of Beiwei_397's new neighbours
  (Northern Yan, Southern Yan, Later Yan, Later Qin, Xia) shares
  Beiwei's cyan [71,187,192] in the v15 final colours.
Engine flag "map_labels_v14" stays on; the v14 label engine will put
Beiwei's label at the polylabel centre of the large 397 territory
instead of the cramped tiny Daidi patch.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "trial_threekingdoms_v15_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v16"
cfg["output"] = "trial_threekingdoms_v16.mp4"
cfg["preview"] = "trial_threekingdoms_v16_preview.mp4"

# control: Beiwei base [386,397), Beiwei_397 [397,421)
assert cfg["control"]["北魏"] == [[386, 421, "北魏"]], cfg["control"]["北魏"]
cfg["control"]["北魏"] = [[386, 397, "北魏"]]
cfg["control"]["北魏_397"] = [[397, 421, "北魏"]]

# regions: insert Beiwei_397 immediately after Beiwei (same paint layer)
regions = cfg["regions"]
assert "北魏_397" not in regions
i = regions.index("北魏")
regions.insert(i + 1, "北魏_397")
# 山东 (analogous-state fix, step 3): Eastern Jin / Liu Song held
# Shandong 410-420 but the Shu/Wu tiles do not include it, so it gets
# its own region (added to the builder in territories.py).
assert "山东" not in regions
cfg["control"]["山东"] = [[410, 420, "东晋"], [420, 421, "刘宋"]]
regions.insert(regions.index("南燕") + 1, "山东")
cfg["regions"] = regions

# (4) colour freeze: pin the v15 engine's final colours, turn the
# palette recomputation off (it would reassign 4 states).
from timeline_engine import Engine as _Engine
with open(os.path.join(BASE, "trial_threekingdoms_v15_config.json"),
          encoding="utf-8") as f:
    _v15cfg = json.load(f)
_eng15 = _Engine(_v15cfg)
v15_final = {k: list(v) for k, v in _eng15.colors.items()}
cfg["colors"] = v15_final
cfg["political_map_palette"] = False
print("colour freeze: pinned", len(v15_final), "final v15 colours; "
      "political_map_palette off")

cfg.pop("_rules_v15", None)
cfg["_rules_v16"] = {
    "beiwei_397": "v16 only: Beiwei gains a 397 intermediate change "
                  "(68.70 deg^2, full territory after taking Later Yan "
                  "396-397; base 3.0 + LaterYan base + Shanxi - "
                  "LaterYan397 remnant - SouthernYan - NorthernYan; "
                  "see build_beiwei_397.py). Control switches Beiwei "
                  "-> Beiwei_397 at 397. ANALOGOUS FIX (step 3): "
                  "Shandong gets its own region, controlled by "
                  "Eastern Jin [410,420) and Liu Song [420,421) - "
                  "they held it 410-420 but the Shu/Wu tiles do not "
                  "include it, so it was blank at 420. No other "
                  "important state in 220-420 had the same defect "
                  "(Former Qin already has its 370 change; Later Qin's "
                  "base is already overstated; Eastern Jin's other "
                  "410-417 gains are small/brief). COLOURS FROZEN to "
                  "the v15 engine's final colours "
                  "(political_map_palette off) because the palette "
                  "algorithm would otherwise reassign Northern Yan / "
                  "Southern Yan / Xia / Huan Chu on the changed "
                  "adjacency graph; verified no Beiwei_397 neighbour "
                  "shares Beiwei's cyan, and Eastern Jin (light blue) "
                  "/ Liu Song (rose) differ from Beiwei's cyan where "
                  "Shandong meets Beiwei. Everything else identical "
                  "to v15: 22 events / 21 segments, equal heights, "
                  "geographic stacking, per-piece labels, transparent "
                  "ruler panel, fixed triangle x=960, 1yr=10px, "
                  "DIM_ALPHA 180, dynamic period titles, v14 map "
                  "labels; 304 前赵-above-西晋 stacking kept "
                  "(central-dynasty override still undecided).",
}

with open(os.path.join(BASE, "trial_threekingdoms_v16_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)

# sanity: identical to v15 except name/output/preview/control/regions/
# colours(frozen to v15 final)/palette-flag/rules
with open(os.path.join(BASE, "trial_threekingdoms_v15_config.json"),
          encoding="utf-8") as f:
    v15 = json.load(f)
diff = {}
for k in set(list(cfg) + list(v15)):
    if cfg.get(k) != v15.get(k):
        diff[k] = (v15.get(k), cfg.get(k))
print("events:", len(cfg["events"]),
      "segments:", len(cfg["segments"]))
print("keys differing from v15:", sorted(diff))
for k in sorted(diff):
    if k.startswith("_rules"):
        continue
    if k == "control":
        print("  control 北魏:", diff[k][0]["北魏"], "->", diff[k][1]["北魏"])
        print("  control 北魏_397:", diff[k][1].get("北魏_397"))
        other = {r: (diff[k][0].get(r), diff[k][1].get(r))
                 for r in set(list(diff[k][0]) + list(diff[k][1]))
                 if diff[k][0].get(r) != diff[k][1].get(r)}
        print("  other control diffs:", {r: v for r, v in other.items()
                                         if r not in ("北魏", "北魏_397")})
    elif k == "regions":
        print("  regions: v15", len(diff[k][0]), "-> v16", len(diff[k][1]),
              "| added:", set(diff[k][1]) - set(diff[k][0]))
    elif k == "colors":
        print("  colors: frozen to v15 final (input was v5 colours); "
              "北魏:", diff[k][1].get("北魏"))
    else:
        print(" ", k, "->", diff[k][1])
assert cfg["events"] == v15["events"]
assert cfg["segments"] == v15["segments"]
assert cfg["lanes"] == v15["lanes"]
assert cfg["period_titles"] == v15["period_titles"]
assert cfg["colors"] == v15_final
assert cfg["political_map_palette"] is False
assert cfg["control"]["北魏"] == [[386, 397, "北魏"]]
assert cfg["control"]["北魏_397"] == [[397, 421, "北魏"]]
assert cfg["control"]["山东"] == [[410, 420, "东晋"], [420, 421, "刘宋"]]
assert cfg["regions"][cfg["regions"].index("北魏") + 1] == "北魏_397"
assert "山东" in cfg["regions"]
print("events/segments/lanes/period_titles identical to v15 OK; "
      "colours frozen to v15 final OK; "
      "duration =", len(cfg["segments"]) * 4 + 4, "s =",
      (len(cfg["segments"]) * 4 + 4) * 24, "frames")
