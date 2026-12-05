"""Dump placed map labels for the leftover-fix smoke years, focusing on
Bei / Yong / Ni leader labels: text position, size, nearest dot.
Also checks pairwise overlap of the three watched labels vs all others.
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8"))
eng = Engine(cfg)
print("engine ready", flush=True)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    for s in segs:
        if s["start"] <= year < s["end"]:
            return s
    return None

WATCH = {"邶国", "鄘国", "郳国"}
YEARS = [-1045, -1040, -800, -700, -600, -500, -400, -336]
for year in YEARS:
    s = seg_for(year)
    ev = events[s["event_year"]]
    hl = tuple(ev.get("highlight_states") or [])
    cmds = eng._get_placed_labels(float(year), hl, ev.get("lines"))
    texts = [c for c in cmds if c[0] == "text"]
    dots = [(c[1], c[2]) for c in cmds if c[0] == "dot"]
    lines = [(c[1], c[2], c[3], c[4]) for c in cmds if c[0] == "line"]
    print(f"--- year {year} (seg ev {s['event_year']}) total text cmds {len(texts)} ---")
    for c in texts:
        if c[3] in WATCH:
            tx, ty = c[1], c[2]
            near_dot = min(dots, key=lambda d: (d[0]-tx)**2 + (d[1]-ty)**2) if dots else None
            dd = ((near_dot[0]-tx)**2 + (near_dot[1]-ty)**2)**0.5 if near_dot else -1
            print(f"  TEXT {c[3]!r} at ({tx:.0f},{ty:.0f}) size {c[4]} dim={c[5]} nearest_dot=({near_dot[0]:.0f},{near_dot[1]:.0f}) dist={dd:.0f}")
    missing = WATCH - {c[3] for c in texts}
    if missing:
        print(f"  MISSING: {sorted(missing)}")
