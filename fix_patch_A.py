#!/usr/bin/env python3
"""A组（先秦）修复补丁 — 中国5000年历史视频。

依据：AUDIT_CHRONICLE_A_XIANQIN.md（全文引文）与
AUDIT_CHRONICLE_SYNTHESIS.md §1（A-D1–D4）、§2.1（A-L1–L11）、
§3.1（A组错了26条）、§5（P2/P3/P4）、§4.1（A-U1–U12）。
只读核对已完成，用户已定按意见修。本脚本由总指挥在正式文件上运行一次。

用法：python3 fix_patch_A.py [--root DIR]   （默认 DIR = 本脚本所在目录）
测试：先把要改的文件拷到 /tmp/fix_A/ 下跑本脚本（--root /tmp/fix_A），
      验证通过后再由总指挥在正式文件上跑。不要在正式文件上试跑。

纪律：
- 本脚本只改：merged_states.json、dataset/all_states.json、
  dataset/territory_map.json、dataset/state_polygons.json、
  full_events_verified.json、full_rulers.json、
  dataset/period_01_ancient.json、dataset/period_02_zhou_spring_autumn.json、
  dataset/period_03_warring_qin_han.json。
  不碰 AUDIT_*、RULES.md、skill 文件、timeline_engine.py、territories.py、
  gen_full_config.py、full_video_v1_config.json。不渲染，不推 GitHub。
- 三处镜像同步（总指挥补充，F 组发现）：同一国家 datum 在 merged /
  all_states / period_* 三处镜像；merged 由 all_states 派生
  （build_merged_states.py），period 文件提供 sources[].period_file。
  每一处改动必须三处同步（name/start/end/founder/capital/territory/
  territory_provinces/region/notes），新增国家在对应 period 文件加行，
  删除的同步删除，否则一次重建即回退。自检含 period 同步校验
  （计数 79/153/56、三处 (name,start,end) 残差 31/2、merged sources 全解析）。
  例外：犬戎无 period 分期行（build 脚本将其作 merged-only 增补），不另立行；
  吴/卫/越/秦/巴/蜀的 period 切片行保持自身起讫（来源记录），只同步注记。
- state_polygons.json（200MB 单行 JSON）绝不 json.load 整文件：只经
  polytools.py（find/replace/append/delete）逐条改；自检时
  polytools.check_parses 做一次全量解析（一次进程内只跑一次）。
- 县级几何只用 bigfix_lib.counties_union（counties/ 县级数据 + shapely
  求并），一次只算一个国家，算完释放引用。
- 基线校验：merged 449 / all_states 470 / territory_map 469 /
  polygons 472 / period_01 81 / period_02 163 / period_03 56；
  基线不对报错退出。重复运行会因基线已变而拒绝（防重入）。
- 不编年份：报告里没有给出新值的，一律只注“约数/占位，待考”，
  并列入 FIX_REPORT_A.md 的未修复清单。
- 引擎语义（已实测 territories.py _full_video_data）：
  渲染按 merged_states.json 的 polygons.use 取几何：applies_to 定年份，
  source_key (name,start,end) 查 polygon 条目；polygon 条目自身的
  start/end 只是查找键。因此双切片国家（卫/越/秦/楚/巴/蜀/薛/费）
  的“polygon 起讫与 merged 不一致”，本质是条目键与 merged 跨度的
  对齐问题——本补丁统一键，不改已正确的渲染几何；
  秦/越的基底“年代错位”经核查是误读（见 FIX_REPORT_A.md E-国家9/10），
  其 -770..-476 / -510..-476 年段各自由前一片的递进变化覆盖，
  本补丁不改几何，只补注记并删越前一片中已失效的 -473 变化
  （该变化在 applies_to [-2000,-476] 之外，引擎报 warning）。
"""
import argparse
import gc
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import polytools as pt  # noqa: E402
import bigfix_lib as bl  # noqa: E402
from shapely.geometry import mapping  # noqa: E402

AUDIT = "AUDIT_CHRONICLE_A_XIANQIN.md"
MARK = "2026-12-01先秦核对"

# ---------------------------------------------------------------- baseline
EXPECTED = {"merged": 449, "all": 470, "tm": 469, "polygons": 472}

