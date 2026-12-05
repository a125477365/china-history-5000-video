"""Verify the closing-fix (2026-12-02): one name per state, centred;
tick-skip re-review; ending at Qing's fall.

Checks, on a real Engine init (new config + new engine):
  1. scale still valid: segment widths in [30,300], no clamping.
  2. ticks: for each guard-skipped tick, report the colliding drawn
     label and the overlap (0px margin vs 8px margin) — keep if the
     labels do not actually overlap.
  3. band names: per state, how many names total; per frame (82 segs
     x start/mid/end), at most ONE name per state visible; every
     drawn name's ink centre within 2px of its piece's vertical
     centre (vertical centring); no two DIFFERENT states' names
     overlap in any sampled frame.
  4. ending: no 中华民国 lane/band; 1912 event is Sun Yat-sen / Qing.
  5. render smoke frames y-222, y-770, y317, y330, y1912.
Run: python3 verify_closing_fix.py 2>&1 | tee verify_closing_fix.log
"""
import bisect
import json
import os
import sys
import time
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from PIL import Image, ImageDraw  # noqa: E402
import timeline_engine as te  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
t0 = time.time()
eng = te.Engine(cfg)
print(f"Engine init: {time.time() - t0:.1f}s", flush=True)

segs = cfg["segments"]
widths = eng._seg_px
chunks = eng._scale_chunks

print("\n=== 1. scale still valid ===")
bad = [(s["start"], s["end"], w) for s, w in zip(segs, widths)
       if s["end"] - s["start"] > 0 and not (30 <= w <= 300)]
print(f"  out of range: {len(bad)} {bad}")
print(f"  chunks: {len(chunks)}, total strip: {eng._strip_total_px}px")

print("\n=== 4. ending (Qing's fall, no 民国） ===")
print("  1912 event:", [e for e in cfg["events"] if e["year"] == 1912])
print("  民国 lanes:", [s for lane in cfg["lanes"] for s in lane
                        if s[2] == "中华民国"])
print("  segments:", len(segs), " total_s:",
      cfg["_notes"]["runtime"]["total_s"])

print("\n=== 2. tick skips: overlap analysis ===")
# Recompute tick label boxes exactly as _draw_axis_ticks_and_labels
# does, in chunk order, and find what each skipped tick collides with.
_img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
_d = ImageDraw.Draw(_img)
occupied = []  # (left, right, year)
skipped = []
for (cy0, cy1, sc, lv) in chunks:
    first = -((-cy0) // lv) * lv
    y = first
    while y <= cy1:
        if y != 0 and y not in (-770, -256):
            tx = eng.strip_x(y)
            tlabel = te._fmt_year_label(y)
            ttw = _d.textlength(tlabel, font=te.F_AXIS)
            left, right = tx - ttw / 2, tx + ttw / 2
            hit = None
            for (l, r, yy) in occupied:
                if left < r + 8 and right > l - 8:
                    hit = (yy, l, r)
                    break
            if hit:
                # overlap with 0px margin?
                ov0 = min(right, hit[2]) - max(left, hit[1])
                gap0 = max(hit[1] - right, left - hit[2])
                skipped.append((y, tlabel, round(left, 1),
                                round(right, 1), hit[0],
                                round(hit[1], 1), round(hit[2], 1),
                                round(ov0, 1), round(gap0, 1)))
            else:
                occupied.append((left, right, y))
        y += lv
print(f"  skipped ticks: {len(skipped)}")
for (y, lab, l, r, hy, hl, hr, ov0, gap0) in skipped:
    verdict = ("REAL OVERLAP %.1fpx" % ov0 if ov0 > 0
               else "no overlap, gap %.1fpx (8px margin only)" % gap0)
    print(f"  tick {y} {lab!r} [{l}..{r}] collides with {hy} "
          f"[{hl}..{hr}] -> {verdict}")

print("\n=== 3a. names per state (whole strip) ===")
placements = eng._label_placements
by_state = defaultdict(list)
for p in placements:
    by_state[p[0]].append(p)
kinds = Counter(p[1] for p in placements)
print(f"  placement kinds: {dict(kinds)}")
multi = {st: [p for p in ps if p[1] in (
    "full", "bare", "bare-vertical", "bare-tight")]
    for st, ps in by_state.items()}
multi = {st: v for st, v in multi.items() if len(v) > 1}
print(f"  states with >1 drawn name on the strip: {len(multi)}")
for st, v in sorted(multi.items()):
    print(f"    {st}: {len(v)} "
          f"{[(p[1], p[2]) for p in v]}")

print("\n=== 3b. vertical centring (ink centre vs piece centre) ===")
# For each drawn name, find its piece and compare ink centre to the
# piece's vertical centre. Ink centre: ly + (top+bottom)/2 from
# textbbox; for bare-vertical use the stack centre (already centred
# by construction, check via vtop+vh/2).
off = []
for p in placements:
    kind = p[1]
    if kind in ("nofull", "bare-suppressed", "nolabel"):
        continue
    st, text, lx, ly, tw, fs = p[0], p[2], p[3], p[4], p[5], p[6]
    if lx is None:
        continue
    # find the piece containing the label's x-centre
    cxp = lx + tw / 2.0
    piece = None
    for (pst, x0, x1, y0, y1) in eng._band_rects:
        if pst == st and x0 <= cxp < x1:
            piece = (x0, x1, y0, y1)
            break
    if piece is None:
        # label may sit on a neighbouring piece of the same band
        # (full label spill); use the nearest piece by x
        cands = [(abs((x0 + x1) / 2 - cxp), (x0, x1, y0, y1))
                 for (pst, x0, x1, y0, y1) in eng._band_rects
                 if pst == st]
        if not cands:
            continue
        piece = min(cands)[1]
    _x0, _x1, y0, y1 = piece
    pc = (y0 + y1) / 2.0
    if kind == "bare-vertical":
        bh = 0
        _f = te.label_font(fs)
        _hs = []
        for _ch in text:
            _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=_f)
            _hs.append(_b - _t)
        bh = (max(_hs) + 1) * len(text) - 1
        ink_c = ly + bh / 2.0
    else:
        _f = te.label_font(fs)
        _l, _t, _r, _b = _d.textbbox((0, 0), text, font=_f)
        ink_c = ly + (_t + _b) / 2.0
    off.append((st, kind, text, round(ink_c - pc, 1)))
