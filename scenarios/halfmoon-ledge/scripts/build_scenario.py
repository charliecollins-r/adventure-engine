#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: scenario.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py scenario check      (from scenarios/halfmoon-ledge/)

November 1891, Halfmoon Ledge Light, Maine. Keeper Amos Pell dozed off over a complaint to the Lighthouse Board and
the lamp at the top of the tower has gone out. A schooner is steering for it. He needs a new wick, a full can of oil
and a dry match, and the Board's inspector, Haskell, has padlocked the oil. One room, five small puzzles:

  the notice    Haskell's notice under the shelf: the oil key is kept "per Regulation 14, Instructions to
                Light-Keepers"
  the book      the green Instructions on the shelf; its pages were never cut. The wick scissors on the table slit
                page fourteen and the key drops out
  the oil       the key opens the padlock on the oil butt's tap; the empty can under the table fills there
  the wick      Commodore, the ship's cat, sleeps on the wick box and takes no food from a hand: the kipper from
                the supper plate goes in his dish by the stove, and he jumps down
  the matches   Amos's matches are soaked (the roof leaks on his coat); they dry on the hot stove

Then up the ninety-one steps. One warned death (a match struck at the open oil butt), Undo brings it straight back.

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/prop()/pocket() build objects and items, write_json() writes the canonical format. Every picture
comes from the art scripts (make.py art): build_room.py, build_sprites.py, build_idle_life.py, build_floors.py.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import json
from advkit.scenario import *
from advkit.scenario import after_line
from advkit import voice as voicekit, floors, walk
from lines import OPENING, KEY_FOUND, CAT_JUMPS, WIN_LINE, STANDIN_DIR

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'scenario.json')

# Recorded lines are attached by exact text (audio/voice/voices.json, written by `make.py audio` from
# scripts/voice_takes.json): a reworded line goes silent until it is re-recorded.
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}

def have(rel):
    return os.path.exists(os.path.join(SCN, rel))
def SFX(name):
    """A sound from make_audio.py (audio/<name>.mp3), once it exists: never a silent game, never a missing file."""
    rel = f'audio/{name}.mp3'
    return [SOUND(rel)] if have(rel) else []

def V(clip, text):
    """A line's voice: its recording (voices.json, by exact text), else its stand-in murmur, else none."""
    if text in VOICES:
        return VOICES[text]
    rel = f'{STANDIN_DIR}/{clip}.mp3'
    return rel if have(rel) else None

def SAY(text, clip=None, lock=False, **kw):
    """A line in Amos's voice. clip= one of lines.py's voiced lines. lock=True keeps clicks off while it plays."""
    v = V(clip, text) if clip else None
    d = M(text, voice=v, **kw) if v else M(text, **kw)
    if lock:
        d['lock_input'] = True
    return d

R = SCN   # sheet() reads each sprite's sidecar beside its picture (the art scripts' own numbers)
def S(name, **kw):
    return sheet(f'sprites/{name}.png', root=R, **kw)

# ── the room ─────────────────────────────────────────────────────────────────────────────────────────────────────
# backgrounds/room.webp: Gemini's painting read on its own grid at 320x180 (build_room.py). One game pixel is 3 units
# across and 4 down. The floor is traced from its mask (build_floors.py), rule 16.
PAINTING = 'backgrounds/room.webp'
FLOOR_MASK = 'backgrounds/floor_masks/room.png'
walk_area = floors.walk_area_from_mask(os.path.join(SCN, FLOOR_MASK), inset=(22, 12))

# ── Amos ─────────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/keeper_*.png from build_sprites.py: 47x82 game pixels a frame at scale 3 (one sheet pixel = one game pixel).
KEEPER = json.load(open(os.path.join(SCN, 'sprites', 'keeper.json'), encoding='utf-8'))
STRIDE = KEEPER['stride_px'] * 3.0                       # the planted foot's travel per step, in units
PACE = walk.numbers(STRIDE, columns=4, seconds_across=8.0)
STEPS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]
IDLE = S('keeper_idle', talk='talk')
character = {
    'name': 'Amos',
    'sprite_sets': {
        'idle': IDLE,
        'walk': S('keeper_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE),
        'talk': S('keeper_talk'),                       # three mouths over the front idle frame, driven by the voice
    },
    'frame_width': IDLE['frame_width'], 'frame_height': IDLE['frame_height'], 'scale': IDLE['scale'],
    'shadow': {'width': 66, 'height': 10, 'color': 'rgba(20,14,24,0.7)', 'opacity': 0.75, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    'lip_sync': 'always',
    'talk_facing': 'camera',     # his talking art faces us: he turns to say his lines, never talks with his back to us
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── state ────────────────────────────────────────────────────────────────────────────────────────────────────────
tap_locked, tap_open = ST('oil_tap', 'locked'), ST('oil_tap', 'open')
cat_on_box = NF('cat_fed')
ALL_THREE = [HAS('lamp_wick'), HAS('oil_can_full'), HAS('dry_matches')]

# ── poses: Amos kneeling, played in his place (play_pose), at the spot he walks to ───────────────────────────────
DISH_SPOT = (326, 648)       # right of the cat's dish, reaching down-left to it
TAP_SPOT = (668, 680)        # left of the oil butt, reaching right to its tap
BOX_SPOT = (596, 668)        # left of the wick box, reaching right into it
def kneel(id, at, side):
    return prop(id, 'Amos kneeling', *at, S(f'keeper_kneel_{side}', pass_through=True), visible=False)
def KNEEL(id, seconds, then):
    return play_pose(id, seconds, then=then)

# ── the ending: up the stairs, the lamp lit, the light seen from the room, then the card ────────────────────────
WIN_CARD = WIN('The Light at Halfmoon Ledge', WIN_LINE, image='backgrounds/ending.webp',
               **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}), **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}))
