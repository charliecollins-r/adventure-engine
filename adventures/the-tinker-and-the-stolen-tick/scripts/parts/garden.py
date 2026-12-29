"""The Witch's Garden: the clues, the mandrake, the lure, the standoff."""

from .shared import *

DOOR = (373, 206)
COUNT_AT = (194, 232)
BELL_SPOT = SPOT('pluck', 133, 134, 'left', floor_y=222)
HIDE_AT = (160, 192)
# the woodpile in front of him there: its top is the logs' own black outline, column by column, so the fence behind the
# logs is never drawn over him
LOG_TOPS = [(124, 153), (130, 152), (135, 153), (140, 151), (141, 150), (143, 149), (147, 150), (151, 148), (159, 149), (160, 150), (164, 149)]
LOG_TOPS += [(165, 148), (170, 149), (174, 144), (180, 153), (183, 154), (184, 155), (185, 156), (187, 147), (188, 146), (193, 147)]
LOGS = [[x * 2, round(y * 8 / 3, 3)] for (x0, y), (x1, _) in zip(LOG_TOPS, [*LOG_TOPS[1:], (194, 0)]) for x in (x0, x1)]
LOGS += [[x * 2, round(y * 8 / 3, 3)] for x, y in ((194, 190), (140, 199), (124, 196))]
FACING = [NF('standoff')]
NOT_NOW = SAY("Not with my back to her.", position='top')  # an open tray lies over the foot of the picture


def stand(*verbs):
    """While her needle is up he answers from where he stands: nothing here gets him to turn his back on her."""
    return [I(v, NOT_NOW, [F('standoff')], in_place=True) for v in verbs]


def RING(at):
    """The knot in his fist, two good pulls, he lets go, and he is over the woodpile with no pause between."""
    down = {**START_HIDING, 'object': 'hide_pose', 'at': {'x': G(*at)[0], 'y': G(*at)[1], 'facing': 'left'}}
    return POSE(
        STEP('pluck', 0.4),
        STEP('pluck', 0.85, HIDE('bell_still'), SHOW('bell_pull'), sound='gate_bell'),
        facing='left',
        then=[
            HIDE('bell_pull'),
            SHOW('bell_swing'),
            TRAVERSE(
                [G(150, 214), G(148, 207)],
                0.4,
                'walk',
                facing='left',
                then=[POSE(STEP('over_pile', 0.45), facing='down', then=[down, *SFX('rustle')])],
            ),
        ],
    )


def OUT_SHE_COMES(lines_first, at=(148, 207)):
    """She comes to the door and down the path; he is behind the woodpile by then."""
    return [
        BEAT(RING(at)),
        BEAT(
            HIDE('bell_swing'),
            SHOW('bell_still'),
            SHOW('door_open'),
            *SFX('door'),
            wait=2.6,
        ),
        BEAT(  # the door first, and then her in it
            *RUN(
                'witch_walk', DOOR, [(330, 222), (246, 232)], 3.2, facing='right', then=[SHOW('witch_peer'), HIDE('witch_walk')]
            ),  # and stops, looking
            wait=0.45,
        ),
        BEAT(lines_first, {**START_HIDING, 'object': 'hide_low'}, wait=2.4),
    ]  # down to his hat as she comes past the beds


OUT_AGAIN = POSE(STEP('over_pile', 0.45), facing='down', then=[TRAVERSE([G(148, 207), G(146, 226)], 0.35, 'walk', facing='left', then=[FACE_US])])
LURE = SEQ(
    *OUT_SHE_COMES(BY(WITCH, "Who's that ringing at suppertime? If it's carol singers, I've still got the last lot.")),
    BEAT(
        SHOW('witch_peer'),
        HIDE('witch_walk'),
        BY(WITCH, "What's all this on my nice clean... seeds."),
        after_voice=True,
        wait=0.1,
    ),
    BEAT(
        HIDE('witch_peer'),
        SHOW('witch_shock'),
        SF('shocked'),  # her face goes as she says it
        BY(WITCH, "SEEDS. Oh, no. Oh, you horrible little... no, no, no."),
        after_voice=True,
        wait=0.2,
    ),
    BEAT(HIDE('witch_shock'), SHOW('witch_count'), at_voice=3.9),  # down among them on "no, no, no"
    BEAT(
        SF('shocked', 'false'),
        SF('witch_counting'),
        BY(WITCH, "One. Two. Three. Four, and don't you dare blow. Five."),
        after_voice=True,
        wait=0.3,
    ),
    BEAT(
        dict(STOP_HIDING),
        SCORE('lure', 3),  # out from behind the logs first: the game saves itself on the points
        OUT_AGAIN,
        after_voice=True,
        wait=0.4,
    ),
    BEAT(FACE_US, SAY("She'll not take another step till she's counted the lot. And she's left the door open."), wait=0.9),
    locked=True,
)
EMPTY = SEQ(
    *OUT_SHE_COMES(BY(WITCH, "Who's there? Stand still, whoever you are. It'll save time.")),
    BEAT(SHOW('witch_peer'), HIDE('witch_walk'), after_voice=True, wait=0.1),
    BEAT(BY(WITCH, "Hm. Boys. I shall turn round, and it had better not ring again."), wait=1.4),
    BEAT(
        HIDE('witch_peer'),
        *RUN('witch_walk', (246, 232), [(330, 222), DOOR], 2.8, facing='left', hide_at_end=True, then=[HIDE('door_open'), *SFX('door')]),
        after_voice=True,
        wait=0.8,
    ),
    BEAT(dict(STOP_HIDING), OUT_AGAIN, wait=3.0),
    BEAT(FACE_US, SAY("She came out, she looked, she went in. She wants something to keep her."), wait=0.9),
    locked=True,
)
GNOMED = SEQ(
    *OUT_SHE_COMES(BY(WITCH, "Twice. Somebody has rung my bell twice."), (146, 226)),
    BEAT(SHOW('witch_peer'), HIDE('witch_walk'), BY(WITCH, "Peep-o."), after_voice=True, wait=0.3),
    BEAT(  # over the pile the way he went, and she is ready for him
        dict(STOP_HIDING),
        POSE(
            STEP('over_pile', 0.4),
            facing='down',
            then=[
                TRAVERSE(
                    [G(148, 207), G(150, 214)],
                    0.25,
                    'walk',
                    facing='right',
                    route_facing='right',
                    then=[HIDE('witch_peer'), SHOW('witch_wind_l'), POSE(STEP('startle', 1.6), facing='right')],
                )
            ],
        ),
        after_voice=True,
        wait=0.15,
    ),
    BEAT(HIDE('witch_wind_l'), SHOW('witch_cast_l'), *SFX('zap'), SHOW('curse_hit_l'), wait=1.25),
    BEAT(
        HIDE('curse_hit_l'),
        PLAY_ANIM('witch_cast_l', [1] * 6, 1),
        CUE('flash', color=[150, 255, 120]),
        POSE(
            STEP('gnomed', 2.6, sound='glaze'),
            facing='down',
            then=[
                DIE(
                    'Garden Variety',
                    "You went in at the end of the row, next to the piper. You have a little fishing rod, and you look very surprised, and so did all the others. She will not stay out for a bell. Give her something to do.",
                )
            ],
        ),
        wait=0.3,
    ),
    locked=True,
)

