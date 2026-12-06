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
# 2026-12-02 (user, closing fix point 1): film ends at Qing's fall;
# last title is 1644 清朝时期 (the 1912 民国时期 title was removed).
assert titles[0]["start"] == -2600 and titles[-1]["start"] == 1644

# ------------------------------------------------------------------
# 2. Events (83 key years, 122 events) from full_events_verified.json.
# (59/85 before the 2026-11-30 Eastern Zhou vassal change; 77/117
# with 16 vassals; 68/103 after the 2026-11-30 narrowing to the 9
# main vassals — 春秋五霸 + 战国七雄， 7 vassals reverted to map-only;
# 69/106 after the 2026-11-30 addition of 西楚/汉 (user decision:
# 楚汉争霸 counts as important, fills the -207..-202 Qin-Han gap);
# 69/108 after the 2026-11-30 promotion of 更始汉 (user decision:
# fills the 23-24 gap between 新朝's fall and 东汉's founding;
# no new key year, panel 23 -> 更始汉）;
# 70/109 after the 2026-11-30 -228 fix (VERIFICATION_HISTORY_
# RECHECK_1130 A1: new key year -228 秦灭赵国, -222 rewritten
# 秦灭燕国、代国 — net +1 event from -228, -1 from -222, +1 from
# B5 北燕 founding in 407).
# 72/111 after the 2026-12-01 promotion of 太平天国 (user decision:
# new key years 1851 founding + 1864 fall; +2 events. -256 intro
# already rewritten 2026-12-01 to 秦灭西周国; -256 highlight changed
# to ['秦国'] the same day; 1636 period title 明末清初 added, no
# segment change; 西周国/东周国 added as map-only, no key year.))
# 73/113 after the 2026-12-01 big fix (user decision: all review
# findings together, textbook/official standard; +1 key year 916 辽
# founding (textbook 916, was 907), +1 event 汉 -202 fall; 21 Sui
# warlords + Japan 1895-1945 added as map-only, no key year.)
# 82/122 after the 2026-12-02 fix batch (A-F patches, applied on the
# Mac 2026-12-02 and copied back; counts verified by snapshot_counts.py:
# 82 key years, 122 events, 339 s, 8136 frames).
# 83/122 after the 2026-12-04 v3 verify-fix B group: +1 key year 1616
# 后金 founding (new segment; 后金 stays map-only, no lane change),
# -1 event (1644 founding:清/多尔衮 removed — 清 was founded 1636,
# 1644 is 入关/定都北京, not a founding); net events unchanged at 122.
# 83 segments x 144 = 11952 engine frames, 509 s, 12216 frames total
# (user 2026-12-05 16:01: segment length 4 s -> 6 s).
# 2026-12-05 19:20 (user, multi-state segments): per-segment lengths —
# seg 4 (-1046) and seg 11 (-403) 13 s (312 frames), seg 21 (-206)
# 10 s (240 frames), the other 80 segments 6 s (144 frames).
# Engine frames 12384, total 527 s / 12648 frames (see
# SEGMENT_SECONDS_OVERRIDE below).
# The 1616 segment's ruler panel is None (no 后金 ruler entry in
# full_rulers.json); its highlight is ['后金'] (map-only, pale fill).
# ------------------------------------------------------------------
ev_data = json.load(open(os.path.join(BASE, "full_events_verified.json"),
                         encoding="utf-8"))
key_years = ev_data["key_years"]
assert len(key_years) == 83, f"expected 83 key years, got {len(key_years)}"
n_events = sum(len(k["events"]) for k in key_years)
assert n_events == 122, f"expected 122 events, got {n_events}"

