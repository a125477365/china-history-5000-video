"""Re-check Q3 centring with the VISIBLE INK box (not the EM box).

_ink_draw_y centres the visible ink on the piece centre, so the
correct check measures the ink bbox via textbbox, not (ly, ly+fs).
Run: python3 verify_three_q_ink.py  (Engine init ~3 min)
"""
import json
import os
import sys
import time
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from PIL import Image as _Image, ImageDraw as _ID  # noqa: E402
from timeline_engine import Engine, label_font  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time() - t0:.1f}s", flush=True)

placements = eng._label_placements
by_state = defaultdict(list)
for p in placements:
    by_state[p[0]].append(p)
rects = eng._band_rects

_d = _ID.Draw(_Image.new("RGBA", (8, 8), (0, 0, 0, 0)))


def ink_box(text, lx, ly, fsize):
    """Absolute ink bbox of `text` drawn at (lx, ly) with font size."""
    f = label_font(fsize)
    l, t, r, b = _d.textbbox((lx, ly), text, font=f)
    return l, t, r, b


bad_centre = []
outside = []
n_checked = 0
for (st, x0, x1, y0, y1) in rects:
    w, h = x1 - x0, y1 - y0
    mine = [p for p in by_state.get(st, [])
            if p[7] == x0 and p[8] == x1
            and p[1] not in ("nofull", "nolabel")]
    if not mine:
        continue
    p = mine[0]
    kind, text, lx, ly, tw, fs = p[1], p[2], p[3], p[4], p[5], p[6]
    if kind == "bare-vertical":
        # stacked chars: ink box = union of each char's ink box
        f = label_font(fs)
        _hs = []
        for _ch in text:
            _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=f)
            _hs.append(_b - _t)
        _slot = max(_hs) + 1
        # the draw code places char i centred at
        # vtop + i*slot + slot/2, where vtop = pcy - vh/2 and
        # vh = slot*n - 1. Recompute from the recorded vleft/vtop.
        vleft, vtop = lx, ly
        boxes = []
        for _i, _ch in enumerate(text):
            _cy = vtop + _i * _slot + _slot / 2.0
            # ink_draw_y for this char: measure directly
            from timeline_engine import _ink_draw_y
            _ly = _ink_draw_y(_d, _ch, f, _cy)
            _tw = _d.textlength(_ch, font=f)
            _cx = (x0 + x1) / 2.0
            boxes.append(ink_box(_ch, _cx - _tw / 2.0, _ly, fs))
        bx0 = min(b[0] for b in boxes)
        by0 = min(b[1] for b in boxes)
        bx1 = max(b[2] for b in boxes)
        by1 = max(b[3] for b in boxes)
    else:
        bx0, by0, bx1, by1 = ink_box(text, lx, ly, fs)
    n_checked += 1
    bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
    pcx, pcy = (x0 + x1) / 2, (y0 + y1) / 2
    if abs(bcx - pcx) > 2 or abs(bcy - pcy) > 2:
        bad_centre.append((st, kind, text, f"dx={bcx - pcx:.1f}",
                           f"dy={bcy - pcy:.1f}", f"fs={fs}"))
    if bx0 < x0 - 1 or bx1 > x1 + 1 or by0 < y0 - 1 or by1 > y1 + 1:
        outside.append((st, kind, text,
                        f"piece {x0}..{x1} {y0}..{y1}",
                        f"ink {bx0:.0f}..{bx1:.0f} {by0:.0f}..{by1:.0f}"))

print(f"labels checked (ink box): {n_checked}")
print(f"ink centre off by >2px: {len(bad_centre)}")
for row in bad_centre[:30]:
    print("  ", row)
print(f"ink box outside its piece: {len(outside)}")
for row in outside[:30]:
    print("  ", row)
