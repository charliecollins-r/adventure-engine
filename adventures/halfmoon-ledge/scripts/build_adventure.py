#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: adventure.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py adventure check      (from adventures/halfmoon-ledge/)

November 1891, Halfmoon Ledge Light, Maine. Keeper Amos Pell dozed off over a complaint to the Lighthouse Board and
the lamp at the top of the tower has gone out. A schooner is steering for it. Two rooms, joined by the spiral stair:

  the keeper's room (room)   the stove, the table, the cat on the wick box, the padlocked oil butt, the Board's notice
                             and its green book of Instructions
  the lamp room (lamp_room)  the lamp in its lens, burned to a black stub with a dry font; the log on its shelf, which
                             says the routine (trim, wick, fill, light); the wick scissors left beside it at noon; the
                             gallery door onto the gale

Going up the stair (played on screen both ways) shows what the light needs, from the lamp itself and the log, not from
his voice. The puzzles:

  the scissors  up on the lamp room's shelf: they trim the burnt stub, and they slit the green book's pasted fold
  the notice    Haskell's notice: the oil key is kept "per Regulation 14, Instructions to Light-Keepers"
  the book      the green Instructions on the shelf downstairs; page fourteen, slit with the scissors, gives the key
  the oil       the key opens the padlock on the oil butt's tap; the empty can under the table fills there
  the wick      Commodore, the ship's cat, sleeps on the wick box and takes no food from a hand, and no cold herring:
                the kipper is warmed on the stove and goes in his dish, and he jumps down
  the matches   Amos's matches are soaked (the roof leaks on his coat); they dry on the hot stove

Then, at the lamp upstairs: trim the stub, fit the new wick, fill the font, strike the match. The lamp catches, the lens
turns gold, the beam goes out over the sea and the schooner in the window goes about; the opening's sea shot answers
it, then the card. The schooner shows nearer in both rooms' windows at each of its three remarks. Five fair deaths, each
warned first (the match by the oil, kerosene on the hot stove, filling the lit reading lamp, the window in a gale, the
gallery in a gale); Undo brings each back.

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/prop()/pocket() build objects and items, write_json() writes the canonical format. Every picture
comes from the art scripts (make.py art): build_room.py, build_sprites.py, build_idle_life.py, build_intro.py,
build_floors.py.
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
import json, math, re
from advkit.adventure import *
from advkit.adventure import after_line
from advkit import voice as voicekit, floors, walk
from lines import OPENING, KEY_FOUND, CAT_JUMPS, WIN_LINE, STANDIN_DIR

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')

# Recorded lines are attached by exact text (audio/voice/voices.json, written by `make.py audio` from
# scripts/voice_takes.json): a reworded line goes silent until it is re-recorded.
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}

def have(rel):
    return os.path.exists(os.path.join(SCN, rel))
# the recorded score: loops cut by make_audio.py from the takes in audio/music/source/ (where each plays: setting.music)
MUSIC = {'theme': 'audio/music/keeper_song.mp3', 'gale': 'audio/music/gale.mp3', 'lit': 'audio/music/lamp_lit.mp3'}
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

ITEM_TIP = "Whatever I carry goes in my pockets: click an item, then the thing to use it on."
# Four secrets (first-room panel round 3, the Designer; ADVENTURE_SCHEMA → Secrets): up the tower before Commodore has
# his supper, Haskell's key found before his notice is read, the lamp lit before the lens can turn, and every one of
# the five warnings heard and lived through. None is on route.json's way (it feeds the cat, reads the notice and winds
# the clock first, and hears no warning).
SECRETS = [
    {'id': 'steps_before_supper', 'title': 'Ninety-one steps before supper',
     'when': [{'type': 'flag_is', 'flag': 'been_up'}, {'type': 'flag_not', 'flag': 'cat_fed'}], 'points': 1},
    {'id': 'key_before_notice', 'title': "Haskell's key before his notice",
     'when': [{'type': 'flag_is', 'flag': 'key_found'}, {'type': 'flag_not', 'flag': 'read_notice'}], 'points': 1},
    {'id': 'fixed_light', 'title': 'A light that stood still',
     'when': [{'type': 'flag_is', 'flag': 'flame_lit'}, {'type': 'flag_not', 'flag': 'clock_wound'}], 'points': 1},
    {'id': 'close_shaves', 'title': 'Five close shaves',
     'when': [{'type': 'flag_is', 'flag': f} for f in ('fire_warned', 'stove_oil_warned', 'lamp_oil_warned',
                                                      'window_warned', 'rail_warned')], 'points': 1},
]

def VOICED_TIP(text):
    """setting.item_tip: {text, voice} once it has a take, else the plain line."""
    return {'text': text, 'voice': VOICES[text]} if text in VOICES else text

def voice_fallbacks(adventure):
    """Every catch-all line with a take becomes {text, voice} (setting, views, objects and items' own fallbacks);
    a line with {item}/{object} in it stays words only: its take couldn't say the filled-in name."""
    def pool(p):
        if isinstance(p, dict):
            for k, v in p.items():
                p[k] = pool(v)
            return p
        if isinstance(p, list):
            return [({'text': x, 'voice': VOICES[x]} if isinstance(x, str) and x in VOICES else x) for x in p]
        return p
    pool(adventure['setting'].get('fallbacks'))
    for node in adventure['views'] + adventure['objects']:
        pool(node.get('fallbacks'))
    for it in adventure['items']:
        for k in ('fallback', 'on_self'):
            if it.get(k):
                it[k] = pool(it[k])

# The keeper's asides (bonus points, setting.max_bonus): ten lines in all four rooms, two of them (the wet matches'
# Look, the whale book) on clicks a direct player makes, the rest off the path. The first one
# heard says so, once, after its own line, so a player learns there are more while he can still go looking (the card
# counts them).
CRATE_LOOK = ("Spare chimneys for the lamp, packed in straw. The Board sends a dozen a year and the gale breaks eleven. "
              "And a moth batting at them, brother to the one in the oil can, after a light that isn't lit.")
TUBE_EMPTY = "Nothing down there now but the weight, and it can stay down there and think about what it did."
NOT_TONIGHT, STAYS = "Not tonight. I've a lamp to light.", "That can stay where it is."   # recorded catch-alls
# An item clicked on Amos himself (first-room panel round 2, the Player and the Polish Lead: the wet matches clicked on
# his coat went to the table behind him, "Wet matches won't do a thing there", with "Table" named over him): his own
# lines, name-free so every item can say them (amos_382, amos_383). Each view opts in to the hero's own answers with
# `fallbacks.self` (VIEW_SELF): a click on his figure answers as him (his look, hand and talk from setting.fallbacks.self,
# these for an item), and the hover name over him says "Amos", never the thing behind (heroClick.ts `selfAnswers`). An
# item the thing behind him takes itself (the matches on the stove) still goes to the thing.
# First-room panel round 3 (the Critic): "The lamp's the one that wants it" was said for the brass key, which isn't
# for the lamp, so every item now has its own line on him (ON_SELF, the item's `on_self`, amos_384-396) and this pool
# keeps only the line that holds for anything (amos_382 retired; its raw take kept in source/werthers/).
SELF_ITEM = ["Me? I'm sixty-three. Nothing in my pockets is going to fix that."]
ON_SELF = {   # item: his own line when it is tried on him (items[].on_self), said once it has a take
    'wet_matches': "Dry them on me? I'm wetter than they are.",
    'dry_matches': "Not on me. A match is for the lamp, not the keeper.",
    'wick_scissors': "I trim wicks, not keepers. The beard can wait for spring.",
    'oil_key': "There's no lock on me. The padlock's on the tap.",
    'oil_can': "Empty, the pair of us. It's the lamp that wants filling.",
    'oil_can_full': "Kerosene's for the lamp. I'll stick to tea.",
    'kipper': "It's my supper, but it's Commodore who wants it.",
    'warm_kipper': "Warm as it is, it's not my supper now. It's his.",
    'lamp_wick': "The wick's for the burner up top, not my buttonhole.",
    'iron_hook': "I'm no coat. The hook wants a line, not a keeper.",
    'twine': "Tie myself up in it? The Board would only find me tidier.",
    'hook_line': "Fish for myself? This rock caught me nineteen years ago.",
    'winding_crank': "Wind me up? Haskell does that. It's the clockwork that's run down.",
}
VIEW_SELF = lambda: {'self': {'use_item': list(SELF_ITEM)}}
ASIDE_CUE = "That's one of my asides. This tower has ten, if you poke at the right things."
# Lines about things high in the keeper's room hold their talk box at the picture's foot (message position "bottom",
# first-room confirmation panel, Dec 27 2026, the Polish Lead: on a phone, 844x390, a three-line box lifted off his
# boots by subtitle_avoid covered the window and the schooner the line was about, the shelf and the notice): his boots
# under the box for one line, the thing he names in view
LOW = {'position': 'bottom'}
# ...except the window's Looks (first-room panel round 4, the Director): he reads them standing at the window spot in
# front of the table, so at 844x390 the low box slid beside him, five lines tall over Commodore and the oil butt. At the
# top it is a wide three-line band over the arch and the shelf; the glass's lower half, where her lantern rides lower
# with each stage, stays in view (tour stop phone-window-look)
TOP = {'position': 'top'}
NOTICE_A = SAY("'NOTICE. By order of the Lighthouse Board, the oil butt is locked. The key is kept per Regulation 14, "
               "Instructions to Light-Keepers.'", **LOW)
NOTICE_B = SAY("'No naked flame within six feet of the oil butt, per Regulation 15. Keepers will not drink the lamp "
               "oil. E. Haskell, Inspector.'", **LOW)

# Talk lines of their own (first-room panel round 2, the Player: the notice, the table and the plate drew from the
# name-free Talk pool); recorded in Amos's voice (voice_takes.json amos_talk_*)
NOTICE_TALK = "I've said worse to Haskell's face. Well. To his notice. It listens better than he does."
TABLE_TALK = "Nineteen years of suppers at this table, and it's never once asked how my day went."
PLATE_TALK = "I tell the kipper it's spoken for. Commodore heard every word."
# First-room confirmation panel (Dec 27 2026, the Critic and the Designer: a Talk on the dish, the reading lamp and the
# shelf all came back "Nineteen years alone out here..."): every thing in the keeper's room answers Talk in its own
# words, so the name-free pool is left for the rooms upstairs (voice_takes.json amos_357 on)
OWN_TALK = {
    'dish': "I don't talk to his dish. He does, at four in the morning, when it's empty.",
    'reading_lamp': "I tell the little lamp it has the easy job. It's never once argued.",
    'ledger': "I read it aloud to hear how it sounds. It sounds like a man the Board will ignore.",
    'shelf': "The whale book and I have had words. It always gets the last one.",
    'scissors': "I don't talk to sharp things. It only encourages them.",
    'wick_box': "A hundred wicks in there, and not one of them a talker.",
    'oil_tap': "Kerosene doesn't come for being asked. It comes for a key.",
    'coat_hook': "That hook's heard all I have to say about the leak. So has the Board. Neither one fixed it.",
    'matches_spot': "Talking to a matchbox. That's what this night has come to.",
}
CAT_LOOK_A = SAY("Commodore. Ship's cat off the Mary Pell, retired here with me. Eighteen pounds, asleep on the wick "
                 "box, and he knows exactly which box it is.")
CAT_LOOK_B = SAY("The cook on the Mary Pell warmed his kippers for him; I serve mine cold, and he's never forgiven me.")

def ASIDE(text, id, **kw):
    line = SAY(text, **kw)
    return [SCORE(id, 1, bonus=True),
            IF([NF('aside_heard')], [SF('aside_heard'), SEQ(BEAT(line), after_line(line, SAY(ASIDE_CUE), gap=0.3))],
               [line])]

R = SCN   # sheet() reads each sprite's sidecar beside its picture (the art scripts' own numbers)
# his mouth on the poses he speaks from (round 24, Ground Rule 27: only idle and in_gale had mouth art):
# build_pose_talk.py draws a talk_overlay for each of his pose sheets, the kneel and doze props included
POSE_TALK = json.load(open(os.path.join(HERE, 'pose_talk.json'), encoding='utf-8'))
def S(name, **kw):
    blk = sheet(f'sprites/{name}.png', root=R, **kw)
    if name in POSE_TALK:
        blk['talk_overlay'] = POSE_TALK[name]
    return blk

def U2(x, y):
    """A game pixel (480x270) in 960x720 units: 2 across, 8/3 down."""
    return (round(x * 2), round(y * 8 / 3))

# ── the rooms ────────────────────────────────────────────────────────────────────────────────────────────────────
# Four screens up the tower (Ground Rule 24): the keeper's room at the foot, the watch room halfway up, the lamp room
# at the top and the gallery outside it. backgrounds/*.webp: Gemini's paintings read on their own grid at 480x270
# (build_room.py). One game pixel is 2 units across and 8/3 down. The floors are traced from their masks
# (build_floors.py), rule 16.
PAINTING, MIDWAY = 'backgrounds/room.webp', 'backgrounds/watch_room.webp'
UPSTAIRS, OUTSIDE = 'backgrounds/lamp_room.webp', 'backgrounds/gallery.webp'
def _walk(view, inset):
    return floors.walk_area_from_mask(os.path.join(SCN, f'backgrounds/floor_masks/{view}.png'), inset=inset)
# each floor traced 14-16 units inside its mask (preview-hotspots --check wants 10), wider sideways for his stance
walk_down, walk_mid = _walk('room', (22, 16)), _walk('watch_room', (22, 14))
walk_up, walk_out = _walk('lamp_room', (24, 12)), _walk('gallery', (22, 14))
# iron underfoot up top (round 11): the gallery is an open iron grating, the lamp room an iron deck plate; each floor
# plays its own steps (walk_area.footsteps), the keeper's room and the watch room the boards (character.footsteps)
for _floor, _name in ((walk_out, 'iron_grating'), (walk_up, 'iron_plate')):
    _steps = [f'audio/steps/{_name}_step_{i}.mp3' for i in range(1, 7)]
    if all(have(f) for f in _steps):
        _floor['footsteps'] = {'sounds': _steps, 'volume': 0.35}

# Where the lightning (`flash` particles with `shape: "fill"`) lights each painting, traced off the pictures in
# 960x720 units: the arched glass of the keeper's room's and the watch room's windows (the two arches match), the
# gallery's sky to the horizon right of the lantern, and the lamp room's panes either side of the lens, the door out.
def _arch(cx, spring, rx, ry, bottom, n=12):
    return ([[cx - rx, bottom]] + [[round(cx - rx * math.cos(math.pi * i / n)), round(spring - ry * math.sin(math.pi * i / n))]
                                   for i in range(n + 1)] + [[cx + rx, bottom]])
WINDOW_GLASS = _arch(296, 222, 43, 55, 379)
GALLERY_SKY = [[330, 0], [960, 0], [960, 362], [404, 362], [404, 205], [350, 200], [348, 80]]
# The lamp room's glazing as its panes, each column of glass between the iron mullions from the roof's beam down to the
# rail, the lens and its lantern (with the open lantern door) and the door out cut away (polish round 9: one wash over
# the whole band laid the same grey veil over the lens, the brass lamp inside it and every mullion). One polygon, a
# comb: the panes hang from a spine along y 392 that has no width (the closing edge runs back over it), so the gaps
# between them (the mullions, the lens) are outside and the panes light together, one flash. Traced off the painting:
# mullions at x 32-50, 154-168, 284-294, 664-674, 790-804 and 906-926; the beam's foot sloping from y 4 at the walls
# to y 111 over the lens; the lens's cone from (432, 111) out to (398, 206) and down its side, its open door to x 604.
LAMP_PANES = [
    [[0, 4], [30, 20]],                                           # left of the first mullion
    [[52, 30], [152, 71]],
    [[170, 77], [282, 98]],
    [[296, 101], [430, 111], [416, 150], [398, 206]],              # its right side the lens's cone
    [[604, 212], [554, 212], [552, 198], [534, 150], [518, 111], [662, 101]],   # its left the lantern door and lens
    [[676, 99], [788, 76], [788, 202], [704, 202]],                # the door out below y 202 left out
    [[806, 72], [904, 32]],
    [[928, 18], [960, 5]],
]
GLAZING_FOOT = 392
LAMP_GLAZING = [pt for pane in LAMP_PANES
                for pt in [[pane[0][0], GLAZING_FOOT], *pane, [pane[-1][0], GLAZING_FOOT]]]