# The 8 ruler-panel NEEDS DECISION confirmations (VERIFICATION_A §4c).
# Each entry: (year, confirmed panel or None, reason). The generator
# asserts the JSON's provisional value where it agrees, and applies
# the override where it does not.
PANEL_CONFIRMATIONS = [
    (-771, "西周", "犬戎 now on the map via merged table but has no "
     "ruler list; panel choice unchanged (西周's own). Highlight stays "
     "['西周'] per the verified file."),
    (-770, "东周六国", "User 2026-12-03 (追加，取代 2026-11-30 的 '东周' 口径）: "
     "container dynasty — no band, no map label — but at founding "
     "SHOW a merged ruler panel listing all six vassals' rulers in "
     "office at -770 (齐庄公/燕顷侯/楚若敖/宋戴公/晋文侯/秦襄公）, "
     "as the synthetic full_rulers.json entry '东周六国' "
     "(merged_panel, panel_title '东周六国国君（前770年）'). The "
     "engine draws one panel per segment; the merged panel is that "
     "segment's single panel. Agrees with the JSON's '东周六国'."),
    (-256, "东周", "User 2026-11-30: same as -770 — SHOW its own ruler "
     "table at the fall, with a vertical-line marker at -256. 秦国 is "
     "now one of the 9 main vassals with its own ruler list; the "
     "victim's own table is still shown for a container dynasty per "
     "the user's ruling. Agrees with the JSON's provisional '东周'. "
     "Highlight changed to ['秦国'] by user decision 2026-12-01 "
     "(intro already '秦灭西周国'); panel stays 东周."),
    (23, "更始汉", "New state, same-year rule (RULES §6 case B): 新朝 "
     "falls and 更始汉 is founded the same year; panel is the new "
     "state (刘玄一人）. 绿林军 not a state, no list. Supersedes the "
     "earlier 新朝-own ruling (panel was 新朝 before 更始汉 was "
     "promoted, user 2026-11-30)."),
    (351, "前秦", "New state, same-year rule (RULES §6 case B): the "
     "destroyer is 冉魏 (map-only), the new state is 前秦. Three-party "
     "highlight ['后赵','前秦','冉魏'] confirmed acceptable."),
    (384, "后燕", "Provisional: intro lists 后燕 first; 后秦's panel is "
     "shown at 394 as conqueror."),
    (407, "后燕", "后燕's own (internal succession; 北燕 map-only, no "
     "list). Highlight now ['北燕', '后燕'] (B5 2026-11-30: 北燕 "
     "founding event added, actor 高云)."),
    (534, "北魏", "北魏's own (split, no conqueror)."),
    (1644, "清", "User 2026-12-03: the 1644-1851 segment is Qing's rule, "
     "so the panel must be Qing, not Ming. The 1644 event is Li "
     "Zicheng taking Beijing and Ming falling (Qing is not the "
     "destroyer — never '清灭明'), but the segment covers Qing's "
     "rule, so the panel is the new ruler Qing. Supersedes the "
     "earlier 'Ming's own (temporary)' ruling. User 2026-12-03 "
     "also added Qing's entry to the intro ('清军入关，定都北京'), "
     "so highlight is now ['明', '清']."),
]
confirm_by_year = {y: (p, r) for y, p, r in PANEL_CONFIRMATIONS}

