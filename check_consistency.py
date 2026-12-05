#!/usr/bin/env python3
"""Cross-file consistency check for the China-5000-years video dataset.

Master source: merged_states.json.
Checks (read-only; never writes):
  1. counts: merged counts block, all_states total, events scope block
     (key_years / events / duration / frames) vs measured values.
  2. events: key years sorted+unique; intro starts with year_label;
     every important state has founding+fall events (except 中华民国,
     whose fall 1949 is out of video range, and 东周, whose -256 fall
     is recorded as 西周国 per the 2026-12-01 ruling: 秦灭西周国，
     赧王同年去世、东周朝代终结）。
  3. merged vs all_states: every merged row has all_states coverage;
     merged (start,end) vs the union of same-name all_states rows
     (period slices); range differences are WARNINGs (ruling extensions).
  4. merged vs full_rulers.json (read-only): every important state has
     a ruler table; state_years agreement (mismatches are WARNINGs --
     full_rulers.json belongs to the rulers agent, not this script).
  5. dataset/period_*.json (read-only): same-name entries vs all_states;
     stale copies are WARNINGs (period files are source snapshots).
  6. references: highlight states exist in merged; ruler_panel states
     exist in rulers; no duplicate merged_key / (name,start,end).
  7. geometry pending: merged polygons.use source_keys missing from
     state_polygons.json are WARNINGs (geometry agent's queue).

Usage: python3 check_consistency.py [--skip-polygons]
Exit 0: no errors (warnings allowed). Exit 1: errors found.
"""
import json, os, re, sys, glob

BASE = os.path.dirname(os.path.abspath(__file__))
ERRORS, WARNINGS, INFOS = [], [], []

def err(msg): ERRORS.append(msg)
def warn(msg): WARNINGS.append(msg)
def info(msg): INFOS.append(msg)

def load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return json.load(f)

def parse_state_years(sy):
    """'START--END' (END negative) or 'START-END' (END positive).
    '-770--256' -> (-770, -256); '907-1125' -> (907, 1125); '-202-9' -> (-202, 9)."""
    # Separator is ONE dash: "-900--221" = "-900" + "-" + "-221".
    m = re.match(r"^(-?\d+)-(-?\d+)$", sy)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))
merged = load("merged_states.json")
events = load("full_events_verified.json")
allst = load("dataset/all_states.json")
rulers = load("full_rulers.json")["rulers"]

mstates = merged["states"]
kys = events["key_years"]
asts = allst["states"]

# ---------------------------------------------------------------- 1. counts
n_key = len(kys)
n_ev = sum(len(k["events"]) for k in kys)
in_range = [s for s in mstates if s.get("in_video_range")]
imp = [s for s in in_range if s["kind"] == "important"]
maponly = [s for s in in_range if s["kind"] != "important"]
exp_dur = n_key * 4 + 11            # 5s opening + 6s closing
exp_frames = 120 + n_key * 96 + 144
sc = events["scope"]
checks = [
    ("merged counts.total", merged["counts"].get("total"), len(mstates)),
    ("merged counts.in_video_range", merged["counts"].get("in_video_range_-2600_1912"), len(in_range)),
    ("merged counts.important_in_range", merged["counts"].get("important_in_range"), len(imp)),
    ("merged counts.map_only_in_range", merged["counts"].get("map_only_in_range"), len(maponly)),
    ("all_states total", allst.get("total"), len(asts)),
    ("scope key_years", sc.get("key_years"), n_key),
    ("scope events", sc.get("events"), n_ev),
    ("scope total_events", sc.get("total_events"), n_ev),
    ("scope duration_seconds", sc.get("duration_seconds"), exp_dur),
    ("scope total_duration_s", sc.get("total_duration_s"), exp_dur),
    ("scope important_states", sc.get("important_states"), len(imp)),
    ("scope total_frames", sc.get("total_frames"), exp_frames),
    ("scope engine_frames", sc.get("engine_frames"), n_key * 96),
]
for name, got, want in checks:
    if got != want:
        err(f"COUNT {name}: file says {got}, measured {want}")
    else:
        print(f"  ok {name} = {want}")
