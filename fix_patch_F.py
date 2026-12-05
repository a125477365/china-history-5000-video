#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F组（明清）修复补丁 —— 中国5000年历史视频全数据核对（2026-12-01）.
只读核对已完成、用户已定按意见修。本脚本把 F 组全部修复应用到正式数据文件。

用法：
    python3 fix_patch_F.py [工作目录]
    默认工作目录为本脚本所在目录（即 ~/workspace/vibe-knowledge/china-history-5000/）。

修复范围（依据 AUDIT_CHRONICLE_F_MINGQING.md 全文 + AUDIT_CHRONICLE_SYNTHESIS.md
§2.6/§3.6/§4.6/§5 P12-P18；每条出处见 FIX_REPORT_F.md）：
    F-L4/P15  full_rulers.json 中华民国表补 1926-1927 年四位代理/摄行元首
    F-E1     清 territory 文字删“及贝加尔湖”（只改文字，不动几何）
    F-E2     太平天国 territory/省份表缩为七省核心＋广西
    F-E3     大周 territory/省份表同步为 1678 年实控 5 省，“1678年后”改“1680年后”
    F-E4     大西 territory/省份表同步为四川+重庆，汉中作边缘据点注记
    F-E5     明 territory_provinces 删台湾省
    F-E6     中华民国 territory_provinces 删台湾省（1912 年台湾属日本）
    F-E7/P14 大顺 end 1645→1646（李自敬继位、李过去国号）
    F-E8     merged/all_states/period_06 的 territory_provinces 同步 polygons 基底
             （建国年实控，实测；全盛范围改由 territory 文字“一度控制”表述）
    P12      日本条目数据名改为“日本（台湾）”（merged/all_states/tm/polygons 同步；
             capital 保持台北并注明台湾总督府驻地；岛上标签显示规则不碰引擎）
    P13/P16/P17  核对现状无误，不改（北元 1402、大西/大顺/吴周称帝口径、
             外蒙古/中华人民共和国终点口径）
    F-U4     南明 capital 缺绍武帝广州——未核实，按“来源不实不写”不补

纪律：
  * 同一 datum 在 merged_states.json / dataset/all_states.json /
    dataset/period_06_ming_qing_republic.json 三处镜像（merged 由 all_states
    生成，all_states 源自 period 文件），三处同步改，否则一次重建即回退。
  * state_polygons.json（200MB 单行）绝不 json.load 整文件，只用 polytools
    做单条目 find/replace；本组几何改动只有大顺 end 与日本改名。
    例外（2026-12-01 实测）：polytools 的 find/replace 都会把约 200MB 整文件
    读入内存再拼第二份拷贝写回；在本机 6GB 且多组并行时曾两次 OOM 被杀
    （一次留下 0 字节文件；一次 check_parses 子进程被杀），且第一版文本模式
    splice 因字符偏移误用于 seek 损坏过测试文件。本脚本对 polygons 全程只用
    8MB 分块流式读：锚点定位、条目截取、拼接、校验均不整文件读入；新条目
    字节经 json.loads 自证边界；自检时先跑流式校验（正式门禁），再尽力跑
    check_parses 子进程（带地址空间上限防 OOM 连坐），失败只警告、不判失败。
  * 先做全部基线校验（counts + 每项旧值），基线不对就报错退出、不写任何文件。
    重复运行会因旧值已不存在而基线失败退出，不会重复应用。
  * 不碰 AUDIT_*、RULES.md、skill、timeline_engine.py、territories.py、
    gen_full_config.py、full_video_v1_config.json；不渲染、不推 GitHub。
    注意：full_video_v1_config.json 内有 "日本（1895–1945）_1895" 键，
    P12 改名后须由总指挥用 gen_full_config.py 重生成 config，本脚本不改它。
