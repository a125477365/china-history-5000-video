"""Three-questions verification (2026-12-02 evening).

Q1: same-year multi key events — answered from data (see stdout).
Q2: key-state map labels must be WHITE (dim=False); non-key grey.
Q3: one name PER SEGMENT-piece: full label if it fits, else bare
    name, else nothing; centred H and V in its piece; no overlaps.
    前赵 must show its years in the pieces that fit them.

Renders y330, y-222, y-770 into smoke_three_q/ + crops.
Run: python3 verify_three_q.py  (Engine init ~2 min)
"""
import bisect
import json
import os
import sys
import time
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time() - t0:.1f}s", flush=True)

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


# ---- Q2: map-label dim flags -----------------------------------------
print("\n== Q2: map-label colour (dim flag) ==")
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


key_states = set(eng.key_states)
q2_bad = []
for year in (-770, 317, 330):
    ev, rulers = event_for_year(year)
    hl = frozenset(ev["highlight_states"])
    cmds = eng._get_placed_labels(float(year), hl, ev["lines"])
    n_text = n_key_white = n_key_grey = n_nonkey_grey = n_nonkey_white = 0
    key_grey_names = []
    for cmd in cmds:
        if cmd[0] != "text":
            continue
        n_text += 1
        _t, _x, _y, state, _sz, dim = cmd
        if state in key_states:
            if dim:
                n_key_grey += 1
                key_grey_names.append(state)
            else:
                n_key_white += 1
        else:
            if dim:
                n_nonkey_grey += 1
            else:
                n_nonkey_white += 1
    print(f"  year {year}: text labels {n_text}, key WHITE {n_key_white}, "
          f"key GREY {n_key_grey} {key_grey_names}, "
          f"non-key grey {n_nonkey_grey}, non-key white {n_nonkey_white}")
    if n_key_grey:
        q2_bad.append((year, key_grey_names))
print("  Q2 FAIL (key state drawn grey):", q2_bad if q2_bad else "NONE")

# ---- Q3: per-piece band labels ---------------------------------------
placements = eng._label_placements
by_state = defaultdict(list)
for p in placements:
    by_state[p[0]].append(p)
rects = eng._band_rects
print(f"\n== Q3: pieces {len(rects)}, placements {len(placements)} ==")
print("  placement kinds:", dict(Counter(p[1] for p in placements)))


def _vertical_stack_h(text, fsize):
    from PIL import Image as _Image, ImageDraw as _ID
    from timeline_engine import label_font as _lf
    _img = _Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    _d = _ID.Draw(_img)
    _f = _lf(fsize)
    _hs = []
    for _ch in text:
        _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=_f)
        _hs.append(_b - _t)
    return (max(_hs) + 1) * len(text) - 1


# per-piece: label kind on each piece + centring + overlap checks
# A placement belongs to a piece when its recorded piece range
# (elements 7,8) equals the piece x-range.
nolabel = []
offcentre = []
boxes = []  # (st, kind, x0, y0, x1, y1) for overlap check
for (st, x0, x1, y0, y1) in rects:
    w, h = x1 - x0, y1 - y0
    mine = [p for p in by_state.get(st, [])
            if p[7] == x0 and p[8] == x1
            and p[1] not in ("nofull", "nolabel")]
    if len(mine) > 1:
        print(f"  !! {st} piece {fmt_year(offset_to_year(x0 - pad))}.."
              f"{fmt_year(offset_to_year(x1 - pad))}: {len(mine)} labels!")
    if not mine:
        nolabel.append((st, offset_to_year(x0 - pad),
                        offset_to_year(x1 - pad), w, h))
        continue
    p = mine[0]
    kind, text, lx, ly, tw, fs = p[1], p[2], p[3], p[4], p[5], p[6]
    if kind == "bare-vertical":
        bh = _vertical_stack_h(text, fs)
        bx0, bx1 = lx, lx + tw
        by0, by1 = ly, ly + bh
    else:
        bx0, bx1 = lx, lx + tw
        by0, by1 = ly, ly + fs
    # centred? box centre vs piece centre (allow 2px for ink rounding)
    bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
    pcx, pcy = (x0 + x1) / 2, (y0 + y1) / 2
    if abs(bcx - pcx) > 2 or abs(bcy - pcy) > 2:
        offcentre.append((st, kind, text, fmt_year(offset_to_year(x0 - pad)),
                          fmt_year(offset_to_year(x1 - pad)),
                          f"dx={bcx - pcx:.1f} dy={bcy - pcy:.1f}"))
    # inside its piece?
    if bx0 < x0 - 1 or bx1 > x1 + 1 or by0 < y0 - 1 or by1 > y1 + 1:
        offcentre.append((st, kind, text, fmt_year(offset_to_year(x0 - pad)),
                          fmt_year(offset_to_year(x1 - pad)),
                          "OUTSIDE PIECE"))
    boxes.append((st, kind, bx0, by0, bx1, by1))

