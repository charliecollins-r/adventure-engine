#!/usr/bin/env python3
"""As Big as It Looks: the generator. adventure.json is written from this file and nothing else (edit here, never the
JSON; `make.py check` fails on drift).

    python3 adventures/as-big-as-it-looks/scripts/build_adventure.py [out.json]

In the valley of Further you are exactly as big as you look. Dot, the new postwoman, has one letter on her first
morning: the children's invitation to the fair, for Mr. Little, the shy giant at the Very Far House. Four screens of
storybook valley, and every puzzle is her size: too small to reach, big enough to pinch, small enough to row a walnut
shell, too small to be heard, and finally big enough, from the right spot, to post a letter in a giant's door.
design.md has the plan.

The size play is schema, not code (ADVENTURE_SCHEMA → Size and perspective): her sprite sets carry `sizes` (each a
fresh read of the raw sheet, build_sprites.py) and the floors' `depth_scale` picks them; `walk_area.zones` set
`dot_size` = big where she stands near the camera, and two `in_place` interactions read it.

Reads: sprites/*.json (build_sprites.py), backgrounds/floor_masks/*.png (build_floors.py), audio/ (make_audio.py).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
from advkit.adventure import *
from advkit.adventure import NAV_COLOR
from advkit import floors, walk

_BEAT = BEAT


def BEAT(*effects, wait=None, after_voice=True, at_voice=None):
    """Every beat waits for the line before it (its reading time while the game has no voices): without that, a
    moment's staging ran ahead of its words, and Mr. Little was already in the lane while he still read the letter."""
    return _BEAT(*effects, wait=wait, after_voice=after_voice and at_voice is None, at_voice=at_voice)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')


def have(rel):
    return os.path.exists(os.path.join(SCN, rel))


def SFX(name):
    rel = f'audio/{name}.mp3'
    return [SOUND(rel)] if have(rel) else []


def S(name, **kw):
    return sheet(f'sprites/{name}.png', root=SCN, **kw)


def side(name):
    return json.load(open(os.path.join(SCN, 'sprites', f'{name}.json'), encoding='utf-8'))


QUILL = lambda text, **kw: M(text, speaker='Mrs. Quill', **kw)
LITTLE = lambda text, **kw: M(text, speaker='Mr. Little', **kw)

# ── Dot: every set at every size (build_sprites.py) ─────────────────────────────────────────────────────────────────
DOT = side('dot')
SUFFIXES = sorted(DOT['sizes'], key=lambda s: -DOT['sizes'][s]['size'])          # poses: '_200', '_183', ... '_12'
FINE = sorted(DOT['fine_sizes'], key=lambda s: -DOT['fine_sizes'][s]['size'])    # walk and idle: '_h192' ... '_h12'


def sized(name, sets=True, fine=False, **kw):
    """A sprite set (or an object sprite) from its size-1 sheet, with every other drawn size in `sizes` (2 down to
    1/8, each its own read of the raw drawing). `fine`: the walk and idle ladder, about 3% apart (she grows and
    shrinks smoothly as she walks the deep lane); poses come in eighth-octave steps."""
    base = S(name, **kw)
    table, one = (DOT['fine_sizes'], '_h96') if fine else (DOT['sizes'], '_100')
    sizes = []
    for suf in (FINE if fine else SUFFIXES):
        if suf == one:
            continue
        m = side(f'{name}{suf}')
        sizes.append({'size': table[suf]['size'], 'file': m['file'], 'frame_width': m['frame_width'],
                      'frame_height': m['frame_height']})
    base['sizes'] = sizes
    return base


STRIDE = 13 * 2.0                    # her side stride, sheet px x scale (stride to stride on the walk sheet)
PACE = walk.numbers(STRIDE * 2, columns=4, seconds_across=7.5)
STEPS = [f'audio/steps/step_{i}.mp3' for i in range(4)]
IDLE = sized('dot_idle', fine=True, directions=['down', 'right', 'up'])
POSE_DIRS = {'pinch': ['right'], 'kneel': ['right'], 'whistle': ['right'], 'knock': ['right'], 'wave': ['down'],
             'letter': ['down'], 'row': ['right'], 'fall': ['right'], 'flat': ['right'], 'panic': ['right']}