CLIMB = TRAVERSE([(888, 686), (900, 652), (918, 622)], 1.6, 'walk', hide_at_end=True, then=[
    SEQ(BEAT(SF('lamp_lit'), SCORE('lamp_lit', 3), CUE('fade_to_black', seconds=1.0, hold=3.2, fade_back=1.4),
             *SFX('stair_climb')),
        BEAT(*SFX('lamp_lit'), wait=4.4),
        BEAT(WIN_CARD, wait=4.5), in_view=False)])
KNEES = SAY("Ninety-one steps. My knees have an opinion about every one of them.")
ENDING = [SF('climbing'), SEQ(BEAT(KNEES), after_line(KNEES, CLIMB, voices=VOICES, gap=0.2), in_view=False)]

def STAIR_TRY():
    """What he says at the foot of the stairs, by what he still lacks (the first missing thing)."""
    return [
        I('move', SAY("No wick, no light. I'm not climbing ninety-one steps to look at a burnt stub."), [NHAS('lamp_wick')]),
        I('move', SAY("And fill the lamp with what? The can's still down here, empty or nearly so."), [NHAS('oil_can_full')]),
        I('move', SAY("Wick and oil, and nothing to light them with. Dry matches first."), [NHAS('dry_matches')]),
        I('move', ENDING),
    ]

