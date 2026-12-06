#!/usr/bin/env python3
"""Build Shapely territory polygons for all states from
dataset/territory_map.json + county/province GeoJSON.

Outputs dataset/state_polygons.json:
{"total": <number of states>, "states": [{name, start, end, kind, geometry (GeoJSON or null),
                           changes: [{year, geometry}], note}]}

Rules (per the task):
- kind counties -> union named county features; provinces -> union named
  province features; mixed -> union both; none -> null geometry.
- changes: one geometry per change entry, built from that entry's units
  as listed (the overlap of change units vs base units is recorded in
  the note; the engine decides how to combine them).
- 12 duplicated (name, start) period-boundary slices are keyed by
  (name, start, end); ends come from dataset/all_states.json, matched
  in file order within each (name, start) group (verified: both files
  list the period_02 slice first, period_03 second).
- 楚/齐/燕: the period_03 slice is kind provinces but the period_02
  slice is kind mixed (county-level). The MORE PRECISE county-level
  units are used for BOTH slices.
- Three Kingdoms (曹魏/蜀汉/东吴/西晋）: the map lists whole provinces
  but the notes say the precise boundaries follow territories.py's
  river/mountain splits, and the trial must come out IDENTICAL to
  territories.py. So these four are built from territories.py's
  build_three_kingdoms(): 曹魏=魏， 蜀汉=蜀， 东吴=吴， 西晋 base=魏+蜀，
  西晋 change 280=魏+蜀+吴， 曹魏 change 238=魏+辽宁省.
  (Verified: territories.py clips 魏 to south of the Great Wall, so its
  魏 contains no 辽宁 -- consistent with the map note that 辽东 was
  公孙氏割据 pre-238 and not in the base. The 238 change therefore
  adds the whole 辽宁省, 15.919 deg^2.)
- Duplicate county names (22 names; 6 actually referenced) are resolved
  from adcode hints in the state note: exact 6-digit adcode, "NN 开头"
  prefix, city name, or province name. The resolution method is logged.

Layered replay (2026-12-05): geometries that cannot be rebuilt from
territory_map.json units alone (hand edits merged into state_polygons.json
over 2026-11-29..12-05: audit fixes, overlap fixes, the 2026-12-03 map
bigfix batch, 12-04 group-A fixes, 12-05 leftover fixes) are replayed
from dataset/territory_overlays.json by apply_overlays(), AFTER the
tm-driven build and BEFORE writing the file. Layers apply in order
L1 audit -> L2 overlap -> L3 bigfix -> L4 overrides (geometry patches
taken verbatim from the current state_polygons.json); a later layer
wins. Overlay keys are (name, start, end) for bases and
(name, start, end, year) for changes; matching tries the exact key
first, then falls back to a unique (name, start) match (alignment
drift) with a log line, and skips ambiguous matches. Protected keys
(whose tm writeback already reproduces the correct geometry, e.g.
北魏 397/410/436 and 刘宋 423/443/451 changes) must NOT appear in
L1-L3 and are skipped if present. See build_overlays.py, which
generates dataset/territory_overlays.json with a per-key consistency
gate (fix-file geometry must match the current polygons geometry
within 0.1% area and 0.01 deg bounds, or the entry is excluded).
Key renames (2026-12-05 key fix): the fresh rebuild keys states by
all_states ends, but the engine (territories.py) looks polygons up by
merged_states source_key, which references the CURRENT file's keys.
apply_key_renames() runs AFTER apply_overlays() and renames rebuilt
states to the current file's keys, per the "key_renames" list in the
overlay file (fresh key -> current key; merge targets excluded -- e.g.
the approved Ni merge keeps its fresh key -800--335). Without this,
states whose key drifted are silently dropped by the engine (and a
lane state crashes the render with KeyError). See build_overlays.py,
which computes key_renames from the disciplined current<->fresh
pairing.
CLI: --out PATH (default dataset/state_polygons.json),
--overlays PATH (default dataset/territory_overlays.json),
--no-overlays to skip the overlay step (fresh tm-only rebuild).
"""
import argparse
import json, os, re, sys

from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely import make_valid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from territories import (build_three_kingdoms, build_shuhan_chuanxi,
                         guizhou_east_of_wuling, _load_provinces)

BASE = os.path.dirname(os.path.abspath(__file__))

