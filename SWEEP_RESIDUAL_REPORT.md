# 中国5000年历史视频 — 地图残留全量扫查报告

生成时间：2026-12-01 09:10:40  扫查模式：full  总耗时：1254.1 秒

## 输入文件（只读，未修改）

| 文件 | SHA-256（前 16 位） | 大小 |
|---|---|---|
| `merged_states.json` | `2d20079694bbf5b9` | 0.9 MB |
| `full_video_v1_config.json` | `2653c05459051749` | 0.1 MB |
| `dataset/state_polygons.json` | `31fa12fad6ee1711` | 199.7 MB |
| `china_counties_all.json` | `5f7d5a1e45710464` | 23.5 MB |
| `territories.py` | `f69f9371af0baa9d` | 0.0 MB |

## 判定阈值（方法常量，与具体国家 / 年份无关）

- 残留面积阈值：0.5 平方度（引擎丢弃小碎片的下限；小于此值的残留视为简化细缝，不报）。
- 县覆盖判定：某县面积 ≥ 10% 落在某在世国家几何内，即算被覆盖。
- 裸地判定：某县未被覆盖，且与其接壤的县中 ≥ 50% 已被覆盖。
- 标签锚点：最大分量最大内切圆心（与渲染器同一定义）；锚点被后绘国家几何覆盖即算错位。

## 结果总览

| 检查项 | 发现数 | 说明 |
|---|---|---|
| 1 标签区间与生卒年一致 | 0 | 1a 按区域键比对重建版本区间；1b 按国家比对区间并集 |
| 2 灭亡后残留几何 | 100 | 2a 终年后变化记录 / 无 polygon 条目 1 条；2b 交接缺口（417 个灭亡区间已查）99 条 |
| 3 灭亡后残留标签 | 0 | control 区间超期 0 条；时间轴色带超期 0 条 |
| 4 裸地（县级内洞） | 20892 | full mode: 511 distinct control-boundary years (coverage is constant between consecutive boundary years, so this is exactly equivalent to every year)；裸地（县，年）单元 20892 个；正文只列前 200 行，完整清单见 findings JSON |
| 5 标签与填色错位 | 3264 | 共查 15671 个（国家，年）锚点；锚点在自有几何外 0 个；锚点被后绘国家覆盖 3264 个；缺绘图顺序的区域键 0 个；正文只列前 200 行，完整清单见 findings JSON |

覆盖度：full mode: 511 distinct control-boundary years (coverage is constant between consecutive boundary years, so this is exactly equivalent to every year)

## 1. 标签区间与生卒年一致

按区域键比对（1a）不一致 0 条；按国家并集比对（1b）不一致 0 条；区域键冲突 0 处；有同名且年份重叠的国家 0 组。

已按引擎规则扣除的刻意截断（不算不一致）：梁（萧铣）_617 截断至 621 年。

在数据集内但未绘出（非问题，备查）：

| 国家 | 状态 | 生卒区间 [start, end+1) | control 区间 |
| --- | --- | --- | --- |
| 其他甲骨文所见方国（未定位） | in dataset but not drawn (no geometry) | [[-1250, -1045]] | [] |
| 武周 | excluded by engine rule (never drawn) | [[690, 706]] | [] |

不一致清单：

_无发现。_

## 2. 灭亡后残留几何

2a：终年之后仍有变化记录、或 merged state 引用了不存在的 polygon 条目：1 条（polygon 文件共 472 条，需用 453 条，已载入 453 条，缺失 0 条）。

| 类型 | 国家 | 起年 | 终年 | 终年后变化年份 | 该变化几何面积（平方度） |
| --- | --- | --- | --- | --- | --- |
| change_after_end | 越国 | -2000 | -476 | -473 | 14.9798 |

2b：灭亡次年无人承接的疆域（交接缺口，阈值 0.5 平方度）：99 条。

判读：交接缺口不等于数据错误——疆域交接后无人承接有两种可能，一是继承方几何漏收（须修），二是边疆土地本来就无人认领、按规则留空（须留空）。表中按“是否邻接承接方”排序：邻接承接方的缺口最可能是漏收，优先复核；远离一切承接方的多为边疆回落，逐条对照疆域来源 adjudicate，不得批量填色。

交接缺口按灭亡年分段：-1000..-501 4 条；-2600..-1001 20 条；-500..-1 10 条；0..499 20 条；1000..1912 13 条；500..999 32 条。

