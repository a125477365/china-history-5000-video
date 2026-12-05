#!/usr/bin/env python3
"""Residual sweep for the map-and-timeline history video (read-only audit).

Checks the CURRENT data for the five residual failure modes (generic:
no state name, year, or value from any single incident is baked in):

  1. Label-span / lifetime agreement: every control span in
     full_video_v1_config.json must equal the corresponding state's
     lifetime from merged_states.json under the half-open rule
     [start, end+1).  Checked twice: (1a) per region key, the control
     spans must equal the geometry-version spans rebuilt from the
     polygon data; (1b) per state, the union of its control spans
     must equal the union of its lifetime intervals.
  2. Post-fall residual geometry:
     (2a) a polygon entry holding a change record dated after its own
          end year (a geometry that claims to apply after the state
          fell), or a polygon entry no state references at all;
     (2b) handover gap: a state's geometry in its fall year, minus
          the union of every OTHER state alive the year after, must
          be empty -- otherwise territory is orphaned when the state
          falls and no successor holds it.
  3. Post-fall residual label: a control span that runs past its
     state's fall year + 1 (the label stays on screen after the
     state is gone -- geometry cover cannot remove a label, only the
     control span can), or starts before its state's founding year.
     (3b, same failure on the timeline: a band interval running past
     the state's fall year + 1.)
  4. Bare land: a county no alive state covers in a given year,
     while at least half of the counties bordering it ARE covered --
     an interior hole, not frontier.  Frontier (neighbours also
     uncovered) is by design and is not reported.
  5. Label / fill misalignment: a state's label anchor (pole of
     inaccessibility of its largest component, same definition the
     renderer uses) must lie inside its own geometry that year, and
     must not be covered by a state drawn later (the rendered fill
     that would sit on top of the label's anchor).

Memory note: state_polygons.json is ~200 MB. Loading it whole with
json.load() exhausts this VM, so it is parsed entry-by-entry with a
streaming splitter and each entry is converted to shapely and then
discarded.  Only the cleaned per-version geometries are kept.

Usage:
    python3 check_residual_sweep.py [--mode sampled|full]
                                     [--only 1,2,3,4,5]
                                     [--report SWEEP_RESIDUAL_REPORT.md]
                                     [--findings sweep_residual_findings.json]
  sampled: evaluate checks 4-5 at segment-start years only (73 years).
  full:    evaluate at every distinct control-boundary year (coverage is
           constant between consecutive boundary years, so this is
           exactly equivalent to evaluating every year in the range).
  Checks 1-3 are always exhaustive (they do not depend on the mode).

Inputs are read-only.  Outputs are the report and the findings JSON.
"""

import argparse
import bisect
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
MERGED = os.path.join(BASE, "merged_states.json")
CONFIG = os.path.join(BASE, "full_video_v1_config.json")
POLYGONS = os.path.join(BASE, "dataset", "state_polygons.json")
COUNTIES = os.path.join(BASE, "china_counties_all.json")
TERRITORIES_PY = os.path.join(BASE, "territories.py")

# --- thresholds (method constants, not data values) -------------------
# A residual smaller than the engine's small-fragment floor is a
# simplification sliver, not a territory error.
AREA_EPS = 0.5            # square degrees
# A county counts as covered if at least this fraction of its area
# lies inside some alive state's geometry.
COUNTY_COVER_FRAC = 0.10
# A bare county counts as an interior hole if at least this fraction
# of its bordering counties are covered that year.
NEIGHBOUR_MAJORITY = 0.5
# A shared border shorter than this is a point touch, not adjacency.
BORDER_EPS = 1e-6

YEAR0_DEFAULT, YEAR1_DEFAULT = -2600, 1912


# ----------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------
def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def merge_spans(spans):
    """Merge a list of [s, e) half-open spans into a sorted union."""
    out = []
    for s, e in sorted(spans):
        if e <= s:
            continue
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def spans_union(spans):
    return merge_spans(spans)


def spans_equal(a, b):
    return merge_spans(a) == merge_spans(b)


def year_in_spans(spans, y):
    """Binary-search membership of year y in sorted merged [s, e) spans."""
    i = bisect.bisect_right([s for s, _ in spans], y) - 1
    return i >= 0 and spans[i][0] <= y < spans[i][1]


def fmt_year(y):
    return f"前{y * -1}年" if y < 0 else f"{y}年"


# ----------------------------------------------------------------------
# streaming JSON: yield one top-level element of the "states" array
# ----------------------------------------------------------------------
def stream_polygon_entries(path):
    """Yield parsed state entries from state_polygons.json one at a time.

    The file is {"total": N, "states": [ {...}, ... ]}.  Entries are
    decoded one at a time with the C JSON decoder over a sliding
    buffer, so only one entry's Python objects exist at a time.
    (A pure-Python brace scanner is far too slow at ~200 MB, and
    json.load() of the whole file exhausts this VM.)
    """
    dec = json.JSONDecoder()
    with open(path, encoding="utf-8") as f:
        buf = ""
        eof = False

        def fill():
            nonlocal buf, eof
            if eof:
                return False
            chunk = f.read(1 << 23)
            if not chunk:
                eof = True
                return False
            buf += chunk
            return True

        # consume up to the opening '[' of the "states" array
        while True:
            m = re.search(r'"states"\s*:\s*\[', buf)
            if m:
                buf = buf[m.end():]
                break
            if not fill():
                raise ValueError("states array not found")
        while True:
            # skip whitespace / commas between elements
            while True:
                buf = buf.lstrip(" \t\r\n,")
                if buf.startswith("]"):
                    return
                if buf.startswith("{"):
                    break
                if not fill():
                    return
            while True:
                try:
                    obj, end = dec.raw_decode(buf)
                    break
                except json.JSONDecodeError:
                    if not fill():
                        raise ValueError("truncated polygon entry")
            yield obj
            buf = buf[end:]
            if len(buf) > (1 << 23):
                buf = buf.lstrip(" \t\r\n,")



# ----------------------------------------------------------------------
# engine rules, read from territories.py (never hardcoded here)
# ----------------------------------------------------------------------
def read_engine_rules():
    src = open(TERRITORIES_PY, encoding="utf-8").read()
    m = re.search(r"FULL_YEAR0\s*=\s*(-?\d+)", src)
    y0 = int(m.group(1)) if m else YEAR0_DEFAULT
    m = re.search(r"FULL_YEAR1\s*=\s*(-?\d+)", src)
    y1 = int(m.group(1)) if m else YEAR1_DEFAULT
    m = re.search(r"CONTROL_END_OVERRIDES\s*=\s*\{([^}]*)\}", src)
    overrides = {}
    if m:
        for k, v in re.findall(r'"([^"]+)"\s*:\s*(\d+)', m.group(1)):
            overrides[k] = int(v)
    m = re.search(r"FULL_EXCLUDED_KEYS\s*=\s*\{([^}]*)\}", src)
    excluded = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    return y0, y1, overrides, excluded


# ----------------------------------------------------------------------
# geometry helpers (mirroring territories.py clean() and the engine's
# label-centre definition in timeline_engine._label_centre)
# ----------------------------------------------------------------------
def clean_geom(geom):
    from shapely import make_valid
    from shapely.ops import unary_union
    if geom is None or geom.is_empty:
        return None
    try:
        g = make_valid(geom)
    except Exception:
        g = geom
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon")
                 and not p.is_empty]
        if not parts:
            return None
        return unary_union(parts)
    return g if g.geom_type in ("Polygon", "MultiPolygon") else None