# adcode prefixes: first 2 digits = province, first 4 = prefecture-level city.
CITY_PREFIX = {
    "沈阳": "2101", "鞍山": "2103", "大连": "2102", "吉林": "2202",
    "福州": "3501", "兰州": "6201", "西安": "6101", "石家庄": "1301",
    "张家口": "1307", "拉萨": "5401", "南京": "3201", "徐州": "3203",
    "开封": "4102", "太原": "1401", "呼和浩特": "1501",
}
PROV_PREFIX = {
    "陕西": "61", "河北": "13", "辽宁": "21", "甘肃": "62", "福建": "35",
    "西藏": "54", "吉林": "22", "江苏": "32", "河南": "41", "浙江": "33",
    "山西": "14", "山东": "37", "安徽": "34", "湖北": "42", "湖南": "43",
    "广东": "44", "广西": "45", "四川": "51", "贵州": "52", "云南": "53",
    "青海": "63", "宁夏": "64", "新疆": "65", "内蒙古": "15",
    "北京": "11", "天津": "12", "上海": "31", "重庆": "50",
}


def to_shapely(geom_dict):
    if geom_dict is None:
        return None
    g = shape(geom_dict)
    return g if not g.is_empty else None


def clean_geom(g):
    """Return a valid Polygon/MultiPolygon or None."""
    if g is None or g.is_empty:
        return None
    try:
        g = make_valid(g)
    except Exception:
        pass
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
        if not parts:
            return None
        g = unary_union(parts)
    if g.geom_type not in ("Polygon", "MultiPolygon"):
        return None
    return g if not g.is_empty else None


def load_counties():
    with open(os.path.join(BASE, "china_counties_all.json"),
              encoding="utf-8") as f:
        feats = json.load(f)["features"]
    by_name = {}
    n_invalid = 0
    for ft in feats:
        name = ft["properties"]["name"]
        adcode = ft["properties"]["adcode"]
        g = to_shapely(ft["geometry"])
        if g is None:
            continue
        if not g.is_valid:
            n_invalid += 1
            g = clean_geom(g)
            if g is None:
                continue
        by_name.setdefault(name, []).append((adcode, g))
    print(f"  counties: {n_invalid} input geometries invalid, repaired via make_valid")
    return by_name


def safe_union(geoms):
    """Union with a robust fallback: pre-validated parts, then an
    iterative pairwise union if the bulk union hits a topology error."""
    parts = []
    for g in geoms:
        g = clean_geom(g)
        if g is not None:
            parts.append(g)
    if not parts:
        return None
    try:
        return clean_geom(unary_union(parts))
    except Exception as e:
        print(f"  safe_union: bulk union failed ({e}); falling back to iterative union",
              flush=True)
        acc = parts[0]
        for g in parts[1:]:
            try:
                acc = clean_geom(acc.union(g))
            except Exception:
                try:
                    acc = clean_geom(acc.buffer(0).union(g.buffer(0)))
                except Exception:
                    continue
            if acc is None:
                return None
        return acc


def resolve_county(name, candidates, note, state_label, log):
    """Pick one (adcode, geom) from duplicate-name candidates using the note."""
    if len(candidates) == 1:
        return candidates[0]
    # (a) exact 6-digit adcode in the note
    for m in re.finditer(r"(\d{6})", note or ""):
        for ad, g in candidates:
            if str(ad) == m.group(1):
                log.append(f"{state_label}: {name} -> adcode {ad} (exact in note)")
                return (ad, g)
    # (b) "NN 开头" prefix
    for m in re.finditer(r"(\d{2})\s*开头", note or ""):
        pref = m.group(1)
        hit = [(ad, g) for ad, g in candidates if str(ad).startswith(pref)]
        if len(hit) == 1:
            log.append(f"{state_label}: {name} -> adcode {hit[0][0]} (prefix {pref} in note)")
            return hit[0]
    # (c) city name in the note
    for city, pref in CITY_PREFIX.items():
        if city in (note or ""):
            hit = [(ad, g) for ad, g in candidates if str(ad).startswith(pref)]
            if len(hit) == 1:
                log.append(f"{state_label}: {name} -> adcode {hit[0][0]} (city {city} in note)")
                return hit[0]
    # (d) province name in the note
    for prov, pref in PROV_PREFIX.items():
        if prov in (note or ""):
            hit = [(ad, g) for ad, g in candidates if str(ad).startswith(pref)]
            if len(hit) == 1:
                log.append(f"{state_label}: {name} -> adcode {hit[0][0]} (province {prov} in note)")
                return hit[0]
    # fallback: first candidate, flagged loudly
    ad, g = candidates[0]
    log.append(f"{state_label}: {name} -> adcode {ad} (AMBIGUOUS, no hint in note; "
               f"picked first of {[c[0] for c in candidates]})")
    return (ad, g)