# ── Amos ─────────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/keeper_*.png from build_sprites.py: 64x118 game pixels a frame at scale 2 (one sheet pixel = one game pixel).
KEEPER = json.load(open(os.path.join(SCN, 'sprites', 'keeper.json'), encoding='utf-8'))
STRIDE = KEEPER['stride_px'] * 2.0                       # the planted foot's travel per step, in units
PACE = walk.numbers(STRIDE, columns=4, seconds_across=8.0)
STEPS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]
IDLE = S('keeper_idle', talk='talk')
character = {
    'name': 'Amos',
    'sprite_sets': {
        'idle': IDLE,
        'walk': S('keeper_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE),
        'talk': S('keeper_talk'),                       # three mouths over the front idle frame, driven by the voice
        # his own poses, played on him where he stands (play_pose sprite_set): the match held to the burner, the can
        # tipped into the font, braced against the gale, and the blast (thrown back, falling, down: held under the card)
        'strike': S('keeper_strike'), 'pour': S('keeper_pour'), 'gale': S('keeper_gale'),
        # the fill at the lamp (polish round 4): the can on its side in his fists, its spout at the font's filler
        'pour_in': S('keeper_pour_in'),
        # the deadly pours in the keeper's room (polish round 8): over the reading lamp's font and the stove top,
        # tipped (`_held`) and running
        **{f'pour_{w}{h}': S(f'keeper_pour_{w}{h}') for w in ('lamp', 'stove') for h in ('', '_held')},
        'blast': S('keeper_blast'),
        # his hands forward at chin height (the strike frame without its match, build_clockwork.py): taking the hook
        # off its post, the twine off its nail, opening the tube's door and fishing in it; `wind` turns the crank
        'reach': S('keeper_reach'), 'grip': S('keeper_grip'), 'wind': S('keeper_wind'), 'fish_up': S('keeper_fish_up'),
        # the reach fitted to each deed (polish round 2: one chest-high empty-handed reach stood in for ten): leant
        # into the lens's door (`reach_in`), leant over the stove top (`reach_low`), and each with the thing he holds
        **{f'reach_{v}': S(f'keeper_reach_{v}') for v in ('in', 'in_scissors', 'in_wick', 'low', 'low_kipper',
                                                        'low_matches', 'low_dry', 'kipper', 'scissors', 'hook',
                                                        'twine', 'in_match', 'up')},
        # fishing the crank up the weight tube: his hands over its open door with the twine into the dark, paying out
        # and drawing up hand over hand; then the crank hanging from his fist (round 21: the fishing was told)
        'fish': S('keeper_fish'), 'crank': S('keeper_crank'),
        # the green Instructions in his hands, shut then open (build_clockwork.py; round 19: he thumbed it empty-handed)
        'book': S('keeper_book'),
        'book_shut': S('keeper_book_shut'), 'book_open': S('keeper_book_open'), 'book_flick': S('keeper_book_flick'),
        'book_snip': S('keeper_book_snip'), 'book_key': S('keeper_book_key'),
        'book_low': S('keeper_book_low'), 'book_low_empty': S('keeper_book_low_empty'),
        # the gallery's own idle: the gale in his coat and beard (the view's character set; walks use `walk`)
        'in_gale': S('keeper_in_gale', talk='talk', walk='walk'),
        # watching the lamp take (polish round 5): his side-on idle with the lens's amber on the side he faces it
        'watch_lit': S('keeper_watch_lit'),
        # Over the Rail, staged (polish round 7, build_rail.py: one Gemini sheet): his fists on the rail at his belt,
        # leaning out waving her off, the cap gone with his hand after it, and toppling head first over the rail
        'rail_grip': S('keeper_rail_grip'), 'rail_wave': S('keeper_rail_wave'),
        'rail_capless': S('keeper_rail_capless'), 'rail_topple': S('keeper_rail_topple'),
    },
    'frame_width': IDLE['frame_width'], 'frame_height': IDLE['frame_height'], 'scale': IDLE['scale'],
    'shadow': {'width': 50, 'height': 8, 'color': 'rgba(20,14,24,0.7)', 'opacity': 0.75, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    'lip_sync': 'always',
    'talk_facing': 'camera',     # his talking art faces us: he turns to say his lines, never talks with his back to us
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── state ────────────────────────────────────────────────────────────────────────────────────────────────────────
tap_locked, tap_open = ST('oil_tap', 'locked'), ST('oil_tap', 'open')
cat_on_box = NF('cat_fed')
LAMP_READY = [F('wick_fitted'), F('lamp_filled')]

# ── poses: Amos kneeling and reaching, played in his place (play_pose) ─────────────────────────────────────────
# sprites/keeper_kneel_<deed>_{l,r}.png (build_sprites.py): a stoop, a kneel with both hands a forearm ahead, then his
# hands down on the thing (frame 2, the deed's frame: what he does lands on it, `at_frame=2`), holding what he holds.
# keeper.json says where the hands are on that frame (from the sprite's bottom-centre, facing right), so each spot is
# worked out from the thing he touches: his hands land in the dish, on the tap, on the wick box's lid, on the can.
REACH = KEEPER['reach']
def spot(target, kind, facing):
    """Where he kneels so his hands are at `target` (x, y in 960x720)."""
    dx, dy = REACH[kind]['hand_dx'], REACH[kind]['hand_dy']
    return (round(target[0] + (dx if facing == 'left' else -dx)), round(target[1] + dy))
# the wick box's hands on its lid's near edge (polish round 1: at x 600 his reaching hands stopped about 45 units short
# of the box, and he pulled the wick out of the air)
DISH_HANDS, TAP_HANDS, BOX_HANDS = U2(153, 207), U2(351, 205), U2(322.5, 180)
CAN_HANDS = U2(247, 211)                          # the watch room: the can on the boards by the chimney crate
DISH_SPOT = spot(DISH_HANDS, 'low', 'left')      # right of the dish, reaching down-left into it
TAP_SPOT = spot(TAP_HANDS, 'low', 'right')       # in front of the wick box, reaching right to the tap
BOX_SPOT = spot(BOX_HANDS, 'high', 'right')      # left of the wick box, reaching to its lid
CAN_SPOT = spot(CAN_HANDS, 'low', 'right')       # left of the can, reaching down to it
CAT_SPOT = (496, 636)                            # where he talks to Commodore or holds a thing out to him: left of the
                                                 # wick box, clear of the cat (polish round 4, the reviewer: from
                                                 # BOX_SPOT he stood half over Commodore)
BARREL_SPOT = (530, 646)                         # first-room panel round 3 (the Director: after a Hand on the cat or
                                                 # the wick box, a Look at the oil butt or the oil death's Undo he stood
                                                 # at BOX_SPOT (561) or TAP_SPOT (605), over most of Commodore, so every
                                                 # line about the cat played to a hidden cat): every use of the box, the
                                                 # butt and the tap starts from here, his coat's right edge left of the
                                                 # cat's (x 596 at 1920x1080); only the deeds at the lid and the tap walk
                                                 # on to BOX_SPOT/TAP_SPOT, and the cat's Hand steps back to CAT_SPOT
CAT_STEP_BACK = (530, 680)                       # where he stands back to from the dish: right of the cat's leap,
                                                 # which arcs over his head's height to the left of him (polish
                                                 # round 1: at STEP_BACK the cat flew through his shoulders)
# Polish round 1 (every kneel opened on a squat with his hands on his knees for a third of a second, which read as a
# stumble): the stoop is one frame at 6 fps, the kneel held two, then the hands-down frame (the sheet's 2) fourth in the
# sequence, where the deed lands (at_frame counts sequence frames at the sprite's rate)
# First-room panel round 2 (the Polish Lead: a still at the kneel's start, the padlock's line already up, showed the
# stoop far from the tap): the stoop is one frame at 12 fps, half as long as before, the kneel held the same third of a
# second, the hands down on the deed at the same moment as before, about 0.42 s in (sequence frame 5 at 12 fps)
KNEEL_SEQ, KNEEL_FPS = [0, 1, 1, 1, 1, 2], 12
DEED_FRAME = 5                                    # the hands-down frame of every kneel, as played
def kneel(id, at, sheet, sequence=KNEEL_SEQ):
    return prop(id, 'Amos kneeling', *at, S(sheet, pass_through=True, frame_rate=KNEEL_FPS, sequence=list(sequence)),
                visible=False)
def KNEEL(id, seconds, deed=(), then=(), sound=None):
    """He kneels in his place; `deed` lands as his hands come down (frame 2), `then` once he's up."""
    return play_pose(steps=[pose_step(id, seconds, sound=sound, effects=deed, at_frame=DEED_FRAME if deed else None)],
                     then=then)
def POSE(sprite_set, seconds, then=(), facing=None, sound=None, effects=(), at_frame=None, also=(), instead_of=(),
         with_line=False):
    """One of his own sprite sets played on him where he stands (play_pose sprite_set): a pose or a death. `with_line`:
    held only to cover the line beside it (seconds from clip_seconds), so a skip of that line ends it (ends_with_line)."""
    st = {'sprite_set': sprite_set, 'seconds': seconds}
    if sound:
        st['sound'] = sound
    if effects:
        st['effects'] = list(effects)
        if at_frame is not None:
            st['at_frame'] = at_frame
    e = {'type': 'play_pose', 'steps': [st]}
    if also:
        e['also'] = list(also)
    if instead_of:
        e['instead_of'] = list(instead_of)
    if facing:
        e['facing'] = facing
    if then:
        e['then'] = list(then)
    if with_line:
        e['ends_with_line'] = True
    return e

# ── where he stands (960x720 units), each near the thing, mid-room, facing it ───────────────────────────────────
WINDOW_SPOT = (360, 616)        # polish round 5 (the reviewer's film: from (352, 636) his hands were about 17 units
                                # under the glass, on the stone sill): measured in a real click, keeper_reach_up's
                                # hands are 222 units over his feet, so from y 616 (the floor's back edge here is 609)
                                # they sit on the sash's foot (y 377 in the painting), mid-glass (x 252-340).
                                # polish round 4 (the reviewer: from x 382 his hands were in front of the wall below the
                                # window's corner): left of the reading lamp, his raised hands (keeper_reach_up) on the
                                # middle of the sash's foot. Before: right of the window, facing it (round 24: the sash
                                # warning and death played on him; from (300, 630) under it he faced the wall), his
                                # head left of the reading lamp
START = (502, 672)              # where play begins: on the open boards in front of the table, his cap between the
                                # letter and the supper plate (first-room panel round 2, Dec 27 2026, the Director: from
                                # x 470 his head and shoulders hid the letter he had just woken over; measured on the
                                # idle frames, his cap and collar, 20-24 units each side, clear the letter's right edge
                                # at x 480 and cover only the inkwell and the plate's rim, the dish, the lamp and the
                                # scissors well clear). Before: (470, 672), right of the reading
                                # lamp (first-room confirmation panel, Dec 27 2026: from x 366 his coat hid Commodore's
                                # dish, half of the kipper puzzle, but for its rim): his body clear of the dish, his cap
                                # clear of the lamp's glass and base and of the wick scissors (round 13: at x 404 his cap
                                # hid the room's warmest light; round 10: he started standing on the dish)
START_FACING = 'right'
DOZE_AT = tuple(sheet('sprites/keeper_doze.png', root=R, at=True)[1].values())   # the chair (build_sprites.py:
                                # his fingertips asleep on the tabletop by his letter, the chair at the table's end)
RISE = (354, 612)               # where he stands up from the chair, on the floor's edge in front of its seat
STOVE_FLANK = (306, 672)        # right of the stove, its top and the drying matchbox in view (polish round 1: at x 292
                                # the stove's curved leg sat in his hand as he spoke to us, a grey horn)
STAIR_FOOT = (800, 682)         # in front of the stair's bottom tread
STAIR_ARRIVE = (750, 683)       # polish round 5 (re-checked at 200%: from x 762 his cap's right edge just met the post,
                                # a tangent): 12 units further left, a clear gap of wall between cap and post.
                                # where he comes out at the foot of the spiral, coming down (polish round 4, the reviewer:
                                # at STAIR_FOOT the spiral's centre post, x 795-805, rose straight out of his cap): left
                                # of the post, his cap clear of it, on the floor's strip in front of the barrel
HATCH_FRONT = (584, 700)        # polish round 7 (the reviewer: at x 452 the clockwork box sat on his cap's right edge
                                # and the pedestal's column rose out of his back): right of the pedestal (at x 514 the
                                # box still met his cap, measured on screen), the pedestal and its box whole on his left. Before that (452, 700): polish round 6 (the reviewer: at x 372 his shins stood over the hatch's glow, as if
                                # teetering on its lip; the lamp Look is played from here): past the hatch's right
                                # corner, his legs on plain boards; before that (372, 700):
                                # the lamp room: stepped off the hatch at its right edge, left of the pedestal and clear
                                # of the clockwork (round 20 put him right of the pedestal, about 450 px from the hatch
                                # he climbed; at x 470 he stood on the pedestal's axis)
LAMP_SPOT = tuple(KEEPER['pour_spot'])   # (574, 575), from build_sprites.py (the pour's spout drawn to the font from here)          # at the lens's open door's edge, facing the burner: the match's flame (40 units ahead of
                                # his feet, 251 up) lands in the doorway at the burner's height (round 21, the Director:
                                # from (634, 592) he struck it about 150 units from the burner)
GALLERY_SPOT = (862, 640)       # by the gallery door
SHELF_SPOT = (78, 676)          # under the log's shelf
WATCH_FOOT = (560, 652)         # the watch room: on the boards beside the stairwell, where he walks to for the stairs
WATCH_ARRIVE = (388, 652)       # polish round 6 (the reviewer: at x 480 he stood on the oil can his first line
                                # names, its box behind his legs): left of the can, which shows beside him as he names
                                # it; before that (480, 652):
                                # the watch room: where he comes out of the dip, on the clear boards between the desk
                                # and the chimney crate (round 11: at WATCH_FOOT his body hid half the crate and the
                                # moth batting at its chimneys)
WATCH_MID = (420, 640)          # the watch room's middle, the window and the barometer in view
STAIR_SIDE = (600, 651)         # the watch room: on the boards at the spiral's foot, by the stairwell
HATCH_SIDE = (430, 692)         # the lamp room: at the hatch's right edge, about to go down
GALLERY_IN = (410, 640)         # the gallery: just outside the door
RAIL_SPOT = (630, 650)          # the gallery: at the near rail, the ledge ahead
# the clockwork puzzle (build_clockwork.py): where he stands so his reaching hands land on the thing (clockwork.json
# says how far right of and above his feet they are, facing right)
CW = json.load(open(os.path.join(SCN, 'sprites', 'clockwork.json'), encoding='utf-8'))
def reach_spot(target, facing):
    return (round(target[0] + (CW['reach_dx'] if facing == 'left' else -CW['reach_dx'])), round(target[1] + CW['reach_dy']))
# where his hands must land in the poses that work a thing (tools/lint/pose-hands.mjs; round 23, the panel: the crank
# turned beside his fists, his hands rested on the rail): the wind's knob circles the shaft's axis within the crank's
# throw (5 game pixels round the shaft since polish round 3, the hands point on the knob: 12 screen px), the grip's front fist closes on the rail's top bar, measured
# from the gallery's painting (its top edge at y 151.5 + (x - 300) / 4 game pixels; his front fist at x 343)
# Polish round 7 (the reviewer: the old grip's hands read as clasped at his chest, praying not gripping): the rail grip
# from build_rail.py's sheet, his fists a little apart at his belt and leaning into the wind. He grips from RAIL_GRIP,
# placed from that sheet's own hands point so his front fist closes on the bar: x where the floor's back edge lets him
# reach the rail, y where the bar's top meets his fist.
_RG = json.load(open(os.path.join(SCN, 'sprites', 'keeper_rail_grip.json'), encoding='utf-8'))
_RG_HAND, _RG_X = _RG['anchors']['hands'][0][0], 600
_rg_hand_x = _RG_X / 2 - _RG['frame_width'] / 2 + _RG_HAND[0]                  # game pixels
_rg_bar_y = 151.5 + (_rg_hand_x - 300) / 4 + 1                                 # the bar's top there, a pixel in
RAIL_GRIP = (_RG_X, round((_rg_bar_y + _RG['frame_height'] - _RG_HAND[1]) * 8 / 3))
POSE_HANDS = {'wind': {'target': CW['shaft_axis'], 'within': 12},
              'rail_grip': {'target': [round(_rg_hand_x * 2 + 1), round(_rg_bar_y * 8 / 3, 1)], 'within': 4}}
CLOCK_SPOT = reach_spot((CW['clock_shaft'][0] + 4, round(CW['clock_shaft'][1])), 'left')   # the lamp room: right of the pedestal, his hands on the crank's handle
HOOK_SPOT = reach_spot((690, 350), 'right')     # the lamp room: under the window post right of the lens
TUBE_SPOT = reach_spot(CW['tube_door'], 'right') # the watch room: at the tube's little door, clear of the bookcase
TWINE_SPOT = reach_spot((604, 364), 'right')    # the watch room: at the nail over the chimney crate
WSHELF_SPOT = (376, 600)                        # the watch room: before the bookcase's right end, under the green book
                                                # (polish round 4: at x 392 the book in his hands sat against the weight
                                                # tube's brass door)
def _box(b, pad=4):                              # a game-pixel box [x0, y0, x1, y1] as a hotspot (x, y, w, h) in units
    return (b[0] * 2 - pad, round(b[1] * 8 / 3) - pad, (b[2] - b[0]) * 2 + 2 * pad, round((b[3] - b[1]) * 8 / 3) + 2 * pad)
BOOK_BOX, WSHELF_BOX = _box(CW['book_box']), _box(CW['shelf_box'], 0)

# ── the stairs: a step or two, then a dip to black (owner, Dec 17 2026) ─────────────────────────────────────────────
# A whole climb up the painted spiral never layered right (the treads in front of him on one turn, behind him on the
# next), so the climb is only its first couple of treads, played on him where the stair starts, and then the picture
# dips to black (advkit FADE: visual_cue fade_to_black, the set_view inside the hold) and comes up on him at the
# stair's end in the next room. No foreground, no rail cut-outs, no hide_at_end (that keeps him hidden after the
# next set_view). Going down the stairwell or the hatch is a step to its edge, then the same dip.
STAIR_STEPS = [U2(415, 257), U2(426, 236)]      # the spiral's two lowest treads in the keeper's room
def ROOM_CHANGE(view, at, facing, then=()):
    return FADE([VIEW(view, at=at, walk_in=False), SET_CHAR(facing=facing), *then])
def WATCH_STEP_IN(then=()):
    """Into the watch room off the spiral: he comes up at the stairwell's lip and steps out onto the clear boards as the
    picture comes up, his first look round said once he is there (polish round 1: the line played over black and he
    stood mid-room, nowhere near the stair he came by)."""
    # polish round 5: from_here (a one-point path is no walk: he popped to WATCH_ARRIVE in the black and his line came
    # over it); walked from the stairwell's lip, he arrives after the picture is up (the dip's back fade ends 1.65 s
    # in, the walk 1.75 s; 2.45 s since polish round 6, from further off)
    return TRAVERSE([WATCH_ARRIVE], 1.9, 'walk', from_here=True, facing='left', then=[SET_CHAR(facing='down'), *then])
def UP_STAIRS():
    """The keeper's room → the watch room: up the two lowest treads, then the dip."""
    return [*SFX('stair_climb'),
            TRAVERSE(STAIR_STEPS, 0.9, 'walk', facing='up',
                     then=ROOM_CHANGE('watch_room', STAIR_SIDE, 'left', [WATCH_STEP_IN(FIRST_MID)]))]
def DOWN_TO_ROOM():
    """The watch room → the keeper's room: to the stairwell's lip, then the dip; he comes out at the spiral's foot."""
    return [TRAVERSE([STAIR_SIDE], from_here=True, facing='right',
                     then=[*SFX('stair_climb'), *ROOM_CHANGE('room', STAIR_ARRIVE, 'left')])]
def UP_TO_LAMP():
    """The watch room → the lamp room: to the spiral's foot, then the dip; he comes up beside the hatch."""
    return [TRAVERSE([STAIR_SIDE], from_here=True, facing='right',
                     then=[*SFX('stair_climb'), *ROOM_CHANGE('lamp_room', HATCH_UP, 'right', [LAMP_STEP_IN(FIRST_UP)])])]
HATCH_UP = (400, 698)           # the lamp room: where he comes up out of the hatch, on the boards' strip at its right
                                # end (left of x 400 his figure stands on the hatch's glow sprite: the stand-spot lint)
def LAMP_STEP_IN(then=()):
    """Into the lamp room up the hatch (polish round 6: "The lamp room. Black as a boot…" came up over the black, as
    the watch room's did before polish round 5): he comes up at the hatch and steps off it onto the plain boards past
    its right corner as the picture comes up, the line once he is there (the dip's back fade ends 1.65 s in, the walk
    1.45 s: the picture all but up)."""
    return TRAVERSE([HATCH_FRONT], 1.4, 'walk', from_here=True, facing='right', then=[SET_CHAR(facing='down'), *then])
def DOWN_STAIRS():
    """The lamp room → the watch room: to the hatch's edge, then the dip; he comes out on the clear boards."""
    return [TRAVERSE([HATCH_SIDE], from_here=True, facing='left',
                     then=[*SFX('stair_climb'), *ROOM_CHANGE('watch_room', STAIR_SIDE, 'left', [WATCH_STEP_IN()])])]
def OUT_TO_GALLERY():
    return [*SFX('gallery_door'), VIEW('gallery', at=GALLERY_IN, walk_in=False), SET_CHAR(facing='right'), *FIRST_OUT]
def IN_FROM_GALLERY():
    return [VIEW('lamp_room', at=GALLERY_SPOT, walk_in=False), SET_CHAR(facing='left')]
# his first time in each room: one look round before the player has him (the player reads the rest)
FIRST_MID = [IF([NF('been_mid')], [SF('been_mid'),
                                   SAY("The watch room, halfway up. Where I stand the fog watches, and where I left "
                                       "the oil can at noon.")])]
FIRST_UP = [IF([NF('been_up')], [SF('been_up'),
                                 SAY("The lamp room. Black as a boot, and the gale shaking the glass in its frames.")])]
FIRST_OUT = [IF([NF('been_out')], [SF('been_out'),
                                   SAY("The gallery. The wind takes the breath out of my mouth before I can use it. "
                                       "And there's the ledge, white from end to end.")])]

# ── the platform narrator (the opening cinematic's back story and the win card's last word) ─────────────────────
# Every narrator line is a caption wired to its clip (NARR: a take by exact text in voices.json, else
# audio/voice/intro_narr_0N.mp3 once recorded): the platform narrator reads them (docs/voice/narrator_batch.json).
def NARR(clip, text, **kw):
    """A line the platform narrator reads: its take by exact text, else audio/voice/<clip>.mp3 once installed."""
    v = VOICES.get(text) or (f'audio/voice/{clip}.mp3' if have(f'audio/voice/{clip}.mp3') else None)
    return {'text': text, **({'voice': v} if v else {}), **kw}

INTRO_LINES = [   # (clip, text): the batch file and the intro read the same words
    ('intro_narr_01', "The coast of Maine, November 1891."),
    ('intro_narr_02', "For nineteen years Amos Pell has kept the light on Halfmoon Ledge, and complained to the Board about it."),
    ('intro_narr_03', "Tonight he dozed off halfway through a complaint."),
    ('intro_narr_04', "The lamp did not wait up for him."),
]
WIN_NARRATOR = ('win_narr', "And the light on Halfmoon Ledge burned till morning, as it was meant to. "
                            "The Board never heard a thing.")

# ── the ending: at the lamp, on screen, then the opening's shot answered, then the card ───────────────────────────
WIN_CARD = WIN('The Light at Halfmoon Ledge', WIN_LINE, image='backgrounds/ending.webp', celebrate=False,
               # the parts look back from the morning of his voiced line, in time order (round 12: 'that night too'
               # straight after 'In the morning' read as a jump back): her bell in the night, the cat since midnight,
               # then the next night's letter; all unvoiced, so rewording costs no take. Every part says "she" or
               # "her crew", never "the schooner" again (round 15: round 14 fixed the quiet card only, and the
               # white-water card still said 'schooner' three times; the end-card lint now reads each variant whole),
               # and the brother letter turns on his voiced "I left out the part about the key" (round 15: "That
               # letter I finished" contradicted the Board letter he had just finished)
               epilogue=[{'when': [F('schooner_4')], 'text': "She'd been in the white water when the light found her. I'd heard her bell as she went about."},
                         {'when': [F('schooner_3'), NF('schooner_4')], 'text': "She'd come near enough that I'd heard her bell as she went about."},
                         {'when': [NF('schooner_3')], 'text': "Her crew never knew how near they'd come."},
                         {'text': "Commodore had been back on the wick box since midnight."},
                         # the Mary Pell (the cat's look, the window's second stage, his own look) paid off
                         {'text': "I wrote my brother the next night, about the Mary Pell's cat and a schooner that "
                                  "turned. That one, I left nothing out."},
                         # the narrator closes the book, as he opened it (owner, Dec 19 2026: every win card)
                         NARR(*WIN_NARRATOR, narrator=True)],
               # every part is his own take (Dec 20 2026, Amos fully voiced): the card says his line, then each part
               # shown with its own voice, then the narrator's last word
               voice_parts=True,
               **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}), **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}))
# the schooner in the lamp room's pane, at whichever stage of her approach is showing, as the beam finds her: her
# picture gives way to the same ship lit gold, which goes about (her length shortening to stern-on) and runs off,
# smaller and fading (sprites/idle/up_ship_away_*.png, played once)
def RUN_OFF():
    at = json.load(open(os.path.join(HERE, 'idle_life.json'), encoding='utf-8'))   # each starts on its stage's spot
    def run(oid, dx, dy, secs=None):
        secs = secs or PAYOFF_HOLD
        # round 23 (the panel: she was gone in 0.8 s): she goes about and stands off a little way, held on her
        # turned frame (the sheet's last, played once) until the payoff cuts to the opening's shot
        x, y = at[oid]['position']
        return [SHOW(oid), MOVE_OBJ(oid, [(x - dx, y - dy)], secs)]
    # round 21 (the Director: early on only her lantern slid off, and the beam read as a buoy): at every stage the
    # beam finds the ship herself, gilt masts over her hull, and she goes about; her far lantern goes as the lamp lights
    # round 22: one ship at a time (the stage sprites hide as lamp_lit is set, before this shows the turned one), and
    # at stage 4 the run off starts from her in the broken water, the size she is drawn there
    return IF([F('schooner_4')], run('up_ship_away_4', 8, 3),
              [IF([F('schooner_3')], run('up_ship_away_3', 6, 2), run('up_ship_away_2', 5, 2))])
# the climax: the match to the wick (his strike pose), the lamp catches (the flame, the lens gold and turning, the
# beam on the sea, the room lit), the schooner goes about in the pane; then the opening's own shot answered
# (setting.cutscenes.lamp_lit), then the card. No line over it: the picture says it, and the card tells it.
#
# The light is two things (owner, Dec 21 2026: one more puzzle across the lamp room and the watch room): the flame,
# and the clockwork that turns the lens so the light flashes. `flame_lit` is the lamp burning; `lamp_lit` is the light
# working (the flame AND the lens turning): the win, the schooner going about, the lit music. Either can come first:
# lit first, the lens stands still (a fixed light, another station's mark: he says so, and the schooner keeps coming);
# wound first, the clock waits for a flame. Whichever is second plays the payoff.
LIGHT = [REM('dry_matches'), SF('flame_lit'), SCORE('lamp_lit', 3), *SFX('lamp_lit')]
# the light working: the flash, the lens turning, the schooner going about in the pane (RUN_OFF, 4.2 s)
# polish round 1 (the reviewer: about 13 s wordless from the match to the card, 4.2 s of it him frozen): the lamp takes
# and the ship goes about in 2.4 s, then the cut; the cutscene ends as she leaves the frame (card within 9 s of the click)
PAYOFF_HOLD = 3.4    # polish round 5 (the reviewer: the best frame in the game held about 3 s, then a hard cut): a second
                     # longer, and the cut is now a 0.9 s fade to black (PAYOFF_END)
PAYOFF = [SF('lamp_lit'), CUE('flash', seconds=0.8, color=[255, 230, 160]), RUN_OFF()]
# then the opening's own shot answered (setting.cutscenes.lamp_lit), then the card
# polish round 5: the fade to black runs on a last step of the hold (him still watching the lens in it; as the pose's
# `then` he turned to us under the fade), the cutscene starting as the black lands, as the step ends
PAYOFF_FADE = 0.5    # polish round 6 (the reviewer: a second of full black before the payoff shot): a 0.4 s dip, the
                     # cutscene coming up out of it (a room can't dissolve into a cutscene)
HAVE_PAYOFF_SCENE = have('backgrounds/intro_sea_lit.webp')
PAYOFF_END = [] if HAVE_PAYOFF_SCENE else [WIN_CARD]
PAYOFF_FADE_STEP = ([{'sprite_set': 'watch_lit', 'seconds': PAYOFF_FADE,
                      'effects': FADE([CUTSCENE('lamp_lit', then=[WIN_CARD])], seconds=0.4, hold=0.2, back=0.3)}]
                    if HAVE_PAYOFF_SCENE else [])
# Round 24 (the panel: a click during the strike, the payoff or the cutscene was answered: the log walked him away
# from the lit lamp mid-payoff and "Granite..." played over the flash; on the lit-first branch the floor and hatch
# lines played over the winding): the whole climax is one locked moment (`sequence` with `lock_input`, the
# Marguerite's rule): its pose is part of the moment until its `then` has run, so a click on a thing only skips and a
# click on a way out waits. And he watches the lamp take instead of snapping back to his idle frame for the 4.2 s
# before the cut (his hands still forward from the strike: `reach`, the strike frame without its match).
def CLIMAX_OF(first, effects):
    """The payoff, whichever deed comes second: `first` (the strike's steps, or the winding), then he holds the reach
    while the light takes, `effects` (the flash, the schooner going about) landing on that step; then the cutscene and
    the card, all one locked moment."""
    first = first if isinstance(first, list) else [first]
    return SEQ(BEAT({'type': 'play_pose', 'facing': 'left', 'then': PAYOFF_END, 'steps': [
        # polish round 4 (the reviewer: the bare reach held after the flame took was two raised empty hands meaning
        # nothing): he stands back from the lens and watches it take (his idle, facing it)
        # polish round 5: in the lens's light (watch_lit: the amber on his lens side), held longer, then a fade to
        # black into the cutscene instead of a hard cut
        *first, {'sprite_set': 'watch_lit', 'seconds': PAYOFF_HOLD, 'effects': list(effects)}, *PAYOFF_FADE_STEP]}),
               in_view=False, locked=True)
# polish round 3 (the reviewer: the lamp flared up from a match held at his chest, 30 game pixels short of the burner):
# two beats, the match struck at his chest (`strike`), then leant into the lens's open door with it lit at the wick
# (`reach_in_match`, build_clockwork.py: the strike frame's own match carried out on the trim's lean), and the flame
# takes on that frame, as the match touches the wick
STRIKE_STEPS = [{'sprite_set': 'strike', 'seconds': 0.8},
                {'sprite_set': 'reach_in_match', 'seconds': 0.8, 'effects': list(LIGHT)}]
CLIMAX = CLIMAX_OF(STRIKE_STEPS, PAYOFF)
FIXED_LINE = ("Lit, and the lens standing still. A fixed light: that's not our mark. She'll steer for the wrong "
              "rock.")
# lit before the clock is wound: the strike, the flame, and his line (held: the lens standing still is the story's
# turn), one locked moment too
LIT_FIXED = SEQ(BEAT({'type': 'play_pose', 'facing': 'left', 'steps': STRIKE_STEPS,
                      'then': [SF('clock_seen'), SAY(FIXED_LINE, lock=True)]}),
                in_view=False, locked=True)

# the clockwork on the pedestal: run down, its winding crank gone down the weight tube; Halfmoon's mark said here,
# before it matters (a white flash every ten seconds; a fixed light is another station's)
CLOCK_LOOK = ("The clockwork that turns the lens. Run down, and its crank's gone off the shaft. Something rattled "
              "down the weight tube at noon.")
MARK_LINE = ("Without it the lens stands still, and a fixed light is another station's mark. Ours flashes every ten "
             "seconds.")
WIND_LINE = "Ninety turns, and she ticks. It'll turn the lens the minute there's a flame."
COLD_BRASS = "Cold brass. It's been cold for an hour, which is an hour too long."
# the clockwork's own Hand (round 19, the Critic: it copied the lamp's word for word)
SHAFT_BARE = "A bare square shaft. My fingers slip right round it. It wants its crank."
def clip_seconds(text, fallback=3.0, hold=1.0):
    """How long a pose held through a recorded line lasts: its clip, plus `hold` (the caption stays half a second past
    the voice, so the pose outlasts the words and he is never seen empty-handed under them)."""
    v = VOICES.get(text)
    if not v:
        return fallback
    from advkit.audio import mp3_seconds      # read from the frames, not ffprobe: the same on every machine (CI)
    secs = mp3_seconds(os.path.join(SCN, v))
    return round(secs + hold, 1) if secs else fallback
# winding: the crank on the square shaft, his fists on its knob (his `wind` frames draw the one crank: the boss on the
# shaft's end, the arm and the handle in his grip, the clockwork showing its bare shaft under them); then wound, and the
# payoff if the flame is lit. Round 23 (the panel: a 1.2 s turn against "Ninety turns"): unlit, he goes on winding for
# the whole line, which he says as he winds; lit, he winds WIND_TURNS before the payoff.
WIND_TURNS = 3.0
WIND_SOUND = 'audio/clock_wind.mp3' if have('audio/clock_wind.mp3') else None
WOUND = [SF('clock_wound'), SCORE('wound', 1)]
WIND = [REM('winding_crank'), SF('clock_seen'),
        IF([F('flame_lit')],
           [CLIMAX_OF({'sprite_set': 'wind', 'seconds': WIND_TURNS, **({'sound': WIND_SOUND} if WIND_SOUND else {})},
                      [*WOUND, *PAYOFF])],
           # polish round 6 (the reviewer: "Ninety turns, and she ticks" was said on the crank's first turn): he winds,
           # and says it once it's wound
           [POSE('wind', WIND_TURNS, facing='left', sound=WIND_SOUND, then=[*WOUND, SAY(WIND_LINE)])])]
def THUMBING(total):
    """The green book taken down and thumbed through for its line (polish round 2: one shut frame held 8 s): shut, then
    open, a leaf lifted under his thumb now and then, then shut and put back on the shelf as the line ends."""
    steps, t = [{'sprite_set': 'book_shut', 'seconds': 1.0}], 1.0
    total = max(t + 0.4, total - RESHELVE_S)
    while t < total:
        for name, secs in (('book_open', 1.6), ('book_flick', 0.4)):
            secs = round(min(secs, total - t), 2)
            if secs > 0:
                steps.append({'sprite_set': name, 'seconds': secs})
                t += secs
    return {'type': 'play_pose', 'facing': 'right', 'ends_with_line': True, 'steps': steps + RESHELVE(),
            'also': BOOK_OUT}
# polish round 7 (the reviewer: as a book pose ended he snapped from holding it to profile and the spine was back on
# the shelf in the same frame): every book pose ends shutting the book and reaching it back onto the shelf, the spine
# back (book_gap hidden) as his empty hands are at it
# polish round 8 (the reviewer: it ended on the chest-high `reach`, his empty hands rising as the book popped onto the
# waist-high case below them): the shut book lowered to the shelf in his hands (`book_low`), then his hands empty at
# the shelf as the spine is back (`book_low_empty`, book_gap hidden as it shows)
RESHELVE_S = 1.0
def RESHELVE():
    return [{'sprite_set': 'book_shut', 'seconds': 0.4}, {'sprite_set': 'book_low', 'seconds': 0.3},
            {'sprite_set': 'book_low_empty', 'seconds': round(RESHELVE_S - 0.7, 2), 'effects': [HIDE('book_gap')]}]