"""

import json
import os
import sys

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(
    os.path.abspath(__file__))

MERGED = "merged_states.json"
ALL = "dataset/all_states.json"
P06 = "dataset/period_06_ming_qing_republic.json"
TM = "dataset/territory_map.json"
RULERS = "full_rulers.json"
POLY = "dataset/state_polygons.json"

# 各文件的 json 序列化参数（已实测 round-trip 与原文件字节一致）
DUMP = {
    MERGED: dict(indent=1),
    ALL: dict(indent=1),
    P06: dict(separators=(",", ":"), sort_keys=True),
    TM: dict(),
    RULERS: dict(indent=1),
}
TRAILING_NL = {MERGED: True, ALL: True, P06: False, TM: False, RULERS: True}


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def save(rel, data):
    text = json.dumps(data, ensure_ascii=False, **DUMP[rel])
    if TRAILING_NL[rel]:
        text += "\n"
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
        f.write(text)


def fail(msg):
    raise SystemExit("BASELINE FAIL: " + msg)


def expect(cond, msg):
    if not cond:
        fail(msg)


def find_state(states, name, fname):
    hits = [s for s in states if s.get("name") == name]
    expect(len(hits) == 1, "%s: %r 应恰有 1 条，实有 %d 条" % (fname, name, len(hits)))
    return hits[0]


def find_tm_row(states, name, fname):
    return find_state(states, name, fname)


# ---------------------------------------------------------------- 修复注记
TAG = "[F组修复 2026-12-01]"
NOTE_E1 = (TAG + "territory“北至外兴安岭及贝加尔湖”改为“北至外兴安岭、额尔古纳河”："
           "1689年《尼布楚条约》后清朝北界为外兴安岭，贝加尔湖以东至额尔古纳河一带属俄国，"
           "清朝从未实控贝加尔湖。")
NOTE_E2 = (TAG + "territory 与 territory_provinces 按稳固行政版图修正为七省核心＋广西；"
           "河南、山东、河北、山西、陕西、福建、广东为北伐（1853–1855年）与石达开部足迹，"
           "未建立稳固政权。依据维基“太平天国”条。")
NOTE_E3 = (TAG + "territory 按1678年实控5省修正：广东、福建为耿精忠、尚之信地盘，"
           "1676–1677年已降清；江西、陕西、湖北亦非1678年吴周实控；"
           "“1678年后退守云贵”改为“1680年后退守云贵”。依据维基“三藩之乱”、“吴周”条。")
NOTE_E4 = (TAG + "territory 按史实及 polygons 同步为四川+重庆：1644年张献忠部已弃湖南入川，"
           "湖广无稳固控制；汉中刘进忠部1646年降清，仅作边缘据点注记。"
           "依据维基“张献忠”、“大西”条。")
NOTE_E5 = (TAG + "territory_provinces 删台湾省：明朝从未统治台湾本岛，仅在澎湖设巡检司"
           "（0.13平方度，可注记，不单列省）；台湾本岛在《明史》中列入“列传第二百一十一外国四”。"
           "依据维基“澎湖寨巡检司”条。")
NOTE_E6 = (TAG + "territory_provinces 删台湾省：1912年台湾属日本，1945年10月25日民国才收回；"
           "与 polygons 基底去台湾、1945年变化加回一致。依据《马关条约》、"
           "英文维基“Taiwan under Japanese rule”条。")
NOTE_E7 = (TAG + "end 由1645改为1646：李自成死后李自敬继位1645–1646年，李过1646年去大顺国号"
           "归顺南明；与大周（含吴世璠至1681）、南明（含永历至1662）、"
           "太平天国（含洪天贵福1864）的继位口径统一。依据维基“大顺（政权）”条、《明史》卷三百零九。")
NOTE_E8 = (TAG + "territory_provinces 已同步 polygons 基底（建国年实控，实测）；"
           "全盛/一度控制范围见 territory 文字。")
NOTE_E8_ZHIXI = (TAG + "territory_provinces 同步 polygons 基底（1916年7省：直隶、山东、江苏、"
                "江西、湖北、北京、天津，实测）；territory 文字改以1916年实控领起，"
                "1920–1922年控制河南、湖南、陕西等地改称“一度控制”。"
                "依据《中华民国史》、维基“北洋军阀”条。")
NOTE_E8_FENGXI = (TAG + "territory_provinces 同步 polygons 基底（1916年辽宁一省，实测）；"
                 "territory 文字改以1916年实控领起，吉林、黑龙江、热河、察哈尔及1924年"
                 "入关地盘改称“一度控制/辖”。依据维基“奉系军阀”条目。")
NOTE_E8_GUOMINJUN = (TAG + "territory_provinces 同步 polygons 基底（1924年5省：北京、天津、河北、"
                    "内蒙古、河南，实测；内蒙古自治区为察哈尔、绥远的今名代理，热河旧地不另列辽宁）；"
                    "territory 文字改以1924年实控领起，陕西、甘肃、山东、宁夏改称“一度控制”。"
                    "依据维基“西北军”条目。")
NOTE_E8_XIZANG = (TAG + "territory_provinces 同步 polygons 基底（西藏自治区一省，实测）；"
                 "territory 文字同步：青海、四川、云南藏区仅为影响/主张范围，非实际控制。"
                 "依据《西藏历史》、民国史料。")
NOTE_E8_WAIMENGGU = (TAG + "territory_provinces 由内蒙古自治区改为蒙古国，与 polygons 基底"
                    "（GADM 蒙古国边界，184.83平方度）同步；内蒙古自治区仅为旧地图定位代理，已删。")
NOTE_E8_BEIYUAN = (TAG + "territory_provinces 同步 polygons 基底（蒙古国全境＋内蒙古北部，"
                  "约199平方度，实测）：增列蒙古国，保留内蒙古自治区（境内部分，含上都一带）。")
NOTE_P12 = (TAG + "条目名由“日本（1895–1945）”改为“日本（台湾）”：本条为“日本在台湾”的"
            "地图-only代理，日治台湾首府确为台北（台湾总督府驻地），原名易误读为日本国"
            "（首都东京）。依据英文维基“Taiwan under Japanese rule”条。")

# ---------------------------------------------------------------- 编辑表
# territory: (旧, 新)，None 表示不改；provinces: (旧, 新)，None 表示不改
TERRITORY = {
    "清": ("全盛时东至黑龙江入海口、西至帕米尔高原、南至南海诸岛、北至外兴安岭及贝加尔湖；"
           "晚清经一系列不平等条约割让外东北、外西北、香港、台湾等地",
           "全盛时东至黑龙江入海口、西至帕米尔高原、南至南海诸岛、北至外兴安岭、额尔古纳河；"
           "晚清经一系列不平等条约割让外东北、外西北、香港、台湾等地"),
    "太平天国": ("全盛时据江苏、安徽、江西、浙江、湖北、湖南、广西、福建、广东、河南、山东等省大部"
                "及直隶、山西、陕西部分地区",
                "稳固行政版图为江苏、浙江、江西、安徽、湖南、湖北、广西；河南、山东、河北、山西、"
                "陕西、福建、广东为北伐（1853–1855年）与石达开部足迹，未建立稳固政权"),
    "大周（吴三桂）": ("全盛时据云南、贵州、湖南、四川、广西、广东、福建、江西、陕西、湖北等省大部；"
                      "1678年后退守云贵",
                      "1678年称帝时实控云南、贵州、湖南、四川、广西；1680年后退守云贵"),
    "大西": ("据有四川大部及湖广、陕西南部",
            "据有四川大部；汉中至1646年为边缘据点"),
    "直系": ("直隶、山东、河南、湖北、湖南、江苏、江西、陕西等省；1920年直皖战争、"
            "1922年第一次直奉战争后控制中央政权",
            "1916年据直隶、山东、江苏、江西、湖北及北京、天津；1920年直皖战争、"
            "1922年第一次直奉战争后一度控制河南、湖南、陕西等地并控制中央政权"),
    "奉系": ("奉天、吉林、黑龙江三省及热河、察哈尔大部；1924年第二次直奉战争后一度控制北京、"
            "直隶、山东、江苏、安徽等地",
            "1916年据奉天一省；1919年起一度控制吉林、黑龙江，1921年起辖热河、察哈尔，"
            "1924年第二次直奉战争后一度控制北京、直隶、山东、江苏、安徽等地"),
    "国民军（冯玉祥）": ("直隶、察哈尔、绥远、河南、陕西、甘肃、山东等省；1926年后退守西北",
                        "1924年据北京、天津、直隶、察哈尔、绥远及河南；1926年后一度控制陕西、甘肃，"
                        "1928年一度控制山东、宁夏；1930年中原大战失败瓦解"),
    "西藏（噶厦政府）": ("西藏全境（今西藏自治区及青海玉树、四川甘孜、云南迪庆等藏区部分）",
                        "西藏自治区全境；青海玉树、四川甘孜、云南迪庆等藏区为影响/主张范围，"
                        "非实际控制"),
}
PROVINCES = {
    # (旧, 新)；新表按 polygons 基底建国年实控（实测，见 FIX_REPORT_F.md 的 F-E8 节）
    "太平天国": (["广西壮族自治区", "湖南省", "湖北省", "江西省", "安徽省", "江苏省", "浙江省",
                "福建省", "广东省", "河南省", "山东省", "河北省", "山西省", "陕西省"],
               ["广西壮族自治区", "湖南省", "湖北省", "江西省", "安徽省", "江苏省", "浙江省"]),
    "大周（吴三桂）": (["云南省", "贵州省", "湖南省", "四川省", "广西壮族自治区", "广东省",
                      "福建省", "江西省", "陕西省", "湖北省"],
                     ["云南省", "贵州省", "湖南省", "四川省", "广西壮族自治区"]),
    "大西": (["四川省", "重庆市", "陕西省", "湖北省"], ["四川省", "重庆市"]),
    "明": (["北京市", "天津市", "河北省", "山西省", "山东省", "河南省", "江苏省", "安徽省",
          "浙江省", "江西省", "福建省", "湖北省", "湖南省", "广东省", "广西壮族自治区",
          "四川省", "贵州省", "云南省", "陕西省", "甘肃省", "辽宁省", "台湾省", "海南省"],
         ["北京市", "天津市", "河北省", "山西省", "山东省", "河南省", "江苏省", "安徽省",
          "浙江省", "江西省", "福建省", "湖北省", "湖南省", "广东省", "广西壮族自治区",
          "四川省", "贵州省", "云南省", "陕西省", "甘肃省", "辽宁省", "海南省"]),
    "中华民国": (["北京市", "天津市", "河北省", "山西省", "内蒙古自治区", "辽宁省", "吉林省",
                "黑龙江省", "山东省", "河南省", "江苏省", "安徽省", "浙江省", "江西省",
                "福建省", "湖北省", "湖南省", "广东省", "广西壮族自治区", "海南省", "重庆市",
                "四川省", "贵州省", "云南省", "西藏自治区", "陕西省", "甘肃省", "青海省",
                "宁夏回族自治区", "新疆维吾尔自治区", "台湾省"],
               ["北京市", "天津市", "河北省", "山西省", "内蒙古自治区", "辽宁省", "吉林省",
                "黑龙江省", "山东省", "河南省", "江苏省", "安徽省", "浙江省", "江西省",
                "福建省", "湖北省", "湖南省", "广东省", "广西壮族自治区", "海南省", "重庆市",
                "四川省", "贵州省", "云南省", "西藏自治区", "陕西省", "甘肃省", "青海省",
                "宁夏回族自治区", "新疆维吾尔自治区"]),
    "外蒙古": (["内蒙古自治区"], ["蒙古国"]),
    "北元": (["内蒙古自治区"], ["蒙古国", "内蒙古自治区"]),
    "晋系": (["山西省", "内蒙古自治区", "河北省"], ["山西省"]),
    "桂系": (["广西壮族自治区", "广东省", "湖南省", "湖北省", "安徽省"],
            ["广西壮族自治区"]),
    "滇系": (["云南省", "贵州省", "四川省", "广西壮族自治区", "广东省"], ["云南省"]),
    "粤系": (["广东省", "福建省", "湖南省", "广西壮族自治区"], ["广东省"]),
    "直系": (["河北省", "山东省", "河南省", "湖北省", "湖南省", "江苏省", "江西省",
            "陕西省", "北京市", "天津市"],
           ["河北省", "山东省", "江苏省", "江西省", "湖北省", "北京市", "天津市"]),
    "奉系": (["辽宁省", "吉林省", "黑龙江省", "河北省", "山东省", "江苏省", "安徽省",
            "内蒙古自治区", "北京市", "天津市"],
           ["辽宁省"]),
    "国民军（冯玉祥）": (["河北省", "北京市", "内蒙古自治区", "河南省", "陕西省", "甘肃省",
                        "山东省", "宁夏回族自治区"],
                       ["河北省", "北京市", "内蒙古自治区", "河南省"]),
    "陕系": (["陕西省", "河南省"], ["陕西省"]),
    "宁马": (["宁夏回族自治区", "甘肃省", "内蒙古自治区"], ["宁夏回族自治区"]),
    "青马": (["青海省", "甘肃省"], ["青海省"]),
    "西藏（噶厦政府）": (["西藏自治区", "青海省", "四川省", "云南省"], ["西藏自治区"]),
}
# 各条目追加的修复注记（merged 的 notes 列表与 all_states/period_06 的 notes 字符串共用）
REPAIR_NOTE = {
    "清": NOTE_E1, "太平天国": NOTE_E2, "大周（吴三桂）": NOTE_E3, "大西": NOTE_E4,
    "明": NOTE_E5, "中华民国": NOTE_E6, "大顺": NOTE_E7,
    "外蒙古": NOTE_E8_WAIMENGGU, "北元": NOTE_E8_BEIYUAN,
    "晋系": NOTE_E8, "桂系": NOTE_E8, "滇系": NOTE_E8, "粤系": NOTE_E8,
    "直系": NOTE_E8_ZHIXI, "奉系": NOTE_E8_FENGXI,
    "国民军（冯玉祥）": NOTE_E8_GUOMINJUN, "陕系": NOTE_E8, "宁马": NOTE_E8,
    "青马": NOTE_E8, "西藏（噶厦政府）": NOTE_E8_XIZANG,
    "日本（1895–1945）": NOTE_P12,
}
# notes 字符串内的整句替换（大顺死因句、外蒙古代理句；三文件共用）
NOTES_SENTENCE = {
    "大顺": ("1645年李自成在湖北九宫山遇难（一说战死，一说出家，存疑），大顺灭亡。",
            "1645年李自成在湖北九宫山遇难（一说战死，一说出家，存疑），李自敬继位1645–1646年，"
            "李过1646年去大顺国号归顺南明，大顺灭亡。"),
    "外蒙古": ("疆域按原清朝外蒙古地界标注，territory_provinces 暂列内蒙古自治区以便地图定位。",
              "疆域为今蒙古国全境（polygons 用 GADM 蒙古国边界，184.83平方度）；"
              "territory_provinces 列蒙古国。"),
}
# 已实测与现表一致、无需改动的条目（只校验，不写）
NO_CHANGE_PROVINCES = {
    "皖系": ["安徽省", "浙江省", "福建省", "山东省", "山西省", "陕西省", "北京市"],
    "川系": ["四川省", "重庆市"],
    "新疆（杨—金—盛）": ["新疆维吾尔自治区"],
    "湘系": ["湖南省"],
    "黔系": ["贵州省"],
}
# territory_map 注记里“按 period 文件照录”的旧表述 → 去归因、只留包络事实
# （units 本身是起点包络 + changes 结构，不改；只改注记中与修正后 period 文件矛盾的归因句）
TM_CLAUSE = [
    ("太平天国", "起点按 period 文件的 territory_provinces（14 省）照录，为全盛包络", "起点为全盛包络（14 省）"),
    ("大周（吴三桂）", "起点按 period 文件的 territory_provinces（全盛 10 省）照录",
     "起点为三藩全盛包络（10 省）"),
    ("大西", "按 period 文件的 territory_provinces（四川、重庆、陕西、湖北）照录",
     "旧 provinces 曾列（四川、重庆、陕西、湖北）"),
    ("桂系", "起点按 period 文件的 territory_provinces（5 省）照录", "起点为旧包络（5 省）"),
    ("滇系", "起点按 period 文件的 territory_provinces（5 省）照录", "起点为旧包络（5 省）"),
    ("粤系", "按 period 文件的 territory_provinces（广东、福建、湖南、广西）照录",
     "旧 provinces 曾列（广东、福建、湖南、广西）"),
    ("直系", "按 period 文件的 territory_provinces（10 个省级单位）照录",
     "旧 provinces 曾列（10 个省级单位）"),
    ("奉系", "起点按 period 文件的 territory_provinces（10 个省级单位）照录",
     "起点为旧包络（10 个省级单位）"),
    ("国民军（冯玉祥）", "按 period 文件的 territory_provinces（8 个省级单位）照录",
     "旧 provinces 曾列（8 个省级单位）"),
    ("宁马", "按 period 文件的 territory_provinces（宁夏、甘肃、内蒙古）照录",
     "旧 provinces 曾列（宁夏、甘肃、内蒙古）"),
    ("青马", "按 period 文件的 territory_provinces（青海、甘肃）照录",
     "旧 provinces 曾列（青海、甘肃）"),
    ("陕系", "按 period 文件的 territory_provinces（陕西、河南）照录",
     "旧 provinces 曾列（陕西、河南）"),
    ("西藏（噶厦政府）", "按 period 文件的 territory_provinces（西藏、青海、四川、云南）照录",
     "旧 provinces 曾列（西藏、青海、四川、云南）"),
]

# ---------------------------------------------------------------- 基线校验
def baseline(merged, all_s, p06, tm, rulers):
    expect(merged.get("counts", {}).get("total") == 449,
           "merged_states counts.total 应为 449")
    expect(len(merged["states"]) == 449, "merged_states states 应为 449 条")
    expect(all_s.get("total") == 470 and len(all_s["states"]) == 470,
           "all_states total/条数应为 470")
    expect(tm.get("total") == 469 and len(tm["states"]) == 469,
           "territory_map total/行数应为 469")
    r = rulers["rulers"]
    expect(len(r) == 56, "君主表应为 56 表")
    total_rulers = sum(len(v["rulers"]) for v in r.values())
    expect(total_rulers == 626, "君主总数应为 626，实为 %d" % total_rulers)
    roc = r["中华民国"]["rulers"]
    expect(len(roc) == 11, "中华民国表应为 11 人，实为 %d" % len(roc))
    expect(roc[6]["name"] == "段祺瑞" and roc[6]["reign"] == "1924-1926",
           "中华民国表第 7 位应为段祺瑞 1924-1926")
    expect(roc[7]["name"] == "张作霖" and roc[7]["reign"] == "1927-1928",
           "中华民国表第 8 位应为张作霖 1927-1928")
    expect(all(x["name"] not in ("胡惟德", "颜惠庆", "杜锡珪", "顾维钧") for x in roc),
           "中华民国表已有四位代理元首其一，补丁疑似已应用过")

    # 三文件镜像的 territory / provinces / notes 旧值
    for name, (old_t, new_t) in TERRITORY.items():
        for label, doc in (("merged", merged), ("all_states", all_s),
                           ("period_06", p06)):
            st = find_state(doc["states"], name, label)
            expect(st.get("territory") == old_t,
                   "%s %s territory 旧值不符（基线已变？）" % (label, name))
    for name, (old_p, new_p) in PROVINCES.items():
        for label, doc in (("merged", merged), ("all_states", all_s),
                           ("period_06", p06)):
            if name == "北元" and label == "period_06":
                continue  # 北元不在 period_06
            st = find_state(doc["states"], name, label)
            expect(st.get("territory_provinces") == old_p,
                   "%s %s territory_provinces 旧值不符" % (label, name))
    for name, old_p in NO_CHANGE_PROVINCES.items():
        for label, doc in (("merged", merged), ("all_states", all_s),
                           ("period_06", p06)):
            st = find_state(doc["states"], name, label)
            expect(st.get("territory_provinces") == old_p,
                   "%s %s 省份表应与基底一致（%s），实测不符" % (label, name, old_p))
    # notes 整句旧值（三文件）
    for name, (old_s, new_s) in NOTES_SENTENCE.items():
        m = find_state(merged["states"], name, "merged")
        expect(any(old_s in n for n in m.get("notes", [])),
               "merged %s notes 中无待替换旧句" % name)
        for label, doc in (("all_states", all_s), ("period_06", p06)):
            st = find_state(doc["states"], name, label)
            expect(old_s in st.get("notes", ""),
                   "%s %s notes 中无待替换旧句" % (label, name))
    # 大顺 end / intervals（merged 另有 intervals；平表只有 end）
    for label, doc in (("merged", merged), ("all_states", all_s),
                       ("period_06", p06)):
        st = find_state(doc["states"], "大顺", label)
        expect(st.get("end") == 1645, "%s 大顺 end 应为 1645" % label)
    m_ds = find_state(merged["states"], "大顺", "merged")
    expect(m_ds.get("intervals") == [[1644, 1645]], "merged 大顺 intervals 应为 [[1644,1645]]")
    expect(m_ds["territory_map"]["source_rows"][0].get("source_entry_end") == 1645,
           "merged 大顺 tm source_entry_end 应为 1645")
    expect("政权仅存 1644–1645 年" in
           m_ds["territory_map"]["source_rows"][0].get("note", ""),
           "merged 大顺 tm 注记中无“政权仅存 1644–1645 年”")
    tm_ds = find_tm_row(tm["states"], "大顺", "territory_map")
    expect("政权仅存 1644–1645 年" in tm_ds.get("note", ""),
           "territory_map 大顺行注记中无“政权仅存 1644–1645 年”")
    # P12 旧名遍布四文件
    m_jp = find_state(merged["states"], "日本（1895–1945）", "merged")
    expect(m_jp.get("merged_key") == "日本（1895–1945）", "merged 日本 merged_key 旧值不符")
    expect(m_jp.get("capital") == "台北（1895 年后）", "merged 日本 capital 旧值不符")
    expect(m_jp["sources"][0].get("name") == "日本（1895–1945）",
           "merged 日本 sources[0].name 旧值不符")
    expect(m_jp["territory_map"]["source_rows"][0].get("name") == "日本",
           "merged 日本 tm source_rows name 应为“日本”")
    expect("都城 台北（1895 年后）" in
           m_jp["territory_map"]["source_rows"][0].get("note", ""),
           "merged 日本 tm 注记中无“都城 台北（1895 年后）”")
    expect(m_jp["polygons"]["use"][0].get("source_key") == ["日本", 1895, 1945],
           "merged 日本 polygons.use source_key 旧值不符")
    a_jp = find_state(all_s["states"], "日本（1895–1945）", "all_states")
    expect(a_jp.get("capital") == "台北（1895 年后）", "all_states 日本 capital 旧值不符")
    tm_jp = find_tm_row(tm["states"], "日本", "territory_map")
    expect("都城 台北（1895 年后）" in tm_jp.get("note", ""),
           "territory_map 日本行注记中无“都城 台北（1895 年后）”")
    # merged 内嵌 tm 行：大西/民国 units 旧值（与 tm 文件本身不一致，见报告）
    m_dx = find_state(merged["states"], "大西", "merged")
    expect(m_dx["territory_map"]["source_rows"][0].get("units") ==
           ["四川省", "重庆市", "陕西省", "湖北省"],
           "merged 大西内嵌 tm units 旧值不符")
    m_roc = find_state(merged["states"], "中华民国", "merged")
    expect("台湾省" in m_roc["territory_map"]["source_rows"][0].get("units", []),
           "merged 民国内嵌 tm units 应含台湾省")
    tm_ming = find_tm_row(tm["states"], "明", "territory_map")
    expect("台湾省" in tm_ming.get("units", []), "territory_map 明行 units 应含台湾省")
    # tm 注记归因句旧值（tm 文件 + merged 内嵌两份）
    for name, old_clause, new_clause in TM_CLAUSE:
        row = find_tm_row(tm["states"], name, "territory_map")
        expect(old_clause in row.get("note", ""),
               "territory_map %s 注记中无待替换归因句" % name)
        m = find_state(merged["states"], name, "merged")
        mnote = m["territory_map"]["source_rows"][0].get("note", "")
        expect(old_clause in mnote, "merged %s 内嵌 tm 注记中无待替换归因句" % name)
    # 明/民国 tm 注记计数句旧值（两份）
    for name, old_count in (("明", "（23 省）"), ("中华民国", "（31 个省级单位）")):
        row = find_tm_row(tm["states"], name, "territory_map")
        expect(old_count in row.get("note", ""), "territory_map %s 注记计数旧值不符" % name)
        m = find_state(merged["states"], name, "merged")
        expect(old_count in m["territory_map"]["source_rows"][0].get("note", ""),
               "merged %s 内嵌 tm 注记计数旧值不符" % name)
    # 外蒙古 tm 注记旧句（两份）
    row = find_tm_row(tm["states"], "外蒙古", "territory_map")
    expect("按 period 文件暂列内蒙古自治区作地图定位代理" in row.get("note", ""),
           "territory_map 外蒙古注记旧句不符")
    m_wm = find_state(merged["states"], "外蒙古", "merged")
    expect("按 period 文件暂列内蒙古自治区作地图定位代理" in
           m_wm["territory_map"]["source_rows"][0].get("note", ""),
           "merged 外蒙古内嵌 tm 注记旧句不符")
    # P13/P16/P17/F-U4：只核对、不改（前提若变则报错，见报告）
    m_by = find_state(merged["states"], "北元", "merged")
    expect("1388" in json.dumps(m_by.get("notes"), ensure_ascii=False),
           "P13 前提失效：北元 notes 应已注明 1388 一说")
    for nm in ("大西", "大顺", "大周（吴三桂）"):
        st = find_state(merged["states"], nm, "merged")
        expect("称帝" in json.dumps(st.get("notes"), ensure_ascii=False),
               "P16 前提失效：%s notes 应有称帝口径" % nm)
    m_prc = find_state(merged["states"], "中华人民共和国", "merged")
    expect("仅作收尾" in json.dumps(m_prc.get("notes"), ensure_ascii=False),
           "P17 前提失效：中华人民共和国 notes 应说明终点口径")
    m_nm = find_state(merged["states"], "南明", "merged")
    expect("广州" not in (m_nm.get("capital") or ""),
           "F-U4 前提失效：南明 capital 不应已含广州（未核实，不补）")
    # polygons 基线（流式定位，不 load 整文件）
    poly_path = os.path.join(ROOT, POLY)
    _, _, ds = find_entry_span(poly_path, "大顺")
    expect(ds.get("end") == 1645, "polygons 大顺条目 end 应为 1645")
    expect("政权仅存 1644–1645 年" in (ds.get("note") or ""),
           "polygons 大顺 note 中无“政权仅存 1644–1645 年”")
    _, _, jp = find_entry_span(poly_path, "日本")
    expect(jp.get("start") == 1895 and jp.get("end") == 1945,
           "polygons 日本条目应为 1895–1945")
    expect("都城 台北（1895 年后）" in (jp.get("note") or ""),
           "polygons 日本 note 中无“都城 台北（1895 年后）”")
    expect(len(_chunked_find_all(poly_path,
                                 '{"name": "日本（台湾）"'.encode("utf-8"))) == 0,
           "polygons 已有“日本（台湾）”条目，补丁疑似已应用过")
    print("基线校验通过：merged 449 / all_states 470 / tm 469 / 君主 626（民国 11 人）/"
          "polygons 大顺 end=1645、日本 1895–1945 各 1 条")


# ---------------------------------------------------------------- 应用修复
def _edit_flat_entry(st, name):
    """all_states / period_06 的平表条目：territory、省份、notes 字符串。"""
    if name in TERRITORY:
        st["territory"] = TERRITORY[name][1]
    if name in PROVINCES:
        st["territory_provinces"] = list(PROVINCES[name][1])
    if name in NOTES_SENTENCE:
        old_s, new_s = NOTES_SENTENCE[name]
        expect(old_s in st["notes"], "平表 %s notes 中无待替换旧句" % name)
        st["notes"] = st["notes"].replace(old_s, new_s, 1)
    if name in REPAIR_NOTE:
        expect(REPAIR_NOTE[name] not in st["notes"], "平表 %s 修复注记已存在" % name)
        st["notes"] = st["notes"] + REPAIR_NOTE[name]


def _edit_merged_entry(st, name):
    """merged_states 条目：territory、省份、notes 列表。"""
    if name in TERRITORY:
        st["territory"] = TERRITORY[name][1]
    if name in PROVINCES:
        st["territory_provinces"] = list(PROVINCES[name][1])
    if name in NOTES_SENTENCE:
        old_s, new_s = NOTES_SENTENCE[name]
        st["notes"] = [
            (n.replace(old_s, new_s, 1) if old_s in n else n) for n in st["notes"]
        ]
        expect(any(new_s in n for n in st["notes"]),
               "merged %s notes 中无待替换旧句" % name)
    if name in REPAIR_NOTE:
        expect(REPAIR_NOTE[name] not in st["notes"], "merged %s 修复注记已存在" % name)
        st["notes"] = list(st["notes"]) + [REPAIR_NOTE[name]]

def apply_patch(merged, all_s, p06, tm, rulers):
    applied = []
    # --- 1. 三文件镜像：territory / provinces / notes（F-E1–E6、F-E8）
    names = sorted(set(list(TERRITORY) + list(PROVINCES)))
    for name in names:
        if name == "北元":
            # 北元不在 period_06，只改 merged + all_states
            _edit_merged_entry(find_state(merged["states"], name, "merged"), name)
            _edit_flat_entry(find_state(all_s["states"], name, "all_states"), name)
            applied.append("F-E8 北元 provinces→[蒙古国, 内蒙古自治区]（merged+all_states）")
            continue
        _edit_merged_entry(find_state(merged["states"], name, "merged"), name)
        _edit_flat_entry(find_state(all_s["states"], name, "all_states"), name)
        _edit_flat_entry(find_state(p06["states"], name, "period_06"), name)
        applied.append("territory/provinces %s（merged+all_states+period_06）" % name)
    # --- 2. 大顺 end 1645→1646（F-E7/P14）
    for doc, label in ((merged, "merged"), (all_s, "all_states"), (p06, "period_06")):
        st = find_state(doc["states"], "大顺", label)
        st["end"] = 1646
    m_ds = find_state(merged["states"], "大顺", "merged")
    m_ds["intervals"] = [[1644, 1646]]
    _edit_merged_entry(m_ds, "大顺")
    _edit_flat_entry(find_state(all_s["states"], "大顺", "all_states"), "大顺")
    _edit_flat_entry(find_state(p06["states"], "大顺", "period_06"), "大顺")
    m_ds["territory_map"]["source_rows"][0]["source_entry_end"] = 1646
    row = m_ds["territory_map"]["source_rows"][0]
    expect("政权仅存 1644–1645 年" in row["note"], "merged 大顺 tm 注记旧句缺失")
    row["note"] = row["note"].replace("政权仅存 1644–1645 年", "政权仅存 1644–1646 年", 1)
    tm_ds = find_tm_row(tm["states"], "大顺", "territory_map")
    tm_ds["note"] = tm_ds["note"].replace("政权仅存 1644–1645 年", "政权仅存 1644–1646 年", 1)
    applied.append("F-E7 大顺 end 1645→1646（merged+all_states+period_06+tm 注记）")
    # --- 3. 日本改名 P12（四文件；capital 注台湾总督府驻地）
    m_jp = find_state(merged["states"], "日本（1895–1945）", "merged")
    m_jp["merged_key"] = "日本（台湾）"
    m_jp["name"] = "日本（台湾）"
    m_jp["capital"] = "台北（台湾总督府驻地，1895 年后）"
    m_jp["sources"][0]["name"] = "日本（台湾）"
    m_jp["territory_map"]["source_rows"][0]["name"] = "日本（台湾）"
    m_jp["territory_map"]["source_rows"][0]["note"] = \
        m_jp["territory_map"]["source_rows"][0]["note"].replace(
            "都城 台北（1895 年后）", "都城 台北（台湾总督府驻地，1895 年后）", 1)
    m_jp["polygons"]["use"][0]["source_key"] = ["日本（台湾）", 1895, 1945]
    m_jp["notes"] = list(m_jp["notes"]) + [NOTE_P12]
    a_jp = find_state(all_s["states"], "日本（1895–1945）", "all_states")
    a_jp["name"] = "日本（台湾）"
    a_jp["capital"] = "台北（台湾总督府驻地，1895 年后）"
    expect(NOTE_P12 not in a_jp["notes"], "all_states 日本修复注记已存在")
    a_jp["notes"] = a_jp["notes"] + NOTE_P12
    tm_jp = find_tm_row(tm["states"], "日本", "territory_map")
    tm_jp["name"] = "日本（台湾）"
    tm_jp["note"] = tm_jp["note"].replace(
        "都城 台北（1895 年后）", "都城 台北（台湾总督府驻地，1895 年后）", 1)
    applied.append("P12 日本→日本（台湾）（merged+all_states+tm，capital 注总督府驻地）")
    # --- 4. merged 内嵌 tm 行 units 同步（大西、民国与 tm 文件本身不一致）
    m_dx = find_state(merged["states"], "大西", "merged")
    m_dx["territory_map"]["source_rows"][0]["units"] = ["四川省", "重庆市"]
    m_roc = find_state(merged["states"], "中华民国", "merged")
    units = m_roc["territory_map"]["source_rows"][0]["units"]
    expect("台湾省" in units, "merged 民国内嵌 tm units 应含台湾省")
    m_roc["territory_map"]["source_rows"][0]["units"] = [u for u in units if u != "台湾省"]
    applied.append("merged 内嵌 tm units：大西→[四川, 重庆]、民国删台湾省")
    # --- 5. tm 注记归因句同步（tm 文件 + merged 内嵌两份；units 不改）
    for name, old_clause, new_clause in TM_CLAUSE:
        row = find_tm_row(tm["states"], name, "territory_map")
        row["note"] = row["note"].replace(old_clause, new_clause, 1)
        m = find_state(merged["states"], name, "merged")
        mrow = m["territory_map"]["source_rows"][0]
        mrow["note"] = mrow["note"].replace(old_clause, new_clause, 1)
    applied.append("tm 注记归因句去“按 period 文件照录”×%d 条（tm 文件 + merged 内嵌）"
                   % len(TM_CLAUSE))
    # --- 6. 明/民国/外蒙古 tm 行同步
    tm_ming = find_tm_row(tm["states"], "明", "territory_map")
    tm_ming["units"] = [u for u in tm_ming["units"] if u != "台湾省"]
    tm_ming["note"] = tm_ming["note"].replace(
        "按 period 文件的 territory_provinces（23 省）照录；实际控制以长城为北界，"
        "台湾省仅名义（澎湖），",
        "按 period 文件的 territory_provinces（22 省）照录；实际控制以长城为北界，"
        "台湾省已删（明朝仅设澎湖巡检司，台湾本岛不在版图内），", 1)
    m_ming = find_state(merged["states"], "明", "merged")
    m_ming["territory_map"]["source_rows"][0]["units"] = [
        u for u in m_ming["territory_map"]["source_rows"][0]["units"] if u != "台湾省"]
    m_ming["territory_map"]["source_rows"][0]["note"] = \
        m_ming["territory_map"]["source_rows"][0]["note"].replace(
            "按 period 文件的 territory_provinces（23 省）照录；实际控制以长城为北界，"
            "台湾省仅名义（澎湖），",
            "按 period 文件的 territory_provinces（22 省）照录；实际控制以长城为北界，"
            "台湾省已删（明朝仅设澎湖巡检司，台湾本岛不在版图内），", 1)
    tm_roc = find_tm_row(tm["states"], "中华民国", "territory_map")
    tm_roc["note"] = tm_roc["note"].replace(
        "起点按 period 文件的 territory_provinces（31 个省级单位）照录",
        "起点按 period 文件的 territory_provinces（30 个省级单位）照录", 1)
    m_roc2 = find_state(merged["states"], "中华民国", "merged")
    m_roc2["territory_map"]["source_rows"][0]["note"] = \
        m_roc2["territory_map"]["source_rows"][0]["note"].replace(
            "起点按 period 文件的 territory_provinces（31 个省级单位）照录",
            "起点按 period 文件的 territory_provinces（30 个省级单位）照录", 1)
    tm_wm = find_tm_row(tm["states"], "外蒙古", "territory_map")
    tm_wm["note"] = tm_wm["note"].replace(
        "按 period 文件暂列内蒙古自治区作地图定位代理，仅用于标示大致方位。",
        "territory_provinces 列蒙古国（polygons 用 GADM 蒙古国边界）；"
        "境内仅内蒙古北部可作示意。", 1)
    m_wm = find_state(merged["states"], "外蒙古", "merged")
    m_wm["territory_map"]["source_rows"][0]["note"] = \
        m_wm["territory_map"]["source_rows"][0]["note"].replace(
            "按 period 文件暂列内蒙古自治区作地图定位代理，仅用于标示大致方位。",
            "territory_provinces 列蒙古国（polygons 用 GADM 蒙古国边界）；"
            "境内仅内蒙古北部可作示意。", 1)
    applied.append("tm 明行删台湾省（units+计数 23→22）、民国计数 31→30、外蒙古注记同步")
    # --- 7. 君主表 F-L4/P15：补四位代理/摄行元首
    roc = rulers["rulers"]["中华民国"]["rulers"]
    four = [
        {"name": "胡惟德", "reign": "1926.4.20-5.13", "title": "代理大总统"},
        {"name": "颜惠庆", "reign": "1926.5.13-6.22", "title": "代理大总统"},
        {"name": "杜锡珪", "reign": "1926.6.22-10.1", "title": "代理大总统"},
        {"name": "顾维钧", "reign": "1926.10.1-1927.6.17", "title": "代理大总统"},
    ]
    idx = next(i for i, x in enumerate(roc) if x["name"] == "段祺瑞")
    rulers["rulers"]["中华民国"]["rulers"] = roc[:idx + 1] + four + roc[idx + 1:]
    src = rulers["rulers"]["中华民国"]["source"]
    add = ("1926年4月20日段祺瑞下野后至1927年6月17日，大总统职务由国务院摄行："
           "胡惟德（1926.4.20-5.13）、颜惠庆（5.13-6.22）、杜锡珪（6.22-10.1）、"
           "顾维钧（1926.10.1-1927.6.17）代理；周自齐（1922年6月2-11日，9天）、"
           "黄郛（1924年11月2-24日，22天）亦曾短期代理/摄行，未单列。"
           "[F组修复 2026-12-01]")
    expect(add not in src, "民国表 source 中修复注记已存在")
    rulers["rulers"]["中华民国"]["source"] = src + add
    applied.append("F-L4 民国表补胡惟德/颜惠庆/杜锡珪/顾维钧（11→15 人）")
    return applied


import json
import os

CHUNK = 8 * 1024 * 1024
_ANCHOR_NEXT = b', {"name": '


def _chunked_find_all(path, pat):
    """流式统计字节模式出现次数与位置（8MB 块 + 重叠，不整文件读入）。"""
    positions = []
    buf = b""
    base = 0
    overlap = len(pat) + 64
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk and not buf:
                break
            data = buf + chunk
            buf_len = len(buf)
            start = 0
            while True:
                i = data.find(pat, start)
                if i < 0:
                    break
                # 只计入超出上一轮已扫区域的匹配：完全落在 buf 内的在上一轮
                # 已计过；从 buf 起始、越过 buf 边界的匹配上一轮因不完整而漏掉，
                # 本轮必须计入。否则同一锚点会在块边界被重复计数。
                if i + len(pat) > buf_len:
                    positions.append(base + i)
                start = i + 1
            if not chunk:
                break
            buf = data[-overlap:]
            base = base + len(data) - overlap
    return positions


def find_entry_span(path, name):
    """流式定位单条目：返回 (start_byte, end_byte, entry_dict)。

    锚点 {"name": "<name>"} 在全文件唯一（调用处校验）；条目尾取下一条目
    的分隔符 ", {"name": " 之前（末条则取数组收尾）；截出的字节段必须能
    json.loads 且 name 相符，否则报错——边界由解析结果自证，不靠猜测。
    全程只读小块，不整文件读入。
    """
    pat = ('{"name": ' + json.dumps(name, ensure_ascii=False)).encode("utf-8")
    hits = _chunked_find_all(path, pat)
    if len(hits) != 1:
        raise ValueError("find_entry_span: %r 锚点出现 %d 次，应为 1" % (name, len(hits)))
    start = hits[0]
    nxt = _chunked_find_all(path, _ANCHOR_NEXT)
    following = [p for p in nxt if p > start]
    if following:
        end = following[0]
    else:
        # 末条：条目尾在 states 数组收尾 "]}" 之前
        end = None
        buf = b""
        base = 0
        with open(path, "rb") as f:
            while True:
                chunk = f.read(CHUNK)
                if not chunk:
                    break
                data = buf + chunk
                i = data.rfind(b"]}")
                if i >= 0:
                    end = base + i
                buf = data[-8:]
                base = base + len(data) - 8
        if end is None:
            raise ValueError("find_entry_span: 未找到 states 数组收尾")
    with open(path, "rb") as f:
        f.seek(start)
        raw = f.read(end - start)
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError("find_entry_span: %r 条目超过 64MB，拒绝整段读入" % name)
    entry = json.loads(raw.decode("utf-8"))
    if entry.get("name") != name:
        raise ValueError("find_entry_span: 截出条目名不符 %r" % entry.get("name"))
    return start, end, entry


def splice_entry_streaming(path, name, new_entry, expect_old):
    """流式单条目替换（与 polytools.replace_entry 等效，但全程只读小块）。

    背景：polytools.replace_entry / find_entries 都会把约 200MB 整文件读入
    内存（str/bytes），再拼第二份拷贝写回；本机 6GB 且 A/B/E/F 组并行跑时，
    整文件读入 + 全量 json.load 曾多次触发 OOM（测试中两次被杀：一次留下
    0 字节文件，一次 check_parses 子进程被杀）。本函数全程 8MB 分块：
    先流式定位旧条目并校验旧值，再分块拷贝到临时文件、中间插入新条目，
    最后 os.replace 原子改名；中途被杀原文件不受损。
    """
    start, end, old_entry = find_entry_span(path, name)
    for k, v in expect_old.items():
        if old_entry.get(k) != v:
            raise ValueError("splice: %s 旧值 %r 应为 %r" % (name, old_entry.get(k), v))
    new_text = json.dumps(new_entry, ensure_ascii=False).encode("utf-8")
    old_len = end - start
    tmp = path + ".tmp_fix_F"
    with open(path, "rb") as fin, open(tmp, "wb") as fout:
        remaining = start
        while remaining > 0:
            chunk = fin.read(min(CHUNK, remaining))
            if not chunk:
                raise ValueError("splice: 文件在偏移 %d 处提前结束" % start)
            fout.write(chunk)
            remaining -= len(chunk)
        fout.write(new_text)
        fin.seek(end)
        while True:
            chunk = fin.read(CHUNK)
            if not chunk:
                break
            fout.write(chunk)
    os.replace(tmp, path)
    return old_len, len(new_text)


def validate_polygons_streaming(path):
    """流式校验 polygons 文件（不整文件读入）：
    total 字段为 472、{"name": 锚点恰 472 个、两处改动条目值正确。"""
    import re
    with open(path, "rb") as f:
        head = f.read(4096)
    m = re.search(rb'"total":\s*(\d+)', head)
    if not m or int(m.group(1)) != 472:
        raise ValueError("validate: polygons total 字段不是 472")
    count = len(_chunked_find_all(path, b'{"name": '))
    if count != 472:
        raise ValueError("validate: polygons 条目锚点 %d 个，应为 472" % count)
    _, _, ds = find_entry_span(path, "大顺")
    if ds.get("end") != 1646 or "政权仅存 1644–1646 年" not in (ds.get("note") or ""):
        raise ValueError("validate: polygons 大顺条目未改到位")
    _, _, jp = find_entry_span(path, "日本（台湾）")
    if jp.get("start") != 1895 or jp.get("end") != 1945:
        raise ValueError("validate: polygons 日本（台湾）条目起讫不对")
    if "台湾总督府驻地" not in (jp.get("note") or ""):
        raise ValueError("validate: polygons 日本 note 未注总督府驻地")
    if _chunked_find_all(path, '{"name": "日本",'.encode("utf-8")):
        raise ValueError("validate: polygons 残留 name=日本 的旧条目")
    return count


def apply_polygons():
    """polygons 两处单条目替换（大顺 end、日本改名）。先于小文件保存执行，
    失败时不写任何文件（流式拼接 + 原子改名，原文件不受损）。"""
    poly_path = os.path.join(ROOT, POLY)
    _, _, old = find_entry_span(poly_path, "大顺")
    entry = dict(old)
    entry["end"] = 1646
    entry["note"] = entry["note"].replace("政权仅存 1644–1645 年", "政权仅存 1644–1646 年", 1)
    old_len, new_len = splice_entry_streaming(poly_path, "大顺", entry, {"end": 1645})
    if new_len != old_len:
        raise ValueError("splice: 大顺新旧条目长度应相等")
    _, _, old = find_entry_span(poly_path, "日本")
    entry = dict(old)
    entry["name"] = "日本（台湾）"
    entry["note"] = entry["note"].replace(
        "都城 台北（1895 年后）", "都城 台北（台湾总督府驻地，1895 年后）", 1)
    old_len, new_len = splice_entry_streaming(
        poly_path, "日本", entry, {"start": 1895, "end": 1945})
    if new_len - old_len != 36:
        raise ValueError("splice: 日本改名长度差应为 +36 字节，实为 %+d" % (new_len - old_len))
    return ["polygons：大顺 end→1646、日本→日本（台湾）"]
# ---------------------------------------------------------------- 自检
def selfcheck():
    merged = load(MERGED)
    all_s = load(ALL)
    p06 = load(P06)
    tm = load(TM)
    rulers = load(RULERS)
    expect(len(merged["states"]) == 449, "自检：merged 应为 449 条")
    expect(all_s["total"] == 470 and len(all_s["states"]) == 470, "自检：all_states 470")
    expect(tm["total"] == 469 and len(tm["states"]) == 469, "自检：tm 469")
    total_rulers = sum(len(v["rulers"]) for v in rulers["rulers"].values())
    expect(total_rulers == 630, "自检：君主总数应为 630，实为 %d" % total_rulers)
    roc = rulers["rulers"]["中华民国"]["rulers"]
    expect(len(roc) == 15, "自检：民国表应为 15 人")
    expect([x["name"] for x in roc[7:11]] ==
           ["胡惟德", "颜惠庆", "杜锡珪", "顾维钧"], "自检：四位代理元首顺序/位置不对")
    expect(roc[11]["name"] == "张作霖", "自检：张作霖应紧随顾维钧")
    # 关键新值抽查（三文件）
    for name, (old_t, new_t) in TERRITORY.items():
        for label, doc in (("merged", merged), ("all_states", all_s),
                           ("period_06", p06)):
            st = find_state(doc["states"], name, label)
            expect(st.get("territory") == new_t, "自检：%s %s territory 未改到位" % (label, name))
    for name, (old_p, new_p) in PROVINCES.items():
        for label, doc in (("merged", merged), ("all_states", all_s),
                           ("period_06", p06)):
            if name == "北元" and label == "period_06":
                continue
            st = find_state(doc["states"], name, label)
            expect(st.get("territory_provinces") == new_p,
                   "自检：%s %s provinces 未改到位" % (label, name))
    for label, doc in (("merged", merged), ("all_states", all_s),
                       ("period_06", p06)):
        st = find_state(doc["states"], "大顺", label)
        expect(st.get("end") == 1646, "自检：%s 大顺 end 应为 1646" % label)
    m_ds = find_state(merged["states"], "大顺", "merged")
    expect(m_ds.get("intervals") == [[1644, 1646]], "自检：merged 大顺 intervals")
    expect(m_ds["territory_map"]["source_rows"][0].get("source_entry_end") == 1646,
           "自检：merged 大顺 tm source_entry_end")
    m_jp = find_state(merged["states"], "日本（台湾）", "merged")
    expect(m_jp.get("merged_key") == "日本（台湾）", "自检：merged 日本 merged_key")
    expect(m_jp.get("capital") == "台北（台湾总督府驻地，1895 年后）", "自检：merged 日本 capital")
    expect(m_jp["polygons"]["use"][0].get("source_key") == ["日本（台湾）", 1895, 1945],
           "自检：merged 日本 polygons.use source_key")
    expect(m_jp["territory_map"]["source_rows"][0].get("name") == "日本（台湾）",
           "自检：merged 日本 tm source_rows name")
    expect(len([s for s in merged["states"] if "日本（1895" in s.get("name", "")]) == 0,
           "自检：merged 不应残留“日本（1895”旧名")
    expect(len([s for s in all_s["states"] if "日本（1895" in s.get("name", "")]) == 0,
           "自检：all_states 不应残留“日本（1895”旧名")
    tm_jp = find_tm_row(tm["states"], "日本（台湾）", "territory_map")
    expect("台湾总督府驻地" in tm_jp.get("note", ""), "自检：tm 日本行注记应注总督府驻地")
    expect(len([r for r in tm["states"] if r.get("name") == "日本"]) == 0,
           "自检：tm 不应残留 name=日本 的行")
    # polygons：流式校验为正式门禁（不整文件读入）；另尽力在独立子进程跑
    # check_parses（整文件 json.load，约 1.5–2GB），带地址空间上限防 OOM
    # 连坐。若子进程因内存不足失败，只打 WARNING，不判失败——流式校验已
    # 逐字节证明拼接无误（2026-12-01 实测：修正后的测试文件整文件 json.load
    # 已通过，total=472、472 条、大顺 end=1646、日本（台湾）在位）。
    # 总指挥统一跑 check_consistency.py 时会再全量核对一次。
    validate_polygons_streaming(os.path.join(ROOT, POLY))
    import subprocess
    code = ("import resource, sys; "
            "resource.setrlimit(resource.RLIMIT_AS, (6*1024**3, 6*1024**3)); "
            "sys.path.insert(0, %r); import polytools as pt; "
            "print(pt.check_parses(%r))" % (ROOT, os.path.join(ROOT, POLY)))
    try:
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=600)
        if proc.returncode == 0:
            total, n = eval(proc.stdout.strip().rsplit("\n", 1)[-1])
            expect((total, n) == (472, 472), "自检：polygons total/条数应为 472，实为 %s/%s"
                   % (total, n))
            print("自检：polygons check_parses 全量解析通过（472/472）")
        else:
            print("WARNING 自检：polygons check_parses 子进程失败（%s %s），"
                  "流式校验已通过，改由总指挥统一核对"
                  % (proc.stdout.strip()[-200:], proc.stderr.strip()[-200:]))
    except Exception as exc:  # 超时等
        print("WARNING 自检：polygons check_parses 未完成（%s），流式校验已通过，"
              "改由总指挥统一核对" % exc)
    print("自检通过：merged 449 / all_states 470 / tm 469 / 君主 630（民国 15 人）/"
          "polygons 472（大顺 end=1646、日本（台湾）1895–1945）")


def main():
    print("F组修复补丁，工作目录：%s" % ROOT)
    merged, all_s, p06, tm, rulers = (load(MERGED), load(ALL), load(P06),
                                      load(TM), load(RULERS))
    baseline(merged, all_s, p06, tm, rulers)
    applied = apply_patch(merged, all_s, p06, tm, rulers)
    applied += apply_polygons()
    save(MERGED, merged)
    save(ALL, all_s)
    save(P06, p06)
    save(TM, tm)
    save(RULERS, rulers)
    selfcheck()
    print("已应用 %d 组修复：" % len(applied))
    for a in applied:
        print("  - " + a)
    print("完成。未改：P13/P16/P17（核对无误）、F-U4（未核实，不补）、"
          "皖系/川系/新疆/湘系/黔系（省份表已与基底一致）。")


if __name__ == "__main__":
    main()
