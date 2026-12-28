"""The Fair Green: the start, the hub and the payoff. Everyone in it but Jory, the goose, the donkey and the sparrows has stopped
(the ruling: not a blink until the finale)."""

from .shared import *

FROZEN = {
    'use_item': [
        "No blink. No thank you, either.",
        "I could stand here holding it out till my arm stopped as well.",
        "Nobody's hands are free, what with all the holding still.",
    ]
}


def sorry(flag, before, after, again, early=None):
    """Talk to someone he has borrowed from: the first time after the borrowing is an apology (a secret counts the four)."""
    return [
        I('talk', [SF(f'sorry_{flag}'), SAY(after)], [F(f'took_{flag}'), NF(f'sorry_{flag}')]),
        *([I('talk', SAY(early), [F(f'took_{flag}'), NF('met_tock')])] if early else []),  # before he knows what it is for
        I('talk', SAY(again), [F(f'took_{flag}')]),
        I('talk', SAY(before)),
    ]


OWN_NO = {  # what each of them would say to being handed something, if anybody could say anything
    'mayor': "I'd be interrupting. He's been building up to that word all day.",
    'farmwife': "She'd only fold it and put it in her basket.",
    'farmer': "He'd want to know what I'd want for it, and we'd be here till eight.",
    'chandler': "She'd have to weigh it first. She weighs everything.",
    'ciderwife': "She'd have it in a mug and mulled before I'd finished asking.",
    'jamseller': "He'd find a lid for it. He's that sort of man.",
    'dandelion_girl': "She'd blow on it. She's blowing on everything today.",
    'juggler': "One more thing for him to keep in the air? I haven't the heart.",
}


def person(id_, name, look, at, frame, acts, size, stand, sheet_=None, **kw):
    return who(
        id_,
        name,
        look,
        at,
        f'{sheet_ or id_}_still',
        acts,
        size=size,
        sprite_kw={'filter': 'brightness(0.74) saturate(0.95)'} if at[1] == 157 else {},
        walk_to=G(*stand),
        fallbacks={'use_item': [OWN_NO[id_], *FROZEN['use_item']]} if id_ in OWN_NO else FROZEN,
        visible_when=[NF('seven')],
        **kw,
    )


GOOSE_AT = SPOT('snip', 166, 0, 'right', floor_y=232)  # on her left, on the open grass: the ribbon at his snips
BALL_AT = (260.5, 163)
EAR_AT = SPOT('lift', 431, 208, 'right')  # Parsnip's bent ear, with her head up
PLUCK = SPOT('pluck', 260, 162, 'left')
ball_deed = lambda *d: TAKE('pluck', 'left', HIDE('low_ball'), ADD('ball'), *d, seconds=1.1, sound='pluck')

# where she is follows from how far he has got, and is only ever looked at (visible_when), so the soft-lock search never
# sees her move. She roams if she was loose before the seeds went down; cut free later than that, she stays by the stall.
GOOSE_IS = {
    'goose_free': [F('goose_free'), ANY(NF('toll_paid'), NF('goose_roams'))],
    'goose_nibble': [F('goose_free'), F('goose_roams'), F('toll_paid'), NF('seeds_down'), NF('witch_gone')],
    'goose_nap': [F('goose_free'), F('goose_roams'), F('seeds_down'), NF('witch_gone')],
    'goose_proud': [F('goose_free'), F('goose_roams'), F('toll_paid'), F('witch_gone')],
}


goose_talk = DLG(
    '"Well? I haven\'t all evening. Or rather, I have. It\'s the only thing I do have."',
    [
        CH(
            '"What do you know about the wolf?"',
            [
                BY(
                    GOOSE,
                    "Gentleman Grisle. Red waistcoat, lovely manners, ate my cousin. But roll something past him and he's a puppy. He would rather die than have it known. So I tell everybody.",
                ),
                SF('heard_wolf'),
            ],
            [F('met_wolf'), NF('wolf_fetched')],
            words="What do you know about the wolf?",
        ),
        CH(
            '"Did you see what happened?"',
            [
                BY(
                    GOOSE,
                    "I saw a green thread come in off the fen, thin as spite, and go up the tower. Then the band stopped, and the mayor stopped, and I thought: well, that's an improvement.",
                )
            ],
            words="Did you see what happened?",
        ),
        CH(
            '"Why haven\'t you stopped?"',
            [
                BY(
                    GOOSE,
                    "My dear boy. Do I look as though I know what time it is? Breakfast, not breakfast. That is a goose's clock, and nobody can steal it.",
                )
            ],
            words="Why haven't you stopped?",
        ),
        CH(
            '"I\'ve been in the churchyard."',
            [BY(GOOSE, "You've been talking to the dead. It shows. You've got moss on your cuffs and a look of having been listened to.")],
            [F('lore_done')],
            words="I've been in the churchyard.",
        ),
        CH(
            '"I\'ve got the Tick!"',
            [BY(GOOSE, "So I hear. So would everyone, if they weren't furniture. The tower is behind you.")],
            [HAS('jar_tick')],
            words="I've got the Tick!",
        ),
    ],
    return_=True,
    speaker=GOOSE,
    leave_label='"Good evening, Dame Honoria."',
)


def parsnip(id_, desc, look, hand, talk, when):
    return who(
        id_,
        'Parsnip',
        desc,
        (450, 262),
        id_,
        [
            I('look', SAY(look)),
            I('hand', [REACH('right', SAY(hand), set_='lift', seconds=1.6), PLAY_ANIM(id_, [1, 0, 1, 0, 1], 3), *SFX('donkey')]),
            I('talk', [SAY(talk), PLAY_ANIM(id_, [1, 0, 1, 0], 3)]),
        ],
        size=(120, 160),
        sprite_kw={'sequence': [0, 0, 0, 1, 0, 1, 0, 0], 'frame_rate': 1.6},
        visible_when=when,
        walk_to=EAR_AT,
        shadow=SHADOW(80),
        fallbacks={
            'use_item': [
                "She looks at it, and at me, and keeps the expression.",
                "Not for donkeys. She's not convinced.",
            ]
        },
    )


