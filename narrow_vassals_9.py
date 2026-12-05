"""Narrow the Eastern Zhou vassal states from 16 to the 9 main ones.

2026-11-30 user decision (12:39, option tap): only the main vassals
stay as important (timeline) states — 春秋五霸 + 战国七雄:
  齐、楚、燕、韩、赵、魏、秦、晋、宋  (9 kept)
The other 7 revert to map-only (map label only, no band/intro/panel):
  鲁、吴、越、郑、卫、陈、蔡

Edits (on top of the current files, NOT a revert of the backup):
  merged_states.json: 7 states kind important -> map-only;
    counts 59/345 -> 52/352. 吴 keeps its -473 end ruling (a data
    correction from add_dyn_vassals.py, historically correct per the
    dataset note; only its importance changes).
  full_events_verified.json: 9 key years deleted outright
    (-2000 越立, -1096 吴立, -806 郑立, -478 陈亡, -473 吴亡,
     -447 蔡亡, -375 郑亡, -306 越亡, -209 卫亡); -1046 and -256
    restored to their pre-vassal entries (from the .bak file);
    77 -> 68 key years, 117 -> 103 events, duration 313 -> 277 s.
  full_rulers.json: 7 ruler tables removed (59 -> 52 states).
Run: python3 narrow_vassals_9.py  (refuses to run twice)
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

REMOVE = ["鲁国", "吴国", "越国", "郑国", "卫国", "陈国", "蔡国"]
KEEP = ["齐国", "楚国", "燕国", "韩国", "赵国", "魏国", "秦国", "晋国", "宋国"]

# merged_key differs from display name only for the Warring States Wei.
KEY_OF = {"魏国": "魏国（战国）"}


def load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


# ---------------------------------------------------------------- merged
merged = load("merged_states.json")
by_key = {s["merged_key"]: s for s in merged["states"]}
for name in REMOVE:
    st = by_key[KEY_OF.get(name, name)]
    if st["kind"] == "important":
        st["kind"] = "map-only"
        st.setdefault("notes", []).append(
            "2026-11-30 诸侯国收窄裁定：只留主要的9个诸侯国（春秋五霸+战国七雄）"
            "进时间轴，本国退回地图-only（只在地图上标注，不进时间轴、不介绍、"
            "无君主表）。")
    else:
        assert st["kind"] == "map-only", f"{name} kind is {st['kind']}"
for name in KEEP:
    st = by_key[KEY_OF.get(name, name)]
    assert st["kind"] == "important", f"{name} kind is {st['kind']}"
c = merged["counts"]
if c["important_in_range"] == 59:
    assert c["map_only_in_range"] == 345
    c["important_in_range"] = 52
    c["map_only_in_range"] = 352
else:
    assert c["important_in_range"] == 52 and c["map_only_in_range"] == 352
save("merged_states.json", merged)
print("[merged] 7 vassals -> map-only; counts 59/345 -> 52/352 "
      "(吴 keeps -473 end ruling)")


# ---------------------------------------------------------------- events
ev = load("full_events_verified.json")
bak = load("full_events_verified.json.bak_before_dyn_vassal")
bak_by_year = {k["year"]: k for k in bak["key_years"]}
key_years = ev["key_years"]
assert len(key_years) == 77, len(key_years)

DELETE_YEARS = {-2000, -1096, -806, -478, -473, -447, -375, -306, -209}
by_year = {k["year"]: k for k in key_years}
for y in DELETE_YEARS:
    k = by_year[y]
    # every event in a deleted year must involve only removed states
    for e in k["events"]:
        assert e["state"] in REMOVE, f"{y}: {e} is not a removed state"
    assert all(h in REMOVE or h in ("楚国", "韩国", "越国", "秦朝")
               for h in k["highlight"]), f"{y}: unexpected highlight"
    # -473's highlight includes 越国 (conqueror, removed) — fine;
    # -478/-447/-375 highlights include kept conquerors 楚国/韩国 —
    # the whole year still goes (its only event is the removed fall).
    key_years.remove(k)

# -1046: keep the backup entry but ADD BACK the founding events of
# the three kept vassals (齐/楚/燕 were not important pre-vassal, so
# the backup lacks them); drop only 卫/陈/蔡/鲁.
# -256: verbatim backup (its only removed event is 鲁 fall).
cur1046 = by_year[-1046]
orig1046 = bak_by_year[-1046]
assert cur1046["year"] == orig1046["year"]
kept_foundings = [e for e in cur1046["events"]
                  if e["type"] == "founding"
                  and e["state"] in ("齐国", "楚国", "燕国")]
assert [e["state"] for e in kept_foundings] == ["齐国", "楚国", "燕国"]
new1046 = dict(orig1046)
new1046["events"] = orig1046["events"] + kept_foundings
new1046["intro"] = "公元前1046年周武王灭商朝，建立西周，分封齐楚燕"
new1046["highlight"] = ["商朝", "西周", "齐国", "楚国", "燕国"]
new1046["notes"] = ("Case B：周武王灭商（牧野之战）同年建立西周，并分封诸侯："
                    "姜尚封齐、熊绎封楚、召公奭封燕。同年3个建国事件，介绍合写一行。")
idx = key_years.index(cur1046)
key_years[idx] = new1046

cur256 = by_year[-256]
orig256 = bak_by_year[-256]
assert cur256["year"] == orig256["year"]
idx = key_years.index(cur256)
key_years[idx] = orig256

key_years.sort(key=lambda k: k["year"])
assert len(key_years) == 68, len(key_years)
n_ev = sum(len(k["events"]) for k in key_years)
assert n_ev == 103, n_ev
# no remaining reference to removed states anywhere in the events file
blob = json.dumps(key_years, ensure_ascii=False)
for name in REMOVE:
    assert name not in blob, f"removed state {name} still in events file"
ev["scope"] = {"start": -2600, "end": 1912, "key_years": 68, "events": 103,
               "duration_seconds": 68 * 4 + 5,
               "rule": "每关键年份一段，每段4秒；片头5秒另计。介绍与君主表规则见 RULES.md §6。"}
save("full_events_verified.json", ev)
print("[events] key years 77 -> 68, events 117 -> 103; "
      "deleted years: " + ", ".join(str(y) for y in sorted(DELETE_YEARS)) +
      "; -1046/-256 restored from backup")


# ---------------------------------------------------------------- rulers
rulers_data = load("full_rulers.json")
rulers = rulers_data["rulers"]
assert len(rulers) == 59, len(rulers)
for name in REMOVE:
    assert name in rulers, f"{name} missing from rulers"
    del rulers[name]
for name in KEEP:
    assert name in rulers, f"{name} missing from rulers"
assert len(rulers) == 52, len(rulers)
save("full_rulers.json", rulers_data)
print("[rulers] 59 -> 52 states (7 tables removed)")
print("DONE narrow_vassals_9.py")
