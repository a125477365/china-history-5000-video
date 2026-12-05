#!/usr/bin/env python3
"""C组（魏晋南北朝 220-589）修复补丁 — AUDIT_CHRONICLE_C_WEIJIN.md / 综合报告 §2.3/§3.3/§5 P6/P7.

只写补丁，不直接改正式数据文件：本脚本由总指挥在正式文件上运行一次。
运行前先校验基线（counts / 关键旧值 / 新条目不存在），任一基线不符即报错退出，
不写任何文件。所有小文件改动先做，polygons 改动随后，最后自检。

三处镜像同步（总指挥 2026-12-01 补充，F组发现）：同一国家 datum 在
merged_states.json / dataset/all_states.json / dataset/period_*.json 三处镜像；
只改前两处、一次重建（build_merged_states.py）即回退（period_of 按
(name,start,end) 查 period 文件，缺行即 KeyError）。故本补丁把 5 个改字段的
国家 + 吐谷浑 E7 + 6 个新国家同步写进 dataset/period_04_three_kingdoms.json
（本组时期文件；新行按起年插入；9 个字段与改后 all_states 逐字一致）。
period 文件是紧凑单行 + key 排序 + 无尾换行，与 dump_compact 同款，往返字节一致。

修复清单（编号见 AUDIT_CHRONICLE_C_WEIJIN.md）：
  漏了  C-L1 高昌国 460-640 / C-L2 武都国 443-477 / C-L3 武兴国 478-553 /
        C-L4 阴平国 553-580 / C-L5 邓至国 约430-554 / C-L6 梁·萧栋 551 /
        C-L7 梁·萧渊明 555（以上均为 map-only 或君主表补列）
  错了  C-E1 351年后赵亡于刘显 / C-E2 557年 intro 月份顺序 / C-E3 突厥 581-583 衔接 /
        C-E4 陈 polygon 缺鄂东 / C-E5 前凉基底 / C-E6 成汉基底 / C-E7 吐谷浑 stale 注记
  口径  P6 短暂僭位者一律列入君主表（兰汗、慕容详、慕容麟、靳准、萧正德 + 萧栋、萧渊明）
        P7 萧庄—王琳梁余部 map-only 条目 557-560（梁（萧庄），据郢/湘）

用法：python3 fix_patch_C.py   （按脚本所在目录解析数据文件；
      测试时把本脚本 + polytools.py + bigfix_lib.py + 数据文件拷到沙箱目录再跑）
"""
import gc
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import polytools as pt
import bigfix_lib as B
from shapely.geometry import shape, mapping, Point
from shapely import make_valid
from shapely.ops import unary_union

EVENTS_P = os.path.join(BASE, "full_events_verified.json")
RULERS_P = os.path.join(BASE, "full_rulers.json")
MERGED_P = os.path.join(BASE, "merged_states.json")
ALLST_P = os.path.join(BASE, "dataset", "all_states.json")
TM_P = os.path.join(BASE, "dataset", "territory_map.json")
POLY_P = os.path.join(BASE, "dataset", "state_polygons.json")
PERIOD04_P = os.path.join(BASE, "dataset", "period_04_three_kingdoms.json")

MAP_ONLY_NOTE = "只地图标注，不进时间轴、不介绍、无君主表（2026-12-01 C组修复新增地图-only条目）。"
NEW_RULING = "新增地图-only条目（2026-12-01 C组修复）。"
NEW_SRC = "新增条目（2026-12-01 C组修复）"


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def dump_indent1(obj, p):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def dump_compact(obj, p):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def find_merged(states, name, start=None):
    cands = [s for s in states if s["name"] == name
             and (start is None or s["start"] == start)]
    assert len(cands) == 1, "merged %s start=%s: found %d" % (name, start, len(cands))
    return cands[0]


def find_allst(states, name, start=None):
    cands = [s for s in states if s["name"] == name
             and (start is None or s["start"] == start)]
    assert len(cands) == 1, "all_states %s start=%s: found %d" % (name, start, len(cands))
    return cands[0]


def poly_total_by_regex():
    with open(POLY_P, encoding="utf-8") as f:
        head = f.read(200)
    m = re.search(r'"total":\s*(\d+)', head)
    assert m, "polygons total field not found"
    return int(m.group(1))


# =====================================================================
# 0. 基线校验（全部通过才开始写文件）
# =====================================================================
def check_baseline():
    print("[baseline] checking ...", flush=True)
    events = load_json(EVENTS_P)
    rulers = load_json(RULERS_P)["rulers"]
    merged = load_json(MERGED_P)
    allst = load_json(ALLST_P)
    tm = load_json(TM_P)

    assert len(events["key_years"]) == 73, len(events["key_years"])
    assert events["scope"]["events"] == 113
    seg351 = next(k for k in events["key_years"] if k["year"] == 351)
    assert seg351["intro"] == "351年冉魏灭后赵，苻健建立前秦", seg351["intro"]
    assert seg351["events"][0] == {"type": "fall", "state": "后赵", "actor": "冉魏"}
    seg557 = next(k for k in events["key_years"] if k["year"] == 557)
    assert seg557["intro"] == "557年陈霸先代梁建立陈朝，宇文觉建立北周", seg557["intro"]

    assert len(rulers["梁"]["rulers"]) == 4
    assert "萧栋551、萧渊明555等短暂僭位者" in rulers["梁"]["source"]
    assert len(rulers["后燕"]["rulers"]) == 4
    assert "兰汗/慕容详/慕容麟为短暂篡位者不列" in rulers["后燕"]["source"]
    assert len(rulers["前赵"]["rulers"]) == 6
    assert sum(len(v["rulers"]) for v in rulers.values()) == 626

    mstates = merged["states"]
    assert len(mstates) == 449, len(mstates)
    assert merged["counts"]["total"] == 449
    assert merged["counts"]["map_only_in_range"] == 376
    assert allst["total"] == 470 and len(allst["states"]) == 470
    assert tm["total"] == 469 and len(tm["states"]) == 469
    assert poly_total_by_regex() == 472
    with open(POLY_P, "rb") as f:
        assert f.read(32).startswith(b'{"total":')
        f.seek(-2, 2)
        assert f.read(2) == b"]}"
    per = load_json(PERIOD04_P)
    assert per["period"] == "三国、两晋、十六国、南北朝"
    assert len(per["states"]) == 44, len(per["states"])

    for nm in ("高昌国", "武都国", "武兴国", "阴平国", "邓至国", "梁（萧庄）"):
        assert not any(s["name"] == nm for s in mstates), nm
        assert not any(s["name"] == nm for s in allst["states"]), nm
        assert not any(s["name"] == nm for s in tm["states"]), nm
        assert not any(s["name"] == nm for s in per["states"]), nm

    hz = find_merged(mstates, "后赵")
    assert "石祗余部351年被灭" in hz["notes"][0], hz["notes"][0]
    tj = find_merged(mstates, "突厥")
    assert tj["end"] == 581 and tj["intervals"] == [[552, 581]]
    assert "581年分裂为东、西突厥" in tj["notes"][0]
    assert tj["polygons"]["use"][0]["source_key"] == ["突厥", 552, 581]
    ch = find_merged(mstates, "陈")
    assert "湖北" not in ch["territory"] and "湖北省" not in ch["territory_provinces"]
    assert ch["polygons"]["use"][0]["changes_used"] == [573, 577, 578]
    tjtm = B.tm_entry(tm, "吐谷浑", 329)
    assert "371 年为前秦所灭，405 年复国" in tjtm["note"], tjtm["note"]
    print("[baseline] OK: events 73/113, rulers 626, merged 449, all_states 470, tm 469, polygons total 472, period_04 44", flush=True)
    return events, rulers, merged, allst, tm


# =====================================================================
# 1. full_events_verified.json — C-E1 / C-E2
# =====================================================================
def fix_events(events):
    seg351 = next(k for k in events["key_years"] if k["year"] == 351)
    seg351["intro"] = "351年刘显杀石祗，后赵灭亡，苻健建立前秦"
    seg351["events"][0]["actor"] = "刘显"
    seg351["notes"] = ("351年四月，后赵部将刘显杀石祗（后赵末帝）及其丞相、太宰，传首邺城，"
                       "后赵亡；刘显随后降于冉闵。介绍绝不能写成“前秦灭后赵”或“冉魏灭后赵”"
                       "（冉魏未攻灭后赵）。出处：《资治通鉴》卷九十九·晋纪二十·永和七年（351）四月条。")
    seg351["ruler_panel_note"] = ("灭后赵的是后赵部将刘显的叛杀（刘显随后降冉闵），不是前秦、不是冉魏的攻灭；"
                                  "前秦同年建立是平行事件。君主表按RULES §6同年建国+灭国用新国家（前秦）的表。"
                                  "高亮含地图-only的冉魏（只写名字、不涂色）。")
    seg557 = next(k for k in events["key_years"] if k["year"] == 557)
    seg557["intro"] = "557年宇文觉建立北周，陈霸先代梁建立陈朝"
    seg557["notes"] = (seg557["notes"] + "宇文觉正月即天王位在前，陈霸先十月称帝在后"
                       "（《周书·孝闵帝纪》《陈书·武帝纪》《资治通鉴》卷一百六十七）。"
                       "【C组修复2026-12-01】")
    print("[E1] 351 intro/actor/notes/ruler_panel_note 已改（后赵亡于刘显）", flush=True)
    print("[E2] 557 intro 已改（宇文觉正月在前，陈霸先十月在后）", flush=True)


