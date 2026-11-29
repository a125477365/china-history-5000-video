"""Audit v9 timeline colours: which simultaneously-alive important states
have perceptually too-close colours (CIEDE2000), and which same-lane
succession pairs are too close. Uses the engine's own palette pass so the
colours audited are the ACTUAL rendered ones, not the config's raw values."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline_engine as te

BASE = os.path.dirname(os.path.abspath(__file__))

# ---------- sRGB -> Lab + CIEDE2000 ----------
def _srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def rgb_to_lab(rgb):
    r, g, b = [_srgb_to_lin(c) for c in rgb]
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505
    x, y, z = x / 0.95047, y / 1.0, z / 1.08883
    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))

def ciede2000(lab1, lab2):
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    kL = kC = kH = 1.0
    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    Cb = (C1 + C2) / 2.0
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7))) if Cb > 0 else 0.5
    a1p = (1 + G) * a1
    a2p = (1 + G) * a2
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)
    def hp(ap, b):
        if ap == 0 and b == 0:
            return 0.0
        h = math.degrees(math.atan2(b, ap))
        return h + 360 if h < 0 else h
    h1p = hp(a1p, b1)
    h2p = hp(a2p, b2)
    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dhp = h2p - h1p
        if dhp > 180:
            dhp -= 360
        elif dhp < -180:
            dhp += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp = (L1 + L2) / 2.0
    Cbp = (C1p + C2p) / 2.0
    if C1p * C2p == 0:
        hbp = h1p + h2p
    else:
        if abs(h1p - h2p) <= 180:
            hbp = (h1p + h2p) / 2.0
        elif h1p + h2p < 360:
            hbp = (h1p + h2p + 360) / 2.0
        else:
            hbp = (h1p + h2p - 360) / 2.0
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30))
         + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6))
         - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dtheta = 30 * math.exp(-((hbp - 275) / 25) ** 2)
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) if Cbp > 0 else 0.0
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dtheta)) * Rc
    return math.sqrt((dLp / (kL * Sl)) ** 2 + (dCp / (kC * Sc)) ** 2
                     + (dHp / (kH * Sh)) ** 2
                     + Rt * (dCp / (kC * Sc)) * (dHp / (kH * Sh)))

def hue_deg(rgb):
    lab = rgb_to_lab(rgb)
    return math.degrees(math.atan2(lab[2], lab[1])) % 360

# ---------- build engine up to the palette pass ----------
import sys as _sys
_cfg_path = _sys.argv[1] if len(_sys.argv) > 1 else "trial_threekingdoms_v9_config.json"
cfg = json.load(open(os.path.join(BASE, _cfg_path), encoding="utf-8"))
print(f"=== auditing config: {_cfg_path} ===")
eng = te.Engine.__new__(te.Engine)
eng.cfg = cfg
eng.year0 = cfg["year_start"]
eng.year1 = cfg["year_end"]
eng.fps = cfg.get("fps", 24)
eng.colors = {k: tuple(v) for k, v in cfg["colors"].items()}
eng.alpha = cfg.get("polygon_alpha", 150)
eng.sliding = cfg.get("sliding_timeline", False)
eng.year_px = cfg.get("year_px", 10)
eng.tri_x = cfg.get("triangle_x", 960)
eng.strip_pad = cfg.get("strip_pad", 100)
eng._load_territories()
eng._compute_intervals()
eng._apply_political_palette()
actual = {k: tuple(v) for k, v in eng.colors.items()}

print("=== ACTUAL v9 rendered colours (after graph-colouring pass) ===")
for s, c in sorted(actual.items()):
    print(f"  {s}: {c}  hue={hue_deg(c):.0f}deg")

print("\n=== palette pairwise CIEDE2000 (the 10-colour palette itself) ===")
pal = te.POLITICAL_PALETTE
worst = []
for i in range(len(pal)):
    for j in range(i + 1, len(pal)):
        d = ciede2000(rgb_to_lab(pal[i]), rgb_to_lab(pal[j]))
        worst.append((d, i, j))
worst.sort()
for d, i, j in worst[:5]:
    print(f"  palette[{i}] {pal[i]} vs palette[{j}] {pal[j]}: dE00={d:.1f}")

# ---------- important states + spans ----------
imp_span = {}
for lane in cfg["lanes"]:
    for s, e, st, _lbl in lane:
        imp_span[st] = (min(imp_span.get(st, (s, e))[0], s),
                        max(imp_span.get(st, (s, e))[1], e)) if st in imp_span else (s, e)
print("\n=== important states (13) ===")
for st, (s, e) in sorted(imp_span.items(), key=lambda kv: kv[1][0]):
    print(f"  {st}: {s}-{e}  colour {actual[st]} hue={hue_deg(actual[st]):.0f}deg")

THRESH = 25.0  # CIEDE2000 below this = too close to tell apart at a glance
print(f"\n=== COLLISIONS: simultaneously-alive important pairs, dE00 < {THRESH} ===")
collisions = []
for y in range(220, 421):
    alive = [st for st, (s, e) in imp_span.items() if s <= y < e]
    for i in range(len(alive)):
        for j in range(i + 1, len(alive)):
            a, b = alive[i], alive[j]
            d = ciede2000(rgb_to_lab(actual[a]), rgb_to_lab(actual[b]))
            if d < THRESH:
                collisions.append((d, a, b, y))
# merge into per-pair year ranges
pairs = {}
for d, a, b, y in collisions:
    key = tuple(sorted((a, b)))
    pairs.setdefault(key, {"d": d, "years": []})["years"].append(y)
if not pairs:
    print("  none")
for (a, b), info in sorted(pairs.items(), key=lambda kv: kv[1]["d"]):
    ys = info["years"]
    print(f"  {a} {actual[a]} vs {b} {actual[b]}: dE00={info['d']:.1f} "
          f"hues {hue_deg(actual[a]):.0f}deg/{hue_deg(actual[b]):.0f}deg "
          f"overlap years {min(ys)}-{max(ys)} ({len(ys)} yrs)")

print("\n=== same-lane succession pairs (must differ clearly) ===")
for lane in cfg["lanes"]:
    segs = sorted(lane, key=lambda t: t[0])
    for (s1, e1, st1, _), (s2, e2, st2, _) in zip(segs, segs[1:]):
        d = ciede2000(rgb_to_lab(actual[st1]), rgb_to_lab(actual[st2]))
        flag = "  <-- TOO CLOSE" if d < THRESH else ""
        print(f"  {st1} {actual[st1]} -> {st2} {actual[st2]}: dE00={d:.1f}{flag}")

print("\n=== closest simultaneously-alive pair overall (min dE00 per year, worst 5) ===")
worst_years = []
for y in range(220, 421):
    alive = [st for st, (s, e) in imp_span.items() if s <= y < e]
    if len(alive) < 2:
        continue
    m = min(ciede2000(rgb_to_lab(actual[alive[i]]), rgb_to_lab(actual[alive[j]]))
            for i in range(len(alive)) for j in range(i + 1, len(alive)))
    worst_years.append((m, y, alive))
worst_years.sort()
for m, y, alive in worst_years[:5]:
    print(f"  year {y}: min dE00={m:.1f}  alive={alive}")
print(f"\nGLOBAL MIN over all years: {worst_years[0][0]:.1f} (year {worst_years[0][1]})")
