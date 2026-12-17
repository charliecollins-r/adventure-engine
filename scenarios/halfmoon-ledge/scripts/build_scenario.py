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

Then up the ninety-one steps, and the payoff plays in the room: he climbs the spiral out of sight, the beam sweeps
the window and the schooner's lantern runs off to port, then the card. The schooner shows nearer in the window at each
of its three remarks. One warned death (a match struck at the oil butt, after a warning), Undo brings it back.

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

# The keeper's asides (bonus points, setting.max_bonus): five lines off the path. The first one heard says so, once,
# after its own line, so a player learns there are more while he can still go looking (the card counts them).
ASIDE_CUE = "That's one of my asides. This room has five, if you poke at the right things."
def ASIDE(text, id):
    line = SAY(text)
    return [SCORE(id, 1, bonus=True),
            IF([NF('aside_heard')], [SF('aside_heard'), SEQ(BEAT(line), after_line(line, SAY(ASIDE_CUE), gap=0.3))],
               [line])]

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

# ── poses: Amos kneeling and reaching, played in his place (play_pose) ─────────────────────────────────────────
# sprites/keeper_reach_{low,high}_{l,r}.png (build_sprites.py): a stoop, then a kneel with both hands a forearm ahead.
# keeper.json says where the hands are on the kneel frame (from the sprite's bottom-centre, facing right), so each
# spot is worked out from the thing he touches: his hands land on the dish's rim, the tap, the wick box's lid.
REACH = KEEPER['reach']
def spot(target, kind, facing):
    """Where he kneels so his hands are at `target` (x, y in 960x720)."""
    dx, dy = REACH[kind]['hand_dx'], REACH[kind]['hand_dy']
    return (round(target[0] + (dx if facing == 'left' else -dx)), round(target[1] + dy))
DISH_HANDS, TAP_HANDS, BOX_HANDS = (292, 598), (712, 575), (622, 545)
DISH_SPOT = spot(DISH_HANDS, 'low', 'left')      # right of the dish, reaching down-left into it
TAP_SPOT = spot(TAP_HANDS, 'high', 'left')        # right of the tap, in front of the butt: clear of the box and the cat
BOX_SPOT = spot(BOX_HANDS, 'high', 'right')       # left of the wick box, reaching to its lid
STEP_BACK = (215, 700)                            # where he stands back to, by the stove: clear of the leap and the dish
def kneel(id, at, kind, side):
    return prop(id, 'Amos kneeling', *at, S(f'keeper_reach_{kind}_{side}', pass_through=True), visible=False)
def KNEEL(id, seconds, then):
    return play_pose(id, seconds, then=then)

# ── the ending: up the spiral, then the payoff in the room (no fade), then the card ───────────────────────────────
WIN_CARD = WIN('The Light at Halfmoon Ledge', WIN_LINE, image='backgrounds/ending.webp', celebrate=False,
               epilogue=[{'when': [F('schooner_3')], 'text': "She came near enough that I heard her bell as she went about."},
                         {'when': [NF('schooner_3')], 'text': "She never knew how near she came."},
                         # the Mary Pell (the cat's look, the window's second stage, his own look) paid off
                         {'text': "I wrote my brother that night too, about the Mary Pell's cat and a schooner that "
                                  "turned. That letter I finished."},
                         {'text': "Commodore was back on the wick box by midnight."}],
               **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}), **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}))
# the schooner, at whichever stage of her approach is showing, as the beam finds her: at stages 2 and 3 her picture
# gives way to the same ship lit gold, which goes about (her length shortening to stern-on) and runs off to the left,
# smaller and fading (sprites/idle/ship_away_*.png, played once); earlier, her lantern alone slides away and fades
def RUN_OFF():
    at = json.load(open(os.path.join(HERE, 'idle_life.json'), encoding='utf-8'))   # each starts on its stage's spot
    def run(oid, dx, dy, secs=3.4):
        x, y = at[oid]['position']
        return [SHOW(oid), MOVE_OBJ(oid, [(x - dx, y - dy)], secs, hide_at_end=True, fade_out=1.4)]
    lantern = [MOVE_OBJ('schooner_light', [(318, 340)], 3.4, hide_at_end=True, fade_out=1.6)]
    stage1 = [MOVE_OBJ('schooner_light_1', [(306, 352)], 3.4, hide_at_end=True, fade_out=1.6)]
    return IF([F('schooner_3')], run('ship_away_3', 22, 12),
              [IF([F('schooner_2')], run('ship_away_2', 20, 10), [IF([F('schooner_1')], stage1, lantern)])])
WINDOW_LIT = "The beam is on the water. Out on the swell, her lantern is swinging away to port."
# the payoff, bookending the opening: a beat in the room (the flash, the beam in the window), then the opening's own
# shot answered (setting.cutscenes.lamp_lit: the lamp lit, the beam out, the schooner going about under it, her bell),
# then the card. No line over it: the picture says it, and the card tells it.
CLIMAX = SEQ(
    BEAT(SF('lamp_lit'), SCORE('lamp_lit', 3), *SFX('lamp_lit'), CUE('flash', seconds=0.8, color=[255, 230, 160]),
         RUN_OFF()),
    BEAT(CUTSCENE('lamp_lit', then=[WIN_CARD]) if have('backgrounds/intro_sea_lit.webp') else WIN_CARD, wait=1.4),
    in_view=False)
# up the painted spiral: round its outside, behind the column and up through the hatch, where the ceiling (a
# foreground cut from the painting while he climbs) covers him
# on the treads: up the lower flight on the right, behind its outer rail (sprites/idle/stair_rail.png, cut from the
# painting and drawn in front of him while he climbs), round onto the flight above, then up through the hatch
CLIMB_PATH = [(902, 640), (906, 600), (900, 560), (890, 520), (872, 480), (846, 446), (816, 414), (798, 376),
              (792, 336), (800, 296), (814, 256)]
CLIMB = TRAVERSE(CLIMB_PATH, 6.0, 'walk', hide_at_end=True, then=[CLIMAX])
# his first line on the stair: the clock if she is close (schooner_3), else his knees
KNEES = IF([F('schooner_3')], [SAY("Ninety-one steps, and she's nearer with every one.")],
           [SAY("Up I go. I stop at the fortieth step to let my knees catch up.")])