| 类型 | 国家 | 灭亡年 | 残留面积（平方度） | 残留质心（经度, 纬度） | 残留范围 | 与在世国家的重叠（平方度） | 距承接方（度） | 是否邻接承接方 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| handover_gap | 元 | 1368 | 718.01 | 100.35, 38.02 | 73.5, 21.15, 135.1, 53.56 | ('明', 228.53), ('北元', 15.05) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 东汉 | 220 | 309.62 | 100.03, 35.22 | 73.5, 18.14, 125.79, 49.18 | ('曹魏', 131.94), ('蜀汉', 61.36), ('于阗国', 45.67), ('高句丽', 0.82) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 新朝 | 23 | 254.18 | 110.55, 29.36 | 97.35, 20.21, 125.79, 43.49 | ('匈奴', 318.61), ('更始汉', 66.65), ('于阗国', 45.67), ('河西', 28.9), ('代', 15.4) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 秦朝 | -207 | 215.4 | 114.11, 31.49 | 97.35, 20.21, 125.79, 43.49 | ('匈奴', 55.45), ('汉', 28.2), ('西楚', 13.04), ('夜郎', 6.53) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北元 | 1402 | 199.47 | 103.89, 46.59 | 87.75, 41.57, 119.92, 52.15 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 吐蕃 | 842 | 180.57 | 93.99, 37.99 | 78.39, 26.85, 108.71, 45.49 | ('于阗国', 39.94), ('唐朝', 9.57) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 隋朝 | 618 | 151.43 | 111.04, 28.68 | 97.53, 20.21, 122.84, 42.61 | ('唐朝', 74.29), ('梁（萧铣）', 35.28), ('楚（林士弘）', 14.72), ('冯盎', 10.55), ('夏（窦建德）', 6.77) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 匈奴 | 48 | 133.55 | 85.83, 42.02 | 73.5, 32.59, 108.71, 49.18 | ('北匈奴', 112.22), ('东汉', 65.19), ('于阗国', 45.67), ('南匈奴', 16.88) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 回鹘汗国 | 840 | 133.14 | 112.17, 44.53 | 82.27, 37.41, 126.07, 53.34 | ('吐蕃', 9.53) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 唐朝 | 907 | 127.15 | 112.34, 28.77 | 103.6, 3.82, 122.97, 42.84 | ('前蜀', 56.41), ('后梁', 41.95), ('楚', 20.3), ('吴越', 10.67), ('岐', 2.56) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 西晋 | 316 | 116.43 | 110.78, 32.11 | 97.53, 18.14, 125.79, 43.49 | ('东晋', 135.75), ('前赵', 35.7), ('前凉', 30.39), ('成汉', 25.23), ('宕昌', 3.64) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北匈奴 | 91 | 112.21 | 114.76, 44.65 | 97.17, 37.41, 126.07, 53.34 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 商朝 | -1046 | 93.9 | 116.0, 36.95 | 105.5, 29.4, 125.79, 43.49 | ('齐国', 2.75), ('西周', 2.1), ('蜀国', 1.97), ('义渠', 1.97), ('吴国', 1.68) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 梁 | 557 | 60.04 | 108.12, 28.25 | 97.53, 21.15, 121.97, 35.12 | ('陈', 118.22) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 犬方 | -1046 | 54.27 | 102.44, 37.34 | 92.34, 31.71, 111.25, 42.8 | ('义渠', 5.69), ('蜀国', 1.97), ('西周', 1.62) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 羌方 | -1046 | 54.27 | 102.44, 37.34 | 92.34, 31.71, 111.25, 42.8 | ('义渠', 5.69), ('蜀国', 1.97), ('西周', 1.62) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 大西 | 1647 | 53.49 | 103.44, 30.54 | 97.35, 26.05, 110.2, 34.31 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 三皇五帝 | -2070 | 51.3 | 111.33, 35.53 | 105.5, 31.38, 116.64, 40.74 | ('夏朝', 0.89) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 明 | 1644 | 41.54 | 110.43, 31.92 | 105.5, 3.82, 117.84, 39.59 | ('南明', 143.15), ('清', 137.78), ('大顺', 69.5), ('大西', 53.49) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 喀喇汗国 | 1212 | 33.58 | 78.97, 38.14 | 73.5, 34.33, 83.04, 42.65 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 更始汉 | 25 | 28.96 | 115.86, 33.87 | 108.37, 29.03, 122.71, 38.37 | ('东汉', 33.23), ('成家', 4.45) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 唐方 | -1046 | 28.03 | 110.77, 36.56 | 105.5, 31.71, 114.57, 40.74 | ('蜀国', 1.97), ('义渠', 1.97), ('西周', 1.62) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 于阗国 | 1006 | 26.36 | 88.35, 38.54 | 82.4, 35.34, 93.82, 41.38 | ('喀喇汗国', 19.33) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 东夷（九夷） | -1046 | 24.1 | 118.33, 33.55 | 114.82, 29.4, 122.71, 38.37 | ('齐国', 2.75), ('吴国', 1.68), ('鲁国', 1.04), ('六国', 0.85), ('莱国', 0.85) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后汉 | 951 | 24.07 | 110.31, 35.68 | 105.51, 31.43, 114.56, 40.74 | ('后周', 40.65), ('定难军', 4.07), ('北汉', 3.33), ('辽', 0.74) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 前凉 | 376 | 22.35 | 88.0, 41.63 | 82.47, 36.21, 102.8, 43.63 | ('前秦', 48.94), ('宕昌', 3.63), ('吐谷浑', 2.9) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 楚 | 951 | 18.52 | 111.6, 27.72 | 108.5, 24.64, 114.25, 30.13 | ('南汉', 2.43) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 柔然 | 555 | 18.12 | 122.49, 49.24 | 118.81, 46.66, 126.07, 51.66 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北宋 | 1127 | 17.64 | 108.93, 31.57 | 105.33, 3.82, 117.84, 39.59 | ('南宋', 189.77), ('金', 59.02) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 南匈奴 | 216 | 16.87 | 108.41, 40.36 | 105.2, 37.62, 112.31, 42.46 | ('东汉', 3.68) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 夫余 | 220 | 11.42 | 126.51, 45.03 | 123.11, 43.06, 130.24, 46.67 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 夫余 | 494 | 11.42 | 126.51, 45.03 | 123.11, 43.06, 130.24, 46.67 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 吴越 | 978 | 10.68 | 120.23, 29.32 | 118.03, 25.67, 122.84, 31.87 | ('北宋', 1.13) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 闽 | 945 | 10.41 | 117.97, 25.97 | 115.86, 23.55, 120.46, 28.31 | ('南唐', 0.83) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 高句丽 | 220 | 9.88 | 127.6, 42.43 | 124.31, 40.22, 131.32, 44.51 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 大蒙古国 | 1271 | 9.09 | 106.27, 30.93 | 105.0, 27.67, 112.74, 32.93 | ('元', 753.93), ('高昌回鹘', 45.8) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 唃厮啰国 | 1104 | 8.88 | 101.69, 35.7 | 98.92, 33.1, 106.06, 37.59 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 西突厥 | 657 | 8.5 | 75.64, 38.74 | 73.5, 35.59, 78.36, 40.68 | ('唐朝', 18.76) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 高句丽 | 668 | 8.38 | 128.07, 42.66 | 123.52, 39.75, 131.32, 44.51 | ('唐朝', 2.32) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 秦国 | -221 | 8.13 | 109.16, 39.55 | 105.2, 24.49, 122.95, 41.94 | ('秦朝', 187.24), ('卫国', 0.61) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 吴国 | -473 | 7.02 | 119.39, 32.73 | 117.16, 30.38, 121.98, 34.48 | ('越国', 3.65), ('楚国', 3.06) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后秦 | 417 | 6.85 | 108.79, 36.58 | 105.35, 33.58, 111.25, 39.59 | ('夏', 9.31), ('东晋', 1.29) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后唐 | 936 | 6.16 | 115.0, 38.86 | 106.36, 32.02, 119.87, 42.62 | ('后晋', 67.82), ('辽', 9.94) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北齐 | 577 | 5.84 | 115.28, 40.84 | 111.89, 39.05, 121.01, 42.62 | ('北周', 63.23) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 燕 | 913 | 5.73 | 117.32, 40.69 | 114.14, 38.74, 120.65, 42.39 | ('晋', 0.84) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 大燕 | 763 | 5.67 | 116.53, 41.34 | 113.82, 40.19, 119.25, 42.62 | ('唐朝', 82.44) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 金 | 1234 | 5.59 | 117.27, 33.8 | 105.18, 32.41, 129.8, 42.78 | ('大蒙古国', 202.81) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 定难军 | 1038 | 5.27 | 103.57, 38.4 | 97.4, 36.67, 110.93, 39.78 | ('西夏', 9.52) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北周 | 581 | 5.26 | 117.47, 39.58 | 111.41, 30.7, 121.3, 42.39 | ('隋朝', 181.84) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 夏 | 431 | 4.83 | 108.71, 36.18 | 105.35, 34.88, 110.55, 37.5 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后凉 | 403 | 4.13 | 102.87, 38.22 | 101.34, 36.67, 104.21, 39.46 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 甘州回鹘 | 1036 | 3.92 | 96.38, 40.55 | 94.77, 39.63, 98.33, 41.8 | ('定难军', 9.42) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 吴（杜伏威） | 619 | 3.53 | 118.59, 31.31 | 117.03, 29.95, 119.98, 32.61 | ('吴（李子通）', 1.19) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 前秦 | 394 | 3.32 | 108.14, 34.07 | 104.58, 31.71, 111.03, 35.18 | ('后秦', 16.16), ('后燕', 15.17), ('东晋', 4.87), ('北魏', 0.83), ('西秦', 0.73) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 辽 | 1125 | 3.26 | 116.09, 41.59 | 113.82, 39.89, 119.73, 42.62 | ('金', 197.91), ('北宋', 2.06) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北燕 | 436 | 3.16 | 119.81, 40.68 | 117.21, 39.12, 123.69, 42.39 | ('北魏', 1.76) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 南诏 | 902 | 2.96 | 98.11, 29.85 | 97.07, 28.44, 99.11, 31.15 | ('大长和', 34.28), ('唐朝', 4.06) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 西秦 | 431 | 2.79 | 103.42, 35.88 | 101.62, 34.84, 104.91, 37.0 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北魏 | 534 | 2.55 | 112.17, 40.61 | 110.23, 32.38, 121.49, 41.39 | ('东魏', 71.91), ('西魏', 65.54), ('梁', 1.18) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后突厥 | 745 | 2.45 | 116.08, 41.31 | 113.82, 40.57, 118.56, 42.01 | ('回鹘汗国', 129.09), ('唐朝', 1.77) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 越国 | -306 | 2.42 | 118.18, 27.35 | 117.0, 26.24, 122.83, 31.18 | ('楚国', 12.56) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 南越 | -111 | 2.38 | 117.85, 24.72 | 116.9, 23.53, 119.05, 25.94 | ('西汉', 42.33) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 楼烦 | -306 | 2.13 | 107.75, 39.28 | 106.72, 38.28, 114.13, 40.74 | ('赵国', 3.7), ('魏国', 0.87) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 㠱方 | -1046 | 1.92 | 118.55, 41.11 | 116.68, 40.19, 120.05, 42.39 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 燕国 | -222 | 1.78 | 116.52, 40.21 | 115.43, 38.75, 125.79, 43.49 | ('秦朝', 22.38), ('秦国', 10.77) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 南凉 | 414 | 1.65 | 101.88, 36.64 | 100.87, 35.82, 102.79, 37.47 | ('西秦', 0.95) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 北凉 | 439 | 1.5 | 89.26, 42.66 | 88.46, 41.36, 89.96, 43.63 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 前蜀 | 925 | 1.47 | 107.59, 33.1 | 106.64, 32.15, 108.28, 33.88 | ('后唐', 56.98) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 蔡国 | -447 | 1.33 | 114.18, 32.92 | 113.1, 32.28, 115.22, 33.53 | ('楚国', 1.26) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后周 | 960 | 1.33 | 105.16, 33.41 | 104.28, 32.59, 117.4, 34.68 | ('北宋', 40.98), ('辽', 1.04) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 吴 | 937 | 1.3 | 115.36, 30.42 | 114.04, 29.72, 116.14, 31.27 | ('南唐', 37.92), ('吴越', 0.65) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 秦（薛举） | 618 | 1.23 | 103.67, 36.36 | 102.6, 35.42, 106.07, 37.0 | ('唐朝', 4.62) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 秦（薛仁杲） | 618 | 1.23 | 103.67, 36.36 | 102.6, 35.42, 106.07, 37.0 | ('唐朝', 4.62) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 西梁 | 587 | 1.21 | 112.3, 30.04 | 111.24, 29.44, 113.32, 30.66 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 翟魏 | 392 | 1.13 | 115.36, 35.57 | 114.26, 34.56, 116.12, 36.41 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 燕（罗艺） | 623 | 1.07 | 117.95, 40.82 | 116.07, 40.19, 119.25, 41.39 | ('唐朝', 5.75), ('东突厥', 2.32), ('燕（高开道）', 1.65) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 郯国 | -414 | 1.04 | 118.92, 34.49 | 118.08, 33.89, 119.82, 35.12 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 西周 | -771 | 0.85 | 108.76, 34.06 | 107.66, 33.69, 109.82, 34.66 | ('秦国', 0.77) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后晋 | 947 | 0.84 | 107.2, 37.61 | 106.06, 34.14, 117.34, 38.41 | ('后汉', 67.18), ('辽', 0.53) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 晋 | 923 | 0.81 | 111.73, 40.17 | 111.03, 39.51, 116.25, 40.69 | ('后唐', 24.9) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 莒国 | -431 | 0.71 | 119.08, 35.49 | 118.57, 35.01, 119.67, 36.04 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 后梁 | 923 | 0.7 | 113.87, 32.56 | 111.96, 31.43, 121.49, 37.58 | ('后唐', 32.8) | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 龙方 | -1046 | 0.68 | 109.93, 36.88 | 109.21, 36.28, 110.5, 37.5 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 州来国 | -529 | 0.58 | 116.56, 32.49 | 115.92, 31.9, 117.07, 33.0 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 黄国 | -648 | 0.58 | 114.75, 31.55 | 114.16, 30.4, 115.38, 32.38 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 焦国 | -775 | 0.52 | 111.09, 34.39 | 110.36, 34.09, 111.83, 34.74 |  | 0.0 | True | territory held in the fall year is held by no state the year after |
| handover_gap | 突厥 | 581 | 36.65 | 110.12, 47.51 | 85.53, 43.03, 122.88, 53.34 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 北羌 | -1046 | 2.24 | 110.57, 38.86 | 108.94, 37.81, 112.78, 39.98 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 鬼方 | -1046 | 1.19 | 111.74, 38.36 | 109.83, 37.28, 113.09, 39.15 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 雀方 | -1046 | 0.81 | 116.62, 29.11 | 116.03, 28.34, 117.09, 29.7 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 湔方 | -1046 | 0.79 | 111.1, 38.21 | 110.5, 37.61, 111.84, 38.73 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 缶方 | -1046 | 0.79 | 111.1, 38.21 | 110.5, 37.61, 111.84, 38.73 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 呂 | -1046 | 0.78 | 111.05, 38.12 | 110.5, 37.61, 111.58, 38.73 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 髳方 | -1046 | 0.78 | 111.05, 38.12 | 110.5, 37.61, 111.58, 38.73 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 彭方 | -1046 | 0.59 | 111.1, 37.84 | 110.5, 37.34, 111.61, 38.24 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 亘方 | -1046 | 0.58 | 110.17, 37.41 | 109.49, 36.94, 110.7, 37.8 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 沚方 | -1046 | 0.57 | 110.48, 37.59 | 109.95, 36.94, 111.1, 38.39 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 召方 | -1046 | 0.51 | 111.61, 38.69 | 111.21, 38.08, 112.02, 39.25 |  |  | False | territory held in the fall year is held by no state the year after |
| handover_gap | 耳 | -1046 | 0.5 | 111.74, 38.94 | 111.21, 38.48, 112.3, 39.4 |  |  | False | territory held in the fall year is held by no state the year after |