# Per-segment lengths (user 2026-12-05 19:20, multi-state segments):
# segment length = sum of the segment's quote durations + 0.5 s gap
# between quotes, rounded UP to whole seconds, minimum 6 s.
# Measured Edge-TTS (Yunjian) quote durations (ffprobe, 2026-12-05):
#   seg 4 (-1046): 西周武王 3.96 + 燕昭王 4.63 + 齐宣王 2.93 = 11.52 s
#                  + 2 gaps x 0.5 = 12.52 -> 13 s (312 frames)
#   seg 11 (-403): 赵武灵王 4.25 + 韩昭侯 3.22 + 魏惠王 3.55 = 11.02 s
#                  + 2 gaps x 0.5 = 12.02 -> 13 s (312 frames)
#   seg 21 (-206): 汉刘邦 5.06 + 项羽 3.50 = 8.56 s
#                  + 1 gap x 0.5 = 9.06 -> 10 s (240 frames)
# All other segments stay 6 s (144 frames): single quote (max 5.43 s
# over all 44 audio files) or no quote. Keyed by event year so the
# override survives any segment reordering. Total: 80 x 6 + 13 + 13
# + 10 = 516 s of segments; 527 s / 12648 frames with opening+closing.
SEGMENT_SECONDS_OVERRIDE = {-1046: 13, -403: 13, -206: 10}
DEFAULT_SEGMENT_SECONDS = 6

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
    if y == 1912:
        # User 2026-12-02: the film ends at Qing's fall. The 1912
        # segment introduces Sun Yat-sen overthrowing the Qing
        # (Xinhai Revolution); no 民国 content follows. The rulers
        # data stays in full_rulers.json (including the P15 acting
        # heads) for reference; only the display is suppressed
        # (as before, no ruler panel at 1912).
        panel = None
        events[-1]["lines"] = ["1912年", "孙中山领导辛亥革命，推翻清朝"]
        events[-1]["highlight_states"] = ["清"]
    if panel is not None:
        assert panel in rulers_data, f"{y}: panel state {panel} has no rulers"
        assert rulers_data[panel].get("ruler_panel", True) is not False, \
            f"{y}: panel state {panel} is ruler_panel:false"
    y1 = key_years[i + 1]["year"] if i + 1 < len(key_years) else y
    _seg = {"start": y, "end": y1, "event_year": y, "rulers": panel}
    if panel == "秦国":
        # 2026-12-05 user feedback item 6 (approved 12:28): the 秦国
        # ruler table moves to the LEFT (x 40-890, ~850px wide) in
        # every segment where it appears (-900, -230, -228, -225,
        # -223, -222). The engine reads panel_side ("left"/"right",
        # default "right") and draws draw_ruler_panel in that zone.
        _seg["panel_side"] = "left"
    if y in (-1042, -1040, -1033):
        # 2026-12-05 user-feedback item 2 follow-up (left move,
        # coordinator decision): the 楚国 (-1042) / 宋国 (-1040) /
        # 晋国 (-1033) ruler tables move to the LEFT (x 40-890,
        # ~850px wide), same as the 秦国 tables (item 6). The right
        # panel's avoidance zone dimmed too many map labels
        # (-1040/-1033: 19 newly dimmed each, incl. 楚/齐/吴/徐/越）;
        # the left side at these years is mostly bare terrain, so
        # the left panel costs far fewer labels. -1046 and the 秦国
        # segments are untouched.
        assert panel in ("楚国", "宋国", "晋国"), \
            f"{y}: expected 楚国/宋国/晋国 panel, got {panel!r}"
        _seg["panel_side"] = "left"
    if y == -1046:
        # 2026-12-05 19:20 (user, multi_state_audit.md): in
        # multi-state segments each state gets its OWN independent
        # full ruler table; merged panels showing only the rulers
        # in office are removed. Supersedes the 2026-12-05 12:28
        # approval of the -1046 merged 齐燕二国 panel (2 rows
        # only). The extra panel is now the 燕国 full table
        # (39 rows).
        # 2026-12-05 20:40 (user, "那就放到中间去吧"): the 齐国
        # full table (38 rows) ALSO joins seg 4, as a MIDDLE panel
        # (rulers_extra2, side "middle") between the 燕国 left
        # panel and the 西周 right panel. The engine draws middle
        # panels forced to 3 columns (a 4-column block would touch
        # the 燕国 panel; 3 columns fit with ~87px / ~114px slack).
        # The 齐国 full table also stays as the main panel of seg 12
        # (-286) — it is shown twice, once per introduction.
        assert "燕国" in rulers_data, \
            "-1046 extra panel 燕国 missing from rulers"
        assert "齐国" in rulers_data, \
            "-1046 extra2 panel 齐国 missing from rulers"
        _seg["rulers_extra"] = "燕国"
        _seg["rulers_extra_side"] = "left"
        _seg["rulers_extra2"] = "齐国"
        _seg["rulers_extra2_side"] = "middle"
    if y == -403:
        # 2026-12-05 19:20 (user, multi_state_audit.md): 韩国 main
        # (right) + 赵国 extra + 魏国 extra2 (both left). Needs the
        # engine's third panel slot (rulers_extra2).
        assert "赵国" in rulers_data, "-403 extra panel 赵国 missing"
        assert "魏国" in rulers_data, "-403 extra2 panel 魏国 missing"
        _seg["rulers_extra"] = "赵国"
        _seg["rulers_extra_side"] = "left"
        _seg["rulers_extra2"] = "魏国"
        _seg["rulers_extra2_side"] = "left"
    if y == -206:
        # 2026-12-05 19:20 (user, multi_state_audit.md): 汉 main
        # (right, 1 row) + 西楚 extra (left, 1 row).
        assert "西楚" in rulers_data, "-206 extra panel 西楚 missing"
        _seg["rulers_extra"] = "西楚"
        _seg["rulers_extra_side"] = "left"
    if y == 557:
        # 2026-12-05 19:20 (user, multi_state_audit.md): 陈 main
        # (right, 5 rows) + 北周 extra (left, 5 rows).
        assert "北周" in rulers_data, "557 extra panel 北周 missing"
        _seg["rulers_extra"] = "北周"
        _seg["rulers_extra_side"] = "left"
    # Per-segment length (user 2026-12-05 19:20): see
    # SEGMENT_SECONDS_OVERRIDE. Every segment carries its own
    # segment_seconds / segment_frames; render_full.py builds the
    # sequence from these (the engine's global segment_frames is
    # only the fallback for its own per-frame window reads).
    _seg_seconds = SEGMENT_SECONDS_OVERRIDE.get(
        y, DEFAULT_SEGMENT_SECONDS)
    _seg["segment_seconds"] = _seg_seconds
    _seg["segment_frames"] = _seg_seconds * 24
    segments.append(_seg)
