#!/usr/bin/env python3
"""Shared helpers for the 2026-12-01 bigfix geometry merges.

- Loads dataset/state_polygons.json (190MB), dataset/territory_map.json,
  china_counties_all.json (2728 counties), china_provinces.json.
- County lookup by name (+adcode-prefix disambiguation) and by prefecture
  prefix (first 4 digits of adcode). Province lookup by name.
- clean(): make_valid + keep only Polygon/MultiPolygon, assert valid.
- province_overlap(geom): {province: area} via county intersections.
- point_in(geom, lon, lat).
"""
import json, os
from shapely.geometry import shape, mapping, Point
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")
TMAP = os.path.join(BASE, "dataset", "territory_map.json")

_counties = None
_cities = None
_provinces = None
_polys = None
_tm = None


def _stem(name):
    """Strip administrative suffixes for alias matching, e.g.
    肃北蒙古族自治县 -> 肃北, 大厂回族自治县 -> 大厂, 江陵区 -> 江陵."""
    import re
    s = name
    for suf in ("自治县", "自治州", "自治旗", "林区", "县", "市", "区"):
        if s.endswith(suf):
            s = s[: -len(suf)]
            break
    for eth in ("蒙古族", "哈萨克族", "回族", "土家族", "苗族", "藏族", "彝族",
                "壮族", "满族", "朝鲜族", "白族", "傣族", "黎族", "维吾尔族",
                "柯尔克孜族", "塔吉克族", "裕固族", "东乡族", "保安族", "撒拉族",
                "土族", "达斡尔族", "鄂温克族", "鄂伦春族", "纳西族", "布依族",
                "侗族", "瑶族", "水族", "仡佬族", "羌族", "普米族"):
        s = s.replace(eth, "")
    return s


def load_polys():
    global _polys
    if _polys is None:
        with open(POLY, encoding="utf-8") as f:
            _polys = json.load(f)
    return _polys


def load_tm():
    global _tm
    if _tm is None:
        with open(TMAP, encoding="utf-8") as f:
            _tm = json.load(f)
    return _tm


