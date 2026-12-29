"""The Crossroads: Gentleman Grisle, the shortcut, and what he cannot help."""

from .shared import *

IT_IS_ROUND = "It's round, isn't it. Whatever you have in that jar. It's round, and it's going. No. I'm not looking. Take it away."

WOLF_AT, BALL_LAND = (330, 160), (412, 212)
BALL_LEFT = (290, 226)  # at his feet, where he lets it go
STOOP = SPOT('kneel', BALL_LEFT[0] - 3, BALL_LEFT[1] - 4, 'right', floor_y=230)
SPOT_THROW = G(204, 226, 'right')


PITY, LAST_ONE = "Oh, for pity's sake.", "This is the last time. ...Is it a high one?"


def FETCH(first, last=False):
    """The ball goes past him; he argues with himself, and loses."""
    after = (
        [TALK(BY(WOLF, "I am not a dog."), BY(WOLF, "You will tell no one."), SAY("Tell them what? ...Good boy."), deeds=[], lock=True)]
        if first
        else []
    )
    return SEQ(
        BEAT(POSE(STEP('throw', 1.1, sound='throw'), facing='right'), REM('ball')),
        BEAT(
            *RUN('ball_fly', (262, 150), [(300, 118), (372, 150), BALL_LAND], 0.9),
            *(
                [HIDE('grisle'), SHOW('grisle_prick'), BY(WOLF, "I am not a dog. I am NOT a...")]
                if first
                else [BY(WOLF, RETAKE(LAST_ONE) if last else PITY)]
            ),
            wait=0.5,
        ),
        BEAT(
            *([HIDE('grisle_prick')] if first else [HIDE('grisle_sulk')]),
            *RUN(
                'grisle_run',
                (330, 176) if first else (300, 206),
                [(372, 190), BALL_LAND],
                0.9,
                facing='right',
                then=[
                    HIDE('grisle_run'),
                    HIDE('ball_fly'),
                    *RUN(
                        'grisle_trot',
                        BALL_LAND,
                        [(350, 224), (304, 226)],
                        1.1,
                        facing='right',
                        then=[HIDE('grisle_trot'), SHOW('grisle_shame'), MOVE_OBJ('ball_fly', [G(*BALL_LEFT)[:2]], 0), SHOW('ball_fly')],
                    ),
                ],
            ),
            *SFX('scrabble'),
            after_voice=True,
            wait=0.1,
        ),
        BEAT(*SFX('whine'), wait=2.6),
        BEAT(  # back to his place at the verge, and the ball left where he dropped it
            HIDE('grisle_shame'),
            *RUN('grisle_back', (304, 226), [(300, 204)], 0.5, facing='right', then=[HIDE('grisle_back'), SHOW('grisle_sulk')]),
            wait=1.7,
        ),
        BEAT(
            TRAVERSE(
                [STOOP[:2]],
                0.8,
                'walk',
                facing='right',
                from_here=True,
                then=[
                    POSE(
                        STEP('kneel', 0.45),
                        STEP('kneel', 0.45, HIDE('ball_fly'), ADD('ball'), *([SF('wolf_fetched'), SCORE('wolf', 3)] if first else []), sound='pluck'),
                        facing='right',
                    )
                ],
            ),
            wait=0.6,
        ),
        BEAT(*(after or [FACE_US]), wait=2.0),
        locked=True,
    )


