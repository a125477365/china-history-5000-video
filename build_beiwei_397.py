#!/usr/bin/env python3
"""Add Beiwei's missing 397 intermediate change to dataset/state_polygons.json.

v16 fix (user 2026-11-29 12:18): Beiwei's only change was 439 (unified
north, 146.4 deg^2), so the video kept Beiwei at its 386 founding size
(3.0 deg^2) all the way to 420. In reality Beiwei took most of Later Yan
in 396-397 (Canhepi 395, Bingzhou/Zhongshan 396-397) and was a large
northern state (~70 deg^2) by 397, staying so to 420.

Construction (FULL territory at 397, replacement semantics - see
territories.py: change geometries in the trial range are the full
territory at that year, switched in by the config control map):
    Beiwei_397 = Beiwei386 base + LaterYan384 base + Shanxi province
               - LaterYan397 Liaoxi remnant - SouthernYan (Shandong)
               - NorthernYan (Liaoxi Longcheng)
- LaterYan384 base = Hebei/Liaoning/Shandong/Henan/Beijing/Tianjin
  (province approximation): Beiwei took Later Yan's territory when
  Zhongshan fell (397 Oct).
- Shanxi province: Beiwei took Bingzhou (Jinyang/Taiyuan) in 396 Sep;
  Later Yan base does not include Shanxi, so it is added explicitly.
- minus LaterYan397 remnant (3.29 deg^2, Liaoxi/Longcheng): Murong Bao
  fled there; never Beiwei's.
- minus SouthernYan (Shandong province, 15.85): Southern Yan founded
  398 in Shandong; Beiwei held Shandong only 397-398, and keeping it
  would overlap Southern Yan 398-410 (wrong border + label). So
  Shandong is blank for 1 year (397-398), then Southern Yan's.
- minus NorthernYan (Liaoxi Longcheng, 3.41): Longcheng was the Later
  Yan remnant capital 397-407, then Northern Yan's capital; never
  Beiwei's. (Overlaps the LaterYan397 remnant except Longcheng/
  Shuangta districts, ~0.12 deg^2.)
- Henan province is INCLUDED via Later Yan base (not subtracted):
  Beiwei held northern Henan, and the 439 unification polygon also
  claims Henan whole. Caveat: Henan 397-417 was in fact split
  (Luoyang=Later Qin, Huatai=Murong De until 398, north=Beiwei,
  south=Eastern Jin), but province-level data cannot split it; this
  change follows Later Yan base (whole province), so Henan shows as
  Beiwei's from 397. Later Qin keeps Shaanxi/Gansu/Sichuan
  (109.8 deg^2) and stays clearly visible.
- Liaodong (in Later Yan base's Liaoning province): Beiwei inherited
  Later Yan's claim in 397; Goguryeo took Liaodong in 404 (not drawn
  in the trial), so the candidate overstates Beiwei in Liaodong for
  404-420 by ~5-8 deg^2. Kept: carving it out would need a 404
  change + Goguryeo as a drawn state, and a blank Liaodong would
  look worse. Same coarse convention as Later Yan base.
- No second change 397-420: the Hulao area is inside Henan (already
  in the polygon, so no separate change is needed for it); 410
  Southern Yan fell to Eastern Jin, not Beiwei (NOT attributed to
  Beiwei); no other material Beiwei expansion 397-420. So 397 extent
  == 420 extent at this resolution (~68.7 deg^2). (One source dates
  Beiwei's taking of Hulao/Luoyang/Huatai to 422, beyond the trial;
  either way it is inside the coarse Henan polygon and needs no
  separate change.)

Sources: Wikipedia (zh) "Beiwei attacks Later Yan" (396 Aug-398 Jan:
took Bingzhou, Zhongshan, Yecheng, Xindu, basically pacified Guandong;
Murong Bao fled to Longcheng, Murong De moved south to Huatai),
"Wei Daowu Emperor" (396 took Bingzhou, 397 took Zhongshan, 398
moved capital to Pingcheng), jendow.com.tw "Beiwei" (Beiwei took
Hulao/Luoyang/Huatai in 422, beyond the trial; destroyed Northern Yan
436, unified the north 439).

Sliver cleanup: the raw union/difference leaves 222 hairline slivers
(total 0.041 deg^2) along province/county boundaries. Parts < 0.1
deg^2 are dropped; the 2 real parts are kept: main 68.198 + Daidi
exclave 0.503 (Inner Mongolia Shengle, the 386 base's northwestern
counties, detached by the Hohhot gap in the base's county list).
"""
import json, os, sys

