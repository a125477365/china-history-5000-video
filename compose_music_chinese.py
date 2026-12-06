"""Compose the 343 s background music for the China 5000-year video.

Route (MUSIC_TOOLCHAIN.md + VERIFICATION_D §1.4-1.6):
  pretty_midi composition -> FluidSynth + FluidR3_GM.sf2 -> 48 kHz WAV
  -> loudnorm (-16 LUFS / TP -1) -> AAC 192k.

Composition method (all original, no existing track):
  - Pentatonic throughout. Gong mode (C D E G A, tonic C) for peaceful
    periods; Yu mode (A C D E G, tonic A) for war / grief periods.
    Both share the same 5 pitch classes; the tonic / drone differs.
  - One 4-note motif (G-A-C-D) at the opening, at every unification
    segment, and at the closing.
  - One 4 s segment per key year (83 segments, 5-337 s). Period tempo
    (60-112 BPM) is expressed as NOTE DENSITY on a fixed 120 BPM
    grid (8th = 0.25 s): slow periods sparse (quarter notes), fast
    periods dense (every 8th). A literal per-segment MIDI tempo
    change was avoided: it is error-prone and FluidSynth renders
    the density contrast identically for a background bed.
  - A String-Ensemble pad holds the period tonic across whole
    periods and overlaps period boundaries by 1 s (the §1.5
    crossfade). The Dulcimer melody is continuous, so there are no
    hard cuts at segment boundaries.
  - War segments are ~3 dB louder (velocity 105 vs 78) and add
    Low Floor Tom pulses. Peaceful segments are sparse.
  - Opening 0-5 s: low drum + motif, 60 BPM feel (sparse).
    Closing 337-343 s: motif reprise + low drum, fades out.
    (The audio fade in/out itself is done with ffmpeg afade on
    the WAV, per §1.5; the MIDI velocity ramp is an extra swell.)

Outputs:
  music_full_chinese.mid            full 343 s MIDI
  music_segments_chinese/seg_XX.mid one MIDI per segment (reference)
  (Rendering to WAV + loudnorm + AAC is done by render_music.sh.)

Deterministic: melody random walk seeded by segment index.

(2026-12-05: re-composed from 247 s to 343 s for the 83-segment
film. The old 247 s version was built for a 59-segment film; the
film has since grown to 83 segments, so the old music's segment
boundaries no longer align with the film. This is a fresh
composition with the same method/instruments/style, not the old
audio extended. The 247 s files are backed up in
backups/20261205-video-assembly/.)
(2026-12-05 flute fix, user feedback item 3: the Flute (GM 73)
sustained note per segment merged across same-pitch segments into
up to 64 s of unbroken drone. Now every flute note sounds 2 s and
rests, velocity 45; timbre, mode, period moods and total length
unchanged. Pre-fix files backed up in
backups/20261205-user-feedback-6-fix/ and
backups/20261205-flute-fix/.)
(2026-12-05 Chinese re-orchestration, user feedback 14:46: the
343 s mix sounded Japanese. Root cause verified from
music_full.mid: Koto (GM 107) played 1019 notes / 338.4 s of
sounding time (the whole film), Flute (GM 73) another 170 s, and
peace segments had ZERO drums (all 388 drum notes were war/grief/
opening/closing). This copy changes ONLY orchestration:
  - main melody: Dulcimer (GM 15, yangqin substitute) + Cello
    (GM 42, erhu substitute) singing under-voice; NO Koto at all.
  - Flute demoted to a rare ornament: peaceful segments only,
    every 5th segment, 1.5 s, velocity 35, at the tonic.
  - drums through the whole film: peace = slow heartbeat
    (bass drum on the downbeat + floor tom every 2 s, vel 68-72);
    war keeps the 0.5 s pulse and adds bass drum every 1 s;
    crash cymbal only on opening/closing/unifications, vel 50-55.
  - Contrabass (GM 43) low root drone under every segment.
  - Tubular Bells (bianzhong substitute) expanded from 2 years
    to ritual periods + all 9 unification years.
Unchanged: 83 segments x 4 s, 343 s total, PERIODS moods, gong/yu
modes, pentatonic scale, motif, melody velocities (78/105),
string pad. Original compose_music.py untouched; outputs are
music_full_chinese.mid / music_segments_chinese/.)
"""
import json
import os
import random
import sys

import pretty_midi

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

FPS = 24
TOTAL_S = 343.0
OPEN_S = 5.0
SEG_S = 4.0
N_SEG = 83

