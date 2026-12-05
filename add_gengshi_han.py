#!/usr/bin/env python3
"""Promote 更始汉 (23..25) to an important state; fill the 23-24 gap.

User decision 2026-11-30: 新朝 ends 23, 东汉 starts 25 — the [23,25)
stretch (2 years, one 4 s segment) is the last multi-segment gap
with no timeline band. 更始汉 fills it, same pattern as 西楚/汉
(add_xichu_han.py): it is already in the data (merged_states.json
kind=map-only, polygon already in dataset/state_polygons.json,
63.46 deg2), so no new polygon work is needed.

Edits (on top of the current files, NOT a revert of any backup):
  merged_states.json: 更始汉 kind map-only -> important; counts
    important_in_range 54 -> 55, map_only_in_range 352 -> 351;
    total 423 and in_video_range 406 unchanged.
  full_events_verified.json: NO new key year (23 and 25 already
    are); 23 gains a 更始汉 founding event (panel -> 更始汉）,
    25 gains a 更始汉 fall event (panel stays 东汉）; 106 -> 108
    events, key years stay 69, duration stays 281 s.
    Also fixes two stale comments: -256 (秦国 is now one of the
    9 main vassals with a ruler list; panel stays 东周 per user
    decision) and -771 (犬戎 joined the dataset 2026-11-29, has a
    map entry; NEEDS DECISION closed).
  full_rulers.json: append 更始汉 ruler table LAST (刘玄一人，
    23-25, 更始帝）.
Run: python3 add_gengshi_han.py  (refuses to run twice)
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))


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
gs = by_key["更始汉"]
assert gs["kind"] == "map-only", f"更始汉 kind already {gs['kind']}"
assert merged["counts"]["total"] == 423
assert merged["counts"]["in_video_range_-2600_1912"] == 406
assert merged["counts"]["important_in_range"] == 54
assert merged["counts"]["map_only_in_range"] == 352

gs["kind"] = "important"
gs["ruling"] = ("改为重要国家（用户2026-11-30定：填23-24年空档）。23年"
                "绿林军立刘玄为帝，国号汉，史称更始帝；25年赤眉军攻入"
                "长安，刘玄投降被杀，更始汉亡；同年刘秀建立东汉。")
gs["notes"].append(
    "疆域约数：整省拼图，63.46平方度，中心(114.061, 34.434)。与新朝、"
    "东汉基底几何重叠（疆域本就覆盖此地），但无时间重叠（新朝止于"
    "23年，东汉始于25年），不影响渲染。")
c = merged["counts"]
c["important_in_range"] = 55
c["map_only_in_range"] = 351
merged["counts_reconciliation"] = (
    "441条原始条目 - 21组合并 = 420个独立国家；+ 新增犬戎 1个 + 新增西楚、"
    "汉 2个 = 423行。视频范围内（start<=1912）406行 = 55重要 + 351地图-only；"
    "范围外（1912年之后建立）17行，全部地图-only。原口径 403 = 420 - 17；"
    "新口径 406 = 403 + 犬戎 + 西楚 + 汉。同名不同实（元、魏国）各计2行，"
    "已含在总数内，不合并。更始汉（23-25）由地图-only改为重要国家"
    "（用户2026-11-30定，填23-24年空档），总数不变。")
merged["rulings_applied"].append(
    "更始汉：由地图-only改为重要国家（用户2026-11-30定：填新朝亡"
    "（23年）与东汉立（25年）之间的2年空档）。更始汉疆域已有"
    "（state_polygons.json，63.46平方度，无需新建多边形）；君主仅"
    "刘玄一人（更始帝，23-25）。")
save("merged_states.json", merged)
print("[merged] 更始汉 map-only -> important; counts 54/352 -> 55/351")


# ---------------------------------------------------------------- events
ev = load("full_events_verified.json")
key_years = ev["key_years"]
assert len(key_years) == 69, len(key_years)
by_year = {k["year"]: k for k in key_years}
assert sum(len(k["events"]) for k in key_years) == 106

y23 = by_year[23]
assert y23["ruler_panel"] == "新朝"
assert [e["state"] for e in y23["events"]] == ["新朝"]
y23["events"] = [
    {"type": "fall", "state": "新朝", "actor": "绿林军"},
    {"type": "founding", "state": "更始汉", "actor": "刘玄"},
]
y23["intro"] = "23年绿林军攻入长安，新朝灭亡，刘玄称帝建立更始汉"
y23["highlight"] = ["新朝", "更始汉"]
y23["ruler_panel"] = "更始汉"
y23["ruler_panel_note"] = (
    "同年新朝亡、更始汉立：绿林军不是国家，无君主表；按 RULES §6 B类"
    "（灭亡与新国建立同年），君主表用新立的更始汉（刘玄一人），不用"
    "亡国者新朝（王莽）的表。")
y23["notes"] = (
    "23年绿林军立刘玄为帝（更始帝），更始汉建立；同年绿林军攻入长安，"
    "王莽被杀，新朝亡。更始汉填补23-25年空档（新朝亡于23年，东汉立于"
    "25年）。")

y25 = by_year[25]
assert y25["ruler_panel"] == "东汉"
assert [e["state"] for e in y25["events"]] == ["东汉"]
y25["events"] = [
    {"type": "fall", "state": "更始汉", "actor": "赤眉军"},
    {"type": "founding", "state": "东汉", "actor": "刘秀"},
]
y25["intro"] = "25年刘秀建立东汉，更始汉灭亡"
y25["highlight"] = ["东汉", "更始汉"]
y25["ruler_panel"] = "东汉"
y25["ruler_panel_note"] = (
    "同年更始汉亡、东汉立：君主表用东汉（刘秀是此后主线）；更始汉是"
    "新朝与东汉之间的过渡政权，仅刘玄一人（见更始汉君主表）。")
y25["notes"] = (
    "25年刘秀称帝，建立东汉；同年赤眉军攻入长安，更始帝刘玄投降被杀，"
    "更始汉亡。")

# Stale comments (both in this file only).
y256 = by_year[-256]
assert y256["ruler_panel"] == "东周"
y256["ruler_panel_note"] = (
    "灭国者秦国现为9诸侯之一（用户2026-11-30定），有君主表；按用户决定，"
    "君主表仍用亡国者东周自己的表（东周是容器王朝，-770/-256两处均用"
    "自己的表）。")
y771 = by_year[-771]
assert y771["ruler_panel"] == "西周"
y771["ruler_panel_note"] = (
    "灭国者犬戎已于2026-11-29加入数据集（有地图条目），但无君主表；"
    "君主表仍用亡国者西周自己的表。")

n_ev = sum(len(k["events"]) for k in key_years)
assert n_ev == 108, n_ev
ev["scope"] = {"start": -2600, "end": 1912, "key_years": 69, "events": 108,
               "duration_seconds": 69 * 4 + 5,
               "rule": "每关键年份一段，每段4秒；片头5秒另计。介绍与君主表规则见 RULES.md §6。"}
save("full_events_verified.json", ev)
print("[events] key years stay 69, events 106 -> 108; "
      "23 gains 更始汉立 (panel 更始汉）, 25 gains 更始汉亡 (panel 东汉）; "
      "-256/-771 stale notes fixed")


# ---------------------------------------------------------------- rulers
rulers = load("full_rulers.json")
assert "更始汉" not in rulers["rulers"], "更始汉 already in rulers"
assert len(rulers["rulers"]) == 54, len(rulers["rulers"])
rulers["rulers"]["更始汉"] = {
    "rulers": [{"name": "刘玄", "reign": "23-25", "title": "更始帝"}],
    "source": "维基百科中国君主列表/更始汉：刘玄23-25年一帝（更始帝）。",
    "state_name": "更始汉",
    "state_years": "23-25",
}
save("full_rulers.json", rulers)
print("[rulers] +更始汉 (刘玄一人，23-25，更始帝）, appended last; "
      "total 54 -> 55")
print("DONE add_gengshi_han.py")