# =====================================================================
# 2. full_rulers.json — C-L6 / C-L7 / P6
# =====================================================================
def fix_rulers(rulers):
    liang = rulers["梁"]
    assert [r["name"] for r in liang["rulers"]] == ["萧衍", "萧纲", "萧绎", "萧方智"]
    liang["rulers"] = [
        {"name": "萧衍", "reign": "502-549", "title": "武帝"},
        {"name": "萧正德", "reign": "549", "title": "临贺王"},
        {"name": "萧纲", "reign": "549-551", "title": "简文帝"},
        {"name": "萧栋", "reign": "551", "title": "豫章王"},
        {"name": "萧绎", "reign": "552-555", "title": "元帝"},
        {"name": "萧渊明", "reign": "555", "title": "闵帝"},
        {"name": "萧方智", "reign": "555-557", "title": "敬帝"},
    ]
    liang["source"] = ("维基百科南北朝君主列表（2026-11-29核验）：萧衍502-549、萧纲549-551、"
                       "萧绎552-555（552年称帝，554年被俘、555年被杀，按登基/驾崩年记552-555）、萧方智555-557。"
                       "短暂僭位者按2026-12-01用户定口径（P6：一律列入并注记僭位）补列："
                       "萧正德549年十一月侯景立为帝，改元正平，台城陷后被废为大司马，僭位约一月"
                       "（《梁书》《南史·侯景传》《资治通鉴》卷一百六十四）；"
                       "萧栋551年侯景废杀萧纲后立为帝，改元天正，同年被侯景废黜自立，僭位不足一年"
                       "（《通鉴纪事本末》卷二十四《梁氏乱亡》）；"
                       "萧渊明555年五月王僧辩迎立于建康，改元天成，九月陈霸先废之，在位约四个月，"
                       "即位前为贞阳侯（《通鉴纪事本末》卷二十四）。西梁萧詧一系（附庸）仍不列。")
    print("[L6/L7/P6] 梁表 4人→7人（+萧正德549、萧栋551、萧渊明555）", flush=True)

    houyan = rulers["后燕"]
    assert [r["name"] for r in houyan["rulers"]] == ["慕容垂", "慕容宝", "慕容盛", "慕容熙"]
    houyan["rulers"] = [
        {"name": "慕容垂", "reign": "384-396", "title": "成武帝"},
        {"name": "慕容宝", "reign": "396-398", "title": "惠愍帝"},
        {"name": "慕容详", "reign": "397", "title": ""},
        {"name": "慕容麟", "reign": "397", "title": "赵王"},
        {"name": "兰汗", "reign": "398", "title": "昌黎王"},
        {"name": "慕容盛", "reign": "398-401", "title": "昭武帝"},
        {"name": "慕容熙", "reign": "401-407", "title": "昭文帝"},
    ]
    houyan["source"] = ("维基百科后燕、后燕君主列表（已核验，见 trial_rulers.json）；"
                        "慕容垂384-396、慕容宝396-398、慕容盛398-401、慕容熙401-407；"
                        "慕容云407-409不列（数据集后燕止于407）。"
                        "短暂僭位者按2026-12-01用户定口径（P6：一律列入并注记僭位）补列："
                        "慕容详397年五月在中山僭位称帝，七月为慕容麟所杀，僭位约两月；"
                        "慕容麟397年七月杀慕容详自立为帝，十月败于北魏，僭位约三月；"
                        "兰汗398年五月杀慕容宝，自称大都督、大将军、大单于、昌黎王，改元青龙，"
                        "八月为慕容盛所杀，僭位约三月"
                        "（《资治通鉴》卷一百九、一百一十；《晋书·安帝纪》）。"
                        "慕容详无封号/谥号可考，title 留空；慕容麟即位前为赵王，兰汗自称昌黎王。")
    print("[P6] 后燕表 4人→7人（+慕容详397、慕容麟397、兰汗398）", flush=True)

    qianzhao = rulers["前赵"]
    assert [r["name"] for r in qianzhao["rulers"]] == ["刘渊", "刘和", "刘聪", "刘粲", "刘曜", "刘熙"]
    qianzhao["rulers"] = [
        {"name": "刘渊", "reign": "304-310", "title": "光文帝"},
        {"name": "刘和", "reign": "310", "title": ""},
        {"name": "刘聪", "reign": "310-318", "title": "昭武帝"},
        {"name": "刘粲", "reign": "318", "title": "隐帝"},
        {"name": "靳准", "reign": "318", "title": "汉天王"},
        {"name": "刘曜", "reign": "318-329", "title": ""},
        {"name": "刘熙", "reign": "329", "title": ""},
    ]
    qianzhao["source"] = ("维基百科汉赵（已核验，见 trial_rulers.json）；"
                         "刘曜318–329（光初年号止于328年十二月，刘曜死于329年）。"
                         "短暂僭位者按2026-12-01用户定口径（P6：一律列入并注记僭位）补列："
                         "靳准318年八月杀刘粲，自称大将军、汉天王，十二月被杀，僭位约四个月"
                         "（《资治通鉴》卷九十；《晋书·刘粲载记》）。")
    print("[P6] 前赵表 6人→7人（+靳准318）", flush=True)


# =====================================================================
# 3. merged_states.json — C-E1 notes / C-E3 / C-E4 / C-E5 / C-E6 / 新条目
# =====================================================================
# 新条目定义（merged 行与 all_states 行共用；tm/polygons 行另见 §4/§5）
NEW_STATES = [
    dict(name="邓至国", start=430, end=554, founder="像舒治",
         capital="邓至城（今四川九寨沟县西）",
         territory="白水江及岷江上游，今甘肃文县至四川松潘一带",
         territory_provinces=["甘肃省", "四川省"], region="西北",
         notes=("白水羌首领像舒治自称王，都邓至城，传十一世至像檐桁，554年失国奔西魏。"
                "起年为约数：像舒治自称王的年份世系表系于430年（庚午），早期世系有约数"
                "（像屈耽在位约424–453年与像舒治430年有重叠）。"
                "出处：《周书》卷四十九·邓至传《魏书》卷一百零一·邓至传。"),
         tm_units=["文县", "九寨沟县", "松潘县"], tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】像舒治，都城 邓至城（今四川九寨沟县西）；"
                  "来源 《周书》卷四十九·邓至传《魏书》卷一百零一·邓至传；"
                  "疆域 白水江及岷江上游，今甘肃文县至四川松潘一带。起年430年为约数。")),
    dict(name="武都国", start=443, end=477, founder="杨文德",
         capital="葭芦（今甘肃陇南市武都区）",
         territory="武都及周边，今甘肃陇南市一带",
         territory_provinces=["甘肃省"], region="西北",
         notes=("仇池杨氏续存政权。443年北魏灭后仇池后，杨文德同年在葭芦重建武都国，"
                "传至477年为北魏所灭。起年443/448两说并存（英文维基信息框作448），"
                "本表取君主表443年（《魏书·氐传》系）。出处：《魏书·氐传》。"),
         tm_units=["陇南市"], tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】杨文德，都城 葭芦（今甘肃陇南市武都区）；"
                  "来源 《魏书·氐传》；疆域 武都及周边，今甘肃陇南市一带。")),
    dict(name="高昌国", start=460, end=640, founder="阚伯周",
         capital="高昌（今新疆吐鲁番市高昌区）",
         territory="吐鲁番盆地，今新疆吐鲁番市一带",
         territory_provinces=["新疆维吾尔自治区"], region="西北",
         notes=("吐鲁番盆地的汉人地方政权，历阚氏、张氏、马氏、麴氏四朝。"
                "460年柔然立阚伯周为高昌王，高昌国成立；640年唐遣侯君集灭高昌，置西州。"
                "起年口径：本表取460年（柔然立阚伯周，通行口径）；此前阚爽441年自立高昌太守、"
                "沮渠无讳440年据高昌亦有建国之实，起年440/441年说亦有据。"
                "出处：《魏书·高昌传》《周书》《新唐书·高昌传》《资治通鉴》卷一九六。"),
         tm_units=["吐鲁番市"], tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】阚伯周，都城 高昌（今新疆吐鲁番市高昌区）；"
                  "来源 《魏书·高昌传》《周书》《新唐书·高昌传》；"
                  "疆域 吐鲁番盆地，今新疆吐鲁番市一带。")),
    dict(name="武兴国", start=478, end=553, founder="杨文弘",
         capital="武兴（今陕西略阳）",
         territory="略阳、武都一带，今陕西汉中市西部、甘肃陇南市东部",
         territory_provinces=["陕西省", "甘肃省"], region="西北",
         notes=("仇池杨氏续存政权。478年杨文弘在武兴建立武兴国；506年一度国亡，"
                "529年杨绍先重建，553年再为西魏所灭。本表取单区间478–553，"
                "506–529中断见此注（两次亡国）。出处：《魏书·氐传》《水经注疏》。"),
         tm_units=["略阳县", "宁强县", "武都区", "文县", "康县"], tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】杨文弘，都城 武兴（今陕西略阳）；"
                  "来源 《魏书·氐传》《水经注疏》；"
                  "疆域 略阳、武都一带，今陕西汉中市西部、甘肃陇南市东部。")),
    dict(name="阴平国", start=553, end=580, founder="杨广香",
         capital="阴平（今甘肃文县）",
         territory="阴平一带，今甘肃文县及四川青川、平武一带",
         territory_provinces=["甘肃省", "四川省"], region="西北",
         notes=("仇池杨氏最后一支续存政权。553年杨广香以阴平为据点自立为阴平王，"
                "580年为北周所灭。出处：《魏书·氐传》《北史·氐传》。"),
         tm_units=["文县", "青川县", "平武县"], tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】杨广香，都城 阴平（今甘肃文县）；"
                  "来源 《魏书·氐传》《北史·氐传》；"
                  "疆域 阴平一带，今甘肃文县及四川青川、平武一带。")),
    dict(name="梁（萧庄）", start=557, end=560, founder="萧庄（王琳拥立）",
         capital="郢州夏口城（今湖北武汉市武昌区）",
         territory="郢州、湘州，今湖北东部、湖南大部",
         territory_provinces=["湖北省", "湖南省"], region="东南",
         notes=("梁朝余部政权。557年王琳立萧庄为梁帝于郢州（年号永平），"
                "据郢州、湘州与陈、北周对峙，560年败亡（王琳奔北齐，萧庄奔北齐）。"
                "此政权解释陈557–559年郢州空白：当时鄂东属王琳而非陈；560年后郢州属陈。"
                "出处：《梁书》《南史·王琳传》《资治通鉴》卷一百六十七至一百六十八。"),
         tm_units=["武昌区", "鄂城区", "华容区", "梁子湖区", "黄石港区", "西塞山区",
                   "下陆区", "铁山区", "阳新县", "大冶市", "咸安区", "嘉鱼县", "通城县",
                   "崇阳县", "通山县", "赤壁市", "黄州区", "团风县", "浠水县", "蕲春县",
                   "武穴市", "黄梅县",
                   "长沙市", "株洲市", "湘潭市", "衡阳市", "邵阳市", "岳阳市",
                   "常德市", "益阳市", "郴州市", "永州市", "怀化市", "娄底市"],
         tm_kind="counties",
         tm_note=("【C组修复2026-12-01 新增】萧庄（王琳拥立），都城 郢州夏口城"
                  "（今湖北武汉市武昌区）；来源 《梁书》《南史·王琳传》"
                  "《资治通鉴》卷一百六十七至一百六十八；"
                  "疆域 郢州、湘州，今湖北东部、湖南大部。")),
]