character = {
    'name': 'Dot',
    'sprite_sets': {
        'idle': IDLE,
        'walk': sized('dot_walk', fine=True, frame_rate=PACE['frame_rate'], directions=['right', 'down', 'up']),
        **{p: sized(f'dot_{p}', directions=d, loop=False) for p, d in POSE_DIRS.items()},
        'crawl': sized('dot_crawl', directions=['right']),        # hands and knees (left is mirrored)
    },
    'frame_width': IDLE['frame_width'], 'frame_height': IDLE['frame_height'], 'scale': IDLE['scale'],
    'shadow': {'width': 40, 'height': 8, 'color': 'rgba(30,40,20,0.6)', 'opacity': 0.6, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    # a size that jumps where she stands grows or shrinks through the drawn sizes between, never a pop
    'size_change': {'seconds': 0.4},
    'talk_facing': 'camera',
    **({'footsteps': {'sounds': STEPS, 'volume': 0.3}} if all(have(s) for s in STEPS) else {}),
}
for k in ('idle', 'walk'):
    character['sprite_sets'][k]['walk'] = 'walk'
character['sprite_sets']['idle'].pop('walk', None)


def POSE(name, facing, seconds=1.4, after=()):
    """Dot does it where she stands, at whatever size she is there: her `name` set played on her for `seconds`
    (play_pose with `sprite_set`, ADVENTURE_SCHEMA → A pose on the hero where he stands), then she is herself again and
    `after` runs. A walk cuts it short cleanly (no set_character left behind)."""
    return [{'type': 'play_pose', 'sprite_set': name, 'seconds': seconds, 'facing': facing,
             **({'then': list(after)} if after else {})}]


def DOWN(name, facing, then, seconds=2.0):
    """A mishap that ends her: her `name` set played where she stands, held on its last frame under the card (a
    death stays down), `then` (the sound, the cue and the card) as it ends."""
    return {'type': 'play_pose', 'sprite_set': name, 'seconds': seconds, 'facing': facing, 'then': list(then)}


BIG = F('dot_size', 'big')
# a contact shadow under everything that stands on the ground (the Polish Lead, round 5)
SHADOW = lambda w, h=6: {'width': w, 'height': h, 'color': 'rgba(30,40,20,0.6)', 'opacity': 0.55, 'offset_y': -1}

# Her pinching hand at size 2, from her feet (build_sprites.py measured it on the pinch sheet): where she must stand
# for a far thing to sit between her finger and thumb, on her size-2 pinch sheet.
_hx, _hy, _fw, _fh = DOT['pinch_hand_200']
HAND = ((_hx - _fw / 2) * 2.0, (_fh - _hy) * 2.0 * 720 / 540)


def LINE_UP(target, then):
    """Forced perspective: she walks to the one spot (at size 2) where `target` sits in her pinch, then pinches."""
    spot = (round(target[0] - HAND[0]), round(target[1] + HAND[1]))
    return TRAVERSE([spot], from_here=True, facing='right', then=[*POSE('pinch', 'right', 1.4), *then])


def spot_for(target):
    return (round(target[0] - HAND[0]), round(target[1] + HAND[1]))


def FADE(then, seconds=0.45, hold=0.5, back=0.7):
    """A short dip to black with the room changed inside the hold (fade_to_black: the change comes up out of it)."""
    return [CUE('fade_to_black', seconds=seconds, hold=hold, fade_back=back), DELAY(seconds + 0.1, then)]


def WARNED(flag, warn, die, when=()):
    """Kings-Quest fair danger on one verb: the first careless try only warns (and sets `flag`); the second does it.
    Returns the two interactions' (effects, conditions) pairs, deadly one first (first match wins)."""
    return [(die, [*when, F(flag)]), ([SF(flag), *warn], list(when))]


def DEATH(title, reason, then_sound='thud'):
    """The card with the platform's death sting (audio/death.mp3, tools/sounds/); the impact (`then_sound`) plays just
    before it in every staging, and is the card's sound only if the sting is missing."""
    snd = 'death' if have('audio/death.mp3') else then_sound
    return DIE(title, reason, **({'sound': f'audio/{snd}.mp3'} if have(f'audio/{snd}.mp3') else {}))


def LAID_OUT(title, reason, at, cue='shake'):
    """She ends up flat on her back where she stands: the thud, the shake, a beat, then the card."""
    return [*SFX('thud'), CUE(cue), DOWN('flat', 'right', [DEATH(title, reason)])]


def FALL(path, title, reason, seconds=1.0):
    """Tumbling down `path` (off the bottom of the picture) and out of sight, then the card."""
    return [*SFX('whoosh'), TRAVERSE(path, seconds=seconds, sprite_set='fall', facing='right', hide_at_end=True,
                                     then=[*SFX('thud'), DELAY(1.6, [DEATH(title, reason)])])]


def CRAWL(path, facing, then=(), seconds=1.4):
    """On hands and knees through the hedge (the crawl's two frames along the path), with the leaves rustling."""
    return [*SFX('rustle'), TRAVERSE(path, seconds=seconds, sprite_set='crawl', facing=facing,
                                     then=[SET_CHAR(sprite_set='idle', facing=facing), *then])]


def INTO_VILLAGE():
    """From the lane into the hedge beside the mouse door, and out on the mice's side, a giant on hands and knees."""
    return CRAWL([(190, 690), (118, 676)], 'left', seconds=1.2, then=FADE([
        VIEW('village', at=VILLAGE_IN[0], walk_in=False), *CRAWL(VILLAGE_IN, 'right', seconds=1.6)]))


def OUT_OF_VILLAGE():
    """Down on hands and knees and into the hedge's tunnel mouth at the village's left edge, out of sight; then the lane."""
    return CRAWL(VILLAGE_OUT, 'left', seconds=1.6, then=FADE([
        VIEW('lane', at=LANE_IN[0], walk_in=False), *CRAWL(LANE_IN, 'right', seconds=1.2)]))


def ROW_ACROSS():
    """In the walnut boat across the brook, in the lane, where she is a speck at the far end; then the far bank."""
    return [TRAVERSE(ROW_BANK, seconds=0.8, facing='right', then=[
        *SFX('row'), TRAVERSE(ROW_OUT, seconds=3.0, sprite_set='row', facing='right',
                              then=FADE([VIEW('valley', at=VALLEY_LANDING, walk_in=False),
                                         SET_CHAR(sprite_set='idle', facing='up')]))])]


def ROW_BACK():
    return FADE([VIEW('lane', at=ROW_OUT[-1], walk_in=False), *SFX('row'),
                 TRAVERSE(list(reversed(ROW_OUT)), seconds=3.0, sprite_set='row', facing='left',
                          then=[TRAVERSE(list(reversed(ROW_BANK)), seconds=0.8, facing='down',
                                         then=[SET_CHAR(sprite_set='idle', facing='down')])])])


# the village's way in is the hedge's tunnel mouth at the painting's left edge (screen y 220-390, its floor at y 520):
# she comes out of the dark from beyond the frame and crawls down onto the path, never over the teapot house
VILLAGE_IN = [(-50, 518), (50, 526), (120, 588), (240, 640)]
VILLAGE_OUT = [(195, 640), (120, 588), (50, 526), (-60, 518)]
# the tunnel is at the back of the path, so she is smaller there, small enough for its arch, and grows to the village's
# giant size as she crawls out toward us (clamped beyond near_at: the whole floor but its top-left corner is size 2)
VILLAGE_DEPTH = {'far': 0.45, 'near': 1.0, 'far_at': [70, 522], 'near_at': [190, 600]}
LANE_IN = [(118, 690), (190, 690)]        # out of the hedge by the mouse door
# the boat is IN the brook (its water shows at y 360-378 beside the broken bridge, x 520-600), keel under the
# waterline's middle, never on the bank (the audit: it used to row up the dry path and over the far verge)
ROW_BANK = [(510, 412), (542, 390)]              # from her stand spot down to the water's edge beside the bridge
ROW_OUT = [(548, 377), (563, 373), (578, 369)]    # rowing across and a little downstream, keel in the water
VALLEY_LANDING = (262, 650)                       # the far bank, on the landing beside the boat, never in the river

# ── the hero herself ───────────────────────────────────────────────────────────────────────────────────────────────
dot = obj('dot', 'Dot', 'Me.', 0, 0, 1, 1, [
    I('look', SAY("Dot Penny, postwoman, first day. The cap is new. The rest of me is the usual size, wherever I stand.")),
    I('hand', SAY("Cap straight, satchel buckled. Ready for anything a letter can do.")),
    I('talk', SAY("Neither rain nor sleet nor broken bridges, Dot.")),
    U('apple', SAY("It's for someone. I'll know who when I meet them.")),
    U('letter', SAY("It isn't for me. That's the whole point of a letter.")),
], color='transparent', label='', walk_to=False, look_range=False)

# ── the lane (the hub) ────────────────────────────────────────────────────────────────────────────────────────────
LANE_START = (470, 600, 'down')
LANE_DEPTH = {'far_y': 392, 'far': 0.25, 'near_y': 715, 'near': 2.0}
KITE_AT = (680, 168)
APPLE_AT = (640, 292)                # bottom-centre of the apple, in the canopy
APPLE_MID = (640, 284)
APPLE_PINCH = [ADD('apple'), HIDE('apple'), SCORE('apple', 1), *SFX('pinch'),
               SAY("I shut one eye, line it up between finger and thumb, and pinch. It's in my hand. "
                   "A whole apple, apple-sized.")]
LITTLE_FRONT = (626, 716)           # where Mr. Little stands to reach the kite (his reaching hand under it)
LITTLE_FAR = (486, 392)
DOOR_ARRIVE = (480, 540)            # by the door, small: the giant's door towers over her
LANE_BACK = (300, 560)              # where she comes back to the lane: mid-size, so the giant dwarfs her
LANE_OUT = [(300, 560), (215, 625), (90, 735)]   # and where she walks off to the fair, growing as she goes             # where he appears, on the far side of the brook

LITTLE_SIZES = [{'size': round(2 ** (-i / 4), 4), 'file': m['file'], 'frame_width': m['frame_width'],
                 'frame_height': m['frame_height']}
                for i, m in ((i, side(f"little_walk_{round(100 * 2 ** (-i / 4))}")) for i in range(1, 13))]

lane_objs = [
    obj('mouse_door', 'Little red door', 'A red door no taller than a boot, in the roots of the hedge.', 65, 515, 70, 140, [
        I('look', SAY("A red door no taller than my boot, with a window like a button. A whole village of mice lives "
                      "behind this hedge, and every one of them gets post.")),
        # the first time she says how she gets in, and crawls once the words are read (they used to ride the crawl
        # into the village and hang over the mice); after that she just goes
        *[I(v, INTO_VILLAGE(), [F('hedge_crawled')]) for v in ('move', 'hand')],
        *[I(v, [SF('hedge_crawled'), SEQ(BEAT(SAY("I'd never fit through the door. Under the hedge, on hands and knees.")),
                                         BEAT(INTO_VILLAGE(), wait=0.1))]) for v in ('move', 'hand')],
        I('talk', SAY("Post!")),
        U('letter', SAY("Not for the mice. Theirs comes in thimbles.")),
    ], walk_to=(190, 690, 'left')),
    obj('hedge', 'The hedge', 'A thick, neat hedge running all the way down the lane.', 0, 330, 380, 190, [
        I('look', SAY("Box hedge, clipped neat. Down the lane it gets smaller and smaller, like everything does here.")),
        I('hand', SAY("Prickly, and full of small busy noises.")),
    ], look_range=False),
    obj('kite', 'Kite', "The children's kite, stuck high in the elm.", KITE_AT[0], KITE_AT[1], 70, 60, [
        I('look', SAY("The children's kite, tangled in the elm's top branches. They were flying it on the way to post their letter.")),
        I('hand', [*SFX('kite_snag'), SAY("I jump and flap my arms at it. It flaps back, and stays put. Some things are "
                                          "exactly as high as they look.")]),
        U('apple', SAY("If I throw the apple, I lose the apple and the kite stays put.")),
        U('letter', SAY("The letter is for the someone who can reach it.")),
    ], sprite=S('kite', hit_min=40), look_range=False, walk_to=(690, 645, 'up')),
    obj('elm', 'The elm', 'A huge old elm at the front of the lane.', 790, 0, 170, 600, [
        I('look', SAY("The oldest elm in Further. Gran used to say this valley has one rule: a thing is as big as it "
                      "looks. Stand under this tree and you'll believe her.")),
        *[I('hand', e, w) for e, w in WARNED('elm_warned',
            [SAY("Bark like an old boot, and no low branches. Gran said nobody's climbed it in a hundred years, and "
                 "nobody's climbed down it either.")],
            [SAY("One boot in the bark, one hand on a knot. Gran never had my shoes."),
             *FADE([*SFX('snap'), *FALL([(842, 150), (840, 690)], "Further Down",
                   "Nobody had climbed the elm in a hundred years, and Gran had been right about why. Dot reached the "
                   "second knot, which is further than most, and came down a good deal faster than she went up. "
                   "The kite wants someone with longer arms, not a postwoman with better shoes.", seconds=0.7)],
                   hold=0.3, back=0.3)])],
    ], look_range=False, walk_to=(840, 690, 'right')),
    obj('apple_tree', 'Apple tree', 'A little apple tree in the middle of the lane-side field.', 585, 200, 130, 140, [
        I('look', SAY("A little apple tree in the field. From here it would fit in my hat."), [BIG]),
        I('look', SAY("An apple tree, quite a big one now I'm under it.")),
        I('hand', SAY("The trunk's too smooth to climb, and the branches start way above my cap.")),
        U('apple', SAY("Put it back? I'd have to stand at the front of the lane again, and it took me long enough to pick.")),
    ], walk_to=(610, 410, 'right'), look_range=False),
    obj('apple', 'Red apple', 'One red apple on the apple tree.', APPLE_AT[0], APPLE_AT[1], 10, 10, [
        I('look', SAY("From back here that apple looks no bigger than a cherry, right beside my hand. Small enough "
                      "to pinch."), [BIG]),
        I('look', SAY("One red apple, high on the tree. From up close, a long way up.")),
        I('hand', LINE_UP(APPLE_MID, APPLE_PINCH), [BIG], in_place=True),
        I('hand', [SAY("Back to the front of the lane, then, where it looked like a cherry."), LINE_UP(
            APPLE_MID, APPLE_PINCH)], [F('apple_tried')], in_place=True),
        I('hand', [SF('apple_tried'), SAY("I jump. My hand gets nowhere near it: up close, the apple is six of me up "
                                          "the tree. From the front of the lane it looked like a cherry by my thumb.")]),
    ], sprite=S('apple', hit_min=34), walk_to=(700, 414, 'up'), look_range=False),
    obj('brook', 'The brook', 'A brook across the far end of the lane.', 0, 350, 960, 34, [
        I('look', SAY("From the front it's a ribbon you could step over. Walk up to it and it's a river."), [BIG]),
        I('look', SAY("Up close the brook is a river for someone my size: wide, quick and cold.")),
        I('move', [SAY("Into my walnut boat, and I row across with the pencil."), *ROW_ACROSS()], [F('crossed')]),
        I('hand', ROW_ACROSS(), [F('crossed')]),
        *[I('move', e, w) for e, w in WARNED('brook_warned',
            [SAY("Not without a boat. Up close it's a river at my size, and it's going somewhere in a hurry.")],
            [SAY("It's only a brook. From the front of the lane I could have stepped over it."),
             TRAVERSE([(510, 412), (512, 376)], seconds=0.7, sprite_set='panic', facing='right', hide_at_end=True,
                      then=[*SFX('splash'), DELAY(1.8, [DEATH("Swept Away",
                            "Up close, the brook was exactly as wide and quick as it looked, and Dot was exactly as "
                            "small. She was last seen going round the bend by the mill, holding her cap on. A boat her "
                            "own size would have been the thing.", 'splash')])])])],
        I('hand', SAY("Cold, and quick. Too wide to jump at this size.")),
        U('walnut_boat', [REM('walnut_boat'), SF('crossed'), SCORE('cross', 1),
                          SAY("I set the walnut shell on the water and step in. It fits me like a teacup fits a mouse. "
                              "A few strokes of the pencil and I'm across."), *ROW_ACROSS()]),
        U('walnut_shell', SAY("A boat, nearly. I'd need something to row with.")),
        U('apple', SAY("It would float. I wouldn't, on it.")),
    ], walk_to=(510, 412, 'up'), look_range=False),
    obj('bridge', 'Broken footbridge', 'A plank footbridge, snapped in the middle.', 430, 328, 105, 30, [
        I('look', SAY("The footbridge, snapped in the middle. The council have been seeing to it since the spring.")),
        I('hand', SAY("The planks sag right into the water. Not for walking on.")),
        U('pencil', SAY("A pencil makes a good oar and a very bad plank.")),
        U('walnut_shell', SAY("The shell's a boat, not a bridge. The water's the thing to put it on.")),
    ], walk_to=(470, 412, 'up'), look_range=False),
    obj('far_house', 'The Very Far House', "A tiny cottage on the farthest hill.", 745, 205, 75, 55, [
        I('look', SAY("The Very Far House, where Mr. Little lives. They say he's a giant, which is hard to believe when "
                      "his whole house fits behind my thumb.")),
        I('hand', SAY("I could cover it with a fingertip from here. Then it's still there when I lift it.")),
        U('acorn_cap', SAY("Whistling at a house a whole valley away. Nothing over there so much as notices.")),
        U('letter', SAY("If only. It looks close enough to post from here, but there's a whole valley in the way.")),
    ], look_range=False),
    prop('little_walk', 'Mr. Little', *LITTLE_FRONT, {**S('little_walk', pass_through=True), 'scale_with_depth': True,
         'sizes': LITTLE_SIZES, **({'frame_sounds': {'0': 'audio/giant_pad.mp3'}} if have('audio/giant_pad.mp3') else {})},
         visible=False),
    prop('butterfly_lane', 'Butterfly', 335, 478, S('butterfly', pass_through=True)),
    prop('little_reach', 'Mr. Little', *LITTLE_FRONT, S('little_reach', pass_through=True), visible=False, shadow=SHADOW(200, 16)),
    prop('little_kite', 'Mr. Little', *LITTLE_FRONT, S('little_kite', pass_through=True), visible=False, shadow=SHADOW(200, 16)),
]

# ── the mouse village (Dot at size 2) ─────────────────────────────────────────────────────────────────────────────
ACORN_MID = (677, 201)
# the Under-Hedge Home Guard (the Pinned death): out of the teapot, the boot and the flowerpot, pins up, round her feet
GUARD_FROM = [('guard_a', (190, 470)), ('guard_b', (392, 412)), ('guard_c', (806, 474))]
GUARD_RUNS = [('guard_a', [(206, 640)]), ('guard_b', [(330, 600)]), ('guard_c', [(560, 620), (390, 660)])]
QUILL_AT = (455, 560)               # on the path by the post office, clear of where Dot stands to reach the chimney
CHIMNEY_SPOT = (*spot_for(ACORN_MID), 'right')
village_objs = [
    obj('post_office', 'Post office', "The mice's post office, an old red money box.", 545, 240, 170, 190, [
        I('look', SAY("Further Under-Hedge Post Office: a red money box with a door in it. Smoke's pouring out of "
                      "the door and the window, because none of it can get up the chimney."), [NF('acorn_out')]),
        I('look', SAY("The post office, smoking out of its chimney as it should. The last of the smoke is still "
                      "drifting out of the door.")),
        I('hand', SAY("I'd only fit a finger in the door. Two, if I took my glove off.")),
        I('talk', SAY("Hello? Anyone sorting?")),
        U('letter', SAY("It's already stamped. It needs delivering, not posting.")),
    ], walk_to=(470, 640, 'right'), look_range=False),
    obj('chimney', 'Chimney', "The post office's tin chimney, with an acorn stuck in the top.", 648, 178, 60, 72, [
        I('look', SAY("A fat acorn, stuck in the chimney like a cork in a bottle. That's why the smoke has nowhere to "
                      "go."), [NF('acorn_out')]),
        I('look', SAY("A clear chimney, smoking away.")),
        I('hand', POSE('pinch', 'right', 1.2, after=[ADD('acorn'), ADD('walnut_shell'), SF('acorn_out'),
                   SHOW('chimney_clear'), SCORE('acorn', 1), *SFX('acorn_pop'),
                   SEQ(BEAT(SAY("From up here it's easy: finger, thumb, and pop. Out comes the acorn.")),
                       BEAT(QUILL("Oh! Oh, you great lovely lump! Can you see what you've done? The smoke's going up the "
                                  "chimney where it belongs!"), wait=0.4),
                       BEAT(QUILL("Take the parcel boat, my duck. We row the post over the brook in it, but you've "
                                  "earned it."), wait=0.3),
                       BEAT(QUILL("And keep that acorn. Twist the cap off and blow across it, and it'll wake a sheep "
                                  "three fields away."), wait=0.3))]), [NF('acorn_out')]),
        I('hand', SAY("It's drawing nicely now. I'll leave it be.")),
    ], walk_to=CHIMNEY_SPOT, look_range=False),
    prop('chimney_clear', 'Chimney', 677, 224, S('chimney_clear', pass_through=True), visible=False),
    obj('quill', 'Mrs. Quill', 'Mrs. Quill, the postmistress, a field mouse in a striped apron.', QUILL_AT[0] - 30,
        QUILL_AT[1] - 104, 60, 104, [
        I('look', SAY("A field mouse in a frilly cap and a striped apron, with a post bag the size of a peppercorn. "
                      "She's coughing fit to burst."), [NF('acorn_out')]),
        I('look', SAY("Mrs. Quill, postmistress of Further Under-Hedge, beaming up at me.")),
        I('talk', SEQ(BEAT([SAY("Good morning! Are you all right down there?"), *SFX('cough')]),
                      BEAT(QUILL("Hhkk! Morning, dear! Hhkk! Something's stopped our chimney, and the whole office is "
                                 "full of smoke. I can't see a stamp in front of me."), wait=0.3),
                      BEAT(QUILL("We've tried poles and ladders. It's ever so high, for a mouse."),
                           wait=0.3)), [NF('acorn_out')]),
        I('talk', SEQ(BEAT(SAY("Mrs. Quill, how do I get a letter to the Very Far House?")),
                      BEAT(QUILL("Over the brook in the parcel boat, up the hill, and in at the door, dear. My granny "
                                 "always said: in Further, if a thing looks within reach, it is."),
                           wait=0.3),
                      BEAT(QUILL("She was a very small mouse with very long arms, my granny."),
                           wait=0.3))),
        U('apple', SAY("She'd need a cart for it, and six cousins.")),
        U('letter', QUILL("Already stamped? Then it wants delivering, dear, not posting.")),
        U('acorn', QUILL("Keep it, dear. The cap's the useful bit.")),
        U('pencil', QUILL("Ooh, a post-office pencil. We use a pin.")),
    ], walk_to=(330, 610, 'right'), talk_range=False, look_range=False,
        fallbacks={'use_item': "Mrs. Quill peers up at the {item}. \"Very nice, dear. Far too big for me.\""}),
    prop('quill_cough', 'Mrs. Quill', QUILL_AT[0], QUILL_AT[1], S('quill_cough', pass_through=True), visible_when=[NF('acorn_out')],
         shadow=SHADOW(44)),
    prop('quill_happy', 'Mrs. Quill', QUILL_AT[0], QUILL_AT[1], S('quill', pass_through=True), visible_when=[F('acorn_out')],
         shadow=SHADOW(44)),
    # the painted smoke over the chimney, covered while the acorn corks it (build_sprites.py: plume_cover)
    prop('plume_cover', 'Smoke', 726, 192, S('plume_cover', pass_through=True), visible_when=[NF('acorn_out')]),
    obj('teapot_house', 'Teapot house', 'A cottage made from an old teapot.', 105, 290, 165, 180, [
        I('look', SAY("A teapot with a door in it. The spout must be the chimney. Somebody has very good tea.")),
        I('hand', SAY("Warm. Somebody's home.")),
        U('apple', SAY("An apple on their doorstep would be a boulder in their garden. They have enough trouble with me.")),
        I('talk', SAY("Morning! No post for you today, sorry.")),
    ], look_range=False),
    obj('boot_house', 'Boot house', 'A house made from an old boot.', 330, 255, 125, 150, [
        I('look', SAY("Somebody's old boot, laced up tight and lived in. I'd know that hobnail anywhere: it's the "
                      "size of my thumbnail, so it must be Mr. Little's.")),
        I('hand', SAY("Leather, and very well polished by the mice.")),
        U('pencil', SAY("I could write MR. LITTLE on the heel. The mice would only polish it off again.")),
    ], look_range=False),
    obj('pot_house', 'Flowerpot house', 'An upturned flowerpot with a door and a window.', 750, 315, 115, 160, [
        I('look', SAY("An upturned flowerpot with a round door. The drainage hole is a skylight.")),
        I('hand', SAY("Terracotta, warm from the sun that gets in here.")),
    ], look_range=False),
    obj('laundry', 'Washing line', 'A washing line of mouse laundry.', 262, 375, 60, 40, [
        I('look', SAY("Washing the size of postage stamps. One of them is a postage stamp. A mouse in the teapot "
                      "window is watching me look at it.")),
        *[I('hand', e, w) for e, w in WARNED('laundry_warned',
            [*SFX('sparkle'), SAY("I reach for the stamp, and a very small bell starts ringing somewhere down the "
                                  "street. I put my hand in my pocket.")],
            [SAY("Just the stamp. Nobody misses a stamp."), *SFX('snap'),
             *SFX('sparkle'), *[x for g, path in GUARD_RUNS for x in (SHOW(g), MOVE_OBJ(g, path, seconds=1.1))],
             CUE('red_pulse'), DOWN('panic', 'right', [DEATH("Pinned",
                 "The Under-Hedge Home Guard turned out with every sewing pin in the village and pinned the giant "
                 "thief to the hedge by her cuffs. Mrs. Quill was very sorry, dear, but rules are rules. Among the "
                 "mice, a giant keeps her hands to herself, and to chimneys.", 'thud')])])],
    ], look_range=False),
    *[prop(g, 'Home Guard', x, y, S('home_guard', pass_through=True), visible=False, shadow=SHADOW(40))
      for g, (x, y) in GUARD_FROM],
    obj('back_to_lane', 'The tunnel through the hedge', 'The way back out through the hedge.', 0, 290, 100, 240, [
        I('look', SAY("The tunnel I came in by, root-arched and dark. Back out through the hedge, to the lane.")),
        I('move', OUT_OF_VILLAGE()),
        I('hand', OUT_OF_VILLAGE()),
    ], walk_to=(195, 640, 'left'), color=NAV_COLOR),
]

# ── the far side (Dot tiny) ───────────────────────────────────────────────────────────────────────────────────────
SHEEP_AT = (548, 372)
SHEEP_OFF = (592, 488)         # down the grass below the path, off the floor (round 5: not into the far fields)
EDGE = (372, 586)              # the outer (left) edge of the hillside path, over the long slope down to the river
RILED_WARN = [*SFX('baa'), SAY("She lowers her head and paws the turf, and looks at me down her whole long nose. "
                               "Whistling at her twice would be a very short conversation.")]
BUTTED = [*SFX('whistle'), *SFX('baa'), SAY("Just once more, to be sure."),
          MOVE_OBJ('sheep_up', [(536, 400)], seconds=0.35, facing='left'), CUE('shake'),
          *FALL([(512, 404), (470, 452), (430, 740)], "Butted",
                "The second whistle was one too many. The ewe lowered her head and sent the postwoman rolling all the "
                "way down the hill, then lay back down across the path, which was hers. A woken sheep wants something to eat, "
                "not more music.", seconds=1.1)]
DOOR_PATH = [(150, 692), (362, 640), DOOR_ARRIVE]   # up the giant's path from the gate: huge at the front, small at the door


def BACK_THROUGH_GATE():
    """Back out of the gate: she comes through it at the top of the valley path and walks a few steps down it."""
    return [*SFX('gate_creak'), *FADE([VIEW('valley', at=(710, 472), walk_in=False),
                                       TRAVERSE([(710, 472), (740, 515)], facing='down',
                                                then=[SET_CHAR(sprite_set='idle', facing='down')])])]


def THROUGH_GATE():
    return [*SFX('gate_creak'), *FADE([VIEW('doorstep', at=DOOR_PATH[0], walk_in=False),
                                       TRAVERSE(DOOR_PATH, facing='up', then=[SET_CHAR(sprite_set='idle', facing='up')])])]


def whistle(line, first=()):
    """Waking the sheep: the whistle pose, then (as it ends) her sheet swapped and her answer; `first` (the cap off the
    acorn) as the pose ends too, so nothing changes while Dot is still blowing."""
    return POSE('whistle', 'right', 1.6, after=[*first, SF('sheep_awake'), HIDE('sheep_asleep'), SHOW('sheep_up'),
            SCORE('whistle', 1), *SFX('whistle'),
            SEQ(BEAT(SAY(line)),
                BEAT([*SFX('baa'), SAY("She's up! All four legs at once. And not one step out of my way.")], wait=1.4))])


APPLE_ROLL_FROM = (524, 402)   # from Dot's hand at the sheep's stand spot
APPLE_ROLL_END = (604, 494)    # down the grass, just ahead of where the sheep stops
valley_objs = [
    obj('sheep', 'Sheep', 'A sheep, fast asleep across the top of the path.', SHEEP_AT[0] - 9, SHEEP_AT[1] - 15, 58, 43, [
        I('look', SAY("A sheep, fast asleep right across the only path, where it runs over the top of the bluff. "
                      "There's no stepping over her."), [NF('sheep_awake')]),
        I('look', SAY("Wide awake and glaring at me, and still in the way.")),
        I('talk', SAY("Excuse me! EXCUSE ME! Up here my voice is about the size of a beetle's. I might as well be a dandelion."),
          [NF('sheep_awake')]),
        I('talk', [*SFX('baa'), SAY("She says baa. I think it's rude.")]),
        I('hand', SAY("I push. It's like pushing a warm cloud that snores."), [NF('sheep_awake')]),
        *[I('hand', e, w) for e, w in WARNED('sheep_shoved',
            [SAY("I push. She stamps a hoof the size of a tea tray an inch from my shoe. That was a warning, and "
                 "I know one when I see one.")],
            [SAY("Shoo! Go on!"), *SFX('baa'), MOVE_OBJ('sheep_up', [(540, 400)], seconds=0.5, facing='left'),
             *LAID_OUT("Trodden On",
                "At Dot's size a sheep is a haystack with opinions, and this one had run out of patience. She settled "
                "the matter with one hoof. A sheep that's awake wants feeding, not shoving.", None)],
            when=[F('sheep_awake')])],
        U('acorn_cap', whistle("I blow across the acorn cap as hard as I can."), [NF('sheep_awake')]),
        *[U('acorn_cap', e, w) for e, w in WARNED('sheep_riled', RILED_WARN, BUTTED, when=[F('sheep_awake')])],
        # the acorn itself does it too: she twists the cap off first (no dead end for a player who never looked at it)
        U('acorn', [*SFX('acorn_pop'), *whistle("I twist the cap off the acorn and blow across it as hard as I can.",
                                                first=[REM('acorn'), ADD('acorn_cap')])], [NF('sheep_awake')]),
        *[U('acorn', e, w) for e, w in WARNED('sheep_riled', RILED_WARN, BUTTED, when=[F('sheep_awake')])],
        U('apple', SAY("You can't bribe a sheep in her sleep."), [NF('sheep_awake')]),
        U('apple', [REM('apple'), SF('sheep_moved'), HIDE('sheep_up'), HIDE('sheep'), SHOW('sheep_eat'),
                    SCORE('sheep', 1),
                    SHOW('apple_roll'), MOVE_OBJ('apple_roll', [APPLE_ROLL_END], seconds=1.1, hide_at_end=True),
                    *SFX('baa_crunch'), MOVE_OBJ('sheep_eat', [SHEEP_OFF], seconds=1.6, facing='right'),
                    SAY("I roll the apple down the grass. It's a boulder at this size. She trots after it, and the path "
                        "is mine.")], [F('sheep_awake')]),
        U('letter', SAY("She'd eat it.")),
        U('walnut_shell', [*SFX('baa'), SAY("She sniffs the shell. It isn't an apple, and she says so.")],
          [F('sheep_awake')]),
        U('pencil', SAY("Poking a sheep with a pencil: nobody's idea of a good morning.")),
    ], sprite=None, walk_to=(512, 404, 'right'), look_range=False),
    prop('apple_roll', 'Apple', *APPLE_ROLL_FROM, S('apple', pass_through=True), visible=False),
    prop('sheep_asleep', 'Sheep', SHEEP_AT[0] + 20, SHEEP_AT[1] + 28, S('sheep_asleep', pass_through=True),
         shadow=SHADOW(54)),
    # awake, she faces Dot (the sheet faces right; flipped, she looks down her nose at the postwoman on her left)
    prop('sheep_up', 'Sheep', SHEEP_AT[0] + 20, SHEEP_AT[1] + 28, {**S('sheep_awake', pass_through=True), 'flip': True},
         visible=False, shadow=SHADOW(46)),
    # fed, she trots down the grass after the apple and stays there eating, a thing to click like any other
    obj('sheep_eat', 'Sheep', 'The sheep, eating my apple on the grass.', SHEEP_AT[0] + 20, SHEEP_AT[1] + 28, 60, 52, [
        I('look', SAY("Down on the grass with my apple, chewing like it owes her money. The path is all mine.")),
        I('talk', [*SFX('baa'), SAY("Enjoy it. It was a cherry when I picked it.")]),
        I('hand', SAY("Not while she's eating. I know that look from the sorting office at lunchtime.")),
        U('acorn_cap', SAY("One whistle was plenty. She's busy, and I'd like to keep it that way.")),
    ], sprite={**S('sheep_eat'), 'flip': True}, visible=False, walk_to=False, look_range=False, talk_range=False,
        shadow=SHADOW(46)),
    prop('butterfly_valley', 'Butterfly', 300, 470, S('butterfly', pass_through=True, frame_rate=5)),
    obj('gate', 'The gate', 'A wooden gate in the wall, to the Very Far House.', 715, 370, 75, 100, [
        I('look', SAY("A gate in the wall, and a path up to Mr. Little's door. His house looks a great deal less "
                      "tiny from here.")),
        I('move', THROUGH_GATE(), [F('sheep_moved')]),
        I('hand', THROUGH_GATE(), [F('sheep_moved')]),
        I('move', SAY("The gate's past the top of the bluff, and the sheep is lying across the only way there.")),
        I('hand', SAY("Not while there's a sheep across the path. She's the size of a haystack, from down here.")),
    ], walk_to=(710, 472, 'right'), color=NAV_COLOR),
    obj('big_house', 'The Very Far House', "Mr. Little's cottage, much bigger close up.", 765, 130, 195, 180, [
        I('look', SAY("The Very Far House. From the lane it was a crumb. From here it's a perfectly normal house for "
                      "a giant.")),
        I('hand', SAY("Not from here. The gate first.")),
        U('letter', SAY("From here it's still a whole field away. The gate first.")),
    ], look_range=False),
    obj('view', 'The valley', 'The whole valley, spread out below.', 0, 230, 480, 230, [
        I('look', SAY("The whole valley like a quilt: the village, the river, the lane I walked down. From up here "
                      "the village would fit in my satchel. I think I'm the size of a crumb to them.")),
        I('hand', SAY("Too far below to touch. Or too small. It's hard to say, in Further.")),
        U('apple', SAY("Roll it down? It'd be a boulder all the way to the village, and somebody down there would mind.")),
        *[I('move', e, w, in_place=True) for e, w in WARNED('edge_warned',
            [TRAVERSE([EDGE], from_here=True, facing='left'),
             SAY("Off the path the hill drops away to the river, a hundred of me deep. In Further that's exactly how "
                 "deep it is. I step back.")],
            [TRAVERSE([EDGE], from_here=True, facing='left', then=[
                SAY("Gran's rule is for apples and letterboxes. A hill is only a hill. Isn't it?"),
                DELAY(1.2, FALL([EDGE, (330, 620), (290, 740)], "As Deep as It Looks",
                    "From the path the hillside looked a hundred Dots deep. In Further everything is exactly as big as "
                    "it looks, the hillside included, and Dot rolled every inch of it, into the river at the bottom. "
                    "The way to the Very Far House is up the path, not down the hill."))])])],
    ], look_range=False),
    obj('boat_bank', 'Walnut boat', 'My walnut boat, pulled up on the bank.', 100, 650, 70, 40, [
        I('look', SAY("My walnut boat, with the pencil for an oar.")),
        I('move', ROW_BACK()),
        I('hand', ROW_BACK()),
    ], sprite=S('boat', hit_min=40), walk_to=(240, 650, 'left'), color=NAV_COLOR),
]

LETTERBOX_MID = (478, 198)
DOOR_EXIT = [(120, 690), (-90, 708)]     # down the path and out of the picture at its bottom-left, toward the gate (off the frame: no hide needed, so she is back in the lane)


def POST():
    """The letter goes in the letterbox, and Mr. Little reads it behind the door; then she runs back to the lane."""
    return [REM('letter'), SF('letter_posted'), SCORE('letter', 2), *SFX('letterbox'),
            SHOW('letter_slip'), MOVE_OBJ('letter_slip', [(LETTERBOX_MID[0], LETTERBOX_MID[1] + 2)], seconds=0.6,
                                          hide_at_end=True),
            SEQ(BEAT(SAY("One eye shut, finger and thumb. The letterbox is right there. In it goes.")),
                BEAT(LITTLE("Well, I never. A letter? For me?"), wait=1.4),
                BEAT(LITTLE("A fair? With a tea tent? And they want me?"), wait=0.6),
                BEAT(LITTLE("Dear, dear. I'd better find my good hat."), wait=0.6),
                BEAT(SAY("He's coming! I'd better be back in the lane before he is."), wait=0.6),
                # she hurries off down the path, out of the picture on the left, the way she came; then the lane
                BEAT(TRAVERSE([spot_for(LETTERBOX_MID), *DOOR_EXIT], seconds=1.6, facing='left'),
                     wait=1.0),
                BEAT(FADE([VIEW('lane', at=LANE_BACK, walk_in=False)], seconds=0.6, hold=0.6, back=0.9), wait=1.4,
                     after_voice=False),
                in_view=False)]


# ── the doorstep (Dot from small at the door to twice her size at the front) ──────────────────────────────────────
CHALK_SPOT = spot_for(LETTERBOX_MID)       # where she stands for the letterbox to sit between finger and thumb
LETTER_TRY = ("Back to the chalk cross, then, where the letterbox looks mouse-sized.")
door_objs = [
    # the door first: the knocker and the letterbox sit on it, so they come after it and take the clicks on top
    obj('door', 'The front door', 'A round blue door, as tall as a house.', 300, 20, 360, 440, [
        I('look', SAY("A round blue door, as tall as our whole house, with a knocker I could sit in and a letterbox "
                      "ten of me up.")),
        I('hand', [*POSE('knock', 'right', 1.2), *SFX('knock_small'),
                   SAY("I knock. It sounds like a moth landing. Nothing.")]),
        I('talk', SAY("Mr. Little! Post! ... From down here, I'm a whisper.")),
        U('acorn_cap', SAY("Through a door this thick, the whistle would only annoy his hat.")),
        U('letter', SAY("Under the door? It's a giant's draught excluder. The letterbox, then.")),
    ], walk_to=(420, 530, 'right'), look_range=False),
    obj('knocker', 'Door knocker', 'An iron ring knocker.', 445, 235, 70, 100, [
        I('look', SAY("An iron ring, the size of a cartwheel. I'd need to be twice this size to lift it.")),
        I('hand', SAY("I can't reach it. And if I could, I couldn't lift it.")),
        U('acorn_cap', SAY("A knocker doesn't listen. It's the one that does the talking.")),
    ], walk_to=(480, 525, 'up'), look_range=False),
    obj('letterbox', 'Letterbox', 'A brass letterbox, high in the giant door.', 432, 175, 92, 45, [
        I('look', SAY("From back here the letterbox is right in front of my nose. Gran's rule says that's close "
                      "enough."), [BIG]),
        I('look', SAY("A brass letterbox, ten of me up the door. From the front of the path, where somebody's chalked "
                      "a cross, it looked no bigger than a stamp.")),
        I('hand', SAY("From here I could pinch it. It's the letter that wants to go in, not my fingers."), [BIG],
          in_place=True),
        I('hand', SAY("I can't reach it from the step: it's ten of me up.")),
        U('letter', LINE_UP(LETTERBOX_MID, POST()), [BIG], in_place=True),
        U('letter', [SAY(LETTER_TRY), LINE_UP(LETTERBOX_MID, POST())], [F('letter_tried')], in_place=True),
        U('letter', [SF('letter_tried'),
                     SEQ(BEAT(SAY("I stretch. I hop. The letterbox is still ten of me up the door.")),
                         BEAT(SAY("Back at the front of the path somebody's chalked a cross, with an arrow pointing "
                                  "up here. From there it looked small enough to post.")))]),
    ], walk_to=(480, 525, 'up'), look_range=False),
    obj('chalk', 'Chalk cross', 'A chalk cross on the path, with an arrow.', CHALK_SPOT[0], CHALK_SPOT[1] + 6, 40, 24, [
        I('look', SEQ(BEAT(SAY("A chalk cross on the flagstones, with an arrow pointing up at the letterbox, and "
                               "tiny footprints all round it.")),
                      BEAT(SAY("The mice deliver here. From this spot, I'd bet, a giant's letterbox is exactly "
                               "mouse-sized.")))),
        I('hand', TRAVERSE([CHALK_SPOT], from_here=True, facing='right', then=[
            SAY("I stand on the cross and look up. The letterbox sits right by my fingertips, the size of a stamp.")]),
          in_place=True),
        U('letter', LINE_UP(LETTERBOX_MID, POST()), in_place=True),
    ], sprite=S('chalk_mark', hit_min=44), layer='floor', look_range=False),
    prop('letter_slip', 'Letter', LETTERBOX_MID[0] - 10, LETTERBOX_MID[1] + 14, S('letter_slip', pass_through=True, edge_ok=['top']),
         visible=False),
    obj('geraniums', 'Geraniums', 'A pot of red geraniums the size of a tree.', 145, 265, 170, 300, [
        I('look', SAY("Geraniums as big as an apple tree, and they smell like a whole summer. The bee working them is "
                      "the size of a spaniel, from down here.")),
        *[I('hand', e, w) for e, w in WARNED('bee_warned',
            [*SFX('buzz'), SAY("I reach for a flower, and the bee working it turns round with a buzz like a "
                               "kettle. I take my hand back, slowly.")],
            [SAY("Just one, for my cap. He can spare one."), *SFX('buzz'), MOVE_OBJ('bee', [(330, 300)], seconds=0.4),
             CUE('red_pulse'), DOWN('panic', 'right', seconds=2.2, then=[DEATH("Stung",
                 "At Dot's size a bee is the size of a spaniel, and every bit as fond of its geraniums. Dot ran a "
                 "long way, very fast, in a very small circle. A giant's flowers are for looking at, from a "
                 "respectful distance.", 'buzz')])])],
    ], look_range=False, walk_to=(330, 560, 'left')),
    obj('scraper', 'Boot scraper', 'An iron boot scraper.', 710, 365, 115, 195, [
        I('look', SAY("A boot scraper. It's a fence, at my size.")),
        I('hand', SAY("Iron, and muddy. His boots must be the size of rowing boats.")),
        U('pencil', SAY("Run a pencil along a boot scraper and you get a shorter pencil.")),
    ], look_range=False, walk_to=(690, 606, 'right')),     # beside it, not in front of it
    prop('bee', 'Bee', 232, 330, S('bee', pass_through=True)),
    prop('butterfly_door', 'Butterfly', 908, 318, S('butterfly', pass_through=True, frame_rate=5)),   # on the hedge, not a speck on the white wall
    obj('door_back', 'Back to the gate', 'The path back down to the gate.', 0, 640, 120, 80, [
        I('look', SAY("Back down the path to the gate.")),
        I('move', BACK_THROUGH_GATE()),
        I('hand', BACK_THROUGH_GATE()),
    ], walk_to=(120, 690, 'left'), color=NAV_COLOR),
]



TOP_MAX = 150      # characters: two lines of the talk box, which then ends above the letterbox


def on_top(node):
    """Every line in `node` shown at the top of the picture: on the doorstep the puzzle is the path at the bottom
    (the chalk cross under her feet), so no line may cover it. A line there keeps to two lines of the box, so the
    box never reaches the letterbox either (a three-line box touched it: the Polish Lead's 200% pass)."""
    if isinstance(node, dict):
        if node.get('type') == 'message':
            node['position'] = 'top'
            assert len(node.get('text', '')) <= TOP_MAX, f'doorstep line over two lines: {node["text"][:60]}...'
        for v in node.values():
            on_top(v)
    elif isinstance(node, list):
        for v in node:
            on_top(v)
    return node


on_top(door_objs)

# ── items and combinations ────────────────────────────────────────────────────────────────────────────────────────
items = [
    item('letter', 'Letter for Mr. Little', 'The children\'s letter to Mr. Little.',
         "To Mr. Little, the Very Far House. A crayon kite in the corner, a red wax seal, and three spellings of \"please\".",
         icon_file='items/letter.png'),
    item('pencil', 'Pencil', 'My post-office pencil.', "My post-office pencil, for signatures. Long as my hand.",
         icon_file='items/pencil.png'),
    item('apple', 'Apple', 'Cherry-sized when I picked it; apple-sized in my hand.', "A red apple. It was cherry-sized when I picked it. Now it's apple-sized, "
         "because I'm me-sized again.", icon_file='items/apple.png'),
    {**item('acorn', 'Acorn', 'A fat acorn with its cap on.', "A fat acorn from the mice's chimney. Its cap is "
            "loose: I could twist it off.", icon_file='items/acorn.png'),
     # a player examines an item only with Look (a click on it in Items), so the look twists the cap off
     'examine': [I('look', [REM('acorn'), ADD('acorn_cap'), *SFX('acorn_pop'),
                            SAY("A fat acorn from the mice's chimney, with a loose cap. I twist it off: a neat little "
                                "cup, with a lip to blow across. The nut can go to a squirrel.")])]},
    item('acorn_cap', 'Acorn cap', 'Blow across its lip and it shrieks like a kettle.', "An acorn cap. Hold it between your thumbs, blow "
         "across the lip, and it shrieks like a kettle.", icon_file='items/acorn_cap.png'),
    item('walnut_shell', 'Walnut shell', "The mice's parcel boat.", "Half a walnut shell: the mice's parcel boat. "
         "Right now it fits in my palm.", icon_file='items/walnut_shell.png'),
    item('walnut_boat', 'Walnut boat', 'A walnut shell with a pencil for an oar.', "A walnut shell with a pencil for "
         "an oar. It's a very small boat, for a very small me.", icon_file='items/walnut_boat.png'),
]
FALLBACKS = {
    'letter': ["Not for {object}. It's for Mr. Little, and only Mr. Little."],
    'pencil': ["I could write {object} a note. I don't think {object} reads."],
    'apple': ["The apple's for someone hungry, and {object} isn't."],
    'acorn': ["The acorn does nothing for {object}. The cap might do something, off it."],
    'acorn_cap': ["I could whistle at {object}. It wouldn't wake up any more than it is."],
    'walnut_shell': ["Half a walnut shell won't help with {object}. It wants water."],
    'walnut_boat': ["A boat for the brook, not for {object}."],
}
for it in items:
    it['fallback'] = FALLBACKS[it['id']]

COMBOS = [
    combo('walnut_shell', 'pencil', 'walnut_boat', "I lay the pencil across the shell: an oar. Wider than the boat, "
          "but so is everything I own.", then=[SCORE('boat', 1), *SFX('combine')]),
    combo('acorn', 'pencil', 'acorn', "I could lever the cap off with the pencil. Or just twist it off with my "
          "fingers.", consumes=False),
    combo('apple', 'walnut_shell', 'apple', "An apple in a walnut shell. One of them is in the wrong size of story.",
          consumes=False),
]

# ── hints (last match wins: the unconditional one first) ──────────────────────────────────────────────────────────
H_GOAL = H("I've a letter for Mr. Little at the Very Far House, over the brook. The footbridge is broken.",
           nudge="My letter goes to the tiny house on the far hill.")
hints = {
    'lane': [
        H_GOAL,
        H("Back here at the brook I'm small. A small enough boat would carry me. The mice might have one.",
          [NHAS('walnut_shell'), NHAS('walnut_boat'), NF('crossed')],
          nudge="The bridge is broken. Maybe someone small has a boat."),
        H("I'll go through the little red door in the hedge and see the mice.",
          [NF('acorn_out')], nudge="There's a little red door in the hedge, at the front."),
        H("A walnut shell needs an oar. My pencil would do: I'll put them together.",
          [HAS('walnut_shell'), HAS('pencil')], nudge="Half a boat. What could I row with?"),
        H("I'll use the walnut boat on the brook. Up close it's my size.", [HAS('walnut_boat')],
          nudge="I've a boat. The brook is at the far end of the lane."),
        H("From the very front of the lane, at the bottom of the picture, the apple looks small enough to pinch. I'll "
          "stand there and take it.",
          [NHAS('apple'), SHOWN('apple'), F('acorn_out')], nudge="That apple looks very small from the front of the lane."),
    ],
    'village': [
        H("Mrs. Quill runs the post here. The mice might know a way over the brook.",
          nudge="My letter goes over the brook. The mice deliver too."),
        H("The chimney's stopped with an acorn. I'm a giant in here: I'll just pull it out.", [NF('acorn_out')],
          nudge="Why is the smoke coming out of the door?"),
        H("Mrs. Quill gave me the parcel boat. Back to the lane, and the brook.", [F('acorn_out')],
          nudge="I've half a walnut shell, and a brook to cross."),
    ],
    'valley': [
        H("The Very Far House is through the gate at the top of the path.", nudge="Up the path, to the gate."),
        H("The sheep is asleep across the path. I need to be loud. Mrs. Quill said the acorn's cap makes a whistle.",
          [NF('sheep_awake')], nudge="How does someone my size wake a sheep?"),
        H("I'll blow across the acorn's cap at the sheep: use the acorn on her.", [NF('sheep_awake'), HAS('acorn')],
          nudge="The acorn's cap is loose."),
        H("She's awake but won't budge. Something to eat would move her. The apple in the lane, from the front.",
          [F('sheep_awake'), NF('sheep_moved'), NHAS('apple')], nudge="What does a sheep want more than a nap?"),
        H("I'll give the apple to the sheep.", [F('sheep_awake'), NF('sheep_moved'), HAS('apple')],
          nudge="She's awake and hungry. I've an apple."),
        H("Through the gate to the Very Far House.", [F('sheep_moved')], nudge="The path's clear to the gate."),
    ],
    'doorstep': [
        H("The letter goes in Mr. Little's letterbox.", nudge="Post for Mr. Little."),
        H("I'll stand on the chalk cross at the front of the path, where the letterbox looks stamp-sized, and use "
          "the letter on the letterbox from there.", [HAS('letter')],
          nudge="Up close the letterbox is ten of me up. How does it look from the chalk cross at the front of the path?"),
    ],
}

# ── views ──────────────────────────────────────────────────────────────────────────────────────────────────────────
from build_floors import inset as floor_inset


def area(room, **kw):
    a = floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds', 'floor_masks', f'{room}.png'), inset=floor_inset(room))
    a.update(kw)
    return a


def band(y0):
    return [[0, y0], [960, y0], [960, 720], [0, 720]]


def zones(big_from):
    """dot_size = big where she stands near the camera (size 1.41 and up)."""
    return [{'flag': 'dot_size', 'value': 'big', 'region': band(big_from)}]


def view(id, name, objs, char_at, walk_area, extra=None):
    v = {'id': id, 'name': name, 'background_key': id, 'background_file': f'backgrounds/{id}.webp',
         'objects': [o['id'] for o in objs] + ['dot'],
         'character': {'x': char_at[0], 'y': char_at[1], 'facing': char_at[2], 'sprite_set': 'idle', 'object_id': 'dot'},
         'walk_area': walk_area, 'hints': hints[id]}
    if extra:
        v.update(extra)
    return v


def motes(region, count=8, color=(255, 250, 210), opacity=0.3, **kw):
    return {'kind': 'drift', 'region': region, 'count': count, 'angle': 80, 'spread': 30, 'speed': 6, 'sway': 4,
            'period': [6, 11], 'size': [1, 2], 'opacity': opacity, 'color': list(color), **kw}


SMOKE = {'kind': 'drift', 'region': {'x': 662, 'y': 120, 'width': 30, 'height': 70}, 'count': 10, 'angle': -88,
         'spread': 12, 'speed': 14, 'sway': 5, 'period': [3, 6], 'size': [2, 4], 'opacity': 0.4,
         'color': [200, 200, 205], 'when': [F('acorn_out')]}
SMOKE_INDOORS = {'kind': 'drift', 'region': {'x': 655, 'y': 290, 'width': 60, 'height': 90}, 'count': 14, 'angle': -80,
                 'spread': 30, 'speed': 10, 'sway': 8, 'period': [3, 6], 'size': [2, 5], 'opacity': 0.45,
                 'color': [190, 190, 196], 'when': [NF('acorn_out')]}
SUN = lambda x, y, r=0.3: {'flicker': False, 'lights': [light(x, y, r, [255, 240, 190], 0.15, 0.12, 0.12)]}
views = [
    view('lane', 'The Lane', lane_objs, LANE_START,
         area('lane', depth_scale=LANE_DEPTH, zones=zones(600)),
         {'particles': [{'kind': 'twinkle', 'region': {'x': 0, 'y': 350, 'width': 960, 'height': 34}, 'anchor': 'bright',
                         'threshold': 170, 'count': 12, 'color': [255, 255, 255], 'opacity': 0.7},
                        motes({'x': 0, 'y': 0, 'width': 960, 'height': 380}, 6)],
          'ambient_lighting': SUN(0.75, 0.12)}),
    view('village', 'Under the Hedge', village_objs, (240, 640, 'right'), area('village', scale=2, depth_scale=VILLAGE_DEPTH),
         {'particles': [motes({'x': 220, 'y': 0, 'width': 300, 'height': 400}, 10, opacity=0.35), SMOKE, SMOKE_INDOORS],
          'ambient_lighting': {'flicker': False, 'lights': [light(0.34, 0.1, 0.28, [255, 236, 170], 0.18, 0.12, 0.14),
                                                            light(0.715, 0.47, 0.06, [255, 190, 110], 0.8, 0.25, 0.14)]},
          'sprite_filter': 'brightness(0.92)'}),
    view('valley', 'The Far Side', valley_objs, (*VALLEY_LANDING, 'up'),
         area('valley', depth_scale={'far_y': 340, 'far': 0.2, 'near_y': 710, 'near': 0.6}),
         {'walk_area_variants': [{'when': [NF('sheep_moved')],
                                  'walk_area': area('valley_sheep', depth_scale={'far_y': 340, 'far': 0.2,
                                                                                 'near_y': 710, 'near': 0.6})}],
          'particles': [motes({'x': 0, 'y': 0, 'width': 960, 'height': 300}, 5, color=(255, 255, 255), opacity=0.25)],
          'ambient_lighting': SUN(0.6, 0.1, 0.35)}),
    view('doorstep', "Mr. Little's Door", door_objs, (*DOOR_ARRIVE, 'up'),
         area('doorstep', depth_scale={'far_y': 522, 'far': 0.6, 'near_y': 703, 'near': 2.7}, zones=zones(600)),
         {'particles': [motes({'x': 0, 'y': 0, 'width': 960, 'height': 500}, 5)],
          'ambient_lighting': SUN(0.95, 0.05, 0.3)}),
]
for v, bed in (('lane', 'lane'), ('village', 'hedge'), ('valley', 'valley'), ('doorstep', 'door')):
    if have(f'audio/ambient_{bed}.mp3'):
        next(x for x in views if x['id'] == v)['ambient_audio'] = f'audio/ambient_{bed}.mp3'

objects = [dot] + lane_objs + village_objs + valley_objs + door_objs
# the catch-alls name things mid-sentence ("Not for {object}."): a common noun reads with its article
for o in objects:
    if not o['name'].startswith(('The ', 'Mrs. ', 'Mr. ', 'Dot')) and 'name_in_line' not in o:
        o['name_in_line'] = 'the ' + o['name'][0].lower() + o['name'][1:]

# ── the climax: Mr. Little comes down the lane, growing as he comes, and plucks the kite out of the elm ─────────────
WALK_SECONDS = 9.0
WIN_NARRATOR = "And the postwoman? She was exactly as big as the job."
climax = SEQ(
    BEAT([SF('climax'), SET_CHAR(facing='right'), MOVE_OBJ('little_walk', [LITTLE_FAR], seconds=0.05), SHOW('little_walk'),
          MOVE_OBJ('little_walk', [LITTLE_FAR, (500, 460), (540, 560), (590, 650), LITTLE_FRONT], seconds=WALK_SECONDS,
                   hide_at_end=True, fade_out=0.0),
          SAY("There he is, by the brook. And here he comes. He gets bigger with every step.", lock_input=True)]),
    BEAT([SHOW('little_reach'), *SFX('giant_step')], wait=WALK_SECONDS - 1.0, after_voice=False),   # on the walk's clock
    BEAT([HIDE('kite'), HIDE('little_reach'), SHOW('little_kite'), *SFX('kite_snag'),
          LITTLE("There. Is this the one?", lock_input=True)], wait=1.2, after_voice=False),   # the walk's clock
    BEAT([SAY("That's the one. The children will be over the moon.", lock_input=True)], wait=0.5),
    BEAT([LITTLE("Then I'll take it to the fair myself. Mind your toes, Postwoman.", lock_input=True)],
         wait=0.4),
    BEAT([SCORE('kite', 1), SET_CHAR(sprite_set='idle'),
          TRAVERSE(LANE_OUT, seconds=2.6, hide_at_end=True, then=[
              WIN("Delivered", "My first letter, delivered. At the fair the children flew their kite from Mr. Little's "
                  "hat, and he won the marrow contest by a mile. From the back of the field he looked about the same "
                  "size as everyone else. In Further, that's as big as anybody needs to be.", celebrate=True,
                  # the narrator closes the book, as he opened it (owner, Dec 19 2026), a caption until recorded
                  epilogue=[{'text': WIN_NARRATOR, 'narrator': True,
                             **({'voice': 'audio/voice/win_narr.mp3'} if have('audio/voice/win_narr.mp3') else {})}],
                  **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}),
                  **({'image': 'covers/win.webp'} if have('covers/win.webp') else {}))])], wait=0.8),
    in_view=False)
