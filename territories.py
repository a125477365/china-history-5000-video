#!/usr/bin/env python3
"""Territory builders for the China 5000-year history video.

Each builder returns a dict {region_key: shapely geometry} in lon/lat
coordinates, using the province polygons in china_provinces.json split by
real geographic features (Yangtze, Great Wall, Qinling, Wuling).

For the full 5000-year video, one builder per period/region set is added
here; the timeline engine looks them up by name from the config.
"""
import json, math, os
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import split, unary_union
from shapely import make_valid

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "china_provinces.json")

YANGTZE = [(109.5, 30.8), (111.3, 30.7), (112.2, 30.4), (113.0, 30.5),
           (114.3, 30.6), (115.0, 30.4), (116.0, 29.7), (117.0, 30.5),
           (117.8, 31.0), (118.8, 32.0), (119.4, 32.4), (120.3, 32.0),
           (121.5, 31.2)]
GREAT_WALL = [(119.8, 40.0), (118.0, 40.3), (116.5, 40.5), (114.5, 40.8),
              (112.5, 40.6), (110.5, 40.3), (108.5, 39.8), (106.5, 39.2),
              (104.5, 38.8), (102.5, 38.5), (100.5, 39.0), (98.0, 39.5),
              (95.0, 39.0)]
QINLING = [(103.0, 33.8), (105.0, 33.8), (107.0, 33.5),
           (109.0, 33.2), (111.0, 32.8), (112.0, 32.5)]
WULING = [(110.0, 30.8), (110.5, 29.5), (109.5, 28.5),
          (109.0, 27.5), (108.5, 26.5), (108.0, 25.5)]

# 2026-12-03 (user): Western Zhou two-zone map — the light zone is
# the Zhou dynasty's enfeoffed-vassal sphere. During Western Zhou
# (-1046..-771) the territories of these genuinely Zhou-enfeoffed
# vassal states are filled with a LIGHT Western Zhou colour (same
# hue as the royal domain, lighter), while the royal domain itself
# (Shaanxi-Henan) keeps the dark Western Zhou fill. States NOT in
# this set (Rong/Di, Eastern Yi, Ba, Xu, Huaiyi, etc.) are NOT
# filled light — their territories stay bare terrain.
# 85 states: 80 classified INCLUDE at -1000 (see
# zhou_light_zone.json) + 5 that start after -1000 but before -771
# and are Zhou-enfeoffed (秦国 -900, 梁国 -821, 申国 -841, 郑国
# -806, 小虢 -800). 31 UNCERTAIN states are NOT included (only
# confirmed Zhou-enfeoffed states enter the light zone); 郳国 and
# 犬戎 are also excluded (sub-enfeoffment / Rong tribe).
ZHOU_LIGHT_ZONE = frozenset({
    "东虢", "仇由国", "任国", "冀国", "凡国", "单国",
    "卫国", "原国", "召国", "向国", "吕国", "吴国",
    "宋国", "宿国", "密国", "小虢", "州国", "巩国",
    "应国", "息国", "晋国", "曹国", "杞国", "杨国",
    "极国", "梁国", "楚国", "樊国", "毕国", "毛国",
    "沈国", "温国", "滑国", "滕国", "焦国", "燕国",
    "申国", "祝国", "祭国", "秦国", "纪国", "缯国",
    "罗国", "耿国", "聃国", "肥国", "胙国", "芮国",
    "茅国", "荀国", "莒国", "蒋国", "蔡国", "虞国",
    "西虢/南虢", "詹国", "许国", "贾国", "越国", "邗国",
    "邘国", "邢国", "邶国", "邾国/邹国", "郇国", "郐国",
    "郑国", "郕国", "郜国", "郯国", "鄘国", "鄣国",
    "酆国", "阴国", "陈国", "随国", "雍国", "霍国",
    "韩侯国", "项国", "顿国", "魏国", "鲁国", "鼓国",
    "齐国", "薛国",
})

# 2026-12-03 (X6, user): generic light-zone mechanism — a host
# state's enfeoffed / tributary members are filled with a LIGHT
# version of the HOST's colour (host colour 40% toward white, dim
# alpha), while the host itself keeps its dark fill (drawn by the
# engine's main loop). Previously only Western Zhou had this, as a
# hard-coded special case in the engine; it now lives here, and the
# engine renders every host generically (see _render_map).
# Form: {host: [(member, start, end), ...]}. Years are EXPLICIT:
# members may outlive the window (Western Zhou vassals live past
# -770), so the window — not the member's own lifespan — decides
# when the light fill applies. The 5 new members (2026-12-03 map
# big-fix batch) are the shallow tributary 都司/都护府/长史府
# whose geometry already exists in state_polygons.json:
#   明: 乌斯藏都司 1372-1644, 朵甘都司 1374-1644, 奴儿干都司 1409-1434
#   唐朝: 安北都护府 647-682
#   西晋: 西域长史府 285-316
# 吐蕃 is map-only, NOT a light-zone member — it gets the generic
# map-only pale fill (X5), not a host's light colour.
# 2026-12-05 (user-feedback fix 1): 蜀汉's 川西高原 light version
# (map-only, 221-280) — see build_shuhan_chuanxi(). The host window
# runs to 280 (not 蜀汉's fall 263) because the plateau stays bare
# under 西晋 too (西晋's base is 魏∪蜀, same 103.8°E clip).
LIGHT_ZONES = {
    "西周": [(m, -1046, -771) for m in sorted(ZHOU_LIGHT_ZONE)],
    "明": [("乌斯藏都司", 1372, 1644), ("朵甘都司", 1374, 1644),
          ("奴儿干都司", 1409, 1434)],
    "唐朝": [("安北都护府", 647, 682)],
    "西晋": [("西域长史府", 285, 316)],
    "蜀汉": [("蜀汉（川西）", 221, 280)],
}


