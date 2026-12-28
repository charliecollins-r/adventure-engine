#!/usr/bin/env python3
"""The Wreck of the Marguerite: the generator. adventure.json is written from this file and nothing else (edit here,
never the JSON; `make.py check --strict` fails on drift).

    python3 adventures/wreck-of-the-marguerite/scripts/build_adventure.py [out.json]

1922, off the island of Saint Ilse. Ida Varga, a salvage diver's apprentice in a brass helmet and weighted boots,
dives the liner Marguerite, sunk on the Lantern Reef in 1901, for the woman whose father was blamed for it. Nineteen
screens: the launch, the reef, the outside decks and the ship within. She walks the bottom in her boots and floats
with them off ("floating reaches, standing pushes"); finds what the chief engineer recorded the night she sank; and
stops a rival crew blasting the hull at dusk by tapping S-T-O-P in Morse. design.md has the plan.

Reads: sprites/*.json (build_sprites.py, build_overlays.py), backgrounds/floor_masks/*.png (build_floors.py),
audio/ (make_audio.py), audio/voice/voices.json (recorded takes, by exact text, once there are any).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
def _engine_root():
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
from advkit.adventure import NAV_COLOR
from advkit import voice as voicekit, floors, walk
import morse
from build_floors import FLOAT_AT, FLOAT_CAP, SOLID

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}


def have(rel):
    return os.path.exists(os.path.join(SCN, rel))


def SFX(name):
    rel = f'audio/{name}.mp3'
    return [SOUND(rel)] if have(rel) else []


def S(name, **kw):
    return sheet(f'sprites/{name}.png', root=SCN, **kw)


def MOUTH(name, w, h, shapes, anchor):
    """A talking mouth drawn by code (build_sprites.py, advkit.sprites.drawn_mouth_overlay): the `talk_overlay` an
    object sprite with a `speaker` moves on that speaker's voiced lines."""
    return {'file': f'sprites/{name}_mouth.png', 'frame_width': w, 'frame_height': h, 'shapes': shapes,
            'columns': 1, 'anchor': anchor}


def POSE_TALK(sheet):
    """Her mouth (or, with no face showing underwater, her bubbles) on a pose sheet (build_talk.py POSE_MOUTHS and
    POSE_VOICES; polish round 1): the `talk_overlay` for a pose object or sprite set, nothing if the sheet has none."""
    got = TALK(f'{sheet}_mouth') or TALK(f'{sheet}_voice')
    if got:
        got['talk_overlay'].pop('directions', None)
    return got


def TALK(name):
    """One of Ida's talk cues (build_talk.py): the overlay's sidecar is its whole `talk_overlay` block. Nothing until
    the overlay is built."""
    p = os.path.join(SCN, 'sprites', f'{name}.json')
    return {'talk_overlay': json.load(open(p))} if os.path.exists(p) else {}


TEO_M = MOUTH('teo', 3, 2, 3, [[10, 20], [10, 22]])
ODILE_M = MOUTH('odile', 3, 2, 3, [[14, 18]])

# Every character interaction shows a reaction of the character's own (owner, Dec 21 2026: "what the words say, the
# screen shows"): frames drawn on each sheet after its idle ones (build_reactions.py, build_tenants.py), played once by
# play_animation `frames` and back to the idle loop. Presentation only: nothing is shown or hidden, so no state.
def _reactions(name):
    p = os.path.join(SCN, 'sprites', name)
    return json.load(open(p)) if os.path.exists(p) else {}


REACT = {**_reactions('reactions.json'), **_reactions('tenant_reactions.json')}
REACT_FPS = 4


def REACTS(obj_id, sheet, reaction, fps=REACT_FPS):
    """play_animation of `obj_id`'s reaction `reaction` from its sheet `sheet`, or nothing before the art is built."""
    frames = REACT.get(sheet, {}).get(reaction)
    return [PLAY_ANIM(obj_id, frames=frames, fps=fps)] if frames else []


def MOUTH_FRAMES(sheet, mouth):
    """`mouth` (a MOUTH block) with one anchor per frame of a reaction sheet (a nodded or turned head moves it)."""
    anchors = REACT.get(sheet, {}).get('mouth')
    return {**mouth, 'anchor': anchors} if anchors else mouth


def TEO_DOES(r):
    return REACTS('teo', 'teo_react', r)


def ODILE_DOES(r):
    """Odile's reaction on whichever picture of her shows (on her own, or with Pomme in her lap)."""
    return [IF([NF('pomme_home')], REACTS('odile_plain', 'odile_react', r), REACTS('odile_doll', 'odile_doll_react', r))]


def PATCH(id, name, sprite_name, visible=False, **kw):
    """A changed piece of a room (build_overlays.py cut it from an edit, read on the room's grid), standing on
    the anchor its sidecar gives, so it lands exactly over the painting."""
    block, at = S(sprite_name, pass_through=True, filter='none', at=True,
                  edge_ok=['top', 'bottom', 'left', 'right'])   # cut from the painting: its edges are the room's
    return prop(id, name, at['x'], at['y'], block, visible=visible, **kw)


def ANCHOR(sprite_name):
    return tuple(S(sprite_name, at=True)[1].values())


def SAY(text, lock=False, **kw):
    d = M(text, **kw)
    if lock:
        d['lock_input'] = True
    return d


def TEO(text, **kw):
    """Teo on the speaking line, a telephone wire bound into her air hose."""
    return SAY(text, speaker='teo', style='radio', **kw)


def TEO_HERE(text, **kw):
    """Teo on the launch, face to face."""
    return SAY(text, speaker='teo', **kw)


def ODILE(text, **kw):
    return SAY(text, speaker='odile', **kw)


# Round 12 (the critic): the first keepsake she picks up pins a note in the journal, so the count on the win card has
# a thread through the game: these are for Odile, and there are more. Round 13 (the player): every keepsake pins
# how many are left (`keepsakes`, a counter only these lines read: one pickup each, so it is the number of keepsakes
# found and adds no state the items don't already hold)
KEEP_LINES = ["One keepsake for Odile. Four more down here.",
              "Two keepsakes for Odile. Three to go.",
              "Three for Odile. Two more somewhere in her.",
              "Four for Odile. One left down here.",
              "All five keepsakes for Odile."]
# (the count is said after the pickup's own line: a timed line waits its turn). It is read from the keepsakes in her
# bag, never a counter flag: the soft-lock search refuses a counter a condition reads, and none is ever given away
KEEP_ITEMS = ['pocket_watch', 'locket', 'log_page', 'cap_badge', 'brass_button']


def _held_exactly(n):
    from itertools import combinations
    return [ANY(*[ALL(*[HAS(k) if k in combo else NHAS(k) for k in KEEP_ITEMS])
                  for combo in combinations(KEEP_ITEMS, n)])]


KEEP_NOTE = [DELAY(0.2, [IF(_held_exactly(n), [SAY(line, journal=True)]) for n, line in enumerate(KEEP_LINES, 1)])]


def SULLY(text, **kw):
    return SAY(text, speaker='sully', **kw)


def MSET(meter, value):
    return {'type': 'meter_set', 'meter': meter, 'value': value}


def MADD(meter, n):
    return {'type': 'meter_add', 'meter': meter, 'amount': n}


def EQUIP(item_id):
    return {'type': 'equip_item', 'item': item_id}


def UNEQUIP(item_id):
    return {'type': 'unequip_item', 'item': item_id}


def NOISE(n):
    return {'type': 'add_noise', 'amount': n}


def PHASE_TO(phase_id):
    return {'type': 'advance_phase', 'phase': phase_id}


def AIR_BELOW(n):
    return {'type': 'meter_below', 'meter': 'air', 'threshold': n}


def CP_IS(cp):
    return {'type': 'checkpoint_is', 'value': cp}


def COUNT(n):
    return {'type': 'item_count', 'count': n}


def SOLVED(widget):
    return {'type': 'widget_solved', 'widget': widget}


DEATH_SOUND = {'sound': 'audio/death.mp3'} if have('audio/death.mp3') else {}


def DEATH(title, reason, image=None):
    """A death, King's Quest style: dry, in her own words, and ending on what to do instead (`image`: the card's
    own picture, when it has one)."""
    return DIE(title, reason, **DEATH_SOUND, **({'image': image} if image and have(image) else {}))


def GO_DOWN(card, seconds=1.4):
    """She goes down where she stands, to her knees and face down on the bottom (afloat: she sinks to it), and
    stays down under the card."""
    def pose(sset):
        return {'type': 'play_pose', 'steps': [{'sprite_set': sset, 'seconds': seconds}], 'then': [card]}
    return IF([BOOTED], [pose('collapse')], [pose('sink')])


DIE_SETS = ('cut', 'net', 'blast', 'recoil', 'shield', 'yank', 'sting', 'gasp')


def DIE_POSE(name, card, booted_only=True, lead=()):
    """Her own death: the reaction drawn for it (ida_die_<name>, from her idle frame into the moment, 2 frames a
    second, held on the last), then the card; `lead`: effects as it starts (the hazard acting). Afloat, where the
    frames (boots on the bottom) would hang in the water, she sinks instead unless `booted_only` is False."""
    meta = json.load(open(os.path.join(SCN, f'sprites/ida_die_{name}.json')))
    pose = {'type': 'play_pose', 'steps': [{'sprite_set': f'die_{name}',
                                            'seconds': round(meta['columns'] / meta['frame_rate'] + 0.6, 2)}],
            'then': [card]}
    if not booted_only:
        # afloat she is prone (owner, Dec 20 2026: no floating upright): the set's prone twin, from the glide
        fl = f'sprites/ida_die_{name}_float.json'
        if not os.path.exists(os.path.join(SCN, fl)):
            return [*lead, pose]
        fmeta = json.load(open(os.path.join(SCN, fl)))
        fpose = {**pose, 'steps': [{'sprite_set': f'die_{name}_float',
                                    'seconds': round(fmeta['columns'] / fmeta['frame_rate'] + 0.6, 2)}]}
        return [*lead, IF([BOOTED], [pose], [fpose])]
    return [*lead, IF([BOOTED], [pose], [GO_DOWN(card)])]


def HAZARD(flag, warn, title, reason, staging=None, burst=None, image=None):
    """The first careless try warns (and sets `flag`); the second kills. Every hazard is seen or said first. The death
    is seen in the room before its card: `staging` (effects ending in the card, `CARD` standing for it), else the
    room shakes and dims and the card follows."""
    card = DEATH(title, reason, image)
    if staging:
        died = staging(card)
    else:
        # `burst`: a flag the room's particles read (BURST below): a rush of bubbles or silt where it happens
        died = [*([SF(burst)] if burst else []), CUE('shake'), *SFX('clang'), GO_DOWN(card)]
    return [IF([NF(flag)], [SF(flag), *warn], died)]


# ── the hero: two ways to move ──────────────────────────────────────────────────────────────────────────────────
IDA = json.load(open(os.path.join(SCN, 'sprites', 'ida.json'), encoding='utf-8'))
STRIDE = IDA['stride_px'] * 2.0
PACE = walk.numbers(STRIDE, columns=4, seconds_across=7.8)          # a hard-hat diver's walk: slow, deliberate
# (owner, Dec 19 2026: 20% quicker on the seafloor, from 9.5 s across; floating keeps its old pace, FLOAT_SPEED)
FLOAT_SPEED = round(7.8 / 9.5, 3)
# her steps by surface (Dec 22 2026, the panel: one boot set everywhere, too quiet): iron her own, on the plating and
# every room inside; sand on the bottom outside her; the first boot takes on the launch's deck. Each set is mastered
# at -24 (make_recorded_sfx.py more_steps()) and played at 0.5, the top of the loudness table's footstep volumes, so
# heard at -30, 2 dB up; the panel's "-24 heard" is the file target, and the table keeps steps heard at -42 to -27
# (the owner halved The Harvest's)
def STEP_SET(kind):
    files = [f'audio/steps/{kind}_{i}.mp3' for i in range(1, 5)]
    return files if all(have(f) for f in files) else None


STEPS = STEP_SET('iron') or [f'audio/steps/boot_{i}.mp3' for i in range(1, 5)]
STEP_VOLUME = 0.5 if STEP_SET('iron') else 0.4
CHEST = IDA['chest']


def hero_set(name, **kw):
    s = S(name, **kw)
    key = name.replace('ida_', '')
    if key in CHEST:
        s['anchors'] = {**s.get('anchors', {}), 'chest': CHEST[key], 'head': IDA['head'][key]}   # beside the hose
    return s


# polish round 5: where her hose runs afloat before it clips onto the back of her helmet (960x720 units from the clip,
# x toward her boots, y down): just over her shoulders, along over her back to past her boots, then sagging off
# polish round 6 (the -6 lifted it into a handle over her back, and a far point past her boots made it double back in
# big U's wherever the hose's next point lay ahead): never above the clip, and the engine keeps only the points short
# of the line's next fixed point (tetherPath.ts trailPoints `toward`), one short point when that is ahead of her
# polish round 9 (at rest in the music salon the line ran from her back over her stocking foot, out past its sole):
# the far point under her hip, inside her silhouette, so the line goes behind her back and drops from under her
# thigh, never across her legs
# polish round 10 (cabin 14, the teacup, the wireless room, the music salon: from a far point at her hip's lower edge
# the line ran on along the underside of her legs and showed again at her stocking toe, as if tied to her foot): the
# far point a few game pixels below her body at the hip (frame (44, 58) on the float sheet, her body's foot there is
# about 50), and on down about 20 game pixels under her belly, so the line hangs from under her and her legs lie
# clear of it, whichever side it then runs to
PRONE_TRAIL = [[32, 4], [50, 106]]
character = {
    'name': 'Ida',
    'sprite_sets': {
        # her talk cues (build_talk.py, drawn by code; the owner, Dec 20 2026: "Ida's mouth doesn't move when she
        # talks"): toward us her face is in the open faceplate and its mouth opens with her voice; side-on or from
        # behind on her feet `talk_facing: "camera"` turns her to us for her own lines; afloat, prone with the grille
        # port toward us, her voice breaks as exhaust bubbles from the back of the helmet
        'idle': {**hero_set('ida_idle'), **TALK('ida_idle_mouth')},
        'walk': {**hero_set('ida_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE), **TALK('ida_walk_mouth')},
        # one bob period for floating and swimming (three strokes), so starting or stopping a swim never jumps her:
        # both bobs run on the document's clock, in step, and only their height differs. Afloat she is always the
        # prone swim, side-on (owner, Dec 20 2026): one row each, and the sidecars carry the click box and the
        # shadow build_sprites.py measured on the body (`hitbox`, `shadow`), so a click just under her body reaches
        # what is there instead of her, and her shadow lies under her, not a body length below
        # polish round 4: afloat the hose was drawn in front of her (`tether_front`): drawn behind her, a hose rising
        # from the floor vanished behind her body and seemed to clip on at her belt. Polish round 5: in front it
        # dropped ruler-straight from the crown of her helmet across her torso and arm. Now it is drawn behind her
        # and leaves the back of the helmet over her shoulders and her back, off past her boots, and only then
        # sags to the boards (`tether_trail`, PRONE_TRAIL)
        'float': {**hero_set('ida_float'), 'walk': 'swim', 'bob': {'amount': 3, 'period': 2.4}, **TALK('ida_float_voice'),
                  'tether_trail': PRONE_TRAIL},
        'swim': {**hero_set('ida_swim'), 'bob': {'amount': 2, 'period': 2.4}, **TALK('ida_swim_voice'),
                 'tether_trail': PRONE_TRAIL},
        # first-room panel round 7 (the director and the polish lead: a ground shadow hung under her boots in open
        # water while she came down the shot line): on a rope or a ladder, and astride the rail, she is off the floor,
        # so these sets cast no shadow (sprite set `shadow: false`)
        'rope': {**S('ida_rope', directions=['right']), 'bob': {'amount': 2, 'period': 0.9}, 'shadow': False},
        # her leg over the launch's rail at the top of the ladder (build_climb.py), held a beat before the dip
        'over_rail': {**S('ida_over_rail', directions=['right']), 'shadow': False},   # feet-anchored: a path point is her boots; the bob is each hand-over-hand pull
        # the deaths: she goes down where she stands (play_pose sprite_set, held on the last frame under the card)
        # (a row per facing, each starting on the frame she shows there; the sidecars give the directions)
        'collapse': S('ida_collapse'),
        'sink': S('ida_sink'),
        # boots off and on: she rises off the floor (and settles back) with the hose riding her helmet
        'lift': S('ida_lift'),
        # both hands up at the back of the helmet: the clamp on the hose coupling, played on her where she stands
        'reach': {**S('ida_reach', directions=['down']), **POSE_TALK('ida_reach')},   # one row: every facing draws it (left mirrored)
        # the hammer on the hull, side-on (round 9, ida_strike.png): raised behind her helmet, half-way, the blow;
        # the climax's answer struck in Morse on the plating where she stands, facing it
        **{f'strike_{n}': {**S(f'ida_strike_{n}'), **POSE_TALK(f'ida_strike_{n}')} for n in ('up', 'mid', 'hit')},
        # polish round 2: the same blow seen from behind (ida_strike_back.png), her face to the stern's plating, the
        # hammer up against it over her helmet: the stern's taps and the MARCHAND answer (the floor stops a sponge bed
        # short of the hull, so a side-on blow there swung at the water)
        **{f'strike_back_{n}': {**S(f'ida_strike_back_{n}'), **POSE_TALK(f'ida_strike_back_{n}')}
           for n in ('up', 'mid', 'hit')},
        # polish round 4: one glove raised toward Sully (the half-way strike with the hammer taken out of her hand,
        # build_sprites.py glove_up); her mouth from the strike's own overlay (the same frame)
        'glove_up': {**S('ida_glove_up'), **POSE_TALK('ida_strike_mid')},
        'reach_float': {**S('ida_reach_float'), 'tether_trail': PRONE_TRAIL},   # afloat: the same reach, lying prone in the water
        # taking a thing in her hand (Dec 22 2026, ida_grab.png): the near arm straight out at shoulder height
        # standing (the bench, the spanner on the store's door), forward and up past her helmet afloat (Pomme)
        # polish round 1 (afloat in Cabin 14 the reach dropped a standing shadow on the boards under her): the prone
        # reach casts the float's own shadow (its cell is the float's, padded above, so the body sits the same)
        'grab_high': S('ida_grab_high'),
        'grab_float': {**S('ida_grab_float'), **POSE_TALK('ida_grab_float'), 'tether_trail': PRONE_TRAIL, **({'shadow': hero_set('ida_float')['shadow']}
                                                  if 'shadow' in hero_set('ida_float') else {'shadow': False})},
        # polish round 8: the glide with the forearm reaching down (build_dip.py), for a touch below her (the seahorse)
        'dip_float': {**S('ida_dip_float'), **POSE_TALK('ida_dip_float'), 'tether_trail': PRONE_TRAIL},
        # polish round 2: the reach with the knife in her glove, sawing (two strokes at 4 fps)
        'saw_float': {**S('ida_saw_float'), **POSE_TALK('ida_saw_float'), 'tether_trail': PRONE_TRAIL, **({'shadow': hero_set('ida_float')['shadow']}
                                              if 'shadow' in hero_set('ida_float') else {'shadow': False})},
        'settle': S('ida_settle'),
        # a one-off reaction before each death card (ida_deaths.png, Dec 19 2026): from her idle frame into the
        # moment, held on its last frame under the card; and two figures carried off (up like a cork, hauled up)
        **{f'die_{n}': S(f'ida_die_{n}') for n in DIE_SETS},
        # polish round 2: Sully's knock turns her round once (CHARGE_GRAB's warning); polish round 12 (the turn, five
        # frames at 8 fps, went by in 0.6 s and read as no turn at all): at 5 fps, a full second on the turn
        'spin': {**S('ida_spin'), 'frame_rate': 5},
        'knocked': S('ida_knocked'),   # polish round 8: carried back a stride on the recoil before the spin
        **{f'die_{n}_float': S(f'ida_die_{n}_float') for n in ('net', 'yank')},   # the two deaths that can come afloat
        'cork': S('ida_cork'), 'hauled': S('ida_hauled'),
    },
    'frame_width': IDA['frame_width'], 'frame_height': IDA['frame_height'], 'scale': 2.0,
    'shadow': {'width': 54, 'height': 9, 'color': 'rgba(10,30,50,0.55)', 'opacity': 0.55, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    'talk_facing': 'camera',
    'lip_sync': 'always',   # she talks down the speaking line to Teo all dive long: every voiced line of hers moves it
    'walk_in': 100,     # she walks a few steps in from the door or edge she came through (ladders and shafts opt out)
    **({'footsteps': {'sounds': STEPS, 'volume': STEP_VOLUME}} if all(have(s) for s in STEPS) else {}),
}

INSIDE = ['staircase', 'ballroom', 'cabin14', 'dining', 'galley', 'music', 'purser', 'wireless', 'bridge', 'hold',
          'engine', 'boiler', 'stokehold']
OUTSIDE = ['descent', 'bow', 'promenade', 'funnel', 'stern']
DEEP = ['hold', 'engine', 'boiler', 'stokehold']
# where the boots may come off: under the ship's iron, but not the boiler room, whose one way up is its ladder
# (Dec 19 2026: floating anywhere there made the climb into the air unreadable), nor the stokehold past it
BOOTS_ONLY = ['boiler', 'stokehold']
FLOAT_ROOMS = [r for r in INSIDE if r not in BOOTS_ONLY] + ['promenade']
AFLOAT, BOOTED = F('afloat'), NF('afloat')
IN_ANY = lambda rooms: ANY(*[INV(r) for r in rooms])
# the recorded score's three areas (Dec 20 2026, the owner's picks: the piano for the piano room and the wreck's rooms,
# "that French one ... for the surface boat scene", and a deeper piece for the deeper rooms): the folk band topside,
# the ghost waltz on the passenger decks inside the liner (the stair hall and the music salon up to the bridge), and
# the deep-water piece below them in her working spaces (DEEP: the hold, engine room, boiler room and stokehold) and
# in open water (the descent and the outer decks), where it is the setting's own music
MUSIC_FILE = {'surface': 'audio/music/salvage_folk.mp3', 'wreck': 'audio/music/ghost_waltz.mp3',
              'deep': 'audio/music/deep_water.mp3'}
# the dusk cue: recorded since Dec 22 2026 (make_audio.py cuts audio/music/dusk.mp3 from its take), the chiptune only
# while that take is missing
DUSK_MUSIC = next((f for f in ('audio/music/dusk.mp3', 'audio/music_dusk.mp3') if have(f)), None)
MUSIC_AREAS = {'surface': ['launch', 'sunset'], 'wreck': [r for r in INSIDE if r not in DEEP]}

# the lift and the settle play side-on the way she faces (the lift: up off the floor, tipping forward into the
# glide; the settle: the same backwards), at their sheets' own pace, then she is herself (afloat or booted) again
def LIFT(set_name, then=None):
    meta = json.load(open(os.path.join(SCN, f'sprites/ida_{set_name}.json')))
    d = {'type': 'play_pose',
         'steps': [{'sprite_set': set_name, 'seconds': round((meta['columns'] + 1) / meta['frame_rate'], 2)}]}   # + a beat on the last
    return {**d, 'then': then} if then else d


# Boots off and on happen where she stands, anywhere on the floor (owner, Dec 19 2026): she rises in place, and
# settles straight down onto the standing floor below her (traverse `to_floor`), never walked across the room. Each
# switch first puts the new floor in force, so the drift is to that floor; already on it, there is no drift.
TO_FLOOR = {'type': 'traverse', 'to_floor': True, 'sprite_set': 'float'}     # prone, the way she faces
# rising: in a room with a rest height (build_floors.FLOAT_CAP) she drifts up to it, then the whole column is hers
RISE = [SF('rising'), {**TO_FLOOR, 'then': [SF('rising', 'false')]}]
# Polish round 2 (she floated up and her boots went nowhere; clipping on, they came from nowhere): the pair is left
# standing on the floor where she unclips them (show_object `at_hero`, a step behind her feet), one prop per room she
# can float in, shown while she floats; every other room's pair is first put off the picture, so swimming on into
# another room shows none there. Positions are presentation (the proof never reads them), and the props are always
# shown, their `visible_when` the afloat flag the game already keeps: nothing a player can do changes.
BOOTS_AWAY = (-200, 900)
BOOTS_DOWN = ([MOVE_OBJ(f'boots_{r}', [BOOTS_AWAY], seconds=0) for r in FLOAT_ROOMS]
              + [IF([INV(r)], [{'type': 'show_object', 'object': f'boots_{r}', 'at_hero': True, 'hero_offset': [-4, -2]}])
                 for r in FLOAT_ROOMS])
BOOTS_OFF = [SF('afloat'), SET_CHAR(sprite_set='float'), *SFX('boots_off'), *BOOTS_DOWN, LIFT('lift', then=RISE),
             IF([NF('floated_once')], [SF('floated_once'),
                SAY("I unclip the boots. Forty pounds of lead let go of me and I lift, slow as a soap bubble. "
                    "Floating, I can reach anything. I just can't push anything.")])]
def UNCLIP_THEN(effects):
    """The boots off and the lift, then `effects` (a way that wants floating, taken in one click)."""
    return [SF('afloat'), SET_CHAR(sprite_set='float'), *SFX('boots_off'), SF('floated_once'), *BOOTS_DOWN,
            LIFT('lift', then=list(effects))]


BOOTS_ON = [SF('afloat', 'false'),
            {**TO_FLOOR, 'then': [LIFT('settle', [SET_CHAR(sprite_set='idle'), *SFX('boots_on')])]}]
OPEN_WATER = ['descent', 'bow', 'funnel', 'stern']
BLOW_UP = HAZARD('corked', [*SFX('boots_off'),
                            SAY("I unclip one boot, and both feet float up past my knees. The whole sea wants me on "
                                "the surface, and fast."),
                            TEO("Ida, BOOTS! Out in the open a diver without her weights goes up like a cork, and a "
                                "diver who comes up that fast comes up dead."),
                            SAY("I clip it back with my heart banging. Under the ship's iron, floating is safe. Not "
                                "out here.")],
                 'Up Like a Cork',
                 "Fifteen fathoms in fifteen seconds. You break the surface beside the Corbetts' launch, "
                 "and the air in your own blood comes up with you. Teo did warn you. In open water "
                 "the boots stay on: float only under the ship's iron.",
                 # she goes: up out of the top of the frame, boots dangling, before the card
                 staging=lambda card: [*SFX('boots_off'), *SFX('whoosh'),
                                       TRAVERSE([(480, -120)], 1.6, 'cork', hide_at_end=True, then=[card])])
ACTIONS = [
    {'id': 'boots_off', 'label': 'Boots off', 'prominent': True, 'key': 'B', 'title': 'Unclip the weighted boots and float',
     'when': [BOOTED, IN_ANY(FLOAT_ROOMS), NF('climax')], 'effects': BOOTS_OFF},
    # round 12 (the player): the button used to show in open water too, where its second press was Up Like a Cork; a
    # button the game offers on every outside screen read as a trap. In open water there is no button: Teo's rule
    # stands, and the death is only for a diver who unclips her own boots on purpose (a Hand on herself: warned first)
    {'id': 'boots_on', 'label': 'Boots on', 'prominent': True, 'key': 'B', 'title': 'Clip the weighted boots back on and stand',
     'when': [AFLOAT], 'effects': BOOTS_ON},
]
NEED_FLOAT = "I'd have to float up to it. Boots off."
NEED_BOOTS = "Floating, every push just pushes me away. Boots on first."
NEED_LEDGE = "I can't reach it from down here. The ladder goes up out of the water."
BOOTS_STAY = "The ladder's the way up in here. Boots stay on."

# the leak's fix: both hands up behind the helmet to the coupling (her reach sheet, played on her where she stands);
# the Leaking hose item (its bubbles drawn on her hose point) goes with the whistle
def _reach(sset):
    return {'type': 'play_pose', 'steps': [{'sprite_set': sset, 'seconds': 1.6, 'sound': 'audio/clamp.mp3',
                                            'effects': [REM('clamp'), REM('leak'), SF('leak', 'false'),
                                                        SCORE('leak_fixed', 2)]}]}


def _hand(name, frame=0):
    """Her reaching hand on a grab frame (drawn facing right): the farthest-forward pixel above the boots, a pixel
    and a half back so the palm meets the thing; as an offset from her feet in 960x720 units (advkit.anchors)."""
    from advkit import anchors
    import numpy as np
    from PIL import Image
    js = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json')))
    fw, fh = js['frame_width'], js['frame_height']
    a = np.asarray(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA'))
    on = a[:int(fh * 0.85), frame * fw:(frame + 1) * fw, 3] > 40
    ys, xs = np.nonzero(on)
    x = xs.max()
    return anchors.grab_offset((x - 1.0, float(np.median(ys[xs == x])) + 0.5), fw, fh)


GRAB_HAND = {'grab_high': _hand('ida_grab_high'), 'grab_float': _hand('ida_grab_float', 1)}


# the float set's outstretched glove from her feet's point (facing right), as GRAB_HAND's: a tenant touched afloat
# (TENANT touch=True) plays its reaction where she floats, so her spot puts this glove beside it
FLOAT_HAND = _hand('ida_float')
SEAHORSE_GLOVE = (638, 432)     # beside the seahorse (tenant_seahorse at 652,452: its tail on the mattress edge)
# polish round 8 (with her plain glide's glove there her body still lay across the bunk's blanket, its hem under her
# chest): the seahorse is touched afloat with the forearm reaching down (build_dip.py's dip_float set), so she floats
# a forearm higher, clear of the blanket, and the glove still meets it
DIP_HAND = _hand('ida_dip_float')
# polish round 8 (from his right her body lay across the piano's open case, the glove 50 units short of him): from
# the keyboard's front at its bass end, facing right, her glove at his lower left corner on the keys and her body
# along the keyboard's front edge, clear of the case
CUTTLE_GLOVE = (256, 382)       # tenant_cuttlefish on the keys at 270,380 (38x28 units: x 251-289, y 352-380)


def anchors_reach(glove, hand, facing='right'):
    from advkit import anchors
    return anchors.reach_spot(glove, hand, facing)


def float_at(glove, facing='right'):
    from advkit import anchors
    return anchors.reach_spot(glove, FLOAT_HAND, facing)


def grab_at(grab, sset, facing='right'):
    """Where she stands (or floats) so the grab set's hand lands on `grab` (960x720), facing `facing`."""
    from advkit import anchors
    return anchors.reach_spot(grab, GRAB_HAND[sset], facing)


def GRAB(sset, deeds, facing='right', held=None):
    """A pickup seen taken (the pickups lint): her hand goes out, and the thing comes away as it closes. Standing
    the set is one still frame, held a beat, then the deed on a second step of it; afloat the set plays the glide
    into the reach (2.5 fps, 0.4 s) and holds its reach frame (loop: false). Round 17 (the panel: the log page came
    away the instant her glove arrived, too quick to see): the reach is held 0.8 s first, as the booted grab's beat,
    and the deed lands then (at_frame 3, 1.2 s in), with a beat after it to see the thing in her glove."""
    # round 18 (the panel: the log page wasn't seen in her glove): `held` names a prop drawn at her glove (layer
    # front) shown with the deed and gone as the pose ends; the reach is held a little longer to see it
    show = [SHOW(held)] if held else []
    # polish round 10 (the log page was in Items while it still showed in her glove): with a held prop the thing
    # reaches the bag as the prop leaves her glove, in the pose's `then`; the rest of the deed lands on the frame
    gets = [e for e in deeds if e.get('type') == 'add_item'] if held else []
    deeds = [e for e in deeds if e not in gets]
    # polish round 1: a reach seen before in the room (the same set) replayed at twice the speed, so the page was in
    # her glove for 0.6 s and the shot missed it: a held pickup always plays at full length
    then = {'then': [HIDE(held), *gets], 'replay_speed': 1} if held else {}
    if sset == 'grab_float':
        return {'type': 'play_pose', 'facing': facing,
                'steps': [{'sprite_set': sset, 'seconds': 2.5 if held else 1.9, 'at_frame': 3, 'effects': deeds + show}],
                **then}
    return {'type': 'play_pose', 'facing': facing,
            'steps': [{'sprite_set': sset, 'seconds': 0.6},
                      {'sprite_set': sset, 'seconds': 1.4 if held else 0.8, 'effects': deeds + show}], **then}


# the launch's bench, the spanner on the store's door and Pomme on the top bunk: where the hand closes (960x720)
TOOLS_GRAB, SPANNER_AT, POMME_GRAB = (706, 450), (492, 494), (440, 190)
# first-room panel round 2 (from the bench's left, at about (648, 618), her helmet was against Odile's shoulder): she
# takes them from the bench's right, facing left, so the reach is away from Odile
TOOLS_SPOT = grab_at(TOOLS_GRAB, 'grab_high', 'left')
# the deed as her glove closes on them, the bench Hand's and Teo's "Give me the tools." alike
TOOLS_TAKE = [ADD('hammer'), ADD('knife'), SF('tools'), *SFX('item_pickup')]
# booted her feet are on the plates' front strip, afloat she lies just above them: the hand closes on the spanner's
# middle standing, a little higher on its handle afloat, so both spots are on their floors
SPANNER_SPOT = grab_at((SPANNER_AT[0], SPANNER_AT[1] - 22), 'grab_high')
SPANNER_FLOAT = grab_at((SPANNER_AT[0], SPANNER_AT[1] - 32), 'grab_float')
POMME_SPOT = grab_at(POMME_GRAB, 'grab_float')


# the hold's top crate: her glove goes out to its corner and the scorpionfish flares as it gets there (round 13)
SCORP_GLOVE = (350, 484)       # round 14: over the crate's edge, not short of it
SCORP_SPOT = grab_at(SCORP_GLOVE, 'grab_high', 'left')
_FLARE = [*REACTS('scorpionfish', 'scorpionfish_react', 'flare')]
# round 14 (the panel): the glove stays out over the flared spines until her line says "I snatch my glove back" (a
# mark in the recorded line, audio/voice/marks.json), then comes back; it used to drop after 1.4 s of a 13.7 s line
SNATCH = voicekit.marks(os.path.join(SCN, 'audio', 'voice'))('ida_d38466a3', 'I snatch') + 0.3
SCORP_REACH = IF([BOOTED],
                 [{'type': 'play_pose', 'facing': 'left',
                   'steps': [{'sprite_set': 'grab_high', 'seconds': 0.5},
                             {'sprite_set': 'grab_high', 'seconds': round(SNATCH - 0.5, 2), 'effects': _FLARE},
                             {'sprite_set': 'idle', 'seconds': 0.4}]}],
                 [{'type': 'play_pose', 'facing': 'left',   # afloat: the glide into the reach, the flare on its reach frame
                   'steps': [{'sprite_set': 'grab_float', 'seconds': round(SNATCH, 2), 'at_frame': 1, 'effects': _FLARE}]}])


# First-room panel round 2 (Dec 27 2026): her own lines on deck, where the catch-alls answered people and herself
# (batch v16, Emese)
IDA_SELF_TALK = "Talking to myself already. Down there, Teo's on the line."
IDA_DECK_HAND = "Cuffs tight, weights on. Ready as I'll ever be."
IDA_SELF_HAMMER = "Not on my own helmet. It rings like a bell in here."
IDA_DECK_MOVE = "I'm going down the ladder, not round the deck."

# afloat she reaches back lying prone (reach_float), never standing up in the water
LEAK_FIX = [IF([BOOTED], [_reach('reach')], [_reach('reach_float')]),
            SAY("I find the coupling by feel behind my helmet and screw the clamp down hard. The whistle stops. "
                "Air comes clean and cool again.")]
ida = obj('ida', 'Ida', 'Me, in Teo\'s second-best diving dress.', 0, 0, 1, 1, [
    I('look', SAY("Canvas, rubber, brass and lead: a hundred and sixty pounds of diving dress, and me somewhere "
                  "inside it. The helmet smells of Teo's pipe."), [INV('launch')]),
    # round 18: "the first visitor" is true only before noon (the Corbetts come down in the afternoon); after it,
    # her own recorded line about the dress
    I('look', SAY("Twenty-one years down, and I'm the first visitor. My breath roars in the helmet like the sea "
                  "in a shell."), [ANY(PHASE('morning'), PHASE('noon'))]),
    I('look', SAY("Canvas, rubber, brass and lead: a hundred and sixty pounds of diving dress, and me somewhere "
                  "inside it. The helmet smells of Teo's pipe.")),
    # the speaking line: Talk on herself is a word with Teo, up top
    # first-room panel round 2 (Dec 27 2026: on deck that was Teo on the RADIO, with the wire's band and his portrait,
    # from four metres off): on deck it is her own line, said to us, about the line she'll have below
    I('talk', SAY(IDA_SELF_TALK), [INV('launch')]),
    I('talk', [SAY("Teo? Can you hear me?"), TEO("Every bubble. Air's good, line's clear.")], [IN_ANY(['sunset'])]),
    I('talk', [SAY("Teo, the hose is weeping."), TEO("I can hear it whistling from here. I'll send the clamp down "
                                                      "the basket line. Pull it at the bow.")], [F('leak')]),
    I('talk', [SAY("Teo, they've set it. What do I do?"),
               TEO("You've got the hammer and the card, haven't you? Talk to him the only way he can hear. "
                   "On the hull, by the charge.")], [PHASE('dusk'), NF('charge_lifted')]),
    I('talk', [SAY("Teo, the bag's getting heavy."),
               TEO("You'll be wanting a crane next. Bring it all up and we'll sort it on deck."), SF('heavy_said')],
      [COUNT(9), NF('heavy_said')], ),
    I('talk', [SAY("Teo, there's a grouper in the forward doorway the size of a piano."),
               TEO("Bartholomew! The Corbetts named him. Groupers come to a knock, curious. Bang on something big "
                   "that rings, outside, and he'll go and see.")], [F('met_grouper'), NF('funnel_rung')]),
    I('talk', [SAY("Teo, the hatch below the galley is black as a coal hole."),
               TEO("Then don't go down it blind. I'll send the electric lamp in the basket, at the bow.")],
      [F('need_lamp'), NHAS('lamp')]),
    I('talk', [SAY("Teo, I'm in the deep. The pump's labouring."),
               TEO("I'm pumping, I'm pumping. Every room down there costs you. Don't dawdle.")],
      [IN_ANY(DEEP), CP_IS('deep')]),
    I('talk', [SAY("Teo, I've found it. A cylinder, in a tin, dry."),
               TEO("Then for God's sake keep it that way. Bring it up.")], [HAS('sealed_cylinder')]),
    I('talk', [SAY("Teo, the Corbett man is out on the decks."),
               TEO("Sully. Listen for a valve hissing that isn't yours. Keep out of his way: hide, or go inside.")],
      [PHASE('afternoon')]),
    I('talk', [SAY("Teo? Are you there?"), TEO("Always. Mind your hose round corners.")]),
    # both hands up behind the helmet to the coupling (her reach sheet, played on her where she stands), then the line
    U('clamp', LEAK_FIX, [F('leak')]),
    U('leak', SAY("Bubbles from the coupling behind my helmet. The clamp from Teo's basket goes on it."), [F('leak')]),
    # first-room panel round 2: a Hand on herself on deck (or on the planks under her) got the deck's catch-all,
    # "Teo's boat, Teo's things"; her own check of her dress now
    I('hand', SAY(IDA_DECK_HAND), [INV('launch')], in_place=True),
    # first-room panel round 4 (a Move on her own helmet walked her to the floor point nearest it, wedged behind Teo):
    # answered where she stands (batch v18)
    I('move', SAY(IDA_DECK_MOVE), [INV('launch')], in_place=True),
    I('hand', SAY(BOOTS_STAY), [BOOTED, INV('boiler')], in_place=True),
    I('hand', SAY("Not down here among the boilers. Boots stay on."), [BOOTED, INV('stokehold')], in_place=True),
    I('hand', BOOTS_OFF, [BOOTED, IN_ANY(FLOAT_ROOMS), NF('climax')], in_place=True),
    I('hand', BLOW_UP, [BOOTED, IN_ANY(OPEN_WATER), NF('climax')], in_place=True),
    I('hand', BOOTS_ON, [AFLOAT], in_place=True),
    U('photograph', SAY("Odile at seven, in the doorway of cabin 14. I've looked at it so often I could draw it.")),
    # first-room panel round 2 (the hammer's catch-all, "Hitting that won't say anything useful.", said of herself)
    U('hammer', SAY(IDA_SELF_HAMMER), in_place=True),
    # first-room panel round 3 (the knife's catch-all, "Nothing there that needs cutting.", said of herself on deck;
    # batch v17)
    U('knife', SAY("My knife stays sheathed till there's a net to cut."), [INV('launch')], in_place=True),
    U('lamp', SAY("It's clipped to my breastplate already, shining on whatever I look at.")),
], color='transparent', label='', walk_to=False, look_range=False)

# ── shared helpers ──────────────────────────────────────────────────────────────────────────────────────────────
def exit_obj(id, name, desc, box, walk_to, then, look, blocked=(), **kw):
    """A way out: Move (and Hand) walks there; `blocked` = [(conditions, line)] said instead while they hold."""
    acts = [I('look', SAY(look))]
    for cond, line in blocked:
        acts += [I('move', SAY(line), cond), I('hand', SAY(line), cond)]
    acts += [I('move', then), I('hand', then)]
    return obj(id, name, desc, *box, acts, walk_to=walk_to, color=NAV_COLOR, look_range=False, **kw)


def closeup_view(id, name, back='Back'):
    return {'id': id, 'name': name, 'background_key': id, 'background_file': f'closeups/{id}.webp',
            'back_label': back, 'objects': []}


def CLOSE(view_id):
    # a framed picture over the room (show_closeup), not a sub-view: an item looked at from inside another close-up
    # stacked views the soft-lock search could not climb back out of, and none of these pictures has a hotspot
    return {'type': 'show_closeup', 'image': f'closeups/{view_id}.webp'}


OUT_BOOTS = [([AFLOAT], "Not out there floating. In open water I'd go up like a cork. Boots on.")]

# ── the launch: Teo, Odile, the pump, the phonograph, the ladder ─────────────────────────────────────────────────
# Both talks are conversations (DLG return_=True): the question menu comes back after each answer, and the goodbye
# choice (leave=True) is the way out, Esc too.
# A question is something Ida says aloud (advkit CH words=): her take of it, then the answer once it ends.
# First-room panel round 5 (the director: every exchange played with Ida facing the camera, Teo's rules said with
# them not looking at each other): she says her own question to us (talk_facing "camera", the house rule), then turns
# to the person as they answer (`face`: a set_character in the answer's beat, after her line, before theirs). Only for
# an answer the other person speaks, and never beside a walk (the "I'm going down." choice walks her to the ladder).
def ASK(label, then, face=None, **kw):
    effects = list(then) if isinstance(then, (list, tuple)) else [then]
    said = json.dumps(effects)
    if face and '"speaker": "' in said and '"traverse"' not in said:
        effects = [SEQ(BEAT(SET_CHAR(facing=face))), *effects]
    return CH(label, effects, words=label, **kw)


ASK_LEFT = lambda label, then, **kw: ASK(label, then, face='left', **kw)     # Teo stands left of her talk spot
ASK_RIGHT = lambda label, then, **kw: ASK(label, then, face='right', **kw)   # Odile sits right of hers


# ── the shot line: down over the side, down the line, onto the sand ─────────────────────────────────────────────
# (owner, Dec 19 2026: she used to climb down past the sand and pop back up.) The rope frame is anchored at its feet
# like every other set, so a path point is where her boots are: she goes over the side (a dip to black with the
# splash), comes down the line from above the top of the picture, hands on the painted line (its frame holds the
# line 8 units right of her feet point), stops with her boots on the sand, and takes a pace off the line toward the reef.
# Going up is the same in reverse: up the line and out of the top, the dip, and she is on deck beside the ladder.
LINE_X = 494                                  # the painted shot line in descent.webp, 960 units
LINE_FOOT = (LINE_X - 8, 664)                 # her boots at the line's foot, on the floor
REEF_SPOT = (548, 664)                        # a pace off the line toward the reef, so she never stands on it
# round 14 (the panel): it named only the button, so a player didn't know there were five to find (batch v11)
KEEPSAKE_TEO = ("And Ida: Odile asks for anything of her papa's. Five little keepsakes down there, a brass button with "
                "the Line's anchor, anything small. Bring them up.")
TIP_BAG = ("Whatever I pick up goes in my bag: click an item, then the thing to use it on, or on me to use it myself. "
           "Talk to me to talk to Teo on the line.")
TIP_BOOTS = ("The Boots button, bottom left, or B, unclips my weights. Out here they stay on: only under her iron, "
             "inside her, do I float.")
# Her bag and her boots, in her own voice, the moment her boots are on the sand for the first time (the owner, Dec 20
# 2026: "once you land on the ground, then she kind of introduces her inventory and her suit"). It was two beats at the
# end of the bow's leak event, a room later and behind two other lines, so a player who looked round the reef first
# never heard it there. It is the landing walk's own `then` now: after the pace off the line, with input held so no
# other line starts over it (a click still skips a line), once a game (`tips_said`; a game started
# past it from a code hears it on its first trip down the line, once). Nothing to do with the opening, so Skip intro
# can't swallow it.
# Round 13 (the player): the Boots button shows only where she can float (round 12), so the reef's landing says only
# the bag; the boots are said on her first visit to the promenade, where the button is (promenade_first)
# First-room panel (Dec 27 2026: on deck the hammer, knife and photograph land in the bag with no word about it): the
# bag's first sentence is said as her first item lands on deck (DECK_BAG_TIP: with the tools if the photograph isn't
# in the bag yet, with the photograph if the tools aren't; no flag of its own, so nothing new for the saves or the
# search). Every way down the ladder has the tools, so the reef's landing says only the second sentence, the line to
# Teo, which is true only below. Both are cut from the one recorded take (voice_takes.json `end`/`start`).
# Dec 27 2026: the item tray moves now (the letterbox under the picture, or a tab on either edge), so the tip names no
# side ("My bag is on the right" was false); the deck sentence re-recorded (batch v16), the line to Teo still cut from v4
TIP_BAG_DECK = "Whatever I pick up goes in my bag: click an item, then the thing to use it on, or on me to use it myself."
# First-room panel round 5 (the critic: "Talk to me to talk to Teo on the line." read as a UI string said aloud, locked,
# as her first line on the seabed): in her own words, still saying the Talk on herself is the line (batch v19)
TIP_LINE = "If I need Teo, I only have to talk to myself. The line's in my hose."
DECK_BAG_TIP = lambda first_of: IF([NF(first_of)], [SAY(TIP_BAG_DECK)])
LANDING_TIP = IF([NF('tips_said')], [SF('tips_said'), SAY(TIP_LINE, lock=True)])
DOWN_THE_LINE = FADE([SF('over_side', 'false'), VIEW('descent', at=LINE_FOOT, walk_in=False),
                      TRAVERSE([(LINE_FOOT[0], -12), LINE_FOOT], 4.6, 'rope',
                               then=[TRAVERSE([LINE_FOOT, REEF_SPOT], facing='right', then=[LANDING_TIP])])],
                     seconds=0.5, hold=0.5, back=1.0)
DOWN_THE_LINE = [*SFX('intro_splash'), *DOWN_THE_LINE]
LADDER_SPOT = (790, 640, 'right')     # where she stands to go over the side (the ladder's walk_to)
# first-room panel round 3 (the director: she stood at the rail and the screen dipped to the splash): she goes over the
# side on screen first, from frames she has: her glove up to the ladder's rail (grab_high), then up onto it, hands on
# the rail (her rope frame), and only then the dip and the splash. Presentation only.
# First-room panel round 5 (the director: grab_high and the held over_rail frame drew her hanging on the inside of the
# gunwale, the ladder beside her, then the cut): the ladder stands in a gap in the bulwark (launch.webp: water shows
# between its rails below the cap, the sill at about y 593). She steps up into that gap (her rope frame, hands on the
# ladder's hooks), swings her near leg out over the sill (over_rail) and goes down the outboard side out of sight: the
# deck in front of the gap is drawn over her (LADDER_SILL, a view.foreground cut of the painting, x 840 on, where no
# floor reaches), so she sinks behind the sill as a diver going down a ladder does. Only then the dip and the splash.
# The steps are written flat (advkit CHAIN): each starts as the one before it ends, the same nested JSON as before.
LADDER_TOP = (882, 592)               # her boots on the sill, in the gap, hands on the ladder's hooks
LADDER_BELOW = (882, 900)             # down the outboard side, all of her under the sill
LADDER_SILL = [[840, 593], [960, 593], [960, 720], [840, 720]]
# First-room panel round 6 (the director: once she was over the sill the hose on deck ran from the coil off the frame's
# foot, laid down to her feet line far below the picture): from the moment she swings a leg over the sill until she is
# on the reef (`over_side`, set by the over_rail step, cleared as the descent opens, so never true at rest), the hose
# runs from the coil across the planks to the gap and over it (HOSE_VIA's `when` point, hidden behind LADDER_SILL)
LADDER_GAP_HOSE = (852, 604)
OVER_RAIL_HOLD = 0.5
OVER_THE_SIDE = [CHAIN({'type': 'play_pose', 'facing': 'right', 'replay_speed': 1,
                        'steps': [{'sprite_set': 'grab_high', 'seconds': 0.6}]},
                       TRAVERSE([LADDER_SPOT[:2], LADDER_TOP], 0.7, 'rope', facing='right'),
                       {'type': 'play_pose', 'facing': 'right', 'replay_speed': 1,
                        'steps': [{'sprite_set': 'over_rail', 'seconds': OVER_RAIL_HOLD,
                                   'effects': [SF('over_side')]}]},
                       TRAVERSE([LADDER_TOP, LADDER_BELOW], 1.1, 'rope', facing='right'),
                       then=DOWN_THE_LINE)]
UP_TO_LAUNCH = [TRAVERSE([LINE_FOOT, (LINE_FOOT[0], -12)], 4.0, 'rope',
                         then=FADE([VIEW('launch', at=(760, 640), walk_in=False), SET_CHAR(facing='left'),
                                    MSET('air', 10)], seconds=0.4, hold=0.4, back=0.8))]
ENDING_UP = [SF('climax'), TRAVERSE([LINE_FOOT, (LINE_FOOT[0], -12)], 4.0, 'rope', hide_at_end=True,
                                    then=[VIEW('sunset')])]

# first-room panel round 2 (the gate said "Miss Marchand wants a word with you first" to a player who had just had a
# long word with her: it waits on one question, so it names it) (batch v16)
TEO_RIDDLE_GATE = "Ask Miss Marchand what her mother remembered."
# round 8 (the player: "I never asked…" read as a regret, not a pointer to a question still to ask): batch v22
LADDER_RIDDLE_GATE = "Odile's mother remembered something about that night. I should ask before I go."
TEO_DECK_HAND = "Hands off the help, love. I've a pump to turn."
ODILE_DECK_HAND = "I'm all right, Miss Varga. It's you going down, not me."

# First-room panel round 5 (the critic: "Teo leans on the pump." while his sprite cranks it): batch v19
TEO_TALK = DLG("Teo keeps the wheel turning.", [
    ASK_LEFT("What do I need to know?", [
        TEO_HERE("Two taps of the hammer on anything is all's well. Three, and I haul you up whether you like it or "
                 "not. Talk on the line any time: it's wired into your hose."),
        TEO_HERE("And the basket. Anything you need, I send it down the basket line at the bow. Anything you want "
                 "brought up, same way."),
        TEO_HERE("And your boots. Under her iron, inside her, unclip them and you'll float up to anything high. Out "
                 "in the open, never: a diver without her weights goes up like a cork.")]),
    ASK_LEFT("Tell me about the Corbetts.", [
        TEO_HERE("They have a permit to blast her open at slack water, this evening, to get at the purser's safe. "
                 "Sully Corbett's diving for them today. He was her cabin boy, the night she went down."),
        TEO_HERE("He's not wicked. He's paid.")]),
    # first-room panel round 9 (the director and the polish lead: the choice gave the hammer and knife while she stood
    # by the pump, and they vanished off the bench across the deck with nobody touching them): the choice ends the
    # talk, walks her to the bench and plays the bench Hand's own reach, the two coming away on its frame (TOOLS_TAKE),
    # and Teo's line is said as the reach ends (the pose's `then`). The same flags as before, set by the same deed.
    ASK_LEFT("Give me the tools.", [TRAVERSE([TOOLS_SPOT], from_here=True, facing='left',
                                             then=[{**GRAB('grab_high', TOOLS_TAKE, facing='left'), 'then': [
                                                 SEQ(BEAT(TEO_HERE("Signal hammer and your knife. Don't lose the "
                                                                   "knife; it was my father's.")),
                                                     BEAT(DECK_BAG_TIP('has_photo'), after_voice=True, wait=0.4))]}])],
       when=[NF('tools')], ends=True),
    # first-room panel (Dec 27 2026: the goodbye read as the way down and only got a line): ready, it ends the talk and
    # walks her to the ladder and over the side, as the ladder's own Move does; not ready, Teo says what's missing
    # first-room panel round 2 (Esc, the usual "close this", picked the goodbye, so once she was ready Esc took her
    # over the side): "I'm going down." is a listed choice only, and the way out (Esc too) is a plain goodbye that
    # stays on deck; not ready, Teo names the missing thing, the riddle as Odile's question
    ASK_LEFT("I'm going down.", [TRAVERSE([LADDER_SPOT[:2]], from_here=True, facing=LADDER_SPOT[2], then=OVER_THE_SIDE),
                            TEO_HERE("Mind your hose on the coral. I'll be pumping.")],
        when=[F('tools'), F('riddle')], ends=True),
    ASK_LEFT("I'm going down.", [TEO_HERE("Not without your hammer and knife, you're not. They're on the bench.")],
        when=[NF('tools')]),
    ASK_LEFT("I'm going down.", [TEO_HERE(TEO_RIDDLE_GATE)], when=[F('tools'), NF('riddle')]),
    ASK_LEFT("That's all for now.", [], leave=True),
], return_=True)
# her back story, said the first time she is talked to (the opening's landing line until round 7; below, `opening`)
ODILE_LANDING = "Papa was her chief engineer. He said he'd come back for Pomme, my doll, and he never came."
ODILE_TALK = DLG("Odile looks up at me from under her hat brim.", [
    ASK_RIGHT("Why did you come?", [
        ODILE("They blamed my father. The inquiry read the captain's log and said the engineer stopped the "
              "engines too late. Papa went down with her, so nobody asked him."),
        ODILE("I want to know what happened. Before the Corbetts blow it to pieces.")]),
    ASK_RIGHT("What did your mother remember?", [
        ODILE("Only one thing he said, when he put us in the boat. 'It's safe where the fire lives and the sea "
              "can't reach.' She never knew what he meant."), SF('riddle')]),
    ASK_RIGHT("Can I take the photograph?", [ADD('photograph'), SF('has_photo'), *SFX('item_pickup'),
                                      # (its own sequence: the tip waits for her answer, never jumping ahead of it)
                                      SEQ(BEAT(ODILE("That's me in the door of our cabin, with Pomme. I left her on "
                                                     "the top bunk when they woke us. Papa said he'd fetch her.")),
                                          BEAT(DECK_BAG_TIP('tools'), after_voice=True, wait=0.4))],
       when=[NHAS('photograph'), NF('has_photo')]),
    # round 8: the keepsakes are named before the dive, so the win card's count is an invitation, not a scold
    ASK_RIGHT("Is there anything of his you'd want?", [
        ODILE("If you see anything of his down there, anything at all, I'd treasure it. Or of anyone's. They "
              "all had someone waiting."),
        # round 12 (the critic): the keepsakes were nearly invisible; she names two, so a player knows the kind of
        # thing to look for (captions until a voice batch)
        ODILE("His jacket had brass buttons with the line's anchor on them. And the boys who fed the fires wore "
              "caps with a badge. Little things like that.")]),
    ASK_RIGHT("I'll be careful.", [ODILE("Be quick, too. They blast at dusk.")], leave=True),
], return_=True)

WHEELHOUSE_TIN = "A second look: Teo's tobacco tin, a woman's picture in its lid. He's never mentioned her."
TALK_PACE = 4      # a talk walks her all the way to her talk spot beside Teo (round 5: at 40 she stopped a pace short of it)
TEO_TALK_SPOT = (424, 566)
ODILE_TALK_SPOT = (510, 526)
ODILE_TALK_PACE = 4
# first-room panel round 2: an item on Teo or Odile (the hammer said "Hitting that won't say anything useful.")
# First-room panel round 5 (the critic: "Teo glances at it…", "Odile shakes her head at it…" were stage directions in
# Ida's mouth, a register she uses nowhere else; and the hammer and knife, the two things a player tries on them first,
# got the generic line): her own asides, and the tools their own (batch v19)
TEO_ITEM = "Both his hands are on the wheel. It'll keep."
# first-room panel round 7 (the designer: the hammer on Saint Ilse, a mile off, or on the wheelhouse got the generic
# "Hitting that won't say anything useful."): the far things and the wheelhouse answer any item in her own words,
# where she stands (batch v21)
# round 9 (the critic: "stays there" pointed at the island): "stays with me" (batch v23)
FAR_ITEM = {'island': "Saint Ilse is a mile off across the water. Whatever's in my hand stays with me.",
            'corbett_launch': "There's open water between me and the Corbetts. What I've got stays with me.",
            'wheelhouse': "Teo's wheelhouse wants nothing of mine. What I carry goes down with me."}
ODILE_ITEM = "That's nothing of her papa's. It stays with me."
TEO_TOOLS = "They go down with me, not back to Teo."
ODILE_TOOLS = "She needs answers from me, not tools."

launch_objs = [
    obj('teo', 'Teo', 'Uncle Teo, at the air pump.', 0, 0, 1, 1, [
        I('look', SAY("Uncle Teo, forty years a diver, now the man on the pump. He says the pump is the harder "
                      "job. He's lying, and he knows I know.")),
        I('talk', [*TEO_DOES('nod'), SAY("Teo."), TEO_TALK]),
        U('pomme', [REM('pomme'), SF('pomme_home'), SCORE('pomme', 3), *TEO_DOES('look'),
                    TEO_HERE("That's for Odile, not me. Here."), *ODILE_DOES('nod'), ODILE("Pomme!"),
                    ODILE("Papa sewed a secret into her, so I'd never be scared of the dark. Look."),
                    ADD('store_key'), SF('key_found'), PHASE_TO('afternoon'), *SFX('item_pickup'),
                    ODILE("A key. 'Eng. Store.' His store, in the engine room. Ida, please.")]),
        U('photograph', [*TEO_DOES('nod'), TEO_HERE("Pretty girl. Keep it dry.")]),
        *[U(tool, [*TEO_DOES('look'), SAY(TEO_TOOLS)]) for tool in ('hammer', 'knife')],
        U('sealed_cylinder', [*TEO_DOES('look'), TEO_HERE("Not up here. Give it to her yourself, when we're ready.")]),
        # first-room panel round 2: a Hand got the deck's "Teo's boat, Teo's things", said to Teo himself
        I('hand', [*TEO_DOES('look'), TEO_HERE(TEO_DECK_HAND)]),
    # first-room panel round 5 (the director: she stopped about 130 units off him, so a talk read as two people
    # apart): her talk spot is the floor's left edge at his own depth, shoulder to shoulder beside the pump crate
    ], walk_to=(TEO_TALK_SPOT[0], TEO_TALK_SPOT[1], 'left'), sprite=S('teo_react' if REACT.get('teo_react') else 'teo', speaker='teo',
                                            talk_overlay=MOUTH_FRAMES('teo_react', TEO_M)), look_range=False,
        # first-room panel (Dec 27 2026: from the pump's far side she talked to the back of his head): a Talk from
        # further than a pace walks her to his side first (his walk_to, facing him)
        talk_range=TALK_PACE,
        # first-room panel round 2 (the hammer's "Hitting that won't say anything useful." said of a man): any other
        # item gets a look from him and her line about it
        fallbacks={'use_item': [{'text': TEO_ITEM, **({'react': {'object': 'teo', 'frames': REACT['teo_react']['look'],
                                                                   'fps': REACT_FPS}}
                                                       if REACT.get('teo_react', {}).get('look') else {})}]}),
    obj('odile', 'Odile Marchand', 'Odile Marchand, sitting on the deck by the phonograph.', 566, 343, 68, 157, [
        I('look', SAY("Odile Marchand, a schoolteacher from Port Ilse. She paid for today with her savings and "
                      "has been sick over the side twice. She keeps her hat on all the same.")),
        # first-room panel round 7 (the player and the critic: after the 31 s opening the deck held clicks another
        # 21.6 s, through Odile's line and Ida's): her back story is said the first time she is talked to, before
        # her questions (the same take as the landing had, ODILE_LANDING)
        I('talk', [*ODILE_DOES('nod'), SF('odile_told'),
                   SEQ(BEAT(SAY("Miss Marchand.")), BEAT(ODILE(ODILE_LANDING), after_voice=True, wait=0.4),
                       BEAT(ODILE_TALK, after_voice=True, wait=0.3))],
          [NF('odile_told')]),
        I('talk', [*ODILE_DOES('nod'), SAY("Miss Marchand."), ODILE_TALK]),
        U('pomme', [REM('pomme'), SF('pomme_home'), SCORE('pomme', 3), *ODILE_DOES('nod'), ODILE("Pomme!"),
                    ODILE("Papa sewed a secret into her, so I'd never be scared of the dark. Look."),
                    ADD('store_key'), SF('key_found'), PHASE_TO('afternoon'), *SFX('item_pickup'),
                    ODILE("A key. 'Eng. Store.' His store, in the engine room. Ida, please.")]),
        U('photograph', [*ODILE_DOES('nod'), ODILE("Keep it. You'll know the cabin when you see it.")]),
        *[U(tool, [*ODILE_DOES('shake'), SAY(ODILE_TOOLS)]) for tool in ('hammer', 'knife')],
        U('pocket_watch', [*ODILE_DOES('shake'), ODILE("Not yet. Bring me what he said first.")]),
        U('locket', [*ODILE_DOES('shake'), ODILE("Not yet. When it's over.")]),
        U('sealed_cylinder', [*ODILE_DOES('shake'), ODILE("Not here, in the wind. When we're ready.")]),
        I('hand', [*ODILE_DOES('shake'), ODILE(ODILE_DECK_HAND)]),
    # first-room panel round 2 (from the left or the pump the talk stopped a pace short of her spot, at about
    # (557, 575), and Ida's figure covered her for the whole conversation): a Talk walks her all the way to her spot
    # beside Odile, facing her (ODILE_TALK_PACE, under a step)
    # first-room panel round 5 (the director: from (520, 560) she stood about 100 units off and in front of her): the
    # back strip's right edge at nearly Odile's depth, close beside her knees
    ], walk_to=(*ODILE_TALK_SPOT, 'right'), look_range=False, talk_range=ODILE_TALK_PACE,
        fallbacks={'use_item': [{'text': ODILE_ITEM, **({'react': {'object': 'odile_plain',
                                                                     'frames': REACT['odile_react']['shake'],
                                                                     'fps': REACT_FPS}}
                                                         if REACT.get('odile_react', {}).get('shake') else {})}]}),
    # her picture: on her own, then (once Pomme is home) with the doll in her lap; the hotspot above answers clicks
    prop('odile_plain', 'Odile Marchand', 600, 500, S('odile_react' if REACT.get('odile_react') else 'odile',
                                                       pass_through=True, speaker='odile',
                                                       talk_overlay=MOUTH_FRAMES('odile_react', ODILE_M)),
         visible_when=[NF('pomme_home')]),
    # once Pomme is home, Odile sits with her in her lap
    prop('odile_doll', 'Odile Marchand', 600, 501, S('odile_doll_react' if REACT.get('odile_doll_react') else 'odile_doll',
                                                      pass_through=True, speaker='odile',
                                                      talk_overlay=MOUTH_FRAMES('odile_doll_react',
                                                                                MOUTH('odile_doll', 3, 2, 3, [[13, 18]]))),
         visible_when=[F('pomme_home')]),
    obj('pump', 'Air pump', 'A brass two-wheel air pump on a crate.', 120, 240, 175, 330, [
        I('look', SAY("Siebe Gorman, two cylinders, two wheels. Every breath I take down there, Teo turns by hand.")),
        I('hand', SAY("That's Teo's job. Mine is to breathe what he sends.")),
    ], walk_to=(400, 600, 'left'), look_range=False),
    obj('phonograph', 'Phonograph', "Teo's Edison phonograph on a crate.", 585, 240, 95, 190, [
        I('look', SAY("Teo's Edison phonograph. It plays wax cylinders, music hall mostly. He brings it diving "
                      "for luck, and because nobody on shore will listen to it.")),
        I('hand', SAY("Wound and ready. Teo's only cylinder is 'Daisy Bell', and we've all heard it enough.")),
        U('sealed_cylinder', SAY("Not yet. The Corbetts first; then all of us, together.")),
    ], walk_to=(520, 600, 'up'), look_range=False),
    # first-room panel (Dec 27 2026: a Hand on the wheelhouse, the far boat or the island marched her across the deck,
    # behind the pump): the scenery answers where she stands (walk_to False: never walked to, for any verb)
    # First-room panel round 6 (the player and the polish lead: the box ran to y 460, so the deck in front of the cabin,
    # and her chest standing there, said "Wheelhouse"): down to the cabin's painted base, about y 420
    # Round 8 (the polish lead: the right-click badge sat over the wheelhouse's brass stack for the first minute): the box
    # takes in the stack and its whistle (from y 36), so the badge, which sits only where it covers nothing clickable
    # (nudgePlace.ts), moves out from the middle into the open sky
    obj('wheelhouse', 'Wheelhouse', 'The launch\'s little wheelhouse.', 395, 36, 145, 384, [
        # first-room panel round 5 (the designer: off the two must-dos the deck was all one-time Look lines, nothing
        # for a curious player): a second look finds Teo's tobacco tin and the picture in its lid, a secret
        # (`teo_tin`, read by nothing but the secret, so the search never sees it; the first look's flag only picks
        # the line) (batch v19)
        I('look', [SF('teo_tin'), SAY(WHEELHOUSE_TIN, about='teo_tin_sprite')], [F('wheelhouse_looked')]),
        I('look', [SF('wheelhouse_looked'), SAY("The wheelhouse, which Teo calls the bridge to annoy me.")]),
        I('hand', SAY("Charts, a kettle, and Teo's pipe. Nothing I need down there.")),
    ], look_range=False, walk_to=False, fallbacks={'use_item': FAR_ITEM['wheelhouse']}),
    # First-room panel round 6 (the designer: the second Look found a tin and a picture nothing drew): Teo's tobacco
    # tin stands open in the wheelhouse window, the picture in its lid (build_tin.py; the wheelhouse answers its clicks;
    # until round 9 it was shown only from that Look on)
    # round 8: on the inner sill inside the frame (the tin cells 230-241 of the glass's 223-243, its shadow on the back
    # wall in 242-243), not over the frame's right edge
    # first-room panel round 9 (the designer: the tin popped into the window on the second Look, so the picture changed
    # because she looked): it is on the sill from the start, small behind the glass, and the second Look names it
    prop('teo_tin_sprite', "Teo's tobacco tin", 474, 240, S('teo_tin', pass_through=True)),
    obj('corbett_launch', "The Corbetts' launch", 'A black steam launch across the water.', 780, 170, 80, 60, [
        I('look', SAY("The Corbetts' boat, standing off and waiting for slack water. Somebody on deck is "
                      "watching us through a glass.")),
        I('hand', SAY("Out of reach, and I'd keep it so.")),   # first-room panel round 2 (it was "Teo's things")
    ], look_range=False, walk_to=False, fallbacks={'use_item': FAR_ITEM['corbett_launch']}),
    obj('island', 'Saint Ilse', 'The island, green over white sand.', 30, 140, 250, 90, [
        I('look', SAY("Saint Ilse. Home, if a salvage launch has a home.")),
        I('hand', SAY("It's a mile off. My arms aren't.")),   # first-room panel round 2 (it was "Teo's things")
    ], look_range=False, walk_to=False, fallbacks={'use_item': FAR_ITEM['island']}),
    # the first thing she needs, lying ready on the bench where she can see it (owner, Dec 19 2026: a first foothold
    # that reads as something to pick up); Teo's "Give me the tools." walks her here and takes the same two
    obj('tools_bench', 'Hammer and knife', "Teo's signal hammer and a knife, on the bench.", 706, 462, 1, 1, [
        I('look', SAY("My signal hammer and Teo's father's knife, laid out on the bench for me. I don't go down "
                      "without them.")),
        I('hand', [GRAB('grab_high', TOOLS_TAKE, facing='left'),
                   SAY("Hammer on my belt, knife in its sheath."),
                   TEO_HERE("Signal hammer and your knife. Don't lose the knife; it was my father's."), DECK_BAG_TIP('has_photo')]),
    ], sprite=S('prop_tools', edge_ok=['bottom']), walk_to=(*TOOLS_SPOT, 'left'), visible_when=[NF('tools')],
        look_range=False),
    exit_obj('ladder', 'Diving ladder', 'The ladder over the side.', (820, 360, 100, 270), LADDER_SPOT,
             OVER_THE_SIDE,
             "The diving ladder, and below it fifteen fathoms of blue.",
             blocked=[([NF('tools')], "Not without my hammer and knife. They're on the bench."),
                      ([NF('riddle')], LADDER_RIDDLE_GATE)]),
]
# Odile's head rises in front of the phonograph's horn: her box covers her whole sprite (the head too) and comes after
# the phonograph's, so a click on her head talks to her instead of the phonograph (it answered with the helmet line)
_ids = [o['id'] for o in launch_objs]
launch_objs.insert(_ids.index('odile'), launch_objs.pop(_ids.index('phonograph')))

# ── the descent: the shot line comes down on the reef beside the wreck ──────────────────────────────────────────
descent_objs = [
    obj('shot_line', 'Shot line', 'The shot line, up to the launch.', 470, 40, 45, 620, [
        I('look', SAY("Teo's shot line, straight up to the launch. My way down, and my way home.")),
        I('hand', ENDING_UP, [F('charge_lifted'), HAS('sealed_cylinder')]),
        I('move', ENDING_UP, [F('charge_lifted'), HAS('sealed_cylinder')]),
        I('hand', SAY("Not yet. The Corbetts' charge is set on her stern, and I'm the only one down here."),
          [PHASE('dusk')]),
        I('move', SAY("Not yet. The Corbetts' charge is set on her stern, and I'm the only one down here."),
          [PHASE('dusk')]),
        I('hand', UP_TO_LAUNCH), I('move', UP_TO_LAUNCH),
    ], walk_to=(LINE_FOOT[0], LINE_FOOT[1], 'up'), color=NAV_COLOR, look_range=False),
    obj('launch_hull', "Teo's launch", 'The launch\'s keel, far above.', 355, 0, 275, 110, [
        I('look', SAY("The launch, from underneath: a dark leaf on a ceiling of light.")),
    ], look_range=False),
    # scraps of her plating scattered on the sand left of the line (the box is the scraps'; the Look is the first
    # sentence of its recorded take, cut at the pause: "Thirty feet of iron" was the old picture's big wreck)
    obj('old_wreck', 'Wreckage', 'Plates torn off the hull when she struck.', 104, 500, 356, 160, [
        I('look', SAY("Hull plates the reef peeled off her when she struck, lying where they fell.")),
        I('hand', HAZARD('plates_warned',
                         [SAY("I put a glove on the plates. The weed hides the edges, and one of them "
                              "opens the glove's leather to my palm. I take my hand back, slowly.")],
                         'Cut Line',
                         "You reach in among the torn plates again. This time it isn't the glove: an edge you can't see "
                         "opens your air hose like a letter, and the sea comes in faster than Teo can haul. Torn iron "
                         "under weed is sharper than it looks. Leave the wreckage to the fish.",
                         staging=lambda card: DIE_POSE('cut', card, lead=[SF('hose_cut'), *SFX('hiss'),
                                                                          CUE('shake', seconds=0.6)]))),
    ], look_range=False),
    # the liner herself, small and far along the reef (the outside is one ship: the plates here are hers, and the way
    # right leads to her bow); listed after the plates, whose box she overlaps
    obj('far_liner', 'The Marguerite', 'The liner, far along the reef.', 560, 245, 330, 115, [
        I('look', SAY("There she is, the whole length of her along the reef, bow toward me. Twenty-one years down, "
                      "and she still looks as if she means to arrive.")),
        I('hand', SAY("Too far to touch from here. Along the reef to the right, and I'll have my glove on her bow.")),
        I('move', SAY("Too far to touch from here. Along the reef to the right, and I'll have my glove on her bow.")),
        I('talk', SAY("\"Marguerite. I've come about Anton Marchand.\" She keeps her own counsel.")),
    ], look_range=False),
    exit_obj('descent_to_bow', 'Along the reef', 'The reef, toward the bow.', (820, 362, 140, 338), (820, 640, 'right'),
             [VIEW('bow', at=(420, 672))], "Along the reef to the right, the Marguerite's bow."),
]

# ── the bow: the leak, the basket line, the builder's plate, the anchor ─────────────────────────────────────────
# polish round 3 (the panel: she stood 120 units off the sinker, the things were in Items before the basket landed,
# Pomme left Items at the click and the key arrived with no take): each delivery is played in order. The basket comes
# down the line to her glove's height, she steps up to the line off the floor's edge (the staghorn is under the line's
# foot), her glove goes out to it (grab_high) and the thing changes hands as it closes, she steps back onto the sand,
# and the basket goes up. Pomme rides up in it (basket_pomme, the basket with her head over the rim).
BASKET_X = 772
# polish round 6 (her bare hand stopped about 6 game px short of the basket's rim): 12 units nearer the line
LINE_STEP = (706, 596)                           # her feet at the line: the glove (GRAB_HAND) lands on the basket
BASKET_GRAB = (LINE_STEP[0] + round(GRAB_HAND['grab_high'][0]), round(LINE_STEP[1] + GRAB_HAND['grab_high'][1]))
BASKET_HELD = (BASKET_X, BASKET_GRAB[1] + 26)    # the basket's foot, its middle at her glove
BASKET_S = 2.2
BASKET_DOWN = MOVE_OBJ('basket', [BASKET_HELD], BASKET_S)
BASKET_UP = MOVE_OBJ('basket', [(BASKET_X, 0)], 2.6)
STEP_UP = TRAVERSE([LINE_STEP], facing='right')
STEP_BACK = {'type': 'traverse', 'to_floor': True, 'facing': 'right'}


def basket_take(deeds, then, release=1):
    """At the line: she steps up, her glove goes out to the basket and `deeds` land as it closes, she steps back onto
    the floor, then `then`. Polish round 5 (the panel: her arm dropped while the basket still hung at her hand, and it
    rose with nothing seen taken): the first `release` effects of `then` (the basket sent back up) start on a third
    step of the reach, so the basket leaves her outstretched glove before she lowers it and steps back."""
    pose = GRAB('grab_high', list(deeds))
    pose['steps'].append({'sprite_set': 'grab_high', 'seconds': 0.9, 'effects': list(then[:release])})
    pose['then'] = [STEP_BACK, *then[release:]]
    return {**STEP_UP, 'then': [pose]}


def basket(things, line, after=()):
    """The basket comes down the line with `things` in it; she takes them out and it goes back up. `after`: what she
    does with them once she is back on the sand (the lamp clipped on)."""
    return [SHOW('basket'), BASKET_DOWN, *SFX('basket'),
            SEQ(BEAT(*line),
                BEAT(basket_take([ADD(t) for t in things], [BASKET_UP, *after]), wait=BASKET_S),
                in_view=False, locked=True)]


bow_objs = [
    obj('basket_line', 'Basket line', "Teo's basket line, with its sinker.", 745, 0, 60, 580, [
        I('look', SAY("Teo's basket line, weighted on the sand. Anything I need, he sends down it in a wire "
                      "basket. A tug tells him to look lively.")),
        I('hand', basket(['clamp'], [TEO("Clamp coming down. Screw it over the coupling behind your helmet.")]),
          [F('leak'), NHAS('clamp')]),
        # the lamp clipped on once it is out of the basket: she turns to us with it on her breastplate (equip_item
        # on that step), and her line says so after
        I('hand', basket(['lamp'], [TEO("Lamp's on its way. The cable rides with your hose; don't knot them.")],
                         after=[{'type': 'play_pose', 'facing': 'down',
                                 'steps': [{'sprite_set': 'idle', 'seconds': 0.9,
                                            'effects': [EQUIP('lamp'), SF('lamp_on'), SCORE('lamp', 1)]}],
                                 'then': [SAY("I clip the lamp to my breastplate. It throws a hard white circle "
                                              "wherever I look.")]}]),
          [F('need_lamp'), NHAS('lamp')]),
        I('hand', [TEO("Nothing to send, love. Tell me what you need.")]),
        # Pomme: the empty basket down to her glove, Pomme sat in it as the glove closes (basket_pomme shown in its
        # place), the tug, up it goes with her in it; the empty basket comes back down with the key, taken the same way
        U('pomme', [SF('pomme_home'), SCORE('pomme', 3),
                    SEQ(BEAT(SHOW('basket'), BASKET_DOWN, *SFX('basket')),
                        # polish round 5: the basket with Pomme in it rises from her glove (release=1), and she turns
                        # back to the line after her own line, in profile through Teo's (talk_facing turns her to us
                        # only for her own words)
                        BEAT(basket_take([REM('pomme'), HIDE('basket'), SHOW('basket_pomme')], [
                            MOVE_OBJ('basket_pomme', [(BASKET_X, 0)], 2.6, hide_at_end=True),
                            MOVE_OBJ('basket', [(BASKET_X, 0)], 0.1),      # hidden: back at the top for the key
                            SEQ(BEAT(SAY("I sit Pomme in the basket and tug twice. Up she goes, into the light.")),
                                BEAT({'type': 'set_character', 'facing': 'right'},
                                     TEO("She's here. Odile's crying. No, wait. Laughing."), after_voice=True, wait=1.0),
                                BEAT(TEO("She says her papa sewed a secret into the doll, so she'd never be scared of "
                                         "the dark. She's opening the seam."), after_voice=True, wait=0.4),
                                BEAT(SHOW('basket'), BASKET_DOWN, TEO("Basket's coming down. A key, on a brass tag."),
                                     SF('key_found'), PHASE_TO('afternoon'), after_voice=True, wait=0.6),
                                BEAT(basket_take([ADD('store_key')], [
                                    BASKET_UP, SAY("'Eng. Store.' The chief engineer's store, in the engine room.")]),
                                     after_voice=True, wait=0.2),
                                in_view=False, locked=True)]), wait=BASKET_S),
                        in_view=False, locked=True)]),
        U('sealed_cylinder', SAY("Not in a wire basket. This goes up in my own hands.")),
        U('photograph', SAY("Teo has seen it. It stays with me.")),
    ], walk_to=(664, 598, 'right'), color=NAV_COLOR, look_range=False),   # the floor's edge nearest the line
    prop('basket', 'Basket', BASKET_X, 0, S('prop_basket', pass_through=True), visible=False),
    prop('basket_pomme', 'Basket', BASKET_X, BASKET_HELD[1], S('prop_basket_pomme', pass_through=True), visible=False),
    # the hull first, so the plate and the anchor listed after it take their clicks
    obj('bow_hull', 'The bow', 'The Marguerite\'s bow, sitting on the sand.', 55, 15, 610, 560, [
        I('look', SAY("The Marguerite. She sits up on the sand as if she meant to sail again, bow first, with the "
                      "coral climbing her. Somewhere aft is a hole the size of a tram where the reef opened her.")),
        I('hand', SAY("Riveted iron under a fur of weed. Cold even through the gloves.")),
        U('hammer', [*SFX('tap'), TEO("Heard you. All's well up here too.")]),   # the taps say it; no line reads them out
    ], look_range=False),
    obj('bow_plate', "Builder's plate", 'A brass plate on the bow.', 436, 334, 74, 58, [
        I('look', [CLOSE('closeup_bow_plate'), SF('read_1888')]),
        I('hand', SAY("Brass, riveted on. It's staying where Harland's riveters put it.")),
    ], walk_to=(560, 620, 'up')),
    obj('anchor', 'Anchor', 'The bow anchor, still in its hawse.', 215, 245, 115, 175, [
        I('hand', [SAY("I flatten myself into the anchor's shadow against the hull, still as a barnacle."),
                   {'type': 'start_hiding'}], [NEAR('sully')]),
        I('look', SAY("Three tons of anchor, still in its hawse pipe. They never let it go. There wasn't time.")),
        I('hand', SAY("Its shadow against the hull is deep enough to hide a diver, if one needed hiding.")),
    ], walk_to=(440, 640, 'left'), hiding_spot=True),
    exit_obj('bow_to_descent', 'Back along the reef', 'The reef, toward the shot line.', (0, 578, 380, 142),
             (420, 670, 'left'), [VIEW('descent', at=(800, 640))], "Back along the reef to the shot line.",
             blocked=OUT_BOOTS),
    exit_obj('bow_to_promenade', 'Aft along the hull', 'Along her side, toward the open porthole.',
             (806, 255, 154, 445), (690, 596, 'right'), [VIEW('promenade', at=(300, 640))],
             "Aft along her side, to the open porthole.",
             blocked=[([F('leak')], "Not with my hose weeping air. Teo's basket line is right here: a tug, and he "
                                    "sends a clamp.")]),
]

# ── the promenade: the porthole and the ghost net; the first boots-off ──────────────────────────────────────────
NET_SNAG = HAZARD('net_warned',
                  [SAY("I push my helmet into the net to see if I'll fit through. The cords catch the rim, "
                       "and it's a long, slow minute working free. Not through it. It needs cutting.")],
                  'Fouled',
                  "You push into the net again. It takes your hose, then your arm, then your helmet, and the more you fight "
                  "the more it holds. A ghost net fishes on its own for years; today it caught a diver. Cut a net, "
                  "never swim through one.",
                  staging=lambda card: DIE_POSE('net', card, booted_only=False,
                                                lead=[SF('net_fouled'), *SFX('whoosh'), CUE('shake', seconds=0.5)]))
# In through the porthole: she rises until her helmet is in the opening and is gone, then comes out of the stair hall's
# own open porthole, set in its back wall, into the hall (owner, Dec 19 2026: "put a porthole, so that it's aligned
# with what you're entering from on the outside"; then: two portholes where neither made sense, keep one). The hall's
# dome was repainted as one open porthole in the back wall, the lit sea through it and its light across the panelling
# (build_rooms.py, edit_staircase_porthole). One way both ways: the same porthole
# brings her back out onto the deck. Afloat her helmet sits about 150 units above her feet point (ida_float's hose
# point, Dec 18 2026 redraw), so a feet point 150 below an opening's middle puts the helmet in it. Scored on arrival
# (inside_first).
PORTHOLE_IN = (482, 320)                    # the deck's open porthole: middle (482, 167)
HALL_PORTHOLE = (334, 352)                  # the hall's open porthole, its middle (staircase.webp, 960x720)
HALL_IN = (HALL_PORTHOLE[0], HALL_PORTHOLE[1] + 150)
# polish round 12 (in the route after the porthole she settled at (350, 620) with her helmet on the porthole's lower
# rim, where the hose clips on: the line ran from the rim to her helmet behind her and no hose showed at all): she
# settles out from the wall, facing the stair, so the hose shows down the wainscot and up to her back
HALL_LAND = (510, 650)                      # where she settles, above the hall's floor right of the porthole
# out through the hall's porthole: up to it, out onto the promenade, and down to the deck with the boots clipped on
HALL_OUT = [TRAVERSE([(HALL_IN[0], HALL_IN[1] + 50), HALL_IN], 1.2,
                     then=[VIEW('promenade', at=(470, 440), walk_in=False),
                           TRAVERSE([PORTHOLE_IN, (470, 440)], 1.6, facing='down',
                                    then=[SF('porthole_known'), *BOOTS_ON])])]
# Round 12 (the player): the route goes through the porthole six times, each a lift, a swim through and a settle.
# Once she has been through it both ways (`porthole_known`, set as she first settles back on the deck) each crossing is
# one quick dip to black that leaves her as the long one would: in the hall afloat at its landing, or on the deck
# below the porthole with her boots on. The long crossing is kept for the first time each way, when it teaches.
PROM_DECK = (470, 630)                      # the deck below the porthole, on the booted floor (y 618-674)
QUICK_IN = [IF([BOOTED], [SF('afloat'), SF('floated_once'), SET_CHAR(sprite_set='float'), *SFX('boots_off'), *BOOTS_DOWN]),
            *FADE([VIEW('staircase', at=HALL_LAND, walk_in=False), SET_CHAR(facing='right')], hold=0.35)]
QUICK_OUT = [*FADE([SF('afloat', 'false'), VIEW('promenade', at=PROM_DECK, walk_in=False),
                    SET_CHAR(sprite_set='idle', facing='down'), *SFX('boots_on')], hold=0.35)]
# booted at the hall porthole: she unclips and lifts to it (the first time she says why)
HALL_UNCLIP = [{'type': 'conditional_effect', 'when': [NF('porthole_said')],
                'then': [SF('porthole_said'), SAY("The porthole's my way out, but it's up the wall. I'd have to float up "
                                                  "to it. Boots off.")]},
               *UNCLIP_THEN(HALL_OUT)]
INTO_SHIP = [TRAVERSE([(482, 440), PORTHOLE_IN], 1.4,
                      then=[VIEW('staircase', at=HALL_LAND, walk_in=False),
                            TRAVERSE([HALL_IN, HALL_LAND], 1.8, facing='right')])]
NET_CORDS = (566, 168)                        # the net's cords right of the opening's middle, where her glove saws
NET_SPOT = grab_at(NET_CORDS, 'grab_float', 'left')
promenade_objs = [
    obj('porthole', 'Open porthole', 'An open porthole high in her side.', 436, 118, 92, 100, [
        I('look', SAY("An open porthole, high up, with its glass long gone. Wide enough for a diver, if the "
                      "diver came up to it. Somebody's ghost net is fouled across it."), [ST('ghost_net', 'default')]),
        I('look', SAY("The open porthole. My way inside.")),
        # one click, Move or Hand, once the net is cut (owner, Dec 19 2026: it used to want the boots off first,
        # then a second click): booted, she unclips them, lifts, and floats in
        I('hand', SAY(NEED_FLOAT), [BOOTED, ST('ghost_net', 'default')]),
        I('move', SAY(NEED_FLOAT), [BOOTED, ST('ghost_net', 'default')]),
        I('hand', QUICK_IN, [F('porthole_known'), ST('ghost_net', 'cut')]),
        I('move', QUICK_IN, [F('porthole_known'), ST('ghost_net', 'cut')]),
        I('hand', UNCLIP_THEN(INTO_SHIP), [BOOTED]),
        I('move', UNCLIP_THEN(INTO_SHIP), [BOOTED]),
        I('hand', NET_SNAG, [ST('ghost_net', 'default')]),
        I('move', NET_SNAG, [ST('ghost_net', 'default')]),
        I('hand', INTO_SHIP), I('move', INTO_SHIP),
    ], walk_to=(482, 440, 'up'), color=NAV_COLOR, look_range=False),
    # the net, as drawn (net_hung, build_overlays.py): draped over the opening; the porthole answers once it's cut
    obj('ghost_net', 'Ghost net', 'An old fishing net, fouled across the porthole.', 424, 93, 164, 152, [
        I('look', SAY("A drift net somebody lost years ago, still fishing on its own. It's caught on the porthole "
                      "rim and on the davit.")),
        I('hand', SAY(NEED_FLOAT), [BOOTED]),
        I('hand', SAY("Tarred cord, tough as wire. Not by hand.")),
        U('knife', SAY(NEED_FLOAT), [BOOTED]),
        # polish round 1 (only the net drifting off showed "I saw through the cords", and it drifted behind her):
        # afloat beside it she saws, her glove going out to the cords three times with a cut on each stroke (her
        # grab_float set, from where its hand lands on the net, NET_SPOT), and the net lets go on the last, drifting
        # off in front of her (net_drift on the front layer)
        U('knife', [{'type': 'play_pose', 'facing': 'left',
                     # polish round 2: the glide in, then the knife in her glove sawing (saw_float), a cut a stroke
                     'steps': [{'sprite_set': 'grab_float', 'seconds': 0.8},
                               {'sprite_set': 'saw_float', 'seconds': 0.9, 'sound': 'audio/cut.mp3'},
                               {'sprite_set': 'saw_float', 'seconds': 0.8, 'sound': 'audio/cut.mp3'},
                               {'sprite_set': 'saw_float', 'seconds': 1.0, 'at_frame': 3, 'sound': 'audio/cut.mp3',
                                'effects': [SS('ghost_net', 'cut'), SHOW('net_cleared'), SHOW('net_drift'),
                                            SCORE('net', 2),
                                            MOVE_OBJ('net_drift', [(700, 120), (1000, 60)], 5.0, hide_at_end=True,
                                                     fade_out=1.5)]}]},
                    SAY("I saw through the cords one by one. The net sags, lets go, and drifts off along the hull."
                        "")], [ST('ghost_net', 'default')]),
        U('knife', SAY("The net's gone. Nothing else here needs cutting.")),
    ], walk_to=(*NET_SPOT, 'left'), look_range=False, visible_when=[ST('ghost_net', 'default')]),
    # the painted net (hung to the right of the opening) is always covered by the edit; the net is drawn over the
    # opening instead, until it's cut and drifts off
    PATCH('net_cleared', 'Porthole', 'net_cleared', visible=True, layer='floor'),
    PATCH('net_hung', 'Ghost net', 'net_hung', visible=True, visible_when=[ST('ghost_net', 'default')]),
    PATCH('net_drift', 'Ghost net', 'net_drift', layer='front'),
    obj('davit', 'Lifeboat davit', 'A bent lifeboat davit.', 625, 175, 75, 380, [
        I('look', SAY("A davit, bent over by the sinking. Its lifeboat got away. Odile and her mother were in "
                      "one of the boats that did.")),
        I('hand', [SAY("I tuck myself in behind the davit's foot, in the dark of the hull, and hold my breath."),
                   {'type': 'start_hiding'}], [NEAR('sully')]),
        I('hand', SAY("Solid. You could hide a diver behind its foot.")),
    ], walk_to=(640, 520, 'up'), hiding_spot=True, look_range=False),
    obj('hull_tear', 'Dark gap', 'A dark gap where her hull plating has torn.', 700, 220, 110, 230, [
        I('look', SAY("A tear in the plating, black inside. Too narrow for me and my hose, but a good shadow.")),
        I('hand', [SAY("I back into the tear in the plating until the dark covers me."), {'type': 'start_hiding'}],
          [NEAR('sully')]),
        I('hand', SAY("Too narrow to get through. Deep enough to hide in.")),
    ], walk_to=(740, 520, 'up'), hiding_spot=True, look_range=False),
    exit_obj('promenade_to_bow', 'Toward the bow', 'Back along the hull to the bow.', (0, 300, 150, 400),
             (290, 640, 'left'), [VIEW('bow', at=(690, 596))], "Forward, to the bow.", blocked=OUT_BOOTS),
    exit_obj('promenade_to_funnel', 'Aft, to the funnel', 'Along the hull to the fallen funnel.',
             (810, 300, 150, 400), (760, 630, 'right'), [VIEW('funnel', at=(260, 625))],
             "Aft, where the funnel lies on the sand.", blocked=OUT_BOOTS),
]

# ── the funnel: the bell that calls Bartholomew out ─────────────────────────────────────────────────────────────
# he comes out of the funnel's dark (fading up inside its mouth, a stir of bubbles round him), swims toward us and
# away round the hull to the right, off the frame: never popping in or out
GROUPER_MOUTH = (708, 470)
# Round 11 (the director): the ring is struck on screen, side-on, the hammer up and down onto the funnel's flank
# (her own strike sets, the stern's), and the blow lands with the bell, a shake and rust shaken off the steel
# (`bell_rust`, read only by the room's particles, cleared again)
def FUNNEL_STRIKE(at_hit, words=()):
    # round 12 (the critic): a shake's default red edge read as damage to her; the ring is a pale flash with a small
    # shake in the bell's own cold white, and the rust comes off in bigger flakes
    hit = [CUE('shake', seconds=0.7, shake=1.5, color=[215, 235, 245]), SF('bell_rust'),
           DELAY(1.6, [SF('bell_rust', 'false')]), *at_hit]
    return [SET_CHAR(facing='right'),
            {'type': 'play_pose', 'steps': [{'sprite_set': 'strike_mid', 'seconds': 0.2},
                                            {'sprite_set': 'strike_up', 'seconds': 0.55},
                                            {'sprite_set': 'strike_hit', 'seconds': 0.8, 'sound': 'audio/funnel_bell.mp3',
                                             'effects': hit},
                                            {'sprite_set': 'strike_mid', 'seconds': 0.35}]},
            *words]


def _hammer_face():
    """The strike's blow frame: the hammer head's face (its rightmost pixel, upper half) as an offset from her feet."""
    import numpy as np
    from PIL import Image
    from advkit import anchors
    js = json.load(open(os.path.join(SCN, 'sprites', 'ida_strike_hit.json')))
    a = np.asarray(Image.open(os.path.join(SCN, 'sprites', 'ida_strike_hit.png')).convert('RGBA'))[..., 3] > 40
    ys, xs = np.nonzero(a[:js['frame_height'] // 2])
    x = xs.max()
    return anchors.grab_offset((x + 0.5, float(np.median(ys[xs == x])) + 0.5), js['frame_width'], js['frame_height'])


# Polish round 1 (the blow landed on the water in front of the funnel's flank): she stands so the hammer head's face
# meets the outer edge of the brass rim at the funnel's mouth, at the height of the blow (backgrounds/source/
# funnel_low.png: the rim's outer left edge, low pixel 308, rows 140-160)
FUNNEL_RIM = (616, 400)
FUNNEL_SPOT = (round(FUNNEL_RIM[0] - _hammer_face()[0]), round(FUNNEL_RIM[1] - _hammer_face()[1]))
GROUPER_MARK = lambda w: voicekit.marks(os.path.join(SCN, 'audio', 'voice'))('ida_72b599ef', w)   # marks in "And out of the funnel's mouth …"
RING_DEEDS = [SF('funnel_rung'), SCORE('funnel', 2), PHASE_TO('noon')]
RING_WORDS = [
        SEQ(BEAT(SAY("I swing the hammer into the funnel's side. It rings like a church bell, long and low, and "
                     "the whole reef goes still.")),
            # polish round 1 (he slid off behind the sponges within 2 s while the line still said he looks at her):
            # he noses out toward her and holds there through "He looks at me" (facing her), turns to the funnel on
            # its words, and on "He drifts off" rises up and over the hull top right, above the sponges (marks.json)
            BEAT(SHOW('grouper_out'), SF('grouper_stirs'),
                 MOVE_OBJ('grouper_out', [(686, 524)], 3.6, facing='left'),
                 DELAY(3.0, [SF('grouper_stirs', 'false')]),
                 SAY("And out of the funnel's mouth, slow as a barge, comes Bartholomew. He looks at me. He looks "
                     "at the funnel. He drifts off round the hull to find whoever rang."), after_voice=True, wait=0.6),
            BEAT(MOVE_OBJ('grouper_out', [(698, 516)], 0.8, facing='right',
                          then=[DELAY(round(GROUPER_MARK('He drifts off') - GROUPER_MARK('He looks at the funnel') - 0.8, 2),
                                      [MOVE_OBJ('grouper_out', [(790, 420), (900, 300), (1130, 210)], 5.5,
                                                facing='right', hide_at_end=True)])]),
                 at_voice=GROUPER_MARK('He looks at the funnel')),
            in_view=False)]
RING = FUNNEL_STRIKE(RING_DEEDS, RING_WORDS)
funnel_objs = [
    obj('funnel_obj', 'Funnel', 'The fallen funnel, lying on the sand.', 200, 260, 390, 300, [
        I('look', SAY("Her forward funnel, broken off at the deck and lying on the sand. "
                      "The reef has moved into it.")),
        I('hand', [*SFX('funnel_touch'), SAY("It rings faintly when I touch it. Thin steel, and fifty feet of echo.")]),
        U('hammer', SAY(NEED_BOOTS), [AFLOAT]),
        U('hammer', FUNNEL_STRIKE([], [SAY("BONNNG. Again it hums through the sand into my boots. Small fish scatter. "
                                           "Something big inside the ship must have heard that.")]), [F('funnel_rung')]),
        U('hammer', RING, [F('met_grouper')]),
        # before she has met him (the owner, Dec 22 2026: the early ring pointed nowhere): it still rings, and now it
        # says something big lives inside, so the player goes looking; the gate stays met_grouper
        U('hammer', FUNNEL_STRIKE([], [SAY("BONNNG. Fifty feet of steel, and every foot of it hums. Somewhere deep "
                                           "inside the ship, something big turns over in the dark.")])),
    ], walk_to=(*FUNNEL_SPOT, 'right'), look_range=False),
    obj('funnel_mouth', 'Funnel mouth', 'The open end of the funnel.', 590, 255, 210, 320, [
        I('hand', [SAY("I crawl into the funnel's mouth and lie still in the dark."), {'type': 'start_hiding'}],
          [NEAR('sully')]),
        I('look', SAY("Its open end, ringed with coral. A diver could hide in there.")),
        I('hand', SAY("Dark inside, and big enough to lie in.")),
    ], walk_to=(700, 640, 'up'), hiding_spot=True, look_range=False),
    prop('grouper_out', 'Bartholomew', *GROUPER_MOUTH, S('grouper', pass_through=True, fade_in=0.9), visible=False),
    obj('funnel_portholes', 'Portholes', 'A row of portholes along her side.', 140, 20, 620, 80, [
        I('look', SAY("A row of portholes along her side, every one a dark eye.")),
    ], look_range=False),
    exit_obj('funnel_to_promenade', 'Forward', 'Back along her side.', (0, 300, 128, 400),
             (250, 625, 'left'), [VIEW('promenade', at=(760, 630))], "Forward, along her side."),
    exit_obj('funnel_to_stern', 'Aft, to the stern', 'Along the hull to the stern.', (810, 300, 150, 400),
             (735, 620, 'right'), [VIEW('stern', at=(290, 640))], "Aft, to her stern and her screws."),
]

# ── the stern: the screws, the Corbetts' line, and at dusk their charge ─────────────────────────────────────────
# The climax staged beat by beat (round 7: the charge used to vanish and Sully stand pointing before the first line
# said he froze): what a beat says happens in that beat. STOP: he turns his helmet toward her hammer (`sully_turn`);
# W-H-O: his own hammer on the plates, still turned to her (`sully_tap`, each tap a frame with its sound); then, after "A long time,
# nothing", he stands and points up the line while the crate rises off her plates along the Corbetts' line and out of
# sight. Each deed is a beat at its mark in the recorded line (`at_voice`, audio/voice/marks.json: the pause before
# "He turns", "dot dash dash", "Then Sully lifts"), so it lands on its words, never before them. One list, used by
# both tapping widgets and Teo's counted try, so the three can't drift. Round 15 (the player walked off to the funnel
# and heard W-H-O, MARCHAND and the lift there): every line from STOP to "I'm coming up" is `lock_input`, so the
# sequence is a staged moment (engine.isLockedMoment) and a click that would walk her off is held until it is over.
# The deeds still ride the later beats (`in_view` false), so the stern is never left with the charge on her plates.
# polish round 2: the charge in his hands (drawn on sully_stern frame 6), hauled up out of them on the Corbetts' line;
# polish round 3: raised to the line in his lifted fist first (sully_stern frame 7, build_reactions.py: the crate's foot
# 78 game px over his feet, 19.5 px left of his centre), then hauled from there across onto the line and up it
CHARGE_RAISED = (601, 392)
CHARGE_UP = [(628, 330), (648, 190), (652, -80)]
SULLY_LOOK = ("Sully Corbett, on his knees at the charge with his glove on the wire. Whatever I say to him will have "
              "to go through iron.")
SULLY_TALK = ("Sully! Two helmets of copper between us. He turns his faceplate my way, and back to the charge. Iron "
              "carries; air doesn't.")
SULLY_HAND = ("I put a glove on his shoulder. He comes up off the charge and jabs a finger at it, then at me. Not "
              "with my hands, then.")
SULLY_HAMMER = "He turns his glass to the hammer. Not on him: on her plates, where he'll hear it."
SULLY_ITEM = "He turns his glass to look at it, and back to the charge. It's not what he's listening for."
MARK = voicekit.marks(os.path.join(SCN, 'audio', 'voice'))     # marks inside recorded lines (audio/voice/marks.json)
# Round 8: she faces Sully through it (side-on: with no mouth to move, a side facing keeps her turned to him). Round 9:
# she strikes her answer on the plating in Morse, on screen and side-on (her own `strike_*` sets, on her where she
# stands, booted at the stern only: afloat or anywhere else the beat is the sound and the line alone): each mark the
# blow held for its length with its tap, the hammer half-way between the marks of a letter and raised between letters
# (scripts/morse.py; audio/tap_name.mp3 is the same taps at the same unit, make_audio.py). Sully answers W-H-O the
# same way: `sully_tap` steps through his lifted and struck frames by a sequence built from the code, a sound on each
# struck frame, so his taps can't drift from his picture.
MORSE_UNIT = 0.1      # seconds a unit: make_audio.py's MORSE_UNIT


def strike_steps(word, unit=MORSE_UNIT, sets='strike_back'):
    """play_pose steps that strike `word` in Morse: lift the hammer, then each mark and gap in turn. Polish round 2:
    from behind at the stern (`strike_back_*`, she stands at STERN_STRIKE facing the plating), so every blow lands
    on iron."""
    up, mid, hit = (f'{sets}_{n}' for n in ('up', 'mid', 'hit'))
    steps = [{'sprite_set': mid, 'seconds': 0.15}, {'sprite_set': up, 'seconds': 0.25}]
    for kind, n in morse.timeline(word):
        if kind in ('dot', 'dash'):
            steps.append({'sprite_set': hit, 'seconds': round(n * unit, 3),
                          'sound': 'audio/tap_short.mp3' if kind == 'dot' else 'audio/tap_long.mp3'})
        else:
            steps.append({'sprite_set': mid if kind == 'gap' else up, 'seconds': round(n * unit, 3)})
    steps.append({'sprite_set': mid, 'seconds': 0.2})
    return steps


# Polish round 2 (the strikes hit open water: she stood at the shot line swinging side-on, the hull a sponge bed
# behind her): she stands on the floor's top edge under the plating left of the screws, facing it, so the back
# strike's hammer head (about 40 right of and 152 above her feet on its blow frame) lands on the riveted plating at
# about (510, 418), clear of the screws and the Corbetts' line (backgrounds/source/stern_low.png)
STERN_STRIKE = (470, 570)
TWO_TAPS = [SET_CHAR(facing='up'),
            {'type': 'play_pose', 'steps': [{'sprite_set': 'strike_back_mid', 'seconds': 0.2},
                                            {'sprite_set': 'strike_back_up', 'seconds': 0.4},
                                            {'sprite_set': 'strike_back_hit', 'seconds': 0.3, 'sound': 'audio/tap_short.mp3'},
                                            {'sprite_set': 'strike_back_mid', 'seconds': 0.25},
                                            {'sprite_set': 'strike_back_hit', 'seconds': 0.3, 'sound': 'audio/tap_short.mp3'},
                                            {'sprite_set': 'strike_back_mid', 'seconds': 0.3}]}]


SULLY_UNIT = 0.14     # his taps, a little slower than hers: W-H-O over "dot dash dash. Four dots. Three dashes."


def tap_sprite(word, unit=SULLY_UNIT):
    """sully_tap's sprite: frame 0 the hammer lifted, 1 struck for a dot, 2 (the same picture) struck for a dash, a
    frame a unit, played once and held lifted; frame_sounds sound each tap as its frame shows."""
    seq = [0]
    for kind, n in morse.timeline(word):
        seq += [{'dot': 1, 'dash': 2}.get(kind, 0)] * n
    seq.append(0)
    return S('sully_tap', pass_through=True, frame_rate=round(1 / unit, 3), loop=False, sequence=seq,
             frame_sounds={'1': 'audio/tap_short.mp3', '2': 'audio/tap_long.mp3'})


ANSWER = "I tap the only answer there is, letter by letter: M-A-R-C-H-A-N-D."


def after_answer(**first):
    """The beats after her answer: a long nothing, Sully lifting the charge off her plates and pointing up the line,
    Teo on the speaking line, her reply. `first` times the first beat: after her line's voice when it is a beat of the
    same sequence, or a pause after the strike when it is the strike's `then` (round 9: the next line waits for the
    strike to end, so a slow machine's longer pose never runs under Sully's beat)."""
    return [BEAT(SAY("A long time, nothing. Then Sully lifts the charge off her plates like something "
                     "asleep, and points up the line. Go on, girl.", lock=True), **first),
            # polish round 2 (a hard cut to him pointing while the charge flew off by itself): he stands, reaches up,
            # unhooks it (the crate gone off the plates, the lashings slack) and holds it like something asleep; on
            # "and points" he lets it go and points up the line while the Corbetts haul it up out of his hands
            BEAT(*REACTS('sully_charge', 'sully_stern', 'lift'), at_voice=MARK('ida_36a1737b', 'Then Sully lifts')),
            BEAT(HIDE('charge'), MOVE_OBJ('charge', [CHARGE_RAISED], seconds=0.1),
                 at_voice=round(MARK('ida_36a1737b', 'Then Sully lifts') + 1.5, 2)),
            # polish round 3: from 2.75 s the lift reaction holds it up to the line in his fist (frame 7); at 4.0 s
            # the prop takes over from exactly there and the Corbetts haul it off his raised hand, finger still up
            BEAT(HIDE('sully_charge'), SHOW('sully_point'), SHOW('charge'),
                 MOVE_OBJ('charge', CHARGE_UP, seconds=3.2, hide_at_end=True, fade_out=0.4),
                 at_voice=round(MARK('ida_36a1737b', 'Then Sully lifts') + 4.0, 2)),
            BEAT(TEO("Ida? The Corbetts are hauling their charge. What did you say to them?", lock=True),
                 after_voice=True, wait=1.0),
            BEAT(SAY("His name. Teo, I'm coming up. The shot line.", lock=True), after_voice=True, wait=0.6)]


MORSE_SEQ = [SF('charge_lifted'), SCORE('stop', 5),
             IF([INV('stern'), NF('afloat')], [SET_CHAR(facing='up')]),   # still at the plating she tapped STOP on
             SEQ(BEAT(SAY("STOP. Sully's hand freezes on the charge. He turns his helmet toward the sound.", lock=True)),
                 BEAT(HIDE('sully_charge'), SHOW('sully_turn'), at_voice=MARK('ida_2bf7ffe0', 'He turns')),
                 BEAT(SAY("Then his own hammer, on the plates: dot dash dash. Four dots. Three "
                          "dashes. W, H, O.", lock=True), after_voice=True, wait=0.8),
                 BEAT(HIDE('sully_turn'), SHOW('sully_tap'), at_voice=MARK('ida_bacad57d', 'dot dash dash')),
                 BEAT(HIDE('sully_tap'), SHOW('sully_charge'),
                      IF([INV('stern'), NF('afloat')],
                         # booted at the stern: she strikes it on the plating, and the rest follows the strike
                         [SET_CHAR(facing='up'),     # her face to the plating (polish round 2: from behind)
                          {'type': 'play_pose', 'steps': strike_steps('MARCHAND'),
                           'then': [SET_CHAR(facing='right'), SEQ(*after_answer(wait=2.5), in_view=False)]},
                          SAY(ANSWER, lock=True)],
                         # afloat or elsewhere: the taps alone, the rest after her line
                         [*SFX('tap_name'), SEQ(BEAT(SAY(ANSWER, lock=True)), *after_answer(after_voice=True, wait=2.0),
                                                in_view=False)]),
                      after_voice=True, wait=0.8),
                 in_view=False)]
# the warning shown on him (owner, Dec 21 2026): he comes up off the charge jabbing a finger as the line says, only
# while he kneels at it (in the climax his other pictures stand in)
# Polish round 1 (the shove overlapped the two figures with her standing idle, no glove on him): booted, she reaches
# her glove out to his shoulder (her grab_high set, from a spot where its hand lands there, SULLY_SPOT), and he comes
# up off the charge as it arrives; afloat the reaction plays alone
SULLY_SHOULDER = (617, 475)          # his near shoulder, kneeling at the charge (sully_stern frame 0, (15, 45))
SULLY_SPOT = grab_at(SULLY_SHOULDER, 'grab_high')
# polish round 9 ("I reach for the firing wire" landed her glove on his shoulder and held it there): at the charge her
# glove goes over his shoulder, above the back of his helmet, toward the wire on the crate beyond him, from a step
# nearer and a little further back
WIRE_REACH = (620, 440)
WIRE_SPOT = grab_at(WIRE_REACH, 'grab_high')
def sully_shove(reaction, after, then=None):
    """Her glove reaching for him or the wire while he comes up off the charge with his `reaction` frames."""
    return [IF([SHOWN('sully_charge')],
                  [IF([BOOTED],
                      [{'type': 'play_pose', 'facing': 'right',
                        'steps': [{'sprite_set': 'grab_high', 'seconds': 0.5},
                                  {'sprite_set': 'grab_high', 'seconds': 0.7,
                                   'effects': REACTS('sully_charge', 'sully_stern', reaction)},
                                  *after], **({'then': then} if then else {})}],
                      REACTS('sully_charge', 'sully_stern', reaction))])]


SULLY_SHOVE = sully_shove('shove', [{'sprite_set': 'idle', 'seconds': 0.3}])
# polish round 2 (the warning said a knock that spins her round over her standing idle): the knock lands on his
# frame at about 2.1 s, and her glove flies off it and she turns once on the spot (her own `spin` set, build_sprites.py)
# polish round 8 (it still read as a reach on his chest and a plain turn): he stays kneeling while her glove goes out
# past his shoulder, swats it at 2.0 s (build_reactions.py SULLY_KNOCK), and she is carried back a stride on her
# recoil (`knocked`) before turning round once at 8 fps (`spin`), then faces him again
SULLY_KNOCK = sully_shove('knock', [{'sprite_set': 'grab_high', 'seconds': 0.8}],
                          then=[TRAVERSE([WIRE_SPOT, (WIRE_SPOT[0] - 26, WIRE_SPOT[1])], 0.3, 'knocked', facing='right',
                                         then=[{'type': 'play_pose', 'facing': 'right', 'replay_speed': 1, 'steps': [
                                             {'sprite_set': 'spin', 'seconds': 1.0},
                                             {'sprite_set': 'idle', 'seconds': 0.3}]}])])
SULLY_TURN = [IF([SHOWN('sully_charge')], REACTS('sully_charge', 'sully_stern', 'turn'))]
CHARGE_GRAB = HAZARD('charge_warned',
                     [*SULLY_KNOCK, SAY("I reach for the firing wire. Sully knocks my glove away hard enough to spin me round, "
                          "and jabs a finger at the charge, then at me. Touch that, and we all go.")],
                     'A Second Sinking',
                     "You grab the firing wire to tear it out. Up top, the Corbetts feel the tug on their line and "
                     "take it for Sully's signal. The Marguerite sinks a second time, with company. You can't argue "
                     "with a charge: argue with the man beside it, in a language iron carries.",
                     staging=lambda card: DIE_POSE('blast', card, lead=[CUE('flash'), CUE('shake', seconds=1.2),
                                                                        *SFX('intro_crash')]))
# the knife on the wire (round 11, the critic): its own card, the blade sawing, not the glove grabbing
CHARGE_CUT = HAZARD('charge_warned',
                     [*SULLY_KNOCK, SAY("I reach for the firing wire. Sully knocks my glove away hard enough to spin me round, "
                          "and jabs a finger at the charge, then at me. Touch that, and we all go.")],
                     'A Second Sinking',
                     "You saw at the firing wire. The Corbetts feel the tug, take it for Sully's signal, and fire.",
                     staging=lambda card: DIE_POSE('blast', card, lead=[CUE('flash'), CUE('shake', seconds=1.2),
                                                                        *SFX('intro_crash')]))
# The stern after the climax (round 19: the hull still said "You could play it, if you had something to say."). New
# words in Ida's voice (batch v13, audio/voice/source/v13, attached by exact text from voices.json).
STERN_AFTER = {
    'hull_look': "Her counter, iron under the weed, and nothing lashed to it now. She's said all she needed to.",
    'hull_card': "Said, and heard. The card can ride home in my bag.",
    'sully_look': "Sully Corbett, pointing up the line. He's done arguing with iron.",
    'sully_talk': "No use shouting through copper. I lift my glove, and he points up the line again.",
    'sully_hand': "He points up the line, firmer. Go on, girl. I'm going.",
    'sully_item': "Not down here. Whatever I have for him can wait for the sunlight.",
    'lashings_look': "Where the charge sat under her screws: two loose lashings, and nothing in them now.",
    'lashings_hand': "Only rope left there. Sully carried the crate off her plates himself.",
    # round 20 (the critic and the designer): the line's Look still read out the permit after the charge had gone up
    # it (batch v14, one take)
    'corbett_look': "The Corbetts' shot line, with nothing on the end of it now. Mine waits at the reef.",
}
# Round 20 (the director and the designer: "he points up the line again" over one still picture, and Ida never moved
# for "I lift my glove"): Sully's sheet has a re-point and a firmer jab drawn in code (build_reactions.py
# sully_point_react), played on Talk and Hand, and Ida lifts her glove toward him on Talk (her own grab_high set, booted
# only: afloat she has no such frame and the line plays alone)
SULLY_POINT = 'sully_point_react' if REACT.get('sully_point_react') else 'sully_point'
# (polish round 2: grab_high read as a level point at his chest; her reach is both gloves raised over the helmet, boots
# planted since this round) (polish round 4: both arms up read as a surrender; one glove raised toward him, glove_up)
IDA_GLOVE_UP = [IF([NF('afloat')], [{'type': 'play_pose', 'steps': [{'sprite_set': 'glove_up', 'seconds': 1.4}]}])]
stern_objs = [
    obj('stern_hull', 'Stern plating', 'The hull plating by the screws.', 300, 60, 330, 380, [
        I('look', SAY("Her counter, plated in iron under the weed. The Corbetts' charge is lashed to it, "
                      "under the screws."), [PHASE('dusk'), NF('charge_lifted')]),
        # round 19 (the critic and the designer): once the charge is lifted her counter has had its say; "if you had
        # something to say" went stale after the climax. Captions until the owner's next batch (STERN_AFTER below).
        I('look', SAY(STERN_AFTER['hull_look']), [F('charge_lifted')]),
        I('look', SAY("Her counter, iron under the weed, ringing faintly when the swell knocks the rudder. You could play it, if you had something to say.")),
        U('hammer', SAY(NEED_BOOTS), [AFLOAT]),
        U('hammer', SAY("Morse. I know S-O-S and not much else. There must be a Morse card in the wireless "
                        "room."), [PHASE('dusk'), NF('charge_lifted'), NHAS('morse_card')]),
        U('hammer', [SF('morse_tried'), WIDGET('morse')], [PHASE('dusk'), NF('charge_lifted')]),
        U('hammer', [*TWO_TAPS, SAY("Two taps on her plates: all's well."), TEO("Heard you.")]),
        # The card held up opens the same message (no beat to keep: the keypad above). Only after three wrong
        # messages does Teo count her through it, a net for a player who keeps losing her place, never a way round
        # the puzzle.
        U('morse_card', [TEO("Slow, Ida. Card up to your glass, and I'll count you in. One letter at a time."),
                         SAY("Dot. Dot. Dot. Dash. Dash, dash, dash. Dot, dash, dash, dot. Slow as a funeral bell, "
                             "but every one of them true."), *MORSE_SEQ],
          [PHASE('dusk'), NF('charge_lifted'), F('morse_card_f3'), HAS('hammer')]),
        U('morse_card', [SF('morse_tried'), WIDGET('morse')], [PHASE('dusk'), NF('charge_lifted'), HAS('hammer')]),
        U('morse_card', SAY(STERN_AFTER['hull_card']), [F('charge_lifted')]),
        U('morse_card', SAY("I know the letters now. I need the hammer to say them."), [PHASE('dusk')]),
    ], walk_to=(*STERN_STRIKE, 'up'), look_range=False),
    obj('screws', 'Screws', 'The two bronze screws.', 515, 140, 305, 420, [
        I('look', SAY("Two bronze screws, each as tall as a cottage. They were still turning when she struck: "
                      "full ahead, whatever the log says.")),
        I('hand', [SAY("I squeeze in between the blades and the hull and go still."), {'type': 'start_hiding'}],
          [NEAR('sully')]),
        I('hand', SAY("Between the blades and the hull there's room for a diver to hide.")),
    ], walk_to=(640, 560, 'up'), hiding_spot=True, look_range=False),
    obj('corbett_line', "Corbetts' line", "The Corbetts' shot line.", 340, 0, 60, 520, [
        I('look', SAY(STERN_AFTER['corbett_look']), [F('charge_lifted')]),
        I('look', SAY("The Corbetts' shot line. Their permit says slack water, this evening. That's the tide "
                      "turning, a little before dusk.")),
        I('hand', SAY("Not my line, and not my business to cut it.")),
        U('knife', SAY("Cut a diver's line? That's murder in any language.")),
    ], look_range=False),
    obj('charge', 'Charge', "The Corbetts' charge, lashed under the screws.", 700, 470, 1, 1, [
        I('look', SAY("A crate of gelignite lashed under her screws, its firing wire running up the Corbetts' "
                      "line to their launch. Sully's hand is on it.")),
        I('hand', CHARGE_GRAB),
        U('knife', CHARGE_CUT),
        U('hammer', SAY("Not on the gelignite! On the hull plates beside it, where he'll hear.")),
    ], sprite=S('prop_charge', edge_ok=['left']), visible=False, walk_to=(*WIRE_SPOT, 'right'), look_range=False),
    # Sully at the charge answers too (Dec 21 2026): a Talk or an item turns his faceplate her way, a Hand shoves her
    # off as the charge's warning does, never a death (the charge keeps the danger)
    obj('sully_charge', 'Sully Corbett', 'Sully Corbett, kneeling at the charge.', 0, 0, 1, 1, [
        I('look', SAY(SULLY_LOOK)),
        I('talk', [*SULLY_TURN, SAY(SULLY_TALK)]),
        I('hand', [*SULLY_SHOVE, SAY(SULLY_HAND)]),
        U('hammer', [*SULLY_TURN, SAY(SULLY_HAMMER)]),
    ], sprite=S('sully_stern' if REACT.get('sully_stern') else 'sully_charge'), visible=False,
        walk_to=(*SULLY_SPOT, 'right'), look_range=False, talk_range=False,
        fallbacks={'use_item': SULLY_ITEM}),
    prop('sully_turn', 'Sully Corbett', 640, 600, S('sully_turn', pass_through=True), visible=False),
    prop('sully_tap', 'Sully Corbett', 640, 600, tap_sprite('WHO'), visible=False),
    # round 19: Sully pointing up the line after the climax answers too (he was a pass-through picture, so a click
    # on him fell through to the stale hull)
    obj('sully_point', 'Sully Corbett', 'Sully Corbett, pointing up the line.', 0, 0, 1, 1, [
        I('look', SAY(STERN_AFTER['sully_look'])),
        I('talk', [*IDA_GLOVE_UP, *REACTS('sully_point', SULLY_POINT, 'again'), SAY(STERN_AFTER['sully_talk'])]),
        I('hand', [*REACTS('sully_point', SULLY_POINT, 'jab'), SAY(STERN_AFTER['sully_hand'])]),
        # round 20 (the polish lead: at 560 her glove touched his arm): her spot a little farther off, and a Talk
        # walks her there first, so the glove she lifts is lifted at him, not from across the stern
    ], sprite=S(SULLY_POINT), visible=False, walk_to=(530, 600, 'right'), look_range=False, talk_range=60,
        fallbacks={'use_item': STERN_AFTER['sully_item']}),
    # where the charge was lashed, once it has gone up (round 19): a click there used to fall through to the screws
    obj('charge_lashings', 'Empty lashings', 'Where the charge was lashed.', 672, 430, 56, 48, [
        I('look', SAY(STERN_AFTER['lashings_look'])),
        I('hand', SAY(STERN_AFTER['lashings_hand'])),
    # round 20 (the polish lead): its own stand spot, clear of Sully (it shared his, and she stood in him)
    ], walk_to=(500, 600, 'right'), look_range=False, visible_when=[F('charge_lifted'), GONE('charge')]),
    # round 20 (the designer and the polish lead: "two loose lashings" over bare plating): the two slack rope ends
    # drawn in code where the crate sat (build_overlays.py), shown with the hotspot under them
    *([prop('lashings_slack', 'Empty lashings', 700, 478, S('lashings_slack', pass_through=True), layer='floor',
            visible_when=[F('charge_lifted'), GONE('charge')])] if have('sprites/lashings_slack.png') else []),
    exit_obj('stern_to_funnel', 'Forward', 'Back along the hull to the funnel.', (0, 300, 150, 400),
             (290, 640, 'left'), [VIEW('funnel', at=(735, 620))], "Forward, to the funnel."),
]
# The moray (owner, Dec 19 2026: "a little more danger here and there, similar to the crocodile thing"): a green
# moray lives in a crevice in the reef beside her rudder (build_sea_life.py draws the hole and the eel), breathing in
# and out where anyone can see it. The sand under it is its doorstep, a floor zone (`moray_door`): the first time she
# comes to rest there it lunges and snaps short of her helmet, and she steps back (the warning); the second time it
# takes her air hose. Nothing she needs is in the corner; Look says what it is first.
MORAY_AT = (862, 505)                       # its sheet's bottom-centre: the hole in the reef rock right of the rudder
MORAY_DOOR = [[735, 600], [860, 600], [860, 700], [735, 700]]
MORAY_BACK = (660, 640)
MORAY_WARN = [SF('moray_warned'), SF('moray_door', 'false'), HIDE('moray'), SHOW('moray_lunge'), *SFX('whoosh'),
              CUE('shake', seconds=0.4),
              SAY("Something green and as thick as my leg comes out of the reef at my faceplate, jaws wide, and stops "
                  "a hand short. A moray. I back off with my heart in my helmet."),
              TRAVERSE([MORAY_BACK], 0.8, from_here=True, facing='right',
                       then=[HIDE('moray_lunge'), SHOW('moray')])]
MORAY_DEATH = [SF('moray_struck'), HIDE('moray'), SHOW('moray_lunge'), SF('moray_bit'), *SFX('whoosh'),
               CUE('shake', seconds=0.8), *SFX('clang'),
               *DIE_POSE('recoil', DEATH('The Landlord',
                             "You walk back up to the moray's door. It has lived under that rudder since before you "
                             "were born, and it says so: one lunge, and your air hose is in two pieces. A moray's "
                             "hole is its house. Admire it from two body lengths off, and let it keep it."))]
# round 14 (the panel: "I brace my boots and lean" while she stood still): the spanner pose (POSED below) is held
# through the line, the iron jolting as each bolt gives, and the hatch swings in on "The hatch swings" (a mark in the
# recorded line, audio/voice/marks.json), so the picture keeps the words
HATCH_AT = voicekit.marks(os.path.join(SCN, 'audio', 'voice'))('ida_627b8ef7', 'The hatch')
# round 14 (the panel: "I lift a glove toward it" while she stood still): her glove goes out toward the hole, the eel
# snaps at it as the line says "snaps" (about 2 s in, ida_60d20293), and the glove comes back
_SNAP = [*REACTS('moray', 'moray_react', 'snap', fps=6), *SFX('whoosh')]
MORAY_REACH = IF([BOOTED],
                 [{'type': 'play_pose', 'facing': 'right',
                   'steps': [{'sprite_set': 'grab_high', 'seconds': 1.3},
                             {'sprite_set': 'grab_high', 'seconds': 0.5, 'effects': _SNAP},
                             {'sprite_set': 'idle', 'seconds': 0.4}]}],
                 [{'type': 'play_pose', 'facing': 'right',
                   'steps': [{'sprite_set': 'grab_float', 'seconds': 1.8, 'at_frame': 1, 'effects': _SNAP}]}])
stern_objs += [
    obj('moray', 'Moray eel', 'A moray eel in a hole in the reef.', MORAY_AT[0], MORAY_AT[1], 1, 1, [
        I('look', SAY("A moray, green as a bottle, in a hole in the reef by the rudder. It opens and shuts its mouth "
                      "at me, over and over: that's just how they breathe, Teo says. It's also how they bite."),
          [NF('moray_warned')]),
        I('look', SAY("The moray, back in its hole, opening and shutting that mouth. I know what's in it now.")),
        I('talk', [*REACTS('moray', 'moray_react', 'gape', fps=2),
                   SAY("Good afternoon, sir. It gapes at me. I'll take that as a no.")]),
        I('hand', [MORAY_REACH, SAY("I lift a glove toward it, and it snaps at the water between us, quick as a "
                                    "trap. Put my hand in front of that mouth? I'll admire it from here.")]),
        U('knife', SAY("Fight a moray on its own doorstep with Teo's father's knife? No.")),
        U('hammer', [*REACTS('moray', 'moray_react', 'duck'),
                     SAY("Knock on its door? It already knows I'm here.")]),
    ], sprite=S('moray_react' if REACT.get('moray_react') else 'moray', flip=True, edge_ok=['right']), walk_to=(MORAY_BACK[0], MORAY_BACK[1], 'right'),
        look_range=False, talk_range=False),
    prop('moray_lunge', 'Moray eel', MORAY_AT[0], MORAY_AT[1], S('moray_lunge', flip=True, pass_through=True),
         visible=False),
]

# ── the staircase: the hub inside ────────────────────────────────────────────────────────────────────────────────
# Up the ventilator: she rises until her helmet is in the shaft, and comes up out of the square hole in the wireless
# room's floor (its middle about (205, 655)), drifting clear of it; down again, the same backwards: into the hole,
# then down out of the ceiling's shaft into the stair hall (in boots she drops upright, afloat she floats).
# The helmet rides about 160-180 units above her feet point, so a feet point
# below the canvas puts the helmet in the floor hole: she rises out of it and
# sinks into it, and comes down the stair hall's shaft from inside the hatch.
# A traverse puts her on its first point, so each path starts at the stand spot
# she walked to (as snapped to the floor): a one-point path is a jump.
WIRELESS_HOLE, SHAFT_TOP = (205, 833), (485, 200)
WIRELESS_RISE = (140, 700)    # out of the hole's left half: her body (160 behind her feet point) left of the desk
# Polish round 5 (afloat she came up out of the hole to float under the wireless desk, and down the shaft to lie on
# the stair hall's bottom steps): afloat each rises (or sinks) on to its room's mid-water spot (build_floors.FLOAT_AT)
UP_SHAFT = [TRAVERSE([(485, 300), SHAFT_TOP], 2.0, then=[
    IF([BOOTED], [VIEW('wireless', at=(380, 640), walk_in=False), TRAVERSE([WIRELESS_HOLE, (380, 640)], 1.4)],
       [VIEW('wireless', at=FLOAT_AT['wireless'][:2], walk_in=False),
        # polish round 6: up the left wall clear of the desk's face, then over to her spot above the sets
        TRAVERSE([WIRELESS_HOLE, WIRELESS_RISE, (WIRELESS_RISE[0], FLOAT_AT['wireless'][1]), FLOAT_AT['wireless'][:2]],
                 3.0, facing='right')])])]
DOWN_SHAFT = [SF('hose_bridge', 'false'), TRAVERSE([(408, 640), WIRELESS_HOLE], 1.2,
                       then=[IF([BOOTED], [VIEW('staircase', at=(485, 650), walk_in=False),
                                           TRAVERSE([SHAFT_TOP, (485, 650)], 1.4, 'idle')],
                                [VIEW('staircase', at=FLOAT_AT['staircase'][:2], walk_in=False),
                                 TRAVERSE([SHAFT_TOP, FLOAT_AT['staircase'][:2]], 2.0, 'float', facing='right')])])]
MORSE_STOP = '/'.join(morse.CODE[c] for c in 'STOP')     # ...-/---/.--. as the keypad takes it
RAIL_AT = tuple(json.load(open(os.path.join(SCN, 'sprites', 'rail_fall.json')))['anchor'])
RAIL_FALLS = [SHOW('rail_gap'), SHOW('rail_fall'),
              MOVE_OBJ('rail_fall', [(RAIL_AT[0] - 10, RAIL_AT[1] + 160), (610, 640)], 0.7)]
# Round 12 (the designer): the warning is seen. Afloat she rises to the rail first (it hangs by the ceiling, out of
# reach of the floor), and the tug drops it a foot on screen (the painting's own rail, cut out by build_rail_fall.py,
# with its gap shown behind it), with a jolt and the clang; booted she tugs from below and it drops the same.
RAIL_TUG_UP = (640, 300)                    # afloat, just under the hanging rail (the afloat floor reaches y 266)
RAIL_DROP = [SHOW('rail_gap'), SHOW('rail_fall'), MOVE_OBJ('rail_fall', [(RAIL_AT[0], RAIL_AT[1] + 24)], 0.3),
             CUE('shake', seconds=0.5, shake=1.5, color=[170, 150, 110]), *SFX('clang')]
RAIL_WORDS = SAY("I give the rail a tug. It drops a foot with a shriek of brass, and a "
                 "cloud of silt comes down on my helmet. I let go and back off.")
RAIL_WARN = [IF([AFLOAT], [TRAVERSE([RAIL_TUG_UP], 1.2, from_here=True, facing='right',
                                    then=[*RAIL_DROP, RAIL_WORDS])],
                [*RAIL_DROP, RAIL_WORDS])]
STAIR_LOOK = ("The grand stair goes up to the landing and stops: the upper flight came down in the sinking. Its "
              "gilt rail hangs off the broken end by one bracket, groaning when the swell moves it. The shaft's the "
              "only way up now.")
staircase_objs = [
    obj('deck_plan', 'Deck plan', 'A framed deck plan of the ship.', 438, 220, 110, 108, [
        I('look', [CLOSE('closeup_deck_plan'), SF('read_plan')]),
        I('hand', SAY("Screwed to the panelling. I'd rather read it here.")),
    ], walk_to=(600, 640, 'up')),
    exit_obj('shaft', 'Shaft', 'A ventilation shaft in the ceiling.', (390, 0, 190, 130), (485, 300, 'up'),
             UP_SHAFT, "A square shaft in the ceiling, a ventilator going up toward the boat deck.",
             blocked=[([BOOTED], "It's straight up. I'd have to float. Boots off.")]),
    # (the first time, she says why as she unclips: the line the old porthole said to send her to the boots)
    # one click either way (round 7: four basket runs with two boots toggles each flattened the middle hour): booted,
    # she unclips and lifts to it; out on the promenade she clips them back on as she settles to the deck
    obj('hall_porthole', 'Open porthole', 'The open porthole I came in by.', 262, 244, 145, 216, [
        I('look', SAY("The porthole I came in by, its glass long gone, and the lit sea right outside it. That's the sea along "
                      "her side out there, and my hose going back through to Teo.")),
        I('move', QUICK_OUT, [F('porthole_known')]), I('hand', QUICK_OUT, [F('porthole_known')]),
        I('move', HALL_UNCLIP, [BOOTED]), I('hand', HALL_UNCLIP, [BOOTED]),
        I('move', HALL_OUT), I('hand', HALL_OUT),
    ], walk_to=(HALL_IN[0], HALL_IN[1] + 50, 'up'), color=NAV_COLOR, look_range=False),
    # the grand stair (the owner, Dec 21 2026: a gallery up by the ceiling with no stairs to it): the lower flight
    # climbs to a landing at the right, and the upper flight has come down; its gilt rail hangs off the broken landing
    # by one bracket (still Gilt Edge), and the shaft in the ceiling is the only way up
    obj('grand_stair', 'Grand staircase', 'The grand staircase, up to a broken landing.', 395, 360, 180, 228, [
        I('look', SAY(STAIR_LOOK)),
    ], walk_to=(490, 650, 'up'), look_range=False),
    obj('balustrade', 'Collapsed stair', 'The upper flight, collapsed, its gilt rail hanging.', 584, 60, 276, 250, [
        I('look', SAY(STAIR_LOOK)),
        I('hand', HAZARD('rail_warned', RAIL_WARN,
                         'Gilt Edge',
                         "You give the rail one more tug, to be sure. The last bracket lets go, and forty feet of "
                         "gilt brass comes down out of the gallery with half the ceiling behind it. Some things in "
                         "a wreck only hang on out of habit: when one groans, leave it be.",
                         # round 13 (the critic): the card says half the ceiling comes down behind the rail; the
                         # shake carries the ceiling's silt down over the whole frame, longer and heavier
                         staging=lambda card: DIE_POSE('shield', card, lead=[SF('rail_down'), *RAIL_FALLS, *SFX('clang'),
                                                                             CUE('shake', seconds=1.6, shake=3,
                                                                                 color=[150, 130, 95])]))),
    ], walk_to=(620, 650, 'up'), look_range=False),
    # round 10 (the director): the rail is seen to come down on her, cut from the painting (build_rail_fall.py)
    prop('rail_gap', 'Collapsed stair', *RAIL_AT, S('rail_gap', pass_through=True, filter='none'), visible=False,
         layer='floor'),   # a piece of the painting itself: never dimmed like a sprite
    prop('rail_fall', 'Gilt rail', *RAIL_AT, S('rail_fall', pass_through=True, filter='none'), visible=False,
         layer='front'),
    exit_obj('to_ballroom', 'Ballroom doors', 'Doors to the ballroom.', (40, 270, 90, 330), (180, 650, 'left'),
             [VIEW('ballroom', at=(300, 640))], "The ballroom doors, forward."),
    exit_obj('to_dining', 'Dining saloon', 'The doorway to the dining saloon.', (835, 270, 85, 330),
             (790, 650, 'right'), [VIEW('dining', at=(240, 620))], "Aft, the dining saloon."),
    exit_obj('to_music', 'Music salon', 'A panelled door to the music salon.', (680, 330, 85, 240),
             (720, 640, 'up'), [VIEW('music', at=(320, 650))], "A panelled door. 'Music Salon', in gilt."),
]

# ── the ballroom: Bartholomew, his roost and his hoard ──────────────────────────────────────────────────────────
SPOON_TOSS = [REM('spoon'), SF('spoon_tossed'), HIDE('grouper_roost'), SHOW('grouper_lunge'), *SFX('whoosh'),
              SEQ(BEAT(SAY("I flick the silver spoon out across the room, flashing as it turns.")),
                  BEAT(MOVE_OBJ('grouper_lunge', [(560, 520)], 0.9, facing='left'),
                       MOVE_OBJ('watch_fall', [(660, 645)], 1.6),
                       SAY("Bartholomew goes for it, fast as a fist. His hoard spills out of the crystals, and "
                           "something gold drops turning to the floor."), after_voice=True, wait=0.4),
                  BEAT(HIDE('watch_fall'), SHOW('watch'), after_voice=True), in_view=False)]
def REACH_TO(effects, facing='right'):
    """Her glove goes out (grab_high booted, grab_float afloat) and `effects` land as it arrives (polish round 1: "I
    push his flank" played with her glove a body length short and her arm at her side)."""
    return IF([BOOTED],
              [{'type': 'play_pose', 'facing': facing,
                'steps': [{'sprite_set': 'grab_high', 'seconds': 0.5},
                          {'sprite_set': 'grab_high', 'seconds': 0.8, 'effects': effects},
                          {'sprite_set': 'idle', 'seconds': 0.3}]}],
              [{'type': 'play_pose', 'facing': facing,
                'steps': [{'sprite_set': 'grab_float', 'seconds': 1.6, 'at_frame': 1, 'effects': effects}]}])


def GROUPER_BITE(warn, who='grouper', push=False):
    snap = REACTS(who, 'grouper_react', 'snap', fps=6)
    return HAZARD('grouper_warned', [REACH_TO(snap), SAY(warn)] if push else [*snap, SAY(warn)],
                  "Bartholomew Keeps It",
                  "He takes your glove, your arm and the rim of your helmet into a mouth like a coal chute, and settles "
                  "back to think it over. A grouper never lets go of a thing he's decided is his. Don't poke a fish "
                  "the size of a piano: make him curious, and let him leave on his own.",
                  image='backgrounds/death_grouper.webp',
                  staging=lambda card: DIE_POSE('yank', card, booted_only=False,
                                                lead=[*snap, SF('grouper_bit'), *SFX('grouper'), *SFX('whoosh'),
                                                      CUE('shake', seconds=0.8)]))


GROUPER_FLANK, GROUPER_FLANK_FLOAT = (575, 455), (565, 410)     # his belly under the gills; afloat a little higher
ballroom_objs = [
    obj('grouper', 'Bartholomew', 'A giant grouper, filling the forward doorway.', 0, 0, 1, 1, [
        I('look', [SF('met_grouper'),
                   SAY("A grouper the size of a piano, wedged in the forward doorway, the way to the cabins. He "
                       "looks at me the way a bishop looks at a choirboy.")]),
        I('talk', [SF('met_grouper'), *REACTS('grouper', 'grouper_react', 'gulp', fps=2),
                   SAY("Excuse me. He opens his mouth wide enough to fit my helmet, and "
                                          "closes it again.")]),
        I('hand', [SF('met_grouper'), *SFX('grouper'),
                   *GROUPER_BITE("I push his flank. It's like pushing a sofa. He snaps, an inch from my glove, and "
                                 "his gills flare wide as doors. That was a warning.", push=True)]),
        U('knife', [SF('met_grouper'), *GROUPER_BITE("He snaps at the blade, quick as a trap, and the knife "
                                                     "nearly goes with it. He's not afraid of my knife. I'm afraid "
                                                     "of his mouth.")]),
        U('hammer', [SF('met_grouper'), SAY("Hit a fish the size of a cow? I need him curious, not cross. "
                                            "Something that rings, outside.")]),
        U('spoon', [SF('met_grouper'), SAY("He eyes the spoon, but he's wedged tight in the doorway. "
                                           "He'd have to come out first.")]),
    ], sprite=S('grouper_react' if REACT.get('grouper_react') else 'grouper'), walk_to=(530, 620, 'right'),   # her glove on his flank (round 11: from his tail)
        look_range=False),
    obj('grouper_roost', 'Bartholomew', 'Bartholomew, settled in the great chandelier.', 0, 0, 1, 1, [
        I('look', SAY("Bartholomew, back from his walk, roosting in the great chandelier with his hoard round "
                      "him: anything that glitters, tucked in the crystals.")),
        I('talk', [*SFX('grouper'), *REACTS('grouper_roost', 'grouper_react', 'turn', fps=2),
                   SAY("He gulps at me, a sound like a boot pulled out of mud, and turns his "
                                         "back.")]),
        I('hand', [*SFX('grouper'), SAY(NEED_FLOAT)], [BOOTED]),
        I('hand', [*SFX('grouper'), *GROUPER_BITE("He snaps at my glove and misses by a finger. Not when he's "
                                                  "guarding his treasure.", who='grouper_roost')]),
        U('spoon', SPOON_TOSS),
    ], sprite=S('grouper_react' if REACT.get('grouper_react') else 'grouper'), visible=False, look_range=False),
    prop('grouper_lunge', 'Bartholomew', 790, 330, S('grouper_gape', pass_through=True), visible=False),
    # polish round 3: the chandelier's hanging crystals cut from the painting (build_overlays.py) and drawn in front,
    # so the grouper roosts among them instead of over every one
    PATCH('chandelier_drops', 'Chandelier', 'chandelier_drops', visible=True, layer='front'),
    prop('watch_fall', 'Gold watch', 850, 300, S('prop_pocket_watch', pass_through=True), visible=False),
    obj('watch', 'Gold watch', 'A gold pocket watch on the floor.', 0, 0, 1, 1, [
        I('look', SAY("A gold hunter watch, on the floor where Bartholomew dropped it.")),
        I('hand', [ADD('pocket_watch'), HIDE('watch'), SCORE('watch', 1, bonus=True), *KEEP_NOTE, *SFX('item_pickup'),
                   SAY("A gold hunter. Inside the lid: 'A.M., from his shipmates, 1899.' Anton's. It stopped at "
                       "eleven fifty-two.")]),
    ], sprite=S('prop_pocket_watch'), visible=False, walk_to=(650, 640, 'right'), look_range=False),
    obj('chandelier', 'Chandelier', 'A great crystal chandelier.', 650, 40, 290, 270, [
        I('look', SAY("The great chandelier, crusted with coral and still sparkling. Something big has made a "
                      "nest of it."), [SHOWN('grouper_roost')]),
        I('look', SAY("Bartholomew's hoard is gone from the chandelier: he'll be keeping what's left closer "
                      "to his chin."), [{'type': 'object_hidden', 'object': 'grouper_roost'}, F('funnel_rung')]),
        I('look', SAY("The great chandelier, crusted with coral and still sparkling. A fish could live in it.")),
    ], look_range=False),
    obj('mirrors', 'Mirrors', 'Tall gilt mirrors, propped against the wall.', 420, 345, 95, 170, [
        I('look', SAY("A gilt mirror, a little foxed. A brass-headed diver looks back at me, and I can't see her face either.")),
    ], look_range=False),
    # the second mirror, right of the doorway: the same answer (a look only, no state)
    obj('mirror_right', 'Mirrors', 'Tall gilt mirrors, propped against the wall.', 740, 345, 90, 185, [
        I('look', SAY("A gilt mirror, a little foxed. A brass-headed diver looks back at me, and I can't see her face either.")),
    ], look_range=False),
    exit_obj('to_cabin14', 'Forward doorway', 'The doorway to the forward cabins.', (560, 200, 130, 280),
             (620, 560, 'up'), [VIEW('cabin14', at=(240, 620))], "The forward doorway, the way to the cabins.",
             blocked=[([NF('funnel_rung')], "Bartholomew fills the doorway from frame to frame, and he isn't "
                                            "moving for me.")]),
    exit_obj('ballroom_to_staircase', 'Stair hall', 'Back to the stair hall.', (0, 600, 200, 120),
             (280, 660, 'left'), [VIEW('staircase', at=(200, 650))], "Back to the stair hall."),
]

# ── cabin 14: Pomme on the top bunk, Anton's photograph ─────────────────────────────────────────────────────────
cabin14_objs = [
    obj('bunk', 'Top bunk', 'The top bunk, high on the wall.', 390, 120, 385, 135, [
        I('look', SAY("The top bunk. Its blanket has rotted to lace, and in the fold of it sits a rag doll with "
                      "a red bow. Pomme. Twenty-one years she's waited."), [SHOWN('pomme_doll')]),
        I('look', SAY("The top bunk, empty now except for the lace of the blanket.")),
        I('hand', SAY(NEED_FLOAT), [BOOTED, SHOWN('pomme_doll')]),
        I('hand', [GRAB('grab_float', [ADD('pomme'), HIDE('pomme_doll'), SCORE('pomme_found', 3),
                                       *SFX('item_pickup')]),
                   SAY("I take her up as gently as I can. She's light as a sponge, and her button eyes are both "
                       "still on.")], [SHOWN('pomme_doll')]),
        I('hand', SAY("Nothing else up here but the blanket.")),
    ], walk_to=(*POMME_SPOT, 'right'), look_range=False),   # afloat, her reach on Pomme
    prop('pomme_doll', 'Pomme', 440, 210, S('prop_pomme', pass_through=True)),
    obj('anton_photo', 'Photograph', 'A framed photograph on the wall.', 262, 172, 78, 124, [
        I('look', SAY("A man in an engineer's uniform with a moustache like a broom. On the mount, in ink: "
                      "'A. Marchand, Chief Engineer, Marguerite, 1899.' Odile's father.")),
        I('hand', SAY("I'll leave him where his family hung him.")),
        U('photograph', SAY("The same door, the same panelling. Odile sat right there with her doll, and he took "
                            "the picture.")),
    ], walk_to=(260, 600, 'up')),
    obj('washstand', 'Washstand', 'A washstand with a cracked mirror.', 740, 130, 150, 490, [
        I('look', SAY("A washstand and a cracked mirror. A child's toothbrush still in the rack.")),
    ], look_range=False),
    exit_obj('cabin14_out', 'Cabin door', 'Back to the ballroom.', (25, 45, 135, 475), (190, 620, 'left'),
             [VIEW('ballroom', at=(620, 600))], "The cabin door, back to the ballroom."),
]

# ── the dining saloon: the spoon ────────────────────────────────────────────────────────────────────────────────
dining_objs = [
    obj('cutlery', 'Silver', 'Silver cutlery strewn on the floor.', 265, 547, 345, 120, [
        I('look', SAY("Silver, everywhere: forks, fish knives, a cake on a stand gone to stone. One spoon is "
                      "polished bright by the sand."), [NF('spoon_taken')]),
        I('look', SAY("Silver, everywhere, all of it dull now.")),
        I('hand', [ADD('spoon'), SF('spoon_taken'), *SFX('item_pickup'),
                   SAY("I take the bright spoon. Bellweather Line crest on the handle. Ladies ate ices "
                       "with this.")], [NF('spoon_taken')]),
        I('hand', SAY("I've taken the shiny one. The rest are black.")),
    ], walk_to=(420, 600, 'up')),
    obj('tables', 'Tables', 'Long tables, their chairs pushed in or fallen.', 160, 300, 595, 215, [
        I('look', SAY("Tables bolted to the floor, laid for a supper nobody finished. The chairs fell against "
                      "them when she struck.")),
    ], look_range=False),
    obj('dining_portholes', 'Portholes', 'Three portholes, green with light.', 265, 180, 430, 120, [
        I('look', SAY("Portholes, green as bottle glass. The sea looks in on dinner.")),
    ], look_range=False),
    exit_obj('dining_to_galley', 'Galley door', 'A heavy door, open on the galley.', (780, 110, 165, 400),
             (750, 560, 'right'), [VIEW('galley', at=(280, 500))], "The galley door, hanging open."),
    exit_obj('dining_to_staircase', 'Stair hall', 'Back to the stair hall.', (10, 70, 95, 410),
             # polish round 7 (she walked in from the right facing left, then flipped to the room's default right
             # with no turn): she arrives facing the way she walked in
             (210, 520, 'left'), [VIEW('staircase', at={'x': 780, 'y': 650, 'facing': 'left'})], "Back to the stair hall."),
]

# ── the galley: the lard, the biscuit tins, the hatch down ──────────────────────────────────────────────────────
# Down the provisions hatch and up again, played both ways (each arrival in the hold sets the checkpoint, event
# deep_checkpoint): she steps to the hatch's ladder and climbs down into it hand under hand (the rope set, its hands on
# the rail), then comes down the hold's ladder from the hatch at its head to its foot; going up, the same backwards,
# rising out of the galley's hatch and stepping off onto the boards.
GALLEY_RAIL = (590, 600)                     # the hatch ladder's head in galley.webp, her feet on its top rung
HOLD_TOP, HOLD_FOOT = (100, 170), (178, 590)  # the hold's ladder: her feet just under the hatch, then at its foot
HOLD_STEP = (500, 650)                        # off the ladder's foot, past the mail sacks and the crates, onto the
                                              # plates in front of the car (round 12: (300, 606) set her down beside
                                              # the scorpionfish's crate on every arrival)
GALLEY_STAND = (505, 615)                     # the hatch's stand spot on the boards (its walk_to, on the floor)
HATCH_DOWN = [TRAVERSE([GALLEY_STAND, GALLEY_RAIL], 0.9, 'walk', facing='right',
                       then=[TRAVERSE([GALLEY_RAIL, (GALLEY_RAIL[0], 830)], 1.6, 'rope', hide_at_end=True,
                                      then=[VIEW('hold', at=HOLD_STEP, walk_in=False),
                                            TRAVERSE([HOLD_TOP, HOLD_FOOT], 2.6, 'rope', facing='right',
                                                     then=[TRAVERSE([HOLD_FOOT, HOLD_STEP], 1.7, facing='right')])])])]
galley_objs = [
    obj('crock', 'Crock', 'A big stoneware crock.', 375, 395, 90, 145, [
        I('look', SAY("A stoneware crock, its lid still on. Inside, lard, kept cold and "
                      "white by the sea. Grease is grease.")),
        I('hand', [ADD('lard'), SF('lard_taken'), *SFX('item_pickup'),
                   SAY("I scoop out a fistful of lard and pack it in a mess tin from the rack. A cook's "
                       "crock: there's plenty left.")], [NHAS('lard'), NF('hatch_greased')]),
        I('hand', SAY("I have lard enough for now.")),
    ], walk_to=(420, 470, 'left')),
    obj('biscuit_tins', 'Biscuit tins', 'Biscuit tins on a shelf.', 660, 190, 150, 300, [
        I('look', SAY("Biscuit tins, the square kind with a lid that seals. Ships carried them by the thousand. "
                      "The sea gets into everything, but not always into those.")),
        I('hand', SAY("Full of a grey paste that used to be biscuits.")),
    ], look_range=False),
    obj('pans', 'Copper pans', 'Copper pans hanging in rows.', 375, 105, 290, 245, [
        I('look', SAY("Copper pans in rows, still hanging on their hooks, as bright as the day the cook "
                      "polished them.")),
    ], look_range=False),
    obj('range', 'Range', 'The galley range.', 475, 365, 185, 185, [
        I('look', SAY("The range. Its fire went out with a scream of steam, I expect. Cold now for twenty-one "
                      "years.")),
    ], look_range=False),
    obj('hatch', 'Provisions hatch', 'A hatch in the floor with a ladder down.', 545, 500, 215, 145, [
        I('look', [SF('need_lamp'), SAY("The provisions hatch, open, a ladder going down into the hold. Black as "
                                         "a coal hole. I'll want the lamp.")], [NHAS('lamp')]),
        I('look', SAY("The provisions hatch. My lamp shows the ladder going down into the hold.")),
        I('move', SAY(NEED_BOOTS.replace("every push just pushes me away", "I'd bob back up the ladder")),
          [AFLOAT]),
        I('hand', SAY(NEED_BOOTS.replace("every push just pushes me away", "I'd bob back up the ladder")),
          [AFLOAT]),
        I('move', [SF('need_lamp'), SAY("I can't go down there blind. Teo has the electric lamp: he'll send it "
                                        "down the basket at the bow.")], [NHAS('lamp')]),
        I('hand', [SF('need_lamp'), SAY("I can't go down there blind. Teo has the electric lamp: he'll send it "
                                        "down the basket at the bow.")], [NHAS('lamp')]),
        I('move', HATCH_DOWN), I('hand', HATCH_DOWN),
    ], walk_to=(GALLEY_STAND[0], GALLEY_STAND[1], 'right'), color=NAV_COLOR, look_range=False),
    exit_obj('galley_to_dining', 'Dining saloon', 'Back to the dining saloon.', (212, 115, 135, 395),
             (345, 585, 'left'), [VIEW('dining', at=(730, 560))], "Back to the dining saloon."),
]

# Into the purser's office from its left-hand arch: his desk fills the floor by the door, so she comes in through the
# arch and along the front of the desk (a played walk, below its base) to the open floor, never popping up mid-room.
# Afloat she swims in along the same front (round 13; she swam in over the desk before) (the owner, Dec 20 2026: "even if we swam into the room, like walks into
# the room and then starts swimming": the played walk named the `walk` set, so a floating Ida was drawn on foot until
# it ended). A scripted way in names no set unless only one mode can use it: she comes in as she is.
PURSER_IN = [VIEW('purser', at=(476, 620), walk_in=False),
             IF([BOOTED], [TRAVERSE([(70, 700), (330, 700), (476, 640)], 2.4, 'walk', facing='right')],
                # round 13 (the builder): afloat she came along the desk's front, but prone she hangs about 80 units
                # over her feet's point, so she swam through the wastebasket and the desk's drawers (polish round 3).
                # Now she swims in high through the arch, clear over the desk and its ledger (her whole figure above
                # the desk top), and comes down to the open water by the safe where the afloat arrival puts her
                [TRAVERSE([(40, 480), (170, 372), (420, 372), (483, 424)], 2.8, facing='right', route_facing='right')])]
# ── the music salon: the dictating machine ──────────────────────────────────────────────────────────────────────
music_objs = [
    obj('dictating', 'Dictating machine', "The purser's dictating machine.", 520, 240, 100, 125, [
        I('look', [CLOSE('closeup_tag'), SF('read_tag')]),
        I('hand', SAY("An Edison business phonograph: you speak into the horn and it cuts your words into a wax "
                      "cylinder. It won't work now, but the wax would keep.")),
    ], walk_to=(560, 580, 'up')),
    obj('cylinder_rack', 'Cylinder rack', 'A rack of wax cylinders in tubes.', 624, 277, 98, 80, [
        I('look', SAY("Wax cylinders in cardboard tubes, labelled in the purser's hand. All drowned and furred. "
                      "One tube is missing from the end of the row.")),
        I('hand', SAY("Swollen and soft. Wax and seawater don't keep company.")),
    ], walk_to=(610, 565, 'up')),
    obj('piano', 'Piano', 'A grand piano, its lid open.', 170, 110, 290, 380, [
        I('look', SAY("A Broadwood grand, lid up, as if somebody had just finished. Silt in the strings.")),
        I('hand', [*SFX('piano'), SAY("One key. It gives a dull, drowned plonk, and a sea worm leaves in a hurry.")]),
    ], walk_to=(480, 560, 'left'), look_range=False),
    exit_obj('music_to_purser', "Purser's office", "The doorway to the purser's office.", (745, 100, 155, 430),
             (630, 560, 'right'), PURSER_IN, "The purser's office, through there."),   # beside the fallen stool
    exit_obj('music_to_staircase', 'Stair hall', 'Back to the stair hall.', (0, 100, 150, 300),
             (300, 660, 'left'), [VIEW('staircase', at=(720, 650))], "Back to the stair hall."),
]

# ── the purser's office: the ledger, the safe ───────────────────────────────────────────────────────────────────
# polish round 1 (afloat over the open safe her body lay across its shelves, and the pouch came to her untouched):
# she takes from it from its left side, her glove in at the pouch's shelf (SAFE_REACH), standing or afloat
SAFE_REACH = (636, 392)
def SAFE_GRAB(deeds):
    return IF([BOOTED], [GRAB('grab_high', deeds)], [GRAB('grab_float', deeds)])


SAFE_OPEN = [SS('safe', 'open'), SHOW('safe_open'), SCORE('safe', 3), *SFX('safe_open')]
PAGE_TAKEN = [ADD('ledger_page'), SF('page_taken'), *SFX('paper')]
LEDGER_PAGE = (330, 392)                     # the ledger's right-hand page, the one torn out
# polish round 6 (the reach's first frame laid her helmet on the open book): 22 units higher, her glove still on the page
LEDGER_REACH = grab_at((LEDGER_PAGE[0], LEDGER_PAGE[1] - 22), 'grab_float', 'left')
# and she holds the reach, the page in her glove, for her line (7.2 s, ida_3ca90e7a) less the glide in: drifting back
# at once she rested with her glove on the desk's front corner while the line still played
# polish round 7 (after the glide back her outstretched swim arm still rested at the desk's edge with the line on
# screen: a caption stays half a second past its voice, and a replayed pose ran at twice the speed): held to the
# caption's end (7.2 - 0.6 + 0.5, and half a second spare: filmed, 7.1 let her drift back as it faded), and never
# hurried on a second try
LEDGER_HOLD = 7.6
TWO_SPOTS_LEDGER_FLOAT = (482, 560)          # her afloat spot (TWO_SPOTS['ledger']; on the water's edge as traced)
purser_objs = [
    obj('ledger', 'Ledger', "The purser's ledger, open on the desk.", 200, 344, 170, 103, [
        I('look', CLOSE('closeup_ledger')),
        # round 13 (the coordinator, from the words-picture lint): the page is seen to come away: she reaches over
        # the desk's end from its right (the desk is solid, the floor stops there) and the ledger's right-hand page is
        # torn out as her glove closes (ledger_torn, build_ledger.py)
        # Polish round 1 (afloat her glove closed on the water a desk's width right of the book): the water she can
        # float in stops at the desk's right end, so afloat she glides in over its corner until the reach lands on
        # the right-hand page (LEDGER_REACH), takes it, and glides back to her spot
        I('hand', [IF([BOOTED], [GRAB('grab_high', PAGE_TAKEN, 'left')],
                      [{'type': 'traverse', 'path': [list(LEDGER_REACH)], 'seconds': 0.6, 'sprite_set': 'swim',
                        'facing': 'left',
                        'then': [{'type': 'play_pose', 'facing': 'left', 'replay_speed': 1,
                                  'steps': [{'sprite_set': 'grab_float', 'seconds': LEDGER_HOLD, 'at_frame': 3,
                                             'effects': PAGE_TAKEN}],
                                  'then': [{'type': 'traverse', 'path': [list(TWO_SPOTS_LEDGER_FLOAT)],
                                            'seconds': 0.6, 'sprite_set': 'swim', 'facing': 'left'}]}]}]),
                   SAY("The page with the purser's note on it comes away in my glove, soft as felt. I fold it "
                       "into my bag.")], [NF('page_taken')]),
        I('hand', SAY("The rest is accounts: corkage, laundry, a gentleman's missing hat.")),
    ], walk_to=(468, 604, 'left')),
    PATCH('ledger_torn', 'Ledger', 'ledger_torn', visible=True, visible_when=[F('page_taken')]),
    obj('pigeonholes', 'Pigeonholes', 'Pigeonholes stuffed with pulp.', 125, 220, 200, 124, [
        I('look', SAY("Pigeonholes full of what used to be letters. The sea has read them all.")),
    ], look_range=False),
    obj('safe', 'Safe', "The purser's safe.", 555, 200, 255, 360, [
        I('look', SAY("Milner's patent safe, five brass dials. Inside are the purser's valuables, and whatever "
                      "the passengers gave him to keep. That's what the Corbetts want."), [ST('safe', 'default')]),
        I('look', SAY("The safe, open. Gold, which can stay; the envelope and the pouch were what mattered."),
          [ST('safe', 'open')]),
        I('hand', WIDGET('safe_lock'), [ST('safe', 'default')]),
        I('hand', SAY("Nothing more I want from it. The gold can stay for the fish."), [ST('safe', 'open')]),
        U('hammer', SAY("Milner made these to stop men with hammers. It would take dynamite. Which is the "
                        "Corbetts' plan.")),
        U('crowbar', SAY("Not a chance. It wants the combination, not a crowbar.")),
        U('ledger_page', WIDGET('safe_lock'), [ST('safe', 'default')]),
    ], walk_to=(640, 600, 'up')),
    obj('safe_open', 'Open safe', 'The open safe.', 0, 0, 1, 1, [
        I('look', SAY("Sovereigns in canvas bags, a lady's diamond bracelet, a purser's oilskin pouch and an "
                      "envelope marked 'Cabin 14'."), [NF('oilskin_taken')]),
        I('look', SAY("Gold, and a bracelet. They can stay.")),
        I('hand', [SAFE_GRAB([ADD('oilskin'), SF('oilskin_taken'), *SFX('item_pickup')]),
                   SAY("The purser's oilskin pouch: tarred silk, waterproof, the sort they used for ship's papers "
                       "in the boats. Dry inside. Bone dry.")], [NF('oilskin_taken')]),
        I('hand', [SAFE_GRAB([ADD('locket'), SF('locket_taken'), SCORE('locket', 1, bonus=True), *KEEP_NOTE,
                              *SFX('item_pickup')]),
                   SAY("The envelope for cabin 14 holds a silver locket. A photograph of a woman on one side, and "
                       "a curl of a child's hair on the other.")], [NF('locket_taken')]),
        I('hand', SAY("Gold, which can stay down here. It's paid for enough.")),
    ], sprite=S('safe_open', edge_ok=['top', 'left', 'right']), visible=False, walk_to=(640, 600, 'up'), look_range=False,
       # under her always (the owner, Dec 22 2026: afloat over the open safe she went behind it): sorted by its base
       # (y 579) it hid her whenever she floated higher; booted she is never behind it (the floor starts at y 606)
       layer='floor'),
    # polish round 2 (the pouch and the envelope stayed on their shelf once taken): each its own piece of the open
    # safe, drawn over it (after it, on the same floor layer) until her glove closes on it (build_overlays.py
    # safe_items(); the clicks stay with safe_open, so nothing a player does or the proof sees has changed)
    PATCH('safe_pouch', 'Oilskin pouch', 'safe_pouch', visible=True, layer='floor',
          visible_when=[ST('safe', 'open'), NF('oilskin_taken')]),
    PATCH('safe_envelope', 'Envelope', 'safe_envelope', visible=True, layer='floor',
          visible_when=[ST('safe', 'open'), NF('locket_taken')]),
    exit_obj('purser_to_music', 'Music salon', 'Back to the music salon.', (0, 40, 70, 520),
             # round 12 (the director): (630, 570) laid her prone across the gramophone's table; she comes back onto the
             # open boards below it, clear of the table and the piano, afloat or booted
             # (no walk in: from the door the only water at her height runs over the table; the room fades up on her)
             # round 13 (the builder): she leaves along the desk's front, below it, never across its top (afloat the
             # desk is cut out of her water, build_floors.py)
             (300, 684, 'left'), [VIEW('music', at=(600, 655), walk_in=False), SET_CHAR(facing='left')],
             "Back to the music salon."),
]

# ── the wireless room: the Morse card, the message spike ────────────────────────────────────────────────────────
wireless_objs = [
    obj('morse_chart', 'Morse card', 'A card pinned to the wall.', 92, 250, 64, 106, [
        I('look', CLOSE('closeup_morse')),
        I('hand', SAY(NEED_FLOAT), [BOOTED, NF('card_taken')]),
        I('hand', [ADD('morse_card'), SHOW('card_gone'), SF('card_taken'), *SFX('paper'),
                   SAY("The operator's Morse card, in a celluloid sleeve. It comes off its pin in one piece.")],
          [NF('card_taken')]),
    ], walk_to=(200, 400, 'left'), look_range=False,      # afloat, up beside it (the floor stops short of the shaft)
        visible_when=[NF('card_taken')]),
    # polish round 4 (the card's name stayed on the wall's hover after it was in her bag): once it is taken, the
    # pin it hung from (card_gone's pin, moved onto the card's top edge by build_overlays.py) answers in its place
    obj('morse_pin', 'Pin', 'The pin the Morse card hung from.', 112, 226, 44, 40, [
        I('look', SAY("Just the pin, now.")),
        I('hand', SAY("Just the pin, now.")),
    ], walk_to=(200, 400, 'left'), look_range=False, visible_when=[F('card_taken')]),
    PATCH('card_gone', 'Wall', 'card_gone', layer='floor'),
    obj('spike', 'Message spike', 'A spike of message forms.', 660, 280, 66, 210, [
        I('look', [CLOSE('closeup_spike'), SF('read_spike')]),
        I('hand', SAY("They'd crumble. I'll read them where they are.")),
    ], walk_to=(695, 612, 'up')),
    obj('marconi', 'Marconi set', 'The Marconi wireless set.', 250, 247, 350, 190, [
        I('look', SAY("A Marconi spark set. Its last message went out at eleven forty-one: CQD, Marguerite, "
                      "struck reef. Nobody came in time.")),
        I('hand', SAY("The key's seized. It had its say.")),
    ], walk_to=(560, 520, 'up'), look_range=False),
    exit_obj('down_shaft', 'Shaft down', 'The shaft, down to the stair hall.', (70, 600, 270, 105),
             (380, 640, 'left'), DOWN_SHAFT, "The shaft I came up, down to the stair hall."),
    exit_obj('to_bridge', 'Bridge', 'The doorway forward to the bridge.', (815, 80, 120, 520), (878, 690, 'right'),
             [SF('hose_bridge'), VIEW('bridge', at=(330, 640))], "Forward, the bridge."),   # round 11: on open boards, clear of the wheel
]

LOG_TAKEN = [ADD('log_page'), SF('log_taken'), SCORE('log_page', 1, bonus=True), *KEEP_NOTE, *SFX('paper')]
# afloat, booted (TWO_SPOTS). Round 18: afloat her glove goes to the book's near corner, so her helmet is left of
# the log book and below it, not over its corner
# polish round 8 (her stocking feet lay over the wheel's lower rim while the telegraph stood in front of her: two
# fixtures at one depth, drawn two ways): afloat 24 units right and 4 higher, her boots clear of the wheel's rim and
# pedestal, so only the telegraph (view.foreground) crosses her, and her glove still on the book's near half
# polish round 9 (the telegraph's column, drawn in front of her, still cut her in two at the waist): afloat she comes
# from the table's right, facing left, her glove on the book's middle and her body over the table's far end, wholly
# right of the column (the float column ends at x 658 down there)
LOG_SPOTS = ((650, 545, 'left'), (540, 538, 'right'))
# the engine telegraph's dial and column in the bridge painting (960x720), drawn in front of her afloat: she floats at
# mid-height between it and the windows (in boots she walks the boards in front of its foot)
TELEGRAPH_SHAPE = [[452, 232], [473, 222], [494, 232], [512, 262], [506, 296], [490, 314], [491, 462], [456, 462],
                   [456, 314], [440, 296], [434, 262]]
# the loose page in her glove on the grab's deed frame, one at each spot's hand (advkit.anchors: spot + hand offset)
LOG_PAGE_AT = {k: (round(LOG_SPOTS[i][0] + (GRAB_HAND[g][0] + 3) * (-1 if LOG_SPOTS[i][2] == 'left' else 1)),
                    round(LOG_SPOTS[i][1] + GRAB_HAND[g][1]) + 6)
               for k, i, g in (('float', 0, 'grab_float'), ('boot', 1, 'grab_high'))}
LOG_LINE = SAY("I ease the loose page out of the log. The ink is a different ink. The inquiry never looked.")
# ── the bridge: the telegraph, the log, the Master's door ───────────────────────────────────────────────────────
bridge_objs = [
    *[prop(f'log_page_held_{k}', 'The loose page', *LOG_PAGE_AT[k], S('log_page_held', pass_through=True),
           visible=False, layer='front') for k in ('float', 'boot')],
    obj('telegraph', 'Engine telegraph', 'The engine-order telegraph.', 430, 190, 100, 290, [
        I('look', [ZOOM({'x': 475, 'y': 260}, 2.2, 1.6), SF('saw_telegraph'),
                   SAY("The engine telegraph. The pointer is still hard over on FULL AHEAD. Not half. Full.")]),
        I('hand', SAY("Rusted solid where the captain left it.")),
    ], walk_to=(420, 620, 'right'), look_range=False),
    obj('log', 'Log book', 'The bridge log, on the chart table.', 540, 270, 120, 70, [
        I('look', CLOSE('closeup_log')),
        # round 16 (the panel: "I ease the loose page out" over a still figure): her glove goes to the page and it
        # comes away as it closes, like the purser's ledger (two spots: afloat over the table, booted at its foot)
        # Round 18 (the panel: the line came before the deed, and no page showed in her glove): the line is said on
        # the deed's frame, and the page shows in her glove (`log_page_held_*`, build_payoff.py)
        # polish round 6 (afloat she seemed to lie on the telegraph: its column crossed her waist): afloat the
        # telegraph's dial and column stand in front of her (TELEGRAPH_SHAPE, view.foreground), so she reaches from
        # behind it across to the table, and floats behind it as she says her line
        I('hand', [IF([BOOTED], [GRAB('grab_high', LOG_TAKEN + [LOG_LINE], held='log_page_held_boot')],
                      [GRAB('grab_float', LOG_TAKEN + [LOG_LINE], facing=LOG_SPOTS[0][2],
                            held='log_page_held_float')])], [NF('log_taken')]),
        I('hand', SAY("The rest of the log says what the inquiry said.")),
    ], walk_to=(600, 620, 'up')),
    obj('master_door', "Master's door", "A door with a brass plate.", 780, 50, 130, 420, [
        I('look', [CLOSE('closeup_door_plate'), SF('read_7')]),
        I('hand', SAY("Jammed shut. A bank of silt behind it, and a captain who isn't receiving.")),
        I('move', SAY("Jammed shut. A bank of silt behind it, and a captain who isn't receiving.")),
        U('crowbar', SAY("Whatever's in there, it isn't what Odile needs. I'll leave him be.")),
    ], walk_to=(780, 620, 'up')),
    obj('wheel', 'Wheel', "The ship's wheel.", 230, 230, 180, 210, [
        I('look', SAY("The wheel, hard over to port. Too late, by about a mile.")),
        I('hand', SAY("Hard over and stuck. It won't turn back.")),
    ], walk_to=(320, 620, 'up'), look_range=False),
    obj('bridge_windows', 'Windows', 'The bridge windows.', 190, 62, 560, 170, [
        I('look', SAY("The bridge windows, looking out at blue. That night they looked out at nothing.")),
    ], look_range=False),
    exit_obj('bridge_to_wireless', 'Wireless room', 'Back to the wireless room.', (25, 50, 110, 430),
             (150, 620, 'left'),
             # polish round 8: afloat she swims in from the door to the room's mid-water spot and turns to the sets,
             # as she comes up the shaft, so the hose runs one way on both arrivals (up the wall left of the receiver)
             [IF([BOOTED], [VIEW('wireless', at=(878, 690))],
                 [VIEW('wireless', at=(866, 400), walk_in=False),
                  # from where the door's arrival puts her (the arrival spots move it), so never a jump
                  TRAVERSE([FLOAT_AT['wireless'][:2]], 2.0, facing='left', from_here=True,
                           then=[{'type': 'set_character', 'facing': 'right'}])])],
             "Back to the wireless room."),
]

# ── the hold: the motor car's tool roll ─────────────────────────────────────────────────────────────────────────
hold_objs = [
    obj('motor_car', 'Motor car', 'A motor car, lashed in the hold.', 300, 220, 400, 360, [
        I('look', SAY("A Daimler, being shipped out to some planter on the island. It never got there. Its tool "
                      "roll is still strapped to the running board."), [NF('crowbar_taken')]),
        I('look', SAY("The Daimler, minus a crowbar.")),
        I('hand', [ADD('crowbar'), SF('crowbar_taken'), SCORE('crowbar', 1), *SFX('item_pickup'),
                   SAY("I unbuckle the tool roll. A tyre lever, flat and long: as good as a crowbar.")],
          [NF('crowbar_taken')]),
        I('hand', SAY("Nothing else in the roll but rust.")),
    ], walk_to=(560, 560, 'up')),
    # a scorpionfish on the top crate, as weedy as the crate (build_sea_life.py): Look tells, the first reach warns,
    # round 13 (the designer): the reach is shown, her glove out at the crate's corner as the fish flares, then
    # snatched back (SCORP_REACH; walk_to puts the glove there),
    # the second kills. Nothing is in the crates.
    obj('hold_crates', 'Crates', 'Cargo crates.', 262, 462, 116, 108, [
        I('look', SAY("Crates, stencilled SAINT ILSE. Tinned peaches, swollen fit to burst. On the top one sits a "
                      "lump of weedy rock that I'd swear just blinked."), [NF('scorpion_warned')]),
        I('look', SAY("Crates, stencilled SAINT ILSE, and on the top one a scorpionfish pretending to be a rock again. "
                      "It's very good at it.")),
        I('hand', HAZARD('scorpion_warned',
                         [SCORP_REACH, SAY("I reach for the top crate, and the weedy lump on its lid flares open like a fan: "
                              "spines up, mouth open, a scorpionfish that was a rock a moment ago. I snatch my glove "
                              "back with an inch to spare.")],
                         'Not a Rock',
                         "You reach for the crate again, and the weedy lump on its lid turns out to have opinions. "
                         "A scorpionfish's spines go through canvas like a sail needle, the pain folds you in two, "
                         "and nobody climbs a ladder like that. On a wreck, a rock with eyes is not a rock.",
                         staging=lambda card: DIE_POSE('sting', card, lead=[*REACTS('scorpionfish', 'scorpionfish_react', 'flare'), *SFX('whoosh'),
                                                                            CUE('red_pulse')]))),
        U('crowbar', SAY("Prise open a crate of swollen peaches, under a scorpionfish? Not for all the peaches in "
                         "Saint Ilse.")),
    ], walk_to=(SCORP_SPOT[0], SCORP_SPOT[1], 'left'), look_range=False),   # round 13: where her reaching glove
                                                        # meets the top crate's corner, facing it (SCORP_REACH)
    prop('scorpionfish', 'Scorpionfish', 322, 466, S('scorpionfish_react' if REACT.get('scorpionfish_react')
                                                     else 'scorpionfish', pass_through=True)),
    exit_obj('hold_ladder', 'Ladder', 'The ladder up to the galley.', (65, 45, 145, 545), (HOLD_STEP[0], HOLD_STEP[1], 'left'),
             [TRAVERSE([HOLD_STEP, HOLD_FOOT], 1.7, facing='left', then=[
              TRAVERSE([HOLD_FOOT, HOLD_TOP, (HOLD_TOP[0] - 20, -30)], 2.6, 'rope', facing='right', hide_at_end=True,
                       then=[VIEW('galley', at=GALLEY_STAND, walk_in=False),
                             TRAVERSE([(GALLEY_RAIL[0], 830), GALLEY_RAIL], 1.6, 'rope', facing='right',
                                      then=[TRAVERSE([GALLEY_RAIL, GALLEY_STAND], 0.9, facing='left')])])])],   # as she is: afloat she swims off the rail
             "The ladder, up to the galley."),
    exit_obj('hold_to_engine', 'Engine room', 'A doorway aft.', (765, 150, 150, 290), (745, 592, 'right'),
             [VIEW('engine', at=(220, 600))], "Aft, the engine room."),
]

# ── the engine room: the engineer's store, the boiler-room hatch ────────────────────────────────────────────────
HATCH = 'boiler_hatch'
engine_objs = [
    obj('store', "Engineer's store", 'A locked wire cage.', 450, 275, 320, 270, [
        I('look', SAY("The chief engineer's store: a wire cage with a padlock as big as my fist. Spares, "
                      "tools, and nobody's business but his."), [ST('store', 'default')]),
        I('look', SAY("The store, open.")),
        # the conger in his pipe ducks at the rattle (round 8: the tenant's job, a nudge that the key was hidden)
        I('hand', [SAY("Padlocked. Brass, and the key isn't on any hook in here."),
                   *REACTS('tenant_eel', 'tenant_eel', 'hand'),
                   *SFX('blub'), SAY("The conger ducks into his pipe at the rattle. Whoever kept that key kept it "
                                     "somewhere safer than a hook.")], [ST('store', 'default')]),
        U('store_key', [REM('store_key'), SS('store', 'open'), SHOW('store_open'), SHOW('spanner_hung'),
                        SCORE('store', 2), *SFX('unlock'),
                        SAY("The key from Pomme's seam turns as sweet as if he'd oiled it yesterday. Maybe he did. "
                            "Inside, among his spares, a big spanner, hung where he could find it in the dark.")],
          [ST('store', 'default')]),
        # the spanner hangs on the open door's mesh: she goes to it, booted or afloat, and takes it in her hand.
        # Polish round 1 (she walked to the cage's middle, then 200 units back left to the spanner): once the store
        # is open its stand spot IS the reach spot (`walk_to_variants` below), so the click walks her there once
        I('hand', [IF([BOOTED],
                      [GRAB('grab_high', [ADD('spanner'), SF('spanner_taken'), HIDE('spanner_hung'),
                                          *SFX('item_pickup')])],
                      [GRAB('grab_float', [ADD('spanner'), SF('spanner_taken'), HIDE('spanner_hung'),
                                           *SFX('item_pickup')])]),
                   SAY("The spanner. Two feet of forged steel, his initials stamped on the handle.")],
          [ST('store', 'open'), NF('spanner_taken')]),
        I('hand', SAY("Spare gauge glasses and a tin of tobacco. Nothing more I need.")),
    ], walk_to=(620, 560, 'up'),
        walk_to_variants=[{'when': [ST('store', 'open'), BOOTED],
                           'walk_to': {'x': SPANNER_SPOT[0], 'y': SPANNER_SPOT[1], 'facing': 'right'}},
                          {'when': [ST('store', 'open')],
                           'walk_to': {'x': SPANNER_FLOAT[0], 'y': SPANNER_FLOAT[1], 'facing': 'right'}}]),
    PATCH('store_open', 'Open store', 'store_open', layer='floor'),
    prop('spanner_hung', 'Spanner', *SPANNER_AT, S('prop_spanner', pass_through=True), visible=False),   # on the door's mesh
    obj('desk', "Engineer's desk", 'The engineer\'s roll-top desk.', 205, 380, 185, 187, [
        I('look', SAY("His desk. Logs of coal and water in a square hand, every page signed A.M. The last entry, "
                      "eleven thirty-five: 'Bridge rings full ahead in the passage. Refused. Overruled.'")),
        I('hand', SAY("I won't take his book. The inquiry should have read it.")),
    ], walk_to=(300, 560, 'up'), look_range=False),
    obj(HATCH, 'Round hatch', 'A round hatch, bolted shut.', 790, 240, 130, 320, [
        I('look', SAY("A round watertight hatch into the boiler room, bolted shut. The bolt heads are seized "
                      "solid with rust."), [ST(HATCH, 'default')]),
        I('look', SAY("Greased. The bolts drip lard and rust."), [ST(HATCH, 'greased')]),
        I('look', SAY("The hatch, open. Beyond it, the boiler room, where the fire lived.")),
        I('move', SAY("Bolted shut."), [ANY(ST(HATCH, 'default'), ST(HATCH, 'greased'))]),
        I('hand', SAY("I heave on a bolt with my bare hand. Nothing. Rusted solid."), [ST(HATCH, 'default')]),
        I('hand', SAY("The grease is in. Now something to turn them with."), [ST(HATCH, 'greased')]),
        U('lard', [REM('lard'), SS(HATCH, 'greased'), SF('hatch_greased'),
                   SAY("I work the lard into every thread, packing it round the bolt heads with my thumbs.")],
          [ST(HATCH, 'default')]),
        U('spanner', SAY(NEED_BOOTS), [AFLOAT, ST(HATCH, 'greased')]),
        U('spanner', SAY("The spanner slips on rust and my arms nearly come off. They want grease first."),
          [ST(HATCH, 'default')]),
        U('spanner', [SS(HATCH, 'open'), SHOW('hatch_open'), SCORE('hatch', 3), *SFX('hatch_open'),
                      SAY("I brace my boots and lean. The first bolt shrieks, gives, turns. Then the next, and the "
                          "next. The hatch swings in on the dark.")], [ST(HATCH, 'greased')]),
        I('move', [VIEW('boiler', at=(300, 640))]), I('hand', [VIEW('boiler', at=(300, 640))]),
    ], walk_to=(760, 560, 'right'), color=NAV_COLOR, look_range=False),
    PATCH('hatch_open', 'Open hatch', 'hatch_open', layer='floor'),
    exit_obj('engine_to_hold', 'Hold', 'The doorway forward to the hold.', (45, 180, 105, 360),
             (200, 560, 'left'), [VIEW('hold', at=(760, 600))], "Forward, the hold."),
]

# ── the boiler room: the air pocket, the grating, the tin ───────────────────────────────────────────────────────
TIN = 'tin_obj'
# The one way up into the trapped air (Dec 19 2026): an iron ladder between the boilers, up through the silver to the
# catwalk ledge, played on screen both ways (her climbing frame, hand over hand), and a small dry floor up there
# (walk_area_variants on `on_ledge`). The boots stay on in here: floating anywhere made the climb unreadable.
LADDER_FOOT, LADDER_HEAD, LEDGE_STEP = (490, 604), (490, 330), (530, 326)
ON_LEDGE, OFF_LEDGE = F('on_ledge'), NF('on_ledge')
# (the floor switches first, as the route starts: a route's end is kept to the floor in force)
CLIMB_UP = [SF('on_ledge'), TRAVERSE([LADDER_FOOT, LADDER_HEAD], 2.8, 'rope', facing='right',
                     then=[TRAVERSE([LADDER_HEAD, LEDGE_STEP], 0.5, 'rope', facing='right',
                                    then=[SET_CHAR(sprite_set='idle', facing='right'), *SFX('boots_on'),
                                          IF([NF('climbed_once')], [SF('climbed_once'),
                                             SAY("Up the ladder, out through the silver, and onto the ledge. My boots "
                                                 "ring on dry iron.")])])])]
CLIMB_DOWN = [TRAVERSE([LEDGE_STEP, LADDER_HEAD], 0.5, 'rope', facing='right',
                       then=[SF('on_ledge', 'false'),
                             TRAVERSE([LADDER_HEAD, LADDER_FOOT], 2.4, 'rope', facing='right',
                                      then=[SET_CHAR(sprite_set='idle', facing='down')])])]
# The payoff on her own body (round 15, the critic: she stood front-on, arms down, through the faceplate, the knife and
# the fold, with only the lid swap to show for it). scripts/build_payoff.py draws the frames in code from her kneel and
# her front idle: the kneel at the tin with the knife, the lid off, the cylinder up in her glove, the pouch flat,
# folded and tied (`ida_tin`, a prop a frame); standing with it held to her chest (`ida_press`); her glove up at the
# faceplate (`ida_faceplate`). Each step lasts to the next mark in the voiced line (audio/voice/marks.json), and the
# deed rides the step it is said on. The kneel stands 26 units right of her spot so its glove is over the tin; her
# spot stays clear of the tin so a click reaches it (round 14), and she steps in to the kneel and back out (polish
# round 1: the pose used to jump her 26 units right and back)
TIN_KNEEL_AT, TIN_SPOT, AIR_AT = (564, 326), (538, 326), (780, 326)
TIN_STAND_AT = TIN_KNEEL_AT                     # the standing press, where the kneel left her


def TIN_STEP_IN(effects):
    """A step in from her spot to the kneel, the payoff (`effects`), then a step back out once the pose is done."""
    pose = next(e for e in effects if e.get('type') == 'play_pose')
    pose['then'] = [*pose.get('then', []), TRAVERSE([TIN_SPOT], 0.4, facing='right')]
    return [TRAVERSE([TIN_KNEEL_AT], 0.4, facing='right', then=effects)]
TIN_POSES = ['tin_knife', 'tin_knife2', 'tin_open', 'tin_raised', 'tin_pouch', 'tin_fold', 'tin_tied',
             'tin_hold']   # ida_tin's frames
CUT_CLIP, FOLD_CLIP, AIR_CLIP = 'ida_afd8eaa3', 'ida_e4a822f1', 'ida_f90140e8'


def _span(clip, a, b=None, start=0.0):
    """Seconds from mark `a` (or `start`) to mark `b` in a voiced line."""
    t0 = MARK(clip, a) if a else start
    return round((MARK(clip, b) if b else t0) - (t0 if b else start), 2)


_lid = MARK(CUT_CLIP, 'lift the lid')
TIN_CUT_LEN = 12.4    # the cut line's take (audio/voice/ida_afd8eaa3.mp3, 12.67 s) to its last word
TIN_CUT = play_pose(steps=[
    pose_step('pose_tin_knife', round(_lid / 3, 2), sound='audio/cut.mp3'),
    pose_step('pose_tin_knife2', round(_lid / 3, 2)),
    pose_step('pose_tin_knife', round(_lid / 3, 2), sound='audio/cut.mp3'),
    # "and lift the lid": the tin opens on her hands
    pose_step('pose_tin_open', _span(CUT_CLIP, 'lift the lid', 'A wax cylinder'),
              effects=[SS(TIN, 'open'), SF('tin_open'), SHOW('tin_lid'), SCORE('tin', 3)]),
    # "A wax cylinder in a cotton sleeve, and a note": up in her glove, read at her knee
    pose_step('pose_tin_hold', _span(CUT_CLIP, 'A wax cylinder', 'He spoke it here')),
    # round 16 (the panel: it stayed at her knee while she said he spoke it here): "He spoke it here. In the dark,
    # with the water rising.": held up to her faceplate to the line's end
    # round 17 (the panel: a last step dropped it back into the tin for a beat): the pose ends on it held up
    pose_step('pose_tin_raised', round(TIN_CUT_LEN - MARK(CUT_CLIP, 'He spoke it here'), 2)),
])
TIN_FOLD = play_pose(steps=[
    # round 17: the wrap starts where the cut left it, up at her faceplate, then down into the pouch
    pose_step('pose_tin_raised', 0.6),
    pose_step('pose_tin_pouch', round(MARK(FOLD_CLIP, 'sleeve and note') - 0.6, 2)),
    # "sleeve and note and all": into the pouch, out of the tin
    pose_step('pose_tin_pouch', _span(FOLD_CLIP, 'sleeve and note', 'I fold the silk'), sound='audio/item_pickup.mp3',
              effects=[REM('oilskin'), SS(TIN, 'empty'), ADD('sealed_cylinder'),
                       SF('cylinder_sealed'), SCORE('sealed', 3)]),
    pose_step('pose_tin_fold', _span(FOLD_CLIP, 'I fold the silk', 'and tie it')),
    pose_step('pose_tin_tied', _span(FOLD_CLIP, 'and tie it', 'and hold it')),
    # "and hold it against my chest": up off her knees, held there
    pose_step('pose_tin_press', 2.2),
], then=[PHASE_TO('dusk')])
AIR_POSE = play_pose(steps=[
    pose_step('pose_air_breathe', MARK(AIR_CLIP, 'crack my faceplate')),
    pose_step('pose_air_crack', _span(AIR_CLIP, 'crack my faceplate', 'Old air')),        # the glass cracked open
    pose_step('pose_air_breathe', _span(AIR_CLIP, 'Old air', 'Three breaths')),
    pose_step('pose_air_breathe', _span(AIR_CLIP, 'Three breaths', 'close it again'), sound='audio/breath.mp3'),
    pose_step('pose_air_crack', 0.8),                                                     # and closed again
])
boiler_objs = [
    # the big boilers first: a box listed later takes the click, so the small things go after it
    obj('boilers', 'Boilers', 'Two great Scotch boilers.', 230, 140, 690, 400, [
        I('look', SAY("Two Scotch boilers, their round furnace doors shut. The "
                      "stokers died down here, or got out up the ladders. Sully got out. Somebody pulled him.")),
        I('hand', SAY("Cold iron. The fire's been out a long while.")),
    ], look_range=False),
    obj('air_pocket', 'Silver ceiling', 'The trapped air, shining like a silver ceiling.', 150, 335, 810, 40, [
        I('look', SAY("Air. A bubble of it, trapped up in the crown of the boiler room since 1901, shining like "
                      "mercury. Where the fire lived, and the sea couldn't reach.")),
        I('hand', SAY("The air's up above the water. The ladder goes up into it."), [OFF_LEDGE]),
        I('hand', [MADD('air', 3), SF('breathed'), AIR_POSE,
                   SAY("I come up through the silver into the dark and crack my faceplate. Old air, stale and "
                       "iron-tasting: the last breath the stokers left behind. Three breaths, and I close it again.")]),
    # polish round 4 (she arrived with her back to us, the breath pose stood facing us, and she popped back to her
    # back as it ended): she arrives facing us, so the breath is one front-on moment, said to camera (Ground Rule 27)
    ], look_range=False, walk_to=(780, 326, 'down')),
    obj('grating', 'Fallen grating', 'A grating fallen across the ledge above the water.', 419, 187, 220, 127, [
        I('look', SAY("A catwalk grating, fallen across the ledge between the boiler crowns, up in the dry. "
                      "Something square is wedged under it."), [ST('grating', 'default')]),
        I('look', SAY("The grating, levered off. The ledge is bare but for the tin.")),
        I('hand', SAY(NEED_LEDGE), [OFF_LEDGE]),
        I('hand', SAY("Too heavy to lift, and my fingers slip. It wants a lever under it, not hands."),
          [ST('grating', 'default')]),
        U('crowbar', SAY(NEED_LEDGE), [OFF_LEDGE]),
        U('crowbar', [SS('grating', 'off'), SHOW(TIN), SCORE('grating', 2), *SFX('clang'),
                      SAY("Up here in the dry I'm heavy again, and I can lean. The bar goes under, I lean, and "
                          "the grating lifts and tips. Under it, a biscuit tin, sealed with wax.")],
          [ST('grating', 'default')]),
    ], walk_to=(440, 326, 'right'), look_range=False),   # the pry pose stands on the ledge here
    obj(TIN, 'Biscuit tin', 'A square biscuit tin, sealed with wax.', 0, 0, 1, 1, [
        I('look', SAY("A biscuit tin from the galley, its lid sealed round with candle wax. Scratched in the lid "
                      "with a point: A.M. 11.50."), [ST(TIN, 'default')]),
        I('look', SAY("Inside, in a cotton sleeve: a wax cylinder, whole, and a note in pencil. 'For my "
                      "Odile.'"), [ST(TIN, 'open')]),
        I('look', SAY("The empty tin. I've kept the note with the cylinder.")),
        I('hand', SAY(NEED_LEDGE), [OFF_LEDGE]),
        I('hand', SAY("Wedged into the ledge, and sealed. The wax needs cutting."), [ST(TIN, 'default')]),
        I('hand', SAY("Wax kept dry this long would crack in seawater. I won't carry it down "
                      "through the water bare. It needs something waterproof."), [ST(TIN, 'open')]),
        U('knife', SAY(NEED_LEDGE), [OFF_LEDGE]),
        U('knife', TIN_STEP_IN([TIN_CUT,
                    SAY("I run the knife round the wax and lift the lid. A wax cylinder in a cotton sleeve, and a "
                        "note: 'For my Odile.' He spoke it here. In the dark, with the water rising.")]),
          [ST(TIN, 'default')]),
        U('oilskin', SAY(NEED_LEDGE), [OFF_LEDGE]),
        U('oilskin', TIN_STEP_IN([TIN_FOLD,
                      SAY("Into the oilskin, sleeve and note and all. I fold the silk three times and tie it, "
                          "and hold it against my chest.")]), [ST(TIN, 'open')]),
        U('oilskin', SAY("It's sealed in wax. Open it first, here in the dry."), [ST(TIN, 'default')]),
        # round 14 (play.cjs --mouse): at 570 her frame, her click box, lay over the whole tin, so a real click couldn't
    # reach it while she stood at it; at 538 her frame ends short of the tin's left edge (the `stand over` lint)
    ], sprite=S('prop_tin', edge_ok=['left']), visible=False, walk_to=(*TIN_SPOT, 'right'), look_range=False),
    prop('tin_lid', 'Open tin', 0, 0, S('prop_tin_open', pass_through=True), visible=False),
    # the ladder, listed after the boilers so it takes the click; its head is the way back down from the ledge
    obj('boiler_ladder', 'Up the ladder', 'An iron ladder up out of the water to the ledge.', 452, 282, 76, 310, [
        I('look', SAY("An iron ladder between the boilers, straight up through the silver to a catwalk ledge in "
                      "the dry.")),
        I('move', CLIMB_UP), I('hand', CLIMB_UP),
    ], walk_to=(LADDER_FOOT[0], LADDER_FOOT[1], 'up'), color=NAV_COLOR, look_range=False,
        visible_when=[OFF_LEDGE]),
    obj('ledge_down', 'Down into the water', 'The ladder, back down into the water.', 452, 240, 76, 110, [
        I('look', SAY("The ladder's head. Down it, back into the water.")),
        I('move', CLIMB_DOWN), I('hand', CLIMB_DOWN),
    ], walk_to=(LEDGE_STEP[0], LEDGE_STEP[1], 'left'), color=NAV_COLOR, look_range=False, visible_when=[ON_LEDGE]),
    exit_obj('boiler_to_engine', 'Hatch', 'The hatch back to the engine room.', (55, 170, 95, 335),
             (240, 620, 'left'), [VIEW('engine', at=(720, 600))], "The hatch, back to the engine room.",
             visible_when=[OFF_LEDGE]),
    # round 7: forward past the boilers' end, the stokehold (a scenic room, never on the way to the win)
    exit_obj('boiler_to_stokehold', 'Forward, to the stokehold', 'Forward past the boilers, to the stokehold.',
             (900, 130, 60, 450), (860, 650, 'right'), [VIEW('stokehold', at=(380, 600))],
             "Past the boilers' end, between the iron and the hull: forward to the stokehold, where the stokers "
             "worked.", visible_when=[OFF_LEDGE]),
]

# ── the stokehold: where Anton went back for the stokers, and Sully was pulled out (round 7) ────────────────────
# A scenic room off the boiler room (the panel: "the story's best thread has no place on the map"): the coal bunkers,
# the shovels in their rack, the speaking tube to the bridge, the furnace mouths. One optional find, Sully's cap badge
# in the spilled coal (a bonus keepsake): carried up, it gives him one more line in the finale and the card a part.
# Never on the way to the win; inside the deep, so a visit costs air.
stokehold_objs = [
    obj('bunkers', 'Coal bunkers', 'Iron coal-bunker doors.', 350, 285, 185, 135, [
        I('look', SAY("Coal bunkers. The stokers fed the fires from these, four hours on and eight off. One door's "
                      "sprung, and the coal has slid out across the plates.")),
        I('hand', SAY("Rusted shut, all but the sprung one. Coal doesn't rot. It'll be here when the iron's gone.")),
    ], look_range=False),
    # round 8: the chute the coal came down from the bunker deck (the edit that made the stokehold its own room)
    obj('coal_chute', 'Coal chute', 'A coal chute from the deck above.', 405, 110, 100, 175, [
        I('look', SAY("A coal chute, square iron, slanting down from the bunker deck to the bunkers. A few lumps are "
                      "still jammed in its mouth, waiting for a shovel since 1901.")),
        I('hand', SAY("Out of reach from the plates, and nothing in it I want but coal.")),
    ], look_range=False),
    obj('coal_heap', 'Spilled coal', 'Coal spilled from a sprung bunker.', 330, 420, 220, 140, [
        I('look', SAY("Coal in a black fan from the sprung door, and something small and bright at the edge of it."),
          [SHOWN('cap_badge_obj')]),
        I('look', SAY("Coal in a black fan from the sprung door. Somebody was shovelling it when the water came.")),
        I('hand', SAY("Soft with silt, and my glove still blacks on it, even down here.")),
    ], look_range=False, walk_to=(470, 600, 'up')),
    obj('shovels', 'Shovels', 'Coal shovels in a wooden rack.', 555, 290, 135, 230, [
        I('look', SAY("Four coal shovels in their rack, the handles worn pale by hands. Nobody stopped for a shovel "
                      "when the water came in.")),
        I('hand', SAY("I leave them racked. They belong to the men who used them.")),
    ], look_range=False, walk_to=(620, 598, 'up')),
    obj('speaking_tube', 'Speaking tube', 'A brass speaking tube from the bridge.', 690, 110, 50, 320, [
        I('look', SAY("A brass speaking tube, its whistle cap hanging open on its chain. The bridge blew down it and "
                      "the stokehold answered. Anton refused the captain's order on a tube like this one.")),
        I('talk', SAY("I put my faceplate to the mouthpiece. 'Bridge?' Only the sea answers, a long way up.")),
        I('hand', SAY("The cap swings on its chain and taps the brass. Nobody at the other end any more.")),
    ], look_range=False, walk_to=(715, 592, 'up')),
    obj('furnaces', 'Furnace doors', 'Two furnace doors hanging open.', 740, 320, 220, 270, [
        I('look', SAY("The furnace mouths, their doors hanging open, black inside. This is the room Anton went back "
                      "to. Sully was one of the boys in it.")),
        I('hand', SAY("Cold. It's been a long time since anyone needed a glove to touch these.")),
    ], look_range=False, walk_to=(800, 588, 'right')),
    obj('cap_badge_obj', 'Brass badge', 'A small brass cap badge in the coal.', 0, 0, 1, 1, [
        I('look', SAY("A little brass cap badge, a wreath round an anchor, half sunk in the coal. A boy's, by the "
                      "size of it.")),
        I('hand', [ADD('cap_badge'), HIDE('cap_badge_obj'), SCORE('cap_badge', 1, bonus=True), *KEEP_NOTE, *SFX('item_pickup'),
                   SAY("A cabin boy's cap badge. Scratched on the back with a nail: 'S. Corbett, 14'. He lost his "
                       "cap down here the night Anton pulled him out. I'll take it up.")]),
    ], sprite=S('prop_cap_badge'), walk_to=(500, 640, 'up'), look_range=False),
    exit_obj('stokehold_to_boiler', 'Back to the boiler room', 'The way back to the boiler room.', (50, 215, 100, 315),
             (370, 600, 'left'), [VIEW('boiler', at=(840, 640))], "The way back through the bulkhead door, to the "
             "boiler room and the ladder up into the air."),
]

# ── the ending: the launch at sunset ────────────────────────────────────────────────────────────────────────────
WIN_NARR_TEXT = ("And so the sea gave back the one thing worth salvaging: a good man's name. "
                 "Not a bad day's work, Ida Varga.")
# Ida's own line first (round 6: the card had no word from her). Round 17 (the panel: the island's Look, "Saint Ilse.
# Home, if a salvage launch has a home.", read as a fragment pasted onto the ending): one sentence of her own, its own
# take (batch v12); the island keeps the old one
IDA_WIN = "And Teo turns us for Saint Ilse, which is home, if a salvage launch has a home."
EPILOGUE = [
    {'text': IDA_WIN, **({'voice': VOICES[IDA_WIN]} if IDA_WIN in VOICES else {})},
    {'when': [HAS('pocket_watch')], 'text': "Odile wears her father's watch on a ribbon. She never winds it: it "
                                            "says eleven fifty-two, and that is the time she means."},
    {'when': [HAS('locket')], 'text': "The locket goes back round her mother's neck in the Port Ilse almshouse, "
                                      "after twenty-one years in the purser's safe."},
    {'when': [HAS('log_page')], 'text': "The loose page from the bridge log, in its different ink, is read into "
                                        "the record of the new inquiry."},
    {'when': [HAS('brass_button')], 'text': "The button off her father's jacket goes into the frame of his "
                                            "photograph, in the corner, where the glass was cracked."},
    {'when': [HAS('cap_badge')], 'text': "Sully Corbett pins a cabin boy's badge to his cap, and the Corbett "
                                         "Brothers never dive the Marguerite again."},
    # the platform narrator's closing line (Older Joe, who read the opening): its own line under her words, said last;
    # captioned until audio/voice/win_narr.mp3 is recorded (docs/voice/narrator_batch.json)
    {'text': WIN_NARR_TEXT, 'narrator': True,
     **({'voice': 'audio/voice/win_narr.mp3'} if have('audio/voice/win_narr.mp3') else {})},
]
WIN_CARD = WIN('Stayed on Purpose',                # Anton's words on the cylinder, not the game's own name
               "The inquiry was reopened in the spring and Anton Marchand's name was cleared. The Marguerite was "
               "never blasted; she is a protected reef now, and the grouper still lives in her ballroom.",
               # the finale's last moment, everyone at the Edison (build_win.py), else the empty deck
               image=next((f for f in ('backgrounds/win_card.webp', 'backgrounds/win.webp') if have(f)), None),
               celebrate=False, epilogue=EPILOGUE, voice_parts=True)
if WIN_CARD.get('image') is None:
    WIN_CARD.pop('image')
ANTON = lambda t, **kw: SAY(t, speaker='anton', style='radio', **kw)
import finale_spots as FS
ZOOM_IN = {'type': 'camera_zoom', 'focus': list(FS.FOCUS), 'zoom': FS.ZOOM, 'seconds': 2.4}
# The finale, staged (round 6: "the climax plays on an empty deck"): Ida stands bareheaded beside Odile (Teo has her
# helmet off: it sits on the bench), the camera eases in to 1.25 on the three of them, the Edison and the bench, Odile
# puts her hands to her mouth and Ida a hand to her breastplate on Anton's last words, and the Corbetts' launch drifts in
# from the right before Sully speaks, his cap coming off in his hands as he does.
FINALE = SEQ(
    BEAT(SAY("Up the line, into the gold. Teo unscrews my helmet, and the air smells of salt and evening.",
             lock=True), MSET('air', 10)),
    # round 15 (the critic): the untying is shown, the oilskin tied in her lap as the line starts, open on "and Teo
    # winds" (build_payoff.py's odile_untie)
    BEAT(SAY("Odile unties the oilskin, and Teo winds the cylinder onto his old Edison, slow as a clock in a "
             "sickroom.", lock=True), HIDE('odile_sunset'), SHOW('odile_untie_tied'), after_voice=True, wait=0.3),
    BEAT(HIDE('odile_untie_tied'), SHOW('odile_untie_open'), at_voice=MARK('ida_28608883', 'and Teo winds')),
    BEAT(ZOOM_IN, SF('cylinder_playing'), *SFX('crackle'), ANTON("This is Anton Marchand, chief engineer of the Marguerite. It is eleven forty-five. "
                                "We struck the Lantern Reef at full ahead.", lock=True), after_voice=True, wait=0.5),
    BEAT(ANTON("The captain rang full ahead into the passage for the Line's prize. I refused it on the speaking "
               "tube and he overruled me. Whatever the log says, write that down.", lock=True),
         after_voice=True, wait=0.6),
    BEAT(ANTON("I'm going back to the pumps. There are people in the stokehold. Tell my Odile I stayed on "
               "purpose. Tell her Pomme has a secret.", lock=True), after_voice=True, wait=0.6),
    # "Tell my Odile" (3.6 s into his clip): her hands go to her mouth, Ida's to her breastplate
    BEAT(HIDE('odile_untie_open'), SHOW('odile_listen'), HIDE('ida_sunset'), SHOW('ida_sunset_hand'), at_voice=3.6),
    BEAT(SF('cylinder_playing', 'false'), after_voice=True),          # his voice ends: the cylinder stops turning
    # the camera eases back out as the launch comes in, so Sully stands whole in the frame, clear of the item tab
    # (round 7: at 1.25 he stood at its right edge)
    BEAT(SHOW('sully_boat'), MOVE_OBJ('sully_boat', [FS.BOAT_AT], FS.BOAT_SECONDS),
         {'type': 'camera_zoom', 'focus': [480, 360], 'zoom': 1, 'seconds': 2.0}, wait=0.5),
    # round 15 (the critic): his cap coming off read as nothing at full frame: the camera pushes in on the launch as
    # the line starts, so the cap comes off big, and eases back out for Odile
    BEAT(SAY("The Corbetts' launch has drifted close. Sully takes off his cap.", lock=True),
         # round 16 (the panel: at 1.7 on the launch the frame's corner cut Ida's head in half): 1.5 and further
         # left, a medium shot with Ida whole to the waist in its corner, Teo at the Edison and the launch with Sully
         {'type': 'camera_zoom', 'focus': list(FS.CAP_FOCUS), 'zoom': FS.CAP_ZOOM, 'seconds': 2.2},
         wait=FS.BOAT_SECONDS - 1.0),
    BEAT(HIDE('sully_boat'), SHOW('sully_boat_cap'), SHOW('sea_moored_sunset'), at_voice=3.4),   # "takes off his cap"
    BEAT(SULLY("He pulled me out of the stokehold. I was fourteen. I never knew what he went back for.", lock=True),
         after_voice=True, wait=0.8),
    # the cap badge from the stokehold (a bonus keepsake, round 7): she holds it up, and he has one more line
    BEAT(IF([HAS('cap_badge')], [SAY("I hold up the badge from the stokehold. 'S. Corbett, 14.'", lock=True)]),
         after_voice=True, wait=0.3),
    BEAT(IF([HAS('cap_badge')], [SULLY("I lost that cap on the stokehold ladder, with his hand on my collar. Keep "
                                       "it a minute. Then I'll have it back.", lock=True)]),
         after_voice=True, wait=0.3),
    BEAT(ODILE("For you, Mr Corbett. And for the rest of them.", lock=True),
         {'type': 'camera_zoom', 'focus': [480, 360], 'zoom': 1, 'seconds': 1.4}, after_voice=True, wait=0.6),
    # polish round 1 (about 2.8 s of dead air: a second zoom to 1.0, a no-op, then 2.2 s more): the card comes
    # 0.7 s after Odile's last word
    BEAT(WIN_CARD, after_voice=True, wait=0.7), in_view=False)
# in_view=False: the staging rides later beats (Odile's hands, the launch coming in) and must play out; nothing can
# take her out of the room (every line locks input), and the last beat is the win card
ENDING_UP[1]['then'].append(FINALE)   # the finale plays as she comes up the line: one chain from the climb to the card
SUNSET = lambda name, **kw: S(name, pass_through=True, **kw)
IDA_SUNSET = 'sepia(0.45) saturate(1.55) brightness(0.84) hue-rotate(-14deg)'
SUNSET_BAND_AT = json.load(open(os.path.join(SCN, 'sprites', 'sea_band_sunset.json')))['anchor']
SUNSET_MOORED_AT = json.load(open(os.path.join(SCN, 'sprites', 'sea_moored_sunset.json')))['anchor']
sunset_objs = [prop('odile_sunset', 'Odile', *FS.ODILE, SUNSET('odile', speaker='odile', talk_overlay=ODILE_M)),
               prop('odile_listen', 'Odile', *FS.ODILE,
                    SUNSET('odile_listen', speaker='odile', talk_overlay=MOUTH('odile_listen', 3, 2, 3, [[13, 18]])),
                    visible=False),
               prop('odile_untie_tied', 'Odile', *FS.ODILE, SUNSET('odile_untie', frame_rate=1, sequence=[0]), visible=False),
               prop('odile_untie_open', 'Odile', *FS.ODILE, SUNSET('odile_untie', frame_rate=1, sequence=[1]), visible=False),
               # polish round 5 (her tan suit read cool grey-green against the orange light, where the win card's
               # still is graded warm): a warmer grade of her own than the room's sprite_filter
               prop('ida_sunset', 'Ida', *FS.IDA, SUNSET('ida_bare', filter=IDA_SUNSET)),   # bareheaded, her helmet on the bench
               prop('ida_sunset_hand', 'Ida', *FS.IDA, SUNSET('ida_bare_hand', filter=IDA_SUNSET), visible=False),
               prop('teo_sunset', 'Teo', *FS.TEO,   # at the Edison, his hands on the machine (round 7)
                    {**SUNSET('teo', flip=True, speaker='teo', talk_overlay=TEO_M), 'sequence': [0]}),
               # Anton's cylinder turning on the Edison while his voice plays (`cylinder_playing`, the FINALE's beats)
               {**prop('edison_cylinder', 'The Edison', *FS.CYLINDER, SUNSET('edison_cylinder')),
                'visible_when': [F('cylinder_playing')]},
               prop('sully_boat', "The Corbetts' launch", *FS.BOAT_FROM,
                    {**SUNSET('sully_boat', speaker='sully', talk_overlay=MOUTH('sully_boat', 2, 1, 2, [[102, 22]])),
                     'fade_in': 1.0}, visible=False),
               prop('sully_boat_cap', "The Corbetts' launch", *FS.BOAT_AT,
                    SUNSET('sully_boat_cap', speaker='sully', talk_overlay=MOUTH('sully_boat_cap', 2, 1, 2, [[102, 23]])),
                    visible=False),
               # the painting's own sea in front of the Corbetts' launch, so its hull sits IN the water (build_win.py).
               # Round 17 (the panel: the hull read as a cut-out on top of the sea): listed after the launch, since a
               # view she doesn't walk in draws its sprites in list order, so the band is drawn over the hull's foot
               prop('sea_band_sunset', 'The sea', *SUNSET_BAND_AT, SUNSET('sea_band_sunset', filter='none', edge_ok=['top', 'left', 'right', 'bottom'])),
               # round 18 (the panel: the launch at rest still read as a cut-out): the sea round her once she lies off
               # the rail (her hull's foot in the sea behind her, a broken reflection, gold glints at her bow;
               # build_win.py `moored`), fading in as Sully takes off his cap, when she is surely at rest
               prop('sea_moored_sunset', 'The sea', *SUNSET_MOORED_AT,
                    {**SUNSET('sea_moored_sunset', filter='none', edge_ok=['top', 'left', 'right', 'bottom']), 'fade_in': 1.0},
                    visible=False)]

# ── views ────────────────────────────────────────────────────────────────────────────────────────────────────────
def area(name, inset=(24, 14)):
    return floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds', 'floor_masks', f'{name}.png'), inset=inset)


def bubbles(region, count=6):
    return {'kind': 'drift', 'region': region, 'count': count, 'angle': -88, 'spread': 8, 'speed': 22, 'sway': 6,
            'period': [3, 6], 'size': [1, 2], 'opacity': 0.55, 'color': [220, 245, 255]}


def BURST(flag, region, silt=False):
    """A death's rush in the room (HAZARD burst=): bubbles boiling up, or silt pouring down, once `flag` is set."""
    if silt:
        return {'kind': 'drift', 'region': region, 'count': 60, 'angle': 92, 'spread': 20, 'speed': 70, 'sway': 4,
                'period': [1, 2], 'size': [1, 3], 'opacity': 0.8, 'color': [190, 170, 130], 'when': [F(flag)]}
    return {'kind': 'drift', 'region': region, 'count': 50, 'angle': -88, 'spread': 18, 'speed': 110, 'sway': 8,
            'period': [1, 2], 'size': [1, 3], 'opacity': 0.9, 'color': [230, 250, 255], 'when': [F(flag)]}


def motes(region, count=10, color=(200, 240, 235), opacity=0.35):
    return {'kind': 'drift', 'region': region, 'count': count, 'angle': 80, 'spread': 40, 'speed': 4, 'sway': 5,
            'period': [6, 11], 'size': [1, 2], 'opacity': opacity, 'color': list(color)}


def twinkle(region, count=8, color=(255, 255, 240), threshold=170):
    return {'kind': 'twinkle', 'region': region, 'anchor': 'bright', 'threshold': threshold, 'count': count,
            'color': list(color), 'opacity': 0.75}


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _edge_dist(poly, x, y):
    best = 1e9
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, ((x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2) ** 0.5)
    return best


HOSE = (30, 32, 34)
# polish round 11 (the launch's hose was the deep rooms' near-black beside Teo's painted grey coil, so it read as a
# second hose): topside the line is the painted coil's own mid grey (launch.webp, the coil's body; its black outline
# and lit edge are drawn by the engine on the game grid, engine/pixelTether.ts)
HOSE_TOPSIDE = {'launch': (90, 94, 97)}
# Where the air hose comes into each room (owner, Dec 19 2026: "the air pipe always needs to be coming essentially from
# that porthole that we entered the ship in from, unless there's a different entrance"). The rooms make a tree from the
# shot line (outside) and from the stair hall's porthole (inside): each room has one way back toward where she came
# in, so her hose always trails through that opening, whichever door she last used: down the shot line at the reef
# and the bow, from forward along the hull outside, from the porthole in the stair hall, and through the doorway, hatch
# or shaft back toward the hall everywhere else. (960x720: the middle of the opening, about chest height.)
HOSE_FROM = {
    # first-room panel (Dec 27 2026: Teo is the man on the pump, but nothing reached her helmet on deck): the coil's
    # free end by the pump crate, lying along the planks to her feet and up to the helmet (HOSE_VIA, `rest`)
    'launch': (318, 684),
    'descent': (490, 0),        # down beside the shot line
    # round 15 (the director): on the sand rooms it came in at helmet height across the hull (and the promenade's
    # lifebuoy): now it comes in along the sand at the frame's foot and rises at her side (HOSE_VIA, `rest`)
    'bow': (0, 668),            # from the reef at the left, where she walked in along the line's hose
    'promenade': (0, 668),      # from the bow, forward along the hull
    'funnel': (0, 668),         # from the promenade
    'stern': (0, 668),          # from the funnel
    'staircase': (HALL_PORTHOLE[0], 436),   # over the porthole's lower brass rim, never out of its glass (round 13)
    'ballroom': (40, 690),      # from the stair hall, behind the camera on the left
    'cabin14': (96, 446),       # the cabin door's foot, from the ballroom (polish round 10: was its middle, 470;
                                # polish round 11: at (95, 525) its cut end lay on the boards outside the doorway's
                                # dark, in front of the hatbox: now inside the dark, so it comes in through the door;
                                # polish round 13: at (90, 485) its drawn tip still showed on the threshold's boards,
                                # so it starts higher in the dark and its dark stretch (HOSE_FROM_DARK) ends inside it)
    'dining': (55, 482),        # the doorway's foot, from the stair hall: under the tables, never across them
    'galley': (280, 500),       # the arch's foot, from the dining saloon
    'music': (0, 470),          # the left edge's floor, from the stair hall (polish round 10: at (70, 402), the
                                # music stand's top, it looped up over the stand)
    'purser': (25, 600),        # the arch's foot, from the music salon: along the boards in front of the desk
    'wireless': (215, 655),     # up out of the shaft's hole in the floor
    'bridge': (35, 482),        # the door's foot, from the wireless room: under the wheel, never across it
    'hold': (128, 20),          # from the galley's hatch at the ladder's head (round 12: it came out of the plates
                                # mid-floor, a hook with nothing above it); down the ladder by HOSE_VIA, never across the car
    'engine': (108, 520),       # the doorway's foot, from the hold: along the floor in front of the desk and cage
                                # (polish round 12: at (100, 545) its cut end lay on the toolbox, outside the dark)
    'boiler': (100, 512),       # the round hatch's lower lip, from the engine room: down to the floor, under the
    'stokehold': (110, 525),    # the bulkhead doorway's sill, from the boiler room: along the floor
}                               # catwalk railing and round the ladder's foot
# Round 7: in the deep rooms the hose lies on the floor (tether `via` and `rest`): off the ladder's foot or the door's
# sill down to the front of the floor, in front of the crates, the desk and the cage, along the boards to under her and
# up her back; in the boiler room, up the ladder with her while she is on the ledge (a `via` point with `when`).
HOSE_VIA = {
    'launch': [{'at': list(LADDER_GAP_HOSE), 'when': [F('over_side')]}],   # straight off the coil's end onto the
                                # planks (rest); going over the side, to the gap in the bulwark (LADDER_GAP_HOSE)
    'hold': [(150, 200), (180, 400), (206, 588), (300, 640)],   # down the ladder's right rail to its foot, then past
                                # the mail sacks along the plates (round 12)
    # polish round 12 (it started on the toolbox, ran ruled past the oil can and turned a right angle at her heel):
    # out of the dark behind the toolbox's lid, slack along the floor behind the oil can, the corner at her heel
    # rounded (engine/tetherPath.ts filletPoints)
    'engine': [(150, 580), (214, 664)],
    # polish round 3 (up on the ledge the line shot up past the lip and doubled back in an S: the smooth curve through
    # a long climb then a sharp turn onto the deck overshoots): a point just under the lip as well as the lip, so the
    # turn from the ladder onto the deck is short and the line goes on to the boards behind her (rest)
    # polish round 5 (an S-kink was left at the lip by her boots: the line came up to a point under the deck's edge and
    # the curve dipped below the boards to reach her): over the lip and along the deck's top to her heels, where the
    # floor corner (rest) sits behind her boots
    # polish round 6 (it ran along the deck's front face at 326, her feet line, and sagged to the waterline before
    # rising to her): onto the boards' top at 314, and the floor corner leaves along the rise (tetherPath liftPoint);
    # the point at 606 went (at the tin, a step right of the ladder, the line ran on past her boots to it and back)
    # polish round 13 (the riser climbed plumb over the ladder's rungs, between its rails at 457-512): up beside the
    # ladder's left rail instead, then over the lip onto the deck
    'boiler': [(255, 668), {'at': [446, 604], 'when': [F('on_ledge')]}, {'at': [446, 352], 'when': [F('on_ledge')]},
               {'at': [458, 316], 'when': [F('on_ledge')]}, {'at': [496, 314], 'when': [F('on_ledge')]}],
    'stokehold': [(360, 600)],
    'bow': [(330, 676)], 'promenade': [(240, 676)], 'funnel': [(200, 676)], 'stern': [(240, 676)],
}
# Round 6: a hose drawn from a doorway's middle cut across the desk, the cage door and the catwalk railing. Where it
# comes in at a door's foot it is given more slack, so it lies along the floor in front of the furniture and rises
# only to her helmet.
# Polish round 4: afloat inside, the hose came straight from the doorway to her in mid-water, strung like a
# clothesline over the stair hall's banister, across the piano's keys and over the dining tables. Inside, afloat, it
# comes down to the boards under her (tether `rest_floor`, this y, 960x720: about the middle of the room's clear floor)
# and rises to the back of her helmet; HOSE_IN_VIA lays it from the opening down to that floor first.
HOSE_REST_FLOOR = {'staircase': 664, 'ballroom': 650, 'cabin14': 630, 'dining': 612, 'galley': 650, 'music': 640,
                   'purser': 650, 'wireless': 660, 'bridge': 548, 'hold': 640, 'engine': 668}
# polish round 9: the bridge's boards at 548, in front of the telegraph's and the table's feet and above the fallen
# lantern (at 620 the run from the door crossed the lantern's top on its way to the hatch)
HOSE_SEABED = {'promenade': 668}     # outside: the sand at the hull's foot (polish round 8)
HOSE_IN_VIA = {
    # polish round 10 (afloat the line crossed the cabin to the door as one taut span at waist height): off the door's
    # foot onto the boards between the hatbox and her boots, so it rests on the floor and rises to her from there
    # polish round 11 (afloat over the lower bunk it still ran from there to her belly in one straight taut span):
    # on along the boards toward the rug, so it lies on the floor and rises to her from there, slack (HOSE_SLACK);
    # no further right: she arrives afloat by the photograph, and a point past her laid the line out and back in a U
    'cabin14': [(165, 562), {'at': [185, 602], 'when': [AFLOAT]}],
    # down the wainscot under the porthole to the boards, clear of the banister; polish round 13 (it fell from the rim in
    # a ruled vertical, a rod at 200%): a slack bow out to the left and back in to the boards
    'staircase': [(324, 506), (306, 590), (312, 654)],
    # off the doorway's foot behind the plate rack, in front of the tables (polish round 5: afloat the second point,
    # right of where she floats, laid the line on past her and back in a crossing loop: in boots only)
    'dining': [(150, 525), {'at': [330, 600], 'when': [BOOTED]}],
    # off the doorway's foot, in front of the piano's legs (polish round 8: in boots only; afloat at the keys' front
    # that point, right of her, laid the line along the boards and back in a U: from the doorway's foot it comes
    # down behind her and rises to her back, clear of the piano)
    'music': [(130, 540), {'at': [300, 662], 'when': [BOOTED]}],   # polish round 10: on the boards past the stand's foot
    # polish round 6: afloat she rests high above the sets (FLOAT_AT); out of the hole the hose climbs the left wall,
    # clear of the desk's face, and over to her back
    # polish round 7 (that point was the open lid's top edge: on both arrivals the hose came out over the lid and, from
    # the bridge, ran taut through the water to the floor): out over the hole's near lip at its left corner, low on
    # the floor by the lid's foot, then along the boards (rest) until it rises to her
    # polish round 8 (up the shaft that point laid the line in a J at the lip and one taut diagonal across the
    # receiver's face): out over the hole's back rim at the bench's left leg, up the leg to the bench's end, up the
    # wall left of the receiver to above its corner, then over to her
    # polish round 9 (back from the bridge the hose still ran only up out of the hatch, as if she had never gone
    # through the door): once she has been on the bridge (`hose_bridge`, cleared as she goes down the shaft) it lies
    # out of the hatch's right lip along the front of the boards to the bridge door's foot, comes back along the back
    # under the bench to its left leg, and climbs the wall there as on the way up (never through the water over the
    # sets' faces)
    # polish round 13 (the turn hairpinned on the boards behind the stool, a few cells short of the door's dark): out
    # along the front past the stool's foot, up into the bridge doorway's dark and back out of it, so both strands meet
    # at the door, the line going out to the bridge and coming back
    'wireless': [{'at': p, 'when': [F('hose_bridge')]} for p in ([400, 668], [720, 676], [876, 630], [884, 522],
                                                                  [852, 520], [700, 560], [400, 562])]
                # polish round 11 (from that arc's top at (234, 262), level with her shins, the line ran on along
                # the underside of her legs to her belly, strapped to them): over the wall's corner onto the
                # receiver's top and along it, so it rises to her belly from below, clear of her legs
                # polish round 12 (back from the bridge the run along the back came forward to the hatch's lip
                # before climbing, so three strands crossed over the papers): the hatch lip only on the way up; from
                # the bridge the back run goes on under the bench to the wall's foot and climbs from there, one route
                + [{'at': [212, 606], 'when': [AFLOAT, NF('hose_bridge')]},
                   {'at': [214, 560], 'when': [AFLOAT, F('hose_bridge')]}]
                + [{'at': p, 'when': [AFLOAT]} for p in ([200, 452], [238, 300], [330, 282])],
    # polish round 7 (afloat arriving, the hose arced from her back down across the ledger's open pages): from the
    # arch's foot behind the waste basket, along the boards in front of the desk's leg and the inkwell, and up past
    # the desk's right-hand pedestal, clear of the book
    'purser': [{'at': p, 'when': [AFLOAT]} for p in ([180, 622], [345, 632], [446, 602])],
    # polish round 9 (afloat at the door the line fell from her belt to the door's foot in one diagonal, and at the
    # log it rose to her in one long taut stretch): out of the doorway onto the boards just inside it, right of the
    # fallen bell's crown, so at the door it rises from the floor behind her legs and at the log it lies along the
    # boards and comes up under her
    # polish round 10 (arriving, it still dropped from her hip to the threshold in one ruled diagonal with a hard
    # corner there): just inside the door, right of the fallen bell's crown (never over the bell), then on along the
    # back of the boards to under her, and up to her belly
    'bridge': [{'at': p, 'when': [AFLOAT]} for p in ([105, 505], [130, 545])],
}
# the prone sets inside: no shadow (the water column takes in the painted wall, so it hung on the wall)
FLOAT_SETS = ('float', 'swim', 'grab_float', 'saw_float', 'reach_float', 'dip_float')
# polish round 10 (the teacup tap: from the floor under her the line still rose some 300 px near-vertical in front of
# the iron door): more slack in the dining saloon, so the long rise leans well into its floor run (riseShift)
# polish round 11 (back from the purser's office the salon's rise fell from under her in a ruled vertical and turned
# a square corner onto the boards): the same slack, so it leans down into the floor run and meets it at a slant
HOSE_SLACK = {'dining': 0.14, 'music': 0.14, 'cabin14': 0.14}
# polish round 12 (cabin 14: the line's cut end showed as a round tip at the door's foot, over the hatbox): where it
# comes out of a dark doorway its first stretch is drawn in the outline's black alone (tether `from_dark`), lost in
# the dark
HOSE_FROM_DARK = {'cabin14': (40, [23, 30, 46]), 'engine': (30, [2, 13, 19])}   # (units, the doorway's dark)
HOSE_SAG = dict.fromkeys(('purser', 'engine', 'boiler', 'cabin14', 'dining', 'galley', 'music', 'bridge', 'hold'), 120)


def view(id, name, objs, char_at, particles=(), extra=None, walking=True, hose_from=None, float_area=True):
    v = {'id': id, 'name': name, 'background_key': id, 'background_file': f'backgrounds/{id}.webp',
         'objects': [o['id'] for o in objs] + (['ida'] if walking else [])}
    if walking:
        v['character'] = {'x': char_at[0], 'y': char_at[1], 'facing': char_at[2], 'sprite_set': 'idle',
                          'object_id': 'ida'}
        if hose_from:
            # the hose clips onto her helmet on every frame (the sets' `hose` anchors, build_sprites.py): through a
            # fall or a sink the body stays where it lies and the line follows the helmet down
            v['character']['tether'] = {'from': list(hose_from), 'attach': [0.5, 0.18], 'anchor': 'hose',
                                        'front_anchor': 'hose_front',   # round 12: swimming toward it, her waist
                                        'sag': 6 if id in HOSE_VIA else HOSE_SAG.get(id, 60),
                                        'color': list(HOSE_TOPSIDE.get(id, HOSE)), 'width': 3,
                                        # polish round 8: a long run over the floor lies slack, never ruled straight
                                        'slack': HOSE_SLACK.get(id, 0.05),
                                        **({'from_dark': HOSE_FROM_DARK[id][0], 'from_dark_color': HOSE_FROM_DARK[id][1]}
                                           if id in HOSE_FROM_DARK else {}),
                                        **({'via': [list(p) if isinstance(p, tuple) else p for p in HOSE_VIA[id]],
                                            # round 13: up her back side-on (round 14: 26 behind, 14 rose hidden behind her);
                                            # facing us or away, down beside her, not out between her legs
                                            # (polish round 1: at 36 the rising stretch still showed in the gap
                                            # between her legs facing us, and met the deck at a right angle; at 60
                                            # it comes down outside her boot and meets the deck at a slant)
                                            # (polish round 3: at 60 the rise met her silhouette at her hanging glove,
                                            # as if she held it like a leash; at 120 it slants in to meet her at the
                                            # upper arm, going behind her shoulder to the helmet; side-on the same:
                                            # at 26 behind it rose straight up her back to her hanging hand, at 60 it
                                            # slants in to meet her back at the shoulder)
                                            'rest': True, 'rest_behind': 60, 'rest_side': 120} if id in HOSE_VIA else {})}
            if id == 'launch':
                # on deck (first-room panel, Dec 27 2026) the hose drops close beside her to the planks, as a hose
                # hangs off a standing diver's helmet in the air; under water the 120 slant reads as floating line
                # polish round 11 (at 40 beside her it stood straight up in open air to the side of her helmet, a
                # stiff rod in gravity): it hangs from the back of the helmet down behind her, under her far leg
                # facing us and close behind her back side-on, so only the run along the planks shows
                v['character']['tether'].update({'rest_side': 4, 'rest_behind': 8})
        v['walk_area'] = area(id)
        floor = STEP_SET('sand') if id in OUTSIDE else STEP_SET('boot') if id == 'launch' else None
        if floor and STEP_SET('iron'):          # the booted floor's own surface (the variant, when she can float)
            v['walk_area']['footsteps'] = {'sounds': floor, 'volume': STEP_VOLUME}
        elif id in DEEP and STEP_SET('iron'):
            # polish round 4 (the booted floor read silent: it had no footsteps of its own and fell back to the
            # character's): the hold's and engine room's plates say their own steps, iron a little muffled; polish
            # round 5: the boiler room's and stokehold's plates the same (they fell back to her iron at 0.5)
            v['walk_area']['footsteps'] = {'sounds': STEP_SET('iron'), 'volume': 0.4}
        elif id in INSIDE and STEP_SET('boot'):
            # polish round 5 (in boots the stair hall's carpet and the saloons' boards fell back to her iron set at
            # 0.5, louder than the deep rooms' plates at 0.4): the lead boots on carpet and boards, the deck boot set
            # (the launch's wood) at 0.35, the quietest surface in the ship
            v['walk_area']['footsteps'] = {'sounds': STEP_SET('boot'), 'volume': 0.35}
        if float_area and have(f'backgrounds/floor_masks/{id}_float.png'):
            # Afloat she has the whole water column; in boots only the floor. The column (which holds the floor) is
            # the view's own walk_area, so every spot a check reads, floor or high, is on it; the boots get the floor
            # as a variant.
            fa = area(f'{id}_float')
            fa['motion'] = 'smooth'
            fa['footsteps'] = False
            fa['speed'] = FLOAT_SPEED       # the swim keeps the pace it had before the walk was quickened
            ground = v['walk_area']
            bad = [p for p in ground['floor'] if not _inside(fa['floor'], *p) and _edge_dist(fa['floor'], *p) > 12]
            assert not bad, f'{id}: the floor leaves the water column at {bad[:3]}'
            v['walk_area'] = fa
            v['walk_area_variants'] = [{'when': [BOOTED], 'walk_area': ground}]
            if id in FLOAT_CAP:     # rising as the boots come off: only the water above the room's rest height
                v['walk_area_variants'].insert(0, {'when': [F('rising')], 'walk_area': area(f'{id}_float_rest')})
            if id not in OUTSIDE:
                v['character']['set_shadows'] = dict.fromkeys(FLOAT_SETS, False)
                teth = v['character'].get('tether')
                if teth and id in HOSE_REST_FLOOR:
                    if id in HOSE_IN_VIA:
                        teth['via'] = [list(p) if isinstance(p, tuple) else p for p in HOSE_IN_VIA[id]] + teth.get('via', [])
                    teth['sag'] = 6         # it lies on the boards from the opening; a deep sag dipped off the floor
                    teth.update({'rest': True, 'rest_behind': teth.get('rest_behind', 60),
                                 'rest_side': teth.get('rest_side', 120),
                                 'rest_floor': {'y': HOSE_REST_FLOOR[id], 'when': [AFLOAT]}})
            elif v['character'].get('tether') and id in HOSE_SEABED:
                # polish round 8 (afloat cutting the net, the line turned a corner in open water, level with her
                # feet, before slanting down to the sand): outside too it comes down to the seabed under her
                v['character']['tether']['rest_floor'] = {'y': HOSE_SEABED[id], 'when': [AFLOAT]}
    if particles:
        v['particles'] = list(particles)
    v['hints'] = HINTS.get(id, [])
    if extra:
        v.update(extra)
    return v


def lights(*ls, variants=None):
    d = {'ambient_lighting': {'flicker': False, 'lights': list(ls)}}
    if variants:
        d['lighting_variants'] = variants
    return d


BEAM = lambda x, y, r=0.25, a=0.1: light(x, y, r, [210, 255, 240], 0.15, 0.12, a)

# ── hints (the LAST matching one shows: least to most specific) ─────────────────────────────────────────────────
H_PATROL = H("Sully's coming. I should hide (the anchor, the davit, the funnel, the screws) or get inside.",
             [NEAR('sully')], nudge="That hiss is a Corbett helmet.")
H_DUSK = H("The charge is at the stern. I should tap STOP on the hull there with my hammer, with the Morse card "
           "from the wireless room in my bag.", [PHASE('dusk'), NF('charge_lifted')],
           nudge="The Corbetts can't hear me shout. They can hear iron.")
H_DUSK_SLOW = H("Card up, one letter at a time. If I lose my place, Teo will count it with me.",
                [PHASE('dusk'), NF('charge_lifted'), F('morse_tried')],
                nudge="Teo can count.")
H_HOME = H("I should go up the shot line at the reef with the cylinder.", [F('charge_lifted')],
           nudge="Odile is waiting up top.")
H_AIR = H("My air's low. I should go back up the shot line, or breathe the trapped air in the boiler room.",
          [AIR_BELOW(3)], nudge="I'm short of breath.")
# before the funnel's ring means anything (the owner, Dec 22 2026): the ladder sends her to the ballroom's grouper
BALLROOM_FIRST = "Something big lives in the ship. I'd look in the ballroom, forward of the stair hall."
H_BALLROOM_FIRST = H(BALLROOM_FIRST, [NF('met_grouper')], nudge="The ballroom doors, forward.")
H_INSIDE_GENERAL = [
    H("The deck plan in the stair hall shows where everything is. 'Where the fire lives' is the boiler room.",
      nudge="The ship is big. A plan would help."),
    H_BALLROOM_FIRST,
    H("Bartholomew blocks the doorway to the cabins. Teo says groupers come to a knock: something big outside "
      "that rings.", [F('met_grouper'), NF('funnel_rung')], nudge="That fish wants a reason to move."),
    H("Pomme is on the top bunk in cabin 14, beyond the ballroom. I'll have to float up to her.",
      [F('funnel_rung'), SHOWN('pomme_doll')], nudge="Odile's doll is in cabin 14."),
    H("Odile should have Pomme. I could send her up in the basket at the bow, or take her up the shot line.",
      [HAS('pomme')], nudge="Pomme belongs to Odile."),
    H("I should try the store key on the engineer's store in the engine room, down the galley's hatch.",
      [HAS('store_key')], nudge="An engine store, below."),
    H("The deep is black. I should ask for the lamp: Teo sends it down the basket line at the bow.", [F('need_lamp'), NHAS('lamp')],
      nudge="I need light."),
    H("The boiler-room hatch is seized. I should grease the bolts with lard from the galley crock, then turn them with a spanner, boots on.",
      [ST(HATCH, 'default'), F('saw_hatch')], nudge="Rusted bolts want grease and a lever."),
    H("I need something waterproof for the cylinder before it leaves the dry. The purser's safe, perhaps.",
      [F('tin_open'), NHAS('oilskin'), NHAS('sealed_cylinder')], nudge="Wax cracks in seawater."),
    H("The purser's ledger names the safe's combination: the Master's door on the bridge (up the shaft in the "
      "stair hall), then the year on the builder's plate at the bow.", [HAS('ledger_page'), ST('safe', 'default')],
      nudge="The ledger's riddle has two halves."),
    H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME, H_PATROL,
]
HINTS = {
    'launch': [
        # first-room panel round 4 (the player: it sent her to Teo for tools the ladder says are on the bench; batch v18)
        H("My tools are on Teo's bench, and Odile has something to tell me.",
          nudge="Teo and Odile both have something for me."),
        # first-room panel round 2 (no middle rungs: with the tools in the bag the hint still sent her to Teo): one
        # thing missing, that thing
        H(LADDER_RIDDLE_GATE, [F('tools'), NF('riddle')], nudge="Her mother remembered one thing."),
        H("Not without my hammer and knife. They're on the bench.", [F('riddle'), NF('tools')],
          nudge="Not down there empty-handed."),
        H("I should go down the ladder.", [F('tools'), F('riddle')], nudge="Fifteen fathoms down, she's waiting."),
        H("Pomme belongs to Odile. I should give her the doll.", [HAS('pomme')], nudge="Odile left her on a bunk "
                                                                                      "when she was seven."),
        H("I should go back down the ladder, now, before dusk.", [PHASE('dusk')], nudge="The charge."),
    ],
    'descent': [
        H("I should follow the reef to the right, to the wreck.", nudge="Her bow is close."),
        H("My hose is leaking. I should go back to the bow and tug Teo's basket line for a clamp.", [F('leak')],
          nudge="That hiss is my air going."),
        H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME,
    ],
    'bow': [
        H("I should look for a way in aft, along her side.", nudge="An open porthole, aft."),
        H("My hose is leaking. I should tug the basket line for a clamp, then use it on myself.", [F('leak')],
          nudge="That hiss is my air."),
        H("I should use the clamp on myself: on the hose coupling.", [HAS('clamp')], nudge="The clamp is in my bag."),
        H("I can put Pomme in Teo's basket and send her up.", [HAS('pomme')], nudge="The basket goes up too."),
        H("I should tug the basket line: Teo will send the lamp.", [F('need_lamp'), NHAS('lamp')], nudge="I need light."),
        H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME, H_PATROL,
    ],
    'promenade': [
        H("The open porthole is my way in. Boots off (the Boots button, or B) to float up to it, then cut the "
          "net with my knife.", nudge="Up there: a way in."),
        H("I should cut the ghost net with my knife, floating.", [AFLOAT, ST('ghost_net', 'default')],
          nudge="Tarred cord. A blade."),
        H("I should float through the porthole now.", [AFLOAT, ST('ghost_net', 'cut')], nudge="The way's open."),
        H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME, H_PATROL,
    ],
    'funnel': [
        H("I could make the funnel ring, if I wanted something to come and look.", nudge="Hollow steel, fifty feet of it."),
        # before the ring means anything (the owner, Dec 22 2026): the ladder points at the ballroom's grouper first
        H(BALLROOM_FIRST, [NF('met_grouper')], nudge="The ballroom doors, forward."),
        H("I should ring the funnel with my hammer: a big noise will draw Bartholomew out.", [F('met_grouper'),
                                                                                    NF('funnel_rung')],
          nudge="Groupers come to a knock."),
        H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME, H_PATROL,
    ],
    'stern': [
        H("The Corbetts' line comes down here. I should be done before dusk.", nudge="Slack water, this evening."),
        H_AIR, H_DUSK, H_DUSK_SLOW, H_HOME, H_PATROL,
    ],
    'sunset': [],
}
for r in INSIDE:
    HINTS[r] = H_INSIDE_GENERAL
HINTS['ballroom'] = [h for h in H_INSIDE_GENERAL if h is not H_BALLROOM_FIRST]   # he's right there
HINTS['wireless'] = H_INSIDE_GENERAL[:1] + [H("The Morse card on the wall would tell me how to tap letters.",
                                              [NF('card_taken')], nudge="The operator's card.")] + H_INSIDE_GENERAL[1:]
HINTS['engine'] = H_INSIDE_GENERAL
HINTS['boiler'] = H_INSIDE_GENERAL[:1] + [
    H("The ladder between the boilers goes up into the dry. The tin's under the fallen grating up there, and "
      "my crowbar can lever it.",
      [ST('grating', 'default')], nudge="Up in the dry."),
    H("The tin is sealed with wax. My knife will cut it.", [ST(TIN, 'default'), SHOWN(TIN)],
      nudge="Candle wax round the lid."),
] + H_INSIDE_GENERAL[1:]

# at dusk the water outside goes violet and the light low and gold (the lint and the panel: "the light's going" while
# the reef shone like noon): a wide dark shade over the room, a low warm glow from the surface
# the hero and the sprites outside at dusk (polish round 2): a step darker, warmed toward the low gold
DUSK_SPRITES = 'brightness(0.8) sepia(0.3) saturate(1.15) hue-rotate(-8deg)'
DUSK = [{'when': [PHASE('dusk')], 'sprite_filter': DUSK_SPRITES, 'lighting': {'flicker': False, 'lights': [
    light(0.5, 0.55, 1.6, [24, 18, 58], 0.05, 0.02, 0.5),
    light(0.3, 0.0, 0.7, [255, 150, 70], 0.1, 0.1, 0.22)]}}]
OUT_LIGHT = lights(BEAM(0.4, 0.1, 0.3), BEAM(0.7, 0.15, 0.2), variants=DUSK)


def dusk_rays(x, y, extra=()):
    # the promenade was painted under a warm, low light and reads as dusk with DUSK alone (the funnel too, until round
    # 17 found its open-water edge still noon cyan beside the stern: it has these now); the reef,
    # the bow and the stern were painted at noon with full cyan sun rays, so at dusk they stayed cool and bright while
    # the climax played (the human-eyes review, Dec 21 2026). The same shade, a dark violet over the painted rays at
    # (x, y), and a stronger low gold from the surface
    # Round 15 (the director): the reef still read daylight blue as she climbed the line at dusk, its top band (the
    # surface and the cyan rays, where the camera follows her up) barely touched: the shade is deeper there, and a
    # sunset gold lies along the surface.
    # Polish round 2 (at the stern the room went flat orange while Ida and Sully stayed cool and bright): the variant
    # lights the sprites as it lights the room (DUSK_SPRITES: darker, warmer), and the surface gold is eased a step
    # (0.32 and 0.28 before, 0.26 and 0.22 now) so the screws keep some value range
    return lights(BEAM(0.4, 0.1, 0.3), BEAM(0.7, 0.15, 0.2), variants=[{'when': [PHASE('dusk')], 'lighting': {
        'flicker': False, 'lights': [light(0.5, 0.55, 1.6, [24, 18, 58], 0.05, 0.02, 0.55),
                                     light(x, y, 0.75, [34, 20, 58], 0.05, 0.02, 0.5),
                                     light(0.5, 0.0, 0.9, [40, 22, 60], 0.05, 0.02, 0.4),
                                     light(0.35, 0.05, 1.1, [255, 140, 60], 0.1, 0.1, 0.26),
                                     light(0.7, 0.0, 0.6, [255, 120, 50], 0.1, 0.1, 0.22), *extra]},
        'sprite_filter': DUSK_SPRITES}])


def inside_dusk(*ls, at, r=0.3):
    # a room whose porthole or windows show the outside: at dusk the lit cyan sea in them goes violet and low gold,
    # so the hall doesn't glow midday just before she swims out into the dusk (`at`: the glass, as picture fractions)
    return lights(*ls, variants=[{'when': [PHASE('dusk')], 'lighting': {'flicker': False, 'lights': [
        light(at[0], at[1], r, [36, 20, 66], 0.05, 0.02, 0.55),
        light(at[0], at[1] - 0.05, r * 0.7, [255, 140, 70], 0.1, 0.1, 0.16),
        light(0.5, 0.6, 1.4, [24, 18, 58], 0.05, 0.02, 0.25)]}}])
# the launch's dusk is a darker shade than the reef's (0.62 against 0.5): its people a step darker than DUSK_SPRITES
LAUNCH_DUSK_SPRITES = 'brightness(0.7) sepia(0.3) saturate(1.05) hue-rotate(-10deg)'
SURFACE = motes([[300, 0], [700, 0], [640, 520], [360, 520]], 12, (220, 255, 245), 0.3)
views = [
    view('launch', "Teo's Launch", launch_objs, (470, 640, 'down'),
         # round 8 (the polish lead: glints on the wheelhouse's bare white planks): the sea either side of it only
         [twinkle({'x': 300, 'y': 210, 'width': 92, 'height': 160}, 3, (255, 255, 255), 190),
          twinkle({'x': 545, 'y': 210, 'width': 415, 'height': 160}, 9, (255, 255, 255), 190)],
         lights(light(0.9, 0.05, 0.3, [255, 245, 210], 0.2, 0.1, 0.1),
                # at dusk the noon sea goes violet and the sun low and gold behind the island
                # first-room panel round 7 (the critic and the director: at dusk Ida, Teo and Odile stayed daylight
                # bright, stickers on the dimmed deck): the people and props take the dusk too (LAUNCH_DUSK_SPRITES)
                variants=[{'when': [PHASE('dusk')], 'sprite_filter': LAUNCH_DUSK_SPRITES, 'lighting': {'flicker': False, 'lights': [
                    light(0.55, 0.5, 1.6, [34, 18, 66], 0.05, 0.02, 0.62),
                    light(0.12, 0.3, 0.9, [255, 140, 60], 0.1, 0.1, 0.45)]}}]), hose_from=HOSE_FROM['launch']),
    view('descent', 'The Reef', descent_objs, (*REEF_SPOT, 'right'),
         [bubbles({'x': 470, 'y': 60, 'width': 50, 'height': 600}, 8), SURFACE,
          BURST('hose_cut', {'x': 120, 'y': 120, 'width': 320, 'height': 480})], dusk_rays(0.25, 0.25), hose_from=HOSE_FROM["descent"]),
    view('bow', 'The Bow', bow_objs, (450, 660, 'right'),
         [bubbles({'x': 100, 'y': 100, 'width': 700, 'height': 500}, 6),
          motes([[400, 0], [800, 0], [740, 500], [440, 500]], 10)], dusk_rays(0.6, 0.2), hose_from=HOSE_FROM["bow"]),
    view('promenade', 'Amidships', promenade_objs, (300, 640, 'right'),
         [bubbles({'x': 160, 'y': 150, 'width': 640, 'height': 450}, 6),
          motes([[300, 60], [600, 60], [560, 480], [320, 480]], 8),
          BURST('net_fouled', {'x': 420, 'y': 20, 'width': 240, 'height': 220})], OUT_LIGHT, hose_from=HOSE_FROM["promenade"]),
    view('funnel', 'The Funnel', funnel_objs, (260, 625, 'right'),
         [bubbles({'x': 640, 'y': 280, 'width': 150, 'height': 240}, 6),
          motes([[200, 0], [500, 0], [460, 420], [220, 420]], 10),
          # Bartholomew stirring out of the funnel's mouth: a slow boil of bubbles round him for a few seconds
          {'kind': 'drift', 'region': {'x': 630, 'y': 300, 'width': 260, 'height': 260}, 'count': 28, 'angle': -84,
           'spread': 26, 'speed': 45, 'sway': 10, 'period': [1.5, 3], 'size': [1, 3], 'opacity': 0.75,
           'color': [225, 245, 255], 'when': [F('grouper_stirs')]},
          # the hammer's blow: rust and silt shaken off the funnel's flank
          {'kind': 'drift', 'region': {'x': 230, 'y': 300, 'width': 340, 'height': 200}, 'count': 40, 'angle': 95,
           'spread': 30, 'speed': 40, 'sway': 6, 'period': [1, 2], 'size': [2, 4], 'opacity': 0.9,   # flakes (round 12)
           'color': [196, 120, 70], 'when': [F('bell_rust')]}],
         # round 16 (the panel: at dusk the funnel read noon cyan between the warm stern and bow): the open sea at its
         # left edge and the cyan under the hull get the reef's dusk shade and the low gold
         # round 17 (the polish lead: its top-left corner, the open water off her hull, stayed noon cyan at dusk): a
         # deeper violet and a little low gold over that corner
         dusk_rays(0.08, 0.5, extra=(light(0.02, 0.04, 0.42, [44, 22, 60], 0.05, 0.02, 0.6),
                                     light(0.04, 0.02, 0.3, [230, 120, 70], 0.1, 0.1, 0.18))), hose_from=HOSE_FROM["funnel"]),
    view('stern', 'The Stern', stern_objs, (290, 640, 'right'),
         [bubbles({'x': 560, 'y': 80, 'width': 300, 'height': 380}, 6),
          motes([[100, 0], [400, 0], [380, 420], [140, 420]], 10),
          BURST('moray_bit', {'x': 640, 'y': 380, 'width': 240, 'height': 300})], dusk_rays(0.35, 0.2), hose_from=HOSE_FROM["stern"]),
    view('staircase', 'The Stair Hall', staircase_objs, (480, 650, 'down'),
         [motes([[100, 40], [360, 40], [560, 600], [300, 600]], 14, (190, 250, 240), 0.35),
          bubbles({'x': 400, 'y': 140, 'width': 170, 'height': 400}, 5),
          BURST('rail_down', {'x': 480, 'y': 260, 'width': 320, 'height': 420}, silt=True),
          # round 11 (the critic: 'half the ceiling'): plaster and silt pour down out of the gallery's ceiling too
          {**BURST('rail_down', {'x': 520, 'y': 0, 'width': 380, 'height': 300}, silt=True), 'count': 90,
           'size': [2, 4], 'color': [214, 200, 168]}],
         {**inside_dusk(BEAM(0.22, 0.18, 0.3, 0.14), at=(0.35, 0.48)), 'sprite_filter': 'brightness(0.68) saturate(0.9)'},
         hose_from=HOSE_FROM["staircase"]),
    view('ballroom', 'The Ballroom', ballroom_objs, (300, 640, 'right'),
         [twinkle({'x': 650, 'y': 40, 'width': 290, 'height': 270}, 14), twinkle({'x': 40, 'y': 220, 'width': 220,
                                                                                 'height': 200}, 6),
          motes([[200, 0], [700, 0], [700, 500], [200, 500]], 12, (200, 235, 240), 0.3),
          BURST('grouper_bit', {'x': 380, 'y': 200, 'width': 340, 'height': 440})],
         {**inside_dusk(light(0.35, 0.35, 0.3, [170, 220, 230], 0.15, 0.1, 0.1), at=(0.15, 0.4), r=0.4),
          'sprite_filter': 'brightness(0.62) saturate(0.6)'}, hose_from=HOSE_FROM["ballroom"]),   # round 13: the room graded to L 28, its sprites with it
    view('cabin14', 'Cabin 14', cabin14_objs, (240, 620, 'right'),
         [motes([[160, 40], [720, 40], [720, 460], [160, 460]], 10, (160, 255, 220), 0.35)],
         {**inside_dusk(light(0.31, 0.04, 0.18, [120, 255, 210], 0.25, 0.15, 0.16), at=(0.31, 0.06), r=0.2),
          'sprite_filter': 'brightness(0.68) saturate(0.85)'}, hose_from=HOSE_FROM["cabin14"]),
    view('dining', 'The Dining Saloon', dining_objs, (300, 620, 'right'),
         [motes([[300, 0], [700, 0], [700, 500], [300, 500]], 10)], {**inside_dusk(BEAM(0.4, 0.2, 0.3), at=(0.5, 0.3), r=0.45),
          'sprite_filter': 'brightness(0.72) saturate(0.85)'},     # round 12: lit like the room, graded darker
         hose_from=HOSE_FROM["dining"]),
    view('galley', 'The Galley', galley_objs, (400, 660, 'right'),
         [motes([[300, 0], [560, 0], [560, 420], [300, 420]], 8)], {**inside_dusk(BEAM(0.35, 0.1, 0.25), at=(0.5, 0.25), r=0.5), 'sprite_filter': 'brightness(0.72) saturate(0.85)'},
         hose_from=HOSE_FROM["galley"]),
    view('music', 'The Music Salon', music_objs, (520, 620, 'right'),
         [motes([[300, 0], [700, 0], [700, 500], [300, 500]], 12, (220, 250, 255), 0.35)],
         {**inside_dusk(BEAM(0.45, 0.1, 0.3, 0.12), at=(0.9, 0.35), r=0.25),
          'sprite_filter': 'brightness(0.76) saturate(0.85)'}, hose_from=HOSE_FROM["music"]),   # round 12, as the dining saloon
    view('purser', "The Purser's Office", purser_objs, (240, 620, 'right'),
         [motes([[220, 40], [420, 40], [620, 500], [380, 500]], 10, (230, 255, 200), 0.35)],
         inside_dusk(light(0.28, 0.12, 0.22, [230, 255, 190], 0.2, 0.12, 0.14), at=(0.2, 0.15), r=0.22), hose_from=HOSE_FROM["purser"]),
    view('wireless', 'The Wireless Room', wireless_objs, (380, 640, 'right'),
         [motes([[120, 60], [800, 60], [800, 420], [120, 420]], 10, (200, 235, 240), 0.35)],
         {**inside_dusk(light(0.42, 0.3, 0.2, [170, 230, 235], 0.2, 0.12, 0.14), at=(0.42, 0.3), r=0.35),
          'sprite_filter': 'brightness(0.68) saturate(0.85)'}, hose_from=HOSE_FROM["wireless"]),
    view('bridge', 'The Bridge', bridge_objs, (300, 620, 'right'),
         [motes([[200, 60], [700, 60], [700, 500], [200, 500]], 12)], {**inside_dusk(BEAM(0.45, 0.15, 0.3, 0.12), at=(0.45, 0.22), r=0.45), 'sprite_filter': 'brightness(0.8) saturate(0.9)',
          'foreground': [{'polygon': TELEGRAPH_SHAPE, 'when': [AFLOAT]}]},
         hose_from=HOSE_FROM["bridge"]),
    view('hold', 'The Hold', hold_objs, (HOLD_STEP[0], HOLD_STEP[1], 'right'),
         [bubbles({'x': 140, 'y': 30, 'width': 100, 'height': 460}, 5)],
         # "My lamp makes a white room in the dark": the painting falls away into the dark at its edges
         # (build_rooms.py grade()), and while her lamp is on a cold white pool lights the plates round the car where
         # she works; with no lamp only the faint cold light from the hatch
         {**lights(light(0.15, 0.1, 0.3, [110, 160, 180], 0.2, 0.1, 0.07),
                   variants=[{'when': [F('lamp_on')],
                              # round 12 (the designer): the pool is her lamp's for real, a tight white circle that
                              # goes where she goes (light `follow: "hero"`, centred on her chest) and lightens the
                              # painting as light does (`blend: "screen"`), over a hold graded dark outside it
                              # (build_rooms.py grade()); the hatch's faint cold light stays
                              'lighting': {'flicker': False, 'blend': 'screen',
                                           'lights': [light(0, -0.13, 0.2, [215, 232, 245], 0.12, 0.05, 0.42,
                                                            follow='hero'),
                                                      light(0.15, 0.1, 0.3, [110, 160, 180], 0.2, 0.1, 0.1)]},
                              'sprite_filter': 'brightness(0.7) saturate(0.9)'}]),
          'sprite_filter': 'brightness(0.58) saturate(0.85)'},     # the darker hold (round 10)
         hose_from=HOSE_FROM["hold"]),
    # the deep rooms' wall lamps are dead (the upright pass: no electric light 21 years down), so no warm lamp glow:
    # only a faint cold light from above
    view('engine', 'The Engine Room', engine_objs, (220, 600, 'right'),
         [bubbles({'x': 200, 'y': 40, 'width': 500, 'height': 380}, 5)],
         {**lights(light(0.45, 0.0, 0.35, [110, 160, 180], 0.2, 0.1, 0.08)), 'sprite_filter': 'brightness(0.55) saturate(0.85)'},
         hose_from=HOSE_FROM["engine"]),
    view('boiler', 'The Boiler Room', boiler_objs, (300, 640, 'right'),
         [twinkle({'x': 200, 'y': 340, 'width': 760, 'height': 30}, 16, (240, 255, 255), 150),
          bubbles({'x': 230, 'y': 380, 'width': 600, 'height': 300}, 8),
          # round 11 (the director): above the silver line the air is dry, so water drips off the overhead into it
          # round 12 (the designer): twice as many and bigger, so they read as drips in the dry air
          {'kind': 'drift', 'region': {'x': 240, 'y': 40, 'width': 620, 'height': 210}, 'count': 14, 'angle': 90,
           'spread': 2, 'speed': 110, 'sway': 0, 'period': [1.5, 4], 'size': [2, 3], 'opacity': 0.85,
           'color': [215, 238, 248]}],
         # the trapped air above the silver line warm and dim, the lamp-lit dry pocket the sea couldn't reach
         {**lights(light(0.35, 0.05, 0.3, [110, 160, 180], 0.2, 0.1, 0.07),
                   light(0.55, 0.48, 0.5, [200, 240, 255], 0.2, 0.08, 0.08),
                   light(0.55, 0.2, 0.55, [255, 176, 96], 0.15, 0.05, 0.12)), 'sprite_filter': 'brightness(0.65) saturate(0.85)',
          # up the ladder, the catwalk ledge in the trapped air is the only floor (a narrow strip: a small inset)
          # round 12: her boots ring on the ledge's iron grating, up in the dry air
          'walk_area_variants': [{'when': [F('on_ledge')], 'walk_area': {
              **area('boiler_ledge', inset=(22, 10)),
              **({'footsteps': {'sounds': STEP_SET('grating'), 'volume': STEP_VOLUME}} if STEP_SET('grating') else {})}}]},
         hose_from=HOSE_FROM["boiler"], float_area=False),
    view('stokehold', 'The Stokehold', stokehold_objs, (380, 600, 'right'),
         [bubbles({'x': 200, 'y': 120, 'width': 560, 'height': 420}, 6)],
         {**lights(light(0.35, 0.05, 0.3, [110, 160, 180], 0.2, 0.1, 0.07)),
          'sprite_filter': 'brightness(0.6) saturate(0.85)'},
         hose_from=HOSE_FROM["stokehold"], float_area=False),
    view('sunset', 'Sunset', sunset_objs, None, [], {'sprite_filter': 'sepia(0.25) saturate(1.1) brightness(0.92)'}, walking=False),
]
# The launch's own catch-alls (first-room panel, Dec 27 2026: with none, the seabed's lines answered on a sunny deck,
# "I'll leave that to the fish.", "My voice just rattles round inside the helmet."): every view a player stands in
# needs fallbacks in its own world's words. Name-free, so each has its take (batch v15, Emese).
LAUNCH_FALLBACKS = {
    'look': ["Salt on everything up here, and Teo's pipe smoke over it."],
    # first-room panel round 2 (it named the boat, and was said to Odile, to Ida, to the island and the Corbetts'
    # launch): name-free (batch v16); the people, Ida and the far scenery have their own Hand lines
    'hand': ["Not mine to fiddle with. Hands to myself up here."],
    'talk': ["Nobody out there can hear me over the pump."],
    'move': ["That's staying put, and in lead boots so am I."],
    'use_item': ["That stays in my bag till I'm down below."],
    # first-room panel round 7 (the checklist: a Talk on nothing got the player's stock line): her own recorded take
    'empty': {'look': ["Sun on the planks, and the swell under them."], 'hand': ["Warm planks, wet with spray."],
              'talk': ["Nobody out there can hear me over the pump."]},
}
next(v for v in views if v['id'] == 'launch')['fallbacks'] = LAUNCH_FALLBACKS
# first-room panel round 2: the room's name sat on the line sack in the bottom-right corner; the bottom left is open deck
next(v for v in views if v['id'] == 'launch')['name_corner'] = 'left'
# the deck in front of the ladder's gap stands in front of her, so going over the side she sinks behind the sill
# (OVER_THE_SIDE); no floor reaches it, so on deck she is never behind it
next(v for v in views if v['id'] == 'launch')['foreground'] = [{'polygon': LADDER_SILL}]
# First-room panel round 6 (the director: coming down the line she was drawn over the launch's hull as if through its
# keel, the line painted down the hull's face): the hull, seen from below, stands in front of her, so she comes down
# its far side and onto the line under the keel (the painted line's run over the hull is filled in by build_rooms.py);
# going up she goes behind it. Read off backgrounds/source/descent_low.png (game pixels x2, y x2.667), to the frame's top
DESCENT_HULL = [[350, 0], [642, 0], [628, 24], [626, 40], [620, 56], [614, 68], [606, 82], [600, 90], [590, 100],
                [580, 104], [572, 110], [560, 115], [406, 115], [394, 110], [384, 104], [376, 96], [368, 85],
                [362, 72], [358, 56], [356, 40], [354, 24]]
next(v for v in views if v['id'] == 'descent')['foreground'] = [{'polygon': DESCENT_HULL}]
# The launch's two gulls (first-room panel, Dec 27 2026: they showed a name and said only "Gull."): things, like the
# reef's creatures, answering where she stands; a Hand sends that one off on the wind, back next visit (stateless).
GULL_LINES = ("A gull, waiting to see whether I'm lunch.",
              "I flap a glove at it. It takes the hint, and the wind.",
              "\"Not today.\" It screams back. Gulls always get the last word.")
GULL_FLEE = {170: ([(60, 70), (-40, 30)], 2.2, 'left'), 700: ([(820, 40), (1000, 0)], 2.2, 'right')}
# First-room panel round 9 (the director: "I flap a glove at it" while she stood still): she flaps her glove up at it
# twice where she stands (her own glove_up frame and her standing frame, turned toward the gull's side of the deck) as
# it goes off on the wind. Presentation only.
GULL_FLAP = lambda facing: {'type': 'play_pose', 'facing': facing,
                            'steps': [{'sprite_set': 'glove_up', 'seconds': 0.3}, {'sprite_set': 'idle', 'seconds': 0.2},
                                      {'sprite_set': 'glove_up', 'seconds': 0.3}, {'sprite_set': 'idle', 'seconds': 0.2}]}
# the reef's life: small animated creatures in the water of every room under the sea (props, no clicks)
# (owner, Dec 19 2026: "some more NPC kind of fish things"): build_sea_life.py's swimmers patrol a beat in place
# (their sheets carry the swim and the turn, so nothing moves in the game's state), the old gulls, turtles, ray and
# little yellow fish stay. (sprite, x, y, flip), x, y its bottom-centre.
LIFE = {
    'launch': [('gull', 170, 120, False), ('gull', 700, 90, True)],
    'descent': [('turtle', 770, 250, True), ('jacks', 300, 250, False), ('barracuda', 700, 360, False),
                ('jelly', 610, 200, False)],
    'bow': [('ray', 690, 170, False), ('jacks', 560, 130, True), ('parrotfish', 200, 470, False)],
    # round 15 (the polish lead): the angelfish swam dark on the dark hull into the item strip; up in the light shaft
    'promenade': [('fish', 110, 210, False), ('angelfish', 450, 330, True), ('jelly', 120, 120, False)],
    'funnel': [('jacks', 420, 120, False), ('parrotfish', 760, 520, True), ('fish', 300, 170, False)],
    'stern': [('turtle', 880, 150, True), ('barracuda', 190, 270, False)],
    # round 16 (the panel: the angelfish read dark on the dark rail by the stair): it swims across the porthole's
    # bright glass, its dark body and yellow fins a silhouette there
    # round 17 (the polish lead: its swim ran out over the porthole's brass rim): its own short swim
    # (angelfish_port, build_sea_life.py), kept inside the glass
    'staircase': [('angelfish_port', 342, 334, True), ('fish', 300, 420, False)],
    'ballroom': [('jacks', 470, 150, False), ('fish', 340, 330, False)],
    'cabin14': [('fish', 600, 260, True)],
    'dining': [('angelfish', 450, 210, False)],
    'galley': [('fish', 260, 160, False)],
    'music': [('fish', 560, 170, True)],
    'purser': [('fish', 820, 140, False)],
    'wireless': [('parrotfish', 640, 140, False), ('fish', 740, 230, True)],
    'bridge': [('jacks', 470, 120, True)],
    'hold': [('fish', 520, 220, True), ('fish', 700, 300, False), ('lobster', 560, 676, True)],
    'engine': [('fish', 360, 120, False)],
    'boiler': [('fish', 420, 560, True)],
    'stokehold': [('fish', 600, 200, True), ('jelly', 330, 160, False)],
}
LIFE_NAMES = {'fish': 'Fish', 'turtle': 'Turtle', 'ray': 'Ray', 'gull': 'Gull', 'jacks': 'Jacks',
              'angelfish': 'Angelfish', 'angelfish_port': 'Angelfish', 'parrotfish': 'Parrotfish', 'barracuda': 'Barracuda', 'jelly': 'Jellyfish',
              'lobster': 'Lobster', 'octopus': 'Octopus'}
# The reef under the launch is the first water a player stands in (owner, Dec 20 2026: "I want to be able to eye and
# hand or whatever the sea turtle in the first water scene"): its four creatures are things, not scenery. Each shows
# its name under the cursor and answers Look, Hand and Talk where she stands (advkit `creature`, stateless: nothing
# for the saves or the soft-lock search). A Hand sends the turtle gliding off over the plates (object `leave`); she
# is back on Ida's next visit. Captions until a voice batch. Listed last in the view, over the plates' and the far
# liner's boxes, with a click pad (`hit_min`) for the small ones.
REEF_LIFE = {
    'turtle': ('Sea turtle', 'A sea turtle, rowing through the light.', 40,
               "A sea turtle, rowing through the light shafts with all the time in the world. Hers is the only "
               "unhurried job on this reef.",
               "I put a glove out. She tips one flipper, banks round me like a tram on a corner, and rows off over "
               "the plates. No offence taken, I think.",
               "\"Good morning. Have you seen a ship?\" One old eye, and no answer. She has seen every ship.",
               ([(520, 150), (-90, 70)], 5.5, 'left')),
    'jacks': ('Jacks', 'A school of jacks.', 30,
              "A school of jacks, turning all at once like a flag in the wind. Silver, then gone, then silver.",
              "I reach out, and the whole school is somewhere my glove isn't. Good drill. Better than the Corbetts'.",
              "\"Carry on.\" They do. Nobody down here needs my leave.",
              ([(170, 190), (-150, 130)], 2.0, 'left')),        # Dec 21 2026: the school darts off as she reaches
    'barracuda': ('Barracuda', 'A barracuda, hanging still.', 30,
                  "A barracuda, hanging still over the plates with his jaw stuck out like a magistrate's. He's "
                  "watching my brass.",
                  "No. He likes bright things, and my helmet is the brightest thing on this reef. I keep my hands "
                  "to myself.",
                  "\"I'm only passing through.\" He doesn't blink. They can't, Teo says, which doesn't help.", None),
    'jelly': ('Jellyfish', 'A jellyfish, pulsing past.', 34,
              "A jellyfish, opening and closing like a lady's parasol on its way down.",
              "Teo's rule: nothing down here that looks like lace gets touched. I let it pulse past.",
              "\"After you.\" It has no ears and no hurry.",
              ([(625, 130), (660, -50)], 6.0, 'right')),       # Dec 21 2026: it pulses up past her and away
}
# her boots left where she unclipped them (BOOTS_DOWN): one pair a room she can float in, drawn on the floor layer
# (she floats in front), hidden until put down and gone again once she clips on (`visible_when`); in the file at the
# room's own spot, never seen there (every way afloat into a room puts them down or away first)
BOOTS_PROPS = []
for v in views:
    if v['id'] in FLOAT_ROOMS and have('sprites/prop_boots.png'):
        BOOTS_PROPS.append(prop(f"boots_{v['id']}", 'Her boots', v['character']['x'], v['character']['y'],
                                S('prop_boots', pass_through=True), visible=False, layer='floor',
                                visible_when=[AFLOAT], walk_to={'x': v['character']['x'], 'y': v['character']['y']}))
        v['objects'].insert(0, f"boots_{v['id']}")
LIFE_OBJS = []
for v in views:
    for n, (spr, x, y, flip) in enumerate(LIFE.get(v['id'], [])):
        if not have(f'sprites/{spr}.png'):
            continue
        if v['id'] == 'descent' and spr in REEF_LIFE:
            name, desc, hit, look, hand, talk, flee = REEF_LIFE[spr]
            o = creature(f'descent_{spr}_{n}', name, desc, (x, y), SAY(look), SAY(hand), SAY(talk),
                         S(spr, pass_through=False, hit_min=hit, **({'flip': True} if flip else {})),
                         room='descent', flee=flee, stateless=True, fx=() if flee else SFX('blub'))[0]
            LIFE_OBJS.append(o)
            v['objects'].append(o['id'])
            continue
        if v['id'] == 'launch' and spr == 'gull':
            look, hand, talk = map(SAY, GULL_LINES)
            o = creature(f'launch_gull_{n}', 'Gull', 'A gull on the wind.', (x, y), look, [GULL_FLAP(GULL_FLEE[x][2]), hand], talk,
                         S(spr, pass_through=False, hit_min=30, **({'flip': True} if flip else {})),
                         room='launch', flee=GULL_FLEE[x], stateless=True)[0]
            LIFE_OBJS.append(o)
            v['objects'].append(o['id'])
            continue
        o = prop(f'{v["id"]}_{spr}_{n}', LIFE_NAMES[spr], x, y,
                 S(spr, pass_through=True, **({'flip': True} if flip else {})))
        LIFE_OBJS.append(o)
        v['objects'].insert(0, o['id'])

# First-room panel round 3 (the designer and the polish lead): a Move on far scenery walked her to the clicked spot,
# clamped into the deck's back corners (wedged by the pump's wheel, her helmet in the phonograph's horn). The far
# things (the island, the Corbetts' launch, the wheelhouse, the gulls) answer Move where she stands with the launch's
# own voiced Move line; the near ones (the pump, the bench, the phonograph, Teo, Odile) walk her to their stand spot
# and nothing more. Presentation only: no state.
# First-room panel round 4 (the player and the polish lead: the walk to a near thing ended in silence, where every other
# verb on it is answered): each near thing has its own line once she gets there (batch v18, Emese)
LAUNCH_FAR = ('island', 'corbett_launch', 'wheelhouse')
LAUNCH_NEAR_MOVE = {
    'teo': "Teo moves for nobody while he's pumping.",
    'odile': "I'll leave Miss Marchand in the one dry spot on deck.",
    'phonograph': "Teo's phonograph stays lashed to its crate.",
    'pump': "That pump's bolted down, and Teo with it.",
    'tools_bench': "They're coming down with me, not across the deck.",
}
# First-room panel round 6 (the critic: "That's staying put" on a gull, which flies, and on a launch under way): the
# gulls and the Corbetts' launch answer Move in their own words, still where she stands (batch v20, Emese)
LAUNCH_FAR_MOVE = {
    'gull': "A gull goes where the wind and the fish say. Not where I say.",
    'corbett_launch': "If I could shove the Corbetts' launch out to sea from here, I would.",
    # round 8 (the critic: the island and the wheelhouse still said the stock "That's staying put"): batch v22, Emese
    'island': "Move an island? I can barely move in these boots.",
    'wheelhouse': "Teo built that wheelhouse round his kettle. It isn't going anywhere.",
}
# First-room panel round 9 (the critic: "Nobody out there can hear me over the pump." answered Talk on the phonograph,
# the wheelhouse and the bench, all a few steps off on deck): the near things answer Talk in their own words, where she
# stands; "out there" stays for the island, the Corbetts' launch and the open deck (batch v23, Emese)
LAUNCH_NEAR_TALK = {
    'phonograph': "Teo talks to it on long days. It never answers him either.",
    'wheelhouse': "Teo's kettle is in there. It's the only thing aboard that whistles back.",
    'tools_bench': "The hammer does my talking down there. Two taps, all's well.",
    'pump': "Keep turning, old girl. Every breath I take down there is yours.",
    'ladder': "Fifteen fathoms down. The sea doesn't do conversation.",
}
for _o in launch_objs:
    if _o['id'] in LAUNCH_NEAR_TALK:
        _o['interactions'].append({'verb': 'talk', 'in_place': True, 'then': [SAY(LAUNCH_NEAR_TALK[_o['id']])]})
for _o in [*launch_objs, *LIFE_OBJS]:
    if _o['id'] in LAUNCH_FAR or _o['id'].startswith('launch_gull_'):
        _far = LAUNCH_FAR_MOVE.get('gull' if _o['id'].startswith('launch_gull_') else _o['id'], LAUNCH_FALLBACKS['move'][0])
        _o['interactions'].append({'verb': 'move', 'in_place': True, 'then': [SAY(_far)]})
    elif _o['id'] in LAUNCH_NEAR_MOVE:
        _o['interactions'].append({'verb': 'move', 'then': [SAY(LAUNCH_NEAR_MOVE[_o['id']])]})
    # first-room panel round 3: the hammer on a gull answered with the generic "Hitting that won't say anything
    # useful."; a gull's own line for any item (batch v17, Emese)
    if _o['id'].startswith('launch_gull_'):
        _o['fallbacks'] = {'use_item': ["It's a gull. It'd only take it."]}

# Characters that react to every item a player can hold, not only the ones with their own answer: an object's
# catch-all `fallbacks` line carries no effects, so these get a use_item row per item (added once the items exist,
# below): object id -> the effects for any item it has no row for.
EVERY_ITEM = {'sully_charge': lambda: [*SULLY_TURN, SAY(SULLY_ITEM)]}

# ── the tenants (round 7): a creature of its own in each interior, and the funnel's hawksbill, each answering ──────
# Look, Hand, Talk, the hammer and the knife (Ground Rule 25: a joke or a payoff each, never padding). The reaction
# is the start of the sprite's own loop (build_tenants.py: tucked in, the stripes, claws up, ducked, puffed, ink),
# replayed by play_animation: nothing is shown or hidden, so the soft-lock search and the saves never see a tenant.
# Their lines are captions until the next voice batch.
# A tenant with a job (round 8) also takes `jobs`: (verb, line, conditions) answered first while they hold, the
# same reaction pointing at a clue in its room. They read state the room already has and set nothing.
def TENANT(id, name, view_id, at, spr, look, hand, talk, item_line, stand, sound='blub', flip=False, jobs=(),
           reach=False, touch=False):
    # Dec 21 2026: a reaction of its own for each verb (a Hand and the items the big one, a Talk a gentler one), no
    # longer one reaction for all of them at the head of the idle loop (sprites/tenant_reactions.json)
    react = lambda r, line: [*REACTS(id, spr, r), *SFX(sound), SAY(line)]
    # round 13: a Talk marks `talked_<id>`, read only by the "every tenant" secret (setting.secrets), never by a
    # condition, so the soft-lock search never carries it
    heard = [SF(f'talked_{id}')]
    o = obj(id, name, look.split('.')[0] + '.', at[0], at[1], 1, 1, [
        *[I(verb, react(verb, line) + (heard if verb == 'talk' else []), when) for verb, line, when in jobs],
        I('look', SAY(look)),
        # polish round 4 (the teacup: "I tap the cup" with her glove at the table's foot): `reach` sends her glove out
        # afloat (grab_float, from a TWO_SPOTS spot where it lands on the thing) and the reaction plays as it arrives
        # polish round 6 (booted, "I touch it" to the puffer with both arms at her sides): `touch` puts her arm out
        # in boots (grab_high, from her stand spot facing it) and the reaction plays as it gets there
        I('hand', [IF([AFLOAT], [{'type': 'play_pose', 'facing': reach if isinstance(reach, str) else 'right', 'steps': [
                      {'sprite_set': 'grab_float', 'seconds': 1.6, 'at_frame': 1,
                       'effects': [*REACTS(id, spr, 'hand'), *SFX(sound)]}]}],
                      [*REACTS(id, spr, 'hand'), *SFX(sound)]), SAY(hand)] if reach else
                  [IF([AFLOAT], [{'type': 'play_pose', 'facing': stand[2], 'steps': [
                          {'sprite_set': 'dip_float', 'seconds': 0.4},
                          {'sprite_set': 'dip_float', 'seconds': 1.6, 'effects': [*REACTS(id, spr, 'hand'), *SFX(sound)]}],
                        'replay_speed': 1}] if touch == 'dip' else [*REACTS(id, spr, 'hand'), *SFX(sound)],
                      # polish round 7 (the conger peeks from a pipe at floor level and her glove went out at
                      # shoulder height over it): touch='kneel' kneels, the kneel's hand held out at the pipe's mouth
                      # (KNEEL_TOUCH: her kneel sheet as a pose prop, placed by kneel_touch_props)
                      [{'type': 'play_pose', 'steps': [
                          {'object': f'{id}_kneel', 'seconds': 0.6},
                          {'object': f'{id}_kneel', 'seconds': 1.6, 'effects': [*REACTS(id, spr, 'hand'), *SFX(sound)]}],
                        'replay_speed': 1}] if touch == 'kneel' else
                      [{'type': 'play_pose', 'facing': stand[2], 'steps': [
                          {'sprite_set': 'grab_high', 'seconds': 0.4},
                          {'sprite_set': 'grab_high', 'seconds': 1.6, 'effects': [*REACTS(id, spr, 'hand'), *SFX(sound)]}],
                        'replay_speed': 1}]),     # the touch is the point: never hurried on a second try
                   SAY(hand)] if touch else react('hand', hand)),
        I('talk', react('talk', talk) + heard),
        U('hammer', react('item', item_line)),
        U('knife', react('item', item_line)),
    ], sprite=S(spr, **({'flip': True} if flip else {})), walk_to=stand, look_range=False, talk_range=False,
        fallbacks={'use_item': item_line})
    EVERY_ITEM[id] = lambda: react('item', item_line)
    return view_id, o


# the teacup's near rim on the dining table (tenant_teacup: 32 units wide, 35 tall, its foot at 690,345). Polish round
# 5 (afloat her torso lay across the tablecloth's edge and the upturned chair's legs): her glove at the cup's upper
# rim, from the table's right end facing left (from the left her body lay over the cloth's whole near end): her body
# floats out over the cloth's corner and in front of the steel door, clear of the chairs
TEACUP_RIM = (708, 316)
KEEPSAKES = KEEP_ITEMS
# Round 15 (the designer): "A breath from 1901" was on the route (every first play found it), "Played fetch" was the
# only way to the watch (a counted keepsake) and "A full net bag" repeated the keepsake count. Now every secret is an
# off-route, inconsequential deed read from flags the game already sets and nothing else reads to decide anything
# (route-check fails on a secret the winning route finds: metadata.lint.secrets_off_route).
SECRETS = [
    {'id': 'papers', 'title': "Read the ship's last papers",    # the deck plan, the luggage tag, the spike, the telegraph
     'when': [F('read_plan'), F('read_tag'), F('read_spike'), F('saw_telegraph')]},
    {'id': 'crane', 'title': "Wanting a crane", 'when': [F('heavy_said')]},     # Teo's line on a bag of nine
    # first-room panel round 5 (the designer): a second look in the launch's wheelhouse, before the dive or after
    {'id': 'teo_tin', 'title': "Teo's sweetheart", 'when': [F('teo_tin')]},
    {'id': 'tenants', 'title': "Neighbourly",     # round 14: named by the deed, not its recipe
     'when': [F('talked_reef_turtle')] + [F(f'talked_{t}') for t in (
         'tenant_teacup', 'tenant_cuttlefish', 'tenant_crab', 'tenant_eel', 'tenant_seahorse', 'tenant_puffer',
         'tenant_octopus', 'tenant_lobster')]},
]

TENANTS = [
    TENANT('tenant_teacup', 'Hermit crab', 'dining', (690, 345), 'tenant_teacup',
           "A hermit crab has moved into a first-class teacup, gold rim and all. Better lodgings than the stokers "
           "ever had.",
           "I tap the cup. In he goes, claws last, and the cup rocks on the table. He'll be out again when I've gone.",
           "'Good morning.' He tucks himself away in the cup. Then one claw comes out again, which I take as a "
           "welcome.",
           "Evict a crab from a teacup? Even the Line wouldn't stoop to that. He's in the cup before I've lifted it.",
           (640, 570, 'up'), sound='skitter', reach='left'),     # polish round 5: reached from the table's right end
    TENANT('tenant_cuttlefish', 'Cuttlefish', 'music', (270, 380), 'tenant_cuttlefish',
           "A cuttlefish hovering over the piano keys, rippling its fin like a player's fingers. Odile would have "
           "liked him.",
           "I reach for him and he goes black and white in stripes, like the keys under him, and backs off. Point "
           "taken.",
           "'Play something.' He flashes his stripes at me. A critic.",
           "He flashes black and white at it and backs off over the keys. Nothing I hold interests him.",
           (380, 620, 'left'), touch=True),
    TENANT('tenant_crab', 'Red crab', 'bridge', (322, 338), 'tenant_crab',
           "A red crab has the wheel. He holds her steadier than the last man did.",
           "He throws both claws up at me. Mutiny on the bridge. I let him keep her.",
           "'Steady as she goes, Captain.' Up go both claws. Not the order he wanted.",
           "He snaps both claws up at it. He's held this bridge since 1901 and he isn't handing it over.",
           (320, 610, 'up'), sound='skitter',
           # his job: he clacks at the chart table, where the log's loose page waits (a bonus keepsake)
           jobs=[('hand', "Up go both claws, and he clacks them at the chart table, where the log lies open. A "
                          "page in it sticks out. Even the crab can see it.", [NF('log_taken')]),
                 ('talk', "'Steady as she goes.' He clacks at the chart table behind me, as if the log were his "
                          "to keep and a page in it were out of order.", [NF('log_taken')])]),
    TENANT('tenant_eel', 'Conger eel', 'engine', (420, 600), 'tenant_eel',
           "A conger eel lives in an old pipe stub by the cage, grey as the iron. He watches me with one round eye.",
           "I hold out my glove and he sinks into his pipe like a sword into its scabbard. Later the eye comes back.",
           "'Hello down there.' Down he goes into the pipe. Shy, for something with that many teeth.",
           "He ducks into his pipe before I'm halfway there. I'd do the same.",
           # round 14 (the `reaction hidden` lint): at (430, 650) facing up her boots-on body stood in front of his
           # pipe and he ducked out of sight behind her; beside it, facing it, his dive shows
           (484, 650, 'left'), touch='kneel'),
    # polish round 7: up on the mattress's front edge (it hung from the bunk's side board, where afloat she could only
    # reach it low across the blanket's hem)
    TENANT('tenant_seahorse', 'Seahorse', 'cabin14', (652, 452), 'tenant_seahorse',
           "A seahorse, holding on to the coral by its tail as if the cabin might still roll. Small, gold and very "
           "dignified.",
           "I reach out and it turns its back on me, slowly, like a duchess.",
           "'Was this your cabin?' It turns away, as if I'd asked its age.",
           "It turns its back on that, the way a duchess turns from a tradesman.",
           # polish round 6: her glove at its near side; round 8: afloat she reaches down to it (dip_float)
           (582, 623, 'right'), touch='dip'),
    # polish round 5: the puffed frame drawn twice the calm fish's size (build_tenants.py puffed_ball), on a canvas 9
    # cells taller, both lined up on the calm fish's centre: 12 units lower keeps the calm fish where it swam
    TENANT('tenant_puffer', 'Pufferfish', 'boiler', (800, 512), 'tenant_puffer',
           "A pufferfish dawdling by the boiler's end, spotted like a thrush's egg. Teo says they're poison right "
           "through.",
           "I touch it and it swells into a prickly ball twice its size, glaring. I take my glove back.",
           "'Boo.' It puffs up. Then it lets the water out with a look, and goes back to dawdling.",
           "It blows itself up into a ball of spines at the sight of that. Nobody's getting poisoned today.",
           (760, 650, 'right'), touch=True),
    TENANT('tenant_octopus', 'Octopus', 'galley', (560, 356), 'tenant_octopus',
           "An octopus has made her nest on the range, under the copper pans. She's had the kitchen to herself "
           "since 1901, and arranged it the way she likes.",
           "She squirts a cloud of ink and is gone in it. When it thins she's back on the range, looking at me as "
           "if I'd come in without knocking.",
           "'Sorry to barge in.' A puff of ink. Apology not accepted.",
           "Ink, all over the stove. She's quicker than any cook.",
           (520, 640, 'up')),
    TENANT('tenant_lobster', 'Spiny lobster', 'purser', (222, 228), 'tenant_lobster',
           "A spiny lobster on top of the pigeonholes, feelers out over the post. The office has a new clerk.",
           "He backs off with a rattle and waves his feelers at me. Office hours are over.",
           "'Any letters for Marchand?' He backs away into the dark. No forwarding address.",
           "He scuttles back out of reach, feelers twitching. The post is safe with him.",
           (250, 690, 'up'), sound='skitter', flip=True,
           # his job: backed off, his feelers wave at the ledger on the desk below, the safe's clue
           jobs=[('hand', "He backs off the pigeonholes with a rattle and waves his feelers down at the ledger on "
                          "the desk, like a clerk who wants the accounts looked at.", [NF('page_taken')]),
                 ('talk', "'Any letters for Marchand?' He backs off and points both feelers at the ledger below "
                          "him. Ask the accounts.", [NF('page_taken')])]),
]
TENANT_OBJS = []
for vid, o in TENANTS:
    TENANT_OBJS.append(o)
    v = next(v for v in views if v['id'] == vid)
    v['objects'].insert(len(v['objects']) - 1, o['id'])     # last before Ida: a small thing takes the click

# the funnel's old hawksbill (round 7: "a small character with one purpose on the reef"): she roosts on the funnel and
# noses at the air hose. A Hand nudges her off (she drifts away and settles back: her loop's start); the dining
# saloon's spoon, flashed at her, sends her nosing into the sand under the funnel's lip, where she turns up a brass
# button off Anton's jacket (a bonus keepsake). Never on the way to the win; the spoon stays in Ida's hand.
TURTLE_OBJS = [
    obj('reef_turtle', 'Hawksbill turtle', 'An old hawksbill turtle on the funnel.', 390, 335, 1, 1, [
        I('look', SAY("An old hawksbill, roosting on the funnel, nosing at my air hose as if it might be weed. "
                      "Teo says a turtle will chase anything that flashes."), [NF('button_found')]),
        I('look', SAY("The old hawksbill, back on her funnel, very pleased with herself.")),
        I('hand', [*REACTS('reef_turtle', 'tenant_turtle', 'hand'), *SFX('blub'),
                   SAY("I push her off my hose with the flat of my glove. She drifts off with one lazy stroke, and "
                       "settles back where she was.")]),
        I('talk', [*REACTS('reef_turtle', 'tenant_turtle', 'talk'), *SFX('blub'), SF('talked_reef_turtle'),
                   SAY("'That's my air you're chewing.' She drifts off a little way, offended, and comes back.")]),
        U('spoon', [*REACTS('reef_turtle', 'tenant_turtle', 'hand'), *SFX('blub'), SF('button_found'), SHOW('brass_button_obj'),
                    SAY("I flash the spoon at her. She noses after it, loses interest, and noses into the sand "
                        "under the funnel's lip instead. Up comes something that glints.")], [NF('button_found')]),
        U('spoon', SAY("She's had her treasure hunt for today.")),
        U('hammer', [*REACTS('reef_turtle', 'tenant_turtle', 'hand'), SAY("Hit a turtle? She drifts off before I could, as if she knew.")]),
        U('knife', [*REACTS('reef_turtle', 'tenant_turtle', 'talk'), SAY("She drifts out of reach of the blade, unhurried. Fair enough.")]),
    ], sprite=S('tenant_turtle', flip=True), walk_to=(470, 600, 'up'), look_range=False, talk_range=False,
        fallbacks={'use_item': "She noses at it once and loses interest. It doesn't flash enough."}),
    obj('brass_button_obj', 'Brass button', 'A brass button in the sand.', 0, 0, 1, 1, [
        I('look', SAY("A brass uniform button, an anchor on its face, turned up out of the sand by the turtle.")),
        I('hand', [ADD('brass_button'), HIDE('brass_button_obj'), SCORE('brass_button', 1, bonus=True), *KEEP_NOTE,
                   *SFX('item_pickup'),
                   SAY("The Line's anchor on its face, and a thread of blue serge still in the shank: off an "
                       "engineer's jacket. Anton went over the side in his. I'll take it to Odile.")]),
    ], sprite=S('prop_brass_button'), visible=False, walk_to=(560, 650, 'up'), look_range=False),
]
EVERY_ITEM['reef_turtle'] = lambda: [*REACTS('reef_turtle', 'tenant_turtle', 'item'), *SFX('blub'),
                                     SAY("She noses at it once and loses interest. It doesn't flash enough.")]
fv = next(v for v in views if v['id'] == 'funnel')
for o in TURTLE_OBJS:
    fv['objects'].insert(len(fv['objects']) - 1, o['id'])
TENANT_OBJS += TURTLE_OBJS

for v in views:
    if v['id'] == 'stern':
        v['walk_area']['zones'] = [{'flag': 'moray_door', 'region': MORAY_DOOR}]
        # polish round 1 (the open item strip sat over the moray's hole, a warned death, and the hawksbill): the
        # tray folds to its tab here (`items_tray`, presentation only)
        v['items_tray'] = 'folded'
for v in views:
    if v['id'] == 'sunset':
        # the win picture without the far launch (build_rooms.py): the Corbetts' launch comes in as a sprite
        v['background_file'] = next(f for f in ('backgrounds/sunset.webp', 'backgrounds/win.webp',
                                                'backgrounds/launch.webp') if have(f))
        # round 17 (the panel: the talk box sat over Ida's boots, and over Odile's lap): everyone in the finale stands
        # on the deck's foot and the sky is empty, so its lines go up there (the launch alongside is right of the box)
        v['subtitle_position'] = 'top'
    if v['id'].startswith('closeup_'):
        v['hints'] = []

# ── items ────────────────────────────────────────────────────────────────────────────────────────────────────────
def it(id, name, desc, look, **kw):
    return item(id, name, desc, look, icon_file=f'items/{id}.png', **kw)


items = [
    it('hammer', 'Signal hammer', "Two taps, all's well; three, haul me up.",
       "A brass-headed signal hammer. Two taps, all's well; three, haul me up. Iron carries sound for miles."),
    it('knife', 'Diving knife', "Teo's father's, and sharper than it looks.", "A diver's knife, heavy and sharp. Teo's father's."),
    it('photograph', "Odile's photograph", 'Odile at seven, in the door of cabin 14.', [CLOSE('closeup_photo')]),
    it('clamp', 'Hose clamp', 'For a weeping coupling.', "A brass clamp to screw over a weeping coupling. "
                                                     "The coupling's behind my helmet: use it on myself."),
    {**it('leak', 'Leaking hose', 'My air, bubbling out behind my helmet.',
          "My hose coupling, weeping bubbles behind my helmet. Every bubble is air I'm not breathing. Teo's clamp, "
          "from his basket line, goes over it."),
     'wearable': {'slot': 'leak', 'sprite_file': 'sprites/leak_bubbles.png', 'frame_width': 9, 'frame_height': 18,
                  'scale': 2.0, 'anchor': 'hose', 'pivot': [4, 17], 'auto_equip': True},
     'fallback': ["It's my own hose that's leaking, behind my helmet. The clamp goes there."]},
    {**it('lamp', 'Electric lamp', 'A white circle on a cable.',
          "A Davis electric lamp on a cable, clipped to my breastplate. It makes the dark a little smaller."),
     'wearable': {'slot': 'chest', 'sprite_file': 'sprites/lamp_on.png', 'frame_width': 6, 'frame_height': 10,
                  'scale': 2.0, 'anchor': 'chest', 'pivot': [3, 3]}},
    it('pomme', 'Pomme', "Odile's rag doll, heavy in the middle.", "A rag doll with a red bow and button eyes. Heavier than a doll "
                                              "should be, in the middle."),
    it('store_key', 'Store key', "'Eng. Store', on a brass tag.", "A brass key on a tag: 'Eng. Store'. Sewn into a doll "
                                                          "by her father."),
    it('crowbar', 'Tyre lever', "Long, flat, and as good as a crowbar.", "A tyre lever from the Daimler's tool roll. As good "
                                                            "as a crowbar."),
    it('spanner', 'Spanner', "Anton's, made for big bolts.", "Two feet of forged steel, 'A.M.' stamped on the "
                                                              "handle. Made for big bolts."),
    it('lard', 'Lard', 'A mess tin of galley grease.', "Lard from the galley crock, packed in a mess tin. "
                                                              "It should loosen anything rusted."),
    it('ledger_page', 'Ledger page', "The purser's note on how he set the safe.", [CLOSE('closeup_ledger')]),
    it('oilskin', 'Oilskin pouch', "Tarred silk, dry inside.", "Tarred silk, waterproof. For ship's papers "
                                                                  "in the boats. Dry inside."),
    it('sealed_cylinder', 'The cylinder', "Anton's last words, dry in oilskin.",
       "Anton Marchand's cylinder and his note, 'For my Odile', folded dry in the purser's oilskin."),
    it('morse_card', 'Morse card', "Every letter in dots and dashes.", [CLOSE('closeup_morse')]),
    it('spoon', 'Silver spoon', 'It flashes when it turns.', "A silver spoon with the Line's crest, polished bright "
                                                          "by the sand. It flashes when it turns."),
    it('pocket_watch', 'Gold watch', "Anton's watch, stopped at eleven fifty-two.", "'A.M., from his shipmates, 1899.' Stopped at "
                                                              "eleven fifty-two."),
    it('locket', 'Locket', "Her mother's, kept in the purser's safe since 1901.", "A silver locket: a woman's photograph, and a curl of a child's "
                                               "hair. The envelope said 'Cabin 14'."),
    it('log_page', 'Log page', 'The bridge log, in a different ink.', [CLOSE('closeup_log')]),
    it('brass_button', 'Brass button', "Off an engineer's jacket, the Line's anchor on it.",
       "A brass uniform button with the Line's anchor on its face, and a thread of blue serge in the shank. The "
       "turtle found it under the funnel. Anton's, or I'm a herring."),
    it('cap_badge', 'Cap badge', "'S. Corbett, 14', scratched on the back.",
       "A cabin boy's brass cap badge, a wreath round an anchor, with 'S. Corbett, 14' on the back. From the "
       "stokehold, where Anton pulled him out."),
]
ITEM_FALLBACK = {
    'hammer': "Hitting that won't say anything useful.",
    'knife': "Nothing there that needs cutting.",
    'photograph': "The photograph's for finding her cabin.",
    'clamp': "The clamp is for my own hose.",
    'pomme': "Pomme goes home to Odile.",
    'store_key': "It's for the engine room's store.",
    'crowbar': "Nothing there to lever.",
    'spanner': "No bolts on that.",
    'lard': "No reason to grease that.",
    'ledger_page': "The page is a riddle for the safe.",
    'oilskin': "The pouch is for keeping something dry.",
    'sealed_cylinder': "That stays wrapped, against my chest.",
    'morse_card': "The card's for reading, not using.",
    'spoon': "A spoon. Something down here likes shiny things.",
    'pocket_watch': "That's for Odile.",
    'locket': "That's for Odile.",
    'log_page': "That's evidence. It stays dry in my bag.",
    'lamp': "It's clipped on already.",
    'brass_button': "That's for Odile.",
    'cap_badge': "That goes back to the boy who lost it. He's a man now, on the Corbetts' launch.",
}
for i_ in items:
    if i_['id'] in ITEM_FALLBACK:
        fb = ITEM_FALLBACK[i_['id']]
        i_['fallback'] = [fb] if isinstance(fb, str) else list(fb)

COMBOS = [
    combo('clamp', 'leak', 'clamp', "", consumes=True, then=LEAK_FIX),
    combo('morse_card', 'hammer', 'hammer', "S is three dots, T one dash, O three dashes, P dot dash dash dot. I "
                                            "practise on my own helmet till Teo asks if I'm well.", consumes=False),
    combo('oilskin', 'sealed_cylinder', 'sealed_cylinder', "It's wrapped already.", consumes=False),
    combo('photograph', 'pomme', 'pomme', "The same doll, the same red bow. She hasn't aged a day.",
          consumes=False),
]

# ── puzzle widgets ──────────────────────────────────────────────────────────────────────────────────────────────
WIDGETS = [
    {'id': 'safe_lock', 'widget_type': 'keypad', 'presentation': 'overlay',
     'config': {'title': "Milner's patent safe", 'prompt': "Five brass dials, each 0 to 9.",
                'keys': list('1234567890'), 'columns': 5, 'code_length': 5, 'solution': '71888', 'look': 'wood',
                'fail_text': ["The handle won't move.", "Nothing. The tumblers sit tight.",
                              "Wrong. The purser's riddle has the number."],
                **({'press_sound': 'audio/dial.mp3'} if have('audio/dial.mp3') else {}),
                'reference': {'image': 'closeups/ledger_ref.png', 'when': [HAS('ledger_page')]}},
     'on_solve': [*SAFE_OPEN, SAY("Seven, for the Master's door. Eighteen eighty-eight, for the Line. The handle turns, "
                                  "and the door swings out on a cloud of silt.")],
     'max_attempts': 4,
     'on_max_fail': [SAY("I'm guessing. The purser's ledger should say how he set it.")]},
    # STOP on the hull, read off the card (Dec 22 2026, the owner: no timing or dexterity puzzles; "a memorization or a
    # clued sequence"): a keypad of a dot, a dash and a letter break, the Morse card beside the keys, no beat and no
    # clock. A wrong message just clears; after three, Teo offers to count it with her (the card on the hull).
    {'id': 'morse', 'widget_type': 'keypad', 'presentation': 'overlay',
     'config': {'title': 'S-T-O-P, on the hull',
                'prompt': "Four letters, the way the card has them: a dot, a dash, and a break between letters.",
                'keys': [{'value': '.', 'label': '•'}, {'value': '-', 'label': '—'}, {'value': '/', 'label': '|'}],
                'columns': 3, 'solution': list(MORSE_STOP), 'look': 'console',
                'fail_text': ["Garbled. Sully keeps working.", "Not that. The card has every letter.",
                              "Wrong again. One letter at a time, off the card."],
                **({'press_sound': 'audio/tap_short.mp3'} if have('audio/tap_short.mp3') else {}),
                'reference': {'image': 'closeups/morse_ref.png', 'when': [HAS('morse_card')]}},
     'on_solve': MORSE_SEQ,
     'max_attempts': 3,
     'on_max_fail': [SF('morse_card_f3'),
                     TEO("Ida. Hold the card up again and I'll count every one with you.")]},
]

# ── the patrol: Sully Corbett on the outside decks in the afternoon ─────────────────────────────────────────────
SULLY_PATROL = {
    'id': 'sully', 'when': [PHASE('afternoon')], 'period': 75, 'first_after': 25, 'warn_seconds': 7,
    **({'warn_sound': 'audio/helmet_hiss.mp3', 'enter_sound': 'audio/helmet_hiss.mp3'}
       if have('audio/helmet_hiss.mp3') else {}),
    'notice_seconds': 1.0,
    'warn_cue': {'shake': 1, 'color': [255, 210, 120]},
    'warn_message': "A hiss, and a dark shape coming along the hull: Sully Corbett's helmet. Hide, or get inside.",
    'sprite': S('sully'), 'shadow': {'width': 54, 'height': 9, 'opacity': 0.45, 'offset_y': -2},
    'stops': [
        {'views': ['stern'], 'enter': 0, 'leave': 10, 'path': [[1040, 600], [500, 600], [-90, 620]], 'flip': True},
        {'views': ['funnel'], 'enter': 10, 'leave': 20, 'path': [[1040, 620], [500, 600], [-90, 620]], 'flip': True},
        {'views': ['promenade'], 'enter': 20, 'leave': 30, 'path': [[1040, 620], [500, 600], [-90, 620]], 'flip': True},
        {'views': ['bow'], 'enter': 30, 'leave': 40, 'path': [[1040, 640], [700, 620]],
         'flip': True, 'fade_out': True},
    ],
    'on_caught': [IF([NF('sully_grace')],
                     [SF('sully_grace'),
                      SULLY("Varga. Go home. This is no place for a girl with a borrowed hammer."),
                      SAY("He shoulders past me and goes on. Next time he won't be so polite.")],
                     # up she goes on Teo's three pulls, hanging by her helmet, out of the top of the frame
                     [*SFX('whoosh'),
                      TRAVERSE([(480, -140)], 2.4, 'hauled', hide_at_end=True, then=[
                          DIE('Hauled Up', "Sully Corbett knots your hose to his own line and signals Teo three "
                                           "times. By the time you're down again the tide will have turned. His "
                                           "helmet hisses before he comes: hide, or go inside, until he's passed.",
                              **DEATH_SOUND)])])],
}

# ── meters ───────────────────────────────────────────────────────────────────────────────────────────────────────
meters = [
    {'id': 'air', 'label': 'Air', 'max': 10, 'initial': 10, 'cost_per_move': 1, 'color': '#9fe6ff',
     'active_when': [ANY(F('leak'), IN_ANY(DEEP))],
     'visible_when': [ANY(F('leak'), IN_ANY(DEEP), AIR_BELOW(10))],
     # the leak drains it on a timer (cycle leak_tick, event leak_drain) and the gauge glows red while it does
     'alert_when': [F('leak')],
     'warnings': [{'at': 3, 'message': "My breath is short and the helmet glass fogs. I want air: the shot line "
                                       "up, or the trapped air in the boiler room.",
                   **({'sound': 'audio/gasp.mp3'} if have('audio/gasp.mp3') else {})},
                  {'at': 1, 'message': "One breath left in the helmet, and it tastes of rubber. Air. Now.",
                   **({'sound': 'audio/gasp.mp3'} if have('audio/gasp.mp3') else {})}],
     'on_empty': [IF([NF('air_grace')],
                     [SF('air_grace'), CUE('fade_to_black', seconds=0.8, hold=1.4, fade_back=1.2), MSET('air', 4),
                      TEO("Ida! IDA! I'm pumping, girl, breathe!"),
                      SAY("I come to on my knees, gulping. Teo has pumped himself purple, and he can't do that "
                          "twice. Air, now: the shot line, or the bubble in the boiler room.")],
                     # after the walk in (a walk would cut the pose short): she gets two steps into the room
                     [DELAY(1.2, [*DIE_POSE('gasp', DEATH('Out of Air', "Teo pumps until his arms give out, but a hand pump can only "
                                                  "push so much air down fifteen fathoms of hose, and you've spent "
                                                  "it. The deep counts every room: go down with a full helmet, "
                                                  "and know where the air is."), lead=SFX('gasp'))])])]},
]

# ── the intro (setting.intro_scenes, about 28 s): 1901, the liner on the reef; the wreck now; 1922, the launch ──────
# Three shots that dissolve into each other like a film (owner, Dec 19 2026: "a couple scenes in the intro that blend
# together like a movie", 15-20 s, a few lines of back story so the player doesn't go in cold): the night sea where
# she steams in and sinks; a dissolve down through the water to her bow on the bottom as she lies now, the camera
# drifting along it; a dissolve up to the launch, the camera craning down from the sky to the deck as the game starts
# it (every sprite in place, so the cut to play adds only the HUD). The lines are the platform narrator's (Older Joe,
# the voice of every death card): captions now, each with its clip name in docs/voice/narrator_batch.json; a take
# installed at audio/voice/<clip>.mp3 is attached by NARR (and by its exact text, through voices.json).
NARRATOR_CLIPS = {}


def NARR(text, clip, **kw):
    """One of the narrator's opening lines: its caption, and its voice once audio/voice/<clip>.mp3 exists."""
    NARRATOR_CLIPS[text] = clip
    rel = f'audio/voice/{clip}.mp3'
    return {'text': text, **kw, **({'voice': rel} if have(rel) else {})}


LINER_L, LINER_D, REEF = S('liner_lit'), S('liner_dark'), S('intro_reef')
TURTLE = S('turtle')
WATERLINE_Y = 428   # the breaker line in intro_night.webp, in 960x720 units (the picture cover-fitted)
SEA_CAM_END = {'zoom': 1.85, 'x': 45, 'y': -15}   # on the liner at the strike (LINER_X, WATERLINE_Y), pan inside its clamp
# First-room panel round 8 (the director: the first ~3 s nearly black, the liner ~200 px wide at 1280, its lit funnel
# reading as a figure): the shot opens already close (1.6x) on her as she steams in from the left, in frame from the
# first frame, and follows her to the strike, pushing in to 1.85x, so the ship is about twice the size it was
SEA_CAM_START = {'zoom': 1.6, 'x': -170, 'y': -15}
LINER_FROM_X = 90   # her feet at the first frame (she was off the frame's left edge, at -200, for the first 1.5 s)
# first-room panel round 5 (the director: the shot barely moved for about 13 s): it eases back as it drifts along her,
# from close on the anchor to the bow whole, and holds 2 s less after the last line
BOW_CAM = ({'zoom': 1.35, 'x': -80, 'y': 20}, {'zoom': 1.1, 'x': 50, 'y': 0})
BOW_HOLD = 2.8
TURTLE_PATH = ([560, 120], [930, 190])   # its feet, in the water right of the bow's rail
# The strike (round 8): she steams in until her bow is over the reef's humps (her bow is 81 units ahead of her
# anchor at scale 2, the humps at 547-603), sinks there in about 3.6 s, and the shot dissolves half a second after
LINER_X = 525
SINK_FPS = 5.5
SINK_END = round(4.7 + (2 + LINER_D['columns']) / SINK_FPS, 2)
INTRO_MUSIC = 0.3   # the opening's music gain (the intro's own mixer; the rooms play it at music_volume)
INTRO = [
    {'background': 'backgrounds/intro_night.webp', 'fade_in': 0.8,
     **({'sound': 'audio/intro_night.mp3'} if have('audio/intro_night.mp3') else {}),
     # the ghost waltz from the first frame, the salon's piano as she steams in (the intro's mixer ducks it under
     # David); it plays on over her bow on the bottom, and the launch's shot turns to the folk band, which is handed
     # to the launch still playing
     **({'music': MUSIC_FILE['wreck'], 'music_volume': INTRO_MUSIC} if have(MUSIC_FILE['wreck']) else {}),
     # first-room panel round 3 (the critic and the director: the strike was a speck in a wide night sea): the wide
     # shot holds while she steams in, then pushes in on her as she strikes, about 1.4x on her bow over the humps,
     # so the sea she isn't in is cropped away by the time she goes under
     'camera': {'from': SEA_CAM_START, 'to': SEA_CAM_END, 'seconds': 5.4},
     # night (round 7: at 0.72 the painting's day sky read as dusk under "at night"; round 8: at 0.84 the screen was
     # nearly black and the day sky's dither rows banded through): the picture is graded to night itself
     # (build_intro_night.py: a smooth night sky, a moon, the sea moonlit), so no shade is laid over it; the stars
     # twinkle over the sky the closer camera shows (to the horizon at y 360)
     'effects': [{'type': 'particles', 'motion': 'twinkle', 'area': [0, 0, 960, 330], 'count': 40,
                  'color': [255, 255, 230], 'size': 2, 'alpha': 0.9},
                 {'type': 'shake', 'amount': 7, 'delay': 4.6, 'until': 5.4},
                 # the spray where her bow strikes the humps, dying as she goes under (round 8: it ran on over an
                 # empty sea)
                 {'type': 'particles', 'motion': 'rise', 'area': [500, WATERLINE_Y - 60, 160, 60], 'count': 30,
                  'color': [220, 240, 255], 'size': 3, 'alpha': 0.7, 'speed': 60, 'delay': 5.0, 'grow': 1.0,
                  'until': SINK_END, 'fade_out': 0.8}],
     # the liner's feet are its waterline (build_sprites.py cuts the hull there), set on the reef's breaker line in the
     # painting (picture row 640 of 1072): she steams in through the sea, never above it, and her sinking frames go
     # down through the same line in place, the sea swallowing her bow first
     'sprites': [
         {**{k: LINER_L[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'frame_rate')}, 'scale': 2.0,
          'at': [LINER_FROM_X, WATERLINE_Y], 'move': {'to': [LINER_X, WATERLINE_Y], 'seconds': 4.6}, 'until': 4.7,
          'fade': 0.05},
         {**{k: LINER_D[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'frame_rate')}, 'scale': 2.0,
          'at': [LINER_X, WATERLINE_Y], 'frames': [0, 0] + list(range(LINER_D['columns'])), 'loop': False,
          'frame_rate': SINK_FPS, 'delay': 4.7, 'fade': 0.05, 'spin': 3},   # she tips bow down as she goes
         # the Lantern Reef just awash where her bow strikes (build_intro_reef.py), drawn over her: she runs onto it
         {**{k: REEF[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'frame_rate')}, 'scale': 2.0,
          'at': [575, WATERLINE_Y + 6]},
     ],
     'sounds': [{'file': 'audio/intro_crash.mp3', 'delay': 4.55, 'volume': 0.5}] if have('audio/intro_crash.mp3') else [],
     'lines': [NARR("The Lantern Reef, 1901. The Marguerite took it at full speed, at night.", 'intro_narr_01',
                    pause=0.8)],
     'hold': SINK_END + 0.5, 'tail': 0.2, 'transition': 'dissolve', 'transition_seconds': 1.6},
    # down through the water: the liner as she lies now, the camera drifting along her bow, a turtle going by
    {'background': 'backgrounds/bow.webp',
     **({'loop': 'audio/ambient_reef.mp3'} if have('audio/ambient_reef.mp3') else {}),
     'camera': {'from': BOW_CAM[0], 'to': BOW_CAM[1], 'seconds': 10.0},
     # first-room panel round 3 (the critic: a cheerful sunlit reef under "Thirty-one drowned"): a cold, dim grade
     # over the bow through the toll, lifting as the shot goes on to "Twenty-one years on"
     'effects': [{'type': 'shade', 'color': [6, 18, 48], 'from': 0.5, 'to': 0.0, 'seconds': 9.5, 'direction': 'none'},
                 {'type': 'particles', 'motion': 'rise', 'area': [80, 120, 800, 520], 'count': 14,
                  'color': [220, 245, 255], 'size': 2, 'alpha': 0.55, 'speed': 22},
                 {'type': 'particles', 'motion': 'drift', 'area': [200, 0, 560, 520], 'count': 16,
                  'color': [220, 255, 245], 'size': 2, 'alpha': 0.3, 'speed': 6}],
     # first-room panel round 4 (the critic and the director: a cheerful turtle crossing the bow under "Thirty-one
     # drowned"): it comes in on the next line, "Twenty-one years on", as the grade lifts (`cue` line 2). Round 5 (the
     # director: it swam over the anchor's hawse pipe, brown on brown): across the open blue above her rail instead
     'sprites': [{**{k: TURTLE[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'frame_rate')},
                  'scale': 2.0, 'at': TURTLE_PATH[0], 'cue': 'line:2', 'delay': 0.2,
                  'move': {'to': TURTLE_PATH[1], 'seconds': 6.5}, 'fade': 0.6}],
     # the toll said over the drowned bow (round 8: it held the strike's shot 3 s past the sinking)
     'lines': [NARR("Thirty-one drowned. The inquiry blamed her engineer, who went down with her.", 'intro_narr_02',
                    pause=0.5),
               NARR("Twenty-one years on, she still keeps her secrets from the fish.", 'intro_narr_03', pause=0.6)],
     'hold': BOW_HOLD, 'tail': 0.3, 'transition': 'dissolve', 'transition_seconds': 1.6},
    # up into the noon: the launch, the camera craning down from the sky to the deck, everyone where play starts
    # (LAUNCH_SPRITES fills the sprites once the objects exist)
    {'background': 'backgrounds/launch.webp',
     **({'sound': 'audio/intro_splash.mp3'} if have('audio/intro_splash.mp3') else {}),
     **({'music': MUSIC_FILE['surface'], 'music_volume': INTRO_MUSIC} if have(MUSIC_FILE['surface']) else {}),
     **({'loop': 'audio/ambient_launch.mp3'} if have('audio/ambient_launch.mp3') else {}),
     'camera': {'from': {'zoom': 1.2, 'x': 0, 'y': -60}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 4.0},
     'lines': [NARR("Saint Ilse, 1922. Somebody is finally going down to ask her.", 'intro_narr_04', pause=0.6)],
     'hold': 4.6, 'tail': 0.3, 'transition': 'cut'},
]


def landing_sprites(adventure, view_id='launch'):
    """The intro's last shot drawn as play starts: every sprite object in the room shown at the start (no
    visible_when, or one false only once Pomme is home), at its place and rate, and Ida at the room's start spot on
    her idle sheet, so the cut to play adds only the HUD."""
    objs = {o['id']: o for o in adventure['objects']}
    view = next(v for v in adventure['views'] if v['id'] == view_id)
    out = []
    for oid in view['objects']:
        o = objs.get(oid)
        if not o or not o.get('sprite') or o.get('initially_visible') is False or oid == 'ida':
            continue
        if any(c.get('type') != 'flag_not' for c in o.get('visible_when', [])):
            continue                                        # shown only after something happens (Odile with Pomme)
        sp = o['sprite']
        out.append({**{k: sp[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'scale')},
                    'frame_rate': sp.get('frame_rate', 0), 'at': [o['position']['x'], o['position']['y']],
                    'fade': 0, **({'flip': True} if sp.get('flip') else {})})
    # first-room panel round 7 (the hose jumped onto her at the cut): the hose as the game draws it at the start, read
    # from the running game by build_hose_landing.py, under her (an intro scene draws no tether)
    if view_id == 'launch' and have('sprites/hose_landing.png'):
        out.append({'file': 'sprites/hose_landing.png', 'frame_width': 480, 'frame_height': 270, 'columns': 1,
                    'frame_rate': 0, 'scale': 2.0, 'at': [480, 720], 'fade': 0})
    ch, idle = view['character'], adventure['character']['sprite_sets']['idle']
    out.append({**{k: idle[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'rows', 'frame_rate', 'scale')},
                'row': idle['directions'].index('down'),        # the wake stands her facing us (as the game does)
                'at': [ch['x'], ch['y']], 'fade': 0})
    return out


# First-room panel round 6 (the critic: about 25 s of three people talking before the first click counts): her last
# sentence ("Whatever he left down there, bring it up before they blast.") cut, the same take ending at "never came."
# (voice_takes.json `end`); the blast is Teo's line just before, and what she wants is her "Why did you come?" answer.
# First-room panel round 7 (the player and the critic: still about 21.6 s of held clicks after the opening, a tap on
# the bench swallowed while Odile spoke): a sequence that says a `lock_input` line holds clicks through all its beats
# (engine isLockedMoment counts the beats still to come), so the opening is two beats: Teo's locked line, then Ida's
# plain line on his voice's end. Once that last beat runs nothing locked is left, so clicks count from the end of his
# line; a click cuts hers. Odile's back story is said the first time she is talked to (her talk, above)
opening = [SEQ(
    # who she is, what she wants, the clock, the first step (owner, Dec 19 2026: "Please. Before they do." told a new
    # player nothing)
    BEAT(TEO_HERE("Tide's with us till dusk, Ida. At slack water the Corbetts blow the Marguerite apart for scrap.",
                  lock=True)),
    BEAT(SAY("Tools from Teo, a word with Odile, and then down the ladder."), after_voice=True, wait=0.5))]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death', 'noise')
          if have(f'audio/{k}.mp3')}

# ── the opening, the shortcuts, passwords ───────────────────────────────────────────────────────────────────────
# Each shortcut holds only what every route has at its milestone (route-neutral, `softlock-search.mjs --emit-skip`):
# Odile's photograph is optional (nothing reads it but her own lines), so it is no shortcut's fact, or a segment's
# goal would fail every route that left it in the launch and the search would run on past the milestone (round 14:
# segment 1 explored the whole ship). The passwords still hand it over (PHOTO, their own effects).
DEV_SKIP = [
    {'label': 'Skip: inside the ship',
     'effects': [ADD('hammer'), ADD('knife'), SF('tools'), SF('riddle'),
                 SF('leak', 'false'), SF('leak_seen'), SS('ghost_net', 'cut'), SHOW('net_cleared'),
                 SCORE('leak_fixed', 2), SCORE('net', 2), SCORE('inside', 2), VIEW('staircase', at=(480, 650))]},
    {'label': 'Skip: the key from Pomme',
     'effects': [ADD('hammer'), ADD('knife'), SF('tools'), SF('riddle'),
                 SF('leak', 'false'), SF('leak_seen'), SS('ghost_net', 'cut'), SHOW('net_cleared'),
                 SF('met_grouper'), SF('funnel_rung'), PHASE_TO('noon'),
                 HIDE('grouper'), SHOW('grouper_roost'), HIDE('pomme_doll'), SF('pomme_home'), ADD('store_key'),
                 SF('key_found'), PHASE_TO('afternoon'),
                 SCORE('leak_fixed', 2), SCORE('net', 2), SCORE('inside', 2), SCORE('funnel', 2),
                 SCORE('pomme_found', 3), SCORE('pomme', 3), VIEW('staircase', at=(480, 650))]},
    {'label': 'Skip: the cylinder sealed',
     'effects': [ADD('hammer'), ADD('knife'), SF('tools'), SF('riddle'),
                 SF('leak', 'false'), SF('leak_seen'), SS('ghost_net', 'cut'), SHOW('net_cleared'),
                 SF('met_grouper'), SF('funnel_rung'), HIDE('grouper'), SHOW('grouper_roost'),
                 HIDE('pomme_doll'), SF('pomme_home'), SF('key_found'), PHASE_TO('afternoon'), SF('need_lamp'), ADD('lamp'),
                 EQUIP('lamp'), SF('lamp_on'), ADD('crowbar'), SF('crowbar_taken'), SS('store', 'open'),
                 SHOW('store_open'), ADD('spanner'), SF('spanner_taken'), SS(HATCH, 'open'),
                 SHOW('hatch_open'), SF('hatch_greased'), SF('lard_taken'), SS('grating', 'off'), SHOW(TIN),
                 SS(TIN, 'empty'), SF('tin_open'), ADD('ledger_page'), SF('page_taken'), SS('safe', 'open'),
                 SHOW('safe_open'), SF('oilskin_taken'), ADD('sealed_cylinder'), SF('cylinder_sealed'),
                 SF('read_7'), SF('read_1888'),
                 SCORE('leak_fixed', 2), SCORE('net', 2), SCORE('inside', 2), SCORE('funnel', 2),
                 SCORE('pomme_found', 3), SCORE('pomme', 3), SCORE('lamp', 1), SCORE('crowbar', 1),
                 SCORE('store', 2), SCORE('hatch', 3), SCORE('grating', 2), SCORE('tin', 3), SCORE('safe', 3),
                 SCORE('sealed', 3), PHASE_TO('dusk'), VIEW('boiler', at=(300, 640))]},
]
PHOTO = [ADD('photograph'), SF('has_photo')]
# round 16 (the panel: POMME started without the lard and SLACK WATER without the Morse card the route holds there): a
# code starts where the winning route is when its code is shown. The milestones (dev_skip) stay route-neutral for the
# proof; what the route also has by then rides on the password's own effects (route-check notes any difference).
ON_ROUTE = [SF('porthole_known'), SF('floated_once'), SF('tips_said')]
# POMME: the code is shown between the basket's two trips (after Pomme goes up, before the lamp comes down); since
# round 18 its state is the route's own there (password_from_route, at the end of the build), so its points and items
# are the route's: the effects below only stand until then
KEY_EXTRA = [*ON_ROUTE, ADD('lard'), SF('lard_taken'), SF('need_lamp'), SF('read_1888')]
POMME_SHOWN = {'do': 'interact', 'obj': 'basket_line', 'verb': 'use_item', 'item': 'pomme'}
SEALED_EXTRA = [*ON_ROUTE, ADD('morse_card'), SF('card_taken'), SHOW('card_gone'), SF('breathed'), SF('climbed_once'),
                SF('saw_hatch')]
PASSWORDS = [
    {'id': 'inside', 'title': "Inside the Marguerite, through the porthole", 'code': 'PORTHOLE',
     'from_dev_skip': 0, 'effects': PHOTO, 'reveal_when': [F('inside_said')]},
    {'id': 'key', 'title': "Pomme's secret: the engine store key", 'code': 'POMME',
     'from_dev_skip': 1, 'effects': PHOTO + KEY_EXTRA, 'reveal_when': [F('key_said')]},
    {'id': 'sealed', 'title': "The cylinder, sealed dry, at dusk", 'code': 'SLACK WATER',
     'from_dev_skip': 2, 'effects': PHOTO + SEALED_EXTRA, 'reveal_when': [F('sealed_said')]},
]

PHASES = [
    # each phase is entered by an advance_phase where its event happens (the engine doesn't read starts_when; it
    # says here what starts each one)
    {'id': 'morning', 'name': 'Morning', 'starts_when': [], 'on_enter': opening},
    {'id': 'noon', 'name': 'Noon', 'starts_when': [F('funnel_rung')],
     'on_enter': [HIDE('grouper'), SHOW('grouper_roost')]},
    {'id': 'afternoon', 'name': 'Afternoon', 'starts_when': [F('key_found')],
     # the key comes from Odile on the launch: Teo says it to her face there, down the wire anywhere else
     # (a beat later, so a password or shortcut that sets the phase and then the room reads the room it lands in)
     # heard as well as read: a splash off the Corbetts' boat, and the hiss of his helmet far off
     'on_enter': [*SFX('intro_splash'), DELAY(1.2, [*SFX('helmet_hiss')]),
                  DELAY(0.3, [IF([{'type': 'view_is', 'view': 'launch'}],
                     [TEO_HERE("Afternoon already. Look there: Sully Corbett's gone down off their boat. He'll be "
                               "walking her decks, outside. You'll hear his helmet hiss before you see him.")],
                     [TEO("Afternoon, Ida. Sully Corbett's gone down off their boat. He'll be walking her decks, "
                          "outside. You'll hear his helmet hiss before you see him.")])]),
                  CHECKPOINT('afternoon', text='the afternoon')]},
    {'id': 'dusk', 'name': 'Dusk', 'starts_when': [F('cylinder_sealed')],
     # heard as well as read: the Corbetts' taps on the hull, iron on iron (the way she will answer them)
     'on_enter': [SHOW('charge'), SHOW('sully_charge'), *SFX('tap'), CUE('flicker', seconds=0.6),
                  # at the top: Sully and his charge are in the bottom right, where the line and Teo's face would sit;
                  # face to face if she is up on the launch (a password or shortcut that lands there)
                  DELAY(0.3, [IF([{'type': 'view_is', 'view': 'launch'}],
                      [SEQ(BEAT(TEO_HERE("Slack water, Ida, and the light's going. The Corbetts have their charge on "
                                         "her stern, and they're tapping 'all clear to fire' on the hull.")),
                           BEAT(SF('sealed_said'), after_voice=True, wait=0.4), in_view=False)],
                      [SEQ(BEAT(TEO("Ida, listen. It's slack water, and the light's going. The Corbetts have their "
                                    "charge on her stern, and they're tapping 'all clear to fire' on the hull.",
                                    position='top')),
                           BEAT(TEO("They can't hear you shout. Iron, they can hear.", position='top'),
                                after_voice=True, wait=0.6),
                           BEAT(SF('sealed_said'), after_voice=True, wait=0.4), in_view=False)])]),
                  CHECKPOINT('dusk', text='dusk, the cylinder sealed')]},
]
# While the hose leaks, the air goes on a timer as well as by the room: a breath every LEAK_EVERY seconds of play
# (cycle leak_tick runs only while it leaks; the event fires on its one-second phase). From full that is about three
# minutes standing still, fewer walking; the basket line with the clamp is in the room where it starts. The soft-lock
# search holds cycles on their first phase, so it never sees the drain (the shot line refills her, always reachable).
LEAK_EVERY = 20
LEAK_CYCLE = {'id': 'leak_tick', 'when': [F('leak')],
              'phases': [{'id': 'hold', 'seconds': LEAK_EVERY - 1}, {'id': 'drip', 'seconds': 1}]}
EVENTS = [
    {'id': 'leak_drain', 'one_shot': False,
     'trigger': ALL({'type': 'cycle_is', 'cycle': 'leak_tick', 'phase': 'drip'}, F('leak'),
                    {'type': 'time_after', 'seconds': 0}),   # a clock read: events are checked as the clock runs
     'effects': [MADD('air', -1)]},
    {'id': 'leak_breath', 'trigger': ALL(F('leak'), AIR_BELOW(8)), 'one_shot': True,
     'effects': [SAY("Every breath I take, half of it bubbles out of that coupling. Teo's basket line: one tug, "
                     "before the helmet's empty.")]},
    # her first arrival at the bow: the leak (the bag and boots tip is said on the reef, as she lands: LANDING_TIP)
    {'id': 'leak_starts', 'trigger': ALL(INV('bow'), NF('leak_seen')), 'one_shot': True,
     'effects': [SF('leak'), SF('leak_seen'), ADD('leak'), *SFX('hiss'), CUE('shake', seconds=0.5),
                 SEQ(BEAT(SAY("A hiss behind my head, thin and high. Bubbles stream past the faceplate.")),
                     BEAT(TEO("I hear it too. Your hose coupling's weeping. I'll send a clamp down the basket "
                              "line: give it a tug."), after_voice=True, wait=0.4))]},
    {'id': 'inside_first', 'trigger': INV('staircase'), 'one_shot': True,
     'effects': [SCORE('inside', 2), SEQ(BEAT(SAY("Inside. The stair hall of the Marguerite, green and gold, and so quiet I can hear "
                              "Teo's pump in my helmet.")),
                     BEAT(TEO("You're in? Good girl. Mind your hose on the door frames."), after_voice=True, wait=0.4),
                     # round 13 (the player): the keepsakes named unprompted, on her first step inside, so a player
                     # who never asks Odile still knows what the win card's count is
                     BEAT(TEO(KEEPSAKE_TEO, journal=True), after_voice=True, wait=0.3),
                     BEAT(SF('inside_said'), after_voice=True, wait=0.3), in_view=False),
                 CHECKPOINT('inside', text='the stair hall')]},
    {'id': 'key_story', 'trigger': HAS('store_key'), 'one_shot': True,
     'effects': [DELAY(0.5, [SF('key_said')])]},
    # the boiler room is boots-on only (its one way up is the ladder): come in afloat, she clips them on at the hatch
    {'id': 'boiler_boots', 'trigger': ALL(INV('boiler'), AFLOAT), 'one_shot': False,
     'effects': [SF('afloat', 'false'), SET_CHAR(sprite_set='idle'), *SFX('boots_on')]},
    {'id': 'saw_hatch', 'trigger': INV('engine'), 'one_shot': True,
     'effects': [SF('saw_hatch')]},
    {'id': 'deep_first', 'trigger': INV('hold'), 'one_shot': True,
     # polish round 3: said as she walks in off the ladder, her boots still in the bottom band before the talk box
     # lifts for her: at the top from the start
     'effects': [SAY("The hold. My lamp makes a white room in the dark, and the pump's thump in my helmet slows. "
                     "Down here every room costs me air.", position='top')]},
    # every arrival in the hold: a death below (out of air) restarts here, not at the first visit
    {'id': 'deep_checkpoint', 'trigger': INV('hold'), 'effects': [CHECKPOINT('deep', text='the hold')]},
    # the moray's doorstep (a floor zone at the stern): the first time she stops on it, a warning; the second, the end
    {'id': 'moray_warns', 'trigger': {'type': 'all_of', 'conditions': [INV('stern'), F('moray_door'),
                                                                        NF('moray_warned')]},
     'effects': MORAY_WARN},
    {'id': 'moray_strikes', 'trigger': {'type': 'all_of', 'conditions': [INV('stern'), F('moray_door'),
                                                                          F('moray_warned'), NF('moray_struck')]},
     'effects': MORAY_DEATH},
    # the moray's flags hold nothing outside the stern, so they never double the search's states there: both start as
    # "false" (as the floor zone writes it) and the warning is forgotten once she leaves (each visit warns afresh)
    {'id': 'moray_asleep', 'trigger': {'type': 'any_of', 'conditions': [INV('launch'), NOT_IN('launch')]}, 'one_shot': True,
     'effects': [SF('moray_door', 'false'), SF('moray_warned', 'false')]},
    {'id': 'moray_forgets', 'trigger': {'type': 'all_of', 'conditions': [NOT_IN('stern'), F('moray_warned')]},
     'effects': [SF('moray_warned', 'false')]},
    # the first time on the promenade, under the overhang: Teo makes the boots the obvious next thing
    {'id': 'promenade_first', 'trigger': INV('promenade'), 'one_shot': True,
     'effects': [SEQ(BEAT(SAY("Her side, high as a church, and one porthole open in it. My way in.")),
                     BEAT(TEO("Right up against her side there, you can unclip your boots and float up to that "
                              "porthole, a hand on her iron. Boots off, and only there."), after_voice=True, wait=0.4),
                     BEAT(SAY(TIP_BOOTS), after_voice=True, wait=0.3))]},
    {'id': 'grouper_quiet', 'trigger': {'type': 'all_of',
                                        'conditions': [INV('ballroom'),
                                                       F('funnel_rung'), SHOWN('grouper_roost')]},
     'one_shot': True,
     'effects': [SAY("The doorway's clear. Bartholomew came back from his walk and settled up in the great "
                     "chandelier, among his treasures.")]},
]

adventure = {
    'schema_version': '1.0',
    'metadata': {
        'id': 'wreck-of-the-marguerite',
        'title': 'The Wreck of the Marguerite',
        'description': ("1922. Ida Varga, a salvage diver's apprentice, goes down in a brass helmet to the "
                        "liner Marguerite, sunk on the Lantern Reef in 1901, for the daughter of the man the "
                        "inquiry blamed. A rival crew will blast the hull at dusk. Walk the bottom in weighted "
                        "boots, take them off to float, and find what the chief engineer left where the fire "
                        "lived and the sea couldn't reach. Mind the edges: the wreck, the deep and the people "
                        "in it can all kill a careless diver."),
        'tagline': "Fifteen fathoms down, a drowned liner holds the truth about the night she sank.",
        'difficulty': 'medium',
        'estimated_minutes': 50,
        'difficulty_rating': 6,
        'play_time': '45-60 min',
        'tags': ['theme: shipwreck', 'theme: 1920s diving', 'style: pixel art', 'feature: float and walk',
                 'feature: air meter', 'feature: Morse code', 'feature: safe combination',
                 'feature: patrol', 'mystery', 'danger'],
        'version': '1.0',
        'lint': {'hud_words': True, 'locale': 'en-GB', 'secrets_off_route': True,
                 # polish round 1: every pose she speaks from moves her mouth (or her bubbles), but these: the
                 # reach standing (on the launch's deck in the open air, and side-on, the face behind the side
                 # port), the pry and the tin kneels in the boiler room's dry air pocket (side-on: no face, no water)
                 'pose_mouth': {'allow': ['grab_high', 'grating_pry', *(f'pose_{n}' for n in TIN_POSES if n != 'tin_press')]},
                 # every pickup is seen taken (Dec 22 2026): a kneel for the floor, a reach for the bench, the store's
                 # door and the top bunk, the thing coming away as the hand closes (tools/lint/pickups.mjs)
                 'pickups': True,
                 # tools/check-edge-copies.py: no two rooms share a copied edge (owner, Dec 21 2026). These pairs
                 # are by design: flat open water and sand with no shared art
                 'edge_copies': {'descent|stern': "the open water's plain gradient at the top left, no shared art",
                                 'bow|descent': "the open water's plain gradient at the top right, no shared art",
                                 'bow|stern': "the plain rippled sand along the foot, no shared art"},
                 # round 12: a reaction played behind her back, an arrival off the floor (tools/lint/stand-spot.mjs (g))
                 'stand_spot_over': True,
                 # round 14: no thing used twice lies under her frame at its own spot, no tenant's reaction under her
                 'stand_over': {'tenant_octopus': "the base spot is her afloat one, glove at the octopus (the "
                                                  "lint reads it standing); booted she stands on the boards below",
                                'tenant_crab': "the base spot is her afloat one, prone with her glove at his claws on "
                                               "the wheel's hub, her body to his left (the lint reads it standing); "
                                               "booted she stands below the wheel",
                                'sully_charge': "booted, her grab_high glove reaches his near shoulder (SULLY_SPOT; polish round 4: that set read at her idle's helmet size, so she stands a stride nearer); filmed at 200% her figure stays left of his kneeling one, the lint reading her whole idle frame over his"},
                 'stand_spot': {'tenant_lobster': "up on the pigeonholes, out of reach: a reach from the floor below "
                                                  "startles him back, it never takes him",
                                'screws': "a hiding spot from Sully's patrol in the afternoon; at dusk Sully kneels "
                                          "at the charge there, and she hides from no one",
                                'charge': "booted, her grab_high glove reaches his near shoulder (SULLY_SPOT; polish round 4: that set read at her idle's helmet size, so she stands a stride nearer); filmed at 200% her figure stays left of his kneeling one, the lint reading her whole idle frame over his",
                                'sully_charge': "booted, her grab_high glove reaches his near shoulder (SULLY_SPOT; polish round 4: that set read at her idle's helmet size, so she stands a stride nearer); filmed at 200% her figure stays left of his kneeling one, the lint reading her whole idle frame over his"}, 'wearable_anchor': {'leak': 'the leak bubbles from the helmet where the hose clips on'}, 'no_portrait': ['anton', 'sully'],
                 'pop_in': {'sully_charge': "already kneeling at the charge as she comes into the stern at dusk (the "
                                            "view's on_enter); his sheet's other frames are his reactions",
                            'grouper_roost': "put on his roost as the funnel rings (phase noon), while she is out at "
                                             "the funnel; he swam out of it on screen there, and is already up in "
                                             "the chandelier when she next comes into the ballroom"},
                 # the purser's way in starts in his arch, off the floor, on purpose: along the desk's front on foot,
                 # over it afloat (PURSER_IN); the lint can't see a door walk inside a conditional
                 # polish round 3: at the bow she steps up to the basket line's foot, a pace past the floor's inset
                 # edge above the staghorn, takes from the basket and steps back onto the floor (basket_take)
                 'traverse_floor': ['music_to_purser', 'basket_line'],
                 # polish round 3: afloat she swims into the purser's office high, clear over the desk (prone, along
                 # its front she hung through the wastebasket and the drawers); the lint reads the path's points,
                 # not her figure, which is above the desk top the whole way
                 'path_solid': ['music_to_purser'],
                 # round 13: the furniture she is never drawn over (build_floors.SOLID; tools/lint/path-solid.mjs)
                 'solid': SOLID,
                 'accept': {
                     'sprite-not-lit-like-its-room': {'count': 3, 'why': "Ida's copper helmet is warm in cool water on "
                                                      "purpose (a hue filter turns the copper teal; the interiors "
                                                      "dim and desaturate her instead); "
                                                      "the moray's lunge bursts out of the stern's black hollow "
                                                      "(Dec 22 2026) into the light, so it is brighter than the hole; "
                                                      "in the hold (round 12) she carries the only light: her lamp's "
                                                      "pool follows her and lightens the dark painting round her, which "
                                                      "the check reads without the pool"},
                     'showcase': {'count': 1, 'why': "the sunset is the finale: every line locks input from the climb "
                                  "to the win card, so there is nothing to hint"},
                     'end-card': {'count': 1, 'why': "the ghost net's voiced death card says 'net' three times "
                                  "(tools/lint/end-cards.mjs, Dec 20 2026): the narrator's take, and the lesson "
                                  "('Cut a net') is the point"}},
                 # round 8: design.md's opening section checked against intro_scenes (scenes, lines, about N s)
                 'design_opening': True,
                 # round 8: a deed told in her words over a sound with nothing on her shows it (the climax's taps
                 # now play her strike sets); these two show the deed on the thing she does it to instead
                 # round 10: a line that says a sound happens plays it (the funnel's "It rings faintly" was silent)
                 'sound_words': {'deep_first': "the pump's thump in her helmet is the hold's own loop, playing as "
                                               "she comes in",
                                 # first-room panel round 2: the hammer on herself is refused; the ring says why
                                 'ida': "'Not on my own helmet. It rings like a bell in here.' is a refusal: nothing "
                                        "is struck, so nothing rings"},
                 'told_deed': {'ghost_net': "afloat at the net she has no cutting frames; the cut net sags and "
                                            "drifts off along the hull on screen (move_object)",
                               'moray': "the whoosh is the moray's snap, not her deed: her glove only comes near",
                               # round 13's reach rule (tools/lint/told-deed.mjs): two reaches she is stopped short of
                               'charge': "Sully's shove (SULLY_SHOVE) stops her a stride off: the reach is cut short "
                                         "on screen by his",
                               'tenant_cuttlefish': "the cuttlefish sits on the piano lid, over her head: the line is "
                                                    "the start of a reach it answers before her glove gets there"},
                 'pose_fit': {'motor_car_kneel': 'a kneel, cropped to the figure',
                              'tenant_eel_kneel': 'a kneel to the conger at floor level, cropped to the figure',
                              'watch_kneel': 'a kneel, cropped to the figure',
                              'cap_badge_obj_kneel': 'a kneel, cropped to the figure',
                              'brass_button_obj_kneel': 'a kneel, cropped to the figure',
                              'boiler_hatch_kneel': 'a kneel, cropped to the figure',
                              **{f'pose_{n}': 'a kneel at the tin (build_payoff.py), cropped to the figure'
                                 for n in ('tin_knife', 'tin_knife2', 'tin_open', 'tin_hold', 'tin_raised', 'tin_pouch',
                                           'tin_fold', 'tin_tied')}},
                 },
        'generated_by': 'scripts/build_adventure.py',
        'audience': 'all',
        # first-room panel (Dec 27 2026): no maker line in the About's header (User Preferences, Dec 18-20 2026); the
        # disclosure lives on the Build page and in the credits below
        'made_note': ("An AI agent laid the foundation: the story, the puzzles, the code, the prompts for every "
                      "picture (made through the Gemini API), and the sounds in code. Then a person played "
                      "it and sent back notes on what felt off: where Ida stands and walks, how she climbs down to "
                      "the bottom, how a fall looks. The agent fixed each one, round after round. A person chose every "
                      "voice from casting pages, one character at a time, and the three pieces of music, made for "
                      "this game with ElevenLabs Music; the agent added a dusk cue in their key."),
        'rooms': 19,
        # round 11 (the critic): the credits say what people did, not only the agent (User Preferences: AI lays
        # the foundation; people make it lovable)
        'credits': ("An AI agent laid the foundation: the story, the puzzles, the code and the prompts for every "
                    "picture. People then spent many rounds playing it, judging the art and the staging, fixing "
                    "what felt off, and choosing the voices and the music. Pictures by Google "
                    "Gemini through the agent. Music made for this game with ElevenLabs Music (three short pieces in "
                    "A minor: a folk band topside, a ghost waltz on piano inside the wreck, and deep water), its "
                    "directions chosen by a person and cut into loops by the agent, and the dusk cue in the same key "
                    "and world. Every sound effect, chime and room bed from ElevenLabs sound generation (the hull's "
                    "Morse laid out from its recorded taps). "
                    "Voices: Emese (Ida), Géza (Teo), Nathalie (Odile), Cyril (Anton), Steve (Sully), David (narrator), "
                    "from ElevenLabs, cast by a person."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
    },
    'setting': {
        'initial_view': 'launch',
        'ambient_text': 'A salvage launch at anchor over a sunken liner, on a bright Caribbean morning.',
        'pixel_art': {'width': 480, 'height': 270},
        'subtitle_style': 'box',
        'subtitle_avoid': True,   # round 10: the talk box covered her boots at the bow; it moves up while she stands under it
        'exit_hints': True,
        'speakers': {'teo': {'name': 'Teo', 'portrait': {'image': 'portraits/teo.png', 'name': 'Teo'}},
                     'odile': {'name': 'Odile', 'portrait': {'image': 'portraits/odile.png', 'name': 'Odile'}},
                     'anton': {'name': 'Anton Marchand'}, 'sully': {'name': 'Sully Corbett'}},
        'fallbacks': {
            'look': ["Coral, weed and iron, and the light moving over all of it.",
                     "A fur of silt, settled on everything."],
            'hand': ["Better not. Things down here have teeth, or edges.",
                     "I'll leave that to the fish."],
            'talk': ["My voice just rattles round inside the helmet."],
            'move': ["That's not going anywhere, and neither am I."],
            'use_item': ["That won't help there.", "That's no use here."],   # fixed words, so they can be voiced
            'combine': ["Those two don't go together."],
            # a Talk on nothing is answered in her words too (first-room panel round 7), her recorded helmet take
            'empty': {'look': ["Water, and the light moving in it."], 'hand': ["Silt, soft as flour."],
                      'talk': ["My voice just rattles round inside the helmet."]},
            'self': {'look': ["Ida Varga, twenty-three, diver's apprentice, in a borrowed brass head."]},
        },
        'max_score': 37,
        'max_bonus': 5,
        'bonus_format': "Keepsakes brought up: {bonus} of {max_bonus}",
        'bonus_none': "{max_bonus} keepsakes are still down there, waiting for the next dive.",
        # round 13 (owner, Dec 21 2026): secrets for replay, named by the deed, never the recipe; the card counts them
        # and leaves the rest ??? . Read from flags the game sets (and the tenants' talk flags, read by nothing else):
        # no condition reads them, so the proof is unchanged
        'secrets_label': "Wreck secrets",
        'secrets': SECRETS,
        'verb_nudge': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0.4, 'fade_seconds': 1.6},
        'intro_title': False,
        'intro_scenes': INTRO,
        'item_tip': False,   # said on the first landing instead (LANDING_TIP, on the reef)
        'actions': ACTIONS,
        'clock': {'show': False, 'hold_for_voice': True, 'hold_in_closeups': True},
        'dev_skip': DEV_SKIP,
        'passwords': PASSWORDS,
        **({'sounds': SOUNDS} if SOUNDS else {}),
        # the recorded score (Dec 20 2026, the owner's picks; scripts/make_audio.py cuts the loops, MUSIC_AREAS says
        # where each plays): the deep-water piece in open water and in the lowest rooms (the setting's own music), the
        # folk band topside, the ghost waltz on the passenger decks. The first variant that holds plays: the leak's
        # whistle, then the sunset finale's folk band, then the dusk pulse (everywhere else once the rival crew sets
        # the charge, the launch too, as before), then topside, then the passenger decks
        **({'music': MUSIC_FILE['deep'], 'music_volume': 0.26} if have(MUSIC_FILE['deep']) else {}),
        'music_variants': [*([{'when': [F('leak')], 'music': 'audio/leak_whistle.mp3'}]
                             if have('audio/leak_whistle.mp3') else []),
                           *([{'when': [INV('sunset')], 'music': MUSIC_FILE['surface']}]
                             if have(MUSIC_FILE['surface']) else []),
                           *([{'when': [PHASE('dusk')], 'music': DUSK_MUSIC}] if DUSK_MUSIC else []),
                           *([{'when': [IN_ANY(MUSIC_AREAS['surface'])], 'music': MUSIC_FILE['surface']}]
                             if have(MUSIC_FILE['surface']) else []),
                           *([{'when': [IN_ANY(MUSIC_AREAS['wreck'])], 'music': MUSIC_FILE['wreck']}]
                             if have(MUSIC_FILE['wreck']) else [])],
    },
    'views': views,
    'items': items,
    'combinations': COMBOS,
    'objects': [ida, *BOOTS_PROPS, *launch_objs, *descent_objs, *sunset_objs, *bow_objs, *promenade_objs, *funnel_objs, *stern_objs,
                *staircase_objs, *ballroom_objs, *cabin14_objs, *dining_objs, *galley_objs, *music_objs,
                *purser_objs, *wireless_objs, *bridge_objs, *hold_objs, *engine_objs, *boiler_objs, *stokehold_objs, *LIFE_OBJS,
                *TENANT_OBJS],
    'character': character,
    'meters': meters,
    'patrols': [SULLY_PATROL],
    'puzzle_widgets': WIDGETS,
    'events': EVENTS,
    'cycles': [LEAK_CYCLE],
    'phases': PHASES,
}
if not adventure['setting']['music_variants']:
    adventure['setting'].pop('music_variants')

# a view's own bed where it has one (make_audio.py)
for v in views:
    bed = f'audio/ambient_{v["id"]}.mp3'
    if have(bed):
        v['ambient_audio'] = bed
    elif v['id'] == 'sunset' and have('audio/ambient_launch.mp3'):
        v['ambient_audio'] = 'audio/ambient_launch.mp3'
    elif v['id'] in OUTSIDE and have('audio/ambient_reef.mp3'):
        v['ambient_audio'] = 'audio/ambient_reef.mp3'
    elif v['id'] in INSIDE and have('audio/ambient_hull.mp3'):
        v['ambient_audio'] = 'audio/ambient_hull.mp3'

# sprite objects stand on their feet: (x, y) of each one's bottom-centre
# every item a character has no row for gets its reaction too (EVERY_ITEM above): a use_item row per item
for o in adventure['objects']:
    if o['id'] in EVERY_ITEM:
        answered = {i.get('item') for i in o['interactions'] if i.get('verb') == 'use_item'}
        o['interactions'] += [U(it_['id'], EVERY_ITEM[o['id']]()) for it_ in items if it_['id'] not in answered]
FEET = {'teo': (330, 562), 'grouper': (620, 480), 'grouper_roost': (790, 330), 'sully_charge': (640, 600), 'sully_point': (640, 600),
        'watch': (660, 645), 'safe_open': ANCHOR('safe_open'), TIN: (612, 326), 'cap_badge_obj': (548, 588),
        'brass_button_obj': (640, 640)}   # polish round 1: clear of the funnel rim's stand spot (547, 604)
for o in adventure['objects']:
    if o['id'] in FEET:
        x, y = FEET[o['id']]
        o['position'] = {'x': x, 'y': y}
    if o['id'] == 'tin_lid':
        o['position'] = {'x': FEET[TIN][0], 'y': FEET[TIN][1]}
# polish round 2 ("a hard-hat diver with nothing on his helmet, beside Ida whose hose is drawn everywhere"): Sully's
# air hose, an object `line` drawn just behind each of his sheets, from inside his back up and away to the Corbetts'
# launch off the top of the frame (the same black as hers)
for o in adventure['objects']:
    if o['id'] in ('sully_charge', 'sully_turn', 'sully_tap', 'sully_point'):
        o['line'] = {'from': [652, 470], 'to': [560, -20], 'sag': 34, 'width': 3, 'color': list(HOSE),
                     'outline': None, 'dip': 0}
# the people on the launch's deck stand (or sit) on the boards: a soft contact shadow under each (owner, Dec 19 2026:
# Teo "needs to have his feet on the boat")
DECK_SHADOW = {'teo': 50, 'teo_sunset': 50, 'odile_plain': 58, 'odile_doll': 58, 'odile_sunset': 58}
for o in adventure['objects']:
    if o['id'] in DECK_SHADOW:
        o['shadow'] = {'width': DECK_SHADOW[o['id']], 'height': 9, 'color': 'rgba(40,20,10,0.5)', 'opacity': 0.5,
                       'offset_y': -2}


# ── stand spots on the floor (FTW's method): every walk_to, arrival and start is moved onto its room's floor ────
def _snap(poly, x, y, margin=10):
    ok = lambda qx, qy: all(_inside(poly, qx + ax, qy + ay)
                            for ax, ay in ((0, 0), (margin, 0), (-margin, 0), (0, margin), (0, -margin)))
    if ok(x, y):
        return x, y
    best = None
    for dx in range(-260, 261, 4):
        for dy in range(-260, 261, 4):
            d = dx * dx + dy * dy
            if (best is None or d < best[0]) and ok(x + dx, y + dy):
                best = (d, x + dx, y + dy)
    return (best[1], best[2]) if best else (x, y)


FLOAT_SPOTS = {'morse_chart', 'morse_pin', 'hall_porthole', 'porthole', 'ghost_net', 'bunk', 'shaft', 'grouper_roost'}
# Round 11 (the director): a thing she reaches from both floors gets a spot on each (`walk_to_variants`): afloat, up
# beside it with her glove on it (the prone sheet: her glove is the leading end, about 50 units ahead of her feet's
# point and 110 above it); in boots, beside it on the floor and facing it, never in front of it. Object: (afloat, booted)
TWO_SPOTS = {
    # polish round 3 (afloat her helmet and chest lay inside the open compartment): afloat 22 units further out, her
    # helmet at the door's frame and only her arm in, the glove at the pouch's left edge
    'safe_open': ((*grab_at((SAFE_REACH[0] - 22, SAFE_REACH[1]), 'grab_float'), 'right'),
                  (*grab_at(SAFE_REACH, 'grab_high'), 'right')),
    # the crock: afloat low on the doorway side, glove at its lid (above-right would lie over the octopus on the
    # range); booted, at its right, facing it (she stood on its front and hid it)
    'crock': ((370, 600, 'right'), (505, 600, 'left')),
    # the octopus on the range: afloat above the crock, glove at her; booted, on the boards below the range
    'tenant_octopus': ((495, 500, 'right'), (520, 640, 'up')),
    # the ledger (round 13): from the desk's right end (the desk is solid), afloat up level with the book so her glove
    # comes to its pages; booted on the boards at the desk's end, reaching up over its corner
    'ledger': ((*TWO_SPOTS_LEDGER_FLOAT, 'left'), (468, 606, 'left')),
    # the crab on the wheel's hub (round 15, the polish lead: afloat she lay on the deck below it, her glove a body
    # length under him): afloat up level with the hub, glove at his claws; booted, below the wheel, reaching up
    # Round 16 (the panel: afloat at the hub her body lay across the wheel's rim, drawn through it): afloat she hangs
    # just left of the wheel, her glove at its rim a spoke's length from him, her body clear of it over the doorway
    # Round 17 (the panel: her glove stopped at the rim, short of him): a hand's breadth further in, so the glove
    # reaches through the spokes to his claws on the hub; her helmet at the rim, her body over the doorway
    # Round 18 (the designer: her glove covered him, so "Up go both claws" showed nothing): 18 units back, the glove's
    # tip at the hub's edge and his claws clear of it
    # Polish round 5 (her glove still landed on him, about 12 px over the claws-up frame): 26 units further back, so
    # the glove stops short of his raised claws and her helmet stays outside the rim
    'tenant_crab': ((230, 492, 'right'), (320, 610, 'up')),
    # the log's loose page (round 16): afloat her glove at the page over the table; booted at the table's foot, her
    # glove up at its edge where the page hangs out
    # Round 18 (the panel: afloat her helmet lay on the book): 8 left and 14 lower, her helmet under the book's
    # front edge and her glove up on the page
    'log': LOG_SPOTS,
    # polish round 1 (her glove a body length short of him): from where her reach lands on his flank, afloat and booted
    'grouper': ((*grab_at(GROUPER_FLANK_FLOAT, 'grab_float'), 'right'), (*grab_at(GROUPER_FLANK, 'grab_high'), 'right')),
    # polish round 3 (afloat she left for the purser's office lying on the boards, through the desk's legs): afloat she
    # swims to the doorway at mid-height, above the fallen stool and in front of the door's frame; booted, by the stool
    'music_to_purser': ((850, 470, 'right'), (630, 560, 'right')),
    # polish round 4 (her glove tapped the table's foot, 200 units under the cup): afloat she comes up beside the
    # table, her reach landing on the cup's near rim (TEACUP_RIM); booted she stays on the boards in front of it
    'tenant_teacup': ((*grab_at(TEACUP_RIM, 'grab_float', 'left'), 'left'), (640, 570, 'up')),
    # polish round 7 (afloat the seahorse's touch left her at its booted spot, low across the lower bunk: the bunk's
    # ragged blanket hem hung under her thin prone body as if drawn over her chest, and her boots crossed the bunk's
    # post): afloat she floats over the mattress's front edge, her body above the hem and clear of the post, her
    # outstretched glove at the seahorse's side (SEAHORSE_GLOVE; the float set's hand, FLOAT_HAND)
    'tenant_seahorse': ((*anchors_reach(SEAHORSE_GLOVE, DIP_HAND), 'right'), (582, 623, 'right')),
    # polish round 7 (afloat "I reach for him" left her at the booted spot, tucked under the piano's keyboard, her
    # glove 170 px from him): afloat she floats up level with the keys, in front of the piano; polish round 8: from
    # his left, along the keyboard's front edge (CUTTLE_GLOVE)
    'tenant_cuttlefish': ((*float_at(CUTTLE_GLOVE, 'right'), 'right'), (380, 620, 'left')),
    # polish round 13 (afloat at the photograph her helmet covered the frame's left half and her glove his chest while
    # the line read his face and moustache): afloat at the room's float spot (build_floors.FLOAT_AT), her helmet under
    # the frame's foot, so she reads it from below; booted where the floor's left edge kept her
    'anton_photo': ((*FLOAT_AT['cabin14'][:2], 'right'), (260, 564, 'up')),
}
FLOAT_SPOTS |= set(TWO_SPOTS)


def two_spots(adventure):
    for o in adventure['objects']:
        if o['id'] in TWO_SPOTS:
            (ax, ay, af), (bx, by, bf) = TWO_SPOTS[o['id']]
            o['walk_to'] = {'x': ax, 'y': ay, 'facing': af}
            o['walk_to_variants'] = [{'when': [BOOTED], 'walk_to': {'x': bx, 'y': by, 'facing': bf}}]
            if o['id'] in TALK_AT_SPOT:
                o['talk_range'] = TALK_AT_SPOT[o['id']]
                # the walk ends facing up at him (he is above her), a row the prone float has no art for, so she
                # was left mirrored the way she came; afloat she faces him lying right, as on the Hand
                for i in o['interactions']:
                    if i['verb'] == 'talk':
                        i['then'].insert(0, IF([AFLOAT], [SET_CHAR(facing='right')]))
# Round 17 (the panel: a Talk to the crab from where she came in had her lie prone across the wheel's pedestal and
# rim): a Talk takes her to his Hand spot first (a talk range smaller than the way there), as a Hand does
TALK_AT_SPOT = {'tenant_crab': 20}
LEDGE_SPOTS = {'air_pocket', 'grating', TIN, 'ledge_down'}     # used from the boiler room's ledge, up the ladder


def snap_to_floors(adventure):
    floor, flo, ledge = {}, {}, {}
    for v in adventure['views']:
        if 'walk_area' in v:
            floor[v['id']] = v['walk_area']['floor']
            for wv in v.get('walk_area_variants', []):
                if wv['when'] == [F('on_ledge')]:         # the boiler room: the base is the floor, the ledge a variant
                    ledge[v['id']] = wv['walk_area']['floor']
                    continue
                flo[v['id']] = v['walk_area']['floor']    # the boots' floor is the variant; the column the base
                floor[v['id']] = wv['walk_area']['floor']
    where = {oid: v['id'] for v in adventure['views'] for oid in v['objects'] if oid != 'ida'}
    moved = []

    def fix(room, d, label, use_float=False, use_ledge=False):
        polys = ledge if use_ledge else flo if use_float else floor
        if room not in polys:
            return
        x, y = d['x'], d['y']
        nx, ny = _snap(polys[room], x, y)
        if (nx, ny) != (x, y):
            d['x'], d['y'] = nx, ny
            if abs(nx - x) + abs(ny - y) > 40:
                moved.append(f'{label} ({x},{y})->({nx},{ny})')
    for v in adventure['views']:
        if 'character' in v:
            fix(v['id'], v['character'], f'{v["id"]} start')
    for o in adventure['objects']:
        if o.get('walk_to') and o['id'] in where:
            fix(where[o['id']], o['walk_to'], o['id'], use_float=o['id'] in FLOAT_SPOTS,
                use_ledge=o['id'] in LEDGE_SPOTS)
        for wv in o.get('walk_to_variants', []):    # the booted spot: on the boots' floor
            if o['id'] in where and wv['when'] == [BOOTED]:
                fix(where[o['id']], wv['walk_to'], o['id'] + ' (booted)')

    def walk_(n, label):
        if isinstance(n, dict):
            if n.get('type') == 'set_view' and n.get('at'):
                d = {'x': n['at'][0], 'y': n['at'][1]} if isinstance(n['at'], list) else n['at']
                fix(n['view'], d, f'{label} -> {n["view"]}')
                n['at'] = [d['x'], d['y']] if isinstance(n['at'], list) else d
            for x in n.values():
                walk_(x, label)
        elif isinstance(n, list):
            for x in n:
                walk_(x, label)
    for o in adventure['objects']:
        walk_(o.get('interactions'), o['id'])
    for m in moved:
        print('  stand spot moved far:', m)


# ── poses: the deed on her own body (a kneel, a pry, the hammer, the spanner) ──────────────────────────────────
POSED = [   # (object, pose, item that triggers it; None = a bare Hand); the funnel's ring is FUNNEL_STRIKE (round 11)
    ('boiler_hatch', 'spanner', 'spanner'),
    ('boiler_hatch', 'kneel', 'lard'),
    ('store', 'reach', 'store_key'),
    ('motor_car', 'kneel', None),
    ('grating', 'pry', 'crowbar'),
    # things she picks up off the floor (Dec 22 2026, owner: a pickup is seen taken): a kneel, her hand on it
    ('watch', 'kneel', None),
    ('cap_badge_obj', 'kneel', None),
    ('brass_button_obj', 'kneel', None),
]
# where the kneel's reaching hand is, from her feet facing right (advkit.anchors on sprites/ida_kneel.png): the
# kneel for a pickup is placed so this lands on the thing, on whichever side of it the floor is
KNEEL_HAND = None
PICKUP_KNEELS = {'watch', 'cap_badge_obj', 'brass_button_obj'}


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def kneel_to(adventure, oid, room, target=None, sides=('right', 'left')):
    """Put a pickup's walk_to where the kneel's hand lands on it (the side with floor; facing it), or on `target`."""
    global KNEEL_HAND
    if KNEEL_HAND is None:
        from advkit import anchors
        KNEEL_HAND = anchors.grab_offset(anchors.hand_point(os.path.join(SCN, 'sprites', 'ida_kneel.png')), 58, 71)
    o = next(x for x in adventure['objects'] if x['id'] == oid)
    v = next(x for x in adventure['views'] if x['id'] == room)
    polys = [v['walk_area']['floor']] + [w['walk_area']['floor'] for w in v.get('walk_area_variants', [])
                                          if F('rising') not in w['when']]
    dx, dy = KNEEL_HAND
    tx, ty = target or (o['position']['x'], o['position']['y'] - 4)
    for facing, sx in [(f, tx - dx if f == 'right' else tx + dx) for f in sides]:
        for lift in range(0, 24, 2):     # a few units back up the floor if its edge is under the thing
            sy = round(ty - dy - lift)
            if all(_inside(pl, sx, sy) for pl in polys):
                o['walk_to'] = {'x': round(sx), 'y': sy, 'facing': facing}
                return
    raise SystemExit(f'{oid}: no floor for a kneel at its side')
WORDS = {'message', 'sequence', 'show_dialogue', 'random_message'}
DEEDS = {'add_item', 'remove_item', 'set_state', 'set_flag', 'add_score', 'meter_add', 'show_object', 'hide_object',
         'advance_phase', 'add_noise'}


def pose_props(adventure):
    views_of = {oid: v for v in adventure['views'] for oid in v['objects']}
    for oid, kind, item_id in POSED:
        if oid in PICKUP_KNEELS:
            kneel_to(adventure, oid, views_of[oid]['id'])
        o = next(x for x in adventure['objects'] if x['id'] == oid)
        pid = f'{oid}_{kind}'
        flip = o['walk_to'].get('facing') == 'left'
        spr = {**S(f'ida_{kind}', pass_through=True), **POSE_TALK(f'ida_{kind}')}
        if flip:
            spr['flip'] = True
        if kind == 'kneel':   # polish round 8: a side-on kneel lays her hose down behind her back (sprite.side_on)
            spr['side_on'] = True
        if oid == 'grating':   # up on the boiler crowns, in the dark beside the air pocket's glow
            spr['filter'] = 'brightness(0.5) saturate(0.85)'
        # her hose stays on through the pose: the pose stands in for her (who, and her line, are hidden for it), so
        # the prop carries the view's tether, clipped on at its helmet (the sheet's `hose` point)
        hx, hy = spr.pop('anchors')['hose'][0][0]
        teth = (views_of[oid].get('character') or {}).get('tether')
        if teth:
            spr['tether'] = {**{k: v for k, v in teth.items() if k not in ('anchor', 'attach')},
                             'attach': [round(hx / spr['frame_width'], 4), round(hy / spr['frame_height'], 4)]}
        adventure['objects'].append(prop(pid, 'Ida', o['walk_to']['x'], o['walk_to']['y'], spr, visible=False))
        views_of[oid]['objects'].append(pid)
        for it_ in o['interactions']:
            if (it_.get('verb'), it_.get('item')) != (('use_item', item_id) if item_id else ('hand', None)):
                continue
            then = it_['then'] if isinstance(it_['then'], list) else [it_['then']]
            # a deed, or a sound of her doing it (round 7: the afternoon's two taps on the stern played no pose)
            if not any(e.get('type') in DEEDS or e.get('type') == 'play_sound' for e in then):
                continue
            words = [e for e in then if e.get('type') in WORDS]
            sounds = [e['sound'] for e in then if e.get('type') == 'play_sound']
            deeds = [e for e in then if e.get('type') not in WORDS and e.get('type') != 'play_sound']
            # every pose sheet is one still frame, so an at_frame lands at once: the pose holds a beat, then the deed
            # on a second step of the same sheet, as her hands get there (it used to run as the pose appeared)
            # the sound lands with the deed, as the hammer comes down (round 10: the funnel's bell rang as she raised it)
            steps = [pose_step(pid, 0.6),
                     pose_step(pid, 0.8, sound=sounds[0] if sounds else None, effects=deeds)]
            if pid == 'boiler_hatch_spanner':     # held to its line: a jolt as each bolt gives, the hatch on its word
                bolt = CUE('shake', seconds=0.3)
                steps = [pose_step(pid, 2.4), pose_step(pid, 3.8, effects=[bolt]),
                         pose_step(pid, round(HATCH_AT - 6.2, 2), effects=[bolt]),
                         pose_step(pid, 0.8, sound=sounds[0] if sounds else None, effects=deeds)]
            it_['then'] = [play_pose(steps=steps), *words]


# polish round 7: tenants touched from a kneel (TENANT touch='kneel'): where the kneel's hand is held out, facing it
# (the conger's pipe mouth is at the floor: from its right, just clear of his head so his dive shows)
KNEEL_TOUCH = {'tenant_eel': ((446, 590), ('left',))}


def kneel_touch_props(adventure):
    views_of = {oid: v for v in adventure['views'] for oid in v['objects']}
    for oid, (target, sides) in KNEEL_TOUCH.items():
        kneel_to(adventure, oid, views_of[oid]['id'], target, sides)
        o = next(x for x in adventure['objects'] if x['id'] == oid)
        spr = {**S('ida_kneel', pass_through=True), **POSE_TALK('ida_kneel')}
        if o['walk_to']['facing'] == 'left':
            spr['flip'] = True
        # polish round 8: facing left toward the hose's source, the line ran into her faceplate; side-on, it comes
        # down behind her back (rest_behind) and rises up it
        spr['side_on'] = True
        hx, hy = spr.pop('anchors')['hose'][0][0]
        teth = (views_of[oid].get('character') or {}).get('tether')
        if teth:
            spr['tether'] = {**{k: v for k, v in teth.items() if k not in ('anchor', 'attach')},
                             'attach': [round(hx / spr['frame_width'], 4), round(hy / spr['frame_height'], 4)]}
        adventure['objects'].append(prop(f'{oid}_kneel', 'Ida', o['walk_to']['x'], o['walk_to']['y'], spr,
                                         visible=False))
        views_of[oid]['objects'].append(f'{oid}_kneel')


def payoff_props(adventure):
    """The boiler room's payoff poses (TIN_CUT, TIN_FOLD, AIR_POSE): one hidden prop a frame, standing in for her and
    carrying her hose, as pose_props' do."""
    view = next(v for v in adventure['views'] if v['id'] == 'boiler')
    teth = (view.get('character') or {}).get('tether')

    def add(pid, at, spr):
        hx, hy = spr.pop('anchors')['hose'][0][0]
        spr.pop('directions', None)   # a sprite-set key: an object sprite shows one row
        spr['filter'] = 'brightness(0.5) saturate(0.85)'   # the boiler room's dark, as the grating's pose
        if teth:
            spr['tether'] = {**{k: v for k, v in teth.items() if k not in ('anchor', 'attach')},
                             'attach': [round(hx / spr['frame_width'], 4), round(hy / spr['frame_height'], 4)]}
        adventure['objects'].append(prop(pid, 'Ida', at[0], at[1], spr, visible=False))
        view['objects'].append(pid)
    for k, name in enumerate(TIN_POSES):
        add(f'pose_{name}', TIN_KNEEL_AT, S('ida_tin', pass_through=True, frame_rate=1, sequence=[k]))
    add('pose_tin_press', TIN_STAND_AT, {**S('ida_press', pass_through=True), **POSE_TALK('ida_press')})
    add('pose_air_crack', AIR_AT, {**S('ida_faceplate', pass_through=True), **POSE_TALK('ida_faceplate')})
    add('pose_air_breathe', AIR_AT, {**S('ida_idle', pass_through=True, sequence=[0, 1]), **POSE_TALK('ida_idle')})


if __name__ == '__main__':
    two_spots(adventure)
    snap_to_floors(adventure)
    pose_props(adventure)
    kneel_touch_props(adventure)
    payoff_props(adventure)
    check_score(adventure)
    seen = {}
    for v in views:
        for oid in v['objects']:
            if oid != 'ida':
                assert oid not in seen, f'{oid} in {seen[oid]} and {v["id"]}'
                seen[oid] = v['id']
    missing = {o['id'] for o in adventure['objects']} - set(seen) - {'ida'}
    assert not missing, f'objects in no view: {missing}'
    adventure['setting']['intro_scenes'][-1]['sprites'] = landing_sprites(adventure)
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice'), ('reason', 'voice'),
                                         ('warn_message', 'warn_voice')))
    # one clip plays at a time (a new voice stops the last): where one click says several voiced lines, they become one
    # sequence, each later line waiting for the clip before it (advkit.voice.chain_all, as Blackmarsh and Follow the
    # Water do); every deed still runs in the first beat, and talk stays skippable
    voicekit.chain_all(adventure, gap=0.5)
    # catch-all lines are plain strings, which voicekit.attach skips: a recorded one becomes {text, voice}
    # (FallbackLine), in setting, view and object fallbacks and each item's own fallback
    def voice_fallbacks(lines):
        if isinstance(lines, str):
            return {'text': lines, 'voice': VOICES[lines]} if lines in VOICES else lines
        if isinstance(lines, list):
            return [voice_fallbacks(x) for x in lines]
        if isinstance(lines, dict) and 'text' not in lines:
            return {k: voice_fallbacks(x) for k, x in lines.items()}
        if isinstance(lines, dict) and lines['text'] in VOICES and not lines.get('voice'):
            return {**lines, 'voice': VOICES[lines['text']]}   # a line with a `react` (first-room panel round 2)
        return lines
    for holder in [adventure['setting'], *adventure['views'], *adventure['objects']]:
        if holder.get('fallbacks'):
            holder['fallbacks'] = voice_fallbacks(holder['fallbacks'])
    for item in adventure['items']:
        if item.get('fallback'):
            item['fallback'] = voice_fallbacks(item['fallback'])
    # a combination's line is its `message`, not a `text`, so voicekit.attach skips it too: its take goes on `voice`
    for combo in adventure['combinations']:
        if combo.get('message') in VOICES and not combo.get('voice'):
            combo['voice'] = VOICES[combo['message']]
    # the two voiced texts that aren't effects: the item tip and Sully's patrol warning
    tip = adventure['setting'].get('item_tip')
    if isinstance(tip, str) and tip in VOICES:
        adventure['setting']['item_tip'] = {'text': tip, 'voice': VOICES[tip]}
    for p in adventure['patrols']:
        if p.get('warn_message') in VOICES:
            p['warn_voice'] = VOICES[p['warn_message']]
    # Afloat she comes into a capped room at its float height (build_floors.FLOAT_CAP: her feet's lowest y afloat
    # there), not down at the floor's arrival spot among the table legs; booted, the floor's spot as before
    def lift_arrivals(n):
        if isinstance(n, list):
            return [lift_arrivals(x) for x in n]
        if not isinstance(n, dict):
            return n
        n = {k: lift_arrivals(v) for k, v in n.items()}
        at = n.get('at')
        # the bridge (round 11): at its rest height, or anywhere near the door, she lay across the wheel's spokes;
        # afloat she comes in low over the open boards, right of the wheel's stand and under the telegraph's foot
        # polish round 5 (there she lay belly-down on the boards under the chart table): afloat she comes in at the
        # open water left of the wheel, at the windows' sills (build_floors.FLOAT_AT), and stays there
        if n.get('type') == 'set_view' and n.get('view') == 'bridge' and isinstance(at, dict):
            fx, fy, ff = FLOAT_AT['bridge']
            return IF([AFLOAT], [{**n, 'at': {**at, 'x': fx, 'y': fy, 'facing': ff}, 'walk_in': False}], [n])
        # the music salon (round 12, the director: at its rest height she lay across the gramophone's table; polish
        # round 3: from the stair hall her legs sank into the piano's case): afloat she comes in low over the open
        # boards in front of the table and the fallen palm, her legs (158 units behind her feet's point) clear of the
        # piano's case, and stays there: no walk-in, which swam her on toward the middle of the afloat floor and up
        # across the table
        # polish round 5 (at 655 she was at floor height): in front of the table's apron instead (FLOAT_AT), her
        # legs still clear of the piano's case
        if n.get('type') == 'set_view' and n.get('view') == 'music' and isinstance(at, dict):
            fx, fy, ff = FLOAT_AT['music']
            if (at.get('x'), at.get('y')) == (600, 655):     # from the purser's office, as she is (afloat or booted)
                return IF([AFLOAT], [{**n, 'at': {**at, 'x': fx, 'y': fy, 'facing': ff}, 'walk_in': False}],
                          [{**n, 'walk_in': False}])
            return IF([AFLOAT], [{**n, 'at': {**at, 'x': fx, 'y': fy, 'facing': ff}, 'walk_in': False}], [n])
        if n.get('type') == 'set_view' and n.get('view') in FLOAT_CAP and isinstance(at, dict) \
                and at.get('y', 0) > FLOAT_CAP[n['view']]:
            y = FLOAT_CAP[n['view']] - 6     # inside the rest band (its foot is a unit or two above the cap)
            # across the room's rest band at that height, kept 12 units inside its edges (the music salon's slants
            # in past the piano), and off the grouper in his doorway
            v = by_id[n['view']]
            lo, hi = -1e9, 1e9
            for poly in (v['walk_area']['floor'], next(w['walk_area']['floor'] for w in v['walk_area_variants']
                                                         if F('rising') in w['when'])):
                xs = sorted(x1 + (x2 - x1) * (y - y1) / (y2 - y1)
                            for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]) if (y1 - y) * (y2 - y) < 0)
                lo, hi = max(lo, xs[0]), min(hi, xs[-1])
            x = min(max(at['x'], lo + 12), hi - 12)
            if n['view'] == 'ballroom' and abs(x - 620) < 160:
                x = 420
            up = {**n, 'at': {**at, 'x': round(x), 'y': y}}
            return IF([AFLOAT], [up], [n])
        return n
    by_id = {v['id']: v for v in adventure['views']}
    for holder in [*adventure['objects'], *adventure.get('events', []), adventure['setting']]:
        for k in ('interactions', 'effects'):
            if k in holder:
                holder[k] = lift_arrivals(holder[k])
    # Round 18 (route-check: POMME held 15 points against the route's 14 where its code is shown, and a lamp the
    # route doesn't have yet): its state is the route's own at that step, replayed through the real engine
    # (advkit.adventure.password_from_route), never a hand-typed list
    route = json.load(open(os.path.join(SCN, 'scripts', 'playthrough', 'route.json')))
    at_code = next(i for i, st in enumerate(route) if st == POMME_SHOWN) + 1
    pw = adventure['setting']['passwords']
    k = next(i for i, p in enumerate(pw) if p['id'] == 'key')
    pw[k] = password_from_route(adventure, route[:at_code], 'key', pw[k]['title'], pw[k]['code'],
                                reveal_when=pw[k]['reveal_when'])
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(views)} views, {len(adventure['objects'])} objects, "
          f"{len(items)} items")
