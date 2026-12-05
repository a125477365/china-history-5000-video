"""Measure (no Engine load):
1. exact two-line label box at 18px via timeline_engine helpers;
2. real ruler-panel ink extent in y1900/y1912 frames (near-white pixel bbox);
3. sea-ness of the NE candidate box east of Taiwan.
"""
import os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from PIL import Image, ImageDraw
from timeline_engine import (_label_box, label_font,
                             TAIWAN_OCCUPATION_LABEL_LINES, W, H)

d = ImageDraw.Draw(Image.new("RGBA", (W, H), (0, 0, 0, 0)))
ff = label_font(18)
tw, box, h_eff = _label_box(d, TAIWAN_OCCUPATION_LABEL_LINES, ff, 1458.8, 589.7)
print("two-line 18px: tw=%.1f box=%s w=%.1f h=%.1f h_eff=%.1f"
      % (tw, tuple(round(v, 1) for v in box), box[2] - box[0],
         box[3] - box[1], h_eff))
# NE gap14 centre from Taiwan bbox (1281.9,627.7,1393.3,715.0): bw=tw+8, bh=h+8
bw, bh = tw + 8, (box[3] - box[1]) + 8
print("bw=%.1f bh=%.1f" % (bw, bh))
for gap in (14, 30, 50, 80):
    cx = 1393.3 + gap + bw / 2
    cy_ne = 627.7 - gap - bh / 2
    cy_e = (627.7 + 715.0) / 2
    print("gap %3d: NE centre=(%.1f, %.1f) box=[%.1f,%.1f,%.1f,%.1f] | E centre=(%.1f, %.1f) box=[%.1f,%.1f,%.1f,%.1f]"
          % (gap, cx, cy_ne, cx - bw / 2, cy_ne - bh / 2, cx + bw / 2,
             cy_ne + bh / 2, cx, cy_e, cx - bw / 2, cy_e - bh / 2,
             cx + bw / 2, cy_e + bh / 2))

def white_bbox(img, x0, y0, x1, y1, thresh=180):
    """BBox of near-white pixels (all channels >= thresh) in region."""
    px = img.load()
    xs, ys = [], []
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = px[x, y][:3]
            if r >= thresh and g >= thresh and b >= thresh:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys), len(xs))

for fname in ("y1900-occupation.png", "y1910-occupation.png",
              "y1912-occupation.png", "y1894-occupation-control.png"):
    img = Image.open(os.path.join(BASE, "smoke_x5x6", fname)).convert("RGB")
    print(fname, img.size)
    # ruler-panel region (sea part only, x>=1420 avoids Japan/Taiwan land)
    print("  white px x1420-1912 y150-700:", white_bbox(img, 1420, 150, 1912, 700))
    # whole right strip y150-700 incl. land edge
    print("  white px x1360-1912 y150-700:", white_bbox(img, 1360, 150, 1912, 700))
    # NE gap14 candidate box
    x0, y0, x1, y1 = 1407, 565, 1511, 615
    px = img.load()
    n_blue = n_greenfill = n_other = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y][:3]
            if b > 120 and b > r + 40:
                n_blue += 1
            elif g > 120 and g > r + 30:
                n_greenfill += 1
            else:
                n_other += 1
    print("  NE-gap14 box sea sample: blue=%d greenfill=%d other=%d"
          % (n_blue, n_greenfill, n_other))
