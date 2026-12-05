"""Verify the chunked timeline scale (user 2026-12-02, revised plan)
before implementing it in the engine.

Greedy chunking: consecutive segments in a group, within-group
span ratio (max/min) <= 10. A chunk whose LONGEST span is < 30 years
is merged into the next chunk. Each chunk's scale = 300 / (longest
span in chunk). Segment width = clamp(span * scale, 30, 300).

Expected (per the parent's brief): 16 chunks, total strip 9408 px,
-771..-770 = 30px, -770..-403 = 300px.
Tick intervals: per chunk, smallest in {1,2,5,10,20,50,100,200,500,
1000,2000} whose spacing (interval * chunk scale) is >= 80 px.
Expected examples: -2600..-1046 chunk -> 200y / ~108px;
220..263 chunk -> 10y / ~88px.
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

segs = cfg["segments"]
# (start, end, span), skipping zero-span (final hold gets 0)
items = [(s["start"], s["end"], s["end"] - s["start"])
         for s in segs if s["end"] - s["start"] > 0]
print(f"{len(items)} positive-span segments (of {len(segs)} total)")

# --- greedy grouping by span ratio <= 10
chunks = []          # each: list of (start, end, span)
cur = [items[0]]
cur_min = cur_max = items[0][2]
for it in items[1:]:
    s = it[2]
    nmin, nmax = min(cur_min, s), max(cur_max, s)
    if nmax / nmin <= 10:
        cur.append(it); cur_min, cur_max = nmin, nmax
    else:
        chunks.append(cur); cur = [it]; cur_min = cur_max = s
chunks.append(cur)
print(f"greedy chunks: {len(chunks)}")
for i, c in enumerate(chunks):
    spans = [x[2] for x in c]
    print(f"  chunk {i}: {len(c)} segs, years {c[0][0]}..{c[-1][1]}, "
          f"spans min {min(spans)} max {max(spans)}")

# --- merge chunks whose LONGEST span < 30 into the next chunk.
# A chunk keeps absorbing the following chunk while it is still
# short; only the LAST chunk may remain short (no next chunk).
def longest(c):
    return max(x[2] for x in c)

merged = []
i = 0
while i < len(chunks):
    cur = chunks[i]
    while longest(cur) < 30 and i + 1 < len(chunks):
        i += 1
        cur = cur + chunks[i]
    merged.append(cur)
    i += 1
chunks = merged
print(f"after merging short chunks (<30y longest): {len(chunks)} chunks")
for i, c in enumerate(chunks):
    spans = [x[2] for x in c]
    print(f"  chunk {i}: {len(c)} segs, years {c[0][0]}..{c[-1][1]}, "
          f"spans min {min(spans)} max {max(spans)}, "
          f"scale {300.0/max(spans):.4f} px/y")

# --- per-chunk scale and per-segment widths
TICK_SET = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000]
widths = {}   # (start,end) -> width
chunk_info = []
total = 0
for c in chunks:
    mx = longest(c)
    scale = 300.0 / mx
    # tick interval: smallest in set with interval*scale >= 80
    iv = next(i for i in TICK_SET if i * scale >= 80)
    chunk_info.append((c[0][0], c[-1][1], scale, iv, iv * scale))
    for (st, en, sp) in c:
        w = max(30, min(300, sp * scale))
        widths[(st, en)] = w
        total += w
print(f"\nTOTAL strip: {total}px  (expected 9408)")
print(f"chunks: {len(chunks)} (expected 16)")
print(f"-771..-770 = {widths.get((-771, -770))}px (expected 30)")
print(f"-770..-403 = {widths.get((-770, -403))}px (expected 300)")
print("\nchunk tick intervals:")
for (y0, y1, sc, iv, spx) in chunk_info:
    print(f"  {y0}..{y1}: scale {sc:.4f}, tick every {iv}y = {spx:.1f}px")
# check the two examples
for (y0, y1, sc, iv, spx) in chunk_info:
    if y0 <= -2600 and y1 >= -1046:
        print(f"\n-2600..-1046 chunk: interval {iv}y, spacing {spx:.1f}px "
              f"(expected 200y / ~108px)")
    if y0 <= 220 and y1 >= 263:
        print(f"220..263 chunk: interval {iv}y, spacing {spx:.1f}px "
              f"(expected 10y / ~88px)")
# width range check
ws = list(widths.values())
print(f"\nwidth range: min {min(ws)} max {max(ws)} "
      f"(all in [30,300]: {all(30 <= w <= 300 for w in ws)})")
