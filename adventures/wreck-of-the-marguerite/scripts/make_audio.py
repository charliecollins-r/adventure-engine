#!/usr/bin/env python3
"""The Wreck of the Marguerite: stand-in sounds and music from code (tools/sfx.py recipes, tools/chiptune.py songs).
Run from anywhere:

    python3 adventures/wreck-of-the-marguerite/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects about -18..-21 LUFS,
footsteps -24, room beds -30 (under the music), the chiptune dusk pulse -22 only while its take is missing, and the
recorded score's four loops -23 (the dusk cue among them since Dec 22 2026; cut
from the raw takes in audio/music/source/). Under water everything is heard through a brass helmet:
the effects are low-passed and a little hollow. build_adventure.py wires each file in as soon as it exists; real
recordings replace them file by file. Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
import sfx, chiptune
sys.path.insert(0, HERE)
import morse

A = os.path.join(SCN, 'audio')
os.makedirs(os.path.join(A, 'steps'), exist_ok=True)
SR = sfx.SR
R = np.random.default_rng(11)


def env(secs, attack, tau):
    tt = sfx.t(secs)
    return np.clip(tt / attack, 0, 1) * np.exp(-tt / tau)


def wet(x, hi=1800):
    """Heard through the helmet under water: dull, with a short hollow ring of brass."""
    y = sfx.band(x, None, hi)
    d = int(0.011 * SR)
    y[d:] += 0.35 * y[:-d]
    return sfx.norm(y)


def pad(x, secs):
    n = int(secs * SR)
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def mix(secs, *parts):
    """parts: (signal, start seconds, gain)."""
    out = np.zeros(int(secs * SR))
    for x, t0, g in parts:
        i = int(t0 * SR)
        m = min(len(x), len(out) - i)
        if m > 0:
            out[i:i + m] += g * x[:m]
    return out


def bubbles(secs, rate=8.0, seed=1, lo=300, hi=1400):
    r = np.random.default_rng(seed)
    out = np.zeros(int(secs * SR))
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2) + 2)):
        s = int(t0 * SR)
        if s >= len(out) - 2000:
            break
        f = lo + (hi - lo) * r.random()
        k = np.arange(1600) / SR
        out[s:s + 1600] += np.sin(2 * np.pi * f * (1 + 4 * k) * k) * np.exp(-k / 0.012) * (0.3 + 0.7 * r.random())
    return out


def bell(f=110.0, secs=4.0):
    """The fallen funnel struck like a bell: inharmonic partials, long and low."""
    ratios = [1.0, 2.32, 2.76, 4.07, 5.4]
    return sfx.norm(sfx.tone([f * k for k in ratios], secs, [1.6, 1.0, 0.8, 0.5, 0.3], [1, 0.6, 0.5, 0.3, 0.2]) +
                    0.2 * sfx.noise(secs, 200, 2000) * env(secs, 0.001, 0.02))


def tap(pitch=1.0, secs=0.5):
    """A hammer on hull plate: a hard clink and a short ring."""
    return sfx.norm(sfx.tone([420 * pitch, 1130 * pitch, 2050 * pitch], secs, [0.18, 0.08, 0.04], [1, 0.6, 0.3]) +
                    0.5 * sfx.noise(secs, 1500, 6000) * env(secs, 0.001, 0.006))


def taps(pattern, unit=0.16):
    """Morse on the hull: S short, L long (a long is a struck plate left ringing, three units)."""
    parts, t0 = [], 0.0
    for c in pattern:
        if c == ' ':
            t0 += unit * 3
            continue
        parts.append((tap(1.0, 1.2 if c == 'L' else 0.5) * (1.0 if c == 'L' else 0.8), t0, 1.0))
        t0 += unit * (4 if c == 'L' else 2)
    return mix(t0 + 1.2, *parts)


MORSE_UNIT = 0.1    # build_adventure.py's MORSE_UNIT: the hammer pose and these taps keep the same time


def morse_taps(word, unit=MORSE_UNIT):
    """A word in Morse on the hull (scripts/morse.py), each mark a tap_short or tap_long where the pose strikes."""
    parts, t0 = [], 0.0
    for kind, n in morse.timeline(word):
        if kind in ('dot', 'dash'):
            parts.append((tap(1.0, 1.2 if kind == 'dash' else 0.5) * (1.0 if kind == 'dash' else 0.8), t0, 1.0))
        t0 += unit * n
    return mix(t0 + 1.2, *parts)


def creak(secs=1.6, f=70, seed=2):
    """A hull plate or a rope under load: a slow, rough groan."""
    r = np.random.default_rng(seed)
    tt = sfx.t(secs)
    fr = f * (1 + 0.25 * np.sin(2 * np.pi * (0.4 + 0.3 * r.random()) * tt))
    saw = 2 * ((np.cumsum(fr) / SR) % 1) - 1
    grain = (r.random(len(tt)) < 0.02) * 1.0
    return sfx.norm(sfx.band(saw * (0.6 + sfx.band(grain, None, 60) * 8), 80, 1400) * np.sin(np.pi * tt / secs) ** 2)


def rasp_cut(strokes=7):
    return wet(sfx.rasp(strokes, 5.0), 2600)


def hiss(secs=1.4):
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 2500, 9000) * np.clip(tt / 0.05, 0, 1) * np.exp(-tt / 0.6))


def breath(secs=2.6):
    """Faceplate cracked in the air pocket: a valve hiss, then a deep, shaky breath in and out."""
    tt = sfx.t(secs)
    inhale = sfx.noise(secs, 400, 3000) * np.exp(-((tt - 1.0) / 0.35) ** 2)
    exhale = sfx.noise(secs, 250, 1800) * np.exp(-((tt - 2.0) / 0.3) ** 2) * 0.7
    return sfx.norm(mix(secs, (hiss(0.4), 0, 0.4)) + inhale + exhale)


def gasp(secs=1.2):
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 500, 3500) * np.exp(-((tt - 0.25) / 0.1) ** 2) +
                    0.6 * sfx.noise(secs, 300, 2000) * np.exp(-((tt - 0.8) / 0.25) ** 2))


def whoosh(secs=1.2):
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 120, 1200, 'brown') * np.sin(np.pi * tt / secs) ** 3 + 0.3 * bubbles(secs, 30, 5))


def gulp(secs=1.0):
    """Bartholomew opening his mouth: a deep suck of water and a thump."""
    tt = sfx.t(secs)
    suck = sfx.noise(secs, 60, 500, 'brown') * np.sin(np.pi * np.clip(tt / 0.6, 0, 1)) ** 2
    thump = np.sin(2 * np.pi * np.cumsum(55 + 60 * np.exp(-(tt - 0.6).clip(0) / 0.03)) / SR) * \
        (tt > 0.6) * np.exp(-(tt - 0.6).clip(0) / 0.1)
    return sfx.norm(suck + thump)


def crackle(secs=3.0, rate=14, seed=4):
    """A wax cylinder's surface noise: hiss and ticks."""
    r = np.random.default_rng(seed)
    out = sfx.noise(secs, 1500, 6000) * 0.15
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2) + 2)):
        s = int(t0 * SR)
        if s >= len(out) - 200:
            break
        out[s:s + 150] += sfx.band(r.standard_normal(150), 1000, 8000) * np.exp(-np.arange(150) / 25) * r.random()
    return sfx.norm(out)


