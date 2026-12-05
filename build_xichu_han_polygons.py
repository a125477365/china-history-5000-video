#!/usr/bin/env python3
"""Build base polygons for 西楚 and 汉 (-206..-202) from county data.

Historical basis (approximate, same standard as the audit's 80
"approximate" states — county-level union of the core territory):

  西楚 (项羽, 都彭城今徐州): 梁、楚九郡，约今江苏北部、安徽北部、
  河南东部、山东南部一带。取整地市：徐州、宿迁、淮安、连云港
  (江苏), 宿州、淮北、亳州、阜阳、蚌埠、淮南 (安徽), 商丘、周口
  (河南), 菏泽、枣庄 (山东)；另取济宁南部四县 (微山、鱼台、金乡、
  嘉祥 — 薛郡一带)、临沂郯城县 (东海郡治)、六安东部四区县
  (金安、裕安、霍邱、舒城)。不取开封/洛阳 (前206年属河南国/韩，
  归属不明) 与临沂其余各县 (齐地，属田都/田安)。
  秦朝 (-221..-207) 已亡，齐国 (-1046..-221) 已亡，无时间重叠；
  -206..-202 同时活着的他国 (夜郎、滇国、南越等) 均在西南/岭南，
  无交叠。

  汉 (刘邦, 都南郑今汉中): 巴、蜀、汉中三郡，约今陕西南部、四川
  盆地、重庆一带。取整地市：汉中、安康 (陕西), 成都、自贡、泸州、
  德阳、绵阳、广元、遂宁、内江、乐山、南充、眉山、宜宾、广安、
  达州、雅安、巴中、资阳 (四川)；重庆无县级数据 (china_counties
  全表无 50 开头 adcode)，用 china_provinces.json 的重庆市省界
  多边形作 proxy (build_polygons.py 的既定做法)。不取攀枝花、
  凉山、阿坝、甘孜 (非巴蜀核心，且与滇国/夜郎交错)。
  与西汉 (-202..9) 基底无时间重叠 (汉止于 -202，西汉始于 -202)；
  夜郎/且兰/滇国等西南小国是地图-only (无填色)，无视觉冲突。

Output: dataset/territory_xichu_han_fixes.json (quanrong format:
{name, start, end, kind, geometry, changes, note}) — to be merged
into dataset/state_polygons.json by merge_xichu_han.py.
Run: python3 build_xichu_han_polygons.py  (refuses to overwrite)
"""
import json, os
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "dataset", "territory_xichu_han_fixes.json")

# adcode prefixes (first 4 digits = prefecture-level city; "50" = 重庆市 proxy)
XICHU_PREFIXES = ["3203", "3213", "3208", "3207",   # 徐州 宿迁 淮安 连云港
                  "3413", "3406", "3416", "3412", "3403", "3404",  # 宿州 淮北 亳州 阜阳 蚌埠 淮南
                  "4114", "4116",   # 商丘 周口
                  "3717", "3704"]   # 菏泽 枣庄
XICHU_NAMED = {  # (adcode prefix, county name) — partial prefectures
    ("3708", "微山县"), ("3708", "鱼台县"), ("3708", "金乡县"),
    ("3708", "嘉祥县"), ("3713", "郯城县"),
    ("3415", "金安区"), ("3415", "裕安区"), ("3415", "霍邱县"),
    ("3415", "舒城县"),
}
HAN_PREFIXES = ["6107", "6109",   # 汉中 安康
                "5101", "5103", "5105", "5106", "5107", "5108",
                "5109", "5110", "5111", "5113", "5114", "5115",
                "5116", "5117", "5118", "5119", "5120"]  # 四川盆地 17 市


def load_counties():
    with open(os.path.join(BASE, "china_counties_all.json"),
              encoding="utf-8") as f:
        feats = json.load(f)["features"]
    by_adcode = {}
    n_repaired = 0
    for ft in feats:
        ad = str(ft["properties"]["adcode"])
        g = shape(ft["geometry"])
        if not g.is_valid or g.is_empty:
            g = make_valid(g)
            n_repaired += 1
        assert g.is_valid and not g.is_empty, f"invalid county {ad}"
        by_adcode[ad] = (ft["properties"]["name"], g)
    print(f"  counties: {n_repaired} invalid geometries repaired via make_valid")
    return by_adcode


def load_province(name):
    with open(os.path.join(BASE, "china_provinces.json"),
              encoding="utf-8") as f:
        for ft in json.load(f)["features"]:
            if ft["properties"].get("name") == name:
                return shape(ft["geometry"])
    raise KeyError(name)


