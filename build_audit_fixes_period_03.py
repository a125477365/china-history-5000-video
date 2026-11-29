#!/usr/bin/env python3
"""Build territory-audit FIXED entries for period 03 (Warring States / Qin / Han).

Auditor: PERIOD-03 worker. Reads the original builder's conventions
(build_polygons.py) and the county/province GeoJSON sources, rebuilds the
19 states whose base geometry or intermediate changes were wrong, and writes
dataset/territory_audit_fixes_period_03.json (full corrected entries, same
format as dataset/state_polygons.json). Does NOT touch state_polygons.json.

Change geometries are delta-like additions: the engine unions them with the
base (RULES.md section 9). Contractions (e.g. Chu -278, Zhao -260) cannot be
expressed in the union-only model and are flagged in the audit doc, not built.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_polygons import load_counties, safe_union, clean_geom, resolve_county
from territories import _load_provinces
from shapely.geometry import shape, mapping

BASE = os.path.dirname(os.path.abspath(__file__))

counties = load_counties()          # name -> [(adcode, geom)]
provinces = _load_provinces()       # name -> geom
by_adcode = {}
for name, cands in counties.items():
    for ad, g in cands:
        by_adcode[str(ad)] = g
print(f"loaded {len(by_adcode)} county features by adcode, "
      f"{len(provinces)} provinces", flush=True)

LOG = []


def geom_prov(*names):
    gs = []
    for n in names:
        if n not in provinces:
            raise KeyError(f"province missing: {n}")
        gs.append(provinces[n])
    return safe_union(gs)


def geom_prefix(*prefixes, exclude_adcodes=()):
    gs = []
    for ad, g in by_adcode.items():
        if any(ad.startswith(p) for p in prefixes) and ad not in exclude_adcodes:
            gs.append(g)
    if not gs:
        raise ValueError(f"no counties for prefixes {prefixes}")
    return safe_union(gs)


def geom_names(names, note="", label=""):
    gs = []
    for n in names:
        if n not in counties:
            raise KeyError(f"county missing: {n} ({label})")
        ad, g = resolve_county(n, counties[n], note, label, LOG)
        gs.append(g)
    return safe_union(gs)


def area(g):
    return round(g.area, 2) if g is not None else 0.0


pol = {(s["name"], s["start"], s["end"]): s
       for s in json.load(open(os.path.join(BASE, "dataset", "state_polygons.json"),
                               encoding="utf-8"))["states"]}


def orig_geom(name, start, end):
    s = pol[(name, start, end)]
    return shape(s["geometry"]) if s.get("geometry") else None


tmap02 = {s["name"]: s for s in
          json.load(open(os.path.join(BASE, "dataset", "territory_map_period_02.json"),
                         encoding="utf-8"))["states"]}
tmap03 = {(s["name"], s["start"]): s for s in
          json.load(open(os.path.join(BASE, "dataset", "territory_map_period_03.json"),
                         encoding="utf-8"))["states"]}

QIN_P02_UNITS = tmap02["秦国"]["units"]
QIN_P02_NOTE = tmap02["秦国"].get("note", "")
HEX_UNITS = tmap03[("河西", 23)]["units"]
WEIMAN_UNITS = tmap03[("卫满朝鲜", -194)]["units"]
LU_UNITS = tmap03[("鲁国", -1046)]["units"]
ZHENG_UNITS = tmap03[("郑国", -806)]["units"]
DONGZHOU_UNITS = tmap03[("东周", -770)]["units"]

# ---------------------------------------------------------------- 秦国
SHANGJUN = ["宝塔区", "延长县", "延川县", "子长市", "安塞区", "志丹县", "吴起县",
            "甘泉县", "富县", "洛川县", "宜川县", "黄陵县", "黄龙县", "榆阳区",
            "横山区", "靖边县", "定边县", "绥德县", "米脂县", "佳县", "吴堡县",
            "清涧县", "子洲县"]
YIQU_25 = ["西峰区", "庆城县", "环县", "华池县", "合水县", "正宁县", "宁县",
           "镇原县", "崆峒区", "泾川县", "灵台县", "崇信县", "华亭市", "庄浪县",
           "静宁县"]
HANZHONG = ["汉台区", "南郑区", "城固县", "洋县", "勉县", "略阳县", "宁强县",
            "西乡县"]
ANKANG = ["汉滨区", "汉阴县", "石泉县", "宁陕县", "岚皋县", "平利县", "镇坪县",
          "旬阳市", "白河县"]
YIQU_REST = ["原州区", "西吉县", "隆德县", "泾源县", "彭阳县", "盐池县",
             "同心县", "海原县", "鄂托克前旗"]
QIN_BASE_UNITS = [u for u in QIN_P02_UNITS
                  if u not in set(SHANGJUN + YIQU_25 + HANZHONG + ANKANG)]
print(f"秦国 base units: {len(QIN_BASE_UNITS)} (116 - {116 - len(QIN_BASE_UNITS)})",
      flush=True)

qin_base = geom_names(QIN_BASE_UNITS, QIN_P02_NOTE, "秦国 base")
qin_changes = [
    (-328, geom_names(SHANGJUN, "", "秦国 -328 上郡"),
     "魏纳上郡十五县 (《史记·秦本纪》惠文君十年)。"),
    (-316, geom_prov("四川省", "重庆市"),
     "司马错灭巴、蜀 (《史记·秦本纪》惠文君九年)。"),
    (-315, geom_names(YIQU_25, "", "秦国 -315 义渠"),
     "伐取义渠二十五城 (《史记·秦本纪》惠文王十年, 更元十年)。"),
    (-312, geom_names(HANZHONG + ANKANG, "", "秦国 -312 汉中"),
     "丹阳、蓝田之战后秦取楚之汉中 (秦厉共公前451年城南郑在先, 全境以 -312 为准)。"),
    (-272, geom_names(YIQU_REST, "", "秦国 -272 义渠"),
     "宣太后杀义渠戎王, 秦灭义渠, 置北地郡 (《史记·匈奴列传》)。"),
    (-256, geom_names([u for u in DONGZHOU_UNITS if u != "孟津区"], "",
                      "秦国 -256 西周"),
     "秦灭西周, 西周君降, 得洛阳王城一带 (《史记·秦本纪》)。"),
    (-249, geom_names(["孟津区", "巩义市"], "", "秦国 -249 东周"),
     "吕不韦灭东周 (都巩), 置三川郡 (《史记·秦本纪》)。"),
]

# ---------------------------------------------------------------- 楚国
CHU_BASE_ADD = geom_prefix("3601", "3602", "3603", "3604", "3605", "3607",
                            "3608", "3609")
CHU_TONGREN = geom_prefix("5206")
chu_base = safe_union([orig_geom("楚国", -1046, -223), CHU_BASE_ADD, CHU_TONGREN])
CHU_334 = safe_union([
    geom_prefix("33"),
    geom_prefix("3201", "3202", "3204", "3205", "3211"),
    geom_prefix("3402", "3405", "3407", "3408", "3410", "3417", "3418"),
    geom_prefix("3606", "3610"),
    geom_names(["玉山县", "广丰区", "铅山县", "横峰县", "余干县", "万年县",
                "德兴市", "婺源县"], "", "楚国 -334 上饶余"),
])
chu_changes = [
    (-334, CHU_334,
     "楚威王灭越, 尽取吴地 (《史记·楚世家》《越王勾践世家》); "
     "越亡分两步: -334 取吴地, -306 楚怀王攻越设江东郡, 本变化以 -334 为准含全部吴越之地; "
     "闽北 (南平) 为越余部 (闽越), 未列入。"),
    (-286, geom_names(["铜山区", "丰县", "沛县", "睢宁县"], "", "楚国 -286 彭城"),
     "齐湣王灭宋, 齐楚魏三分宋地, 楚得彭城。"),
    (-256, geom_names(LU_UNITS, "", "楚国 -256 鲁地"),
     "楚考烈王灭鲁 (鲁国映射沿用, 含菏泽 5 县, 定陶/鄄城归属存疑)。"),
]

# ---------------------------------------------------------------- 赵国
ZHAO_306 = safe_union([
    geom_prefix("1501"),
    geom_prefix("1502", exclude_adcodes=("150223",)),
    geom_names(["达拉特旗", "准格尔旗", "东胜区", "康巴什区", "伊金霍洛旗",
                "杭锦旗", "乌审旗"], "", "赵国 -306 鄂尔多斯北"),
])
zhao_base = geom_prov("河北省", "山西省", "陕西省")
zhao_changes = [(-306, ZHAO_306,
                 "赵武灵王胡服骑射, 北破林胡、楼烦, 置云中、雁门、代郡 "
                 "(《史记·匈奴列传》《赵世家》); 雁门/代郡治在山西/河北基底内, "
                 "新增仅内蒙古中部; 高阙 (磴口) 一带存疑未列入。")]

# ---------------------------------------------------------------- 齐国
QI_BASE_ADD = safe_union([
    geom_prefix("3714", exclude_adcodes=("371428", "371427")),
    geom_prefix("3715", exclude_adcodes=("371581",)),
    geom_prefix("3709"),
])
qi_base = safe_union([orig_geom("齐国", -1046, -221), QI_BASE_ADD])
qi_changes = [(-286, geom_prefix("3717", exclude_adcodes=("371722",)),
               "齐湣王灭宋, 齐楚魏三分宋地, 齐得定陶一带 (菏泽, 除东明县); "
               "魏得商丘、楚得彭城 (见楚国 -286 变化)。")]

# ---------------------------------------------------------------- 燕国
YAN_ADD_ADCODES = ["130702", "130703", "130705", "130706", "130708", "130709",
                   "130728", "130732", "130730", "130731"]
yan_add = safe_union([by_adcode[a] for a in YAN_ADD_ADCODES])
yan_base = safe_union([orig_geom("燕国", -1046, -222), yan_add])
yan_changes = [(-300, geom_prefix("2101", "2103", "2104", "2105", "2106",
                                  "2110", "2112"),
                "燕将秦开破东胡, 却地千余里, 置上谷/渔阳/右北平/辽西/辽东五郡 "
                "(《史记·匈奴列传》); 上谷/渔阳/右北平/辽西在基底内, "
                "新增仅辽东郡 (辽宁中东部); 朝鲜北部 (至满番汗) 在覆盖范围外。")]

# ---------------------------------------------------------------- 魏国
wei_base = geom_prov("山西省", "河南省")
wei_changes = []

# ---------------------------------------------------------------- 韩国
HAN_BASE = safe_union([
    geom_prefix("1404", "1405"),
    geom_names(["尧都区", "襄汾县", "洪洞县", "侯马市", "汾西县", "霍州市",
                "古县", "安泽县", "浮山县"], "", "韩国 base 临汾"),
    geom_names(["宜阳县", "新安县", "巩义市", "荥阳市", "登封市"], "",
               "韩国 base 河南西"),
])
han_changes = [(-375, geom_names(ZHENG_UNITS, "", "韩国 -375 郑地"),
                "韩哀侯灭郑, 迁都新郑 (《史记·韩世家》); "
                "郑地含偃师/孟津 (周王畿东境, 存疑, 沿用郑国映射)。")]

# ---------------------------------------------------------------- 蜀国
SHU_ADD = geom_names(["翠屏区", "叙州区", "南溪区", "江安县", "长宁县", "高县",
                      "珙县", "筠连县", "兴文县", "屏山县", "江阳区", "纳溪区",
                      "龙马潭区", "泸县", "合江县", "叙永县", "古蔺县", "自流井区",
                      "贡井区", "大安区", "沿滩区", "荣县", "富顺县"], "",
                     "蜀国 base 川南")
shu_base = safe_union([orig_geom("蜀国", -1000, -316), SHU_ADD])
shu_changes = []

# ---------------------------------------------------------------- 宋国
song_base = orig_geom("宋国", -1040, -286)
song_changes = [(-296, geom_names(["滕州市", "微山县"], "", "宋国 -296 滕地"),
                 "宋康王灭滕 (滕国 -296 亡); 薛国 -327/-279 灭于齐魏, 非宋所得, "
                 "故 -296 变化仅含滕地。")]

# ---------------------------------------------------------------- 越国
yue_base = safe_union([
    geom_prov("浙江省"),
    geom_prefix("3201", "3202", "3204", "3205", "3211"),
    geom_prefix("3507"),
])
yue_changes = []

# ---------------------------------------------------------------- 高句丽
GAOGOU_BASE = ["集安市", "桓仁满族自治县", "通化县", "柳河县", "梅河口市",
               "辉南县", "抚松县", "靖宇县", "临江市", "长白朝鲜族自治县",
               "浑江区", "江源区", "东昌区", "二道江区"]
gaogou_base = geom_names(GAOGOU_BASE, "", "高句丽 base")
gaogou_changes = [
    (14, geom_names(["宽甸满族自治县", "新宾满族自治县"], "",
                    "高句丽 14 梁貊"),
     "琉璃明王西伐梁貊 (太子河流域), 袭取玄菟郡高句丽县 (今新宾) "
     "(《三国史记》; 《汉书·地理志》玄菟郡高句丽县)。"),
    (56, geom_names(["延吉市", "图们市", "珲春市", "龙井市", "和龙市",
                     "敦化市", "安图县", "汪清县"], "",
                    "高句丽 56 东沃沮"),
     "太祖王吞并东沃沮 (《三国史记》); 37 年攻克乐浪在鸭绿江南 "
     "(朝鲜境内, 覆盖范围外); 凤城市/东港市为汉辽东郡 (西安平/武次), 未列入。"),
]

# ---------------------------------------------------------------- 南越
NANYUE_HUNAN = ["宜章县", "汝城县", "临武县", "江华瑶族自治县", "江永县",
                "道县", "宁远县", "新田县", "蓝山县"]
nanyue_base = safe_union([
    geom_prov("广东省", "广西壮族自治区", "海南省"),
    geom_prefix("3502", "3505", "3506"),
    geom_names(NANYUE_HUNAN, "", "南越 base 湖南南"),
])
nanyue_changes = []

# ---------------------------------------------------------------- 闽越
min_yue_base = geom_prefix("3501", "3503", "3504", "3507", "3508", "3509")
min_yue_changes = []

# ---------------------------------------------------------------- 共享
HETAO = safe_union([
    geom_prefix("1502", exclude_adcodes=("150223",)),
    geom_names(["达拉特旗", "准格尔旗", "东胜区", "康巴什区", "伊金霍洛旗",
                "杭锦旗", "乌审旗"], "", "河套 鄂尔多斯北"),
    geom_prefix("1508", "1503"),
])
HEXI = geom_names(HEX_UNITS, "", "河西四郡")
GANSU_E = geom_prefix("6201", "6204", "6205", "6208", "6210", "6211", "6212",
                      "6229")
GUIZHOU_E = geom_prefix("5206", "5226")
YUNNAN_N = geom_prefix("5301", "5303", "5304", "5306", "5307", "5323",
                        "5325", "5326", "5329")
HUHU = geom_prefix("1501")

# ---------------------------------------------------------------- 秦朝
QINCHAO_BASE = safe_union([
    geom_prov("陕西省", "四川省", "重庆市", "福建省", "湖南省", "湖北省",
              "河南省", "山东省", "江苏省", "安徽省", "浙江省", "江西省",
              "河北省", "山西省", "辽宁省", "宁夏回族自治区"),
    GANSU_E, GUIZHOU_E, HUHU,
])
qinchao_changes = [
    (-215, HETAO, "蒙恬北击匈奴, 收河南地, 置九原郡 (《史记·秦始皇本纪》)。"),
    (-214, geom_prov("广东省", "广西壮族自治区"),
     "任嚣、赵佗平岭南, 置南海/桂林/象三郡 (《史记·秦始皇本纪》); "
     "越南北部在覆盖范围外; 云南 (滇国) 未入秦, 未列入。"),
]

# ---------------------------------------------------------------- 西汉
XIHAN_BASE = safe_union([
    geom_prov("陕西省", "四川省", "重庆市", "湖南省", "湖北省", "河南省",
              "山东省", "江苏省", "安徽省", "浙江省", "江西省", "河北省",
              "山西省", "辽宁省", "宁夏回族自治区"),
    GANSU_E, HUHU,
])
xihan_changes = [
    (-127, HETAO, "卫青北击匈奴, 收复河南地, 置朔方、五原二郡 (《史记·卫将军骠骑列传》)。"),
    (-121, HEXI, "霍去病出陇西, 置酒泉/张掖/敦煌/武威四郡 (《史记·卫将军骠骑列传》)。"),
    (-111, geom_prov("广东省", "广西壮族自治区", "海南省"),
     "汉平南越, 置南海等九郡 (《史记·南越列传》); 海南珠崖郡置于 -110, 并入本变化。"),
    (-110, geom_prefix("3501", "3503", "3504", "3507", "3508", "3509"),
     "汉平闽越, 其地划入会稽郡 (《史记·东越列传》); 闽南为南越地, 在 -111 变化内。"),
    (-109, safe_union([YUNNAN_N, geom_prov("贵州省")]),
     "汉征西南夷 (滇/夜郎/且兰等), 置益州/牂牁郡 (《史记·西南夷列传》); "
     "云南南部哀牢 (保山/德宏/临沧/普洱/版纳/怒江/迪庆) 未服, 未列入。"),
    (-108, geom_names(WEIMAN_UNITS, "", "西汉 -108 卫满朝鲜"),
     "汉平卫满朝鲜, 置真番/临屯/乐浪/玄菟汉四郡 (《史记·朝鲜列传》); "
     "辽宁东部与辽东郡重叠, 新增为吉林东南; 朝鲜半岛在覆盖范围外。"),
    (-60, geom_prov("新疆维吾尔自治区"),
     "置西域都护府于乌垒城 (《汉书·西域传》); 中亚诸国在覆盖范围外。"),
]

# ---------------------------------------------------------------- 东汉
DONGHAN_29 = safe_union([
    geom_prov("山东省", "安徽省", "江苏省", "辽宁省", "湖北省", "湖南省",
              "江西省", "浙江省", "福建省", "广东省", "广西壮族自治区"),
    HEXI,
])
DONGHAN_36 = safe_union([
    geom_prov("四川省", "重庆市", "贵州省", "宁夏回族自治区"),
    YUNNAN_N, GANSU_E,
])
donghan_base = geom_prov("河北省", "河南省", "山西省", "陕西省")
donghan_changes = [
    (29, DONGHAN_29,
     "建武五年 (29 年) 前后平定张步 (山东)、刘永 (梁地: 豫东/皖北/苏北)、"
     "李宪/董宪 (庐江/徐州)、秦丰 (荆州)、彭宠 (渔阳)、田邑 (辽东)、"
     "邓让 (交州); 河西窦融归附亦在 29 年 (《后汉书·光武帝纪》; 白寿彝《中国通史》)。"),
    (36, DONGHAN_36,
     "建武十年 (34 年) 陇右平, 建武十二年 (36 年) 巴蜀平, 卢芳逃亡匈奴, "
     "全国统一 (《后汉书·隗嚣传》《公孙述传》); 云南南部哀牢未服 (69 年内附), 未列入。"),
    (91, geom_prov("新疆维吾尔自治区"),
     "班超平定西域, 置西域都护府 (《后汉书·班超传》); 时断时续: 91 年置、107 年罢、"
     "119 年复置、约 175 年废, 本变化以 91 年置都护府为准, 之后断续未单列; 中亚诸国在覆盖范围外。"),
]

# ---------------------------------------------------------------- 成家
CHENGJIA_ADD = safe_union([YUNNAN_N, geom_prov("贵州省")])
chengjia_base = safe_union([orig_geom("成家", 25, 36), CHENGJIA_ADD])
chengjia_changes = []

# ---------------------------------------------------------------- 陇西
LONGXI_ADD = geom_prefix("6210", "6208", "6212")
longxi_base = safe_union([orig_geom("陇西", 23, 34), LONGXI_ADD])
longxi_changes = []

# ---------------------------------------------------------------- 河西
HEXI_ADD = geom_prefix("6201", "6204")
hexi_base = safe_union([orig_geom("河西", 23, 36), HEXI_ADD])
hexi_changes = []

# ---------------------------------------------------------------- assemble
def entry(name, start, end, kind, base, changes, note):
    assert base is not None and not base.is_empty, f"{name} empty base"
    assert base.is_valid, f"{name} invalid base"
    chs = []
    for year, g, cnote in changes:
        assert g is not None and not g.is_empty, f"{name} {year} empty change"
        assert g.is_valid, f"{name} {year} invalid change"
        chs.append({"year": year, "geometry": mapping(clean_geom(g))})
    return {"name": name, "start": start, "end": end, "kind": kind,
            "geometry": mapping(clean_geom(base)), "changes": chs,
            "note": note}


AUDIT_TAG = "【领土核查 period_03】"

SPECS = [
    ("秦国", -770, -221, "mixed", qin_base, qin_changes,
     AUDIT_TAG + "基底改为 -476 县级实控 (period_02 映射 116 县, 减上郡/庆阳平凉/汉中/安康当时非秦之地, 61 县); "
     "原基底为 5 省末期疆域 (122.79), 变化 -316 为基底复述 (退化); "
     "新变化 -328 上郡、-316 巴蜀、-315 义渠二十五城、-312 汉中、-272 义渠余部、-256 西周、-249 东周。 "
     "注: -327 县义渠 (义渠君称臣) 在 -315 之前, 未单列; -409 魏取河西、-330 秦复取河西, 基底为 -476 extent 故净变化为零; "
     "-314 义渠兼并 (大荔/庆阳一带) 在基底内; -338 商鞅变法无疆域变化; 统一战争 (前230-221) 东扩未单列 (秦国条目仅示秦本土, 统一后由秦朝条目承接)。"),
    ("楚国", -1046, -223, "mixed", chu_base, chu_changes,
     AUDIT_TAG + "基底保留原县级基底 (45.27, -476 楚), 补江西中南部 (赣江流域) 与铜仁 (黔中郡); "
     "原变化 -334 (101.63) 为 7 省全境减基底, 误将河南北/江苏北/安徽北等非楚地划入楚; "
     "新变化 -334 为真实吴越之地 (浙江+苏南+皖南+赣东北), -286 彭城, -256 鲁地。 "
     "注: -278 白起拔郢 (失郢都/江汉平原) 为收缩, 并集模型无法表示, 见核查报告; "
     "越亡分两步 (-334 取吴地, -306 攻越设江东郡), 本变化以 -334 为准; 黔中郡重庆东部 (黔江/酉阳/秀山/彭水) 无县级数据, 未列入。"),
    ("赵国", -403, -222, "mixed", zhao_base, zhao_changes,
     AUDIT_TAG + "基底改为河北+山西+陕西 (去内蒙古: -403 年内蒙古为林胡/楼烦/匈奴, 非赵); "
     "原基底含内蒙古全省 (185.23), 变化 -306 为基底复述 (退化); 新变化 -306 为云中/雁门/代三郡北境 (内蒙古中部)。 "
     "注: -296 灭中山 (中山地在河北基底内, 无可见变化); -260 长平失上党为收缩, 模型无法表示; "
     "残留近似: 河北北 (燕/中山) 与山西南 (韩/魏) 多划, 省级近似。"),
    ("齐国", -1046, -221, "mixed", qi_base, qi_changes,
     AUDIT_TAG + "基底补德州/聊城/泰安 22 县 (齐威王 -334 时西界已至高唐, 见吴庆《先秦齐地古国变迁与分布述论》); "
     "新变化 -286 定陶一带 (齐灭宋所得)。注: -334 齐未得越地 (越分属楚齐之说不确, 齐南界止于南城/枣庄); "
     "-284 乐毅伐齐 (失七十余城) 为收缩、-279 田单复国为恢复, 净变化为零, 均未单列; "
     "德州南 (平原/齐河/禹城) 与聊城/泰安边界为约数。"),
    ("燕国", -1046, -222, "mixed", yan_base, yan_changes,
     AUDIT_TAG + "基底补上谷郡南部 (张家口 10 县, 造阳一带); "
     "新变化 -300 辽东郡 (秦开破东胡所置五郡之辽东, 辽宁中东部)。 "
     "注: 坝上 4 县 (张北/康保/沽源/尚义) 为林胡/楼烦游牧区, 蔚县/阳原为代郡, 均未列入; "
     "朝鲜北部 (至满番汗/清川江) 在覆盖范围外; -284 乐毅伐齐暂占齐地五年后复归齐, 非永久疆域变化, 未单列; "
     "-265/-251/-245/-236 失地于赵秦为收缩, 模型无法表示。"),
    ("魏国", -403, -225, "provinces", wei_base, wei_changes,
     AUDIT_TAG + "基底由 5 省 (88.12) 改为山西+河南 (约 32.4, 与魏实控约 35 相近); "
     "原基底误将河北/山东/陕西全省划入魏 (赵/燕/中山/齐/鲁/秦核心区)。 "
     "注: 残留近似: 河南南部/山西北部多划, 河北南 (邺)/陕西东 (河西/上郡)/山东西 (定陶) 未划入; "
     "-340/-330 失河西/上郡于秦、-260 长平等皆为收缩或渐进割地, 模型无法表示, 故无变化条目; "
     "-286 得商丘在河南基底内, 无可见变化; 县级重建需魏/赵/韩/秦/楚边界逐县核对 (谭其骧地图集级), 本次未做。"),
    ("韩国", -403, -230, "mixed", HAN_BASE, han_changes,
     AUDIT_TAG + "基底由河南全省+运城/临汾 15 县 (17.66) 改为上党 (长治/晋城) + 平阳 (临汾核心 9 县) + 河南西 5 县; "
     "原基底误将郑地 (新郑/郑州/许昌, -375 前属郑)、宋地 (商丘)、楚地 (河南南)、魏地 (河南北/安邑) 划入韩; "
     "新变化 -375 灭郑所得郑地。注: -262 上党降赵为收缩, 模型无法表示; 南阳郡 (-300~-272) 未列入; "
     "运城/曲沃/绛县 (魏/韩界) 未列入; 临汾北 (霍州/古县/安泽/浮山) 与巩义归属为约数。"),
    ("蜀国", -1000, -316, "counties", shu_base, shu_changes,
     AUDIT_TAG + "基底补川南 (宜宾僰道/泸州江阳/自贡盐井, 皆蜀地, 23 县); "
     "原基底仅成都平原+汉中+昭通 (6.51)。注: 宜宾夜郎映射亦含之 (夜郎北界存疑, 重叠保留); "
     "汉中与秦国基底重叠 (秦城南郑 -451, 蜀之汉中, 并存)。"),
    ("宋国", -1040, -286, "counties", song_base, song_changes,
     AUDIT_TAG + "基底保留 (3.41, -476 宋: 商丘/菏泽/徐州/亳州); 新变化 -296 灭滕所得滕地。"),
    ("越国", -510, -334, "mixed", yue_base, yue_changes,
     AUDIT_TAG + "基底由浙江+江苏+福建全省 (31.16) 改为浙江+苏南+闽北 (南平); "
     "原基底误将江苏北 (吴/齐/宋/鲁) 与福建南 (闽越) 划入越; 基底为 -476 extent (灭吴 -473 后)。"),
    ("高句丽", -37, 220, "counties", gaogou_base, gaogou_changes,
     AUDIT_TAG + "基底由 10.23 (吉林东南/辽宁东大部) 改为卒本川 (浑江流域) 14 县; "
     "原基底为 -37 建国后扩张之疆域, 非建国当年实控; 新变化 14 年 (西伐梁貊/袭取玄菟郡高句丽县, 宽甸/新宾)、"
     "56 年吞并东沃沮 (延边 8 县)。"),
    ("南越", -204, -111, "mixed", nanyue_base, nanyue_changes,
     AUDIT_TAG + "基底由广东+广西+福建+江西+湖南全省 (82.95) 改为广东+广西+海南+闽南 (漳州/泉州/厦门) + 湖南南 9 县; "
     "原基底误将闽越 (福建北/中)、豫章郡 (江西北/中)、长沙国 (湖南北/中) 划入南越; 北界以五岭为准, "
     "江西南野为汉豫章郡未列入; 湖南南 9 县为桂阳/零陵郡地 (元鼎六年置郡, 原属南越), 北界精确位置存疑; 越南北部在覆盖范围外。"),
    ("闽越", -202, -110, "mixed", min_yue_base, min_yue_changes,
     AUDIT_TAG + "基底由福建全省 (11.24) 改为福建除闽南 (福州/莆田/三明/南平/龙岩/宁德); "
     "闽南 (漳州/泉州/厦门) 为南越地, 见南越条目。"),
    ("秦朝", -221, -207, "mixed", QINCHAO_BASE, qinchao_changes,
     AUDIT_TAG + "基底由 22 省极盛疆域 (519.64) 改为 -221 三十六郡: 16 省 (除广东/广西/内蒙古/云南) + 甘肃东 (陇西/北地/武都) + 贵州东 (黔中郡) + 云中 (呼和浩特); "
     "新变化 -215 蒙恬收河南地 (九原郡), -214 平岭南 (南海/桂林/象三郡)。 "
     "注: 云南 (滇国独立)、贵州西 (夜郎)、河西走廊 (匈奴) 未入秦, 未列入; 福建全省为闽中郡 (名义全省, 实控福州一带), 保留省级近似。"),
    ("西汉", -202, 9, "mixed", XIHAN_BASE, xihan_changes,
     AUDIT_TAG + "基底由 23 省极盛疆域 (694.76) 改为 -202 建国疆域: 15 省 (除广东/广西/福建/云南/贵州/新疆/内蒙古) + 甘肃东 + 云中 (呼和浩特); "
     "原变化 -60 为基底复述 (退化); 新变化 -127 河南地、-121 河西四郡、-111 南越、-110 闽越、-109 西南夷、-108 卫满朝鲜、-60 西域都护府。 "
     "注: -138 东瓯内迁 (浙江已在基底内, 无可见变化); 辽宁 (辽东郡) 在基底内; 银川/石嘴山 (北地郡) 在基底内; "
     "中亚诸国与越南北部在覆盖范围外。"),
    ("东汉", 25, 220, "mixed", donghan_base, donghan_changes,
     AUDIT_TAG + "基底由 23 省统一后疆域 (694.76) 改为 25 年刘秀控制区 (河北/河南/山西/陕西); "
     "原变化 36 为基底复述 (退化); 新变化 29 (山东/江淮/荆州/交州/辽东/河西)、36 (陇右/巴蜀统一)、91 (西域都护府, 班超)。 "
     "注: 新疆/内蒙古未列入 (西域时断时续, 北边内徙, 南匈奴附庸非郡县); 184 黄巾后/189 群雄割据为收缩, 模型无法表示; "
     "甘肃西 (河西) 在 29 年变化内, 甘肃东/宁夏在 36 年变化内。"),
    ("成家", 25, 36, "mixed", chengjia_base, chengjia_changes,
     AUDIT_TAG + "基底补益州南部 (云南中北部 + 贵州全省); 原基底仅四川/重庆+汉中/鄂西 (62.01); "
     "公孙述据有益州之地, 即今日四川、贵州和云南的大部分地方 (白寿彝《中国通史》第四卷)。 "
     "注: 云南南部哀牢 (保山/德宏/临沧/普洱/版纳/怒江/迪庆) 未服, 未列入。"),
    ("陇西", 23, 34, "counties", longxi_base, longxi_changes,
     AUDIT_TAG + "基底补安定郡 (庆阳/平凉) 与武都郡 (陇南); 原基底仅天水/陇西/定西/固原/宝鸡/咸阳西 (6.17); "
     "隗嚣据安定、陇西、天水、武都诸郡 (白寿彝《中国通史》第四卷)。"),
    ("河西", 23, 36, "counties", hexi_base, hexi_changes,
     AUDIT_TAG + "基底补金城郡 (兰州/白银); 原基底仅武威/张掖/酒泉/敦煌四郡 (25.57); "
     "窦融河西五郡为张掖、武威、酒泉、金城、敦煌 (白寿彝《中国通史》第四卷)。"),
]

out = []
print("\n--- build report ---")
for name, start, end, kind, base, changes, note in SPECS:
    e = entry(name, start, end, kind, base, changes, note)
    out.append(e)
    run = shape(e["geometry"])
    print(f"{name} {start}~{end}: base={area(run)}")
    for ch in e["changes"]:
        g = shape(ch["geometry"])
        new = round(g.difference(run).area, 2)
        run = run.union(g)
        print(f"    change {ch['year']}: geom={area(g)} new={new} union_after={round(run.area, 2)}")
    print(f"    final union={round(run.area, 2)}")
    o = pol[(name, start, end)]
    og = shape(o["geometry"]) if o.get("geometry") else None
    print(f"    ORIGINAL base={area(og)} changes="
          f"{[(c['year'], area(shape(c['geometry'])) if c.get('geometry') else 0) for c in o.get('changes') or []]}")

if LOG:
    print("\n--- resolve log ---")
    for line in LOG:
        print(" ", line)

with open(os.path.join(BASE, "dataset", "territory_audit_fixes_period_03.json"),
          "w", encoding="utf-8") as f:
    json.dump({"total": len(out), "states": out}, f, ensure_ascii=False)
print(f"\nwrote {len(out)} fixed entries")
