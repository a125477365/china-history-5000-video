#!/usr/bin/env python3
"""Build merged_states.json + merged_territory_map.json for the full video.

Authoritative merged state list replacing a direct read of the 469 raw
entries in dataset/all_states.json. Applies the decided rulings from
VERIFICATION_FULL_VIDEO.md §7 (blocking item 1); does NOT modify
all_states.json, territory_map.json, RULES.md, FULL_SCOPE.md,
FULL_PERIOD_TITLES.md or the skill file.

Merge rules
- 20 groups of same-state restatements -> 1 row each (union range, or the
  decided end year where the coordinator ruled on a contradiction).
  (费国 was a 21st group until the 2026-12-01 A patch deleted its
  -1046..-476 slice; it is now a single entry, -350..-249.)
- Homonyms 元 / 魏国 stay TWO rows each (different polities).
- Continuation states 夫余 / 高句丽: two entries each, contiguous at 220
  (the 220..494 / 220..668 entries were added by the 2026-12-01 big-fix);
  one row each with two intervals, founder/capital/territory from the
  earliest entry, differing wording recorded in notes.
- 犬戎 added as a new map-only row (-771..-771); its polygon was merged
  into dataset/state_polygons.json via territory_quanrong_fixes.json.
  (犬戎 is now also in all_states.json, but the builder still overrides
  it with the hardcoded row below, as originally built.)
- Polygon use: the two slices of a merged state are NOT unioned into one
  geometry. They are spliced at the period boundary -476/-475: the
  period_02 slice timeline governs years <= -476, the later slice timeline
  governs years >= -475 (its governing geometry at -475 is its base, or
  its latest change dated <= -475). The later slice's earlier changes are
  ignored (superseded before the splice). Splice discontinuities
  (A-final area vs B-start area) are recorded per state, not smoothed.
- Two-interval state (吐谷浑 only): per-interval use; gap years not drawn.
- 32 all_states entries have no period file (added directly, no period
  source); their sources[].period_file is null, except the two
  continuation entries (PERIOD_FILE_FALLBACK). The builder cannot derive
  the provenance strings the patches wrote into merged_states.json for
  those rows, so a rebuild differs from the formal file there (see
  builder_notes).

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
    # -323 per the 2026-12-01 A patch (A-E-国家3): 原-327无出处，通说为
    # 周显王四十六年（前323）齐灭薛；-298/-279 是田氏薛邑之灭，与任姓
    # 薛国之灭为两事。正式 merged 文件的裁定 notes 里仍有 -327 的旧文，
    # 属补丁残留（见 builder_notes）。
    "薛国": (-323, "2026-12-01 A 批（A-E-国家3）：终年由-327改为-323——原-327无出处，通说为周显王四十六年（前323）齐灭薛；注明-298之说（分期02 notes）与-279之说（分期03 notes：田文死后约前279年）是田氏薛邑之灭，与任姓薛国之灭为两事。"),
    "任国": (-221, "条目值；为秦所并约-221；注明灭于齐约-300之说（分期02 notes）。"),
    "郳国": (-335, "条目值；注明-325之说（分期02 notes）与-261..-255之说（分期03 notes所引）。"),
}
# name -> (founder, territory) preserved from a DELETED all_states entry.
# 费国 only: the 2026-12-01 A patch deleted its (-1046..-476) entry from
# all_states / territory_map / polygons / period_02, but the formal merged
# row keeps that entry's founder and territory (verified against the
# pre-fixbatch backup's all_states.json). The builder cannot derive them
# from the surviving (-350..-249) entry, so they are recorded here.
DELETED_ENTRY_FIELDS = {
    "费国": ("费伯（季姓，一说姬姓）",
            "山东南部，今费县、平邑北部、蒙阴南部一带"),
}
# name -> (ruled end, ruling note) for SINGLE-entry states whose merged
# end extends beyond the source entry (carry-forward, like 越国 -306):
# 晋国 only. The source entry ends -476; the 2026-11-30 ruling (and P4)
# takes the merged end as -403 (三家分晋，名存实亡）, the -475..-403
# years reusing the -506 change geometry.
SINGLE_RULED_END = {
    "晋国": (-403,
            "2026-11-30 东周诸侯国改动裁定：分期02条目截断于-476，注文明言"
            "“该国存续至战国”且“前403年韩赵魏三家分晋获周天子承认，晋国名存"
            "实亡；前376年三家瓜分晋公室最后土地，晋静公被废，晋国彻底灭亡”；"
            "合并终年取-403（三家分晋），-475..-403年疆域沿用-506年变化"
            "（结转、非新数据），仿越国-306裁定。"),
}
# name -> (intervals, ruling note) for the two-interval states
# (费国 was here until the 2026-12-01 A patch deleted its -1046..-476
#  slice from all_states / territory_map / polygons / period_02; it is
#  now a single entry, -350..-249, handled by the single-entry branch.
#  吐谷浑 was here until the 2026-12-01 big-fix ruled it a single
#  interval [313,663] — 371年碎奚向前秦称臣不是灭亡，372..404 不存在
#  灭亡期，405年“复国”亦不存在；原两段区间裁定作废.)
TWO_INTERVAL = {}
# name -> ruling note for merge groups whose ruling is not a RULED_END
# (the big-fix single-interval ruling for 吐谷浑）.
MERGE_RULING = {
    "吐谷浑": "2026-12-01 大修批裁定：单区间 [313,663]。371年碎奚向前秦称臣"
              "（苻坚拜为安远将军、漒川侯），不是灭亡；王系连续无断，不存在"
              "372..404灭亡期，405年“复国”亦不存在。原两段区间裁定"
              "（VERIFICATION_FULL_VIDEO.md §7）作废。",
}
# continuation states: two contiguous entries, one row, two intervals
CONTINUATION = {"夫余", "高句丽"}
# period_file provenance the builder cannot derive (the patches wrote
# these strings into merged_states.json by hand); all other period-less
# entries get period_file null.
PERIOD_FILE_FALLBACK = {
    ("夫余", 220, 494): "continuation（续接条目，2026-12-01大修批）",
    ("高句丽", 220, 668): "continuation（续接条目，2026-12-01大修批）",
    # 东突厥：条目出自 period_05，但起年已由 552 修正为 583（2026-12-01
    # 大修批：583 年达头正式独立）；period_05 里仍是旧的 (552..630) 行。
    ("东突厥", 583, 630): "period_05_sui_tang_song_yuan.json",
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
                "燕国", "秦国", "莒国", "蔡国", "薛国", "蜀国", "越国",
                "郑国", "郯国", "郳国", "鲁国", "齐国"]  # 20 groups (费国 removed 2026-12-01)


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
    assert len(all_states) == 469, len(all_states)
    assert len(tm_rows) == 469, len(tm_rows)
    assert len(polys) == 469, f"state_polygons should be 469, got {len(polys)}"

    # period file per (name, start, end)
    period_of = {}
    for fn in sorted(os.listdir(DS)):
        if fn.startswith("period_") and fn.endswith(".json"):
            for s in load_json(os.path.join(DS, fn))["states"]:
                period_of[(s["name"], s["start"], s["end"])] = fn
    assert len(period_of) == 438  # period files hold 438 rows; 32 all_states entries have no period file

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
    assert len(poly_by_key) == 469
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
    assert len(important) == 56, f"parsed {len(important)} important states"
    print(f"important states parsed from FULL_SCOPE §(a): {len(important)}")

    # ---- polygon splice spec for one merged group ----
    def poly_spec(name, pairs, merged_start, merged_end, intervals):
        """pairs: [(all_states entry, state_polygons entry), ...] sorted by
        all_states start. The polygon key may differ from the all_states
        key where a patch re-keyed a polygon entry (A patch: 卫国 first
        slice end -476 -> -209; 巴国/蜀国 second slice start -1000 ->
        -1046; 越国 second slice end -334 -> -306 per the P3 ruling).
        The splice year comes from the all_states entries (the period_02
        slice end, normally -476), not from the polygon keys.
        Returns (use_list, combine_note, splice_notes)."""
        entries = [pe for _s, pe in pairs]
        notes = []
        if name == "吐谷浑":
            # single interval [313,663] per the 2026-12-01 big-fix ruling
            # (the old two-interval reading is superseded).
            b5 = next(e for e in entries if (e["start"], e["end"]) == (313, 663))
            use = [
                {"source_key": [b5["name"], b5["start"], b5["end"]],
                 "applies_to": [313, 663],
                 "role": "base (0.38 deg2) + changes 329 (44.35), 414 (47.13), 500 (89.33)",
                 "changes_used": [329, 414, 500], "changes_ignored": []},
            ]
            notes.append(
                "分期04条目 (329..589, base 72.14 deg2) 已废弃不用：其基底是审计前的"
                "极盛疆域，不是分期建国疆域；分期05条目 (313..663) 的分期时间线"
                "（base 0.38 -> 329年44.35 -> 414年47.13 -> 500年89.33）是已审计的版本。")
            notes.append(
                "2026-12-01大修批：区间合并为单区间 [313,663]，372..404 不再断档；"
                "state_polygons.json 中 371/405 断点由几何 agent 核查（(313..663) 条目"
                "changes 实测为 [329,414,500]，无 371/405 变化）。")
            return use, ("single interval [313,663]: use ONLY the (313..663) entry; "
                        "the (329..589) entry is superseded and must not be used."), notes
        if name == "薛国":
            b1 = next(e for e in entries if (e["start"], e["end"]) == (-2000, -323))
            a = next(e for e in entries if (e["start"], e["end"]) == (-1046, -476))
            use = [
                {"source_key": [b1["name"], b1["start"], b1["end"]],
                 "applies_to": [-2000, -1047], "role": "base as-is (0.41 deg2)",
                 "changes_used": [], "changes_ignored": []},
                {"source_key": [a["name"], a["start"], a["end"]],
                 "applies_to": [-1046, -476], "role": "base as-is (0.46 deg2)",
                 "changes_used": [], "changes_ignored": []},
                {"source_key": [b1["name"], b1["start"], b1["end"]],
                 "applies_to": [-475, -323], "role": "base as-is (0.41 deg2)",
                 "changes_used": [], "changes_ignored": []},
            ]
            notes.append("三段同用两个条目：-2000..-1047 与 -475..-323 用 (-2000..-323) "
                        "条目，-1046..-476 用 (-1046..-476) 条目；交界处基底面积 "
                        "0.41 -> 0.46 -> 0.41 deg2，属两个条目各自的约数差异，不作平滑。")
            return use, ("three-phase splice: (-2000..-323) entry for -2000..-1047 "
                        "and -475..-323; (-1046..-476) entry for -1046..-476."), notes
        if name == "越国":
            # second slice now ends -306 (P3 ruling: 越灭亡年取 -306); the
            # polygon entry was re-keyed (-510..-334) -> (-510..-306), so no
            # carry-forward is needed any more. The -473 change of the
            # first slice was removed 2026-12-01 (dead: after span end -476).
            a = next(e for e in entries if (e["start"], e["end"]) == (-2000, -476))
            b = next(e for e in entries if (e["start"], e["end"]) == (-510, -306))
            gov_b = governing_geometry(b, -475)
            base_a = geom_area(a.get("geometry"))
            ch496 = next((c for c in a.get("changes", []) if c["year"] == -496), None)
            area496 = geom_area(ch496.get("geometry")) if ch496 else None
            use = [
                {"source_key": [a["name"], a["start"], a["end"]],
                 "applies_to": [-2000, -476],
                 "role": f"base ({base_a} deg2) + change -496 ({area496} deg2)",
                 "changes_used": [-496], "changes_ignored": []},
                {"source_key": [b["name"], b["start"], b["end"]],
                 "applies_to": [-475, -306],
                 "role": f"governing geometry at -475 is {gov_b[0]} ({gov_b[1]} deg2); "
                         "no later changes in this entry; span end -306 per P3 ruling",
                 "changes_used": [-476], "changes_ignored": []},
            ]
            notes.append("终年裁定-306超出分期03条目终年-334：-333..-306 年沿用-476年变化"
                        "的疆域（14.98 deg2），属结转、非新数据；楚国条目 notes 亦记"
                        "“越亡分两步（-334取吴地，-306攻越设江东郡）”。")
            return use, ("splice at -476/-475 as default; second slice now ends "
                        "-306 (P3), no carry-forward needed"), notes
        # default splice: A = period_02 slice (the pair whose all_states
        # entry ends earlier, normally -476), B = later slice; splice year
        # = A's all_states end. (Do NOT take pairs in start order: for
        # 卫国 the period_02 entry starts -1040, later than the period_03
        # entry's -1046.)
        (a_src, a), (b_src, b) = sorted(pairs, key=lambda pr: pr[0]["end"])
        splice_year = a_src["end"]
        splice_next = splice_year + 1
        a_final = final_geometry(a, splice_year)
        gov_b = governing_geometry(b, splice_next)
        b_changes = sorted(c["year"] for c in b.get("changes", []))
        gov_year = max([y for y in b_changes if y <= splice_next], default=None)
        ignored = [y for y in b_changes if gov_year is not None and y < gov_year]
        if gov_year is None:
            ignored = [y for y in b_changes if y <= splice_year]
        later = [y for y in b_changes if y > splice_next]
        a_changes = sorted(c["year"] for c in a.get("changes", []) if c["year"] <= splice_year)
        a_ignored = sorted(c["year"] for c in a.get("changes", []) if c["year"] > splice_year)
        use = [
            {"source_key": [a["name"], a["start"], a["end"]],
             "applies_to": [merged_start, splice_year],
             "role": "base + changes as-is",
             "changes_used": a_changes, "changes_ignored": a_ignored},
            {"source_key": [b["name"], b["start"], b["end"]],
             "applies_to": [splice_next, merged_end],
             "role": (f"governing geometry at {splice_next} is {gov_b[0]} ({gov_b[1]} deg2); "
                      f"then changes {later} in order" if later else
                      f"governing geometry at {splice_next} is {gov_b[0]} ({gov_b[1]} deg2); "
                      "no later changes in this entry"),
             "changes_used": ([gov_year] if gov_year is not None else []) + later,
             "changes_ignored": ignored},
        ]
        delta = None if a_final[1] is None or gov_b[1] is None \
            else round(gov_b[1] - a_final[1], 2)
        notes.append(
            f"拼接断点核查：分期02片在{splice_year}年的疆域（{a_final[0]}）{a_final[1]} deg2；"
            f"后一片在{splice_next}年的起始疆域（{gov_b[0]}）{gov_b[1]} deg2；"
            f"差值 {delta} deg2（两个条目各自独立建图所致，不作平滑；"
            "若差值大，属已知数据残留，见各条目 notes）。"
            + (f"后一片 ≤{splice_year} 的变化 {ignored} 已忽略（这些年份由分期02片覆盖）。"
               if ignored else f"后一片无 ≤{splice_year} 的变化需要忽略。"))
        return use, (f"splice at {splice_year}/{splice_next}: period_02 slice timeline for years "
                    f"<= {splice_year}; later slice timeline for years >= {splice_next} "
                    f"(governing geometry at {splice_next} = its base, or its latest "
                    f"change dated <= {splice_next}); do NOT union the two base "
                    "geometries; do NOT apply the later slice's changes "
                    f"dated <= {splice_year}."), notes

    def poly_entry_for(name, start, end):
        """Polygon entry for a merged row, and the row's span. Normally the
        (name, start, end) key matches exactly and the row span is the
        all_states span. Where a patch re-keyed the polygon entry, the row
        span is the union of the all_states span and the polygon span:
        - polygon starts earlier (东突厥： polygon 552..630, all_states
          583..630): row starts at the all_states start (583); the
          polygon's earlier changes are ignored.
        - polygon ends later (吴国： polygon -1096..-473, all_states
          -1096..-476): row ends at the polygon end (-473); the extra
          years reuse the latest change geometry (carry-forward).
        Returns (entry, row_start, row_end, changes_used, changes_ignored,
        carry_note)."""
        key = (name, start, end)
        if key in poly_by_key:
            pe = poly_by_key[key]
            return (pe, start, end,
                    sorted(c["year"] for c in pe.get("changes", [])), [],
                    None)
        cands = [k for k in poly_by_key
                 if k[0] == name and (k[1] == start or k[2] == end)]
        assert len(cands) == 1, \
            f"{name} {start}..{end}: no polygon entry (candidates {cands})"
        pe = poly_by_key[cands[0]]
        row_start = max(start, pe["start"])
        row_end = max(end, pe["end"])
        changes = sorted(c["year"] for c in pe.get("changes", []))
        # the governing change at row_start (latest change <= row_start)
        # is USED (it fixes the geometry at the row start); only earlier
        # changes are ignored. (东突厥： 581 governs at 583, so it is
        # used; 555/577 are ignored.)
        gov = max([c for c in changes if c <= row_start], default=None)
        used = ([gov] if gov is not None else []) + \
            [c for c in changes if row_start < c <= row_end]
        ignored = [c for c in changes if gov is not None and c < gov] if gov is not None \
            else [c for c in changes if c < row_start]
        carry = None
        if pe["end"] > end:
            last = max((c["year"] for c in pe.get("changes", [])), default=None)
            carry = (f"plus CARRY-FORWARD: years {end + 1}..{pe['end']} reuse "
                     f"the change {last} geometry unchanged" if last is not None
                     else f"plus CARRY-FORWARD: years {end + 1}..{pe['end']} "
                     "reuse the base geometry unchanged")
        return pe, row_start, row_end, used, ignored, carry

    # ---- build rows ----

    rows = []
    tm_map_entries = {}

    def source_list(entries):
        return [{"name": s["name"], "start": s["start"], "end": s["end"],
                 "period_file": period_of.get(
                     (s["name"], s["start"], s["end"]),
                     PERIOD_FILE_FALLBACK.get((s["name"], s["start"], s["end"])))}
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
            p, row_start, row_end, changes_used, changes_ignored, carry = \
                poly_entry_for(name, s["start"], s["end"])
            poly_notes = []
            notes = [f"单一条目，无合并。{s['notes']}"]
            founder, territory = s["founder"], s["territory"]
            if name in DELETED_ENTRY_FIELDS:
                founder, territory = DELETED_ENTRY_FIELDS[name]
                notes.append("建立者/疆域取已删条目 (-1046..-476) 的文字"
                            "（2026-12-01 A 批删该条目，merged 行保留其文字）。")
            if name in SINGLE_RULED_END:
                ruled_end, ruling_note = SINGLE_RULED_END[name]
                # 2026-12-02: all_states 晋国 end was set to -403 by the P4 fix,
                # so the source may already end at the ruled end; the
                # carry-forward is governed by the POLYGON entry end
                # (period_02 slice, -476), not the source end.
                assert ruled_end >= s["end"], f"{name}: ruled end before source end"
                last_ch = max(changes_used) if changes_used else None
                cf_start = p["end"] + 1
                if cf_start <= ruled_end:
                    carry = (f"plus CARRY-FORWARD: years {cf_start}..{ruled_end} reuse "
                             f"the change {last_ch} geometry unchanged (ruling 2026-11-30)"
                             if last_ch is not None else
                             f"plus CARRY-FORWARD: years {cf_start}..{ruled_end} reuse "
                             "the base geometry unchanged (ruling 2026-11-30)")
                    poly_notes.append(
                        f"终年裁定{ruled_end}超出分期02条目终年{p['end']}："
                        f"{cf_start}..{ruled_end}年沿用{last_ch}年变化的疆域"
                        "（结转、非新数据）。")
                notes.append(ruling_note)
                row_end = ruled_end
            kind = "important" if important.get(name) == (row_start, row_end) \
                else "map-only"
            rows.append({
                "merged_key": mkey, "name": name,
                "start": row_start, "end": row_end,
                "intervals": [[row_start, row_end]],
                "kind": kind, "in_video_range": row_start <= 1912,
                "founder": founder, "capital": s["capital"],
                "territory": territory,
                "territory_provinces": s["territory_provinces"],
                "region": s["region"],
                "sources": source_list(entries),
                "notes": notes,
                "ruling": SINGLE_RULED_END[name][1] if name in SINGLE_RULED_END else None,
                "territory_map": {
                    "coverage": "full",
                    "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
                    "source_rows": tm_sources(entries),
                },
                "polygons": {
                    "combine": "single entry: base + changes as-is.",
                    "use": [{"source_key": [p["name"], p["start"], p["end"]],
                             "applies_to": [row_start, row_end],
                             "role": "base + changes as-is" + (f", {carry}" if carry else ""),
                             "changes_used": changes_used,
                             "changes_ignored": changes_ignored}],
                    "notes": poly_notes,
                },
            })
            if name in SINGLE_RULED_END:
                # P4: merged 晋国 carries an explicit full-span state_years
                # field (check_consistency.py requires it == [-1033, -403]);
                # the builder must emit it or a rebuild drops a required field.
                rows[-1]["state_years"] = [row_start, row_end]
            continue
        # multi-entry names: homonyms stay separate; the 21 groups merge
        if name in ("元", "魏国"):
            for s in entries:
                mkey = HOMONYM_KEYS[(name, s["start"])]
                p, row_start, row_end, changes_used, changes_ignored, carry = \
                    poly_entry_for(name, s["start"], s["end"])
                kind = "important" if important.get(name) == (row_start, row_end) \
                    else "map-only"
                rows.append({
                    "merged_key": mkey, "name": name,
                    "start": row_start, "end": row_end,
                    "intervals": [[row_start, row_end]],
                    "kind": kind, "in_video_range": row_start <= 1912,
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
                                 "applies_to": [row_start, row_end],
                                 "role": "base + changes as-is" + (f", {carry}" if carry else ""),
                                 "changes_used": changes_used,
                                 "changes_ignored": changes_ignored}],
                        "notes": [],
                    },
                })
            continue
        if name in CONTINUATION:
            # two contiguous entries (second starts where the first ends):
            # one row, two intervals, all descriptive fields from the
            # earliest entry (matches the formal merged rows); differing
            # wording of the later entry is recorded in notes.
            entries_sorted = sorted(entries, key=lambda s: (s["start"], s["end"]))
            assert len(entries_sorted) == 2, f"{name}: expected 2 entries"
            a, b = entries_sorted
            assert b["start"] == a["end"], f"{name}: entries not contiguous"
            intervals = [[a["start"], a["end"]], [b["start"], b["end"]]]
            kind = "important" if important.get(name) == (a["start"], b["end"]) else "map-only"
            notes = [f"单一条目，无合并。{a['notes']}"]
            notes.append(b["notes"])
            if a["founder"] != b["founder"]:
                notes.append(f"建立者两说并存：({a['start']}..{a['end']}) {a['founder']}; "
                             f"({b['start']}..{b['end']}) {b['founder']}；合并表取最早条目的建立者。")
            if a["capital"] != b["capital"]:
                notes.append(f"都城两说并存：({a['start']}..{a['end']}) {a['capital']}; "
                             f"({b['start']}..{b['end']}) {b['capital']}；合并表取最早条目的都城。")
            notes.append(f"续接条目（2026-12-01大修批）：{b['start']}..{b['end']} 区间为补录的"
                         f"续接部分，疆域沿用 {a['end']} 年版；两段区间连续，无断档。")
            use = []
            for e, role in ((a, "base + changes as-is"),
                            (b, f"continuation {b['start']}..{b['end']} — 续接条目"
                                f"（2026-12-01大修批），疆域沿用 {a['end']} 年版")):
                pe = poly_by_key[(e["name"], e["start"], e["end"])]
                use.append({"source_key": [pe["name"], pe["start"], pe["end"]],
                            "applies_to": [e["start"], e["end"]],
                            "role": role,
                            "changes_used": sorted(c["year"] for c in pe.get("changes", [])),
                            "changes_ignored": []})
            rows.append({
                "merged_key": name, "name": name,
                "start": a["start"], "end": b["end"],
                "intervals": intervals,
                "kind": kind, "in_video_range": a["start"] <= 1912,
                "founder": a["founder"], "capital": a["capital"],
                "territory": a["territory"],
                "territory_provinces": a["territory_provinces"],
                "region": a["region"],
                "sources": source_list(entries_sorted),
                "notes": notes,
                "ruling": f"续接条目（2026-12-01大修批）：{b['start']}..{b['end']} 区间补录，"
                          f"疆域沿用 {a['end']} 年版。",
                "territory_map": {
                    "coverage": "full",
                    "coverage_note": f"续接条目：两段区间连续（{a['end']} 年衔接），无断档；"
                                     f"分期03行覆盖至 {a['end']}，续接行覆盖 {b['start']}..{b['end']}。",
                    "source_rows": tm_sources(entries_sorted),
                },
                "polygons": {
                    "combine": "per-interval: each entry used as-is for its own interval; "
                               "the two intervals are contiguous, no gap.",
                    "use": use, "notes": [],
                },
            })
            continue
        assert name in MERGE_GROUPS, f"unexpected multi-entry name {name}"
        entries_sorted = sorted(entries, key=lambda s: (s["start"], s["end"]))
        merged_start = min(s["start"] for s in entries)
        raw_end = max(s["end"] for s in entries)
        if name in RULED_END:
            merged_end, ruling = RULED_END[name]
        elif name in MERGE_RULING:
            merged_end, ruling = raw_end, MERGE_RULING[name]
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
        def _poly_for(src):
            """Polygon entry for an all_states entry. Exact key first;
            else same name+start with the smallest end >= src end (a patch
            extended the polygon entry's end, e.g. 卫国 -476 -> -209);
            else same name+end with the largest start <= src start (a patch
            re-keyed the polygon entry's start, e.g. 巴国/蜀国 -1000 ->
            -1046); else same name+start with the smallest end >= src end
            for a re-keyed end (越国 -334 -> -306)."""
            key = (src["name"], src["start"], src["end"])
            if key in poly_by_key:
                return poly_by_key[key]
            cands = [e for e in polys
                     if e["name"] == src["name"] and e["start"] == src["start"]
                     and e["end"] >= src["end"]]
            if cands:
                return min(cands, key=lambda e: e["end"])
            cands = [e for e in polys
                     if e["name"] == src["name"] and e["end"] == src["end"]
                     and e["start"] <= src["start"]]
            if cands:
                return max(cands, key=lambda e: e["start"])
            raise KeyError(f"no polygon entry for {key}")
        poly_pairs = [(_s, _poly_for(_s)) for _s in entries_sorted]
        use, combine, splice_notes = poly_spec(
            name, poly_pairs, merged_start, merged_end, intervals)
        notes.extend(splice_notes)
        # territory mapping per slice
        tm_src = tm_sources(entries_sorted)
        if name in ("楚国", "齐国", "燕国"):
            cov_note = ("12组共享 (name, start) 之一：territory_map 里两行同键，"
                       "按文件顺序配对（分期02行在前、分期03行在后），各行只覆盖"
                       "自己分期。注意：分期03行是整省级（provinces），而多边形"
                       "按 build_polygons.py 用更精确的县级单位建（两片皆然），"
                       "故不要仅凭 territory_map 分期03行重建多边形。")
        elif name == "吐谷浑":
            cov_note = ("每段区间各有一行映射；断档年份（吐谷浑 372..404）"
                       "无映射——按裁定不画，不算缺失。")
        elif name == "越国":
            cov_note = ("分期02行覆盖 -2000..-476，分期03行覆盖 -475..-334；"
                       "-333..-306 年无来源行，沿用分期03行单位（结转），"
                       "coverage 记为 partial。")
        else:
            cov_note = ("每片各有一行映射，按分期覆盖：分期02行覆盖至 -476，"
                       "后一片行覆盖 -475 至合并终年；两行单位不同是两个"
                       "条目各自独立建图所致，合并表不强行统一。")
        coverage = "partial" if name == "越国" else "full within intervals"
        kind = "important" if important.get(name) == (merged_start, merged_end) \
            else "map-only"
        rows.append({
            "merged_key": name, "name": name,
            "start": merged_start, "end": merged_end,
            "intervals": intervals,
            "kind": kind, "in_video_range": merged_start <= 1912,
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
    if counts != {"total": 447, "in_video_range_-2600_1912": 430,
                 "important_in_range": 56, "map_only_in_range": 374,
                 "out_of_range_after_1912": 17}:
        errors.append(f"count mismatch: {counts}")
    # every raw entry accounted for: 469 sources - 1 犬戎 (overridden
    # below, its hardcoded row has sources []) = 468; rows 447 = 468
    # sources - 22 merged (20 MERGE_GROUPS + 2 continuations) + 1 犬戎 row
    n_src = sum(len(r["sources"]) for r in rows)
    if n_src != 468:
        errors.append(f"source entries total {n_src} != 468")

    out = {
        "title": "中国5000年历史视频 — 合并后国家表（建造者权威国家表）",
        "date": "2026-12-02",
        "generated_by": "build_merged_states.py",
        "sources": ["dataset/all_states.json (469条）",
                    "dataset/territory_map.json (469行）",
                    "dataset/state_polygons.json (469条，含新增犬戎）",
                    "FULL_SCOPE.md §(a)（56重要国家）",
                    "VERIFICATION_FULL_VIDEO.md §7 裁定"],
        "rulings_applied": [
            "越国：终年取-306（通说楚灭越前306年），注明-334之说。",
            "薛国：终年取-323（2026-12-01 A 批 A-E-国家3：原-327无出处，通说为前323齐灭薛），注明-298与-279之说（田氏薛邑之灭，非任姓薛国）。",
            "任国：终年取-221（条目值，为秦所并约-221），注明灭于齐约-300之说。",
            "郳国：终年取-335（条目值），注明-325与-261..-255之说。",
            "吐谷浑：两段区间 [313..371, 405..663]，372..404灭亡期不画。",
            "费国：2026-12-01 A 批删除 -1046..-476 切片（西周初占位，对应鲁国季孙氏费邑 phase，采邑非独立国家），现为单条目 -350..-249；两段区间裁定已废止。",
            "夫余 / 高句丽：续接条目（2026-12-01大修批），220..494 / 220..668 区间补录，疆域沿用 220 年版；一表一行、两段区间。",
            "犬戎：新增地图-only国家 -771..-771，疆域约今陕西泾渭一带（10县，1.03平方度）。",
        ],
        "counts": counts,
        "counts_reconciliation": (
            "469条原始条目 - 22处合并 = 447个独立国家（22 = 20 个 MERGE_GROUPS"
            " + 夫余/高句丽续接 2 处；犬戎在 all_states 里有 1 行，但建造器"
            " 仍以硬编码行覆盖，来源计数 469 - 1 = 468；447 = 468 - 22 + 1 犬戎行）。"
            "视频范围内（start<=1912）430行 = 56重要 + 374地图-only；"
            "范围外（1912年之后建立）17行，全部地图-only。"
            "同名不同实（元、魏国）各计2行，已含在总数内，不合并。"),
        "builder_notes": [
            "本表替代直接读 all_states.json 的 469 条：22 处合并的国家若按原表渲染会被画两次。",
            "polygons.use 按 (name, start, end) 指 state_polygons.json 条目；"
            "combine 说明如何拼接（-476/-475 拼接，或按区间取用）；不要把两个分期片的"
            "基底几何直接取并集——每个基底是不同年份的疆域。",
            "territory_map.source_rows 按分期配对；12 组共享 (name, start) 的行按文件"
            "顺序配对（分期02行在前、分期03行在后），各行只覆盖自己分期。",
            "楚/齐/燕的分期03 territory_map 行是整省级的，而多边形用县级单位建，"
            "不要仅凭 territory_map 重建这三国的分期03多边形。",
            "吐谷浑是单区间 [313,663]（2026-12-01 大修批推翻了两段区间裁定，"
            "无断档年份）；越国第二片现止于 -306（P3），-475..-306 直接取用第二"
            "片，无结转。夫余/高句丽是续接（两段区间连续、无断档），不是两段区间。",
            "32 条 all_states 条目无分期文件归属（直接新增），其 sources[].period_file"
            "为 null（续接条目除外，见 PERIOD_FILE_FALLBACK）；补丁写进正式 merged"
            "文件的来源字符串（如“新增条目（2026-12-01大修批）”）建造器无法推导，"
            "重建结果与正式文件在这些行的 period_file 上有差异，属已知漂移，"
            "不影响渲染（渲染只读 polygons.use 与 territory_map.source_rows）。"
            "正式 merged 文件里补丁累积的 notes（如费国的多条目历史 notes、夫余/"
            "高句丽的首条 notes 里并入的续接句）建造器同样无法从来源条目推导，"
            "重建结果与正式文件在 notes 上亦有差异；正式文件为准，建造器输出仅"
            "用于核对计数与结构。",
            "2026-12-02 重建与正式文件对账（447 行）：230 行在 notes/sources/ruling/"
            "territory_map/polygons 任一字段上有差异，均为来源文字与补丁手写文本，"
            "不影响渲染；渲染相关数据（kind/intervals/founder/capital/territory/"
            "provinces/region/in_video_range、polygons.use、tm.source_rows）仅 11 行"
            "不同——10 行是正式 merged 文件里内嵌的 tm 快照过期（territory_map.json"
            "已由补丁更新、merged 内嵌快照未同步：前赵/北元/南齐/后燕/后赵/唐朝/"
            "夫余/梁/突厥/高句丽），1 行是魏国（战国）polygons.use 的 changes_ignored"
            "[-256] 引用了已被删除的多边形变化；这 11 处建造器输出更接近当前源"
            "文件。另有 5 行 sources 差异是正式文件陈旧/缺失（大顺 sources 止年 1645"
            "应为 1646、归义军 sources 缺 end、突厥 sources 止年 581 应为 583、东周国/"
            "西周国 sources 为空）。正式 merged 文件的 薛国 notes/ruling 里仍含陈旧"
            "的 -327 文字（终年已改为 -323），属补丁残留，见本文件 docstring。",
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
    print("source entries accounted for:", n_src, "+ 犬戎(hardcoded) = 447 rows")
    print("wrote merged_states.json, merged_territory_map.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
