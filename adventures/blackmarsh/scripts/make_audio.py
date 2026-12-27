#!/usr/bin/env python3
"""Blackmarsh's sound: room beds, effects and music. The effects, Gus's footsteps and the cell's and chow hall's bed
textures are ElevenLabs sound generations in audio/source/sfx/ (scripts/recorded_sources.json, fetched once each with
tools/advkit/soundgen.py: a cough and a fence on Dec 20 2026, most in round 24, Dec 22 2026, and the rest in the sound
pass, Dec 27 2026: the showers', tunnel's, yard's and marsh's beds, the night's ticks, drips, the opening's rain and bus,
and pickup, score, combine, the radio's sax and the spork). Only the cell's and chow hall's fluorescent hum is made
in code (sfx.hum, a 120 Hz tone: a tube's mains hum is that tone, under the rooms' recorded tone).

Run from the adventure folder: python3 scripts/make_audio.py   (Python 3 with NumPy, and ffmpeg)

Mixing helpers come from the repo's tools/sfx.py (placing, filtering, mastering) and tools/chiptune.py (song files
in audio/songs/, none left in play). The originals in audio/source/
are never written to; credits are in audio/CREDITS.md and metadata.credits.

Loudness: room beds -30 LUFS (quiet under everything), effects -18, the death and win stings -16, music as set in each
song file (-21 to -26; heard at setting.music_volume 0.35, about -30 to -35), the recorded win jingle -16 (an effect).

The music, one song file per cue (every audio/songs/*.json → audio/<name>.mp3), two of them recorded since Dec 24 2026:
    music_cell      the cell by day: RECORDED (ElevenLabs Music, recorded() below), a 120 s loop (a 40 s chorus three times, the middle one hushed) of a minor blues
    music_night     the cell at night, the theme at half speed, 48 s loop
    music_yard      the yard, C major, a little hope: the tune, the harmonica answering it, an F G Em Am bridge, 63 s loop
    music_showers   the showers: sparse pad and a bell echoing off the tiles, 70 bpm, 62 s loop
    music_chow      the chow hall: walking bass, clattery hi-hat, the theme on harmonica in the middle, 104 bpm, 60 s loop
    music_escape    the pipe chase: the theme fast, a counter-riff, a brass B section, 132 bpm, 58 s loop
    music_dawn      the marsh at first light (the ending): RECORDED (recorded() below), the sax over organ and strings
                    turning to A major, 37 s to a held chord (a view's music loops, so it starts again from its quiet
                    opening if the card stays up)
    win_jingle      the win sound (setting.sounds.win): RECORDED since Dec 27 2026 (recorded() below), a short sting in the
                    dawn cue's band, a sax phrase turning from A minor to a held A major chord, over the dawn cue
"""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx, chiptune, json
import numpy as np
from advkit import audio

COUGH = 'audio/source/sfx/cough.mp3'          # ElevenLabs sound generation (recorded_sources.json); three coughs
FENCE = 'audio/source/sfx/fence_rattle.mp3'   # ElevenLabs sound generation; the gust's peak 0.7-1.2 s in
L = 45                                                                              # bed loop length, seconds

def take(name, start=0.0, end=None):
    """An ElevenLabs take (audio/source/sfx/<name>.mp3), its silent head and tail trimmed (-50 dB under its peak)."""
    x = sfx.load(f'audio/source/sfx/{name}.mp3', start, end)
    env = np.abs(x); thr = env.max() * 10 ** (-50 / 20)
    on = np.nonzero(env > thr)[0]
    a, b = max(0, on[0] - int(0.005 * sfx.SR)), min(len(x), on[-1] + int(0.05 * sfx.SR))
    return x[a:b]

