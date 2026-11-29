"""Audit v14 map labels: for chosen years, render the map layer and
report which drawn states got an in-state label, a leader-line
label, or no label at all. Uses the v14 engine + config directly
(no video render). Usage:
    python3 audit_v14_labels.py [year ...]
Default years: 250 320 390 407 420.
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "trial_threekingdoms_v14_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)

years = [int(a) for a in sys.argv[1:]] or [250, 320, 390, 407, 420]
for y in years:
    img = eng._render_map(y)
    key = eng._interval_start(y)
    rep = eng._label_reports[key]
    # states drawn at this year (from the control map)
    drawn = sorted({eng.controller(r, y) for r in cfg["regions"]
                    if eng.controller(r, y) is not None})
    labelled = {s for s, _ in rep["in"]} | {s for s, _ in rep["leader"]}
    print(f"--- year {y} (interval start {key}): "
          f"{len(drawn)} drawn, {len(rep['in'])} in-state, "
          f"{len(rep['leader'])} leader-line, "
          f"{len(rep['none'])} none")
    print("  in-state:",
          ", ".join(f"{s}@{sz}" for s, sz in rep["in"]))
    print("  leader:",
          ", ".join(f"{s}@{sz}" for s, sz in rep["leader"]) or "-")
    print("  none:", ", ".join(rep["none"]) or "-")
    unlabelled = [s for s in drawn if s not in labelled]
    if unlabelled:
        print("  DRAWN BUT UNLABELLED:", ", ".join(unlabelled))
