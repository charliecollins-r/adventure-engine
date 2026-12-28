"""The opening (three scenes, five narrator lines), Jory's waking, the payoff cutscene on the green and the win card."""

from .shared import *
from fair_balls import BALLS

# ── the platform narrator's words: David reads them, and every death card ────────────────────────────────────────────
NARR = [
    "Brindlemarch, Midsummer evening. The Great Clock was a minute from striking seven.",
    "Out on the fen, Mother Nettlebone turned three hundred, and decided that was quite enough birthdays.",
    "So she took the Tick out of the clock.",
    "And everything that kept the hours stopped.",
    "Except one tinker, asleep with his head in an iron skillet. Iron turns aside a witch's work.",
]
WIN_LINE = "The whole fair got its evening back, and I got a kettle to mend by eight."
WIN_NARR = (
    "As for Mother Nettlebone, she lives in the Great Clock now, and calls out every hour on the hour. She has never been so punctual, or so cross."
)
WIN_IMAGE = 'backgrounds/win_card.webp' if have('backgrounds/win_card.webp') else 'backgrounds/green.webp'
WIN_CARD = WIN(
    "Seven O'Clock",
    WIN_LINE,
    image=WIN_IMAGE,
    celebrate=True,
    voice_parts=True,
    epilogue=[
        {'when': [F('ball_returned')], 'text': "The juggler caught all six, and nobody knows why he winked."},
        {'when': [NF('ball_returned')], 'text': "The juggler's still looking under things for the sixth."},
        {'when': [F('good_boy'), NF('ball_returned')], 'text': "There's a wolf out at the crossroads who'd like it known he hasn't got it."},
        {
            'when': [F('good_boy'), F('ball_returned')],
            'text': "There's a wolf out at the crossroads with nothing to chase, and he'd like it known he isn't looking.",
        },
        {'text': "Mossback waves every cart over free, and counts them, and likes it."},
        {'when': [F('stone_read')], 'text': "And Absalom says the seven was a shade flat, and could he hear it again tomorrow."},
        {'text': WIN_NARR, 'narrator': True},
    ],
)


def fig(sheet_, at, frame=0, flip=False, **kw):
    """A still or moving figure in a cinematic, from a room's own sheet."""
    m = json.load(open(os.path.join(SCN, f'sprites/{sheet_}.json'), encoding='utf-8'))
    d = {
        'file': m['file'],
        'frame_width': m['frame_width'],
        'frame_height': m['frame_height'],
        'columns': m['columns'],
        'frame_rate': m.get('frame_rate', 0),
        'scale': SCALE,
        'at': list(G(*at)[:2]),
        'fade': 0,
    }
    if frame is not None:
        d.update(frames=[frame], frame_rate=0)
    if flip:
        d['flip'] = True
    d.update(kw)
    return d


def placed(sheet_, frame=0, **kw):
    m = json.load(open(os.path.join(SCN, f'sprites/{sheet_}.json'), encoding='utf-8'))
    d = fig(sheet_, (0, 0), frame, **kw)
    d['at'] = [round(m['anchor'][0]), round(m['anchor'][1])]
    return d


def moved(d, *steps, **kw):
    return {**d, **kw}


# ── everyone on the green, stopped: drawn in depth order, exactly as play finds them ─────────────────────────────────
def crowd(goose=True, jar=True, ball=True, seeds=True):
    L = [
        *[fig(n, (x, 157), filter='brightness(0.74) saturate(0.95)') for n, x in (('ciderwife', 184), ('chandler', 264), ('jamseller', 348))],
        placed('cloves_bowl'),
        fig('wax_slab', (282, 158)),
        placed('sign_cloves'),
    ]
    if jar:
        L.append(fig('jar_stall', (328.5, 158)))  # where the room has it, to the unit
    L += [
        fig('goose' if goose else 'goose_free', (164, 210), filter='brightness(0.9)'),
        placed('ribbon_lead' if goose else 'ribbon_cut'),
        fig('mayor', (84, 212)),
        fig('sparrow', (344, 260), flip=True),
        fig('dandelion_girl', (316, 236)),
        fig('sparrow', (146, 261)),
        fig('juggler', (237, 243)),
        fig('donkey', (450, 262), None, frames=[0, 0, 0, 0, 1, 2, 1, 2], frame_rate=1.6),
        fig('farmer', (58, 250)),
        fig('farmwife', (28, 254)),
        placed('balls_ring'),
    ]
    if ball:
        L.append(fig('ball', (260.5, 163)))  # BALL_AT
    if seeds:
        L.append(placed('seed_clock'))
    return L