SCREAM = SEQ(
    BEAT(
        POSE(
            STEP('heave', 0.9),
            STEP('heave_up', 1.1, CUE('shake', shake=7), sound='mandrake_scream'),
            STEP('tip_root', 0.3),
            STEP('topple', 0.36),
            STEP('stiff', 2.0, sound='flop'),
            facing='left',
            then=[
                DIE(
                    'Root Cause',
                    "It said DO NOT PULL. It said you knew why. The mandrake screamed, once, and you went over like a plank with your hat still in the air. If you must hear a thing like that, don't.",
                )
            ],
        )
    ),
    locked=True,
)
WHINE = SEQ(
    BEAT(
        POSE(
            STEP('heave', 1.0, sound='mandrake_whine'),
            STEP('startle', 0.6),
            facing='left',
            then=[
                FACE_US,
                SAY(
                    "The leaves shiver, and there's a thin little whine starting up under the soil. I let go. It stops. I don't think it's shy.",
                    lock=True,
                ),
            ],
        )
    ),
    locked=True,
)

# ── the climax: her needle up; as long as the player likes; then the pan ─────────────────────────────────────────────
THREAT = 'The witch'  # Mother Nettlebone with her needle up: large in the picture with her own mouth moving, so no portrait over her
STAND_AT = (340, 226)
BETWEEN = G(268, 176)[:2]
# the burst on the needle's point goes out as the curse leaves it (witch_cast: 0 lit, 1 dark)
BURST_OUT = PLAY_ANIM('witch_cast', [1] * 6, 1)


def caught(*held):
    """She hears the ticking and is on her feet: he is a step out of the door, and the picture closes in on the two of them."""
    return [
        HIDE('witch_count'),
        SHOW('witch_glare'),
        SEQ(
            BEAT(TRAVERSE([G(*DOOR), G(*STAND_AT)], 0.9, 'walk', facing='left')),
            BEAT(BY(THREAT, "Nine thousand, and... THAT'S MINE.", position='top'), ZOOM(BETWEEN, 1.25, 1.6), wait=0.5),
            *held,
            locked=True,
        ),
    ]


STANDOFF = [
    SF('standoff'),
    *caught(
        BEAT(HIDE('witch_glare'), SHOW('witch_hold'), *SFX('needle'), after_voice=True, wait=0.3),
        BEAT(BY(THREAT, "Hold still, dear.", position='top'), wait=0.7),
        BEAT(ZOOM(BETWEEN, 1, 1.2), after_voice=True, wait=0.2),  # and back: the whole garden to look round, with the verb and the names up
    ),
]
STANCE = TRAVERSE([G(*STAND_AT)], 0.4, 'walk', facing='left', from_here=True)  # wherever he has got to, the last of it is played from here
WINDS_UP = [HIDE('witch_glare'), HIDE('witch_hold'), SHOW('witch_wind' if drawn('witch_wind') else 'witch_cast')]
CASTS = [HIDE('witch_wind'), SHOW('witch_cast')] if drawn('witch_wind') else []
CUCKOO_BEATS = [
    BEAT(*WINDS_UP, after_voice=True, wait=0.2),
    BEAT(*CASTS, *SFX('zap'), SHOW('curse_hit'), wait=0.45),
    BEAT(
        HIDE('curse_hit'),
        BURST_OUT,
        CUE('flash', color=[150, 255, 120]),
        POSE(
            STEP('cuckooed', 3.4, sound='poof'),
            facing='left',
            then=[
                DIE(
                    'Cuckoo',
                    "A puff of green feathers, and out of your boots hopped a small, surprised cuckoo in a very good hat. Her curse has to land somewhere. Next time, give it a face to go home to. Hers.",
                )
            ],
        ),
        wait=0.35,
    ),
]
UNARMED = [SF('standoff')] + caught(
    BEAT(HIDE('witch_glare'), SHOW('witch_hold'), BY(THREAT, "Hold still, dear.", position='top'), after_voice=True, wait=0.3), *CUCKOO_BEATS
)
CAST_DEATH = SEQ(BEAT(STANCE, BY(THREAT, "Fidget, fidget.", position='top')), *CUCKOO_BEATS, locked=True)