# polish round 6 (the reviewer: the painted green spine stayed on the shelf beside the open book in his hands): while
# a book pose plays, the shelf shows its gap (build_clockwork.py book_gap), and the book is back on it as the pose ends
BOOK_OUT = ['book_gap']
# the key found (polish round 3, the reviewer: the book only flapped open and shut and the key just arrived in Items):
# the book open on "Page fourteen", the scissors' points in the pasted fold with a snip, the brass key lying in the
# slit page on "a brass key" (3.5 s into the take: its pauses, ffmpeg silencedetect), given then, and the book shut for
# the rest of the line
# polish round 4 (the reviewer: "sealed inside it, a brass key" ran ahead of the snip): the book opens for a moment
# and the scissors go into the fold on "Page fourteen" (0.4 s in), so the snip is done before "And sealed inside it"
# (2.0 s in, the take's pause) and the key shows on "a brass key"
KEY_AT, OPEN_FOR = 3.5, 0.4
def KEY_POSE():
    total = clip_seconds(KEY_FOUND, fallback=9.6)
    snip = {'sprite_set': 'book_snip', 'seconds': round(KEY_AT - OPEN_FOR, 2)}
    if have('audio/snip.mp3'):
        snip['sound'] = 'audio/snip.mp3'
    return {'type': 'play_pose', 'facing': 'right', 'ends_with_line': True, 'also': BOOK_OUT, 'steps': [
        {'sprite_set': 'book_open', 'seconds': OPEN_FOR}, snip,
        {'sprite_set': 'book_key', 'seconds': 1.8, 'effects': [ADD('oil_key')]},
        *KEY_TAIL(round(max(0.6, total - KEY_AT - 1.8 - RESHELVE_S), 2)), *RESHELVE()]}
def KEY_TAIL(tail):
    """Polish round 5 (the reviewer: the shut book held still through the rest of the line): the book shut on the key,
    then opened again and a leaf turned back to the rule on "the very rule that says where it's kept"."""
    if tail < 2.6:
        return [{'sprite_set': 'book_shut', 'seconds': tail}]
    return [{'sprite_set': 'book_shut', 'seconds': 1.2}, {'sprite_set': 'book_open', 'seconds': 0.6},
            {'sprite_set': 'book_flick', 'seconds': 0.4}, {'sprite_set': 'book_open', 'seconds': round(tail - 2.2, 2)}]
FISH_HOLD = 1.6                                  # the crank held up in his fist at the end of the fishing
FISH_UP = 0.9                                     # the crank on the hook, coming out of the tube door
def fishing():
    total = clip_seconds(FISHED, fallback=5.0)
    return {'type': 'play_pose', 'facing': 'right', 'ends_with_line': True, 'steps': [
        {'sprite_set': 'fish', 'seconds': round(total - FISH_HOLD - FISH_UP, 2)},
        {'sprite_set': 'fish_up', 'seconds': FISH_UP},       # the crank on the hook, out of the door (round 22)
        {'sprite_set': 'crank', 'seconds': FISH_HOLD, 'sound': 'audio/chain.mp3',
         'effects': [ADD('winding_crank'), SF('crank_found'), SCORE('crank', 1)]}]}

DEED_HOLD = 1.4   # polish round 2: a reach lasts as long as the deed, then the line goes on with him turned to us
def REACH(facing, deed, then=(), seconds=1.0, sound=None, with_line=False, sets=('reach', 'reach')):
    """His hands forward on the thing (his `reach` frame, where he stands); `deed` lands as they get there: the reach is
    one still frame, so it is held a beat first and the deed is on a second step (an at_frame on a still sheet lands at
    once, and the thing was gone as his arm came up; Dec 22 2026, the pickups lint). `sets`: the two steps' frames, so
    the thing is in his hands before it lands, or after he takes it (reach_kipper, reach_low_matches ...)."""
    hold = round(min(seconds * 0.45, 0.6), 2)
    st = [{'sprite_set': sets[0], 'seconds': hold}, {'sprite_set': sets[1], 'seconds': round(seconds - hold, 2)}]
    if sound:
        st[0]['sound'] = sound
    if deed:
        st[1]['effects'] = list(deed)
    e = {'type': 'play_pose', 'steps': st, 'facing': facing}
    if with_line:                  # held for the line said beside it (round 22: his hands went back before the words)
        e['ends_with_line'] = True
    if then:
        e['then'] = list(then)
    return e

# the cat comes down: Amos steps back from the dish, then Commodore leaps from the box to it (move_object) and lands
# with a thump on the voiced line
THUMB_BOOK = ("I take it down and thumb it. The Board sent it uncut, the leaves still folded shut. Nobody's read it, "
              "me included. But near the front one fold has been slit and pasted shut again, over something flat and "
              "hard. I'd want a blade to open it clean.")
COLD_KIPPER = ("I hold it over his dish and wait. He opens one eye, smells cold herring, and shuts it again. On "
               "the Mary Pell the cook warmed his.")
FONT_FULL = "The font takes the whole can and asks for nothing more."
CAT_AT, CAT_EATS = U2(319, 180), U2(167, 214)   # eating: his head down in the dish (polish round 1: at x 172 it
                                                # rested beside the kipper)   # his bottom mid-lid (the lid reads 172-184), not on its back edge
# Round 24 (the panel: impatient clicks broke it, a Look answered over the leap, a Hand walked him off mid-kneel): the
# kneel, the step back, the leap and the landing are one locked moment, each beat timed to the one before it (the
# kneel's 1.4 s, the step's 1.0 s, the leap's 1.0 s), so every pause between them holds the clicks too
CAT_KNEEL, CAT_STEP, CAT_FLIGHT = 1.4, 1.0, 1.0
CAT_LEAP_AT = 0.5                                # the leap starts halfway through his step back
CAT_MOMENT = SEQ(
    BEAT(KNEEL('kneel_dish', CAT_KNEEL, [SHOW('kipper_in_dish')])),
    # he ends the step facing the dish, watching the leap (polish round 2: he stood front-on to us under it)
    # polish round 3 (the reviewer: he popped to the spot and stood to camera a second and a half before the cat
    # moved): a real step back from the dish, still facing it (route_facing), so he watches the leap side on
    # polish round 4 (the reviewer: walking right with his face and stride to the left read as a moonwalk): he walks
    # the step facing the way he goes, then turns back to watch the leap
    BEAT(TRAVERSE([DISH_SPOT[:2], CAT_STEP_BACK], CAT_STEP, 'walk', facing='right', route_facing='right',
                  then=[SET_CHAR(facing='left')]), wait=CAT_KNEEL),
    # up off the box, over the height of his cap (his cap's top about y 365 standing at CAT_STEP_BACK), and down to
    # the dish left of him (polish round 1: the old path ran through his shoulders); since polish round 3 the cat goes
    # as he steps back, not a beat after he has stopped
    BEAT(HIDE('cat'), SHOW('cat_leap'),
         # polish round 4 (the reviewer: at x 425 the old arc ran through the lit reading lamp's chimney, its box
         # 404-444 x 283-407): up off the box and over the lamp, his feet about 45 units above the chimney's top,
         # coming down left of it (his 102-unit-wide sheet clear of the box), clear of the glass
         # polish round 7 (the reviewer: the arc peaked at the bookshelf, about 190 units over his head, a flying
         # cat): a cat's hop, just over his cap (its top about 365 here) and down past the lamp's foot to the dish
         MOVE_OBJ('cat_leap', [(590, 388), (528, 350), (468, 392), (404, 470), CAT_EATS], CAT_FLIGHT, hide_at_end=True,
                  fade_out=0.05),
         # first-room panel round 5 (the Designer, Director and Polish Lead: said from the thump, the caption was still
         # up about landing while he was already eating): the line starts on the jump, so "hits the floor" (about
         # 1.5 s into the 4.5 s take) falls on the landing and only "like a dropped sea bag" runs on over the dish
         SAY(CAT_JUMPS, 'cat_jumps', lock=True),
         wait=CAT_LEAP_AT),
    BEAT(SHOW('cat_eating'), *SFX('cat_thump'), wait=CAT_FLIGHT - 0.1),
    in_view=False, locked=True)

# Commodore answers on screen, not only in words (owner, Dec 21 2026: "what the words say, the screen shows"; Follow
# the Water's capuchin is the model). Each reaction is a hidden prop in his place (build_reactions.py's sheet: 0 shut,
# 1 an ear back, 2 one eye open, 3 a sniff, 4 ears flat, 5 ears flat and an eye open, 6 squashed heavier), shown for a
# pose with the loaf hidden (play_pose `also`/`instead_of`): presentation only, nothing the soft-lock search reads.
# Each sequence runs at 4 frames a second and is timed to its line's words (the recorded clip's length in comments).
CAT_REACT = {
    # 'Commodore. Shift.' One ear moves (5.1 s): the ear flicks twice on "One ear moves", nothing else of him stirs
    'cat_ear': [0] * 6 + [1, 0, 1, 1, 0, 1] + [0] * 4,
    # I hold it over his dish and wait. He opens one eye, smells cold herring, and shuts it again (9.6 s): the puzzle's
    # clue, so the player sees him refuse a cold one
    'cat_sniff': [0] * 14 + [2, 2, 2, 3, 2, 3, 2, 3] + [2, 2, 2] + [0] * 4,
    # He growls before my hand gets there (4.9 s): ears flat at once, then one eye open on the hand
    'cat_growl': [4, 4, 5, 5, 5, 5, 5, 4, 4],
    # I put a hand under him to shift him. He becomes heavier (5.0 s): a pixel flatter and wider on "heavier"
    'cat_heavy': [0] * 7 + [6] * 7,
    # He won't take it from a hand (5.8 s): one eye on the kipper, ears back, the eye shut on it again
    'cat_snub': [2, 2, 2, 5, 5, 5, 5, 4, 4, 0, 0],
    # any other item held out to him: one eye opens on it, holds, and shuts (a glare)
    'cat_glare': [0, 2, 2, 2, 2, 2, 0],
    # ...from the wick box comes a long, interested rumble (the kipper warming, 9.1 s; first-room panel round 2, the
    # Designer: told while he stayed a still loaf): played from "interested" (a mark in the take), an ear back twice,
    # then one eye open on the smell, shut again before Amos takes the kipper back up
    'cat_rumble': [1, 0, 1, 2, 2, 2, 0],
}
def CAT_SEEN(react, hero=None, hero_seconds=None):
    """Commodore's `react` played in his place; `hero` a pose object Amos holds meanwhile (kneeling at the box or the
    dish), else Amos stays drawn where he stands. `hero_seconds` from clip_seconds: held for the line beside it, so a
    skip of that line ends it (ends_with_line, round 20)."""
    secs = len(CAT_REACT[react]) / 4
    if hero:
        e = play_pose(steps=[(hero, hero_seconds or secs)], also=[react], instead_of=['cat'])
        if hero_seconds:
            e['ends_with_line'] = True
        return e
    return play_pose(steps=[(react, secs)], instead_of=['cat'], hide_player=False)
def TO_TAP(then):
    """The tap's deeds (the padlock, the can filled) kneel at TAP_SPOT: he walks on there from BARREL_SPOT first."""
    return TRAVERSE([TAP_SPOT], None, 'walk', from_here=True, facing='right', then=list(then))
NO_HAND = "He won't take it from a hand. Ship's cat: he eats from his dish, or he doesn't eat."
CAT_SCISSORS = "One eye, and his ears flat. He knows what scissors are for, and he's decided it isn't him."
def CAT_OFFERED():
    """The kipper held out to Commodore at BOX_SPOT, in both fists at his chest (his `reach_kipper` frame, the plate's
    pickup) for the whole line, Commodore's snub on the loaf, then a step back to CAT_SPOT, as the Hand does
    (first-room confirmation panel, Dec 27 2026: said standing mid-room, hands at his sides)."""
    e = {'type': 'play_pose', 'facing': 'right', 'ends_with_line': True, 'also': ['cat_snub'], 'instead_of': ['cat'],
         'steps': [{'sprite_set': 'reach_kipper', 'seconds': clip_seconds(NO_HAND)}],
         'then': [TRAVERSE([CAT_SPOT], None, 'walk', from_here=True, facing='right', then=[SET_CHAR(facing='right')])]}
    return [TRAVERSE([BOX_SPOT[:2]], None, 'walk', from_here=True, facing='right', then=[e, SAY(NO_HAND)])]
def CAT_REACHED(react):
    """His reach at the cat from BOX_SPOT, Commodore's `react`, then a step back to CAT_SPOT (first-room panel round 3,
    the Director: left at BOX_SPOT his coat hid the cat's head for whatever came next)."""
    e = CAT_SEEN(react, 'kneel_reach')
    e['then'] = [TRAVERSE([CAT_SPOT], None, 'walk', from_here=True, facing='right', then=[SET_CHAR(facing='right')])]
    return e

# ── the deaths (owner, Dec 17 2026: King's Quest V danger, every one fair): each is said or seen first, the first
# careless try only warns (a flag), the second is the card, played on him where he stands. Unvoiced.
# Round 24 (the panel: "I throw the sash up", "I top up the little lamp", "I tip the can" and "I lean out over the
# rail" each played over him standing to camera, often away from what he named; Regulation Fifteen cut to its card
# half a second after the try with no strike; the warnings were words only): every warning and every death is played
# on him where he stands, facing the thing, for its whole line (his own sets: the reach, the can tipped, the match
# struck, his fists on the rail), with the fire or the sea the words name (view.particles on a flag the death sets).
# Flames in whole game pixels (polish round 9: one translucent colour of overlapping puffs read as soft bokeh):
# three solid puff emitters (`solid`: full opacity, no fades) drawn in turn, a deep orange rim over the whole `outer` region, an orange body and a
# pale yellow core over the `inner` one, each smaller than the last, so every flame is stepped rim, body, core.
FLAME_COLOURS = ([214, 74, 20], [255, 146, 36], [255, 230, 140])
def FLAME(outer, inner, flag, small=False, speed=48):
    big = [[9, 15], [7, 11], [4, 7]] if small else [[12, 20], [9, 14], [5, 8]]
    counts = [26, 20, 14] if small else [40, 28, 18]
    regions = [outer, inner, inner]
    return [{'kind': 'drift', 'region': dict(r), 'count': n, 'angle': -90, 'spread': 14 - 4 * i,
             'speed': speed - 6 * i, 'sway': 4 - i, 'period': [0.5 - 0.05 * i, 0.9 - 0.1 * i], 'size': sz,
             'shape': 'puff', 'solid': True, 'opacity': 1, 'color': list(c), 'layer': 'front', 'when': [F(flag)]}
            for i, (r, n, sz, c) in enumerate(zip(regions, counts, big, FLAME_COLOURS))]
def TOLD(sprite_set, line, facing, lock=False):
    """A warning or a deadly try shown, not told: `sprite_set` held on him for the whole `line` (ends with it)."""
    return [POSE(sprite_set, clip_seconds(line), facing=facing, with_line=True), SAY(line, lock=lock)]
MARK = voicekit.marks(os.path.join(SCN, 'audio', 'voice'))
def BLAST(title, reason, line=None, pose=None, facing=None, fire=None, deeds=(), pose_after=None):
    """Kerosene going up: what he does (his `pose` held for his `line`, or a struck match for a beat), then the flash,
    the boom and the flames (`fire`: the flag the room's flames show on) as the blast throws him down (keeper_blast,
    held on its last frame under the card). `deeds`: (mark, effects) pairs, each run that far into his line's
    recording (audio/voice/marks.json): the drip, the flare the words name, shown as they are said.
    Polish round 7 (the reviewer: he held the line's pose 6.4 s, then stood calm at idle about a second before the
    blast, because the blast waited 7.3 s for the line in a later beat): the blast is the line pose's own `then`, so
    he goes straight from the pose into it, never through his idle.
    `pose_after`: (mark, sprite_set): the line's pose turns to this set that far into the recording (the can held
    tipped, then the oil running as he says "runs down"; polish round 8)."""
    boom = POSE('blast', 1.2, sound='audio/boom.mp3' if have('audio/boom.mp3') else None,
                effects=[CUE('flash', seconds=0.7, color=[255, 168, 72]), CUE('shake', shake=7, seconds=0.9),
                         *([SF(fire)] if fire else [])],
                then=[DIE(title, reason)])
    if not line:
        return SEQ(BEAT(POSE(pose, 0.9, facing=facing, then=[boom])), in_view=False, locked=True) if pose else boom
    said = SAY(line, lock=True)
    if not pose:
        return SEQ(BEAT(said), after_line(said, boom), in_view=False)
    held = POSE(pose, clip_seconds(line), facing=facing, with_line=True, then=[boom])
    if pose_after:
        clip = os.path.splitext(os.path.basename(VOICES[line]))[0] if line in VOICES else None
        t = MARK(clip, pose_after[0]) if clip else None
        if t is not None and 0 < t < clip_seconds(line):
            held['steps'] = [{'sprite_set': pose, 'seconds': round(t, 1)},
                             {'sprite_set': pose_after[1], 'seconds': round(clip_seconds(line) - round(t, 1), 1)}]
    return SEQ(BEAT(held, said), *DEEDS(line, deeds), in_view=False)
def DEEDS(line, deeds):
    """Beats that land at marks in `line`'s recording: (mark, [effects]) in order. The first is timed from the line's
    own clip (at_voice); each later one waits the gap between its mark and the one before."""
    clip = os.path.splitext(os.path.basename(VOICES[line]))[0] if line in VOICES else None
    out, last = [], None
    for mark, effects in deeds:
        t = MARK(clip, mark) if clip else None
        if t is None:
            continue
        out.append(BEAT(*effects, at_voice=t) if last is None else BEAT(*effects, wait=round(t - last, 2)))
        last = t
    return out
def WARNED(flag, warn, death, verb='use_item', item=None, pose=None, facing=None, step_to=None, shown=(), deeds=()):
    """A warning on the first try, the death on the second. `step_to`: a spot he steps to first (from where the
    thing's stand spot left him, which serves its other uses), facing `facing`, so the pose lands on the thing.
    `shown`: effects as the warning starts; `deeds`: (mark, effects) landing at marks in the warning's recording
    (DEEDS), so what the words say happens is seen as it is said."""
    mk = (lambda then, when: U(item, then, when)) if verb == 'use_item' else (lambda then, when: I(verb, then, when))
    said = TOLD(pose, warn, facing) if pose else [SAY(warn)]
    if deeds and warn in VOICES:
        said = [*shown, SEQ(BEAT(*said), *DEEDS(warn, deeds), in_view=False)]
    death = death if isinstance(death, list) else [death]
    if step_to:
        go = lambda then: [TRAVERSE([step_to], None, 'walk', from_here=True, facing=facing, then=then)]
        said, death = go(said), go(death)
    return [mk([SF(flag), *said], [NF(flag)]), mk(death, [F(flag)])]
# Regulation Fifteen: a match struck near the oil (at the tap, facing the butt: the match half out of the box, then struck)
FIRE = WARNED('fire_warned', "I have the match half out of the box before I remember. Six feet, Amos. It's stenciled "
              "right there on the butt. The match is for the lamp, up top.",
              BLAST("Regulation Fifteen", "You struck a match to see the oil better. You saw it very well, for about a "
                    "second. In Portland, Haskell slept on, proved right.", pose='strike', facing='right',
                    fire='butt_blaze'), item='dry_matches', pose='reach', facing='right')
# the can over the stove (from beside the stove, where he stands the matches on it: the spout over its top)
# polish round 8 (the reviewer: the `pour` set held the can level at the stove's front corner, the spout below the top's
# edge): the can tipped over the top's right end in his fists (build_clockwork.py keeper_pour_stove*, drawn from this
# spot), held for the warning, the oil running from "runs down" in the death
STOVE_OIL = WARNED('stove_oil_warned', "I have the can over the stove top before my arm stops me. Kerosene on hot "
                   "iron. That's a bonfire with a lighthouse round it.",
                   BLAST("Flash Point", "You warmed the oil to make it burn better. It burned better. Kerosene and a hot "
                         "stove don't mix: the can goes up the stairs, cold.",
                         "I tip the can to warm the oil a little. A little runs down the side and finds the iron.",
                         pose='pour_stove_held', facing='left', fire='stove_blaze',
                         deeds=[('runs down', [SF('stove_drip')]), ('finds the iron', [SF('stove_flare')])],
                         pose_after=('runs down', 'pour_stove')),
                   item='oil_can_full', pose='pour_stove_held', facing='left')
# the can over the reading lamp's font, from LAMP_POUR_SPOT (right of the table's lamp, on the floor's back edge: the
# reading lamp's stand spot). Polish round 8 (the reviewer: Topped Up was the empty-handed reach at (486, 614), no can
# anywhere): the full can tipped over the font in his fists (build_clockwork.py keeper_pour_lamp*, drawn from this
# spot), held for the warning and pouring in the death
LAMP_POUR_SPOT = tuple(CW['lamp_pour_spot'])
LAMP_OIL = WARNED('lamp_oil_warned', "I have the cap off before I see the flame under my hand. Filling a lit lamp: "
                  "that's how keepers' widows get their pensions.",
                  BLAST("Topped Up", "Never fill a lamp that's burning. The Board's book says so on page nine, "
                        "and you never cut page nine either. The full can is for the lamp up top.",
                        "I top up the little lamp while it burns. The kerosene finds the flame first.",
                        pose='pour_lamp', facing='left', fire='reading_lamp_blaze',
                        deeds=[('finds the flame', [SF('lamp_flare')])]),
                  item='oil_can_full', pose='pour_lamp_held', facing='left')
# the window: his hands up on the sash from WINDOW_SPOT; the sea comes in through it on the line (`sash_open`)
SASH = SAY("I throw the sash up to hail her. The gale tears it out of my hands, and the next sea comes in through "
           "it, green and solid.", lock=True)
WINDOW_GALE = WARNED('window_warned', "I get the sash up an inch and the gale nearly takes it out of my hands. Spray "
                     "comes across the floor like thrown gravel. I slam it shut. All the way open, in this, and the "
                     "next sea comes in with it.",
                     # polish round 7 (the reviewer: the window never opened, no sea came in, and he stood at
                     # idle a second before the throw): the sash flies up on "tears it out" (build_deeds.py's
                     # prop_sash_up), the sea bursts in on "the next sea", and the throw is the pose's own `then`
                     SEQ(BEAT(POSE('reach_up', clip_seconds(SASH['text']), facing='left', with_line=True,
                                   then=[POSE('blast', 1.2, effects=[CUE('flash', seconds=0.9, color=[200, 230, 240])],
                                              then=[DIE("Nor'easter", "Nineteen years on this rock, and you opened a "
                                                        "window to a November sea. Nobody out there could have heard "
                                                        "you anyway. Light the lamp up top: that's how a keeper "
                                                        "shouts.")])]), SASH),
                         *DEEDS(SASH['text'], [('tears it out', [SF('sash_open'), CUE('shake', shake=9, seconds=1.2),
                                                                 *SFX('intro_thunder')]),
                                               ('the next sea', [SF('sea_in'), CUE('shake', shake=6, seconds=0.8)])]),
                         in_view=False),
                     verb='hand', pose='reach_up', facing='left',
                     # first-room panel round 2 (the Director: the line told of spray and a slam over a reach with no
                     # sash and no spray): the lower sash lifted an inch as he reaches (build_deeds.py prop_sash_ajar),
                     # the gale's spray through the gap from "Spray comes", the sash banged down on "shut"
                     shown=[SF('sash_ajar')],
                     deeds=[('Spray comes', [SF('window_spray')]),
                            ('shut', [SF('sash_ajar', 'false'), SF('window_spray', 'false'), *SFX('sash_slam'),
                                      CUE('shake', shake=3, seconds=0.3)])])
# the gallery: the iron walkway round the lantern, in a full gale. The rail is waist-high and wet.
GALLERY_WARNING = ("I get both hands on the rail and the wind leans on me like a drunk. Waist-high, wet iron, and "
                   "nothing past it but the ledge. Waving won't turn her. The light will.")
LEAN = SAY("I lean out over the rail to wave her off. The wind takes my cap, then my footing.", lock=True)
# Polish round 7 (the reviewer: "I lean out over the rail to wave her off. The wind takes my cap, then my footing."
# played over him upright with his hands clasped, the cap on to the card, and a calm idle a second before the stagger):
# he leans out waving (build_rail.py), the cap goes on "takes my cap" (his capless frames, the cap blown back over the
# lantern by move_object), and on "then my footing" he topples head first over the rail, held there under the card.
CAP_FROM = (RAIL_GRIP[0] - 20, RAIL_GRIP[1] - 220)   # his cap over his leaning head, bottom-centre
def _gallery_death():
    t_cap = MARK('amos_276', 'takes my cap') if LEAN['text'] in VOICES else 2.0
    t_foot = MARK('amos_276', 'then my footing') if LEAN['text'] in VOICES else 3.0
    topple = {'sprite_set': 'rail_topple', 'seconds': 1.2, 'effects': [CUE('shake', shake=8, seconds=1.0)]}
    pose = {'type': 'play_pose', 'facing': 'right', 'ends_with_line': True, 'steps': [
        {'sprite_set': 'rail_wave', 'seconds': t_cap},
        {'sprite_set': 'rail_capless', 'seconds': round(t_foot - t_cap, 2),
         'effects': [SHOW('cap_blown'), MOVE_OBJ('cap_blown', [CAP_FROM, (CAP_FROM[0] - 70, CAP_FROM[1] - 90),
                                                              (CAP_FROM[0] - 190, CAP_FROM[1] - 170),
                                                              (CAP_FROM[0] - 330, CAP_FROM[1] - 210)], 1.3,
                                                 hide_at_end=True, fade_out=0.2)]},
        topple],
        'then': [CUE('flash', seconds=0.9, color=[200, 230, 240]), DIE("Over the Rail", "A keeper on the gallery in a nor'easter is a weathervane with "
                     "opinions. The light was behind you the whole time, and it was out.")]}
    return SEQ(BEAT(pose, LEAN, *SFX('intro_thunder')), in_view=False)
GALLERY_DEATH = _gallery_death()

# the clockwork puzzle's things, drawn in code (build_clockwork.py): each sheet's sidecar says where it stands
def AT(name, **kw):
    blk, pos = sheet(f'sprites/{name}.png', root=R, at=True)
    return {**blk, 'pass_through': True, 'filter': 'none', 'edge_ok': ['left', 'right', 'top', 'bottom'], **kw}, pos
