"""Smoke frames for the 2026-12-01 execution task:
  -256  highlight -> ['秦国'] (panel still 东周 25 kings); intro
        '秦灭西周国，周赧王去世'. 洛阳 (西周国故地) must be 秦 colour.
  -250  巩一带 (东周国, map-only) must show the name '东周国';
        巩义 fill is 韩国 (dimmed, 秦 highlighted in this segment).
  -248  巩一带 must be 秦 colour (秦 -249 change adds 东周国).
  1640  period title must read '明末清初时期中国地图'; 明/清 bands
        both present.
  1851  太平天国 founding: band + intro + panel (洪秀全).
  1855  太平天国 band present (1853-change territory); 武昌 probe.
  1864  太平天国 fall: intro + panel 清.
Saves to smoke_zhou1201/. Run: python3 smoke_zhou1201.py
Pixel probes use the linear projection lon 60-149 -> x 0-1920,
lat 55-5 -> y 0-1080.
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
colors = {k: np.array(v) for k, v in cfg["colors"].items()}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


def px(a, x, y):
    return tuple(int(v) for v in a[y, x])


outdir = os.path.join(BASE, "smoke_zhou1201")
os.makedirs(outdir, exist_ok=True)
for year in (-256, -250, -248, 1640, 1851, 1855, 1864):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB")).astype(int)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"lines={ev['lines']} highlight={ev['highlight_states']} "
          f"rulers={rulers}", flush=True)
    if year == -256:
        print(f"  洛阳 probe (1121,450) = {px(a, 1121, 450)} "
              f"(秦 exact {tuple(colors['秦国'])})", flush=True)
        print(f"  巩义 probe (1142,439) = {px(a, 1142, 439)} "
              f"(韩国 exact {tuple(colors['韩国'])}, dimmed expected)",
              flush=True)
        m = a[100:800, :, :]
        print(f"  秦 exact px in map: "
              f"{int(((m == colors['秦国']).all(axis=2)).sum())}",
              flush=True)
    if year == -250:
        print(f"  巩义 probe (1142,439) = {px(a, 1142, 439)} "
              f"(韩国 dimmed, not 秦 exact)", flush=True)
    if year == -248:
        print(f"  巩义 probe (1142,439) = {px(a, 1142, 439)} "
              f"(秦 exact {tuple(colors['秦国'])})", flush=True)
    if year == 1640:
        band = a[860:980, :, :]
        print(f"  bands: 明 exact px="
              f"{int(((band == colors['明']).all(axis=2)).sum())}, "
              f"清 exact px="
              f"{int(((band == colors['清']).all(axis=2)).sum())}",
              flush=True)
    if year in (1851, 1855, 1864):
        band = a[860:980, :, :]
        print(f"  太平天国 band exact px="
              f"{int(((band == colors['太平天国']).all(axis=2)).sum())}",
              flush=True)
    if year == 1851:
        print(f"  金田 probe (1081,679) = {px(a, 1081, 679)} "
              f"(太平天国 exact {tuple(colors['太平天国'])})", flush=True)
    if year == 1855:
        print(f"  武昌 probe (1172,528) = {px(a, 1172, 528)} "
              f"(太平天国 exact {tuple(colors['太平天国'])})", flush=True)
    if year == 1864:
        print(f"  天京 probe (1268,496) = {px(a, 1268, 496)} "
              f"(太平天国 exact {tuple(colors['太平天国'])})", flush=True)
        m = a[100:800, :, :]
        print(f"  清 exact px in map: "
              f"{int(((m == colors['清']).all(axis=2)).sum())}",
              flush=True)
print("saved to", outdir)
