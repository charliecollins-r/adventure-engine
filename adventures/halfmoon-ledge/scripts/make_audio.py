#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the sounds from code (tools/sfx.py recipes) and the recorded score cut into loops
(audio/music/source/ -> audio/music/, tools/advkit/audio.py). Run from anywhere:

    python3 adventures/halfmoon-ledge/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes about -18 LUFS,
footsteps -24, the storm bed -30 (under the music), music -23, and a wordless murmur at -16 (voices) in
audio/voice/standin/ for each of lines.py's voiced lines that has no recording yet. build_adventure.py
wires each file in as soon as it exists; real recordings replace them (the voices by exact text, voices.json).
Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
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
import sfx
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

SR = sfx.SR
def rumble(secs=3.5, seed=0):
    """Thunder far off: low brown noise that rolls in, cracks once and rolls away."""
    r = np.random.default_rng(seed)
    x = sfx.noise(secs, 30, 260, 'brown')
    tt = sfx.t(secs)
    env = np.clip(tt / 0.25, 0, 1) * np.exp(-tt / (secs * 0.35)) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.7 * tt + r.random()))
    return sfx.norm(x * env)

def crackle(secs, rate=5.0, seed=4):
    """A stove's fire: small dry clicks at random, never regular."""
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    out = np.zeros(n)
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2))):
        s = int(t0 * SR)
        if s >= n - 400:
            break
        click = sfx.band(r.standard_normal(300), 1500, 7000) * np.exp(-np.arange(300) / 40)
        out[s:s + 300] += click * (0.3 + 0.7 * r.random())
    return out

def pour(secs=1.8):
    """Kerosene from a tap into a can: a glugging stream that rises in pitch as the can fills."""
    tt = sfx.t(secs)
    stream = sfx.noise(secs, 300, 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt) ** 2)
    f = 180 + 220 * tt / secs
    glug = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(2 * np.pi * 5.5 * tt) > 0.6)
    env = np.clip(tt / 0.05, 0, 1) * np.clip((secs - tt) / 0.15, 0, 1)
    return sfx.norm((stream + 0.5 * glug) * env)

def iron_steps(n=9, gap=0.42):
    """Boots going up an iron spiral stair, each step a little farther away."""
    out = np.zeros(int((n * gap + 0.8) * SR))
    for i in range(n):
        step = sfx.clank(pitch=0.55 + 0.03 * (i % 3), secs=0.5) * 0.5
        s = int(i * gap * SR)
        g = 1.0 - 0.75 * i / n
        out[s:s + len(step)] += sfx.band(step, 120, 3000 - 200 * i) * g
    return sfx.norm(out)

def whoomph(secs=1.4):
    """A big lamp catching: a soft rush of air and a low swell of flame."""
    tt = sfx.t(secs)
    rush = sfx.noise(secs, 200, 2500) * np.clip(tt / 0.08, 0, 1) * np.exp(-tt / 0.45)
    body = np.sin(2 * np.pi * np.cumsum(70 + 30 * np.exp(-tt / 0.2)) / SR) * np.exp(-tt / 0.6)
    return sfx.norm(rush + 0.6 * body)

def boom(secs=2.6):
    """Forty gallons of kerosene going up at once."""
    tt = sfx.t(secs)
    blast = sfx.noise(secs, 40, 5000, 'brown') * np.exp(-tt / 0.5)
    roar = sfx.noise(secs, 300, 3000) * np.clip(tt / 0.1, 0, 1) * np.exp(-tt / 1.2) * 0.5
    return sfx.norm(blast + roar)

def hiss(secs=0.9):
    """The last of the steam off a matchbox on hot iron: a soft hiss that thins out and stops."""
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 2500, 9000) * np.clip(tt / 0.04, 0, 1) * np.exp(-tt / 0.3))

def thump(secs=0.6):
    """A heavy cat landing on floorboards."""
    tt = sfx.t(secs)
    body = np.sin(2 * np.pi * np.cumsum(90 + 60 * np.exp(-tt / 0.03)) / SR) * np.exp(-tt / 0.09)
    return sfx.norm(body + 0.3 * sfx.noise(secs, 300, 2500) * np.exp(-tt / 0.02))

def grumble(secs=0.9):
    """A big cat disturbed: a low, rough growl that rises a little and gives up."""
    tt = sfx.t(secs)
    f = 95 + 25 * np.sin(np.pi * tt / secs)
    voice = np.sin(2 * np.pi * np.cumsum(f) / SR)
    rough = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 24 * tt))
    env = np.sin(np.pi * np.clip(tt / secs, 0, 1)) ** 1.5
    return sfx.norm(sfx.band(voice * rough + 0.2 * sfx.noise(secs, 200, 1500), 80, 1800) * env)

