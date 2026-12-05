"""Re-render 423 with the fixed polygons (Fix D: 刘宋黔北洞) and
diagnose the 日本/台湾民主国 label placement at 1895 and 1912.
Diagnostic only; does not modify the engine or the data.
Run: python3 smoke_rerender423_and_labels.py
"""
import json, os, sys, time

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers"), \
                s.get("highlight")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"),
            hold.get("highlight"))


# 1. re-render 423 with the current (fixed) polygons
t1 = time.time()
ev, rulers, hl = event_for_year(423)
img = eng.render_frame(float(423), ev, rulers)
img.save(os.path.join(BASE, "smoke_bigfix", "y423_fixed.png"))
print(f"year 423 re-rendered ({time.time()-t1:.1f}s): event={ev['year']} "
      f"rulers={rulers} intro={ev['lines']}", flush=True)

# 2. label placement diagnostic for 日本 / 台湾民主国
for year in (1895, 1912):
    ev, rulers, hl = event_for_year(year)
    hlset = frozenset(hl) if hl else None
    cmds = eng._get_placed_labels(float(year), hlset,
                                  event_lines=ev["lines"])
    hits = [c for c in cmds if len(c) > 3 and c[0] == "text"
            and c[3] in ("日本", "台湾民主国")]
    print(f"year {year}: highlight={hl} rulers={rulers} "
          f"event={ev['year']}", flush=True)
    print(f"  日本/台湾民主国 text cmds: {hits}", flush=True)
    # also count all text cmds mentioning Taiwan-area states
    all_states = sorted({c[3] for c in cmds if c[0] == "text"})
    print(f"  total text labels: {len(all_states)}", flush=True)
print("done")
