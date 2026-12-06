"""Render the full China 5000-year video (527 s, 12648 frames, 24 fps).

Assembly (VERIFICATION_FULL_VIDEO.md §6, task spec; user 2026-12-05
16:01: segment length 4 s -> 6 s; user 2026-12-05 19:20: multi-state
segments lengthened — seg 4 (-1046) and seg 11 (-403) 13 s, seg 21
(-206) 10 s, the other 80 segments 6 s):
  opening  5 s = 120 frames   (render_opening_card, animated alphas)
  engine  80 x 144 + 2 x 312 + 1 x 240 = 12384 frames (516 s)
  closing  6 s = 144 frames   (render_closing_card over frozen 1912)
  total 12648 frames = 527 s at 24 fps.

Per-segment lengths: the engine's build_sequence() cannot express
them (it reads one global segment_frames), so this script builds the
sequence itself (_build_sequence_per_segment, same linear
interpolation per segment) and sets eng.cfg["segment_frames"] to the
current segment's frames before each render_frame() call — the
engine's transition-blend and zoom/shake windows are derived from
that value, so the blend stays 12 frames (0.5 s) and the shake window
stays the first 24 frames of every segment however long it is. The
engine file itself is NOT modified.

Frame-count note: the per-segment sequence is 12384 frames plus a
separate 144-frame final_hold. The final_hold is NOT rendered
separately here: the last segment {1912 -> 1912} is already a static
6 s hold at 1912 (zero year span), so rendering the hold again would
freeze 1912 for 12 s. We take only the first 12384 frames.
120 + 12384 + 144 = 12648.

Frames-dir guard: frame indices shift when a segment length changes,
so JPEGs saved by an earlier render (or an earlier config) MUST NOT
be silently reused. frames/render_manifest.json records the config
MD5 + total frames + per-segment frames; a mismatch (or a frames/
dir with JPEGs but no manifest, i.e. from before this guard) aborts
with instructions to delete frames/ first. Crash-resume within one
render still works: the manifest matches, saved frames are reused.

Frames are piped as raw RGB to ffmpeg (libx264, yuv420p, faststart)
exactly like timeline_engine.main().

v26: every rendered frame is ALSO saved as a JPEG to frames/
(frame_000001.jpg, quality 90, ~400KB each, ~2.4GB total). On
startup, frames already on disk are loaded and fed to ffmpeg
instead of being re-rendered, so a crash resumes from the last
saved frame instead of starting over. Progress is printed every
100 frames (flush=True) so a background run can be monitored by
frame count; every 100 frames the latest frame is also saved as
latest_frame.png for progress watching.

Usage:
  python3 render_full.py [--limit N] [--out PATH] [--frames-only]
  --limit N renders only the first N frames of the 12648 (test).
  --frames-only renders frames to frames/ only, no ffmpeg assembly
  (2026-12-03 user: frames first, other agents check them, video
  is assembled only after the frames pass).
"""
import argparse
import bisect
import hashlib
import json
import os
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import timeline_engine
from timeline_engine import Engine, W, H

FPS = 24
OPENING_FRAMES = 5 * FPS          # 120
# Fallback only: main() re-derives the per-segment frames from
# cfg['segments'] after loading the config, so the segment count (and
# lengths) can never again silently truncate the film if the config
# gains/loses segments (P0 2026-11-30: config grew 59 -> 69 segments
# while this file still hard-coded 59, which would have cut the film
# at 1125). A segment without its own segment_frames falls back to
# the config's global segment_frames, then to this default (6 s).
DEFAULT_SEGMENT_FRAMES = 144      # 6 s per segment
N_SEGMENTS = 83
ENGINE_FRAMES = 12384             # 80 x 144 + 2 x 312 + 1 x 240
CLOSING_FRAMES = 6 * FPS          # 144
TOTAL_FRAMES = OPENING_FRAMES + ENGINE_FRAMES + CLOSING_FRAMES  # 12648


def _clamp01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _segment_frames_list(cfg):
    """Per-segment frame counts from the config.

    Each segment carries its own segment_frames (and segment_seconds);
    a segment without one falls back to the config's global
    segment_frames, then DEFAULT_SEGMENT_FRAMES. Returns a list of
    ints, one per segment, in config order.
    """
    glob = cfg.get("segment_frames", DEFAULT_SEGMENT_FRAMES)
    out = []
    for seg in cfg["segments"]:
        f = seg.get("segment_frames")
        if f is None:
            f = glob
        out.append(int(f))
    return out


