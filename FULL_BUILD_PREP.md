# Full-Video Build Preparation (Phase 2, 2026-11-30)

## Smoke test — COMPLETE, accepted

Ran `smoke_full.py` alone (single engine process; two concurrent engine
processes OOM the 6 GB VM — engine init peaks ~3.7 GB RSS).
31 frames in `/tmp/full_smoke/` (24 period titles + 4 targeted
-771/351/384/1636 + opening + closing + closing base). Exit 0.

### Visual acceptance (looked at every period frame)

- Band labels: all `diff=+0.0px` in the log (ink-centred).
- No dark bar below the timeline bands in any frame.
- Period titles correct for every year (e.g. -475 → 战国， 265 → 西晋，
  1644 → 清朝）.
- Ruler panels do not collide with title / timeline; 3-column layout
  verified (明 16 rulers, 商 30 rulers in the panel code path).
- Event texts verified: 351 "冉魏灭后赵，苻健建立前秦" (not 前秦灭后赵）;
  1644 "李自成攻入北京，明朝灭亡" (not 清灭明）.
- Opening card (中国五千年 + subtitle) and closing card
  (五千年，山河依旧 + 全片完） match the §6 spec.
- -475 timeline has no bands: correct — no key state is alive then
  (东周 is a container, no band; Warring States are map-only).

### Engine fix applied before the render (v24)

**Problem found in smoke:** the 1912 frame read "清朝灭亡，中华民国
建立中华民国" — the 中华民国 map label (polylabel, NE fragment)
sat on the gold event text + ruler-panel header, and the 1127 北宋
label sat on a remnant fragment in the southwest (near 大理）.

**Root cause:** `_draw_map_labels_v14._fits` checked in-state labels
against placed labels and shape/anchor rules, but NOT against the
fixed overlay `zones` (ruler panel / event text / title /
current-year label). Those zones were only checked for leader-line
labels. A big state's polylabel could land on the event text.

**Fix (timeline_engine.py, `_fits`, v24):** reject an in-state label
whose ink box overlaps any zone (`_rects_overlap(box, z, 0)`);
the engine then tries `_alt_centres` and falls back to a leader
line. Minimal, uses existing mechanisms; no size/tier change.

**Verified:** re-rendered 1912 and 1127 with the fix.
1912: 中华民国 label now sits in central China on its own fill;
event text reads cleanly "清朝灭亡，中华民国建立"; panel clear.
1127: 北宋 remnant label in the southwest persists (not a zone
issue) — see residuals.

## Engine fix v25 (found in final-film acceptance, 2026-11-30)

**Problem found when visually accepting the finished v24 film:**
the 1206 segment (and 1227) has NO map label for 大蒙古国 at all —
the red territory in the northeast is unlabelled for the whole
4 s segment (verified at years 1206/1210/1216/1220/1225/1230; the
diagnostic `diag_damenggu.py` confirmed it in `report["none"]`).
The highlight state of its own segment has no name on the map.

**Root cause:** the fixed event-text exclusion zone
(600,40,1320,200) had to fit the LONGEST event text in the film,
so for a short text (1206 "成吉思汗建立大蒙古国", ink ends near
x=1240) it blocked label spots the real text never covers.
大蒙古国's polylabel (1347,118) label box (1263–1431) sat 57 px
inside the fixed zone; every alt centre failed on the zone or the
shape check; every leader-line spot was blocked (event text west,
金 south, another key fill east, frame edge north). The state fell
through to `report["none"]`.

**Fix (timeline_engine.py, v25) — three parts:**
1. **Dynamic event-text zone** (`_event_text_zone`): the zone is
   computed from the event lines actually drawn this frame
   (centred, F_EVENT, lines at y=58/128), 30 px margin, then
   INTERSECTED with the old fixed box (600,40,1320,200) — it may
   only narrow the fixed zone, never widen it (a wider zone for
   the very long 907 text blocked 渤海国）. Threaded through
   `render_frame` → `_render_map_blended` → `_get_placed_labels`
   (event_lines is part of the placement cache key) →
   `_draw_map_labels_v14`.
2. **Highlighted-state 30 px fallback:** a highlighted state now
   tries in-state sizes (84,60,42,30) — a 30 px in-state label is
   better than no label at all when 42 fits nowhere and no
   leader-line spot exists.
3. **More alt centres:** `_alt_centres` n 6 → 10, so a wide
   diagonal state can reach a centre well south of the polylabel.

**Margin calibration (tested empirically):** 12 px fixed 1206 but
broke 1912 (中华民国 label landed on the event text, reading
"…中华民国建立中华民国" — the v24 bug back); 60 px fixed 1912
but broke 1206 again (no label at all). 30 px satisfies both:
1206 label at (1347,118) size 30, 1912 label in central China
(1223,506) size 42 — the v24 placement preserved.

**Verified (v25 engine, frames rendered 2026-11-30):**
- 1206/1216: 大蒙古国 label on its red fill, clear of the event
  text. 1912: 中华民国 in central China, event text clean.
  907: 渤海国 label back (the intersection prevents the
  long-text zone from widening). 220/618/960/1271/1368/1644:
  no key state newly unlabelled.
- Full-segment check (all 59 segments, v25): the only
  key/highlighted states with no map label are destroyed/renamed
  states with no visible territory (曹魏@265, 东吴@280,
  前燕@370, 后燕@407, 南齐@502, 陈@589, 西夏@1227, 金@1234,
  大蒙古国@1271 renamed to 元， 南宋@1279, 清@1912, 商朝@-1046
  covered by 西周） and the tiny founding territory 金@1115
  (label appears as it grows; timeline band + panel + event text
  identify it). All expected, none a v25 regression.

**Consequence:** the v24 film (full_video_v1.mp4, rendered
2026-11-30 18:27) is SUPERSEDED — it has the 1206/1227 defect.
It is kept as full_video_v1_v24.mp4 / full_video_v1_v24_silent.mp4.
The film is being re-rendered in full with the v25 engine (same
5928 frames, same music); the v24 music/preview are re-used only
if the new frames are pixel-identical outside the fixed segments
(they are not assumed to be — full re-render, then re-mux + preview).

## Known residuals (v1, not blocking)

- 1127 北宋 remnant label: at its fall year 北宋 keeps 17.64 deg² of
  fragmented visible geometry (MultiPolygon, lat 3.8–39.6); the label
  lands on a southwest remnant near 大理. Minor (4 s segment, small
  label). Fix for v2: suppress/relocate labels on highly fragmented
  remnant geometries at a state's end year.
- -1046 / -770 map density: 204 / 137 tiny states alive; many get no
  label (too small to fit). Inherent to the data; major states are
  labelled by -475 as they grow.
- 后汉 / 后赵 / 前赵 / 中华民国： no full timeline label (band too
  narrow) — bare names only, per the v22 decision.
- 刘宋 451, 河南/山东 7.47 overlap, 宋 -476 0.78 — per verification
  report §8 (accepted).

## Render plan (render_full.py)

- 5928 frames = opening 120 (5 s) + 59 segments × 96 (5664, 236 s)
  + closing 144 (6 s) = 247 s at 24 fps, 1920×1080.
- `build_sequence()` returns 5760 (59 segs + a separate 96-frame
  final_hold); the hold is NOT rendered separately — the last
  segment {1912→1912} is already a 4 s static hold at 1912, so a
  second hold would freeze 1912 for 8 s. Take only the first 5664
  frames of build_sequence(). 120+5664+144 = 5928.
- Frames piped raw RGB to ffmpeg (libx264, yuv420p, faststart).
  No intermediate PNGs. Progress printed every 100 frames.
- Music: programmatic (pretty_midi + FluidSynth, MUSIC_TOOLCHAIN.md),
  mixed in after the silent master. v1 has NO ruler-quote voices.
- Deliverables: full_video_v1.mp4 (faststart) +
  full_video_v1_preview.mp4 (1280×720, CRF 28, faststart) +
  full_video_v1_BUILD_NOTE.md.
