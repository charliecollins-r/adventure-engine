#!/usr/bin/env python3
"""The Moon Fell in the Millpond: adventure.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py adventure check      (from adventures/moon-in-the-millpond/)

Midnight at Hob's watermill. Tamsin, the miller's apprentice, goes out for kettle water and finds the Moon sitting in
the millpond: she bent down for a drink, slipped, and now she has the hiccups and can't get up. Four rooms: the pond
and the inside of the mill, with Mister Hob's bee garden to the left of the pond and the mill race round the back
to the right (Dec 17 2026, the owner: two screens felt too small; the honey ladle and the flour sieve are found out
there, and each holds a small wonder), and a chain of small trades:

  the toll      Sir Gideon, the heron on the post, claims the Moon as salvage: nothing leaves his pond until the toll
                is paid, one fish. Tamsin grates the stale loaf into breadcrumbs, scatters them in the shallows, fills
                her bucket with pond water and sieves a minnow into it. The heron takes it and writes a receipt: one
                feather.
  the nightcap  only a dreamer can sing the Moon up. Mister Hob sleeps holding his nightcap on; the heron's feather
                under his nose makes him sneeze it off. Tamsin puts it on at the mirror (a wearable, drawn on her head
                as she walks).
  the hiccups   the honey on the table has set like stone; it runs again by the hearth's embers (the jar changes in
                her pocket). On the ladle from the bank it goes to the Moon, and the hiccups stop.
  the song      with all three, Tamsin sings the Rising Song: nine hums, long and short, entered on a keypad of two
                notes with no timing at all (owner, Dec 22 2026: no rhythm or reflex puzzles). The night teaches it a
                phrase at a time: the frog on the lily pad (long, short, short), the owl in the bee garden (short,
                short, long) and the bees, once told the news (long, long, short); the Moon says the order (the frogs
                begin it, the owl takes it up, the bees hum it home), and each phrase is pinned in the journal. A wrong
                note starts it over with a kind word; nothing is lost.

Then the Moon rises out of the pond on screen, the camera follows her up, the stars come back, and the card.
Six warned ways to come to grief, King's Quest V style (owner, Dec 17 2026): wading out, the rotten jetty, the
mill wheel, poking or crossing the heron twice, waking Mister Hob, and the slimy footbridge over the race. A Look warns of each and the first careless try
only warns; the second is the card. Undo brings it back.

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/prop()/pocket() build objects and items, write_json() writes the canonical format. Every picture
comes from the art scripts (make.py art).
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
from advkit.adventure import *
from advkit.adventure import after_line
from advkit import voice as voicekit, floors, walk
from lines import OPENING, RECEIPT, HONEY_CURED, WIN_LINE, STANDIN_DIR

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')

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


def SAY(text, clip=None, lock=False, who=None, **kw):
    """A line. who= the speaker (the Moon, Sir Gideon, Mister Hob, the frog); none is Tamsin herself. clip= one of
    lines.py's voiced lines. lock=True keeps clicks off while it plays."""
    v = V(clip, text) if clip else None
    if who:
        kw['speaker'] = who
    d = M(text, voice=v, **kw) if v else M(text, **kw)
    if lock:
        d['lock_input'] = True
    return d


def MOON(text, clip=None, **kw):
    return SAY(text, clip, who='Moon', **kw)


def HERON(text, clip=None, **kw):
    return SAY(text, clip, who='Sir Gideon', **kw)


def HOB(text, **kw):
    return SAY(text, who='Mister Hob', **kw)


def TRANSFORM(item_id, into):
    """transform_item: the item changes in place in her pocket (the same slot)."""
    return {'type': 'transform_item', 'item': item_id, 'into': into}


def EQUIP(item_id):
    return {'type': 'equip_item', 'item': item_id}


def UNEQUIP(item_id):
    return {'type': 'unequip_item', 'item': item_id}


R = SCN
def S(name, **kw):
    return sheet(f'sprites/{name}.png', root=R, **kw)


# ── Tamsin ───────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/tamsin_*.png from build_sprites.py: about 42x82 game pixels a frame at scale 2 (one sheet pixel = one game
# pixel); a child of 80 beside Follow the Water's Nell at 87, in Nell's style since Dec 22 2026 (the owner's ask).
TAMSIN = json.load(open(os.path.join(SCN, 'sprites', 'tamsin.json'), encoding='utf-8'))
STRIDE = TAMSIN['stride_px'] * 2.0
PACE = walk.numbers(STRIDE, columns=4, seconds_across=8.5)
SHADOW_W = 44                                           # her shadow under the clogs, 960x720 units (60 at 120 tall)
GRASS = [f'audio/steps/grass_step_{i}.mp3' for i in range(1, 7)]
BOARDS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]


def SET(name, **kw):
    """A sprite set with its head anchors (the nightcap is drawn on them)."""
    s = S(name, **kw)
    side = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json'), encoding='utf-8'))
    if 'anchors' in side:
        s['anchors'] = side['anchors']
    return s


IDLE = SET('tamsin_idle', talk='talk')
character = {
    'name': 'Tamsin',
    'sprite_sets': {
        'idle': IDLE,
        'walk': SET('tamsin_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE),
        'talk': SET('tamsin_talk'),
        'tumble': S('tamsin_tumble'),          # a death: pitched over and gone under (build_deaths.py)
    },
    'frame_width': IDLE['frame_width'], 'frame_height': IDLE['frame_height'], 'scale': IDLE['scale'],
    'shadow': {'width': SHADOW_W, 'height': 8, 'color': 'rgba(16,14,40,0.7)', 'opacity': 0.7, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    'walk_in': True,                         # she walks in from the edge or door she came through (Ground Rule 22)
    'lip_sync': 'always',
    'talk_facing': 'camera',
    **({'footsteps': {'sounds': GRASS, 'volume': 0.3}} if all(have(s) for s in GRASS) else {}),
}
CAP = TAMSIN['cap']
NIGHTCAP_WORN = {'slot': 'head', 'sprite_file': 'sprites/nightcap_worn.png', 'frame_width': CAP[0],
                 'frame_height': CAP[1], 'anchor': 'head', 'pivot': TAMSIN['cap_pivot'],
                 'back': {'sprite_file': 'sprites/nightcap_worn.png', 'frame_width': CAP[0], 'frame_height': CAP[1],
                          'pivot': TAMSIN['cap_pivot']}}

# ── poses: Tamsin crouching or reaching, played in her place (play_pose) ─────────────────────────────────────────
# tamsin.json says where her hands are on each pose (from the sprite's bottom-centre, facing right), so every spot is
# worked out from the thing she touches. Each pose has a twin with the nightcap on (a pose stands in for her sprite
# sets, so the wearable is baked into it): POSE() picks the one she's dressed for.
HANDS = TAMSIN['hands']


def spot(target, kind, facing):
    """Where she stands so her hands are at `target` (x, y in 960x720)."""
    dx, dy = HANDS[kind]['hand_dx'], HANDS[kind]['hand_dy']
    return (round(target[0] + (dx if facing == 'left' else -dx)), round(target[1] + dy))


def POSE(kind, side, seconds, then=(), sound=None, also=()):
    """play_pose with the pose she is dressed for: the nightcap's twin while she wears it. `also`: what she holds."""
    plain = play_pose(f'pose_{kind}_{side}', seconds, then=list(then), sound=sound, also=list(also))
    capped = play_pose(f'pose_{kind}_cap_{side}', seconds, then=list(then), sound=sound, also=list(also))
    return IF([F('cap_on')], [capped], [plain])


POSE_OBJECTS = []
HELD = []
UY = 720 / 270                                          # screen units per game pixel, down


def held(sprite, hands, room):
    """The thing she holds during a pose (play_pose `also`), centred on her hands and drawn over her: the line says she
    uses it, so the picture shows it in her hands. Returns its object id."""
    oid = f'{sprite}_{room}'
    if not any(h['id'] == oid for h in HELD):
        meta = json.load(open(os.path.join(SCN, 'sprites', f'{sprite}.json'), encoding='utf-8'))
        x, y = hands[0], round(hands[1] + meta['frame_height'] * UY / 2)
        HELD.append(prop(oid, 'Tamsin', x, y, S(sprite, pass_through=True), visible=False, layer='front'))
    return oid


def poses_at(kind, side, at):
    for cap in ('', '_cap'):
        oid = f'pose_{kind}{cap}_{side}'
        if not any(p['id'] == oid for p in POSE_OBJECTS):
            POSE_OBJECTS.append(prop(oid, 'Tamsin', *at, S(f'tamsin_{kind}{cap}_{side[0]}', pass_through=True),
                                     visible=False))


# things she takes (owner, Dec 22 2026: a pickup is seen taken, never a thing that just vanishes): her reach or crouch
# from the spot that puts her measured hands on it (spot()), on the floor (nudged down onto it if the spot is a few units
# off), the pose held a beat, then the item and the hide on its second half, as her hands close on it; the capped twin
# while she wears the nightcap. TAKE_PROPS collects the pose objects for each room (added with the room's objects).
TAKE_PROPS = {}


def TAKE(room, floor, tag, kind, side, target, deeds, seconds=1.1, reach=24):
    """The effects for taking a thing at `target` (its middle, 960x720): returns (effects, walk_to, where her hands
    are). `reach`: how far down to look for floor under the spot (the thing then hangs where her hands are)."""
    x, y = spot(target, kind, side)
    poly = [tuple(q) for q in floor['floor']]
    def inside(px, py):
        c = False
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[i - 1]
            if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                c = not c
        return c
    for dy in range(0, reach, 2):
        if inside(x, y + dy):
            y += dy
            break
    else:
        raise SystemExit(f'{tag}: no floor under the {kind} spot {(x, y)}')
    plain, capped = f'take_{tag}', f'take_{tag}_cap'
    TAKE_PROPS.setdefault(room, []).extend(
        [prop(plain, 'Tamsin', x, y, S(f'tamsin_{kind}_{side[0]}', pass_through=True), visible=False),
         prop(capped, 'Tamsin', x, y, S(f'tamsin_{kind}_cap_{side[0]}', pass_through=True), visible=False)])
    hold = round(seconds * 0.45, 2)
    pose = lambda oid: {'type': 'play_pose', 'steps': [{'object': oid, 'seconds': hold},
                                                      {'object': oid, 'seconds': round(seconds - hold, 2),
                                                       'effects': list(deeds)}]}
    return [IF([F('cap_on')], [pose(capped)], [pose(plain)])], (x, y, side), (target[0], target[1] + dy)


# ── the pond ─────────────────────────────────────────────────────────────────────────────────────────────────────
# backgrounds/pond.webp (build_room.py): one game pixel is 2 units across and 2.67 down. The bank along the bottom is the
# floor, traced from its mask (build_floors.py), rule 16.
POND_FLOOR = floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds/floor_masks/pond.png'), inset=(20, 10))
MILL_FLOOR = floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds/floor_masks/mill.png'), inset=(20, 10))
GARDEN_FLOOR = floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds/floor_masks/garden.png'), inset=(20, 10))
RACE_FLOOR = floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds/floor_masks/race.png'), inset=(20, 10))

SHALLOWS_HANDS = (480, 540)                              # the water under the heron's post, clear of the Moon
SHALLOWS_SPOT = spot(SHALLOWS_HANDS, 'crouch', 'left')   # right of it, crouched, reaching down-left
poses_at('crouch', 'left', SHALLOWS_SPOT)
MOON_HANDS = (300, 455)                                  # the Moon's lower lip, over the water
MOON_SPOT = spot(MOON_HANDS, 'reach', 'left')
poses_at('reach', 'left', MOON_SPOT)
HERON_HANDS = (470, 448)                                 # under the heron's beak, low over the post (a child's reach, from the bank)
HERON_SPOT = spot(HERON_HANDS, 'reach', 'right')
poses_at('reach', 'right', HERON_SPOT)
POSE_OBJECTS.append(prop('pose_sing', 'Tamsin singing', *MOON_SPOT, S('tamsin_sing_cap', pass_through=True), visible=False))

cap_on = F('cap_on')
paid = F('toll_paid')
cured = F('hiccups_cured')
READY = [paid, cap_on, cured]

# Wading in: the first try only warns; the second is the card (Ground Rule 7)
WADE_WARNING = [SF('wade_warned'),
                SAY("One clog in and the cold bites straight up my leg. Mister Hob says this pond goes down to the "
                    "bottom of the world in the middle. I'm not finding out tonight.")]
WADE_DEATH = DIE("Deeper Than It Looks",
                 "You waded out to give the Moon a push. Mister Hob was right about the middle. The Moon says she'll "
                 "keep your clogs for you.")


def HOB_ROARS(bare=False):
    """Mister Hob woken, seen before his card: up out of his sleep, eyes wide and fists up (miller_roar, or bare-headed
    once the cap is off), his roar and a jolt at once, then the card (panel round 8: it used to be told only)."""
    me, roar = ('miller_bare', 'miller_roar_bare') if bare else ('miller', 'miller_roar')
    return [HIDE(me), SHOW(roar), *SFX('roar'), CUE('shake', seconds=0.5), DELAY(1.4, [HOB_WOKEN])]


# Where she goes under: a splash (build_deaths.py, a one-shot) at each place the pond takes her, played as she vanishes
SPLASH_AT = {'shallows': (490, 572), 'jetty': (400, 560), 'heron': (478, 572), 'wheel': (628, 560)}
SPLASHES = [prop(f'splash_{k}', 'Splash', *xy, S('splash', pass_through=True), visible=False) for k, xy in SPLASH_AT.items()]


def GONE_UNDER(where, death, sound='sploosh'):
    """The pond closing over her where she went in (she is already out of sight), then the card."""
    return [PLAY_ANIM(f'splash_{where}'), *SFX(sound), CUE('shake', seconds=0.4), DELAY(1.3, [death])]


def TUMBLE(facing, where, sound, death):
    """Thrown or carried off her feet where she stands: her tumble set (pitched over, flat, gone) with the deed's sound,
    the splash as she goes under, and the card; she stays gone under it (play_pose: a death holds the last frame)."""
    return [{'type': 'play_pose', 'facing': facing,
             'steps': [{'sprite_set': 'tumble', 'seconds': 2.0, **({'sound': f'audio/{sound}.mp3'} if have(f'audio/{sound}.mp3') else {}),
                        'at_frame': 3, 'effects': [PLAY_ANIM(f'splash_{where}'), *SFX('sploosh'),
                                                   CUE('shake', seconds=0.4)]}],
             'then': [death]}]


# The jetty: the Look warns, the first step only creaks, the second goes through
JETTY_WARNING = [SF('jetty_warned'), *SFX('creak'),
                 SAY("One clog on the first plank and the whole jetty groans like Mister Hob getting out of a chair. "
                     "It's rotten soft right through. I step back.")]
JETTY_DEATH = DIE("Safe as Houses",
                  "You walked out on the jetty anyway. Halfway along, the next plank wasn't there, and shortly neither were you. "
                  "Mister Hob will say it was safe as houses. Mister Hob's houses all fell down.")
# The mill wheel: balanced to turn on a breath; climbing it turns it
WHEEL_WARNING = [SF('wheel_warned'), *SFX('creak'),
                 SAY("I put a clog on the lowest paddle and the whole wheel shifts an inch under me, groaning. "
                     "It's only stopped. It isn't tied.")]
WHEEL_DEATH = DIE("Round and Round",
                  "You climbed the mill wheel to see over the pond. The wheel saw over it first, carried you once round "
                  "the top and dropped you in the millrace. Stopped is not the same as tied.")
# Sir Gideon: a magistrate with a beak like a hatpin; one warning from the bench, then judgement
HERON_DEATH = DIE("Contempt of Court",
                  "You crossed Sir Gideon twice. He ruled you salvage, flipped you off the bank with one wing and filed "
                  "you under flotsam. The pond is very deep and very cold, and he has the paperwork.")
HERON_WARNING = [SF('heron_warned'), *SFX('clack'),
                 HERON("Madam. That is one. Anything that annoys the bench a second time goes into the pond as "
                       "salvage. I keep excellent records.")]
# Mister Hob: woken at midnight he's a bear with a sore head, and the Moon stays down
HOB_WOKEN = DIE("Woken at Midnight",
                "You woke Mister Hob. He came up out of his chair roaring, saw the black window, decided it was your "
                "doing, and locked you in the flour loft till morning. By morning the Moon had gone down through "
                "the mud to the other side of the world. The nights have been black ever since.")

# ── the platform narrator: the intro's back story and the win card's last word (captions until recorded) ──────
def NARR(clip, text, **kw):
    """An intro line the platform narrator reads: its take by exact text in voices.json, else audio/voice/<clip>.mp3."""
    v = VOICES.get(text) or (f'audio/voice/{clip}.mp3' if have(f'audio/voice/{clip}.mp3') else None)
    return {'text': text, **({'voice': v} if v else {}), **kw}


INTRO_LINES = [   # (clip, text): the narrator batch reads the same words
    ('intro_narr_01', "Hob's watermill, at midnight."),
    ('intro_narr_02', "Mister Hob was asleep by the fire. Tamsin, his apprentice, went out for kettle water."),
    ('intro_narr_03', "Up over the mill, the Moon had the hiccups."),
    ('intro_narr_04', "She leaned down for a sip from the millpond..."),
    ('intro_narr_05', "...and in she went. Which is where Tamsin comes in."),
]
WIN_NARR = ('win_narr', "And that is how Tamsin Reed sang the Moon back over Hob's watermill. Goodnight, little dreamer.")
NL = [NARR(c, t) for c, t in INTRO_LINES]


# ── the ending: the Moon rises on screen, the camera follows her up, the stars come back, then the card ──────────
WIN_CARD = WIN('The Moon Fell in the Millpond', WIN_LINE, image='backgrounds/ending.webp', celebrate=False,
               epilogue=[{'when': [{'type': 'widget_solved', 'widget': 'rising_song'}, NF('song_wrong')],
                          'text': "I sang the Rising Song right through the first time. The frogs say I was flat on the last one."},
                         {'when': [F('song_wrong')],
                          'text': "It took me a few goes to get the Rising Song right. The frogs were very patient about it."},
                         {'text': "There was honey on my chin. I never was any good at secrets."},
                         {'text': "Sir Gideon framed his half of the receipt."},
                         # the narrator closes the book, as he opened it (owner, Dec 19 2026: the Sierra bookend)
                         NARR(*WIN_NARR, narrator=True)],
               **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}),
               **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}))
