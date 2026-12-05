#!/usr/bin/env python3
"""Candidate county-set areas for the bigfix (county data only, fast)."""
import sys
sys.path.insert(0, "/home/hatch/workspace/vibe-knowledge/china-history-5000")
from bigfix_lib import *
from shapely.geometry import box

def cset(label, specs):
    try:
        g = counties_union(specs)
        print(f"SET {label}: {g.area:.2f}")
        return g
    except Exception as e:
        print(f"SET {label}: FAIL {e}")

cset("陇东=庆阳+平凉+天水", [("PREF:6210",), ("PREF:6208",), ("PREF:6205",)])
# 河西五郡：酒泉+张掖+武威+金昌（县）+ 嘉峪关（省几何裁小框，县库无嘉峪关）
hex_ = counties_union([("PREF:6209",), ("PREF:6207",), ("PREF:6206",), ("PREF:6203",)])
jyg = province_geom("甘肃省").intersection(box(98.15, 39.55, 98.65, 39.95))
print(f"SET 河西=酒泉+张掖+武威+金昌: {hex_.area:.2f}; +嘉峪关框: {clean(unary_union([hex_, jyg])).area:.2f} (嘉峪关框 {jyg.area:.2f})")
cset("离石8县", [("离石区",), ("中阳县",), ("柳林县",), ("方山县",), ("交口县",), ("石楼县",), ("临县",), ("兴县",)])
cset("吕梁市全市", [("PREF:1411",)])
cset("襄国=邢台+邯郸", [("PREF:1305",), ("PREF:1304",)])
cset("冀中南=石家庄+邢台+邯郸+定州+安阳", [("PREF:1301",), ("PREF:1305",), ("PREF:1304",), ("定州市",), ("PREF:4105",)])
cset("辽西=朝阳+葫芦岛", [("PREF:2113",), ("PREF:2114",)])
cset("后燕新基底=冀中南+辽西", [("PREF:1301",), ("PREF:1305",), ("PREF:1304",), ("定州市",), ("PREF:4105",), ("PREF:2113",), ("PREF:2114",)])
tz = counties_union([("PREF:1301",), ("PREF:1306",), ("PREF:1305",), ("PREF:1304",), ("PREF:1311",), ("PREF:4105",), ("PREF:3715",)])
print(f"SET 三镇(未去涿州): {tz.area:.2f}")
tz2 = clean(tz.difference(county_by_name("涿州市")))
print(f"SET 三镇(去涿州): {tz2.area:.2f}")
cset("汉中市", [("PREF:6107",)])
cset("汉中/安康", [("PREF:6107",), ("PREF:6109",)])
cset("南阳/信阳15县", [("宛城区",), ("邓州市",), ("唐河县",), ("内乡县",), ("淅川县",), ("西峡县",), ("卢氏县",),
                    ("固始县",), ("罗山县",), ("商城县",), ("光山县",), ("息县",), ("潢川县",), ("淮滨县",), ("新县",)])
cset("南阳市+信阳市全市", [("PREF:4113",), ("PREF:4115",)])
cset("十二郡", [("新野县",), ("商州区",), ("洛南县",), ("丹凤县",), ("郧西县",), ("丹江口市",), ("淅川县",)])
cset("南阳/信阳+十二郡并集", [("宛城区",), ("邓州市",), ("唐河县",), ("内乡县",), ("淅川县",), ("西峡县",), ("卢氏县",),
    ("固始县",), ("罗山县",), ("商城县",), ("光山县",), ("息县",), ("潢川县",), ("淮滨县",), ("新县",),
    ("新野县",), ("商州区",), ("洛南县",), ("丹凤县",), ("郧西县",), ("丹江口市",)])
cset("关中五市+汉中北4县", [("PREF:6101",), ("PREF:6104",), ("PREF:6105",), ("PREF:6103",), ("PREF:6110",),
    ("镇坪县",), ("宁陕县",), ("佛坪县",), ("留坝县",)])
cset("察哈尔=张家口+锡盟", [("PREF:1307",), ("PREF:1525",)])
cset("绥远=呼和浩特+包头+乌兰察布", [("PREF:1501",), ("PREF:1502",), ("PREF:1509",)])
cset("热河=承德+赤峰+朝阳", [("PREF:1308",), ("PREF:1504",), ("PREF:2113",)])
cset("高昌/鄯善/龟兹/焉耆8县", [("高昌区",), ("鄯善县",), ("托克逊县",), ("库车市",), ("焉耆回族自治县",), ("轮台县",), ("尉犁县",), ("和静县",)])
cset("徐州西北=丰县+沛县+萧县+砀山+埇桥", [("丰县",), ("沛县",), ("萧县",), ("砀山县",), ("埇桥区",)])
cset("亳州/阜阳/涡阳=谯城区+涡阳县+颍州区+颍上县", [("谯城区",), ("涡阳县",), ("颍州区",), ("颍上县",)])
cset("城固县", [("城固县",)])
cset("洛阳市", [("PREF:4103",)])
# 台湾省分量
tw = province_geom("台湾省")
parts = list(tw.geoms) if tw.geom_type == "MultiPolygon" else [tw]
isl = [p for p in parts if p.centroid.x >= 120.0]
ph = [p for p in parts if p.centroid.x < 120.0]
print(f"台湾省 total {tw.area:.2f}; 本岛 parts={len(isl)} area={sum(p.area for p in isl):.2f}; 澎湖 parts={len(ph)} area={sum(p.area for p in ph):.2f}")
for p in sorted(parts, key=lambda p: -p.area)[:6]:
    print(f"  TW part area={p.area:.3f} centroid=({p.centroid.x:.2f},{p.centroid.y:.2f}) bounds={[round(v,2) for v in p.bounds]}")
# 台南一带：台湾本岛裁框
main = clean(unary_union(isl))
tn = clean(main.intersection(box(120.0, 22.4, 120.7, 23.4)))
print(f"台南一带(框120.0-120.7,22.4-23.4): {tn.area:.2f}")
