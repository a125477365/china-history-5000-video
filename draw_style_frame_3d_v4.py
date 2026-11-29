#!/usr/bin/env python3
"""3D style frame v1 for the China 5000-year history video (Three Kingdoms).

Direction (user 2026-11-28 21:14): the chalkboard is dropped. Use a 3D map
(AI-generated 3D terrain, like the Korean War video's Asia 3D map) and an
animated 3D timeline.

Method:
- Base: AI 3D terrain map of China (media-generation-3d-map-china-base-0-...webp,
  1920x1280), cropped to 1920x1080.
- Territories: code-drawn from china_provinces.json (same WEI/SHU/WU + SPLITS
  data as the chalkboard renderer, Sichuan clip corrected to "ge" in v15).
  A homography (lon/lat -> pixels) is fitted from 5 geographic control points
  located on the AI map with visual grounding, so the territories land on the
  terrain. Colours are semi-transparent so the 3D terrain shows through.
- Timeline: a 3D extruded band floating at the bottom (top face = the coloured
  bands, front face = a darker side showing thickness, drop shadow beneath),
  with a 3D playhead cone at 220 and year labels.
- This is a STYLE frame: the territories are approximately aligned (the
  control points are hand-located); the production renderer will refine the
  fit. The look (terrain + translucent territories + 3D timeline) is what
  the user is judging here.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
AI_MAP = os.path.join(BASE, "media-generation-3d-map-china-base-0-9614e6c5-fde4-4fc6-937b-01513b3eee68.webp")
DATA = os.path.join(BASE, "china_provinces.json")

W, H = 1920, 1080
CROP_TOP = 100  # crop the 1920x1280 AI map to 1920x1080 (y 100..1180)

# ---------- homography: lon/lat -> pixels on the cropped frame ----------
# Control points: (lon, lat, x, y) on the CROPPED 1920x1080 frame.
# Pixel positions were located on the AI map with visual grounding (0-1000
# range converted to 1920x1280, then minus CROP_TOP for the crop).
CTRL = [
    (121.0, 23.5, 1617, 916),   # Taiwan island centre
    (122.7, 37.4, 1496, 372),   # Shandong peninsula tip
    (121.5, 31.2, 1521, 595),   # Yangtze mouth / Shanghai
    (121.8, 38.8, 1452, 320),   # Liaodong peninsula tip
    (73.5, 38.5, 4, 386),       # westernmost edge (Pamir)
]
# The 7-point fit (with two northern points) was worse (residuals to 89px):
# the AI map is geographically approximate, so extra points fight the fit.
# The 5-point fit is good (+-9px) in the Three Kingdoms latitudes.

def solve_homography(pts):
    """Least-squares homography from (lon, lat) to (x, y)."""
    A, b = [], []
    for lon, lat, x, y in pts:
        A.append([lon, lat, 1, 0, 0, 0, -x * lon, -x * lat])
        b.append(x)
        A.append([0, 0, 0, lon, lat, 1, -y * lon, -y * lat])
        b.append(y)
    h, *_ = np.linalg.lstsq(np.array(A, dtype=float), np.array(b, dtype=float), rcond=None)
    return np.append(h, 1.0).reshape(3, 3)

H_MAT = solve_homography(CTRL)

def proj(lon, lat):
    v = H_MAT @ np.array([lon, lat, 1.0])
    return (float(v[0] / v[2]), float(v[1] / v[2]))

# check the fit: report the residual at each control point
for lon, lat, x, y in CTRL:
    px, py = proj(lon, lat)
    print(f"ctrl ({lon},{lat}) -> ({px:.0f},{py:.0f}) want ({x},{y}) err ({px-x:+.0f},{py-y:+.0f})")

# ---------- fonts (Noto Sans CJK Bold, SC index 2) ----------
def font(name, size):
    p = f"/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc"
    return ImageFont.truetype(p, size, index=2)

F_TITLE = font("Bold", 64)
F_CARD = font("Bold", 34)
F_LABEL = font("Bold", 92)
F_BAND = font("Bold", 30)
F_AXIS = font("Bold", 28)

# ---------- load base map ----------
base = Image.open(AI_MAP).convert("RGB")
base = base.crop((0, CROP_TOP, W, CROP_TOP + H))
img = base.copy()
d = ImageDraw.Draw(img, "RGBA")

# ---------- territory data (same as the chalkboard renderer v15) ----------
with open(DATA, encoding="utf-8") as f:
    feats = {ft["properties"].get("name"): ft["geometry"]
              for ft in json.load(f)["features"]}

def polys(geom):
    """Exterior rings only (a Polygon's coordinates[0], a MultiPolygon's
    each polygon's coordinates[0])."""
    if geom is None:
        return []
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [poly[0] for poly in geom["coordinates"]]

WEI = ["北京市", "天津市", "河北省", "山西省", "辽宁省", "吉林省", "黑龙江省",
       "山东省", "河南省", "陕西省", "甘肃省", "宁夏回族自治区", "内蒙古自治区"]
SHU = ["重庆市", "云南省"]
WU = ["江苏省", "浙江省", "安徽省", "福建省", "江西省", "湖南省", "广东省",
      "广西壮族自治区", "海南省"]
CLIPPED = {"湖北省", "安徽省", "江苏省", "贵州省", "四川省", "陕西省"}
# (province, kingdom, axis, value, keep) - axis 0=lon, 1=lat
SPLITS = [
    ("湖北省", "魏", 1, 31.5, "ge"), ("湖北省", "吴", 1, 31.5, "le"),
    ("安徽省", "魏", 1, 31.5, "ge"), ("安徽省", "吴", 1, 31.5, "le"),
    ("江苏省", "魏", 1, 33.3, "ge"), ("江苏省", "吴", 1, 33.3, "le"),
    ("贵州省", "蜀", 0, 108.5, "le"), ("贵州省", "吴", 0, 108.5, "ge"),
    ("四川省", "蜀", 0, 103.8, "ge"),   # v15 fix: the basin (lon>=103.8) is Shu
    ("陕西省", "蜀", 1, 33.3, "le"), ("陕西省", "魏", 1, 33.3, "ge"),
]
WEI = [p for p in WEI if p not in CLIPPED] + ["陕西省"]
SHU = [p for p in SHU if p not in CLIPPED]
WU = [p for p in WU if p not in CLIPPED]

def clip_halfplane(poly, axis, value, keep):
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

# kingdom -> list of projected polygons
KINGDOMS = {"魏": [], "蜀": [], "吴": []}
for name in WEI:
    for poly in polys(feats[name]):
        # Wei's northern frontier is the Great Wall (~lat 42): the steppe
        # north of it (Inner Mongolia north, Jilin north, Heilongjiang) was
        # not Wei. Clip so the blue cannot run to the top of the map / sea.
        p = clip_halfplane(poly, 1, 42.0, "le")
        if len(p) >= 3:
            KINGDOMS["魏"].append([proj(lon, lat) for lon, lat in p])
for name in SHU:
    for poly in polys(feats[name]):
        KINGDOMS["蜀"].append([proj(lon, lat) for lon, lat in poly])
for name in WU:
    for poly in polys(feats[name]):
        KINGDOMS["吴"].append([proj(lon, lat) for lon, lat in poly])
for name, kingdom, axis, value, keep in SPLITS:
    for poly in polys(feats[name]):
        p = clip_halfplane(poly, axis, value, keep)
        if len(p) >= 3:
            KINGDOMS[kingdom].append([proj(lon, lat) for lon, lat in p])

COLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70)}
ALPHA = 150  # translucent so the 3D terrain shows through