# he carries the three things up: the item strip empties as he climbs (nothing after the climb needs them)
TAKEN_UP = [REM('lamp_wick'), REM('oil_can_full'), REM('dry_matches')]
ENDING = [SF('climbing'), SEQ(BEAT(KNEES, CLIMB, *SFX('stair_climb'), *TAKEN_UP), in_view=False)]

def STAIR_TRY():
    """What he says at the foot of the stairs, by what he still lacks (the first missing thing)."""
    return [
        I('move', SAY("No wick, no light. I'm not climbing up there to look at a burnt stub."), [NHAS('lamp_wick')]),
        I('move', SAY("And fill the lamp with what? The can's under the table, empty."), [NHAS('oil_can_full')]),
        I('move', SAY("Wick and oil, and nothing to light them with. Dry matches first."), [NHAS('dry_matches')]),
        I('move', ENDING),
    ]

# the cat comes down: Amos steps back from the dish, then Commodore leaps from the box to it (move_object) and lands
# with a thump on the voiced line
CAT_LEAP = [HIDE('cat'), SHOW('cat_leap'),
            MOVE_OBJ('cat_leap', [(560, 486), (440, 520), (352, 612)], 1.0, hide_at_end=True, fade_out=0.05,
                     then=[SHOW('cat_eating'), *SFX('cat_thump'), SAY(CAT_JUMPS, 'cat_jumps')])]
STEP_ASIDE = TRAVERSE([STEP_BACK], 1.3, 'walk', then=[SET_CHAR(facing='right'), *CAT_LEAP])

# Regulation Fifteen: the first match struck near the oil is a warning; the second is the card
FIRE_WARNING = [SF('fire_warned'),
                SAY("I have the match half out of the box before I remember. Six feet, Amos. It's stenciled right "
                    "there on the butt. The match is for the lamp, up top.")]
# the second match: a flash and the room shaking with the boom on it, then the card (no dead cut to a quiet room)
FIRE_DEATH = SEQ(
    BEAT(CUE('flash', seconds=0.7, color=[255, 168, 72]), CUE('shake', shake=7, seconds=0.9), *SFX('boom')),
    BEAT(DIE("Regulation Fifteen",
             "I struck a match to see the oil better. I saw it very well, for about a second. In Portland, Haskell "
             "slept on, proved right."), wait=1.1), in_view=False)
# more ways to die (owner, Dec 17 2026: King's Quest V danger, every one fair): each is said or seen first, the first
# careless try only warns (a flag), the second is the card. Unvoiced.
def BLAST(title, reason, line=None):
    return SEQ(BEAT(*([SAY(line)] if line else []), CUE('flash', seconds=0.7, color=[255, 168, 72]),
                    CUE('shake', shake=7, seconds=0.9), *SFX('boom')),
               BEAT(DIE(title, reason), wait=max(1.1, round(len(line) / 16, 1)) if line else 1.1), in_view=False)
def WARNED(flag, warn, death, verb='use_item', item=None):
    mk = (lambda then, when: U(item, then, when)) if verb == 'use_item' else (lambda then, when: I(verb, then, when))
    return [mk([SF(flag), SAY(warn)], [NF(flag)]), mk(death, [F(flag)])]
STOVE_OIL = WARNED('stove_oil_warned', "I have the can over the stove top before my arm stops me. Kerosene on hot "
                   "iron. That's a bonfire with a lighthouse round it.",
                   BLAST("Flash Point", "I warmed the oil to make it burn better. It burned better. Kerosene and a hot "
                         "stove don't mix: the can goes up the stairs, cold.",
                         "I tip the can to warm the oil a little. A little runs down the side and finds the iron."),
                   item='oil_can_full')
LAMP_OIL = WARNED('lamp_oil_warned', "I have the cap off before I see the flame under my hand. Filling a lit lamp: "
                  "that's how keepers' widows get their pensions.",
                  BLAST("Topped Up", "Never fill a lamp that's burning. The Board's book says so on page nine, "
                        "and I never cut page nine either. The full can is for the lamp up top.",
                        "I top up the little lamp while it burns. The kerosene finds the flame first."),
                  item='oil_can_full')
WINDOW_GALE = WARNED('window_warned', "I get the sash up an inch and the gale nearly takes it out of my hands. My "
                     "letter's on the floor and the reading lamp jumps on the table. I slam it shut. All the way "
                     "open, in this, and that lamp goes over.",
                     SEQ(BEAT(SAY("I throw the sash up to hail her. The gale comes in like a wall, and takes the "
                                  "reading lamp off the table with it."), CUE('shake', shake=9, seconds=1.0),
                              *SFX('intro_thunder')),
                         BEAT(CUE('flash', seconds=0.8, color=[255, 168, 72]), *SFX('boom'), wait=4.4),
                         BEAT(DIE("Nor'easter", "Nineteen years on this rock and I opened a window in a November gale. "
                                  "Nobody out there could hear me anyway. Light the lamp up top: that's how a keeper "
                                  "shouts."), wait=1.1), in_view=False),
                     verb='hand')
# no glow on things he can take (owner, Dec 16 2026): a pickup reads by its size, its contrast and a Look line

# taking the dry matches off the stove (the matchbox's Hand, or the stove's once they are dry)
TAKE_MATCHES = [ADD('dry_matches'), SF('matches_taken'), HIDE('matches_prop'), HIDE('matches_spot'), SCORE('matches', 3),
                SAY("Dry matches. One strike's all I'll need, and I've got a dozen.")]
# beside the window: from here his head is clear of the glass (the schooner's stages). At the stove he stands on its
# right, past its flank, so the stove top, the drying matchbox and its steam are in view while he waits.
BESIDE_WINDOW = (262, 690)
STOVE_FLANK = (330, 690)

