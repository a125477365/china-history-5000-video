"""Full-range smoke test for the full video (smoke_v22.py pattern).

Usage: python3 smoke_full.py
Renders ONE frame per period title (24 frames, spanning -2600..1912)
plus targeted frames (-771 犬戎/西周 fall, 351 three-party, 1636 清
panel, 384 后燕/后秦） plus the opening card (t=3s, full title
visibility) and the closing card (frozen 1912 frame), into
/tmp/full_smoke/. Prints, per frame: which states were clipped, which
states got no map label, and the recorded full-label placements.

LOOK at every frame before the render phase: band labels ink-centred,
no dark bar, no border line inside a country, every map label on its
own fill or bare terrain, no state unlabelled, ruler panels not
colliding, period title correct for the year.
"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s "
      f"(strip {eng.timeline_strip.size if eng.timeline_strip else None})")
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


os.makedirs("/tmp/full_smoke", exist_ok=True)

# One frame per period title (24). -475 is a title start but not a
# key year: the frame shows the -770 segment with the 战国 title.
title_years = [t["start"] for t in cfg["period_titles"]]
targeted = [-771, 351, 384, 1636]
years = sorted(set(title_years) | set(targeted))
for year in years:
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(f"/tmp/full_smoke/y{year}.png")
    by_state = {}
    for region in cfg["regions"]:
        st = eng.controller(region, float(year))
        if st is not None:
            by_state.setdefault(st, []).append(region)
    vis_geoms, vis_masks, key_fill, clipped = eng._visible_state_data(
        float(year), by_state)
    istart = eng._interval_start(float(year))
    rep = {}
    for k, v in eng._label_reports.items():
        if k[0] == istart:
            rep = v
            break
    none = rep.get("none", [])
    leader = [st for st, _sz in rep.get("leader", [])]
    title = eng.title_for_year(float(year))
    print(f"year {year} ({time.time()-t1:.1f}s): title={title!r} "
          f"event={ev['year']} rulers={rulers} states={len(by_state)} "
          f"clipped={sorted(clipped)}")
    print(f"  leader-line labels: {sorted(leader)}")
    print(f"  NO map label: {sorted(none)}")

# Opening card (t=3s: both titles fully visible) and closing card
# (frozen 1912 frame, titles fully visible).
t1 = time.time()
timeline_engine.render_opening_card(1.0, 1.0).save(
    "/tmp/full_smoke/opening.png")
print(f"opening card: {time.time()-t1:.1f}s")
t1 = time.time()
base = eng.render_frame_plain(1912)
base.save("/tmp/full_smoke/closing_base.png")
timeline_engine.render_closing_card(base, 1.0, 1.0).save(
    "/tmp/full_smoke/closing.png")
print(f"closing card: {time.time()-t1:.1f}s "
      f"(render_frame_plain included)")

print()
print("=== full-label placements (strip coords) ===")
for (st, kind, text, lx, ly, tw, fsize, bx0, bx1, cx) in \
        eng._label_placements:
    if kind == "full":
        centre = lx + tw / 2.0
        band_c = (bx0 + bx1) / 2.0
        print(f"  FULL {st}: {text!r} size={fsize}px "
              f"diff={centre - band_c:+.1f}px ly={ly:.1f}")
    elif kind == "nofull":
        print(f"  NOFULL {st}: {text!r}")
print("smoke done")
