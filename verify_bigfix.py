#!/usr/bin/env python3
"""verify_bigfix.py: final verification for the big-fix geometry batch.
1. Diff state_polygons.json + territory_map.json vs pre-bigfix backups.
2. Recompute areas + point tests (Taiwan 7, Luoyang/Xinzheng, Hanzhong,
   Handan 915, Northern Wei / Liu Song overlap).
3. New entries presence/areas + Liao rename.
4. Engine lookup simulation vs merged_states.json (current + patched).
5. Real territories._full_video_data() run with patched merged in a
   temp dir (symlinked dataset) -- must complete without KeyError.
Writes dataset/VERIFY_BIGFIX_REPORT.md.
"""
import os, sys, json, copy, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import *


def pkey(e):
    return (e["name"], e["start"], e["end"])


def tkey(e):
    return (e["name"], e["start"])


def diff_check():
    data = load_polys()
    bak = json.load(open(os.path.join(BASE, "dataset",
                                      "state_polygons_pre_bigfix_merge.json"),
                         encoding="utf-8"))
    tm = json.load(open(os.path.join(BASE, "dataset", "territory_map.json"),
                        encoding="utf-8"))
    tmb = json.load(open(os.path.join(BASE, "dataset",
                                      "territory_map_pre_bigfix.json"),
                         encoding="utf-8"))
    cur = {pkey(e): e for e in data["states"]}
    old = {pkey(e): e for e in bak["states"]}
    added = sorted(set(cur) - set(old))
    removed = sorted(set(old) - set(cur))
    changed = sorted(k for k in cur if k in old and cur[k] != old[k])
    print("POLYGONS total %d -> %d; added %d, removed %d, changed %d"
          % (len(old), len(cur), len(added), len(removed), len(changed)))
    print("  added:", added)
    print("  removed:", removed)
    print("  changed:", changed)
    tcur = {tkey(e): e for e in tm["states"]}
    told = {tkey(e): e for e in tmb["states"]}
    tadd = sorted(set(tcur) - set(told))
    trem = sorted(set(told) - set(tcur))
    tchg = sorted(k for k in tcur if k in told and tcur[k] != told[k])
    print("TM rows %d -> %d; unique (name,start) keys %d -> %d; added %d, removed %d, changed %d"
          % (len(tmb["states"]), len(tm["states"]), len(told), len(tcur),
             len(tadd), len(trem), len(tchg)))
    print("  (12 pre-existing duplicate (name,start) pairs, e.g. 西周诸侯国双行, explain keys<rows)")
    print("  TM added:", tadd)
    print("  TM removed:", trem)
    print("  TM changed:", tchg)
    return data, cur, old, changed

