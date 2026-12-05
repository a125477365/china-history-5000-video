"""Baseline / verification for the 2026-12-02 map-label + timeline rework.

Renders smoke frames for given years (same engine as the full render,
PNG only, no video assembly) and dumps the map-label placement report
(in-state / leader-line / none) for each rendered interval, so the
in-state vs leader-line counts can be compared before/after the rework.

Usage: python3 measure_labels.py <outdir> <year...>
  e.g. python3 measure_labels.py smoke_labels_baseline -770 -403 317 -1323
"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

outdir = sys.argv[1]
YEARS = [int(a) for a in sys.argv[2:]]

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, "
      f"dynamic_timeline_scale={cfg.get('dynamic_timeline_scale')} "
      f"min_px={cfg.get('timeline_min_px')} "
      f"max_px={cfg.get('timeline_max_px')} "
      f"base={cfg.get('timeline_base_px_per_year')}", flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
print(f"dynamic_scale={eng.dynamic_scale} "
      f"strip_total={getattr(eng, '_strip_total_px', None)}", flush=True)

# segment widths (dynamic scale) for the -771/-770/-403 spot
if eng.dynamic_scale and eng._seg_keys:
    keys = eng._seg_keys
    px = eng._seg_px
    for a, b in [(-771, -770), (-770, -403), (-403, -286), (-286, -256)]:
        if a in keys and b in keys:
            i = keys.index(a)
            print(f"segment {a}->{b}: {px[i]}px for {b-a} years "
                  f"({px[i]/(b-a):.2f} px/year)", flush=True)

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers"), s
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"), None)


os.makedirs(os.path.join(BASE, outdir), exist_ok=True)
for year in YEARS:
    t1 = time.time()
    eng._label_reports.clear()
    ev, rulers, seg = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(BASE, outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"seg={seg['start']}-{seg['end'] if seg else '?'}", flush=True)
    for key, rep in eng._label_reports.items():
        nin, nlead, nnone = (len(rep["in"]), len(rep["leader"]),
                             len(rep["none"]))
        print(f"  labels interval {key}: in-state={nin} "
              f"leader={nlead} none={nnone}", flush=True)
        print(f"    in: {[s for s, _ in rep['in']]}", flush=True)
        print(f"    leader: {[s for s, _ in rep['leader']]}", flush=True)
        print(f"    none: {rep['none']}", flush=True)
print("saved to", outdir)
