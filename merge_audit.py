#!/usr/bin/env python3
"""Merge the full territory audit into dataset/state_polygons.json.
Writes the merged data to a TEMP file first; the caller validates it and
only then replaces the target.
"""
import json
import os
import shutil
import sys
from shapely.geometry import shape

BASE = os.path.expanduser("~/workspace/vibe-knowledge/china-history-5000")
DS = os.path.join(BASE, "dataset")
SRC = os.path.join(DS, "state_polygons.json")
BACKUP = os.path.join(DS, "state_polygons_pre_audit_merge.json")
FIXES = os.path.join(DS, "territory_audit_fixes.json")
GADM = "/tmp/gadm_mng_0.json"
TMP = os.path.join(DS, "state_polygons_merged_tmp.json")


def key(e):
    return (e["name"], str(e["start"]), str(e["end"]))


def area(geom):
    if geom is None:
        return None
    return round(shape(geom).area, 2)


def main():
    shutil.copy2(SRC, BACKUP)
    print("backup:", BACKUP)

    with open(SRC, encoding="utf-8") as f:
        target = json.load(f)
    with open(FIXES, encoding="utf-8") as f:
        fixes = json.load(f)

    states = target["states"]
    assert len(states) == 441, "expected 441 entries, got %d" % len(states)
    idx = {key(e): e for e in states}
    assert len(idx) == 441, "duplicate keys in target"

    applied = []
    skipped = []

    for fe in fixes["states"]:
        k = key(fe)
        te = idx.get(k)
        assert te is not None, "audit entry has no target match: %r" % (k,)
        name = fe["name"]
        if name == "中华人民共和国" and fe["start"] == 1949:
            skipped.append((k, "PRC base kept at 965.09 (endpoint示意); audit 702.90 not applied"))
            continue
        if name == "陕甘宁边区":
            te["geometry"] = None
            te["kind"] = "none"
            te["changes"] = []
            te["note"] = (
                "【用户 2026-11-29 决定：不用画】本条目不进地图（不绘图）。"
                "延安一带按中华民国画：1937-1948 年中华民国疆域覆盖该区"
                "（1937 变化 572.26、1945 变化 964.23、1948 变化 872.49 均含该区），"
                "1949 年为中华人民共和国（965.09 全国）。"
                "原审计基底 9.53 平方度（1937 年 12 月 26 县表）未采用；"
                "面积缺口（29 县表约 9.5 平方度 vs 文献 129,603 平方公里）见审计报告。"
                "【无几何】用户决定不绘图的条目。"
            )
            skipped.append((k, "陕甘宁边区 excluded per user decision 2026-11-29 (不用画); geometry set to null"))
            continue
        te["geometry"] = fe["geometry"]
        te["changes"] = fe["changes"]
        te["kind"] = fe["kind"]
        te["note"] = fe["note"]
        applied.append(k)

    print("audit entries applied: %d, skipped: %d" % (len(applied), len(skipped)))

    xue = idx[("薛国", "-2000", "-327")]
    alt_note = (
        "【灭亡年份】本条目终年用 -327（Wikipedia 信息框，齐魏共灭薛）；"
        "另有说法 -279（Wikipedia 正文，田文死后诸子争立、齐魏共灭薛）。"
    )
    if "-279" not in xue["note"]:
        xue["note"] = xue["note"] + " " + alt_note
    print("薛国 (-2000,-327) note updated with -279 alternative")

    with open(GADM, encoding="utf-8") as f:
        gadm = json.load(f)
    assert len(gadm["features"]) == 1
    mng_geom = gadm["features"][0]["geometry"]
    mng_shape = shape(mng_geom)
    assert mng_shape.is_valid and not mng_shape.is_empty
    shutil.copy2(GADM, os.path.join(DS, "gadm41_MNG_0.json"))
    wm = idx[("外蒙古", "1911", "1949")]
    old_area = area(wm["geometry"])
    wm["geometry"] = mng_geom
    wm["kind"] = "provinces"
    wm["changes"] = []
    wm["note"] = (
        "【外蒙古几何】用 GADM level-0 蒙古国边界（dataset/gadm41_MNG_0.json，"
        "GADM v4.1, CC BY；WGS84 lon/lat），184.83 平方度，取代原内蒙古自治区代理"
        "（%s 平方度）。实控为今蒙古国全境（1911-1949）。"
        % old_area
    )
    print("外蒙古 geometry replaced: %s -> %.2f deg2 (GADM MNG_0)" % (old_area, mng_shape.area))

    def final_geom(entry):
        ch = entry.get("changes", [])
        if ch:
            return ch[-1]["geometry"]
        return entry["geometry"]

    alignments = []

    chu_p02 = idx[("楚国", "-1046", "-476")]
    chu_p03 = idx[("楚国", "-1046", "-223")]
    chu_final = final_geom(chu_p02)
    old_base = area(chu_p03["geometry"])
    chu_p03["geometry"] = chu_final
    chu_p03["note"] = chu_p03["note"] + (
        " 【切片对齐】基底改为 P02 切片 -478 年终态 38.83 平方度（原 57.54 "
        "建在已证伪的 45.27 峰值毯子上；P02 为县级逐步重建，更精确；"
        "江西中南部/铜仁的加入在 -476 年无确证，不采用）。"
    )
    alignments.append(["楚国", "P03 base %s -> P02 final %s" % (old_base, area(chu_final))])

    qin_p02 = idx[("秦国", "-900", "-476")]
    qin_p03 = idx[("秦国", "-770", "-221")]
    qin_base = qin_p03["geometry"]
    qin_p02["changes"] = sorted(
        qin_p02["changes"] + [{"year": -476, "geometry": qin_base}],
        key=lambda c: c["year"],
    )
    qin_p02["note"] = qin_p02["note"] + (
        " 【切片对齐】补 -476 变化（9.56 平方度）＝ P03 切片基底；"
        "P03 基底是 P02 映射的明确修正（减上郡/庆阳平凉/汉中/安康，-476 年非秦之地）。"
    )
    alignments.append(["秦国", "P02 + -476 change 9.56 (= P03 base)"])

    yue_p02 = idx[("越国", "-2000", "-476")]
    yue_p03 = idx[("越国", "-510", "-334")]
    yue_base = yue_p03["geometry"]
    yue_p02["changes"] = sorted(
        yue_p02["changes"] + [{"year": -473, "geometry": yue_base}],
        key=lambda c: c["year"],
    )
    yue_p02["note"] = yue_p02["note"] + (
        " 【切片对齐】补 -473 变化（14.98 平方度）＝ P03 切片基底；"
        "P03 基底明确为灭吴（-473）后的 -476 年疆域，P02 切片原缺此步。"
    )
    alignments.append(["越国", "P02 + -473 change 14.98 (= P03 base, post-灭吴)"])

    qi_p02 = idx[("齐国", "-1046", "-476")]
    qi_p03 = idx[("齐国", "-1046", "-221")]
    qi_final = final_geom(qi_p02)
    old_base = area(qi_p03["geometry"])
    qi_p03["geometry"] = qi_final
    qi_p03["note"] = qi_p03["note"] + (
        " 【切片对齐】基底改为 P02 切片 -567 年终态 7.48 平方度（原 9.70；"
        "所补德州/聊城/泰安 22 县的依据是 -334 年齐威王西界，晚于 -476，不应进基底）。"
    )
    alignments.append(["齐国", "P03 base %s -> P02 final %s" % (old_base, area(qi_final))])

    print("alignments:", alignments)
    print("flagged unresolved: 蜀国, 燕国, 宋国")

    target["total"] = len(states)
    with open(TMP, "w", encoding="utf-8") as f:
        json.dump(target, f, ensure_ascii=False)
    print("wrote merged temp file:", TMP, "(%d entries)" % len(states))

    with open("/tmp/merge_summary.json", "w", encoding="utf-8") as f:
        json.dump(
            {"applied": [list(k) for k in applied],
             "skipped": [[list(k), r] for k, r in skipped],
             "alignments": alignments},
            f, ensure_ascii=False,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