events = [{'id': 'little_comes', 'trigger': ALL(INV('lane'), F('letter_posted')),
           'one_shot': True, 'effects': [climax]},
          {'id': 'first_doorstep', 'trigger': INV('doorstep'), 'one_shot': True,
           'effects': on_top([SAY("Somebody's chalked a cross on the flagstones here, with an arrow pointing up at the "
                                  "door.")])},
          {'id': 'first_village', 'trigger': INV('village'), 'one_shot': True,
           'effects': [SCORE('village', 1), SAY("Oh! I'm enormous. Watch your feet, Dot.")]}]

# ── the opening: the intro cinematic, then Dot at the front of the lane ────────────────────────────────────────────
opening = SEQ(BEAT(SAY("First day on the post, and one letter, for Mr. Little. His house is that crumb on the "
                       "farthest hill.", lock_input=True), wait=0.6),
              BEAT(SAY("And the footbridge over the brook is broken. Of course it is.", lock_input=True),
                   wait=0.3))


def INTRO_SOUND(name, delay, volume=None):
    rel = f'audio/{name}.mp3'
    return [{'file': rel, 'delay': delay, **({'volume': volume} if volume else {})}] if have(rel) else []


# Dot comes up the lane toward us: one sprite gliding from the far end to her first spot, growing as the floor says
# (`size` to `move.size`), its `sizes` the walk's fine ladder, so every frame is one of her drawn sizes, never a
# resampled one
D = LANE_DEPTH