# 新条目几何规格（县级，见 §5；与 tm_units 对应）
EDONG = ["武昌区", "鄂城区", "华容区", "梁子湖区", "黄石港区", "西塞山区",
         "下陆区", "铁山区", "阳新县", "大冶市", "咸安区", "嘉鱼县", "通城县",
         "崇阳县", "通山县", "赤壁市", "黄州区", "团风县", "浠水县", "蕲春县",
         "武穴市", "黄梅县"]
HUNAN_PREFS = ["4301", "4302", "4303", "4304", "4305", "4306",
               "4307", "4309", "4310", "4311", "4312", "4313"]
# EDONG 各县所在的地级文件（6 位地级 adcode）：武汉 420100、鄂州 420700、
# 黄石 420200、咸宁 421200、黄冈 421100。仅用于精益几何加载。
EDONG_PREF = {"武昌区": "420100", "鄂城区": "420700", "华容区": "420700",
              "梁子湖区": "420700", "黄石港区": "420200", "西塞山区": "420200",
              "下陆区": "420200", "铁山区": "420200", "阳新县": "420200",
              "大冶市": "420200", "咸安区": "421200", "嘉鱼县": "421200",
              "通城县": "421200", "崇阳县": "421200", "通山县": "421200",
              "赤壁市": "421200", "黄州区": "421100", "团风县": "421100",
              "浠水县": "421100", "蕲春县": "421100", "武穴市": "421100",
              "黄梅县": "421100"}
GEOM_SPECS = {
    "邓至国": [("文县", "621200"), ("九寨沟县", "513200"), ("松潘县", "513200")],
    "武都国": [("PREF:6212",)],
    "高昌国": [("PREF:6504",)],
    "武兴国": [("略阳县", "610700"), ("宁强县", "610700"), ("武都区", "621200"),
            ("文县", "621200"), ("康县", "621200")],
    "阴平国": [("文县", "621200"), ("青川县", "510800"), ("平武县", "510700")],
    "梁（萧庄）": [(c, EDONG_PREF[c]) for c in EDONG]
                 + [("PREF:%s" % p,) for p in HUNAN_PREFS],
}


