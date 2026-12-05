#!/usr/bin/env python3
"""B组（秦汉）修复补丁 — 中国5000年历史视频全数据核对（2026-12-01）。

修复范围（只读核对已完成，用户已定按意见修）：
  漏了 3 条：B-L15 哀牢、B-L16 东胡、B-L18 西楚/汉 territory_map 缺两行
  错了 8 条：B-E1..B-E8（含口径 P5 = B-E2 刘婴 6-8 -> 6-9）
不直接改正式数据文件：本脚本由总指挥统一应用。
用法：
  python3 fix_patch_B.py [BASE_DIR]     # 默认 BASE_DIR = 本脚本所在目录
测试方法：把要改的 7 个文件拷到 ~/workspace/fix_B_test/ 下跑本脚本，验证通过后再交
  （/tmp 是 512MB tmpfs，多组 200MB+ 副本会撑满导致 cp 出 0 字节文件，勿用 /tmp）。
  mkdir -p ~/workspace/fix_B_test/dataset
  cp merged_states.json full_events_verified.json full_rulers.json ~/workspace/fix_B_test/
  cp dataset/all_states.json dataset/territory_map.json dataset/state_polygons.json dataset/period_03_warring_qin_han.json ~/workspace/fix_B_test/dataset/
  python3 fix_patch_B.py ~/workspace/fix_B_test

修改的文件（7 个）：
  merged_states.json、dataset/all_states.json、dataset/territory_map.json、
  dataset/state_polygons.json、full_events_verified.json、full_rulers.json、
  dataset/period_03_warring_qin_han.json（三处镜像同步：同一国家 datum 在
  merged / all_states / period_03 三处；只改前两处、一次重建即回退，
  build_merged_states.py 按 (name,start,end) 查 period_of，缺行即 KeyError）
不碰：AUDIT_* 报告、RULES.md、skill 文件、timeline_engine.py、territories.py、
      gen_full_config.py、full_video_v1_config.json。不渲染，不推 GitHub。

纪律：
- 开头校验基线，基线不对就报错退出（绝不静默改错文件）。
- state_polygons.json 是 200MB 单行 JSON：绝不 json.load 整文件，全部经
  polytools.find_entries / replace_entry / append_entry / check_parses。
- 县级几何经 bigfix_lib（counties/ 县级数据 + shapely 求并），一次只算一个国家。
- 来源不实的新内容不写、不填，宁可留空/标未核实。哀牢、东胡建国年不详，不编年份。
"""
import json
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE = sys.argv[1] if len(sys.argv) > 1 else SCRIPT_DIR
sys.path.insert(0, SCRIPT_DIR)

import polytools as pt
import bigfix_lib as bl
from shapely.geometry import shape, mapping, Point
from shapely.ops import unary_union

# ---------------------------------------------------------------- 文件路径
P_MERGED = os.path.join(BASE, "merged_states.json")
P_ALL = os.path.join(BASE, "dataset", "all_states.json")
P_TM = os.path.join(BASE, "dataset", "territory_map.json")
P_POLY = os.path.join(BASE, "dataset", "state_polygons.json")
P_EVENTS = os.path.join(BASE, "full_events_verified.json")
P_RULERS = os.path.join(BASE, "full_rulers.json")
P_PERIOD03 = os.path.join(BASE, "dataset", "period_03_warring_qin_han.json")

# ---------------------------------------------------------------- 测试点
SHIQU = (98.0, 33.0)        # 石渠（川西高原，E4）
SONGPAN = (103.6, 32.64)    # 松潘（汶山郡西界，E4 对照：须保留）
ABA = (101.9, 32.9)         # 阿坝县（B-U5 未核实：不动，须保留现状）
KANGDING = (101.96, 30.05)  # 康定（甘孜，E4 须划出）
DANBA = (101.88, 30.88)     # 丹巴（甘孜，E4 须划出）
LUDING = (102.23, 29.92)    # 泸定（甘孜，E4 须划出）
YAAN = (103.0, 29.98)       # 雅安（蜀郡严道一带，E4 须保留）
ZHANGZHOU = (117.65, 24.51)  # 漳州市区（漳州北部，E5/E6）
QUANZHOU = (118.58, 24.87)  # 泉州（E5/E6）
XIAMEN = (118.09, 24.48)    # 厦门（E5/E6）
YUNXIAO = (117.28, 23.95)   # 云霄（梁山以南，E6 南越保留）
ZHAOAN = (117.17, 23.71)    # 诏安（梁山以南，E6 南越保留）
ZHANGPU_S = (117.7, 24.05)   # 漳浦南部（梁山以南，E6 南越保留；县内陆地点）
DONGSHAN = (117.42, 23.71)  # 东山岛（梁山以南，E6 南越保留；历史上属诏安县地）
HAIKOU = (110.32, 20.03)    # 海口（海南：西汉 -111 去、-110 含，须保持）

# ---------------------------------------------------------------- 县级拼合
AILAO_PREFS = ("5305", "5308", "5309", "5328", "5331")   # 保山/普洱/临沧/版纳/德宏
DONGHU_PREFS = ("1504", "1505", "1507", "1522",          # 赤峰/通辽/呼伦贝尔/兴安盟
                "2107", "2109", "2113", "2114")          # 锦州/阜新/朝阳/葫芦岛
GANZI_PREF = "5133"                                        # 甘孜州（E4 剔除）
ZHANGZHOU_N = [("芗城区", "3506"), ("龙文区", "3506"), ("龙海区", "3506"),
               ("长泰区", "3506"), ("南靖县", "3506"), ("平和县", "3506"),
               ("华安县", "3506")]                          # 漳州北部（E5/E6 闽越）
MINNAN_S_COUNTIES = [("云霄县", "3506"), ("诏安县", "3506"),
                     ("漳浦县", "3506"), ("东山县", "3506")]  # 闽南南部（E5 -111）


def fail(msg):
    raise SystemExit("BASELINE FAIL: " + msg)


def wait_for_memory(min_mb=3500, timeout_s=1800):
    """内存门：在每次重操作（find/replace/append/check_parses）前等可用内存。

    2026-12-01 教训：polytools 的 find/replace 要整文件读成 str 再切片拼接，
    单次峰值约 1.8GB；兄弟组（C/D/E/F）同时跑时本机 7.9GB 物理内存会被挤爆，
    本补丁已两次在 Phase 2 被 OOM 杀死（第 4 次测试跑到西汉 E8 后被杀）。
    与其被杀，不如在重操作前等兄弟组让出内存；等不到就明错退出，不静默硬闯。
    """
    deadline = time.time() + timeout_s
    while True:
        avail = None
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    avail = int(line.split()[1]) // 1024
                    break
        if avail is not None and avail >= min_mb:
            return avail
        if time.time() > deadline:
            fail("wait_for_memory timeout: available %s MB < %d MB"
                 % (avail, min_mb))
        print("[mem] available %s MB < %d MB, waiting 20s..."
              % (avail, min_mb), flush=True)
        time.sleep(20)


