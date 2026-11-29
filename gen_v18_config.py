"""Build trial_threekingdoms_v18_config.json from the v17 config.

v18 changes (user 2026-11-29 15:37, three fixes; RULES.md §§1, 3, 7):
- FIX 1 (timeline fonts): engine-side only — band labels now BOLD +
  dark outline (text_with_outline) and the white playhead line breaks
  where it would cross a band-label character (recorded label rects
  in the strip precompute). Axis year labels and the ruler panel
  already use text_with_outline; no change needed there.
- FIX 2 (non-highlighted states coloured, just dimmed): engine-side
  revert of v17's bare-terrain no-fill — non-highlighted states are
  filled with their own colours at dim_fill_alpha (210, config here),
  highlighted states stay opaque + bright border + big white label.
  Base terrain darkened slightly (base_brightness 0.85) so map labels
  read clearly. Both are config values so the level can be tuned
  without touching the engine.
- FIX 3 (current-year label): engine-side only — the "公元xx" label
  moves from the centre (y=690 under the triangle) to the bottom-right
  above the period title, bright gold 44px bold + dark outline,
  right-aligned to TX1.

NOTHING else changes: same 22 events / 21 segments, same
highlight_states, ruler panels, timeline stack, period titles,
colours (political_map_palette stays off), and the v17 map-continuity
mechanism (26 change years, 0.5 s crossfade) is untouched.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE, "trial_threekingdoms_v17_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v18"
cfg["output"] = "trial_threekingdoms_v18.mp4"
cfg["preview"] = "trial_threekingdoms_v18_preview.mp4"

# v18 tunables (RULES.md §7). dim_fill_alpha was tried at 210 first
# (the brief's suggestion) and at 150: at 210 the dimming is too
# subtle — the big dimmed states still compete with the highlighted
# one; at 150 the highlighted state pops at a glance while the other
# states' colours stay distinguishable. 150 it is.
cfg["dim_fill_alpha"] = 150   # non-highlighted fill alpha (0-255)
cfg["base_brightness"] = 0.85  # terrain base darkening (1.0 = unchanged)

cfg["_rules_v18"] = {
    "fix1_timeline_fonts": "v18 FIX 1 (RULES.md §3): band labels BOLD + dark outline (text_with_outline) in all three timeline precompute paths; the white playhead line is drawn in segments that skip band-label rects (recorded at precompute, strip coords for the sliding path, frame coords for the non-sliding path). Axis labels / ruler panel already outlined.",
    "fix2_dimmed_colours": "v18 FIX 2 (RULES.md §7): v17 bare-terrain no-fill REVERTED. Non-highlighted states are filled with their own colours at dim_fill_alpha=150 (semi-transparent over the terrain); highlighted states stay opaque + bright border + big white label; non-highlighted labels stay dimmed small (v17). dim_fill_alpha was tried at 210 first (too subtle — big dimmed states still competed) and at 150 (highlighted pops at a glance, other colours still distinguishable). Terrain base darkened (base_brightness=0.85) so labels read clearly.",
    "fix3_year_label": "v18 FIX 3 (RULES.md §1): the fixed current-year label moves from centre y=690 to bottom-right above the period title (TITLE_Y-12-44=689), bright gold #FFB300, 44px bold + dark outline, right-aligned to TX1. The leader-line avoidance zone for it moves to (1490,680,1912,740). Nothing at the centre any more.",
}

with open(os.path.join(BASE, "trial_threekingdoms_v18_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print("wrote trial_threekingdoms_v18_config.json")
print("dim_fill_alpha:", cfg["dim_fill_alpha"],
      "base_brightness:", cfg["base_brightness"])