# ── the things in it ─────────────────────────────────────────────────────────────────────────────────────────────
objects = [
    obj('window', 'Window', 'The window over the sea.', 282, 176, 110, 240, [
        I('look', SAY("She's still coming. A schooner's lantern, past the ledge, holding course for my light. "
                      "From out there this tower is just a darker piece of the dark."), [NF('lamp_lit')]),
        I('look', SAY("The beam is on the water. Out on the swell, her lantern is swinging away to port.")),
        I('hand', SAY("Rain on the glass, cold enough to ache. Opening it won't light anything.")),
        I('talk', SAY("I could shout. She'd hear the sea and nothing else.")),
    ], walk_to=(338, 664, 'up')),
    obj('stove', 'Stove', 'The cast-iron stove.', 48, 384, 190, 260, [
        I('look', SAY("The stove. Still hot, and it'll stay hot till morning. It's the one thing in here that has "
                      "never let me down.")),
        I('hand', SAY("Hot. I knew it was hot. I touched it anyway. Nineteen years and I still check.")),
        U('wet_matches', [REM('wet_matches'), SHOW('matches_wet_prop'), SHOW('matches_spot'), SF('matches_drying'),
                          SAY("I stand the matchbox on the stove top. Give it a few minutes and they'll strike."),
                          DELAY(20, [SF('matches_dry'), HIDE('matches_wet_prop'), SHOW('matches_prop'),
                                     SAY("The matchbox on the stove has stopped steaming.")])]),
        U('kipper', SAY("Warming it would only make Commodore wait longer, and he's waited since six o'clock.")),
        U('lamp_wick', SAY("A wick on a hot stove is a short wick.")),
        U('dry_matches', SAY("They're dry. Back on the stove they'd only light themselves.")),
    ], walk_to=(262, 680, 'left')),
    obj('matches_spot', 'Matchbox', 'The matchbox drying on the stove.', 190, 440, 36, 34, [
        I('look', SAY("Still steaming. Wet matches only crumble when you strike them."), [NF('matches_dry')]),
        I('look', SAY("Dry. The box is warm, the heads are hard.")),
        I('hand', SAY("Not yet. They're still damp, and a damp match just smears."), [NF('matches_dry')]),
        I('hand', [ADD('dry_matches'), HIDE('matches_prop'), HIDE('matches_spot'), SCORE('matches', 3),
                   SAY("Dry matches. One strike's all I'll need, and I've got a dozen.")]),
    ], visible=False, walk_to=(262, 680, 'left')),
    obj('dish', "Cat's Dish", "Commodore's tin dish.", 252, 588, 70, 40, [
        I('look', SAY("Commodore's dish. Licked clean, then licked again on principle."), [cat_on_box]),
        I('look', SAY("Commodore, eating my supper with his eyes shut. A cat at peace with his crimes.")),
        I('hand', SAY("Empty. He'll want something in it before he takes an interest."), [cat_on_box]),
        I('hand', SAY("Leave him be. A cat over his dinner bites.")),
        U('kipper', [REM('kipper'), SF('cat_fed'), SCORE('cat', 2),
                     KNEEL('kneel_dish', 1.4, [SHOW('kipper_in_dish'), *SFX('cat_thump'), HIDE('cat'),
                                               SHOW('cat_eating'),
                                               SAY(CAT_JUMPS, 'cat_jumps')])]),
    ], walk_to=(*DISH_SPOT, 'left')),
    obj('table', 'Table', 'The keeper’s table.', 360, 445, 255, 180, [
        I('look', SAY("My table. Lamp, ledger, ink, supper. Everything a keeper owns that isn't granite.")),
        I('hand', SAY("Oak, from a wreck that came ashore in '74. It's held my elbows longer than she held a crew.")),
    ], walk_to=(486, 682, 'up')),
    obj('reading_lamp', 'Reading Lamp', 'The little reading lamp.', 408, 356, 46, 100, [
        I('look', SAY("My reading lamp. Same kerosene as the big light, a thousandth of the flame. The lamp up top "
                      "drinks a gallon a night.")),
        I('hand', SAY("It's the only light down here. It stays where it is.")),
        U('dry_matches', SAY("It's lit already. The one up top isn't.")),
        U('oil_can_full', SAY("It's full. This one I never let run dry.")),
    ], walk_to=(430, 682, 'up')),
    obj('ledger', 'Letter', 'An unfinished letter to the Lighthouse Board.', 450, 436, 78, 32, [
        I('look', SAY("My letter to the Board. 'Sirs. The roof leaks onto my coat. The oil is padlocked. Your "
                      "Inspector Haskell...' That's where I fell asleep. The ink dried on 'Haskell'.")),
        I('hand', SAY("I'll finish it in the morning. If there's a morning worth reporting.")),
    ], walk_to=(490, 682, 'up')),
    obj('scissors', 'Wick Scissors', 'The wick scissors.', 360, 430, 44, 26, [
        I('look', SAY("My wick scissors, for trimming the lamp. Sharp enough to part a hair, or a page.")),
        I('hand', [ADD('wick_scissors'), HIDE('scissors'), HIDE('scissors_prop'),
                   SAY("The wick scissors. I'll want them handy.")]),
    ], walk_to=(400, 682, 'up')),
    obj('plate', 'Supper Plate', 'The supper plate.', 544, 438, 56, 30, [
        I('look', SAY("My supper. A kippered herring, cold. Commodore has been watching it since six o'clock."),
          [NF('kipper_taken')]),
        I('look', SAY("An empty plate and a smell of herring. Commodore's two favorite things.")),
        I('hand', [ADD('kipper'), SF('kipper_taken'), HIDE('kipper_prop'),
                   SAY("I take the kipper. Supper can wait. The ship can't.")], [NF('kipper_taken')]),
        I('hand', SAY("Nothing left on it but the smell.")),
    ], walk_to=(566, 682, 'up')),
    obj('notice', 'Notice', "Inspector Haskell's notice.", 549, 304, 50, 86, [
        I('look', [SAY("'NOTICE. By order of the Lighthouse Board, the oil butt is locked. The key is kept per "
                       "Regulation 14, Instructions to Light-Keepers. Keepers will not drink the lamp oil. "
                       "E. Haskell, Inspector.'"),
                   SF('read_notice'), SCORE('notice', 2)]),
        I('hand', SAY("He nailed it up himself. It's the only nail in this house he's ever driven.")),
    ], walk_to=(574, 682, 'up')),
    obj('shelf', 'Shelf', 'The bookshelf.', 498, 168, 88, 104, [
        I('look', SAY("Tide tables, a Bible, the Coast Pilot, and a book about whales I've read eleven times.")),
        I('hand', SAY("Nothing up there is going to fill a lamp.")),
    ], walk_to=(540, 682, 'up')),
    obj('book', 'Green Book', 'Instructions to Light-Keepers.', 586, 172, 50, 96, [
        I('look', SAY("Instructions to Light-Keepers, the Board's own book, green as a seasick passenger."),
          [NF('read_notice')]),
        I('look', SAY("Instructions to Light-Keepers. Regulation 14 is the one that says where the oil key is kept.")),
        I('hand', SAY("I take it down and thumb it. The Board sent it uncut, the pages still folded shut at the "
                      "edges. Nobody's read it, me included. Something flat and hard is sealed in near the front. "
                      "I put it back.")),
        U('wick_scissors', [ADD('oil_key'), SF('key_found'), SCORE('key', 4),
                            SAY(KEY_FOUND, 'key_found')], [NF('key_found')]),
        U('wick_scissors', SAY("I've had what I wanted from page fourteen. Fifteen is about fire. I can guess what it says.")),
    ], walk_to=(606, 682, 'up')),
    obj('oil_can_spot', 'Oil Can', 'The empty oil can.', 400, 584, 42, 42, [
        I('look', SAY("The lamp's oil can, under the table where it rolled. Empty. That's the trouble.")),
        I('hand', [ADD('oil_can'), HIDE('oil_can_spot'), SAY("The oil can. Light as a promise.")]),
    ], sprite=S('prop_oil_can'), walk_to=(450, 682, 'left')),
    obj('wick_box', 'Wick Box', 'The box of spare wicks.', 604, 524, 82, 94, [
        I('look', SAY("The wick box. New wicks in there, a hundred of them. And on top, Commodore."), [cat_on_box]),
        I('look', SAY("The wick box, free of cats for the first time since September.")),
        I('hand', SAY("Not while he's on it. He'd take my thumb for the trouble."), [cat_on_box]),
        I('hand', [KNEEL('kneel_box', 1.4, [ADD('lamp_wick'), SCORE('wick', 2),
                                             SAY("A new wick, still warm from the cat. Fair trade for a kipper.")])],
          [NHAS('lamp_wick')]),
        I('hand', SAY("One wick will do. The Board counts them.")),
    ], walk_to=(*BOX_SPOT, 'right')),
    obj('cat', 'Commodore', 'Commodore, the cat.', 645, 530, 87, 60, [
        I('look', SAY("Commodore. Ship's cat off the Mary Pell, retired here with me. Eighteen pounds, asleep on "
                      "the wick box, and he knows exactly which box it is.")),
        I('talk', [*SFX('cat_grumble'), SAY("'Commodore. Shift.' One ear moves. The rest of him declines.")]),
        I('hand', [*SFX('cat_grumble'),
                   SAY("He growls before my hand gets there. Eighteen pounds of sleeping tom, and I need both thumbs "
                       "to light a lamp.")]),
        U('kipper', SAY("He won't take it from a hand. Ship's cat: he eats from his dish, or he doesn't eat.")),
        U('wick_scissors', SAY("I'm desperate, not foolish.")),
    ], sprite=S('cat_loaf'), walk_to=(*BOX_SPOT, 'right'), name_in_line='Commodore'),
    obj('barrel', 'Oil Butt', 'The oil butt.', 676, 444, 156, 184, [
        I('look', SAY("The oil butt. Forty gallons of kerosene. Regulation Fifteen says no naked flame within six "
                      "feet of it, and for once Haskell and I agree.")),
        I('hand', SAY("Full, by the sound of it. The trouble's getting it out.")),
        U('dry_matches', DIE("Regulation Fifteen",
                             "I struck a match to see the oil better. I saw it very well, for about a second. Page "
                             "fifteen: no naked flame within six feet of the oil. Fill the can, then strike the match "
                             "ninety-one steps up, where it belongs.", **({'sound': 'audio/boom.mp3'} if have('audio/boom.mp3') else {}))),
        U('wet_matches', SAY("Wet matches next to forty gallons of kerosene. Two good reasons not to.")),
    ], walk_to=(*TAP_SPOT, 'right')),
    obj('oil_tap', 'Tap', 'The tap on the oil butt.', 692, 550, 36, 54, [
        I('look', SAY("The tap, with Haskell's padlock through the handle. Board property, Board padlock."), [tap_locked]),
        I('look', SAY("The tap, unlocked. The padlock hangs open on its hasp.")),
        I('hand', SAY("Padlocked. Haskell's padlock, Haskell's key, Haskell's lighthouse, apparently."), [tap_locked]),
        I('hand', SAY("Kerosene all over the floor won't light anything. It wants the can under it.")),
        U('oil_key', [SS('oil_tap', 'open'), REM('oil_key'),
                      KNEEL('kneel_tap', 1.2, [*SFX('padlock'), HIDE('padlock_prop'), SHOW('padlock_open_prop'),
                                               SAY("The key turns. The padlock drops open. Haskell would be appalled.")])],
          [tap_locked]),
        U('oil_can', SAY("Padlocked. The can stays as empty as the lamp."), [tap_locked]),
        U('oil_can', [REM('oil_can'), SCORE('oil', 4),
                      play_pose('kneel_tap', 2.0, sound='audio/pour.mp3',
                                then=[ADD('oil_can_full'), SAY("A full can. Enough to burn till sunrise.")])]),
        U('oil_can_full', SAY("It's full. Any more and I'd be carrying it in my boots.")),
        U('dry_matches', DIE("Regulation Fifteen",
                             "I struck a match to see the oil better. I saw it very well, for about a second. Page "
                             "fifteen: no naked flame within six feet of the oil. Fill the can, then strike the match "
                             "ninety-one steps up, where it belongs.", **({'sound': 'audio/boom.mp3'} if have('audio/boom.mp3') else {}))),
    ], state='locked', walk_to=(*TAP_SPOT, 'right')),
    obj('stair', 'Stairs', 'The iron stairs up the tower.', 836, 30, 120, 630, [
        I('look', SAY("Ninety-one iron steps up to the lamp. I've counted them every night for nineteen years. Some "
                      "nights they count back.")),
        *STAIR_TRY(),
        I('hand', SAY("Cold iron. It'll be colder at the top.")),
        U('dry_matches', SAY("Not down here. The match is for the lamp.")),
    ], walk_to=(888, 686, 'up')),
    # what shows and hides: props laid over the painting (no clicks of their own)
    prop('scissors_prop', 'Wick scissors', 381, 452, S('prop_scissors', pass_through=True)),
    prop('kipper_prop', 'Kipper', 570, 458, S('prop_kipper', pass_through=True)),
    prop('kipper_in_dish', 'Kipper in the dish', 286, 612, S('prop_kipper', pass_through=True), visible=False),
    prop('matches_wet_prop', 'Wet matches', 207, 472, S('prop_wet_matches', pass_through=True), visible=False),
    prop('matches_prop', 'Dry matches', 207, 472, S('prop_matches', pass_through=True), visible=False),
    prop('padlock_prop', 'Padlock', 713, 600, S('prop_padlock', pass_through=True)),
    prop('padlock_open_prop', 'Padlock, open', 713, 602, S('prop_padlock_open', pass_through=True), visible=False),
    prop('cat_eating', 'Commodore eating', 300, 620, S('cat_eat', pass_through=True, fade_in=0.3), visible=False),
    kneel('kneel_dish', DISH_SPOT, 'l'), kneel('kneel_tap', TAP_SPOT, 'r'), kneel('kneel_box', BOX_SPOT, 'r'),
]
# Small things are looked at from close by: he walks up first (SCENARIO_SCHEMA → Look range).
for o in objects:
    if o['id'] in ('matches_spot', 'scissors', 'plate', 'oil_can_spot', 'oil_tap', 'ledger', 'notice', 'dish'):
        o['look_range'] = 150