## 3. 灭亡后残留标签

control 区间超出终年 +1 即报（标签由区间决定，几何覆盖去不掉名字）；3b 为时间轴色带的同类超期。

_无发现。_

## 4. 裸地

县总数 2728。
判定：某县未被任何在世国家覆盖、且接壤县中至少一半已被覆盖，即为内洞（边疆外围无人区不报）。县面积为该县本身面积（平方度），不是裸露面积。表按县面积从大到小排（最显眼的洞在前）；同县多年重复出现只计多年，完整清单见 JSON。

按年份分段：-2600..-1001 752 条；-1000..-501 9980 条；-500..-1 3223 条；0..499 2183 条；500..999 3902 条；1000..1912 852 条。

按县面积分段（平方度）：>=1.0 1770 条；0.5-1.0 1019 条；0.1-0.5 10524 条；<0.1 7579 条。其中 <0.1 的多为现代城区小辖区在历史疆域数据里的碎片，逐条对照疆域来源复核，优先处理面积大的。

出现最多的县（县，年单元数）：沙坡头区（640502）208 次、红寺堡区（640303）195 次、且末县（652825）186 次、中宁县（640521）162 次、留坝县（610729）159 次、市中区（370103）157 次、天桥区（370105）157 次、龙口市（370681）157 次、坊子区（370704）157 次、奎文区（370705）157 次、杨陵区（610403）153 次、佛坪县（610730）153 次、旬邑县（610429）141 次、东明县（371728）137 次、垦利区（370505）135 次。

