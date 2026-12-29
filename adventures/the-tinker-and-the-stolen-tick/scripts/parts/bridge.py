"""The Troll Bridge: Mossback's tooth, the toll, the sand, and a river as hard as a road."""

from .shared import *

# the road runs up behind the near parapet and over: the wall hides him to the shins (WALL, a view.foreground cut)
TOP = 102
RAMP = [(52, 168), (82, 150), (118, 124), (146, 106), (170, TOP)]
CROSS = [*RAMP, (430, TOP), (480, 126), (504, 138)]
WALL = [(96, 160), (163, 87), (434, 87), (480, 114), (480, 132), (166, 132), (112, 162)]
GO = [TRAVERSE([G(*p) for p in CROSS], 5.6, 'walk', facing='right', then=[VIEW('garden', at=G(40, 214)[:2])])]
# the troll's own arm (troll_reach): 0 its fist over the wall at (236, 92), 1 down again with him by the ankles
SNATCH_AT, HANG = 236, (216, 186)


DOWN_AGAIN = [IF([F('troll_numb')], [SHOW('troll_numb')], [SHOW('troll')])]  # as he was before: aching, or numb already


def SNATCHED(at, line, held, *then):
    """The arm comes up out of the arch and over; he is off the bridge and upside down before he can say so."""
    return [
        BEAT(
            HIDE('troll'),
            HIDE('troll_numb'),
            SHOW('troll_up'),
            *SFX('slap'),
            CUE('shake', shake=3),
            POSE(
                STEP('startle', 0.45),
                facing='right',
                then=[
                    HIDE('troll_up'),
                    SHOW('troll_down'),
                    SF('held_up'),  # he is out over the wall now, so it no longer hides him (view.foreground)
                    TRAVERSE(  # over he goes, his ankles in the fist
                        [G(220, 172), G(219, 174)],
                        0.16,
                        'dangle_in',
                        facing='right',
                        route_facing='right',
                        then=[
                            SET_CHAR(sprite_set='dangle', facing='right'),  # his own set all the way down, so no frame between shows him on his feet
                            TRAVERSE(
                                [G(218, 180), G(*HANG)],
                                0.3,
                                'dangle',
                                facing='right',
                                route_facing='right',
                                then=[BY(TROLL, line), POSE(STEP('dangle', held), facing='right', then=list(then))],
                            ),
                        ],
                    ),
                ],
            ),
            wait=0.6,
        )
    ]


GRAB = SEQ(
    BEAT(TRAVERSE([G(*p) for p in RAMP] + [G(SNATCH_AT, TOP)], 2.3, 'walk', facing='right')),
    *[
        {**b, 'wait': 2.3}
        for b in SNATCHED(
            (SNATCH_AT, TOP),
            "Toll.",
            2.2,
            SET_CHAR(sprite_set='idle'),
            SF('held_up', 'false'),
            HIDE('troll_down'),
            *DOWN_AGAIN,
            *SFX('flop'),
            POSE(STEP('sit_down', 1.2), facing='right', then=[FACE_US, SAY("He put me down like a hat. He didn't even get up.")]),
        )
    ],
    locked=True,
)
FLICK = SEQ(
    BEAT(TRAVERSE([G(*p) for p in RAMP] + [G(SNATCH_AT, TOP)], 2.4, 'walk', facing='right')),
    *[
        {**b, 'wait': 2.4}
        for b in SNATCHED(
            (SNATCH_AT, TOP),
            "I said. Toll.",
            1.9,
            SET_CHAR(sprite_set='flat'),
            HIDE('troll_down'),
            SHOW('troll_flick'),
            *SFX('flick'),
            TRAVERSE(
                [G(*HANG), G(250, 120), G(320, 96), G(372, 150), G(392, 226)],
                1.0,
                'fall',
                facing='right',
                then=[
                    *SFX('hard_smack'),
                    CUE('shake', shake=6),
                    HIDE('troll_flick'),
                    *DOWN_AGAIN,
                    POSE(
                        STEP('flat', 1.8),
                        facing='right',
                        then=[
                            DIE(
                                'Hard Water',
                                "He flicked you off the bridge like a crumb off a cloth. The river had stopped, and a stopped river is exactly as hard as a road. Pay the toll. Or mend whatever is making him so cross about it.",
                            )
                        ],
                    ),
                ],
            ),
        )
    ],
    locked=True,
)

