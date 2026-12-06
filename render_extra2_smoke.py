"""Smoke render (throwaway): one mid-segment frame for seg 4 (-1046)
and seg 11 (-403) with the new third panel slot, into
backups/20261205-6s-voiceover/smoke_multi_ruler/ alongside the
repair worker's frames. Mid-segment frame (offset 72/144) avoids the
segment-start zoom/shake; panels are identical in every frame of a
segment."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline_engine import Engine

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "backups/20261205-6s-voiceover",
                   "smoke_multi_ruler")
cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
eng = Engine(cfg)
seq = eng.build_sequence()
print("sequence frames:", len(seq))
# Segment frame offsets: 83 segments x 144 frames, in order.
for seg_idx, start_year, name in ((3, -1046, "seg04"),
                                  (10, -403, "seg11")):
    i = seg_idx * 144 + 72
    year, event, rulers = seq[i]
    print(name, "frame", i, "year", year, "rulers", rulers,
          "event", event["lines"] if event else None)
    img = eng.render_frame(year, event, rulers)
    out = os.path.join(OUT, f"{name}_extra2_{start_year}.png")
    img.save(out)
    print("saved", out, img.size)
