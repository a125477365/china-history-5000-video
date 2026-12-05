#!/usr/bin/env python3
"""Generate merged_states_patch_bigfix.json.
Hand items: year sync for the 8 geometry batches.
New entries: 26 items, changes_used [] (base only) -- merged polygons.use
already points at their source_keys; verify that here.
Does NOT modify merged_states.json (coordinator applies).
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE = os.path.dirname(os.path.abspath(__file__))
PATCH = os.path.join(BASE, "merged_states_patch_bigfix.json")


def main():
    merged = json.load(open(os.path.join(BASE, "merged_states.json"), encoding="utf-8"))
    spec = json.load(open(os.path.join(BASE, "new_entries_geometry_spec.json"), encoding="utf-8"))
    uses = {}
    for st in merged["states"]:
        for u in st.get("polygons", {}).get("use", []):
            uses[(st["merged_key"], tuple(u["source_key"]))] = u
    patch = [
        {"state": "唐朝", "add_changes": [622], "remove_changes": [623],
         "note": "唐 623 变化改 622 年 (岭南冯盎降); 619/621/628 年份不变"},
        {"state": "秦国", "source_key": ["秦国", -770, -221],
         "add_changes": [-230], "remove_changes": [],
         "note": "秦加 -230 变化 (韩故地入秦, 含洛阳/新郑); 针对后一片 [-770,-221]"},
        {"state": "魏国（战国）", "add_changes": [], "remove_changes": [-230],
         "note": "魏 -230 变化已删 (洛阳/新郑 -230 年属秦); -230..-226 年恢复为 -306 几何"},
        {"state": "北魏", "add_changes": [469, 498, 505], "remove_changes": [451],
         "note": "删 451 变化 (汉中 451 转移撤销); 加 469 (山东/徐州)、498 (南阳/信阳)、505 (汉中/安康)"},
        {"state": "梁", "add_changes": [505], "remove_changes": [],
         "note": "梁加 505 变化 (=旧基底几何, 505 年失汉中/安康)"},
        {"state": "后秦", "add_changes": [400], "remove_changes": [],
         "note": "后秦加 400 变化 (洛阳 400-417 属后秦); 405 年份不变 (几何改为收缩)"},
        {"state": "明郑（东宁）", "add_changes": [1662], "remove_changes": [],
         "note": "明郑加 1662 变化 (全岛); 1663 年份不变"},
        {"state": "后梁", "add_changes": [910], "remove_changes": [],
         "note": "后梁加 910 变化 (失河北三镇, 915 年邯郸不再双重绘制)"},
        {"state": "晋", "add_changes": [910], "remove_changes": [],
         "note": "晋加 910 变化 (河北三镇归晋); 913 年份不变 (几何重建)"},
        {"state": "辽", "source_key": ["辽", 907, 1125],
         "source_key_new": ["辽", 916, 1125],
         "add_changes": [], "remove_changes": [],
         "note": "polygons 条目已改名 (辽,916,1125); merged use 的 source_key 须同步由 907 改 916,"
                 " 否则 Engine 报 no polygon entry、辽全程不画; applies_to 已是 [916,1125] 不动;"
                 " changes_used 不变 (913 仍为 governing 变化, 911 仍 ignored)"},
    ]
    for e in spec["entries"]:
        key = (e["merged_key"], (e["name"], e["start"], e["end"]))
        if key in uses:
            assert uses[key].get("changes_used", []) == [], "changes_used not [] for %s" % (key,)
            patch.append({"state": e["merged_key"],
                          "source_key": [e["name"], e["start"], e["end"]],
                          "add_changes": [], "remove_changes": [],
                          "note": "新条目, changes_used [] (base only); merged polygons.use 已指向该 source_key"})
        else:
            patch.append({"state": e["merged_key"],
                          "source_key": [e["name"], e["start"], e["end"]],
                          "add_changes": [], "remove_changes": [],
                          "note": "NOT YET IN merged_states.json — 需事件组/协调员新增 merged 行, polygons.use 指"
                                  "向该 source_key, changes_used [] (base only); 几何已在 state_polygons.json 内"})
    with open(PATCH, "w", encoding="utf-8") as f:
        json.dump(patch, f, ensure_ascii=False, indent=2)
    print("wrote %s (%d items: 10 hand items + 26 new entries)" % (PATCH, len(patch)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
