#!/usr/bin/env python3
"""Every sound but the voices: the recorded effects trimmed and mastered, the small ones and the hushed room beds made in
code, footsteps by floor, and the recorded score cut into loops. Spends nothing: the takes are in audio/source/ (fetched
once with tools/advkit/soundgen.py and musicgen.py from recorded_sfx.json and music.json).

    python3 scripts/make_audio.py [sfx] [steps] [beds] [music]      (none named: all)

Loudness follows tools/advkit/audio.py TARGETS. The world has stopped, so outdoors has no birds, wind or water: a bed is
only the air of the place. The parlour, where time never stopped, has the one living bed, its fire.
"""

import json, os, subprocess, sys, tempfile, threading, zlib
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(SCN)
import numpy as np
import sfx
from advkit import audio

_run = subprocess.run
subprocess.run = lambda *a, **k: _run(
    *a, **({'stdin': subprocess.DEVNULL} if 'input' not in k and 'stdin' not in k else {}), **k
)  # ffmpeg never waits on a terminal
SR = sfx.SR
WANT = set(sys.argv[1:])
on = lambda k: not WANT or k in WANT
for d in ('sfx', 'steps', 'beds', 'music'):
    os.makedirs(f'audio/{d}', exist_ok=True)
SPEC = {s['name']: s for s in json.load(open('scripts/recorded_sfx.json'))['sounds']}


def one(s):
    """A take: silence off both ends, edges eased, mastered."""
    with tempfile.TemporaryDirectory() as tmp:
        a, b, src = f'{tmp}/a.wav', f'{tmp}/b.wav', f"audio/source/sfx/{s['name']}.mp3"
        top = 20 * np.log10(np.abs(audio._load_stereo(src)[0]).max() + 1e-9)  # the trim follows the take's own peak
        if top < -36:
            raise SystemExit(f"{s['name']}: the take is all but silent ({top:.0f} dB): make it in code")
        sr = f'silenceremove=start_periods=1:start_threshold={top - (52 if s['seconds'] >= 3 else 40):.0f}dB:start_silence=0.01'
        subprocess.run(
            [
                'ffmpeg',
                '-y',
                '-loglevel',
                'error',
                '-i',
                f"audio/source/sfx/{s['name']}.mp3",
                '-af',
                f'{sr},areverse,{sr},areverse',
                '-ac',
                '1',
                a,
            ],
            check=True,
        )
        n = audio.duration(a)
        subprocess.run(
            [
                'ffmpeg',
                '-y',
                '-loglevel',
                'error',
                '-i',
                a,
                '-af',
                f'afade=t=in:d=0.004,afade=t=out:st={max(0, n - min(.3, n / 5)):.3f}:d={min(.3, n / 5):.3f}',
                b,
            ],
            check=True,
        )
        got = audio.master(b, f"audio/sfx/{s['name']}.mp3", s['lufs'], short=n < 1.2)
    return f"{s['name']} {n:.2f}s {got:.1f}"


rng = np.random.default_rng(7)


def sweep(f0, f1, secs, tau, k=1.0):
    return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, int(secs * SR)) ** k) / SR) * sfx.decay(secs, tau)


def puff(secs, lo, hi, tau, attack=0.02):
    x = sfx.noise(secs, lo, hi) * sfx.decay(secs, tau)
    n = int(attack * SR)
    x[:n] *= np.linspace(0, 1, n)
    return sfx.norm(x)


def pad(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def mix(*xs):
    n = max(map(len, xs))
    return sum(pad(x, n) for x in xs)


def note(f, secs, tau):
    t = np.arange(int(secs * SR)) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) + 0.06 * sfx.noise(secs, f, f * 3)[: len(t)]) * np.exp(-t / tau)
    n = int(0.02 * SR)
    x[:n] *= np.linspace(0, 1, n)
    return x


def after(t, x):
    return np.concatenate([np.zeros(int(t * SR)), x])


def tock(pitch):
    x = sfx.load('audio/source/sfx/tick_tock.mp3', end=0.75, pitch=pitch)
    return x * np.linspace(1, 0, len(x)) ** 1.5


