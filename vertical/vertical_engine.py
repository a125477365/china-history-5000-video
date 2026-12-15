#!/usr/bin/env python3
"""Vertical (1080x1920) renderer for the China 5000-year history video.

Reuses the original horizontal engine (timeline_engine.py) without
modifying it:
  - map fills/borders/label placements come from Engine internals in
    the original 1920x1080 coordinate system, then a camera crop
    (dynamic zoom on the highlighted states) maps them into the
    vertical map viewport; label draw commands are re-drawn at final
    size so text stays sharp;
  - the timeline strip is precomputed by the engine with patched
    geometry constants (bands 360px tall instead of 120px), keeping
    the dynamic chunked year scale, container bands, stack order,
    colours and label rules;
  - ruler panels, period titles, event text, quote subtitles and
    segment timing are the original data, re-laid-out vertically.

Layout (1080x1920, v2 per user 2026-12-10):
  map        y 0..980     period title + event text top, small centred
                          year above quote subtitle at map bottom,
                          locator mini-map avoiding highlight labels
  timeline   y 996..1448  bands 996..1356, axis 1368, tick labels
  rulers     y 1456..1896 header + adaptive columns, small bottom margin
  (no bottom watermark / safe-zone blank)
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("NOTO_FONT_DIR", os.path.join(ROOT, "fonts"))
sys.path.insert(0, PROJ)

import timeline_engine as te
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

# --- patched timeline geometry (before Engine() precomputes strip) ---
te.TY0, te.TY1 = 0, 330          # band stack height 360 (was 120)
te.AXIS_Y = 342
te.CONTAINER_NAME_H = 36
te.CONTAINER_RIM = 8
te.DEPTH = 0

# No ruler panels on the map in vertical layout -> no panel exclusion
# zones for label placement (panels live below the timeline now).
te.Engine._panel_worst_zones = lambda self, year, d=None: []
te.Engine._ruler_panel_boxes = lambda self, year, d=None: []


_TL_SEEN = {}


def _band_label_font_v(d, text, w, h, margin=8):
    """Band label font (cap 32, min 16) with vertical-layout dedupe:
    the engine labels EVERY segment piece, which repeats the same
    name many times across a 1080px viewport. Track, per label text,
    the cumulative piece width since it was last drawn; redraw only
    after ~760px so a name stays findable while sliding but does not
    repeat every piece. Full-label attempts advance the counter;
    bare-name attempts for a recently labelled state are suppressed
    (the state name is a prefix of its full label)."""
    is_full = (" " in text and any(ch.isdigit() for ch in text))
    if is_full:
        since = _TL_SEEN.get(text, 10 ** 9)
        _TL_SEEN[text] = since + w
        if since < 760:
            return None, None
    else:
        for full, since in _TL_SEEN.items():
            if full.startswith(text + " ") and since < 760:
                return None, None
    fsize = min(int(h) - 4, 32)
    if fsize < 16:
        return None, None
    f = te.label_font(fsize)
    tw = d.textlength(text, font=f)
    while tw > w - margin and fsize > 16:
        fsize -= 1
        f = te.label_font(fsize)
        tw = d.textlength(text, font=f)
    if tw > w - margin:
        return None, None
    if is_full:
        _TL_SEEN[text] = 0
    return f, tw


te._band_label_font = _band_label_font_v
# no stacked vertical bare names in vertical layout (clutter)
te._vertical_bare_geom = lambda d, st, w, h: (None, None, None)

VW, VH = 1080, 1920
MAP_H = 980
MAP_ASPECT = VW / MAP_H            # 1.1020
TL_Y = 986                         # timeline bands top
TL_H = 330
AXIS_Y_V = TL_Y + 342              # 1338
MON_Y = 1382
MON_H = 514                        # to 1896, 24px bottom margin
SAFE_Y = 1896
EXT_Y = 180                        # original frame offset in the
EXT_H = 1440                       # extended terrain canvas (1920x1440)
GOLD = (255, 179, 0, 255)
FULL_CROP_W = 1388.0               # full-China view (lon ~72.3..136.7)
MIN_CROP_W = 950.0                 # zoom cap ~1.46x vs full view
CAM_TRANS_FRAMES = 19              # ~0.8 s at 24 fps

# multi-state segments: quote speaker -> ruler panel state
SPEAKER_PANEL = {
    "周武王": "西周", "燕昭王": "燕国", "齐宣王": "齐国",
    "赵武灵王": "赵国", "韩昭侯": "韩国", "魏惠王": "魏国",
    "刘邦": "汉", "项羽": "西楚",
}


def load_engine():
    with open(os.path.join(PROJ, "full_video_v1_config.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    eng = te.Engine(cfg)
    te.TY0 = 860  # zoom-shake mask clip: only above original timeline
    return eng, cfg


def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class VerticalRenderer:
    def __init__(self, eng, cfg):
        self.eng = eng
        self.cfg = cfg
        self.events = {e["year"]: e for e in cfg["events"]}
        self._cam_cache = {}
        self._bg = self._make_background()
        # extended terrain canvas: original frame sits at y=EXT_Y,
        # extra terrain north/south lets the taller map viewport keep
        # the full-China width without cropping Xinjiang / Northeast
        ext = Image.open(os.path.join(
            PROJ, "ne_extended_base.png")).convert("RGB")
        ext = ImageEnhance.Color(ext).enhance(1.45)
        ext = ImageEnhance.Contrast(ext).enhance(1.20)
        b = cfg.get("base_brightness", 1.0)
        if b != 1.0:
            ext = ImageEnhance.Brightness(ext).enhance(b)
        self._ext_base = ext.resize((te.W, EXT_H),
                                    Image.LANCZOS).convert("RGBA")
        # locator thumbnail from the terrain base
        thumb = eng.base.convert("RGB").resize((220, 124), Image.LANCZOS)
        thumb = ImageEnhance.Brightness(thumb).enhance(0.75)
        self._locator = thumb.convert("RGBA")

    # ---------- background ----------
    def _make_background(self):
        bg = Image.new("RGB", (VW, VH), (16, 13, 10))
        d = ImageDraw.Draw(bg)
        for y in range(VH):
            t = y / VH
            r = int(26 - 16 * t)
            g = int(21 - 13 * t)
            b = int(15 - 9 * t)
            d.line([(0, y), (VW, y)], fill=(r, g, b))
        # section panels
        d.rectangle([0, 988, VW, MON_Y - 8], fill=(24, 19, 14))
        d.rectangle([0, MON_Y - 8, VW, VH], fill=(20, 16, 12))
        for y in (MAP_H, 988, MON_Y - 8):
            d.line([(0, y), (VW, y)], fill=(150, 110, 40), width=2)
        return bg.convert("RGBA")

    # ---------- camera ----------
    def camera_target(self, seg_idx):
        """(cx, cy, crop_w) in original 1920x1080 coords for a segment
        (1-based). Full-China view when the highlighted territory is
        large; otherwise fit its bbox with context, zoom capped."""
        if seg_idx in self._cam_cache:
            return self._cam_cache[seg_idx]
        seg = self.cfg["segments"][seg_idx - 1]
        ev = self.events[seg["event_year"]]
        hl = ev.get("highlight_states") or []
        year = float(seg["start"])
        by_state, vis_geoms, _m, _k, _c = self.eng._get_vis_data(
            year, frozenset(hl) if hl else None)
        bounds = None
        for st in hl:
            g = vis_geoms.get(st) if vis_geoms else None
            if g is None or g.is_empty:
                continue
            b = g.bounds  # lon/lat
            bounds = b if bounds is None else (
                min(bounds[0], b[0]), min(bounds[1], b[1]),
                max(bounds[2], b[2]), max(bounds[3], b[3]))
        if bounds is None:
            cam = (960.0, EXT_Y + 540.0, FULL_CROP_W)
        else:
            x0, y1 = te.proj(bounds[0], bounds[1])   # SW -> bottom-left
            x1, y0 = te.proj(bounds[2], bounds[3])   # NE -> top-right
            bw, bh = x1 - x0, y1 - y0
            crop_w = max(bw * 1.85, bh * 1.95 * MAP_ASPECT, MIN_CROP_W)
            crop_w = min(crop_w, FULL_CROP_W)
            cx = (x0 + x1) / 2
            cy = (y0 + y1) / 2 - 50 + EXT_Y  # below event text
            if seg_idx in (82, 83):
                # Late-Qing full-China view sat too high (user
                # 2026-12-10): raise the camera so the territory
                # moves down ~51 display px toward map centre.
                # cy 697 -> 632; the crop-top clamp below
                # (crop_h/2 = 630) is the extended-canvas limit.
                cy -= 65.0
            crop_h = crop_w / MAP_ASPECT
            cx = max(crop_w / 2, min(te.W - crop_w / 2, cx))
            cy = max(crop_h / 2, min(EXT_H - crop_h / 2, cy))
            cam = (cx, cy, crop_w)
        self._cam_cache[seg_idx] = cam
        return cam

    def camera_at(self, seg_idx, frame_in_seg):
        """Camera with ~0.8 s smooth transition from previous segment."""
        target = self.camera_target(seg_idx)
        if seg_idx <= 1 or frame_in_seg >= CAM_TRANS_FRAMES:
            return target
        prev = self.camera_target(seg_idx - 1)
        t = _smoothstep(frame_in_seg / CAM_TRANS_FRAMES)
        cx = prev[0] + (target[0] - prev[0]) * t
        cy = prev[1] + (target[1] - prev[1]) * t
        cw = math.exp(math.log(prev[2]) +
                      (math.log(target[2]) - math.log(prev[2])) * t)
        return (cx, cy, cw)

    # ---------- map ----------
    def _map_image(self, year, hl, event_lines):
        """Original-coordinate map (fills+borders, no labels) with the
        territorial crossfade and intro pop/shake, as the engine does."""
        eng = self.eng
        hl_f = frozenset(hl) if hl else None
        b, w = eng._transition_weight(year)
        if b is None:
            img = eng._render_map(year, hl_f, labels=False).copy()
        else:
            old = eng._render_map(b - 0.5, hl_f, labels=False)
            new = eng._render_map(b, hl_f, labels=False)
            img = Image.blend(old, new, w)
        img = eng._apply_zoom_shake(img, year, hl_f)
        canvas = self._ext_base.copy()
        canvas.alpha_composite(img.convert("RGBA"), (0, EXT_Y))
        return canvas

    @staticmethod
    def _label_display_size(size, s):
        # Spec tiers as caps (highlight ~64, key ~44, non-key ~32);
        # geometric scaling below the cap keeps the placement
        # no-overlap guarantee (labels never grow relative to the
        # spacing the placement engine reserved for them).
        cap = {84: 68, 60: 64, 42: 46, 30: 38, 24: 32,
               18: 28}.get(size, 36)
        return max(20, min(cap, int(round(size * s * 1.12))))

    def _draw_labels(self, d, year, hl, event_lines, cam):
        eng = self.eng
        hl_f = frozenset(hl) if hl else None
        cmds = eng._get_placed_labels(year, hl_f, event_lines)
        cx, cy, crop_w = cam
        crop_h = crop_w / MAP_ASPECT
        ox, oy = cx - crop_w / 2, cy - crop_h / 2
        s = VW / crop_w
        hl_boxes = []
        for cmd in cmds:
            if cmd[0] == "line":
                _, ex, ey, ax, ay, is_hl = cmd
                p1 = ((ex - ox) * s, (ey + EXT_Y - oy) * s)
                p2 = ((ax - ox) * s, (ay + EXT_Y - oy) * s)
                if not (-80 < p1[0] < VW + 80 and -40 < p1[1] < MAP_H + 40):
                    continue
                fill = (255, 255, 255, 220) if is_hl else (175, 175, 175, 150)
                d.line([p1, p2], fill=fill, width=max(2, int(2 * s)))
            elif cmd[0] == "dot":
                _, ax, ay, is_hl = cmd
                px, py = (ax - ox) * s, (ay + EXT_Y - oy) * s
                if not (0 <= px < VW and 0 <= py < MAP_H):
                    continue
                r = max(3, int(3.5 * s))
                fill = (255, 255, 255, 230) if is_hl else (175, 175, 175, 160)
                d.ellipse([px - r, py - r, px + r, py + r], fill=fill)
            elif cmd[0] in ("text", "text2"):
                if cmd[0] == "text":
                    _, x, y, state, size, dim = cmd
                    lines = (state,)
                else:
                    _, x, y, lines, size, dim = cmd
                px, py = (x - ox) * s, (y + EXT_Y - oy) * s
                if not (-120 < px < VW + 120 and -30 < py < MAP_H + 30):
                    continue
                # Taiwan occupation label (日本占领 / 1895–1945):
                # engine size 18 dimmed -> 20px grey, and its box
                # was not in hl_boxes, so the locator mini-map
                # (drawn later, right side) covered it entirely.
                # Draw it larger and bright, and register its box
                # so the locator avoids it like a highlight label.
                is_occ = tuple(lines) == te.TAIWAN_OCCUPATION_LABEL_LINES
                ds = 26 if is_occ else self._label_display_size(size, s)
                if is_occ:
                    dim = False
                ff = te.label_font(ds)
                if size >= 60 or is_occ or (hl and lines[0] in hl):
                    tw0 = max(d.textlength(ln, font=ff) for ln in lines)
                    hh = ds * (1.35 if len(lines) > 1 else 1.0)
                    hl_boxes.append((px - tw0 / 2, py - hh,
                                     px + tw0 / 2, py + hh))
                if len(lines) == 1:
                    tw = d.textlength(lines[0], font=ff)
                    te._draw_label_text(d, px, py, lines[0], ff, tw, dim=dim)
                else:
                    te._draw_label_lines(d, px, py, lines, ff, dim=dim)
        return hl_boxes

    # ---------- text helpers ----------
    @staticmethod
    def _wrap(d, text, f, max_w):
        lines, cur = [], ""
        for ch in text:
            if d.textlength(cur + ch, font=f) > max_w and cur:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines

    def _centred(self, d, text, f, cy, fill, max_w=1000, line_h=None):
        lines = self._wrap(d, text, f, max_w)
        lh = line_h or int(f.size * 1.25)
        y = cy - lh * (len(lines) - 1) / 2
        for ln in lines:
            tw = d.textlength(ln, font=f)
            yy = te._ink_draw_y(d, ln, f, y)
            te.text_with_outline(d, (VW - tw) / 2, yy, ln, f, fill=fill,
                                 oc=(0, 0, 0, 210))
            y += lh
        return len(lines)

    # ---------- rulers ----------
    @staticmethod
    def _fmt_reign(reign):
        r = str(reign).strip()
        if r.startswith("-"):
            parts = r.split("--")
            if len(parts) == 2:
                return f"前{parts[0][1:]}–{parts[1]}"
            return "前" + r[1:]
        return r.replace("-", "–")

    def panel_state_at(self, seg_idx, t_sec):
        seg = self.cfg["segments"][seg_idx - 1]
        panels = [seg.get("rulers"), seg.get("rulers_extra"),
                  seg.get("rulers_extra2")]
        panels = [p for p in panels if p]
        if not panels:
            return None
        entries = te.QUOTE_SUBTITLES.get(seg_idx) or []
        chosen = panels[0]
        for offset, name, _q, _dur in entries:
            if t_sec >= offset and SPEAKER_PANEL.get(name) in panels:
                chosen = SPEAKER_PANEL[name]
        return chosen

    def _draw_rulers(self, d, state):
        if not state:
            return
        entry = self.eng.rulers.get(state) or {}
        rulers = entry.get("rulers", [])
        if entry.get("merged_panel") and entry.get("panel_title"):
            header = entry["panel_title"]
        else:
            name = entry.get("state_name", state)
            header = name + te._panel_title_suffix(name)
        hf = te.font("Bold", 42)
        tw = d.textlength(header, font=hf)
        # colour chip from the state's map colour
        col = self.eng.colors.get(state, (200, 170, 90))
        chip_w = 26
        x0 = (VW - tw - chip_w - 14) / 2
        d.rectangle([x0, MON_Y + 6, x0 + chip_w, MON_Y + 40],
                    fill=col + (255,), outline=(255, 255, 255, 160),
                    width=2)
        yy = te._ink_draw_y(d, header, hf, MON_Y + 24)
        te.text_with_outline(d, x0 + chip_w + 14, yy, header, hf,
                             fill=GOLD, oc=(0, 0, 0, 200))
        d.line([(60, MON_Y + 56), (VW - 60, MON_Y + 56)],
               fill=(150, 110, 40, 200), width=2)
        if not rulers:
            self._centred(d, "无参考文献", te.font("Bold", 32),
                          MON_Y + 200, (220, 220, 220, 255))
            return
        rows = []
        for r in rulers:
            for p in str(r["reign"]).split(","):
                rows.append((r["name"], self._fmt_reign(p)))
        area_y = MON_Y + 68
        area_h = MON_H - 76
        best = None
        for ncols in range(1, min(5, len(rows)) + 1):
            nrows = math.ceil(len(rows) / ncols)
            cap = 64 if len(rows) <= 6 else 56 if len(rows) <= 14 else 48
            for fsize in range(cap, 23, -1):
                row_h = fsize + 10
                if nrows * row_h > area_h:
                    continue
                f = te.label_font(fsize)
                col_w = []
                for c in range(ncols):
                    part = rows[c * nrows:(c + 1) * nrows]
                    col_w.append(max(
                        (d.textlength(f"{n} {g}", font=f)
                         for n, g in part), default=0))
                total_w = sum(col_w) + (ncols - 1) * 28
                if total_w <= VW - 96:
                    cand = (fsize, -ncols, ncols, nrows, row_h, col_w,
                            total_w)
                    if best is None or cand[:2] > best[:2]:
                        best = cand
                    break
        if best is None:  # fallback: 5 cols, smallest font
            ncols = 5
            nrows = math.ceil(len(rows) / ncols)
            fsize, row_h = 24, 31
            f = te.label_font(fsize)
            col_w = [max((d.textlength(f"{n} {g}", font=f)
                          for n, g in rows[c * nrows:(c + 1) * nrows]),
                         default=0)
                     for c in range(ncols)]
            best = (fsize, -ncols, ncols, nrows, row_h, col_w,
                    sum(col_w) + (ncols - 1) * 28)
        fsize, _n, ncols, nrows, row_h, col_w, total_w = best
        f = te.label_font(fsize)
        area_y += max(0, (area_h - nrows * row_h) / 2)
        x = (VW - total_w) / 2
        for c in range(ncols):
            part = rows[c * nrows:(c + 1) * nrows]
            for i, (name, reign) in enumerate(part):
                cy = area_y + i * row_h + row_h / 2
                yy = te._ink_draw_y(d, name, f, cy)
                te.text_with_outline(d, x, yy, name, f,
                                     fill=(255, 255, 255, 255),
                                     oc=(0, 0, 0, 190))
                nw = d.textlength(name + " ", font=f)
                te.text_with_outline(d, x + nw, yy, reign, f,
                                     fill=(196, 186, 170, 255),
                                     oc=(0, 0, 0, 190))
            x += col_w[c] + 28

    # ---------- timeline ----------
    def _draw_timeline(self, img, year):
        eng = self.eng
        paste_x = int(VW // 2 - eng.strip_x(year))
        sx0 = max(0, -paste_x)
        sx1 = min(eng.strip_w, VW - paste_x)
        if sx0 < sx1:
            # bands + axis as-is; tick-label row shifted up 28px so the
            # year labels sit right under the axis (no playhead triangle)
            vis = eng.timeline_strip.crop((sx0, 0, sx1, 354))
            img.alpha_composite(vis, (paste_x + sx0, TL_Y))
            lab = eng.timeline_strip.crop((sx0, 374, sx1, 422))
            img.alpha_composite(lab, (paste_x + sx0, TL_Y + 328))
        d = ImageDraw.Draw(img, "RGBA")
        px = VW // 2
        d.line([(px, TL_Y), (px, AXIS_Y_V)],
               fill=(255, 255, 255, 235), width=4)

    # ---------- frame ----------
    def render(self, seg_idx, frame_in_seg, settled=False, plain=False):
        eng, cfg = self.eng, self.cfg
        seg = cfg["segments"][seg_idx - 1]
        ev = self.events[seg["event_year"]]
        n_frames = seg.get("segment_frames", 144)
        cfg["segment_frames"] = n_frames
        j = frame_in_seg
        year = seg["start"] + (seg["end"] - seg["start"]) * j / n_frames
        hl = ev.get("highlight_states") if not plain else None
        event_lines = ev.get("lines") if not plain else None
        cam = (self.camera_target(seg_idx) if settled
               else self.camera_at(seg_idx, j))
        img = self._bg.copy()
        # map
        map_img = self._map_image(year, hl, event_lines)
        cx, cy, crop_w = cam
        crop_h = crop_w / MAP_ASPECT
        box = (int(cx - crop_w / 2), int(cy - crop_h / 2),
               int(cx + crop_w / 2), int(cy + crop_h / 2))
        view = map_img.crop(box).resize((VW, MAP_H), Image.LANCZOS)
        img.alpha_composite(view.convert("RGBA"), (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        hl_boxes = self._draw_labels(d, year, hl, event_lines, cam)
        # top shade for title/event readability
        shade = Image.new("RGBA", (VW, 360), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        for yy in range(360):
            a = int(150 * (1 - yy / 360) ** 1.5)
            sd.line([(0, yy), (VW, yy)], fill=(0, 0, 0, a))
        img.alpha_composite(shade, (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        if not plain:
            title = eng.title_for_year(year)
            self._centred(d, title, te.font("Bold", 46), 170,
                          (255, 255, 255, 255), max_w=980)
            desc = " ".join(ev["lines"][1:]) if len(ev["lines"]) > 1 \
                else ev["lines"][0]
            self._centred(d, desc, te.serif_font(48), 244, GOLD,
                          max_w=980)
        # bottom shade for year + subtitle readability
        shade2 = Image.new("RGBA", (VW, 210), (0, 0, 0, 0))
        sd2 = ImageDraw.Draw(shade2)
        for yy in range(210):
            a = int(165 * (yy / 210) ** 1.4)
            sd2.line([(0, yy), (VW, yy)], fill=(0, 0, 0, a))
        img.alpha_composite(shade2, (0, MAP_H - 210))
        d = ImageDraw.Draw(img, "RGBA")
        if plain:
            self._draw_timeline(img, year)
            return img.convert("RGB")
        # year: small, centred, fixed position ABOVE the subtitle
        # (user 2026-12-10: swap year/subtitle, year in the middle)
        ylab = te._fmt_year_label(year)
        yf = te.font("Bold", 34)
        ytw = d.textlength(ylab, font=yf)
        yy = te._ink_draw_y(d, ylab, yf, MAP_H - 138)
        te.text_with_outline(d, (VW - ytw) / 2, yy, ylab, yf,
                             fill=GOLD, oc=(0, 0, 0, 215))
        # quote subtitle below the year, near the map bottom edge
        if not plain:
            sub = eng._quote_subtitle(year)
            if sub:
                name, _, quote = sub.partition("：")
                sf = te.font("Bold", 38)
                lines = self._wrap(d, quote, sf, 780)
                lh = 48
                base_cy = MAP_H - 54 - lh * (len(lines) - 1)
                # first line carries the speaker name in gold
                first = lines[0]
                nw = d.textlength(name + "：", font=sf)
                tw = d.textlength(first, font=sf)
                x = (VW - nw - tw) / 2
                yy = te._ink_draw_y(d, first, sf, base_cy)
                te.text_with_outline(d, x, yy, name + "：", sf, fill=GOLD,
                                     oc=(0, 0, 0, 220))
                te.text_with_outline(d, x + nw, yy, first, sf,
                                     fill=(255, 255, 255, 255),
                                     oc=(0, 0, 0, 220))
                for i, ln in enumerate(lines[1:], 1):
                    self._centred(d, ln, sf, base_cy + i * lh,
                                  (255, 255, 255, 255), max_w=900)
        # locator mini-map: pick the candidate spot that does not
        # cover a highlight label (trial: it hid the 赵国 label)
        cands = [(VW - 244, 470), (24, 470), (VW - 244, 260),
                 (24, 260), (VW - 244, 640), (24, 640)]
        if seg_idx in (82, 83):
            # keep the locator on the left for the whole late-Qing
            # stretch so it does not jump sides in 1895 when the
            # Taiwan occupation label appears on the right
            cands = [(24, 470), (VW - 244, 470), (24, 260),
                     (VW - 244, 260), (24, 640), (VW - 244, 640)]
        def _overlap(c):
            x0, y0 = c
            x1, y1 = x0 + 220, y0 + 124
            tot = 0.0
            for bx0, by0, bx1, by1 in hl_boxes:
                ox = max(0.0, min(x1, bx1) - max(x0, bx0))
                oy = max(0.0, min(y1, by1) - max(y0, by0))
                tot += ox * oy
            return tot
        lx, ly = min(cands, key=_overlap)
        img.alpha_composite(self._locator, (lx, ly))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([lx, ly, lx + 220, ly + 124],
                    outline=(255, 255, 255, 170), width=2)
        rx0 = lx + box[0] / te.W * 220
        ry0 = ly + (box[1] - EXT_Y) / te.H * 124
        rx1 = lx + box[2] / te.W * 220
        ry1 = ly + (box[3] - EXT_Y) / te.H * 124
        ry0 = max(ly, min(ly + 124, ry0))
        ry1 = max(ly, min(ly + 124, ry1))
        d.rectangle([rx0, ry0, rx1, ry1], outline=GOLD, width=3)
        # timeline + rulers
        self._draw_timeline(img, year)
        d = ImageDraw.Draw(img, "RGBA")
        if not plain:
            state = self.panel_state_at(seg_idx, j / 24.0)
            self._draw_rulers(d, state)
        return img.convert("RGB")

    # ---------- opening / closing ----------
    def opening(self, main_alpha=1.0, sub_alpha=1.0):
        img = Image.new("RGBA", (VW, VH), (0, 0, 0, 255))
        d = ImageDraw.Draw(img, "RGBA")
        if main_alpha > 0:
            f = te.serif_font(138)
            txt = "中国五千年"
            tw = d.textlength(txt, font=f)
            yy = te._ink_draw_y(d, txt, f, int(VH * 0.40))
            a = int(255 * main_alpha)
            te.text_with_outline(d, (VW - tw) / 2, yy, txt, f,
                                 fill=(255, 179, 0, a), oc=(0, 0, 0, a))
        if sub_alpha > 0:
            f = te.serif_font(42)
            a = int(255 * sub_alpha)
            for i, txt in enumerate(
                    ("公元前 2600 — 公元 1912", "王朝兴衰地图")):
                tw = d.textlength(txt, font=f)
                yy = te._ink_draw_y(d, txt, f,
                                    int(VH * 0.40) + 150 + i * 68)
                te.text_with_outline(d, (VW - tw) / 2, yy, txt, f,
                                     fill=(255, 179, 0, a),
                                     oc=(0, 0, 0, a))
        return img.convert("RGB")

    def closing(self, base_frame, main_alpha=1.0, sub_alpha=1.0,
                dim=0.22):
        img = ImageEnhance.Brightness(
            base_frame.convert("RGBA")).enhance(dim)
        # dark panel behind the titles so they do not straddle the
        # map/timeline boundary messily
        panel = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        pd.rounded_rectangle([80, 740, VW - 80, 1220], radius=36,
                             fill=(0, 0, 0, 150),
                             outline=(150, 110, 40, 160), width=2)
        img.alpha_composite(panel)
        d = ImageDraw.Draw(img, "RGBA")
        if main_alpha > 0:
            f = te.serif_font(104)
            txt = "五千年，山河依旧"
            tw = d.textlength(txt, font=f)
            yy = te._ink_draw_y(d, txt, f, 920)
            a = int(255 * main_alpha)
            te.text_with_outline(d, (VW - tw) / 2, yy, txt, f,
                                 fill=(255, 179, 0, a), oc=(0, 0, 0, a))
        if sub_alpha > 0:
            f = te.serif_font(40)
            a = int(255 * sub_alpha)
            for i, txt in enumerate(
                    ("公元前 2600 — 公元 1912", "全片完")):
                tw = d.textlength(txt, font=f)
                yy = te._ink_draw_y(d, txt, f,
                                    1060 + i * 64)
                te.text_with_outline(d, (VW - tw) / 2, yy, txt, f,
                                     fill=(255, 179, 0, a),
                                     oc=(0, 0, 0, a))
        return img.convert("RGB")

