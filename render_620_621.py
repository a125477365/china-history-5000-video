#!/usr/bin/env python3
"""Control-interval fix verification: render the 620 and 621 frames
after control["梁（萧铣）_617"] was shortened [[617,622]] -> [[617,621]].
Expect: 620 frame still shows the 梁（萧铣） label (alive 617-620);
621 frame shows NO 梁（萧铣） label at all (not in by_state).
Saves smoke_621residual/y620_ctrl.png and y621_ctrl.png and prints
the engine's label report for both intervals."""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

print("Xiao control:", cfg["control"]["梁（萧铣）_617"], flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


out = os.path.join(BASE, "smoke_621residual")
for year, fname in ((620, "y620_ctrl.png"), (621, "y621_ctrl.png")):
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(out, fname))
    print(f"rendered {year} -> {fname}", flush=True)

print("label reports mentioning Xiao:")
found_621 = False
for key, rep in sorted(eng._label_reports.items(), key=lambda kv: str(kv[0])):
    istart = key[0]
    if istart not in (619, 621):
        continue
    in_list = [s for s, _ in rep["in"]]
    ld_list = [s for s, _ in rep["leader"]]
    if "梁（萧铣）" in in_list or "梁（萧铣）" in ld_list or "梁（萧铣）" in rep["none"]:
        print("  interval", istart, "Xiao:",
              "in" if "梁（萧铣）" in in_list else
              ("leader" if "梁（萧铣）" in ld_list else "none"))
        if istart == 621:
            found_621 = True
    if istart == 621:
        print("  interval 621 leader states:", ld_list)
        print("  interval 621 none states:", rep["none"])
        print("  interval 621 in states:", in_list)
print("Xiao present in any 621 label report:", found_621)
print("done")