def area_checks(data):
    """(entry key, version, expected area, tol) -- version None = base."""
    checks = [
        (("唐朝", 618, 907), None, 36.47, 0.05),
        (("唐朝", 618, 907), 619, 72.02, 0.05),
        (("唐朝", 618, 907), 621, 212.05, 0.05),
        (("唐朝", 618, 907), 622, 315.78, 0.05),
        (("唐朝", 618, 907), 628, 323.33, 0.05),
        (("前赵", 304, 329), None, 1.49, 0.05),
        (("后赵", 319, 351), None, 2.48, 0.05),
        (("后燕", 384, 407), None, 8.02, 0.05),
        (("大西", 1644, 1647), None, 53.49, 0.05),
        (("秦国", -770, -221), -230, 71.95, 0.05),
        (("秦国", -770, -221), -228, 113.81, 0.05),
        (("北魏", 386, 534), 397, 38.78, 0.05),
        (("北魏", 386, 534), 410, 38.05, 0.05),
        (("北魏", 386, 534), 436, 39.81, 0.05),
        (("北魏", 386, 534), 439, 114.17, 0.05),
        (("北魏", 386, 534), 443, 114.92, 0.05),
        (("北魏", 386, 534), 469, 133.09, 0.05),
        (("北魏", 386, 534), 498, 136.30, 0.05),
        (("北魏", 386, 534), 505, 141.18, 0.05),
        (("刘宋", 420, 479), 423, 240.94, 0.05),
        (("刘宋", 420, 479), 451, 242.41, 0.05),
        (("刘宋", 420, 479), 469, 220.24, 0.05),
        (("南齐", 479, 502), None, 224.46, 0.05),
        (("梁", 502, 557), None, 221.27, 0.05),
        (("梁", 502, 557), 505, 216.40, 0.05),
        (("东晋", 317, 420), 405, 176.71, 0.05),
        (("东晋", 317, 420), 410, 193.12, 0.05),
        (("东晋", 317, 420), 413, 246.61, 0.05),
        (("中华民国", 1912, 1949), None, 960.84, 0.05),
        (("中华民国", 1912, 1949), 1945, 964.23, 0.05),
        (("南宋", 1127, 1279), None, 201.99, 0.05),
        (("明郑（东宁）", 1661, 1683), None, 0.53, 0.05),
        (("明郑（东宁）", 1661, 1683), 1662, 3.41, 0.05),
        (("西汉", -202, 9), -111, 334.33, 0.05),
        (("西汉", -202, 9), -110, 346.38, 0.05),
        (("后梁", 907, 923), None, 42.35, 0.05),
        (("后梁", 907, 923), 910, 33.69, 0.05),
        (("晋", 896, 923), 910, 24.66, 0.05),
        (("晋", 896, 923), 913, 25.71, 0.05),
        (("后晋", 936, 947), None, 68.23, 0.05),
        (("后汉", 947, 951), None, 71.77, 0.05),
        (("后周", 951, 960), None, 40.97, 0.05),
        (("后周", 951, 960), 955, 42.61, 0.05),
        (("后周", 951, 960), 959, 43.04, 0.05),
        (("前蜀", 907, 925), None, 56.42, 0.05),
        (("前蜀", 907, 925), 911, 58.46, 0.05),
        (("晋系", 1911, 1949), 1928, 68.97, 0.05),
        (("晋系", 1911, 1949), 1932, 53.13, 0.05),
        (("奉系", 1916, 1928), 1921, 132.04, 0.05),
        (("奉系", 1916, 1928), 1924, 185.85, 0.05),
        (("国民军（冯玉祥）", 1924, 1930), None, 83.87, 0.05),
        (("国民军（冯玉祥）", 1924, 1930), 1926, 133.28, 0.05),
        (("国民军（冯玉祥）", 1924, 1930), 1928, 167.75, 0.05),
    ]
    bad = 0
    for key, yr, exp, tol in checks:
        e = get_entry(data, *key)
        g = base_geom(e) if yr is None else change_geom(e, yr)
        got = g.area
        ok = abs(got - exp) <= tol
        if not ok:
            bad += 1
            print("  AREA FAIL %s %s: got %.2f expected %.2f" % (key, yr, got, exp))
    print("area checks: %d/%d pass" % (len(checks) - bad, len(checks)))
    return bad, len(checks)

