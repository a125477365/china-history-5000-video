"""Render a few single frames from a trial config for visual checks
(before committing to the full 2112-frame render).

Usage:
    python3 test_frames_v18.py <config.json> <alpha> <out_prefix>
        [year1 year2 ...]

Renders one frame per requested year (default 292 320 420) using the
exact (year, event, rulers) from build_sequence, with dim_fill_alpha
overridden to <alpha>. Saves <out_prefix>_y<year>.png (1920x1080).

Year 292 is inside the 280->304 segment: the triangle sits mid-band
where the playhead line is most likely to cross a band label
(西晋 265-316). Years 320 / 420 are the middle / end samples
(后赵 / 刘宋 highlighted).
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from timeline_engine import Engine


def main():
    cfg_path, alpha, prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    years = [int(y) for y in sys.argv[4:]] or [292, 320, 420]
    with open(os.path.join(BASE, cfg_path), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["dim_fill_alpha"] = alpha
    eng = Engine(cfg)
    seq = eng.build_sequence()
    print(f"sequence: {len(seq)} frames; strip_label_rects:"
          f" {len(eng.strip_label_rects)}")
    for target in years:
        # first frame whose year reaches the target (same rule as
        # save_sample in main())
        idx = next(i for i, (y, _e, _r) in enumerate(seq) if int(y) >= target)
        year, event, rulers = seq[idx]
        img = eng.render_frame(year, event, rulers)
        out = os.path.join(BASE, f"{prefix}_y{target}.png")
        img.save(out)
        print(f"  frame {idx} year {year:.1f} event"
              f" {event['year'] if event else None} -> {out}")


if __name__ == "__main__":
    main()