def select(by_adcode, prefixes, named):
    picked = {}
    for ad, (name, g) in by_adcode.items():
        if any(ad.startswith(p) for p in prefixes):
            picked[ad] = (name, g)
        elif (ad[:4], name) in named:
            picked[ad] = (name, g)
    return picked


def clean_union(geoms):
    u = unary_union(list(geoms))
    u = make_valid(u)
    if u.geom_type == "GeometryCollection":
        parts = [p for p in u.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        u = unary_union(parts)
    # drop microscopic slivers (< 0.01 deg2) left by county-boundary
    # repairs — e.g. two 0.00 deg2 specks in the 西楚 union.
    if u.geom_type == "MultiPolygon":
        parts = [p for p in u.geoms if p.area >= 0.01]
        u = unary_union(parts)
    assert u.geom_type in ("Polygon", "MultiPolygon"), u.geom_type
    assert u.is_valid and not u.is_empty
    return u


def main():
    assert not os.path.exists(OUT), f"{OUT} exists — refusing to overwrite"
    by_adcode = load_counties()
    print(f"counties loaded: {len(by_adcode)}")

    # ---- 西楚 ----
    xc = select(by_adcode, XICHU_PREFIXES, XICHU_NAMED)
    print(f"西楚 counties: {len(xc)}")
    # sanity: every wanted prefix actually matched something
    for p in XICHU_PREFIXES:
        assert any(a.startswith(p) for a in xc), f"prefix {p} matched nothing"
    for pref, nm in XICHU_NAMED:
        assert any(a[:4] == pref and n == nm for a, (n, _g) in xc.items()), \
            f"named county {nm} ({pref}) not found"
    xg = clean_union([g for _n, g in xc.values()])
    print(f"西楚 geometry: {xg.geom_type}, area {xg.area:.2f} deg2, "
          f"centroid ({xg.centroid.x:.3f}, {xg.centroid.y:.3f}), "
          f"bounds {[round(v, 2) for v in xg.bounds]}")

    # ---- 汉 ----
    hc = select(by_adcode, HAN_PREFIXES, set())
    print(f"汉 counties (陕+川): {len(hc)}")
    for p in HAN_PREFIXES:
        assert any(a.startswith(p) for a in hc), f"prefix {p} matched nothing"
    cq = load_province("重庆市")
    print(f"重庆 proxy: area {cq.area:.2f} deg2")
    hg = clean_union([g for _n, g in hc.values()] + [cq])
    print(f"汉 geometry: {hg.geom_type}, area {hg.area:.2f} deg2, "
          f"centroid ({hg.centroid.x:.3f}, {hg.centroid.y:.3f}), "
          f"bounds {[round(v, 2) for v in hg.bounds]}")

    # ---- overlap check between the two new states ----
    assert not xg.intersects(hg), "西楚 and 汉 geometries overlap!"
    print("西楚 ∩ 汉 = empty (no overlap)")

    fixes = {
        "title": "西楚、汉 (-206..-202) 基底多边形 (县级拼图)",
        "total": 2,
        "states": [
            {
                "name": "西楚", "start": -206, "end": -202,
                "kind": "counties",
                "geometry": mapping(xg),
                "changes": [],
                "note": ("项羽西楚霸王，都彭城 (今徐州)，梁、楚九郡，约今江苏北部、"
                         "安徽北部、河南东部、山东南部。由 %d 个县拼成 (徐州/宿迁/淮安/"
                         "连云港、宿州/淮北/亳州/阜阳/蚌埠/淮南、商丘/周口、菏泽/枣庄"
                         "整地市 + 济宁南部微山/鱼台/金乡/嘉祥、临沂郯城、六安东部"
                         "金安/裕安/霍邱/舒城)，面积 %.2f 平方度。开封/洛阳未计入 "
                         "(前206年属河南国/韩，归属不明)；临沂其余各县未计入 (齐地)。"
                         % (len(xc), xg.area)),
            },
            {
                "name": "汉", "start": -206, "end": -202,
                "kind": "counties",
                "geometry": mapping(hg),
                "changes": [],
                "note": ("刘邦汉王，都南郑 (今汉中)，巴、蜀、汉中三郡，约今陕西南部、"
                         "四川盆地、重庆。由 %d 个县拼成 (汉中/安康 + 四川盆地17市) "
                         "+ 重庆市省界 proxy (china_counties 全表无重庆县级数据，"
                         "按 build_polygons.py 既定做法)，面积 %.2f 平方度。"
                         "不含攀枝花/凉山/阿坝/甘孜 (非巴蜀核心)。"
                         % (len(hc), hg.area)),
            },
        ],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(fixes, f, ensure_ascii=False)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
