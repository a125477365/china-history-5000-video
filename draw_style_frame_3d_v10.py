#!/usr/bin/env python3
"""3D style frame v7 for the China 5000-year history video (Three Kingdoms).

User corrections (2026-11-28 21:57) on the v6 frame:
1. Remove the horizontal lines on the timeline.
2. Move the triangle (playhead) BELOW, pointing UP at the bottom-most
   timeline axis line.
3. Move the title "三国时期中国地图" to the bottom-right, above the
   timeline, with NO underline.
4. The event text ("公元220年 曹丕建立魏") needs NO box around it; in the
   video its position moves around the screen (dynamic), so the whole
   video feels alive.
5. The territories are STILL not quite right.

Fix for 5 (the important one): the AI base map's geography is approximate,
so no lon/lat boundary can ever align with its rivers/mountains (the
affine fit already had +-23px residuals). v7 switches to a REAL,
geographically accurate base map: the Natural Earth 1:50m shaded-relief
raster (public domain, WGS84 equirectangular). lon/lat maps to pixels by
a plain linear formula - no fit, no error - so the Yangtze, the Great
Wall, the Qinling and the Wuling borders land exactly on the real rivers
and mountains. The territories are the same shapely kingdoms as v6
(Yangtze / Great Wall / Qinling / Wuling splits, Taiwan uncoloured,
Wei clipped south of the Wall, tiny islets dropped).
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import split, unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
NE_MAP = os.path.join(BASE, "ne_fullframe_base.png")  # 2670x1500, lon 60-149, lat 55-5
DATA = os.path.join(BASE, "china_provinces.json")

W, H = 1920, 1080
MAP_H = H  # the map fills the WHOLE frame (correction 2, v9)
# --- Natural Earth crop bounds (lon/lat) and size ---
CLON0, CLON1 = 60.0, 149.0
CLAT_TOP, CLAT_BOT = 55.0, 5.0
CW, CH = 2670, 1500

ne = Image.open(NE_MAP).convert("RGB")
# boost the relief a little so the terrain reads as 3D, not washed out
ne = ImageEnhance.Color(ne).enhance(1.45)
ne = ImageEnhance.Contrast(ne).enhance(1.20)
SCALE = W / CW  # 0.719; fills the frame exactly (2670x1500 is 16:9)
MW, MH = W, H
MAP_X0 = 0
MAP_Y0 = 0
ne_small = ne.resize((MW, MH), Image.LANCZOS)
print(f"NE map {CW}x{CH} -> {MW}x{MH} at ({MAP_X0},{MAP_Y0}), scale {SCALE:.3f}")

def proj(lon, lat):
    """Exact lon/lat -> frame pixel (the raster is georeferenced)."""
    cx = (lon - CLON0) / (CLON1 - CLON0) * CW
    cy = (CLAT_TOP - lat) / (CLAT_TOP - CLAT_BOT) * CH
    return (MAP_X0 + cx * SCALE, MAP_Y0 + cy * SCALE)

def font(name, size):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc",
                              size, index=2)

def serif_font(size):
    return ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", size, index=2)

F_TITLE = font("Bold", 60)
F_CARD = font("Bold", 34)
F_EVENT = serif_font(56)  # event intro text: distinct historical serif, large
F_LABEL = font("Bold", 84)
F_BAND = font("Bold", 30)
F_AXIS = font("Bold", 28)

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
    geoms = [g for g in geoms if not g.is_empty]
    return max(geoms, key=lambda g: g.area) if geoms else None

def clean(geom):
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
    minx, miny, maxx, maxy = geom.bounds
    pad = 5.0
    if keep == "le":
        box = Polygon([(minx - pad, miny - pad), (value, miny - pad),
                       (value, maxy + pad), (minx - pad, maxy + pad)])
    else:
        box = Polygon([(value, miny - pad), (maxx + pad, miny - pad),
                       (maxx + pad, maxy + pad), (value, maxy + pad)])
    return geom.intersection(box)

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
add_whole(WEI, ["北京市", "天津市", "河北省", "山西省", "山东省", "河南省",
                "甘肃省", "宁夏回族自治区"])
add_whole(SHU, ["云南省", "重庆市"])
add_whole(WU, ["浙江省", "福建省", "江西省", "湖南省", "广东省",
               "广西壮族自治区", "海南省"])
for prov, wei_pt, wu_pt in [
        ("湖北省", (112.1, 32.0), (112.2, 30.3)),
        ("安徽省", (117.3, 31.9), (118.4, 31.3)),
        ("江苏省", (117.2, 34.2), (120.6, 31.3))]:
    g = PROV[prov]
    w = split_piece(g, YANGTZE, wei_pt)
    u = split_piece(g, YANGTZE, wu_pt)
    if w is not None:
        WEI.append(w)
    if u is not None:
        WU.append(u)
g = PROV["陕西省"]
w = split_piece(g, QINLING, (108.9, 34.3))
s = split_piece(g, QINLING, (107.0, 33.1))
if w is not None:
    WEI.append(w)
if s is not None:
    SHU.append(s)
g = PROV["贵州省"]
s = split_piece(g, WULING, (106.7, 26.6))
u = split_piece(g, WULING, (109.2, 27.7))
if s is not None:
    SHU.append(s)
if u is not None:
    WU.append(u)
g = clip_lon(PROV["四川省"], 103.8, "ge")
if g is not None and not g.is_empty:
    SHU.append(g)
for prov, test_pt in [("辽宁省", (123.4, 41.8)), ("内蒙古自治区", (108.0, 39.0))]:
    g = PROV[prov]
    piece = clean(split_piece(g, GREAT_WALL, test_pt))
    if piece is not None and piece.area < 40:
        WEI.append(piece)

KINGDOMS = {"魏": unary_union([clean(g) for g in WEI if clean(g) is not None]),
            "蜀": unary_union([clean(g) for g in SHU if clean(g) is not None]),
            "吴": unary_union([clean(g) for g in WU if clean(g) is not None])}
_wall = extend_line(GREAT_WALL, 80.0)
south_poly = Polygon(_wall + [(60.0, 15.0), (140.0, 15.0)])
KINGDOMS["魏"] = KINGDOMS["魏"].intersection(south_poly)

def drop_small(geom, min_area=0.5):
    if geom.is_empty:
        return geom
    if geom.geom_type == "GeometryCollection":
        parts = [p for p in geom.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and p.area >= min_area]
        return unary_union(parts) if parts else geom
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    keep = [p for p in polys if p.area >= min_area]
    return unary_union(keep) if keep else geom

KINGDOMS = {k: drop_small(g) for k, g in KINGDOMS.items()}
for k, g in KINGDOMS.items():
    print(k, "area", round(g.area, 1))

# ---------- compose the frame ----------
img = Image.new("RGB", (W, H), (12, 12, 12))
img.paste(ne_small, (MAP_X0, MAP_Y0))
img = img.convert("RGBA")
d = ImageDraw.Draw(img, "RGBA")

COLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70)}
ALPHA = 150

def geom_to_pixel_polys(geom):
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

for k, g in KINGDOMS.items():
    for pp in geom_to_pixel_polys(g):
        d.polygon(pp, fill=COLORS[k] + (ALPHA,))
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

def text_with_outline(x, y, s, f, fill=(255, 255, 255, 255), oc=(0, 0, 0, 170)):
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1)]:
        d.text((x + dx, y + dy), s, font=f, fill=oc)
    d.text((x, y), s, font=f, fill=fill)

# ---------- event text: NO box. Eye-catching: bright gold, large historical
# serif, centred at the TOP-CENTRE of the frame (user 2026-11-28 22:51).
# In the video its position moves around as needed. ----------
EVENT_GOLD = (255, 179, 0, 255)
for line, y in [("公元220年", 58), ("曹丕建立魏", 128)]:
    tw = d.textlength(line, font=F_EVENT)
    text_with_outline((W - tw) / 2, y, line, F_EVENT, fill=EVENT_GOLD,
                      oc=(0, 0, 0, 200))

# ---------- title: bottom-right, above the timeline, NO underline (correction 3) ----------
title = "三国时期中国地图"
tw = d.textlength(title, font=F_TITLE)
text_with_outline(1860 - tw, 745, title, F_TITLE)

# ---------- 3D timeline, FIXED LANES, NO horizontal lines (correction 1) ----------
# No lane separators, no band outline, no white line under the front face.
# The lanes are told apart by colour alone; the 3D read comes from the
# darker front face + the drop shadow.
TX0, TX1 = 60, 1860
TY0, TY1 = 830, 950
DEPTH = 16
SPLIT, S221, S229 = 420, 438, 579
Y263, Y265, Y280 = 1180, 1215, 1480
TCOLORS = {"魏": (47, 125, 225), "蜀": (58, 160, 80), "吴": (220, 70, 70),
           "东汉": (184, 147, 46), "西晋": (212, 160, 23)}
LANE_H = (TY1 - TY0) // 3
LANES = [
    (0, [(TX0, SPLIT, "东汉"), (SPLIT, Y265, "魏"), (Y265, TX1, "西晋")]),
    (1, [(TX0, S221, "东汉"), (S221, Y263, "蜀"), (Y263, Y265, "魏"), (Y265, TX1, "西晋")]),
    (2, [(TX0, S229, "东汉"), (S229, Y280, "吴"), (Y280, TX1, "西晋")]),
]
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
# front face (thickness): a darker strip, no outline line
d.rectangle([TX0, TY1, TX1, TY1 + DEPTH], fill=(60, 50, 20, 255))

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

# axis line (bottom-most timeline line) + ticks + year labels
AXIS_Y = TY1 + DEPTH + 28
d.line([(TX0, AXIS_Y), (TX1, AXIS_Y)], fill=(255, 255, 255, 220), width=4)
for x, label in [(TX0, "公元前2000年"), (SPLIT, "公元220年"),
                 (Y280, "公元280年"), (1680, "公元1000年"), (TX1, "公元2000年")]:
    d.line([(x, AXIS_Y - 10), (x, AXIS_Y + 10)], fill=(255, 255, 255, 220), width=4)
    tw = d.textlength(label, font=F_AXIS)
    lx = min(max(x - tw / 2, 0), W - tw)
    text_with_outline(lx, AXIS_Y + 42, label, F_AXIS)

# ---------- playhead: BELOW the axis line, pointing UP at it (correction 2) ----------
# 3D cone, tip touching the axis line, body clear of the year labels below.
# Plus a white vertical line from the triangle up to the timeline band
# (correction 1, v9): it marks the playhead position on the timeline.
PX = SPLIT
d.line([(PX, TY0), (PX, AXIS_Y)], fill=(255, 255, 255, 235), width=4)
d.polygon([(PX, AXIS_Y), (PX - 26, AXIS_Y + 34), (PX + 26, AXIS_Y + 34)],
          fill=(255, 255, 255, 255))
d.polygon([(PX, AXIS_Y), (PX, AXIS_Y + 34), (PX + 26, AXIS_Y + 34)],
          fill=(200, 200, 200, 255))

img.convert("RGB").save(os.path.join(BASE, "style-frame-3d-v10.png"))
print("saved style-frame-3d-v10.png", img.size)