assert segments[-1]["rulers"] is None  # user 2026-12-01 (evening):
# the 1912 segment introduces 中华民国 but shows NO ruler panel
# (the rulers data stays in full_rulers.json).
# Also confirmed as in JSON (not NEEDS DECISION, checked here so the
# config records them): 947/1127 three-party highlight + new-state
# panel; 557/907 three-event years (panel 陈/后梁）; -207 panel 秦朝
# (B-E1 2026-12-01: 西汉建于 -202, -207 年尚未建立；纯 fall 段取灭亡方秦朝）;
# 1271 panel 元； 1636 panel 清; and the Eastern Zhou vassal panels
# (2026-11-30): -1046 西周 (3 foundings, panel stays the central
# dynasty), -403 韩国 (first-listed of the three new states, cf. 384
# 后燕）, -222 秦国, -286 齐国 (first-listed conqueror, cf. 394 后秦）,
# -221 秦朝.
# 25 panel 东汉 (2026-11-30: 更始汉 falls the same year 东汉 is
# founded; panel stays the new main-line state, cf. -202 西汉）.
# 2026-12-05 user feedback item 2 (approved 12:28): the four
# Western-Zhou enfeoffment segments get the enfeoffed state's own
# ruler table (was None per the 2026-12-03 ruling) — -1042 楚国,
# -1040 宋国, -1033 晋国 (key is 晋国, not 唐）, -900 秦国 (drawn
# on the LEFT per item 6, see the segments loop above).
_checks = {947: "后汉", 1127: "南宋", 557: "陈", 907: "后梁",
           -207: "秦朝", 1271: "元", 1636: "清",
           -1046: "西周", -403: "韩国", -228: "秦国", -222: "秦国",
           -286: "齐国", -1042: "楚国", -1040: "宋国",
           -1033: "晋国", -900: "秦国",
           -221: "秦朝", -206: "汉", -202: "西汉", 25: "东汉"}
for y, p in _checks.items():
    got = next(k["ruler_panel"] for k in key_years if k["year"] == y)
    assert got == p, f"{y}: panel {got!r} != {p!r}"

# ------------------------------------------------------------------
# 3. Territories (regions/control/lanes) from the full builder.
# ------------------------------------------------------------------
regions, control, lanes, tstats, twarnings = \
    territories.full_video_tables()
# User 2026-12-02: the film ends at Qing's fall (1912); the
# 中华民国 band (1912..1949) is removed from the timeline entirely.
# The rulers data stays in full_rulers.json; only the band is gone.
lanes = [[seg for seg in lane if seg[2] != "中华民国"] for lane in lanes]
lanes = [lane for lane in lanes if lane]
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
    # Chunked dynamic timeline scale (user 2026-12-02): greedy
    # chunks (span ratio<=10, merge longest<30y), per-chunk
    # scale=300/longest span, seg width=clamp(span*scale,30,300).
    "dynamic_timeline_scale": "chunked",
    "timeline_base_px_per_year": 10,
    "timeline_min_px": 30,
    "timeline_max_px": 300,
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
# Colour freeze (user 2026-12-02): the palette is audited and
# frozen. Regenerating must NOT shift colours for existing states:
# removing 中华民国 from the lanes re-ran the annealer and shifted
# 44 states' colours (e.g. 东晋 green -> grey). Preserve the
# previous config's colours for states already coloured; only
# genuinely new states keep their palette-pass colour.
_prev_cfg_path = os.path.join(BASE, "full_video_v1_config.json")
if os.path.exists(_prev_cfg_path):
    _prev = json.load(open(_prev_cfg_path, encoding="utf-8"))
    for _st, _col in _prev.get("colors", {}).items():
        if _st in baked:
            baked[_st] = list(_col)
# Key states keep the audited colours; map-only states keep the
# deterministic placeholder (never read — no fill, no band).
key_states = sorted({seg[2] for lane in lanes for seg in lane})
assert len(key_states) == 54, f"expected 54 banded states, got {len(key_states)}"
conc_pairs = getattr(eng, "_conc_pairs", set())
succ_pairs = getattr(eng, "_succ_pairs", set())
print(f"[gen] key states: {len(key_states)}; concurrent pairs: "
      f"{len(conc_pairs)}; succession pairs: {len(succ_pairs)}")

