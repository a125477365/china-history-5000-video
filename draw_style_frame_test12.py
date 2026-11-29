#!/usr/bin/env python3
"""Code-drawn style frame for the 5000-year China history video (Three Kingdoms example).

Why code, not AI generation: three AI attempts (v1-v3/v4) kept failing on precise
geometry - band heights, staggered end dates, triangle/split alignment, and Shu's
western extent. PIL gives exact control, and this is the same renderer the real
video frames will use.

Chalk rendering (v10): v9 tried building the fills purely from chalk strokes
and overshot - the map came out patchy and unfinished, and the board wipes
were too bold. v10 goes back to solid fills, but with a DENSE chalk-stroke
texture on top (3000 thick streaks), broken hand-drawn dash outlines, soft
(blurred) eraser wipes, and thickened hand-jittered lettering.
Reference for the feel: the AI v2 frame (media-generation-style-frame-02-...webp).

Data: province polygons from DataV 100000_full.json (china_provinces.json).
Territories are province-level approximations + latitude/longitude cuts, per the
researched descriptions (see STYLE-PLAN.md). Production frames must use a
historical-atlas dataset at jun (county) level instead.
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
BG = (30, 31, 30)
WHITE = (245, 245, 240)

# ---------- fonts (Noto Serif CJK - brush-like strokes read as chalk
# handwriting; SC face is TTC index 2, verified with fontTools) ----------
def font(name, size):
    for p in (f"/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc",):
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=2)
    raise FileNotFoundError(name)

F_TITLE = font("Bold", 76)
F_CARD = font("Bold", 34)
F_AXIS = font("Regular", 30)

# ---------- geo ----------
geo = json.load(open(os.path.join(BASE, "china_provinces.json")))
feats = {f["properties"].get("name", ""): f["geometry"] for f in geo["features"]}

# kingdom membership (whole provinces) + clips
WEI = ["北京市", "天津市", "河北省", "山西省", "山东省", "河南省",
       "陕西省", "甘肃省", "宁夏回族自治区", "辽宁省"]
SHU = ["重庆市", "四川省", "云南省", "贵州省"]
WU = ["浙江省", "福建省", "江西省", "湖南省", "广东省", "广西壮族自治区", "海南省"]
# split provinces: (name, kingdom, axis, value, keep) axis 0=lon 1=lat, keep 'le'/'ge'
SPLITS = [
    ("湖北省", "魏", 1, 31.5, "ge"), ("湖北省", "吴", 1, 31.5, "le"),
    ("安徽省", "魏", 1, 31.5, "ge"), ("安徽省", "吴", 1, 31.5, "le"),
    ("江苏省", "魏", 1, 33.3, "ge"), ("江苏省", "吴", 1, 33.3, "le"),
    ("贵州省", "蜀", 0, 108.5, "le"), ("贵州省", "吴", 0, 108.5, "ge"),
    ("四川省", "蜀", 0, 103.8, "le"),
    ("陕西省", "蜀", 1, 33.3, "le"), ("陕西省", "魏", 1, 33.3, "ge"),
]
# provinces clipped for a kingdom are removed from the whole-province list
CLIPPED = {"湖北省", "安徽省", "江苏省", "贵州省", "四川省", "陕西省"}
WEI = [p for p in WEI if p not in CLIPPED] + ["陕西省"]  # 陕西 handled by splits
SHU = [p for p in SHU if p not in CLIPPED]
WU = [p for p in WU if p not in CLIPPED]

COLORS = {"魏": (43, 120, 177),   # v2-sampled dusty blue
          "蜀": (78, 123, 62),    # v2-sampled dusty green
          "吴": (148, 58, 56),    # v2-sampled dusty red
          "东汉": (190, 155, 113), # v2-sampled dusty tan
          "西晋": (198, 158, 115)}

def polys(geom):
    """Yield polygons (list of (lon, lat)) from a GeoJSON geometry."""
    if geom["type"] == "Polygon":
        yield geom["coordinates"][0]
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            yield poly[0]

def clip_halfplane(poly, axis, value, keep):
    """Sutherland-Hodgman clip to lon/lat <= or >= value."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        av, bv = a[axis], b[axis]
        ain = (av <= value) if keep == "le" else (av >= value)
        bin_ = (bv <= value) if keep == "le" else (bv >= value)
        if ain:
            out.append(a)
        if ain != bin_:
            t = (value - av) / (bv - av)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out

