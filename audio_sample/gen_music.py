"""Generate a calm pentatonic plucked-string (guqin-like) background sample.

Karplus-Strong plucked strings via scipy lfilter (fast, C implementation),
plus a low drone. Pentatonic (gong mode) on A: A C D E G.
Slow, sparse, contemplative -- for the Liu Bei quote sample.
"""
import numpy as np
from scipy.signal import lfilter
from scipy.io import wavfile

SR = 44100

def pluck(freq, dur, decay=0.996, amp=0.8):
    """One plucked string note, Karplus-Strong, length dur seconds."""
    n = int(SR * dur)
    N = max(2, int(round(SR / freq)))
    # excitation: short noise burst, one period long
    exc = np.random.uniform(-1, 1, N)
    # feedback comb: y[n] = x[n] + 0.5*decay*(y[n-N] + y[n-N-1])
    a = np.zeros(N + 2)
    a[0] = 1.0
    a[N] = -0.5 * decay
    a[N + 1] = -0.5 * decay
    y = lfilter([1.0], a, np.concatenate([exc, np.zeros(n)]))
    # gentle lowpass to soften the pick attack
    y = lfilter([0.25, 0.5, 0.25], [1.0], y)
    return y[:n] * amp

def note(name):
    freqs = {
        'A2': 110.00, 'C3': 130.81, 'D3': 146.83, 'E3': 164.81, 'G3': 196.00,
        'A3': 220.00, 'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'G4': 392.00,
        'A4': 440.00, 'C5': 523.25, 'E5': 659.25,
    }
    return freqs[name]

# Melody: (note, start_sec, dur_sec, amp) -- slow, sparse, guqin-like.
# Voice (the quote) will sit at ~3.0-9.2 s, so keep the melody gentle there.
melody = [
    ('A3', 0.0, 3.0, 0.55),
    ('E4', 1.2, 2.5, 0.35),
    ('C4', 2.6, 3.0, 0.45),
    ('D4', 4.0, 2.5, 0.30),
    ('A3', 5.4, 3.0, 0.40),
    ('E4', 7.0, 2.5, 0.30),
    ('G4', 8.6, 3.0, 0.35),
    ('E4', 10.2, 3.0, 0.45),
    ('C4', 11.8, 3.0, 0.40),
    ('A3', 13.4, 3.5, 0.55),
    ('D4', 15.2, 2.5, 0.30),
    ('E4', 16.6, 2.5, 0.35),
    ('C5', 18.2, 3.0, 0.30),
    ('A4', 20.0, 3.0, 0.40),
    ('G4', 21.6, 2.5, 0.30),
    ('E4', 23.0, 3.0, 0.45),
    ('C4', 24.8, 3.0, 0.40),
    ('A3', 26.4, 4.0, 0.55),
]

TOTAL = 31.0
mix = np.zeros(int(SR * TOTAL))
for name, start, dur, amp in melody:
    y = pluck(note(name), dur, amp=amp)
    s = int(start * SR)
    e = min(len(mix), s + len(y))
    mix[s:e] += y[:e - s]

# Low drone: A2 sine, very quiet, with slow swell.
t = np.arange(len(mix)) / SR
drone = 0.06 * np.sin(2 * np.pi * 110.0 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 12.0))
mix += drone

# Fade in (0.5 s) and fade out (last 3 s).
fi = int(0.5 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
fo = int(3.0 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)

# Normalize to -3 dB peak, then a gentle overall level.
peak = np.max(np.abs(mix))
mix = mix / peak * 0.7
wavfile.write('/home/hatch/workspace/vibe-knowledge/china-history-5000/audio_sample/music_bg.wav',
              SR, (mix * 32767).astype(np.int16))
print('music written, %.1f s, peak %.2f' % (TOTAL, peak))
