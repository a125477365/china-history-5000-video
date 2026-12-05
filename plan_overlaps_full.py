#!/usr/bin/env python3
"""Plan overlaps for the FULL range (-2600..1912).

For every pair in overlap_inventory_full.json, compute version-level
detail (active versions at the max-overlap year, containment ratios,
overlap sub-intervals from the per-year areas, kinds) and propose a
treatment:

  CARVE   - carve the overlap out of the loser's version(s); the winner
            actually held the land. The fix script later partitions each
            loser version's interval by winner start/end years and emits
            direct carves or split changes (new change at a winner
            boundary year) as needed.
  CLIP    - leave the data; the engine's topmost-wins clip renders it
            correctly (winner draws later). Recorded with winner + reason.
  CONTROL - do not draw one side at all (same polity under another name).
  RESIDUAL- genuinely ambiguous / approximate data; clip with the winner
            and record as an open residual.

Manual adjudications (decided from sources, see VERIFICATION_B_territory.md)
take precedence over the default rules. Default winner rule for CARVE:
the smaller / more precisely mapped side held the land; a carve is only
proposed when the overlap covers a loser version's interval (or a
suffix/prefix/middle chunk bounded by winner start/end years) and the
carved version stays non-empty.

Trial-range pairs (span inside [220,420]) are marked TRIAL_V22: v22's
tile system + clip is authoritative there; they are NOT carved here
except the adjudicated ones (代国, 后秦-西燕, 吐谷浑-成汉) which are
consistent with v22's clip direction.

Writes overlap_plan_full.json. Does NOT touch state_polygons.json.
"""
import json
import os
from collections import defaultdict

from shapely.geometry import shape
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(BASE, "dataset")


def load_states():
    with open(os.path.join(DS, "state_polygons.json"), encoding="utf-8") as f:
        data = json.load(f)
    entries = data["states"]
    assert len(entries) == 441, len(entries)
    return entries


def versions(entry):
    """[(start_year, end_year, geometry)] for base + changes (replacement)."""
    vs = []
    ch = sorted(entry.get("changes", []), key=lambda c: c["year"])
    starts = [entry["start"]] + [c["year"] for c in ch]
    geoms = [entry.get("geometry")] + [c.get("geometry") for c in ch]
    for i, (s, g) in enumerate(zip(starts, geoms)):
        e = starts[i + 1] if i + 1 < len(starts) else entry["end"]
        if g is None:
            continue
        vs.append((s, e, shape(g)))
    return vs


def active_geom(entry, year):
    """Geometry of one entry active at `year` (None if not alive)."""
    if year < entry["start"] or year >= entry["end"]:
        return None
    g = entry.get("geometry")
    for c in sorted(entry.get("changes", []), key=lambda c: c["year"]):
        if c["year"] <= year:
            g = c.get("geometry")
        else:
            break
    return shape(g) if g else None


def name_active(entries_by_name, name, year):
    geoms = []
    for e in entries_by_name.get(name, []):
        g = active_geom(e, year)
        if g is not None and not g.is_empty:
            geoms.append(g)
    if not geoms:
        return None
    return unary_union(geoms)