def extend_line(coords, dist=60.0):
    pts = [tuple(map(float, p)) for p in coords]
    x0, y0 = pts[0]; x1, y1 = pts[1]
    dx, dy = x0 - x1, y0 - y1
    L = math.hypot(dx, dy) or 1.0
    pts[0] = (x0 + dx / L * dist, y0 + dy / L * dist)
    x0, y0 = pts[-1]; x1, y1 = pts[-2]
    dx, dy = x0 - x1, y0 - y1
    L = math.hypot(dx, dy) or 1.0
    pts[-1] = (x0 + dx / L * dist, y0 + dy / L * dist)
    return pts


def split_piece(geom, line_coords, test_point):
    line = LineString(extend_line(line_coords))
    try:
        parts = split(geom, line)
    except Exception:
        return None
    pt = Point(test_point)
    geoms = list(parts.geoms) if hasattr(parts, "geoms") else [parts]
    for g in geoms:
        if g.contains(pt) or g.intersects(pt):
            return g
    geoms = [g for g in geoms if not g.is_empty]
    return max(geoms, key=lambda g: g.area) if geoms else None


def clean(geom):
    if geom is None or geom.is_empty:
        return None
    try:
        g = make_valid(geom)
    except Exception:
        g = geom
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
        if not parts:
            return None
        return unary_union(parts)
    return g if g.geom_type in ("Polygon", "MultiPolygon") else None


def clip_lon(geom, value, keep):
    minx, miny, maxx, maxy = geom.bounds
    pad = 5.0
    if keep == "le":
        box = Polygon([(minx - pad, miny - pad), (value, miny - pad),
                       (value, maxy + pad), (minx - pad, maxy + pad)])
    else:
        box = Polygon([(value, miny - pad), (maxx + pad, miny - pad),
                       (maxx + pad, maxy + pad), (value, maxy + pad)])
    return geom.intersection(box)


def drop_small(geom, min_area=0.5):
    if geom is None or geom.is_empty:
        return geom
    if geom.geom_type == "GeometryCollection":
        parts = [p for p in geom.geoms
                 if p.geom_type in ("Polygon", "MultiPolygon") and p.area >= min_area]
        return unary_union(parts) if parts else geom
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    keep = [p for p in polys if p.area >= min_area]
    return unary_union(keep) if keep else geom


def _load_provinces():
    with open(DATA, encoding="utf-8") as f:
        feats = {ft["properties"].get("name"): ft["geometry"]
                 for ft in json.load(f)["features"]}

    def to_shapely(geom):
        if geom is None:
            return None
        if geom["type"] == "Polygon":
            return Polygon(geom["coordinates"][0])
        return MultiPolygon([Polygon(p[0]) for p in geom["coordinates"]])

    prov = {}
    for name, g in feats.items():
        s = to_shapely(g)
        if s is not None and not s.is_empty:
            prov[name] = s
    return prov


