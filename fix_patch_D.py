#!/usr/bin/env python3
"""中国5000年历史视频 — D组（隋唐五代）修复补丁 fix_patch_D.py

来源：AUDIT_CHRONICLE_SYNTHESIS.md（§2.4 D-L1、§3.4 D-E1..D-D5、§4.4 D-U1..U7、
§5 P8）+ AUDIT_CHRONICLE_D_SUITANG.md 全文（每条均有史书名+卷+原文引文，修复
依据以它为准；报告里没有给出新值的不编、不猜）。

修复范围（用户已定按意见修）：
  L1  归义军 851-1036 漏收（map-only 新增）
  E1  后周基底缺山西南部+陕西大部（补）
  E2  薛延陀基底多绘内蒙古南部（剔）
  E3  大燕基底五省全省+全程不收缩（缩到实控并按年份收缩）
  E4  南唐951年变化漏绘湖南大部（补）
  E5  高昌回鹘基底含敦煌（剔；与L1配合）
  E6  魏博六州划归晋早约5年（910变化→915年六月；913变化同源，一并修）
  E7  唐几何迟绘河南南部南阳/邓州618-621年（补到618）
  E8  隋朝君主表 source 注记“杨浩在位不足两月”→约五月
  D1  后唐 territory_map 基底单位表含四川诸县（删）
  D2  辽 territory_map 注记“938年割让”措辞（936年约割、938年接管）
  D3  辽多边形911/913两个早于建国916的变化（删）
  D4  武周基底注记“基底＝唐763年变化几何”措辞不严（改措辞）
  D5  甘州回鹘、高昌回鹘 territory_map 单位表含敦煌市（删；高昌见E5）
  P8  隋迄618口径：618段 notes 已有说明则不动（本补丁只核对，不断言）

三处镜像同步（总指挥 2026-12-01 补充）：
  同一国家 datum 在 merged_states.json / dataset/all_states.json /
  dataset/period_05_sui_tang_song_yuan.json 三处镜像；本补丁对上述修复中
  涉及的字段（territory 等）三处同步改，归义军在 period_05 里加行，否则
  一次重建（build_merged_states.py）即回退。build_merged_states.py 按
  (name, start, end) 查 period 文件，故 period_05 里两处既有滞后也一并同步：
  辽始年 907→916（merged/all 已修为 916，period_05 仍为 907，键失配会使重建
  查不到 period 文件；notes 同步为 all_states 的 916 口径句），晋 notes
  “911年灭燕”→“913年灭燕”（period_05 自身 territory 字段即 913 年，与
  all_states/merged 及多边形 913 变化 event 一致）。

纪律：
  * 本脚本只改正式数据文件（由总指挥统一应用），不碰 AUDIT_*、RULES.md、
    skill 文件、timeline_engine.py、territories.py、gen_full_config.py、
    full_video_v1_config.json；不渲染、不推 GitHub。
  * state_polygons.json（~200MB 单行）绝对不 json.load 整文件：只用
    polytools.py（find_entries / replace_entry / append_entry）逐条改；
    县级几何用 bigfix_lib.py 的县查找，一次只算一个国家，算完释放引用。
  * 开头校验基线：任一基线值不符即报错退出，不写任何文件。
  * 先算出全部新几何并校验，再写文件；中途失败须从备份恢复后重跑，
    不要在已部分打补丁的文件上重跑。
  * 未核实项（D-U1..U7）一律不动，见 FIX_REPORT_D.md。

用法：
  python3 fix_patch_D.py [--root DIR]     # 默认 DIR = 本脚本所在目录
  测试：先把要改的文件拷到 /tmp/fix_D/ 下跑本补丁，验证通过后再交总指挥。
"""
import argparse
import bisect
import ctypes
import gc
import json
import os
import sys


def _rss_mb():
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024.0
    except Exception:
        return -1.0
    return -1.0


def log_rss(tag):
    print("  [RSS %.0f MB] %s" % (_rss_mb(), tag), flush=True)


def trim():
    """把已释放的堆内存还给 OS（state_polygons.json 文本每次读入约 1.8GB 峰值，
    须在阶段之间主动归还，否则多次调用叠加易触 6GB 上限）。"""
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import polytools as pt  # noqa: E402
from bigfix_lib import (  # noqa: E402
    clean,
    counties_by_prefix,
    counties_union,
    county_by_name,
    load_counties,
    province_geom,
    province_overlap_pg,
    point_in,
)
from shapely.geometry import mapping, shape  # noqa: E402
from shapely import make_valid  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

TAG = "【修复2026-12-01 D组"
P8_SENTENCE = "隋严格至619年5月23日王世充废恭帝杨侗方亡；本片从教材口径"


# ---------------------------------------------------------------- paths
def paths(root):
    return {
        "merged": os.path.join(root, "merged_states.json"),
        "all": os.path.join(root, "dataset", "all_states.json"),
        "tm": os.path.join(root, "dataset", "territory_map.json"),
        "poly": os.path.join(root, "dataset", "state_polygons.json"),
        "rulers": os.path.join(root, "full_rulers.json"),
        "events": os.path.join(root, "full_events_verified.json"),
        "period05": os.path.join(root, "dataset", "period_05_sui_tang_song_yuan.json"),
    }