CODE = {
    # three takes that came back as something else: the cuckoo as one clunk, the great clock as one beat, its stopping as a tap
    'cuckoo': (
        lambda: mix(
            *[after(t, note(f, 0.34, 0.13)) for t, f in ((0, 740), (0.24, 587), (0.72, 740), (0.96, 587))],
            sfx.knock(1, pitch=1.6)[: int(0.1 * SR)] * 0.2,
        ),
        -19,
    ),
    'tick_tock': (
        lambda: mix(*[after(i * 0.72, tock(p) * g) for i, (p, g) in enumerate(((1.12, 0.7), (0.92, 0.8), (1.12, 0.95), (0.92, 1)))]),
        -18,
    ),
    'clock_stop': (
        lambda: mix(
            *[after(t, tock(p)[: int(0.4 * SR)] * g) for t, p, g in ((0, 1.2, 1), (0.24, 1.0, 0.9), (0.62, 1.1, 0.75))],
            after(0.95, sweep(330, 120, 0.55, 0.3) * 0.35),
        ),
        -19,
    ),
    'tooth_pop': (
        lambda: mix(
            sweep(260, 1500, 0.13, 0.05), np.concatenate([np.zeros(int(0.07 * SR)), sfx.drip(0.7)]) * 0.8, puff(0.2, 300, 2500, 0.03) * 0.5
        ),
        -17,
    ),  # its take came back silent
    'acorn': (
        lambda: mix(
            *[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=2.4) * g]) for t, g in ((0, 1), (0.16, 0.6), (0.27, 0.35))]
        ),
        -21,
    ),
    'boot_drop': (lambda: mix(sweep(120, 60, 0.3, 0.06), puff(0.3, 200, 1800, 0.04) * 0.6), -19),
    'far_thud': (lambda: sfx.distant(mix(sweep(90, 40, 0.7, 0.16), puff(0.7, 60, 600, 0.14) * 0.6)), -19),
    'fizz': (lambda: mix(puff(1.0, 3500, 9000, 0.35), sfx.chime((1568, 2093, 2637), gap=0.06) * 0.35), -20),
    'flick': (lambda: mix(puff(0.28, 700, 5000, 0.05), sweep(300, 1400, 0.28, 0.09) * 0.5), -18),
    'flop': (lambda: mix(sweep(110, 45, 0.5, 0.1), puff(0.5, 120, 1500, 0.07) * 0.7), -18),
    'glaze': (lambda: mix(sfx.chime((2093, 1568, 1174), gap=0.1), sfx.clank(pitch=2.6, secs=0.7) * 0.3), -19),
    'key_in': (
        lambda: mix(sfx.clank(pitch=2.0, secs=0.35), np.concatenate([np.zeros(int(0.13 * SR)), sfx.clank(pitch=1.5, secs=0.4) * 0.8])),
        -19,
    ),
    'ladder': (
        lambda: mix(
            *[
                np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=p) * 0.9])
                for t, p in ((0, 0.9), (0.42, 1.05), (0.84, 0.95), (1.26, 1.1))
            ]
        ),
        -21,
    ),
    'needle': (lambda: mix(sfx.chime((3136, 3951), gap=0.05), puff(0.4, 4000, 9000, 0.08) * 0.3), -19),
    'paper': (
        lambda: mix(puff(0.35, 2000, 8000, 0.07), np.concatenate([np.zeros(int(0.16 * SR)), puff(0.3, 2500, 9000, 0.06) * 0.8])),
        -21,
    ),
    'pigeon': (
        lambda: mix(
            *[
                np.concatenate(
                    [
                        np.zeros(int(t * SR)),
                        sweep(420, 360, 0.34, 0.16) * (1 + 0.5 * np.sin(np.arange(int(0.34 * SR)) * 2 * np.pi * 26 / SR)),
                    ]
                )
                for t in (0, 0.4)
            ]
        ),
        -23,
    ),
    'pluck': (lambda: mix(sweep(500, 1150, 0.16, 0.07), puff(0.16, 1500, 6000, 0.03) * 0.3), -20),
    'rustle': (
        lambda: mix(
            *[np.concatenate([np.zeros(int(t * SR)), puff(0.3, 1500, 7000, 0.08) * g]) for t, g in ((0, 0.7), (0.17, 1), (0.36, 0.5))]
        ),
        -20,
    ),
    'scatter': (
        lambda: mix(
            *[
                np.concatenate([np.zeros(int(t * SR)), puff(0.05, 3000, 9000, 0.012) * g])
                for t, g in zip(np.sort(rng.uniform(0, 0.8, 34)), rng.uniform(0.3, 1, 34))
            ]
        ),
        -21,
    ),
    'squish': (lambda: mix(sweep(260, 110, 0.3, 0.09), puff(0.3, 300, 1500, 0.06) * 0.7), -19),
    'throw': (lambda: puff(0.42, 500, 3200, 0.13, attack=0.12), -20),
    'tick_swell': (
        lambda: mix(
            *[
                np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=2.8) * g])
                for t, g in zip(np.linspace(0, 1.3, 40) ** 0.8, np.linspace(0.15, 1, 40))
            ]
        ),
        -18,
    ),
    'tick_zip': (
        lambda: mix(
            sweep(900, 2600, 0.5, 0.2) * 0.4,
            *[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=3.2) * 0.8]) for t in (0, 0.07, 0.14, 0.21, 0.28, 0.35, 0.42)],
        ),
        -19,
    ),
}


