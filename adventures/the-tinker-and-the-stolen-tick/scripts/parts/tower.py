"""The Clock Tower: Tock, the quest, the two warnings; at the end the Tick set home and the clock wound."""

from .shared import *

TOCK_ASK = DLG(
    '"One thing. At a time. If you please."',
    [
        CH(
            '"Who are you?"',
            [BY(TOCK, "Tock. I go second. It is a responsible position. My brother is the Tick. He goes first, and never looks where.")],
            words="Who are you?",
        ),
        CH(
            '"Where\'s your brother now?"',
            [BY(TOCK, "Out on the fen. In her parlour. In a jar. I can hear him from here. He is... hurrying. He was never meant to do it alone.")],
            [NF('jar_open')],
            words="Where's your brother now?",
        ),
        CH(
            '"How do I carry a tick?"',
            [BY(TOCK, "In something with a lid. He is quick. Something you can see through, or he frets.")],
            [NF('jar_open')],
            words="How do I carry a tick?",
        ),
        CH(
            '"What happens if I just open her jar?"',
            [
                TALK(
                    BY(TOCK, "Don't. She keeps a whole kingdom's ticking in there. You would be an old man before the lid was off."),
                    BY(TOCK, "It is what she's stored that will hurt you. On his own, he is only a tick."),
                )
            ],
            [NF('jar_open')],
            words="What happens if I just open her jar?",
        ),
        CH(
            '"And the winding key?"',
            [BY(TOCK, "Up. In a beak. The moment the clock stopped, in she came. She likes things that shine, and she doesn't like to be asked.")],
            [NHAS('winding_key')],
            words="And the winding key?",
        ),
    ],
    return_=True,
    speaker=TOCK,
    leave_label='"I\'ll fetch him home."',
)

WORKS = G(248, 128)[:2]
_said = dict(after_voice=True, wait=0.35)
QUEST = SEQ(  # the camera goes in on her for what has been taken, and comes back out for the warning
    BEAT(
        SF('met_tock'),
        SCORE('met_tock', 2),
        TRAVERSE([G(170, 214)], 0.9, 'walk', facing='right', from_here=True),
        BY(TOCK, "You. Are. Late."),
    ),
    BEAT(SAY("I'm the only one who isn't."), **_said),
    BEAT(BY(TOCK, "That is true. You have iron on you. Her spells slide off it. I beg your pardon. I am Tock. I'm half of myself."), **_said),
    BEAT(
        ZOOM(WORKS, 1.3, 2.4),
        BY(
            TOCK,
            "Mother Nettlebone has taken the Tick out of the clock. She turned three hundred this evening, and she doesn't care to turn anything else.",
        ),
        **_said,
    ),
    BEAT(
        BY(TOCK, "Bring my brother home. In something with a lid. And find the winding key. It went up to the loft. In a beak.", journal=True),
        **_said,
    ),
    BEAT(SAY("A tick and a key. I've had worse mending jobs. I once had a bishop's kettle."), **_said),
    BEAT(
        ZOOM(WORKS, 1, 1.8),
        BY(
            TOCK,
            "One warning. Don't open her jar with your ears open. A whole kingdom's ticking, all at once. It would age you to dust.",
            journal=True,
        ),
        **_said,
    ),
)

from .loft import UP
from .opening import FINALE


def winds(walk=None):
    """The key in the hole and round. walk: the seconds it takes him to the hole from where the click has him standing."""
    return SEQ(
        *([BEAT(TRAVERSE([G(314, 213)], walk, 'walk', facing='right', from_here=True))] if walk else []),
        BEAT(
            POSE(STEP('wind_key', 0.7, sound='key_in'), STEP('wind_key', 2.67, sound='ratchet'), facing='left', then=[SHOW('key_in_works')]),
            wait=walk or 0,
        ),
        BEAT(BY('Tock, winding', "Ready? After you.", lock=True, position='bottom'), ZOOM(WORKS, 1.4, 1.6), wait=3.5),
        BEAT(
            SF('works_going'),
            PLAY_ANIM('jar_on_works', [0, 1] * 8, 5),
            PLAY_ANIM('tock', [1, 1, 1, 1, 1, 1], 1.4),
            *SFX('tick_tock'),
            after_voice=True,
            wait=0.25,
        ),
        BEAT(*SFX('tick_tock'), wait=2.7),
        BEAT(CUE('fade_to_black', seconds=0.12, hold=0.3, fade_back=0.12), wait=1.5),  # the film opens out of the dark
        BEAT(*FINALE(), wait=0.14),
        locked=True,
    )


