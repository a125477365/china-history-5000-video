#!/usr/bin/env python3
"""Compare a rebuilt state_polygons.json (build_polygons.py + overlays)
against the current dataset/state_polygons.json, per version.

Usage: python compare_rebuilt.py [--rebuilt PATH] [--current PATH]
Defaults: /tmp/state_polygons_rebuilt.json vs dataset/state_polygons.json.

Classification per version (base / change year), thresholds per task:
  identical: area diff <= 1e-6 % AND bounds diff <= 1e-6 deg
             AND coordinate count equal (shape check)
  identical* : area+bounds identical but coordinate count differs
             (same shape up to vertex density; listed separately)
  micro    : area diff <= 0.1% AND bounds diff <= 0.01 deg
  diff     : area diff > 0.1% OR bounds diff > 0.01 deg
  null_mismatch / missing_in_rebuilt / rebuilt_only_version
Field differences (end/start/kind) for paired states are listed
separately from geometry differences. Writes a report to
backups/20261205-layered-replay/rebuild_comparison_report.md (+ .json).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_overlays import VersionIndex, compare_stats, vkey, fmt_key

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT_DIR = os.path.join(BASE, "backups", "20261205-layered-replay")
AREA_PCT = 0.1
BOUNDS_DEG = 0.01
EXACT_EPS = 1e-6


def count_coords(g):
    if g is None:
        return 0
    t = g["type"]
    if t == "Polygon":
        return sum(len(r) for r in g["coordinates"])
    if t == "MultiPolygon":
        return sum(len(r) for p in g["coordinates"] for r in p)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuilt", default="/tmp/state_polygons_rebuilt.json")
    ap.add_argument("--current",
                    default=os.path.join(BASE, "dataset", "state_polygons.json"))
    args = ap.parse_args()
    cur_raw = json.load(open(args.current, encoding="utf-8"))
    reb_raw = json.load(open(args.rebuilt, encoding="utf-8"))
    cur = VersionIndex(cur_raw["states"])
    reb = VersionIndex(reb_raw["states"])
    print(f"current: {len(cur_raw['states'])} states, {len(cur.vstats)} versions")
    print(f"rebuilt: {len(reb_raw['states'])} states, {len(reb.vstats)} versions")

    # ---- disciplined pairing: current -> rebuilt ----
    pair = {}
    paired_reb = set()
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in reb.by_key:
            pair[ck] = (ck, "exact")
            paired_reb.add(ck)
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in pair:
            continue
        cands = [fk for fk in reb.by_key if fk not in paired_reb
                 and fk[0] == c["name"] and fk[2] == c["end"]]
        if len(cands) == 1:
            pair[ck] = (cands[0], "fallback-end")
            paired_reb.add(cands[0])
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in pair:
            continue
        cands = [fk for fk in reb.by_key if fk not in paired_reb
                 and fk[0] == c["name"] and fk[1] == c["start"]]
        if len(cands) == 1:
            pair[ck] = (cands[0], "fallback-start")
            paired_reb.add(cands[0])
    unpaired_cur = [ck for ck in cur.by_key if ck not in pair]
    unpaired_reb = [fk for fk in reb.by_key if fk not in paired_reb]

    # ---- field diffs for paired states ----
    field_diffs = []
    for ck, (fk, rule) in pair.items():
        cs = cur.by_key[ck]
        rs = reb.by_key[fk]
        diffs = []
        if cs["start"] != rs["start"]:
            diffs.append(f"start {cs['start']} -> {rs['start']}")
        if cs["end"] != rs["end"]:
            diffs.append(f"end {cs['end']} -> {rs['end']}")
        if cs["kind"] != rs["kind"]:
            diffs.append(f"kind {cs['kind']} -> {rs['kind']}")
        if diffs:
            field_diffs.append({"state": f"{ck[0]} {ck[1]}-{ck[2]}",
                                "rule": rule, "diffs": diffs,
                                "rebuilt_key": f"{fk[0]} {fk[1]}-{fk[2]}"})

    # ---- per-version geometry comparison ----
    results = {}
    for ck, (fk, rule) in pair.items():
        years = set()
        for k in cur.vstats:
            if k[:3] == ck:
                years.add(k[3])
        for k in reb.vstats:
            if k[:3] == fk:
                years.add(k[3])
        for y in sorted(years, key=lambda v: (v is not None, v if v is not None else 0)):
            ck_v = vkey(ck[0], ck[1], ck[2], y)
            fk_v = vkey(fk[0], fk[1], fk[2], y)
            cs = cur.vstats.get(ck_v, {"area": None, "bounds": None})
            rs = reb.vstats.get(fk_v, {"area": None, "bounds": None})
            if ck_v not in cur.vstats and fk_v in reb.vstats:
                st = {"status": "rebuilt_only_version", "area_diff_pct": None,
                      "bounds_diff": None}
            elif fk_v not in reb.vstats and ck_v in cur.vstats:
                st = {"status": "missing_in_rebuilt", "area_diff_pct": None,
                      "bounds_diff": None}
            else:
                st = compare_stats(cs["area"], cs["bounds"],
                                   rs["area"], rs["bounds"])
                if st["status"] == "identical":
                    cg = cur.version_geom(ck[0], ck[1], ck[2], y)
                    rg = reb.version_geom(fk[0], fk[1], fk[2], y)
                    cc, rc = count_coords(cg), count_coords(rg)
                    if cc != rc:
                        st = dict(st, status="identical*",
                                  coord_count_cur=cc, coord_count_reb=rc)
            results[ck_v] = dict(st, pair_rule=rule, rebuilt_key=fk_v,
                                 cur_area=cs["area"], reb_area=rs["area"])
    for ck in unpaired_cur:
        for k in list(cur.vstats):
            if k[:3] == ck:
                results[k] = {"status": "missing_in_rebuilt",
                              "area_diff_pct": None, "bounds_diff": None,
                              "pair_rule": "unpaired", "rebuilt_key": None,
                              "cur_area": cur.vstats[k]["area"],
                              "reb_area": None}

    from collections import Counter
    counts = Counter(r["status"] for r in results.values())
    print(f"versions compared: {len(results)}; {dict(counts)}")
    print(f"unpaired current states: {unpaired_cur}")
    print(f"unpaired rebuilt states: {unpaired_reb}")
    print(f"field diffs (paired states): {len(field_diffs)}")
    for f in field_diffs:
        print(f"  FIELD {f['state']} [{f['rule']}] -> {f['rebuilt_key']}: "
              f"{'; '.join(f['diffs'])}")
    non_ident = {k: r for k, r in results.items()
                 if r["status"] not in ("identical", "identical*")}
    print(f"non-identical versions: {len(non_ident)}")
    for k, r in sorted(non_ident.items(),
                       key=lambda kv: (kv[0][0], kv[0][1], kv[0][2],
                                       kv[0][3] is not None,
                                       kv[0][3] if kv[0][3] is not None else 0)):
        print(f"  {r['status']:>20} {fmt_key(k)}: area_diff={r['area_diff_pct']} "
              f"bounds_diff={r['bounds_diff']} cur_area={r['cur_area']} "
              f"reb_area={r['reb_area']} [{r['pair_rule']}]")
    ident_star = {k: r for k, r in results.items()
                  if r["status"] == "identical*"}
    if ident_star:
        print(f"identical* (same area+bounds, different vertex count): "
              f"{len(ident_star)}")
        for k, r in sorted(ident_star.items()):
            print(f"  IDENTICAL* {fmt_key(k)}: coords cur={r['coord_count_cur']} "
                  f"reb={r['coord_count_reb']}")

    report = {
        "current_states": len(cur_raw["states"]),
        "rebuilt_states": len(reb_raw["states"]),
        "versions_compared": len(results),
        "counts": dict(counts),
        "unpaired_current_states": [f"{c[0]} {c[1]}-{c[2]}" for c in unpaired_cur],
        "unpaired_rebuilt_states": [f"{c[0]} {c[1]}-{c[2]}" for c in unpaired_reb],
        "field_diffs": field_diffs,
        "non_identical": [{**r, "key": fmt_key(k),
                           "rebuilt_key": (f"{r['rebuilt_key'][0]} {r['rebuilt_key'][1]}-"
                                           f"{r['rebuilt_key'][2]}"
                                           if r["rebuilt_key"] else None)}
                          for k, r in sorted(non_ident.items())],
        "identical_star": [{**r, "key": fmt_key(k)} for k, r in
                           sorted(ident_star.items())],
    }
    with open(os.path.join(REPORT_DIR, "rebuild_comparison_report.json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    lines = ["# 重建 vs 当前文件比对报告（分层回放 · compare_rebuilt.py）\n",
             "日期：2026-12-05。输入：当前 `dataset/state_polygons.json` 与 "
             "`/tmp/state_polygons_rebuilt.json`（build_polygons.py + "
             "territory_overlays.json，MD5 `4e42c819…`）。阈值：一致 ≤1e-6，"
             "微小差异 ≤0.1% 面积且 ≤0.01° bounds，差异 >0.1% 或 >0.01°；"
             "identical* 表示面积+bounds 一致但顶点数不同。\n",
             "## 1. 总览\n",
             f"- 当前：{report['current_states']} states；重建：{report['rebuilt_states']} states",
             f"- 比对 version 总数：{report['versions_compared']}；{report['counts']}",
             f"- 未配对的当前 state：{report['unpaired_current_states'] or '无'}；"
             f"未配对的重建 state：{report['unpaired_rebuilt_states'] or '无'}\n",
             "## 2. 字段差异（end/start/kind，预期差异，与几何差异分开）\n"]
    if not field_diffs:
        lines.append("无。\n")
    for fd in field_diffs:
        lines.append(f"- {fd['state']} [{fd['rule']}] -> {fd['rebuilt_key']}："
                     f"{'; '.join(fd['diffs'])}")
    lines.append("\n## 3. 非一致 version 清单\n")
    if not report["non_identical"]:
        lines.append("无——全部复现。\n")
    for r in report["non_identical"]:
        lines.append(f"- {r['key']}：{r['status']}，面积差 {r['area_diff_pct']}%，"
                     f"bounds 差 {r['bounds_diff']}°，当前面积 {r['cur_area']}，"
                     f"重建面积 {r['reb_area']} [{r['pair_rule']}]")
    lines.append("\n## 4. identical*（面积+bounds 一致、顶点数不同）\n")
    if not report["identical_star"]:
        lines.append("无。\n")
    for r in report["identical_star"]:
        lines.append(f"- {r['key']}：顶点数 当前 {r['coord_count_cur']} / "
                     f"重建 {r['coord_count_reb']}")
    with open(os.path.join(REPORT_DIR, "rebuild_comparison_report.md"),
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("comparison report written to backups/20261205-layered-replay/")


if __name__ == "__main__":
    main()