# ---------- projection ----------
MAP_X0, MAP_Y0, MAP_W, MAP_H = 240, 135, 1440, 660
LON0, LON1, LAT0, LAT1 = 73.0, 136.0, 18.0, 54.0
SCALE = min(MAP_W / ((LON1 - LON0) * math.cos(math.radians(35.0))),
            MAP_H / (LAT1 - LAT0))
PW = (LON1 - LON0) * math.cos(math.radians(35.0)) * SCALE
PH = (LAT1 - LAT0) * SCALE
OX = MAP_X0 + (MAP_W - PW) / 2
OY = MAP_Y0 + (MAP_H - PH) / 2

def proj(lon, lat):
    return (OX + (lon - LON0) * math.cos(math.radians(35.0)) * SCALE,
            OY + (LAT1 - lat) * SCALE)

# ---------- canvas ----------
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img, "RGBA")

# blackboard: strong but SOFT eraser wipes + erased patches, under everything
# (v9's wipes were too sharp/prominent - these are blurred into clouds)
sm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(sm)
random.seed(3)
for _ in range(60):
    cx = random.randint(200, 1720)
    cy = random.randint(150, 950)
    rx = random.randint(250, 650)
    ry = random.randint(80, 240)
    a0 = random.randint(0, 360)
    a1 = a0 + random.randint(40, 150)
    # some wipes slightly green-grey, like a used board
    g = random.choice([(130, 130, 125), (125, 135, 120), (135, 132, 125)])
    sd.arc([cx - rx, cy - ry, cx + rx, cy + ry], a0, a1,
           fill=g + (random.randint(35, 75),), width=random.randint(80, 200))
for _ in range(8):
    cx = random.randint(200, 1720)
    cy = random.randint(150, 950)
    rx = random.randint(150, 380)
    ry = random.randint(60, 160)
    sd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
               fill=(120, 120, 115, random.randint(25, 45)))
sm = sm.filter(ImageFilter.GaussianBlur(30))
img = Image.alpha_composite(img.convert("RGBA"), sm).convert("RGB")
d = ImageDraw.Draw(img, "RGBA")

# mask of every coloured region (for the chalk-stroke texture pass)
mask = Image.new("L", (W, H), 0)
md = ImageDraw.Draw(mask)

def chalk_line(pts, width=5, alpha=220, seed=0, gap_prob=0.05):
    """A chalk line: the polyline resampled into ~10px steps, drawn segment by
    segment with jitter and occasional gaps - like a chalk stick moving along."""
    rng = random.Random(seed)
    res = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, int(dist / 10))
        for i in range(1, steps + 1):
            t = i / steps
            res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for i in range(len(res) - 1):
        if rng.random() < gap_prob:
            continue
        x1, y1 = res[i]
        x2, y2 = res[i + 1]
        jx = rng.uniform(-1.5, 1.5)
        jy = rng.uniform(-1.5, 1.5)
        al = max(60, int(alpha * rng.uniform(0.7, 1.0)))
        d.line([(x1 + jx, y1 + jy), (x2 + jx, y2 + jy)],
               fill=WHITE + (al,), width=width)

def _draw_chars(x, y, s, f, fill, rng):
    """Draw a string char by char with tiny position jitter (hand lettering)."""
    for c in s:
        d.text((x + rng.uniform(-0.5, 0.5), y + rng.uniform(-1.2, 1.2)),
               c, font=f, fill=fill)
        x += d.textlength(c, font=f)
    return x

