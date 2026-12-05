"""Taiwan geo-label + 1912 no-panel smoke frames.

User decisions 2026-12-01 (evening):
- Taiwan island shows its own verified name per
  dataset/taiwan_geo_labels.json (夷洲 230-280, 琉球 1291-1368,
  东番 1603-1683, 台湾 1684-1894); all other years blank, and
  1895-1945 blank with the 日本（台湾）/台湾民主国 map labels
  suppressed in the engine.
- The 1912 segment introduces 中华民国 but shows NO ruler panel
  (segments[-1].rulers is None in the regenerated config); the
  1864 segment (panel 清) is the control that panels still work.

Saves full frames + Taiwan crops (+ panel-zone crops for 1912/1864)
to smoke_taiwan_minguo/. Run: python3 smoke_taiwan_minguo.py
"""
import json, os, sys, time

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine, proj

with open(os.path.join(BASE, "full_video_v1_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

print(f"config: {len(cfg['segments'])} segments, "
      f"{len(cfg['events'])} events", flush=True)
print(f"last segment rulers: {cfg['segments'][-1]['rulers']!r} "
      f"(expect None); final_hold rulers: "
      f"{cfg.get('final_hold', {}).get('rulers')!r} (expect None)",
      flush=True)
t0 = time.time()
eng = Engine(cfg)
print(f"Engine init: {time.time()-t0:.1f}s", flush=True)
print(f"taiwan geo labels loaded: {eng._taiwan_geo_labels}", flush=True)
anchor = eng._taiwan_anchor_geom()
print(f"taiwan anchor (ax, ay, bx0, by0, bx1, by1): "
      f"{None if anchor is None else anchor[:6]}", flush=True)

events_by_year = {e["year"]: e for e in cfg["events"]}


def event_for_year(year):
    for s in cfg["segments"]:
        if s["start"] <= year < s["end"]:
            return events_by_year[s["event_year"]], s.get("rulers")
    hold = cfg.get("final_hold", {})
    return (events_by_year[hold["event_year"]], hold.get("rulers"))


# Instrument the panel draw: record which segments actually draw one.
panel_calls = []
_orig_panel = eng.draw_ruler_panel


def _recording_panel(d, rulers_state):
    panel_calls.append(rulers_state)
    return _orig_panel(d, rulers_state)


eng.draw_ruler_panel = _recording_panel

# (year, expected geo label or None, expect panel?)
CASES = [
    (250, "夷洲", True),    # 230-280
    (400, None, True),      # 281-606 blank
    (700, None, True),      # 607-1290 流求 blank (unresolved)
    (1300, "琉球", True),   # 1291-1368
    (1500, None, True),     # 1369-1602 blank
    (1650, "东番", True),   # 1603-1683
    (1700, "台湾", True),   # 1684-1894
    (1864, None, True),     # control: panel 清 must draw
    (1895, None, True),     # 1895-1945 blank + suppressed
    (1900, None, True),     # 1895-1945 blank + suppressed
    (1912, None, False),    # 1912: blank + NO panel
]

outdir = os.path.join(BASE, "smoke_taiwan_minguo")
os.makedirs(outdir, exist_ok=True)

# Optional CLI filter: `python3 smoke_taiwan_minguo.py 250 1300`
# renders only those years (the Engine init alone is ~5 min and the
# box OOMs when sibling agents run heavy jobs concurrently, so the
# set is split into batches).
if len(sys.argv) > 1:
    _want = {int(a) for a in sys.argv[1:]}
    CASES = [c for c in CASES if c[0] in _want]
    print(f"filtered to years: {sorted(_want)}", flush=True)

# Taiwan crop box (lon 118.5-123.5, lat 21-26.5) + panel zone crop.
_cx0, _cy1 = proj(118.5, 26.5)
_cx1, _cy0 = proj(123.5, 21.0)
TW_BOX = (int(_cx0) - 40, int(_cy1) - 40, int(_cx1) + 40, int(_cy0) + 40)
PANEL_BOX = (1340, 170, 1912, 710)
print(f"taiwan crop box: {TW_BOX}", flush=True)

results = []
for year, expected_geo, expect_panel in CASES:
    t1 = time.time()
    panel_calls.clear()
    ev, rulers = event_for_year(year)
    img = eng.render_frame(float(year), ev, rulers)
    img.save(os.path.join(outdir, f"y{year}.png"))
    img.crop(TW_BOX).save(os.path.join(outdir, f"crop_taiwan_{year}.png"))
    img.crop(PANEL_BOX).save(
        os.path.join(outdir, f"crop_panel_{year}.png"))
    # Placed label commands for THIS frame (cache hit from the render
    # above): look for the geo label and any 日本/台湾民主国 label.
    hl = frozenset(ev.get("highlight_states") or [])
    cmds = eng._get_placed_labels(float(year), hl, tuple(ev["lines"]))
    placed_geo = [c for c in cmds if c[0] == "text"
                  and expected_geo is not None and c[3] == expected_geo]
    bad_labels = [c for c in cmds if c[0] == "text"
                  and (c[3].startswith("日本") or c[3] == "台湾民主国")]
    panel_ok = (len(panel_calls) > 0) == expect_panel
    geo_ok = (len(placed_geo) > 0) == (expected_geo is not None)
    ok = panel_ok and geo_ok and not bad_labels
    results.append(ok)
    print(f"year {year} ({time.time()-t1:.1f}s): event={ev['year']} "
          f"rulers={rulers} panel_calls={panel_calls} "
          f"geo_expected={expected_geo!r} geo_placed={placed_geo} "
          f"bad_labels={bad_labels} -> {'PASS' if ok else 'FAIL'}",
          flush=True)

print(f"saved to {outdir}: "
      f"{sum(results)}/{len(results)} cases PASS", flush=True)
