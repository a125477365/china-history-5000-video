"""Band-label audit for the China 5000y video (2026-12-02).

- Per-piece: every timeline band piece (state, years, w x h) and
  whether a label (full / bare) is drawn on it, or none.
- Per-frame: for each of the 82 segments, at start / mid / end
  frame years, every band piece visible in the 1920px window that
  shows NO label of its own state on its visible portion.
- Gaps: intervals with no important state alive (blank strip where
  the base map shows through).

Run: python3 audit_band_labels.py  (Engine init ~2 min)
Output: audit_band_labels_report.txt + stdout summary.
"""
import bisect
import json
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine  # noqa: E402

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time() - t0:.1f}s", flush=True)

pad = eng.strip_pad
keys = eng._seg_keys          # segment boundary years
seg_x0 = eng._seg_x0          # cumulative px offsets (no pad)


def offset_to_year(off):
    """Strip offset (no pad) -> fractional year (piecewise linear)."""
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


# ---- placements indexed by state -------------------------------------
placements = eng._label_placements
by_state = {}
for p in placements:
    by_state.setdefault(p[0], []).append(p)

rects = eng._band_rects
print(f"pieces: {len(rects)}, placements: {len(placements)}, "
      f"gaps: {len(eng._timeline_gaps)}")


def piece_label(st, x0, x1, y0, y1):
    """Kind of label drawn ON this piece: full / bare / bare-vertical /
    bare-tight / none.

    A placement counts for a piece when its box overlaps the piece
    rect (full labels may spill into a neighbouring piece of the
    same band, which still identifies the colour there). For a
    bare-vertical placement the recorded fsize is the FONT size, so
    the box height is the recomputed char stack, not fsize.
    """
    best = None
    for (pst, kind, text, lx, ly, tw, fs, _bx0, _bx1, _cx) \
            in by_state.get(st, []):
        if kind in ("nofull", "bare-suppressed", "nolabel"):
            continue
        if lx is None:
            continue
        if kind == "bare-vertical":
            bh = _vertical_stack_h(text, fs)
            box_h = bh
        else:
            box_h = fs
        if lx < x1 and lx + tw > x0 and ly < y1 and ly + box_h > y0:
            if kind == "full":
                return "full", text, (lx, ly, tw, fs)
            if best is None or kind == "bare":
                best = (kind, text, (lx, ly, tw, fs))
    return (best if best else ("none", None, None))


def _vertical_stack_h(text, fsize):
    """Recompute a vertical bare name's stack height from its font
    size (mirrors _vertical_bare_geom: ink heights + 1px gaps)."""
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


# ---- 1. per-piece audit ----------------------------------------------
nolabel_pieces = []   # (state, y0, y1, w, h, n_alive_in_interval)
piece_rows = []
for (st, x0, x1, y0, y1) in rects:
    y0y = offset_to_year(x0 - pad)
    y1y = offset_to_year(x1 - pad)
    w, h = x1 - x0, y1 - y0
    kind, text, box = piece_label(st, x0, x1, y0, y1)
    piece_rows.append((st, y0y, y1y, w, h, kind, text, box))
    if kind == "none":
        nolabel_pieces.append((st, y0y, y1y, w, h))

print(f"\n== pieces with NO label at all: {len(nolabel_pieces)} ==")
for (st, y0y, y1y, w, h) in sorted(nolabel_pieces, key=lambda r: r[1]):
    print(f"  {st} {fmt_year(y0y)}..{fmt_year(y1y)}  "
          f"piece {w}x{h}px")

# per-state: states with at least one labelled piece vs none at all
from collections import defaultdict
state_kinds = defaultdict(set)
for (st, y0y, y1y, w, h, kind, text, box) in piece_rows:
    state_kinds[st].add(kind)
fully_dark = [st for st, ks in state_kinds.items() if ks == {"none"}]
print(f"\n== states with NO label on ANY piece: {len(fully_dark)} ==")
for st in sorted(fully_dark):
    print(f"  {st}")

# ---- 2. frame-level check: 82 segments x start/mid/end --------------
# Only a visible portion >= 30px (one minimum-width segment) counts:
# a thinner sliver at the window edge cannot carry a readable name
# in any case, and is counted separately as an edge sliver.
segs = cfg["segments"]
frame_problems = {}   # (seg_idx, sample) -> [ (state, y0, y1, w) ]
sliver_count = 0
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
                sliver_count += 1
                continue
            kind, _t, _b = piece_label(st, vx0, vx1, y0, y1)
            if kind == "none":
                bad.append((st, offset_to_year(x0 - pad),
                            offset_to_year(x1 - pad), x1 - x0))
        if bad:
            frame_problems[(si, tag)] = bad

print(f"\n== segment-frames with a visible (>=30px) unnamed piece: "
      f"{len(frame_problems)} of {len(segs) * 3} sampled "
      f"(edge slivers <30px skipped: {sliver_count}) ==")
shown = 0
for (si, tag), bad in sorted(frame_problems.items()):
    s = segs[si]
    desc = ", ".join(
        f"{st}({fmt_year(a)}..{fmt_year(b)},{w}px)"
        for st, a, b, w in bad)
    print(f"  seg#{si} {s['start']}..{s['end']} @{tag}: {desc}")
    shown += 1
    if shown >= 40:
        print("  ... (truncated, see report file)")
        break

# ---- 3. gaps ----------------------------------------------------------
print(f"\n== timeline gaps (no important state alive): "
      f"{len(eng._timeline_gaps)} ==")
