#!/usr/bin/env python3
"""Extract real chalk textures from the AI v2 frame for the v11 hybrid style frame.

v2 is the chalk-feel reference: its fills are built from real chalk strokes,
its board has real eraser wipes. We crop clean patches of each material and
save them as texture assets; the code renderer then uses them (geometry stays
code-exact, texture becomes real AI chalk).

Candidate patches (v2 is 1920x1080; coordinates estimated from viewing it):
- board: right side, clear of map/card/timeline
- blue/green/red: the map's Wei/Shu/Wu fills AND the timeline bands
- tan: the Donghan / Western Jin bands
A labelled contact sheet is saved so we can SEE which patches are clean.
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(BASE, "media-generation-style-frame-02-0-2e35b075-df5f-477a-96a9-edcb5258b5ed.webp")
OUT = os.path.join(BASE, "textures")
os.makedirs(OUT, exist_ok=True)

v2 = Image.open(V2).convert("RGB")
print("v2 size:", v2.size)

# (name, box) - box = (left, upper, right, lower)
CANDIDATES = [
    ("board_right", (1400, 400, 1920, 900)),
    ("board_left", (0, 250, 300, 900)),
    ("board_top_left", (0, 0, 320, 160)),
    ("blue_map", (950, 300, 1250, 480)),
    ("blue_band", (700, 1000, 1300, 1022)),
    ("green_map", (650, 600, 900, 800)),
    ("green_band", (700, 1048, 1300, 1070)),
    ("red_map", (950, 600, 1200, 850)),
    ("red_band", (700, 1099, 1300, 1121)),
    ("tan_donghan", (30, 1050, 400, 1120)),
    ("tan_xijin", (1700, 1050, 1900, 1120)),
]

patches = {}
for name, box in CANDIDATES:
    p = v2.crop(box)
    p.save(os.path.join(OUT, f"cand_{name}.png"))
    # mean colour, to check the patch is the expected material
    px = list(p.resize((20, 20)).getdata())
    mean = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
    patches[name] = p
    print(f"{name}: box={box} size={p.size} mean_rgb={mean}")

# contact sheet: all candidates stacked, labelled, scaled to fit 1000px wide
font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 28, index=2)
sheet_w = 1000
rows = []
total_h = 0
for name, box in CANDIDATES:
    p = patches[name]
    scale = sheet_w / p.width
    h = max(40, int(p.height * scale))
    rows.append((name, p.resize((sheet_w, h)), h + 36))
    total_h += h + 36
sheet = Image.new("RGB", (sheet_w, total_h), (20, 20, 20))
d = ImageDraw.Draw(sheet)
y = 0
for name, p, h in rows:
    d.text((8, y + 4), name, font=font, fill=(255, 255, 255))
    sheet.paste(p, (0, y + 36))
    y += h
sheet.save(os.path.join(OUT, "contact_sheet.png"))
print("saved contact_sheet.png", sheet.size)
