"""Palette audit for the FULL video config (audit_v12_colours.py-style,
generalised): concurrent + succession colour minima over the BAKED
colours, using the engine's own pair definitions, plus timeline band
heights from the rendered strip.

Pair definitions (timeline_engine._apply_political_palette):
  concurrent: imp_span[a][0] < imp_span[b][1] and vice versa
    (lane spans, inclusive ends).
  succession: gap = b.start - a.end in [0, 30] for any two important
    states (generalises the trial's 5y window + hard-coded 前秦/刘宋）.
Pass line 24.9 (the palette's optimal 5-subset minimum is 24.976,
verified by annealing in v10 — displays as 25.0).

Usage: python3 audit_full_colours.py [config.json]
"""
import json, os, sys, time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline_engine as te
from timeline_engine import TY0, TY1

BASE = os.path.dirname(os.path.abspath(__file__))
_cfg_path = sys.argv[1] if len(sys.argv) > 1 else \
    "full_video_v1_config.json"
cfg = json.load(open(os.path.join(BASE, _cfg_path), encoding="utf-8"))
print(f"=== auditing config: {_cfg_path} ===")

colors = {k: tuple(v) for k, v in cfg["colors"].items()}


def de2000(a, b):
    return te._de2000(te._rgb_to_lab(a), te._rgb_to_lab(b))


def hue_deg(rgb):
    import math
    lab = te._rgb_to_lab(rgb)
    return math.degrees(math.atan2(lab[2], lab[1])) % 360


imp_span = {}
for lane in cfg["lanes"]:
    for s, e, st, _lbl in lane:
        if st in imp_span:
            imp_span[st] = (min(imp_span[st][0], s),
                            max(imp_span[st][1], e))
        else:
            imp_span[st] = (s, e)
IMP = sorted(imp_span, key=lambda st: imp_span[st][0])
print(f"\n=== important states ({len(IMP)}) and baked colours ===")
for st in IMP:
    s, e = imp_span[st]
    print(f"  {st}: {s}-{e}  {colors[st]}  hue={hue_deg(colors[st]):.0f}deg")

# ---------- concurrent pairs (engine definition) ----------
conc = set()
for i in range(len(IMP)):
    for j in range(i + 1, len(IMP)):
        a, b = IMP[i], IMP[j]
        if (imp_span[a][0] < imp_span[b][1]
                and imp_span[b][0] < imp_span[a][1]):
            conc.add((a, b))
# ---------- succession pairs (engine definition, gap <= 30y) ----------
succ = set()
for a in IMP:
    for b in IMP:
        if a == b:
            continue
        gap = imp_span[b][0] - imp_span[a][1]
        if 0 <= gap <= 30:
            succ.add((a, b) if a < b else (b, a))
print(f"\nconcurrent pairs: {len(conc)}; succession pairs: {len(succ)}")
notes = cfg.get("_notes", {}).get("palette", {})
if notes:
    print(f"config notes record: concurrent={notes.get('concurrent_pairs')}, "
          f"succession={notes.get('succession_pairs_gap_le_30y')}")
    assert len(conc) == notes.get("concurrent_pairs"), \
        "concurrent count mismatch vs generator"
    assert len(succ) == notes.get("succession_pairs_gap_le_30y"), \
        "succession count mismatch vs generator"

PASS_LINE = 24.9
for name, pairs in (("CONCURRENT", sorted(conc)),
                    ("SUCCESSION", sorted(succ))):
    ds = sorted((de2000(colors[a], colors[b]), a, b) for a, b in pairs)
    print(f"\n=== {name}: min dE00 = {ds[0][0]:.1f} "
          f"({ds[0][1]} vs {ds[0][2]}) — must be >= {PASS_LINE} ===")
    bad = [d for d in ds if d[0] < PASS_LINE]
    print(f"  pairs below {PASS_LINE}: {len(bad)}")
    for d, a, b in ds[:10]:
        flag = "  <-- TOO CLOSE" if d < PASS_LINE else ""
        print(f"    {a} vs {b}: dE00={d:.1f}{flag}")
    print(f"  {name} CHECK:", "PASS" if not bad else "FAIL")
# The trial's named pair is inside the general rule (26y gap).
print(f"\n  前秦 vs 刘宋 (26y gap, in succession set): "
      f"dE00={de2000(colors['前秦'], colors['刘宋']):.1f}")

# ---------- band heights from the rendered strip ----------
print("\n=== building timeline strip (minimal engine) ===")
t0 = time.time()
eng = te.Engine.__new__(te.Engine)
eng.cfg = cfg
eng.year0 = cfg["year_start"]
eng.year1 = cfg["year_end"]
eng.fps = cfg.get("fps", 24)
eng.colors = dict(colors)
eng.alpha = cfg.get("polygon_alpha", 150)
eng.sliding = cfg.get("sliding_timeline", False)
eng.year_px = cfg.get("year_px", 10)
eng.tri_x = cfg.get("triangle_x", 960)
eng.strip_pad = cfg.get("strip_pad", 100)
eng._load_territories()
eng._compute_intervals()
eng._area_cache = {}
eng._map_cache = {}
eng._dim_cache = {}
eng._label_placements = []  # set by __init__ in the real Engine; the
# strip builder appends full/nofull label placements to it.
eng._precompute_timeline()
print(f"strip built in {time.time()-t0:.1f}s; "
      f"strip size {eng.timeline_strip.size}")
strip = eng.timeline_strip
for year in (390, 220, 1912, -2600):
    sx = eng.strip_x(year)
    runs = []
    prev = None
    for yy in range(TY0, TY1):
        window = [strip.getpixel((x, yy))[:3]
                  for x in range(max(0, sx - 20),
                                 min(strip.width, sx + 21))]
        filt = [p for p in window
                if not (p[0] > 240 and p[1] > 240 and p[2] > 240)
                and not (p[0] < 30 and p[1] < 30 and p[2] < 30)]
        if not filt:
            continue
        modal = Counter(filt).most_common(1)[0][0]
        if modal == prev:
            runs[-1][1] += 1
        else:
            runs.append([modal, 1])
            prev = modal
    big = [(c, h) for c, h in runs if h >= 3]
    per_colour = {}
    for c, h in big:
        per_colour[c] = per_colour.get(c, 0) + h
    heights = sorted(per_colour.values())
    tot = sum(heights)
    print(f"  year {year}: n_bands={len(heights)} heights={heights} "
          f"sum={tot} (expect 120) equal="
          f"{'YES' if heights and max(heights) - min(heights) <= 1 else 'NO'}")