# What the player will try with each item on each thing, in Amos's words (first match wins: these go after the
# interactions above, so they never shadow one; a pair already answered above is skipped).
TRIES = {
    'wet_matches': {
        'window': "Hold them out in the rain? They're wet enough already.",
        'reading_lamp': "The little lamp would dry them by Easter. The stove's ten times hotter.",
        'cat': "Commodore doesn't dry things. Commodore doesn't do things.",
        'stair': "Carry wet matches up ninety-one steps and I'll have wet matches at the top.",
        'ledger': "I'll put them in the letter. 'Item: one box of matches, drowned by your roof.'",
        'oil_tap': "Wet matches next to forty gallons of kerosene. Two good reasons not to.",
        'wick_box': "The wicks are dry. I'd like them to stay that way.",
    },
    'dry_matches': {
        'window': "Signal her with a match? She'd need a spyglass and a miracle.",
        'cat': "Singe the cat? He'd never let me forget it, and he has a long memory.",
        'wick_box': "The wicks are for up top. Lit down here they're just a fire.",
        'ledger': "Burn the letter? Tempting. Then the Board would never know what I think of Haskell.",
        'notice': "Burning Haskell's notice would be the happiest minute of my year. Later.",
        'book': "Burn the Board's own book? Page fifteen would have something to say about that.",
        'dish': "Cooking for the cat now? He'd only want it served cold.",
    },
    'wick_scissors': {
        'notice': "Cut his notice down? It would only come back, in triplicate.",
        'ledger': "The letter's fine. It's Haskell that wants trimming.",
        'reading_lamp': "Its wick's trimmed. I trimmed it at supper, before I nodded off.",
        'window': "Cut the storm out of the window? I wish.",
        'plate': "I'll not fillet a kipper with wick scissors. I have some standards.",
        'oil_tap': "Scissors against Haskell's padlock. The padlock wins.",
    },
    'oil_key': {
        'barrel': "The padlock's on the tap, down at the front.",
        'wick_box': "The wick box has no lock. Commodore is the lock.",
        'notice': "I'd like to show it to him. He's in Portland, asleep, with a fire going.",
        'book': "It's been in there long enough.",
        'stair': "The tower's never been locked. Haskell hasn't thought of it yet.",
        'cat': "Commodore has never once been unlocked.",
        'stove': "Melt down Haskell's key? I'd only be writing to the Board for another.",
    },
    'oil_can': {
        'barrel': "It fills at the tap, not through the bung.",
        'reading_lamp': "An empty can and a full little lamp. I won't rob it; it's all the light I've got.",
        'stair': "Carry an empty can up ninety-one steps? That's how keepers get a reputation.",
        'stove': "Warming an empty can only gets me a warm empty can.",
        'window': "Catch rainwater for the lamp? Even the Board knows water won't burn.",
    },
    'oil_can_full': {
        'stove': "Kerosene and a hot stove. I'd rather not find out how that goes.",
        'barrel': "It's full. The butt can keep the rest.",
        'stair': "Up there is where it goes. With a wick and a match.",
        'cat': "He's had my supper. He's not having the lamp oil.",
        'table': "Set it down and I'll forget it's there. It comes with me.",
    },
    'kipper': {
        'plate': "It was there before. He's not fooled by that twice.",
        'table': "Back on the table, it stays my supper, and he stays on the box.",
        'wick_box': "Bait the box? He's already on it. That's the trouble.",
        'window': "Wave a herring at a schooner? They have their own.",
        'stair': "He'd follow it up ninety-one steps. I'd rather he followed it to his dish.",
    },
    'lamp_wick': {
        'reading_lamp': "This one's for the big light. Mine's fine.",
        'cat': "He's done his part. He kept it warm.",
        'stair': "Up there is where it goes, with oil and a match.",
        'wick_box': "One's enough. Back in the box it lights nothing.",
        'barrel': "Soak it now and I'll drip kerosene up ninety-one steps.",
        'dish': "Commodore would only try to eat that too.",
    },
}
_by_id = {o['id']: o for o in objects}
for item_id, lines in TRIES.items():
    for oid, text in lines.items():
        o = _by_id[oid]
        if any(i['verb'] == 'use_item' and i.get('item') == item_id for i in o['interactions']):
            sys.exit(f'TRIES: {item_id} on {oid} is answered above already')
        o['interactions'].append(U(item_id, SAY(text)))