def label_centre(union):
    """Pole of inaccessibility of the largest component, by the same
    grid search the renderer uses.  Returns (lon, lat, radius_deg)."""
    from shapely.geometry import Point as _Pt
    if union is None or getattr(union, "is_empty", True):
        return 0.0, 0.0, 0.0
    try:
        geoms = (list(union.geoms)
                 if union.geom_type == "MultiPolygon" else [union])
    except Exception:
        return 0.0, 0.0, 0.0
    geoms = [g for g in geoms
             if g is not None and not g.is_empty
             and getattr(g, "area", 0) > 0
             and getattr(g, "boundary", None) is not None]
    if not geoms:
        try:
            c = union.centroid
            return float(c.x), float(c.y), 0.0
        except Exception:
            return 0.0, 0.0, 0.0
    poly = max(geoms, key=lambda p: p.area)
    minx, miny, maxx, maxy = poly.bounds
    pt = poly.representative_point()
    cx, cy, best_r = pt.x, pt.y, 0.0
    cell = max(maxx - minx, maxy - miny) / 10.0 or 0.1
    for _ in range(2):
        for i in range(-5, 6):
            for j in range(-5, 6):
                p = _Pt(cx + i * cell, cy + j * cell)
                if not poly.covers(p):
                    continue
                r = poly.boundary.distance(p)
                if r > best_r:
                    best_r, cx, cy = r, p.x, p.y
        cell /= 4.0
    return cx, cy, best_r



def safe_intersection_area(a, b):
    """Intersection area of two geometries, robust to invalid input.

    Returns (area_or_None, skipped_flag).  On a GEOS topology error
    the inputs are re-validated and retried; if it still fails the
    pair is reported as skipped (never silently treated as empty or
    as covered) so the report can list it.
    """
    from shapely import make_valid
    try:
        return a.intersection(b).area, False
    except Exception:
        pass
    try:
        av = make_valid(a)
        bv = make_valid(b)
        return av.intersection(bv).area, False
    except Exception:
        pass
    try:
        return a.buffer(0).intersection(b.buffer(0)).area, False
    except Exception:
        return None, True


def safe_difference(a, b):
    """a - b, robust to invalid input.  Returns None on failure."""
    from shapely import make_valid
    try:
        return a.difference(b)
    except Exception:
        pass
    try:
        return make_valid(a).difference(make_valid(b))
    except Exception:
        pass
    try:
        return a.buffer(0).difference(b.buffer(0))
    except Exception:
        return None


# ----------------------------------------------------------------------
# phase A: small files (merged states, config)
# ----------------------------------------------------------------------
def load_small_inputs():
    with open(MERGED, encoding="utf-8") as f:
        merged = json.load(f)
    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    return merged, cfg


# ----------------------------------------------------------------------
# phase B: stream state_polygons.json, build per-version regions
# ----------------------------------------------------------------------
def build_regions(merged, year0, year1, excluded=frozenset()):
    """Mirror territories._full_video_data()'s version construction,
    but streaming and memory-light.

    Returns (regions, poly_stats, check2a):
      regions: {region_key: {"merged_key", "name", "geom", "spans"}}
      poly_stats: counts from the polygon file
      check2a: findings (change after end year / orphan entries)
    """
    from shapely.geometry import shape

    clip_end = year1 + 1
    # use-specs per merged state, and the set of polygon keys needed
    uses = {}          # merged_key -> [use-spec, ...]
    needed = set()     # (name, start, end)
    for st in merged["states"]:
        if not st.get("in_video_range"):
            continue
        if st["merged_key"] in excluded:
            continue
        specs = st.get("polygons", {}).get("use", [])
        if specs:
            uses[st["merged_key"]] = specs
            for u in specs:
                needed.add(tuple(u["source_key"]))
    log(f"polygon entries needed by merged states: {len(needed)}")

    # collect raw polygon data for needed entries only (base + changes
    # as shapely, then the entry dict is dropped)
    polys = {}         # (name, start, end) -> (base_geom, {year: geom})
    referenced = set()
    check2a = []
    n_entries = 0
    t0 = time.time()
    for e in stream_polygon_entries(POLYGONS):
        n_entries += 1
        key = (e.get("name"), e.get("start"), e.get("end"))
        start, end = e.get("start"), e.get("end")
        changes = e.get("changes") or []
        # 2a: change records dated after the entry's own end year
        for c in changes:
            cy = c.get("year")
            if cy is not None and end is not None and cy > end:
                area = None
                if c.get("geometry"):
                    try:
                        area = round(shape(c["geometry"]).area, 4)
                    except Exception:
                        area = None
                check2a.append({
                    "kind": "change_after_end",
                    "name": e.get("name"), "start": start, "end": end,
                    "change_year": cy, "change_area_sqdeg": area,
                })
        if key not in needed:
            continue
        referenced.add(key)
        base = None
        if e.get("geometry"):
            try:
                base = shape(e["geometry"])
            except Exception as ex:
                log(f"WARN shape() failed for base {key}: {ex}")
        ch = {}
        for c in changes:
            if c.get("geometry"):
                try:
                    ch[c["year"]] = shape(c["geometry"])
                except Exception as ex:
                    log(f"WARN shape() failed for change {key}@{c['year']}: {ex}")
        polys[key] = (base, ch)
        if n_entries % 100 == 0:
            log(f"  streamed {n_entries} polygon entries "
                f"({time.time() - t0:.0f}s)")
    log(f"streamed {n_entries} polygon entries in {time.time() - t0:.1f}s; "
        f"kept {len(polys)} needed")
    # 2a: polygon entries no merged state references (geometry that
    # exists in the data but is never drawn)
    orphan_keys = sorted(k for k in needed if k not in referenced)
    for key in orphan_keys:
        check2a.append({
            "kind": "no_polygon_entry",
            "name": key[0], "start": key[1], "end": key[2],
            "change_year": None, "change_area_sqdeg": None,
        })
    poly_stats = {"total_entries": n_entries, "needed": len(needed),
                  "loaded": len(polys), "missing": len(orphan_keys)}

    # version construction (territories.py rules).  Versions are
    # accumulated per (merged_key, geom_key) ACROSS use-specs: two
    # slices sharing one source geometry share one region key, whose
    # spans are the union of both slices' spans.
    regions = {}
    key_collisions = []
    n_noop = 0
    name_of = {s["merged_key"]: s["name"] for s in merged["states"]}
    acc = {}  # (mkey, gkey) -> {"geom": g, "spans": [...], "first": s0}
    for st in merged["states"]:
        mkey = st["merged_key"]
        if mkey not in uses:
            continue
        for use in uses[mkey]:
            src = tuple(use["source_key"])
            if src not in polys:
                continue
            base, changes = polys[src]
            ch_by_year = dict(changes)
            ignored = set(use.get("changes_ignored", []))
            used = list(use.get("changes_used", []))
            a0, a1 = use["applies_to"]
            s0 = max(a0, year0)
            e0 = min(a1 + 1, clip_end)
            if s0 >= e0:
                continue
            gov_year, gov_geom = None, base
            for y in sorted(ch_by_year):
                if y <= s0 and y not in ignored:
                    gov_year, gov_geom = y, ch_by_year[y]
            if gov_geom is None:
                continue

            def _same_geom(a, b):
                if a is b:
                    return True
                if a is None or b is None:
                    return False
                if abs(a.area - b.area) > 1e-9:
                    return False
                if a.bounds != b.bounds:
                    return False
                try:
                    return bool(a.equals(b))
                except Exception:
                    return False

            bounds = [s0] + sorted(y for y in used if s0 < y < e0)
            cur_geom, cur_start = gov_geom, s0
            cur_gkey = (src, "base" if gov_year is None else gov_year)
            versions = []  # (gkey, geom, span)
            for y in bounds[1:]:
                ng = ch_by_year[y]
                if _same_geom(ng, cur_geom):
                    n_noop += 1
                    continue
                versions.append((cur_gkey, cur_geom, [cur_start, y]))
                cur_geom, cur_start = ng, y
                cur_gkey = (src, y)
            versions.append((cur_gkey, cur_geom, [cur_start, e0]))
            for gkey, g, sp in versions:
                slot = acc.setdefault((mkey, gkey),
                                      {"geom": g, "spans": [],
                                       "first": sp[0]})
                slot["spans"].append(sp)
                slot["first"] = min(slot["first"], sp[0])
    for (mkey, _gkey), slot in acc.items():
        rk = f"{mkey}_{slot['first']}"
        g = clean_geom(slot["geom"])
        if g is None or g.is_empty:
            continue
        if rk in regions:
            key_collisions.append({
                "region_key": rk, "merged_key": mkey,
                "existing_spans": regions[rk]["spans"],
                "new_spans": sorted(slot["spans"]),
            })
            continue
        regions[rk] = {
            "merged_key": mkey,
            "name": name_of.get(mkey, mkey),
            "geom": g,
            "spans": sorted(slot["spans"]),
        }
    poly_stats["noop_changes_skipped"] = n_noop
    poly_stats["regions_built"] = len(regions)
    poly_stats["region_key_collisions"] = len(key_collisions)
    return regions, poly_stats, check2a, key_collisions, polys


