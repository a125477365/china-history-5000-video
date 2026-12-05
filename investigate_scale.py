"""Scale investigation (2026-12-02, user: proportion is wrong).

CURRENT design (timeline_engine._build_dynamic_scale, mode chunked):
  greedy chunks by span ratio <= 10, then MERGE chunks whose LONGEST
  span < 30y into the next chunk; per-chunk scale = 300/longest;
  width = clamp(round(span*scale), 30, 300).
The merge can push a chunk's ratio far above 10, so short segments
are then STRETCHED to 30px (their natural width is ~1.4px) — the
proportion error the user spotted (1y blank reads as ~21y).

NEW design (to be implemented):
  greedy chunks by ratio <= 10, NO merge; scale = 300/longest;
  width = round(span*scale) — must land in [30,300] naturally.
  Ticks: one ladder interval per chunk, smallest in
  {1,2,5,10,20,50,100,200,500,1000,2000} with lv*scale >= widest
  label + 8px; ticks at GLOBAL multiples of lv (not chunk-anchored).

Pure config math — no Engine init. Prints the full evidence.
"""
import json
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from PIL import Image, ImageDraw  # noqa: E402
import timeline_engine as te  # noqa: E402  (module import only)

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
segs = [s for s in cfg["segments"] if s["end"] - s["start"] > 0]
spans = [(s["start"], s["end"], s["end"] - s["start"]) for s in segs]
print(f"segments: {len(spans)} (positive span), "
      f"span range {min(s for _, _, s in spans)}.."
      f"{max(s for _, _, s in spans)}y")

LADDER = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000)

# widest axis label (F_AXIS 28px): measure the real thing
_img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
_d = ImageDraw.Draw(_img)


def label_w(y):
    return _d.textlength(te._fmt_year_label(y), font=te.F_AXIS)


print(f"widest axis label overall: "
      f"{max(label_w(y) for y in range(-2600, 1913) if y != 0):.1f}px "
      f"(e.g. {te._fmt_year_label(-2600)!r} "
      f"{label_w(-2600):.1f}px)")


def greedy_chunks(items):
    """items: [(idx, span)] -> chunks, ratio <= 10, NO merge."""
    chunks = []
    cur = [items[0]]
    cur_min = cur_max = items[0][1]
    for it in items[1:]:
        sp = it[1]
        nmin, nmax = min(cur_min, sp), max(cur_max, sp)
        if nmax / nmin <= 10:
            cur.append(it)
            cur_min, cur_max = nmin, nmax
        else:
            chunks.append(cur)
            cur = [it]
            cur_min = cur_max = sp
    chunks.append(cur)
    return chunks


def merge_small(chunks):
    """CURRENT behaviour: merge chunks whose LONGEST span < 30."""
    def _longest(c):
        return max(sp for _, sp in c)
    merged = []
    i = 0
    while i < len(chunks):
        cur = chunks[i]
        while _longest(cur) < 30 and i + 1 < len(chunks):
            i += 1
            cur = cur + chunks[i]
        merged.append(cur)
        i += 1
    return merged


items = [(i, sp) for i, (_, _, sp) in enumerate(spans)]
base_chunks = greedy_chunks(items)

# ---------------- CURRENT design ----------------
print("\n================ CURRENT design (greedy + merge + clamp) "
      "================")
cur_chunks = merge_small(base_chunks)
total = 0
stretched = []
ratio_bad = []
for ci, c in enumerate(cur_chunks):
    cspans = [sp for _, sp in c]
    mx, mn = max(cspans), min(cspans)
    ratio = mx / mn
    scale = 300 / mx
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    widths = []
    for (idx, sp) in c:
        nat = sp * scale
        w = int(round(max(30, min(300, nat))))
        widths.append(w)
        total += w
        if nat < 30 - 1e-9:
            stretched.append((spans[idx][0], spans[idx][1], sp,
                              nat, w, nat and w / nat))
        if nat > 300 + 1e-9:
            stretched.append((spans[idx][0], spans[idx][1], sp,
                              nat, w, nat and w / nat))
    flag = "  <-- RATIO > 10 (merge broke it)" if ratio > 10 else ""
    if ratio > 10:
        ratio_bad.append((ci, y0, y1, ratio))
    print(f"  chunk#{ci} {y0}..{y1}: spans {cspans} ratio {ratio:.1f} "
          f"scale {scale:.3f} px/y widths {widths}{flag}")
print(f"  TOTAL width: {total}px, chunks: {len(cur_chunks)}")
print(f"\n  chunks with ratio > 10: {len(ratio_bad)}")
for (ci, y0, y1, r) in ratio_bad:
    print(f"    chunk#{ci} {y0}..{y1} ratio {r:.1f}")
print(f"\n  segments STRETCHED/SQUEEZED by clamping: {len(stretched)}")
for (a, b, sp, nat, w, f) in stretched:
    print(f"    {a}..{b} span {sp}y natural {nat:.1f}px -> {w}px "
          f"(x{f:.1f})")