def looped(x, secs, xf=1.5):
    """A take laid end to end with crossfades to fill `secs`, wrapping, so a 10 s take makes a seamless bed layer."""
    n, f = int(secs * sfx.SR), int(xf * sfx.SR)
    out = np.zeros(n + f)
    ramp = np.ones(len(x)); ramp[:f] = np.linspace(0, 1, f); ramp[-f:] = np.linspace(1, 0, f)
    for s0 in range(0, n + f, len(x) - f):
        seg = (x * ramp)[:len(out) - s0]; out[s0:s0 + len(seg)] += seg
    out[:f] += out[n:n + f]   # the tail wraps onto the head
    return out[:n]

def steps_from(name, count=4, gap=0.35, length=0.34):
    """`count` single footsteps cut from a walking take: onsets (the 10 ms envelope rising past 18 dB under its
    peak) at least `gap` apart, the loudest `count` of them, each from just before its onset."""
    x = sfx.load(f'audio/source/sfx/{name}.mp3'); hop = int(0.01 * sfx.SR)
    db = 20 * np.log10(np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)]) + 1e-9)
    on = []
    for i in range(1, len(db)):
        if db[i] > db.max() - 18 and db[i - 1] <= db.max() - 18 and (not on or i - on[-1] >= gap / 0.01):
            on.append(i)
    best = sorted(sorted(on, key=lambda i: -db[i:i + 10].max())[:count])
    return [x[max(0, i * hop - int(0.015 * sfx.SR)):i * hop + int(length * sfx.SR)] for i in best]

def grained(x, secs, seed=0, xf=1.5):
    """A recorded take re-cut into a bed layer `secs` long (the independent panel's round 25: a 10 s take laid end to
    end came round four times a loop, the same tray clank every 10 s): pieces of about 0.8 s drawn from anywhere in it,
    never one holding a call (advkit.audio.regrained with avoid=calls(take), as Follow the Water's beds), joined, and
    the tail blended onto the head so it wraps."""
    n, f = int(secs * sfx.SR), int(xf * sfx.SR)
    avoid = audio.calls(x, sfx.SR)
    parts, k, total = [], 0, 0
    while total < n + f:
        p = audio.regrained(x, sfx.SR, grain=0.8, crossfade=0.15, jitter=0.4, seed=seed + k, avoid=avoid)
        parts.append(p); total += len(p) - int(0.15 * sfx.SR); k += 1   # each join takes its crossfade
    out = audio.joined(parts, sfx.SR, crossfade=0.15)[:n + f].copy()
    out[:f] = out[:f] * np.linspace(0, 1, f) + out[n:n + f] * np.linspace(1, 0, f)
    return out[:n]

def piece(name, a, b, fade=0.3):
    """Seconds a..b of a take (not trimmed), faded in and out over `fade` so it can be laid anywhere in a bed."""
    x = sfx.load(f'audio/source/sfx/{name}.mp3', a, b).copy()
    n = min(int(fade * sfx.SR), len(x) // 2)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x

def spliced(name, spans):
    """Stretches of one take (seconds, [(a, b), ...]) joined into one, each join blended over 0.2 s: a take's steady
    parts without the one event it holds, so the bed doesn't bring that event back every few seconds."""
    return audio.joined([sfx.load(f'audio/source/sfx/{name}.mp3', a, b) for a, b in spans], sfx.SR, crossfade=0.2)

def lv(x, db, peak=False):
    """`x` scaled to `db` dBFS: its RMS, or with `peak` its loudest 100 ms (an event's level, whatever its tail).
    Takes come at their own loudness, so a bed's layers are set against each other here before the bed is mastered."""
    x = np.asarray(x, dtype=np.float64)
    if peak:
        h = int(0.1 * sfx.SR)
        r = max(np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, max(1, len(x) - h), h // 2))
    else:
        r = np.sqrt(np.mean(x ** 2))
    return x * (10 ** (db / 20) / (r + 1e-12))

DRIP_ONSETS = (0.0, 0.6, 1.05, 1.3, 1.5, 1.85, 2.1, 2.85)   # seconds into audio/source/sfx/drips.mp3
BED, EVENT = -30.0, -24.0     # a bed's steady layer (RMS) and an event in it (its loudest 100 ms), before mastering

def save_bed(x, path, lufs=-30, kbps=64):
    """sfx.save() for a room bed, at a fixed `kbps` (the sound pass, Dec 27 2026: recorded beds are dense, and VBR
    -q:a 3 wrote them at about 130 kbps, 1.5 MB over the package budget): measured, gained to `lufs` under the same
    limiter, both channels the one mono mix (joint stereo spends next to nothing on the second), no fades (a loop)."""
    import tempfile, subprocess
    x = sfx.norm(np.asarray(x, dtype=np.float64), 0.9)
    with tempfile.TemporaryDirectory() as tmp:
        wav, raw = os.path.join(tmp, 'x.wav'), os.path.join(tmp, 'x.f32')
        x.astype('<f4').tofile(raw)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(sfx.SR), '-ac', '1', '-i', raw, wav], check=True)
        gain = lufs - sfx.loudness(wav)
        for _ in range(3):   # the encoder's low-pass takes a hiss-heavy bed's top off (the tunnel: 3.5 dB), so measure again
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                            '-ac', '2', '-ar', str(sfx.SR), '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', path], check=True)
            off = lufs - sfx.loudness(path)
            if abs(off) < 0.3:
                break
            gain += off