def narr(i, pause=0.3):
    return {'text': NARR[i], 'pause': pause}


JORY = lambda k, at, **kw: {
    'file': J[k]['file'],
    'frame_width': J[k]['frame_width'],
    'frame_height': J[k]['frame_height'],
    'columns': J[k]['columns'],
    'rows': J[k]['rows'],
    'frame_rate': 0,
    'frames': [0],
    'scale': SCALE,
    'at': list(G(*at)[:2]),
    'fade': 0,
    **kw,
}
WAKE_AT = (132, 238)
sound = lambda n, d, v=0.5: [{'file': snd(n), 'delay': d, 'volume': v}] if snd(n) else []
KINGDOM = 'backgrounds/intro_kingdom.webp' if have('backgrounds/intro_kingdom.webp') else 'backgrounds/cross.webp'
music = lambda n: {'music': f'audio/music/{n}.mp3'} if have(f'audio/music/{n}.mp3') else {}
INTRO = [
    {
        'background': KINGDOM,
        **music('fair'),
        'music_volume': 0.42,
        'fade_in': 2.0,
        'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.1, 'x': 16, 'y': 16}, 'delay': 4.5, 'seconds': 8},
        'sprites': [
            *[  # suppers on
                fig('cottage_smoke', at, None, frames=[(q + k) % 6 for k in range(6)], frame_rate=4)
                for q, at in enumerate(((78, 118), (156, 119), (58, 170)))
            ],
            placed('witch_smoke_up', None, frames=list(range(8)), frame_rate=6, loop=False, cue='line:2', delay=0.2, until=1.6, fade=0),
            placed('witch_smoke', None, frames=list(range(8)), frame_rate=6, cue='line:2', delay=1.53, fade=0),
            placed('hut_glow', None, frames=[0, 1], frame_rate=3, cue='line:2', delay=1.9, fade=0.2),
            # and out it goes, for the tower
            fig(
                'green_thread',
                (420, 128),
                None,
                frame_rate=9,
                cue='line:2',
                delay=2.4,
                move={'to': list(G(146, 102)[:2]), 'seconds': 2.8},
                until=5.2,
                fade=0.1,
            ),
            placed(
                'dial_glint', None, frames=[0, 1, 2, 3, 2, 3, 2, 3], frame_rate=7, cue='line:2', delay=5.1, until=6.2, fade=0.1
            ),  # and in at the clock
        ],
        'lines': [narr(0, 0.3), narr(1, 0.1)],
        'hold': 8.0,
        'tail': 0.2,
        'transition': 'dissolve',
        'transition_seconds': 1.4,
    },
    {
        'background': 'backgrounds/loft_theft.webp',
        **music('winding_down'),
        'music_loop': False,
        'music_volume': 0.42,
        'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.12, 'x': 0, 'y': -30}, 'seconds': 7},
        'sprites': [
            placed('hand_minute', None, frames=[0, 1, 2, 3, 3, 3], frame_rate=4, loop=False, delay=3.4, until_cue='line:2'),
            placed('hand_minute', 3, delay=4.6, until_cue='line:2', fade=0.5),  # under the other: the one that goes with the picture
            placed('hand_minute', 0, until=3.4),
            # in past the great bell, from the fen's side of the tower, and back the way it came
            fig('green_thread', (530, 96), None, frame_rate=9, delay=0.6, move={'to': list(G(272, 104)[:2]), 'seconds': 1.7}, until=2.5, fade=0.1),
            fig('tick', (240, 106), None, frame_rate=8, delay=1.9, until=2.5),
            # out he goes, legs last, at the end of her thread
            fig('tick_stolen', (268, 112), None, frame_rate=8, delay=2.5, move={'to': list(G(540, 78)[:2]), 'seconds': 1.0}, until=3.5),
            placed('fair_balls', None, frames=[0, 1, 2, 3] * 3, frame_rate=11, loop=False, cue='line:2', delay=0, fade=0),
            # and down in the fair the birds never noticed: they don't keep the hours
            fig('pigeon_fly', (-20, 118), None, frame_rate=7, cue='line:2', delay=0.3, move={'to': list(G(300, 62)[:2]), 'seconds': 4.6}),
            fig('pigeon_fly', (-52, 134), None, frame_rate=7, cue='line:2', delay=0.7, move={'to': list(G(262, 80)[:2]), 'seconds': 4.8}),
        ],
        'effects': [
            {'type': 'shake', 'amount': 3, 'delay': 2.4, 'until': 2.8},
            {'type': 'sparks', 'at': [480, 272], 'color': [255, 226, 120], 'every': 9, 'delay': 2.4, 'until': 2.9},
            {'type': 'backdrop', 'image': 'backgrounds/stopped_fair_air.webp', 'from': 0, 'to': 1, 'seconds': 0, 'cue': 'line:2'},
        ],  # down in the fair, as it stopped: twice round, and the last of it hangs there
        'sounds': sound('zap', 2.2, 0.35) + sound('clock_stop', 3.5),
        'lines': [narr(2, 0.2), narr(3, 0.5)],
        'hold': 6.2,
        'tail': 0.3,
        'transition': 'dissolve',
        'transition_seconds': 1.4,
    },
    {
        'background': 'backgrounds/green.webp',
        'music': None,
        'camera': {'from': {'zoom': 1.45, 'x': -140, 'y': 96}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 6.6, 'delay': 1.2},
        'sprites': [
            *crowd(),
            JORY('asleep', WAKE_AT),
            # one last wisp of it, down on the sleeper, and off his skillet again
            fig(
                'green_thread',
                (330, 60),
                None,
                frame_rate=9,
                flip=True,
                delay=2.2,
                move={'to': list(G(136, 212)[:2]), 'seconds': 1.1},  # onto the rim of the pan
                until=3.3,
                fade=0.1,
            ),
            # held there, point to iron, while it spits; and then away from him, straight up
            fig('green_thread', (136, 212), None, frame_rate=16, flip=True, delay=3.3, until=3.66, fade=0),
            placed('rim_spark', None, frame_rate=9, loop=False, delay=3.28, until=3.74, fade=0),
            fig('thread_up', (110, 206), None, frame_rate=9, delay=3.64, move={'to': list(G(70, -8)[:2]), 'seconds': 0.75}, until=4.4, fade=0),
        ],
        'effects': [
            {'type': 'sparks', 'at': list(G(108, 204)[:2]), 'color': [170, 255, 150], 'every': 9, 'delay': 3.25, 'until': 3.75},
            {'type': 'shake', 'amount': 1.5, 'delay': 3.25, 'until': 3.45},
        ],
        'sounds': sound('snore', 1.0, 0.45) + sound('ricochet', 3.25, 0.4) + sound('snore', 4.4, 0.45),
        'lines': [narr(4, 0.5)],
        'hold': 6.4,
        'tail': 0.4,
        'transition': 'cut',
    },
]