from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from territories import _load_provinces

BASE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(BASE, "dataset", "state_polygons.json")
MIN_PART = 0.1  # drop boundary slivers below this; keeps the 0.503 Daidi exclave


def clean_parts(geom):
    """Keep only parts >= MIN_PART deg^2 (drop difference slivers)."""
    parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    keep = [p for p in parts if p.area >= MIN_PART]
    assert keep, "all parts dropped!"
    g = unary_union(keep)
    return make_valid(g)


def main():
    provinces = _load_provinces()
    with open(PATH, encoding="utf-8") as f:
        data = json.load(f)
    by = {(s["name"], s["start"]): s for s in data["states"]}

    def geom_of(name, start, change_year=None):
        s = by[(name, start)]
        if change_year is None:
            return shape(s["geometry"])
        for c in s.get("changes", []):
            if c["year"] == change_year:
                return shape(c["geometry"])
        raise KeyError(f"{name} {start} change {change_year}")

    beiwei_base = geom_of("北魏", 386)
    houyan_base = geom_of("后燕", 384)
    houyan_397 = geom_of("后燕", 384, 397)
    nanyan = geom_of("南燕", 398)
    beiyan = geom_of("北燕", 407)

    raw = unary_union([beiwei_base, houyan_base, provinces["山西省"]])
    raw = raw.difference(houyan_397).difference(nanyan).difference(beiyan)
    cand = clean_parts(make_valid(raw))
    assert cand.is_valid and not cand.is_empty
    print(f"Beiwei_397: area {cand.area:.2f} deg^2, bounds "
          f"{tuple(round(x, 2) for x in cand.bounds)}, type {cand.geom_type}, "
          f"parts {len(list(cand.geoms)) if cand.geom_type == 'MultiPolygon' else 1}")
    assert 60 <= cand.area <= 80, f"area {cand.area:.2f} outside 60-80 range!"
    # the 386 base must be fully inside the 397 territory
    assert beiwei_base.difference(cand).area < 1e-6, "base not inside 397!"
    # the 397 territory must overlap the 439 change heavily but is not identical
    ch439 = geom_of("北魏", 386, 439)
    print(f"Beiwei 439 change: area {ch439.area:.2f}; "
          f"397∩439 {cand.intersection(ch439).area:.2f}; "
          f"397-439 (Liaodong/NE Hebei) {cand.difference(ch439).area:.2f}; "
          f"439-397 (new conquests) {ch439.difference(cand).area:.2f}")

    entry = by[("北魏", 386)]
    assert all(c["year"] != 397 for c in entry["changes"]), "397 already present!"
    entry["changes"] = sorted(
        entry["changes"] + [{"year": 397, "geometry": mapping(cand)}],
        key=lambda c: c["year"])
    entry["note"] = entry["note"] + (
        " 【变化 397】397年拓跋珪攻克中山，后燕退守辽西，北魏尽取后燕"
        "故地：北魏386基底 ∪ 后燕384基底（河北/辽宁/山东/河南/京津）"
        " ∪ 山西省（396年取并州，后燕基底不含山西） − 后燕397辽西余部"
        "（3.29平方度，慕容宝所据） − 南燕（山东省；南燕398年立于山东，"
        "北魏仅据山东397-398年，为避与南燕398-410年重叠不计入，山东留白"
        "一年） − 北燕（辽西龙城，397-407年为后燕余部都城，407年后为北燕"
        "都城，从未属北魏）。面积68.70平方度（主块68.20＋代地飞地0.50，"
        "已去边界碎屑<0.1平方度）。来源：维基百科《北魏攻后燕之战》"
        "《魏道武帝》（396年取并州，397年取中山，基本平定关东，慕容宝逃"
        "龙城，慕容德南迁滑台，398年徙都平城）。注：397-417年河南实为"
        "后秦（洛阳）/慕容德（滑台至398）/北魏（北部）/东晋（南部）分据，"
        "省级数据无法切分，本变化按后燕基底全省计入，河南自397年起以北魏"
        "色显示；辽东404年后为高句丽（试片未绘），本变化仍按后燕基底计入，"
        "404-420年高估约5-8平方度。397至420年无进一步大扩张（虎牢一带已"
        "在河南粗 polygon 内，无需单列；410年南燕亡于东晋，不属北魏），故397年疆域"
        "即420年疆域，无需第二变化。")
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote", PATH)


if __name__ == "__main__":
    main()