def beds():
    # Round 25 (the independent panel, and audio.py --check: every bed's calls came back, self-correlation 0.97-1.0):
    # each event a bed holds is heard once a loop, each one its own (the three coughs of the take, drips each its own,
    # one slam, one gust), and the recorded layers are re-cut (grained) instead of laid end to end; events at seeded
    # random times, off the loop's seam.
    # Dec 27 2026 (the sound pass): every bed is recorded material (scripts/recorded_sources.json): the night's ticks,
    # the showers, the tunnel, the yard's wind, the marsh at dawn and the drips are ElevenLabs takes too; only the
    # cell's and the chow hall's fluorescent hum stays a 120 Hz tone in code (a tube's mains hum is that tone, and both
    # rooms' recorded room tone carries the rest). Each layer is levelled with lv() against BED and EVENT.
    rng = np.random.default_rng(16)
    def scattered(n, start, lo, hi):
        t, out = start, []
        for _ in range(n):
            out.append(t)
            t += rng.uniform(lo, hi)
        return [x for x in out if x < L - 1.5]
    # eight recorded drips, each its own, cut at the take's onsets (its later drips sit 20-30 dB under the first)
    drop = [lv(piece('drips', max(0.0, t - 0.01), t + 0.22, 0.005), EVENT, peak=True) for t in DRIP_ONSETS]
    def drips(times, db, far=False):
        order = rng.permutation(len(drop))
        return [sfx.at(drop[order[i % len(drop)]], t, L, gain=10 ** ((db + rng.uniform(-3, 0)) / 20), far=far)
                for i, t in enumerate(times)]
    # lights out: the cell block through the door with the tubes off (its take re-cut another way, no hum), the old
    # building ticking once (two ticks or a low-passed tone read as a call coming back, audio.py --check), and a man
    # coughing a few cells down the tier: two of the take's coughs, once each
    coughs = steps_from('cough', count=3, gap=0.25, length=0.45)
    save_bed(sfx.bed(L, [lv(grained(take('bed_cellblock'), L, seed=26), BED - 3),
                         sfx.at(lv(piece('bed_night', 0.95, 2.6, 0.05), EVENT - 6, peak=True), 17.0, L),
                         *[sfx.at(lv(sfx.distant(c), EVENT - 2, peak=True), t, L) for c, t in zip(coughs[::2], (9.0, 31.5))]]),
             'audio/ambient_cell_night.mp3')
    # cell by day: the cell block's recorded room tone (round 24: the hum alone read as a synth), the tube's hum, four
    # drips, one door slamming far down the block (the slam's own take)
    # (the seed and levels chosen so no call comes back: self-correlation about 0.48, the night's about 0.45)
    save_bed(sfx.bed(L, [lv(grained(take('bed_cellblock'), L, seed=23), BED), lv(sfx.hum(L, 120), BED - 8),
                         *drips(scattered(4, 2.2, 7, 12), -10),
                         sfx.at(lv(sfx.distant(take('door_slam')), EVENT - 5, peak=True), 29, L)]),
             'audio/ambient_cell.mp3')
    # the yard: hot wind off the marsh, re-cut from the take's steady stretches, its one big gust heard once a loop
    # (as recorded, about 12 dB over the rest), and the chain-link rattling once (round 26: a bed's swells came back
    # as calls, so each is placed once)
    wind = spliced('bed_yard', [(0.5, 2.7), (7.3, 8.6)])
    gain = 10 ** (BED / 20) / np.sqrt(np.mean(wind ** 2))      # the gust keeps its own height over the wind
    save_bed(sfx.bed(L, [grained(wind, L, seed=2) * gain,
                         sfx.at(piece('bed_yard', 2.5, 8.2, 1.0) * gain, 27.0, L),
                         sfx.at(lv(sfx.load(FENCE, 0.4, 2.0), EVENT, peak=True), 11.5, L)]),
             'audio/ambient_yard.mp3')
    # the showers: the recorded room (the extractor fan, a shower head dripping, the pipes; its fade-out left off),
    # re-cut, and a few more drips of their own
    save_bed(sfx.bed(L, [lv(grained(take('bed_showers', 0, 7.8), L, seed=6), BED),
                         *drips(scattered(5, 3.1, 6, 10), -2)]),
             'audio/ambient_showers.mp3')
    # the pipe chase: the recorded tunnel, steam hissing and the boiler deep in the walls, re-cut (round 25: no
    # drips under the hiss; the chase_drip sprite still shows the brick dripping)
    save_bed(sfx.bed(L, [lv(grained(take('bed_tunnel', 0, 8.8), L, seed=8), BED),
                         # Preacher flushing up the crawlspace for cover, faint: once a loop, then a long quiet
                         sfx.at(lv(sfx.distant(take('flush')), EVENT - 4, peak=True), 6.0, L)]),
             'audio/ambient_chase.mp3')
    # the chow hall: a recorded hall of men murmuring over trays (round 24), re-cut, the tubes' hum under it
    save_bed(sfx.bed(L, [lv(grained(take('bed_chow'), L, seed=5), BED), lv(sfx.hum(L, 120), BED - 12)]),
             'audio/ambient_chow.mp3')
    # the marsh at dawn (the ending): the recorded marsh (wind in the reeds, water at the bank) re-cut without its
    # one bird, the bird heard once, and the drone passing high up once (its own take, far off and a little lower;
    # round 26: three seconds, so it can't match itself)
    save_bed(sfx.bed(L, [lv(grained(spliced('bed_marsh', [(0.0, 2.9), (5.3, 9.6)]), L, seed=4), BED),
                         sfx.at(lv(piece('bed_marsh', 2.9, 5.3, 0.15), EVENT, peak=True), 21.0, L),
                         sfx.at(lv(sfx.distant(sfx.load('audio/source/sfx/drone_buzz.mp3', 0.6, 3.6, pitch=0.85)), EVENT - 6, peak=True), 8, L)]),
             'audio/ambient_marsh.mp3')