print(f"  pieces with NO label: {len(nolabel)}")
for (st, a, b, w, h) in sorted(nolabel, key=lambda r: r[1])[:30]:
    print(f"    {st} {fmt_year(a)}..{fmt_year(b)} {w}x{h}px")
print(f"  off-centre / outside-piece labels: {len(offcentre)}")
for row in offcentre[:30]:
    print("   ", row)
# overlaps between any two label boxes
overlaps = []
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        a, b = boxes[i], boxes[j]
        if (a[2] < b[4] - 1 and b[2] < a[4] - 1
                and a[3] < b[5] - 1 and b[3] < a[5] - 1):
            overlaps.append((a, b))
print(f"  overlapping label pairs: {len(overlaps)}")
for a, b in overlaps[:20]:
    print("   ", a, "VS", b)

# 前赵 detail
print("\n== 前赵 pieces ==")
for (st, x0, x1, y0, y1) in rects:
    if st != "前赵":
        continue
    mine = [p for p in by_state.get(st, [])
            if p[7] == x0 and p[8] == x1
            and p[1] not in ("nofull", "nolabel")]
    print(f"  {fmt_year(offset_to_year(x0 - pad))}.."
          f"{fmt_year(offset_to_year(x1 - pad))} "
          f"{x1 - x0}x{y1 - y0}px -> "
          + (f"{mine[0][1]} {mine[0][2]!r} {mine[0][6]}px"
             if mine else "NO LABEL"))

# frame-level: visible >=30px pieces with no label (82 segs x 3)
segs = cfg["segments"]
frame_problems = {}
for si, s in enumerate(segs):
    span = s["end"] - s["start"]
    if span <= 0:
        continue
    for tag, y in (("start", s["start"] + 0.001),
                   ("mid", (s["start"] + s["end"]) / 2.0),
                   ("end", s["end"] - 0.001)):
        cx = eng.strip_x(y)
        vis0, vis1 = cx - 960, cx + 960
        bad = []
        for (st, x0, x1, y0, y1) in rects:
            if x1 <= vis0 or x0 >= vis1:
                continue
            vx0, vx1 = max(x0, vis0), min(x1, vis1)
            if vx1 - vx0 < 30:
                continue
            mine = [p for p in by_state.get(st, [])
                    if p[7] == x0 and p[8] == x1
                    and p[1] not in ("nofull", "nolabel")]
            if not mine:
                bad.append((st, offset_to_year(x0 - pad),
                            offset_to_year(x1 - pad), x1 - x0))
        if bad:
            frame_problems[(si, tag)] = bad
print(f"\n== segment-frames with visible (>=30px) unnamed piece: "
      f"{len(frame_problems)} of {len(segs) * 3} sampled ==")
for (si, tag), bad in sorted(frame_problems.items())[:25]:
    s = segs[si]
    print(f"  seg#{si} {s['start']}..{s['end']} @{tag}: "
          + ", ".join(f"{st}({fmt_year(a)}..{fmt_year(b)},{w}px)"
                      for st, a, b, w in bad))

# ---- render smoke frames ---------------------------------------------
from PIL import Image as _PILImage
outdir = os.path.join(BASE, "smoke_three_q")
os.makedirs(outdir, exist_ok=True)
for year in (330, -222, -770):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"rendered y{year}.png in {time.time() - t1:.1f}s", flush=True)
for year in (330, -222, -770):
    im = _PILImage.open(os.path.join(outdir, f"y{year}.png"))
    im.crop((0, 850, 1920, 1000)).save(
        os.path.join(outdir, f"y{year}-timeline.png"))
    # map crop (top area where small key states live)
    im.crop((0, 0, 1920, 850)).save(
        os.path.join(outdir, f"y{year}-map.png"))
print("crops saved")