def _build_sequence_per_segment(cfg, seg_frames):
    """Replicate Engine.build_sequence() with per-segment lengths.

    Same interpolation as the engine (linear within a segment, from
    the segment's start year to its end year; the starting event and
    ruler state shown throughout), but each segment lasts its own
    frame count instead of the global segment_frames. The final hold
    is appended exactly as the engine does (hold frames at year_end).
    Returns the full sequence including the hold; callers slice off
    the hold as before.
    """
    events_by_year = {e["year"]: e for e in cfg["events"]}
    seq = []
    for seg, n_frames in zip(cfg["segments"], seg_frames):
        y0, y1 = seg["start"], seg["end"]
        ev = events_by_year[seg["event_year"]]
        rulers = seg.get("rulers")
        for j in range(n_frames):
            year = y0 + (y1 - y0) * j / n_frames
            seq.append((year, ev, rulers))
    hold = cfg.get("final_hold", {})
    if hold:
        ev = events_by_year[hold["event_year"]]
        rulers = hold.get("rulers")
        for _ in range(hold.get("frames", 96)):
            seq.append((float(cfg["year_end"]), ev, rulers))
    return seq


def _segment_offsets(seg_frames):
    """Cumulative engine-frame offsets: offsets[i] is the engine-frame
    index where segment i starts (offsets[0] == 0)."""
    offsets = []
    total = 0
    for f in seg_frames:
        offsets.append(total)
        total += f
    return offsets


def _segment_index_for_engine_frame(e, offsets):
    """Segment index owning engine-frame e (0-based into the engine
    sequence). Binary search over the cumulative offsets."""
    return bisect.bisect_right(offsets, e) - 1


def _check_frames_manifest(frames_dir, manifest):
    """Guard the frames/ crash-resume against stale frames.

    `manifest` is {"config_md5", "total_frames", "segment_frames"} for
    the render about to start. If frames/ already holds JPEGs:
      - with a matching manifest -> resume is safe, return True;
      - with a different manifest, or with JPEGs but no manifest
        (frames saved before this guard existed) -> print a loud
        error and return False (caller exits: the operator must
        delete/move frames/ first — reusing those frames would bake
        the old segment timing into the new film).
    An empty frames/ dir always passes. Writes nothing.
    """
    jpgs = [f for f in os.listdir(frames_dir)
            if f.startswith("frame_") and f.endswith(".jpg")] \
        if os.path.isdir(frames_dir) else []
    if not jpgs:
        return True
    mpath = os.path.join(frames_dir, "render_manifest.json")
    if not os.path.exists(mpath):
        print("ERROR: frames/ holds "
              f"{len(jpgs)} JPEGs but no render_manifest.json "
              "(saved by an older render_full.py, before the manifest "
              "guard). Their segment timing is unverifiable and frame "
              "indices shift when a segment length changes, so they "
              "MUST NOT be reused. Delete or move frames/ and rerun.",
              flush=True)
        return False
    try:
        with open(mpath, encoding="utf-8") as f:
            saved = json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: frames/render_manifest.json unreadable ({e}); "
              "refusing to reuse frames/ — delete or move it and rerun.",
              flush=True)
        return False
    if saved != manifest:
        print("ERROR: frames/render_manifest.json does not match this "
              "render (saved: "
              f"{saved.get('total_frames')} frames, md5 "
              f"{str(saved.get('config_md5'))[:8]}; this render: "
              f"{manifest['total_frames']} frames, md5 "
              f"{str(manifest['config_md5'])[:8]}). The saved frames "
              "belong to a different config/timing and MUST NOT be "
              "reused. Delete or move frames/ and rerun.", flush=True)
        return False
    return True


def opening_frame(i, first_frame=None):
    """Opening frame i (0..119). Spec (VERIFICATION §6, amended
    2026-12-05: opening is text on PURE BLACK, no terrain):
    0-1.5 s BOTH title lines fade in together; 1.5-4 s hold;
    4-5 s both lines fade out together. The terrain does NOT
    appear in the opening 120 frames (no crossfade to the first
    engine frame); frame 121 cuts to the first engine frame.
    2026-12-05 user feedback item 4: title and subtitle must
    appear simultaneously, not one after the other (scrollers
    may swipe before the second line appears). `first_frame`
    is kept for signature compatibility, unused."""
    t = i / FPS
    a = _clamp01(t / 1.5) if t < 4.0 else _clamp01(1.0 - (t - 4.0))
    return timeline_engine.render_opening_card(a, a)