def fix_merged(merged, tm):
    mstates = merged["states"]
    # ---- C-E1：后赵 notes ----
    hz = find_merged(mstates, "后赵")
    old = "石祗余部351年被灭，后赵亡。"
    assert old in hz["notes"][0]
    hz["notes"][0] = hz["notes"][0].replace(
        old, "351年石祗被部将刘显所杀，后赵亡（刘显传首邺城并降于冉闵）。")
    print("[E1] merged 后赵 notes 已改（石祗被刘显所杀）", flush=True)
    # ---- C-E3：突厥 581→583 ----
    tj = find_merged(mstates, "突厥")
    tj["end"] = 583
    tj["intervals"] = [[552, 583]]
    assert "581年分裂为东、西突厥" in tj["notes"][0]
    tj["notes"][0] = tj["notes"][0].replace(
        "581年分裂为东、西突厥。",
        "583年正式分裂为东、西突厥（581年佗钵可汗死后沙钵略即位仍为突厥共主，"
        "至583年达头与沙钵略矛盾激化方正式分裂）。")
    tj["notes"][0] += "【C组修复2026-12-01】终年581→583，衔接东/西突厥起年583年（此前581–583两年无条目）。"
    u = tj["polygons"]["use"][0]
    assert u["source_key"] == ["突厥", 552, 581] and u["applies_to"] == [552, 581]
    u["source_key"] = ["突厥", 552, 583]
    u["applies_to"] = [552, 583]
    print("[E3] merged 突厥 end/intervals/use 581→583", flush=True)
    # ---- C-E4：陈 territory / territory_provinces / notes / source_rows / changes_used ----
    ch = find_merged(mstates, "陈")
    ch["territory"] = ("长江以南，今江苏、浙江、福建、江西、湖南、湖北、广东、广西"
                       "及安徽南部一带（湖北郢州560年克王琳而得）")
    assert ch["territory_provinces"] == ["江苏省", "浙江省", "福建省", "江西省", "湖南省",
                                         "广东省", "广西壮族自治区", "安徽省"]
    ch["territory_provinces"] = ["江苏省", "浙江省", "福建省", "江西省", "湖南省",
                                 "湖北省", "广东省", "广西壮族自治区", "安徽省"]
    ch["notes"].append("【C组修复2026-12-01】560年克王琳得郢州（鄂东：武昌/鄂州/黄石/咸宁/"
                       "黄冈南部），此前557–559年郢州属王琳—萧庄梁余部，不属陈；"
                       "郢州治夏口城（今武汉武昌区），辖江夏、上隽、武昌、西阳四郡。"
                       "出处：《陈书·地理志》。")
    sr = ch["territory_map"]["source_rows"][0]
    sr["note"] = (sr["note"] + "560年克王琳得郢州（鄂东），见territory_map 560年变化；"
                  "557–559年郢州属王琳—萧庄梁余部。【C组修复2026-12-01】")
    ch["polygons"]["use"][0]["changes_used"] = [560, 573, 577, 578]
    print("[E4] merged 陈 territory/省份/notes/changes_used 已改（+湖北省、560变化）", flush=True)
    # ---- C-E5：前凉 notes + source_rows（几何见 §5，只换基底） ----
    ql = find_merged(mstates, "前凉")
    ql["notes"].append("【C组修复2026-12-01】基底（301–323年）修正：原基底为甘肃全省加宁夏，"
                       "陇右（金城/陇西/天水）当时属晋之秦州；现缩为河西走廊"
                       "（武威/金昌/张掖/酒泉/嘉峪关）+西平郡（乐都/平安/互助/湟中/大通）"
                       "+西海郡（海晏），即《晋书·地理志》凉州辖郡。324年变化已含陇右，不动"
                       "（其V22 overlap剜除亦保留）。出处：《晋书·张轨传》"
                       "《晋书·地理志·秦州/凉州》）。")
    sr = ql["territory_map"]["source_rows"][0]
    sr["kind"] = "mixed"
    sr["units"] = ["武威市", "金昌市", "张掖市", "酒泉市", "嘉峪关市",
                   "乐都区", "平安区", "互助土族自治县", "湟中区",
                   "大通回族土族自治县", "海晏县"]
    sr["note"] = ("301–323年基底=河西走廊（武威/金昌/张掖/酒泉/嘉峪关）+西平郡"
                  "（乐都/平安/互助/湟中/大通）+西海郡（海晏）；陇右（金城/陇西/天水）"
                  "当时属晋之秦州，324年变化再加陇右。青海东部只取湟水流域诸县；"
                  "新疆大部极盛时为羁縻/都护性质，省级近似。【C组修复2026-12-01】")
    print("[E5] merged 前凉 notes/source_rows 已改（基底缩为河西走廊+西平/西海）", flush=True)
    # ---- C-E6：成汉 notes + source_rows（几何见 §5，减法去川西高原） ----
    chh = find_merged(mstates, "成汉")
    chh["notes"].append("【C组修复2026-12-01】基底（304–313年）修正：原基底为四川+重庆全境，"
                        "川西高原（阿坝/甘孜）为羌地、从未属成汉，汉中当时属晋；"
                        "修正后基底=成都平原及巴蜀盆地（去川西高原、凉山、攀枝花，去汉中）。"
                        "314年变化=基底+汉中；334年变化=314年版+宁州（云南，含越嶲即凉山一带），"
                        "川西高原阿坝/甘孜仍除外。出处：《晋书·李特载记》"
                        "《华阳国志·蜀志》《资治通鉴》卷八十九。")
    sr = chh["territory_map"]["source_rows"][0]
    sr["kind"] = "mixed"
    sr["units"] = ["成都市", "自贡市", "泸州市", "德阳市", "绵阳市", "广元市",
                   "遂宁市", "内江市", "乐山市", "南充市", "眉山市", "宜宾市",
                   "广安市", "达州市", "雅安市", "巴中市", "资阳市", "重庆市"]
    sr["note"] = ("304–313年基底=成都平原及巴蜀盆地（去川西高原阿坝/甘孜、凉山/攀枝花，"
                  "去汉中）；314年变化加汉中，334年变化加宁州（云南）。"
                  "【C组修复2026-12-01】")
    print("[E6] merged 成汉 notes/source_rows 已改（基底缩为巴蜀盆地）", flush=True)
    # ---- C-L1–L5 / P7：新增 6 个 map-only 行 ----
    for e in NEW_STATES:
        tm_row = B.tm_entry(tm, e["name"], e["start"])
        merged_row = {
            "merged_key": e["name"], "name": e["name"],
            "start": e["start"], "end": e["end"],
            "intervals": [[e["start"], e["end"]]],
            "kind": "map-only", "in_video_range": True,
            "founder": e["founder"], "capital": e["capital"],
            "territory": e["territory"],
            "territory_provinces": e["territory_provinces"],
            "region": e["region"],
            "sources": [{"name": e["name"], "start": e["start"], "end": e["end"],
                         "period_file": NEW_SRC}],
            "notes": [e["notes"], MAP_ONLY_NOTE],
            "ruling": NEW_RULING,
            "territory_map": {
                "coverage": "full",
                "coverage_note": "新增映射行，覆盖全部年份。",
                "source_rows": [{"name": tm_row["name"], "start": e["start"],
                                "source_entry_end": e["end"], "kind": tm_row["kind"],
                                "units": tm_row["units"], "note": tm_row["note"]}],
            },
            "polygons": {
                "combine": "single entry: base as-is (no changes).",
                "use": [{"source_key": [e["name"], e["start"], e["end"]],
                         "applies_to": [e["start"], e["end"]],
                         "role": "base as-is", "changes_used": [],
                         "changes_ignored": []}],
                "notes": [],
            },
        }
        mstates.append(merged_row)
        print("[NEW] merged +%s %d-%d" % (e["name"], e["start"], e["end"]), flush=True)
    # ---- counts ----
    merged["counts"] = {"total": 455, "in_video_range_-2600_1912": 438,
                        "important_in_range": 56, "map_only_in_range": 382,
                        "out_of_range_after_1912": 17}
    merged["counts_reconciliation"] = merged.get("counts_reconciliation", "") + \
        "2026-12-01 C组修复：+ 高昌国、武都国、武兴国、阴平国、邓至国、梁（萧庄）" \
        "6个地图-only条目 = 455行；视频范围内438行 = 56重要 + 382地图-only；范围外17行不变。"


def fix_allst(allst):
    astates = allst["states"]
    hz = find_allst(astates, "后赵")
    assert "石祗余部351年被灭" in hz["notes"]
    hz["notes"] = hz["notes"].replace(
        "石祗余部351年被灭，后赵亡。",
        "351年石祗被部将刘显所杀，后赵亡（刘显传首邺城并降于冉闵）。")
    print("[E1] all_states 后赵 notes 已改", flush=True)
    tj = find_allst(astates, "突厥")
    assert tj["end"] == 581 and "581年分裂为东、西突厥" in tj["notes"]
    tj["end"] = 583
    tj["notes"] = tj["notes"].replace(
        "581年分裂为东、西突厥。",
        "583年正式分裂为东、西突厥（581年佗钵可汗死后沙钵略即位仍为突厥共主，"
        "至583年达头与沙钵略矛盾激化方正式分裂）。")
    print("[E3] all_states 突厥 end/notes 581→583", flush=True)
    ch = find_allst(astates, "陈")
    ch["territory"] = ("长江以南，今江苏、浙江、福建、江西、湖南、湖北、广东、广西"
                       "及安徽南部一带（湖北郢州560年克王琳而得）")
    assert ch["territory_provinces"] == ["江苏省", "浙江省", "福建省", "江西省", "湖南省",
                                         "广东省", "广西壮族自治区", "安徽省"]
    ch["territory_provinces"] = ["江苏省", "浙江省", "福建省", "江西省", "湖南省",
                                 "湖北省", "广东省", "广西壮族自治区", "安徽省"]
    ch["notes"] += ("【C组修复2026-12-01】560年克王琳得郢州（鄂东），"
                    "此前557–559年郢州属王琳—萧庄梁余部，不属陈。")
    print("[E4] all_states 陈 territory/省份/notes 已改（+湖北省）", flush=True)
    ql = find_allst(astates, "前凉")
    ql["notes"] += ("【C组修复2026-12-01】基底（301–323年）修正为河西走廊+西平/西海二郡；"
                    "陇右当时属晋之秦州，324年变化再加陇右。")
    chh = find_allst(astates, "成汉")
    chh["notes"] += ("【C组修复2026-12-01】基底（304–313年）修正为成都平原及巴蜀盆地"
                     "（去川西高原、凉山、攀枝花，去汉中）；314年变化加汉中，"
                     "334年变化加宁州（云南）。")
    print("[E5/E6] all_states 前凉/成汉 notes 已改", flush=True)
    for e in NEW_STATES:
        astates.append({
            "name": e["name"], "start": e["start"], "end": e["end"],
            "founder": e["founder"], "capital": e["capital"],
            "territory": e["territory"],
            "territory_provinces": e["territory_provinces"],
            "region": e["region"],
            "notes": e["notes"] + "只地图标注，不进时间轴、不介绍、无君主表。",
        })
        print("[NEW] all_states +%s %d-%d" % (e["name"], e["start"], e["end"]), flush=True)
    allst["total"] = 476


# =====================================================================
# 3b. dataset/period_04_three_kingdoms.json — 三处镜像同步（总指挥 2026-12-01 补充）
#     须在 fix_allst 之后运行：直接复制改后 all_states 行的 9 个字段，保证
#     与 all_states 逐字一致（check_consistency §5 按 (name,start,end) + notes 比对）。
#     只动本补丁改过/新增的 11 行；其余 5 处既有 notes 差异（前赵/后燕/后秦/
#     西魏/北周，大修批措辞细化）不在 C 组范围，不动。
# =====================================================================
PERIOD_FIELDS = ("name", "start", "end", "founder", "capital", "territory",
                 "territory_provinces", "region", "notes")


