"""Compose the 291 s background music for the China 5000-year video.

291 s structure (full_video_v1_config.json, 2026-11-30):
  opening 5 s + 70 key-year segments x 4 s + closing 6 s = 291 s.

Route (MUSIC_TOOLCHAIN.md + VERIFICATION_D §1.4-1.6):
  pretty_midi composition -> FluidSynth + FluidR3_GM.sf2 -> 48 kHz WAV
  -> afade in/out -> loudnorm (-16 LUFS / TP -1) -> AAC 192k.

This is the 291 s successor of compose_music_287s.py (287 s, 69 segments).
The 287 s files (music_full_291s.mid / music_final_287s.m4a /
music_segments_291s/) are left untouched; this script writes *_291s.* outputs.

Composition method (all original, no existing track):
  - Pentatonic throughout. Gong mode (C D E G A, tonic C) for peaceful
    periods; Yu mode (A C D E G, tonic A) for war / grief periods.
    Both share the same 5 pitch classes; the tonic / drone differs.
  - One 4-note motif (G-A-C-D) at the opening, at every unification
    segment, and at the closing.
  - One 4 s segment per key year (70 segments, 5-285 s). Period tempo
    (60-112 BPM) is expressed as NOTE DENSITY on a fixed 120 BPM
    grid (8th = 0.25 s): slow periods sparse (quarter notes), fast
    periods dense (every 8th). A literal per-segment MIDI tempo
    change was avoided: it is error-prone and FluidSynth renders
    the density contrast identically for a background bed.
  - A String-Ensemble pad holds the period tonic across whole
    periods and overlaps period boundaries by 1 s (the §1.5
    crossfade). The Koto melody is continuous, so there are no
    hard cuts at segment boundaries.
  - War segments are ~3 dB louder (velocity 105 vs 78) and add
    Low Floor Tom pulses. Peaceful segments are sparse.
  - Colour instruments follow the PERIOD, not a single segment:
    bells in Shang / Western Zhou, cello in Southern-Northern
    Dynasties + Southern Song, horn on unification segments.
  - Opening 0-5 s: low drum + motif, 60 BPM feel (sparse).
    Closing 285-291 s: motif reprise + low drum, fades out.
    (The audio fade in/out itself is done with ffmpeg afade on
    the WAV, per §1.5; the MIDI velocity ramp is an extra swell.)
  - Qing 1644 segment: calm for the first ~2.9 s, tense after
    1840 (73% through the 268-year span) — the only in-segment
    mood change in the whole film (VERIFICATION_D §1.6 note).

New key year vs the 287 s version falls into an existing period
by start year, so the 24-period mood map is unchanged:
  -228 -> Warring States (war, 100 BPM, yu mode): 秦灭赵国 (A1 fix,
  2026-11-30: Zhao fell in 228 BC, not 222 BC). Not a unification
  segment (no motif reprise, no horn); same war treatment as the
  neighbouring -230/-225/-223/-222 Qin-conquest segments.
The other 69 key years are unchanged, only shifted 4 s later after
the -228 insertion (segments 13..69). The 24-period mood map is
unchanged:
  -1040/-1033/-900 -> Western Zhou (peace); -403/-286/-230/-225/
  -223/-222 -> Warring States (war); -206 -> Qin period (war,
  Chu-Han contention); 407/417 -> Eastern Jin & Sixteen Kingdoms
  (war); 479/502/534/557 -> Southern-Northern Dynasties (war,
  cello); 589 -> Sui (peace, unification: motif + horn);
  923/936/947/951 -> Five Dynasties (war); 1038 -> Northern Song
  (peace); 1115/1125 -> Northern Song period per the map (peace;
  Jin's rise — kept on the period rule, see MUSIC_287s_NOTE.md);
  1227/1234 -> Great Mongol (war, fastest); 1279 -> Yuan (war,
  unification: motif + horn); 1636 -> Ming period (peace;
  Qing state name adopted — a naming event, not a battle).

Outputs:
  music_full_291s.mid        full 291 s MIDI
  music_segments_291s/seg_XX.mid  one MIDI per segment (reference)
  (Rendering to WAV + loudnorm + AAC is done by render_music_291s.sh.)

Deterministic: melody random walk seeded by segment index.
"""
import json
import os
import random
import sys