def apply_overlays(out_states, overlays_path):
    """Apply dataset/territory_overlays.json layers L1->L2->L3->L4 onto
    out_states (in place). Returns a stats dict.

    Each overlay entry: {name, start, end, year (null = base),
    geometry (GeoJSON dict or null), source}. Matching: an explicit
    target (target_start/target_end, resolved by build_overlays with
    pairing discipline) wins first; then exact (name, start, end);
    then a unique (name, end) match (start drift); then a unique
    (name, start) match (end drift: the rebuilt end comes from
    all_states while the overlay key may carry the current polygons
    end); each fallback is logged, and ambiguous matches are skipped,
    never guessed.
    Base entries replace state geometry (even from null, e.g. a
    kind=none state that carries geometry in the current polygons);
    change entries replace the same-year change or append a new one.
    Protected keys listed in the overlay file are skipped by scope:
    scope "all" in every layer, "L1-L2" in L1/L2/L3, "L2" in L2 only
    (their tm writeback already reproduces the correct geometry).
    A provenance marker is appended to the state note per layer applied.
    If the overlay file is absent, the step is skipped (fresh rebuild).
    """
    stats = {"applied": 0, "skipped_protected": 0, "unmatched": 0,
             "fallback": 0, "per_layer": {}, "log": []}
    if not overlays_path or not os.path.exists(overlays_path):
        print(f"overlays: {overlays_path} not found; skipping overlay step "
              f"(fresh tm-only rebuild)", flush=True)
        return stats
    with open(overlays_path, encoding="utf-8") as f:
        ov = json.load(f)
    prot_all = set()    # scope "all": skip in every layer (safety net)
    prot_l1l3 = set()   # scope "all"/"L1-L2": skip in L1/L2/L3
    prot_l2 = set()     # scope "all"/"L1-L2"/"L2": skip in L2
    for p in ov.get("protected_keys", []):
        k = (p["name"], p["start"], p["end"], p.get("year"))
        scope = p.get("scope", "all")
        if scope == "all":
            prot_all.add(k)
            prot_l1l3.add(k)
            prot_l2.add(k)
        elif scope == "L1-L2":
            prot_l1l3.add(k)
            prot_l2.add(k)
        elif scope == "L2":
            prot_l2.add(k)
    by_exact = {(s["name"], s["start"], s["end"]): s for s in out_states}
    from collections import defaultdict
    by_ns = defaultdict(list)
    by_ne = defaultdict(list)
    for s in out_states:
        by_ns[(s["name"], s["start"])].append(s)
        by_ne[(s["name"], s["end"])].append(s)

    def match(entry):
        """Ordered matcher: explicit target key first (build_overlays
        resolved the fresh counterpart with pairing discipline); then
        exact (name,start,end); then unique (name,end) (start drift);
        then unique (name,start) (end drift). Ambiguous fallbacks
        return None (skip, do not guess)."""
        ts, te = entry.get("target_start"), entry.get("target_end")
        if ts is not None and te is not None:
            k = (entry["name"], ts, te)
            if k in by_exact:
                return by_exact[k], "target"
        key = (entry["name"], entry["start"], entry["end"])
        if key in by_exact:
            return by_exact[key], "exact"
        cands = by_ne.get((entry["name"], entry["end"]), [])
        if len(cands) == 1:
            return cands[0], "fallback-end"
        cands = by_ns.get((entry["name"], entry["start"]), [])
        if len(cands) == 1:
            return cands[0], "fallback-start"
        return None, "unmatched"

    for layer in ov.get("layers", []):
        lname = layer.get("layer", "?")
        n_app = n_skip = n_unm = 0
        for entry in layer.get("entries", []):
            vkey = (entry["name"], entry["start"], entry["end"],
                    entry.get("year"))
            if vkey in prot_all:
                n_skip += 1
                stats["log"].append(
                    f"{lname} SKIP protected(all) {entry['name']} "
                    f"{entry['start']} year={entry.get('year')}")
                continue
            if lname in ("L1", "L2", "L3") and vkey in prot_l1l3:
                n_skip += 1
                stats["log"].append(
                    f"{lname} SKIP protected(L1-L2) {entry['name']} "
                    f"{entry['start']} year={entry.get('year')}")
                continue
            if lname == "L2" and vkey in prot_l2:
                n_skip += 1
                stats["log"].append(
                    f"{lname} SKIP protected(L2-only) {entry['name']} "
                    f"{entry['start']} year={entry.get('year')}")
                continue
            state, how = match(entry)
            if state is None:
                n_unm += 1
                stats["log"].append(
                    f"{lname} UNMATCHED {entry['name']} {entry['start']}-"
                    f"{entry['end']} year={entry.get('year')}")
                continue
            if how not in ("exact", "target"):
                stats["fallback"] += 1
                if how == "fallback-end":
                    stats["log"].append(
                        f"{lname} FALLBACK (name,end) {entry['name']} "
                        f"{entry['start']}-{entry['end']} -> rebuilt "
                        f"{state['start']}-{state['end']} (start drift)")
                else:
                    stats["log"].append(
                        f"{lname} FALLBACK (name,start) {entry['name']} "
                        f"{entry['start']} (overlay end {entry['end']} -> "
                        f"rebuilt end {state['end']}; end drift)")
            geom = entry.get("geometry")
            year = entry.get("year")
            if year is None:
                state["geometry"] = geom
                what = "base"
            else:
                hit = [c for c in state["changes"] if c["year"] == year]
                if hit:
                    hit[0]["geometry"] = geom
                    what = f"change {year} (replace)"
                else:
                    state["changes"].append({"year": year, "geometry": geom})
                    state["changes"].sort(key=lambda c: c["year"])
                    what = f"change {year} (new)"
            marker = f"【覆盖层 {lname}】{what}几何取自{entry.get('source', lname)}。"
            if marker not in state.get("note", ""):
                state["note"] = (state.get("note", "") + " " + marker).strip()
            n_app += 1
        stats["per_layer"][lname] = {"applied": n_app, "skipped_protected": n_skip,
                                     "unmatched": n_unm}
        stats["applied"] += n_app
        stats["skipped_protected"] += n_skip
        stats["unmatched"] += n_unm
    print(f"overlays: applied {stats['applied']} entries, "
          f"skipped_protected {stats['skipped_protected']}, "
          f"unmatched {stats['unmatched']}, "
          f"fallback_matches {stats['fallback']}", flush=True)
    for line in stats["log"]:
        print("  OVERLAY:", line, flush=True)
    return stats