def load_counties():
    """District-level features from counties/ (2840: the complete DataV set).
    NOTE: china_counties_all.json (2728) is INCOMPLETE -- it lacks the 112
    districts of Beijing/Tianjin/Shanghai/Chongqing/Hong Kong/Macau, so all
    bigfix county work uses counties/ instead."""
    global _counties
    if _counties is None:
        import glob
        feats = []
        for f in sorted(glob.glob(os.path.join(BASE, "counties", "*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            items = d["features"] if isinstance(d, dict) else d
            for ft in items:
                if isinstance(ft, dict) and "properties" in ft \
                        and ft["properties"].get("level") == "district":
                    feats.append(ft)
        feats.sort(key=lambda ft: ft["properties"]["adcode"])
        _counties = feats
    return _counties


def load_cities():
    """City-level features from counties/ (363): prefecture-level cities
    (e.g. 宜昌市 420500) AND province-administered county-level cities
    (e.g. 仙桃市 429004, 文昌市 469005, 儋州市 460400, 嘉峪关市 620200)."""
    global _cities
    if _cities is None:
        import glob
        feats = []
        for f in sorted(glob.glob(os.path.join(BASE, "counties", "*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            items = d["features"] if isinstance(d, dict) else d
            for ft in items:
                if isinstance(ft, dict) and "properties" in ft \
                        and ft["properties"].get("level") == "city":
                    feats.append(ft)
        feats.sort(key=lambda ft: ft["properties"]["adcode"])
        _cities = feats
    return _cities


def load_provinces():
    global _provinces
    if _provinces is None:
        with open(os.path.join(BASE, "china_provinces.json"), encoding="utf-8") as f:
            _provinces = {f["properties"]["name"]: make_valid(shape(f["geometry"]))
                          for f in json.load(f)["features"]}
    return _provinces


def clean(geom):
    if geom is None or geom.is_empty:
        raise ValueError("empty geometry")
    g = make_valid(geom)
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
        g = unary_union(parts)
    assert g.geom_type in ("Polygon", "MultiPolygon"), g.geom_type
    assert g.is_valid and not g.is_empty, "invalid/empty after clean"
    return g


def get_entry(data, name, start=None, end=None):
    hits = [s for s in data["states"] if s["name"] == name
            and (start is None or s["start"] == start)
            and (end is None or s["end"] == end)]
    if len(hits) != 1:
        raise KeyError((name, start, end, len(hits)))
    return hits[0]


def base_geom(entry):
    return make_valid(shape(entry["geometry"])) if entry.get("geometry") else None


def change_geom(entry, year):
    for c in entry.get("changes", []):
        if c["year"] == year:
            return make_valid(shape(c["geometry"]))
    raise KeyError("no change %s in %s" % (year, entry["name"]))


def version_geom(entry, year):
    """Full geometry of a state at a given year (base or latest change <= year)."""
    if year is None:
        return base_geom(entry)
    g = base_geom(entry)
    for c in sorted(entry.get("changes", []), key=lambda c: c["year"]):
        if c["year"] <= year:
            g = shape(c["geometry"])
    return g


def county_by_name(name, prefix=None):
    """Counties with this name; prefix = adcode prefix string (e.g. '13','1301','41').
    Resolution order: exact district name -> stem alias (肃北县->肃北蒙古族自治县,
    江陵区->江陵县, 大厂县->大厂回族自治县) -> city-level feature (仙桃市/嘉峪关市/
    文昌市/儋州市/三沙市/神农架林区)."""
    cands = []
    for f in load_counties():
        p = f["properties"]
        if p["name"] == name and (prefix is None or str(p["adcode"]).startswith(prefix)):
            cands.append(f)
    if not cands:
        # Stem alias: only across compatible suffix kinds, so that e.g.
        # 台北 "新北市" (Taiwan) never matches 常州 "新北区".
        spec_suf = None
        for suf in ("自治县", "自治州", "自治旗", "林区", "县", "市", "区"):
            if name.endswith(suf):
                spec_suf = suf
                break
        compat = {"县": ("县", "自治县", "区"), "区": ("县", "自治县", "区"),
                  "市": ("市",), "自治县": ("县", "自治县"),
                  "自治州": ("自治州",), "自治旗": ("自治旗",),
                  "林区": ("林区",)}
        for f in load_counties():
            p = f["properties"]
            cand_suf = None
            for suf in ("自治县", "自治州", "自治旗", "林区", "县", "市", "区"):
                if p["name"].endswith(suf):
                    cand_suf = suf
                    break
            if _stem(p["name"]) == _stem(name) and _stem(name) \
                    and cand_suf in compat.get(spec_suf, ()) \
                    and (prefix is None or str(p["adcode"]).startswith(prefix)):
                cands.append(f)
    if not cands:
        for f in load_cities():
            p = f["properties"]
            if p["name"] == name and (prefix is None or str(p["adcode"]).startswith(prefix)):
                cands.append(f)
    if not cands:
        raise KeyError("county not found: %s prefix=%s" % (name, prefix))
    if len(cands) > 1:
        raise KeyError("ambiguous county %s: %s" % (name, [(h['properties']['adcode'], h['properties']['name']) for h in cands]))
    return make_valid(shape(cands[0]["geometry"]))


def city_geom(name):
    """Prefecture-level city geometry (e.g. 宜昌市 420500, 嘉峪关市 620200)."""
    hits = [f for f in load_cities() if f["properties"]["name"] == name]
    if len(hits) != 1:
        raise KeyError("city not found/ambiguous: %s (%d)" % (name, len(hits)))
    return make_valid(shape(hits[0]["geometry"]))


def admin_geom(name):
    """Province geometry, else city geometry, else county geometry."""
    try:
        return province_geom(name)
    except KeyError:
        pass
    try:
        return city_geom(name)
    except KeyError:
        pass
    return county_by_name(name)


def counties_by_prefix(prefix):
    """Union of all counties whose adcode starts with prefix (prefecture '1301' or province '13')."""
    gs = []
    for f in load_counties():
        if str(f["properties"]["adcode"]).startswith(prefix):
            g = shape(f["geometry"])
            if not g.is_empty:
                gs.append(make_valid(g))
    if not gs:
        raise KeyError("no counties for prefix %s" % prefix)
    return clean(unary_union(gs))


def counties_union(specs):
    """specs: list of (name, prefix-or-None), ('PREF:1301',) prefecture unions
    (district-level), ('CITY:宜昌市',) prefecture-level city geometries,
    ('PROV:台湾省',) province geometries.
    Each county geometry is make_valid'ed before union (the county file
    contains at least one invalid polygon, e.g. in the 南阳 area)."""
    gs = []
    for s in specs:
        if s[0].startswith("PREF:"):
            gs.append(counties_by_prefix(s[0][5:]))
        elif s[0].startswith("CITY:"):
            gs.append(city_geom(s[0][5:]))
        elif s[0].startswith("PROV:"):
            gs.append(province_geom(s[0][5:]))
        else:
            g = county_by_name(s[0], s[1] if len(s) > 1 else None)
            gs.append(make_valid(g))
    return clean(unary_union(gs))


def province_geom(name):
    return load_provinces()[name]


def provinces_union(names):
    return clean(unary_union([province_geom(n) for n in names]))


def province_overlap(geom):
    """{province_name: area} of geom intersected with each county's province."""
    from shapely.strtree import STRtree
    geom = clean(geom)
    counties = load_counties()
    geoms = [shape(f["geometry"]) for f in counties]
    tree = STRtree(geoms)
    out = {}
    for idx in tree.query(geom, predicate="intersects"):
        f = counties[idx]
        p = f["properties"]
        prov = PROV_PREFIX.get(str(p["adcode"])[:2], "?")
        try:
            inter = geom.intersection(geoms[idx])
        except Exception:
            continue
        if not inter.is_empty and inter.area > 1e-6:
            out[prov] = out.get(prov, 0.0) + inter.area
    return {k: round(v, 2) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


PROV_PREFIX = {
    "11": "北京市", "12": "天津市", "13": "河北省", "14": "山西省",
    "15": "内蒙古自治区", "21": "辽宁省", "22": "吉林省", "23": "黑龙江省",
    "31": "上海市", "32": "江苏省", "33": "浙江省", "34": "安徽省",
    "35": "福建省", "36": "江西省", "37": "山东省", "41": "河南省",
    "42": "湖北省", "43": "湖南省", "44": "广东省", "45": "广西壮族自治区",
    "46": "海南省", "50": "重庆市", "51": "四川省", "52": "贵州省",
    "53": "云南省", "54": "西藏自治区", "61": "陕西省", "62": "甘肃省",
    "63": "青海省", "64": "宁夏回族自治区", "65": "新疆维吾尔自治区",
    "71": "台湾省",
}


def province_overlap_pg(geom):
    """{province_name: area} via direct intersection with the 35 province
    geometries (sees 重庆/北京/天津/上海/台湾/海南, which the county file
    lacks)."""
    from shapely.strtree import STRtree
    geom = clean(geom)
    provs = load_provinces()
    names = list(provs)
    geoms = [provs[n] for n in names]
    tree = STRtree(geoms)
    out = {}
    for idx in tree.query(geom, predicate="intersects"):
        try:
            inter = geom.intersection(geoms[idx])
        except Exception:
            continue
        if not inter.is_empty and inter.area > 1e-6:
            out[names[idx]] = round(inter.area, 2)
    return {k: v for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


def point_in(geom, lon, lat):
    return geom.contains(Point(lon, lat))


def save_polys(data):
    with open(POLY, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def save_tm(data):
    with open(TMAP, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def set_change(entry, year, geom, data=None):
    """Replace or add a change (full-replacement geometry). Keeps sorted order."""
    for c in entry.get("changes", []):
        if c["year"] == year:
            c["geometry"] = mapping(clean(geom))
            return
    entry.setdefault("changes", []).append({"year": year, "geometry": mapping(clean(geom))})
    entry["changes"] = sorted(entry["changes"], key=lambda c: c["year"])


def del_change(entry, year):
    before = len(entry.get("changes", []))
    entry["changes"] = [c for c in entry.get("changes", []) if c["year"] != year]
    assert len(entry["changes"]) == before - 1, "change %s not found in %s" % (year, entry["name"])


def set_base(entry, geom):
    entry["geometry"] = mapping(clean(geom))


def tm_entry(tmdata, name, start=None):
    hits = [s for s in tmdata["states"] if s["name"] == name
            and (start is None or s["start"] == start)]
    if len(hits) != 1:
        raise KeyError(("tm", name, start, len(hits)))
    return hits[0]


def tm_set_change(tm_entry_, year, units, note=""):
    for c in tm_entry_.get("changes", []):
        if c["year"] == year:
            c["units"] = units
            if note:
                c["note"] = note
            return
    tm_entry_.setdefault("changes", []).append({"year": year, "units": units, "note": note})
    tm_entry_["changes"] = sorted(tm_entry_["changes"], key=lambda c: c["year"])


def tm_del_change(tm_entry_, year):
    tm_entry_["changes"] = [c for c in tm_entry_.get("changes", []) if c["year"] != year]