def fix_period(allst):
    per = load_json(PERIOD04_P)
    rows = per["states"]
    assert per["period"] == "三国、两晋、十六国、南北朝"
    assert len(rows) == 44, len(rows)
    amap = {(s["name"], s["start"], s["end"]): s for s in allst["states"]}
    # ---- 5 个改字段的国家 + 吐谷浑 E7：(旧 key) -> (新 key)，9 字段全量复制 ----
    edited = [(("后赵", 319, 351), ("后赵", 319, 351)),
              (("突厥", 552, 581), ("突厥", 552, 583)),
              (("陈", 557, 589), ("陈", 557, 589)),
              (("前凉", 301, 376), ("前凉", 301, 376)),
              (("成汉", 304, 347), ("成汉", 304, 347)),
              (("吐谷浑", 329, 589), ("吐谷浑", 329, 589))]
    for old_key, new_key in edited:
        row = next((r for r in rows
                    if (r["name"], r["start"], r["end"]) == old_key), None)
        assert row is not None, old_key
        src = amap[new_key]
        for f in PERIOD_FIELDS:
            row[f] = list(src[f]) if f == "territory_provinces" else src[f]
        print("[period] %s %d-%d 已同步（9字段 = all_states）"
              % (row["name"], row["start"], row["end"]), flush=True)
    # ---- 6 个新国家：按起年插入（插在最后一个 start <= 新 start 的行之后） ----
    for e in NEW_STATES:
        src = amap[(e["name"], e["start"], e["end"])]
        row = {f: (list(src[f]) if f == "territory_provinces" else src[f])
               for f in PERIOD_FIELDS}
        pos = 0
        for i, r in enumerate(rows):
            if r["start"] <= e["start"]:
                pos = i + 1
        rows.insert(pos, row)
        print("[NEW] period +%s %d-%d" % (e["name"], e["start"], e["end"]), flush=True)
    assert len(rows) == 50, len(rows)
    return per


# =====================================================================
# 4. dataset/territory_map.json — 新行 / C-E4 / C-E5 / C-E6 / C-E7
#    （须在 fix_merged 之前运行：fix_merged 用 B.tm_entry 读新行）
# =====================================================================
BASIN_CITIES = ["成都市", "自贡市", "泸州市", "德阳市", "绵阳市", "广元市",
                "遂宁市", "内江市", "乐山市", "南充市", "眉山市", "宜宾市",
                "广安市", "达州市", "雅安市", "巴中市", "资阳市", "重庆市"]
CHEN_BASE_PROVS = ["江苏省", "浙江省", "福建省", "江西省", "湖南省",
                   "广东省", "广西壮族自治区", "安徽省"]


def fix_tm(tm):
    rows = tm["states"]
    # NOTE: TM rows are NOT strictly sorted by start: 2 legacy inversions exist
    # (东突厥 583 before 突厥 552; 辽 916 before 闽 909 — both from the 2026-12-01
    # bigfix, which changed row starts in place). So no bisect: insert each new
    # row right after the last row whose start <= the new start (linear scan).
    for e in NEW_STATES:
        row = {"name": e["name"], "start": e["start"], "kind": e["tm_kind"],
               "units": list(e["tm_units"]), "note": e["tm_note"]}
        pos = 0
        for i, r in enumerate(rows):
            if r["start"] <= e["start"]:
                pos = i + 1
        rows.insert(pos, row)
        print("[NEW] TM +%s %d kind=%s units=%d"
              % (e["name"], e["start"], e["tm_kind"], len(e["tm_units"])), flush=True)
    tm["total"] = len(rows)
    assert tm["total"] == 475, tm["total"]
    # ---- C-E4：陈行：kind→mixed，加 560 变化 ----
    ch = B.tm_entry(tm, "陈", 557)
    assert ch["kind"] == "provinces" and "changes" not in ch
    ch["kind"] = "mixed"
    ch["note"] = (ch["note"] + "560年克王琳得郢州（鄂东），见changes；"
                  "557–559年郢州属王琳—萧庄梁余部。【C组修复2026-12-01】")
    B.tm_set_change(ch, 560, CHEN_BASE_PROVS + EDONG,
                    "560年克王琳得郢州（武昌/鄂州/黄石/咸宁/黄冈南部）；"
                    "557–559年郢州属王琳—萧庄梁余部，不属陈。"
                    "另含南京江南主城区（夫子庙此前落在疆域外约5km，基底长江界线简化误差）。")
    print("[E4] TM 陈行 +560变化（郢州）", flush=True)
    # ---- C-E5：前凉行：基底 units 改为河西走廊县市，324 变化不动 ----
    ql = B.tm_entry(tm, "前凉", 301)
    ql["kind"] = "mixed"
    ql["units"] = ["武威市", "金昌市", "张掖市", "酒泉市", "嘉峪关市",
                   "乐都区", "平安区", "互助土族自治县", "湟中区",
                   "大通回族土族自治县", "海晏县"]
    ql["note"] = ("301–323年基底=河西走廊（武威/金昌/张掖/酒泉/嘉峪关）+西平郡"
                  "（乐都/平安/互助/湟中/大通）+西海郡（海晏）；陇右（金城/陇西/天水）"
                  "当时属晋之秦州，324年变化再加陇右。青海东部只取湟水流域诸县；"
                  "新疆大部极盛时为羁縻/都护性质，省级近似。【C组修复2026-12-01】")
    print("[E5] TM 前凉行基底 units 已改；324变化不动", flush=True)
    # ---- C-E6：成汉行：基底 units 改为巴蜀盆地城市，加 314/334 变化 ----
    chh = B.tm_entry(tm, "成汉", 304)
    assert chh["kind"] == "provinces" and "changes" not in chh
    chh["kind"] = "mixed"
    chh["units"] = list(BASIN_CITIES)
    chh["note"] = ("304–313年基底=成都平原及巴蜀盆地（去川西高原阿坝/甘孜、凉山/攀枝花，"
                   "去汉中）；314年变化加汉中，334年变化加宁州（云南）。"
                   "【C组修复2026-12-01】")
    B.tm_set_change(chh, 314, BASIN_CITIES + ["汉中市"],
                    "314年梁州张咸以汉中归成，基底加汉中（《资治通鉴》卷八十九）。")
    B.tm_set_change(chh, 334, BASIN_CITIES + ["汉中市", "云南省", "凉山彝族自治州", "攀枝花市"],
                    "334年成汉取宁州（云南），达于极盛；越嶲（凉山）随宁州入成汉，"
                    "故334年版含凉山/攀枝花；川西高原阿坝/甘孜仍不属成汉。")
    print("[E6] TM 成汉行基底 units 已改 +314/334变化", flush=True)
    # ---- C-E7：吐谷浑 (329..589) 行注记 ----
    th = B.tm_entry(tm, "吐谷浑", 329)
    old = "371 年为前秦所灭，405 年复国，疆域同前，见 changes。"
    assert old in th["note"], th["note"]
    th["note"] = th["note"].replace(
        old, "371年碎奚向前秦称臣，非灭亡；王系连续无断，405年“复国”不存在"
             "（2026-12-01大修批裁定单区间[313,663]）。【C组修复2026-12-01】")
    print("[E7] TM 吐谷浑(329)行注记已改（称臣非灭亡）", flush=True)




# =====================================================================
# 5. dataset/state_polygons.json — 经 polytools（绝不 json.load 整文件）
#    内存说明：本机常有多个修复 agent 并行，200MB polygons 文件的
#    文本读写 + 县级几何加载峰值较高，故每个 polygon 步骤跑在独立子进程
#    （--poly-step），一步一进程、做完即退出；主进程只做小文件。
# =====================================================================
def _pt(lon, lat):
    return Point(lon, lat)


def _contains(geom, lon, lat):
    return geom.contains(_pt(lon, lat))


# ---- crash-safe 的 polygons 写盘（替代 polytools 的直接写盘） ----
# polytools.replace_entry / append_entry 是内存拼接后 open(path, "w") 直接写盘：
# 2026-12-01 沙箱实测：一次 OOM 正好落在截断文件之后、写完之前，目标文件被
# 截成 0 字节（备份完好），随后重试报 "states array not found"。故本补丁的
# polygon 写盘一律：内存拼接 -> 写同目录临时文件 -> fsync -> os.replace。
# 峰值与 polytools 相同（约 2x200MB 字符串），但任何时刻杀死进程，目标文件
# 要么是旧版、要么是新版，永不出现 0 字节/半截文件；残留临时文件由调用方清理。
# find 仍用 polytools.find_entries（只读）。
def _atomic_write_text(path, text):
    import tempfile
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".fixC-", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _cleanup_stale_tmps():
    import glob
    for tmp in glob.glob(os.path.join(os.path.dirname(POLY_P), ".fixC-*")):
        try:
            os.unlink(tmp)
        except OSError:
            pass


def _polygons_intact():
    """便宜的完整性检查（只读头尾，不读整文件）：文件须以 {"total": 开头、
    以 ]} 结尾、大小 > 100MB。损坏时直接报错，不做无意义的查找/替换。"""
    with open(POLY_P, "rb") as f:
        head = f.read(32)
        f.seek(-2, 2)
        tail = f.read(2)
    size = os.path.getsize(POLY_P)
    assert head.startswith(b'{"total":'), head
    assert tail == b"]}", tail
    assert size > 100 * 1024 * 1024, size


def poly_replace(path, hit, new_entry):
    """与 polytools.replace_entry 同义，但原子写盘。"""
    start, end, _ = hit
    text = open(path, encoding="utf-8").read()
    new_text = json.dumps(new_entry, ensure_ascii=False)
    out = text[:start] + new_text + text[end:]
    del text, new_text
    gc.collect()
    _atomic_write_text(path, out)