WIND, OVER_AND_WIND = winds(), winds(1.7)
SET_HIM_DOWN = [
    TRAVERSE(
        [G(183, 214)],
        0.5,
        'walk',
        facing='right',
        from_here=True,
        then=[
            POSE(
                STEP('set_jar_0', 0.9),
                STEP('set_jar_1', 0.7, REM('jar_tick'), SHOW('jar_down'), SF('tick_home'), SF('met_tock'), SCORE('met_tock', 2), sound='glass'),
                STEP('show_jar', 1.2, HIDE('jar_down'), SHOW('jar_on_works'), sound='cork'),  # and out he comes, the empty jar in his hands
                facing='right',
                then=[
                    PLAY_ANIM('tock', [1, 1, 1, 1, 1], 2),
                    TALK(
                        BY(TOCK, "There you are. You're fast."),
                        SAY("He's always been fast, by the sound of it."),
                        BY(TOCK, "I know. Isn't it dreadful? Oh, I have missed it. Now: the key, if you have it."),
                    ),
                ],
            )
        ],
    )
]
NOT_YET = BY(TOCK, "Not yet. There is nothing in there to run. You'd only strip the teeth. First, my brother.")
# the last two things, on whatever part of the clock he puts them to
GIVEN = [
    I('use_item', SET_HIM_DOWN, item='jar_tick'),
    I('use_item', NOT_YET, [NF('tick_home')], item='winding_key'),
    I('use_item', [SCORE('home', 1), OVER_AND_WIND], item='winding_key'),
]