import pretty_midi

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

FPS = 24
TOTAL_S = 291.0
OPEN_S = 5.0
SEG_S = 4.0
N_SEG = 70

# GM programs (pretty_midi uses the GM number directly, 0-127).
KOTO = 107        # guzheng substitute, main voice
FLUTE = 73        # dizi substitute
CELLO = 42        # erhu substitute (mournful segments)
HARP = 46         # guqin substitute
BELLS = 14        # tubular bells (ritual)
TROMBONE = 57     # brass (imperial)
HORN = 60         # french horn (grand)
STRINGS = 48      # string ensemble (pad)
SITAR = 104       # silk-road colour (Tang)
SHAMISEN = 106    # alternate pluck
DRUM_NOTE = 41    # low floor tom (war drum), drum channel

# Pentatonic pitch classes (MIDI note numbers, C4=60).
# Gong: C D E G A ; Yu: A C D E G. Same 5 pitch classes.
SCALE = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81]  # C4..A5 pentatonic
MOTIF = [67, 69, 72, 74]  # G4 A4 C5 D5

# (period start year, bpm, mode, mood)
# mode: 'gong' peaceful, 'yu' war/grief. mood: 'peace' | 'war' | 'grief'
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

# Segments whose founding/completion is a unification: motif reprise.
# 247 s set {-221, -202, 265, 581, 618, 960, 1271, 1368, 1644}
# plus the actual unification completions that are now their own
# segments: 280 (西晋灭吴), 589 (隋灭陈), 1279 (元灭宋).
UNIFICATION_YEARS = {-221, -202, 265, 280, 581, 589, 618, 960,
                     1271, 1279, 1368, 1644}

VEL_PEACE = 78
VEL_WAR = 105


def period_for_year(year):
    """Return (bpm, mode, mood) for the period containing `year`."""
    cur = PERIODS[0]
    for p in PERIODS:
        if year >= p[0]:
            cur = p
        else:
            break
    return cur[1], cur[2], cur[3]


def period_index_for_year(year):
    idx = 0
    for i, p in enumerate(PERIODS):
        if year >= p[0]:
            idx = i
        else:
            break
    return idx


def tonic_midi(mode):
    return 60 if mode == 'gong' else 57  # C4 (gong) / A3 (yu)


def density_step(bpm):
    """8th-note grid steps between melody notes for this BPM."""
    if bpm <= 72:
        return 4   # quarter notes (sparse)
    if bpm <= 88:
        return 2   # 8th notes
    return 1       # every 8th (dense)


def melody_for_segment(seg_idx, mode, bpm, t0, t1, start_on_motif=False):
    """Pentatonic random-walk melody for one 4 s segment.

    Returns list of (pitch, start, end, velocity). Deterministic
    (seeded by segment index)."""
    rng = random.Random(1000 + seg_idx)
    step = density_step(bpm)
    # scale-degree walk over SCALE (indices 0..9), tonic = C4 (idx 0)
    # for gong, A3-ish (idx 4 = A4) anchor for yu.
    deg = 4 if mode == 'yu' else 2  # start near the tonic area
    notes = []
    vel = VEL_WAR if bpm >= 96 else VEL_PEACE
    # eighth-note grid
    grid = []
    t = t0
    while t < t1 - 1e-9:
        grid.append(t)
        t += 0.25
    # motif at segment start (unification): first 4 grid slots
    pos = 0
    if start_on_motif:
        for j, p in enumerate(MOTIF):
            if j < len(grid):
                notes.append((p, grid[j], grid[j] + 0.25, vel))
        pos = 4
    for k in range(pos, len(grid), step):
        # random walk in scale degrees
        deg += rng.choice([-2, -1, -1, 1, 1, 2])
        deg = max(0, min(len(SCALE) - 1, deg))
        pitch = SCALE[deg]
        dur = 0.25 * step
        notes.append((pitch, grid[k], min(grid[k] + dur, t1), vel))
    # end on the tonic for closure
    if notes:
        last_pitch = 60 if mode == 'gong' else 57
        # replace the last note's pitch with the tonic if it is long enough
        p, s, e, v = notes[-1]
        if e - s >= 0.25:
            notes[-1] = (last_pitch, s, e, v)
    return notes