# the ending is a locked moment (Follow the Water's round 29 checklist row): a click skips a line and waits
GOODNIGHT = MOON("Goodnight, little dreamer. Leave the window open. I'll look in.", lock=True)
RISEN = SAY("She's up. Over the mill, where she belongs.", lock=True)
CLIMAX = SEQ(
    BEAT(SF('moon_rising'), SCORE('moon_up', 4), HIDE('moon'), SHOW('moon_rise'), *SFX('rise'),
         CUE('flash', seconds=0.8, color=[220, 230, 255]),
         MOVE_OBJ('moon_rise', [(275, 541), (290, 400), (320, 300), (330, 236)], 4.5),
         # she sings where the pose stands, and stays there after (from anywhere she talked to the Moon)
         {'type': 'set_character', 'x': MOON_SPOT[0], 'y': MOON_SPOT[1], 'facing': 'down'},
         play_pose('pose_sing', 4.6),
         ZOOM([330, 200], 1.25, 4.0)),
    BEAT(GOODNIGHT, wait=4.8),
    after_line(GOODNIGHT, SF('moon_up'), RISEN, voices=VOICES, gap=1.0),
    after_line(RISEN, WIN_CARD, voices=VOICES, gap=1.6), in_view=False)
# The Rising Song (puzzle_widgets): a keypad of two notes, a long hum and a short one, nine in all, no timing (owner,
# Dec 22 2026: "more of like a memorization or like a clued sequence instead of like a physical skill based timing
# thing"). The night teaches it a phrase at a time and the Moon says the order: the frogs begin it, the owl takes it
# up, the bees hum it home. A wrong note starts it over with a kind word, nothing lost; the keypad never locks.
FROG_PHRASE, OWL_PHRASE, BEE_PHRASE = ['long', 'short', 'short'], ['short', 'short', 'long'], ['long', 'long', 'short']
SONG_ORDER = "The frogs begin it, the owl takes it up, and the bees hum it home."
LEARNERS = ('heard_tune', 'heard_owl', 'heard_bees')     # the frog's phrase, the owl's, the bees'


def LEARN(flag):
    """She has heard one phrase of the song: its flag, and `knows_song` once all three are heard (the keypad's clue:
    metadata.lint.clues, so the soft-lock search enters the song only after it, as a player must)."""
    others = [F(f) for f in LEARNERS if f != flag]
    return [SF(flag), IF(others, [SF('knows_song')])]


def HUM_KEY(value, label):
    return {'value': value, 'label': label, 'image': f'ui/hum_{value}.png',
            **({'sound': f'audio/hum_{value}.mp3'} if have(f'audio/hum_{value}.mp3') else {})}


SONG = {'id': 'rising_song', 'widget_type': 'keypad', 'presentation': 'overlay',
        'config': {'title': 'The Rising Song', 'look': 'wood', 'columns': 2,
                   'prompt': f"Nine hums, long and short. {SONG_ORDER}",
                   'keys': [HUM_KEY('long', 'Long hum'), HUM_KEY('short', 'Short hum')],
                   'code_length': 9, 'solution': FROG_PHRASE + OWL_PHRASE + BEE_PHRASE,
                   'fail_text': ["'Not quite, dear. From the top: the frogs first.'",
                                 "'Nearly. Frogs, then the owl, then the bees. Again, from the beginning.'",
                                 "'Take your time, dear. I'm not going anywhere.'"]},
        # the frogs' charm: once she has it, a hundred of them take it up with her
        'on_solve': [SF('song_sung'), IF([NF('song_wrong')], [SCORE('b_song', 2, bonus=True)]),
                     SAY("Long, short, short; short, short, long; long, long, short. And out of the reeds a hundred "
                         "frogs take it up with me, and the Moon hums under us all like a cello."), CLIMAX],
        # a wrong note costs nothing: the hums clear and she starts again (the bonus is for the song right first time)
        'on_fail': [SF('song_wrong')]}


def MOON_TALK():
    """Talking to the Moon: what she still needs, first missing thing first; with all three, the song."""
    ask = DLG("The Moon blinks at me, slow as a cow.", [
        CH("Are you all right?", [MOON("Mortified, dear. I leaned down for a sip of your pond, it was so still and "
                                       "pretty, and in I went. Hic! And now I've the hiccups and I can't get up.")]),
        CH("How do I get you back up?", [MOON("The way I always go up: on the Rising Song. But a moon can't rise "
                                              "hiccuping, nobody may sing me up but a dreamer, and that bird says "
                                              "I'm his salvage.")]),
        CH("Who taught you the Rising Song?", [MOON("The night sings it, dear, every night when I come up. "
                                                    f"{SONG_ORDER} Ask them for their bits."), SF('asked_tune')]),
        CH("Let's sing you up.", [MOON("Hic! Not with these hiccups, dear. Something sweet, slowly, on a spoon. "
                                       "That always did it when I was a crescent.")], when=[NF('hiccups_cured')]),
        CH("Let's sing you up.", [MOON("I'd love to, but that heron has a claim on me. Pay his toll first.")],
           when=[cured, NF('toll_paid')]),
        CH("Let's sing you up.", [MOON("You're wide awake, dear. Only a dreamer may sing me up. Dress for bed, at "
                                       "least.")], when=[cured, paid, NF('cap_on')]),
        CH("Let's sing you up.", [THEN(MOON("A nightcap! A proper dreamer. Sing it the way the night does, dear: "
                                            "the frogs' bit, then the owl's, then the bees'."), WIDGET('rising_song'),
                                       voices=VOICES)], when=READY),
        CH("Goodbye for now.", [MOON("I'll be right here. Hic. Where else would I be?")], leave=True),
    ], speaker='Moon', return_=True)
    return ask


# ── the ways between the rooms: each arrives at the edge she came through, walking in (Ground Rule 22) ─────────
NAV = 'rgba(120,170,255,0.25)'
POND_FROM_GARDEN, POND_FROM_RACE = (36, 676), (924, 676)   # the pond's left and right edges
GARDEN_IN, RACE_IN = (920, 604), (36, 668)                  # the garden's right edge, the race's left edge

# ── mouths for the people in the pond (Ground Rule 26): build_sprites.py draws them, these are their blocks ──────────
from advkit.sprites import drawn_mouth_overlay
MOON_MOUTHS = [(43, 57), None, (44, 56), (43, 59)]        # the same points build_sprites.py draws from


def MOON_MOUTH(sheet_name):
    _, spec = drawn_mouth_overlay(os.path.join(SCN, 'sprites', f'{sheet_name}.png'), 84, 82, 4, MOON_MOUTHS,
                                  width=5, shapes=3)
    return {'file': f'sprites/{sheet_name}_mouth.png', **spec}


HERON_TALK = {'file': 'sprites/heron_talk.png', 'rows': 3}   # rows: closed, open beak, open beak


