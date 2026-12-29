"""The Bell Loft: the view, the magpie's trade, the rotten beam."""

from .shared import *

BEAM = [(258, 214), (290, 214), (318, 211)]


def out_of_his_way(*then):
    """Glint, sat on the end of the boards with her tooth once they have traded, is off to her nest as he comes along them."""
    up = MOVE_OBJ('glint_gold', [G(330, 178)[:2], G(384, 158)[:2], G(424, 166)[:2]], 0.7, facing='left', then=list(then))
    return IF(
        [HAS('winding_key')],
        [HIDE('glint_near'), MOVE_OBJ('glint_gold', [G(286, 209)[:2]], 0, facing='right'), SHOW('glint_gold'), *SFX('wings'), up],
    )


BACK_DOWN = MOVE_OBJ(
    'glint_gold',
    [G(424, 158)[:2], G(424, 166)[:2], G(424, 159)[:2], G(360, 170)[:2], G(286, 209)[:2]],
    2.4,
    facing='right',
    then=[HIDE('glint_gold'), SHOW('glint_near')],
)
WARN = SEQ(
    BEAT(TRAVERSE([G(240, 220), G(284, 214)], 0.8, 'walk', facing='right'), *SFX('beam_creak'), out_of_his_way(BACK_DOWN)),
    BEAT(POSE(STEP('startle', 0.9, CUE('shake', shake=2)), facing='right'), wait=0.85),
    BEAT(TRAVERSE([G(284, 214), G(238, 222)], 0.7, 'walk', facing='right'), wait=1.0),
    BEAT(FACE_US, SAY("No. No, it's fine where it is."), wait=0.8),
    locked=True,
)
FALL = SEQ(
    BEAT(TRAVERSE([G(240, 220), G(290, 214), G(344, 210)], 1.7, 'walk', facing='right'), *SFX('beam_creak'), out_of_his_way()),
    BEAT(POSE(STEP('tip', 0.8), facing='right'), wait=1.5),
    BEAT(
        SHOW('beam_gone'),
        SHOW('beam_piece'),
        *SFX('beam_snap'),
        CUE('shake', shake=5),
        SF('falling'),  # he and it go down behind the broken boards (view.foreground)
        MOVE_OBJ('beam_piece', [G(360, 420)], 0.9, hide_at_end=True),
        TRAVERSE([G(346, 212), G(356, 250), G(360, 380)], 1.0, 'fall', facing='right', hide_at_end=True),
        wait=0.8
    ),
    BEAT(*SFX('far_thud'), CUE('shake', shake=3), wait=0.75),  # he is gone under the boards, and the card has him still going
    BEAT(
        DIE(
            'Ding, Dong, Down',
            "The beam had been up there two hundred years and had only been waiting to be asked. You went down past the great bell, which, being stopped, did not even ring. Next time, let the magpie come to you.",
        )
    ),
    locked=True,
)

BITE_IT = "Is that... is it... bite it. Bite it! Chack! GOLD!"
# his palm (offer_tooth's hand point from where he stands), and where she hangs in the air with her beak at it
PALM = (238 + J['offer_tooth']['hand'][0][0], 222 - J['offer_tooth']['hand'][0][1])
BEAK = (PALM[0] + 22, PALM[1] + 19)  # held in the air on her wings, the tip of her beak over it
TAKE_IT = "There. Take it. Nasty heavy brassy thing. I never liked it."
TRADE = SEQ(
    BEAT(POSE(STEP('offer_tooth', clip_seconds(BITE_IT)), facing='right', holds=True), BY(MAGPIE, BITE_IT)),
    BEAT(
        HIDE('glint'),
        SHOW('glint_key'),
        MOVE_OBJ(
            'glint_key',
            [G(380, 150), G(316, 150), G(*BEAK)],
            1.3,
            facing='right',  # as she is drawn: beak first, to the left
            then=[
                POSE(
                    # his hand out all through her line, and the two things change hands on "Take it"
                    STEP('offer_tooth', 0.7),
                    STEP('offer_key', 0.8, REM('gold_tooth'), ADD('winding_key'), HIDE('glint_key'), SHOW('glint_gold'), sound='key_in'),
                    STEP(
                        'offer_key',
                        max(1.0, clip_seconds(TAKE_IT) - 1.5),
                        MOVE_OBJ(
                            'glint_gold', [G(286, 196)[:2], G(286, 211)[:2]], 0.7, facing='right', then=[HIDE('glint_gold'), SHOW('glint_near')]
                        ),
                    ),
                    facing='right',
                    then=SHOWS('show_key', "The winding key, beak marks and all."),
                ),
                BY(MAGPIE, TAKE_IT),
            ],
        ),
        POSE(STEP('offer_tooth', 1.4), facing='right'),  # his hand never comes down till she has it
        *SFX('wings'),
        after_voice=True
    ),
    locked=True,
)