ONE_AT_A_TIME = threading.Lock()


def seeded(name, make):
    """A sound made in code, the same every time it is made: tools/sfx.py's one random stream started from its own name."""
    with ONE_AT_A_TIME:
        sfx.rng = np.random.default_rng(zlib.crc32(name.encode()))
        return np.asarray(make())


def code(n):
    make, lufs = CODE[n]
    x = seeded(n, make)
    (sfx.save_short if len(x) < 1.2 * SR else sfx.save)(sfx.norm(x), f'audio/sfx/{n}.mp3', lufs=lufs)
    return n


def air(secs, lo, hi, hum_f, hum_amt, seed):
    """The held breath of a place: soft air that swells by itself and never comes round the same, and a barely there tone."""
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    sp = np.fft.rfft(r.standard_normal(n))
    sp[(f < lo) | (f > hi)] = 0
    sp /= np.maximum(1, f / lo) ** 0.8
    x = np.fft.irfft(sp, n)
    x /= np.abs(x).max()
    t = np.arange(n) / SR
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * t * 3 / secs + r.uniform(0, 6)) * np.sin(2 * np.pi * t * 7 / secs)
    k = round(hum_f * secs) / secs
    return x + hum_amt * np.sin(2 * np.pi * k * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t * 5 / secs))


BEDS = {
    'village': (150, 2600, 196, 0.035),
    'tower': (70, 700, 98, 0.07),
    'loft': (110, 1500, 147, 0.05),
    'church': (130, 2100, 165, 0.03),
    'wood': (120, 1700, 123.5, 0.05),
    'bridge': (180, 3200, 220, 0.06),
    'fen': (80, 1100, 82.4, 0.10),
}


