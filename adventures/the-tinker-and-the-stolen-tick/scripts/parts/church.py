"""The Churchyard: Absalom Quill, and what the dead know about witches."""

from .shared import *

HANGS = {'sequence': [0, 0, 1, 2, 2, 1], 'frame_rate': 2.2}  # he hangs in the air, up and down, as nobody stopped by the clock does
STONE_AT = SPOT('scrub', 261, 160, 'right', floor_y=212)
READ = SEQ(
    BEAT(
        POSE(
            STEP('scrub', 1.4, sound='scrub'),
            STEP('scrub', 1.4, SHOW('stone_half'), sound='scrub'),
            STEP('scrub', 1.2, HIDE('stone_half'), SHOW('stone_clean'), SF('stone_read'), HIDE('ghost_sulk'), SHOW('ghost_joy'), sound='scrub'),
            facing='right',
            then=[TRAVERSE([STONE_AT[:2], G(196, 215)], 0.5, 'walk', facing='right')],  # back, so the whole of his name can be read
        )
    ),
    BEAT(FACE_US, SAY("\"Absalom Quill, Sexton. He Rang True.\""), wait=4.7),
    BEAT(
        BY(GHOST, "Oh! Oh, say it again! No, don't, I'll cry, and I've nothing to do it with."),
        after_voice=True,
        wait=0.3,
    ),
    BEAT(
        HIDE('ghost_joy'),
        SHOW('ghost'),
        BY(GHOST, "A hundred years, dear boy, and not a soul has read me. Ask me anything. I buried half this kingdom, and they do talk."),
        after_voice=True,
        wait=0.3,
    ),
    locked=True,
)

REST_WELL = '"Rest well, Mister Quill."'
LORE = DLG(
    '"Ask, dear boy, ask. I\'ve all the time in the world, and so, just now, has everybody."',
    [
        CH(
            '"It worked, Mister Quill."',
            [BY(GHOST, "Did it? And what did she turn into? ...A cuckoo. Oh, how nice. She was always so particular about the time.")],
            [F('witch_gone'), F('lore_seeds')],
            words="It worked, Mister Quill.",
        ),
        CH(  # met too late to have been asked
            '"The witch has gone, Mister Quill."',
            [BY(GHOST, "Has she? And what did she turn into? ...A cuckoo. Oh, how nice. She was always so particular about the time.")],
            [F('witch_gone'), NF('lore_seeds')],
            words="The witch has gone, Mister Quill.",
        ),
        CH(
            '"How do you get a witch out of her house?"',
            [
                SF('lore_seeds'),
                TALK(
                    BY(
                        GHOST,
                        "Seeds! Spill seed at a witch's feet, and she must count every grain before she can take another step. It's the way they're made.",
                        journal=True,
                    ),
                    BY(GHOST, "The more, the better. A handful of barley's no use. She'll have it counted before you've got your boots off."),
                    BY(GHOST, "Seed, mind. Something that would grow. Sand, she'd only sweep."),
                    BY(GHOST, "And don't go rushing off. There's a good deal more to know about her, and I've had time to get it in order."),
                ),
            ],
            [NF('witch_gone'), NF('witch_counting')],
            words="How do you get a witch out of her house?",
        ),
        CH(  # the lure sprung without him
            '"I\'ve a witch counting dandelion seed."',
            [
                SF('lore_seeds'),
                TALK(
                    BY(GHOST, "Counting? Every one? On her knees? Oh, I told them. A hundred years ago, I told them it was seeds."),
                    BY(GHOST, "She can't leave it till it's done. It's the way they're made. I do wish I could get over that wall."),
                ),
            ],
            [NF('witch_gone'), F('witch_counting')],
            words="I've a witch counting dandelion seed.",
        ),
        CH(
            '"What is a witch afraid of?"',
            [
                SF('lore_mirror'),
                TALK(
                    BY(GHOST, "Herself. She's not looked in a glass since the old king's day. She'll not have one facing out in the house."),
                    BY(GHOST, "And here's why. A curse that meets a witch's own face goes home to her. All of it. With interest.", journal=True),
                ),
            ],
            [NF('witch_gone')],
            words="What is a witch afraid of?",
        ),
        CH(
            '"Does she live alone?"',
            [
                SF('lore_cat'),
                TALK(
                    BY(GHOST, "There's the cat. Sootkin. He watches what she can't."),
                    BY(GHOST, "But he would sell his soul for catmint. Did, I'm told. He got a very good price."),
                ),
            ],
            [NF('witch_gone')],
            words="Does she live alone?",
        ),
        CH(
            '"Why haven\'t you stopped?"',
            [BY(GHOST, "Stopped? My dear boy, I stopped in the year of the wet harvest. One hardly notices a second go.")],
            words="Why haven't you stopped?",
        ),
        CH(
            '"What about these gnomes she keeps?"',
            [BY(GHOST, "Gnomes? She never bought a gnome in her life. Oh. Oh, dear. I did wonder where that piper went.")],
            [F('saw_gnomes')],
            words="What about these gnomes she keeps?",
        ),
    ],
    return_=True,
    speaker=GHOST,
    leave_label=REST_WELL,
)