EFFECTS = {   # file: (recipe, loudness); take(name): its ElevenLabs take (recorded_sources.json)
    'kroll_round': (lambda: take('kroll_round'), -20),
    'slot_clank': (lambda: take('slot_clank'), -18),
    'door_slam': (lambda: take('door_slam'), -17),
    'pipe_knock': (lambda: take('pipe_knock'), -18),
    'flush': (lambda: take('flush'), -20),
    'cough_pipe':   (lambda: sfx.band(sfx.load(COUGH), 250, 3500), -18),   # Preacher coughing next door, up the pipe (heard about -24)
    'valve_roar': (lambda: take('valve_roar'), -18),   # the chase's boiler-return valve opened
    'saw_rasp': (lambda: take('saw_rasp'), -19),
    'drone_buzz': (lambda: take('drone_buzz'), -18),
    'camera_servo': (lambda: take('camera_servo'), -22),
    'padlock_snap': (lambda: take('padlock_snap'), -17),
    'pickup': (lambda: take('pickup'), -18),           # a single harmonica note (the sound pass, Dec 27 2026)
    'score': (lambda: faded(take('score'), 1.1, 0.3), -18),   # the tenor sax's climb to its held note, cut short
    'death':        (lambda: sfx.death_sting([329.6, 311.1, 293.7, 277.2]), -16),
    # dialogue is only what people say (owner, Dec 2026): what the narration around a line used to tell, a sound tells
    'radio_sax': (lambda: take('radio_sax'), -19),    # Shoes's transistor radio playing: a tinny saxophone phrase
    'cuffs': (lambda: take('cuffs'), -19),           # cuffs on at the slot before the walk to the yard
    'lighter': (lambda: take('lighter'), -20),         # Dunleavy lights his cigarette at the yard gate
    'paper_tear': (lambda: take('paper_tear'), -20),      # Ruiz tears the marker out of his notebook
    'tray_clank': (lambda: take('tray_clank'), -19),   # a tray set down hard on a steel table (the chow hall)
    'fence_rattle': (lambda: sfx.load(FENCE, 0.55, 2.05), -19),   # a hand on the yard's chain-link (Preacher's fence)
    'siren_distant': (lambda: take('siren_distant'), -22),  # the six o'clock count siren, far across the marsh (the ending)
    # sounds for lines that say a thing answers (tools/lint/reactions.mjs: the words never narrate a silent picture)
    'door_bang': (lambda: take('door_bang'), -18),      # a fist on the steel cell door
    'mirror_rattle': (lambda: take('mirror_rattle'), -21),   # the shower mirror wobbling on its last screw
    'cart_squeak': (lambda: take('cart_squeak'), -21),     # a mop cart's dry wheel across the tiles
    'steam_hiss': (lambda: take('steam_hiss'), -20),               # the tunnel's steam answering back
    'spork_tink': (lambda: take('spork_tink'), -21),  # the bent spork dropped on the concrete as he falls (Lights Out, polish round 9)
}