def piano(secs=3.0):
    """One key of a drowned piano: a dull, out-of-tune note."""
    f = 196.0
    return wet(sfx.tone([f, f * 2.01, f * 3.03, f * 1.007], secs, [1.2, 0.6, 0.3, 1.0], [1, 0.4, 0.2, 0.6]), 2200)


def paper(secs=0.8):
    tt = sfx.t(secs)
    return wet(sfx.noise(secs, 600, 4000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 5 * tt))) * np.sin(np.pi * tt / secs), 2500)


def boots(off=True):
    """Unlacing the lead boots: two heavy clunks on the deck, and her rising with a rush of bubbles (or settling)."""
    secs = 2.0
    c1, c2 = wet(sfx.clunk(0.7), 1200), wet(sfx.clunk(0.7), 1100)
    rise = sfx.noise(secs, 200, 1500) * np.sin(np.pi * sfx.t(secs) / secs) ** 2 * 0.5 + bubbles(secs, 18, 3) * 0.6
    if off:
        return sfx.norm(mix(secs, (c1, 0.0, 1.0), (c2, 0.35, 0.9), (rise, 0.5, 0.8)))
    return sfx.norm(mix(secs, (rise[::-1], 0.0, 0.6), (c1, 1.2, 1.0), (c2, 1.5, 0.9)))


