"""Smoke frames + point/visibility verification for the map three questions
(2026-12-03 fix). Renders 1690, 1790, 1911, 1912, 1171, 1276 into
smoke_map_three_q/ and samples pixels (21x21 window mode, to defeat
event-text / label glyph contamination at single pixels).
Also runs data-level point-ownership tests (merged_states + state_polygons)
and engine visible-geometry checks (outer Mongolia vs Qing at Kulun).
Run: python3 smoke_map_three_q.py  (Engine init ~2 min)
"""
import json, os, sys, time
from collections import Counter

import numpy as np
from PIL import Image
from shapely.geometry import Point

BASE = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
sys.path.insert(0, BASE)

# ---------- data-level point ownership (verify_bigfix_points.py logic) ----
poly = json.load(open(os.path.join(BASE, 'dataset/state_polygons.json')))
merged = json.load(open(os.path.join(BASE, 'merged_states.json')))
pol = {(e['name'], e['start'], e['end']): e for e in poly['states']}

def geom_at(use, y):
    key = tuple(use['source_key'])
    e = pol.get(key)
    if e is None:
        return None
    from shapely.geometry import shape
    g = shape(e['geometry']) if e.get('geometry') else None
    ch = {c['year']: c['geometry'] for c in e.get('changes', [])}
    for cy in sorted(use.get('changes_used', [])):
        if cy <= y and cy in ch:
            g = shape(ch[cy])
    return g

def owners(lon, lat, y):
    pt = Point(lon, lat)
    out = []
    for s in merged['states']:
        if not any((a <= y < b) or (a == b == y) for a, b in s['intervals']):
            continue
        for use in s.get('polygons', {}).get('use', []):
            g = geom_at(use, y)
            if g is not None and g.contains(pt):
                out.append(s['name'])
                break
    return out

CASES = [
    # Q1: 库伦
    (106.92, 47.92, 1690, [], 'Q1 库伦 1690 空白'),
    (106.92, 47.92, 1691, ['清'], 'Q1 库伦 1691 清'),
    (106.92, 47.92, 1790, ['清'], 'Q1 库伦 1790 清'),
    (106.92, 47.92, 1910, ['清'], 'Q1 库伦 1910 清'),
    (106.92, 47.92, 1911, ['清', '外蒙古'], 'Q1 库伦 1911 清+外蒙古双重 (CLIP 后外蒙古在上, 见终报)'),
    (106.92, 47.92, 1912, ['清', '外蒙古'], 'Q1 库伦 1912 清+外蒙古双重'),
    # Q2: 七省中心 1911/1912 (清 + 各自军阀 map-only 条目)
    (108.79, 23.82, 1911, ['清', '桂系'], 'Q2 桂心 1911 清+桂系'),
    (101.49, 24.97, 1911, ['清', '滇系'], 'Q2 滇心 1911 清+滇系'),
    (113.42, 23.31, 1911, ['清', '粤系'], 'Q2 粤心 1911 清+粤系'),
    (106.88, 26.81, 1911, ['清', '黔系'], 'Q2 黔心 1911 清+黔系'),
    (111.71, 27.61, 1911, ['清', '湘系'], 'Q2 湘心 1911 清+湘系'),
    (108.87, 35.19, 1911, ['清', '陕系'], 'Q2 陕心 1911 清+陕系'),
    (112.30, 37.57, 1911, ['清', '晋系'], 'Q2 晋心 1911 清+晋系'),
    (108.79, 23.82, 1912, ['清', '桂系'], 'Q2 桂心 1912 清+桂系'),
    (101.49, 24.97, 1912, ['清', '滇系'], 'Q2 滇心 1912 清+滇系'),
    # Q3: 澎湖 / 台湾六点 / 钓彭 / 海口
    (119.57, 23.57, 1127, [], 'Q3 澎湖 1127 OUT'),
    (119.57, 23.57, 1150, [], 'Q3 澎湖 1150 OUT'),
    (119.57, 23.57, 1171, ['南宋'], 'Q3 澎湖 1171 南宋'),
    (119.57, 23.57, 1180, ['南宋'], 'Q3 澎湖 1180 南宋'),
    (119.57, 23.57, 1276, ['南宋'], 'Q3 澎湖 1276 南宋'),
    (121.56, 25.03, 1150, [], 'Q3 台北 1150 OUT'),
    (121.56, 25.03, 1200, [], 'Q3 台北 1200 OUT'),
    (120.68, 24.14, 1180, [], 'Q3 台中 1180 OUT'),
    (120.20, 22.99, 1180, [], 'Q3 台南 1180 OUT'),
    (120.31, 22.63, 1180, [], 'Q3 高雄 1180 OUT'),
    (121.60, 23.97, 1180, [], 'Q3 花莲 1180 OUT'),
    (121.15, 22.75, 1180, [], 'Q3 台东 1180 OUT'),
    (123.48, 25.74, 1180, [], 'Q3 钓鱼岛 1180 OUT'),
    (122.06, 25.63, 1180, [], 'Q3 彭佳屿 1180 OUT'),
    (110.35, 20.02, 1150, ['南宋'], 'Q3 海口 1150 南宋'),
    (110.35, 20.02, 1200, ['南宋'], 'Q3 海口 1200 南宋'),
]
print("== point ownership (data level) ==")
npass = nfail = 0
for lon, lat, y, exp, label in CASES:
    got = owners(lon, lat, y)
    ok = sorted(got) == sorted(exp)
    npass += ok
    nfail += (not ok)
    print(('PASS' if ok else 'FAIL'), f'{label}: got={got} exp={exp}')