# the things that move (build_idle_life.py): the stove's fire, the reading lamp, the schooner's lantern. The first two
# are crops of the painting itself, drawn as painted (filter none) and cut square on purpose (edge_ok).
IDLE_FILE = os.path.join(HERE, 'idle_life.json')
IDLE_LIFE = json.load(open(IDLE_FILE, encoding='utf-8'))
objects += [prop(k, v['name'], *v['position'], {**v['sprite'], 'filter': 'none', 'edge_ok': ['left', 'right', 'top', 'bottom']}) for k, v in IDLE_LIFE.items()]
# the lantern goes away once the light is lit (she has turned off)
for o in objects:
    if o['id'] == 'schooner_light':
        o['visible_when'] = [NF('lamp_lit')]

# Lights that breathe (fractions of the picture): the stove's grate, the reading lamp, the window's storm light.
# Once the lamp is lit, its beam sweeps past the window every few seconds.
LIGHTS = [light(0.197, 0.77, 0.16, [255, 140, 60], 0.9, 0.25, 0.22, 0),
          light(0.444, 0.56, 0.20, [255, 200, 120], 1.3, 0.12, 0.2, 0.7),
          light(0.35, 0.40, 0.14, [120, 160, 230], 0.3, 0.2, 0.12, 1.4)]