CLOCK_SHEET, CLOCK_AT = AT('prop_clockwork')
CLOCK_LIT_SHEET, _ = AT('prop_clockwork_lit')
TUBE_SHEET, TUBE_AT = AT('prop_weight_tube')
_, HOOK_AT = AT('prop_lantern_hook')
HOOK_LIT_SHEET, HOOK_LIT_AT = AT('prop_lantern_hook_lit')
_, TWINE_AT = AT('prop_twine')
BOOKS_SHEET, BOOKS_AT = AT('prop_shelf_books')
GAP_SHEET, GAP_AT = AT('prop_book_gap')         # the shelf's dark back where the green book stands (polish round 6)
HOOK_LOOK = "My lantern hook. An iron S on a nail, bent like a fish hook."
HOOK_TAKE = "Off its nail. A good hook, with nothing to hang from it."
TWINE_LOOK = "The twine the chimneys came tied in, hung on a nail."
TWINE_TAKE = "Ten feet of tarred twine. A sailor always finds a use."
LINE_MADE = "Twine on the hook, a clinch knot. A hook and line, like a boy off the wharf."
TUBE_LOOK = ("The weight tube. The clock's weight rides down it on its chain all night. There's a little door in "
             "it.")
TUBE_OPENS = "I open the little door. A long way down, on top of the weight, a glint. The crank."
CRANK_DOWN = "The crank's down on the weight, four feet past my arm."
UNLOCKED = "The key turns. The padlock drops open. Haskell would be appalled."
MARK = MARK
FISHED = "Down the tube, a feel for it, and up she comes, slow. The winding crank."
FISHING = fishing()
CRANK_LOOK = "The winding crank, cold from the tube and smelling of chain oil."
WSHELF_LOOK = "The watch shelf by the fog desk: the light list, an almanac, and the Board's green Instructions."

# taking the dry matches off the stove (the matchbox's Hand, or the stove's once they are dry)
# held through his line (polish round 1: turned to us at the stove, its curved leg read as a horn in his hand)
DRY_MATCHES = "Dry matches. One strike's all I'll need, and I've got a dozen."
TAKE_MATCHES = [SCORE('matches', 3),
                REACH('left', [ADD('dry_matches'), SF('matches_taken'), HIDE('matches_prop'), HIDE('matches_spot')],
                      seconds=DEED_HOLD, sets=('reach_low', 'reach_low_dry')), SAY(DRY_MATCHES)]
# Dec 22 2026 (a pickup is seen taken): he reaches for each from a spot on the floor that puts his reaching hands
# on it (reach_spot, clockwork.json's measured hand); the stove's floor stops at its flank, so the matchbox stands at
# the top's right end, where his hand gets to, not by the front lid
MATCHBOX_AT = U2(106, 171)       # flat on the stove top's right end, set back from its front edge and in from the
                                 # corner, wholly on the iron (round 21, the owner: at (108, 174) it hung off the
                                 # top's front right corner); his hand lands on its right half, 2 px in from its
                                 # centre, since the floor stops at the stove's flank
MATCHES_WONDER = "Those matches ought to be dry by now. I'd best go down and look."
# polish round 2: from his leant-over-the-top reach (`reach_low`, build_clockwork.py: clockwork.json's reach_low_dx/dy
# ahead of and above his feet), his fingertips on the matchbox's right end from x 304, where the stove's curved leg is
# clear of his hand as he turns to us (at x 276, and still at 292, it sat under it, a grey boot)
LOW_DX, LOW_DY = CW['reach_low_dx'], CW['reach_low_dy']
MATCHES_SPOT = (MATCHBOX_AT[0] + 8 + LOW_DX, MATCHBOX_AT[1] - 6 + LOW_DY)
assert list(MATCHES_SPOT) == CW['stove_pour_spot'], (MATCHES_SPOT, CW['stove_pour_spot'])   # Flash Point's can
# the bare touch (Hand with nothing on the stove): his reach_low hands (LOW_DX ahead, LOW_DY up) on the top's front right,
# about (208, 464), from a spot 21 units down and left of MATCHES_SPOT, on the floor's foot by the stove's flank
STOVE_TOUCH = (292, 683)
SCISSORS_AT = U2(203.5, 159)     # lying flat on the tabletop, left of the reading lamp (the table's top: y 148-160)
SCISSORS_SPOT = reach_spot((SCISSORS_AT[0] + 11, SCISSORS_AT[1] - 4), 'right')
PLATE_SPOT = reach_spot((KEEPER['plate_box'][0] * 2 + 52, KEEPER['plate_box'][1] * 8 / 3 + 22), 'right')   # the kipper
# the kipper warming on the stove top, left of where the matchbox dries (polish round 1: it warmed with nothing on the
# stove and no hand near it): laid there with his reach, steam off it while it spits, taken back up warm
KIPPER_STOVE_AT = U2(93, 171)    # flat on the back hot plate (its ring x 77-101, rows 166-172), left of the matchbox
                                 # (x 100-112) so both can be on the iron at once; polish round 6 (the reviewer: at
                                 # (102, 172) the slanted dish kipper stood on its tail at the top's back edge)
WARMING = "I lay the kipper on the stove top till it spits. The smell fills the room, and from the wick box comes a long, interested rumble."
HOT_STOVE = "Hot. I knew it was hot. I touched it anyway."
STAND_MATCHES = "I stand the matchbox on the stove top. A quarter of a minute on that iron and they'll strike."
def WARM_KIPPER():
    # polish round 2: the kipper in his hands, laid on the top, his hands warming over it by the iron while it spits
    # (on the stove top, not raised in the air), then taken back up in them
    # polish round 3 (the reviewer: his hand hovered over it the whole 9.5 s line, so it read as held): laid down in
    # DEED_HOLD, he turns to us for the line while it spits (steam and spatter, the stove's particles), and takes it
    # back up once the line is said; one locked moment, so a click skips the line and he takes it up then
    rumble = [BEAT(CAT_SEEN('cat_rumble'), at_voice=MARK('amos_077', 'interested rumble'))] if WARMING in VOICES else []
    return [SEQ(BEAT(REACH('left', [SHOW('kipper_on_stove'), SF('kipper_warming'), *SFX('hiss')],
                           seconds=DEED_HOLD, sets=('reach_low_kipper', 'reach_low')), SAY(WARMING)),
                *rumble,
                BEAT(REACH('left', [HIDE('kipper_on_stove'), SF('kipper_warming', 'false'),
                                    {'type': 'transform_item', 'item': 'kipper', 'into': 'warm_kipper'},
                                    SF('kipper_warm')], seconds=0.9, sets=('reach_low', 'reach_low_kipper'),
                           sound='audio/cat_grumble.mp3' if have('audio/cat_grumble.mp3') else None),
                     after_voice=True, wait=0.3),
                in_view=False, locked=True)]

# ── the keeper's room ────────────────────────────────────────────────────────────────────────────────────────────
down = [
    obj('window', 'Window', 'The window over the sea.', *U2(126, 63), 88, 213, [
        I('look', SAY("She's in the broken water now, white all round her. One more sea.", **TOP), [F('schooner_4'), NF('lamp_lit')]),
        I('look', SAY("I can count her sails now. She can't see the rock under her, and she can't see me.", **TOP),
          [F('schooner_3')]),
        I('look', SAY("Nearer, and rolling hard. Somebody's brother is on that deck. Mine sailed the Mary Pell past "
                      "this ledge for twenty years.", **TOP), [F('schooner_2')]),
        I('look', SAY("Nearer now. Her lantern's a hand lower on the glass than it was. She hasn't seen the ledge.", **TOP),
          [F('schooner_1')]),
        I('look', SAY("She's still coming. A schooner's lantern, past the ledge, holding course for my light. "
                      "From out there this tower is a rock with no light on it, same as the ledge.", **TOP)),
        *WINDOW_GALE,
        I('talk', SAY("I could shout. She'd hear the sea and nothing else.")),
    ], walk_to=(*WINDOW_SPOT, 'left'), look_range=60),
    obj('stove', 'Stove', 'The cast-iron stove.', *U2(26, 160), 184, 250, [
        I('look', SAY("The stove. Still hot, and it'll stay hot till morning. It's the one thing in here that has "
                      "never let me down.")),
        I('talk', SAY("Keep it up. You and the cat are the only two in this tower who earn your keep.")),
        I('hand', SAY("Not yet. They're still steaming."), [F('matches_drying'), NF('matches_dry')]),
        I('hand', TAKE_MATCHES, [F('matches_dry'), NHAS('dry_matches'), NF('matches_taken')]),
        # first-room panel round 4 (the Director): "I touched it anyway" said with his hands held out over the iron, as
        # if warming them; now a touch (the hiss of a fingertip on hot iron) and a snatch back, the pose ending on idle
        # first-room panel round 5 (the Polish Lead: from MATCHES_SPOT, where his hands meet the matchbox at the top's
        # back right end, the touch stopped in the air right of the iron): a half step in to STOVE_TOUCH first, so his
        # `reach_low` fingertips land on the top's front right, a few game pixels in from its edge
        I('hand', [TRAVERSE([STOVE_TOUCH], None, 'walk', from_here=True, facing='left', then=[
            {'type': 'play_pose', 'facing': 'left', 'steps': [
                {'sprite_set': 'reach_low', 'seconds': 0.45,
                 **({'sound': 'audio/hiss.mp3'} if have('audio/hiss.mp3') else {})},
                {'sprite_set': 'idle', 'seconds': 0.45}]},
            SAY(HOT_STOVE)])]),
        U('wet_matches', [REACH('left', [REM('wet_matches'), SHOW('matches_wet_prop'), SHOW('matches_spot')],
                                seconds=DEED_HOLD, sets=('reach_low_matches', 'reach_low'),
                                # dry wherever he is; he sees it only in the room (round 21, the owner: he announced
                                # it from upstairs): elsewhere he wonders, and goes to look
                                # (the 14 s counted from the click: the pose holds for his line first)
                                then=[DELAY(round(15.0 - DEED_HOLD, 1), [SF('matches_dry'), HIDE('matches_wet_prop'), SHOW('matches_prop'),
                                            IF([INV('room')], [*SFX('hiss'),
                                                               SAY("The matchbox on the stove has stopped steaming.")],
                                               [SAY(MATCHES_WONDER)])])]),
                          SF('matches_drying'), SAY(STAND_MATCHES)]),
        U('warm_kipper', SAY("It's warm. Any warmer and it's his breakfast too.")),
        # warmed, it is another thing in his pocket (owner, Dec 20 2026): the item itself changes, in the same slot,
        # so the Items strip shows what he did; `kipper_warm` stays for the hints
        U('kipper', WARM_KIPPER()),
        *STOVE_OIL,
        U('lamp_wick', SAY("A wick on a hot stove is a short wick.")),
        U('dry_matches', SAY("They're dry. Back on the stove they'd only light themselves.")),
    ], walk_to=(*MATCHES_SPOT, 'left')),
    obj('dish', "Cat's Dish", "Commodore's tin dish.", *U2(140, 200), 54, 40, [
        I('look', SAY("Commodore's dish. Licked clean, then licked again on principle."), [cat_on_box]),
        I('look', SAY("Commodore, eating my supper with his eyes shut.")),
        I('hand', SAY("Empty. He'll want something in it before he takes an interest."), [cat_on_box]),
        I('hand', SAY("Leave him be. A cat over his dinner bites.")),
        I('talk', SAY(OWN_TALK['dish'])),
        # kneeling at the dish with the kipper for the whole line (round 19: he said it standing, hands empty)
        U('kipper', [*SFX('cat_grumble'), CAT_SEEN('cat_sniff', 'kneel_dish_hold', clip_seconds(COLD_KIPPER)),
                     SAY(COLD_KIPPER)]),
        U('warm_kipper', [REM('warm_kipper'), SF('cat_fed'), SCORE('cat', 2),
                     CAT_MOMENT]),
    ], walk_to=(*DISH_SPOT, 'left')),
    obj('table', 'Table', 'The keeper’s table.', *U2(186, 148), 228, 176, [
        I('look', SAY("My table. Lamp, letter, ink and supper, and my wick scissors, where I trimmed the reading "
                      "lamp before I nodded off."), [NF('scissors_taken')]),
        I('look', SAY("My table. Lamp, letter, ink and supper.")),
        I('hand', SAY("Oak, from a wreck that came ashore in '74. It's held my elbows longer than she held a crew.")),
        I('talk', SAY(TABLE_TALK)),
        I('move', SAY("It's stood in that spot since '74. So has the dent.")),
    ], walk_to=(480, 640, 'up')),
    obj('reading_lamp', 'Reading Lamp', 'The little reading lamp.', *U2(202, 106), 40, 124, [
        I('look', SAY("My reading lamp. Same kerosene as the big light, a thousandth of the flame. The lamp up top "
                      "drinks a gallon a night.", **LOW)),
        I('hand', SAY("It's the only light down here. It stays where it is.")),
        I('talk', SAY(OWN_TALK['reading_lamp'])),
        U('dry_matches', SAY("It's lit already. The one up top isn't.")),
        *LAMP_OIL,
    ], walk_to=(*LAMP_POUR_SPOT, 'left')),
    obj('ledger', 'Letter', 'An unfinished letter to the Lighthouse Board.', *U2(219, 146), 68, 32, [
        I('look', SAY("My letter to the Board. A new paragraph about Haskell is writing itself, and it's the best "
                      "thing I've written since March."), [F('key_found')]),
        I('look', ASIDE("My letter to the Board. 'Sirs. The roof leaks onto my coat. The oil is padlocked. Your "
                        "Inspector Haskell...' That's where I fell asleep. The ink dried on 'Haskell'.", 'b_letter')),
        I('hand', SAY("I'll finish it in the morning. If there's a morning worth reporting.")),
        I('talk', SAY(OWN_TALK['ledger'])),
    ], walk_to=(476, 640, 'up')),
    obj('plate', 'Supper Plate', 'The supper plate.', *U2(254, 142), 74, 46, [
        I('look', SAY("My supper. A kippered herring, cold. Commodore has been watching it since six o'clock."),
          [NF('kipper_taken')]),
        I('look', SAY("An empty plate and a smell of herring. Commodore's two favorite things.")),
        # his hands on the kipper as it leaves the plate (polish round 1: it vanished behind him, nothing moving)
        I('hand', [REACH('right', [ADD('kipper'), SF('kipper_taken'), SHOW('plate_empty')],
                         [SAY("I take the kipper. Supper can wait. The ship can't.")], sets=('reach', 'reach_kipper'))], [NF('kipper_taken')]),
        I('hand', SAY("Nothing left on it but the smell.")),
        I('talk', SAY(PLATE_TALK), [NF('kipper_taken')]),
    ], walk_to=(*PLATE_SPOT, 'right')),
    obj('notice', 'Notice', "Inspector Haskell's notice.", *U2(277, 101), 54, 88, [
        # read in two lines, cut at the pause in its one take (first-room panel, Dec 27 2026, the Polish Lead: the whole
        # notice in one box filled a third of a phone's screen); the words as recorded (voice_takes.json amos_122a/b)
        I('look', [SF('read_notice'), SCORE('notice', 2),
                   SEQ(BEAT(NOTICE_A), after_line(NOTICE_A, NOTICE_B, gap=0.25))]),
        I('hand', SAY("He nailed it up himself. It's the only nail in this house he's ever driven.")),
        I('talk', SAY(NOTICE_TALK)),
    # first-room panel round 3 (the Director: from (580, 640), or from the wick box's old spot within its look range,
    # his cap stood over the notice's lower corner): read from left of it, his cap clear of the paper and of the
    # reading lamp's chimney (x 404-444)
    ], walk_to=(500, 640, 'up')),
    obj('shelf', 'Shelf', 'The bookshelf.', *U2(252, 56), 116, 120, [
        # the green Instructions live upstairs now (owner, Dec 21 2026: the meaningful book on the watch room's shelf)
        I('look', ASIDE("Tide tables, a Bible, the Coast Pilot, a book about whales I've read eleven times. The "
                        "Instructions are up on the watch shelf.", 'b_whales', **LOW)),
        I('hand', SAY("Nothing up there is going to fill a lamp.")),
        I('talk', SAY(OWN_TALK['shelf'])),
    ], walk_to=(560, 640, 'up')),
    obj('scissors', 'Wick Scissors', 'My wick scissors, on the table.', *SCISSORS_AT, 22, 10, [
        I('look', SAY("My wick scissors, where I put them down at supper. Sharp enough to part a hair, or a page.")),
        I('hand', REACH('right', [ADD('wick_scissors'), SF('scissors_taken'), HIDE('scissors')],
                        [SAY("The wick scissors. The lamp up top will want them, and so might a book.")],
                        sets=('reach', 'reach_scissors'))),
        I('talk', SAY(OWN_TALK['scissors'])),
    ], sprite=S('prop_scissors'), walk_to=(*SCISSORS_SPOT, 'right'), look_range=150),
    obj('wick_box', 'Wick Box', 'The box of spare wicks.', *U2(295, 170), 88, 116, [
        I('look', SAY("The wick box. New wicks in there, a hundred of them. And on top, Commodore."), [cat_on_box]),
        I('look', SAY("The wick box, free of cats for the first time since September.")),
        I('hand', SAY("Not while he's on it. He'd take my thumb for the trouble."), [cat_on_box]),
        I('move', SAY("Not with a whole tom on the lid."), [cat_on_box]),
        I('hand', [TRAVERSE([BOX_SPOT[:2]], None, 'walk', from_here=True, facing='right', then=[
                   play_pose(steps=[pose_step('kneel_box', 1.4, effects=[ADD('lamp_wick')], at_frame=DEED_FRAME)],
                             also=['wick_box_open'],
                             then=[SCORE('wick', 2), SAY("A new wick, still warm from the cat. Fair trade for a kipper.")])])],
          [NHAS('lamp_wick'), NF('wick_fitted')], in_place=True),
        I('hand', SAY("One wick will do. The Board counts them.")),
        I('talk', SAY(OWN_TALK['wick_box'])),
    ], walk_to=(*BARREL_SPOT, 'right')),
    obj('cat', 'Commodore', 'Commodore, the cat.', *CAT_AT, 86, 42, [
        # in two lines, cut at the pause after 'which box it is.' in its one take (first-room panel round 2, the Polish
        # Lead: one seven-line box over a third of a phone); the words as recorded (voice_takes.json amos_150a/b)
        I('look', SEQ(BEAT(CAT_LOOK_A), after_line(CAT_LOOK_A, CAT_LOOK_B, gap=0.25))),
        I('talk', [*SFX('cat_grumble'), CAT_SEEN('cat_ear'),
                   *ASIDE("'Commodore. Shift.' One ear moves. The rest of him declines.", 'b_cat')]),
        # his kneel at the box is drawn at BOX_SPOT: he walks straight there (in_place: not to CAT_SPOT first)
        I('hand', [*SFX('cat_grumble'), TRAVERSE([BOX_SPOT[:2]], None, 'walk', from_here=True, facing='right', then=[
                   CAT_REACHED('cat_growl'),
                   SAY("He growls before my hand gets there. I need both thumbs to light a lamp.")])], in_place=True),
        I('move', [*SFX('cat_grumble'), TRAVERSE([BOX_SPOT[:2]], None, 'walk', from_here=True, facing='right', then=[
                   CAT_REACHED('cat_heavy'),
                   SAY("I put a hand under him to shift him. He becomes heavier. He can do that.")])], in_place=True),
        # held out to him at the box (first-room confirmation panel: said standing mid-room, hands at his sides)
        U('kipper', CAT_OFFERED(), in_place=True),
        U('warm_kipper', CAT_OFFERED(), in_place=True),
        # his own line for the glare (first-room confirmation panel: "I'm desperate, not foolish." came round three
        # times in a minute, the scissors' catch-all too)
        U('wick_scissors', [CAT_SEEN('cat_growl'), SAY(CAT_SCISSORS)]),
    ], sprite=S('cat_loaf'), walk_to=(*CAT_SPOT, 'right'), name_in_line='Commodore'),
    obj('barrel', 'Oil Butt', 'The oil butt.', *U2(338, 160), 112, 172, [
        I('look', SAY("The oil butt. Forty gallons of kerosene, and Regulation Fifteen stenciled on the staves: no "
                      "naked flame within six feet. For once Haskell and I agree.")),
        I('hand', SAY("Full, by the sound of it. Getting it out is Haskell's department.")),
        I('move', SAY("Forty gallons of kerosene doesn't shift for anyone, me included.")),
        I('talk', SAY("I've asked it nicely for the oil before. Haskell's padlock does the answering.")),
        *FIRE,
        U('wet_matches', SAY("Wet matches next to forty gallons of kerosene. Two good reasons not to.")),
    ], walk_to=(*BARREL_SPOT, 'right')),
    obj('oil_tap', 'Tap', 'The tap on the oil butt.', *U2(342, 194), 34, 50, [
        I('look', SAY("The tap, with Haskell's padlock through the handle. Board property, Board padlock."), [tap_locked]),
        I('look', SAY("The tap, unlocked. The padlock hangs open on its hasp.")),
        I('hand', SAY("Padlocked. Haskell's padlock, Haskell's key, Haskell's lighthouse, apparently."), [tap_locked]),
        I('hand', SAY("Kerosene all over the floor won't light anything. It wants the can under it.")),
        I('talk', SAY(OWN_TALK['oil_tap'])),
        # the padlock drops open on its word (round 21, the Player: it opened before he said so): the kneel held for
        # the line, the shackle's fall at the mark in his take (audio/voice/marks.json, measured from the take's pauses)
        U('oil_key', [TO_TAP([SS('oil_tap', 'open'), REM('oil_key'),
                      SEQ(BEAT({**play_pose(steps=[pose_step('kneel_tap', round(clip_seconds(UNLOCKED) - 1.5, 2))]),
                                'ends_with_line': True}, SAY(UNLOCKED)),
                          BEAT(*SFX('padlock'), HIDE('padlock_prop'), SHOW('padlock_open_prop'),
                               at_voice=MARK('amos_175', 'drops open')), in_view=False)])],
          [tap_locked], in_place=True),
        U('oil_can', SAY("Padlocked. The can stays as empty as the lamp."), [tap_locked]),
        U('oil_can', [TO_TAP([REM('oil_can'), SCORE('oil', 4),
                      KNEEL('kneel_fill', 2.0, sound='audio/pour.mp3',
                            # polish round 8 (the reviewer: up from the kneel he walked about 135 units off to
                            # STEP_BACK with nothing calling him there before he spoke, a stray walk): the line to
                            # us as he stands up, where he stands for every use of the tap
                            # polish round 9 (the reviewer: "A full can" said with empty hands): the full can
                            # held level in his fists for the line (keeper_pour_stove_held), toward the tap
                            then=[ADD('oil_can_full'),
                                  *TOLD('pour_stove_held', "A full can. Enough to burn till sunrise.", 'right')])])],
          in_place=True),
        U('oil_can_full', SAY("It's full. Any more and I'd be carrying it in my boots.")),
        *FIRE,
    ], state='locked', walk_to=(*BARREL_SPOT, 'right')),
    obj('stair', 'Stairs', 'The iron stairs up the tower.', *U2(392, 0), 160, 660, [
        I('look', SAY("Ninety-one iron steps up to the lamp. I've counted them every night for nineteen years. Some "
                      "nights they count back.")),
        I('move', UP_STAIRS()),
        I('hand', SAY("Cold iron. It'll be colder at the top.")),
        I('talk', SAY("I tell them I'm coming up. My knees tell them first.")),
        U('dry_matches', SAY("Not down here. The match is for the lamp.")),
    ], walk_to=(*STAIR_FOOT, 'up'),
        # the stair's arrow says up on desktop and touch alike (Dec 27 2026: its box on the right edge put a "›" over
        # the rail on a phone; every stair way out names its way, exit_arrow)
        exit_arrow='up'),
    # what shows and hides: props laid over the painting (no clicks of their own)
    # the painted green book on this shelf in the shelf's brown (the green Instructions are upstairs now)
    prop('shelf_books', 'Books on the shelf', *BOOKS_AT.values(), BOOKS_SHEET, layer='floor'),
    prop('plate_empty', 'The empty plate', *U2(273, 158), S('prop_plate_empty', pass_through=True, filter='none'), visible=False),
    prop('kipper_in_dish', 'Kipper in the dish', *U2(154, 209), S('prop_kipper', pass_through=True), visible=False),
    prop('kipper_on_stove', 'Kipper warming', *KIPPER_STOVE_AT, S('prop_kipper_flat', pass_through=True), visible=False),
    prop('matches_wet_prop', 'Wet matches', *MATCHBOX_AT, S('prop_wet_matches', pass_through=True), visible=False),
    prop('matches_prop', 'Dry matches', *MATCHBOX_AT, S('prop_matches', pass_through=True), visible=False),
    prop('padlock_prop', 'Padlock', *U2(351, 214), S('prop_padlock', pass_through=True)),
    prop('padlock_open_prop', 'Padlock, open', *U2(351, 215), S('prop_padlock_open', pass_through=True), visible=False),
    # one cat: on the floor he is lit like the loaf on the box (the room's sprite_filter) and cut to his size
    prop('cat_eating', 'Commodore eating', *CAT_EATS, S('cat_after', pass_through=True), visible=False),   # eats once,
    # licks his chops and curls up by the dish (build_reactions.py; round 19: he ate forever)
    prop('cat_leap', 'Commodore jumping down', *CAT_AT, S('cat_leap', pass_through=True), visible=False),
    *[prop(r, 'Commodore', *CAT_AT, S('cat_react', pass_through=True, sequence=seq), visible=False)
      for r, seq in CAT_REACT.items()],
    kneel('kneel_dish', DISH_SPOT, 'keeper_kneel_dish_l'),
    kneel('kneel_dish_hold', DISH_SPOT, 'keeper_kneel_dish_hold_l'),   # the cold kipper held over the dish (round 20)
    kneel('kneel_tap', TAP_SPOT, 'keeper_kneel_tap_r'),
    kneel('kneel_fill', TAP_SPOT, 'keeper_kneel_fill_r'), kneel('kneel_box', BOX_SPOT, 'keeper_kneel_box_r'),
    # reaching for Commodore: the wick box's kneel without its last frame, so no wick is in his hands before he has
    # one (polish round 1)
    kneel('kneel_reach', BOX_SPOT, 'keeper_kneel_box_r', sequence=[0, 1, 1]),
    # the wick box's lid stood open while he kneels at it (build_deeds.py), so the wick comes out of the box
    # the window's sash thrown up in the Nor'easter death (polish round 7, build_deeds.py), from "tears it out"
    prop('sash_up', 'The window, open', *AT('prop_sash_up')[1].values(), S('prop_sash_up', pass_through=True, filter='none'),
         visible_when=[F('sash_open')]),
    # the window's lower sash lifted an inch in the window warning (first-room panel round 2, build_deeds.py)
    prop('sash_ajar', 'The window, ajar', *AT('prop_sash_ajar')[1].values(), S('prop_sash_ajar', pass_through=True, filter='none'),
         visible_when=[F('sash_ajar')]),
    prop('wick_box_open', 'The wick box, open', *AT('prop_box_open')[1].values(), S('prop_box_open', pass_through=True, filter='none'),
         visible=False),
    # his chair at the table's end (round 14), and the opening's two poses on it (WAKE): one sheet lined up on the
    # chair, so all three stand at its sidecar's anchor
    # The empty chair is on the floor layer, under every sorted sprite: Commodore eats at his dish beside its legs,
    # and sorted by its foot (576, below his 571) the chair was drawn over him (owner, Dec 20 2026). The floor starts
    # at y 593, so Amos is never behind it; the two poses on it stay sorted (the cat is on his box while they show).
    prop('chair', 'Chair', *DOZE_AT, S('keeper_doze', pass_through=True, sequence=[2]), layer='floor'),
    prop('doze_asleep', 'Amos asleep at the table', *DOZE_AT, S('keeper_doze', pass_through=True, sequence=[0]),
         visible=False),
    prop('doze_woken', 'Amos waking at the table', *DOZE_AT, S('keeper_doze', pass_through=True, sequence=[1]),
         visible=False),
    # polish round 9 (the reviewer: from doze_woken he popped up standing in one frame): up off the chair on the
    # stoop that opens every kneel (keeper_kneel_fill_r's frame 0, his hands on his knees), at RISE in front of the
    # seat, the empty chair shown behind him, before the walk out
    prop('doze_rise', 'Amos getting up', *RISE, S('keeper_kneel_fill_r', pass_through=True, sequence=[0]),
         visible=False),
    obj('coat_hook', 'Coat Hook', 'An iron nail in the wall: my coat hook.', *U2(82, 92), 36, 44, [
        I('look', SAY("My coat hook, right under the leak. The coat's on my back tonight, still wet through. That's "
                      "where the matches got their soaking.")),
        I('hand', SAY("Nothing on it. Everything that hangs there ends up wet.")),
        I('talk', SAY(OWN_TALK['coat_hook'])),
    ], walk_to=(*STOVE_FLANK, 'left'), look_range=150),
    obj('matches_spot', 'Matchbox', 'The matchbox drying on the stove.', MATCHBOX_AT[0] - 20, MATCHBOX_AT[1] - 30, 40, 34, [
        I('look', SAY("Still steaming. Wet matches only crumble when you strike them."), [NF('matches_dry')]),
        I('look', SAY("Dry. The box is warm, the heads are hard.")),
        I('hand', SAY("Not yet. They're still damp, and a damp match just smears."), [NF('matches_dry')]),
        I('hand', TAKE_MATCHES),
        I('talk', SAY(OWN_TALK['matches_spot'])),
    ], visible=False, walk_to=(*MATCHES_SPOT, 'left')),
]