# ------------------------------------------------------------------
# 4b. Zhou container bands + map key-start override (user
# 2026-12-05 12:42/12:43).
# - Timeline containers: 西周 (-1046..-771) and 东周 (-770..-256)
#   are drawn as full-height background bands holding the vassal
#   bands (see timeline_engine._precompute_timeline_strip_dynamic).
#   Spans and labels come from merged_states.json (no new data);
#   the label format matches the lane labels ("name + years").
#   Colours: 西周 keeps its own audited band colour; 东周 has no
#   band colour of its own — its config colour is the unused
#   map-only placeholder tan [207,157,116] — so the container
#   carries its own distinct deep purple [96,60,140], chosen to
#   differ from every band alive in -770..-256 (齐 sky blue,
#   燕 yellow, 楚 brown, 宋 red, 晋 pink, 秦 dark green,
#   韩 teal [25,107,120], 赵 green, 魏 teal-green) and from the
#   西周 teal, with white text on top. The container colour is
#   NOT written into cfg['colors']['东周']: that entry stays the
#   placeholder, so 东周's map-only pale fill is unchanged.
# - Map key-start override: the 6 early vassals' timeline bands
#   now start at enfeoffment (the -770 LANE_START_OVERRIDE is
#   deleted), but on the MAP they stay map-only during Western
#   Zhou — key only from -770 (2026-12-03 two-zone ruling).
#   timeline_engine._key_states_at applies this override; the
#   lane spans alone no longer decide map key-ness.
# ------------------------------------------------------------------
_merged_by_name = {s["name"]: s for s in merged["states"]}
_timeline_containers = []
for _cname, _ccol in (("西周", list(baked["西周"])),
                      ("东周", [96, 60, 140])):
    _row = _merged_by_name[_cname]
    _timeline_containers.append({
        "name": _cname, "start": _row["start"], "end": _row["end"],
        "label": (f"{_cname} "
                  f"{territories._fmt_band_year(_row['start'])}-"
                  f"{territories._fmt_band_year(_row['end'])}"),
        "color": _ccol,
    })
_map_key_start_override = {
    "齐国": -770, "燕国": -770, "楚国": -770,
    "宋国": -770, "晋国": -770, "秦国": -770,
}
print(f"[gen] containers: {_timeline_containers}")
print(f"[gen] map_key_start_override: {_map_key_start_override}")

