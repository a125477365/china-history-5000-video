#!/usr/bin/env python3
"""Generate trial_threekingdoms_v5_config.json (220-420, sliding timeline).

Lanes: one per dataset region (北/东北/西北/西南/东南）, 5 lanes.
Band labels: a label is kept only if (a) its segment is wide enough
for the 24px strip font, (b) it does not collide with a label already
placed in the same lane, and (c) the state has not already been
labelled in a higher lane (dedup: each state labelled ONCE). States
whose labels do not fit/collide still get a coloured band, just no
text. Years in labels are clipped to the trial range [220,420].
"""
import json, os
from PIL import ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
Y0, Y1 = 220, 420
YEAR_PX = 10

F_STRIP = ImageFont.truetype(
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 24, index=2)


def label_w(s):
    return F_STRIP.getlength(s)


COLORS = {
    # v3/v4 colours, unchanged
    "东汉": [184, 147, 46], "魏": [47, 125, 225], "蜀": [58, 160, 80],
    "吴": [220, 70, 70], "西晋": [212, 160, 23],
    # 220-420 states
    "东晋": [232, 190, 50], "刘宋": [170, 60, 140],
    "前赵": [90, 90, 200], "后赵": [120, 60, 180],
    "前秦": [200, 120, 40], "前燕": [40, 160, 160],
    "后燕": [30, 130, 190], "北燕": [60, 100, 160],
    "北魏": [80, 80, 80], "前凉": [200, 150, 60],
    "代国": [150, 150, 150], "成汉": [60, 180, 120],
    "前仇池": [140, 110, 80], "宕昌": [160, 130, 100],
    "吐谷浑": [190, 170, 90], "冉魏": [220, 100, 100],
    "段齐": [200, 80, 120], "西燕": [180, 90, 60],
    "后秦": [140, 80, 160], "后仇池": [120, 100, 70],
    "西秦": [100, 140, 80], "后凉": [210, 140, 80],
    "翟魏": [230, 120, 120], "北凉": [70, 170, 190],
    "南凉": [90, 190, 150], "南燕": [150, 70, 110],
    "西凉": [220, 170, 90], "柔然": [110, 110, 140],
    "桓楚": [190, 60, 90], "谯蜀": [70, 200, 140],
    "夏": [160, 50, 50], "于阗国": [210, 190, 120],
}

# --- lanes: (start, end_exclusive, state, label_text_or_None) ---
# label text is filled in by the collision pass below; None here means
# "no label by design" (state already labelled in a higher lane, or a
# partial-span segment whose full label lives in another lane).
LANES_RAW = [
    # Lane 0: 北
    [(220, 265, "魏", "魏 220-265"),
     (265, 317, "西晋", "西晋 265-316"),
     (304, 329, "前赵", "前赵 304-329"),
     (310, 376, "代国", "代国 310-376"),
     (319, 351, "后赵", "后赵 319-351"),
     (350, 352, "冉魏", "冉魏 350-352"),
     (350, 356, "段齐", "段齐 350-356"),
     (351, 394, "前秦", "前秦 351-394"),
     (384, 394, "西燕", "西燕 384-394"),
     (384, 417, "后秦", "后秦 384-417"),
     (386, 421, "北魏", "北魏 386-420"),
     (388, 392, "翟魏", "翟魏 388-392"),
     (398, 410, "南燕", "南燕 398-410"),
     (402, 421, "柔然", "柔然 402-420"),
     (407, 421, "夏", "夏 407-420")],
    # Lane 1: 东北
    [(337, 370, "前燕", "前燕 337-370"),
     (384, 407, "后燕", "后燕 384-407"),
     (407, 421, "北燕", "北燕 407-420")],
    # Lane 2: 西北
    [(220, 421, "于阗国", "于阗国 220-420"),
     (296, 371, "前仇池", "前仇池 296-371"),
     (301, 376, "前凉", "前凉 301-376"),
     (307, 421, "宕昌", "宕昌 307-420"),
     (313, 421, "吐谷浑", "吐谷浑 313-420"),
     (385, 421, "后仇池", "后仇池 385-420"),
     (385, 421, "西秦", "西秦 385-420"),
     (386, 403, "后凉", "后凉 386-403"),
     (397, 421, "北凉", "北凉 397-420"),
     (397, 414, "南凉", "南凉 397-414"),
     (400, 421, "西凉", "西凉 400-420")],
    # Lane 3: 西南 (蜀 area). 魏/西晋 segments mirror v3 (label None:
    # already labelled in lane 0). 东晋's segment here is partial
    # [347,421); its full-span label lives in lane 4, so None here.
    [(221, 263, "蜀", "蜀 221-263"),
     (263, 265, "魏", None),
     (265, 317, "西晋", None),
     (304, 347, "成汉", "成汉 304-347"),
     (347, 421, "东晋", None),
     (405, 413, "谯蜀", "谯蜀 405-413")],
    # Lane 4: 东南 (吴 area)
    [(229, 280, "吴", "吴 229-280"),
     (280, 317, "西晋", None),
     (317, 421, "东晋", "东晋 317-420"),
     (403, 404, "桓楚", "桓楚 403-404"),
     (420, 421, "刘宋", "刘宋 420")],
]


