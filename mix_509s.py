"""Mix 39 Edge-TTS voiceovers + 509s era music with sidechain ducking.
Run on Mac: cd /Users/tanjian/china-history-5000 && .venv/bin/python mix_509s.py
(or any python3; only uses subprocess + ffmpeg at /Users/tanjian/bin/ffmpeg)

Pass 1: place each voiceover at its segment start (5 + (n-1)*6 s) -> voice_track.wav
Pass 2: sidechaincompress music (voice as sidechain) + amix + alimiter -> mixed_final.m4a
"""
import json, os, re, subprocess, sys

PROJ = "/Users/tanjian/china-history-5000"
FF = "/Users/tanjian/bin/ffmpeg"
MANIFEST = os.path.join(PROJ, "backups/20261205-6s-voiceover/voiceover_manifest.json")
QUOTES = os.path.join(PROJ, "audio_quotes")
MUSIC = os.path.join(PROJ, "music_final_era_509s.m4a")
VOICE_TRACK = os.path.join(PROJ, "voice_track.wav")
MIXED = os.path.join(PROJ, "mixed_final.m4a")
TOTAL_S = 509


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
    with open(MANIFEST) as f:
        d = json.load(f)
    # segment_no -> filename
    files = {}
    for fn in os.listdir(QUOTES):
        if fn.startswith("seg") and fn.endswith(".mp3"):
            seg = int(fn[3:6])
            files[seg] = os.path.join(QUOTES, fn)
    # unique voiced segments (manifest has 44 entries over 39 segments)
    segs = sorted(set(e["segment_no"] for e in d["manifest"]))
    print("voiced segments:", len(segs), segs)
    missing = [s for s in segs if s not in files]
    if missing:
        raise SystemExit(f"missing voiceover files for segments: {missing}")

    # per-file gain: normalize each voice to TARGET_VOICE_LUFS, capped so TP stays <= MAX_VOICE_TP
    gains = {}
    for seg in segs:
        I, TP = measure_loudnorm(files[seg])
        g = min(TARGET_VOICE_LUFS - I, MAX_VOICE_TP - TP)
        gains[seg] = g
        print(f"seg {seg}: I={I:.2f} TP={TP:.2f} -> gain {g:+.2f} dB", flush=True)
    print("gain range: %.2f .. %.2f dB" % (min(gains.values()), max(gains.values())))

    # ---- Pass 1: voice-only track (per-file gain + adelay) ----
    inputs = []
    filt = []
    for i, seg in enumerate(segs):
        inputs += ["-i", files[seg]]
        delay_ms = int((5 + (seg - 1) * 6) * 1000)
        filt.append(f"[{i}:a]volume={gains[seg]:+.2f}dB,adelay={delay_ms}|{delay_ms}[v{i}]")
    filt.append("".join(f"[v{i}]" for i in range(len(segs))) +
                f"amix=inputs={len(segs)}:duration=longest:normalize=0,aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={TOTAL_S}[vout]")
    cmd = [FF, "-y"] + inputs + ["-filter_complex", ";".join(filt),
                                  "-map", "[vout]", "-t", str(TOTAL_S), VOICE_TRACK]
    run(cmd, "pass1 voice track")
    print("voice_track.wav duration:", ff_duration(VOICE_TRACK))

    # ---- Pass 2: sidechain ducking + mix + limiter ----
    # voice track already normalized to -19 LUFS per file; strong ducking (ratio 8)
    fc = ("[0:a][1:a]sidechaincompress=threshold=0.03:ratio=8:attack=50:release=400:makeup=1[ducked];"
          "[ducked][1:a]amix=inputs=2:duration=longest:normalize=0[mixed];"
          "[mixed]alimiter=limit=0.95:level=false,aresample=48000,aformat=channel_layouts=stereo[out]")
    cmd = [FF, "-y", "-i", MUSIC, "-i", VOICE_TRACK,
           "-filter_complex", fc, "-map", "[out]", "-t", str(TOTAL_S),
           "-c:a", "aac", "-b:a", "192k", MIXED]
    run(cmd, "pass2 mix")
    print("mixed_final.m4a duration:", ff_duration(MIXED))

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