def faded(x, end, fade):
    """A take cut at `end` seconds, its last `fade` seconds faded out."""
    x = np.asarray(x[:int(end * sfx.SR)], dtype=np.float64).copy()
    n = int(fade * sfx.SR); x[-n:] *= np.linspace(1, 0, n) ** 2
    return x

def effects():
    for name, (make, lufs) in EFFECTS.items():
        sfx.save(make(), f'audio/{name}.mp3', lufs=lufs)

STEPS = {'sandal': 'concrete', 'tile': 'tile', 'brick': 'brick'}   # file prefix: surface (Gus in rubber sandals)

TAKES = {'sandal': 'steps_concrete', 'tile': 'steps_tile', 'brick': 'steps_brick'}   # the recorded walks they're cut from

def steps():
    """Four footsteps per floor, cut from a recorded walk in rubber sandals on that floor (round 24; were sfx.footstep()),
    quiet under the room (-24 LUFS)."""
    os.makedirs('audio/steps', exist_ok=True)
    for name in STEPS:
        for i, x in enumerate(steps_from(TAKES[name]), 1):
            if name == 'sandal':
                x = softened(x)
            sfx.save_short(x, f'audio/steps/{name}_{i}.mp3', lufs=SOFT_LUFS if name == 'sandal' else -24)

# Dec 24 2026 (the owner: "gus footsteps in the cell are a little too slappy"): the rubber sandal's slap is its
# bright first few milliseconds, so the concrete steps (the cell, the yard, the chow hall) lose everything over about
# 1.8 kHz, the attack is eased in over 6 ms, the tail is cut to 0.22 s, and they sit 3 dB lower than the other floors.
SOFT_LUFS = -27