def pin(geom, pt_xy):
    return geom.contains(Point(pt_xy[0], pt_xy[1]))


def geom_of(entry, year=None):
    # 不跑 make_valid：点测与差并操作不需要预先 valid；as_poly 在收尾校验。
    if year is None:
        return shape(entry["geometry"])
    for c in entry.get("changes", []):
        if c["year"] == year:
            return shape(c["geometry"])
    raise KeyError("no change %s in %s" % (year, entry["name"]))


def as_poly(geom):
    """轻量清理：只取 Polygon/MultiPolygon 部分，不跑 make_valid。

    difference()/union() 的有效输入结果本身有效；在 100k+ 顶点的整国几何上
    反复跑 make_valid 是内存峰值主因之一，只在结果 invalid 时才补跑一次。
    """
    g = geom
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        g = unary_union(parts)
    if g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty:
        raise ValueError("not polygonal/empty after op: %s" % g.geom_type)
    if not g.is_valid:
        g = bl.clean(g)
    return g


def count_specks(geom):
    """南海诸岛碎片：bbox 全在 lon 109-118.5 / lat 3-17 且面积 < 0.05 的小多边形。"""
    parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    n = 0
    area = 0.0
    for p in parts:
        mnx, mny, mxx, mxy = p.bounds
        if 109.0 <= mnx and mxx <= 118.5 and 3.0 <= mny and mxy <= 17.0 \
                and p.area < 0.05:
            n += 1
            area += p.area
    return n, area


def drop_specks(geom):
    parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    kept = []
    n = 0
    area = 0.0
    for p in parts:
        mnx, mny, mxx, mxy = p.bounds
        if 109.0 <= mnx and mxx <= 118.5 and 3.0 <= mny and mxy <= 17.0 \
                and p.area < 0.05:
            n += 1
            area += p.area
        else:
            kept.append(p)
    if not kept:
        raise ValueError("drop_specks removed everything")
    return as_poly(unary_union(kept)), n, area


def prefecture_units(prefs):
    names = sorted({f["properties"]["name"] for f in bl.load_counties()
                    if str(f["properties"]["adcode"])[:4] in prefs})
    for p in prefs:
        if not any(str(f["properties"]["adcode"]).startswith(p)
                   for f in bl.load_counties()):
            fail("prefecture %s has no counties in counties/" % p)
    if len(names) != len(set(names)):
        fail("duplicate county names in prefecture_units %s" % (prefs,))
    return names


def prefecture_union(prefs):
    return bl.clean(unary_union([bl.counties_by_prefix(p) for p in prefs]))


# ================================================================ Phase 0: 基线校验
print("== Phase 0: baseline checks ==")
merged = json.load(open(P_MERGED, encoding="utf-8"))
allst = json.load(open(P_ALL, encoding="utf-8"))
tm = json.load(open(P_TM, encoding="utf-8"))
events = json.load(open(P_EVENTS, encoding="utf-8"))
rulers = json.load(open(P_RULERS, encoding="utf-8"))
period03 = json.load(open(P_PERIOD03, encoding="utf-8"))

# period_03 基线：56 行；哀牢/东胡/西楚/汉均不在内（西楚/汉缺 period 行是
# 2026-11-30 add_xichu_han.py 留下的已知缺口，见 FIX_REPORT_B；本补丁不越界补）
if len(period03["states"]) != 56:
    fail("period_03 len %d != 56" % len(period03["states"]))
p3names = [s["name"] for s in period03["states"]]
if any(n in p3names for n in ("哀牢", "东胡", "西楚", "汉")):
    fail("period_03 already has 哀牢/东胡/西楚/汉")

mnames = [s["name"] for s in merged["states"]]
if len(merged["states"]) != 449:
    fail("merged_states len %d != 449" % len(merged["states"]))
if "哀牢" in mnames or "东胡" in mnames:
    fail("merged_states already has 哀牢/东胡")
if "西楚" not in mnames or "汉" not in mnames:
    fail("merged_states lacks 西楚/汉")
if allst.get("total") != 470 or len(allst["states"]) != 470:
    fail("all_states total/len != 470")
anames = [s["name"] for s in allst["states"]]
if "哀牢" in anames or "东胡" in anames:
    fail("all_states already has 哀牢/东胡")
if tm.get("total") != 469 or len(tm["states"]) != 469:
    fail("territory_map total/len != 469")
tnames = [s["name"] for s in tm["states"]]
if any(n in tnames for n in ("西楚", "汉", "哀牢", "东胡")):
    fail("territory_map already has 西楚/汉/哀牢/东胡")

# 成家基线（B-E7）
chengjia_m = [s for s in merged["states"] if s["name"] == "成家"]
if len(chengjia_m) != 1:
    fail("merged 成家 != 1")
chengjia_m = chengjia_m[0]
if chengjia_m["territory"] != "今四川、重庆、陕西南部、湖北西部":
    fail("merged 成家 territory mismatch: %r" % chengjia_m["territory"])
if chengjia_m["territory_provinces"] != ["四川省", "重庆市", "陕西省", "湖北省"]:
    fail("merged 成家 territory_provinces mismatch")
chengjia_a = [s for s in allst["states"] if s["name"] == "成家"]
if len(chengjia_a) != 1 or chengjia_a[0]["territory"] != chengjia_m["territory"]:
    fail("all_states 成家 mismatch")
chengjia_p3 = [s for s in period03["states"] if s["name"] == "成家"]
if len(chengjia_p3) != 1 or chengjia_p3[0]["territory"] != chengjia_m["territory"]:
    fail("period_03 成家 mismatch")
if chengjia_p3[0]["territory_provinces"] != chengjia_m["territory_provinces"]:
    fail("period_03 成家 territory_provinces mismatch")
# 注意：period_03 成家 notes（25年自立为蜀王、26年称帝）与 merged/all_states
# （24年自立为蜀王、25年四月称帝）本就不同，是既有分歧，不在本补丁范围（E7
# 只改 territory 文字与省份表），此处只校验 territory/provinces，不动 notes。
chengjia_tm = [s for s in tm["states"] if s["name"] == "成家"]
if len(chengjia_tm) != 1:
    fail("tm 成家 != 1")