def main():
    with open(os.path.join(BASE, 'full_video_v1_config.json'),
              encoding='utf-8') as f:
        cfg = json.load(f)
    segs = cfg['segments']
    assert len(segs) == N_SEG, f'expected {N_SEG} segments, got {len(segs)}'

    pm = pretty_midi.PrettyMIDI(resolution=480, initial_tempo=120)
    koto = pretty_midi.Instrument(program=KOTO, name='Koto')
    flute = pretty_midi.Instrument(program=FLUTE, name='Flute')
    cello = pretty_midi.Instrument(program=CELLO, name='Cello')
    harp = pretty_midi.Instrument(program=HARP, name='Harp')
    bells = pretty_midi.Instrument(program=BELLS, name='Bells')
    horn = pretty_midi.Instrument(program=HORN, name='Horn')
    trombone = pretty_midi.Instrument(program=TROMBONE, name='Trombone')
    strings = pretty_midi.Instrument(program=STRINGS, name='StringsPad')
    sitar = pretty_midi.Instrument(program=SITAR, name='Sitar')
    drums = pretty_midi.Instrument(program=0, is_drum=True, name='Drums')
    for inst in (koto, flute, cello, harp, bells, horn, trombone,
                 strings, sitar, drums):
        pm.instruments.append(inst)

    seg_dir = os.path.join(BASE, 'music_segments_291s')
    os.makedirs(seg_dir, exist_ok=True)

    # ---- opening (0-5 s): low drum + motif, sparse, 60 BPM feel ----
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=DRUM_NOTE, start=0.0, end=0.6))
    mot = [67, 69, 72, 74]
    for j, p in enumerate(mot):
        s = 0.5 + j * 0.9
        koto.notes.append(pretty_midi.Note(
            velocity=80, pitch=p, start=s, end=s + 0.8))
    # flute long note over the opening
    flute.notes.append(pretty_midi.Note(
        velocity=60, pitch=72, start=0.0, end=5.0))
    # pad: tonic C, whole opening
    strings.notes.append(pretty_midi.Note(
        velocity=45, pitch=48, start=0.0, end=5.0))
    strings.notes.append(pretty_midi.Note(
        velocity=40, pitch=55, start=0.0, end=5.0))

    # ---- 70 segments (5-285 s) ----
    # Period-level pad: one sustained tonic+fifth per period, with a
    # 1 s overlap across period boundaries (the §1.5 crossfade).
    cur_period_idx = None
    pad_start = None
    pad_tonic = None
    for i, seg in enumerate(segs):
        t0 = OPEN_S + i * SEG_S
        t1 = t0 + SEG_S
        year = seg['event_year']
        bpm, mode, mood = period_for_year(year)
        pidx = period_index_for_year(year)
        tonic = tonic_midi(mode)

        # --- period pad (start a new one at a period change) ---
        if pidx != cur_period_idx:
            # new pad: starts 1 s BEFORE this period's first segment
            # (overlap = crossfade), unless this is the very first
            ps = max(OPEN_S, t0 - 1.0) if i > 0 else OPEN_S
            pad_start = ps
            pad_tonic = tonic
            cur_period_idx = pidx
            # pad end: extended later when the period ends; for now
            # set to the end of this segment and extend as we go.
            strings.notes.append(pretty_midi.Note(
                velocity=42, pitch=tonic - 12, start=ps, end=t1))
            strings.notes.append(pretty_midi.Note(
                velocity=38, pitch=tonic - 12 + 7, start=ps, end=t1))
        else:
            # extend the current pad through this segment
            for n in strings.notes[-2:]:
                if n.pitch in (pad_tonic - 12, pad_tonic - 12 + 7):
                    n.end = t1

        # --- Koto melody ---
        # Qing 1644 segment: calm for the first ~2.9 s, tense after
        # 1840 (73% through the 268-year span).
        if year == 1644:
            mid = t0 + SEG_S * (1840 - 1644) / (1912 - 1644)
            notes_a = melody_for_segment(i, 'gong', 76, t0, mid)
            notes_b = melody_for_segment(i + 500, 'yu', 92, mid, t1)
            mel = notes_a + notes_b
        else:
            mel = melody_for_segment(
                i, mode, bpm, t0, t1,
                start_on_motif=(year in UNIFICATION_YEARS))
        for pitch, s, e, v in mel:
            koto.notes.append(pretty_midi.Note(
                velocity=v, pitch=pitch, start=s, end=e))

        # --- Flute: one sustained note per segment (tonic or fifth) ---
        f_pitch = tonic + 12 if mode == 'gong' else tonic + 12
        flute.notes.append(pretty_midi.Note(
            velocity=58 if mood == 'peace' else 62,
            pitch=f_pitch, start=t0, end=t1))

        # --- war drums ---
        if mood == 'war':
            # floor-tom pulse every 0.5 s
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=100, pitch=DRUM_NOTE, start=t, end=t + 0.3))
                t += 0.5
        elif mood == 'grief':
            # sparse drum, one per segment
            drums.notes.append(pretty_midi.Note(
                velocity=85, pitch=DRUM_NOTE, start=t0, end=t0 + 0.4))

        # --- period colour instruments (by period, not single year) ---
        if pidx in (2, 3):
            # bronze bells: Shang (-1600) and Western Zhou (-1046)
            bells.notes.append(pretty_midi.Note(
                velocity=70, pitch=72, start=t0, end=t0 + 1.2))
        if year in (-221, 280, 581, 589, 618, 1368, 1279):
            # grand horn sustained (unification segments)
            horn.notes.append(pretty_midi.Note(
                velocity=70, pitch=tonic, start=t0, end=t1))
        if year in (-221,):
            trombone.notes.append(pretty_midi.Note(
                velocity=75, pitch=tonic - 12, start=t0, end=t1))
        if pidx == 13 or year == 1127:
            # cello long line (erhu substitute): Southern-Northern
            # Dynasties period + Southern Song
            cello.notes.append(pretty_midi.Note(
                velocity=75, pitch=tonic, start=t0, end=t1))
        if year == 960:
            # harp arpeggio
            for j, p in enumerate([72, 76, 79, 76]):
                s = t0 + j * 1.0
                harp.notes.append(pretty_midi.Note(
                    velocity=65, pitch=p, start=s, end=s + 0.9))
        if year == 618:
            # sitar colour
            sitar.notes.append(pretty_midi.Note(
                velocity=70, pitch=67, start=t0 + 1.0, end=t0 + 2.0))
            sitar.notes.append(pretty_midi.Note(
                velocity=70, pitch=69, start=t0 + 2.0, end=t0 + 3.0))

    # close the last pad at the end of the last segment (285 s)
    for n in strings.notes[-2:]:
        n.end = OPEN_S + N_SEG * SEG_S

    # ---- closing (285-291 s): motif reprise + low drum ----
    ct0 = OPEN_S + N_SEG * SEG_S  # 285
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=DRUM_NOTE, start=ct0, end=ct0 + 0.6))
    for j, p in enumerate(MOTIF):
        s = ct0 + 0.5 + j * 0.9
        koto.notes.append(pretty_midi.Note(
            velocity=80, pitch=p, start=s, end=s + 0.8))
    flute.notes.append(pretty_midi.Note(
        velocity=55, pitch=72, start=ct0, end=TOTAL_S))
    strings.notes.append(pretty_midi.Note(
        velocity=40, pitch=48, start=ct0, end=TOTAL_S))
    strings.notes.append(pretty_midi.Note(
        velocity=36, pitch=55, start=ct0, end=TOTAL_S))

    # sort notes (pretty_midi requires sorted by start)
    for inst in pm.instruments:
        inst.notes.sort(key=lambda n: n.start)

    pm.write(os.path.join(BASE, 'music_full_291s.mid'))

    # ---- per-segment reference MIDIs (time-sliced from the full) ----
    for i, seg in enumerate(segs):
        t0 = OPEN_S + i * SEG_S
        t1 = t0 + SEG_S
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
        spm.write(os.path.join(seg_dir, f'seg_{i:02d}_{seg["event_year"]}.mid'))

    # ---- summary ----
    total_notes = sum(len(inst.notes) for inst in pm.instruments)
    print(f'wrote music_full_291s.mid ({total_notes} notes, '
          f'{len(pm.instruments)} instruments)')
    print(f'wrote {len(segs)} per-segment MIDIs to music_segments_291s/')
    print(f'duration: {pm.get_end_time():.1f} s (target {TOTAL_S})')


if __name__ == '__main__':
    main()
