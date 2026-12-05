import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

# (year, output filename)
TARGETS = [
    (1644, "y1644-new-intro.png"),
    (-200, "y-200-brown.png"),
    (700, "y700-brown.png"),
    (1410, "y1410-brown.png"),
    (1912, "y1912-brown.png"),
]

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
events = {e["year"]: e for e in cfg["events"]}
segs = {s["event_year"]: s for s in cfg["segments"]}

for year, fname in TARGETS:
    event = events.get(year)
    seg = segs.get(year)
    rulers = seg["rulers"] if seg else None
    print(f"--- {year}: event={event['lines'] if event else None} highlight={event.get('highlight_states') if event else None} rulers={rulers}")
    img = eng.render_frame(year, event, rulers)
    out = os.path.join(BASE, "smoke_x5x6", fname)
    img.save(out)
    print(f"saved {out} {img.size}")
print("ALL DONE")
