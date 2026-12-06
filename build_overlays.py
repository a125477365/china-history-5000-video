#!/usr/bin/env python3
"""Build dataset/territory_overlays.json (layered replay) + coverage report.

Design (approved 2026-12-05): geometries that cannot be rebuilt from
territory_map.json units alone are replayed from this overlay file by
build_polygons.py::apply_overlays(), in layer order L1 -> L2 -> L3 -> L4.

  L1 audit    : entries from dataset/territory_audit_fixes.json whose
                geometry matches the CURRENT state_polygons.json
                (consistency gate: area diff <= 0.1% AND bounds diff
                <= 0.01 deg). Inconsistent entries are EXCLUDED and
                listed in the coverage report with reasons.
  L2 overlap  : same gate against dataset/territory_overlap_fixes_full.json.
                Qi -1046 -476 base is excluded from L2 (audit right,
                overlap wrong) and only enters via L1.
  L3 bigfix   : current-polygons geometry for diff versions attributed
                to the 2026-12-03 map bigfix batch, per inventory.json
                poly-note marker [map bigfix 2026-12-03] /
                source apply_map_bigfix_20261203.py. (Bigfix scripts
                cannot be re-run on a fresh build, so result geometry
                is authoritative.)
  L4 overrides: current-polygons geometry for every remaining diff
                version (safety net), except protected keys, the
                deleted Ba -800 change, and the Ni merge structure.

Only versions where the fresh tm-only rebuild DIFFERS from the current
polygons file get overlay entries (no-ops are omitted to keep the file
lean). Protected keys are never covered by fix-file geometry:
  scope "all"  (skip in L1-L4): (none at present; reserved)
  scope "L1-L2" (skip in L1/L2/L3; L4 geometry patch allowed):
                Beiwei changes 397/410/436, Liusong changes 423/443/451
                (12-05 tm writeback reproduces only an approximate
                geometry; L4 now carries the exact current-polygons
                geometry -- 2026-12-05 overwrite adjustment),
                Liusong base, Liusong change 469 (fix files hold
                pre-A-group geometry; see task item 5)
  scope "L2"   (skip in L2 only): Qi -1046 -476 base.
L1 geometry patch (2026-12-05 overwrite adjustment): the audit fix-file
geometry for Xijin base and Minguo 1948 differs from the current
polygons geometry by <0.1%; their L1 entries carry the CURRENT
polygons geometry verbatim instead (see L1_CURRENT_GEOM_PATCH).

Matching (ordered, same as build_polygons.apply_overlays): exact
(name,start,end); then unique (name,end) (start drift); then unique
(name,start) (end drift); ambiguous -> skip, never guess.

Reads:
  dataset/state_polygons.json (current, MD5 0fa72180...)
  <fresh> (fresh tm-only rebuild; run build_polygons.py
      --no-overlays --out <fresh> first, AFTER deleting the Ba -800
      change from territory_map.json). NOTE: the fresh file is ~240MB;
      write it to a PROJECT path (e.g. backups/...), NEVER /tmp --
      /tmp is a 512MB tmpfs and truncates the file (~232MB) corrupting
      the JSON (2026-12-05 overwrite round).
  dataset/territory_audit_fixes.json
  dataset/territory_overlap_fixes_full.json
  backups/20261205-rebuild-restore/inventory.json
Writes:
  dataset/territory_overlays.json (layers + key_renames)
  <report-dir>/overlay_coverage_report.md (+ .json)

Key renames (2026-12-05 key fix): the fresh rebuild keys states by
all_states ends, but the engine looks polygons up by merged_states
source_key, which references the CURRENT file's keys. Where a current
state pairs to a fresh state with a different key, the rebuilt file
must carry the CURRENT key -- otherwise the engine silently drops the
state (and a lane state crashes the render with KeyError). The rename
list (fresh key -> current key) is emitted here as "key_renames" and
applied by build_polygons.py AFTER the overlay layers. Exception: a
fresh state that is a MERGE target (two current states collapse into
one fresh state) keeps its fresh key -- e.g. the approved Ni merge
(current -800--476 + -539--335 -> fresh -800--335). A fresh state is
a merge target iff an unpaired current state shares its name and start.
"""
import argparse
import hashlib
import json
import os
from collections import Counter, defaultdict

from shapely.geometry import shape

BASE = os.path.dirname(os.path.abspath(__file__))
CUR_PATH = os.path.join(BASE, "dataset", "state_polygons.json")
# Default fresh path is a PROJECT path (never /tmp -- see docstring).
FRESH_PATH = os.path.join(BASE, "backups", "20261205-layered-replay",
                          "state_polygons_fresh.json")
AUDIT_PATH = os.path.join(BASE, "dataset", "territory_audit_fixes.json")
OVERLAP_PATH = os.path.join(BASE, "dataset", "territory_overlap_fixes_full.json")
INV_PATH = os.path.join(BASE, "backups", "20261205-rebuild-restore", "inventory.json")
OUT_PATH = os.path.join(BASE, "dataset", "territory_overlays.json")
REPORT_DIR = os.path.join(BASE, "backups", "20261205-layered-replay")

AREA_PCT = 0.1      # consistency / diff threshold: area diff %
BOUNDS_DEG = 0.01   # consistency / diff threshold: max bounds diff (deg)
EXACT_EPS = 1e-6    # identical threshold (area % and bounds deg)

# (name, year) -- year None means base geometry. Ends are resolved from
# the current polygons file (unique (name,start) match required).
FULL_PROTECTED = [("北魏", 397), ("北魏", 410), ("北魏", 436),
                  ("刘宋", 423), ("刘宋", 443), ("刘宋", 451)]
