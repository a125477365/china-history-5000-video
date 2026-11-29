#!/usr/bin/env python3
"""Build merged_states.json + merged_territory_map.json for the full video.

Authoritative merged state list replacing a direct read of the 441 raw
entries in dataset/all_states.json. Applies the decided rulings from
VERIFICATION_FULL_VIDEO.md §7 (blocking item 1); does NOT modify
all_states.json, territory_map.json, RULES.md, FULL_SCOPE.md,
FULL_PERIOD_TITLES.md or the skill file.

Merge rules
- 21 groups of same-state restatements -> 1 row each (union range, or the
  decided end year where the coordinator ruled on a contradiction).
- Homonyms 元 / 魏国 stay TWO rows each (different polities).
- 犬戎 added as a new map-only row (-771..-771); its polygon was merged
  into dataset/state_polygons.json via territory_quanrong_fixes.json.
- Polygon use: the two slices of a merged state are NOT unioned into one
  geometry. They are spliced at the period boundary -476/-475: the
  period_02 slice timeline governs years <= -476, the later slice timeline
  governs years >= -475 (its governing geometry at -475 is its base, or
  its latest change dated <= -475). The later slice's earlier changes are
  ignored (superseded before the splice). Splice discontinuities
  (A-final area vs B-start area) are recorded per state, not smoothed.
- Two-interval states (吐谷浑， 费国）: per-interval use; gap years not drawn.

Run with the venv python: ~/.venvs/china5000/bin/python build_merged_states.py
"""
import json
import os
import re
import sys
from collections import defaultdict

from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")

# ---------------------------------------------------------------- rulings
# name -> decided end year (coordinator rulings, VERIFICATION_FULL_VIDEO §7)
RULED_END = {
    "越国": (-306, "通说楚灭越前306年；注明-334之说（分期03条目end -334；另分期02 notes内“楚怀王时”与“楚威王”自相矛盾）。"),
    "薛国": (-327, "条目值；分期03条目“前327年齐魏灭薛”；注明-298之说（分期02 notes）与-279之说（分期03 notes：田文死后约前279年）。"),
    "任国": (-221, "条目值；为秦所并约-221；注明灭于齐约-300之说（分期02 notes）。"),
    "郳国": (-335, "条目值；注明-325之说（分期02 notes）与-261..-255之说（分期03 notes所引）。"),
}
# name -> (intervals, ruling note) for the two-interval states
TWO_INTERVAL = {
    "吐谷浑": ([[313, 371], [405, 663]],
               "两段区间：371年为前秦所灭、405年复国，372..404年灭亡期不画。"
               "并集313..663会抹掉该灭亡期，故不用单区间。"),
    "费国": ([[-1046, -476], [-350, -249]],
            "两段区间：按西秦先例（单一条目385..431而notes记400年灭、409年复国）；"
            "断档-475..-351年不画。分期02条目自承存疑（或只是鲁季孙氏采邑）。"),
}
# minor variants recorded in notes (do not block)
VARIANTS = {
    "卫国": "始年两说：-1046（分期03）/-1040（分期02，取前1040）；并集取-1046。",
    "巴国": "始年两说：-1046（分期02，约数）/-1000（分期03，约公元前1000年左右）；并集取-1046。",
    "蜀国": "始年两说：-1046（分期02，约数）/-1000（分期03，开明王朝约前1000年左右）；并集取-1046。",
    "秦国": "始年两说：-900（非子封秦邑）/-770（秦襄公正式立国）；并集取-900（与FULL_SCOPE举例一致）。",
    "鲁国": "终年三说：-256（分期03，楚考烈王灭鲁）/-249（一说）/-255（一说，楚取鲁）；并集取-256。",
    "郯国": "灭国者两说：楚（分期02，前414年楚灭）/越（分期03，约前414年越王朱勾灭郯；另有一说前418年）；年份一致，取-414。",
    "滕国": "终年两说：-296（本表取）/-297（一说）；另前414年一度为越王朱勾所灭、不久复国。",
}
HOMONYM_KEYS = {
    ("元", -1250): "元（甲骨文方国）",
    ("元", 1271): "元（元朝）",
    ("魏国", -1046): "魏国（西周姬姓）",
    ("魏国", -403): "魏国（战国）",
}
# 21 merged groups, in the order listed in VERIFICATION_A §1e
MERGE_GROUPS = ["任国", "卫国", "吐谷浑", "宋国", "巴国", "杞国", "楚国", "滕国",
                "燕国", "秦国", "莒国", "蔡国", "薛国", "蜀国", "费国", "越国",
                "郑国", "郯国", "郳国", "鲁国", "齐国"]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def geom_area(geom):
    if geom is None:
        return None
    return round(shape(geom).area, 2)


