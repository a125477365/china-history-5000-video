"""Build trial_threekingdoms_v19_config.json from the v18 config.

v19 changes (user 2026-11-29 16:08, two fixes; RULES.md §§3, 7, 8).
The user says v18's FIX 1 and FIX 2 went the WRONG direction — both
are reverted and redone the user's way:

- FIX 1 (timeline band-label font): REVERT v18's bold+dark-outline and
  the white-playhead-line breaks (the line crosses the text again, as
  in v17 and earlier). The problem was SIZE, not weight: band-label
  fonts are now BIGGER and PURE WHITE, sized by the band piece's area
  (taller/wider piece = bigger font; never overflowing the piece,
  never unreadably small) via the new engine helper
  _band_label_font (min(h-4, 44), shrink to fit width, floor 12px).
  Engine-side only.
- FIX 2 (non-key states): non-key (map-only) states get NO fill colour
  at all on the map — bare terrain + name only (they must not consume
  any palette colour). Key states keep their colours, dimmed at
  dim_fill_alpha=150 when not highlighted, as in v18. Map labels come
  in THREE tiers: highlighted LARGEST, key states MEDIUM, non-key
  states SMALLEST (engine-side, _draw_map_labels_v14).
  The v18 terrain darkening (base_brightness 0.85) and the v18
  current-year label position (bottom-right, gold, above the period
  title) are KEPT.

NOTHING else changes: same 22 events / 21 segments, same
highlight_states, ruler panels, timeline stack, period titles,
colours, dim_fill_alpha=150, and the v17 map-continuity mechanism
(26 change years, 0.5 s crossfade) is untouched.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE, "trial_threekingdoms_v18_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v19"
cfg["output"] = "trial_threekingdoms_v19.mp4"
cfg["preview"] = "trial_threekingdoms_v19_preview.mp4"

cfg["_rules_v19"] = {
    "fix1_band_label_size": "v19 FIX 1 (RULES.md §3): v18 bold+outline and playhead-line breaks REVERTED. Band labels are now plain PURE WHITE text sized by the band piece's area via engine helper _band_label_font (fsize = min(h-4, 44), shrink by 1px until the text fits the piece width, floor 12px; fall back to the bare name, then skip). The white playhead line crosses the text as before. Timeline font sizes are bigger than v18's uniform 18px wherever the piece allows.",
    "fix2_nonkey_name_only": "v19 FIX 2 (RULES.md §7/§8): non-key (map-only) states get NO fill colour on the map — bare terrain + thin white border + name only. Key states keep their colours (highlighted opaque, others dimmed at dim_fill_alpha=150 as in v18). Map labels in three tiers (engine _draw_map_labels_v14): highlighted largest (in-state 84/60/42/30/24, leader 30/24/18), key states medium (in-state 42/30, leader 24/18), non-key states smallest (in-state 24, leader 18). Non-highlighted labels stay dimmed grey.",
    "kept_from_v18": "Terrain darkening base_brightness=0.85 and the current-year label at bottom-right (gold, above the period title) are kept from v18.",
}

with open(os.path.join(BASE, "trial_threekingdoms_v19_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print("wrote trial_threekingdoms_v19_config.json")
print("dim_fill_alpha:", cfg["dim_fill_alpha"],
      "base_brightness:", cfg["base_brightness"])
