"""Compose the 527 s era-by-era background music for the China 5000-year video.

527 s version (per-segment lengths, user 2026-12-05 19:20): seg 4
(-1046) and seg 11 (-403) are 13 s, seg 21 (-206) is 10 s, the other
80 segments are 6 s. 80x6 + 13 + 13 + 10 = 516 s of segments + 5 s
opening + 6 s closing = 527 s. Segment boundaries are cumulative from
SEG_SECONDS below (segment n no longer starts at 5 + (n-1)*6).

Built from compose_music_era_509s.py (which is NOT touched by this
script, nor is music_final_era_509s.m4a): same era orchestration
(era_music.json, 11 eras), same instruments, same taboos, same
deterministic seeds — only the segment boundaries and total length
change. Segments before seg 4 are note-identical to the 509 s version;
later segments keep the same melodic content, shifted in time, with
the lengthened segments (4/11/21) continuing their random-walk
melodies for the extra seconds.

Route (same as the verified 343 s chain, MUSIC_TOOLCHAIN.md):
  pretty_midi composition -> FluidSynth + FluidR3_GM.sf2 -> 48 kHz WAV
  -> loudnorm two-pass (I=-16 LUFS, TP=-2.5; AAC lifts TP ~1 dB so the
  finished m4a lands at TP ~ -1.2) -> fade in 0-5 s / out 521-527 s
  -> AAC 192k.

Era mapping (authoritative source):
  backups/20261205-6s-voiceover/era_music.json (83 segments, continuous
  1-83) + era_music.md. 11 eras E01-E11b, each with its own lead /
  accompaniment / drone / drums / mode / BPM. This script reads the
  JSON directly and asserts the mapping (segment numbers, years,
  times) before composing, so a drifted mapping fails loudly.

Composition method (same skeleton as compose_music_chinese.py, which
is the starting point; that file and music_final_chinese.m4a are NOT
touched by this script):
  - Pentatonic throughout, except E09 (north-qu seven-tone: passing
    F# 66 / B 71) and E11b (the only non-pentatonic passage: C major,
    choir + church organ, Taiping hymn style).
  - Gong mode (tonic C) for peaceful eras, Yu mode (tonic A) for war /
    grief eras. Same 5 pitch classes; tonic / drone differs.
  - One 4-note motif (G-A-C-D) at the opening, at every unification
    segment, and at the closing.
  - Period tempo (56-104 BPM) is expressed as NOTE DENSITY on a fixed
    120 BPM grid (8th = 0.25 s): slow eras sparse, fast eras dense.
    No literal per-segment MIDI tempo change (same reason as before).
  - One sustained tonic+fifth pad per ERA (not per period) on the
    era's drone instrument, starting 1 s before the era's first
    segment and overlapping 1 s into the next era: this is the short
    crossfade at era boundaries (VERIFICATION_D §1.5). The melody is
    continuous, so there are no hard cuts at segment boundaries.
  - War segments are ~3 dB louder (velocity 105 vs 78) and add denser
    drums. Peaceful segments are sparse with a slow heartbeat.
  - E09 (Mongol-Yuan) uses NO drum kit at all: only the wood block
    (拍板, Hi Wood Block 76). This is the strongest era marker in
    the whole film and is deliberate (散曲清唱不用锣鼓).
  - E11b (Taiping, segments 81-82) is the only non-pentatonic
    passage: Choir Aahs + Church Organ, C major, no drums.
  - 1644 segment: calm gong for the first ~4.4 s, tense yu after
    1840 (73% through), war drums strengthened in the second half
    (same intra-segment split as the 343 s version).
  - 1912 segment: drums only in the first 3 s, then dulcimer solo
    to close the film. 1864 segment: choir only in the first 3 s,
    organ solo to end the hymn.

TABOOS (user-set, enforced by assertions at the end of main()):
  - NO Koto (GM 107) anywhere in the film.
  - Flute (GM 73) NEVER leads. It appears only as a rare ornament
    (peaceful segments, every 5th segment, 1.5 s, velocity <= 45)
    in E04/E05/E07/E08, and as a quiet second voice (velocity <= 60)
    under the dulcimer lead in E10 (Ming Kunqu compromise: the
    historical lead is the qudi, but the user banned flute-as-lead
    for sounding Japanese; see era_music.md E10 note).

Outputs (new names; the 509 s files are untouched):
  music_full_era_527s.mid           full 527 s MIDI
  music_segments_era_527s/seg_XX.mid one MIDI per segment (reference)
  (Rendering to WAV + loudnorm + AAC is done by
  render_music_era_527s.sh.)

Deterministic: melody random walk seeded by segment index.

(2026-12-05: 527 s era version. Built from compose_music_era_509s.py
+ backups/20261205-6s-voiceover/era_music.json. Differences from the
509 s version: per-segment lengths (seg 4/11: 13 s, seg 21: 10 s,
rest 6 s); segment boundaries are cumulative, so the era_music.json
time_start_s / time_end_s fields (6 s grid) are NOT asserted here —
only segment order, year and era are. Everything else (eras,
instruments, taboos, seeds) is identical.)
"""
import json
import os
import random
import sys

import pretty_midi

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

FPS = 24
TOTAL_S = 527.0
OPEN_S = 5.0
SEG_S = 6.0  # default segment length; overridden per segment below
N_SEG = 83
# Per-segment lengths in seconds (user 2026-12-05 19:20): seg 4 and
# seg 11 are 13 s, seg 21 is 10 s, the other 80 are 6 s (0-based
# indices 3, 10, 20). Sum = 516 s; 5 + 516 + 6 = 527 s.
SEG_SECONDS = [13 if i in (3, 10) else 10 if i == 20 else 6
               for i in range(N_SEG)]