LARDER = SEQ(
    BEAT(
        TRAVERSE(
            [G(168, 214), G(155, 196)],
            0.8,
            'walk',
            facing='up',
            then=[
                TRAVERSE([G(155, 196), G(154, 166)], 1.5, 'thorns', facing='up', hide_at_end=True, fade_out=0.2),
                *SFX('brambles'),
            ],  # in, and darker as he goes
        )
    ),
    BEAT(HIDE('grisle'), SHOW('grisle_napkin'), BY(WOLF, "One does so hate to eat alone.", position='top'), wait=2.6),
    BEAT(
        HIDE('grisle_napkin'),
        SHOW('grisle_stroll'),
        MOVE_OBJ(
            'grisle_stroll',
            [G(230, 204)[:2], G(164, 196)[:2], G(158, 187)[:2]],
            2.0,
            facing='right',
            then=[
                HIDE('grisle_stroll'),
                *RUN(
                    'grisle_dim',
                    (158, 187),
                    [(156, 177)],
                    0.35,
                    facing='right',
                    then=[HIDE('grisle_dim'), *RUN('grisle_dark', (156, 177), [(154, 166)], 0.4, facing='right', hide_at_end=True)],
                ),
            ],
        ),
        after_voice=True,
        wait=0.2,
    ),
    BEAT(*SFX('gulp'), CUE('shake', shake=2), wait=3.0),
    BEAT(SHOW('boot'), MOVE_OBJ('boot', [G(176, 150), G(196, 214)], 0.7), *SFX('boot_drop'), wait=0.7),
    BEAT(
        DIE(
            'A Shortcut, He Said',
            "It was certainly short. A wolf in a waistcoat is still a wolf, and those were a great many boots. Keep to the road, and find out what he likes better than travellers.",
        ),
        wait=1.3,
    ),
    locked=True,
)
PEEK = SEQ(
    BEAT(TRAVERSE([G(168, 214), G(156, 200)], 0.8, 'walk', facing='up')),
    BEAT(*SFX('brambles'), wait=0.9),
    BEAT(TRAVERSE([G(156, 200), G(176, 218)], 0.8, 'walk', facing='left')),
    BEAT(FACE_US, SAY("That's a lot of boots. All sizes. All left behind."), wait=0.9),
    locked=True,
)

WOLF_ASK = DLG(
    '"Ask away, dear fellow. I\'ve nothing on until dinner."',
    [
        CH(
            '"Could you move, please?"',
            [
                BY(
                    WOLF,
                    "I could. But I'm so comfortable, and you're so... well turned out. The road's closed. The shortcut, on the other hand, is always open.",
                )
            ],
            words="Could you move, please?",
        ),
        CH(
            '"What\'s down this shortcut?"',
            [BY(WOLF, "Oh, brambles. Seclusion. Dinner. It comes out by the bridge, eventually. In a manner of speaking.")],
            words="What's down this shortcut?",
        ),
        CH('"Nice waistcoat."', [BY(WOLF, "Thank you. It belonged to a gentleman. He was very generous. Towards the end.")], words="Nice waistcoat."),
        CH(
            '"I hear you chase things."',
            [BY(WOLF, "Who said that? Was it a goose? It was a goose. I have never, in my life, chased anything that wasn't running away.")],
            [F('heard_wolf')],
            words="I hear you chase things.",
        ),
    ],
    return_=True,
    speaker=WOLF,
    leave_label='"I\'ll think about it."',
)

wolf_kw = dict(size=(80, 150), talk_range=170, look_range=False, walk_to=G(252, 220, 'right'))
# the tunnel's near rim, brambles and leaves, in front of whoever goes in
RIM = [
    (110, 178), (126, 166), (118, 140), (122, 116), (136, 100), (154, 96), (170, 104), (182, 124), (185, 146), (178, 168), (196, 178),
    (204, 150), (200, 110), (184, 84), (150, 68), (112, 82), (92, 120), (94, 160),
]  # fmt: skip

