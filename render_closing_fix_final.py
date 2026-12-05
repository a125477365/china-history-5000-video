"""Final smoke render with corrected config (restored palette, 1px
tick guard, one name per state). Renders y-222, y-770, y317, y330,
y1912 into smoke_closing_fix/ (overwrites the shifted-palette run).
"""
import json
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine  # noqa: E402

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time() - t0:.1f}s", flush=True)
# sanity: colours restored + -1000 kept
print("东晋 colour:", cfg["colors"]["东晋"], "(expect [80, 126, 0])")
print("前赵 colour:", cfg["colors"]["前赵"], "(expect [11, 173, 158])")
print("民国 lanes:", [s for lane in cfg["lanes"] for s in lane
                      if s[2] == "中华民国"])

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


outdir = os.path.join(BASE, "smoke_closing_fix")
os.makedirs(outdir, exist_ok=True)
for year in (-222, -770, 317, 330, 1912):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"rendered y{year}.png in {time.time() - t1:.1f}s", flush=True)
from PIL import Image as _PILImage
im330 = _PILImage.open(os.path.join(outdir, "y330.png"))
im330.crop((0, 850, 1920, 1000)).save(
    os.path.join(outdir, "y330-timeline.png"))
im1912 = _PILImage.open(os.path.join(outdir, "y1912.png"))
im1912.crop((0, 850, 1920, 1000)).save(
    os.path.join(outdir, "y1912-timeline.png"))
print("crops saved")
