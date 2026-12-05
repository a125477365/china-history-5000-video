#!/usr/bin/env python3
"""Fix-up: restore 辽 911/913 changes from backup.
The new-entries script deleted them (base == 913 geometry, so they looked
redundant). But merged_states.json keeps 913 as the governing change for
辽 [916,1125] and the task prescribes only the start rename (907->916).
Restoring both keeps polygons == original except start; 911 stays ignored
by merged, 913 stays governing. No-op for rendering (base == 913).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def main():
    data = load_polys()
    bak = json.load(open(os.path.join(BASE, "dataset",
                                      "state_polygons_pre_bigfix_merge.json"),
                         encoding="utf-8"))
    liao = get_entry(data, "辽", 916, 1125)
    assert not any(c["year"] in (911, 913) for c in liao["changes"])
    bak_liao = get_entry(bak, "辽", 907, 1125)
    for yr in (911, 913):
        g = change_geom(bak_liao, yr)
        set_change(liao, yr, g)
        print("restored 辽 %d: %.2f" % (yr, g.area))
    assert base_geom(liao).equals(change_geom(liao, 913)), "base != 913"
    print("辽 start=%d changes=%s base==913: True"
          % (liao["start"], [c["year"] for c in liao["changes"]]))
    save_polys(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