def apply_key_renames(out_states, overlays_path):
    """Rename rebuilt states to the current file's keys, per the
    "key_renames" list in the overlay file (fresh key -> current key).
    Runs AFTER apply_overlays() (overlays match by the fresh key).
    Returns a stats dict. A rename whose from-key is missing is an
    error (the overlay file was built against a different fresh
    rebuild); a rename whose to-key already exists is an error
    (duplicate key). Merge targets are NOT in key_renames (their fresh
    key is the approved merged key) -- see build_overlays.py.
    """
    stats = {"renamed": 0, "missing": 0, "collision": 0, "log": []}
    if not overlays_path or not os.path.exists(overlays_path):
        print("key_renames: no overlay file; skipping", flush=True)
        return stats
    with open(overlays_path, encoding="utf-8") as f:
        ov = json.load(f)
    renames = ov.get("key_renames", [])
    if not renames:
        print("key_renames: none listed in overlay file", flush=True)
        return stats
    by_key = {(s["name"], s["start"], s["end"]): s for s in out_states}
    for r in renames:
        fk = tuple(r["from"])
        tk = tuple(r["to"])
        state = by_key.get(fk)
        if state is None:
            stats["missing"] += 1
            stats["log"].append(
                f"MISSING from-key {fk[0]} {fk[1]}-{fk[2]} "
                f"(target {tk[0]} {tk[1]}-{tk[2]}); overlay file built "
                f"against a different fresh rebuild?")
            continue
        if tk in by_key and tk != fk:
            stats["collision"] += 1
            stats["log"].append(
                f"COLLISION to-key {tk[0]} {tk[1]}-{tk[2]} already exists; "
                f"cannot rename {fk[0]} {fk[1]}-{fk[2]}")
            continue
        del by_key[fk]
        state["start"], state["end"] = tk[1], tk[2]
        by_key[tk] = state
        marker = (f"【键恢复】重建键 {fk[0]} {fk[1]}-{fk[2]} 改回当前文件键 "
                  f"{tk[0]} {tk[1]}-{tk[2]}（与 merged_states source_key 对齐；"
                  f"2026-12-05 键修复）。")
        if marker not in state.get("note", ""):
            state["note"] = (state.get("note", "") + " " + marker).strip()
        stats["renamed"] += 1
        stats["log"].append(
            f"RENAMED {fk[0]} {fk[1]}-{fk[2]} -> {tk[0]} {tk[1]}-{tk[2]} "
            f"[{r.get('rule', '?')}]")
    print(f"key_renames: renamed {stats['renamed']}, "
          f"missing {stats['missing']}, collision {stats['collision']}",
          flush=True)
    for line in stats["log"]:
        print("  KEY-RENAME:", line, flush=True)
    return stats