def loose_goose(id_, desc, at, look, hand, stand, height, talk=None, light=0.9):
    b = {'filter': f'brightness({light}) sepia(0.06)', 'frame_rate': 0.8}
    if talk:
        b.update(speaker=GOOSE, talk=talk)
    return who(
        id_,
        'Dame Honoria',
        desc,
        at,
        id_,
        [
            I('look', SAY(look)),
            I('hand', hand),
            I('talk', [SET_CHAR(facing=stand[2]), goose_talk]),
            I('use_item', SAY("I've done my snipping. She'll keep the feathers."), item='snips'),
        ],
        size=(80, height),
        visible_when=GOOSE_IS[id_],
        sprite_kw=b,
        walk_to=stand,
        fallbacks={'use_item': ["She's a goose of independent means now. She wants for nothing."]},
    )


HER_THANKS = [
    BY(GOOSE, "At last. I shall tell you something for that, as you seem the sort who needs telling."),
    BY(GOOSE, "That wolf at the crossroads? Chases anything round. Can't help himself. A disgrace to the waistcoat."),
]
SNIP = I(
    'use_item',
    SEQ(
        BEAT(
            POSE(
                STEP('snip', 0.6),
                STEP(
                    'snip',
                    0.7,
                    HIDE('goose'),
                    *RUN('rosette', (170, 204), [(169, 209), (168, 216)], 0.4),
                    HIDE('ribbon'),
                    SF('goose_free'),
                    IF([NF('seeds_down')], [SF('goose_roams')]),
                    SF('heard_wolf'),
                    SCORE('goose', 2),
                    sound='snip',
                ),
                facing='right',
                then=[
                    IF(
                        [F('wolf_fetched')],
                        [
                            TALK(
                                *HER_THANKS,
                                SAY("So I've found. He's asked me not to mention it."),
                                BY(GOOSE, "Then I shall have to."),
                            )
                        ],
                        [TALK(*HER_THANKS)],
                    )
                ],
            )
        ),
        locked=True,
    ),  # nobody asks her anything with the snips at her neck
    item='snips',
)