# draw territories (fill first, then boundaries, so boundaries sit on top)
for k, plist in KINGDOMS.items():
    for pp in plist:
        d.polygon(pp, fill=COLORS[k] + (ALPHA,))
# kingdom outlines ONLY (no province lines inside a kingdom - the user
# removed province lines on the chalkboard for readability, same here):
# build a mask per kingdom, outline = dilate(mask) - mask.
from PIL import ImageFilter as _IF
for k, plist in KINGDOMS.items():
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for pp in plist:
        md.polygon(pp, fill=255)
    dil = mask.filter(_IF.MaxFilter(9))
    band = Image.new("L", (W, H), 0)
    bp = np.asarray(dil, dtype=np.int16) - np.asarray(mask, dtype=np.int16)
    band = Image.fromarray(np.clip(bp, 0, 255).astype(np.uint8))
    white = Image.new("RGBA", (W, H), (255, 255, 255, 235))
    img.paste(white, (0, 0), band)
d = ImageDraw.Draw(img, "RGBA")

# state labels (white with a dark outline for readability on terrain)
def label_at(lon, lat, text):
    x, y = proj(lon, lat)
    f = F_LABEL
    tw = d.textlength(text, font=f)
    th = 92
    for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2)]:
        d.text((x - tw / 2 + dx, y - th / 2 + dy), text, font=f, fill=(0, 0, 0, 160))
    d.text((x - tw / 2, y - th / 2), text, font=f, fill=(255, 255, 255, 255))

label_at(112.5, 37.5, "魏")
label_at(104.5, 30.0, "蜀")
label_at(113.5, 27.5, "吴")

# ---------- title + event card ----------
# title top-left, event card top-right (on the dark sky/sea, clear of the map)
d.text((60, 36), "三国时期中国地图", font=F_TITLE, fill=(255, 255, 255, 255))
d.line([(60, 118), (60 + d.textlength("三国时期中国地图", font=F_TITLE) + 40, 118)],
       fill=(255, 255, 255, 220), width=5)
