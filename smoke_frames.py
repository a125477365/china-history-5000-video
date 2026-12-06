#!/usr/bin/env python3
"""Render smoke frames at given years (one frame per target year).

Usage: python3 smoke_frames.py <tag> <year> [<year> ...]
  tag: subdir label, e.g. baseline / zhou-containers
  year: integer year to render (rendered with that year's segment
        event + rulers, at the segment-start year for key years,
        or at the exact year for mid-segment years like -500).

Writes backups/20261205-timeline-zhou-containers/smoke/<tag>_<year>.png
(1920x1080 PNG) and prints the segment used for each frame.
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine
import render_full as _rf  # per-segment sequence (527s: seg 4/11 312f, seg 21 240f)

OUT = os.path.join(BASE, "backups", "20261205-timeline-zhou-containers",
                   "smoke")
os.makedirs(OUT, exist_ok=True)


def main():
    tag = sys.argv[1]
    years = [int(y) for y in sys.argv[2:]]
    with open(os.path.join(BASE, "full_video_v1_config.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    print(f"config: {cfg['name']} segments={len(cfg['segments'])} "
          f"lanes={len(cfg['lanes'])}", flush=True)
    import time
    t0 = time.time()
    eng = Engine(cfg)
    print(f"engine init: {time.time() - t0:.1f}s", flush=True)
    seg_frames = _rf._segment_frames_list(cfg)
    seq = _rf._build_sequence_per_segment(cfg, seg_frames)
    print(f"build_sequence (per-segment): {len(seq)} frames", flush=True)
    segs = cfg["segments"]
    for y in years:
        # find the segment containing y (segments are [start, end))
        seg = None
        for s in segs:
            if s["start"] <= y < s["end"] or (
                    s["start"] == s["end"] == y):
                seg = s
                break
        if seg is None:
            # y is the final hold year (1912) or past the last segment
            seg = segs[-1]
        # sequence triple for this segment: first frame of the segment,
        # cumulative offset over per-segment frames (527s fix: the old
        # global segment_frames * index misaligned every frame after seg 4)
        idx = sum(_f for _f in seg_frames[:segs.index(seg)])
        _yr, event, rulers = seq[idx]
        # match render_full.py: zoom/shake windows derive from the owning
        # segment's own frames, not the global 144
        eng.cfg["segment_frames"] = seg_frames[segs.index(seg)]
        img = eng.render_frame(float(y), event, rulers)
        path = os.path.join(OUT, f"{tag}_{y:+d}.png")
        img.save(path)
        print(f"year {y}: segment {seg['start']}..{seg['end']} "
              f"event_year={_yr} rulers={rulers} -> {path} "
              f"({os.path.getsize(path)} bytes)", flush=True)


if __name__ == "__main__":
    main()