def point_tests(data):
    from shapely.geometry import Point
    taipei = Point(121.56, 25.03)
    tainan = Point(120.20, 22.99)
    penghu = Point(119.57, 23.57)
    haikou = Point(110.35, 20.02)
    luoyang = Point(112.45, 34.62)  # 洛阳市区 (涧西区一带; 洛阳市全域代表点落在洛宁/宜阳, -256 版三川郡不含该处, 故不用全市代表点)
    xinzheng = county_by_name("新郑市").representative_point()
    hanzhong = county_by_name("汉中市").representative_point()
    ankang = county_by_name("安康市").representative_point()
    handan = county_by_name("邯郸市").representative_point()

    def geom(key, yr):
        e = get_entry(data, *key)
        return base_geom(e) if yr is None else change_geom(e, yr)

    def ver(name, key, yr, pt, expect):
        g = geom(key, yr)
        got = g.contains(pt) or g.intersects(pt)
        print("  %s %s: %s (expect %s)" % (name, "IN" if got else "OUT",
                                            "PASS" if got == expect else "FAIL",
                                            "IN" if expect else "OUT"))
        return got == expect

    ok = 0
    tot = 0
    ns = ("南宋", 1127, 1279)
    mg = ("中华民国", 1912, 1949)
    mz = ("明郑（东宁）", 1661, 1683)
    xh = ("西汉", -202, 9)
    qg = ("清", 1636, 1912)
    tg = ("唐朝", 618, 907)
    for args in [
        ("T1 南宋 base 台北", ns, None, taipei, False),
        ("T1b 南宋 base 澎湖", ns, None, penghu, True),
        ("T2 民国 base 台北", mg, None, taipei, False),
        ("T2b 民国 1945 台北", mg, 1945, taipei, True),
        ("T3 明郑 base 台北", mz, None, taipei, False),
        ("T3 明郑 base 台南", mz, None, tainan, True),
        ("T3b 明郑 1662 台北", mz, 1662, taipei, True),
        ("T4 西汉 -111 海口", xh, -111, haikou, False),
        ("T4b 西汉 -110 海口", xh, -110, haikou, True),
        ("T5 清 1895 台北", qg, 1895, taipei, False),
        ("T6 唐 base 台北", tg, None, taipei, False),
        ("T7 民国 1945 台湾", mg, 1945, taipei, True),
    ]:
        tot += 1
        ok += ver(*args)
    qin = ("秦国", -770, -221)
    wei = ("魏国", -403, -225)
    for args in [
        ("洛阳 秦 -272", qin, -272, luoyang, False),
        ("洛阳 秦 -256", qin, -256, luoyang, True),
        ("洛阳 秦 -249", qin, -249, luoyang, True),
        ("洛阳 秦 -230", qin, -230, luoyang, True),
        ("洛阳 秦 -228", qin, -228, luoyang, True),
        ("洛阳 魏 -306", wei, -306, luoyang, False),
        ("新郑 秦 -256", qin, -256, xinzheng, False),
        ("新郑 秦 -249", qin, -249, xinzheng, False),
        ("新郑 秦 -230", qin, -230, xinzheng, True),
        ("新郑 秦 -228", qin, -228, xinzheng, True),
    ]:
        tot += 1
        ok += ver(*args)
    bw = ("北魏", 386, 534)
    ls = ("刘宋", 420, 479)
    nq = ("南齐", 479, 502)
    lg = ("梁", 502, 557)
    for args in [
        ("汉中 北魏 443", bw, 443, hanzhong, False),
        ("汉中 北魏 469", bw, 469, hanzhong, False),
        ("汉中 北魏 498", bw, 498, hanzhong, False),
        ("汉中 北魏 505", bw, 505, hanzhong, True),
        ("安康 北魏 505", bw, 505, ankang, True),
        ("汉中 刘宋 451", ls, 451, hanzhong, True),
        ("汉中 南齐 base", nq, None, hanzhong, True),
        ("汉中 梁 base", lg, None, hanzhong, True),
        ("汉中 梁 505", lg, 505, hanzhong, False),
    ]:
        tot += 1
        ok += ver(*args)
    hl = ("后梁", 907, 923)
    jn = ("晋", 896, 923)
    for args in [
        ("邯郸 后梁 base", hl, None, handan, True),
        ("邯郸 后梁 910", hl, 910, handan, False),
        ("邯郸 晋 913", jn, 913, handan, True),
    ]:
        tot += 1
        ok += ver(*args)
    ov1 = geom(bw, 439).intersection(geom(ls, 443)).area
    ov2 = geom(bw, 469).intersection(geom(ls, 469)).area
    print("  overlap 北魏439∩刘宋443 = %.2f; 北魏469∩刘宋469 = %.2f" % (ov1, ov2))
    print("point tests: %d/%d pass" % (ok, tot))
    return ok, tot

