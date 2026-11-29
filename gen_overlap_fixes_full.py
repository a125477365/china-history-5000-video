#!/usr/bin/env python3
"""Generate full-range territory overlap fixes (dataset/territory_overlap_fixes_full.json).

Architecture: work on an in-memory copy of state_polygons.json.
  Phase 1 - special replacements (hand-adjudicated, applied first so the
            generic partition sees corrected geometries):
      - 成汉_334 restored from the pre-overlap backup (90.39).
      - 蜀 P03 (-1000,-316) base := P02 (-1046,-476) base.
      - 燕 slice surgery: P02 -660 += 辽西; P03 base -= 上谷/沧州/中山
        += A-only; P03 -300 := new base + 上谷 + 辽东.
  Phase 2 - generic CARVE partition (180 pairs from overlap_plan_full.json)
            + two synthetic pairs (fixed overlap geometry + active interval):
      - 汉中: winner 刘宋, loser 北魏, overlap 汉中+安康 (21 counties),
        active [439,451). (北魏 did not hold 汉中 until 451.)
      - 松潘: winner 成汉, loser 吐谷浑, overlap 松潘 patch (2.78),
        active [329,414). (吐谷浑 did not reach 龙涸 until 414.)
            For each loser entry version, partition its interval by the
            winner's version boundaries; per sub-interval compute the
            overlap; if all agree -> direct carve; else split with new
            changes at the boundary years (full-replacement semantics).
            Carves from all pairs compose (union per sub-interval).
  Phase 3 - write the fixes file (audit format: full replacement entries
            for every entry that differs from the original).
Does NOT touch state_polygons.json (the merge script does that, with backup).
Run with the venv python: ~/.venvs/china5000/bin/python gen_overlap_fixes_full.py
"""
import json
import os
from collections import defaultdict

from shapely.geometry import mapping, shape
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")


def clean(g):
    """Keep only polygon parts with real area (drop boundary slivers).
    The source geometries are valid (audit-validated); only repair when
    the result is actually invalid, so big valid geometries pass through
    untouched (buffer(0) on a 900 deg2 MultiPolygon is very slow)."""
    if g is None or g.is_empty:
        return g
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty and p.area > 1e-6]
        if not parts:
            return g
        g = unary_union(parts)
    if not g.is_valid:
        try:
            g = make_valid(g)
        except Exception:
            pass
        if g.geom_type == "GeometryCollection":
            parts = [p for p in g.geoms
                     if p.geom_type in ("Polygon", "MultiPolygon")
                     and not p.is_empty and p.area > 1e-6]
            if parts:
                g = unary_union(parts)
        try:
            g = g.buffer(0)
        except Exception:
            pass
    return g


