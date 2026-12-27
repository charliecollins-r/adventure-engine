"""The opening (three scenes, five narrator lines), Jory's waking, the payoff cutscene on the green and the win card."""
from .shared import *

# ── the platform narrator's words: David reads them, and every death card ────────────────────────────────────────────
NARR = ["Brindlemarch, Midsummer evening. The Great Clock was a minute from striking seven.",
        "Out on the fen, Mother Nettlebone turned three hundred, and decided that was quite enough birthdays.",
        "So she took the Tick out of the clock.", "And everything that kept the hours stopped.",
        "Except one tinker, asleep with his head in an iron skillet. Iron turns aside a witch's work."]
WIN_LINE = "The whole fair got its evening back, and I got a kettle to mend by eight."
WIN_NARR = "As for Mother Nettlebone, she lives in the Great Clock now, and calls out every hour on the hour. She has never been so punctual, or so cross."
WIN_IMAGE = 'backgrounds/win_card.webp' if have('backgrounds/win_card.webp') else 'backgrounds/green.webp'
WIN_CARD = WIN("Seven O'Clock", WIN_LINE, image=WIN_IMAGE, celebrate=True, voice_parts=True,
               epilogue=[{'when': [F('ball_returned')], 'text': "The juggler caught all six, and nobody knows why he winked."}, {'when': [NF('ball_returned')], 'text': "The juggler's still looking under things for the sixth."}, {'text': WIN_NARR, 'narrator': True}])

def fig(sheet_, at, frame=0, flip=False, **kw):
    """A still or moving figure in a cinematic, from a room's own sheet."""
    m = json.load(open(os.path.join(SCN, f'sprites/{sheet_}.json'), encoding='utf-8'))
    d = {'file': m['file'], 'frame_width': m['frame_width'], 'frame_height': m['frame_height'], 'columns': m['columns'], 'frame_rate': m.get('frame_rate', 0), 'scale': SCALE, 'at': list(G(*at)[:2]), 'fade': 0}
    if frame is not None: d.update(frames=[frame], frame_rate=0)
    if flip: d['flip'] = True
    d.update(kw); return d
def placed(sheet_, frame=0, **kw):
    m = json.load(open(os.path.join(SCN, f'sprites/{sheet_}.json'), encoding='utf-8')); d = fig(sheet_, (0, 0), frame, **kw); d['at'] = [round(m['anchor'][0]), round(m['anchor'][1])]; return d
def moved(d, *steps, **kw): return {**d, **kw}

# ── everyone on the green, stopped: drawn in depth order, exactly as play finds them ─────────────────────────────────
def crowd(goose=True, jar=True, ball=True, seeds=True):
    L = [fig('ciderwife', (184, 157)), fig('chandler', (264, 157)), fig('jamseller', (348, 157)), placed('cloves_bowl')]
    if jar: L.append(placed('jar_stall'))
    L += [fig('goose' if goose else 'goose_free', (174, 210)), fig('mayor', (84, 212)), fig('sparrow', (206, 254), flip=True), fig('dandelion_girl', (316, 236)), fig('sparrow', (192, 240)), fig('juggler', (237, 243)), fig('donkey', (450, 262), None, frames=[0, 0, 0, 0, 1, 2, 1, 2], frame_rate=1.6), fig('farmer', (58, 250)), fig('farmwife', (28, 254)), placed('balls_ring')]
    if ball: L.append(placed('ball'))
    if seeds: L.append(placed('seed_clock'))
    return L

def narr(i, pause=0.3): return {'text': NARR[i], 'pause': pause}
JORY = lambda k, at, **kw: {'file': J[k]['file'], 'frame_width': J[k]['frame_width'], 'frame_height': J[k]['frame_height'], 'columns': J[k]['columns'], 'rows': J[k]['rows'], 'frame_rate': 0, 'frames': [0], 'scale': SCALE, 'at': list(G(*at)[:2]), 'fade': 0, **kw}
WAKE_AT = (132, 238)
sound = lambda n, d, v=0.5: [{'file': snd(n), 'delay': d, 'volume': v}] if snd(n) else []
KINGDOM = 'backgrounds/intro_kingdom.webp' if have('backgrounds/intro_kingdom.webp') else 'backgrounds/cross.webp'
music = lambda n: {'music': f'audio/music/{n}.mp3'} if have(f'audio/music/{n}.mp3') else {}
INTRO = [
    {'background': KINGDOM, **music('fair'), 'music_volume': 0.42, 'fade_in': 2.0, 'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.16, 'x': 62, 'y': 16}, 'seconds': 12},
     'sprites': [],
     'effects': [{'type': 'particles', 'kind': 'drift', 'region': {'x': 826, 'y': 330, 'width': 20, 'height': 66}, 'shape': 'puff', 'count': 9, 'angle': -84, 'speed': 9, 'size': [5, 8], 'grow': 2.2, 'color': [126, 214, 110], 'opacity': 0.5, 'period': [5, 8]}],
     'lines': [narr(0, 1.6), narr(1)], 'hold': 10.0, 'tail': 0.2, 'transition': 'dissolve', 'transition_seconds': 1.4},
    {'background': 'backgrounds/loft_theft.webp', **music('winding_down'), 'music_loop': False, 'music_volume': 0.42, 'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.12, 'x': 0, 'y': -30}, 'seconds': 7},
     'sprites': [placed('hand_minute', None, frames=[0, 1, 2, 3, 3, 3], frame_rate=4, loop=False, delay=3.4), placed('hand_minute', 0, until=3.4),
                 fig('green_thread', (-30, 90), None, frame_rate=9, delay=0.6, move={'to': list(G(236, 104)[:2]), 'seconds': 1.7}, until=2.5, fade=0.1), fig('tick', (240, 106), None, frame_rate=8, delay=1.9, until=2.5), fig('tick', (240, 106), None, frame_rate=10, delay=2.5, move={'to': list(G(-30, 60)[:2]), 'seconds': 0.9}, until=3.5), fig('green_thread', (214, 104), None, frame_rate=9, flip=True, delay=2.5, move={'to': list(G(-60, 58)[:2]), 'seconds': 0.9}, until=3.5, fade=0.1)],
     'effects': [{'type': 'shake', 'amount': 3, 'delay': 2.4, 'until': 2.8}, {'type': 'sparks', 'at': [480, 272], 'color': [255, 226, 120], 'every': 9, 'delay': 2.4, 'until': 2.9}],
     'sounds': sound('zap', 2.2, 0.35) + sound('clock_stop', 3.5), 'lines': [narr(2, 0.2), narr(3, 0.7)], 'hold': 6.2, 'tail': 0.3, 'transition': 'dissolve', 'transition_seconds': 1.4},
    {'background': 'backgrounds/green.webp', **music('village'), 'music_volume': 0.4, 'camera': {'from': {'zoom': 1.55, 'x': -168, 'y': 90}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 6.6},
     'sprites': [*crowd(), JORY('asleep' if 'asleep' in J else 'rub_eyes', WAKE_AT)], 'sounds': sound('snore', 1.0, 0.45) + sound('snore', 4.2, 0.45), 'lines': [narr(4, 0.5)], 'hold': 6.4, 'tail': 0.4, 'transition': 'cut'}]