WAKE = ([STEP('asleep', 0.9)] if 'asleep' in J else []) + [
    STEP('rub_eyes', 1.3, sound='yawn'),
    STEP('sit_up', 0.9),
    STEP('rise', 0.6, sound='rustle'),  # a knee, and the bedding in a bundle
    STEP('stoop', 0.35),  # up, with the pan
    STEP('stow', 0.3),  # and that on its hook behind him
    STEP('idle_side', 0.3),
]
OPENING = SEQ(
    BEAT(
        POSE(
            *WAKE,
            facing='right',
            then=[
                FACE_US,
                SEQ(  # said in turn from here, however long the waking takes
                    BEAT(SAY("Is it me, or has the fair gone very polite?", lock=True)),
                    BEAT(SAY("The clock's stopped, too. Now that I could take a look at.", position='bottom'), after_voice=True, wait=0.25),
                    locked=True,
                ),
            ],
        )
    ),
    locked=True,
)

# ── seven o'clock: every frozen moment finishes what it began, one to a stroke of the great bell ────────────────────
# where each stroke falls (make_audio.py's STROKES: the bell and the band are one take, seven_film.mp3), and a shot to each
HELD = 1.5  # before the first of them: the fair as it stopped, and a clock heard to tick
STROKES = (2.3, 4.7, 7.3, 9.5, 11.7, 13.9, 16.5)
FILM_ENDS = 22.5
BACK = 3.35  # from the bell to the clock again


def CAM(x, y, zoom):
    """A camera on game pixel (x, y), kept inside the painting."""
    ox, oy = G(x, y)[:2]
    keep = lambda v, room: round(max(-room, min(room, v)))
    return {'zoom': zoom, 'x': keep(ox - 480, 480 * (1 - 1 / zoom)), 'y': keep(oy - 360, 360 * (1 - 1 / zoom))}


CHEER = dict(frames=[1, 1, 0, 1, 1, 1, 0], frame_rate=3.2)
WAKES = {'mayor': 1, 'ciderwife': 2, 'stalls': 3, 'girl': 4, 'juggler': 5, 'crowd': 6}  # which shot wakes whom


