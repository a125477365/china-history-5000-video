"""Mix the guqin music and the Liu Bei quote deterministically in numpy.

- Music lowered to 0.35, ducked to 0.35*0.35 during the voice (3.0-9.2 s)
  with 0.3 s smooth fades.
- Voice boosted x2.5, placed at 3.0 s.
- Final peak normalised to -1 dB.
"""
import numpy as np
from scipy.io import wavfile
import subprocess, os

D = '/home/hatch/workspace/vibe-knowledge/china-history-5000/audio_sample'

# Decode the voice mp3 to wav first.
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/liubei_quote.mp3',
                f'{D}/liubei_quote.wav'], check=True)

sr_m, music = wavfile.read(f'{D}/music_bg.wav')
sr_v, voice = wavfile.read(f'{D}/liubei_quote.wav')
assert sr_m == 44100, sr_m
from scipy.signal import resample_poly
voice = voice.astype(np.float64) / 32768.0
if voice.ndim > 1:
    voice = voice.mean(axis=1)
# TTS is 24 kHz -> resample to 44.1 kHz (147/80).
if sr_v != 44100:
    voice = resample_poly(voice, 147, 80)
music = music.astype(np.float64) / 32768.0
if music.ndim > 1:
    music = music.mean(axis=1)

# Music bed.
bed = music * 0.35

# Duck envelope: 1.0 outside the voice, 0.35 during it, 0.3 s fades.
env = np.ones_like(bed)
v_start, v_end = 3.0, 3.0 + len(voice) / 44100.0
fade = 0.3
i0, i1 = int(v_start * 44100), int(v_end * 44100)
f = int(fade * 44100)
env[i0 - f:i0] = np.linspace(1.0, 0.35, f)
env[i0:i1] = 0.35
env[i1:i1 + f] = np.linspace(0.35, 1.0, f)
bed = bed * env

# Voice on top, boosted.
out = bed.copy()
out[i0:i0 + len(voice)] += voice * 2.5

# Normalise peak to -1 dB (0.891).
peak = np.max(np.abs(out))
out = out / peak * 0.891
wavfile.write(f'{D}/liubei_sample.wav', 44100, (out * 32767).astype(np.int16))
print('mixed, %.1f s, pre-norm peak %.2f' % (len(out) / 44100.0, peak))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/liubei_sample.wav',
                '-c:a', 'libmp3lame', '-q:a', '3', f'{D}/liubei_sample.mp3'],
               check=True)
print('mp3 written')
