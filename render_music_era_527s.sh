#!/bin/bash
# Render the 527 s era music: MIDI -> WAV (FluidSynth, 48 kHz) -> trim to
# exactly 527 s + afade in (0-5 s) / out (521-527 s) -> loudnorm two-pass
# (I=-16 LUFS, TP=-2.5 in the normaliser; AAC lifts true peak ~1 dB so
# the finished m4a should land at TP ~ -1.2, i.e. <= -1 dBTP) -> AAC 192k.
# Then verify: duration 527.000 s, loudness ~-16 LUFS, TP <= -1 dBTP,
# decode check, md5, sizes.
#
# Outputs (new names; the 509 s files are untouched):
#   music_full_era_527s.mid            (from compose_music_era_527s.py)
#   music_master_era_527s_48k_raw.wav  FluidSynth render (reverb tail)
#   music_master_era_527s_48k_faded.wav trimmed 527 s + fades
#   music_master_era_527s_48k_norm.wav  loudnormed WAV master
#   music_final_era_527s.m4a           AAC 192k (for film assembly)
set -euo pipefail
cd "$(dirname "$0")"

PY=~/.venvs/china5000/bin/python
$PY compose_music_era_527s.py

fluidsynth -ni -g 0.8 -o synth.sample-rate=48000 \
  -F music_master_era_527s_48k_raw.wav \
  /usr/share/sounds/sf2/FluidR3_GM.sf2 music_full_era_527s.mid

# FluidSynth reverb tail runs past the MIDI end: trim to exactly 527 s,
# fade in over the 5 s opening, fade out over the 6 s closing.
ffmpeg -y -v error -i music_master_era_527s_48k_raw.wav \
  -af "atrim=0:527,afade=t=in:st=0:d=5,afade=t=out:st=521:d=6" \
  -ar 48000 music_master_era_527s_48k_faded.wav

echo "--- 1st pass loudnorm measurement (faded WAV) ---"
ffmpeg -i music_master_era_527s_48k_faded.wav \
  -af "loudnorm=I=-16:TP=-2.5:LRA=11:print_format=json" -f null - 2>&1 \
  | sed -n '/{/,/}/p' > /tmp/loudnorm_era_527s.json
cat /tmp/loudnorm_era_527s.json

python3 - <<'EOF'
import json
d = json.load(open('/tmp/loudnorm_era_527s.json'))
with open('/tmp/loudnorm_era_527s_vals.sh', 'w') as f:
    for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh',
              'target_offset'):
        f.write(f"{k}={d[k]}\n")
print('measured:', {k: d[k] for k in
                    ('input_i', 'input_tp', 'input_lra', 'input_thresh',
                     'target_offset')})
EOF
# shellcheck disable=SC1091
source /tmp/loudnorm_era_527s_vals.sh

echo "--- 2nd pass loudnorm (TP=-2.5) ---"
ffmpeg -y -v error -i music_master_era_527s_48k_faded.wav \
  -af "loudnorm=I=-16:TP=-2.5:LRA=11:measured_I=${input_i}:measured_TP=${input_tp}:measured_LRA=${input_lra}:measured_thresh=${input_thresh}:offset=${target_offset}:linear=true" \
  -ar 48000 music_master_era_527s_48k_norm.wav

echo "--- AAC 192k ---"
ffmpeg -y -v error -i music_master_era_527s_48k_norm.wav \
  -c:a aac -b:a 192k music_final_era_527s.m4a

echo "--- verification ---"
ffprobe -v error -show_entries format=duration,size \
  -of default=noprint_wrappers=1 music_final_era_527s.m4a
ffmpeg -i music_final_era_527s.m4a \
  -af "loudnorm=I=-16:TP=-1:LRA=11:print_format=json" -f null - 2>&1 \
  | sed -n '/{/,/}/p'
ffmpeg -v error -i music_final_era_527s.m4a -f null - && echo "decode OK"
md5sum music_final_era_527s.m4a music_master_era_527s_48k_norm.wav
ls -l music_final_era_527s.m4a music_master_era_527s_48k_norm.wav \
  music_full_era_527s.mid