# the room is lit by a stove and one small lamp on a night of rain: the sprites are drawn darker and a little cooler
SPRITE_FILTER = 'brightness(0.72) saturate(0.9)'
BEAM = LIGHTS + [light(0.35, 0.36, 0.22, [255, 236, 180], 1.6, 0.9, 0.35, 0)]

# Items, each with its icon (items/<id>.png, build_sprites.py). pocket(id, name, desc, built-in icon, look line).
items = [
    pocket('wet_matches', 'Wet Matches', 'A box of matches, soaked.', 'note',
           SAY("Lucifers, soaked through. The roof leaks onto my coat hook. I wrote to the Board about that in March.")),
    pocket('dry_matches', 'Dry Matches', 'A box of dry matches.', 'note',
           SAY("Dry as a sermon, and warm from the stove.")),
    pocket('wick_scissors', 'Wick Scissors', 'Scissors for trimming a lamp wick.', 'tool',
           SAY("Thirty years trimming wicks with these. Tonight they cut paper.")),
    pocket('oil_key', 'Brass Key', 'The key to the oil butt.', 'key',
           SAY("A small brass key, stamped H.L.B. for the Board. It has never opened anything for me before tonight.")),
    pocket('oil_can', 'Oil Can', 'The lamp’s oil can, empty.', 'tool',
           SAY("Empty. It holds a night's burning, give or take a squall.")),
    pocket('oil_can_full', 'Full Oil Can', 'The lamp’s oil can, full of kerosene.', 'tool',
           SAY("Full to the brim, and twice the weight it was.")),
    pocket('kipper', 'Kipper', 'My supper, which Commodore thinks is his.', 'note',
           SAY("My supper, a kippered herring. Commodore has strong views on who should eat it.")),
    pocket('lamp_wick', 'Lamp Wick', 'A new lamp wick.', 'note',
           SAY("Flat cotton wick, a hand's width, and warm, because a cat slept on it.")),
]
# each item's own answer for the things it doesn't fit (`{object}` reads the thing's name mid-sentence)
ITEM_FALLBACK = {
    'wet_matches': "Wet matches won't do a thing to the {object}. They won't do a thing at all.",
    'dry_matches': "Not the {object}. One match, one lamp, ninety-one steps up.",
    'wick_scissors': "The {object} needs no trimming tonight.",
    'oil_key': "The key's for Haskell's padlock, not the {object}.",
    'oil_can': "An empty can and the {object}. They've nothing to say to each other.",
    'oil_can_full': "Not a drop on the {object}. That's the lamp's oil.",
    'kipper': "The {object} doesn't eat herring. Commodore does.",
    'lamp_wick': "The wick goes in the lamp up top, not the {object}.",
}
for it in items:
    it['icon_file'] = f'items/{it["id"]}.png'
    del it['icon']
    it['fallback'] = [ITEM_FALLBACK[it['id']]]

