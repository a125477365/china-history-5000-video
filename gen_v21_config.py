"""Build trial_threekingdoms_v21_config.json from the v20 config.

v21 changes (user 2026-11-29 17:06, one fix; RULES.md §3).
The user asks, with a screenshot: why is "魏 220-265" not at the
horizontal centre of the 魏 band?

Root cause (parent's pixel measurement on v20 frame 251): the
dynamic strip splits each band into pieces at every alive-count
change, and the label code put the full "name + years" label on
the WIDEST piece, centred on that piece. 魏's widest piece is
229-263 (centre year 246), but the whole band is 220-265
(centre 242.5) — off by 3.5 years = 35px. 吴 is worse (8.5 years
= 85px), 前秦 worst (12 years = 120px).

Fix (engine-side, timeline_engine.py):
- The full label is centred on the WHOLE band: centre year
  cy = (s + e) / 2. It is drawn in the piece containing cy, at
  that piece's vertical centre, sized by that piece. No bare-name
  label on that piece; other pieces keep their bare names, and a
  bare name whose box would intersect the full label is skipped.
- The label can spill past its centre piece into neighbouring
  pieces of the same state, which sit at different heights, so
  the y is adjusted (helper _full_label_y) to keep the whole
  label on the state's band; the font shrinks 1px at a time
  before giving up.
- A state whose full label does not fit its centre piece even at
  12px gets the bare name there instead (no full label). In this
  trial that is 后赵 (centre piece 80px, label needs 74px at 12px
  but the helper needs <= 72px, and the spill would land on 前燕).
- The two non-dynamic label sites (non-sliding layer, non-dynamic
  strip) draw one label per lane segment and each state is a
  single segment, so the label is already centred on the whole
  band there — verified, no change needed.

NOTHING else changes: same 22 events / 21 segments, same
highlight_states, ruler panels, timeline stack, period titles,
colours, dim_fill_alpha=150, base_brightness=0.85, bottom-right
gold current-year label, non-key states name-only, three-tier map
labels, real alpha-composite dimming, font cap 28px, and the v17
map-continuity mechanism (26 change years, 0.5 s crossfade).
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE, "trial_threekingdoms_v20_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v21"
cfg["output"] = "trial_threekingdoms_v21.mp4"
cfg["preview"] = "trial_threekingdoms_v21_preview.mp4"

cfg["_rules_v21"] = {
    "fix1_full_label_whole_band_centre": "v21 FIX (RULES.md §3): the full 'name + years' label is centred on the state's WHOLE band (centre year (s+e)/2), drawn in the piece containing that year, at that piece's vertical centre, sized by that piece — NOT on the widest piece (v20 bug: 魏 +35px, 吴 -85px, 前秦 -120px). No bare-name label on the full-label piece; other pieces keep bare names, skipping any that would intersect the full label. The y is adjusted via _full_label_y so a label spilling past its centre piece stays on the state's band (font shrinks 1px at a time before giving up). 后赵 has no full label: its centre piece (80px) cannot fit '后赵 319-351' even at 12px, so it gets bare names only.",
    "non_dynamic_sites_checked": "The two non-dynamic label sites (non-sliding layer, non-dynamic strip) were checked and need no change: each state is a single lane segment there, so the label is already centred on the whole band.",
    "kept_from_v20": "Everything else from v20 is kept: 22 events / 21 segments, period titles, colours, dim_fill_alpha=150, base_brightness=0.85, bottom-right gold current-year label, non-key states name-only, three-tier map labels, real alpha-composite dimming, font cap 28px, map-continuity mechanism.",
}

with open(os.path.join(BASE, "trial_threekingdoms_v21_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print("wrote trial_threekingdoms_v21_config.json")
print("dim_fill_alpha:", cfg["dim_fill_alpha"],
      "base_brightness:", cfg["base_brightness"])
