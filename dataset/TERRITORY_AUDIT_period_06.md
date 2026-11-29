# PERIOD-06 Territory Audit — Ming / Qing / Republic (1368–1949)

Audit date: 2026-11-29. Auditor: PERIOD-06 worker (subagent).
Scope: all 42 states in `dataset/period_06_ming_qing_republic.json`, per RULES.md §9
(founding base = founding year's actual territory; major mid-period
expansions/contractions get an intermediate change at the change year).

## Count summary

| Verdict | Count |
|---|---|
| Total | 42 |
| OK | 9 |
| FIXED | 27 |
| APPROXIMATE | 6 |
| UNVERIFIED | 0 |

Corrections written to `dataset/territory_audit_fixes_period_06.json` (27 entries).
No original file was modified (`state_polygons.json`, `all_states.json`,
`territory_map.json`, `RULES.md`, `FULL_SCOPE.md` untouched).

**Conventions used.** Change geometries are FULL territory at that year
(replacement), per the existing file/engine convention (`territories.py`:
"Change geometries are the FULL territory at that year (replacement, not
delta)"). Areas are in deg² (Shapely area of the geometry). "Old base" =
base area in `state_polygons.json`; "new base" = base area in the fix file.

---

## OK (9) — checked, geometry stands

| State | Years | Base area | Why OK |
|---|---|---|---|
| 明郑（东宁） | 1661–1683 | 3.41 (change 1663: 3.39) | Base = Taiwan + Penghu; 1663 change (loss of Xiamen/Jinmen footholds) kept. Founding extent correct. |
| 大顺 | 1644–1645 | 107.42 | Base = Shaanxi + Henan + Shanxi + Hebei (Li Zicheng's 1644 extent, Beijing included). Short-lived, no step needed. |
| 大西 | 1644–1647 | 91.42 | Base = Sichuan + Chongqing + Yunnan + Guizhou (Zhang Xianzhong's Sichuan regime). Founding extent correct. |
| 皖系 | 1916–1920 | 88.48 | Base = Anhui + Zhejiang + Fujian + Shandong (Duan Qirui's 1916–1920 extent). Reasonable founding extent; collapse 1920 was abrupt, no step needed. |
| 黔系 | 1911–1935 | 16.00 | Base = Guizhou only. Guizhou warlords (Liu Xianshi, Yuan Zuming, Wang Jialie) held only Guizhou throughout. |
| 川系 | 1912–1937 | 53.49 | Base = Sichuan + Chongqing. Sichuan warlords held Sichuan throughout (internal splits were sub-provincial). |
| 湘系 | 1911–1926 | 19.38 | Base = Hunan only. Hunan warlords (Tan Yankai, Zhao Hengti) held only Hunan throughout. |
| 新疆（杨—金—盛） | 1912–1944 | 175.12 | Base = Xinjiang only. Yang Zengxin / Jin Shuren / Sheng Shicai held Xinjiang throughout (with sub-provincial turbulence, not province-level steps). |
| 台湾民主国 | 1895–1895 | 3.39 | Base = Taiwan only. Five-month republic, no territorial change. |

---

## FIXED (27) — corrected entries in `territory_audit_fixes_period_06.json`

| State | Years | Old base → New base | Changes (year: area) | Main fix |
|---|---|---|---|---|
| 明 | 1368–1644 | 387.56 → 208.17 | 1369: 228.53; 1371: 282.03; 1372: 325.68; 1382: 375.96; 1387: 391.88 | Old base was the 15th-c. peak (incl. Yunnan, Guizhou, Sichuan, Gansu, Liaodong, Taiwan). New base = 1368 founding extent (16 provinces); five founding-war steps. Jiaozhi (1407–1428) and Nurgan out of coverage; Taiwan excluded (Ming only held Penghu). |
| 后金 | 1616–1636 | 91.73 → 37.24 | 1634: 91.73 | Old base = Liaoning/Jilin/Heilongjiang. New base = Liaoning + Jilin; 1634 adds Heilongjiang (Solon conquest 1634–1640). |
| 清 | 1636–1912 | 964.23 → 220.83 | 1644: 360.88; 1645: 457.62; 1647: 498.30; 1659: 602.07; 1683: 605.46; 1720: 719.70; 1724: 789.11; 1759: 964.23; 1895: 960.84 | Old base was the 18th-c. peak. New base = Liaoning/Jilin/Heilongjiang/Inner Mongolia (1636). Nine steps: entry into China proper 1644–1647, Southwest 1659, Taiwan 1683, Tibet 1720, Qinghai 1724, Xinjiang 1759, Taiwan loss 1895 (kept). Outer Mongolia / Outer Northeast / Outer Northwest out of coverage; Hong Kong 0.11 deg² not drawn separately. |
| 南明 | 1644–1662 | 153.15 → 153.15 | 1645: 143.15 (kept); 1647: 90.71 (fixed); 1659: 34.28 (new) | Old 1647 change wrongly kept Guangdong (Guangzhou fell Jan 1647). New 1647 = Guangxi/Guizhou/Yunnan/Hunan. New 1659 = Yunnan only (Kunming fell, Yongli fled to Burma). |
| 太平天国 | 1851–1864 | 221.92 → 21.04 | 1853: 96.62 (new); 1860: 106.54 (kept); 1863: 48.54 (new) | Old base was the 14-province peak. New base = Guangxi only (Jintian 1851). 1853 = Nanjing taken; 1863 = collapse to Jiangsu/Anhui/Jiangxi/Zhejiang. Northern Expedition / Shi Dakai footprints never firmly held — excluded. |
| 大周（吴三桂） | 1678–1681 | 216.94 → 136.49 | 1680: 50.28 (replaces wrong 1678 change) | Old base included Fujian (Geng Jingzhong, surrendered 1676) and Guangdong (Shang Zhixin, surrendered 1677). New base = Yunnan/Guizhou/Hunan/Sichuan/Guangxi; 1680 = retreat to Yunnan/Guizhou. |
| 哲德沙尔汗国 | 1867–1877 | 11.10 → 9.88 | 1870: 11.84 (new) | Old base wrongly included Ürümqi and Turfan (held by Tuo Delin / Xu Xuegong until 1870). New base = 9 southern Xinjiang counties (incl. Kuerle, added); 1870 adds Ürümqi county + Gaochang district. Russian occupation of Ili (1871) excluded. |
| 中华民国 | 1912–1949 | 964.23 → 964.23 | 1937: 572.26 (kept); 1945: 964.23 (new); 1948: 872.49 (new); 1949: 3.39 (kept) | Base (1912 nominal, 31 prov.) kept. New 1945 = full territory restored (Taiwan recovered 1945-10-25, Northeast recovered). New 1948 = base minus Liaoning/Jilin/Heilongjiang (Liaoshen Campaign Sep–Nov 1948). 1928 Northeast 易帜 needs no geometry change; 1949 monthly losses not steppable at province granularity. |
| 奉系 | 1916–1928 | 282.81 → 15.92 | 1919: 91.73 (new); 1921: 220.83 (new); 1924: 282.81 (kept as old base); 1928: 220.83 (kept) | Old base was the post-1924 expansion. New base = Liaoning only (Zhang Zuolin, 1916). 1919 = all Northeast; 1921 = + Inner Mongolia (Mengjiang). |
| 直系 | 1916–1926 | 137.32 → 81.44 | 1920: 137.32 (kept as old base); 1924: 112.87 (new) | Old base was the 1920–1922 central-government peak. New base = Jiangsu/Hubei/Jiangxi/Hebei/Shandong/Beijing/Tianjin (1916). 1924 = post-Second Zhili–Fengtian War remnant (Hubei/Henan + Sun Chuanfang's five provinces). |
| 晋系 | 1911–1949 | 164.86 → 16.00 | 1928: 164.86 (kept as old base); 1930: 16.00 (kept); 1932: 145.10 (new) | Old base included 1928–1930 Hebei/Chahar/Suiyuan. New base = Shanxi only. New 1932 = Shanxi + Inner Mongolia (Yan Xishan retook Shanxi + Suiyuan as Taiyuan Pacification Commissioner). Shandong's brief 1930 control excluded. |
| 桂系 | 1911–1949 | 87.38 → 21.04 | 1925: 37.06 (new); 1927: 87.38 (kept as old base); 1930: 21.04 (kept) | Old base was the 1927 Northern Expedition peak. New base = Guangxi only (Lu Rongting, 1911). 1925 = Guangxi + Guangdong (New Guangxi clique unifies Liangguang). Old Guangxi clique's 1916–20 Guangdong/Hunan not separately stepped (frequent gains/losses). |
| 粤系 | 1911–1936 | 67.69 → 16.02 | (no changes) | Old base included Fujian/Hunan/Guangxi. New base = Guangdong only; Chen Jiongming's 1918–20 southern Fujian zone and Chen Jitang's 1932–33 southern/western Fujian and one-month 1936 Hunan entry were sub-provincial — not steppable at province granularity. |
| 滇系 | 1911–1945 | 133.13 → 34.28 | 1916: 133.13 (kept as old base); 1927: 34.28 (kept) | Old base was Tang Jiyao's 1916–1918 expansion. New base = Yunnan only (Cai E, 1911). |
| 陕系 | 1911–1926 | 36.50 → 20.36 | (no changes) | Old base included Henan. New base = Shaanxi only; Henan was only the Zhensong Army's origin (1912–17, western Henan) and Liu Zhenhua's ~2-month occupation of Luoyang/Zhengzhou/Kaifeng (Dec 1924–early 1925). |
| 宁马 | 1912–1949 | 178.03 → 5.28 | 1936: 178.03 (new) | Old base included Gansu + Inner Mongolia. New base = Ningxia only (Ma Fuxiang, 1912). 1936 = Ningxia/Gansu/Inner Mongolia (Ma Hongkui's reach around the 1936 Suiyuan war; year approximate, province envelope). |
| 青马 | 1912–1949 | 113.07 → 69.41 | 1931: 113.07 (new) | Old base included Gansu. New base = Qinghai only (Ma Qi, 1912). 1931 = Qinghai + Gansu (Ma Bufang took Liangzhou 1930, Ganzhou/Suzhou 1931 — Hexi Corridor only, province envelope). |
| 国民军（冯玉祥） | 1924–1930 | 251.88 → 168.00 | 1926: 209.25 (new); 1928: 251.88 (kept as old base) | Old base was the 1924–1928 8-province envelope (incl. Shaanxi/Gansu/Shandong/Ningxia held only 1926–28). New base = Beijing/Tianjin/Hebei/Inner Mongolia/Henan (1924 Beijing coup). 1926 = Shaanxi/Gansu/Inner Mongolia/Henan (post-Nankou retreat; Wuyuan oath 1926-09-17). |
| 广州军政府 | 1917–1925 | 67.69 → 16.02 | 1918: 27.26 (new) | Old base included Guangxi/Fujian/Hunan. New base = Guangdong only (Sep 1917). 1918 = Guangdong + Fujian (Chen Jiongming's aid-Fujian expedition, southern Fujian protection zone Sep 1918 — envelope). Guangxi/Hunan were Guangxi/Hunan clique territory. |
| 中华苏维埃共和国 | 1931–1937 | 202.76 → 92.96 | 1933: 202.76 (kept as old base); 1935: 69.30 (kept) | Old base included Sichuan/Shaanxi/Gansu (Sichuan–Shaanxi Soviet not founded until Dec 1932). New base = Jiangxi/Fujian/Hunan/Hubei/Henan/Anhui (1931). All soviets were sub-provincial; province envelopes already overstate. |
| 陕甘宁边区 | 1937–1949 | 3.64 → 9.53 | (no changes) | Old base was only 8 representative counties. New base = 29 counties: the Dec 1937 26-county table (mapped to 28 modern county units) + Huachi county (Qinghuan subdistrict, Aug 1937). Area check: 29-county table ≈ 9.5 deg² (~94,000 km²) vs literature 129,603 km² — the gap likely comes from the Guanzhong subdistrict (Luochuan/Yichuan area; Hongyi county's status after Sep 1937 is unclear) and county-boundary changes; recorded in the fix note as an open item. Shenmu/Fufu only partly in the border region. |
| 满洲国 | 1932–1945 | 240.59 → 135.04 | 1933: 149.91 (new) | Old base = 5 provinces (incl. all of Inner Mongolia and Hebei). New base = Liaoning/Jilin/Heilongjiang + eastern Inner Mongolia counties (Hulunbuir 1507, Hinggan 1522, Tongliao 1505 minus Kailu/Kulun). 1933 adds Rehe (Chengde 1308, Chifeng 1504, Chaoyang 2113 + Kailu/Kulun). Fuxin excluded (Liaoning in 1933, Rehe only after 1940). |
| 蒙古联盟自治政府 | 1937–1939 | 7.70 → 51.05 | (no changes) | Old base was 10 representative counties. New base = full 1937–10 extent (~466,600 km² per cels.org.cn): six leagues/cities (Hohhot, Baotou, Ordos, Bayannur, Ulanqab, Xilingol) + Zhangbei/Kangbao/Guyuan/Shangyi/Chongli. |
| 蒙疆联合自治政府 | 1939–1945 | 130.13 → 54.69 | (no changes) | Old base wrongly used all of Inner Mongolia (eastern Inner Mongolia was Manchukuo's). New base = Mongolian League units + Chanan (Zhangjiakou: Xuanhua, Qiaodong, Qiaoxi, Wanquan, Huai'an, Huailai, Zhuolu, Yuxian, Yangyuan, Chicheng) + Jinbei (Datong 1402). Yanqing county (Chanan's 10th county) cannot be drawn — the county GeoJSON has zero Beijing units (noted in fix note, ~0.2 deg²). |
| 东突厥斯坦共和国 | 1944–1946 | 12.56 → 30.85 | (no changes) | Old base was a 12-county sample. New base = full three districts (Ili 6540, Tacheng 6542, Altay 6543), 25 counties. Kuitun (1944: part of Wusu) and Khorgos (1944: part of Huocheng) are modern county-level cities inside the three districts. |
| 西藏（噶厦政府） | 1912–1949 | 263.71 → 114.24 | (no changes) | Old base included Qinghai/Sichuan/Yunnan in full. New base = Tibet Autonomous Region only; Yushu (Qinghai), Ganzi (Sichuan), Diqing (Yunnan) were Qinghai/Sichuan/Yunnan-administered or disputed, not Gaxag-controlled. |
| 中华人民共和国 | 1949–1949 | 965.09 → 702.90 | (no changes) | Old base was all 34 provinces, its own note admitting it is an "endpoint 示意, not 1949 actual territory". New base = 23 provinces actually controlled on 1949-10-01. Excluded: Guangdong (Guangzhou 1949-10-14), Guangxi (Guilin 11-22, Nanning 12-04), Guizhou (Guiyang 11-15), Sichuan (Chengdu 12-27), Chongqing (11-30), Yunnan (Kunming 1950-02-20), Hainan (1950-04-23), Taiwan, Tibet, Hong Kong, Macao. Fujian included (Fuzhou 1949-08-17). |

---

## APPROXIMATE (6) — borders genuinely fluid / sub-provincial / out of coverage; no fix written, do NOT fabricate

| State | Years | Base area | Reason |
|---|---|---|---|
| 福建人民政府（中华共和国） | 1933–1934 | 1.58 | Actual control was most of Fujian (~50 counties, Nov 1933–Jan 1934). The fix would need a full county table; only 13 representative counties exist in the file. Marked APPROXIMATE rather than fabricating a partial table. |
| 东突厥斯坦伊斯兰共和国 | 1933–1934 | 12.50 | 12 representative counties only; actual area was the Kashgar/Aksu/Hotan region with fuzzy borders, lasting only ~3 months (Nov 1933–Feb 1934). |
| 中华民国临时政府 | 1937–1940 | 70.76 | Province envelope (Hebei/Shandong/Shanxi/Chahar/Suiyuan) of a sub-provincial, shifting Japanese-occupied zone; cannot be stepped at province granularity. |
| 中华民国维新政府 | 1938–1940 | 34.03 | Province envelope (Jiangsu/Zhejiang/Anhui) of a sub-provincial, shifting Japanese-occupied zone; cannot be stepped at province granularity. |
| 汪精卫国民政府 | 1940–1945 | 294.35 | Province envelope of the Japanese-occupied zone (Jiangsu/Zhejiang/Anhui/Jiangxi/Hubei/Hunan/Guangdong/Guangxi/Fujian + parts of the north); borders shifted constantly 1940–1945 and were sub-provincial in many places. |
| 外蒙古 | 1911–1949 | 129.09 | Real territory is modern Mongolia, outside the file's coverage (no Mongolia polygon; `NE1_50M_SR_W.zip` is a raster, not vector). Inner Mongolia Autonomous Region is only a location proxy, not the actual territory. |

---

## UNVERIFIED (0)

None. Every state in the period was checked against sources.

---

## Source conflicts and decisions to flag

1. **Change-geometry convention (task text vs file/engine).** The task text said
   changes are "delta-like additions, unioned with the base per RULES.md §9".
   The existing file and engine use full-territory replacement geometries:
   `territories.py` states "Change geometries are the FULL territory at that
   year (replacement, not delta)", and `build_polygons.py` builds changes as
   full unions (e.g. 曹魏 238, 南明 1645/1647 contractions). The fix file
   follows the file/engine convention (full-territory replacements). Parent
   to confirm which convention the merge step should use.
2. **PRC 1949 — endpoint 示意 vs actual territory.** The original PRC base
   note admits it is an "endpoint 示意而非 1949 年实控疆域". Per RULES.md §9
   the fix uses the 1949-10-01 actual extent (23 provinces, 702.90 deg²).
   If the user prefers the endpoint示意 (showing the national map at the
   founding ceremony), the original base should be restored. Needs a user
   decision.
3. **奉系 Northeast unification dated 1918 vs 1919.** Wikipedia's Fengtian
   clique entry dates Zhang Zuolin's control of all three Northeast provinces
   to 1918 (as Northeast Inspection Commissioner); other sources (e.g.
   cmcarchive biography) place the Jilin takeover in Aug 1919 (Meng Enyuan
   expelled). Used 1919 (the Jilin takeover is the concrete event).
4. **明 贵州 1371–1381 vs 1382.** A weak source claims Guizhou was taken
   1371–1381; the standard account is the 1381–1382 Yunnan campaign with
   Guizhou tusi submission (Guizhou Xuanweisi 1382, Guizhou Buzhengshi 1413).
   Used 1382, counted at province granularity.
5. **南明 Kunming fell 1659 vs 1660.** The main Yongli entry says Kunming fell
   in 1659; part of the 永历帝 entry says 1660. Used 1659 (main entry; the
   1659 change is the Yunnan-only remnant).

## Open items (not blocking)

- 陕甘宁边区: 29-county table ≈ 94,000 km² vs literature 129,603 km² —
  likely Guanzhong subdistrict (Luochuan/Yichuan) and county-boundary
  changes; needs a targeted county-history check if the parent wants the
  gap closed.
- 蒙疆: 延庆县 cannot be drawn (no Beijing units in the county GeoJSON) —
  ~0.2 deg², ~0.4% of Mengjiang.
- 外蒙古: needs a Mongolia polygon from an external vector source if it is
  ever to be drawn accurately (file coverage ends at the border).

## Builder

`/tmp/build_p06_fixes.py` — rebuilds the fix file from
`china_provinces.json` / `china_counties_all.json`, copying kept geometries
verbatim from `state_polygons.json`. Validated: all geometries valid and
non-empty; change years sorted and within [start, end]. Output:
`dataset/territory_audit_fixes_period_06.json` (27 entries, 6,174,169 bytes).