tower = [
    way_out(
        'tower_out',
        'Way Out',
        "Back out onto the green, and all that lovely quiet.",
        (24, 66, 76, 226),
        (50, 218, 'left'),
        [(50, 218), (34, 212), (22, 208)],
        'green',
        (114, 200),
        arrow='left',
        talk="I'll be in and out. Mind the draught.",
    ),
    obj(
        'ladder',
        'Ladder',
        "A ladder up to the bell loft.",
        *BOX(354, 8, 414, 206),
        [
            I('look', SAY("A ladder, up through the ceiling to the bells. There's something up there going \"chack\".")),
            *[I(v, UP) for v in ('move', 'hand')],
            I('talk', SAY("Chack yourself.")),
        ],
        color=NAV_COLOR,
        walk_to=G(389, 212, 'up'),
        look_range=False,
        exit_arrow='up',
    ),
    obj(
        'sunbeam',
        'Sunbeam',
        "A shaft of gold light, full of dust that's forgotten to fall.",
        *BOX(108, 4, 200, 108),
        [
            I('look', SAY("Dust in a sunbeam, and not a speck of it falling. You could comb it.")),
            I('hand', REACH('right', SAY("I put a hand in. It leaves a hand-shaped hole."), set_='pluck')),
            I('talk', SAY("As you were.")),
        ],
        walk_to=G(160, 218, 'right'),
        look_range=False,
    ),
    still('dust', 'Hanging Dust', 'hanging_dust', layer='floor'),
    obj(
        'works',
        'Clockwork',
        "The works of the Great Clock: wheels, drums and weights, all stopped.",
        *BOX(168, 48, 328, 204),
        [
            I('look', SAY("It's got its reason back, grinning, in the middle of it. All it wants is winding."), [F('tick_home')]),
            I(
                'look',
                SAY("Oh, that's lovely work. Oak and brass, every tooth cut by hand. There's nothing broken. It's just got no reason to go round."),
            ),
            I('hand', REACH('right', SAY("I give the big wheel a push. It gives me a look."), set_='pluck', sound='tooth_creak')),
            I('talk', SAY("One minute to seven. I'd not get comfortable, friend."), [F('tick_home')]),
            I('talk', SAY("You and me both, friend. One minute to seven, and nowhere to be.")),
            *GIVEN,
            I('use_item', SAY("Nothing here wants pliers. Every tooth's sound."), item='pliers'),
            I('use_item', SAY("Wax won't make it go. It'd only go quietly."), item='wax'),
        ],
        walk_to=SPOT('pluck', 188, 0, 'right', floor_y=216),  # the rim of the big wheel at his hand
        look_range=False,
    ),
    obj(
        'keyhole',
        'Winding Hole',
        "A brass plate with a big keyhole.",
        *BOX(280, 120, 312, 150),
        [
            I(
                'look',
                SAY("Where the winding key goes. I could get my thumb in that keyhole. What I can't get in it is a key."),
                [NHAS('winding_key')],
            ),
            I('look', SAY("Where the winding key goes. And here's me with a winding key.")),
            I('hand', SAY("I've a key for that now."), [HAS('winding_key')]),
            I('hand', SAY("My finger's the wrong shape, and I'm fond of it.")),
            I('talk', SAY("Anybody in there? Just the dark.")),
            *GIVEN[:2],
            I('use_item', [SCORE('home', 1), WIND], item='winding_key'),
        ],
        walk_to=G(314, 213, 'left'),
        look_range=200,
    ),
    who(
        'tock',
        'Tock',
        "A small brass creature with a round white face, sitting alone in the clock.",
        (247.5, 150),
        'tock',
        [
            I(
                'look',
                SAY(
                    "A little walnut of a thing with a face as round and white as a dial, sat in the works with her hands in her lap. She's looking at the place beside her."
                ),
                [NF('tick_home')],
            ),
            I('look', SAY("Tick and Tock, side by side. It's like looking at a full set of spoons.")),
            I(
                'hand',
                [
                    REACH('right', SAY("I offer her a finger. She shakes it. Once. Precisely."), set_='pluck', whole=True),
                    PLAY_ANIM('tock', [1] * 10, 2),
                ],
                [F('met_tock')],
            ),
            I('hand', REACH('right', SAY("I wouldn't. She looks as though she'd wind up."), set_='startle', seconds=0.6)),
            I('talk', BY(TOCK, "Now the key. It is up. In a beak."), [F('tick_home'), NHAS('winding_key')]),
            I('talk', BY(TOCK, "Now the key. In the hole. To the right. Until it argues."), [F('tick_home')]),
            I(  # he went out by himself and never asked in here first
                'talk',
                TALK(
                    BY(TOCK, "You have iron on you, and my brother in a jar. I am Tock. I'm half of myself. Set him down."),
                    deeds=[SF('met_tock')],
                ),
                [HAS('jar_tick'), NF('met_tock')],
            ),
            I('talk', BY(TOCK, "I can hear him. In your jar. Do not stand there. Set him down."), [HAS('jar_tick')]),
            I('talk', TOCK_ASK, [F('met_tock')]),
            I('talk', QUEST),
            I(
                'use_item',
                SET_HIM_DOWN,
                item='jar_tick',
            ),
            I('use_item', BY(TOCK, "A lid. Good. Now put my brother in it."), item='jar'),
            I('use_item', BY(TOCK, "A dandelion clock. No relation."), item='jar_seeds'),
            I('use_item', [SCORE('home', 1), OVER_AND_WIND], [F('tick_home')], item='winding_key'),  # she asked for it: his hand does the rest
            I('use_item', BY(TOCK, "That is the one. Keep it safe. He first, then the key. It has always been that order."), item='winding_key'),
            I('use_item', BY(TOCK, "In your ears. Not mine. I like to hear myself coming."), item='wax'),
        ],
        size=(70, 90),
        sprite_kw={
            'speaker': [TOCK, 'Tock, winding'],
            'filter': 'brightness(0.95)',
            'talk': talk_sheet('tock'),
            'frame_when': [{'when': [F('tick_home')], 'frame': 1}],
            'sequence': [0, 0, 0, 0, 2, 0, 3, 0, 2, 0, 3, 0, 0, 0],  # her heels against the case, in time
            'frame_rate': 2.4,
            'hit_min': 60,
        },
        walk_to=SPOT('pluck', 230, 119, 'right', floor_y=208),  # his finger where her hand comes up to it
        talk_range=170,
        fallbacks={
            'use_item': [
                {'text': "She looks at it for exactly one second. Then she looks at me.", 'voice': None},
                "She says it's very nice, and is it her brother? It isn't.",
            ]
        },
    ),
    still(
        'works_wheels',
        'Clockwork',
        'works_wheels',
        layer='floor',
        filter='none',  # they are part of the painting: the room's dimming of its figures turned them brown
        frame_when=[{'when': [NF('works_going')], 'frame': 0}],
    ),
    still('jar_down', 'The Tick in a Jar', 'jar_on_works', at=(218, 150), visible=False),
    who(
        'jar_on_works',
        'The Tick',
        "The Tick, out of his jar, beside his sister.",
        (221, 150),
        'tick',
        [
            I('look', SAY("Stood as near her as he can get. He's hardly blurred at all.")),
            I(
                'hand',
                [
                    SAY("He's put where he belongs. I'll not be the second one to shift him."),
                    PLAY_ANIM('jar_on_works', [0, 1, 0, 1], 7),
                    *SFX('tick_zip'),
                ],
            ),
            I('talk', SAY("Nearly there, I tell him. He knows. He always knows to the second.")),
            I('use_item', [SCORE('home', 1), OVER_AND_WIND], item='winding_key'),
        ],
        size=(44, 60),
        sprite_kw={'filter': 'none', 'sequence': [1, 1, 1, 0, 1, 0], 'frame_rate': 3},
        visible=False,
        walk_to=G(212, 216, 'up'),
        look_range=False,
    ),
    still('key_in_works', 'Winding Key', 'key_in_works', visible=False),
    obj(
        'tools',
        "Clockmaker's Tools",
        "Hammers and pincers on the wall, all in order of size.",
        *BOX(426, 94, 474, 190),  # both racks, and the coil of rope on its peg
        [
            I('look', SAY("Somebody's hung those in order of size. I could be happy here.")),
            I('hand', SAY("Another man's tools. You don't. You just don't.")),
            I('talk', SAY("Evening, all.")),
        ],
        walk_to=G(418, 218, 'right'),
    ),
    obj(
        'barrel',
        'Cobwebbed Barrel',
        "An old barrel with a cobweb on it.",
        *BOX(444, 160, 480, 232),
        [
            I('look', SAY("Tallow for the gears. The spider's been at it longer than the clockmaker.")),
            I('hand', SAY("I'd have to go through the spider, and she's only just got it how she likes it.")),
            I('talk', SAY("No, you stay there.")),
        ],
        walk_to=G(418, 226, 'right'),
    ),
    *creature(
        'tower_mouse',
        'Mouse',
        "A mouse on the works.",
        G(262, 206),
        "A mouse, running along the bottom beam, having the time of its life now there's nothing to dodge.",
        "Gone under the oak. There's a crumb on my side of it, and he's thinking.",
        "Enjoy it. It'll be all teeth again by seven.",
        sheet('sprites/mouse.png', root=SCN, sequence=IDLE_SEQ['mouse'], pass_through=False, hit_min=34),
        stateless=True,
        enter=([G(330, 206)], 1.6, 'left'),
        flee=([G(150, 204), G(96, 206)], 1.3, 'left'),
        size=(24, 20),
    ),
]
for o in tower:  # no silent None voices in pools
    for pool in o.get('fallbacks', {}).values():
        for i, l in enumerate(pool):
            if isinstance(l, dict) and l.get('voice', 1) is None:
                pool[i] = l['text']
