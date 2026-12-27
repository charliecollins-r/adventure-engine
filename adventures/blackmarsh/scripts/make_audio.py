#!/usr/bin/env python3
"""Blackmarsh's sound: room beds, effects and music. The effects, Gus's footsteps and the cell's and chow hall's bed
textures are ElevenLabs sound generations in audio/source/sfx/ (scripts/recorded_sources.json, fetched once each with
tools/advkit/soundgen.py: a cough and a fence on Dec 20 2026, the rest in round 24, Dec 22 2026); a few effects
(pickup, score, combine, the radio's sax phrase) and the beds' hums, wind and water are still made in code.

Run from the adventure folder: python3 scripts/make_audio.py   (Python 3 with NumPy, and ffmpeg)

Recipes come from the repo's tools/sfx.py (effects and beds) and tools/chiptune.py (music written as song files in
audio/songs/). Real recordings replace any stand-in file by file, at the same path. The originals in audio/source/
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
        parts.append(p); total += len(p); k += 1
    out = audio.joined(parts, sfx.SR, crossfade=0.15)[:n + f].copy()
    out[:f] = out[:f] * np.linspace(0, 1, f) + out[n:n + f] * np.linspace(1, 0, f)
    return out[:n]

def beds():
    # Round 25 (the independent panel, and audio.py --check: every bed's calls came back, self-correlation 0.97-1.0):
    # each event a bed holds is heard once a loop, each one its own (the three coughs of the take, drips each at its
    # own pitch, one slam, one gust of each part of the fence take), and the recorded layers are re-cut (grained)
    # instead of laid end to end; events at seeded random times, off the loop's seam
    rng = np.random.default_rng(16)
    def scattered(n, start, lo, hi):
        t, out = start, []
        for _ in range(n):
            out.append(t)
            t += rng.uniform(lo, hi)
        return [x for x in out if x < L - 1.5]
    def drips(times, lo, hi, gain, far=False):
        pitches = np.linspace(lo, hi, len(times)); rng.shuffle(pitches)
        return [sfx.at(sfx.drip(p), t, L, gain=rng.uniform(*gain), far=far) for t, p in zip(times, pitches)]
    # lights out: faint room tone, and a man coughing a few cells down the tier: two of the take's coughs, once each
    coughs = steps_from('cough', count=3, gap=0.25, length=0.45)
    sfx.save(sfx.bed(L, [sfx.hum(L, 60, 0) * 0.15, sfx.noise(L, None, 300, 'brown') * 0.05,
                         *[sfx.at(c, t, L, gain=rng.uniform(0.3, 0.45), far=True) for c, t in zip(coughs[::2], (9.0, 31.5))]]),
             'audio/ambient_cell_night.mp3', lufs=-30, loop=True)
    # cell by day: the cell block's recorded room tone (round 24: the hum alone read as a synth), the tube's hum, four
    # drips each at its own pitch, one door slamming far down the block
    sfx.save(sfx.bed(L, [grained(take('bed_cellblock'), L, seed=3) * 2.0, sfx.hum(L, 120) * 0.5,
                         *drips(scattered(4, 2.2, 7, 12), 0.75, 1.4, (0.15, 0.3)),
                         sfx.at(sfx.slam(), 29, L, gain=0.4, far=True)]),
             'audio/ambient_cell.mp3', lufs=-30, loop=True)
    # the yard: wind, and the chain-link rattling in one gust a loop. Round 26 (the independent panel, audio.py
    # --check 0.75): the wind's own swells (sfx.wind's two sines) came back as calls, and the fence take's two parts
    # are one rattle heard twice; the wind is re-cut (grained: no swell kept) and the fence rattles once (0.24 measured)
    sfx.save(sfx.bed(L, [grained(sfx.wind(2 * L), L, seed=2), sfx.at(sfx.load(FENCE, 0.4, 2.0), 11.5, L, gain=0.45)]),
             'audio/ambient_yard.mp3', lufs=-30, loop=True)
    # the showers: the extractor fan, a shower dripping, water somewhere in the pipes
    sfx.save(sfx.bed(L, [sfx.fan(L), sfx.running_water(L) * 0.4, *[sfx.at(sfx.drip(rng.uniform(1.05, 1.35)), t, L, gain=rng.uniform(0.22, 0.4)) for t in scattered(14, 1.2, 1.5, 5.5)]]),
             'audio/ambient_showers.mp3', lufs=-30, loop=True)
    # the pipe chase: steam hissing and a boiler throbbing deep in the walls (round 25: its far drips, under the
    # hiss, read as the same call coming back; the chase_drip sprite still shows the brick dripping)
    sfx.save(sfx.bed(L, [sfx.hiss(L), sfx.throb(L),
                         # Preacher flushing up the crawlspace for cover, faint: once a loop, then a long quiet
                         sfx.at(sfx.distant(sfx.flush(2.2)), 6.0, L, gain=0.3, far=True)]),
             'audio/ambient_chase.mp3', lufs=-30, loop=True)
    # the chow hall: a recorded hall of men murmuring over trays (round 24), re-cut, the tubes' hum under it
    sfx.save(sfx.bed(L, [grained(take('bed_chow'), L, seed=5) * 2.0, sfx.hum(L, 120) * 0.3]),
             'audio/ambient_chow.mp3', lufs=-30, loop=True)
    # the marsh at dawn (the ending): a soft wind over the reeds, water lapping, the drone passing high up once.
    # Round 26 (audio.py --check 0.66): five seconds of a steady drone matched itself 3 s on; it passes in 3 s now,
    # its pitch falling a quarter as it goes over (Doppler), and the wind is re-cut like the yard's (0.11 measured)
    sfx.save(sfx.bed(L, [grained(sfx.wind(2 * L, 120, 900), L, seed=4) * 0.7, sfx.running_water(L) * 0.25,
                         sfx.at(sfx.distant(sfx.buzz(3.0, fall=0.25)), 8, L, gain=0.35)]),
             'audio/ambient_marsh.mp3', lufs=-30, loop=True)

def kroll_round():
    """Hard soles coming down the tier, closer each step, and a ring of keys swinging on a belt."""
    import numpy as np
    n = int(4.5 * sfx.SR)
    out = np.zeros(n)
    for i in range(7):                                   # seven steps, louder as he comes
        step = sfx.band(sfx.noise(0.25), 90, 1400) * sfx.decay(0.25, 0.03) + 0.6 * sfx.tone([95], 0.25, [0.05])
        s0 = int((0.25 + i * 0.58) * sfx.SR)
        out[s0:s0 + len(step)] += step * (0.35 + 0.1 * i)
        for j in range(3):                               # the keys jingle on each step
            k = sfx.tone([3100 + 410 * j, 4700 + 230 * j], 0.12, [0.03, 0.02]) * 0.12 * (0.35 + 0.1 * i)
            k0 = s0 + int((0.04 + 0.03 * j) * sfx.SR)
            out[k0:k0 + len(k)] += k
    return sfx.distant(out)[:n]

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
    'pickup':       (lambda: sfx.chime(), -18),
    'score':        (lambda: sfx.brass([523.3, 659.3, 784.0, 1046.5], 0.09, 0.5), -18),
    'death':        (lambda: sfx.death_sting([329.6, 311.1, 293.7, 277.2]), -16),
    # dialogue is only what people say (owner, Dec 2026): what the narration around a line used to tell, a sound tells
    'radio_sax':    (lambda: radio_sax(), -19),       # Shoes's transistor radio playing: a tinny saxophone phrase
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
    'spork_tink':   (lambda: spork_tink(), -21),      # the bent spork dropped on the concrete as he falls (Lights Out, polish round 9)
}

def spork_tink():
    """A light metal spork dropped on concrete: a bright tink, a smaller bounce, a last tick."""
    n = int(0.7 * sfx.SR); out = sfx.np.zeros(n)
    for at, g in ((0.0, 1.0), (0.16, 0.45), (0.27, 0.2)):
        hit = sfx.tone([2650, 4130, 6020], 0.35, [0.06, 0.035, 0.02], [1, 0.6, 0.35]) + 0.3 * sfx.noise(0.35, 3000, 9000) * sfx.decay(0.35, 0.004)
        s0 = int(at * sfx.SR); out[s0:s0 + len(hit)] += g * hit[:n - s0]
    return out

def radio_sax():
    """A few bars of saxophone out of a cheap transistor speaker: an FM brass line, band-passed thin, with hiss."""
    line = sfx.brass([392.0, 466.2, 523.3, 587.3, 523.3, 466.2, 392.0, 349.2, 392.0], 0.17, 0.6, vib=0.02)
    hiss = sfx.noise(len(line) / sfx.SR + 0.01, 2000, 7000)[:len(line)]
    return sfx.band(line, 500, 3200) + 0.04 * hiss

def cuffs():
    """Handcuffs: two ratchets clicking shut, a chain jingle between."""
    n = int(1.0 * sfx.SR); out = sfx.np.zeros(n)
    for k, at in enumerate((0.05, 0.45)):
        for j in range(5):   # the ratchet: quick small clicks
            c = sfx.snap(0.12) * (0.5 + 0.1 * j)
            s0 = int((at + 0.03 * j) * sfx.SR); out[s0:s0 + len(c)] += c[:n - s0]
    ch = sfx.tone([3300, 4700, 5900], 0.3, [0.04, 0.03, 0.02]) * 0.25
    s0 = int(0.28 * sfx.SR); out[s0:s0 + len(ch)] += ch
    return out

def lighter():
    """A lighter: the wheel's scrape, a flick, the flame's soft breath."""
    scrape = sfx.noise(0.12, 2500, 9000) * sfx.decay(0.12, 0.03)
    flame = sfx.noise(0.9, 200, 1500, 'brown') * sfx.np.clip(sfx.t(0.9) / 0.05, 0, 1) * sfx.decay(0.9, 0.45) * 0.5
    out = sfx.np.zeros(int(1.1 * sfx.SR)); out[:len(scrape)] += scrape
    s0 = int(0.1 * sfx.SR); out[s0:s0 + len(flame)] += flame
    return out

def paper_tear():
    """A page torn out of a notebook: a rising rip of noise."""
    secs = 0.7
    rip = sfx.noise(secs, 900, 7000) * (0.4 + 0.6 * sfx.np.abs(sfx.noise(secs, None, 40)))
    return rip * sfx.np.clip(sfx.t(secs) / 0.05, 0, 1) * sfx.np.clip((secs - sfx.t(secs)) / 0.15, 0, 1)

def siren_distant(secs=6.0):
    """A prison siren a mile off across the water: a slow two-tone wail (a sine with a few soft harmonics gliding between
    two pitches, wavering), heavily low-passed, then a long reverb tail (decaying, spread echoes) and a fade."""
    np = sfx.np
    tt = sfx.t(secs)
    lo, hi, period = 560.0, 760.0, 2.4                       # two tones, a slow up-and-down wail
    glide = 0.5 - 0.5 * np.cos(2 * np.pi * tt / period)      # 0..1..0 each period
    f = lo + (hi - lo) * glide + 6 * np.sin(2 * np.pi * 5.5 * tt)   # the motor's waver
    ph = 2 * np.pi * np.cumsum(f) / sfx.SR
    tone = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    env = np.clip(tt / 0.8, 0, 1) * np.clip((secs - 1.2 - tt) / 1.5, 0, 1)   # swells in, dies before the tail
    dry = sfx.band(tone * env, 250, 1100)                     # far away: the highs gone
    out = np.zeros(len(dry) + int(2.0 * sfx.SR))
    rng = np.random.default_rng(7)
    for d in np.linspace(0.0, 1.9, 24):                       # a long, diffuse tail over the water
        s0 = int((d + rng.uniform(0, 0.04)) * sfx.SR)
        out[s0:s0 + len(dry)] += dry * (0.55 * np.exp(-d / 0.7) if d else 1.0)
    out = sfx.band(out, 200, 900)
    n = int(secs * sfx.SR)
    out = out[:n] * np.clip((secs - sfx.t(secs)) / 1.0, 0, 1)
    return out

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
    """Combining items (tape and twist) and the cell door's lock between rooms."""
    sfx.save(sfx.twist(), 'audio/combine.mp3', lufs=-18)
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
    """The opening cinematic (parts/intro.py): rain on the marsh, the prison bus's diesel coming along the causeway and
    stopping, the gate clanging shut far off, and a guard walking away down the tier after the cell door slams (the
    slam itself is door_slam.mp3). Timings match parts/intro.py: the bus stops at about 5 s, the gate at 5.2 s."""
    np = sfx.np
    # rain: bright hiss with a slow swell, a low wash under it, and drops on puddles (a loop)
    secs = 12.0
    rain = sfx.noise(secs, 1200, 9000) * (0.8 + 0.2 * np.sin(2 * np.pi * sfx.t(secs) / secs * 2)) * 0.5
    rain += sfx.noise(secs, 120, 700, 'brown') * 0.25
    rng = np.random.default_rng(3)
    rain += sum(sfx.at(sfx.drip(rng.uniform(1.4, 2.2)), rng.uniform(0, secs), secs, gain=rng.uniform(0.05, 0.12)) for _ in range(40))
    sfx.save(rain, 'audio/intro_rain.mp3', lufs=-26, loop=True)
    # the bus: a diesel idling up and pulling along (cylinder pulses on a low tone), fading up from far off, slowing to
    # a stop, then the air brakes' hiss
    secs = 6.5; tt = sfx.t(secs)
    rpm = np.where(tt < 4.2, 9.0, 9.0 - 3.5 * np.clip((tt - 4.2) / 0.8, 0, 1))
    pulse = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(rpm) / sfx.SR)) * 0.6
    eng = (np.sin(2 * np.pi * np.cumsum(38 + 4 * rpm) / sfx.SR) + 0.5 * sfx.band(sfx.noise(secs), 60, 500)) * pulse
    eng *= np.clip(tt / 3.0, 0.15, 1) * np.clip((5.6 - tt) / 0.6, 0, 1)
    air = sfx.np.zeros(len(tt)); h = sfx.hiss(1.0, swells=1) * sfx.decay(1.0, 0.35) * 1.4
    s0 = int(5.0 * sfx.SR); air[s0:s0 + len(h)] += h[:len(air) - s0]
    # what a laptop or phone speaker plays (first-impression panel, Dec 27 2026: the engine alone read 15.6 dB down
    # through a 200 Hz high-pass, close to silent on small speakers): the body's rattle and the tyres on the causeway's
    # gravel, on the same pulses and fades, then the low end shelved down and the rattle's band lifted
    rattle = sfx.band(sfx.noise(secs), 500, 3200) * (0.4 + 0.6 * pulse) * np.clip(tt / 3.0, 0.15, 1) * np.clip((5.6 - tt) / 0.6, 0, 1)
    bus = audio.eq(sfx.band(eng, 30, 1500) + 0.6 * rattle, sfx.SR, low_shelf=(180, -9), bell=(1000, 6, 2))
    sfx.save(bus + air, 'audio/intro_bus.mp3', lufs=-21)
    # the gate: a chain-link gate rolled shut and a steel slam, far across the water
    gate = np.concatenate([sfx.load(FENCE, 0.6, 1.7, pitch=0.8) * 0.6, np.zeros(int(0.05 * sfx.SR))])
    slam = sfx.slam()
    out = np.zeros(len(gate) + len(slam)); out[:len(gate)] += gate; out[int(0.9 * sfx.SR):int(0.9 * sfx.SR) + len(slam)] += slam
    sfx.save(sfx.distant(out), 'audio/intro_gate.mp3', lufs=-24)
    # a guard walking away down the tier, keys on his belt (Kroll's round, backwards: louder to quieter)
    sfx.save(kroll_round()[::-1].copy(), 'audio/intro_walkaway.mp3', lufs=-24)

if __name__ == '__main__':
    what = sys.argv[1:] or ['beds', 'effects', 'steps', 'foley', 'music', 'intro']
    for step in what:
        globals()[step]()
        print('made', step)