# L1 entries whose geometry is replaced with the CURRENT polygons geometry
# (fix-file geometry differs <0.1% from current; 2026-12-05 overwrite
# adjustment). Keys are resolved (name, start, end, year) after matching.
L1_CURRENT_GEOM_PATCH = {("西晋", 265, 316, None),
                         ("中华民国", 1912, 1949, 1948)}
QUASI_PROTECTED = [("刘宋", None), ("刘宋", 469)]
# (name, start, end, year): L2-only exception, L1 allowed.
L2_EXCEPTION = [("齐国", -1046, -476, None)]

BIGFIX_MARKER = "地图大修复批2026-12-03"
BIGFIX_SOURCE = "apply_map_bigfix_20261203.py"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def geom_stats(gdict):
    """(area, bounds) for a GeoJSON geometry dict, or (None, None)."""
    if gdict is None:
        return None, None
    g = shape(gdict)
    if g.is_empty:
        return 0.0, g.bounds
    return g.area, g.bounds


def compare_stats(a1, b1, a2, b2):
    """Compare (area, bounds) pairs. Returns dict with:
    status: identical | micro | diff | null_mismatch
    area_diff_pct, bounds_diff (max abs diff over 4 bounds coords)."""
    if (a1 is None) != (a2 is None):
        return {"status": "null_mismatch", "area_diff_pct": None,
                "bounds_diff": None}
    if a1 is None:
        return {"status": "identical", "area_diff_pct": 0.0, "bounds_diff": 0.0}
    denom = max(abs(a1), 1e-12)
    adpct = abs(a1 - a2) / denom * 100.0
    bd = max(abs(x - y) for x, y in zip(b1, b2)) if b1 and b2 else 0.0
    if adpct <= EXACT_EPS and bd <= EXACT_EPS:
        st = "identical"
    elif adpct <= AREA_PCT and bd <= BOUNDS_DEG:
        st = "micro"
    else:
        st = "diff"
    return {"status": st, "area_diff_pct": adpct, "bounds_diff": bd}


def vkey(name, start, end, year):
    return (name, start, end, year)


def fmt_key(k):
    name, start, end, year = k
    return f"{name} {start}-{end}" + ("" if year is None else f" @{year}")


class VersionIndex:
    """Per-version (base / change-year) geometry stats for one polygons file."""

    def __init__(self, states):
        self.states = states
        self.by_key = {(s["name"], s["start"], s["end"]): s for s in states}
        self.by_ns = defaultdict(list)
        self.by_ne = defaultdict(list)
        for s in states:
            self.by_ns[(s["name"], s["start"])].append(s)
            self.by_ne[(s["name"], s["end"])].append(s)
        # version stats: key -> {"area":..,"bounds":..}
        self.vstats = {}
        for s in states:
            a, b = geom_stats(s["geometry"])
            self.vstats[vkey(s["name"], s["start"], s["end"], None)] = {
                "area": a, "bounds": b}
            for c in s["changes"]:
                a, b = geom_stats(c["geometry"])
                self.vstats[vkey(s["name"], s["start"], s["end"], c["year"])] = {
                    "area": a, "bounds": b}

    def match_state(self, name, start, end):
        """Ordered matcher: exact -> unique (name,end) -> unique (name,start).
        Returns (state, rule) or (None, 'unmatched')."""
        k = (name, start, end)
        if k in self.by_key:
            return self.by_key[k], "exact"
        cands = self.by_ne.get((name, end), [])
        if len(cands) == 1:
            return cands[0], "fallback-end"
        cands = self.by_ns.get((name, start), [])
        if len(cands) == 1:
            return cands[0], "fallback-start"
        return None, "unmatched"

    def version_geom(self, name, start, end, year):
        s = self.by_key.get((name, start, end))
        if s is None:
            return None
        if year is None:
            return s["geometry"]
        for c in s["changes"]:
            if c["year"] == year:
                return c["geometry"]
        return None