PULL_AT, GRIP_AT = G(238, 203, 'right'), (259, 205)  # a pace off with the pliers up; and at his mouth, on the last of the grass

WORST = "It's gone all numb. Do your worst."
PULL = SEQ(
    BEAT(POSE(STEP('pull_0', clip_seconds(WORST, 0.6)), facing='right', holds=True), BY(TROLL, WORST)),
    BEAT(  # he leans down to it, and Jory steps up
        HIDE('troll_numb'),
        SHOW('troll_lean'),
        TRAVERSE([G(238, 203), G(*GRIP_AT)], 0.45, 'walk', facing='right'),
        after_voice=True,
        wait=0.1,
    ),
    BEAT(
        POSE(
            STEP('tug', 1.34, sound='tooth_creak'),
            STEP('tug', 1.0, sound='tooth_creak'),
            STEP(
                'tooth_out',
                0.3,
                HIDE('troll_lean'),
                SHOW('troll_amazed'),
                ADD('gold_tooth'),
                SF('toll_paid'),
                CUE('shake', shake=3),
                sound='tooth_pop',
            ),
            facing='right',
            then=[  # and over backwards with it
                TRAVERSE(
                    [G(*GRIP_AT), G(236, 205)],
                    0.22,
                    'tooth_out',
                    facing='right',
                    route_facing='right',
                    then=[POSE(STEP('sit_tooth', 1.1), facing='right')],
                )
            ],
        ),
        wait=0.5,
    ),
    BEAT(
        HIDE('troll_amazed'),
        SHOW('troll_free'),
        POSE(STEP('offer_toll', clip_seconds("Oh. Oh, that's... it's stopped.")), facing='right', holds=True),
        BY(TROLL, "Oh. Oh, that's... it's stopped."),
        wait=4.0,
    ),
    BEAT(*SHOWS('show_tooth', "Most things have. You're the first that's glad of it."), after_voice=True, wait=0.4),
    BEAT(BY(TROLL, "That's toll. That's toll for life, that is. Mossback's word on it. Keep the tooth. Go over."), after_voice=True, wait=0.4),
    locked=True,
)

T_ASK = DLG(
    '"What."',
    [
        CH(
            '"What\'s the toll?"',
            [BY(TROLL, "Dunno. Gold, it used to be. Now I can't think for this tooth. Whatever it is, you haven't got it.")],
            words="What's the toll?",
        ),
        CH('"Does it hurt?"', [BY(TROLL, "No. I sit under here with my face in my hands for the fun of it.")], words="Does it hurt?"),
        CH(
            '"I could pull it for you."',
            [
                SF('offered_pull'),
                BY(TROLL, "You come at me with those pliers, I'll bite 'em. And whatever's on the end of 'em. Not while I can feel it."),
            ],
            words="I could pull it for you.",
        ),
        CH(
            '"Why haven\'t you stopped, like everyone else?"',
            [BY(TROLL, "Time? Never had the use of it. There's toll, and there's not toll.")],
            words="Why haven't you stopped, like everyone else?",
        ),
    ],
    return_=True,
    speaker=TROLL,
    leave_label='"I\'ll come back."',
)