def lane_size(y):
    return D['far'] + (y - D['far_y']) / (D['near_y'] - D['far_y']) * (D['near'] - D['far'])


INTRO_FROM_Y = round(D['far_y'] + (0.3536 - D['far']) / (D['near'] - D['far']) * (D['near_y'] - D['far_y']))
T = 5.44                                   # seconds up the lane (the walk the old size-by-size stops took)


def intro_sheet(name, **kw):
    """An intro sprite from a sized set: the size-1 sheet at `scale` 2 with its `sizes` (the intro picks by `size`)."""
    base = character['sprite_sets'][name]
    return {'file': base['file'], 'frame_width': base['frame_width'], 'frame_height': base['frame_height'],
            'scale': 2.0, 'sizes': base['sizes'], **kw}


stops = [intro_sheet('walk', columns=4, rows=3, row=1, frame_rate=7, at=[LANE_START[0], INTRO_FROM_Y],
                     size=round(lane_size(INTRO_FROM_Y), 4),
                     move={'to': [LANE_START[0], LANE_START[1]], 'size': round(lane_size(LANE_START[1]), 4),
                           'seconds': T},
                     cue='line:1', delay=0, until=T, fade=0.05)]
IDLE_END = intro_sheet('idle', columns=2, rows=3, frames=[0, 0, 0, 1], frame_rate=1.2,
                       size=round(lane_size(LANE_START[1]), 4), at=[LANE_START[0], LANE_START[1]],
                       cue='line:1', delay=T, fade=0.05)

