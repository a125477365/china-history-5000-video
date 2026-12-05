#!/usr/bin/env python3
"""Diagnose the stray 梁（萧铣） leader label on the 621 frame:
what does the ENGINE see as Xiao Xian's visible geometry at 621
(after the 0.02 deg load-time simplification), and what does its
label report say?"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)

# Simplified territories (as the engine sees them).
tx = eng.territories["梁（萧铣）_617"]
tt = eng.territories["唐朝_621"]
print("simplified Xiao base area: %.4f" % tx.area)
print("simplified Tang621 area: %.4f" % tt.area)
d = tx.difference(tt)
print("simplified Xiao - Tang621: area %.6f bounds %s type %s" % (
    d.area, [round(v, 3) for v in d.bounds] if not d.is_empty else None,
    d.geom_type))
if not d.is_empty:
    parts = list(d.geoms) if d.geom_type == "MultiPolygon" else [d]
    for p in sorted(parts, key=lambda p: -p.area)[:8]:
        print("  part area %.6f bounds %s centroid (%.3f, %.3f)" % (
            p.area, [round(v, 3) for v in p.bounds],
            p.centroid.x, p.centroid.y))

# Visible geometry per the engine's own computation at 621.
istart = eng._interval_start(621)
print("interval start for 621:", istart)
by_state = {}
for region in cfg["regions"]:
    state = eng.controller(region, istart)
    if state is None:
        continue
    by_state.setdefault(state, []).append(region)
by_state.pop("东周", None)
vis_geoms, vis_masks, key_fill, clipped = eng._visible_state_data(istart, by_state)
for name in ["梁（萧铣）", "唐朝", "冯盎", "楚（林士弘）", "郑（王世充）"]:
    g = vis_geoms.get(name)
    if g is None:
        print(name, "visible: NONE")
    else:
        print(name, "visible area %.4f bounds %s" % (
            g.area, [round(v, 2) for v in g.bounds]))
print("Xiao in clipped set:", "梁（萧铣）" in clipped)

# Label report: render the 621 frame, then inspect.
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


ev, rulers = event_for_year(621)
img = eng.render_frame(float(621), ev, rulers)
img.save(os.path.join(BASE, "smoke_621residual", "y621_diag.png"))
for key, rep in eng._label_reports.items():
    if "梁（萧铣）" in [s for s, _ in rep["in"]] or \
       "梁（萧铣）" in [s for s, _ in rep["leader"]] or \
       "梁（萧铣）" in rep["none"]:
        print("label report key", key, "Xiao:",
              "in" if "梁（萧铣）" in [s for s, _ in rep["in"]] else
              ("leader" if "梁（萧铣）" in [s for s, _ in rep["leader"]]
               else "none"))
        print("  leader states:", [s for s, _ in rep["leader"]])
        print("  none states:", rep["none"])
print("done")