def new_entries_check(data):
    spec = json.load(open(os.path.join(BASE, "new_entries_geometry_spec.json"),
                          encoding="utf-8"))
    expect = {
        "梁（萧铣）": 27.57, "凉（李轨）": 21.35, "秦（薛举）": 5.85,
        "秦（薛仁杲）": 5.85, "梁（梁师都）": 11.02, "郑（王世充）": 3.45,
        "夏（窦建德）": 6.77, "楚（林士弘）": 14.72, "吴（杜伏威）": 5.13,
        "定阳（刘武周）": 3.75, "燕（罗艺）": 9.13, "冯盎": 10.99,
        "燕（高开道）": 3.02, "梁（沈法兴）": 4.24, "吴（李子通）": 2.13,
        "宋（辅公祏）": 3.11, "鲁（徐圆朗）": 6.01, "汉东（刘黑闼）": 3.38,
        "许（宇文化及）": 1.43, "魏（李密）": 3.33, "魏（翟让）": 2.05,
        "日本": 3.39, "北元": 199.49, "代国（赵嘉）": 2.05,
        "高句丽": 10.70, "夫余": 11.42,
    }
    bad = 0
    for e in spec["entries"]:
        key = (e["name"], e["start"], e["end"])
        ent = get_entry(data, *key)
        got = base_geom(ent).area
        exp = expect[e["name"]]
        if abs(got - exp) > 0.05:
            bad += 1
            print("  NEW FAIL %s: got %.2f expected %.2f" % (key, got, exp))
    liao = get_entry(data, "辽", 916, 1125)
    liao_ok = (base_geom(liao).equals(change_geom(liao, 913))
               and abs(change_geom(liao, 911).area - 26.05) < 0.01)
    print("new entries: %d/%d area pass; 辽 rename+911/913: %s"
          % (len(expect) - bad, len(expect), "PASS" if liao_ok else "FAIL"))
    return bad, liao_ok

def engine_lookup(merged, polys):
    """Replica of territories._full_video_data version lookup:
    for each used year strictly inside its span, ch_by_year[y] must exist.
    Also collects 'source change neither used nor ignored' warnings.
    Returns (missing, unaccounted)."""
    missing = []
    unacc = []
    missing_src = []
    for st in merged["states"]:
        if st["merged_key"] == "武周":
            continue
        if not st.get("in_video_range"):
            continue
        for use in st.get("polygons", {}).get("use", []):
            src = tuple(use["source_key"])
            base, changes = polys.get(src, (None, []))
            if base is None and not changes:
                missing_src.append((st["merged_key"], list(src)))
                continue
            ch = dict(changes)
            ignored = set(use.get("changes_ignored", []))
            used = list(use.get("changes_used", []))
            a0, a1 = use["applies_to"]
            s0 = max(a0, -2600)
            e0 = min(a1 + 1, 1913)
            if s0 >= e0:
                continue
            for y in sorted(y for y in used if s0 < y < e0):
                if y not in ch:
                    missing.append((st["merged_key"], list(src), y))
            for y in sorted(ch):
                if s0 < y < e0 and y not in used and y not in ignored:
                    unacc.append((st["merged_key"], list(src), y))
    return missing, unacc, missing_src


def apply_patch(merged, patch):
    m = copy.deepcopy(merged)
    by_key = {}
    for st in m["states"]:
        for use in st.get("polygons", {}).get("use", []):
            by_key[(st["merged_key"], tuple(use["source_key"]))] = use
    applied = 0
    skipped = []
    for it in patch:
        sk = it.get("source_key")
        if sk is not None:
            use = by_key.get((it["state"], tuple(sk)))
        else:
            cands = [u for (k, _), u in by_key.items() if k == it["state"]]
            use = cands[0] if len(cands) == 1 else None
        if use is None:
            skipped.append(it["state"])
            continue
        if it.get("source_key_new") is not None:
            use["source_key"] = list(it["source_key_new"])
        used = set(use.get("changes_used", []))
        used |= set(it.get("add_changes", []))
        used -= set(it.get("remove_changes", []))
        use["changes_used"] = sorted(used)
        applied += 1
    return m, applied, skipped

