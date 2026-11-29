"""Render a few v20 test frames (years 250, 320, 420) with the correct
segment event + rulers, plus timeline zooms, to verify the v20 fix:
band-label fonts capped at 28px (was 44px in v19) — smaller than
v19, still bigger than v18's uniform 18px, pure white, white
playhead line crossing the text. Also records the exact font sizes
the engine's _band_label_font helper returns for each band piece.

Usage: python3 test_frames_v20.py
Writes /tmp/t20_y<year>.png and /tmp/t20_y<year>_timeline.png (2.5x
zoom of the timeline strip area y 820-1010).
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine
from PIL import Image

# Record every _band_label_font call: (text, piece_w, piece_h, fsize or None)
recorded = []
_orig = timeline_engine._band_label_font


def _recording(d, text, w, h):
    f, tw = _orig(d, text, w, h)
    size = None
    if f is not None:
        size = f.size
    recorded.append((text, round(w), round(h), size))
    return f, tw


timeline_engine._band_label_font = _recording

with open(os.path.join(BASE, "trial_threekingdoms_v20_config.json"),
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
    recorded.clear()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    out = f"/tmp/t20_y{year}.png"
    img.save(out)
    print(f"year {year}: highlight={ev.get('highlight_states')} -> {out}")
    crop = img.crop((0, 820, 1920, 1010)).resize((4800, 475))
    crop.save(f"/tmp/t20_y{year}_timeline.png")
    print(f"  timeline zoom -> /tmp/t20_y{year}_timeline.png")
    # band-label sizes actually drawn for this frame's strip
    seen = {}
    for text, w, h, size in recorded:
        seen.setdefault((text, w, h), size)
    print(f"  band labels at year {year}:")
    for (text, w, h), size in sorted(seen.items(), key=lambda kv: -kv[0][1]):
        print(f"    {text!r} piece {w}x{h}px -> {size}px"
              if size else f"    {text!r} piece {w}x{h}px -> SKIPPED")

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