# ── the opening: dropped into the room (setting.wake), then Amos speaking, each line after the last one's voice ─────
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=2.4),
    *[BEAT(SAY(t, c, lock=True), after_voice=True, wait=0.35) for c, t in OPENING[1:]])

# The schooner keeps coming while he works: three remarks, a few minutes apart, until the lamp is lit.
def SCHOONER(id, at, text):
    return {'id': id, 'trigger': ALL(AFTER(at), NF('climbing')), 'one_shot': True, 'effects': [SAY(text)]}
events = [
    SCHOONER('schooner_1', 80, "The schooner's lantern is nearer. She hasn't turned."),
    SCHOONER('schooner_2', 190, "Closer. I can see her lantern swing as she rolls."),
    SCHOONER('schooner_3', 320, "Close enough to hail is close enough to hit. Move, Amos."),
]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death') if have(f'audio/{k}.mp3')}

# Hints: the LAST matching one is shown, so the order is least to most urgent. Each nudges first, then answers.
hints = [
    H("I need a new wick, a full can of oil and a dry match, then the stairs.",
      nudge="The light up top wants three things before it'll burn."),
    H("Commodore eats from his dish, not from a hand. Put my kipper in his dish by the stove.",
      [cat_on_box], nudge="Commodore is asleep on the wick box. Only food will move him."),
    H("He's off the box. Take a wick.", [F('cat_fed'), NHAS('lamp_wick')],
      nudge="The wick box is free."),
    H("Haskell's notice, under the shelf, says where he keeps the oil key.", [tap_locked, NF('read_notice')],
      nudge="The oil butt is padlocked. Someone left a notice about that."),
    H("The green book on the shelf is the Instructions. Its pages were never cut: the wick scissors on the table "
      "will open page fourteen.", [tap_locked, F('read_notice'), NHAS('oil_key')],
      nudge="Regulation 14, Instructions to Light-Keepers. That book is on my shelf."),
    H("Use the brass key on the padlock on the oil butt's tap.", [HAS('oil_key')],
      nudge="A brass key, and a brass padlock on the tap."),
    H("The empty oil can is under the table. Fill it at the tap.", [tap_open, NHAS('oil_can_full')],
      nudge="The tap's open. Now I need something to fill."),
    H("The matches on the stove are dry. Take them.", [F('matches_dry'), NHAS('dry_matches')],
      nudge="The matchbox on the stove has stopped steaming."),
    H("Set the wet matches on the hot stove to dry.", [HAS('wet_matches')],
      nudge="My matches are soaked, and the stove is hot."),
    H("Up the stairs. Ninety-one of them.", ALL_THREE, nudge="Wick, oil, match. That's everything."),
]