def main():
    ap = argparse.ArgumentParser(
        description="Build dataset/territory_overlays.json (layered replay) "
                    "+ key_renames + coverage report")
    ap.add_argument("--current", default=CUR_PATH,
                    help="current state_polygons.json (the file whose keys "
                         "and geometry the overlays reproduce; default: "
                         "dataset/state_polygons.json)")
    ap.add_argument("--fresh", default=FRESH_PATH,
                    help="fresh tm-only rebuild (build_polygons.py "
                         "--no-overlays --out <fresh>); project path, "
                         "never /tmp")
    ap.add_argument("--out", default=OUT_PATH,
                    help="overlay output path (default: "
                         "dataset/territory_overlays.json)")
    ap.add_argument("--report-dir", default=REPORT_DIR,
                    help="coverage report directory")
    args = ap.parse_args()
    cur_path, fresh_path, out_path, report_dir = (
        args.current, args.fresh, args.out, args.report_dir)
    os.makedirs(report_dir, exist_ok=True)
    for p in (cur_path, fresh_path, AUDIT_PATH, OVERLAP_PATH, INV_PATH):
        assert os.path.exists(p), f"missing input: {p}"
    cur_raw = json.load(open(cur_path, encoding="utf-8"))
    fresh_raw = json.load(open(fresh_path, encoding="utf-8"))
    cur = VersionIndex(cur_raw["states"])
    fresh = VersionIndex(fresh_raw["states"])
    print(f"current: {len(cur_raw['states'])} states, "
          f"{len(cur.vstats)} versions", flush=True)
    print(f"fresh:   {len(fresh_raw['states'])} states, "
          f"{len(fresh.vstats)} versions", flush=True)

    # ---------- resolve protected keys ----------
    def resolve_protected(specs, scope, reason):
        out = []
        for name, year in specs:
            cands = []
            for s in cur_raw["states"]:
                if s["name"] != name:
                    continue
                if year is None or any(c["year"] == year for c in s["changes"]):
                    cands.append(s)
            assert len(cands) == 1, (name, year, len(cands))
            s = cands[0]
            out.append({"name": name, "start": s["start"], "end": s["end"],
                        "year": year, "scope": scope, "reason": reason})
        return out

    protected = []
    protected += resolve_protected(
        FULL_PROTECTED, "L1-L2",
        "12-05 tm 写回只生成近似几何（误差 0.16–0.39%）；audit/overlap 均为旧版几何，"
        "禁止用修复文件覆盖；L1–L3 跳过，L4 用当前 polygons 精确几何覆盖"
        "（2026-12-05 覆盖前调整）")
    protected += resolve_protected(
        QUASI_PROTECTED, "L1-L2",
        "fix 文件为 12-04 A 组+补洞前旧版几何，不得用修复文件覆盖；L4 几何补丁允许（任务项 5）")
    for name, start, end, year in L2_EXCEPTION:
        assert (name, start, end) in cur.by_key, ("Qi base not found", name)
        protected.append({"name": name, "start": start, "end": end,
                          "year": year, "scope": "L2",
                          "reason": "audit 对、overlap 错；只进 L1、不进 L2"})
    prot_all = {vkey(p["name"], p["start"], p["end"], p["year"])
                for p in protected if p["scope"] == "all"}
    prot_l1l2 = {vkey(p["name"], p["start"], p["end"], p["year"])
                 for p in protected if p["scope"] in ("all", "L1-L2")}
    prot_l2 = {vkey(p["name"], p["start"], p["end"], p["year"])
               for p in protected if p["scope"] in ("all", "L1-L2", "L2")}
    print(f"protected keys: all={len(prot_all)} L1-L2={len(prot_l1l2)} "
          f"L2={len(prot_l2)}", flush=True)

    # ---------- pair fresh <-> current states (disciplined) ----------
    pair_cur_to_fresh = {}   # current (name,start,end) -> (fresh key, rule)
    pair_fresh_to_cur = {}
    paired_fresh = set()
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in fresh.by_key:
            pair_cur_to_fresh[ck] = (ck, "exact")
            pair_fresh_to_cur[ck] = (ck, "exact")
            paired_fresh.add(ck)
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in pair_cur_to_fresh:
            continue
        cands = [fk for fk in fresh.by_key
                 if fk not in paired_fresh
                 and fk[0] == c["name"] and fk[2] == c["end"]]
        if len(cands) == 1:
            pair_cur_to_fresh[ck] = (cands[0], "fallback-end")
            pair_fresh_to_cur[cands[0]] = (ck, "fallback-end")
            paired_fresh.add(cands[0])
    for c in cur_raw["states"]:
        ck = (c["name"], c["start"], c["end"])
        if ck in pair_cur_to_fresh:
            continue
        cands = [fk for fk in fresh.by_key
                 if fk not in paired_fresh
                 and fk[0] == c["name"] and fk[1] == c["start"]]
        if len(cands) == 1:
            pair_cur_to_fresh[ck] = (cands[0], "fallback-start")
            pair_fresh_to_cur[cands[0]] = (ck, "fallback-start")
            paired_fresh.add(cands[0])
    unpaired_cur = [ck for ck in cur.by_key if ck not in pair_cur_to_fresh]
    unpaired_fresh = [fk for fk in fresh.by_key if fk not in paired_fresh]
    print(f"paired states: {len(pair_cur_to_fresh)}; "
          f"unpaired current: {len(unpaired_cur)}; "
          f"unpaired fresh: {len(unpaired_fresh)}", flush=True)
    for ck in unpaired_cur:
        print(f"  UNPAIRED current state: {ck[0]} {ck[1]}-{ck[2]}")
    for fk in unpaired_fresh:
        print(f"  UNPAIRED fresh state: {fk[0]} {fk[1]}-{fk[2]}")

    # ---------- diff set: fresh vs current, per version ----------
    diff = {}
    for ck, (fk, rule) in pair_cur_to_fresh.items():
        cname, cstart, cend = ck
        fname, fstart, fend = fk
        years = set()
        for k in cur.vstats:
            if k[:3] == ck:
                years.add(k[3])
        for k in fresh.vstats:
            if k[:3] == fk:
                years.add(k[3])
        for y in sorted(years, key=lambda v: (v is not None, v if v is not None else 0)):
            ck_v = vkey(cname, cstart, cend, y)
            fk_v = vkey(fname, fstart, fend, y)
            cs = cur.vstats.get(ck_v, {"area": None, "bounds": None})
            fs = fresh.vstats.get(fk_v, {"area": None, "bounds": None})
            if ck_v not in cur.vstats and fk_v in fresh.vstats:
                cmp_ = {"status": "fresh_only_version", "area_diff_pct": None,
                        "bounds_diff": None}
            elif fk_v not in fresh.vstats and ck_v in cur.vstats:
                cmp_ = {"status": "missing_in_fresh", "area_diff_pct": None,
                        "bounds_diff": None}
            else:
                cmp_ = compare_stats(cs["area"], cs["bounds"],
                                     fs["area"], fs["bounds"])
            diff[ck_v] = dict(cmp_, pair_rule=rule, fresh_key=fk_v,
                              cur_area=cs["area"], fresh_area=fs["area"])
    # unpaired current states: all their versions are missing in fresh
    for ck in unpaired_cur:
        for k in list(cur.vstats):
            if k[:3] == ck:
                diff[k] = {"status": "missing_in_fresh", "area_diff_pct": None,
                           "bounds_diff": None, "pair_rule": "unpaired",
                           "fresh_key": None,
                           "cur_area": cur.vstats[k]["area"],
                           "fresh_area": None}
    n_ident = sum(1 for d in diff.values() if d["status"] == "identical")
    n_micro = sum(1 for d in diff.values() if d["status"] == "micro")
    n_diff = sum(1 for d in diff.values() if d["status"] == "diff")
    n_null = sum(1 for d in diff.values() if d["status"] == "null_mismatch")
    n_miss = sum(1 for d in diff.values() if d["status"] == "missing_in_fresh")
    n_freshonly = sum(1 for d in diff.values()
                      if d["status"] == "fresh_only_version")
    print(f"versions compared: {len(diff)}; identical {n_ident}; micro {n_micro}; "
          f"diff {n_diff}; null_mismatch {n_null}; missing_in_fresh {n_miss}; "
          f"fresh_only_version {n_freshonly}", flush=True)
    print(f"unpaired fresh states (geometry not in current): {unpaired_fresh}",
          flush=True)

    # ---------- key renames: fresh key -> current key ----------
    # The fresh tm-only rebuild keys states by all_states ends, but the
    # engine looks polygons up by merged_states source_key, which
    # references the CURRENT file's keys. Where a current state pairs
    # to a fresh state with a different key, the rebuilt file must carry
    # the CURRENT key, or the engine silently drops the state (and a
    # lane state crashes the render with KeyError: 'NAME_START').
    # Exception: a fresh state that is a MERGE target (two current
    # states collapse into one fresh state) keeps its fresh key -- e.g.
    # the approved Ni merge (current -800--476 + -539--335 ->
    # fresh -800--335). A fresh state is a merge target iff an unpaired
    # current state shares its name and start.
    unpaired_by_name_start = {(u[0], u[1]) for u in unpaired_cur}
    key_renames = []
    for ck, (fk, rule) in sorted(pair_cur_to_fresh.items()):
        if ck == fk:
            continue
        if (fk[0], fk[1]) in unpaired_by_name_start:
            print(f"  KEY-RENAME SKIP (merge target) {fk[0]} {fk[1]}-{fk[2]} "
                  f"<- current {ck[0]} {ck[1]}-{ck[2]} [{rule}]", flush=True)
            continue
        key_renames.append({
            "from": list(fk), "to": list(ck), "rule": rule,
            "reason": "fresh rebuild key (all_states end/start) differs "
                      "from current file key (merged_states source_key); "
                      "restore current key so the engine finds the state"})
        print(f"  KEY-RENAME {fk[0]} {fk[1]}-{fk[2]} -> "
              f"{ck[0]} {ck[1]}-{ck[2]} [{rule}]", flush=True)
    print(f"key renames: {len(key_renames)}", flush=True)

    ctx = {
        "cur": cur, "fresh": fresh, "cur_raw": cur_raw, "fresh_raw": fresh_raw,
        "protected": protected, "prot_all": prot_all, "prot_l1l2": prot_l1l2,
        "prot_l2": prot_l2, "diff": diff,
        "pair_cur_to_fresh": pair_cur_to_fresh,
        "unpaired_cur": unpaired_cur, "unpaired_fresh": unpaired_fresh,
        "key_renames": key_renames,
        "cur_path": cur_path, "fresh_path": fresh_path,
        "out_path": out_path, "report_dir": report_dir,
        "counts": {"identical": n_ident, "micro": n_micro, "diff": n_diff,
                   "null_mismatch": n_null, "missing_in_fresh": n_miss,
                   "fresh_only_version": n_freshonly},
    }
    build_layers(ctx)


