#!/usr/bin/env python3
"""E组（宋辽金元）修复补丁 fix_patch_E.py

对正式数据文件应用 AUDIT_CHRONICLE_E_SONGYUAN.md 的全部修复
（漏了 A档 8 段 + B档 4 条、错了 11 条、口径 P9/P10/P11/P19 附注），
总指挥统一应用。本脚本只改以下 6 个文件：

  full_events_verified.json   A档 8 个新 key_year 段 + 960 段 intro（B档）+ scope 计数
  merged_states.json          辽 notes（E-E1）、南宋 territory（E-E7）、北宋 territory_provinces（N9）
  dataset/all_states.json     与 merged 同改的三处镜像（E-E1/E-E7/N9）
  dataset/period_05_sui_tang_song_yuan.json  与 merged 同改的三处镜像
  full_rulers.json            金太宗改汉名完颜晟、注女真名吴乞买（N1）
  dataset/state_polygons.json 几何修复 E-E2~E-E10 + 文字 E-E1/E-E11/N4/P19（N5）

三处镜像（总指挥 2026-12-01 补充）：同一国家 datum 在 merged_states.json /
dataset/all_states.json / dataset/period_05_sui_tang_song_yuan.json 三处
镜像；build_merged_states.py 从 all_states.json 生成 merged（notes /
territory / territory_provinces 等字段直取），故只改 merged 会在一次
重建后回退。E组无新增/删除国家，故无 period 加行/删行，只有三处字段
同步。注意：辽在 period_05 里的行是 (辽, 907, 1125)（分期取 907 年即
汗位为始年），而 all_states/merged 取 916 年称帝为始年；三处 notes 的
始年句本就不同（既有漂移，不动），只同步“938年得燕云十六州”子串。

不碰：AUDIT_*、RULES.md、skill、timeline_engine.py、territories.py、
gen_full_config.py、full_video_v1_config.json。不渲染、不推 GitHub。

用法（先在副本上测试）：
  python3 fix_patch_E.py --root /tmp/fix_E_test     # 测试副本
  python3 fix_patch_E.py                            # 默认：脚本所在目录（正式文件）

基线：开头校验基线（段数/事件数/关键原文/定点包含关系），基线不对就
报错退出，不写任何文件。几何编辑一次只处理一个几何，改完释放引用；
state_polygons.json 绝不 json.load 整文件——编辑用轻量文本拼接
（条目跨度定位 + raw_decode 单个几何值，与 E组全部探查同一方法；
见 Phase B2 前注释：初版 polytools 整条目解析在共享 6GB 虚拟机上
与并行组叠加时被 OOM 杀掉，故改此法），核对用单几何 raw_decode
抽查，最后用 polytools.check_parses（子进程隔离）做一次全量解析校验。

内存说明：本机实测 polytools.find_entries('北宋') 峰值 RSS 约 1.8GB；
脚本一次只持有一个条目，中间 del + gc.collect()。若与其他组并行
跑到内存不足，check_parses 一步可能 OOM——此时应单开进程跑它，
不要多进程同时全量加载。

E-E8 特别说明（复核结论，不做几何修改）：
  审计点“邓州（112.58,32.68）”实际落在宛城区（南阳府），不在邓州市
  （411381）县级几何内；而邓州市已正确在金 1141 几何内（重叠 0.226/
  0.227）、不在南宋 1141 内（重叠 0.000）。绍兴和议只割唐、邓二州，
  南阳府 1141 年属宋，南宋 1141 含宛城区是正确的。本脚本校验上述
  事实后跳过 E-E8，不做任何切割（见 Phase A 的 check_E8）。
"""
import argparse
import gc
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polytools as pt
import bigfix_lib as bl
from shapely.geometry import shape, mapping, Point, box
from shapely import make_valid
from shapely.ops import unary_union

# ------------------------------------------------------------------
# 诊断点（州/府治所今地坐标；与 E组报告 §4 定点测试一致）
# ------------------------------------------------------------------
PTS = {
    # 燕云十六州
    "幽州北京": (116.40, 39.90), "蓟州": (117.40, 39.94),
    "顺州顺义": (116.65, 40.13), "檀州密云": (116.83, 40.37),
    "儒州延庆": (115.97, 40.46), "瀛州河间": (116.08, 38.44),
    "莫州任丘": (116.09, 38.71), "涿州": (115.97, 39.49),
    "新州涿鹿": (115.21, 40.37), "妫州怀来": (115.52, 40.40),
    "武州宣化": (115.05, 40.60), "云州大同": (113.30, 40.08),
    "应州应县": (113.18, 39.55), "寰州": (112.43, 39.33),
    "朔州": (112.43, 39.33), "蔚州": (114.57, 39.83),
    "易县": (115.49, 39.35), "霸县": (116.39, 38.92),
    "霸州市区": (116.39, 39.10), "文安县": (116.49, 38.91),
    "雄州": (116.10, 39.03),
    # 陕北 / 河南 / 四川
    "延安": (109.49, 36.59), "庆阳": (107.64, 35.71), "环县": (107.31, 36.57),
    "盐池": (107.38, 37.78), "定边": (107.60, 37.59), "靖边": (108.81, 37.60),
    "邓州审计点": (112.58, 32.68), "唐州": (112.98, 32.69),
    "安康": (109.02, 32.68), "绥德": (110.26, 37.50), "商洛": (109.94, 33.87),
    "泸州": (105.44, 28.87), "东辽开原": (124.03, 42.55),
    # 海南 5 点
    "海口": (110.35, 20.02), "三亚": (109.51, 18.25),
    "儋州": (109.58, 19.52), "琼海": (110.47, 19.25), "文昌": (110.75, 19.62),
    # 台湾 / 附属岛屿（内部点：审计点恰在岛屿多边形边上，另取形心附近点）
    "台北": (121.56, 25.03), "台中": (120.68, 24.14), "高雄": (120.31, 22.62),
    "澎湖内": (119.62, 23.56), "澎湖审计点": (119.56, 23.56),
    "钓鱼岛内": (123.48, 25.74), "钓鱼岛审计点": (123.47, 25.74),
    "彭佳屿内": (122.08, 25.62), "彭佳屿审计点": (122.07, 25.62),
    # 西域
    "喀什": (75.99, 39.47), "伊犁": (81.32, 43.92),
    "吐鲁番": (89.19, 42.95), "哈密": (93.51, 42.83),
    "昆明": (102.71, 25.05), "拉萨": (91.10, 29.66),
}
Y16 = ["幽州北京", "蓟州", "顺州顺义", "檀州密云", "儒州延庆", "瀛州河间",
       "莫州任丘", "涿州", "新州涿鹿", "妫州怀来", "武州宣化", "云州大同",
       "应州应县", "寰州", "蔚州"]
# 注：朔州与寰州用同一点（112.43,39.33）诊断；Y16 计 15 个点名、16 州
# （寰州/朔州共点），另加 "朔州" 同点复核。
# 注：审计的“霸县”点 (116.39,38.92) 实测落在文安县内（非霸州市）。
# 《宋史·卷86》：霸州“周置霸州，以莫之文安、瀛州之大城来属”，县二
# 为文安、大城——宋之霸州州境 ≈ 霸州市＋文安县＋大城县（大城已在北宋
# 几何内）。文安县在唐/五代属莫州，莫州 936 年已割予辽，故辽 938 含文
# 安正确、只剔霸州市；北宋 959 年收复后文安属霸州，故 E-E4 补“霸县”
# 须同时补霸州市＋文安县。辽 936 缺文安县（莫州属县）是 E-E2 同源残留，
# 不在审计 E-E2 五州之列，本补丁不补，见 FIX_REPORT_E.md。
HAINAN5 = ["海口", "三亚", "儋州", "琼海", "文昌"]

