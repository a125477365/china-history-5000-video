"""Re-render the occupation frames with the east-sea label placement
(2026-12-03). Same seg/event selection as render_occupation_frames.py;
new filenames so round-1 frames are untouched."""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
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

TARGETS = [
    (1900, "y1900-occupation-eastsea.png"),
    (1910, "y1910-occupation-eastsea.png"),
    (1912, "y1912-occupation-eastsea.png"),
]

for year, fname in TARGETS:
    seg = seg_for(year)
    ev = events[seg["event_year"]]
    rulers = seg.get("rulers")
    print("--- %d: segment %s-%s event=%s rulers=%s" % (
        year, seg["start"], seg["end"], ev["lines"], rulers))
    img = eng.render_frame(year, ev, rulers)
    out = os.path.join(BASE, "smoke_x5x6", fname)
    img.save(out)
    print("saved", out, img.size)
    for key, rep in eng._label_reports.items():
        if "日本（台湾）" in [s for s, _ in rep["in"]] + \
                [s for s, _ in rep["leader"]] + rep["none"]:
            print("  label report key=%s" % (key,))
            print("    in:", [x for x in rep["in"] if x[0] == "日本（台湾）"])
            print("    leader:", [x for x in rep["leader"] if x[0] == "日本（台湾）"])
            print("    none:", "日本（台湾）" in rep["none"])
print("ALL DONE")