回归核对（此前已修的洞不应再出现）：巴蜀 617-622 年：0 条；贵州 420-430 年：0 条；贵州 500-510 年：0 条；河北 915-915 年：0 条。

清单（按县面积从大到小）：

| 年份 | 县 | 区划码 | 县面积（平方度） | 县质心（经度, 纬度） | 接壤县已覆盖 |
| --- | --- | --- | --- | --- | --- |
| 1007 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1008 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1028 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1032 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1036 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1037 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1038 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1039 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1105 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1115 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1122 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1123 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1124 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1125 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1126 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1127 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1128 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1131 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1134 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1141 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1206 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1213 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1215 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1216 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1218 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1219 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1220 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1227 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1228 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| 1233 | 若羌县 | 652824 | 20.61 | 89.75, 38.93 | 1/2 |
| -232 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -230 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -229 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -228 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -227 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -225 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -224 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -223 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -222 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -221 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -220 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -215 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| -214 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 49 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 56 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 221 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 229 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 238 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 263 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 264 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 265 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 266 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 280 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 281 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 296 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 301 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 304 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 307 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 310 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 313 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 314 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 316 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 317 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 319 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 323 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 324 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 329 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 330 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 334 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 337 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 347 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 348 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 350 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 351 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 352 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 353 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 357 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 370 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 371 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 372 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 373 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 376 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 377 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 383 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 384 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 385 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 386 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 388 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 393 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 394 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 395 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 397 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 398 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 400 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 402 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 403 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 404 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 405 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 407 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 408 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 410 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 411 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 413 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 414 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 415 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 417 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 418 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 420 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 421 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 422 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 423 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 427 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 432 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 436 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 437 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 439 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 440 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 443 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 444 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 469 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 479 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 480 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 495 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 498 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 763 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 764 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 783 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 784 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 785 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 843 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 848 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 860 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 866 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 881 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 884 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 885 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 896 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 902 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 903 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 907 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 908 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 909 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 910 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 911 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 913 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 914 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 916 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 917 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 918 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 923 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 924 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 925 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 926 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 927 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 928 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 929 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 930 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 932 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 934 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 936 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 937 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 938 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 945 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 946 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 947 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 948 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 951 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 952 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 955 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 958 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 959 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 960 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 961 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 963 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 964 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 965 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 966 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 971 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 972 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 975 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 976 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 978 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 979 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 980 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 1002 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 1006 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 2/2 |
| 1007 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1008 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1028 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1032 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1036 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1037 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1038 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1039 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1105 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1115 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1122 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1123 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1124 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |
| 1125 | 且末县 | 652825 | 14.24 | 85.49, 38.07 | 1/2 |

