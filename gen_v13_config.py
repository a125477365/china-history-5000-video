"""Build trial_threekingdoms_v13_config.json from the v12 config.

v13 changes (user 2026-11-29 11:17): v12 covered the foundings of all
13 important states but was MISSING the falls of three of them that
fall inside the trial range (220-420). Apply the fall rule to ALL
three (举一反三 — v12 only added the falls the user had named):
- 394 前秦 fell, destroyed by 后秦 (existing important state, Case A):
  "公元394年，后秦灭前秦", highlight [后秦, 前秦], rulers 后秦.
- 407 后燕 fell, destroyed by 冯跋 who founded 北燕 the same year
  (北燕 is MAP-ONLY, no ruler panel): "公元407年，冯跋灭后燕",
  highlight [后燕, 北燕], rulers 后燕 (the fallen state's own panel
  as the closing summary — the conqueror 北燕 has no panel; this is
  a documented exception to the "panel shows the conqueror" rule).
- 417 后秦 fell, destroyed by 东晋 (existing important state, Case A):
  "公元417年，东晋灭后秦", highlight [东晋, 后秦], rulers 东晋.
The 386->420 segment splits into 386->394, 394->407, 407->417,
417->420. 22 events / 21 segments. Colours, lanes, regions, control
and dimming are UNCHANGED from v12 (no palette re-run).
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "trial_threekingdoms_v12_config.json"),
          encoding="utf-8") as f:
    cfg = json.load(f)

cfg["name"] = "trial_threekingdoms_v13"
cfg["output"] = "trial_threekingdoms_v13.mp4"
cfg["preview"] = "trial_threekingdoms_v13_preview.mp4"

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
    {"year": 394, "lines": ["公元394年", "后秦灭前秦"],
     "highlight_states": ["后秦", "前秦"]},
    {"year": 407, "lines": ["公元407年", "冯跋灭后燕"],
     "highlight_states": ["后燕", "北燕"]},
    {"year": 417, "lines": ["公元417年", "东晋灭后秦"],
     "highlight_states": ["东晋", "后秦"]},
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
    {"start": 386, "end": 394, "event_year": 386, "rulers": "北魏"},
    {"start": 394, "end": 407, "event_year": 394, "rulers": "后秦"},
    {"start": 407, "end": 417, "event_year": 407, "rulers": "后燕"},
    {"start": 417, "end": 420, "event_year": 417, "rulers": "东晋"},
]

cfg.pop("_rules_v12", None)
cfg["_rules_v13"] = {
    "fall_completion": "every fall of a timeline state inside the "
                       "range gets an event (v13 adds the three v12 "
                       "missed: 394 后秦灭前秦 (Case A), 407 冯跋灭后燕 "
                       "(conqueror 北燕 is map-only), 417 东晋灭后秦 "
                       "(Case A)). After v13 every one of the 13 "
                       "important states has BOTH a founding and a "
                       "fall event inside 220-420, except 刘宋 (falls "
                       "479) and 北魏 (falls 534), both outside range.",
    "fall_407_exception": "407's conqueror 北燕 is map-only and has "
                          "no ruler panel, so the panel shows the "
                          "FALLEN state's own rulers (后燕， 4 emperors) "
                          "as the closing summary — the only exception "
                          "to the 'panel shows the conqueror' rule. "
                          "Highlight still names both parties "
                          "[后燕, 北燕].",
    "unchanged_from_v12": "equal heights, geographic stacking, "
                          "per-piece labels, transparent ruler panel, "
                          "fixed triangle x=960, 1yr=10px, DIM_ALPHA "
                          "180, v12 colour assignment (no palette "
                          "re-run); 304 前赵-above-西晋 stacking kept "
                          "(central-dynasty override still undecided).",
}

with open(os.path.join(BASE, "trial_threekingdoms_v13_config.json"),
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
