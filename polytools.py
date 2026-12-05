#!/usr/bin/env python3
"""Memory-light surgical editor for dataset/state_polygons.json.

The file is a ~200MB SINGLE-LINE JSON object:
  {"total": N, "states": [{name, start, end, kind, geometry, changes, note}, ...]}
Full json.load() of it costs ~1.5-2GB RAM and must NOT be run by several
agents in parallel. This module never parses the whole file: it reads the
raw text (200MB str, cheap), locates one state entry by byte offset with
brace matching, json.loads() only that entry, and splices text back.

Usage (patch scripts import this module):
    import polytools as pt
    # find entries for a state (optionally disambiguate by start/end)
    hits = pt.find_entries("dataset/state_polygons.json", "卫国")
    # hits: list of (byte_start, byte_end, entry_dict)
    entry = hits[0][2]
    entry["end"] = -209
    pt.replace_entry("dataset/state_polygons.json", hits[0], entry)
    # append a brand-new state entry
    pt.append_entry("dataset/state_polygons.json", new_entry_dict)
    # delete a state entry
    pt.delete_entry("dataset/state_polygons.json", hits[0])

Rules for patch scripts using this module:
- Always work on a COPY first (e.g. /tmp/<group>/state_polygons.json),
  verify the copy parses as JSON and the target entry changed as intended,
  then let the coordinator apply the same script to the live file.
- After any edit, run: python3 -c "import json; d=json.load(open(path));
  print(d['total'], len(d['states']))" on the copy to confirm it still parses
  (a single full load is fine when run ONE process at a time).
- Keep "total" in sync with len(states) when appending/deleting.
- Entry dicts must keep the exact key set the file uses:
  {name, start, end, kind, geometry, changes, note}.
  geometry is a GeoJSON dict or None; changes is a list of {year, geometry}
  (check the target entry's own shape before editing).
- NEVER hand-edit coordinates. Geometry edits must come from shapely ops
  over county/province features (see bigfix_lib.py) or from build_polygons.py
  output for the same state.
"""
import json
import os
import re

STATES_RE = re.compile(r'"states":\s*\[')


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _brace_match(text, open_idx):
    """Return index just past the '}' matching the '{' at open_idx."""
    depth = 0
    in_str = False
    esc = False
    for i in range(open_idx, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("unbalanced braces from offset %d" % open_idx)


def find_entries(path, name, start=None, end=None):
    """Find state entries by exact name (optionally start/end).

    Returns list of (byte_start, byte_end, entry_dict), in file order.
    byte_start/end delimit the entry's JSON object text (excluding the
    surrounding ',' separators).
    """
    text = _read(path)
    # Entries begin with {"name": "<name>", — anchor on that exact pattern.
    pat = re.compile(r'\{"name":\s*' + re.escape(json.dumps(name, ensure_ascii=False)))
    hits = []
    for m in pat.finditer(text):
        open_idx = m.start()
        close_idx = _brace_match(text, open_idx)
        entry = json.loads(text[open_idx:close_idx])
        if entry.get("name") != name:
            continue
        if start is not None and entry.get("start") != start:
            continue
        if end is not None and entry.get("end") != end:
            continue
        hits.append((open_idx, close_idx, entry))
    return hits


def replace_entry(path, hit, new_entry):
    """Replace the entry at hit (from find_entries) with new_entry dict."""
    start, end, _ = hit
    text = _read(path)
    new_text = json.dumps(new_entry, ensure_ascii=False)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text[:start] + new_text + text[end:])


def append_entry(path, new_entry):
    """Append a new state entry at the end of the states array.

    Also bumps "total" by 1. The new entry must have a unique (name, start).
    """
    text = _read(path)
    m = STATES_RE.search(text)
    if not m:
        raise ValueError("states array not found")
    # Find the matching ']' of the states array: scan from the '['.
    i = m.end() - 1  # position of '['
    depth = 0
    in_str = False
    esc = False
    close_bracket = None
    for j in range(i, len(text)):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                close_bracket = j
                break
    if close_bracket is None:
        raise ValueError("states array closing bracket not found")
    insert = ", " + json.dumps(new_entry, ensure_ascii=False)
    text = text[:close_bracket] + insert + text[close_bracket:]
    # Bump "total".
    tm = re.search(r'"total":\s*(\d+)', text)
    if not tm:
        raise ValueError("total field not found")
    total = int(tm.group(1))
    text = text[: tm.start(1)] + str(total + 1) + text[tm.end(1):]
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def delete_entry(path, hit):
    """Delete the entry at hit (from find_entries). Bumps "total" down by 1."""
    start, end, _ = hit
    text = _read(path)
    # Remove one adjacent comma: prefer the comma before the entry.
    before = text[:start]
    after = text[end:]
    if before.rstrip().endswith(","):
        cut = before.rstrip()
        before = cut[: cut.rfind(",")]
        # keep any whitespace that followed the comma? The file is single-line
        # with ", " separators; dropping the comma + preceding space is fine
        # as long as JSON stays valid. Simpler: drop comma, keep rest.
        new_text = before + after
    elif after.lstrip().startswith(","):
        idx = after.index(",")
        new_text = before + after[idx + 1:]
    else:
        new_text = before + after
    tm = re.search(r'"total":\s*(\d+)', new_text)
    if not tm:
        raise ValueError("total field not found")
    total = int(tm.group(1))
    new_text = new_text[: tm.start(1)] + str(total - 1) + new_text[tm.end(1):]
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)


def check_parses(path):
    """Full parse check (run ONE process at a time). Returns (total, n_states)."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    assert d["total"] == len(d["states"]), "total %s != len(states) %s" % (
        d["total"], len(d["states"]))
    return d["total"], len(d["states"])