# GM programs (pretty_midi uses the GM number directly, 0-127;
# GM doc numbers are 1-128, so pretty_midi value = doc number - 1.
# Verified against the GM sound set: Dulcimer doc 16 -> 15,
# Cello doc 43 -> 42, Contrabass doc 44 -> 43, Tubular Bells
# doc 15 -> 14, Flute doc 74 -> 73, Koto doc 108 -> 107.)
# 2026-12-05 Chinese re-orchestration: Koto is GONE as main voice.
# Main melody is Dulcimer (yangqin substitute) + Cello (erhu
# substitute) singing under-voice; drums run through the whole film.
DULCIMER = 15     # yangqin substitute, main voice (replaces Koto 107)
FLUTE = 73        # dizi substitute (demoted: rare ornament only)
CELLO = 42        # erhu substitute (singing under-voice + mournful lines)
CONTRABASS = 43   # low root drone (thickens the bass)
HARP = 46         # guqin substitute
BELLS = 14        # tubular bells (bianzhong substitute, ritual)
TROMBONE = 57     # brass (imperial)
HORN = 60         # french horn (grand)
STRINGS = 48      # string ensemble (pad)
SITAR = 104       # silk-road colour (Tang)
DRUM_NOTE = 41    # low floor tom (war drum), drum channel
BASS_DRUM = 36    # bass drum 1, drum channel
CRASH = 49        # crash cymbal 1, drum channel (use sparingly)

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