# ── the things in it ─────────────────────────────────────────────────────────────────────────────────────────────
objects = [
    obj('window', 'Window', 'The window over the sea.', 282, 176, 110, 240, [
        I('look', SAY(WINDOW_LIT), [F('lamp_lit')]),
        I('look', SAY("I can count her sails now. She can't see the rock under her, and she can't see me."),
          [F('schooner_3')]),
        I('look', SAY("Nearer, and rolling hard. Somebody's brother is on that deck. Mine sailed the Mary Pell past "
                      "this ledge for twenty years."), [F('schooner_2')]),
        I('look', SAY("Nearer now. Her lantern's a hand lower on the glass than it was. She hasn't seen the ledge."),
          [F('schooner_1')]),
        I('look', SAY("She's still coming. A schooner's lantern, past the ledge, holding course for my light. "
                      "From out there this tower is a rock with no light on it, same as the ledge.")),
        *WINDOW_GALE,
        I('talk', SAY("I could shout. She'd hear the sea and nothing else.")),
    ], walk_to=(*BESIDE_WINDOW, 'up'), look_range=40),
    obj('stove', 'Stove', 'The cast-iron stove.', 48, 384, 190, 260, [
        I('look', SAY("The stove. Still hot, and it'll stay hot till morning. It's the one thing in here that has "
                      "never let me down.")),
        I('hand', SAY("Not yet. They're still steaming."), [F('matches_drying'), NF('matches_dry')]),
        I('hand', TAKE_MATCHES, [F('matches_dry'), NHAS('dry_matches'), NF('matches_taken')]),
        I('hand', SAY("Hot. I knew it was hot. I touched it anyway.")),
        U('wet_matches', [REM('wet_matches'), SHOW('matches_wet_prop'), SHOW('matches_spot'), SF('matches_drying'),
                          SAY("I stand the matchbox on the stove top. A quarter of a minute on that iron and they'll strike."),
                          DELAY(14, [SF('matches_dry'), HIDE('matches_wet_prop'), SHOW('matches_prop'), *SFX('hiss'),
                                     SAY("The matchbox on the stove has stopped steaming.")])]),
        U('kipper', SAY("It's warm. Any warmer and it's his breakfast too."), [F('kipper_warm')]),
        U('kipper', [SF('kipper_warm'), *SFX('hiss'),
                     SAY("I lay the kipper on the stove top till it spits. The smell fills the room, and from the wick "
                         "box comes a long, interested rumble."),
                     DELAY(1.2, [*SFX('cat_grumble')])]),
        *STOVE_OIL,
        U('lamp_wick', SAY("A wick on a hot stove is a short wick.")),
        U('dry_matches', SAY("They're dry. Back on the stove they'd only light themselves.")),
    ], walk_to=(*STOVE_FLANK, 'left')),
    obj('matches_spot', 'Matchbox', 'The matchbox drying on the stove.', 190, 440, 36, 34, [
        I('look', SAY("Still steaming. Wet matches only crumble when you strike them."), [NF('matches_dry')]),
        I('look', SAY("Dry. The box is warm, the heads are hard.")),
        I('hand', SAY("Not yet. They're still damp, and a damp match just smears."), [NF('matches_dry')]),
        I('hand', TAKE_MATCHES),
    ], visible=False, walk_to=(*STOVE_FLANK, 'left')),
    obj('dish', "Cat's Dish", "Commodore's tin dish.", 252, 588, 70, 40, [
        I('look', SAY("Commodore's dish. Licked clean, then licked again on principle."), [cat_on_box]),
        I('look', SAY("Commodore, eating my supper with his eyes shut.")),
        I('hand', SAY("Empty. He'll want something in it before he takes an interest."), [cat_on_box]),
        I('hand', SAY("Leave him be. A cat over his dinner bites.")),
        U('kipper', [*SFX('cat_grumble'),
                     SAY("I hold it over his dish and wait. He opens one eye, smells cold herring, and shuts it "
                         "again. On the Mary Pell the cook warmed his.")], [NF('kipper_warm')]),
        U('kipper', [REM('kipper'), SF('cat_fed'), SCORE('cat', 2),
                     KNEEL('kneel_dish', 1.4, [SHOW('kipper_in_dish'), STEP_ASIDE])]),
    ], walk_to=(*DISH_SPOT, 'left')),
    obj('table', 'Table', 'The keeper’s table.', 360, 445, 255, 180, [
        I('look', SAY("My table. Lamp, letter, ink, the wick scissors, supper. And under it, where it rolled, the "
                      "oil can.")),
        I('hand', ASIDE("Oak, from a wreck that came ashore in '74. It's held my elbows longer than she held a crew.",
                        'b_table')),
        I('move', SAY("It's stood in that spot since '74. So has the dent.")),
    ], walk_to=(486, 682, 'up')),
    obj('reading_lamp', 'Reading Lamp', 'The little reading lamp.', 408, 356, 46, 100, [
        I('look', SAY("My reading lamp. Same kerosene as the big light, a thousandth of the flame. The lamp up top "
                      "drinks a gallon a night.")),
        I('hand', SAY("It's the only light down here. It stays where it is.")),
        U('dry_matches', SAY("It's lit already. The one up top isn't.")),
        *LAMP_OIL,
    ], walk_to=(430, 682, 'up')),
    obj('ledger', 'Letter', 'An unfinished letter to the Lighthouse Board.', 450, 436, 78, 32, [
        I('look', SAY("My letter to the Board. A new paragraph about Haskell is writing itself, and it's the best "
                      "thing I've written since March."), [F('key_found')]),
        I('look', ASIDE("My letter to the Board. 'Sirs. The roof leaks onto my coat. The oil is padlocked. Your "
                        "Inspector Haskell...' That's where I fell asleep. The ink dried on 'Haskell'.", 'b_letter')),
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
                       "Regulation 14, Instructions to Light-Keepers. No naked flame within six feet of the oil butt, per "
                       "Regulation 15. Keepers will not drink the lamp oil. E. Haskell, Inspector.'"),
                   SF('read_notice'), SCORE('notice', 2)]),
        I('hand', SAY("He nailed it up himself. It's the only nail in this house he's ever driven.")),
    ], walk_to=(574, 682, 'up')),
    obj('shelf', 'Shelf', 'The bookshelf.', 498, 168, 88, 104, [
        I('look', ASIDE("Tide tables, a Bible, the Coast Pilot, a book about whales I've read eleven times, and "
                        "the Board's green Instructions, never opened.", 'b_whales')),
        I('hand', SAY("Nothing up there is going to fill a lamp.")),
    ], walk_to=(540, 682, 'up')),
    obj('book', 'Green Book', 'Instructions to Light-Keepers.', 586, 172, 50, 96, [
        I('look', SAY("Instructions to Light-Keepers, the Board's own book, green as a seasick passenger."),
          [NF('read_notice')]),
        I('look', SAY("Instructions to Light-Keepers. Regulation 14 says where the oil key is kept, and the Board "
                      "never cut the pages, so nobody's read it. One fold near the front has been pasted shut.")),
        I('hand', SAY("I take it down and thumb it. The Board sent it uncut, the leaves still folded shut. Nobody's "
                      "read it, me included. But near the front one fold has been slit and pasted shut again, over "
                      "something flat and hard.")),
        U('wick_scissors', [ADD('oil_key'), SF('key_found'), SCORE('key', 4),
                            SAY(KEY_FOUND, 'key_found')], [NF('key_found')]),
        U('wick_scissors', SAY("I've had what I wanted from page fourteen. Haskell slit the fold, slid his key in and pasted it shut "
                                  "again. Fifteen is about fire; that one's on the butt.")),
    ], walk_to=(606, 682, 'up')),
    obj('oil_can_spot', 'Oil Can', 'The empty oil can.', 420, 624, 42, 52, [
        I('look', SAY("The lamp's oil can, under the table where it rolled. Empty, and the oil is behind Haskell's "
                      "padlock.")),
        I('hand', [ADD('oil_can'), HIDE('oil_can_spot'), SAY("The oil can. It rattles: one dead moth, no oil.")]),
    ], sprite=S('prop_oil_can'), walk_to=(450, 682, 'left')),
    obj('wick_box', 'Wick Box', 'The box of spare wicks.', 604, 524, 82, 94, [
        I('look', SAY("The wick box. New wicks in there, a hundred of them. And on top, Commodore."), [cat_on_box]),
        I('look', SAY("The wick box, free of cats for the first time since September.")),
        I('hand', SAY("Not while he's on it. He'd take my thumb for the trouble."), [cat_on_box]),
        I('move', SAY("Not with a whole tom on the lid."), [cat_on_box]),
        I('hand', [KNEEL('kneel_box', 1.4, [ADD('lamp_wick'), SCORE('wick', 2),
                                             SAY("A new wick, still warm from the cat. Fair trade for a kipper.")])],
          [NHAS('lamp_wick')]),
        I('hand', SAY("One wick will do. The Board counts them.")),
    ], walk_to=(*BOX_SPOT, 'right')),
    obj('cat', 'Commodore', 'Commodore, the cat.', 641, 530, 75, 56, [
        I('look', SAY("Commodore. Ship's cat off the Mary Pell, retired here with me. Eighteen pounds, asleep on "
                      "the wick box, and he knows exactly which box it is. The cook on the Mary Pell warmed his kippers for "
                      "him; I serve mine cold, and he's never forgiven me.")),
        I('talk', [*SFX('cat_grumble'), *ASIDE("'Commodore. Shift.' One ear moves. The rest of him declines.", 'b_cat')]),
        I('hand', [*SFX('cat_grumble'),
                   SAY("He growls before my hand gets there. I need both thumbs to light a lamp.")]),
        I('move', [*SFX('cat_grumble'), SAY("I put a hand under him to shift him. He becomes heavier. He can do that.")]),
        U('kipper', SAY("He won't take it from a hand. Ship's cat: he eats from his dish, or he doesn't eat.")),
        U('wick_scissors', SAY("I'm desperate, not foolish.")),
    ], sprite=S('cat_loaf'), walk_to=(*BOX_SPOT, 'right'), name_in_line='Commodore'),
    obj('barrel', 'Oil Butt', 'The oil butt.', 676, 444, 156, 184, [
        I('look', SAY("The oil butt. Forty gallons of kerosene, and Regulation Fifteen stenciled on the staves: no "
                      "naked flame within six feet. For once Haskell and I agree.")),
        I('hand', SAY("Full, by the sound of it. Getting it out is Haskell's department.")),
        I('move', SAY("Forty gallons of kerosene doesn't shift for anyone, me included.")),
        U('dry_matches', FIRE_WARNING, [NF('fire_warned')]),
        U('dry_matches', FIRE_DEATH),
        U('wet_matches', SAY("Wet matches next to forty gallons of kerosene. Two good reasons not to.")),
    ], walk_to=(*TAP_SPOT, 'left')),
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
        U('dry_matches', FIRE_WARNING, [NF('fire_warned')]),
        U('dry_matches', FIRE_DEATH),
    ], state='locked', walk_to=(*TAP_SPOT, 'left')),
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
    # one cat: on the floor he is lit like the loaf on the box (the room's sprite_filter) and cut to his size
    prop('cat_eating', 'Commodore eating', 352, 612, S('cat_eat', pass_through=True), visible=False),
    prop('cat_leap', 'Commodore jumping down', 641, 530, S('cat_leap', pass_through=True), visible=False),
    kneel('kneel_dish', DISH_SPOT, 'low', 'l'), kneel('kneel_tap', TAP_SPOT, 'high', 'l'),
    kneel('kneel_box', BOX_SPOT, 'high', 'r'),
    obj('coat_hook', 'Coat Hook', 'An iron nail in the wall: my coat hook.', 186, 248, 46, 26, [
        I('look', SAY("My coat hook, right under the leak. The coat's on my back tonight, still wet through. That's "
                      "where the matches got their soaking.")),
        I('hand', SAY("Nothing on it. Everything that hangs there ends up wet.")),
    ], walk_to=(220, 690, 'up'), look_range=150),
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
        'cat': "He doesn't dry things. He doesn't do things.",
        'stair': "Wet at the bottom, wet at the top. The stairs don't dry anything.",
        'ledger': "I'll put them in the letter. 'Item: one box of matches, drowned by your roof.'",
        'oil_tap': "Wet matches next to forty gallons of kerosene. Two good reasons not to.",
        'wick_box': "The wicks are dry. I'd like them to stay that way.",
        'coat_hook': "Back under the leak? That's how they got this way.",
    },
    'dry_matches': {
        'window': "Signal her with a match? She'd need a spyglass and a miracle.",
        'cat': "Singe the cat? He'd never let me forget it, and he has a long memory.",
        'wick_box': "The wicks are for up top. Lit down here they're just a fire.",
        'ledger': "Burn the letter? Tempting. Then the Board would never know what I think of Haskell.",
        'notice': ["Burning Haskell's notice would be the happiest minute of my year. Later.", ('b_notice', 1)],
        'book': "Burn the Board's own book? Page fifteen would have something to say about that.",
        'table': "Not near my letter. Not yet, anyway.",
        'dish': "Cooking for the cat now? He'd only want it served cold.",
    },
    'wick_scissors': {
        'notice': "Cut his notice down? It would only come back, in triplicate.",
        'ledger': "The letter's fine. It's Haskell that wants trimming.",
        'reading_lamp': "Its wick's trimmed. I trimmed it at supper, before I nodded off.",
        'window': "Cut the storm out of the window? I wish.",
        'plate': "I'll not fillet a kipper with wick scissors.",
        'wick_box': "The new ones come trimmed from the works. The Board saw to that much.",
        'stove': "Scissors on a hot stove. I'll want to hold them again.",
        'oil_tap': "Scissors against Haskell's padlock. The padlock wins.",
    },
    'oil_key': {
        'barrel': "The padlock's on the tap, down at the front.",
        'wick_box': "The wick box has no lock. Commodore is the lock.",
        'notice': "I'd like to show it to him. He's in Portland, asleep, with a fire going.",
        'book': "It's been in there long enough.",
        'stair': "The tower's never had a lock. Nobody's ever wanted in.",
        'cat': "Commodore has never once been unlocked.",
        'stove': "Melt the key? Then the oil stays shut for good.",
    },
    'oil_can': {
        'barrel': "It fills at the tap, not through the bung.",
        'reading_lamp': "An empty can and a full little lamp. I won't rob it; it's all the light I've got.",
        'stair': "An empty can up those stairs is just exercise.",
        'stove': "Warming an empty can only gets me a warm empty can.",
        'window': "Catch rainwater for the lamp? Even the Board knows water won't burn.",
    },
    'oil_can_full': {
        'window': "Pour it out the window and the sea gets a lamp's worth of nothing.",
        'dish': "Commodore drinks rainwater and grudges. Not kerosene.",
        'barrel': "It's full. The butt can keep the rest.",
        'stair': "Up there is where it goes. With a wick and a match.",
        'cat': "He's had my supper. He's not having the lamp oil.",
        'table': "Set it down and I'll forget it's there. It comes with me.",
    },
    'kipper': {
        'plate': "It was there before. He's not fooled by that twice.",
        'book': "The pages would smell of herring till Easter.",
        'oil_tap': "Kipper in kerosene. Commodore would never forgive me.",
        'barrel': "Kipper in kerosene. Commodore would never forgive me.",
        'table': "Back on the table, it stays my supper, and he stays on the box.",
        'wick_box': "Bait the box? He's already on it, and he's not getting up for a smell.",
        'window': "Wave a herring at a schooner? They have their own.",
        'stair': "He'd follow it up. I'd rather he followed it to his dish.",
    },
    'lamp_wick': {
        'reading_lamp': "This one's for the big light. Mine's fine.",
        'cat': "He's done his part. He kept it warm.",
        'stair': "Up there is where it goes, with oil and a match.",
        'window': "The wick's for the light up top, not for waving at her.",
        'wick_box': "One's enough. Back in the box it lights nothing.",
        'barrel': "Soak it now and I'll leave a trail of kerosene the whole way up.",
        'dish': "Commodore would only try to eat that too.",
        'oil_tap': "Soak it now and I'll drip kerosene up every step. It goes in dry.",
    },
}
_by_id = {o['id']: o for o in objects}
for item_id, lines in TRIES.items():
    for oid, text in lines.items():
        o = _by_id[oid]
        if any(i['verb'] == 'use_item' and i.get('item') == item_id for i in o['interactions']):
            sys.exit(f'TRIES: {item_id} on {oid} is answered above already')
        bonus = None
        if isinstance(text, list):
            text, bonus = text
        o['interactions'].append(U(item_id, ASIDE(text, bonus[0]) if bonus else [SAY(text)]))