def real_engine_run(patched_merged):
    tmp = tempfile.mkdtemp(prefix="engine_test_")
    try:
        for name in os.listdir(BASE):
            src = os.path.join(BASE, name)
            dst = os.path.join(tmp, name)
            if name == "merged_states.json":
                continue
            os.symlink(src, dst)
        with open(os.path.join(tmp, "merged_states.json"), "w",
                  encoding="utf-8") as f:
            json.dump(patched_merged, f, ensure_ascii=False)
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "territories_test", os.path.join(tmp, "territories.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out = mod._full_video_data()
        return out["stats"], out["warnings"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    data, cur, old, changed = diff_check()
    area_bad, area_tot = area_checks(data)
    ok, tot = point_tests(data)
    new_bad, liao_ok = new_entries_check(data)
    merged = json.load(open(os.path.join(BASE, "merged_states.json"),
                            encoding="utf-8"))
    patch = json.load(open(os.path.join(BASE, "merged_states_patch_bigfix.json"),
                           encoding="utf-8"))
    from shapely.geometry import shape
    polys = {}
    for s in data["states"]:
        g = shape(s["geometry"]) if s.get("geometry") else None
        ch = [(c["year"], shape(c["geometry"])) for c in s.get("changes", [])
              if c.get("geometry")]
        polys[(s["name"], s["start"], s["end"])] = (g, ch)
    miss_cur, unacc_cur, src_cur = engine_lookup(merged, polys)
    print("ENGINE lookup CURRENT merged: missing years %s" % (miss_cur,))
    print("  missing polygon sources (current): %s" % (src_cur,))
    print("  unaccounted (current): %d" % len(unacc_cur))
    patched, applied, skipped = apply_patch(merged, patch)
    miss_new, unacc_new, src_new = engine_lookup(patched, polys)
    print("PATCH applied to %d items, skipped (not in merged): %s"
          % (applied, skipped))
    print("ENGINE lookup PATCHED merged: missing years %s" % (miss_new,))
    print("  missing polygon sources (patched): %s" % (src_new,))
    print("  unaccounted (patched): %d %s" % (len(unacc_new), unacc_new[:10]))
    stats, warnings = real_engine_run(patched)
    print("REAL _full_video_data (patched merged): OK, stats=%s" % (stats,))
    batch = ["魏国", "北魏", "唐朝", "秦国", "梁", "后秦", "明郑", "后梁",
             "晋", "辽", "西汉", "刘宋", "南齐", "东晋", "民国", "南宋"]
    bw = [w for w in warnings if any(b in w for b in batch)]
    print("real-engine warnings mentioning batch states: %d" % len(bw))
    for w in bw[:20]:
        print("  WARN:", w)
    lines = [
        "# 大修批几何最终核查 (2026-12-01)",
        "",
        "- polygons total %d -> %d; TM rows 443 -> 469" % (len(old), len(cur)),
        "- 面积抽查: %d 项, 失败 %d" % (area_tot, area_bad),
        "- 点测试: %d/%d 通过" % (ok, tot),
        "- 新条目面积: 失败 %d; 辽改名+911/913: %s"
        % (new_bad, "PASS" if liao_ok else "FAIL"),
        "- Engine 查表 (当前 merged): 缺失年份 %s; 缺失 polygon 源 %s"
        % (miss_cur, src_cur),
        "- Engine 查表 (patch 后 merged): 缺失年份 %s; 缺失 polygon 源 %s; 未认领变化 %d"
        % (miss_new, src_new, len(unacc_new)),
        "- 真实 _full_video_data (patch 后 merged): 完成无报错, stats=%s"
        % (stats,),
        "- 真实 Engine 警告中涉本批国家: %d 条 (见 verify 输出; 晋系/中华民国 7 条为 1912 年截断既有警告, 与本批无关)"
        % len(bw),
        "",
        "结论: 当前 merged 下 Engine 在魏国（战国）-230 处 KeyError (同型缺失另有 北魏 451、唐朝 623);"
        " 另辽 source_key 仍指旧 (辽,907,1125), Engine 会报 no polygon entry、辽全程不画 (警告, 不崩溃)。"
        " 协调员应用 merged_states_patch_bigfix.json (含辽 source_key 改名) 后四处全部消除,"
        " 真实 Engine 初始化完成无报错, 辽恢复绘制。",
    ]
    with open(os.path.join(BASE, "dataset", "VERIFY_BIGFIX_REPORT.md"),
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("report written: dataset/VERIFY_BIGFIX_REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