print(f"[counts] key_years={n_key} events={n_ev} duration={exp_dur}s frames={exp_frames} "
      f"merged_rows={len(mstates)} in_range={len(in_range)} important={len(imp)} map_only={len(maponly)}")

# ---------------------------------------------------------------- 2. events
years = [k["year"] for k in kys]
if years != sorted(years):
    err("EVENTS key years not sorted ascending")
if len(set(years)) != len(years):
    err("EVENTS duplicate key years")
for k in kys:
    if not k["intro"].startswith(k["year_label"]):
        err(f"EVENTS {k['year']}: intro lacks year_label prefix")
    if not k["events"]:
        err(f"EVENTS {k['year']}: no events")

by_type_state = {}
for k in kys:
    for e in k["events"]:
        by_type_state.setdefault((e["type"], e["state"]), []).append(k["year"])
# States with no ("fall", name) event by ruling, not by omission:
# 中华民国 fall 1949 is out of video range; 东周 -256 fall is recorded
# as 西周国 (2026-12-01 ruling: 秦灭西周国；赧王同年去世，东周朝代终结）.
NO_FALL_EVENT = {"中华民国", "东周"}
for s in imp:
    nm = s["name"]
    has_f = ("founding", nm) in by_type_state
    has_d = ("fall", nm) in by_type_state
    if not has_f:
        err(f"EVENTS important state {nm} ({s['start']}..{s['end']}) has no founding event")
    if not has_d and nm not in NO_FALL_EVENT:
        err(f"EVENTS important state {nm} ({s['start']}..{s['end']}) has no fall event")
    if has_f:
        fy = by_type_state[("founding", nm)][0]
        if fy != s["start"]:
            warn(f"EVENTS founding year of {nm} is {fy}, merged start is {s['start']}")
    if has_d:
        dy = by_type_state[("fall", nm)][0]
        if dy != s["end"]:
            warn(f"EVENTS fall year of {nm} is {dy}, merged end is {s['end']}")

# ---------------------------------------------------------------- 3. merged vs all_states
# all_states rows are period slices: compare merged range vs union of same-name rows.
by_name_all = {}
for s in asts:
    by_name_all.setdefault(s["name"], []).append(s)
KNOWN_ABSENT_IN_ALL = {"西楚": "added to merged only on 2026-11-30; all_states never got it",
                        "汉": "added to merged only on 2026-11-30; all_states never got it"}
KNOWN_RANGE_NOTES = {
    "晋国": "merged end -403 (名存实亡) vs all_states slice end -476; full span -1033–-403 in merged.state_years (P4 2026-12-01: 终年取 -403，ruler table 截到烈公；静公 -376 见 notes）",
    "吴国": "merged end -473 (越灭吴) vs all_states slice end -476; period_03 has no 吴国续条 (known, REDUNDANT)",
    "越国": "merged end -306 (楚灭越通说) vs all_states union end -334; carry-forward ruling",
}
for s in mstates:
    nm = s["name"]
    rows = [a for a in by_name_all.get(nm, [])
            if a["start"] <= s["end"] and a["end"] >= s["start"]]
    if not rows:
        rows = by_name_all.get(nm, [])
    if not rows:
        if nm in KNOWN_ABSENT_IN_ALL:
            warn(f"RANGE {nm}: no all_states row ({KNOWN_ABSENT_IN_ALL[nm]})")
        else:
            err(f"RANGE {nm}: no all_states row")
        continue
    lo, hi = min(r["start"] for r in rows), max(r["end"] for r in rows)
    if (s["start"], s["end"]) != (lo, hi):
        msg = (f"RANGE {nm}: merged {s['start']}..{s['end']} vs all_states union {lo}..{hi}")
        if nm in KNOWN_RANGE_NOTES:
            warn(msg + f" -- known: {KNOWN_RANGE_NOTES[nm]}")
        else:
            warn(msg + " -- merged extends beyond / differs from all_states slices")
# merged state_years (full span) vs all_states notes
# P4 (2026-12-01): 晋终年取 -403；ruler table truncates at 烈公；notes cross-note 静公 -376.
s = next(x for x in mstates if x["merged_key"] == "晋国")
if s.get("state_years") != [-1033, -403]:
    err(f"RANGE 晋国 state_years {s.get('state_years')} != [-1033, -403]")
