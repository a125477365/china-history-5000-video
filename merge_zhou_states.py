#!/usr/bin/env python3
"""Zhou states geometry merge (2026-12-01, user decisions).

Adds map-only 西周国 (-440..-256) and 东周国 (-367..-249) as polygon
entries, and fixes the Qin -256/-249 attribution that the 2026-12-01
territory review (VERIFICATION_REVIEW_TERRITORY.md B7-3) confirmed:

  Geometry facts measured before this merge:
    - 秦 -256 and 秦 -249 changes are IDENTICAL (symmetric difference
      0.0, both 65.08 deg2): the -249 change is a no-op duplicate.
      Neither contains 洛阳 nor 巩义.
    - 魏 -256 change (24.56) minus 魏 -306 change (23.49) = 1.071 deg2
      = 洛阳（三川郡）: 洛阳城区5区 + 洛宁/伊川/嵩县/栾川/汝阳
      (each county 100% inside the delta). 秦 -256 lacks all of it.
    - 韩国 covers 巩义市, 荥阳市, 登封市, 新密市, 新郑市, 孟津区,
      新安县, 宜阳县, 偃师区 at -256..-249 (100% each) -- its fill
      stays under the map-only 东周国 label; not touched here.

  Changes (only unions of existing county geometries -- no invented
  territory):
    - NEW 西周国 (-440..-256): base = union of the 10 洛阳三川郡
      counties (== the 魏 -256 delta, asserted symdiff < 0.01).
    - NEW 东周国 (-367..-249): base = 巩义市 + 偃师区 (巩城及周边).
      The seven yi (七邑) names are not recorded in the sources, so
      the geometry is an approximation: capital 巩义 + the western
      neighbour 偃师 on the Luoyang-Gongyi corridor. 荥阳/登封 are
      NOT included (per current data they are 韩国's).
    - 秦 -256 change := old -256 union 西周国 (65.08 -> ~66.15).
    - 秦 -249 change := old -249 union 西周国 union 东周国 (~66.32).
    - 秦 -228/-225/-223 changes := old union 西周国 union 东周国.
    - DELETE 魏 -256 change (revert to -306 geometry 23.49 for
      -256..-231). Per territory review F8 (-256 half): 魏 never held
      洛阳. The merged_states.json changes_used entry is updated by
      the data-edits step (remove -256, add to changes_ignored) --
      this script only touches state_polygons.json.
    - 秦朝 (-221) base is CHECKED to contain 西周国 union 东周国.

  Residual (NOT fixed here, belongs to the 秦 -230 P0 item):
    -230..-226 洛阳 still renders as 魏 (魏 -230 change contains it;
    秦 -228 does not). The 秦 -230 change (add 韩地) is a separate
    P0 item for the later fix batch.

Run: python3 merge_zhou_states.py
Refuses to run twice (checks the 西周国 entry does not exist yet and
秦 -256 does not already contain the 西周国 geometry).
Backup: dataset/state_polygons_pre_zhou_states_merge.json (made before
this run; sha256-verified identical to the pre-change file).
"""
import json, os, sys

from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")
COUNTIES = os.path.join(BASE, "china_counties_all.json")

W_COUNTIES = ["老城区", "西工区", "涧西区", "瀍河回族区", "洛龙区",
              "洛宁县", "伊川县", "嵩县", "栾川县", "汝阳县"]
E_COUNTIES = ["巩义市", "偃师区"]
W_ADCODES = [410302, 410303, 410305, 410304, 410311,
             410328, 410329, 410325, 410324, 410326]
E_ADCODES = [410181, 410381]


def clean(geom):
    if geom is None or geom.is_empty:
        raise ValueError("empty geometry in union")
    g = make_valid(geom)
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        g = unary_union(parts)
    assert g.geom_type in ("Polygon", "MultiPolygon"), g.geom_type
    assert g.is_valid and not g.is_empty, "invalid/empty after clean"
    return g


def get_entry(data, name, start, end):
    for s in data["states"]:
        if s["name"] == name and s["start"] == start and s["end"] == end:
            return s
    raise KeyError((name, start, end))