bad_off = [o for o in off if abs(o[3]) > 2.0]
print(f"  names checked: {len(off)}, off-centre by >2px: {len(bad_off)}")
for o in sorted(bad_off, key=lambda r: -abs(r[3]))[:20]:
    print(f"    {o[0]} {o[1]} {o[2]!r} dy {o[3]:+.1f}px")

print("\n=== 3c. per-frame: at most ONE name per state; cross-state "
      "overlap ===")
keys = eng._seg_keys
seg_x0 = eng._seg_x0
pad = eng.strip_pad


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


def name_box(p):
    """(x0, y0, x1, y1) of a drawn name's ink box, strip coords."""
    kind = p[1]
    lx, ly, tw, fs = p[3], p[4], p[5], p[6]
    if lx is None:
        return None
    if kind == "bare-vertical":
        _f = te.label_font(fs)
        _hs = []
        for _ch in p[2]:
            _l, _t, _r, _b = _d.textbbox((0, 0), _ch, font=_f)
            _hs.append(_b - _t)
        bh = (max(_hs) + 1) * len(p[2]) - 1
        _l, _t, _r, _b = _d.textbbox((0, 0), p[2][0], font=_f)
        return (lx, ly, lx + tw, ly + bh)
    _f = te.label_font(fs)
    _l, _t, _r, _b = _d.textbbox((0, 0), p[2], font=_f)
    return (lx, ly + _t, lx + tw, ly + _b)


drawn = [p for p in placements
         if p[1] in ("full", "bare", "bare-vertical", "bare-tight")]
boxes = [(p, name_box(p)) for p in drawn]
boxes = [(p, b) for p, b in boxes if b is not None]
multi_frames = 0
cross_overlaps = []
total_frames = 0
for si, s in enumerate(segs):
    span = s["end"] - s["start"]
    if span <= 0:
        continue
    for tag, y in (("start", s["start"] + 0.001),
                   ("mid", (s["start"] + s["end"]) / 2.0),
                   ("end", s["end"] - 0.001)):
        total_frames += 1
        cx = eng.strip_x(y)
        vis0, vis1 = cx - 960, cx + 960
        inwin = [(p, b) for p, b in boxes
                 if b[0] < vis1 and b[2] > vis0]
        cnt = Counter(p[0] for p, b in inwin)
        dups = {st: n for st, n in cnt.items() if n > 1}
        if dups:
            multi_frames += 1
            if multi_frames <= 10:
                print(f"  frame seg#{si} {s['start']}..{s['end']} "
                      f"@{tag}: multi-name {dups}")
        # cross-state overlap in this window
        for i in range(len(inwin)):
            for j in range(i + 1, len(inwin)):
                (p1, b1), (p2, b2) = inwin[i], inwin[j]
                if p1[0] == p2[0]:
                    continue
                if (b1[0] < b2[2] - 1 and b2[0] < b1[2] - 1
                        and b1[1] < b2[3] - 1 and b2[1] < b1[3] - 1):
                    cross_overlaps.append(
                        (si, tag, p1[0], p1[2], p2[0], p2[2],
                         [round(v, 1) for v in b1],
                         [round(v, 1) for v in b2]))
print(f"  sampled frames: {total_frames}, frames with a state "
      f"showing >1 name: {multi_frames}")
print(f"  cross-state name overlaps in sampled frames: "
      f"{len(cross_overlaps)}")
for co in cross_overlaps[:15]:
    print(f"    seg#{co[0]} @{co[1]}: {co[2]} {co[3]!r} vs "
          f"{co[4]} {co[5]!r} boxes {co[6]} {co[7]}")

print("\n=== 5. render smoke frames ===")
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_closing_fix")
os.makedirs(outdir, exist_ok=True)
for year in (-222, -770, 317, 330, 1912):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"  rendered y{year}.png in {time.time() - t1:.1f}s",
          flush=True)
# timeline zoom crops for the 330 frame
im330 = Image.open(os.path.join(outdir, "y330.png"))
im330.crop((0, 850, 1920, 1000)).save(
    os.path.join(outdir, "y330-timeline.png"))
print("  y330-timeline crop saved")
print("\nverify done")