def softened(x, hi=1800, attack=0.006, length=0.22):
    x = sfx.band(np.asarray(x, dtype=np.float64), None, hi)[:int(length * sfx.SR)].copy()
    n = int(attack * sfx.SR); x[:n] *= np.linspace(0, 1, n) ** 2
    m = int(0.06 * sfx.SR); x[-m:] *= np.linspace(1, 0, m)
    return x

def foley():
    """Combining items and the cell door's lock between rooms."""
    sfx.save(take('combine'), 'audio/combine.mp3', lufs=-18)   # two harmonica notes rising (the sound pass, Dec 27 2026)
    sfx.save(take('door_clunk'), 'audio/door_clunk.mp3', lufs=-22)   # the cell door's bolt (an ElevenLabs take, round 24)

def music():
    """Every song file in audio/songs/ to audio/<name>.mp3, mastered to the song's own `loudness` (chiptune.write
    measures, applies the gain and limits peaks, so it lands exactly); then the recorded score over its stand-ins."""
    for path in sorted(glob.glob('audio/songs/*.json')):
        name = os.path.basename(path)[:-5]
        chiptune.write(json.load(open(path)), f'audio/{name}.mp3')
    recorded()

MUSIC_LUFS = -22.0      # where the chiptune cues sat (heard at setting.music_volume 0.35, about -31)

def hushed_passes(loop, sr, passes=3, hushed=(1,), cutoff=1400.0, gain_db=-5.0, ramp=3.0):
    """A seamless loop played `passes` times in a row, the passes in `hushed` (0-based) heard as if from down the
    tier: low-passed at `cutoff` Hz (zero phase, so the blend into it never combs) and `gain_db` quieter, eased in
    and out over `ramp` seconds at each pass's downbeat. The result still wraps where the loop did (the first and
    last passes are the loop itself). The first-room panel's round 2 (Dec 27 2026): the cell's 40 s chorus came
    round too often for the room a player spends longest in; no new recording."""
    from scipy.signal import butter, sosfiltfilt
    n = len(loop)
    x = np.tile(loop, (passes, 1))
    soft = sosfiltfilt(butter(4, cutoff, 'low', fs=sr, output='sos'), x, axis=0) * 10 ** (gain_db / 20)
    w = np.zeros(len(x))
    r = int(ramp * sr)
    for p in hushed:
        a, b = p * n, (p + 1) * n
        w[a:b] = 1.0
        w[a:a + r] = np.linspace(0, 1, r)
        w[b - r:b] = np.minimum(w[b - r:b], np.linspace(1, 0, r))
    return x * (1 - w)[:, None] + soft * w[:, None]


def recorded_loop(src, dst, bpm, beats, lufs=MUSIC_LUFS, crossfade=1.0, eq=None, passes=None):
    """audio/source/music/`src` (an ElevenLabs Music take, scripts/music_takes.json) cut to a seamless loop of
    `beats` beats at `bpm` and mastered to `lufs` into audio/`dst` (Halfmoon's and the Marguerite's recorded_loop()):
    exits on a click or a hole at the wrap, or a tune that is mostly bass (read through a 200 Hz high-pass)."""
    import wave, tempfile
    from advkit import audio as AU
    x, sr = AU._load_stereo(f'audio/source/music/{src}')
    if eq:   # a take that is mostly bass: lift its tune before the loop is cut (advkit.audio.eq, Halfmoon's theme)
        x = AU.eq(x, sr, **eq)
    cut = AU.loop_point(x, sr, bpm, beats)
    loop = AU.make_loop(x, sr, cut, crossfade)
    if passes:   # a longer loop from one chorus: the middle pass hushed (hushed_passes)
        loop = hushed_passes(loop, sr, **passes)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'loop.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, f'audio/{dst}', lufs, channels=2, bitrate='96k')
    seams = AU.seam_steps(loop, sr)
    body = np.abs(np.diff(loop.mean(1))).max()
    for at, near, wide, step in seams:
        if step > body or near < wide - 9:
            sys.exit(f'{dst}: the loop does not wrap cleanly at {at:.2f} s (100 ms {near:.1f} dB, 4 s {wide:.1f} dB, '
                     f'step {step:.3f} against {body:.3f} inside the piece)')
    small = AU.small_speaker(f'audio/{dst}')
    if got - small > AU.SMALL_SPEAKER_GAP:
        sys.exit(f'{dst}: mostly bass: {small:.1f} LUFS through a 200 Hz high-pass against {got:.1f} whole')
    print(f'  audio/{dst}: {len(loop) / sr:.2f} s loop, {got:.1f} LUFS ({small:.1f} on a small speaker), wrap 100 ms '
          f'{seams[0][1]:.1f} dB / 4 s {seams[0][2]:.1f} dB, step {seams[0][3]:.3f} (largest inside {body:.3f})')

