"""Probe (throwaway): measure real ink boxes of ruler panels per
zone geometry, to decide the third-slot layout for seg 4 / seg 11.
Prints, per state: rows/ncols/span + ink bbox in each candidate zone.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from timeline_engine import Engine

BASE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(BASE, "full_video_v1_config.json"),
                     encoding="utf-8"))
eng = Engine(cfg)

ZONES = {
    "left-full":  (40, 890, 890, 40),
    "left-first": (40, 465, 465, 40),
    "left-second": (465, 890, 890, 465),
    "right-full": (1450, 1880, 1912, 1360),
}
STATES = ["赵国", "魏国", "韩国", "西周", "燕国", "齐国"]
for st in STATES:
    span = eng._panel_span_for(st)
    entry = eng.rulers.get(st, {})
    rows = sum(len(str(r["reign"]).split(",")) for r in entry.get("rulers", []))
    print(f"{st}: rows={rows} span(y)={span} height={span[1]-span[0]}")
    for zn, geom in ZONES.items():
        img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        eng.draw_ruler_panel(d, st, *geom)
        bb = img.getbbox()
        if bb is None:
            print(f"  {zn}: (no ink)")
        else:
            print(f"  {zn}: ink x {bb[0]}..{bb[2]} (w {bb[2]-bb[0]}) "
                  f"y {bb[1]}..{bb[3]}")