# ── the intro cinematic (setting.intro_scenes, about 26 s): two scenes that blend like a film, read by the narrator ──
# The platform standard (owner, Dec 19 2026): 20-30 s, two or three scenes joined by dissolves, 3-6 lines of back story
# read by the one narrator every adventure shares (docs/voice/narrator_batch.json), ending on the first room.
#   1. Further from the hill (backgrounds/valley.webp, the far side's own painting): the village small down the river,
#      the Very Far House near on its hill. The camera drifts toward the cottage as the narrator names Mr. Little, and on
#      the third line the children's kite blows across the sky and off the right edge, dandelion fluff on the wind. The
#      lane under the cottage dissolves into
#   2. the lane (the first room): the kite comes in over the hedge from the left and snags in the elm (a shake, leaves),
#      then Dot walks up the lane toward us, growing as she comes (one sprite drawn by its `sizes`, `size` to
#      `move.size`), as the narrator gives the rule; it cuts onto the same lane as play begins.
# Every narrator line is a caption wired to its clip (audio/voice/intro_narr_0N.mp3 once recorded), no voices yet.
def NARR(clip, text, **kw):
    """An intro line the platform narrator reads: audio/voice/<clip>.mp3 once recorded, else a caption."""
    rel = f'audio/voice/{clip}.mp3'
    return {'text': text, **({'voice': rel} if have(rel) else {}), **kw}