GLINT_ASK = DLG(
    '"Chack. Well? Has it got anything? Has it got anything GOOD?"',
    [
        CH(
            '"That\'s the winding key you\'ve got there."',
            [BY(MAGPIE, "Mine. Found it. It was in a clock, and the clock wasn't using it. Finders, chack, keepers.")],
            words="That's the winding key you've got there.",
        ),
        CH(
            '"I\'ll swap you a brass button."',
            [BY(MAGPIE, "Brass! It offers me brass! I've a nest full of brass. I sit on brass.")],
            words="I'll swap you a brass button.",
        ),
        CH(
            '"Why don\'t I come over and fetch it?"',
            [BY(MAGPIE, "On that beam? In those boots? No, no. I come to you. You do not come to me. It's quicker than you coming down again.")],
            words="Why don't I come over and fetch it?",
        ),
        CH(
            '"I\'ve got something gold."',
            [BY(MAGPIE, "Where? Where? In your hand! Hold it up! Hold it up where I can see it!")],
            [HAS('gold_tooth')],
            words="I've got something gold.",
        ),
        CH(
            '"Where would a tinker get gold?"',
            [BY(MAGPIE, "There's a big green mouth under the bridge with one good tooth in it. I've looked. He closed it.")],
            [NHAS('gold_tooth')],
            words="Where would a tinker get gold?",
        ),
    ],
    return_=True,
    speaker=MAGPIE,
    leave_label='"I\'ll see what I can find."',
)