# ── the lamp room ────────────────────────────────────────────────────────────────────────────────────────────────
# What the lamp says it needs, by what's been done to it (the burnt stub, the trimmed burner, the new wick, the
# filled font), read off the lamp itself, so the player can see the job from the world.
def LAMP_LOOK():
    return [
        I('look', SAY("Lit. The lens takes that little flame and throws it twenty miles. She's seen it."), [F('lamp_lit')]),
        I('look', SAY(FIXED_LINE), [F('flame_lit')]),
        I('look', SAY("New wick, trimmed square, the font full to the brim. All it wants now is a dry match."),
          LAMP_READY),
        I('look', SAY("New wick in the burner. The font is still dry: it wants oil before it'll burn."),
          [F('wick_fitted'), NF('lamp_filled')]),
        I('look', SAY("Oil in the font, and a trimmed, empty burner. It wants a new wick."),
          [F('wick_trimmed'), NF('wick_fitted'), F('lamp_filled')]),
        I('look', SAY("The burnt stub's trimmed out. Now a new wick goes in, and oil in the font."),
          [F('wick_trimmed'), NF('wick_fitted')]),
        I('look', [SF('lamp_seen'),
                   SAY("The lamp. Burned down to a black stub, and the font dry as a biscuit. The log will tell me what "
                       "the Board thinks I do about that.")]),
    ]
# Polish round 1 (the reviewer: the trim and the fit played over him standing to camera, arms down, while the fill and
# the strike beside them are staged): his hands into the lens's open door (`reach`, facing the burner from LAMP_SPOT)
# for the whole line, the deed landing on the pose's second step, as the pour's does
TRIM_LINE = "Snip, snip. The burnt stub comes away black and crumbling. A clean burner now, waiting for a wick."
FIT_LINE = "I feed the new wick up through the burner and square it off. Cat-warm, and dry."
# Polish round 2 (his hands stopped 40 units short of the burner, empty, held for the whole line): leant into the
# door (`reach_in`: his hands at the burner from LAMP_SPOT, the floor's edge), the scissors or the wick in them, for the
# deed only; then he turns to us for the rest of the line
def AT_LAMP(deed, line, sets, sound=None, first=0.6):
    st = {'sprite_set': sets[1], 'seconds': round(DEED_HOLD + 0.2 - first, 1), 'effects': list(deed)}
    if sound and have(sound):
        st['sound'] = sound
    return [{'type': 'play_pose', 'facing': 'left', 'steps': [{'sprite_set': sets[0], 'seconds': first}, st]},
            SAY(line)]
up = [
    obj('lamp', 'The Lamp', 'The light: its burner inside the great lens.', *U2(200, 26), 200, 360, [
        *LAMP_LOOK(),
        U('wick_scissors', [SCORE('trim', 1), *AT_LAMP([SF('wick_trimmed')], TRIM_LINE, ('reach_in_scissors', 'reach_in_scissors'), sound='audio/snip.mp3')],
          [NF('wick_trimmed')]),
        U('wick_scissors', SAY("It's trimmed. Any more and I'll be trimming the burner.")),
        U('lamp_wick', SAY("Not over that burnt stub. It wants trimming out first. The scissors, then the wick."),
          [NF('wick_trimmed')]),
        U('lamp_wick', [REM('lamp_wick'), SCORE('fit', 1), *AT_LAMP([SF('wick_fitted')], FIT_LINE, ('reach_in_wick', 'reach_in'))]),
        # round 22: the pour is held for its line (it was 2 s, then the words over him standing idle), and the
        # font is full on the pose's second beat, as the oil goes in
        U('oil_can_full', [REM('oil_can_full'), SCORE('fill', 1),
                           {'type': 'play_pose', 'facing': 'left', 'ends_with_line': True, 'steps': [
                               {'sprite_set': 'pour_in', 'seconds': 0.8,
                                **({'sound': 'audio/pour.mp3'} if have('audio/pour.mp3') else {})},
                               {'sprite_set': 'pour_in', 'seconds': round(clip_seconds(FONT_FULL, fallback=3.5) - 0.8, 1),
                                'effects': [SF('lamp_filled')]}]},
                           SAY(FONT_FULL)]),
        U('oil_can', SAY("Empty. The oil's down in the butt, behind Haskell's padlock.")),
        U('wet_matches', SAY("Wet matches. They'd smear on the box and I'd be striking till Easter.")),
        U('dry_matches', SAY("Light a burnt stub? It'd smoke the lens black and go out.") , [NF('wick_trimmed')]),
        U('dry_matches', SAY("A match to a bare burner lights nothing. It wants a wick."), [NF('wick_fitted')]),
        U('dry_matches', SAY("A dry wick in a dry font burns half a minute and chars. Oil first."), [NF('lamp_filled')]),
        U('dry_matches', CLIMAX, [F('clock_wound')]),
        U('dry_matches', LIT_FIXED),
        I('hand', SAY("The flame's doing the work now. I leave it be."), [F('flame_lit')]),
        I('hand', SAY("Cold brass. It's been cold for an hour, which is an hour too long.")),
        I('talk', SAY("'Come on, old girl.' Nineteen years I've said it. She's never once answered.")),
    ], walk_to=(*LAMP_SPOT, 'left'), look_range=False),
    obj('up_shelf', 'Shelf', 'The shelf under the window.', *U2(14, 158), 192, 108, [
        I('look', SAY("My shelf up here: the log, open at tonight's page, and a rag for the glass.")),
        I('hand', SAY("The shelf's bolted to the wall. The things on it aren't.")),
    ], walk_to=(*SHELF_SPOT, 'up')),
    obj('logbook', 'The Log', 'The station log, open on its shelf.', *U2(42, 158), 96, 52, [
        I('look', [SF('log_read'),
                   SAY("The station log. Last entry in my own hand: 'Lamp trimmed, filled, lit, 4:40 pm. Wind NE, "
                       "rising.' Every night the same four duties, in the Board's order: trim the old wick, fit a new, "
                       "fill the font, light.")]),
        I('hand', ASIDE("Nineteen years of the same four words a night. One night in '82 I wrote 'whale', and the "
                        "Board wrote back to ask what sort.", 'b_log')),
        U('dry_matches', SAY("Not the log. The Board would want to know who burned it, and I'd have to write it in.")),
    ], walk_to=(*SHELF_SPOT, 'up'), look_range=24),    # read at the shelf, never stopped over the hatch (polish round
                                                        # 6: from 60 the walk stopped at the hatch's glowing corner)
    obj('sea_window', 'Window', 'The lantern glass, and the sea beyond it.', *U2(26, 30), 104, 288, [
        I('look', SAY("The beam's on the water, sweeping. Out past the ledge she's going about, hard to port."),
          [F('lamp_lit')]),
        I('look', SAY("She's inside the white water, rolling her rail under. One more sea and she's on it."),
          [F('schooner_4')]),
        I('look', SAY("From up here I can see her whole: both masts, her sails, her lantern swinging. She's on the "
                      "ledge's doorstep."), [F('schooner_3')]),
        I('look', SAY("Her hull's plain from up here, rolling hard. She's holding course for a light that isn't lit."),
          [F('schooner_2')]),
        I('look', SAY("Her lantern's lower on the glass than it was. Nearer."), [F('schooner_1')]),
        I('look', SAY("Out past the ledge, a schooner's lantern. From up here I can see what she can't: the white "
                      "water on the ledge, right across her course.")),
        I('hand', SAY("The glass is shaking in its frame. I'd rather it went on shaking than came in.")),
    ], walk_to=(*SHELF_SPOT, 'up'), look_range=False),
    # listed after the window it hangs on, so a click on the hook is the hook's (round 18: 73% of it was the window's)
    obj('hook', 'Hook', 'An iron hook on the window frame.', *U2(20, 70), 44, 36, [
        I('look', ASIDE("The scissors' hook. Haskell's rule: scissors on the hook. My rule: wherever I put them "
                        "down. Tonight that was my supper table.", 'b_hook')),
        I('hand', SAY("Nothing on it but Haskell's good intentions.")),
    ], walk_to=(*SHELF_SPOT, 'up'), look_range=False),
    obj('gallery', 'Gallery Door', 'The door out onto the gallery.', *U2(352, 74), 210, 380, [
        I('look', SAY("The gallery door, and the iron walkway round the lantern outside it. In fair weather I stand "
                      "out there to clean the glass. Tonight the wind's leaning on the door from outside.")),
        I('move', OUT_TO_GALLERY()),
        I('hand', SAY("I put my shoulder to it and it gives a foot against the wind. Going out there means meaning "
                      "it.")),
        I('talk', SAY("I could shout from the gallery. She'd hear the sea. The light's the only voice she'll hear.")),
    ], walk_to=(*GALLERY_SPOT, 'right')),
    # the hatch's box is its rail and opening only (round 18: it began 100 units left of the rail and took 39% of the
    # shelf's clicks); the shelf's box ends at its plank
    obj('hatch', 'Hatch', 'The hatch down to the watch room.', *U2(116, 168), 172, 236, [
        I('look', SAY("The hatch, and the stair going down to the stove's warm. The light comes up it orange.")),
        I('move', DOWN_STAIRS()),
        I('hand', SAY("The rail's warm from the stove below. Everything up here is cold but that.")),
    ], walk_to=(452, 696, 'left'), exit_arrow='down'),   # on the boards at the hatch's rail (it was the arrival spot, round 20)
    # the clockwork under the lens (build_clockwork.py): on the floor layer, so he is never behind the pedestal
    obj('clockwork', 'Clockwork', 'The clockwork that turns the lens.', 448, 432, 80, 76, [
        I('look', SAY(WIND_LINE), [F('clock_wound')]),
        I('look', [SF('clock_seen'), SAY(CLOCK_LOOK), SAY(MARK_LINE)]),
        I('hand', SAY(WIND_LINE), [F('clock_wound')]),
        I('hand', SAY(SHAFT_BARE)),
        U('winding_crank', WIND),
    ], walk_to=(*CLOCK_SPOT, 'left'), look_range=40),   # looked at from its spot beside it (round 19: from 150 away
    # he stopped left of the pedestal and his head was over it)
    prop('clock_bare', 'Clockwork, run down', *CLOCK_AT.values(), {**CLOCK_SHEET, 'sequence': [0]}, layer='floor',
         visible_when=[NF('clock_wound'), NF('flame_lit')]),
    prop('clock_crank', 'Clockwork, wound', *CLOCK_AT.values(), {**CLOCK_SHEET, 'sequence': [1]}, layer='floor',
         visible_when=[F('clock_wound'), NF('flame_lit')]),
    # polish round 4 (the reviewer: once the lamp caught, the pedestal, the lens and Amos went gold and the clockwork
    # kept the dark room's navy, pasted on): the same frames graded in the flame's light (build_clockwork.py's prop_clockwork_lit)
    prop('clock_bare_lit', 'Clockwork, run down', *CLOCK_AT.values(),
         {**CLOCK_LIT_SHEET, 'sequence': [0]}, layer='floor',
         visible_when=[NF('clock_wound'), F('flame_lit')]),
    prop('clock_crank_lit', 'Clockwork, wound', *CLOCK_AT.values(),
         {**CLOCK_LIT_SHEET, 'sequence': [1]}, layer='floor',
         visible_when=[F('clock_wound'), F('flame_lit')]),
    # the storm lantern's S-hook on the window post right of the lens (listed after the gallery door it sits beside)
    obj('lantern_hook', 'Lantern Hook', 'An iron S-hook on the window post, where I hang the storm lantern.',
        *HOOK_AT.values(), 36, 42, [
        I('look', SAY(HOOK_LOOK)),
        I('hand', REACH('right', [HIDE('lantern_hook'), ADD('iron_hook'), SF('hook_taken')], [SAY(HOOK_TAKE)],
                        sets=('reach', 'reach_hook'))),
    ], sprite={**S('prop_lantern_hook'), 'filter': 'none', 'hit_min': 36}, walk_to=(*HOOK_SPOT, 'right'),
        look_range=150),
    # the hook in the lamp's light once it burns (round 21: it stayed a black squiggle by the lit lens); clicks go
    # through to the hook itself
    prop('hook_lit', 'Lantern hook, lit', *HOOK_LIT_AT.values(), HOOK_LIT_SHEET,
         visible_when=[F('flame_lit'), NF('hook_taken')]),
]
# ── the watch room, halfway up ───────────────────────────────────────────────────────────────────────────────────
# A screen for the place (Ground Rule 24): the fog watch's desk, the barometer, the spare chimneys, the window on the
# sea, and the one thing he needs from it, the oil can he left here at noon.
mid = [
    obj('w_window', 'Window', 'The watch window, over the sea.', *U2(125, 60), 92, 240, [
        I('look', SAY("The white water's round her now, from halfway up. I can hear her bell over the gale."),
          [F('schooner_4'), NF('lamp_lit')]),
        I('look', SAY("Her sails, from halfway up. Fore and main, both drawing, and the ledge right under her bow."),
          [F('schooner_3')]),
        I('look', SAY("Her hull now, black on the white water. She's rolling, and holding course for a dark tower."),
          [F('schooner_2')]),
        I('look', SAY("Her lantern's nearer than it was at the foot of the stair."), [F('schooner_1')]),
        I('look', SAY("The watch window. A schooner's lantern out past the ledge, and every wave between us white.")),
        I('hand', SAY("It doesn't open. It was built for watching, and tonight that's all it's good for.")),
    ], walk_to=(320, 612, 'up'), look_range=False),
    obj('desk', 'Watch Desk', "The fog watch's standing desk.", *U2(25, 125), 188, 330, [
        I('look', SAY("The watch desk. When fog comes in I stand here and wind the horn and write the hours. Tonight "
                      "there's no fog, only weather, and the horn's no use to a ship that can't see a light.")),
        I('hand', ASIDE("The fog book. 'June 3rd, fog, eleven hours. Wound the horn two hundred and twelve times.' "
                        "My shoulder remembers June.", 'b_fog')),
        I('move', SAY("It's screwed to the floor. Haskell's idea: a keeper might move it somewhere useful.")),
    ], walk_to=(330, 640, 'left'), look_range=False),
    obj('barometer', 'Barometer', 'The barometer on the wall.', *U2(256, 66), 76, 146, [
        I('look', SAY("The glass. Twenty-eight and a half and still falling. It fell all afternoon, and I lit the lamp "
                      "early for it. Then it burned out early too.")),
        I('hand', ASIDE("I tap the glass. The needle drops another hair, as if I'd asked it to. Thank you, glass.",
                        'b_glass')),
    ], walk_to=(540, 616, 'up'), look_range=False),
    obj('crate', 'Chimney Crate', 'A crate of spare lamp chimneys in straw.', *U2(262, 160), 138, 130, [
        I('look', SAY(CRATE_LOOK)),
        I('hand', SAY("The lamp's chimney is whole. These stay in their straw.")),
        I('move', SAY("A crate of glass on an iron floor. I'll leave it where it's never broken anything.")),
    ], walk_to=(540, 616, 'up'), look_range=120),
    obj('oil_can_spot', 'Oil Can', 'The empty oil can.', *CAN_HANDS, 40, 30, [
        I('look', SAY("The lamp's oil can, where I set it down at noon on my way down to the butt. Empty, and the oil "
                      "is behind Haskell's padlock.")),
        I('hand', KNEEL('kneel_can', 1.1, [HIDE('oil_can_spot')], [ADD('oil_can'), SF('can_taken'),
                                           SAY("The oil can. It rattles: one dead moth, no oil.")])),
    ], sprite=S('prop_oil_can'), walk_to=(*CAN_SPOT, 'right'), look_range=150),
    obj('w_stair', 'Stairs Up', 'The iron stair on up to the lamp room.', *U2(340, 0), 134, 470, [
        I('look', SAY("On up to the lamp room. Forty-three more steps. The last ten are the steep ones.")),
        I('move', UP_TO_LAMP()),
        I('hand', SAY("The rail's cold this high. Colder at the top.")),
    ], walk_to=(*WATCH_FOOT, 'right'), exit_arrow='up'),
    obj('stairwell', 'Stairwell', 'The stair going down to the keeper’s room.', *U2(323, 212), 258, 120, [
        I('look', SAY("The stairwell, and the stove's light coming up it orange. Down there's the oil, the cat and my "
                      "supper.")),
        I('move', DOWN_TO_ROOM()),
        I('hand', SAY("Warm air coming up. The only warm air above the kitchen.")),
    ], walk_to=(*WATCH_FOOT, 'right'), exit_arrow='down'),   # on touch its foot-right corner read "›" (Dec 27 2026)
    kneel('kneel_can', CAN_SPOT, 'keeper_kneel_can_r'),
    # the low oak bookcase under the window, by the fog desk, painted into the room (build_room.py), and at the right
    # end of its upper shelf the Board's green Instructions (the oil key's book; owner, Dec 21 2026: up here, where a
    # keeper on watch is meant to read them, on a bookcase that stands on the boards, not a plank stuck on the wall)
    obj('w_shelf', 'Watch Shelf', 'A low bookcase under the watch window.', *WSHELF_BOX, [
        I('look', SAY(WSHELF_LOOK)),
        I('hand', SAY("Nothing up there is going to fill a lamp.")),
    ], walk_to=(*WSHELF_SPOT, 'up'), look_range=150),
    obj('book', 'Green Book', 'Instructions to Light-Keepers.', *BOOK_BOX, [
        I('look', SAY("Instructions to Light-Keepers, the Board's own book, green as a seasick passenger."),
          [NF('read_notice')]),
        I('look', SAY("Instructions to Light-Keepers. Regulation 14 says where the oil key is kept, and the Board "
                      "never cut the pages, so nobody's read it. One fold near the front has been pasted shut.")),
        # the book in his hands while he says it (his `book` set: shut, then open; round 19: he thumbed nothing)
        I('hand', [THUMBING(clip_seconds(THUMB_BOOK)), SAY(THUMB_BOOK)]),
        U('wick_scissors', [SF('key_found'), SCORE('key', 4), KEY_POSE(), SAY(KEY_FOUND, 'key_found')],
          [NF('key_found')]),
        U('wick_scissors', SAY("I've had what I wanted from page fourteen. Haskell slit the fold, slid his key in and pasted it shut "
                                  "again. Fifteen is about fire; that one's on the butt.")),
    ], walk_to=(*WSHELF_SPOT, 'up'), look_range=150),
    # the weight tube (build_clockwork.py): the clock's weight falls down it on its chain all night; the crank that
    # rattled down it at noon lies on top of the weight, out of arm's reach, until a hook on a line fishes it up
    obj('weight_tube', 'Weight Tube', 'The iron tube the clock weight runs down.', 440, 96, 32, 424, [
        I('look', SAY(TUBE_LOOK), [F('crank_found')]),
        I('look', SAY(CRANK_DOWN), [F('tube_open')]),
        I('look', SAY(TUBE_LOOK)),
        I('hand', SAY(TUBE_EMPTY), [F('crank_found')]),
        I('hand', SAY(CRANK_DOWN), [F('tube_open')]),
        # round 22 (the Director): his hand stays on the door through the line, not back at his side before it
        # polish round 5 (the reviewer: a 1.4 s reach, then idle under the line): held for the whole line
        I('hand', [REACH('right', [SF('tube_open'), *SFX('tube_door')], seconds=clip_seconds(TUBE_OPENS),
                         with_line=True), SAY(TUBE_OPENS)]),
        # fishing (round 21, the Director: he lifted his hands a second, then stood idle through the line): the hook
        # lowered down the tube on its twine and drawn up hand over hand for the whole line, the crank landing in his
        # fist on its last words; a skip of the line ends it there with the crank his (ends_with_line)
        U('hook_line', [REM('hook_line'), SF('tube_open'), *SFX('tube_door'), FISHING, SAY(FISHED)],
          [NF('crank_found')]),
    ], walk_to=(*TUBE_SPOT, 'right'), look_range=150),
    # the green book's gap on the shelf, shown only while he holds it (every book pose's `also`, BOOK_OUT)
    prop('book_gap', 'The gap on the shelf', *GAP_AT.values(), GAP_SHEET, layer='floor', visible=False),
    prop('tube_shut', 'The weight tube', *TUBE_AT.values(), {**TUBE_SHEET, 'sequence': [0]}, layer='floor',
         visible_when=[NF('tube_open')]),
    prop('tube_open', 'The weight tube, its door open', *TUBE_AT.values(), {**TUBE_SHEET, 'sequence': [1]},
         layer='floor', visible_when=[F('tube_open')]),
    obj('twine', 'Twine', 'A hank of tarred twine on a nail.', *TWINE_AT.values(), 28, 56, [
        I('look', SAY(TWINE_LOOK)),
        I('hand', REACH('right', [HIDE('twine'), ADD('twine'), SF('twine_taken')], [SAY(TWINE_TAKE)],
                        sets=('reach', 'reach_twine'))),
    ], sprite={**S('prop_twine'), 'filter': 'none', 'hit_min': 36}, walk_to=(*TWINE_SPOT, 'right'), look_range=150),
]