_以上为前 200 行，共 20892 行；完整清单见 sweep_residual_findings.json。_


## 5. 标签与填色错位

评估年份为全部控制边界年。锚点为最大分量最大内切圆心（与渲染器同一定义）；“被后绘国家覆盖”指锚点落在当年绘图顺序更靠后的国家几何内，即渲染后标签会坐在邻国填色上。

判读：被覆盖的锚点不等于屏幕上标签一定错位——渲染器对锚点不可用时有备用落点（另选锚点 / 引线标签），本表列出的是“默认锚点不可用、必须走备用方案”的集合，须按逐帧核验清单 F4 在渲染帧上逐一确认，不得直接当作错位数。锚点半径越大，图内标签越可能受影响，表按半径从大到小排。

按年份分段：-2600..-1001 340 条；-1000..-501 2425 条；-500..-1 320 条；0..499 83 条；500..999 72 条；1000..1912 24 条。

按锚点内切半径分段（度）：>=1 147 条；0.15-1 1827 条；<0.15 1290 条；中位数 0.171 度。

出现最多的国家：滕国 126 次、鲁国 110 次、任国 110 次、费国 109 次、詹国 109 次、曹国 104 次、随国 97 次、郯国 94 次、宋国 88 次、郑国 86 次、厉国 84 次、郕国 79 次、鄅国 76 次、舒鸠国 74 次、董氏 68 次。

清单（按锚点半径从大到小）：

