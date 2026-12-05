"""Diagnose the residual unnamed visible pieces (v4 audit: 22 frames).

For each flagged (segment, sample) from the v4 audit, print the
visible piece-relative x-range and every placement of that state
with its piece-relative box, so the exact miss (repeat a few px
outside the run? free interval too small? full label blocking?)
is visible. No rendering; Engine init only.
"""
import bisect
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
eng = Engine(cfg)
pad = eng.strip_pad
keys = eng._seg_keys
seg_x0 = eng._seg_x0


def offset_to_year(off):
    if off <= 0:
        return float(keys[0])
    if off >= seg_x0[-1]:
        return float(keys[-1])
    i = bisect.bisect_right(seg_x0, off) - 1
    if i < 0:
        i = 0
    span = keys[i + 1] - keys[i]
    px = eng._seg_px[i]
    if span <= 0 or px <= 0:
        return float(keys[i])
    return keys[i] + (off - seg_x0[i]) * span / px


def fmt_year(y):
    y = int(round(y))
    return f"前{-y}" if y < 0 else str(y)


by_state = {}
for p in eng._label_placements:
    by_state.setdefault(p[0], []).append(p)

rects = eng._band_rects
segs = cfg["segments"]

# flagged cases from the v4 audit (seg idx, sample, state)
flagged = [
    (15, "end", "东吴"), (15, "mid", "东吴"), (16, "start", "东吴"),
    (20, "end", "晋国"), (20, "mid", "晋国"), (21, "start", "晋国"),
    (25, "end", "燕国"), (25, "mid", "赵国"),
    (34, "end", "北魏"), (35, "start", "北魏"),
    (47, "mid", "前燕"), (48, "mid", "辽"),
    (51, "end", "辽"), (52, "start", "辽"),
    (54, "end", "北魏"), (55, "start", "北魏"),
    (59, "end", "南宋"), (59, "mid", "大蒙古国"),
    (60, "start", "南宋"), (68, "end", "清"),
    (69, "start", "清"), (74, "mid", "辽"),
]

for (si, tag, want) in flagged:
    s = segs[si]
    y = {"start": s["start"] + 0.001,
         "mid": (s["start"] + s["end"]) / 2.0,
         "end": s["end"] - 0.001}[tag]
    cx = eng.strip_x(y)
    vis0, vis1 = cx - 960, cx + 960
    print(f"\n== seg#{si} {s['start']}..{s['end']} @{tag} year {y} "
          f"state {want} ==")
    for (st, x0, x1, y0, y1) in rects:
        if st != want:
            continue
        if x1 <= vis0 or x0 >= vis1:
            continue
        vx0, vx1 = max(x0, vis0), min(x1, vis1)
        if vx1 - vx0 < 30:
            continue
        print(f"  piece {fmt_year(offset_to_year(x0 - pad))}.."
              f"{fmt_year(offset_to_year(x1 - pad))} "
              f"w {x1 - x0:.0f} h {y1 - y0:.0f} "
              f"visible piece-rel {vx0 - x0:.0f}..{vx1 - x0:.0f}")
        for p in by_state.get(st, []):
            kind = p[1]
            if kind in ("nofull", "bare-suppressed", "nolabel"):
                print(f"    placement {kind} {p[2]!r}")
                continue
            lx, ly, tw, fs = p[3], p[4], p[5], p[6]
            print(f"    placement {kind} {p[2]!r} piece-rel "
                  f"x {lx - x0:.0f}..{lx + tw - x0:.0f} "
                  f"y {ly:.0f}..{ly + fs:.0f} fs {fs}")
