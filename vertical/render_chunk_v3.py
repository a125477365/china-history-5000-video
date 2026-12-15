#!/usr/bin/env python3
"""Render one contiguous chunk of the vertical film to an NVENC mp4.
Chunk assignment is deterministic: opening+segments+closing frame
sequence split contiguously across workers, balanced by frames,
cut only at segment boundaries (opening/closing are own units)."""
import argparse, json, os, subprocess, sys, time
os.environ.setdefault("PYTHONUTF8", "1")
ROOT = r"G:\muse\china-history-vertical"
sys.path.insert(0, os.path.join(ROOT, "project"))
from PIL import Image, ImageEnhance
from vertical_engine import load_engine, VerticalRenderer

FPS = 24

def clamp01(x): return 0.0 if x < 0 else 1.0 if x > 1 else x

def units(cfg):
    u = []  # v3: no opening, first frame is the map
    for i, seg in enumerate(cfg["segments"], 1):
        u.append((f"seg{i}", int(seg.get("segment_frames", 144))))
    u.append(("closing", 144))
    return u

def assign(cfg, worker, workers):
    u = units(cfg)
    total = sum(n for _, n in u)
    target = total / workers
    groups, cur, cur_n = [], [], 0
    for name, n in u:
        if cur and cur_n + n > target and len(groups) < workers - 1:
            groups.append(cur); cur, cur_n = [], 0
        cur.append((name, n)); cur_n += n
    groups.append(cur)
    while len(groups) < workers: groups.append([])
    return groups[worker]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", type=int, required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--outdir", default=os.path.join(ROOT, "final", "chunks_v3"))
    ap.add_argument("--limit-frames", type=int, default=0)
    ap.add_argument("--suffix", default="")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    out = os.path.join(args.outdir, f"chunk_{args.worker}{args.suffix}.mp4")
    part = out + ".part.mp4"
    t0 = time.time()
    eng, cfg = load_engine()
    print(f"w{args.worker} engine init {time.time()-t0:.1f}s", flush=True)
    vr = VerticalRenderer(eng, cfg)
    group = assign(cfg, args.worker, args.workers)
    expected = sum(n for _, n in group)
    if args.limit_frames: expected = min(expected, args.limit_frames)
    print(f"w{args.worker} units={group[0][0]}..{group[-1][0]} frames={expected}", flush=True)
    if os.path.exists(out) and not args.limit_frames:
        # resume: verify frame count
        r = subprocess.run(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                            "-show_entries","stream=nb_read_frames","-of","csv=p=0",out],
                           capture_output=True, text=True)
        try: got = int(r.stdout.strip())
        except Exception: got = -1
        if got == expected:
            print(f"w{args.worker} SKIP existing verified {got} frames", flush=True)
            return
        print(f"w{args.worker} existing frames={got} != {expected}, re-render", flush=True)
    cmd = ["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
           "-s","1080x1920","-r",str(FPS),"-i","-","-an",
           "-c:v","h264_nvenc","-preset","medium","-rc","vbr","-cq","20",
           "-b:v","0","-pix_fmt","yuv420p","-r",str(FPS),part]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    done = 0
    def emit(img):
        nonlocal done
        proc.stdin.write(img.tobytes()); done += 1
        if done % 240 == 0:
            el = time.time()-t0
            print(f"w{args.worker} {done}/{expected} {done/el:.2f}fps elapsed={el:.0f}s", flush=True)
    try:
        for name, n in group:
            if done >= expected: break
            if name == "opening":
                for i in range(n):
                    if done >= expected: break
                    t = i / FPS
                    a = clamp01(t/1.5) if t < 4.0 else clamp01(1.0-(t-4.0))
                    emit(vr.opening(a, a))
            elif name == "closing":
                base = vr.render(83, 143, settled=True, plain=True)
                for j in range(n):
                    if done >= expected: break
                    t = j / FPS
                    dim = 1.0 - 0.78*clamp01(t) if t < 1.0 else 0.22
                    main_a = 0.0 if t < 1.0 else clamp01(t-1.0)
                    sub_a = 0.0 if t < 2.0 else clamp01(t-2.0)
                    if t >= 5.0:
                        main_a *= 1.0-(t-5.0); sub_a *= 1.0-(t-5.0)
                    img = vr.closing(base, main_a, sub_a, dim=dim)
                    if t >= 5.0:
                        img = ImageEnhance.Brightness(img).enhance(max(0.0, 1.0-(t-5.0)))
                    emit(img)
            else:
                seg_idx = int(name[3:])
                for j in range(n):
                    if done >= expected: break
                    emit(vr.render(seg_idx, j))
    finally:
        proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed rc={proc.returncode}")
    assert done == expected, (done, expected)
    os.replace(part, out)
    print(f"w{args.worker} DONE {done} frames {time.time()-t0:.1f}s -> {out} {os.path.getsize(out)}B", flush=True)

if __name__ == "__main__":
    main()