| 类型 | 年份 | 国家 | 区域键 | 锚点（经度, 纬度） | 锚点内切半径（度） | 覆盖方国家 | 覆盖方区域键 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anchor_covered_by_later_state | 1912 | 中华民国 | 中华民国_1912 | 107.85, 32.27 | 9.231 | 陕系 | 陕系_1911 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1912 | 清 | 清_1911 | 88.87, 37.02 | 8.42 | 中华民国 | 中华民国_1912 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 23 | 新朝 | 新朝_14 | 112.1, 30.2 | 7.643 | 更始汉 | 更始汉_23 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 617 | 隋朝 | 隋朝_589 | 112.55, 29.53 | 6.898 | 梁（萧铣） | 梁（萧铣）_617 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 618 | 隋朝 | 隋朝_589 | 112.55, 29.53 | 6.898 | 梁（萧铣） | 梁（萧铣）_617 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 9 | 西汉 | 西汉_-28 | 111.67, 29.48 | 5.548 | 新朝 | 新朝_9 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1127 | 北宋 | 北宋_1125 | 111.51, 28.05 | 5.366 | 南宋 | 南宋_1127 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 420 | 刘宋 | 刘宋_420 | 115.62, 30.52 | 5.272 | 东晋 | 东晋_418 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1234 | 大蒙古国 | 大蒙古国_1234 | 85.87, 41.04 | 4.831 | 高昌回鹘 | 高昌回鹘_1227 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 907 | 唐朝 | 唐朝_903 | 110.26, 26.41 | 4.791 | 楚 | 楚_907 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1235 | 大蒙古国 | 大蒙古国_1235 | 84.87, 40.94 | 4.628 | 高昌回鹘 | 高昌回鹘_1227 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1271 | 大蒙古国 | 大蒙古国_1253 | 107.84, 37.35 | 4.44 | 元 | 元（元朝）_1271 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 403 | 东晋 | 东晋_347 | 114.46, 27.05 | 4.27 | 桓楚 | 桓楚_403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 404 | 东晋 | 东晋_347 | 114.46, 27.05 | 4.27 | 桓楚 | 桓楚_403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 502 | 南齐 | 南齐_479 | 114.46, 27.05 | 4.268 | 梁 | 梁_502 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 479 | 刘宋 | 刘宋_469 | 114.26, 26.73 | 3.97 | 南齐 | 南齐_479 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1645 | 清 | 清_1645 | 114.79, 36.13 | 3.721 | 大顺 | 大顺_1644 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1636 | 后金 | 后金_1634 | 127.18, 45.74 | 3.582 | 清 | 清_1636 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 376 | 前秦 | 前秦_376 | 105.27, 32.26 | 3.567 | 东晋 | 东晋_347 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 377 | 前秦 | 前秦_376 | 105.27, 32.26 | 3.567 | 东晋 | 东晋_347 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 280 | 东吴 | 东吴_229 | 113.75, 26.3 | 3.563 | 西晋 | 西晋_280 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 265 | 曹魏 | 曹魏_263 | 115.08, 35.99 | 3.548 | 西晋 | 西晋_265 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 926 | 渤海国 | 渤海国_737 | 126.92, 45.41 | 3.543 | 辽 | 辽_926 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1250 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1199 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1179 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1118 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1099 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1096 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1050 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1046 | 商朝 | 商朝_-1250 | 113.63, 35.93 | 3.515 | 唐方 | 唐方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 557 | 梁 | 梁_554 | 116.31, 27.67 | 3.43 | 陈 | 陈_557 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 534 | 北魏 | 北魏_505 | 113.26, 36.33 | 3.287 | 东魏 | 东魏_534 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 577 | 北齐 | 北齐_573 | 114.28, 37.22 | 3.177 | 北周 | 北周_577 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 589 | 陈 | 陈_578 | 113.12, 25.83 | 3.154 | 隋朝 | 隋朝_589 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -221 | 秦国 | 秦国_-223 | 111.1, 33.07 | 3.107 | 秦朝 | 秦朝_-221 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1234 | 金 | 金_1233 | 114.48, 37.14 | 2.981 | 大蒙古国 | 大蒙古国_1234 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 936 | 后唐 | 后唐_934 | 113.59, 36.18 | 2.949 | 后晋 | 后晋_936 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 347 | 成汉 | 成汉_334 | 102.44, 30.03 | 2.927 | 东晋 | 东晋_347 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1125 | 辽 | 辽_1123 | 123.87, 47.43 | 2.866 | 金 | 金_1125 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 663 | 吐谷浑 | 吐谷浑_500 | 94.03, 35.4 | 2.794 | 吐蕃 | 吐蕃_663 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 370 | 前燕 | 前燕_352 | 114.03, 36.66 | 2.714 | 前秦 | 前秦_370 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 550 | 东魏 | 东魏_534 | 114.93, 36.99 | 2.581 | 北齐 | 北齐_550 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 925 | 前蜀 | 前蜀_911 | 102.04, 30.36 | 2.463 | 后唐 | 后唐_925 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 36 | 成家 | 成家_25 | 101.94, 30.16 | 2.421 | 东汉 | 东汉_36 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 965 | 后蜀 | 后蜀_955 | 103.13, 30.82 | 2.268 | 北宋 | 北宋_965 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 960 | 北宋 | 北宋_960 | 114.12, 34.62 | 2.236 | 后周 | 后周_959 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 557 | 西魏 | 西魏_554 | 107.39, 35.47 | 2.173 | 北周 | 北周_557 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 581 | 北周 | 北周_577 | 105.71, 31.38 | 2.139 | 隋朝 | 隋朝_581 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1250 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1199 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1179 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1118 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1099 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1096 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1050 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1046 | 唐方 | 唐方_-1250 | 110.95, 37.14 | 2.076 | 去 | 去_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 386 | 前秦 | 前秦_383 | 110.9, 37.05 | 2.069 | 西燕 | 西燕_386 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 388 | 前秦 | 前秦_383 | 110.9, 37.05 | 2.069 | 西燕 | 西燕_386 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 393 | 前秦 | 前秦_383 | 110.9, 37.05 | 2.069 | 西燕 | 西燕_386 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 394 | 前秦 | 前秦_383 | 110.9, 37.05 | 2.069 | 后燕 | 后燕_394 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 25 | 更始汉 | 更始汉_23 | 113.03, 34.0 | 2.066 | 东汉 | 东汉_25 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 329 | 前赵 | 前赵_323 | 111.34, 37.35 | 2.029 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1250 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1199 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1179 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1118 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1099 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1096 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1050 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 林方 | 林方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1046 | 东夷（九夷） | 东夷（九夷）_-2600 | 118.47, 32.96 | 1.979 | 徐国 | 徐国_-1046 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 628 | 东突厥 | 东突厥_583 | 119.79, 44.63 | 1.96 | 薛延陀 | 薛延陀_628 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 629 | 东突厥 | 东突厥_583 | 119.79, 44.63 | 1.96 | 薛延陀 | 薛延陀_628 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 630 | 东突厥 | 东突厥_583 | 119.79, 44.63 | 1.96 | 薛延陀 | 薛延陀_628 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 744 | 回鹘汗国 | 回鹘汗国_744 | 119.79, 44.63 | 1.96 | 后突厥 | 后突厥_691 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 745 | 回鹘汗国 | 回鹘汗国_744 | 119.79, 44.63 | 1.96 | 后突厥 | 后突厥_691 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 971 | 南汉 | 南汉_951 | 109.6, 23.6 | 1.934 | 北宋 | 北宋_971 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 928 | 大长和 | 大长和_902 | 101.05, 24.32 | 1.899 | 大天兴 | 大天兴_928 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 929 | 大天兴 | 大天兴_928 | 101.05, 24.32 | 1.899 | 大义宁 | 大义宁_929 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 937 | 大义宁 | 大义宁_929 | 101.05, 24.32 | 1.899 | 大理 | 大理_937 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1253 | 大理 | 大理_937 | 101.05, 24.32 | 1.899 | 大蒙古国 | 大蒙古国_1253 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 947 | 后晋 | 后晋_936 | 112.58, 34.86 | 1.89 | 后汉 | 后汉_947 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1279 | 南宋 | 南宋_1276 | 109.27, 23.45 | 1.865 | 元 | 元（元朝）_1279 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -228 | 秦国 | 秦国_-228 | 112.06, 37.26 | 1.852 | 魏国 | 魏国（战国）_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -227 | 秦国 | 秦国_-228 | 112.06, 37.26 | 1.852 | 魏国 | 魏国（战国）_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 902 | 南诏 | 南诏_860 | 101.01, 24.4 | 1.84 | 大长和 | 大长和_902 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -111 | 南越 | 南越_-204 | 109.37, 23.65 | 1.817 | 西汉 | 西汉_-111 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -223 | 楚国 | 楚国_-256 | 112.66, 30.31 | 1.779 | 秦国 | 秦国_-223 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 937 | 吴 | 吴_918 | 119.02, 32.73 | 1.694 | 南唐 | 南唐_937 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 323 | 前凉 | 前凉_301 | 104.73, 35.24 | 1.693 | 前赵 | 前赵_323 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 324 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 前赵 | 前赵_323 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 329 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 前赵 | 前赵_323 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 330 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 334 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 337 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 347 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 348 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 350 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 351 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 后赵 | 后赵_329 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 376 | 前凉 | 前凉_324 | 104.73, 35.24 | 1.693 | 前秦 | 前秦_376 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1006 | 于阗国 | 于阗国_-232 | 81.87, 37.93 | 1.555 | 喀喇汗国 | 喀喇汗国_1006 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 619 | 凉（李轨） | 凉（李轨）_618 | 95.39, 40.02 | 1.549 | 唐朝 | 唐朝_619 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 421 | 西凉 | 西凉_405 | 95.56, 40.07 | 1.517 | 北凉 | 北凉_421 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 410 | 南燕 | 南燕_398 | 117.86, 36.34 | 1.509 | 东晋 | 东晋_410 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1250 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1199 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1179 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1118 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1099 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1096 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1050 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -1046 | 羌方 | 羌方_-1250 | 95.27, 40.09 | 1.478 | 犬方 | 犬方_-1250 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 36 | 河西 | 河西_23 | 95.39, 40.09 | 1.475 | 东汉 | 东汉_36 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 923 | 后梁 | 后梁_910 | 117.96, 36.17 | 1.433 | 后唐 | 后唐_923 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 394 | 西燕 | 西燕_386 | 112.27, 37.66 | 1.417 | 后燕 | 后燕_394 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 975 | 南唐 | 南唐_958 | 115.65, 27.96 | 1.394 | 北宋 | 北宋_975 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 923 | 晋 | 晋_913 | 112.14, 37.34 | 1.365 | 后唐 | 后唐_923 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -28 | 夜郎 | 夜郎_-109 | 106.08, 26.39 | 1.29 | 西汉 | 西汉_-28 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -334 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-334 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -333 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-334 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -328 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-334 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -326 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-334 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -316 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -315 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -312 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -306 | 越国 | 越国_-475 | 120.47, 29.27 | 1.145 | 楚国 | 楚国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -306 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -305 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -300 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -296 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-296 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -295 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-296 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -286 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-286 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -285 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-286 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -280 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-286 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -276 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-286 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -272 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -271 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -260 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -256 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -255 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -249 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -248 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -232 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-272 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -230 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-230 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -229 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-230 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -228 | 魏国 | 魏国（战国）_-306 | 112.05, 38.16 | 1.12 | 赵国 | 赵国_-230 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -111 | 冉駹 | 冉駹_-300 | 102.56, 32.26 | 1.026 | 西汉 | 西汉_-111 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 657 | 西突厥 | 西突厥_583 | 83.78, 45.9 | 0.977 | 唐朝 | 唐朝_657 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 621 | 梁（萧铣） | 梁（萧铣）_617 | 112.38, 26.21 | 0.976 | 唐朝 | 唐朝_621 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 618 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 619 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 620 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 621 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 622 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 623 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 624 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 625 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 628 | 梁（梁师都） | 梁（梁师都）_618 | 107.96, 38.81 | 0.912 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -306 | 楼烦 | 楼烦_-600 | 107.98, 39.86 | 0.896 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 220 | 夫余 | 夫余_-200 | 128.22, 45.58 | 0.87 | 夫余 | 夫余_220 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1227 | 西夏 | 西夏_1038 | 105.54, 39.77 | 0.864 | 大蒙古国 | 大蒙古国_1227 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 36 | 代 | 代_23 | 107.12, 41.54 | 0.779 | 匈奴 | 匈奴_36 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -300 | 燕国 | 燕国_-300 | 117.4, 41.44 | 0.754 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -403 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -402 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -400 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -375 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -374 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -367 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -350 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -334 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -333 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -328 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -326 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -316 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -315 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -312 | 魏国 | 魏国（战国）_-403 | 111.53, 37.54 | 0.731 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -403 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -402 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -400 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -375 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -374 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -367 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -350 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -334 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -333 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -328 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -326 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-403 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -316 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -315 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -312 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-316 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -306 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -305 | 燕国 | 燕国_-475 | 117.49, 41.49 | 0.689 | 赵国 | 赵国_-306 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -111 | 邛都 | 邛都_-300 | 102.18, 27.93 | 0.645 | 西汉 | 西汉_-111 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 621 | 夏（窦建德） | 夏（窦建德）_619 | 114.78, 36.91 | 0.635 | 汉东（刘黑闼） | 汉东（刘黑闼）_621 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 1895 | 台湾民主国 | 台湾民主国_1895 | 121.0, 23.9 | 0.606 | 日本（1895–1945） | 日本（1895–1945）_1895 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 34 | 陇西 | 陇西_23 | 107.62, 36.09 | 0.6 | 匈奴 | 匈奴_34 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | -110 | 闽越 | 闽越_-202 | 118.26, 27.38 | 0.59 | 西汉 | 西汉_-110 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 618 | 燕（罗艺） | 燕（罗艺）_618 | 118.15, 40.77 | 0.584 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |
| anchor_covered_by_later_state | 619 | 燕（罗艺） | 燕（罗艺）_618 | 118.15, 40.77 | 0.584 | 东突厥 | 东突厥_583 | label anchor sits on a state drawn later, i.e. on its rendered fill |