# ----------------------------------------------------------------------
# check 1: control spans vs lifetimes
# ----------------------------------------------------------------------
def check_1(merged, cfg, regions, year0, year1, overrides, excluded):
    """(1a) per region key: config control vs rebuilt version spans.
    (1b) per state: union of config control vs lifetime intervals."""
    clip_end = year1 + 1
    findings = []
    # expected per region key, with control-end overrides applied
    expected_rk = {}
    for rk, r in regions.items():
        sps = [[s, e] for s, e in r["spans"]]
        if rk in overrides:
            cut = overrides[rk]
            sps = [[s, min(e, cut)] for s, e in sps if s < cut]
        expected_rk[rk] = merge_spans(sps)
    control = cfg.get("control", {})
    # 1a
    n_1a = 0
    for rk in sorted(set(expected_rk) | set(control)):
        exp = expected_rk.get(rk, [])
        act = [[s, e] for s, e, _n in control.get(rk, [])]
        if not spans_equal(exp, act):
            n_1a += 1
            findings.append({
                "check": "1a", "region_key": rk,
                "merged_key": rk.rsplit("_", 1)[0],
                "expected_spans": merge_spans(exp),
                "actual_spans": merge_spans(act),
                "detail": "control spans differ from rebuilt version spans",
            })
    # 1b: per-state union vs lifetime intervals
    states = {s["merged_key"]: s for s in merged["states"]}
    drawn_keys = {r["merged_key"] for r in regions.values()}
    n_1b = 0
    info = []
    for mkey in sorted(states):
        st = states[mkey]
        if not st.get("in_video_range"):
            continue
        exp = merge_spans([[max(a, year0), min(b + 1, clip_end)]
                           for a, b in st.get("intervals", [])])
        for rk, cut in overrides.items():
            if rk.rsplit("_", 1)[0] == mkey:
                exp = merge_spans([[s, min(e, cut)] for s, e in exp
                                   if s < cut])
        act = merge_spans([[s, e] for rk, ents in control.items()
                           if rk.rsplit("_", 1)[0] == mkey
                           for s, e, _n in ents])
        if mkey in excluded:
            info.append({"merged_key": mkey, "status":
                         "excluded by engine rule (never drawn)",
                         "expected_spans": exp, "actual_spans": act})
            continue
        if mkey not in drawn_keys:
            info.append({"merged_key": mkey, "status":
                         "in dataset but not drawn (no geometry)",
                         "expected_spans": exp, "actual_spans": act})
            if act:
                n_1b += 1
                findings.append({
                    "check": "1b", "region_key": None, "merged_key": mkey,
                    "expected_spans": [], "actual_spans": act,
                    "detail": "state has no drawable geometry but "
                              "control spans exist",
                })
            continue
        if not spans_equal(exp, act):
            n_1b += 1
            findings.append({
                "check": "1b", "region_key": None, "merged_key": mkey,
                "expected_spans": exp, "actual_spans": act,
                "detail": "union of control spans != lifetime intervals "
                          "[start, end+1)",
            })
    # display-name collisions alive in overlapping years
    by_name = defaultdict(list)
    for s in merged["states"]:
        if s.get("in_video_range"):
            by_name[s["name"]].append(s)
    collisions = []
    for name, lst in by_name.items():
        if len(lst) < 2:
            continue
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                overlap = any(x0 <= y1 and y0 <= x1
                              for x0, x1 in a["intervals"]
                              for y0, y1 in b["intervals"])
                if overlap:
                    collisions.append({
                        "name": name,
                        "a": a["merged_key"], "a_intervals": a["intervals"],
                        "b": b["merged_key"], "b_intervals": b["intervals"],
                    })
    return {"findings": findings, "info": info, "collisions": collisions,
            "n_1a": n_1a, "n_1b": n_1b}



def pick_interval(intervals, s, e):
    """Which lifetime interval a [s, e) span belongs to.  Contiguous
    intervals share their boundary year, so prefer the interval that
    STARTS at s; otherwise take the largest overlap."""
    cands = [(a, b) for a, b in intervals if a <= s <= b]
    if not cands:
        return None
    for iv in cands:
        if iv[0] == s:
            return iv
    return max(cands, key=lambda iv: min(iv[1] + 1, e) - max(iv[0], s))


# ----------------------------------------------------------------------
# check 3: control span running past fall / before founding (3b: lanes)
# ----------------------------------------------------------------------
def check_3(merged, cfg):
    findings = []
    states = {s["merged_key"]: s for s in merged["states"]}
    control = cfg.get("control", {})
    for rk in sorted(control):
        mkey = rk.rsplit("_", 1)[0]
        st = states.get(mkey)
        if st is None:
            findings.append({
                "check": "3", "region_key": rk, "merged_key": mkey,
                "span": None, "detail":
                    "control region key has no merged state",
            })
            continue
        intervals = st.get("intervals", [])
        for s, e, _n in control[rk]:
            iv = pick_interval(intervals, s, e)
            if iv is None:
                findings.append({
                    "check": "3", "region_key": rk, "merged_key": mkey,
                    "span": [s, e],
                    "detail": f"span starts in a year the state does "
                              f"not exist (intervals {intervals})",
                })
                continue
            a, b = iv
            if e > b + 1:
                findings.append({
                    "check": "3", "region_key": rk, "merged_key": mkey,
                    "span": [s, e], "fall_year": b,
                    "overrun_years": e - (b + 1),
                    "detail": "label shown after the state's fall year",
                })
            if s < a:
                findings.append({
                    "check": "3", "region_key": rk, "merged_key": mkey,
                    "span": [s, e], "founding_year": a,
                    "detail": "label shown before the state's founding",
                })
    # 3b: timeline bands
    by_name = {}
    for s in merged["states"]:
        by_name.setdefault(s["name"], []).append(s)
    n_3b = 0
    for lane in cfg.get("lanes", []):
        for s, e, name, _lbl in lane:
            cands = by_name.get(name, [])
            hit = None
            for c in cands:
                if any(a <= s <= b for a, b in c["intervals"]):
                    hit = c
                    break
            if hit is None:
                findings.append({
                    "check": "3b", "region_key": None, "merged_key": None,
                    "span": [s, e],
                    "detail": f"timeline band '{name}' matches no "
                              f"merged state interval",
                })
                n_3b += 1
                continue
            iv = pick_interval(hit["intervals"], s, e)
            b_end = iv[1] if iv is not None else max(
                b for a, b in hit["intervals"] if a <= s <= b)
            if e > b_end + 1:
                n_3b += 1
                findings.append({
                    "check": "3b", "region_key": None,
                    "merged_key": hit["merged_key"], "span": [s, e],
                    "fall_year": b_end, "overrun_years": e - (b_end + 1),
                    "detail": "timeline band runs past the state's "
                              "fall year",
                })
    return {"findings": findings, "n_3b": n_3b}


