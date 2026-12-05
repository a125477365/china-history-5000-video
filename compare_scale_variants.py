"""Compare scale-choice variants for the ratio<=10 chunks.

A: scale = 300/max  (longest segment = 300px)
B: scale = 30/min   (shortest segment = 30px)
C: scale continuity — first chunk 300/max; each later chunk takes the
   previous chunk's scale clamped into its own valid interval
   [30/min, 300/max] (the endpoint closest to the previous scale,
   i.e. the smallest possible scale jump).

For each: total width, widths out of [30,300], tiny spans drawn
>= 200px, tick feasibility (ladder max 2000y must reach widest
label + 8px), and the largest adjacent scale jump.
"""
import json
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from PIL import Image, ImageDraw  # noqa: E402
import timeline_engine as te  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
segs = [s for s in cfg["segments"] if s["end"] - s["start"] > 0]
spans = [(s["start"], s["end"], s["end"] - s["start"]) for s in segs]

LADDER = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000)
_img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
_d = ImageDraw.Draw(_img)


def label_w(y):
    return _d.textlength(te._fmt_year_label(y), font=te.F_AXIS)


def greedy(items):
    chunks = []
    cur = [items[0]]
    mn = mx = items[0][1]
    for it in items[1:]:
        sp = it[1]
        nmin, nmax = min(mn, sp), max(mx, sp)
        if nmax / nmin <= 10:
            cur.append(it)
            mn, mx = nmin, nmax
        else:
            chunks.append(cur)
            cur = [it]
            mn = mx = sp
    chunks.append(cur)
    return chunks


chunks = greedy([(i, sp) for i, (_, _, sp) in enumerate(spans)])


def evaluate(name, scales):
    total = 0
    bad = []
    extremes = []
    tick_bad = []
    jumps = []
    for ci, (c, sc) in enumerate(zip(chunks, scales)):
        y0 = spans[c[0][0]][0]
        y1 = spans[c[-1][0]][1]
        for (idx, sp) in c:
            w = int(round(sp * sc))
            total += w
            if w < 30 or w > 300:
                bad.append((spans[idx][0], spans[idx][1], sp, w))
            if sp <= 4 and w >= 200:
                extremes.append((spans[idx][0], spans[idx][1], sp, w))
        maxw = max(label_w(y) for y in range(y0, y1 + 1) if y != 0)
        lv = next((t for t in LADDER if t * sc >= maxw + 8), None)
        if lv is None:
            tick_bad.append((y0, y1, f"scale {sc:.3f}: "
                             f"2000y = {2000 * sc:.0f}px < "
                             f"{maxw + 8:.0f}px needed"))
        if ci:
            jumps.append(scales[ci] / scales[ci - 1]
                         if scales[ci] >= scales[ci - 1]
                         else scales[ci - 1] / scales[ci])
    print(f"\n=== variant {name} ===")
    print(f"  total width: {total}px, chunks: {len(chunks)}")
    print(f"  widths out of [30,300]: {len(bad)} {bad}")
    print(f"  tiny spans (<=4y) drawn >= 200px: {len(extremes)}")
    for (a, b, sp, w) in extremes:
        print(f"    {a}..{b} {sp}y -> {w}px")
    print(f"  tick-infeasible chunks (ladder max 2000): "
          f"{len(tick_bad)}")
    for t in tick_bad:
        print(f"    {t}")
    print(f"  largest adjacent scale jump: {max(jumps):.1f}x; "
          f"jumps > 10x: {sum(1 for j in jumps if j > 10)} of "
          f"{len(jumps)}")
    print(f"  scale range: {min(scales):.3f}..{max(scales):.3f} px/y")
    return total


# A: 300/max
scales_a = [300 / max(sp for _, sp in c) for c in chunks]
evaluate("A  scale = 300/max", scales_a)

# B: 30/min
scales_b = [30 / min(sp for _, sp in c) for c in chunks]
evaluate("B  scale = 30/min", scales_b)

# C: continuity
scales_c = []
prev = None
for c in chunks:
    lo = 30 / min(sp for _, sp in c)
    hi = 300 / max(sp for _, sp in c)
    if prev is None:
        sc = hi
    else:
        sc = min(max(prev, lo), hi)
    scales_c.append(sc)
    prev = sc
evaluate("C  continuity (clamp prev scale into interval)", scales_c)

print("\n=== variant C per-chunk detail ===")
for ci, (c, sc) in enumerate(zip(chunks, scales_c)):
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    cspans = [sp for _, sp in c]
    ws = [int(round(sp * sc)) for sp in cspans]
    maxw = max(label_w(y) for y in range(y0, y1 + 1) if y != 0)
    lv = next((t for t in LADDER if t * sc >= maxw + 8), None)
    print(f"  #{ci} {y0}..{y1} spans {cspans} scale {sc:.3f} "
          f"widths {ws} lv {lv} ({lv * sc:.0f}px)" if lv else
          f"  #{ci} {y0}..{y1} spans {cspans} scale {sc:.3f} "
          f"widths {ws} lv NONE (infeasible)")
