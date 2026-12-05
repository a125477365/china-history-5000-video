#!/usr/bin/env python3
"""Phase 2 smoke frames (v3 fix verification, 2026-12-04).

One Engine init, many mid-segment frames rendered exactly as the film
would show them: (year, segment event, segment rulers panel).
Usage: python3 smoke_phase2.py [outdir]   (default: smoke_phase2)
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "smoke_phase2")
os.makedirs(OUT, exist_ok=True)

# (render year, note) — segment/event/rulers resolved from config.
# Rerun 2026-12-04 23:58: first run died at y1670 in a runtime restart;
# boundary years (-1040, -206, 1616, 1644, 1912) are re-rendered with the
# fixed half-open seg_for (first run used the closing segment).
TARGETS = [
    (-1040, "bei-yong"),      # 邶/鄘 labels
    (1616, "houjin-1616"),    # 后金建立
    (1644, "1644"),           # 1644 清面板 + 17字介绍
    (1684, "taiwan-hainan-1684"),  # 台湾清绿 + 海南留白 + 澎湖
    (1895, "taiwan-1895"),    # 台湾 日本占领标签
    (1912, "1912"),           # 1912 高亮只剩清
    (300, "gaogouli-fuyu-300"),    # 高句丽/夫余标签
    (550, "dongxiwei-beiqi-550"),  # 东魏/西魏/北齐标签
    (-1800, "panel-xia"),     # 夏 面板标题
    (-1300, "panel-shang"),   # 商 面板标题
    (-1044, "panel-zhou"),    # 周 面板标题
    (-206, "panel-han"),      # -206 汉 面板标题
]

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
print("engine ready", flush=True)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    # segments are half-open [start, end); the final 1912 segment is
    # zero-length and owns its own year.
    for s in segs:
        if s["start"] == s["end"] == year:
            return s
    for s in segs:
        if s["start"] <= year < s["end"]:
            return s
    return None

for year, tag in TARGETS:
    s = seg_for(year)
    assert s is not None, year
    ev = events[s["event_year"]]
    img = eng.render_frame(float(year), ev, s["rulers"])
    out = os.path.join(OUT, f"y{year}-{tag}.png")
    img.save(out)
    print("saved", out, img.size, "seg", s["event_year"], "rulers", s["rulers"], flush=True)
print("done")