# the things that move (build_idle_life.py): the stove's fire, the reading lamp, the schooner's lantern. The first two
# are crops of the painting itself, drawn as painted (filter none) and cut square on purpose (edge_ok).
IDLE_FILE = os.path.join(HERE, 'idle_life.json')
IDLE_LIFE = json.load(open(IDLE_FILE, encoding='utf-8'))
objects += [prop(k, v['name'], *v['position'], {**v['sprite'], 'filter': 'none', 'edge_ok': ['left', 'right', 'top', 'bottom']}) for k, v in IDLE_LIFE.items()]
# the schooner nearer at each of her three remarks (one lantern sprite a stage, shown by the event's flag), and the
# beam on the window glass once the lamp is lit. When the lamp lights, the stage showing runs off (RUN_OFF).
STAGE_WHEN = {'schooner_light': [NF('schooner_1')], 'schooner_light_1': [F('schooner_1'), NF('schooner_2')],
              'schooner_light_2': [F('schooner_2'), NF('schooner_3'), NF('lamp_lit')],
              'schooner_light_3': [F('schooner_3'), NF('lamp_lit')],
              'beam': [F('lamp_lit')],
              # the spiral's near rail, drawn in front of him while he climbs (build_idle_life.py rail())
              'stair_rail': [F('climbing')]}
