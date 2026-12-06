"""Measure ruler-panel geometry for seg-4 middle Qi panel.

Replicates draw_ruler_panel's column math exactly (20px rows for
3/4-col tiers, 24px for 2-col; per-column widest row + 16px gap).
Prints, for 齐国/燕国/西周: row count, tier, block width/left/right
under each candidate geometry, and the free ink gap between the Yan
(left) block and the Western Zhou (right) block.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("NOTO_FONT_DIR", "")
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))

def _font_path(name):
    d = os.environ.get("NOTO_FONT_DIR", "")
    if d:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return f"/usr/share/fonts/opentype/noto/{name}"

def font(name, size):
    return ImageFont.truetype(_font_path(f"NotoSansCJK-{name}.ttc"),
                              size, index=2)

F_HEAD = font("Bold", 36)
F_SM = font("Bold", 24)

img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

rulers = json.load(open(os.path.join(BASE, "full_rulers.json")))["rulers"]

def rows_for(state):
    entry = rulers[state]
    rows = []
    for r in entry["rulers"]:
        for p in str(r["reign"]).split(","):
            rows.append(f"{r['name']} {p.strip()}")
    return rows

def layout(state, ncols, row_size=20):
    rows = rows_for(state)
    n = len(rows)
    row_f = font("Bold", row_size)
    nrows = (n + ncols - 1) // ncols
    cols = [rows[i * nrows:(i + 1) * nrows] for i in range(ncols)]
    widths = [max(d.textlength(r, font=row_f) for r in c) for c in cols]
    total = sum(widths) + (ncols - 1) * 16
    content_h = 36 + 14 + nrows * 36
    header = state + "历代君主"
    hw = d.textlength(header, font=F_HEAD)
    return dict(n=n, ncols=ncols, nrows=nrows, widths=widths,
                total=total, content_h=content_h, header_w=hw)

for state in ["齐国", "燕国", "西周"]:
    rows = rows_for(state)
    print(f"== {state}: {len(rows)} rows ==")
    for ncols in ([2, 3, 4] if len(rows) > 15 else [1, 2]):
        L = layout(state, ncols)
        print(f"   {ncols} cols: total_w={L['total']} content_h={L['content_h']} "
              f"col_widths={L['widths']} header_w={L['header_w']:.0f}")

# Yan left panel (x0=40, right_edge=890): block left = min(40, 890-total)
yan = layout("燕国", 4)
yan_left = min(40, 890 - yan["total"])
yan_right = yan_left + yan["total"]
print(f"\nYan 4-col left: block {yan_left}..{yan_right} (w {yan['total']})")

# Western Zhou right panel (x0=1450, right_edge=1912), 2 cols at 24px
zhou_rows = rows_for("西周")
n = len(zhou_rows)
half = (n + 1) // 2
col1, col2 = zhou_rows[:half], zhou_rows[half:]
for fnt_size in (24, 20):
    fnt = font("Bold", fnt_size)
    w1 = max(d.textlength(r, font=fnt) for r in col1)
    w2 = max(d.textlength(r, font=fnt) for r in col2)
    c2 = 1450 + 24 + max(max(w1, w2), 174) + 16
    shift2 = max(0, c2 + w2 - 1912)
    col1_x = max(1450 + 24 - shift2, 1360)
    col2_x = col1_x + (c2 - (1450 + 24))
    print(f"Zhou 2-col @{fnt_size}px: col1_x={col1_x} col2_x={col2_x} "
          f"block {col1_x}..{col2_x + w2} (w1={w1} w2={w2})")
    break  # 24px fits (trial geometry); only print the 24px case

# Qi middle candidates: gap between Yan block end and Zhou block start
zhou_left = 1474  # from the 24px calc above (verify from printout)
gap_lo, gap_hi = yan_right, zhou_left
print(f"\nFree ink gap: {gap_lo}..{gap_hi} = {gap_hi - gap_lo}px")
for ncols in (3, 4):
    qi = layout("齐国", ncols)
    # centred in the gap:
    cx = (gap_lo + gap_hi) / 2
    left_c = int(cx - qi["total"] / 2)
    print(f"Qi {ncols}-col centred in gap: block {left_c}..{left_c + qi['total']} "
          f"(w {qi['total']}, slack L {left_c - gap_lo}px / R {gap_hi - (left_c + qi['total'])}px, "
          f"h {qi['content_h']} y 200..{200 + qi['content_h']})")
    # right-aligned to gap_hi:
    left_r = gap_hi - qi["total"]
    print(f"Qi {ncols}-col right-aligned to {gap_hi}: block {left_r}..{gap_hi} "
          f"(slack L {left_r - gap_lo}px)")