def recorded_cue(src, dst, end, fade=3.0, lufs=MUSIC_LUFS):
    """A take played once to its held last chord: cut at `end` seconds (its tail faded over `fade`) and mastered."""
    import wave, tempfile
    from advkit import audio as AU
    x, sr = AU._load_stereo(f'audio/source/music/{src}')
    x = x[:int(end * sr)].copy()
    n = int(fade * sr)
    x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'cue.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, f'audio/{dst}', lufs, channels=2, bitrate='96k')
    small = AU.small_speaker(f'audio/{dst}')
    if got - small > AU.SMALL_SPEAKER_GAP:
        sys.exit(f'{dst}: mostly bass: {small:.1f} LUFS through a 200 Hz high-pass against {got:.1f} whole')
    print(f'  audio/{dst}: {end:.1f} s cue, {got:.1f} LUFS ({small:.1f} on a small speaker)')

def recorded():
    """The recorded score (Dec 24 2026, the owner's go twice): ElevenLabs Music takes in audio/source/music/
    (scripts/music_takes.json, fetched once each by tools/advkit/musicgen.py; credits.log), all in the cell theme's
    band and key. The cell's theme by day, a minor blues at 72 BPM (bass, brushes, piano, harmonica and a tenor sax),
    cut to 48 beats (twelve bars, 40 s) from its first downbeat and played three times as one 120 s loop, the middle
    chorus low-passed and quieter as if heard down the tier (hushed_passes; first-room panel, round 2: the 40 s loop
    came round too often in the room a player spends longest in); it is also setting.music. The night: the same band
    hushed at 72 BPM, 28 beats (the take thins and fades after 30 s). The yard and the showers share one piece, a
    loping 84 BPM blues with a dobro, 40 beats. The chow hall: a 92 BPM boogie shuffle with low sax honks, 48 beats.
    The pipe chase: 100 BPM, a bass ostinato and a muted tom, 56 beats; it came back mostly bass (15 dB under on a
    small speaker), so its tune is lifted before the cut (polish round 7: harder, the low shelf at 400 Hz and -24 dB
    and the band round 1.5 kHz up 10 dB, about 5.5 dB under through the high-pass; it was 9). The chow hall's boogie was then
    the bassiest (6.7 dB under; polish round 8): a gentler lift, the low shelf at 300 Hz and -8 dB, about 3 dB under. The dawn cue for the marsh ending is played once to its
    held chord (cut at 37 s). The win jingle (Dec 27 2026): a 10 s sting in the dawn cue's band, the sax's rising phrase
    landing on a held A major chord that dies away by about 8 s; cut at 8.5 s with a 1 s fade and mastered as an effect
    (-16 LUFS, the death sting's level), the last chiptune cue in play (its old song file, audio/songs/win_jingle.json, is gone)."""
    # three choruses, 144 beats (120 s): the band, the band heard down the tier, the band (first-room panel, round 2)
    recorded_loop('cell_theme.mp3', 'music_cell.mp3', 72, 48, passes=dict(passes=3, hushed=(1,)))
    recorded_loop('night.mp3', 'music_night.mp3', 72, 28, lufs=-26)
    recorded_loop('yard.mp3', 'music_yard.mp3', 84, 40)
    recorded_loop('chow.mp3', 'music_chow.mp3', 92, 48, eq=dict(low_shelf=(300, -8)))
    recorded_loop('escape.mp3', 'music_escape.mp3', 100, 56, lufs=-21, eq=dict(low_shelf=(400, -24), bell=(1500, 10, 5)))
    recorded_cue('dawn.mp3', 'music_dawn.mp3', 37.0)
    recorded_cue('win_sting.mp3', 'win_jingle.mp3', 8.5, fade=1.0, lufs=-16.0)