def poly_append(path, new_entry):
    """与 polytools.append_entry 同义，但原子写盘。文件布局须为
    {"total": N, "states": [...]} 且无尾换行（基线已校验；不符即断言失败）。"""
    text = open(path, encoding="utf-8").read()
    assert text.endswith("]}"), text[-10:]
    m = re.search(r'"total":\s*(\d+)', text[:200])
    assert m, text[:200]
    total = int(m.group(1))
    out = (text[:m.start(1)] + str(total + 1) + text[m.end(1):-2]
           + ", " + json.dumps(new_entry, ensure_ascii=False) + "]}")
    del text
    gc.collect()
    _atomic_write_text(path, out)


# ---- 精益县级几何加载（只读所需地级/省级文件） ----
# bigfix_lib.load_counties() 全量加载 2840 个县的原始 dict（数百 MB），与
# 200MB polygons 文本读写同进程时会 OOM（本机多 agent 并行时尤甚）。
# 本补丁的几何只涉及少数地级，故按文件精益加载：一个文件读完、取完几何
# 即释放原始 dict。spec 形式：
#   ("PREF:6206",)          -> 该地级全部县的并
#   ("CITY:嘉峪关市", "62")  -> 省级文件 prov_620000_full.json 中的市级几何
#   ("乐都区", "630200")     -> 地级文件 pref_630200_full.json 中的指定县
def _lean_items(path):
    d = json.load(open(path, encoding="utf-8"))
    items = d["features"] if isinstance(d, dict) else d
    return items


def _lean_pref(prefix4):
    path = os.path.join(BASE, "counties", "pref_%s00_full.json" % prefix4)
    items = _lean_items(path)
    gs = []
    for ft in items:
        if not isinstance(ft, dict):
            continue
        pr = ft.get("properties")
        if isinstance(pr, dict) and pr.get("level") == "district":
            gs.append(make_valid(shape(ft["geometry"])))
    assert gs, "no districts in " + path
    out = B.clean(unary_union(gs))
    del items, gs
    gc.collect()
    return out


def _lean_named(name, pref6):
    path = os.path.join(BASE, "counties", "pref_%s_full.json" % pref6)
    items = _lean_items(path)
    for ft in items:
        if not isinstance(ft, dict):
            continue
        pr = ft.get("properties")
        if isinstance(pr, dict) and pr.get("level") == "district" \
                and pr.get("name") == name:
            g = make_valid(shape(ft["geometry"]))
            del items
            gc.collect()
            return g
    raise KeyError("district %s not found in %s" % (name, path))


def _lean_city(name, prov2):
    path = os.path.join(BASE, "counties", "prov_%s0000_full.json" % prov2)
    items = _lean_items(path)
    for ft in items:
        if not isinstance(ft, dict):
            continue
        pr = ft.get("properties")
        if isinstance(pr, dict) and pr.get("level") == "city" \
                and pr.get("name") == name:
            g = make_valid(shape(ft["geometry"]))
            del items
            gc.collect()
            return g
    raise KeyError("city %s not found in %s" % (name, path))


def lean_union(specs):
    """与 bigfix_lib.counties_union 同义，但精益加载。"""
    gs = []
    for s in specs:
        if s[0].startswith("PREF:"):
            gs.append(_lean_pref(s[0][5:]))
        elif s[0].startswith("CITY:"):
            gs.append(_lean_city(s[0][5:], s[1]))
        else:
            gs.append(_lean_named(s[0], s[1]))
    out = B.clean(unary_union(gs))
    del gs
    gc.collect()
    return out


def poly_tujue():
    """C-E3：突厥条目 end 581→583（几何不动）。"""
    hits = pt.find_entries(POLY_P, "突厥", 552, 581)
    assert len(hits) == 1, len(hits)
    e = hits[0][2]
    e["end"] = 583
    poly_replace(POLY_P, hits[0], e)
    print("[E3] polygons 突厥条目 end 581→583", flush=True)


def poly_tuyuhun():
    """C-E7：吐谷浑 (329..589) 条目注记（与 TM 行同错；条目本身已废弃不用，不删）。"""
    hits = pt.find_entries(POLY_P, "吐谷浑", 329, 589)
    assert len(hits) == 1, len(hits)
    e = hits[0][2]
    old = "371 年为前秦所灭，405 年复国，疆域同前，见 changes。"
    assert old in e["note"], e["note"]
    e["note"] = e["note"].replace(
        old, "371年碎奚向前秦称臣，非灭亡；王系连续无断，405年“复国”不存在"
             "（2026-12-01大修批裁定单区间[313,663]）。【C组修复2026-12-01】")
    poly_replace(POLY_P, hits[0], e)
    print("[E7] polygons 吐谷浑(329..589)条目注记已改", flush=True)


def poly_qianliang():
    """C-E5：前凉基底 → 河西走廊 + 西平/西海（324 变化不动）。"""
    specs = [("PREF:6206",), ("PREF:6203",), ("PREF:6207",), ("PREF:6209",),
             ("CITY:嘉峪关市", "62"), ("乐都区", "630200"), ("平安区", "630200"),
             ("互助土族自治县", "630200"), ("湟中区", "630100"),
             ("大通回族土族自治县", "630100"), ("海晏县", "632200")]
    new_base = lean_union(specs)
    assert 27.0 < new_base.area < 28.5, new_base.area
    assert _contains(new_base, 102.64, 37.93)   # 武威
    assert _contains(new_base, 94.66, 40.14)    # 敦煌
    assert _contains(new_base, 102.40, 36.49)   # 乐都（西平）
    assert _contains(new_base, 100.88, 36.90)   # 海晏（西海）
    assert not _contains(new_base, 103.82, 36.06)  # 兰州（秦州，不入）
    assert not _contains(new_base, 105.72, 34.58)  # 天水（秦州，不入）
    assert not _contains(new_base, 104.63, 35.00)  # 陇西（秦州，不入）
    hits = pt.find_entries(POLY_P, "前凉", 301, 376)
    assert len(hits) == 1, len(hits)
    e = hits[0][2]
    old_area = make_valid(shape(e["geometry"])).area
    assert 49.0 < old_area < 51.5, old_area
    assert [c["year"] for c in e["changes"]] == [324]
    e["geometry"] = mapping(B.clean(new_base))
    e["note"] = (e["note"] + " 【C组修复2026-12-01】基底修正：301–323年基底原为甘肃全省"
                 "加宁夏，陇右当时属晋之秦州；现缩为河西走廊+西平/西海二郡，"
                 "324年变化已含陇右，不动。")
    poly_replace(POLY_P, hits[0], e)
    print("[E5] polygons 前凉基底 %.2f→新基底（河西走廊+西平/西海）" % old_area, flush=True)


def poly_chenghan():
    """C-E6：成汉基底/314/334 减法去川西高原（保留 V22 剜除）。"""
    plateau_all = lean_union([("PREF:5132",), ("PREF:5133",),
                              ("PREF:5134",), ("PREF:5104",)])
    plateau_west = lean_union([("PREF:5132",), ("PREF:5133",)])
    hits = pt.find_entries(POLY_P, "成汉", 304, 347)
    assert len(hits) == 1, len(hits)
    e = hits[0][2]
    base = make_valid(shape(e["geometry"]))
    ch314 = B.change_geom(e, 314)
    ch334 = B.change_geom(e, 334)
    assert 53.0 < base.area < 54.0, base.area
    assert 55.5 < ch314.area < 56.5, ch314.area
    assert 89.5 < ch334.area < 91.0, ch334.area
    base_new = B.clean(base.difference(plateau_all))
    ch314_new = B.clean(ch314.difference(plateau_all))
    ch334_new = B.clean(ch334.difference(plateau_west))
    assert 23.5 < base_new.area < 27.0, base_new.area
    assert 26.0 < ch314_new.area < 29.5, ch314_new.area
    assert 66.5 < ch334_new.area < 70.0, ch334_new.area
    for g, tag in ((base_new, "base"), (ch314_new, "314"), (ch334_new, "334")):
        assert _contains(g, 104.07, 30.67), tag + " 成都"
        assert _contains(g, 106.55, 29.56), tag + " 重庆"
        assert not _contains(g, 101.70, 31.90), tag + " 阿坝仍在内"
        assert not _contains(g, 101.96, 30.05), tag + " 甘孜仍在内"
    assert not _contains(base_new, 107.03, 33.07), "base 汉中仍在内"
    assert not _contains(base_new, 102.26, 27.88), "base 凉山仍在内"
    assert _contains(ch314_new, 107.03, 33.07), "314 汉中不在内"
    assert _contains(ch334_new, 107.03, 33.07), "334 汉中不在内"
    assert _contains(ch334_new, 102.26, 27.88), "334 凉山不在内（宁州越嶲）"
    B.set_base(e, base_new)
    B.set_change(e, 314, ch314_new)
    B.set_change(e, 334, ch334_new)
    e["note"] = (e["note"] + " 【C组修复2026-12-01】基底修正：304–313年基底原为四川+重庆全境，"
                 "川西高原（阿坝/甘孜）从未属成汉，汉中当时属晋；现缩为成都平原及巴蜀盆地。"
                 "314年变化=基底+汉中；334年变化=314年版+宁州（云南，含越嶲即凉山一带）。")
    poly_replace(POLY_P, hits[0], e)
    print("[E6] polygons 成汉基底/314/334 已缩（去川西高原；334保留凉山/攀枝花）", flush=True)