def change_geom(entry, year):
    for c in entry.get("changes", []):
        if c["year"] == year:
            return shape(c["geometry"])
    raise KeyError("no change %s in %s" % (year, entry["name"]))


def main():
    with open(POLY, encoding="utf-8") as f:
        data = json.load(f)
    assert not any(s["name"] == "西周国" for s in data["states"]), \
        "西周国 entry already exists -- refusing to run twice"
    assert not any(s["name"] == "东周国" for s in data["states"]), \
        "东周国 entry already exists -- refusing to run twice"

    counties = {}
    with open(COUNTIES, encoding="utf-8") as f:
        cdata = json.load(f)
    for feat in cdata["features"]:
        pr = feat["properties"]
        counties[pr["name"]] = (shape(feat["geometry"]), pr["adcode"])
    for n, ad in zip(W_COUNTIES + E_COUNTIES, W_ADCODES + E_ADCODES):
        assert counties[n][1] == ad, f"{n} adcode {counties[n][1]} != {ad}"

    W = clean(unary_union([counties[n][0] for n in W_COUNTIES]))
    E = clean(unary_union([counties[n][0] for n in E_COUNTIES]))
    print("西周国几何: %.3f deg2 (%s, %d parts, centroid %.3f,%.3f)"
          % (W.area, W.geom_type,
             len(W.geoms) if W.geom_type == "MultiPolygon" else 1,
             W.centroid.x, W.centroid.y))
    print("东周国几何: %.3f deg2 (%s, %d parts, centroid %.3f,%.3f)"
          % (E.area, E.geom_type,
             len(E.geoms) if E.geom_type == "MultiPolygon" else 1,
             E.centroid.x, E.centroid.y))

    qin = get_entry(data, "秦国", -770, -221)
    wei = get_entry(data, "魏国", -403, -225)
    qinchao = get_entry(data, "秦朝", -221, -207)
    wei306 = change_geom(wei, -306)
    wei256 = change_geom(wei, -256)
    delta = wei256.difference(wei306)
    print("魏 -256 相对 -306 增量: %.3f deg2" % delta.area)
    assert W.symmetric_difference(delta).area < 0.01, \
        "西周国几何 != 魏 -256 增量 (symdiff %.3f)" % \
        W.symmetric_difference(delta).area

    q256 = change_geom(qin, -256)
    q249 = change_geom(qin, -249)
    assert q256.symmetric_difference(q249).area < 0.01, \
        "秦 -256 与 -249 不再相同, 前提变了"
    assert q256.intersection(W).area < 0.01, "秦 -256 已含西周国?"
    assert q256.intersection(E).area < 0.01, "秦 -256 已含东周国?"

    q228 = change_geom(qin, -228)
    q225 = change_geom(qin, -225)
    q223 = change_geom(qin, -223)
    new256 = clean(unary_union([q256, W]))
    new249 = clean(unary_union([q249, W, E]))
    new228 = clean(unary_union([q228, W, E]))
    new225 = clean(unary_union([q225, W, E]))
    new223 = clean(unary_union([q223, W, E]))
    for label, new, old, extra in [
            ("秦 -256", new256, q256, [W]),
            ("秦 -249", new249, q249, [W, E]),
            ("秦 -228", new228, q228, [W, E]),
            ("秦 -225", new225, q225, [W, E]),
            ("秦 -223", new223, q223, [W, E])]:
        assert old.difference(new).area < 0.01, f"{label} 丢失旧疆域"
        for g in extra:
            assert g.difference(new).area < 0.01, f"{label} 未含新增疆域"
        print("%s: %.2f -> %.2f deg2" % (label, old.area, new.area))

    qc_base = shape(qinchao["geometry"])
    assert W.difference(qc_base).area < 0.01, "秦朝 base 缺西周国!"
    assert E.difference(qc_base).area < 0.01, "秦朝 base 缺东周国!"
    print("秦朝 base 已含西周国+东周国 (%.2f deg2), 不动" % qc_base.area)

    changes = {c["year"]: c for c in qin.get("changes", [])}
    changes[-256]["geometry"] = mapping(new256)
    changes[-249]["geometry"] = mapping(new249)
    changes[-228]["geometry"] = mapping(new228)
    changes[-225]["geometry"] = mapping(new225)
    changes[-223]["geometry"] = mapping(new223)
    qin["changes"] = [changes[y] for y in sorted(changes)]
    qin["note"] = (qin.get("note") or "") + (
        " 【二周合并 2026-12-01】change -256 改为旧 -256 ∪ 西周国 "
        "(洛阳三川郡 %.2f deg2, 即魏 -256 增量); change -249 改为旧 "
        "-249 ∪ 西周国 ∪ 东周国 (%.2f deg2); change -228/-225/-223 "
        "各并入二周 (%.2f/%.2f/%.2f deg2)。只用已有县几何做并集, "
        "未造新数据。详见 dataset/TERRITORY_ZHOU_STATES_MERGE_REPORT.md。"
        % (new256.area, new249.area, new228.area, new225.area,
           new223.area))

    wei_before = len(wei.get("changes", []))
    wei["changes"] = [c for c in wei.get("changes", [])
                      if c["year"] != -256]
    assert len(wei["changes"]) == wei_before - 1, "魏 -256 未删掉"
    wei["note"] = (wei.get("note") or "") + (
        " 【二周合并 2026-12-01】删除 change -256 (还原为 -306 几何 "
        "23.49 deg2): 魏从未据洛阳, -256 误得洛阳 1.07 deg2 (疆域复核 "
        "B7-3); 洛阳改归秦 -256 (西周国故地)。merged_states.json "
        "魏国(战国) changes_used 同步删 -256、入 changes_ignored。"
        "魏 -230 变化 (误得韩地) 未动, 属秦 -230 P0 项, 待后批修复。"
        "详见 dataset/TERRITORY_ZHOU_STATES_MERGE_REPORT.md。")

    data["states"].append({
        "name": "西周国", "start": -440, "end": -256, "kind": "counties",
        "geometry": mapping(W), "changes": [],
        "note": ("【新增：合并表补入，2026-12-01】前440年周考王封其弟姬揭于"
                 "河南（王城），是为西周桓公；前256年秦昭王派将军摎攻西周，"
                 "西周君降，国除，同年周赧王死。疆域瀍水以西、洛河以南，"
                 "今洛阳市及其西部地区，取洛阳三川郡10县拼成：老城区、"
                 "西工区、涧西区、瀍河回族区、洛龙区、洛宁县、伊川县、"
                 "嵩县、栾川县、汝阳县（adcode 410302/410303/410305/410304/"
                 "410311/410328/410329/410325/410324/410326），%.2f平方度，"
                 "中心(%.3f, %.3f)。几何与魏 -256 变化相对 -306 的增量"
                 "相同（疆域复核 B7-3 测量：洛阳三川郡约1.05平方度）。"
                 "地图-only，不进时间轴、不介绍、无君主表（用户2026-12-01定）。"
                 % (W.area, W.centroid.x, W.centroid.y)),
    })
    data["states"].append({
        "name": "东周国", "start": -367, "end": -249, "kind": "counties",
        "geometry": mapping(E), "changes": [],
        "note": ("【新增：合并表补入，2026-12-01】前367年西周威公死后公子根"
                 "叛，赵、韩分周为二，周显王封公子根（姬班）于巩，是为"
                 "东周惠公；前249年秦庄襄王派吕不韦为大将，执东周君而归，"
                 "尽收巩城等七邑。疆域巩城及周边七邑，洛阳以东一带，取"
                 "巩义市、偃师区2县拼成（adcode 410181/410381），%.2f平方度，"
                 "中心(%.3f, %.3f)。七邑具体名目史料未载，几何为近似："
                 "以都城巩义为核心，取西侧邻县偃师（洛阳—巩义通道）；"
                 "荥阳/登封按现有数据属韩国，未纳入。地图-only，不进时间轴、"
                 "不介绍、无君主表，不单立-249关键年（用户2026-12-01定）。"
                 % (E.area, E.centroid.x, E.centroid.y)),
    })
    data["total"] = len(data["states"])

    with open(POLY, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote %s (%.1f MB, total %s -> %s)"
          % (POLY, os.path.getsize(POLY) / 1e6, 444, data["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