# ── the things in the pond ───────────────────────────────────────────────────────────────────────────────────────
HICCUP_SEQ = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0]
pond_objects = [
    obj('moon', 'The Moon', 'The Moon, sitting in the millpond.', 275, 541, 150, 150, [
        I('look', SAY("The Moon, sitting in our millpond up to her chins. Her hiccups have stopped. She's humming."),
          [cured]),
        I('look', SAY("The Moon. The actual Moon, in our millpond, up to her chins and hiccuping. Every hiccup sends "
                      "a ring of silver across the water.")),
        I('talk', MOON_TALK()),
        I('hand', [SAY("I put a hand on her. She's cool and smooth, like the inside of a shell. She hiccups under my "
                       "palm."), *SFX('hic')]),
        I('move', SAY("Push the Moon? She's bigger than the mill, and she's sitting down.")),
        U('honey_ladle', [REM('honey_ladle'), SF('hiccups_cured'), SCORE('cured', 3),
                          POSE('reach', 'left', 1.6, also=[held('held_ladle', MOON_HANDS, 'pond')], then=[*SFX('slurp'), MOON(HONEY_CURED, 'honey_cured')])]),
        U('honey_runny', MOON("Oh, not the whole jar, dear, I'd be sticky till Tuesday. A spoonful.")),
        U('honey_hard', MOON("That honey's set like a stone. I'd break a tooth, and I've only the two.")),
        U('ladle', MOON("An empty spoon. Very kind. Hic. Is there to be anything on it?")),
        U('nightcap', MOON("Not on me, dear. It's for the one who sings.")),
        U('minnow_bucket', MOON("Not for me, dear. I don't eat fish. I don't eat anything. I'm the Moon.")),
        U('stale_loaf', MOON("Bread? On the hiccups? It'll only make them worse.")),
    ], sprite=S('moon_sunk', frame_rate=2, filter='none', sequence=HICCUP_SEQ, frame_when=[{'when': [cured], 'frame': 3}],
               speaker='Moon', talk_overlay=MOON_MOUTH('moon_sunk'),
               **({'frame_sounds': {'2': 'audio/hic.mp3'}} if have('audio/hic.mp3') else {})),
        walk_to=(*MOON_SPOT, 'left'), look_range=False, name_in_line='the Moon', talk_range=False),
    obj('shallows', 'Shallows', 'The shallow water under the heron\'s post.', 462, 520, 72, 66, [
        I('look', SAY("Little silver minnows are flicking about in the crumbs. If I'm quick with something to catch "
                      "them in..."), [F('crumbs_in')]),
        I('look', SAY("The shallows under Sir Gideon's post. There are minnows down there, keeping to the dark, well "
                      "out of his reach. Not that he'd stoop.")),
        I('hand', SAY("Cold as anything. The minnows dart away from my fingers.")),
        I('move', WADE_WARNING, [NF('wade_warned')]),
        I('move', [TRAVERSE([SHALLOWS_SPOT, (SHALLOWS_HANDS[0] + 10, SHALLOWS_HANDS[1] + 30)], 1.4, 'walk', hide_at_end=True,
                             then=GONE_UNDER('shallows', WADE_DEATH))],
          [F('wade_warned')]),
        U('bucket', [POSE('crouch', 'left', 1.4, also=[held('held_bucket', SHALLOWS_HANDS, 'pond')], sound='audio/fill.mp3' if have('audio/fill.mp3') else None,
                          then=[TRANSFORM('bucket', 'water_bucket'), SCORE('water', 1),
                                SAY("A bucket of pond water, full of moonlight.")])]),
        U('breadcrumbs', [REM('breadcrumbs'), SF('crumbs_in'), SCORE('crumbs', 1),
                          POSE('crouch', 'left', 1.2, then=[*SFX('splash_small'),
                               SAY("I scatter the crumbs on the water. Up come the minnows, flick, flick, flick.")])]),
        U('sieve', SAY("I sweep the sieve through the water. Nothing. The minnows stay down in the dark."),
          [NF('crumbs_in')]),
        U('sieve', SAY("I could scoop one up, but it would flop about and die before I got it anywhere. It needs "
                       "water to ride in."), [NHAS('water_bucket')]),
        U('sieve', [SCORE('minnow', 2),
                    POSE('crouch', 'left', 1.6, also=[held('prop_sieve', SHALLOWS_HANDS, 'pond')],
                         then=[TRANSFORM('water_bucket', 'minnow_bucket'), *SFX('splash_small'),
                         SAY("Got one! A minnow in the sieve, and into the bucket with him. He swims round and round, "
                             "furious.")])]),
        U('water_bucket', SAY("It's already full.")),
        U('minnow_bucket', SAY("Let him go? Not before the heron's had his toll.")),
        U('ladle', SAY("I could ladle the whole pond out, one spoonful at a time. The Moon would be home by spring.")),
    ], walk_to=(*SHALLOWS_SPOT, 'left'), look_range=False),
    obj('heron', 'Sir Gideon', 'Sir Gideon, the heron on the post.', 494, 420, 70, 170, [
        I('look', SAY("Sir Gideon, the heron. He's stood on that post on one leg since before I was born, being in "
                      "charge of it, with a beak like a hatpin. The ducks don't argue with him. The ducks are wise.")),
        I('talk', DLG("Sir Gideon looks down the whole length of his beak at me.", [
            CH("The Moon has to go back up.", [HERON("Has to, madam? She fell into my pond. Under pond-law, anything "
                                                     "that falls into my pond is my salvage until the toll is paid.")]),
            CH("What's the toll?", [HERON("One fish. Any fish. Payable to the post. I am, as you see, the post."),
                                    SF('toll_known')]),
            CH("Why don't you catch your own fish?", [HERON("Madam. I am a magistrate. I do not catch. I collect.")]),
            CH("She's not yours. I'm taking her back.", HERON_WARNING, when=[NF('heron_warned')]),
            CH("She's not yours. I'm taking her back.", [HERON("Then the bench rules, madam."), *TUMBLE('left', 'heron', 'heron_strike', HERON_DEATH)], when=[F('heron_warned')]),
            CH("Never mind.", [HERON("Good evening.")], leave=True),
        ], speaker='Sir Gideon', return_=True), [NF('toll_paid')]),
        I('talk', HERON("The account is settled, madam. Good evening.")),
        I('hand', HERON_WARNING, [NF('heron_warned')]),
        I('hand', TUMBLE('left', 'heron', 'heron_strike', HERON_DEATH), [F('heron_warned')]),
        U('minnow_bucket', [TRANSFORM('minnow_bucket', 'bucket'), ADD('heron_feather'), SF('toll_paid'),
                            SCORE('toll', 3), *SFX('gulp'),
                            POSE('reach', 'right', 1.2, also=[held('held_minnow_bucket', HERON_HANDS, 'pond')],
                                 then=[HERON(RECEIPT, 'receipt'),
                                 SAY("He swallows the minnow, plucks a grey feather from his own chest and hands it "
                                     "down to me.")])], [NF('toll_paid')]),
        U('minnow_bucket', HERON("The account is settled, madam. I don't take tips.")),
        U('water_bucket', HERON("Water, madam. I have a great deal of water.")),
        U('bucket', HERON("An empty bucket. Is that a fish? It is not a fish.")),
        U('stale_loaf', HERON("Bread is not fish, madam, however hard it is.")),
        U('breadcrumbs', HERON("Crumbs. For ducks. I am not a duck.")),
        U('heron_feather', HERON("Keep your receipt, madam. One never knows.")),
        U('nightcap', HERON("I do not sleep, madam. I am on duty.")),
    ], sprite=S('heron_preen', filter='brightness(0.55) saturate(0.85)', speaker='Sir Gideon', talk=HERON_TALK), walk_to=(*HERON_SPOT, 'right'), name_in_line='Sir Gideon',
        talk_range=False),
    obj('frog', 'Frog', 'A frog on a lily pad.', 168, 548, 40, 40, [
        I('look', SAY("A fat green frog on the lily pad, singing to himself.")),
        I('talk', [*LEARN('heard_tune'), *SFX('frog_tune'), SAY("Breeeek. Brek. Brek.", who='Frog'),
                   SAY("Long, short, short. The frogs' bit of the Rising Song: they start it every night at moonrise.",
                       journal=True),
                   SCORE('b_frog', 1, bonus=True)], [NF('heard_tune')]),
        I('talk', [*SFX('frog_tune'), SAY("Breeeek. Brek. Brek.", who='Frog'),
                   SAY("Long, short, short. The frogs' bit.")]),
        I('hand', [*SFX('croak'), SAY("He croaks at my hand, very rudely. I leave him to his pad.")]),
        U('breadcrumbs', SAY("Frogs don't eat crumbs. He gives me a look that says so.")),
        U('minnow_bucket', SAY("He's not having my minnow. That's the heron's toll.")),
    ], sprite=S('frog'), walk_to=(250, 660, 'left'), look_range=False, talk_range=False),
    obj('signpost', 'Signpost', "The heron's signpost.", 182, 498, 62, 134, [
        I('look', [SAY("Sir Gideon's notice: 'THE MILLPOND. By order of the Magistrate. All flotsam, jetsam and "
                       "anything else that falls in is SALVAGE until the toll is paid. Toll: one fish.' And his "
                       "footprint, for a seal."), SF('toll_known'), SCORE('b_sign', 1, bonus=True)]),
        I('hand', SAY("He's nailed it up with a fishbone. Sir Gideon does everything properly.")),
    ], walk_to=(250, 668, 'left'), look_range=150),
    obj('willow', 'Willow', 'The old willow.', 0, 0, 170, 410, [
        I('look', SAY("The old willow, trailing its hair in the water. Mister Hob says it's been crying since his "
                      "grandfather fell in.")),
        I('hand', SAY("The leaves are wet and cold. Everything's wet and cold. It's a pond.")),
    ], walk_to=(160, 676, 'up')),
    obj('reeds', 'Reeds', 'Reeds and bulrushes.', 0, 420, 140, 210, [
        I('look', SAY("Reeds and bulrushes, and a lot of frogs I can hear and can't see.")),
        I('hand', SAY("I part the reeds. A hundred frogs go quiet at once, then start again.")),
    ], walk_to=(100, 690, 'left')),
    obj('jetty', 'Jetty', 'The jetty.', 336, 436, 124, 180, [
        I('look', SAY("The old jetty. Mister Hob says it's safe as houses. Mister Hob has never been in a house that "
                      "didn't fall down.")),
        I('move', JETTY_WARNING, [NF('jetty_warned')]),
        I('move', [TRAVERSE([(404, 664), (402, 600), (400, 556)], 1.8, 'walk', hide_at_end=True,
                             then=[*SFX('planks'), *GONE_UNDER('jetty', JETTY_DEATH)])], [F('jetty_warned')]),
        I('hand', SAY("Damp, soft, and bouncy where it shouldn't be. My thumb goes into the plank like it's cake.")),
    ], walk_to=(404, 664, 'up')),
    obj('wheel', 'Waterwheel', 'The waterwheel.', 560, 240, 145, 310, [
        I('look', SAY("The mill wheel, stopped and hung with weed. Mister Hob stops it at night with a wedge, and "
                      "says never to climb it: it's balanced so fine a heron landing on it would set it going.")),
        I('hand', SAY("Slimy, cold, and it gives a little under my hand. It's built to be turned by a river.")),
        I('move', WHEEL_WARNING, [NF('wheel_warned')]),
        I('move', TUMBLE('right', 'wheel', 'wheel_turn', WHEEL_DEATH), [F('wheel_warned')]),
    ], walk_to=(620, 640, 'up')),
    obj('mill_door', 'Mill Door', 'The door into the mill.', 795, 350, 80, 170, [
        I('look', SAY("The mill door. Inside, Mister Hob is asleep in his chair by the fire.")),
        *same_as(I('move', [VIEW('mill', at=(840, 668))]), 'hand'),
    ], walk_to=(830, 640, 'up')),
    obj('to_garden', 'Garden path', 'The path round the willow to the bee garden.', 0, 632, 64, 88, [
        I('look', SAY("The path round the willow to Mister Hob's bee garden.")),
        *same_as(I('move', [VIEW('garden', at=GARDEN_IN)]), 'hand'),
    ], walk_to=(28, 676, 'left'), color=NAV),
    obj('to_race', 'Round the mill', 'The way round the side of the mill to the race.', 896, 590, 64, 130, [
        I('look', SAY("Round the side of the mill to the race that turns the wheel. I can hear it running.")),
        *same_as(I('move', [VIEW('race', at=RACE_IN)]), 'hand'),
    ], walk_to=(932, 676, 'right'), color=NAV),
    obj('sky', 'Sky', 'The night sky.', 180, 0, 520, 230, [
        I('look', SAY("Up there over the mill, it's dark where she should be. Even the stars look worried."),
          [NF('moon_up')]),
        I('look', SAY("The Moon, back where she belongs, and the stars all round her.")),
    ], look_range=False),
    prop('moon_rise', 'The Moon rising', 275, 541, S('moon', sequence=[3], pass_through=True, filter='none', speaker='Moon', talk_overlay=MOON_MOUTH('moon')), visible=False),
]

# ── the intro (setting.intro_scenes, about 24 s): two scenes that blend like a film, read by the platform narrator ──
# The platform standard (owner, Dec 16 and 19 2026: "a good 20 to 30 second narrated intro, multi-scene"), no new
# picture, the game's own paintings and sprites:
#   1. Inside the mill at midnight (backgrounds/mill.webp, the room as the game draws it): Mister Hob asleep in his
#      chair by the fire, snoring on his own frame, and Tamsin crossing the boards to the door on her walk sheet, out
#      for kettle water. The camera drifts up to the window, its night sky, and the scene dissolves into
#   2. the pond's own painting, the camera tilted up at the sky over the mill: the Moon hiccupping, leaning down for a
#      sip on the narrator's fourth line, and tumbling in with a splash, landing as the sunk Moon exactly where the game
#      has her (the `moon` object). Then Tamsin comes out of the mill door with her bucket and walks down to where the
#      game starts her, the camera settles on the room and it cuts into play, the same picture.
# The fall is cued to the narrator's fourth line (`cue: "line:2"`), so a recorded take re-times nothing by hand.
# Every narrator line is a caption wired to its clip (audio/voice/intro_narr_0N.mp3 once recorded, or a take by
# exact text in voices.json). The Moon is her own sprite (sprites/moon.png: sleepy 0, talking 1, hiccup 2, smiling 3).
MOON_SKY = (330, 236)                                   # where she hangs in the sky (the climax's rise ends here too)
MOON_LEAN = (318, 262)                                  # leaning down toward the pond for her sip
MOON_SUNK = (275, 541)                                  # the `moon` object's anchor in the pond
LEAN, FALL, SPLASH = 0.2, 1.9, 3.0                      # seconds after the narrator's fourth line appears
OUT_DOOR, START = (842, 548), (760, 676)                # Tamsin out of the mill door, down to the game's start spot
OUT_AT = SPLASH + 1.5
MILL_IN, MILL_DOOR = (440, 690), (840, 640)             # her walk across the mill, from his chair to the door




