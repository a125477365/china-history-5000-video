"""Smoke frames for the 2026-12-01 fixes (user decisions):
  -256  intro rewritten: 秦灭西周国，周赧王去世 (was 秦灭东周);
        panel still 东周 25 kings, highlight still ['东周'] (NOT changed —
        task assumed highlight was 秦国, actual value is 东周; flagged).
  1636  intro rewritten: 皇太极改国号为清 (was 皇太极建立清朝);
        panel 清, highlight ['清'].
  1640  KEY: Ming-Qing coexistence — timeline must show BOTH 明 and 清
        bands; map must show BOTH territories (明 pink [204,134,187],
        清 teal [11,173,158]) without overlap.
  1644  regression: intro 李自成攻入北京，明朝灭亡 unchanged.
Saves to smoke_fix1201/ in the project dir. Run: python3 smoke_fix1201.py
"""
import json, os, sys, time

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, "
      f"{len(cfg['events'])} events", flush=True)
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


MING = np.array([204, 134, 187])   # 明 pink
QING = np.array([11, 173, 158])    # 清 teal

outdir = os.path.join(BASE, "smoke_fix1201")
os.makedirs(outdir, exist_ok=True)
for year in (-256, 1636, 1640, 1644):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB")).astype(int)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"lines={ev['lines']} rulers={rulers}", flush=True)
    if year == 1640:
        # Timeline band region (TY 860-980): both colours must appear exact.
        band = a[860:980, :, :]
        ming_band = int(((band == MING).all(axis=2)).sum())
        qing_band = int(((band == QING).all(axis=2)).sum())
        # Map region (y 100-800): 清 highlighted -> exact teal present;
        # 明 dimmed -> pinkish pixels within tolerance.
        m = a[100:800, :, :]
        qing_map = int(((m == QING).all(axis=2)).sum())
        pinkish = ((m[:, :, 0] > 150) & (m[:, :, 0] < 230)
                   & (m[:, :, 1] > 80) & (m[:, :, 1] < 170)
                   & (m[:, :, 2] > 150) & (m[:, :, 2] < 220))
        ming_map = int(pinkish.sum())
        print(f"  1640 bands: 明 exact px={ming_band}, 清 exact px={qing_band}",
              flush=True)
        print(f"  1640 map: 清 exact teal px={qing_map}, "
              f"明 pinkish px={ming_map}", flush=True)
print("saved to", outdir)