def hearth(secs=46):
    """The one living bed: a burn made of noise in the recorded take's own colour (its average spectrum, so it never comes
    round), fluttering as a fire does, and crackles laid over it one by one, no two alike."""
    x, sr = audio._load_stereo('audio/source/sfx/hearth.mp3')
    w = 4096
    win = np.hanning(w)
    m = x.mean(1)
    spec = np.median([np.abs(np.fft.rfft(m[i : i + w] * win)) for i in range(0, len(m) - w, w // 2)], axis=0)
    n = int((secs + 2) * sr)
    g = np.random.default_rng(3)
    shape = np.interp(np.fft.rfftfreq(n, 1 / sr), np.fft.rfftfreq(w, 1 / sr), spec)
    burn = np.stack([np.fft.irfft(np.fft.rfft(g.standard_normal(n)) * shape, n) for _ in range(2)], 1)
    burn = burn * 0.6 + burn.mean(1, keepdims=True) * 0.55  # wide, not two fires
    flutter = np.interp(np.arange(n) / sr, np.arange(0, secs + 3, 0.23), g.uniform(0.72, 1.15, len(np.arange(0, secs + 3, 0.23))))
    burn *= flutter[:, None]
    r = np.random.default_rng(11)
    level = np.sqrt((burn**2).mean())
    # the take's own crackles, found where its top end jumps, each played back a little slower or faster, never twice alike
    hiss = m - np.convolve(m, np.ones(24) / 24, 'same')
    env = np.convolve(np.abs(hiss), np.ones(int(0.004 * sr)) / int(0.004 * sr), 'same')
    peaks, k = [], 0
    for i in np.argsort(env)[::-1]:
        if len(peaks) == 40:
            break
        if 0.05 * sr < i < len(m) - 0.3 * sr and all(abs(i - q) > 0.12 * sr for q in peaks):
            peaks.append(int(i))
    at = 0.4
    while at < len(burn) / sr - 0.5:
        q = peaks[int(r.integers(len(peaks)))]
        pop = hiss[q - int(0.004 * sr) : q + int(r.uniform(0.03, 0.11) * sr)]
        pop = pop * np.exp(-np.arange(len(pop)) / (r.uniform(0.012, 0.04) * sr))
        speed = r.uniform(0.7, 1.35)
        pop = np.interp(np.arange(0, len(pop) - 1, speed), np.arange(len(pop)), pop)
        pop = pop / (np.abs(pop).max() + 1e-9) * level * 10 ** r.uniform(0.05, 0.75)
        i, side = int(at * sr), r.uniform(0.3, 0.7)
        burn[i : i + len(pop)] += np.stack([pop * (1 - side), pop * side], 1) * 2
        at += r.exponential(0.09) if r.random() < 0.55 else r.exponential(0.7) + 0.1  # in little runs, then a rest
    y = audio.make_loop(burn, sr, len(burn) - 2 * sr, 2.0)
    audio.master_array(y, sr, 'audio/beds/parlour.mp3', -28.0, channels=2)
    return f'hearth: {len(y) / sr:.0f} s, self-correlation {audio.self_correlation(y, sr)[0]:.2f}'


def step(a):
    kind, i = a
    surf = {'grass': 'leaf', 'leaf': 'leaf', 'earth': 'sand', 'gravel': 'gravel', 'boards': 'wood'}[kind]
    x = seeded(f'{kind}_{i}', lambda: sfx.footstep(surf, variant=i + (20 if kind == 'leaf' else 0)))
    if kind == 'grass':
        x = sfx.band(np.asarray(x), 60, 3200)
    sfx.save_short(sfx.norm(x), f'audio/steps/{kind}_{i}.mp3', lufs=-24)


MUSIC = {'village': (96, 60), 'wood': (92, 60), 'fen': (100, 66), 'curse': (120, 44)}
OUT = {'village': 'audio/source/music/village_loop.mp3'}  # only ever heard thinned, slowed or with the Tick in it


def piece(n):
    bpm, beats = MUSIC[n]
    s, l = audio.seamless_loop(
        f'audio/source/music/{n}.mp3', OUT.get(n, f'audio/music/{n}.mp3'), bpm, beats, crossfade=1.5, lufs_target=-22.0, bitrate='112k'
    )
    return f"{n}: {s:.1f} s loop, {l:.1f} LUFS, {audio.small_speaker(OUT.get(n, f'audio/music/{n}.mp3')):.1f} through a small speaker"


def wound_down():
    """The fair's band slowing to a stop as the Tick is taken: the fair's own take played at a speed that falls to nothing."""
    x, sr = audio._load_stereo('audio/source/music/fair.mp3')
    secs = 5.2
    n = int(secs * sr)
    t = np.arange(n) / n
    speed = np.where(t < 0.42, 1.0, np.maximum(0.0, 1 - np.clip((t - 0.42) / 0.58, 0, 1) ** 1.5))
    at = np.cumsum(speed) + 6 * sr
    i = np.clip(at.astype(int), 0, len(x) - 2)
    fr = (at - i)[:, None]
    y = (x[i] * (1 - fr) + x[i + 1] * fr) * np.minimum(1, np.maximum(0, (speed - 0.02) * 6))[:, None]
    y[: int(0.02 * sr)] *= np.linspace(0, 1, int(0.02 * sr))[:, None]
    audio.master_array(y, sr, 'audio/music/winding_down.mp3', -22.5, channels=2)


def strings_only(x, sr):
    """A take without its drum and its plucks' snap: what is steady along time kept, what is sudden taken out (median masks)."""
    from scipy.ndimage import median_filter
    from scipy.signal import istft, stft

    out = []
    for ch in x.T:
        _, _, z = stft(ch, sr, nperseg=4096, noverlap=3072)
        m = np.abs(z)
        held, struck = median_filter(m, (1, 25)), median_filter(m, (25, 1))
        _, y = istft(z * held**2 / (held**2 + 2.5 * struck**2 + 1e-12), sr, nperseg=4096, noverlap=3072)
        out.append(y[: len(ch)])
    return np.stack(out, 1)


def slower(x, k):
    """Played slower and so lower: k 0.89 is two semitones down."""
    at = np.arange(int(len(x) / k)) * k
    i = np.clip(at.astype(int), 0, len(x) - 2)
    f = (at - i)[:, None]
    return x[i] * (1 - f) + x[i + 1] * f


def hall(x, sr, secs=1.6, wet=0.3, seed=5):
    """A stone room round it."""
    from scipy.signal import fftconvolve

    r = np.random.default_rng(seed)
    n = int(secs * sr)
    ir = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / sr / (secs / 5))[:, None]
    ir /= np.sqrt((ir**2).sum(0))
    tail = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], 1)
    return x * (1 - wet) + tail * wet


def village_take():
    x, sr = audio._load_stereo(OUT['village'])  # already cut to its loop: 60 beats at 96
    return x, sr


def save_loop(y, sr, name, lufs):
    """Written as a loop: the last second laid under the first, so it comes round without a step."""
    y = audio.make_loop(y, sr, len(y) - 2 * sr, 2.0)
    audio.master_array(y, sr, f'audio/music/{name}.mp3', lufs, channels=2, bitrate='112k')
    return f"{name}: {len(y) / sr:.1f} s, {audio.small_speaker(f'audio/music/{name}.mp3'):.1f} through a small speaker"


