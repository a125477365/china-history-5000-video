#!/usr/bin/env python3
"""地图大修复批 2026-12-03 落盘脚本（只改数据/几何层，不改引擎）.

用法: ~/.venvs/china5000/bin/python apply_map_bigfix_20261203.py <stage>
  stage: mongolia | tibet | xinjiang | mingtang | config | verify
每阶段: 改 dataset/state_polygons.json (切片解析+拼接, 不全量加载),
merged_states.json / dataset/all_states.json / dataset/territory_map.json
(新条目 + changes_used + counts), 完成后需人工跑 check_consistency.py.
config 阶段: territories.full_video_tables() 重生成 regions/control/lanes,
并给新条目上色 (旧色冻结不变).
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bigfix_lib import (load_counties, load_provinces, clean, counties_union,
                        county_by_name, counties_by_prefix, province_geom)
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
POLY = os.path.join(BASE, "dataset", "state_polygons.json")
MERGED = os.path.join(BASE, "merged_states.json")
ALLST = os.path.join(BASE, "dataset", "all_states.json")
TMAP = os.path.join(BASE, "dataset", "territory_map.json")
CFG = os.path.join(BASE, "full_video_v1_config.json")
TAG = "【地图大修复批 2026-12-03】"


# ------------------------------------------------------------------ GADM
def gadm(path, names=None):
    d = json.load(open(os.path.join(BASE, path), encoding="utf-8"))
    feats = d["features"]
    if names is not None:
        feats = [f for f in feats if f["properties"]["NAME_1"] in set(names)]
        got = {f["properties"]["NAME_1"] for f in feats}
        missing = set(names) - got
        assert not missing, (path, missing)
    geoms = [make_valid(shape(f["geometry"])) for f in feats]
    return clean(unary_union(geoms))

def load_gadm_all():
    mng0 = gadm("dataset/gadm41_MNG_0.json")
    vnm = gadm("dataset/gadm41_VNM_1.json", [
        "HàNội", "HảiPhòng", "QuảngNinh", "LạngSơn", "CaoBằng", "TháiNguyên",
        "TuyênQuang", "YênBái", "LàoCai", "LaiChâu", "ĐiệnBiên", "SơnLa",
        "HoàBình", "BắcNinh", "BắcGiang", "HảiDương", "HưngYên", "HàNam",
        "NamĐịnh", "TháiBình", "NinhBình", "ThanhHóa", "NghệAn", "HàTĩnh"])
    prk_py = gadm("dataset/gadm41_PRK_1.json", [
        "P'yŏngyang", "P'yŏngan-namdo", "P'yŏngan-bukto",
        "Hwanghae-bukto", "Hwanghae-namdo"])
    prk_ll = gadm("dataset/gadm41_PRK_1.json", [
        "P'yŏngyang", "P'yŏngan-namdo", "Hwanghae-bukto", "Hwanghae-namdo",
        "Kangwŏn-do"])
    kgz_chuy = gadm("dataset/gadm41_KGZ_1.json", ["Chüy"])
    mng_e4 = gadm("dataset/gadm41_MNG_1.json",
                  ["Dornod", "Hentiy", "Sühbaatar", "Dornogovi"])
    return dict(mng0=mng0, vnm=vnm, prk_py=prk_py, prk_ll=prk_ll,
                kgz_chuy=kgz_chuy, mng_e4=mng_e4)

def lon_cut(geom, lo, hi):
    return clean(geom.intersection(box(lo, 40.0, hi, 53.5)))

def xj_counties(names):
    return counties_union([(n, "65") for n in names])

# ------------------------------------------------------------------ PolyStore
class PolyStore:
    """Slice-parse state_polygons.json: parse only touched entries,
    splice replacements back into the raw text (never full-load)."""

    def __init__(self):
        with open(POLY, encoding="utf-8") as f:
            self.text = f.read()
        self.cache = {}
        self.dirty = {}   # key -> entry dict
        self.appended = []
        self._gcache = {}
        m = re.search(r'"total":\s*(\d+)', self.text)
        self.total = int(m.group(1))

    def _span(self, name, start, end):
        pat = re.compile(r'\{"name": "' + re.escape(name) +
                         r'", "start": (-?\d+), "end": (-?\d+)')
        for m in pat.finditer(self.text):
            if int(m.group(1)) == start and int(m.group(2)) == end:
                s = m.start()
                # string-aware brace match
                depth, i, instr, esc = 0, s, False, False
                while i < len(self.text):
                    ch = self.text[i]
                    if instr:
                        if esc:
                            esc = False
                        elif ch == "\\":
                            esc = True
                        elif ch == '"':
                            instr = False
                    else:
                        if ch == '"':
                            instr = True
                        elif ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            if depth == 0:
                                return s, i + 1
                    i += 1
                raise ValueError("brace match failed for %s" % name)
        raise KeyError("polygon entry not found: %s %s %s" % (name, start, end))

    def get(self, name, start, end):
        key = (name, start, end)
        if key not in self.cache:
            s, e = self._span(name, start, end)
            self.cache[key] = (s, e, json.loads(self.text[s:e]))
        return self.cache[key][2]

    def mark(self, name, start, end):
        self.dirty[(name, start, end)] = self.get(name, start, end)

    def add(self, entry):
        key = (entry["name"], entry["start"], entry["end"])
        assert key not in self.cache and key not in self.dirty, "dup %s" % (key,)
        self.appended.append(entry)

    def geom(self, name, start, end, year=None):
        e = self.get(name, start, end)
        g = shape(e["geometry"]) if e.get("geometry") else None
        if year is not None:
            for c in e.get("changes", []):
                if c["year"] == year:
                    g = shape(c["geometry"])
        return make_valid(g)

    def version_geom(self, name, start, end, year):
        """Governing geometry at `year` (base or latest change <= year)."""
        ck = (name, start, end, year)
        if ck in self._gcache:
            return self._gcache[ck]
        e = self.get(name, start, end)
        g = shape(e["geometry"]) if e.get("geometry") else None
        for c in sorted(e.get("changes", []), key=lambda c: c["year"]):
            if c["year"] <= year:
                g = shape(c["geometry"])
        g = make_valid(g)
        self._gcache[ck] = g
        return g

    def set_version(self, name, start, end, year, geom, note=None, fast=True):
        """Replace base (year None) or a change snapshot with `geom`.
        fast=True: skip make_valid when the result is already valid
        (union of disjoint/adjacent valid inputs); fall back to clean()."""
        e = self.get(name, start, end)
        g = geom if (fast and geom.geom_type in ("Polygon", "MultiPolygon")
                     and geom.is_valid and not geom.is_empty) else clean(geom)
        if year is None:
            e["geometry"] = mapping(g)
        else:
            for c in e.get("changes", []):
                if c["year"] == year:
                    c["geometry"] = mapping(g)
                    break
            else:
                e.setdefault("changes", []).append(
                    {"year": year, "geometry": mapping(g)})
                e["changes"].sort(key=lambda c: c["year"])
        if note:
            e["note"] = (e.get("note") or "") + note
        self.mark(name, start, end)
        for ck in [k for k in self._gcache if k[:3] == (name, start, end)]:
            del self._gcache[ck]
        return g

    def union_version(self, name, start, end, year, add, note=None):
        g = self.version_geom(name, start, end, year) if year is not None \
            else shape(self.get(name, start, end)["geometry"])
        new = clean(unary_union([make_valid(g), make_valid(add)]))
        return self.set_version(name, start, end, year, new, note)

    def diff_version(self, name, start, end, year, sub, note=None):
        g = self.version_geom(name, start, end, year) if year is not None \
            else shape(self.get(name, start, end)["geometry"])
        new = clean(make_valid(g).difference(make_valid(sub)))
        return self.set_version(name, start, end, year, new, note)

    def save(self):
        text = self.text
        reps = []
        for key, e in self.dirty.items():
            s, en, _ = self.cache[key]
            reps.append((s, en, json.dumps(e, ensure_ascii=False)))
        for s, en, t in sorted(reps, reverse=True):
            text = text[:s] + t + text[en:]
        if self.appended:
            new_total = self.total + len(self.appended)
            text = re.sub(r'"total":\s*\d+', '"total": %d' % new_total,
                          text, count=1)
            ins = text.rfind("]")
            add = ", " + ", ".join(json.dumps(e, ensure_ascii=False)
                                   for e in self.appended)
            text = text[:ins] + add + text[ins:]
        with open(POLY, "w", encoding="utf-8") as f:
            f.write(text)
        print("polygons saved: %d edited, %d appended, total %d -> %d"
              % (len(self.dirty), len(self.appended), self.total,
                 self.total + len(self.appended)))


# ------------------------------------------------------------------ merged / all_states / territory_map
def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def save_json(p, obj, indent):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.write("\n")

def add_changes_used(merged, name, start, end, years):
    for s in merged["states"]:
        if s["name"] == name and s["start"] == start and s["end"] == end:
            for u in s["polygons"]["use"]:
                u["changes_used"] = sorted(set(u.get("changes_used", [])) | set(years))
            s.setdefault("notes", []).append(
                TAG + "changes_used 增 %s。" % (sorted(years),))
            return
    raise KeyError("merged entry not found: %s" % name)

def append_note_merged(merged, name, start, end, note):
    for s in merged["states"]:
        if s["name"] == name and s["start"] == start and s["end"] == end:
            s.setdefault("notes", []).append(TAG + note)
            return
    raise KeyError("merged entry not found: %s" % name)

def new_merged_entry(spec):
    return {
        "merged_key": spec["name"], "name": spec["name"],
        "start": spec["start"], "end": spec["end"],
        "intervals": [[spec["start"], spec["end"]]],
        "kind": "map-only", "in_video_range": True,
        "founder": spec["founder"], "capital": spec["capital"],
        "territory": spec["territory"],
        "territory_provinces": spec["territory_provinces"],
        "region": spec["region"],
        "sources": [{"name": spec["name"], "start": spec["start"],
                     "end": spec["end"], "period_file": None}],
        "notes": [spec["notes"]], "ruling": None,
        "territory_map": {
            "coverage": "full",
            "coverage_note": "单一条目，territory_map 单行覆盖全部年份。",
            "source_rows": [{
                "name": spec["name"], "start": spec["start"],
                "source_entry_end": spec["end"], "kind": spec["tm_kind"],
                "units": spec["tm_units"], "note": spec["notes"]}]},
        "polygons": {
            "combine": "single entry: base + changes as-is.",
            "use": [{
                "source_key": [spec["name"], spec["start"], spec["end"]],
                "applies_to": [spec["start"], spec["end"]],
                "role": "base + changes as-is",
                "changes_used": sorted(spec.get("changes_used", [])),
                "changes_ignored": []}],
            "notes": []},
    }

def add_new_entries(merged, allst, tm, specs):
    """specs: list of dicts (see new_merged_entry + tm fields + colour)."""
    names = {s["name"] for s in merged["states"]}
    for spec in specs:
        assert spec["name"] not in names, "dup merged name %s" % spec["name"]
        names.add(spec["name"])
    for spec in specs:
        e = new_merged_entry(spec)
        # insert in start order (merged is start-sorted)
        starts = [s["start"] for s in merged["states"]]
        i = next((k for k, v in enumerate(starts) if v > spec["start"]),
                 len(starts))
        merged["states"].insert(i, e)
        allst["states"].append({
            "name": spec["name"], "start": spec["start"], "end": spec["end"],
            "founder": spec["founder"], "capital": spec["capital"],
            "territory": spec["territory"],
            "territory_provinces": spec["territory_provinces"],
            "region": spec["region"], "notes": spec["notes"]})
        tm["states"].append({
            "name": spec["name"], "start": spec["start"],
            "kind": spec["tm_kind"], "units": spec["tm_units"],
            "note": spec["notes"]})
        print("ADD merged/all_states/tm: %s %d-%d" %
              (spec["name"], spec["start"], spec["end"]))
    n = len(specs)
    merged["counts"]["total"] += n
    merged["counts"]["in_video_range_-2600_1912"] += n
    merged["counts"]["map_only_in_range"] += n
    allst["total"] += n
    tm["total"] += n

def save_small_files(merged, allst, tm):
    save_json(MERGED, merged, 1)
    save_json(ALLST, allst, 1)
    with open(TMAP, "w", encoding="utf-8") as f:
        json.dump(tm, f, ensure_ascii=False)
        f.write("\n")
    print("merged/all_states/territory_map saved; merged total now %d"
          % merged["counts"]["total"])


# ------------------------------------------------------------------ stage 1: Mongolia
def stage_mongolia():
    ps = PolyStore()
    G = load_gadm_all()
    mng = G["mng0"]
    # --- 1.2 元/大蒙古国: base + 每一个 change 版并入 MNG ---
    for (nm, s, e, vers) in [
            ("大蒙古国", 1206, 1271, [None, 1218, 1227, 1234, 1235, 1253]),
            ("元", 1271, 1368, [None, 1276, 1279])]:
        for v in vers:
            old = ps.version_geom(nm, s, e, v) if v is not None else \
                shape(ps.get(nm, s, e)["geometry"])
            new = ps.set_version(nm, s, e, v, unary_union([old, mng]),
                                 TAG + "并入蒙古国全境。")
            print("  %s %s: %.2f -> %.2f" % (nm, v, old.area, new.area))
    # --- 2.1 草原政权批 ---
    # 匈奴: base 先剔新疆省, 再并 MNG (顺序保证 MNG 不被新疆省切掉)
    xj_prov = province_geom("新疆维吾尔自治区")
    for (nm, s, e, vers) in [
            ("匈奴", -209, 48, [None, 23, 25, 34, 36]),
            ("北匈奴", 48, 91, [None]),
            ("柔然", 402, 555, [None, 552]),
            ("突厥", 552, 583, [None]),
            ("东突厥", 552, 630, [None, 581]),
            ("薛延陀", 628, 646, [None]),
            ("后突厥", 682, 745, [None, 691]),
            ("回鹘汗国", 744, 840, [None])]:
        for v in vers:
            old = ps.version_geom(nm, s, e, v) if v is not None else \
                shape(ps.get(nm, s, e)["geometry"])
            g = old
            if nm == "匈奴" and v is None:
                g = make_valid(g.difference(xj_prov))
                print("  匈奴 base 剔新疆省: %.2f -> %.2f" % (old.area, g.area))
            new = ps.set_version(nm, s, e, v, unary_union([g, mng]),
                                 TAG + "并入蒙古国全境。")
            print("  %s %s: %.2f -> %.2f" % (nm, v, old.area, new.area))
    # --- 3. 新建 6 条目: 几何 ---
    liao926 = ps.version_geom("辽", 916, 1125, 926)
    liao1038 = ps.version_geom("辽", 916, 1125, 1038)
    jin1141 = ps.version_geom("金", 1115, 1234, 1141)
    vala = lon_cut(mng, 87.0, 100.0)                    # 瓦剌 67.35
    tat_base = lon_cut(mng, 100.0, 120.0)               # 鞑靼 base 117.47
    tat_1510 = lon_cut(mng, 112.0, 120.0)               # 鞑靼 1510 版 24.32
    khalk_base = lon_cut(mng, 100.0, 112.0)             # 喀尔喀 base 93.16
    khalk_1635 = lon_cut(mng, 100.0, 120.0)             # 喀尔喀 1635 版 117.47
    # 黠戛斯/蒙古各部: 剔除辽/金与 MNG 的交集 (0.28 平方度级, 免得靠绘制顺序压盖)
    xiajiesi = clean(mng.difference(liao926.intersection(mng)))
    menggebu = clean(mng.difference(liao1038.intersection(mng))
                     .difference(jin1141.intersection(mng)))
    print("  黠戛斯 MNG-辽926交集剔除: %.2f; 蒙古各部剔除辽1038/金1141: %.2f"
          % (liao926.intersection(mng).area,
             liao1038.intersection(mng).area + jin1141.intersection(mng).area))
    new_polys = [
        {"name": "黠戛斯", "start": 840, "end": 924, "kind": "provinces",
         "geometry": mapping(clean(xiajiesi)), "changes": [],
         "note": TAG + "新建 map-only: GADM 蒙古国全境 (名义统治口径); "
                       "剔辽 926 版与 MNG 交集。"},
        {"name": "蒙古各部", "start": 924, "end": 1206, "kind": "provinces",
         "geometry": mapping(clean(menggebu)), "changes": [],
         "note": TAG + "新建 map-only: GADM 蒙古国全境 (集合标注条目); "
                       "剔辽 1038 / 金 1141 版与 MNG 交集。"},
        {"name": "鲜卑", "start": 91, "end": 402, "kind": "provinces",
         "geometry": mapping(clean(mng)), "changes": [],
         "note": TAG + "新建 map-only: GADM 蒙古国全境。"},
        {"name": "瓦剌", "start": 1402, "end": 1691, "kind": "provinces",
         "geometry": mapping(clean(vala)), "changes": [],
         "note": TAG + "新建 map-only: MNG ∩ lon<100°E (杭爱山以西)。"},
        {"name": "鞑靼", "start": 1402, "end": 1635, "kind": "provinces",
         "geometry": mapping(clean(tat_base)),
         "changes": [{"year": 1510, "geometry": mapping(clean(tat_1510))}],
         "note": TAG + "新建 map-only: base MNG ∩ lon≥100°E; "
                       "1510 变化缩为 MNG ∩ lon≥112°E (达延汗分封喀尔喀, 约数)。"},
        {"name": "喀尔喀", "start": 1510, "end": 1691, "kind": "provinces",
         "geometry": mapping(clean(khalk_base)),
         "changes": [{"year": 1635, "geometry": mapping(clean(khalk_1635))}],
         "note": TAG + "新建 map-only: base MNG ∩ 100–112°E; "
                       "1635 变化扩为 MNG ∩ lon≥100°E (并入鞑靼故地)。"},
    ]
    for e in new_polys:
        ps.add(e)
        print("  ADD polygons %s area %.2f" % (e["name"], shape(e["geometry"]).area))
    ps.save()
    # --- merged / all_states / territory_map ---
    merged, allst, tm = load_json(MERGED), load_json(ALLST), load_json(TMAP)
    specs = [
        {"name": "黠戛斯", "start": 840, "end": 924, "founder": "裴罗·骨咄禄·亚尔（英武诚明可汗）",
         "capital": "窝鲁朵八里（840–924；925 年迁回图瓦）",
         "territory": "叶尼塞河上游（今俄罗斯图瓦、哈卡斯一带）为核心，840 年灭回鹘后名义统治蒙古高原",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"],
         "notes": "2026-12-03 用户定新建 map-only。840 年灭回鹘建汗国，924 年阿尔泰山周围诸部归附契丹、黠戛斯退回叶尼塞河祖地（922/924/925 三说，取 924）。疆域按本片游牧政权名义疆域口径画蒙古国全境。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "蒙古各部", "start": 924, "end": 1206, "founder": "蒙古高原诸部（塔塔尔、蔑儿乞、克烈、乃蛮、蒙古等）",
         "capital": "无",
         "territory": "蒙古高原诸部林立期，无统一政权",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"],
         "notes": "2026-12-03 用户定新建 map-only。集合标注条目（非一政权），填 924–1206 空白用；1206 年铁木真统一漠北诸部建大蒙古国，本条目终。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "鲜卑", "start": 91, "end": 402, "founder": "檀石槐（156–181 年联盟鼎盛；91 年为鲜卑据漠北之始）",
         "capital": "弹汗山（约当今河北张北一带，檀石槐庭）",
         "territory": "蒙古高原（漠北）；内蒙古东部慕容、拓跋诸部另有条目",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"],
         "notes": "2026-12-03 用户定新建 map-only。91 年北匈奴西迁、鲜卑据匈奴故地；402 年柔然社崘自立为丘豆伐可汗，鲜卑漠北主导终结。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "瓦剌", "start": 1402, "end": 1691, "founder": "马哈木（1402 年后瓦剌首领；也先 1449 年土木堡之变）",
         "capital": "无固定（游牧于杭爱山以西、天山以北）",
         "territory": "蒙古高原西部，杭爱山以西，阿尔泰山—科布多一带",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"],
         "notes": "2026-12-03 用户定新建 map-only。又称卫拉特/厄鲁特，明称瓦剌。疆域 MNG ∩ lon<100°E。终年取 1691（多伦会盟喀尔喀归附清，清 1691 变化已含 MNG 全境；卫拉特/准噶尔在西部史实延续至 1755 年，按本片口径终 1691）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "鞑靼", "start": 1402, "end": 1635, "founder": "鬼力赤（1402 年去大元国号）",
         "capital": "无固定（蒙古大汗本部，游牧于大漠南北）",
         "territory": "漠南漠北东部，蒙古大汗本部；1510 年后为漠东克鲁伦河—呼伦贝尔一带（察哈尔牧地）",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"], "changes_used": [1510],
         "notes": "2026-12-03 用户定新建 map-only。蒙古本部/东蒙古，自称“四十万蒙古”，明称鞑靼。1510 变化为约数（达延汗分封喀尔喀万户，16 世纪初）。1635 年额哲降后金，大蒙古国正式灭亡。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "喀尔喀", "start": 1510, "end": 1691, "founder": "格埒森扎（达延汗幼子，喀尔喀万户右翼）",
         "capital": "无固定（土谢图汗部在杭爱—鄂尔浑河—土拉河，车臣汗部在克鲁伦河—肯特山，札萨克图汗部在杭爱山西麓）",
         "territory": "漠北，杭爱山—鄂尔浑河—土拉河—肯特山—克鲁伦河—呼伦贝尔",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"], "changes_used": [1635],
         "notes": "2026-12-03 用户定新建 map-only。漠北蒙古，以喀尔喀河得名。1635 变化并入鞑靼故地东部；1691 年多伦会盟归附清。只地图标注，不进时间轴、不介绍、无君主表。"},
    ]
    add_new_entries(merged, allst, tm, specs)
    append_note_merged(merged, "匈奴", -209, 48,
                       "匈奴 base 剔新疆省（消 -59～9 年匈奴+西汉双重覆盖）；base+23/25/34/36 版并入蒙古国全境。")
    append_note_merged(merged, "大蒙古国", 1206, 1271, "base+1218/1227/1234/1235/1253 版并入蒙古国全境（北界只到 MNG 轮廓 52.15°N，贝加尔湖、鄂霍次克海不画）。")
    append_note_merged(merged, "元", 1271, 1368, "base+1276/1279 版并入蒙古国全境（北界只到 MNG 轮廓 52.15°N）。")
    save_small_files(merged, allst, tm)


# ------------------------------------------------------------------ stage 2: Tibet
def stage_tibet():
    ps = PolyStore()
    tar = province_geom("西藏自治区")
    qh = province_geom("青海省")
    # --- S1 吐蕃: 6 个变化几何各并入西藏其余部分 (基底不动) ---
    for v in [663, 670, 692, 763, 790, 840]:
        old = ps.version_geom("吐蕃", 618, 842, v)
        new = ps.set_version("吐蕃", 618, 842, v, unary_union([old, tar]),
                             TAG + "并入西藏自治区全境 (S1)。")
        print("  吐蕃 %d: %.2f -> %.2f (TAR 覆盖 %.1f%%)" %
              (v, old.area, new.area,
               100 * new.intersection(tar).area / tar.area))
    # --- S2/S3/S4 新建几何 ---
    new_polys = [
        {"name": "萨迦政权", "start": 1247, "end": 1354, "kind": "provinces",
         "geometry": mapping(clean(tar)), "changes": [],
         "note": TAG + "新建 map-only: 西藏自治区省轮廓全境。1247 凉州会盟，1354 帕竹兴起。"},
        {"name": "帕竹政权", "start": 1354, "end": 1618, "kind": "provinces",
         "geometry": mapping(clean(tar)), "changes": [],
         "note": TAG + "新建 map-only: 西藏自治区省轮廓全境。绛曲坚赞建政，1618 藏巴汗灭帕竹。"},
        {"name": "藏巴汗", "start": 1618, "end": 1642, "kind": "provinces",
         "geometry": mapping(clean(tar)), "changes": [],
         "note": TAG + "新建 map-only: 西藏自治区省轮廓全境。彭措南杰 1618 平定前藏，1642 被固始汗灭。"},
        {"name": "和硕特汗国", "start": 1642, "end": 1717, "kind": "provinces",
         "geometry": mapping(clean(unary_union([tar, qh]))), "changes": [],
         "note": TAG + "新建 map-only: 西藏自治区 + 青海省轮廓全境 (不含四川甘孜/康定)。"},
    ]
    for e in new_polys:
        ps.add(e)
        print("  ADD polygons %s area %.2f" % (e["name"], shape(e["geometry"]).area))
    ps.save()
    merged, allst, tm = load_json(MERGED), load_json(ALLST), load_json(TMAP)
    specs = [
        {"name": "萨迦政权", "start": 1247, "end": 1354, "founder": "萨迦班智达·贡嘎坚赞（1247 年凉州会盟）",
         "capital": "萨迦寺（今西藏日喀则市萨迦县）",
         "territory": "西藏自治区全境（卫藏、康区昌都、阿里；十三万户辖区）",
         "territory_provinces": ["西藏自治区"], "region": "西南", "tm_kind": "provinces",
         "tm_units": ["西藏自治区"],
         "notes": "2026-12-03 用户定新建 map-only。蒙元体系下的西藏地方政权；讫年 1354（官方叙述）与 1358（维基年表）两说，取 1354，与帕竹起年衔接。青海玉树/果洛不纳入（元代属朵甘宣慰司系统）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "帕竹政权", "start": 1354, "end": 1618, "founder": "绛曲坚赞（1302–1364）",
         "capital": "乃东（今西藏山南市乃东区泽当镇）",
         "territory": "西藏自治区全境",
         "territory_provinces": ["西藏自治区"], "region": "西南", "tm_kind": "provinces",
         "tm_units": ["西藏自治区"],
         "notes": "2026-12-03 用户定新建 map-only。1354/1358–1618 年西藏名义政权（与萨迦讫年同值）；仁蚌巴、藏巴汗后藏并立期按年表简化为帕竹全境。明几何不动（册封羁縻非直辖）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "藏巴汗", "start": 1618, "end": 1642, "founder": "彭措南杰（1618 年平定前藏、取代帕竹）",
         "capital": "日喀则（三竹节）",
         "territory": "西藏自治区全境",
         "territory_provinces": ["西藏自治区"], "region": "西南", "tm_kind": "provinces",
         "tm_units": ["西藏自治区"],
         "notes": "2026-12-03 用户定新建 map-only。1618 年灭帕竹统一全藏，1642 年被固始汗灭，与和硕特汗国首尾相接。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "和硕特汗国", "start": 1642, "end": 1717, "founder": "固始汗（图鲁拜琥，卫拉特蒙古和硕特部首领）",
         "capital": "拉萨（长子达延汗驻守拉萨）",
         "territory": "西藏自治区全境 + 青海省全境",
         "territory_provinces": ["西藏自治区", "青海省"], "region": "西南", "tm_kind": "provinces",
         "tm_units": ["西藏自治区", "青海省"],
         "notes": "2026-12-03 用户定新建 map-only（推翻 2026-12-01 scope 决定不进）。1642 年固始汗入藏灭藏巴汗，1717 年准噶尔攻入拉萨杀拉藏汗、汗国亡。不含四川甘孜/康定。只地图标注，不进时间轴、不介绍、无君主表。"},
    ]
    add_new_entries(merged, allst, tm, specs)
    append_note_merged(merged, "吐蕃", 618, 842,
                       "663/670/692/763/790/840 六个变化几何并入西藏自治区全境（基底 618–663 雅隆河谷 10.03 平方度不动）；南诏 860 补丁未动。")
    save_small_files(merged, allst, tm)


# ------------------------------------------------------------------ shared county lists (Xinjiang)
KASHI12 = ["喀什市", "疏附县", "疏勒县", "英吉沙县", "泽普县", "莎车县", "叶城县",
           "麦盖提县", "岳普湖县", "伽师县", "巴楚县", "塔什库尔干塔吉克自治县"]
YILI11 = ["伊宁市", "奎屯市", "霍尔果斯市", "伊宁县", "察布查尔锡伯自治县",
          "霍城县", "巩留县", "新源县", "昭苏县", "特克斯县", "尼勒克县"]
KEZHOU4 = ["阿图什市", "阿克陶县", "阿合奇县", "乌恰县"]
AKESU9 = ["阿克苏市", "库车市", "温宿县", "沙雅县", "新和县", "拜城县",
          "乌什县", "阿瓦提县", "柯坪县"]
HETIAN8 = ["和田市", "和田县", "墨玉县", "皮山县", "洛浦县", "策勒县",
           "于田县", "民丰县"]
BAYINGUOLENG9 = ["库尔勒市", "轮台县", "尉犁县", "焉耆回族自治县", "和静县",
                 "和硕县", "博湖县", "若羌县", "且末县"]
HAMI3 = ["伊州区", "巴里坤哈萨克自治县", "伊吾县"]
TULUFAN3 = ["高昌区", "鄯善县", "托克逊县"]
YEERQIANG45 = KASHI12 + KEZHOU4 + AKESU9 + HETIAN8 + BAYINGUOLENG9 + HAMI3
ZHUNGAER48 = YILI11 + ["塔城市", "乌苏市", "额敏县", "沙湾市", "托里县",
                        "裕民县", "和布克赛尔蒙古自治县"] + \
    ["阿勒泰市", "布尔津县", "富蕴县", "福海县", "哈巴河县", "青河县", "吉木乃县"] + \
    ["天山区", "沙依巴克区", "新市区", "水磨沟区", "头屯河区", "达坂城区",
     "米东区", "乌鲁木齐县"] + \
    ["昌吉市", "阜康市", "呼图壁县", "玛纳斯县", "奇台县", "吉木萨尔县",
     "木垒哈萨克自治县"] + \
    ["博乐市", "阿拉山口市", "精河县", "温泉县"] + \
    ["独山子区", "克拉玛依区", "白碱滩区", "乌尔禾区"]
G6_36 = ["天山区", "沙依巴克区", "新市区", "水磨沟区", "头屯河区", "达坂城区",
         "乌鲁木齐县", "库尔勒市", "和静县", "和硕县", "博湖县", "沙雅县",
         "新和县", "阿瓦提县", "柯坪县", "阿图什市", "阿克陶县", "阿合奇县",
         "乌恰县", "泽普县", "叶城县", "麦盖提县", "岳普湖县", "伽师县",
         "巴楚县", "塔什库尔干塔吉克自治县", "昭苏县", "福海县", "哈巴河县",
         "和布克赛尔蒙古自治县", "博乐市", "阿拉山口市", "精河县", "温泉县",
         "奎屯市", "霍尔果斯市"]
G6B_30 = ["天山区", "沙依巴克区", "新市区", "水磨沟区", "头屯河区", "达坂城区",
          "乌鲁木齐县", "库尔勒市", "和静县", "和硕县", "博湖县", "沙雅县",
          "新和县", "阿瓦提县", "柯坪县", "阿图什市", "阿克陶县", "阿合奇县",
          "乌恰县", "泽普县", "叶城县", "麦盖提县", "岳普湖县", "伽师县",
          "巴楚县", "塔什库尔干塔吉克自治县", "博乐市", "阿拉山口市",
          "精河县", "温泉县"]
G9_12 = ["库尔勒市", "和静县", "和硕县", "博湖县", "天山区", "沙依巴克区",
         "新市区", "水磨沟区", "头屯河区", "达坂城区", "乌鲁木齐县", "乌苏市"]
G10_18 = ["疏勒县", "温宿县", "沙雅县", "新和县", "阿图什市", "阿克陶县",
          "阿合奇县", "乌恰县", "乌苏市", "昭苏县", "天山区", "沙依巴克区",
          "新市区", "水磨沟区", "头屯河区", "达坂城区", "乌鲁木齐县", "尼勒克县"]
G5_53 = ["轮台县", "尉犁县", "焉耆回族自治县", "和静县", "库尔勒市", "博乐市",
         "阿拉山口市", "精河县", "温泉县", "天山区", "沙依巴克区", "新市区",
         "水磨沟区", "头屯河区", "达坂城区", "乌鲁木齐县", "米东区", "昌吉市",
         "阜康市", "呼图壁县", "玛纳斯县", "奇台县", "吉木萨尔县",
         "木垒哈萨克自治县", "阿勒泰市", "布尔津县", "富蕴县", "福海县",
         "哈巴河县", "青河县", "吉木乃县", "沙雅县", "新和县", "拜城县",
         "乌什县", "阿瓦提县", "柯坪县", "泽普县", "叶城县", "麦盖提县",
         "岳普湖县", "伽师县", "巴楚县", "昭苏县", "奎屯市", "霍尔果斯市",
         "伊州区", "巴里坤哈萨克自治县", "伊吾县", "阿图什市", "阿克陶县",
         "阿合奇县", "乌恰县"]
AKESU6 = ["阿克苏市", "温宿县", "沙雅县", "新和县", "拜城县", "乌什县"]
YILI_W3 = ["昭苏县", "奎屯市", "霍尔果斯市"]
YILI8 = ["伊宁市", "伊宁县", "察布查尔锡伯自治县", "霍城县", "巩留县",
         "新源县", "特克斯县", "尼勒克县"]


# ------------------------------------------------------------------ stage 3: Xinjiang
def stage_xinjiang():
    ps = PolyStore()
    xj_prov = province_geom("新疆维吾尔自治区")
    # --- G2 东汉: 107 罢都护 (新疆归 0), 123 复长史府 (恢复 91 版) ---
    g91 = ps.version_geom("东汉", 25, 220, 91)
    g107 = clean(g91.difference(xj_prov))
    ps.set_version("东汉", 25, 220, 107, g107,
                   TAG + "107 年罢西域都护, 新疆归 0 (仅于阗 9 县留, 独立条目)。")
    ps.set_version("东汉", 25, 220, 123, g91,
                   TAG + "123 年班勇收复, 改置西域长史府 (非都护), 恢复 91 版。")
    print("  东汉 107: %.2f; 123: %.2f (91 版 %.2f)" % (g107.area, g91.area, g91.area))
    # --- G5 西突厥 base 并入 53 县 ---
    g5 = xj_counties(G5_53)
    old = shape(ps.get("西突厥", 583, 657)["geometry"])
    new = ps.union_version("西突厥", 583, 657, None, g5, TAG + "G5 并入 53 县。")
    print("  西突厥 base: %.2f -> %.2f" % (old.area, new.area))
    # --- G6 唐 657/692/748 并入 36 县 ---
    g6 = xj_counties(G6_36)
    for v in [657, 692, 748]:
        old = ps.version_geom("唐朝", 618, 907, v)
        new = ps.set_version("唐朝", 618, 907, v, unary_union([old, g6]),
                             TAG + "G6 并入 36 县。")
        print("  唐 %d: %.2f -> %.2f" % (v, old.area, new.area))
    # --- G6b 吐蕃 790/840 并入 30 县 (840 为快照一致性扩展, 否则 840 打回原形) ---
    g6b = xj_counties(G6B_30)
    for v in [790, 840]:
        old = ps.version_geom("吐蕃", 618, 842, v)
        new = ps.set_version("吐蕃", 618, 842, v, unary_union([old, g6b]),
                             TAG + "G6b 并入 30 县。")
        print("  吐蕃 %d: %.2f -> %.2f" % (v, old.area, new.area))
    # --- G7 唐 763/783/784 保留新疆; 新建 790 变化 (新疆归 0) ---
    xj748 = ps.version_geom("唐朝", 618, 907, 748).intersection(xj_prov)
    for v in [763, 783, 784]:
        old = ps.version_geom("唐朝", 618, 907, v)
        new = ps.set_version("唐朝", 618, 907, v, unary_union([old, xj748]),
                             TAG + "G7: 763 年吐蕃陷的是河西/陇右, 安西四镇坚守至 790, "
                                   "本版保留新疆 (748 版新疆部分)。")
        print("  唐 %d: %.2f -> %.2f" % (v, old.area, new.area))
    g784 = ps.version_geom("唐朝", 618, 907, 784)
    g790 = clean(g784.difference(xj_prov))
    ps.set_version("唐朝", 618, 907, 790, g790,
                   TAG + "G7: 790 年吐蕃陷安西四镇/北庭, 新疆归 0 (与吐蕃 790 变化对齐)。")
    print("  唐 790 新建: %.2f" % g790.area)
    # --- G8 喀喇汗国 ---
    ps.union_version("喀喇汗国", 840, 1212, None, xj_counties(AKESU6 + YILI_W3),
                     TAG + "G8: base 并入阿克苏 6 县 + 伊犁西 3 县。")
    ps.union_version("喀喇汗国", 840, 1212, 1006, xj_counties(YILI8 + ["且末县"] + YILI_W3),
                     TAG + "G8+G11: 1006 变化并入伊犁 8 县 + 且末县 + 伊犁西 3 县。")
    ps.union_version("喀喇汗国", 840, 1212, 1134, xj_counties(YILI8 + ["且末县"] + YILI_W3),
                     TAG + "G8+G11 快照一致性扩展: 1134 变化并入伊犁 8 县 + 且末县 + 伊犁西 3 县, "
                           "否则 1006 版的补画在 1134 年打回原形。")
    print("  喀喇汗国 base/1006/1134 已补")
    # --- G9 高昌回鹘 base + 全部 5 个变化版并入 12 县 (快照一致性扩展) ---
    g9 = xj_counties(G9_12)
    for v in [None, 1006, 1038, 1134, 1218, 1227]:
        old = ps.version_geom("高昌回鹘", 866, 1275, v) if v is not None else \
            shape(ps.get("高昌回鹘", 866, 1275)["geometry"])
        new = ps.set_version("高昌回鹘", 866, 1275, v, unary_union([old, g9]),
                             TAG + "G9 并入 12 县 (库尔勒 4 + 乌鲁木齐 7 + 乌苏 1)。")
        print("  高昌回鹘 %s: %.2f -> %.2f" % (v, old.area, new.area))
    # --- G10 西辽 1134 + 大蒙古国 1218 (继承) 并入 18 县 + 奎屯/霍尔果斯 (扩展) ---
    g10 = xj_counties(G10_18 + ["奎屯市", "霍尔果斯市"])
    for (nm, s, e, v) in [("西辽", 1124, 1218, 1134), ("大蒙古国", 1206, 1271, 1218)]:
        old = ps.version_geom(nm, s, e, v)
        new = ps.set_version(nm, s, e, v, unary_union([old, g10]),
                             TAG + "G10 并入 18 县 (+奎屯/霍尔果斯 2 县, 消 1212–1234 尾段裸地)。")
        print("  %s %d: %.2f -> %.2f" % (nm, v, old.area, new.area))
    # --- G11 于阗国 base 并入且末县 ---
    ps.union_version("于阗国", -232, 1006, None, xj_counties(["且末县"]),
                     TAG + "G11 并入且末县。")
    # --- G12 隋新建 608 变化 (6 县) ---
    g589 = ps.version_geom("隋朝", 581, 618, 589)
    g608 = clean(unary_union([g589, xj_counties(
        ["伊州区", "巴里坤哈萨克自治县", "伊吾县", "鄯善县", "若羌县", "且末县"])]))
    ps.set_version("隋朝", 581, 618, 608, g608,
                   TAG + "G12: 608 年置伊吾/鄯善/且末三郡, 6 县。")
    print("  隋 608 新建: %.2f (589 版 %.2f)" % (g608.area, g589.area))
    # --- G16 阿勒泰统一 ---
    ps.union_version("柔然", 402, 555, None,
                     xj_counties(["哈巴河县", "吉木乃县", "福海县"]),
                     TAG + "G16 阿勒泰 7 县统一。")
    ps.union_version("突厥", 552, 583, None, xj_counties(["福海县"]),
                     TAG + "G16 阿勒泰 7 县统一。")
    ps.union_version("回鹘汗国", 744, 840, None,
                     xj_counties(["福海县", "哈巴河县"]),
                     TAG + "G16 阿勒泰 7 县统一。")
    print("  阿勒泰 G16 已补")
    # --- 新建条目几何: 察合台/东察合台/叶尔羌/准噶尔/哈密卫/西域都护(高昌) ---
    chag = xj_counties(KASHI12 + YILI11)
    echag = xj_counties(KASHI12 + YILI11 + TULUFAN3)
    ye_base = xj_counties(YEERQIANG45)
    ye_1570 = clean(unary_union([ye_base, xj_counties(TULUFAN3)]))
    zhun_base = xj_counties(ZHUNGAER48)
    zhun_1680 = xj_counties(ZHUNGAER48 + YEERQIANG45 + TULUFAN3)
    new_polys = [
        {"name": "察合台汗国", "start": 1227, "end": 1347, "kind": "counties",
         "geometry": mapping(clean(chag)), "changes": [],
         "note": TAG + "新建 map-only: 境内 23 县 (喀什 12 + 伊犁 11), 即大蒙古国 1234 版 / 元 1279 版 OUT 的 23 县; 境外不画。"},
        {"name": "东察合台汗国", "start": 1347, "end": 1570, "kind": "counties",
         "geometry": mapping(clean(echag)), "changes": [],
         "note": TAG + "新建 map-only: 26 县 (察合台 23 + 吐鲁番 3); 直系汗统至 1570, 吐鲁番汗国 1514–1570 阶段并入本条。"},
        {"name": "叶尔羌汗国", "start": 1514, "end": 1680, "kind": "counties",
         "geometry": mapping(clean(ye_base)),
         "changes": [{"year": 1570, "geometry": mapping(clean(ye_1570))}],
         "note": TAG + "新建 map-only: base 45 县; 1570 变化加吐鲁番 3 县 (吞并吐鲁番汗国); 1680 成准噶尔附庸。"},
        {"name": "准噶尔汗国", "start": 1635, "end": 1759, "kind": "counties",
         "geometry": mapping(clean(zhun_base)),
         "changes": [{"year": 1680, "geometry": mapping(clean(zhun_1680))}],
         "note": TAG + "新建 map-only: base 北疆 48 县; 1680 变化加南疆 45 县 + 吐鲁番 3 县 = 全省 96 县; 境外不画。"},
        {"name": "哈密卫", "start": 1404, "end": 1514, "kind": "counties",
         "geometry": mapping(clean(xj_counties(HAMI3))), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): 哈密 3 县。《明史纪事本末·兴复哈密》: 永乐二年 1404 即其地置哈密卫; 1514 年再度被吐鲁番所并。"},
        {"name": "西域都护（高昌）", "start": 376, "end": 460, "kind": "counties",
         "geometry": mapping(clean(xj_counties(
             ["高昌区", "鄯善县", "托克逊县", "轮台县", "尉犁县", "焉耆回族自治县",
              "和静县", "库车市"]))), "changes": [],
         "note": TAG + "新建 map-only (G4 方案 b): 西域都护治高昌, 历前秦/后凉/北凉/西凉沿置, 8 县一条到底。"},
    ]
    for e in new_polys:
        ps.add(e)
        print("  ADD polygons %s area %.2f" % (e["name"], shape(e["geometry"]).area))
    ps.save()
    merged, allst, tm = load_json(MERGED), load_json(ALLST), load_json(TMAP)
    add_changes_used(merged, "东汉", 25, 220, [107, 123])
    add_changes_used(merged, "隋朝", 581, 618, [608])
    add_changes_used(merged, "唐朝", 618, 907, [790])
    specs = [
        {"name": "察合台汗国", "start": 1227, "end": 1347, "founder": "察合台（成吉思汗次子，1227 年继承封地）",
         "capital": "阿力麻里（今新疆伊犁霍城县境）",
         "territory": "喀什、伊犁一带（今新疆西部）；境外七河、河中、费尔干纳不画",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": KASHI12 + YILI11,
         "notes": "2026-12-03 用户定新建 map-only。1227 年察合台继承封地，1347 年分裂为东西察合台（西察合台在河中，境外不建）。起年取 1227（与大蒙古国 1227 变化对齐；中文维基“1224 获封地”为另一说法）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "东察合台汗国", "start": 1347, "end": 1570, "founder": "秃黑鲁·帖木儿（1347 年立）",
         "capital": "别失八里（吉木萨尔）→亦力把里（伊犁）→吐鲁番",
         "territory": "喀什、伊犁、吐鲁番一带（今新疆大部）；境外不画",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": KASHI12 + YILI11 + TULUFAN3,
         "notes": "2026-12-03 用户定新建 map-only。1347 年东西察合台分裂后东支；直系汗统至 1570 年（末代马速被俘）；1514 年分家为叶尔羌汗国（西）与吐鲁番汗国（东），吐鲁番汗国并入本条不另建。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "叶尔羌汗国", "start": 1514, "end": 1680, "founder": "赛义德汗（1514 年建国）",
         "capital": "叶尔羌（今莎车）/喀什",
         "territory": "南疆、哈密、吐鲁番（1570 年后）一带；境外不画",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": YEERQIANG45,
         "notes": "2026-12-03 用户定新建 map-only。1514 年分家立国，1570 年吞并吐鲁番汗国；终年取 1680（成准噶尔附庸；1700 年左右灭亡为另一说）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "准噶尔汗国", "start": 1635, "end": 1759, "founder": "巴图尔珲台吉（1635 年称汗）",
         "capital": "伊犁（固勒扎）",
         "territory": "北疆（1635–1680），1680 年后全省；境外蒙古国西部、哈萨克斯坦东部不画",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": ZHUNGAER48,
         "notes": "2026-12-03 用户定新建 map-only（推翻 2026-12-01 scope 决定不进）。1635 年巴图尔珲台吉称汗，1680 年灭叶尔羌得南疆；1759 年清平定全疆（1755 灭达瓦齐、1759 平大小和卓全定）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "哈密卫", "start": 1404, "end": 1514, "founder": "忠顺王（永乐二年封）",
         "capital": "哈密（今新疆哈密市伊州区）",
         "territory": "哈密一带（伊州、巴里坤、伊吾）",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": HAMI3,
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。《明史纪事本末·兴复哈密》：永乐二年（1404）即其地置哈密卫；1473 年吐鲁番破哈密，1514 年再度被并（简化一条，不分段）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "西域都护（高昌）", "start": 376, "end": 460, "founder": "西域都护（前凉建兴二十三年 335 年再置，历前秦/后凉/北凉/西凉沿置）",
         "capital": "高昌（今新疆吐鲁番市高昌区）",
         "territory": "高昌、鄯善、轮台、焉耆、库车一带（西域都护治高昌）",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": ["高昌区", "鄯善县", "托克逊县", "轮台县", "尉犁县", "焉耆回族自治县", "和静县", "库车市"],
         "notes": "2026-12-03 用户定新建 map-only（G4 方案 b）。填 376–460 年高昌 8 县空白（前凉亡 → 高昌国立之间，西域都护沿置）。只地图标注，不进时间轴、不介绍、无君主表。"},
    ]
    add_new_entries(merged, allst, tm, specs)
    append_note_merged(merged, "东汉", 25, 220, "加 107 变化（罢都护，新疆归 0）+ 123 变化（复置西域长史府，非都护，恢复 91 版）；74–75 年都护仅 2 年，不补。")
    append_note_merged(merged, "唐朝", 618, 907, "G6: 657/692/748 版并入 36 县；G7: 763/783/784 版保留新疆（748 版新疆部分），新建 790 变化（新疆归 0）。")
    append_note_merged(merged, "隋朝", 581, 618, "加 608 变化（置伊吾/鄯善/且末三郡，6 县）；甘肃河西缺失交甘肃路核查。")
    append_note_merged(merged, "吐蕃", 618, 842, "G6b: 790/840 版并入 30 县（与唐 G6 同步；伊犁 11 + 塔城 5 + 阿勒泰 7 不并，属回鹘/葛逻禄范围）。")
    append_note_merged(merged, "喀喇汗国", 840, 1212, "G8: base 并入阿克苏 6 县 + 伊犁西 3 县；1006/1134 变化并入伊犁 8 县 + 且末县 + 伊犁西 3 县；G11: 1006 变化并入且末县。")
    append_note_merged(merged, "高昌回鹘", 866, 1275, "G9: base + 全部 5 个变化版并入 12 县（库尔勒 4 + 乌鲁木齐 7 + 乌苏 1）。")
    append_note_merged(merged, "西辽", 1124, 1218, "G10: 1134 变化并入 18 县 + 奎屯/霍尔果斯 2 县。")
    append_note_merged(merged, "大蒙古国", 1206, 1271, "G10 继承: 1218 变化并入 18 县 + 奎屯/霍尔果斯 2 县（= 西辽 1134 版原样）。")
    append_note_merged(merged, "于阗国", -232, 1006, "G11: base 并入且末县。")
    append_note_merged(merged, "西突厥", 583, 657, "G5: base 并入 53 县。")
    save_small_files(merged, allst, tm)


# ------------------------------------------------------------------ stage 4: MingTang + Xia + holes
def _pref_district_names(prefixes):
    out = []
    for f in load_counties():
        ad = str(f["properties"]["adcode"])
        if any(ad.startswith(p) for p in prefixes):
            out.append(f["properties"]["name"])
    return sorted(set(out))

def stage_mingtang():
    ps = PolyStore()
    G = load_gadm_all()
    mng = G["mng0"]
    vnm = G["vnm"]
    # --- 明交趾: 新建 1407 变化 (1387 版 + 交趾), 1427 变化 (剔除 = 1387 版) ---
    g1387 = ps.version_geom("明", 1368, 1644, 1387)
    ps.set_version("明", 1368, 1644, 1407, unary_union([g1387, vnm]),
                   TAG + "1407 年置交趾布政使司 (直辖, 实色), 并入越南北部 24 省。")
    ps.set_version("明", 1368, 1644, 1427, g1387,
                   TAG + "1427 年宣宗弃交趾, 剔除交趾几何, 恢复 1407 前边界。")
    print("  明 1407: %.2f; 1427: %.2f (1387 版 %.2f)"
          % (ps.version_geom("明", 1368, 1644, 1407).area,
             ps.version_geom("明", 1368, 1644, 1427).area, g1387.area))
    # --- 唐: 安南 (622–907 全快照) / 碎叶 (658–790 全快照) / 安东平壤 (668/670) ---
    tang = ps.get("唐朝", 618, 907)
    tang_years = sorted(c["year"] for c in tang.get("changes", []))
    for y in tang_years:
        if 622 <= y <= 903:
            ps.union_version("唐朝", 618, 907, y, vnm,
                             TAG + "安南都护府辖境 (越南北部 24 省)。")
        if 658 <= y < 790:
            ps.union_version("唐朝", 618, 907, y, G["kgz_chuy"],
                             TAG + "碎叶 (楚河州 Chuy)。")
        if y in (668, 670):
            ps.union_version("唐朝", 618, 907, y, G["prk_py"],
                             TAG + "安东都护府: 平壤一带 (平壤市 + 平安南北道 + 黄海南北道)。")
    print("  唐: VNM 并入 %d 个快照 (>=622), Chuy 并入 %d 个 (658-790), 平壤并入 668/670"
          % (sum(1 for y in tang_years if 622 <= y <= 903),
             sum(1 for y in tang_years if 658 <= y < 790)))
    # 新建 658 变化 (= 657 版 + 碎叶; 657 版此时已含 VNM, 不含 Chuy)
    g657 = ps.version_geom("唐朝", 618, 907, 657)
    ps.set_version("唐朝", 618, 907, 658, unary_union([g657, G["kgz_chuy"]]),
                   TAG + "658 年置安西四镇, 并入碎叶 (楚河州 Chuy)。")
    # 新建 676 变化 (= 670 版 - 平壤一带; 670 版此时已含 VNM/Chuy/平壤)
    g670 = ps.version_geom("唐朝", 618, 907, 670)
    g676 = clean(g670.difference(G["prk_py"]))
    ps.set_version("唐朝", 618, 907, 676, g676,
                   TAG + "676 年安东都护府迁治辽东故城, 剔除平壤一带。")
    print("  唐 658 新建: %.2f; 676 新建: %.2f (670 版 %.2f)"
          % (ps.version_geom("唐朝", 618, 907, 658).area, g676.area, g670.area))
    # --- 高句丽 (220,668) base 并入平壤一带 (都城不在自己几何里是数据错) ---
    ps.union_version("高句丽", 220, 668, None, G["prk_py"],
                     TAG + "base 并入平壤一带 (平壤市 + 平安南北道 + 黄海南北道)。")
    # --- 西汉: base + 12 个变化版并入北京 + 天津; -108/-60/-37/-28 并入乐浪 ---
    bj = province_geom("北京市")
    tj = province_geom("天津市")
    bjtj = clean(unary_union([bj, tj]))
    xihan = ps.get("西汉", -202, 9)
    xihan_years = sorted(c["year"] for c in xihan.get("changes", []))
    for v in [None] + xihan_years:
        ps.union_version("西汉", -202, 9, v, bjtj,
                         TAG + "并入北京市 + 天津市 polygon (蓟城/广阳郡)。")
    for v in [-108, -60, -37, -28]:
        ps.union_version("西汉", -202, 9, v, G["prk_ll"],
                         TAG + "并入乐浪/真番/临屯三郡 (平壤市 + 平安南道 + 黄海南北道 + 江原道)。")
    print("  西汉: 北京+天津并入 base+12 快照; 乐浪并入 -108/-60/-37/-28")
    # --- 辽: 926/936/938/1038/1115/1122/1123 并入蒙古国东部四省 ---
    for v in [926, 936, 938, 1038, 1115, 1122, 1123]:
        ps.union_version("辽", 916, 1125, v, G["mng_e4"],
                         TAG + "并入蒙古国东部四省 (Dornod/Khentii/Sühbaatar/Dornogovi)。")
    print("  辽: 蒙古东部四省并入 7 个快照")
    # --- 辽/蒙古各部接缝修正 (蒙古阶段的剔除用的是修前的辽几何, 现按修后辽几何重算) ---
    liao_base = shape(ps.get("辽", 916, 1125)["geometry"])
    liao_vers = [ps.version_geom("辽", 916, 1125, y)
                 for y in [926, 936, 938, 1038, 1115, 1122, 1123]]
    liao_mng = clean(unary_union([v.intersection(mng) for v in [liao_base] + liao_vers]))
    jin1141_mng = ps.version_geom("金", 1115, 1234, 1141).intersection(mng)
    # 黠戛斯 840-924: 并行辽几何只有 base (916-926), 剔其 MNG 交集即可 (无裸地)
    ps.set_version("黠戛斯", 840, 924, None,
                   clean(mng.difference(liao_base.intersection(mng))),
                   TAG + "接缝修正: 按修后辽几何重算, 剔辽 base 与 MNG 交集。")
    # 蒙古各部: base (924-926) 取 MNG 全境 (辽 base 未及东部四省, 不留裸地);
    # 926 变化剔修后辽全部版 + 金 1141 与 MNG 的交集。
    ps.set_version("蒙古各部", 924, 1206, None, mng,
                   TAG + "接缝修正: base 取 MNG 全境。")
    ps.set_version("蒙古各部", 924, 1206, 926,
                   clean(mng.difference(liao_mng).difference(jin1141_mng)),
                   TAG + "接缝修正: 926 变化剔修后辽全部版 + 金 1141 与 MNG 的交集。")
    print("  接缝修正: 辽 MNG 交集 %.2f 平方度; 金 1141 MNG 交集 %.2f"
          % (liao_mng.area, jin1141_mng.area))
    # --- 北宋: base + 11 个变化版并入浙江省 ---
    zj = province_geom("浙江省")
    beisong = ps.get("北宋", 960, 1127)
    for v in [None] + sorted(c["year"] for c in beisong.get("changes", [])):
        ps.union_version("北宋", 960, 1127, v, zj,
                         TAG + "并入浙江省 polygon。")
    print("  北宋: 浙江并入 base+11 快照")
    # --- 曹魏: base/238/263 并入酒泉 7 县市 ---
    jq7 = counties_union([(n, "62") for n in
                          ["敦煌市", "瓜州县", "玉门市", "肃北蒙古族自治县",
                           "阿克塞哈萨克族自治县", "金塔县", "肃州区"]])
    for v in [None, 238, 263]:
        ps.union_version("曹魏", 220, 265, v, jq7,
                         TAG + "并入酒泉市 7 县市 (河西走廊西段)。")
    print("  曹魏: 酒泉 7 县并入 base/238/263")
    # --- 夏朝: base 并入洛阳 5 区 + 郑州 6 区 ---
    xia11 = counties_union([(n, p) for n, p in [
        ("洛龙区", "4103"), ("西工区", "4103"), ("涧西区", "4103"),
        ("老城区", "4103"), ("瀍河回族区", "4103"),
        ("金水区", "4101"), ("二七区", "4101"), ("中原区", "4101"),
        ("管城回族区", "4101"), ("惠济区", "4101"), ("上街区", "4101")]])
    ps.union_version("夏朝", -2070, -1600, None, xia11,
                     TAG + "并入洛阳 5 区 + 郑州 6 区 (伊洛核心走廊, 不扩二里头分布区)。")
    print("  夏朝 base 并入 11 区")
    # --- 新建浅色羁縻 map-only 条目 (数据层; 引擎 light-zone 机制待 X6) ---
    wuzang = counties_by_prefix("5401")
    for p in ["5402", "5404", "5405", "5406"]:
        wuzang = clean(unary_union([wuzang, counties_by_prefix(p)]))
    duogan = clean(unary_union([counties_by_prefix("5403"),
                                counties_by_prefix("6327")]))
    nergan_names = [("同江市", "2308"), ("抚远市", "2308"), ("饶河县", "2305"),
                    ("虎林市", "2303"), ("密山市", "2303"), ("富锦市", "2308"),
                    ("桦南县", "2308"), ("桦川县", "2308"), ("汤原县", "2308"),
                    ("萝北县", "2304"), ("绥滨县", "2304"), ("嘉荫县", "2307"),
                    ("集贤县", "2305"), ("友谊县", "2305"), ("宝清县", "2305"),
                    ("向阳区", "2308"), ("前进区", "2308"), ("东风区", "2308"),
                    ("郊区", "2308"), ("尖山区", "2305"), ("岭东区", "2305"),
                    ("四方台区", "2305"), ("宝山区", "2305"),
                    ("向阳区", "2304"), ("工农区", "2304"), ("南山区", "2304"),
                    ("兴安区", "2304"), ("东山区", "2304"), ("兴山区", "2304")]
    nergan = counties_union(nergan_names)
    changshi27 = ["轮台县", "库车市", "沙雅县", "新和县", "拜城县", "温宿县",
                  "阿克苏市", "喀什市", "疏勒县", "疏附县", "英吉沙县", "莎车县",
                  "叶城县", "和田市", "墨玉县", "洛浦县", "民丰县", "且末县",
                  "若羌县", "尉犁县", "焉耆回族自治县", "博湖县", "和硕县",
                  "和静县", "鄯善县", "托克逊县", "高昌区"]
    new_polys = [
        {"name": "乌斯藏都司", "start": 1372, "end": 1644, "kind": "counties",
         "geometry": mapping(clean(wuzang)), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): 拉萨/日喀则/林芝/山南/那曲五地市全境县; 阿里 (俄力思军民元帅府体系) 未纳入。"},
        {"name": "朵甘都司", "start": 1374, "end": 1644, "kind": "counties",
         "geometry": mapping(clean(duogan)), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): 昌都市 + 玉树州; 果洛未纳入 (待定)。"},
        {"name": "奴儿干都司", "start": 1409, "end": 1434, "kind": "counties",
         "geometry": mapping(clean(nergan)), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): 黑龙江下游中国一侧 15 县市 + 佳木斯/双鸭山/鹤岗辖区; 库页岛与黑龙江以北俄境不画。"},
        {"name": "安北都护府", "start": 647, "end": 682, "kind": "provinces",
         "geometry": mapping(clean(mng)), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): GADM 蒙古国全境; 647 置都护府, 682 突厥复国、都护府内迁。"},
        {"name": "西域长史府", "start": 285, "end": 316, "kind": "counties",
         "geometry": mapping(clean(xj_counties(changshi27))), "changes": [],
         "note": TAG + "新建 map-only (浅色羁縻, 机制待 X6): 塔里木盆地周缘绿洲 27 县; 天山北麓不纳入。"},
    ]
    for e in new_polys:
        ps.add(e)
        print("  ADD polygons %s area %.2f" % (e["name"], shape(e["geometry"]).area))
    ps.save()
    merged, allst, tm = load_json(MERGED), load_json(ALLST), load_json(TMAP)
    add_changes_used(merged, "明", 1368, 1644, [1407, 1427])
    add_changes_used(merged, "唐朝", 618, 907, [658, 676])
    add_changes_used(merged, "蒙古各部", 924, 1206, [926])
    wuzang_units = _pref_district_names(["5401", "5402", "5404", "5405", "5406"])
    duogan_units = _pref_district_names(["5403", "6327"])
    specs = [
        {"name": "乌斯藏都司", "start": 1372, "end": 1644, "founder": "明太祖（洪武五年置乌斯藏都司）",
         "capital": "拉萨",
         "territory": "西藏中东部五地市（拉萨、日喀则、林芝、山南、那曲）",
         "territory_provinces": ["西藏自治区"], "region": "西南", "tm_kind": "counties",
         "tm_units": wuzang_units,
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。明册封朝贡下的羁縻都司，非直辖；明几何不动。阿里未纳入（俄力思军民元帅府体系，待定）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "朵甘都司", "start": 1374, "end": 1644, "founder": "明太祖（洪武七年置朵甘卫/都司）",
         "capital": "昌都",
         "territory": "昌都、玉树一带",
         "territory_provinces": ["西藏自治区", "青海省"], "region": "西南", "tm_kind": "counties",
         "tm_units": duogan_units,
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。明册封朝贡下的羁縻都司，非直辖。果洛是否入朵甘辖境待定。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "奴儿干都司", "start": 1409, "end": 1434, "founder": "明成祖（永乐七年置奴儿干都司）",
         "capital": "奴儿干（今黑龙江下游）",
         "territory": "黑龙江下游中国一侧（同江、抚远、饶河一带）",
         "territory_provinces": ["黑龙江省"], "region": "东北", "tm_kind": "counties",
         "tm_units": sorted(set(n for n, _ in nergan_names)),
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。1409 置都司，1434 年后都司虚置、实控结束（撤年待复核）。只画中国一侧，库页岛与黑龙江以北俄境不画。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "安北都护府", "start": 647, "end": 682, "founder": "唐太宗（647 年置安北都护府）",
         "capital": "漠北（都护府治屡迁）",
         "territory": "蒙古高原（漠北羁縻）",
         "territory_provinces": ["蒙古国"], "region": "北", "tm_kind": "provinces",
         "tm_units": ["蒙古国"],
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。647 置都护府，682 年突厥复国、都护府内迁；填 646–682 空白中的 647–682 年（646 年仍空白）。只地图标注，不进时间轴、不介绍、无君主表。"},
        {"name": "西域长史府", "start": 285, "end": 316, "founder": "西晋（285 年置西域长史府）",
         "capital": "楼兰（后迁高昌一带）",
         "territory": "塔里木盆地周缘绿洲（天山南路诸国）",
         "territory_provinces": ["新疆维吾尔自治区"], "region": "西北", "tm_kind": "counties",
         "tm_units": changshi27,
         "notes": "2026-12-03 用户定新建 map-only（浅色羁縻，机制待 X6）。285 年置西域长史府，316 年西晋亡自动撤。天山北麓不纳入。只地图标注，不进时间轴、不介绍、无君主表。"},
    ]
    add_new_entries(merged, allst, tm, specs)
    append_note_merged(merged, "明", 1368, 1644, "加 1407 变化（置交趾布政使司，直辖实色，越南北部 24 省）+ 1427 变化（弃交趾，剔除）；乌斯藏/朵甘/哈密卫/奴儿干羁縻另建 map-only 条目，明几何本身不动。")
    append_note_merged(merged, "唐朝", 618, 907, "安南：622–903 全部快照并入越南北部 24 省；碎叶：新建 658 变化（楚河州 Chuy），658–790 快照并入；安东：668/670 快照并入平壤一带，新建 676 变化（迁治辽东，剔除平壤）。")
    append_note_merged(merged, "高句丽", -37, 668, "(220,668) base 并入平壤一带（都城不在自己几何里是数据错）；(-37,220) 未动。")
    append_note_merged(merged, "西汉", -202, 9, "base + 全部 12 个变化版并入北京市 + 天津市 polygon；-108/-60/-37/-28 版并入乐浪/真番/临屯三郡。")
    append_note_merged(merged, "辽", 916, 1125, "926/936/938/1038/1115/1122/1123 版并入蒙古国东部四省（Dornod/Khentii/Sühbaatar/Dornogovi）。")
    append_note_merged(merged, "北宋", 960, 1127, "base + 全部 11 个变化版并入浙江省 polygon（不只杭州，全省缺失）。")
    append_note_merged(merged, "曹魏", 220, 265, "base/238/263 版并入酒泉市 7 县市（河西走廊西段）。")
    append_note_merged(merged, "夏朝", -2070, -1600, "base 并入洛阳 5 区 + 郑州 6 区（伊洛核心走廊，不扩二里头分布区）。")
    append_note_merged(merged, "蒙古各部", 924, 1206, "接缝修正：base 取 MNG 全境；加 926 变化（剔修后辽全部版 + 金 1141 与 MNG 的交集）。")
    # 夏朝 territory_map units 同步
    xia11_names = ["洛龙区", "西工区", "涧西区", "老城区", "瀍河回族区",
                   "金水区", "二七区", "中原区", "管城回族区", "惠济区", "上街区"]
    for s in merged["states"]:
        if s["name"] == "夏朝":
            for r in s["territory_map"]["source_rows"]:
                r["units"] = r["units"] + xia11_names
    for r in tm["states"]:
        if r["name"] == "夏朝" and r["start"] == -2070:
            r["units"] = r["units"] + xia11_names
    save_small_files(merged, allst, tm)


# ------------------------------------------------------------------ colours for new entries
NEW_COLORS = {
    "黠戛斯": [168, 140, 190], "蒙古各部": [110, 180, 160],
    "瓦剌": [170, 110, 160], "鞑靼": [210, 170, 70], "喀尔喀": [140, 175, 220],
    "鲜卑": [196, 140, 140],
    "萨迦政权": [226, 196, 172], "帕竹政权": [204, 134, 187],
    "藏巴汗": [202, 105, 105], "和硕特汗国": [140, 188, 121],
    "察合台汗国": [120, 140, 200], "东察合台汗国": [200, 150, 90],
    "叶尔羌汗国": [90, 170, 150], "准噶尔汗国": [180, 90, 120],
    "哈密卫": [109, 206, 197], "西域都护（高昌）": [170, 160, 90],
    "乌斯藏都司": [109, 206, 197], "朵甘都司": [109, 206, 197],
    "奴儿干都司": [109, 206, 197], "安北都护府": [237, 230, 144],
    "西域长史府": [167, 161, 172],
}


# ------------------------------------------------------------------ stage 5: config regen
def stage_config():
    import territories
    regions, control, lanes, stats, warnings = territories.full_video_tables()
    print("territories stats:", stats)
    for w in warnings:
        print("  builder warning:", w)
    cfg = load_json(CFG)
    old_lanes, old_regions = cfg["lanes"], cfg["regions"]
    if lanes != old_lanes:
        # Pre-existing drift, NOT caused by this batch: the saved config's
        # lanes (54 segs) predate the current builder output (55 segs).
        # The only difference is an extra 中华民国 1912-1949 segment: that
        # state already had in_video_range=True in the pre-batch backup
        # merged data, so the builder includes it now. Keeping the saved
        # lanes untouched preserves the shipped v1 timeline exactly
        # (engine reads cfg['lanes']; adding the segment would make
        # 中华民国 a key state in the final 1912 frame). Flagged for the
        # coordinator; do NOT silently adopt new lanes here.
        of = {tuple(s) for l in old_lanes for s in l}
        nf = {tuple(s) for l in lanes for s in l}
        print("LANES DRIFT (pre-existing, kept old lanes in config):")
        print("  only in old:", sorted(of - nf))
        print("  only in new:", sorted(nf - of))
    else:
        print("lanes unchanged: %d lanes, %d segs"
              % (len(lanes), sum(len(x) for x in lanes)))
    print("regions: %d -> %d" % (len(old_regions), len(regions)))
    cfg["regions"] = regions
    cfg["control"] = control
    # cfg["lanes"] intentionally NOT overwritten (see drift note above).
    for name, col in NEW_COLORS.items():
        assert name not in cfg["colors"], "color already exists: %s" % name
        cfg["colors"][name] = list(col)
    merged = load_json(MERGED)
    for s in merged["states"]:
        if s.get("in_video_range") and s["name"] not in cfg["colors"]:
            cfg["colors"][s["name"]] = [207, 157, 116]
            print("  color default tan (missing):", s["name"])
    cfg["_notes"]["counts"]["regions"] = len(regions)
    save_json(CFG, cfg, 2)
    print("config saved: colors now %d" % len(cfg["colors"]))


# ------------------------------------------------------------------ stage 6: verify (data level)
def stage_verify():
    poly = json.load(open(os.path.join(BASE, "dataset/state_polygons.json"),
                          encoding="utf-8"))
    merged = json.load(open(os.path.join(BASE, "merged_states.json"),
                            encoding="utf-8"))
    cfg = json.load(open(CFG, encoding="utf-8"))
    pol = {(e["name"], e["start"], e["end"]): e for e in poly["states"]}
    print("polygons total:", poly["total"], "merged total:", merged["counts"]["total"])

    def geom_at(use, y):
        a, b = use.get("applies_to", [None, None])
        if a is not None and not ((a <= y < b) or (a == b == y)):
            return None
        key = tuple(use["source_key"])
        e = pol.get(key)
        if e is None:
            return None
        g = shape(e["geometry"]) if e.get("geometry") else None
        ch = {c["year"]: c["geometry"] for c in e.get("changes", [])}
        for cy in sorted(use.get("changes_used", [])):
            if cy <= y and cy in ch:
                g = shape(ch[cy])
        return g

    def owners(lon, lat, y):
        from shapely.geometry import Point as Pt
        pt = Pt(lon, lat)
        out = []
        for s in merged["states"]:
            if not any((a <= y < b) or (a == b == y) for a, b in s["intervals"]):
                continue
            for use in s.get("polygons", {}).get("use", []):
                g = geom_at(use, y)
                if g is not None and g.contains(pt):
                    out.append(s["name"])
                    break
        return sorted(out)

    CASES = [
        # Mongolia
        (106.92, 47.92, -200, ["匈奴"], "库伦 -200 匈奴"),
        (106.92, 47.92, 100, ["鲜卑"], "库伦 100 鲜卑"),
        (106.92, 47.92, 500, ["柔然"], "库伦 500 柔然"),
        (106.92, 47.92, 560, ["突厥"], "库伦 560 突厥"),
        (106.92, 47.92, 600, ["东突厥"], "库伦 600 东突厥"),
        (106.92, 47.92, 630, ["薛延陀"], "库伦 630 薛延陀"),
        (106.92, 47.92, 646, [], "库伦 646 空白 (646-647 残留 1 年)"),
        (106.92, 47.92, 650, ["安北都护府"], "库伦 650 安北都护府"),
        (106.92, 47.92, 660, ["安北都护府"], "库伦 660 安北都护府"),
        (106.92, 47.92, 700, ["后突厥"], "库伦 700 后突厥"),
        (106.92, 47.92, 800, ["回鹘汗国"], "库伦 800 回鹘汗国"),
        (106.92, 47.92, 900, ["黠戛斯"], "库伦 900 黠戛斯"),
        (106.92, 47.92, 1000, ["蒙古各部"], "库伦 1000 蒙古各部"),
        (106.92, 47.92, 1250, ["大蒙古国"], "库伦 1250 大蒙古国"),
        (106.92, 47.92, 1300, ["元"], "库伦 1300 元"),
        (106.92, 47.92, 1500, ["鞑靼"], "库伦 1500 鞑靼 (lon>=100)"),
        (99.0, 48.0, 1500, ["瓦剌"], "蒙古西 1500 瓦剌"),
        (106.0, 47.0, 1600, ["喀尔喀"], "库伦 1600 喀尔喀 (100-112)"),
        (115.0, 47.0, 1600, ["鞑靼"], "蒙古东 1600 鞑靼 (>=112)"),
        (106.0, 47.0, 1650, ["喀尔喀"], "库伦 1650 喀尔喀 (>=100)"),
        (106.92, 47.92, 1700, ["清"], "库伦 1700 清"),
        (115.0, 47.0, 1000, ["辽"], "蒙古东 1000 辽 (蒙古各部已剔辽)"),
        (106.92, 47.92, 920, ["黠戛斯"], "库伦 920 黠戛斯 (辽 base 未及)"),
        # Tibet
        (92.05, 31.48, 700, ["吐蕃"], "那曲 700 吐蕃"),
        (88.88, 29.27, 800, ["吐蕃"], "日喀则 800 吐蕃"),
        (80.10, 32.50, 700, ["吐蕃"], "阿里 700 吐蕃"),
        (97.17, 31.14, 800, ["吐蕃"], "昌都 800 吐蕃"),
        (91.10, 29.65, 1250, ["萨迦政权"], "拉萨 1250 萨迦 (大蒙古国 1253 前)"),
        (91.10, 29.65, 1300, ["元", "萨迦政权"], "拉萨 1300 元+萨迦"),
        (91.10, 29.65, 1400, ["乌斯藏都司", "帕竹政权"], "拉萨 1400 帕竹+乌斯藏"),
        (97.17, 31.14, 1400, ["帕竹政权", "朵甘都司"], "昌都 1400 帕竹+朵甘"),
        (91.10, 29.65, 1630, ["乌斯藏都司", "藏巴汗"], "拉萨 1630 藏巴汗+乌斯藏"),
        (91.10, 29.65, 1700, ["和硕特汗国"], "拉萨 1700 和硕特"),
        (101.77, 36.62, 1700, ["和硕特汗国"], "西宁 1700 和硕特"),
        (100.20, 36.90, 1720, [], "青海湖 1720 空白 (1724 前)"),
        (100.20, 36.90, 1730, ["清"], "青海湖 1730 清"),
        # Xinjiang
        (82.96, 41.72, 660, ["唐朝"], "库车 660 唐"),
        (87.62, 43.82, 660, ["唐朝"], "乌鲁木齐 660 唐"),
        (87.62, 43.82, 750, ["唐朝"], "乌鲁木齐 750 唐"),
        (82.96, 41.72, 770, ["唐朝"], "库车 770 唐 (763 修复)"),
        (82.96, 41.72, 780, ["唐朝"], "库车 780 唐 (763 修复)"),
        (82.96, 41.72, 800, ["吐蕃"], "库车 800 吐蕃"),
        (93.50, 42.83, 600, ["西突厥"], "哈密 600 西突厥 (G5)"),
        (93.50, 42.83, 1450, ["哈密卫"], "哈密 1450 哈密卫"),
        (75.99, 39.47, 1250, ["察合台汗国"], "喀什 1250 察合台"),
        (81.32, 43.92, 1250, ["察合台汗国"], "伊宁 1250 察合台"),
        (76.05, 39.40, 1400, ["东察合台汗国"], "疏勒 1400 东察合台"),
        (82.96, 41.72, 1400, [], "库车 1400 空白 (东察合台未含阿克苏, 残留)"),
        (81.32, 43.92, 1600, [], "伊宁 1600 空白 (1570-1635, 残留)"),
        (76.05, 39.40, 1600, ["叶尔羌汗国"], "疏勒 1600 叶尔羌"),
        (81.32, 43.92, 1700, ["准噶尔汗国"], "伊宁 1700 准噶尔"),
        (79.92, 37.11, 1700, ["准噶尔汗国"], "于阗 1700 准噶尔"),
        (93.50, 42.83, 1700, ["准噶尔汗国"], "哈密 1700 准噶尔"),
        (84.25, 41.78, 280, [], "轮台 280 空白 (220-285)"),
        (84.25, 41.78, 400, ["西域都护（高昌）"], "轮台 400 西域都护"),
        (84.25, 41.78, 290, ["西域长史府"], "轮台 290 西域长史府"),
        (84.25, 41.78, 100, ["东汉"], "轮台 100 东汉"),
        (84.25, 41.78, 110, [], "轮台 110 空白 (107-123 罢都护)"),
        (84.25, 41.78, 150, ["东汉"], "轮台 150 东汉 (123 复)"),
        (84.25, 41.78, -50, ["西汉"], "轮台 -50 西汉 (匈奴已剔新疆)"),
        (80.26, 41.17, 950, ["喀喇汗国"], "阿克苏 950 喀喇 (base 补)"),
        (81.32, 43.92, 1050, ["喀喇汗国"], "伊宁 1050 喀喇 (1006 补伊犁 8)"),
        (81.32, 43.92, 1150, ["喀喇汗国", "西辽"], "伊宁 1150 喀喇+西辽 (西辽 base 已含伊犁, 喀喇 1134 补伊犁 8, 藩属/直辖双重, 同尼勒克)"),
        (82.51, 43.79, 1150, ["喀喇汗国", "西辽"], "尼勒克 1150 喀喇+西辽 (藩属/直辖双重)"),
        (85.53, 38.14, 900, ["于阗国"], "且末 900 于阗 (G11)"),
        (85.53, 38.14, 1100, ["喀喇汗国"], "且末 1100 喀喇 (1006+且末)"),
        (90.20, 42.85, 610, ["隋朝", "高昌国"], "鄯善 610 隋+高昌国 (608 变化)"),
        # MingTang
        (105.85, 21.03, 1410, ["明"], "河内 1410 明交趾"),
        (105.85, 21.03, 1430, [], "河内 1430 空白 (1427 弃)"),
        (105.85, 21.03, 700, ["唐朝"], "河内 700 唐安南"),
        (105.85, 21.03, 900, ["唐朝"], "河内 900 唐安南"),
        (74.85, 42.83, 700, ["唐朝"], "碎叶 700 唐"),
        (74.85, 42.83, 800, [], "碎叶 800 空白 (790 陷)"),
        (125.75, 39.03, 670, ["唐朝"], "平壤 670 唐安东"),
        (125.75, 39.03, 680, [], "平壤 680 空白 (676 迁治)"),
        (125.75, 39.03, 300, ["高句丽"], "平壤 300 高句丽"),
        (125.75, 39.03, -100, ["西汉"], "平壤 -100 西汉乐浪"),
        (125.75, 39.03, 100, [], "平壤 100 空白 (东汉乐浪未修, 残留)"),
        (132.50, 47.65, 1420, ["奴儿干都司"], "同江 1420 奴儿干"),
        (132.50, 47.65, 1440, [], "同江 1440 空白 (1434 撤)"),
        (115.0, 47.0, 1000, ["辽"], "蒙古东 1000 辽 (dup 蒙古各部, 见上)"),
        # Xia / holes
        (112.45, 34.62, -1800, ["夏朝"], "洛阳 -1800 夏"),
        (113.65, 34.75, -1800, ["夏朝"], "郑州 -1800 夏"),
        (120.15, 30.28, 1000, ["北宋"], "杭州 1000 北宋"),
        (121.55, 29.87, 1000, ["北宋"], "宁波 1000 北宋"),
        (116.40, 39.90, -100, ["西汉"], "蓟城 -100 西汉"),
        (117.20, 39.08, -100, ["西汉"], "天津 -100 西汉"),
        (116.40, 39.90, -60, ["西汉"], "蓟城 -60 西汉"),
        (94.66, 40.14, 240, ["曹魏"], "敦煌 240 曹魏"),
        (95.78, 40.52, 240, ["曹魏"], "瓜州 240 曹魏"),
    ]
    nfail = 0
    for lon, lat, y, want, label in CASES:
        got = owners(lon, lat, y)
        ok = got == sorted(want)
        if not ok:
            nfail += 1
        print("%s %-28s got=%s want=%s" % ("PASS" if ok else "FAIL", label, got, sorted(want)))
    # --- area coverage checks ---
    provs = {f["properties"]["name"]: make_valid(shape(f["geometry"]))
             for f in json.load(open(os.path.join(BASE, "china_provinces.json"),
                                     encoding="utf-8"))["features"]}
    mng0 = shape(json.load(open(os.path.join(BASE, "dataset/gadm41_MNG_0.json"),
                                encoding="utf-8"))["features"][0]["geometry"])

    def state_geom_at(name, y):
        for s in merged["states"]:
            if s["name"] == name and any(a <= y < b for a, b in s["intervals"]):
                for use in s.get("polygons", {}).get("use", []):
                    g = geom_at(use, y)
                    if g is not None:
                        return g
        return None

    def cover(geom, ref):
        return 100.0 * geom.intersection(ref).area / ref.area if geom else 0.0

    print("--- coverage ---")
    for y, nm in [(-200, "匈奴"), (100, "鲜卑"), (500, "柔然"), (900, "黠戛斯"),
                  (1000, "蒙古各部"), (1250, "大蒙古国"), (1300, "元")]:
        g = state_geom_at(nm, y)
        print("  MNG %s @%d: %.1f%%" % (nm, y, cover(g, mng0)))
    for y in [700, 800]:
        g = state_geom_at("吐蕃", y)
        print("  TAR 吐蕃 @%d: %.1f%%" % (y, cover(g, provs["西藏自治区"])))
    print("  浙江 北宋 @1000: %.1f%%" % cover(state_geom_at("北宋", 1000), provs["浙江省"]))
    bjtj = unary_union([provs["北京市"], provs["天津市"]])
    print("  北京+天津 西汉 @-100: %.1f%%" % cover(state_geom_at("西汉", -100), bjtj))
    # --- colour adjacency for new entries (map-only colours vs concurrent neighbours) ---
    print("--- colour adjacency (new entries vs intersecting concurrent states) ---")
    from shapely.geometry import Point as Pt
    new_names = list(NEW_COLORS)
    for nm in new_names:
        st = next(s for s in merged["states"] if s["name"] == nm)
        s0, e0 = st["start"], st["end"]
        g = None
        for use in st["polygons"]["use"]:
            g = geom_at(use, s0)
        col = tuple(cfg["colors"][nm])
        bad = []
        for o in merged["states"]:
            if o["name"] == nm or not o.get("in_video_range"):
                continue
            if o["end"] <= s0 or o["start"] >= e0:
                continue
            if not (set(o.get("territory_provinces", [])) &
                    set(st.get("territory_provinces", []))):
                continue
            og = None
            for use in o.get("polygons", {}).get("use", []):
                og = geom_at(use, max(s0, o["start"]))
                if og is not None:
                    break
            if og is None or og.is_empty or g is None:
                continue
            inter = g.intersection(og).area
            if inter > 0.5 and tuple(cfg["colors"].get(o["name"], ())) == col:
                bad.append((o["name"], round(inter, 2)))
        print("  %-10s colour %s %s" % (nm, col, "COLLISION: %s" % bad if bad else "ok"))
        if bad:
            nfail += len(bad)
    print("VERIFY: %d case failures (owners+colour)" % nfail)
    return 1 if nfail else 0


STAGES = {"mongolia": stage_mongolia, "tibet": stage_tibet,
          "xinjiang": stage_xinjiang, "mingtang": stage_mingtang,
          "config": stage_config, "verify": stage_verify}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in STAGES:
        print("usage: %s <%s>" % (sys.argv[0], "|".join(STAGES)))
        sys.exit(2)
    rc = STAGES[sys.argv[1]]()
    sys.exit(rc if isinstance(rc, int) else 0)