def gate_fix_file(path, layer_name, ctx, skip_in_layer):
    """Consistency gate for one fix file.

    For every entry version (base + each change): resolve the current
    polygons version (ordered matcher), compare fix geometry vs current
    geometry. Returns (included, excluded, stats) where included are
    overlay entries for DIFF versions only (identical versions need no
    entry), and excluded lists every non-included version with a reason.
    skip_in_layer: dict version-key -> reason for keys to skip in this layer.
    """
    cur = ctx["cur"]
    diff = ctx["diff"]
    data = json.load(open(path, encoding="utf-8"))
    entries = data["states"]
    included, excluded = [], []
    stats = Counter()
    seen_change_keys = set()
    for e in entries:
        name, start, end = e["name"], e["start"], e["end"]
        versions = [(None, e.get("geometry"))]
        for c in e.get("changes", []):
            if (name, start, end, c["year"]) in seen_change_keys:
                excluded.append({"key": vkey(name, start, end, c["year"]),
                                 "reason": "duplicate change key in fix file",
                                 "layer": layer_name})
                stats["duplicate_change_key"] += 1
                continue
            seen_change_keys.add((name, start, end, c["year"]))
            versions.append((c["year"], c.get("geometry")))
        for year, fgeom in versions:
            key = vkey(name, start, end, year)
            if key in skip_in_layer:
                excluded.append({"key": key,
                                 "reason": skip_in_layer[key],
                                 "layer": layer_name})
                stats["skipped_protected"] += 1
                continue
            state, rule = cur.match_state(name, start, end)
            if state is None:
                excluded.append({"key": key,
                                 "reason": "no current polygons state matches "
                                           "(exact/end/start all ambiguous)",
                                 "layer": layer_name})
                stats["unmatched_state"] += 1
                continue
            ckey = vkey(state["name"], state["start"], state["end"], year)
            cgeom = cur.version_geom(state["name"], state["start"],
                                     state["end"], year)
            if cgeom is None and fgeom is None:
                excluded.append({"key": ckey, "reason": "both null, no-op",
                                 "layer": layer_name})
                stats["both_null"] += 1
                continue
            fa, fb = geom_stats(fgeom)
            ca, cb = geom_stats(cgeom)
            cmp_ = compare_stats(fa, fb, ca, cb)
            if cmp_["status"] in ("identical", "micro"):
                d = diff.get(ckey)
                if d is not None and d["status"] != "identical":
                    # explicit fresh target: the disciplined pairing in main()
                    # already resolved which fresh state this current state
                    # corresponds to (exact -> (name,end) -> (name,start),
                    # each fresh state paired once). Storing it removes all
                    # guessing from apply_overlays (cf. 卫国 -1040 -209:
                    # naive (name,end) fallback would hit the -1046 slice).
                    fk = ctx["pair_cur_to_fresh"].get(
                        (state["name"], state["start"], state["end"]))
                    use_geom = fgeom
                    geom_note = ""
                    if ckey in L1_CURRENT_GEOM_PATCH:
                        # 2026-12-05 overwrite adjustment: fix-file geometry
                        # differs <0.1% from current; carry the CURRENT
                        # polygons geometry verbatim in the L1 entry.
                        use_geom = cgeom
                        geom_note = ("; geometry replaced with current "
                                     "state_polygons.json geometry "
                                     "(2026-12-05 overwrite adjustment; "
                                     "fix-file geometry differs "
                                     f"{cmp_['area_diff_pct']:.4f}%)")
                    included.append({
                        "name": state["name"], "start": state["start"],
                        "end": state["end"], "year": year,
                        "target_start": fk[0][1] if fk else None,
                        "target_end": fk[0][2] if fk else None,
                        "geometry": use_geom,
                        "source": f"{layer_name} "
                                  f"({'audit' if layer_name == 'L1' else 'overlap'} "
                                  f"fixes; gate: area diff "
                                  f"{cmp_['area_diff_pct']:.4f}%, bounds diff "
                                  f"{cmp_['bounds_diff']:.4f} deg vs current)"
                                  f"{geom_note}",
                        "_gate": cmp_, "_match_rule": rule})
                    stats["included"] += 1
                else:
                    stats["consistent_no_entry"] += 1
            else:
                excluded.append({
                    "key": ckey,
                    "reason": f"gate FAIL ({cmp_['status']}): fix area "
                              f"{fa if fa is not None else 'null'} vs current "
                              f"{ca if ca is not None else 'null'}"
                              + (f", area diff {cmp_['area_diff_pct']:.2f}%"
                                 if cmp_["area_diff_pct"] is not None else "")
                              + (f", bounds diff {cmp_['bounds_diff']:.4f} deg"
                                 if cmp_["bounds_diff"] is not None else "")
                              + "; applying would regress to an older geometry",
                    "layer": layer_name,
                    "area_diff_pct": cmp_["area_diff_pct"],
                    "bounds_diff": cmp_["bounds_diff"]})
                stats["gate_fail"] += 1
    return included, excluded, stats


