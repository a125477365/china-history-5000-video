import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else '/home/hatch/workspace/vibe-knowledge/china-history-5000'
sys.path.insert(0, BASE)
from territories import _full_video_data
from shapely.geometry import Point
from timeline_engine import proj
from PIL import Image

d = _full_video_data()
geoms = d['geometries']; control = d['control']
print("regions:", len(geoms))

PTS = {
 "Luoyang 洛阳": (112.45, 34.62),
 "Chang'an 长安": (108.94, 34.34),
 "Kaifeng 开封": (114.35, 34.55),
 "Jinan 济南": (117.0, 36.65),
 "Handan 邯郸": (114.54, 36.61),
 "Xuzhou 徐州": (117.18, 34.26),
 "Beijing 北京": (116.41, 39.90),
 "Zhangye 张掖": (100.45, 38.93),
 "Liaoxi 辽西/义县": (121.23, 41.53),
 "Jianye 建业/南京": (118.80, 32.06),
 "Yinping 阴平/文县": (104.68, 32.94),
 "Ni 郳/滕州": (117.42, 34.90),
 "Quan 权/荆门": (112.20, 30.98),
 "Bei 邶/汤阴": (114.36, 36.06),
 "Yong 鄘/新乡": (113.93, 35.30),
 "Almaliq 阿力麻里": (80.90, 44.05),
 "Wuqia 乌恰": (74.00, 39.70),
 "Kashgar 喀什": (75.99, 39.47),
 "Taiwan 台北": (121.56, 25.03),
 "Penghu 澎湖": (119.57, 23.57),
 "Hainan 海南/海口": (110.32, 20.03),
}
YEARS = [-1040, -800, -690, 477, 240, 383, 390, 423, 426, 436, 385, 397, 1290]
for y in YEARS:
    owners = []
    for name,(lon,lat) in PTS.items():
        pt = Point(lon,lat)
        hits = [rk for rk,g in geoms.items() if g.contains(pt)]
        # control: which of the hits is active at year y
        active = None
        for rk in hits:
            for s,e,st in control.get(rk, []):
                if s <= y < e:
                    active = (rk, st); break
            if active: break
        if y in (-1040,-800,-690,477,240,383,390,423,426,436,385,397,1290):
            pass
        owners.append((name, active[1] if active else ("BARE" if not hits else "hits-inactive:"+",".join(hits[:3]))))
    print(f"--- year {y} ---")
    for name, o in owners:
        print(f"  {name}: {o}")