def text_center(cx, y, s, f, fill=WHITE):
    rng = random.Random(sum(ord(c) for c in s))
    total = d.textlength(s, font=f)
    x0 = cx - total / 2
    # two faint offset passes first (thicken the strokes like chalk), then main
    _draw_chars(x0 + 1, y + 1, s, f, fill + (110,), rng)
    _draw_chars(x0 - 1, y + 1, s, f, fill + (60,), rng)
    _draw_chars(x0, y, s, f, fill, rng)

def text_centered(cx, cy, s, f, fill=WHITE):
    rng = random.Random(sum(ord(c) for c in s))
    bb = d.textbbox((0, 0), s, font=f)
    x0 = cx - (bb[0] + bb[2]) / 2
    y0 = cy - (bb[1] + bb[3]) / 2
    _draw_chars(x0 + 1, y0 + 1, s, f, fill + (110,), rng)
    _draw_chars(x0 - 1, y0 + 1, s, f, fill + (60,), rng)
    _draw_chars(x0, y0, s, f, fill, rng)

# title
text_center(W // 2, 36, "三国时期中国地图", F_TITLE)
tw = d.textlength("三国时期中国地图", font=F_TITLE)
chalk_line([(W // 2 - tw / 2 - 20, 132), (W // 2 + tw / 2 + 20, 132)],
           width=5, alpha=220, seed=5)

# event card, top right (chalk border + chalk text)
chalk_line([(1560, 150), (1880, 150)], width=5, alpha=220, seed=6)
chalk_line([(1880, 150), (1880, 262)], width=5, alpha=220, seed=7)
chalk_line([(1880, 262), (1560, 262)], width=5, alpha=220, seed=8)
chalk_line([(1560, 262), (1560, 150)], width=5, alpha=220, seed=9)
text_center(1720, 164, "公元220年", F_CARD)
text_center(1720, 208, "曹丕建立魏", F_CARD)

# ---------- map ----------
def draw_geom(geom, fill, clip=None):
    for poly in polys(geom):
        p = poly
        if clip:
            p = clip_halfplane(p, *clip)
        if len(p) < 3:
            continue
        pp = [proj(lon, lat) for lon, lat in p]
        d.polygon(pp, fill=fill)
        md.polygon(pp, fill=255)

# kingdom fills (built from chalk strokes)
for name in WEI:
    draw_geom(feats[name], COLORS["魏"])
for name in SHU:
    draw_geom(feats[name], COLORS["蜀"])
for name in WU:
    draw_geom(feats[name], COLORS["吴"])
for name, kingdom, axis, value, keep in SPLITS:
    draw_geom(feats[name], COLORS[kingdom], clip=(axis, value, keep))

# erase everything north of the northern frontier (Great Wall / Liaodong line)
WALL = [(92, 42.0), (94, 41.2), (96, 40.5), (99, 39.8), (102, 39.2),
        (105, 39.5), (107, 41.0), (109.5, 41.5), (111, 41.2), (113, 40.5),
        (115, 40.8), (117.5, 41.2), (119.5, 41.3), (121, 41.5),
        (122.5, 41.8), (124, 41.5)]
north = [proj(lon, lat) for lon, lat in WALL]
north += [(OX + PW, OY - 10), (OX - 10, OY - 10)]
d.polygon(north, fill=BG)

# province outlines (chalk dashes) + thick outer border (edges used once)
edges = {}
all_polys = []
for name, geom in feats.items():
    if not name:
        continue
    for poly in polys(geom):
        pp = [proj(lon, lat) for lon, lat in poly]
        all_polys.append(pp)
        for i in range(len(pp)):
            a, b = pp[i], pp[(i + 1) % len(pp)]
            key = (tuple(round(c, 1) for c in a), tuple(round(c, 1) for c in b))
            key = tuple(sorted(key))
            edges[key] = edges.get(key, 0) + 1
for i, pp in enumerate(all_polys):
    chalk_line(pp + [pp[0]], width=4, alpha=130, seed=100 + i)
for (a, b), n in edges.items():
    if n == 1:
        chalk_line([a, b], width=7, alpha=230, seed=1)

# highlight glow around Wei: redraw Wei's edges wide, low alpha
# (split provinces use the same clips as their fills, so Wu's parts don't glow)
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
glow_polys = []
for name in WEI:
    for poly in polys(feats[name]):
        glow_polys.append(poly)
for name, kingdom, axis, value, keep in SPLITS:
    if kingdom != "魏":
        continue
    for poly in polys(feats[name]):
        glow_polys.append(clip_halfplane(poly, axis, value, keep))
for poly in glow_polys:
    if len(poly) < 3:
        continue
    pp = [proj(lon, lat) for lon, lat in poly]
    gd.line(pp + [pp[0]], fill=(255, 255, 255, 60), width=10)
img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
d = ImageDraw.Draw(img, "RGBA")

# map labels (only the state names), centred on their anchor points
F_MAP = font("Bold", 84)
text_centered(*proj(112.5, 37.5), "魏", F_MAP)
text_centered(*proj(104.5, 30.0), "蜀", F_MAP)
text_centered(*proj(113.5, 27.5), "吴", F_MAP)

# ---------- timeline (schematic: 220-280 stretched for readability) ----------
# Heights are EQUAL (user 2026-11-28 20:09): the strip is divided evenly
# among the states present at that time - area shares are NOT used.
# No white vertical lines at all; segments are defined by colour changes only.
TX0, TX1, TY0, TY1 = 40, 1880, 825, 925
SPLIT = 420            # x of 220 CE: 东汉 ends, 魏 begins
S221 = 438             # 蜀 begins (221)
S229 = 579             # 吴 begins (229)
Y263 = 1180            # 蜀 ends
Y265 = 1215            # 魏 ends, 西晋 begins
Y280 = 1480            # 吴 ends, 西晋 goes full height

def slice_bands(x0, x1, states):
    """Draw one time slice: the strip divided equally among `states`."""
    n = len(states)
    ys = [TY0 + round(i * (TY1 - TY0) / n) for i in range(n + 1)]
    for i, s in enumerate(states):
        d.rectangle([x0, ys[i], x1, ys[i + 1]], fill=COLORS[s])
        md.rectangle([x0, ys[i], x1, ys[i + 1]], fill=255)

# not-yet-founded slots keep the previous (东汉) colour: the south had not
# split off yet, so the strip stays full-height until each state is founded
slice_bands(TX0, SPLIT, ["东汉"])                       # 东汉 alone
slice_bands(SPLIT, S221, ["魏", "东汉"])                # 220-221
slice_bands(S221, S229, ["魏", "蜀", "东汉"])           # 221-229
slice_bands(S229, Y263, ["魏", "蜀", "吴"])             # 229-263
slice_bands(Y263, Y265, ["魏", "吴"])                   # 263-265
slice_bands(Y265, Y280, ["西晋", "吴"])                 # 265-280
slice_bands(Y280, TX1, ["西晋"])                        # 280-

# band labels (white, inside the bands; all bands now fit a readable label)
text_centered((TX0 + SPLIT) / 2, (TY0 + TY1) / 2, "东汉", font("Bold", 44))
text_center(800, TY0 + 4, "魏 220-265", font("Bold", 24))
text_center(790, TY0 + 38, "蜀 221-263", font("Bold", 24))
text_center(1330, TY0 + 58, "吴 229-280", font("Bold", 34))
text_centered(1680, (TY0 + TY1) / 2, "西晋 265-316", font("Bold", 40))

# wavy chalk lines along the strip's top/bottom and the band boundaries
# (boundaries step where the state count changes: 2 rows -> 875, 3 rows ->
# 858/892; no vertical lines anywhere)
def wavy_line(y, x0, x1, seed):
    rng = random.Random(seed)
    pts = []
    x = x0
    while x < x1:
        pts.append((x, y + rng.uniform(-1.5, 1.5)))
        x += 30
    pts.append((x1, y + rng.uniform(-1.5, 1.5)))
    chalk_line(pts, width=4, alpha=200, seed=seed)
wavy_line(TY0, TX0, TX1, 11)
wavy_line(TY1, TX0, TX1, 12)
wavy_line(875, SPLIT, S221, 13)
wavy_line(875, Y263, Y280, 14)
wavy_line(858, S221, Y263, 15)
wavy_line(892, S221, Y263, 16)

# axis: triangle tip + 220 tick + split all on x=SPLIT (chalk lines)
chalk_line([(SPLIT, 933), (SPLIT - 24, 963)], width=5, alpha=230, seed=17)
chalk_line([(SPLIT - 24, 963), (SPLIT + 24, 963)], width=5, alpha=230, seed=18)
chalk_line([(SPLIT + 24, 963), (SPLIT, 933)], width=5, alpha=230, seed=19)
d.polygon([(SPLIT, 933), (SPLIT - 24, 963), (SPLIT + 24, 963)], fill=WHITE)
chalk_line([(TX0, 975), (TX1, 975)], width=5, alpha=230, seed=20)
for x, label in [(TX0, "公元前2000年"), (SPLIT, "公元220年"),
                 (Y280, "公元280年"), (1680, "公元1000年"),
                 (TX1, "公元2000年")]:
    chalk_line([(x, 965), (x, 985)], width=5, alpha=230, seed=21)
    tw = d.textlength(label, font=F_AXIS)
    lx = min(max(x - tw / 2, 0), W - tw)
    rng = random.Random(sum(ord(c) for c in label))
    _draw_chars(lx + 1, 993, label, F_AXIS, WHITE + (110,), rng)
    _draw_chars(lx - 1, 993, label, F_AXIS, WHITE + (60,), rng)
    _draw_chars(lx, 992, label, F_AXIS, WHITE, rng)

# ---------- chalk finish ----------
# 1) chalk-stroke texture inside every coloured region: dense, thick,
#    mostly-horizontal streaks (white to lighten, black to carve gaps),
#    confined to the region mask - this is what makes a solid fill read as
#    chalk instead of a flat digital colour (v9's stroke-only fills were
#    too sparse and left the map looking unfinished)
strokes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(strokes)
random.seed(21)
for _ in range(1200):
    x = random.randint(0, W - 1)
    y = random.randint(0, H - 1)
    ln = random.randint(200, 500)
    wdt = random.randint(3, 8)
    y2 = y + int(ln * math.tan(math.radians(random.uniform(-4, 4))))
    if random.random() < 0.55:
        col = (255, 255, 255, random.randint(30, 75))
    else:
        col = (30, 31, 30, random.randint(40, 95))
    sd.line([(x, y), (x + ln, y2)], fill=col, width=wdt)
strokes = Image.composite(strokes, Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask)
img = Image.alpha_composite(img.convert("RGBA"), strokes).convert("RGB")
d = ImageDraw.Draw(img, "RGBA")
# 2) fine dust over the whole board
random.seed(7)
dust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dd = ImageDraw.Draw(dust)
for _ in range(8000):
    x, y = random.randint(0, W - 1), random.randint(0, H - 1)
    dd.point((x, y), fill=(255, 255, 255, random.randint(6, 18)))
img = Image.alpha_composite(img.convert("RGBA"), dust).convert("RGB")
d = ImageDraw.Draw(img, "RGBA")
# 3) soften every edge a touch (chalk has no razor-sharp edges)
img = img.filter(ImageFilter.GaussianBlur(0.5))
d = ImageDraw.Draw(img, "RGBA")
# 4) uneven chalk coverage + chalk gaps on every drawn pixel
a = np.asarray(img).astype(np.float32)
drawn = a.max(axis=2) > 60
rng = np.random.default_rng(7)
factor = rng.uniform(0.92, 1.02, size=a.shape[:2])[..., None]
a = np.where(drawn[..., None], a * factor, a)
erase = drawn & (rng.random(a.shape[:2]) < 0.008)
a[erase] = BG
img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
img.save(os.path.join(BASE, "style-frame-12-test.png"))
print("saved style-frame-12-test.png", img.size)