INTRO_LINES = [   # (clip, text): the narrator batch and the intro read the same words
    ('intro_narr_01', "The valley of Further, where everybody is exactly as big as they look."),
    ('intro_narr_02', "On the farthest hill lives Mr. Little: a giant, and a very shy one."),
    ('intro_narr_03', "The children wrote to ask him to the fair. Then the wind took their kite."),
    ('intro_narr_04', "Walk away in Further and you shrink. Come back, and you grow."),
    ('intro_narr_05', "Delivering the letter falls to the new postwoman, on her first day."),
]
NL = [NARR(c, t) for c, t in INTRO_LINES]
KITE = {k: v for k, v in S('kite').items() if k in ('file', 'frame_width', 'frame_height', 'scale', 'columns', 'rows',
                                                   'frame_rate')}

INTRO_SCENES = [{
    'background': 'backgrounds/valley.webp',
    **({'music': 'audio/music_lane.mp3', 'music_volume': 0.35} if have('audio/music_lane.mp3') else {}),
    **({'loop': 'audio/ambient_valley.mp3'} if have('audio/ambient_valley.mp3') else {}),
    # toward the Very Far House on its hill as Mr. Little is named
    'camera': {'from': {'zoom': 1.0}, 'to': {'zoom': 1.1, 'x': 30, 'y': -14}, 'seconds': 15},
    'sprites': [
        # the children's kite, torn loose: across the sky on the wind and away off the right edge, toward the lane
        {**KITE, 'at': [-60, 250], 'move': {'to': [1030, 120], 'seconds': 4.2}, 'rotate': 12,
         'bob': {'amount': 14, 'period': 1.3}, 'cue': 'line:3', 'delay': 0.6},
    ],
    'effects': [
        # dandelion fluff on the breeze, then a gust with the kite
        {'type': 'particles', 'motion': 'drift', 'area': [0, 120, 960, 300], 'count': 10, 'color': [250, 250, 240],
         'size': 3, 'alpha': 0.7, 'speed': 18},
        {'type': 'particles', 'motion': 'drift', 'area': [0, 100, 960, 260], 'count': 14, 'color': [250, 250, 240],
         'size': 3, 'alpha': 0.8, 'speed': 60, 'cue': 'line:3', 'delay': 0.4, 'fade_in': 0.6},
    ],
    'sounds': [*({'file': f, 'cue': 'line:3', 'delay': 0.5, 'volume': 0.5} for f in ['audio/whoosh.mp3']
                 if have(f))],
    'lines': [{**NL[0], 'pause': 2.2}, {**NL[1], 'pause': 0.4}, {**NL[2], 'pause': 0.4}],
    'hold': 12, 'tail': 0.3,
    # the cottage's path down the hill becomes the lane running away from us
    'transition': 'dissolve', 'transition_seconds': 1.4,
}, {
    'background': 'backgrounds/lane.webp',
    'sprites': [
        # the kite, blown in over the hedge and snagged in the elm
        {**KITE, 'at': [-40, 120], 'move': {'to': [KITE_AT[0], KITE_AT[1] + 30], 'seconds': 2.2}, 'rotate': -15},
        *stops,
        IDLE_END,
    ],
    'effects': [{'type': 'shake', 'amount': 3, 'delay': 2.2, 'until': 2.5},
                {'type': 'particles', 'motion': 'fall', 'area': [600, 120, 160, 120], 'count': 10,
                 'color': [120, 170, 70], 'size': 2, 'delay': 2.2}],
    'sounds': [*INTRO_SOUND('kite_snag', 1.2, 0.5)],     # the intro's mixer plays one-shots at 0.9: half, for -23
    # the rule as she walks up the lane, growing (her walk starts on the first line)
    'lines': [{**NL[3], 'pause': 2.0}, {**NL[4], 'pause': 0.5}],
    'hold': 10,
    'tail': 0.8,
    'transition': 'cut',
}]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win') if have(f'audio/{k}.mp3')}