cross = [
    still('sign_wag', 'Signpost', 'sign_wag', layer='floor'),
    obj(
        'west_fields',
        'Cornfields',
        "The corn, off to the west, gold to the edge of the world.",
        *BOX(0, 60, 48, 148),
        [
            I('look', SAY("Barley, waiting to be told it can ripen.")),
            I('hand', SAY("Not mine. I've been chased out of riper.")),
            I('talk', SAY("Don't all wave at once.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    way_out(
        'cross_west',
        'Road to the Green',
        "The road back to Brindlemarch, and the bunting.",
        (0, 148, 34, 214),
        (26, 192, 'left'),
        [(26, 192), (6, 188), (-20, 186)],
        'green',
        (284, 254),
        arrow='left',
        talk="I'll be along.",
        view_kw={'walk_in': False},
        extra=[TRAVERSE([G(480, 220), G(440, 236), G(400, 250), G(284, 254)], 3.2, 'walk', facing='left')],  # in past his own cart, to the open grass
    ),
    way_out(
        'cross_east',
        'Road to the Bridge',
        "The road on to the river. There's mist down there, and a smell of wet troll.",
        (446, 120, 480, 204),
        (444, 196, 'right'),
        [(444, 196), (468, 188), (500, 182)],
        'bridge',
        (26, 153),
        arrow='right',
        talk="On we go, then.",
        walk_to_variants=[
            {'when': [NF('wolf_fetched')], 'walk_to': dict(zip(('x', 'y', 'facing'), G(262, 224, 'right')))}
        ],  # stopped where the paw is
        shut=[
            I(
                v,
                ADVANCE(
                    'road',
                    *(
                        BY(WOLF, line)
                        for line in (
                            "Ah, ah. That way's closed. For your own safety. I'm so very fond of tinkers.",
                            "Still closed. You'll have noticed how very still I'm sitting. It isn't easy, with things about that roll.",
                            "Closed. One doesn't like to repeat oneself to supper.",
                        )
                    ),
                ),
                [NF('wolf_fetched')],
            )
            for v in ('move', 'hand')
        ],
    ),
    obj(
        'shafts',
        'Bars of Light',
        "Low gold light between the trunks.",
        *BOX(88, 10, 200, 76),
        [
            I('look', SAY("The sun's coming in sideways, like someone who's late and hopes nobody's looking.")),
            I('hand', SAY("Warm. It's been warm on that one bit of moss for hours.")),
            I('talk', SAY("Lovely. Thank you.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    obj(
        'brambles',
        'Bramble Path',
        "A dark tunnel through the thorns.",
        *BOX(112, 88, 188, 184),
        [
            I(
                'look',
                SAY("A nice dark hole in a lot of thorns, with a little trodden path going in, and somebody's left his boots."),
                [NF('wolf_fetched')],
            ),
            I('look', SAY("Grisle's larder. The boots go back a long way.")),
            *[
                I(v, BY(WOLF, "I shouldn't. There's nothing down there but my larder, and I find I've lost my appetite."), [F('wolf_fetched')])
                for v in ('move', 'hand')
            ],
            *WARNED('bramble_warned', [PEEK], [LARDER], verb='move'),
            *WARNED('bramble_warned', [PEEK], [LARDER], verb='hand'),
            I('talk', SAY("Hello in there? ...It's a very well-fed sort of quiet.")),
            I('use_item', SAY("I'd be snipping till Michaelmas. There isn't going to be a Michaelmas, at this rate."), item='snips'),
        ],
        walk_to=G(168, 214, 'up'),
        look_range=False,
    ),
    obj(
        'signpost',
        'Signpost',
        "A crooked signpost with nothing written on it.",
        *BOX(206, 60, 264, 184),
        [
            I('look', SAY("Three arms, all blank. Somebody's painted them out, and it's somebody who'd rather you asked him the way.")),
            I(
                'hand',
                [
                    REACH('right', SAY("It turns. All of them turn. I've put it back, I think."), set_='pluck'),
                    PLAY_ANIM('sign_wag', [1, 2, 1, 0, 1, 0], 4),
                ],
            ),
            I('talk', SAY("Which way to the fen? It points at everything.")),
            I('use_item', SAY("I could pull its nails and it'd be no less use."), item='pliers'),
        ],
        walk_to=SPOT('pluck', 220, 0, 'right', floor_y=210),  # the lowest board at his fingertips
        look_range=False,
    ),
    obj(
        'toadstools',
        'Toadstools',
        "Red-capped toadstools.",
        *BOX(238, 154, 266, 178),
        [
            I('look', SAY("Red with white spots. That's nature's way of writing DO NOT.")),
            I('hand', SAY("I've made some poor choices at supper, but never one that was dressed for it.")),
            I('talk', SAY("No thank you.")),
        ],
        walk_to=G(250, 210, 'up'),
    ),
    obj(
        'stump',
        'Hollow Stump',
        "A hollow stump.",
        *BOX(404, 202, 478, 268),
        [
            I('look', SAY("A hollow stump, full of acorns. Somebody small's expecting a hard winter, if winter's still on.")),
            I('hand', SAY("Not mine. And there's an eye in there.")),
            I('talk', SAY("I was just looking.")),
        ],
        walk_to=G(384, 230, 'right'),
    ),
    who(
        'grisle',
        'Wolf',
        "A lean grey wolf in a red waistcoat, sitting across the road.",
        WOLF_AT,
        'wolf',
        [
            I(
                'look',
                SAY("A wolf. In a waistcoat. He's sat up on a rock by the bridge road, looking at me the way I look at a pie."),
                [NF('met_wolf')],
            ),
            I(
                'look',
                ADVANCE(
                    'wolf_look',
                    [
                        PLAY_ANIM('grisle', [2, 2, 2, 0], 2),
                        *SFX('acorn'),
                        SF('heard_wolf'),
                        SAY("An acorn rolls off the stump and across the road. His eyes go after it. All of him very nearly does."),
                    ],
                    SAY("Moth in the velvet, one button gone, and his tail's up behind him, twitching. He's pretending it's somebody else's."),
                ),
            ),
            I('hand', [REACH('right', BY(WOLF, "Ah. No. I do the reaching.")), PLAY_ANIM('grisle', [2, 2, 0], 2)]),
            I('talk', WOLF_ASK, [F('met_wolf')]),
            I(
                'talk',
                [
                    SF('met_wolf'),
                    TALK(
                        BY(
                            WOLF,
                            "Good evening. A traveller! On his own! How perfectly delightful. Gentleman Grisle. No T in it, if you're writing home.",
                        ),
                        SAY("I'm after the bridge."),
                        BY(
                            WOLF,
                            "The road's closed, I fear. But there's a shortcut, just through the brambles there. Very quiet. Everyone who takes it says so. Or would.",
                        ),
                    ),
                ],
            ),
            I('use_item', [SF('met_wolf'), FETCH(True)], item='ball'),
            I('use_item', BY(WOLF, "Catmint? I beg your pardon. Do I look like a cat?"), item='catmint'),
            I('use_item', BY(WOLF, "Do put that away. One thinks of blacksmiths."), item='pliers'),
            I('use_item', BY(WOLF, "I see somebody very handsome in there. Do go on."), item='skillet_bright'),
        ],
        sprite_kw={'speaker': WOLF, 'talk': talk_sheet('wolf'), 'sequence': [0, 0, 1, 1, 0, 0, 1, 1], 'frame_rate': 1.6},
        fallbacks={
            'use_item': [
                {'text': "He considers it, politely, as a side dish.", 'react': {'frames': [2, 0], 'fps': 2}},
                RE("He thanks me for it very nicely, and never takes his eyes off my wrist.", (2, 0), 1.5),
                "He gives it one sniff to see if it rolls, and is very brave about it when it doesn't.",
            ]
        },
        **wolf_kw,
    ),
    who(
        'grisle_prick',
        'Gentleman Grisle',
        "Grisle, ears up.",
        WOLF_AT,
        'wolf_prick',
        [I('look', SAY("Oh, his ears."))],
        visible=False,
        sprite_kw={'speaker': WOLF},
        **wolf_kw,
    ),
    still('grisle_run', 'Grisle', 'wolf_run', at=(330, 176), visible=False),
    still('grisle_trot', 'Grisle', 'wolf_trot', at=BALL_LAND, visible=False),
    still('grisle_back', 'Grisle', 'wolf_trot_empty', at=(304, 226), visible=False),
    still('grisle_shame', 'Grisle', 'wolf_shame', at=(304, 226), visible=False),
    still('grisle_napkin', 'Grisle', 'wolf_napkin', at=(318, 200), visible=False, speaker=WOLF),
    still('grisle_stroll', 'Grisle', 'wolf_stroll', at=(318, 200), visible=False),
    still('grisle_dim', 'Grisle', 'wolf_stroll_dim', at=(158, 187), visible=False),
    still('grisle_dark', 'Grisle', 'wolf_stroll_dark', at=(156, 177), visible=False),
    *([still('boots', 'Boots', 'boots_tunnel')] if drawn('boots_tunnel') else []),
    still('grisle_tempted', 'Grisle', 'wolf_prick', at=(300, 204), visible=False, speaker=WOLF),
    still('ball_fly', 'Red Ball', 'ball', at=(262, 150), visible=False, layer='front'),
    still('boot', 'Boot', 'boot_tossed', at=(152, 190), visible=False),
    who(
        'grisle_sulk',
        'Gentleman Grisle',
        "Grisle at the verge, looking at nothing.",
        (300, 204),
        'wolf_sulk',
        [
            I('look', SAY("He's sat down at the verge, and he won't look at me. His tail's still going.")),
            I(
                'hand',
                [
                    REACH('right', BY(WOLF, "If you pat me, I shall eat your arm. I shall be sorry, but I'll eat it.")),
                    PLAY_ANIM('grisle_sulk', [1, 0, 1], 3),
                ],
            ),
            I(
                'talk',
                BY(WOLF, IT_IS_ROUND),
                [HAS('jar_tick'), NF('grisle_heard')],
            ),
            I(
                'talk',
                ADVANCE(
                    'grisle_after',
                    BY(WOLF, "We needn't mention it."),
                    BY(WOLF, "That troll's tooth. I did offer to see to it once. But he's seen how I eat."),
                    BY(WOLF, "Go on. The road's open. Some of us are thinking."),
                ),
            ),
            I(
                'use_item',
                [
                    IF(
                        [NF('thrown_twice')],
                        [SF('thrown_twice'), FETCH(False)],
                        [
                            IF(
                                [NF('good_boy')],
                                [FETCH(False, last=True), SF('good_boy'), DELAY(5.0, [BY(WOLF, "Tinker? ...Tell no one. Please.")])],
                                [TALK(BY(WOLF, "No. No more. I've a reputation. I've a waistcoat."), SAY("Tomorrow, then."))],
                            )
                        ],
                    )
                ],
                item='ball',
            ),
            I('use_item', BY(WOLF, "It's ticking. It's round, and it's ticking. You're a cruel young man."), item='jar_tick'),
        ],
        visible=False,
        sprite_kw={'speaker': WOLF},
        size=(80, 130),
        talk_range=150,
        look_range=False,
        walk_to=G(250, 222, 'right'),
        fallbacks={
            'use_item': [
                RE("He keeps his eyes on the verge in case it's round.", (1, 0, 1), 3),
                RE("He flinches, in case I throw it, and looks sorry when I don't.", (1, 0, 1), 3),
                "He's not in the mood for presents.",
            ]
        },
    ),
    *creature(
        'cross_rabbit',
        'Rabbit',
        "A rabbit at the verge.",
        G(88, 206),
        "A rabbit, watching a wolf be a gentleman. It isn't fooled for a minute.",
        "Gone. That's the fastest thing I've seen all evening. That's the only fast thing I've seen all evening.",
        "I'd keep on this side of the road.",
        sheet('sprites/rabbit.png', root=SCN, sequence=IDLE_SEQ['rabbit'], pass_through=False, hit_min=36),
        stateless=True,
        flee=([G(40, 196), G(-24, 190)], 1.0, 'right'),
        fly=sheet('sprites/rabbit_run.png', root=SCN),
        size=(30, 40),
    ),
    *creature(
        'cross_squirrel',
        'Squirrel',
        "A squirrel on the stump.",
        G(436, 207),
        "A squirrel with an acorn. It drops one every so often, and watches the wolf not chase it.",
        "Up the birch it goes, acorn and all.",
        "Keep dropping them.",
        sheet('sprites/squirrel.png', root=SCN, sequence=IDLE_SEQ['squirrel'], pass_through=False, hit_min=34, flip=True),
        stateless=True,
        flee=([G(448, 160), G(452, 40)], 1.3, 'right'),
        size=(28, 34),
    ),
]
HOME_CROSS = [
    {  # he catches himself in the pan
        'id': 'grisle_glass',
        'trigger': ALL(INV('cross'), HAS('skillet_bright'), F('wolf_fetched'), NF('have_tick')),
        'one_shot': True,
        'effects': [DELAY(1.4, [PLAY_ANIM('grisle_sulk', [1, 0, 1], 3), BY(WOLF, "I see somebody very handsome in there. Do go on.")])],
    },
    {
        'id': 'grisle_hushed',
        'trigger': ALL(INV('cross'), F('toll_paid'), NHAS('skillet_bright'), NF('have_tick'), NF('grisle_after_1')),
        'one_shot': True,
        'effects': [SF('grisle_after_1'), DELAY(1.6, [PLAY_ANIM('grisle_sulk', [1, 0, 1], 3), BY(WOLF, "We needn't mention it.")])],
    },
    {  # sent back for the wax
        'id': 'grisle_errand',
        'trigger': ALL(INV('cross'), F('cat_happy'), NHAS('wax'), NF('jar_open')),
        'one_shot': True,
        'effects': [DELAY(1.4, [PLAY_ANIM('grisle_sulk', [1, 0, 1], 3), BY(WOLF, "Forgotten something? One does, when one's mind is on supper.")])],
    },
    {
        'id': 'grisle_ticking',
        'trigger': ALL(INV('cross'), HAS('jar_tick')),
        'one_shot': True,
        'effects': [
            SF('grisle_heard'),
            DELAY(
                1.4,
                [
                    # his ears are up before he can stop them, and down, and he looks anywhere else: timed on their own, so
                    # a skipped line lets go of the moment at once (and he is back in his sulk by then either way)
                    DELAY(1.8, [HIDE('grisle_tempted'), SHOW('grisle_sulk')]),
                    DELAY(5.7, [PLAY_ANIM('grisle_sulk', [1, 0, 1, 0, 1], 3)]),
                    SEQ(
                        BEAT(
                            SET_CHAR(sprite_set='jar_on', facing='right'),
                            HIDE('grisle_sulk'),
                            SHOW('grisle_tempted'),
                            BY(WOLF, IT_IS_ROUND, position='top'),
                        ),
                        BEAT(HIDE('grisle_tempted'), SHOW('grisle_sulk'), SET_CHAR(sprite_set='idle'), after_voice=True, wait=0.4),
                        locked=True,
                    ),
                ],
            ),
        ],
    },
]
cross_hints = [  # the last one that holds is the one said: in the order the evening goes, errands last
    H(
        "That wolf's watching the only road I want. I'd better find out what moves him.",
        nudge="He'd like me to take the shortcut. That's the best reason I've heard not to.",
    ),
    H(
        "That goose on the green has an opinion about everybody. She might have one about this wolf.",
        [F('met_wolf'), NF('heard_wolf')],
        nudge="Somebody back on the green talks about everybody.",
    ),
    H(
        "He chases anything round. I should throw the juggler's ball, and stand well back.",
        [F('met_wolf'), F('heard_wolf'), HAS('ball'), NF('wolf_fetched')],
        nudge="Round. Rolls. Can't help himself.",
    ),
    H(
        "He chases round things, and I left the juggler's ball hanging on the green.",
        [F('met_wolf'), F('heard_wolf'), NHAS('ball'), NF('wolf_fetched')],
        nudge="Something round. I saw something round, at about the height of my hat.",
    ),
    H(
        "The bridge road's clear. East, and don't look back at him. He's shy.",
        [F('wolf_fetched')],
        nudge="He's moved. I'd go before he remembers himself.",
    ),
    H(
        "West, to the churchyard. I'd like to know about witches before I meet one.",
        [F('toll_paid'), NF('lore_seeds'), NF('seeds_down')],
        nudge="Somebody ought to know what a witch can't abide.",
    ),
    H(
        "West, to the green. That tower's the one place there I've not been up.",
        [HAS('gold_tooth'), NF('met_glint')],
        nudge="Gold in my pocket. Back at the fair, somebody will want it.",
    ),
    H(
        "West, to the green. There's a magpie in the tower who'd like that tooth.",
        [HAS('gold_tooth'), F('met_glint')],
        nudge="Gold goes one way from here, and it isn't east.",
    ),
    H(
        "West, to the green, for a jar of those seeds.",
        [F('lore_seeds'), NF('seeds_down'), NHAS('jar_seeds')],
        nudge="Absalom said seeds, and I've come out without any.",
    ),
    H(
        "East, over the bridge, with my jar of seeds.",
        [F('toll_paid'), F('lore_seeds'), HAS('jar_seeds'), NHAS('gold_tooth')],
        nudge="I've something in a jar that she'll want to count.",
    ),
    H("East again. She's still counting.", [F('witch_counting'), NHAS('jar_tick')], nudge="She'll be a while yet. I needn't be."),
    H(
        "West, to the fair, for the cloves on the cider stall.",
        [F('met_troll'), NHAS('cloves'), NF('troll_numb')],
        nudge="A sore tooth that way, and the cure for it this way.",
    ),
    H(
        "West, to the chandler, for wax.",
        [F('cat_happy'), NHAS('wax'), NF('jar_open')],
        nudge="Not with my ears open. What was there at the fair to stop an ear with?",
    ),
    H(
        "West, and home. He's going round that jar like a boy with a secret.",
        [HAS('jar_tick'), F('witch_gone')],
        nudge="His sister's waiting, one road over.",
    ),
    *HE_IS_HOME("Home"),
]
