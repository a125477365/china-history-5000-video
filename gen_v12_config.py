"""Build trial_threekingdoms_v12_config.json from the v11 config.

v12 changes (user 2026-11-29):
- Issue 1 (highlight): highlight_states = exactly the parties named in
  the intro (founding 1, conquest/fall/battle 2). Fix 311 (+前赵）,
  263/280/316/420 (+victim/new-state second party).
- Issue 2 (falls): add 329 后赵灭前赵 (Case A) and 370 前秦灭前燕
  (Case A); rewrite 351 and 265 as Case B (new state founded the same
  year the old one fell). 19 events / 18 segments.
- Issue 3 (succession colours): handled in the engine (temporal
  adjacency edges, gap <= 30y); the config's lanes/colours are
  unchanged (the engine reassigns colours itself).
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "trial_threekingdoms_v11_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v12"
cfg["output"] = "trial_threekingdoms_v12.mp4"
cfg["preview"] = "trial_threekingdoms_v12_preview.mp4"

cfg["events"] = [
    {"year": 220, "lines": ["公元220年", "曹丕建立魏"],
     "highlight_states": ["魏"]},
    {"year": 221, "lines": ["公元221年", "刘备建立蜀汉"],
     "highlight_states": ["蜀"]},
    {"year": 229, "lines": ["公元229年", "孙权建立东吴"],
     "highlight_states": ["吴"]},
    {"year": 263, "lines": ["公元263年", "魏灭蜀汉"],
     "highlight_states": ["魏", "蜀"]},
    {"year": 265, "lines": ["公元265年", "司马炎建立西晋，魏亡"],
     "highlight_states": ["西晋", "魏"]},
    {"year": 280, "lines": ["公元280年", "西晋灭吴，天下统一"],
     "highlight_states": ["西晋", "吴"]},
    {"year": 304, "lines": ["公元304年", "刘渊建立前赵"],
     "highlight_states": ["前赵"]},
    {"year": 311, "lines": ["公元311年", "洛阳陷落，西晋危"],
     "highlight_states": ["前赵", "西晋"]},
    {"year": 316, "lines": ["公元316年", "前赵灭西晋"],
     "highlight_states": ["前赵", "西晋"]},
    {"year": 317, "lines": ["公元317年", "司马睿建立东晋"],
     "highlight_states": ["东晋"]},
    {"year": 319, "lines": ["公元319年", "石勒建立后赵"],
     "highlight_states": ["后赵"]},
    {"year": 329, "lines": ["公元329年", "后赵灭前赵"],
     "highlight_states": ["后赵", "前赵"]},
    {"year": 337, "lines": ["公元337年", "慕容皝建立前燕"],
     "highlight_states": ["前燕"]},
    {"year": 351, "lines": ["公元351年", "苻健建立前秦，后赵灭亡"],
     "highlight_states": ["前秦", "后赵"]},
    {"year": 370, "lines": ["公元370年", "前秦灭前燕"],
     "highlight_states": ["前秦", "前燕"]},
    {"year": 383, "lines": ["公元383年", "淝水之战，东晋胜前秦"],
     "highlight_states": ["东晋", "前秦"]},
    {"year": 384, "lines": ["公元384年", "慕容垂建立后燕、姚苌建立后秦"],
     "highlight_states": ["后燕", "后秦"]},
    {"year": 386, "lines": ["公元386年", "拓跋珪建立北魏"],
     "highlight_states": ["北魏"]},
    {"year": 420, "lines": ["公元420年", "刘裕建立刘宋，东晋亡"],
     "highlight_states": ["刘宋", "东晋"]},
]

cfg["segments"] = [
    {"start": 220, "end": 221, "event_year": 220, "rulers": "魏"},
    {"start": 221, "end": 229, "event_year": 221, "rulers": "蜀"},
    {"start": 229, "end": 263, "event_year": 229, "rulers": "吴"},
    {"start": 263, "end": 265, "event_year": 263, "rulers": "魏"},
    {"start": 265, "end": 280, "event_year": 265, "rulers": "西晋"},
    {"start": 280, "end": 304, "event_year": 280, "rulers": "西晋"},
    {"start": 304, "end": 311, "event_year": 304, "rulers": "前赵"},
    {"start": 311, "end": 316, "event_year": 311, "rulers": "西晋"},
    {"start": 316, "end": 317, "event_year": 316, "rulers": "前赵"},
    {"start": 317, "end": 319, "event_year": 317, "rulers": "东晋"},
    {"start": 319, "end": 329, "event_year": 319, "rulers": "后赵"},
    {"start": 329, "end": 337, "event_year": 329, "rulers": "后赵"},
    {"start": 337, "end": 351, "event_year": 337, "rulers": "前燕"},
    {"start": 351, "end": 370, "event_year": 351, "rulers": "前秦"},
    {"start": 370, "end": 383, "event_year": 370, "rulers": "前秦"},
    {"start": 383, "end": 384, "event_year": 383, "rulers": "东晋"},
    {"start": 384, "end": 386, "event_year": 384, "rulers": "后燕"},
    {"start": 386, "end": 420, "event_year": 386, "rulers": "北魏"},
]

cfg.pop("_rules_v11", None)
cfg["_rules_v12"] = {
    "intro": "every state on the timeline must have an intro event "
             "(13 important states all introduced)",
    "fall_event": "a fall event names the conqueror (\"X灭Y\") and the "
                  "ruler panel shows the CONQUEROR (e.g. 316 前赵灭西晋 "
                  "+ 前赵 panel); if the fall coincides with a NEW "
                  "state's founding the same year, intro is "
                  "\"X建立Z，Y灭亡\" + new-state panel (351 前秦/后赵， "
                  "265 西晋/魏）; every fall of a timeline state gets "
                  "an event (329 后赵灭前赵， 370 前秦灭前燕 added)",
    "battle_event": "a battle event ruler panel shows the WINNER "
                    "(e.g. 383 淝水之战 -> 东晋 panel)",
    "highlight": "highlight_states = exactly the parties named in the "
                 "intro: founding 1 state, conquest/fall/battle 2 "
                 "states (who fights whom); everything else is dimmed "
                 "(DIM_ALPHA 180 in the engine)",
    "band_heights": "EQUAL heights (120/n alive) — replaces v6/v7 "
                    "sqrt(area); area is shown on the map only",
    "colours": "v10 palette kept (concurrent states perceptually "
               "distinct, min dE00 25.0); v12 adds temporal-adjacency "
               "edges (one ends, the next starts within ~5y, plus the "
               "named pair 前秦/刘宋） so succession pairs also differ "
               "(e.g. 后赵/前秦）",
}

with open(os.path.join(BASE, "trial_threekingdoms_v12_config.json"),
          "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)

print(f"events: {len(cfg['events'])}, segments: {len(cfg['segments'])}")
# sanity: segments must chain start->end and every event_year must exist
ev_years = {e["year"] for e in cfg["events"]}
assert all(s["event_year"] in ev_years for s in cfg["segments"])
assert cfg["segments"][0]["start"] == cfg["year_start"]
for a, b in zip(cfg["segments"], cfg["segments"][1:]):
    assert a["end"] == b["start"], (a, b)
assert cfg["segments"][-1]["end"] == cfg["year_end"]
# every event must be a segment start (its own segment) or the hold year
seg_starts = {s["event_year"] for s in cfg["segments"]}
assert ev_years == seg_starts | {cfg["final_hold"]["event_year"]}, \
    (ev_years ^ (seg_starts | {cfg['final_hold']['event_year']}))
print("chain + event coverage OK; duration =",
      len(cfg["segments"]) * 4 + 4, "s =",
      (len(cfg["segments"]) * 4 + 4) * 24, "frames")