def basket(secs=2.4):
    """Teo's basket line: the rope creaking through the block and a basket bumping down."""
    return sfx.norm(mix(secs, (creak(1.8, 140, 7), 0, 0.6), (bubbles(secs, 6, 8), 0, 0.4),
                        (wet(sfx.knock(2, 0.2, 0.8), 1500), 1.8, 0.8)))


def boot_step(variant):
    """A lead-soled boot on sand and plate under water: a slow, heavy thud with a puff of silt."""
    r = np.random.default_rng(300 + variant)
    secs = 0.45
    tt = sfx.t(secs)
    thud = np.sin(2 * np.pi * np.cumsum(55 + 30 * np.exp(-tt / 0.03)) / SR) * env(secs, 0.004, 0.07)
    silt = sfx.noise(secs, 200, 1200) * env(secs, 0.02, 0.12) * (0.3 + 0.2 * r.random())
    return wet(0.9 * thud + silt, 900)


# the effects, each where it happens
FX = [
    ('funnel_bell', wet(bell(), 2400), -18), ('tap', wet(taps('SSS'), 2600), -19),
    ('tap_name', wet(morse_taps('MARCHAND'), 2600), -19),     # her answer, when she can't stand and strike
    ('tap_long', wet(tap(1.0, 1.2), 2600), -19), ('tap_short', wet(tap(1.0, 0.5), 2600), -19),
    ('clamp', wet(sfx.clank(1.2), 2000), -19), ('clang', wet(sfx.clank(0.7, 1.2), 1600), -18),
    ('cut', rasp_cut(), -20), ('hiss', hiss(), -21), ('helmet_hiss', wet(hiss(1.8), 4000), -21),
    ('breath', breath(), -19), ('gasp', gasp(), -19), ('whoosh', wet(whoosh(), 1400), -20),
    ('grouper', wet(gulp(), 1200), -19), ('crackle', crackle(), -22), ('piano', piano(), -20),
    ('paper', paper(), -21), ('boots_off', boots(True), -19), ('boots_on', boots(False), -19),
    ('basket', basket(), -20), ('unlock', wet(sfx.twist(), 2200), -19),
    ('dial', wet(sfx.snap(0.25), 3000), -22), ('hatch_open', wet(mix(2.6, (creak(2.0, 90, 4), 0, 1.0),
                                                                   (sfx.clunk(0.8), 1.8, 0.8)), 1600), -18),
    ('safe_open', wet(mix(2.2, (sfx.snap(0.3), 0, 0.7), (sfx.snap(0.3), 0.18, 0.7), (creak(1.6, 120, 6), 0.5, 0.9)),
                      2000), -19),
    # the tenants (round 7): a creature darting off in a burst of bubbles, and claws skittering on iron
    ('blub', wet(bubbles(0.9, 16, 21, 220, 900), 1400), -21), ('skitter', wet(sfx.knock(6, 0.055, 2.6), 3000), -22),
]
for name, x, lufs in FX:
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)

