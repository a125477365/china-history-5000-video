"""Build a palette directly in Lab space: 10 hues evenly spaced (36 deg),
L alternating 58/68, chroma 40. Convert Lab->sRGB, report pairwise dE00."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "audit_v9_colours.py"), encoding="utf-8").read()
cut = src.index("# ---------- build engine")
g = {"__name__": "colormath",
     "__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "audit_v9_colours.py")}
exec(src[:cut], g)
ciede2000 = g["ciede2000"]
rgb_to_lab = g["rgb_to_lab"]
hue_deg = g["hue_deg"]

def lab_to_rgb(L, a, b):
    fy = (L + 16) / 116.0
    fx = fy + a / 500.0
    fz = fy - b / 200.0
    def finv(t):
        return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787
    x = finv(fx) * 0.95047
    y = finv(fy) * 1.0
    z = finv(fz) * 1.08883
    r = x * 3.2406 + y * -1.5372 + z * -0.4986
    gg = x * -0.9689 + y * 1.8758 + z * 0.0415
    bb = x * 0.0557 + y * -0.2040 + z * 1.0570
    def to_srgb(c):
        c = max(0.0, min(1.0, c))
        return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
    return (round(to_srgb(r) * 255), round(to_srgb(gg) * 255),
            round(to_srgb(bb) * 255))

def build(chroma, l_even, l_odd, hue0=0):
    pal = []
    for i in range(10):
        h = math.radians(hue0 + i * 36)
        L = l_even if i % 2 == 0 else l_odd
        a = chroma * math.cos(h)
        b = chroma * math.sin(h)
        pal.append(lab_to_rgb(L, a, b))
    return pal

def audit(pal, name):
    pairs = []
    for i in range(len(pal)):
        for j in range(i + 1, len(pal)):
            d = ciede2000(rgb_to_lab(pal[i]), rgb_to_lab(pal[j]))
            pairs.append((d, i, j))
    pairs.sort()
    print(f"--- {name}: min pairwise dE00 = {pairs[0][0]:.1f} ---")
    for c in pal:
        print(f"    {c},  # hue {hue_deg(c):.0f}deg")
    for d, i, j in pairs[:5]:
        print(f"  closest: {pal[i]} vs {pal[j]}: dE00={d:.1f}")
    return pairs[0][0]

audit(build(40, 58, 68), "Lab wheel C40 L58/68")
audit(build(45, 58, 68), "Lab wheel C45 L58/68")
audit(build(40, 55, 70), "Lab wheel C40 L55/70")
audit(build(35, 60, 68), "Lab wheel C35 L60/68")