# ---------------------------------------------------------------- small json
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_indent1(path, obj):
    """merged/all/rulers/events 的格式：indent=1 + 末尾换行（已验证重 dump 逐字节一致）。"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def dump_single(path, obj):
    """territory_map.json 的格式：单行、无末尾换行（已验证重 dump 逐字节一致）。"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def dump_compact(path, obj):
    """period_05 的格式：单行紧凑分隔符、无末尾换行（已验证重 dump 逐字节一致）。"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- polygon helpers
def poly_entry(poly_path, name, start=None, end=None):
    hits = pt.find_entries(poly_path, name, start=start, end=end)
    assert len(hits) == 1, "polygon entry %s %s %s: %d hits" % (name, start, end, len(hits))
    return hits[0]


def poly_base(entry):
    g = entry[2].get("geometry")
    return make_valid(shape(g)) if g else None


def poly_change(entry, year):
    for c in entry[2].get("changes", []):
        if c["year"] == year:
            return make_valid(shape(c["geometry"]))
    raise KeyError("no change %s in %s" % (year, entry[2]["name"]))


def set_poly_change(entry_dict, year, geom, event=None):
    """替换或新增一个 change（full-replacement 几何），保持年份升序；
    替换时保留原 change 的其余键（如 event）。"""
    for c in entry_dict.get("changes", []):
        if c["year"] == year:
            c["geometry"] = mapping(clean(geom))
            if event is not None:
                c["event"] = event
            return
    ch = {"year": year, "geometry": mapping(clean(geom))}
    if event is not None:
        ch["event"] = event
    entry_dict.setdefault("changes", []).append(ch)
    entry_dict["changes"] = sorted(entry_dict["changes"], key=lambda c: c["year"])


def del_poly_change(entry_dict, year):
    before = len(entry_dict.get("changes", []))
    entry_dict["changes"] = [c for c in entry_dict.get("changes", []) if c["year"] != year]
    assert len(entry_dict["changes"]) == before - 1, \
        "change %s not found in %s" % (year, entry_dict["name"])


# ---------------------------------------------------------------- small-file helpers
def find_row(rows, name, start=None):
    hits = [r for r in rows if r.get("name") == name
            and (start is None or r.get("start") == start)]
    assert len(hits) == 1, "row %s %s: %d hits" % (name, start, len(hits))
    return hits[0]


def insert_after(rows, row, prev_name, next_name):
    """在 prev_name 行之后插入（并断言下一行是 next_name）。
    merged/all/tm 三文件并非全局按 start 排序（末尾有追加块，如隋末群雄、
    犬戎、中华人民共和国），故不能用 bisect；归义军（851）按主排序应落在
    甘州回鹘（848）与高昌回鹘（866）之间，四文件均如此。"""
    idx = next(i for i, r in enumerate(rows) if r["name"] == prev_name)
    assert rows[idx + 1]["name"] == next_name, \
        (rows[idx + 1]["name"], next_name)
    rows.insert(idx + 1, row)
    return idx + 1


def tm_set_change(tm_row, year, units, note):
    for c in tm_row.get("changes", []):
        if c["year"] == year:
            c["units"] = units
            c["note"] = note
            return
    tm_row.setdefault("changes", []).append(
        {"year": year, "units": units, "note": note})
    tm_row["changes"] = sorted(tm_row["changes"], key=lambda c: c["year"])


def county_names_by_prefixes(prefixes):
    """指定地市前缀的全部县名，按 adcode 排序。"""
    out = []
    for f in load_counties():
        p = f["properties"]
        if str(p["adcode"])[:4] in prefixes:
            out.append((str(p["adcode"]), p["name"]))
    out.sort()
    return [n for _, n in out]


def counties_in_geom(geom):
    """质心落在 geom 内的县名，按 adcode 排序（与审计的县质心法一致）。"""
    out = []
    for f in load_counties():
        p = f["properties"]
        g = make_valid(shape(f["geometry"]))
        if not g.is_empty and geom.contains(g.centroid):
            out.append((str(p["adcode"]), p["name"]))
    out.sort()
    return [n for _, n in out]


def area_of(geom):
    return round(geom.area, 2)


# ---------------------------------------------------------------- baseline
def check_baseline(P):
    print("== 基线校验 ==")
    merged = load_json(P["merged"])
    allst = load_json(P["all"])
    tm = load_json(P["tm"])
    rulers = load_json(P["rulers"])
    events = load_json(P["events"])
    assert merged["counts"]["total"] == 449, merged["counts"]
    assert allst["total"] == 470, allst["total"]
    assert tm["total"] == 469, tm["total"]
    assert len(merged["states"]) == 449
    assert len(allst["states"]) == 470
    assert len(tm["states"]) == 469
    for rows, label in ((merged["states"], "merged"), (allst["states"], "all"),
                        (tm["states"], "tm")):
        assert not any(r.get("name") == "归义军" for r in rows), label
    # notes 前缀惯例：merged 带“单一条目，无合并。”，all/period_05 不带
    assert find_row(merged["states"], "定难军")["notes"][0].startswith(
        "单一条目，无合并。")
    assert not find_row(allst["states"], "定难军")["notes"].startswith("单一条目")
    hits = pt.find_entries(P["poly"], "归义军")
    assert len(hits) == 0, "polygon 已有归义军条目"

    # period_05 三处镜像基线：55 行；D 组 13 国中除辽（907/916 键失配）、晋
    #（notes 911/913）外，其余 11 国与 all_states 逐字段全等。
    p05 = load_json(P["period05"])
    assert p05["period"] == "隋、唐、五代十国、宋、辽、西夏、金、元"
    assert len(p05["states"]) == 55
    assert not any(r.get("name") == "归义军" for r in p05["states"])
    assert [r["start"] for r in p05["states"]] == sorted(
        r["start"] for r in p05["states"])
    fields = ["capital", "end", "founder", "name", "notes", "region",
              "start", "territory", "territory_provinces"]
    by_name_all = {r["name"]: r for r in allst["states"]}
    by_name_p05 = {r["name"]: r for r in p05["states"]}
    for nm in ["隋朝", "唐朝", "薛延陀", "武周", "大燕", "甘州回鹘",
               "高昌回鹘", "后梁", "后唐", "南唐", "后周", "定难军"]:
        for f in fields:
            assert by_name_all[nm][f] == by_name_p05[nm][f], (nm, f)
    liao_p05 = by_name_p05["辽"]
    assert (liao_p05["start"], liao_p05["end"]) == (907, 1125)
    assert "本表取907年为始年" in liao_p05["notes"]
    assert "本表取916年为始年" in by_name_all["辽"]["notes"]
    for f in fields:
        if f not in ("start", "notes"):
            assert by_name_all["辽"][f] == liao_p05[f], ("辽", f)
    jin_p05 = by_name_p05["晋"]
    assert "911年灭燕" in jin_p05["notes"]
    assert "913年灭燕" in by_name_all["晋"]["notes"]
    assert "913年灭燕" in jin_p05["territory"]
    assert "陕西中部" in by_name_p05["后周"]["territory"]
    assert "河北、河南、山西、山东及关中一带" in by_name_p05["大燕"]["territory"]
    assert "盛时东抵敦煌" in by_name_p05["高昌回鹘"]["territory"]
    print("  基线 period_05：55 行；辽 907/晋 911 两处滞后如预期，其余全等")
    del p05, by_name_all, by_name_p05
    del merged, allst, tm

    # P8：618 段 notes 已有说明（有则不动；若缺失，补丁会补上——见 fix_P8）
    seg618 = [s for s in events["key_years"] if s["year"] == 618]
    assert len(seg618) == 1
    print("  P8 618段 notes 已含说明:", P8_SENTENCE in seg618[0].get("notes", ""))
    del events

    # E8
    sui = rulers["rulers"]["隋朝"]
    assert "杨浩618年在位不足两月" in sui["source"], sui["source"]
    del rulers

    # 多边形基线面积（±0.05）
    def base_area(name, expect):
        h = poly_entry(P["poly"], name)
        a = area_of(poly_base(h))
        assert abs(a - expect) < 0.06, (name, a, expect)
        print("  基线 %s base=%.2f" % (name, a))
        del h
        gc.collect()
        return a

    base_area("后周", 40.97)
    base_area("薛延陀", 129.09)
    base_area("大燕", 88.12)
    base_area("高昌回鹘", 45.80)
    base_area("甘州回鹘", 9.42)
    base_area("唐朝", 79.47)
    base_area("武周", 369.92)
    h = poly_entry(P["poly"], "南唐")
    assert abs(area_of(poly_change(h, 951)) - 39.22) < 0.06
    print("  基线 南唐951=%.2f" % area_of(poly_change(h, 951)))
    del h
    gc.collect()
    h = poly_entry(P["poly"], "晋")
    assert abs(area_of(poly_change(h, 910)) - 24.66) < 0.06
    assert abs(area_of(poly_change(h, 913)) - 25.71) < 0.06
    del h
    gc.collect()
    h = poly_entry(P["poly"], "后梁")
    assert abs(area_of(poly_change(h, 910)) - 33.69) < 0.06
    del h
    gc.collect()
    # 辽：913 版与基底相同（删 911/913 才安全），911 存在
    h = poly_entry(P["poly"], "辽")
    lb = poly_base(h)
    c913 = poly_change(h, 913)
    assert lb.equals(c913), "辽 base != 913 change"
    assert abs(lb.symmetric_difference(c913).area) < 1e-9
    poly_change(h, 911)
    assert [c["year"] for c in h[2]["changes"]] == \
        [911, 913, 926, 936, 938, 1038, 1115, 1122, 1123]
    print("  基线 辽 base==913 change，changes 如预期")
    del h, lb, c913
    gc.collect()
    # 高昌回鹘：敦煌点在 base/1006/1227，在 1038/1134/1218 之外
    h = poly_entry(P["poly"], "高昌回鹘")
    assert point_in(poly_base(h), 94.66, 40.14)
    assert point_in(poly_change(h, 1006), 94.66, 40.14)
    assert point_in(poly_change(h, 1227), 94.66, 40.14)
    assert not point_in(poly_change(h, 1038), 94.66, 40.14)
    assert not point_in(poly_change(h, 1134), 94.66, 40.14)
    assert not point_in(poly_change(h, 1218), 94.66, 40.14)
    print("  基线 高昌回鹘敦煌点：base/1006/1227 在，1038/1134/1218 不在")
    del h
    gc.collect()
    # 晋/后梁 910：魏县在晋 910、后梁 910 之外？（魏县在晋910内、后梁910外）
    h = poly_entry(P["poly"], "晋")
    assert point_in(poly_change(h, 910), 114.93, 36.36)  # 魏县
    assert point_in(poly_change(h, 910), 114.51, 38.04)  # 石家庄（成德，应保留）
    del h
    gc.collect()
    h = poly_entry(P["poly"], "后梁")
    assert not point_in(poly_change(h, 910), 114.93, 36.36)
    assert not point_in(poly_change(h, 910), 114.51, 38.04)
    del h
    gc.collect()
    # 唐：邓州/南阳在 621，不在基底/619
    h = poly_entry(P["poly"], "唐朝")
    assert not point_in(poly_base(h), 112.24, 32.69)
    assert not point_in(poly_change(h, 619), 112.24, 32.69)
    assert point_in(poly_change(h, 621), 112.24, 32.69)
    assert not point_in(poly_base(h), 112.53, 32.99)
    assert point_in(poly_change(h, 621), 112.53, 32.99)
    del h
    gc.collect()
    # 南唐 951：郴州不在（南汉 951 版有郴州）
    h = poly_entry(P["poly"], "南唐")
    assert not point_in(poly_change(h, 951), 113.01, 25.77)
    assert point_in(poly_change(h, 951), 112.98, 28.19)
    del h
    gc.collect()
    h = poly_entry(P["poly"], "南汉")
    assert point_in(poly_change(h, 951), 113.01, 25.77)
    del h
    gc.collect()
    # territory_map 基线
    tm = load_json(P["tm"])
    ht = find_row(tm["states"], "后唐")
    assert {"青羊区", "锦江区", "利州区", "昭化区", "剑阁县"} <= set(ht["units"])
    gz = find_row(tm["states"], "甘州回鹘")
    assert "瓜州县" in gz["units"] and "敦煌市" in gz["units"]
    gc_ = find_row(tm["states"], "高昌回鹘")
    assert "敦煌市" in gc_["units"] and "东抵敦煌" in gc_["note"]
    liao = find_row(tm["states"], "辽")
    assert "938 年后晋石敬瑭割让燕云十六州" in \
        [c["note"] for c in liao.get("changes", []) if c["year"] == 938][0]
    assert "911 变化列入 ignored, governing 为 913。" in liao["note"]
    jin = find_row(tm["states"], "晋")
    assert [c["year"] for c in jin.get("changes", [])] == [910]
    assert jin["changes"][0]["units"] == ["山西省", "河北省", "河南省", "陕西省", "内蒙古自治区"]
    hliang = find_row(tm["states"], "后梁")
    assert [c["year"] for c in hliang.get("changes", [])] == [910]
    nt = find_row(tm["states"], "南唐")
    assert [c["year"] for c in nt.get("changes", [])] == [958]
    print("  基线 territory_map 各行如预期")
    del tm
    gc.collect()
    trim()
    log_rss("基线校验通过")
    print("== 基线校验通过 ==")

# ---------------------------------------------------------------- phase 1b：算出全部新几何（只算、不写）
def compute_all(P):
    """返回 dict：新几何（GeoJSON mapping）+ 派生的县名表。"""
    out = {}

    # ---- L1 归义军：敦煌市 + 瓜州县 ----
    gy = counties_union([("敦煌市",), ("瓜州县",)])
    assert 5.0 < gy.area < 5.7, gy.area  # 敦煌市 2.84 + 瓜州县 2.51
    out["guiyijun_geom"] = mapping(clean(gy))
    out["guiyijun_area"] = area_of(gy)
    print("  算好 L1 归义军瓜沙二州 area=%.2f" % gy.area)
    del gy
    gc.collect()

    # ---- E1 后周：(后汉-北汉)∩(山西+陕西) - 云州/应州三县 ----
    h = poly_entry(P["poly"], "后汉")
    hh = poly_base(h)
    del h
    h = poly_entry(P["poly"], "北汉")
    bh = poly_base(h)
    del h
    gc.collect()
    patch0 = clean(unary_union([
        clean(hh.difference(bh)).intersection(province_geom("山西省")),
        clean(hh.difference(bh)).intersection(province_geom("陕西省"))]))
    del hh, bh
    gc.collect()
    yy = counties_union([("新荣区", "1402"), ("平城区", "1402"), ("右玉县", "1406")])
    patch = clean(patch0.difference(yy))
    assert 28.0 < patch.area < 29.0, patch.area
    out["houzhou_patch_area"] = area_of(patch)
    out["houzhou_patch_units"] = counties_in_geom(patch)
    print("  算好 E1 后周补丁 area=%.2f，县数=%d"
          % (patch.area, len(out["houzhou_patch_units"])))
    h = poly_entry(P["poly"], "后周")
    hz = poly_base(h)
    c955 = poly_change(h, 955)
    c959 = poly_change(h, 959)
    out["houzhou_base"] = mapping(clean(unary_union([hz, patch])))
    out["houzhou_955"] = mapping(clean(unary_union([c955, patch])))
    out["houzhou_959"] = mapping(clean(unary_union([c959, patch])))
    # 955 增量：原 1.64（秦凤四州）减去其中已入补丁的凤州（凤县，约 0.30
    # 平方度；凤州属陕西，补丁含陕西大部）= 约 1.33；其余秦、成、阶三州
    # 在甘肃，不在补丁内。959 增量仍 0.43（瀛莫三州在河北，与补丁无重叠）。
    nb = clean(unary_union([hz, patch]))
    n955 = clean(unary_union([c955, patch]))
    n959 = clean(unary_union([c959, patch]))
    assert abs(n955.difference(nb).area - 1.33) < 0.06, n955.difference(nb).area
    assert abs(n959.difference(n955).area - 0.43) < 0.06, n959.difference(n955).area
    out["houzhou_base_area"] = area_of(nb)
    out["houzhou_base_prov"] = province_overlap_pg(nb)
    del h, hz, c955, c959, nb, n955, n959, patch0, patch, yy
    gc.collect()

    # ---- E2 薛延陀：剔阴山以南五地市 + 阿拉善左旗 ----
    h = poly_entry(P["poly"], "薛延陀")
    g = poly_base(h)
    del h
    south = clean(unary_union([
        counties_union([("PREF:1501",), ("PREF:1502",), ("PREF:1503",),
                        ("PREF:1506",), ("PREF:1508",)]),
        county_by_name("阿拉善左旗")]))
    new = clean(g.difference(south))
    assert 99.0 < new.area < 100.5, new.area
    assert abs(g.intersection(south).area - 29.45) < 0.1
    out["xueyantuo_base"] = mapping(new)
    out["xueyantuo_area"] = area_of(new)
    print("  算好 E2 薛延陀新基底 area=%.2f（剔 %.2f）"
          % (new.area, g.intersection(south).area))
    del g, south, new
    gc.collect()

    # ---- E3 大燕：缩到实控 + 757/762 收缩 ----
    h = poly_entry(P["poly"], "大燕")
    g = poly_base(h)
    del h
    gz = counties_union([("PREF:6101",), ("PREF:6102",), ("PREF:6103",),
                         ("PREF:6104",), ("PREF:6105",)])
    jn = counties_union([("PREF:1405",), ("PREF:1408",), ("PREF:1410",)])
    new_base = clean(unary_union([
        g.intersection(province_geom("河北省")),
        g.intersection(province_geom("河南省")),
        g.intersection(province_geom("山东省")),
        g.intersection(jn), g.intersection(gz)]))
    assert 61.0 < new_base.area < 62.2, new_base.area
    new_757 = clean(new_base.difference(gz))
    assert 55.6 < new_757.area < 56.7, new_757.area
    mq = counties_union([("任丘市",), ("河间市",)])
    assert 0.2 < mq.area < 0.3, mq.area
    out["dayan_base"] = mapping(new_base)
    out["dayan_757"] = mapping(new_757)
    out["dayan_762"] = mapping(clean(mq))
    out["dayan_base_area"] = area_of(new_base)
    out["dayan_base_prov"] = province_overlap_pg(new_base)
    out["jinnan_units"] = county_names_by_prefixes({"1405", "1408", "1410"})
    print("  算好 E3 大燕新基底 area=%.2f，757版=%.2f，762版=%.2f"
          % (new_base.area, new_757.area, mq.area))
    del g, gz, jn, new_base, new_757, mq
    gc.collect()

    # ---- E4 南唐 951：补湖南大部（湖南省除郴州） ----
    h = poly_entry(P["poly"], "南唐")
    c951 = poly_change(h, 951)
    del h
    hn = clean(province_geom("湖南省").difference(counties_by_prefix("4310")))
    new951 = clean(unary_union([c951, hn]))
    assert 56.5 < new951.area < 57.1, new951.area
    assert abs(province_overlap_pg(new951).get("湖南省", 0) - 17.65) < 0.1
    assert not point_in(new951, 113.01, 25.77)  # 郴州仍不在
    assert point_in(new951, 112.57, 26.90)      # 衡阳在
    out["nantang_951"] = mapping(new951)
    out["nantang_951_area"] = area_of(new951)
    out["hunan_units"] = county_names_by_prefixes(
        {"4301", "4302", "4303", "4304", "4305", "4306", "4307", "4308",
         "4309", "4311", "4312", "4313", "4331"})
    print("  算好 E4 南唐951新 area=%.2f，湖南=%.2f"
          % (new951.area, province_overlap_pg(new951).get("湖南省", 0)))
    del c951, hn, new951
    gc.collect()

    # ---- E5 高昌回鹘：基底/1006/1227 剔敦煌市 ----
    dh = county_by_name("敦煌市")
    assert 2.8 < dh.area < 2.9, dh.area
    h = poly_entry(P["poly"], "高昌回鹘")
    b = poly_base(h)
    c1006 = poly_change(h, 1006)
    c1227 = poly_change(h, 1227)
    out["gaochang_base"] = mapping(clean(b.difference(dh)))
    out["gaochang_1006"] = mapping(clean(c1006.difference(dh)))
    out["gaochang_1227"] = mapping(clean(c1227.difference(dh)))
    assert abs(clean(b.difference(dh)).area - 42.96) < 0.06
    assert abs(clean(c1006.difference(dh)).area - 41.39) < 0.06
    print("  算好 E5 高昌回鹘剔敦煌：基底=%.2f，1006=%.2f，1227=%.2f"
          % (clean(b.difference(dh)).area, clean(c1006.difference(dh)).area,
             clean(c1227.difference(dh)).area))
    del h, b, c1006, c1227, dh
    gc.collect()

    # ---- E6 魏博六州：W 县并集 ----
    W = counties_union([
        ("PREF:4105",),
        ("卫辉市",), ("辉县市",), ("获嘉县",), ("新乡县",), ("延津县",), ("浚县",),
        ("PREF:4109",),
        ("PREF:3715",),
        ("PREF:1304",),
    ])
    assert 3.7 < W.area < 3.85, W.area
    h = poly_entry(P["poly"], "晋")
    j910 = poly_change(h, 910)
    j913 = poly_change(h, 913)
    del h
    w910 = clean(j910.intersection(W))
    assert abs(w910.area - 2.82) < 0.06, w910.area
    j910f = clean(j910.difference(W))
    j913f = clean(j913.difference(W))
    j915 = clean(unary_union([j913f, W]))
    assert abs(j910f.area - 21.84) < 0.06, j910f.area
    assert abs(j913f.area - 22.90) < 0.06, j913f.area
    assert abs(j915.area - 26.66) < 0.06, j915.area
    assert not point_in(j910f, 114.93, 36.36) and point_in(j915, 114.93, 36.36)
    assert point_in(j910f, 114.51, 38.04)  # 石家庄（成德）保留
    out["jin_910"] = mapping(j910f)
    out["jin_913"] = mapping(j913f)
    out["jin_915"] = mapping(j915)
    print("  算好 E6 晋：910修=%.2f，913修=%.2f，915新=%.2f"
          % (j910f.area, j913f.area, j915.area))
    del j910, j913, w910, j910f, j913f, j915
    gc.collect()
    h = poly_entry(P["poly"], "后梁")
    h910 = poly_change(h, 910)
    del h
    h910f = None
    # 后梁910修 = 后梁910 ∪ (晋910 ∩ W)；需重取晋910：
    h = poly_entry(P["poly"], "晋")
    j910b = poly_change(h, 910)
    del h
    w910b = clean(j910b.intersection(W))
    h910f = clean(unary_union([h910, w910b]))
    h915 = clean(h910.difference(W))
    assert abs(h910f.area - 36.51) < 0.06, h910f.area
    assert abs(h915.area - 32.75) < 0.06, h915.area
    assert point_in(h910f, 114.93, 36.36) and not point_in(h915, 114.93, 36.36)
    assert not point_in(h910f, 114.51, 38.04)
    out["houliang_910"] = mapping(h910f)
    out["houliang_915"] = mapping(h915)
    print("  算好 E6 后梁：910修=%.2f，915新=%.2f" % (h910f.area, h915.area))
    del h910, j910b, w910b, h910f, h915, W
    gc.collect()

    # ---- E7 唐：621∩南阳市 补到 618 基底与 619 变化 ----
    h = poly_entry(P["poly"], "唐朝")
    tb = poly_base(h)
    t619 = poly_change(h, 619)
    t621 = poly_change(h, 621)
    del h
    ny = counties_by_prefix("4113")
    patch = clean(t621.intersection(ny))
    assert 2.5 < patch.area < 2.7, patch.area
    new_base = clean(unary_union([tb, patch]))
    new_619 = clean(unary_union([t619, patch]))
    assert abs(new_base.area - 82.03) < 0.06, new_base.area
    assert abs(new_619.area - 117.58) < 0.06, new_619.area
    assert point_in(new_base, 112.24, 32.69) and point_in(new_619, 112.24, 32.69)
    out["tang_base"] = mapping(new_base)
    out["tang_619"] = mapping(new_619)
    print("  算好 E7 唐：基底=%.2f，619=%.2f（补南阳 %.2f）"
          % (new_base.area, new_619.area, patch.area))
    del tb, t619, t621, ny, patch, new_base, new_619
    gc.collect()
    trim()
    log_rss("全部新几何算好")
    print("== 全部新几何算好 ==")
    return out


# ---------------------------------------------------------------- phase 2：写多边形
def apply_polygons(P, G):
    print("== 写 state_polygons.json ==")

    def replace(name, fn):
        hit = poly_entry(P["poly"], name)
        entry = hit[2]
        fn(entry)
        pt.replace_entry(P["poly"], hit, entry)
        print("  已改多边形：%s" % name, flush=True)
        del hit, entry
        gc.collect()
        trim()
        log_rss("改完 %s" % name)

    # L1
    pt.append_entry(P["poly"], {
        "name": "归义军", "start": 851, "end": 1036, "kind": "counties",
        "geometry": G["guiyijun_geom"], "changes": [],
        "note": TAG + "L1 新增】归义军（851–1036），首都沙州（敦煌）；大中五年（851年）"
              "朝廷置归义军于沙州，拜张议潮为归义军节度使、十一州观察使；初辖河西十一州"
              "（瓜、沙、伊、西、甘、肃、兰、鄯、河、岷、廓），890年后缩为瓜、沙二州；"
              "历张氏、曹氏两族；1036年（景祐三年）为西夏李元昊所灭（终结年一说1035景祐二年，"
              "本表取通说1036）。几何取敦煌市、瓜州县（瓜沙二州）。来源：《资治通鉴》"
              "卷二百四十八；《旧唐书》《新唐书》归义军节度使传。"})
    print("  已增 多边形：归义军 area=%.2f" % G["guiyijun_area"])
    gc.collect()

    # E1
    def e1(entry):
        old = entry.get("note") or ""
        assert "基底核验通过（951年建国疆域，34.06平方度）" in old
        entry["note"] = old.replace(
            "基底核验通过（951年建国疆域，34.06平方度）",
            "基底原误作34.06平方度，实测40.97平方度且缺山西南部＋陕西大部（见D组E1）")
        entry["note"] += (
            " " + TAG + "E1】基底补山西南部＋陕西大部：新基底＝原基底 ∪"
            "（后汉基底－北汉基底）∩（山西省＋陕西省），再剔云州/应州三县"
            "（新荣区、平城区、右玉县，936年已属辽）；新基底68.38平方度"
            "（山西10.71、陕西17.75）；955/959年变化同步并入同一补丁"
            "（955年秦凤增量1.64→1.33，因凤州已入基底补丁；959年瀛莫"
            "增量仍0.43）。来源：《资治通鉴》卷二百九十；"
            "《新五代史·周本纪》。"
        )
        entry["geometry"] = G["houzhou_base"]
        set_poly_change(entry, 955, shape(G["houzhou_955"]))
        set_poly_change(entry, 959, shape(G["houzhou_959"]))
    replace("后周", e1)

    # E2
    def e2(entry):
        entry["geometry"] = G["xueyantuo_base"]
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "E2】剔除阴山以南五地市（呼和浩特、包头、乌海、"
            "鄂尔多斯、巴彦淖尔）及阿拉善左旗，计29.45平方度；南界至大漠"
            "（沙碛）。乌兰察布、阿拉善右旗、额济纳旗未动（审计未列）。"
            "来源：《旧唐书·薛延陀传》“南接沙碛”。"
        )
    replace("薛延陀", e2)

    # E3
    def e3(entry):
        entry["note"] = (
            TAG + "E3】基底缩为实控疆域：河北、河南、山东大部，山西仅晋南"
            "（临汾、运城、晋城三市），陕西仅关中东部（西安、咸阳、渭南、"
            "铜川、宝鸡五市）；757年变化：唐收复长安，失关中；762年变化："
            "唐收复洛阳，史朝义退保莫州，仅保莫州一带（任丘、河间二市）。"
            "原基底照5省全省（88.12平方度）多绘约26.5平方度。"
            "来源：《资治通鉴》卷二百一十八–二百二十二；《旧唐书》。"
        )
        entry["geometry"] = G["dayan_base"]
        entry["changes"] = []
        set_poly_change(entry, 757, shape(G["dayan_757"]),
                        "757年唐收复长安：失关中（西安、咸阳、渭南一带）")
        set_poly_change(entry, 762, shape(G["dayan_762"]),
                        "762年唐收复洛阳、史朝义退保莫州：仅保莫州一带（任丘、河间）")
    replace("大燕", e3)

    # E4
    def e4(entry):
        set_poly_change(entry, 951, shape(G["nantang_951"]))
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "E4】951年变化补湖南大部（湖南省除郴州市，17.65平方度）；"
            "郴州属南汉951年版，未入。来源：《资治通鉴》卷二百九十。"
        )
    replace("南唐", e4)

    # E5
    def e5(entry):
        old = entry.get("note") or ""
        assert "东抵敦煌" in old
        entry["note"] = old.replace("东抵敦煌", "东抵伊州")
        entry["note"] += (
            " " + TAG + "E5】基底、1006年、1227年变化剔敦煌市（2.84平方度）；"
            "敦煌851年后属归义军（沙州为治所），至1036年归义军亡于西夏。"
            "来源：《资治通鉴》卷二百四十八（见D组L1）。"
        )
        entry["geometry"] = G["gaochang_base"]
        set_poly_change(entry, 1006, shape(G["gaochang_1006"]))
        set_poly_change(entry, 1227, shape(G["gaochang_1227"]))
    replace("高昌回鹘", e5)

    # E6
    def e6_jin(entry):
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "E6】910年变化剔魏博六州（仅成德、义武二镇归晋）；"
            "913年变化同源剔魏博六州；新增915年变化：915年六月魏博六州降晋。"
            "来源：《资治通鉴》卷二百六十七–二百六十八；《新五代史·梁本纪》"
            "贞明元年。"
        )
        set_poly_change(entry, 910, shape(G["jin_910"]))
        set_poly_change(entry, 913, shape(G["jin_913"]))
        set_poly_change(entry, 915, shape(G["jin_915"]),
                        "915年六月魏博军乱降晋、李存勖入魏州：得魏博六州（魏、博、相、卫、澶、磁）")
    replace("晋", e6_jin)

    def e6_houliang(entry):
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "E6】910年变化补回魏博六州（仅成德、义武二镇倒向晋）；"
            "新增915年变化：915年六月魏博六州降晋，后梁失六州。"
            "来源：《资治通鉴》卷二百六十七–二百六十八；《新五代史·梁本纪》"
            "贞明元年。"
        )
        set_poly_change(entry, 910, shape(G["houliang_910"]))
        set_poly_change(entry, 915, shape(G["houliang_915"]),
                        "915年六月魏博降晋：失魏博六州（魏、博、相、卫、澶、磁）")
    replace("后梁", e6_houliang)

    # E7
    def e7(entry):
        entry["geometry"] = G["tang_base"]
        set_poly_change(entry, 619, shape(G["tang_619"]))
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "E7】618年基底、619年变化补河南南部南阳盆地"
            "（南阳市，2.56平方度；取621年变化几何）；邓州/南阳618年六月"
            "已属唐（吕子臧归唐拜邓州刺史）。来源：《资治通鉴》卷一百八十六；"
            "《新唐书·忠义传》。"
        )
    replace("唐朝", e7)

    # D3 + D2（多边形 938 年 event）
    def d3(entry):
        c913 = None
        for c in entry.get("changes", []):
            if c["year"] == 913:
                c913 = make_valid(shape(c["geometry"]))
        assert c913 is not None and make_valid(shape(entry["geometry"])).equals(c913)
        del_poly_change(entry, 911)
        del_poly_change(entry, 913)
        for c in entry.get("changes", []):
            if c["year"] == 938 and "event" in c:
                assert "938年石敬瑭割燕云十六州" in c["event"]
                c["event"] = c["event"].replace(
                    "938年石敬瑭割燕云十六州", "936年石敬瑭约割燕云十六州、938年辽接管")
        entry["note"] = (entry.get("note") or "") + (
            " " + TAG + "D3】删911/913两个早于建国（916）的变化"
            "（冗余，渲染永不生效；913版与基底相同）。"
        )
    replace("辽", d3)

    # D4
    def d4(entry):
        old = entry.get("note") or ""
        assert "故690年基底＝唐763年变化几何（24省：中原及南方，无青海/新疆/内蒙古）。" in old
        entry["note"] = old.replace(
            "故690年基底＝唐763年变化几何（24省：中原及南方，无青海/新疆/内蒙古）。",
            TAG + "D4】故690年基底以唐763年变化几何为参照，并非等同：较唐763版"
            "多甘肃约41.1（河西走廊，690年属唐、763年才陷于吐蕃）、云南约34.3、"
            "河北约5.7、贵州约1.2、宁夏约0.8，少辽宁约5.4（辽东）。")
    replace("武周", d4)
    print("== 多边形写完 ==")

# ---------------------------------------------------------------- phase 3：写小文件
# 注意：merged 的 notes 带“单一条目，无合并。”前缀，all_states / period_05
# 的 notes 不带（见定难军、辽三处对照）。故常量只存正文，merged 行另加前缀。
GUIYIJUN_NOTES = (
    "851年张议潮收复沙州，朝廷置归义军于沙州，拜张议潮为归义军"
    "节度使、十一州观察使；初辖河西十一州（瓜、沙、伊、西、甘、肃、兰、鄯、河、岷、廓），"
    "890年后缩为瓜、沙二州；历张氏、曹氏两族；1036年（景祐三年）为西夏李元昊所灭。"
    "终结年一说1035（景祐二年），本表取通说1036。来源：《资治通鉴》卷二百四十八；"
    "《旧唐书》《新唐书》归义军节度使传。")
GUIYIJUN_TERRITORY = "河西走廊西端，瓜、沙二州，今甘肃省敦煌市、瓜州县一带；初辖河西十一州，890年后缩为瓜、沙二州"


def apply_small_files(P, G):
    print("== 写小文件 ==")
    merged = load_json(P["merged"])
    allst = load_json(P["all"])
    tm = load_json(P["tm"])
    rulers = load_json(P["rulers"])
    events = load_json(P["events"])
    p05 = load_json(P["period05"])

    # ---------- L1：归义军三行 ----------
    merged_row = {
        "merged_key": "归义军", "name": "归义军", "start": 851, "end": 1036,
        "intervals": [[851, 1036]], "kind": "map-only", "in_video_range": True,
        "founder": "张议潮", "capital": "沙州（敦煌），今甘肃省敦煌市",
        "territory": GUIYIJUN_TERRITORY, "territory_provinces": ["甘肃省"],
        "region": "西北",
        "sources": [{"name": "归义军", "start": 851,
                     "period_file": "period_05_sui_tang_song_yuan.json"}],
        "notes": ["单一条目，无合并。" + GUIYIJUN_NOTES], "ruling": None,
        "territory_map": {
            "coverage": "full",
            "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
            "source_rows": [{
                "name": "归义军", "start": 851, "source_entry_end": 1036,
                "kind": "counties", "units": ["敦煌市", "瓜州县"],
                "note": "瓜、沙二州（敦煌、瓜州），今甘肃省敦煌市、瓜州县；初辖河西十一州，"
                        "890年后缩为瓜、沙二州（本行取末年瓜沙二州为全程几何）。"}]},
        "polygons": {
            "combine": "single entry: base + changes as-is.",
            "use": [{"source_key": ["归义军", 851, 1036], "applies_to": [851, 1036],
                     "role": "base + changes as-is", "changes_used": [],
                     "changes_ignored": []}],
            "notes": []},
    }
    pos = insert_after(merged["states"], merged_row, "甘州回鹘", "高昌回鹘")
    assert merged["states"][pos - 1]["name"] == "甘州回鹘"
    assert merged["states"][pos + 1]["name"] == "高昌回鹘"
    merged["counts"]["total"] = 450
    merged["counts"]["in_video_range_-2600_1912"] = 433
    merged["counts"]["map_only_in_range"] = 377
    merged["counts_reconciliation"] = merged["counts_reconciliation"] + (
        " D组修复2026-12-01：+ 归义军（851–1036）1个地图-only，"
        "视频范围内 433行 = 56重要 + 377地图-only；总数 450行。")
    print("  merged_states：+ 归义军（851，位于甘州回鹘/高昌回鹘之间）")

    # all_states 与 period_05 行均为字母序键（capital, end, founder, name,
    # notes, region, start, territory, territory_provinces），同一 dict 可共用。
    all_row = {
        "capital": "沙州（敦煌），今甘肃省敦煌市",
        "end": 1036, "founder": "张议潮", "name": "归义军",
        "notes": GUIYIJUN_NOTES, "region": "西北", "start": 851,
        "territory": GUIYIJUN_TERRITORY, "territory_provinces": ["甘肃省"],
    }
    pos = insert_after(allst["states"], all_row, "甘州回鹘", "高昌回鹘")
    assert allst["states"][pos - 1]["name"] == "甘州回鹘"
    assert allst["states"][pos + 1]["name"] == "高昌回鹘"
    allst["total"] = 471
    print("  all_states：+ 归义军，total 470→471")

    pos = insert_after(p05["states"], dict(all_row), "甘州回鹘", "高昌回鹘")
    assert p05["states"][pos - 1]["name"] == "甘州回鹘"
    assert p05["states"][pos + 1]["name"] == "高昌回鹘"
    print("  period_05：+ 归义军（851，位于甘州回鹘/高昌回鹘之间），55→56 行")

    tm_row = {
        "name": "归义军", "start": 851, "kind": "counties",
        "units": ["敦煌市", "瓜州县"],
        "note": "瓜、沙二州（敦煌、瓜州），今甘肃省敦煌市、瓜州县；初辖河西十一州，"
                "890年后缩为瓜、沙二州（本行取末年瓜沙二州为全程几何）。",
    }
    pos = insert_after(tm["states"], tm_row, "甘州回鹘", "高昌回鹘")
    assert tm["states"][pos - 1]["name"] == "甘州回鹘"
    assert tm["states"][pos + 1]["name"] == "高昌回鹘"
    tm["total"] = 470
    print("  territory_map：+ 归义军，total 469→470")

    # ---------- E1：后周单位表 + “陕西中部”→“陕西大部” ----------
    patch_units = [u for u in G["houzhou_patch_units"]]
    for rows, label in ((tm["states"], "tm"), (merged["states"], "merged")):
        if label == "tm":
            row = find_row(rows, "后周")
            units = row["units"]
            note = row["note"]
        else:
            row = find_row(rows, "后周")
            units = row["territory_map"]["source_rows"][0]["units"]
            note = row["territory_map"]["source_rows"][0]["note"]
        assert "陕西中部" in note
        new_units = list(units)
        for u in patch_units:
            if u not in new_units:
                new_units.append(u)
        if label == "tm":
            row["units"] = new_units
            row["note"] = note.replace("陕西中部", "陕西大部（汉中属后蜀除外）")
        else:
            row["territory_map"]["source_rows"][0]["units"] = new_units
            row["territory_map"]["source_rows"][0]["note"] = note.replace(
                "陕西中部", "陕西大部（汉中属后蜀除外）")
        print("  %s 后周单位表：%d→%d 县" % (label, len(units), len(new_units)))
    for rows, label, key in ((merged["states"], "merged", "territory"),
                             (allst["states"], "all", "territory"),
                             (p05["states"], "period05", "territory")):
        row = find_row(rows, "后周")
        assert "陕西中部" in row[key]
        row[key] = row[key].replace("陕西中部", "陕西大部（汉中属后蜀除外）")
    print("  后周 territory 文本：陕西中部→陕西大部（汉中属后蜀除外）"
          "（merged/all/period05）")

    # ---------- E3：大燕文本 + TM 757/762 变化；merged polygons.use ----------
    for rows, label in ((tm["states"], "tm"), (merged["states"], "merged")):
        row = find_row(rows, "大燕")
        if label == "tm":
            note = row["note"]
            assert "实为河北、河南、山西、山东及关中一带" in note
            row["note"] = (
                "河北、河南、山东三省为大部，山西仅晋南（临汾、运城、晋城三市）、"
                "陕西仅关中东部（西安、咸阳、渭南、铜川、宝鸡五市）；757年失关中，"
                "762年后仅保莫州一带（任丘、河间）。")
            tm_set_change(row, 757,
                          ["河北省", "河南省", "山东省"] + G["jinnan_units"],
                          "757年唐收复长安，大燕失关中。")
            tm_set_change(row, 762, ["任丘市", "河间市"],
                          "762年唐收复洛阳，史朝义退保莫州，大燕仅保莫州一带。")
        else:
            note = row["territory_map"]["source_rows"][0]["note"]
            assert "实为河北、河南、山西、山东及关中一带" in note
            row["territory_map"]["source_rows"][0]["note"] = (
                "河北、河南、山东三省为大部，山西仅晋南（临汾、运城、晋城三市）、"
                "陕西仅关中东部（西安、咸阳、渭南、铜川、宝鸡五市）；757年失关中，"
                "762年后仅保莫州一带（任丘、河间）。")
            row["polygons"]["use"][0]["changes_used"] = [757, 762]
    for rows in (merged["states"], allst["states"], p05["states"]):
        row = find_row(rows, "大燕")
        assert "河北、河南、山西、山东及关中一带" in row["territory"]
        row["territory"] = (
            "河北、河南、山东大部，山西晋南及关中东部"
            "（今河北、河南、山东、山西、陕西等省）；757年失关中，762年后仅保莫州一带")
    print("  大燕：文本 + TM 757/762 变化 + merged polygons.use=[757,762]；"
          "territory 三处同步")

    # ---------- E4：南唐 TM 951 变化 ----------
    nt = find_row(tm["states"], "南唐")
    base_units = list(nt["units"])
    units951 = list(base_units)
    for u in G["hunan_units"]:
        if u not in units951:
            units951.append(u)
    tm_set_change(nt, 951, units951,
                  "951年灭楚，湖南大部（除郴州属南汉外）入南唐；"
                  "958年变化丢湖南（952年刘言已夺）。")
    print("  南唐 TM：+ 951 变化（湖南 %d 县）" % len(G["hunan_units"]))

    # ---------- E5 + D5（高昌回鹘）：单位表删敦煌市，注记/文本“东抵敦煌”→“东抵伊州” ----------
    for rows, label in ((tm["states"], "tm"), (merged["states"], "merged")):
        if label == "tm":
            row = find_row(rows, "高昌回鹘")
            units, note = row["units"], row["note"]
        else:
            row = find_row(rows, "高昌回鹘")
            units = row["territory_map"]["source_rows"][0]["units"]
            note = row["territory_map"]["source_rows"][0]["note"]
        assert "敦煌市" in units and "东抵敦煌" in note
        new_units = [u for u in units if u != "敦煌市"]
        new_note = note.replace("东抵敦煌", "东抵伊州")
        if label == "tm":
            row["units"], row["note"] = new_units, new_note
        else:
            row["territory_map"]["source_rows"][0]["units"] = new_units
            row["territory_map"]["source_rows"][0]["note"] = new_note
        row2 = row if label == "merged" else None
        if row2 is not None:
            assert "盛时东抵敦煌" in row2["territory"]
            row2["territory"] = row2["territory"].replace("盛时东抵敦煌", "盛时东抵伊州")
    row = find_row(allst["states"], "高昌回鹘")
    assert "盛时东抵敦煌" in row["territory"]
    row["territory"] = row["territory"].replace("盛时东抵敦煌", "盛时东抵伊州")
    row = find_row(p05["states"], "高昌回鹘")
    assert "盛时东抵敦煌" in row["territory"]
    row["territory"] = row["territory"].replace("盛时东抵敦煌", "盛时东抵伊州")
    print("  高昌回鹘：单位表删敦煌市；东抵敦煌→东抵伊州"
          "（merged/all/TM/period05）")

    # ---------- D5（甘州回鹘）：单位表删瓜州县、敦煌市 ----------
    for rows, label in ((tm["states"], "tm"), (merged["states"], "merged")):
        if label == "tm":
            row = find_row(rows, "甘州回鹘")
            units = row["units"]
        else:
            row = find_row(rows, "甘州回鹘")
            units = row["territory_map"]["source_rows"][0]["units"]
        assert "瓜州县" in units and "敦煌市" in units
        new_units = [u for u in units if u not in ("瓜州县", "敦煌市")]
        if label == "tm":
            row["units"] = new_units
        else:
            row["territory_map"]["source_rows"][0]["units"] = new_units
    print("  甘州回鹘：单位表删瓜州县、敦煌市（merged/TM）")

    # ---------- D1：后唐单位表删四川诸县 ----------
    for rows, label in ((tm["states"], "tm"), (merged["states"], "merged")):
        if label == "tm":
            row = find_row(rows, "后唐")
            units = row["units"]
        else:
            row = find_row(rows, "后唐")
            units = row["territory_map"]["source_rows"][0]["units"]
        assert {"青羊区", "锦江区", "利州区", "昭化区", "剑阁县"} <= set(units)
        new_units = [u for u in units
                     if u not in ("青羊区", "锦江区", "利州区", "昭化区", "剑阁县")]
        if label == "tm":
            row["units"] = new_units
        else:
            row["territory_map"]["source_rows"][0]["units"] = new_units
    print("  后唐：单位表删四川五县（merged/TM）")

    # ---------- E6：晋/后梁 TM 变化 + merged polygons.use ----------
    jin = find_row(tm["states"], "晋")
    ch910 = [c for c in jin["changes"] if c["year"] == 910][0]
    assert "河南省" in ch910["units"]
    ch910["units"] = [u for u in ch910["units"] if u != "河南省"]
    ch910["note"] = ("910 年柏乡之战后成德、义武二镇归晋；魏博六州仍属后梁，"
                     "915 年六月方降晋（见 915 年变化）。")
    tm_set_change(jin, 915, ["山西省", "河北省", "河南省", "陕西省", "内蒙古自治区"],
                  "915 年六月杨师厚死、魏博军乱降晋，李存勖入魏州；"
                  "魏博六州（魏、博、相、卫、澶、磁）归晋。")
    assert "加 910 变化 (河北三镇); 913 变化重建。" in jin["note"]
    jin["note"] = jin["note"].replace(
        "加 910 变化 (河北三镇); 913 变化重建。",
        "加 910 变化（成德、义武二镇）；加 915 变化（魏博六州）；913 变化重建。")
    hliang = find_row(tm["states"], "后梁")
    ch910 = [c for c in hliang["changes"] if c["year"] == 910][0]
    ch910["note"] = ("910 年柏乡之战后成德、义武二镇倒向晋，后梁失河北二镇；"
                     "魏博六州仍属后梁（见 915 年变化）。")
    tm_set_change(hliang, 915, list(ch910["units"]),
                  "915 年六月魏博六州降晋，后梁失魏、博、相、卫、澶、磁六州。")
    assert "基底加河北三镇 (907–910 属后梁); 加 910 变化。" in hliang["note"]
    hliang["note"] = hliang["note"].replace(
        "基底加河北三镇 (907–910 属后梁); 加 910 变化。",
        "基底加河北三镇（907–910属后梁）；加 910 变化（成德、义武）；"
        "加 915 变化（魏博六州归晋）。")
    for row in merged["states"]:
        if row["name"] == "晋":
            assert row["polygons"]["use"][0]["changes_used"] == [910, 913]
            row["polygons"]["use"][0]["changes_used"] = [910, 913, 915]
        if row["name"] == "后梁":
            assert row["polygons"]["use"][0]["changes_used"] == [910]
            row["polygons"]["use"][0]["changes_used"] = [910, 915]
        if row["name"] == "辽":
            use = row["polygons"]["use"][0]
            assert use["changes_used"] == [913, 926, 936, 938, 1038, 1115, 1122, 1123]
            assert use["changes_ignored"] == [911]
            use["changes_used"] = [926, 936, 938, 1038, 1115, 1122, 1123]
            use["changes_ignored"] = []
    print("  晋/后梁 TM：910 变化改注 + 915 变化；merged polygons.use 同步；"
          "辽 merged polygons.use 删 913/911")

    # ---------- D2：辽 TM 938 变化注记 + 行注记 911/913 句 ----------
    liao = find_row(tm["states"], "辽")
    ch938 = [c for c in liao["changes"] if c["year"] == 938][0]
    assert "938 年后晋石敬瑭割让燕云十六州" in ch938["note"]
    ch938["note"] = (
        "936 年后晋石敬瑭约割燕云十六州与辽（天福元年十一月即位时约割），"
        "938 年辽正式接管、图籍来献并改幽州为南京，辽始有燕京（今北京）"
        "及河北北部；此前辽境不含燕云。")
    assert "911 变化列入 ignored, governing 为 913。" in liao["note"]
    liao["note"] = liao["note"].replace(
        "911 变化列入 ignored, governing 为 913。",
        "911/913 年早于建国（916）的两个变化已删（冗余，渲染永不生效；913 版与基底相同）。")
    print("  辽 TM：938 变化注记改 936 约割/938 接管；行注记 911/913 句已改")

    # ---------- 三处镜像同步·滞后项：period_05 辽 907→916、晋 911→913 ----------
    # 辽：merged/all 已取 916 建国口径，period_05 仍为 907——build_merged_states.py
    # 按 (name, start, end) 查 period 文件，键失配会使重建失败，故同步始年与 notes。
    liao_p05 = find_row(p05["states"], "辽", start=907)
    liao_all = find_row(allst["states"], "辽")
    assert liao_p05["end"] == 1125
    liao_p05["start"] = 916
    liao_p05["notes"] = liao_all["notes"]
    assert "本表取916年为始年" in liao_p05["notes"]
    # 始年改后须移到排序位置：原在 907 组中（后梁/辽/岐），916 应落在
    # 燕（911）与南汉（917）之间，否则 period_05 不再按 start 排序。
    p05["states"].remove(liao_p05)
    starts = [r["start"] for r in p05["states"]]
    assert starts == sorted(starts)
    pos = bisect.bisect_right(starts, 916)
    p05["states"].insert(pos, liao_p05)
    assert p05["states"][pos - 1]["name"] == "燕"
    assert p05["states"][pos + 1]["name"] == "南汉"
    # 晋：period_05 notes“911年灭燕”与自身 territory 字段（913年）及
    # all_states/merged、多边形 913 变化 event（“913年李存勖灭刘守光”）均不一致，同步为 913。
    jin_p05 = find_row(p05["states"], "晋")
    assert "911年灭燕" in jin_p05["notes"]
    assert "913年灭燕" in find_row(allst["states"], "晋")["notes"]
    jin_p05["notes"] = jin_p05["notes"].replace("911年灭燕", "913年灭燕")
    print("  period_05 滞后同步：辽始年 907→916（notes 同步 all_states）；"
          "晋 notes 911年灭燕→913年灭燕")

    # ---------- E8：隋朝君主表 source ----------
    sui = rulers["rulers"]["隋朝"]
    assert "杨浩618年在位不足两月" in sui["source"]
    sui["source"] = sui["source"].replace(
        "杨浩618年在位不足两月",
        "杨浩618年在位约五月（618年四月–九月，见《新唐书·高祖本纪》）")
    print("  隋朝君主表 source：杨浩不足两月→约五月")

    # ---------- P8：618 段 notes（有则不动，缺则补） ----------
    seg618 = [s for s in events["key_years"] if s["year"] == 618][0]
    if P8_SENTENCE not in seg618.get("notes", ""):
        seg618["notes"] = (seg618.get("notes", "") + " " + P8_SENTENCE + "。").strip()
        print("  P8：618 段 notes 原无说明，已补上")
    else:
        print("  P8：618 段 notes 已有说明，不动")

    dump_indent1(P["merged"], merged)
    dump_indent1(P["all"], allst)
    dump_single(P["tm"], tm)
    dump_indent1(P["rulers"], rulers)
    dump_indent1(P["events"], events)
    dump_compact(P["period05"], p05)
    print("== 小文件写完 ==")


# ---------------------------------------------------------------- phase 4：自检
def verify_all(P, G):
    print("== 自检 ==")
    merged = load_json(P["merged"])
    allst = load_json(P["all"])
    tm = load_json(P["tm"])
    rulers = load_json(P["rulers"])
    events = load_json(P["events"])
    assert merged["counts"]["total"] == 450
    assert merged["counts"]["in_video_range_-2600_1912"] == 433
    assert merged["counts"]["map_only_in_range"] == 377
    assert len(merged["states"]) == 450
    assert allst["total"] == 471 and len(allst["states"]) == 471
    assert tm["total"] == 470 and len(tm["states"]) == 470
    assert find_row(merged["states"], "归义军")["start"] == 851
    assert find_row(merged["states"], "归义军")["notes"][0].startswith(
        "单一条目，无合并。851年")
    assert find_row(allst["states"], "归义军")["notes"].startswith("851年")
    assert not find_row(allst["states"], "归义军")["notes"].startswith("单一条目")
    assert find_row(allst["states"], "归义军")["territory_provinces"] == ["甘肃省"]
    assert find_row(tm["states"], "归义军")["units"] == ["敦煌市", "瓜州县"]
    assert "杨浩618年在位约五月" in rulers["rulers"]["隋朝"]["source"]
    assert "不足两月" not in rulers["rulers"]["隋朝"]["source"]
    seg618 = [s for s in events["key_years"] if s["year"] == 618][0]
    assert P8_SENTENCE in seg618["notes"]
    assert "敦煌市" not in find_row(tm["states"], "高昌回鹘")["units"]
    assert "瓜州县" not in find_row(tm["states"], "甘州回鹘")["units"]
    assert "敦煌市" not in find_row(tm["states"], "甘州回鹘")["units"]
    ht = find_row(tm["states"], "后唐")
    assert not ({"青羊区", "锦江区", "利州区", "昭化区", "剑阁县"} & set(ht["units"]))
    assert "陕西大部（汉中属后蜀除外）" in find_row(tm["states"], "后周")["note"]
    assert "陕西大部（汉中属后蜀除外）" in find_row(allst["states"], "后周")["territory"]
    assert [c["year"] for c in find_row(tm["states"], "南唐")["changes"]] == [951, 958]
    jin = find_row(tm["states"], "晋")
    assert [c["year"] for c in jin["changes"]] == [910, 915]
    hliang = find_row(tm["states"], "后梁")
    assert [c["year"] for c in hliang["changes"]] == [910, 915]
    print("  小文件自检通过（counts/归义军/单位表/注记/君主表/P8）")
    # period_05 同步校验：56 行、仍按 start 排序；D 组 15 国与 all_states 逐字段全等
    p05 = load_json(P["period05"])
    assert len(p05["states"]) == 56
    assert [r["start"] for r in p05["states"]] == sorted(
        r["start"] for r in p05["states"])
    fields = ["capital", "end", "founder", "name", "notes", "region",
              "start", "territory", "territory_provinces"]
    for nm in ["隋朝", "唐朝", "薛延陀", "武周", "大燕", "甘州回鹘",
               "高昌回鹘", "晋", "后梁", "辽", "后唐", "南唐", "后周",
               "归义军", "定难军"]:
        for f in fields:
            assert find_row(allst["states"], nm)[f] == \
                find_row(p05["states"], nm)[f], ("period05", nm, f)
    assert find_row(p05["states"], "辽")["start"] == 916
    assert "911年灭燕" not in find_row(p05["states"], "晋")["notes"]
    print("  period_05 自检通过（56 行；15 国与 all_states 逐字段全等）")
    del p05
    del merged, allst, tm, rulers, events
    gc.collect()

    def chk(name, expect_area=None, expect_changes=None):
        h = poly_entry(P["poly"], name)
        e = h[2]
        if expect_area is not None:
            a = area_of(make_valid(shape(e["geometry"])))
            assert abs(a - expect_area) < 0.1, (name, a, expect_area)
        if expect_changes is not None:
            assert [c["year"] for c in e.get("changes", [])] == expect_changes, \
                (name, [c["year"] for c in e.get("changes", [])])
        return h

    h = chk("归义军", G["guiyijun_area"], [])
    assert point_in(make_valid(shape(h[2]["geometry"])), 94.66, 40.14)
    assert point_in(make_valid(shape(h[2]["geometry"])), 95.78, 40.52)
    del h
    gc.collect()
    h = chk("后周", G["houzhou_base_area"], [955, 959])
    g = make_valid(shape(h[2]["geometry"]))
    prov = province_overlap_pg(g)
    assert abs(prov.get("山西省", 0) - 10.71) < 0.15, prov
    assert abs(prov.get("陕西省", 0) - 17.75) < 0.15, prov
    assert not point_in(g, 112.55, 37.87) and not point_in(g, 113.30, 40.08)
    assert not point_in(g, 107.02, 33.07)
    assert point_in(g, 111.52, 36.08) and point_in(g, 108.94, 34.34)
    assert point_in(g, 109.49, 36.59) and point_in(g, 113.58, 37.86)
    c955 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 955][0]["geometry"]))
    c959 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 959][0]["geometry"]))
    # 955 增量 1.33（原 1.64 减已入补丁的凤州约 0.30）；959 增量仍 0.43
    assert abs(c955.difference(g).area - 1.33) < 0.06
    assert abs(c959.difference(c955).area - 0.43) < 0.06
    del h, g, c955, c959
    gc.collect()
    h = chk("薛延陀", G["xueyantuo_area"], [])
    g = make_valid(shape(h[2]["geometry"]))
    assert not point_in(g, 111.75, 40.84) and not point_in(g, 105.71, 38.85)
    assert point_in(g, 111.98, 43.65)
    del h, g
    gc.collect()
    h = chk("大燕", G["dayan_base_area"], [757, 762])
    g = make_valid(shape(h[2]["geometry"]))
    assert point_in(g, 108.94, 34.34) and point_in(g, 112.45, 34.62)
    assert not point_in(g, 112.55, 37.87) and not point_in(g, 107.02, 33.07)
    c757 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 757][0]["geometry"]))
    c762 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 762][0]["geometry"]))
    assert not point_in(c757, 108.94, 34.34) and point_in(c757, 112.45, 34.62)
    assert point_in(c762, 116.10, 38.70) and point_in(c762, 116.08, 38.44)
    assert not point_in(c762, 112.45, 34.62)
    del h, g, c757, c762
    gc.collect()
    h = chk("南唐", None, [945, 951, 958])
    c951 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 951][0]["geometry"]))
    assert abs(c951.area - G["nantang_951_area"]) < 0.1
    assert point_in(c951, 112.57, 26.90) and not point_in(c951, 113.01, 25.77)
    del h, c951
    gc.collect()
    h = chk("高昌回鹘", 42.96, [1006, 1038, 1134, 1218, 1227])
    for c in h[2]["changes"]:
        assert not point_in(make_valid(shape(c["geometry"])), 94.66, 40.14), c["year"]
    assert not point_in(make_valid(shape(h[2]["geometry"])), 94.66, 40.14)
    del h
    gc.collect()
    h = chk("晋", None, [910, 913, 915])
    for y, expect in ((910, 21.84), (913, 22.90), (915, 26.66)):
        cg = make_valid(shape([c for c in h[2]["changes"] if c["year"] == y][0]["geometry"]))
        assert abs(cg.area - expect) < 0.1, (y, cg.area)
    c910 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 910][0]["geometry"]))
    c915 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 915][0]["geometry"]))
    assert not point_in(c910, 114.93, 36.36) and point_in(c915, 114.93, 36.36)
    assert point_in(c910, 114.51, 38.04)
    del h, c910, c915
    gc.collect()
    h = chk("后梁", None, [910, 915])
    c910 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 910][0]["geometry"]))
    c915 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 915][0]["geometry"]))
    assert abs(c910.area - 36.51) < 0.1 and abs(c915.area - 32.75) < 0.1
    assert point_in(c910, 114.93, 36.36) and not point_in(c915, 114.93, 36.36)
    del h, c910, c915
    gc.collect()
    h = chk("唐朝", 82.03, None)
    g = make_valid(shape(h[2]["geometry"]))
    assert point_in(g, 112.24, 32.69) and point_in(g, 112.53, 32.99)
    c619 = make_valid(shape([c for c in h[2]["changes"] if c["year"] == 619][0]["geometry"]))
    assert abs(c619.area - 117.58) < 0.1
    assert point_in(c619, 112.24, 32.69)
    del h, g, c619
    gc.collect()
    h = chk("辽", None, [926, 936, 938, 1038, 1115, 1122, 1123])
    assert "913版与基底相同" in (h[2].get("note") or "")
    assert "936年石敬瑭约割燕云十六州、938年辽接管" in \
        [c for c in h[2]["changes"] if c["year"] == 938][0].get("event", "")
    del h
    gc.collect()
    h = chk("武周", None, [691, 692])
    assert "690年基底＝唐763年变化几何" not in (h[2].get("note") or "")
    assert "较唐763版多甘肃约41.1" in (h[2].get("note") or "")
    del h
    gc.collect()
    trim()
    log_rss("自检（多边形逐项）通过，开始 check_parses 全量解析")
    total, n = pt.check_parses(P["poly"])
    print("  多边形自检通过；check_parses：total=%d，states=%d" % (total, n))
    print("== 自检全部通过 ==")


def main():
    ap = argparse.ArgumentParser(description="D组（隋唐五代）修复补丁")
    ap.add_argument("--root", default=HERE, help="工作目录（默认：脚本所在目录）")
    args = ap.parse_args()
    P = paths(args.root)
    for k, v in P.items():
        assert os.path.exists(v), "缺文件：%s" % v
    log_rss("启动")
    check_baseline(P)
    G = compute_all(P)
    # 几何已算完：释放县/省缓存（约 200MB+），再写多边形，避免与每次
    # 读入 200MB 文本的峰值叠加。
    import bigfix_lib as _bl
    _bl._counties = None
    _bl._cities = None
    _bl._provinces = None
    trim()
    log_rss("释放县缓存，开始写多边形")
    apply_polygons(P, G)
    apply_small_files(P, G)
    verify_all(P, G)
    print("DONE：D组修复全部应用并自检通过。")
    print("  改动：L1 + E1..E8 + D1..D5（15 项）+ P8 核对（无须改）")
    print("  注意：本补丁不改 full_video_v1_config.json；总指挥应用后须重跑"
          " check_consistency.py 并重建配置。")


if __name__ == "__main__":
    main()