# the leak (music_variants while `leak` holds: the music drops out under it): a thin, wavering whistle at the
# coupling over a steady hiss and a stream of bubbles, heard through the helmet; an 8 s loop
LK = 8.0
tt = sfx.t(LK)
wob = 2150 + 60 * np.sin(2 * np.pi * tt / 2.0) + 25 * np.sin(2 * np.pi * tt * 5.3)
whistle = np.sin(2 * np.pi * np.cumsum(wob) / SR) * (0.55 + 0.25 * np.sin(2 * np.pi * tt / 1.0) ** 2)
leak = sfx.norm(0.35 * whistle + 0.6 * sfx.noise(LK, 2500, 8000) + 0.5 * bubbles(LK, 6, 41))
sfx.save(wet(leak, 6000), os.path.join(A, 'leak_whistle.mp3'), lufs=-24, loop=True)

# the chimes (setting.sounds)
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([392.0, 523.3, 659.3, 784.0, 1046.5], step=0.16, hold=1.2), os.path.join(A, 'win.mp3'), lufs=-18)
sfx.save(sfx.death_sting([440.0, 392.0, 349.2, 293.7]), os.path.join(A, 'death.mp3'), lufs=-18)

for i in range(1, 5):
    sfx.save_short(boot_step(i), os.path.join(A, 'steps', f'boot_{i}.mp3'), lufs=-24)
# round 12 (the director): up on the boiler room's catwalk ledge, in the trapped air, her boots ring on an iron
# grating, dry, heavier than a sailor's (sfx.footstep 'grating', the boots' weight; no water filter: it is air)
for i in range(1, 5):
    sfx.save_short(sfx.footstep('grating', variant=i, weight=1.4), os.path.join(A, 'steps', f'grating_{i}.mp3'),
                   lufs=-24)

# the opening: a liner's band far off over a night sea; the strike; the launch's morning
L = 9.0
sea = sfx.noise(L, 60, 700, 'brown') * (0.7 + 0.3 * np.sin(2 * np.pi * sfx.t(L) / 5.0))
sfx.save(sfx.bed(L, [sea, sfx.wind(L, 200, 900) * 0.3]), os.path.join(A, 'intro_night.mp3'), lufs=-24)
crash = mix(4.0, (sfx.slam(1.8), 0, 1.0), (creak(3.0, 45, 9), 0.2, 1.2), (sfx.noise(4.0, 60, 400, 'brown') *
                                                                      env(4.0, 0.01, 1.2), 0, 0.8))
sfx.save(crash, os.path.join(A, 'intro_crash.mp3'), lufs=-17)
sfx.save(sfx.norm(sfx.noise(1.6, 300, 5000) * env(1.6, 0.01, 0.35) + 0.6 * bubbles(1.6, 25, 9)),
         os.path.join(A, 'intro_splash.mp3'), lufs=-25)

# room beds (40 s loops)
B = 40
reef = [sfx.noise(B, 50, 400, 'brown') * 0.9, bubbles(B, 1.2, 21) * 0.5, sfx.band(bubbles(B, 0.5, 22), None, 900) * 0.6]
sfx.save(sfx.bed(B, reef), os.path.join(A, 'ambient_reef.mp3'), lufs=-30, loop=True)
hull = [sfx.noise(B, 40, 300, 'brown') * 0.9, bubbles(B, 0.6, 31) * 0.4,
        mix(B, (creak(2.5, 50, 12), 6, 0.8), (creak(3.0, 38, 13), 24, 0.7)),
        mix(B, *[(sfx.drip(0.7 + 0.4 * R.random()), t0, 0.25) for t0 in np.cumsum(R.exponential(3.0, 12)) if t0 < B - 1])]