# the ladder, on screen both ways: over the hatch's side, then down behind its front rim (RIM, cut from the painting while he climbs)
BOARDS = [(150, 230), (320, 230), (320, 238), (328, 243), (334, 256), (341, 270), (150, 270)]  # the broken edge of the floor
RIM = [(22, 230), (122, 230), (127, 227), (157, 197), (168, 197), (168, 270), (0, 270), (0, 238)]  # its front, and up its right-hand side
LADDER = [(370, 60), (373, 88), (379, 140), (385, 190), (389, 212)]  # the tower's end of it, from the top
DOWN = [
    TRAVERSE(
        [G(168, 232), G(142, 222), G(113, 226)],
        0.8,
        'walk',
        facing='up',
        then=[
            SF('climbing'),
            *SFX('ladder'),
            TRAVERSE(
                [G(109, 228), G(106, 240), G(89, 330)],
                1.7,
                'climb_lean',
                facing='up',
                hide_at_end=True,
                then=[
                    SF('climbing', 'false'),
                    VIEW('tower', at=G(389, 214)[:2], walk_in=False),
                    *SFX('ladder'),
                    TRAVERSE([G(*p) for p in LADDER], 2.0, 'climb', facing='up'),
                ],
            ),
        ],
    )
]
UP = [
    TRAVERSE(
        [G(*p) for p in reversed(LADDER)],
        2.0,
        'climb',
        facing='up',
        fade_out=0.3,
        hide_at_end=True,
        then=[
            VIEW('loft', at=G(172, 230)[:2], walk_in=False),
            SF('climbing'),
            *SFX('ladder'),
            TRAVERSE(
                [G(89, 330), G(106, 240)],  # as the ladder leans; and no higher, or his fists run out of rail
                1.55,
                'climb_lean',
                facing='up',
                then=[SF('climbing', 'false'), TRAVERSE([G(116, 228), G(142, 222), G(172, 230)], 0.8, 'walk', facing='right')],
            ),
        ],
    ),
    *SFX('ladder'),
]
loft = [
    still('rail_tops', 'Ladder', 'rail_tops', layer='floor'),
    obj(
        'hatch',
        'Ladder Down',
        "The hatch, and the ladder down to the works.",
        *BOX(24, 182, 164, 238),
        [
            I('look', SAY("Down the ladder to the works. It's further than it was coming up. It always is.")),
            *[I(v, DOWN) for v in ('move', 'hand')],
            I('talk', SAY("Coming down!")),
        ],
        color=NAV_COLOR,
        walk_to=G(168, 236, 'left'),
        look_range=False,
        exit_arrow='down'
    ),
    obj(
        'louvres',
        'Louvres',
        "Slats, with the sunset cut into slices.",
        *BOX(20, 18, 74, 176),
        [
            I(
                'look',
                SAY("The whole evening, in slices. I can hear a goose down there, putting somebody right."),
                [F('goose_free'), NF('seeds_down')],
            ),
            I('look', SAY("The whole evening, in slices, and not a sound out of any of them.")),
            I('hand', SAY("They don't open. They just let the bells out.")),
            I('talk', SAY("Halloo down there! ...They'd wave if they could.")),
        ],
        walk_to=G(176, 232, 'left'),
        look_range=False
    ),
    obj(
        'glass',
        'Clock Face',
        "The back of the Great Clock's glass face, with the sunset through it.",
        *BOX(168, 28, 312, 174),
        [
            I(
                'look',
                [
                    SF('saw_view'),
                    IF(
                        [F('witch_gone')],
                        [
                            SAY(
                                "The big hand, one hair short of the top. Out past the bell there's the fen, and one small bird going round and round it, complaining."
                            )
                        ],
                        [
                            SAY(
                                "The big hand, one hair short of the top. Out past the bell I can see the fen, and one thread of green smoke. It's the only thing out there that's moving."
                            )
                        ],
                    ),
                ],
            ),
            I(
                'hand',
                REACH(
                    'right',
                    SAY("I lean on the minute hand. It'd be cheating, and it doesn't budge. It isn't stuck. It just hasn't been told."),
                    set_='pluck',
                ),
            ),
            I('use_item', SAY("The hands are up here. The winding's done downstairs."), item='winding_key'),
            I('talk', SAY("They say a stopped clock's right twice a day. They never tried to catch a coach by one.")),
        ],
        walk_to=SPOT('pluck', 239, 0, 'right', floor_y=198),  # his fist round the end of the minute hand's tail, the rest of it showing above
        look_range=False
    ),
    obj(
        'great_bell',
        'Great Bell',
        "The great bell, green at the edges.",
        *BOX(334, 54, 428, 144),
        [
            I('look', SAY("The seven o'clock bell. Two tons of bronze, holding its breath.")),
            I('hand', SAY("Out of reach, over a very great deal of nothing.")),
            I('talk', SAY("Dong? No. Suit yourself.")),
        ],
        walk_to=G(240, 226, 'right'),
        look_range=False
    ),
    who(
        'pigeons',
        'Pigeon',
        "A pigeon on the bell's yoke.",
        (372, 22),
        'pigeon',
        [
            I('look', SAY("A pigeon, up on the yoke, looking down at a long drop with no interest at all. That's wings for you.")),
            I('hand', [SAY("Not for all the tea in the tin."), PLAY_ANIM('pigeons', [1, 0, 1, 0], 4), *SFX('pigeon')], in_place=True),
            I('talk', [SAY("Coo. It says \"coo\" back, and I feel I've let myself down."), *SFX('pigeon')]),
        ],
        size=(30, 30),
        sprite_kw={'hit_min': 36, 'sequence': IDLE_SEQ['pigeon']},
        walk_to=False,
        look_range=False,
    ),
    obj(
        'beam',
        'Rotten Beam',
        "A grey old beam out across the shaft.",
        *BOX(268, 200, 404, 226),
        [
            I(
                'look',
                SAY("A beam out over the drop to that nest, and more worm in it than wood. I can see the floor through it. It's a long way down."),
            ),
            *WARNED('beam_warned', [WARN], [FALL], verb='move'),
            *WARNED('beam_warned', [WARN], [FALL], verb='hand'),
            I('talk', [SAY("How long have you been up here? It creaks. I didn't touch it."), *SFX('beam_creak')]),
            I('use_item', SAY("You could stop up every hole in it with wax. Then you'd have a beam made of wax."), item='wax'),
        ],
        walk_to=G(240, 220, 'right'),
        look_range=False
    ),
    obj(
        'nest',
        'Nest',
        "A nest stuck all over with spoons and buttons.",
        *BOX(412, 172, 472, 210),
        [
            I('look', SAY("Spoons, buttons, a thimble, somebody's best buckle. It's my cart, with an egg in it.")),
            I('hand', SAY("It's at the wrong end of a very bad beam.")),
            I('talk', SAY("Nice place.")),
        ],
        walk_to=G(240, 226, 'right'),
        look_range=False
    ),
    who(
        'glint',
        'Magpie',
        "A magpie with a very bright eye.",
        (430, 178),
        'magpie',
        [
            I(
                'look',
                SAY("A magpie on a nest of other people's cutlery. She's sitting on something brass, as long as my hand, with a clover on the end."),
            ),
            I(
                'hand',
                [
                    REACH('right', SAY("She's over there, and I'm over here, and between us there's a hole with a bell in it.")),
                    PLAY_ANIM('glint', [1, 0, 1, 0], 4),
                ],
            ),
            I('talk', GLINT_ASK, [F('met_glint')]),
            I(
                'talk',
                [
                    SF('met_glint'),
                    TALK(
                        BY(MAGPIE, "Chack! Who's that? What's that? Is it shiny?"),
                        SAY("It's Jory Kettle. Parts of me are shiny."),
                        BY(
                            MAGPIE,
                            "Pots. Tin. Common. I'm Glint, and I've a key, and it's mine, and you can't have it. Unless. Have you any gold? Only gold. I have standards.",
                        ),
                    ),
                ],
            ),
            I('use_item', [SCORE('key', 4), SF('met_glint'), TRADE], item='gold_tooth'),
            I('use_item', BY(MAGPIE, "Red. Round. Not gold. What does it do? Nothing? Chack."), item='ball'),
            I('use_item', BY(MAGPIE, "It's a big dirty pan! I can see it from here!"), item='skillet'),
            I('use_item', BY(MAGPIE, "Ooh. Ooh! ...No. It's iron underneath. I can smell iron. Nearly had me, chack."), item='skillet_bright'),
            I('use_item', BY(MAGPIE, "Sparkly! Sparkly! ...It's sand. You've brought me sand."), item='sand'),
            I('use_item', BY(MAGPIE, "Shiny! Alive, though. I don't keep things that answer back."), item='jar_tick'),
        ],
        size=(50, 50),
        sprite_kw={'speaker': MAGPIE, 'talk': talk_sheet('magpie'), 'sequence': [0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 0], 'frame_rate': 3, 'hit_min': 48},
        walk_to=G(240, 226, 'right'),
        look_range=False,
        talk_range=False,
        fallbacks={
            'use_item': [
                {'text': "She's looked away before I've got it all the way out of my pocket.", 'react': {'frames': [1, 0, 1], 'fps': 5}},
                "She looks at it with one eye, then the other, to be fair. No.",
                "Her beak goes up. It isn't gold.",
            ]
        },
    ),
    who(
        'glint_key',
        'Magpie',
        "Glint, with the key in her beak.",
        (430, 184),
        'magpie_fly_key',
        [I('look', SAY("She's got it. She's bringing it."))],
        size=(50, 50),
        visible=False,
        sprite_kw={'speaker': MAGPIE},
        walk_to=False,
    ),
    still('glint_gold', 'Glint', 'magpie_fly_tooth', at=BEAK, visible=False, layer='front', speaker=MAGPIE),
    who(
        'glint_near',
        'Glint',
        "Glint, admiring a tooth.",
        (286, 208),
        'magpie_tooth',
        [
            I(
                'look',
                SAY(
                    "Glint, sat on the boards with a troll's tooth, turning it to the light. I've never seen anybody so happy with somebody else's dentistry."
                ),
            ),
            I('hand', [REACH('right', SAY("She moves the tooth to her other side.")), PLAY_ANIM('glint_near', [1, 0, 1, 0], 4)]),
            I(
                'talk',
                ADVANCE(
                    'glint_after',
                    BY(
                        MAGPIE,
                        "It's warm. It's gold right through. I'm going to put it in the middle, chack, and tell everyone it was my grandmother's.",
                    ),
                    BY(MAGPIE, "Go away. I'm looking at my tooth."),
                ),
            ),
        ],
        size=(50, 50),
        visible=False,
        sprite_kw={'speaker': MAGPIE, 'sequence': [0, 0, 1, 0, 0, 0, 1], 'frame_rate': 3, 'hit_min': 44},
        walk_to=G(238, 222, 'right'),
        fallbacks={
            'use_item': [
                "I might as well offer it to the bell. She's only eyes for that tooth.",
                "One very bright eye, and then the back of her head.",
                "She doesn't look up.",
            ]
        },
    ),
    still('beam_gone', 'Broken Beam', 'beam_gone', visible=False, layer='floor'),
    still('beam_piece', 'Falling Beam', 'beam_piece', visible=False),
]
loft_hints = [
    H("There's a magpie on that nest. A word with her would be safer than a walk out to her.", nudge="Something up here has been collecting."),
    H(
        "Gold. There's none at this fair. It'll have to be up the road.",
        [F('met_glint'), NHAS('winding_key'), NHAS('gold_tooth')],
        nudge="Gold. She was very clear about gold.",
    ),
    H(
        "Only gold will do for Glint. There's a troll under the bridge with one gold tooth, and it hurts him.",
        [F('met_glint'), F('met_troll'), NHAS('winding_key'), NHAS('gold_tooth')],
        nudge="Gold. She was very clear about gold.",
    ),
    H("The tooth, to Glint. I'll stay on my side of the hole.", [HAS('gold_tooth')], nudge="I've got gold. She's got standards."),
    H("I've got the key. Down the ladder.", [HAS('winding_key')], nudge="Nothing more to be had up here but the view."),
]
