"""Build trial_threekingdoms_v20_config.json from the v19 config.

v20 changes (user 2026-11-29 16:36, one fix; RULES.md §3).
The user says v19's timeline band-label fonts are now TOO BIG
(36px for 3 states alive, 44px for 2 states). Dial them back to a
middle ground: bigger than v18's uniform 18px (which the user said
was too small), smaller than v19's 36-44px.

ONLY the font cap changes, engine-side in _band_label_font:
fsize = min(h-4, 44) -> min(h-4, 28). Same area-scaling helper,
same pure-white no-outline text, same white playhead line crossing
the text. Expected sizes: 1-3 states alive -> ~28px; 4 states ->
~26px; 5 states (24px bands) -> ~20px (band-height limited,
unchanged from v19).

NOTHING else changes: same 22 events / 21 segments, same
highlight_states, ruler panels, timeline stack, period titles,
colours, dim_fill_alpha=150, base_brightness=0.85, bottom-right gold
current-year label, non-key states name-only, three-tier map labels,
real alpha-composite dimming, and the v17 map-continuity mechanism
(26 change years, 0.5 s crossfade) are untouched.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE, "trial_threekingdoms_v19_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v20"
cfg["output"] = "trial_threekingdoms_v20.mp4"
cfg["preview"] = "trial_threekingdoms_v20_preview.mp4"

cfg["_rules_v20"] = {
    "fix1_band_label_cap_28": "v20 FIX (RULES.md §3): timeline band-label font cap lowered 44 -> 28px (engine helper _band_label_font: fsize = min(h-4, 28), shrink by 1px until the text fits the piece width, floor 12px; fall back to the bare name, then skip). Same area scaling, same pure-white no-outline text, same white playhead line crossing the text. Expected: 1-3 states alive ~28px, 4 states ~26px, 5 states (24px bands) ~20px — bigger than v18's 18px, smaller than v19's 36-44px.",
    "kept_from_v19": "Everything else from v19 is kept: non-key states name-only (no fill), three-tier map labels, real alpha-composite dimming (dim_fill_alpha=150), terrain base_brightness=0.85, current-year label bottom-right gold above the period title, 22 events / 21 segments, period titles, colours, map-continuity mechanism.",
}

with open(os.path.join(BASE, "trial_threekingdoms_v20_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print("wrote trial_threekingdoms_v20_config.json")
print("dim_fill_alpha:", cfg["dim_fill_alpha"],
      "base_brightness:", cfg["base_brightness"])
