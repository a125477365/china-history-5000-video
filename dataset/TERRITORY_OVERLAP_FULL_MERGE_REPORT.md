# Full-Range Territory Overlap Merge Report

Merged `dataset/territory_overlap_fixes_full.json` into `dataset/state_polygons.json`.

Backup: `state_polygons_pre_overlap_full_merge.json`.

CARVE pairs (176) + 2 synthetic pairs (汉中, 松潘) + special replacements (成汉_334 restore, 蜀/燕 slice jumps) were fixed in the data. CLIP pairs (713) are left to the engine's topmost-wins clip; CONTROL (武周) and TRIAL_V22 (48) are handled elsewhere. See `overlap_plan_full.json` for the per-pair treatment and `VERIFICATION_B_territory.md` for adjudications.

- 楚国 (-1046–-476): change -690: 8.99 -> 7.5; change -678: None -> 8.99; change -613: 28.32 -> 26.83; change -611: None -> 28.32; change -600: 38.07 -> 37.27; change -585: None -> 37.03; change -512: None -> 36.77; change -506: None -> 34.21; change -478: 38.83 -> 34.51
- 楚国 (-1046–-223): base 38.83 -> 34.22; change -678: None -> 35.71; change -616: None -> 36.08; change -611: None -> 37.57; change -585: None -> 37.33; change -512: None -> 37.07; change -506: None -> 34.51; change -476: None -> 37.57; change -447: None -> 38.83; change -334: 78.07 -> 70.51; change -316: None -> 72.76; change -286: 78.7 -> 73.39; change -256: 82.44 -> 75.74
- 燕国 (-1046–-476): change -660: 11.77 -> 14.23; change -506: None -> 12.6
- 燕国 (-1046–-222): base 16.59 -> 14.23; change -506: None -> 12.6; change -300: 24.61 -> 22.53; change -296: None -> 24.16
- 齐国 (-1046–-221): change -286: 10.74 -> 9.34; change -256: None -> 10.74
- 晋国 (-1033–-476): change -635: 11.28 -> 9.25; change -629: None -> 9.46; change -594: 13.96 -> 12.14; change -530: 17.55 -> 15.11; change -506: None -> 13.91
- 巴国 (-1000–-316): base 16.05 -> 14.07
- 蜀国 (-1000–-316): base 9.27 -> 5.1; change -400: None -> 3.96
- 秦国 (-900–-476): change -645: 11.12 -> 7.4
- 秦国 (-770–-221): change -328: 16.58 -> 14.61; change -316: 70.07 -> 66.88; change -315: 73.89 -> 66.98; change -312: 77.91 -> 71.0; change -300: None -> 55.47; change -272: 81.84 -> 65.09; change -256: 83.25 -> 65.08; change -249: 83.43 -> 65.08; change -225: None -> 66.68
- 楼烦 (-600–-306): base 8.73 -> 5.83
- 越国 (-510–-334): base 14.98 -> 11.33; change -476: None -> 14.98
- 夜郎 (-470–-28): change -300: None -> 18.39; change -276: None -> 15.79; change -111: None -> 20.88; change -109: None -> 23.48
- 赵国 (-403–-222): base 56.13 -> 37.87; change -316: None -> 41.93; change -306: 64.74 -> 54.96; change -296: None -> 57.97; change -286: None -> 58.18; change -272: None -> 60.16; change -230: None -> 63.48
- 魏国 (-403–-225): base 32.15 -> 19.07; change -306: None -> 23.49; change -256: None -> 24.56; change -230: None -> 30.36
- 秦朝 (-221–-207): base 279.76 -> 259.08; change -215: 293.73 -> 273.06; change -214: 330.79 -> 310.11; change -209: None -> 312.52
- 匈奴 (-209–48): change 23: None -> 318.61; change 25: None -> 314.55; change 34: None -> 327.25; change 36: None -> 373.51
- 西汉 (-202–9): base 264.14 -> 242.07; change -194: None -> 240.12; change -192: None -> 237.42; change -138: None -> 240.12; change -127: 278.11 -> 254.09; change -121: 303.68 -> 279.66; change -111: 344.36 -> 337.52; change -110: 353.21 -> 346.38; change -109: 389.63 -> 364.21; change -108: 392.97 -> 369.5; change -60: 568.08 -> 544.61; change -37: None -> 540.89; change -28: None -> 564.37
- 新朝 (9–23): base 694.76 -> 694.37; change 14: None -> 693.26
- 更始汉 (23–25): base 85.92 -> 63.46
- 东汉 (25–220): base 72.27 -> 64.33; change 29: 263.41 -> 249.5; change 34: None -> 251.28; change 36: 372.61 -> 371.1; change 48: None -> 367.43; change 91: 547.72 -> 542.54; change 216: None -> 546.22
- 北匈奴 (48–91): base 129.09 -> 112.22
- 成汉 (304–347): change 334: 87.61 -> 90.39
- 宕昌 (307–566): change 385: None -> 2.29; change 443: None -> 3.64
- 吐谷浑 (313–663): change 329: 47.13 -> 44.35; change 414: None -> 47.13; change 500: 109.94 -> 89.33
- 后赵 (319–351): base 19.75 -> 18.9; change 329: 94.41 -> 92.73
- 吐谷浑 (329–589): base 74.92 -> 72.14; change 405: 74.92 -> 72.14; change 414: None -> 74.92
- 前燕 (337–370): change 352: 87.49 -> 85.8
- 前秦 (351–394): change 370: 105.55 -> 103.87; change 371: 109.12 -> 107.44; change 373: 166.03 -> 164.34
- 后秦 (384–417): base 16.16 -> 10.72; change 386: None -> 16.16
- 北魏 (386–534): change 410: None -> 67.19; change 436: None -> 68.7; change 439: 146.45 -> 134.62; change 443: None -> 135.37; change 451: None -> 140.24
- 柔然 (402–555): change 552: None -> 18.12
- 刘宋 (420–479): base 258.12 -> 253.87; change 423: 231.54 -> 227.29; change 443: None -> 228.75; change 451: 226.65 -> 223.87; change 469: 214.94 -> 212.16
- 南齐 (479–502): base 221.26 -> 216.4
- 梁 (502–557): base 221.26 -> 216.4; change 534: None -> 216.65; change 535: None -> 214.76; change 554: 164.13 -> 162.3
- 西魏 (535–557): base 73.63 -> 67.43; change 554: 127.12 -> 118.13
- 北齐 (550–577): change 573: None -> 69.07
- 东突厥 (552–630): base 134.93 -> 84.37; change 555: None -> 102.48; change 577: None -> 108.32; change 581: None -> 134.93
- 北周 (557–581): base 127.12 -> 118.13; change 566: None -> 121.02; change 577: 199.04 -> 187.09
- 陈 (557–589): change 577: None -> 105.64
- 隋朝 (581–618): base 204.04 -> 192.1; change 589: 325.69 -> 317.08
- 吐蕃 (618–842): change 763: 125.57 -> 116.04; change 790: 231.97 -> 222.44; change 840: None -> 230.08
- 唐朝 (618–907): base 130.49 -> 122.71; change 619: 140.33 -> 132.24; change 621: 192.71 -> 184.62; change 623: 373.48 -> 365.38; change 628: 381.04 -> 372.93; change 630: 515.79 -> 381.01; change 640: 538.52 -> 403.74; change 646: None -> 532.84; change 648: 610.06 -> 562.99; change 657: 640.44 -> 599.9; change 663: None -> 628.36; change 668: 650.91 -> 638.83; change 670: None -> 567.3; change 682: 516.14 -> 432.53; change 691: None -> 430.76; change 692: None -> 502.29; change 737: None -> 492.37; change 738: None -> 483.94; change 744: None -> 470.37; change 745: None -> 472.14; change 748: None -> 445.08; change 756: None -> 362.63; change 763: 337.36 -> 292.31; change 783: None -> 291.15; change 784: None -> 292.31; change 842: None -> 301.88; change 860: None -> 299.02; change 881: None -> 293.58; change 884: None -> 294.95; change 896: None -> 278.95; change 902: None -> 260.35; change 903: None -> 259.05
- 武周 (690–705): base 381.99 -> 369.92; change 691: None -> 365.7; change 692: 453.53 -> 437.23
- 喀喇汗国 (840–1212): change 1134: None -> 33.58
- 高昌回鹘 (866–1275): change 1006: None -> 44.23; change 1038: None -> 41.39; change 1134: None -> 37.23; change 1218: None -> 42.96; change 1227: None -> 45.8
- 定难军 (881–1038): change 1028: 11.46 -> 5.39; change 1032: 14.81 -> 5.39; change 1036: None -> 14.81
- 辽 (907–1125): change 911: None -> 26.05; change 913: None -> 27.22; change 926: 227.89 -> 220.83; change 936: None -> 227.89; change 1038: None -> 211.31; change 1115: None -> 202.56; change 1122: None -> 199.51; change 1123: None -> 202.56
- 南汉 (917–971): base 40.68 -> 39.76; change 932: None -> 39.29
- 后唐 (923–936): base 94.38 -> 82.45; change 924: None -> 83.92; change 925: 151.05 -> 140.59; change 934: 94.38 -> 83.92
- 后蜀 (934–965): change 937: None -> 51.77; change 955: 53.82 -> 50.83
- 后晋 (936–947): base 71.85 -> 61.39
- 后汉 (947–951): base 71.32 -> 64.93
- 北宋 (960–1127): base 89.94 -> 86.35; change 963: 91.82 -> 88.23; change 965: 145.64 -> 139.07; change 971: 187.36 -> 180.79; change 975: 238.68 -> 230.98; change 976: 273.01 -> 263.7; change 978: None -> 264.83; change 979: 276.51 -> 267.67; change 1038: None -> 265.04; change 1122: None -> 264.97; change 1123: None -> 265.04; change 1125: None -> 266.43
- 金 (1115–1234): change 1125: 230.55 -> 206.67; change 1127: 297.2 -> 268.95; change 1131: 322.51 -> 290.34; change 1141: 320.72 -> 290.8; change 1206: None -> 214.35; change 1213: None -> 208.41; change 1215: None -> 203.32; change 1216: None -> 202.93; change 1219: None -> 203.32; change 1233: None -> 208.41
- 南宋 (1127–1279): base 209.95 -> 205.36; change 1141: 209.49 -> 204.89; change 1235: 191.98 -> 187.39; change 1253: None -> 191.98
- 大蒙古国 (1206–1271): change 1234: 605.41 -> 597.01; change 1235: None -> 605.41; change 1253: 807.43 -> 763.02
- 东辽 (1213–1269): change 1216: None -> 4.66; change 1219: None -> 5.94
- 东夏 (1215–1233): change 1216: None -> 7.78; change 1219: None -> 9.42
- 元 (1271–1368): base 801.48 -> 760.28; change 1276: None -> 801.48
- 明 (1368–1644): change 1616: None -> 375.96
- 清 (1636–1912): change 1644: 360.88 -> 271.03; change 1645: 457.62 -> 363.89; change 1647: 498.3 -> 457.87; change 1659: 602.07 -> 567.79; change 1662: None -> 602.07; change 1678: None -> 465.58; change 1680: None -> 551.79; change 1681: None -> 602.07; change 1851: None -> 943.18; change 1853: None -> 867.61; change 1860: None -> 857.69; change 1863: None -> 915.68; change 1864: None -> 964.23; change 1867: None -> 954.35; change 1870: None -> 952.39; change 1877: None -> 964.23; change 1911: None -> 817.74
- 大顺 (1644–1645): base 107.42 -> 69.5

## Not fixed in the data (engine clip)

709 CLIP pairs are handled at render time (draw order = config region order, later-drawn state wins). See `overlap_plan_full.json` (`CLIP`) for the winner per pair and `VERIFICATION_B_territory.md` for the residuals.