SEG_STARTS = [OPEN_S + sum(SEG_SECONDS[:i]) for i in range(N_SEG)]
CLOSE_S = SEG_STARTS[-1] + SEG_SECONDS[-1]  # 521.0 (closing 521-527)

# GM programs (pretty_midi value = GM doc number - 1).
# NO KOTO (107) ANYWHERE. Flute (73) never leads.
OCARINA = 79       # xun substitute (E01 lead)
BELLS = 14         # tubular bells, bianzhong substitute (E02/E03 lead)
CONTRABASS = 43    # low root drone
HARP = 46          # guqin / konghou / se substitute (E05/E07/E08 lead)
HARMONICA = 22     # sheng substitute
PANFLUTE = 75      # paixiao substitute (E02 accent)
DULCIMER = 15      # yangqin / zheng substitute (E04/E10 lead)
NYLON = 24         # acoustic guitar (nylon), pipa substitute (E06 lead)
FLUTE = 73         # dizi substitute: ornament only, NEVER lead
OBOE = 68          # jia / bili / suona substitute (E11 lead)
CELLO = 42         # erhu substitute (singing under-voice / mournful lines)
STRINGS = 48       # string ensemble (pad)
SITAR = 104        # silk-road colour (E06 second lead, hu music)
TAMBOURINE = 54    # linggu / paiban auxiliary (E06)
FIDDLE = 110       # huqin / matouqin substitute (E09 lead, E11 jinghu)
SHAMISEN = 106     # sanxian substitute (E09/E10/E11)
CHOIR = 52         # choir aahs (E11b lead: Taiping hymn)
ORGAN = 19         # church organ (E11b second voice)

# Drum channel notes.
BASS_DRUM = 36     # bass drum 1
SIDE_STICK = 37    # side stick (paiban, E07/E09-era alternative)
SNARE = 38         # acoustic snare (jiegu dense pulse, E06)
FLOOR_TOM = 41     # low floor tom (war drum)
CRASH = 49         # crash cymbal 1 (use sparingly)
CHINESE_CYM = 52   # chinese cymbal (guchui / wuchang cymbals)
HI_WOOD = 76       # hi wood block (paiban / zhu)
LOW_WOOD = 77      # low wood block (yu, E02 closing)

# Scales (MIDI note numbers, C4=60).
SCALE_PENTA = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81]            # gong/yu
SCALE_SEVEN = [60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78, 79, 81, 83]  # E09
SCALE_MAJOR = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83]  # E11b
MOTIF = [67, 69, 72, 74]  # G4 A4 C5 D5

# Segments whose founding is a unification: motif reprise at segment start.
UNIFICATION_YEARS = {-221, -202, 265, 581, 618, 960, 1271, 1368, 1644}

VEL_PEACE = 78
VEL_WAR = 105

# (period start year, bpm, mode, mood) — mood map carried over from
# compose_music_chinese.py (approved). mode: 'gong' peaceful, 'yu'
# war/grief. mood: 'peace' | 'war' | 'grief'. Era orchestration below
# overrides the instruments; this table only decides mood/velocity.
PERIODS = [
    (-2600, 60,  'gong', 'peace'),   # 三皇五帝 mysterious
    (-2070, 66,  'gong', 'peace'),   # 夏朝
    (-1600, 72,  'gong', 'peace'),   # 商朝 calm->tense (bells)
    (-1046, 72,  'gong', 'peace'),   # 西周 solemn (bells)
    (-770,  80,  'gong', 'peace'),   # 春秋 flowing
    (-475,  100, 'yu',   'war'),     # 战国
    (-221,  104, 'yu',   'war'),     # 秦朝 (unification)
    (-202,  76,  'gong', 'peace'),   # 西汉 grand (unification)
    (9,     88,  'yu',   'war'),     # 新朝 uneasy
    (25,    76,  'gong', 'peace'),   # 东汉
    (220,   104, 'yu',   'war'),     # 三国
    (265,   84,  'gong', 'peace'),   # 西晋 calm->tense (unification)
    (317,   108, 'yu',   'war'),     # 东晋十六国 most urgent
    (420,   100, 'yu',   'war'),     # 南北朝 (cello)
    (581,   80,  'gong', 'peace'),   # 隋朝 grand (unification)
    (618,   84,  'gong', 'peace'),   # 唐朝 grand (unification, sitar)
    (907,   100, 'yu',   'war'),     # 五代
    (960,   80,  'gong', 'peace'),   # 北宋 elegant (harp, unification)
    (1127,  88,  'yu',   'grief'),   # 南宋 (cello)
    (1206,  112, 'yu',   'war'),     # 大蒙古国 fastest
    (1271,  96,  'yu',   'war'),     # 元朝 urgent->calm (unification)
    (1368,  84,  'gong', 'peace'),   # 明朝 grand (unification)
    (1644,  76,  'gong', 'peace'),   # 清朝 solemn; 1840+ tense (unification)
    (1912,  88,  'gong', 'peace'),   # 民国 closing
]

# E04 war / guchui segments, per era_music.json E04 note:
# (-221, -207, -202, 9, 23) add jia (oboe) + cymbals, 104 BPM.
# (The PERIODS table already gives war for -221/-207/9/23; only -202
# differs: a war segment inside a peaceful period.)
E04_WAR_YEARS = {-221, -207, -202, 9, 23}

