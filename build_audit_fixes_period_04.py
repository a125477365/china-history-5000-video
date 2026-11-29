#!/usr/bin/env python3
"""Build dataset/territory_audit_fixes_period_04.json - P04 territory audit.

Fixes 26 of the 44 P04 states (220-589). Change geometries are the FULL
territory at that year (replacement semantics, see territories.py).
Construction reuses build_polygons.py conventions: province polygons from
china_provinces.json, county polygons from china_counties_all.json
(selected by exact name, or by 4-digit adcode prefecture prefix).
Differences/unions are cleaned with make_valid; parts < 0.1 deg^2 are
dropped as boundary slivers (v16 convention) and logged.

Does NOT touch state_polygons.json / all_states.json / territory_map.json.
Beiwei is excluded (parallel v16 task owns it).
"""
import json, os, sys
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from territories import _load_provinces, build_three_kingdoms

BASE = os.path.dirname(os.path.abspath(__file__))
MIN_PART = 0.1


def clean(g, label):
    if g is None or g.is_empty:
        return None
    g = make_valid(g)
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
        if not parts:
            return None
        g = unary_union(parts)
    if g.geom_type not in ("Polygon", "MultiPolygon"):
        return None
    parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    keep = [p for p in parts if p.area >= MIN_PART]
    dropped = sum(p.area for p in parts if p.area < MIN_PART)
    if dropped > 0:
        print("  [sliver] %s: dropped %d parts totalling %.4f deg^2"
              % (label, len(parts) - len(keep), dropped))
    if not keep:
        return None
    g = unary_union(keep)
    g = make_valid(g)
    assert g.is_valid and not g.is_empty, "invalid/empty: %s" % label
    return g


def load_counties():
    with open(os.path.join(BASE, "china_counties_all.json"), encoding="utf-8") as f:
        feats = json.load(f)["features"]
    by_name, by_prefix = {}, {}
    for ft in feats:
        name = ft["properties"]["name"]
        ad = str(ft["properties"]["adcode"])
        g = shape(ft["geometry"])
        if g is None or g.is_empty:
            continue
        if not g.is_valid:
            g = make_valid(g)
        by_name.setdefault(name, []).append((ad, g))
        by_prefix.setdefault(ad[:4], []).append((ad, g))
    return by_name, by_prefix


COUNTIES, BY_PREFIX = None, None
PROVINCES = None


def C(names, prefix=None):
    """Union of counties by exact name; prefix disambiguates duplicates."""
    gs = []
    for n in names:
        cands = COUNTIES.get(n, [])
        assert cands, "county not found: %s" % n
        if len(cands) > 1:
            assert prefix, "duplicate county %s: %s" % (n, [a for a, _ in cands])
            hit = [g for a, g in cands if a.startswith(prefix)]
            assert len(hit) == 1, "duplicate %s prefix %s: %d" % (n, prefix, len(hit))
            gs.append(hit[0])
        else:
            gs.append(cands[0][1])
    return unary_union(gs)


def CP(prefixes):
    """Union of all counties whose adcode starts with any given 4-digit prefix."""
    gs = []
    for p in prefixes:
        assert p in BY_PREFIX, "prefix not found: %s" % p
        gs.extend(g for _, g in BY_PREFIX[p])
    return unary_union(gs)


def P(names):
    return unary_union([PROVINCES[n] for n in names])


def U(*gs):
    return unary_union([g for g in gs if g is not None])


def D(g, h):
    return g.difference(h)


