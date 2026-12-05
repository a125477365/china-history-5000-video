#!/usr/bin/env python3
"""Restore Bashu to the Tang 618 base + Badong whole-city proxy to Xiao Xian.

User decisions (2026-12-01):
- Bashu returns to the Tang 618 base. Evidence: 《旧唐书·李孝恭传》/
  吕思勉《隋唐五代史》: in 617 Li Xiaogong recruited 30+ prefectures
  of Bashu for Li Yuan; 620 governor of Kuizhou; 621 led Bashu troops
  from Kuizhou. Sichuan basin (old-base Sichuan part, 43.00) goes back
  into the 618 base. Chongqing (Badong) does NOT go into the Tang base:
  it stays with Xiao Xian's Liang until 621.
- Badong uses the Chongqing whole-city proxy for Xiao Xian (user
  2026-12-01): Chongqing has no county-level data, so the full
  Chongqing municipality geometry (7.71 sq deg, province envelope)
  stands in for Badong (Fengjie/Wushan/Yunyang/Wanzhou/Kaizhou).
  Known + accepted over-coverage: the proxy also paints the Kuizhou
  (Fengjie) area, which historically belonged to Tang, in Xiao Xian's
  colour for 618-620. At 621 Tang takes it all back as Xiao Xian falls.
  (Measured: the Tang 621+ changes ALREADY contain the full 7.71
  Chongqing envelope, so no Tang change geometry needs a Chongqing
  swap -- verified by assertion below.)

What changes:
- Tang base 36.47 -> ~79.47 (+ old-base Sichuan part 43.00)
- Tang 619  72.02 -> ~115.02 (new base + Luoyi + Hexi, rebuilt as in
  merge_bigfix_tang.py; Sichuan disjoint from both additions)
- Tang 621+ : unchanged (already contain Sichuan 43.00 + Chongqing
  7.71); asserted, not rewritten.
- Xiao Xian (梁（萧铣）, 617-621, no changes) base 27.57 -> ~35.28
  (+ Chongqing province envelope 7.71).
- territory_map.json: Tang base/619 units + 四川省, notes updated;
  Xiao Xian note records the Badong proxy.

What does NOT change: no segment/event/year changes (totals stay
73/113/7272/303); B5 Yunnan/Guizhou trimming untouched (622/628+
geometries not rebuilt); merged_states.json untouched (years only);
no Mac sync, no full render, no music, no frame-watch cron.

Backups: dataset/state_polygons.json.bak_before_bashu,
dataset/territory_map.json.bak_before_bashu,
full_video_v1_config.json.bak_before_bashu.
Report: dataset/TERRITORY_BASHU_BADONG_MERGE_REPORT.md
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "dataset", "TERRITORY_BASHU_BADONG_MERGE_REPORT.md")
OLD = os.path.join(BASE, "dataset", "state_polygons_pre_bigfix_merge.json")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def main():
    data = load_polys()
    tm = load_tm()
    old_data = json.load(open(OLD, encoding="utf-8"))
    old_tang = get_entry(old_data, "唐朝", 618, 907)
    old_base = base_geom(old_tang)
    sichuan_prov = province_geom("四川省")
    chongqing_prov = province_geom("重庆市")
    print("Chongqing province envelope area: %.2f" % chongqing_prov.area)
    print("Sichuan province envelope area: %.2f" % sichuan_prov.area)

    # Bashu part: old base's Sichuan portion (basin only; the western
    # plateau, 2.78, was never in the old base -- it is Tuyuhun's).
    sichuan_part = clean(old_base.intersection(sichuan_prov))
    print("Bashu part (old base cap Sichuan): %.2f" % sichuan_part.area)
    assert 42.9 < sichuan_part.area < 43.1, "sichuan part %.2f" % sichuan_part.area
    assert old_base.intersection(chongqing_prov).area > 7.6
    tuyuhun = get_entry(data, "吐谷浑", 313, 663)
    assert sichuan_part.intersection(version_geom(tuyuhun, 619)).area < 0.01, \
        "Bashu overlaps Tuyuhun's western Sichuan!"

    tang = get_entry(data, "唐朝", 618, 907)
    cur_base = base_geom(tang)
    cur619 = change_geom(tang, 619)
    cur621 = change_geom(tang, 621)
    assert abs(cur_base.area - 36.47) < 0.05, "Tang base moved? %.2f" % cur_base.area
    assert abs(cur619.area - 72.02) < 0.05, "Tang 619 moved? %.2f" % cur619.area
    assert abs(cur621.area - 212.05) < 0.05, "Tang 621 moved? %.2f" % cur621.area

    # Tang base: + Bashu (Sichuan only, NO Chongqing).
    new_base = clean(unary_union([cur_base, sichuan_part]))
    print("Tang base: %.2f -> %.2f" % (cur_base.area, new_base.area))
    assert 79.3 < new_base.area < 79.6, "new base %.2f" % new_base.area
    assert sichuan_part.difference(new_base).area < 0.01
    assert new_base.intersection(chongqing_prov).area < 0.01, \
        "Chongqing leaked into Tang base!"

    # Tang 619: rebuild from parts as merge_bigfix_tang.py did.
    luoyi = clean(cur619.difference(cur_base))
    hexi = counties_union([("PREF:6209",), ("PREF:6207",), ("PREF:6206",),
                           ("PREF:6203",), ("CITY:嘉峪关市",)])
    print("Luoyi %.2f Hexi %.2f" % (luoyi.area, hexi.area))
    assert sichuan_part.intersection(luoyi).area < 0.01, "Sichuan overlaps Luoyi"
    assert sichuan_part.intersection(hexi).area < 0.01, "Sichuan overlaps Hexi"
    new619 = clean(unary_union([new_base, luoyi, hexi]))
    print("Tang 619: %.2f -> %.2f" % (cur619.area, new619.area))
    assert 114.9 < new619.area < 115.1, "new 619 %.2f" % new619.area
    assert new619.intersection(chongqing_prov).area < 0.01, \
        "Chongqing leaked into Tang 619!"

    # Tang 621+: must already contain Sichuan + full Chongqing.
    assert sichuan_part.difference(cur621).area < 0.01, "621 lacks Bashu!"
    assert chongqing_prov.difference(cur621).area < 0.01, \
        "621 lacks full Chongqing proxy!"
    print("Tang 621 already contains Bashu %.2f + Chongqing %.2f -- unchanged"
          % (cur621.intersection(sichuan_prov).area,
             cur621.intersection(chongqing_prov).area))
    for c in tang["changes"]:
        if c["year"] < 621:
            continue
        g = shape(c["geometry"])
        assert chongqing_prov.difference(g).area < 0.01, \
            "change %s lacks full Chongqing!" % c["year"]
    print("All Tang changes >=621 contain the full Chongqing envelope -- unchanged")

    # Xiao Xian: base + Chongqing whole-city proxy.
    xiao = get_entry(data, "梁（萧铣）", 617, 621)
    cur_xiao = base_geom(xiao)
    assert abs(cur_xiao.area - 27.57) < 0.05, "Xiao Xian base moved? %.2f" % cur_xiao.area
    assert cur_xiao.intersection(chongqing_prov).area < 0.01
    assert cur_xiao.intersection(sichuan_prov).area < 0.01
    new_xiao = clean(unary_union([cur_xiao, chongqing_prov]))
    print("Xiao Xian base: %.2f -> %.2f" % (cur_xiao.area, new_xiao.area))
    assert 35.2 < new_xiao.area < 35.4, "new Xiao %.2f" % new_xiao.area
    assert chongqing_prov.difference(new_xiao).area < 0.01
    # No overlap with Tang's new 619, nor with any other state alive in 619.
    assert new_xiao.intersection(new619).area < 0.01, "Xiao overlaps Tang 619!"
    # Overlap check: the Chongqing proxy must introduce NO NEW overlap.
    # (Pre-existing overlaps: Xiao base already overlaps 冯盎 2.75 and
    # 楚（林士弘） 1.64 in Lingnan -- NOT caused by this change, NOT fixed
    # here. The proxy itself is in Chongqing, where no 619-alive state
    # has any geometry at all, verified separately.)
    worst_new = (None, 0.0, 0.0)  # name, old overlap, new overlap
    for s in data["states"]:
        if s is xiao or s is tang:
            continue
        if s["start"] <= 619 <= s["end"]:
            g = version_geom(s, 619)
            if g is None:
                continue
            old_ov = cur_xiao.intersection(g).area
            new_ov = new_xiao.intersection(g).area
            assert new_ov - old_ov < 0.01, \
                "NEW overlap introduced with %s: %.2f -> %.2f!" % (s["name"], old_ov, new_ov)
            if new_ov > worst_new[2]:
                worst_new = (s["name"], old_ov, new_ov)
    print("Worst overlap of new Xiao base with another 619-alive state: %s "
          "old %.2f new %.2f (pre-existing, unchanged)"
          % worst_new)
    worst = (worst_new[0], worst_new[2])

    # Apply.
    set_base(tang, new_base)
    set_change(tang, 619, new619)
    tang["note"] = (tang.get("note") or "") + (
        " 【巴蜀恢复2026-12-01】用户定：巴蜀归唐618基底（《旧唐书·李孝恭传》/"
        "吕思勉《隋唐五代史》：617年李孝恭招降巴蜀三十余州）。基底 36.47→%.2f"
        "（+四川盆地 %.2f，旧基底四川部分）；619 同步 72.02→%.2f；621 及以后"
        "变化已含四川/重庆，未动。巴东（重庆）不在618基底内，属萧铣梁国"
        "（全市代理），621年平萧铣后归唐。"
        "详见 dataset/TERRITORY_BASHU_BADONG_MERGE_REPORT.md。"
        % (new_base.area, sichuan_part.area, new619.area))
    set_base(xiao, new_xiao)
    xiao["note"] = (xiao.get("note") or "") + (
        " 【巴东代理2026-12-01】用户定：巴东用重庆全市代理（重庆无县级数据，"
        "几何用重庆市全域 %.2f 平方度）。基底 27.57→%.2f。超覆风险：奉节夔州"
        "一带本属唐，代理涂成萧铣色，用户已知并接受。621年萧铣灭亡，代理随"
        "萧铣故地归唐。" % (chongqing_prov.area, new_xiao.area))
    save_polys(data)

    # territory_map.json
    t = tm_entry(tm, "唐朝", 618)
    assert "四川省" not in t["units"]
    t["units"] = ["陕西省", "山西省", "四川省", "甘肃省", "宁夏回族自治区"]
    t["note"] = t["note"].replace(
        "四川属萧铣梁国、河西属李轨凉国、灵州属梁师都, 均不在 618 年基底内。",
        "四川巴蜀 617 年李孝恭招降三十余州，618 年归唐，在基底内；河西属李轨凉国、"
        "灵州属梁师都、巴东（重庆）属萧铣梁国，均不在 618 年基底内。"
        "（巴东用重庆全市代理，见梁（萧铣）注。）")
    assert "李孝恭招降" in t["note"], "Tang TM base note not updated"
    tm_set_change(t, 619,
                  ["陕西省", "山西省", "四川省", "甘肃省", "宁夏回族自治区",
                   "辽宁省", "河北省"],
                  "619 年二月擒李轨，得河西五郡；罗艺降唐，得幽州/营州。"
                  "巴蜀已在 618 年基底内。")
    tm_set_change(t, 621,
                  ["陕西省", "山西省", "甘肃省", "宁夏回族自治区", "辽宁省",
                   "河北省", "山东省", "河南省", "安徽省", "江苏省", "湖北省",
                   "湖南省", "四川省", "重庆市"],
                  "621 年平萧铣，得其故地（湖北/湖南/重庆巴东）；平王世充/窦建德，"
                  "得河南/山东/河北。（四川巴蜀已于 618 年归唐，见基底。）")
    x = tm_entry(tm, "梁（萧铣）", 617)
    x["note"] = (x.get("note") or "") + (
        " 巴东：重庆全市代理（用户2026-12-01定；重庆无县级数据，几何用重庆市"
        "全域 %.2f 平方度；超覆风险：奉节夔州一带本属唐，代理涂成萧铣色，"
        "用户已知并接受；621年随萧铣故地归唐）。" % chongqing_prov.area)
    save_tm(tm)

    # Report.
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("# 巴蜀归唐 + 巴东代理合并报告 (2026-12-01)\n\n")
        f.write("脚本: `fix_bashu_badong.py` (项目目录); 备份: "
                "`dataset/state_polygons.json.bak_before_bashu` (sha256 `%s`) / "
                "`dataset/territory_map.json.bak_before_bashu` (sha256 `%s`) / "
                "`full_video_v1_config.json.bak_before_bashu` (sha256 `%s`)。\n\n"
                % (sha(os.path.join(BASE, "dataset",
                                    "state_polygons.json.bak_before_bashu")),
                   sha(os.path.join(BASE, "dataset",
                                    "territory_map.json.bak_before_bashu")),
                   sha(os.path.join(BASE,
                                    "full_video_v1_config.json.bak_before_bashu"))))
        f.write("## 面积变化 (平方度)\n\n")
        f.write("| 条目 | 原值 | 改后 | 说明 |\n|---|---|---|---|\n")
        f.write("| 唐基底 (618) | 36.47 | %.2f | + 巴蜀（旧基底四川部分 %.2f，四川盆地；川西高原 2.78 仍属吐谷浑，未加） |\n"
                % (new_base.area, sichuan_part.area))
        f.write("| 唐 619 | 72.02 | %.2f | 新基底 + 罗艺幽州/营州 + 河西五郡（与 merge_bigfix_tang.py 同法重建） |\n"
                % new619.area)
        f.write("| 唐 621 | 212.05 | 212.05 | 未动：已含四川 %.2f + 重庆全域 %.2f |\n"
                % (cur621.intersection(sichuan_prov).area,
                   cur621.intersection(chongqing_prov).area))
        f.write("| 唐 622/628/630+ | — | — | 未动：各版均已含重庆全域 7.71（已逐版断言），四川 663 年后 43.00→36.23 为既有收缩，未动 |\n")
        f.write("| 梁（萧铣）基底 (617–621) | 27.57 | %.2f | + 巴东代理：重庆市全域 %.2f |\n"
                % (new_xiao.area, chongqing_prov.area))
        f.write("\n## 核查\n\n")
        f.write("- 巴蜀部分 = 旧基底 ∩ 四川省（%.2f），与吐谷浑 619 年几何无重叠（<0.01）；"
                "新唐基底/619 均不含重庆（<0.01）。\n" % sichuan_part.area)
        f.write("- 新萧铣基底与唐新 619 几何无重叠（<0.01）；与 619 年在世其他国家最大重叠 "
                "%.2f（%s），为既有重叠（旧基底亦同值，本次新增 0.00，未修）。\n" % (worst[1], worst[0]))
        f.write("- 全部几何经 make_valid 后有效、无自交。\n")
        f.write("- territory_map.json 同步：唐基底/619 units 加四川省，621 注记改“得其故地"
                "（湖北/湖南/重庆巴东）”；梁（萧铣）注记加巴东代理说明。\n")
        f.write("- merged_states.json 未动（唐朝 changes 只有年份，无几何）；"
                "段/事件/帧数不变（73/113/7272/303，见 config 重生成核查）。\n")
        f.write("- B5 云南/贵州羁縻修剪未动（622/628+ 几何未重建）。\n")
        f.write("\n## 来源\n\n")
        f.write("- 用户2026-12-01定：巴蜀归唐618基底；巴东用全市代理给萧铣（超覆风险已知并接受）。\n")
        f.write("- 《旧唐书·李孝恭传》；吕思勉《隋唐五代史》：617年李孝恭招降巴蜀三十余州；"
                "620年为夔州总管；621年率巴蜀兵自夔州。\n")
        f.write("- 几何来源：旧唐基底（`dataset/state_polygons_pre_bigfix_merge.json`）"
                "四川部分；重庆市全域（`china_provinces.json`，实测 7.71 平方度，"
                "此前“8.2”为粗估）。\n")
    print("RESULT tang_base %.2f tang619 %.2f xiao %.2f" %
          (new_base.area, new619.area, new_xiao.area))
    print("RESULT sichuan %.2f chongqing %.2f worst_overlap %s %.2f" %
          (sichuan_part.area, chongqing_prov.area, worst[0], worst[1]))
    print("WROTE", REPORT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
