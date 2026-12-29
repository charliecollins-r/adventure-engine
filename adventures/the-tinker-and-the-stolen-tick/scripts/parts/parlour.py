"""The Witch's Parlour: the one place where time never stopped. Sootkin, the bell jar, the Stillwater."""

from .shared import *

# on her stool his hands come up to the shelf: where it stands so they close on game column x
MANTEL = lambda x: SPOT('mantel', x, 0, 'left', frame=1, floor_y=222)
# the short stool, set down a pace ahead of him and stepped up on: for the cat, and for the Tick on the clock
CAT_UP, CLOCK_UP = MANTEL(134)[:2], G(252, 224)
CAT_AT, CLOCK_AT = (CAT_UP[0] + 52, CAT_UP[1], 'left'), G(278, 226, 'left')
CATCH = (252 - J['jar_up_stool']['hand'][0][0], 224 - J['jar_up_stool']['hand'][0][1] + 6)  # inside the jar's mouth


STOOL_AT = (250, 206)  # where the one stool stands when he isn't on it: by the fire's right side (at first, by its left)
UP_ON = lambda stool, up, from_=None: POSE(  # a boot on the bar and up
    STEP('climb_up', 0.4),
    facing='left',
    then=[
        TRAVERSE(
            [list(from_), list(up)] if from_ else [list(up)],
            0.12,
            'climb_up',
            facing='left',
            route_facing='left',
            from_here=not from_,
            then=[HIDE(stool)],
        )
    ],
)


def SHORT_STOOL(stool, up):
    """The stool set down a pace ahead of him, and up."""
    return POSE(
        STEP('place_stool_low_0', 0.4, HIDE('stool_rest')),
        STEP('place_stool_low_1', 0.35, sound='boot_drop'),
        facing='left',
        then=[SHOW(stool), UP_ON(stool, up)],
    )


def STOOL_AWAY(stool, up, back, set_, *then):
    """Down off it, and back where it stood, before he says a word."""
    return [
        SHOW(stool),
        TRAVERSE(
            [list(up), list(back)],
            0.4,
            'step_off',
            facing='left',
            route_facing='left',
            then=[POSE(STEP(set_, 0.4, HIDE(stool)), facing='left', then=[SHOW('stool_rest'), *then])],
        ),
    ]


JAR_AT, UP_HERE = G(243, 221, 'left'), (215, 201)  # by the hearth, and up on the stool he sets on it
ON_RUG = (208, 234)
CLIMB = [
    TRAVERSE(
        [G(241, 204)],
        0.5,
        'walk',
        facing='left',
        from_here=True,
        then=[
            POSE(
                STEP('place_stool_0', 0.4, HIDE('stool_rest')),
                STEP('place_stool_1', 0.4, sound='boot_drop'),
                facing='left',
                then=[SHOW('stool'), UP_ON('stool', G(*UP_HERE)[:2], G(241, 204)[:2])],
            )
        ],
    )
]
CLIMB_SECS = 1.9
DOWN_THEN = lambda *then: STOOL_AWAY(
    'stool',
    G(*UP_HERE),
    G(241, 204),
    'place_stool_0',
    TRAVERSE([G(241, 204), G(243, 221)], 0.35, 'walk', facing='left', route_facing='left', then=list(then)),
)
# after the cat: he takes it round to the other side of the fire, where the jar is
ROUND = [
    SHOW('stool_cat'),
    TRAVERSE(
        [list(CAT_UP), list(CAT_AT[:2])],
        0.4,
        'step_off',
        facing='left',
        route_facing='left',
        then=[
            POSE(
                STEP('place_stool_low_0', 0.35, HIDE('stool_cat')),
                facing='left',
                then=[
                    TRAVERSE(
                        [list(CAT_AT[:2]), G(276, 212)[:2]],
                        1.3,
                        'walk_stool',
                        facing='right',
                        then=[POSE(STEP('place_stool_low_1', 0.35, sound='boot_drop'), facing='left', then=[SHOW('stool_rest'), FACE_US])],
                    )
                ],
            )
        ],
    ),
]


def LEAVE(*then):
    return [TRAVERSE([G(56, 218), G(52, 206)], 0.6, 'walk', facing='left', fade_out=0.35, hide_at_end=True, then=list(then))]