def stopped_fair():
    """The village tune with its drum and its snap gone: what is left hanging in the air when the beat is taken out."""
    x, sr = village_take()
    return save_loop(hall(strings_only(x, sr), sr, 2.2, 0.35), sr, 'village_stopped', -24)


def churchyard():
    """The same tune a tone down and slower, in a stone room: a hymn nobody has got round to finishing."""
    x, sr = village_take()
    return save_loop(hall(strings_only(slower(x, 0.89), sr), sr, 2.6, 0.4), sr, 'churchyard', -24)


def homeward():
    """The whole village tune with the Tick back in it: a clock's beat laid on every beat of the bar."""
    x, sr = village_take()
    y = x * 0.8
    top = np.abs(x).max()
    for i in range(int(len(x) / sr * 96 / 60)):
        t = tock(1.5 if i % 2 == 0 else 1.18)
        t = np.interp(np.arange(int(len(t) * sr / SR)) * SR / sr, np.arange(len(t)), t)[: int(0.22 * sr)]
        t = t / (np.abs(t).max() + 1e-9) * np.linspace(1, 0, len(t)) ** 1.5 * top * (0.34 if i % 2 == 0 else 0.26)
        a = int(i * 60 / 96 * sr)
        n = min(len(t), len(y) - a)
        y[a : a + n] += t[:n, None]
    audio.master_array(y, sr, 'audio/music/homeward.mp3', -22.5, channels=2, bitrate='112k')
    return f"homeward: {len(y) / sr:.1f} s"


STROKES = (2.3, 4.7, 7.3, 9.5, 11.7, 13.9, 16.5)  # parts/opening.py cuts its shots on these


def seven_film():
    """The great bell seven times over, each stroke across the last one's tail, and the band in after the mayor has had his say."""
    band, sr = audio._load_stereo('audio/source/music/seven.mp3')
    bell, bsr = audio._load_stereo('audio/source/sfx/strike_seven.mp3')
    start = int(np.argmax(np.abs(bell).max(1) > 0.2 * np.abs(bell).max()))
    bell = bell[max(0, start - int(0.01 * bsr)) :]
    n = int((STROKES[2] + 0.15) * sr) + len(band)
    y = np.zeros((n, 2))
    a = n - len(band)
    y[a:] += band / np.abs(band).max() * 0.62
    for t in STROKES:
        a = int(t * sr)
        m = min(len(bell), n - a)
        y[a : a + m] += bell[:m] / np.abs(bell).max() * 0.6
    audio.master_array(y, sr, 'audio/music/seven_film.mp3', -21.5, channels=2)
    return f"seven_film: {n / sr:.1f} s"


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        if on('sfx'):
            print('recorded:', ', '.join(ex.map(one, [s for s in SPEC.values() if s['name'] not in ('hearth', 'strike_seven', *CODE)])))
            print('code:', ', '.join(ex.map(code, CODE)))
            audio.master(
                'audio/source/mayor_clusion.mp3', 'audio/sfx/mayor_clusion.mp3', -21
            )  # his last word, called across a square with the bell going
            sfx.save(sfx.chime((1174.7, 1568.0)), 'audio/item_pickup.mp3', lufs=-19)
            sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), 'audio/combine.mp3', lufs=-19)
            sfx.save(sfx.chime((784.0, 987.8, 1174.7, 1568.0), gap=0.08), 'audio/score.mp3', lufs=-20)
            sfx.save(sfx.chime((1568.0, 1975.5, 2349.3, 3136.0), gap=0.11), 'audio/secret.mp3', lufs=-19)
            sfx.save(sfx.chime((784.0, 987.8, 1174.7, 1568.0, 1975.5), gap=0.12), 'audio/win.mp3', lufs=-20)
            sfx.save(sfx.death_sting(), 'audio/death.mp3', lufs=-18)
        if on('steps'):
            list(ex.map(step, [(k, i) for k in ('grass', 'leaf', 'earth', 'gravel', 'boards') for i in range(1, 7)]))
        if on('beds'):
            for i, (k, a) in enumerate(BEDS.items()):
                sfx.save(air(44, *a, i), f'audio/beds/{k}.mp3', lufs=-28.5, loop=True)
            print(hearth())
        if on('music'):
            print('\n'.join(ex.map(piece, MUSIC)))
            wound_down()
            print('\n'.join(f() for f in (stopped_fair, churchyard, homeward, seven_film)))
            audio.master('audio/source/music/fair.mp3', 'audio/music/fair.mp3', -22.5, channels=2)
