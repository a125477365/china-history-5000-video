"""Render a few v19 test frames (years 250, 320, 420) with the correct
segment event + rulers, plus timeline zooms, to verify FIX 1 (bigger
white band-label fonts, white line crossing text) and FIX 2 (non-key
states name-only, three-tier label sizes) BEFORE the full render.

Usage: python3 test_frames_v19.py
Writes /tmp/t19_y<year>.png and /tmp/t19_y<year>_timeline.png (2.5x
zoom of the timeline strip area y 820-1010).
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine
from PIL import Image

with open(os.path.join(BASE, "trial_threekingdoms_v19_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

eng = Engine(cfg)
print("key states:", sorted(eng.key_states))

events_by_year = {e["year"]: e for e in cfg["events"]}

def event_for_year(year):
    """(event, rulers) for a frame year: the containing segment's
    event, or the final-hold event when year == year_end."""
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


for year in (250, 320, 420):
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    out = f"/tmp/t19_y{year}.png"
    img.save(out)
    print(f"year {year}: highlight={ev.get('highlight_states')} -> {out}")
    # timeline zoom (2.5x crop of the strip area)
    crop = img.crop((0, 820, 1920, 1010)).resize((4800, 475))
    crop.save(f"/tmp/t19_y{year}_timeline.png")
    print(f"  timeline zoom -> /tmp/t19_y{year}_timeline.png")

# label reports for the 320 and 420 intervals: which states got which
# size, in-state or leader-line.
for year in (320, 420):
    ev, rulers = event_for_year(year)
    eng.render_frame(float(year), ev, rulers)
    for key, rep in eng._label_reports.items():
        if key[0] == eng._interval_start(year):
            print(f"year {year} labels (interval {key[0]}):")
            print("  in:", sorted(rep["in"]))
            print("  leader:", sorted(rep["leader"]))
            print("  none:", sorted(rep["none"]))