OUT = LEAVE(VIEW('garden', at=G(372, 214)[:2]))
from .garden import STANDOFF, UNARMED

_STEP = lambda why: TALK(SAY("She'd not look up for me. She'll look up for that ticking."), SAY(why), deeds=[SF('door_warned'), FACE_US])
DOORSTEP = IF(  # what a face would do to her is Absalom's to tell
    [F('lore_mirror')],
    [_STEP("Iron only makes a curse slide off. I'd want it to go home, and there's no face in all this soot.")],
    [_STEP("That's a witch with a grudge out there, and all I've got is a dirty pan. I'd not go out like this.")],
)


def OUT_TO_HER(*then):
    """The pan is bright and she is at the ticking's mercy: a line on the step and straight out, one click for all of it (what to do about her is the player's)."""
    return SEQ(
        BEAT(FACE_US, SAY("She'd not look up for me. She'll look up for that ticking.")),
        BEAT(*LEAVE(VIEW('garden', at=G(373, 208)[:2], walk_in=False), *then), after_voice=True, wait=0.2),
        locked=True,
    )


AGE = SEQ(
    BEAT(*CLIMB),
    BEAT(
        POSE(
            STEP('lift_dome_0', 0.7),
            STEP(
                'lift_dome_1',
                1.0,
                HIDE('bell_jar'),
                SHOW('bell_jar_tilt'),
                SF('roaring'),
                CUE('flash', color=[255, 226, 130]),
                CUE('shake', shake=6),
            ),
            facing='left',
            then=[
                SHOW('stool'),
                TRAVERSE(
                    [G(*UP_HERE), G(241, 204)],
                    0.35,
                    'walk',
                    facing='left',
                    then=[
                        POSE(
                            STEP('aging', 3.9, sound='tick_roar'),
                            facing='left',
                            then=[
                                DIE(
                                    'Old Before His Time',
                                    "A whole kingdom's worth of ticking, all at once. You were twenty. Then you were ninety. Then you were tidy. Not with your ears open. Stop them up with something first.",
                                )
                            ],
                        )
                    ],
                ),
            ],
        ),
        wait=CLIMB_SECS,
    ),
    locked=True,
)
SNATCH = SEQ(
    BEAT(*CLIMB),
    BEAT(
        POSE(
            STEP('lift_dome_0', 1.1, sound='tick_swell'),
            STEP('lift_dome_1', 0.6, CUE('shake', shake=3)),
            facing='left',
            then=DOWN_THEN(  # and only then the gray in his hair, once: on its own clock it caught him half way down and again at the foot
                POSE(
                    STEP('grey', 1.3),
                    facing='left',
                    then=[
                        FACE_US,
                        SAY(
                            "I only touched it, and the noise went through me like a cold spoon. Not with my ears open. Never with my ears open.",
                            lock=True,
                        ),
                    ],
                )
            ),
        ),
        wait=CLIMB_SECS,
    ),
    locked=True,
)
TICK_OUT = [
    *RUN(
        'tick_run',
        (180, 92),
        [(250, 60), (360, 90), (420, 200), (300, 210), (190, 150), (226, 86)],
        3.0,
        facing='right',
        then=[HIDE('tick_run'), SHOW('tick')],
    ),
    *SFX('tick_zip'),
]
WAX_LINE = "A thumb of wax in each ear first."
OUT_IT_GOES, OUT_AT = (
    "Out it all goes, up the chimney.",
    2.3,
)  # to the end of 'chimney'
WAX_OUT = "I take the wax out. Tick, tick, tick, tick. Is that all you are?"  # said with his fingers at his ears
MANTEL_AT = G(196, 128)[:2]
LIFT = SEQ(  # the wax, the dome tipped back and all of it out, then him
    BEAT(POSE(STEP('ears', clip_seconds(WAX_LINE, 0.4), sound='squish'), facing='left'), SAY(WAX_LINE)),
    BEAT(*CLIMB, after_voice=True, wait=0.1),
    BEAT(
        ZOOM(MANTEL_AT, 1.4, 1.0),
        POSE(
            STEP('lift_dome_0', 0.8),
            STEP(
                'lift_dome_1',
                1.4 + OUT_AT,
                HIDE('bell_jar'),
                SHOW('bell_jar_tilt'),
                SF('jar_open'),
                SF('roaring'),
                CUE('flash', color=[255, 226, 130]),
                CUE('shake', shake=4),
                *SFX('tick_roar'),
            ),
            STEP(
                'lift_dome_2',
                0.9,
                HIDE('bell_jar_tilt'),
                SHOW('bell_jar_empty'),
                SF('roaring', 'false'),
                SHOW('evening_up'),
                *TICK_OUT,
                sound='glass',
            ),
            facing='left',
            then=[HIDE('evening_up')]
            + STOOL_AWAY(
                'stool',
                G(*UP_HERE),
                G(241, 204),
                'place_stool_0',
                TRAVERSE(
                    [G(241, 204), G(243, 221)],
                    0.35,
                    'walk',
                    facing='right',
                    then=[POSE(STEP('ears', 1.3), facing='down', then=[FACE_US, SCORE('lift', 2)]), SAY(WAX_OUT)],
                ),
            ),
        ),
        wait=CLIMB_SECS,
    ),
    BEAT(SAY(OUT_IT_GOES), wait=2.2),  # said while it is still going, and the last of it dies on "chimney"
    BEAT(ZOOM(MANTEL_AT, 1, 1.0), after_voice=True),  # the points last: the game saves itself on them, and he must be there to catch
    locked=True,
)
HISS = [PLAY_ANIM('cat', [2, 2, 2], 1.6), *SFX('hiss')]
ONE_SNIFF = "One sniff, and over he goes, all four feet in the air. There's nobody guarding anything now but me."
GOT_YOU = "Got you! In you go, and on with the lid."
# its own line, so a skip of the first never leaves him holding the jar out in silence for the length of the second
GRINNING = "He looks at me through the glass, and he's grinning. I think that's his only face."
NO_CAT = [
    SF('cat_met'),
    *HISS,
    *ADVANCE(
        'cat_tries',
        TALK(
            BY(WITCH, "Sootkin? What is it, precious?"),
            SAY("I stand very still and try to look like a hat stand till she's settled. I'll have to do something about that cat."),
        ),
        TALK(
            BY(WITCH, "Sootkin. If that is a rat, you may play with it. If it is a boy, keep him there."),
            SAY("She's stopped counting. ...No. She's off again. I'll not try that a third time."),
        ),
        SAY("Not with him watching."),
    ),
]