# Per-era orchestration, transcribed from era_music.json.
#   lead: main melody instrument (program)
#   drone: era pad instrument (program)
#   scale: 'penta' | 'seven' | 'major'
#   mode: 'gong' | 'yu' (tonic C / A; E11b uses 'major')
#   bpm: era tempo (note density is derived from it)
#   step: eighth-note grid steps between melody notes (None = from bpm)
#   dur_mult: note length multiplier (2.0 = long held notes)
#   drums: drum-pattern key (see add_drums)
#   vel_scale: velocity multiplier (E07 is one notch quieter than Tang)
#   passing_prob: probability a melody note becomes a 66/71 passing tone
ERA_CFG = {
    'E01': dict(lead=OCARINA, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=56, step=6, drums='e01'),
    'E02': dict(lead=BELLS, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=60, step=4, drums='e02'),
    'E03': dict(lead=BELLS, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=72, step=4, drums='e03'),
    'E04': dict(lead=DULCIMER, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=76, step=2, drums='e04',
                arc=[(0, 4, 4), (4, 6, 2)]),
    'E05': dict(lead=HARP, drone=STRINGS, scale='penta',
                mode='yu', bpm=80, step=2, drums='e05'),
    'E06': dict(lead=NYLON, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=100, step=1, drums='e06',
                arc=[(0, 2, 4), (2, 4, 2), (4, 6, 1)]),
    'E07': dict(lead=NYLON, drone=CONTRABASS, scale='penta',
                mode='yu', bpm=84, step=2, drums='e07', vel_scale=0.85),
    'E08': dict(lead=HARP, drone=STRINGS, scale='penta',
                mode='gong', bpm=76, step=4, dur_mult=2.0, drums='e08',
                passing_prob=0.15),
    'E09': dict(lead=FIDDLE, drone=CONTRABASS, scale='seven',
                mode='gong', bpm=92, step=1, drums='e09'),
    'E10': dict(lead=DULCIMER, drone=STRINGS, scale='penta',
                mode='gong', bpm=64, step=4, dur_mult=2.0, drums='e10'),
    'E11': dict(lead=OBOE, drone=CONTRABASS, scale='penta',
                mode='gong', bpm=96, step=1, drums='e11'),
    'E11b': dict(lead=CHOIR, drone=ORGAN, scale='major',
                 mode='major', bpm=72, step=2, drums='none'),
}

SCALES = {'penta': SCALE_PENTA, 'seven': SCALE_SEVEN, 'major': SCALE_MAJOR}


def period_for_year(year):
    """Return (bpm, mode, mood) for the period containing `year`."""
    cur = PERIODS[0]
    for p in PERIODS:
        if year >= p[0]:
            cur = p
        else:
            break
    return cur[1], cur[2], cur[3]


def tonic_midi(mode):
    if mode == 'yu':
        return 57  # A3
    return 60     # C4 (gong / major / seven)


def density_step(bpm):
    """8th-note grid steps between melody notes for this BPM."""
    if bpm <= 72:
        return 4   # quarter notes (sparse)
    if bpm <= 88:
        return 2   # 8th notes
    return 1       # every 8th (dense)


def melody_for_segment(seg_idx, scale, mode, t0, t1, start_on_motif=False,
                       vel=VEL_PEACE, step=None, dur_mult=1.0, arc=None,
                       passing_prob=0.0, seed_off=0):
    """Pentatonic (or seven-tone / major) random-walk melody for one segment.

    A D-second segment = D*4 eighth-note grid slots (0.25 s each).
    Deterministic (seeded by segment index). Returns list of
    (pitch, start, end, vel). `arc` is a list of (rel_start_s,
    rel_end_s, step) for multi-part segments (E04 daqu arc, E06
    sanxu-zhongxu-qupo arc); past the arc's end the last step is
    reused, so lengthened segments keep walking to their own end."""
    rng = random.Random(1000 + seg_idx + seed_off)
    grid = []
    t = t0
    while t < t1 - 1e-9:
        grid.append(round(t, 6))
        t += 0.25

    def step_at(slot_t):
        if arc:
            rel = slot_t - t0
            for (a, b, s) in arc:
                if a <= rel < b:
                    return s
            return arc[-1][2]
        return step

    # scale-degree walk; start near the tonic area.
    deg = 4 if mode == 'yu' else 2
    notes = []
    pos = 0
    if start_on_motif:
        for j, p in enumerate(MOTIF):
            if j < len(grid):
                notes.append((p, grid[j], grid[j] + 0.25, vel))
        pos = 4
    k = pos
    while k < len(grid):
        s = step_at(grid[k])
        deg += rng.choice([-2, -1, -1, 1, 1, 2])
        deg = max(0, min(len(scale) - 1, deg))
        pitch = scale[deg]
        if passing_prob and rng.random() < passing_prob:
            # seven-tone passing tones (E08 Jiang Kui usage): bian-zhi
            # F# (66) next to E/G, bian-gong B (71) next to A/C.
            if pitch in (64, 67):
                pitch = 66
            elif pitch in (69, 72):
                pitch = 71
        dur = 0.25 * s * dur_mult
        notes.append((pitch, grid[k], min(grid[k] + dur, t1), vel))
        k += s
    # end on the tonic for closure
    if notes:
        last_pitch = tonic_midi(mode)
        p, s, e, v = notes[-1]
        if e - s >= 0.25:
            notes[-1] = (last_pitch, s, e, v)
    return notes


def sparse_walk(inst, seg_idx, scale, t0, t1, interval, vel, dur,
                pitch_offset=0, seed_off=0):
    """Sparse accompaniment line: a slow random walk, one note every
    `interval` seconds. Used for harp / guitar / dulcimer / sheng
    accompaniment voices."""
    rng = random.Random(2000 + seg_idx + seed_off)
    deg = rng.randrange(len(scale))
    t = t0
    while t < t1 - 1e-9:
        deg += rng.choice([-1, 0, 1])
        deg = max(0, min(len(scale) - 1, deg))
        inst.notes.append(pretty_midi.Note(
            velocity=vel, pitch=scale[deg] + pitch_offset,
            start=t, end=min(t + dur, t1)))
        t += interval