def sash_slam(secs=0.9):
    """A window's lower sash banged down in its frame (the window warning, first-room panel round 2): a hard wooden
    knock, the panes rattling in their putty a moment after."""
    tt = sfx.t(secs)
    knock = np.sin(2 * np.pi * np.cumsum(150 + 90 * np.exp(-tt / 0.02)) / SR) * np.exp(-tt / 0.06)
    crack = sfx.noise(secs, 600, 4000) * np.exp(-tt / 0.015)
    r = np.random.default_rng(3)
    rattle = np.zeros_like(tt)
    for k in range(7):                                    # the glass ticking in the frame, dying away
        at = 0.05 + k * 0.045 + r.uniform(0, 0.012)
        on = tt >= at
        rattle[on] += (0.55 ** k) * np.sin(2 * np.pi * r.uniform(2600, 4200) * (tt[on] - at)) * np.exp(-(tt[on] - at) / 0.012)
    return sfx.norm(knock + 0.45 * crack + 0.35 * rattle)

# the effects, each where it happens
sfx.save(sash_slam(), os.path.join(A, 'sash_slam.mp3'), lufs=-19)
sfx.save(grumble(), os.path.join(A, 'cat_grumble.mp3'), lufs=-20)
sfx.save(pour(), os.path.join(A, 'pour.mp3'), lufs=-20)
sfx.save(sfx.clunk(0.6), os.path.join(A, 'padlock.mp3'), lufs=-20)
sfx.save(thump(), os.path.join(A, 'cat_thump.mp3'), lufs=-19)
sfx.save(iron_steps(), os.path.join(A, 'stair_climb.mp3'), lufs=-21)
sfx.save(whoomph(), os.path.join(A, 'lamp_lit.mp3'), lufs=-20)
sfx.save(boom(), os.path.join(A, 'boom.mp3'), lufs=-17)
sfx.save(hiss(), os.path.join(A, 'hiss.mp3'), lufs=-22)

# the clockwork that turns the lens (build_clockwork.py): its little door, the crank fished up on its chain, the winding
def ratchet(clicks=14, gap=0.17, seed=9):
    """A crank wound: a pawl clicking over a ratchet wheel, a little slower as the weight comes up."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * (clicks * gap + 0.4)))
    for i in range(clicks):
        click = sfx.band(r.standard_normal(500), 1800, 7500) * np.exp(-np.arange(500) / 55)
        tick = sfx.clank(pitch=1.6 + 0.04 * (i % 2), secs=0.12) * 0.35
        s = int(SR * i * gap * (1 + 0.012 * i))
        piece = click[:len(tick)] + tick if len(tick) <= len(click) else click
        out[s:s + len(piece)] += piece[:len(out) - s]
    tt = np.arange(len(out)) / SR      # under the clicks, the arbor grinding round in its bearings (so it reads as a winding)
    grind = sfx.band(r.standard_normal(len(out)), 400, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * tt / (2 * gap)) ** 2) * 0.3
    return sfx.norm(out + grind)

def chain_rattle(secs=2.0, seed=11):
    """A crank drawn up a tin tube on a line: a run of small iron knocks, close then closer."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * secs))
    for k in range(26):
        at = r.uniform(0.05, secs - 0.25)
        knock = sfx.clank(pitch=r.uniform(1.1, 1.8), secs=0.18) * (0.25 + 0.6 * at / secs)
        s = int(SR * at)
        out[s:s + len(knock)] += knock[:len(out) - s]
    return sfx.norm(sfx.band(out, 200, 6000))

def tin_door(secs=0.6):
    """The weight tube's little tin door on its hinge: a dry squeak and a light clap."""
    tt = sfx.t(secs)
    squeak = np.sin(2 * np.pi * (1400 + 500 * tt) * tt) * np.exp(-tt / 0.12) * 0.4
    clap = sfx.clank(pitch=1.3, secs=secs) * 0.6
    return sfx.norm(sfx.band(squeak + clap[:len(tt)], 300, 7000))

sfx.save(ratchet(), os.path.join(A, 'clock_wind.mp3'), lufs=-20)
sfx.save(chain_rattle(), os.path.join(A, 'chain.mp3'), lufs=-20)
sfx.save(tin_door(), os.path.join(A, 'tube_door.mp3'), lufs=-20)

