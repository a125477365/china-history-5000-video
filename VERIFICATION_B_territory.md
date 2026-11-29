# Verification B — Territory (Map Data), China 5000-Year History Video

Phase 1 of the two-phase job: verify the map/territory data first; do **not**
render the full video. This report covers the audit spot-check, the
full-range overlap inventory (−2600..1912), the data fixes applied, the
adjudications, and the residuals that remain for Phase 2.

- Project dir: `~/workspace/vibe-knowledge/china-history-5000/`
- Date: 2026-11-29
- Data file: `dataset/state_polygons.json` (441 entries), now 185.3 MB
  (was 96.7 MB after the audit merge) — the growth is the 140 new split
  changes, each a full geometry.
- Backup of the pre-merge file:
  `dataset/state_polygons_pre_overlap_full_merge.json`
- Fixes file: `dataset/territory_overlap_fixes_full.json` (63 entries)
- Merge report: `dataset/TERRITORY_OVERLAP_FULL_MERGE_REPORT.md`
- Plan (per-pair treatment + winner): `overlap_plan_full.json`
- Inventory (before): `overlap_inventory_full_BEFORE.json` /
  `overlap_inventory_full_BEFORE.txt`
- Inventory (after): `overlap_inventory_full.json` /
  `overlap_inventory_full.txt` (re-run after the merge)
- Scripts: `spotcheck_audit_v22.py`, `check_overlaps_full.py`,
  `plan_overlaps_full.py`, `gen_overlap_fixes_full.py`,
  `merge_overlap_fixes_full.py`, `validate_fixes_full.py`
- Python env: the VM restarted during this session and wiped the system
  `dist-packages` (shapely was lost). I created a venv at
  `~/.venvs/china5000` (shapely 2.2.0) and ran all geometry work with it.
  If a later session gets `ModuleNotFoundError: No module named 'shapely'`,
  use `~/.venvs/china5000/bin/python`.

## 1. Audit spot-check — 18/18 PASS

`spotcheck_audit_v22.py` against the merged `state_polygons.json`.
Five audit headline values changed **deliberately** by the full-range
carves below (the audit values were the pre-carve baselines; the carves
correct them — each was verified by location, see §3):