def parallel_line(inst, mel_notes, pitch_offset, vel, every=1, dur_mult=1.0):
    """Play a parallel line from an existing melody: same rhythm (or
    every `every`-th note), transposed by `pitch_offset`."""
    for j, (pitch, s, e, v) in enumerate(mel_notes):
        if j % every == 0:
            inst.notes.append(pretty_midi.Note(
                velocity=vel, pitch=pitch + pitch_offset,
                start=s, end=min(s + (e - s) * dur_mult, e + 0.5)))


def under_voice(inst, mel_notes, t1, vel_drop=25):
    """Cello under-voice: every other melody note, one octave lower,
    legato (held until the next selected note)."""
    sel = [n for j, n in enumerate(mel_notes) if j % 2 == 0]
    for k, (pitch, s, e, v) in enumerate(sel):
        nxt = sel[k + 1][1] if k + 1 < len(sel) else t1
        inst.notes.append(pretty_midi.Note(
            velocity=max(50, v - vel_drop), pitch=pitch - 12,
            start=s, end=nxt))


def add_drums(drums, key, mood, t0, t1, vel_scale=1.0, war=False):
    """Era-specific drum patterns. `war` = war segment (denser/louder).
    Peaceful segments keep the slow heartbeat; war segments keep the
    0.5 s pulse (same distinction as the 343 s version). E09 ignores
    both: wood block only, no drum kit, whatever the mood."""
    def v(x):
        return max(30, min(127, int(x * vel_scale)))

    if key == 'none':
        return
    if key == 'e01':
        # xun era: drum only on the bar's first beat; floor tom rare.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(70), pitch=BASS_DRUM, start=t, end=t + 0.4))
            t += 2.0
        drums.notes.append(pretty_midi.Note(
            velocity=v(60), pitch=FLOOR_TOM, start=t0 + 4.0, end=t0 + 4.4))
    elif key == 'e02':
        # zhou ritual: light bass drum every beat; zhu at segment start,
        # yu at segment end.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(60), pitch=BASS_DRUM, start=t, end=t + 0.3))
            t += 1.0
        drums.notes.append(pretty_midi.Note(
            velocity=v(70), pitch=HI_WOOD, start=t0, end=t0 + 0.3))
        drums.notes.append(pretty_midi.Note(
            velocity=v(70), pitch=LOW_WOOD, start=t1 - 0.3, end=t1))
    elif key == 'e03':
        if war:
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(90), pitch=BASS_DRUM, start=t, end=t + 0.4))
                t += 1.0
            t = t0 + 0.5
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(85), pitch=FLOOR_TOM, start=t, end=t + 0.3))
                t += 1.0
        else:
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(68), pitch=BASS_DRUM, start=t, end=t + 0.4))
                t += 2.0
    elif key == 'e04':
        if war:
            # marching guchui drums + cymbal
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(95), pitch=BASS_DRUM, start=t, end=t + 0.4))
                t += 1.0
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(90), pitch=FLOOR_TOM, start=t, end=t + 0.3))
                t += 0.5
            drums.notes.append(pretty_midi.Note(
                velocity=v(55), pitch=CHINESE_CYM, start=t0 + 3.0,
                end=t0 + 3.6))
        else:
            drums.notes.append(pretty_midi.Note(
                velocity=v(68), pitch=BASS_DRUM, start=t0, end=t0 + 0.4))
            t = t0 + 1.0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(72), pitch=FLOOR_TOM, start=t, end=t + 0.3))
                t += 2.0
    elif key == 'e05':
        # qingshang: wood block beat, floor tom extremely light.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(55), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 1.0
        drums.notes.append(pretty_midi.Note(
            velocity=v(45), pitch=FLOOR_TOM, start=t0 + 3.0, end=t0 + 3.3))
    elif key == 'e06':
        # yan music: jiegu dense pulse (snare + floor tom alternating
        # every 0.5 s) + paiban wood block.
        t = t0
        alt = False
        while t < t1 - 1e-9:
            pitch = SNARE if alt else FLOOR_TOM
            drums.notes.append(pretty_midi.Note(
                velocity=v(88), pitch=pitch, start=t, end=t + 0.3))
            alt = not alt
            t += 0.5
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(60), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 1.0
    elif key in ('e07', 'e08'):
        # wudai / song: paiban wood block, floor tom very light or none.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(50), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 2.0
        drums.notes.append(pretty_midi.Note(
            velocity=v(40), pitch=FLOOR_TOM, start=t0 + 3.0, end=t0 + 3.3))
    elif key == 'e09':
        # Mongol-Yuan: NO drum kit. Only the paiban wood block.
        # (Sanqu is sung without gongs and drums -- the strongest
        # era marker in the film.)
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(65), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 1.0
    elif key == 'e10':
        # Ming kunqu: drum-board, extremely light.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(45), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 2.0
    elif key == 'e11':
        # Qing wuchang: cymbals + crash + bass drum + wood block.
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(90), pitch=BASS_DRUM, start=t, end=t + 0.4))
            t += 1.0
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(60), pitch=CHINESE_CYM, start=t, end=t + 0.4))
            t += 2.0
        drums.notes.append(pretty_midi.Note(
            velocity=v(55), pitch=CRASH, start=t0, end=t0 + 1.0))
        t = t0
        while t < t1 - 1e-9:
            drums.notes.append(pretty_midi.Note(
                velocity=v(55), pitch=HI_WOOD, start=t, end=t + 0.2))
            t += 1.0
        if war:
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=v(95), pitch=FLOOR_TOM, start=t, end=t + 0.3))
                t += 0.5
    else:
        raise ValueError(f'unknown drum key {key!r}')


