# Verification C — Engine, Rulers, Period Titles, 304 Decision

> Phase 1 (verify first, build later) for the full China 5000-year video.
> Verifier: engine-and-content stream, 2026-11-29. Engine read: `timeline_engine.py`
> (2252 lines, v22). Trial config read: `trial_threekingdoms_v22_config.json`.
> Sources: `RULES.md` (12 sections), `map_timeline_history_video` skill,
> `ANALYSIS_V22_CYF.md`, `trial_threekingdoms_v22_BUILD_NOTE.md`,
> `FULL_SCOPE.md`, `FULL_PERIOD_TITLES.md`, `trial_rulers.json`.
> Files NOT touched (per constraints): all_states.json, territory_map.json,
> RULES.md, FULL_SCOPE.md, FULL_PERIOD_TITLES.md, skill file, state_polygons.json.
> No full video rendered. Smoke frames are in `/tmp/v22_smoke/` (not the project dir).

## Verdict summary

| Check | Result |
|---|---|
| 1. Engine — five v22 issues + earlier fixes | **PASS** (all verified in code + smoke frames) |
| 1b. Engine — full-range readiness (59 key years / 85 events / densest screen) | **NEEDS WORK** — see §1.7 (no full config/builder exists; panel overflow; palette/clip performance) |
| 2. Spot-check renders | **PARTIAL** — trial years PASS by looking; full-range single-year renders **NOT POSSIBLE** (no full config/builder — stated plainly, no visual check faked) |
| 3. Ruler lists, all 43 important states | **PASS** — 43/43, 365 rows, 0 × “无参考文献” (see §3 for the honest exceptions) |
| 4. Period titles (24) | **PASS** |
| 5. 304 stacking decision | **DECIDED: keep pure latitude order, no override** (see §5) |
| 6. Narrow bands | **PASS** with one expected bare-name-only case (后汉) and 后赵 unchanged |

**Is this stream ready for the build? NO — not yet.** The rulers data (§3) and the
period titles (§4) are ready. The engine code is correct for the trial range, but
the full build cannot start until the blockers in §1.7 are done — above all there
is **no full config and no full territories builder**: `territories.py` only has
`three_kingdoms` / `three_kingdoms_extended` (220–420). The engine is config-driven
and contains no full-range data of its own, so this is a builder job, not an engine
rewrite — but it is a large job (config with 59 segments / 85 events / ~400 regions,
a builder merging the 441-state dataset, a palette audit, and two engine fixes:
ruler-panel overflow and full-range performance).

> **Count discrepancy to reconcile (parent):** `MEMORY.md` / the alignment synthesis
> say “44 important states / 60 key years / 87 events”, but `FULL_SCOPE.md` (the
> file this task cites) says **43 / 59 / 85** and its own arithmetic checks out
> (43 + 360 = 403; 85 events → 59 years; 59 × 4 + 5 = 241 s). This report uses the
> file's 43/59/85 throughout. The 44/60 figure probably counts 东周 differently
> or predates the recount; it should be corrected in memory, not in the files.

---

## 1. Engine code verification

### 1(a) Ink centring — PASS

Helpers (all in `timeline_engine.py`):

- `_ink_draw_y(d, text, f, cy)` — L243–253: returns the EM-box top y from
  `d.textbbox` so the **visible ink** centres on `cy`. Comment states the
  ~28–30% offset explicitly.
- `_ink_box(d, text, f, cx, cy, tw, margin=4)` — L255–268: collision/sample
  box from the ink box, not the EM box.

All six drawing points use `_ink_draw_y`:

| # | Site | Location |
|---|---|---|
| 1 | Band labels, non-dynamic strip | L936–938 (`ly = _ink_draw_y(d, label, f, y0 + lane_h / 2)`) |
| 2 | Band labels, dynamic strip — full label | L1126–1129 (`ly = _ink_draw_y(d, lab, f, cy0 + ch / 2)`, then `_full_label_y`) |
| 3 | Band labels, dynamic strip — bare name | L1161–1163 (`ly2 = _ink_draw_y(d, st, f2, y0b + h / 2)`) |
| 4 | Band labels, non-sliding layer | L1263–1265 (`ly = _ink_draw_y(d, label, f, y0 + lane_h / 2)`) |
| 5 | Map names, `_draw_label_text` | L363–378 (`y = _ink_draw_y(d, state, f, cy)`, L378) |
| 6 | Ruler panel block | L1923–1925 (“无参考文献”), L1940 (header), L1951 (two-col rows), L1962 (single-col rows) |