_以上为前 200 行，共 3264 行；完整清单见 sweep_residual_findings.json。_


## 附录：逐帧核验步骤（渲染 / 生成帧时，每帧必查）

本清单在成片渲染（或抽帧复核）时逐帧执行；任何一项不通过即停下修数据，
修完重跑全量扫查（`check_residual_sweep.py --mode full`），再重渲受影响的帧。
绝不带着已知残留出片。

### 每帧必查项

| # | 检查项 | 判定标准（通过条件） | 不通过时的处理 |
|---|--------|---------------------|---------------|
| F1 | 标签集合与当年在世国家一致 | 该帧出现的每一个国家名，都在当年 control 区间内（[start, end)，左闭右开）；当年在世的每一个国家都有标签（图内或引线），不多不少 | 核对 control 区间与生卒年：区间错则改区间；国家漏标则查几何 / 标签放置；改完重渲该帧 |
| F2 | 灭亡国家无标签、无填色 | 终年在该帧年份之前的国家，在该帧上既无名字也无填色；其原疆域要么由继承方填色、要么留空（按数据），不得残留原色色块 | 先查 control 区间是否超出终年 +1（标签残留只能改区间，几何覆盖去不掉名字）；再查继承方几何是否覆盖其疆域（填色残留改几何）；两者都改完重渲 |
| F3 | 无裸地 | 该帧中国疆域内没有不属于任何国家的县级区域——被在世国家包围的空白县即为裸地；边疆外围无人区留空是正常的，不算裸地 | 定位空白县（扫查报告第 4 项方法：县覆盖 + 邻县多数已覆盖），按史实补入归属方几何；无法定属的记为待核，不擅自填色 |
| F4 | 标签锚点在几何内 | 每个图内标签的锚点（最大分量最大内切圆心）落在当年该国自己的几何内；引线标签的引线指向该国几何，线不落在邻国填色上 | 锚点在邻国填色上时，先查多边形是否重叠（重叠是数据问题，修几何或绘图顺序）；再查锚点算法是否用了渲染后的填色而非自有多边形；小国放不下则改引线到空处，不得挤进邻国 |
| F5 | 色带与地图颜色一致 | 时间轴上每个在世国家的色带颜色，与地图上同一国家的填色相同；同一国家在全片不换色；同帧相邻 / 承续国家颜色明显不同 | 颜色错则核对颜色表与绘图顺序；承续两国同色则换色后重做颜色审计；不得只改一处 |
| F6 | 色带起止与生卒年一致 | 每个色带只在国家生卒年内出现，建国年起、灭亡年止；灭亡后色带断开不延续；新国家建立 / 灭亡时色带自该年起重新平分 | 色带超期则核对 lanes 区间与生卒年；色带不断则查区间端点（左闭右开）；改完重做时间轴 |
| F7 | 介绍文字与高亮一致 | 该帧的介绍文字、君主表、高亮国家三者是同一批当事方（建国 1 个，冲突 / 灭国 2 个）；其余国家明显变暗 | 文字与高亮错位则核对事件表与高亮集合；高亮不暗则查变暗强度；改完重渲该帧 |
| F8 | 无重叠标签、无 stray 线 | 标签互不重叠；引线不交叉、不穿过其他标签与固定面板；分界线只出现在国界上，不出现在某国填色内部 | 重叠先查标签放置顺序（大国先标）与引线落点；国界内的 stray 线按多边形重叠处理（修数据或绘图顺序），不得只改颜色遮盖 |

### 执行方式

- **全量渲染时**：每段（每关键年）至少抽首、末两帧按上表全查；有疆域变化的年份逐年抽帧；其余年份按段抽查。
- **抽帧复核时**：优先复核扫查报告列出问题的年份前后各一帧，以及每个国家建立 / 灭亡当年的帧。
- **记录**：每帧记录年份、通过 / 不通过、问题清单；不通过的帧修完后必须重渲并重查该帧，不得以“同类问题已修”代替复查。
- **放行条件**：全部抽查帧 F1–F8 通过，且全量扫查五项零新增发现，方可交付。
