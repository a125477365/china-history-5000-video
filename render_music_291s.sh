#!/bin/bash
# Render the 291 s music: MIDI -> WAV (FluidSynth, 48 kHz) -> trim to
# exactly 291 s + afade in (0-5 s) / out (285-291 s) -> loudnorm 1st pass
# (measure only, prints JSON). The 2nd pass uses the measured values
# (see MUSIC_291s_NOTE.md for the exact command).
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv-music/bin/python
$PY compose_music_291s.py

fluidsynth -ni -g 0.8 -o synth.sample-rate=48000 \
  -F music_master_48k_291s_raw.wav \
  /usr/share/sounds/sf2/FluidR3_GM.sf2 music_full_291s.mid

# FluidSynth reverb tail runs past the MIDI end: trim to exactly 291 s,
# fade in over the 5 s opening, fade out over the 6 s closing (285-291 s).
ffmpeg -y -v error -i music_master_48k_291s_raw.wav \
  -af "atrim=0:291,afade=t=in:st=0:d=5,afade=t=out:st=285:d=6" \
  -ar 48000 music_master_48k_291s_faded.wav

echo "--- 1st pass loudnorm measurement (faded WAV) ---"
ffmpeg -i music_master_48k_291s_faded.wav \
  -af "loudnorm=I=-16:TP=-1:LRA=11:print_format=json" -f null - 2>&1 \
  | grep -A 12 '"input_i"'
echo "--- durations ---"
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1 music_master_48k_291s_faded.wav