def build_three_kingdoms():
    """Three Kingdoms regions: 魏 (north), 蜀 (southwest), 吴 (southeast).

    Ported from draw_style_frame_3d_v10.py. Taiwan uncoloured. Wei clipped
    south of the Great Wall. Tiny pieces (< 0.5 deg^2) dropped.
    Returns {"魏": geom, "蜀": geom, "吴": geom}.
    """
    PROV = _load_provinces()

    def add_whole(out, names):
        for n in names:
            if n in PROV:
                out.append(PROV[n])

    WEI, SHU, WU = [], [], []
    add_whole(WEI, ["北京市", "天津市", "河北省", "山西省", "山东省", "河南省",
                    "甘肃省", "宁夏回族自治区"])
    add_whole(SHU, ["云南省", "重庆市"])
    add_whole(WU, ["浙江省", "福建省", "江西省", "湖南省", "广东省",
                   "广西壮族自治区", "海南省"])
    for prov, wei_pt, wu_pt in [
            ("湖北省", (112.1, 32.0), (112.2, 30.3)),
            ("安徽省", (117.3, 31.9), (118.4, 31.3)),
            ("江苏省", (117.2, 34.2), (120.6, 31.3))]:
        g = PROV[prov]
        w = split_piece(g, YANGTZE, wei_pt)
        u = split_piece(g, YANGTZE, wu_pt)
        if w is not None:
            WEI.append(w)
        if u is not None:
            WU.append(u)
    g = PROV["陕西省"]
    w = split_piece(g, QINLING, (108.9, 34.3))
    s = split_piece(g, QINLING, (107.0, 33.1))
    if w is not None:
        WEI.append(w)
    if s is not None:
        SHU.append(s)
    g = PROV["贵州省"]
    # 2026-12-05 (user-feedback fix 1): Guizhou is split along the
    # Wuling ridge with half-plane polygons so the two sides tile
    # exactly. The old split_piece() approach fragmented the eastern
    # side (the Wuling polyline wiggles in longitude): it returned
    # only the 0.20 deg^2 fragment containing the test point and
    # dropped the 1.60 deg^2 黔东南 piece, leaving a bare seam
    # 221-280. The west half-polygon reproduces the old 蜀 piece
    # exactly (area diff 0.000000), so only 吴 gains territory.
    _wl = extend_line(WULING)
    _west = Polygon(_wl + [(60.0, 15.0), (60.0, 45.0)])
    _east = Polygon(_wl + [(140.0, 15.0), (140.0, 45.0)])
    s = clean(g.intersection(_west))
    u = clean(g.intersection(_east))
    if s is not None:
        SHU.append(s)
    if u is not None:
        WU.append(u)
    g = clip_lon(PROV["四川省"], 103.8, "ge")
    if g is not None and not g.is_empty:
        SHU.append(g)
    for prov, test_pt in [("辽宁省", (123.4, 41.8)), ("内蒙古自治区", (108.0, 39.0))]:
        g = PROV[prov]
        piece = clean(split_piece(g, GREAT_WALL, test_pt))
        if piece is not None and piece.area < 40:
            WEI.append(piece)

    KINGDOMS = {"魏": unary_union([clean(g) for g in WEI if clean(g) is not None]),
                "蜀": unary_union([clean(g) for g in SHU if clean(g) is not None]),
                "吴": unary_union([clean(g) for g in WU if clean(g) is not None])}
    _wall = extend_line(GREAT_WALL, 80.0)
    south_poly = Polygon(_wall + [(60.0, 15.0), (140.0, 15.0)])
    KINGDOMS["魏"] = KINGDOMS["魏"].intersection(south_poly)
    return {k: drop_small(g) for k, g in KINGDOMS.items()}


def build_shuhan_chuanxi():
    """川西高原 light member (2026-12-05 user-feedback fix 1): the part
    of Sichuan west of 103.8°E — 30.87 deg^2, outside 蜀汉's
    county-system territory (蜀汉's counties only reach 汶山郡,
    ~103.5°E; Ganzi/Aba was Qiang-Di tribal land with no counties),
    so the map showed bare terrain there 221-280. This is a VISUAL
    overlay only (map-only, X6 light-zone member of 蜀汉): it does not
    change 蜀汉's historical territory, and it tiles exactly with
    蜀汉's Sichuan piece (clipped at the same 103.8°E line) — no
    overlap, no gap."""
    PROV = _load_provinces()
    return clean(clip_lon(PROV["四川省"], 103.8, "le"))


def guizhou_east_of_wuling():
    """Guizhou east of the Wuling ridge (1.80 deg^2). The old
    split_piece() Guizhou split kept only the 0.20 deg^2 fragment
    containing the test point and dropped the other 1.60 deg^2, so
    build_polygons.py unions this piece back into 东吴's base and
    西晋's 280 change AFTER the overlay layers (the overlays restore
    the pre-fix file geometry for those versions, which carries the
    0.08 deg^2 南京南岸 fix for 吴 and the 12-03 audit additions for
    西晋 @280 — a plain overlay would revert the seam fix, and
    protecting the versions would drop those fixes; unioning this
    piece preserves everything). Idempotent: the fresh tm-only
    rebuild already contains this piece (build_three_kingdoms), so
    the union is a no-op there."""
    PROV = _load_provinces()
    g = PROV["贵州省"]
    _wl = extend_line(WULING)
    _east = Polygon(_wl + [(140.0, 15.0), (140.0, 45.0)])
    return clean(g.intersection(_east))


