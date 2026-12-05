#!/usr/bin/env python3
"""Resolve every key_county in new_entries_geometry_spec.json with the
complete county source (counties/: 2840 districts + 363 cities)."""
import json, sys
sys.path.insert(0, "/home/hatch/workspace/vibe-knowledge/china-history-5000")
from bigfix_lib import admin_geom, county_by_name

spec = json.load(open("/home/hatch/workspace/vibe-knowledge/china-history-5000/new_entries_geometry_spec.json"))
PREFIX_HINT = {"城关区": "62"}  # 秦（薛举/薛仁杲）: 兰州城关区 620102, not 拉萨 540102
for e in spec["entries"]:
    bad = []
    for nm in e["key_counties"]:
        try:
            if nm in PREFIX_HINT:
                county_by_name(nm, PREFIX_HINT[nm])
            else:
                admin_geom(nm)
        except Exception as ex:
            bad.append((nm, str(ex)[:100]))
    if bad:
        print(f"{e['name']}: UNRESOLVED {len(bad)}/{len(e['key_counties'])}:")
        for nm, why in bad:
            print(f"   {nm}: {why}")
    else:
        print(f"{e['name']}: all {len(e['key_counties'])} resolve OK")
