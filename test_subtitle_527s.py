"""Local timing test for the ruler-quote subtitle on the 527 s engine
(2026-12-05 21:30, second subtitle round).

Checks _quote_subtitle against subtitle_data_527s.json (44 quotes,
mix_527s.py placement): every quote's first / middle / last frame
shows its text, the frame before its start and after its end shows
nothing (or the next quote), the 0.5 s gaps inside multi-quote
segments 4/11/21 show nothing, and no-voice segments show nothing.
year_at uses EACH segment's own segment_frames (144/240/312) — the
old test's global-144 year_at is wrong for the 13 s / 10 s segments.
Also proves _quote_subtitle does NOT depend on cfg["segment_frames"]
(render_full.py mutates that global per frame): the seg-4 checks are
repeated with the global forced to 144 and must give identical
results.
Frames rendered to backups/20261205-6s-voiceover/smoke_subtitle_527s/
for visual check. Run: ~/.venvs/china5000/bin/python test_subtitle_527s.py
"""
import json
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine, QUOTE_SUBTITLES

OUT = os.path.join(BASE, "backups", "20261205-6s-voiceover",
                   "smoke_subtitle_527s")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)
with open(os.path.join(BASE, "backups", "20261205-6s-voiceover",
                       "subtitle_data_527s.json"),
          encoding="utf-8") as f:
    sub_data = json.load(f)

eng = Engine(cfg)
print("engine init done", flush=True)

segs = cfg["segments"]
seg_frames = [s["segment_frames"] for s in segs]
seg_start_f = {}
_f = 121
for i, n in enumerate(seg_frames, start=1):
    seg_start_f[i] = _f
    _f += n


def year_at(seg_no, j):
    s = segs[seg_no - 1]
    return s["start"] + (s["end"] - s["start"]) * j / s["segment_frames"]


def text_at(seg_no, j):
    return eng._quote_subtitle(year_at(seg_no, j))


fails = 0
n_cases = 0


def check(seg_no, j, expect, label):
    global fails, n_cases
    n_cases += 1
    got = text_at(seg_no, j)
    ok = got == expect
    if not ok:
        fails += 1
    print(f"seg {seg_no:3d} j={j:3d} {label:12s} expect={expect!r} "
          f"got={got!r} {'OK' if ok else 'FAIL'}", flush=True)


# ---- per-quote boundary tests from subtitle_data_527s.json ----
for row in sub_data["subtitles"]:
    seg = row["segment_no"]
    f0 = seg_start_f[seg]
    js = row["frame_start"] - f0
    je = row["frame_end"] - f0  # inclusive last frame
    text = row["display_name"] + "：" + row["quote"]
    if js > 0:
        check(seg, js - 1, None, "before-start")
    check(seg, js, text, "first-frame")
    check(seg, (js + je) // 2, text, "mid")
    check(seg, je, text, "last-frame")
    if je + 1 < seg_frames[seg - 1]:
        check(seg, je + 1, None, "after-end")

# ---- 0.5 s gaps inside multi-quote segments: no subtitle ----
for seg, j in [(4, 100), (4, 220), (11, 105), (11, 195), (21, 125)]:
    check(seg, j, None, "gap-no-sub")

# ---- no-voice segments / final hold ----
for seg, j in [(1, 0), (1, 100), (9, 0), (10, 50), (83, 0)]:
    check(seg, j, None, "no-voice")
n_cases += 1
got = eng._quote_subtitle(1912.0)
ok = got is None
if not ok:
    fails += 1
print(f"year 1912.0 final-hold expect=None got={got!r} "
      f"{'OK' if ok else 'FAIL'}", flush=True)

# ---- robustness: global cfg['segment_frames'] must not matter ----
# (render_full.py sets it per frame; a stale 144 must not stretch
# a 13 s segment's subtitle window).
eng.cfg["segment_frames"] = 144
for seg, j, expect in [
        (4, 0, "周武王：予有乱臣十人，同心同德"),
        (4, 95, "周武王：予有乱臣十人，同心同德"),
        (4, 96, None),
        (4, 107, "燕昭王：然得贤士与共国，以雪先王之耻"),
        (4, 218, "燕昭王：然得贤士与共国，以雪先王之耻"),
        (4, 230, "齐宣王：寡人有疾，寡人好勇"),
        (4, 300, "齐宣王：寡人有疾，寡人好勇"),
        (4, 301, None),
        (11, 114, "韩昭侯：吾闻明主之爱一嚬一笑"),
        (21, 133, "项羽：天之亡我，我何渡为")]:
    check(seg, j, expect, "global-144")
eng.cfg["segment_frames"] = 144  # leave as the config default

print(f"timing tests: {n_cases - fails}/{n_cases} passed", flush=True)
assert fails == 0, f"{fails} timing tests failed"

# ---- render test frames (set segment_frames per frame, as
# render_full.py does, so the render path is exercised exactly) ----
events_by_year = {e["year"]: e for e in cfg["events"]}


def render_test(seg_no, j, name):
    s = segs[seg_no - 1]
    year = year_at(seg_no, j)
    eng.cfg["segment_frames"] = s["segment_frames"]
    img = eng.render_frame(year, events_by_year[s["event_year"]],
                           s.get("rulers"))
    p = os.path.join(OUT, name)
    img.save(p, "JPEG", quality=90)
    sub = eng._quote_subtitle(year)
    print(f"{name}: seg {seg_no} j={j} year={year:.2f} "
          f"subtitle={sub!r}", flush=True)


render_test(4, 0, "seg004_xizhou_j0.jpg")
render_test(4, 107, "seg004_yan_j107.jpg")
render_test(4, 230, "seg004_qi_j230.jpg")
render_test(4, 100, "seg004_gap_j100_nosub.jpg")
render_test(11, 114, "seg011_han_j114.jpg")
render_test(21, 133, "seg021_xichu_j133.jpg")
render_test(22, 0, "seg022_hanwudi_j0_longest.jpg")
render_test(27, 130, "seg027_liubei_j130_nosub.jpg")
render_test(9, 0, "seg009_novoice_j0.jpg")
print("ALL DONE", flush=True)