for o in objects:
    if o['id'] in STAGE_WHEN:
        o['visible_when'] = STAGE_WHEN[o['id']]
    if o['id'].startswith('ship_away_'):          # the ship going about: shown by RUN_OFF when the lamp lights
        o['initially_visible'] = False
        o['sprite']['loop'] = False
    if o['id'] == 'stair_rail':
        o['layer'] = 'front'

# Lights that breathe (fractions of the picture): the stove's grate, the reading lamp, the window's storm light.
# Once the lamp is lit, its beam sweeps past the window every few seconds.
LIGHTS = [light(0.197, 0.77, 0.16, [255, 140, 60], 0.9, 0.25, 0.22, 0),
          light(0.444, 0.56, 0.20, [255, 200, 120], 1.3, 0.12, 0.2, 0.7),
          light(0.35, 0.40, 0.14, [120, 160, 230], 0.3, 0.2, 0.12, 1.4)]
# the room is lit by a stove and one small lamp on a night of rain: the sprites are drawn darker and a little cooler
SPRITE_FILTER = 'brightness(0.72) saturate(0.9)'
# (a low glow on the sea band only, under the beam's sweep: the wedge itself is the sprite, not a haze on the glass)
BEAM = LIGHTS + [light(0.35, 0.52, 0.09, [255, 236, 180], 1.0, 0.5, 0.16, 0)]

