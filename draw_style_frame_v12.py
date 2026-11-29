#!/usr/bin/env python3
"""Code-drawn style frame for the 5000-year China history video (Three Kingdoms example).

Why code, not AI generation: three AI attempts (v1-v3/v4) kept failing on precise
geometry - band heights, staggered end dates, triangle/split alignment, and Shu's
western extent. PIL gives exact control, and this is the same renderer the real
video frames will use.

Chalk rendering (v11 - HYBRID): the user approved the hybrid - geometry stays
code-exact, but the chalk TEXTURE is now real, sampled from the AI v2 frame
(textures/tex_*.png, found by find_textures.py). Each coloured region is filled
with its solid code colour, then multiplied by the real chalk luminance texture
of that colour (mirror-flip tiled, so no seams), and the board is the real v2
board (tex_board.png, upscaled) instead of a flat colour + synthetic wipes.
The synthetic stroke / dust / numpy passes from v7-v10 are gone - the real
texture carries the chalk variation now. Outlines and text stay code-drawn,
on top of the texture, so they stay bright.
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
    for p in (f"/usr/share/fonts/opentype/noto/NotoSerifCJK-{name}.ttc",):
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

COLORS = {"魏": (47, 125, 225),   # bright blue, highlighted
          "蜀": (58, 128, 64),    # green, dimmed vs 魏
          "吴": (168, 58, 58),    # red, dimmed vs 魏
          "东汉": (184, 147, 46),
          "西晋": (212, 160, 23)}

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

# ---------- canvas: REAL board texture from the AI v2 frame ----------
# tex_board.png (520x500, clean board with real eraser wipes + dust) is
# upscaled to the full canvas. The wipes are large and soft, so the upscale
# is fine.
TEX = os.path.join(BASE, "textures")
board_img = Image.open(os.path.join(TEX, "tex_board.png")).convert("RGB")
board_img = board_img.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
img = board_img.copy()
d = ImageDraw.Draw(img, "RGBA")

def tile_mirror(tex, w, h):
    """Tile a texture with mirror flips (a 2x2 mirrored block), so there are
    no visible seams where tiles meet - the pattern repeats but mirrored."""
    bw, bh = tex.width * 2, tex.height * 2
    block = Image.new(tex.mode, (bw, bh))
    block.paste(tex, (0, 0))
    block.paste(tex.transpose(Image.FLIP_LEFT_RIGHT), (tex.width, 0))
    block.paste(tex.transpose(Image.FLIP_TOP_BOTTOM), (0, tex.height))
    block.paste(tex.transpose(Image.ROTATE_180), (tex.width, tex.height))
    out = Image.new(tex.mode, (w, h))
    for y in range(0, h, bh):
        for x in range(0, w, bw):
            out.paste(block, (x, y))
    return out

# state name -> texture colour (the textures are filed by colour; both
# Han/Jin golds use the same tan chalk)
TEX_COLOR = {"魏": "blue", "蜀": "green", "吴": "red", "东汉": "tan", "西晋": "tan"}

def chalk_factor(color):
    """Real chalk luminance texture for a colour, as a multiply factor.
    Normalised so its mean is 1.0 (the solid colour keeps its hue and mean
    brightness); clipped so no pixel goes too dark or too bright."""
    tex = TEX_COLOR[color]
    lum = Image.open(os.path.join(TEX, f"tex_{tex}_lum.png")).convert("L")
    tiled = tile_mirror(lum, W, H)
    arr = np.asarray(tiled).astype(np.float32)
    f = arr / arr.mean()
    return np.clip(f, 0.65, 1.25)

# per-colour masks (for the texture multiply) + the combined mask
masks = {c: Image.new("L", (W, H), 0) for c in COLORS}
mds = {c: ImageDraw.Draw(masks[c]) for c in COLORS}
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
def draw_geom(geom, color, clip=None):
    for poly in polys(geom):
        p = poly
        if clip:
            p = clip_halfplane(p, *clip)
        if len(p) < 3:
            continue
        pp = [proj(lon, lat) for lon, lat in p]
        d.polygon(pp, fill=COLORS[color])
        md.polygon(pp, fill=255)
        mds[color].polygon(pp, fill=255)

# kingdom fills (built from chalk strokes)
for name in WEI:
    draw_geom(feats[name], "魏")
for name in SHU:
    draw_geom(feats[name], "蜀")
for name in WU:
    draw_geom(feats[name], "吴")
for name, kingdom, axis, value, keep in SPLITS:
    draw_geom(feats[name], kingdom, clip=(axis, value, keep))

# erase everything north of the northern frontier (Great Wall / Liaodong line)
# with the REAL board texture (not a flat colour), and remove the erased
# area from every colour mask so the texture multiply skips it
WALL = [(92, 42.0), (94, 41.2), (96, 40.5), (99, 39.8), (102, 39.2),
        (105, 39.5), (107, 41.0), (109.5, 41.5), (111, 41.2), (113, 40.5),
        (115, 40.8), (117.5, 41.2), (119.5, 41.3), (121, 41.5),
        (122.5, 41.8), (124, 41.5)]
north = [proj(lon, lat) for lon, lat in WALL]
north += [(OX + PW, OY - 10), (OX - 10, OY - 10)]
north_mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(north_mask).polygon(north, fill=255)
img = Image.composite(board_img, img, north_mask)
d = ImageDraw.Draw(img, "RGBA")
for c in COLORS:
    masks[c] = Image.composite(Image.new("L", (W, H), 0), masks[c], north_mask)
    mds[c] = ImageDraw.Draw(masks[c])
mask = Image.composite(Image.new("L", (W, H), 0), mask, north_mask)
md = ImageDraw.Draw(mask)

# ---------- apply the REAL chalk texture ----------
# Each coloured region gets its own real chalk luminance texture as a
# multiply factor (the solid colour keeps its hue; the texture supplies the
# stroke variation and the dark gaps where the board shows through).
# Outlines and text are drawn AFTER this, so they stay bright.
base = np.asarray(img).astype(np.float32)
factor = np.ones((H, W), dtype=np.float32)
for c in COLORS:
    m = np.asarray(masks[c]) > 0
    if not m.any():
        continue
    factor[m] = chalk_factor(c)[m]
img = Image.fromarray(np.clip(base * factor[..., None], 0, 255).astype(np.uint8))
d = ImageDraw.Draw(img, "RGBA")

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
        mds[s].rectangle([x0, ys[i], x1, ys[i + 1]], fill=255)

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

# ---------- finish ----------
# The real textures already carry the chalk variation, so the synthetic
# strokes / dust / numpy passes from v7-v10 are gone. Just soften the edges
# a touch (chalk has no razor-sharp edges) and save.
img = img.filter(ImageFilter.GaussianBlur(0.5))
img.save(os.path.join(BASE, "style-frame-12-code.png"))
print("saved style-frame-12-code.png", img.size)