QING22 = ["栾氏", "狐氏", "韩氏", "荀氏", "羊舌氏", "赵氏", "魏氏",
          "先氏", "原氏", "柏氏", "祁氏", "箕氏", "续氏", "胥氏",
          "董氏", "郤氏", "中行氏", "籍氏", "张氏", "智氏", "范氏", "步氏"]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_indent1(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def save_compact(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def find_merged(merged, name):
    hits = [s for s in merged["states"] if s["name"] == name]
    if len(hits) != 1:
        raise KeyError("merged %s: %d hits" % (name, len(hits)))
    return hits[0]


def find_all(allst, name, start=None, end=None):
    hits = [s for s in allst["states"] if s["name"] == name
            and (start is None or s["start"] == start)
            and (end is None or s["end"] == end)]
    return hits


def find_tm(tm, name, start=None):
    hits = [s for s in tm["states"] if s["name"] == name
            and (start is None or s["start"] == start)]
    return hits


def del_one(lst, name, label):
    before = len(lst)
    lst[:] = [s for s in lst if s["name"] != name]
    if len(lst) != before - 1:
        raise KeyError("%s: delete %s removed %d (want 1)"
                       % (label, name, before - len(lst)))


def has_marker(notes, marker):
    if isinstance(notes, str):
        return marker in notes
    return any(marker in n for n in (notes or []))


def add_note(notes, text):
    """Append a note to a merged row's notes list (idempotent by MARK)."""
    if has_marker(notes, text[:24]):
        return False
    notes.append(text)
    return True


# ---------------------------------------------------------------- new-state specs
# 每个新国家：merged 行 + all_states 行 + territory_map 行 + polygon 几何。
# start/end 均为报告给出的确考值；无确考的按报告建议取占位并在 notes 中明言。
NEW_STATES = [
    dict(name="毛国", start=-1046, end=-476, founder="毛公（文王子）",
         capital="今河南焦作市修武县西（毛城）",
         territory="今河南焦作修武一带", provinces=["河南省"], region="北",
         units=["修武县"],
         note=(MARK + "（A-L1）新增。毛国，文之昭十六国之一（《左传·僖公二十四年》："
               "“管、蔡、郕、霍、鲁、卫、毛、聃、郜、雍、曹、滕、毕、原、酆、郇，文之昭也”）；"
               "杜预注：毛国在河内山阳县西（今河南焦作修武一带）。毛公为周王室卿士。"
               "始年-1046为西周初分封约数；终年无确考，-476为春秋末占位，待考。"),
         tm_note="杜预注毛国在河内山阳县西，今河南焦作修武一带；约，以都城为准。"),
    dict(name="毕国", start=-1046, end=-476, founder="毕公高",
         capital="今陕西咸阳市渭城区（毕原）",
         territory="今陕西咸阳一带", provinces=["陕西省"], region="北",
         units=["渭城区"],
         note=(MARK + "（A-L2）新增。毕国，文之昭十六国之一（《左传·僖公二十四年》同引文）；"
               "杜预注：毕国在长安县西北（今陕西西安西北/咸阳一带）；毕公高为武王功臣"
               "（《史记·魏世家》：'魏之先，毕公高之后也'）。"
               "始年-1046为西周初分封约数；终年无确考，-476为春秋末占位，待考。"),
         tm_note="杜预注毕国在长安县西北，今陕西咸阳一带，取渭城区为代表，待考。"),
    dict(name="酆国", start=-1046, end=-476, founder="酆君（姬姓，名不详）",
         capital="今陕西西安市鄠邑区东（酆邑）",
         territory="今陕西西安鄠邑一带", provinces=["陕西省"], region="北",
         units=["鄠邑区"],
         note=(MARK + "（A-L3）新增。酆国（丰国），文之昭十六国之一（《左传·僖公二十四年》同引文）；"
               "杜预注：酆国在始平鄠县东（今陕西户县东）；文王作丰邑"
               "（《史记·周本纪》：'文王伐崇、密须、犬夷，大作丰邑'）。"
               "始年-1046为西周初分封约数；终年无确考，-476为春秋末占位，待考。"),
         tm_note="杜预注酆国在始平鄠县东，今陕西户县东；约，以都城为准。"),
    dict(name="茅国", start=-1046, end=-476, founder="茅君（周公之后，名不详）",
         capital="今山东金乡县（茅乡）",
         territory="今山东金乡/巨野一带", provinces=["山东省"], region="北",
         units=["金乡县"],
         note=(MARK + "（A-L4）新增。茅国，周公之胤六国之一（《左传·僖公二十四年》："
               "“凡、蒋、邢、茅、胙、祭，周公之胤也”）；杜预注：高平昌邑县西有茅乡"
               "（今山东金乡/巨野一带）。"
               "始年-1046为西周初分封约数；终年无确考，-476为春秋末占位，待考。"),
         tm_note="杜预注高平昌邑县西有茅乡，今山东金乡/巨野一带；约，以都城为准。"),
    dict(name="邗国", start=-1046, end=-771, founder="邗君（武王子，名不详）",
         capital="邗城（今河南沁阳市西北）",
         territory="今河南沁阳一带", provinces=["河南省"], region="北",
         units=["沁阳市"],
         note=(MARK + "（A-L5）新增。邗国，武之穆四国之一（《左传·僖公二十四年》："
               "“邗、晋、应、韩，武之穆也”）；杜预注：河内野王县西北有邗城（今河南沁阳西北）。"
               "终年无确考，当为春秋前并于晋；取-771（西周末）为占位上限，待考。"
               "始年-1046为西周初分封约数。"),
         tm_note="杜预注河内野王县西北有邗城，今河南沁阳西北；约，以都城为准。"),
    dict(name="阳国", start=-1046, end=-660, founder="阳君（名不详）",
         capital="今山东沂水县（阳城）",
         territory="今山东沂水/沂南一带", provinces=["山东省"], region="北",
         units=["沂水县"],
         note=(MARK + "（A-L6）新增。阳国，东夷小国；《春秋·闵公二年》：'齐人迁阳'；"
               "《左传·闵公二年》记齐桓公迁阳人而取其地，前660年齐灭阳。"
               "都今山东沂水/沂南一带，取沂水县为代表，待考。"
               "始年-1046为西周初分封约数。"),
         tm_note="都今山东沂水/沂南一带，取沂水县为代表，待考。"),
    dict(name="孤竹国", start=-1600, end=-660, founder="孤竹君（墨胎氏）",
         capital="今河北卢龙县（孤竹城）",
         territory="今河北卢龙一带（活动范围西至唐山、北达凌源朝阳、东抵葫芦岛）",
         provinces=["河北省"], region="北",
         units=["卢龙县"],
         note=(MARK + "（A-L7）新增。孤竹国，商代诸侯（甲骨文作'竹侯'，《史记·伯夷列传》孤竹君）；"
               "《史记·齐太公世家》：齐桓公'北伐山戎，刜令支，斩孤竹而南归'，前660年齐桓公灭孤竹。"
               "始年约-1600为商代传说系年；都今河北卢龙一带，几何仅取都城卢龙县为代表"
               "（活动范围西至唐山、北达凌源朝阳、东抵葫芦岛，县级约数，待考）。"),
         tm_note="都今河北卢龙一带，仅取都城卢龙县为代表；活动范围西至唐山、北达凌源朝阳、东抵葫芦岛，待考。"),
    dict(name="令支国", start=-1600, end=-660, founder="令支君（名不详）",
         capital="今河北迁安市西（令支城）",
         territory="今河北迁安一带", provinces=["河北省"], region="北",
         units=["迁安市"],
         note=(MARK + "（A-L8）新增。令支国（离支），与孤竹同灭于齐桓公"
               "（《史记·齐太公世家》'刜令支，斩孤竹'并列二国，前660年）；都今河北迁安西。"
               "始年无确考，与孤竹同为商代诸侯，取约-1600为传说系年占位，待考。"),
         tm_note="都今河北迁安西；约，以都城为准。"),
    dict(name="无终国", start=-1046, end=-476, founder="无终子（山戎，名不详）",
         capital="无终山（今河北迁安燕山一带）",
         territory="今河北迁安一带", provinces=["河北省"], region="北",
         units=["迁安市"],
         note=(MARK + "（A-L9）新增。无终国，山戎所建之国，都无终山（今河北迁安燕山一带）；"
               "《史记·齐太公世家》齐桓公伐山戎攻克无终山；《左传·昭公十五年》记无终子。"
               "起讫无确考：始年-1046为西周初约数，终年-476为春秋末占位，待考。"
               "县级几何取迁安市，与令支国同县重叠，属县级精度约数（两国分处迁安东西，县级无法区分）。"),
         tm_note="都无终山，今河北迁安燕山一带；与令支国同县重叠，县级精度约数，待考。"),
    dict(name="陆浑之戎", start=-638, end=-525, founder="陆浑子（允姓之戎，名不详）",
         capital="伊川（今河南洛阳伊川县）",
         territory="今河南洛阳伊川一带", provinces=["河南省"], region="北",
         units=["伊川县"],
         note=(MARK + "（A-L10）新增。陆浑之戎，允姓之戎分支，原活动于秦晋西北，"
               "前638年秦晋迁之于伊川（今河南洛阳伊川县）；《春秋·昭公十七年》："
               "'晋荀吴帅师灭陆浑之戎'；《左传·昭公十七年》：'八月，晋荀吴帅师灭陆浑之戎……陆浑子奔楚'，"
               "前525年晋灭陆浑。始年取前638年迁伊川为约数（此前在秦晋西北，始建年无确考）。"),
         tm_note="前638年迁于伊川，今河南洛阳伊川县；约，以都城为准。"),
    dict(name="赖国", start=-1046, end=-538, founder="赖子（名不详）",
         capital="今河南信阳息县东北（赖亭/褒信）",
         territory="今河南息县一带", provinces=["河南省"], region="北",
         units=["息县"],
         note=(MARK + "（A-L11）新增。赖国（息县），《春秋·昭公四年》：'遂灭赖'；"
               "《左传·昭公四年》：'遂以诸侯灭赖。赖子面缚衔璧，士袒，舆榇从之，造于中军'，"
               "前538年楚灵王灭赖。都今河南息县东北（褒信有赖亭，《通志·氏族略》）。"
               "与随州厉国（厉山）为二国，厉/赖古音通假致混，本条单立息县赖国（见 A-E-国家5）。"
               "始年-1046为西周初分封约数。"),
         tm_note="都今河南息县东北（褒信有赖亭）；与随州厉国为二国，勿混。"),
]


def merged_row(spec, period_file=None):
    return {
        "merged_key": spec["name"], "name": spec["name"],
        "start": spec["start"], "end": spec["end"],
        "intervals": [[spec["start"], spec["end"]]],
        "kind": "map-only", "in_video_range": True,
        "founder": spec["founder"], "capital": spec["capital"],
        "territory": spec["territory"],
        "territory_provinces": list(spec["provinces"]),
        "region": spec["region"],
        "sources": [{"name": spec["name"], "start": spec["start"],
                     "end": spec["end"], "period_file": period_file}]
                    if period_file else [],
        "notes": ["单一条目，无合并。" + spec["note"]],
        "ruling": None,
        "territory_map": {
            "coverage": "full",
            "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
            "source_rows": [{
                "name": spec["name"], "start": spec["start"],
                "source_entry_end": spec["end"], "kind": "counties",
                "units": list(spec["units"]), "note": spec["tm_note"]}]},
        "polygons": {
            "combine": "single entry: base + changes as-is.",
            "use": [{"source_key": [spec["name"], spec["start"], spec["end"]],
                     "applies_to": [spec["start"], spec["end"]],
                     "role": "base + changes as-is",
                     "changes_used": [], "changes_ignored": []}],
            "notes": []},
    }


def all_row(spec):
    return {"name": spec["name"], "start": spec["start"], "end": spec["end"],
            "founder": spec["founder"], "capital": spec["capital"],
            "territory": spec["territory"],
            "territory_provinces": list(spec["provinces"]),
            "region": spec["region"], "notes": spec["note"]}


def tm_row(spec):
    return {"name": spec["name"], "start": spec["start"], "kind": "counties",
            "units": list(spec["units"]), "note": spec["tm_note"]}


# ---------------------------------------------------------------- helpers 2
def poly_use_entry(name, start, end, applies_to, role, changes_used=None,
                   changes_ignored=None):
    return {"source_key": [name, start, end], "applies_to": list(applies_to),
            "role": role, "changes_used": list(changes_used or []),
            "changes_ignored": list(changes_ignored or [])}


def check_baseline(root, merged, allst, tm, poly_path, per):
    if len(merged["states"]) != EXPECTED["merged"]:
        raise SystemExit("基线错误：merged_states %d 行（期望 %d）"
                         % (len(merged["states"]), EXPECTED["merged"]))
    if merged["counts"].get("total") != EXPECTED["merged"]:
        raise SystemExit("基线错误：merged counts.total 不是 449")
    if allst.get("total") != EXPECTED["all"] or len(allst["states"]) != EXPECTED["all"]:
        raise SystemExit("基线错误：all_states total 不是 470")
    if tm.get("total") != EXPECTED["tm"] or len(tm["states"]) != EXPECTED["tm"]:
        raise SystemExit("基线错误：territory_map total 不是 469")
    for fname, want in PERIOD_BASELINE.items():
        if len(per[fname]["states"]) != want:
            raise SystemExit("基线错误：%s %d 行（期望 %d）"
                             % (fname, len(per[fname]["states"]), want))
    with open(poly_path, encoding="utf-8") as f:
        head = f.read(400)
    m = re.search(r'"total":\s*(\d+)', head)
    if not m or int(m.group(1)) != EXPECTED["polygons"]:
        raise SystemExit("基线错误：state_polygons total 不是 472")
    # 关键分期行存在性（(name,start,end) 与 all_states 一致）
    for fname, name, a, b in [
            (P01, "东夷（九夷）", -2600, -1046),
            (P01, "其他甲骨文所见方国（未定位）", -1250, -1046),
            (P01, "商朝", -1600, -1046),
            (P02, "邾国", -1046, -476),
            (P02, "虢国", -1046, -655),
            (P02, "厉国", -1046, -538),
            (P02, "楚国", -1046, -476),
            (P02, "薛国", -1046, -476),
            (P02, "晋国", -1033, -476),
            (P02, "吴国", -1096, -476),
            (P02, "卫国", -1040, -476),
            (P02, "越国", -2000, -476),
            (P02, "巴国", -1046, -476),
            (P02, "蜀国", -1046, -476),
            (P02, "秦国", -900, -476),
            (P02, "费国", -1046, -476),
            (P03, "邹国", -1046, -281),
            (P03, "楚国", -1046, -223),
            (P03, "薛国", -2000, -327),
            (P03, "赵国", -403, -222),
            (P03, "卫国", -1046, -209),
            (P03, "越国", -510, -334),
            (P03, "巴国", -1000, -316),
            (P03, "蜀国", -1000, -316),
            (P03, "秦国", -770, -221),
            (P03, "费国", -350, -249)]:
        if len(find_per(per, fname, name, a, b)) != 1:
            raise SystemExit("基线错误：%s 缺 %s (%s,%s)" % (fname, name, a, b))
    for nm in QING22:
        if len(find_per(per, P02, nm)) != 1:
            raise SystemExit("基线错误：period_02 缺晋卿族 %s" % nm)
    # 关键行存在性
    for nm in ["楚国", "晋国", "邾国", "邹国", "虢国", "厉国", "商朝",
               "吴国", "越国", "赵国", "卫国", "秦国", "薛国", "费国",
               "巴国", "蜀国", "犬戎", "东夷（九夷）",
               "其他甲骨文所见方国（未定位）"] + QING22:
        find_merged(merged, nm)
    # 新名不得已存在
    for spec in NEW_STATES:
        if any(s["name"] == spec["name"] for s in merged["states"]):
            raise SystemExit("基线错误：%s 已存在" % spec["name"])
    for nm in ["邾国/邹国", "东虢", "西虢/南虢", "北虢", "小虢"]:
        if any(s["name"] == nm for s in merged["states"]):
            raise SystemExit("基线错误：%s 已存在" % nm)
    print("[基线] merged 449 / all_states 470 / territory_map 469 / polygons 472 / "
          "period 81+163+56=441，OK")


# ---------------------------------------------------------------- events + rulers
def fix_events(events):
    kys = events["key_years"]
    seg1046 = next(s for s in kys if s["year"] == -1046)
    if any(s["year"] == -1042 for s in kys):
        raise SystemExit("-1042 段已存在，拒绝重入")
    # A-E-事件1：楚封于成王时（约-1042），建国事件移出 -1046 段单立
    before = len(seg1046["events"])
    seg1046["events"] = [e for e in seg1046["events"]
                         if not (e.get("type") == "founding"
                                 and e.get("state") == "楚国")]
    assert len(seg1046["events"]) == before - 1, "楚 founding 事件未找到"
    seg1046["highlight"] = [h for h in seg1046["highlight"] if h != "楚国"]
    seg1046["notes"] = ("Case B：周武王灭商（牧野之战）同年建立西周，并分封诸侯："
                        "姜尚封齐、召公奭封燕。同年2个建国事件，介绍合写一行。"
                        "楚为周成王时所封（约前1042年），已移至-1042段单立，"
                        "不在此处合写。见 " + AUDIT + " §3 E-事件1。")
    seg1042 = {"year": -1042, "year_label": "公元前1042年",
               "events": [{"type": "founding", "state": "楚国", "actor": "熊绎"}],
               "intro": "公元前1042年周成王封熊绎于楚",
               "highlight": ["楚国"], "ruler_panel": "楚国",
               "ruler_panel_note": "",
               "notes": "《史记·楚世家》：熊绎当周成王之时封于楚蛮，居丹阳。"
                        "约前1042年（成王时），不在武王克商之年；"
                        "原-1046段合写已拆出单立。见 " + AUDIT + " §3 E-事件1。"}
    kys.append(seg1042)
    kys.sort(key=lambda s: s["year"])
    # A-E-事件2：-256 段 events 数组 fall 东周 -> fall 西周国（与已改 intro 一致）
    seg256 = next(s for s in kys if s["year"] == -256)
    falls = [e for e in seg256["events"] if e.get("type") == "fall"]
    assert len(falls) == 1 and falls[0].get("state") == "东周", \
        "-256 fall 事件不是东周：%r" % (falls,)
    falls[0]["state"] = "西周国"
    seg256["notes"] = (seg256["notes"] + " 2026-12-01先秦核对（A-E-事件2）："
                       "events 数组 fall 东周改为 fall 西周国——前256年秦灭的是西周国，"
                       "东周国存续至前249年；与已改 intro 一致。")
    # scope：段数 73 -> 74；事件总数不变（楚 founding 只是移段）；时长 303 -> 307 秒
    sc = events["scope"]
    assert sc["key_years"] == 73 and sc["events"] == 113, sc
    sc["key_years"] = 74
    sc["duration_seconds"] = 307
    sc["total_duration_s"] = 307
    sc["engine_frames"] = 7104
    sc["total_frames"] = 7368
    print("[事件] -1046 楚 founding 移至新 -1042 段；-256 fall 东周->西周国；"
          "段数 73->74，时长 303->307 秒")


def fix_rulers(rulers):
    r = rulers["rulers"]
    # A-E-事件1 / A-E-国家6：熊绎 -1046..-1020 -> -1042..-1020
    chu = r["楚国"]
    assert chu["state_years"] == "-1046--223", chu["state_years"]
    xy = next(x for x in chu["rulers"] if x["name"] == "熊绎")
    assert xy["reign"] == "-1046--1020", xy["reign"]
    xy["reign"] = "-1042--1020"
    # A-E-君主3：昌平君 -223 -> -224..-223；“为秦所立”错，实为项燕所立；名“启”存疑保留原名加注
    cpj = next(x for x in chu["rulers"] if x["name"] == "熊启")
    assert cpj["reign"] == "-223" and cpj["title"] == "昌平君", cpj
    cpj["reign"] = "-224..-223"
    chu["state_years"] = "-1042--223"
    chu["source"] = ("《史记·楚世家》、维基百科楚国君主列表：早期（熊绎至蚡冒）年份为传统系年（约数），"
                     "武王前740以下系年有《春秋》可核。熊绎封于楚在成王时，约前1042年"
                     "（《史记·楚世家》），本表始年由-1046改为约-1042。昌平君为楚将项燕所立"
                     "（《史记·秦始皇本纪》'荆将项燕立昌平君为荆王'），在位-224..-223，非秦所立。"
                     "昌平君名'启'存疑（《史记索隐》'史失其名'；里耶秦简出土后"
                     "'丞相启即昌平君'说已被推翻），本表保留原名并加注。")
    # A-E-君主1：齐武公 25 年 -> 26 年（卒年 -825 -> -824）
    qi = r["齐国"]
    wg = next(x for x in qi["rulers"] if x["name"] == "吕寿")
    assert wg["reign"] == "-849--825", wg["reign"]
    wg["reign"] = "-849--824"
    # A-E-君主2：齐昭公 20 年 -> 19 年（卒年 -613 -> -614）
    zg = next(x for x in qi["rulers"] if x["name"] == "吕潘")
    assert zg["reign"] == "-632--613", zg["reign"]
    zg["reign"] = "-632--614"
    qi["source"] = (qi["source"] + " 2026-12-01先秦核对：武公在位26年"
                    "（《史记·齐太公世家》'二十六年，武公卒'），卒年取-824（原-825误）；"
                    "厉公以下各君起讫仍按原系年（《春秋》可核者不动），"
                    "武公/厉公之交-824年两表重叠一年，属±1年口径差。昭公在位19年"
                    "（《史记·齐太公世家》'十九年五月，昭公卒'），卒年取-614（原-613误）；"
                    "-613年齐君舍在位数月，本表未列，见 FIX_REPORT_A.md 未修复清单。")
    # A-E-君主4 / P4：晋终年取 -403，两文件统一；君主表截到烈公
    jin = r["晋国"]
    assert jin["state_years"] == "-1033--376", jin["state_years"]
    names = [x["name"] for x in jin["rulers"]]
    assert names[-3:] == ["晋烈公", "晋孝公", "晋静公"], names[-3:]
    assert len(jin["rulers"]) == 38
    jin["rulers"] = jin["rulers"][:-2]  # 删孝公、静公
    jin["state_years"] = "-1033--403"
    jin["source"] = jin["source"].replace(
        "君主表列至末代晋君静公（前377–前376）；本片以-403三家分晋为晋灭亡年"
        "（名存实亡），前376年静公被废为彻底灭亡，见 merged_states 晋国 ruling。",
        "2026-12-01先秦核对（P4）：本片以-403三家分晋为晋灭亡年，"
        "君主表截到烈公（在位覆盖-403）；-376静公被废，晋彻底灭亡，"
        "见 merged_states 晋国 notes（孝公、静公二君不在本表，见该注）。")
    assert "君主表截到烈公" in jin["source"] and "末代晋君静公" not in jin["source"]
    jin["source"] = jin["source"].replace(
        "出公之后6君用 chinaknowledge.de 绝对年代体系（《史记》年数换算口径不同，"
        "差1-2年；维基/《竹书纪年》另系静公至-349，见注）。",
        "出公之后4君（出公、哀公、幽公、烈公）用 chinaknowledge.de 绝对年代体系"
        "（《史记》年数换算口径不同，差1-2年）。")
    assert "出公之后4君" in jin["source"]
    print("[君主] 楚熊绎->-1042..-1020、昌平君->-224..-223；齐武公->-849..-824、"
          "昭公->-632..-614；晋截到烈公（38->36人）、state_years->-1033--403")


# ---------------------------------------------------------------- merged value fixes
def fix_merged_values(merged, allst, tm, per):
    # A-E-国家6 / 事件1：楚国始年 -1046 -> 约-1042（两片 polygon 起点同改，见 fix_polygons）
    chu = find_merged(merged, "楚国")
    assert chu["start"] == -1046 and chu["end"] == -223
    chu["start"] = -1042
    chu["intervals"] = [[-1042, -223]]
    for row in chu["territory_map"]["source_rows"]:
        assert row["start"] == -1046
        row["start"] = -1042
    for use in chu["polygons"]["use"]:
        assert use["source_key"][1] == -1046
        use["source_key"][1] = -1042
    use0 = chu["polygons"]["use"][0]
    assert use0["applies_to"] == [-1046, -476]
    use0["applies_to"] = [-1042, -476]
    note_chu = (MARK + "（A-E-国家6/A-E-事件1）：始年由-1046改为约-1042——熊绎封于楚在周成王时"
                "（《史记·楚世家》），不在武王克商之年；-1046段楚建国事件已移至-1042段单立，"
                "君主表熊绎同改。period 分期02/03行、all_states 行与 merged sources 同步改为 -1042。")
    add_note(chu["notes"], note_chu)
    for src in chu["sources"]:
        assert src["start"] == -1046
        src["start"] = -1042
    for fname, a, b in [(P02, -1046, -476), (P03, -1046, -223)]:
        prow = find_per(per, fname, "楚国", a, b)
        assert len(prow) == 1
        prow[0]["start"] = -1042
        append_str_note(prow[0], note_chu)
        arows = find_all(allst, "楚国", a, b)
        assert len(arows) == 1
        arows[0]["start"] = -1042
        append_str_note(arows[0], note_chu)
    for row in find_tm(tm, "楚国"):
        assert row["start"] == -1046
        row["start"] = -1042
    # A-E-国家3 / 国家15：薛国终年 -327 -> 通说 -323
    xue = find_merged(merged, "薛国")
    assert xue["end"] == -327
    xue["end"] = -323
    xue["intervals"] = [[-2000, -323]]
    for use in xue["polygons"]["use"]:
        if use["source_key"] == ["薛国", -2000, -327]:
            use["source_key"] = ["薛国", -2000, -323]
        if use["applies_to"] == [-475, -327]:
            use["applies_to"] = [-475, -323]
    for row in xue["territory_map"]["source_rows"]:
        if row.get("source_entry_end") == -327:
            row["source_entry_end"] = -323
    note_xue = (MARK + "（A-E-国家3）：终年由-327改为-323——原-327无出处，通说为周显王四十六年"
                "（前323）齐灭薛；-298（齐魏共灭田氏薛邑，见分期02 notes）与-279"
                "（田文死后齐魏共灭，见分期03 notes）是田氏薛邑之灭，与任姓薛国之灭为两事，"
                "不可混同。始年-2000为传说系年（见 A-U11），保留注记。"
                "period 分期03行与 all_states 行同步改为 -323。")
    add_note(xue["notes"], note_xue)
    for src in xue["sources"]:
        if src["end"] == -327:
            src["end"] = -323
    prow = find_per(per, P03, "薛国", -2000, -327)
    assert len(prow) == 1
    prow[0]["end"] = -323
    append_str_note(prow[0], note_xue)
    arows = find_all(allst, "薛国", -2000, -327)
    assert len(arows) == 1
    arows[0]["end"] = -323
    append_str_note(arows[0], note_xue)
    # A-E-国家5：厉国终年 -538 是错的（混同息县赖国）-> 未核实/不详；赖国另立（A-L11）
    li = find_merged(merged, "厉国")
    assert li["end"] == -538
    li["end"] = -476
    li["intervals"] = [[-1046, -476]]
    for use in li["polygons"]["use"]:
        assert use["source_key"] == ["厉国", -1046, -538]
        use["source_key"] = ["厉国", -1046, -476]
        assert use["applies_to"] == [-1046, -538]
        use["applies_to"] = [-1046, -476]
    for row in li["territory_map"]["source_rows"]:
        assert row.get("source_entry_end") == -538
        row["source_entry_end"] = -476
    note_li = (MARK + "（A-E-国家5）：终年-538是错的——《左传·昭公四年》'遂灭赖'灭的是息县赖国"
               "（今河南息县东北褒信有赖亭），非随州厉国（厉山）；两国混同，厉/赖古音通假致混。"
               "随州厉国灭亡年份史无明载，终年改为未核实/不详；此处取-476为春秋末占位，待考。"
               "赖国另立条目（见 A-L11）。原 notes 中'前538年楚灵王灭厉'一句作废。"
               "period 分期02行与 all_states 行同步改为 -476。")
    add_note(li["notes"], note_li)
    for src in li["sources"]:
        if src["end"] == -538:
            src["end"] = -476
    prow = find_per(per, P02, "厉国", -1046, -538)
    assert len(prow) == 1
    prow[0]["end"] = -476
    append_str_note(prow[0], note_li)
    arows = find_all(allst, "厉国", -1046, -538)
    assert len(arows) == 1
    arows[0]["end"] = -476
    append_str_note(arows[0], note_li)
    # A-E-国家8：商朝 territory_provinces 删辽宁省整省（多边形本身不含辽宁，未动）
    shang = find_merged(merged, "商朝")
    assert "辽宁省" in shang["territory_provinces"]
    shang["territory_provinces"] = [p for p in shang["territory_provinces"]
                                    if p != "辽宁省"]
    srow = shang["territory_map"]["source_rows"][0]
    assert "辽宁省" in srow["units"]
    srow["units"] = [p for p in srow["units"] if p != "辽宁省"]
    srow["note"] = srow["note"].replace("按 territory_provinces 取八省",
                                        "按 territory_provinces 取七省")
    note_shang = (MARK + "（A-E-国家8）：territory_provinces 去辽宁省——商文化遗存仅及辽西朝阳一带，"
                  "辽宁省大部非商地；原八省表为近似。注记核心范围（河南、河北南部、山东西部、"
                  "山西南部、安徽北部）不变；多边形本身不含辽宁，未动。")
    add_note(shang["notes"], note_shang)
    trow = find_tm(tm, "商朝")
    assert len(trow) == 1 and "辽宁省" in trow[0]["units"]
    trow[0]["units"] = [p for p in trow[0]["units"] if p != "辽宁省"]
    trow[0]["note"] = trow[0]["note"].replace("按 territory_provinces 取八省",
                                              "按 territory_provinces 取七省")
    arow = find_all(allst, "商朝")
    assert len(arow) == 1 and "辽宁省" in arow[0]["territory_provinces"]
    arow[0]["territory_provinces"] = [p for p in arow[0]["territory_provinces"]
                                      if p != "辽宁省"]
    append_str_note(arow[0], note_shang)
    prow = find_per(per, P01, "商朝", -1600, -1046)
    assert len(prow) == 1 and "辽宁省" in prow[0]["territory_provinces"]
    prow[0]["territory_provinces"] = [p for p in prow[0]["territory_provinces"]
                                      if p != "辽宁省"]
    append_str_note(prow[0], note_shang)
    # A-E-国家7：犬戎 -771..-771 单年条目——部族作国家，存续远超一年
    qr = find_merged(merged, "犬戎")
    add_note(qr["notes"],
             MARK + "（A-E-国家7）：犬戎为游牧部族，非诸侯国；商代甲骨文已有犬方，"
                    "其后仍存续（春秋时犬戎、陆浑之戎等皆其支系），存续远超一年。"
                    "-771..-771单年仅为攻破镐京事件锚点，非国家起讫，不虚构更宽跨度。"
                    "territory_map 此前缺行，本批补行（10县，与 merged source_rows 一致）。")
    aqr = find_all(allst, "犬戎")
    assert len(aqr) == 1
    aqr[0]["notes"] = (aqr[0]["notes"] + " " + MARK + "（A-E-国家7）：犬戎为游牧部族，"
                       "非诸侯国；-771..-771单年仅为攻破镐京事件锚点，存续跨度不详。")
    # 犬戎无 period 分期行（build_merged_states.py 将其作为 merged-only 增补，
    # grouped["犬戎"] = []），本批不另立 period 行；notes 只同步 merged + all_states。
    assert find_tm(tm, "犬戎") == [], "犬戎已有 territory_map 行"
    tm["states"].append({"name": "犬戎", "start": -771, "kind": "counties",
                         "units": ["泾阳县", "淳化县", "旬邑县", "长武县", "彬州市",
                                   "永寿县", "礼泉县", "乾县", "麟游县", "三原县"],
                         "note": "新增：今陕西泾渭一带，泾河、渭河北岸10县；"
                                 "adcode 610423/610430/610429/610428/610482/610426/"
                                 "610425/610424/610329/610422。"})
    # P4：晋终年取 -403，两文件统一；merged state_years [-1033,-376] -> [-1033,-403]
    jin = find_merged(merged, "晋国")
    assert jin["end"] == -403 and jin.get("state_years") == [-1033, -376]
    jin["state_years"] = [-1033, -403]
    note_jin = (MARK + "（P4）：晋终年取-403（三家分晋，名存实亡），与君主表统一；"
                "君主表截到烈公；-376静公被废，晋彻底灭亡（见君主表 source 注）。"
                "state_years 字段由全史跨度 [-1033,-376] 改为与 start/end 一致的 [-1033,-403]。")
    add_note(jin["notes"], note_jin)
    arows = find_all(allst, "晋国", -1033, -476)
    assert len(arows) == 1
    append_str_note(arows[0], note_jin)
    prow = find_per(per, P02, "晋国", -1033, -476)
    assert len(prow) == 1
    append_str_note(prow[0], note_jin)
    print("[merged 值] 楚-1042、薛-323、厉-476（未核实）、商去辽宁、犬戎注记+补 tm 行、"
          "晋 state_years->[-1033,-403]")


# ---------------------------------------------------------------- deletions / merge / split
def fix_deletions(merged, allst, tm, per):
    # A-D2：删晋卿族 22 条（P1，用户已定删）
    for nm in QING22:
        del_one(merged["states"], nm, "merged")
        del_one(allst["states"], nm, "all_states")
        del_one(tm["states"], nm, "territory_map")
        hits = find_per(per, P02, nm)
        assert len(hits) == 1
        del_per_one(per, P02, nm, hits[0]["start"], hits[0]["end"])
    # A-D3：删东夷（九夷）集团统称条目
    for nm, fname, a, b in [("东夷（九夷）", P01, -2600, -1046),
                            ("其他甲骨文所见方国（未定位）", P01, -1250, -1046)]:  # A-D3 + A-D4
        del_one(merged["states"], nm, "merged")
        del_one(allst["states"], nm, "all_states")
        del_one(tm["states"], nm, "territory_map")
        del_per_one(per, fname, nm, a, b)
    print("[删] 晋卿族 22 条 + 东夷（九夷）+ 其他甲骨文合集条目"
          "（merged/all/tm/period 各 24 行）")


def fix_zhu_zou(merged, allst, tm, per):
    # A-D1 + A-E-国家1 + A-E-国家2：邹/邾合并为一条（邾国/邹国，-1046..-281）
    zhu = find_merged(merged, "邾国")
    zou = find_merged(merged, "邹国")
    assert (zhu["start"], zhu["end"]) == (-1046, -476)
    assert (zou["start"], zou["end"]) == (-1046, -281)
    units = ["邹城市", "曲阜市", "兖州区", "泗水县", "微山县", "滕州市", "任城区"]
    row = {
        "merged_key": "邾国/邹国", "name": "邾国/邹国",
        "start": -1046, "end": -281, "intervals": [[-1046, -281]],
        "kind": "map-only", "in_video_range": True,
        "founder": "邾夷父颜（曹挟）",
        "capital": "今山东邹城市（邾城；后迁绎，今邹城市峄山镇）",
        "territory": "今山东邹城、曲阜、兖州、滕州一带",
        "territory_provinces": ["山东省"], "region": "北",
        "sources": [{"name": "邾国/邹国", "start": -1046, "end": -281,
                     "period_file": P03}],
        "notes": [
            MARK + "（A-D1/A-E-国家1/A-E-国家2）：邾国与邹国为同一国家"
                   "（《春秋》《左传》邾/邹为同一国改称；鲁穆公时前417–前377邾改称邹），"
                   "本表合并为一条，-1046..-281；终年取-281（楚灭邾/邹；"
                   "一说前261–前255年楚考烈王时，见《先秦古国志》推断）；"
                   "始年-1046为武王分封约数。",
            "原邾国条：曹姓，子爵，即邾娄国；春秋时为鲁附庸，后迁都绎。"
            "前281年楚灭邾（邹），为其终亡之年。另有前614年楚灭邾之说，"
            "系误记或指他事，不取。原邹国条：周武王封曹挟于邾（前1046年），"
            "战国时改称邹。"],
        "ruling": None,
        "territory_map": {
            "coverage": "full",
            "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
            "source_rows": [{
                "name": "邾国/邹国", "start": -1046, "source_entry_end": -281,
                "kind": "counties", "units": units,
                "note": "邾/邹同一国，邹城、曲阜、兖州、滕州、济宁南部一带县级拼出"
                        "（原邾国邹城、滕州、任城 + 原邹国邹城、曲阜、兖州、泗水、微山、"
                        "滕州合并去重）；鲁穆公时改称邹。"}]},
        "polygons": {
            "combine": "single entry: base + changes as-is.",
            "use": [poly_use_entry("邾国/邹国", -1046, -281, [-1046, -281],
                                   "base + changes as-is")],
            "notes": []},
    }
    del_one(merged["states"], "邾国", "merged")
    del_one(merged["states"], "邹国", "merged")
    merged["states"].append(row)
    del_one(allst["states"], "邾国", "all_states")
    del_one(allst["states"], "邹国", "all_states")
    del_per_one(per, P02, "邾国", -1046, -476)
    del_per_one(per, P03, "邹国", -1046, -281)
    zz_row = {"name": "邾国/邹国", "start": -1046, "end": -281,
              "founder": "邾夷父颜（曹挟）",
              "capital": "今山东邹城市（邾城；后迁绎，今邹城市峄山镇）",
              "territory": "今山东邹城、曲阜、兖州、滕州一带",
              "territory_provinces": ["山东省"], "region": "北",
              "notes": "邾国即邹国、邾娄国，同一国家，战国时改称邹（鲁穆公时，前417–前377）。"
                       "前281年楚灭邾（邹）；一说前261–前255年楚考烈王时，见《先秦古国志》推断。"
                       "始年-1046为武王分封约数。"}
    allst["states"].append(zz_row)
    per[P03]["states"].append(dict(zz_row))  # 单行入 period_03，与原邹国行同文件
    del_one(tm["states"], "邾国", "territory_map")
    del_one(tm["states"], "邹国", "territory_map")
    tm["states"].append(
        {"name": "邾国/邹国", "start": -1046, "kind": "counties",
         "units": units,
         "note": "邾/邹同一国，邹城、曲阜、兖州、滕州、济宁南部一带县级拼出；鲁穆公时改称邹。"})
    print("[并] 邾国 + 邹国 -> 邾国/邹国（-1046..-281）")


def guo_split_specs():
    """虢国拆四条（P2）：东虢 / 西虢/南虢（同一政权延续，合一条）/
    北虢 / 小虢。几何县份见各条 units；西虢/南虢 base=陈仓区，-771 变化=陕州区。"""
    return [
        dict(name="东虢", start=-1046, end=-767, founder="虢仲",
             capital="今河南省荥阳市汜水镇（制邑）",
             territory="今河南荥阳一带", provinces=["河南省"], region="北",
             units=["荥阳市"],
             note=(MARK + "（A-E-国家4/P2）虢国拆分四条之一。东虢，虢仲封于制"
                   "（今河南荥阳），前767年为郑武公所灭（《竹书纪年》）。"
                   "始年-1046为西周初分封约数。"),
             tm_note="东虢制邑，今河南荥阳；约，以都城为准。"),
        dict(name="西虢/南虢", start=-1046, end=-655, founder="虢叔",
             capital="今陕西宝鸡市陈仓区虢镇（雍邑）；西周末东迁上阳"
                     "（今河南三门峡市陕州区）",
             territory="今陕西宝鸡、河南三门峡一带",
             provinces=["陕西省", "河南省"], region="北",
             units=["陈仓区", "陕州区"],
             note=(MARK + "（A-E-国家4/P2）虢国拆分四条之一。西虢，虢叔封于雍"
                   "（今陕西宝鸡陈仓区）；西周末东迁三门峡为南虢（上阳，今河南陕州区）；"
                   "前655年晋献公假道伐虢灭之（《左传·僖公五年》）。"
                   "西虢东迁为南虢是同一政权延续，合一条。"
                   "始年-1046为西周初分封约数；东迁年份取-771（西周末）为约数。"),
             tm_note="西虢雍邑（陈仓区），西周末东迁南虢上阳（陕州区）；-771 变化见 polygon。"),
        dict(name="北虢", start=-770, end=-658, founder="东虢后裔",
             capital="夏阳（今山西平陆/夏县一带）",
             territory="今山西平陆、夏县、垣曲一带", provinces=["山西省"],
             region="北", units=["平陆县", "夏县", "垣曲县"],
             note=(MARK + "（A-E-国家4/P2）虢国拆分四条之一。北虢，东虢后裔别封于夏阳"
                   "（今山西平陆、夏县、垣曲一带），约前770年立，前658年晋灭下阳"
                   "（《左传·僖公二年》）。始年约-770为约数。"
                   "原虢国条'北虢同于前655年被晋灭'与《左传》前658年灭下阳不合，以-658为准。"),
             tm_note="北虢夏阳，今山西平陆、夏县、垣曲一带；约，以都城为准。"),
        dict(name="小虢", start=-800, end=-687, founder="虢叔后裔（留守西虢故地）",
             capital="虢镇（今陕西宝鸡市陈仓区）",
             territory="今陕西宝鸡陈仓区一带", provinces=["陕西省"],
             region="北", units=["陈仓区"],
             note=(MARK + "（A-E-国家4/P2）虢国拆分四条之一。小虢，西虢东迁后留守原地的支系，"
                   "都虢镇（今陕西宝鸡陈仓区），前687年为秦武公所灭（《史记·秦本纪》）。"
                   "始年约-800为约数。县级几何取陈仓区，与西虢早期疆域重叠，"
                   "属县级精度约数（见 FIX_REPORT_A.md）。"),
             tm_note="小虢居西虢故地，今陕西宝鸡陈仓区；与西虢早期疆域重叠，县级精度约数。"),
    ]


def fix_guo_split(merged, allst, tm, per):
    guo = find_merged(merged, "虢国")
    assert (guo["start"], guo["end"]) == (-1046, -655)
    del_one(merged["states"], "虢国", "merged")
    del_one(allst["states"], "虢国", "all_states")
    del_one(tm["states"], "虢国", "territory_map")
    del_per_one(per, P02, "虢国", -1046, -655)
    for spec in guo_split_specs():
        row = merged_row(spec, P02)
        if spec["name"] == "西虢/南虢":
            # base=陈仓区（雍邑），-771 东迁上阳（陕州区）为整 geometry 替换
            row["polygons"]["use"] = [poly_use_entry(
                "西虢/南虢", -1046, -655, [-1046, -655],
                "base (雍邑陈仓区) + change -771 (东迁上阳陕州区)",
                changes_used=[-771])]
            row["territory_map"]["source_rows"][0]["changes"] = [
                {"year": -771, "units": ["陕州区"]}]
        merged["states"].append(row)
        allst["states"].append(all_row(spec))
        per[P02]["states"].append(all_row(spec))
        tr = tm_row(spec)
        if spec["name"] == "西虢/南虢":
            tr["changes"] = [{"year": -771, "units": ["陕州区"]}]
        tm["states"].append(tr)
    print("[拆] 虢国 -> 东虢 / 西虢/南虢 / 北虢 / 小虢（4 条）")


def fix_fei_interval1(merged, allst, tm, per):
    # A-E-国家16：费 merged 始年 -1046 与 polygon 始年 -350 对齐。
    # -350 更合史实（polygon note：立国年代约前350年为推断）；-1046 是西周初占位，
    # 对应的是鲁国季孙氏费邑 phase（采邑，非独立国家，与已删晋卿族同类），故去区间 1。
    fei = find_merged(merged, "费国")
    assert fei["start"] == -1046 and fei["end"] == -249
    assert fei["intervals"] == [[-1046, -476], [-350, -249]], fei["intervals"]
    assert [u["source_key"] for u in fei["polygons"]["use"]] == [
        ["费国", -1046, -476], ["费国", -350, -249]]
    fei["start"] = -350
    fei["intervals"] = [[-350, -249]]
    fei["polygons"]["use"] = [fei["polygons"]["use"][1]]
    fei["polygons"]["combine"] = "single entry: base + changes as-is."
    fei["territory_map"]["coverage"] = "full"
    fei["territory_map"]["source_rows"] = [
        r for r in fei["territory_map"]["source_rows"] if r["start"] == -350]
    fei["territory_map"]["coverage_note"] = "单一条目，territory_map 单行覆盖全部年份。"
    assert len(fei["sources"]) == 2 and any(
        s["start"] == -1046 for s in fei["sources"])
    fei["sources"] = [s for s in fei["sources"] if s["start"] == -350]
    note_fei = (MARK + "（A-E-国家16）：始年由-1046改为约-350——polygon 的-350更合史实"
                "（立国年代约前350年为推断）；-1046 为西周初占位，对应鲁国季孙氏费邑 phase"
                "（采邑，非独立国家），本批去区间 1（-1046..-476 切片、all_states 行、"
                "territory_map 行、polygon 条目、period 分期02行同步删）；终年-249"
                "（与鲁国同时为楚考烈王所灭）仍存疑，见原 notes。")
    add_note(fei["notes"], note_fei)
    arows = find_all(allst, "费国", -350, -249)
    assert len(arows) == 1
    append_str_note(arows[0], note_fei)
    prow = find_per(per, P03, "费国", -350, -249)
    assert len(prow) == 1
    append_str_note(prow[0], note_fei)
    del_per_one(per, P02, "费国", -1046, -476)
    before = len(allst["states"])
    allst["states"][:] = [s for s in allst["states"]
                          if not (s["name"] == "费国" and s["start"] == -1046)]
    assert len(allst["states"]) == before - 1, "费国 (-1046..-476) all_states 行未找到"
    rest = find_all(allst, "费国")
    assert len(rest) == 1 and (rest[0]["start"], rest[0]["end"]) == (-350, -249), rest
    tmrows = find_tm(tm, "费国")
    assert len(tmrows) == 2
    tm["states"][:] = [s for s in tm["states"]
                       if not (s["name"] == "费国" and s["start"] == -1046)]
    assert len(find_tm(tm, "费国")) == 1
    print("[费] 去区间 1（-1046..-476 费邑 phase），merged 始年 -> -350")


def fix_span_keys(merged, allst, tm, per):
    """polygon 条目键与 merged 跨度对齐（渲染几何不动，只改键 + use）。
    引擎按 polygons.use 的 applies_to 取几何（见模块 docstring），以下各条
    的渲染覆盖本来已对，改键是为让条目自身跨度与 merged 一致、
    消除 audit §7 / sweep 的残留告警。
    period 切片行保持自身起讫（来源记录，见 build 脚本 VARIANTS/RULED_END），
    只同步注记；例外：赵国 period_03 行终年 -222 -> -228（与已裁定的
    all_states 行一致，属三处同步）。"""
    # A-E-国家11：吴 polygon 终年 -476 -> -473
    wu = find_merged(merged, "吴国")
    assert wu["end"] == -473
    assert wu["polygons"]["use"][0]["source_key"] == ["吴国", -1096, -476]
    wu["polygons"]["use"][0]["source_key"] = ["吴国", -1096, -473]
    note_wu = (MARK + "（A-E-国家11）：polygon 条目终年由-476改为-473"
               "（越灭吴在-473，《史记·越王句践世家》），与 merged 一致；"
               "渲染上 -475..-473 年沿用 -506 变化结转（原裁定），未动。")
    add_note(wu["notes"], note_wu)
    append_str_note(find_all(allst, "吴国", -1096, -476)[0], note_wu)
    append_str_note(find_per(per, P02, "吴国", -1096, -476)[0], note_wu)
    # A-E-国家13：赵 polygon 终年 -222 -> -228（-222 灭的是代国）
    zhao = find_merged(merged, "赵国")
    assert zhao["end"] == -228
    assert zhao["polygons"]["use"][0]["source_key"] == ["赵国", -403, -222]
    zhao["polygons"]["use"][0]["source_key"] = ["赵国", -403, -228]
    note_zhao = (MARK + "（A-E-国家13）：polygon 条目终年由-222改为-228"
                 "（秦灭赵在-228，虏赵王迁；-222 灭的是代国赵嘉），与 merged 一致；"
                 "period 分期03行终年同步由-222改为-228（与已裁定的 all_states 行一致）。")
    add_note(zhao["notes"], note_zhao)
    for src in zhao["sources"]:
        if src["end"] == -222:
            src["end"] = -228
    prow = find_per(per, P03, "赵国", -403, -222)
    assert len(prow) == 1
    prow[0]["end"] = -228
    append_str_note(prow[0], note_zhao)
    append_str_note(find_all(allst, "赵国", -403, -228)[0], note_zhao)
    # A-E-国家14：卫 polygon 终年 -476 -> -209（全片最大几何缺口）
    wei = find_merged(merged, "卫国")
    assert wei["end"] == -209
    assert wei["polygons"]["use"][0]["source_key"] == ["卫国", -1040, -476]
    wei["polygons"]["use"][0]["source_key"] = ["卫国", -1040, -209]
    note_wei = (MARK + "（A-E-国家14）：polygon 第一切片条目终年由-476改为-209"
                "（卫亡于秦二世二年 -209，《史记·卫康叔世家》），与 merged 一致。"
                "引擎语义说明：渲染上 -475..-209 年本来已由第二切片"
                "（卫国 -1046..-209，applies_to [-475,-209]）覆盖，"
                "本次改键只统一条目自身跨度；请总指挥以 -300 年 smoke 帧复核无缺口。")
    add_note(wei["notes"], note_wei)
    append_str_note(find_all(allst, "卫国", -1040, -476)[0], note_wei)
    append_str_note(find_per(per, P02, "卫国", -1040, -476)[0], note_wei)
    # A-E-国家12 / P3：越 -334/-306 取 -306（杨宽《战国史》考证；不是教科书逐条核实过的）
    yue = find_merged(merged, "越国")
    assert yue["end"] == -306
    uses = yue["polygons"]["use"]
    assert [u["source_key"] for u in uses] == [
        ["越国", -2000, -476], ["越国", -510, -334], ["越国", -510, -334]], uses
    uses[1]["source_key"] = ["越国", -510, -306]
    uses[1]["applies_to"] = [-475, -306]
    uses[1]["role"] = ("governing geometry at -475 is change -476 (14.98 deg2); "
                       "no later changes in this entry; span end -306 per P3 ruling")
    # 第三行 carry-forward 并入第二行（条目终年已是 -306，无需结转）
    uses[2]["source_key"] = ["越国", -510, -306]
    yue["polygons"]["use"] = uses[:2]
    yue["polygons"]["combine"] = ("splice at -476/-475 as default; "
                                  "second slice now ends -306 (P3), no carry-forward needed")
    # 前一片的 -473 变化在 applies_to [-2000,-476] 之外（引擎 warning / sweep 2a），删
    assert uses[0]["changes_used"] == [-496, -473], uses[0]["changes_used"]
    uses[0]["changes_used"] = [-496]
    uses[0]["role"] = ("base (2.85 deg2) + change -496 (8.75 deg2); "
                       "change -473 removed 2026-12-01 (dead: after span end -476; "
                       "same 14.98 deg2 geometry lives as the -476 change of the "
                       "-510..-306 slice)")
    yue["territory_map"]["coverage_note"] = (
        "分期02行覆盖 -2000..-476，分期03行覆盖 -475..-306；"
        "2026-12-01：merged 终年取-306（P3），分期03来源行终年仍为-334（见 RULED_END），"
        "-333..-306 年沿用分期03行单位（结转）；carry-forward 行并入第二切片。")
    note_yue_p3 = (MARK + "（A-E-国家12/P3）：越灭亡年取-306（杨宽《战国史》考证，"
                   "据《史记·楚世家》怀王二十年昭雎言与《战国策·楚策一》范环言；"
                   "注意：此为杨宽考证口径，不是教科书逐条核实过的）。"
                   "polygon 第二切片终年由-334改为-306，与 merged 统一；"
                   "始年-2000为传说系年（见 A-U11），保留注记。")
    add_note(yue["notes"], note_yue_p3)
    append_str_note(find_all(allst, "越国", -510, -334)[0], note_yue_p3)
    append_str_note(find_per(per, P03, "越国", -510, -334)[0], note_yue_p3)
    note_yue_473 = (MARK + "（A-E-国家10）：删第一切片（越国 -2000..-476）的 -473 变化——"
                    "该变化在 applies_to [-2000,-476] 之外，引擎报 warning；同一 14.98 deg2 几何"
                    "见第二切片的 -476 变化，渲染未动。")
    add_note(yue["notes"], note_yue_473)
    append_str_note(find_all(allst, "越国", -2000, -476)[0], note_yue_473)
    append_str_note(find_per(per, P02, "越国", -2000, -476)[0], note_yue_473)
    # A-E-国家17：巴/蜀 polygon 始年 -1000 与 merged -1046 对齐（均约数，取 merged）
    # 注意：-1046 只进 merged polygons.use 与 polygon 条目键；territory_map 行
    # 与 all_states/period 切片行保持 -1000（tm 行按 (name,start) 与 all_states 行
    # 配对，改了会断配对；-1000 是 VARIANTS 记录的另一说“约公元前1000年左右”）。
    for nm in ("巴国", "蜀国"):
        st = find_merged(merged, nm)
        assert st["start"] == -1046
        use = st["polygons"]["use"][1]
        assert use["source_key"] == [nm, -1000, -316], use
        use["source_key"] = [nm, -1046, -316]
        note_bs = (MARK + "（A-E-国家17）：polygon 第二切片始年由-1000改为-1046，与 merged 对齐；"
                   "-1046/-1000 均为约数（立国年代不详；蜀为《尚书·牧誓》八国之一，商末已存），待考。")
        add_note(st["notes"], note_bs)
        append_str_note(find_all(allst, nm, -1000, -316)[0], note_bs)
        append_str_note(find_per(per, P03, nm, -1000, -316)[0], note_bs)
    # A-E-国家9 / 国家10：秦/越基底“年代错位”经引擎核查是误读，不改几何，只补注记
    qin = find_merged(merged, "秦国")
    note_qin = (MARK + "（A-E-国家9核查结论）：polygon 第二切片（秦国 -770..-221）基底为-476年"
                "县级实控（9.56 deg2），但它只用于 applies_to [-475,-221] 的拼接起点；"
                "-770..-476 年段由第一切片（秦国 -900..-476）基底 2.75（秦邑）经 -770（5.23）、"
                "-645（7.4）、-476（9.56）递进变化覆盖，渲染上并无-476疆域画到-770年的问题。"
                "故不改几何；audit 所指为条目自身跨度误读，见 FIX_REPORT_A.md。")
    add_note(qin["notes"], note_qin)
    append_str_note(find_all(allst, "秦国", -770, -221)[0], note_qin)
    append_str_note(find_per(per, P03, "秦国", -770, -221)[0], note_qin)
    note_yue_base = (MARK + "（A-E-国家10核查结论）：polygon 第二切片（越国 -510..-334，"
                     "基底 11.33 为浙江+苏南+闽北）只用于 applies_to [-475,-334]，"
                     "即灭吴（-473）之后；-510..-476 年段由第一切片基底 2.85（会稽浙东）"
                     "经 -496 变化（8.75）覆盖，不含吴地。故不改几何；"
                     "audit 所指为条目自身跨度误读，见 FIX_REPORT_A.md。")
    add_note(yue["notes"], note_yue_base)
    append_str_note(find_all(allst, "越国", -510, -334)[0], note_yue_base)
    append_str_note(find_per(per, P03, "越国", -510, -334)[0], note_yue_base)
    print("[键] 吴-473、赵-228、卫-209、越-306、巴/蜀-1046；秦/越基底注记（几何不动）")


# ---------------------------------------------------------------- new states (merged/all/tm)
def fix_new_states(merged, allst, tm, per):
    for spec in NEW_STATES:
        merged["states"].append(merged_row(spec, P02))
        allst["states"].append(all_row(spec))
        per[P02]["states"].append(all_row(spec))
        tm["states"].append(tm_row(spec))
    print("[增] 新补 11 国（毛/毕/酆/茅/邗/阳/孤竹/令支/无终/陆浑之戎/赖）"
          "（merged/all/tm/period_02 各 11 行）")


# ---------------------------------------------------------------- polygons (via polytools only)
def poly_entry(name, start, end, geom_mapping, note, changes=None):
    return {"name": name, "start": start, "end": end, "kind": "counties",
            "geometry": geom_mapping, "changes": list(changes or []),
            "note": note}


def fix_polygons(root):
    poly_path = os.path.join(root, "dataset", "state_polygons.json")
    # --- 删除：晋卿族 22 + 东夷 + 其他甲骨文 + 邾 + 邹 + 虢 + 费区间 1
    for name, start, end in (
            [(n, None, None) for n in QING22]
            + [("东夷（九夷）", -2600, -1046),
               ("其他甲骨文所见方国（未定位）", -1250, -1046),
               ("邾国", -1046, -476), ("邹国", -1046, -281),
               ("虢国", -1046, -655), ("费国", -1046, -476)]):
        hits = pt.find_entries(poly_path, name, start, end)
        if len(hits) != 1:
            raise SystemExit("polygon 删除 %s (%s,%s)：%d 条（期望 1）"
                             % (name, start, end, len(hits)))
        pt.delete_entry(poly_path, hits[0])
    print("[polygon 删] 28 条（22 氏 + 东夷 + 其他甲骨文 + 邾 + 邹 + 虢 + 费区间 1）")

    # --- 改键（只改 start/end/note，几何不动）
    def rekey(name, old_start, old_end, new_start=None, new_end=None,
              note_suffix=None, drop_change_year=None):
        hits = pt.find_entries(poly_path, name, old_start, old_end)
        if len(hits) != 1:
            raise SystemExit("polygon 改键 %s (%s,%s)：%d 条"
                             % (name, old_start, old_end, len(hits)))
        e = hits[0][2]
        if new_start is not None:
            e["start"] = new_start
        if new_end is not None:
            e["end"] = new_end
        if drop_change_year is not None:
            before = len(e.get("changes", []))
            e["changes"] = [c for c in e.get("changes", [])
                            if c["year"] != drop_change_year]
            assert len(e["changes"]) == before - 1, \
                "%s change %s 未找到" % (name, drop_change_year)
        if note_suffix:
            e["note"] = (e.get("note") or "") + note_suffix
        pt.replace_entry(poly_path, hits[0], e)

    rekey("楚国", -1046, -476, new_start=-1042)
    rekey("楚国", -1046, -223, new_start=-1042)
    rekey("吴国", -1096, -476, new_end=-473)
    rekey("赵国", -403, -222, new_end=-228)
    rekey("卫国", -1040, -476, new_end=-209)
    rekey("薛国", -2000, -327, new_end=-323,
          note_suffix=" 【2026-12-01先秦核对：终年由-327改为-323，通说前323年齐灭薛；"
                      "原-327无出处。】")
    # 越：第二切片 -334 -> -306；第一切片删已失效的 -473 变化（span 外，引擎 warning）
    rekey("越国", -510, -334, new_end=-306)
    rekey("越国", -2000, -476, drop_change_year=-473,
          note_suffix=" 【2026-12-01先秦核对：删 -473 变化——该变化在 applies_to "
                      "[-2000,-476] 之外，引擎报 warning；同一 14.98 deg2 几何"
                      "见第二切片的 -476 变化，渲染未动。】")
    rekey("巴国", -1000, -316, new_start=-1046,
          note_suffix=" 【2026-12-01先秦核对：始年由-1000改为-1046，与 merged 对齐；"
                      "两值均为约数。】")
    rekey("蜀国", -1000, -316, new_start=-1046,
          note_suffix=" 【2026-12-01先秦核对：始年由-1000改为-1046，与 merged 对齐；"
                      "两值均为约数。】")
    # 费国区间 1 的 polygon 条目已在删除步删掉；区间 2（-350..-249）不动
    print("[polygon 键] 楚×2、吴、赵、卫、薛、越×2、巴、蜀")

    # --- 新增几何（一次只算一个国家，算完释放引用）
    def geom_of(units):
        g = bl.counties_union([(u, None) for u in units])
        m = mapping(bl.clean(g))
        del g
        return m

    # 邾国/邹国：原邾（邹城、滕州、任城）+ 原邹（邹城、曲阜、兖州、泗水、微山、滕州）并集
    g = geom_of(["邹城市", "曲阜市", "兖州区", "泗水县", "微山县", "滕州市", "任城区"])
    pt.append_entry(poly_path, poly_entry(
        "邾国/邹国", -1046, -281, g,
        "邾/邹同一国合并条目；几何为原邾国（邹城、滕州、任城）与原邹国"
        "（邹城、曲阜、兖州、泗水、微山、滕州）县级并集。"))
    del g
    # 虢国拆分
    g = geom_of(["荥阳市"])
    pt.append_entry(poly_path, poly_entry(
        "东虢", -1046, -767, g, "东虢制邑，今河南荥阳。"))
    del g
    g_base = geom_of(["陈仓区"])
    g_chg = geom_of(["陕州区"])
    pt.append_entry(poly_path, poly_entry(
        "西虢/南虢", -1046, -655, g_base,
        "西虢雍邑（陈仓区）；西周末东迁上阳（陕州区）为南虢，-771 变化为整 geometry 替换。",
        changes=[{"year": -771, "geometry": g_chg}]))
    del g_base, g_chg
    g = geom_of(["平陆县", "夏县", "垣曲县"])
    pt.append_entry(poly_path, poly_entry(
        "北虢", -770, -658, g, "北虢夏阳，今山西平陆、夏县、垣曲一带。"))
    del g
    g = geom_of(["陈仓区"])
    pt.append_entry(poly_path, poly_entry(
        "小虢", -800, -687, g,
        "小虢居西虢故地（陈仓区）；与西虢早期疆域重叠，属县级精度约数。"))
    del g
    # 新补 11 国
    for spec in NEW_STATES:
        g = geom_of(spec["units"])
        pt.append_entry(poly_path, poly_entry(
            spec["name"], spec["start"], spec["end"], g,
            spec["tm_note"]))
        del g
    print("[polygon 增] 邾国/邹国 + 虢拆 4 条 + 新补 11 国 = 16 条")
    # 释放县缓存（2840 个县的全部坐标），再跑自检的全量解析，
    # 避免两者峰值叠加（共享内存单元上曾因此 OOM）。
    bl._counties = None
    bl._cities = None
    gc.collect()


# ---------------------------------------------------------------- systematic annotations
def fix_systematic(merged, allst, per):
    # 系统性1/2/3：占位年份不编，只注约数。三处镜像同步注（否则重建丢注记）：
    # merged 行注一条；其 all_states 来源行与 period 分期行各注一条
    #（两切片国家因此在两处来源行各注一次，重建后 merged notes 里出现两次，属实）。
    def sys_texts(start, end):
        out = []
        if start == -1046:
            out.append((1, MARK + "（A-E-系统性1）：始年-1046为西周初分封约数，非确考纪年，待考。"
                            "分封在武王、成王、康王三代陆续进行，商末已存之国亦取此约数。"))
        if end == -476:
            out.append((2, MARK + "（A-E-系统性2）：终年-476为春秋末占位，非确考灭亡年，待考。"
                            "-476年为春秋终（《春秋》绝笔）之年，非诸国灭亡之年。"))
        if start == -1250:
            out.append((3, MARK + "（A-E-系统性3）：甲骨文所见方国，起讫为武丁时期（约-1250）"
                            "与商亡（-1046）占位，非确考，待考；各方国存续跨度不一，"
                            "不可一律以武丁即位为始、以商亡为终。"))
        return out

    def already(notes, n):
        return has_marker(notes, "系统性%d" % n) or has_marker(notes, "约数")

    m = [0, 0, 0]
    for s in merged["states"]:
        for n, text in sys_texts(s["start"], s["end"]):
            if not already(s.get("notes", []), n):
                s["notes"].append(text)
                m[n - 1] += 1
    a = [0, 0, 0]
    for s in allst["states"]:
        for n, text in sys_texts(s["start"], s["end"]):
            if not already(s.get("notes", ""), n):
                s["notes"] = (s.get("notes") or "") + " " + text
                a[n - 1] += 1
    p = [0, 0, 0]
    for fname in PERIOD_FILES:
        for s in per[fname]["states"]:
            for n, text in sys_texts(s["start"], s["end"]):
                if not already(s.get("notes", ""), n):
                    s["notes"] = (s.get("notes") or "") + " " + text
                    p[n - 1] += 1
    print("[系统性] 注约数 merged %s / all_states %s / period %s"
          "（[始年-1046，终年-476，甲骨方国-1250]）" % (m, a, p))
    return m, a, p


# ---------------------------------------------------------------- counts + main
def fix_counts(merged, allst, tm):
    merged["counts"] = {"total": 438, "in_video_range_-2600_1912": 421,
                        "important_in_range": 56, "map_only_in_range": 365,
                        "out_of_range_after_1912": 17}
    merged["counts_reconciliation"] = (
        merged.get("counts_reconciliation", "")
        + "\n2026-12-01先秦核对修复批（A组）：删晋卿族22条、东夷（九夷）、"
          "其他甲骨文所见方国（未定位）、邾国、邹国、虢国（27行）="
          "449-27=422行；增邾国/邹国合并1行、虢国拆分4行、新补11国"
          "（毛、毕、酆、茅、邗、阳、孤竹、令支、无终、陆浑之戎、赖）=422+16=438行；"
          "视频范围内421行=56重要+365地图-only；范围外17行不变。"
          "费国去区间1（-1046..-476费邑 phase）不占 merged 行数，"
          "只减 all_states / territory_map / state_polygons 各1行/条。"
          "period 文件：period_01 81→79（删东夷、其他甲骨文），"
          "period_02 163→153（删22氏、邾、虢、费区间1行，增虢拆4行、新补11国），"
          "period_03 56→56（删邹国，增邾国/邹国合并行）；三文件合计 441→429。")
    allst["total"] = 458
    tm["total"] = 458
    print("[计数] merged 438（421 在范围 = 56 重要 + 365 地图-only）/ "
          "all_states 458 / territory_map 458 / polygons 460（自检核）")


def self_check(root, merged, allst, tm, per):
    assert len(merged["states"]) == 438, len(merged["states"])
    assert merged["counts"]["total"] == 438
    assert len(allst["states"]) == 458 and allst["total"] == 458
    assert len(tm["states"]) == 458 and tm["total"] == 458
    for fname, want in PERIOD_AFTER.items():
        assert len(per[fname]["states"]) == want, \
            (fname, len(per[fname]["states"]))
    names = {s["name"] for s in merged["states"]}
    for nm in QING22 + ["东夷（九夷）", "其他甲骨文所见方国（未定位）",
                        "邾国", "邹国", "虢国"]:
        assert nm not in names, nm
    for nm in ["邾国/邹国", "东虢", "西虢/南虢", "北虢", "小虢"] + \
            [s["name"] for s in NEW_STATES]:
        assert nm in names, nm
    chu = find_merged(merged, "楚国")
    assert (chu["start"], chu["end"]) == (-1042, -223)
    assert find_merged(merged, "薛国")["end"] == -323
    assert find_merged(merged, "厉国")["end"] == -476
    assert find_merged(merged, "晋国")["state_years"] == [-1033, -403]
    assert find_merged(merged, "费国")["start"] == -350
    assert "辽宁省" not in find_merged(merged, "商朝")["territory_provinces"]
    # polygons：一次全量解析 + 抽查改过的条目
    poly_path = os.path.join(root, "dataset", "state_polygons.json")
    total, n = pt.check_parses(poly_path)
    assert (total, n) == (460, 460), (total, n)
    checks = [("邾国/邹国", -1046, -281), ("东虢", -1046, -767),
              ("西虢/南虢", -1046, -655), ("北虢", -770, -658),
              ("小虢", -800, -687), ("楚国", -1042, -476),
              ("楚国", -1042, -223), ("吴国", -1096, -473),
              ("赵国", -403, -228), ("卫国", -1040, -209),
              ("薛国", -2000, -323), ("越国", -510, -306),
              ("巴国", -1046, -316), ("蜀国", -1046, -316)]
    for nm, a, b in checks:
        hits = pt.find_entries(poly_path, nm, a, b)
        assert len(hits) == 1, (nm, a, b, len(hits))
    for nm, a, b in [("邾国", -1046, -476), ("邹国", -1046, -281),
                     ("虢国", -1046, -655), ("费国", -1046, -476),
                     ("越国", -510, -334), ("东夷（九夷）", -2600, -1046)]:
        assert pt.find_entries(poly_path, nm, a, b) == [], (nm, a, b)
    # 越第一切片的 -473 变化已删
    hits = pt.find_entries(poly_path, "越国", -2000, -476)
    assert [c["year"] for c in hits[0][2]["changes"]] == [-496], \
        hits[0][2]["changes"]
    # 西虢/南虢 -771 变化存在
    hits = pt.find_entries(poly_path, "西虢/南虢", -1046, -655)
    assert [c["year"] for c in hits[0][2]["changes"]] == [-771]
    # ---- period 文件同步校验 ----
    for fname, nm in [(P02, n) for n in QING22] + [
            (P01, "东夷（九夷）"), (P01, "其他甲骨文所见方国（未定位）"),
            (P02, "邾国"), (P03, "邹国"), (P02, "虢国")]:
        assert find_per(per, fname, nm) == [], (fname, nm)
    assert find_per(per, P02, "费国", -1046, -476) == []
    for spec in NEW_STATES:
        assert len(find_per(per, P02, spec["name"],
                            spec["start"], spec["end"])) == 1, spec["name"]
    for nm, a, b in [("东虢", -1046, -767), ("西虢/南虢", -1046, -655),
                     ("北虢", -770, -658), ("小虢", -800, -687)]:
        assert len(find_per(per, P02, nm, a, b)) == 1, nm
    assert len(find_per(per, P03, "邾国/邹国", -1046, -281)) == 1
    assert len(find_per(per, P02, "楚国", -1042, -476)) == 1
    assert len(find_per(per, P03, "楚国", -1042, -223)) == 1
    assert find_per(per, P02, "楚国", -1046, -476) == []
    assert find_per(per, P03, "楚国", -1046, -223) == []
    assert len(find_per(per, P03, "薛国", -2000, -323)) == 1
    assert find_per(per, P03, "薛国", -2000, -327) == []
    assert len(find_per(per, P02, "厉国", -1046, -476)) == 1
    assert find_per(per, P02, "厉国", -1046, -538) == []
    assert len(find_per(per, P03, "赵国", -403, -228)) == 1
    assert find_per(per, P03, "赵国", -403, -222) == []
    assert "辽宁省" not in find_per(per, P01, "商朝", -1600, -1046)[0][
        "territory_provinces"]
    # all_states 起讫同步（楚/薛/厉三处同改；巴/蜀切片行保持 -1000，见 VARIANTS）
    assert len(find_all(allst, "楚国", -1042, -476)) == 1
    assert len(find_all(allst, "楚国", -1042, -223)) == 1
    assert find_all(allst, "楚国", -1046, -476) == []
    assert find_all(allst, "楚国", -1046, -223) == []
    assert len(find_all(allst, "薛国", -2000, -323)) == 1
    assert find_all(allst, "薛国", -2000, -327) == []
    assert len(find_all(allst, "厉国", -1046, -476)) == 1
    assert find_all(allst, "厉国", -1046, -538) == []
    assert len(find_all(allst, "赵国", -403, -228)) == 1
    assert len(find_all(allst, "巴国", -1000, -316)) == 1
    assert len(find_all(allst, "蜀国", -1000, -316)) == 1
    assert len(find_tm(tm, "巴国", -1000)) == 1
    assert len(find_tm(tm, "蜀国", -1000)) == 1
    assert len(find_tm(tm, "楚国", -1042)) == 2
    # 三处 (name,start,end) 对账：all_states 与全部六份 period 文件的残差
    # 只剩已知的 31 / 2 条（period_04/05/06 不在本批范围，只读对账）
    as_keys = {(s["name"], s["start"], s["end"]) for s in allst["states"]}
    per_keys = {}
    for fname in sorted(os.listdir(os.path.join(root, "dataset"))):
        if fname.startswith("period_") and fname.endswith(".json"):
            d = load_json(os.path.join(root, "dataset", fname))
            per_keys[fname] = {(s["name"], s["start"], s["end"])
                               for s in d["states"]}
    all_per_keys = set().union(*per_keys.values())
    assert as_keys - all_per_keys == EXPECTED_AS_ONLY, \
        as_keys - all_per_keys - EXPECTED_AS_ONLY
    assert all_per_keys - as_keys == EXPECTED_PER_ONLY, \
        all_per_keys - as_keys - EXPECTED_PER_ONLY
    # merged sources 与 period 行一致（只核查指向 period_01/02/03 的来源）
    for r in merged["states"]:
        for src in r["sources"]:
            pf = src["period_file"]
            if pf in PERIOD_FILES:
                assert (src["name"], src["start"], src["end"]) in per_keys[pf], \
                    (r["name"], src)
    print("[自检] 小文件计数与关键名 OK；polygons 解析 OK（total 460）；"
          "抽查 14 条新/改键 OK，6 条旧键已无；越 -473 变化已删；"
          "period 文件计数 79/153/56、三处对账残差 31/2、merged sources 全解析")


# ---------------------------------------------------------------- period mirrors
# 总指挥补充（2026-12-01，F 组发现）：同一国家 datum 在三处镜像——
# merged_states.json / dataset/all_states.json / dataset/period_*.json。
# merged 由 all_states 派生（build_merged_states.py：founder/capital/
# territory/territory_provinces/region/notes 全取自 all_states 条目；
# period 文件只提供 sources[].period_file），但三处必须同步改，否则一次
# 重建即回退。本补丁因此把每一处 all_states 改动同步写进对应的 period
# 分期行（name/start/end/founder/capital/territory/territory_provinces/
# region/notes），新增国家在对应 period 文件加行，删除的同步删除。
# period_01：三皇五帝、夏、商；period_02：西周、春秋；period_03：战国、秦、汉。
# 跨 -476 年界的国家在 period_02 与 period_03 各有一行（楚/薛/卫/巴/蜀/秦/
# 费先例）；单行国家按终年所处时期入文件（终年 ≤-1046 入 period_01，
# 终年在 (-1046,-476] 入 period_02；邾国/邹国 -1046..-281 单行入 period_03，
# 与原邹国行同文件）。
# 例外（不同步 period 文件）：犬戎无 period 分期行——build_merged_states.py
# 将其作为 merged-only 增补（grouped["犬戎"] = []），本批不另立 period 行，
# notes 只同步 merged + all_states；吴/卫/越/秦/巴/蜀的 period 切片行保持自身
# 起讫（来源记录，见 build 脚本 VARIANTS/RULED_END），只同步注记。
P01 = "period_01_ancient.json"
P02 = "period_02_zhou_spring_autumn.json"
P03 = "period_03_warring_qin_han.json"
PERIOD_FILES = (P01, P02, P03)
PERIOD_BASELINE = {P01: 81, P02: 163, P03: 56}
PERIOD_AFTER = {P01: 79, P02: 153, P03: 56}
# 同步后 all_states/period 的 (name,start,end) 残差：基线时 all_states-only 32 条、
# period-only 3 条；本批把 period_03 赵国 -403..-222 同步为 -403..-228 后，
# 赵国两边对上，残差各减 1 条（31 / 2）。
EXPECTED_AS_ONLY = frozenset([
    ("东周国", -367, -249), ("东突厥", 583, 630), ("代国（赵嘉）", -228, -222),
    ("冯盎", 618, 622), ("凉（李轨）", 618, 619), ("北元", 1368, 1402),
    ("吴（李子通）", 619, 621), ("吴（杜伏威）", 617, 619),
    ("夏（窦建德）", 619, 621), ("夫余", 220, 494), ("宋（辅公祏）", 623, 624),
    ("定阳（刘武周）", 617, 620), ("日本（1895–1945）", 1895, 1945),
    ("梁（梁师都）", 618, 628), ("梁（沈法兴）", 618, 621),
    ("梁（萧铣）", 617, 621), ("楚（林士弘）", 616, 622),
    ("汉东（刘黑闼）", 621, 623), ("燕（罗艺）", 618, 623),
    ("燕（高开道）", 618, 624), ("犬戎", -771, -771),
    ("秦（薛举）", 617, 618), ("秦（薛仁杲）", 618, 618),
    ("西周国", -440, -256), ("许（宇文化及）", 618, 619),
    ("辽", 916, 1125), ("郑（王世充）", 619, 621), ("高句丽", 220, 668),
    ("魏（李密）", 617, 618), ("魏（翟让）", 613, 617),
    ("鲁（徐圆朗）", 617, 623)])
EXPECTED_PER_ONLY = frozenset([("东突厥", 552, 630), ("辽", 907, 1125)])


def find_per(per, fname, name, start=None, end=None):
    return [s for s in per[fname]["states"] if s["name"] == name
            and (start is None or s["start"] == start)
            and (end is None or s["end"] == end)]


def del_per_one(per, fname, name, start, end):
    lst = per[fname]["states"]
    before = len(lst)
    lst[:] = [s for s in lst if not (s["name"] == name and s["start"] == start
                                     and s["end"] == end)]
    if len(lst) != before - 1:
        raise KeyError("period %s: delete %s (%s,%s) removed %d (want 1)"
                       % (fname, name, start, end, before - len(lst)))


def append_str_note(entry, text):
    """Append MARK text to a string-notes entry (all_states / period rows)."""
    if text[:24] in (entry.get("notes") or ""):
        return False
    entry["notes"] = (entry.get("notes") or "") + " " + text
    return True


def save_indent2(path, data, sort_keys=False):
    # period 文件为 indent=2、无尾换行；period_03 另用 sort_keys=True。
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=sort_keys)



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=HERE)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    print("root =", root)
    merged = load_json(os.path.join(root, "merged_states.json"))
    allst = load_json(os.path.join(root, "dataset", "all_states.json"))
    tm = load_json(os.path.join(root, "dataset", "territory_map.json"))
    events = load_json(os.path.join(root, "full_events_verified.json"))
    rulers = load_json(os.path.join(root, "full_rulers.json"))
    per = {fn: load_json(os.path.join(root, "dataset", fn))
           for fn in PERIOD_FILES}
    poly_path = os.path.join(root, "dataset", "state_polygons.json")
    check_baseline(root, merged, allst, tm, poly_path, per)
    fix_events(events)
    fix_rulers(rulers)
    fix_merged_values(merged, allst, tm, per)
    fix_deletions(merged, allst, tm, per)
    fix_zhu_zou(merged, allst, tm, per)
    fix_guo_split(merged, allst, tm, per)
    fix_fei_interval1(merged, allst, tm, per)
    fix_span_keys(merged, allst, tm, per)
    fix_new_states(merged, allst, tm, per)
    fix_systematic(merged, allst, per)
    fix_counts(merged, allst, tm)
    fix_polygons(root)
    # 落盘小文件（merged/all/tm/events/rulers/period；polygons 已在 fix_polygons 里逐条落盘）
    save_indent1(os.path.join(root, "merged_states.json"), merged)
    save_indent1(os.path.join(root, "dataset", "all_states.json"), allst)
    save_compact(os.path.join(root, "dataset", "territory_map.json"), tm)
    save_indent1(os.path.join(root, "full_events_verified.json"), events)
    save_indent1(os.path.join(root, "full_rulers.json"), rulers)
    save_indent2(os.path.join(root, "dataset", P01), per[P01])
    save_indent2(os.path.join(root, "dataset", P02), per[P02])
    save_indent2(os.path.join(root, "dataset", P03), per[P03], sort_keys=True)
    # 自检（重读小文件核对）
    merged2 = load_json(os.path.join(root, "merged_states.json"))
    allst2 = load_json(os.path.join(root, "dataset", "all_states.json"))
    tm2 = load_json(os.path.join(root, "dataset", "territory_map.json"))
    per2 = {fn: load_json(os.path.join(root, "dataset", fn))
            for fn in PERIOD_FILES}
    self_check(root, merged2, allst2, tm2, per2)
    print("A组补丁应用完毕。")


if __name__ == "__main__":
    main()