def main():
    global COUNTIES, BY_PREFIX, PROVINCES
    COUNTIES, BY_PREFIX = load_counties()
    PROVINCES = _load_provinces()
    for k in list(PROVINCES):
        if not PROVINCES[k].is_valid:
            PROVINCES[k] = make_valid(PROVINCES[k])

    with open(os.path.join(BASE, "dataset", "state_polygons.json"),
              encoding="utf-8") as f:
        data = json.load(f)
    by = {(s["name"], s["start"]): s for s in data["states"]}

    def orig(name, start, change_year=None):
        s = by[(name, start)]
        if change_year is None:
            return shape(s["geometry"])
        for c in s.get("changes", []):
            if c["year"] == change_year:
                return shape(c["geometry"])
        raise KeyError("%s %s change %s" % (name, start, change_year))

    # ---- shared building blocks ----
    HANZHONG = CP(["6107"])          # Hanzhong city
    ANKANG = CP(["6109"])            # Ankang city (Jinzhou)
    SHANGLUO = CP(["6110"])          # Shangluo city (Shangluo)
    GUANZHONG = CP(["6101", "6102", "6103", "6104", "6105"])  # Xi'an/Tongchuan/Baoji/Xianyang/Weinan
    LONGDONG = C(["西峰区", "庆城县", "环县", "华池县", "镇原县",
                  "崆峒区", "泾川县", "静宁县"])
    LONGXI = C(["秦州区", "麦积区", "甘谷县", "武山县", "秦安县", "清水县",
                "张家川回族自治县", "陇西县", "临洮县", "渭源县"])
    BAOHAN = CP(["6229"])            # Linxia prefecture (Baohan/Paohan area)
    XUZHOU5 = C(["铜山区", "丰县", "沛县", "睢宁县", "邳州市"])
    HEDONG6 = C(["盐湖区", "永济市", "芮城县", "河津市", "闻喜县", "夏县"])
    NANYANG8 = C(["宛城区", "卧龙区", "南召县", "方城县", "西峡县",
                  "内乡县", "淅川县", "邓州市"])
    XIANGYANG8 = C(["襄城区", "樊城区", "襄州区", "南漳县", "谷城县",
                    "宜城市", "枣阳市", "钟祥市"])
    JIANGLING8 = C(["荆州区", "沙市区", "江陵县", "公安县", "石首市",
                    "监利市", "松滋市", "枝江市"])
    QIUCHI11 = C(["西和县", "成县", "徽县", "两当县", "礼县", "武都区",
                   "文县", "宁强县", "略阳县", "青川县", "平武县"])
    DAIDI14 = C(["和林格尔县", "清水河县", "武川县", "托克托县", "平城区",
                  "云冈区", "阳高县", "天镇县", "浑源县", "应县", "宣化区",
                  "万全区", "怀安县", "蔚县"])
    SOUTH11 = ["江苏省", "浙江省", "福建省", "江西省", "湖南省", "湖北省",
               "安徽省", "广东省", "广西壮族自治区", "四川省", "重庆市"]
    SOUTH9 = ["江苏省", "浙江省", "福建省", "江西省", "湖南省", "湖北省",
              "安徽省", "广东省", "广西壮族自治区"]
    WU = build_three_kingdoms()["吴"]

    out = []

    def entry(name, start, end, kind, geom, changes, note, audit):
        g = clean(geom, "%s base" % name)
        chs = []
        for year, cg in changes:
            cg = clean(cg, "%s %s" % (name, year))
            assert cg is not None, "%s %s: empty change!" % (name, year)
            chs.append({"year": year, "geometry": mapping(cg)})
        e0 = by[(name, start)]
        out.append({
            "name": name, "start": start, "end": end, "kind": kind,
            "geometry": mapping(g) if g is not None else None,
            "changes": chs,
            "note": e0.get("note", "") + " " + note,
            "audit": audit,
        })
        print("%s %s-%s: base %.3f | " % (name, start, end, g.area) +
              " | ".join("%s:%.3f" % (y, shape(c["geometry"]).area)
                         for y, c in zip([c[0] for c in changes], chs)))

    # ---- 1. Cao Wei 220-265: add 263 change (conquest of Shu Han) ----
    cw238 = orig("曹魏", 220, 238)
    shu = orig("蜀汉", 221)
    entry("曹魏", 220, 265, "mixed", orig("曹魏", 220),
          [(238, cw238), (263, U(cw238, shu))],
          "【审计修正 P04】新增变化 263：263 年灭蜀汉，疆域 = 238 年疆域 ∪ 蜀汉（四川/云南/汉中）；此前无 263 变化，263-265 年地图缺蜀地。来源：《三国志·蜀书》《资治通鉴》。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_263": "union(曹魏238变化, 蜀汉基底）",
           "sources": "《三国志·蜀书》《资治通鉴》（263年邓艾灭蜀）"})

    # ---- 2. Western Jin 265-316: base + 280 change must include Liaoning ----
    xj_base = U(cw238, shu)
    wu = orig("东吴", 229)
    entry("西晋", 265, 316, "mixed", xj_base,
          [(280, U(xj_base, wu))],
          "【审计修正 P04】基底原为魏 ∪ 蜀（221.23 平方度），漏了辽东：曹魏 238 年已得辽东（238 变化 161.92 平方度），西晋 265 年继承，基底应为曹魏238 ∪ 蜀汉 = 237.13 平方度；280 变化亦同（329.61->345.51）。原注记“辽东已属晋”与几何不符。311-316 年永嘉之乱的逐步失地未单列（无干净的单年断面）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "union(曹魏238变化, 蜀汉基底）",
           "change_280": "union(修正后基底, 东吴基底）",
           "sources": "《晋书》《资治通鉴》（238年司马懿平辽东，265年西晋承魏之疆）"})

    # ---- 3. Cheng Han 304-347: 314 +Hanzhong, 334 +Yunnan ----
    ch_base = orig("成汉", 304)
    ch_314 = U(ch_base, HANZHONG)
    ch_334 = U(ch_314, P(["云南省"]))
    entry("成汉", 304, 347, "provinces", ch_base,
          [(314, ch_314), (334, ch_334)],
          "【审计修正 P04】新增变化 314：314 年梁州张咸以汉中归成（《资治通鉴》卷89：汉嘉、涪陵、汉中之地皆为成有），此前基底无汉中。新增变化 334：334 年成汉取宁州（云南），达于极盛（Wikipedia 成汉条）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_314": "基底 + 汉中市 (adcode 6107)",
           "change_334": "314年疆域 + 云南省",
           "sources": "《资治通鉴》卷89（314年汉中归成）；Wikipedia Cheng-Han（334年取宁州）"})

    # ---- 4. Former Liang 301-376: base without Xinjiang; 324 +Xinjiang ----
    ql_base = U(P(["甘肃省", "宁夏回族自治区"]),
                C(["乐都区", "平安区", "互助土族自治县", "湟中区",
                   "大通回族土族自治县"]))
    ql_324 = U(ql_base, P(["新疆维吾尔自治区"]))
    entry("前凉", 301, 376, "mixed", ql_base,
          [(324, ql_324)],
          "【审计修正 P04】原基底含新疆全省（225.28 平方度）是张骏极盛之域，不可作 301 年张轨凉州刺史基底（当时凉州 = 河西 + 陇右）。修正后基底 50.16 平方度（甘肃 + 宁夏 + 青海湟水 5 县）。新增变化 324：张骏即位后经略西域（遣杨宣越流沙伐龟兹、鄯善，设西域长史于海头、高昌郡），西域羁縻入版，疆域“西包葱岭”；具体出兵年份未见确载，系于张骏即位年 324。353 年后失甘肃南部未单列（渐进、县界不明）。来源：《晋书·张骏传》、360doc 前凉疆域述（张骏、张重华极盛）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "甘肃省 + 宁夏回族自治区 + 青海湟水5县（去新疆）",
           "change_324": "基底 + 新疆维吾尔自治区（羁縻/都护）",
           "sources": "《晋书·张骏传》；360doc《图说中国历代君主85——前凉》（张骏遣杨宣伐龟兹、鄯善，西域皆降）"})

    # ---- 5. Former Zhao 304-329: 316 rebuild; 323 +Longxi/Qinzhou/Baohan ----
    qz_316 = U(P(["山西省"]), D(P(["陕西省"]), U(HANZHONG, ANKANG)),
               CP(["4103", "4112"]), LONGDONG)
    qz_323 = U(qz_316, LONGXI, BAOHAN)
    entry("前赵", 304, 329, "provinces", orig("前赵", 304),
          [(316, qz_316), (323, qz_323)],
          "【审计修正 P04】原 316 变化为山西 + 陕西 + 河南全省 + 陇东（55.09 平方度），有误：河南东界至新安（渑池以东）为止，河南东部（荥阳/郑州/开封以东）当时属后赵；汉中（略阳以南）与安康（金州）当时属成汉/东晋，不属前赵。修正后 316 变化 = 山西 +（陕西 - 汉中 - 安康）+ 洛阳/三门峡 + 陇东。新增变化 323：刘曜 322-323 年取陇西/秦州（上邽、天水、略阳、抱罕），此前 316 变化无陇西。基底山西全省为 304 年省级近似（刘渊当时仅据离石/左国城一带），未重建为县级。来源：《资治通鉴》、子夜星《影响中国的100次事件·五胡十六国》（前赵疆域北至朔州、南至略阳、西至抱罕、东至新安）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_316": "山西省 + (陕西省 - 汉中6107 - 安康6109) + 洛阳4103 + 三门峡4112 + 陇东8县",
           "change_323": "316年疆域 + 天水/陇西10县 + 临夏州6229",
           "sources": "《资治通鉴》；子夜星《五胡十六国的分裂》（前赵东至新安、西至抱罕）"})

    # ---- 6. Eastern Jin 317-420 ----
    dj_base = U(P(SOUTH9), ANKANG)
    dj_347 = U(dj_base, HANZHONG, P(["四川省", "重庆市", "云南省"]))
    dj_405 = D(dj_347, P(["四川省", "重庆市"]))
    dj_410 = U(dj_405, P(["山东省"]), C(["滑县", "濮阳县", "范县", "台前县",
                                          "清丰县", "南乐县"]))
    dj_413 = U(dj_410, P(["四川省", "重庆市"]))
    dj_417 = U(dj_413, GUANZHONG, P(["河南省"]))
    dj_418 = D(dj_417, GUANZHONG)
    entry("东晋", 317, 420, "mixed", dj_base,
          [(347, dj_347), (405, dj_405), (410, dj_410), (413, dj_413),
           (417, dj_417), (418, dj_418)],
          "【审计修正 P04】原基底为 11 省全境（187.29 平方度），含四川/重庆——317 年巴蜀属成汉（304-347），不在东晋手；又漏安康（金州为东晋梁州治所）。修正后基底 = 江南 9 省 + 安康。新增变化 347：桓温灭成汉，得巴蜀 + 汉中 + 云南（宁州）。新增变化 405：谯蜀据成都，巴蜀暂失（汉中/云南仍属东晋）。新增变化 410：刘裕灭南燕，得山东（青州）+ 滑台/濮阳。新增变化 413：朱龄石灭谯蜀，尽复巴蜀。新增变化 417：刘裕灭后秦，得关中（西安/铜川/宝鸡/咸阳/渭南）+ 河南。新增变化 418：夏取长安，失关中（河南/山东保留，传于刘宋）。江苏/安徽/湖北的淮北部分仍为省级近似（徐州一带 317-416 年实属北方诸国，县级切分未做）；384 年谢玄北伐得河南/山东、386 年失于后燕的短暂摆动未单列；汉中 407-413 年或属谯蜀（未确证，未单列）。来源：《晋书》《资治通鉴》；华夏历史志东晋年表（347 灭蜀、410 灭南燕、416-417 灭后秦、418 失关中）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "江南9省 + 安康市6109（去四川/重庆）",
           "change_347": "基底 + 汉中6107 + 四川省 + 重庆市 + 云南省",
           "change_405": "347年疆域 - 四川省 - 重庆市（谯蜀据成都）",
           "change_410": "405年疆域 + 山东省 + 滑县 + 濮阳5县",
           "change_413": "410年疆域 + 四川省 + 重庆市（灭谯蜀）",
           "change_417": "413年疆域 + 关中五市6101-6105 + 河南省",
           "change_418": "417年疆域 - 关中五市（夏取长安）",
           "sources": "《晋书》《资治通鉴》；chistoryhub 东晋年表；《资治通鉴》卷97（347桓温灭蜀）"})

    # ---- 7. Later Zhao 319-351: 329 rebuild ----
    hz_329_old = orig("后赵", 319, 329)
    hz_329 = U(D(hz_329_old, U(HANZHONG, ANKANG)), LONGXI, BAOHAN)
    entry("后赵", 319, 351, "provinces", orig("后赵", 319),
          [(329, hz_329)],
          "【审计修正 P04】原 329 变化（96.35 平方度）缺陇西/秦州：石虎 329 年西进，上邽被攻破，“秦州、陇西全部平定”（《资治通鉴》/石虎传）；又含陕西全省，其中汉中与安康（金州）当时属成汉/东晋，不属后赵。修正后 329 变化 = 原 329 变化 + 天水/陇西 10 县 + 临夏州 - 汉中 - 安康。基底河北全省为 319 年省级近似（石勒当时仅据襄国一带），未重建为县级。来源：《资治通鉴》；newton《石虎传·西平秦陇》（329年秦州、陇西全部平定）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_329": "原329变化 + 天水/陇西10县 + 临夏州6229 - 汉中6107 - 安康6109",
           "sources": "《资治通鉴》；newton《石虎传》（329年石虎破上邽，秦州、陇西全部平定）"})

    # ---- 8. Former Yan 337-370: 352 change +Xuzhou 5 counties ----
    qy_352_old = orig("前燕", 337, 352)
    qy_352 = U(qy_352_old, XUZHOU5)
    entry("前燕", 337, 370, "counties", orig("前燕", 337),
          [(352, qy_352)],
          "【审计修正 P04】原 352 变化（86.68 平方度）缺徐州：前燕疆域“南于淮河”，彭城/下邳（淮北）在燕手（慕容恪 360 年代经营河南/淮北，365 年克洛阳），352 变化应含徐州五县（铜山区、丰县、沛县、睢宁县、邳州市）。来源：《读史方舆纪要》（后燕条引前燕“南至琅琊”）；子夜星《五胡十六国》（前燕疆域南于淮河、东至海、西至今山西离石、河南洛阳）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_352": "原352变化 + 徐州五县（铜山区/丰县/沛县/睢宁县/邳州市）",
           "sources": "子夜星《五胡十六国的分裂》（前燕疆域南于淮河）；newton《慕容垂传》（365年慕容恪、慕容垂克洛阳）"})

    # ---- 9. Duan Qi 350-356: base +Zibo ----
    dq_base = U(orig("段齐", 350), C(["张店区", "淄川区", "博山区", "临淄区",
                                      "周村区", "桓台县", "高青县", "沂源县"]))
    entry("段齐", 350, 356, "counties", dq_base, [],
          "【审计修正 P04】原基底仅潍坊 6 县（0.85 平方度），缺齐郡临淄一带：段龛据青州，青州含齐郡（淄博）与乐安，临淄为齐郡治所。修正后基底 + 淄博 8 县。乐安（东营/广饶）是否属段齐未确证，未计入。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "原基底 + 淄博市8县（张店区/淄川区/博山区/临淄区/周村区/桓台县/高青县/沂源县）",
           "sources": "《晋书·段龛传》《资治通鉴》（段龛据广固称齐王，青州含齐郡）"})

    # ---- 10. Former Qin 351-394 ----
    qq_base = U(D(P(["陕西省"]), U(HANZHONG, ANKANG)), LONGDONG)
    qq_370 = U(qq_base, qy_352)
    qq_371 = U(qq_370, QIUCHI11)
    qq_373 = U(qq_371, P(["四川省", "重庆市"]), HANZHONG, ANKANG)
    qq_376 = U(qq_373, P(["甘肃省", "宁夏回族自治区"]), DAIDI14)
    qq_383 = U(P(["陕西省", "山西省"]), LONGDONG, LONGXI)
    entry("前秦", 351, 394, "mixed", qq_base,
          [(370, qq_370), (371, qq_371), (373, qq_373), (376, qq_376),
           (383, qq_383)],
          "【审计修正 P04】原基底陕西全省含汉中与安康（金州）——351 年苻健仅据关中，汉中/安康当时属东晋（347 年桓温所得），373 年才归前秦；修正后基底 =（陕西 - 汉中 - 安康）+ 陇东。原 370 变化（189.44 平方度）把 370/373/376 三步并成一步：含四川（373 年取梁、益二州才得）、甘肃全省与宁夏（376 年灭前凉才得）。现拆为四步：370 灭前燕（基底 ∪ 前燕 352 变化）；371 灭前仇池（+ 陇南 11 县）；373 取梁、益二州（+ 四川/重庆 + 汉中 + 安康）；376 灭前凉、代国统一北方（+ 甘肃余部 + 宁夏 + 代地 14 县）。383 变化重建：原为陕西 + 甘肃全省 + 山西（80.02 平方度），含河西（吕光/后凉之地）；淝水后残部实为关中 + 并州 + 甘肃东部（苻丕据并州、苻登据陇西），修正为陕西 + 山西 + 陇东/陇西。379 年取襄阳（4 年后失）未单列。来源：Wikipedia 前秦条（370 灭前燕、371 灭仇池、373 取梁益、376 灭前凉代国统一北方）；chinaknowledge 前秦表。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "(陕西省 - 汉中6107 - 安康6109) + 陇东8县",
           "change_370": "基底 + 前燕352变化（修正后，含徐州五县）",
           "change_371": "370年疆域 + 前仇池11县",
           "change_373": "371年疆域 + 四川省 + 重庆市 + 汉中6107 + 安康6109",
           "change_376": "373年疆域 + 甘肃省 + 宁夏回族自治区 + 代地14县",
           "change_383": "陕西省 + 山西省 + 陇东8县 + 天水/陇西10县（淝水后残部）",
           "sources": "Wikipedia 前秦（370/371/373/376年表）；chinaknowledge.org 前秦（370灭前燕、373取梁益、376灭前凉代国）"})

    # ---- 11. Western Yan 384-394: base Guanzhong 5 cities; 386 change Shanxi ----
    xy_base = GUANZHONG
    xy_386 = P(["山西省"])
    entry("西燕", 384, 394, "counties", xy_base,
          [(386, xy_386)],
          "【审计修正 P04】原基底为山西 + 陕西 + 河南三省全境（52.51 平方度），三地从未同时在手：384 年慕容泓仅起于关中（华阴），386 年慕容永东迁长子后始据山西，河南仅为东迁途经。修正后基底 = 关中五市（西安/铜川/宝鸡/咸阳/渭南，384-385 年关中核心；384 年实仅华阴一带，385 年得长安，1 年之差并入基底）。新增变化 386：慕容永率众东归，击败苻丕，据长子称帝，西燕疆域转为山西（上党/建兴/新兴/河东/太原诸郡，“南抵轩关，北至新兴，东依太行，西临黄河”）。来源：Wikipedia 西燕（384 华阴起兵、385 陷长安、386 慕容永东归据长子、394 灭；州郡列表慕容永时代）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "关中五市 (adcode 6101-6105)",
           "change_386": "山西省（慕容永东迁长子）",
           "sources": "Wikipedia 西燕（386年慕容永东归，据长子称帝；疆域南抵轩关北至新兴）"})

    # ---- 12. Later Yan 384-407: 394 change +Shanxi ----
    hy_base = orig("后燕", 384)
    hy_394 = U(hy_base, P(["山西省"]))
    entry("后燕", 384, 407, "mixed", hy_base,
          [(394, hy_394), (397, orig("后燕", 384, 397))],
          "【审计修正 P04】新增变化 394：后燕灭西燕，得并州（山西）——慕容垂 394 年攻陷长子杀慕容永，西燕亡；此前基底无山西，而后燕全盛疆域明载“河北、山东及辽宁、山西、河南大部”。397 变化（辽西余部）原样保留。基底河北/辽宁/山东/河南全省为 384 年省级近似（慕容垂当时仅据中山一带，385-387 年始取山东/河南/辽西），未重建为县级。来源：Wikipedia 西燕（394年后燕攻陷长子，西燕灭亡）；360doc《十六国（七）》（后燕全盛有河北、山东、辽宁、山西、河南大部）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_394": "基底 + 山西省（灭西燕得并州）",
           "sources": "Wikipedia 西燕（394年后燕陷长子）；360doc 十六国（七）后燕全盛疆域"})

    # ---- 13. Later Qin 384-417: base rebuild; 405 peak ----
    hq_base = U(D(P(["陕西省"]), U(HANZHONG, ANKANG, SHANGLUO)), LONGDONG)
    hq_405 = U(hq_base, HANZHONG, ANKANG, SHANGLUO, LONGXI, BAOHAN,
                CP(["1408", "1410"]), P(["河南省"]),
                CP(["6206", "6203"]), CP(["3203", "3213"]))
    entry("后秦", 384, 417, "mixed", hq_base,
          [(405, hq_405)],
          "【审计修正 P04】原基底为陕西 + 河南 + 甘肃 + 四川四省全境（125.94 平方度），严重失实：384 年姚苌仅据渭北（北地郡）+ 陇东；四川全省从未属后秦（仅 405-407 年短暂得汉中/巴蜀北部）；河南全省与甘肃全省亦非建国时疆域。修正后基底 =（陕西 - 汉中 - 安康 - 商洛）+ 陇东（关中/渭北 + 陇东，约 16.16 平方度；386 年得长安后关中全境亦在此数内）。新增变化 405：姚兴极盛（《后秦州郡列表》：394 年灭前秦尽有关中，396 年得河东、平阳，397 年得弘农、上洛，399 年得洛阳、荥阳、陈留，400 年灭西秦得陇西，403 年灭后凉得武威及南阳、颍川、梁、陈，405 年得汉中、汝南，势力最大，共据司、雍、秦、河、凉、并、豫、兖、徐、荆、梁十一州）= 基底 + 汉中/安康/商洛 + 天水/陇西/临夏 + 河东/平阳（运城/临汾）+ 河南省 + 武威/金昌 + 徐州（徐州/宿迁）。406-416 年失凉州/梁州/河州及豫、兖、徐为渐进收缩，417 年灭亡，未单列。河南东北部（滑台/濮阳）当时属北魏/后燕，河南全省仍为省级近似。来源：Wikipedia《后秦州郡列表》《姚兴》。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "(陕西省 - 汉中6107 - 安康6109 - 商洛6110) + 陇东8县",
           "change_405": "基底 + 汉中6107 + 安康6109 + 商洛6110 + 天水/陇西10县 + 临夏州6229 + 运城1408 + 临汾1410 + 河南省 + 武威6206 + 金昌6203 + 徐州3203 + 宿迁3213",
           "sources": "Wikipedia《后秦州郡列表》（384渭北称王、386据长安、394尽有关中、396河东平阳、399洛阳、400陇西、403武威、405汉中汝南极盛）"})

    # ---- 14. Later Liang 386-403: base Hexi whole; 397 -Zhangye; 400 -Jiuquan/Dunhuang ----
    hl_core = C(["凉州区", "民勤县", "古浪县", "天祝藏族自治县",
                 "金川区", "永昌县"])
    hl_zhangye = C(["甘州区", "临泽县", "高台县", "山丹县", "民乐县",
                    "肃南裕固族自治县"])
    hl_jiuquan = C(["肃州区", "金塔县", "敦煌市", "瓜州县", "玉门市",
                    "肃北蒙古族自治县", "阿克塞哈萨克族自治县"])
    hl_base = U(hl_core, hl_zhangye, hl_jiuquan)
    hl_397 = U(hl_core, hl_jiuquan)
    entry("后凉", 386, 403, "counties", hl_base,
          [(397, hl_397), (400, hl_core)],
          "【审计修正 P04】原基底仅武威/金昌/张掖东段（4.80 平方度），缺酒泉/敦煌：吕光 385 年入姑臧时“前凉旧壤，宛然如昨”，河西走廊全境（武威/张掖/酒泉/敦煌）皆归吕光，敦煌至 400 年李暠割据前一直属后凉。修正后基底 = 河西全境。新增变化 397：北凉起于张掖（段业称凉州牧），后凉失张掖。新增变化 400：西凉李暠据敦煌，后凉失酒泉/敦煌，仅存姑臧、苍松、番禾一带，至 403 年降后秦。西域“西至葱岭”为吕光 382-385 年远征的名义臣服，无长史/郡设置，不绘。来源：新浪《何为“五凉”》（吕光入姑臧、前凉旧壤宛然如昨、灭亡时仅存姑臧苍松番禾；李暠400年据敦煌建西凉）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "武威/金昌6县 + 张掖6县 + 酒泉/敦煌7县（河西全境）",
           "change_397": "基底 - 张掖6县（北凉起）",
           "change_400": "武威/金昌6县（西凉据敦煌）",
           "sources": "新浪《何为五凉》（后凉初据姑臧时前凉旧壤宛然如昨；400年李暠据敦煌）"})

    # ---- 15. Southern Liang 397-414: base -Linxia city ----
    nl_base = D(orig("南凉", 397), C(["临夏市"]))
    entry("南凉", 397, 414, "counties", nl_base, [],
          "【审计修正 P04】原基底含临夏市（枹罕）：枹罕为西秦都城（409-431）与后秦属地，从未属南凉。修正后基底去临夏市。406-410 年得姑臧又弃姑臧的摆动、404-408 年降后秦又复称的间断未单列（县界与年份细节不足，姑臧一带亦与北凉/后秦重叠）。来源：《晋书·秃发乌孤载记》《资治通鉴》；Wikipedia Southern Liang（406年得姑臧、410年弃姑臧、404年降后秦、408年复称）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "原基底 - 临夏市（枹罕属西秦/后秦）",
           "sources": "Wikipedia Southern Liang（406得姑臧、410弃姑臧）；《晋书·秃发乌孤载记》"})

    # ---- 16. Northern Liang 397-439: base Zhangye only; 411 +Wuwei/Jinchang; 421 +Jiuquan/Dunhuang ----
    bl_base = C(["甘州区", "临泽县", "高台县", "山丹县", "民乐县",
                 "肃南裕固族自治县"])
    bl_411 = U(bl_base, C(["凉州区", "民勤县", "古浪县", "天祝藏族自治县",
                            "金川区", "永昌县"]))
    bl_421 = U(bl_411, C(["肃州区", "金塔县", "敦煌市", "瓜州县", "玉门市",
                           "肃北蒙古族自治县", "阿克塞哈萨克族自治县"]))
    entry("北凉", 397, 439, "counties", bl_base,
          [(411, bl_411), (421, bl_421), (439, orig("北凉", 397, 439))],
          "【审计修正 P04】原基底（13.58 平方度）含武威（凉州区/民勤县）与酒泉/敦煌（肃州区/金塔县/敦煌市/瓜州县），皆非 397 年疆域：397 年段业/沮渠蒙逊仅据张掖（建康）；武威属后凉至 403 年、南凉 406-410 年，北凉 411 年始取姑臧；酒泉/敦煌属后凉至 400 年、西凉 400-421 年，北凉 421 年灭西凉始得。修正后基底 = 张掖 6 县。新增变化 411：取姑臧（武威/金昌）。新增变化 421：灭西凉，得酒泉/敦煌。439 变化（高昌区，沮渠余部退保高昌）原样保留——注：条目终于 439 年，该变化显示跨度为零，仅作记录。来源：新浪《何为“五凉”》（段业397年张掖起兵；蒙逊421年灭西凉取酒泉敦煌；439年北魏灭北凉）；Wikipedia Southern Liang（411年蒙逊攻占姑臧）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "张掖6县（甘州区/临泽县/高台县/山丹县/民乐县/肃南裕固族自治县）",
           "change_411": "基底 + 武威/金昌6县",
           "change_421": "411年疆域 + 酒泉/敦煌7县",
           "change_439": "保留原高昌区变化（余部退保高昌，零显示跨度）",
           "sources": "新浪《何为五凉》；Wikipedia Southern Liang（411年蒙逊取姑臧）"})

    # ---- 17. Western Liang 400-421: base -Jinta; 405 +Jiuquan ----
    xl_base = D(orig("西凉", 400), C(["金塔县"]))
    xl_405 = U(xl_base, C(["肃州区", "金塔县"]))
    entry("西凉", 400, 421, "counties", xl_base,
          [(405, xl_405)],
          "【审计修正 P04】原基底含金塔县（酒泉）：400 年李暠仅据敦煌（敦煌/瓜州/玉门一带），酒泉当时属北凉/后凉，李暠 405 年取酒泉后迁都酒泉。修正后基底去金塔县。新增变化 405：取酒泉（肃州区/金塔县），迁都酒泉。来源：新浪《何为“五凉”》（李暠400年据敦煌建西凉、405年迁都酒泉）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "原基底 - 金塔县",
           "change_405": "基底 + 肃州区 + 金塔县（取酒泉，迁都）",
           "sources": "新浪《何为五凉》（李暠400年据敦煌，405年迁都酒泉）"})

    # ---- 18. Huan Chu 403-404: base = Eastern Jin 347 extent ----
    entry("桓楚", 403, 404, "mixed", dj_347, [],
          "【审计修正 P04】原基底仅长江中下游 5 省（75.57 平方度）：桓玄 403 年篡东晋，控制的是东晋全境（含两广/福建/浙江/巴蜀/云南/汉中），非仅长江中下游。修正后基底 = 东晋 347 年疆域（江南 9 省 + 安康 + 汉中 + 四川/重庆 + 云南）。403-404 年东晋条目仍在时间轴上重叠，属单一条目模型固有限制（篡位期间东晋应暂停显示，模型不支持）。来源：《晋书·桓玄传》《资治通鉴》（403年桓玄篡位称帝，国号楚）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "东晋347年疆域（江南9省 + 安康6109 + 汉中6107 + 四川省 + 重庆市 + 云南省）",
           "sources": "《晋书·桓玄传》《资治通鉴》（桓玄403年篡晋，控制东晋全境）"})

    # ---- 19. Northern Yan 407-436: 410 change +Liaodong/Tangshan-Qinhuangdao ----
    by_base = orig("北燕", 407)
    by_410 = U(by_base, C(["辽阳县", "灯塔市", "白塔区", "文圣区", "宏伟区",
                            "弓长岭区", "太子河区", "海城市", "卢龙县",
                            "迁安市", "抚宁区", "昌黎县", "滦州市",
                            "乐亭县"]))
    entry("北燕", 407, 436, "counties", by_base,
          [(410, by_410)],
          "【审计修正 P04】原基底仅辽西 + 承德（3.41 平方度），缺辽东郡与幽州辽西郡沿海：据《十六国疆域志》卷十四，北燕统平州、幽州、冀州、并州、青州，辽东郡领县十三（襄平/汶/居就/乐就/安市/西安/新昌/力城/平郭/险渎/和阳/武次/西次），辽西郡领县六（阳乐/肥如/海阳/令支/宿军/建安/临渝）；太兴二年（410 年）八月石城、辽东、营、成周等郡并降。新增变化 410：+ 辽东（辽阳县/灯塔市/辽阳市辖区/海城市）+ 唐山/秦皇岛（卢龙/迁安/抚宁/昌黎/滦州/乐亭）。青州营丘郡为侨置流人郡，非实土，未计；乐浪/带方/玄菟在今朝鲜半岛，GeoJSON 覆盖之外。来源：《十六国疆域志》卷十四（北燕辽东郡领县十三、太兴二年诸郡并降）；Wikipedia 辽宁历史（北燕 409 年都龙城，436 年北魏入占龙城，辽东为高句丽所控）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_410": "基底 + 辽阳8县市 + 卢龙县/迁安市/抚宁区/昌黎县/滦州市/乐亭县",
           "sources": "《十六国疆域志》卷十四（北燕辽东郡领县十三；太兴二年诸郡并降）"})

    # ---- 20. Xia 407-431: 418 +Guanzhong; 427 Pingliang+Shangjun ----
    x_base = orig("夏", 407)
    x_418 = U(x_base, GUANZHONG)
    x_427 = CP(["6208", "6106"])
    entry("夏", 407, 431, "counties", x_base,
          [(418, x_418), (427, x_427)],
          "【审计修正 P04】新增变化 418：赫连勃勃乘东晋灭后秦之机取长安（《晋书·赫连勃勃载记》、子夜星：417 年东晋灭后秦，勃勃击败晋兵取长安），夏得关中五市。新增变化 427：北魏攻破统万（426-427 年太武帝攻夏，427 年破统万城，赫连昌逃），夏仅存平凉 + 上郡（赫连定据平凉，430 年夏亡于平凉）；修正后 427 变化 = 平凉市 + 延安市。来源：《晋书·赫连勃勃载记》《资治通鉴》；Wikipedia Northern Wei（426年太武帝攻夏、430年夏亡于平凉）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "change_418": "基底 + 关中五市 (adcode 6101-6105)",
           "change_427": "平凉市6208 + 延安市6106（统万失，退守平凉/上郡）",
           "sources": "《晋书·赫连勃勃载记》；Wikipedia Northern Wei（427年北魏破统万，430年夏亡于平凉）"})

    # ---- 21. Liu Song 420-479 ----
    ls_base = U(P(SOUTH11), P(["山东省", "河南省", "云南省"]), HANZHONG, ANKANG)
    jiaodong = CP(["3702", "3706", "3710", "3711", "3713"])
    ls_423 = U(D(D(ls_base, P(["河南省"])), P(["山东省"])), jiaodong)
    # 淮北 removal: 淮安市去盱眙/金湖（淮河南岸，469年后仍属刘宋）
    huaibei = D(CP(["3203", "3213", "3208", "3207", "3413", "3416", "3406",
                    "3412"]), C(["盱眙县", "金湖县"]))
    ls_469 = D(D(ls_423, jiaodong), huaibei)
    entry("刘宋", 420, 479, "mixed", ls_base,
          [(423, ls_423), (469, ls_469)],
          "【审计修正 P04】原基底为江南 11 省（187.29 平方度），漏了建国时在手的山东、河南、云南（宁州）、汉中/安康（梁州）：刘裕 410 年灭南燕得山东、417 年灭后秦得河南/关中/汉中，418 年仅失关中，420 年刘宋疆域“东自青、兖二州，西至潼关”，以黄河为界。修正后基底 = 江南 11 省 + 山东 + 河南 + 云南 + 汉中 + 安康。新增变化 423：刘裕死，北魏攻下河南三镇（洛阳、虎牢、滑台），占司、兖、豫，界线项城-济南，刘宋仅保山东半岛（青岛/烟台/威海/日照/临沂）与淮北。新增变化 469：薛安都等以彭城降魏，北魏四年内取山东、淮北所有城镇，刘宋以淮河为界（去胶东/日照/临沂与徐州/宿迁/淮安/连云港/宿州/亳州/淮北/阜阳）。430 年北伐一度收复河南、431 年复失的短暂摆动未单列；汉中失于北魏的具体年份未核实（约 450 年代），未单列，469 年疆域仍含汉中/安康，待核。来源：Wikiwand 刘宋（疆域变动：420-422 以黄河为界；423 失河南三镇；466-469 失齐鲁皖北苏北）；cecet《五胡乱华》（422-423 北魏取洛阳虎牢滑台东阳，466 薛安都降魏淮北四州尽入北魏）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "江南11省 + 山东省 + 河南省 + 云南省 + 汉中6107 + 安康6109",
           "change_423": "基底 - 河南省 - 山东省 + 胶东/日照/临沂 (adcode 3702/3706/3710/3711/3713)",
           "change_469": "423年疆域 - 胶东/日照/临沂 - 淮北 (adcode 3203/3213/3208/3207/3413/3416/3406/3412)",
           "sources": "Wikiwand 刘宋疆域变动；cecet《五胡乱华》（423年失河南三镇、466年薛安都降魏）"})

    # ---- 22. Southern Qi 479-502: base +Yunnan ----
    nq_base = U(P(SOUTH11), P(["云南省"]))
    entry("南齐", 479, 502, "provinces", nq_base, [],
          "【审计修正 P04】原基底为江南 11 省（187.29 平方度），漏云南（宁州）：南齐承刘宋之疆，宁州（云南，爨氏臣服）仍属南朝。修正后基底 + 云南省。500-501 年裴叔业以寿阳降魏、北魏取汉中未单列（寿阳约 0.3 平方度；汉中不在基底内）。来源：Wikipedia 刘宋（西南包括云南）；《南齐书》《资治通鉴》（宁州属南朝）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "江南11省 + 云南省",
           "sources": "Wikipedia 刘宋（西南包括云南）；《南齐书》"})

    # ---- 23. Liang 502-557: base +Yunnan; 554 rebuild ----
    liang_base = U(P(SOUTH11), P(["云南省"]))
    liang_554 = D(D(D(liang_base, P(["四川省", "重庆市"])),
                    XIANGYANG8), U(JIANGLING8, CP(["3404"])))
    entry("梁", 502, 557, "provinces", liang_base,
          [(554, liang_554)],
          "【审计修正 P04】基底 + 云南省（宁州属梁，见南齐条）。原 554 变化仅去四川/重庆（133.80 平方度），仍含湖北全省：襄阳 550 年已属西魏、江陵 554 年陷于西魏（西梁立），寿阳 549 年已属北齐，皆不应再属梁。修正后 554 变化 = 基底 - 四川/重庆 - 襄阳 8 县 - 江陵 8 县 - 淮南市（寿县/凤台一带）。合肥/历阳 555 年失，未在 554 变化中扣除（1 年之差，附注）。来源：《梁书》《资治通鉴》（553 年西魏取四川、554 年陷江陵）；Wikipedia 北周灭北齐之战（549 年北齐取寿阳前史）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "江南11省 + 云南省",
           "change_554": "基底 - 四川省 - 重庆市 - 襄阳8县 - 江陵8县 - 淮南市3404",
           "sources": "《梁书》《资治通鉴》（554年西魏陷江陵取四川）"})

    # ---- 24. Eastern Wei 534-550: base -Hedong 6 -Nanyang 8 ----
    dw_base = D(D(orig("东魏", 534), HEDONG6), NANYANG8)
    entry("东魏", 534, 550, "mixed", dw_base, [],
          "【审计修正 P04】原基底用山西省与河南省全境（74.36 平方度），与西魏基底重叠：河东 6 县（盐湖/永济/芮城/河津/闻喜/夏县，蒲坂一带）与南阳 8 县（宛城/卧龙/南召/方城/西峡/内乡/淅川/邓州）自 534 年分裂起属西魏（西魏基底明列此 14 县），东魏实据山西东部与河南中东部。修正后基底去此 14 县。来源：《周书》《魏书》（534 年北魏分裂，宇文泰据关中、河东、南阳，高欢据河北、山东、河南、山西东部）。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "原基底 - 河东6县 - 南阳8县",
           "sources": "《周书》《魏书》（534年东西分裂，河东、南阳属西魏）"})

    # ---- 25. Northern Qi 550-577: same fix as Eastern Wei ----
    bq_base = D(D(orig("北齐", 550), HEDONG6), NANYANG8)
    entry("北齐", 550, 577, "mixed", bq_base, [],
          "【审计修正 P04】同东魏条：原基底山西/河南全境与西魏/北周重叠，河东 6 县与南阳 8 县自 534 年起属西魏（后属北周），不在北齐手。修正后基底去此 14 县。来源：同东魏条；《北齐书》《资治通鉴》。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "原基底 - 河东6县 - 南阳8县",
           "sources": "《北齐书》《资治通鉴》；534年分裂（河东、南阳属西魏）"})

    # ---- 26. Chen 557-589: base Yangtze-clipped; 573 +north of Yangtze; 578 = base ----
    chen_base = U(WU.intersection(U(P(["江苏省", "安徽省"]))),
                  P(["浙江省", "福建省", "江西省", "湖南省", "广东省",
                     "广西壮族自治区"]))
    jiangbei = U(CP(["3404", "3401", "3210", "3212", "3208", "3213",
                     "3207", "3416", "3413", "4117"]),
                 C(["和县", "含山县", "六合区", "海安市", "如皋市", "如东县",
                    "霍邱县", "邳州市", "睢宁县"]))
    chen_573 = U(chen_base, jiangbei)
    entry("陈", 557, 589, "mixed", chen_base,
          [(573, chen_573), (578, chen_base)],
          "【审计修正 P04】原基底为江苏/浙江/福建/江西/湖南/广东/广西/安徽 8 省全境（116.23 平方度），含苏北/皖北（淮北）：陈的北界是长江，苏北/皖北当时属北齐/北周。修正后基底 = 浙江/福建/江西/湖南/广东/广西全境 + 江苏/安徽长江以南（取吴 tile ∩ 苏皖，沿长江/武陵分界，与试片三国画法一致）。新增变化 573：太建北伐，吴明彻取淮南（寿阳/合肥/历阳/秦郡/庐江）及淮北一部（淮阴/朐山/谯郡/蕲城/新蔡/下邳），陈得江北淮南、淮北之地。新增变化 578：北周王轨取徐州/淮口、吴明彻被俘，陈失江北（广陵/淮南余部 579 年失，并入 578，1 年之差附注）；此后陈疆复为长江以南。徐州城（彭城）573-578 年属北周，未计入。泰州/南通一带随广陵归陈，县级对照存疑，附注。来源：Wikipedia《太建北伐》（573年取寿阳合肥历阳秦郡庐江蕲城谯郡淮阴朐山海安；578年王轨取徐州淮口，吴明彻被俘，陈失江北）；《陈书》《资治通鉴》。",
          {"period": "period_04_three_kingdoms", "verdict": "FIXED",
           "base": "浙江省/福建省/江西省/湖南省/广东省/广西壮族自治区 + (吴 tile ∩ 江苏省/安徽省)",
           "change_573": "基底 + 江北 (adcode 3404/3401/3210/3212/3208/3213/3207/3416/3413/4117 + 和县/含山县/六合区/海安市/如皋市/如东县/霍邱县/邳州市/睢宁县)",
           "change_578": "基底（失江北）",
           "sources": "Wikipedia《太建北伐》（573年陈取淮南淮北，578年王轨取徐州淮口陈失江北）"})

    out.sort(key=lambda s: (s["start"], s["name"]))
    path = os.path.join(BASE, "dataset",
                        "territory_audit_fixes_period_04.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"period": "period_04_three_kingdoms",
                   "total_fixed": len(out), "states": out}, f,
                  ensure_ascii=False)
    print("wrote %s: %d fixed entries" % (path, len(out)))


if __name__ == "__main__":
    main()