# the opening cinematic (build_adventure.py INTRO): the schooner's fog horn, a hand-pumped reed, two long blasts far off
# in the fog; and the thunderclap the opening cuts to the room on (a crack, then the roll)
def foghorn(blasts=2, secs=1.5, gap=0.45, f=146.8):
    one = int(secs * SR)
    tt = np.arange(one) / SR
    env = np.clip(tt / 0.25, 0, 1) * np.clip((secs - tt) / 0.35, 0, 1) * (0.85 + 0.15 * np.sin(2 * np.pi * 2.3 * tt))
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * tt)) * (1 - 0.03 * tt / secs)) / SR
    reed = sum(np.sin(k * ph) / k ** 0.9 for k in range(1, 12))
    blast = sfx.band(reed, 90, 1400) * env
    out = np.zeros(int((blasts * (secs + gap) + 1.5) * SR))
    for i in range(blasts):
        s = int(i * (secs + gap) * SR)
        out[s:s + one] += blast * (1.0 if i == 0 else 0.92)
    return sfx.norm(sfx.distant(out))

def thunderclap(secs=3.6):
    tt = sfx.t(secs)
    crack = sfx.noise(secs, 400, 6000) * np.exp(-tt / 0.08) * 0.8
    return sfx.norm(crack + rumble(secs, seed=7))

sfx.save(foghorn(), os.path.join(A, 'intro_foghorn.mp3'), lufs=-20)

# the payoff (setting.cutscenes.lamp_lit): the schooner's bell as she goes about (the card: "I heard her bell"), a
# ship's bell rung in pairs, far off across the water
def ship_bell(pairs=2):
    strike = sfx.tone([523.0, 1243.0, 1660.0, 2350.0], 2.2, [0.9, 0.5, 0.35, 0.2], [1.0, 0.45, 0.3, 0.15])
    out = np.zeros(int((pairs * 1.1 + 2.4) * SR))
    for i in range(pairs):
        for j, g in ((0, 1.0), (0.32, 0.85)):
            s = int((i * 1.1 + j) * SR)
            out[s:s + len(strike)] += strike * g
    return sfx.norm(sfx.distant(out))
sfx.save(ship_bell(), os.path.join(A, 'ship_bell.mp3'), lufs=-23)
sfx.save(thunderclap(), os.path.join(A, 'intro_thunder.mp3'), lufs=-23)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win, a death
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([293.7, 370.0, 440.0, 587.3, 740.0], step=0.16, hold=1.2), os.path.join(A, 'win.mp3'), lufs=-18)
sfx.save(sfx.death_sting([440.0, 392.0, 349.2, 293.7]), os.path.join(A, 'death.mp3'), lufs=-18)

# footsteps on the floorboards (character.footsteps): six so no two in a row sound the same
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)
# and on iron up top (round 11: the gallery and the lamp room walked on the wooden set): the gallery's open grating
# rings and rattles, the lamp room's deck plate is duller (walk_area.footsteps in each of those views)
for surface, name in (('grating', 'iron_grating'), ('plate', 'iron_plate')):
    for i in range(1, 7):
        sfx.save_short(sfx.footstep(surface, variant=i, weight=1.15), os.path.join(A, 'steps', f'{name}_step_{i}.mp3'),
                       lufs=-24)

# the room bed (a 48 s loop): rain on the window, the wind round the tower, the sea on the ledge, the stove. No thunder:
# the lightning in the window (view.particles) comes at random, and a rumble in a loop can't follow it
L = 48
tt = sfx.t(L)
rain = sfx.noise(L, 1500, 7000) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.37 * tt)) * 0.35
sea = sfx.noise(L, 40, 420, 'brown') * (0.45 + 0.55 * np.sin(2 * np.pi * tt / 8.0) ** 2) * 0.9
bed = sfx.bed(L, [rain, sfx.wind(L, 120, 900) * 0.8, sea, crackle(L) * 0.25])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

# the other three rooms' beds, each its own loop (owner, Dec 17 2026: every room its own bed)
# the watch room, halfway up: the rain louder on the big window, the wind higher, the stove only a murmur up the well
def wind_whistle(secs, f=620, seed=3):
    r = np.random.default_rng(seed)
    tt = sfx.t(secs)
    glide = f * (1 + 0.18 * np.sin(2 * np.pi * tt / 6.5 + r.random() * 6) + 0.07 * np.sin(2 * np.pi * tt / 2.3))
    ph = 2 * np.pi * np.cumsum(glide) / SR
    swell = np.clip(np.sin(2 * np.pi * tt / 11.0 + 1.0), 0, 1) ** 2
    return sfx.band(np.sin(ph) + 0.4 * sfx.noise(secs, 400, 1400), 300, 1600) * swell