adventure = {
    'schema_version': '1.0',
    'metadata': {
        'id': 'as-big-as-it-looks',
        'status': 'under_construction',
        'status_note': "Still being built: Dot's walk and some of the art are rough.",
        'title': 'As Big as It Looks',
        'description': ("In the valley of Further you are exactly as big as you look: walk away and you shrink, come "
                        "close and you grow. Dot, the new postwoman, has one letter on her first morning, for the shy "
                        "giant at the Very Far House, and the footbridge is out. Four screens where every puzzle is a "
                        "matter of size, and so is every way to come to grief: rivers, bluffs, bees and sheep are all "
                        "exactly as big as they look."),
        'tagline': "A postwoman, a shy giant, and a valley where everything is exactly as big as it looks.",
        'difficulty': 'medium',
        'estimated_minutes': 15,
        'difficulty_rating': 5,
        'play_time': '10-20 min',   # a first play; the direct route replayed is 5.5 min (Dec 20 2026)
        'tags': ['theme: perspective', 'theme: wry fairy tale', 'style: pixel art', 'feature: size play',
                 'feature: forced perspective', 'feature: intro cinematic', 'comic deaths', 'classic adventure'],
        'version': '1.0',
        'audience': 'all',
        # tools/check-edge-copies.py: the valley's left third is open sky, which the lane's and the doorstep's
        # skies match pixel for pixel (flat blue, no copied art)
        'lint': {'hud_words': True, 'edge_copies': {'lane|valley': 'the same flat blue sky, no copied art',
                                 'doorstep|valley': 'the same flat blue sky, no copied art'},
                 'stand_spot': {'chalk': 'she stands on the chalk cross on purpose: it is the spot the puzzle is about '
                                         '(drawn on the floor layer, under her feet)'},
                 'locale': 'en-GB', 'no_portrait': ['Mrs. Quill', 'Mr. Little', 'hero'],
                 # the opening (about 35 s, five recorded narrator lines) was recorded before the 20-30 s row became a
                 # --strict check (Dec 20 2026): printed as a FAIL until it is cut, not a warning
                 'opening_legacy': 'recorded at about 35 s before the opening row was strict (Dec 20 2026); cut it with its next round',
                 # Mrs. Quill and her Home Guard are read at two sheet pixels a game pixel (scale 1.0): at one she
                 # was unreadable (the owner, Dec 17 2026). check-pixel-art judges these sheets at their own pixel.
                 'fine_sprites': {f'sprites/{n}.png': 2 for n in ('quill', 'quill_cough', 'home_guard')},
                 'voice_pending': {'hero': "no voices yet: the owner's call (Dec 16 2026), subtitles only",
                                   'Mrs. Quill': 'subtitles until recorded', 'Mr. Little': 'subtitles until recorded',
                                   'catch-alls': 'subtitles'},
                 'hero_talk': "Dot has no talking sheet: no voices yet, so no line moves her mouth",
                 # no voices yet (the owner's call: nothing spent on ElevenLabs): the voiced win and the opening spoken
                 # beat by beat wait for the takes; the dashboard shows the cost to voice it
                 'accept': {'showcase': {'count': 1, 'why': 'win line unvoiced until the voice batch (no voices yet)'},
                            'showcase-checklist': {'count': 1, 'why': 'opening and win voices wait for the voice batch'}}},
        'generated_by': 'scripts/build_adventure.py',
        'made_by': 'an AI agent, plus some human love',
        'made_note': ("An AI agent laid the foundation: the story, the puzzles, the engine's new size feature it "
                      "needed, the prompts for every picture (made through the Gemini API), and the music and sounds "
                      "in code. Then a person played it and sent it back, round after round: a letterbox you couldn't "
                      "click, sizes that jumped instead of flowing, danger that needed a warning first. The agent fixed "
                      "each one, until Dot grew and shrank as smoothly as the idea deserved."),
        'made_prompt': ("Play with perspective: a zoomed-out world with a tiny little character, and then one room "
                        "has them really big. Some play on the extremes of that."),
        'rooms': 4,
        'credits': ("An AI agent laid the foundation: the story, the puzzles, the code and the prompts for every "
                    "picture. People then spent many rounds playing it, judging the art and the staging, and sending "
                    "back what felt off (a letterbox you couldn't click, sizes that jumped instead of flowing, danger "
                    "that needed a warning first, Dot's walk). Pictures by Google Gemini through the agent; music "
                    "and sound made by code (tools/chiptune.py, tools/sfx.py). "
                    "The opening, the death cards and the win's last word are read by David, the platform narrator "
                    "(ElevenLabs); everyone else speaks in subtitles."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
    },
    'setting': {
        'initial_view': 'lane',
        'ambient_text': 'A long country lane in a green valley, on a bright spring morning.',
        'pixel_art': {'width': 480, 'height': 270},
        'subtitle_style': 'box',
        'subtitle_avoid': True,
        'exit_hints': True,
        'fallbacks': {
            'look': ["Further, being exactly the size it looks.", "Nothing that needs a stamp."],
            'hand': ["I'll leave that be. A postwoman touches only what she's handed.",
                     "Not that. Not on my first day."],
            'talk': ["No answer. Not everything in Further talks. Most of it, but not everything."],
            'move': ["That isn't going anywhere."],
            'use_item': ["The {item} doesn't go there.", "That's no place for the {item}."],
            'combine': ["Those two don't go together, at any size."],
            'empty': {'look': ["Grass and daisies, the size they look."], 'hand': ["Nothing there to pick up."]},
            'self': {'look': ["Dot Penny, postwoman, the size of wherever I'm standing."]},
        },
        'max_score': 10,
        'verb_nudge': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0, 'fade_seconds': 0.6},
        'intro_scenes': INTRO_SCENES,
        'intro_title': False,
        'item_tip': "Whatever I carry goes in my satchel: click an item, then the thing to use it on.",  # no side: the tray moves
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'music': 'audio/music_lane.mp3', 'music_volume': 0.28} if have('audio/music_lane.mp3') else {}),
        'music_variants': [*([{'when': [F('climax')], 'music': 'audio/music_finale.mp3'}] if have('audio/music_finale.mp3') else []),
                           *([{'when': [INV('village')], 'music': 'audio/music_hedge.mp3'}] if have('audio/music_hedge.mp3') else [])],
    },
    'views': views,
    'items': items,
    'combinations': COMBOS,
    'objects': objects,
    'character': character,
    'events': events,
    'phases': [{'id': 'start', 'name': 'First day on the post', 'on_enter': [ADD('letter'), ADD('pencil'), opening]}],
}

if __name__ == '__main__':
    check_score(adventure)
    seen = {}
    for v in views:
        for oid in v['objects']:
            if oid != 'dot':
                assert oid not in seen, f'{oid} in {seen[oid]} and {v["id"]}'
                seen[oid] = v['id']
    missing = {o['id'] for o in adventure['objects']} - set(seen) - {'dot'}
    assert not missing, f'objects in no view: {missing}'
    # recorded takes attach by exact text (audio/voice/voices.json, advkit.voice.install): the narrator's death cards
    from advkit import voice as voicekit
    vmap = os.path.join(SCN, 'audio', 'voice', 'voices.json')
    if os.path.exists(vmap):
        voicekit.attach(adventure, json.load(open(vmap, encoding='utf-8')), keys=(('text', 'voice'), ('reason', 'voice')))
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(views)} views, {len(objects)} objects, {len(items)} items")