sfx.save(sfx.bed(B, hull), os.path.join(A, 'ambient_hull.mp3'), lufs=-30, loop=True)
lap = sfx.noise(B, 150, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * sfx.t(B) / 3.3) ** 2)
gulls = np.zeros(int(B * SR))
for t0 in (5.0, 17.5, 29.0):
    d = 0.5
    k = sfx.t(d)
    g = np.sin(2 * np.pi * np.cumsum(1400 - 600 * k / d) / SR) * np.sin(np.pi * k / d)
    for rep in range(3):
        i = int((t0 + rep * 0.35) * SR)
        gulls[i:i + len(g)] += sfx.distant(g)[:len(g)] * 0.4
sfx.save(sfx.bed(B, [lap * 0.6, sfx.wind(B, 300, 1500) * 0.3, gulls]), os.path.join(A, 'ambient_launch.mp3'),
         lufs=-30, loop=True)

# music. The recorded score (Dec 20 2026, the owner's picks from a music casting page): three ElevenLabs Music takes
# in one key, A minor, each cut on its own phrase into a seamless loop (raw takes in audio/music/source/):
#   salvage_folk  topside, on the launch and at the sunset finale: musette accordion, nylon guitar, low clarinet and
#                 a ship's bell, 72 BPM in three (the owner: "that French one ... for the surface boat scene")
#   ghost_waltz   the passenger decks inside the wreck, from the stair hall and the music salon up to the bridge, and
#                 the opening: a detuned grand piano, glass harmonica and cello, 66 BPM in three (the owner: "the
#                 piano for the piano room")
#   deep_water    open water (the descent and the outer decks) and the lowest rooms (the hold, engine room, boiler
#                 room and stokehold): bowed vibraphone, harp, a far-off horn and a heartbeat bass, 60 BPM in four
# The dusk cue (the rival crew's charge at the stern) is recorded too since Dec 22 2026 (below), and the leak's
# whistle drops the music out, as before.
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit import audio as AU
MUSIC_LUFS = -23.0


def jump_point(x, sr, bpm, at, to, match_secs=2.0, hop=512):
    """Where to jump back inside one take: near beat `at` to near beat `to` (both searched 6 frames of `hop` samples
    either side), where the 2 s after each sound most alike (log-spectrum bands), then to the samples whose next 50 ms
    line up best. Returns (from_sample, to_sample)."""
    m = x.mean(1)
    B = AU._bands(m, hop)
    fps = sr / hop
    W = int(match_secs * fps)
    z = lambda a: (a - a.mean()) / (a.std() or 1)
    fa, fb = int(at * 60 / bpm * fps), int(to * 60 / bpm * fps)
    pairs = [(a, b) for a in range(fa - 6, fa + 7) for b in range(fb - 6, fb + 7) if a + W <= len(B) and b > 0]
    a, b = max(pairs, key=lambda p: (z(B[p[0]:p[0] + W]) * z(B[p[1]:p[1] + W])).mean())
    s0, s1, k = a * hop, b * hop, int(0.05 * sr)
    d = max(range(-hop, hop + 1), key=lambda d: float(np.dot(m[s0 + d:s0 + d + k], m[s1:s1 + k])))
    return s0 + d, s1


