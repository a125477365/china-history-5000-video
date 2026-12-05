#!/usr/bin/env python3
"""Bigfix exploration: print base/change areas for all states relevant to the bigfix."""
import json, sys
from shapely.geometry import shape

BASE = "/home/hatch/workspace/vibe-knowledge/china-history-5000"
with open(f"{BASE}/dataset/state_polygons.json", encoding="utf-8") as f:
    data = json.load(f)

NAMES = ["唐朝","前赵","后赵","后燕","赵国","大西","秦国","魏国","韩国","楚国",
         "前凉","后秦","东晋","北魏","刘宋","南齐","梁","南宋","西汉","明郑",
         "中华民国","晋","后梁","后晋","后汉","后周","辽","前蜀","晋系","奉系",
         "国民军","西周国","东周国","太平天国","皖系","中华苏维埃","西楚","汉",
         "后凉","北燕","成汉","南越","台湾民主国","清","明","元"]
by = {}
for s in data["states"]:
    by.setdefault(s["name"], []).append(s)
for nm in NAMES:
    for s in by.get(nm, []):
        base = shape(s["geometry"]) if s.get("geometry") else None
        ch = {}
        for c in s.get("changes", []):
            g = shape(c["geometry"])
            ch[c["year"]] = round(g.area, 2)
        print(f"{nm} [{s['start']}..{s['end']}] kind={s.get('kind')} base={round(base.area,2) if base else None} changes={ch}")
print("total states:", data["total"], "len:", len(data["states"]))
# duplicates check
from collections import Counter
print("dup names:", [k for k,v in Counter(s['name'] for s in data['states']).items() if v>1])
