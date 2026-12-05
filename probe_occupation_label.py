"""Probe: why do 1900/1910 lack the occupation label while 1912 has it?

Replicates render_occupation_frames.py's seg/event selection, then
prints _get_placed_labels results for 日本（台湾） per year, twice:
  (A) current code (with the 2026-12-03 _allows_fill_fallback extension)
  (B) old code simulated by monkeypatching _allows_fill_fallback to
      the pre-extension behaviour (only 东周国) + clearing the label cache.
Also prints Taiwan's pixel bbox so candidate sea spots can be reasoned about.
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import timeline_engine as te
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    for s in segs:
        if s["start"] == year:
            return s
    for s in segs:
        if s["start"] <= year <= s["end"]:
            return s
    return None

def px_bbox(union):
    minx, miny, maxx, maxy = union.bounds  # lon/lat
    x0 = (minx - 60.0) / 89.0 * 1920
    x1 = (maxx - 60.0) / 89.0 * 1920
    y0 = (55.0 - maxy) / 50.0 * 1080
    y1 = (55.0 - miny) / 50.0 * 1080
    return (round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1))

def probe(year, tag):
    seg = seg_for(year)
    ev = events[seg["event_year"]]
    hl_raw = ev.get("highlight_states")
    hl = frozenset(hl_raw) if hl_raw else None
    istart = eng._interval_start(year)
    by_state, vis_geoms, vis_masks, key_fill, _c = eng._get_vis_data(year, hl)
    tw_union = vis_geoms.get("日本（台湾）")
    print("=== %s year=%d seg=%s-%s event=%d hl=%s interval_start=%s" % (
        tag, year, seg["start"], seg["end"], seg["event_year"], hl, istart))
    print("    key_at has 日本（台湾）: %s" % (
        "日本（台湾）" in eng._key_states_at(year)))
    if tw_union is not None:
        print("    日本（台湾） vis bounds lon/lat=%s px bbox=%s area=%.1f" % (
            tuple(round(v, 2) for v in tw_union.bounds), px_bbox(tw_union),
            tw_union.area))
    cmds = eng._get_placed_labels(year, hl, ev.get("lines"))
    rep = None
    for key, r in eng._label_reports.items():
        states = [s for s, _ in r["in"]] + [s for s, _ in r["leader"]] + r["none"]
        if "日本（台湾）" in states:
            rep = r
            print("    report key=%s" % (key,))
            print("      in: %s" % [x for x in r["in"] if x[0] == "日本（台湾）"])
            print("      leader: %s" % [x for x in r["leader"] if x[0] == "日本（台湾）"])
            print("      none: %s" % ("日本（台湾）" in r["none"]))
    for i, c in enumerate(cmds):
        if c[0] == "text2" and c[3] == ("日本占领", "1895–1945"):
            print("    text2 cmd idx=%d centre=(%.1f, %.1f) size=%s dim=%s" % (
                i, c[1], c[2], c[4], c[5]))
            print("      preceding cmds: %s" % (cmds[max(0, i - 2):i],))
    print("    fit_rejects: %s" % (eng._fit_rejects,))
    print()

for y in (1894, 1900, 1910, 1912):
    probe(y, "CURRENT")

# ---- simulate pre-17:44 code: fill fallback only for 东周国 ----
_orig = te._allows_fill_fallback
te._allows_fill_fallback = lambda state, year: state == "东周国"
eng._label_place_cache.clear()
for y in (1900, 1910, 1912):
    probe(y, "OLD(no-occ-fallback)")
te._allows_fill_fallback = _orig
print("PROBE DONE")