# current ticks: per-chunk iv + k, check global alignment
print("\n  CURRENT ticks (per chunk: iv, k, labelled interval, "
      "labelled years):")
for ci, c in enumerate(cur_chunks):
    cspans = [sp for _, sp in c]
    mx = max(cspans)
    scale = 300 / mx
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    iv = next((t for t in LADDER if t * scale >= 80), LADDER[-1])
    first = -((-y0) // iv) * iv
    tys = [y for y in range(first, y1 + 1, iv)
           if y != 0 and y not in (-770, -256)]
    if not tys:
        print(f"    chunk#{ci} {y0}..{y1}: NO ticks")
        continue
    maxw = max(label_w(y) for y in tys)
    k = max(1, math.ceil((maxw + 8) / (iv * scale))) if iv * scale > 0 \
        else 1
    labelled = tys[::k]
    liv = k * iv
    aligned = all(y % liv == 0 for y in labelled)
    print(f"    chunk#{ci} {y0}..{y1}: iv {iv}y ({iv * scale:.0f}px) "
          f"k {k} labelled every {liv}y "
          f"({'IN ladder' if liv in LADDER else 'NOT in ladder'}) "
          f"globally-aligned={aligned} years {labelled}")

# ---------------- NEW design ----------------
print("\n================ NEW design (greedy ratio<=10, NO merge, "
      "no clamp) ================")
new_chunks = base_chunks
total = 0
bad = []
extremes = []
for ci, c in enumerate(new_chunks):
    cspans = [sp for _, sp in c]
    mx, mn = max(cspans), min(cspans)
    scale = 300 / mx
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    widths = []
    for (idx, sp) in c:
        w = int(round(sp * scale))
        widths.append(w)
        total += w
        if w < 30 or w > 300:
            bad.append((spans[idx][0], spans[idx][1], sp, w))
        if sp <= 4 and w >= 200:
            extremes.append((spans[idx][0], spans[idx][1], sp, w))
    print(f"  chunk#{ci} {y0}..{y1}: n={len(c)} spans {cspans} "
          f"ratio {mx / mn:.1f} scale {scale:.3f} px/y widths {widths}")
print(f"  TOTAL width: {total}px, chunks: {len(new_chunks)}")
print(f"  widths OUT of [30,300]: {len(bad)} {bad}")
print(f"  tiny spans (< =4y) drawn >= 200px: {len(extremes)}")
for (a, b, sp, w) in extremes:
    print(f"    {a}..{b} span {sp}y -> {w}px")

# the -207..-206 gap under the new design
for ci, c in enumerate(new_chunks):
    for (idx, sp) in c:
        if spans[idx][0] == -207:
            mx = max(s for _, s in c)
            print(f"\n  GAP -207..-206: chunk#{ci} "
                  f"{spans[c[0][0]][0]}..{spans[c[-1][0]][1]}, "
                  f"scale {300 / mx:.3f} px/y, width "
                  f"{int(round(sp * 300 / mx))}px "
                  f"(chunk spans {[s for _, s in c]})")

# new ticks: ladder lv, global multiples
print("\n  NEW ticks (lv = smallest ladder with lv*scale >= "
      "widest+8, ticks at multiples of lv):")
all_labelled = []
for ci, c in enumerate(new_chunks):
    mx = max(sp for _, sp in c)
    scale = 300 / mx
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    maxw = max(label_w(y) for y in range(y0, y1 + 1) if y != 0)
    lv = next((t for t in LADDER if t * scale >= maxw + 8), LADDER[-1])
    first = -((-y0) // lv) * lv
    tys = [y for y in range(first, y1 + 1, lv)
           if y != 0 and y not in (-770, -256)]
    all_labelled.extend(tys)
    print(f"    chunk#{ci} {y0}..{y1}: lv {lv}y "
          f"({lv * scale:.0f}px) ticks {tys}")
print(f"  total labelled ticks: {len(all_labelled)}, "
      f"unique: {len(set(all_labelled))} "
      f"(dupes at boundaries: "
      f"{len(all_labelled) - len(set(all_labelled))})")
# cross-chunk consistency: adjacent lv values
lvs = []
for c in new_chunks:
    mx = max(sp for _, sp in c)
    scale = 300 / mx
    y0 = spans[c[0][0]][0]
    y1 = spans[c[-1][0]][1]
    maxw = max(label_w(y) for y in range(y0, y1 + 1) if y != 0)
    lvs.append(next((t for t in LADDER if t * scale >= maxw + 8),
                    LADDER[-1]))
print(f"  lv sequence across chunks: {lvs}")
print("  adjacent lv ratios (larger/smaller): "
      f"{[max(a, b) / min(a, b) for a, b in zip(lvs, lvs[1:])]}")
