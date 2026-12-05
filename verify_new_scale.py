"""Verify the redesigned timeline scale (2026-12-02 evening).

Checks, on a real Engine init:
  1. every positive-span segment width in [30, 300]
  2. every width == round(span * its chunk scale) — i.e. NO clamping
     was applied (the widths are natural, not stretched)
  3. every chunk's span ratio <= 10
  4. every chunk tick interval lv is in the ladder, ticks are global
     multiples of lv, no duplicate tick years
  5. adjacent drawn ticks are far enough apart in pixels that their
     labels cannot collide (guard should never trigger)
  6. the -207..-206 gap's natural width
Run: python3 verify_new_scale.py 2>&1 | tee verify_new_scale.log
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from PIL import Image, ImageDraw  # noqa: E402
import timeline_engine as te  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
eng = te.Engine(cfg)

segs = cfg["segments"]
widths = eng._seg_px
chunks = eng._scale_chunks

print("\n=== 1. segment widths in [30,300] ===")
bad = [(s["start"], s["end"], w) for s, w in zip(segs, widths)
       if s["end"] - s["start"] > 0 and not (30 <= w <= 300)]
print(f"  out of range: {len(bad)} {bad}")

print("\n=== 2. width == round(span * chunk scale) (no clamping) ===")
mismatch = []
for i, s in enumerate(segs):
    span = s["end"] - s["start"]
    if span <= 0:
        continue
    ch = next((c for c in chunks
               if c[0] <= s["start"] and s["end"] <= c[1]), None)
    assert ch is not None, f"no chunk for {s}"
    exp = int(round(span * ch[2]))
    if exp != widths[i]:
        mismatch.append((s["start"], s["end"], span, widths[i], exp))
print(f"  mismatches (would mean clamping/rounding drift): "
      f"{len(mismatch)} {mismatch}")

print("\n=== 3. chunk ratios <= 10 ===")
worst = 0.0
for (y0, y1, sc, lv) in chunks:
    cspans = [s["end"] - s["start"] for s in segs
              if y0 <= s["start"] and s["end"] <= y1
              and s["end"] - s["start"] > 0]
    r = max(cspans) / min(cspans)
    worst = max(worst, r)
    ws = [int(round(sp * sc)) for sp in cspans]
    print(f"  {y0}..{y1}: ratio {r:.2f} scale {sc:.4f} lv {lv} "
          f"widths {ws}")
print(f"  worst ratio: {worst:.2f} (must be <= 10)")

print("\n=== 4. ticks: ladder + global multiples + dedup ===")
LADDER = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000)
seen = set()
ticks = []
dupes = []
for (y0, y1, sc, lv) in chunks:
    assert lv in LADDER, f"lv {lv} not in ladder ({y0}..{y1})"
    first = -((-y0) // lv) * lv
    y = first
    while y <= y1:
        if y != 0 and y not in (-770, -256):
            assert y % lv == 0, f"tick {y} not a multiple of {lv}"
            if y in seen:
                dupes.append(y)
            seen.add(y)
            ticks.append((y, eng.strip_x(y)))
        y += lv
print(f"  ticks: {len(ticks)} unique, dupes: {dupes}")

print("\n=== 5. adjacent-tick label spacing (guard check) ===")
_img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
_d = ImageDraw.Draw(_img)
ticks.sort(key=lambda t: t[1])
viol = []
for (ya, xa), (yb, xb) in zip(ticks, ticks[1:]):
    wa = _d.textlength(te._fmt_year_label(ya), font=te.F_AXIS)
    wb = _d.textlength(te._fmt_year_label(yb), font=te.F_AXIS)
    need = (wa + wb) / 2 + 8
    if xb - xa < need - 1e-6:
        viol.append((ya, yb, round(xb - xa, 1), round(need, 1)))
print(f"  spacing violations (guard would skip): {len(viol)} {viol}")

print("\n=== 6. the -207..-206 gap ===")
gw = eng.strip_x(-206) - eng.strip_x(-207)
print(f"  gap width: {gw:.1f}px (chunk scale "
      f"{gw / 1:.1f} px/y; the -206..-202 segment next to it is "
      f"{eng.strip_x(-202) - eng.strip_x(-206):.0f}px, ratio 1:4)")
print(f"  TOTAL strip: {eng._strip_total_px}px "
      f"({eng._strip_total_px / 1920:.1f} screens)")
print(f"  chunks: {len(chunks)}")
