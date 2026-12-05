#!/usr/bin/env python3
"""621 Xiao Xian residual -> Tang (user decision 2026-12-01).

Background: Xiao Xian fell in 621, but Tang's 621 change only absorbed
25.64/35.28 of his base; 9.64 sq deg in Yuebei/Guidong stayed
Xiao-Xian-coloured with a "梁（萧铣）" label on the 621 frame.
User 2026-12-01: assign it to Tang.

County check: residual = 55 counties: 6.89 sq deg Xiao-Xian-only
(38 counties: Qingyuan 8, Hezhou 5, Guilin 16, Liuzhou 9);
1.11 sq deg Wuzhou 7 counties also inside Feng Ang's polygon;
1.64 sq deg Shaoguan 10 counties inside Feng Ang's AND Chu's polygons.
The 2.75 dual/triple-claim border is PRE-EXISTING data ambiguity
(Xiao Xian base already overlapped Feng Ang 2.75 and Chu 1.64).
Xiao Xian's sources (Tan Qixiang Atlas, 人教版: 势力"南至交趾") put
Wuzhou/Shaoguan in his sphere; Feng Ang's cited core is the southern
coastal cities and Chu's core is 赣州 -- no county is definitively
Feng Ang's (or Chu's). Per the user decision the whole residual goes
to Tang's 621 change; the 2.75 is documented, not hidden. Draw order
(config regions: 楚_616 < 萧铣_617 < 冯盎_618 < 唐朝_621) makes Tang win
the clip at 621, so the whole residual renders Tang-yellow and Xiao
Xian's visible geometry at 621 becomes 0 (no label).

What changes: Tang 621 change 212.05 -> ~221.69 (+ residual 9.64).
Tang 622+ already contain the residual (leftover 0.004) -- untouched.
Xiao Xian base NOT edited (correct for 618-620); his 621 disappearance
is by Tang's coverage + draw order. merged_states.json untouched.
territory_map.json: Tang 621 units + 广东省/广西壮族自治区.

Backups: dataset/state_polygons.json.bak_before_621residual,
dataset/territory_map.json.bak_before_621residual,
full_video_v1_config.json.bak_before_621residual.
Report: dataset/TERRITORY_621_RESIDUAL_MERGE_REPORT.md
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "dataset", "TERRITORY_621_RESIDUAL_MERGE_REPORT.md")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def main():
    data = load_polys()
    tm = load_tm()
    tang = get_entry(data, "唐朝", 618, 907)
    xiao = get_entry(data, "梁（萧铣）", 617, 621)
    feng = get_entry(data, "冯盎", 618, 622)
    chu = get_entry(data, "楚（林士弘）")
    tang621 = change_geom(tang, 621)
    tang622 = change_geom(tang, 622)
    xiao_base = base_geom(xiao)
    feng_g = base_geom(feng)
    chu_g = version_geom(chu, 621)
    assert abs(tang621.area - 212.05) < 0.05, "Tang 621 moved? %.2f" % tang621.area
    assert abs(xiao_base.area - 35.28) < 0.05, "Xiao base moved? %.2f" % xiao_base.area

    resid = clean(xiao_base.difference(tang621))
    print("Residual area: %.2f bounds %s centroid (%.2f, %.2f)" % (
        resid.area, [round(v, 2) for v in resid.bounds],
        resid.centroid.x, resid.centroid.y))
    assert 9.6 < resid.area < 9.7, "residual %.2f" % resid.area

    # Partition by competing claims (pre-existing overlaps, unchanged).
    only = resid.difference(feng_g).difference(chu_g)
    f_only = resid.intersection(feng_g).difference(chu_g)
    both = resid.intersection(feng_g).intersection(chu_g)
    print("Partition: Xiao-only %.2f, +Feng %.2f, +Feng&Chu %.2f, +Chu %.2f" % (
        only.area, f_only.area, both.area,
        resid.intersection(chu_g).difference(feng_g).area))
    assert abs(only.area - 6.89) < 0.05, "xiao-only %.2f" % only.area
    assert abs(f_only.area - 1.11) < 0.05, "feng-only %.2f" % f_only.area
    assert abs(both.area - 1.64) < 0.05, "triple %.2f" % both.area
    assert resid.intersection(chu_g).difference(feng_g).area < 0.01
    # Pre-existing Xiao Xian overlaps that Tang inherits verbatim:
    assert abs(xiao_base.intersection(feng_g).area - 2.75) < 0.05
    assert abs(xiao_base.intersection(chu_g).area - 1.64) < 0.05
    # Tang 622+ already contain the residual.
    assert resid.difference(tang622).area < 0.01, "622 lacks residual!"

    # New Tang 621.
    new621 = clean(unary_union([tang621, resid]))
    print("Tang 621: %.2f -> %.2f" % (tang621.area, new621.area))
    assert 221.6 < new621.area < 221.8, "new 621 %.2f" % new621.area
    assert resid.difference(new621).area < 0.01
    assert xiao_base.difference(new621).area < 0.01, "Xiao still visible at 621!"

    # No NEW overlap with any other 621-alive state except the inherited
    # Feng Ang (2.75) / Chu (1.64) transfers.
    for s in data["states"]:
        if s is tang or s is xiao:
            continue
        if not (s["start"] <= 621 <= s["end"]):
            continue
        g = version_geom(s, 621)
        if g is None or g.is_empty:
            continue
        old_ov = tang621.intersection(g).area
        new_ov = new621.intersection(g).area
        d = new_ov - old_ov
        if d > 0.01:
            print("  NEW overlap with %s: %.2f -> %.2f (+%.2f)" % (
                s["name"], old_ov, new_ov, d))
            assert s["name"] in ("冯盎", "楚（林士弘）"), \
                "unexpected new overlap %s +%.2f" % (s["name"], d)
            if s["name"] == "冯盎":
                assert abs(d - 2.75) < 0.05, "Feng delta %.2f" % d
            else:
                assert abs(d - 1.64) < 0.05, "Chu delta %.2f" % d
    print("Overlap audit OK: only inherited Feng 2.75 / Chu 1.64 transfers")

    # County centroids for the new point tests.
    for name in ("藤县", "曲江区"):
        g = county_by_name(name)
        print("CENTROID %s (%.2f, %.2f)" % (name, g.centroid.x, g.centroid.y))

    # Apply.
    set_change(tang, 621, new621)
    tang["note"] = (tang.get("note") or "") + (
    " 用户定：621年萧铣残留粤北/桂东 9.64 平方度"
    "划归唐。621 变化 212.05→%.2f（+ 韶关/清远/桂林/柳州/梧州/贺州"
    " 55 县）；其中韶关/梧州 2.75 与冯盎、楚既有重叠（数据双重归属，"
    "萧铣基底原已重叠同值，本次由唐继承），渲染按绘制顺序取胜。"
    "详见 dataset/TERRITORY_621_RESIDUAL_MERGE_REPORT.md。"
    % new621.area)
    xiao["note"] = (xiao.get("note") or "") + (
    " 621年灭亡，故地尽归唐：唐621变化收走"
    " 25.64 + 残留粤北/桂东 9.64（用户定）；基底本身未改（618–620 年"
    "正确），621 年消失靠唐覆盖 + 绘制顺序。")
    save_polys(data)

    # territory_map.json
    t = tm_entry(tm, "唐朝", 618)
    ch621 = [c for c in t["changes"] if c["year"] == 621][0]
    assert "广东省" not in ch621["units"] and "广西壮族自治区" not in ch621["units"]
    tm_set_change(t, 621,
    ch621["units"] + ["广东省", "广西壮族自治区"],
    "621 年平萧铣，得其故地（湖北/湖南/重庆巴东）；平王世充/窦建德，"
    "得河南/山东/河北。萧铣残留粤北/桂东（韶关/清远/桂林/柳州/"
    "梧州/贺州，9.64 平方度）一并归唐（用户2026-12-01定；其中韶关/"
    "梧州 2.75 与冯盎、楚既有重叠，数据双重归属，见报告）。"
    "（四川巴蜀已于 618 年归唐，见基底。）")
    x = tm_entry(tm, "梁（萧铣）", 617)
    x["note"] = (x.get("note") or "") + (
    " 621年灭亡，故地尽归唐（含粤北/桂东残留 9.64，用户2026-12-01定；"
    "其中韶关/梧州 2.75 与冯盎、楚既有重叠）。")
    save_tm(tm)

    # Report (geometry + source sections; verification appended after regen).
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("# 621 年萧铣残留划归唐合并报告 (2026-12-01)\n\n")
        f.write("脚本: `fix_621_residual.py` (项目目录); 备份: "
                "`dataset/state_polygons.json.bak_before_621residual` (sha256 `%s`) / "
                "`dataset/territory_map.json.bak_before_621residual` (sha256 `%s`) / "
                "`full_video_v1_config.json.bak_before_621residual` (sha256 `%s`)。\n\n"
                % (sha(os.path.join(BASE, "dataset",
                                    "state_polygons.json.bak_before_621residual")),
                   sha(os.path.join(BASE, "dataset",
                                    "territory_map.json.bak_before_621residual")),
                   sha(os.path.join(BASE,
                                    "full_video_v1_config.json.bak_before_621residual"))))
        f.write("## 面积变化 (平方度)\n\n")
        f.write("| 条目 | 原值 | 改后 | 说明 |\n|---|---|---|---|\n")
        f.write("| 唐 621 | 212.05 | %.2f | + 萧铣残留粤北/桂东 9.64（55 县） |\n" % new621.area)
        f.write("| 唐 622+ | — | — | 未动：已含残留（差值 0.004） |\n")
        f.write("| 梁（萧铣）基底 | 35.28 | 35.28 | 未动（618–620 年正确）；621 年消失靠唐覆盖 + 绘制顺序 |\n")
        f.write("| 冯盎 / 楚（林士弘） | 10.99 / 14.72 | 未动 | 621 年可见几何分别 8.24 / 13.07（被唐覆盖 2.75 / 1.64） |\n")
        f.write("\n## 残留 9.64 的县属划分\n\n")
        f.write("残留 = 萧铣基底 − 唐 621 变化，bounds [108.59, 22.61, 114.75, 29.05]，"
                "质心 (111.44, 24.68)。55 县：\n\n")
        f.write("- **萧铣独占 6.89**（38 县，无争议）：清远 8 县（清新/阳山/清城/佛冈/"
                "英德/连山/连南/连州）、贺州 5 县（昭平/平桂/八步/钟山/富川）、"
                "桂林 16 县（荔浦/平乐/阳朔/恭城/雁山/灵川/灌阳/兴安/全州/资源/"
                "临桂/永福/融安/融水/三江/龙胜）、柳州 9 县（柳江/鱼峰/柳南/柳北/"
                "鹿寨/柳城）。\n")
        f.write("- **与冯盎重叠 1.11**（梧州 7 县）：岑溪/龙圩/长洲/藤县/万秀/苍梧/"
                "蒙山。\n")
        f.write("- **与冯盎、楚三方重叠 1.64**（韶关 10 县）：新丰/翁源/始兴/南雄/"
                "曲江/武江/乳源/浈江/仁化/乐昌。\n")
        f.write("- 与楚独占重叠 0.00。\n\n")
        f.write("## 冯盎/楚是否涉及——核对结论\n\n")
        f.write("2.75（梧州 1.11 + 韶关 1.64）是**既有双重/三方归属**，不是本次"
                "引入：萧铣基底原已与冯盎重叠 2.75、与楚重叠 1.64（大修批与巴蜀"
                "报告均已注明，未修），本次由唐 621 原样继承。县属核对：萧铣方"
                "来源（谭其骧《中国历史地图集》隋末唐初图、人教版唐朝统一战争）"
                "称其势力“南至交趾”，含桂林/柳州/梧州/韶关；冯盎方来源（维基"
                "“冯盎”）所列核心是高州/罗州/广州/玉林/北海/海口等南部沿海"
                "州县，未列梧州/韶关；楚方核心是江西赣州，韶关只是其 TM units"
                "中的边缘市。**没有一县能确证属冯盎（或楚）**，故按用户决定整"
                "体划归唐 621，不作拆分；2.75 在此单独注明。渲染时绘制顺序"
                "（config regions：楚_616 < 萧铣_617 < 冯盎_618 < 唐朝_621）使唐"
                "取胜，残留整体呈唐色；冯盎、楚 621 年标签仍在其南部/江西核心"
                "处，不受影响。\n\n")
        f.write("## 来源\n\n")
        f.write("- 用户2026-12-01定：621年萧铣残留划归唐。\n")
        f.write("- 萧铣疆域：谭其骧《中国历史地图集》隋末唐初图；人教版唐朝统一战争"
                "（萧铣势力东至九江、西至三峡、南至交趾、北至汉水，621 年唐平萧铣；"
                "冯盎 622 年降唐，岭南归唐）。\n")
        f.write("- 几何：残留 = 萧铣基底 − 唐 621 变化（实测 9.64）；县属按 "
                "`counties/` 区县数据逐县核对。\n")
    print("RESULT tang621 %.2f residual %.2f" % (new621.area, resid.area))
    print("WROTE", REPORT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