# Segments whose founding is a unification: motif reprise at segment start.
UNIFICATION_YEARS = {-221, -202, 265, 581, 618, 960, 1271, 1368, 1644}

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
    assert len(segs) == N_SEG

    pm = pretty_midi.PrettyMIDI(resolution=480, initial_tempo=120)
    dulcimer = pretty_midi.Instrument(program=DULCIMER, name='Dulcimer')
    flute = pretty_midi.Instrument(program=FLUTE, name='Flute')
    cello = pretty_midi.Instrument(program=CELLO, name='Cello')
    contrabass = pretty_midi.Instrument(program=CONTRABASS, name='Contrabass')
    harp = pretty_midi.Instrument(program=HARP, name='Harp')
    bells = pretty_midi.Instrument(program=BELLS, name='Bells')
    horn = pretty_midi.Instrument(program=HORN, name='Horn')
    trombone = pretty_midi.Instrument(program=TROMBONE, name='Trombone')
    strings = pretty_midi.Instrument(program=STRINGS, name='StringsPad')
    sitar = pretty_midi.Instrument(program=SITAR, name='Sitar')
    drums = pretty_midi.Instrument(program=0, is_drum=True, name='Drums')
    for inst in (dulcimer, flute, cello, contrabass, harp, bells, horn,
                 trombone, strings, sitar, drums):
        pm.instruments.append(inst)

    seg_dir = os.path.join(BASE, 'music_segments_chinese')
    os.makedirs(seg_dir, exist_ok=True)

    # ---- opening (0-5 s): low drum + motif, sparse, 60 BPM feel ----
    # Chinese re-orchestration: motif on Dulcimer (not Koto), no
    # flute in the opening, drums + low root from the first second.
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=DRUM_NOTE, start=0.0, end=0.6))
    drums.notes.append(pretty_midi.Note(
        velocity=85, pitch=BASS_DRUM, start=0.0, end=0.5))
    drums.notes.append(pretty_midi.Note(
        velocity=55, pitch=CRASH, start=0.0, end=1.0))
    drums.notes.append(pretty_midi.Note(
        velocity=80, pitch=DRUM_NOTE, start=2.5, end=3.1))
    mot = [67, 69, 72, 74]
    for j, p in enumerate(mot):
        s = 0.5 + j * 0.9
        dulcimer.notes.append(pretty_midi.Note(
            velocity=80, pitch=p, start=s, end=s + 0.8))
    # low root: contrabass holds C2 under the opening
    contrabass.notes.append(pretty_midi.Note(
        velocity=52, pitch=36, start=0.0, end=5.0))
    # pad: tonic C, whole opening
    strings.notes.append(pretty_midi.Note(
        velocity=45, pitch=48, start=0.0, end=5.0))
    strings.notes.append(pretty_midi.Note(
        velocity=40, pitch=55, start=0.0, end=5.0))

    # ---- 83 segments (5-337 s) ----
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
            if cur_period_idx is not None:
                # close the previous pad 1 s into the new period
                # (it was started with an end time we now extend)
                pass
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

        # --- Dulcimer melody (was Koto; same pitches/velocities) ---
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
            dulcimer.notes.append(pretty_midi.Note(
                velocity=v, pitch=pitch, start=s, end=e))

        # --- Cello under-voice (erhu substitute): sings the melody
        # at half density, one octave lower, legato (each note held
        # until the next selected note). Velocity ~25 below the
        # melody so the Dulcimer stays on top. ---
        sel = [n for j, n in enumerate(mel) if j % 2 == 0]
        for k, (pitch, s, e, v) in enumerate(sel):
            nxt = sel[k + 1][1] if k + 1 < len(sel) else t1
            cello.notes.append(pretty_midi.Note(
                velocity=max(50, v - 25), pitch=pitch - 12,
                start=s, end=nxt))

        # --- Contrabass: one low root per segment (tonic two
        # octaves down), so the whole film has a floor under it. ---
        contrabass.notes.append(pretty_midi.Note(
            velocity=50, pitch=tonic - 24, start=t0, end=t1))

        # --- Flute (demoted): only a rare ornament now — peaceful
        # segments, every 5th segment, 1.5 s, velocity 35, at the
        # tonic (one octave lower than before). No flute in war or
        # grief segments, none in the opening/closing. ---
        if mood == 'peace' and i % 5 == 0:
            flute.notes.append(pretty_midi.Note(
                velocity=35, pitch=tonic, start=t0, end=t0 + 1.5))

        # --- drums through the whole film (was war/grief only) ---
        if mood == 'war':
            # floor-tom pulse every 0.5 s + bass drum every 1 s
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=100, pitch=DRUM_NOTE, start=t, end=t + 0.3))
                t += 0.5
            t = t0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=105, pitch=BASS_DRUM, start=t, end=t + 0.4))
                t += 1.0
        elif mood == 'grief':
            # sparse drum: one floor tom + one bass drum per segment
            drums.notes.append(pretty_midi.Note(
                velocity=85, pitch=DRUM_NOTE, start=t0, end=t0 + 0.4))
            drums.notes.append(pretty_midi.Note(
                velocity=75, pitch=BASS_DRUM, start=t0 + 2.0, end=t0 + 2.4))
        else:
            # peace: slow deep heartbeat — bass drum on the
            # downbeat, floor tom every 2 s
            drums.notes.append(pretty_midi.Note(
                velocity=68, pitch=BASS_DRUM, start=t0, end=t0 + 0.4))
            t = t0 + 1.0
            while t < t1 - 1e-9:
                drums.notes.append(pretty_midi.Note(
                    velocity=72, pitch=DRUM_NOTE, start=t, end=t + 0.3))
                t += 2.0
        # crash accent on unification segments (sparing, vel 50)
        if year in UNIFICATION_YEARS:
            drums.notes.append(pretty_midi.Note(
                velocity=50, pitch=CRASH, start=t0, end=t0 + 1.0))

        # --- period colour instruments ---
        if year in (-2070, -1600, -1046) or year in UNIFICATION_YEARS:
            # bronze bells (bianzhong substitute) at segment start:
            # ritual periods + every unification, not just -1600/-1046
            bells.notes.append(pretty_midi.Note(
                velocity=65, pitch=72, start=t0, end=t0 + 1.2))
        if year in (-221, 581, 618, 1368):
            # grand horn sustained
            horn.notes.append(pretty_midi.Note(
                velocity=70, pitch=tonic, start=t0, end=t1))
        if year in (-221,):
            trombone.notes.append(pretty_midi.Note(
                velocity=75, pitch=tonic - 12, start=t0, end=t1))
        if year in (420, 1127):
            # cello long line (erhu substitute)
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

        # --- per-segment reference MIDIs are written after the loop
        # (time-sliced from the full track), not here. ---

    # close the last pad at the end of the last segment (337 s)
    for n in strings.notes[-2:]:
        n.end = OPEN_S + N_SEG * SEG_S

    # ---- closing (337-343 s): motif reprise + low drum ----
    # Chinese re-orchestration: motif on Dulcimer + Cello doubling
    # an octave lower, no flute, drums + low root, one crash accent.
    ct0 = OPEN_S + N_SEG * SEG_S  # 337
    drums.notes.append(pretty_midi.Note(
        velocity=90, pitch=DRUM_NOTE, start=ct0, end=ct0 + 0.6))
    drums.notes.append(pretty_midi.Note(
        velocity=85, pitch=BASS_DRUM, start=ct0, end=ct0 + 0.5))
    drums.notes.append(pretty_midi.Note(
        velocity=55, pitch=CRASH, start=ct0, end=ct0 + 1.0))
    drums.notes.append(pretty_midi.Note(
        velocity=80, pitch=DRUM_NOTE, start=ct0 + 2.5, end=ct0 + 3.1))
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

    pm.write(os.path.join(BASE, 'music_full_chinese.mid'))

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
    print(f'wrote music_full_chinese.mid ({total_notes} notes, '
          f'{len(pm.instruments)} instruments)')
    print(f'wrote {len(segs)} per-segment MIDIs to music_segments_chinese/')
    print(f'duration: {pm.get_end_time():.1f} s (target {TOTAL_S})')


if __name__ == '__main__':
    main()
