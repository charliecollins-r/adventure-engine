"""Tilly's sound effects for the things she does, synthesised (no licence to worry about), each mastered to about
-18 LUFS with tools/sfx.py. Since Dec 20 2026 most are ElevenLabs recordings (make_recorded_sfx.py, recorded_sfx.json):
a sound with a recorded take is skipped here, and the list below is what each stand-in was. Still made here: the
sparkle, the boops, the door chime, the crack's echo, the giggle and the footsteps.
  audio/sfx/rocker_creak.mp3   Pepper's rockers creaking, back and forth, for the 6 s ride
  audio/sfx/rocker_nod.mp3     one rock of Pepper's rockers, forth and back, as Tilly says "she rocks" (round 15; made last)
  audio/sfx/clink.mp3          the key snapping onto the magnet at "CLINK!"
  audio/sfx/sparkle.mp3        a little rising sparkle (the key coming up, the chest lid lifting)
  audio/sfx/purr.mp3           Biscuit purring when Tilly scratches her ears
  audio/sfx/boop_*.mp3         a soft wooden boop per colour button on the round door (red, orange, yellow, pink,
                               green, blue, teal, purple: notes of a C major scale), and boop_wrong.mp3 for a wrong code
  audio/sfx/cushion.mp3        the armchair's cushion squashing as she climbs in
  audio/sfx/chest_rattle.mp3   the locked lid rattling as she tugs it
  audio/sfx/top_spin.mp3       the spinning top whirring on the shelf
  audio/sfx/mrrp.mp3           Biscuit waking up to follow Tilly out
  audio/sfx/door_chime.mp3     a warm music-box chime under the round door opening
  audio/sfx/squeak.mp3         Mr. Buttons' squeaky tummy when Tilly hugs him (a toy squeaker: a reedy pitch bend)
  audio/sfx/paw_pats.mp3       Biscuit's soft paws trotting after Tilly on the walk-out
  audio/sfx/stair_creak.mp3    the old attic stairs creaking under Tilly as she goes up through the round door
  audio/sfx/kettle.mp3         Grandpa's kettle whistling downstairs, once, about a minute in (the ambient text's promise)
  audio/sfx/crack_echo.mp3     the floor crack answering her "Hello down there!" (round 17: the tail of her own shout,
                               from audio/voice/floor_crack_3.mp3, dulled and repeated down the gap)
  audio/sfx/cat_snore.mp3      Biscuit's tiny snore, the "whisper" Tilly hears from Mr. Buttons (round 17)
  audio/sfx/giggle.mp3         a little three-note twinkle as a secret giggle is found (round 17)
  audio/sfx/lock_click.mp3     Grandpa's lock clicking shut on the round door, in the opening cinematic
  audio/steps/wood_step_1..6.mp3  her footsteps on the bare floorboards (about -24 LUFS while they play)
Run from the adventure folder: python3 scripts/make_sfx.py (needs NumPy and ffmpeg)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx
from sfx import SR, t, decay, band, noise, norm

rng = np.random.default_rng(11)
os.makedirs('audio/sfx', exist_ok=True)
# a sound with a recorded ElevenLabs take (recorded_sfx.json, make_recorded_sfx.py) is never overwritten by its
# stand-in; it is still synthesised in memory, so every sound after it keeps its random draws and bytes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_recorded_sfx import recorded_outs
RECORDED = recorded_outs()
def out(x, name, lufs=-18, short=False):
    if f'audio/sfx/{name}.mp3' in RECORDED:
        print('recorded, kept', name); return
    (sfx.save_short if short else sfx.save)(x, f'audio/sfx/{name}.mp3', lufs=lufs); print('wrote', name)
def place(total, parts):
    y = np.zeros(int(total * SR))
    for at, s in parts:
        i = int(at * SR); y[i:i + len(s)] += s[:len(y) - i]
    return y

# a wooden creak: a rough saw whose pitch bends, through a woody band
def creak(secs=0.45, f0=180, f1=120):
    tt = t(secs); f = np.linspace(f0, f1, len(tt)) * (1 + 0.04 * np.sin(2 * np.pi * 9 * tt))
    ph = np.cumsum(f) / SR
    grain = (np.sin(2 * np.pi * ph * 3) > 0.55).astype(float) * (0.6 + 0.4 * rng.random(len(tt)))
    env = np.sin(np.pi * tt / secs) ** 1.5
    return norm(band(grain * env, 250, 2600))
out(place(6.4, [(0.15 + i * 1.0, creak(0.5, 190, 140) if i % 2 == 0 else creak(0.45, 150, 190) * 0.8) for i in range(6)]), 'rocker_creak')

# a bright metal clink, two partials of a small bar, plus a tiny tick of contact
def bar(f, secs=0.9, tau=0.18):
    return sum(a * np.sin(2 * np.pi * f * k * t(secs)) * decay(secs, tau / k ** 0.5) for k, a in ((1, 1), (2.76, 0.5), (5.4, 0.25)))
clink = place(0.9, [(0, bar(2350, 0.9, 0.16)), (0.05, 0.6 * bar(3100, 0.7, 0.1))])
clink[:200] += noise(200 / SR, 3000, 9000) * 0.8
out(clink, 'clink', lufs=-17)

# a sparkle: quick rising bell notes
def bell(f, secs=0.7):
    return (np.sin(2 * np.pi * f * t(secs)) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t(secs)) * decay(secs, 0.08)) * decay(secs, 0.22)
notes = [1568, 1976, 2349, 2637, 3136]
out(place(1.2, [(i * 0.06, bell(f) * (0.6 + 0.1 * i)) for i, f in enumerate(notes)]), 'sparkle', lufs=-20)

# a purr: low rumbling noise pulsing about 26 times a second, in and out breaths
tt = t(3.0)
rumble = band(rng.standard_normal(len(tt)), 40, 420)
am = (0.5 + 0.5 * np.sin(2 * np.pi * 26 * tt)) ** 2
breath = np.clip(np.sin(np.pi * tt / 1.5), 0, None) ** 0.6 * np.where(tt < 1.5, 1.0, 0.75) + np.clip(np.sin(np.pi * (tt - 1.5) / 1.5), 0, None) ** 0.6 * (tt >= 1.5)
out(rumble * am * breath, 'purr', lufs=-20)

# soft wooden boops: a marimba-ish note (sine plus a fast-decaying 4th partial) and a little knock
def boop(f, secs=0.45):
    x = np.sin(2 * np.pi * f * t(secs)) * decay(secs, 0.12) + 0.35 * np.sin(2 * np.pi * f * 3.9 * t(secs)) * decay(secs, 0.02)
    x[:300] += band(rng.standard_normal(300), 200, 1500) * 0.3
    return x
for name, f in (('red', 523.25), ('orange', 587.33), ('yellow', 659.25), ('green', 783.99), ('blue', 880.0), ('purple', 1046.5)):
    out(boop(f), f'boop_{name}', lufs=-19, short=True)
out(place(0.9, [(0, boop(392, 0.4)), (0.18, boop(330, 0.6) * 1.1)]), 'boop_wrong', lufs=-19)

# the armchair's cushion: a soft low puff of air, squashed
tt = t(0.6)
puff = band(rng.standard_normal(len(tt)), 60, 900) * np.clip(tt / 0.03, 0, 1) * decay(0.6, 0.14)
out(puff + 0.4 * np.sin(2 * np.pi * 70 * tt) * decay(0.6, 0.08), 'cushion', lufs=-20)

# the locked chest rattling: three tugs, each a wooden knock and a latch jingle
def knock(secs=0.25):
    return band(rng.standard_normal(int(secs * SR)), 80, 900) * decay(secs, 0.03)
def latch(secs=0.3):
    x = sum(bar(f, secs, 0.05) for f in (1900, 2450)) * 0.3
    return x * (0.5 + 0.5 * (rng.random(len(x)) > 0.6))
out(place(2.4, [p for i in range(3) for p in ((0.1 + i * 0.75, knock()), (0.12 + i * 0.75, latch(0.25)))]), 'chest_rattle')

# the spinning top: a whirr that rises then wobbles down
tt = t(2.2)
f = 260 + 140 * np.sin(np.pi * np.clip(tt / 0.3, 0, 1) / 2) - 120 * np.clip((tt - 0.6) / 1.6, 0, 1)
whirr = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * (6 - 3 * tt / 2.2) * tt))
env = np.clip(tt / 0.08, 0, 1) * np.clip((2.2 - tt) / 0.6, 0, 1)
out(band(whirr * env + 0.2 * rng.standard_normal(len(tt)) * env, 150, 3000), 'top_spin', lufs=-20)


# Biscuit waking: a little rising "mrrp" (a voiced chirp: a harmonic tone bending up, through a nasal band)
tt = t(0.42)
f = 420 + 260 * np.clip(tt / 0.18, 0, 1) - 60 * np.clip((tt - 0.22) / 0.2, 0, 1)
ph = np.cumsum(f) / SR
voice = sum(np.sin(2 * np.pi * k * ph) / k ** 1.2 for k in range(1, 7)) * (1 + 0.35 * np.sin(2 * np.pi * 32 * tt))
env = np.clip(tt / 0.04, 0, 1) * np.clip((0.42 - tt) / 0.12, 0, 1)
out(band(voice * env, 300, 3200), 'mrrp', lufs=-20, short=True)

# the round door opening: a warm, slow music-box chime under the creak (C major, low and soft)
out(place(2.4, [(i * 0.22, bell(f, 1.6) * a) for i, (f, a) in
                enumerate(((523.25, 0.8), (659.25, 0.75), (783.99, 0.75), (1046.5, 0.9)))]), 'door_chime', lufs=-20)

# Mr. Buttons' squeaker: air through a little reed, pitch up as the tummy is squeezed, down as it lets go
def squeak(secs, f0, f1):
    tt = t(secs); f = f0 + (f1 - f0) * np.sin(np.pi / 2 * tt / secs)
    ph = np.cumsum(f) / SR
    reed = sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 6)) + 0.15 * rng.standard_normal(len(tt))
    env = np.clip(tt / 0.02, 0, 1) * np.clip((secs - tt) / 0.06, 0, 1)
    return band(reed * env, 600, 5000)
out(place(0.7, [(0, squeak(0.22, 900, 1500)), (0.3, squeak(0.3, 1350, 950) * 0.8)]), 'squeak', lufs=-20, short=True)

# the walk-out: Biscuit's soft paw pats as she trots after Tilly (little low taps), and the old stairs creaking as
# Tilly goes up them (appended last, so the effects above keep their random draws and bytes)
def pat():
    return band(rng.standard_normal(int(0.09 * SR)), 70, 700) * decay(0.09, 0.018)
out(place(2.6, [(0.2 + i * 0.27 + 0.03 * rng.random(), pat() * (0.7 + 0.3 * rng.random())) for i in range(9)]),
    'paw_pats', lufs=-22)
out(place(2.2, [(0.0, creak(0.55, 150, 115)), (0.7, creak(0.5, 135, 105) * 0.75), (1.4, creak(0.6, 125, 100) * 0.55)]),
    'stair_creak', lufs=-21)

# her footsteps: a small shoe on the attic's bare floorboards (tools/sfx.py footstep, surface 'wood'; a light child,
# so weight under 1), six variants so no two steps in a row are the same. master_audio.py evens them out.
os.makedirs('audio/steps', exist_ok=True)
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i, weight=0.72), f'audio/steps/wood_step_{i}.mp3', lufs=-24)
    print('wrote', f'steps/wood_step_{i}')

# the kettle the ambient text promises ("Somewhere downstairs, a kettle whistles"), round 12: Grandpa's kettle coming
# to the boil two floors down, once, about a minute in. A breathy whistle that swells and wavers up in pitch, through
# the floorboards (sfx.distant, then duller still). Its own random draws, so every sound above keeps its bytes.
def kettle(secs=2.6):
    kr = np.random.default_rng(23)
    tt = t(secs)
    f = 1750 + 180 * np.clip(tt / secs, 0, 1) ** 1.5 + 14 * np.sin(2 * np.pi * 5.2 * tt)   # rising, a little vibrato
    ph = np.cumsum(f) / SR
    whistle = np.sin(2 * np.pi * ph) + 0.25 * np.sin(2 * np.pi * 2 * ph)
    breath = band(kr.standard_normal(len(tt)), 1400, 2600)
    env = np.clip(tt / 1.4, 0, 1) ** 2 * np.clip((secs - tt) / 0.35, 0, 1)                 # swells, then lifted off
    return band(sfx.distant(band((whistle * 0.8 + breath * 0.5) * env, 900, 4000)), 500, 2400)
out(kettle(), 'kettle', lufs=-22)   # heard about -28 at the effects' 0.5: far off, under her voice

# the lock's pink and teal buttons (round 12 re-review: one button per colour), between yellow and green and between
# blue and purple on the scale; made last, with their own seed, so every effect above keeps its exact noise
rng = np.random.default_rng(12)
for name, f in (('pink', 698.46), ('teal', 987.77)):
    out(boop(f), f'boop_{name}', lufs=-19, short=True)

# Pepper's one rock (round 15): "She nods. Well, she rocks." gets the creak the ride has, once, forth and back; made
# last, with its own seed, so every effect above keeps its exact noise
rng = np.random.default_rng(15)
out(place(1.2, [(0.05, creak(0.5, 190, 140)), (0.62, creak(0.45, 150, 190) * 0.8)]), 'rocker_nod')

# Round 17 (the panel: "the echo has no echo", "Biscuit snoring with no snore", the giggles found unmarked); made
# last, with their own seed, so every effect above keeps its exact noise.
rng = np.random.default_rng(17)
# the crack's echo: the end of her shout ("...there!", 0.62-1.08 s into floor_crack_3) down the dark gap: dulled,
# thinner each time, three repeats; it starts as her shout ends, under her own "...Hello down there"
shout = sfx.load('audio/voice/floor_crack_3.mp3', 0.62, 1.08)
shout *= np.clip((len(shout) / SR - t(len(shout) / SR)) / 0.12, 0, 1)    # no click at the cut
dull = band(shout, 300, 1700)
out(place(1.6, [(0.0, dull * 0.8), (0.32, dull * 0.45), (0.64, dull * 0.22), (0.96, dull * 0.1)]), 'crack_echo', lufs=-22)

# a cat's snore: two slow breaths, a soft rattle on the in-breath and a whistly sigh out
def snore(secs=1.1):
    tt = t(secs)
    rattle = band(rng.standard_normal(len(tt)), 90, 700) * (0.55 + 0.45 * np.sin(2 * np.pi * 31 * tt)) ** 2
    sigh = band(rng.standard_normal(len(tt)), 900, 2600) * 0.25
    env_in = np.sin(np.pi * np.clip(tt / 0.6, 0, 1)) ** 1.5 * (tt < 0.6)
    env_out = np.sin(np.pi * np.clip((tt - 0.6) / 0.5, 0, 1)) ** 2 * (tt >= 0.6)
    return rattle * env_in + sigh * env_out
out(place(2.6, [(0.05, snore()), (1.35, snore() * 0.8)]), 'cat_snore', lufs=-22)

# a secret giggle found: three quick high bell notes, up and back, softer than the scoring sparkle
out(place(0.9, [(0.0, bell(2349) * 0.7), (0.08, bell(3136) * 0.8), (0.16, bell(2637) * 0.6)]), 'giggle', lufs=-22)

# The opening cinematic (Dec 16 2026): Grandpa's lock clicking shut on the round door, a small brass latch: a dry
# wooden tick, then the bolt's two bright clacks. Made last, with its own seed, so every effect above keeps its noise.
rng = np.random.default_rng(16)
tick = band(rng.standard_normal(int(0.05 * SR)), 900, 5000) * decay(0.05, 0.008)
out(place(0.7, [(0.0, tick * 0.6), (0.07, knock(0.18) * 0.7), (0.08, bar(1700, 0.35, 0.05) * 0.5),
                (0.21, knock(0.2)), (0.22, bar(1450, 0.45, 0.07) * 0.6)]), 'lock_click', lufs=-18, short=True)
