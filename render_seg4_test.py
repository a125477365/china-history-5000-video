"""Render seg-4 test frames (j=0 / j=156 / j=311) with the Qi middle panel.

Uses render_full.py's per-segment sequence so the (year, event,
rulers) triple and the zoom/shake window match the real render.
Writes backups/20261205-6s-voiceover/smoke_qi_middle/seg4_j{000,156,311}.png
"""
import json, os, sys, time
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import timeline_engine
from timeline_engine import Engine
import render_full as _rf

OUT = os.path.join(BASE, "backups", "20261205-6s-voiceover", "smoke_qi_middle")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
t0 = time.time()
eng = Engine(cfg)
print(f"engine init: {time.time()-t0:.1f}s", flush=True)
seg_frames = _rf._segment_frames_list(cfg)
seq = _rf._build_sequence_per_segment(cfg, seg_frames)
offsets = _rf._segment_offsets(seg_frames)
print(f"seg4 offset={offsets[3]} frames={seg_frames[3]}", flush=True)
assert seg_frames[3] == 312, seg_frames[3]
assert cfg["segments"][3].get("rulers_extra2") == "齐国"
assert cfg["segments"][3].get("rulers_extra2_side") == "middle"
eng.cfg["segment_frames"] = 312
for j in (0, 156, 311):
    idx = offsets[3] + j
    year, event, rulers = seq[idx]
    img = eng.render_frame(float(year), event, rulers)
    path = os.path.join(OUT, f"seg4_j{j:03d}.png")
    img.save(path)
    print(f"j={j} year={year:.2f} rulers={rulers} -> {path} "
          f"({os.path.getsize(path)} bytes)", flush=True)
print("done", flush=True)
