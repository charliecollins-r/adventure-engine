#!/usr/bin/env python3
"""Every sound but the voices: the recorded effects trimmed and mastered, the small ones and the hushed room beds made in
code, footsteps by floor, and the recorded score cut into loops. Spends nothing: the takes are in audio/source/ (fetched
once with tools/advkit/soundgen.py and musicgen.py from recorded_sfx.json and music.json).

    python3 scripts/make_audio.py [sfx] [steps] [beds] [music]      (none named: all)

Loudness follows tools/advkit/audio.py TARGETS. The world has stopped, so outdoors has no birds, wind or water: a bed is
only the air of the place. The parlour, where time never stopped, has the one living bed, its fire.
"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools')); os.chdir(SCN)
import numpy as np
import sfx
from advkit import audio
_run = subprocess.run
subprocess.run = lambda *a, **k: _run(*a, **({'stdin': subprocess.DEVNULL} if 'input' not in k and 'stdin' not in k else {}), **k)     # ffmpeg never waits on a terminal
SR = sfx.SR; WANT = set(sys.argv[1:]); on = lambda k: not WANT or k in WANT
for d in ('sfx', 'steps', 'beds', 'music'): os.makedirs(f'audio/{d}', exist_ok=True)
SPEC = {s['name']: s for s in json.load(open('scripts/recorded_sfx.json'))['sounds']}


def one(s):
    """A take: silence off both ends, edges eased, mastered."""
    with tempfile.TemporaryDirectory() as tmp:
        a, b, src = f'{tmp}/a.wav', f'{tmp}/b.wav', f"audio/source/sfx/{s['name']}.mp3"
        top = 20 * np.log10(np.abs(audio._load_stereo(src)[0]).max() + 1e-9)                    # the trim follows the take's own peak
        if top < -36: raise SystemExit(f"{s['name']}: the take is all but silent ({top:.0f} dB): make it in code")
        sr = f'silenceremove=start_periods=1:start_threshold={top - (52 if s['seconds'] >= 3 else 40):.0f}dB:start_silence=0.01'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f"audio/source/sfx/{s['name']}.mp3", '-af', f'{sr},areverse,{sr},areverse', '-ac', '1', a], check=True)
        n = audio.duration(a)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af', f'afade=t=in:d=0.004,afade=t=out:st={max(0, n - min(.3, n / 5)):.3f}:d={min(.3, n / 5):.3f}', b], check=True)
        got = audio.master(b, f"audio/sfx/{s['name']}.mp3", s['lufs'], short=n < 1.2)
    return f"{s['name']} {n:.2f}s {got:.1f}"


rng = np.random.default_rng(7)
def sweep(f0, f1, secs, tau, k=1.0): return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, int(secs * SR)) ** k) / SR) * sfx.decay(secs, tau)
def puff(secs, lo, hi, tau, attack=0.02):
    x = sfx.noise(secs, lo, hi) * sfx.decay(secs, tau); n = int(attack * SR); x[:n] *= np.linspace(0, 1, n); return sfx.norm(x)
def pad(x, n): return np.pad(x, (0, max(0, n - len(x))))[:n]
def mix(*xs): n = max(map(len, xs)); return sum(pad(x, n) for x in xs)
def note(f, secs, tau): t = np.arange(int(secs * SR)) / SR; x = (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t) + .06 * sfx.noise(secs, f, f * 3)[:len(t)]) * np.exp(-t / tau); n = int(.02 * SR); x[:n] *= np.linspace(0, 1, n); return x
def after(t, x): return np.concatenate([np.zeros(int(t * SR)), x])
def tock(pitch): x = sfx.load('audio/source/sfx/tick_tock.mp3', end=.75, pitch=pitch); return x * np.linspace(1, 0, len(x)) ** 1.5
CODE = {
    # three takes that came back as something else: the cuckoo as one clunk, the great clock as one beat, its stopping as a tap
    'cuckoo': (lambda: mix(*[after(t, note(f, .34, .13)) for t, f in ((0, 740), (.24, 587), (.72, 740), (.96, 587))], sfx.knock(1, pitch=1.6)[:int(.1 * SR)] * .2), -19),
    'tick_tock': (lambda: mix(*[after(i * .72, tock(p) * g) for i, (p, g) in enumerate(((1.12, .7), (.92, .8), (1.12, .95), (.92, 1)))]), -18),
    'clock_stop': (lambda: mix(*[after(t, tock(p)[:int(.4 * SR)] * g) for t, p, g in ((0, 1.2, 1), (.24, 1.0, .9), (.62, 1.1, .75))], after(.95, sweep(330, 120, .55, .3) * .35)), -19),
    'tooth_pop': (lambda: mix(sweep(260, 1500, .13, .05), np.concatenate([np.zeros(int(.07 * SR)), sfx.drip(.7)]) * .8, puff(.2, 300, 2500, .03) * .5), -17),       # its take came back silent
    'acorn': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=2.4) * g]) for t, g in ((0, 1), (.16, .6), (.27, .35))]), -21),
    'boot_drop': (lambda: mix(sweep(120, 60, .3, .06), puff(.3, 200, 1800, .04) * .6), -19), 'far_thud': (lambda: sfx.distant(mix(sweep(90, 40, .7, .16), puff(.7, 60, 600, .14) * .6)), -19),
    'fizz': (lambda: mix(puff(1.0, 3500, 9000, .35), sfx.chime((1568, 2093, 2637), gap=.06) * .35), -20), 'flick': (lambda: mix(puff(.28, 700, 5000, .05), sweep(300, 1400, .28, .09) * .5), -18),
    'flop': (lambda: mix(sweep(110, 45, .5, .1), puff(.5, 120, 1500, .07) * .7), -18), 'glaze': (lambda: mix(sfx.chime((2093, 1568, 1174), gap=.1), sfx.clank(pitch=2.6, secs=.7) * .3), -19),
    'key_in': (lambda: mix(sfx.clank(pitch=2.0, secs=.35), np.concatenate([np.zeros(int(.13 * SR)), sfx.clank(pitch=1.5, secs=.4) * .8])), -19), 'ladder': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=p) * .9]) for t, p in ((0, .9), (.42, 1.05), (.84, .95), (1.26, 1.1))]), -21),
    'needle': (lambda: mix(sfx.chime((3136, 3951), gap=.05), puff(.4, 4000, 9000, .08) * .3), -19), 'paper': (lambda: mix(puff(.35, 2000, 8000, .07), np.concatenate([np.zeros(int(.16 * SR)), puff(.3, 2500, 9000, .06) * .8])), -21),
    'pigeon': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), sweep(420, 360, .34, .16) * (1 + .5 * np.sin(np.arange(int(.34 * SR)) * 2 * np.pi * 26 / SR))]) for t in (0, .4)]), -23),
    'pluck': (lambda: mix(sweep(500, 1150, .16, .07), puff(.16, 1500, 6000, .03) * .3), -20), 'rustle': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), puff(.3, 1500, 7000, .08) * g]) for t, g in ((0, .7), (.17, 1), (.36, .5))]), -20),
    'scatter': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), puff(.05, 3000, 9000, .012) * g]) for t, g in zip(np.sort(rng.uniform(0, .8, 34)), rng.uniform(.3, 1, 34))]), -21),
    'squish': (lambda: mix(sweep(260, 110, .3, .09), puff(.3, 300, 1500, .06) * .7), -19), 'throw': (lambda: puff(.42, 500, 3200, .13, attack=.12), -20),
    'tick_swell': (lambda: mix(*[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=2.8) * g]) for t, g in zip(np.linspace(0, 1.3, 40) ** .8, np.linspace(.15, 1, 40))]), -18), 'tick_zip': (lambda: mix(sweep(900, 2600, .5, .2) * .4, *[np.concatenate([np.zeros(int(t * SR)), sfx.knock(1, pitch=3.2) * .8]) for t in (0, .07, .14, .21, .28, .35, .42)]), -19),
    'tree_creak': (lambda: sfx.rasp(strokes=1, rate=1.4), -23)}


def code(n): make, lufs = CODE[n]; x = np.asarray(make()); (sfx.save_short if len(x) < 1.2 * SR else sfx.save)(sfx.norm(x), f'audio/sfx/{n}.mp3', lufs=lufs); return n


def air(secs, lo, hi, hum_f, hum_amt, seed):
    """The held breath of a place: soft air that swells by itself and never comes round the same, and a barely there tone."""
    r = np.random.default_rng(seed); n = int(secs * SR); f = np.fft.rfftfreq(n, 1 / SR); sp = np.fft.rfft(r.standard_normal(n)); sp[(f < lo) | (f > hi)] = 0; sp /= np.maximum(1, f / lo) ** .8
    x = np.fft.irfft(sp, n); x /= np.abs(x).max(); t = np.arange(n) / SR; x *= .75 + .25 * np.sin(2 * np.pi * t * 3 / secs + r.uniform(0, 6)) * np.sin(2 * np.pi * t * 7 / secs)
    k = round(hum_f * secs) / secs; return x + hum_amt * np.sin(2 * np.pi * k * t) * (.6 + .4 * np.sin(2 * np.pi * t * 5 / secs))
BEDS = {'village': (150, 2600, 196, .035), 'tower': (70, 700, 98, .07), 'loft': (110, 1500, 147, .05), 'church': (130, 2100, 165, .03), 'wood': (120, 1700, 123.5, .05), 'bridge': (180, 3200, 220, .06), 'fen': (80, 1100, 82.4, .10)}


def step(a):
    kind, i = a; surf = {'grass': 'leaf', 'leaf': 'leaf', 'earth': 'sand', 'gravel': 'gravel', 'boards': 'wood'}[kind]; x = sfx.footstep(surf, variant=i + (20 if kind == 'leaf' else 0))
    if kind == 'grass': x = sfx.band(np.asarray(x), 60, 3200)
    sfx.save_short(sfx.norm(x), f'audio/steps/{kind}_{i}.mp3', lufs=-24)


MUSIC = {'village': (96, 60), 'wood': (92, 60), 'fen': (100, 66), 'curse': (120, 44)}
def piece(n):
    bpm, beats = MUSIC[n]; s, l = audio.seamless_loop(f'audio/source/music/{n}.mp3', f'audio/music/{n}.mp3', bpm, beats, crossfade=1.5, lufs_target=-22.0, bitrate='112k')
    return f"{n}: {s:.1f} s loop, {l:.1f} LUFS, {audio.small_speaker(f'audio/music/{n}.mp3'):.1f} through a small speaker"


def wound_down():
    """The fair's band slowing to a stop as the Tick is taken: the fair's own take played at a speed that falls to nothing."""
    x, sr = audio._load_stereo('audio/source/music/fair.mp3'); secs = 5.2; n = int(secs * sr); t = np.arange(n) / n
    speed = np.where(t < .42, 1.0, np.maximum(0.0, 1 - np.clip((t - .42) / .58, 0, 1) ** 1.5)); at = np.cumsum(speed) + 6 * sr; i = np.clip(at.astype(int), 0, len(x) - 2); fr = (at - i)[:, None]
    y = (x[i] * (1 - fr) + x[i + 1] * fr) * np.minimum(1, np.maximum(0, (speed - .02) * 6))[:, None]; y[:int(.02 * sr)] *= np.linspace(0, 1, int(.02 * sr))[:, None]
    audio.master_array(y, sr, 'audio/music/winding_down.mp3', -22.5, channels=2)


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        if on('sfx'):
            print('recorded:', ', '.join(ex.map(one, [s for s in SPEC.values() if s['name'] not in ('hearth', *CODE)]))); print('code:', ', '.join(ex.map(code, CODE)))
            sfx.save(sfx.chime((1174.7, 1568.0)), 'audio/item_pickup.mp3', lufs=-19); sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=.07), 'audio/combine.mp3', lufs=-19)
            sfx.save(sfx.chime((784.0, 987.8, 1174.7, 1568.0), gap=.08), 'audio/score.mp3', lufs=-20); sfx.save(sfx.chime((1568.0, 1975.5, 2349.3, 3136.0), gap=.11), 'audio/secret.mp3', lufs=-19); sfx.save(sfx.chime((784.0, 987.8, 1174.7, 1568.0, 1975.5), gap=.12), 'audio/win.mp3', lufs=-20); sfx.save(sfx.death_sting(), 'audio/death.mp3', lufs=-18)
        if on('steps'): list(ex.map(step, [(k, i) for k in ('grass', 'leaf', 'earth', 'gravel', 'boards') for i in range(1, 7)]))
        if on('beds'):
            for i, (k, a) in enumerate(BEDS.items()): sfx.save(air(44, *a, i), f'audio/beds/{k}.mp3', lufs=-28.5, loop=True)
            x, sr = audio._load_stereo('audio/source/sfx/hearth.mp3'); x = audio.steady(x, sr, 4); y = audio.joined([x, audio.regrained(x, sr, jitter=.4, seed=3), audio.regrained(x, sr, jitter=.4, seed=9)], sr, 1.0)
            y = audio.make_loop(y, sr, len(y) - 2 * sr, 2.0); audio.master_array(y, sr, 'audio/beds/parlour.mp3', -28.0, channels=2)
        if on('music'):
            print('\n'.join(ex.map(piece, MUSIC))); wound_down()
            for n, l in (('fair', -22.5), ('seven', -23.5)): audio.master(f'audio/source/music/{n}.mp3', f'audio/music/{n}.mp3', l, channels=2)