def governing_geometry(entry, year):
    """Geometry of a state_polygons entry as of `year` (replacement
    semantics: latest change <= year, else base). Returns (source, area)."""
    base_area = geom_area(entry.get("geometry"))
    gov = ("base", base_area)
    for c in entry.get("changes", []):
        if c["year"] <= year:
            gov = (f"change {c['year']}", geom_area(c.get("geometry")))
    return gov


def final_geometry(entry, year):
    return governing_geometry(entry, year)


def main():
    all_states = load_json(os.path.join(DS, "all_states.json"))["states"]
    tm_rows = load_json(os.path.join(DS, "territory_map.json"))["states"]
    polys = load_json(os.path.join(DS, "state_polygons.json"))["states"]
    assert len(all_states) == 441, len(all_states)
    assert len(tm_rows) == 441, len(tm_rows)
    assert len(polys) == 442, f"state_polygons should be 442 after 犬戎 merge, got {len(polys)}"

    # period file per (name, start, end)
    period_of = {}
    for fn in sorted(os.listdir(DS)):
        if fn.startswith("period_") and fn.endswith(".json"):
            for s in load_json(os.path.join(DS, fn))["states"]:
                period_of[(s["name"], s["start"], s["end"])] = fn
    assert len(period_of) == 441

    # territory_map rows pair to all_states entries per name, in file order
    tm_by_name = defaultdict(list)
    for r in tm_rows:
        tm_by_name[r["name"]].append(r)
    st_by_name = defaultdict(list)
    for s in all_states:
        st_by_name[s["name"]].append(s)
    tm_paired = {}  # (name,start,end) -> tm row
    for name, entries in st_by_name.items():
        rows = tm_by_name[name]
        assert len(rows) == len(entries), f"tm/all_states count mismatch for {name}"
        for s, r in zip(entries, rows):
            assert r["name"] == s["name"] and r["start"] == s["start"], \
                f"tm pairing mismatch for {name}"
            tm_paired[(s["name"], s["start"], s["end"])] = r

    poly_by_key = {(e["name"], e["start"], e["end"]): e for e in polys}
    assert len(poly_by_key) == 442
    assert ("犬戎", -771, -771) in poly_by_key, "犬戎 polygon missing"

    # FULL_SCOPE §(a) important states
    important = {}  # name -> (start, end)
    with open(os.path.join(BASE, "FULL_SCOPE.md"), encoding="utf-8") as f:
        scope_text = f.read()
    for m in re.finditer(
            r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|",
            scope_text, re.M):
        name = m.group(2).strip()
        if name in ("国家",):
            continue
        def _yr(tok):
            tok = tok.strip()
            if tok.endswith("BCE"):
                return -int(tok.split()[0])
            return int(tok)
        try:
            important[name] = (_yr(m.group(3)), _yr(m.group(4)))
        except ValueError:
            continue
    assert len(important) == 43, f"parsed {len(important)} important states"
    print(f"important states parsed from FULL_SCOPE §(a): {len(important)}")

    # ---- polygon splice spec for one merged group ----
    def poly_spec(name, entries, merged_start, merged_end, intervals):
        """entries: source state_polygons entries sorted by (start, end).
        Returns (use_list, combine_note, splice_notes)."""
        keys = [(e["name"], e["start"], e["end"]) for e in entries]
        use = []
        notes = []
        if name == "吐谷浑":
            b5 = next(e for e in entries if (e["start"], e["end"]) == (313, 663))
            a4 = next(e for e in entries if (e["start"], e["end"]) == (329, 589))
            use = [
                {"source_key": [b5["name"], b5["start"], b5["end"]],
                 "applies_to": [313, 371],
                 "role": "interval 1: base (0.38 deg2, 枹罕周边） + change 329 (44.35 deg2)",
                 "changes_used": [329], "changes_ignored": []},
                {"source_key": [b5["name"], b5["start"], b5["end"]],
                 "applies_to": [405, 663],
                 "role": "interval 2: governing geometry at 405 is change 329 (44.35 deg2); "
                         "then change 414 (47.13 deg2), change 500 (89.33 deg2)",
                 "changes_used": [414, 500], "changes_ignored": []},
            ]
            notes.append(
                "分期04条目 (329..589, base 72.14 deg2) 已废弃不用：其基底是审计前的"
                "极盛疆域，不是分期建国疆域；分期05条目 (313..663) 的分期时间线"
                "（base 0.38 -> 329年44.35 -> 414年47.13 -> 500年89.33）是已审计的版本。"
                "405年复国时疆域取329年变化值（405年变化与基底相同，属复述）。")
            notes.append(" gap 372..404 不画（灭亡期）。")
            return use, ("per-interval: use ONLY the (313..663) entry, separately "
                        "for each interval; the (329..589) entry is superseded and "
                        "must not be used; gap years 372..404 not drawn."), notes
        if name == "费国":
            a = next(e for e in entries if (e["start"], e["end"]) == (-1046, -476))
            b = next(e for e in entries if (e["start"], e["end"]) == (-350, -249))
            use = [
                {"source_key": [a["name"], a["start"], a["end"]],
                 "applies_to": [-1046, -476], "role": "interval 1: base as-is (0.51 deg2)",
                 "changes_used": [], "changes_ignored": []},
                {"source_key": [b["name"], b["start"], b["end"]],
                 "applies_to": [-350, -249], "role": "interval 2: base as-is (0.68 deg2)",
                 "changes_used": [], "changes_ignored": []},
            ]
            notes.append(" gap -475..-351 不画（断档125年）。")
            return use, ("per-interval: interval 1 uses the (-1046..-476) entry, "
                        "interval 2 uses the (-350..-249) entry; gap years "
                        "-475..-351 not drawn."), notes
        if name == "薛国":
            b1 = next(e for e in entries if (e["start"], e["end"]) == (-2000, -327))
            a = next(e for e in entries if (e["start"], e["end"]) == (-1046, -476))
            use = [
                {"source_key": [b1["name"], b1["start"], b1["end"]],
                 "applies_to": [-2000, -1047], "role": "base as-is (0.41 deg2)",
                 "changes_used": [], "changes_ignored": []},
                {"source_key": [a["name"], a["start"], a["end"]],
                 "applies_to": [-1046, -476], "role": "base as-is (0.46 deg2)",
                 "changes_used": [], "changes_ignored": []},
                {"source_key": [b1["name"], b1["start"], b1["end"]],
                 "applies_to": [-475, -327], "role": "base as-is (0.41 deg2)",
                 "changes_used": [], "changes_ignored": []},
            ]
            notes.append("三段同用两个条目：-2000..-1047 与 -475..-327 用 (-2000..-327) "
                        "条目，-1046..-476 用 (-1046..-476) 条目；交界处基底面积 "
                        "0.41 -> 0.46 -> 0.41 deg2，属两个条目各自的约数差异，不作平滑。")
            return use, ("three-phase splice: (-2000..-327) entry for -2000..-1047 "
                        "and -475..-327; (-1046..-476) entry for -1046..-476."), notes
        if name == "越国":
            a = next(e for e in entries if (e["start"], e["end"]) == (-2000, -476))
            b = next(e for e in entries if (e["start"], e["end"]) == (-510, -334))
            gov_b = governing_geometry(b, -475)
            use = [
                {"source_key": [a["name"], a["start"], a["end"]],
                 "applies_to": [-2000, -476],
                 "role": "base (2.85 deg2) + change -496 (8.75 deg2) + change -473 (14.98 deg2)",
                 "changes_used": [-496, -473], "changes_ignored": []},
                {"source_key": [b["name"], b["start"], b["end"]],
                 "applies_to": [-475, -334],
                 "role": f"governing geometry at -475 is {gov_b[0]} ({gov_b[1]} deg2); "
                         "no later changes in this entry",
                 "changes_used": [-476], "changes_ignored": []},
                {"source_key": [b["name"], b["start"], b["end"]],
                 "applies_to": [-333, -306],
                 "role": "CARRY-FORWARD: no source entry covers -333..-306 (ruling end "
                         "-306 exceeds the (-510..-334) entry); reuse the change -476 "
                         "geometry (14.98 deg2) unchanged",
                 "changes_used": [], "changes_ignored": [],
                 "carry_forward": True},
            ]
            notes.append("终年裁定-306超出分期03条目终年-334：-333..-306 年沿用-476年变化"
                        "的疆域（14.98 deg2），属结转、非新数据；楚国条目 notes 亦记"
                        "“越亡分两步（-334取吴地，-306攻越设江东郡）”。")
            return use, ("splice at -476/-475 as default, plus carry-forward: years "
                        "-333..-306 reuse the (-510..-334) entry's change -476 geometry."), notes
        # default splice: A = period_02 slice (end -476), B = later slice
        a = next(e for e in entries if e["end"] == -476)
        b = next(e for e in entries if e is not a)
        a_final = final_geometry(a, -476)
        gov_b = governing_geometry(b, -475)
        b_changes = sorted(c["year"] for c in b.get("changes", []))
        gov_year = max([y for y in b_changes if y <= -475], default=None)
        ignored = [y for y in b_changes if gov_year is not None and y < gov_year]
        if gov_year is None:
            ignored = [y for y in b_changes if y <= -476]
        later = [y for y in b_changes if y > -475]
        a_changes = sorted(c["year"] for c in a.get("changes", []))
        use = [
            {"source_key": [a["name"], a["start"], a["end"]],
             "applies_to": [merged_start, -476],
             "role": "base + changes as-is",
             "changes_used": a_changes, "changes_ignored": []},
            {"source_key": [b["name"], b["start"], b["end"]],
             "applies_to": [-475, merged_end],
             "role": (f"governing geometry at -475 is {gov_b[0]} ({gov_b[1]} deg2); "
                      f"then changes {later} in order" if later else
                      f"governing geometry at -475 is {gov_b[0]} ({gov_b[1]} deg2); "
                      "no later changes in this entry"),
             "changes_used": ([gov_year] if gov_year is not None else []) + later,
             "changes_ignored": ignored},
        ]
        delta = None if a_final[1] is None or gov_b[1] is None \
            else round(gov_b[1] - a_final[1], 2)
        notes.append(
            f"拼接断点核查：分期02片在-476年的疆域（{a_final[0]}）{a_final[1]} deg2；"
            f"后一片在-475年的起始疆域（{gov_b[0]}）{gov_b[1]} deg2；"
            f"差值 {delta} deg2（两个条目各自独立建图所致，不作平滑；"
            "若差值大，属已知数据残留，见各条目 notes）。"
            + (f"后一片 ≤-476 的变化 {ignored} 已忽略（这些年份由分期02片覆盖）。"
               if ignored else "后一片无 ≤-476 的变化需要忽略。"))
        return use, ("splice at -476/-475: period_02 slice timeline for years "
                    "<= -476; later slice timeline for years >= -475 "
                    "(governing geometry at -475 = its base, or its latest "
                    "change dated <= -475); do NOT union the two base "
                    "geometries; do NOT apply the later slice's changes "
                    "dated <= -476."), notes

    # ---- build rows ----
    rows = []
    tm_map_entries = {}

    def source_list(entries):
        return [{"name": s["name"], "start": s["start"], "end": s["end"],
                 "period_file": period_of[(s["name"], s["start"], s["end"])]}
                for s in entries]

    def tm_sources(entries):
        out = []
        for s in entries:
            r = tm_paired[(s["name"], s["start"], s["end"])]
            out.append({"name": r["name"], "start": r["start"],
                        "source_entry_end": s["end"],
                        "kind": r["kind"], "units": r["units"],
                        "note": r.get("note", "")})
        return out

    grouped = defaultdict(list)
    for s in all_states:
        grouped[s["name"]].append(s)
    grouped["犬戎"] = []  # added below (no all_states entry)

    for name, entries in sorted(grouped.items()):
        if name == "犬戎":
            continue
        if len(entries) == 1:
            s = entries[0]
            mkey = HOMONYM_KEYS.get((name, s["start"]), name)
            kind = "important" if important.get(name) == (s["start"], s["end"]) else "map-only"
            p = poly_by_key[(name, s["start"], s["end"])]
            rows.append({
                "merged_key": mkey, "name": name,
                "start": s["start"], "end": s["end"],
                "intervals": [[s["start"], s["end"]]],
                "kind": kind, "in_video_range": s["start"] <= 1912,
                "founder": s["founder"], "capital": s["capital"],
                "territory": s["territory"],
                "territory_provinces": s["territory_provinces"],
                "region": s["region"],
                "sources": source_list(entries),
                "notes": [f"单一条目，无合并。{s['notes']}"],
                "ruling": None,
                "territory_map": {
                    "coverage": "full",
                    "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
                    "source_rows": tm_sources(entries),
                },
                "polygons": {
                    "combine": "single entry: base + changes as-is.",
                    "use": [{"source_key": [p["name"], p["start"], p["end"]],
                             "applies_to": [s["start"], s["end"]],
                             "role": "base + changes as-is",
                             "changes_used": sorted(c["year"] for c in p.get("changes", [])),
                             "changes_ignored": []}],
                    "notes": [],
                },
            })
            continue
        # multi-entry names: homonyms stay separate; the 21 groups merge
        if name in ("元", "魏国"):
            for s in entries:
                mkey = HOMONYM_KEYS[(name, s["start"])]
                kind = "important" if important.get(name) == (s["start"], s["end"]) else "map-only"
                p = poly_by_key[(name, s["start"], s["end"])]
                rows.append({
                    "merged_key": mkey, "name": name,
                    "start": s["start"], "end": s["end"],
                    "intervals": [[s["start"], s["end"]]],
                    "kind": kind, "in_video_range": s["start"] <= 1912,
                    "founder": s["founder"], "capital": s["capital"],
                    "territory": s["territory"],
                    "territory_provinces": s["territory_provinces"],
                    "region": s["region"],
                    "sources": source_list([s]),
                    "notes": [f"同名不同实，不合并：{s['notes']}"],
                    "ruling": "同名不同实，分开计数（VERIFICATION_A §1e-1）。",
                    "territory_map": {
                        "coverage": "full",
                        "coverage_note": "同名不同实，各自单行覆盖。",
                        "source_rows": tm_sources([s]),
                    },
                    "polygons": {
                        "combine": "single entry: base + changes as-is.",
                        "use": [{"source_key": [p["name"], p["start"], p["end"]],
                                 "applies_to": [s["start"], s["end"]],
                                 "role": "base + changes as-is",
                                 "changes_used": sorted(c["year"] for c in p.get("changes", [])),
                                 "changes_ignored": []}],
                        "notes": [],
                    },
                })
            continue
        assert name in MERGE_GROUPS, f"unexpected multi-entry name {name}"
        entries_sorted = sorted(entries, key=lambda s: (s["start"], s["end"]))
        merged_start = min(s["start"] for s in entries)
        raw_end = max(s["end"] for s in entries)
        if name in RULED_END:
            merged_end, ruling = RULED_END[name]
        else:
            merged_end, ruling = raw_end, None
        if name in TWO_INTERVAL:
            intervals, interval_note = TWO_INTERVAL[name]
            merged_start = intervals[0][0]
            merged_end = intervals[-1][1]
            ruling = (ruling + " " if ruling else "") + interval_note
        else:
            intervals = [[merged_start, merged_end]]
        # founder/capital/territory: earliest slice for founder+territory,
        # latest-end slice for capital; record the other wording in notes
        earliest = entries_sorted[0]
        latest = max(entries, key=lambda s: s["end"])
        provinces = []
        for s in entries_sorted:
            for pv in s["territory_provinces"]:
                if pv not in provinces:
                    provinces.append(pv)
        notes = []
        for s in entries_sorted:
            notes.append(f"来源条目 ({s['name']}, {s['start']}..{s['end']})：{s['notes']}")
        if len(set(s["founder"] for s in entries)) > 1:
            notes.append("建立者两说并存："
                         + "; ".join(f"({s['start']}..{s['end']}) {s['founder']}"
                                     for s in entries_sorted)
                         + "；合并表取最早条目的建立者。")
        if len(set(s["capital"] for s in entries)) > 1:
            notes.append("都城两说并存："
                         + "; ".join(f"({s['start']}..{s['end']}) {s['capital']}"
                                     for s in entries_sorted)
                         + "；合并表取终年最晚条目的都城。")
        if len(set(s["territory"] for s in entries)) > 1:
            notes.append("疆域文字两说并存（取最早条目的文字为准）："
                         + "; ".join(f"({s['start']}..{s['end']}) {s['territory']}"
                                     for s in entries_sorted))
        if len(set(s["region"] for s in entries)) > 1:
            notes.append("region 分区两说并存："
                         + "; ".join(f"({s['start']}..{s['end']}) {s['region']}"
                                     for s in entries_sorted)
                         + "；合并表取终年最晚条目的分区。")
        if name in VARIANTS:
            notes.append("小歧说（已记录，不阻塞）：" + VARIANTS[name])
        if name in RULED_END:
            notes.append("裁定（VERIFICATION_FULL_VIDEO.md §7，协调人定）："
                         + RULED_END[name][1])
        if name in TWO_INTERVAL:
            notes.append("裁定（VERIFICATION_FULL_VIDEO.md §7，协调人定）："
                         + TWO_INTERVAL[name][1])
        if name == "越国" and raw_end != merged_end:
            notes.append(f"注意：分期03条目终年为 {raw_end}（-334之说），"
                        "裁定取-306，故合并终年超出任一来源条目的终年；"
                        "-333..-306 年疆域沿用分期03条目-476年变化（见 polygons）。")
        poly_entries = [poly_by_key[(s["name"], s["start"], s["end"])]
                        for s in entries_sorted]
        use, combine, splice_notes = poly_spec(
            name, poly_entries, merged_start, merged_end, intervals)
        notes.extend(splice_notes)
        # territory mapping per slice
        tm_src = tm_sources(entries_sorted)
        if name in ("楚国", "齐国", "燕国"):
            cov_note = ("12组共享 (name, start) 之一：territory_map 里两行同键，"
                       "按文件顺序配对（分期02行在前、分期03行在后），各行只覆盖"
                       "自己分期。注意：分期03行是整省级（provinces），而多边形"
                       "按 build_polygons.py 用更精确的县级单位建（两片皆然），"
                       "故不要仅凭 territory_map 分期03行重建多边形。")
        elif name in ("吐谷浑", "费国"):
            cov_note = ("每段区间各有一行映射；断档年份（吐谷浑 372..404；"
                       "费国 -475..-351）无映射——按裁定不画，不算缺失。")
        elif name == "越国":
            cov_note = ("分期02行覆盖 -2000..-476，分期03行覆盖 -475..-334；"
                       "-333..-306 年无来源行，沿用分期03行单位（结转），"
                       "coverage 记为 partial。")
        else:
            cov_note = ("每片各有一行映射，按分期覆盖：分期02行覆盖至 -476，"
                       "后一片行覆盖 -475 至合并终年；两行单位不同是两个"
                       "条目各自独立建图所致，合并表不强行统一。")
        coverage = "partial" if name == "越国" else "full within intervals"
        rows.append({
            "merged_key": name, "name": name,
            "start": merged_start, "end": merged_end,
            "intervals": intervals,
            "kind": "map-only", "in_video_range": merged_start <= 1912,
            "founder": earliest["founder"], "capital": latest["capital"],
            "territory": earliest["territory"],
            "territory_provinces": provinces,
            "region": latest["region"],
            "sources": source_list(entries_sorted),
            "notes": notes,
            "ruling": ruling,
            "territory_map": {
                "coverage": coverage,
                "coverage_note": cov_note,
                "source_rows": tm_src,
            },
            "polygons": {"combine": combine, "use": use, "notes": splice_notes},
        })

    # ---- 犬戎 (new, no all_states entry) ----
    p_qr = poly_by_key[("犬戎", -771, -771)]
    rows.append({
        "merged_key": "犬戎", "name": "犬戎",
        "start": -771, "end": -771, "intervals": [[-771, -771]],
        "kind": "map-only", "in_video_range": True,
        "founder": "犬戎部族（首领名不详）",
        "capital": "无固定都城（游牧部族，活动于泾渭一带）",
        "territory": "今陕西泾渭一带：泾阳、淳化、旬邑、长武、彬州、永寿、礼泉、"
                    "乾县、麟游、三原一带（泾河、渭河北岸）",
        "territory_provinces": ["陕西省"],
        "region": "西北",
        "sources": [],
        "notes": [
            "新增条目（VERIFICATION_FULL_VIDEO.md §7 决定补入；all_states.json 里无此条目）。"
            "西周的灭国者，前771年攻破镐京（见西周 notes；VERIFICATION_A §1j）。"
            "甲骨文犬方（-1250..-1046，即犬戎、混夷、昆夷）是同一族群的早期条目，"
            "两者分开计数，不合并。",
            "start=end=-771：仅-771一年有文献确证（攻破镐京之年），不虚构更宽的存续跨度；"
            "若后世研究定出更宽跨度，再扩展本行。",
            "疆域约数：10县拼成，1.03平方度，单一Polygon，中心(108.274, 34.851)。"
            "与-771年西周王畿、秦国基底多边形重叠0.00平方度；完全落在犬方范围内。",
        ],
        "ruling": "补入合并表（地图-only，-771年灭国者，疆域约今陕西泾渭一带，"
                  "从县级数据建多边形；见 dataset/territory_quanrong_fixes.json）。",
        "territory_map": {
            "coverage": "full",
            "coverage_note": "新增映射行（不在原 territory_map.json 里）："
                            "counties 10县，覆盖 -771 年。",
            "source_rows": [{
                "name": "犬戎", "start": -771, "source_entry_end": -771,
                "kind": "counties",
                "units": ["泾阳县", "淳化县", "旬邑县", "长武县", "彬州市",
                          "永寿县", "礼泉县", "乾县", "麟游县", "三原县"],
                "note": "新增：今陕西泾渭一带，泾河、渭河北岸10县；adcode "
                        "610423/610430/610429/610428/610482/610426/610425/"
                        "610424/610329/610422。",
            }],
        },
        "polygons": {
            "combine": "single entry: base as-is (no changes).",
            "use": [{"source_key": ["犬戎", -771, -771],
                     "applies_to": [-771, -771],
                     "role": "base as-is (1.03 deg2, 单一Polygon)",
                     "changes_used": [], "changes_ignored": []}],
            "notes": ["多边形见 dataset/state_polygons.json 新增条目 "
                     "（dataset/territory_quanrong_fixes.json 合并入内，"
                     "备份 state_polygons_pre_quanrong_merge.json）。"],
        },
    })

    rows.sort(key=lambda r: (r["start"], r["name"]))

    # ---- validation ----
    errors = []
    keys_seen = set()
    for r in rows:
        if r["start"] > r["end"]:
            errors.append(f"{r['merged_key']}: start > end")
        for iv in r["intervals"]:
            if iv[0] < r["start"] or iv[1] > r["end"] or iv[0] > iv[1]:
                errors.append(f"{r['merged_key']}: interval {iv} outside union range")
        k = (r["name"], r["start"], r["end"])
        if k in keys_seen:
            errors.append(f"duplicate (name,start,end): {k}")
        keys_seen.add(k)
    if len({r["merged_key"] for r in rows}) != len(rows):
        errors.append("duplicate merged_key")
    # important states match FULL_SCOPE §(a)
    imp_rows = {r["name"]: r for r in rows if r["kind"] == "important"}
    if set(imp_rows) != set(important):
        errors.append(f"important name mismatch: "
                      f"extra={set(imp_rows) - set(important)} "
                      f"missing={set(important) - set(imp_rows)}")
    for name, (s, e) in important.items():
        r = imp_rows.get(name)
        if r and (r["start"], r["end"]) != (s, e):
            errors.append(f"important {name}: merged {(r['start'], r['end'])} "
                          f"!= FULL_SCOPE {(s, e)}")
    # every polygon source key exists
    for r in rows:
        for u in r["polygons"]["use"]:
            kk = tuple(u["source_key"])
            if kk not in poly_by_key:
                errors.append(f"{r['merged_key']}: polygon source missing {kk}")
    # counts reconcile
    total = len(rows)
    in_range = [r for r in rows if r["in_video_range"]]
    out_range = [r for r in rows if not r["in_video_range"]]
    imp_in = [r for r in in_range if r["kind"] == "important"]
    map_in = [r for r in in_range if r["kind"] == "map-only"]
    counts = {"total": total, "in_video_range_-2600_1912": len(in_range),
              "important_in_range": len(imp_in), "map_only_in_range": len(map_in),
              "out_of_range_after_1912": len(out_range)}
    if counts != {"total": 421, "in_video_range_-2600_1912": 404,
                 "important_in_range": 43, "map_only_in_range": 361,
                 "out_of_range_after_1912": 17}:
        errors.append(f"count mismatch: {counts}")
    # every raw entry accounted for: 441 sources + 1 new = 421 rows
    n_src = sum(len(r["sources"]) for r in rows)
    if n_src != 441:
        errors.append(f"source entries total {n_src} != 441")

    out = {
        "title": "中国5000年历史视频 — 合并后国家表（建造者权威国家表）",
        "date": "2026-11-29",
        "generated_by": "build_merged_states.py",
        "sources": ["dataset/all_states.json (441条）",
                    "dataset/territory_map.json (441行）",
                    "dataset/state_polygons.json (442条，含新增犬戎）",
                    "FULL_SCOPE.md §(a)（43重要国家）",
                    "VERIFICATION_FULL_VIDEO.md §7 裁定"],
        "rulings_applied": [
            "越国：终年取-306（通说楚灭越前306年），注明-334之说。",
            "薛国：终年取-327（条目值），注明-298与-279之说。",
            "任国：终年取-221（条目值，为秦所并约-221），注明灭于齐约-300之说。",
            "郳国：终年取-335（条目值），注明-325与-261..-255之说。",
            "吐谷浑：两段区间 [313..371, 405..663]，372..404灭亡期不画。",
            "费国：两段区间 [-1046..-476, -350..-249]（按西秦先例），断档年份不画。",
            "犬戎：新增地图-only国家 -771..-771，疆域约今陕西泾渭一带（10县，1.03平方度）。",
        ],
        "counts": counts,
        "counts_reconciliation": (
            "441条原始条目 - 21组合并 = 420个独立国家；+ 新增犬戎 1个 = 421行。"
            "视频范围内（start<=1912）404行 = 43重要 + 361地图-only；"
            "范围外（1912年之后建立）17行，全部地图-only。"
            "原口径 403 = 420 - 17；新口径 404 = 403 + 犬戎。"
            "同名不同实（元、魏国）各计2行，已含在总数内，不合并。"),
        "builder_notes": [
            "本表替代直接读 all_states.json 的 441 条：21 个国家若按原表渲染会被画两次。",
            "polygons.use 按 (name, start, end) 指 state_polygons.json 条目；"
            "combine 说明如何拼接（-476/-475 拼接，或按区间取用）；不要把两个分期片的"
            "基底几何直接取并集——每个基底是不同年份的疆域。",
            "territory_map.source_rows 按分期配对；12 组共享 (name, start) 的行按文件"
            "顺序配对（分期02行在前、分期03行在后），各行只覆盖自己分期。",
            "楚/齐/燕的分期03 territory_map 行是整省级的，而多边形用县级单位建，"
            "不要仅凭 territory_map 重建这三国的分期03多边形。",
            "两段区间的国家（吐谷浑、费国）在断档年份不画；越国 -333..-306 年沿用"
            "-476年变化的疆域（结转，见 polygons）。",
        ],
        "states": rows,
    }
    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    with open(os.path.join(BASE, "merged_states.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    # standalone territory map keyed by merged state
    tm_out = {
        "title": "合并后疆域映射（按合并国家键）",
        "date": "2026-11-29",
        "generated_by": "build_merged_states.py (与 merged_states.json 同源）",
        "note": "键为 merged_key；同名不同实用 merged_key 区分（元（甲骨文方国）/元（元朝）；"
                "魏国（西周姬姓）/魏国（战国））。source_rows 按分期配对，各行只覆盖自己分期；"
                "越国 -333..-306 年沿用分期03行单位（结转）；两段区间国家的断档年份无映射（不画）。",
        "entries": {r["merged_key"]: {
            "name": r["name"], "start": r["start"], "end": r["end"],
            "intervals": r["intervals"], "kind": r["kind"],
            "coverage": r["territory_map"]["coverage"],
            "coverage_note": r["territory_map"]["coverage_note"],
            "source_rows": r["territory_map"]["source_rows"],
        } for r in rows},
    }
    with open(os.path.join(BASE, "merged_territory_map.json"), "w", encoding="utf-8") as f:
        json.dump(tm_out, f, ensure_ascii=False, indent=1)
    print("VALIDATION PASSED")
    print("counts:", counts)
    print("source entries accounted for:", n_src, "+ 犬戎(new) = 421 rows")
    print("wrote merged_states.json, merged_territory_map.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
