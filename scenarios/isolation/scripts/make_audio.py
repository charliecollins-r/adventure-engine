#!/usr/bin/env python3
"""Isolation's sound: room beds, effects and music, built from code plus a few CC0 recordings in audio/source/.

Run from the scenario folder: python3 scripts/make_audio.py   (Python 3 with NumPy, and ffmpeg)

Recipes come from the repo's tools/sfx.py (effects and beds) and tools/chiptune.py (music written as song files in
audio/songs/). Real recordings replace any stand-in file by file, at the same path. The originals in audio/source/
are never written to; credits are in audio/CREDITS.md and metadata.credits.

Loudness: room beds -30 LUFS (quiet under everything), effects -18, the death and win stings -16, music as set in each
song file (-22 to -26, the ending -16).
"""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx, chiptune, json

COUGH = 'audio/source/cough_owlstorm_151217.wav'                                   # OwlStorm, CC0
FENCE = 'audio/source/fence_rattle_fartmuffin_571421.mp3'                           # FartMuffin, CC0
L = 45                                                                              # bed loop length, seconds

def beds():
    # lights out: faint room tone, and a man coughing a few cells down the tier, twice per loop
    cough = sfx.load(COUGH)
    sfx.save(sfx.bed(L, [sfx.hum(L, 60, 0) * 0.15, sfx.noise(L, None, 300, 'brown') * 0.05,
                         sfx.at(cough, 9.0, L, far=True),
                         sfx.at(sfx.load(COUGH, pitch=0.89), 31.5, L, gain=0.7, far=True)]),
             'audio/ambient_cell_night.mp3', lufs=-30, loop=True)
    # cell by day: the fluorescent tube's hum, a drip, distant doors slamming down the block
    sfx.save(sfx.bed(L, [sfx.hum(L, 120), *[sfx.at(sfx.drip(1 + 0.05 * (i % 3)), 3.5 + 7.3 * i, L, gain=0.25) for i in range(6)],
                         sfx.at(sfx.slam(), 14, L, gain=0.45, far=True), sfx.at(sfx.slam(), 36.5, L, gain=0.3, far=True)]),
             'audio/ambient_cell.mp3', lufs=-30, loop=True)
    # the yard: wind, and the chain-link rattling in a gust (the first part of FartMuffin's recording), twice per loop
    rattle = sfx.load(FENCE, 0.1, 3.2)
    sfx.save(sfx.bed(L, [sfx.wind(L), sfx.at(rattle, 6, L, gain=0.9), sfx.at(sfx.load(FENCE, 0.1, 3.2, pitch=0.92), 27, L, gain=0.6)]),
             'audio/ambient_yard.mp3', lufs=-30, loop=True)
    # the showers: the extractor fan, a shower dripping, water somewhere in the pipes
    sfx.save(sfx.bed(L, [sfx.fan(L), sfx.running_water(L) * 0.4, *[sfx.at(sfx.drip(1.2 + 0.1 * (i % 2)), 1.7 + 2.9 * i, L, gain=0.35) for i in range(15)]]),
             'audio/ambient_showers.mp3', lufs=-30, loop=True)
    # the pipe chase: steam hissing, a boiler throbbing deep in the walls, the brick dripping
    sfx.save(sfx.bed(L, [sfx.hiss(L), sfx.throb(L), *[sfx.at(sfx.drip(0.8), 4.1 + 6.6 * i, L, gain=0.4, far=True) for i in range(6)]]),
             'audio/ambient_chase.mp3', lufs=-30, loop=True)
    # the chow hall: the tubes' hum and trays and cutlery clattering
    sfx.save(sfx.bed(L, [sfx.hum(L, 120) * 0.6, *[sfx.at(sfx.clank(1.6 + 0.3 * ((i * 7) % 4)), 1.3 + 2.6 * i + (i % 3) * 0.4, L, gain=0.18 + 0.1 * (i % 2), far=True) for i in range(17)]]),
             'audio/ambient_chow.mp3', lufs=-30, loop=True)
    # the marsh at dawn (the ending): a soft wind over the reeds, water lapping, the drone passing high up now and then
    sfx.save(sfx.bed(L, [sfx.wind(L, 120, 900) * 0.7, sfx.running_water(L) * 0.25,
                         sfx.at(sfx.distant(sfx.buzz(5.0)), 8, L, gain=0.35), sfx.at(sfx.distant(sfx.buzz(4.0, f=150)), 30, L, gain=0.25)]),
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

EFFECTS = {   # file: (recipe, loudness)
    'kroll_round':  (kroll_round, -20),
    'slot_clank':   (lambda: sfx.clank(), -18),
    'door_slam':    (lambda: sfx.slam(), -17),
    'pipe_knock':   (lambda: sfx.knock(3), -18),
    'flush':        (lambda: sfx.flush(), -20),
    'cough_pipe':   (lambda: sfx.band(sfx.load(COUGH), 250, 3500), -18),   # Preacher coughing next door, up the pipe (heard about -24)
    'valve_roar':   (lambda: sfx.hiss(4.0, swells=2) + sfx.throb(4.0, f=55, rate=2.0) * 0.25, -18),   # the chase's boiler-return valve opened
    'saw_rasp':     (lambda: sfx.rasp(8), -19),
    'drone_buzz':   (lambda: sfx.buzz(4.5), -18),
    'camera_servo': (lambda: sfx.servo(), -22),
    'padlock_snap': (lambda: sfx.snap(), -17),
    'pickup':       (lambda: sfx.chime(), -18),
    'score':        (lambda: sfx.brass([523.3, 659.3, 784.0, 1046.5], 0.09, 0.5), -18),
    'death':        (lambda: sfx.brass([329.6, 311.1, 293.7, 277.2], 0.32, 1.1, vib=0.012), -16),
    # dialogue is only what people say (owner, Dec 2026): what the narration around a line used to tell, a sound tells
    'radio_sax':    (lambda: radio_sax(), -19),       # Shoes's transistor radio playing: a tinny saxophone phrase
    'cuffs':        (lambda: cuffs(), -19),           # cuffs on at the slot before the walk to the yard
    'lighter':      (lambda: lighter(), -20),         # Dunleavy lights his cigarette at the yard gate
    'paper_tear':   (lambda: paper_tear(), -20),      # Ruiz tears the marker out of his notebook
    'bunk_sit':     (lambda: bunk_sit(), -21),        # sitting down on the bunk: a body on a two-inch mattress, the shelf creaks
    'bunk_creak':   (lambda: bunk_creak(), -22),      # the bunk taking his weight as he lies back or sits up
    'bunk_rise':    (lambda: bunk_rise(), -22),       # pushing up off the bunk: the shelf lets go, the sandals find the floor
}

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

def creak(secs, rate0, rate1, seed=0, res=(780, 1450, 2350)):
    """A steel shelf on its bolts under a shifting weight: stick-slip friction, a train of little slips whose rate
    glides from rate0 to rate1 per second, each one ringing the steel's resonances briefly."""
    r = sfx.np.random.default_rng(seed); n = int(secs * sfx.SR); out = sfx.np.zeros(n)
    kern = sfx.tone(list(res), 0.03, [0.006, 0.004, 0.003], [1.0, 0.6, 0.35])
    pos = 0.0
    while True:
        u = pos / secs
        pos += 1 / (rate0 + (rate1 - rate0) * u) * r.uniform(0.8, 1.25)
        if pos >= secs: break
        k = int(pos * sfx.SR); amp = sfx.np.sin(sfx.np.pi * pos / secs) ** 0.7 * r.uniform(0.4, 1.0)
        seg = kern[:n - k] * amp; out[k:k + len(seg)] += seg
    return out

def bunk_sit():
    """Sitting down hard on a thin mattress over steel: a soft thump, the mattress breathing out, then the shelf
    creaking twice as the weight settles."""
    n = int(1.1 * sfx.SR); out = sfx.np.zeros(n)
    thump = sfx.band(sfx.noise(0.25, None, 260, 'brown'), 40, 260) * sfx.decay(0.25, 0.05)
    puff = sfx.noise(0.35, 250, 1800) * sfx.decay(0.35, 0.09) * 0.25
    out[:len(thump)] += thump; out[:len(puff)] += puff
    for at, secs, a, b, g in ((0.12, 0.32, 55, 120, 0.5), (0.55, 0.28, 90, 50, 0.3)):
        c = creak(secs, a, b, seed=int(at * 100)); k = int(at * sfx.SR); out[k:k + len(c)] += g * c
    return out

def bunk_creak():
    """The weight shifting on the bunk (lying back, or sitting up): one long slow creak, a short one after."""
    n = int(0.95 * sfx.SR); out = sfx.np.zeros(n)
    for at, secs, a, b, g, seed in ((0.0, 0.55, 40, 110, 0.8, 3), (0.6, 0.3, 120, 70, 0.4, 4)):
        c = creak(secs, a, b, seed=seed); k = int(at * sfx.SR); out[k:k + len(c)] += g * c
    rustle = sfx.noise(0.6, 400, 3000) * sfx.np.sin(sfx.np.pi * sfx.t(0.6) / 0.6) * 0.06   # the blanket under him
    out[:len(rustle)] += rustle
    return out

def bunk_rise():
    """Getting up off the bunk: a creak that rises as the weight comes off, the shelf's little ring, a sandal down."""
    n = int(0.9 * sfx.SR); out = sfx.np.zeros(n)
    c = creak(0.4, 60, 160, seed=9); out[:len(c)] += 0.7 * c
    ring = sfx.tone([620, 1310], 0.4, [0.08, 0.05], [0.25, 0.12]); k = int(0.38 * sfx.SR); out[k:k + len(ring)] += ring
    step = sfx.footstep('concrete', 2, weight=1.0); k = int(0.5 * sfx.SR); out[k:k + len(step)] += 0.5 * step[:n - k]
    return out

def effects():
    for name, (make, lufs) in EFFECTS.items():
        sfx.save(make(), f'audio/{name}.mp3', lufs=lufs)

STEPS = {'sandal': 'concrete', 'tile': 'tile', 'brick': 'brick'}   # file prefix: surface (Gus in rubber sandals)

def steps():
    """Four footsteps per floor, each slightly different, quiet under the room (-24 LUFS)."""
    os.makedirs('audio/steps', exist_ok=True)
    for name, surface in STEPS.items():
        for i in range(1, 5):
            path = f'audio/steps/{name}_{i}.mp3'
            sfx.save_short(sfx.footstep(surface, i, weight=1.25), path, lufs=-24)

def foley():
    """Combining items (tape and twist) and the cell door's lock between rooms."""
    sfx.save(sfx.twist(), 'audio/combine.mp3', lufs=-18)
    sfx.save(sfx.clunk(), 'audio/door_clunk.mp3', lufs=-22)

def music():
    for path in sorted(glob.glob('audio/songs/*.json')):
        name = os.path.basename(path)[:-5]
        chiptune.write(json.load(open(path)), f'audio/{name}.mp3')

if __name__ == '__main__':
    what = sys.argv[1:] or ['beds', 'effects', 'steps', 'foley', 'music']
    for step in what:
        globals()[step]()
        print('made', step)
