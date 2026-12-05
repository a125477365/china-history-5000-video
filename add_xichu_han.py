#!/usr/bin/env python3
"""Add 西楚 and 汉 (-206..-202) as important states; fill the Qin-Han gap.

User decision 2026-11-30 13:45 (option tap): 楚汉争霸 counts as
important — add 西楚 (项羽） and 汉 （刘邦） as important states.

Edits (on top of the current files, NOT a revert of any backup):
  merged_states.json: append 2 entries (modelled on the 犬戎 entry);
    counts total 421 -> 423, in_video_range 404 -> 406,
    important_in_range 52 -> 54, map_only 352 unchanged.
    Polygons already merged into dataset/state_polygons.json
    (merge_xichu_han.py, total 442 -> 444).
  full_events_verified.json: NEW key year -206 (2 foundings: 西楚,
    汉）; -202 gains 西楚's fall event (intro rewritten, highlight
    extended); 68 -> 69 key years, 103 -> 106 events,
    duration 277 -> 281 s.
Run: python3 add_xichu_han.py  (refuses to run twice)
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from build_xichu_han_polygons import (load_counties, select,
                                      XICHU_PREFIXES, XICHU_NAMED,
                                      HAN_PREFIXES)
from shapely.geometry import shape


def load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


# ---------------------------------------------------------------- merged
merged = load("merged_states.json")
by_key = {s["merged_key"]: s for s in merged["states"]}
assert "西楚" not in by_key and "汉" not in by_key, "already added"
assert merged["counts"]["total"] == 421
assert merged["counts"]["important_in_range"] == 52
assert merged["counts"]["map_only_in_range"] == 352

# county name lists for the territory_map rows (same selection as the
# polygon builder); 重庆 is a province proxy, not counties.
by_adcode = load_counties()
xc = select(by_adcode, XICHU_PREFIXES, XICHU_NAMED)
hc = select(by_adcode, HAN_PREFIXES, set())
xc_names = sorted({n for n, _g in xc.values()})
hc_names = sorted({n for n, _g in hc.values()})
print(f"西楚 counties: {len(xc_names)}; 汉 counties (陕+川）: {len(hc_names)}")

polys = load("dataset/state_polygons.json")
poly_by_key = {(s["name"], s["start"], s["end"]): s for s in polys["states"]}
for name, s, e in (("西楚", -206, -202), ("汉", -206, -202)):
    assert (name, s, e) in poly_by_key, f"polygon for {name} missing"
    g = shape(poly_by_key[(name, s, e)]["geometry"])
    print(f"{name} polygon: {g.geom_type} {round(g.area, 2)} deg2")

xichu = {
    "merged_key": "西楚", "name": "西楚", "start": -206, "end": -202,
    "intervals": [[-206, -202]], "kind": "important",
    "in_video_range": True, "founder": "项羽（西楚霸王）",
    "capital": "今江苏徐州市（彭城）",
    "territory": "梁、楚九郡，约今江苏北部、安徽北部、河南东部、山东南部一带",
    "territory_provinces": ["江苏省", "安徽省", "河南省", "山东省"],
    "region": "中原", "sources": [],
    "ruling": ("新增重要国家（用户2026-11-30定：补楚汉争霸，填秦汉之间"
               "5年空档）。前206年项羽分封诸侯，自立西楚霸王，都彭城；"
               "前202年垓下之战败于刘邦，自刎乌江，西楚亡。"),
    "polygons": {
        "combine": "single entry: base as-is (no changes).",
        "use": [{"source_key": ["西楚", -206, -202],
                 "applies_to": [-206, -202],
                 "role": "base as-is (13.04 deg2, 单一Polygon)",
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形见 dataset/state_polygons.json 新增条目 "
                  "(dataset/territory_xichu_han_fixes.json 合并入内，备份 "
                  "state_polygons_pre_xichu_han_merge.json）。"],
    },
    "territory_map": {
        "coverage": "full",
        "coverage_note": "新增映射行（不在原 territory_map.json 里）："
                         "counties 106县，覆盖 -206..-202。",
        "source_rows": [{
            "name": "西楚", "start": -206, "source_entry_end": -202,
            "kind": "counties", "units": xc_names,
            "note": ("新增：梁、楚九郡约数，106县（徐州/宿迁/淮安/连云港、"
                     "宿州/淮北/亳州/阜阳/蚌埠/淮南、商丘/周口、菏泽/枣庄"
                     "整地市 + 济宁南部微山/鱼台/金乡/嘉祥、临沂郯城、"
                     "六安东部金安/裕安/霍邱/舒城）。开封/洛阳未计入"
                     "（前206年属河南国/韩，归属不明）；临沂其余各县未计入"
                     "（齐地）。"),
        }],
    },
    "notes": [
        "新增条目（用户2026-11-30定补入；all_states.json 里无此条目）。"
        "前206年项羽分封十八国，自立西楚霸王，都彭城，领梁、楚九郡；"
        "前202年垓下之战败于刘邦，自刎乌江，西楚亡。",
        "疆域约数：106县拼成，13.04平方度，单一Polygon，"
        "中心(116.843, 33.797)。与秦朝、西汉基底几何重叠（两者疆域"
        "本就覆盖此地），但无时间重叠（秦朝止于-207，西汉始于-202），"
        "不影响渲染。",
    ],
}
han = {
    "merged_key": "汉", "name": "汉", "start": -206, "end": -202,
    "intervals": [[-206, -202]], "kind": "important",
    "in_video_range": True, "founder": "刘邦（汉王）",
    "capital": "今陕西汉中市（南郑）",
    "territory": "巴、蜀、汉中三郡，约今陕西南部、四川盆地、重庆一带",
    "territory_provinces": ["陕西省", "四川省", "重庆市"],
    "region": "西南", "sources": [],
    "ruling": ("新增重要国家（用户2026-11-30定：补楚汉争霸，填秦汉之间"
               "5年空档）。前206年刘邦就国汉中，为汉王，领巴、蜀、汉中；"
               "前202年灭项羽，称帝建立西汉——汉是西汉的前身，同一政权"
               "前后两个阶段，不合并、不写成两个无关国家。"),
    "polygons": {
        "combine": "single entry: base as-is (no changes).",
        "use": [{"source_key": ["汉", -206, -202],
                 "applies_to": [-206, -202],
                 "role": "base as-is (30.06 deg2, 单一Polygon)",
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形见 dataset/state_polygons.json 新增条目 "
                  "(dataset/territory_xichu_han_fixes.json 合并入内，备份 "
                  "state_polygons_pre_xichu_han_merge.json）。"],
    },
    "territory_map": {
        "coverage": "full",
        "coverage_note": "新增映射行（不在原 territory_map.json 里）："
                         "counties 151县 + 重庆市省界 proxy，覆盖 -206..-202。",
        "source_rows": [{
            "name": "汉", "start": -206, "source_entry_end": -202,
            "kind": "counties", "units": hc_names,
            "note": ("新增：巴、蜀、汉中三郡约数，151县（汉中/安康 + 四川盆地"
                     "17市）+ 重庆市省界 proxy（china_counties 全表无重庆县级"
                     "数据，按 build_polygons.py 既定做法）。不含攀枝花/凉山/"
                     "阿坝/甘孜（非巴蜀核心）。"),
        }],
    },
    "notes": [
        "新增条目（用户2026-11-30定补入；all_states.json 里无此条目）。"
        "前206年刘邦就国汉中，为汉王；前202年灭项羽称帝，建立西汉。"
        "汉（-206..-202）与西汉（-202..9）是同一政权前后两个阶段："
        "西汉君主表刘邦在位以称帝之年 -202 为准（前206-前202为汉王，"
        "不计），故汉另立君主表（刘邦一人，-206--202）。",
        "疆域约数：151县 + 重庆省界拼成，30.06平方度，单一Polygon，"
        "中心(106.301, 30.825)。与夜郎/徙/筰都/匈奴的几何重叠"
        "（1.2-4.9平方度）均系地图-only 国家的约数疆域，不画填色，"
        "不影响渲染；与秦朝、西汉基底重叠但无时间重叠。",
    ],
}
merged["states"].extend([xichu, han])
c = merged["counts"]
c["total"] = 423
c["in_video_range_-2600_1912"] = 406
c["important_in_range"] = 54
assert c["map_only_in_range"] == 352 and c["out_of_range_after_1912"] == 17
merged["counts_reconciliation"] = (
    "441条原始条目 - 21组合并 = 420个独立国家；+ 新增犬戎 1个 + 新增西楚、"
    "汉 2个 = 423行。视频范围内（start<=1912）406行 = 54重要 + 352地图-only；"
    "范围外（1912年之后建立）17行，全部地图-only。原口径 403 = 420 - 17；"
    "新口径 406 = 403 + 犬戎 + 西楚 + 汉。同名不同实（元、魏国）各计2行，"
    "已含在总数内，不合并。")
merged["rulings_applied"].append(
    "西楚、汉：新增重要国家 -206..-202（用户2026-11-30定：补楚汉争霸，"
    "填秦汉之间5年空档）。西楚疆域梁、楚九郡约数（106县，13.04平方度）；"
    "汉疆域巴、蜀、汉中三郡约数（151县+重庆省界，30.06平方度）。汉是"
    "西汉的前身，不合并。")
merged["sources"][2] = ("dataset/state_polygons.json (444条，含新增犬戎、"
                        "西楚、汉）")
save("merged_states.json", merged)
print("[merged] +西楚、汉；counts 421/404/52 -> 423/406/54")


# ---------------------------------------------------------------- events
ev = load("full_events_verified.json")
key_years = ev["key_years"]
assert len(key_years) == 68, len(key_years)
by_year = {k["year"]: k for k in key_years}
assert -206 not in by_year
assert -207 in by_year and -202 in by_year

new206 = {
    "year": -206,
    "year_label": "公元前206年",
    "events": [
        {"type": "founding", "state": "西楚", "actor": "项羽"},
        {"type": "founding", "state": "汉", "actor": "刘邦"},
    ],
    "intro": "公元前206年项羽分封诸侯，刘邦就国汉中",
    "highlight": ["西楚", "汉"],
    "ruler_panel": "汉",
    "ruler_panel_note": ("同年两建国：项羽分封自立西楚霸王，刘邦就国汉中为汉王。"
                         "君主表用汉（刘邦）——刘邦是此后故事的主线（-207段亦用"
                         "西汉/刘邦的表），且汉承续为西汉；西楚表仅项羽一人。"),
    "notes": ("前206年项羽分封十八国，自立西楚霸王，都彭城，领梁、楚九郡；"
              "刘邦就国汉中，为汉王，领巴、蜀、汉中。秦汉之间5年楚汉相争"
              "的开端。"),
}
key_years.append(new206)

cur202 = by_year[-202]
assert cur202["ruler_panel"] == "西汉"
assert [e["state"] for e in cur202["events"]] == ["西汉"]
cur202["events"] = [
    {"type": "fall", "state": "西楚", "actor": "刘邦"},
    {"type": "founding", "state": "西汉", "actor": "刘邦"},
]
cur202["intro"] = "公元前202年刘邦灭项羽，称帝建立西汉"
cur202["highlight"] = ["西楚", "汉", "西汉"]
cur202["notes"] = ("垓下之战刘邦灭项羽（西楚亡），刘邦称帝，建立西汉。西汉是"
                   "汉（-206..-202，刘邦为汉王）的承续，不是凭空出现："
                   "汉的疆域（巴蜀汉中）即西汉立国之基。")

key_years.sort(key=lambda k: k["year"])
assert len(key_years) == 69, len(key_years)
n_ev = sum(len(k["events"]) for k in key_years)
assert n_ev == 106, n_ev
ev["scope"] = {"start": -2600, "end": 1912, "key_years": 69, "events": 106,
               "duration_seconds": 69 * 4 + 5,
               "rule": "每关键年份一段，每段4秒；片头5秒另计。介绍与君主表规则见 RULES.md §6。"}
save("full_events_verified.json", ev)
print("[events] key years 68 -> 69, events 103 -> 106; "
      "new -206 (西楚、汉立）, -202 gains 西楚亡；duration 277 -> 281 s")
print("DONE add_xichu_han.py")