def build_layers(ctx):
    cur = ctx["cur"]
    diff = ctx["diff"]
    inv = json.load(open(INV_PATH, encoding="utf-8"))

    # ---- structural exclusions: versions of unpaired current states ----
    # (no fresh counterpart; any overlay entry for them could fallback-match
    # a WRONG slice -- e.g. Ni -800 -476 must never overwrite the merged
    # Ni -800 -335 slice). Also the deleted Ba -800 change (no diff:
    # neither file has it any more; verified below).
    structural_keys = set()
    for ck in ctx["unpaired_cur"]:
        for k in list(cur.vstats):
            if k[:3] == ck:
                structural_keys.add(k)
    ba_entries = [s for s in ctx["cur_raw"]["states"]
                  if s["name"] == "巴国" and s["start"] == -1046]
    # two slices share (name, start): -1046--476 and -1046--316 (start drift)
    assert len(ba_entries) == 2, [ (s["start"], s["end"]) for s in ba_entries ]
    assert not any(c["year"] == -800
                   for s in ba_entries for c in s["changes"]), \
        "current polygons still has Ba -800 change?!"
    print(f"structural exclusions (unpaired current states): "
          f"{len(structural_keys)} versions from {ctx['unpaired_cur']}",
          flush=True)
    print("Ba -800: verified absent from current polygons "
          "(and from fresh after tm deletion) -- no diff, no overlay entry",
          flush=True)

    # ---- protected skip maps per layer ----
    skip_l1 = {k: "protected (scope all / L1-L2)" for k in ctx["prot_l1l2"]}
    skip_l2 = {k: "protected (scope all / L1-L2)" for k in ctx["prot_l1l2"]}
    for k in ctx["prot_l2"]:
        skip_l2[k] = "protected (scope L2: Qi -1046 -476 base, audit only)"
    for k in structural_keys:
        skip_l1[k] = "structural: unpaired current state (no fresh counterpart)"
        skip_l2[k] = "structural: unpaired current state (no fresh counterpart)"

    l1_entries, l1_excl, l1_stats = gate_fix_file(
        AUDIT_PATH, "L1", ctx, skip_l1)
    l2_entries, l2_excl, l2_stats = gate_fix_file(
        OVERLAP_PATH, "L2", ctx, skip_l2)
    print(f"L1 audit: included {len(l1_entries)} entries; "
          f"excluded {len(l1_excl)}; stats {dict(l1_stats)}", flush=True)
    print(f"L2 overlap: included {len(l2_entries)} entries; "
          f"excluded {len(l2_excl)}; stats {dict(l2_stats)}", flush=True)

    covered = {}   # diff version key -> (layer, entry)
    for layer_name, entries in (("L1", l1_entries), ("L2", l2_entries)):
        for en in entries:
            k = vkey(en["name"], en["start"], en["end"], en["year"])
            if k not in covered:
                covered[k] = (layer_name, en)

    # ---- L3: bigfix attribution via inventory markers ----
    inv_manual = {}
    for it in inv.get("manual_versions", []):
        inv_manual[vkey(it["name"], it["start"], it["end"],
                        it["version_year"])] = it
    inv_base = {}
    for it in inv.get("base_suspects", []):
        inv_base[vkey(it["name"], it["start"], it["end"], None)] = it

    def is_bigfix(item):
        if item is None:
            return False
        markers = item.get("markers", []) or []
        src = item.get("source", "") or ""
        return BIGFIX_MARKER in markers or BIGFIX_SOURCE in src

    l3_entries = []
    l3_keys = set()
    for k, d in diff.items():
        if d["status"] == "identical":
            continue
        if k in covered or k in ctx["prot_all"] or k in ctx["prot_l1l2"] \
                or k in structural_keys:
            continue
        item = inv_manual.get(k) or inv_base.get(k)
        if is_bigfix(item):
            geom = cur.version_geom(k[0], k[1], k[2], k[3])
            assert geom is not None, f"L3 geometry missing for {k}"
            fk = d.get("fresh_key")
            l3_entries.append({
                "name": k[0], "start": k[1], "end": k[2], "year": k[3],
                "target_start": fk[1] if fk else None,
                "target_end": fk[2] if fk else None,
                "geometry": geom,
                "source": "L3 bigfix 2026-12-03 (inventory marker; "
                          "geometry = current state_polygons.json)"})
            l3_keys.add(k)
            covered[k] = ("L3", l3_entries[-1])
    print(f"L3 bigfix: {len(l3_entries)} entries", flush=True)

    # ---- L4: safety net -- every remaining diff version ----
    l4_entries = []
    l4_keys = set()
    l4_reasons = {}
    for k, d in sorted(diff.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][3] is not None, kv[0][3] if kv[0][3] is not None else 0)):
        if d["status"] == "identical":
            continue
        if k in covered or k in ctx["prot_all"] or k in structural_keys:
            continue
        if d["status"] == "fresh_only_version":
            # rebuild would ADD a version current lacks; overlays cannot
            # delete -- report, do not cover.
            l4_reasons[k] = "fresh_only_version (cannot delete via overlay)"
            continue
        geom = cur.version_geom(k[0], k[1], k[2], k[3])
        if geom is None and d["status"] != "null_mismatch":
            l4_reasons[k] = "current geometry is null (nothing to patch)"
            continue
        item = inv_manual.get(k) or inv_base.get(k)
        if item is not None:
            src_note = f"inventory: {str(item.get('source', ''))[:80]}"
        else:
            src_note = "无 inventory 归属记录"
        fk = d.get("fresh_key")
        l4_entries.append({
            "name": k[0], "start": k[1], "end": k[2], "year": k[3],
            "target_start": fk[1] if fk else None,
            "target_end": fk[2] if fk else None,
            "geometry": geom,
            "source": f"L4 override (geometry = current "
                      f"state_polygons.json; {src_note})"})
        l4_keys.add(k)
        covered[k] = ("L4", l4_entries[-1])
    print(f"L4 overrides: {len(l4_entries)} entries", flush=True)

    # ---- residuals: diff versions covered by NO layer ----
    residuals = []
    for k, d in sorted(diff.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][3] is not None, kv[0][3] if kv[0][3] is not None else 0)):
        if d["status"] == "identical" or k in covered:
            continue
        if k in structural_keys:
            why = "structural (unpaired current state; e.g. Ni merge)"
        elif k in ctx["prot_all"]:
            why = ("protected (tm writeback reproduces geometry; "
                   "expected micro residual if writeback is approximate)")
        elif d["status"] == "fresh_only_version":
            why = "fresh-only version (overlay cannot delete)"
        else:
            why = "UNEXPLAINED -- L4 should have covered this"
        residuals.append({"key": k, "status": d["status"], "why": why,
                          "area_diff_pct": d["area_diff_pct"],
                          "bounds_diff": d["bounds_diff"],
                          "cur_area": d["cur_area"],
                          "fresh_area": d["fresh_area"]})
    unexplained = [r for r in residuals if "UNEXPLAINED" in r["why"]]
    print(f"residuals (diff versions, no layer): {len(residuals)}; "
          f"unexplained: {len(unexplained)}", flush=True)
    for r in residuals:
        print(f"  RESIDUAL {fmt_key(r['key'])}: {r['status']} "
              f"area_diff={r['area_diff_pct']} bounds_diff={r['bounds_diff']} "
              f"-- {r['why']}", flush=True)

    # ---- inventory reconciliation ----
    inv_total = (len(inv.get("manual_versions", []))
                 + len(inv.get("base_suspects", []))
                 + len(inv.get("base_one_null", []))
                 + len(inv.get("shared_year_change_suspects", []))
                 + len(inv.get("tm_only_versions", [])))
    inv_diff_keys = set()
    for coll in ("manual_versions", "base_suspects",
                 "shared_year_change_suspects"):
        for it in inv.get(coll, []):
            y = it.get("version_year")
            inv_diff_keys.add(vkey(it["name"], it["start"], it["end"], y))
    inv_in_diff = {k for k in inv_diff_keys
                   if k in diff and diff[k]["status"] != "identical"}
    inv_not_in_diff = {k for k in inv_diff_keys
                       if k not in diff or diff[k]["status"] == "identical"}
    print(f"inventory items total: {inv_total} "
          f"(manual {len(inv.get('manual_versions', []))} + base "
          f"{len(inv.get('base_suspects', []))} + base_one_null "
          f"{len(inv.get('base_one_null', []))} + shared_year "
          f"{len(inv.get('shared_year_change_suspects', []))} + tm_only "
          f"{len(inv.get('tm_only_versions', []))})", flush=True)
    print(f"inventory keys overlapping actual diff set: {len(inv_in_diff)}; "
          f"inventory keys NOT in actual diff set: {len(inv_not_in_diff)}",
          flush=True)

    # ---- coverage stats per layer ----
    per_layer_cover = Counter(layer for layer, _ in covered.values())
    n_diff_versions = sum(1 for d in diff.values()
                          if d["status"] != "identical")
    print(f"diff versions total: {n_diff_versions}; covered: {len(covered)} "
          f"({dict(per_layer_cover)}); residuals: {len(residuals)}",
          flush=True)

    # ---- write territory_overlays.json ----
    overlays = {
        "meta": {
            "generated_by": "build_overlays.py",
            "date": "2026-12-05",
            "purpose": "分层回放：build_polygons.py 生成后按 L1->L2->L3->L4 "
                       "应用，复现当前 state_polygons.json 的手工几何。",
            "thresholds": {"area_pct": AREA_PCT, "bounds_deg": BOUNDS_DEG,
                           "exact_eps": EXACT_EPS},
            "sources_md5": {
                "state_polygons.json (current)": md5(ctx["cur_path"]),
                "state_polygons_fresh.json": md5(ctx["fresh_path"]),
                "territory_audit_fixes.json": md5(AUDIT_PATH),
                "territory_overlap_fixes_full.json": md5(OVERLAP_PATH),
                "inventory.json": md5(INV_PATH),
            },
            "layer_order": ["L1", "L2", "L3", "L4"],
            "matching": "exact (name,start,end) -> unique (name,end) "
                        "-> unique (name,start); ambiguous skipped",
            "counts": {
                "versions_compared": len(diff),
                "identical": ctx["counts"]["identical"],
                "micro": ctx["counts"]["micro"],
                "diff": ctx["counts"]["diff"],
                "null_mismatch": ctx["counts"]["null_mismatch"],
                "missing_in_fresh": ctx["counts"]["missing_in_fresh"],
                "fresh_only_version": ctx["counts"]["fresh_only_version"],
                "diff_versions_total": n_diff_versions,
                "covered_by_layer": dict(per_layer_cover),
                "residuals": len(residuals),
            },
        },
        "protected_keys": ctx["protected"],
        "key_renames": ctx["key_renames"],
        "layers": [
            {"layer": "L1",
             "source": "dataset/territory_audit_fixes.json "
                       "(consistency gate passed vs current polygons)",
             "entries": [{k2: en[k2] for k2 in
                          ("name", "start", "end", "year", "target_start",
                           "target_end", "geometry", "source")}
                         for en in l1_entries]},
            {"layer": "L2",
             "source": "dataset/territory_overlap_fixes_full.json "
                       "(consistency gate passed vs current polygons)",
             "entries": [{k2: en[k2] for k2 in
                          ("name", "start", "end", "year", "target_start",
                           "target_end", "geometry", "source")}
                         for en in l2_entries]},
            {"layer": "L3",
             "source": "current state_polygons.json; attribution via "
                       "inventory.json marker [map bigfix 2026-12-03]",
             "entries": l3_entries},
            {"layer": "L4",
             "source": "current state_polygons.json (geometry patch / "
                       "safety net)",
             "entries": l4_entries},
        ],
    }
    with open(ctx["out_path"], "w", encoding="utf-8") as f:
        json.dump(overlays, f, ensure_ascii=False)
    print(f"wrote {ctx['out_path']}: L1 {len(l1_entries)} + L2 {len(l2_entries)} "
          f"+ L3 {len(l3_entries)} + L4 {len(l4_entries)} entries; "
          f"key_renames {len(ctx['key_renames'])}; "
          f"md5 {md5(ctx['out_path'])}", flush=True)

    # ---- coverage report ----
    report = {
        "diff_counts": ctx["counts"],
        "diff_versions_total": n_diff_versions,
        "covered_by_layer": dict(per_layer_cover),
        "residuals": [{**r, "key": fmt_key(r["key"])} for r in residuals],
        "unexplained_residuals": [fmt_key(r["key"]) for r in unexplained],
        "unpaired_current_states": [f"{c[0]} {c[1]}-{c[2]}"
                                    for c in ctx["unpaired_cur"]],
        "unpaired_fresh_states": [f"{c[0]} {c[1]}-{c[2]}"
                                  for c in ctx["unpaired_fresh"]],
        "l1_stats": dict(l1_stats),
        "l2_stats": dict(l2_stats),
        "l1_excluded": [{**e, "key": fmt_key(e["key"])} for e in l1_excl],
        "l2_excluded": [{**e, "key": fmt_key(e["key"])} for e in l2_excl],
        "covered_keys": {fmt_key(k): v[0] for k, v in sorted(covered.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][3] is not None, kv[0][3] if kv[0][3] is not None else 0))},
        "inventory_total": inv_total,
        "inventory_in_diff": len(inv_in_diff),
        "inventory_not_in_diff": sorted(fmt_key(k) for k in inv_not_in_diff),
        "end_drift_inventory": inv.get("end_drift", []),
        "start_drift_inventory": inv.get("start_drift_pairs", []),
    }
    with open(os.path.join(ctx["report_dir"], "overlay_coverage_report.json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    write_report_md(report, ctx, l1_entries, l2_entries, l3_entries,
                    l4_entries)
    print("coverage report written", flush=True)


def write_report_md(report, ctx, l1_entries, l2_entries, l3_entries,
                    l4_entries):
    lines = []
    A = lines.append
    A("# 覆盖层覆盖报告（分层回放 · build_overlays.py）\n")
    A("日期：2026-12-05。输入：当前 `dataset/state_polygons.json`（MD5 "
      "`0fa72180…`）与 tm-only 新鲜重建 `/tmp/state_polygons_fresh.json` "
      "（已删巴国 -800 变化）逐 version 比对；阈值：一致 ≤1e-6，"
      "微小差异 ≤0.1% 面积且 ≤0.01° bounds，差异 >0.1% 或 >0.01°。\n")
    c = ctx["counts"]
    A("## 1. 新鲜重建 vs 当前文件（逐 version）\n")
    A(f"- 比对 version 总数：{c['identical'] + c['micro'] + c['diff'] + c['null_mismatch'] + c['missing_in_fresh'] + c['fresh_only_version']}")
    A(f"- 完全一致：{c['identical']}；微小差异：{c['micro']}；差异：{c['diff']}；"
      f"null 不匹配：{c['null_mismatch']}；当前有、新鲜缺失：{c['missing_in_fresh']}；"
      f"新鲜独有：{c['fresh_only_version']}")
    A(f"- 需覆盖的差异 version 总数：{report['diff_versions_total']}；"
      f"已覆盖：{sum(report['covered_by_layer'].values())} "
      f"（{report['covered_by_layer']}）；残留：{len(report['residuals'])}")
    A(f"- 未配对的当前 state：{report['unpaired_current_states'] or '无'}；"
      f"未配对的新鲜 state：{report['unpaired_fresh_states'] or '无'}\n")
    A("## 2. 各层覆盖\n")
    for lname, entries in (("L1 audit", l1_entries), ("L2 overlap", l2_entries),
                           ("L3 bigfix", l3_entries), ("L4 overrides", l4_entries)):
        A(f"### {lname}：{len(entries)} 条\n")
        for en in entries:
            y = "" if en["year"] is None else f" @{en['year']}"
            A(f"- {en['name']} {en['start']}-{en['end']}{y}")
    A("\n## 3. 受保护键（不进 L1–L3；scope=all 的也不进 L4）\n")
    for p in ctx["protected"]:
        y = "" if p["year"] is None else f" @{p['year']}"
        A(f"- {p['name']} {p['start']}-{p['end']}{y}（scope={p['scope']}）：{p['reason']}")
    A("\n## 4. L1/L2 门控排除清单\n")
    A(f"L1 门控统计：{report['l1_stats']}；L2 门控统计：{report['l2_stats']}\n")
    for tag, excl in (("L1", report["l1_excluded"]),
                      ("L2", report["l2_excluded"])):
        A(f"### {tag} 排除（{len(excl)} 条）\n")
        for e in excl:
            A(f"- {e['key']}：{e['reason']}")
    A("\n## 5. 残留差异 version（无任何层覆盖）\n")
    if not report["residuals"]:
        A("无。\n")
    for r in report["residuals"]:
        A(f"- {r['key']}：{r['status']}，面积差 {r['area_diff_pct']}%，"
          f"bounds 差 {r['bounds_diff']}°，当前面积 {r['cur_area']}，"
          f"新鲜面积 {r['fresh_area']}——{r['why']}")
    A("\n## 6. 与上一轮盘点（546 项）的对账\n")
    A(f"- inventory.json 实际条目：manual 319 + base 可疑 162 + "
      f"base_one_null 15 + 共有年份 57 + tm_only 1 = {report['inventory_total']} 项"
      f"（任务书所引 546 = 314+177+54+1，与文件实际数有出入，见下）")
    A(f"- 其中与本次实际差异集重合的键：{report['inventory_in_diff']}；"
      f"inventory 有、实际差异集无的键：{len(report['inventory_not_in_diff'])}")
    for k in report["inventory_not_in_diff"]:
        A(f"  - {k}")
    A("- 出入原因：① inventory 是 12-05 07:23 盘点（tm 490 条、郳国未合并、"
      "巴国 -800 未删）；本次新鲜重建用的是合并后 tm（489 条、已删 -800），"
      "故郳国 -539 切片、巴国 -800 等键的状态已变；② base_one_null 15 项"
      "是配对假象（起年漂移），按 (name,end) 配对后大多不是差异；"
      "③ 任务书 546 的分项数（314/54）与 inventory 文件实际数（319/57）"
      "相差 5+3，原因待查——本次以实际重建比对为准。\n")
    A("## 7. 对齐漂移（inventory 记录，供重建比对参考）\n")
    A("end 漂移（重建取 all_states 的 end，与当前 polygons 不同，预期差异）：")
    for d in report["end_drift_inventory"]:
        A(f"- {d['name']} {d['start']}：all_states end {d['tm_end_via_all_states']}，"
          f"polygons end {d['poly_end']}")
    A("start 漂移（按 (name,end) 配对）：")
    for d in report["start_drift_inventory"]:
        A(f"- {d['name']}：tm start {d['tm_start']}，polygons key {d['polygons_key']}")
    A("\n## 8. 键恢复（key_renames；2026-12-05 键修复）\n")
    A("重建取 all_states 的起讫年作键，引擎按 merged_states source_key 查 polygons；"
      "键不一致的国家会被引擎静默跳过、lane 国家直接 KeyError 崩溃。"
      "以下重命名在 build_polygons.py 覆盖层应用后执行，把重建键改回当前文件键。\n")
    for r in ctx["key_renames"]:
        A(f"- {r['from'][0]} {r['from'][1]}-{r['from'][2]} -> "
          f"{r['to'][0]} {r['to'][1]}-{r['to'][2]} [{r['rule']}]")
    A("合并目标不改名（重建键即批准的合并键）：")
    unpaired_by_name_start = {(u[0], u[1]) for u in ctx["unpaired_cur"]}
    for ck, (fk, rule) in sorted(ctx["pair_cur_to_fresh"].items()):
        if ck != fk and (fk[0], fk[1]) in unpaired_by_name_start:
            A(f"- {fk[0]} {fk[1]}-{fk[2]}（保留重建键；当前 {ck[0]} {ck[1]}-{ck[2]} 已并入）")
    with open(os.path.join(ctx["report_dir"], "overlay_coverage_report.md"),
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
