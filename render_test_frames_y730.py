"""Render specific 1-indexed film frames with the y=730 subtitle engine,
for visual verification of the subtitle move (2026-12-05 user: move up).
Usage: python render_test_frames_y730.py <frame1> <frame2> ...
Frames are 1-indexed film frames (same numbering as
subtitle_data_527s.json). Output: backups/20261205-6s-voiceover/smoke_subtitle_y730/frame_<n>.png
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import render_full as rf
from timeline_engine import Engine

OUT = os.path.join(BASE, "backups/20261205-6s-voiceover/smoke_subtitle_y730")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

seg_frames = rf._segment_frames_list(cfg)
seg_offsets = rf._segment_offsets(seg_frames)
engine_seq = rf._build_sequence_per_segment(cfg, seg_frames)
eng = Engine(cfg)
print("engine loaded; total engine frames:", len(engine_seq), flush=True)

for arg in sys.argv[1:]:
    n = int(arg)  # 1-indexed film frame
    i = n - 1     # 0-based
    if i < rf.OPENING_FRAMES:
        raise SystemExit(f"frame {n} is in the opening, not an engine frame")
    e = i - rf.OPENING_FRAMES
    if e >= len(engine_seq):
        raise SystemExit(f"frame {n} is in the closing hold, not an engine frame")
    year, event, rulers = engine_seq[e]
    eng.cfg["segment_frames"] = seg_frames[
        rf._segment_index_for_engine_frame(e, seg_offsets)]
    img = eng.render_frame(year, event, rulers)
    out = os.path.join(OUT, f"frame_{n:06d}.png")
    img.save(out)
    print(f"saved frame {n} (year {year:.1f}) -> {out}", flush=True)
print("done", flush=True)
