#!/bin/bash
# Render the 287 s music: MIDI -> WAV (FluidSynth, 48 kHz) -> trim to
# exactly 287 s + afade in (0-5 s) / out (281-287 s) -> loudnorm 1st pass
# (measure only, prints JSON). The 2nd pass uses the measured values
# (run render_music_287s_pass2.sh after this, or the commands it holds).
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv-music/bin/python
$PY compose_music_287s.py

fluidsynth -ni -g 0.8 -o synth.sample-rate=48000 \
  -F music_master_48k_287s_raw.wav \
  /usr/share/sounds/sf2/FluidR3_GM.sf2 music_full_287s.mid

# FluidSynth reverb tail runs past the MIDI end: trim to exactly 287 s,
# fade in over the 5 s opening, fade out over the 6 s closing.
ffmpeg -y -v error -i music_master_48k_287s_raw.wav \
  -af "atrim=0:287,afade=t=in:st=0:d=5,afade=t=out:st=281:d=6" \
  -ar 48000 music_master_48k_287s_faded.wav

echo "--- 1st pass loudnorm measurement (faded WAV) ---"
ffmpeg -i music_master_48k_287s_faded.wav \
  -af "loudnorm=I=-16:TP=-1:LRA=11:print_format=json" -f null - 2>&1 \
  | grep -A 12 '"input_i"'
echo "--- durations ---"
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1 music_master_48k_287s_faded.wav
