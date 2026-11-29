# China 5000-Year Map-and-Timeline History Video — Code & Data

The engine, dataset and build scripts behind a silent map-and-timeline
history video covering China from 2600 BCE to the founding of the Republic
(1912). Top: a 3D-terrain map of China with state territories drawn per
year. Bottom: a timeline of coloured bands (one per key state) sliding
under a fixed triangle. No narration; background music is generated
programmatically.

The general method (format rules, no China-specific data) lives in a
separate skill repo:
https://github.com/a125477365/map-timeline-history-video

## What is in this repo

- `timeline_engine.py` — the frame renderer (map + timeline + labels +
  ruler panels). `territories.py` — territory/polygon loading and
  year-slice logic. All other `*.py` are build / audit / check scripts.
- `full_video_v1_config.json` — the full-video config (59 key years,
  85 events, 43 key states, period titles, colours).
- `full_events_verified.json` — the verified event list (59 years /
  85 events). `full_rulers.json` — ruler lists for all 43 key states.
- `merged_states.json` / `merged_territory_map.json` — the merged
  421-state table (duplicate period-slice entries merged, with rulings).
- `dataset/` — the state dataset (441 entries, 2600 BCE–1949), county
  and province name tables, period files, and the audit/overlap fix
  records that fit GitHub's file limits.
- `RULES.md` — the format's general rules. `FULL_SCOPE.md`,
  `FULL_PERIOD_TITLES.md` — scope and period titles.
- `VERIFICATION_FULL_VIDEO.md` (+ `VERIFICATION_A/B/C/D_*.md`) — the
  full-video verification report (dataset, territory, engine, music).
- `audio_sample/*.py` + `audio_sample/README.md` — the ruler-quote
  voice exploration scripts and log.

## What is NOT in this repo (large / binary files)

GitHub's file limits kept these out of this upload. They live in the
local project directory; ask the author for a copy, or rebuild them
from the scripts and data above.

- `dataset/state_polygons.json` (185 MB) — the merged territory
  polygons the engine reads. Rebuild with `build_polygons.py` from
  `china_counties_all.json` + `counties/`, or decompress the archived
  `state_polygons.json.gz` (58 MB) if you have it.
- `dataset/territory_overlap_fixes_full.json` (148 MB) — the full-range
  overlap fix record (archived as `.json.gz`, 49 MB).
- `dataset/territory_audit_fixes*.json` — the per-period audit fix
  records (the largest two, 79 MB and 67 MB, are not uploaded).
- `china_counties_all.json` (24 MB) and `counties/` (27 MB,
  prefecture-level GeoJSON) — county boundary source data.
- `ne_fullframe_base.png` (6.1 MB) and `ne_china_base.png` — the
  Natural Earth shaded-relief base maps the engine draws on.
  (Source: Natural Earth 1:50m shaded relief, `NE1_50M_SR_W`.)
- `audio_sample/*.wav` / `*.mp3` — the voice samples (Chinese male
  reference voice, CosyVoice v1–v4). Scripts and log are uploaded;
  audio is not.
- `trial_threekingdoms_v22.mp4` — the approved 88 s trial video
  (not uploaded; render it from `trial_threekingdoms_v22_config.json`).

## Quick start (once the large data files above are in place)

```bash
pip install shapely pillow numpy
python3 render_full.py            # see BUILD_NOTE / scripts for entry point
```

## Notes

- The polygons file is the merged post-audit version (421 states).
  Two states have two intervals (吐谷浑 313–371 / 405–663,
  费国 -1046–-476 / -350–-249). 陕甘宁边区 is intentionally not drawn.
- Ruler panels: 3 columns at 20 px for long lists (商 30 rulers),
  never below 20 px; a 4th column is allowed if 3 are not enough.
- Music is composed programmatically (pentatonic system, one 4-note
  motif) and rendered with FluidSynth — no commercial track is used.
- Ruler quotes are NOT voiced in v1 (no character-matched reference
  voice exists yet); 18 verified real quotes are archived for v2.
