"""Simulated annealing on the important-state colouring: maximise the
minimum CIEDE2000 over timeline pairs (temporal overlap + succession),
subject to the induced subgraph (important states only). Reports the
best achievable min and the assignment. If the max is ~21, the palette
(not the search) is the binding constraint."""
import itertools, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "audit_v9_colours.py"), encoding="utf-8").read()
cut = src.index("# ---------- build engine")
g = {"__name__": "colormath",
     "__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "audit_v9_colours.py")}
exec(src[:cut], g)
ciede2000 = g["ciede2000"]; rgb_to_lab = g["rgb_to_lab"]

PAL = [(207,157,116),(140,188,121),(129,127,65),(140,175,255),(71,187,192),
       (51,141,110),(204,134,187),(25,138,178),(202,105,105),(122,119,183)]
NAMES = ["tan","ltgreen","olive","ltblue","cyan","dkgreen","pink","dkblue",
         "rose","indigo"]
LAB = [rgb_to_lab(c) for c in PAL]
D = [[ciede2000(LAB[i], LAB[j]) for j in range(10)] for i in range(10)]

cfg = json.load(open("trial_threekingdoms_v10_config.json", encoding="utf-8"))
imp_span = {}
for lane in cfg["lanes"]:
    for s, e, st, _ in lane:
        imp_span[st] = (min(imp_span.get(st, (s, e))[0], s),
                        max(imp_span.get(st, (s, e))[1], e)) if st in imp_span else (s, e)
imp = sorted(imp_span, key=lambda x: imp_span[x][0])
# timeline pairs
tl = set()
for i in range(len(imp)):
    for j in range(i + 1, len(imp)):
        a, b = imp[i], imp[j]
        if imp_span[a][0] < imp_span[b][1] and imp_span[b][0] < imp_span[a][1]:
            tl.add((a, b))
for lane in cfg["lanes"]:
    segs = sorted(lane, key=lambda t: t[0])
    for (s1, e1, st1, _), (s2, e2, st2, _) in zip(segs, segs[1:]):
        tl.add((st1, st2))
tl = sorted(tl)
print(f"important states: {len(imp)}, timeline pairs: {len(tl)}")
# induced-subgraph edges among important states: temporal overlap +
# succession (same as tl) + map adjacency. For the annealing we need
# the map-adjacency edges too; approximate them from the engine by
# reusing its graph: rebuild via territories is heavy, so instead use
# only tl edges as hard constraints (map adjacency among important
# states is a subset issue the engine already handles — here we just
# probe the timeline ceiling).
# NOTE: this probes the ceiling ignoring map-adjacency among important
# states; the engine's two-phase result (20.8) respects those too.

def tl_min(assign):
    return min(D[assign[a]][assign[b]] for a, b in tl)

rng = random.Random(7)
best = None
best_score = -1
for restart in range(200):
    # random proper colouring w.r.t. tl pairs (greedy random order)
    order = imp[:]
    rng.shuffle(order)
    assign = {}
    for s in order:
        used = {assign[n] for a, b in tl for n in (a, b)
                if n in assign and (a == s or b == s)}
        free = [c for c in range(10) if c not in used]
        if not free:
            assign = None
            break
        assign[s] = rng.choice(free)
    if assign is None:
        continue
    score = tl_min(assign)
    # hill climb: random recolour / swap
    for step in range(3000):
        if rng.random() < 0.5:
            s = rng.choice(imp)
            used = {assign[n] for a, b in tl for n in (a, b)
                    if n in assign and n != s and (a == s or b == s)}
            free = [c for c in range(10) if c not in used]
            if not free:
                continue
            old = assign[s]
            assign[s] = rng.choice(free)
            ns = tl_min(assign)
            if ns > score:
                score = ns
            else:
                assign[s] = old
        else:
            a, b = rng.sample(imp, 2)
            if assign[a] == assign[b]:
                continue
            assign[a], assign[b] = assign[b], assign[a]
            ok = all(assign[x] != assign[y] for x, y in tl)
            ns = tl_min(assign) if ok else -1
            if ns > score:
                score = ns
            else:
                assign[a], assign[b] = assign[b], assign[a]
    if score > best_score:
        best_score, best = score, dict(assign)
        print(f"restart {restart}: best timeline min dE00 = {score:.1f}")

print(f"\nBEST (timeline pairs only, ignoring map-adjacency among important): {best_score:.1f}")
for s in imp:
    print(f"  {s}: {NAMES[best[s]]} {PAL[best[s]]}")
# which pair is the bottleneck?
worst = sorted(((D[best[a]][best[b]], a, b) for a, b in tl))[:3]
print("bottleneck pairs:")
for d, a, b in worst:
    print(f"  {a} vs {b}: dE00={d:.1f}")