# ------------------------------------------------------------------
# 5. Assemble the config.
# ------------------------------------------------------------------
_engine_frames = sum(s["segment_frames"] for s in segments)
assert _engine_frames == 12384, \
    f"expected 12384 engine frames, got {_engine_frames}"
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
    "timeline_containers": _timeline_containers,
    "map_key_start_override": _map_key_start_override,
    "events": events,
    "segments": segments,
    # Global default (6 s): the engine reads this for its own
    # per-frame window reads (transition blend, zoom/shake);
    # render_full.py sets it per frame from each segment's own
    # segment_frames, and builds the sequence per segment (see
    # SEGMENT_SECONDS_OVERRIDE). The engine file itself is NOT
    # modified for per-segment lengths.
    "segment_frames": 144,
    "final_hold": {"event_year": 1912, "frames": 144,
                   # user 2026-12-01 (evening): no ruler panel at
                   # 1912 either (see segments[-1] above).
                   "rulers": None},
    "rulers_file": "full_rulers.json",
    "polygon_alpha": trial["polygon_alpha"],
    "sliding_timeline": True,
    "year_px": 10,
    "triangle_x": 960,
    "strip_pad": 100,
    # Chunked dynamic timeline scale (user 2026-12-02): greedy
    # chunks (span ratio<=10, merge longest<30y), per-chunk
    # scale=300/longest span, seg width=clamp(span*scale,30,300).
    "dynamic_timeline_scale": "chunked",
    "timeline_base_px_per_year": 10,
    "timeline_min_px": 30,
    "timeline_max_px": 300,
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
        "counts": {"key_years": 83, "events": 122,
                   "important_states": 56, "banded_states": 54,
                   "period_titles": 25, "regions": len(regions),
                   "segments": len(segments),
                   # Per-segment frames (user 2026-12-05 19:20):
                   # 80 x 144 + 2 x 312 (seg 4, seg 11) + 1 x 240
                   # (seg 21) = 12384. build_sequence() returns that
                   # plus a redundant 144-frame final_hold — the last
                   # segment {1912->1912} is already a static 6 s hold
                   # at 1912, so the render phase drops the hold;
                   # total is 120+12384+144 = 12648.
                   "frames_engine_sequence": _engine_frames},
        "runtime": {"opening_s": 5, "engine_sequence_s": 516,
                    "closing_s": 6, "total_s": 527,
                    "total_frames_at_24fps": 12648,
                    "opening_frames": 120, "closing_frames": 144},
        "opening_closing_integration": (
            "Prepend/append frames in the render-phase script, NOT "
            "engine segments. Opening (120 frames): "
            "timeline_engine.render_opening_card with main fade 0-1.5s, "
            "sub fade 1.5-2.5s, both fade out 4-5s. Engine sequence "
            "(12384 frames): render_full.py builds it per segment from "
            "each segment's segment_frames (80 x 144 + 2 x 312 + 1 x "
            "240); the engine's build_sequence() is NOT used (its "
            "global segment_frames cannot express per-segment lengths), "
            "and the redundant 144-frame final hold is dropped (the "
            "last segment {1912->1912} is already a static 6 s hold "
            "at 1912). "
            "Closing (144 frames): base frame = "
            "Engine.render_frame_plain(1912) (frozen 1912 map, timeline "
            "stopped at 1912, no event/panel/top-centre year label); "
            "0-1s the base frame dims to 35% brightness while the "
            "event text and ruler panel fade out; 1-2s main title fades "
            "in, 2-3s subtitle fades in (render_closing_card); 5-6s "
            "whole frame fades to black. Total 120+12384+144 = 12648."),
        "ruler_panel_confirmations": [
            {"year": y, "panel": p, "reason": r}
            for y, p, r in PANEL_CONFIRMATIONS],
        "decisions_2026_12_05_user_feedback_2_5_6": [
            "Item 2 (approved 2026-12-05 12:28): the four Western-Zhou "
            "enfeoffment segments show the enfeoffed state's own ruler "
            "table — -1042 楚国 (42), -1040 宋国 (34), -1033 晋国 (36, "
            "key 晋国 not 唐）, -900 秦国 (36, LEFT panel per item 6). "
            "Supersedes the 2026-12-03 ruling that left these panels "
            "empty; the states stay map-only before -770 (no "
            "intro change; their bands now start at enfeoffment "
            "per the 2026-12-05 12:42 timeline decision — see "
            "decisions_2026_12_05_timeline_zhou_containers).",
            "Item 5 option (a) (approved 2026-12-05 12:28): -1046 keeps "
            "its regular 西周 panel on the right AND gains a small "
            "merged panel on the left (segments[].rulers_extra "
            "'齐燕二国', full_rulers.json merged entry, panel_title "
            "'齐燕二国国君（前1046年）'), listing only the two rulers "
            "in office at -1046 — 齐姜尚 前1046–前1015, 燕姬奭 在位年不详 "
            "(verbatim from the 燕 table, never invented). Follows the "
            "-770 东周六国 merged-panel pattern; font never below 20px.",
            "Item 6 (approved 2026-12-05 12:28): every 秦国 ruler-table "
            "segment (panel_side 'left' in segments[]) draws the table "
            "on the LEFT, x 40-890 (~850px wide), font never below "
            "20px (36 rows -> 4 columns at 20px). The engine's "
            "draw_ruler_panel is parameterised by x-zone; the "
            "map-label exclusion zones gain the matching left panel "
            "zone so no label sits under the left panel ink.",
        ],
        "decisions_2026_12_05_timeline_zhou_containers": [
            "User 2026-12-05 12:42: the six vassal bands start at "
            "their enfeoffment (齐/燕 -1046, 楚 -1042, 宋 -1040, "
            "晋 -1033, 秦 -900), not at -770 — the 2026-12-03 "
            "LANE_START_OVERRIDE is deleted. The states stay "
            "map-only before -770 (map_key_start_override in this "
            "config; the Western-Zhou two-zone map is unchanged).",
            "User 2026-12-05 12:42: 西周 (-1046..-771) and 东周 "
            "(-770..-256) are drawn as container bands on the "
            "timeline (timeline_containers in this config): "
            "full-height background rects in their own colours, "
            "the vassal bands inset below a 26px name strip (full "
            "'name + years' label, white, ink-centred) with a 6px "
            "rim at the bottom, plus a thin white frame. 西周 "
            "keeps its band colour [25,107,120]; 东周 uses its own "
            "deep purple [96,60,140] (NOT its config colour, the "
            "unused map-only placeholder tan). Containers are not "
            "in lanes: no map key fill, no stack membership, no "
            "change to segments/events/frames/duration.",
            "User 2026-12-05 12:43: the -770/-256 vertical marker "
            "lines (2026-11-30) are removed from the engine and "
            "the config; the container frame edges now mark those "
            "years, and -770/-256 are ordinary tick years again.",
        ],
        "decisions_2026_12_05_multi_state_ruler_panels": [
            "User 2026-12-05 19:20 (multi_state_audit.md): in multi-state "
            "segments each state gets its OWN independent full ruler "
            "table; merged panels showing only the rulers in office are "
            "removed. Supersedes the 2026-12-05 12:28 approval of the "
            "-1046 merged 齐燕二国 panel (2 rows only).",
            "-1046 (seg 4): rulers_extra 齐燕二国 -> 燕国. 西周 main "
            "(12 rows, right) kept; 燕国 full table (39 rows, 4 cols at "
            "20px, y 200..610, block x 40..765 in the left zone) is the "
            "new extra (left). 齐国 full table (38 rows) is NOT added "
            "here: the engine draws at most 2 panels per segment "
            "(rulers + rulers_extra) and a merged 齐+燕 77-row panel "
            "would run y 200..970, past the timeline; 齐国 full table "
            "already exists as the main panel of seg 12 (-286, late "
            "coverage per the audit). Three independent panels in seg 4 "
            "need an engine change (third panel slot).",
            "-403 (seg 11): UNCHANGED (blocked). 赵国/韩国/魏国 need 3 "
            "independent panels; engine caps at 2. 赵国/魏国 have no "
            "full table anywhere else (no late coverage), and a merged "
            "赵魏 panel (18 rows, would fit) recreates the merged-panel "
            "pattern the user rejected, so it was not implemented "
            "without approval. Needs an engine change (third panel slot) "
            "or a user decision on the merged compromise.",
            "-206 (seg 21): rulers_extra 西楚 added (left, 1 row, "
            "y 289..391); 汉 main (1 row, right) kept.",
            "557 (seg 49): rulers_extra 北周 added (left, 5 rows, "
            "2 cols, y 237..443); 陈 main (5 rows, right) kept.",
            "Geometry verified with the engine fonts before editing "
            "(NotoSansCJK-Bold, 20px floor kept everywhere): 燕 4-col "
            "block 725px wide ends x=765 < 890 (left zone), y 200..610 "
            "< 860; 西楚/北周 small panels fit trivially. No segment "
            "length, voiceover, music or engine change.",
        ],
        "decisions_2026_12_05_multi_state_segment_lengths": [
            "User 2026-12-05 19:20: in a multi-state segment the segment "
            "length = sum of the segment's quote durations + 0.5 s gap "
            "between quotes, rounded UP to whole seconds, minimum 6 s. "
            "Single-quote / no-quote segments stay 6 s.",
            "Measured Edge-TTS (Yunjian) quote durations: seg 4 (-1046) "
            "西周武王 3.96 s + 燕昭王 4.63 s + 齐宣王 2.93 s = 11.52 s "
            "+ 2 x 0.5 s gaps = 12.52 s -> 13 s (312 frames); seg 11 "
            "(-403) 赵武灵王 4.25 s + 韩昭侯 3.22 s + 魏惠王 3.55 s = "
            "11.02 s + 2 x 0.5 s gaps = 12.02 s -> 13 s (312 frames); "
            "seg 21 (-206) 汉刘邦 5.06 s + 项羽 3.50 s = 8.56 s + 1 x "
            "0.5 s gap = 9.06 s -> 10 s (240 frames).",
            "Total: 80 x 6 s + 13 + 13 + 10 = 527 s; engine frames "
            "12384; total frames 120 + 12384 + 144 = 12648. The "
            "timeline strip scale (30-300 px, chunked by year span) "
            "is year-driven, not duration-driven, so no strip geometry "
            "changes: only the slide speed inside segments 4/11/21 "
            "slows. The zoom/shake window stays the first 24 frames "
            "of each segment (render_full.py sets the engine's "
            "segment_frames per frame).",
        ],
        "decisions_2026_12_01_evening": [
            "1912 segment shows NO ruler panel for 中华民国 "
            "(segments[-1].rulers and final_hold.rulers are None); "
            "the rulers data stays in full_rulers.json.",
            "Taiwan: NO island/place names anywhere on the map, in "
            "any period (user 2026-12-01 late decision; geo-label "
            "machinery removed from the engine, "
            "dataset/taiwan_geo_labels.json deleted). The 4 verified "
            "names (夷洲 230-280, 琉球 1291-1368, 东番 1603-1683, 台湾 "
            "1684-1894) are archived in TAIWAN_LABELS.md only, never "
            "rendered; the 1895-1945 suppression stays in the engine; "
            "the 1895-1945 entry data name stays 日本（台湾）。",
        ],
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
            "清 band start 1636 vs 1644 — RESOLVED (user 2026-12-01, "
            "FULL_PERIOD_TITLES 存疑7): 清从 1636 算起，1636–1644 明清共存、"
            "时间轴同时画两朝；1644 明灭亡、清统一全国，时期标题自 1644 起为"
            "清朝时期；1636–1644 时期标题为'明末清初'（只改标题表、不改段数）。"
            "Lane band is 1636-1912, period title switches 1636 明末清初 -> "
            "1644 清朝时期.",
            "犬戎 highlight follow-up: -771 highlight stays ['西周'] per "
            "the verified file; 犬戎 is on the map (merged table) but "
            "not highlighted. Flagged, not changed.",
            "Residual non-blocking items from verification: 刘宋 451 "
            "±1y, 河南/山东 7.47, 宋 -476 jump 0.78, 战国边界带.",
            "Eastern Zhou vassals (user 2026-11-30): 9 main vassal states "
            "kept as important (春秋五霸 + 战国七雄： 齐楚燕韩赵魏秦晋宋， "
            "bands + intros + panels); the other 7 (鲁吴越郑卫陈蔡） "
            "reverted to map-only the same day (user: too many bands at "
            "once). 东周 stays a container dynasty (no band of its "
            "own, no map label) but per user 2026-11-30 13:39 "
            "PANEL_CONFIRMATIONS -770/-256 now show its own ruler "
            "table. Per user 2026-12-05 12:42/12:43 the container "
            "dynasties are drawn as container bands on the timeline "
            "(西周 -1046..-771, 东周 -770..-256, full-height "
            "backgrounds holding the vassal bands; the -770/-256 "
            "vertical-line markers are removed). 晋/吴 merged ends "
            "extended by ruling "
            "(-476->-403/-473, carry-forward, cf. 越 -306); 晋 rulers "
            "listed through 静公 -376 although the band/event end is "
            "-403 (名存实亡）. Max concurrent bands is now 9 at "
            "-403 (the boundary year: 晋 ends just as 韩国/赵国/魏国 "
            "start) and 8 through -402..-286 (was 6 in -770..-476, "
            "13 with 16 vassals).",
            "西楚/汉 (user 2026-11-30 13:45): 楚汉争霸 counts as "
            "important — both added as important states (-206..-202), "
            "filling the -207..-202 Qin-Han gap (5y, was a 200px empty "
            "stretch). -206 intro '项羽分封诸侯，刘邦就国汉中' (panel 汉， "
            "刘邦 through-line, cf. -207 西汉 panel); -202 '刘邦灭项羽，"
            "称帝建立西汉' (panel 西汉）. 汉 is 西汉's predecessor (same "
            "polity, two phases — not merged, not unrelated); 西汉's "
            "ruler table counts 刘邦 from -202 (汉王 years not counted). "
            "Territories are county-level approximations (西楚 106县 "
            "13.04 deg2, 汉 151县+重庆省界 30.06 deg2); overlaps with "
            "map-only states (夜郎/徙/筰都/匈奴） have no fill, no "
            "visual conflict.",
            "更始汉 (user 2026-11-30): promoted map-only -> important "
            "(23-25), filling the 23-24 gap between 新朝's fall (23) "
            "and 东汉's founding (25) — the last multi-year empty "
            "stretch. No new key year. 23 intro '绿林军攻入长安，新朝"
            "灭亡，刘玄称帝建立更始汉' (panel 更始汉， RULES §6 case B, "
            "supersedes the earlier 新朝-own panel); 25 intro '赤眉军灭"
            "更始汉，刘秀建立东汉' (panel 东汉， 更始汉 is a transitional "
            "regime, 刘玄 sole ruler). Territory already existed "
            "(state_polygons.json, 63.46 deg2, province-level "
            "approximation); overlaps with 新朝/东汉 bases have no "
            "time overlap, no visual conflict.",
            "2026-12-01 decisions (user): (1) 太平天国 promoted "
            "map-only -> important; new key years 1851 (founding, panel "
            "太平天国） and 1864 (fall, Case A, panel 清）; ruler table "
            "洪秀全 1851-1864 / 洪天贵福 1864; territory uses the existing "
            "polygons (base 广西 21.04 deg2 + changes 1853/1860/1863). "
            "(2) 西周国 (-440..-256) and 东周国 (-367..-249) added as "
            "map-only (no band, no intro, no panel, no -249 key year); "
            "秦 -256 change now includes 洛阳 (西周国故地）, 秦 -249 adds "
            "巩 (东周国故地）; 魏 -256 change deleted. (3) 赤眉/建世 are "
            "起义军 per textbooks, not a dynasty — no entries. "
            "(4) -256 highlight changed to ['秦国'] (panel stays 东周）.",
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