def MOON_SPRITE(name, frames, **kw):
    side = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json'), encoding='utf-8'))
    return {'file': f'sprites/{name}.png', 'frame_width': side['frame_width'], 'frame_height': side['frame_height'],
            'columns': side['columns'], **({'rows': side['rows']} if side.get('rows', 1) > 1 else {}),
            'frames': frames, 'scale': side['scale'], **kw}


HERON_AT, FROG_AT = (494, 420), (168, 548)              # the heron's and the frog's anchors (pond_objects)
HERON_INTRO = MOON_SPRITE('heron_preen', [0, 0, 0, 0, 1, 0], frame_rate=2, filter='brightness(0.55) saturate(0.85)')
FROG_INTRO = MOON_SPRITE('frog', [0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0], frame_rate=2,
                         filter='brightness(0.72) saturate(0.8) hue-rotate(-10deg)')
POND_LIT = 'brightness(0.72) saturate(0.8) hue-rotate(-10deg)'       # the pond's sprite_filter, on Tamsin
MILL_LIT = 'brightness(0.72) saturate(0.9)'                          # the mill's


HIC_V = 0.32


def INTRO_SOUND(name, delay, volume=None, cue=None):
    rel = f'audio/{name}.mp3'
    return [{'file': rel, 'delay': delay, **({'cue': cue} if cue else {}), **({'volume': volume} if volume else {})}] \
        if have(rel) else []


def BED(name, volume=0.35):          # the gain the rooms play their beds at
    rel = f'audio/{name}.mp3'
    return [{'file': rel, 'loop': True, 'volume': volume}] if have(rel) else []


def TAMSIN_SHEET(name, row, **kw):
    """One row of Tamsin's own sheet (sprites/tamsin_<name>.png) for the intro, at her scale."""
    side = json.load(open(os.path.join(SCN, 'sprites', f'tamsin_{name}.json'), encoding='utf-8'))
    return {'file': side['file'], 'frame_width': side['frame_width'], 'frame_height': side['frame_height'],
            'columns': side['columns'], 'rows': side.get('rows', 1), 'row': side['directions'].index(row),
            'scale': side['scale'], **kw}


def intro_shadow():
    """Her shadow as the engine draws it (character.shadow: SHADOW_W x 8, rgba(16,14,40,0.7) at 0.7), for the intro."""
    from PIL import Image, ImageDraw
    path = os.path.join(SCN, 'sprites', 'intro_tamsin_shadow.png')
    im = Image.new('RGBA', (SHADOW_W, 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, SHADOW_W - 1, 7), fill=(16, 14, 40, round(255 * 0.7 * 0.7)))
    im.save(path)
    return {'file': 'sprites/intro_tamsin_shadow.png', 'frame_width': SHADOW_W, 'frame_height': 8, 'columns': 1,
            'frame_rate': 0, 'scale': 1}


def WALKER(frm, to, row, delay, lit, cue=None, until=None, **kw):
    """Tamsin walking from frm to to at her own pace and step rate, her shadow under her."""
    secs = round(((to[0] - frm[0]) ** 2 + (to[1] - frm[1]) ** 2) ** 0.5 / PACE['walk_speed'], 2)
    when = {**({'cue': cue} if cue else {}), 'delay': delay, **({'until': until} if until is not None else {})}
    shadow = {**intro_shadow(), 'at': [frm[0], frm[1] + 3], 'move': {'to': [to[0], to[1] + 3], 'seconds': secs}, **when}
    walker = {**TAMSIN_SHEET('walk', row, frame_rate=PACE['frame_rate'], filter=lit), 'at': list(frm),
              'move': {'to': list(to), 'seconds': secs}, **when, **kw}
    return secs, [shadow, walker]


def obj_sprite(o, **kw):
    sp = o['sprite']
    return {'file': sp['file'], 'frame_width': sp['frame_width'], 'frame_height': sp['frame_height'],
            'columns': sp.get('columns', 1), **({'rows': sp['rows']} if sp.get('rows', 1) > 1 else {}),
            'frame_rate': sp.get('frame_rate', 0), 'scale': sp.get('scale', 2.0),
            'at': [o['position']['x'], o['position']['y']],
            **({'filter': sp['filter']} if sp.get('filter') not in (None, 'none') else {}), **kw}


def intro_scenes():
    by_id = {o['id']: o for o in mill_objects}
    # 1. inside the mill: Mister Hob snoring by the fire (his snore on his frame 2, every 4 s), Tamsin out to the door
    # she stands by his chair from the first frame (facing the door), then crosses to it on the narrator's second line
    # (its clock starts 0.4 s before the cue, so it is already whole when the standing one goes: the fade is only seen
    # as she goes out through the door)
    walk_s, walk = WALKER(MILL_IN, MILL_DOOR, 'right', -0.4, MILL_LIT, cue='line:2', fade=0.4)
    for w in walk:
        w['move']['delay'] = 0.4
        w['until'] = round(walk_s + 0.3, 2)
    stand = [{**intro_shadow(), 'at': [MILL_IN[0], MILL_IN[1] + 3], 'until_cue': 'line:2', 'fade': 0.01},
             {**TAMSIN_SHEET('idle', 'right', frame_rate=2, filter=MILL_LIT), 'at': list(MILL_IN),
              'until_cue': 'line:2', 'fade': 0.01}]
    mill = {
        'background': 'backgrounds/mill.webp',
        'fade_in': 2.5,
        **({'music': 'audio/music_pond.mp3', 'music_volume': 0.3} if have('audio/music_pond.mp3') else {}),
        'ambient_lighting': {'flicker': False, 'lights': MILL_LIGHTS},
        # a slow drift up toward the window and its night sky, where the next scene opens
        'camera': {'from': {'zoom': 1.0}, 'to': {'zoom': 1.1, 'x': -42, 'y': -30}, 'seconds': 11},
        'sprites': [obj_sprite(by_id[k]) for k in ('hearth_coals', 'hearth_flames', 'hob_blanket', 'miller')] + stand + walk,
        # the room's bed under it at the gain the room plays it (the intro plays a scene `loop` at 0.7: too loud for a bed)
        'sounds': [*BED('ambient_mill'), *INTRO_SOUND('snore', 2.0, 0.5), *INTRO_SOUND('snore', 6.0, 0.5), *INTRO_SOUND('snore', 10.0, 0.5)],
        'effects': [{'type': 'sparks', 'at': [96, 500], 'color': [255, 170, 80], 'every': 4, 'delay': 3.0, 'until': 3.3}],
        'lines': [{**NL[0], 'pause': 1.4}, {**NL[1], 'pause': 0.5}],
        'hold': 10.4, 'tail': 0.5,
        'transition': 'dissolve', 'transition_seconds': 1.6,
    }
    # 2. the pond: the Moon hiccups, leans down for a sip and goes in; Tamsin comes out of the mill and down the bank
    out_s, out = WALKER(OUT_DOOR, START, 'down', OUT_AT, POND_LIT, cue='line:2', fade=0.3)
    stand_at = round(OUT_AT + out_s, 2)
    out[0]['until'] = out[1]['until'] = stand_at
    pond = {
        'background': 'backgrounds/pond.webp',
        'ambient_lighting': {'flicker': False, 'lights': POND_LIGHTS},
        'camera': {'from': {'zoom': 1.3, 'y': -80}, 'to': {'zoom': 1.0, 'y': 0}, 'seconds': 11},
        'sprites': [
            # in the sky, sleepy, hiccupping (frame 2) every couple of seconds, until she leans down for her sip
            MOON_SPRITE('moon', [0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 0, 2, 0, 0, 2], frame_rate=2, at=list(MOON_SKY),
                        until_cue='line:2', fade=0.05),
            MOON_SPRITE('moon', [0], frame_rate=0, at=list(MOON_SKY), cue='line:2', until=FALL, fade=0.05,
                        move={'to': list(MOON_LEAN), 'seconds': FALL - LEAN, 'delay': LEAN}),
            # the big hiccup that knocks her loose: she tumbles into the pond
            MOON_SPRITE('moon', [2], frame_rate=0, loop=False, at=list(MOON_LEAN), cue='line:2', delay=FALL,
                        until=SPLASH, fade=0.05,
                        move={'to': [MOON_SUNK[0], MOON_SUNK[1] + 40], 'seconds': SPLASH - FALL}, spin=260),
            # Sir Gideon on his post and the frog on its lily pad, as the game has them
            {**HERON_INTRO, 'at': [HERON_AT[0], HERON_AT[1]]}, {**FROG_INTRO, 'at': [FROG_AT[0], FROG_AT[1]]},
            # sat in the millpond up to her chins, still hiccupping (as the game has her)
            MOON_SPRITE('moon_sunk', [2, 0, 0, 0, 0, 2, 0, 0], frame_rate=2, at=list(MOON_SUNK), cue='line:2',
                        delay=SPLASH, fade=0.15),
            # Tamsin out of the mill door with her bucket, down the bank to where the game starts her, facing us
            *out,
            {**intro_shadow(), 'at': [START[0], START[1] + 3], 'cue': 'line:2', 'delay': stand_at, 'fade': 0.01},
            {**TAMSIN_SHEET('idle', 'down', frame_rate=2, filter=POND_LIT), 'at': list(START), 'cue': 'line:2',
             'delay': stand_at, 'fade': 0.01},
        ],
        'effects': [
            {'type': 'particles', 'motion': 'twinkle', 'area': [0, 0, 960, 240], 'count': 24, 'color': [230, 235, 255],
             'size': 2},
            {'type': 'sparks', 'at': [MOON_SUNK[0], MOON_SUNK[1] - 10], 'color': [210, 225, 255], 'every': 0.05,
             'cue': 'line:2', 'delay': SPLASH, 'until': SPLASH + 0.6},
            {'type': 'shake', 'amount': 6, 'cue': 'line:2', 'delay': SPLASH, 'until': SPLASH + 0.4},
        ],
        # the intro's own mixer plays one-shots at 0.9; these volumes land them on the effects' row of the loudness table
        'sounds': [*BED('ambient_pond'), *INTRO_SOUND('hic', 1.2, HIC_V), *INTRO_SOUND('hic', 3.2, HIC_V),
                   *INTRO_SOUND('hic', FALL - 0.1, HIC_V, cue='line:2'), *INTRO_SOUND('sploosh', SPLASH, 0.45, cue='line:2'),
                   *INTRO_SOUND('hic', SPLASH + 1.4, HIC_V, cue='line:2')],
        'lines': [{**NL[2], 'pause': 0.9}, {**NL[3], 'pause': 0.4}, {**NL[4], 'pause': 0.6}],
        'hold': 11.0,
        'tail': 0.8,
        'transition': 'cut',                           # on the pond's own picture: play starts from it
    }
    return [mill, pond]


# ── the mill ─────────────────────────────────────────────────────────────────────────────────────────────────────
HEARTH_HANDS = (120, 540)                               # the coals, from the hearthstone's front (clear of the chair)
HEARTH_SPOT = spot(HEARTH_HANDS, 'crouch', 'left')
HOB_HANDS = (296, 426)                                  # Mister Hob's beard: the feather she holds reaches up to his nose (a child's reach, from the boards)
HOB_SPOT = spot(HOB_HANDS, 'reach', 'left')
MIRROR_SPOT = (692, 600)
HOB_LIT = 'brightness(0.55) saturate(0.9)'
CAP_THROWN = (238, 318)                                 # the cap in the sneeze frame, above his head (feet anchor)
CAP_H = json.load(open(os.path.join(SCN, 'sprites', 'nightcap_hob.json'), encoding='utf-8'))['frame_height']
CAP_HELD = (HOB_HANDS[0] + 24, HOB_HANDS[1])           # held by the brim, hanging toward her, clear of his face
CAP_CAUGHT = (CAP_HELD[0], round(CAP_HELD[1] + CAP_H * UY / 2))     # into her hands as she reaches (feet anchor)
# no glow on pickups (owner, Dec 16 2026): a pickup reads by its size, contrast and its Look line