CARD = (1560, 150, 1880, 262)
d.rounded_rectangle(CARD, radius=10, outline=(255, 255, 255, 230), width=4)
d.text((1592, 168), "公元220年", font=F_CARD, fill=(255, 255, 255, 255))
d.text((1592, 210), "曹丕建立魏", font=F_CARD, fill=(255, 255, 255, 255))

# ---------- 3D timeline (floating at the bottom) ----------
# Geometry: the strip spans the full width; bands use the same slices as the
# chalkboard version (equal heights, staggered starts 220/221/229, ends
# 263/265/280). The 3D comes from: a drop shadow, a front face (darker side,
# offset down = thickness), and a 3D playhead cone at 220.
TX0, TX1 = 60, 1860
TY0, TY1 = 880, 980          # top face of the band
DEPTH = 16                    # thickness of the 3D band (front face height)
SPLIT, S221, S229 = 420, 438, 579
Y263, Y265, Y280 = 1180, 1215, 1480
TCOLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70),
           "东汉": (184, 147, 46), "西晋": (212, 160, 23)}

def shade(rgb, f):
    return tuple(max(0, min(255, int(c * f))) for c in rgb)

# drop shadow under the whole band
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.rectangle([TX0 + 8, TY0 + DEPTH + 10, TX1 + 8, TY1 + DEPTH + 10], fill=(0, 0, 0, 140))
shadow = shadow.filter(ImageFilter.GaussianBlur(8))
img = Image.alpha_composite(img.convert("RGBA"), shadow)
d = ImageDraw.Draw(img, "RGBA")

def slice_bands_3d(x0, x1, states):
    """Draw one time slice on the top face, and its darker front face."""
    n = len(states)
    ys = [TY0 + round(i * (TY1 - TY0) / n) for i in range(n + 1)]
    for i, s in enumerate(states):
        d.rectangle([x0, ys[i], x1, ys[i + 1]], fill=TCOLORS[s] + (255,))
        d.rectangle([x0, ys[i + 1], x1, ys[i + 1] + DEPTH], fill=shade(TCOLORS[s], 0.55) + (255,))
    # the front face's bottom edge
    d.line([(x0, ys[-1] + DEPTH), (x1, ys[-1] + DEPTH)], fill=(255, 255, 255, 120), width=2)

slice_bands_3d(TX0, SPLIT, ["东汉"])
slice_bands_3d(SPLIT, S221, ["魏", "东汉"])
slice_bands_3d(S221, S229, ["魏", "蜀", "东汉"])
slice_bands_3d(S229, Y263, ["魏", "蜀", "吴"])
slice_bands_3d(Y263, Y265, ["魏", "吴"])
slice_bands_3d(Y265, Y280, ["西晋", "吴"])
slice_bands_3d(Y280, TX1, ["西晋"])

# band outlines (top face) - crisp white, like the 3D map's clean look
d.rectangle([TX0, TY0, TX1, TY1], outline=(255, 255, 255, 230), width=4)
# band labels (white, inside the bands)
def band_text(cx, y, s, f=F_BAND):
    tw = d.textlength(s, font=f)
    d.text((cx - tw / 2, y), s, font=f, fill=(255, 255, 255, 255))

band_text((TX0 + SPLIT) / 2, TY0 + 32, "东汉", font("Bold", 44))
band_text(800, TY0 + 6, "魏 220-265")
band_text(790, TY0 + 38, "蜀 221-263")
band_text(1330, TY0 + 58, "吴 229-280")
band_text(1680, TY0 + 32, "西晋 265-316", font("Bold", 40))

# 3D playhead: a cone (triangle with a highlight + shadow) at 220, sitting
# on top of the band and pointing down at it
PX = SPLIT
d.polygon([(PX, TY0 - 52), (PX - 26, TY0 - 8), (PX + 26, TY0 - 8)], fill=(255, 255, 255, 255))
d.polygon([(PX, TY0 - 52), (PX - 26, TY0 - 8), (PX, TY0 - 8)], fill=(255, 255, 255, 255))
d.polygon([(PX, TY0 - 52), (PX, TY0 - 8), (PX + 26, TY0 - 8)], fill=(200, 200, 200, 255))
# axis line under the band
d.line([(TX0, TY1 + DEPTH + 28), (TX1, TY1 + DEPTH + 28)], fill=(255, 255, 255, 220), width=4)
for x, label in [(TX0, "公元前2000年"), (SPLIT, "公元220年"),
                 (Y280, "公元280年"), (1680, "公元1000年"), (TX1, "公元2000年")]:
    d.line([(x, TY1 + DEPTH + 18), (x, TY1 + DEPTH + 38)], fill=(255, 255, 255, 220), width=4)
    tw = d.textlength(label, font=F_AXIS)
    lx = min(max(x - tw / 2, 0), W - tw)
    d.text((lx, TY1 + DEPTH + 44), label, font=F_AXIS, fill=(255, 255, 255, 255))

img.convert("RGB").save(os.path.join(BASE, "style-frame-3d-v4.png"))
print("saved style-frame-3d-v4.png", img.size)