# a cut, by way of a dissolve too short to see: on a plain `cut` the engine draws the old shot's first frame once more
CUT = {'transition': 'dissolve', 'transition_seconds': 0.08}


def SEVEN(all_six, loose=True):
    """The green starting again: a wide of the clock, a close shot for each joke, then everyone."""

    from .green import LIFE

    busy = lambda k: dict(frames=LIFE[k]['sequence'], frame_rate=LIFE[k]['frame_rate'])

    def cast(shot):
        def two(name, sheet_, at, wait=0.35, moving=None):
            """Still until their own stroke, then what they were about to do; moving from then on if they have a way to."""
            last = moving or dict(frame=1)
            turned = lambda **kw: fig(sheet_, at, last.get('frame'), **{k: v for k, v in last.items() if k != 'frame'}, **kw)
            if shot < WAKES[name]:
                return [fig(sheet_, at)]
            if shot > WAKES[name]:  # by then they are busy with it
                return [fig(sheet_, at, None, **busy(sheet_))]
            return [fig(sheet_, at, 0, until=wait), turned(delay=wait)]

        woken = lambda name: shot > WAKES[name]
        clap = lambda sheet_, at, wait: (
            [fig(sheet_, at, 0, until=wait), fig(sheet_, at, None, **CHEER, delay=wait)] if shot == 6 else [fig(sheet_, at)]
        )
        L = []
        L += [placed('clock_seven', 0, **({'delay': STROKES[0] - HELD} if shot == 0 else {'until': 2.6} if shot == 6 and DUSK else {}))]
        L += [placed('clock_door_open', 0, **({'delay': 1.3} if shot == 0 else {'until': 2.6} if shot == 6 and DUSK else {}))]
        if shot == 6 and DUSK:
            L.append(placed('clock_door_open_dusk', 0, delay=2.4))
        if shot == 0:
            L.append(fig('cuckoo_perched', (114, 97), None, frame_rate=3, delay=1.4, fade=0.1))
        else:
            L.append(fig('cuckoo_perched', (114, 97), None, frame_rate=3))
        L += [
            *two('ciderwife', 'ciderwife', (184, 157), 0.5),
            *two('stalls', 'chandler', (264, 157), 0.3),
            *two('stalls', 'jamseller', (348, 157), 0.9),
        ]
        L += [placed('cloves_bowl'), fig('wax_slab', (282, 158)), placed('sign_cloves')]
        look = {1: ('idle_side', True), 2: ('idle_side', False), 3: ('idle_grin', False), 4: ('idle_side', False), 5: ('idle_grin', False)}
        if shot == 6:
            L.append(JORY('cheer', (142, 206), frames=[0, 1], frame_rate=2.4))
        else:  # he looks from one to the next as they go
            set_, left = look.get(shot, ('idle', False))
            turn = 1.0 if shot == 1 else None  # to the mayor for his word, and then to us
            L.append(JORY(set_, (142, 206), **({'flip': True} if left else {}), **({'until': turn} if turn else {})))
            if turn:
                L.append(JORY('idle_grin', (142, 206), delay=turn))
        L += two('mayor', 'mayor', (84, 212), 0.4)
        if shot == WAKES['mayor']:
            L.append(fig('clusion', (112, 128), delay=0.45, fade=0.05))
        L += two('girl', 'dandelion_girl', (316, 236), 0.5)
        dim = dict(filter='brightness(0.5) saturate(0.7)')  # and once the lanterns are up, as dark as the grass
        for prop_ in (('ribbon_cut',), ('rosette', (206, 220))) if loose else ():
            put_ = (lambda **kw: fig('rosette', prop_[1], 0, **kw)) if len(prop_) > 1 else (lambda **kw: placed('ribbon_cut', 0, **kw))
            L += [put_(until=2.6), put_(delay=2.4, **dim)] if shot == 6 and DUSK else [put_()]
        if loose:
            L.append(fig('goose_proud', (152, 239), None, frames=[0, 0, 1, 0, 0, 1, 1], frame_rate=2.4, filter='brightness(0.9) sepia(0.06)'))
        else:  # nobody cut her loose: she has her prize where she stands
            L += [fig('goose', (164, 210), None, frames=[0, 0, 1, 0, 1, 1], frame_rate=2.4, filter='brightness(0.9)'), placed('ribbon_lead')]
        ring = shot < 5
        L += [placed('balls_ring')] if ring else []
        L += [placed('ball')] if ring and all_six else []
        if shot == 5:
            fall = lambda sheet_, to, t: [
                placed(sheet_, 0, until=t),
                placed(sheet_, 0, delay=t, until=t + 0.42, fade=0, move={'to': list(G(*to)[:2]), 'seconds': 0.4}),
            ]
            L += [*fall('balls_ring', (237, 188), 0.45), *(fall('ball', (245, 190), 0.55) if all_six else [])]
            L += [fig('juggler', (237, 243), 0, until=0.85), fig('juggler', (237, 243), 2 if all_six else 1, delay=0.85)]
        else:
            L.append(
                fig('juggler', (237, 243), 0)
                if shot < 5
                else fig('juggler', (237, 243), 2) if all_six else fig('juggler', (237, 243), None, **busy('juggler'))
            )
        L += [fig('donkey_bunting', (450, 262), None, frames=[0, 1, 0, 1, 1], frame_rate=2)]
        L += [*clap('farmer', (58, 250), 0.3), *clap('farmwife', (28, 254), 0.55)]
        if shot < 4:
            L.append(placed('seed_clock'))
        elif shot == 4:
            L += [placed('seed_clock', 0, until=0.5), placed('seed_clock', 0, delay=0.5, fade=0.5, move={'to': [1010, 470], 'seconds': 2.4})]
        return L

    seeds = lambda delay: {
        'type': 'particles',
        'kind': 'drift',
        'region': {'x': 640, 'y': 400, 'width': 200, 'height': 200},
        'count': 34,
        'angle': -20,
        'speed': 70,
        'size': [2, 3],
        'color': [255, 244, 210],
        'opacity': 0.9,
        'delay': delay,
    }
    petals = {
        'type': 'particles',
        'kind': 'drift',
        'region': {'x': 20, 'y': 60, 'width': 920, 'height': 500},
        'count': 40,
        'angle': 90,
        'speed': 46,
        'size': [3, 5],
        'color': [246, 190, 120],
        'opacity': 0.75,
        'delay': 0.6,
    }
    warmer = [{'type': 'backdrop', 'image': DUSK, 'from': 0, 'to': 1, 'seconds': 3.0, 'delay': 0.4}] if DUSK else []
    # the shots: how each is framed (from, to), what else it has
    views_ = [
        dict(cam=(CAM(112, 60, 1.5), CAM(112, 44, 2.0)), sounds=sound('cuckoo', 1.5, 0.4)),
        dict(
            cam=(CAM(92, 160, 2.0), CAM(88, 156, 2.2)), sounds=[{'file': 'audio/sfx/mayor_clusion.mp3', 'delay': 0.45, 'volume': 1}]
        ),  # his word is up beside him (sprites/clusion.png)
        dict(cam=(CAM(190, 140, 2.0), CAM(194, 144, 2.3)), sounds=sound('slurp', 0.9, 0.42)),
        dict(cam=(CAM(300, 140, 2.0), CAM(326, 140, 2.0)), sounds=sound('glass', 1.1, 0.5)),
        dict(cam=(CAM(330, 200, 2.0), CAM(348, 194, 1.8)), sounds=sound('rustle', 0.4, 0.4), effects=[seeds(0.4)]),
        dict(cam=(CAM(240, 172, 1.8), CAM(238, 190, 2.0)), sounds=sound('scrabble', 0.8, 0.42)),
        dict(
            cam=(CAM(200, 170, 1.5), CAM(240, 135, 1.0)),
            sounds=sound('crowd', 0.5, 0.55) + sound('goose', 1.4, 0.35) + sound('crowd', 3.0, 0.45),
            effects=[petals, *warmer],
            secs=2.8,
        ),
    ]
    out = [
        {
            'background': 'backgrounds/stopped_fair.webp' if all_six else 'backgrounds/stopped_fair_air.webp',
            **music('seven_film'),
            'music_loop': False,
            'music_volume': 0.46,
            'fade_in': 0.3,
            'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.06, 'x': 0, 'y': -20}, 'seconds': HELD},
            'effects': [
                {
                    'type': 'particles',
                    'kind': 'twinkle',
                    'region': {'x': 40, 'y': 60, 'width': 880, 'height': 460},
                    'count': 16,
                    'color': [255, 246, 210],
                    'size': [2, 3],
                    'opacity': 0.8,
                }
            ],
            'sprites': [
                *([] if all_six else [fig('fair_ball', (x, y + 9.5), 0) for x, y in BALLS[:5]]),  # the sixth is up there only if he gave it back
                *[  # right across, and again every six seconds: the film cuts away after one, the card's loop is six long
                    fig(
                        'pigeon_fly',
                        (-14, 104),
                        None,
                        frame_rate=7,
                        delay=6 * n,
                        until=6 * n + 5.7,
                        fade=0,
                        move={'to': list(G(500, 44)[:2]), 'seconds': 5.6},
                    )
                    for n in range(8)
                ],
            ],
            'sounds': sound('tick_tock', 0.2, 0.5),
            'lines': [],
            'hold': HELD,
            'tail': 0,
            **CUT,
        }
    ]
    # the hand goes over, the great bell swings for the first stroke, and back to the clock for its new cuckoo
    clock = lambda sprites, start, end, cam, **kw: {
        'background': 'backgrounds/green.webp',
        'fade_in': 0,
        'camera': {'from': cam[0], 'to': cam[1], 'seconds': round(end - start, 2)},
        'sprites': sprites,
        'lines': [],
        'hold': round(end - start, 2),
        'tail': 0,
        **CUT,
        **kw,
    }
    still_ = [x for x in cast(0) if x['file'] not in ('sprites/clock_seven.png', 'sprites/clock_door_open.png', 'sprites/cuckoo_perched.png')]
    seven = lambda **kw: placed('clock_seven', 0, **kw)
    BELL = STROKES[0] - 0.12
    out += [
        clock([seven(delay=0.38), *still_], HELD, BELL, (CAM(112, 50, 2.0), CAM(112, 50, 2.2)), sounds=sound('key_in', 0.36, 0.4)),
        clock(
            [
                placed('great_bell', None, frames=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], frame_rate=9),
                fig('pigeon_fly', (372, 28), None, frame_rate=9, delay=0.15, move={'to': list(G(250, -20)[:2]), 'seconds': 0.9}),
            ],
            BELL,
            BACK,
            (CAM(384, 82, 2.4), CAM(384, 86, 2.6)),
            background='backgrounds/loft_nobell.webp',
            effects=[{'type': 'shake', 'amount': 3, 'delay': 0.12, 'until': 0.5}],
        ),
        clock(
            [seven(), placed('clock_door_open', 0, delay=0.12), *still_, fig('cuckoo_perched', (114, 97), None, frame_rate=3, delay=0.2, fade=0.1)],
            BACK,
            STROKES[1],
            (CAM(112, 50, 2.2), CAM(112, 48, 2.4)),
            sounds=sound('cuckoo', 0.3, 0.4),
        ),
    ]
    for i, v in enumerate(views_):
        if i == 0:
            continue
        start, end = (HELD if i == 0 else STROKES[i]), (STROKES[i + 1] if i + 1 < len(STROKES) else FILM_ENDS)
        out.append(
            {
                'background': 'backgrounds/green.webp',
                'fade_in': 0,
                'camera': {'from': v['cam'][0], 'to': v['cam'][1], 'seconds': v.get('secs', round(end - start, 2))},
                'sprites': cast(i),
                'effects': v.get('effects', []),
                'sounds': v.get('sounds', []),
                'lines': v.get('lines', []),
                'hold': round(end - start, 2),
                'tail': 0,
                **CUT,
            }
        )
    out[-1].update(transition='cut')  # no black before the room it was all along
    return out


DUSK = 'backgrounds/green_dusk.webp' if have('backgrounds/green_dusk.webp') else None
CUTSCENES = {f"seven{'_six' if six else ''}{'' if loose else '_tied'}": SEVEN(six, loose) for six in (False, True) for loose in (True, False)}

# back on the green, everybody going: the last words are his, at the tower door, and the card comes up over the fair
BEHIND = [
    SF('seven'),
    VIEW('green', at=G(142, 206)[:2], walk_in=False, sound=None),
    SET_CHAR(sprite_set='cheer', facing='down'),
]  # the room is up behind the film: it ends on it
AFTER = [
    SEQ(
        BEAT(*SHOWS('cheer', "Seven o'clock. Right on time.", 2.2, lock=True), wait=0.5),
        BEAT(WIN_CARD, after_voice=True, wait=1.6),
        locked=True,
    ),
]


def FINALE():
    film = lambda n: IF([F('goose_free')], [CUTSCENE(n, then=AFTER)], [CUTSCENE(f'{n}_tied', then=AFTER)])
    return [*BEHIND, IF([F('ball_returned')], [film('seven_six')], [film('seven')])]
