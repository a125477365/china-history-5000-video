#!/usr/bin/env python3
import json, glob
from collections import Counter

allf = []
odd = []
for f in sorted(glob.glob("/home/hatch/workspace/vibe-knowledge/china-history-5000/counties/*.json")):
    d = json.load(open(f))
    feats = d["features"] if isinstance(d, dict) else d
    for ft in feats:
        if isinstance(ft, dict) and "properties" in ft:
            allf.append((f.split("/")[-1], ft))
        else:
            odd.append((f.split("/")[-1], type(ft).__name__, str(ft)[:120]))
print("total features:", len(allf), "odd entries:", len(odd))
for o in odd[:10]:
    print("ODD:", o)
print("levels:", Counter(ft["properties"].get("level") for _, ft in allf))
dist = [ft for _, ft in allf if ft["properties"].get("level") == "district"]
print("district:", len(dist), "unique adcodes:", len(set(ft["properties"]["adcode"] for ft in dist)))
city = [ft for _, ft in allf if ft["properties"].get("level") == "city"]
print("city:", len(city), "unique names:", len(set(ft["properties"]["name"] for ft in city)))
old = json.load(open("/home/hatch/workspace/vibe-knowledge/china-history-5000/china_counties_all.json"))["features"]
old_ad = set(f["properties"]["adcode"] for f in old)
new_ad = set(ft["properties"]["adcode"] for ft in dist)
print("in pref-files but NOT in china_counties_all:", len(new_ad - old_ad))
for ft in sorted([x for x in dist if x["properties"]["adcode"] not in old_ad], key=lambda x: x["properties"]["adcode"]):
    print("  MISSING-IN-OLD:", ft["properties"]["adcode"], ft["properties"]["name"])
print("in china_counties_all but NOT in pref-files:", len(old_ad - new_ad))
for nm in ["肃北蒙古族自治县", "阿克塞哈萨克族自治县", "仙桃市", "天门市", "潜江市",
           "江陵区", "蓟州区", "宝坻区", "武清区", "大厂回族自治县", "嘉峪关市",
           "儋州市", "文昌市", "琼海市", "神农架林区", "三沙市"]:
    hits = [ft for ft in dist if ft["properties"]["name"] == nm]
    print(nm, "->", [h["properties"]["adcode"] for h in hits] or "NOT FOUND")
# also check city-level names
for nm in ["宜昌市", "长沙市", "沧州市", "嘉峪关市", "吴忠市", "榆林市", "海口市", "三亚市"]:
    hits = [ft for ft in city if ft["properties"]["name"] == nm]
    print("CITY", nm, "->", [(h["properties"]["adcode"], h["properties"].get("level")) for h in hits] or "NOT FOUND")
