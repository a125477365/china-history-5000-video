"""Local test for the ruler-quote subtitle (2026-12-05 user 19:10).
Checks _quote_subtitle timing logic + renders test frames to
backups/20261205-6s-voiceover/smoke_subtitle/ for visual check.
Run: ~/.venvs/china5000/bin/python test_subtitle.py
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

OUT = os.path.join(BASE, "backups", "20261205-6s-voiceover",
                   "smoke_subtitle")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

eng = Engine(cfg)
print("engine init done", flush=True)

seg_frames = cfg.get("segment_frames", 144)
segs = cfg["segments"]


def year_at(seg_no, j):
    s = segs[seg_no - 1]
    return s["start"] + (s["end"] - s["start"]) * j / seg_frames


# ---- timing logic tests ----
cases = [
    # (seg, j, expect_subtitle?)
    (27, 0, True),    # 刘备 j=0, voiceover starts
    (27, 60, True),   # mid-voiceover (5.11s = 122.6f)
    (27, 122, True),  # last voiced frame (122 < 122.64)
    (27, 123, False),  # just after voiceover ends
    (27, 143, False),  # segment end, no subtitle
    (2, 0, True),     # 大禹 j=0
    (2, 87, True),    # 87 < 87.6
    (2, 88, False),   # 88 > 87.6
    (1, 0, False),    # 三皇五帝, no quote
    (1, 100, False),
    (9, 0, False),    # no voiceover segment
    (10, 50, False),
    (83, 0, False),   # 1912 zero-span final hold
    (22, 0, True),    # 汉武帝, longest subtitle (25 chars)
    (22, 124, True),  # 124 < 125.04 (5.21s)
    (22, 126, False),  # 126 > 125.04
    (4, 0, True),     # 西周武王 (protagonist, not 燕/齐)
    (11, 0, True),    # 赵武灵王 (protagonist)
    (21, 0, True),    # 汉刘邦 (protagonist)
    (45, 0, True),    # 刘宋 刘裕, shortest (2.23s = 53.5f)
    (45, 53, True),   # 53 < 53.52
    (45, 54, False),  # 54 > 53.52
]
fails = 0
for seg_no, j, expect in cases:
    y = year_at(seg_no, j)
    got = eng._quote_subtitle(y)
    ok = (got is not None) == expect
    if not ok:
        fails += 1
    print(f"seg {seg_no:3d} j={j:3d} year={y:10.3f} "
          f"expect={expect} got={got!r} {'OK' if ok else 'FAIL'}",
          flush=True)
print(f"timing tests: {len(cases) - fails}/{len(cases)} passed",
      flush=True)
assert fails == 0, f"{fails} timing tests failed"

# ---- render test frames ----
seq = eng.build_sequence()
print(f"build_sequence: {len(seq)} frames", flush=True)


def render_test(seg_no, j, name):
    idx = (seg_no - 1) * seg_frames + j
    year, ev, rulers = seq[idx]
    img = eng.render_frame(year, ev, rulers)
    p = os.path.join(OUT, name)
    img.save(p, "JPEG", quality=90)
    sub = eng._quote_subtitle(year)
    print(f"{name}: seg {seg_no} j={j} year={year:.2f} "
          f"subtitle={sub!r}", flush=True)


render_test(27, 0, "seg027_liubei_j0.jpg")
render_test(27, 130, "seg027_liubei_j130_nosub.jpg")
render_test(22, 0, "seg022_hanwudi_j0_longest.jpg")
render_test(4, 0, "seg004_xizhou_j0.jpg")
render_test(52, 0, "seg052_tang_j0.jpg")
render_test(9, 0, "seg009_novoice_j0.jpg")
print("ALL DONE", flush=True)