def load_states(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["states"]


def entry_key(e):
    return (e["name"], e["start"], e["end"])


def versions(entry):
    """[(version_year_or_None, start, end, geometry)] base + changes."""
    out = []
    ch = sorted(entry.get("changes", []), key=lambda c: c["year"])
    starts = [entry["start"]] + [c["year"] for c in ch]
    geoms = [entry.get("geometry")] + [c.get("geometry") for c in ch]
    for i, (s, g) in enumerate(zip(starts, geoms)):
        e = starts[i + 1] if i + 1 < len(starts) else entry["end"]
        if g is None:
            continue
        vy = None if i == 0 else s
        out.append((vy, s, e, shape(g)))
    return out


def set_version(entry, vy, geom):
    if vy is None:
        entry["geometry"] = mapping(clean(geom))
    else:
        for c in entry.get("changes", []):
            if c["year"] == vy:
                c["geometry"] = mapping(clean(geom))
                return
        raise KeyError(f"no change year {vy} in {entry_key(entry)}")


def add_change(entry, year, geom):
    if any(c["year"] == year for c in entry.get("changes", [])):
        raise ValueError(f"change year {year} already exists in "
                         f"{entry_key(entry)}")
    entry.setdefault("changes", []).append(
        {"year": year, "geometry": mapping(clean(geom))})
    entry["changes"] = sorted(entry["changes"], key=lambda c: c["year"])


def active_geom(entry, year):
    if year < entry["start"] or year >= entry["end"]:
        return None
    g = entry.get("geometry")
    for c in sorted(entry.get("changes", []), key=lambda c: c["year"]):
        if c["year"] <= year:
            g = c.get("geometry")
        else:
            break
    return shape(g) if g else None


def name_active(entries_by_name, name, year):
    gs = []
    for e in entries_by_name.get(name, []):
        g = active_geom(e, year)
        if g is not None and not g.is_empty:
            gs.append(g)
    if not gs:
        return None
    return unary_union(gs)


def name_boundaries(entries_by_name, name):
    ys = set()
    for e in entries_by_name.get(name, []):
        ys.add(e["start"])
        ys.add(e["end"])
        for c in e.get("changes", []):
            ys.add(c["year"])
    return ys


def geom_equal(a, b, tol=0.01):
    if a is None or b is None:
        return a is b
    if a.is_empty and b.is_empty:
        return True
    if abs(a.area - b.area) > tol:
        return False
    try:
        if a.equals(b):
            return True
    except Exception:
        pass
    try:
        return a.symmetric_difference(b).area < tol
    except Exception:
        return False

# ------------------------------------------------------------------ counties
def load_counties():
    with open(os.path.join(BASE, "china_counties_all.json"),
              encoding="utf-8") as f:
        cj = json.load(f)
    feats = cj["features"] if isinstance(cj, dict) else cj
    out = []
    for ft in feats:
        props = ft["properties"]
        ad = str(props.get("adcode", props.get("code", "")))
        name = props.get("name", "?")
        g = shape(ft["geometry"])
        if g.is_empty:
            continue
        out.append((ad, name, g))
    return out


def counties_union(counties, pref, names):
    gs = []
    for ad, name, g in counties:
        if not ad.startswith(pref):
            continue
        if names is not None and not any(n in name for n in names):
            continue
        gs.append(g)
    if not gs:
        return None
    return unary_union(gs)


def hanzhong_ankang():
    """汉中市 (6107) + 安康市 (6109) county union (21 counties, 4.88)."""
    gs = []
    for fn in ("counties/pref_610700_full.json",
               "counties/pref_610900_full.json"):
        p = os.path.join(DS, fn)
        if not os.path.exists(p):
            return None
        with open(p, encoding="utf-8") as f:
            cj = json.load(f)
        feats = cj["features"] if isinstance(cj, dict) else cj
        for ft in feats:
            g = shape(ft["geometry"])
            if not g.is_empty:
                gs.append(g)
    return unary_union(gs)


# ------------------------------------------------------------------ partition
def collect_carves(entries, plan, synthetic, skipped):
    """{(entry_key, version_year): [(sub_start, sub_end, overlap, pair_key)]}.
    `synthetic` = [(winner, loser, overlap_geom, active_start, active_end, label)].
    Overlaps are computed from the CURRENT (working-copy) geometries."""
    by_name = defaultdict(list)
    for e in entries:
        by_name[e["name"]].append(e)
    carves = defaultdict(list)

    def record(loser, winner_bounds, overlap_fn, label):
        for eL in by_name.get(loser, []):
            for vy, vs, ve, g in versions(eL):
                bounds = sorted(y for y in winner_bounds if vs < y < ve)
                edges = [vs] + bounds + [ve]
                for i in range(len(edges) - 1):
                    s0, s1 = edges[i], edges[i + 1]
                    ov = overlap_fn(g, s0, s1)
                    if ov is None or ov.is_empty or ov.area < 0.01:
                        continue
                    carves[(entry_key(eL), vy)].append((s0, s1, ov, label))

    for pk, p in sorted(plan["pairs"].items()):
        if p["treatment"] != "CARVE":
            continue
        w = p["winner"]
        l = p.get("loser")
        if l is None:
            l = p["states"][0] if p["states"][1] == w else p["states"][1]
        wb = name_boundaries(by_name, w)

        def overlap_fn(g, s0, s1, w=w):
            wg = name_active(by_name, w, s0)
            if wg is None:
                return None
            try:
                return clean(g.intersection(wg))
            except Exception:
                try:
                    return clean(clean(g).intersection(clean(wg)))
                except Exception:
                    return None
        record(l, wb, overlap_fn, pk)

    for (w, l, ov_geom, a0, a1, label) in synthetic:
        wb = name_boundaries(by_name, w) | {a0, a1}

        def overlap_fn(g, s0, s1, ov_geom=ov_geom, a0=a0, a1=a1):
            if s1 <= a0 or s0 >= a1:
                return None
            try:
                return clean(g.intersection(ov_geom))
            except Exception:
                return None
        record(l, wb, overlap_fn, label)
    return carves


def resolve_and_apply(entries, carves, skipped, log):
    """Apply the collected carves to the working-copy entries in place."""
    idx = {entry_key(e): e for e in entries}
    def _sort_key(kv):
        (name, s, e), vy = kv[0]
        return (name, s, e, -10**9 if vy is None else vy)

    for (ek, vy), subs in sorted(carves.items(), key=_sort_key):
        e = idx[ek]
        target = None
        for vyy, vs, ve, g in versions(e):
            if vyy == vy:
                target = (vs, ve, g)
                break
        if target is None:
            skipped.append(f"{ek} v{vy}: version not found -- SKIPPED")
            continue
        vs, ve, g = target
        label = f"{ek[0]} ({ek[1]},{ek[2]}) v{vy}"
        edges = sorted({vs, ve} | {s0 for s0, _, _, _ in subs}
                       | {s1 for _, s1, _, _ in subs})
        intervals = []
        for i in range(len(edges) - 1):
            s0, s1 = edges[i], edges[i + 1]
            ovs = [ov for (a, b, ov, _) in subs if a <= s0 and b >= s1]
            union = None
            if ovs:
                union = clean(unary_union(ovs))
                if union is not None and (union.is_empty or union.area < 0.01):
                    union = None
            intervals.append((s0, s1, union))
        if all(u is None for _, _, u in intervals):
            continue
        first = intervals[0][2]
        if all((u is None and first is None) or
               (u is not None and first is not None and geom_equal(u, first))
               for _, _, u in intervals):
            if first is None:
                continue
            new = clean(g.difference(first))
            if new.is_empty or new.area <= 0.05:
                skipped.append(f"{label}: direct carve would empty the "
                               f"version ({g.area:.2f} - {first.area:.2f})")
                continue
            set_version(e, vy, new)
            log.append(f"  CARVE {label} [{vs},{ve}): {g.area:.2f} -> "
                       f"{new.area:.2f}")
            continue
        # split
        if intervals[0][2] is not None:
            new = clean(g.difference(intervals[0][2]))
            if new.is_empty or new.area <= 0.05:
                skipped.append(f"{label}: split carve would empty the version")
                continue
            set_version(e, vy, new)
            log.append(f"  CARVE {label} [{vs},{ve}): {g.area:.2f} -> "
                       f"{new.area:.2f} (split)")
        prev = intervals[0][2]
        for s0, s1, u in intervals[1:]:
            same = (u is None and prev is None) or \
                (u is not None and prev is not None and geom_equal(u, prev))
            if same:
                continue
            ng = g if u is None else clean(g.difference(u))
            if ng.is_empty or ng.area <= 0.05:
                skipped.append(f"{label}: split change at {s0} would empty "
                               f"the version -- skipped (later sub-intervals "
                               f"keep the first interval's carved geometry)")
                break
            try:
                add_change(e, s0, ng)
            except ValueError as exc:
                skipped.append(f"{label}: {exc} -- skipped (later "
                               f"sub-intervals keep the first interval's "
                               f"carved geometry)")
                break
            log.append(f"  SPLIT {label}: new change {s0} = {ng.area:.2f} "
                       f"(orig {g.area:.2f})")
            prev = u

# ---------------------------------------------------------------------- main
def main():
    orig = load_states(os.path.join(DS, "state_polygons.json"))
    assert len(orig) == 441, len(orig)
    # working copy (deep copy via round-trip)
    entries = json.loads(json.dumps(orig))
    idx = {entry_key(e): e for e in entries}
    by_name = defaultdict(list)
    for e in entries:
        by_name[e["name"]].append(e)
    with open(os.path.join(BASE, "overlap_plan_full.json"),
              encoding="utf-8") as f:
        plan = json.load(f)
    skipped = []
    log = []

    # ============================ Phase 1: special replacements
    # --- 成汉_334 restore from pre-overlap backup
    backup = load_states(os.path.join(DS, "state_polygons_pre_overlap_merge.json"))
    bidx = {entry_key(e): e for e in backup}
    ch_key = ("成汉", 304, 347)
    ch334_orig = None
    for c in bidx[ch_key].get("changes", []):
        if c["year"] == 334:
            ch334_orig = shape(c["geometry"])
    assert ch334_orig is not None and abs(ch334_orig.area - 90.39) < 0.05, \
        f"backup 成汉_334 area {ch334_orig.area:.2f} != 90.39"
    set_version(idx[ch_key], 334, ch334_orig)
    log.append(f"  SPECIAL 成汉_334: restore 87.61 -> {ch334_orig.area:.2f} "
               f"(from pre-overlap backup)")

    # --- 蜀 P03 base := P02 base
    shu_p02 = idx[("蜀国", -1046, -476)]
    shu_p03 = idx[("蜀国", -1000, -316)]
    p02_base = shape(shu_p02["geometry"])
    p03_base = shape(shu_p03["geometry"])
    set_version(shu_p03, None, p02_base)
    log.append(f"  SPECIAL 蜀 P03 base: {p03_base.area:.2f} -> "
               f"{p02_base.area:.2f} (= P02 base; -476 jump -> 0)")

    # --- 燕 slice surgery
    counties = load_counties()
    yan_p02 = idx[("燕国", -1046, -476)]
    yan_p03 = idx[("燕国", -1046, -222)]
    p02_660 = None
    for c in yan_p02.get("changes", []):
        if c["year"] == -660:
            p02_660 = shape(c["geometry"])
    p03_base_g = shape(yan_p03["geometry"])
    p03_300 = None
    for c in yan_p03.get("changes", []):
        if c["year"] == -300:
            p03_300 = shape(c["geometry"])
    a_only = clean(p02_660.difference(p03_base_g))
    b_only = clean(p03_base_g.difference(p02_660))
    print(f"  燕 A-only {a_only.area:.2f} / B-only {b_only.area:.2f} "
          f"(expect 1.82 / 6.64)")

    def patch_from_counties(pref_names, diff, expect, label):
        parts = []
        for pref, names in pref_names:
            u = counties_union(counties, pref, names)
            if u is not None:
                parts.append(u)
        u = clean(unary_union(parts)) if parts else None
        p = clean(u.intersection(diff)) if u is not None else None
        got = p.area if p is not None and not p.is_empty else 0.0
        print(f"    {label}: {got:.2f} (expect {expect:.2f})")
        assert abs(got - expect) < 0.15, \
            f"{label} patch {got:.2f} != {expect:.2f}"
        return p

    liaoxi = patch_from_counties(
        [("2113", None), ("2114", ["建昌"])], b_only, 2.46, "辽西 patch")
    shanggu = patch_from_counties(
        [("1307", ["宣化", "万全", "崇礼", "怀安", "怀来", "涿鹿", "赤城",
                   "下花园", "桥东", "桥西"])], b_only, 1.91, "上谷 patch")
    cangzhou = patch_from_counties(
        [("1309", None)], b_only, 1.26, "沧州 patch")
    zhongshan = patch_from_counties(
        [("1301", ["藁城", "栾城", "正定", "行唐", "灵寿", "赞皇", "平山",
                   "元氏"]),
         ("1306", ["定州", "安国"])], b_only, 1.00, "中山 patch")
    aonly_patch = patch_from_counties(
        [("1306", ["阜平", "唐县", "涞源", "定兴", "高阳", "容城", "安新",
                   "曲阳", "顺平", "博野", "雄县"]),
         ("1302", None), ("1308", ["宽城"]), ("1310", ["大城"])],
        a_only, 1.82, "A-only patch")
    liaodong = clean(p03_300.difference(p03_base_g))
    print(f"    辽东 patch: {liaodong.area:.2f} (expect 8.02), centroid "
          f"({liaodong.centroid.x:.2f}, {liaodong.centroid.y:.2f}), bounds "
          f"{[round(v, 2) for v in liaodong.bounds]}")
    assert abs(liaodong.area - 8.02) < 0.15
    assert 121.0 < liaodong.centroid.x < 127.0 and \
        39.0 < liaodong.centroid.y < 43.0, "辽东 patch not in 辽宁中东部"
    new_p02_660 = clean(unary_union([p02_660, liaoxi]))
    new_p03_base = clean(unary_union(
        [p03_base_g.difference(unary_union([shanggu, cangzhou, zhongshan])),
         aonly_patch]))
    new_p03_300 = clean(unary_union([new_p03_base, shanggu, liaodong]))
    print(f"  SPECIAL 燕 P02 -660: {p02_660.area:.2f} -> {new_p02_660.area:.2f} "
          f"(expect ~14.23)")
    print(f"  SPECIAL 燕 P03 base: {p03_base_g.area:.2f} -> {new_p03_base.area:.2f} "
          f"(expect ~14.24)")
    print(f"  SPECIAL 燕 P03 -300: {p03_300.area:.2f} -> {new_p03_300.area:.2f} "
          f"(expect ~24.17)")
    assert abs(new_p02_660.area - 14.23) < 0.15
    assert abs(new_p03_base.area - 14.24) < 0.15
    assert abs(new_p02_660.area - new_p03_base.area) < 0.1, \
        "燕 -476 jump not closed"
    assert abs(new_p03_300.area - 24.17) < 0.2
    set_version(yan_p02, -660, new_p02_660)
    set_version(yan_p03, None, new_p03_base)
    set_version(yan_p03, -300, new_p03_300)
    log.append("  SPECIAL 燕: P02 -660 +辽西, P03 base -上谷/沧州/中山 +A-only, "
               "P03 -300 = new base +上谷+辽东; -476 jump "
               f"{abs(new_p02_660.area - new_p03_base.area):.2f}")

    # ============================ Phase 2: synthetic pairs
    hz = hanzhong_ankang()
    if hz is None:
        hz = unary_union([counties_union(counties, "6107", None),
                          counties_union(counties, "6109", None)])
    hz = clean(hz)
    print(f"  SPECIAL 汉中+安康 union: {hz.area:.2f} deg2 (expect 4.88)")
    assert abs(hz.area - 4.88) < 0.1, f"汉中+安康 area {hz.area:.2f} != 4.88"
    tuyu329 = name_active(by_name, "吐谷浑", 329)
    ch314 = None
    for c in idx[ch_key].get("changes", []):
        if c["year"] == 314:
            ch314 = shape(c["geometry"])
    patch = clean(tuyu329.intersection(ch314))
    assert abs(patch.area - 2.78) < 0.05, \
        f"松潘 patch area {patch.area:.2f} != 2.78"
    print(f"  SPECIAL 松潘 patch: {patch.area:.2f} deg2, centroid "
          f"({patch.centroid.x:.2f}, {patch.centroid.y:.2f})")
    synthetic = [
        ("刘宋", "北魏", hz, 439, 451, "SYNTH-汉中"),
        ("成汉", "吐谷浑", patch, 329, 414, "SYNTH-松潘"),
    ]
    carves = collect_carves(entries, plan, synthetic, skipped)
    print(f"generic+synthetic carve targets: {len(carves)} (entry, version)")
    resolve_and_apply(entries, carves, skipped, log)

    # ============================ Phase 3: materialize fixes file
    orig_idx = {entry_key(e): e for e in orig}
    fixes = []
    for e in entries:
        o = orig_idx[entry_key(e)]
        if e == o:
            continue
        new_entry = json.loads(json.dumps(e))
        note = o.get("note", "")
        note += (" [FULL-OVERLAP: fixed by the full-range overlap pass "
                 "(VERIFICATION_B_territory.md); see "
                 "dataset/territory_overlap_fixes_full.json.]")
        new_entry["note"] = note
        # validate
        g = new_entry.get("geometry")
        assert g is None or not shape(g).is_empty, \
            f"{entry_key(e)} empty base"
        for c in new_entry.get("changes", []):
            assert not shape(c["geometry"]).is_empty, \
                f"{entry_key(e)} empty change {c['year']}"
        years = [c["year"] for c in new_entry.get("changes", [])]
        assert len(years) == len(set(years)), \
            f"{entry_key(e)} duplicate change years"
        fixes.append(new_entry)
    out = {"title": "中国5000年历史视频 — 全范围重叠疆域修正 "
                    "(full-range territory overlap fixes)",
           "total": len(fixes),
           "convention": "Change geometries are FULL territories at "
                         "their year (replacement semantics). A carved "
                         "version = original version minus the overlap "
                         "with a later-drawn state (draw order: the winner "
                         "held the land); a split change at a winner "
                         "boundary year restores the original geometry "
                         "when the winner's claim ends. See "
                         "overlap_plan_full.json for the per-pair treatment "
                         "and VERIFICATION_B_territory.md for adjudications.",
           "note": "CARVE pairs only (180) + 2 synthetic pairs (汉中, 松潘) "
                   "+ special replacements (成汉_334 restore, 蜀/燕 slice "
                   "jumps). CLIP pairs (709) are left to the engine's "
                   "topmost-wins clip; CONTROL (武周) and TRIAL_V22 (48) "
                   "are handled elsewhere.",
           "states": fixes}
    with open(os.path.join(DS, "territory_overlap_fixes_full.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"\nwrote {len(fixes)} fix entries to "
          f"dataset/territory_overlap_fixes_full.json")
    print("\n".join(log))
    print(f"\nskipped operations ({len(skipped)}):")
    for s in skipped:
        print(f"  !! {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