# ---------------------------------------------------------------- manual table
# pair key = tuple(sorted([A, B])); value = (treatment, winner, reason)
MANUAL = {
    ("唐朝", "武周"): ("CONTROL", "唐朝",
                       "武周 is 唐 under another name (690-705 interregnum); "
                       "FULL_SCOPE merges 武周 into 唐 — do not draw 武周."),
    ("东晋", "桓楚"): ("CLIP", "桓楚",
                      "桓楚 held 东晋's whole territory 403-404 (usurpation); "
                      "carving would empty 东晋_347. Clip: 桓楚 draws after 东晋."),
    # 民国 vs warlords: nominal central claim vs de facto provincial regimes
    # at 1912 (the video's last year). Clip shows the fragmentation honestly;
    # the audit defines 民国 base as nominal 全国 — do not carve it.
    ("中华民国", "新疆"): ("CLIP", "新疆", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "西藏"): ("CLIP", "西藏", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "青马"): ("CLIP", "青马", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "川系"): ("CLIP", "川系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "滇系"): ("CLIP", "滇系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "晋系"): ("CLIP", "晋系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "桂系"): ("CLIP", "桂系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "湘系"): ("CLIP", "湘系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "黔系"): ("CLIP", "黔系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "粤系"): ("CLIP", "粤系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "陕系"): ("CLIP", "陕系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "宁马"): ("CLIP", "宁马", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "奉系"): ("CLIP", "奉系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "皖系"): ("CLIP", "皖系", "民国 nominal vs warlord de facto, 1912"),
    ("中华民国", "直系"): ("CLIP", "直系", "民国 nominal vs warlord de facto, 1912"),
    # 匈奴 steppe blanket vs 汉/秦: 匈奴 geometry is approximate (out of
    # coverage); 汉's northern border is the 长城, not the province line.
    # Clip: 匈奴 draws later (steppe shows as 匈奴's bare terrain + name).
    ("匈奴", "秦朝"): ("CLIP", "匈奴", "steppe blanket; 匈奴 geometry approximate"),
    ("匈奴", "西汉"): ("CLIP", "匈奴", "steppe blanket; 匈奴 geometry approximate"),
    ("匈奴", "新朝"): ("CLIP", "匈奴", "steppe blanket; 匈奴 geometry approximate"),
    ("东汉", "匈奴"): ("CLIP", "匈奴", "steppe blanket; 匈奴 geometry approximate"),
    # 于阗 oasis vs empires: suzerainty double-count (属国双重计入, audit
    # deferred). Clip: 于阗 draws later, shows as a distinct oasis kingdom.
    ("于阗国", "匈奴"): ("CLIP", "于阗国", "suzerainty double-count (属国)"),
    ("于阗国", "西汉"): ("CLIP", "于阗国", "suzerainty double-count (属国)"),
    ("于阗国", "新朝"): ("CLIP", "于阗国", "suzerainty double-count (属国)"),
    ("东汉", "于阗国"): ("CLIP", "于阗国", "suzerainty double-count (属国)"),
    ("于阗国", "唐朝"): ("CLIP", "于阗国", "suzerainty double-count (属国); 670/692/790 flips"),
    ("于阗国", "吐蕃"): ("CLIP", "于阗国", "suzerainty double-count (属国); 670/692/790 flips"),
    ("于阗国", "武周"): ("CLIP", "于阗国", "suzerainty double-count (属国)"),
    # vassal kingdoms under Mongol / later suzerainty: clip, vassal wins.
    ("大蒙古国", "东辽"): ("CLIP", "东辽", "suzerainty double-count (属国); 东辽 was a Mongol vassal"),
    ("大蒙古国", "高昌回鹘"): ("CLIP", "高昌回鹘", "suzerainty double-count (属国); 高昌回鹘 was a Mongol vassal from 1209"),
    ("元", "高昌回鹘"): ("CLIP", "高昌回鹘", "suzerainty double-count (属国); 高昌回鹘 was 元's vassal until 1275"),
    ("后汉", "定难军"): ("CLIP", "定难军", "suzerainty double-count (属国); 定难军 was a jiedushi vassal"),
    # adjudicated in the verification (sources in VERIFICATION_B_territory.md)
    ("后秦", "西燕"): ("CARVE", "西燕", "adjudicated: 西燕 held 长安 385-386; carve 5.44 from 后秦 base, add 后秦 change 386 = original base"),
    ("代国", "后赵"): ("CARVE", "代国", "adjudicated: 代国 was never annexed by 后赵; carve 1.68 from 后赵_329"),
    ("代国", "前燕"): ("CARVE", "代国", "adjudicated: 367 was a raid, not conquest; carve 1.68 from 前燕_352"),
    ("代国", "前秦"): ("CARVE", "代国", "adjudicated: 前秦滅代 only in 376; carve 1.68 from 前秦_370/371/373"),
    # SPECIAL: needs hand-specified operations (fix script has a special-ops table)
    ("吐谷浑", "成汉"): ("SPECIAL", "成汉", "adjudicated: 吐谷浑 did not reach 龙涸 until 414; reverse v22 carve — restore 成汉_334 from pre-overlap backup, carve 2.78 from 吐谷浑_329, add 吐谷浑 change 414 = _329 ∪ patch; fix the 2 tile versions for [334,347)"),
    # North-Wei Hanzhong residual (a) + Henan residual (d) in one pair:
    # carve 汉中+安康 from 北魏_439 (restore at 451); 河南 stays CLIP+residual.
    ("北魏", "刘宋"): ("SPECIAL", "刘宋", "adjudicated (a): 北魏 did not hold 汉中 until 451; carve 汉中+安康 from 北魏_439, add 北魏 change 451 = original 439. 河南 patch stays clip+residual (d): county split deferred"),
    # 2026-12-04 v3 verification fix (A group): new overlaps from the 北魏
    # 423/426 changes (T10) and the 阴平国 start 477 fix (§3).
    ("北魏", "夏"): ("CLIP", "北魏",
                     "426 年北魏取长安自夏；西安属北魏，夏_418 变化仍含西安为旧疆残留；"
                     "overlap 0.99 deg2 只在 426 年（夏_427 变化已去掉西安）；clip，北魏后画"),
    ("武兴国", "阴平国"): ("CLIP", "阴平国",
                           "阴平国 477 年杨广香自立，文县属阴平郡；武兴国几何含文县为误；"
                           "overlap 0.48 deg2（478-553）；clip，阴平国后画"),
    # 更始汉's province blanket wrongly includes 陕北/晋西 (匈奴's land).
    ("匈奴", "更始汉"): ("CARVE", "匈奴", "更始汉's blanket wrongly includes 陕北/晋西; carve from 更始汉 base (23-25)"),
    # 河西: 窦融归附东汉 29年, 河西为东汉凉州牧藩属 — suzerainty double-count.
    ("东汉", "河西"): ("CLIP", "河西", "suzerainty double-count: 窦融归附东汉 29年, 河西为东汉藩属"),
    # Warring-States border zones: flips inside the span (e.g. 长平 260 for
    # 秦-赵) are not in the data; a bulk carve would assign the land to one
    # side for the whole span. Clip (provisional winner = smaller side) +
    # residual for a dedicated county-level 战国 pass.
    ("秦国", "赵国"): ("CLIP", "赵国", "border zone; flips (长平 260) not in data; needs county-level 战国 pass"),
    ("赵国", "魏国"): ("CLIP", "赵国", "border zone (太原/上党); needs county-level 战国 pass"),
    ("燕国", "赵国"): ("CLIP", "赵国", "border zone (代郡); flips; needs county-level 战国 pass"),
    ("楚国", "魏国"): ("CLIP", "魏国", "border zone (南阳/宛); needs county-level 战国 pass"),
    # 秦's 黔中郡 (eastern 贵州) was real; the 夜郎 border there is disputed.
    ("夜郎", "秦朝"): ("CLIP", "夜郎", "黔中郡 border disputed (秦 administered 黔中 in the east); needs county check"),
    # 淮南 flips: 陈 took 淮南 (寿州/庐州) in 573 (陈_573 change gains it);
    # 北周 took it from 陈 in 577 (北周_577 change; 陈_578 change drops it).
    # The default rule picks the smaller side, which is backwards in both.
    ("北齐", "陈"): ("CARVE", "陈", "陈 took 淮南 in 573 (陈宣帝北伐; 陈_573 gains it); 北齐's base still claims it — split 北齐 at 573"),
    ("北周", "陈"): ("CARVE", "北周", "北周 took 淮南 from 陈 in 577 (北周_577; 陈_578 drops it); split 陈_573 at 577 (existing 578 change is the restore)"),
    # Small-vs-small border disputes: the overlap is a large fraction of
    # BOTH sides, so 'smaller wins' is arbitrary. Clip (provisional
    # winner) + residual for a county check.
    ("徙", "筰都"): ("CLIP", "徙", "small-vs-small border dispute (both ~1.6-1.8 deg2, overlap 78-88% of both); needs county check"),
    ("庸国", "麇国"): ("CLIP", "麇国", "small-vs-small border dispute; the overlap is 麇国's core (郧阳), 庸国 is west (竹山) — 麇国 held it"),
    ("宋国", "杞国"): ("CLIP", "宋国", "宋's base (1.43) is almost entirely overlapped by 杞国 (1.46) — likely a duplicated county list; needs county check; provisional winner 宋国 (major state)"),
    ("东夏", "东辽"): ("CLIP", "东夏", "辽东/吉林 border dispute (overlap centroid 吉林 127.8E, 东夏's core); overlap is 73% of 东辽 and 46% of 东夏 — needs county check"),
}
# normalize keys (pair keys are sorted tuples)
MANUAL = {tuple(sorted(k)): v for k, v in MANUAL.items()}


def main():
    entries = load_states()
    by_name = defaultdict(list)
    for e in entries:
        by_name[e["name"]].append(e)
    kinds = {}
    for name, es in by_name.items():
        kinds[name] = sorted({e.get("kind", "?") for e in es})

    with open(os.path.join(BASE, "overlap_inventory_full.json"),
              encoding="utf-8") as f:
        inv = json.load(f)
    pairs = inv["pairs"]
    print(f"{len(pairs)} pairs in inventory")

    plan = {}
    counts = defaultdict(int)
    for key, p in sorted(pairs.items(), key=lambda kv: -kv[1]["max_area"]):
        a, b = p["states"]
        pk = tuple(sorted([a, b]))
        max_year = p["max_year"]
        max_area = p["max_area"]
        span = p["year_span"]
        years = sorted(int(y) for y in p["years"])
        areas = {int(y): v for y, v in p["year_areas"].items()}

        ga = name_active(by_name, a, max_year)
        gb = name_active(by_name, b, max_year)
        if ga is None or gb is None:
            plan[key] = {"states": [a, b], "treatment": "ERROR",
                         "reason": "no active geometry at max_year"}
            counts["ERROR"] += 1
            continue
        inter = ga.intersection(gb)
        inter_area = inter.area
        cont_a = inter_area / ga.area if ga.area else 0
        cont_b = inter_area / gb.area if gb.area else 0
        rec = {
            "states": [a, b],
            "key": bool(p["key"]),
            "max_area": round(max_area, 2),
            "max_year": max_year,
            "year_span": span,
            "years": years,
            "area_a_at_max": round(ga.area, 2),
            "area_b_at_max": round(gb.area, 2),
            "containment_a": round(cont_a, 3),
            "containment_b": round(cont_b, 3),
            "kinds": {a: kinds[a], b: kinds[b]},
            "centroid": [round(inter.centroid.x, 2), round(inter.centroid.y, 2)] if not inter.is_empty else None,
            "bounds": [round(v, 2) for v in inter.bounds] if not inter.is_empty else None,
        }

        # trial range: v22 authoritative
        if span[0] >= 220 and span[1] <= 420 and pk not in MANUAL:
            rec.update({"treatment": "TRIAL_V22",
                        "reason": "span inside trial range [220,420]; v22 tile system + clip authoritative"})
            plan[key] = rec
            counts["TRIAL_V22"] += 1
            continue
        # manual adjudications first
        if pk in MANUAL:
            tr, winner, reason = MANUAL[pk]
            rec.update({"treatment": tr, "winner": winner, "reason": reason})
            plan[key] = rec
            counts[tr] += 1
            continue
        # early approximate 方国 (pre -1000): clip + residual
        if span[1] < -1000:
            winner = a if ga.area <= gb.area else b
            rec.update({"treatment": "CLIP", "winner": winner,
                        "reason": "pre-1000 方国 geometries are approximate (audit: 史料不足); clip, residual"})
            plan[key] = rec
            counts["CLIP"] += 1
            continue
        # containment ~ whole of BOTH sides: near-identical territories =
        # same land under successive rulers. Carving would leave the loser
        # an unsourced sliver. Clip, winner draws later.
        if cont_a >= 0.90 and cont_b >= 0.90:
            winner = a if ga.area <= gb.area else b
            rec.update({"treatment": "CLIP", "winner": winner,
                        "reason": f"containment {cont_a:.2f}/{cont_b:.2f}: near-identical territories (same land, successive rulers); carving would leave an unsourced sliver — clip, winner draws later; the loser's remnant needs a source check"})
            plan[key] = rec
            counts["CLIP"] += 1
            continue
        # default: smaller side wins, carve if >= 1 deg2
        if max_area < 1.0:
            winner = a if ga.area <= gb.area else b
            rec.update({"treatment": "CLIP", "winner": winner,
                        "reason": f"max {max_area:.2f} deg2 < 1: clip suffices (too small for data surgery)"})
            plan[key] = rec
            counts["CLIP"] += 1
            continue
        winner = a if ga.area <= gb.area else b
        loser = b if winner == a else a
        rec.update({"treatment": "CARVE", "winner": winner, "loser": loser,
                    "reason": f"default rule: smaller/more precise side ({winner}) held the land; carve from {loser}'s versions active during the overlap"})
        plan[key] = rec
        counts["CARVE"] += 1

    out = {"title": "Full-range overlap plan (-2600..1912)",
           "total_pairs": len(pairs),
           "counts": dict(counts),
           "convention": "CARVE = fix in state_polygons.json via fixes file + merge + backup. "
                          "CLIP = leave data; engine topmost-wins clip renders it (winner draws later). "
                          "CONTROL = do not draw one side. TRIAL_V22 = v22 tile system authoritative. "
                          "SPECIAL = hand-specified operations in the fix script's special-ops table. "
                          "Default CARVE winner rule: the smaller side held the land; carves are "
                          "partitioned per loser version by winner start/end years (direct carve, "
                          "or split change at a winner boundary year).",
           "pairs": plan}
    with open(os.path.join(BASE, "overlap_plan_full.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("counts:", dict(counts))
    print("wrote overlap_plan_full.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