chengjia_tm = chengjia_tm[0]
CHENGJIA_TM_UNITS = ["四川省", "重庆市", "汉台区", "南郑区", "勉县", "洋县",
                     "城固县", "西乡县", "宁强县", "略阳县", "镇巴县", "汉滨区",
                     "汉阴县", "石泉县", "紫阳县", "岚皋县", "平利县", "白河县",
                     "旬阳市", "茅箭区", "郧阳区", "郧西县", "竹山县", "竹溪县",
                     "房县", "丹江口市", "恩施市", "利川市", "建始县", "巴东县",
                     "宣恩县", "咸丰县", "来凤县", "鹤峰县"]
if chengjia_tm["units"] != CHENGJIA_TM_UNITS:
    fail("tm 成家 units mismatch")

# 事件 / 君主基线（B-E1/E2/E3）
seg207 = [s for s in events["key_years"] if s["year"] == -207]
seg206 = [s for s in events["key_years"] if s["year"] == -206]
if len(seg207) != 1 or seg207[0].get("ruler_panel") != "西汉":
    fail("-207 ruler_panel != 西汉")
if "（-207段亦用西汉/刘邦的表）" not in seg206[0].get("ruler_panel_note", ""):
    fail("-206 ruler_panel_note lacks expected parenthetical")
liuying = [r for r in rulers["rulers"]["西汉"]["rulers"] if r["name"] == "刘婴"]
if len(liuying) != 1 or liuying[0]["reign"] != "6-8":
    fail("刘婴 reign != 6-8")
if "孺子刘婴6-8（8年被废，9年王莽建新）" not in rulers["rulers"]["西汉"]["source"]:
    fail("西汉 source note mismatch for 刘婴")
wangmang = [r for r in rulers["rulers"]["新朝"]["rulers"] if r["name"] == "王莽"]
if len(wangmang) != 1 or wangmang[0]["title"] != "":
    fail("王莽 title != empty")

# 多边形基线：total 字段 + 各条目点测（2026-12-01 探查实测值）
with open(P_POLY, encoding="utf-8") as f:
    head = f.read(64)
import re as _re
_m = _re.search(r'"total":\s*(\d+)', head)
if not _m or int(_m.group(1)) != 472:
    fail("state_polygons total != 472 (head %r)" % head)


def poly_entry(name):
    wait_for_memory()
    hits = pt.find_entries(P_POLY, name)
    if len(hits) != 1:
        fail("polygons %s hits %d != 1" % (name, len(hits)))
    return hits[0][2]


poly_base = {}
for _name in ("秦朝", "西汉", "新朝", "东汉", "南越", "闽越"):
    poly_base[_name] = poly_entry(_name)

# E4 基线：石渠点须在下列快照内，其余须不在
E4_IN = {"秦朝": [None, -215, -214, -209],
         "西汉": [None, -194, -192, -138, -127, -121, -111, -110, -109, -108,
                  -60, -37, -28],
         "新朝": [None, 14],
         "东汉": [36, 48, 91, 216]}
for _name, _years in E4_IN.items():
    _e = poly_base[_name]
    for _y in [None] + [c["year"] for c in _e.get("changes", [])]:
        _g = geom_of(_e, _y)
        _want = _y in _years
        if pin(_g, SHIQU) != _want:
            fail("E4 baseline: %s %s 石渠 in=%s want %s"
                 % (_name, _y, pin(_g, SHIQU), _want))
# E4 对照：松潘/阿坝在西汉 -111 起须在（不动）
for _y in (-111, -110, -60):
    _g = geom_of(poly_base["西汉"], _y)
    if not pin(_g, SONGPAN) or not pin(_g, ABA):
        fail("E4 baseline: 西汉 %s 松潘/阿坝应 IN" % _y)
# E5 基线：闽南三点在西汉全部快照均 OUT；海口仅 -110 起 IN
for _y in [None] + [c["year"] for c in poly_base["西汉"].get("changes", [])]:
    _g = geom_of(poly_base["西汉"], _y)
    for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
        if pin(_g, _p):
            fail("E5 baseline: 西汉 %s 闽南点应 OUT" % _y)
    if pin(_g, HAIKOU) != (_y is not None and _y >= -110):
        fail("E5 baseline: 西汉 %s 海口 in=%s" % (_y, pin(_g, HAIKOU)))
