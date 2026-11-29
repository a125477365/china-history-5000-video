"""Smoke test for the v22 engine edits (ink centring, dark bar removal,
axis move, hole handling, topmost-wins clip, leader fill check).

Usage: python3 smoke_v22.py
Renders frames at years 250, 300, 335, 370, 410, 420 into /tmp/v22_smoke/
and prints, per year: which states were clipped (visible != full),
which states got no map label, and the recorded full-label placements.
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine
from PIL import Image

with open(os.path.join(BASE, "trial_threekingdoms_v22_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

eng = Engine(cfg)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


os.makedirs("/tmp/v22_smoke", exist_ok=True)
for year in (250, 300, 335, 370, 410, 420):
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(f"/tmp/v22_smoke/y{year}.png")
    # clip info for this year
    by_state = {}
    for region in cfg["regions"]:
        st = eng.controller(region, float(year))
        if st is not None:
            by_state.setdefault(st, []).append(region)
    vis_geoms, vis_masks, key_fill, clipped = eng._visible_state_data(
        float(year), by_state)
    # label report for this year (recorded during render; the key is
    # (interval_start, highlight_tuple), NOT the bare interval start)
    istart = eng._interval_start(float(year))
    rep = {}
    for k, v in eng._label_reports.items():
        if k[0] == istart:
            rep = v
            break
    none = rep.get("none", [])
    leader = [st for st, _sz in rep.get("leader", [])]
    print(f"year {year}: states={len(by_state)} clipped={sorted(clipped)}")
    print(f"  leader-line labels: {sorted(leader)}")
    print(f"  NO map label: {sorted(none)}")
print()
print("=== full-label placements (strip coords) ===")
for (st, kind, text, lx, ly, tw, fsize, bx0, bx1, cx) in eng._label_placements:
    if kind == "full":
        centre = lx + tw / 2.0
        band_c = (bx0 + bx1) / 2.0
        print(f"  FULL {st}: {text!r} size={fsize}px "
              f"diff={centre - band_c:+.1f}px ly={ly:.1f}")
    elif kind == "nofull":
        print(f"  NOFULL {st}: {text!r}")
print("smoke done")