SNEEZE = [SF('cap_taken'), SCORE('nightcap', 3), HIDE('miller'), SHOW('miller_sneeze'), *SFX('sneeze'),
          HOB("Ah... ah... AH-CHOO!", portrait={"image": "portraits/miller_sneeze.png", "name": "Mister Hob"}),
          # the cap pops up off his head and drops into her hands: she reaches as it falls and holds it a moment
          # (round 3: show the catch, not tell it)
          DELAY(0.9, [HIDE('miller_sneeze'), SHOW('miller_bare'), SHOW('cap_flight'),
                      MOVE_OBJ('cap_flight', [CAP_THROWN, (300, 262), CAP_CAUGHT], 0.7, hide_at_end=True),
                      DELAY(0.35, [play_pose(steps=[pose_step('hob_reach', 0.35),
                                                    pose_step('hob_reach', 0.6,
                                                              effects=[SHOW(held('nightcap_hob', CAP_HELD, 'mill'))])],
                                             then=[HIDE('nightcap_hob_mill'), ADD('nightcap'),
                                                   SAY("Off flies the nightcap, and I catch it. He snores on, bald as "
                                                       "an egg.")])])])]

# the table's three things, each taken with her reach from the table's near side, her hand on it (UY: units per pixel)
HONEY_AT = (752, 404)
TAKE_HONEY = TAKE('mill', MILL_FLOOR, 'honey', 'reach', 'right', (752, 404 - 6 * UY), [ADD('honey_hard'), HIDE('honey')])
TAKE_LOAF = TAKE('mill', MILL_FLOOR, 'loaf', 'reach', 'right', (705, 404 - 5.5 * UY), [ADD('stale_loaf'), HIDE('loaf')])
TAKE_GRATER = TAKE('mill', MILL_FLOOR, 'grater', 'reach', 'right', (664, 404 - 6 * UY), [ADD('grater'), HIDE('grater')])
mill_objects = [
    obj('hearth', 'Hearth', 'The hearth.', 0, 225, 202, 375, [
        I('look', SAY("The hearth. Mister Hob banks the embers before he sleeps. They'll glow till morning.")),
        I('hand', SAY("Warm. Lovely and warm, after the pond.")),
        U('honey_hard', [SCORE('honey', 2), play_pose('hearth_crouch', 2.0, also=[held('prop_honey', HEARTH_HANDS, 'mill')], then=[
            TRANSFORM('honey_hard', 'honey_runny'),
            SAY("I set the jar by the embers. The honey slumps, then runs, gold as a sunset.")])]),
        U('honey_runny', SAY("Any warmer and it'll boil.")),
        U('honey_ladle', SAY("Any warmer and it'll boil.")),
        U('stale_loaf', SAY("Toast it? It's past toasting. It's past everything but grating.")),
        U('nightcap', SAY("Warm it? It's warm already. It's been on Mister Hob's head.")),
    ], walk_to=(*HEARTH_SPOT, 'left')),
    obj('window', 'Window', 'The window.', 209, 94, 101, 126, [
        I('look', SAY("No moon at the window. Just the dark, and my own face looking worried."), [NF('moon_up')]),
        I('look', SAY("Moonlight at the window again.")),
    ], walk_to=(300, 636, 'up')),
    obj('miller', 'Mister Hob', 'Mister Hob, asleep.', 282, 490, 130, 150, [
        I('look', SAY("Mister Hob, asleep in his chair, holding his nightcap on with both hands like a man holding "
                      "his hat in a gale. Woken before dawn he's a bear with a sore head, and the bear blames me.")),
        I('talk', {**RANDOM("Mmf. Hands off... a man's cap is his castle...",
                            "Honey's gone hard as a hob-nail again... every blessed winter...",
                            "Mind the heron... he'll want his fish... he always wants his fish..."),
                   'speaker': 'Mister Hob'}),
        I('hand', [SF('hob_stirred'), *SFX('snore'),
                   SAY("I tug at the nightcap. He holds on tighter, grunts, and one eye very nearly opens. I let go.")],
          [NF('hob_stirred')]),
        I('hand', HOB_ROARS(), [F('hob_stirred')]),
        I('move', [SF('hob_stirred'), *SFX('snore'),
                   SAY("I put a hand on his shoulder to shake him, and he growls in his sleep like the mill dog. "
                       "Mister Hob, woken at midnight? I'd rather wade the pond.")], [NF('hob_stirred')]),
        I('move', HOB_ROARS(), [F('hob_stirred')]),
        U('heron_feather', [play_pose('hob_reach', 1.4, also=[held('held_feather', HOB_HANDS, 'mill')], then=SNEEZE)]),
        U('stale_loaf', SAY("He'd only snore crumbs at me.")),
        U('ladle', SAY("Spoon-feed him in his sleep? He'd sleep through that too.")),
    ], sprite=S('miller', filter=HOB_LIT, **({'frame_sounds': {'2': 'audio/snore.mp3'}} if have('audio/snore.mp3') else {})),
        walk_to=(*HOB_SPOT, 'left'), name_in_line='Mister Hob', look_range=False, talk_range=False),
    prop('cap_flight', 'Nightcap', *CAP_THROWN, S('nightcap_hob', pass_through=True, filter=HOB_LIT), visible=False),
    prop('miller_sneeze', 'Mister Hob sneezing', 282, 490, S('miller_sneeze', pass_through=True, filter=HOB_LIT), visible=False),
    *[prop(r, 'Mister Hob, woken', 282, 490, S(r, pass_through=True, filter=HOB_LIT), visible=False)
      for r in ('miller_roar', 'miller_roar_bare')],
    obj('miller_bare', 'Mister Hob', 'Mister Hob, asleep, bare-headed.', 282, 490, 130, 150, [
        I('look', SAY("Mister Hob, bald as an egg and whistling through his nose. He'll never miss the cap.")),
        I('talk', {**RANDOM("Mm... cold head... mm...",
                            "Who's had my cap... the heron, I'll be bound... thieving bird...",
                            "Sing up, Tam... can't hear you... sing up..."),
                   'speaker': 'Mister Hob'}),
        I('hand', [*SFX('snore'), SAY("I pat his bald head. He snores on, smacking his lips.")]),
        I('move', [SF('hob_stirred'), SAY("Shake him? He's snoring like a happy man with a cold head. Let him.")],
          [NF('hob_stirred')]),
        I('move', HOB_ROARS(bare=True), [F('hob_stirred')]),
        U('nightcap', SAY("I'll give it back in the morning. He won't wake for it now.")),
    ], sprite=S('miller_bare', filter=HOB_LIT), visible=False, walk_to=(*HOB_SPOT, 'left'), name_in_line='Mister Hob',
        look_range=False, talk_range=False),
    obj('millstones', 'Millstones', 'The millstones.', 349, 281, 265, 244, [
        I('look', SAY("The millstones, still for the night. Two tons of stone, and they grind like a cat purring.")),
        I('hand', SAY("Cold, and dusted with flour. My job tomorrow is sweeping that up.")),
        U('stale_loaf', SAY("The stones are stopped. And that loaf would stop them anyway.")),
    ], walk_to=(480, 600, 'up')),
    obj('sacks', 'Flour Sacks', 'Flour sacks.', 537, 400, 98, 133, [
        I('look', SAY("Flour sacks, fat as sleeping pigs. The sieve lives on top, when Mister Hob hasn't been washing it in the race.")),
        I('hand', SAY("Heavy. Mister Hob carries two at once and complains about his back for a week.")),
    ], walk_to=(590, 600, 'up')),
    obj('shelf', 'Shelf', 'The shelf of jars.', 607, 110, 183, 124, [
        I('look', SAY("Jars of pickles, jars of pickled pickles, and a bottle Mister Hob calls his cough medicine.")),
        I('hand', SAY("Nothing up there for the Moon. Unless she likes pickles.")),
    ], walk_to=(700, 600, 'up')),
    # the honey on the table's far end (it stood on the high shelf, out of her reach, and left it with no one reaching)
    obj('honey', 'Honey Jar', 'A honey jar on the table.', *HONEY_AT, 24, 34, [
        I('look', SAY("A jar of honey at the end of the table, where Mister Hob left it after his cocoa.")),
        I('hand', [*TAKE_HONEY[0], SAY("The honey jar. It's set solid in the cold, hard as a candle.")]),
    ], sprite=S('prop_honey'), walk_to=TAKE_HONEY[1], look_range=160),
    obj('mirror', 'Mirror', 'A round mirror.', 645, 230, 95, 122, [
        I('look', SAY("Me, in a nightcap. I look exactly like someone who's asleep. Which is the idea."), [cap_on]),
        I('look', [SAY("Curls like a thundercloud, a red bow holding them down, and Gran's plum shawl knotted twice so it stays put. Good evening, me."),
                   SCORE('b_mirror', 1, bonus=True)]),
        I('hand', SAY("Cold glass. My breath fogs it, then it clears.")),
        U('nightcap', [EQUIP('nightcap'), SF('cap_on'), SCORE('cap_on', 1),
                       SAY("I pull Mister Hob's nightcap on. It's warm, it's enormous and it smells of him. I look "
                           "fast asleep.")], [NF('cap_on')]),
        U('nightcap', [UNEQUIP('nightcap'), SF('cap_on', 'false'),
                       SAY("I take the nightcap off. My curls spring straight back up.")]),
    ], walk_to=(*MIRROR_SPOT, 'up')),
    obj('table', 'Table', 'A little table.', 631, 394, 161, 136, [
        I('look', SAY("Mister Hob's little table, where he eats his supper and loses at cards to himself.")),
        I('hand', SAY("Mister Hob's table, with Tuesday's crumbs still on it.")),
    ], walk_to=(712, 600, 'up')),
    obj('loaf', 'Stale Loaf', 'A stale loaf on the table.', 705, 404, 40, 24, [
        I('look', SAY("Tuesday's loaf. Or last Tuesday's. Hard enough to drive nails.")),
        I('hand', [*TAKE_LOAF[0], SAY("The stale loaf. I knock on it. It knocks back.")]),
    ], sprite=S('prop_loaf'), walk_to=TAKE_LOAF[1], look_range=160),
    obj('grater', 'Nutmeg Grater', 'A little tin grater on the table, by the loaf.', 664, 404, 30, 24, [
        I('look', SAY("Mister Hob's nutmeg grater, left out on the table by the loaf. Nutmeg on his cocoa, every night.")),
        I('hand', [*TAKE_GRATER[0], SAY("The nutmeg grater. Small, sharp and smelling of Christmas.")]),
    ], sprite=S('prop_grater'), walk_to=TAKE_GRATER[1], look_range=160),
    obj('mill_exit', 'Door', 'The door out to the pond.', 809, 169, 133, 337, [
        I('look', SAY("The door out to the pond, and the Moon.")),
        *same_as(I('move', [VIEW('pond', at=(800, 668))]), 'hand'),
    ], walk_to=(870, 610, 'up')),
]
# the hearth crouch and the reach to Mister Hob: poses with and without the cap, each at its own spot
for kind, side, at, oid in (('crouch', 'left', HEARTH_SPOT, 'hearth_crouch'), ('reach', 'left', HOB_SPOT, 'hob_reach')):
    mill_objects += [prop(oid, 'Tamsin', *at, S(f'tamsin_{kind}_{side[0]}', pass_through=True), visible=False),
                     prop(f'{oid}_cap', 'Tamsin', *at, S(f'tamsin_{kind}_cap_{side[0]}', pass_through=True), visible=False)]


def _capped_local(node):
    """play_pose on the mill's own pose objects picks the capped twin while she wears the nightcap."""
    for o in mill_objects:
        for i in o.get('interactions', []):
            then = i['then']
            for k, e in enumerate(then):
                if e.get('type') == 'play_pose' and e.get('object') in ('hearth_crouch', 'hob_reach'):
                    capped = {**e, 'object': e['object'] + '_cap'}
                    then[k] = IF([cap_on], [capped], [e])
_capped_local(None)