if INTRO[0]['sprites'] == []: del INTRO[0]['sprites']

WAKE = ([STEP('asleep', 0.9)] if 'asleep' in J else []) + [STEP('rub_eyes', 1.3, sound='yawn'), STEP('sit_up', 1.1)]
OPENING = SEQ(
    BEAT(POSE(*WAKE, facing='right', then=[FACE_US, SAY("Is it me, or has the fair gone very polite?", lock=True)])),
    BEAT(SAY("Nobody's moving. Nobody but the goose, and she's no conversationalist. The clock's stopped, too. Now that I could take a look at."), after_voice=True, wait=3.7))

# ── seven o'clock: every frozen moment finishes what it began ────────────────────────────────────────────────────────
def SEVEN(all_six):
    """The green starting again. Each one: still until its beat, then moving."""
    def turn(sheet_, at, t, frame=1, **kw): return [fig(sheet_, at, 0, until=t), fig(sheet_, at, frame, delay=t, **kw)]
    ring = [placed('balls_ring', 0, until=2.4), placed('balls_ring', 0, delay=2.4, until=3.0, move={'to': list(G(237, 178)[:2]), 'seconds': 0.55})]
    jug = [fig('juggler', (237, 243), 0, until=3.0), fig('juggler', (237, 243), 1, delay=3.0, until=6.2 if all_six else 99), *([fig('juggler', (237, 243), 2, delay=6.2)] if all_six else [])]
    ball = [placed('ball', 0, until=2.4), placed('ball', 0, delay=2.4, until=2.9, move={'to': list(G(245, 186)[:2]), 'seconds': 0.45})] if all_six else []
    return [{'background': 'backgrounds/green.webp', **music('seven'), 'music_loop': False, 'music_volume': 0.5, 'fade_in': 0.5, 'camera': {'from': {'zoom': 1.12, 'x': -60, 'y': -60}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 4},
             'sprites': [placed('clock_seven', 0, delay=0.7), placed('clock_door_open', 0, delay=1.2), fig('cuckoo', (114, 94), None, frame_rate=5, delay=1.3, until=7.4, fade=0.1),
                         *turn('ciderwife', (184, 157), 3.4), *turn('chandler', (264, 157), 4.0), *turn('jamseller', (348, 157), 4.6), placed('cloves_bowl'), JORY('idle', (134, 206), delay=1.4, fade=0.3), fig('goose_free', (174, 210), None, frame_rate=2), *turn('mayor', (84, 212), 1.9),
                         fig('dandelion_girl', (316, 236), 0, until=3.2), fig('dandelion_girl', (316, 236), 1, delay=3.2), *ring, *jug, *ball, fig('donkey', (450, 262), None, frames=[0, 1, 2, 1, 2], frame_rate=2), fig('farmwife', (28, 254), 0, until=5.2), fig('farmwife', (28, 254), 1, delay=5.2), fig('farmer', (58, 250), 0, until=5.2), fig('farmer', (58, 250), 1, delay=5.2),
                         placed('seed_clock', 0, until=2.6), placed('seed_clock', 0, delay=2.6, until=5.4, move={'to': [960, 420], 'seconds': 2.8}, fade=0.8)],
             'effects': [{'type': 'particles', 'kind': 'drift', 'region': {'x': 560, 'y': 200, 'width': 400, 'height': 420}, 'count': 26, 'angle': -20, 'speed': 60, 'size': [2, 3], 'color': [255, 244, 210], 'opacity': 0.9, 'delay': 2.6},
                         {'type': 'particles', 'kind': 'drift', 'region': {'x': 20, 'y': 60, 'width': 920, 'height': 500}, 'count': 40, 'angle': 90, 'speed': 46, 'size': [3, 5], 'color': [246, 190, 120], 'opacity': 0.75, 'delay': 5.2}],
             'sounds': sound('strike_seven', 0.6, 0.55) + sound('cuckoo', 1.4, 0.4) + sound('crowd', 5.0, 0.5) + sound('goose', 4.4, 0.35), 'lines': [{'text': "\"...clusion!\"", 'pause': 1.9}], 'hold': 9.5, 'tail': 0.6, 'transition': 'fade'}]
CUTSCENES = {'seven': SEVEN(False), 'seven_six': SEVEN(True)}