def wrong(verb, item=None, words="That's not going to stop a curse."):
    return [
        I(verb, CAST_DEATH, [F('standoff_warned')], item=item, in_place=True),
        I(
            verb,
            [
                SF('standoff_warned'),
                POSE(STEP('startle', 0.8), facing='left'),
                TALK(SAY(words, position='top'), BY(THREAT, "Don't fidget. It goes in crooked.", position='top')),
            ],
            item=item,
            in_place=True,
        ),
    ]


WRONG_ITEMS = ('ball', 'jar', 'jar_seeds', 'jar_tick', 'wax', 'cloves', 'sand', 'catmint', 'gold_tooth', 'winding_key', 'pliers', 'snips', 'mandrake')


def on_me():
    """The pan held up in front of himself is the pan held up to her; anything else on him is as wrong as it is on her.
    (Not the seeds or the snips: an item his own object answers takes every click on him, and those two have work here.)"""
    mine = [I('use_item', CLIMAX, [F('standoff')], item='skillet_bright', in_place=True)]
    for it in WRONG_ITEMS:
        if it not in ('jar_seeds', 'snips'):
            mine += [{**i, 'when': [F('standoff'), *i.get('when', [])]} for i in wrong('use_item', it)]
    mine += [
        I('use_item', SAY("Not for the walk. For the pulling, perhaps."), [F('mandrake_warned'), NHAS('mandrake')], item='wax'),
        I('use_item', SAY("Not yet. I'd miss things."), item='wax'),
    ]
    return mine


POST, CUCKOO = (115, 54), 'The cuckoo'  # the top of the bell post; her voice, with no portrait of what she was
# the pan goes up once and stays up till she has gone: half way, up, the blow of it, up again
UP, RECOIL = drawn('raise_mid', 'raise'), drawn('recoil', 'raise')
GOES_HOME = [
    # and back to the two of them, closer still
    BEAT(HIDE('pan_face'), HIDE('witch_cast'), SHOW('witch_horror'), SF('shocked'), wait=1.75),
    BEAT(BY(THREAT, "Oh. Oh, I've let myself go.", position='top'), wait=0.7),
    BEAT(
        HIDE('witch_horror'),
        SHOW('witch_puff'),
        *SFX('poof'),
        CUE('shake', shake=4),
        SF('standoff', 'false'),
        SF('witch_gone'),
        SF('witch_counting', 'false'),
        SF('shocked', 'false'),
        after_voice=True,
        wait=0.3,
    ),
    BEAT(
        HIDE('witch_puff'),
        SHOW('feathers'),
        ZOOM(BETWEEN, 1, 1.3),  # and out, as she goes up
        *RUN(
            'cuckoo',
            (206, 200),
            [(214, 150), (268, 112)],
            0.6,
            facing='right',
            then=[MOVE_OBJ('cuckoo', [G(*p)[:2] for p in ((230, 74), (160, 60), POST)], 1.08, facing='left')],
        ),
        *SFX('cuckoo'),
        wait=0.9,
    ),
    # up on the bell post to shout at him, under no face but her own new one, and away over the thatch when she has done
    BEAT(HIDE('cuckoo'), SHOW('cuckoo_post'), BY(CUCKOO, "Cuckoo! CUCKOO! Oh, this is, cuckoo, INTOLERABLE!", position='bottom'), wait=1.72),
    BEAT(
        HIDE('cuckoo_post'),
        *RUN('cuckoo', POST, [(190, 30), (300, 16), (400, -40)], 1.7, facing='right', hide_at_end=True),
        *SFX('wings'),
        after_voice=True,
        wait=0.1,
    ),
    BEAT(
        POSE(
            STEP(UP, 0.45),
            facing='left',
            then=[
                SET_CHAR(sprite_set='idle', facing='down'),
                SAY("Gran always said that pan would save my life. She meant the breakfasts."),
                SCORE('curse', 2),
            ],
        ),
        wait=1.4,
    ),
]
CLIMAX = SEQ(
    BEAT(STANCE),
    BEAT(
        *WINDS_UP,
        POSE(STEP(UP, 0.35), STEP('raise', clip_seconds("Cuckoo.", 3.0)), facing='left'),
        BY(THREAT, "Cuckoo.", position='top'),
        ZOOM(BETWEEN, 1.5, 1.0),
        wait=0.45,
    ),
    BEAT(*CASTS, *SFX('zap'), SHOW('curse_join'), after_voice=True, wait=0.1),  # needle to pan, drawn whole
    BEAT(  # back it comes off the iron...
        HIDE('curse_join'),
        SHOW('curse_back'),
        BURST_OUT,
        *SFX('ricochet'),
        CUE('flash', color=[190, 255, 160]),
        # and the pan stays up on him as his standing set, not as a long pose: a pose's clock would run on after she has
        # gone, and the garden would answer nothing until it stopped
        POSE(STEP(RECOIL, 0.45), facing='left', then=[SET_CHAR(sprite_set='raise', facing='left')]),
        wait=0.4,
    ),
    # ...and what it found there: her own face, and the picture is all of it
    # (a picture in the room, not a cutscene, which would open on black; hung so the camera, already in at 1.5, is filled by it)
    BEAT(HIDE('curse_back'), SHOW('pan_face'), wait=0.38),  # the camera holds: a second push would ease out first
    *GOES_HOME,
    locked=True,
)