# Items, each with its icon (items/<id>.png, build_sprites.py). pocket(id, name, desc, built-in icon, look line).
items = [
    pocket('wet_matches', 'Wet Matches', 'A box of matches, soaked.', 'note',
           SAY("Lucifers, soaked through. The roof leaks onto my coat hook. I wrote to the Board about that in March.")),
    pocket('dry_matches', 'Dry Matches', 'A box of dry matches.', 'note',
           SAY("Dry, and warm from the stove. Not near the oil, mind.")),
    pocket('wick_scissors', 'Wick Scissors', 'Scissors for trimming a lamp wick.', 'tool',
           SAY("They've trimmed every wick on this rock. Tonight they cut paper.")),
    pocket('oil_key', 'Brass Key', 'The key to the oil butt.', 'key',
           SAY("A small brass key, stamped H.L.B. To tell the Board where I found it, I'd have to tell them I "
               "never cut their book.")),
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

# What a player tries with two items in hand: answers only (nothing made, nothing used up)
COMBOS = [combo(a, b, a, text, consumes=False) for a, b, text in [
    ('dry_matches', 'lamp_wick', "Light a wick in my fist? The lamp's at the top of the tower."),
    ('oil_can_full', 'lamp_wick', "Soak it now and I'll drip kerosene up every step. It goes in dry."),
    ('wick_scissors', 'lamp_wick', "It's new. It wants trimming after it's burned, not before."),
    ('dry_matches', 'oil_can_full', "A match and a can of kerosene in the same two hands. That's how keepers end up "
                                    "a line in the Board's report."),
    ('wet_matches', 'oil_can', "Empty can, wet matches. A full set of nothing."),
    ('kipper', 'lamp_wick', "Commodore would eat the wick for the smell alone."),
]]

# ── the opening: dropped into the room (setting.wake), then Amos speaking, each line after the last one's voice ─────
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=2.4),
    *[BEAT(SAY(t, c, lock=True), after_voice=True, wait=0.35) for c, t in OPENING[1:]],
    BEAT(SAY("The matches first. Soaked through, the lot of them."),
         after_voice=True, wait=0.5))

# The schooner keeps coming while he works: three remarks a few minutes apart, until he climbs. Each sets its flag,
# which shows her nearer in the window (STAGE_WHEN). The third names what he still lacks. They are timed lines, so
# they wait for any line being said; they never fire once he is on the stairs.
def SCHOONER(id, at, effects):
    return {'id': id, 'trigger': ALL(AFTER(at), NF('climbing')), 'one_shot': True, 'effects': [SF(id), *effects]}
CLOSE = "Close enough to hail is close enough to hit."
events = [
    SCHOONER('schooner_1', 80, [SAY("The schooner's lantern is nearer. She hasn't turned.")]),
    SCHOONER('schooner_2', 190, [SAY("Closer. I can see her hull now, and her lantern swinging as she rolls.")]),
    SCHOONER('schooner_3', 320, [IF([NHAS('lamp_wick')], [SAY(f"{CLOSE} And the lamp up top still has no wick. Move, Amos.")],
                                 [IF([NHAS('oil_can_full')], [SAY("I can see her sails now. The can's still empty, and she's still coming.")],
                                     [IF([NHAS('dry_matches')], [SAY("Near enough to hit the ledge before I've a dry match to strike.")],
                                         [SAY("She's right on the ledge's edge. Wick, oil, match: up the stairs, Amos.")])])])]),
]

# ── the opening cinematic (setting.intro_scenes, about 10 s): what happened, before he wakes ──────────────────────────
# Scene 1 is the win card's own picture turned back an hour (build_intro.py: the beam taken out of the sky, the lantern
# dark, sea fog over the horizon, the schooner cut out): the tower stands dark while the schooner, a silhouette with her
# stern lantern lit, comes on toward the ledge out of the fog, sounding her horn. Thunder, a flash, and a cut to the
# room as play begins: his idle figure and every sprite the room shows at the start, so nothing pops at the cut.
# The landing's figures are the room's own objects (_landing), so the cut into play changes nothing on screen.
INTRO_ART = json.load(open(os.path.join(SCN, 'sprites/intro.json'), encoding='utf-8')) if have('sprites/intro.json') else {}
def _isheet(name, **kw):
    a = INTRO_ART[name]
    return {'file': a['file'], 'frame_width': a['frame_width'], 'frame_height': a['frame_height'],
            'columns': a['columns'], 'scale': 3.0, **kw}
def _shown_at_start(o):
    """A sprite the room shows as play begins: visible, and its visible_when true with every flag unset."""
    if 'sprite' not in o or o.get('initially_visible') is False:
        return False
    return all(c['type'] == 'flag_not' for c in o.get('visible_when', []))

def _landing(sp, at, frames=None):
    """An intro sprite that draws exactly as the room draws `sp`: its sheet, size and frames, with the room's
    sprite filter unless the sprite has its own (the intro draws pixel art nearest-neighbour, like the rooms)."""
    filt = SPRITE_FILTER if sp.get('filter') is None else sp['filter']
    seq = frames or sp.get('sequence')
    return {'file': sp['file'], 'frame_width': sp['frame_width'], 'frame_height': sp['frame_height'],
            'columns': sp.get('columns', 1), **({'rows': sp['rows']} if sp.get('rows', 1) > 1 else {}),
            'frame_rate': 0 if frames else sp.get('frame_rate', 0), **({'frames': seq} if seq else {}),
            'scale': sp.get('scale', 3.0), 'at': at, **({'filter': filt} if filt and filt != 'none' else {})}