| Check | Measured | Expected (updated) | Note |
|---|---|---|---|
| 唐 base | 122.71 | 122.71 (was 130.49) | base wrongly included 吐谷浑's 青海/甘肃 (5.68) and 东突厥's 山西北部 (2.10) in 618 |
| 金 base | 8.75 | 8.75 | unchanged |
| 清 base | 220.83 | 220.83 | unchanged |
| 西汉 base | 242.07 | 242.07 (was 264.14) | base wrongly included the southwestern states (冉駹/邛都/筰都/徙/南越/东瓯, 22.07) in −202 |
| 元 base | 760.28 | 760.28 (was 801.48) | base wrongly included 南宋's 江南 1271–1276 (41.20); restore at 1276 (= 801.48) |
| 刘宋 423 | 227.29 | 227.29 (was 231.54) | wrongly included 松潘 (2.78, 吐谷浑's from 414) and 后仇池 (1.47) |
| 刘宋 451 | 223.87 | 223.87 (was 226.65) | −松潘 2.78 |
| 刘宋 469 | 212.16 | 212.16 (was 214.94) | −松潘 2.78 |
| 外蒙古 base | 184.83 | 184.83 (GADM) | unchanged |
| 前凉 324 | 175.97 | 175.97 | v22 fix intact |
| 前赵 316 / 323 | 35.70 / 38.26 | 35.70 / 38.26 | v22 fix intact |
| 后燕 394 | 84.98 | 84.98 | v22 fix intact |
| 后秦 405 | 30.27 | 30.27 | v22 fix intact |
| 成汉 334 | 90.39 | 90.39 (was 87.61) | v22 carve **reversed** — see §4 (吐谷浑–成汉) |
| 西燕 386 | 15.17 | 15.17 | v22 fix intact |
| territories.py loads tile_versions_v22.json | yes | yes | unchanged |
| tile versions present | 29/29 | 29/29 | unchanged; no tile file was edited |

**Result: PASS** (18/18, with the five updated expectations documented above).

## 2. Overlap inventory, full range −2600..1912

Method (`check_overlaps_full.py` v2): direct from `state_polygons.json`
(no full-range engine config exists yet — Phase 2 builds it). Sampled every
control year (every distinct start/end/change year in [−2600, 1912]): 396
years. Active geometry per polity = base replaced by latest change ≤ year;
same-name slices unioned. STRtree pairwise intersections, threshold
0.01 deg² (same as v22).

### Before the fixes (from `overlap_inventory_full_BEFORE.*`)

- **940 overlapping pairs; 277 touch a key state (28 key–key); max 138
  simultaneously alive at year −800.**
- Size buckets (max area deg²): ≥20: 63; 10–20: 25; 5–10: 40; 2–5: 70;
  1–2: 77; 0.5–1: 105; 0.1–0.5: 470; <0.1: 90.
- 54 pairs lie entirely in the trial range [220, 420] (v22's tile system
  is authoritative there — see §5); 879 lie entirely outside it; 7 straddle.

Top pairs (before): 唐–武周 447.11 (武周 is 唐 under another name —
by design, see §5); 匈奴–新朝 373.51 / 匈奴–西汉 256.11 (steppe
blankets); 东晋–桓楚 226.13 (usurpation, trial range); 民国–新疆 175.12
/ 民国–西藏 114.24 (nominal vs warlord, 1912); 大周（吴三桂）–清 136.49;
东突厥/唐/后突厥–薛延陀/回鹘汗国 129.09 (the same Mongolian steppe
blanket, successive holders); 太平天国–清 106.54; 大蒙古国–金 104.26.

### After the fixes (re-run after the merge)

- **748 overlapping pairs; 172 touch a key state (13 key–key); max 138
  simultaneously alive at year −800 (unchanged — that is a count of
  alive states, not overlaps).**
- Size buckets (max area deg²): ≥20: 35 (was 63); 10–20: 12 (was 25);
  5–10: 8 (was 40); 2–5: 17 (was 70); 1–2: 24 (was 77); 0.5–1: 99
  (was 105); 0.1–0.5: 463 (was 470); <0.1: 90 (was 90).
- **192 pairs gone, 0 new pairs.** Gone by treatment: all 176 CARVE
  pairs, 1 SPECIAL (吐谷浑–成汉), 2 TRIAL_V22, and 13 CLIP pairs whose
  overlap was entirely inside a carved region. **Remaining CARVE pairs:
  0.** The only remaining SPECIAL pair is 刘宋–北魏 (the 7.47
  河南+山东 residual, §6d).
- Top remaining pairs are all clip-handled by design: 唐–武周 433.26
  (CONTROL; down from 447.11 because 唐's versions were carved),
  匈奴–新朝 373.51 / 匈奴–西汉 256.11 (steppe blankets), 东晋–桓楚
  226.13 (usurpation, trial range), 民国–新疆 175.12 / 民国–西藏
  114.24 / 民国–青马 69.41 / 民国–川系 53.49 (nominal vs warlord,
  1912), 东突厥–薛延陀 / 后突厥–回鹘 129.09 (succession), 犬方–羌方
  64.02 (pre-1000), 东晋–前秦 59.19 (trial range, v22 tiles).
- The new 吐谷浑 414 change creates exactly one new overlap:
  吐谷浑–东晋 2.78 in years [414, 417, 418] (松潘, 414–420 only —
  see §4.1). It is clip-handled (吐谷浑 draws after 东晋) and is
  counted inside the 748 (the pair key already existed before the
  merge, so "0 new pairs" is consistent).

## 3. Fixes applied

`gen_overlap_fixes_full.py` → `dataset/territory_overlap_fixes_full.json`
(63 entries) → `merge_overlap_fixes_full.py` → backup + merge report.
**119 direct carves, 140 new split changes, 0 skipped operations.**
Validation (`validate_fixes_full.py`): **all checks PASS** (see §3.3).

### 3.1 How a carve is decided (the rules, stated explicitly)

- **Default rule (CARVE): the smaller side held the land.** For each
  loser entry version, the interval is partitioned by the winner's version
  boundaries; per sub-interval the overlap with the winner's active
  geometry is computed; if all sub-intervals agree → direct carve; else a
  split with a new change at the boundary year (full-replacement
  semantics, restore = original geometry when the winner's claim ends).
  Carves from all pairs compose (union per sub-interval). A carve that
  would empty a version (≤0.05 deg² left) is skipped — none were skipped.
- **Containment test (CLIP, not carve):** if the overlap is ≥90% of
  *both* sides' active versions, the two geometries are near-identical
  (same land, successive rulers — e.g. 东突厥–薛延陀 129.09, 后突厥–回鹘
  129.09). Carving would leave an unsourced sliver; the clip handles it
  (the successor draws later). The loser's remnant needs a source check
  (residual, §6).
- **Manual adjudications** (sources in §4) override the default rule.
- **Small-vs-small border disputes** (both sides <5 deg², overlap >40%
  of both) are NOT carved by size — the winner is arbitrary there. They
  are CLIP + residual (see §4: 徙–筰都, 庸国–麇国, 宋国–杞国, 东夏–东辽).
- **Warring-States border zones** (秦–赵, 赵–魏, 燕–赵, 楚–魏) are NOT
  carved — the flips inside the span (e.g. 长平 260) are not in the data.
  CLIP + residual for a dedicated county-level 战国 pass.

### 3.2 What was fixed (by size)

- **CARVE: 176 pairs** (72 ≥5 deg², 104 in 1–5 deg²). The biggest:
  大顺–清 89.86; 吐蕃–唐 83.61; 唐–大燕 82.45; 南明–清 55.81;
  南宋–大蒙古国 44.41; 元–南宋 41.20; 吐谷浑–唐 40.53; 南诏–唐 38.34;
  大西–大顺/清 37.93; 西夏–金 27.81; 西夏–辽 23.88; 大蒙古国–金 104.26
  (carved from 金's versions with splits at 1206/1213/1215/1216/1219/1233
  — the split years follow 大蒙古国's version boundaries; 金's actual
  losses were gradual 1211–1234, noted as a limitation).
- **New change years: 140** (each a split at a winner boundary year,
  e.g. 清 1911 = 1895-version minus the seceding provinces;
  唐 738 = 682-version minus 南诏; 金 1206 = 1141-version minus
  大蒙古国; 北魏 451 = 439-version with 汉中 restored).
- **Spot-check corrections that changed audit headline values** (§1):
  唐 base 130.49→122.71, 西汉 base 264.14→242.07, 元 base 801.48→760.28,
  刘宋 423/451/469 −2.78 each (松潘) and 423 −1.47 more (后仇池).
  Each was verified by location (the removed pieces fall in the winner's
  homeland, not the loser's core).

### 3.3 Validation (post-merge, `validate_fixes_full.py` — all PASS)

- 北魏_439 excludes 汉中+安康 (overlap 0.00); area 134.62
  (= 146.45 − 汉中 4.87 − 宕昌 3.64 − 后仇池 2.68 − other 0.64).
- 北魏 new change 451 = 140.24 (includes 汉中 4.87, excludes 宕昌).
- 北魏_439 ∩ 刘宋_423 = 7.47 — the 河南+山东 residual (§6d), of which
  汉中 is 0.00.
- 后秦 base 10.72, ∩ 西燕 base = 0; 后秦 new change 386 = 16.16.
- 成汉_334 restored to 90.39; 松潘 patch removed from 吐谷浑@329 (0.00),
  present in 吐谷浑@414 (2.78) and @500 (2.78); 成汉_334 ∩ 吐谷浑@334 = 0;
  吐谷浑 has 414 changes in both entries.
- 代国: 后赵_329, 前燕_352, 前秦_370 ∩ 代国 all 0.00.
- 蜀 −476 jump = 0 (P02 base == P03 base, both 5.10).
- 燕 −476 jump ≈ 0 (P02 −660 14.23 vs P03 base 14.23, symdiff 0.03);
  P03 −300 = 22.53 (= 24.16 − 中山国 1.63, which held its land until −296),
  ∩ 中山国@−300 = 0.
- 唐_640 ∩ 薛延陀@640 = 0; 清_1644 ∩ 大顺 = 0; 金_1141 ∩ 西夏@1141 = 0;
  元 base ∩ 南宋_1235 = 0.

## 4. Adjudications

### 4.1 Ambiguous-ownership pairs (from v22)

| Pair | Decision | Reasoning / sources |
|---|---|---|
| 后秦–西燕 关中 384–385 (5.44) | **CARVE: 西燕 wins.** Carve 5.44 from 后秦 base (→10.72, 渭北, where 姚苌 was 384–385); add 后秦 change 386 = original base (16.16, 姚苌得长安 386). | 384 慕容泓起兵华阴, 慕容冲围长安, 姚苌在渭北起兵; 长安仍属前秦 until 385年6月慕容冲攻入长安; 西燕 386年3月东归; 姚苌 386年在长安称帝. (360doc 西燕/《晋书》笔记.) Note: 384 itself is an approximation — 西燕 was besieging, 前秦 held the city. The trial builder splits 后秦 only at [405], so a trial re-render must add 386; the approved v22 master is unaffected. |
| 代国–后赵/前燕/前秦 大同 (1.68 each) | **CARVE: 代国 wins all.** Carve 1.68 from 后赵_329, 前燕_352, 前秦_370/371/373. (前秦 wins only from its 376 change.) | 范文澜《中国通史简编》: 代国 338 什翼犍即位, 340 建都盛乐; 367 前燕兵经过盛乐附近损毁穄田 — a raid, not conquest; 前秦灭代 only in 376; 什翼犍曾在石勒都城襄国作质子十年 but 代国 was never annexed by 后赵. |
| 代国–前赵 (0.83), 前凉–宕昌 (3.63) | **CONFIRMED, no change.** The two v22 low-confidence carves stand. | 前赵 never held 代地 (代国 was Jin's ally); 宕昌 independent from 307; 前凉_324's expansion was westward to 西域, not south into 宕昌. |
| 吐谷浑–成汉 松潘 (2.78) | **CARVE: 成汉 wins; v22 carve REVERSED.** Restore 成汉_334 to 90.39 (pre-overlap backup); carve 2.78 from 吐谷浑's versions active [329,414); add 吐谷浑 change 414 = original version (regain 龙涸/平康). | 阿坝州地方志办公室: 晋义熙十年 (414) 吐谷浑拓土至龙涸、平康; 成汉至西魏年间 (304–557) 岷江上游为羌胡自立, 名义属汶山郡 (成汉) 但 "名存实无". So 吐谷浑 did NOT hold 松潘 until 414; 成汉 held it nominally 329–347. Consequence: the new 414 version overlaps 东晋_413 in the patch for 414–420 only (2.78, verified; 刘宋's base does not include 松潘, so there is no overlap after 420) — Phase 2 must draw 吐谷浑 AFTER 东晋 there. No tile fix was needed: the tile versions (蜀_334, 吴_220) do not contain the patch (松潘 is outside the 蜀/吴 tiles), verified by measurement. Note: 吐谷浑@329 is 75.52 (union of its two entries), not 109.94 (that was the 500 change's area). |
| 前凉–前赵/后赵/前秦 秦州 (2.58) | **CLIP + open residual.** The v22 clip winners (前赵 316–324, 后赵 329–351, 前秦 351–376) are correct except 321–322 (前凉, 2 years) and 353 (前凉 most of the year). | Flip sequence: 张茂 321年取陇西/南安增置秦州 (前凉); 刘曜 322–323年取回; 后赵 329年得之; 王擢 352年为前凉攻克秦州; 353年三度易手 (前凉→前秦 353.02→前凉 353.05); 354年11月王擢降秦, 前秦 thereafter. BUT the audit's own 前凉 base already includes 秦州 from 301, contradicting its own 321 event record — pre-321 ownership is unsettled, and the 352–354 flips are sub-year (the yearly change model cannot express them). Do NOT silently re-carve. |

### 4.2 Other adjudications made during this pass

- **北齐–陈 / 北周–陈 淮南 (2.84): winners flipped from the default
  rule.** 陈 took 淮南 (寿州/庐州) in 573 (陈_573 change gains it);
  北周 took it from 陈 in 577 (北周_577 change; 陈_578 drops it).
  The default rule picked the smaller side (北齐 / 陈), which is
  backwards in both. Fixed: split 北齐 at 573 (陈 wins); split 陈_573
  at 577 (北周 wins; the existing 578 change is the restore). The
  578–579 flip back (陈 retook 淮南 578, lost it again 579) is below the
  yearly model's granularity and is left to the clip (residual).
- **匈奴–更始汉 (20.36): winner flipped to 匈奴.** 更始汉's province
  blanket wrongly includes 陕北/晋西 (centroid 108.87, 35.19) — 匈奴's
  land. Carved from 更始汉 base.
- **小-vs-小 border disputes → CLIP + residual** (the overlap is a large
  fraction of both sides, so size cannot decide): 徙–筰都 (1.43, 78–88%
  of both), 庸国–麇国 (1.31; the overlap is 麇国's core 郧阳, provisional
  winner 麇国), 宋国–杞国 (1.46; 宋's base 1.43 is almost entirely
  overlapped — likely a duplicated county list, provisional winner 宋国),
  东夏–东辽 (4.33; centroid 吉林 127.84E — 东夏's core, not 东辽's 辽东;
  overlap is 73% of 东辽 and 46% of 东夏, provisional winner 东夏).
- **战国 border zones → CLIP + residual** (flips inside the span, e.g.
  长平 260 for 秦–赵, are not in the data): 秦–赵 17.55, 赵–魏 16.00,
  燕–赵 11.68, 楚–魏 5.13 (provisional winners: 赵, 赵, 赵, 魏).
- **夜郎–秦朝 (9.26) → CLIP + residual.** 秦's 黔中郡 (eastern 贵州)
  was real; the 夜郎 border there is disputed — needs a county check.
  (夜郎–楚国 5.31 was carved: 楚 never administered 贵州.)

### 4.3 Carried residuals — fixed or flagged

| # | Residual | Outcome |
|---|---|---|
| (a) 北魏 439 含汉中 | **FIXED.** Carve 汉中+安康 (21 counties, 4.88) from 北魏_439 (→134.62 with the composing 宕昌/后仇池 carves); add 北魏 change 451 = 146.45 minus the overlaps active then (140.24, includes 汉中, excludes 宕昌). This also eliminates the 北魏_439 ∩ 刘宋_423 汉中 overlap. | |
| (b) 蜀/燕/宋 slice jumps at −476 | **FIXED for 蜀 and 燕; 宋 stays a residual.** 蜀: P03 (−1000,−316) base := P02 (−1046,−476) base (5.10); jump 4.17→0.00. 燕: P02 −660 += 辽西 patch (11.77→14.23); P03 base −上谷/沧州/中山 +A-only (16.59→14.23); P03 −300 := new base +上谷+辽东 (24.61→22.53 after the composing 中山国 carve); jump 4.82→0.03. 辽东 patch verified as 辽宁中东部 (centroid 123.96, 41.52). 宋: NO FIX — the patch analysis is complete (亳州/永城/鱼台/金乡 are 宋's at −476; 杞县/通许/尉氏/祥符/龙亭 are not; 兰考 is; 定陶/郓城/鄄城 unsettled; when 宋 gained 亳州 is unrecorded), but building it requires invented years. Jump 0.78 deg² stays, documented patch-by-patch in the earlier analysis. | |
| (c) 刘宋 451 ±1 year | **Open residual (unchanged).** Wider than ±1y: 皮豹子 was already fighting at 浊水 (汉中北部) in 443; 宋 was still contesting 汉中 in 453 (萧道成入汉中); the 430s–440s 汉中 was contested between 宋 and 杨难当/杨文德 (仇池氐), not a clean transfer. Keep 451 as the working date (internally consistent with 刘宋451) and record the 443 candidate + 453 contest as the reason the year needs a dedicated source check (《魏书·世祖纪》/《宋书》) before changing. The 北魏439 carve uses 451 regardless. | |
| (d) 河南 397–417 / 辽东 404+ as 北魏's | **Open residual (unchanged in principle; extended).** 河南 needs a ~100-county attribution across 4 owners with flips at 398/410/417 — the audit already deferred it as un-splittable at province level. 辽东 needs a NEW 高句丽 post-220 entry (research + geometry) — Phase-2 build scope, not a territory fix. **New finding:** after the fixes, the remaining 北魏–刘宋 overlap is 7.47 = 山东徐州 6.80 (刘宋 held 徐州/青州 until 468; 北魏_439 wrongly includes it) + 河南东部 0.67. So residual (d) covers 河南 **and** 山东徐州/青州 439–468, both needing the same county-split treatment. | |

## 5. What the clip handles (not fixed in the data)

**713 CLIP pairs** (the engine's topmost-wins clip renders them; the winner
draws later). By category:

| Category | Pairs | Winner rule / note |
|---|---|---|
| <1 deg² | 414 | too small for data surgery; clip suffices |
| Pre-1000 approximate 方国 | 229 | geometries are approximate (audit: 史料不足); clip, residual |
| Near-identical territories (succession) | 32 | same land, successive rulers (e.g. 东突厥–薛延陀, 后突厥–回鹘, both 129.09); the loser's remnant needs a source check |
| 民国 nominal vs warlord (1912) | 12 | 民国 base is defined as nominal 全国 (audit); warlords draw later, showing 1912's fragmentation honestly. Do NOT carve 民国 base. |
| Suzerainty double-count (属国) | 12 | vassal draws later, shows as a distinct kingdom inside the suzerain's fill (于阗 vs 汉/唐/吐蕃/匈奴; 东辽/高昌回鹘 vs 蒙古/元; 定难军 vs 后汉). The audit deferred 属国 double-counting; the clip renders it correctly. |
| Border zone / needs county pass | 9 | 战国 ×4, 夜郎–秦朝, 徙–筰都, 庸国–麇国, 宋国–杞国, 东夏–东辽 (provisional winners recorded in the plan; do not treat as decided) |
| 匈奴 steppe blanket | 4 | 匈奴 geometry is approximate (out of coverage); 汉's northern border is the 长城, not the province line; 匈奴 draws later |
| 桓楚 usurpation | 1 | 桓楚 held 东晋's whole territory 403–404; carving would empty 东晋_347; 桓楚 draws after 东晋 |
| **CONTROL** | 1 | 武周 — do not draw; it is 唐 under another name (690–705), merged into 唐 per FULL_SCOPE |
| **TRIAL_V22** | 48 | Span inside [220, 420]; v22's tile system + clip is authoritative. The state_polygons carves in this range (代国, 后秦–西燕, 吐谷浑–成汉) are consistent with v22's clip direction, so a future trial re-render shows the same winners; the approved v22 master (already rendered) is unaffected. Note: the 吐谷浑 414 change is not picked up by the trial builder (it splits 吐谷浑 only at [329]) — the trial's 414–420 frames show 松潘 as 东晋's; the full build must include the 414 version. |

(The CONTROL and TRIAL_V22 rows are not CLIP pairs; they are listed
here so the table covers all 940 pairs: 713 CLIP + 1 CONTROL + 48
TRIAL_V22 + 176 CARVE + 2 SPECIAL = 940.)

**Phase 2 must use this table for draw order**: for every CLIP pair, the
recorded winner draws later. The full list (with winners) is in
`overlap_plan_full.json`. In particular: 吐谷浑 draws after 东晋
(414–420, 松潘 — a new overlap created by the 414 change, not in the
pre-merge plan; 刘宋's base does not include 松潘, so there is no
overlap after 420); 于阗 draws after the empires (汉/唐/吐蕃/匈奴);
warlords draw after 民国; 薛延陀 draws after 东突厥; 后突厥 draws after
回鹘 (744 only — the steppe shows as 后突厥's in 744 and 回鹘's from 745;
a 1-year judgment call, see §6). Note that 西夏–金/辽, 南诏–唐 and
唐–薛延陀 are **CARVEs**, not clips — no draw order is needed for them.

## 6. Residuals remaining (open, for Phase 2 or a dedicated pass)

1. **河南 + 山东徐州/青州 as 北魏's 439–468** (residual d, extended) —
   7.47 deg² remains (徐州 6.80 + 河南东部 0.67). Needs a county-level
   split (北魏 / 刘宋 / 后秦 / 南燕 across 398/410/417/468) and a decision
   on drawing 高句丽 post-220 (no dataset entry exists).
2. **刘宋 451 ±1 year** (residual c) — needs 《魏书·世祖纪》/《宋书》.
3. **宋 slice jump at −476, 0.78 deg²** (residual b) — needs the gain-year
   for 亳州 and a ruling on 定陶/郓城/鄄城.
4. **前凉–秦州 flip sequence** (§4.1) — 321–322 and 353 are 前凉's but
   the audit's 前凉 base already includes 秦州 from 301; sub-year flips
   cannot be expressed. Keep draw-order.
5. **战国 border zones** (秦–赵, 赵–魏, 燕–赵, 楚–魏) — need a dedicated
   county-level pass with flip years (长平 260, etc.).
6. **Small-state border disputes** (徙–筰都, 庸国–麇国, 宋国–杞国,
   东夏–东辽, 夜郎–秦朝) — need county checks; provisional winners are
   recorded, not decided.
7. **Steppe-succession remnants** (东突厥 after 628, 后突厥 after 744,
   and the 32 near-identical pairs) — the predecessors' remnants are not
   in the data; a carve would leave an unsourced sliver.
8. **属国 double-counts** (12 pairs) — the dataset models protectorates
   as overlapping by design; the clip renders them, but the data still
   double-counts. A future pass could carve them the way v22 carved
   于阗 out of 前凉_324, once each protectorate's status is adjudicated.
9. **Pre-1000 方国** (229 pairs) — geometries are approximate; the
   overlaps are not fixable from the sources.
10. **淮南 578–579 flip** (陈 retook 淮南 578, lost it again 579) —
    below the yearly model's granularity; left to the clip.
11. **后突厥–回鹘 744 (1 year, 129.09 deg²).** The near-identical
    (containment 0.97/0.90) pair is CLIP with winner 后突厥 (the higher
    containment), so the steppe shows as 后突厥's in 744 and 回鹘's from
    745. 回鹘 had already rebelled and taken the steppe by late 744, so
    the opposite (回鹘 on top in 744) is equally defensible; the planner
    picked the higher-containment side. If the user prefers 回鹘 to win
    744, flip the winner in the plan — no data change is needed.

## 7. Verdict: is the territory data ready for the build?

**Yes, with the residuals above recorded.** The data fixes the overlaps
that would draw a border inside a country (176 CARVE pairs + 2 synthetic
pairs + the slice jumps), the audit spot-check passes 18/18, and the
post-merge validation passes all checks. The remaining overlaps are
handled by the engine's clip **provided Phase 2 sets the draw order from
`overlap_plan_full.json`** (especially the winners listed in §5), and
provided the two known trial-range caveats are respected (the 吐谷浑 414
change needs a new version in the full builder; the trial's 414–420 frames
are a known limitation of the approved v22 master, not of this data).

What Phase 2 still needs from the data side:
- A draw-order table built from `overlap_plan_full.json` (CLIP winners).
- A 高句丽 post-220 entry (for residual d, 辽东) — research + geometry,
  or an explicit decision to leave 辽东 blank 404–439.
- A county-level pass for 河南/山东 (residual d) and the 战国 borders,
  if the user wants those fixed rather than clip-handled.
- The 民国–warlord 1912 frame: warlord borders will show on 民国's
  fill (the honest 1912 fragmentation); if the user prefers 民国's fill
  to have holes there instead, that is a data decision (carve the
  warlords out of 民国 base), not a bug.

## Appendix: files changed / created this session

- `dataset/state_polygons.json` — merged (96.7 → 185.3 MB); backup
  `dataset/state_polygons_pre_overlap_full_merge.json`.
- `dataset/territory_overlap_fixes_full.json` — 63 entries (new).
- `dataset/TERRITORY_OVERLAP_FULL_MERGE_REPORT.md` — new.
- `overlap_inventory_full.json` / `.txt` — re-run after the merge;
  before-versions preserved as `overlap_inventory_full_BEFORE.*`.
- `overlap_plan_full.json` — 940 pairs with treatment + winner (new).
- `spotcheck_audit_v22.py` — expectations updated for the five
  deliberately changed audit values (§1).
- `check_overlaps_full.py`, `analyze_residuals.py`,
  `decompose_slices.py` — inventory / analysis scripts (read-only).
- `plan_overlaps_full.py`, `gen_overlap_fixes_full.py`,
  `merge_overlap_fixes_full.py`, `validate_fixes_full.py` — new scripts.
- `~/.venvs/china5000` — Python venv (shapely 2.2.0) created after the
  VM restart wiped the system dist-packages; use it for geometry work.
- NOT touched (per constraints): `all_states.json`, `territory_map.json`,
  `RULES.md`, `FULL_SCOPE.md`, `FULL_PERIOD_TITLES.md`, the skill file.
  No tile file was edited (none was needed — verified by measurement).
  No video was rendered.