# what she answers while she is on her feet. The game saves itself as he steps out, before her needle is up, and a
# restored game never plays what was still to come: so she answers from the moment she rises, or he is stuck there
AT_ME = [
    I('move', SAY("I'm near enough, thank you.", position='top'), in_place=True),
    I(
        'look',
        SAY(
            "Steel needle, steady hand, and she's taking her time about it. She hasn't once looked at what's on my back.",
            position='top',
        ),
    ),
    I(
        'talk',
        ADVANCE(
            'hold',
            TALK(SAY("Can we talk about this?"), BY(THREAT, "We are, dear. I'm just choosing the feathers.")),
            TALK(
                SAY("It's not yours, you know. It's everybody's."),
                BY(THREAT, "They had it three hundred years, dear. I only ever got the wrinkles."),
            ),
            SEQ(BEAT(SAY("Something with a shine to it, Jory.", position='top')), BEAT(SET_CHAR(facing='left'), after_voice=True)),
        ),
    ),
    I('use_item', CLIMAX, item='skillet_bright', in_place=True),
    *wrong('hand', words="One step nearer, and the needle comes round to my nose. That's not going to stop a curse."),
    *[x for it in WRONG_ITEMS for x in wrong('use_item', it)],
]

SEEDS_LINE = "There. A whole clock of seed, right where she'll put her foot. And one empty jar."
SHE = dict(speaker=[WITCH, THREAT, CUCKOO])
counting = ADVANCE(
    'count',
    BY(WITCH, "Four thousand and six, shoo, four thousand and seven."),
    BY(WITCH, "If you make me lose my place, I'll start with your fingers. Five thousand and twelve."),
    BY(WITCH, "Not now, dear. Five thousand, nine hundred and... was that one a crumb?"),
)
garden = [
    obj(
        'fen',
        'Nettle Fen',
        "The fen: grey water, dead willows, mist.",
        *BOX(40, 60, 316, 128),
        [
            I('look', SAY("Nettle Fen. Flat, wet, and no two bits of it the same depth.")),
            I('hand', SAY("I'll keep my boots.")),
            I('talk', SAY("Anybody about? The fen says nothing, very close by.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    way_out(
        'garden_west',
        'Path to the Bridge',
        "Planks across the marsh, back to the troll's bridge.",
        (0, 128, 74, 214),
        (34, 212, 'left'),
        [(34, 212), (18, 204), (-20, 200)],
        'bridge',
        (56, 162),
        arrow='left',
        talk="I'd run, if it were wider.",
        view_kw={'walk_in': False},
        extra=[
            TRAVERSE([G(346, 102), G(170, 102), G(146, 106), G(118, 124), G(82, 150), G(56, 162)], 3.5, 'walk', facing='left')
        ],  # he has crossed it once already: pick him up mid-span
        shut=stand('move', 'hand'),
    ),
    obj(
        'gate',
        'Garden Gate',
        "A white picket gate, standing open.",
        *BOX(76, 122, 126, 222),
        [
            I('look', SAY("A nice white gate, painted this week. She keeps things nice. That's what's wrong with it.")),
            I('hand', SAY("It's open. That's never a comfort, with witches.")),
            I('talk', SAY("Knock knock.")),
        ],
        walk_to=G(130, 238, 'up'),
        look_range=False,
    ),
    still('bell_still', 'Bell', 'bell_rest', layer='floor'),
    still('bell_swing', 'Bell', 'bell_swing', visible=False, layer='floor'),
    still('bell_pull', 'Bell', 'bell_pull', visible=False, layer='floor'),
    obj(
        'bell',
        'Gate Bell',
        "A brass hand bell on a pull rope.",
        *BOX(116, 62, 148, 138),
        [
            I('look', SAY("A bell with a rope. \"Ring and be seen to,\" I shouldn't wonder.")),
            *stand('hand', 'move'),
            I('hand', BY(WITCH, "I heard it. I'm BUSY."), [F('witch_counting')]),
            I('hand', SAY("There's nobody in to answer it. That's the nicest thing about this house."), [F('witch_gone')]),
            I('hand', LURE, [F('seeds_down')]),
            I('hand', GNOMED, [F('bell_warned')]),
            I('hand', [SF('bell_warned'), EMPTY]),
            I('talk', SAY("Ding, I say. Nobody comes. That's the nicest thing about it."), [F('witch_gone')]),
            I('talk', SAY("Ding, I say, very quietly. I'm not ready.")),
            I('use_item', SAY("Muffled with wax, it'd be a very quiet way of not getting an answer."), item='wax'),
        ],
        walk_to=BELL_SPOT,
        look_range=False,
    ),
    obj(
        'woodpile',
        'Woodpile',
        "A chest-high stack of split logs.",
        *BOX(126, 146, 194, 198),
        [
            I('look', SAY("Split, stacked and square. Room behind there for one tinker, folded.")),
            I('hand', SAY("Been there. I've a splinter to remember it by."), [ANY(F('witch_counting'), F('witch_gone'))]),
            I('hand', SAY("I'll hide when there's something to hide from. I'd feel daft.")),
            I('talk', SAY("You never saw me.")),
        ],
        walk_to=G(160, 218, 'up'),
    ),
    still('hide_pose', 'Jory hiding', 'jory_hide', at=HIDE_AT, visible=False),
    still('hide_low', 'Jory hiding', 'jory_hide_low', at=(HIDE_AT[0] - 6, HIDE_AT[1] + 6), visible=False),
    obj(
        'mandrakes',
        'Mandrake Bed',
        "A bed of dark leafy rosettes, with a label.",
        *BOX(192, 154, 254, 206),
        [
            I(
                'look',
                [
                    SF('read_mandrake'),
                    CLOSEUP('closeups/label_mandrake.png'),
                    SAY("\"Mandrake. Do not pull. You know why.\" I do, as it happens. My uncle knew a man who didn't.", position='bottom'),
                ],
            ),
            I('hand', SAY("I've one already, and we're not speaking."), [HAS('mandrake')]),
            *WARNED('mandrake_warned', [WHINE], [SCREAM], verb='hand'),
            I('talk', SAY("Good evening. Don't get up. I mean that very sincerely.")),
            I('use_item', SAY("I've got mine. He's enough company."), [HAS('mandrake')], item='wax'),
            I(
                'use_item',
                [
                    POSE(
                        STEP('ears', 1.2, sound='squish'),
                        STEP('heave', 1.0),
                        STEP('heave_up', 1.5, CUE('shake', shake=3), ADD('mandrake'), SF('mandrake_waxed')),
                        facing='left',
                        then=SHOWS(
                            drawn('show_mandrake', 'show_glass'),
                            "Wax in, root up. It opened its mouth as wide as a bucket, and I didn't hear a thing. It's furious. It's folded its arms.",
                        ),
                    )
                ],
                item='wax',
            ),
            I('use_item', SAY("A trim won't hurt it. It's what it'd do to me."), item='snips'),
        ],
        walk_to=G(252, 216, 'left'),
        look_range=220,
    ),
    obj(
        'catmint',
        'Catmint',
        "A bushy bed of catmint, with a label.",
        *BOX(258, 154, 320, 206),
        [
            I(
                'look',
                [
                    SF('read_catmint'),
                    CLOSEUP('closeups/label_catmint.png'),
                    SAY("\"Catmint. Not for Sootkin.\" There's a cat-shaped dent in the middle of it.", position='bottom'),
                ],
            ),
            I('hand', SAY("I've a sprig. He's a cat, not a cow."), [HAS('catmint')]),
            I('hand', REACH('left', SAY("Wiry stuff. It only bends. It wants cutting, not picking."), set_='heave_catmint')),
            I('talk', SAY("You smell like somebody's gran.")),
            I('use_item', SAY("I've enough for one cat."), [HAS('catmint')], item='snips'),
            I('use_item', SAY("He's had his. Look at him."), [F('cat_happy')], item='snips'),
            I(
                'use_item',
                [
                    POSE(
                        STEP('snip', 0.6, sound='snip'),
                        STEP('snip', 0.8, ADD('catmint'), SCORE('catmint', 1), sound='snip'),
                        facing='left',
                        then=SHOWS('show_catmint', "One sprig of catmint. It's all over my hands now. I'm going to be very popular with somebody."),
                    )
                ],
                item='snips',
            ),
        ],
        walk_to=G(318, 214, 'left'),
        look_range=220,
    ),
    who(
        'gnomes',
        'Garden Gnomes',
        "A row of garden gnomes under the window.",
        (436, 203),
        'gnomes',
        [
            I('look', SAY("All three of them looking up at the bell post. I'd not say they're smiling. I'd not say they aren't."), [F('witch_gone')]),
            I(
                'look',
                [
                    SF('saw_gnomes'),
                    SAY(
                        "Three garden gnomes, in a row. The red one's got a piper's cheeks. The green one looks like a tax collector. They all look very surprised."
                    ),
                ],
            ),
            I('hand', REACH('right', SAY("Glazed, and cold. And the paint's still a little bit tacky on the last one."), set_='kneel')),
            I('talk', SAY("Evening, gentlemen. ...I'm sorry for your trouble.")),
            I(
                'use_item',
                REACH('right', SAY("I hold the pan up to them. They look even more surprised. It's not helping."), set_='raise', seconds=1.4),
                item='skillet_bright',
            ),
        ],
        size=(70, 70),
        sprite_kw={'filter': 'brightness(0.7)'},
        walk_to=SPOT('kneel', 422, 0, 'right', floor_y=208),  # his fingers on the red one
        look_range=260,
    ),
    obj(
        'cottage',
        'Cottage',
        "The witch's crooked cottage.",
        *BOX(320, 6, 480, 130),
        [
            I(
                'look',
                SAY(
                    "Crooked as a dog's hind leg, and not a cobweb on it. There's green smoke going up from the chimney. Nothing's told that to stop."
                ),
            ),
            I('hand', SAY("I'd sooner knock than lean. I'd sooner go home than knock.")),
            I('talk', SAY("Nice thatch. I say it to be polite, and in case.")),
        ],
        walk_to=G(330, 220, 'right'),
        look_range=False,
    ),
    obj(
        'window',
        'Lit Window',
        "A round window, glowing gold.",
        *BOX(438, 126, 470, 162),
        [
            I(
                'look',
                [CLOSEUP('closeups/window_after.png'), SAY("The fire, and an empty chair, and a cat with nothing on his mind.")],
                [F('witch_gone')],
            ),
            I(
                'look',
                [CLOSEUP('closeups/window_after.png'), SAY("Her chair's empty, the fire's in, and that shelf's gone very quiet.")],
                [F('witch_counting'), F('jar_open')],
            ),
            I(
                'look',
                [CLOSEUP('closeups/window_cat.png'), SAY("Her chair's empty, her cat's upside down, and that jar's rattling the shelf.")],
                [F('witch_counting'), F('cat_happy')],
            ),
            I(
                'look',
                [CLOSEUP('closeups/window_empty.png'), SAY("Her chair's empty, the fire's in, and that jar's rattling the shelf.")],
                [F('witch_counting')],
            ),
            I(
                'look',
                [
                    SF('saw_witch'),
                    CLOSEUP('closeups/window_knitting.png'),
                    TALK(
                        SAY("There she is by the fire, knitting something with too many sleeves.", position='bottom'),
                        SAY(
                            "And there's something in a jar on the mantel, going like a wasp in a bottle. It's the only thing I've heard tick all evening.",
                            position='bottom',
                        ),
                    ),
                ],
                [NF('met_tock')],
            ),
            I(
                'look',
                [
                    SF('saw_witch'),
                    CLOSEUP('closeups/window_knitting.png'),
                    TALK(
                        SAY("There she is by the fire, knitting something with too many sleeves.", position='bottom'),
                        SAY(
                            "And there's the Tick, in a jar on the mantel, going like a wasp in a bottle. She'd have to come out. And stay out.",
                            position='bottom',
                        ),
                    ),
                ],
            ),
            I(
                'use_item',
                SAY("She's got her back to the glass. I'd wager she always has."),
                [NF('witch_counting'), NF('witch_gone')],
                item='skillet_bright',
            ),
            I('hand', SAY("I'd leave a nose print, and a nose is evidence.")),
            I('talk', SAY("I don't think I'll tap.")),
        ],
        walk_to=G(392, 216, 'right'),
        look_range=300,
    ),
    still('door_open', 'Open Door', 'door_open', visible=False, layer='floor'),
    obj(
        'door',
        'Cottage Door',
        "A round-topped purple door.",
        *BOX(350, 106, 396, 204),
        [
            I('look', SAY("Wide open, with the firelight coming out over the step."), [SHOWN('door_open')]),
            I('look', SAY("A nice plum-coloured door, shut. She's in. I can hear needles. And under the needles, very fast, tick-tick-tick-tick.")),
            *[  # caught with a black pan and restored here: the one way out is back in
                I(
                    v,
                    [
                        SF('standoff', 'false'),
                        SF('standoff_warned', 'false'),
                        HIDE('witch_glare'),
                        HIDE('witch_hold'),
                        SHOW('witch_count'),
                        SAY("Back in, before she's picked her needle! ...She's sat down again. She's lost her place."),
                        VIEW('parlour', at=G(56, 218)[:2]),
                    ],
                    [F('standoff'), NHAS('skillet_bright')],
                    in_place=True,
                )
                for v in ('move', 'hand')
            ],
            *stand('move', 'hand'),
            *[
                I(
                    v,
                    [
                        TRAVERSE(
                            [G(372, 212), G(373, 202)],
                            0.6,
                            'walk',
                            facing='up',
                            fade_out=0.35,
                            hide_at_end=True,
                            then=[VIEW('parlour', at=G(56, 218)[:2])],
                        )
                    ],
                    [SHOWN('door_open')],
                )
                for v in ('move', 'hand')
            ],
            *[
                I(v, SAY("Not while she's in there with her needles. I need that chair empty, and I need it to stay empty."))
                for v in ('move', 'hand')
            ],
            I('talk', SAY("Tinker! Pots mended! I say it as loud as I like."), [F('witch_gone')]),
            I('talk', SAY("Tinker! Pots mended! ...I say it so quietly that not even the door hears.")),
            I(
                'use_item',
                SAY(
                    "Iron let her spell slide off me when she wasn't aiming. This time, she'll aim. I don't want it sliding off. I want it going home."
                ),
                [NF('witch_gone'), F('lore_mirror')],
                item='skillet',
            ),
            I('use_item', SAY("That's no way to knock."), item='skillet'),
            I(
                'use_item',
                SAY("Not through a shut door. She has to be looking, and she has to be cross."),
                [NF('witch_counting'), NF('witch_gone')],
                item='skillet_bright',
            ),
            I(
                'use_item',
                SAY("She'd sit and count in the doorway, and I'd be no further in. Out by the gate."),
                [NF('witch_counting'), NF('witch_gone')],
                item='jar_seeds',
            ),
        ],
        color=NAV_COLOR,
        walk_to=G(372, 212, 'up'),
        look_range=False,
        exit_arrow='up',
        exit_known=True,
    ),
    obj(
        'path',
        'Garden Path',
        "The path between the gate and the door.",
        *BOX(132, 210, 246, 246),
        [
            I('look', SAY("Four green feathers, and a lot of seed nobody's counting."), [F('witch_gone')]),
            I('hand', SAY("I leave her feathers. She may want them back, once she's got the hang of the rest."), [F('witch_gone')]),
            I('talk', SAY("No hard feelings, I tell the feathers. They don't say."), [F('witch_gone')]),
            I('look', SAY("Ten thousand seeds, right across the path."), [F('seeds_down'), NF('witch_counting')]),
            I('look', SAY("The path from her door to her gate, swept in lines. Anybody coming to that bell would walk right down the middle of it.")),
            I('hand', SAY("I'll leave them where they fell."), [F('seeds_down')]),
            I('hand', SAY("Not a speck on it. A speck would be noticed.")),
            I('talk', SAY("Mind your step, I tell it.")),
            *[I('use_item', NOT_NOW, [F('standoff')], item=i, in_place=True) for i in ('jar_seeds', 'sand')],
            I('use_item', SAY("She's got all the counting she can manage."), [F('witch_counting')], item='jar_seeds'),
            I('use_item', SAY("There's nobody left to count them."), [F('witch_gone')], item='jar_seeds'),
            I(
                'use_item',
                [
                    POSE(
                        STEP(POUR, 0.7),
                        STEP(
                            POUR,
                            1.2,
                            SHOW('seeds_spilled'),
                            {'type': 'transform_item', 'item': 'jar_seeds', 'into': 'jar'},
                            SF('seeds_down'),
                            SCORE('spill', 2),
                            sound='scatter',
                        ),
                        facing='left',
                        then=[
                            IF(  # who it is for, once Tock has asked him
                                [F('met_tock')],
                                SHOWS('show_glass', SEEDS_LINE + " I've a lodger in mind for it."),
                                SHOWS('show_glass', SEEDS_LINE),
                            )
                        ],
                    )
                ],
                [NF('seeds_down')],
                item='jar_seeds',
            ),
            I('use_item', SAY("Not seed. She'd have a broom to that."), item='sand'),
        ],
        walk_to=G(262, 238, 'left'),
        look_range=False,
    ),
    still('seeds_spilled', 'Spilled Seeds', 'seeds_spilled', visible=False, layer='floor'),
    obj(
        'heap',
        'Rubbish Heap',
        "A rubbish heap: bones, bottles, and a hand mirror face down.",
        *BOX(372, 196, 480, 268),
        [
            I(
                'look',
                [
                    SF('saw_mirror'),
                    SAY("Bones, bottles, a plate. And a hand mirror, thrown away face down, with some force. Now who throws out a good mirror?"),
                ],
            ),
            I('hand', SAY("More crack than mirror. I'd want one that's all in one piece. And a decent size.")),
            I('talk', SAY("You've seen better days. Then she broke you.")),
            I('use_item', SAY("I could pull the nails and have two halves of no use."), item='pliers'),
        ],
        walk_to=G(352, 236, 'right'),
        look_range=260,
    ),
    # ── her ──
    still('witch_walk', 'Mother Nettlebone', 'witch_walk_l', at=DOOR, visible=False, fade_in=0.2, **SHE),
    still('witch_peer', 'Mother Nettlebone', 'witch_peer_l', at=(246, 232), visible=False, **SHE),
    who(
        'witch_count',
        'Mother Nettlebone',
        "The witch, sitting in the path, counting seeds.",
        COUNT_AT,
        'witch_count_l',
        [
            I('look', SAY("Three hundred years of wickedness, sat in the path with her skirts round her, going under her breath. She daren't stop.")),
            I(
                'hand',
                [POSE(STEP('startle', 0.6)), SAY("Pat her on the head? I've heard what happens to people who do that. They come glazed.")],
                in_place=True,  # from whichever side of her he is on: never across her seeds
            ),
            I('talk', counting),
            I('use_item', SAY("She'd have to look up. And there's no curse in it to send home yet."), [F('lore_mirror')], item='skillet_bright'),
            I('use_item', SAY("She'd have to look up for that, and she's lost in it."), item='skillet_bright'),
            I('use_item', BY(WITCH, "Put that filthy thing away, I'm counting."), item='skillet'),
            I('use_item', SAY("He's saving his voice. And she'd only tell him to hush, and he would."), item='mandrake'),
            I('use_item', BY(WITCH, "MORE? You wicked, wicked boy!"), item='jar_seeds'),
            I('use_item', BY(WITCH, "Sand. I'll have a broom to that. After."), item='sand'),
            I('use_item', BY(WITCH, "That's MY catmint."), item='catmint'),
        ],
        size=(100, 120),
        visible=False,
        sprite_kw={**SHE, 'sequence': [0, 1, 0, 0, 2, 3, 2, 0], 'frame_rate': 1.6},
        walk_to=G(268, 240, 'left'),
        talk_range=False,  # always from the clear path on her right, off her seeds
        look_range=False,
        fallbacks={
            'use_item': [
                RE("She shoos it off with her elbow, and nudges a seed into line.", (2, 3, 2), 2),
                "She doesn't look up. She'll look up for one thing, and it isn't this.",
                RE("She flaps a hand at me and never loses her place.", (3, 2, 3), 3),
            ]
        },
    ),
    still('witch_shock', 'Mother Nettlebone', 'witch_horror', at=(236, 232), visible=False, flip=True, **SHE),
    still('witch_cast', 'Mother Nettlebone', 'witch_cast', at=(196, 232), visible=False, **SHE),
    still('witch_cast_l', 'Mother Nettlebone', drawn('witch_cast_l', 'witch_cast'), at=(258, 232), visible=False, **SHE),
    still('witch_wind_l', 'Mother Nettlebone', 'witch_wind_l', at=(258, 232), visible=False, **SHE),
    *([still('witch_wind', 'Mother Nettlebone', 'witch_wind', at=(196, 232), visible=False, **SHE)] if drawn('witch_wind') else []),
    still('witch_horror', 'Mother Nettlebone', 'witch_horror', at=(200, 232), visible=False, **SHE),
    still('witch_puff', 'Feathers', 'witch_puff', at=(200, 232), visible=False),
    still('feathers', 'Feathers', 'feathers', at=(200, 232), visible=False, layer='floor'),
    who(
        'witch_glare',
        'Mother Nettlebone',
        "The witch, on her feet.",
        (194, 232),
        'witch_glare',
        AT_ME,
        size=(90, 230),
        visible=False,
        sprite_kw=SHE,
        walk_to=False,
        look_range=False,
        talk_range=False,
        name_in_line='the witch',
    ),
    who(
        'witch_hold',
        'Mother Nettlebone',
        "The witch, on her feet, with a needle pointed at me.",
        (196, 232),
        'witch_hold',
        [
            *AT_ME,
        ],
        size=(90, 230),
        visible=False,
        sprite_kw=SHE,
        walk_to=False,
        look_range=False,
        talk_range=False,
        name_in_line='the witch',
    ),
    prop(
        'pan_face',
        'What she sees',
        BETWEEN[0],
        BETWEEN[1] + 240,
        {
            'file': 'backgrounds/pan_face.webp',
            'frame_width': 2880,
            'frame_height': 1352,
            'columns': 1,
            'rows': 1,
            'scale': 1 / 3,
            'pass_through': True,
            'filter': 'none',
        },
        visible=False,
        layer='front',
    ),
    # the curse itself, drawn from the needle's point to where it lands: to the pan, home to her face, or to him
    *[
        still(k, 'Curse', k, visible=False, layer='front', filter='none', sequence=[0, 1, 2, *[3] * 12])
        for k in ('curse_join', 'curse_back', 'curse_hit', 'curse_hit_l')
    ],
    still('cuckoo', 'Cuckoo', 'cuckoo', at=(206, 200), visible=False, layer='front'),
    still(
        'cuckoo_post',
        'Cuckoo',
        'cuckoo_perched',
        at=POST,
        visible=False,
        layer='front',
        speaker=CUCKOO,
        talk=talk_sheet('cuckoo_perched'),
        sequence=[0, 0, 0, 1],
        frame_rate=4,
    ),
    *creature(
        'garden_frog',
        'Frog',
        "A frog by the gate.",
        G(56, 246),
        "A frog. He's either a frog or somebody who rang twice.",
        "Off he goes, in under the toadstools.",
        [SAY("Croak once if you were ever a bailiff. ...Oh, dear."), *SFX('frog')],
        sheet('sprites/frog.png', root=SCN, sequence=IDLE_SEQ['frog'], pass_through=False, hit_min=34),
        stateless=True,
        flee=([G(40, 236), G(14, 244)], 0.8, 'left'),
        fly=sheet('sprites/frog_leap.png', root=SCN),
        size=(26, 24),
    ),
    *creature(
        'garden_moth',
        'Moth',
        "A moth at the lit window.",
        G(408, 156),
        "A moth at her window. It's the only one of us who's keen to get in.",
        "It goes round to the chimney side, to think.",
        "It's only a lamp. You'd be disappointed.",
        sheet('sprites/moth.png', root=SCN, pass_through=False, hit_min=30, sequence=[0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0]),
        stateless=True,
        flee=([G(396, 120), G(430, 60), G(500, 20)], 1.4, 'right'),
        size=(24, 22),
    ),
]
# with her needle up he has eyes for nothing else: no labels, no stories, wherever the player clicks
HELD = {'look': "I daren't look round.", 'hand': "It can wait. She won't.", 'talk': "Later. If there's a later."}
for o in garden:
    if o['id'] not in ('witch_hold', 'witch_glare') and o.get('interactions'):
        there = {i['verb'] for i in o['interactions'] if not i.get('in_place')}
        own = {i['verb'] for i in o['interactions'] if i.get('in_place') and F('standoff') in i.get('when', [])}
        o['interactions'][:0] = [I(v, SAY(HELD[v], position='top'), [F('standoff')], in_place=True) for v in HELD if v in there - own]
        if not any(i['verb'] == 'move' and F('standoff') in i.get('when', []) for i in o['interactions']):  # running for the gate is an answer too
            o['interactions'][:0] = stand('move')
garden_hints = [
    H(
        "I ought to see what I'm dealing with. There's a lit window round to the right of that door.",
        nudge="Look before you knock. Look before you do anything, here.",
    ),
    H(
        "She'd have to come out, and stay out. There's an old fellow in the churchyard who might know what keeps a witch busy.",
        [F('saw_witch'), NF('lore_seeds')],
        nudge="I need to know more about witches than \"don't\".",
    ),
    H(
        "Seeds, spilled on the path, where she'll walk into them. And there's a cloud of them at the fair that'd go in a jar.",
        [F('lore_seeds'), NHAS('jar_seeds'), NF('seeds_down')],
        nudge="Every grain, before she can take another step. So: a great many grains.",
    ),
    H(
        "Tip the jar of seeds out on the garden path.",
        [F('lore_seeds'), HAS('jar_seeds'), NF('seeds_down')],
        nudge="She'll come from the door to the bell. What's in between?",
    ),
    H(
        "The seeds are down. Now I'll ring the bell, and get behind that woodpile.",
        [F('seeds_down'), NF('witch_counting')],
        nudge="It's all laid out for her. She only needs calling.",
    ),
    H("In at the door, quick and quiet.", [F('witch_counting'), NF('cat_happy')], nudge="She's busy. I should be, too."),
    H(
        "The door's open. A cat's in there, though, and he'll want catmint. It wants cutting: I've snips.",
        [F('witch_counting'), NHAS('catmint'), NF('cat_happy'), ANY(F('lore_cat'), F('saw_witch'), F('cat_met'))],
        nudge="Before I go in: who else lives here?",
    ),
    H(
        "The bright pan. Hold it up to her, and let her see herself.",
        [F('standoff')],
        nudge="A curse that meets a witch's own face goes home to her.",
    ),
    H("Home. Over the bridge, through the wood, and up to the clock.", [F('witch_gone')], nudge="It's gone very quiet, bar the ticking."),
    H(
        "Wax, for my ears, before I touch that jar. The chandler has a slab of it, back at the fair.",
        [F('cat_happy'), NHAS('wax'), NF('jar_open')],
        nudge="She's still counting. I've time to go back for something.",
    ),
    H(
        "In at the door, and wax in my ears before I touch that jar.",
        [F('witch_counting'), F('cat_happy'), HAS('wax'), NF('jar_open')],
        nudge="Nobody's guarding it now, and I've something for my ears.",
    ),
    H(
        "In again, and that jam jar over him before he finds the chimney.",
        [F('witch_counting'), F('jar_open'), NHAS('jar_tick')],
        nudge="I've left him loose in there.",
    ),
    *HE_IS_HOME("Home"),
]