def intro_scenes():
    if not INTRO_ART or not have('backgrounds/intro_sea.webp'):
        return []
    sea = {'background': 'backgrounds/intro_sea.webp',
           'loop': 'audio/ambient_room.mp3',
           'fade_in': 1.4,
           'sprites': [_isheet('schooner', frame_rate=1.5, at=[1010, 512],
                               move={'to': [690, 512], 'seconds': 9.0}, bob={'amount': 3, 'period': 2.6})],
           'sounds': [{'file': 'audio/intro_foghorn.mp3', 'delay': 1.3, 'volume': 0.8},
                      {'file': 'audio/intro_thunder.mp3', 'delay': 7.7}],
           'effects': [{'type': 'particles', 'motion': 'fall', 'area': [0, 0, 960, 720], 'count': 70, 'size': 3,
                        'color': [170, 196, 214], 'alpha': 0.4, 'speed': 520},
                       {'type': 'shake', 'amount': 4, 'delay': 7.7, 'until': 8.1}],
           'lines': [{'text': 'The coast of Maine, November 1891.', 'pause': 0.6},
                     {'text': 'Halfmoon Ledge Light, dark for the first time in nineteen years.', 'pause': 0.3}],
           'hold': 8.0, 'tail': 0.1, 'transition': 'flash'}
    figures = sorted((o for o in objects if _shown_at_start(o)), key=lambda o: o['position']['y'])
    room = {'background': PAINTING,
            'loop': 'audio/ambient_room.mp3',
            'fade_in': 0.5,
            'sprites': [*(_landing(o['sprite'], [o['position']['x'], o['position']['y']]) for o in figures),
                        _landing({**IDLE, 'filter': None}, list(BESIDE_WINDOW), frames=[0])],
            'hold': 1.6, 'tail': 0, 'transition': 'cut'}
    return [sea, room]
INTRO = intro_scenes()

def payoff_cutscene():
    """setting.cutscenes.lamp_lit: the opening's shot answered. The lamp lit and its beam on the water
    (backgrounds/intro_sea_lit.webp), the schooner full size in it, gold in the light, going about and running off to
    the right until she is gone into the rain (so the win card's closer picture is a new beat), her bell; the finale under it."""
    if 'schooner_lit' not in INTRO_ART or not have('backgrounds/intro_sea_lit.webp'):
        return {}
    a = INTRO_ART['schooner_lit']
    ship = {'file': a['file'], 'frame_width': a['frame_width'], 'frame_height': a['frame_height'], 'columns': 1,
            'frame_rate': 0, 'scale': 3.0, 'at': a['at'], 'bob': {'amount': 3, 'period': 2.4},
            'move': {'to': [a['at'][0] + 420, a['at'][1] + 10], 'seconds': 7.0, 'delay': 0.6}, 'until': 6.4, 'fade': 1.2}
    return {'lamp_lit': [{'background': 'backgrounds/intro_sea_lit.webp', 'loop': 'audio/ambient_room.mp3',
                          'fade_in': 0.6, 'sprites': [ship],
                          **({'music': 'audio/music_finale.mp3', 'music_loop': False, 'music_volume': 0.35}
                             if have('audio/music_finale.mp3') else {}),
                          **({'sounds': [{'file': 'audio/ship_bell.mp3', 'delay': 1.2}]} if have('audio/ship_bell.mp3') else {}),
                          'effects': [{'type': 'particles', 'motion': 'fall', 'area': [0, 0, 960, 720], 'count': 50,
                                       'size': 3, 'color': [170, 196, 214], 'alpha': 0.3, 'speed': 520}],
                          'hold': 7.0, 'tail': 0, 'transition': 'fade'}]}
CUTSCENES = payoff_cutscene()

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death') if have(f'audio/{k}.mp3')}

# Hints: the LAST matching one is shown, so the order is least to most urgent. Each nudges first, then answers.
hints = [
    H("I need a new wick, a full can of oil and a dry match, then the stairs.",
      nudge="The light up top wants three things before it'll burn."),
    H("Commodore eats from his dish, not from a hand. Put my kipper in his dish by the stove.",
      [cat_on_box], nudge="Commodore doesn't move for words. He moves for supper."),
    H("He turns his nose up at cold herring. Warm the kipper on the stove first, then put it in his dish.",
      [cat_on_box, HAS('kipper'), NF('kipper_warm')], nudge="On the Mary Pell the cook warmed his kippers."),
    H("He's off the box. Take a wick.", [F('cat_fed'), NHAS('lamp_wick')],
      nudge="The wick box is free."),
    H("Haskell's notice, under the shelf, says where he keeps the oil key.", [tap_locked, NF('read_notice')],
      nudge="The oil butt is padlocked. Haskell left word about it somewhere on the wall."),
    H("The tall green book at the end of the shelf is the Instructions. One fold is pasted shut: the wick scissors "
      "on the table will open page fourteen.", [tap_locked, F('read_notice'), NHAS('oil_key')],
      nudge="Haskell's book has never been opened. Something on my table cuts."),
    H("Use the brass key on the padlock on the oil butt's tap.", [HAS('oil_key')],
      nudge="A brass key, and a padlock on the tap."),
    H("The empty oil can is under the table. Fill it at the tap.", [tap_open, NHAS('oil_can_full')],
      nudge="The tap's open. Now I need something to fill."),
    H("The matches on the stove are dry. Take them.", [F('matches_dry'), NHAS('dry_matches')],
      nudge="The matchbox on the stove has stopped steaming."),
    H("Set the wet matches on the hot stove to dry.", [HAS('wet_matches')],
      nudge="Wet matches want heat, and I know what's hot in here."),
    H("Up the stairs, and light it.", ALL_THREE, nudge="Wick, oil, match. That's everything."),
]