scenario = {
    'schema_version': '1.0',
    'metadata': {
        "id": "halfmoon-ledge",
        "title": "The Light at Halfmoon Ledge",
        "description": ("Maine, November 1891. Keeper Amos Pell nods off over a complaint to the Lighthouse Board and "
                        "wakes to find the light out and a schooner steering for the ledge. He needs a new wick, a "
                        "full can of oil and a dry match, and the Board's inspector has padlocked the oil."),
        "tagline": "The light is out, a schooner is coming, and the oil is padlocked.",
        "difficulty": "easy",
        "estimated_minutes": 8,
        "difficulty_rating": 3,
        "play_time": "5-10 min",
        "tags": ["theme: lighthouse", "theme: 1890s Maine", "style: pixel art", "feature: one room",
                 "feature: voiced", "cozy"],
        "version": "1.0",
        "lint": {"locale": "en-US"},
        "generated_by": "scripts/build_scenario.py",
        "audience": "all",
        "made_by": "an AI agent",
        "made_prompt": ("A super, super small single-room adventure: an old lighthouse keeper on a stormy night on "
                        "the 1890s Maine coast, in 1990 pixel art."),
        "rooms": 1,
        "credits": ("Made by an AI agent: story, puzzles, code and the prompts for every picture. Pictures by Google "
                    "Gemini through the agent; the voice of Amos by ElevenLabs through the agent; music and sound "
                    "made by code (tools/chiptune.py, tools/sfx.py)."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
    },
    'setting': {
        "initial_view": "room",
        "ambient_text": "The keeper's room at the foot of Halfmoon Ledge Light, on a night of rain.",
        "pixel_art": {"width": 320, "height": 180},
        "subtitle_style": "box",
        "fallbacks": {
            "look": ["Granite and damp. The Board's finest.", "Nothing there I haven't looked at for nineteen years."],
            "hand": ["That can stay where it is.", "Not tonight. I've a lamp to light."],
            "talk": ["Nineteen years alone on a rock. I've talked to worse, but not tonight."],
            "move": ["The only way I'm going tonight is up those stairs."],
            "use_item": ["The {item} won't help there.", "That's no place for the {item}."],
            "combine": ["Those two have nothing to say to each other."],
            "empty": {"look": ["Granite. The Board's finest."], "hand": ["Nothing there but wall."]},
            "self": {"look": ["Amos Pell, keeper. Sixty-three, and every year of it in my knees."]},
        },
        'max_score': 20,
        'wake': {'hold_seconds': 0.4, 'fade_seconds': 2.0},
        'item_tip': 'My pockets are on the right: click an item, then the thing to use it on.',
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
        **({'music': 'audio/music_room.mp3', 'music_volume': 0.25} if have('audio/music_room.mp3') else {}),
    },
    'views': [{
        'id': 'room', 'name': "The Keeper's Room", 'background_key': 'room', 'background_file': PAINTING,
        'objects': [o['id'] for o in objects],
        'character': {'x': 486, 'y': 682, 'facing': 'down', 'sprite_set': 'idle'},
        'walk_area': walk_area,
        'ambient_lighting': {'flicker': False, 'lights': LIGHTS},
        'sprite_filter': SPRITE_FILTER,
        'lighting_variants': [{'when': [F('lamp_lit')], 'lighting': {'flicker': False, 'lights': BEAM}}],
        'particles': [
            # the storm: lightning inside the clouds in the window, now and then
            {'kind': 'flash', 'region': {'x': 288, 'y': 186, 'width': 98, 'height': 140}, 'first': 6,
             'every': [9, 18], 'size': [20, 34], 'opacity': 0.3},
            # rain on the glass
            {'kind': 'drift', 'region': {'x': 288, 'y': 186, 'width': 98, 'height': 220}, 'count': 6, 'angle': 100,
             'spread': 4, 'speed': 170, 'sway': 0, 'period': [1.0, 1.6], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
            # steam off the wet matchbox drying on the stove
            {'kind': 'drift', 'region': {'x': 192, 'y': 404, 'width': 30, 'height': 60}, 'count': 3, 'angle': -90,
             'spread': 12, 'speed': 9, 'sway': 3, 'period': [2.5, 4.0], 'size': 2, 'opacity': 0.3,
             'color': [220, 220, 230], 'when': [F('matches_drying'), NF('matches_dry')]},
        ],
        'hints': hints,
    }],
    'items': items,
    'combinations': [],
    'objects': objects,
    'character': character,
    'events': events,
    'phases': [{'id': 'start', 'name': 'The keeper’s room', 'on_enter': [ADD('wet_matches'), opening]}]   # his matches, in his pocket from the start,
}

if __name__ == '__main__':
    check_score(scenario)      # max_score is exactly the points on offer
    check_views(scenario)      # every object is in exactly one view
    voicekit.attach(scenario, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice')))
    write_json(scenario, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(scenario['views'])} views, {len(objects)} objects, {len(items)} items; "
          f"walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps ({PACE['seconds_across']} s across)")