`_fits` computes its collision box from the ink box (L1633–1635,
`box = _ink_box(...)`), and the leader-line candidate box likewise
(L~1769, `box = _ink_box(d, state, ff, cx, cy, tw)`). Top-anchored text
(axis years, event text, titles, current-year label) is unaffected, as the
analysis requires.

### 1(b) Dark bar removed — PASS

- `grep "(60, 50, 20)" timeline_engine.py` → **0 occurrences**. The
  `(60,50,20)` rectangle is gone from all three layers (non-dynamic L~942
  comment, dynamic strip L~1183 comment, non-sliding L~1269 comment — each
  site now draws only the axis line).
- `AXIS_Y = TY1 + 10` (L79–84, = 960, was `TY1 + DEPTH + 28` = 994). The
  comment at L79–84 records the reason: with the strip gone the axis moves
  up to close the 44 px gap instead of leaving a blank band.
- `DEPTH = 16` (L78) is still used, but only for the **soft shadow**
  rectangles (L895, L1037–1039, L1220–1222: `[…, TY0+DEPTH+10, …, TY1+DEPTH+10]`,
  black alpha 140, Gaussian-blurred). Per the v22 build note the shadow was
  deliberately **kept** after looking at frames — it reads as a soft shadow,
  not a bar. Confirmed in the smoke frames below (§2): the area under the
  bands is the axis line + ticks, then terrain; no crisp dark strip.

### 1(c) Segment length / config-driven table — PASS

- `build_sequence` (L2101+): `seg_frames = cfg.get("segment_frames", 96)`
  (L2155); each segment emits exactly `seg_frames` frames interpolating
  linearly from `seg["start"]` to `seg["end"]`; final hold defaults to 96
  frames (L2169, `hold.get("frames", 96)`).
- `_transition_weight` (L1876) also reads `cfg.get("segment_frames", 96)`.
- No hard-coded trial values: no literal 21/22/59/220/420 in the sequence
  logic; events, segments, lanes, colours, titles all come from the config.
  The v1 fallback (configs without `segments`) is untouched and irrelevant
  to the full build. A 59-segment full config therefore gets 59 × 96 +
  96 = 5760 frames (241 s) by the same code path the trial uses for 21 × 96 + 96.

### 1(d) Topmost-wins clip + leader-line fill check — PASS

- `_visible_state_data(year, by_state)` — L558–631: for each state, subtracts
  the parts covered by any state drawn **after** it (config region order =
  draw order, later wins), returning visible shapely geometry (label anchors),
  visible pixel masks (borders, leader-line check), the union `key_fill` of
  key states, and the `clipped` set.
- Applied in `_render_map` (L1411): borders use the visible mask for clipped
  states (`_border_layer_from_mask`, L1422–1433, bright highlighted borders
  drawn last); `_draw_map_labels_v14` receives `(vis_geoms, vis_masks, key_fill)`.
- In-state anchors use the **visible** geometry (L~1560, `union = vis_geoms[state]`
  when present).
