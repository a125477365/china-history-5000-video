"""Audit v14 map labels (2026-12-02, adapted): for sample years from
the FULL video config, render the map layer and report which drawn
states got an in-state label, a leader-line label, or no label at
all — plus WHY _fits() rejected in-state placements (the dominant
rejection reason), per interval. Uses the v14 engine + full config
directly (no video render). Usage:
    python3 audit_v14_labels.py [year ...]
Default years (spread across the film): -1323 -770 -403 -222 317
960 1644 1912.
"""
import json, os, sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print(f"config: {len(cfg['segments'])} segments, "
      f"dynamic_timeline_scale={cfg.get('dynamic_timeline_scale')} "
      f"min_px={cfg.get('timeline_min_px')} "
      f"max_px={cfg.get('timeline_max_px')}")
if getattr(eng, "_scale_chunks", None):
    print(f"scale chunks: {len(eng._scale_chunks)}, "
          f"total strip {eng._strip_total_px:.0f}px")

years = [int(a) for a in sys.argv[1:]] or \
    [-1323, -770, -403, -222, 317, 960, 1644, 1912]
tot_in = tot_leader = tot_none = 0
tot_rej = Counter()
for y in years:
    img = eng._render_map(y)
    istart = eng._interval_start(y)
    # _label_reports is keyed by the placement tuple
    # (istart, highlight-frozenset, event-lines) — find the entry
    # for this interval (rendered with no highlight).
    rep = None
    for k, v in eng._label_reports.items():
        if isinstance(k, tuple) and k[0] == istart:
            rep = v
            break
    if rep is None:
        print(f"--- year {y} (interval start {istart}): "
              f"NO label report found")
        continue
    # states drawn at this year (from the control map)
    drawn = sorted({eng.controller(r, y) for r in cfg["regions"]
                    if eng.controller(r, y) is not None})
    labelled = {s for s, _ in rep["in"]} | {s for s, _ in rep["leader"]}
    rej = dict(getattr(eng, "_fit_rejects", {}) or {})
    tot_in += len(rep["in"]); tot_leader += len(rep["leader"])
    tot_none += len(rep["none"])
    tot_rej.update(rej)
    print(f"--- year {y} (interval start {istart}): "
          f"{len(drawn)} drawn, {len(rep['in'])} in-state, "
          f"{len(rep['leader'])} leader-line, "
          f"{len(rep['none'])} none")
    print("  in-state:",
          ", ".join(f"{s}@{sz}" for s, sz in rep["in"]) or "-")
    print("  leader:",
          ", ".join(f"{s}@{sz}" for s, sz in rep["leader"]) or "-")
    print("  none:", ", ".join(rep["none"]) or "-")
    unlabelled = [s for s in drawn if s not in labelled]
    if unlabelled:
        print("  DRAWN BUT UNLABELLED:", ", ".join(unlabelled))
    if rej:
        tot_r = sum(rej.values())
        print(f"  _fits() rejections ({tot_r} calls): " +
              ", ".join(f"{k}={v} ({v/tot_r:.0%})"
                        for k, v in sorted(rej.items(),
                                           key=lambda kv: -kv[1])))
    else:
        print("  _fits() rejections: none recorded")
print(f"\nTOTALS over {len(years)} years: in-state={tot_in} "
      f"leader={tot_leader} none={tot_none}")
if tot_rej:
    tot_r = sum(tot_rej.values())
    print(f"_fits() rejections total ({tot_r} calls): " +
          ", ".join(f"{k}={v} ({v/tot_r:.0%})"
                    for k, v in tot_rej.most_common()))
    print(f"DOMINANT rejection reason: {tot_rej.most_common(1)[0][0]}")