church = [
    way_out(
        'church_out',
        'Lych-Gate',
        "Back through the lych-gate to the green.",
        (400, 66, 472, 200),
        (430, 200, 'right'),
        [(430, 200), (438, 190), (440, 182)],
        'green',
        (106, 234),
        arrow='right',
        talk="That hinge wants oil. I'll do it on the way back.",
    ),
    obj(
        'church_wall',
        'Church',
        "The little grey church, its window lit by the last of the sun.",
        *BOX(134, 36, 392, 142),
        [
            I('look', SAY("Smaller than the tavern, and older. The tavern's had more spent on the roof.")),
            I('hand', SAY("Shut up for Midsummer. Everyone's at the fair, being good somewhere else.")),
            I('talk', SAY("I'll keep it down.")),
        ],
        walk_to=G(196, 222, 'up'),
        look_range=False,
    ),
    obj(
        'church_window',
        'Church Window',
        "A stained-glass window, lit from the wrong side.",
        *BOX(262, 102, 290, 140),
        [
            I(
                'look',
                [
                    CLOSEUP('closeups/church_glass.png'),
                    SAY("Saint Somebody, holding a clock. It's the donkey in the corner that's had all the care taken over it."),
                ],
            ),
            I('hand', SAY("I'd leave a thumbprint on a saint.")),
            I('talk', SAY("Put in a word for us.")),
        ],
        walk_to=G(196, 222, 'up'),
        look_range=False,
    ),
    obj(
        'yew',
        'Yew Tree',
        "A yew as old as the kingdom.",
        *BOX(0, 0, 130, 176),
        [
            I('look', SAY("They say the yew was here first, and the church had to ask.")),
            I('hand', SAY("Poison, every bit, bar the red round the berry. I don't care for those odds.")),
            I('talk', [SAY("Not a word. It's outlasted eleven vicars that way.")]),
        ],
        walk_to=G(140, 220, 'left'),
        look_range=False,
    ),
    obj(
        'foxgloves',
        'Foxgloves',
        "Tall purple foxgloves.",
        *BOX(6, 156, 78, 250),
        [
            I('look', SAY("Foxgloves. You'll notice no fox ever wears them.")),
            I('hand', SAY("Pretty, and poison. Gran made me wash my hands for looking.")),
            I('talk', SAY("Ding, ding, ding. No?")),
        ],
        walk_to=G(150, 226, 'left'),
    ),
    obj(
        'old_stones',
        'Leaning Stones',
        "Old gravestones, leaning.",
        *BOX(316, 136, 344, 178),
        [
            I('look', SAY("\"Gone Before.\" Before what, it doesn't say. Before tonight, anyway. Lucky.")),
            I('hand', SAY("Leave them lean. They've been standing a long time.")),
            I('talk', SAY("Mind how you go.")),
        ],
        walk_to=G(330, 212, 'up'),
    ),
    obj(
        'old_stone2',
        'Leaning Stone',
        "An old stone, worn smooth.",
        *BOX(138, 138, 168, 178),
        [
            I('look', SAY("Worn quite smooth. I can make out a B, or it might be a bird.")),
            I('hand', REACH('left', SAY("Cold on this side, warm on that."), set_='offer_open')),
            I('talk', SAY("Evening.")),
        ],
        walk_to=SPOT('offer_open', 163, 0, 'left', floor_y=218),
    ),
    still('stone_half', 'Half-Scrubbed Stone', 'stone_half', visible=False, layer='floor'),
    still('stone_clean', 'Clean Stone', 'stone_clean', visible=False, layer='floor'),
    obj(
        'stone',
        'Mossy Headstone',
        "A headstone, grown over with a hundred years of moss.",
        *BOX(218, 118, 272, 200),
        [
            I(
                'look',
                SAY(
                    "Moss from top to toe, thick as a mattress. There's lettering under there somewhere, and it's been a long time since it saw a reader."
                ),
            ),
            I(
                'hand',
                [
                    POSE(
                        STEP('scrub', 1.1),
                        facing='right',
                        then=[FACE_US, SAY("My fingers won't shift that. It's grown in. I'd want something gritty.")],
                    ),
                    SF('tried_stone'),
                ],
            ),
            I('talk', SAY("Who are you, then? Somebody was.")),
            I('use_item', [SCORE('stone', 3), READ], item='sand'),
            I('use_item', SAY("I'd only blunt them, and it's rude."), item='snips'),
            I('use_item', SAY("Pliers on a gravestone. I've some shame."), item='pliers'),
            I('use_item', SAY("I've soot enough on the pan without giving him some."), item='skillet'),
        ],
        walk_to=STONE_AT,
        look_range=460,
        visible_when=[NF('stone_read')],
    ),
    obj(
        'stone_named',
        "Absalom's Headstone",
        "Absalom Quill's headstone, clean for the first time in a hundred years.",
        *BOX(218, 118, 272, 200),
        [
            I('look', SAY("\"Absalom Quill, Sexton. He Rang True.\" I missed a bit by the Q.")),
            I('hand', SAY("Clean as a plate. I do good work, when it's outdoors.")),
            I('talk', SAY("Evening, Mister Quill. You've scrubbed up well.")),
            I('use_item', SAY("It's as clean as it's going to get. I'd be into the granite."), item='sand'),
        ],
        walk_to=STONE_AT,
        look_range=460,
        visible_when=[F('stone_read')],
    ),
    who(
        'ghost_sulk',
        'Ghost',
        "A pale old man you can see the wall through, sulking.",
        (300, 196),
        'ghost_sulk',
        [
            I(
                'look',
                SAY(
                    "An old fellow in a long coat, and I can see the wall through him. He's got his arms folded. I didn't know you could sulk after."
                ),
            ),
            I('hand', REACH('left', SAY("My hand goes through, and comes back smelling of hymn books."))),
            I(
                'talk',
                ADVANCE(
                    'ghost',
                    [
                        SF('met_ghost'),
                        TALK(
                            BY(GHOST, "Don't mind me. Nobody has for a hundred years."),
                            SAY("Jory Kettle. Tinker. And you'd be...?"),
                            BY(GHOST, "It's written down. It's written down quite clearly. It's not my fault if nobody will read it."),
                        ),
                    ],
                    BY(GHOST, "My name, young man. It's on the stone. It's under the moss. I don't like to make a fuss."),
                ),
            ),
            I('use_item', BY(GHOST, "Not on me, dear boy. On the stone! On the stone!"), item='sand'),
        ],
        size=(70, 200),
        sprite_kw={'speaker': GHOST, 'filter': 'opacity(0.86)', **HANGS},
        walk_to=G(334, 220, 'left'),  # near enough for his hand to go through
        talk_range=False,
        look_range=False,
        fallbacks={
            'use_item': [
                "I'd only be handing it to the wall behind him. He'd be too polite to say so.",
                "He says that's very kind, but where would he put it?",
                "He'd love to, he says, but he hasn't been able to hold a thing since the funeral.",
            ]
        },
    ),
    who(
        'ghost',
        'Absalom Quill',
        "Absalom Quill, sexton, delighted.",
        (300, 196),
        'ghost_kind',
        [
            I('look', SAY("Absalom Quill. He's gone a better colour, for no colour at all.")),
            I('hand', REACH('left', SAY("We shake hands, near enough. It's like shaking hands with a cellar."))),
            I('talk', LORE),
            I(
                'use_item',
                BY(
                    GHOST, "Dandelion! Ten thousand if there's one! Oh, that's wicked. That is a clock for a witch. She'll be there till the harvest."
                ),
                item='jar_seeds',
            ),
            I('use_item', BY(GHOST, "Was that the one? Then she had a good likeness made, for once."), [F('witch_gone')], item='skillet_bright'),
            I('use_item', BY(GHOST, "Oh, she'd see herself in that. Point it at her when she's cross, dear boy, not before."), item='skillet_bright'),
            I('use_item', BY(GHOST, "Catmint. That's him seen to, then."), item='catmint'),
            I('use_item', BY(GHOST, "You've a pan there my mother could have seen her face in, once. You want to look after that."), item='skillet'),
            I('use_item', BY(GHOST, "Is that him? Listen to him go! We used to set the bells by that boy."), item='jar_tick'),
        ],
        size=(80, 200),
        visible=False,
        sprite_kw={'speaker': GHOST, 'talk': talk_sheet('ghost_kind'), 'filter': 'opacity(0.86)', **HANGS},
        walk_to=G(334, 220, 'left'),  # near enough for his hand to go through
        talk_range=False,
        look_range=False,
        fallbacks={
            'use_item': [
                "He admires it, thoroughly, from both sides at once.",
                "He admires it from every side, and a little from the inside.",
                "He'd love to take it. His hand has other ideas.",
            ]
        },
    ),
    still(
        'ghost_joy',
        'Absalom Quill',
        'ghost_joy',
        at=(300, 196),
        visible=False,
        speaker=GHOST,
        talk=talk_sheet('ghost_joy'),
        filter='opacity(0.86)',
        **HANGS,
    ),
    *creature(
        'church_crow',
        'Crow',
        "A crow on the wall.",
        G(112, 143),
        "A crow on the churchyard wall, like a nephew waiting for the will.",
        "It goes off over the corn, in no hurry, with a remark.",
        [
            IF(
                [F('met_tock')],
                [SAY("Seen a tick about? Caw, it says. That's a no, or a very rude yes.")],
                [SAY("What's the time? Caw, it says. It's as good an answer as any I've had.")],
            ),
            *SFX('crow'),
        ],
        sheet('sprites/crow.png', root=SCN, sequence=IDLE_SEQ['crow'], pass_through=False, hit_min=36),
        stateless=True,
        flee=([G(70, 90), G(-20, 50)], 1.6, 'left'),
        fly=sheet('sprites/crow_fly.png', root=SCN),
        size=(30, 30),
    ),
    *creature(
        'church_hedgehog',
        'Hedgehog',
        "A hedgehog under the yew.",
        G(116, 204),
        "A hedgehog, snuffling through the needles. It's the only bed out here with somebody getting out of it.",
        "It rolls up. I respect that. I've had mornings.",
        "Good hunting.",
        sheet('sprites/hedgehog.png', root=SCN, sequence=IDLE_SEQ['hedgehog'], pass_through=False, hit_min=34),
        stateless=True,
        enter=([G(60, 200)], 4.0, 'right'),
        size=(26, 22),
    ),
]
for o in church:
    if o['id'] == 'church_hedgehog':  # it rolls up where it is, and stays rolled for a good while
        for i in o['interactions']:
            if i['verb'] == 'hand':
                i['then'].append(PLAY_ANIM('church_hedgehog', [2] * 10, 1))
