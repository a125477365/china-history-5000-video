import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
event = next(e for e in cfg["events"] if e["year"] == 1912)
seg = next(s for s in cfg["segments"] if s["event_year"] == 1912)
print("event:", event["lines"], "highlight:", event["highlight_states"])
print("segment rulers:", seg["rulers"])
img = eng.render_frame(1912, event, seg["rulers"])
out = os.path.join(BASE, "smoke_x5x6", "y1912-plain-names.png")
img.save(out)
print("saved", out, img.size)
