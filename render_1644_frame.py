import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
# find 1644 event and segment rulers
event = next(e for e in cfg["events"] if e["year"] == 1644)
seg = next(s for s in cfg["segments"] if s["event_year"] == 1644)
print("event:", event["lines"], "highlight:", event["highlight_states"])
print("segment rulers:", seg["rulers"], "|", seg["start"], "-", seg["end"])
img = eng.render_frame(1644, event, seg["rulers"])
out = os.path.join(BASE, "smoke_x5x6", "y1644-qing-panel.png")
img.save(out)
print("saved", out, img.size)