# ── the bee garden, left of the pond (Dec 17 2026: a room mostly for the view, with the honey ladle and a wonder) ──
# backgrounds/garden.webp: the apple tree with its low branch (the owl), three straw skeps on a bench, the gate to the
# lane and the sleeping village, the Moon's glow coming up over the hedge from the pond on the right.
OWL_AT = (300, 197)                                     # on the apple tree's low branch (feet)
# the ladle in the grass: she crouches to it, her hands on it
TAKE_LADLE = TAKE('garden', GARDEN_FLOOR, 'ladle', 'crouch', 'left', (456, 530 - 5.5 * UY), [ADD('ladle'), HIDE('ladle_spot')])
garden_objects = [
    obj('skeps', 'Bee Skeps', "Mister Hob's beehives: three straw skeps on a bench.", 292, 330, 226, 112, [
        I('look', SAY("Mister Hob's bees, three straw skeps of them, asleep on their bench. Every jar of honey on his "
                      "shelf came out of these.")),
        I('talk', [SF('told_bees'), *LEARN('heard_bees'), *SFX('bee_hum'),
                   SAY("In our village you tell the bees the news, or they pack up and leave. So I lean close and "
                       "whisper: the Moon fell in the millpond."),
                   SAY("All three skeps hum back at me, sleepy and low: long, long, short. The bees' bit of the "
                       "Rising Song, the end of it, that brings her home.", journal=True),
                   SCORE('b_bees', 1, bonus=True)], [NF('told_bees')]),
        I('talk', [*SFX('bee_hum'), SAY("The bees hum it again: long, long, short. They've heard, and they're not "
                                        "leaving.")]),
        I('hand', SAY("Not at midnight. Bees woken at midnight are bees in a temper, and there are thousands of them.")),
        I('move', SAY("Lift a skep? Mister Hob does that in daylight, in a veil and gloves, humming. I've none of those.")),
        U('honey_hard', SAY("Give them back their honey? They'd only want to know why it's gone hard.")),
        U('nightcap', SAY("The bees don't need to dream. They need to sleep.")),
    ], walk_to=(590, 600, 'left'), talk_range=60),          # she leans close to whisper: Talk walks her up to the bench
    obj('ladle_spot', 'Ladle', 'A wooden ladle in the grass under the bee bench.', 456, 530, 50, 26, [
        I('look', SAY("Mister Hob's honey ladle, fallen off its hook on the bee bench into the grass.")),
        I('hand', [*TAKE_LADLE[0], SAY("The honey ladle. It holds a good spoonful, and it's still a "
                                       "bit sticky from summer.")]),
    ], sprite=S('prop_ladle'), walk_to=TAKE_LADLE[1], look_range=160),
    obj('apple_tree', 'Apple Tree', 'An old gnarled apple tree.', 0, 0, 250, 500, [
        I('look', SAY("Mister Hob's apple tree, older than the mill. The apples are small, red and sour enough to make "
                      "you whistle.")),
        I('hand', SAY("The apples are out of reach. Which, with apples that sour, is a kindness.")),
    ], walk_to=(320, 580, 'left')),
    obj('owl', 'Owl', 'A little brown owl on the apple branch.', *OWL_AT, 44, 62, [
        I('look', SAY("A little brown owl on the low branch, looking at me with both eyes. Owls don't like a moonless "
                      "night any better than I do. Nothing to see by.")),
        I('talk', [*LEARN('heard_owl'), *SFX('hoot'), SAY("'Hoo,' I say. 'Hoo. Hoo. Hoooooo,' says the owl, which is "
                                                         "more than I said."),
                   SAY("Short, short, long. The owl's bit of the Rising Song: he takes it up after the frogs.",
                       journal=True)], [NF('heard_owl')]),
        I('talk', [*SFX('hoot'), SAY("'Hoo. Hoo. Hoooooo.' Short, short, long. The owl's bit, again.")]),
        I('hand', [*SFX('hoot'), SAY("He's up out of reach. He hoots at my hand, once, the way Sir Gideon would if Sir "
                                     "Gideon hooted.")]),
        U('heron_feather', SAY("He looks at the heron's feather and then at me, as if I'd brought him the wrong bird.")),
    ], sprite=S('owl', filter='brightness(0.45) saturate(0.55) hue-rotate(-10deg)'), walk_to=(330, 560, 'up'), look_range=False, talk_range=False),
    obj('gate', 'Garden Gate', 'The garden gate, and the lane to the village.', 598, 352, 120, 130, [
        I('look', SAY("The garden gate, and the lane up the hill to the village. Every window up there is dark. "
                      "Nobody knows the Moon's in our pond but me.")),
        I('hand', SAY("Not at midnight. By the time I'd knocked anyone awake they'd say I dreamed it, and send me "
                      "back to bed.")),
        I('move', SAY("Up to the village in my nightgown? The Moon needs me here.")),
    ], walk_to=(660, 540, 'up')),
    obj('village', 'Village', 'The village on the hill, asleep.', 400, 120, 420, 170, [
        I('look', SAY("The village, fast asleep. The church spire is black against the sky, right where the Moon "
                      "ought to be hanging over it.")),
    ], look_range=False),
    obj('moonglow', 'Glow over the hedge', 'A silver glow over the hedge.', 820, 110, 140, 300, [
        I('look', SAY("Over the hedge, the Moon's light, coming up off the millpond like steam off a bath."),
          [NF('moon_up')]),
        I('look', SAY("Moonlight over the hedge, from the sky again, the way it should come.")),
    ], look_range=False),
    obj('foxgloves', 'Foxgloves', 'Foxgloves and lavender.', 0, 470, 252, 250, [
        I('look', SAY("Foxgloves and lavender. Mister Hob says the foxgloves are for looking at and never, ever for "
                      "tasting.")),
        I('hand', SAY("Look, don't taste. I keep my hands to myself.")),
    ], walk_to=(320, 650, 'left'), look_range=False),
    obj('garden_exit', 'Path to the pond', 'The flagstone path back to the millpond.', 896, 460, 64, 190, [
        I('look', SAY("The flagstones lead back round the hedge to the millpond, and the Moon.")),
        *same_as(I('move', [VIEW('pond', at=POND_FROM_GARDEN)]), 'hand'),
    ], walk_to=(934, 600, 'right'), color=NAV),
]

# ── the mill race, round the back of the mill (Dec 17 2026: the flour sieve, a wonder, and a slimy footbridge) ──────
# backgrounds/race.webp: the mill's back wall and back door on the left with a nail beside it (the sieve), the sluice
# gate shut with its chained hand-wheel, the race running hard toward the mill, a plank footbridge over it, the weir.
SIEVE_NAIL = (264, 398)                                 # the sieve hangs by its rim on the nail (bottom-centre)
RACE_SPLASH = (722, 520)                                # where the race takes her, under the footbridge
BRIDGE_FOOT = (790, 584)                                # the bank at the footbridge's end
BRIDGE_ON = (742, 510)                                  # a step out onto the plank from the bank
BRIDGE_WARNING = [SF('bridge_warned'), *SFX('creak'),
                  SAY("One clog on the plank and it skids out from under me like soap on a washboard. The race under "
                      "it is going faster than Mister Hob's cart. I step back, very carefully.")]
BRIDGE_DEATH = DIE("Put Through the Mill",
                   "You tried the footbridge again. It was exactly as slippery as before. The race took you down to the "
                   "sluice faster than a cart, and the sluice doesn't open for apprentices. Mister Hob found your clogs "
                   "in the morning. You were in the millpond, keeping the Moon company.")
# the sieve off its nail: her reach up the wall, her hand on its rim
# (the floor stops short of the old nail's reach, so the nail is lower on the wall, where her hand gets to: a child's
# reach since Dec 22 2026)
TAKE_SIEVE = TAKE('race', RACE_FLOOR, 'sieve', 'reach', 'left', (SIEVE_NAIL[0], SIEVE_NAIL[1] - 7 * UY), [ADD('sieve'), HIDE('sieve')],
                  reach=72)
SIEVE_NAIL = (SIEVE_NAIL[0], round(TAKE_SIEVE[2][1] + 7 * UY))
race_objects = [
    obj('sieve', 'Flour Sieve', 'A flour sieve hung on a nail by the back door.', *SIEVE_NAIL, 44, 40, [
        I('look', SAY("Mister Hob's flour sieve, hung by its rim on the nail to dry. He washes it in the race, and the "
                      "flour runs out of it like milk.")),
        I('hand', [*TAKE_SIEVE[0], SAY("The flour sieve. The mesh is fine as cobweb, and still damp.")]),
    ], sprite=S('prop_sieve'), walk_to=TAKE_SIEVE[1], look_range=160),
    obj('back_door', 'Back Door', "The mill's back door.", 112, 352, 92, 228, [
        I('look', SAY("The mill's back door. Mister Hob bolts it every night. He says the front door is for people and "
                      "the back door is for draughts.")),
        *same_as(I('hand', SAY("Bolted on the inside. The front door's round by the pond.")), 'move'),
    ], walk_to=(160, 640, 'up')),
    obj('mill_back', 'Mill', 'The back of the mill.', 0, 120, 112, 470, [
        I('look', SAY("The back of the mill, all grey stone and moss, with the thatch hanging over it like a fringe "
                      "that needs cutting.")),
        I('hand', SAY("Cold stone, mossy at the corners. Mister Hob says the mill was here before the village was.")),
    ], walk_to=(90, 640, 'left')),
    obj('sluice', 'Sluice Gate', 'The sluice gate, shut, its wheel chained.', 352, 292, 122, 222, [
        I('look', SAY("The sluice gate, shut for the night, with a chain round its wheel. Shut, the race goes over the "
                      "weir instead, and the mill wheel stands still.")),
        I('hand', SAY("The chain's padlocked. Mister Hob doesn't trust anyone with the mill after dark, not even the "
                      "mill.")),
        I('move', SAY("If I could open it, the wheel would start turning with nobody minding the stones. I'll leave it "
                      "to Mister Hob.")),
    ], walk_to=(420, 652, 'up')),
    obj('race_water', 'Mill Race', 'The mill race, running fast.', 340, 470, 360, 124, [
        I('look', SAY("The mill race, the stream that turns the wheel. Tonight it runs black and loud, with nothing up "
                      "there to make it shine.")),
        I('hand', SAY("Ice cold, and it pulls at my fingers like it wants the rest of me too.")),
        I('move', SAY("In there? It goes faster than I can run. No.")),
        U('bucket', SAY("I'd lose the bucket and my arm with it. The pond's water is calmer.")),
        U('sieve', SAY("Not here. Anything I caught in this would be halfway to the sea before I lifted it.")),
    ], walk_to=(520, 640, 'up')),
    obj('footbridge', 'Footbridge', 'A plank footbridge over the race, green with slime.', 560, 404, 248, 120, [
        I('look', SAY("A plank footbridge over the race, with no rail and a coat of green slime. Mister Hob says it's "
                      "for the eels.")),
        I('move', BRIDGE_WARNING, [NF('bridge_warned')]),
        I('move', [TRAVERSE([BRIDGE_FOOT, BRIDGE_ON], 0.9, 'walk',
                            then=TUMBLE('left', 'race', 'slip', BRIDGE_DEATH))], [F('bridge_warned')]),
        I('hand', SAY("Slimy and cold. My fingers come away green.")),
    ], walk_to=(*BRIDGE_FOOT, 'up')),
    obj('weir', 'Weir', 'The weir, white water spilling over it.', 786, 356, 174, 112, [
        I('look', SAY("The weir, where the race spills over into the brook while the sluice is shut. White water, even "
                      "with no moon to light it.")),
        I('hand', SAY("It's on the far side of the race. I'm staying on this one.")),
    ], look_range=False),
    obj('glowworms', 'Glow-worms', 'Little green lights in the grass across the race.', 610, 268, 350, 84, [
        I('look', [SAY("Glow-worms! A dozen little green lamps in the long grass across the race. Mister Hob says they "
                       "only come out on the darkest nights, to light the way for whoever's lost."),
                   SF('glow_seen'), SCORE('b_glow', 1, bonus=True)], [NF('glow_seen')]),
        I('look', SAY("The glow-worms, still lit. Somebody's lost tonight, and it's the Moon.")),
    ], look_range=False),
    obj('hedgehog', 'Hedgehog', 'A hedgehog snuffling by the ferns.', 900, 552, 40, 30, [
        I('look', SAY("A hedgehog, snuffling for slugs at the edge of the ferns. He's the only one up besides me, and "
                      "he's far busier.")),
        I('talk', SAY("I say good evening. He doesn't stop for me. Slugs first, then manners.")),
        I('hand', [*SFX('huff'), SAY("He huffs at me and tucks his nose in, a pincushion with opinions. All right, "
                                     "all right.")]),
    ], sprite=S('hedgehog', filter='brightness(0.6) saturate(0.8) hue-rotate(-10deg)'), walk_to=(790, 590, 'right'), look_range=False, talk_range=False),
    obj('alders', 'Alders', 'Alder trees on the far bank.', 610, 0, 350, 268, [
        I('look', SAY("Alders on the far bank, black against the sky. In the daytime the kingfisher sits in them and "
                      "laughs at Sir Gideon.")),
    ], look_range=False),
    obj('race_exit', 'Path to the pond', 'The path back round the mill to the millpond.', 0, 590, 64, 130, [
        I('look', SAY("The path back round the mill to the millpond.")),
        *same_as(I('move', [VIEW('pond', at=POND_FROM_RACE)]), 'hand'),
    ], walk_to=(26, 668, 'left'), color=NAV),
    prop('splash_race', 'Splash', *RACE_SPLASH, S('splash', pass_through=True), visible=False),
]

# the singing pose at the pond: she sings with her eyes shut as the Moon rises (the climax plays it)
pond_objects += POSE_OBJECTS
pond_objects += SPLASHES
# what she holds in her poses: drawn over her only while the pose plays
pond_objects += [h for h in HELD if h['id'].endswith('_pond')]
mill_objects += [h for h in HELD if h['id'].endswith('_mill')]
for _room, _list in (('mill', mill_objects), ('garden', garden_objects), ('race', race_objects)):
    _list += TAKE_PROPS.get(_room, [])

# What the player will try with each item on each thing (first match wins: these go after the interactions above,
# so they never shadow one; a pair already answered above is skipped).
TRIES = {
    'bucket': {'heron': None, 'frog': "He's not getting in a bucket. He has a lily pad.",
               'wheel': "The wheel fills its own buckets, when it turns."},
    'water_bucket': {'frog': "He's got a whole pond. He doesn't need a bucket of it.",
                     'moon': "She's had quite enough pond for one night."},
    'sieve': {'moon': "Sieve the Moon? She'd only come through in pieces.",
              'heron': "He'd only look at it, and then at me, and then write something down.",
              'frog': "He hops out of the sieve and back onto his pad. Not him."},
    'breadcrumbs': {'moon': "Crumbs, on the hiccups? She'd only choke."},
    'heron_feather': {'moon': "Tickling never cured a hiccup. Something sweet, she said.",
                      'frog': "He doesn't sneeze. Frogs don't. Not even for magistrates."},
    'nightcap': {'frog': "It's far too big for him. He'd vanish."},
    'ladle': {'heron': "He's not a ladle sort of bird."},
    'honey_ladle': {'heron': "He doesn't take honey. Only fish, and offence.",
                    'frog': "Honey for a frog? That spoonful is the Moon's medicine."},
}
_by_id = {o['id']: o for o in pond_objects + mill_objects + garden_objects + race_objects}
for item_id, lines in TRIES.items():
    for oid, text in lines.items():
        if text is None:
            continue
        o = _by_id[oid]
        if any(i['verb'] == 'use_item' and i.get('item') == item_id for i in o['interactions']):
            sys.exit(f'TRIES: {item_id} on {oid} is answered above already')
        o['interactions'].append(U(item_id, SAY(text)))

