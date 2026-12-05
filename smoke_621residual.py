"""Smoke frame 621 for the Xiao Xian residual -> Tang fix.
Renders the 621 full frame plus a residual-area crop (Yuebei/Guidong
in context: Feng Ang's southern core + Chu's Jiangxi core) and a
Sichuan crop into smoke_621residual/.
Run: python3 smoke_621residual.py
"""
import json, os, sys, time

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine, proj

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, {len(cfg['events'])} events", flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_621residual")
os.makedirs(outdir, exist_ok=True)
t1 = time.time()
ev, rulers = event_for_year(621)
img = eng.render_frame(float(621), ev, rulers)
img.save(os.path.join(outdir, "y621.png"))
print(f"year 621 ({time.time()-t1:.1f}s): event={ev['year']} "
      f"rulers={rulers} intro={ev['lines']}", flush=True)
# Residual area in context: lon 105-118, lat 20-32.
x0, y0 = proj(105.0, 32.0)
x1, y1 = proj(118.0, 20.0)
box = (int(x0), int(y0), int(x1), int(y1))
print("residual crop box:", box, flush=True)
img.crop(box).save(os.path.join(outdir, "crop_residual_621.png"))
# Sichuan crop (same box as smoke_bashu.py) for comparison.
img.crop((700, 300, 1300, 780)).save(os.path.join(outdir, "crop_sichuan_621.png"))
print("saved to", outdir)