# ── the gallery, outside the lamp room ───────────────────────────────────────────────────────────────────────────
# A screen for the place: the walkway round the lantern in the full gale, the ledge right there, the schooner on the
# sea; and the one fair death up top, the rail.
out = [
    obj('g_door', 'Door', 'The door back into the lamp room.', *U2(158, 74), 92, 404, [
        I('look', SAY("The door back in. The wind's trying to shut it on me, which is the first sensible idea it's "
                      "had all night.")),
        I('move', IN_FROM_GALLERY()),
        I('hand', SAY("The wind holds it against the stop. It'll let me in. Getting out was the hard part.")),
    ], walk_to=(*GALLERY_IN, 'left')),
    obj('lantern', 'Lantern', 'The lantern glass, and the dark lens inside it.', *U2(0, 0), 156, 520, [
        I('look', SAY("The lens through the glass, dark. Twenty miles of light in there, and not a candle's worth "
                      "lit.")),
        I('hand', SAY("Wet glass, cold as the sea. I cleaned it at noon. The rain's cleaning it now.")),
    ], walk_to=(*GALLERY_IN, 'left'), look_range=False),
    obj('ledge', 'The Ledge', 'Halfmoon Ledge, white water from end to end.', *U2(330, 136), 300, 96, [
        I('look', SAY("Halfmoon Ledge. A quarter mile of rock that only shows itself as white water, and only in "
                      "daylight, or in a light. She's steering straight for the middle of it.")),
        I('talk', SAY("I could shout at it. It's heard worse from better keepers.")),
    ], walk_to=(*RAIL_SPOT, 'right'), look_range=False),
    obj('g_sea', 'The Sea', 'The sea, and the schooner on it.', *U2(200, 100), 260, 160, [
        I('look', SAY("She's in the broken water, and her bell's ringing like a church. One more sea."),
          [F('schooner_4'), NF('lamp_lit')]),
        I('look', SAY("Her sails, plain as washing on a line. She's that near."), [F('schooner_3')]),
        I('look', SAY("Her hull, rising and falling, and never a yard off her course."),
          [F('schooner_2')]),
        I('look', SAY("Her lantern's nearer. Out here I can almost hear her."), [F('schooner_1')]),
        I('look', SAY("A schooner's lantern, out past the ledge, coming on. From out here I see what she can't: "
                      "the white water right across her course.")),
        I('talk', SAY("I shout anyway. The wind takes it back down my throat.")),
    ], walk_to=(*RAIL_SPOT, 'right'), look_range=False),
    obj('rail', 'Rail', 'The gallery rail, waist-high and wet.', *U2(330, 170), 300, 266, [
        I('look', SAY("The gallery rail. Waist-high, iron, wet, and on the far side of it a hundred feet of air and "
                      "then the ledge.")),
        # the warning is said with both his hands on the rail (round 22, the Director: "I get both hands on the rail"
        # was said standing idle): round 23 (the panel: they rested on it), his fists gripping it (`grip`: the rail's
        # bar runs through both), held through the line
        *[I(v, [SF('rail_warned'), POSE('rail_grip', clip_seconds(GALLERY_WARNING), facing='right', with_line=True),
                SAY(GALLERY_WARNING)], [NF('rail_warned')]) for v in ('hand', 'move')],
        *[I(v, GALLERY_DEATH, [F('rail_warned')]) for v in ('hand', 'move')],
    ], walk_to=(*RAIL_GRIP, 'right'), look_range=False),
    # his cap, blown off on "takes my cap" (polish round 7): over him, carried back up over the lantern on the gale
    prop('cap_blown', 'Cap', *CAP_FROM, S('prop_cap_blown', pass_through=True, filter='none'), visible=False,
         layer='front'),
    obj('g_sky', 'Sky', 'The storm.', *U2(200, 0), 560, 264, [
        I('look', ASIDE("The storm's coming over in rolls, like a quilt being shaken out. My mother had one that "
                        "color. She kept it for funerals.", 'b_sky')),
    ], walk_to=(*GALLERY_IN, 'right'), look_range=False),
]

# Small things are looked at from close by: he walks up first (ADVENTURE_SCHEMA → Look range).
for o in down:
    if o['id'] in ('matches_spot', 'plate', 'oil_tap', 'ledger', 'notice', 'dish'):
        o['look_range'] = 150
    # polish round 6 (the reviewer: at the table and shelf Looks the reading lamp's chimney stood on his cap): the notice
    # looked at from 150 away left him at about x 430, under the lamp, wherever the next Looks found him; from 60 he
    # stops right of it, the chimney clear of his head. First-room panel round 3: its stand spot moved left of it,
    # (500, 640), and 20 units of range, so he reads it from x 480-520 wherever he starts
    if o['id'] == 'notice':
        o['look_range'] = 20
objects = down + up + mid + out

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
        'hatch': "The stove's at the foot of the stair. That's where these want to go.",
    },
    'dry_matches': {
        'window': "Signal her with a match? She'd need a spyglass and a miracle.",
        'cat': "Singe the cat? He'd never let me forget it, and he has a long memory.",
        'wick_box': "The wicks are for up top. Lit down here they're just a fire.",
        'ledger': "Burn the letter? Tempting. Then the Board would never know what I think of Haskell.",
        'notice': ["Burning Haskell's notice would be the happiest minute of my year. Later.", ('b_notice', 1)],
        'book': "Burn the Board's own book? Page fifteen would have something to say about that.",
        'table': "Not near my letter. Not yet, anyway.",
        # first-room panel round 3 (the Critic): "He'd only want it served cold" said the opposite of the puzzle
        'dish': "A match in his dish? He'd sooner have supper in it.",
        'sea_window': "A match at the glass? She'd see a spark, if she were in the room.",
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
        'logbook': "Cut a page from the log? The Board numbers them. They'd notice before they noticed the ship.",
    },
    'oil_key': {
        'barrel': "The padlock's on the tap, down at the front.",
        'wick_box': "The wick box has no lock. Commodore is the lock.",
        'notice': "I'd like to show it to him. He's in Portland, asleep, with a fire going.",
        'book': "It's been in there long enough.",
        'stair': "The tower's never had a lock. Nobody's ever wanted in.",
        'cat': "Commodore has never once been unlocked.",
        'stove': "Melt the key? Then the oil stays shut for good.",
        'gallery': "The gallery door has no lock. The wind's lock enough tonight.",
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
        'stair': "Up there is where it goes. Into the lamp's font.",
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
        'lamp': "Burn herring in the Board's lamp and the whole coast would smell it.",
    },
    'lamp_wick': {
        'reading_lamp': "This one's for the big light. Mine's fine.",
        'cat': "He's done his part. He kept it warm.",
        'stair': "Up there is where it goes, in the burner.",
        'window': "The wick's for the light up top, not for waving at her.",
        'wick_box': "One's enough. Back in the box it lights nothing.",
        'barrel': "Soak it now and I'll leave a trail of kerosene the whole way up.",
        'dish': "Commodore would only try to eat that too.",
        'oil_tap': "Soak it now and I'll drip kerosene up every step. It goes in dry.",
    },
}
TRIES['winding_crank'] = {'lamp': "Not the lamp. The clockwork under it."}
TRIES['iron_hook'] = {'weight_tube': "A hook with nothing to lower it on."}
TRIES['twine'] = {'weight_tube': "Twine alone won't bring it up. It wants a hook on the end."}
# Commodore answers the clockwork's things too (captions until a voice batch: the reaction audit's missing cat rows)
TRIES['oil_can']['cat'] = "Empty, and he knows it. He checked it at noon."
TRIES['iron_hook']['cat'] = "Fish for a cat? He'd take the hook and the hand."
TRIES['twine']['cat'] = "String, for an eighteen-pound tom? He retired from string in '82."
TRIES['hook_line'] = {'cat': "He's caught more fish off the Mary Pell than I ever did. He won't rise to it."}
TRIES['winding_crank']['cat'] = "He's wound tight enough already."
TRIES['warm_kipper'] = dict(TRIES['kipper'])     # the same fish, warm: every answer still holds, but one
# first-room pass of round 3: warm, it has him sitting up (the rumble), so "not getting up for a smell" was wrong
TRIES['warm_kipper']['wick_box'] = "He's sat up for it now. It goes in his dish, though, not on his bed."
_by_id = {o['id']: o for o in objects}
for item_id, lines in TRIES.items():
    for oid, text in lines.items():
        o = _by_id[oid]
        if any(i['verb'] == 'use_item' and i.get('item') == item_id for i in o['interactions']):
            sys.exit(f'TRIES: {item_id} on {oid} is answered above already')
        bonus = None
        if isinstance(text, list):
            text, bonus = text
        said = ASIDE(text, bonus[0]) if bonus else [SAY(text)]
        if oid == 'cat':        # every item held out to him gets a look: one eye open on it, shut again (ears flat for
            said = [CAT_SEEN('cat_growl' if item_id == 'dry_matches' else 'cat_glare'), *said]   # a lit match)
        o['interactions'].append(U(item_id, said))

# the things that move (build_idle_life.py): the stove's fire, the reading lamp, the schooner in both rooms' windows,
# the lamp's states and the lit lens, the hatch's glow. Crops of the paintings and code-drawn pixels on the same grid,
# drawn as painted (filter none) and cut square on purpose (edge_ok).
IDLE_LIFE = json.load(open(os.path.join(HERE, 'idle_life.json'), encoding='utf-8'))
life = {k: prop(k, v['name'], *v['position'], {**v['sprite'], 'filter': 'none',
                                               'edge_ok': ['left', 'right', 'top', 'bottom']})
        for k, v in IDLE_LIFE.items()}
# the fixed lens is solid within its outline (round 23), the painting's unlit burner in it: under the lamp's own
# burner and flame (the tour's fixed-light stop showed the flame covered)
life['lens_fixed']['layer'] = 'floor'
# the schooner nearer at each of her three remarks (one sprite a stage, shown by the event's flag) in both rooms; the
# lamp room's run off when the lamp lights (RUN_OFF), and the lamp's own states
STAGES = {'schooner_light': [NF('schooner_1'), NF('lamp_lit')],
          'schooner_light_1': [F('schooner_1'), NF('schooner_2'), NF('lamp_lit')],
          'schooner_light_2': [F('schooner_2'), NF('schooner_3'), NF('lamp_lit')],
          'schooner_light_3': [F('schooner_3'), NF('schooner_4'), NF('lamp_lit')],
          # round 22: stage 4 drawn in the broken water, bigger, white foam round her hull (build_idle_life.py)
          'schooner_light_4': [F('schooner_4'), NF('lamp_lit')]}
WHEN = {**STAGES, **{f'{p}{k}': v for p in ('up_', 'w_', 'g_') for k, v in STAGES.items()},
        'up_beam': [F('lamp_lit')], 'lens_lit': [F('lamp_lit')], 'lamp_fire': [F('flame_lit')],
        'burner_clean': [F('wick_trimmed')], 'wick_new': [F('wick_fitted')]}
for k, o in life.items():
    if k in WHEN:
        o['visible_when'] = WHEN[k]
    if k.startswith('up_ship_away_'):             # the ship going about: shown by RUN_OFF when the lamp lights
        o['initially_visible'] = False
        o['sprite']['loop'] = False
        # her five frames played out within the payoff's hold (polish round 1 cut it from 4.2 s to 2.4)
        o['sprite']['frame_rate'] = round(o['sprite']['columns'] / (PAYOFF_HOLD - 0.3), 2)
# the lit lens and its flame give light (sprite.glow, round 13): a slow warm halo round the lens's own pixels, and a
# smaller quicker one round the flame; both are shown only once the lamp is lit (visible_when), so no `when`. Round 14:
# the lens's halo tight and barely brighter, so its prisms keep their dark edges, and the flame the hottest point; in
# this pixel-art game the engine draws both as stepped rings on the game grid, not a blur. Round 15: the lens's own
# pixels are no longer brightened (brightness 1.0, its rings only), so its glass stays a value step under the flame
life['lens_lit']['sprite']['glow'] = {'color': [255, 214, 140], 'radius': 13, 'period': 2.6, 'brightness': 1.0,
                                      'low': 0.75}
life['lamp_fire']['sprite']['glow'] = {'color': [255, 190, 100], 'radius': 12, 'period': 0.9, 'brightness': 1.5,
                                       'low': 0.5}
# the gulls take a Look (round 10): the only life on the gallery a player can ask about; a 40-unit click pad at least
# (round 11), so a flapping bird is easy to hit
gulls = life['g_gulls']
gulls['sprite'] = {**gulls['sprite'], 'pass_through': False, 'hit_min': 40}
GO_HOME = "Go home, the pair of you. Neither of you is any more use out here than I am."
gulls.update(description='Two gulls hanging on the gale.', interactions=[
    I('look', SAY("Even the gulls have given up flying. They're just hanging there, being blown.")),
    I('talk', SAY(GO_HOME)),
    I('hand', SAY(GO_HOME)),      # a wave of the arm with the same words
], walk_to={'x': RAIL_SPOT[0], 'y': RAIL_SPOT[1], 'facing': 'right'}, look_range=False,
    # told to go home (Talk) or waved off (Hand), they do: tilt off the wind and slide away downwind, back next visit
    # (object `leave`: presentation only, no state)
    leave={'path': [[700, 230], [860, 170], [1040, 120]], 'seconds': 2.4, 'facing': 'right', 'verbs': ['talk', 'hand'],
           'fade_out': 0.5})
# the moth at the spare chimneys (round 10's life) takes a click too: Look is the crate's line that names it; a Hand
# shoos it, and it spirals off up toward the stairwell's glow, back next visit (object `leave`, no state)
moth = life['crate_moth']
moth['sprite'] = {**moth['sprite'], 'pass_through': False, 'hit_min': 36}
moth.update(description='A moth at the spare chimneys.', interactions=[
    I('look', SAY(CRATE_LOOK), in_place=True),
    I('hand', SAY("Shoo. Go and find a lit lamp, like the rest of us.")),
], look_range=False, walk_to={'x': 540, 'y': 616, 'facing': 'up'}, leave={'path': [[600, 400], [560, 330], [640, 260], [600, 170], [640, 60]], 'seconds': 2.6,
                            'facing': 'right', 'fade_out': 0.6})
# lit before the clock is wound: the lens stands still (its first frame, lit), a fixed light; no sweeping beam
# (round 21: its own sheet, build_idle_life.py lens_fixed(): a duller amber with the prisms' edges showing, not the
# turning lens's first frame washed flat)
life['lens_fixed']['visible_when'] = [F('flame_lit'), NF('lamp_lit')]
# a fixed light is steady (round 20, the Director: its halo read as a soft box round the lens): one tight ring, no
# pulse, so the still lens reads as stepped light on the grid and unlike the turning one's swell
life['lens_fixed']['sprite']['glow'] = {'color': [255, 214, 140], 'radius': 5, 'period': 4.0, 'brightness': 1.0,
                                        'low': 1.0}
objects += life.values()
VIEW_OF = ({o['id']: 'room' for o in down} | {o['id']: 'lamp_room' for o in up} | {o['id']: 'watch_room' for o in mid}
           | {o['id']: 'gallery' for o in out} | {k: v['view'] for k, v in IDLE_LIFE.items()})

# Lights that breathe (fractions of the picture)
LIGHTS = [light(0.20, 0.74, 0.16, [255, 140, 60], 0.9, 0.25, 0.22, 0),          # the stove's grate
          light(0.44, 0.44, 0.20, [255, 200, 120], 1.3, 0.12, 0.2, 0.7),        # the reading lamp
          light(0.31, 0.37, 0.14, [120, 160, 230], 0.3, 0.2, 0.12, 1.4)]        # the window's storm light
UP_LIGHTS = [light(0.28, 0.88, 0.18, [255, 150, 70], 0.8, 0.2, 0.2, 0),        # the hatch, lit from below
             light(0.10, 0.42, 0.20, [110, 160, 170], 0.3, 0.2, 0.12, 1.1)]     # the sea through the glass
# the lamp out ("Black as a boot", round 21: the painting read as dusk): a dark wash over the painting under every
# sprite, deepest round the lens, so only the hatch's orange and the sea's grey come through; gone once it burns
DARK = [light(0.5, 0.42, 1.4, [4, 6, 14], 0.0, 0.0, 0.72, 0)]   # round 22: 0.6 still read as dusk
# the lamp, lit (round 13: the payoff frame read almost as dark as the unlit room): a strong warm pool from the lens,
# warm light on the near window frames either side of it and on the deck at his feet, and the lens's beam crossing the
# glazing: a row of lights along the windows whose pulses are staggered left to right (each a step of the phase later),
# so a band of warm light travels across the glass once every 9 s, as a turning lens throws it. Lights only, no picture.
LENS_TURN = 0.11                      # pulses a second: one sweep of the band in about 9 s
BAND_X = [0.05, 0.17, 0.29, 0.41, 0.59, 0.71, 0.83, 0.95]
LIT_LIGHTS = UP_LIGHTS + [
    light(0.50, 0.44, 0.50, [255, 220, 150], 1.0, 0.12, 0.50, 0),        # the lens's pool
    light(0.30, 0.40, 0.14, [255, 206, 130], 0.6, 0.15, 0.24, 0.4),      # the window frame left of the lens
    light(0.70, 0.40, 0.14, [255, 206, 130], 0.6, 0.15, 0.24, 1.9),      # the window frame right of the lens
    light(0.50, 0.86, 0.30, [255, 196, 120], 0.5, 0.1, 0.22, 0.9),       # the deck round the pedestal
    *[light(x, 0.30, 0.10, [255, 230, 170], LENS_TURN, 1.0, 0.16, round((2 * 3.14159 * (1 - i / len(BAND_X))) % 6.2832, 3))
      for i, x in enumerate(BAND_X)],
]
# the flame lit and the lens still: the warm pool, frames and deck, but no band crossing the glass
FIXED_LIGHTS = LIT_LIGHTS[:len(UP_LIGHTS) + 4]
MID_LIGHTS = [light(0.80, 0.87, 0.18, [255, 150, 70], 0.8, 0.2, 0.2, 0),       # the stairwell, lit from below
              light(0.31, 0.38, 0.14, [120, 170, 190], 0.3, 0.2, 0.12, 1.2)]    # the sea through the window
OUT_LIGHTS = [light(0.62, 0.55, 0.30, [190, 220, 235], 0.3, 0.2, 0.12, 0.6)]   # the white water on the ledge
# rooms lit by a stove and one small lamp on a night of rain: the sprites are drawn darker and a little cooler
SPRITE_FILTER = 'brightness(0.72) saturate(0.9) sepia(0.18)'   # warm: the stove and the reading lamp
UP_FILTER = 'brightness(0.6) saturate(0.85)'   # round 22: a step darker with the wash
# the lamp room once the lamp burns (round 22, the Director: the walls turned gold and he kept the dark navy filter):
# warm and near full brightness in the lamp's own light (the lighting variant's sprite_filter); a fixed light, a step less
# polish round 2 (his coat stayed cold navy beside the blazing lens, a cut-out on the ochre room): a step warmer still
# polish round 3 (the reviewer, again: still cold navy beside the blazing lens): warmer still, his navy coat taken most
# of the way to the lamp's brown-gold (a drop-shadow rim was tried: a mirrored sprite throws it on the side away from
# the lens, so it read as a halo, not light)
LIT_FILTER = 'brightness(1.15) saturate(1.1) sepia(0.8)'
FIXED_FILTER = 'brightness(1.0) saturate(1.05) sepia(0.6)'
MID_FILTER = 'brightness(0.7) saturate(0.88)'
OUT_FILTER = 'brightness(0.64) saturate(0.8)'      # outside in the storm: cold, wet, the colour washed out

# Items, each with its icon (items/<id>.png, build_sprites.py). pocket(id, name, desc, built-in icon, look line).
items = [
    # an aside on a click a direct player makes (round 19, the Designer: the route met only one)
    pocket('wet_matches', 'Wet Matches', 'A box of matches, soaked.', 'note',
           ASIDE("Lucifers, soaked through. The roof leaks onto my coat hook. I wrote to the Board about that in March.",
                 'b_matches')),
    pocket('dry_matches', 'Dry Matches', 'A box of dry matches.', 'note',
           SAY("Dry, and warm from the stove. Not near the oil, mind.")),
    pocket('wick_scissors', 'Wick Scissors', 'Scissors for trimming a lamp wick.', 'tool',
           SAY("They've trimmed every wick on this rock. Tonight they might cut paper too.")),
    pocket('oil_key', 'Brass Key', 'The key to the oil butt.', 'key',
           SAY("A small brass key, stamped H.L.B. To tell the Board where I found it, I'd have to tell them I "
               "never cut their book.")),
    pocket('oil_can', 'Oil Can', 'The lamp’s oil can, empty.', 'tool',
           SAY("Empty. It holds a night's burning, give or take a squall.")),
    pocket('oil_can_full', 'Full Oil Can', 'The lamp’s oil can, full of kerosene.', 'tool',
           SAY("Full to the brim, and twice the weight it was.")),
    pocket('kipper', 'Kipper', 'My supper, which Commodore thinks is his.', 'note',
           SAY("My supper, a kippered herring. Commodore has strong views on who should eat it.")),
    # what the kipper becomes on the stove (transform_item): its Look is a line he has recorded
    pocket('warm_kipper', 'Warm Kipper', 'My supper, hot off the stove. Commodore has noticed.', 'note',
           SAY("It's warm. Any warmer and it's his breakfast too.")),
    pocket('lamp_wick', 'Lamp Wick', 'A new lamp wick.', 'note',
           SAY("Flat cotton wick, a hand's width, and warm, because a cat slept on it.")),
    # the clockwork puzzle: the lantern hook and the twine make a hook and line, which fishes the crank up the tube
    pocket('iron_hook', 'S-Hook', 'The storm lantern’s iron S-hook.', 'tool', SAY(HOOK_LOOK)),
    pocket('twine', 'Twine', 'Ten feet of tarred twine.', 'note', SAY(TWINE_TAKE)),
    pocket('hook_line', 'Hook and Line', 'The S-hook tied on the twine.', 'tool', SAY(LINE_MADE)),
    pocket('winding_crank', 'Winding Crank', 'The clockwork’s winding crank.', 'tool', SAY(CRANK_LOOK)),
]
# Each item's own answer for the things it doesn't fit. Round 17: these were captions with `{object}` in them, which no
# take can say, so a stuck player trying items was where Amos went mute. Now every wrong-item try is said: an item's
# pool is lines he has already recorded that name nothing and hold in any room (REUSE: one of the item's own, said
# elsewhere about one thing, plus a shared one), until its own name-free line (OWN) has a take; then that line alone.
# OWN is the list to record (about 0.44 credits a character); nothing here is recorded by the build.
ITEM_FALLBACK = {   # item: (OWN: its name-free line, waiting for a take; REUSE: voiced lines said till then)
    # Round 18: the two shared lines filled 10 of 16 slots, so trying things sounded like two answers. Each pool now
    # leads with two recorded lines about the item itself that hold in any of the four rooms (none says "up there" or
    # "down here", none names a thing she isn't pointing at), and ends on one shared line: 8 of 23 slots.
    # First-room confirmation panel (Dec 27 2026): an item's Look said as a try ("My supper, a kippered herring...")
    # read as a Look, not an answer, so a recorded OWN line takes its place in the first room's items' pools
    'wet_matches': ("Wet matches won't do a thing there. They won't do a thing at all.",
                    ["Wet matches. They'd smear on the box and I'd be striking till Easter.", NOT_TONIGHT]),
    'dry_matches': ("Not there. One match, one lamp, at the top of the tower.",
                    ["Dry matches. One strike's all I'll need, and I've got a dozen.", NOT_TONIGHT]),
    # first-room panel round 3 (the Designer): "I'm desperate, not foolish." and "That can stay where it is." read
    # off target for the scissors on the matchbox; its two own lines lead, the shared one closes
    'wick_scissors': ("Nothing there needs trimming tonight.", [NOT_TONIGHT]),
    # first-room panel round 4 (Critic, Designer): "That can stay where it is." read as the thing staying put, not as
    # an answer for the key, the twine, the crank or the wick on it; the shared NOT_TONIGHT closes their pools instead
    'oil_key': ("The key's for Haskell's padlock, and nothing else on this rock.",
                ["The padlock's on the tap, down at the front.", "A brass key, and a padlock on the tap.", NOT_TONIGHT]),
    # round 3: "That can stay where it is." read as the oil can staying put; left out of its pool. Round 4 (Designer):
    # its Look, "The oil can. It rattles...", read as a description on the dish or the notice; the shared line instead
    'oil_can': ("An empty can won't help there. Nor anywhere, till it's full.",
                ["Those two have nothing to say to each other.", NOT_TONIGHT]),
    'oil_can_full': ("Not a drop there. That's the lamp's oil.",
                     ["Set it down and I'll forget it's there. It comes with me.",
                      "A full can. Enough to burn till sunrise.", NOT_TONIGHT]),
    # round 4 (Critic): "Commodore doesn't move for words..." (a Talk hint) answered the kipper on the lamp, the shelf,
    # the scissors and the coat hook; its own recorded on-self line (who the herring is for) holds on any thing
    'kipper': ("Nothing there eats herring. Commodore does.",
               ["It's my supper, but it's Commodore who wants it.", NOT_TONIGHT]),
    'warm_kipper': ("Nothing there eats herring. Commodore does.",
                    ["Warm as it is, it's not my supper now. It's his.", NOT_TONIGHT]),
    'iron_hook': ("A hook wants a line, and something to catch.", [HOOK_TAKE, NOT_TONIGHT]),
    'twine': ("Twine won't help there, not without something on the end.", [TWINE_TAKE, NOT_TONIGHT]),
    # first-room panel round 5 (Critic, Designer, Builder): LINE_MADE is the combine's own line, so said here he
    # seemed to tie the knot again; the pool is his fishing line and the shared one
    'hook_line': ("Nothing to fish for there.", [NOT_TONIGHT]),
    'winding_crank': ("The crank goes on the clockwork, and nowhere else.", [CRANK_LOOK, "A crank, and a clock that wants winding."]),
    'lamp_wick': ("The wick goes in the lamp up top, and nowhere else.",
                  ["A new wick, still warm from the cat. Fair trade for a kipper.",
                   "Flat cotton wick, a hand's width, and warm, because a cat slept on it.", NOT_TONIGHT]),
}
# A second name-free line of its own for each item the keeper's room hands him (first-room confirmation panel, Dec 27
# 2026: a three-line pool came round within the minute), said with OWN once both have takes
ITEM_MORE = {
    'wet_matches': "Soaked. They'd only sulk there, same as they sulk everywhere.",
    'dry_matches': "A dozen dry matches and one lamp to light. I'll not waste one there.",
    'wick_scissors': "Sharp enough to part a hair, and nothing there wants parting.",
    'kipper': "That's supper. Supper goes in somebody, not on that.",
    'warm_kipper': "It's hot, and it's his, if I put it where he eats.",
    # Jan 2 2027: the shorter pools the first-room panel's round 4 narrowed, widened again
    'oil_can': "An empty can's no use to anything but the oil butt.",
    'twine': "Tie it there and I've only a knot to show for it.",
    'winding_crank': "Nothing there to wind. The lens is what's stopped.",
    'oil_key': "No keyhole there. Haskell only ever locked the one thing.",
}
def said(own, reuse, more=None):
    """The lines to use: `own` and `more` once each has a take, and the recorded lines in `reuse` (each must have a
    take: a reworded one would go silent, so the build stops instead). The engine says a pool through before it
    repeats a line (ADVENTURE_SCHEMA → Fallbacks), so a wider pool is heard as more answers, not as a shuffle."""
    missing = [t for t in reuse if t not in VOICES]
    if VOICES and missing:
        sys.exit(f'a reused catch-all has no take (audio/voice/voices.json): {missing}')
    return [t for t in (own, more) if t and t in VOICES] + list(reuse)
