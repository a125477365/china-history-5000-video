"""Optimise a 10-colour muted palette: maximise the MINIMUM pairwise
CIEDE2000 (random-restart hill climbing on RGB, constrained to muted
colours: L in [48,76], chroma in [22,62]). Prints the best palette."""
import math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# import the colour math without running the audit script body
import importlib.util
spec = importlib.util.spec_from_file_location(
    "auditmod", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "audit_v9_colours.py"))
# audit_v9_colours runs at import; instead re-define the small funcs here
# by exec'ing only the colour section (lines up to the engine build).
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

def min_pair(pal):
    m = 1e9
    worst = None
    for i in range(len(pal)):
        for j in range(i + 1, len(pal)):
            d = ciede2000(rgb_to_lab(pal[i]), rgb_to_lab(pal[j]))
            if d < m:
                m, worst = d, (i, j)
    return m, worst

def ok(rgb):
    L, a, b = rgb_to_lab(rgb)
    C = math.hypot(a, b)
    return 52 <= L <= 72 and 25 <= C <= 48

def rand_colour(rng):
    while True:
        c = (rng.randint(60, 230), rng.randint(60, 230), rng.randint(60, 230))
        if ok(c):
            return c

rng = random.Random(20261129)
best = None
best_score = -1
for restart in range(30):
    pal = [rand_colour(rng) for _ in range(10)]
    score, _ = min_pair(pal)
    # hill climb: perturb one colour at a time
    for step in range(4000):
        i = rng.randrange(10)
        old = pal[i]
        cand = tuple(max(0, min(255, v + rng.randint(-25, 25))) for v in old)
        if not ok(cand):
            continue
        pal[i] = cand
        s, _ = min_pair(pal)
        if s > score:
            score = s
        else:
            pal[i] = old
    if score > best_score:
        best_score, best = score, list(pal)
        print(f"restart {restart}: new best min dE00 = {score:.1f}")
        print("  " + repr(best))

print(f"\nBEST min pairwise dE00 = {best_score:.1f}")
for c in best:
    print(f"    {c},  # hue {hue_deg(c):.0f}deg")
# show the 5 closest pairs of the best palette
pairs = []
for i in range(len(best)):
    for j in range(i + 1, len(best)):
        pairs.append((ciede2000(rgb_to_lab(best[i]), rgb_to_lab(best[j])), i, j))
pairs.sort()
print("closest 5 pairs:")
for d, i, j in pairs[:5]:
    print(f"  {best[i]} vs {best[j]}: dE00={d:.1f}")
