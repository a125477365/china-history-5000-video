#!/usr/bin/env python3
"""Apply the 2026-12-01 big-fix batch (events + states agent).

Edits ONLY:
  full_events_verified.json
  merged_states.json
  dataset/all_states.json
Backups (*.bak_before_bigfix) were taken before running this script;
sha256 recorded in the completion report. Run: python3 apply_bigfix_events_states.py
Idempotent-ish: every replacement asserts the old value is present exactly
once (or the new value already present), so a second run fails loudly
instead of double-applying.
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))

def load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return json.load(f)

def save(name, data):
    with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")

def rep_once(text, old, new, where):
    assert text.count(old) == 1, f"{where}: expected old exactly once, got {text.count(old)}: {old!r}"
    return text.replace(old, new)

# ---------------------------------------------------------------- events
ev = load("full_events_verified.json")
kys = {k["year"]: k for k in ev["key_years"]}
assert len(ev["key_years"]) == 72 and sum(len(k["events"]) for k in ev["key_years"]) == 111

# B1: 1912 intro order (ROC founded 1912-01-01 before Qing abdication 1912-02-12)
k = kys[1912]
assert k["intro"] == "1912年清朝灭亡，中华民国建立"
k["intro"] = "1912年中华民国建立，清朝灭亡"

# B2: 辽 907 -> 916; 907 segment drops 辽; new 916 key year
k = kys[907]
assert k["intro"] == "907年朱温篡唐建立后梁，耶律阿保机即汗位"
assert [e["state"] for e in k["events"]] == ["唐朝", "后梁", "辽"]
k["intro"] = "907年朱温篡唐建立后梁"
k["events"] = [e for e in k["events"] if e["state"] != "辽"]
assert k["highlight"] == ["唐朝", "后梁", "辽"]
k["highlight"] = ["唐朝", "后梁"]
k["ruler_panel_note"] = "2事件同年：唐亡（朱温篡唐）+后梁立。君主表用与灭国关联的新国家后梁。（辽改916年建国，见916段。）"
k["notes"] = ("数据集唐朝notes：907年朱温篡唐，唐亡；后梁notes：907年朱温篡唐称帝。"
              "（辽改916年建国，见916段；本表原取907年耶律阿保机即汗位为始年，"
              "已按人教版七年级下册改取916年称帝建国。）")
i907 = next(i for i, ky in enumerate(ev["key_years"]) if ky["year"] == 907)
ev["key_years"].insert(i907 + 1, {
    "year": 916, "year_label": "916年",
    "events": [{"type": "founding", "state": "辽", "actor": "耶律阿保机"}],
    "intro": "916年耶律阿保机称帝，建立契丹国",
    "highlight": ["辽"], "ruler_panel": "辽", "ruler_panel_note": "",
    "notes": ("916年耶律阿保机称帝，建立契丹国（947年改国号辽）；918年定都上京临潢府。"
              "907年即汗位不是建国：人教版七年级下册《辽、西夏与北宋的并立》取916年建国；"
              "《中国历史纪年表》、维基“辽朝”同取916年。"),
})
kys = {k["year"]: k for k in ev["key_years"]}

# B10: 汉 -202 fall event (only important state missing a fall event)
k = kys[-202]
assert [ (e["type"], e["state"]) for e in k["events"]] == [("fall", "西楚"), ("founding", "西汉")]
k["events"].insert(1, {"type": "fall", "state": "汉", "actor": "刘邦"})
k["notes"] += "汉（-206..-202）于刘邦称帝同年改称西汉（与1271年大蒙古国改称元同例，补fall汉事件）。"

# B11: -771 highlight += 犬戎
k = kys[-771]
assert k["highlight"] == ["西周"]
k["highlight"] = ["西周", "犬戎"]

# B12: -223 破郢 -> 破寿春
k = kys[-223]
assert k["notes"] == "秦将王翦、蒙武破郢，虏楚王负刍。"
k["notes"] = "秦将王翦、蒙武破寿春，虏楚王负刍（郢早在前278年已破；楚都自前241年迁寿春）。"

# B14: 23 intro order (刘玄称帝 23年二月 before 王莽被杀 23年九月)
k = kys[23]
assert k["intro"] == "23年绿林军攻入长安，新朝灭亡，刘玄称帝建立更始汉"
k["intro"] = "23年刘玄称帝建立更始汉，绿林军攻入长安，新朝灭亡"

# B22: 25 intro order (刘秀称帝 25年六月 before 赤眉入长安 25年九月); wording主体不变
k = kys[25]
assert k["intro"] == "25年赤眉军灭更始汉，刘秀建立东汉"
k["intro"] = "25年刘秀称帝建立东汉，赤眉军灭更始汉"

# B5: 384 地点注释
k = kys[384]
assert k["notes"] == "数据集：后燕384年慕容垂在中山称燕王；后秦384年姚苌在长安称秦王。"
k["notes"] = ("数据集：后燕384年慕容垂在荥阳称燕王（385年定都中山，386年称帝）；"
              "后秦384年姚苌在渭北称万年秦王，都北地（386年称帝于长安）。")

# B8: 557 北周注释（intro“建立北周”本身无误不动）
k = kys[557]
assert k["notes"] == "数据集梁notes：557年陈霸先代梁称帝；北周notes：557年宇文觉代西魏称帝。"
k["notes"] = "数据集梁notes：557年陈霸先代梁称帝；北周notes：557年宇文觉即天王位，建立北周（559年宇文毓改称皇帝）。"

# B20: -222 fall 代国（赵嘉）
k = kys[-222]
assert [(e["type"], e["state"]) for e in k["events"]] == [("fall", "燕国")]
k["events"].append({"type": "fall", "state": "代国（赵嘉）", "actor": "秦国"})
k["notes"] += "代国（赵嘉）-228..-222：赵嘉于前228年赵亡后奔代称王，前222年秦灭代（见 merged_states.json 代国（赵嘉）条目）。"

# B17: scope block -> measured values (73 key years / 113 events / 303 s)
assert len(ev["key_years"]) == 73
assert sum(len(k["events"]) for k in ev["key_years"]) == 113
for ky in ev["key_years"]:
    assert ky["intro"].startswith(ky["year_label"]), f'{ky["year"]}: intro lacks year_label prefix'
ev["scope"] = {
    "start": -2600, "end": 1912, "key_years": 73, "events": 113,
    "duration_seconds": 303,
    "rule": "每关键年份一段，每段4秒；片头5秒另计。介绍与君主表规则见 RULES.md §6。",
    "total_events": 113, "total_duration_s": 303,
    "important_states": 56, "banded_states": 55,
    "total_frames": 7272, "engine_frames": 7008,
    "opening_frames": 120, "closing_frames": 144,
}
save("full_events_verified.json", ev)
print("[events] key_years=73 events=113 duration=303s frames=7272")

# ---------------------------------------------------------------- merged
mg = load("merged_states.json")
states = mg["states"]
by_key = {s["merged_key"]: s for s in states}
assert len(states) == 425

def mnote(s, idx, old, new, where):
    s["notes"][idx] = rep_once(s["notes"][idx], old, new, where)

# B2: 辽 start 907 -> 916
s = by_key["辽"]
assert (s["start"], s["end"], s["intervals"]) == (907, 1125, [[907, 1125]])
s["start"] = 916
s["intervals"] = [[916, 1125]]
s["sources"][0]["start"] = 916
mnote(s, 0, "907年耶律阿保机即汗位，916年称帝建国（本表取907年为始年，916年称帝见此）",
      "907年耶律阿保机即汗位，916年称帝建国（本表取916年为始年，按人教版七年级下册《辽、西夏与北宋的并立》及《中国历史纪年表》；原取907年即汗位为始年的口径已废止）", "merged 辽 notes")
s["territory_map"]["source_rows"][0]["start"] = 916
u = s["polygons"]["use"][0]
assert u["source_key"] == ["辽", 907, 1125]  # polygon entry key stays (geometry agent owns state_polygons.json)
assert u["applies_to"] == [907, 1125] and u["changes_used"] == [911, 913, 926, 936, 938, 1038, 1115, 1122, 1123]
u["applies_to"] = [916, 1125]
u["changes_used"] = [913, 926, 936, 938, 1038, 1115, 1122, 1123]
u["changes_ignored"] = [911]  # 911 < new span start 916; governing change at 916 is 913

# B3: 吐谷浑 -> single interval [313,663]
s = by_key["吐谷浑"]
assert s["intervals"] == [[313, 371], [405, 663]]
s["intervals"] = [[313, 663]]
new_ruling = ("2026-12-01 大修批裁定：单区间 [313,663]。371年碎奚向前秦称臣（苻坚拜为安远将军、漒川侯），"
              "不是灭亡；王系连续无断，不存在372..404灭亡期，405年“复国”亦不存在。"
              "原两段区间裁定（VERIFICATION_FULL_VIDEO.md §7）作废。")
s["ruling"] = new_ruling
mnote(s, 1, "371年为前秦所灭，405年复国。",
      "371年碎奚向前秦称臣，非灭亡（王系连续，无灭亡期；2026-12-01大修批）。", "merged 吐谷浑 notes[1]")
assert s["notes"][5].startswith("裁定（VERIFICATION_FULL_VIDEO.md §7")
s["notes"][5] = "裁定：" + new_ruling
mnote(s, 6, "405年复国时疆域取329年变化值（405年变化与基底相同，属复述）。",
      "（405年所谓“复国”不存在，见裁定。）", "merged 吐谷浑 notes[6]")
assert s["notes"][7].strip() == "gap 372..404 不画（灭亡期）。"
del s["notes"][7]
s["territory_map"]["source_rows"][1]["note"] = rep_once(
    s["territory_map"]["source_rows"][1]["note"],
    "371 年为前秦所灭，405 年复国，疆域同前，见 changes。",
    "疆域同前，见 changes（371年称臣非灭亡，无断点）。", "merged 吐谷浑 territory_map note")
s["territory_map"]["coverage_note"] = "每段区间各有一行映射；吐谷浑已于2026-12-01大修批合并为单区间[313,663]，不再断档。"
s["polygons"]["combine"] = ("single interval [313,663]: use ONLY the (313..663) entry; "
                            "the (329..589) entry is superseded and must not be used.")
s["polygons"]["use"] = [{
    "source_key": ["吐谷浑", 313, 663], "applies_to": [313, 663],
    "role": "base (0.38 deg2) + changes 329 (44.35), 414 (47.13), 500 (89.33)",
    "changes_used": [329, 414, 500], "changes_ignored": []}]
s["polygons"]["notes"] = [
    "分期04条目 (329..589, base 72.14 deg2) 已废弃不用：其基底是审计前的极盛疆域，不是分期建国疆域；"
    "分期05条目 (313..663) 的分期时间线（base 0.38 -> 329年44.35 -> 414年47.13 -> 500年89.33）是已审计的版本。",
    "2026-12-01大修批：区间合并为单区间 [313,663]，372..404 不再断档；state_polygons.json 中 371/405 断点由几何 agent 核查"
    "（(313..663) 条目 changes 实测为 [329,414,500]，无 371/405 变化）。"]
mg["rulings_applied"] = [rep_once(r, "吐谷浑：两段区间 [313..371, 405..663]，372..404灭亡期不画。",
    "吐谷浑：单区间 [313,663]（2026-12-01 大修批：371年称臣非灭亡，372..404灭亡期不存在，原两段区间裁定作废）。",
    "merged rulings_applied") if "吐谷浑" in r else r for r in mg["rulings_applied"]]
mg["builder_notes"] = [rep_once(b,
    "两段区间的国家（吐谷浑、费国）在断档年份不画；越国 -333..-306 年沿用-476年变化的疆域（结转，见 polygons）。",
    "两段区间的国家（费国）在断档年份不画；吐谷浑已于2026-12-01大修批合并为单区间[313,663]，不再断档。"
    "越国 -333..-306 年沿用-476年变化的疆域（结转，见 polygons）。", "merged builder_notes")
    if "吐谷浑" in b else b for b in mg["builder_notes"]]

# B4: 高句丽 continuation 220-668 / 夫余 continuation 220-494
s = by_key["高句丽"]
assert (s["start"], s["end"], s["intervals"]) == (-37, 220, [[-37, 220]])
s["end"] = 668
s["intervals"] = [[-37, 220], [220, 668]]
s["sources"].append({"name": "高句丽", "start": 220, "end": 668,
                     "period_file": "continuation（续接条目，2026-12-01大修批）"})
s["notes"][0] = ("单一条目，无合并。前37年朱蒙建高句丽；续接条目 220..668：220年后仍存续，"
                 "668年为唐与新罗联军所灭（续接条目，2026-12-01大修批补；疆域沿用220年版，辽东+朝鲜半岛北部，"
                 "见 new_entries_geometry_spec.json；几何待几何 agent 补 state_polygons.json (高句丽,220,668)）")
s["notes"].append("续接条目（2026-12-01大修批）：220..668 区间为补录的续接部分，来源《吉林省政区沿革》、"
                  "维基“高句丽”（668年唐总章元年灭高句丽，设安东都护府）；原 notes“见period_04”但 period_04 无续条，"
                  "属自相矛盾的硬漏，现补。")
s["territory_map"]["coverage_note"] = "基底行覆盖 -37..220；续接行覆盖 220..668（待几何 agent 落 territory_map.json）。"
s["territory_map"]["source_rows"].append({
    "name": "高句丽", "start": 220, "source_entry_end": 668, "kind": "counties",
    "units": list(s["territory_map"]["source_rows"][0]["units"]),
    "note": "续接条目 220..668：疆域沿用220年版（辽东+朝鲜半岛北部）；平壤在今朝鲜，超出覆盖范围。几何待补。"})
s["polygons"]["combine"] = ("single entry + continuation: base + changes as-is for [-37,220]; "
                            "continuation [220,668] geometry pending.")
s["polygons"]["use"].append({
    "source_key": ["高句丽", 220, 668], "applies_to": [220, 668],
    "role": "continuation 220..668 — 几何待几何 agent 新建（见 new_entries_geometry_spec.json）",
    "changes_used": [], "changes_ignored": []})

s = by_key["夫余"]
assert (s["start"], s["end"], s["intervals"]) == (-200, 220, [[-200, 220]])
s["end"] = 494
s["intervals"] = [[-200, 220], [220, 494]]
s["sources"].append({"name": "夫余", "start": 220, "end": 494,
                     "period_file": "continuation（续接条目，2026-12-01大修批）"})
s["notes"][0] = ("单一条目，无合并。夫余立国年代不详，约战国末至西汉初（前200年左右）；"
                 "续接条目 220..494：220年后仍存续，494年为勿吉所灭（续接条目，2026-12-01大修批补；"
                 "疆域沿用220年版，吉林一带，见 new_entries_geometry_spec.json；"
                 "几何待几何 agent 补 state_polygons.json (夫余,220,494)）")
s["notes"].append("续接条目（2026-12-01大修批）：220..494 区间为补录的续接部分，来源吉林省政区沿革、开原市志、"
                  "维基“夫余”（493年为勿吉入侵年，494年为灭亡年）；原 notes“本表止于220年”但无续条，现补。")
s["territory_map"]["coverage_note"] = "基底行覆盖 -200..220；续接行覆盖 220..494（待几何 agent 落 territory_map.json）。"
s["territory_map"]["source_rows"].append({
    "name": "夫余", "start": 220, "source_entry_end": 494, "kind": "counties",
    "units": list(s["territory_map"]["source_rows"][0]["units"]),
    "note": "续接条目 220..494：疆域沿用220年版（吉林一带）。几何待补。"})
s["polygons"]["combine"] = ("single entry + continuation: base + changes as-is for [-200,220]; "
                            "continuation [220,494] geometry pending.")
s["polygons"]["use"].append({
    "source_key": ["夫余", 220, 494], "applies_to": [220, 494],
    "role": "continuation 220..494 — 几何待几何 agent 新建（见 new_entries_geometry_spec.json）",
    "changes_used": [], "changes_ignored": []})

# B5: 后燕 / 后秦 384 地点
s = by_key["后燕"]
mnote(s, 0, "384年慕容垂在中山称燕王，386年称帝，史称后燕。",
      "384年慕容垂在荥阳称燕王（385年定都中山，386年称帝），史称后燕。", "merged 后燕")
s = by_key["后秦"]
mnote(s, 0, "384年姚苌在长安称秦王，386年称帝，史称后秦。",
      "384年姚苌在渭北称万年秦王，都北地（386年称帝于长安），史称后秦。", "merged 后秦")

# B6: 东突厥 start 552 -> 583
s = by_key["东突厥"]
assert (s["start"], s["end"], s["intervals"]) == (552, 630, [[552, 630]])
s["start"] = 583
s["intervals"] = [[583, 630]]
s["founder"] = "沙钵略可汗（阿史那氏）"
s["sources"][0]["start"] = 583
mnote(s, 0, "552年土门击败柔然自立为伊利可汗；581年内战后东西分裂，603年正式分为东、西突厥；630年唐军李靖俘颉利可汗，东突厥灭亡。",
      "583年达头可汗正式称汗独立，东西突厥正式分裂（与西突厥同取583年）；630年唐军李靖俘颉利可汗，东突厥灭亡。",
      "merged 东突厥")
s["territory_map"]["source_rows"][0]["start"] = 583
u = s["polygons"]["use"][0]
assert u["source_key"] == ["东突厥", 552, 630] and u["changes_used"] == [555, 577, 581]
u["applies_to"] = [583, 630]
u["changes_used"] = [581]  # governing change at 583; 555/577 predate the span
u["changes_ignored"] = [555, 577]
s["polygons"]["notes"] = ["2026-12-01大修批：起点 552→583；applies_to 改为 [583,630]，"
                          "governing 变化为 581（changes_used [581]，555/577 已在跨度外，列入 changes_ignored）。"]

# B7: 前赵改国号 318 -> 319年六月
s = by_key["前赵"]
mnote(s, 0, "318年刘曜改国号为赵，史称前赵。",
      "318年刘曜称帝（国号汉），319年六月改国号为赵，史称前赵。", "merged 前赵")

# B8: 北周 557 即天王位、559 称帝（三处：notes + territory_map source_rows note + events 已改）
s = by_key["北周"]
mnote(s, 0, "557年宇文觉代西魏称帝，国号周，史称北周。",
      "557年宇文觉即天王位，建立北周（559年宇文毓改称皇帝），国号周，史称北周。", "merged 北周")
s["territory_map"]["source_rows"][0]["note"] = rep_once(
    s["territory_map"]["source_rows"][0]["note"], "宇文觉代西魏称帝，基底为西魏 554 年后的疆域",
    "宇文觉即天王位建立北周，基底为西魏 554 年后的疆域", "merged 北周 territory_map note")

# B9: 晋（李克用）灭燕 911 -> 913（911 不是关键年，只改注释）
s = by_key["晋"]
mnote(s, 0, "911年灭燕，923年在魏州称帝", "913年灭燕，923年在魏州称帝", "merged 晋")

# B13: 成家 24年蜀王 / 25年称帝
s = by_key["成家"]
mnote(s, 0, "25年公孙述自立为蜀王，26年称帝，国号成家；36年东汉大司马吴汉攻破成都，公孙述被杀，成家亡",
      "24年公孙述自立为蜀王，25年（建武元年）四月称帝，国号成家；36年东汉大司马吴汉攻破成都，公孙述被杀，成家亡",
      "merged 成家")

# B15: 晋国 state_years -1033–-376；色带终点 -403 不动（lanes 取 start/end）
s = by_key["晋国"]
assert (s["start"], s["end"]) == (-1033, -403)
s["state_years"] = [-1033, -376]
s["notes"].append("全史跨度 -1033–-376（名存实亡于-403，彻底灭亡于-376，晋静公被废；state_years 字段记全史跨度；"
                  "色带终点仍为 -403：territories.py 的 lanes 取 start/end，改 end 会动色带，故 start/end 不动；"
                  "full_rulers.json 晋国 state_years '-1033--403'→'-1033--376' 由君主表 agent 执行，本批未动该文件）。")

# B18: 匈奴注释统一为公元48年分裂
s = by_key["匈奴"]
mnote(s, 0, "前48年匈奴分裂为南、北匈奴（呼韩邪单于与郅支单于争立）",
      "公元48年匈奴分裂为南、北匈奴（日逐王比为南单于，蒲奴为北单于）", "merged 匈奴")

# B18+B19: 北匈奴
s = by_key["北匈奴"]
mnote(s, 0, "前48年匈奴分裂，蒲奴为北单于；91年东汉大将军窦宪、副校尉耿秉破北匈奴于稽落山，北单于逃走，西迁",
      "公元48年匈奴分裂，蒲奴为北单于；89年窦宪破北匈奴于稽落山，91年耿夔破北单于于金微山，北单于逃走，西迁",
      "merged 北匈奴")

# B18: 南匈奴
s = by_key["南匈奴"]
mnote(s, 0, "前48年匈奴分裂，比率部南下附汉，称南匈奴；216年曹操留呼厨泉单于于邺城，南匈奴分为左、右、南、北、中五部，单于制终结",
      "公元48年匈奴分裂，比率部南下附汉，称南匈奴；216年曹操留呼厨泉单于于邺城，南匈奴分为左、右、南、北、中五部，单于制终结",
      "merged 南匈奴")

# B20: 新增 代国（赵嘉）-228..-222（merged_key 带后缀，与拓跋代国区分）
dai = {
    "merged_key": "代国（赵嘉）", "name": "代国（赵嘉）", "start": -228, "end": -222,
    "intervals": [[-228, -222]], "kind": "map-only", "in_video_range": True,
    "founder": "赵嘉（代王嘉，赵悼襄王长子）", "capital": "代（今河北蔚县代王城一带）",
    "territory": "代地：今河北蔚县、阳原、怀安、涿鹿一带及山西代县、繁峙、灵丘一带（古代郡）",
    "territory_provinces": ["河北省", "山西省"], "region": "北",
    "sources": [{"name": "代国（赵嘉）", "start": -228, "end": -222,
                "period_file": "新增条目（2026-12-01大修批）"}],
    "notes": [
        "新增条目（2026-12-01大修批，VERIFICATION_REVIEW_EVENTS_STATES.md H-04）。前228年秦破邯郸，赵王迁被俘，赵亡；"
        "赵嘉率宗族数百人逃至代郡（今河北蔚县一带），被赵国众大夫拥立为代王，建立代国（纪元自前227年，代王嘉元年）。"
        "前222年秦将王贲先灭燕、再灭代，虏代王嘉，代亡，赵彻底灭亡。来源：中文维基“代国 (战国）”“代王嘉”；"
        "《史记·秦始皇本纪》《赵世家》。",
        "与拓跋代国（310–376，merged_key '代国'）同名不同实，分开计数，不合并；本条目 merged_key 为'代国（赵嘉）'以区分。",
        "疆域约数：代地，蔚县/代县一带（见 new_entries_geometry_spec.json）；"
        "几何待几何 agent 新建 state_polygons.json （代国（赵嘉）,-228,-222）条目。"],
    "ruling": "新增地图-only条目（用户2026-12-01大修批 B20：赵嘉 -228 年赵亡后奔代称王，-222 年秦灭代）。",
    "territory_map": {
        "coverage": "pending（几何待补）",
        "coverage_note": "新增映射行（不在原 territory_map.json 里）：counties 蔚县/代县一带，覆盖 -228..-222；待几何 agent 落 territory_map.json。",
        "source_rows": [{"name": "代国（赵嘉）", "start": -228, "source_entry_end": -222, "kind": "counties",
                        "units": ["蔚县", "阳原县", "怀安县", "涿鹿县", "代县", "繁峙县", "灵丘县", "广灵县", "浑源县"],
                        "note": "新增：古代郡，今河北蔚县一带及山西代县一带；约数，待几何 agent 核定。"}]},
    "polygons": {
        "combine": "single entry: base as-is (no changes) — 几何待新建。",
        "use": [{"source_key": ["代国（赵嘉）", -228, -222], "applies_to": [-228, -222],
                 "role": "base as-is — 几何待几何 agent 新建（见 new_entries_geometry_spec.json）",
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形待新建：dataset/state_polygons.json 新增条目 （代国（赵嘉）,-228,-222），备份后由几何 agent 合并。"]},
}
idx_zhao = next(i for i, st in enumerate(states) if st["merged_key"] == "赵国")
states.insert(idx_zhao + 1, dai)

# B21: 新增 北元 1368–1402（地图-only）
beiyuan = {
    "merged_key": "北元", "name": "北元", "start": 1368, "end": 1402,
    "intervals": [[1368, 1402]], "kind": "map-only", "in_video_range": True,
    "founder": "元顺帝妥懽帖睦尔（北逃）", "capital": "上都（开平，今内蒙古正蓝旗），后迁哈拉和林",
    "territory": "蒙古高原（今蒙古国全境及内蒙古北部一带）",
    "territory_provinces": ["内蒙古自治区"], "region": "北",
    "sources": [{"name": "北元", "start": 1368, "end": 1402,
                "period_file": "新增条目（2026-12-01大修批）"}],
    "notes": [
        "新增条目（2026-12-01大修批，教科书口径）。1368年明军攻占大都，元顺帝北逃蒙古高原，史称北元；"
        "1402年鬼力赤篡夺汗位，去元国号，北元灭亡（1402年为分期惯例，非政权灭亡年；蒙古政权本身延续更久）。"
        "来源：高中必修《中外历史纲要》上；中文维基“元朝”（“北元后主天元十年（1388年）去大元国号（一说1402年元臣鬼力赤篡位建鞑靼而去号），北元亡”）；"
        "《中国史纲·明朝的民族关系》。",
        "只地图标注，不进时间轴、不介绍、无君主表（用户2026-12-01定，教科书口径 1368–1402）。",
        "疆域约数：蒙古高原，沿用元朝 base 几何的蒙古部分（见 new_entries_geometry_spec.json）；"
        "主体在今蒙古国境内，境内仅内蒙古北部可作示意，几何待几何 agent 新建。"],
    "ruling": "新增地图-only条目（用户2026-12-01大修批 B21：按教科书口径 1368–1402）。",
    "territory_map": {
        "coverage": "pending（几何待补）",
        "coverage_note": "新增映射行（不在原 territory_map.json 里）：蒙古高原，覆盖 1368..1402；待几何 agent 落 territory_map.json。",
        "source_rows": [{"name": "北元", "start": 1368, "source_entry_end": 1402, "kind": "provinces",
                        "units": ["内蒙古自治区"],
                        "note": "新增：蒙古高原，主体在今蒙古国境内，超出覆盖范围；境内仅内蒙古北部示意，约数。"}]},
    "polygons": {
        "combine": "single entry: base as-is (no changes) — 几何待新建。",
        "use": [{"source_key": ["北元", 1368, 1402], "applies_to": [1368, 1402],
                 "role": "base as-is — 几何待几何 agent 新建（见 new_entries_geometry_spec.json）",
                 "changes_used": [], "changes_ignored": []}],
        "notes": ["多边形待新建：dataset/state_polygons.json 新增条目 （北元，1368,1402），疆域取元朝 base 几何的蒙古部分。"]},
}
idx_yuan = next(i for i, st in enumerate(states) if st["merged_key"] == "元（元朝）")
states.insert(idx_yuan + 1, beiyuan)

# counts (B17): 425 -> 427 rows; in range 408 -> 410; important 56 unchanged
assert len(states) == 427
in_range = [s for s in states if s.get("in_video_range")]
imp = [s for s in in_range if s["kind"] == "important"]
assert len(in_range) == 410 and len(imp) == 56
mg["counts"] = {"total": 427, "in_video_range_-2600_1912": 410,
                "important_in_range": 56, "map_only_in_range": 354,
                "out_of_range_after_1912": 17}
mg["counts_reconciliation"] = (
    "441条原始条目 - 21组合并 = 420个独立国家；+ 新增犬戎 1个 + 新增西楚、汉 2个 + 新增西周国、东周国 2个 = 425行。"
    "2026-12-01大修批：+ 代国（赵嘉）1个 + 北元 1个 = 427行；视频范围内（start<=1912）410行 = 56重要 + 354地图-only；"
    "范围外（1912年之后建立）17行，全部地图-only。原口径 403 = 420 - 17；新口径 410 = 403 + 犬戎 + 西楚 + 汉 + 西周国 + 东周国 + 代国（赵嘉） + 北元。"
    "同名不同实（元、魏国、代国）各计2行，已含在总数内，不合并。更始汉（23-25）由地图-only改为重要国家"
    "（用户2026-11-30定，填23-24年空档），总数不变。太平天国（1851-1864）由地图-only改为重要国家（用户2026-12-01定），总数不变。"
    "高句丽/夫余为续接区间（行数不变，end 延至 668/494）。")
save("merged_states.json", mg)
print("[merged] rows=427 in_range=410 important=56 map_only=354")

# ---------------------------------------------------------------- all_states
al = load("dataset/all_states.json")
asts = al["states"]
assert len(asts) == 443

def find_all(name, start=None):
    hits = [(i, s) for i, s in enumerate(asts) if s["name"] == name and (start is None or s["start"] == start)]
    assert len(hits) == 1, f"all_states {name} start={start}: {len(hits)} hits"
    return hits[0]

def anote(s, old, new, where):
    s["notes"] = rep_once(s["notes"], old, new, where)

# B2: 辽
_, s = find_all("辽")
assert (s["start"], s["end"]) == (907, 1125)
s["start"] = 916
anote(s, "907年耶律阿保机即汗位，916年称帝建国（本表取907年为始年，916年称帝见此）",
      "907年耶律阿保机即汗位，916年称帝建国（本表取916年为始年，按人教版七年级下册；原取907年即汗位为始年的口径已废止）",
      "all_states 辽")

# B3: 吐谷浑 period_04 row (329..589)
_, s = find_all("吐谷浑", 329)
anote(s, "371年为前秦所灭，405年复国。",
      "371年碎奚向前秦称臣，非灭亡（王系连续，无灭亡期；2026-12-01大修批）。", "all_states 吐谷浑329")

# B4: 高句丽 / 夫余 continuation rows
i, s = find_all("高句丽")
asts.insert(i + 1, {
    "name": "高句丽", "start": 220, "end": 668, "founder": "朱蒙（东明王）",
    "capital": "国内城（今吉林集安市；后迁平壤）",
    "territory": "今吉林、辽宁东部、朝鲜半岛北部",
    "territory_provinces": ["吉林省", "辽宁省"], "region": "东北",
    "notes": "续接条目（2026-12-01大修批）：接本表 period_03 条目（-37..220）。220年后高句丽仍存续，"
              "668年为唐与新罗联军所灭，设安东都护府。来源：《吉林省政区沿革》、维基“高句丽”。"
              "疆域沿用220年版（辽东+朝鲜半岛北部），几何见 new_entries_geometry_spec.json。"})
i, s = find_all("夫余")
asts.insert(i + 1, {
    "name": "夫余", "start": 220, "end": 494, "founder": "夫余王",
    "capital": "今吉林长春市农安县（夫余城）",
    "territory": "今吉林、黑龙江南部",
    "territory_provinces": ["吉林省", "黑龙江省"], "region": "东北",
    "notes": "续接条目（2026-12-01大修批）：接本表 period_03 条目（-200..220）。220年后夫余仍存续，"
              "494年为勿吉所灭（493年为勿吉入侵年，494年为灭亡年）。来源：吉林省政区沿革、开原市志、维基“夫余”。"
              "疆域沿用220年版（吉林一带），几何见 new_entries_geometry_spec.json。"})
# B5: 后燕 / 后秦
_, s = find_all("后燕")
anote(s, "384年慕容垂在中山称燕王", "384年慕容垂在荥阳称燕王（385年定都中山，386年称帝）", "all_states 后燕")
_, s = find_all("后秦")
anote(s, "384年姚苌在长安称秦王", "384年姚苌在渭北称万年秦王，都北地（386年称帝于长安）", "all_states 后秦")

# B6: 东突厥
_, s = find_all("东突厥")
assert (s["start"], s["end"]) == (552, 630)
s["start"] = 583
s["founder"] = "沙钵略可汗（阿史那氏）"
anote(s, "552年土门击败柔然自立为伊利可汗；581年内战后东西分裂，603年正式分为东、西突厥；630年唐军李靖俘颉利可汗，东突厥灭亡。",
      "583年达头可汗正式称汗独立，东西突厥正式分裂（与西突厥同取583年）；630年唐军李靖俘颉利可汗，东突厥灭亡。",
      "all_states 东突厥")

# B7: 前赵
_, s = find_all("前赵")
anote(s, "318年刘曜改国号为赵", "318年刘曜称帝（国号汉），319年六月改国号为赵", "all_states 前赵")

# B8: 北周
_, s = find_all("北周")
anote(s, "557年宇文觉代西魏称帝", "557年宇文觉即天王位，建立北周（559年宇文毓改称皇帝）", "all_states 北周")

# B9: 晋（李克用）911 -> 913
_, s = find_all("晋")
anote(s, "911年灭燕", "913年灭燕", "all_states 晋")

# B12: 楚国 period_02 row 破郢 -> 破寿春（两行同名同 start，以 end -476 区分）
_chu = [(i, s) for i, s in enumerate(asts) if s["name"] == "楚国" and s["end"] == -476]
assert len(_chu) == 1
_, s = _chu[0]
anote(s, "前223年秦将王翦、蒙武破郢，虏楚王负刍，楚亡于秦。",
      "前223年秦将王翦、蒙武破寿春，虏楚王负刍，楚亡于秦（郢早在前278年已破；楚都自前241年迁寿春）。",
      "all_states 楚国-1046")

# B13: 成家
_, s = find_all("成家")
anote(s, "25年公孙述自立为蜀王，26年称帝，国号成家",
      "24年公孙述自立为蜀王，25年（建武元年）四月称帝，国号成家", "all_states 成家")

# B15: 晋国（all_states 行是 period_02 切片 -1033..-476，起止不动；补全史跨度说明）
_, s = find_all("晋国")
assert (s["start"], s["end"]) == (-1033, -476)
s["notes"] += "（全史跨度 -1033–-376；色带终点取 -403 名存实亡，见 merged_states.json 晋国 state_years 字段。）"

# B16: 犬戎（新增；插在西周条目后，period_02 分组内）
i, _ = find_all("西周")
asts.insert(i + 1, {
    "name": "犬戎", "start": -771, "end": -771, "founder": "犬戎部族（首领名不详）",
    "capital": "无固定都城（游牧部族，活动于泾渭一带）",
    "territory": "今陕西泾渭一带：泾阳、淳化、旬邑、长武、彬州、永寿、礼泉、乾县、麟游、三原一带（泾河、渭河北岸）",
    "territory_provinces": ["陕西省"], "region": "西北",
    "notes": "新增条目（2026-12-01大修批，VERIFICATION_REVIEW_EVENTS_STATES.md X-02）：西周的灭国者，前771年攻破镐京（见西周 notes）。"
              "疆域约数：10县拼成，1.03平方度（沿用 merged_states.json / state_polygons.json 已有几何）。"
              "start=end=-771：仅-771一年有文献确证，不虚构更宽的存续跨度。"
              "甲骨文犬方（-1250..-1046）是同一族群的早期条目，两者分开计数，不合并。"})

# B18: 匈奴
_, s = find_all("匈奴")
anote(s, "前48年匈奴分裂为南、北匈奴（呼韩邪单于与郅支单于争立）",
      "公元48年匈奴分裂为南、北匈奴（日逐王比为南单于，蒲奴为北单于）", "all_states 匈奴")
_, s = find_all("北匈奴")
anote(s, "前48年匈奴分裂，蒲奴为北单于；91年东汉大将军窦宪、副校尉耿秉破北匈奴于稽落山，北单于逃走，西迁",
      "公元48年匈奴分裂，蒲奴为北单于；89年窦宪破北匈奴于稽落山，91年耿夔破北单于于金微山，北单于逃走，西迁",
      "all_states 北匈奴")
_, s = find_all("南匈奴")
anote(s, "前48年匈奴分裂，比率部南下附汉",
      "公元48年匈奴分裂，比率部南下附汉", "all_states 南匈奴")

# B20: 代国（赵嘉）新增 + 赵国终年 -222 -> -228（H-04 第1项）
i, s = find_all("赵国")
assert (s["start"], s["end"]) == (-403, -222)
s["end"] = -228
anote(s, "前222年秦灭赵，赵王迁被俘",
      "前228年秦灭赵，赵王迁被俘；赵嘉逃代自立为代王，至前222年秦灭代", "all_states 赵国")
asts.insert(i + 1, {
    "name": "代国（赵嘉）", "start": -228, "end": -222,
    "founder": "赵嘉（代王嘉，赵悼襄王长子）", "capital": "代（今河北蔚县代王城一带）",
    "territory": "代地：今河北蔚县、阳原、怀安、涿鹿一带及山西代县、繁峙、灵丘一带（古代郡）",
    "territory_provinces": ["河北省", "山西省"], "region": "北",
    "notes": "新增条目（2026-12-01大修批，H-04）。前228年秦破邯郸，赵王迁被俘，赵亡；"
              "赵嘉率宗族数百人逃至代郡（今河北蔚县一带），被赵国众大夫拥立为代王，建立代国（纪元自前227年）。"
              "前222年秦将王贲先灭燕、再灭代，虏代王嘉，代亡，赵彻底灭亡。来源：中文维基“代国 (战国）”“代王嘉”；"
              "《史记·秦始皇本纪》。与拓跋代国（310–376）同名不同实，分开计数。"
              "疆域约数：代地，蔚县/代县一带（见 new_entries_geometry_spec.json）。"})

# B21: 北元新增（插在元 1271–1368 条目后）
i, s = find_all("元", 1271)
asts.insert(i + 1, {
    "name": "北元", "start": 1368, "end": 1402,
    "founder": "元顺帝妥懽帖睦尔（北逃）", "capital": "上都（开平，今内蒙古正蓝旗），后迁哈拉和林",
    "territory": "蒙古高原（今蒙古国全境及内蒙古北部一带）",
    "territory_provinces": ["内蒙古自治区"], "region": "北",
    "notes": "新增条目（2026-12-01大修批，教科书口径）。1368年明军攻占大都，元顺帝北逃蒙古高原，史称北元；"
              "1402年鬼力赤篡夺汗位，去元国号，北元灭亡（1402年为分期惯例，非政权灭亡年）。"
              "来源：高中必修《中外历史纲要》上；中文维基“元朝”。只地图标注，不进时间轴、不介绍、无君主表。"
              "疆域约数：蒙古高原（见 new_entries_geometry_spec.json）。"})

assert len(asts) == 448, f"all_states rows {len(asts)} != 448"
al["total"] = 448
save("dataset/all_states.json", al)
print("[all_states] rows=448 total=448")
print("ALL EDITS APPLIED OK")