# ----------------------------------------------------------------------
# check 2b: handover gap (geometry orphaned the year after a fall)
# ----------------------------------------------------------------------
def check_2b(merged, regions, year0, year1):
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    rks = list(regions)
    geoms = [regions[rk]["geom"] for rk in rks]
    tree = STRtree(geoms)
    by_mkey = defaultdict(list)
    for rk, r in regions.items():
        by_mkey[r["merged_key"]].append(rk)

    def geom_at(mkey, y):
        for rk in by_mkey.get(mkey, []):
            if year_in_spans(regions[rk]["spans"], y):
                return rk, regions[rk]["geom"]
        return None, None

    def alive_in(y, exclude_mkey=None):
        return [rk for rk in rks
                if (exclude_mkey is None
                    or regions[rk]["merged_key"] != exclude_mkey)
                and year_in_spans(regions[rk]["spans"], y)]

    findings = []
    checked = 0
    for st in merged["states"]:
        if not st.get("in_video_range"):
            continue
        mkey = st["merged_key"]
        for a, b in st.get("intervals", []):
            if b < year0 or a > year1 or b >= year1:
                continue  # last year has no successor year in range
            if mkey not in by_mkey:
                continue  # never drawn by design (no geometry at all);
                # already listed under check 1's "not drawn" info
            rk, g = geom_at(mkey, b)
            if g is None:
                findings.append({
                    "kind": "not_drawn_at_fall", "merged_key": mkey,
                    "name": st["name"], "fall_year": b,
                    "residual_sqdeg": None,
                    "detail": "state has drawable geometry but none "
                              "covers its fall year",
                })
                continue
            checked += 1
            succ = alive_in(b + 1, exclude_mkey=mkey)
            succ_set = set(succ)
            cand_idx = tree.query(g)
            cand = [rks[i] for i in cand_idx
                    if rks[i] in succ_set
                    and geoms[i].intersects(g)]
            union = None
            if cand:
                union = unary_union([regions[r]["geom"] for r in cand])
                residual = safe_difference(g, union)
                if residual is None:
                    findings.append({
                        "kind": "geometry_error", "merged_key": mkey,
                        "name": st["name"], "fall_year": b,
                        "residual_sqdeg": None,
                        "detail": "geometry difference failed (invalid "
                                  "input geometry); handover not verified",
                    })
                    continue
            else:
                residual = g
            area = residual.area if not residual.is_empty else 0.0
            if area > AREA_EPS:
                # Is the orphaned patch next to held land (a likely
                # real gap, e.g. a successor that did not absorb it)
                # or remote from every holder (frontier reverting to
                # unclaimed land)?  Distance from the residual to the
                # successor union, in degrees.
                try:
                    dist = (round(residual.distance(union), 2)
                            if union is not None and not union.is_empty
                            else None)
                except Exception:
                    dist = None
                c = residual.centroid
                overlap = []
                for r in cand:
                    ov, _sk = safe_intersection_area(
                        g, regions[r]["geom"])
                    if ov is not None and ov > AREA_EPS:
                        overlap.append((regions[r]["name"], round(ov, 2)))
                overlap.sort(key=lambda t: -t[1])
                findings.append({
                    "kind": "handover_gap", "merged_key": mkey,
                    "name": st["name"], "fall_year": b,
                    "residual_sqdeg": round(area, 2),
                    "residual_centroid_lonlat": (round(c.x, 2),
                                                 round(c.y, 2)),
                    "residual_bounds": [round(v, 2)
                                        for v in residual.bounds],
                    "successor_overlap_sqdeg": overlap[:5],
                    "gap_distance_to_successor_deg": dist,
                    "gap_adjacent_to_successor":
                        dist is not None and dist <= 0.5,
                    "detail": "territory held in the fall year is "
                              "held by no state the year after",
                })
    # triage order: gaps touching held land first (most likely real),
    # then remote frontier gaps, each largest first
    findings.sort(key=lambda d: (
        d.get("gap_adjacent_to_successor") is not True,
        -(d.get("residual_sqdeg") or 0)))
    return {"findings": findings, "checked_intervals": checked}