tk = lambda frames, **k: {'speaker': TROLL, 'filter': 'brightness(0.92)', 'talk': talk_sheet('troll'), **k}
troll_kw = dict(
    size=(130, 200),
    look_range=False,
    talk_range=False,
    walk_to=PULL_AT,
    # the cloves are held out from further back, over the palm he puts out for them
    walk_to_variants=[
        {'when': [ANY(F('toll_paid'), ALL(HAS('cloves'), NF('troll_numb')))], 'walk_to': dict(zip(('x', 'y', 'facing'), G(190, 212, 'right')))}
    ],  # and so is a hand to shake
)
bridge = [
    obj(
        'willows',
        'Willows',
        "Willows trailing over the far bank.",
        *BOX(284, 10, 432, 88),
        [
            I('look', SAY("Weeping willows. They've stopped too, so at least they've cheered up.")),
            I('hand', SAY("I'd have to wade past the landlord.")),
            I('talk', SAY("There, there.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    way_out(
        'bridge_west',
        'Road to the Wood',
        "The road back into the Wending Wood.",
        (0, 60, 40, 196),
        (28, 160, 'left'),
        [(28, 160), (4, 158), (-20, 156)],
        'cross',
        (440, 196),
        arrow='left',
        talk="Back I go.",
    ),
    obj(
        'span',
        'Bridge',
        "The troll's bridge, up and over to the fen.",
        *BOX(96, 78, 480, 112),
        [
            I('look', SAY("Good old stone, broad enough for a cart, and no rail on this side. You'd only fall off it once."), [NF('toll_paid')]),
            I('look', SAY("Over the top, and on to the fen. There's a green light in the mist over there. It's not a friendly green.")),
            *[I(v, GO, [F('toll_paid')]) for v in ('move', 'hand')],
            *WARNED('span_warned', [GRAB], [FLICK], verb='move'),
            *WARNED('span_warned', [GRAB], [FLICK], verb='hand'),
            I('talk', SAY("Bridges don't answer. It's what's under them.")),
        ],
        color=NAV_COLOR,
        walk_to=G(60, 166, 'right'),
        look_range=False,
        exit_arrow='right',
        exit_known=True,
    ),
    obj(
        'far_road',
        'Bridge',
        "The far end of the bridge, going down to the fen.",
        *BOX(434, 112, 480, 152),
        [],  # the same way over, from the other end: filled in below
        color=NAV_COLOR,
        walk_to=G(60, 166, 'right'),
        look_range=False,
        exit_arrow='right',
        exit_known=True,
    ),
    obj(
        'river',
        'Stopped River',
        "A river, stopped in mid-tumble, like green glass.",
        *BOX(292, 186, 480, 268),
        [
            I(
                'look',
                SAY("The river's stopped with all its waves up. Every drop's hanging where it was thrown."),
            ),
            I('hand', REACH('right', SAY("I rap on it. It rings. I'd not care to fall on that."), set_='kneel', sound='glass')),
            I('talk', SAY("You were saying?")),
            I('use_item', SAY("I can't fill a jar from that. I could chip one."), item='jar'),
            I('use_item', SAY("It bounces. Three times. I fetch it back before anyone in a waistcoat hears."), item='ball'),
        ],
        walk_to=G(276, 218, 'right'),
        look_range=False,
    ),
    obj(
        'beach',
        'Sandy Beach',
        "A little beach of fine, sparkling sand.",
        *BOX(164, 214, 316, 266),
        [
            I('look', SAY("Sand, fine as sugar and sharp as a landlord. It sparkles. You could scour the bottom out of a pot with that.")),
            I('hand', SAY("I've a bagful. Any more and I'd be stealing the beach."), [HAS('sand')]),
            I(
                'hand',
                [
                    POSE(
                        STEP('kneel', 0.6),
                        STEP('kneel', 0.9, ADD('sand'), SCORE('sand', 1), sound='scoop'),
                        facing='right',
                        then=SHOWS('show_sand', "A bag of river sand. Gritty. It'd take the skin off a turnip."),
                    )
                ],
            ),
            I('talk', SAY("Don't shift on my account.")),
            I(
                'use_item',
                SCOUR("Sand and elbow, for as long as it takes when nothing takes any time, and there I am at the bottom of it, looking back at me."),
                [HAS('sand')],
                item='skillet',
            ),
            I(
                'use_item',
                [
                    POSE(
                        STEP('kneel', 0.6),
                        STEP('kneel', 0.9, ADD('sand'), SCORE('sand', 1), sound='scoop'),
                        facing='right',
                        then=SHOWS('show_sand', "That'd do it. A bagful, and some elbow."),
                    )
                ],
                item='skillet',
            ),
            I('use_item', SAY("In the jar, it'd be a jar of sand. I've a bag for that, and the bag's not glass."), item='jar'),
        ],
        walk_to=G(212, 238, 'right'),
        look_range=False,
    ),
    obj(
        'ferns',
        'Ferns',
        "Ferns at the foot of the bridge.",
        *BOX(118, 136, 188, 178),
        [
            I('look', SAY("Ferns, and behind them everything he's ever been paid instead of toll. It's mostly shins.")),
            I('hand', SAY("I'd only disturb the accounts.")),
            I('talk', SAY("Nobody home. Nobody left, anyway.")),
        ],
        walk_to=G(156, 204, 'up'),
    ),
    obj(
        'rushes',
        'Bulrushes',
        "Bulrushes, stiff as pokers.",
        *BOX(6, 164, 96, 262),
        [
            I('look', SAY("Bulrushes. There's a frog in there with a lot to say.")),
            I('hand', SAY("They come off all over you. I've been a cushion before.")),
            I('talk', [SAY("Evening. \"Croak,\" it says. If you say so."), *SFX('frog')]),
        ],
        walk_to=G(120, 214, 'left'),
    ),
    who(
        'troll',
        'Troll',
        "An enormous mossy troll under the arch, holding his jaw.",
        (306, 190),
        'troll',
        [
            I(
                'look',
                ADVANCE(
                    'troll_look',
                    [
                        PLAY_ANIM('troll', [1, 1, 0], 1.5),
                        SAY(
                            "A troll, sat under the arch with his chin in his hand. He keeps poking one gold tooth with his tongue, wincing, and doing it again."
                        ),
                    ],
                    SAY("There's moss on him older than Brindlemarch. And one gold tooth, and it's killing him."),
                ),
            ),
            I(
                'hand',
                [
                    POSE(STEP('startle', 0.7), facing='right'),
                    PLAY_ANIM('troll', [1, 0], 1.5),
                    BY(TROLL, "Touch me and I'll have your arm for a toothpick. I need a toothpick."),
                ],
            ),
            I('talk', T_ASK, [F('met_troll')]),
            I(
                'talk',
                [
                    SF('met_troll'),
                    TALK(BY(TROLL, "Toll."), SAY("Good evening. What is it?"), BY(TROLL, "It's toll. And it's not a good evening. It's this tooth.")),
                ],
            ),
            I(
                'use_item',
                [
                    SF('met_troll'),
                    SEQ(  # held to its end, so the pliers never come out before he has said he's numb
                        BEAT(
                            POSE(
                                STEP('offer_cloves', 0.6),
                                STEP('offer_cloves', 0.4, HIDE('troll'), SHOW('troll_take')),  # his great palm comes out under it
                                STEP('offer_open', 0.7, SHOW('twist'), REM('cloves'), SF('troll_numb'), sound='paper'),
                                facing='right',
                                then=[HIDE('twist'), HIDE('troll_take'), SHOW('troll_chew'), *SFX('munch')],
                            )
                        ),
                        BEAT(HIDE('troll_chew'), SHOW('troll_numb'), BY(TROLL, "Tastes like Christmath."), wait=4.3),
                        BEAT(BY(TROLL, "I can't feel my face. Whose face is this?"), after_voice=True, wait=0.35),
                        BEAT(SAY("That's the idea. Say \"ah\"."), after_voice=True, wait=0.35),
                        locked=True,
                    ),
                ],
                item='cloves',
            ),
            I('use_item', BY(TROLL, "You come at me with those pliers, I'll bite 'em. Not while I can feel it."), item='pliers'),
            I('use_item', BY(TROLL, "Pan. What's in it? Nothing? Then why're you showing me a pan."), item='skillet'),
            I('use_item', BY(TROLL, "Is that me? No wonder nobody visits."), item='skillet_bright'),
            I('use_item', BY(TROLL, "I'm a TROLL. I've got sand. I've got sand in places you haven't got."), item='sand'),
            I('use_item', SAY("Stop up a tooth that sore with wax, and he'd stop me up with a bridge."), item='wax'),
        ],
        sprite_kw=tk(0, sequence=[0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0], frame_rate=1.2),
        fallbacks={
            'use_item': [
                {'text': "He looks it over from both sides, and shakes his head. It isn't toll.", 'react': {'frames': [1, 0], 'fps': 1.5}},
                "He'd only have to chew it, and he can't chew.",
                "He holds it up against his bad tooth, waits, and gives it back.",
            ]
        },
        **troll_kw,
    ),
    who(
        'troll_chew',
        'Troll',
        "Mossback, chewing.",
        (306, 190),
        'troll',
        [I('look', SAY("He's thinking about it with his whole face."))],
        visible=False,
        sprite_kw=tk(0, sequence=[2, 3], frame_rate=3),
        **troll_kw,
    ),
    still('troll_lean', 'Troll', 'troll_lean', at=(306, 190), frame=0, visible=False, speaker=TROLL, filter='brightness(0.92)'),
    still('troll_amazed', 'Troll', 'troll_lean', at=(306, 190), frame=1, visible=False, speaker=TROLL, filter='brightness(0.92)'),
    who(
        'troll_numb',
        'Troll',
        "Mossback, numb and dreamy, with his mouth hanging open.",
        (306, 190),
        'troll',
        [
            I('look', SAY("His eyes have gone two different ways, and his mouth's wide open. There's the tooth. There's my moment.")),
            I('hand', REACH('right', SAY("Not with my fingers. That's what pliers are for."))),
            I('talk', BY(TROLL, "Hullo, tinker. You're nice. You've got a nice hat.")),
            I('use_item', [SCORE('tooth', 4), PULL], item='pliers'),
            I('use_item', BY(TROLL, "Snip, snip. Hee hee."), item='snips'),
        ],
        visible=False,
        sprite_kw=tk(0, frame_when=[{'when': [], 'frame': 4}]),
        fallbacks={
            'use_item': [
                "He beams at it. No, it's the pliers I want.",
                "He admires the thing next to it.",
                "One job at a time. That tooth won't be numb for ever. Well, it might.",
            ]
        },
        **troll_kw,
    ),
    who(
        'troll_free',
        'Mossback',
        "Mossback, a troll without a care.",
        (306, 190),
        'troll',
        [
            I('look', SAY("Mossback. There's a gap where that tooth was, and he's whistling through it.")),
            I(
                'hand',
                POSE(
                    STEP('offer_open', 0.5),
                    STEP('offer_open', 0.3, HIDE('troll_free'), SHOW('troll_take')),
                    STEP('offer_open', 1.1, sound='creak'),
                    facing='right',
                    then=[HIDE('troll_take'), SHOW('troll_free'), SAY("We shake on it. I get my hand back, and all the fingers.")],
                ),
            ),
            I(
                'talk',
                [
                    PLAY_ANIM('troll_free', [6, 6, 5], 1.5),
                    BY(TROLL, "Something flew over. Shouting the time. Had the time WRONG. Off you go, tinker. Mind the step."),
                ],
                [F('witch_gone'), NF('mossback_told')],
            ),
            I(
                'talk',
                ADVANCE(
                    'troll_quiet',
                    BY(TROLL, "Nobody's humming, over there. I can hear my own river."),
                    BY(TROLL, "I ate a pear. I ate a pear on BOTH sides."),
                ),
                [F('witch_gone')],
            ),
            I(
                'talk',
                ADVANCE(
                    'troll_after',
                    BY(TROLL, "Go on over. Mind the step."),
                    BY(TROLL, "She's not a neighbour. She borrowed a cup of children once. Didn't bring it back."),
                    BY(TROLL, "I ate a pear. I ate a pear on BOTH sides."),
                ),
            ),
            I('use_item', BY(TROLL, "I don't want it back. I'll be sick."), item='gold_tooth'),
        ],
        visible=False,
        sprite_kw=tk(0, sequence=[6, 5, 5, 5, 5, 5, 5, 5], frame_rate=0.7),
        fallbacks={
            'use_item': [
                "He pushes it back at me with one finger. I've paid.",
                "He gives it a long look, one finger up, and forgets what the finger was for.",
                "He looks pleased to be asked, and shakes his head till the moss comes off.",
            ]
        },
        **troll_kw,
    ),
    still('troll_up', 'Troll', 'troll_reach', at=(306, 190), visible=False, frame=0, speaker=TROLL, filter='brightness(0.92)'),
    still('troll_flick', 'Troll', 'troll_reach', at=(306, 190), visible=False, frame=2, speaker=TROLL, filter='brightness(0.92)'),
    still(
        'troll_take',
        'Troll',
        'troll_take',
        at=(306, 190),
        visible=False,
        speaker=TROLL,
        filter='brightness(0.92)',
        frame_when=[{'when': [F('toll_paid')], 'frame': 1}, {'when': [], 'frame': 0}],  # with the tooth, and shaking on it without
    ),
    still('twist', 'Twist of Cloves', 'cloves_twist', at=(222, 161), visible=False, layer='front'),
    still('troll_down', 'Troll', 'troll_reach', at=(306, 190), visible=False, frame=1, speaker=TROLL, filter='brightness(0.92)'),
    *creature(
        'bridge_frog',
        'Frog',
        "A frog on the bank.",
        G(140, 226),
        "A frog on the bank, looking at the river. It's jumped once already. You can tell by the look on its face.",
        "It leaps, and thinks better of the river halfway.",
        [SAY("\"Croak.\" That's more than I got from the mayor."), *SFX('frog')],
        sheet('sprites/frog.png', root=SCN, sequence=IDLE_SEQ['frog'], pass_through=False, hit_min=34, flip=True),
        stateless=True,
        flee=([G(166, 212), G(186, 222), G(182, 246), G(176, 292)], 1.4, 'right'),  # for the river, and half way there down past our feet instead
        fly=sheet('sprites/frog_leap.png', root=SCN),
        size=(26, 24),
    ),
]
if drawn('cuckoo'):
    bridge.append(still('cuckoo_over', 'Cuckoo', 'cuckoo', at=(470, 40), visible=False, frame_rate=6))
# one beat on the way home, once, and nobody has to stop for it
BRIDGE_OUT = {  # going out for the last time: his word on it
    'id': 'out_bridge',
    'trigger': ALL(
        INV('bridge'), F('toll_paid'), HAS('jar_seeds'), NHAS('gold_tooth'), NF('witch_gone')
    ),  # the tooth traded: he has been away and back
    'one_shot': True,
    'effects': [SF('troll_after_1'), DELAY(1.2, [PLAY_ANIM('troll_free', [6, 6, 5], 1.5), BY(TROLL, "Go on over. Mind the step.")])],
}
BRIDGE_ERRAND = {  # back with the wax: she is still counting
    'id': 'errand_bridge',
    'trigger': ALL(INV('bridge'), F('cat_happy'), HAS('wax'), F('witch_counting'), NF('jar_open')),
    'one_shot': True,
    'effects': [DELAY(1.2, [PLAY_ANIM('troll_free', [6, 6, 5], 1.5), BY(TROLL, "She's still at it. I can hear the sevens from here.")])],
}
OVER = "Something flew over. Shouting the time. Had the time WRONG. Off you go, tinker. Mind the step."
BRIDGE_HOME = {
    'id': 'home_bridge',
    'trigger': ALL(INV('bridge'), F('witch_gone')),
    'one_shot': True,
    'effects': [
        SEQ(
            BEAT(
                SF('mossback_told'),
                # she waits beyond the frame till he is down on the bank: over the span her way lies through his hat
                *RUN(
                    'cuckoo_over',
                    (500, 44),
                    [(520, 44)],
                    3.7,
                    facing='left',
                    then=[
                        MOVE_OBJ(
                            'cuckoo_over', [G(*p)[:2] for p in ((330, 44), (220, 28), (110, 44), (-30, 20))], 2.8, facing='left', hide_at_end=True
                        ),
                        *SFX('cuckoo'),
                    ],
                ),
            ),
            BEAT(
                IF(
                    [INV('bridge')],
                    [
                        POSE(STEP('jar_on', clip_seconds(OVER, 0.5)), facing='right', holds=True),
                        PLAY_ANIM('troll_free', [6, 6, 5], 1.5),
                        BY(TROLL, OVER),
                    ],
                ),
                wait=5.6,  # once he is over and has stopped
            ),
        )
    ],
}
_by = {o['id']: o for o in bridge}
_by['far_road']['interactions'] = json.loads(json.dumps(_by['span']['interactions']))
bridge_hints = [  # the last one that holds is the one said: in the order the evening goes, errands last
    H(
        "Somebody large lives under that bridge. I should pass the time of day before I walk on his roof.",
        [NF('met_troll')],
        nudge="There's a bridge, and there's always somebody under a bridge.",
    ),
    H(
        "The way's open. Over the bridge, and mind the step.",
        [F('toll_paid')],
        nudge="He's done with me, and I've no more teeth to pull.",
    ),
    H(
        "I'd sooner ask in the churchyard about witches before I call on one. West.",
        [F('toll_paid'), NF('lore_seeds'), NF('seeds_down')],
        nudge="The way's open, and I don't know the first thing about who's at the end of it.",
    ),
    H(
        "A gold tooth. That'll be worth something to somebody, and I've still not been up the clock tower.",
        [F('toll_paid'), HAS('gold_tooth'), NF('met_glint')],
        nudge="One gold tooth, and nobody to swap it with. Yet.",
    ),
    H(
        "A gold tooth. There's a thief up in the bell loft who likes things that shine.",
        [F('toll_paid'), HAS('gold_tooth'), F('met_glint')],
        nudge="One gold tooth. Who do I know with standards?",
    ),
    H(
        "That's good gritty sand. You could bring anything up bright with that, even my pan.",
        [F('toll_paid'), NHAS('sand'), NHAS('skillet_bright')],
        nudge="There's something on that beach I'd be glad of later.",
    ),
    H(
        "Seeds, Absalom said, and I've none. There's a cloud of them back at the fair.",
        [F('lore_seeds'), NF('seeds_down'), NHAS('jar_seeds')],
        nudge="She has to come out, and she has to stay out. What have I brought to keep her?",
    ),
    H(
        "It's his tooth that's the trouble. Somebody at a fair will sell something for a tooth.",
        [F('met_troll'), NHAS('cloves'), NF('troll_numb'), NF('read_sign')],
        nudge="I wonder what folk take for a toothache round here.",
    ),
    H(
        "It's his tooth that's the trouble. The cider-wife's sign says cloves are for the toothache.",
        [F('met_troll'), NHAS('cloves'), NF('troll_numb'), F('read_sign')],
        nudge="I read something about toothache, not an hour ago. Or no time at all ago.",
    ),
    H(
        "The cloves, for his tooth.",
        [F('met_troll'), HAS('cloves'), NF('troll_numb')],
        nudge="I've a twist of something in my pocket that stops a tooth from minding.",
    ),
    H("He's numb. The pliers, now, before he can feel it.", [F('troll_numb'), NF('toll_paid')], nudge="He said not while he could feel it."),
    H(
        "Over the bridge to the fen. I've seeds to keep her busy.",
        [F('toll_paid'), F('lore_seeds'), HAS('jar_seeds')],
        nudge="The way's open. Have I got everything Absalom said?",
    ),
    H(
        "Over the bridge. The seeds are down, and she only wants calling.",
        [F('toll_paid'), F('seeds_down'), NF('witch_counting'), NHAS('gold_tooth')],
        nudge="It's all laid out for her over there.",
    ),
    H("Over the bridge. She's still counting.", [F('witch_counting'), NHAS('jar_tick')], nudge="There's nobody in, over there, but a cat."),
    H(
        "West, to the fair, for a lump of beeswax.",
        [F('cat_happy'), NHAS('wax'), NF('jar_open')],
        nudge="I want something the size of an ear. Two of them.",
    ),
    H("West, and home, before he frets himself out of the jar.", [HAS('jar_tick'), F('witch_gone')], nudge="He wants his sister."),
    *HE_IS_HOME("Home"),
]
