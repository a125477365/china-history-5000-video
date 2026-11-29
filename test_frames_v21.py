"""Verify the v21 fix: full timeline labels centred on the WHOLE band.

Usage: python3 test_frames_v21.py
Writes /tmp/t21_y<year>.png and /tmp/t21_y<year>_timeline.png (2.5x
zoom of the timeline strip area y 820-1010).

Two checks:
1. EXACT GEOMETRY from eng._label_placements (recorded during the
   strip precompute): every full label's centre (lx + tw/2) must
   equal its band centre ((band_x0 + band_x1) / 2 = strip_x(cy))
   within a couple of pixels; states with no full label and
   suppressed bare names are listed.
2. PIXEL MEASUREMENT on rendered frames: for each (frame year,
   state), find the band's extent by exact colour match in the
   timeline area, and find the full label's white-text run nearest
   the expected centre (masking the playhead line at x 956-964),
   then report measured label centre vs measured band centre in
   pixels AND years (10 px = 1 year).
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine
from PIL import Image

with open(os.path.join(BASE, "trial_threekingdoms_v21_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

eng = Engine(cfg)
print("key states:", sorted(eng.key_states))
print()

# ---- check 1: exact geometry from the recorded placements ----
print("=== recorded label placements (strip coords) ===")
for (st, kind, text, lx, ly, tw, fsize, bx0, bx1, cx) in eng._label_placements:
    if kind == "full":
        centre = lx + tw / 2.0
        band_c = (bx0 + bx1) / 2.0
        print(f"  FULL {st}: {text!r} size={fsize}px centre_x={centre:.1f} "
              f"band_centre_x={band_c:.1f} diff={centre - band_c:+.1f}px "
              f"= {(centre - band_c) / 10:+.2f}yr")
    elif kind == "nofull":
        print(f"  NOFULL {st}: {text!r} has NO full label "
              f"(centre piece too narrow / no valid y)")
    elif kind == "bare-suppressed":
        print(f"  BARE-SUPPRESSED {st}: bare name at x={lx:.0f} "
              f"would collide with the full label")
print()

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


def column_runs(cols, gap=4):
    """Contiguous runs of x-columns (ints); a gap > `gap` splits."""
    runs = []
    if not cols:
        return runs
    start = prev = cols[0]
    for c in cols[1:]:
        if c - prev > gap:
            runs.append((start, prev))
            start = c
        prev = c
    runs.append((start, prev))
    return runs


def measure_frame(img, year, state):
    """Measure one state's full label on a rendered frame.
    Returns (band_cx, label_cx, diff_px, diff_yr) in frame coords,
    or None when the label is not measurable in this frame."""
    paste_x = eng.strip_paste_x(float(year))
    # expected geometry from the recording (strip coords -> frame)
    rec = [r for r in eng._label_placements
           if r[0] == state and r[1] == "full"]
    if not rec:
        return None
    (_, _, text, lx, ly, tw, fsize, bx0, bx1, cx) = rec[0]
    exp_cx = paste_x + cx
    exp_band_cx = paste_x + (bx0 + bx1) / 2.0
    # Band extent by exact colour match in the timeline area. Colours
    # are REUSED across non-overlapping states (e.g. 魏 and 后赵 share
    # one), so take the run nearest the expected band centre; merge
    # runs split only by the white playhead line (gap <= 10px).
    col = tuple(cfg["colors"][state])
    px = img.load()
    xs = []
    for x in range(60, 1860):
        for y in range(830, 950):
            if px[x, y][:3] == col:
                xs.append(x)
                break
    if not xs:
        return None
    band_runs = column_runs(sorted(set(xs)), gap=10)
    best = min(band_runs,
               key=lambda r: abs((r[0] + r[1]) / 2.0 - exp_band_cx))
    band_cx = (best[0] + best[1]) / 2.0
    # Full label's INK bbox: white pixels inside the recorded logical
    # bbox (plus a 3px margin), playhead line masked out. The logical
    # bbox is the engine's own placement, so this window isolates the
    # label from neighbouring text; the ink centre is then compared
    # with the band centre. (A single white run is NOT the label: a
    # label's glyphs split into several runs, so picking one run
    # measures one glyph, not the label.)
    fx0 = paste_x + lx
    fx1 = paste_x + lx + tw
    y0 = max(830, int(ly) - 2)
    y1 = min(950, int(ly) + fsize + 2)
    ink_xs = []
    for x in range(int(fx0) - 3, int(fx1) + 4):
        if 956 <= x <= 964:
            continue
        if x < 60 or x >= 1860:
            continue
        for y in range(y0, y1):
            r, g, b = px[x, y][:3]
            if r > 240 and g > 240 and b > 240:
                ink_xs.append(x)
                break
    if not ink_xs:
        return (band_cx, None, None, None, None)
    ink_cx = (min(ink_xs) + max(ink_xs)) / 2.0
    ink_w = max(ink_xs) - min(ink_xs)
    return (band_cx, ink_cx, ink_cx - band_cx,
            (ink_cx - band_cx) / 10.0, ink_w)


# ---- check 2: pixel measurement on rendered frames ----
plan = {
    250: ["魏", "蜀", "吴", "西晋"],
    335: ["前赵", "前燕", "东晋", "前秦"],
    372: ["东晋", "前秦", "后燕", "后秦", "北魏"],
    403: ["东晋", "后燕", "后秦", "北魏"],
}
for year, states in plan.items():
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    out = f"/tmp/t21_y{year}.png"
    img.save(out)
    crop = img.crop((0, 820, 1920, 1010)).resize((4800, 475))
    crop.save(f"/tmp/t21_y{year}_timeline.png")
    print(f"year {year}: highlight={ev.get('highlight_states')} -> {out}")
    for st in states:
        m = measure_frame(img, year, st)
        if m is None:
            print(f"  {st}: no full label (expected if NOFULL)")
            continue
        band_cx, label_cx, dpx, dyr, ink_w = m
        if label_cx is None:
            print(f"  {st}: band centre x={band_cx:.1f} but NO white "
                  f"text found inside the recorded label bbox!")
        else:
            print(f"  {st}: band centre x={band_cx:.1f}, label ink "
                  f"centre x={label_cx:.1f}, diff={dpx:+.1f}px = "
                  f"{dyr:+.2f}yr (ink width {ink_w}px)")
    print()

# 后赵 must have no full label anywhere.
print("后赵 placements:",
      [r for r in eng._label_placements if r[0] == "后赵"])