# ----------------------------------------------------------------------
# check 4: bare land (county level)
# ----------------------------------------------------------------------
def check_4(regions, cfg, mode):
    from shapely.geometry import shape
    from shapely.strtree import STRtree

    with open(COUNTIES, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    counties = []
    for ft in feats:
        try:
            g = clean_geom(shape(ft["geometry"]))
        except Exception:
            continue
        if g is None or g.is_empty:
            continue
        props = ft.get("properties", {})
        counties.append({
            "name": props.get("name"), "adcode": props.get("adcode"),
            "geom": g, "area": g.area,
            "centroid": (round(g.centroid.x, 2), round(g.centroid.y, 2)),
        })
    log(f"loaded {len(counties)} counties")

    rks = list(regions)
    rtree = STRtree([regions[rk]["geom"] for rk in rks])
    # per-county covered spans (merged [s, e))
    covered = []
    uncertain = {}  # county index -> [region keys with failed pairs]
    for ci, c in enumerate(counties):
        sps = []
        for i in rtree.query(c["geom"]):
            rk = rks[i]
            ia, skipped = safe_intersection_area(
                c["geom"], regions[rk]["geom"])
            if skipped:
                uncertain.setdefault(ci, []).append(rk)
                continue
            if ia is not None and ia >= COUNTY_COVER_FRAC * c["area"]:
                sps.extend(regions[rk]["spans"])
        covered.append(merge_spans(sps))
        if ci % 500 == 0:
            log(f"  county coverage {ci}/{len(counties)}")
    if uncertain:
        log(f"  WARNING: {len(uncertain)} counties have undecidable "
            f"coverage against some regions (invalid geometry); "
            f"they are excluded from bare-land findings and listed "
            f"in the report")
    # adjacency (shared border, not a point touch)
    ctree = STRtree([c["geom"] for c in counties])
    neighbours = []
    for ci, c in enumerate(counties):
        nbs = []
        for j in ctree.query(c["geom"]):
            if j == ci:
                continue
            shared = c["geom"].boundary.intersection(
                counties[j]["geom"].boundary).length
            if shared > BORDER_EPS:
                nbs.append(j)
        neighbours.append(nbs)

    # evaluation cells: coverage is constant between boundary years
    if mode == "sampled":
        years = sorted({s["start"] for s in cfg.get("segments", [])})
        coverage_note = (f"sampled mode: {len(years)} segment-start "
                         f"years only")
    else:
        years = sorted({y for r in regions.values()
                        for sp in r["spans"] for y in sp})
        coverage_note = (f"full mode: {len(years)} distinct "
                         f"control-boundary years (coverage is constant "
                         f"between consecutive boundary years, so this "
                         f"is exactly equivalent to every year)")
    n_cells = len(years)
    # bitmask per county: bit i = covered in cell i
    masks = []
    for sps in covered:
        m = 0
        for i, y in enumerate(years):
            if year_in_spans(sps, y):
                m |= (1 << i)
        masks.append(m)
    findings = []
    uncertain_list = [{
        "county": counties[ci]["name"], "adcode": counties[ci]["adcode"],
        "regions_undecidable": len(rks_),
    } for ci, rks_ in sorted(uncertain.items())]
    n_bare_cells = 0
    for ci, c in enumerate(counties):
        if ci in uncertain:
            continue  # coverage undecidable: never call it a hole
        nbs = neighbours[ci]
        if not nbs:
            continue
        union_nb = 0
        for j in nbs:
            union_nb |= masks[j]
        cand = (~masks[ci]) & union_nb
        if not cand:
            continue
        bit = 0
        m = cand
        while m:
            if m & 1:
                y = years[bit]
                n_cov = sum(1 for j in nbs if (masks[j] >> bit) & 1)
                if n_cov * 2 >= len(nbs):
                    n_bare_cells += 1
                    findings.append({
                        "year": y, "county": c["name"],
                        "adcode": c["adcode"],
                        "county_sqdeg": round(c["area"], 2),
                        "centroid_lonlat": c["centroid"],
                        "neighbours_covered": f"{n_cov}/{len(nbs)}",
                    })
            bit += 1
            m >>= 1
    return {"findings": findings, "n_bare_cells": n_bare_cells,
            "n_counties": len(counties), "years": years,
            "coverage_note": coverage_note,
            "uncertain_counties": uncertain_list,
            "counties": counties, "regions": regions}


# ----------------------------------------------------------------------
# check 5: label anchor vs rendered fill
# ----------------------------------------------------------------------
def check_5(regions, cfg, years):
    from shapely.geometry import Point
    from shapely.strtree import STRtree

    order = {rk: i for i, rk in enumerate(cfg.get("regions", []))}
    missing_order = [rk for rk in regions if rk not in order]
    for rk in missing_order:
        order[rk] = len(order)
    anchors = {}
    for rk, r in regions.items():
        anchors[rk] = label_centre(r["geom"])

    findings = []
    n_anchor_outside = 0
    n_covered = 0
    n_checked = 0
    for y in years:
        alive = [rk for rk in regions
                 if year_in_spans(regions[rk]["spans"], y)]
        alive.sort(key=lambda rk: order[rk])
        if not alive:
            continue
        tree = STRtree([regions[rk]["geom"] for rk in alive])
        pos = {rk: i for i, rk in enumerate(alive)}
        for rk in alive:
            n_checked += 1
            cx, cy, radius = anchors[rk]
            if radius <= 0:
                continue
            p = Point(cx, cy)
            g = regions[rk]["geom"]
            if not g.covers(p):
                n_anchor_outside += 1
                findings.append({
                    "kind": "anchor_outside_own_geometry",
                    "year": y, "merged_key": regions[rk]["merged_key"],
                    "name": regions[rk]["name"], "region_key": rk,
                    "anchor_lonlat": (round(cx, 2), round(cy, 2)),
                    "anchor_radius_deg": round(radius, 3),
                    "detail": "label anchor is not inside the state's "
                              "own geometry",
                })
                continue
            for i in tree.query(p):
                other = alive[i]
                if pos[other] <= pos[rk]:
                    continue
                if regions[other]["geom"].covers(p):
                    n_covered += 1
                    findings.append({
                        "kind": "anchor_covered_by_later_state",
                        "year": y,
                        "merged_key": regions[rk]["merged_key"],
                        "name": regions[rk]["name"], "region_key": rk,
                        "anchor_lonlat": (round(cx, 2), round(cy, 2)),
                        "anchor_radius_deg": round(radius, 3),
                        "covering_state": regions[other]["name"],
                        "covering_region_key": other,
                        "detail": "label anchor sits on a state drawn "
                                  "later, i.e. on its rendered fill",
                    })
                    break
    return {"findings": findings, "n_checked": n_checked,
            "n_anchor_outside": n_anchor_outside,
            "n_covered": n_covered,
            "missing_draw_order": missing_order}




ERA_ORDER = ["-2600..-1001", "-1000..-501", "-500..-1",
             "0..499", "500..999", "1000..1912"]


def _era_of(y):
    return ("-2600..-1001" if y < -1000 else
            "-1000..-501" if y < -500 else
            "-500..-1" if y < 0 else
            "0..499" if y < 500 else
            "500..999" if y < 1000 else "1000..1912")


def _era_line(counts):
    return "；".join(f"{k} {counts[k]} 条" for k in ERA_ORDER
                     if k in counts)


# Areas repaired in earlier fixes, used only as a regression check that
# the sweep does not re-flag them (report content, not a rule).
REPAIRED_AREAS = [
    ("巴蜀", ["郫都区", "双流区", "温江区", "新都区", "青白江区",
            "龙泉驿区", "新津区", "简阳市", "乐山市", "眉山市",
            "内江市", "自贡市", "泸州市", "宜宾市", "南充市",
            "遂宁市", "广安市", "达州市", "巴中市", "广元市",
            "绵阳市", "德阳市", "雅安市", "资阳市"],
     617, 622),
    ("贵州", ["南明区", "云岩区", "花溪区", "乌当区", "白云区",
            "观山湖区", "清镇市", "开阳县", "息烽县", "修文县",
            "龙里县", "贵定县", "瓮安县", "福泉市", "都匀市",
            "凯里市", "兴义市"],
     420, 430),
    ("贵州", ["南明区", "云岩区", "花溪区", "乌当区", "白云区",
            "观山湖区", "清镇市", "开阳县", "息烽县", "修文县",
            "龙里县", "贵定县", "瓮安县", "福泉市", "都匀市",
            "凯里市", "兴义市"],
     500, 510),
    ("河北", ["邯山区", "丛台区", "复兴区", "峰峰矿区", "肥乡区",
            "永年区"],
     915, 915),
]


def section_check4(f4, uncertain, n_counties=None):
    from collections import Counter
    sec = ["## 4. 裸地\n"]
    if n_counties:
        sec.append(f"县总数 {n_counties}。")
    sec.append("判定：某县未被任何在世国家覆盖、且接壤县中"
               "至少一半已被覆盖，即为内洞（边疆外围无人区不报）。"
               "县面积为该县本身面积（平方度），不是裸露面积。"
               "表按县面积从大到小排（最显眼的洞在前）；同县多年重复"
               "出现只计多年，完整清单见 JSON。\n")
    eras = Counter(_era_of(f["year"]) for f in f4)
    sec.append("按年份分段：" + _era_line(eras) + "。\n")
    bands = Counter(
        ">=1.0" if f["county_sqdeg"] >= 1.0 else
        "0.5-1.0" if f["county_sqdeg"] >= 0.5 else
        "0.1-0.5" if f["county_sqdeg"] >= 0.1 else "<0.1"
        for f in f4)
    band_order = {">=1.0": 0, "0.5-1.0": 1, "0.1-0.5": 2, "<0.1": 3}
    sec.append("按县面积分段（平方度）：" + "；".join(
        f"{k} {v} 条" for k, v in
        sorted(bands.items(), key=lambda kv: band_order[kv[0]])) + "。"
               "其中 <0.1 的多为现代城区小辖区在历史疆域数据里的碎片，"
               "逐条对照疆域来源复核，优先处理面积大的。\n")
    top = Counter((f["county"], f["adcode"]) for f in f4).most_common(15)
    sec.append("出现最多的县（县，年单元数）："
               + "、".join(f"{n}（{a}）{c} 次" for (n, a), c in top)
               + "。\n")
    val = []
    for label, names, y0, y1 in REPAIRED_AREAS:
        n = sum(1 for f in f4
                if f["county"] in names and y0 <= f["year"] <= y1)
        val.append(f"{label} {y0}-{y1} 年：{n} 条")
    sec.append("回归核对（此前已修的洞不应再出现）："
               + "；".join(val) + "。\n")
    sec.append("清单（按县面积从大到小）：\n")
    sec.append(_table(
        sorted(f4, key=lambda f: -f["county_sqdeg"]), [
            ("year", "年份"), ("county", "县"),
            ("adcode", "区划码"), ("county_sqdeg", "县面积（平方度）"),
            ("centroid_lonlat", "县质心（经度, 纬度）"),
            ("neighbours_covered", "接壤县已覆盖")], cap=CAP_INLINE))
    if uncertain:
        sec.append("覆盖无法判定的县（几何无效导致交集算不出，"
                   "已排除在裸地判定之外，需另行人工核查）：\n")
        sec.append(_table(uncertain, [
            ("county", "县"), ("adcode", "区划码"),
            ("regions_undecidable", "无法判定的区域数")]))
    return "\n".join(sec)


def section_check5(f5):
    from collections import Counter
    import statistics
    sec = ["## 5. 标签与填色错位\n"]
    sec.append("评估年份为全部控制边界年。锚点为最大分量最大内切圆心"
               "（与渲染器同一定义）；“被后绘国家覆盖”指锚点落在当年"
               "绘图顺序更靠后的国家几何内，即渲染后标签会坐在邻国填色"
               "上。\n")
    sec.append("判读：被覆盖的锚点不等于屏幕上标签一定错位——渲染器对"
               "锚点不可用时有备用落点（另选锚点 / 引线标签），本表列"
               "出的是“默认锚点不可用、必须走备用方案”的集合，须按逐"
               "帧核验清单 F4 在渲染帧上逐一确认，不得直接当作错位数。"
               "锚点半径越大，图内标签越可能受影响，表按半径从大到小"
               "排。\n")
    eras = Counter(_era_of(f["year"]) for f in f5)
    sec.append("按年份分段：" + _era_line(eras) + "。\n")
    radii = [f["anchor_radius_deg"] for f in f5
             if f.get("anchor_radius_deg") is not None]
    if radii:
        bands = Counter(
            ">=1" if r >= 1 else "0.15-1" if r >= 0.15 else "<0.15"
            for r in radii)
        radius_order = {">=1": 0, "0.15-1": 1, "<0.15": 2}
        sec.append("按锚点内切半径分段（度）："
                   + "；".join(f"{k} {v} 条"
                               for k, v in sorted(
                                   bands.items(),
                                   key=lambda kv: radius_order[kv[0]]))
                   + f"；中位数 {statistics.median(radii):.3f} 度。\n")
    top = Counter(f["name"] for f in f5).most_common(15)
    sec.append("出现最多的国家：" + "、".join(f"{n} {c} 次"
                                            for n, c in top) + "。\n")
    sec.append("清单（按锚点半径从大到小）：\n")
    sec.append(_table(
        sorted(f5, key=lambda f: -(f.get("anchor_radius_deg") or 0)), [
            ("kind", "类型"), ("year", "年份"), ("name", "国家"),
            ("region_key", "区域键"),
            ("anchor_lonlat", "锚点（经度, 纬度）"),
            ("anchor_radius_deg", "锚点内切半径（度）"),
            ("covering_state", "覆盖方国家"),
            ("covering_region_key", "覆盖方区域键"),
            ("detail", "说明")], cap=CAP_INLINE))
    return "\n".join(sec)


def condense_report(report_path, findings_path):
    """Rewrite the check-4 / check-5 sections of an existing report
    with capped tables + aggregates (full lists stay in the JSON)."""
    with open(findings_path, encoding="utf-8") as f:
        fj = json.load(f)
    with open(report_path, encoding="utf-8") as f:
        orig = f.read()
    i4 = orig.index("## 4. 裸地")
    ia = orig.index("## 附录")
    sec4 = section_check4(fj.get("check4", []),
                          fj.get("check4_uncertain", []),
                          n_counties=fj.get("check4_n_counties"))
    sec5 = section_check5(fj.get("check5", []))
    new_md = orig[:i4] + sec4 + "\n\n" + sec5 + "\n\n" + orig[ia:]
    # note the inline caps in the summary table
    new_md = new_md.replace(
        "裸地（县，年）单元 20892 个",
        "裸地（县，年）单元 20892 个；正文只列前 200 行，完整清单见 "
        "findings JSON")
    new_md = new_md.replace(
        "缺绘图顺序的区域键 0 个",
        "缺绘图顺序的区域键 0 个；正文只列前 200 行，完整清单见 "
        "findings JSON")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(new_md)
    return len(fj.get("check4", [])), len(fj.get("check5", []))


# ----------------------------------------------------------------------
# per-frame verification checklist (render-time, appendix of report)
# ----------------------------------------------------------------------
FRAME_CHECKLIST = """## 附录：逐帧核验步骤（渲染 / 生成帧时，每帧必查）

本清单在成片渲染（或抽帧复核）时逐帧执行；任何一项不通过即停下修数据，
修完重跑全量扫查（`check_residual_sweep.py --mode full`），再重渲受影响的帧。
绝不带着已知残留出片。

### 每帧必查项

| # | 检查项 | 判定标准（通过条件） | 不通过时的处理 |
|---|--------|---------------------|---------------|
| F1 | 标签集合与当年在世国家一致 | 该帧出现的每一个国家名，都在当年 control 区间内（[start, end)，左闭右开）；当年在世的每一个国家都有标签（图内或引线），不多不少 | 核对 control 区间与生卒年：区间错则改区间；国家漏标则查几何 / 标签放置；改完重渲该帧 |
| F2 | 灭亡国家无标签、无填色 | 终年在该帧年份之前的国家，在该帧上既无名字也无填色；其原疆域要么由继承方填色、要么留空（按数据），不得残留原色色块 | 先查 control 区间是否超出终年 +1（标签残留只能改区间，几何覆盖去不掉名字）；再查继承方几何是否覆盖其疆域（填色残留改几何）；两者都改完重渲 |
| F3 | 无裸地 | 该帧中国疆域内没有不属于任何国家的县级区域——被在世国家包围的空白县即为裸地；边疆外围无人区留空是正常的，不算裸地 | 定位空白县（扫查报告第 4 项方法：县覆盖 + 邻县多数已覆盖），按史实补入归属方几何；无法定属的记为待核，不擅自填色 |
| F4 | 标签锚点在几何内 | 每个图内标签的锚点（最大分量最大内切圆心）落在当年该国自己的几何内；引线标签的引线指向该国几何，线不落在邻国填色上 | 锚点在邻国填色上时，先查多边形是否重叠（重叠是数据问题，修几何或绘图顺序）；再查锚点算法是否用了渲染后的填色而非自有多边形；小国放不下则改引线到空处，不得挤进邻国 |
| F5 | 色带与地图颜色一致 | 时间轴上每个在世国家的色带颜色，与地图上同一国家的填色相同；同一国家在全片不换色；同帧相邻 / 承续国家颜色明显不同 | 颜色错则核对颜色表与绘图顺序；承续两国同色则换色后重做颜色审计；不得只改一处 |
| F6 | 色带起止与生卒年一致 | 每个色带只在国家生卒年内出现，建国年起、灭亡年止；灭亡后色带断开不延续；新国家建立 / 灭亡时色带自该年起重新平分 | 色带超期则核对 lanes 区间与生卒年；色带不断则查区间端点（左闭右开）；改完重做时间轴 |
| F7 | 介绍文字与高亮一致 | 该帧的介绍文字、君主表、高亮国家三者是同一批当事方（建国 1 个，冲突 / 灭国 2 个）；其余国家明显变暗 | 文字与高亮错位则核对事件表与高亮集合；高亮不暗则查变暗强度；改完重渲该帧 |
| F8 | 无重叠标签、无 stray 线 | 标签互不重叠；引线不交叉、不穿过其他标签与固定面板；分界线只出现在国界上，不出现在某国填色内部 | 重叠先查标签放置顺序（大国先标）与引线落点；国界内的 stray 线按多边形重叠处理（修数据或绘图顺序），不得只改颜色遮盖 |

### 执行方式

- **全量渲染时**：每段（每关键年）至少抽首、末两帧按上表全查；有疆域变化的年份逐年抽帧；其余年份按段抽查。
- **抽帧复核时**：优先复核扫查报告列出问题的年份前后各一帧，以及每个国家建立 / 灭亡当年的帧。
- **记录**：每帧记录年份、通过 / 不通过、问题清单；不通过的帧修完后必须重渲并重查该帧，不得以“同类问题已修”代替复查。
- **放行条件**：全部抽查帧 F1–F8 通过，且全量扫查五项零新增发现，方可交付。
"""


# ----------------------------------------------------------------------
# report
# ----------------------------------------------------------------------
CAP_INLINE = 200  # rows shown inline per check; the full list lives
# in the findings JSON sidecar


def _table(rows, cols, cap=None):
    if not rows:
        return "_无发现。_\n"
    total = len(rows)
    shown = rows if cap is None else rows[:cap]
    head = "| " + " | ".join(c[1] for c in cols) + " |\n"
    sep = "| " + " | ".join("---" for _ in cols) + " |\n"
    body = ""
    for r in shown:
        cells = []
        for key, _label in cols:
            v = r.get(key, "")
            if isinstance(v, (list, tuple)):
                v = ", ".join(str(x) for x in v)
            elif isinstance(v, dict):
                v = json.dumps(v, ensure_ascii=False)
            elif v is None:
                v = ""
            cells.append(str(v).replace("|", "/").replace("\n", " "))
        body += "| " + " | ".join(cells) + " |\n"
    out = head + sep + body
    if cap is not None and total > cap:
        out += (f"\n_以上为前 {cap} 行，共 {total} 行；完整清单见 "
                f"sweep_residual_findings.json。_\n")
    return out


def write_report(path, findings_path, ctx):
    md = []
    md.append("# 中国5000年历史视频 — 地图残留全量扫查报告\n")
    md.append(f"生成时间：{ctx['generated_at']}  "
              f"扫查模式：{ctx['mode']}  "
              f"总耗时：{ctx['total_s']:.1f} 秒\n")
    md.append("## 输入文件（只读，未修改）\n")
    md.append("| 文件 | SHA-256（前 16 位） | 大小 |\n|---|---|---|")
    for f in ctx["inputs"]:
        md.append(f"| `{f['path']}` | `{f['sha'][:16]}` | {f['size_mb']:.1f} MB |")
    md.append("")
    md.append("## 判定阈值（方法常量，与具体国家 / 年份无关）\n")
    md.append(f"- 残留面积阈值：{AREA_EPS} 平方度（引擎丢弃小碎片的下限；小于此值的残留视为简化细缝，不报）。\n"
              f"- 县覆盖判定：某县面积 ≥ {COUNTY_COVER_FRAC:.0%} 落在某在世国家几何内，即算被覆盖。\n"
              f"- 裸地判定：某县未被覆盖，且与其接壤的县中 ≥ {NEIGHBOUR_MAJORITY:.0%} 已被覆盖。\n"
              "- 标签锚点：最大分量最大内切圆心（与渲染器同一定义）；锚点被后绘国家几何覆盖即算错位。\n")
    md.append("## 结果总览\n")
    md.append("| 检查项 | 发现数 | 说明 |")
    md.append("|---|---|---|")
    for row in ctx["summary"]:
        md.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    md.append("")
    md.append(f"覆盖度：{ctx['coverage_note']}\n")
    for sec in ctx["sections"]:
        md.append(sec)
    md.append(FRAME_CHECKLIST)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    with open(findings_path, "w", encoding="utf-8") as f:
        json.dump(ctx["findings_json"], f, ensure_ascii=False, indent=1)
    log(f"report written: {path}")
    log(f"findings JSON written: {findings_path}")


# ----------------------------------------------------------------------
# main
# ----------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sampled", "full"], default="sampled")
    ap.add_argument("--only", default="1,2,3,4,5",
                    help="comma list of checks to run")
    ap.add_argument("--report", default="SWEEP_RESIDUAL_REPORT.md")
    ap.add_argument("--findings", default="sweep_residual_findings.json")
    ap.add_argument("--condense-report", action="store_true",
                    help="rewrite check-4/5 sections of an existing "
                         "report with capped tables + aggregates, "
                         "from the findings JSON; no recompute")
    args = ap.parse_args()
    if args.condense_report:
        n4, n5 = condense_report(
            os.path.join(BASE, args.report),
            os.path.join(BASE, args.findings))
        print(f"condensed: check4 {n4} rows, check5 {n5} rows "
              f"(full lists kept in {args.findings})")
        return
    only = {int(x) for x in args.only.split(",") if x.strip()}
    t_start = time.time()
    import resource

    year0, year1, overrides, excluded = read_engine_rules()
    log(f"engine rules: years {year0}..{year1}, "
        f"control-end overrides: {overrides}, excluded: {sorted(excluded)}")

    merged, cfg = load_small_inputs()
    log(f"merged states: {len(merged['states'])}, "
        f"config regions: {len(cfg.get('regions', []))}, "
        f"control keys: {len(cfg.get('control', {}))}, "
        f"segments: {len(cfg.get('segments', []))}")

    t0 = time.time()
    regions, poly_stats, c2a, collisions, _polys = build_regions(
        merged, year0, year1, excluded)
    t_regions = time.time() - t0
    log(f"regions built: {len(regions)} in {t_regions:.1f}s "
        f"(noop changes skipped: {poly_stats['noop_changes_skipped']})")
    log(f"peak RSS: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB")

    timings = {"build_regions": t_regions}
    sections = []
    findings_json = {}
    summary = []

    # ---- check 1 ----
    if 1 in only:
        t0 = time.time()
        r1 = check_1(merged, cfg, regions, year0, year1, overrides,
                     excluded)
        timings["check1"] = time.time() - t0
        f1 = r1["findings"]
        findings_json["check1"] = f1
        summary.append(("1 标签区间与生卒年一致", len(f1),
                        "1a 按区域键比对重建版本区间；1b 按国家比对区间并集"))
        sec = ["## 1. 标签区间与生卒年一致\n"]
        sec.append(f"按区域键比对（1a）不一致 {r1['n_1a']} 条；"
                   f"按国家并集比对（1b）不一致 {r1['n_1b']} 条；"
                   f"区域键冲突 {poly_stats['region_key_collisions']} 处；"
                   f"有同名且年份重叠的国家 {len(r1['collisions'])} 组。\n")
        if overrides:
            sec.append("已按引擎规则扣除的刻意截断（不算不一致）："
                       + "、".join(f"{rk} 截断至 {cut} 年"
                                   for rk, cut in sorted(overrides.items()))
                       + "。\n")
        if r1["info"]:
            sec.append("在数据集内但未绘出（非问题，备查）：\n")
            sec.append(_table(
                [{**d, "expected_spans": str(d["expected_spans"]),
                  "actual_spans": str(d["actual_spans"])}
                 for d in r1["info"]],
                [("merged_key", "国家"), ("status", "状态"),
                 ("expected_spans", "生卒区间 [start, end+1)"),
                 ("actual_spans", "control 区间")]))
        if collisions:
            sec.append("区域键冲突（同一区域键被两个版本共用，后者被丢弃）：\n")
            sec.append(_table(collisions, [
                ("region_key", "区域键"), ("merged_key", "国家"),
                ("existing_spans", "已保留区间"),
                ("new_spans", "被丢弃区间")]))
        if r1["collisions"]:
            sec.append("同名国家且年份重叠（标签按名区分会歧义）：\n")
            sec.append(_table(r1["collisions"], [
                ("name", "同名"), ("a", "国家 A"),
                ("a_intervals", "A 区间"), ("b", "国家 B"),
                ("b_intervals", "B 区间")]))
        sec.append("不一致清单：\n")
        sec.append(_table(f1, [
            ("check", "小项"), ("merged_key", "国家"),
            ("region_key", "区域键"),
            ("expected_spans", "应有区间"),
            ("actual_spans", "实有区间"), ("detail", "说明")]))
        sections.append("\n".join(sec))

    # ---- check 2 ----
    if 2 in only:
        t0 = time.time()
        r2b = check_2b(merged, regions, year0, year1)
        timings["check2"] = time.time() - t0
        f2 = c2a + r2b["findings"]
        findings_json["check2"] = f2
        n_2a = len(c2a)
        n_2b = len(r2b["findings"])
        summary.append(("2 灭亡后残留几何", len(f2),
                        f"2a 终年后变化记录 / 无 polygon 条目 {n_2a} 条；"
                        f"2b 交接缺口（{r2b['checked_intervals']} 个灭亡"
                        f"区间已查）{n_2b} 条"))
        sec = ["## 2. 灭亡后残留几何\n"]
        sec.append(f"2a：终年之后仍有变化记录、或 merged state 引用了不"
                   f"存在的 polygon 条目：{n_2a} 条（polygon 文件共 "
                   f"{poly_stats['total_entries']} 条，需用 "
                   f"{poly_stats['needed']} 条，已载入 "
                   f"{poly_stats['loaded']} 条，缺失 "
                   f"{poly_stats['missing']} 条）。\n")
        sec.append(_table(c2a, [
            ("kind", "类型"), ("name", "国家"),
            ("start", "起年"), ("end", "终年"),
            ("change_year", "终年后变化年份"),
            ("change_area_sqdeg", "该变化几何面积（平方度）")]))
        sec.append(f"2b：灭亡次年无人承接的疆域（交接缺口，阈值 "
                   f"{AREA_EPS} 平方度）：{n_2b} 条。\n")
        sec.append("判读：交接缺口不等于数据错误——疆域交接后无人承接"
                   "有两种可能，一是继承方几何漏收（须修），二是边疆"
                   "土地本来就无人认领、按规则留空（须留空）。表中按"
                   "“是否邻接承接方”排序：邻接承接方的缺口最可能是漏"
                   "收，优先复核；远离一切承接方的多为边疆回落，逐条"
                   "对照疆域来源 adjudicate，不得批量填色。\n")
        era_counts = {}
        for d in r2b["findings"]:
            if d.get("kind") != "handover_gap":
                continue
            y = d["fall_year"]
            era = ("-2600..-1001" if y < -1000 else
                   "-1000..-501" if y < -500 else
                   "-500..-1" if y < 0 else
                   "0..499" if y < 500 else
                   "500..999" if y < 1000 else "1000..1912")
            era_counts[era] = era_counts.get(era, 0) + 1
        sec.append("交接缺口按灭亡年分段："
                   + _era_line(era_counts) + "。\n")
        sec.append(_table(r2b["findings"], [
            ("kind", "类型"), ("name", "国家"),
            ("fall_year", "灭亡年"),
            ("residual_sqdeg", "残留面积（平方度）"),
            ("residual_centroid_lonlat", "残留质心（经度, 纬度）"),
            ("residual_bounds", "残留范围"),
            ("successor_overlap_sqdeg", "与在世国家的重叠（平方度）"),
            ("gap_distance_to_successor_deg", "距承接方（度）"),
            ("gap_adjacent_to_successor", "是否邻接承接方"),
            ("detail", "说明")]))
        sections.append("\n".join(sec))

    # ---- check 3 ----
    if 3 in only:
        t0 = time.time()
        r3 = check_3(merged, cfg)
        timings["check3"] = time.time() - t0
        f3 = r3["findings"]
        findings_json["check3"] = f3
        n3 = sum(1 for d in f3 if d["check"] == "3")
        summary.append(("3 灭亡后残留标签", len(f3),
                        f"control 区间超期 {n3} 条；时间轴色带超期 "
                        f"{r3['n_3b']} 条"))
        sec = ["## 3. 灭亡后残留标签\n"]
        sec.append("control 区间超出终年 +1 即报（标签由区间决定，几何"
                   "覆盖去不掉名字）；3b 为时间轴色带的同类超期。\n")
        sec.append(_table(f3, [
            ("check", "小项"), ("merged_key", "国家"),
            ("region_key", "区域键"), ("span", "区间 [start, end)"),
            ("fall_year", "终年"), ("overrun_years", "超期年数"),
            ("detail", "说明")]))
        sections.append("\n".join(sec))

    # ---- checks 4 & 5 share the evaluation years ----
    eval_years = None
    if 4 in only or 5 in only:
        if args.mode == "sampled":
            eval_years = sorted({s["start"]
                                 for s in cfg.get("segments", [])})
        else:
            eval_years = sorted({y for r in regions.values()
                                 for sp in r["spans"] for y in sp})
    if 4 in only:
        t0 = time.time()
        r4 = check_4(regions, cfg, args.mode)
        timings["check4"] = time.time() - t0
        f4 = r4["findings"]
        findings_json["check4"] = f4
        findings_json["check4_uncertain"] = r4.get("uncertain_counties",
                                                   [])
        findings_json["check4_n_counties"] = r4.get("n_counties")
        summary.append(("4 裸地（县级内洞）", len(f4),
                        f"{r4['coverage_note']}；"
                        f"裸地（县，年）单元 {r4['n_bare_cells']} 个；"
                        f"报告正文只列前 {CAP_INLINE} 行，完整清单见 "
                        f"findings JSON"))
        sections.append(section_check4(
            f4, r4.get("uncertain_counties", []),
            n_counties=r4.get("n_counties")))
    if 5 in only:
        t0 = time.time()
        r5 = check_5(regions, cfg, eval_years)
        timings["check5"] = time.time() - t0
        f5 = r5["findings"]
        findings_json["check5"] = f5
        summary.append(("5 标签与填色错位", len(f5),
                        f"共查 {r5['n_checked']} 个（国家，年）锚点；"
                        f"锚点在自有几何外 {r5['n_anchor_outside']} 个；"
                        f"锚点被后绘国家覆盖 {r5['n_covered']} 个；"
                        f"缺绘图顺序的区域键 "
                        f"{len(r5['missing_draw_order'])} 个；"
                        f"报告正文只列前 {CAP_INLINE} 行，完整清单见 "
                        f"findings JSON"))
        sections.append(section_check5(f5))
    total_s = time.time() - t_start
    inputs = []
    for p in [MERGED, CONFIG, POLYGONS, COUNTIES, TERRITORIES_PY]:
        inputs.append({"path": os.path.relpath(p, BASE),
                       "sha": sha256(p),
                       "size_mb": os.path.getsize(p) / (1 << 20)})
    import datetime
    ctx = {
        "generated_at": datetime.datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"),
        "mode": args.mode,
        "total_s": total_s,
        "inputs": inputs,
        "summary": summary,
        "coverage_note": (r4["coverage_note"] if 4 in only else
                          (f"{args.mode} mode; checks 4-5 evaluated at "
                           f"{len(eval_years)} years"
                           if eval_years is not None else
                           f"{args.mode} mode; checks 4-5 not run")),
        "sections": sections,
        "findings_json": findings_json,
    }
    report_path = os.path.join(BASE, args.report)
    findings_path = os.path.join(BASE, args.findings)
    write_report(report_path, findings_path, ctx)
    print("\n==== summary ====")
    for row in summary:
        print(f"  {row[0]}: {row[1]}")
    print(f"timings: { {k: round(v, 1) for k, v in timings.items()} } "
          f"total {total_s:.1f}s")


if __name__ == "__main__":
    main()