scenario = {
    'schema_version': '1.0',
    'metadata': {
        "id": "halfmoon-ledge",
        "title": "The Light at Halfmoon Ledge",
        "description": ("Maine, November 1891. Keeper Amos Pell nods off over a complaint to the Lighthouse Board and "
                        "wakes to find the light out and a schooner steering for the ledge. He needs a new wick, a "
                        "full can of oil and a dry match, and the Board's inspector has padlocked the oil. Forty gallons of "
                        "kerosene, a hot stove and a November gale: a careless keeper won't see morning."),
        "tagline": "The light is out, a schooner is coming, and the oil is padlocked.",
        "difficulty": "medium",
        "estimated_minutes": 10,
        "difficulty_rating": 4,
        "play_time": "8-12 min",
        "tags": ["theme: lighthouse", "theme: 1890s Maine", "style: pixel art", "feature: one room",
                 "feature: voiced moments", "feature: fair deaths"],
        "version": "1.0",
        "lint": {"locale": "en-US", "voice_pending": {"hero": "only the payoffs are voiced (the opening, the key, the cat, the win); the rest are subtitles by choice: the runbook's optional voice step", "catch-alls": "the catch-alls are subtitles"}},
        "generated_by": "scripts/build_scenario.py",
        "audience": "all",
        "made_by": "an AI agent",
        "highlight": "Made entirely by AI",
        "made_note": ("Everything in this game was made by an AI agent. It wrote the story, the puzzles and the code, "
                      "made every picture through the Gemini API, gave Amos his voice through ElevenLabs, and made the "
                      "music and sounds in code. No art, writing or voice in it was made by a person. The first "
                      "picture was made at 15:45 and the playable game was committed at 16:31 on December 16, 2026: "
                      "about 45 minutes, plus the review rounds since."),
        "made_prompt": ("A super, super small single-room adventure: an old lighthouse keeper on a stormy night on "
                        "the 1890s Maine coast, in 1990 pixel art."),
        "rooms": 1,
        "credits": ("Made by an AI agent: story, puzzles, code and the prompts for every picture. Pictures by Google "
                    "Gemini through the agent (13 calls, about $0.84); the voice of Amos by ElevenLabs through the agent (seven "
                    "payoff lines; the other lines are subtitles); music and sound "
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
            "look": ["Granite and damp. The Board's finest.", "Nothing there I haven't looked at a thousand times."],
            "hand": ["That can stay where it is.", "Not tonight. I've a lamp to light."],
            "talk": ["I've talked to worse on this rock, but not tonight."],
            "move": ["That stays where it is. I'm the one who has to move tonight."],
            "use_item": ["The {item} won't help there.", "That's no place for the {item}."],
            "combine": ["Those two have nothing to say to each other."],
            "empty": {"look": ["Granite. The Board's finest."], "hand": ["Nothing there but wall."]},
            "self": {"look": ["Amos Pell, keeper. Sixty-three, and every year of it in my knees. My brother sailed "
                              "the Mary Pell; when she was sold, her cat came ashore with me."]},
        },
        'max_score': 20,
        'max_bonus': 5,
        'bonus_format': "Keeper's asides heard: {bonus} of {max_bonus}",
        'bonus_none': "Amos had {max_bonus} more things to say about this room, if you'd asked.",
        'verb_nudge': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0.4, 'fade_seconds': 2.0},
        **({'intro_scenes': INTRO, 'intro_title': False} if INTRO else {}),
        **({'cutscenes': CUTSCENES} if CUTSCENES else {}),
        'item_tip': 'My pockets are on the right: click an item, then the thing to use it on.',
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
        **({'music': 'audio/music_room.mp3', 'music_volume': 0.25} if have('audio/music_room.mp3') else {}),
        # the tune stops as he starts up the stairs (the climb is the storm and his boots alone); when the lamp catches,
        # the finale swells in and carries into the card (make_audio.py: the shanty's tune in D major)
        'music_variants': [*([{'when': [F('lamp_lit')], 'music': 'audio/music_finale.mp3'}] if have('audio/music_finale.mp3') else []),
                           {'when': [F('climbing')], 'music': None}],
    },
    'views': [{
        'id': 'room', 'name': "The Keeper's Room", 'background_key': 'room', 'background_file': PAINTING,
        'objects': [o['id'] for o in objects],
        'character': {'x': BESIDE_WINDOW[0], 'y': BESIDE_WINDOW[1], 'facing': 'down', 'sprite_set': 'idle'},   # clear of the window and the table
        # the ceiling round the stair's hatch, in front of him while he climbs, so he goes up through it
        'foreground': [{'polygon': [[730, 0], [960, 0], [960, 44], [880, 50], [790, 48], [730, 36]],
                        'when': [F('climbing')]}],
        'walk_area': walk_area,
        'ambient_lighting': {'flicker': False, 'lights': LIGHTS},
        'sprite_filter': SPRITE_FILTER,
        'lighting_variants': [{'when': [F('lamp_lit')], 'lighting': {'flicker': False, 'lights': BEAM}}],
        'particles': [
            # the storm: lightning now and then, a short glow big enough to fill the window's glass (the room bed has
            # no thunder: a flash can't be timed to a sound in a loop, and lightning alone is better than thunder alone)
            {'kind': 'flash', 'region': {'x': 318, 'y': 230, 'width': 34, 'height': 90}, 'first': 6,
             'every': [10, 18], 'size': [62, 72], 'opacity': 0.2, 'period': [0.25, 0.4]},
            # rain on the glass
            {'kind': 'drift', 'region': {'x': 288, 'y': 186, 'width': 98, 'height': 220}, 'count': 6, 'angle': 100,
             'spread': 4, 'speed': 170, 'sway': 0, 'period': [1.0, 1.6], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
            # steam off the wet matchbox drying on the stove
            {'kind': 'drift', 'region': {'x': 192, 'y': 400, 'width': 30, 'height': 66}, 'count': 6, 'angle': -90,
             'spread': 12, 'speed': 12, 'sway': 3, 'period': [2.0, 3.2], 'size': 2, 'opacity': 0.55,
             'color': [220, 220, 230], 'when': [F('matches_drying'), NF('matches_dry')]},
        ],
        'hints': hints,
    }],
    'items': items,
    'combinations': COMBOS,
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
