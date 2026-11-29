"""Mix the guqin music with a CosyVoice v4 (baqi) Liu Bei quote variant.

Usage: python3 mix_sample_v4.py v4a   (or v4b)
- Music lowered to 0.35, ducked to 0.35*0.35 during the voice (3.0 s + quote)
  with 0.3 s smooth fades.
- Voice at natural level x1.0, placed at 3.0 s.
- Final peak normalised to -1 dB.
"""
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import subprocess, sys

tag = sys.argv[1] if len(sys.argv) > 1 else 'v4a'
D = '/home/hatch/workspace/vibe-knowledge/china-history-5000/audio_sample'

sr_m, music = wavfile.read(f'{D}/music_bg.wav')
sr_v, voice = wavfile.read(f'{D}/liubei_quote_cosyvoice_{tag}.wav')
assert sr_m == 44100, sr_m
voice = voice.astype(np.float64)
if voice.ndim > 1:
    voice = voice.mean(axis=1)
if sr_v != 44100:
    voice = resample_poly(voice, 147, 80)
music = music.astype(np.float64) / 32768.0
if music.ndim > 1:
    music = music.mean(axis=1)

bed = music * 0.35
env = np.ones_like(bed)
v_start, v_end = 3.0, 3.0 + len(voice) / 44100.0
fade = 0.3
i0, i1 = int(v_start * 44100), int(v_end * 44100)
f = int(fade * 44100)
env[i0 - f:i0] = np.linspace(1.0, 0.35, f)
env[i0:i1] = 0.35
env[i1:i1 + f] = np.linspace(0.35, 1.0, f)
bed = bed * env

out = bed.copy()
out[i0:i0 + len(voice)] += voice * 1.0

peak = np.max(np.abs(out))
out = out / peak * 0.891
wavfile.write(f'{D}/liubei_sample_{tag}.wav', 44100, (out * 32767).astype(np.int16))
print('mixed %s, %.1f s, pre-norm peak %.2f' % (tag, len(out) / 44100.0, peak))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/liubei_sample_{tag}.wav',
                '-c:a', 'libmp3lame', '-q:a', '3', f'{D}/liubei_sample_{tag}.mp3'],
               check=True)
print('mp3 written:', tag)

sr, d = wavfile.read(f'{D}/liubei_sample_{tag}.wav')
x = d.astype(np.float64) / 32768.0
v = x[int(3.0*44100):int((3.0+len(voice)/44100.0)*44100)]
m = x[int(22.0*44100):int(27.0*44100)]
print('%s voice region mean %.1f dB, music-only region mean %.1f dB' % (
    tag, 20*np.log10(np.mean(np.abs(v))+1e-12), 20*np.log10(np.mean(np.abs(m))+1e-12)))
