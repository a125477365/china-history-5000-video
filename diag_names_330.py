"""Diagnose band-name placement in a frame (before fix).

For a given year, render the frame and report, for every band piece
visible in the 1920px window:
  - the piece rect (strip x0,x1,y0,y1) and its vertical centre
  - every label placement of that state whose box overlaps the piece
  - each label's vertical centre vs the piece's vertical centre
    (offset in px; >0 = label ink sits below piece centre)
  - count of names of that state visible in the window
Run: python3 diag_names_330.py [year]
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine  # noqa: E402

year = float(sys.argv[1]) if len(sys.argv) > 1 else 330.0
cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
eng = Engine(cfg)
print(f"Engine init done; strip total {eng._strip_total_px}px, "
      f"chunks {len(eng._scale_chunks)}")

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(y):
    for s in cfg["segments"]:
        if s["start"] <= y < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


ev, rulers = event_for_year(year)
img = eng.render_frame(year, ev, rulers)
outdir = os.path.join(BASE, "smoke_closing_fix")
os.makedirs(outdir, exist_ok=True)
img.save(os.path.join(outdir, f"y{int(year)}_before.png"))
print(f"saved y{int(year)}_before.png")

cx = eng.strip_x(year)
vis0, vis1 = cx - 960, cx + 960
print(f"\nframe window strip x: {vis0:.0f}..{vis1:.0f} "
      f"(screen 0..1920, triangle at 960)")

placements = eng._label_placements
by_state = {}
for p in placements:
    by_state.setdefault(p[0], []).append(p)

# count names of each state visible in the window
from collections import Counter
vis_names = Counter()
for p in placements:
    kind = p[1]
    if kind in ("nofull", "bare-suppressed", "nolabel"):
        continue
    lx, ly, tw, fs = p[3], p[4], p[5], p[6]
    if lx is None:
        continue
    bh = fs
    if kind == "bare-vertical":
        # recompute stack height
        from PIL import Image as _I, ImageDraw as _ID
        from timeline_engine import label_font as _lf
        _img = _I.new("RGBA", (8, 8), (0, 0, 0, 0))
        _d = _ID.Draw(_img)
        _f = _lf(fs)
        _hs = []
        for _ch in p[2]:
            _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=_f)
            _hs.append(_b - _t)
        bh = (max(_hs) + 1) * len(p[2]) - 1
    if lx < vis1 and lx + tw > vis0:
        vis_names[(p[0], kind)] += 1

print("\nnames visible in window, per state+kind:")
for (st, kind), n in sorted(vis_names.items()):
    print(f"  {st} {kind}: {n}")

print("\nper visible piece: piece v-centre vs label ink v-centre")
for (st, x0, x1, y0, y1) in eng._band_rects:
    if x1 <= vis0 or x0 >= vis1:
        continue
    vx0, vx1 = max(x0, vis0), min(x1, vis1)
    if vx1 - vx0 < 30:
        continue
    pc = (y0 + y1) / 2.0
    labs = []
    for p in by_state.get(st, []):
        kind = p[1]
        if kind in ("nofull", "bare-suppressed", "nolabel"):
            continue
        lx, ly, tw, fs = p[3], p[4], p[5], p[6]
        if lx is None:
            continue
        bh = fs
        if kind == "bare-vertical":
            from PIL import Image as _I, ImageDraw as _ID
            from timeline_engine import label_font as _lf
            _img = _I.new("RGBA", (8, 8), (0, 0, 0, 0))
            _d = _ID.Draw(_img)
            _f = _lf(fs)
            _hs = []
            for _ch in p[2]:
                _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=_f)
                _hs.append(_b - _t)
            bh = (max(_hs) + 1) * len(p[2]) - 1
        # label overlaps this piece's visible portion?
        if lx < vx1 and lx + tw > vx0 and ly < y1 and ly + bh > y0:
            labs.append((kind, p[2], lx - cx + 960, ly + bh / 2.0 - pc))
    lab_s = "; ".join(
        f"{k} {t!r} scrx {sx:.0f} dy {dy:+.1f}"
        for k, t, sx, dy in labs) or "(no label on piece)"
    print(f"  {st} piece x {x0:.0f}..{x1:.0f} y {y0:.0f}..{y1:.0f} "
          f"(h {y1 - y0:.0f}, vc {pc:.1f}) -> {lab_s}")