def poly_chen():
    """C-E4：陈：base（557–559 年几何）只补南京江南主城区，绝不进鄂东
    （那两年鄂东属王琳—萧庄梁余部，由梁（萧庄）条目覆盖）；560/573/577/578
    四个版本并入鄂东 + 南京江南。注意：base 绝不能含鄂东，否则 557–559 年
    的帧会把王琳的地画成陈的地（任务原文明确要求那两年不要补进陈）。"""
    edong = lean_union([(c, EDONG_PREF[c]) for c in EDONG])
    nanjing = lean_union([(c, "320100") for c in
                          ["玄武区", "秦淮区", "建邺区", "鼓楼区",
                           "栖霞区", "雨花台区", "江宁区"]])
    assert 2.2 < edong.area < 2.4, edong.area
    assert 0.15 < nanjing.area < 0.3, nanjing.area
    hits = pt.find_entries(POLY_P, "陈", 557, 589)
    assert len(hits) == 1, len(hits)
    e = hits[0][2]
    base = make_valid(shape(e["geometry"]))
    assert 117.5 < base.area < 119.0, base.area
    vers = {}
    for c in e["changes"]:
        vers[c["year"]] = make_valid(shape(c["geometry"]))
    assert set(vers) == {573, 577, 578}
    # base：557–559 年几何，只补南京江南（首都建康夫子庙此前落在疆域外约 5km）
    base_new = B.clean(unary_union([base, nanjing]))
    assert 0.0 < base_new.area - base.area < 0.5, base_new.area - base.area
    assert _contains(base_new, 118.79, 32.02)      # 夫子庙在内
    assert not _contains(base_new, 114.32, 30.54)  # 武昌不在内（557–559 属王琳）
    assert not _contains(base_new, 113.92, 30.92)  # 孝感不补
    # 560/573/577/578：各旧版 + 鄂东 + 南京江南
    new_vers = {}
    for y, g in vers.items():
        ng = B.clean(unary_union([g, edong, nanjing]))
        assert 2.0 < ng.area - g.area < 2.9, (y, ng.area - g.area)
        assert _contains(ng, 114.32, 30.54)   # 武昌
        assert _contains(ng, 115.04, 30.20)   # 黄石
        assert _contains(ng, 114.32, 29.88)   # 咸宁
        assert _contains(ng, 118.79, 32.02)   # 夫子庙
        assert not _contains(ng, 113.92, 30.92)  # 孝感不补
        new_vers[y] = ng
    v560 = B.clean(unary_union([base_new, edong]))
    assert 2.0 < v560.area - base_new.area < 2.9
    assert _contains(v560, 114.32, 30.54) and _contains(v560, 118.79, 32.02)
    B.set_base(e, base_new)
    B.set_change(e, 560, v560)
    for y in (573, 577, 578):
        B.set_change(e, y, new_vers[y])
    assert [c["year"] for c in e["changes"]] == [560, 573, 577, 578]
    e["note"] = (e["note"] + " 【C组修复2026-12-01】新增560年变化：克王琳得郢州"
                 "（武昌/鄂州/黄石/咸宁/黄冈南部）；base 为 557–559 年几何，不含鄂东"
                 "（那两年鄂东属王琳—萧庄梁余部，由梁（萧庄）条目覆盖），560 年起"
                 "560/573/577/578 年几何均含郢州。base 与各变化另补南京江南主城区"
                 "（夫子庙此前落在疆域外约5km）。")
    poly_replace(POLY_P, hits[0], e)
    print("[E4] polygons 陈 base(557-559,仅南京) + 560/573/577/578(含鄂东+南京)", flush=True)


def _poly_new_one(name):
    """C-L1–L5 / P7：新增 1 个 polygon 条目（一步一进程：每 append 都是
    一次 200MB 读+写，与其他步骤同进程会累积内存直至 OOM）。"""
    e = next(x for x in NEW_STATES if x["name"] == name)
    g = lean_union(GEOM_SPECS[e["name"]])
    print("[NEW] polygons %s 几何面积 %.2f" % (e["name"], g.area), flush=True)
    if e["name"] == "高昌国":
        assert 7.4 < g.area < 7.7, g.area
    elif e["name"] == "武都国":
        assert 2.6 < g.area < 2.8, g.area
    elif e["name"] == "武兴国":
        assert 1.6 < g.area < 2.0, g.area
    elif e["name"] == "阴平国":
        assert 1.2 < g.area < 1.5, g.area
    elif e["name"] == "邓至国":
        assert 1.6 < g.area < 2.0, g.area
    elif e["name"] == "梁（萧庄）":
        assert 18.5 < g.area < 20.5, g.area
        assert _contains(g, 114.32, 30.54)   # 武昌（郢州）
        assert _contains(g, 112.98, 28.19)   # 长沙（湘州）
    poly_append(POLY_P, {
        "name": e["name"], "start": e["start"], "end": e["end"],
        "kind": e["tm_kind"], "geometry": mapping(B.clean(g)),
        "changes": [], "note": e["tm_note"]})
    del g
    gc.collect()
    print("[NEW] polygons +%s %d-%d" % (e["name"], e["start"], e["end"]), flush=True)


POLY_STEPS = {
    "tujue": poly_tujue,
    "tuyuhun": poly_tuyuhun,
    "qianliang": poly_qianliang,
    "chenghan": poly_chenghan,
    "chen": poly_chen,
    "new-dengzhi": lambda: _poly_new_one("邓至国"),
    "new-wudu": lambda: _poly_new_one("武都国"),
    "new-gaochang": lambda: _poly_new_one("高昌国"),
    "new-wuxing": lambda: _poly_new_one("武兴国"),
    "new-yinping": lambda: _poly_new_one("阴平国"),
    "new-xiaozhuang": lambda: _poly_new_one("梁（萧庄）"),
}