def closing_frame(j, base_frame):
    """Closing frame j (0..143). Spec (VERIFICATION §6):
    0-1 s dim to ~35%; 1-2 s main title fades in; 2-3 s subtitle
    fades in; 3-5 s hold; 5-6 s fade the whole frame to black."""
    from PIL import Image, ImageEnhance
    t = j / FPS
    dim = 1.0 - 0.65 * _clamp01(t / 1.0) if t < 1.0 else 0.35
    main_a = 0.0 if t < 1.0 else _clamp01(t - 1.0)
    sub_a = 0.0 if t < 2.0 else _clamp01(t - 2.0)
    # Fade titles out in the last second (they go with the frame).
    if t >= 5.0:
        fade = 1.0 - (t - 5.0)
        main_a *= fade
        sub_a *= fade
    img = timeline_engine.render_closing_card(base_frame, main_a, sub_a,
                                              dim=dim)
    if t >= 5.0:
        img = ImageEnhance.Brightness(img).enhance(
            max(0.0, 1.0 - (t - 5.0)))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0,
                    help="render only the first N frames (test)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames-only", action="store_true",
                    help="render frames to frames/ only, no ffmpeg "
                         "assembly (frames are checked first, video "
                         "assembled later)")
    args = ap.parse_args()

    cfg_path = os.path.join(BASE, "full_video_v1_config.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    with open(cfg_path, "rb") as f:
        cfg_md5 = hashlib.md5(f.read()).hexdigest()
    print(f"config: {cfg['name']}  {cfg['year_start']}-{cfg['year_end']}  "
          f"{len(cfg['events'])} events, {len(cfg['segments'])} segments "
          f"(md5 {cfg_md5[:12]})",
          flush=True)
    # Derive the per-segment lengths from the config, not the
    # module-level fallback above: the rendered film must contain
    # every segment the config defines, at its own length.
    # Recompute the dependent frame counts too.
    global N_SEGMENTS, ENGINE_FRAMES, TOTAL_FRAMES
    N_SEGMENTS = len(cfg['segments'])
    seg_frames = _segment_frames_list(cfg)
    ENGINE_FRAMES = sum(seg_frames)
    TOTAL_FRAMES = OPENING_FRAMES + ENGINE_FRAMES + CLOSING_FRAMES
    seg_offsets = _segment_offsets(seg_frames)
    from collections import Counter as _Counter
    _cnt = _Counter(seg_frames)
    _summary = " + ".join(f"{c}x{f}" for f, c in sorted(_cnt.items()))
    print(f"segments: {N_SEGMENTS} ({_summary} = {ENGINE_FRAMES} "
          f"engine frames), TOTAL_FRAMES={TOTAL_FRAMES} "
          f"({TOTAL_FRAMES / FPS:.0f} s)", flush=True)
    t0 = time.time()
    eng = Engine(cfg)
    print(f"engine init: {time.time()-t0:.1f}s", flush=True)

    seq = _build_sequence_per_segment(cfg, seg_frames)
    print(f"per-segment sequence: {len(seq)} frames "
          f"({N_SEGMENTS} segs + hold); using first {ENGINE_FRAMES} "
          f"(dropping the redundant final hold)", flush=True)
    # Guard against silent truncation (P0 2026-11-30): the sequence
    # must hold every segment plus the final hold; the slice below
    # must yield exactly the engine frames, no fewer.
    hold_frames = cfg.get("final_hold", {}).get("frames", 0)
    assert len(seq) == ENGINE_FRAMES + hold_frames, (
        f"sequence {len(seq)} != sum(segment_frames) {ENGINE_FRAMES} "
        f"+ {hold_frames} final_hold")
    engine_seq = seq[:ENGINE_FRAMES]
    assert len(engine_seq) == ENGINE_FRAMES

    # First engine frame (for the opening crossfade) and the frozen
    # 1912 base frame (for the closing card). Set the engine's
    # segment_frames to the owning segment's length before each
    # render_frame() call (see module docstring): the first frame
    # belongs to segment 0; the closing base is a plain frame.
    eng.cfg["segment_frames"] = seg_frames[0]
    y0, ev0, ru0 = engine_seq[0]
    first_frame = eng.render_frame(y0, ev0, ru0)
    closing_base = eng.render_frame_plain(1912)
    print("first engine frame + closing base rendered", flush=True)

    n = TOTAL_FRAMES if not args.limit else min(args.limit, TOTAL_FRAMES)
    out = args.out or os.path.join(BASE, "full_video_v1.mp4")
    # v26: per-frame JPEGs for crash resume. Frames already on disk
    # are re-used (loaded and fed to ffmpeg); missing ones are
    # rendered and saved. A corrupt/partial JPEG is re-rendered.
    from PIL import Image
    frames_dir = os.path.join(BASE, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    # Manifest guard (2026-12-05, per-segment lengths): frame indices
    # shift when a segment length changes, so frames saved under a
    # different config must never be reused. See module docstring.
    manifest = {"config_md5": cfg_md5, "total_frames": TOTAL_FRAMES,
                "segment_frames": seg_frames}
    if not _check_frames_manifest(frames_dir, manifest):
        sys.exit(2)
    with open(os.path.join(frames_dir, "render_manifest.json"),
              "w", encoding="utf-8") as _mf:
        json.dump(manifest, _mf, indent=1)
    n_saved = sum(1 for f in os.listdir(frames_dir)
                  if f.startswith("frame_") and f.endswith(".jpg"))
    print(f"frames dir: {frames_dir} ({n_saved} already saved)",
          flush=True)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out]
    if args.frames_only:
        # Frames-only mode (2026-12-03 user): save JPEGs to frames/
        # and stop before assembly. The ffmpeg pipe is never opened,
        # so no video file is created. Rendering logic is untouched.
        print(f"rendering {n}/{TOTAL_FRAMES} frames -> frames/ only "
              f"(no ffmpeg, no video)", flush=True)
    else:
        print(f"rendering {n}/{TOTAL_FRAMES} frames -> {out}", flush=True)
        print("cmd:", " ".join(cmd), flush=True)
    proc = None if args.frames_only else subprocess.Popen(
        cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    n_reused = 0
    n_rendered = 0
    try:
        for i in range(n):
            frame_path = os.path.join(
                frames_dir, f"frame_{i+1:06d}.jpg")
            img = None
            if os.path.exists(frame_path):
                try:
                    img = Image.open(frame_path).convert("RGB")
                    img.load()  # force decode; corrupt file raises
                    n_reused += 1
                except Exception:
                    img = None
            if img is None:
                if i < OPENING_FRAMES:
                    img = opening_frame(i, first_frame)
                elif i < OPENING_FRAMES + ENGINE_FRAMES:
                    e = i - OPENING_FRAMES
                    year, event, rulers = engine_seq[e]
                    # The engine derives its transition-blend and
                    # zoom/shake windows from cfg["segment_frames"];
                    # point it at THIS frame's segment so a 13 s / 10 s
                    # segment still blends over 12 frames and shakes
                    # over its first 24 frames.
                    eng.cfg["segment_frames"] = seg_frames[
                        _segment_index_for_engine_frame(e, seg_offsets)]
                    img = eng.render_frame(year, event, rulers)
                else:
                    img = closing_frame(i - OPENING_FRAMES - ENGINE_FRAMES,
                                        closing_base)
                img.save(frame_path, "JPEG", quality=90)
                n_rendered += 1
            if proc is not None:
                proc.stdin.write(img.tobytes())
            if (i + 1) % 100 == 0 or i + 1 == n:
                # Snapshot for progress watching: overwrite the latest
                # frame so an external watcher can show it. Write via
                # temp file + atomic rename so a concurrent reader
                # never sees a partial file. Errors are LOGGED, never
                # swallowed: a silent failure here once left the
                # snapshot stuck at the test run's 10/10 while the
                # render kept going (frames 100-400, 2026-11-30).
                try:
                    _png_tmp = os.path.join(BASE, "latest_frame.tmp.png")
                    _txt_tmp = os.path.join(BASE, "latest_frame.tmp.txt")
                    img.save(_png_tmp)
                    with open(_txt_tmp, "w", encoding="utf-8") as _f:
                        _f.write(f"frame {i+1}/{n} "
                                 f"({(i+1)/FPS:.1f}s of video)\n")
                    os.replace(_png_tmp,
                               os.path.join(BASE, "latest_frame.png"))
                    os.replace(_txt_tmp,
                               os.path.join(BASE, "latest_frame.txt"))
                except Exception as _e:
                    print(f"  WARNING: snapshot failed at frame {i+1}: "
                          f"{type(_e).__name__}: {_e}", flush=True)
                el = time.time() - t_start
                fps = (i + 1) / el if el > 0 else 0
                print(f"  rendered {i+1}/{n} "
                      f"({(i+1)/FPS:.1f}s of video, {el/60:.1f} min wall, "
                      f"{fps:.2f} fps)", flush=True)
    finally:
        if proc is not None:
            proc.stdin.close()
            proc.wait()
    el = time.time() - t_start
    if proc is not None:
        print(f"done: {n} frames in {el/60:.1f} min "
              f"(reused {n_reused} from disk, rendered {n_rendered}); "
              f"ffmpeg exit {proc.returncode}; out={out}", flush=True)
        if proc.returncode != 0:
            sys.exit(1)
    else:
        print(f"done: {n} frames in {el/60:.1f} min "
              f"(reused {n_reused} from disk, rendered {n_rendered}); "
              f"frames-only, no video assembled", flush=True)


if __name__ == "__main__":
    main()