church_hints = [
    H("There's somebody over by that mossy stone, and he looks as if he'd like to be asked.", nudge="I'm not as alone in here as I'd like."),
    H(
        "He wants his name read. It's under the moss, and I'll need something gritty to scrub it with.",
        [F('met_ghost')],
        nudge="It's written down quite clearly. It's just been upholstered.",
    ),
    H(
        "Something gritty. A riverbank would have it, and there's a river out east.",
        [F('tried_stone'), NHAS('sand')],
        nudge="Gritty. Where would there be grit?",
    ),
    H(
        "Sand would shift that moss. There's a beach of it by the troll's bridge.",
        [F('tried_stone'), F('met_troll'), NHAS('sand')],
        nudge="Gritty. Where have I seen grit?",
    ),
    H("The sand, on the stone, and plenty of elbow.", [HAS('sand'), NF('stone_read')], nudge="I've a bag of the grittiest stuff in Brindlemarch."),
    H(
        "Absalom knows about witches. I should ask him everything on his list.",
        [F('stone_read')],
        nudge="He's waited a hundred years for a chat. I could give him five minutes.",
    ),
    H(
        "Seeds to keep her busy, a mirror to turn her curse, catmint for the cat. I've my shopping list.",
        [F('lore_done')],
        nudge="Seeds, mirrors, cats. In that order.",
    ),
    H("He'll keep till tomorrow. The tower, and the clock.", [F('witch_gone')], nudge="I've somebody in a jar who's late."),
    *HE_IS_HOME("Home"),
]
