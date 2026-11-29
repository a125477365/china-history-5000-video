# v22 Territory Overlap Merge Report

Merged `dataset/territory_overlap_fixes.json` into `dataset/state_polygons.json`.

Backup: `state_polygons_pre_overlap_merge.json`.

Only CLEAN overlaps were fixed in the data (loser version's whole active interval lies inside the overlap years, so no new change year was needed). The remaining overlaps are handled at render time by the engine's topmost-wins border/label clipping.

- 前凉 (301–376): change 324: 225.28 -> 175.97
- 前赵 (304–329): change 316: 36.53 -> 35.7; change 323: 39.47 -> 38.26
- 后燕 (384–407): change 394: 86.66 -> 84.98
- 后秦 (384–417): change 405: 51.53 -> 30.27
- 成汉 (304–347): change 334: 90.39 -> 87.61
- 西燕 (384–394): change 386: 16.0 -> 15.17

## Not fixed in the data (engine clip)

59 overlap pairs need a split at the winner's start year or have ambiguous ownership; they are clipped at render time (draw order = config region order, later-drawn state wins). See `overlap_plan_v22.json` (`engine_clip`) and the v22 build note.