# =====================================================================
# 6. 自检（改完重读核对）
# =====================================================================
def self_check():
    print("[self-check] re-reading small files ...", flush=True)
    events = load_json(EVENTS_P)
    rulers = load_json(RULERS_P)["rulers"]
    merged = load_json(MERGED_P)
    allst = load_json(ALLST_P)
    tm = load_json(TM_P)
    assert len(events["key_years"]) == 73 and events["scope"]["events"] == 113
    seg351 = next(k for k in events["key_years"] if k["year"] == 351)
    assert seg351["intro"] == "351年刘显杀石祗，后赵灭亡，苻健建立前秦"
    assert seg351["events"][0]["actor"] == "刘显"
    seg557 = next(k for k in events["key_years"] if k["year"] == 557)
    assert seg557["intro"] == "557年宇文觉建立北周，陈霸先代梁建立陈朝"
    assert [r["name"] for r in rulers["梁"]["rulers"]] == \
        ["萧衍", "萧正德", "萧纲", "萧栋", "萧绎", "萧渊明", "萧方智"]
    assert [r["name"] for r in rulers["后燕"]["rulers"]] == \
        ["慕容垂", "慕容宝", "慕容详", "慕容麟", "兰汗", "慕容盛", "慕容熙"]
    assert [r["name"] for r in rulers["前赵"]["rulers"]] == \
        ["刘渊", "刘和", "刘聪", "刘粲", "靳准", "刘曜", "刘熙"]
    assert sum(len(v["rulers"]) for v in rulers.values()) == 633
    assert len(merged["states"]) == 455 and merged["counts"] == {
        "total": 455, "in_video_range_-2600_1912": 438,
        "important_in_range": 56, "map_only_in_range": 382,
        "out_of_range_after_1912": 17}
    assert allst["total"] == 476 and len(allst["states"]) == 476
    assert tm["total"] == 475 and len(tm["states"]) == 475
    for nm in ("高昌国", "武都国", "武兴国", "阴平国", "邓至国", "梁（萧庄）"):
        assert any(s["name"] == nm for s in merged["states"]), nm
        assert any(s["name"] == nm for s in allst["states"]), nm
        assert any(s["name"] == nm for s in tm["states"]), nm
    tj = find_merged(merged["states"], "突厥")
    assert tj["end"] == 583 and tj["intervals"] == [[552, 583]]
    ch = find_merged(merged["states"], "陈")
    assert "湖北省" in ch["territory_provinces"]
    assert ch["polygons"]["use"][0]["changes_used"] == [560, 573, 577, 578]
    th = B.tm_entry(tm, "吐谷浑", 329)
    assert "为前秦所灭" not in th["note"]
    print("[self-check] small files OK: merged 455, all_states 476, tm 475, rulers 633", flush=True)

    print("[self-check] period_04 sync ...", flush=True)
    per = load_json(PERIOD04_P)
    assert per["period"] == "三国、两晋、十六国、南北朝"
    assert len(per["states"]) == 50, len(per["states"])
    amap = {(s["name"], s["start"], s["end"]): s for s in allst["states"]}
    synced = [("后赵", 319, 351), ("突厥", 552, 583), ("陈", 557, 589),
              ("前凉", 301, 376), ("成汉", 304, 347), ("吐谷浑", 329, 589),
              ("高昌国", 460, 640), ("武都国", 443, 477), ("武兴国", 478, 553),
              ("阴平国", 553, 580), ("邓至国", 430, 554), ("梁（萧庄）", 557, 560)]
    for nm, st, en in synced:
        row = next((r for r in per["states"]
                    if (r["name"], r["start"], r["end"]) == (nm, st, en)), None)
        assert row is not None, (nm, st, en)
        for f in PERIOD_FIELDS:
            assert row[f] == amap[(nm, st, en)][f], (nm, f)
    # 反向：每个 period 行在 all_states 里都有精确 (name,start,end) 行
    for r in per["states"]:
        assert (r["name"], r["start"], r["end"]) in amap, (r["name"], r["start"], r["end"])
    # 不越界：跨时期切片仍不在 period_04（属 period_03/05）
    for nm, st, en in [("夫余", 220, 494), ("高句丽", 220, 668),
                       ("吐谷浑", 313, 663), ("东突厥", 583, 630),
                       ("隋朝", 581, 618), ("西突厥", 583, 657)]:
        assert not any((r["name"], r["start"], r["end"]) == (nm, st, en)
                       for r in per["states"]), (nm, st, en)
    # 其余既有 notes 差异须恰为 5 处（大修批措辞细化，C 组范围外，未动）
    others = sorted({r["name"] for r in per["states"]
                     if r["notes"] != amap[(r["name"], r["start"], r["end"])]["notes"]
                     and (r["name"], r["start"], r["end"])
                     not in {(n, s, e) for n, s, e in synced}})
    assert set(others) == {"前赵", "后燕", "后秦", "西魏", "北周"}, others
    print("[self-check] period_04 OK: 50 rows, 11 行与 all_states 逐字一致；"
          "其余既有 notes 差异 5 处未动（前赵/后燕/后秦/西魏/北周）", flush=True)

    print("[self-check] polygons full parse (one process) ...", flush=True)
    total, n = pt.check_parses(POLY_P)
    assert (total, n) == (478, 478), (total, n)
    print("[self-check] polygons parses: total=%d states=%d" % (total, n), flush=True)
    for nm, st, en in [("高昌国", 460, 640), ("武都国", 443, 477), ("武兴国", 478, 553),
                       ("阴平国", 553, 580), ("邓至国", 430, 554), ("梁（萧庄）", 557, 560),
                       ("突厥", 552, 583)]:
        hits = pt.find_entries(POLY_P, nm, st, en)
        assert len(hits) == 1, (nm, len(hits))
        print("[self-check] polygons entry OK: %s %d-%d" % (nm, st, en), flush=True)
        del hits
        gc.collect()
    hits = pt.find_entries(POLY_P, "陈", 557, 589)
    e = hits[0][2]
    base = make_valid(shape(e["geometry"]))
    assert _contains(base, 118.79, 32.02) and not _contains(base, 114.32, 30.54)
    assert [c["year"] for c in e["changes"]] == [560, 573, 577, 578]
    ch560 = make_valid(shape([c for c in e["changes"] if c["year"] == 560][0]["geometry"]))
    assert _contains(ch560, 114.32, 30.54) and _contains(ch560, 118.79, 32.02)
    del e, hits, base, ch560
    gc.collect()
    hits = pt.find_entries(POLY_P, "前凉", 301, 376)
    e = hits[0][2]
    base = make_valid(shape(e["geometry"]))
    assert not _contains(base, 103.82, 36.06) and _contains(base, 102.64, 37.93)
    assert [c["year"] for c in e["changes"]] == [324]
    del e, hits, base
    gc.collect()
    hits = pt.find_entries(POLY_P, "成汉", 304, 347)
    e = hits[0][2]
    base = make_valid(shape(e["geometry"]))
    assert not _contains(base, 101.70, 31.90) and not _contains(base, 107.03, 33.07)
    assert _contains(base, 104.07, 30.67)
    assert [c["year"] for c in e["changes"]] == [314, 334]
    del e, hits, base
    gc.collect()
    hits = pt.find_entries(POLY_P, "吐谷浑", 329, 589)
    assert "为前秦所灭" not in hits[0][2]["note"]
    del hits
    gc.collect()
    print("[self-check] polygons spot checks OK", flush=True)


def set_root(root):
    global EVENTS_P, RULERS_P, MERGED_P, ALLST_P, TM_P, POLY_P, PERIOD04_P
    EVENTS_P = os.path.join(root, "full_events_verified.json")
    RULERS_P = os.path.join(root, "full_rulers.json")
    MERGED_P = os.path.join(root, "merged_states.json")
    ALLST_P = os.path.join(root, "dataset", "all_states.json")
    TM_P = os.path.join(root, "dataset", "territory_map.json")
    POLY_P = os.path.join(root, "dataset", "state_polygons.json")
    PERIOD04_P = os.path.join(root, "dataset", "period_04_three_kingdoms.json")


def run_subprocess(args):
    """Run one poly/self-check step in its own process.

    Retries up to 3 times, but ONLY on SIGKILL (-9, i.e. OOM-killed):
    sibling repair agents run concurrently on this box and a 200MB-file
    rewrite can be OOM-killed when they spike. Steps are safe to retry —
    polygon writes go through a temp file + os.replace, so a killed step
    leaves the target file untouched (verified 2026-12-01: an earlier
    non-atomic version left a 0-byte file; the atomic version cannot).
    Any other non-zero exit is a deterministic error: fail immediately.
    """
    import subprocess
    import time
    cmd = [sys.executable, os.path.abspath(__file__)] + args
    for attempt in (1, 2, 3):
        print("[subprocess] attempt %d: %s" % (attempt, " ".join(cmd)), flush=True)
        r = subprocess.run(cmd)
        if r.returncode == 0:
            gc.collect()
            return
        if r.returncode != -9:
            # 确定性错误（断言/文件损坏等）：重试无用，立即失败
            raise SystemExit("subprocess failed (%d): %s"
                             % (r.returncode, " ".join(cmd)))
        print("[subprocess] attempt %d OOM-killed (-9); retrying in 30s" % attempt,
              flush=True)
        time.sleep(30)
    raise SystemExit("subprocess OOM-killed 3 times: %s" % " ".join(cmd))


def main(argv=None):
    import argparse
    import shutil
    ap = argparse.ArgumentParser(description="C组（魏晋南北朝）修复补丁")
    ap.add_argument("--root", default=None,
                    help="数据文件根目录（默认：脚本所在目录）")
    ap.add_argument("--poly-step", default=None, choices=list(POLY_STEPS),
                    help="只跑一个 polygon 步骤（子进程模式）")
    ap.add_argument("--self-check", action="store_true", help="只跑自检")
    args = ap.parse_args(argv)
    root = args.root or BASE
    set_root(root)
    if args.poly_step:
        _cleanup_stale_tmps()
        _polygons_intact()
        POLY_STEPS[args.poly_step]()
        print("RESULT poly-step %s OK" % args.poly_step, flush=True)
        return 0
    if args.self_check:
        self_check()
        print("RESULT self-check OK", flush=True)
        return 0
    events, rulers, merged, allst, tm = check_baseline()
    # 备份（沿用大修批惯例 *.bak_before_fixC；已存在则不覆盖）
    for p in (EVENTS_P, RULERS_P, MERGED_P, ALLST_P, TM_P, POLY_P, PERIOD04_P):
        bak = p + ".bak_before_fixC"
        if not os.path.exists(bak):
            shutil.copy(p, bak)
            print("[backup] %s" % bak, flush=True)
    fix_tm(tm)
    fix_events(events)
    fix_rulers(rulers)
    fix_merged(merged, tm)
    fix_allst(allst)
    per = fix_period(allst)
    dump_indent1(events, EVENTS_P)
    doc = load_json(RULERS_P)
    doc["rulers"] = rulers
    dump_indent1(doc, RULERS_P)
    dump_indent1(merged, MERGED_P)
    dump_indent1(allst, ALLST_P)
    dump_compact(tm, TM_P)
    dump_compact(per, PERIOD04_P)
    print("[write] small files written", flush=True)
    # polygon 步骤：一步一子进程（内存隔离；本机常有多个修复 agent 并行）
    del events, rulers, merged, allst, tm, per
    gc.collect()
    root_arg = ["--root", root] if args.root else []
    for step in ("tujue", "tuyuhun", "qianliang", "chenghan", "chen",
                 "new-dengzhi", "new-wudu", "new-gaochang", "new-wuxing",
                 "new-yinping", "new-xiaozhuang"):
        run_subprocess(root_arg + ["--poly-step", step])
    run_subprocess(root_arg + ["--self-check"])
    print("RESULT fix_patch_C OK: 7 漏 + 7 错 + P6(5人) + P7(1国) + period_04 同步(11行) 全部应用", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