def recorded_loop(src, dst, bpm, beats, lufs=MUSIC_LUFS, crossfade=1.0, jump=None, bitrate='128k'):
    """audio/music/source/`src` cut to a seamless loop of about `beats` beats at `bpm`, mastered to `lufs` into
    audio/music/`dst`. Prints the length, the loudness and how the wrap reads; exits on a click or a hole.
    `jump` (beat, beat): the take plays on past the loop's end to the first beat, jumps back to the second (an
    equal-power blend over `crossfade` seconds where the two sound most alike) and plays on to the loop's end before
    it wraps: a longer loop out of one take, with no bar heard twice in a row (round 12: the waltz came round every
    21.7 s). `bitrate`: the loop's MP3 rate (round 14: the longer loops at 96 or 80 kbps keep the package where it
    was)."""
    import wave, tempfile
    x, sr = AU._load_stereo(os.path.join(A, 'music', 'source', src))
    cut = AU.loop_point(x, sr, bpm, beats)
    joins = []
    if jump:
        a, b = jump_point(x, sr, bpm, *jump)
        n = int(crossfade * sr)
        t = np.linspace(0, np.pi / 2, n)[:, None]
        x = np.concatenate([x[:a], x[a:a + n] * np.cos(t) + x[b:b + n] * np.sin(t), x[b + n:]])
        cut += a - b
        joins.append(a / sr)
    loop = AU.make_loop(x, sr, cut, crossfade)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'loop.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, os.path.join(A, 'music', dst), lufs, channels=2, bitrate=bitrate)
    seams = AU.seam_steps(loop, sr)
    body = np.abs(np.diff(loop.mean(1))).max()
    # the piece's own quietest 100 ms (its 5th percentile): a cue played in short notes with rests between them (the
    # dusk's ostinato) dips 15 dB under its 4 s reading many times a bar, so a wrap on such a rest is no hole
    m = loop.mean(1)
    w = int(0.1 * sr)
    rests = np.percentile([20 * np.log10(np.sqrt((m[i:i + w] ** 2).mean()) + 1e-9)
                           for i in range(0, len(m) - w, w // 2)], 5)
    for at, near, wide, step in seams:
        # a click: a sample step at the wrap larger than any inside the piece; a hole: the 100 ms round the wrap far
        # under the 4 s round it and quieter than the piece's own rests
        if step > body or (near < wide - 9 and near < rests):
            sys.exit(f'{dst}: the loop does not wrap cleanly at {at:.2f} s (100 ms {near:.1f} dB, 4 s {wide:.1f} dB, '
                     f'step {step:.3f} against {body:.3f} inside the piece)')
    # a tune that is mostly bass reads fine in LUFS and is near silent on a laptop or a phone (Halfmoon, round 18):
    # the loop is read again through a 200 Hz high-pass, and more than 8 dB under the whole piece stops the build
    # (these three measure 3 to 4 dB, so none needed its tune lifted)
    out = os.path.join(A, 'music', dst)
    small = AU.small_speaker(out) if hasattr(AU, 'small_speaker') else got
    if got - small > 8:
        sys.exit(f'{dst}: mostly bass: {small:.1f} LUFS through a 200 Hz high-pass against {got:.1f} whole')
    for j in joins:          # the jump back reads like a wrap: no step, no hole
        k, w2 = int(0.05 * sr), 2 * sr
        jj = int(j * sr)
        near = 20 * np.log10(np.sqrt((m[jj - k:jj + k] ** 2).mean()) + 1e-9)
        wide = 20 * np.log10(np.sqrt((m[max(0, jj - w2):jj + w2] ** 2).mean()) + 1e-9)
        if near < wide - 9 and near < rests:
            sys.exit(f'{dst}: the jump back at {j:.2f} s leaves a hole ({near:.1f} dB against {wide:.1f})')
        print(f'  audio/music/{dst}: jumps back at {j:.2f} s (100 ms {near:.1f} dB / 4 s {wide:.1f} dB)')
    print(f'  audio/music/{dst}: {len(loop) / sr:.2f} s, {got:.1f} LUFS ({small:.1f} through a 200 Hz high-pass), '
          f'peak {AU.peak(out):.1f} dB, wrap 100 ms {seams[0][1]:.1f} dB / 4 s {seams[0][2]:.1f} dB, step '
          f'{seams[0][3]:.3f} (largest inside {body:.3f})')
    return len(loop) / sr


# the beat counts were chosen where each take wraps cleanly: the surface's ten bars before its fade-out, the waltz's
# first eight (at twelve its 100 ms round the wrap fell 11 dB under the bars round it), the deep water's eight
# round 14 (the panel: the loops are short, the folk band came round every 25 s): each take is about 36 s, so every
# loop now plays on past its old end, jumps back where two bars sound most alike (jump_point) and plays to the wrap
# again: the folk band about 42 s, the deep water about 54, the dusk about 50, none past its take's fade-out; the
# melodic two at 96 kbps, the two beds of sound at 80, so the score costs the package what it did
s1 = recorded_loop('salvage_folk.mp3', 'salvage_folk.mp3', 72, 30, crossfade=1.5, jump=(27, 6), bitrate='96k')
# round 12 (the director): the waltz came round every 21.7 s with a lift at the wrap. One take is all there is (36 s),
# so the loop now plays on to its tenth bar, jumps back to its fourth bar where the two sound most alike, and plays
# the eighth bar's end into the wrap again: about 41 s before it repeats, the wrap blended over 2 s
s2 = recorded_loop('ghost_waltz.mp3', 'ghost_waltz.mp3', 66, 24, crossfade=2.0, jump=(30, 9), bitrate='96k')
s4 = recorded_loop('deep_water.mp3', 'deep_water.mp3', 60, 32, crossfade=1.5, jump=(28, 6), bitrate='80k')
for old in ('music_reef.mp3', 'music_deep.mp3', 'music_launch.mp3'):   # the chiptune stand-ins the recordings replace
    if os.path.exists(os.path.join(A, old)):
        os.remove(os.path.join(A, old))
# the dusk cue (Dec 22 2026, the owner: replace the chiptune): one ElevenLabs Music take in the score's key and world
# (scripts/music_takes.json: A minor, 96 BPM in four, a detuned piano's low ostinato, pizzicato cello and bass, a
# heartbeat drum, woodblock ticks, the ship's bell, glass harmonica and bowed vibraphone, a far muted horn), cut on
# twelve bars; the chiptune is written only while the take is missing
if os.path.exists(os.path.join(A, 'music', 'source', 'dusk.mp3')):
    s3 = recorded_loop('dusk.mp3', 'dusk.mp3', 96, 48, crossfade=1.5, jump=(44, 12), bitrate='80k')
    if os.path.exists(os.path.join(A, 'music_dusk.mp3')):
        os.remove(os.path.join(A, 'music_dusk.mp3'))
else:
    dusk_song = {
        'tempo': 104, 'loop': True, 'loudness': -22,
        'tracks': [
            {'voice': 'bass', 'volume': 0.55, 'repeat': 4, 'notes': 'D2:1 D2:1 r:1 D2:1 F2:1 r:1 E2:1 C2:1'},
            {'voice': 'pad', 'volume': 0.22, 'notes': 'D3+F3+A3:8 | D3+F3+A3:8 | C3+E3+G3:8 | Bb2+D3+F3:4 A2+C#3+E3:4'},
            {'voice': 'brush', 'volume': 0.18, 'repeat': 8, 'notes': 'x:1 r:1 x:1 x:1 r:1 x:1 x:1 r:1'},
            {'voice': 'lead', 'volume': 0.2, 'notes': 'r:4 A4:2 G4:2 | F4:4 E4:4 | r:4 G4:2 A4:2 | Bb4:4 A4:4'},
        ],
    }
    s3 = chiptune.write(dusk_song, os.path.join(A, 'music_dusk.mp3'))
print(f"wrote audio/: {len(FX)} effects, chimes, boot steps, opening, 3 beds, and the recorded score in audio/music/: "
      f"salvage_folk ({s1:.1f} s), ghost_waltz ({s2:.1f} s), deep_water ({s4:.1f} s), dusk ({s3:.1f} s)")

# the recorded effects (Dec 22 2026, scripts/recorded_sfx.json): every sound with an ElevenLabs take replaces the
# stand-in written above at the same path; the rest stay code-made
import make_recorded_sfx
make_recorded_sfx.main()