NEW_SEGMENTS = [
    {"year": 1004, "year_label": "1004年",
     "events": [{"type": "treaty", "state": "北宋", "actor": "辽"}],
     "intro": "1004年宋辽订立澶渊之盟，定宋辽百年疆界",
     "highlight": ["北宋", "辽"], "ruler_panel": "北宋", "ruler_panel_note": "",
     "notes": "盟约订立于景德二年初（1005年1月），习惯以出兵年1004年称之；"
              "《辽史》以1005年为澶渊之盟年。内容：宋每年输辽岁币银十万两、"
              "绢二十万匹，宋辽约为兄弟之国，以白沟河为界。来源：《宋史》/"
              "《续资治通鉴》宋纪；《辽史》。"},
    {"year": 1044, "year_label": "1044年",
     "events": [{"type": "treaty", "state": "北宋", "actor": "西夏"}],
     "intro": "1044年宋夏达成庆历和议，西夏取消帝号，由宋册封为夏国主",
     "highlight": ["北宋", "西夏"], "ruler_panel": "北宋", "ruler_panel_note": "",
     "notes": "内容：西夏取消帝号，由宋册封为夏国主；宋每年“岁赐”西夏绢十三万匹、"
              "银五万两、茶二万斤；和议后宋夏维持约二十余年和平。来源：《宋史》/"
              "《续资治通鉴》宋纪，庆历四年。"},
    {"year": 1120, "year_label": "1120年",
     "events": [{"type": "treaty", "state": "北宋", "actor": "金"}],
     "intro": "1120年宋金结成海上之盟，约定夹攻辽，燕云十六州归宋",
     "highlight": ["北宋", "金"], "ruler_panel": "北宋", "ruler_panel_note": "",
     "notes": "协议：金攻辽中京，宋攻辽南京（燕京），事成之后燕云十六州归宋，"
              "宋将原送辽岁币转送金，辽其余国土归金。来源：《宋史》/《金史》，"
              "宣和二年。"},
    {"year": 1141, "year_label": "1141年",
     "events": [{"type": "treaty", "state": "南宋", "actor": "金"}],
     "intro": "1141年宋金达成绍兴和议，以秦岭—淮河为界，宋割唐、邓二州予金",
     "highlight": ["南宋", "金"], "ruler_panel": "南宋", "ruler_panel_note": "",
     "notes": "内容：重划宋金边界，东以淮水中流、西以大散关为界，宋割唐、邓二州"
              "及商、秦二州约一半土地予金；宋奉表称臣于金。来源：《宋史·高宗"
              "本纪》/《金史》，绍兴十一年十一月。"},
    {"year": 1211, "year_label": "1211年",
     "events": [{"type": "battle", "state": "金", "actor": "大蒙古国"}],
     "intro": "1211年成吉思汗率蒙古军攻金，野狐岭大败金军，1215年攻陷中都",
     "highlight": ["金", "大蒙古国"], "ruler_panel": "大蒙古国",
     "ruler_panel_note": "战争关键时间点，君主表显示胜方（RULES §6）。",
     "notes": "1211年成吉思汗向金国发动战争，1215年攻陷金中都（北京）。来源："
              "《元史·太祖本纪》/《金史》。金南迁南京（1214年）一说本次未独立"
              "查原文，不写入介绍。"},
    {"year": 1253, "year_label": "1253年",
     "events": [{"type": "fall", "state": "大理", "actor": "大蒙古国"}],
     "intro": "1253年忽必烈奉蒙哥之命攻灭大理",
     "highlight": ["大理", "大蒙古国"], "ruler_panel": "大蒙古国",
     "ruler_panel_note": "大理为 map-only 国家，无君主表；君主表显示胜方大蒙古国。",
     "notes": "1253年忽必烈攻破羊苴咩城，大理国王段兴智被擒；1253年城破、1254年"
              "段兴智被俘国亡两说并存，本表取通行1253年（merged 大理 notes 已注明）。"
              "来源：《元史·世祖本纪》/《元史·宪宗本纪》。"},
    {"year": 1259, "year_label": "1259年",
     "events": [{"type": "succession", "state": "大蒙古国", "actor": "忽必烈"}],
     "intro": "1259年蒙哥汗死于钓鱼城下，次年忽必烈与阿里不哥争汗位",
     "highlight": ["大蒙古国"], "ruler_panel": "大蒙古国",
     "ruler_panel_note": "汗位之争，君主表显示胜方忽必烈（大蒙古国）。",
     "notes": "1259年蒙哥死于合州钓鱼城下；1260年忽必烈于上都召开忽里勒台大会"
              "即位大汗，阿里不哥于和林称汗；忽必烈1264年获胜，蒙古帝国趋向分裂"
              "出四大汗国。来源：《元史·宪宗本纪》《元史·世祖本纪》。"},
    {"year": 1351, "year_label": "1351年",
     "events": [{"type": "uprising", "state": "元", "actor": "刘福通"}],
     "intro": "1351年刘福通等起红巾军反元",
     "highlight": ["元"], "ruler_panel": "元",
     "ruler_panel_note": "起义针对元朝，君主表显示元朝。",
     "notes": "至正十一年（1351年）刘福通等起义，红巾军起事；至正二十八年"
              "（1368年）朱元璋建明，元朝在中原的统治结束（见1368段）。来源："
              "《元史·顺帝本纪》。"},
]


def fail(msg):
    raise SystemExit("BASELINE FAIL: " + msg)


def log(msg):
    print("[fix_E] " + msg, flush=True)


def warn(msg):
    print("[fix_E] WARNING: " + msg, flush=True)