if s["start"] != -1033 or s["end"] != -403:
    err(f"RANGE 晋国 band must stay -1033..-403, got {s['start']}..{s['end']}")

# duplicates
keys = [s["merged_key"] for s in mstates]
if len(set(keys)) != len(keys):
    err("DUP duplicate merged_key")
triples = [(s["name"], s["start"], s["end"]) for s in asts]
if len(set(triples)) != len(triples):
    err("DUP duplicate (name,start,end) in all_states")

# ---------------------------------------------------------------- 4. rulers (read-only)
rkeys = set(rulers.keys())
imp_names = {s["name"] for s in imp}
missing = imp_names - rkeys
extra = rkeys - imp_names - {"note"} if isinstance(rulers, dict) else set()
if missing:
    err(f"RULERS important states without ruler table: {sorted(missing)}")
if extra:
    warn(f"RULERS tables for non-important states (info): {sorted(extra)}")
for s in imp:
    nm = s["name"]
    r = rulers.get(nm)
    if not isinstance(r, dict):
        continue
    sy = r.get("state_years")
    if sy:
        parsed = parse_state_years(sy)
        if parsed is None:
            warn(f"RULERS {nm} state_years unparsable: {sy!r}")
        elif parsed != (s["start"], s["end"]):
            warn(f"RULERS {nm} state_years {sy} vs merged {s['start']}..{s['end']} "
                 f"(full_rulers.json is the rulers agent's file)")
    # full-span cross-check (B15): merged.state_years vs rulers state_years
    msy = s.get("state_years")
    if msy and sy:
        parsed = parse_state_years(sy)
        if parsed and parsed != tuple(msy):
            warn(f"RULERS {nm} state_years {sy} vs merged full span {msy} "
                 f"(rulers agent pending: B15)")

# ---------------------------------------------------------------- 5. period files (read-only)
for pf in sorted(glob.glob(os.path.join(BASE, "dataset", "period_*.json"))):
    per = load(os.path.relpath(pf, BASE))
    for s in per["states"]:
        exact = [a for a in asts if (a["name"], a["start"], a["end"])
                 == (s["name"], s["start"], s["end"])]
        if not exact:
            warn(f"PERIOD {os.path.basename(pf)}: {s['name']} {s['start']}..{s['end']} "
                 f"has no exact all_states row (stale snapshot: start/end changed in all_states)")
            continue
        a = exact[0]
        if a["notes"] != s["notes"]:
            warn(f"PERIOD {os.path.basename(pf)}: {s['name']} notes differ from all_states (stale snapshot)")

# ---------------------------------------------------------------- 6. references
mnames = {s["name"] for s in mstates} | {s["merged_key"] for s in mstates}
for k in kys:
    for h in k.get("highlight", []):
        if h not in mnames:
            err(f"REF {k['year']}: highlight {h!r} not in merged_states")
    p = k.get("ruler_panel")
    if p is not None and p not in rulers:
        err(f"REF {k['year']}: ruler_panel {p!r} not in full_rulers.json")

# ---------------------------------------------------------------- 7. geometry pending (optional, slow: 185MB polygons)
if "--skip-polygons" not in sys.argv:
    try:
        polys = load("dataset/state_polygons.json")
        pkeys = {(s["name"], s["start"], s["end"]) for s in polys["states"]}
        for s in mstates:
            for u in s.get("polygons", {}).get("use", []):
                if tuple(u["source_key"]) not in pkeys:
                    warn(f"GEOM {s['merged_key']}: no state_polygons entry for source {u['source_key']} "
                         f"(applies_to {u['applies_to']}; geometry agent's queue)")
    except Exception as e:  # noqa: BLE001
        warn(f"GEOM polygons check skipped ({e})")

print()
for m in INFOS:
    print("INFO  " + m)
for m in WARNINGS:
    print("WARN  " + m)
for m in ERRORS:
    print("ERROR " + m)
print(f"\nRESULT: {len(ERRORS)} errors, {len(WARNINGS)} warnings")
sys.exit(1 if ERRORS else 0)