for (y0y, y1y, x0, x1) in eng._timeline_gaps:
    print(f"  {fmt_year(y0y)}..{fmt_year(y1y)}  width {x1 - x0:.0f}px")

# ---- 4. detail: -230..30 chunk (the user's frame) --------------------
print("\n== -230..30 pieces ==")
for (st, y0y, y1y, w, h, kind, text, box) in piece_rows:
    if y1y > -240 and y0y < 40:
        print(f"  {st} {fmt_year(y0y)}..{fmt_year(y1y)} {w}x{h}px "
              f"-> {kind} {text!r}")

# ---- 5. y-222 frame detail -------------------------------------------
print("\n== y-222 frame: visible pieces ==")
cx = eng.strip_x(-222)
vis0, vis1 = cx - 960, cx + 960
for (st, x0, x1, y0, y1) in rects:
    if x1 <= vis0 or x0 >= vis1:
        continue
    vx0, vx1 = max(x0, vis0), min(x1, vis1)
    kind, text, box = piece_label(st, vx0, vx1, y0, y1)
    # also: is there ANY label of this state visible in the window?
    any_vis = any(
        p[1] in ("full", "bare", "bare-vertical", "bare-tight",
                 "bare-repeat")
        and p[3] is not None
        and p[3] < vis1 and p[3] + p[5] > vis0
        for p in by_state.get(st, []))
    print(f"  {st} {fmt_year(offset_to_year(x0 - pad))}.."
          f"{fmt_year(offset_to_year(x1 - pad))} {x1 - x0}x{y1 - y0}px "
          f"screen {vx0 - cx + 960:.0f}..{vx1 - cx + 960:.0f} "
          f"-> on-piece: {kind} {text!r} ; "
          f"state label anywhere in window: {any_vis}")

# ---- 6. placements of the states that matter, in y-222 screen coords
print("\n== placements in y-222 frame (screen x) ==")
cx222 = eng.strip_x(-222)
for st in ("秦朝", "西楚", "汉", "西汉", "新朝", "更始汉", "晋国"):
    for p in by_state.get(st, []):
        kind = p[1]
        if kind in ("nofull", "bare-suppressed", "nolabel"):
            print(f"  {st} {kind} {p[2]!r}")
            continue
        lx, ly, tw, fs = p[3], p[4], p[5], p[6]
        bh = _vertical_stack_h(p[2], fs) if kind == "bare-vertical" \
            else fs
        print(f"  {st} {kind} {p[2]!r} screen "
              f"x {lx - cx222 + 960:.0f}..{lx + tw - cx222 + 960:.0f} "
              f"y {ly:.0f}..{ly + bh:.0f} fontsize {fs}")

# ---- 7. render smoke frames ------------------------------------------
from PIL import Image as _PILImage
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_bandlabels")
os.makedirs(outdir, exist_ok=True)
for year in (-222, -770, 317):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"rendered y{year}.png in {time.time() - t1:.1f}s",
          flush=True)
# zoom crops of the -200 region in the y-222 frame (timeline area)
im222 = _PILImage.open(os.path.join(outdir, "y-222.png"))
im222.crop((840, 850, 1500, 1000)).save(
    os.path.join(outdir, "y-222-timeline-zoom.png"))
im222.crop((950, 850, 1200, 1000)).resize((500, 300)).save(
    os.path.join(outdir, "y-222-gap-zoom.png"))
print("zoom crops saved")

# ---- write full report -------------------------------------------------
with open(os.path.join(BASE, "audit_band_labels_report.txt"),
          "w", encoding="utf-8") as f:
    f.write("BAND-LABEL AUDIT (2026-12-02)\n")
    f.write(f"pieces: {len(rects)}, placements: {len(placements)}\n")
    from collections import Counter as _Counter
    _kc = _Counter(p[1] for p in placements)
    f.write(f"placement kinds: {dict(_kc)}\n\n")
    f.write(f"PIECES WITH NO LABEL: {len(nolabel_pieces)}\n")
    for (st, y0y, y1y, w, h) in sorted(nolabel_pieces,
                                       key=lambda r: r[1]):
        f.write(f"  {st} {fmt_year(y0y)}..{fmt_year(y1y)} {w}x{h}px\n")
    f.write(f"\nSTATES WITH NO LABEL ON ANY PIECE: {len(fully_dark)}\n")
    for st in sorted(fully_dark):
        f.write(f"  {st}\n")
    f.write(f"\nSEGMENT-FRAMES WITH VISIBLE (>=30px) UNNAMED PIECE: "
            f"{len(frame_problems)} (edge slivers skipped: "
            f"{sliver_count})\n")
    for (si, tag), bad in sorted(frame_problems.items()):
        s = segs[si]
        desc = ", ".join(
            f"{st}({fmt_year(a)}..{fmt_year(b)},{w}px)"
            for st, a, b, w in bad)
        f.write(f"  seg#{si} {s['start']}..{s['end']} @{tag}: {desc}\n")
    f.write(f"\nGAPS: {len(eng._timeline_gaps)}\n")
    for (y0y, y1y, x0, x1) in eng._timeline_gaps:
        f.write(f"  {fmt_year(y0y)}..{fmt_year(y1y)} "
                f"width {x1 - x0:.0f}px\n")
    f.write("\nALL PIECES (state, years, w x h, kind, label):\n")
    for (st, y0y, y1y, w, h, kind, text, box) in piece_rows:
        f.write(f"  {st} {fmt_year(y0y)}..{fmt_year(y1y)} "
                f"{w}x{h}px {kind} {text!r}\n")
print("\nreport -> audit_band_labels_report.txt")