for it in items:
    it['icon_file'] = f'items/{it["id"]}.png'
    del it['icon']
    it['fallback'] = said(*ITEM_FALLBACK[it['id']], ITEM_MORE.get(it['id']))
    if ON_SELF.get(it['id']) in VOICES:          # his own line for it tried on himself (voiced only)
        it['on_self'] = [ON_SELF[it['id']]]

# What a player tries with two items in hand: answers only (nothing made, nothing used up). Each is said when its
# words have a take (voices.json, by exact text); two whose own line has none yet say a recorded line that means the
# same (the third field) until it does. Three are still captions (STILL_SILENT below lists them for the next batch).
def COMBO(a, b, text, until_taken=None):
    line = text if text in VOICES or not until_taken else said(text, [until_taken])[0]
    return combo(a, b, a, line, consumes=False, **({'voice': VOICES[line]} if line in VOICES else {}))
COMBO_LINES = [
    ('dry_matches', 'lamp_wick', "Light a wick in my fist? It goes in the burner first."),
    ('oil_can_full', 'lamp_wick', "Soak it now and I'll drip kerosene up every step. It goes in dry."),
    ('wick_scissors', 'lamp_wick', "It's new. It wants trimming after it's burned, not before.",
     "The new ones come trimmed from the works. The Board saw to that much."),
    ('dry_matches', 'oil_can_full', "A match and a can of kerosene in the same two hands. That's how keepers end up "
                                    "a line in the Board's report."),
    ('wet_matches', 'oil_can', "Empty can, wet matches. A full set of nothing."),
    ('kipper', 'lamp_wick', "Commodore would eat the wick for the smell alone.",
     "Commodore would only try to eat that too."),
]
COMBOS = [COMBO(*c) for c in COMBO_LINES]
# the one combination that makes something: the twine tied on the lantern hook
COMBOS.append(combo('iron_hook', 'twine', 'hook_line', LINE_MADE, consumes=True, then=[SCORE('line', 1)],
                    **({'voice': VOICES[LINE_MADE]} if LINE_MADE in VOICES else {})))
# what a voice batch would still add (python3 scripts/build_adventure.py --takes-wanted prints it): first the
# combination lines that are still captions, then each line whose place a recorded one is keeping
STILL_SILENT = [c['message'] for c in COMBOS if 'voice' not in c and c['message'] != LINE_MADE]
TAKES_WANTED = STILL_SILENT + [c[2] for c in COMBO_LINES if len(c) > 3 and c[2] not in VOICES] + \
    [own for own in dict.fromkeys([*(own for own, _ in ITEM_FALLBACK.values()), *ITEM_MORE.values()]) if own not in VOICES]

# ── the opening: dropped into the room (setting.wake), then Amos speaking, each line after the last one's voice ─────
# The three recorded lines set the stakes; what the lamp needs is found upstairs, from the lamp and the log.
# He wakes where the line says (round 14: "Dozed off over my letter" was said standing, by a table with no chair):
# asleep on his arms at the table as the room fades in from the opening, sitting up as he says it, then on his feet
# and a step out from the table to his spot (a walk drawn with his walk set, from the chair's front to START).
# Polish round 8 (the reviewer: the step out ended side-on, facing the table, then he turned back to us for his next
# line half a second later, a twitch): the walk ends facing us, as his next line has him anyway.
# Polish round 9: a 0.3 s rise between the seat and the walk, the chair back under him as he stands (it was hidden
# for the whole pose, then came back with him already upright).
WAKE = play_pose(steps=[('doze_asleep', 2.5), ('doze_woken', 2.4), pose_step('doze_rise', 0.3, effects=[SHOW('chair')])],
                 instead_of=['chair'],
                 then=[TRAVERSE([RISE, START], seconds=0.9, sprite_set='walk', facing='down')])
# The wake's lines are pinned to the top (message `position`). Round 17: with only subtitle_avoid deciding, the first
# line sat at the top while he was in the chair (a pose low in the frame), dropped under his boots for the fraction
# of a second he stood at RISE (y 612, above the band's edge) and went back up at START (y 672, under it). His whole
# wake happens in the bottom third of the picture, so its words stay up top from first to last.
TOP = {'position': 'top'}
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True, **TOP), wait=2.4),
    *[BEAT(SAY(t, c, lock=True, **TOP), after_voice=True, wait=0.35) for c, t in OPENING[1:]],
    BEAT(SAY("Up the stairs, and see how bad it is. My matches are soaked through, for a start.", **TOP),
         after_voice=True, wait=0.5))

# The schooner keeps coming while he works: three remarks a few minutes apart, until the lamp is lit. Each sets its
# flag, which shows her nearer in both rooms' windows (STAGES). The third names what the lamp still lacks. They are
# timed lines, so they wait for any line being said.
def SCHOONER(id, at, effects):
    return {'id': id, 'trigger': ALL(AFTER(at), NF('lamp_lit')), 'one_shot': True, 'effects': [SF(id), *effects]}
CLOSE = "Close enough to hail is close enough to hit."
SCHOONER_FIXED = "She's on the ledge, steering by the wrong light. The lens has to turn."   # lit, not wound
events = [
    SCHOONER('schooner_1', 150, [SAY("The schooner's lantern is nearer. She hasn't turned.")]),
    SCHOONER('schooner_2', 330, [SAY("Closer. I can see her hull now, and her lantern swinging as she rolls.")]),
    SCHOONER('schooner_3', 540, [IF([F('flame_lit')], [SAY(SCHOONER_FIXED)], [IF([NF('wick_fitted'), NHAS('lamp_wick')], [SAY(f"{CLOSE} And the lamp up top still has no wick. Move, Amos.")],
                                 [IF([NF('lamp_filled'), NHAS('oil_can_full')], [SAY("I can see her sails now. The lamp's font is still dry, and she's still coming.")],
                                     [IF([NHAS('dry_matches')], [SAY("Near enough to hit the ledge before I've a dry match to strike.")],
                                         [SAY("She's right on the ledge's edge. Up to the lamp, Amos, and strike.")])])])])]),
    # the fourth stage (round 10: the clock stopped rising after the third): her bell heard over the gale in every
    # room, drawn in the white water in each window (schooner_light_4), the Looks gone late. Still no timed death: a fair game.
    SCHOONER('schooner_4', 720, [*SFX('ship_bell'),
                                 SAY("That's her bell. She's in the broken water now, one more sea from the ledge.")]),
]
# ── the opening cinematic (setting.intro_scenes, about 24 s): four scenes that blend, read by the narrator ───────
# The platform standard (owner, Dec 19 2026: "a good 20 to 30 second narrated intro, multi-scene", Follow the Water's
# the model): back story first, then what happened, then the first room. No new picture:
#   1. The lead-in: the win card's own shot with the lamp lit (backgrounds/intro_sea_lit.webp, no schooner), the
#      camera easing back off the lantern in the rain while the narrator says where, when and who. Dissolves into
#   2. the keeper's room, Amos asleep over his letter (the wake pose's first frame, every sprite the room shows at the
#      start), a slow push in on him while the narrator says he dozed off (first-room panel, Dec 27 2026: the line was
#      said over the tower's outside). Dissolves into
#   3. the tower dark (backgrounds/intro_sea.webp, build_intro.py). Sea fog, and the schooner, a silhouette with her
#      stern lantern lit, comes on toward the ledge sounding her fog horn (a slow push in toward her), IN the water
#      (the sea band drawn in front of her hull, owner, Dec 17 2026). A thunderclap shakes the shot, and the lightning's flash
#   4. cuts to the keeper's room as play begins: his figure asleep and every sprite the room shows at the start, so
#      nothing pops at the cut; then Amos's own voiced opening lines. The narrator's lines are INTRO_LINES, above.
INTRO_ART = json.load(open(os.path.join(SCN, 'sprites/intro.json'), encoding='utf-8')) if have('sprites/intro.json') else {}
def _isheet(name, **kw):
    a = INTRO_ART[name]
    return {'file': a['file'], 'frame_width': a['frame_width'], 'frame_height': a['frame_height'],
            'columns': a['columns'], 'scale': 2.0, **kw}
def _shown_at_start(o):
    """A sprite the room shows as play begins: visible, and its visible_when true with every flag unset."""
    if 'sprite' not in o or o.get('initially_visible') is False or o.get('visible') is False:
        return False
    return all(c['type'] == 'flag_not' for c in o.get('visible_when', []))

def _landing(sp, at, frames=None, row=0):
    """An intro sprite that draws exactly as the room draws `sp`: its sheet, size and frames (columns of `row`), with
    the room's sprite filter unless the sprite has its own (the intro draws pixel art nearest-neighbour, like the rooms)."""
    filt = SPRITE_FILTER if sp.get('filter') is None else sp['filter']
    seq = frames or sp.get('sequence')
    return {'file': sp['file'], 'frame_width': sp['frame_width'], 'frame_height': sp['frame_height'],
            'columns': sp.get('columns', 1), **({'rows': sp['rows']} if sp.get('rows', 1) > 1 else {}),
            'frame_rate': 0 if frames else sp.get('frame_rate', 0), **({'frames': seq} if seq else {}),
            **({'row': row} if row else {}),
            'scale': sp.get('scale', 2.0), 'at': at, **({'filter': filt} if filt and filt != 'none' else {})}

def _sea_band(name):
    """The shot's own sea from the schooner's waterline down past her keel, drawn after her (build_intro.py), so the
    bottom third of her hull is under the water (owner, Dec 17 2026: she floated above it)."""
    if name not in INTRO_ART:
        return []
    b = INTRO_ART[name]
    return [{'file': b['file'], 'frame_width': b['frame_width'], 'frame_height': b['frame_height'], 'columns': 1,
             'frame_rate': 0, 'scale': 2.0, 'at': b['at']}]

def intro_scenes():
    if not INTRO_ART or not have('backgrounds/intro_sea.webp'):
        return []
    NL = [NARR(c, t) for c, t in INTRO_LINES]
    rain = {'type': 'particles', 'motion': 'fall', 'area': [0, 0, 960, 720], 'count': 70, 'size': 2,
            'color': [170, 196, 214], 'alpha': 0.4, 'speed': 520}
    lit = []
    if have('backgrounds/intro_sea_lit.webp'):
        lit = [{'background': 'backgrounds/intro_sea_lit.webp',
                'loop': 'audio/ambient_room.mp3',
                # the keeper's sea-song from the first frame (ducked under David by the intro's mixer); no scene after
                # this names another, so it plays through the thunderclap and is handed to the room still playing
                'music': MUSIC['theme'], 'music_volume': 0.3,
                'fade_in': 2.0,
                # in close on the lantern, easing back to the whole tower and its beam over the sea, and settled on the
                # dark shot's own framing before the dissolve starts (polish round 1: still at 1.02 and moving, the
                # two seas, rocks and horizon doubled through the cross-fade)
                'camera': {'from': {'zoom': 1.22, 'x': -150, 'y': -60}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0},
                           'seconds': 10.5},
                'ambient_lighting': {'lights': [{'x': 0.235, 'y': 0.16, 'radius': 0.09, 'color': [255, 226, 150],
                                                 'alpha': 0.35, 'pulse_speed': 0.7, 'pulse_amount': 0.2}]},
                'effects': [rain,
                            # the gale's spray off the ledge, at the tower's foot
                            {'type': 'particles', 'motion': 'rise', 'area': [300, 560, 200, 60], 'count': 12,
                             'size': 4, 'color': [214, 228, 236], 'alpha': 0.4, 'speed': 30}],
                'lines': [{**NL[0], 'pause': 0.8}, {**NL[1], 'pause': 0.2}],
                'hold': 11.0, 'tail': 0.2,
                # into the keeper's room, where he has nodded off over his letter
                'transition': 'dissolve', 'transition_seconds': 1.6}]
    # every sprite the room shows at the start except the chair, which the first frame of his wake pose stands in
    # for (WAKE's instead_of): he is asleep at the table, the pose's own first frame
    figures = sorted((o for o in down + list(life.values()) if VIEW_OF.get(o['id']) == 'room' and _shown_at_start(o)
                      and o['id'] != 'chair'), key=lambda o: o['position']['y'])
    asleep = _by_id['doze_asleep']
    room_sprites = ([{**_landing(o['sprite'], [o['position']['x'], o['position']['y']]), 'fade': 0} for o in figures]
                    + [{**_landing(asleep['sprite'], [asleep['position']['x'], asleep['position']['y']]), 'fade': 0}])
    # 2. him asleep at the table (first-room panel, Dec 27 2026, the Director: "dozed off" was said over the tower's
    # outside, and scenes 1 and 2 framed the same tower): the room as play will find it, a slow push in on the keeper
    # while the narrator says it; then a dissolve out to the dark tower
    ax, ay = asleep['position']['x'], asleep['position']['y']
    dozing = {'background': PAINTING,
              'loop': 'audio/ambient_room.mp3',
              'sprites': room_sprites,
              'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0},
                         # toward his head on the table (x, y: the view's centre less the frame's, kept inside the
                         # painting at this zoom by the player's coverCamera)
                         'to': {'zoom': 1.18, 'x': max(-70, ax - 480), 'y': min(50, ay - 130 - 360)},
                         'seconds': 5.0},
              'lines': [{**NL[2], 'pause': 0.2}],
              'hold': 3.6, 'tail': 0.1,
              'transition': 'dissolve', 'transition_seconds': 1.6}
    a = INTRO_ART['schooner']
    sea = {'background': 'backgrounds/intro_sea.webp',
           'loop': 'audio/ambient_room.mp3',
           **({} if lit else {'fade_in': 1.4}),
           'sprites': [_isheet('schooner', frame_rate=1.5, at=a['start'],
                               move={'to': a['end'], 'seconds': 5.2, 'delay': 0.2}, bob={'amount': 2, 'period': 2.6}),
                       *_sea_band('sea_band')],
           'sounds': [{'file': 'audio/intro_foghorn.mp3', 'delay': 0.8, 'volume': 0.8},
                      {'file': 'audio/intro_thunder.mp3', 'delay': 5.0}],
           'effects': [rain, {'type': 'shake', 'amount': 4, 'delay': 5.0, 'until': 5.5}],
           # a slow push in toward the ledge and the schooner coming on (first-room panel round 2, the Director: it
           # framed the tower exactly as scene 1 ended, lit then dark); the dark lantern stays in frame
           'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.12, 'x': 50, 'y': 30}, 'seconds': 5.4},
           'lines': [{**NL[3], 'pause': 0.5}],
           'hold': 5.4, 'tail': 0.1, 'transition': 'flash'}
    room = {'background': PAINTING,
            'loop': 'audio/ambient_room.mp3',
            'fade_in': 0.5,
            # polish round 4 (the reviewer: the sleeping keeper see-through over the drawn room a moment after the
            # flash): each sprite's own 0.4 s fade-in off, so the room and everything in it come up together
            'sprites': room_sprites,
            'hold': 1.6, 'tail': 0, 'transition': 'cut'}
    return [*lit, dozing, sea, room]
INTRO = intro_scenes()

PAYOFF_SCENE_HOLD = 3.6
def payoff_cutscene():
    """setting.cutscenes.lamp_lit: the opening's shot answered. The lamp lit and its beam on the water
    (backgrounds/intro_sea_lit.webp), the schooner full size in it, gold in the light, going about and running off to
    the right until she is gone into the rain (so the win card's closer picture is a new beat), her bell; the finale under it."""
    if 'schooner_lit' not in INTRO_ART or not have('backgrounds/intro_sea_lit.webp'):
        return {}
    a = INTRO_ART['schooner_lit']
    ship = {'file': a['file'], 'frame_width': a['frame_width'], 'frame_height': a['frame_height'], 'columns': 1,
            'frame_rate': 0, 'scale': 2.0, 'at': a['at'], 'bob': {'amount': 2, 'period': 2.4},
            # polish round 5 (the reviewer: her own 0.9 s fade-in showed the clouds and the painted beam through her
            # sails, a ghost ship): solid from the first frame (the scene's fade up from black dims all of it alike),
            # and no fade out either: she sails clean off the right edge (her bow past x 1020 by 4.8 s)
            'move': {'to': [a['at'][0] + 420, a['at'][1]], 'seconds': 4.4, 'delay': 0.4}, 'fade': 0}
    return {'lamp_lit': [{'background': 'backgrounds/intro_sea_lit.webp', 'loop': 'audio/ambient_room.mp3',
                          'fade_in': 0.6, 'sprites': [ship, *_sea_band('sea_band_lit')],
                          # the same file the game's music turns to on lamp_lit, so it carries on into the card
                          'music': MUSIC['lit'], 'music_loop': False, 'music_volume': 0.3,
                          **({'sounds': [{'file': 'audio/ship_bell.mp3', 'delay': 1.2}]} if have('audio/ship_bell.mp3') else {}),
                          'effects': [{'type': 'particles', 'motion': 'fall', 'area': [0, 0, 960, 720], 'count': 50,
                                       'size': 2, 'color': [170, 196, 214], 'alpha': 0.3, 'speed': 520}],
                          # polish round 3 (the reviewer: about 1.5 s of empty sea after her stern left the frame
                          # before the card): the card fades in over her going (she clears the frame about 4.2 s in)
                          'hold': PAYOFF_SCENE_HOLD, 'tail': 0, 'transition': 'fade'}]}
CUTSCENES = payoff_cutscene()

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death') if have(f'audio/{k}.mp3')}

# Hints: the LAST matching one is shown, so the order is least to most urgent. Each nudges first, then answers. Both
# rooms share the item hints; each room adds where to go. `down`: said in the keeper's room, where the stove is.
def shared_hints(down=False):
  return [
    # first: it holds from the start (the matches are in his pocket), and hints are last-match, so listed later it
    # hid every other hint until the matches were dry (round 19, the Player; the early-hint lint now checks it)
    H("Set the wet matches on the hot stove to dry.", [HAS('wet_matches')],
      nudge="Wet matches want heat, and I know what's hot in here." if down else
            "Wet matches want heat. The stove downstairs has plenty."),
    H("Commodore eats from his dish, not from a hand. Put my kipper in his dish by the stove.",
      [cat_on_box, F('lamp_seen')], nudge="Commodore doesn't move for words. He moves for supper."),
    H("He turns his nose up at cold herring. Warm the kipper on the stove first, then put it in his dish.",
      [cat_on_box, HAS('kipper'), NF('kipper_warm')], nudge="On the Mary Pell the cook warmed his kippers."),
    H("He's off the box. Take a wick.", [F('cat_fed'), NHAS('lamp_wick'), NF('wick_fitted')],
      nudge="The wick box is free."),
    H("Haskell's notice, under the shelf downstairs, says where he keeps the oil key.",
      [tap_locked, NF('read_notice'), F('lamp_seen')],
      nudge="The oil butt is padlocked. Haskell left word about it somewhere on the wall."),
    H("The green Instructions are on the watch room shelf, by the fog desk. One fold is pasted shut: the wick "
      "scissors will open page fourteen.", [tap_locked, F('read_notice'), NHAS('oil_key'), HAS('wick_scissors')],
      nudge="Haskell's book has never been opened. Something I carry cuts."),
    H("The green book's fold wants a blade. My wick scissors are on the table downstairs, by the reading lamp.",
      [tap_locked, F('read_notice'), NHAS('oil_key'), NHAS('wick_scissors')],
      nudge="Haskell's book has never been opened. I put something sharp down at supper."),
    H("Use the brass key on the padlock on the oil butt's tap.", [HAS('oil_key')],
      nudge="A brass key, and a padlock on the tap."),
    H("The empty oil can is in the watch room, halfway up the stair, on the boards by the chimney crate.",
      [tap_open, NHAS('oil_can'), NHAS('oil_can_full'), NF('lamp_filled')],
      nudge="The tap's open. Now I need something to fill. I had the can at noon, on my way down."),
    H("Fill the empty can at the oil butt's tap, downstairs.", [tap_open, HAS('oil_can')],
      nudge="An empty can, and an open tap."),
    H("The matches on the stove are dry. Take them.", [F('matches_dry'), NHAS('dry_matches')],
      nudge="The matchbox on the stove has stopped steaming."),
    # the clockwork (it matters once he has seen it, or lit the lamp and seen the lens stand still)
    H("The crank went down the weight tube. It has a little door in the watch room.",
      [F('clock_seen'), NF('tube_open'), NHAS('winding_crank'), NHAS('hook_line'), NF('clock_wound')],
      nudge="Something's still down that weight tube."),
    H("Tie the watch room's twine to the lantern hook by the lamp.",
      [F('tube_open'), NF('crank_found'), NHAS('hook_line')], nudge="My arm won't reach. A hook on a string would."),
    # the tube opened before the clock was seen (round 20, the Player: nothing pointed up the stair to what it drives)
    H("The weight tube drops from the clockwork under the lens. Look at the clockwork in the lamp room.",
      [F('tube_open'), NF('clock_seen'), NF('crank_found')],
      nudge="That tube runs up to the lamp room. Whatever it drives is up there."),
    H("Lower the hook and line into the weight tube in the watch room.", [HAS('hook_line')],
      nudge="A hook and line, and a crank at the foot of a tube."),
    H("Fit the winding crank on the clockwork under the lens, and wind it.", [HAS('winding_crank')],
      nudge="A crank, and a clock that wants winding."),
  ]
DOWN_HINTS = [
    H("Go up the spiral stair and look at the lamp.", nudge="The light's out up top. I should see what it needs."),
    *shared_hints(down=True),
    H("The lamp wants trimming first, and my wick scissors are on the table, by the reading lamp.",
      [F('lamp_seen'), NF('wick_trimmed'), NHAS('wick_scissors')], nudge="The stub upstairs wants cutting out."),
    H("Up the stairs with the wick, the full can and the dry matches.",
      [HAS('dry_matches'), F('lamp_seen'), ANY(HAS('lamp_wick'), F('wick_fitted')),
       ANY(HAS('oil_can_full'), F('lamp_filled'))], nudge="Wick, oil, match. That's everything. Up I go."),
]
MID_HINTS = [
    H("Up the stair to the lamp room, and look at the lamp.", nudge="The light's out up top. I should see what it needs."),
    *shared_hints(),
    H("Up the stair with the wick, the full can and the dry matches.",
      [HAS('dry_matches'), ANY(HAS('lamp_wick'), F('wick_fitted')), ANY(HAS('oil_can_full'), F('lamp_filled'))],
      nudge="Wick, oil, match. That's everything. Up I go."),
]
OUT_HINTS = [
    H("Back inside. Waving won't turn her; only the lamp will.", nudge="She can't see me. She could see a light."),
    *shared_hints(),
]
UP_HINTS = [
    H("Look at the lamp in the lens: it says what it needs.", nudge="The lamp's the reason I'm up here."),
    *shared_hints(),
    H("The log on the shelf gives the order: trim, wick, fill, light.", [F('lamp_seen'), NF('log_read')],
      nudge="The log says what the Board wants done, every night."),
    H("My wick scissors are on the table in the keeper's room. Bring them up and trim the burnt stub out.",
      [F('lamp_seen'), NF('wick_trimmed'), NHAS('wick_scissors')], nudge="The stub wants cutting out, and I left the "
      "scissors at supper."),
    H("Use the wick scissors on the lamp to trim the stub.", [F('lamp_seen'), NF('wick_trimmed'), HAS('wick_scissors')],
      nudge="The stub won't come out by itself."),
    H("Put the new wick in the lamp.", [F('wick_trimmed'), NF('wick_fitted'), HAS('lamp_wick')],
      nudge="A clean burner, and a wick in my pocket."),
    H("Pour the full can into the lamp.", [HAS('oil_can_full')], nudge="The font's dry, and the can's full."),
    H("Strike a dry match at the lamp.", [*LAMP_READY, HAS('dry_matches')], nudge="Wick in, font full. One strike."),
]

# the card's picture count and cost, counted from the record of every call (round 19, the Builder: a hand string said
# 25 calls and $1.65 after the count had grown)
PICTURES = json.load(open(os.path.join(SCN, 'scripts', 'prompts', 'pictures.json'), encoding='utf-8'))['pictures']
PICTURES_USD = sum(p.get('usd_est', 0) for p in PICTURES)