def build_lanes():
    """Apply the label rules: width fit + no collision in the lane +
    each state labelled once (topmost lane wins). Bands stay in
    chronological order (later states paint on top where they
    overlap); LABELS are assigned in a separate pass ordered by
    importance, so a major state (后赵/北魏） is not crowded out by a
    minor state (代国） that merely starts earlier. Major states are
    the ones in the events plus the main regional powers."""
    MAJOR = {"魏", "蜀", "吴", "西晋", "东晋", "刘宋",
             "前赵", "后赵", "前秦", "北魏", "前燕", "后燕",
             "前凉", "成汉"}
    labelled = set()
    lanes = []
    for lane in LANES_RAW:
        # bands: chronological order (painting order, unchanged)
        segs = [[s, e, st, None] for s, e, st, _ in lane]
        # label assignment: major states first, then by width desc
        order = sorted(
            range(len(lane)),
            key=lambda i: (0 if lane[i][2] in MAJOR else 1,
                           -(lane[i][1] - lane[i][0]), lane[i][0]))
        placed = []  # (x0, x1) strip-pixel intervals of placed labels
        for i in order:
            s, e, state, text = lane[i]
            if text is None or state in labelled:
                continue
            tw = label_w(text)
            seg_w = (e - s) * YEAR_PX
            if seg_w < tw + 8:
                continue
            cx = (s + e) / 2 * YEAR_PX  # strip coords (year0=0)
            lx0, lx1 = cx - tw / 2 - 4, cx + tw / 2 + 4
            if all(lx1 < p0 or lx0 > p1 for p0, p1 in placed):
                segs[i][3] = text
                placed.append((lx0, lx1))
                labelled.add(state)
        lanes.append(segs)
    return lanes, labelled