# E6 基线：南越含闽南三点 + 梁山以南四点；闽越全无
for _p in (ZHANGZHOU, QUANZHOU, XIAMEN, YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
    if not pin(geom_of(poly_base["南越"]), _p):
        fail("E6 baseline: 南越应含 %s" % (_p,))
    if pin(geom_of(poly_base["闽越"]), _p):
        fail("E6 baseline: 闽越不应含 %s" % (_p,))
# E8 基线：碎片数（2026-12-01 探查实测：南越 base 与西汉 -111 及以后各 127 个）
_n, _a = count_specks(geom_of(poly_base["南越"]))
if _n != 127 or abs(_a - 0.2911) > 0.005:
    fail("E8 baseline: 南越 base specks (%d, %s) != (127, 0.2911)" % (_n, _a))
for _c in poly_base["西汉"].get("changes", []):
    _n, _a = count_specks(shape(_c["geometry"]))
    if _c["year"] >= -111:
        if _n != 127 or abs(_a - 0.2911) > 0.005:
            fail("E8 baseline: 西汉 %s specks (%d, %s) != (127, 0.2911)"
                 % (_c["year"], _n, _a))
    elif _n != 0:
        fail("E8 baseline: 西汉 %s specks %d != 0" % (_c["year"], _n))
for _name in ("秦朝", "新朝", "东汉", "闽越"):
    _n, _a = count_specks(geom_of(poly_base[_name]))
    if _n != 0:
        fail("E8 baseline: %s base specks %d != 0" % (_name, _n))
    for _c in poly_base[_name].get("changes", []):
        _n, _a = count_specks(shape(_c["geometry"]))
        if _n != 0:
            fail("E8 baseline: %s %s specks %d != 0"
                 % (_name, _c["year"], _n))
# 释放基线抓取的大条目（Phase 2 会重找）；县级缓存留待几何准备用
del poly_base
import gc as _gc
_gc.collect()
print("baseline OK: merged 449 / all_states 470 / tm 469 / polygons 472 / period_03 56")

# ================================================================ 几何准备
print("== geometry prep ==")
GANZI = bl.counties_by_prefix(GANZI_PREF)
print("甘孜州面积: %.2f 平方度" % GANZI.area)
MINNAN_S = bl.counties_union(MINNAN_S_COUNTIES)
print("闽南南部（云霄/诏安/漳浦/东山）面积: %.2f 平方度" % MINNAN_S.area)
MINNAN_N = bl.counties_union(ZHANGZHOU_N + [("PREF:3505",), ("PREF:3502",)])
print("闽南北部+泉州+厦门面积: %.2f 平方度" % MINNAN_N.area)
AILAO_UNITS = prefecture_units(AILAO_PREFS)
AILAO_GEOM = prefecture_union(AILAO_PREFS)
print("哀牢：%d 县，面积 %.2f 平方度" % (len(AILAO_UNITS), AILAO_GEOM.area))
DONGHU_UNITS = prefecture_units(DONGHU_PREFS)
DONGHU_GEOM = prefecture_union(DONGHU_PREFS)
print("东胡：%d 县，面积 %.2f 平方度" % (len(DONGHU_UNITS), DONGHU_GEOM.area))
# 哀牢/东胡几何点测（都城/核心点须在内）
if not pin(AILAO_GEOM, (99.16, 25.11)):
    fail("哀牢几何不含保山点")
if not pin(DONGHU_GEOM, (118.95, 42.27)) or not pin(DONGHU_GEOM, (121.13, 41.10)):
    fail("东胡几何不含赤峰/锦州点")
# 几何准备完成：县级缓存不再需要，Phase 2 前释放（降内存峰值）
bl._counties = None
bl._cities = None
bl._provinces = None
import gc as _gc2
_gc2.collect()

# ================================================================ Phase 1: 小文件
print("== Phase 1: small files ==")

# ---- B-E1：-207 段 ruler_panel 西汉 -> 秦朝；-206 注记同步去掉过时括号
seg207[0]["ruler_panel"] = "秦朝"
seg207[0]["ruler_panel_note"] = (
    "panel 国家须在该年已建立；西汉建于-202年，-207年尚未建立。"
    "按纯 fall 段惯例改用灭亡方秦朝的君主表。")
seg206[0]["ruler_panel_note"] = seg206[0]["ruler_panel_note"].replace(
    "（-207段亦用西汉/刘邦的表），", "，")

# ---- B-E2/P5：刘婴 6-8 -> 6-9；B-E3：王莽 title "" -> "皇帝"
for r in rulers["rulers"]["西汉"]["rulers"]:
    if r["name"] == "刘婴":
        r["reign"] = "6-9"
rulers["rulers"]["西汉"]["source"] = rulers["rulers"]["西汉"]["source"].replace(
    "孺子刘婴6-8（8年被废，9年王莽建新）",
    "孺子刘婴6-9（9年正月王莽称帝，孺子退位为定安公；终年取退位年，与子婴口径一致）")
for r in rulers["rulers"]["新朝"]["rulers"]:
    if r["name"] == "王莽":
        r["title"] = "皇帝"

# ---- B-E7：成家 territory 文字 + territory_provinces 补云南、贵州
chengjia_m["territory"] = "今四川、重庆、陕西南部、湖北西部、云南中北部、贵州"
chengjia_m["territory_provinces"] = ["四川省", "重庆市", "陕西省", "湖北省",
                                     "云南省", "贵州省"]
chengjia_m["territory_map"]["source_rows"][0]["units"] = (
    CHENGJIA_TM_UNITS[:2] + ["云南省", "贵州省"] + CHENGJIA_TM_UNITS[2:])
chengjia_m["territory_map"]["source_rows"][0]["note"] = (
    "核心在四川、重庆（整省近似，重庆县级数据缺失故用直辖市级）；"
    "陕西南部汉中、安康与湖北西部十堰、恩施一带用县拼出；"
    "云南、贵州为益州南部（整省近似，实为云南中北部+贵州全省）。")
chengjia_m["notes"] = chengjia_m["notes"] + [
    "2026-12-01 B-E7：territory 文字与 territory_map 补云南、贵州"
    "（polygon 早已含云南中北部+贵州全省，文字滞后）。"]
chengjia_a[0]["territory"] = chengjia_m["territory"]
chengjia_a[0]["territory_provinces"] = list(chengjia_m["territory_provinces"])
chengjia_tm["units"] = (CHENGJIA_TM_UNITS[:2] + ["云南省", "贵州省"]
                        + CHENGJIA_TM_UNITS[2:])
chengjia_tm["note"] = chengjia_m["territory_map"]["source_rows"][0]["note"]

# ---- B-L15/B-L16：新国家 merged + all_states 行
AILAO_AREA = round(AILAO_GEOM.area, 2)
DONGHU_AREA = round(DONGHU_GEOM.area, 2)
ailao_merged = {
    "merged_key": "哀牢",
    "name": "哀牢",
    "start": -300,
    "end": 76,
    "intervals": [[-300, 76]],
    "kind": "map-only",
    "in_video_range": True,
    "founder": "不详",
    "capital": "今云南保山市一带",
    "territory": "今云南保山、德宏、临沧、普洱、西双版纳及缅甸北部",
    "territory_provinces": ["云南省"],
    "region": "西南",
    "sources": [{"name": "哀牢", "start": -300, "end": 76,
                 "period_file": "AUDIT_CHRONICLE_B_QINHAN.md"}],
    "ruling": None,
    "polygons": {
        "combine": "single entry: base as-is (no changes).",
        "use": [{"source_key": ["哀牢", -300, 76],
                 "applies_to": [[-300, 76]],
                 "role": "base as-is (%.2f deg2, MultiPolygon)" % AILAO_AREA,
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形见 dataset/state_polygons.json 新增条目。"]},
    "territory_map": {
        "coverage": "full",
        "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
        "source_rows": [{"name": "哀牢", "start": -300, "source_entry_end": 76,
                         "kind": "counties", "units": AILAO_UNITS,
                         "note": "保山、德宏、临沧、普洱、西双版纳五地市州县级拼合；"
                                 "缅甸北部在县级数据覆盖范围外，未入几何。"
                                 "建国年不详，约前3世纪（B-U11），start -300 为约数。"}]},
    "notes": ["新增 map-only 国家（2026-12-01 全数据核对 B-L15）。"
              "《后汉书·西南夷传》：永平十二年（69年）哀牢王柳貌遣子率种人内属，"
              "置哀牢、博南二县，割益州郡西部都尉所领六县合为永昌郡；"
              "76年哀牢王类牢叛汉被灭。建国年不详（B-U11），约前3世纪，"
              "start 取 -300 为约数，不得当作确切建国年。辖今云南保山、德宏、"
              "临沧、普洱、版纳及缅甸北部；缅甸北部在县级数据覆盖范围外，未入几何。"],
}
donghu_merged = {
    "merged_key": "东胡",
    "name": "东胡",
    "start": -209,
    "end": -209,
    "intervals": [[-209, -209]],
    "kind": "map-only",
    "in_video_range": True,
    "founder": "不详",
    "capital": "不详（游牧，据辽东塞外）",
    "territory": "辽东塞外，今内蒙古东部、辽宁西部",
    "territory_provinces": ["内蒙古自治区", "辽宁省"],
    "region": "东北",
    "sources": [{"name": "东胡", "start": -209, "end": -209,
                 "period_file": "AUDIT_CHRONICLE_B_QINHAN.md"}],
    "ruling": None,
    "polygons": {
        "combine": "single entry: base as-is (no changes).",
        "use": [{"source_key": ["东胡", -209, -209],
                 "applies_to": [[-209, -209]],
                 "role": "base as-is (%.2f deg2, MultiPolygon)" % DONGHU_AREA,
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形见 dataset/state_polygons.json 新增条目。"]},
    "territory_map": {
        "coverage": "full",
        "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
        "source_rows": [{"name": "东胡", "start": -209, "source_entry_end": -209,
                         "kind": "counties", "units": DONGHU_UNITS,
                         "note": "内蒙古东部（呼伦贝尔、兴安盟、通辽、赤峰）+ "
                                 "辽宁西部（锦州、阜新、朝阳、葫芦岛）地市州县级拼合，"
                                 "约数边界；建国年不详（B-U10），start -209 为灭亡年、"
                                 "非建国年。"}]},
    "notes": ["新增 map-only 国家（2026-12-01 全数据核对 B-L16）。"
              "《史记·匈奴列传》：冒顿灭东胡；《后汉书·鲜卑传》："
              "汉初亦为冒顿所破，远窜辽东塞外。冒顿杀父自立在前209年"
              "（《资治通鉴》卷七）。建国年不详（B-U10），start 取 -209"
              "（仅有的确载年份，即灭亡年），非建国年；条目仅在 -209 年显示，"
              "存续下限未核实，待后核实修正。据辽东塞外（今内蒙古东部、"
              "辽宁西部），地市州县级拼合为约数边界。"],
}
merged["states"].append(ailao_merged)
merged["states"].append(donghu_merged)
# counts 同步：+2 个 in-range map-only（哀牢、东胡）
merged["counts"] = {"total": 451, "in_video_range_-2600_1912": 434,
                    "important_in_range": 56, "map_only_in_range": 378,
                    "out_of_range_after_1912": 17}
merged["counts_reconciliation"] = (merged.get("counts_reconciliation", "") +
    "2026-12-01 B组修复：+ 哀牢、东胡 2个地图-only条目 = 451行；视频范围内434行 = "
    "56重要 + 378地图-only；范围外17行不变。")

ailao_all = {"capital": "今云南保山市一带", "end": 76, "founder": "不详",
             "name": "哀牢",
             "notes": "69年哀牢王柳貌遣子率种人内属，置永昌郡；"
                      "76年类牢叛汉被灭。建国年不详，约前3世纪。",
             "region": "西南", "start": -300,
             "territory": "今云南保山、德宏、临沧、普洱、西双版纳及缅甸北部",
             "territory_provinces": ["云南省"]}
donghu_all = {"capital": "不详（游牧，据辽东塞外）", "end": -209,
              "founder": "不详", "name": "东胡",
              "notes": "前209年为冒顿所灭。建国年不详，start 取 -209 为灭亡年、非建国年。",
              "region": "东北", "start": -209,
              "territory": "辽东塞外，今内蒙古东部、辽宁西部",
              "territory_provinces": ["内蒙古自治区", "辽宁省"]}
allst["states"].append(ailao_all)
allst["states"].append(donghu_all)
allst["total"] = 472

# ---- B-L18/B-L15/B-L16：territory_map 补四行（县级单位取自 merged source_rows /
#      新国家取自本次县级拼合；西楚/汉经 polygon 几何反推核对一致，见自检）
xichu_units = [s for s in merged["states"] if s["name"] == "西楚"][0][
    "territory_map"]["source_rows"][0]["units"]
han_units = [s for s in merged["states"] if s["name"] == "汉"][0][
    "territory_map"]["source_rows"][0]["units"]
if len(xichu_units) != 106:
    fail("西楚 units %d != 106" % len(xichu_units))
if len(han_units) != 150:
    fail("汉 units %d != 150" % len(han_units))
tm["states"].append({"kind": "counties", "name": "哀牢",
                     "note": "保山、德宏、临沧、普洱、西双版纳五地市州县级拼合；"
                             "缅甸北部在县级数据覆盖范围外，未入几何。"
                             "建国年不详，约前3世纪（B-U11），start -300 为约数。",
                     "start": -300, "units": AILAO_UNITS})
tm["states"].append({"kind": "counties", "name": "东胡",
                     "note": "内蒙古东部（呼伦贝尔、兴安盟、通辽、赤峰）+ "
                             "辽宁西部（锦州、阜新、朝阳、葫芦岛）地市州县级拼合，"
                             "约数边界；建国年不详（B-U10），start -209 为灭亡年、非建国年。",
                     "start": -209, "units": DONGHU_UNITS})
tm["states"].append({"kind": "counties", "name": "西楚",
                     "note": "都彭城，梁、楚九郡；106县，覆盖 -206..-202。",
                     "start": -206, "units": xichu_units})
tm["states"].append({"kind": "counties", "name": "汉",
                     "note": "都南郑，巴、蜀、汉中三郡；150县 + 重庆市省界 proxy，"
                             "覆盖 -206..-202。",
                     "start": -206, "units": han_units})
tm["total"] = 473

# ---- B-L15/B-L16/B-E7：period_03 三处镜像同步 ----
# 新行 9 个字段从改后 all_states 行逐字复制（与 C 组范式一致）；成家只同步
# 本补丁改的 territory / territory_provinces，notes 既有分歧不动（见基线注记）。
PERIOD_FIELDS = ("name", "start", "end", "founder", "capital", "territory",
                 "territory_provinces", "region", "notes")


def _period_row_from_allst(src):
    return {f: (list(src[f]) if f == "territory_provinces" else src[f])
            for f in PERIOD_FIELDS}


chengjia_p3[0]["territory"] = chengjia_m["territory"]
chengjia_p3[0]["territory_provinces"] = list(chengjia_m["territory_provinces"])
_p3rows = period03["states"]
_amap = {(s["name"], s["start"], s["end"]): s for s in allst["states"]}
for _e in (ailao_all, donghu_all):
    _row = _period_row_from_allst(_amap[(_e["name"], _e["start"], _e["end"])])
    _pos = 0
    for _i, _r in enumerate(_p3rows):
        if _r["start"] <= _e["start"]:
            _pos = _i + 1
    _p3rows.insert(_pos, _row)
    print("period_03 +%s %d-%d at pos %d"
          % (_e["name"], _e["start"], _e["end"], _pos))
assert len(_p3rows) == 58, len(_p3rows)

# ---- 写回小文件（保持原格式：indent=1 + 末尾换行；tm 单行无换行；
#      period_03 indent=2 + sort_keys、无尾换行，往返字节一致）
with open(P_MERGED, "w", encoding="utf-8") as f:
    f.write(json.dumps(merged, ensure_ascii=False, indent=1) + "\n")
with open(P_ALL, "w", encoding="utf-8") as f:
    f.write(json.dumps(allst, ensure_ascii=False, indent=1) + "\n")
with open(P_TM, "w", encoding="utf-8") as f:
    f.write(json.dumps(tm, ensure_ascii=False))
with open(P_EVENTS, "w", encoding="utf-8") as f:
    f.write(json.dumps(events, ensure_ascii=False, indent=1) + "\n")
with open(P_RULERS, "w", encoding="utf-8") as f:
    f.write(json.dumps(rulers, ensure_ascii=False, indent=1) + "\n")
with open(P_PERIOD03, "w", encoding="utf-8") as f:
    f.write(json.dumps(period03, ensure_ascii=False, indent=2, sort_keys=True))
print("small files written: merged 451 / all_states 472 / tm 473 / period_03 58")
# 释放小文件 dict（Phase 3 会从磁盘重读核对）
del merged, allst, tm, events, rulers, period03
import gc
gc.collect()


# ================================================================ Phase 2: 多边形
print("== Phase 2: state_polygons.json ==")


def edit_poly(name, fn):
    """find -> fn(entry) -> replace（每次重找，偏移量恒新鲜）。"""
    wait_for_memory()
    hits = pt.find_entries(P_POLY, name)
    if len(hits) != 1:
        fail("polygons %s hits %d != 1" % (name, len(hits)))
    start, end, old = hits[0]
    entry = fn(old)
    del hits, old
    gc.collect()
    wait_for_memory()
    pt.replace_entry(P_POLY, (start, end, None), entry)
    gc.collect()
    return entry


def subtract_where(entry, cutter, label):
    """base + 每个 change：含石渠点才剔除；返回 (动了几个快照, 总剔除面积)。"""
    n = 0
    area = 0.0
    # base
    g = shape(entry["geometry"])
    if pin(g, SHIQU):
        before = g.area
        g2 = as_poly(g.difference(cutter))
        if pin(g2, SHIQU):
            fail("%s base 剔除后石渠仍在" % label)
        entry["geometry"] = mapping(g2)
        n += 1
        area += before - g2.area
    for c in entry.get("changes", []):
        g = shape(c["geometry"])
        if pin(g, SHIQU):
            before = g.area
            g2 = as_poly(g.difference(cutter))
            if pin(g2, SHIQU):
                fail("%s change %s 剔除后石渠仍在" % (label, c["year"]))
            c["geometry"] = mapping(g2)
            n += 1
            area += before - g2.area
    return n, area


def drop_specks_entry(entry, label, expect_each):
    """base + 每个 change：去掉南海碎片；expect_each: {year|None: 127}。"""
    total_n = 0
    total_a = 0.0
    g = shape(entry["geometry"])
    n, a = count_specks(g)
    if n != expect_each.get(None, 0):
        fail("%s base specks %d != %s" % (label, n, expect_each.get(None, 0)))
    if n:
        g2, n2, a2 = drop_specks(g)
        entry["geometry"] = mapping(g2)
        total_n += n2
        total_a += a2
    for c in entry.get("changes", []):
        g = shape(c["geometry"])
        n, a = count_specks(g)
        if n != expect_each.get(c["year"], 0):
            fail("%s change %s specks %d != %s"
                 % (label, c["year"], n, expect_each.get(c["year"], 0)))
        if n:
            g2, n2, a2 = drop_specks(g)
            c["geometry"] = mapping(g2)
            total_n += n2
            total_a += a2
    return total_n, total_a


NOTE_E4 = (" [FIX-B-E4 2026-12-01：剔除甘孜州（川西高原，石渠/德格/白玉/理塘/"
           "雅江/康定一带）；秦蜀郡西界不过严道/汶山，汉汶山郡最西不过松潘。]")
NOTE_E5 = (" [FIX-B-E5 2026-12-01：-111变化补闽南南部（云霄/诏安/漳浦/东山）；"
           "-110及以后变化补闽南北部（漳州北部/泉州/厦门）。]")
NOTE_E8 = " [FIX-B-E8 2026-12-01：去掉南海诸岛碎片，与更始/东汉补丁口径统一。]"
NOTE_E6_NANYUE = (" [FIX-B-E6 2026-12-01：闽南部分北界收至梁山（漳浦盘陀岭一线），"
                  "漳州北部/泉州/厦门划出归闽越；仅留梁山以南（云霄/诏安/漳浦/东山）。]")
NOTE_E6_MINYUE = " [FIX-B-E6 2026-12-01：补漳州北部/泉州/厦门（梁山以北，闽越地）。]"


def edit_qin(entry):
    n, area = subtract_where(entry, GANZI, "秦朝")
    print("秦朝 E4：%d 个快照剔除甘孜，共 %.2f 平方度" % (n, area))
    if n != 4:
        fail("秦朝 E4 动了 %d 个快照 != 4" % n)
    entry["note"] = (entry.get("note") or "") + NOTE_E4
    return entry


def edit_xihan(entry):
    n, area = subtract_where(entry, GANZI, "西汉")
    print("西汉 E4：%d 个快照剔除甘孜，共 %.2f 平方度" % (n, area))
    if n != 13:
        fail("西汉 E4 动了 %d 个快照 != 13" % n)
    # E5：-111 补闽南南部；-110 及以后补闽南北部
    n111 = n110 = 0
    for c in entry.get("changes", []):
        g = shape(c["geometry"])
        if c["year"] == -111:
            before = g.area
            g2 = as_poly(unary_union([g, MINNAN_S]))
            c["geometry"] = mapping(g2)
            n111 += 1
            print("西汉 -111 补闽南南部：+%.2f 平方度" % (g2.area - before))
        elif c["year"] >= -110:
            before = g.area
            g2 = as_poly(unary_union([g, MINNAN_N]))
            c["geometry"] = mapping(g2)
            n110 += 1
    print("西汉 E5：-111 改 1 个，-110 及以后改 %d 个" % n110)
    if n111 != 1 or n110 != 6:
        fail("西汉 E5 改动数 -111=%d / -110+=%d != 1/6" % (n111, n110))
    # E8：-111 及以后各 127 个碎片
    sn, sa = drop_specks_entry(entry, "西汉",
                               {None: 0, -111: 127, -110: 127, -109: 127,
                                -108: 127, -60: 127, -37: 127, -28: 127})
    print("西汉 E8：去掉碎片 %d 个，共 %.4f 平方度" % (sn, sa))
    entry["note"] = (entry.get("note") or "") + NOTE_E4 + NOTE_E5 + NOTE_E8
    return entry


def edit_xinchao(entry):
    n, area = subtract_where(entry, GANZI, "新朝")
    print("新朝 E4：%d 个快照剔除甘孜，共 %.2f 平方度" % (n, area))
    if n != 2:
        fail("新朝 E4 动了 %d 个快照 != 2（base + change 14）" % n)
    entry["note"] = (entry.get("note") or "") + NOTE_E4
    return entry


def edit_donghan(entry):
    n, area = subtract_where(entry, GANZI, "东汉")
    print("东汉 E4：%d 个快照剔除甘孜，共 %.2f 平方度" % (n, area))
    if n != 4:
        fail("东汉 E4 动了 %d 个快照 != 4（36/48/91/216）" % n)
    entry["note"] = (entry.get("note") or "") + NOTE_E4
    return entry


def edit_nanyue(entry):
    g = shape(entry["geometry"])
    before = g.area
    g2 = as_poly(g.difference(MINNAN_N))
    for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
        if pin(g2, _p):
            fail("南越 E6 划出后闽北点仍在：%s" % (_p,))
    for _p in (YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
        if not pin(g2, _p):
            fail("南越 E6 划出后梁山以南点丢失：%s" % (_p,))
    entry["geometry"] = mapping(g2)
    print("南越 E6：划出闽北/泉州/厦门 %.2f 平方度" % (before - g2.area))
    sn, sa = drop_specks_entry(entry, "南越", {None: 127})
    print("南越 E8：去掉碎片 %d 个，共 %.4f 平方度" % (sn, sa))
    entry["note"] = (entry.get("note") or "") + NOTE_E6_NANYUE + NOTE_E8
    return entry


def edit_minyue(entry):
    g = shape(entry["geometry"])
    before = g.area
    g2 = as_poly(unary_union([g, MINNAN_N]))
    for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
        if not pin(g2, _p):
            fail("闽越 E6 补入后闽北点仍不在：%s" % (_p,))
    for _p in (YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
        if pin(g2, _p):
            fail("闽越 E6 补入后梁山以南点不应在：%s" % (_p,))
    entry["geometry"] = mapping(g2)
    print("闽越 E6：补入闽北/泉州/厦门 +%.2f 平方度" % (g2.area - before))
    entry["note"] = (entry.get("note") or "") + NOTE_E6_MINYUE
    return entry


edit_poly("秦朝", edit_qin)
edit_poly("西汉", edit_xihan)
edit_poly("新朝", edit_xinchao)
edit_poly("东汉", edit_donghan)
edit_poly("南越", edit_nanyue)
edit_poly("闽越", edit_minyue)
# 切割器（甘孜/闽南）已用完：释放后再做 append——append_entry 也要整文件读 str，
# 此时进程 RSS 越小越不容易成为 OOM killer 的目标（2026-12-01 第三次被杀时
# 进程正闲置等待内存门，RSS 约 1GB）。
del GANZI, MINNAN_S, MINNAN_N
gc.collect()

# B-L15/B-L16：新国家多边形条目（追加到末尾，与西楚/汉先例一致）
wait_for_memory()
pt.append_entry(P_POLY, {
    "name": "哀牢", "start": -300, "end": 76, "kind": "counties",
    "geometry": mapping(AILAO_GEOM), "changes": [],
    "note": "哀牢王国，都保山一带。由保山/德宏/临沧/普洱/西双版纳五地市州"
            "%d 县拼成，面积 %.2f 平方度。69年内属后置永昌郡，76年类牢叛汉被灭；"
            "建国年不详，约前3世纪（B-U11），start -300 为约数。"
            "缅甸北部在覆盖范围外，未入几何。[FIX-B-L15 2026-12-01]"
            % (len(AILAO_UNITS), AILAO_AREA),
})
del AILAO_GEOM
gc.collect()
wait_for_memory()
pt.append_entry(P_POLY, {
    "name": "东胡", "start": -209, "end": -209, "kind": "counties",
    "geometry": mapping(DONGHU_GEOM), "changes": [],
    "note": "东胡，据辽东塞外。由内蒙古东部（呼伦贝尔/兴安盟/通辽/赤峰）+ "
            "辽宁西部（锦州/阜新/朝阳/葫芦岛）%d 县拼成，面积 %.2f 平方度，"
            "边界为约数。-209年为冒顿所灭；建国年不详（B-U10），start -209 "
            "为灭亡年、非建国年。[FIX-B-L16 2026-12-01]"
            % (len(DONGHU_UNITS), DONGHU_AREA),
})
del DONGHU_GEOM
gc.collect()
print("polygons appended: 哀牢 (-300..76), 东胡 (-209..-209)")


# ================================================================ Phase 3: 自检
print("== Phase 3: self-check ==")
merged2 = json.load(open(P_MERGED, encoding="utf-8"))
allst2 = json.load(open(P_ALL, encoding="utf-8"))
tm2 = json.load(open(P_TM, encoding="utf-8"))
events2 = json.load(open(P_EVENTS, encoding="utf-8"))
rulers2 = json.load(open(P_RULERS, encoding="utf-8"))
period032 = json.load(open(P_PERIOD03, encoding="utf-8"))
assert len(merged2["states"]) == 451, len(merged2["states"])
assert merged2["counts"]["total"] == 451
assert merged2["counts"]["map_only_in_range"] == 378
assert merged2["counts"]["in_video_range_-2600_1912"] == 434
assert allst2["total"] == 472 and len(allst2["states"]) == 472
assert tm2["total"] == 473 and len(tm2["states"]) == 473
assert {s["name"] for s in tm2["states"]} >= {"哀牢", "东胡", "西楚", "汉"}
# period_03 同步校验：58 行；新行 9 字段与 all_states 逐字一致；成家同步
assert len(period032["states"]) == 58, len(period032["states"])
_PF = ("name", "start", "end", "founder", "capital", "territory",
       "territory_provinces", "region", "notes")
_amap2 = {(s["name"], s["start"], s["end"]): s for s in allst2["states"]}
for _k in (("哀牢", -300, 76), ("东胡", -209, -209)):
    _prows = [s for s in period032["states"]
              if (s["name"], s["start"], s["end"]) == _k]
    assert len(_prows) == 1, _k
    for _f in _PF:
        assert _prows[0][_f] == _amap2[_k][_f], (_k, _f)
_cjp3 = [s for s in period032["states"] if s["name"] == "成家"]
assert len(_cjp3) == 1
assert _cjp3[0]["territory"] == "今四川、重庆、陕西南部、湖北西部、云南中北部、贵州"
assert _cjp3[0]["territory_provinces"][-2:] == ["云南省", "贵州省"]
print("period_03 self-check OK: 58 rows, 哀牢/东胡 9字段= all_states, 成家同步")
assert [s for s in events2["key_years"] if s["year"] == -207][0]["ruler_panel"] == "秦朝"
assert "（-207段亦用西汉/刘邦的表）" not in \
    [s for s in events2["key_years"] if s["year"] == -206][0]["ruler_panel_note"]
assert [r for r in rulers2["rulers"]["西汉"]["rulers"]
        if r["name"] == "刘婴"][0]["reign"] == "6-9"
assert [r for r in rulers2["rulers"]["新朝"]["rulers"]
        if r["name"] == "王莽"][0]["title"] == "皇帝"
cj = [s for s in merged2["states"] if s["name"] == "成家"][0]
assert cj["territory"] == "今四川、重庆、陕西南部、湖北西部、云南中北部、贵州"
assert cj["territory_provinces"][-2:] == ["云南省", "贵州省"]
assert [s for s in tm2["states"] if s["name"] == "成家"][0]["units"][2:4] == \
    ["云南省", "贵州省"]
print("small files self-check OK")

# check_parses 要整文件 json.load（~2GB）：放子进程跑，不与本进程峰值叠加
# （本机 6GB；核对报告亦记整文件 load 会 OOM）。
wait_for_memory()
import subprocess as _sp
_r = _sp.run([sys.executable, "-c",
              "import sys; sys.path.insert(0, %r); import polytools as pt; "
              "print(pt.check_parses(%r))" % (SCRIPT_DIR, P_POLY)],
             capture_output=True, text=True)
print("check_parses subprocess:", _r.stdout.strip(), _r.stderr.strip())
if _r.returncode != 0:
    fail("check_parses subprocess failed: " + _r.stderr[-500:])
total, nstates = eval(_r.stdout.strip().rsplit(chr(10), 1)[-1])
assert (total, nstates) == (474, 474), (total, nstates)
print("polygons parses OK: total=%d states=%d" % (total, nstates))


def recheck(name):
    wait_for_memory()
    hits = pt.find_entries(P_POLY, name)
    assert len(hits) == 1, (name, len(hits))
    return hits[0][2]


# E4：石渠须全部 OUT；松潘/阿坝/雅安须保留
for _name in ("秦朝", "西汉", "新朝", "东汉"):
    _e = recheck(_name)
    for _y in [None] + [c["year"] for c in _e.get("changes", [])]:
        assert not pin(geom_of(_e, _y), SHIQU), ("%s %s 石渠仍在" % (_name, _y))
    print("E4 recheck %s: 石渠全部 OUT" % _name)
_xh = recheck("西汉")
for _y in (-111, -110, -60):
    assert pin(geom_of(_xh, _y), SONGPAN), "西汉 %s 松潘丢失" % _y
    assert pin(geom_of(_xh, _y), ABA), "西汉 %s 阿坝丢失" % _y
_qin = recheck("秦朝")
for _p in (KANGDING, DANBA, LUDING):
    assert not pin(geom_of(_qin), _p), "秦朝 base 甘孜点仍在 %s" % (_p,)
# 雅安：改前即不在秦朝 base（2026-12-01 实测 pristine 源文件 OUT，雨城区；
# 属秦朝基底几何既有缺口——蜀郡东界绘制问题，不在 E4 范围内，本补丁不补），
# 改后仍 OUT 即证明 E4 剔除无附带改动。松潘/阿坝在秦朝 base 改前亦 OUT
# （仅西汉 -111 起 IN），故此处不查二者。
assert not pin(geom_of(_qin), YAAN), "秦朝 base 雅安状态改变"
print("E4 recheck: 松潘/阿坝（西汉）保留；康定/丹巴/泸定已划出；雅安仍 OUT（改前即无）")

# E5：-111 含闽南南部、不含闽北；-110 及以后全含；海口 -111 去、-110 含
for _y in (-111, -110, -109, -108, -60, -37, -28):
    _g = geom_of(_xh, _y)
    for _p in (YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
        assert pin(_g, _p), "西汉 %s 闽南南部点缺失 %s" % (_y, _p)
    if _y == -111:
        for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
            assert not pin(_g, _p), "西汉 -111 闽北点不应在 %s" % (_p,)
        assert not pin(_g, HAIKOU), "西汉 -111 海口不应在"
    else:
        for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
            assert pin(_g, _p), "西汉 %s 闽北点缺失 %s" % (_y, _p)
        assert pin(_g, HAIKOU), "西汉 %s 海口缺失" % _y
print("E5 recheck: -111 闽南南部 IN / 闽北 OUT / 海口 OUT；-110 起全 IN")

# E6：南越仅留梁山以南；闽越得闽北
_ny = recheck("南越")
for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
    assert not pin(geom_of(_ny), _p), "南越闽北点仍在 %s" % (_p,)
for _p in (YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
    assert pin(geom_of(_ny), _p), "南越梁山以南点缺失 %s" % (_p,)
_my = recheck("闽越")
for _p in (ZHANGZHOU, QUANZHOU, XIAMEN):
    assert pin(geom_of(_my), _p), "闽越闽北点缺失 %s" % (_p,)
for _p in (YUNXIAO, ZHAOAN, ZHANGPU_S, DONGSHAN):
    assert not pin(geom_of(_my), _p), "闽越梁山以南点不应在 %s" % (_p,)
print("E6 recheck OK")

# E8：碎片须为 0
assert count_specks(geom_of(_ny))[0] == 0, "南越碎片未清零"
for _c in _xh.get("changes", []):
    assert count_specks(shape(_c["geometry"]))[0] == 0, \
        "西汉 %s 碎片未清零" % _c["year"]
print("E8 recheck: 南越 + 西汉各快照碎片均为 0")

# L15/L16：新条目几何与面积
_al = recheck("哀牢")
assert _al["start"] == -300 and _al["end"] == 76
assert abs(shape(_al["geometry"]).area - AILAO_AREA) < 0.01
assert pin(geom_of(_al), (99.16, 25.11)), "哀牢几何不含保山"
_dh = recheck("东胡")
assert _dh["start"] == -209 and _dh["end"] == -209
assert abs(shape(_dh["geometry"]).area - DONGHU_AREA) < 0.01
assert pin(geom_of(_dh), (118.95, 42.27)), "东胡几何不含赤峰"
print("L15/L16 recheck OK: 哀牢 %.2f 平方度 / 东胡 %.2f 平方度"
      % (AILAO_AREA, DONGHU_AREA))

print("ALL CHECKS PASSED")