tower_hints = [
    H(
        "There's somebody small sat in the works. I should have a word with her.",
        nudge="It's a clock with a face in it. Two, if you count the big one.",
    ),
    H(
        "Up the ladder for the key, or out along the east road for the Tick. The goose might know what's out there.",
        [F('met_tock')],
        nudge="A key up a ladder, and a brother out on the fen.",
    ),
    H(
        "That's the key. Now her brother: east, past the wolf and over the bridge.",
        [HAS('winding_key'), NHAS('jar_tick')],
        nudge="One of two. The other one ticks.",
    ),
    H(
        "There's a magpie up there with the key. She'll only take gold for it.",
        [F('met_glint'), NHAS('winding_key'), NHAS('gold_tooth')],
        nudge="Gold. I don't know anybody with gold. Yet.",
    ),
    H(
        "There's a magpie up there with the key. She'll only take gold for it.",
        [F('met_glint'), F('met_troll'), NHAS('winding_key'), NHAS('gold_tooth')],
        nudge="Gold. Who do I know with gold in their mouth?",
    ),
    H(
        "Up the ladder with the tooth. Whoever took that key likes things that shine.",
        [HAS('gold_tooth'), F('met_tock')],
        nudge="I've something shiny in my pocket, and it isn't mine to keep.",
    ),
    H("Set the jar down beside Tock. They've waited long enough.", [HAS('jar_tick')], nudge="There's a space beside her just his size."),
    H(
        "The winding key, in the brass plate. To the right, until it argues.",
        [F('tick_home')],
        nudge="Two of them, side by side. All it wants now is winding.",
    ),
    H(
        "He's home, but there's no winding him without the key. Glint has it, up in the loft.",
        [F('tick_home'), NHAS('winding_key')],
        nudge="Tick, tock, and no key. Up. In a beak.",
    ),
]


# with something for the clock in his hand he goes straight to where it is done, and not by way of a look at it
for o in tower:
    if o['id'] in ('tock', 'works', 'keyhole', 'jar_on_works'):
        at = lambda *p: dict(zip(('x', 'y', 'facing'), G(*p)))
        o['walk_to_variants'] = [
            {'when': [HAS('jar_tick')], 'walk_to': at(183, 214, 'right')},
            {'when': [F('tick_home'), HAS('winding_key')], 'walk_to': at(314, 213, 'left')},
        ]
