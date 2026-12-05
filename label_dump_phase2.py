#!/usr/bin/env python3
"""Phase 2 label dump: which map labels the engine actually places,
per check year (uses the engine's own _get_placed_labels).
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    for s in segs:
        if s["start"] == s["end"] == year:
            return s
    for s in segs:
        if s["start"] <= year < s["end"]:
            return s
    return None

WATCH = {"邶国", "鄘国", "郳国", "权国", "阴平国", "后金", "高句丽",
         "夫余", "东魏", "西魏", "北齐", "荷兰占据", "日本占领",
         "明郑", "台湾"}
YEARS = [-1040, -800, -690, 477, 1616, 550, 300, 240, 1624, 1662, 1670,
         1684, 1895]
for year in YEARS:
    s = seg_for(year)
    ev = events[s["event_year"]]
    hl = tuple(ev.get("highlight_states") or [])
    cmds = eng._get_placed_labels(float(year), hl, ev.get("lines"))
    print(f"--- year {year} (seg ev {s['event_year']}, hl {list(hl)}) "
          f"total cmds {len(cmds)} ---")
    for c in cmds:
        if c[0] == "text" and c[3] in WATCH:
            print(f"  TEXT {c[3]!r} at ({c[1]:.0f},{c[2]:.0f}) size {c[4]} dim={c[5]}")
        elif c[0] == "text2":
            print(f"  TEXT2 {c[3]} at ({c[1]:.0f},{c[2]:.0f}) size {c[4]} dim={c[5]}")
        elif c[0] == "dot":
            pass
    # dots/lines for watched states: find text cmd then nearest dot
    texts = {c[3]: (c[1], c[2]) for c in cmds if c[0] == "text"}
    for w in sorted(WATCH):
        if w in texts:
            tx, ty = texts[w]
            dots = [(c[1], c[2]) for c in cmds if c[0] == "dot"]
            near = min(dots, key=lambda d: (d[0]-tx)**2 + (d[1]-ty)**2) if dots else None
            print(f"  anchor {w}: text=({tx:.0f},{ty:.0f}) nearest dot={near}")
        else:
            if w in ("邶国", "鄘国", "郳国", "权国", "阴平国", "后金",
                     "高句丽", "夫余", "东魏", "西魏", "北齐"):
                print(f"  MISSING {w}")
    sys.stdout.flush()
print("done")
