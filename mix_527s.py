"""Mix 44 Edge-TTS voiceovers + 527s era music with sidechain ducking.
Run on Mac: cd /Users/tanjian/china-history-5000 && .venv/bin/python mix_527s.py
(only uses subprocess + ffmpeg at /Users/tanjian/bin/ffmpeg)

527s layout (user 2026-12-05 19:20, multi-state segments):
  opening 5 s, then 83 segments with per-segment lengths from
  full_video_v1_config.json (seg 4 and seg 11 = 13 s, seg 21 = 10 s,
  other 80 = 6 s), closing 6 s. Total 527 s.
  Segment start (s) = 5 + sum of segment_seconds of all earlier segments.
  Multi-quote segments play sequentially from the segment start with
  0.5 s gaps: seg 4 = Xizhou 3.96 + Yan 4.63 + Qi 2.93 (12.52 s <= 13 s);
  seg 11 = Zhao 4.25 + Han 3.22 + Wei 3.55 (12.02 s <= 13 s);
  seg 21 = Han 5.06 + Xichu 3.50 (9.06 s <= 10 s).
  Single-quote segments play the one quote at the segment start.
  Quote order inside a segment follows voiceover_manifest.json order.

Pass 1: place each voiceover at its computed time -> voice_track_527s.wav
Pass 2: sidechaincompress music (voice as sidechain) + amix + alimiter
        -> mixed_final_527s.m4a (does NOT touch mixed_final.m4a 509s).
Gains / ducking identical to the approved 509s mix (mix_509s.py):
per-file normalize to -19 LUFS (TP capped at -1.5), sidechain
threshold 0.03 / ratio 8 / attack 50 / release 400, alimiter 0.95.
"""
import glob
import json
import os
import re
import subprocess
import sys

PROJ = "/Users/tanjian/china-history-5000"
FF = "/Users/tanjian/bin/ffmpeg"
CONFIG = os.path.join(PROJ, "full_video_v1_config.json")
MANIFEST = os.path.join(PROJ, "backups/20261205-6s-voiceover/voiceover_manifest.json")
QUOTES = os.path.join(PROJ, "audio_quotes")
MUSIC = os.path.join(PROJ, "music_final_era_527s.m4a")
VOICE_TRACK = os.path.join(PROJ, "voice_track_527s.wav")
MIXED = os.path.join(PROJ, "mixed_final_527s.m4a")
TOTAL_S = 527
OPENING_S = 5
GAP_S = 0.5

# playback order inside multi-quote segments (manifest order; stems
# verified against audio_quotes/ filenames)
MULTI_ORDER = {
    4: ["xizhou", "yan", "qi"],
    11: ["zhaoguo", "han", "wei"],
    21: ["han", "xichu"],
}


def run(cmd, label):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:])
        print(r.stderr[-3000:])
        raise SystemExit(f"FAILED: {label}")
    return r


