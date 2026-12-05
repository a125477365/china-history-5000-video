"""Smoke frames for the v3 leftover 4-item fix (2026-12-05, stage 2).
Renders key years into smoke_leftover_fix/ using the current
full_video_v1_config.json (regenerated in stage 2, MD5-identical to
the pre-fix config).

Years:
  -1045, -1040 : Bei/Yong leader labels (pass-2 leftovers)
  -800, -600, -400 : Ni leader label
  423, 430, 438 : Kaifeng in Northern Wei (no hole)
  383, 390, 397 : Guiyang/Zunyi in Eastern Jin (no hole)
  1616, 1644, 1912 : regression checks
Plus 2x zoom crops around the check points for label/hole inspection.
Run: ~/.venvs/china5000/bin/python smoke_leftover_fix.py
"""
import json, os, sys, time

BASE = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
sys.path.insert(0, BASE)

from PIL import Image
from timeline_engine import Engine, proj

cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8"))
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

outdir = os.path.join(BASE, "smoke_leftover_fix")
os.makedirs(outdir, exist_ok=True)

# (lon, lat) check points -> pixel centres for zoom crops
CROPS = {
    -1045: (114.5, 35.5),   # Bei / Yong area
    -1040: (114.5, 35.5),
    -800: (117.5, 35.3),    # Ni area (Shandong)
    -600: (117.5, 35.3),
    -400: (117.5, 35.3),
    423: (114.35, 34.79),   # Kaifeng
    430: (114.35, 34.79),
    438: (114.35, 34.79),
    383: (106.8, 27.1),     # Guiyang / Zunyi area
    390: (106.8, 27.1),
    397: (106.8, 27.1),
}

YEARS = [-1045, -1040, -800, -600, -400, 423, 430, 438, 383, 390, 397,
         1616, 1644, 1912]

for year in YEARS:
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    print(f"year {year} ({time.time()-t1:.1f}s) event={ev['year']} "
          f"intro={ev.get('lines')} hl={ev.get('highlight_states')} "
          f"rulers={rulers}", flush=True)
    if year in CROPS:
        cx, cy = proj(*CROPS[year])
        box = (int(cx - 260), int(cy - 200), int(cx + 260), int(cy + 200))
        crop = img.crop(box).resize((1040, 800), Image.LANCZOS)
        crop.save(os.path.join(outdir, f"y{year}_crop.png"))
        print(f"  crop centre=({cx:.0f},{cy:.0f})", flush=True)
print("saved to", outdir)
