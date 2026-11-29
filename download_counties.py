#!/usr/bin/env python3
"""Download county-level boundary GeoJSON for all of China from DataV GeoAtlas.

DataV GeoAtlas pattern:
- Province _full.json (e.g. 370000_full.json) lists that province's prefectures.
- Prefecture _full.json (e.g. 370100_full.json) lists that prefecture's counties.
- So: fetch all province files -> collect prefecture adcodes -> fetch each
  prefecture file -> merge all counties into one GeoJSON.

Output: china_counties_all.json (FeatureCollection of all county-level polygons).
"""
import json, os, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE, "counties")
os.makedirs(OUT_DIR, exist_ok=True)

PROVINCES = [
    110000, 120000, 130000, 140000, 150000, 210000, 220000, 230000,
    310000, 320000, 330000, 340000, 350000, 360000, 370000, 410000,
    420000, 430000, 440000, 450000, 460000, 500000, 510000, 520000,
    530000, 540000, 610000, 620000, 630000, 640000, 650000, 710000,
    810000, 820000,
]

def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return True  # cached
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        with open(dest, "wb") as f:
            f.write(data)
        return True
    except Exception as e:
        print(f"  FAIL {url}: {e}")
        return False

# Step 1: province files -> prefecture adcodes
prefectures = []  # (adcode, name)
for pc in PROVINCES:
    dest = os.path.join(OUT_DIR, f"prov_{pc}_full.json")
    ok = fetch(f"https://geo.datav.aliyun.com/areas_v3/bound/{pc}_full.json", dest)
    if not ok:
        continue
    try:
        d = json.load(open(dest, encoding="utf-8"))
    except Exception as e:
        print(f"  bad json {dest}: {e}")
        continue
    for f in d.get("features", []):
        props = f.get("properties", {})
        adcode = props.get("adcode")
        name = props.get("name")
        if adcode and name:
            prefectures.append((adcode, name))
    time.sleep(0.2)

print(f"found {len(prefectures)} prefectures")
json.dump(prefectures, open(os.path.join(OUT_DIR, "prefectures.json"), "w", encoding="utf-8"), ensure_ascii=False)

# Step 2: each prefecture file -> counties
all_features = []
for adcode, name in prefectures:
    dest = os.path.join(OUT_DIR, f"pref_{adcode}_full.json")
    ok = fetch(f"https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json", dest)
    if not ok:
        print(f"  skip prefecture {adcode} {name}")
        continue
    try:
        d = json.load(open(dest, encoding="utf-8"))
    except Exception as e:
        print(f"  bad json {dest}: {e}")
        continue
    feats = d.get("features", [])
    all_features.extend(feats)
    time.sleep(0.1)

print(f"total county features: {len(all_features)}")
merged = {"type": "FeatureCollection", "features": all_features}
out = os.path.join(BASE, "china_counties_all.json")
json.dump(merged, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(f"wrote {out} ({os.path.getsize(out)/1024/1024:.1f} MB)")
# sanity: check a few known counties
names = {f["properties"].get("name") for f in all_features}
for want in ["章丘区", "淄博市", "洛阳市", "成都市", "建邺区"]:
    print(f"  {want}: {'YES' if want in names else 'no'}")