print(f'--- {npass} pass, {nfail} fail ---')

# ---------- smoke frames ----------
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

POINTS = {
    "库伦": (106.92, 47.92),
    "桂心": (108.79, 23.82), "滇心": (101.49, 24.97), "粤心": (113.42, 23.31),
    "黔心": (106.88, 26.81), "湘心": (111.71, 27.61), "陕心": (108.87, 35.19),
    "晋心": (112.30, 37.57),
    "澎湖": (119.57, 23.57), "台北": (121.56, 25.03), "海口": (110.35, 20.02),
}

def window_mode(a, x, y, r=10):
    x0, x1 = max(0, x - r), min(a.shape[1], x + r + 1)
    y0, y1 = max(0, y - r), min(a.shape[0], y + r + 1)
    px = a[y0:y1, x0:x1].reshape(-1, 3)
    c = Counter(map(tuple, px.tolist()))
    return c.most_common(3)

outdir = os.path.join(BASE, "smoke_map_three_q")
os.makedirs(outdir, exist_ok=True)
for year in (1690, 1790, 1911, 1912, 1171, 1276):
    t1 = time.time()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    a = np.asarray(img.convert("RGB")).astype(int)
    print(f"year {year} ({time.time()-t1:.1f}s) event={ev['year']} hl={ev.get('highlight_states')}", flush=True)
    for name, (lon, lat) in POINTS.items():
        x, y = proj(lon, lat)
        xi, yi = int(round(x)), int(round(y))
        top = window_mode(a, xi, yi)
        print(f"   {name} px=({xi},{yi}) mode={top[0][0]} ({top[0][1]}px) "
              f"next={top[1][0]} ({top[1][1]}px)", flush=True)

# ---------- engine visible-geometry check at 库伦 ----------
print("== engine visible owner at 库伦 (vis_geoms) ==")
for year, hl in ((1790, frozenset(['明'])), (1911, frozenset(['太平天国', '清'])),
                 (1912, frozenset(['清']))):
    by_state, vis_geoms, vis_masks, key_fill, clipped = eng._get_vis_data(year, hl)
    pt = Point(106.92, 47.92)
    vis_owners = [s for s, g in vis_geoms.items() if g.contains(pt)]
    print(f"  {year}: visible owners={vis_owners} (清 clipped: {'清' in clipped})")
print("saved to", outdir)