def main():
    ap = argparse.ArgumentParser(
        description="Build state_polygons.json from territory_map.json + overlays")
    ap.add_argument("--out", default=os.path.join(BASE, "dataset", "state_polygons.json"),
                    help="output path (default: dataset/state_polygons.json)")
    ap.add_argument("--overlays", default=os.path.join(BASE, "dataset", "territory_overlays.json"),
                    help="overlay file path (default: dataset/territory_overlays.json)")
    ap.add_argument("--no-overlays", action="store_true",
                    help="skip the overlay step (fresh tm-only rebuild)")
    args = ap.parse_args()

    counties = load_counties()
    provinces = _load_provinces()
    n_pinv = 0
    for k, g in list(provinces.items()):
        if not g.is_valid:
            n_pinv += 1
            provinces[k] = clean_geom(g)
    print(f"  provinces: {n_pinv} input geometries invalid, repaired via make_valid",
          flush=True)
    print(f"loaded {sum(len(v) for v in counties.values())} county features "
          f"({len(counties)} distinct names), {len(provinces)} provinces", flush=True)

    with open(os.path.join(BASE, "dataset", "all_states.json"),
              encoding="utf-8") as f:
        all_states = json.load(f)["states"]
    with open(os.path.join(BASE, "dataset", "territory_map.json"),
              encoding="utf-8") as f:
        tmap = json.load(f)["states"]

    # --- join ends: ordered queues per (name, start) ---
    from collections import defaultdict, deque
    ends_q = defaultdict(deque)
    for s in all_states:
        ends_q[(s["name"], s["start"])].append(s["end"])
    assert len(all_states) == len(tmap), (len(all_states), len(tmap))
    assert sorted((s["name"], s["start"]) for s in all_states) == \
        sorted((s["name"], s["start"]) for s in tmap), "name/start multisets differ"

    # --- reconcile 楚/齐/燕: county-level (mixed) units for both slices ---
    recon = {}
    for name in ("楚国", "齐国", "燕国"):
        slices = [s for s in tmap if s["name"] == name]
        assert len(slices) == 2, (name, len(slices))
        mixed = [s for s in slices if s["kind"] == "mixed"]
        prov = [s for s in slices if s["kind"] == "provinces"]
        assert len(mixed) == 1 and len(prov) == 1, name
        recon[id(prov[0])] = (mixed[0]["units"], mixed[0].get("note", ""))
    print("reconciled 楚/齐/燕 period_03 slices to county-level units", flush=True)

    # --- Three Kingdoms reference shapes ---
    tk = build_three_kingdoms()
    print(f"territories.py: 魏 {tk['魏'].area:.2f}  蜀 {tk['蜀'].area:.2f}  "
          f"吴 {tk['吴'].area:.2f} deg^2", flush=True)
    liaoning = provinces["辽宁省"]

    log = []          # fallback / ambiguity log lines
    missing = []      # unit names found in neither file
    prov_proxy = []   # province polygon used for a counties-kind state
    out_states = []
    n_geom = n_null = n_changes = 0

    def resolve_units(units, note, state_label, kind):
        geoms = []
        for u in units:
            if u in counties:
                ad, g = resolve_county(u, counties[u], note, state_label, log)
                geoms.append(g)
            elif u in provinces:
                if kind == "counties":
                    prov_proxy.append(f"{state_label}: {u} (province polygon in counties-kind state)")
                geoms.append(provinces[u])
            else:
                missing.append(f"{state_label}: {u}")
        if not geoms:
            return None
        return safe_union(geoms)

    for entry in tmap:
        name, start = entry["name"], entry["start"]
        end = ends_q[(name, start)].popleft()
        label = f"{name} {start}-{end}"
        kind = entry["kind"]
        units = entry["units"]
        note_parts = [entry.get("note", "")]
        eff_kind = kind

        if id(entry) in recon:
            old_n = len(units)
            units, src_note = recon[id(entry)]
            resolve_note = src_note + " " + entry.get("note", "")
            eff_kind = "mixed"
            note_parts.append(
                f"【调和】period_03 切片原为 provinces（{old_n} 省），已按任务要求改用 "
                f"period_02 切片的县级 mixed 映射（{len(units)} 个单位）绘制；"
                f"重名县的 adcode 按 period_02 切片的注记解析。")
        else:
            resolve_note = entry.get("note", "")

        geom = None
        changes_out = []
        if kind == "none":
            geom = None
            note_parts.append("【无几何】未定位的甲骨文方国汇总条目，不绘图。")
        elif name == "曹魏" and start == 220:
            geom = clean_geom(tk["魏"])
            note_parts.append(
                "【三国】按 territories.py 的长江/秦岭/长城分界绘制（与试片完全一致）；"
                "territories.py 最后把魏裁到长城以南，故辽东不在基底内，与映射注记一致。")
            for ch in entry.get("changes", []):
                cg = safe_union([geom, liaoning])
                changes_out.append({"year": ch["year"], "geometry": mapping(cg)})
                note_parts.append(
                    f"【变化 {ch['year']}】辽东归入：魏 ∪ 辽宁省全境。")
        elif name == "蜀汉" and start == 221:
            geom = clean_geom(tk["蜀"])
            note_parts.append("【三国】按 territories.py 的秦岭/武陵分界绘制（与试片完全一致）。")
        elif name == "蜀汉（川西）" and start == 221:
            geom = clean_geom(build_shuhan_chuanxi())
            note_parts.append(
                "【淡色版】2026-12-05 用户定：蜀汉郡县制疆域以东经 103.8 度为界，"
                "川西高原（30.87 平方度）无郡县、地图上裸露；此条目为 map-only 淡色版，"
                "仅视觉覆盖、不改蜀汉史实口径；几何 = 四川省 103.8 度以西，"
                "与蜀汉基底精确拼合（无重叠、无缝隙）；X6 light-zone 成员，宿主蜀汉。")
        elif name == "东吴" and start == 229:
            geom = clean_geom(tk["吴"])
            note_parts.append("【三国】按 territories.py 的长江/武陵分界绘制（与试片完全一致）；"
                              "交州南部（今越南北部）在 GeoJSON 覆盖之外，未列入。")
        elif name == "西晋" and start == 265:
            geom = safe_union([tk["魏"], tk["蜀"]])
            note_parts.append(
                "【三国】265 年基底 = territories.py 魏 ∪ 蜀（与试片 265 年的西晋画法一致）；"
                "辽东已属晋（魏的辽宁片在内），高句丽（吉林及辽宁东部）未单列。")
            for ch in entry.get("changes", []):
                cg = safe_union([tk["魏"], tk["蜀"], tk["吴"]])
                changes_out.append({"year": ch["year"], "geometry": mapping(cg)})
                note_parts.append(
                    f"【变化 {ch['year']}】灭吴统一：魏 ∪ 蜀 ∪ 吴（与试片 280 年的西晋画法一致）。")
        else:
            geom = resolve_units(units, resolve_note, label, kind)
            for ch in entry.get("changes", []):
                cg = resolve_units(ch["units"], resolve_note, label + f" change {ch['year']}", kind)
                changes_out.append({"year": ch["year"],
                                    "geometry": mapping(cg) if cg is not None else None})
                # overlap analysis vs base units
                bu, cu = set(units), set(ch["units"])
                if cu == bu:
                    rel = "与基底单位相同（复述）"
                elif cu <= bu:
                    rel = "为基底单位的子集（收缩/复国同域）"
                elif cu.isdisjoint(bu):
                    rel = "与基底单位无交集（疑似新增疆域，须与基底并集才是全境）"
                else:
                    rel = "与基底单位部分重叠"
                note_parts.append(f"【变化 {ch['year']}】{rel}。")

        if geom is not None:
            n_geom += 1
        else:
            n_null += 1
        n_changes += len(changes_out)
        out_states.append({
            "name": name, "start": start, "end": end, "kind": eff_kind,
            "geometry": mapping(geom) if geom is not None else None,
            "changes": changes_out,
            "note": " ".join(note_parts),
        })

    out_states.sort(key=lambda s: (s["start"], s["name"]))

    # --- layered replay: geometries not derivable from tm units ---
    overlay_stats = apply_overlays(
        out_states, None if args.no_overlays else args.overlays)

    # --- key renames: restore the current file's (name,start,end) keys
    # (the engine looks polygons up by merged_states source_key). Runs
    # after overlays (which match by the fresh key); skipped for a
    # fresh tm-only rebuild.
    rename_stats = apply_key_renames(
        out_states, None if args.no_overlays else args.overlays)

    # --- 2026-12-05 user-feedback fix 1 (武陵缝）: union Guizhou east
    # of the Wuling ridge into 东吴's base and 西晋's 280 change.
    # The overlay layers above restore the CURRENT file's geometry for
    # these versions — which carries the 1.60 deg^2 seam (plus the 0.08
    # deg^2 南京南岸 fix for 吴 and the 12-03 audit additions for 西晋
    # @280). Unioning the ridge-east piece ADDS the seam territory
    # without touching any overlay-carried fix (a plain overlay would
    # revert the seam fix; protecting the versions would drop the
    # Nanjing/audit fixes). Runs only on the overlaid rebuild: the
    # fresh tm-only rebuild already contains the piece
    # (build_three_kingdoms), so the union would be a no-op there.
    if not args.no_overlays:
        _gz_east = guizhou_east_of_wuling()
        _patch_targets = [(("东吴", 229, 280), None),
                          (("西晋", 265, 316), 280)]
        _by_key = {(s["name"], s["start"], s["end"]): s for s in out_states}
        for (_nk, _yr) in _patch_targets:
            _st = _by_key.get(_nk)
            if _st is None:
                print(f"  WULING-PATCH: state {_nk} NOT FOUND, skipping",
                      flush=True)
                continue
            if _yr is None:
                _old = shape(_st["geometry"]) if _st["geometry"] else None
                _new = clean_geom(safe_union([_old, _gz_east])
                                  if _old is not None else _gz_east)
                print(f"  WULING-PATCH: {_nk[0]} base "
                      f"{_old.area:.3f} -> {_new.area:.3f} deg^2",
                      flush=True)
                _st["geometry"] = mapping(_new)
                _st["note"] = (_st.get("note", "") +
                               "【武陵缝修复 2026-12-05】并入武陵以东贵州片 "
                               "1.60 平方度（黔东南；原 split_piece 漏掉）"
                               "，覆盖层后并集补丁。").strip()
            else:
                _hit = [c for c in _st["changes"] if c["year"] == _yr]
                if not _hit:
                    print(f"  WULING-PATCH: {_nk[0]} change {_yr} NOT FOUND, "
                          f"skipping", flush=True)
                    continue
                _old = shape(_hit[0]["geometry"]) \
                    if _hit[0]["geometry"] else None
                _new = clean_geom(safe_union([_old, _gz_east])
                                  if _old is not None else _gz_east)
                print(f"  WULING-PATCH: {_nk[0]} @{_yr} "
                      f"{_old.area:.3f} -> {_new.area:.3f} deg^2",
                      flush=True)
                _hit[0]["geometry"] = mapping(_new)
                _st["note"] = (_st.get("note", "") +
                               f"【武陵缝修复 2026-12-05】{_yr} 变化并入武陵以东贵州片 "
                               "1.60 平方度（黔东南；原 split_piece 漏掉）"
                               "，覆盖层后并集补丁。").strip()

    out = {"total": len(out_states), "states": out_states}
    path = args.out
    # recount AFTER overlays (the n_geom/n_null/n_changes above are tm-only)
    n_geom2 = sum(1 for s in out_states if s["geometry"] is not None)
    n_changes2 = sum(len(s["changes"]) for s in out_states)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"wrote {path}: {len(out_states)} states, {n_geom2} with geometry, "
          f"{len(out_states) - n_geom2} null, {n_changes2} change geometries "
          f"(tm-only before overlays: {n_geom} geom / {n_null} null / "
          f"{n_changes} changes)", flush=True)
    print(f"overlay step: applied {overlay_stats['applied']}, "
          f"skipped_protected {overlay_stats['skipped_protected']}, "
          f"unmatched {overlay_stats['unmatched']}, "
          f"fallback {overlay_stats['fallback']}", flush=True)
    print(f"key_rename step: renamed {rename_stats['renamed']}, "
          f"missing {rename_stats['missing']}, "
          f"collision {rename_stats['collision']}", flush=True)
    print(f"missing unit names: {len(missing)}", flush=True)
    for m in missing:
        print("  MISSING:", m)
    print(f"province-proxy uses: {len(prov_proxy)}", flush=True)
    for p in prov_proxy:
        print("  PROXY:", p)
    print(f"duplicate-name resolutions: {len(log)}", flush=True)
    for line in log:
        print("  DUP:", line)

    # --- validation ---
    keys = [(s["name"], s["start"], s["end"]) for s in out_states]
    assert len(set(keys)) == len(out_states), "duplicate (name,start,end) keys!"
    bad = [s for s in out_states
           if s["geometry"] is not None and not shape(s["geometry"]).is_valid]
    empty = [s for s in out_states
             if s["geometry"] is not None and shape(s["geometry"]).is_empty]
    print(f"validation: unique keys OK; invalid geometries: {len(bad)}; "
          f"empty geometries: {len(empty)}", flush=True)
    for s in bad + empty:
        print("  BAD:", s["name"], s["start"], s["end"])

    # Three Kingdoms area comparison vs territories.py
    tk2 = build_three_kingdoms()
    by_key = {(s["name"], s["start"]): s for s in out_states}
    for mname, tkname, yr in [("曹魏", "魏", 220), ("蜀汉", "蜀", 221), ("东吴", "吴", 229)]:
        g = shape(by_key[(mname, yr)]["geometry"])
        ref = tk2[tkname]
        print(f"  {mname} area {g.area:.3f} vs territories.py {tkname} "
              f"{ref.area:.3f}  diff {abs(g.area - ref.area) / ref.area * 100:.4f}%", flush=True)
    xj = shape(by_key[("西晋", 265)]["geometry"])
    ref_xj = safe_union([tk2["魏"], tk2["蜀"]])
    print(f"  西晋 base area {xj.area:.3f} vs 魏∪蜀 {ref_xj.area:.3f}  "
          f"diff {abs(xj.area - ref_xj.area) / ref_xj.area * 100:.4f}%", flush=True)
    xj280 = shape(by_key[("西晋", 265)]["changes"][0]["geometry"])
    ref280 = safe_union([tk2["魏"], tk2["蜀"], tk2["吴"]])
    print(f"  西晋 280 area {xj280.area:.3f} vs 魏∪蜀∪吴 {ref280.area:.3f}  "
          f"diff {abs(xj280.area - ref280.area) / ref280.area * 100:.4f}%", flush=True)
    cw_base = shape(by_key[("曹魏", 220)]["geometry"])
    cw238 = shape(by_key[("曹魏", 220)]["changes"][0]["geometry"])
    print(f"  曹魏 238 change area {cw238.area:.3f} vs base {cw_base.area:.3f} "
          f"(+{cw238.area - cw_base.area:.3f} 辽宁余部）", flush=True)

    # spot checks
    for name, start in [("谭国", -1046), ("代国", 310), ("南越", -204),
                         ("大理", 937), ("太平天国", 1851)]:
        s = by_key.get((name, start))
        if s is None:
            print(f"  SPOT {name}: NOT FOUND", flush=True)
            continue
        g = shape(s["geometry"]) if s["geometry"] else None
        if g is None:
            print(f"  SPOT {name}: NULL geometry", flush=True)
            continue
        b = g.bounds
        print(f"  SPOT {name} {start}-{s['end']}: kind {s['kind']} "
              f"area {g.area:.3f} deg^2  bounds lon {b[0]:.2f}-{b[2]:.2f} "
              f"lat {b[1]:.2f}-{b[3]:.2f}", flush=True)


if __name__ == "__main__":
    main()