def main():
    lanes, labelled = build_lanes()
    print("labelled states:", sorted(labelled))
    for i, lane in enumerate(lanes):
        nolab = [f"{st} {s}-{e-1}" for s, e, st, lab in lane if lab is None]
        print(f"lane {i}: unlabeled bands: {nolab}")

    # --- control map: region -> [[start, end_exclusive, state]] ---
    control = {
        # tiles (v3 geometry, v3 control for 220-280, extended)
        # NOTE: when a new state starts in the same year the old one
        # ends (东晋 ends 420, 刘宋 starts 420), the NEW state takes
        # over at that year — so 东晋 is [317,420), 刘宋 [420,421),
        # not 东晋 [317,421). (v5 fix: the first render showed 东晋
        # still ruling the south at 420.)
        "魏": [[220, 265, "魏"], [265, 317, "西晋"]],
        "蜀": [[220, 221, "东汉"], [221, 263, "蜀"], [263, 265, "魏"],
               [265, 317, "西晋"], [317, 420, "东晋"], [420, 421, "刘宋"]],
        "吴": [[220, 229, "东汉"], [229, 280, "吴"], [280, 317, "西晋"],
               [317, 420, "东晋"], [420, 421, "刘宋"]],
        "辽东": [[238, 265, "魏"], [265, 317, "西晋"]],
        # state regions (change-split versions get their own region)
        "前仇池": [[296, 371, "前仇池"]],
        "前凉": [[301, 376, "前凉"]],
        "前赵": [[304, 316, "前赵"]],
        "前赵_316": [[316, 329, "前赵"]],
        "成汉": [[304, 347, "成汉"]],
        "宕昌": [[307, 421, "宕昌"]],
        "代国": [[310, 376, "代国"]],
        "吐谷浑": [[313, 421, "吐谷浑"]],
        "后赵": [[319, 329, "后赵"]],
        "后赵_329": [[329, 351, "后赵"]],
        "前燕": [[337, 352, "前燕"]],
        "前燕_352": [[352, 370, "前燕"]],
        "冉魏": [[350, 352, "冉魏"]],
        "段齐": [[350, 356, "段齐"]],
        "前秦": [[351, 370, "前秦"]],
        # 前秦 383 change is the POST-collapse territory (淝水之战
        # was fought while 前秦 was still the unified north, 370
        # geometry 189 deg^2; the collapse followed the battle late
        # in 383). So the 370 geometry runs through 383 and the 383
        # geometry takes over from 384.
        "前秦_370": [[370, 384, "前秦"]],
        "前秦_383": [[384, 394, "前秦"]],
        "后燕": [[384, 397, "后燕"]],
        "后燕_397": [[397, 407, "后燕"]],
        "后秦": [[384, 417, "后秦"]],
        "西燕": [[384, 394, "西燕"]],
        "后仇池": [[385, 421, "后仇池"]],
        "西秦": [[385, 421, "西秦"]],
        "北魏": [[386, 421, "北魏"]],
        "后凉": [[386, 403, "后凉"]],
        "翟魏": [[388, 392, "翟魏"]],
        "北凉": [[397, 421, "北凉"]],
        "南凉": [[397, 414, "南凉"]],
        "南燕": [[398, 410, "南燕"]],
        "西凉": [[400, 421, "西凉"]],
        "柔然": [[402, 421, "柔然"]],
        "桓楚": [[403, 404, "桓楚"]],
        "谯蜀": [[405, 413, "谯蜀"]],
        "北燕": [[407, 421, "北燕"]],
        "夏": [[407, 421, "夏"]],
        "于阗国": [[220, 421, "于阗国"]],
    }
    # regions: tiles first (painted as background), then state regions
    regions = ["魏", "蜀", "吴", "辽东"] + [r for r in control if r not in
                                           ("魏", "蜀", "吴", "辽东")]

    events = [
        {"year": 220, "lines": ["公元220年", "曹丕建立魏"],
         "highlight_states": ["魏"]},
        {"year": 221, "lines": ["公元221年", "刘备建立蜀汉"],
         "highlight_states": ["蜀"]},
        {"year": 229, "lines": ["公元229年", "孙权建立东吴"],
         "highlight_states": ["吴"]},
        {"year": 263, "lines": ["公元263年", "魏灭蜀汉"],
         "highlight_states": ["魏"]},
        {"year": 265, "lines": ["公元265年", "司马炎建立西晋"],
         "highlight_states": ["西晋"]},
        {"year": 280, "lines": ["公元280年", "西晋灭吴，天下统一"],
         "highlight_states": ["西晋"]},
        {"year": 311, "lines": ["公元311年", "洛阳陷落，西晋危"],
         "highlight_states": ["西晋"]},
        {"year": 316, "lines": ["公元316年", "西晋灭亡"],
         "highlight_states": ["西晋"]},
        {"year": 317, "lines": ["公元317年", "司马睿建立东晋"],
         "highlight_states": ["东晋"]},
        {"year": 383, "lines": ["公元383年", "淝水之战，东晋胜前秦"],
         "highlight_states": ["东晋", "前秦"]},
        {"year": 420, "lines": ["公元420年", "刘裕建立刘宋，东晋亡"],
         "highlight_states": ["刘宋"]},
    ]
    segments = [
        {"start": 220, "end": 221, "event_year": 220, "rulers": "魏"},
        {"start": 221, "end": 229, "event_year": 221, "rulers": "蜀"},
        {"start": 229, "end": 263, "event_year": 229, "rulers": "吴"},
        {"start": 263, "end": 265, "event_year": 263, "rulers": "魏"},
        {"start": 265, "end": 280, "event_year": 265, "rulers": "西晋"},
        {"start": 280, "end": 311, "event_year": 280, "rulers": "西晋"},
        {"start": 311, "end": 316, "event_year": 311, "rulers": "西晋"},
        {"start": 316, "end": 317, "event_year": 316, "rulers": "西晋"},
        {"start": 317, "end": 383, "event_year": 317, "rulers": "东晋"},
        {"start": 383, "end": 420, "event_year": 383, "rulers": "东晋"},
    ]
    cfg = {
        "name": "trial_threekingdoms_v5",
        "title": "三国两晋时期中国地图",
        "year_start": Y0, "year_end": Y1, "fps": 24,
        "territory_builder": "three_kingdoms_extended",
        "regions": regions,
        "control": control,
        "lanes": lanes,
        "colors": COLORS,
        "events": events,
        "segments": segments,
        "segment_frames": 96,
        "final_hold": {"event_year": 420, "frames": 96, "rulers": "刘宋"},
        "polygon_alpha": 150,
        "sliding_timeline": True, "year_px": YEAR_PX,
        "triangle_x": 960, "strip_pad": 100,
        "axis_tick_step": 10, "axis_label_step": 20,
        "rulers_file": "trial_rulers.json",
        "output": "trial_threekingdoms_v5.mp4",
        "preview": "trial_threekingdoms_v5_preview.mp4",
        # middle sample at 320: inside the 310-331 window where the
        # 2000px strip fully spans the 1800px timeline area.
        "sample_frames": {"start": 220, "middle": 320, "end": 420},
    }
    with open(os.path.join(BASE, "trial_threekingdoms_v5_config.json"),
              "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    print("wrote trial_threekingdoms_v5_config.json")
    print("regions:", len(regions), "events:", len(events),
          "segments:", len(segments),
          "frames:", len(segments) * 96 + 96)


if __name__ == "__main__":
    main()