# the things that move (build_idle_life.py): the hearth's flames and embers, read off the mill's own pixels
IDLE_LIFE = json.load(open(os.path.join(HERE, 'idle_life.json'), encoding='utf-8'))
# and the life in the garden and at the race (build_night_life.py): a moth, the glow over the hedge, the weir's
# white water and the race's foam, read off each painting's own pixels
IDLE_LIFE.update(json.load(open(os.path.join(HERE, 'night_life.json'), encoding='utf-8')))
ROOM_OBJECTS = {'pond': pond_objects, 'mill': mill_objects, 'garden': garden_objects, 'race': race_objects}
for k, v in IDLE_LIFE.items():
    ROOM_OBJECTS[v['view']].append(
        prop(k, v['name'], *v['position'], {**v['sprite'], 'filter': 'none', 'edge_ok': ['left', 'right', 'top', 'bottom']}))

# Items, each with its icon (items/<id>.png, build_sprites.py). pocket(id, name, desc, built-in icon, look line).
items = [
    pocket('bucket', 'Bucket', 'My water bucket, empty.', 'tool',
           SAY("Mister Hob's bucket. I came out to fill it for the kettle. That feels like a long time ago.")),
    pocket('water_bucket', 'Bucket of Water', 'A bucket of pond water.', 'tool',
           SAY("Pond water, cold and silver. Something for a fish to ride in.")),
    pocket('minnow_bucket', 'Minnow in a Bucket', 'A minnow, swimming in my bucket.', 'tool',
           SAY("One minnow, swimming in circles, furious. He's the heron's toll.")),
    pocket('stale_loaf', 'Stale Loaf', 'Too hard to eat, too good to waste.', 'note',
           SAY("Hard as a doorstop. You couldn't cut it with an axe.")),
    pocket('grater', 'Nutmeg Grater', 'A little tin grater.', 'tool',
           SAY("For nutmeg at Christmas, and for nothing else the rest of the year.")),
    pocket('breadcrumbs', 'Breadcrumbs', 'A bundle of breadcrumbs.', 'note',
           SAY("A whole loaf of crumbs in my handkerchief. Minnows would come a mile for these.")),
    pocket('sieve', 'Flour Sieve', 'Fine as cobweb, and shedding flour.', 'tool',
           SAY("A round sieve, fine as cobweb. Flour goes through it. Not much else does.")),
    pocket('heron_feather', 'Heron Feather', "Sir Gideon's receipt, soft at the tip.", 'note',
           SAY("A long grey feather, soft as a breath at the tip. Sir Gideon's receipt. I'm to keep it, apparently.")),
    {**pocket('nightcap', 'Nightcap', "Whoever wears it looks fast asleep.", 'note',
              SAY("Red and white stripes and a pom-pom, still warm. Whoever wears it looks asleep.")),
     'wearable': NIGHTCAP_WORN},
    pocket('honey_hard', 'Set Honey', 'A jar of honey, set solid.', 'note',
           SAY("Set hard as a candle in the cold. It needs warming.")),
    pocket('honey_runny', 'Runny Honey', 'A jar of runny honey.', 'note',
           SAY("Gold and running, and warm from the fire. Something sweet, slowly, on a spoon.")),
    pocket('ladle', 'Ladle', 'It holds a good spoonful of anything.', 'tool',
           SAY("A wooden ladle, a bit chewed. It holds a good spoonful.")),
    pocket('honey_ladle', 'Ladle of Honey', 'A ladle full of honey.', 'note',
           SAY("A big spoonful of warm honey, dripping. Hiccup medicine, for a Moon.")),
]
ITEM_FALLBACK = {
    'bucket': "Not the {object}. The bucket's for water.",
    'water_bucket': "I'm not sloshing pond water on the {object}.",
    'minnow_bucket': "The minnow's the heron's toll, not something for the {object}.",
    'stale_loaf': "The loaf won't do a thing for the {object}. It barely does a thing for bread.",
    'grater': "Grate the {object}? Not tonight.",
    'breadcrumbs': "Crumbs on the {object} only make a mess.",
    'sieve': "The {object} doesn't need sieving.",
    'heron_feather': "I tickle the {object}. Nothing happens. It wants a nose.",
    'nightcap': "The {object} doesn't need a nightcap. I might.",
    'honey_hard': "The honey's set like stone. It won't help the {object}.",
    'honey_runny': "Not on the {object}. That honey is for the Moon.",
    'ladle': "An empty ladle and the {object}. Nothing to say to each other.",
    'honey_ladle': "Not on the {object}. That's the Moon's medicine.",
}
for it in items:
    it['icon_file'] = f'items/{it["id"]}.png'
    del it['icon']
    it['fallback'] = [ITEM_FALLBACK[it['id']]]

# Combinations: the crumbs and the spoonful are made; the rest are answers to natural tries
COMBOS = [
    combo('stale_loaf', 'grater', 'breadcrumbs',
          "I grate the whole stale loaf into my handkerchief. My knuckles will never be the same. Breadcrumbs.",
          then=[SCORE('grated', 1), *SFX('grate')]),
    combo('honey_runny', 'ladle', 'honey_ladle',
          "I pour a big spoonful of warm honey into the ladle. The jar's empty. The ladle's full.",
          then=[SCORE('spoonful', 1)]),
    *[combo(a, b, a, text, consumes=False) for a, b, text in [
        ('honey_hard', 'ladle', "The honey's set like stone. The ladle just knocks on it."),
        ('sieve', 'breadcrumbs', "Sieve the crumbs? They're crumbs. They're as small as they're getting."),
        ('sieve', 'bucket', "A sieve in a bucket. Now I've a bucket with a lid that leaks."),
        ('heron_feather', 'nightcap', "A feather in my cap? Not that kind of cap."),
        ('stale_loaf', 'honey_runny', "Honey on that loaf would only make a sticky doorstop."),
        ('stale_loaf', 'bucket', "Soak it in pond water? Then it's soggy and stale."),
    ]],
]

# ── the opening: dropped onto the bank (setting.wake), then Tamsin speaking, each line after the last one's voice ──
OPEN_GOAL = ("She can't stay down here. Without her the tide won't turn, and the nights will stay black as a coal-hole. "
             "I'll have to talk to her.")
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=1.6),
    *[BEAT(SAY(t, c, lock=True), after_voice=True, wait=0.35) for c, t in OPENING[1:]],
    BEAT(SAY(OPEN_GOAL), after_voice=True, wait=0.5))

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death') if have(f'audio/{k}.mp3')}

# Hints: the LAST matching one is shown, so the order is least to most urgent. Each nudges first, then answers.
hints_pond = [
    H("The Moon told me: pay the heron's toll, cure her hiccups, and find a dreamer to sing her up.",
      nudge="I should talk to the Moon and ask how to get her up."),
    # the full ladle keeps: below the toll and nightcap hints, so it never hides the next step of those
    # the honey sits under the toll's hints: the toll is the longer chain, so while it is open its hints lead
    H("Mister Hob warms his honey by the embers. Then it goes in his honey ladle, out in the bee garden.",
      [NF('hiccups_cured'), NHAS('honey_ladle')], nudge="Something sweet, slowly, on a spoon, the Moon said."),
    H("I'll give the Moon her spoonful of honey.", [HAS('honey_ladle')], nudge="The honey's on the spoon."),
    H("I need one fish for Sir Gideon. Minnows come up for crumbs, and a fish needs water to ride in.",
      [NF('toll_paid'), NHAS('minnow_bucket')], nudge="Sir Gideon wants a fish. There are minnows in the shallows."),
    H("I could grate Mister Hob's stale loaf with his nutmeg grater, and scatter the crumbs in the shallows.",
      [NF('toll_paid'), NF('crumbs_in'), NHAS('breadcrumbs')], nudge="Minnows like crumbs. Mister Hob has bread."),
    H("I'll grate the stale loaf with the nutmeg grater. The minnows will want a net too: Mister Hob's sieve, round by the race.",
      [HAS('grater'), HAS('stale_loaf')], nudge="I've the loaf and the grater. Crumbs first, then a net."),
    H("I'll scatter the breadcrumbs in the shallows under the heron's post.", [HAS('breadcrumbs')], nudge="I've crumbs. The minnows are in the shallows."),
    H("I'll fill my bucket at the shallows, then catch a minnow in Mister Hob's flour sieve. He hangs it to dry by "
      "the mill's back door, round by the race.",
      [F('crumbs_in'), NF('toll_paid'), NHAS('minnow_bucket')], nudge="The minnows are up. I need a net, and somewhere to put one."),
    H("I'll hand Sir Gideon the minnow in my bucket.", [HAS('minnow_bucket')], nudge="Sir Gideon's toll is swimming in my bucket."),
    H("That feather would make anyone sneeze. Mister Hob, for instance.", [HAS('heron_feather'), NF('cap_taken')],
      nudge="A dreamer wears a nightcap. Mister Hob won't let go of his."),
    H("I'll put the nightcap on at the mirror in the mill.", [F('cap_taken'), NF('cap_on')], nudge="I've the nightcap. I should put it on."),
    # the song: the order is the Moon's (and the keypad's), the notes are the night's; heard, they're in the journal
    H("The frogs begin the Rising Song, the owl takes it up, the bees hum it home. I'll ask each of them for their "
      "bit: the frog on the lily pad, the owl in the apple tree, and the bees, once I've told them the news.",
      [*READY, NF('knows_song')], nudge="Toll paid, hiccups gone, nightcap on. Now I need the Rising Song. Who sings it "
                                        "every night at moonrise?"),
    H("Frogs: long, short, short. Owl: short, short, long. Bees: long, long, short. I'll talk to the Moon and sing "
      "it to her, all nine.", [*READY, F('knows_song')], nudge="I've heard all three bits. Time to sing."),
]
hints_mill = list(hints_pond)
hints_garden = list(hints_pond)
hints_race = list(hints_pond)

