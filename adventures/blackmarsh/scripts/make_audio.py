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
song file (-21 to -26; heard at setting.music_volume 0.35, about -30 to -35), the win jingle -16 (an effect).

The music, one song file per cue (every audio/songs/*.json → audio/<name>.mp3):
    music_cell      the cell by day (the theme: Am Am F E | Am Dm E Am on harmonica), 48 s loop
    music_night     the cell at night, the theme at half speed, 48 s loop
    music_yard      the yard, C major, a little hope: the tune, the harmonica answering it, an F G Em Am bridge, 63 s loop
    music_showers   the showers: sparse pad and a bell echoing off the tiles, 70 bpm, 62 s loop
    music_chow      the chow hall: walking bass, clattery hi-hat, the theme on harmonica in the middle, 104 bpm, 60 s loop
    music_escape    the pipe chase: the theme fast, a counter-riff, a brass B section, 132 bpm, 58 s loop
    music_dawn      the marsh at first light (the ending): the theme slowed and resolved to A major, 44 s, played once
                    to a held chord (loop false; the player still loops a view's music, so it starts again from its
                    quiet opening if the card stays up)
    win_jingle      the win sound (setting.sounds.win): the six-second fanfare alone, over the dawn cue (no applause)
"""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx, chiptune, json
import numpy as np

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

def beds():
    # lights out: faint room tone, and a man coughing a few cells down the tier, twice per loop
    # (round 17: every bed's events fall at seeded random times, with pitch and gain varied, none far above the bed)
    rng = np.random.default_rng(16)
    def scattered(n, start, lo, hi):
        t, out = start, []
        for _ in range(n):
            out.append(t)
            t += rng.uniform(lo, hi)
        return [x for x in out if x < L - 1.5]
    sfx.save(sfx.bed(L, [sfx.hum(L, 60, 0) * 0.15, sfx.noise(L, None, 300, 'brown') * 0.05,
                         *[sfx.at(sfx.load(COUGH, pitch=rng.uniform(0.85, 1.05)), t, L, gain=rng.uniform(0.25, 0.45), far=True)
                           for t in scattered(4, 5.5, 7, 15)]]),
             'audio/ambient_cell_night.mp3', lufs=-30, loop=True)
    # cell by day: the fluorescent tube's hum, a drip, distant doors slamming down the block
    # the drips 3 to 12 s apart (round 16: a fixed grid reads as a machine)
    # the cell block's recorded room tone under it (round 24: the hum alone read as a synth)
    sfx.save(sfx.bed(L, [looped(take('bed_cellblock'), L) * 2.0, sfx.hum(L, 120) * 0.5, *[sfx.at(sfx.drip(rng.uniform(0.92, 1.12)), t, L, gain=rng.uniform(0.15, 0.3)) for t in scattered(8, 2.2, 3, 12)],
                         sfx.at(sfx.slam(), 14, L, gain=0.45, far=True), sfx.at(sfx.slam(), 36.5, L, gain=0.3, far=True)]),
             'audio/ambient_cell.mp3', lufs=-30, loop=True)
    # the yard: wind, and the chain-link rattling in a gust (the fence take from its swell), three times per loop
    rattle = sfx.load(FENCE, 0.4, 3.4)
    sfx.save(sfx.bed(L, [sfx.wind(L), sfx.at(rattle, 11.5, L, gain=0.9), sfx.at(sfx.load(FENCE, 0.4, 3.4, pitch=0.92), 26.8, L, gain=0.6),
                         sfx.at(sfx.load(FENCE, 0.5, 2.0, pitch=1.06), 35.3, L, gain=0.35)]),   # off the loop's seam, three gusts unevenly spaced
             'audio/ambient_yard.mp3', lufs=-30, loop=True)
    # the showers: the extractor fan, a shower dripping, water somewhere in the pipes
    sfx.save(sfx.bed(L, [sfx.fan(L), sfx.running_water(L) * 0.4, *[sfx.at(sfx.drip(rng.uniform(1.05, 1.35)), t, L, gain=rng.uniform(0.22, 0.4)) for t in scattered(14, 1.2, 1.5, 5.5)]]),
             'audio/ambient_showers.mp3', lufs=-30, loop=True)
    # the pipe chase: steam hissing, a boiler throbbing deep in the walls, the brick dripping
    sfx.save(sfx.bed(L, [sfx.hiss(L), sfx.throb(L), *[sfx.at(sfx.drip(rng.uniform(0.7, 0.9)), t, L, gain=rng.uniform(0.3, 0.45), far=True) for t in scattered(6, 3.1, 4, 9)],
                         # Preacher flushing up the crawlspace for cover, faint, the gaps growing (he's tiring), then a long quiet
                         *[sfx.at(sfx.distant(sfx.flush()), t, L, gain=g, far=True) for t, g in ((2.0, 0.5), (11.5, 0.42), (25.0, 0.33))]]),
             'audio/ambient_chase.mp3', lufs=-30, loop=True)
    # the chow hall: a recorded hall of men murmuring over trays (round 24), the tubes' hum under it
    sfx.save(sfx.bed(L, [looped(take('bed_chow'), L) * 2.0, sfx.hum(L, 120) * 0.3]),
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
            sfx.save_short(x, f'audio/steps/{name}_{i}.mp3', lufs=-24)

def foley():
    """Combining items (tape and twist) and the cell door's lock between rooms."""
    sfx.save(sfx.twist(), 'audio/combine.mp3', lufs=-18)
    sfx.save(take('door_clunk'), 'audio/door_clunk.mp3', lufs=-22)   # the cell door's bolt (an ElevenLabs take, round 24)

def music():
    """Every song file in audio/songs/ to audio/<name>.mp3, mastered to the song's own `loudness` (chiptune.write
    measures, applies the gain and limits peaks, so it lands exactly)."""
    for path in sorted(glob.glob('audio/songs/*.json')):
        name = os.path.basename(path)[:-5]
        chiptune.write(json.load(open(path)), f'audio/{name}.mp3')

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
    sfx.save(sfx.band(eng, 30, 1500) + air, 'audio/intro_bus.mp3', lufs=-21)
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