def intro():
    """The opening cinematic (parts/intro.py): rain on the marsh, the prison bus coming along the causeway and stopping,
    the gate clanging shut far off, and a guard walking away down the tier after the cell door slams (the slam itself
    is door_slam.mp3). Every sound is recorded since the sound pass (Dec 27 2026, scripts/recorded_sources.json):
    the rain and the bus are their own ElevenLabs takes, the gate the fence's and the slam's, the guard's steps cut
    from Kroll's round. The bus stops at BUS_STOP (7.8 s into the scene), the gate 0.3 s after."""
    # rain on the marsh and the causeway: the take re-cut into a 12 s loop (the scene's `loop`)
    sfx.save(grained(take('intro_rain'), 12.0, seed=11), 'audio/intro_rain.mp3', lufs=-26, loop=True)
    # the bus: its take (the diesel rolling along, then slowing to a stop, about 4.5-7 s in) with 1.5 s of its rolling
    # laid in front, so it stops as the picture does (7.8 s), fading up from far off over the first 3 s
    roll = sfx.load('audio/source/sfx/intro_bus.mp3', 0.5, 2.0)
    bus = audio.joined([roll, sfx.load('audio/source/sfx/intro_bus.mp3')], sfx.SR, crossfade=0.5)
    tt = np.arange(len(bus)) / sfx.SR
    bus = bus * np.clip(0.35 + 0.65 * tt / 3.0, 0, 1)
    n = int(0.4 * sfx.SR); bus[-n:] *= np.linspace(1, 0, n)
    sfx.save(bus, 'audio/intro_bus.mp3', lufs=-21)
    # the gate: the chain-link gate rolled shut and the steel slam's own take, far across the water
    gate = np.concatenate([sfx.load(FENCE, 0.6, 1.7, pitch=0.8) * 0.6, np.zeros(int(0.05 * sfx.SR))])
    slam = lv(take('door_slam'), -14, peak=True)
    out = np.zeros(int(0.9 * sfx.SR) + len(slam)); out[:len(gate)] += lv(gate, -20, peak=True)
    out[int(0.9 * sfx.SR):] += slam
    sfx.save(sfx.distant(out), 'audio/intro_gate.mp3', lufs=-24)
    # a guard walking away down the tier, keys on his belt: six of Kroll's recorded steps (kroll_round), each
    # quieter than the last
    steps = steps_from('kroll_round', count=6, gap=0.3, length=0.4)
    out = np.zeros(int(4.5 * sfx.SR))
    for i, st in enumerate(steps):
        s0 = int((0.15 + i * 0.6) * sfx.SR)
        seg = lv(st, -14, peak=True) * 0.72 ** i
        out[s0:s0 + len(seg)] += seg[:len(out) - s0]
    sfx.save(sfx.distant(out)[:len(out)], 'audio/intro_walkaway.mp3', lufs=-24)

if __name__ == '__main__':
    what = sys.argv[1:] or ['beds', 'effects', 'steps', 'foley', 'music', 'intro']
    for step in what:
        globals()[step]()
        print('made', step)