adventure = {
    'schema_version': '1.0',
    'metadata': {
        "id": "halfmoon-ledge",
        "title": "The Light at Halfmoon Ledge",
        "description": ("Maine, November 1891. Keeper Amos Pell nods off over a complaint to the Lighthouse Board and "
                        "wakes to find the light out and a schooner steering for the ledge. At the top of the spiral "
                        "stair the lamp is burned to a stub; at the foot, the Board's inspector has padlocked the oil. Forty "
                        "gallons of kerosene, a hot stove and a November gale: a careless keeper won't see morning."),
        "tagline": "The lamp is dark, a gale is rising, and a schooner is making for the ledge.",
        "difficulty": "medium",
        "estimated_minutes": 20,
        "difficulty_rating": 4,
        "play_time": "15-25 min",   # a first play; the direct route replayed with its voices is 8.4 min (Dec 20 2026)
        "tags": ["theme: lighthouse", "theme: 1890s Maine", "style: pixel art", "feature: four rooms",
                 "feature: fully voiced", "feature: fair deaths"],
        "version": "2.1",
        "lint": {"hud_words": True, "pose_hands": POSE_HANDS, "secrets_off_route": True, "locale": "en-US", "pickups": True, "early_hint": True, "pose_outlasts_line": True,
                 "told_deed": True,   # round 24: every first-person deed shown on him (the sash, the pour, the lean)
                 "climax_hold": True,   # round 24: his mouth on every pose; the climax held
                 # polish round 7: Over the Rail's sheet (build_rail.py) draws him shouting, his mouth already open on
                 # the waving and capless frames, and the topple's face is a grimace mid-fall: no talk overlay over them
                 "pose_mouth": {'allow': ['rail_wave', 'rail_capless', 'rail_topple']},
                 # the cap blown off the keeper's head (polish round 7) flies back across the schooner's far lantern
                 # for a second in the death: one moment's flight, not two stages of one thing
                 "stage_sprites": {'g_schooner_light_3+cap_blown': "the cap's flight crosses the far lantern for a second"},
                 # a deed pose done long before the line telling it (round 21: the fishing). Accepted: the matchbox set
                 # on the stove and the can lifted from under the table are done in a second; the line after is his
                 # comment on the thing, not the deed told ("I stand the matchbox on the stove top. A hot box...")
                 "pose_short_of_line": {"allow": ["stove", "oil_can_spot", "matches_spot"]},
                 # the arrival at the hatch's right edge stands him in the hatch's own glow (a light drawn as a sprite,
                 # not a thing); round 21 put him there, beside the hatch he climbed, clear of the clockwork
                 "stand_spot": {"arrive:lamp_room:372,700": "in the hatch's glow, a light, not a thing: beside the hatch he climbed, clear of the clockwork"},
                 # tools/check-edge-copies.py: the keeper's room and the watch room are the same spiral stair's
                 # two landings, drawn as one stair on purpose
                 "edge_copies": {"room|watch_room": "one spiral stair seen from its two landings, by design"},
                 # polish round 4: the cat's stand spot is CAT_SPOT, clear of him; the Hand and Move kneels are drawn at
                 # BOX_SPOT, which those two walk to themselves (in_place, a from_here walk) before the kneel plays
                 "pose_fit": {"kneel_reach": "played only after a from_here walk to BOX_SPOT, its own anchor",
                              "kneel_box": "played only after a from_here walk to BOX_SPOT (the box's stand spot is BARREL_SPOT, clear of the cat)",
                              "kneel_tap": "played only after TO_TAP's from_here walk to TAP_SPOT (the tap's stand spot is BARREL_SPOT)",
                              "kneel_fill": "played only after TO_TAP's from_here walk to TAP_SPOT (the tap's stand spot is BARREL_SPOT)"},
                 # every line on the winning route has a take: a reworded one now fails the showcase row
                 "route_voiced": True},
        "generated_by": "scripts/build_adventure.py",
        "audience": "all",
        # no made_by (first-room panel round 5, the Critic): the card says "Made with Adventure Engine", as the
        # Marguerite's does, and the credits below carry the disclosure (User Preferences: no AI-maker line on cards)
        "made_note": ("An AI agent wrote the story, the puzzles and the code, made every picture through the Gemini "
                      "API, gave Amos and the narrator their voices through ElevenLabs, and made the sounds in code. "
                      "The music was made for this game with ElevenLabs Music, from a direction a person chose: a "
                      "keeper's sea-song, kept low. Its first "
                      "version, one room on a 320x180 grid, was a foundation. "
                      "The rest came from a person playing it and saying what felt off: it was redrawn on the finer "
                      "480x270 grid, the watch room, the lamp room and the gallery were added up the stair, the stair "
                      "climbs cut to a step or two, and the schooner was set in the sea where she belongs."),
        "made_prompt": ("A super, super small single-room adventure: an old lighthouse keeper on a stormy night on "
                        "the 1890s Maine coast, in 1990 pixel art."),
        "rooms": 4,
        # plain, short credits (first-room panel round 2, the Critic: the bracketed list of the owner's fixes read like
        # a changelog; that story is in docs/HISTORY.md)
        "credits": ("An AI agent laid the foundation: the story, the puzzles, the code and the picture prompts. People "
                    "then played it over many rounds, judged the art and the staging, and chose the voices and the "
                    "music. Pictures by Google Gemini. Voices, music and sound effects from ElevenLabs: Amos, an old "
                    "and cranky Down East voice, and David, the platform narrator."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
        # the lit lantern sits 13% down the tall cover: a wide phone card keeps that band, not the tower's middle
        # (first-room panel, Dec 27 2026, the Director: the phone card showed only stones)
        'cover_focus': 10,
    },
    'setting': {
        "initial_view": "room",
        "ambient_text": "The keeper's room at the foot of Halfmoon Ledge Light, on a night of rain.",
        "pixel_art": {"width": 480, "height": 270},
        "subtitle_style": "box",
        # the talk box goes to the top while he stands under it (round 10: near the front of the keeper's room it hid
        # his boots and shins, where his deed is): the schema's own switch, no player change
        "subtitle_avoid": True,
        "exit_hints": True,
        "fallbacks": {
            "look": ["Granite and damp. The Board's finest.", "Nothing there I haven't looked at a thousand times."],
            "hand": ["That can stay where it is.", "Not tonight. I've a lamp to light."],
            # a pool, said in turn (first-room panel, Dec 27 2026: one line on nine things came round three times a minute)
            "talk": ["I've talked to worse on this rock, but not tonight.",
                     "Talking to the furniture. The Board would call that a symptom.",
                     "It doesn't answer. Neither does the Board.",
                     "Nineteen years alone out here, and I still wait for an answer."],
            "move": ["That stays where it is. I'm the one who has to move tonight."],
            # no item reaches these (each has its own pool, ITEM_FALLBACK), but if one ever does it is still said
            "use_item": [NOT_TONIGHT, STAYS],
            "combine": ["Those two have nothing to say to each other."],
            # a Talk on nothing and a Hand or Talk on Amos in his own words (first-room confirmation panel, Dec 27
            # 2026: the showcase checklist's hero-words row; a Hand on him said the empty-ground line): empty.talk
            # reuses a recorded talk line, self.hand and self.talk are their own takes (amos_380, amos_381)
            "empty": {"look": ["Granite. The Board's finest."], "hand": ["Nothing there but wall."],
                      "talk": ["Nineteen years alone out here, and I still wait for an answer."]},
            "self": {"look": ["Amos Pell, keeper. Sixty-three, and every year of it in my knees. My brother sailed "
                              "the Mary Pell; when she was sold, her cat came ashore with me."],
                     "hand": ["Still all here. Cold hands, wet socks, and a lamp up top that won't light itself."],
                     "talk": ["Talking to myself again. Nineteen years on this rock, and I'm still the best company "
                              "out here."]},
        },
        'max_score': 26,
        'max_bonus': 10,        # the asides (ASIDE_CUE says ten; check_asides() counts them)
        'bonus_format': "Keeper's asides heard: {bonus} of {max_bonus}",
        'bonus_none': "Amos had {max_bonus} more things to say about this tower, if you'd asked.",
        'verb_nudge': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0.4, 'fade_seconds': 2.0},
        **({'intro_scenes': INTRO, 'intro_title': False} if INTRO else {}),
        **({'cutscenes': CUTSCENES} if CUTSCENES else {}),
        # first-room panel round 3 (the Critic, the Player, the Polish Lead: "on the right" was said aloud while the
        # Items tab sat top-left, the stair filling the right edge, or under the picture at 1016x900): no side named
        'item_tip': VOICED_TIP(ITEM_TIP),
        # Secrets for replay (owner, Dec 21 2026): curious deeds off the winning route, named by the deed, read only
        # from flags the game already sets (no condition reads a secret, and the proof leaves them out)
        'secrets_label': "Keeper's secrets",
        'secrets': SECRETS,
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
        # The recorded score (make_audio.py; owner, Dec 20 2026: "a keeper sea-song, just to keep it low key", a second
        # piece to break it up). The sea-song is the theme: it starts under the opening and carries on into the
        # keeper's room (the same file, so the player hands it over without a restart), and plays in the watch room
        # and the lamp room. The gale, the same band urgent, is kept for where the storm is: out on the gallery (that
        # view's own `music`), and in every room once she is in the broken water (schooner_4, twelve minutes in: most
        # players never hear it indoors, and nobody hears it for long). When the lamp catches, the sea-song comes back
        # from its fiddle's climb (lamp_lit.mp3: the same loop turned to bar 8) and carries on under the card.
        # Heard about -36 LUFS (-23 at 0.22), Follow the Water's level, under the voices' -17.
        'music': MUSIC['theme'], 'music_volume': 0.22,
        'music_variants': [{'when': [F('lamp_lit')], 'music': MUSIC['lit']},
                           {'when': [F('schooner_4')], 'music': MUSIC['gale']}],
    },
    'views': [{
        'id': 'room', 'name': "The Keeper's Room", 'background_key': 'room', 'background_file': PAINTING,
        'objects': [o['id'] for o in objects if VIEW_OF[o['id']] == 'room'],
        'character': {'x': START[0], 'y': START[1], 'facing': START_FACING, 'sprite_set': 'idle'}, 'fallbacks': VIEW_SELF(),
        'walk_area': walk_down,
        'ambient_lighting': {'flicker': False, 'lights': LIGHTS},
        'sprite_filter': SPRITE_FILTER,
        'particles': [
            # the storm: lightning now and then, lighting the window's glass and nothing else (round 8 polish: a
            # round glow spilled past the arch onto the stones as a hard-edged disc; `shape: "fill"` lights the region)
            {'kind': 'flash', 'shape': 'fill', 'region': WINDOW_GLASS, 'first': 6,
             'every': [10, 18], 'size': 8, 'opacity': 0.22, 'period': [0.25, 0.4]},
            # rain on the glass
            {'kind': 'drift', 'region': {'x': 256, 'y': 172, 'width': 82, 'height': 200}, 'count': 6, 'angle': 100,
             'spread': 4, 'speed': 170, 'sway': 0, 'period': [1.0, 1.6], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
            # steam off the wet matchbox drying on the stove: rising from the box's top, wherever MATCHBOX_AT stands it
            # (round 23, the panel: its near-white was lost on the pale wall behind it at 1x: a darker, cooler
            # blue-grey that reads on the wall and on the stove's dark alike)
            # round 24 (the panel: single dots, easy to miss): soft puffs that grow as they rise off the box
            {'kind': 'drift', 'region': {'x': MATCHBOX_AT[0] - 12, 'y': MATCHBOX_AT[1] - 60, 'width': 30, 'height': 62}, 'count': 14, 'angle': -90,
             'spread': 10, 'speed': 14, 'sway': 3, 'period': [2.0, 3.2], 'size': [4, 6], 'grow': 1.8, 'shape': 'puff',
             # polish round 4 (the reviewer: that blue-grey was the stones' own colour, mean (69, 74, 103) behind the
             # box, so not one puff read in 15 s at 200%): the kipper's pale warm grey, which reads on stone and iron, and
             # more of them, so a puff is always rising
             'opacity': 0.7, 'color': [214, 210, 200], 'first': 0, 'when': [F('matches_drying'), NF('matches_dry')]},
            # and off the kipper while it warms there (polish round 1), the same puffs, a little warmer grey
            {'kind': 'drift', 'region': {'x': KIPPER_STOVE_AT[0] - 14, 'y': KIPPER_STOVE_AT[1] - 66, 'width': 30, 'height': 62}, 'count': 9, 'angle': -90,
             'spread': 10, 'speed': 16, 'sway': 3, 'period': [1.8, 2.8], 'size': [5, 8], 'grow': 1.8, 'shape': 'puff',
             # polish round 3: a warm pale grey (its blue-grey was the wall's own colour: no one saw it)
             'opacity': 0.6, 'color': [206, 198, 186], 'first': 0, 'when': [F('kipper_warming')]},
            # and it spits (polish round 3, the reviewer: "till it spits" with a hiss and nothing seen): little hot
            # specks of fat jumping off it and falling back on the iron
            {'kind': 'sparks', 'region': {'x': KIPPER_STOVE_AT[0] - 10, 'y': KIPPER_STOVE_AT[1] - 8, 'width': 20, 'height': 6},
             'count': 4, 'every': [0.3, 0.8], 'angle': -90, 'spread': 50, 'speed': 120, 'gravity': 520,
             'period': [0.35, 0.6], 'size': 3, 'opacity': 0.95, 'color': [255, 230, 168], 'first': 0.2,
             'when': [F('kipper_warming')]},
            # round 24 (the panel: the deaths were told over him standing still): the fire and the sea the death
            # words name, from the blast's first frame (flags set on the blast step, read by nothing else)
            *[e for (x, y, w, h, flag) in [(118, 380, 150, 70, 'stove_blaze'), (398, 318, 52, 86, 'reading_lamp_blaze'),
                                         (668, 360, 130, 100, 'butt_blaze')] for e in [
                # flames: a tall region (a drift fades within 20 units of its edges), big puffs, no growth (a growing
                # drift is born at the region's foot, where it is faded out) and no `first` (full at once): the first
                # try read as a few sparks
                # polish round 9 (the reviewer: overlapping see-through puffs read as soft bokeh at 200%): three
                # opaque flame colours stacked rim, body, core (FLAME), each its own emitter drawn over the last
                *FLAME({'x': x - 10, 'y': y - 70, 'width': w + 20, 'height': h + 110},
                       {'x': x + w // 6, 'y': y - 30, 'width': w * 2 // 3, 'height': h + 60}, flag),
                {'kind': 'sparks', 'region': {'x': x, 'y': y, 'width': w, 'height': h // 2}, 'count': 14,
                 'every': [0.3, 0.7], 'first': 0, 'speed': 190, 'layer': 'front', 'when': [F(flag)]}]],
            # the sash thrown up: the sea comes in through the window, green-white, across the floor
            {'kind': 'drift', 'region': {'x': 248, 'y': 170, 'width': 330, 'height': 520}, 'count': 90, 'angle': 62,
             'spread': 14, 'speed': 340, 'sway': 0, 'period': [0.6, 1.1], 'size': [2, 4], 'opacity': 0.85,
             'color': [196, 226, 222], 'first': 0, 'layer': 'front', 'when': [F('sash_open')]},
            # the leak over the coat hook (first-room panel round 2, the Designer: the hook's Look and his letter name
            # it, and nothing dripped): a drop off the ceiling boards every few seconds onto the nail, and one off the
            # nail now and then, whole game pixels (the engine draws particles on the grid in a pixel-art game)
            # First-room panel round 3 (the Designer and the Director: at 100% the 3-unit grey-blue drop was a speck on
            # the same grey-blue stone): a 4-unit pale highlight on a fixed beat (every 3.2 s, the fall 1.1 s), and a
            # splash of three flecks off the hook's shaft as each one lands (`first` 0.6 + 1.1, the same beat)
            {'kind': 'sparks', 'region': {'x': 184, 'y': 70, 'width': 4, 'height': 2}, 'count': 1,
             'every': [3.2, 3.2], 'first': 0.6, 'angle': 90, 'spread': 0, 'speed': 10, 'gravity': 300,
             'period': [1.1, 1.1], 'size': 4, 'opacity': 1, 'color': [215, 235, 250]},
            {'kind': 'sparks', 'region': {'x': 180, 'y': 258, 'width': 10, 'height': 3}, 'count': 3,
             'every': [3.2, 3.2], 'first': 1.7, 'angle': -90, 'spread': 70, 'speed': 70, 'gravity': 420,
             'period': [0.22, 0.3], 'size': 2, 'opacity': 1, 'color': [215, 235, 250]},
            {'kind': 'sparks', 'region': {'x': 186, 'y': 268, 'width': 3, 'height': 2}, 'count': 1,
             'every': [4.5, 8.0], 'first': 2.5, 'angle': 90, 'spread': 0, 'speed': 20, 'gravity': 300,
             'period': [0.5, 0.6], 'size': 3, 'opacity': 0.95, 'color': [200, 224, 242]},
            # the window warning (first-room panel round 2): the gale's spray driven in through the inch under the
            # lifted sash, across the sill and onto the floor, from "Spray comes" to the slam
            {'kind': 'sparks', 'region': {'x': 256, 'y': 366, 'width': 84, 'height': 8}, 'count': 9,
             'every': [0.12, 0.28], 'first': 0, 'angle': 25, 'spread': 30, 'speed': 230, 'gravity': 430,
             'period': [0.45, 0.8], 'size': [3, 5], 'opacity': 0.95, 'color': [222, 240, 236], 'layer': 'front',
             'when': [F('window_spray')]},
            # polish round 7 (the reviewer: no sea came in, the window never opened): spray bursting in through the
            # open foot of the window from "tears it out", and on "the next sea" a solid green sea pouring over the
            # sill at him (sea_in)
            {'kind': 'sparks', 'region': {'x': 256, 'y': 318, 'width': 80, 'height': 56}, 'count': 22,
             'every': [0.15, 0.35], 'first': 0, 'angle': 20, 'spread': 40, 'speed': 260, 'gravity': 380,
             'period': [0.5, 0.9], 'size': [4, 7], 'opacity': 0.95, 'color': [222, 240, 236], 'layer': 'front',
             'when': [F('sash_open')]},
            {'kind': 'drift', 'region': {'x': 250, 'y': 330, 'width': 110, 'height': 300}, 'count': 40, 'angle': 70,
             'spread': 18, 'speed': 260, 'sway': 0, 'period': [0.4, 0.8], 'size': [10, 18], 'shape': 'puff',
             'opacity': 0.9, 'color': [92, 168, 150], 'layer': 'front', 'when': [F('sea_in')]},
            {'kind': 'sparks', 'region': {'x': 256, 'y': 340, 'width': 90, 'height': 40}, 'count': 30,
             'every': [0.1, 0.25], 'first': 0, 'angle': 30, 'spread': 50, 'speed': 320, 'gravity': 420,
             'period': [0.5, 0.9], 'size': [5, 9], 'opacity': 1, 'color': [236, 248, 244], 'layer': 'front',
             'when': [F('sea_in')]},
            # Flash Point (polish round 7, the reviewer: no drip and no flare on the stove until the blast): kerosene
            # running off the can's foot onto the stove top's corner from "runs down", catching on "finds the iron"
            # (polish round 8: from under the tipped can's lip over the top, keeper_pour_stove's STOVE_FILL)
            {'kind': 'sparks', 'region': {'x': 217, 'y': 446, 'width': 6, 'height': 4}, 'count': 3,
             'every': [0.18, 0.3], 'first': 0, 'angle': 95, 'spread': 6, 'speed': 30, 'gravity': 260,
             'period': [0.3, 0.45], 'size': 4, 'opacity': 1, 'color': [232, 176, 64], 'when': [F('stove_drip')]},
            *FLAME({'x': 196, 'y': 380, 'width': 50, 'height': 92}, {'x': 204, 'y': 400, 'width': 34, 'height': 72},
                   'stove_flare', small=True),
            {'kind': 'sparks', 'region': {'x': 198, 'y': 446, 'width': 30, 'height': 10}, 'count': 6,
             'every': [0.2, 0.4], 'first': 0, 'speed': 140, 'layer': 'front', 'when': [F('stove_flare')]},
            # Topped Up: the flame jumping up the reading lamp's chimney on "finds the flame"
            *FLAME({'x': 392, 'y': 230, 'width': 64, 'height': 180}, {'x': 402, 'y': 250, 'width': 44, 'height': 160},
                   'lamp_flare', small=True, speed=80),
            {'kind': 'sparks', 'region': {'x': 404, 'y': 290, 'width': 40, 'height': 30}, 'count': 8,
             'every': [0.15, 0.35], 'first': 0, 'speed': 170, 'layer': 'front', 'when': [F('lamp_flare')]},
        ],
        'hints': DOWN_HINTS,
    }, {
        'id': 'watch_room', 'name': 'The Watch Room', 'background_key': 'watch_room', 'background_file': MIDWAY,
        'objects': [o['id'] for o in objects if VIEW_OF[o['id']] == 'watch_room'],
        'character': {'x': WATCH_ARRIVE[0], 'y': WATCH_ARRIVE[1], 'facing': 'down', 'sprite_set': 'idle'}, 'fallbacks': VIEW_SELF(),
        **({'ambient_audio': 'audio/ambient_watch.mp3'} if have('audio/ambient_watch.mp3') else {}),
        'walk_area': walk_mid,
        'ambient_lighting': {'flicker': False, 'lights': MID_LIGHTS},
        'sprite_filter': MID_FILTER,
        'particles': [
            # lightning in the window's glass only (the arch traced off the painting, like the keeper's room's)
            {'kind': 'flash', 'shape': 'fill', 'region': WINDOW_GLASS, 'first': 5,
             'every': [10, 18], 'size': 8, 'opacity': 0.22, 'period': [0.25, 0.4]},
            {'kind': 'drift', 'region': {'x': 254, 'y': 166, 'width': 86, 'height': 214}, 'count': 7, 'angle': 100,
             'spread': 4, 'speed': 170, 'sway': 0, 'period': [1.0, 1.6], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
            # dust turning in the warm air coming up the stairwell
            {'kind': 'drift', 'region': {'x': 660, 'y': 420, 'width': 220, 'height': 200}, 'count': 8, 'angle': -90,
             'spread': 30, 'speed': 10, 'sway': 6, 'period': [3.0, 5.0], 'size': 1, 'opacity': 0.4,
             'color': [255, 200, 140]},
        ],
        'hints': MID_HINTS,
    }, {
        'id': 'lamp_room', 'name': 'The Lamp Room', 'background_key': 'lamp_room', 'background_file': UPSTAIRS,
        'objects': [o['id'] for o in objects if VIEW_OF[o['id']] == 'lamp_room'],
        **({'ambient_audio': 'audio/ambient_lamp.mp3'} if have('audio/ambient_lamp.mp3') else {}),
        'character': {'x': HATCH_FRONT[0], 'y': HATCH_FRONT[1], 'facing': 'down', 'sprite_set': 'idle'}, 'fallbacks': VIEW_SELF(),
        'walk_area': walk_up,
        'ambient_lighting': {'flicker': False, 'lights': DARK + UP_LIGHTS},
        'sprite_filter': UP_FILTER,
        # round 22 (the Director: the walls turned gold and he stayed navy): each lit variant lights him too
        'lighting_variants': [{'when': [F('lamp_lit')], 'lighting': {'flicker': False, 'lights': LIT_LIGHTS},
                               'sprite_filter': LIT_FILTER},
                              {'when': [F('flame_lit')], 'lighting': {'flicker': False, 'lights': FIXED_LIGHTS},
                               'sprite_filter': FIXED_FILTER}],
        'particles': [
            # lightning over the glazing's panes, now and then; the lens, the lantern, the mullions and the door stay
            # dark. Each pane fades in over 12 units from its edges (40 left a pane of 100 mostly unlit)
            {'kind': 'flash', 'shape': 'fill', 'region': LAMP_GLAZING, 'first': 4,
             'every': [9, 16], 'size': 12, 'opacity': 0.16, 'period': [0.25, 0.4]},
            # rain driven across the glass on every side
            {'kind': 'drift', 'region': {'x': 0, 'y': 60, 'width': 380, 'height': 300}, 'count': 14, 'angle': 106,
             'spread': 6, 'speed': 200, 'sway': 0, 'period': [0.8, 1.4], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
            {'kind': 'drift', 'region': {'x': 600, 'y': 60, 'width': 360, 'height': 300}, 'count': 12, 'angle': 106,
             'spread': 6, 'speed': 200, 'sway': 0, 'period': [0.8, 1.4], 'size': 1, 'opacity': 0.35,
             'color': [170, 200, 220]},
        ],
        'hints': UP_HINTS,
    }, {
        'id': 'gallery', 'name': 'The Gallery', 'background_key': 'gallery', 'background_file': OUTSIDE,
        'objects': [o['id'] for o in objects if VIEW_OF[o['id']] == 'gallery'],
        'character': {'x': GALLERY_IN[0], 'y': GALLERY_IN[1], 'facing': 'right', 'sprite_set': 'in_gale'}, 'fallbacks': VIEW_SELF(),
        **({'ambient_audio': 'audio/ambient_gallery.mp3'} if have('audio/ambient_gallery.mp3') else {}),
        'music': MUSIC['gale'],                # outside in the storm (setting.music_variants: the lit lamp wins)
        'walk_area': walk_out,
        'ambient_lighting': {'flicker': False, 'lights': OUT_LIGHTS},
        'sprite_filter': OUT_FILTER,
        'particles': [
            # lightning over the whole sky: the sky lit to the frame's edges, fading out over 60 units down to the
            # horizon and against the lantern (round 8 polish: a big round glow left a hard pale rim over the sky)
            # (polish round 9: its foot moved from y 332 down to the horizon, 362, so no dark band is left over the sea)
            {'kind': 'flash', 'shape': 'fill', 'region': GALLERY_SKY, 'first': 3,
             'every': [8, 14], 'size': 60, 'opacity': 0.2, 'period': [0.25, 0.4]},
            # rain driven across everything, in front of him too
            {'kind': 'drift', 'region': {'x': 0, 'y': 0, 'width': 960, 'height': 720}, 'count': 40, 'angle': 112,
             'spread': 6, 'speed': 260, 'sway': 0, 'period': [0.6, 1.1], 'size': 1, 'opacity': 0.4,
             'color': [170, 200, 220], 'layer': 'front'},
            # spray thrown up off the ledge
            {'kind': 'drift', 'region': {'x': 680, 'y': 360, 'width': 280, 'height': 100}, 'count': 14, 'angle': -70,
             'spread': 30, 'speed': 40, 'sway': 8, 'period': [0.8, 1.6], 'size': 2, 'opacity': 0.55,
             'color': [230, 244, 250]},
            # a sea bursting up over the rail's far end every 6-9 s (round 10: the stormiest screen showed little gale)
            {'kind': 'sparks', 'region': {'x': 820, 'y': 470, 'width': 120, 'height': 60}, 'count': 18,
             'every': [6, 9], 'first': 2.5, 'angle': -75, 'spread': 35, 'speed': 170, 'gravity': 300,
             'period': [0.9, 1.4], 'size': [1.5, 3], 'opacity': 0.8, 'color': [230, 244, 250], 'layer': 'front'},
        ],
        'hints': OUT_HINTS,
    }],
    'items': items,
    'combinations': COMBOS,
    'objects': objects,
    'character': character,
    'events': events,
    'phases': [{'id': 'start', 'name': 'The keeper’s room', 'on_enter': [ADD('wet_matches'), WAKE, opening]}],   # his matches, in his pocket from the start
}

if __name__ == '__main__':
    if '--takes-wanted' in sys.argv:    # the lines a voice batch would add, with their length (nothing is recorded)
        for t in TAKES_WANTED:
            print(f'{len(t):4d}  {t}')
        sys.exit(f'{len(TAKES_WANTED)} lines, {sum(map(len, TAKES_WANTED))} characters, about '
                 f'{round(sum(map(len, TAKES_WANTED)) * 0.44)} ElevenLabs credits at 0.44 a character')
    check_score(adventure)      # max_score is exactly the points on offer
    check_views(adventure)      # every object is in exactly one view
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice'), ('reason', 'voice')))
    voice_fallbacks(adventure)
    # where one click says two voiced lines, the later waits for the clip before it (one sequence; the deeds at once)
    voicekit.chain_all(adventure, gap=0.5)
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(adventure['views'])} views, {len(objects)} objects, {len(items)} items; "
          f"walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps ({PACE['seconds_across']} s across)")