green = [
    # ── far and painted ──
    obj(
        'sky',
        'Sunset',
        "The sun, sat on the edge of the world.",
        *BOX(0, 0, 84, 64),
        [
            I('look', SAY("Red as a blacksmith's ears, and it hasn't budged since I woke up.")),
            I('hand', SAY("Out of reach, and a good thing, or I'd be up there trying to get the red off.")),
            I('talk', SAY("Lovely work. You can put it down now.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    obj(
        'cottages',
        'Cottages',
        "Thatched cottages behind the stalls.",
        *BOX(184, 60, 420, 94),
        [
            I('look', SAY("Thatch and chimneys, and somewhere in there a supper that's neither hot nor cold.")),
            I('hand', SAY("Nobody's in. Everybody's out here, being statues.")),
            I('talk', SAY("Anyone home? No. Anyone anywhere?")),
        ],
        walk_to=False,
        look_range=False,
    ),
    obj(
        'bunting',
        'Bunting',
        "Red and white flags on a string.",
        *BOX(144, 44, 298, 72),
        [
            I('look', SAY("Every flag's caught mid-flap. You could hang a hat on that breeze.")),
            I('hand', SAY("Stiff as toast. I could snap one off and butter it.")),
            I('talk', SAY("Very festive. At ease.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    obj(
        'oak',
        'Oak Leaves',
        "The old oak's branches.",
        *BOX(316, 0, 480, 60),
        [
            I('look', SAY("Not a leaf moving. I've known paintings with more wind in them.")),
            I('hand', SAY("Too high. And I'm on good terms with that tree.")),
            I('talk', SAY("Rustle if you can hear me. ...Fair enough.")),
        ],
        walk_to=False,
        look_range=False,
    ),
    obj(
        'tower_wall',
        'Clock Tower',
        "The tower of the Great Clock, honey stone from top to toe.",
        *BOX(78, 0, 158, 184),
        [
            I('look', SAY("The Great Clock of Brindlemarch. You can see it from three valleys off, and be late in all of them.")),
            I('hand', SAY("Good stone. Warm, too, on the sunny side. It's going to be warm a while.")),
            I('talk', SAY("It usually has more to say for itself.")),
            I('use_item', SAY("Right clock, wrong side. The keyhole's indoors."), item='winding_key'),
        ],
        walk_to=G(112, 194, 'up'),
        look_range=False,
    ),
    obj(
        'clock_face',
        'Clock Face',
        "The Great Clock: one minute to seven.",
        *BOX(86, 12, 139, 65),
        [
            I('look', SAY("One minute to seven, and not so much as a twitch from the hand. The clock's stopped, and it's taken everybody with it.")),
            I('hand', SAY("It's forty feet up. If it wants mending, it'll want mending from the inside.")),
            I('talk', SAY("Go on. One more minute. You were so close.")),
            I('use_item', SAY("Right clock, wrong side. The keyhole's indoors."), item='winding_key'),
        ],
        walk_to=G(112, 194, 'up'),
        look_range=False,
    ),
    obj(
        'little_door',
        'Little Door',
        "A tiny shut door under the clock face.",
        *BOX(103, 70, 125, 97),
        [
            I('look', SAY("A little door under the clock, painted shut. Folk say there was a cuckoo once, but it left over the hours.")),
            I('hand', SAY("Not without a ladder and a cuckoo.")),
            I('talk', SAY("Vacancy, by the look of it.")),
        ],
        walk_to=G(112, 194, 'up'),
        look_range=False,
    ),
    # ── ways out ──
    way_out(
        'to_church',
        'Lych-Gate',
        "The lych-gate, and the churchyard past it. Quiet at the best of times. This isn't one.",
        (24, 70, 74, 196),
        (56, 196, 'left'),
        [(56, 196), (46, 190), (38, 186)],
        'church',
        (428, 204),
        arrow='left',
        talk="After you. No? After me, then.",
    ),
    way_out(
        'to_tower',
        'Tower Door',
        "The tower door's ajar. I've mended a clock or two. It was mostly kettles, but there was a clock.",
        (98, 108, 131, 188),
        (114, 194, 'up'),
        [(114, 194), (114, 186)],
        'tower',
        (62, 216),
        arrow='up',
        talk="Hello the tower! Tinker! ...It's got a good echo, for something that's stopped.",
    ),
    way_out(
        'to_cross',
        'East Road',
        "The east road, off to the Wending Wood and whatever's in it.",
        (446, 128, 480, 226),
        (438, 224, 'right'),
        [(438, 224), (462, 219), (500, 216)],
        'cross',
        (36, 192),
        arrow='right',
        seconds=1.0,
        talk="Where do you go, then? East, it says, and won't elaborate.",
        shut=[
            I(
                v,
                [SF('road_warned'), SAY("The clock first. That's the one thing here I might mend, and I'd sooner know what I'm walking into.")],
                [NF('met_tock'), NF('road_warned')],
            )
            for v in ('move', 'hand')
        ],
    ),
    # ── the stalls ──
    person(
        'ciderwife',
        'Cider-Wife',
        "The cider-wife, mid-pour.",
        (184, 157),
        0,
        [
            I(
                'look',
                SAY(
                    "She's pouring from a height, for show, and it's stopped just short of the mug. A rope of cider, hanging there. I know people who'd weep."
                ),
            ),
            I('hand', SAY("I wave a hand in front of her. She goes on smiling at seven o'clock.")),
            I(
                'talk',
                [SF('sorry_cider'), SAY("Sorry about the cloves, missus. They went to a good home. A big, wet one.")],
                [F('took_cider'), F('toll_paid'), NF('sorry_cider')],
            ),
            I(
                'talk',
                [SF('sorry_cider'), SAY("Sorry about the cloves, missus. I'm sure to know a tooth.")],
                [F('took_cider'), NF('met_troll'), NF('sorry_cider')],
            ),
            I(
                'talk',
                [SF('sorry_cider'), SAY("Sorry about the cloves, missus. It's for a sore tooth. You should see the size of it.")],
                [F('took_cider'), F('met_troll'), NF('sorry_cider')],
            ),
            *sorry(
                'cider',
                "Evening, missus. Don't get up.",
                "Sorry about the cloves, missus. It's for a sore tooth. Well, it will be.",
                "I'll bring you a pan-mending, for the cloves. I've not forgotten.",
            ),
            I('use_item', SAY("There'd be a charge for the mug, and another for looking."), item='jar'),
        ],
        (50, 128),
        (144, 198, 'right'),
    ),
    still('sign_paint', 'Painted Sign', 'sign_cloves', layer='floor'),
    obj(
        'sign',
        'Painted Sign',
        "The board on the cider stall.",
        *BOX(177, 160, 208, 181),
        [
            I(
                'look',
                [
                    SF('read_sign'),
                    CLOSEUP('closeups/sign_cloves.png'),
                    SAY("\"Cider, hot. Cloves for the toothache.\" That's a woman who knows her customers.", position='bottom'),
                ],
            ),
            I('hand', SAY("It's hung square. I like that in a sign.")),
            I('talk', SAY("I read signs. I don't answer them.")),
        ],
        walk_to=G(228, 200, 'left'),
        look_range=260,
    ),
    who(
        'bowl',
        'Bowl of Cloves',
        "A brown bowl of cloves on the cider stall.",
        (210, 158),
        'cloves_bowl',
        [
            I('look', SAY("Cloves, heaped up, and a smell like Christmas. Folk hold one on a bad tooth till it stops minding.")),
            I('hand', SAY("One twist of cloves is plenty. I've only the one mouth."), [HAS('cloves')]),
            I('hand', SAY("He's cured. Leave some for the paying toothaches."), [F('troll_numb')]),
            I(
                'hand',
                [
                    TAKE(
                        'lift',
                        'right',
                        ADD('cloves'),
                        SF('took_cider'),
                        SCORE('cloves', 1),
                        seconds=1.0,
                        sound='paper',
                        then=SHOWS(
                            'show_cloves',
                            "A twist of cloves, on account. My own teeth are fine, touch wood, but I'd be a poor tinker if I only packed for myself.",
                        ),
                    )
                ],
            ),
            I('talk', SAY("I'll come back for you when there's a pudding.")),
        ],
        size=(44, 40),
        walk_to=SPOT('lift', 217, 0, 'right', floor_y=205),  # from between the sign and the juggler, in the open
    ),
    person(
        'chandler',
        'Chandler',
        "The candle-maker, squinting at a wick.",
        (264, 157),
        0,
        [
            I('look', SAY("She's looking at that wick as if it owes her money.")),
            I('hand', SAY("I'd not touch her work. She's got the eye of a woman who counts her candles.")),
            *sorry(
                'wax',
                "Nice candle. Take your time.",
                "Sorry about the wax, missus. It was only a thumb's worth. All right, a big thumb.",
                "Still sorry. Still keeping it.",
            ),
            I('use_item', SAY("It's her wax. She'd know it anywhere."), item='wax'),
        ],
        (44, 128),
        (306, 197, 'left'),
    ),
    who(
        'wax_slab',
        'Beeswax',
        "A slab of yellow beeswax on the chandler's counter.",
        (282, 158),
        'wax_slab',
        [
            I('look', SAY("Good soft beeswax. You can stop a leak with it, or a squeak, or a draught.")),
            I('hand', SAY("I've a lump already. More's greedy, and she'd notice."), [HAS('wax')]),
            I(
                'hand',
                [
                    TAKE(
                        'lift',
                        'left',
                        ADD('wax'),
                        SF('took_wax'),
                        seconds=1.0,
                        sound='squish',
                        then=SHOWS('show_wax', "I pinch a lump off the end. There's always something wants stopping up."),
                    )
                ],
            ),
            I('talk', SAY("Buzz. No? It was worth a try.")),
        ],
        size=(40, 36),
        sprite_kw={'frame_when': [{'when': [F('took_wax')], 'frame': 1}, {'when': [], 'frame': 0}]},
        walk_to=SPOT('lift', 282, 0, 'left', floor_y=207),
    ),
    person(
        'jamseller',
        'Jam-Seller',
        "The jam-seller, reaching for a jar.",
        (348, 157),
        0,
        [
            I('look', SAY("He's reaching for the empty jar, and he's an inch off it."), [NF('took_jam')]),
            I('look', SAY("Still reaching. There's nothing there now but the inch.")),
            I('hand', SAY("A firm handshake, and all of it mine.")),
            *sorry(
                'jam',
                "Do you do a plum? You think about it.",
                "Sorry about the jar, sir. You weren't quick enough, and I'm not proud of it.",
                "You'll have it back washed. That's more than most folk do.",
            ),
        ],
        (60, 128),
        (306, 197, 'right'),
    ),
    who(
        'jar_stall',
        'Empty Jam Jar',
        "An empty jam jar with a cork lid.",
        (328.5, 158),
        'jar_stall',
        [
            I('look', SAY("An empty jar with a good tight cork. Washed, too. You'd keep anything in that.")),
            I(
                'hand',
                [
                    TAKE(
                        'lift',
                        'right',
                        HIDE('jar_stall'),
                        ADD('jar'),
                        SF('took_jam'),
                        seconds=1.0,
                        sound='glass',
                        then=SHOWS('show_glass', "Glass, and a cork for a lid. A tinker's never sorry to have a jar. Only about where he got it."),
                    )
                ],
            ),
            I('talk', SAY("Empty. We've that in common till breakfast.")),
        ],
        size=(26, 34),
        sprite_kw={'hit_min': 30},
        walk_to=SPOT('lift', 328, 0, 'right', floor_y=207),
    ),
    # ── the people on the grass ──
    person(
        'mayor',
        'Mayor',
        "The mayor on a crate, one finger up.",
        (84, 212),
        0,
        [
            I(
                'look',
                SAY("\"And in con...\" by the shape of his mouth. He's been about to finish for some time. It's the best speech he's ever given."),
            ),
            I('hand', REACH('left', SAY("I straighten his chain. He'd want to look his best for the end of the sentence."), set_='lift')),
            I('talk', SAY("In conclusion? In your own time, your worship.")),
        ],
        (70, 230),
        (132, 214, 'left'),
    ),
    person(
        'farmer',
        'Farmer',
        "A farmer about to clap.",
        (58, 250),
        0,
        [
            I('look', SAY("Clapping, very nearly. His hands are an inch apart.")),
            I('hand', SAY("I could push them together. It'd be cheating.")),
            I('talk', SAY("Hold that thought.")),
        ],
        (60, 230),
        (108, 250, 'left'),
        sheet_='farmer',
    ),
    person(
        'farmwife',
        "Farmer's Wife",
        "A farmer's wife about to clap.",
        (28, 254),
        0,
        [
            I('look', SAY("She's clapping so he'll stop. You can tell by the elbows.")),
            I('hand', SAY("Mustn't. That's a clip round the ear, at seven sharp.")),
            I('talk', SAY("He'll be done in a minute. That's the trouble.")),
        ],
        (60, 226),
        (108, 252, 'left'),
    ),
    person(
        'juggler',
        'Juggler',
        "A juggler, arms up, eyes on the sky.",
        (237, 243),
        0,
        [
            I(
                'look',
                SAY("Arms out, eyes up, not breathing. Six balls in the air, and he hasn't dropped one. Mind you, he hasn't caught one, either."),
                [NF('ball_taken')],
            ),
            I('look', SAY("There's a gap in his ring now, and his face hasn't heard about it yet."), [NF('ball_returned')]),
            I('look', SAY("Six in the air, like I found him. He'll never know how near it was.")),
            I('hand', SAY("I could tickle him. But I'd have to live with it.")),
            I('talk', SAY("All six. We're square. Don't drop them on my account."), [F('ball_returned')]),
            I('talk', SAY("Don't look down."), [NF('ball_taken')]),
            I('talk', SAY("I'll give it back. I've said so out loud now, so I'll have to.")),
            I(
                'use_item',
                [
                    POSE(
                        STEP('pluck', 0.4),
                        STEP('pluck', 0.8, REM('ball'), SHOW('low_ball'), SF('ball_returned'), sound='pluck'),
                        facing='left',
                        then=[FACE_US, SAY("There. Just where I found you. Nobody saw a thing.")],
                    )
                ],
                [F('wolf_fetched')],
                item='ball',
            ),
            I('use_item', SAY("I've only just borrowed it. Let me get some use out of it first."), item='ball'),
        ],
        (76, 232),
        (280, 248, 'left'),
    ),
    still('ring', 'Juggling Balls', 'balls_ring', visible_when=[NF('seven')]),
    obj(
        'ring_box',
        'Juggling Balls',
        "A ring of red balls, stopped in the air.",
        *BOX(212, 112, 264, 150),
        [
            I(
                'look',
                SAY("Five red balls in a ring with nothing holding them up but good manners, and a sixth, lower down, in reach."),
                [SHOWN('low_ball')],
            ),
            I('look', SAY("Five red balls and a gap like a missing tooth.")),
            I('hand', SAY("Those are too high. It's only the low one I could reach."), [SHOWN('low_ball')]),
            I('hand', SAY("Too high, the rest of them. I've had my one.")),
            I('talk', SAY("Nobody move. Well done.")),
            I(
                'use_item',
                [
                    POSE(
                        STEP('pluck', 0.4),
                        STEP('pluck', 0.8, REM('ball'), SHOW('low_ball'), SF('ball_returned'), sound='pluck'),
                        facing='left',
                        then=[FACE_US, SAY("There. Just where I found you. Nobody saw a thing.")],
                    )
                ],
                [F('wolf_fetched')],
                item='ball',
            ),
            I('use_item', SAY("I've only just borrowed it. Let me get some use out of it first."), item='ball'),
        ],
        walk_to=PLUCK,
        look_range=False,
    ),
    who(
        'low_ball',
        'Red Ball',
        "One of the juggler's balls, hanging low in the air.",
        BALL_AT,
        'ball',
        [
            I('look', SAY("One of the juggler's six, hanging at about the height of my hat. Round, red and going nowhere.")),
            I('hand', [ball_deed(SF('ball_returned', 'false')), SAY("All right, all right. One more go.")], [F('ball_taken')]),
            I('hand', [SF('ball_taken'), ball_deed(SCORE('ball', 1)), SAY("Sorry. I'll give it back.")]),
            I('talk', SAY("How are you doing that?")),
        ],
        size=(20, 26),
        sprite_kw={'hit_min': 52, 'fade_in': 0.2, 'sequence': [0, 0, 0, 0, 0, 1]},
        layer='front',  # over the juggler, whose box would else take most of its clicks
        visible_when=[NF('seven')],
        walk_to=PLUCK,
        look_range=False,
    ),
    person(
        'dandelion_girl',
        'Dandelion Girl',
        "A small girl blowing a dandelion clock.",
        (316, 236),
        0,
        [
            I('look', SAY("Cheeks like apples and all her puff behind it. One breath, and a whole clock of seeds.")),
            I('hand', SAY("I'd not joggle her. She's telling the time.")),
            *sorry(
                'seeds',
                "What's it say? One o'clock? Two?",
                "Sorry, sweetheart. I've borrowed your o'clock. There's plenty more hanging.",
                "It's for a good cause. It's for a horrible old woman, but it's a good cause.",
                "I'll think of something to do with them. I generally do.",
            ),
        ],
        (44, 150),
        (286, 250, 'up'),
    ),
    who(
        'seed_clock',
        'Dandelion Seeds',
        "Thousands of dandelion seeds, hanging in the light.",
        (365, 234),
        'seed_clock',
        [
            I(
                'look',
                SAY(
                    "Thousands of them, hung in the light like gold dust. There's a dandelion clock for you: the only one in Brindlemarch still telling the time."
                ),
            ),
            I(
                'hand',
                REACH(
                    'left',
                    SAY(
                        "They slip through my fingers. All those little parasols, and not one of them wants holding. You'd need to scoop them up in something."
                    ),
                    set_=GATHER,
                ),
            ),
            I('talk', SAY("Hush. She's counting on you.")),
            I(
                'use_item',
                [
                    POSE(
                        STEP(GATHER, 0.5),
                        STEP(GATHER, 0.9, {'type': 'transform_item', 'item': 'jar', 'into': 'jar_seeds'}, SF('took_seeds'), sound='scoop'),
                        facing='left',
                        then=SHOWS('show_seeds', "One jar of o'clock, corked. There must be ten thousand in there, and I've hardly dented it."),
                    ),
                    SCORE('seeds', 2),
                ],
                [F('lore_seeds')],
                item='jar',
            ),
            I(
                'use_item',
                [
                    POSE(
                        STEP(GATHER, 0.5),
                        STEP(GATHER, 0.9, {'type': 'transform_item', 'item': 'jar', 'into': 'jar_seeds'}, SF('took_seeds'), sound='scoop'),
                        facing='left',
                        then=SHOWS('show_seeds', "A jar full of dandelion seed. No earthly use to me. Pretty, though."),
                    ),
                    SCORE('seeds', 2),
                ],
                item='jar',
            ),
            I('use_item', SAY("It's packed to the cork already."), item='jar_seeds'),
        ],
        size=(180, 120),
        walk_to=G(396, 238, 'left'),
        look_range=False,
        visible_when=[NF('seven')],
    ),
    # ── the living ──
    who(
        'goose',
        'Prize Goose',
        "A big white goose with a red rosette, tied to the cider stall.",
        (174, 210),
        'goose',
        [
            I(
                'look',
                SAY(
                    "A goose the size of a bolster, first prize on her chest, tied to the cider stall with a ribbon. She's looking at me as if I did it."
                ),
            ),
            I(
                'hand',
                [
                    SAY("I put out a hand. She looks at it the way the chandler's looking at that wick."),
                    PLAY_ANIM('goose', [1, 0, 1, 0], 4),
                    *SFX('goose'),
                ],
            ),
            I('talk', BY(GOOSE, "Snips first, boy. Then the kingdom."), [HAS('jar_tick')]),
            I(
                'talk',
                ADVANCE(
                    'goose',
                    [
                        SET_CHAR(facing='right'),
                        SF('met_goose'),
                        TALK(
                            BY(GOOSE, "You. Boy with the saucepans. You're moving. Nobody else has the courtesy to. Untie me."),
                            SAY("You can talk."),
                            BY(GOOSE, "I can always talk. It's generally the listening that lets people down."),
                        ),
                    ],
                    BY(
                        GOOSE,
                        "Dame Honoria. First prize, nine years running, and they tie me up like a common duck. You've snips in your apron, boy.",
                    ),
                ),
            ),
            SNIP,
        ],
        size=(80, 110),
        sprite_kw={
            'speaker': GOOSE,
            'filter': 'brightness(0.9)',
            'talk': talk_sheet('goose'),
            'sequence': [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 1],
            'frame_rate': 2,
        },
        walk_to=GOOSE_AT,
        talk_range=150,
        shadow=SHADOW(48),
        fallbacks={
            'use_item': [
                RE("One look, down the whole length of her beak. No."),
                RE("If it isn't the end of this ribbon, she doesn't want to know."),
                RE("She turns her beak up. There's a lot of it to turn."),
            ]
        },
    ),
    obj(
        'ribbon',
        'Ribbon',
        "The ribbon that ties the goose to the cider stall.",
        *BOX(160, 172, 172, 192),
        [
            I('look', SAY("Red satin, tied to the stall in a double bow. Whoever did that had been pecked and was hurrying.")),
            I('hand', SAY("It's pulled tight as a drum. It wants cutting, not untying.")),
            I('talk', SAY("Hold still. No, you're very good at it.")),
            SNIP,
        ],
        line={'from': list(G(165, 176)), 'to': list(G(168, 190)), 'sag': 8, 'width': 2, 'color': [200, 40, 60], 'outline': [60, 16, 36]},
        walk_to=GOOSE_AT,
    ),
    who(
        'goose_free',
        'Dame Honoria',
        "The prize goose, at liberty.",
        (174, 210),
        'goose_free',
        [
            I('look', SAY("Dame Honoria, at large. She's had a turn round the green and found it all much as she expected.")),
            I('hand', [SAY("She allows it. Once."), PLAY_ANIM('goose_free', [1, 0], 3), *SFX('goose')]),
            I('talk', [SET_CHAR(facing='right'), goose_talk]),
            I('use_item', SAY("I've done my snipping. She'll keep the feathers."), item='snips'),
        ],
        size=(80, 110),
        visible_when=GOOSE_IS['goose_free'],
        sprite_kw={
            'speaker': GOOSE,
            'filter': 'brightness(0.9)',
            'talk': talk_sheet('goose_free'),
            'sequence': [0, 0, 0, 1, 0, 0, 0, 0, 1, 1],
            'frame_rate': 2,
        },
        walk_to=GOOSE_AT,
        talk_range=150,
        shadow=SHADOW(48),
        fallbacks={
            'use_item': [
                RE("\"No,\" says her whole neck."),
                RE("She's a goose of independent means now. She wants for nothing."),
                RE("She looks at it, and then at me, and then at it. I put it away."),
            ]
        },
    ),
    still('rosette', 'Rosette', 'rosette', at=(168, 216), visible=False, layer='floor', visible_when=[NF('seven')]),
    still(  # and at seven, with the lanterns up, as dark as the grass it is on
        'rosette_dusk',
        'Rosette',
        'rosette',
        at=(168, 216),
        visible_when=[F('seven'), F('goose_free')],
        layer='floor',
        filter='brightness(0.5) saturate(0.7)',
    ),
    # once she is loose she is somewhere else each time he comes back (GOOSE_IS)
    loose_goose(
        'goose_nibble',
        "The prize goose, with her beak at the counter.",
        (178, 209),
        "She's found where the cider's hanging, and she's waiting underneath. She's prepared to wait longer than it is.",
        [SAY("She doesn't stop. She moves the other foot."), *SFX('goose')],
        GOOSE_AT,
        height=130,
        light=0.74,
    ),
    loose_goose(
        'goose_nap',
        "The prize goose, asleep on the grass.",
        (366, 250),
        "Head under her wing, in the middle of the fair. It's the first time today she's looked like everybody else.",
        [BY(GOOSE, "I am not asleep. I am resting my opinions."), *SFX('goose')],
        G(330, 252, 'right'),
        height=64,
    ),
    loose_goose(
        'goose_proud',
        "The prize goose, in front of the mayor.",
        (100, 242),
        "She's got between the mayor and his applause, and she's taking it.",
        [BY(GOOSE, "Mind the feathers. I'm to be looked at in a minute."), PLAY_ANIM('goose_proud', [1, 0, 1], 3), *SFX('goose')],
        G(146, 240, 'left'),
        height=120,
        talk=talk_sheet('goose_proud'),
    ),
    who(
        'donkey',
        'Parsnip',
        "Parsnip, my donkey.",
        (450, 262),
        'donkey',
        [
            I(
                'look',
                SAY("Parsnip. She pulls the cart, when she agrees with where it's going. She's not stopped. She's a donkey; it's hard to be sure."),
            ),
            I(
                'hand',
                [
                    REACH('right', SAY("I scratch her behind the bent ear. All present, all correct, all chewing."), set_='lift', seconds=1.6),
                    PLAY_ANIM('donkey', [0] * 7 + [1, 2, 1, 2], 3),
                    *SFX('donkey'),
                ],
            ),
            I(
                'talk',
                [
                    IF(
                        [F('met_tock')],
                        [SAY("Mind the cart, old girl. If anyone asks, I'm saving the kingdom. She has some more grass.")],
                        [SAY("Mind the cart, old girl. I'm off to see about that clock. She has some more grass.")],
                    ),
                    PLAY_ANIM('donkey', [0, 1, 2, 1, 2], 3),
                ],
            ),
        ],
        size=(120, 160),
        sprite_kw={'sequence': [0, 0, 0, 0, 0, 1, 2, 1, 2, 1, 2, 1], 'frame_rate': 1.6},
        visible_when=[NF('toll_paid'), NHAS('jar_tick')],
        walk_to=EAR_AT,
        shadow=SHADOW(80),
        fallbacks={
            'use_item': [
                "She sniffs it all over in case there's hay on the far side.",
                {'text': "She'd eat it, and then we'd both be sorry.", 'react': {'frames': [1, 2, 1], 'fps': 3}},
                "Parsnip has never borrowed a thing in her life and doesn't mean to start now.",
            ]
        },
    ),
    # she has an evening too: what she has got hold of by the time he is back from the bridge, and what she hears in the jar
    parsnip(
        'donkey_bunting',
        "Parsnip, with decorations.",
        "There's a yard of the fair's bunting hanging out of her mouth. She's looking straight ahead, as if it were somebody else's.",
        "I give it a tug. She gives it a better one. It's her bunting now.",
        "Is that yours? She thinks about it, and swallows a flag.",
        [F('toll_paid'), NHAS('jar_tick')],
    ),
    parsnip(
        'donkey_ears',
        "Parsnip, all ears.",
        "Both her ears are up. I've not seen both at once since I've had her.",
        "The bent one's standing up all by itself. I leave it be. It's having a day out.",
        "That's him, old girl. That's what all the fuss was. She listens to the jar, and then to me, and she prefers the jar.",
        [HAS('jar_tick')],
    ),
    obj(
        'cart',
        "Tinker's Cart",
        "My cart: pots, pans, and everything I own.",
        *BOX(354, 98, 456, 214),
        [
            I('look', SAY("Home. Pots on the outside, me on the inside, or under it when the weather's kind. I'd only just put my head down.")),
            I('hand', SAY("Everything I need's on my back: pliers, snips, and the good skillet.")),
            I('talk', SAY("Kettles mended! Pans patched! ...I'll try later.")),
        ],
        walk_to=G(400, 230, 'left'),
        look_range=False,
    ),
    *creature(
        'green_sparrow',
        'Sparrow',
        "A sparrow, hopping about between everybody's boots.",
        G(192, 240),
        "A sparrow, going in and out of the mayor's shadow. Birds don't keep the hours. They just keep turning up.",
        "Off it goes. It'll be back. There's a whole fair's crumbs, and no competition.",
        "You've the place to yourself. Make the most of it.",
        sheet('sprites/sparrow.png', root=SCN, sequence=IDLE_SEQ['sparrow'], pass_through=False, hit_min=30),
        stateless=True,
        flee=([G(170, 150), G(230, -10)], 1.5, 'right'),
        size=(24, 24),
    ),
    *creature(
        'green_sparrow2',
        'Sparrow',
        "A second sparrow, after crumbs.",
        G(206, 254),
        "Another one. It's found a crumb of something with currants in.",
        "It hops exactly as far as my arm, and one hop more.",
        "Leave some for the wasps.",
        sheet('sprites/sparrow.png', root=SCN, sequence=IDLE_SEQ['sparrow'], pass_through=False, hit_min=30, flip=True),
        stateless=True,
        flee=([G(110, 160), G(60, -10)], 1.5, 'left'),
        size=(24, 24),
    ),
]
# ── seven o'clock: the same green, everybody going (after the film, under the last words and the card) ───────────────
AWAKE = [F('seven')]
# what each of them does with an evening that moves (also in the film: opening.py)
LIFE = {
    'ciderwife': dict(sequence=[1, 1, 2, 3, 2, 3, 4, 4, 5, 6, 5, 4], frame_rate=2.2),
    'chandler': dict(sequence=[1, 1, 1, 2, 3, 2, 3, 2, 1], frame_rate=1.8),
    'jamseller': dict(sequence=[1, 2, 3, 2, 3, 1, 1], frame_rate=2),
    'dandelion_girl': dict(sequence=[1, 1, 2, 3, 3, 2, 3, 1], frame_rate=1.5),
    'juggler': dict(sequence=[1, 1, 3, 4, 3, 4, 1, 3, 3], frame_rate=2.2),
    'mayor': dict(sequence=[1, 1, 1, 0, 1, 1], frame_rate=1.6),
}
going = lambda id_, name, at, **kw: still(f'{id_}_awake', name, id_, at=at, **{'visible_when': AWAKE, **LIFE[id_], **kw})
green.insert(
    0,
    prop(
        'green_dusk',
        'The green at seven',
        480,
        720,
        {
            'file': 'backgrounds/green_dusk.webp',
            'frame_width': 1920,
            'frame_height': 1080,
            'columns': 1,
            'rows': 1,
            'scale': 0.5,
            'pass_through': True,
        },
        visible_when=AWAKE,
        layer='floor',
    ),
)
green += [
    still('clock_door', 'Little Door', 'clock_door_open_dusk', visible_when=AWAKE, layer='floor'),
    still('cuckoo_out', 'Cuckoo', 'cuckoo', at=(114, 95), visible_when=AWAKE, frame_rate=5),
    going('ciderwife', 'Cider-Wife', (184, 157)),
    going('chandler', 'Chandler', (264, 157)),
    going('jamseller', 'Jam-Seller', (348, 157)),
    going('mayor', 'Mayor', (84, 212)),
    going('dandelion_girl', 'Dandelion Girl', (316, 236)),
    still('farmer_awake', 'Farmer', 'farmer', at=(58, 250), visible_when=AWAKE, sequence=[1, 1, 0, 1, 1, 1, 0], frame_rate=3.2),
    still('farmwife_awake', "Farmer's Wife", 'farmwife', at=(28, 254), visible_when=AWAKE, sequence=[1, 0, 1, 1, 1, 0, 1], frame_rate=3.2),
    going('juggler', 'Juggler', (237, 243), visible_when=[*AWAKE, NF('ball_returned')]),
    still('juggler_bow', 'Juggler', 'juggler', at=(237, 243), frame=2, visible_when=[*AWAKE, F('ball_returned')]),
]
HOME_GREEN = {
    'id': 'home_green',
    'trigger': ALL(INV('green'), HAS('jar_tick'), F('goose_free')),
    'one_shot': True,
    'effects': [
        DELAY(
            1.4,
            [
                POSE(STEP('jar_on', 3.6), facing='left'),
                PLAY_ANIM('goose_proud', [1, 0, 1], 3),
                BY(GOOSE, "Well? Wind it, boy. Some of us have a prize to collect."),
            ],
        )
    ],
}
HOME_GREEN_TIED = {
    'id': 'home_green_tied',
    'trigger': ALL(INV('green'), HAS('jar_tick'), NF('goose_free')),
    'one_shot': True,
    'effects': [
        DELAY(
            1.4,
            [
                POSE(STEP('jar_on', 4.6), facing='left'),
                BY(GOOSE, "You have the clock's insides in a jam jar, and I am still tied to a cider stall. Consider your priorities."),
            ],
        )
    ],
}
LOOK_AT_WORKS = "The clock's stopped, and everyone with it. I'd best go in at the tower door and look at the works."
green_hints = [  # the last one that holds is the one said: in the order the evening goes
    H(LOOK_AT_WORKS, nudge="It all went wrong at one minute to seven. Where would a minute go missing from?"),
    H(
        "There's a ball hanging low by the juggler. I could have that for the asking, if there was anyone to ask.",
        [NHAS('ball'), NF('ball_taken'), NF('met_tock')],
        nudge="Something's hanging in the air at about the height of my hat.",
    ),
    H(LOOK_AT_WORKS, [NF('met_tock'), F('ball_taken')], nudge="A stopped clock's a mending job. I'm a mender."),
    H("East, for her brother. The bridge road starts by my cart.", [F('met_tock')], nudge="A tick, out on the fen. There's one road that way."),
    H(
        "That goose wants her ribbon cut, and I've snips. A grateful goose is a goose that gossips.",
        [F('met_tock'), NF('goose_free'), NF('wolf_fetched')],
        nudge="There's one person on this green who's still talking.",
    ),
    H(
        "Dame Honoria's met that wolf. I should ask her what he's like.",
        [F('met_wolf'), F('goose_free'), NF('heard_wolf')],
        nudge="Somebody here talks about everybody.",
    ),
    H(
        "The juggler's low ball. If that wolf chases round things, I want a round thing.",
        [F('heard_wolf'), F('met_wolf'), NF('wolf_fetched'), NHAS('ball')],
        nudge="A wolf who can't help himself. What have I seen that rolls?",
    ),
    H(
        "Out by the east road, with the ball. If that wolf chases round things, I've a round thing.",
        [F('heard_wolf'), F('met_wolf'), NF('wolf_fetched'), HAS('ball')],
        nudge="A wolf who can't help himself. What have I got that rolls?",
    ),
    H(
        "The churchyard, through the lych-gate. If anyone knows about witches, it's somebody who's had the time.",
        [F('toll_paid'), NF('lore_seeds'), NF('seeds_down')],
        nudge="I've a witch to rob and I don't know the first thing about them. Who'd know the last thing?",
    ),
    H(
        "I only asked Absalom the one thing. He'd a good deal more to say, and I've not finished with this witch.",
        [F('lore_seeds'), NF('lore_mirror'), NF('seeds_down')],
        nudge="He's waited a hundred years for a chat. I went off after a minute of it.",
    ),
    H("The gold tooth's for the magpie. In at the tower, and up the ladder.", [HAS('gold_tooth')], nudge="Gold in my pocket, and a key in a beak."),
    H(
        "A pan you could see your face in, Absalom would say. Mine wants scouring, and I've sand.",
        [F('lore_mirror'), HAS('skillet'), HAS('sand')],
        nudge="She's afraid of her own face. What have I got that's flat and could be made to shine?",
    ),
    H(
        "Seeds, says Absalom, and the more the better. There's a cloud of them by the dandelion girl, and I want a jar to scoop them with. The jam stall has an empty one.",
        [F('lore_seeds'), NF('seeds_down'), NHAS('jar_seeds'), NHAS('jar')],
        nudge="What's small, and comes by the thousand, and is hanging in the air by a little girl?",
    ),
    H(
        "The jam jar, through that cloud of seeds.",
        [F('lore_seeds'), NF('seeds_down'), HAS('jar')],
        nudge="What's small, and comes by the thousand, and is hanging in the air by a little girl?",
    ),
    H(
        "I've seeds to keep her busy and a pan to show her. East, to the fen.",
        [F('toll_paid'), HAS('jar_seeds'), HAS('skillet_bright'), NHAS('gold_tooth')],
        nudge="I'm as ready as I'll get on this side of the bridge.",
    ),
    H(
        "There's a troll with a bad tooth, and a bowl of cloves on the cider stall with a sign that says what they're for.",
        [F('met_troll'), NHAS('cloves'), NF('troll_numb')],
        nudge="Somebody here sells a cure for toothache. It says so on the front.",
    ),
    H(
        "Back to the bridge, with the cloves.",
        [F('met_troll'), HAS('cloves'), NF('troll_numb')],
        nudge="I've a cure in my pocket, and it's two roads from the tooth.",
    ),
    H(
        "Wax. The chandler's slab, a thumb's worth for each ear, and then back to that jar.",
        [F('cat_happy'), NHAS('wax'), NF('jar_open')],
        nudge="Not with my ears open, Tock said. What stops an ear?",
    ),
    H("Into the tower with him, and wind the clock.", [HAS('jar_tick')], nudge="He's ticking fit to burst. Somebody's waiting for him."),
    *HE_IS_HOME("Into the tower"),
]