- Leader-line fill check (L~1782–1795): a candidate whose ink box overlaps
  `key_fill` minus the state's own mask is rejected — it must land on its own
  fill or bare terrain. The anchor-covering rule is also present (L~1798–1805:
  a leader label must not cover another state's anchor — the 西秦@420 fix).
- Smoke output confirms the clip is active at every sampled year
  (`clipped=[…]` non-empty at 250/300/335/370/410/420; see §2).

### 1(e) Full label centred on the WHOLE band — PASS

- `_precompute_timeline_strip_dynamic` (L974+): `cy = (s + e) / 2.0`,
  `cx = self.strip_x(cy)` (L1105); the full label is drawn in the piece
  containing `cx`, sized by that piece.
- `_full_label_y(pieces, x0, x1, fh, ly_default)` (L292–324): finds a y that
  keeps the whole label inside the state's band in every interval it spans;
  returns `None` when no y works, and the caller then falls back to bare
  names (recorded as `nofull`) — never silently placed off-centre.
- Smoke output (re-run 2026-11-29, see §2): **11 FULL labels, all
  `diff=+0.0px`** from their whole-band centres; **NOFULL 后赵** preserved
  (bare names only, as decided in v21/v22).

### Earlier fixes still holding in code — all PASS

| Fix | Evidence |
|---|---|
| Band labels pure white, capped ~28 px | `_band_label_font` (L271+): `fsize = min(h - 4, 28)`, shrinks to 12 px minimum, else `(None, None)`; draws with `fill=(255, 255, 255, 255)` at L939, L1130, L1164, L1266. |
| Non-key states name-only, no fill | `_render_map` (L~1380): `if state is None or state not in self.key_states: continue` before the fill pass. |
| Three-tier map label sizes | `_draw_map_labels_v14`: highlighted in-state 84/60/42, key 42/30, non-key 24; leader-line 42/30/24/18, 24/18, 18. |
| Dimming via `alpha_composite` (not ImageDraw replace) | `_render_map` L1370–1398: fills drawn on a separate `fill_layer`, composited with `Image.alpha_composite(img, fill_layer)`; holes erased with `(0,0,0,0)`. |
| Current year bottom-right, gold | `_draw_year_now` (L1985+): `F_YEAR_NOW` 44 px, `fill=(255, 179, 0, 255)`, right-aligned to `TX1`, `y = TITLE_Y - 12 - F_YEAR_NOW.size`. |
| Period titles follow config | `title_for_year` (L1970–1983): last `period_titles` entry with `start <= year`; falls back to `cfg["title"]` only if `period_titles` is absent. Titles are config data, never hard-coded. |

### 1.7 Full-range readiness — NEEDS WORK (blockers for the builder)

**Correction to the task premise:** the densest screen is **not** “17 alive
states at once”. FULL_SCOPE.md §(d) says 17 **key years** in a 180-year
window (220–400). Recomputed from FULL_SCOPE.md §(a) spans, the maximum
number of important states alive at the same time is **5** (386–393:
东晋/前秦/后燕/后秦/北魏). The dynamic strip handles 5 easily: 120/5 = 24 px
bands, `_band_label_font` caps at 20 px — exactly the v20 “5-state” case
already shipped. No 17-band pile-up exists anywhere in the video.

What the engine does handle for the full range, in principle:

- Strip width: (1912 + 1 − (−2600)) × 10 + 2 × 100 = **45,330 px**; the
  strip is cropped to the visible window per frame (`_render_frame_sliding`,
  L2017+), so width alone does not crash it — but the precomputed strip is
  two RGBA images of ~45,330 × 1080 (~196 MB each) plus a Gaussian blur over
  that area. Feasible on the 6 GB VM, but slow; watch memory/time on first
  full render.
- 59 segments / 85 events: handled by the config-driven sequence (§1c).
- Years before −476 and the −2600 start: the engine has **no year-specific
  logic** — `strip_x` is linear in `(year − year0)`, `_compute_intervals`
  derives bounds from the config's control map, and the dataset range starts
  at −2600 (no state before −2600, per `all_states.json` `range: [-2600, 1949]`).
  These are **builder** obligations, not engine bugs — see blockers below.

**Blockers (all outside the engine core except #3):**

1. **No full config, no full territories builder (biggest blocker).**
   `territories.py` `BUILDERS` has only `three_kingdoms` and
   `three_kingdoms_extended` (220–420). There is no builder that turns the
   441-state dataset into regions/control/lanes for −2600–1912, and no full
   config (segments/events/lanes/colours/period_titles) exists. The engine
   cannot render a single frame outside 220–420 until these are built (§2).
   The builder must also **merge the 21 data-boundary slices** (FULL_SCOPE.md
   §(e): the same polity split into two entries, e.g. 秦国 −900/−476 and
   −770/−221) into one state, keyed by its full span — otherwise the
   timeline shows duplicate bands and the map double-paints. The −476
   P02/P03 slice mismatches (蜀/燕/宋 ~4–5 deg², noted as residuals) ride
   along with this.
2. **Ruler-panel overflow (engine fix needed before build).**
   `draw_ruler_panel` (L1905+) uses fixed geometry: panel zone nominally
   y 200–480, header 36 px, rows 52 px, two columns above 4 rulers, 24 px
   font in two-column mode, column width ~190 px. Panel bottom is not
   hard-clipped — rows spill downward into empty map until they hit the
   current-year label zone (~680) and the title (~745). Content height
   `= 50 + nrows × 52`:
   - 商 30 rulers → 15 rows → **830 px, ends ~y 755: collides with the
     title/current-year label. FAILS as written.**
   - 唐 22 → 622 px (ends ~651, borderline); 明 16 / 西汉 15 / 北魏 15 →
     466 px; 夏 17 → 518 px; 东汉 14 → 414 px — all fit only because the
     spill runs into empty map; they leave almost no margin.
   - Split-reign rows (`李显 683-684, 705-710`, `朱祁镇 1435-1449, 1457-1464`,
     `黎元洪 1916-1917, 1922-1923`, `蒋介石 1928-1931, 1943-1949`) are
     ~300 px wide at 24 px font — **wider than the ~190 px two-column
     width**, so the two columns collide. Fix options for the builder:
     (a) split double reigns into two rows each; (b) a 3-column layout for
     lists over ~12 rulers (商 30 → 3 × 10 rows = 570 px, fits); (c) shrink
     row height/font for long lists. Do not just let 商 render — it will
     visibly collide. (东周's 25 rulers need no fix: it gets **no panel**,
     §3.)
3. **Full-range performance of the palette and the clip (engine work needed).**
   - `_apply_political_palette` builds adjacency per control interval by
     comparing **every pair of regions** with shapely `.distance`
     (O(intervals × regions²)). Trial: 53 intervals × 85 regions ≈ 190k
     calls, seconds. Full: hundreds of intervals × ~1000 regions → tens of
     millions of shapely calls — infeasible as written.
   - `_visible_state_data` is O(states × regions²) per map interval
     (trial: ~1–2 s per new interval with 85 regions; full: ~100× that).
   - Note: **non-key states never get a fill** (§1, earlier fixes), so
     colouring them (Phase 2) and computing their adjacency is pure waste —
     only important-state colours matter on the map and the timeline. The
     fix is to restrict both passes to important states (plus, for the clip,
     precompute the overlapping pairs once, as `check_overlaps_v22.py` does,
     instead of re-deriving them per interval).
4. **Palette: 10 colours are enough in principle, but the audit must be
   re-run.** Max concurrent important clique is 5 < 10, so the Phase-1
   graph colouring cannot exhaust the palette on concurrency alone. But
   `_apply_political_palette` carries a **trial-specific hard-coded pair**
   (`addedge("前秦", "刘宋")`, L~800, the 26-year-gap succession case) —
   harmless in the full video (both states exist) but not a general rule;
   the builder must re-run the colour audit (`audit_v12_colours.py`-style,
   min CIEDE2000 ≥ 25 over concurrent + succession pairs) on the **full**
   config and generalise the succession rule (same-lane succession is
   already an edge; cross-lane long-gap succession is not).
5. **Trial config's `period_titles` are stale.** The v22 trial config still
   has 西晋 from **280**; FULL_PERIOD_TITLES.md (user decision) says **265**.
   The full config must be generated from FULL_PERIOD_TITLES.md, not copied
   from the trial config.
6. **Data caveats the builder inherits (not engine bugs):** founding-base
   geometries for 夏 (0.9 deg²), 商 (2.3), 西周 (2.1) are tiny in
   `state_polygons.json` — fine for latitude ordering, but the founding map
   extent may be near-invisible; 新朝's base is 694.8 deg² (the full Han
   extent — the audit's known “史料不足” residual, not a founding base);
   秦朝's base 279.8 deg² is the unified extent, correct for 221.

---

## 2. Spot-check renders

### Trial range — PASS (looked at the frames)

Re-ran `smoke_v22.py` (2026-11-29): Engine initialised, 53 map intervals,
stack latitudes printed; rendered years **250, 300, 335, 370, 410, 420** to
`/tmp/v22_smoke/y{250,300,335,370,410,420}.png`. Per-year report: **no state
unlabelled at any sampled year**; leader-line labels as in the v22 build note
(300: 前仇池；335: 代国/前仇池/宕昌；370: 同；410: 北凉/北燕/南凉/后仇池/
宕昌/西秦；420: 北凉/北燕/后仇池/宕昌/西秦). Full-label placements: 11 FULL,
all `diff=+0.0px`; NOFULL 后赵.

What I saw looking at the frames (not just the numbers):

| Year | Seen |
|---|---|
| 250 | Timeline zoom: “魏 220-265”, “蜀 221-263”, “吴 229-280” vertically centred in their 40 px bands; bare names centred too. No dark bar; axis line + ticks directly under the bands; triangle below the axis. (Strip starts at 220, so bands begin mid-frame — inherent sliding-start behaviour, known residual.) |
| 335 | “后赵” large name centred on its pink fill; “东晋” centred on blue; 成汉 a separate bare-terrain region with its own border and label — no dividing line inside 东晋's blue. Timeline: 前赵 304-329, 后赵, 前秦, 东晋 317-420 all ink-centred. No dark bar. |
| 410 | “后秦” squarely on its own pink fill, “北魏” on teal, “东晋” on blue. Crop check: “夏” sits on **bare terrain** (the pink below it is 后秦's fill, separated by a border); “南燕” sits on pale bare terrain (non-key states get no fill — code, §1 — the pale area is terrain, not a fill). Leader-line labels (北凉/北燕/南凉/后仇池/宕昌/西秦) on bare terrain. No dark bar; band labels centred. |

### Full range — NOT POSSIBLE (stated plainly, no visual check faked)

The task asked for single-year frames at −2000, −1000, −500, −221, 600,
1000, 1300, 1600, 1850, 1912 (≥1 per period title). **The engine cannot
render any year outside 220–420 today**: the only builders are
`three_kingdoms[_extended]`, and no full config (regions/control/lanes/
events/segments) exists. `Engine(cfg)` for a hypothetical full config would
fail at `_load_territories` (`BUILDERS[cfg["territory_builder"]]` — no such
builder). I did **not** fabricate full-range frames; the full-range
verification in this report is by code inspection (§1), geometry computation
(§5, §6), and the trial smoke renders above. The builder must add a
full-range smoke script (same pattern as `smoke_v22.py`, one frame per period
title) as its first deliverable — that is the correct place for the visual
check, and it is currently unbuilt work, not a skipped step.

---

## 3. Ruler lists — all 43 important states

**File: `full_rulers.json`** (project dir, same format as `trial_rulers.json`:
`{note, rulers: {state: {state_name, state_years, source, rulers: [{name,
reign, title}]}}}`).

- **Coverage: 43/43, 365 ruler rows, 0 × “无参考文献”.** Every important
  state has a verified list; no state needed the “no references” fallback.
- **Keys are the canonical FULL_SCOPE.md names.** Trial keys were short
  forms: 魏→曹魏, 蜀→蜀汉, 吴→东吴 (entries otherwise identical — verified
  by diff). The builder's config must use these canonical keys for the
  `rulers` lookup (`Engine.rulers.get(rulers_state)`).
- **Trial entries re-verified:** 东晋/西晋/前赵/后赵/前燕/前秦/后燕/后秦/
  北魏/曹魏/蜀汉/东吴 are byte-identical to `trial_rulers.json`. **刘宋 was
  corrected in two places** (登基年为准, RULES.md §9): 刘义符 **422–424**
  (trial: 423–424; 423 is the 改元 year — 刘裕 died in 422-05, 刘义符
  acceded the same month) and 刘昱 **472–477** (trial: 473–477; 刘彧 died
  in 472, 刘昱 acceded the same year). Both corrections are noted in the
  file's source field.
- **成汉 is NOT in the file** — correctly: it is map-only, never introduced,
  never gets a ruler panel. (It was in `trial_rulers.json` as an extra; the
  full file contains only the 43 important states.)
- **Sources:** Wikipedia 中国君主列表 and the per-dynasty ruler lists
  (cross-checked in pairs where years are disputed), 夏商周断代工程西周年表,
  《史记》《晋书》《三国志》 as cited per entry in the file.

### Honest exceptions (not invented data)

| State | Treatment |
|---|---|
| **三皇五帝** (legendary) | 7 names (伏羲、神农、黄帝、颛顼、帝喾、尧、舜, per 《史记·五帝本纪》), `reign: "传说"` for all. No years invented. Panel shows at the founding intro, as for any introduced state. |
| **夏朝** (17 kings) | Names + **reign lengths only** (`reign: "在位45年"` etc., per 《史记·夏本纪》/《竹书纪年》). Absolute years are not established (断代工程 fixes only ~−2070–~−1600), so none are written. 有穷氏羿/寒浞 interregnum noted in source, not listed as 夏后. |
| **商朝** (30 kings) | Same: names + reign lengths per 《史记·殷本纪》 (`在位13年` for 汤 as 天子, …, 武丁 59, 纣 33). No absolute years; the source field says the 史记 lengths sum beyond the dynasty span and are left as recorded. 太丁 (died before accession) excluded. |
| **东周** (25 kings) | Full list recorded (平王 −770–−720 … 赧王 −314–−256), **but `ruler_panel: false`**: 东周 is a **container dynasty** (RULES.md §5, FULL_PERIOD_TITLES.md 存疑 1 — user decision 2026-11-29): no band on the timeline (only two vertical lines at −770 and −256), **no introduction, and therefore no ruler panel**. The list is kept in the file for reference; the builder must not wire it to a panel. |
| **西周** (12 kings) | Absolute ranges from the 断代工程 table (武王 −1046–−1043 … 幽王 −781–−771); the 841–827 共和 gap (no king) is left as a gap in the source note. |
| **东汉** (14) | Includes 刘懿 (少帝, 125, 7 months) — the usually-missed 14th emperor between 安帝 and 顺帝. 安帝记 106–125 (登基年 106, not 改元 107); 桓帝 146–167 (died 167); 献帝 189–220 (acceded 189). |
| **清** (11 listed) | From 皇太极 1636 (dataset start) to 溥仪 1908–1912. 努尔哈赤 (1616–1626, 后金汗) excluded: 后金 is map-only and before 1636 — noted in source. Panel is shown from the 1644 intro but lists from 1636. |
| **西夏** (10) | From 李元昊 1038 (称帝). 李继迁/李德明 are pre-1038 追尊, excluded — noted. |
| **唐** (22 people) | Includes 武曌 690–705, flagged “则天皇帝（武周）” — 武周 is merged into 唐 in the dataset and not separately introduced. 李显/李旦 have double reigns (see panel-width warning, §1.7 #2). |
| **中华民国** (11 rows) | Heads of state 1912–1949 (孙中山 … 李宗仁). Video ends at the 1912 founding; the full list is recorded for reference and the 1912 intro should show the founder(s). 北洋/南京 periods and the 1927–28 overlap are noted in source. |
| **大蒙古国** (5) | 铁木真 1206–1227 … 忽必烈 1260–1271 (as 大汗; 元 founded 1271). Regencies (拖雷 1227–29, 乃马真后 1241–46) are not khans — excluded, noted. |

Longest lists (panel-overflow relevance, §1.7 #2): 商 30, 唐 22, 夏 17,
明 16, 西汉 15, 北魏 15, 东汉 14, 西周 12, 元/清/东晋/中华民国 11.

---

## 4. Period titles — PASS

All 24 titles in `FULL_PERIOD_TITLES.md` verified against
`FULL_SCOPE.md` §(c) (59 key years):

- **Starts strictly increasing:** yes (−2600 < −2070 < … < 1912, 24 entries).
- **Coverage:** −2600 → 1912 with no gaps (each title holds until the next
  start; last title starts at the final key year 1912).
- **Each start is a key year, except −475** (Spring-Autumn/Warring-States
  boundary, explicitly allowed in the file and in the task). All other 23
  starts are in the key-year set.
- **西晋 title starts at 265, not 280** — confirmed (row 12: “西晋建立 265”,
  with the note that trial v15 used 280 and the full video uses 265).
- **清 title starts at 1644, not 1636** — confirmed (row 23: “明亡、清入主
  中原 1644”; the file's 存疑 7 records the two-layer decision: map marks
  1616 后金 / 1636 清国号, but timeline/intro/title use 1644).
- **东周 handling is consistent:** title from −770 is “春秋时期” (not
  “东周”), matching the container-dynasty decision; the −475 boundary is
  the only non-key start.
- One file-internal wording note (not a failure): the file header says
  “60 个关键年份” in one place while FULL_SCOPE.md §(c) lists 59 — the same
  44-vs-43 count discrepancy noted at the top; the title table itself is
  unaffected (24 titles, all starts verified).

---

## 5. 304 stacking decision — DECIDED: keep pure latitude order, no override

**Decision: do NOT add a “central dynasty manually on top” override.
Keep the engine's existing rule — stacking by founding-year area-weighted
centroid latitude, north on top, fixed once (RULES.md §3; skill “Stacking is
stable and geographic”).**

### Evidence

Founding-territory centroid latitudes (computed from the merged
`state_polygons.json` base geometries; they match the trial engine's own
printed latitudes exactly where they overlap — trial: 前赵 37.6, 西晋 33.5):

| Year / pair | Central / main-line state | Other state | Latitudes | Who stacks above by latitude |
|---|---|---|---|---|
| 304 | 西晋 33.5 | 前赵 37.6 | 前赵 above 西晋 |
| 907–960 | 后梁 35.1 / 后唐 36.4 / 后晋 35.4 / 后汉 35.4 / 后周 35.1 | 辽 43.6 | 辽 above all Five Dynasties, whole period |
| 1038–1125 | 北宋 35.6 | 辽 43.6, 西夏 39.6 | 辽, then 西夏, above 北宋 |
| 1115–1127 | 北宋 35.6 | 金 44.1, 西夏 39.6 | 金, 西夏 above 北宋 |
| 1127–1279 | 南宋 28.4 | 金 44.1, 西夏 39.6 | 金, 西夏 above 南宋 |
| 1206–1271 | (none single) | 大蒙古国 46.4, 金 44.1, 西夏 39.6, 南宋 28.4 | 大蒙古国 top |
| 557 | 陈 26.3 | 北周 34.2 | 北周 above 陈 |
| 384–394 | 东晋 27.8 | 后燕 37.9, 后秦 36.2, 前秦 35.9 | Northern states above 东晋 |

### Reasoning

1. **At 304 the latitude order is geographically correct.** 前赵 held the
   north (Shanxi/Shaanxi, lat ~37.6); by 304 西晋's remaining territory was
   central/southern (lat ~33.5). Putting 西晋 on top would draw the
   northern state below the state it had displaced from the north — the
   opposite of the map the viewer sees above the timeline (前赵's fill is
   physically north of 西晋's).
2. **The same “oddity” recurs at every divided age, and the override would
   be wrong in most of them.** An override would put 北宋 above 辽 and 西夏
   (北宋 is geographically south of both), 后梁/后唐 above 辽 (same), and
   西晋 above 前赵. In each case the “central” state is central only in a
   historiographical sense; on the map it is the southern one. The timeline
   is a geographic stack, and the map and timeline must agree — that
   agreement is the format's core promise (same colours, same north–south
   reading).
3. **“Central dynasty” is not well-defined across the full video.** Who is
   central in 1127–1234 (金 ruling the north, 南宋 the south, 西夏 the
   northwest)? In 907–960 (five short-lived central-plains regimes under a
   long-lived 辽)? In 1206–1234 (大蒙古国 still steppe-based)? Any override
   table would be a per-year editorial judgement call, contestable at every
   boundary, and it would have to be maintained by hand for 59 segments.
   The latitude rule needs no table and never changes mid-video.
4. **The cost of the status quo is small and already understood.** The only
   complaint on record is the 304 case itself, where the stack order is
   geographically true. No user complaint exists for the analogous cases
   (辽 above 五代, 金 above 南宋), which the same rule produces.

### If the user overrules this decision (specification, not implemented)

Do not implement as an engine code change. Add to the full config a
`central_on_top` table: a list of `{start, end, state}` intervals; in
`_precompute_timeline_strip_dynamic`, after the latitude sort, move the
listed state for the current interval to the top of its interval's stack
(and only that interval — the override must not leak into neighbouring
intervals, or bands will jump). Minimum table to reproduce the requested
effect: `{304, 316, 西晋}`. If extended, it needs one entry per contested
interval (907–960 后梁/后唐/后晋/后汉/后周, 1038–1127 北宋, 1127–1279
南宋, …), each decided by the user — this is why the latitude rule is
recommended instead. **No engine change was made for this; the engine as
shipped implements latitude order.**

---

## 6. Narrow bands

Band width at 1 year = 10 px. Full-label fit measured with the engine's own
fonts (`label_font`, via `_band_label_font` logic: cap `min(h−4, 28)`, floor
12 px; full label needs `text width ≤ piece width − 8`):

| State | Lifespan | Band width | Full label? | What the viewer sees |
|---|---|---|---|---|
| 后汉 | 947–951, 4 y | 40 px | **No** (“后汉 947-951” is 74 px at 12 px font) | Bare name “后汉” only (24 px at 12 px font, fits). Band height when alive: 2 alive (辽 + 后汉) → 60 px, so the bare name is large and readable. |
| 后周 | 951–960, 9 y | 90 px | Yes, at 12 px (“后周 951-960” 74 px) | Full label, small. |
| 后晋 | 936–947, 11 y | 110 px | Yes, at 16 px | Full label. |
| 后唐 | 923–936, 13 y | 130 px | Yes, at 16 px | Full label. |
| 新朝 | 9–23, 14 y | 140 px | Yes, at 28 px (“新朝 9-23” 122 px) | Full label, large — it is alone in its interval (1 alive → 120 px band). |
| 秦朝 | 221–207 BCE, 14 y | 140 px | Yes, at 20 px | Full label. |
| 后梁 | 907–923, 16 y | 160 px | Yes, at 20 px | Full label. |
| 北周 | 557–581, 24 y | 240 px | Yes, at 28 px | Full label. |
| 南齐 | 479–502, 23 y | 230 px | Yes, at 28 px | Full label. |

Notes:

- **后汉 is the only important state with no full label** — by the engine's
  documented fallback (`_full_label_y` → `nofull`), it gets bare names on
  its pieces, exactly like 后赵 in the trial. This is correct behaviour, not
  a defect; do not place its full label off-centre to “fix” it.
- **后赵 behaviour preserved:** smoke output still records `NOFULL 后赵`
  (centre piece 329–337 is only 80 px wide; “后赵 319-351” needs 74 px at
  12 px but `_full_label_y` cannot keep it on the band at any y — bare
  names only). Keep as is.
- **刘宋's “10 px band” residual from the trial does not carry over:**
  in the trial the strip ends at 420, so 刘宋's band is a 1-year sliver
  (420–421). In the full video 刘宋 runs 420–479 = 590 px — a normal band.
- Caveat: the fit above is for the **centre piece** width. A full label
  also needs its centre piece to contain the whole-band midpoint
  (see `_full_label_y`); for states whose midpoint falls in a short piece
  (e.g. a state founded just before a burst of other foundings), the label
  may drop to bare names even when the total band is wide. The builder
  should re-run the smoke script's `_label_placements` report on the full
  config and list every `nofull` state — currently only 后汉 (by width) and
  后赵 (trial) are known.

---

## Residuals / open items for the builder

1. **Full config + full territories builder** (§1.7 #1) — the main job.
2. **Ruler-panel overflow** (§1.7 #2) — 商 (30) fails; 唐/明/夏/西汉/
   北魏/东汉 marginal; split-reign rows too wide for two columns.
3. **Palette/clip performance at full scale** (§1.7 #3) — restrict to
   important states; precompute overlaps once.
4. **Palette re-audit on the full config** (§1.7 #4) — generalise the
   前秦/刘宋 hard-coded pair.
5. **Trial config `period_titles` stale** (西晋 280 → 265) — regenerate
   from FULL_PERIOD_TITLES.md.
6. **Count discrepancy** (43/59/85 in FULL_SCOPE.md vs 44/60/87 in
   MEMORY.md) — reconcile in memory; files are self-consistent at 43/59/85.
7. **Full-range smoke renders still unbuilt** — one frame per period title
   (≥24 frames), same pattern as `smoke_v22.py`, is the builder's first
   visual check (§2).
8. **Known data residuals carried over** (unchanged by this verification):
   北魏 439 change still contains 汉中; 蜀/燕/宋 slice mismatches at −476;
   刘宋 451 ±1 year; 新朝 founding base is the full Han extent (史料不足);
   夏/商/西周 founding bases are tiny (0.9/2.3/2.1 deg²).
9. **Trial-only visual nits seen again in the re-run, not regressions:**
   strip-edge clipping of band labels at the video start/end (inherent to
   the sliding strip); the thin red sliver at the strip's right edge in the
   y335 frame is 刘宋's band beginning at 420 (trial end), not a defect.

## Files delivered

- `full_rulers.json` — 43 important states, 365 ruler rows, verified (§3).
- `VERIFICATION_C_engine_rulers.md` — this report.
- Smoke frames (scratch, not deliverables): `/tmp/v22_smoke/y{250,300,335,370,410,420}.png`
  plus crops `/tmp/v22_smoke/crop_y{250,335,410}.png`.