rain_w = sfx.noise(L, 1800, 8000) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.29 * tt)) * 0.45
bed_w = sfx.bed(L, [rain_w, sfx.wind(L, 160, 1100) * 0.9, sea * 0.7, crackle(L) * 0.08, wind_whistle(L) * 0.12])
sfx.save(bed_w, os.path.join(A, 'ambient_watch.mp3'), lufs=-30, loop=True)
# the lamp room at the top: all glass, the rain drumming on it, the gale round the gallery, the sea far below
rain_l = sfx.noise(L, 1200, 9000) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.41 * tt)) * 0.55
bed_l = sfx.bed(L, [rain_l, sfx.wind(L, 140, 1400) * 1.0, sea * 0.5, wind_whistle(L, 780, 5) * 0.2])
sfx.save(bed_l, os.path.join(A, 'ambient_lamp.mp3'), lufs=-29, loop=True)
# the gallery outside: the full gale and the surf breaking on the ledge, rain driven sideways
surf = sfx.noise(L, 60, 2400, 'brown') * (0.25 + 0.75 * np.clip(np.sin(2 * np.pi * tt / 6.0), 0, 1) ** 3) * 1.2
bed_g = sfx.bed(L, [sfx.noise(L, 900, 9000) * 0.5, sfx.wind(L, 90, 1800) * 1.3, surf, wind_whistle(L, 520, 9) * 0.3])
sfx.save(bed_g, os.path.join(A, 'ambient_gallery.mp3'), lufs=-27, loop=True)

# the wick trimmed: two quick snips of a small pair of scissors
def snip():
    one = sfx.noise(0.06, 2500, 9000) * sfx.decay(0.06, 0.012) + 0.4 * sfx.tone([3100.0], 0.06, [0.01])
    out = np.zeros(int(0.45 * SR))
    for s0 in (0.0, 0.2):
        out[int(s0 * SR):int(s0 * SR) + len(one)] += one
    return sfx.norm(out)
sfx.save_short(snip(), os.path.join(A, 'snip.mp3'), lufs=-20)

# the gallery door: the gale catching it, the latch, a gust in through the gap
door = sfx.slam(1.8)
gust = sfx.wind(1.8, 200, 2400) * np.clip(sfx.t(1.8) / 0.3, 0, 1) * np.exp(-sfx.t(1.8) / 0.9) * 0.6
sfx.save(sfx.norm(door + gust), os.path.join(A, 'gallery_door.mp3'), lufs=-20)

