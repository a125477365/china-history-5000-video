#!/usr/bin/env python3
"""Find the largest CLEAN chalk patch per colour in the AI v2 frame.

A clean patch = mostly the target chalk colour, almost no near-white pixels
(the white province outlines and the big state characters are contamination).
The renderer uses each patch's luminance as the real chalk texture for that
colour, so the patch must be pure chalk strokes, nothing else.

Search: for each colour, scan windows inside the regions where that colour
lives (map fill + timeline band), largest window first; accept the first
window with white fraction < 2% and colour fraction > 70%.
"""
import numpy as np
from PIL import Image
import os

BASE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(BASE, "media-generation-style-frame-02-0-2e35b075-df5f-477a-96a9-edcb5258b5ed.webp")
OUT = os.path.join(BASE, "textures")
os.makedirs(OUT, exist_ok=True)

v2 = Image.open(V2).convert("RGB")
a = np.asarray(v2).astype(np.int16)
R, G, B = a[..., 0], a[..., 1], a[..., 2]

white = (R > 180) & (G > 180) & (B > 180)
masks = {
    "blue":  (B > 90) & (B > R + 15) & (B > G + 5),
    "green": (G > 70) & (G > R + 5) & (G > B + 3),
    "red":   (R > 90) & (R > G + 25) & (R > B + 25),
    "tan":   (R > 90) & (R > B + 25) & (G > 70) & (B < 160),
}
regions = {
    "blue":  [(600, 180, 1300, 560), (500, 990, 1700, 1025)],
    "green": [(600, 560, 950, 850), (500, 1040, 1700, 1075)],
    "red":   [(950, 560, 1250, 860), (500, 1090, 1700, 1125)],
    "tan":   [(20, 1040, 480, 1130), (1650, 1040, 1920, 1130)],
}
sizes = [(240, 120), (200, 100), (160, 80), (120, 60), (100, 50), (80, 40)]

found = {}
for color, mask in masks.items():
    best = None
    for (w, h) in sizes:
        for (x0, y0, x1, y1) in regions[color]:
            for y in range(y0, y1 - h + 1, 20):
                for x in range(x0, x1 - w + 1, 20):
                    m = mask[y:y + h, x:x + w]
                    wf = white[y:y + h, x:x + w].mean()
                    cf = m.mean()
                    if wf < 0.02 and cf > 0.70:
                        if best is None or cf > best[0]:
                            best = (cf, wf, x, y, w, h)
        if best:
            break
    if best:
        cf, wf, x, y, w, h = best
        patch = v2.crop((x, y, x + w, y + h))
        patch.save(os.path.join(OUT, f"tex_{color}.png"))
        # luminance version (the texture the renderer multiplies with)
        lum = patch.convert("L")
        lum.save(os.path.join(OUT, f"tex_{color}_lum.png"))
        found[color] = (x, y, w, h, cf, wf)
        print(f"{color}: box=({x},{y},{x+w},{y+h}) colour_frac={cf:.2f} white_frac={wf:.3f}")
    else:
        print(f"{color}: NO clean window found")

# board: the right-side patch was already verified clean (dark, wipes, dust)
board = v2.crop((1400, 400, 1920, 900))
board.save(os.path.join(OUT, "tex_board.png"))
print("board: (1400,400,1920,900) size", board.size)

# contact sheet of the chosen textures, each shown at 2x for inspection
names = ["blue", "green", "red", "tan"]
patches = [Image.open(os.path.join(OUT, f"tex_{n}.png")) for n in names]
W = max(p.width for p in patches) * 2
H = sum(p.height * 2 + 30 for p in patches)
from PIL import ImageDraw, ImageFont
font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 24, index=2)
sheet = Image.new("RGB", (W, H), (20, 20, 20))
d = ImageDraw.Draw(sheet)
y = 0
for n, p in zip(names, patches):
    d.text((6, y + 2), n, font=font, fill=(255, 255, 255))
    sheet.paste(p.resize((p.width * 2, p.height * 2)), (0, y + 28))
    y += p.height * 2 + 30
sheet.save(os.path.join(OUT, "tex_contact.png"))
print("saved tex_contact.png", sheet.size)