def ff_duration(path):
    r = subprocess.run([FF, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        raise SystemExit(f"cannot read duration of {path}: {r.stderr[-500:]}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


TARGET_VOICE_LUFS = -19.0
MAX_VOICE_TP = -1.5


def measure_loudnorm(path):
    r = subprocess.run([FF, "-i", path, "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^}]*\}", r.stderr, re.S)
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"])


def main():
    with open(CONFIG) as f:
        cfg = json.load(f)
    segs = cfg["segments"]
    assert len(segs) == 83, f"expected 83 segments, got {len(segs)}"
    seg_start = {}
    t = float(OPENING_S)
    for i, s in enumerate(segs, start=1):
        seg_start[i] = t
        t += float(s["segment_seconds"])
    total_seg_s = t - OPENING_S
    print(f"segments total {total_seg_s:.0f}s + opening {OPENING_S}s + "
          f"closing 6s = {total_seg_s + 11:.0f}s (expect 527)")
    assert abs(total_seg_s + 11 - TOTAL_S) < 0.01

    with open(MANIFEST) as f:
        man = json.load(f)
    entries = man["manifest"]
    assert len(entries) == 44, f"expected 44 quotes, got {len(entries)}"

    # resolve each manifest entry to a file; multi segments use MULTI_ORDER
    placements = []  # (path, start_s, seg_no, state, ruler)
    seen_multi = {}
    for e in entries:
        seg = int(e["segment_no"])
        if seg in MULTI_ORDER:
            k = seen_multi.get(seg, 0)
            stem = MULTI_ORDER[seg][k]
            seen_multi[seg] = k + 1
            path = os.path.join(QUOTES, f"seg{seg:03d}_{stem}.mp3")
            if not os.path.exists(path):
                raise SystemExit(f"missing {path}")
        else:
            cands = sorted(glob.glob(os.path.join(
                QUOTES, f"seg{seg:03d}_*.mp3")))
            if len(cands) != 1:
                raise SystemExit(f"seg {seg}: expected 1 file, got {cands}")
            path = cands[0]
        placements.append([path, seg, e["state"], e["ruler"]])
    for seg, order in MULTI_ORDER.items():
        assert seen_multi.get(seg, 0) == len(order), \
            f"seg {seg}: manifest has {seen_multi.get(seg, 0)} quotes, order lists {len(order)}"

    # sequential placement inside each segment (0.5 s gaps)
    placed = []  # (path, delay_s, seg, state, ruler, dur)
    cursor = {}
    for path, seg, state, ruler in placements:
        dur = ff_duration(path)
        start = cursor.get(seg, seg_start[seg])
        seg_end = seg_start[seg] + float(segs[seg - 1]["segment_seconds"])
        if start + dur > seg_end + 0.01:
            raise SystemExit(
                f"seg {seg} {state}: quote {dur:.2f}s at {start:.2f}s "
                f"overruns segment end {seg_end:.2f}s")
        placed.append((path, start, seg, state, ruler, dur))
        cursor[seg] = start + dur + GAP_S
    print("placement table (seg, state, ruler, start_s, dur_s):")
    for path, start, seg, state, ruler, dur in placed:
        print(f"  seg {seg:2d} {state:6s} {ruler:12s} "
              f"start={start:7.2f}s dur={dur:.2f}s file={os.path.basename(path)}")

    # per-file gain: normalize each voice to TARGET_VOICE_LUFS, capped so TP stays <= MAX_VOICE_TP
    gains = {}
    for path, start, seg, state, ruler, dur in placed:
        I, TP = measure_loudnorm(path)
        g = min(TARGET_VOICE_LUFS - I, MAX_VOICE_TP - TP)
        gains[path] = g
        print(f"{os.path.basename(path)}: I={I:.2f} TP={TP:.2f} -> gain {g:+.2f} dB", flush=True)
    print("gain range: %.2f .. %.2f dB" % (min(gains.values()), max(gains.values())))

    # ---- Pass 1: voice-only track (per-file gain + adelay) ----
    inputs = []
    filt = []
    for i, (path, start, seg, state, ruler, dur) in enumerate(placed):
        inputs += ["-i", path]
        delay_ms = int(round(start * 1000))
        filt.append(f"[{i}:a]volume={gains[path]:+.2f}dB,adelay={delay_ms}|{delay_ms}[v{i}]")
    filt.append("".join(f"[v{i}]" for i in range(len(placed))) +
                f"amix=inputs={len(placed)}:duration=longest:normalize=0,aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={TOTAL_S}[vout]")
    cmd = [FF, "-y"] + inputs + ["-filter_complex", ";".join(filt),
                                  "-map", "[vout]", "-t", str(TOTAL_S), VOICE_TRACK]
    run(cmd, "pass1 voice track")
    print("voice_track_527s.wav duration:", ff_duration(VOICE_TRACK))

    # ---- Pass 2: sidechain ducking + mix + limiter ----
    fc = ("[0:a][1:a]sidechaincompress=threshold=0.03:ratio=8:attack=50:release=400:makeup=1[ducked];"
          "[ducked][1:a]amix=inputs=2:duration=longest:normalize=0[mixed];"
          "[mixed]alimiter=limit=0.95:level=false,aresample=48000,aformat=channel_layouts=stereo[out]")
    cmd = [FF, "-y", "-i", MUSIC, "-i", VOICE_TRACK,
           "-filter_complex", fc, "-map", "[out]", "-t", str(TOTAL_S),
           "-c:a", "aac", "-b:a", "192k", MIXED]
    run(cmd, "pass2 mix")
    print("mixed_final_527s.m4a duration:", ff_duration(MIXED))

    # ---- Verify: loudness + peak ----
    r = subprocess.run([FF, "-i", MIXED, "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^}]*\}", r.stderr, re.S)
    print("loudnorm measure:", m.group(0) if m else "n/a")
    r = subprocess.run([FF, "-i", MIXED, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "max_volume" in line or "mean_volume" in line:
            print(line.strip())
    print("DONE")


if __name__ == "__main__":
    main()
