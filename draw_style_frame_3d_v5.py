#!/usr/bin/env python3
"""3D style frame v5 for the China 5000-year history video (Three Kingdoms).

User corrections (2026-11-28 21:30) on the v4 oblique frame:
1. Map: zoom out smaller, lay it FLAT (top-down, not tilted), show ALL of
   China, and fix the boundaries (they were too straight / schematic).
2. Timeline: Shu must NOT intersect Wei and Wu. The equal-height stacking
   made Shu's appearance shrink Wei (looked like Shu occupied Wei) and
   Shu's fall expand Wei+Wu (looked like they destroyed Shu together).

Fixes in v5:
- Base: a NEW AI 3D terrain map, top-down flat overhead view
  (media-generation-3d-map-china-topdown-0-...webp, 2048x1152), scaled to
  fit the top ~740px of the frame so all of China is visible with margins.
  Flat = no perspective distortion, so lon/lat maps to pixels with a plain
  AFFINE transform (fitted from 8 control points located on the map).
- Boundaries: shapely builds the kingdoms from province polygons, split by
  polylines that follow the real features instead of straight lat/lon lines:
  the Yangtze (Wei/Wu border), the Great Wall (Wei's northern border),
  the Qinling (Wei/Shu border), the Wuling mountains (Shu/Wu border).
  Taiwan is left uncoloured (it belonged to no Three Kingdoms state).
- Timeline: FIXED LANES (swimlanes). Three lanes, one per region
  (North / Southwest / Southeast), constant height, never resized.
  A lane only changes COLOUR when its region changes hands, so Shu's
  founding/fall touches only the Southwest lane - Wei and Wu never shrink
  or expand. Lanes: North = Han->Wei->Jin; Southwest = Han->Shu->Wei->Jin;
  Southeast = Han->Wu->Jin.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import split, unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
AI_MAP = os.path.join(BASE, "media-generation-3d-map-china-topdown-0-f9f2e8ce-3dec-45fc-835e-87eb8a887f48.webp")
DATA = os.path.join(BASE, "china_provinces.json")

W, H = 1920, 1080
MAP_H = 740                     # map occupies the top 740px
MAP_AREA_W = 1920

# ---------- place the AI map (2048x1152) into the top MAP_H px ----------
ai = Image.open(AI_MAP).convert("RGB")
AW, AH = ai.size
SCALE = min(MAP_AREA_W / AW, MAP_H / AH)
MW, MH = int(round(AW * SCALE)), int(round(AH * SCALE))
MAP_X0 = (W - MW) // 2
MAP_Y0 = 0
ai_small = ai.resize((MW, MH), Image.LANCZOS)
print(f"AI map {AW}x{AH} -> {MW}x{MH} at ({MAP_X0},{MAP_Y0}), scale {SCALE:.3f}")

# ---------- affine fit: lon/lat -> frame pixel ----------
# Control points located on the AI map with visual grounding (0-1000 range).
# (lon, lat, nx, ny) with nx,ny in 0-1000 on the AI map.
CTRL_NORM = [
    (121.0, 23.5, 725, 840),    # Taiwan centre
    (109.5, 19.0, 549, 968),    # Hainan centre
    (122.7, 37.4, 734, 459),    # Shandong tip
    (121.5, 31.2, 713, 638),    # Yangtze mouth / Shanghai
    (121.8, 38.8, 695, 412),    # Liaodong tip
    (122.5, 53.5, 706, 14),     # northernmost tip (Mohe)
    (73.5, 38.5, 57, 332),      # westernmost edge (Pamir)
    (135.0, 48.4, 853, 140),    # easternmost tip
]
CTRL = []
for lon, lat, nx, ny in CTRL_NORM:
    ax = nx / 1000.0 * AW
    ay = ny / 1000.0 * AH
    fx = MAP_X0 + ax * SCALE
    fy = MAP_Y0 + ay * SCALE
    CTRL.append((lon, lat, fx, fy))

def fit_affine(pts):
    A, bx, by = [], [], []
    for lon, lat, x, y in pts:
        A.append([lon, lat, 1]); bx.append(x); by.append(y)
    A = np.array(A, dtype=float)
    cx, *_ = np.linalg.lstsq(A, np.array(bx, dtype=float), rcond=None)
    cy, *_ = np.linalg.lstsq(A, np.array(by, dtype=float), rcond=None)
    return cx, cy

CX, CY = fit_affine(CTRL)
for lon, lat, x, y in CTRL:
    px = CX[0] * lon + CX[1] * lat + CX[2]
    py = CY[0] * lon + CY[1] * lat + CY[2]
    print(f"ctrl ({lon},{lat}) -> ({px:.0f},{py:.0f}) want ({x:.0f},{y:.0f}) err ({px-x:+.0f},{py-y:+.0f})")

def proj(lon, lat):
    return (CX[0] * lon + CX[1] * lat + CX[2],
            CY[0] * lon + CY[1] * lat + CY[2])

# ---------- fonts ----------
def font(name, size):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc",
                              size, index=2)
F_TITLE = font("Bold", 60)
F_CARD = font("Bold", 32)
F_LABEL = font("Bold", 84)
F_BAND = font("Bold", 30)
F_AXIS = font("Bold", 28)

# ---------- boundary polylines (lon, lat), following real features ----------
YANGTZE = [(109.5, 30.8), (111.3, 30.7), (112.2, 30.4), (113.0, 30.5),
           (114.3, 30.6), (115.0, 30.4), (116.0, 29.7), (117.0, 30.5),
           (117.8, 31.0), (118.8, 32.0), (119.4, 32.4), (120.3, 32.0),
           (121.5, 31.2)]
GREAT_WALL = [(119.8, 40.0), (118.0, 40.3), (116.5, 40.5), (114.5, 40.8),
              (112.5, 40.6), (110.5, 40.3), (108.5, 39.8), (106.5, 39.2),
              (104.5, 38.8), (102.5, 38.5), (100.5, 39.0), (98.0, 39.5),
              (95.0, 39.0)]
QINLING = [(103.0, 33.8), (105.0, 33.8), (107.0, 33.5),
           (109.0, 33.2), (111.0, 32.8), (112.0, 32.5)]
WULING = [(110.0, 30.8), (110.5, 29.5), (109.5, 28.5),
          (109.0, 27.5), (108.5, 26.5), (108.0, 25.5)]

def extend_line(coords, dist=60.0):
    pts = [tuple(map(float, p)) for p in coords]
    x0, y0 = pts[0]; x1, y1 = pts[1]
    dx, dy = x0 - x1, y0 - y1
    L = math.hypot(dx, dy) or 1.0
    pts[0] = (x0 + dx / L * dist, y0 + dy / L * dist)
    x0, y0 = pts[-1]; x1, y1 = pts[-2]
    dx, dy = x0 - x1, y0 - y1
    L = math.hypot(dx, dy) or 1.0
    pts[-1] = (x0 + dx / L * dist, y0 + dy / L * dist)
    return pts

def split_piece(geom, line_coords, test_point):
    """Split geom by the line; return the piece containing test_point."""
    line = LineString(extend_line(line_coords))
    try:
        parts = split(geom, line)
    except Exception as e:
        print("  split failed:", e)
        return None
    pt = Point(test_point)
    geoms = list(parts.geoms) if hasattr(parts, "geoms") else [parts]
    for g in geoms:
        if g.contains(pt) or g.intersects(pt):
            return g
    # fall back: the largest piece
    geoms = [g for g in geoms if not g.is_empty]
    return max(geoms, key=lambda g: g.area) if geoms else None

from shapely import make_valid

def clean(geom):
    """Fix an invalid geometry (split artefacts) and keep only polygons."""
    if geom is None or geom.is_empty:
        return None
    try:
        g = make_valid(geom)
    except Exception:
        g = geom
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
        if not parts:
            return None
        return unary_union(parts)
    return g if g.geom_type in ("Polygon", "MultiPolygon") else None

def clip_lon(geom, value, keep):
    """Keep the part of geom with lon <= value ('le') or >= value ('ge')."""
    minx, miny, maxx, maxy = geom.bounds
    pad = 5.0
    if keep == "le":
        box = Polygon([(minx - pad, miny - pad), (value, miny - pad),
                       (value, maxy + pad), (minx - pad, maxy + pad)])
    else:
        box = Polygon([(value, miny - pad), (maxx + pad, miny - pad),
                       (maxx + pad, maxy + pad), (value, maxy + pad)])
    return geom.intersection(box)

# ---------- load provinces as shapely geometries ----------
with open(DATA, encoding="utf-8") as f:
    feats = {ft["properties"].get("name"): ft["geometry"]
              for ft in json.load(f)["features"]}

def to_shapely(geom):
    if geom is None:
        return None
    if geom["type"] == "Polygon":
        return Polygon(geom["coordinates"][0])
    return MultiPolygon([Polygon(p[0]) for p in geom["coordinates"]])

PROV = {}
for name, g in feats.items():
    s = to_shapely(g)
    if s is not None and not s.is_empty:
        PROV[name] = s

def add_whole(out, names):
    for n in names:
        if n in PROV:
            out.append(PROV[n])

WEI, SHU, WU = [], [], []
# whole provinces
add_whole(WEI, ["北京市", "天津市", "河北省", "山西省", "山东省", "河南省",
                "甘肃省", "宁夏回族自治区"])
add_whole(SHU, ["云南省", "重庆市"])
add_whole(WU, ["浙江省", "福建省", "江西省", "湖南省", "广东省",
               "广西壮族自治区", "海南省"])
# split provinces (test points are known towns inside the wanted side)
# --- Wei / Wu split by the Yangtze ---
for prov, wei_pt, wu_pt in [
        ("湖北省", (112.1, 32.0), (112.2, 30.3)),   # Xiangyang / Jiangling
        ("安徽省", (117.3, 31.9), (118.4, 31.3)),   # Hefei / Wuhu
        ("江苏省", (117.2, 34.2), (120.6, 31.3))]:  # Xuzhou / Suzhou
    g = PROV[prov]
    w = split_piece(g, YANGTZE, wei_pt)
    u = split_piece(g, YANGTZE, wu_pt)
    if w is not None:
        WEI.append(w)
    if u is not None:
        WU.append(u)
    print(f"{prov}: Wei piece {w.area if w else 0:.1f}, Wu piece {u.area if u else 0:.1f}")
# --- Wei / Shu split by the Qinling (Shaanxi) ---
g = PROV["陕西省"]
w = split_piece(g, QINLING, (108.9, 34.3))   # Xi'an (north)
s = split_piece(g, QINLING, (107.0, 33.1))   # Hanzhong (south)
if w is not None:
    WEI.append(w)
if s is not None:
    SHU.append(s)
print(f"陕西省: Wei {w.area if w else 0:.1f}, Shu {s.area if s else 0:.1f}")
# --- Shu / Wu split by the Wuling (Guizhou) ---
g = PROV["贵州省"]
s = split_piece(g, WULING, (106.7, 26.6))    # Guiyang (west)
u = split_piece(g, WULING, (109.2, 27.7))    # Tongren (east)
if s is not None:
    SHU.append(s)
if u is not None:
    WU.append(u)
print(f"贵州省: Shu {s.area if s else 0:.1f}, Wu {u.area if u else 0:.1f}")
# --- Sichuan: the basin (lon>=103.8) is Shu; the western highlands are not ---
g = clip_lon(PROV["四川省"], 103.8, "ge")
if g is not None and not g.is_empty:
    SHU.append(g)
# --- northern frontier: clip Wei's northern provinces to south of the Wall ---
# (Liaoning, Inner Mongolia, Jilin south of the wall only; Heilongjiang excluded)
for prov, test_pt in [("辽宁省", (123.4, 41.8)), ("内蒙古自治区", (108.0, 39.0))]:
    g = PROV[prov]
    piece = split_piece(g, GREAT_WALL, test_pt)
    piece = clean(piece)
    if piece is not None and piece.area < 40:  # south-of-wall strip only
        WEI.append(piece)
        print(f"{prov}: south-of-wall piece {piece.area:.1f}")
    else:
        print(f"{prov}: Great Wall split bad (area {piece.area if piece else 0:.1f}), skipped")

KINGDOMS = {"魏": unary_union([clean(g) for g in WEI if clean(g) is not None]),
            "蜀": unary_union([clean(g) for g in SHU if clean(g) is not None]),
            "吴": unary_union([clean(g) for g in WU if clean(g) is not None])}

# --- hard northern frontier: no part of Wei may lie north of the Great Wall ---
# Build a polygon covering everything south of the Wall polyline, then
# intersect Wei with it. (Per-province splits left northern Liaoning in.)
_wall = extend_line(GREAT_WALL, 80.0)
south_poly = Polygon(_wall + [(60.0, 15.0), (140.0, 15.0)])
KINGDOMS["魏"] = KINGDOMS["魏"].intersection(south_poly)

def drop_small(geom, min_area=0.5):
    """Drop tiny island fragments (South China Sea islets) from a kingdom."""
    if geom.is_empty:
        return geom
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    keep = [p for p in polys if p.area >= min_area]
    return unary_union(keep) if keep else geom

KINGDOMS = {k: drop_small(g) for k, g in KINGDOMS.items()}
for k, g in KINGDOMS.items():
    print(k, "type", g.geom_type, "area", round(g.area, 1))

# ---------- compose the frame ----------
img = Image.new("RGB", (W, H), (12, 12, 12))
img.paste(ai_small, (MAP_X0, MAP_Y0))
img = img.convert("RGBA")
d = ImageDraw.Draw(img, "RGBA")

COLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70)}
ALPHA = 150

def geom_to_pixel_polys(geom):
    """Shapely geometry -> list of pixel polygons (exterior rings)."""
    out = []
    if geom is None or geom.is_empty:
        return out
    if geom.geom_type == "GeometryCollection":
        for part in geom.geoms:
            out.extend(geom_to_pixel_polys(part))
        return out
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    for p in polys:
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        ring = list(p.exterior.coords)
        out.append([proj(lon, lat) for lon, lat in ring])
    return out

# fills
for k, g in KINGDOMS.items():
    for pp in geom_to_pixel_polys(g):
        d.polygon(pp, fill=COLORS[k] + (ALPHA,))
# outlines: kingdom outer boundary only (mask dilate - mask), no province lines
for k, g in KINGDOMS.items():
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for pp in geom_to_pixel_polys(g):
        md.polygon(pp, fill=255)
    dil = mask.filter(ImageFilter.MaxFilter(9))
    bp = np.asarray(dil, dtype=np.int16) - np.asarray(mask, dtype=np.int16)
    band = Image.fromarray(np.clip(bp, 0, 255).astype(np.uint8))
    white = Image.new("RGBA", (W, H), (255, 255, 255, 235))
    img.paste(white, (0, 0), band)
d = ImageDraw.Draw(img, "RGBA")

def label_at(lon, lat, text):
    x, y = proj(lon, lat)
    f = F_LABEL
    tw = d.textlength(text, font=f)
    for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2)]:
        d.text((x - tw / 2 + dx, y - 42 + dy), text, font=f, fill=(0, 0, 0, 170))
    d.text((x - tw / 2, y - 42), text, font=f, fill=(255, 255, 255, 255))

label_at(114.5, 37.0, "魏")
label_at(104.5, 30.0, "蜀")
label_at(113.5, 27.5, "吴")

# ---------- title + event card (in the dark margins, clear of the map) ----------
d.text((60, 30), "三国时期中国地图", font=F_TITLE, fill=(255, 255, 255, 255))
d.line([(60, 108), (60 + d.textlength("三国时期中国地图", font=F_TITLE) + 40, 108)],
       fill=(255, 255, 255, 220), width=5)
CARD = (1560, 60, 1880, 172)
d.rounded_rectangle(CARD, radius=10, outline=(255, 255, 255, 230), width=4)
d.text((1592, 78), "公元220年", font=F_CARD, fill=(255, 255, 255, 255))
d.text((1592, 120), "曹丕建立魏", font=F_CARD, fill=(255, 255, 255, 255))

# ---------- 3D timeline, FIXED LANES (swimlanes) ----------
# Three lanes, one per region, constant height. A lane only changes COLOUR
# when its region changes hands - no lane ever shrinks or expands.
TX0, TX1 = 60, 1860
TY0, TY1 = 830, 950
DEPTH = 16
SPLIT, S221, S229 = 420, 438, 579
Y263, Y265, Y280 = 1180, 1215, 1480
TCOLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70),
           "东汉": (184, 147, 46), "西晋": (212, 160, 23)}
LANE_H = (TY1 - TY0) // 3
LANES = [
    # (lane index, [(x0, x1, state), ...])  North / Southwest / Southeast
    (0, [(TX0, SPLIT, "东汉"), (SPLIT, Y265, "魏"), (Y265, TX1, "西晋")]),
    (1, [(TX0, S221, "东汉"), (S221, Y263, "蜀"), (Y263, Y265, "魏"), (Y265, TX1, "西晋")]),
    (2, [(TX0, S229, "东汉"), (S229, Y280, "吴"), (Y280, TX1, "西晋")]),
]

def shade(rgb, f):
    return tuple(max(0, min(255, int(c * f))) for c in rgb)

# drop shadow under the whole band
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.rectangle([TX0 + 8, TY0 + DEPTH + 10, TX1 + 8, TY1 + DEPTH + 10], fill=(0, 0, 0, 140))
shadow = shadow.filter(ImageFilter.GaussianBlur(8))
img = Image.alpha_composite(img, shadow)
d = ImageDraw.Draw(img, "RGBA")

for lane, segs in LANES:
    y0 = TY0 + lane * LANE_H
    y1 = y0 + LANE_H
    for x0, x1, s in segs:
        d.rectangle([x0, y0, x1, y1], fill=TCOLORS[s] + (255,))
# front face (thickness): one darker strip under the whole band
d.rectangle([TX0, TY1, TX1, TY1 + DEPTH], fill=(60, 50, 20, 255))
d.line([(TX0, TY1 + DEPTH), (TX1, TY1 + DEPTH)], fill=(255, 255, 255, 120), width=2)
# lane separators (thin, so the three lanes read as one band)
for lane in (1, 2):
    y = TY0 + lane * LANE_H
    d.line([(TX0, y), (TX1, y)], fill=(255, 255, 255, 160), width=2)
# band outline
d.rectangle([TX0, TY0, TX1, TY1], outline=(255, 255, 255, 230), width=4)

def lane_text(cx, lane, s, f=F_BAND):
    y0 = TY0 + lane * LANE_H
    tw = d.textlength(s, font=f)
    th = 30
    d.text((cx - tw / 2, y0 + (LANE_H - th) // 2), s, font=f, fill=(255, 255, 255, 255))

lane_text((TX0 + SPLIT) / 2, 0, "东汉", font("Bold", 40))
lane_text(820, 0, "魏 220-265")
lane_text(1690, 0, "西晋 265-316", font("Bold", 36))
lane_text(800, 1, "蜀 221-263")
lane_text(1330, 2, "吴 229-280")

# 3D playhead cone at 220
PX = SPLIT
d.polygon([(PX, TY0 - 52), (PX - 26, TY0 - 8), (PX + 26, TY0 - 8)], fill=(255, 255, 255, 255))
d.polygon([(PX, TY0 - 52), (PX, TY0 - 8), (PX + 26, TY0 - 8)], fill=(200, 200, 200, 255))
# axis line + year labels
d.line([(TX0, TY1 + DEPTH + 28), (TX1, TY1 + DEPTH + 28)], fill=(255, 255, 255, 220), width=4)
for x, label in [(TX0, "公元前2000年"), (SPLIT, "公元220年"),
                 (Y280, "公元280年"), (1680, "公元1000年"), (TX1, "公元2000年")]:
    d.line([(x, TY1 + DEPTH + 18), (x, TY1 + DEPTH + 38)], fill=(255, 255, 255, 220), width=4)
    tw = d.textlength(label, font=F_AXIS)
    lx = min(max(x - tw / 2, 0), W - tw)
    d.text((lx, TY1 + DEPTH + 44), label, font=F_AXIS, fill=(255, 255, 255, 255))

img.convert("RGB").save(os.path.join(BASE, "style-frame-3d-v6.png"))
print("saved style-frame-3d-v6.png", img.size)