def _load_state_polygons():
    """state_polygons.json: {name, start, end, geometry (GeoJSON),
    changes: [{year, geometry}]} keyed by (name, start, end)."""
    from shapely.geometry import shape
    with open(os.path.join(BASE, "dataset", "state_polygons.json"),
              encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for s in data["states"]:
        g = shape(s["geometry"]) if s.get("geometry") else None
        ch = [(c["year"], shape(c["geometry"]))
              for c in s.get("changes", []) if c.get("geometry")]
        out[(s["name"], s["start"], s["end"])] = (g, ch)
    return out


# States that need their own map region in the 220-420 trial (i.e. every
# state active in 280-420 that is NOT shown via the three tiles
# 魏/蜀/吴）. (dataset_name, start, end, [change years to split into
# separate regions, one per territory version]). Change geometries are
# the FULL territory at that year (replacement, not delta) for every
# state in this range — the audit normalised all changes to
# full-replacement, so a change at year Y means "from Y the territory
# is this geometry". v17 (RULES.md §8 地图随时间连续变化）: the split
# list is EVERY change year in (220, 420] from the merged
# state_polygons.json, not a hand-picked few — v16 only split
# 前赵316 / 后赵329 / 前燕352 / 前秦370,383 / 后燕397 / 北魏397 and
# therefore froze e.g. 前秦 at its 370 shape through 383, 后秦 at its
# (wrong) 125.94 base, 前凉 at 225.28. The audit-merged file also
# corrected the bases (后秦 16.16, 前凉 50.16, 西燕 5.45, 桓楚
# 226.13, 成汉/前赵/前秦/后燕/后凉/北凉/西凉/北燕/夏/西燕/后秦
# gains), which this builder picks up automatically (it reads
# state_polygons.json at build time). 吐谷浑 has two dataset slices
# (313-663 and 329-589); only the 313 slice is used, the 329 slice
# is skipped to avoid double-painting. 西秦's 409 change is identical
# to its base (2.97 deg^2) and is skipped (a no-op: nothing moves).
# 北魏's 439 change is beyond the trial's end (420); its 397 change
# (v16: 68.70 deg^2, full territory after taking Later Yan) IS
# within the trial. 前凉's 324 change (225.28, Western Regions
# expansion) is in the data but the audit flags its year as
# unconfirmed (张骏西征 324-346, exact year undetermined) — the
# geometry is used as recorded, year as recorded. 北凉's 439 change
# is beyond the trial's end.
V5_STATE_REGIONS = [
    ("前仇池", 296, 371, []), ("前凉", 301, 376, [324]),
    ("前赵", 304, 329, [316, 323]), ("成汉", 304, 347, [314, 334]),
    ("宕昌", 307, 566, []), ("代国", 310, 376, []),
    ("吐谷浑", 313, 663, [329]), ("后赵", 319, 351, [329]),
    ("前燕", 337, 370, [352]), ("冉魏", 350, 352, []),
    ("段齐", 350, 356, []),
    ("前秦", 351, 394, [370, 371, 373, 376, 383]),
    ("后燕", 384, 407, [394, 397]), ("后秦", 384, 417, [405]),
    ("西燕", 384, 394, [386]), ("后仇池", 385, 443, []),
    ("西秦", 385, 431, []), ("北魏", 386, 534, [397]),
    ("后凉", 386, 403, [397, 400]), ("翟魏", 388, 392, []),
    ("北凉", 397, 439, [411]), ("南凉", 397, 414, []),
    ("南燕", 398, 410, []), ("西凉", 400, 421, [405]),
    ("柔然", 402, 555, []), ("桓楚", 403, 404, []),
    ("谯蜀", 405, 413, []), ("北燕", 407, 436, [410]),
    ("夏", 407, 431, [418]), ("于阗国", -232, 1006, []),
]


def build_three_kingdoms_extended():
    """v5 trial (220-420): the three Three Kingdoms tiles (identical to
    build_three_kingdoms — same shapes, so the 220-280 rendering is
    unchanged) PLUS one region per post-280 state from
    state_polygons.json, PLUS a 辽东 region (辽宁省） so 曹魏/西晋
    correctly include Liaodong from 238 (the v3 tile clips 魏 south of
    the Great Wall, i.e. without 辽宁）. States with territory changes
    get one region per version, keyed NAME_YEAR (e.g. 前秦_370); the
    config's control map activates each version only during its
    interval, so borders/labels stay correct. Returns a dict
    {region_key: shapely geometry}."""
    out = build_three_kingdoms()
    polys = _load_state_polygons()
    for name, start, end, splits in V5_STATE_REGIONS:
        base, changes = polys[(name, start, end)]
        ch_by_year = dict(changes)
        out[name] = clean(base)
        for y in splits:
            out[f"{name}_{y}"] = clean(ch_by_year[y])
    # 辽东: 辽宁省 polygon (from the province file). Controlled by
    # 魏 [238,265) and 西晋 [265,317); after 317 the specific
    # northern states (前燕/后燕/北燕） cover parts of it.
    prov = _load_provinces()
    out["辽东"] = clean(prov["辽宁省"])
    # 山东 (v16): 山东省 polygon. Held by 后燕 384-397 (in its base),
    # blank 397-398, 南燕 398-410, 东晋 410-420, 刘宋 420. 东晋/刘宋's
    # trial geometry is the 蜀/吴 tiles, which do not include 山东
    # (north of the Yangtze, in the 魏 tile's area, uncontrolled after
    # 317), so it gets its own region; the config controls it to
    # 东晋 [410,420) and 刘宋 [420,421). Without it 山东 is blank at
    # 420 even though 东晋/刘宋 held it (the v16 analogous-state fix).
    out["山东"] = clean(prov["山东省"])
    # v22 tile versions (RULES.md §8): the three tiles carved by the
    # states inside them, one region per carve set
    # (dataset/tile_versions_v22.json, generated by
    # gen_tile_versions_v22.py from the audit-merged + overlap-fixed
    # state_polygons.json). The config activates exactly one version
    # per tile per year; a state region overlapping a tile is cut out
    # of the tile, so no state's border is ever drawn on another
    # state's fill. 辽东/山东 need no versions (nothing overlaps them
    # while they are controlled).
    tv_path = os.path.join(BASE, "dataset", "tile_versions_v22.json")
    if os.path.exists(tv_path):
        from shapely.geometry import shape as _shape
        with open(tv_path, encoding="utf-8") as f:
            tv = json.load(f)
        for k, g in tv["regions"].items():
            s = clean(_shape(g))
            if s is not None and not s.is_empty:
                out[k] = s
    return {k: g for k, g in out.items() if g is not None and not g.is_empty}


def _fmt_band_year(y):
    """Band-label year: BCE years get a 前 prefix (never a minus
    sign — '夏朝 -2070--1600' is unreadable); CE years plain."""
    return f"前{-y}" if y < 0 else str(y)


# ------------------------------------------------------------------
# Full video (-2600..1912) builder
# ------------------------------------------------------------------
FULL_YEAR0 = -2600
FULL_YEAR1 = 1912
FULL_CLIP_END = FULL_YEAR1 + 1  # control uses half-open [s, e)

# States never drawn, however the data lists them:
# - 武周: CONTROL pair in overlap_plan_full.json — 武周 is 唐 under
#   another name (690-705 interregnum); FULL_SCOPE merges it into 唐.
# - 其他甲骨文所见方国（未定位）: no geometry by design (its merged
#   entry says "不应在地图上绘制"); skipped when its source geometry
#   is None.
FULL_EXCLUDED_KEYS = {"武周"}

# Control-span end overrides (half-open years), keyed by region key.
# A state's control span normally runs to its death year + 1 (the
# state is still drawn in its death year), but 梁（萧铣） must vanish
# from the map at 621, its death year: its 621 territory was absorbed
# by 唐 (the 9.64 sq deg residual fix, 2026-12-01), and with the span
# running to 622 the engine still lists it among the 621 frame's
# states and puts a stray "梁（萧铣）" leader label in the sea south
# of Guangdong. Ending the span at 621 removes it from the 621 frame
# entirely (map label and fill; it has no timeline band — it is
# map-only — and merged_states [617, 621] and the 620 frame are
# untouched: 620 is still inside [617, 621)). Added 2026-12-01.
CONTROL_END_OVERRIDES = {"梁（萧铣）_617": 621}

_FULL_VIDEO_CACHE = None


def _full_video_data():
    """Turn merged_states.json + state_polygons.json into the full
    video's regions/control/lanes. Cached per process (loading the
    185 MB polygon file takes ~12 s). Returns a dict with:
      regions: [region_key] in draw order (later wins the clip)
      geometries: {region_key: shapely geometry}
      control: {region_key: [[s, e, state], ...]} (half-open years)
      lanes: [[ [s, e, state, label], ... ], ...] (interval partition)
      stats / warnings: counts and every validation finding.
    Splice rule (merged_states.json builder_notes): each merged
    state's two slices are different years' extents — the period_02
    slice timeline governs years <= -476, the later slice governs
    >= -475 (governing geometry at -475 = its base or latest change
    <= -475); the later slice's earlier changes are ignored. The two
    bases are NEVER unioned. Two-interval states (费国/吐谷浑) are
    not drawn in their gap years. A version's geometry is a full
    replacement (a change at year Y means "from Y the territory is
    this geometry"), and a change whose geometry equals the current
    one is a no-op (e.g. 西秦 409 == base) and creates no region."""
    global _FULL_VIDEO_CACHE
    if _FULL_VIDEO_CACHE is not None:
        return _FULL_VIDEO_CACHE
    with open(os.path.join(BASE, "merged_states.json"),
              encoding="utf-8") as f:
        merged = json.load(f)
    polys = _load_state_polygons()
    warnings = []
    stats = {}

    def geom_key(source_key, version_year):
        return (tuple(source_key), version_year)

    # spans[(merged_key, geom_key)] = list of [s, e) control spans;
    # geoms[(merged_key, geom_key)] = geometry; first_start[...] = the
    # version's first span start (used for the region key).
    spans = {}
    geoms = {}
    first_start = {}
    n_noop = 0
    for st in merged["states"]:
        mkey = st["merged_key"]
        if mkey in FULL_EXCLUDED_KEYS:
            continue
        if not st.get("in_video_range"):
            continue
        name = st["name"]
        for use in st["polygons"]["use"]:
            src = tuple(use["source_key"])
            base, changes = polys.get(src, (None, []))
            if base is None and not changes:
                warnings.append(
                    f"{mkey}: no polygon entry for source {list(src)}")
                continue
            ch_by_year = dict(changes)
            ignored = set(use.get("changes_ignored", []))
            used = list(use.get("changes_used", []))
            a0, a1 = use["applies_to"]
            # inclusive dataset years -> half-open control years,
            # clipped to the video range.
            s0 = max(a0, FULL_YEAR0)
            e0 = min(a1 + 1, FULL_CLIP_END)
            if s0 >= e0:
                continue
            # Governing geometry at s0: the source entry's latest
            # change dated <= s0, excluding changes the merge agent
            # marked ignored; else the base. (For the later slice
            # this is the -476/-475 splice point; for 吐谷浑's
            # second interval it is change 329; for 越国's
            # carry-forward span it is change -476.)
            gov_year = None
            gov_geom = base
            for y in sorted(ch_by_year):
                if y <= s0 and y not in ignored:
                    gov_year, gov_geom = y, ch_by_year[y]
            if gov_geom is None:
                # No geometry at all for this span (e.g. the
                # unlocated oracle-bone polity): not drawn, by design.
                warnings.append(
                    f"{mkey}: no geometry for span {use['applies_to']} "
                    f"(source {list(src)}); not drawn")
                continue
            # Validation: changes_used dated <= s0 must agree with
            # the governing change; source changes inside (s0, e0)
            # must be accounted for (used or ignored).
            for y in used:
                if y <= s0 and y != gov_year:
                    warnings.append(
                        f"{mkey}: changes_used {y} <= span start {s0} "
                        f"but governing change is {gov_year}")
                if y >= e0:
                    warnings.append(
                        f"{mkey}: changes_used {y} at/after span end "
                        f"{e0} (no version created)")
            for y in sorted(ch_by_year):
                if s0 < y < e0 and y not in used and y not in ignored:
                    warnings.append(
                        f"{mkey}: source change {y} inside span "
                        f"[{s0}, {e0}) is neither used nor ignored")
            # Versions: the governing geometry, then one per used
            # change inside the span. A change equal to the current
            # geometry is a no-op and extends the current version.
            bounds = [s0] + sorted(y for y in used if s0 < y < e0)
            cur_geom = gov_geom
            cur_start = s0
            cur_gkey = geom_key(src, gov_year if gov_year is not None
                                else "base")

            def _same_geom(a, b):
                if a is b:
                    return True
                if a is None or b is None:
                    return False
                if abs(a.area - b.area) > 1e-9:
                    return False
                if a.bounds != b.bounds:
                    return False
                try:
                    return bool(a.equals(b))
                except Exception:
                    return False

            for y in bounds[1:]:
                ng = ch_by_year[y]
                if _same_geom(ng, cur_geom):
                    n_noop += 1
                    continue
                key = (mkey, cur_gkey)
                spans.setdefault(key, []).append([cur_start, y])
                geoms[key] = cur_geom
                first_start[key] = min(
                    first_start.get(key, cur_start), cur_start)
                cur_geom, cur_start = ng, y
                cur_gkey = geom_key(src, y)
            key = (mkey, cur_gkey)
            spans.setdefault(key, []).append([cur_start, e0])
            geoms[key] = cur_geom
            first_start[key] = min(
                first_start.get(key, cur_start), cur_start)
    stats["noop_changes_skipped"] = n_noop

    # Region keys + control (display name = merged name; the two
    # display-name collisions, 元 and 魏国, share a control name —
    # they never coexist, so labels stay correct per era).
    region_key = {}
    control = {}
    geometries = {}
    for (mkey, gkey), sp in spans.items():
        rk = f"{mkey}_{first_start[(mkey, gkey)]}"
        region_key[(mkey, gkey)] = rk
        g = clean(geoms[(mkey, gkey)])
        if g is None or g.is_empty:
            warnings.append(f"{mkey}: region {rk} has empty geometry")
            continue
        geometries[rk] = g
        name = next(s["name"] for s in merged["states"]
                    if s["merged_key"] == mkey)
        spans_out = [[s, e, name] for s, e in sorted(sp)]
        if rk in CONTROL_END_OVERRIDES:
            # Targeted end cut (see CONTROL_END_OVERRIDES): drop any
            # span at/after the cut and clip spans crossing it.
            cut = CONTROL_END_OVERRIDES[rk]
            spans_out = [[s, min(e, cut), name] for s, e, name in spans_out
                         if s < cut]
        control[rk] = spans_out
    stats["regions"] = len(geometries)
    stats["states_drawn"] = len({rk.rsplit("_", 1)[0]
                                 for rk in geometries})

    # ---- draw order from overlap_plan_full.json ----
    # Region-level topological order. A state-level order cannot
    # exist: the plan's winners are per (pair, era) and collapse
    # into a 130-state cycle at state level (A beats B in one era,
    # B beats C, C beats A — e.g. 西周/楚/秦). The plan's constraint
    # is per pair and per overlap year, and the engine's clip works
    # per region, so the constraint belongs on the REGIONS that
    # actually overlap in the pair's years: loser region -> winner
    # region (winner drawn later, so the clip leaves the winner's
    # territory visible). Regions that never overlap any other state
    # get no edges and sort by (state start, region start).
    # CLIP/SPECIAL/CARVE carry a winner in the plan. TRIAL_V22
    # pairs carry no winner ("v22 tile system authoritative"): the
    # winner is reconstructed from the trial config's region order
    # (tiles first, then state regions) — the state whose regions
    # sit later in that order wins, exactly as the trial rendered
    # it. CONTROL (唐朝||武周): 武周 is excluded above, no edge.
    with open(os.path.join(BASE, "overlap_plan_full.json"),
              encoding="utf-8") as f:
        plan = json.load(f)["pairs"]
    with open(os.path.join(BASE, "trial_threekingdoms_v22_config.json"),
              encoding="utf-8") as f:
        trial_cfg = json.load(f)
    trial_regions = trial_cfg["regions"]
    trial_ctrl = trial_cfg["control"]
    trial_idx = {r: i for i, r in enumerate(trial_regions)}
    trial_state_regions = {}
    for r, ents in trial_ctrl.items():
        for (_s, _e, st) in ents:
            trial_state_regions.setdefault(st, []).append(trial_idx[r])
    by_name = {}
    for s in merged["states"]:
        by_name.setdefault(s["name"], []).append(s)

    def pick_state(name, years):
        cands = by_name.get(name, [])
        if len(cands) == 1:
            return cands[0]
        ys, ye = min(years), max(years)
        hit = [c for c in cands
               if any(a <= ye and b >= ys for a, b in c["intervals"])]
        return hit[0] if len(hit) == 1 else None

    # Regions per merged state (region key -> merged_key).
    regions_of = {}
    for rk in geometries:
        regions_of.setdefault(rk.rsplit("_", 1)[0], []).append(rk)
    state_start = {s["merged_key"]: s["start"] for s in merged["states"]}

    def covered_years(rk, years):
        """The pair's overlap years during which this region is
        actually on screen (its control span contains the year)."""
        spans = control.get(rk, [])
        return {y for y in years
                if any(s <= y < e for s, e, _n in spans)}

    edges = set()
    edge_area = {}
    n_edges_by_kind = {}
    for _k, p in plan.items():
        tr = p["treatment"]
        if tr == "CONTROL":
            continue
        a, b = p["states"]
        years = p.get("years") or [p.get("max_year")]
        sa = pick_state(a, years)
        sb = pick_state(b, years)
        if sa is None or sb is None:
            warnings.append(f"overlap {_k}: cannot disambiguate "
                            f"state for draw order")
            continue
        wname = p.get("winner")
        if wname is None:
            # TRIAL_V22: winner = the state whose trial regions sit
            # later in the trial config's draw order.
            ia = max(trial_state_regions.get(a, [-1]))
            ib = max(trial_state_regions.get(b, [-1]))
            wname = a if ia > ib else b
        if wname == a:
            win_key, lose_key = sa["merged_key"], sb["merged_key"]
        elif wname == b:
            win_key, lose_key = sb["merged_key"], sa["merged_key"]
        else:
            warnings.append(f"overlap {_k}: winner {wname} not in pair")
            continue
        n_edges_by_kind[tr] = n_edges_by_kind.get(tr, 0) + 1
        # An edge (loser region -> winner region) is only needed
        # when the two regions are on screen in the SAME year
        # (the engine's clip only fires for co-visible regions) and
        # their geometries intersect. Requiring a shared year is
        # what keeps era-specific winners from forming cycles: 魏
        # beats 赵 in one era and 秦 beats 魏 in another, but those
        # regions never coexist, so they need no order between them.
        cov_lose = {rl: covered_years(rl, years)
                    for rl in regions_of.get(lose_key, ())}
        cov_win = {rw: covered_years(rw, years)
                   for rw in regions_of.get(win_key, ())}
        for rl, yl in cov_lose.items():
            if not yl:
                continue
            gb = geometries[rl].bounds
            for rw, yw in cov_win.items():
                if not (yl & yw):
                    continue
                gw = geometries[rw]
                wb = gw.bounds
                if (wb[2] < gb[0] or wb[0] > gb[2]
                        or wb[3] < gb[1] or wb[1] > gb[3]):
                    continue
                if not gw.intersects(geometries[rl]):
                    continue
                edges.add((rl, rw))
                edge_area[(rl, rw)] = max(
                    edge_area.get((rl, rw), 0), p.get("max_area", 0))
    stats["draw_order_edges"] = len(edges)
    stats["draw_order_edges_by_kind"] = n_edges_by_kind

    # Topological order (Kahn) over regions, ties broken by
    # (state start, region start, key) for determinism. A residual
    # cycle (two region-pairs constraining each other both ways) is
    # broken by dropping its smallest-area edge and reported.
    import heapq
    adj = {rk: set() for rk in geometries}
    indeg = {rk: 0 for rk in geometries}
    for lo, wi in edges:
        if wi not in adj[lo]:
            adj[lo].add(wi)
            indeg[wi] += 1

    def region_sort_key(rk):
        mkey = rk.rsplit("_", 1)[0]
        return (state_start.get(mkey, FULL_YEAR0),
                int(rk.rsplit("_", 1)[1]), rk)

    heap = [region_sort_key(rk) for rk in geometries if indeg[rk] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        _s, _v, rk = heapq.heappop(heap)
        order.append(rk)
        for m in sorted(adj[rk], key=region_sort_key):
            indeg[m] -= 1
            if indeg[m] == 0:
                heapq.heappush(heap, region_sort_key(m))
    if len(order) < len(geometries):
        # Break cycles by dropping the smallest-area edge among the
        # edges internal to the remaining set, then continue.
        remaining = set(geometries) - set(order)
        dropped = 0
        while remaining:
            internal = [(edge_area.get((lo, wi), 0), lo, wi)
                        for lo, wi in edges
                        if lo in remaining and wi in remaining]
            if not internal:
                order.extend(sorted(remaining, key=region_sort_key))
                remaining = set()
                break
            internal.sort()
            _a, lo, wi = internal[0]
            adj[lo].discard(wi)
            edges.discard((lo, wi))
            dropped += 1
            indeg[wi] -= 1
            # Resume Kahn from the newly freed nodes.
            heap = [region_sort_key(rk) for rk in remaining
                    if indeg[rk] == 0]
            heapq.heapify(heap)
            while heap:
                _s, _v, rk = heapq.heappop(heap)
                order.append(rk)
                remaining.discard(rk)
                for m in sorted(adj[rk], key=region_sort_key):
                    indeg[m] -= 1
                    if indeg[m] == 0 and m in remaining:
                        heapq.heappush(heap, region_sort_key(m))
        stats["draw_order_cycles_broken"] = dropped
        warnings.append(f"DRAW-ORDER: {dropped} smallest-area edge(s) "
                        f"dropped to break region-level cycles")
    stats["regions_in_draw_order"] = len(order)
    regions = order

    # ---- lanes: interval partition of the 51 banded states ----
    # (52 important minus 东周, the container dynasty: no band, no
    # panel, no key fill — RULES.md §5 / FULL_PERIOD_TITLES.md.)
    # The engine stacks bands by founding-centroid latitude at
    # runtime (pure latitude order, decided 304 ruling, no
    # override); lanes only define spans, labels and key states.
    # 2026-12-05 (user): the 6 early vassals (齐楚燕宋晋秦) have
    # timeline bands starting at their enfeoffment (齐/燕 -1046,
    # 楚 -1042, 宋 -1040, 晋 -1033, 秦 -900) — the 2026-12-03
    # LANE_START_OVERRIDE that forced all six bands to start at
    # -770 is deleted. Their MAP status is unchanged: during
    # Western Zhou (1046-771) they stay map-only (light-zone fill
    # in their host 西周's hue, smallest labels) — map key-ness is
    # no longer derived from the lane span; see
    # MAP_KEY_START_OVERRIDE (gen_full_config.py) and
    # timeline_engine._key_states_at. 韩国/赵国/魏国 start at
    # -403 (Three Families Divide Jin).
    imp = [s for s in merged["states"]
           if s["kind"] == "important" and s.get("in_video_range")
           and s["name"] != "东周"]
    imp.sort(key=lambda s: (s["start"], s["name"]))
    lanes = []
    lane_end = []
    for s in imp:
        lane_start = s["start"]
        label = (f"{s['name']} {_fmt_band_year(lane_start)}-"
                 f"{_fmt_band_year(s['end'])}")
        placed = False
        for li, end in enumerate(lane_end):
            if end <= lane_start:
                lanes[li].append([lane_start, s["end"], s["name"], label])
                lane_end[li] = s["end"]
                placed = True
                break
        if not placed:
            lanes.append([[lane_start, s["end"], s["name"], label]])
            lane_end.append(s["end"])
    stats["lanes"] = len(lanes)
    # Max concurrent important states. Counted on the BAND spans
    # (lane starts), not the state intervals. 2026-12-05: the 6
    # early vassals' bands now start at enfeoffment, so the peak
    # is 9 at -403 (the boundary year: 晋 ends -403 just as 韩国/
    # 赵国/魏国 start, counted inclusively) and 8 through
    # -402..-286 (齐燕楚宋秦 + 韩国赵国魏国); under the old -770
    # override the same count also peaked at -403 — the old "5 in
    # 386-393" comment was stale.
    max_conc = 0
    for y in range(FULL_YEAR0, FULL_YEAR1 + 1):
        alive = sum(1 for s in imp
                    if s["start"] <= y <= s["end"])
        max_conc = max(max_conc, alive)
    stats["max_concurrent_important"] = max_conc

    out = {"regions": regions, "geometries": geometries,
           "control": control, "lanes": lanes,
           "stats": stats, "warnings": warnings}
    _FULL_VIDEO_CACHE = out
    return out


def build_full_video():
    """BUILDERS entry: {region_key: shapely geometry} for -2600..1912."""
    return dict(_full_video_data()["geometries"])


def full_video_tables():
    """(regions, control, lanes, stats, warnings) for the config
    generator. See _full_video_data for the design."""
    d = _full_video_data()
    return (d["regions"], d["control"], d["lanes"],
            d["stats"], d["warnings"])


BUILDERS = {
    "three_kingdoms": build_three_kingdoms,
    "three_kingdoms_extended": build_three_kingdoms_extended,
    "full_video": build_full_video,
}
