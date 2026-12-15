#!/usr/bin/env python3
"""Render vertical trial stills + 36 s trial video (opening + seg4-7)."""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(ROOT, "project")
sys.path.insert(0, PROJ)
os.chdir(PROJ)

from vertical_engine import VerticalRenderer, load_engine

TRIAL = os.path.join(ROOT, "trial")
os.makedirs(TRIAL, exist_ok=True)

t0 = time.time()
eng, cfg = load_engine()
print(f"engine init {time.time()-t0:.1f}s", flush=True)
vr = VerticalRenderer(eng, cfg)
for i in (3, 4, 5, 6, 7, 11, 27, 52, 55, 80, 83):
    print(f"camera seg{i}: {vr.camera_target(i)}", flush=True)

STILLS = [
    ("01_opening.png", lambda: vr.opening(1.0, 1.0)),
    ("02_seg04_-1046.png", lambda: vr.render(4, 120, settled=True)),
    ("03_seg05_chu.png", lambda: vr.render(5, 24, settled=True)),
    ("04_seg11_-403.png", lambda: vr.render(11, 24, settled=True)),
    ("05_seg27_221.png", lambda: vr.render(27, 24, settled=True)),
    ("06_seg55_923.png", lambda: vr.render(55, 36, settled=True)),
    ("07_seg52_618.png", lambda: vr.render(52, 24, settled=True)),
    ("08_seg80_1644.png", lambda: vr.render(80, 24, settled=True)),
]
for name, fn in STILLS:
    t0 = time.time()
    img = fn()
    out = os.path.join(TRIAL, name)
    img.save(out)
    print(f"still {name} {time.time()-t0:.1f}s {os.path.getsize(out)}",
          flush=True)

t0 = time.time()
base = vr.render(83, 0, settled=True, plain=True)
img = vr.closing(base, 1.0, 1.0, dim=0.35)
out = os.path.join(TRIAL, "09_closing.png")
img.save(out)
print(f"still 09_closing.png {time.time()-t0:.1f}s "
      f"{os.path.getsize(out)}", flush=True)

if "--no-video" in sys.argv:
    print("stills only")
    raise SystemExit

# ---- trial video: opening 5s + seg4 13s + seg5/6/7 6s each = 36s ----
out = os.path.join(TRIAL, "trial_vertical_36s.mp4")
cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", "1080x1920", "-r", "24", "-i", "-",
       "-an", "-c:v", "h264_nvenc", "-preset", "medium",
       "-cq", "23", "-b:v", "0", "-pix_fmt", "yuv420p",
       "-movflags", "+faststart", out]
print("ffmpeg:", " ".join(cmd), flush=True)
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
n = 0
t0 = time.time()
try:
    for i in range(120):  # opening, original fade timing
        t = i / 24
        a = min(1.0, t / 1.5) if t < 4.0 else max(0.0, 1.0 - (t - 4.0))
        proc.stdin.write(vr.opening(a, a).tobytes())
        n += 1
    for seg_idx in (4, 5, 6, 7):
        n_frames = cfg["segments"][seg_idx - 1]["segment_frames"]
        for j in range(n_frames):
            proc.stdin.write(vr.render(seg_idx, j).tobytes())
            n += 1
            if n % 96 == 0:
                el = time.time() - t0
                print(f"video {n}/864 frames {el:.0f}s "
                      f"({n/el:.2f} fps)", flush=True)
finally:
    proc.stdin.close()
    proc.wait()
print(f"video done {n} frames rc={proc.returncode} "
      f"{os.path.getsize(out)} bytes {time.time()-t0:.0f}s", flush=True)

# ---- mux original audio: opening 0-5s + seg4-7 (23-54s) = 36s ----
audio = os.path.join(ROOT, "audio", "original_audio.m4a")
if os.path.exists(audio):
    muxed = os.path.join(TRIAL, "trial_vertical_36s_audio.mp4")
    cmd = ["ffmpeg", "-y", "-i", out, "-i", audio,
           "-filter_complex",
           "[1:a]atrim=0:5,asetpts=PTS-STARTPTS[a0];"
           "[1:a]atrim=23:54,asetpts=PTS-STARTPTS[a1];"
           "[a0][a1]concat=n=2:v=0:a=1[aout]",
           "-map", "0:v", "-map", "[aout]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", muxed]
    print("mux:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stderr[-2000:], flush=True)
    if r.returncode == 0:
        print(f"muxed {muxed} {os.path.getsize(muxed)} bytes",
              flush=True)
    else:
        print(f"MUX FAILED rc={r.returncode}", flush=True)
else:
    print("original audio not found, trial stays silent", flush=True)
