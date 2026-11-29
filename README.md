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

## Quick start

```bash
# 1. Decompress the two large data files (GitHub's 100 MB file limit)
gunzip dataset/state_polygons.json.gz
gunzip dataset/territory_overlap_fixes_full.json.gz   # audit record only

# 2. Install dependencies
pip install shapely pillow numpy

# 3. Render the full video (247 s, 1920x1080, 24 fps)
python3 render_full.py            # see BUILD_NOTE / scripts for entry point
```

## Layout

- `timeline_engine.py` — the frame renderer (map + timeline + labels +
  ruler panels). `territories.py` — territory/polygon loading and
  year-slice logic.
- `full_video_v1_config.json` — the full-video config (59 key years,
  85 events, 43 key states, period titles, colours).
- `full_events_verified.json` — the verified event list (59 years /
  85 events). `full_rulers.json` — ruler lists for all 43 key states.
- `merged_states.json` / `merged_territory_map.json` — the merged
  421-state table (duplicate period-slice entries merged, with rulings).
- `dataset/` — the state dataset (441 entries, 2600 BCE–1949), county
  data, territory polygons, and the audit/overlap fix records.
- `china_counties_all.json` — county-level boundaries (source for the
  territory polygons). `counties/` — prefecture-level GeoJSON.
- `ne_fullframe_base.png` — the Natural Earth shaded-relief base map
  (the engine draws territories on top of this).
- `audio_sample/` — the ruler-quote voice exploration (Chinese male
  reference voice, CosyVoice samples v1–v4). Not used in v1.
- `RULES.md` — the format's general rules. `FULL_SCOPE.md`,
  `FULL_PERIOD_TITLES.md` — scope and period titles.
- `VERIFICATION_FULL_VIDEO.md` (+ `VERIFICATION_A/B/C/D_*.md`) — the
  full-video verification report (dataset, territory, engine, music).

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