PARTICLES_POND = [
    {'kind': 'twinkle', 'region': {'x': 180, 'y': 0, 'width': 520, 'height': 200}, 'anchor': 'bright', 'threshold': 120,
     'count': 5, 'opacity': 0.5, 'when': [NF('moon_up')]},
    {'kind': 'twinkle', 'region': {'x': 180, 'y': 0, 'width': 600, 'height': 220}, 'count': 30, 'opacity': 0.9,
     'when': [F('moon_rising')]},
    {'kind': 'shooting_star', 'region': {'x': 220, 'y': 10, 'width': 440, 'height': 160}, 'first': 9, 'every': [10, 18],
     'angle': 160},
    # minnows flicking in the crumbs
    {'kind': 'drift', 'region': {'x': 442, 'y': 566, 'width': 82, 'height': 34}, 'count': 6, 'angle': 0, 'spread': 180,
     'speed': 30, 'sway': 6, 'period': [0.8, 1.6], 'size': 2, 'opacity': 0.8, 'color': [210, 225, 240],
     'when': [F('crumbs_in'), NF('toll_paid')]},
    # silver rings off the Moon in the water
    {'kind': 'drift', 'region': {'x': 200, 'y': 480, 'width': 210, 'height': 40}, 'count': 6, 'angle': 0, 'spread': 180,
     'speed': 10, 'sway': 2, 'period': [2.5, 4.0], 'size': 2, 'opacity': 0.5, 'color': [200, 214, 240],
     'when': [NF('moon_rising')]},
]
PARTICLES_MILL = [
    {'kind': 'sparks', 'region': {'x': 60, 'y': 470, 'width': 80, 'height': 40}, 'count': 3, 'every': [3, 7],
     'angle': -90, 'spread': 30, 'speed': 60, 'gravity': 40, 'period': [0.8, 1.4], 'size': 2,
     'color': [255, 170, 80], 'opacity': 0.8},
    {'kind': 'drift', 'region': {'x': 330, 'y': 120, 'width': 300, 'height': 300}, 'count': 8, 'angle': 90, 'speed': 4,
     'sway': 6, 'period': [8, 14], 'size': 1, 'opacity': 0.25, 'color': [255, 240, 220]},
]
PARTICLES_GARDEN = [
    # the painted stars twinkle, and the Moon's glow over the hedge breathes silver motes up into the dark
    {'kind': 'twinkle', 'region': {'x': 380, 'y': 0, 'width': 420, 'height': 120}, 'anchor': 'bright', 'threshold': 110,
     'count': 5, 'opacity': 0.5},
    {'kind': 'drift', 'region': {'x': 800, 'y': 200, 'width': 160, 'height': 260}, 'count': 7, 'angle': -90,
     'spread': 30, 'speed': 6, 'sway': 5, 'period': [6, 11], 'size': 2, 'opacity': 0.45, 'color': [220, 230, 255],
     'when': [NF('moon_up')]},
    # moths over the lavender
    {'kind': 'drift', 'region': {'x': 40, 'y': 440, 'width': 200, 'height': 150}, 'count': 3, 'angle': 0,
     'spread': 180, 'speed': 9, 'sway': 10, 'period': [4, 8], 'size': 2, 'opacity': 0.55, 'color': [230, 220, 200]},
]
PARTICLES_RACE = [
    {'kind': 'twinkle', 'region': {'x': 340, 'y': 0, 'width': 300, 'height': 160}, 'anchor': 'bright', 'threshold': 110,
     'count': 4, 'opacity': 0.5},
    # the glow-worms in the long grass across the race: little green lamps, brightening and dimming
    {'kind': 'twinkle', 'region': {'x': 620, 'y': 280, 'width': 330, 'height': 64}, 'count': 12, 'opacity': 0.9,
     'size': 2, 'period': [3, 7], 'color': [170, 255, 120]},
    # foam running down the race toward the mill, and spray off the weir
    {'kind': 'drift', 'region': [[350, 490], [700, 470], [700, 540], [350, 585]], 'count': 10, 'angle': 172,
     'spread': 4, 'speed': 55, 'sway': 1, 'period': [3, 5], 'size': 2, 'opacity': 0.6, 'color': [210, 225, 245]},
    {'kind': 'drift', 'region': {'x': 800, 'y': 360, 'width': 120, 'height': 70}, 'count': 5, 'angle': -60,
     'spread': 40, 'speed': 14, 'sway': 3, 'period': [1, 2], 'size': 2, 'opacity': 0.5, 'color': [230, 240, 255]},
]
POND_LIGHTS = [light(0.29, 0.68, 0.22, [200, 214, 255], 0.5, 0.15, 0.22, 0)]
MOONLIT = [light(0.34, 0.25, 0.45, [210, 220, 255], 0.3, 0.1, 0.3, 0), light(0.34, 0.75, 0.30, [200, 214, 255], 0.4, 0.1, 0.2, 0.5)]
GARDEN_LIGHTS = [light(0.94, 0.40, 0.30, [205, 218, 255], 0.35, 0.12, 0.25, 0)]
RACE_LIGHTS = [light(0.88, 0.58, 0.14, [210, 225, 255], 0.6, 0.15, 0.15, 0)]
MILL_LIGHTS = [light(0.10, 0.70, 0.30, [255, 140, 60], 1.0, 0.25, 0.25, 0),
               light(0.27, 0.22, 0.10, [120, 140, 220], 0.3, 0.1, 0.12, 1.0)]

adventure = {
    'schema_version': '1.0',
    'metadata': {
        "id": "moon-in-the-millpond",
        "status": "under_construction",
        "status_note": "Still being built: some of it is rough, and most of it isn't voiced yet.",
        "title": "The Moon Fell in the Millpond",
        "description": ("Midnight at the watermill. Tamsin, the miller's apprentice, goes out for kettle water and "
                        "finds the Moon sitting in the millpond with the hiccups. A pompous heron claims her as "
                        "salvage, the miller sleeps holding his nightcap on, and only a dreamer may sing the Moon "
                        "back into the sky."),
        "tagline": "The Moon has fallen into the millpond with the hiccups, and a heron says she's his.",
        "difficulty": "medium",
        "estimated_minutes": 25,
        "difficulty_rating": 5,
        "play_time": "20-30 min",   # a first play; the direct route replayed is 9.5 min (Dec 20 2026)
        "tags": ["theme: fairy tale", "style: pixel art", "feature: clued song", "feature: wearable items",
                 "feature: items that change", "feature: four rooms", "feature: fair deaths", "wry"],
        "version": "1.0",
        "lint": {"hud_words": True, "locale": "en-GB", "pickups": True,
                 "voice_pending": {"hero": "only the payoffs are voiced (the opening and the win); the rest are subtitles by choice, to keep the voices under 500 credits",
                                   "Moon": "one payoff line is voiced (the honey); the rest are subtitles",
                                   "Sir Gideon": "one payoff line is voiced (the receipt); the rest are subtitles",
                                   "Mister Hob": "he mumbles in his sleep, in subtitles", "Frog": "croaks, in subtitles",
                                   "catch-alls": "the catch-alls are subtitles"},
                 "pose_fit": {"pose_crouch_left": "she crouches at the water's edge: shorter, cropped to her figure",
                              "pose_crouch_cap_left": "she crouches at the water's edge: shorter, cropped to her figure",
                              "hearth_crouch": "she crouches at the embers: shorter, cropped to her figure",
                              "hearth_crouch_cap": "she crouches at the embers: shorter, cropped to her figure",
                              "take_ladle": "she crouches to the ladle in the grass: shorter, cropped to her figure",
                              "take_ladle_cap": "she crouches to the ladle in the grass: shorter, cropped to her figure"},
                 "clues": {"rising_song": "knows_song=true"},
                 "widget_verb": {"moon": "the Moon says 'sing it the way the night does' first; the song opens after her line"}},
        "generated_by": "scripts/build_adventure.py",
        "audience": "all",
        "made_by": "an AI agent, plus some human love",
        "made_note": ("An AI agent made the story, the puzzles, the words and the code. It drew every picture by "
                      "writing prompts for Google Gemini (41 calls in all, about $2.35, with the redraw on a finer grid, "
                      "Tamsin's two new looks and two more screens), cast and recorded five payoff lines through "
                      "ElevenLabs (292 credits, the casting included) and made the music and sounds in code. Its first "
                      "two-room version took 50 minutes, timed: a foundation, proved winnable. Then a person played it "
                      "and steered it: Tamsin redressed until she belonged in her mill, real danger for grown-up "
                      "players, sleep-talk that no longer gave the puzzles away, and a bee garden and a mill race "
                      "added for more to look at, and the song turned from a timing test into one the night teaches."),
        "made_prompt": ("A new two-screen, item-heavy, mystical fantasy adventure with a classic point-and-click spirit and a "
                        "novel premise, using engine features no other game has shown yet, in 1990 pixel art."),
        "rooms": 4,
        "credits": ("An AI agent laid the foundation: the story, the puzzles, the code and the prompts for every "
                    "picture. People then spent many rounds playing it, judging the art and the staging, sending back "
                    "what felt off (Tamsin redressed until she belonged in her mill, real danger for grown-up players, "
                    "sleep-talk that no longer gave the puzzles away, a bee garden and a mill race to explore). "
                    "Pictures by Google Gemini through the agent. The voices of Tamsin, the Moon and Sir Gideon "
                    "by ElevenLabs (five payoff lines; the other lines are subtitles), "
                    "and David, the platform narrator, reading the opening, the death cards and the win's last word; "
                    "music and sound made by code (tools/chiptune.py, tools/sfx.py)."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
    },
    'setting': {
        "initial_view": "pond",
        "ambient_text": "A village millpond at midnight, with the Moon sitting in it.",
        "pixel_art": {"width": 480, "height": 270},
        "subtitle_style": "box",
        "speakers": {
            "Moon": {"portrait": {"image": "portraits/moon.png", "name": "The Moon"},
                     "variants": [{"when": [F('hiccups_cured')],
                                   "portrait": {"image": "portraits/moon_smile.png", "name": "The Moon"}}]},
            "Sir Gideon": {"portrait": {"image": "portraits/heron.png", "name": "Sir Gideon"}},
            "Mister Hob": {"portrait": {"image": "portraits/miller.png", "name": "Mister Hob"},
                           "variants": [{"when": [F('cap_taken')],
                                         "portrait": {"image": "portraits/miller_bare.png", "name": "Mister Hob"}}]},
            "Frog": {"portrait": {"image": "portraits/frog.png", "name": "Frog"}},
        },
        "fallbacks": {
            "look": ["Nothing there but night.", "I've looked at that every day of my life. It's never been this dark."],
            "hand": ["That can stay where it is.", "Not tonight. I've a Moon to see to."],
            "talk": ["It doesn't answer. Things only talk tonight if they want to."],
            "move": ["That stays where it is."],
            "use_item": ["The {item} won't help there.", "That's no place for the {item}."],
            "combine": ["Those two have nothing to do with each other."],
            "empty": {"look": ["Night, and more night."], "hand": ["Nothing there but air."]},
            "self": {"look": ["Tamsin Reed, the miller's apprentice. Ten years old, flour to the elbows, and up far past "
                              "my bedtime."]},
        },
        'max_score': 22,
        'max_bonus': 7,
        'bonus_format': "Small wonders found: {bonus} of {max_bonus}",
        'bonus_none': "Small wonders: none found. There are {max_bonus} at the mill.",
        'verb_nudge': True,
        'exit_hints': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0, 'fade_seconds': 0.8},   # straight out of the intro's fade, no black blink
        'intro_scenes': intro_scenes(),
        'intro_title': False,
        'item_tip': 'Whatever I carry goes in my pockets: click an item, then the thing to use it on.',  # no side: the tray moves
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'music': 'audio/music_pond.mp3', 'music_volume': 0.25} if have('audio/music_pond.mp3') else {}),
        'music_variants': [{'when': [F('moon_rising')], 'music': 'audio/music_rise.mp3' if have('audio/music_rise.mp3') else None}],
    },
    'views': [
        {'id': 'pond', 'name': 'The Millpond', 'background_key': 'pond', 'background_file': 'backgrounds/pond.webp',
         'objects': [o['id'] for o in pond_objects],
         'character': {'x': 760, 'y': 676, 'facing': 'left', 'sprite_set': 'idle'},
         'walk_area': POND_FLOOR,
         **({'ambient_audio': 'audio/ambient_pond.mp3'} if have('audio/ambient_pond.mp3') else {}),
         'ambient_lighting': {'flicker': False, 'lights': POND_LIGHTS},
         'sprite_filter': 'brightness(0.72) saturate(0.8) hue-rotate(-10deg)',
         'lighting_variants': [{'when': [F('moon_rising')], 'lighting': {'flicker': False, 'lights': MOONLIT}}],
         'particles': PARTICLES_POND,
         'hints': hints_pond},
        {'id': 'mill', 'name': 'Inside the Mill', 'background_key': 'mill', 'background_file': 'backgrounds/mill.webp',
         'objects': [o['id'] for o in mill_objects],
         'character': {'x': 840, 'y': 668, 'facing': 'left', 'sprite_set': 'idle'},
         'walk_area': {**MILL_FLOOR, **({'footsteps': {'sounds': BOARDS, 'volume': 0.35}} if all(have(s) for s in BOARDS) else {})},
         **({'ambient_audio': 'audio/ambient_mill.mp3'} if have('audio/ambient_mill.mp3') else {}),
         'ambient_lighting': {'flicker': False, 'lights': MILL_LIGHTS},
         'sprite_filter': 'brightness(0.72) saturate(0.9)',   # her cream linen in the hearth's dim (0.82 before her Dec 22 redraw)
         'particles': PARTICLES_MILL,
         'hints': hints_mill},
        {'id': 'garden', 'name': "Mister Hob's Bee Garden", 'background_key': 'garden',
         'background_file': 'backgrounds/garden.webp',
         'objects': [o['id'] for o in garden_objects],
         'character': {'x': GARDEN_IN[0], 'y': GARDEN_IN[1], 'facing': 'left', 'sprite_set': 'idle'},
         'walk_area': GARDEN_FLOOR,
         **({'ambient_audio': 'audio/ambient_garden.mp3'} if have('audio/ambient_garden.mp3') else {}),
         'ambient_lighting': {'flicker': False, 'lights': GARDEN_LIGHTS},
         'sprite_filter': 'brightness(0.72) saturate(0.8) hue-rotate(-10deg)',
         'particles': PARTICLES_GARDEN,
         'hints': hints_garden},
        {'id': 'race', 'name': 'The Mill Race', 'background_key': 'race', 'background_file': 'backgrounds/race.webp',
         'objects': [o['id'] for o in race_objects],
         'character': {'x': RACE_IN[0], 'y': RACE_IN[1], 'facing': 'right', 'sprite_set': 'idle'},
         'walk_area': RACE_FLOOR,
         **({'ambient_audio': 'audio/ambient_race.mp3'} if have('audio/ambient_race.mp3') else {}),
         'ambient_lighting': {'flicker': False, 'lights': RACE_LIGHTS},
         'sprite_filter': 'brightness(0.7) saturate(0.8) hue-rotate(-10deg)',
         'particles': PARTICLES_RACE,
         'hints': hints_race},
    ],
    'items': items,
    'combinations': COMBOS,
    'objects': pond_objects + mill_objects + garden_objects + race_objects,
    'puzzle_widgets': [SONG],
    'character': character,
    'phases': [{'id': 'start', 'name': 'Midnight', 'on_enter': [ADD('bucket'), opening]}],
}


if __name__ == '__main__':
    check_score(adventure)
    check_views(adventure)
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice'), ('reason', 'voice')))
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(adventure['views'])} views, {len(adventure['objects'])} objects, "
          f"{len(items)} items; walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps")
