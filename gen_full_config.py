"""Generate full_video_v1_config.json from the verified inputs.

Usage: python3 gen_full_config.py
Reads: merged_states.json, full_events_verified.json, full_rulers.json,
FULL_PERIOD_TITLES.md, overlap_plan_full.json (via territories.py),
trial_threekingdoms_v22_config.json (label_settings + render constants
only — NOT its period titles: the trial's 西晋 280 is stale).
Writes: full_video_v1_config.json (colours baked in from the engine's
own palette pass, political_map_palette False — the trial's colour
freeze pattern).

The 8 ruler-panel NEEDS DECISION items (VERIFICATION_A §4c) are
confirmed here — see PANEL_CONFIRMATIONS; the generator asserts each
one against the events file and fails loudly on any mismatch.
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import territories
import timeline_engine as te

BASE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()

# ------------------------------------------------------------------
# 1. Period titles (24) from FULL_PERIOD_TITLES.md — never the trial's.
# ------------------------------------------------------------------
titles = []
with open(os.path.join(BASE, "FULL_PERIOD_TITLES.md"),
          encoding="utf-8") as f:
    for line in f:
        m = re.match(r"\|\s*\d+\s*\|\s*(-?\d+)\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            titles.append({"start": int(m.group(1)),
                           "title": m.group(2).strip()})
assert len(titles) == 24, f"expected 24 period titles, got {len(titles)}"
assert all(titles[i]["start"] < titles[i + 1]["start"]
           for i in range(len(titles) - 1)), "titles not increasing"
assert titles[0]["start"] == -2600 and titles[-1]["start"] == 1912

# ------------------------------------------------------------------
# 2. Events (59 key years, 85 events) from full_events_verified.json.
# ------------------------------------------------------------------
ev_data = json.load(open(os.path.join(BASE, "full_events_verified.json"),
                         encoding="utf-8"))
key_years = ev_data["key_years"]
assert len(key_years) == 59, f"expected 59 key years, got {len(key_years)}"
n_events = sum(len(k["events"]) for k in key_years)
assert n_events == 85, f"expected 85 events, got {n_events}"

# The 8 ruler-panel NEEDS DECISION confirmations (VERIFICATION_A §4c).
# Each entry: (year, confirmed panel or None, reason). The generator
# asserts the JSON's provisional value where it agrees, and applies
# the override where it does not.
PANEL_CONFIRMATIONS = [
    (-771, "西周", "犬戎 now on the map via merged table but has no "
     "ruler list; panel choice unchanged (西周's own). Highlight stays "
     "['西周'] per the verified file."),
    (-770, None, "东周 is a container dynasty (RULES §5, FULL_PERIOD_TITLES "
     "存疑1): no band, no panel, no intro panel — same as -256. "
     "Overrides the JSON's provisional '东周'."),
    (-256, None, "东周 container dynasty: NO panel. Supersedes the JSON's "
     "provisional 'own panel' (秦国 is map-only, no list; the victim's "
     "own table is not shown for a container dynasty)."),
    (23, "新朝", "新朝's own (王莽一人； 绿林军 not a state, no list)."),
    (351, "前秦", "New state, same-year rule (RULES §6 case B): the "
     "destroyer is 冉魏 (map-only), the new state is 前秦. Three-party "
     "highlight ['后赵','前秦','冉魏'] confirmed acceptable."),
    (384, "后燕", "Provisional: intro lists 后燕 first; 后秦's panel is "
     "shown at 394 as conqueror."),
    (407, "后燕", "后燕's own (internal succession; 北燕 map-only, no "
     "list). Highlight stays ['后燕'] as verified."),
    (534, "北魏", "北魏's own (split, no conqueror)."),
    (1644, "明", "明's own (李自成/大顺 map-only, no list; 清 is not the "
     "destroyer — never '清灭明'). Highlight stays ['明']."),
]
confirm_by_year = {y: (p, r) for y, p, r in PANEL_CONFIRMATIONS}

events = []
segments = []
rulers_data = json.load(open(os.path.join(BASE, "full_rulers.json"),
                             encoding="utf-8"))["rulers"]
for i, ky in enumerate(key_years):
    y = ky["year"]
    label = ky["year_label"]
    intro = ky["intro"]
    assert intro.startswith(label), f"{y}: intro lacks year_label prefix"
    line2 = intro[len(label):]
    events.append({"year": y, "lines": [label, line2],
                   "highlight_states": list(ky["highlight"])})
    panel = ky.get("ruler_panel")
    if y in confirm_by_year:
        confirmed, reason = confirm_by_year[y]
        if confirmed is None:
            assert panel in ("东周", None), \
                f"{y}: expected provisional 东周/None, got {panel!r}"
        else:
            assert panel == confirmed, \
                f"{y}: JSON panel {panel!r} != confirmed {confirmed!r}"
        panel = confirmed
    if panel is not None:
        assert panel in rulers_data, f"{y}: panel state {panel} has no rulers"
        assert rulers_data[panel].get("ruler_panel", True) is not False, \
            f"{y}: panel state {panel} is ruler_panel:false"
    y1 = key_years[i + 1]["year"] if i + 1 < len(key_years) else y
    segments.append({"start": y, "end": y1, "event_year": y,
                     "rulers": panel})
assert segments[-1]["rulers"] == "中华民国"
# Also confirmed as in JSON (not NEEDS DECISION, checked here so the
# config records them): 947/1127 three-party highlight + new-state
# panel; 557/907 three-event years (panel 陈/后梁）; -207 panel 西汉；
# 1271 panel 元； 1636 panel 清.
_checks = {947: "后汉", 1127: "南宋", 557: "陈", 907: "后梁",
           -207: "西汉", 1271: "元", 1636: "清"}
for y, p in _checks.items():
    got = next(k["ruler_panel"] for k in key_years if k["year"] == y)
    assert got == p, f"{y}: panel {got!r} != {p!r}"

# ------------------------------------------------------------------
# 3. Territories (regions/control/lanes) from the full builder.
# ------------------------------------------------------------------
regions, control, lanes, tstats, twarnings = \
    territories.full_video_tables()
print(f"[gen] territories: {tstats} (builder {time.time()-t0:.1f}s)")
for w in twarnings:
    print(f"[gen] builder warning: {w}")

# ------------------------------------------------------------------
# 4. Colours: run the engine's own palette pass once (minimal
#    Engine, audit_v12 pattern) and bake the results in.
# ------------------------------------------------------------------
merged = json.load(open(os.path.join(BASE, "merged_states.json"),
                        encoding="utf-8"))
all_states = [s["name"] for s in merged["states"]
              if s.get("in_video_range")
              and s["merged_key"] not in territories.FULL_EXCLUDED_KEYS]
placeholder = {st: list(te.POLITICAL_PALETTE[i % 10])
               for i, st in enumerate(sorted(set(all_states)))}
trial = json.load(open(os.path.join(
    BASE, "trial_threekingdoms_v22_config.json"), encoding="utf-8"))
cfg0 = {
    "territory_builder": "full_video",
    "regions": regions, "control": control, "lanes": lanes,
    "colors": placeholder,
    "year_start": -2600, "year_end": 1912, "fps": 24,
    "sliding_timeline": True, "dynamic_timeline_stack": True,
    "strip_pad": 100, "year_px": 10, "triangle_x": 960,
    "period_titles": titles,
    "political_map_palette": True,
}
eng = te.Engine.__new__(te.Engine)
eng.cfg = cfg0
eng.year0, eng.year1 = -2600, 1912
eng.fps = 24
eng.colors = {k: tuple(v) for k, v in placeholder.items()}
eng.alpha = 210
eng.sliding = True
eng.year_px = 10
eng.tri_x = 960
eng.strip_pad = 100
t_pal = time.time()
eng._load_territories()
eng._compute_intervals()
eng._apply_political_palette()
print(f"[gen] palette pass: {time.time()-t_pal:.1f}s")
baked = {k: list(v) for k, v in eng.colors.items()}
# Key states keep the audited colours; map-only states keep the
# deterministic placeholder (never read — no fill, no band).
key_states = sorted({seg[2] for lane in lanes for seg in lane})
assert len(key_states) == 42, f"expected 42 banded states, got {len(key_states)}"
conc_pairs = getattr(eng, "_conc_pairs", set())
succ_pairs = getattr(eng, "_succ_pairs", set())
print(f"[gen] key states: {len(key_states)}; concurrent pairs: "
      f"{len(conc_pairs)}; succession pairs: {len(succ_pairs)}")

# ------------------------------------------------------------------
# 5. Assemble the config.
# ------------------------------------------------------------------
cfg = {
    "name": "full_video_v1",
    "title": "中国五千年",
    "year_start": -2600,
    "year_end": 1912,
    "fps": 24,
    "territory_builder": "full_video",
    "regions": regions,
    "control": control,
    "lanes": lanes,
    "colors": baked,
    "events": events,
    "segments": segments,
    "segment_frames": 96,
    "final_hold": {"event_year": 1912, "frames": 96,
                   "rulers": "中华民国"},
    "rulers_file": "full_rulers.json",
    "polygon_alpha": trial["polygon_alpha"],
    "sliding_timeline": True,
    "year_px": 10,
    "triangle_x": 960,
    "strip_pad": 100,
    "axis_tick_step": 10,
    # BCE axis labels are ~224px wide ("公元前2600年"); step 20
    # (200px) would collide — step 50 (500px) is the minimum safe.
    "axis_label_step": 50,
    "dynamic_timeline_stack": True,
    # Colour freeze (trial pattern): colours are baked in from the
    # audited palette pass above; the engine must NOT re-run it.
    "political_map_palette": False,
    "dim_fill_alpha": trial["dim_fill_alpha"],
    "base_brightness": trial["base_brightness"],
    "border_maxfilter": trial["border_maxfilter"],
    "map_labels_v14": True,
    "label_settings": trial["label_settings"],
    "period_titles": titles,
    "_notes": {
        "source": "Generated by gen_full_config.py from verified inputs "
                  "(merged_states.json, full_events_verified.json, "
                  "full_rulers.json, FULL_PERIOD_TITLES.md, "
                  "overlap_plan_full.json via territories.full_video).",
        "counts": {"key_years": 59, "events": 85,
                   "important_states": 43, "banded_states": 42,
                   "period_titles": 24, "regions": len(regions),
                   "segments": len(segments),
                   "frames_engine_sequence": 59 * 96 + 96},
        "runtime": {"opening_s": 5, "engine_sequence_s": 240,
                    "closing_s": 6, "total_s": 247,
                    "total_frames_at_24fps": 5928,
                    "opening_frames": 120, "closing_frames": 144},
        "opening_closing_integration": (
            "Prepend/append frames in the render-phase script, NOT "
            "engine segments. Opening (120 frames): "
            "timeline_engine.render_opening_card with main fade 0-1.5s, "
            "sub fade 1.5-2.5s, both fade out 4-5s. Engine sequence "
            "(5760 frames): build_sequence() — 59 segments x 96 + "
            "final hold 96. Closing (144 frames): base frame = "
            "Engine.render_frame_plain(1912) (frozen 1912 map, timeline "
            "stopped at 1912, no event/panel/top-centre year label); "
            "0-1s the base frame dims to 35% brightness while the "
            "event text and ruler panel fade out; 1-2s main title fades "
            "in, 2-3s subtitle fades in (render_closing_card); 5-6s "
            "whole frame fades to black. Total 120+5760+144 = 5928."),
        "ruler_panel_confirmations": [
            {"year": y, "panel": p, "reason": r}
            for y, p, r in PANEL_CONFIRMATIONS],
        "also_checked_as_in_json": _checks,
        "palette": {"pass": "engine _apply_political_palette, run once "
                            "at generation; baked in; political_map_palette "
                            "False in this config",
                    "concurrent_pairs": len(conc_pairs),
                    "succession_pairs_gap_le_30y": len(succ_pairs),
                    "succession_rule": "gap <= 30y between any two "
                                       "important states (either "
                                       "direction); same-lane pairs with "
                                       "gap > 30y are lane reuse, not "
                                       "succession"},
        "builder_stats": tstats,
        "builder_warnings": twarnings,
        "open_questions": [
            "清 band start 1636 vs 1644 (FULL_PERIOD_TITLES 存疑7): the "
            "events file introduces 清 at 1636, so the lane band is "
            "1636-1912, while the period title switches at 1644. "
            "Following the verified events file as-is; the render phase "
            "can flip the lane start 1636->1644 if ruled otherwise.",
            "犬戎 highlight follow-up: -771 highlight stays ['西周'] per "
            "the verified file; 犬戎 is on the map (merged table) but "
            "not highlighted. Flagged, not changed.",
            "Residual non-blocking items from verification: 刘宋 451 "
            "±1y, 河南/山东 7.47, 宋 -476 jump 0.78, 战国边界带.",
        ],
    },
}
out = os.path.join(BASE, "full_video_v1_config.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print(f"[gen] wrote {out} ({os.path.getsize(out)/1e6:.1f} MB) "
      f"in {time.time()-t0:.1f}s total")
print(f"[gen] segments={len(segments)} events={len(events)} "
      f"regions={len(regions)} lanes={len(lanes)} "
      f"titles={len(titles)}")