def main():
    era_path = os.path.join(BASE, 'backups/20261205-6s-voiceover',
                            'era_music.json')
    with open(era_path, encoding='utf-8') as f:
        era_data = json.load(f)

    sm = era_data['segment_map']
    assert len(sm) == N_SEG, f'segment_map has {len(sm)} rows, want {N_SEG}'
    segs = []
    for i, s in enumerate(sm):
        n = i + 1
        assert s['segment'] == n, f'segment {s["segment"]} out of order at {n}'
        # NOTE: the JSON's time_start_s / time_end_s are the 509 s
        # (6 s grid) boundaries and are intentionally NOT asserted
        # here — this 527 s version uses the cumulative SEG_STARTS.
        # Segment order, year and era must still agree.
        segs.append(dict(year=s['year'], era=s['era'],
                         sub_style=s.get('sub_style')))
    # era ranges in the JSON must agree with the per-segment map
    for e in era_data['eras']:
        lo, hi = e['segments']
        got = [i + 1 for i, s in enumerate(segs) if s['era'] == e['id']]
        assert got == list(range(lo, hi + 1)), \
            f"era {e['id']} range {e['segments']} != map {got}"
    assert era_data['meta']['total_s'] == 509, \
        'era_music.json is the 509 s source map; total_s should be 509'
    assert sum(SEG_SECONDS) == 516, \
        f'segment seconds sum to {sum(SEG_SECONDS)}, want 516'
    assert CLOSE_S == 521.0, f'closing starts at {CLOSE_S}, want 521.0'
    print(f'era map OK: {N_SEG} segments (80x6s + 2x13s + 1x10s = '
          f'{sum(SEG_SECONDS)}s), {OPEN_S:.0f}s opening + '
          f'{TOTAL_S - CLOSE_S:.0f}s closing = {TOTAL_S:.0f}s total')

    pm = pretty_midi.PrettyMIDI(resolution=480, initial_tempo=120)
    ocarina = pretty_midi.Instrument(program=OCARINA, name='Ocarina')
    bells = pretty_midi.Instrument(program=BELLS, name='Bells')
    contrabass = pretty_midi.Instrument(program=CONTRABASS, name='Contrabass')
    harp = pretty_midi.Instrument(program=HARP, name='Harp')
    harmonica = pretty_midi.Instrument(program=HARMONICA, name='Harmonica')
    panflute = pretty_midi.Instrument(program=PANFLUTE, name='PanFlute')
    dulcimer = pretty_midi.Instrument(program=DULCIMER, name='Dulcimer')
    nylon = pretty_midi.Instrument(program=NYLON, name='NylonGuitar')
    flute = pretty_midi.Instrument(program=FLUTE, name='Flute')
    oboe = pretty_midi.Instrument(program=OBOE, name='Oboe')
    cello = pretty_midi.Instrument(program=CELLO, name='Cello')
    strings = pretty_midi.Instrument(program=STRINGS, name='StringsPad')
    sitar = pretty_midi.Instrument(program=SITAR, name='Sitar')
    tambourine = pretty_midi.Instrument(program=TAMBOURINE, name='Tambourine')
    fiddle = pretty_midi.Instrument(program=FIDDLE, name='Fiddle')
    shamisen = pretty_midi.Instrument(program=SHAMISEN, name='Shamisen')
    choir = pretty_midi.Instrument(program=CHOIR, name='Choir')
    organ = pretty_midi.Instrument(program=ORGAN, name='Organ')
    drums = pretty_midi.Instrument(program=0, is_drum=True, name='Drums')
    for inst in (ocarina, bells, contrabass, harp, harmonica, panflute,
                 dulcimer, nylon, flute, oboe, cello, strings, sitar,
                 tambourine, fiddle, shamisen, choir, organ, drums):
        pm.instruments.append(inst)

    # instrument object per program, for the era lead routing
    LEAD_INST = {
        OCARINA: ocarina, BELLS: bells, HARP: harp, DULCIMER: dulcimer,
        NYLON: nylon, FIDDLE: fiddle, OBOE: oboe, CHOIR: choir,
    }
    # pad instrument per era drone program
    PAD_INST = {CONTRABASS: contrabass, STRINGS: strings, ORGAN: organ}

    seg_dir = os.path.join(BASE, 'music_segments_era_527s')
    os.makedirs(seg_dir, exist_ok=True)

    # ---- opening (0-5 s): low drum + motif on Dulcimer, bells accent
    # (E01 ritual atmosphere), low root. No flute in the opening. ----
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=FLOOR_TOM, start=0.0, end=0.6))
    drums.notes.append(pretty_midi.Note(
        velocity=85, pitch=BASS_DRUM, start=0.0, end=0.5))
    drums.notes.append(pretty_midi.Note(
        velocity=55, pitch=CRASH, start=0.0, end=1.0))
    drums.notes.append(pretty_midi.Note(
        velocity=80, pitch=FLOOR_TOM, start=2.5, end=3.1))
    bells.notes.append(pretty_midi.Note(
        velocity=60, pitch=72, start=0.5, end=1.7))
    for j, p in enumerate(MOTIF):
        s = 0.5 + j * 0.9
        dulcimer.notes.append(pretty_midi.Note(
            velocity=80, pitch=p, start=s, end=s + 0.8))
    contrabass.notes.append(pretty_midi.Note(
        velocity=52, pitch=36, start=0.0, end=5.0))
    strings.notes.append(pretty_midi.Note(
        velocity=45, pitch=48, start=0.0, end=5.0))
    strings.notes.append(pretty_midi.Note(
        velocity=40, pitch=55, start=0.0, end=5.0))

    # ---- 83 segments (5-503 s) ----
    # Era-level pad: one sustained tonic+fifth per era, starting 1 s
    # before the era's first segment (1 s crossfade overlap).
    cur_era = None
    pad_notes = None      # the two pad Note objects of the current era
    pad_tonic = None
    for i, seg in enumerate(segs):
        t0 = SEG_STARTS[i]
        t1 = t0 + SEG_SECONDS[i]
        seg_dur = SEG_SECONDS[i]
        year = seg['year']
        era = seg['sub_style'] or seg['era']
        cfg = ERA_CFG[era]
        _, mode_p, mood_p = period_for_year(year)
        scale = SCALES[cfg['scale']]
        mode = cfg['mode']
        vel_scale = cfg.get('vel_scale', 1.0)

        # --- mood: era JSON overrides where it names war segments ---
        if era == 'E04':
            war = year in E04_WAR_YEARS
            mood = 'war' if war else 'peace'
            bpm = 104 if war else 76
        elif era == 'E03':
            war = (mood_p == 'war')
            mood = mood_p
            bpm = 96 if war else 72
        elif era == 'E08' and year in (1127, 1141):
            # Southern Song: yu mode, velocity -20%, cello main line.
            mood = 'grief'
            mode = 'yu'
            bpm = 76
            war = False
        elif era == 'E11' and year == 1644:
            mood = 'peace'   # split gong -> yu inside the segment (below)
            bpm = 76
            war = False
        else:
            mood = mood_p
            bpm = cfg['bpm']
            war = (mood == 'war')
        vel = VEL_WAR if mood == 'war' else VEL_PEACE
        vel = int(vel * vel_scale)
        if era == 'E08' and year in (1127, 1141):
            vel = int(vel * 0.8)
        tonic = tonic_midi(mode)
        step = cfg.get('step', density_step(bpm))
        dur_mult = cfg.get('dur_mult', 1.0)
        arc = cfg.get('arc')

        # --- era pad (start a new one at an era change) ---
        if era != cur_era:
            ps = max(OPEN_S, t0 - 1.0) if i > 0 else OPEN_S
            pad_inst = PAD_INST[cfg['drone']]
            pad_tonic = tonic
            cur_era = era
            pad_notes = [
                pretty_midi.Note(velocity=42, pitch=tonic - 12,
                                 start=ps, end=t1),
                pretty_midi.Note(velocity=38, pitch=tonic - 12 + 7,
                                 start=ps, end=t1),
            ]
            pad_inst.notes.extend(pad_notes)
        else:
            for n in pad_notes:
                n.end = t1

        # --- melody on the era lead ---
        lead_inst = LEAD_INST[cfg['lead']]
        # Southern Song (1127/1141): cello takes the main line.
        if era == 'E08' and year in (1127, 1141):
            lead_inst = cello
        # 1644: calm gong first ~4.4 s, tense yu after 1840.
        if year == 1644:
            mid = t0 + seg_dur * (1840 - 1644) / (1912 - 1644)
            mel_a = melody_for_segment(i, SCALE_PENTA, 'gong', t0, mid,
                                       vel=vel, step=step)
            mel_b = melody_for_segment(i + 500, SCALE_PENTA, 'yu', mid, t1,
                                       vel=VEL_WAR, step=1)
            mel = mel_a + mel_b
        elif year == 1912:
            # 1912: oboe + jinghu first 3 s, dulcimer solo last 3 s.
            mel_a = melody_for_segment(i, scale, mode, t0, t0 + 3.0,
                                       vel=vel, step=step)
            mel_b = melody_for_segment(i + 500, scale, mode, t0 + 3.0, t1,
                                       vel=vel, step=step,
                                       dur_mult=dur_mult)
            mel = mel_a + mel_b
        else:
            mel = melody_for_segment(
                i, scale, mode, t0, t1,
                start_on_motif=(year in UNIFICATION_YEARS),
                vel=vel, step=step, dur_mult=dur_mult, arc=arc,
                passing_prob=cfg.get('passing_prob', 0.0))
        if year == 1912:
            # first half on the era lead (oboe), second half dulcimer
            for pitch, s, e, v in mel_a:
                lead_inst.notes.append(pretty_midi.Note(
                    velocity=v, pitch=pitch, start=s, end=e))
            for pitch, s, e, v in mel_b:
                dulcimer.notes.append(pretty_midi.Note(
                    velocity=v, pitch=pitch, start=s, end=e))
        elif era == 'E11b' and year == 1864:
            # 1864: choir first 3 s only, organ solo to end the hymn.
            for pitch, s, e, v in mel:
                if s < t0 + 3.0:
                    choir.notes.append(pretty_midi.Note(
                        velocity=v, pitch=pitch, start=s, end=e))
                organ.notes.append(pretty_midi.Note(
                    velocity=max(45, v - 25), pitch=pitch - 12,
                    start=s, end=e))
        else:
            for pitch, s, e, v in mel:
                lead_inst.notes.append(pretty_midi.Note(
                    velocity=v, pitch=pitch, start=s, end=e))

        # --- era second voices / accompaniment ---
        if era == 'E01':
            # bianzhong / qing accent: 2 long bell notes per segment.
            bells.notes.append(pretty_midi.Note(
                velocity=55, pitch=72, start=t0 + 0.5, end=t0 + 2.0))
            bells.notes.append(pretty_midi.Note(
                velocity=50, pitch=67, start=t0 + 3.5, end=t0 + 5.0))
        elif era == 'E02':
            sparse_walk(harp, i, scale, t0, t1, 2.0, 50, 1.8)
            sparse_walk(harmonica, i, scale, t0, t1, 3.0, 40, 2.8,
                        seed_off=7)
            sparse_walk(panflute, i, scale, t0, t1, 4.0, 40, 1.5,
                        seed_off=11)
        elif era == 'E03':
            sparse_walk(harp, i, scale, t0, t1, 2.0, 52, 1.6)
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 50, 1.4,
                        seed_off=5)
            if war:
                # Chu sound: cello under-voice from -403 on.
                under_voice(cello, mel, t1)
        elif era == 'E04':
            sparse_walk(nylon, i, scale, t0, t1, 2.0, 55, 1.6)
            sparse_walk(harmonica, i, scale, t0, t1, 3.0, 42, 2.8,
                        seed_off=7)
            if war:
                # jia (oboe) parallel line in war / guchui segments.
                parallel_line(oboe, mel, -12, 70, every=1)
            # Flute ornament: peaceful segments, every 5th, 1.5 s,
            # velocity 35, at the tonic. Never a lead.
            if mood == 'peace' and i % 5 == 0:
                flute.notes.append(pretty_midi.Note(
                    velocity=35, pitch=tonic, start=t0, end=t0 + 1.5))
        elif era == 'E05':
            sparse_walk(nylon, i, scale, t0, t1, 2.0, 55, 1.6)
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 50, 1.4,
                        seed_off=5)
            under_voice(cello, mel, t1)  # qingshang lyrical lower voice
            if mood == 'peace' and i % 5 == 0:
                flute.notes.append(pretty_midi.Note(
                    velocity=40, pitch=tonic, start=t0, end=t0 + 1.5))
        elif era == 'E06':
            # second lead: sitar (hu music), independent walk.
            mel_sitar = melody_for_segment(
                i, scale, mode, t0, t1, vel=max(50, vel - 20), step=step,
                arc=arc, seed_off=500)
            for pitch, s, e, v in mel_sitar:
                sitar.notes.append(pretty_midi.Note(
                    velocity=v, pitch=pitch, start=s, end=e))
            sparse_walk(oboe, i, scale, t0, t1, 2.0, 55, 1.6,
                        seed_off=9)  # bili accent
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 50, 1.4,
                        seed_off=5)
            t = t0 + 1.0
            while t < t1 - 1e-9:  # tambourine / paiban auxiliary
                tambourine.notes.append(pretty_midi.Note(
                    velocity=45, pitch=54, start=t, end=t + 0.2))
                t += 2.0
        elif era == 'E07':
            sparse_walk(harp, i, scale, t0, t1, 3.0, 55, 2.5,
                        seed_off=3)  # vertical konghou, weighted
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 48, 1.4,
                        seed_off=5)
            sparse_walk(oboe, i, scale, t0, t1, 4.0, 45, 1.2,
                        seed_off=9)  # bili accent only
            if mood == 'peace' and i % 5 == 0:
                flute.notes.append(pretty_midi.Note(
                    velocity=35, pitch=tonic, start=t0, end=t0 + 1.5))
        elif era == 'E08':
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 50, 1.6,
                        seed_off=5)
            sparse_walk(nylon, i, scale, t0, t1, 3.0, 50, 1.6,
                        seed_off=13)
            if year in (1127, 1141):
                # Southern Song: harp soft accompaniment under the
                # cello main line.
                sparse_walk(harp, i, scale, t0, t1, 3.0, 45, 2.2,
                            seed_off=3)
            if mood == 'peace' and i % 5 == 0:
                flute.notes.append(pretty_midi.Note(
                    velocity=40, pitch=tonic, start=t0, end=t0 + 1.5))
        elif era == 'E09':
            # second lead: shamisen (sanxian), independent walk.
            mel_sh = melody_for_segment(
                i, SCALE_SEVEN, 'gong', t0, t1, vel=max(50, vel - 20),
                step=step, seed_off=500)
            for pitch, s, e, v in mel_sh:
                shamisen.notes.append(pretty_midi.Note(
                    velocity=v, pitch=pitch, start=s, end=e))
            sparse_walk(dulcimer, i, SCALE_SEVEN, t0, t1, 3.0, 48, 1.4,
                        seed_off=5)
            sparse_walk(oboe, i, SCALE_SEVEN, t0, t1, 4.0, 50, 1.2,
                        seed_off=9)  # suona accent only
        elif era == 'E10':
            # Flute as SECOND voice under the dulcimer lead (vel <= 60,
            # every other melody note): the documented Ming compromise.
            # The historical lead is the qudi; flute-as-lead is banned.
            parallel_line(flute, mel, 0, 55, every=2, dur_mult=1.5)
            sparse_walk(shamisen, i, scale, t0, t1, 3.0, 50, 1.6,
                        seed_off=5)
            sparse_walk(nylon, i, scale, t0, t1, 3.0, 48, 1.6,
                        seed_off=13)
            sparse_walk(harmonica, i, scale, t0, t1, 4.0, 40, 2.8,
                        seed_off=7)
        elif era == 'E11':
            if year != 1912:
                # jinghu: fiddle doubles the suona line an octave up.
                parallel_line(fiddle, mel, 12, 60, every=1)
            else:
                parallel_line(fiddle, mel_a, 12, 60, every=1)
            sparse_walk(shamisen, i, scale, t0, t1, 2.0, 52, 1.4,
                        seed_off=5)
            sparse_walk(dulcimer, i, scale, t0, t1, 3.0, 48, 1.4,
                        seed_off=15)
        elif era == 'E11b':
            # organ under-voice under the choir (except 1864, handled
            # above: choir fades, organ solo to the end).
            if year != 1864:
                for pitch, s, e, v in mel:
                    organ.notes.append(pretty_midi.Note(
                        velocity=max(45, v - 25), pitch=pitch - 12,
                        start=s, end=e))

        # --- Contrabass: one low root per segment (floor under it) ---
        if era != 'E11b':
            contrabass.notes.append(pretty_midi.Note(
                velocity=50, pitch=tonic - 24, start=t0, end=t1))

        # --- Flute taboo guard: flute only as ornament / second voice
        # (this is enforced again by the assertion at the end). ---

        # --- drums (era pattern; E09 = wood block only, no kit) ---
        if year == 1644:
            # war drums strengthened only after 1840 (73% through).
            mid = t0 + seg_dur * (1840 - 1644) / (1912 - 1644)
            add_drums(drums, 'e04', 'peace', t0, mid, vel_scale)
            add_drums(drums, 'e11', 'war', mid, t1, vel_scale, war=True)
        elif year == 1912:
            # drums only in the first 3 s, then dulcimer solo.
            add_drums(drums, 'e11', 'peace', t0, t0 + 3.0, vel_scale)
        else:
            add_drums(drums, cfg['drums'], mood, t0, t1, vel_scale,
                      war=war)
        # crash accent on unification segments (eras that use crash)
        if year in UNIFICATION_YEARS and cfg['drums'] in ('e04', 'e06',
                                                          'e11'):
            drums.notes.append(pretty_midi.Note(
                velocity=50, pitch=CRASH, start=t0, end=t0 + 1.0))

        # --- bronze bells at segment start: ritual years + every
        # unification + Yuan unifications (1271, 1279) ---
        if year in (-2070, -1600, -1046, 1279) or year in UNIFICATION_YEARS:
            bells.notes.append(pretty_midi.Note(
                velocity=65, pitch=72, start=t0, end=t0 + 1.2))

    # close the last era pad at the end of the last segment (521 s)
    for n in pad_notes:
        n.end = CLOSE_S

    # ---- closing (521-527 s): motif reprise + low drum ----
    # Motif on Dulcimer + Cello doubling an octave lower, no flute,
    # drums + low root, one crash accent.
    ct0 = CLOSE_S  # 521
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=FLOOR_TOM, start=ct0, end=ct0 + 0.6))
    drums.notes.append(pretty_midi.Note(
        velocity=85, pitch=BASS_DRUM, start=ct0, end=ct0 + 0.5))
    drums.notes.append(pretty_midi.Note(
        velocity=55, pitch=CRASH, start=ct0, end=ct0 + 1.0))
    drums.notes.append(pretty_midi.Note(
        velocity=80, pitch=FLOOR_TOM, start=ct0 + 2.5, end=ct0 + 3.1))
    for j, p in enumerate(MOTIF):
        s = ct0 + 0.5 + j * 0.9
        dulcimer.notes.append(pretty_midi.Note(
            velocity=80, pitch=p, start=s, end=s + 0.8))
        cello.notes.append(pretty_midi.Note(
            velocity=55, pitch=p - 12, start=s, end=s + 0.8))
    contrabass.notes.append(pretty_midi.Note(
        velocity=52, pitch=36, start=ct0, end=TOTAL_S))
    strings.notes.append(pretty_midi.Note(
        velocity=40, pitch=48, start=ct0, end=TOTAL_S))
    strings.notes.append(pretty_midi.Note(
        velocity=36, pitch=55, start=ct0, end=TOTAL_S))

    # sort notes (pretty_midi requires sorted by start)
    for inst in pm.instruments:
        inst.notes.sort(key=lambda n: n.start)

    # ---- taboo assertions ----
    for inst in pm.instruments:
        assert inst.program != 107, f'Koto (107) found in {inst.name}!'
    assert len(flute.notes) > 0, 'flute ornament missing entirely?'
    max_flute_vel = max(n.velocity for n in flute.notes)
    assert max_flute_vel <= 60, f'flute velocity {max_flute_vel} > 60!'
    # flute must never be the lead: it only plays in E04/E05/E07/E08
    # (ornament, <=45) and E10 (second voice, <=60).
    flute_times = sorted(n.start for n in flute.notes)
    assert all(t < CLOSE_S for t in flute_times), 'flute in closing?'
    # E09 must have no drum-kit notes: only Hi Wood Block (76).
    # E09 = segments 68-76 (1-based), i.e. indices 67..75.
    e09_t0, e09_t1 = (SEG_STARTS[67],
                      SEG_STARTS[75] + SEG_SECONDS[75])
    e09_drums = [n for n in drums.notes
                 if e09_t0 <= n.start < e09_t1]
    assert all(n.pitch == HI_WOOD for n in e09_drums), \
        'E09 has drum-kit notes besides the wood block!'
    # E11b must have no drums at all.
    # E11b = segments 81-82 (1-based), i.e. indices 80..81.
    e11b_t0, e11b_t1 = (SEG_STARTS[80],
                        SEG_STARTS[81] + SEG_SECONDS[81])
    assert not [n for n in drums.notes if e11b_t0 <= n.start < e11b_t1], \
        'E11b has drum notes!'

    pm.write(os.path.join(BASE, 'music_full_era_527s.mid'))

    # ---- per-segment reference MIDIs (time-sliced from the full) ----
    for i, seg in enumerate(segs):
        t0 = SEG_STARTS[i]
        t1 = t0 + SEG_SECONDS[i]
        spm = pretty_midi.PrettyMIDI(resolution=480, initial_tempo=120)
        for inst in pm.instruments:
            ninst = pretty_midi.Instrument(
                program=inst.program, is_drum=inst.is_drum,
                name=inst.name)
            for n in inst.notes:
                if n.start >= t0 and n.start < t1:
                    ninst.notes.append(pretty_midi.Note(
                        velocity=n.velocity, pitch=n.pitch,
                        start=n.start - t0, end=min(n.end, t1) - t0))
            spm.instruments.append(ninst)
        spm.write(os.path.join(seg_dir, f'seg_{i:02d}_{seg["year"]}.mid'))

    # ---- summary ----
    total_notes = sum(len(inst.notes) for inst in pm.instruments)
    print(f'wrote music_full_era_527s.mid ({total_notes} notes, '
          f'{len(pm.instruments)} instruments)')
    for inst in pm.instruments:
        if inst.notes:
            print(f'  {inst.name:12s} prog={inst.program:3d} '
                  f'notes={len(inst.notes):5d}')
    print(f'wrote {len(segs)} per-segment MIDIs to music_segments_era_527s/')
    print(f'duration: {pm.get_end_time():.1f} s (target {TOTAL_S})')
    print(f'flute: {len(flute.notes)} notes, max velocity {max_flute_vel} '
          f'(ornament/second voice only, never lead)')
    print(f'E09 drum notes: {len(e09_drums)} (all Hi Wood Block 76)')


if __name__ == '__main__':
    main()