def load_small(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_small(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def replace_once(text, old, new, what):
    """子串替换，要求 old 在 text 中恰好出现一次，否则报错退出。"""
    n = text.count(old)
    if n != 1:
        fail("%s 锚点 %r 命中 %d 次（须唯一）" % (what, old, n))
    return text.replace(old, new)


def row_one(rows, name, start, fname):
    """在 states 列表中按 (name, start) 取唯一一行，否则报错退出。"""
    hits = [s for s in rows if s["name"] == name and s["start"] == start]
    if len(hits) != 1:
        fail("%s %s %s 命中 %d 条" % (fname, name, start, len(hits)))
    return hits[0]


def covers(geom, label):
    lon, lat = PTS[label]
    return bool(geom.covers(Point(lon, lat)))


def check_points(geom, expect, where):
    """expect: {label: bool}. Fail loudly on any mismatch."""
    bad = []
    for label, want in expect.items():
        got = covers(geom, label)
        if got != want:
            bad.append("%s: got %s want %s" % (label, got, want))
    if bad:
        fail("%s 点位不符：%s" % (where, "; ".join(bad)))


# ------------------------------------------------------------------
# 轻量单几何探针：只读文本 + raw_decode 单个几何值，绝不整文件解析
# ------------------------------------------------------------------
def poly_spans(text):
    starts = [(m.start(), m.group(1))
              for m in re.finditer(r'\{"name":\s*"([^"]+)"', text)]
    spans = {}
    for i, (off, name) in enumerate(starts):
        m = re.match(r'\{"name":\s*"[^"]+",\s*"start":\s*(-?\d+)',
                     text[off:off + 120])
        if not m:
            continue
        key = (name, int(m.group(1)))
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        spans[key] = (off, end)
    return spans


_DEC = json.JSONDecoder()


def probe_geom(text, spans, name, start, year=None):
    a, b = spans[(name, start)]
    seg = text[a:b]
    if year is None:
        p = seg.find('"geometry":')
        if p < 0:
            fail("probe: %s 无 base geometry" % name)
        vpos = seg.find(":", p) + 1
        while seg[vpos] in " \t":
            vpos += 1
        obj, _ = _DEC.raw_decode(seg, vpos)
        return make_valid(shape(obj))
    for m in re.finditer(r'"year":\s*(-?\d+)', seg):
        if int(m.group(1)) == year:
            p = seg.find('"geometry":', m.end())
            if p < 0:
                fail("probe: %s %s 无 geometry" % (name, year))
            vpos = seg.find(":", p) + 1
            while seg[vpos] in " \t":
                vpos += 1
            obj, _ = _DEC.raw_decode(seg, vpos)
            return make_valid(shape(obj))
    fail("probe: %s 无 change %s" % (name, year))


def poly_note(text, spans, name, start):
    """取条目末尾的 note（最后一个 "note": 字符串）。"""
    a, b = spans[(name, start)]
    seg = text[a:b]
    ms = list(re.finditer(r'"note":\s*"', seg))
    if not ms:
        fail("probe: %s 无 note" % name)
    m = ms[-1]
    pos = seg.find(":", m.start()) + 1
    while seg[pos] in " \t":
        pos += 1
    val, _ = _DEC.raw_decode(seg, pos)
    return val


def poly_event(text, spans, name, start, year):
    """取某 change 的 event（无 event 返回 None）。"""
    a, b = spans[(name, start)]
    seg = text[a:b]
    for m in re.finditer(r'"year":\s*(-?\d+)', seg):
        if int(m.group(1)) == year:
            nxt = seg.find('"year":', m.end())
            chunk = seg[m.end(): nxt if nxt > 0 else len(seg)]
            em = re.search(r'"event":\s*"((?:[^"\\]|\\.)*)"', chunk)
            if not em:
                return None
            return json.loads('"%s"' % em.group(1))
    fail("probe: %s 无 change %s" % (name, year))

# ------------------------------------------------------------------
# Phase A：基线校验（只读；任一不符即退出，不写文件）
# ------------------------------------------------------------------
def phase_A(root):
    log("Phase A: baseline checks")
    ev_path = os.path.join(root, "full_events_verified.json")
    mg_path = os.path.join(root, "merged_states.json")
    ru_path = os.path.join(root, "full_rulers.json")
    poly_path = os.path.join(root, "dataset", "state_polygons.json")

    ev = load_small(ev_path)
    sc = ev["scope"]
    for k, want in [("key_years", 73), ("events", 113), ("total_events", 113),
                    ("duration_seconds", 303), ("total_duration_s", 303),
                    ("total_frames", 7272), ("engine_frames", 7008),
                    ("important_states", 56), ("banded_states", 55)]:
        if sc.get(k) != want:
            fail("scope.%s=%r, expect %r" % (k, sc.get(k), want))
    years = [k["year"] for k in ev["key_years"]]
    if years != sorted(years) or len(set(years)) != 73:
        fail("key_years 不是严格递增的 73 段")
    for ny in [s["year"] for s in NEW_SEGMENTS]:
        if ny in years:
            fail("key_year %s 已存在" % ny)
    k960 = next(k for k in ev["key_years"] if k["year"] == 960)
    if k960["intro"] != "960年赵匡胤代周，建立北宋":
        fail("960 intro 基线不符：%r" % k960["intro"])
    for s in NEW_SEGMENTS:
        if not s["intro"].startswith(s["year_label"]):
            fail("%s intro 不以 year_label 开头" % s["year"])
        if s["ruler_panel"] not in ("北宋", "南宋", "大蒙古国", "元"):
            fail("%s ruler_panel 非法" % s["year"])
    log("  full_events_verified.json 基线 OK（73 段 / 113 事件）")

    mg = load_small(mg_path)
    states = mg["states"]

    def merged_one(name, start):
        hits = [s for s in states if s["name"] == name and s["start"] == start]
        if len(hits) != 1:
            fail("merged_states %s %s 命中 %d 条" % (name, start, len(hits)))
        return hits[0]

    liao = merged_one("辽", 916)
    if "938年得燕云十六州" not in liao["notes"][0]:
        fail("merged 辽 notes 无 '938年得燕云十六州'")
    beisong = merged_one("北宋", 960)
    if "宁夏回族自治区" not in beisong["territory_provinces"]:
        fail("merged 北宋 territory_provinces 无宁夏")
    nansong = merged_one("南宋", 1127)
    if "广东、广西、四川" not in nansong["territory"]:
        fail("merged 南宋 territory 基线不符")
    if "海南省" in nansong["territory_provinces"]:
        fail("merged 南宋 territory_provinces 已有海南省")
    log("  merged_states.json 基线 OK")

    # ---- 三处镜像基线：all_states.json + period_05（总指挥 2026-12-01 补充）----
    as_path = os.path.join(root, "dataset", "all_states.json")
    p5_path = os.path.join(root, "dataset", "period_05_sui_tang_song_yuan.json")
    allst = load_small(as_path)["states"]
    per05 = load_small(p5_path)["states"]
    # 辽：period 行取 907 年始年，all_states/merged 取 916 年；三处 notes
    # 的始年句既有漂移，只校验“938年得燕云十六州”子串唯一。
    for tag, rows, ls in [("all_states", allst, 916), ("period_05", per05, 907)]:
        nt = row_one(rows, "辽", ls, tag)["notes"]
        if nt.count("938年得燕云十六州") != 1:
            fail("%s 辽 notes '938年得燕云十六州' 命中 %d 次（须唯一）"
                 % (tag, nt.count("938年得燕云十六州")))
    for tag, rows in [("all_states", allst), ("period_05", per05)]:
        bs = row_one(rows, "北宋", 960, tag)
        if "宁夏回族自治区" not in bs["territory_provinces"]:
            fail("%s 北宋 territory_provinces 无宁夏" % tag)
        if bs["territory"] != beisong["territory"]:
            fail("%s 北宋 territory 与 merged 不一致" % tag)
        if bs["territory_provinces"] != beisong["territory_provinces"]:
            fail("%s 北宋 territory_provinces 与 merged 不一致" % tag)
        ns = row_one(rows, "南宋", 1127, tag)
        if "广东、广西、四川" not in ns["territory"]:
            fail("%s 南宋 territory 基线不符" % tag)
        if "海南省" in ns["territory_provinces"]:
            fail("%s 南宋 territory_provinces 已有海南省" % tag)
        if ns["territory"] != nansong["territory"]:
            fail("%s 南宋 territory 与 merged 不一致" % tag)
        if ns["territory_provinces"] != nansong["territory_provinces"]:
            fail("%s 南宋 territory_provinces 与 merged 不一致" % tag)
    log("  all_states.json + period_05 三处镜像基线 OK（辽 period 行取 907 年始年）")

    ru = load_small(ru_path)["rulers"]
    jin = ru["金"]["rulers"]
    if len(jin) != 10 or jin[1].get("name") != "吴乞买":
        fail("full_rulers 金太宗基线不符")
    if "吴乞买1123-1135" not in ru["金"].get("source", ""):
        fail("full_rulers 金 source 基线不符")
    log("  full_rulers.json 基线 OK")

    # ---- state_polygons 基线（轻量探针逐几何核对）----
    with open(poly_path, encoding="utf-8") as f:
        text = f.read()
    spans = poly_spans(text)

    def g(name, start, year=None):
        geom = probe_geom(text, spans, name, start, year)
        return geom

    # E-E1/E-E2/E-E5：辽
    y16_in = {k: True for k in Y16}
    y16_in["朔州"] = True
    gg = g("辽", 916, 936)
    exp = dict(y16_in)
    for k in ["幽州北京", "蓟州", "顺州顺义", "檀州密云", "儒州延庆"]:
        exp[k] = False
    exp["易县"] = False
    exp["霸县"] = False
    exp["霸州市区"] = False
    exp["文安县"] = False
    check_points(gg, exp, "辽936基线")
    del gg
    gc.collect()
    gg = g("辽", 916, 938)
    exp = dict(y16_in)
    exp["易县"] = True
    exp["霸县"] = True
    exp["霸州市区"] = True
    exp["文安县"] = True
    check_points(gg, exp, "辽938基线")
    del gg
    gc.collect()
    ev938 = poly_event(text, spans, "辽", 916, 938)
    if ev938 != ("938年石敬瑭割燕云十六州：得幽州（北京）、蓟州（天津）"
                 "及燕云十六州（河北北部、山西北部）"):
        fail("辽938 event 基线不符：%r" % ev938)
    if poly_event(text, spans, "辽", 916, 936) is not None:
        fail("辽936 已有 event（基线预期无）")
    log("  辽 936/938 基线 OK")

    # E-E3/E-E4：北宋 base + 全部 11 个 changes
    ns_years = [None, 963, 965, 971, 975, 976, 978, 979, 1038, 1122, 1123, 1125]
    for y in ns_years:
        gg = g("北宋", 960, y)
        check_points(gg, {"云州大同": True, "武州宣化": True,
                          "易县": False, "霸县": False, "雄州": True,
                          "霸州市区": False, "文安县": False},
                     "北宋%s基线" % (y if y is not None else "base"))
        del gg
        gc.collect()
    log("  北宋 base+11 changes 基线 OK（含 965，与审计 E3 列表同源）")

    # E-E6：西夏 base
    gg = g("西夏", 1038)
    check_points(gg, {"延安": True, "庆阳": True, "环县": True,
                      "盐池": True, "定边": True, "靖边": True}, "西夏base基线")
    del gg
    gc.collect()
    log("  西夏 base 基线 OK")

    # E-E7/N4/N6/N7：南宋
    for y in [None, 1141, 1235, 1253]:
        gg = g("南宋", 1127, y)
        exp = {k: False for k in HAINAN5}
        exp["台北"] = False
        exp["台中"] = False
        exp["高雄"] = False
        exp["澎湖内"] = True
        exp["钓鱼岛内"] = True
        exp["彭佳屿内"] = True
        check_points(gg, exp, "南宋%s基线" % (y if y is not None else "base"))
        del gg
        gc.collect()
    gg = g("南宋", 1127, 1276)
    exp = {k: True for k in HAINAN5}
    exp["台北"] = False
    exp["澎湖内"] = False
    exp["钓鱼岛内"] = False
    exp["彭佳屿内"] = False
    check_points(gg, exp, "南宋1276基线")
    del gg
    gc.collect()
    if "湖北、台湾、江苏南部" not in poly_note(text, spans, "南宋", 1127):
        fail("南宋 note 无 '湖北、台湾、江苏南部'")
    log("  南宋 base/1141/1235/1253/1276 基线 OK")

    # E-E8 复核（见文件头说明）：邓州市已正确在金 1141 内、不在南宋 1141 内；
    # 审计点落在宛城区（南阳府，1141 年属宋）。三项全符才跳过，否则报错停下。
    check_E8(text, spans)
    log("  E-E8 复核：邓州市已正确在金 1141 内，南宋 1141 无邓州——跳过几何修改")

    # E-E9：金 1141
    gg = g("金", 1115, 1141)
    check_points(gg, {"安康": True, "邓州审计点": False, "唐州": True,
                      "绥德": True, "商洛": False}, "金1141基线")
    del gg
    gc.collect()
    log("  金 1141 基线 OK")

    # E-E10/N8：大蒙古国
    for y in [1227, 1234, 1253]:
        gg = g("大蒙古国", 1206, y)
        exp = {"喀什": True, "伊犁": True}
        exp["吐鲁番"] = (y != 1227)
        exp["哈密"] = (y != 1227)
        if y == 1253:
            exp["泸州"] = True
            exp["东辽开原"] = True
            exp["昆明"] = True
            exp["拉萨"] = True
        check_points(gg, exp, "大蒙古国%s基线" % y)
        del gg
        gc.collect()
    log("  大蒙古国 1227/1234/1253 基线 OK")

    # E-E10/E-E11：元 base/1279
    gg = g("元", 1271)
    check_points(gg, {"喀什": True, "伊犁": True,
                      "吐鲁番": True, "哈密": True,
                      "台北": False, "澎湖内": False}, "元base基线")
    del gg
    gc.collect()
    note_yuan = poly_note(text, spans, "元", 1271)
    if "（含台湾省，系数据集既有的统一疆域快照，未改动）" not in note_yuan:
        fail("元 note 无 E-E11 目标句")
    gg = g("元", 1271, 1279)
    check_points(gg, {"台北": False, "台中": False, "高雄": False,
                      "澎湖内": False, "海口": True}, "元1279基线")
    del gg
    gc.collect()
    log("  元 base/1279 基线 OK")

    # 北宋 note（P19 锚点）与大蒙古国 note（E10 锚点）
    if "未单列；1127年靖康之难即死亡。" not in poly_note(text, spans, "北宋", 960):
        fail("北宋 note 无 P19 锚点")
    if "1253年几何含辽宁、吉林、黑龙江（东辽地，系藩属重叠，提请统筹定夺）。" \
            not in poly_note(text, spans, "大蒙古国", 1206):
        fail("大蒙古国 note 无 E10 锚点")
    log("  note 锚点 OK")
    del text
    gc.collect()
    log("Phase A 全部基线通过")


def check_E8(text, spans):
    """E-E8 复核：邓州市县级几何是否已正确分属。
    断言（任一不符即报错停下，不猜不改）：
      1) 南宋 1141 ∩ 邓州市 ≈ 0（邓州已不在南宋 1141 内）；
      2) 金 1141 ∩ 邓州市 ≈ 全县（邓州已在金 1141 内）；
      3) 审计点 (112.58,32.68) 在宛城区县级几何内，且宛城区全境在南宋 1141 内
         （南阳府 1141 年属宋，和议只割唐、邓二州）。
    """
    dz = bl.clean(bl.county_by_name("邓州市", "41"))
    wc = bl.clean(bl.county_by_name("宛城区", "41"))
    g_ss = probe_geom(text, spans, "南宋", 1127, 1141)
    g_jin = probe_geom(text, spans, "金", 1115, 1141)
    i_ss = g_ss.intersection(dz).area
    i_jin = g_jin.intersection(dz).area
    i_wc = g_ss.intersection(wc).area
    pt = Point(PTS["邓州审计点"])
    ok = (i_ss < 1e-6 and i_jin > 0.20 and wc.covers(pt)
          and abs(i_wc - wc.area) < 1e-6)
    del g_ss, g_jin
    gc.collect()
    if not ok:
        fail("E-E8 复核不符：南宋1141∩邓州市=%.4f 金1141∩邓州市=%.4f "
             "南宋1141∩宛城区=%.4f/%.4f 审计点在宛城区内=%s"
             % (i_ss, i_jin, i_wc, wc.area, wc.covers(pt)))


# ------------------------------------------------------------------
# Phase B1：小文件（full_events_verified / merged_states / full_rulers）
# ------------------------------------------------------------------
def phase_B_small(root):
    log("Phase B1: 小文件编辑")
    ev_path = os.path.join(root, "full_events_verified.json")
    ev = load_small(ev_path)
    k960 = next(k for k in ev["key_years"] if k["year"] == 960)
    k960["intro"] = ("960年赵匡胤代周，建立北宋。971–979年宋先后灭南汉、南唐，"
                     "吴越纳土，灭北汉，完成统一。")
    ev["key_years"] = sorted(ev["key_years"] + NEW_SEGMENTS,
                             key=lambda k: k["year"])
    assert len(ev["key_years"]) == 81
    assert len(set(k["year"] for k in ev["key_years"])) == 81
    n_ev = sum(len(k["events"]) for k in ev["key_years"])
    assert n_ev == 121, n_ev
    sc = ev["scope"]
    sc.update({"key_years": 81, "events": 121, "total_events": 121,
               "duration_seconds": 335, "total_duration_s": 335,
               "engine_frames": 81 * 96, "total_frames": 120 + 81 * 96 + 144})
    save_small(ev_path, ev)
    log("  full_events_verified.json：+8 段（1004/1044/1120/1141/1211/1253/1259/1351），"
        "960 intro 补 B档；scope 73/113/303s/7272f → 81/121/335s/8040f")

    mg_path = os.path.join(root, "merged_states.json")
    mg = load_small(mg_path)
    states = mg["states"]

    def merged_one(name, start):
        return next(s for s in states if s["name"] == name and s["start"] == start)

    liao = merged_one("辽", 916)
    old = liao["notes"][0]
    assert "938年得燕云十六州" in old
    liao["notes"][0] = old.replace("938年得燕云十六州", "936年得燕云十六州")
    log("  E-E1 merged 辽 notes：938年→936年得燕云十六州")

    nansong = merged_one("南宋", 1127)
    old = nansong["territory"]
    assert "广东、广西、四川" in old
    nansong["territory"] = old.replace("广东、广西、四川", "广东、广西、海南、四川")
    idx = nansong["territory_provinces"].index("广西壮族自治区")
    nansong["territory_provinces"].insert(idx + 1, "海南省")
    log("  E-E7 merged 南宋 territory 补提海南（文字 + territory_provinces 加海南省）")

    beisong = merged_one("北宋", 960)
    beisong["territory_provinces"].remove("宁夏回族自治区")
    log("  N9 merged 北宋 territory_provinces 删宁夏回族自治区（几何不动）")
    save_small(mg_path, mg)

    # ---- 三处镜像同步：all_states.json + period_05（与 merged 同改）----
    for tag, path, liao_start in [
            ("all_states.json", os.path.join(root, "dataset", "all_states.json"), 916),
            ("period_05", os.path.join(root, "dataset", "period_05_sui_tang_song_yuan.json"), 907)]:
        doc = load_small(path)
        rows = doc["states"]
        liao2 = row_one(rows, "辽", liao_start, tag)
        liao2["notes"] = replace_once(liao2["notes"], "938年得燕云十六州",
                                       "936年得燕云十六州", tag + " 辽 notes")
        ns2 = row_one(rows, "南宋", 1127, tag)
        ns2["territory"] = replace_once(ns2["territory"], "广东、广西、四川",
                                        "广东、广西、海南、四川", tag + " 南宋 territory")
        assert "海南省" not in ns2["territory_provinces"]
        idx = ns2["territory_provinces"].index("广西壮族自治区")
        ns2["territory_provinces"].insert(idx + 1, "海南省")
        bs2 = row_one(rows, "北宋", 960, tag)
        bs2["territory_provinces"].remove("宁夏回族自治区")
        save_small(path, doc)
        log("  E-E1/E-E7/N9 %s 同步：辽 notes 938→936、南宋补海南、北宋删宁夏" % tag)

    ru_path = os.path.join(root, "full_rulers.json")
    ru = load_small(ru_path)
    jin = ru["rulers"]["金"]
    assert jin["rulers"][1]["name"] == "吴乞买"
    jin["rulers"][1]["name"] = "完颜晟"
    jin["rulers"][1]["note"] = "女真名吴乞买"
    old = jin["source"]
    assert "吴乞买1123-1135" in old
    jin["source"] = old.replace("吴乞买1123-1135", "完颜晟（女真名吴乞买）1123-1135")
    save_small(ru_path, ru)
    log("  N1 full_rulers 金太宗：吴乞买→完颜晟，注女真名吴乞买")

# ------------------------------------------------------------------
# Phase B2：state_polygons.json 几何 + 文字（轻量拼接，一次一个几何）
#
# 注意：本组初版用 polytools.find_entries/replace_entry（整条目解析），
# 在共享 6GB 虚拟机上与并行组（A/B 补丁各占 ~1GB）叠加时被 OOM 杀掉
# （实测单次 find_entries('北宋') 峰值 RSS 约 1.8GB，再叠加 mapping/
# dumps 与县级缓存即超限）。故几何编辑改用与 E组探查同一方法：
# 文本定位条目跨度 + json.JSONDecoder().raw_decode 单个几何值；
# 替换用流式写盘（_splice）：旧串 + 8MB 块缓冲落盘后重读，峰值约一个
# 文件副本（~210MB），不在内存里拼整文件（旧串 + 两切片 + 新串约 3 倍
# 文件大小，2026-12-01 另一次与 C/F 组并行运行时仍被 OOM 杀掉）。
# polytools 只保留最终 check_parses 校验（子进程隔离，见 Phase C）。
# 拼接规则与 polytools 一致：只替换目标几何值 / event / note 字符串，
# 不动其他字节；每国改完 gc。每次替换即落盘，失败中途退出会留下已替换
# 的部分——与旧版按国 save() 一致，失败后须从原始文件恢复重跑。
# ------------------------------------------------------------------
class PolyEditor:
    """单文件文本编辑器：定位条目跨度，替换单个几何/event/note 值。"""

    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8") as f:
            self.text = f.read()

    def span(self, name, start):
        pat = '{"name": %s, "start": %d' % (
            json.dumps(name, ensure_ascii=False), start)
        a = self.text.find(pat)
        if a < 0:
            fail("PolyEditor: 找不到条目 %s %s" % (name, start))
        b = self.text.find('{"name": ', a + 1)
        if b < 0:
            b = len(self.text)
        return a, b

    def geom_span(self, name, start, year=None):
        """返回 (值起, 值止, shapely 几何)。year=None 取 base 几何。"""
        a, b = self.span(name, start)
        if year is None:
            p = self.text.find('"geometry":', a, b)
            if p < 0:
                fail("PolyEditor: %s 无 base geometry" % name)
        else:
            yp = self.text.find('"year": %d,' % year, a, b)
            if yp < 0:
                fail("PolyEditor: %s 无 change %s" % (name, year))
            p = self.text.find('"geometry":', yp, b)
            if p < 0:
                fail("PolyEditor: %s %s 无 geometry" % (name, year))
        vpos = self.text.find(":", p) + 1
        while self.text[vpos] in " \t":
            vpos += 1
        obj, end = _DEC.raw_decode(self.text, vpos)
        return vpos, end, make_valid(shape(obj))

    def _write_range(self, f, a, b):
        """把 self.text[a:b] 按 8MB 块写入 f（不产生大切片副本）。"""
        CH = 8 * 1024 * 1024
        i = a
        while i < b:
            j = min(i + CH, b)
            f.write(self.text[i:j])
            i = j

    def _splice(self, vs, ve, new_text):
        """把 [vs:ve) 替换为 new_text：流式写临时文件后替换落盘，再重读。

        峰值约一个文件副本（~210MB）+ 8MB 块缓冲。每次替换即落盘。
        """
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            self._write_range(f, 0, vs)
            f.write(new_text)
            self._write_range(f, ve, len(self.text))
        os.replace(tmp, self.path)
        del self.text
        gc.collect()
        with open(self.path, encoding="utf-8") as f:
            self.text = f.read()

    def set_geom(self, name, start, year, new_geom):
        """把 base/change 几何值替换为 new_geom（shapely）。返回新几何。"""
        new_geom = bl.clean(new_geom)
        vs, ve, _ = self.geom_span(name, start, year)
        new_text = json.dumps(mapping(new_geom), ensure_ascii=False)
        self._splice(vs, ve, new_text)
        return new_geom

    def event_span(self, name, start, year):
        """返回 (值起, 值止, event 或 None)。change 无 event 时返回 None。"""
        a, b = self.span(name, start)
        yp = self.text.find('"year": %d,' % year, a, b)
        if yp < 0:
            fail("PolyEditor: %s 无 change %s" % (name, year))
        nxt = self.text.find('"year":', yp + 1, b)
        chunk_end = nxt if nxt > 0 else b
        ep = self.text.find('"event":', yp, chunk_end)
        if ep < 0:
            return None
        vpos = self.text.find(":", ep) + 1
        while self.text[vpos] in " \t":
            vpos += 1
        val, end = _DEC.raw_decode(self.text, vpos)
        return vpos, end, val

    def set_event(self, name, start, year, new_event):
        """替换某 change 的 event；无 event 时在几何值后插入。"""
        found = self.event_span(name, start, year)
        new_text = json.dumps(new_event, ensure_ascii=False)
        if found is not None:
            vs, ve, _ = found
            self._splice(vs, ve, new_text)
        else:
            # 插入：{"year": Y, "geometry": {...}} -> {..., "event": "..."}
            vs, ve, _ = self.geom_span(name, start, year)
            ins = ', "event": ' + new_text
            self._splice(ve, ve, ins)

    def note_span(self, name, start):
        """返回条目 note 字符串值跨度（最后一个 "note":）。"""
        a, b = self.span(name, start)
        ms = list(re.finditer(r'"note":\s*"', self.text[a:b]))
        if not ms:
            fail("PolyEditor: %s 无 note" % name)
        m = ms[-1]
        pos = self.text.find(":", a + m.start()) + 1
        while self.text[pos] in " \t":
            pos += 1
        val, end = _DEC.raw_decode(self.text, pos)
        return pos, end, val

    def set_note(self, name, start, old_sub, new_sub):
        """条目 note 内做一次子串替换（须唯一命中）。"""
        vs, ve, val = self.note_span(name, start)
        if old_sub not in val:
            fail("PolyEditor: %s note 无锚点 %r" % (name, old_sub))
        if val.count(old_sub) != 1:
            fail("PolyEditor: %s note 锚点 %r 命中 %d 次（须唯一）"
                 % (name, old_sub, val.count(old_sub)))
        new_text = json.dumps(val.replace(old_sub, new_sub),
                              ensure_ascii=False)
        self._splice(vs, ve, new_text)

    def save(self):
        """空操作：每次 _splice 已即时落盘。保留接口供调用点使用。"""


def _polys(g):
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type == "MultiPolygon":
        return list(g.geoms)
    if g.geom_type == "GeometryCollection":
        out = []
        for p in g.geoms:
            if p.geom_type == "Polygon":
                out.append(p)
            elif p.geom_type == "MultiPolygon":
                out.extend(p.geoms)
        return out
    raise ValueError("unexpected geom type %s" % g.geom_type)


def phase_B_poly(root):
    log("Phase B2: state_polygons.json 编辑（轻量拼接）")
    poly_path = os.path.join(root, "dataset", "state_polygons.json")

    # ---- 县级切割/并入几何（一次算好，复用；算完释放原始县级缓存）----
    beijing = bl.clean(bl.province_geom("北京市"))
    jizhou = bl.clean(bl.county_by_name("蓟州区", "12"))
    yixian = bl.clean(bl.county_by_name("易县", "13"))
    baxian = bl.clean(bl.county_by_name("霸州市", "13"))
    wenan = bl.clean(bl.county_by_name("文安县", "13"))
    datong = bl.clean(bl.city_geom("大同市"))
    xuanhua = bl.clean(bl.county_by_name("宣化区", "13"))
    yanan = bl.clean(bl.city_geom("延安市"))
    qingyang = bl.clean(bl.city_geom("庆阳市"))
    huanxian = bl.clean(bl.county_by_name("环县", "62"))
    ankang = bl.clean(bl.city_geom("安康市"))
    kashi = bl.counties_by_prefix("6531")          # 喀什地区
    yili = bl.counties_by_prefix("6540")           # 伊犁州直辖
    luzhou = bl.clean(bl.city_geom("泸州市"))
    if not kashi.covers(Point(PTS["喀什"])):
        fail("切割几何 喀什地区未覆盖诊断点")
    if not yili.covers(Point(PTS["伊犁"])):
        fail("切割几何 伊犁直辖未覆盖诊断点")
    # 释放原始县级数据缓存（~220MB），只保留已算好的 shapely 几何
    bl._counties = None
    bl._cities = None
    bl._provinces = None
    gc.collect()
    log("  县级几何就绪（原始缓存已释放）")

    ed = PolyEditor(poly_path)

    # ---- E-E1/E-E2/E-E5：辽 ----
    _, _, g936 = ed.geom_span("辽", 916, 936)
    g936_new = bl.clean(unary_union([g936, beijing, jizhou]))
    check_points(g936_new, {k: True for k in Y16 + ["朔州"]}, "辽936修后")
    # 936 不含文安县（莫州属县）是 E-E2 同源残留，不补；此处断言现状。
    check_points(g936_new, {"易县": False, "霸县": False,
                            "霸州市区": False, "文安县": False}, "辽936修后（易/霸）")
    ed.set_geom("辽", 916, 936, g936_new)
    ed.set_event("辽", 916, 936,
                 "936年石敬瑭割燕云十六州：得幽州、蓟州、瀛、莫、涿、檀、顺、新、"
                 "妫、儒、武、云、应、寰、朔、蔚十六州")
    del g936, g936_new
    gc.collect()
    _, _, g938 = ed.geom_span("辽", 916, 938)
    # E-E5 只剔易县＋霸州市：审计“霸县”点在文安县内，文安县属莫州、
    # 936 年已割予辽，938 年含之正确，保留；霸州市区点验证霸州市已剔。
    g938_new = bl.clean(g938.difference(unary_union([yixian, baxian])))
    check_points(g938_new, {k: True for k in Y16 + ["朔州"]}, "辽938修后")
    check_points(g938_new, {"易县": False, "霸州市区": False,
                            "霸县": True, "文安县": True}, "辽938修后（易/霸）")
    ed.set_geom("辽", 916, 938, g938_new)
    ed.set_event("辽", 916, 938, "938年后晋奉十六州图籍来献，辽升幽州为南京")
    del g938, g938_new
    gc.collect()
    ed.save()
    log("  E-E1/E-E2/E-E5 辽：936 补幽州·蓟州·顺州·檀州·儒州（北京市+蓟州区），"
        "936 加割让 event；938 剔易州·霸州，event 改图籍来献/升幽州为南京")

    # ---- E-E3/E-E4 + P19：北宋 ----
    # E-E4 补“霸县”= 宋霸州州境：霸州市＋文安县（大城县已在几何内）。
    cut_ns = unary_union([datong, xuanhua])
    add_ns = unary_union([yixian, baxian, wenan])
    _, _, g = ed.geom_span("北宋", 960)
    g_new = bl.clean(unary_union([g.difference(cut_ns), add_ns]))
    check_points(g_new, {"云州大同": False, "武州宣化": False,
                         "易县": True, "霸县": True, "雄州": True,
                         "霸州市区": True, "文安县": True}, "北宋base修后")
    ed.set_geom("北宋", 960, None, g_new)
    del g, g_new
    gc.collect()
    for y in [963, 965, 971, 975, 976, 978, 979, 1038, 1122, 1123, 1125]:
        _, _, g = ed.geom_span("北宋", 960, y)
        g_new = bl.clean(unary_union([g.difference(cut_ns), add_ns]))
        check_points(g_new, {"云州大同": False, "武州宣化": False,
                             "易县": True, "霸县": True, "雄州": True,
                             "霸州市区": True, "文安县": True},
                     "北宋%s修后" % y)
        ed.set_geom("北宋", 960, y, g_new)
        del g, g_new
        gc.collect()
    ed.set_note("北宋", 960,
                "未单列；1127年靖康之难即死亡。",
                "未单列；1123年宋赎回燕京七州，1125年金再取，短暂波动，"
                "未单列几何变化；1127年靖康之难即死亡。")
    ed.save()
    log("  E-E3/E-E4 北宋：base+11 changes 剔云州大同·武州宣化、补易县·霸州"
        "（霸州市+文安县；大城县已在）；"
        "P19/N5 note 加 1123 赎燕京七州、1125 金再取")

    # ---- E-E6：西夏 ----
    _, _, g = ed.geom_span("西夏", 1038)
    g_new = bl.clean(g.difference(unary_union([yanan, qingyang, huanxian])))
    check_points(g_new, {"延安": False, "庆阳": False, "环县": False,
                         "盐池": True, "定边": True, "靖边": True}, "西夏base修后")
    ed.set_geom("西夏", 1038, None, g_new)
    del g, g_new
    gc.collect()
    ed.save()
    log("  E-E6 西夏：base 剔延安府·庆阳府·环州（盐池/定边/靖边未核实，不动）")

    # ---- E-E7/N4/N6/N7：南宋（E-E8 已复核跳过）----
    _, _, g1276 = ed.geom_span("南宋", 1127, 1276)
    # 海南分量：取 1276 变化几何在海南岛 bbox 内的部分（= 海南岛全岛，
    # 与海南省 province 几何 bbox 内部分面积一致 3.192；三沙远岛不取）。
    hainan = bl.clean(g1276.intersection(box(108.5, 18.0, 111.2, 20.2)))
    check_points(hainan, {k: True for k in HAINAN5}, "海南分量")
    if not (2.5 < hainan.area < 3.5):
        fail("海南分量面积异常：%.3f" % hainan.area)
    # 澎湖分量：取 base 几何中澎湖列岛 5 个多边形（形心 119.4–119.75E，
    # 23.15–23.7N）。
    _, _, g_base = ed.geom_span("南宋", 1127)
    penghu_parts = [p for p in _polys(g_base)
                    if 119.4 <= p.centroid.x <= 119.75
                    and 23.15 <= p.centroid.y <= 23.7]
    if len(penghu_parts) != 5:
        fail("澎湖分量多边形 %d 个（预期 5）" % len(penghu_parts))
    penghu = bl.clean(unary_union(penghu_parts))
    if not penghu.covers(Point(PTS["澎湖内"])):
        fail("澎湖分量未覆盖澎湖内部点")
    # N6：base 剔钓鱼岛、彭佳屿两个岛屿多边形（按内部点判定）。
    base_polys = _polys(g_base)
    keep = [p for p in base_polys
            if not (p.covers(Point(PTS["钓鱼岛内"]))
                    or p.covers(Point(PTS["彭佳屿内"])))]
    if len(base_polys) - len(keep) != 2:
        fail("N6 剔除多边形 %d 个（预期 2）" % (len(base_polys) - len(keep)))
    g_base_new = bl.clean(unary_union([unary_union(keep), hainan]))
    check_points(g_base_new, {k: True for k in HAINAN5}, "南宋base修后（海南）")
    check_points(g_base_new, {"台北": False, "台中": False, "高雄": False,
                              "钓鱼岛内": False, "钓鱼岛审计点": False,
                              "彭佳屿内": False, "彭佳屿审计点": False,
                              "澎湖内": True}, "南宋base修后（岛屿）")
    ed.set_geom("南宋", 1127, None, g_base_new)
    del g_base, g_base_new
    gc.collect()
    for y in [1141, 1235, 1253]:
        _, _, g = ed.geom_span("南宋", 1127, y)
        g_new = bl.clean(unary_union([g, hainan]))
        check_points(g_new, {k: True for k in HAINAN5}, "南宋%s修后" % y)
        ed.set_geom("南宋", 1127, y, g_new)
        del g, g_new
        gc.collect()
    # N7：1276 补澎湖
    g_new = bl.clean(unary_union([g1276, penghu]))
    check_points(g_new, {"澎湖内": True}, "南宋1276修后（澎湖）")
    check_points(g_new, {k: True for k in HAINAN5}, "南宋1276修后（海南）")
    ed.set_geom("南宋", 1127, 1276, g_new)
    del g1276, g_new, hainan, penghu
    gc.collect()
    ed.set_note("南宋", 1127, "湖北、台湾、江苏南部", "湖北、江苏南部")
    ed.save()
    log("  E-E7 南宋：base/1141/1235/1253 补海南全岛（取自 1276 几何）；"
        "N6 base 剔钓鱼岛·彭佳屿；N7 1276 补澎湖；N4 note 删“台湾”二字")

    # ---- E-E9：金 1141（只改 1141；1131/1206/1213/1215/1216/1219/1233
    #      同含安康为同源残留，见 Phase C 警告与 FIX_REPORT_E.md）----
    for y in [1131, 1206, 1213, 1215, 1216, 1219, 1233]:
        _, _, gg = ed.geom_span("金", 1115, y)
        if gg.covers(Point(PTS["安康"])):
            warn("金 %s 变化几何亦含安康（与 E-E9 同源，本补丁按任务范围只改 1141）" % y)
        del gg
        gc.collect()
    _, _, g = ed.geom_span("金", 1115, 1141)
    g_new = bl.clean(g.difference(ankang))
    check_points(g_new, {"安康": False, "唐州": True, "绥德": True,
                         "商洛": False, "邓州审计点": False}, "金1141修后")
    ed.set_geom("金", 1115, 1141, g_new)
    del g, g_new
    gc.collect()
    ed.save()
    log("  E-E9 金：1141 剔安康（金州，属宋）；绥德未核实，不动")

    # ---- E-E10/N8：大蒙古国 ----
    cut_mg = unary_union([kashi, yili])
    _, _, gg = ed.geom_span("大蒙古国", 1206, 1235)
    if gg.covers(Point(PTS["喀什"])) or gg.covers(Point(PTS["伊犁"])):
        warn("大蒙古国 1235 变化几何亦含喀什/伊犁（与 E-E10 同源，本补丁按任务范围"
             "只改 1227/1234/1253）")
    del gg
    gc.collect()
    for y in [1227, 1234, 1253]:
        _, _, g = ed.geom_span("大蒙古国", 1206, y)
        g_new = bl.clean(g.difference(cut_mg))
        if y == 1253:
            g_new = bl.clean(g_new.difference(luzhou))
        exp = {"喀什": False, "伊犁": False,
               "吐鲁番": (y != 1227), "哈密": (y != 1227)}
        if y == 1253:
            exp.update({"泸州": False, "东辽开原": True,
                        "昆明": True, "拉萨": True})
        check_points(g_new, exp, "大蒙古国%s修后" % y)
        ed.set_geom("大蒙古国", 1206, y, g_new)
        del g, g_new
        gc.collect()
    ed.set_note(
        "大蒙古国", 1206,
        "1253年几何含辽宁、吉林、黑龙江（东辽地，系藩属重叠，提请统筹定夺）。",
        "1253年几何含辽宁、吉林、黑龙江（东辽地，系藩属重叠，提请统筹定夺）。"
        "直辖口径：1227/1234/1253年变化剔除察合台汗国地（喀什、伊犁）；"
        "名义范围还包括四大汗国（钦察、察合台、窝阔台、伊儿汗国），"
        "见 merged territory 文字。")
    ed.save()
    log("  E-E10/N8 大蒙古国：1227/1234/1253 剔喀什·伊犁（吐鲁番·哈密不剔）；"
        "1253 另剔泸州；note 注明直辖口径与名义范围含四大汗国")

    # ---- E-E10/E-E11：元 ----
    _, _, gg = ed.geom_span("元", 1271, 1276)
    if gg.covers(Point(PTS["喀什"])) or gg.covers(Point(PTS["伊犁"])):
        warn("元 1276 变化几何亦含喀什/伊犁（与 E-E10 同源，本补丁按任务范围只改 base）")
    del gg
    gc.collect()
    _, _, g = ed.geom_span("元", 1271)
    g_new = bl.clean(g.difference(cut_mg))
    check_points(g_new, {"喀什": False, "伊犁": False,
                         "吐鲁番": True, "哈密": True,
                         "台北": False, "澎湖内": False}, "元base修后")
    ed.set_geom("元", 1271, None, g_new)
    del g, g_new
    gc.collect()
    ed.set_note("元", 1271, "－重庆－台湾。",
                "－重庆－台湾－喀什、伊犁（察合台汗国地，直辖口径）。")
    ed.set_note("元", 1271,
                "（含台湾省，系数据集既有的统一疆域快照，未改动）",
                "（不含台湾本岛）")
    ed.save()
    del ed
    gc.collect()
    log("  E-E10/E-E11 元：base 剔喀什·伊犁；note 基底公式补剔察合台汗国地，"
        "1279 变化注记“（含台湾省）”改为“（不含台湾本岛）”")


# ------------------------------------------------------------------
# Phase C：验证（重读落盘文件；counts、关键名、定点抽查、全量解析）
# ------------------------------------------------------------------
def phase_C(root):
    log("Phase C: 验证")
    ev = load_small(os.path.join(root, "full_events_verified.json"))
    sc = ev["scope"]
    for k, want in [("key_years", 81), ("events", 121), ("total_events", 121),
                    ("duration_seconds", 335), ("total_duration_s", 335),
                    ("total_frames", 8040), ("engine_frames", 7776)]:
        assert sc.get(k) == want, "scope.%s=%r" % (k, sc.get(k))
    years = [k["year"] for k in ev["key_years"]]
    assert years == sorted(years) and len(set(years)) == 81
    for s in NEW_SEGMENTS:
        got = next(k for k in ev["key_years"] if k["year"] == s["year"])
        assert got["intro"] == s["intro"], s["year"]
        assert got["highlight"] == s["highlight"], s["year"]
        assert got["ruler_panel"] == s["ruler_panel"], s["year"]
        assert got["events"] == s["events"], s["year"]
    k960 = next(k for k in ev["key_years"] if k["year"] == 960)
    assert k960["intro"].endswith("971–979年宋先后灭南汉、南唐，吴越纳土，灭北汉，完成统一。")
    log("  full_events_verified.json：81 段 / 121 事件 / 335s / 8040f，8 段新段逐项核对 OK")

    mg = load_small(os.path.join(root, "merged_states.json"))
    states = mg["states"]
    liao = next(s for s in states if s["name"] == "辽" and s["start"] == 916)
    assert "936年得燕云十六州" in liao["notes"][0]
    assert "938年得燕云十六州" not in liao["notes"][0]
    ns = next(s for s in states if s["name"] == "南宋" and s["start"] == 1127)
    assert "广东、广西、海南、四川" in ns["territory"]
    assert "海南省" in ns["territory_provinces"]
    bs = next(s for s in states if s["name"] == "北宋" and s["start"] == 960)
    assert "宁夏回族自治区" not in bs["territory_provinces"]
    log("  merged_states.json：辽/南宋/北宋三处核对 OK")

    # 三处镜像同步校验：重读三文件，断言改后字段跨文件一致。
    mg2 = load_small(os.path.join(root, "merged_states.json"))["states"]
    as2 = load_small(os.path.join(root, "dataset", "all_states.json"))["states"]
    p52 = load_small(os.path.join(root, "dataset", "period_05_sui_tang_song_yuan.json"))["states"]
    liao_m = next(s for s in mg2 if s["name"] == "辽" and s["start"] == 916)
    assert "936年得燕云十六州" in liao_m["notes"][0]
    assert "938年得燕云十六州" not in liao_m["notes"][0]
    for tag, rows, ls in [("all_states", as2, 916), ("period_05", p52, 907)]:
        nt = row_one(rows, "辽", ls, tag)["notes"]
        assert "936年得燕云十六州" in nt, tag
        assert "938年得燕云十六州" not in nt, tag
        bs2 = row_one(rows, "北宋", 960, tag)
        ns2 = row_one(rows, "南宋", 1127, tag)
        m_bs = next(s for s in mg2 if s["name"] == "北宋" and s["start"] == 960)
        m_ns = next(s for s in mg2 if s["name"] == "南宋" and s["start"] == 1127)
        assert bs2["territory"] == m_bs["territory"], tag
        assert bs2["territory_provinces"] == m_bs["territory_provinces"], tag
        assert "宁夏回族自治区" not in bs2["territory_provinces"], tag
        assert ns2["territory"] == m_ns["territory"], tag
        assert ns2["territory_provinces"] == m_ns["territory_provinces"], tag
        assert "广东、广西、海南、四川" in ns2["territory"], tag
        assert "海南省" in ns2["territory_provinces"], tag
    log("  三处镜像同步核对 OK（merged/all_states/period_05 辽·南宋·北宋一致）")

    ru = load_small(os.path.join(root, "full_rulers.json"))["rulers"]
    assert ru["金"]["rulers"][1]["name"] == "完颜晟"
    assert ru["金"]["rulers"][1].get("note") == "女真名吴乞买"
    assert "完颜晟（女真名吴乞买）1123-1135" in ru["金"]["source"]
    log("  full_rulers.json：金太宗完颜晟核对 OK")

    poly_path = os.path.join(root, "dataset", "state_polygons.json")
    with open(poly_path, encoding="utf-8") as f:
        text = f.read()
    spans = poly_spans(text)

    def g(name, start, year=None):
        return probe_geom(text, spans, name, start, year)

    gg = g("辽", 916, 936)
    check_points(gg, {k: True for k in Y16 + ["朔州"]}, "落盘复核 辽936")
    check_points(gg, {"易县": False, "霸县": False,
                      "霸州市区": False, "文安县": False}, "落盘复核 辽936")
    del gg
    gc.collect()
    gg = g("辽", 916, 938)
    check_points(gg, {"易县": False, "霸州市区": False,
                      "霸县": True, "文安县": True}, "落盘复核 辽938")
    del gg
    gc.collect()
    gg = g("北宋", 960)
    check_points(gg, {"云州大同": False, "武州宣化": False,
                      "易县": True, "霸县": True, "雄州": True,
                      "霸州市区": True, "文安县": True}, "落盘复核 北宋base")
    del gg
    gc.collect()
    gg = g("北宋", 960, 1125)
    check_points(gg, {"云州大同": False, "武州宣化": False,
                      "易县": True, "霸县": True,
                      "霸州市区": True, "文安县": True}, "落盘复核 北宋1125")
    del gg
    gc.collect()
    gg = g("西夏", 1038)
    check_points(gg, {"延安": False, "庆阳": False, "环县": False,
                      "盐池": True, "定边": True, "靖边": True}, "落盘复核 西夏base")
    del gg
    gc.collect()
    gg = g("南宋", 1127)
    check_points(gg, {k: True for k in HAINAN5}, "落盘复核 南宋base海南")
    check_points(gg, {"钓鱼岛内": False, "钓鱼岛审计点": False,
                      "彭佳屿内": False, "彭佳屿审计点": False,
                      "澎湖内": True, "台北": False}, "落盘复核 南宋base岛屿")
    del gg
    gc.collect()
    gg = g("南宋", 1127, 1276)
    check_points(gg, {"澎湖内": True}, "落盘复核 南宋1276澎湖")
    del gg
    gc.collect()
    gg = g("金", 1115, 1141)
    check_points(gg, {"安康": False, "唐州": True, "绥德": True}, "落盘复核 金1141")
    del gg
    gc.collect()
    gg = g("大蒙古国", 1206, 1253)
    check_points(gg, {"喀什": False, "伊犁": False, "泸州": False,
                      "吐鲁番": True, "哈密": True, "东辽开原": True},
                 "落盘复核 大蒙古国1253")
    del gg
    gc.collect()
    gg = g("元", 1271)
    check_points(gg, {"喀什": False, "伊犁": False,
                      "吐鲁番": True, "哈密": True}, "落盘复核 元base")
    del gg
    gc.collect()
    # 南宋 1141/1235/1253 钓鱼岛同源残留（任务范围只改 base，落盘复核仅提示）
    for y in [1141, 1235, 1253]:
        gg = g("南宋", 1127, y)
        if gg.covers(Point(PTS["钓鱼岛内"])):
            warn("南宋 %s 变化几何仍含钓鱼岛（与 N6 同源，本补丁按任务范围只改 base）" % y)
        del gg
        gc.collect()
    if "湖北、江苏南部" not in poly_note(text, spans, "南宋", 1127):
        fail("落盘复核：南宋 note N4 未生效")
    if "（不含台湾本岛）" not in poly_note(text, spans, "元", 1271):
        fail("落盘复核：元 note E-E11 未生效")
    if "1123年宋赎回燕京七州，1125年金再取" not in poly_note(text, spans, "北宋", 960):
        fail("落盘复核：北宋 note P19 未生效")
    if poly_event(text, spans, "辽", 916, 938) != "938年后晋奉十六州图籍来献，辽升幽州为南京":
        fail("落盘复核：辽938 event 未生效")
    log("  state_polygons.json 落盘定点抽查全部通过")
    del text, spans
    gc.collect()

    # 全量解析校验：子进程隔离（本进程不再持有大对象；共享虚拟机内存紧张时
    # 若子进程被 OOM 杀掉，打印独立复核命令并报错，不谎称通过）。
    import subprocess
    cmd = [sys.executable, "-c",
           "import sys; sys.path.insert(0, %r); import polytools as pt; "
           "print(pt.check_parses(%r))"
           % (os.path.dirname(os.path.abspath(__file__)), poly_path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        fail("polytools.check_parses 未完成（returncode=%d）：%s\n"
             "请单开进程复核：python3 -c \"import polytools as pt; "
             "print(pt.check_parses('dataset/state_polygons.json'))\""
             % (r.returncode, (r.stderr or r.stdout).strip()[-500:]))
    log("  polytools.check_parses：%s，解析通过" % r.stdout.strip())
    log("Phase C 全部通过")


def main():
    ap = argparse.ArgumentParser(description="E组（宋辽金元）修复补丁")
    ap.add_argument("--root", default=os.path.dirname(os.path.abspath(__file__)),
                    help="数据文件根目录（默认：脚本所在目录）")
    args = ap.parse_args()
    root = args.root
    log("root=%s" % root)
    for p in ["full_events_verified.json", "merged_states.json",
              "full_rulers.json", os.path.join("dataset", "state_polygons.json"),
              os.path.join("dataset", "all_states.json"),
              os.path.join("dataset", "period_05_sui_tang_song_yuan.json")]:
        if not os.path.exists(os.path.join(root, p)):
            fail("缺少文件：%s" % p)
    phase_A(root)
    phase_B_small(root)
    phase_B_poly(root)
    phase_C(root)
    log("全部完成：E组修复已应用。三处镜像（merged/all_states/period_05）已同步；"
        "提醒：gen_full_config.py 内写死的 73/113 断言与 counts 须由总指挥同步"
        "改为 81/121 后再重新生成配置；"
        "E-E8 不成立未改、E-E10/金安康/南宋钓鱼岛的同源兄弟年份见报告。")


if __name__ == "__main__":
    main()
