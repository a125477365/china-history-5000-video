import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
img = eng.render_frame_plain(-1000)
out = os.path.join(BASE, "smoke_two_zone", "y-1000-xue.png")
img.save(out)
print("saved", out, img.size)