def murmur(text, seed=0):
    """A stand-in voice: a hummed, wordless murmur with syllables, about as long as the line takes to say, so the
    sequence that waits for it is paced like the real take. Never mistaken for words."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * sfx.SR)
    t = np.arange(n) / sfx.SR
    f0 = 118 * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / sfx.SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    env = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))                 # each syllable its own vowel colour
    out = (sfx.band(src, 220, 900) * (1 - 0.6 * mix) + sfx.band(src, 900, 2600) * (0.3 + 0.6 * mix)) * env
    return sfx.norm(out)

for i, (clip, text) in enumerate(STANDIN.items()):
    standin = os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3')
    if os.path.exists(os.path.join(A, 'voice', f'{clip}.mp3')):     # recorded: the murmur is no longer needed
        if os.path.exists(standin):
            os.remove(standin)
        continue
    sfx.save(murmur(text, i), standin, lufs=-16)

# music (Dec 20 2026): the recorded score. Two takes made for this game with ElevenLabs Music from a direction the
# owner chose on a casting page ("a keeper sea-song, to keep it low key"), raws untouched in audio/music/source/:
# keeper_song.mp3 (concertina, plucked upright bass, a quiet fiddle, a cello drone; D minor in three) and gale.mp3
# (the same small band, urgent). Each is cut on its own phrase line into a seamless loop and mastered to one level
# (advkit.audio: loop_point finds the cut where the take sounds most like its own start, make_loop blends the start
# with what followed the cut, seam_steps reads the wrap back). The tempos are measured, not the prompt's 76: the
# song's two-bar figure repeats every 4.5 s (80 BPM in three, 16 bars in the take; bars 14-15 are bars 0-1 again, so
# the loop is 14 bars), the gale's pulse is 0.8 s (75 BPM, 15 bars with an ending; the loop is its first 12).
#   audio/music/keeper_song.mp3  the theme: the opening, the keeper's room, the watch room, the lamp room
#   audio/music/gale.mp3         outside on the gallery, and everywhere once she is in the broken water (schooner_4)
#   audio/music/lamp_lit.mp3     the finale: the same song's loop turned to start at bar 8, a low held bar and then
#                                the fiddle's climb, so the tune opens up as the lamp catches and carries on under
#                                the card; a decibel fuller than the theme
# The chiptune theme and finale these replace (tools/chiptune.py) are gone; the chimes, stings and beds stay in code.
from advkit import audio as AU
MUSIC_LUFS = -23.0
# The sea-song's take is nearly all bass: 93% of its energy at 60-125 Hz, so it read -23 LUFS whole and -40 through a
# 200 Hz high-pass, which is what a phone or a laptop plays (round 18: the tune was under the storm bed there). The
# tune is lifted before the loop is cut: everything under about 200 Hz turned down 18 dB on a smooth knee and a broad
# 6 dB lift round 600 Hz, zero-phase over the whole take (advkit.audio.eq), so nothing pumps and the low-key feel
# stays; mastering then brings the whole back to level. Measured after: about 8 dB between the two readings.
LIFT_TUNE = dict(low_shelf=(200, -18), bell=(600, 6, 4))
def recorded_loop(src, dst, bpm, beats, start_beat=0, lufs=MUSIC_LUFS, crossfade=1.0, tone=None):
    """`src` cut to a seamless loop of `beats` beats at `bpm` and mastered to `lufs` (stereo); `start_beat` turns the
    finished loop so it begins that many beats in (the seam then sits inside the file, already blended). Prints the
    length, the loudness and how the wrap reads; exits on a click or a hole."""
    import wave, tempfile
    x, sr = AU._load_stereo(os.path.join(A, 'music', 'source', src))
    if tone:
        x = AU.eq(x, sr, **tone)
        x = x / max(1e-9, float(np.abs(x).max())) * 0.7
    cut = AU.loop_point(x, sr, bpm, beats)
    loop = AU.make_loop(x, sr, cut, crossfade)
    if start_beat:
        # turn it at the quietest 20 ms in the fifth of a second before that beat (the breath before the downbeat's
        # pluck), so the file's own ends meet in near silence: turned on the attack itself, the MP3's first and last
        # frames met with a step five times any inside the piece
        at, k, m = int(round(start_beat * 60 / bpm * sr)), int(0.02 * sr), loop.mean(1)
        at = min(range(at - int(0.2 * sr), at, k // 4), key=lambda i: float((m[i:i + k] ** 2).sum())) + k // 2
        loop = np.roll(loop, -at, axis=0)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'loop.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, os.path.join(A, 'music', dst), lufs, channels=2)
    seams = AU.seam_steps(loop, sr)
    body = np.abs(np.diff(loop.mean(1))).max()
    for at, near, wide, step in seams:
        # a click: a sample step at the wrap larger than any inside the piece; a hole: the 100 ms round the wrap far
        # under the 4 s round it
        if step > body or near < wide - 9:
            sys.exit(f'{dst}: the loop does not wrap cleanly at {at:.2f} s (100 ms {near:.1f} dB, 4 s {wide:.1f} dB, '
                     f'step {step:.3f} against {body:.3f} inside the piece)')
    small = AU.small_speaker(os.path.join(A, 'music', dst))
    if got - small > AU.SMALL_SPEAKER_GAP:
        sys.exit(f'{dst}: mostly bass: {small:.1f} LUFS through a 200 Hz high-pass against {got:.1f} whole')
    print(f'  audio/music/{dst}: {len(loop) / sr:.2f} s, {got:.1f} LUFS ({small:.1f} on a small speaker), wrap 100 ms {seams[0][1]:.1f} dB / 4 s '
          f'{seams[0][2]:.1f} dB, step {seams[0][3]:.3f} (largest inside {body:.3f})')
    return len(loop) / sr
os.makedirs(os.path.join(A, 'music'), exist_ok=True)
secs = recorded_loop('keeper_song.mp3', 'keeper_song.mp3', 80, 42, tone=LIFT_TUNE)
gsecs = recorded_loop('gale.mp3', 'gale.mp3', 75, 36)
fsecs = recorded_loop('keeper_song.mp3', 'lamp_lit.mp3', 80, 42, start_beat=24, lufs=MUSIC_LUFS + 1, tone=LIFT_TUNE)
for old in ('music_room.mp3', 'music_finale.mp3'):          # the chiptune stand-ins the recordings replace
    if os.path.exists(os.path.join(A, old)):
        os.remove(os.path.join(A, old))
print(f"wrote audio/: effects, chimes, footsteps (wood, iron grating, iron plate), four room beds, and the recorded "
      f"score in audio/music/: keeper_song ({secs:.1f} s), gale ({gsecs:.1f} s), lamp_lit ({fsecs:.1f} s)")