# the wax goes in his ears, so using it on him does what using it on the jar does
jory_parlour = [
    I('use_item', SAY("Not with him watching. He'd wonder what I didn't want to hear."), [NF('cat_happy')], item='wax'),
    I('use_item', SAY("They're clean enough now."), [F('jar_open')], item='wax'),
    I('use_item', LIFT, item='wax'),
]


def stool(id_, at, **kw):
    return who(
        id_,
        'Stool',
        "A tall stool by the fire.",
        at,
        'stool_low',
        [
            I('look', SAY("A stool by the fire, with boot marks on the seat. She's shorter than her shelves.")),
            I('hand', SAY("I'd want it if I'd something to reach up there for.")),
            I('talk', SAY("Evening. No, don't get up.")),
        ],
        size=(52, 110),
        walk_to=False,
        look_range=False,
        layer='floor',
        **kw,
    )


parlour = [
    obj(
        'parlour_out',
        'Way Out',
        "The door, and the garden.",
        *BOX(16, 54, 82, 206),
        [
            I('look', SAY("She's out there with her back to the house, counting. She hasn't looked round once."), [F('witch_counting')]),
            I('look', SAY("There's nobody in the path now but the evening.")),
            *[I(v, OUT_TO_HER(*STANDOFF), [HAS('jar_tick'), F('witch_counting'), HAS('skillet_bright')]) for v in ('move', 'hand')],
            *[
                I(v, [*LEAVE(VIEW('garden', at=G(373, 208)[:2], walk_in=False), *UNARMED)], [HAS('jar_tick'), F('witch_counting'), F('door_warned')])
                for v in ('move', 'hand')
            ],
            *[I(v, DOORSTEP, [HAS('jar_tick'), F('witch_counting')]) for v in ('move', 'hand')],
            *[I(v, OUT) for v in ('move', 'hand')],
            I('talk', SAY("Nobody out there now but a lot of seeds."), [F('witch_gone')]),
            I('talk', SAY("Still counting? ...Still counting.")),
        ],
        color=NAV_COLOR,
        walk_to=G(58, 220, 'left'),
        look_range=False,
        exit_arrow='left',
    ),
    obj(
        'gilt',
        'Gilt Frame',
        "A big gilt frame, hung back to front.",
        *BOX(130, 14, 212, 74),
        [
            I(
                'look',
                [
                    SF('saw_mirrors'),
                    SAY("You'd not nail a painting in with its face to the wall, however bad it was. That's a mirror.", position='bottom'),
                ],
            ),
            I('hand', SAY("Too high, and nailed every inch.")),
            I('use_item', SAY("I'd want a ladder and an hour, and she'd hear every nail."), item='pliers'),
            I('use_item', SAY("One mirror to another's back. They'll not have much to say."), item='skillet_bright'),
            I('talk', SAY("I know what you are, and I shan't tell her I know.")),
        ],
        walk_to=G(176, 222, 'up'),
        look_range=False,
    ),
    obj(
        'mirrors',
        'Nailed Mirrors',
        "Three mirrors, nailed up back to front.",
        *BOX(256, 40, 356, 94),
        [
            I(
                'look',
                [
                    SF('saw_mirrors'),
                    SAY(
                        "Three mirrors, nailed to the wall back to front. She'll have the frames in the house, but not the faces.", position='bottom'
                    ),
                ],
            ),
            *[
                x
                for v, it in (('hand', None), ('use_item', 'pliers'))
                for x in (
                    I(
                        v,
                        SAY(
                            "Nailed at every corner. That's a lot of nails for somebody who isn't bothered. Still, anything'll do for a mirror, if it takes a shine."
                        ),
                        [F('lore_mirror'), NHAS('skillet_bright')],
                        item=it,
                    ),
                    I(v, SAY("That's twelve nails to a mirror, from somebody who'd tell you she isn't bothered."), item=it),
                )
            ],
            I('talk', SAY("What did you say to her, the last time she asked?")),
        ],
        walk_to=G(306, 236, 'up'),
        look_range=False,
    ),
    obj(
        'fireplace',
        'Fireplace',
        "A bright fire in a brick hearth.",
        *BOX(134, 118, 212, 210),
        [
            I('look', SAY("I'd forgotten how much a fire moves about.")),
            I('hand', SAY("Oh, that's nice. I'd stop here all night if I thought there was going to be one.")),
            I('talk', SAY("Crackle, it says.")),
            I(
                'use_item',
                [
                    POSE(
                        STEP(POUR, 0.7),
                        STEP(POUR, 0.7, {'type': 'transform_item', 'item': 'jar_seeds', 'into': 'jar'}, sound='fizz'),
                        facing='left',
                        then=[FACE_US, SAY("Up the chimney they go, all in gold, and I've my jar back.")],
                    )
                ],
                item='jar_seeds',
            ),
            I('use_item', SAY("A fire's how it got like this."), item='skillet'),
        ],
        walk_to=G(222, 222, 'left'),
        look_range=False,
    ),
    still('fire', 'Fire', 'fire', layer='floor'),
    obj(
        'pail',
        'Ash Pail',
        "A tin pail of ash and a scrubbing brush.",
        *BOX(82, 164, 136, 210),
        [
            I('look', SAY("A pail of ash, good and gritty. You could scour a pan with that."), [F('door_warned'), HAS('skillet'), NHAS('sand')]),
            I('look', SAY("A pail of ash and a scrubbing brush. Gran had the same. I was what it was for.")),
            I('hand', SAY("A handful of that, on the pan."), [F('door_warned'), HAS('skillet'), NHAS('sand')]),
            I('hand', SAY("I've cleaned enough hearths to leave this one alone.")),
            I('talk', SAY("Not yet, thank you, I tell it.")),
            I(
                'use_item',
                [
                    POSE(
                        STEP('scour', 2.4, sound='scour'),
                        STEP('scour_bright', 1.4, REM('skillet'), ADD('skillet_bright'), SCORE('skillet', 3), sound='scour'),
                        facing='right',
                        then=SHOWS(
                            'show_pan',
                            "Ash and elbow. Gran used to say you could see your face in this pan. You can. It's got soot on it, but it's mine.",
                        ),
                    )
                ],
                item='skillet',
            ),
        ],
        walk_to=G(98, 226, 'up'),
    ),
    obj(
        'clock',
        'Mantel Clock',
        "A small wooden clock on the mantel, ticking.",
        *BOX(212, 80, 240, 108),
        [
            I(
                'look',
                SAY("It's going! Every clock in the kingdom's stopped but hers, so she's kept a bit of time back for herself.", position='bottom'),
            ),
            I('hand', SAY("It keeps good time, and I'll leave it to.")),
            I('talk', SAY("It says something, but the big jar talks right over it.")),
            I('use_item', SAY("Wrong clock. This key'd go in at the front of it and out at the back."), item='winding_key'),
        ],
        walk_to=G(236, 224, 'left'),
    ),
    who(
        'cat',
        'Sootkin',
        "A black cat on the mantel, watching.",
        (140, 109),
        'sootkin',
        [
            I(
                'look',
                SAY(
                    "A cat as black as a boot, lying along the mantel right by that jar. He hasn't blinked since I came in, and it's not because he's stopped.",
                    position='bottom',
                ),
            ),
            I('hand', NO_CAT),
            I('talk', [SAY("I say puss, puss, as nicely as I know how, and he looks at me as if I'd come about the drains."), *HISS]),
            I(
                'use_item',
                [
                    SEQ(
                        BEAT(UP_ON('stool_cat', CAT_UP)),  # it stands there already
                        BEAT(
                            POSE(
                                STEP(
                                    'mantel',
                                    1.7,
                                    REM('catmint'),
                                    HIDE('cat'),
                                    SHOW('cat_happy'),
                                    SF('cat_happy'),
                                    SCORE('cat', 2),
                                    *SFX('purr'),
                                    SAY(ONE_SNIFF),
                                    at_frame=1,
                                ),
                                facing='left',
                                then=ROUND,
                            ),
                            wait=0.6,
                        ),
                        locked=True,
                    )
                ],
                item='catmint',
            ),
            I('use_item', [SAY("Wax a cat? I've got ears to keep."), *HISS], item='wax'),
            I('use_item', SAY("He watches it go by. He knows somebody who'd run after that, and he thinks less of him."), item='ball'),
            I('use_item', SAY("They look at each other for a while, and I think the mandrake lost."), item='mandrake'),
        ],
        size=(80, 70),
        sprite_kw={'sequence': [0, 0, 0, 0, 1, 0, 0], 'frame_rate': 1.2, 'hit_min': 50},
        walk_to=CAT_AT,
        look_range=False,
        fallbacks={
            'use_item': [
                {'text': "He looks at it until I put it away.", 'react': {'frames': [1, 0], 'fps': 2}},
                "He's been told not to take things from strangers, and he's had that one off by heart.",
                "His tail says no.",
            ]
        },
    ),
    who(
        'cat_happy',
        'Sootkin',
        "Sootkin, upside down and purring.",
        (140, 109),
        'sootkin',
        [
            I('look', SAY("Upside down, eyes shut, with a sprig of catmint on his nose. If she asks, he saw nothing.")),
            I(
                'hand',
                [
                    PLAY_ANIM('cat_happy', [3, 4, 3, 4, 3, 4], 5),
                    *SFX('purr'),
                    SAY("That stomach's asking to be tickled. I expect it's how he gets the rats."),
                ],
            ),
            I('talk', SAY("I never saw you, and you never saw me.")),
        ],
        size=(80, 60),
        visible=False,
        sprite_kw={'sequence': [3, 3, 4, 4], 'frame_rate': 1.4, 'hit_min': 46},
        walk_to=CAT_AT,
        look_range=False,
        fallbacks={
            'use_item': [
                "He couldn't hold it. All four feet are busy being in the air.",
                "He purrs at it. He'd purr at a brick.",
                "I think he's asleep. I think he's asleep and enjoying it.",
            ]
        },
    ),
    who(
        'bell_jar',
        'Bell Jar',
        "A glass bell jar with something bright rushing round inside it.",
        (189, 109),
        'bell_jar',
        [
            I(
                'look',
                SAY(
                    "There he is. A bright little spark going round and round the glass, and a roar coming off it like hail on a tin roof. That's a whole kingdom's evening in there.",
                    position='bottom',
                ),
            ),
            I('hand', NO_CAT, [NF('cat_happy')]),
            *WARNED('jar_warned', [SNATCH], [AGE], when=[F('cat_happy')], verb='hand'),
            I('talk', SAY("Hold on, small friend. Your sister sent me. He goes faster."), [F('met_tock')]),
            I('talk', SAY("Hold on, small friend. I don't know what you are, but I'd say you were wanted somewhere. He goes faster.")),
            I('use_item', NO_CAT, [NF('cat_happy')], item='wax'),
            I('use_item', LIFT, item='wax'),
            I('use_item', SAY("I've to get him out of her jar before he can go in mine."), item='jar'),
            I('use_item', SAY("If I cracked the glass it'd all come out at once, and I'd be standing next to it."), item='pliers'),
        ],
        size=(54, 90),
        sprite_kw={'hit_min': 50, 'filter': 'none'},
        walk_to=JAR_AT,
        look_range=False,
    ),
    who(
        'bell_jar_empty',
        'Empty Bell Jar',
        "The bell jar, empty.",
        (189, 109),
        'bell_jar_empty',
        [
            I('look', SAY("It's still ringing a bit, if you put your ear to it.")),
            I('hand', SAY("Nothing in it now but fingermarks, and they're mine.")),
            I('talk', SAY("Nobody in.")),
        ],
        size=(54, 90),
        visible=False,
        sprite_kw={'hit_min': 40},
        walk_to=G(228, 224, 'left'),
        look_range=False,
    ),
    still(
        'evening_stream', 'The evening', 'evening_stream', visible_when=[F('roaring')], layer='front', filter='none'
    ),  # all of it, off the shelf and up the flue
    still('evening_up', 'The evening', 'evening_up', visible=False, layer='front', filter='none', loop=False),
    still('bell_jar_tilt', 'Bell Jar', 'bell_jar_tilt', visible=False, filter='none'),
    stool('stool_cat', (CAT_UP[0] / 2, CAT_UP[1] * 3 / 8)),
    stool('stool_rest', STOOL_AT, visible=False),
    still('stool_clock', 'Stool', 'stool_low', at=(252, 224), visible=False, layer='floor'),
    still('stool', 'Stool', 'stool_high', at=UP_HERE, visible=False),
    still('tick_run', 'The Tick', 'tick', at=(189, 100), visible=False, layer='front', filter='none'),
    who(
        'tick',
        'The Tick',
        "The Tick, dancing on top of the mantel clock.",
        (226, 86),
        'tick',
        [
            I(
                'look',
                SAY(
                    "He's no bigger than an apple, all brass and legs, and he's dancing on that clock because it's the only thing in the room that can keep up."
                ),
            ),
            I(
                'hand',
                [
                    REACH(
                        'left',
                        SAY("He's through my fingers and back again before I've shut them. I need something with a lid."),
                        set_='pluck',
                        sound='tick_zip',
                    ),
                    PLAY_ANIM('tick', [0, 1, 0, 1, 0, 1], 9),
                ],
            ),
            I('talk', SAY("Your sister wants you. He stops. For one tick. Then he's off again, twice as fast."), [F('met_tock')]),
            I('talk', SAY("Come on, you. There's a clock somewhere with nothing in it. He stops. For one tick. Then he's off again.")),
            I(
                'use_item',
                [
                    SEQ(
                        BEAT(SHORT_STOOL('stool_clock', CLOCK_UP)),
                        BEAT(
                            POSE(
                                STEP('jar_up_stool', 0.7),
                                STEP(
                                    'jar_up_stool',
                                    0.85,
                                    MOVE_OBJ('tick', [G(231, 70)[:2], G(CATCH[0], 72)[:2], G(*CATCH)[:2]], 0.75),
                                    sound='tick_zip',
                                ),
                                STEP('jar_in_stool', 0.4, HIDE('tick')),
                                STEP(
                                    'jar_on_stool',
                                    2.2,
                                    {'type': 'transform_item', 'item': 'jar', 'into': 'jar_tick'},
                                    SF('have_tick'),
                                    SCORE('tick', 1),
                                    SAY(GOT_YOU),
                                    sound='cork',
                                ),
                                facing='left',
                                then=[
                                    SHOW('stool_clock'),
                                    TRAVERSE(  # down the near side of it and on to the rug, clear of the cauldron's light, with him in both arms
                                        [list(CLOCK_UP), G(236, 230)[:2], G(*ON_RUG)[:2]],
                                        1.0,
                                        'walk_jar',
                                        facing='left',
                                        route_facing='left',
                                        then=[
                                            ZOOM(G(ON_RUG[0] - 12, ON_RUG[1] - 58)[:2], 1.4, 1.1),
                                            POSE(
                                                STEP('show_tick_m', clip_seconds(GRINNING, 0.9)),
                                                facing='down',
                                                holds=True,
                                                then=[ZOOM(G(ON_RUG[0] - 12, ON_RUG[1] - 58)[:2], 1, 0.9)],
                                            ),
                                            SAY(GRINNING),
                                        ],
                                    ),
                                ],
                            ),
                            wait=1.3,
                        ),
                        locked=True,
                    )
                ],
                item='jar',
            ),
            I('use_item', SAY("He can't go in on top of all that dandelion. I'll tip it out first. There's a good fire."), item='jar_seeds'),
            I('use_item', SAY("He'd be round the ball and off it before it landed."), item='ball'),
            I('use_item', SAY("I'm not pliering a person."), item='pliers'),
        ],
        size=(40, 50),
        visible=False,
        sprite_kw={'hit_min': 52, 'filter': 'none', 'frame_rate': 8},
        walk_to=CLOCK_AT,
        look_range=False,
    ),
    obj(
        'cauldron',
        'Cauldron',
        "A cauldron of something green and very still, with a tag on it.",
        *BOX(260, 118, 324, 216),
        [
            I(
                'look',
                [
                    SF('read_stillwater'),
                    CLOSEUP('closeups/label_stillwater.png'),
                    SAY("\"Stillwater. One sip stops a body.\" I'll say this for her, she labels things.", position='bottom'),
                ],
            ),
            *WARNED(
                'sip_warned',
                [
                    SEQ(
                        BEAT(POSE(STEP('lift', 0.8, sound='bubble'), STEP('startle', 0.7), facing='right')),
                        BEAT(FACE_US, SAY("One sniff, and my eyelids start coming down like shutters. That's near enough."), wait=1.5),
                        locked=True,
                    )
                ],
                [
                    SEQ(
                        BEAT(
                            SAY("Well. Just a drop."),
                            POSE(
                                STEP('sip', 2.0, sound='slurp'),
                                STEP('stone', 2.6, CUE('flash', color=[170, 230, 190]), sound='freeze'),
                                facing='down',
                                then=[
                                    DIE(
                                        "A Moment's Refreshment",
                                        "\"The Tinker, Thirsty.\" Artist unknown. Pigeons have since given it mixed reviews. The label said one sip, and the label was right. Do leave the green ones alone.",
                                    )
                                ],
                            ),
                        ),
                        locked=True,
                    )
                ],
                verb='hand',
            ),
            I('talk', SAY("Hubble, I tell it, and it does the other half.")),
            I('use_item', SAY("I'd never get the smell of stopped out of it."), item='jar'),
            I('use_item', SAY("That pan's for my face, not my supper."), item='skillet_bright'),
            I('use_item', SAY("I'd have a pan that never burns, and never does anything else."), item='skillet'),
        ],
        walk_to=G(252, 226, 'right'),
        look_range=340,
    ),
    still('bubbles', 'Bubbles', 'cauldron_bubbles', layer='floor'),
    obj(
        'armchair',
        'Armchair',
        "A high-backed plum armchair.",
        *BOX(332, 116, 424, 228),
        [
            I('look', SAY("The cushion's still warm, and there's a dent in it three hundred years deep.")),
            I('hand', SAY("I'll stand. I've read stories.")),
            I('talk', SAY("Is this one taken?")),
        ],
        walk_to=G(348, 246, 'up'),
        look_range=False,
    ),
    obj(
        'knitting',
        'Knitting',
        "Green knitting, thrown down over the chair.",
        *BOX(350, 152, 408, 240),
        [
            I('look', SAY("Four sleeves, and she's casting on a fifth. I don't want to meet whoever that's for.")),
            I('hand', SAY("I'd only drop a stitch, and somewhere she'd feel it.")),
            I('talk', SAY("Knit one, hex one.")),
            I('use_item', SAY("One snip and she'd be all winter finding where it went wrong."), item='snips'),
        ],
        walk_to=G(348, 246, 'up'),
    ),
    obj(
        'wool',
        'Wool Basket',
        "A basket of wool on a stool.",
        *BOX(402, 170, 452, 244),
        [
            I('look', SAY("Green wool, a great deal of it, and one ball of grey. The grey's for the serious jumpers, I expect.")),
            I('hand', REACH('right', SAY("Soft as anything. I put it back how it was. I hope that's how it was."), set_='lift', seconds=1.3)),
            I('talk', SAY("I tell the wool I'm sorry for its trouble.")),
        ],
        walk_to=SPOT('lift', 414, 0, 'right', floor_y=256),
    ),
    obj(
        'dresser',
        'Dresser',
        "A dresser of plates and labelled bottles.",
        *BOX(424, 22, 480, 166),
        [
            I('look', SAY("\"Eyes, newt.\" \"Eyes, other.\" \"Marmalade.\" I'd not trust the marmalade.")),
            I('hand', SAY("My rule about bottles in witches' houses is no.")),
            I('talk', SAY("Evening, marmalade.")),
        ],
        walk_to=G(430, 256, 'up'),
        look_range=260,
    ),
    obj(
        'rug',
        'Rug',
        "A braided rug.",
        *BOX(150, 226, 330, 268),
        [
            I('look', SAY("Somebody's braided that out of eleven old coats, and I don't think she asked for them.")),
            I('hand', SAY("Nothing under it but floor.")),
            I('talk', SAY("You must be tired.")),
        ],
        walk_to=G(240, 238, 'down'),
        look_range=False,
    ),
]
parlour_hints = [
    H("The glass jar on the mantel. That's him. There's a cat on guard, though.", nudge="I can hear him from here. So could anybody."),
    H(
        "That cat wants catmint. There's a bed of it outside, and it'll need snipping.",
        [NF('cat_happy'), NHAS('catmint')],
        nudge="There was a label outside with his name on it.",
    ),
    H(
        "That cat wants catmint. There's a bed of it outside, and it'll need snipping.",
        [NF('cat_happy'), NHAS('catmint'), F('lore_cat')],
        nudge="He'd sell his soul, Absalom said. Did.",
    ),
    H("The catmint, for Sootkin.", [HAS('catmint'), NF('cat_happy')], nudge="I've something in my pocket he isn't allowed."),
    H(
        "Not with my ears open. There's a slab of beeswax on the chandler's stall, back at the fair.",
        [F('cat_happy'), NHAS('wax'), NF('jar_open')],
        nudge="Tock warned me about that jar. What stops an ear?",
    ),
    H("Wax in my ears, and then the jar.", [F('cat_happy'), HAS('wax'), NF('jar_open')], nudge="Don't open her jar with your ears open."),
    H("The jam jar, over the Tick, and on with the lid.", [F('jar_open'), NF('have_tick')], nudge="Something with a lid. He's quick."),
    H(
        "I want that pan bright before I go out there. Sand would do it, or anything gritty.",
        [F('have_tick'), HAS('skillet')],
        nudge="She'll look up for the ticking. What'll she see?",
    ),
    H("Out of the door, with the pan where I can reach it.", [F('have_tick'), HAS('skillet_bright')], nudge="I'm as ready as I'm going to be."),
    H("Nothing else in here is mine. Out, over the bridge, and home.", [F('witch_gone')], nudge="I've what I came for, and a door that's open."),
    *HE_IS_HOME("Home"),
]
