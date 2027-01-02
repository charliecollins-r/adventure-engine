#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: adventure.json is made by this script from scripts/parts/ (one file per room). Edit those, never
the JSON, then rebuild: python3 scripts/make.py adventure check

    parts/shared.py   the game grid, Jory's sprite sets and poses, speakers, staged moments, sounds
    parts/<room>.py   green, tower, loft, church, cross, bridge, garden, parlour: objects, puzzles, words, hints
    parts/opening.py  the opening, the waking, seven o'clock on the green, the win card
"""

import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image
from parts.shared import *
from advkit import footsteps as libsteps
from parts import green, tower, loft, church, cross, bridge, garden, parlour, opening

ARGS = argparse.ArgumentParser(description='adventure.json, from scripts/parts/')
ARGS.add_argument('out', nargs='?', default=os.path.join(SCN, 'adventure.json'), help='where to write it (default: adventure.json)')
ARGS.add_argument(
    '--no-passwords',
    action='store_true',
    help='leave the codes out: their states are replayed from playthrough/route.json, so a build whose route is being changed goes without',
)
ARGS = ARGS.parse_args()
OUT = ARGS.out

# Each room's floor from the shared footstep library (tools/sounds/footsteps, advkit.footsteps): recorded steps, copied
# into audio/steps/ so the package carries its own.
STEPSETS = {
    'green': 'grass',
    'tower': 'wood_boards',
    'loft': 'creaky_boards',
    'church': 'gravel',
    'cross': 'dirt',
    'bridge': 'gravel',
    'garden': 'dirt',
    'parlour': 'wood_boards',
}


def steps(surface):
    return libsteps.use_surface(SCN, surface, volume=0.35)


def floor(view):
    a = floors.walk_area_from_mask(os.path.join(SCN, f'backgrounds/floor_masks/{view}.png'), inset=(10, 10))
    a['footsteps'] = steps(STEPSETS[view])
    return a


character = {
    'name': 'Jory',
    'sprite_sets': SETS,
    **{k: SETS['idle'][k] for k in ('frame_width', 'frame_height', 'scale')},
    'shadow': {'width': 52, 'height': 10, 'color': 'rgba(30,24,60,0.75)', 'opacity': 0.7, 'offset_y': -3},
    'walk_speed': PACE['walk_speed'],
    'walk_in': 56,
    'lip_sync': 'always',
    'talk_facing': 'camera',
}
character['footsteps'] = steps('grass')


# ── items ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def it(id_, name, desc, look, *fb, line=None):
    x = pocket(id_, name, desc, 'key', SAY(look), fallback=list(fb))
    if line:
        x['name_in_line'] = line
    return x


items = [
    it(
        'pliers',
        "Tinker's Pliers",
        "For pulling out whatever oughtn't to be in.",
        "My pliers. Forty years of my gran's grip worn into the handles. They'll pull a nail, a cork or a tooth, and they've done all three.",
        "There isn't a nail in it anywhere.",
        "Nothing on that is loose enough to pull, or bad enough.",
        "I'd only pinch it, and it's done nothing to me.",
    ),
    it(
        'snips',
        "Tinker's Snips",
        "Red handles, sharp as gossip.",
        "My snips. Tin, wire, ribbon, stalks: if it's thin and it's in the way, it isn't for long.",
        "Not everything's the better for being in two pieces.",
        "Not that. I'd never hear the end of it.",
        "The snips would love to. That's not a reason.",
    ),
    it(
        'skillet',
        'Sooty Skillet',
        "Gran could see her face in this once.",
        "My skillet. It's a pillow by night and supper by day. Gran could see her face in this once. Mostly soot, now. It wants a good scouring with something gritty.",
        "All that does is spoil the view.",
        "All it'd get from that is sooty.",
        "It's a fine pan, but it's mostly an answer to eggs.",
    ),
    it(
        'skillet_bright',
        'Bright Skillet',
        "You could shave in it. I may.",
        "My skillet, scoured till it shines. There's a face in it. It needs a wash, but it's a good clear likeness.",
        "I get a very good picture of it, upside down.",
        "Very handsome, the pair of us. It doesn't change anything.",
        "I'll save the shine for somebody who hasn't seen herself lately.",
    ),
    it(
        'ball',
        'Red Ball',
        "Borrowed. I said I'd give it back.",
        "One juggler's ball, red leather, nicely round. Things like this want to be thrown. You can feel it.",
        "Not that. It'd only want fetching back.",
        "It'd roll away, and I promised I'd give it back.",
        "A ball's no help with that.",
    ),
    it(
        'jar',
        'Empty Jam Jar',
        "Glass, with a good tight cork for a lid.",
        "An empty jam jar, clean as a whistle, with a cork that fits. You could keep anything in here, if it was small and you were quick.",
        "That's never going in a jar.",
        "It'd look bigger through the jar, and be no more use.",
        "I'd rather keep the jar empty for something that needs it.",
    ),
    it(
        'jar_seeds',
        'Jar of Seeds',
        "Ten thousand seeds, corked.",
        "A jar packed with dandelion seed, all gold and fluff. A dandelion clock, children say, tells the time. This one could tell it for a week.",
        "I'm not wasting my o'clock on that.",
        "If I pull the cork here, I'll be picking fluff out of my ears till Christmas.",
        "I'll keep the lid on. It took me long enough to get them in.",
        line='jar of dandelion seed',
    ),
    it(
        'jar_tick',
        'The Tick in a Jar',
        "He's grinning at me.",
        "The Tick. He's going round and round the glass, bright as a new pin, and he hasn't stopped grinning since the lid went on. Hold tight, small friend.",
        "That's not his sister, and he knows it.",
        "I'm not letting go of him for that.",
        "He wants to go home, and I don't blame him.",
        line='the Tick',
    ),
    it(
        'wax',
        'Lump of Beeswax',
        "Good for a leak, a squeak or a draught.",
        "Beeswax, with my own thumbprint in it. It'd stop up anything about the size of a thumb: a keyhole, a kettle, an ear.",
        "That doesn't leak, so it doesn't want wax.",
        "That's good wax. I'd sooner not waste it.",
        "There's nothing there that needs to be any quieter.",
    ),
    it(
        'cloves',
        'Twist of Cloves',
        "The cider-wife swears by them.",
        "A twist of cloves. One of these on a bad tooth, and you can't feel your face, let alone the tooth.",
        "There's no tooth on that to ache.",
        "It'd smell of Christmas, and that's all it'd do.",
        "These are for somebody with a jaw.",
    ),
    it(
        'sand',
        'River Sand',
        "Gritty. Good for scouring.",
        "River sand, sharp and sparkling. Good for scouring. It'd have the moss off a church or the soot off a chimney.",
        "I'd only make it sandy.",
        "I'll save the sand for something that wants scouring.",
        "I'd be picking sand out of that till I'm forty.",
    ),
    it(
        'gold_tooth',
        'Gold Tooth',
        "Troll gold. Still warm.",
        "One gold tooth, as long as my thumb, and still a bit warm. That's a week's mending. Or a very good bribe.",
        "Nobody here to be bribed with it. Not with any taste.",
        "It's not everybody who can turn down gold. That just did.",
        "I'll not go flashing that about. I know someone who'd be very cross to have missed it.",
    ),
    it(
        'winding_key',
        'Winding Key',
        "The Great Clock's own.",
        "The winding key of the Great Clock: solid brass, with a clover on the end, and a lot of little beak marks.",
        "That doesn't wind.",
        "There's only the one keyhole for this, and it's as big as my thumb.",
        "It wants a keyhole, this. I'd know one if I saw one.",
    ),
    it(
        'catmint',
        'Sprig of Catmint',
        "There is a cat who isn't allowed this.",
        "Grey-green, little mauve flowers, and it smells like a hot shed. He'll love it.",
        "It's wasted on anything without whiskers.",
        "If that rolled over and purred, I'd want to sit down.",
        "I'll keep it for the cat.",
    ),
    it(
        'mandrake',
        'Sulky Mandrake',
        "He isn't speaking to me.",
        "One mandrake, arms folded. I've said I'm sorry. He's turned round in my pocket so he doesn't have to look at me.",
        "He shuts his eyes and refuses to be used on anything.",
        "He'd scream, if he thought I'd hear it.",
        "\"Hmph,\" says the mandrake. I felt that, more than heard it.",
    ),
]
combos = [
    combo(
        'skillet',
        'sand',
        'skillet_bright',
        None,
        consumes=False,
        then=SCOUR(
            "Sand and elbow, for as long as it takes when nothing takes any time, and there I am at the bottom of it, looking back at me.",
            given=True,
            position='bottom',
        ),
    ),
    combo('jar_seeds', 'sand', None, "Seed and sand. She'd sweep half and count half, and I'd have spoiled both.", consumes=False),
    combo('jar_tick', 'wax', None, "Wax keeps him out of my ears. Nothing keeps him out of hers.", consumes=False),
    combo('jar', 'sand', None, "A jar of sand's no better than a bag of sand, and then I've no jar.", consumes=False),
    combo('snips', 'pliers', None, "They only click at each other.", consumes=False),
    combo('skillet', 'jar', None, "That's half a kitchen, and nothing to cook in it.", consumes=False),
    combo('wax', 'jar', None, "The cork fits already.", consumes=False),
    combo('catmint', 'mandrake', None, "He sniffs it, and sulks at it.", consumes=False),
    combo('skillet', 'wax', None, "Wax on soot is just shiny soot. It wants something gritty, to take it off.", consumes=False),
    combo('skillet_bright', 'sand', None, "Any more, and I'd be through to the other side.", consumes=False),
    combo('gold_tooth', 'pliers', None, "It's out already.", consumes=False),
]
for c in combos:  # a joke, not a recipe: its result is a thing he already holds
    if c['result'] is None:
        c['result'] = c['items'][0]


# ── the rooms ────────────────────────────────────────────────────────────────────────────────────────────────────────
def L(*lights):
    return {'flicker': False, 'lights': list(lights)}


GOLD = [255, 214, 140]
puffs = lambda x, y, col, **k: {
    'kind': 'drift',
    'region': {'x': x, 'y': y, 'width': 16, 'height': 60},
    'shape': 'puff',
    'count': 10,
    'angle': -82,
    'spread': 10,
    'speed': 14,
    'size': [8, 13],
    'grow': 2.2,
    'color': col,
    'opacity': 0.5,
    'period': [5, 8],
    **k,
}


# a click on nothing, indoors: the evening is outside
NOTHING = {
    'garden': {  # nothing here says he's alone: he may have a needle pointed at him
        'look': ["Fog, fence and nettles.", "Only fog. I keep one eye on that door."],
        'hand': ["Nettles. I put the hand away again.", "I keep my hands in. Things bite, in this garden."],
        'talk': ["I'd keep my voice down. That door's thinner than it looks.", "The nettles don't answer. I'd worry if they did."],
        'use_item': ["Not on the fog. It'd only take it off me.", "There's nothing there but nettles, and they're sharp enough."],
    },
    'tower': {
        'look': [
            "Good plain stone. It's been here longer than the clock.",
            "Dust, and the light it's hanging in.",
            "Only wall. It's very good at it.",
        ],
        'hand': ["Cold stone. It doesn't mind me.", "I pat the wall. It's a well-kept wall."],
        'talk': ["My voice goes up the tower, and doesn't come back down.", "I say good evening to the wall, in case it's particular."],
        'use_item': ["The wall's in no need of mending.", "I'd want something to use it on, and that's a wall."],
    },
    'loft': {
        'look': ["Boards and cobwebs. The cobwebs are better made.", "Nothing there but two hundred years of pigeon."],
        'hand': ["I get a cobweb. I give it back.", "A splinter, if I'm not careful."],
        'talk': [
            "I keep it low. There's a big bell up here, and I'd not like to start it.",
            "One pigeon listens. It's not much of a crowd.",
        ],
        'use_item': ["There's only rafters there.", "Nothing up here wants that. She'd take it, mind, if it shone."],
    },
    'parlour': {
        'look': ["Purple wallpaper. She must have chosen it.", "Only wall. I keep an eye on it anyway."],
        'hand': ["I'd sooner touch as little as I can in here.", "I put my hands back in my pockets, where they're safe."],
        'talk': ["I'd whisper, but there's nobody I'd like to hear me.", "Not in here. Walls have ears, and I'd believe it of these."],
        'use_item': ["There's nothing there to use it on, and I'm glad.", "Not on the wallpaper. She'd know."],
    },
}


# whoever stands out on the open ground: he goes round their feet, before or behind, never through them
STANDING = {'green': [(168, 565, 26), (474, 648, 26), (632, 629, 20)]}


def stood_on(id_):
    a = floor(id_)
    feet = [[[x - w, y - 12], [x + w, y - 12], [x + w, y + 12], [x - w, y + 12]] for x, y, w in STANDING.get(id_, [])]
    return {**a, 'blocked': [*a.get('blocked', []), *feet]} if feet else a


def view(id_, name, mod, at, **kw):
    objs = getattr(mod, id_)
    return {
        'id': id_,
        'name': name,
        'background_key': id_,
        'background_file': f'backgrounds/{id_}.webp',
        'objects': [o['id'] for o in objs],
        'character': {'x': G(*at[:2])[0], 'y': G(*at[:2])[1], 'facing': at[2], 'sprite_set': 'idle'},
        'walk_area': stood_on(id_),
        'hints': getattr(mod, f'{id_}_hints'),
        **({'fallbacks': {'empty': NOTHING[id_]}} if id_ in NOTHING else {}),
        **kw,
    }


WARM, SHADE, WOOD_F, INSIDE = (
    'none',
    'brightness(0.82) saturate(0.86) hue-rotate(-8deg)',
    'brightness(0.94)',
    'brightness(0.86) sepia(0.12) saturate(1.08)',
)
from parts.garden import LOGS

past_grisle = floor('cross')
past_grisle['blocked'] = [*past_grisle.get('blocked', []), [[534, 500], [668, 500], [668, 580], [534, 580]]]

garden_floor = floor('garden')
busy = json.loads(json.dumps(garden_floor))
busy['blocked'] = busy.get('blocked', []) + [[list(G(*p)[:2]) for p in ((140, 216), (252, 216), (252, 246), (140, 246))]]
cornered = {
    'floor': [list(G(*p)[:2]) for p in ((334, 222), (346, 222), (346, 229), (334, 229))],
    **{k: v for k, v in garden_floor.items() if k == 'footsteps'},
}  # her needle is up: he keeps to the step

def voice_catch_alls(adventure):
    """Every catch-all line with a take becomes {text, voice} (setting, views, objects and items' own fallbacks), and a
    combination's line gets its `voice`; a line with {item}/{object} in it stays words only: its take couldn't say the
    filled-in name."""

    def pool(p):
        if isinstance(p, dict):
            return {k: pool(v) for k, v in p.items()}
        if isinstance(p, list):
            return [({'text': x, 'voice': VOICES[x]} if isinstance(x, str) and x in VOICES else x) for x in p]
        return p

    for node in [adventure['setting'], *adventure['views'], *adventure['objects']]:
        if node.get('fallbacks'):
            node['fallbacks'] = pool(node['fallbacks'])
    for it in adventure['items']:
        if it.get('fallback'):
            it['fallback'] = pool(it['fallback'])
    for c in adventure.get('combinations', []):
        if isinstance(c.get('message'), str) and c['message'] in VOICES and not c.get('voice'):
            c['voice'] = VOICES[c['message']]

views = [
    view(
        'green',
        'The Fair Green',
        green,
        (*opening.WAKE_AT, 'right'),
        look_range=900,
        talk_range=240,
        subtitle_position='bottom',  # the top of this picture is the clock
        name_corner='left',
        ambient_lighting=L(light(0.08, 0.5, 0.34, GOLD, 0.25, 0.12, 0.1)),
        particles=[
            {
                'kind': 'twinkle',
                'region': {'x': 600, 'y': 450, 'width': 190, 'height': 170},
                'count': 5,
                'color': [255, 246, 210],
                'size': [2, 3],
                'opacity': 0.8,
            }
        ],
    ),
    view(
        'tower',
        'The Clock Tower',
        tower,
        (62, 218, 'right'),
        sprite_filter=SHADE,
        ambient_lighting=L(light(0.06, 0.55, 0.3, GOLD, 0.2, 0.15, 0.24), light(0.32, 0.2, 0.2, [255, 226, 160], 0.3, 0.12, 0.14)),
    ),
    view(
        'loft',
        'The Bell Loft',
        loft,
        (190, 226, 'right'),
        foreground=[
            {'polygon': [list(G(*p)[:2]) for p in loft.RIM], 'when': [F('climbing')]},
            {'polygon': [list(G(*p)[:2]) for p in loft.BOARDS], 'when': [F('falling')]},
        ],
        sprite_filter=WOOD_F,
        ambient_lighting=L(light(0.5, 0.38, 0.36, [255, 238, 190], 0.2, 0.14, 0.2)),
        particles=[
            {
                'kind': 'drift',
                'region': {'x': 180, 'y': 420, 'width': 420, 'height': 240},
                'count': 12,
                'angle': -60,
                'speed': 6,
                'size': [2, 2],
                'color': [255, 240, 200],
                'opacity': 0.5,
            }
        ],
    ),
    view(
        'church',
        'The Churchyard',
        church,
        (420, 206, 'left'),
        sprite_filter=WOOD_F,
        ambient_lighting=L(light(0.57, 0.44, 0.1, [255, 190, 110], 0.5, 0.25, 0.3)),
        particles=[
            {
                'kind': 'drift',
                'region': {'x': 40, 'y': 380, 'width': 300, 'height': 200},
                'count': 9,
                'angle': 80,
                'speed': 9,
                'size': [2, 3],
                'color': [150, 190, 90],
                'opacity': 0.6,
            }
        ],
    ),
    view(
        'cross',
        'The Crossroads',
        cross,
        (40, 192, 'right'),
        sprite_filter='brightness(0.88)',
        foreground=[{'polygon': [list(G(*p)[:2]) for p in cross.RIM], 'baseline': G(0, 186)[1]}],
        # Grisle sulks at the verge: the way past him goes round in front, not through his waistcoat
        walk_area_variants=[{'when': [F('wolf_fetched')], 'walk_area': past_grisle}],
        ambient_lighting=L(light(0.28, 0.24, 0.26, GOLD, 0.2, 0.16, 0.2)),
        particles=[
            {
                'kind': 'drift',
                'region': {'x': 180, 'y': 40, 'width': 260, 'height': 260},
                'count': 14,
                'angle': 30,
                'speed': 7,
                'size': [2, 2],
                'color': [255, 236, 170],
                'opacity': 0.6,
            }
        ],
    ),
    view(
        'bridge',
        'The Troll Bridge',
        bridge,
        (40, 160, 'right'),
        ambient_lighting=L(light(0.95, 0.42, 0.2, [120, 255, 150], 0.4, 0.25, 0.2)),
        foreground=[{'when': [NF('held_up')], 'polygon': [list(G(*p)[:2]) for p in bridge.WALL], 'baseline': G(0, 162)[1]}],
        particles=[
            {
                'kind': 'twinkle',
                'region': {'x': 340, 'y': 610, 'width': 230, 'height': 90},
                'count': 10,
                'color': [255, 255, 240],
                'size': [2, 3],
            },
            {
                'kind': 'drift',
                'region': {'x': 560, 'y': 400, 'width': 300, 'height': 120},
                'count': 4,
                'angle': 10,
                'speed': 46,
                'sway': 26,
                'size': [3, 4],
                'color': [90, 220, 255],
                'opacity': 0.95,
                'period': [3, 5],
            },
        ],
    ),
    view(
        'garden',
        "The Witch's Garden",
        garden,
        (40, 214, 'right'),
        ambient_lighting=L(light(0.95, 0.53, 0.14, [255, 196, 90], 0.6, 0.25, 0.3)),
        lighting_variants=[  # her needle is the light while she holds it on him
            {
                'when': [F('standoff')],
                'lighting': {
                    **L(light(0.55, 0.7, 0.16, [130, 255, 120], 0.8, 0.3, 0.34), light(0.95, 0.53, 0.14, [255, 196, 90], 0.6, 0.2, 0.2)),
                    'sprite_filter': 'brightness(0.86) saturate(0.9) hue-rotate(6deg)',
                },
            }
        ],
        foreground=[
            {
                'polygon': LOGS,
                'baseline': G(0, 199)[1],
            }
        ],
        walk_area_variants=[{'when': [F('standoff')], 'walk_area': cornered}, {'when': [F('witch_counting')], 'walk_area': busy}],
        particles=[
            puffs(884, 10, [126, 214, 110], layer='back'),
            {
                'kind': 'drift',
                'region': {'x': 80, 'y': 200, 'width': 540, 'height': 150},
                'count': 10,
                'angle': 0,
                'speed': 7,
                'size': [16, 26],
                'shape': 'puff',
                'color': [196, 216, 200],
                'opacity': 0.12,
            },
        ],
    ),
    view(
        'parlour',
        "The Witch's Parlour",
        parlour,
        (56, 220, 'right'),
        talk_range=False,  # he talks to her things from where he is
        sprite_filter=INSIDE,
        ambient_lighting=L(light(0.36, 0.62, 0.3, [255, 150, 60], 1.6, 0.35, 0.34), light(0.61, 0.56, 0.16, [110, 255, 150], 0.7, 0.3, 0.26)),
        particles=[
            {'kind': 'sparks', 'region': {'x': 300, 'y': 500, 'width': 90, 'height': 30}, 'count': 5, 'every': [2, 5]},
        ],
    ),
]


def until(id_, name, flag):
    """The same person under a stranger's name until `flag`: hover names never give away what nobody has said yet."""
    m = next(m for m in (tower,) if any(o['id'] == id_ for o in m.tower))
    i = next(i for i, o in enumerate(m.tower) if o['id'] == id_)
    known = m.tower[i]
    new = json.loads(json.dumps(known).replace(f'"{id_}"', f'"{id_}_new"'))
    new.update(id=f'{id_}_new', name=name, visible_when=[NF(flag)])
    known['visible_when'] = [F(flag)]
    m.tower.insert(i, new)
    next(v for v in views if v['id'] == 'tower')['objects'].insert(i, new['id'])


until('tock', 'Somebody Small', 'met_tock')
objects = [
    o
    for m, n in (
        (green, 'green'),
        (tower, 'tower'),
        (loft, 'loft'),
        (church, 'church'),
        (cross, 'cross'),
        (bridge, 'bridge'),
        (garden, 'garden'),
        (parlour, 'parlour'),
    )
    for o in getattr(m, n)
]


# ── Jory himself: he answers like anybody else, with what he says to himself ────────────────────────────────────────
def himself(id_, uses):
    pools = {k: v for k, v in FALL['self'].items()}
    for v in ('hand', 'talk'):  # said to us: the player turns him to the thing clicked, and this one is in a corner of the room
        lines = pools.pop(v)
        clips = [VOICES.get(t) for t in lines]
        said = {'type': 'random_message', 'messages': lines, **({'voices': clips} if any(clips) else {})}
        uses = [*uses, I(v, [SET_CHAR(facing='down'), said])]
    return obj(
        id_,
        'Jory',
        'Me.',
        0,
        0,
        1,
        1,
        uses,
        color='transparent',
        label='',
        walk_to=False,
        look_range=False,
        talk_range=False,
        fallbacks=pools,
    )


# ── the voice that answers when nothing else does ────────────────────────────────────────────────────────────────────
FALL = {
    'look': ["Nothing I'd want to mend.", "I can't see that it wants anything from me.", "Seen one, mended one."],
    'hand': [
        "I give it a pat, and that's as far as we get.",
        "I've enough to carry.",
        "Nothing comes of it but clean fingers. Well, cleaner.",
    ],
    'talk': ["No answer. There's a lot of that about.", "I leave it to think that over.", "It lets me finish, anyway."],
    'move': ["I'm near enough.", "No way through there.", "There's nowhere to go, that way."],
    'use_item': [
        "That'd only be fiddling.",
        "Those two have nothing to say to each other.",
        "Gran used to say: if it doesn't fit, it isn't yours.",
    ],
    'combine': [
        "I'm a tinker, not a wizard.",
        "I can't see those two getting on, either way up.",
        "I can't see those ever being one thing.",
    ],
    'empty': {
        'look': ["There's only the evening over there.", "Nothing there but sunset.", "I thought I saw something move, but it was me."],
        'hand': ["I get a handful of evening and put it back.", "Nothing to take hold of.", "That's sky, or near enough. It keeps itself to itself."],
        'talk': ["Hello? I'll ask again when it's seven.", "You'd think there'd be an echo.", "Pots mended! ...It was worth a try."],
        'use_item': ["I'd need something to use it on.", "I look at the one, and I look at the other. No.", "There's only air there."],
    },
    'self': {
        'look': [
            "Jory Kettle, tinker. Hat, apron, all my own teeth.",
            "That's me. I'm the one that's moving.",
            "A bit crumpled down one side. That'll be the skillet.",
        ],
        'hand': [
            "All my own pockets, and one biscuit. I'm saving it.",
            "I'm ticklish, so I'll thank me not to.",
            "My hat's crooked. It was made that way, and so was I.",
        ],
        'talk': [
            "Don't mind me, I'm only talking to you.",
            "I talk to myself. I'm the only one who'll wait for the end.",
            "Are you all right? I'm all right.",
        ],
        'use_item': [
            "I'm in good repair, thank you.",
            "I've seen what that's been used on.",
            "I'm not the thing that needs mending. Not today.",
        ],
    },
}
for v in views:  # who a click on him reaches, where nothing of the room is behind him
    own = {'garden': garden.on_me(), 'parlour': parlour.jory_parlour}.get(
        v['id'],
        [
            I('use_item', SAY("Not yet. I'd miss things."), item='wax'),
            I('use_item', SAY("It's done me one good turn this evening. I'll not ask for two."), item='skillet'),
        ],
    )
    me = himself(f"jory_{v['id']}", [I('look', SAY(FALL['self']['look'][len(v['id']) % 3])), *own])
    objects.append(me)
    v['character']['object_id'] = me['id']
    v['objects'].append(me['id'])
SPEAKERS = {
    n: {'name': n, 'portrait': {'image': f'portraits/{p}.png', 'name': n}}
    for n, p in ((TOCK, 'tock'), (WITCH, 'nettlebone'), (GHOST, 'absalom'), (MAGPIE, 'glint'))
}
for key_, p, flag, before, after in (
    (TROLL, 'mossback', 'toll_paid', 'The troll', 'Mossback'),
    (WOLF, 'grisle', 'met_wolf', 'The wolf', 'Gentleman Grisle'),
    (GOOSE, 'honoria', 'goose_free', 'The prize goose', 'Dame Honoria'),
):
    SPEAKERS[key_] = {
        'name': before,
        'portrait': {'image': f'portraits/{p}.png', 'name': before},
        'variants': [{'when': [F(flag)], 'portrait': {'image': f'portraits/{p}.png', 'name': after}}],
    }
face = lambda f, else_: f'portraits/{f}.png' if have(f'portraits/{f}.png') else f'portraits/{else_}.png'
SPEAKERS[GHOST]['variants'] = [{'when': [NF('stone_read')], 'portrait': {'image': face('absalom_sulk', 'absalom'), 'name': 'The ghost'}}]
# faces that follow the story: numb, then without his tooth; without her rosette; when somebody has her Tick
SPEAKERS[TROLL]['variants'][0]['portrait']['image'] = face('mossback_gap', 'mossback')
SPEAKERS[TROLL]['variants'].append({'when': [F('troll_numb')], 'portrait': {'image': face('mossback_numb', 'mossback'), 'name': 'The troll'}})
SPEAKERS[GOOSE]['variants'][0]['portrait'].update(image=face('honoria_free', 'honoria'), side='right')  # not over the clock she talks about
SPEAKERS[GOOSE]['variants'].append(
    {'when': [F('met_goose'), NF('goose_free')], 'portrait': {'image': 'portraits/honoria.png', 'name': 'Dame Honoria'}}
)
SPEAKERS[WOLF]['variants'].insert(
    0, {'when': [F('wolf_fetched')], 'portrait': {'image': face('grisle_shamed', 'grisle'), 'name': 'Gentleman Grisle'}}
)
SPEAKERS['The cuckoo'] = {
    'name': 'The cuckoo',  # a name of her own: the player keeps a speaker's side, and Mother Nettlebone's is over him
    **({'portrait': {'image': 'portraits/cuckoo.png', 'name': WITCH, 'side': 'left'}} if have('portraits/cuckoo.png') else {}),
}
SPEAKERS['Dame Honoria, waiting'] = {'name': 'Dame Honoria'}  # flapping in plain sight: no portrait, and nothing over the clock
SPEAKERS['Tock, winding'] = {'name': TOCK}  # she is in the picture and has a face: no portrait over the works
SPEAKERS['The witch'] = {'name': WITCH}
SPEAKERS[WITCH]['variants'] = [
    {
        'when': [F('shocked'), F('standoff')],
        'portrait': {'image': face('nettlebone_appalled', 'nettlebone'), 'name': WITCH, 'side': 'right'},
    },
    {'when': [F('shocked')], 'portrait': {'image': face('nettlebone_appalled', 'nettlebone'), 'name': WITCH}},
    {'when': [F('witch_counting')], 'portrait': {'image': face('nettlebone_fury', 'nettlebone'), 'name': WITCH}},
]
SPEAKERS[MAGPIE]['variants'] = [{'when': [NF('met_glint')], 'portrait': {'image': 'portraits/glint.png', 'name': 'The magpie'}}]
SPEAKERS[TOCK]['variants'] = [
    {'when': [F('tick_home')], 'portrait': {'image': face('tock_glad', 'tock'), 'name': TOCK}},
    {'when': [NF('met_tock')], 'portrait': {'image': 'portraits/tock.png', 'name': 'Somebody small'}},
]

SECRETS = [
    {'id': 'quiet_scream', 'title': 'The Quietest Scream', 'when': [F('mandrake_waxed')]},
    {'id': 'every_ball', 'title': 'Every Ball Caught', 'when': [F('ball_returned')]},
    {'id': 'pardon', 'title': 'Beg Your Pardon', 'when': [F(f'sorry_{k}') for k in ('cider', 'wax', 'jam', 'seeds')]},
    {'id': 'good_boy', 'title': 'Good Boy', 'when': [F('good_boy')]},
]
SND = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death', 'secret') if have(f'audio/{k}.mp3')}
mus = lambda n: f'audio/music/{n}.mp3'
setting = {
    'initial_view': 'green',
    'ambient_text': "Brindlemarch, one minute to seven. Still.",
    'pixel_art': PIXEL,
    'subtitle_style': 'box',
    'subtitle_avoid': True,
    'exit_hints': True,
    'hover_names': True,
    'saves': True,
    'verb_nudge': True,
    'item_tab_pulse': True,
    'fallbacks': FALL,
    'speakers': SPEAKERS,
    'max_score': 40,
    'intro_title': False,
    'intro_scenes': opening.INTRO,
    'cutscenes': opening.CUTSCENES,
    'wake': {'hold_seconds': 0.2, 'fade_seconds': 0.8},
    'look_range': 300,
    'talk_range': 180,
    'pose_replay_speed': 1.6,
    'item_tip': False,  # said at his first pickup (FIRST_PICKUP): he starts with tools, and a tip over the clock is a poor start
    'secrets_label': "Tinker's secrets",
    'passwords_banner': False,  # the codes wait in the menu: a card over a scene that is about to start reads as a slip
    'secrets': SECRETS,
    **({'sounds': SND} if SND else {}),
}
# a room's bed is a recorded take or nothing: hiss made in code reads as static under the music (the owner, Dec 28 2026), and a
# kingdom with its clock stopped is quiet
for v in views:
    if v['id'] == 'parlour' and have('audio/beds/parlour.mp3'):
        v['ambient_audio'] = 'audio/beds/parlour.mp3'
if have(mus('village_stopped')):
    setting.update(
        music=mus('village_stopped'),
        music_volume=0.26,
        music_variants=[
            {'when': [F('seven')], 'music': mus('seven_film')},
            {'when': [F('standoff')], 'music': mus('curse')},
            {'when': [HAS('jar_tick'), F('witch_gone')], 'music': mus('homeward')},
            {'when': [INV('church')], 'music': mus('churchyard')},
            {'when': [ANY(INV('cross'), INV('bridge'))], 'music': mus('wood')},
            {'when': [ANY(INV('garden'), INV('parlour'))], 'music': mus('fen')},
        ],
    )
CREDITS = (
    "An AI agent laid the foundation: the story, the puzzles, the code and the picture prompts. Pictures made in Google Gemini. Voices, music and most sound effects by "
    "ElevenLabs (elevenlabs.io): Arthur as Jory, Leanne as Tock, Harriet as Mother Nettlebone, Gravel Midnight as Mossback, Lance Blackwood as Grisle, Alistair as Absalom, "
    "Peanut as Glint, Natalie as Honoria, Lord Alistair as the mayor, and David narrates. The smaller sounds are made in code."
)


def nearest_floor(view_id, x, y, far=30):
    """A stand spot a few units off the traced floor is pulled onto it (the floor is traced a hair inside the mask)."""
    fl = AREA[view_id]['floor']
    if floors.point_in(x, y, fl):
        return x, y
    best = None
    for (ax, ay), (bx, by) in zip(fl, fl[1:] + fl[:1]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        px, py = ax + t * dx, ay + t * dy
        d = math.hypot(px - x, py - y)
        if best is None or d < best[0]:
            best = (d, px, py)
    if best[0] > far:
        print(f'  snapped {view_id}: ({x}, {y}) was {best[0]:.0f} units off the floor')
    cx, cy = sum(p[0] for p in fl) / len(fl), sum(p[1] for p in fl) / len(fl)
    for k in range(1, 12):  # a step in from the edge
        for ang in range(0, 360, 30):
            qx, qy = round(best[1] + k * math.cos(math.radians(ang))), round(best[2] + k * math.sin(math.radians(ang)))
            if floors.point_in(qx, qy, fl):
                return qx, qy
    raise AssertionError((view_id, x, y))


AREA = {v['id']: v['walk_area'] for v in views}
# ── pictures a cut lands on, fetched and decoded while the player is still in the room before it: one of each under
#    the room's own things, too faint to see, so no cut, card or swapped figure ever waits on black ──────────────────────────────────────────
READY = {
    'green': ['backgrounds/win_card.webp'],
    'tower': ['backgrounds/stopped_fair.webp', 'backgrounds/green.webp', 'backgrounds/green_dusk.webp', 'portraits/tock_glad.png'],
    'loft': ['backgrounds/death_ding_dong_down.webp'],
    'cross': ['backgrounds/death_a_shortcut_he_said.webp', 'portraits/grisle_shamed.png'],
    'bridge': [
        'backgrounds/death_hard_water.webp',
        'sprites/troll.png',
        'sprites/troll_talk.png',
        'sprites/troll_reach.png',
        'sprites/troll_take.png',
        'portraits/mossback_numb.png',
        'portraits/mossback_gap.png',
    ],
    'garden': [
        'backgrounds/pan_face.webp',
        'backgrounds/death_garden_variety.webp',
        'backgrounds/death_root_cause.webp',
        'backgrounds/death_cuckoo.webp',
        'portraits/nettlebone_appalled.png',
        'portraits/nettlebone_fury.png',
        'portraits/cuckoo.png',
    ],
    'parlour': ['backgrounds/death_old_before_his_time.webp', 'backgrounds/death_a_moments_refreshment.webp'],
}
for v in views:
    for n, file in enumerate(READY.get(v['id'], [])):
        if file.startswith('sprites/') and have(file.replace('.png', '.json')):
            b, _ = spr(file[8:-4])
        else:
            w, h = Image.open(os.path.join(SCN, file)).size
            b = {
                'file': file,
                'frame_width': w,
                'frame_height': h,
                'columns': 1,
                'rows': 1,
                'scale': 1 / 3 if 'pan_face' in file else 0.5 if w > 960 else SCALE,
            }
        b.update(filter='opacity(0.002)', pass_through=True)
        o = prop(f"ready_{v['id']}_{n}", 'Ready', 480, 720, b, layer='floor')
        o.update(look_range=False, talk_range=False)
        objects.append(o)
        v['objects'].append(o['id'])
HOME = {o: v['id'] for v in views for o in v['objects']}


def snap(node):
    if isinstance(node, dict):
        if node.get('type') == 'set_view' and 'at' in node:
            node['at']['x'], node['at']['y'] = nearest_floor(node['view'], node['at']['x'], node['at']['y'])
        for x in node.values():
            snap(x)
    elif isinstance(node, list):
        for x in node:
            snap(x)


for o in objects:
    if isinstance(o.get('walk_to'), dict):
        o['walk_to']['x'], o['walk_to']['y'] = nearest_floor(HOME[o['id']], o['walk_to']['x'], o['walk_to']['y'])
snap(objects)
# ── what stands on the ground has a shadow on it: how wide, by who (none for the ghost, the birds in flight and what sits on wood) ──
ON_THE_GROUND = {
    64: ['witch_walk', 'witch_peer', 'witch_glare', 'witch_hold', 'witch_horror', 'witch_wind'],
    90: ['witch_cast', 'witch_cast_l', 'witch_count', 'gnomes', 'mayor', 'mayor_awake'],
    56: ['juggler', 'juggler_awake', 'juggler_bow', 'farmer', 'farmer_awake', 'farmwife', 'farmwife_awake'],
    36: ['dandelion_girl', 'dandelion_girl_awake'],
    70: ['grisle_run', 'grisle_trot', 'grisle_shame', 'grisle_sulk', 'grisle_napkin', 'grisle_stroll'],
    20: ['garden_frog', 'bridge_frog', 'cross_rabbit', 'church_hedgehog', 'glint_near'],
}
for w, ids in ON_THE_GROUND.items():
    for o in objects:
        if o['id'] in ids and 'shadow' not in o:
            o['shadow'] = SHADOW(w)
# where he talks or looks from, when stopping as soon as he is in range would leave him in front of somebody: a thing is
# spoken to from where he stands; a person is walked right up to, on their own spot
FROM_HERE = {
    'talk': ('wax_slab', 'jar_stall', 'ring_box', 'low_ball', 'ribbon', 'signpost', 'gate', 'path'),
    'look': ('toadstools', 'boots', 'boot', 'heap'),
}
UP_CLOSE = (
    'ciderwife',
    'chandler',
    'jamseller',
    'mayor',
    'juggler',
    'dandelion_girl',
    'goose',
    'goose_free',
    'goose_nibble',
    'goose_nap',
    'goose_proud',
    'donkey',
    'grisle',
    'grisle_sulk',
)
for v in views:  # an open tray would sit on what the hint names there: the window, the nest, the road
    if v['id'] in ('garden', 'loft', 'cross'):
        v['items_tray'] = 'folded'
    if v['id'] in ('tower', 'church', 'loft'):  # one place for the whole conversation, over their heads
        v['subtitle_position'] = 'top'
for o in objects:
    for verb, ids in FROM_HERE.items():
        if o['id'] in ids:
            o[f'{verb}_range'] = False
    if o['id'] in UP_CLOSE:
        o['talk_range'] = 4
for v in views:
    v['character']['x'], v['character']['y'] = nearest_floor(v['id'], v['character']['x'], v['character']['y'])
adventure = {
    'schema_version': '1.0',
    'metadata': {
        'id': 'the-tinker-and-the-stolen-tick',
        'title': 'The Tinker and the Stolen Tick',
        'description': "A witch has stolen the tick out of the kingdom's Great Clock. The whole kingdom has stopped in the middle of a sunset, and the only one still moving is a travelling tinker who slept through it with his head in a skillet. A fairy-tale quest across a storybook kingdom, past a well-mannered wolf, a troll with toothache and a witch who has had quite enough birthdays.",
        'tagline': "The whole kingdom has stopped mid-sentence. One tinker didn't get the message.",
        'difficulty': 'medium',
        'difficulty_rating': 5,
        'estimated_minutes': 45,
        'play_time': '35-50 min',
        'rooms': 8,
        'version': '0.5',
        'audience': 'all',
        'generated_by': 'scripts/build_adventure.py',
        'tags': [
            'theme: fairy tale',
            'theme: witches',
            'theme: talking animals',
            'style: pixel art',
            'feature: warned deaths',
            'feature: trades',
            'feature: secrets',
            'feature: narrated opening',
            'feature: voiced',
        ],
        'credits': CREDITS,
        'lint': {
            # tools/advkit/mouth_audit.py; every head was looked at (scripts/mouths.py)
            'mouth_audit': {
                **{
                    n: 'he takes his hand from his cheek, or his finger down, when he starts to speak and keeps that pose for the whole line; only the mouth moves'
                    for n in ('troll', 'troll_chew', 'troll_numb', 'troll_free')
                },
                'grisle': 'a paw comes up as he starts to speak and stays up for the whole line; only the muzzle moves',
                'ghost': 'his face lifts as he starts to speak and stays so for the whole line; only the mouth moves',
                'cuckoo_post': 'she draws herself up to shout and stays so for the whole line; only the bill moves',
                **{n: 'an open bill is bigger than a shut one' for n in ('goose', 'goose_free')},
                **{n: 'a muzzle opens downward, into the air under it' for n in ('grisle_prick', 'grisle_tempted', 'grisle_sulk')},
            },
            'design_opening': True,
            'locale': 'en-GB',
            'told_deed': True,
            'pickups': True,
            'secrets_off_route': True,
            'early_hint': True,
            'climax_hold': True,
            'no_portrait': ['The cuckoo', 'The witch', 'Tock, winding', 'Dame Honoria, waiting'],
            'reactions_strict': True,
            'fine_sprites': {  # whole pictures shown at another size than the room's: the pan in the camera's own close-up, two cards kept ready
                'backgrounds/pan_face.webp': 1.5,
                'backgrounds/death_ding_dong_down.webp': 2 / 3,
                'backgrounds/death_old_before_his_time.webp': 2 / 3,
            },
            'pose_fit': {
                'hide_low': 'only his hat over the logs',
                'hide_pose': 'crouched behind the chest-high woodpile, so shorter than standing and drawn behind the logs, not at the bell',
            },
            'stand_spot': {
                k: w
                for ks, w in (
                    (('great_bell', 'nest', 'glint', 'beam'), 'out over the shaft: he cannot get nearer, and says so'),
                    (('talk:donkey_bunting', 'talk:donkey_ears'), 'the girl he would stop on is only there after seven, when nobody walks'),
                    (('look:grisle_dim', 'look:grisle_dark'), 'there for under half a second, on his way into the tunnel'),
                    (('arrive:green:284,549',), 'out of the tower door: the rosette lies a pace to his right on the grass, filmed'),
                    (('look:sign_wag', 'look:cuckoo_post'), 'drawn things with no clicks of their own'),
                    (
                        (
                            'talk:goose_proud',
                            'goose_free',
                            'talk:goose_free',
                            'goose',
                            'ribbon',
                            'goose_nibble',
                            'goose_proud',
                            'talk:goose',
                            'talk:ribbon',
                            'talk:goose_nibble',
                        ),
                        'the goose he would stop on is that goose: she is only ever in one of the two places',
                    ),
                    (('mayor', 'mayor_robe', 'talk:mayor'), 'he keeps back from the crate while Honoria has it (walk_to_variants)'),
                    (('farmer',), 'only on the last crossing, with Honoria come to take his applause'),
                    (('foxgloves',), 'the bed is behind the grass verge; he does not touch them'),
                    (('seed_clock', 'cart'), 'the seeds hang loose in the air round whoever stands there'),
                )
                for k in ks
            },
            'vanish': {'tick': 'gone into the jar, which Jory holds up lit on the next step'},
            'pop_in': {
                'goose_free': 'ends the walk of goose_walk on the same spot',
                **{k: 'sat where he was a moment before with his arm up (troll_down, troll_flick)' for k in ('troll', 'troll_numb')},
                'glint_near': 'lands there at the end of glint_key flying in',
                'jar_on_works': 'set down there by his own hands (set_jar)',
                'witch_count': 'swaps with witch_peer on the same spot',
                'tick': 'ends the run of tick_run on the same spot',
            },
            'deed_before_pose': {  # one figure swapped for another as the pose begins
                **{k: 'the witch for the witch casting, or horrified' for k in ('witch_hold', 'witch_glare', 'jory_garden')},
                **{k: 'the jar for the jar tipped, the stool he steps on' for k in ('bell_jar', 'jory_parlour')},
                **{k: 'Mossback for Mossback with his arm up' for k in ('span', 'far_road')},
                'bell': 'the bell for the bell swinging',
                'troll_numb': 'Mossback for Mossback leaning, and sitting up again',
            },
            'invisible_swap': ['troll_up', 'troll_down', 'troll_flick', 'troll_lean', 'troll_amazed'],
            'reactions': {'fireplace': 'the fire is always burning (sprite fire)'},
            'item_promise': {'allow': ['parlour_out']},
            'edge_copies': {'garden|green': 'only the sky: one sunset, stopped, over both (the top 90 rows); the ground shares under 2%'},
            'accept': {
                'showcase': {
                    'count': 7,
                    'why': "no bed under seven rooms: the owner's ruling, Dec 28 2026 (the ones made in code were heard as static); the stopped kingdom has its music and nothing under it",
                },
                'invisible-swap': {
                    'count': 3,
                    'why': 'frames of one sheet, his arm up, his arm down and the flick, or leaning and amazed; the check reads only the first',
                },
                'sprite-not-lit-like-its-room': {
                    'count': 17,
                    'why': 'fresh splintered wood, a white goose, a ghost, a fire, polished brass in the sun and three stalls under their lanterns are meant to be the brightest things in their rooms',
                },
            },
            'traverse_floor': [
                'jory_parlour',
                'bell_jar',
                'beam',
                'brambles',
                'span',
                'far_road',
                'door',
                'cross_east',
                'to_church',
                'to_tower',
                'to_cross',
                'church_out',
                'tower_out',
                'cross_west',
                'bridge_west',
                'garden_west',
                'parlour_out',
                'hatch',
                'ladder',
            ],
        },
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.mp4') else {}),
    },
    'setting': setting,
    'views': views,
    'items': items,
    'combinations': combos,
    'objects': objects,
    'character': character,
    'events': [
        {
            'id': 'all_the_lore',
            'trigger': ALL(F('lore_seeds'), F('lore_mirror'), F('lore_cat')),
            'one_shot': True,
            'effects': [SF('lore_done')],
        },
        *cross.HOME_CROSS,
        bridge.BRIDGE_OUT,
        bridge.BRIDGE_ERRAND,
        bridge.BRIDGE_HOME,
        green.FIRST_PICKUP,
        green.HOME_GREEN,
        green.HOME_GREEN_TIED,
    ],
    'phases': [{'id': 'start', 'name': 'One minute to seven', 'on_enter': [ADD('pliers'), ADD('snips'), ADD('skillet'), opening.OPENING]}],
}
for ev in adventure['events']:  # what somebody calls after him a moment after he comes in is for that room: not if he has walked on
    here = [c for c in ev['trigger'].get('conditions', []) if c['type'] == 'view_is']
    for e in ev['effects']:
        if here and e['type'] == 'delay_then':
            assert 'effects' in e, sorted(e)
            e['effects'] = [IF(here, e['effects'])]
ROUTE_F = os.path.join(SCRIPTS, 'playthrough', 'route.json')


def upto(note):
    r = json.load(open(ROUTE_F, encoding='utf-8'))
    return r[: next(i for i, s in enumerate(r) if s.get('do') == 'note' and s.get('text') == note)]


if __name__ == '__main__':
    if not ARGS.no_passwords:
        adventure['setting']['passwords'] = [
            password_from_route(
                adventure,
                upto('PASSWORD bridge'),
                'over_the_bridge',
                'Over the Bridge',
                'OVERBRIDGE',
                reveal_when=[F('toll_paid')],
                seen=True,
            ),
            password_from_route(
                adventure,
                upto('PASSWORD counting'),
                'witch_counting',
                'The Witch Is Counting',
                'COUNTING',
                reveal_when=[F('witch_counting')],
                seen=True,
            ),
            password_from_route(
                adventure, upto('PASSWORD homeward'), 'homeward', 'The Way Home', 'HOMEWARD', reveal_when=[F('witch_gone')], seen=True
            ),
        ]
        for pw in adventure['setting']['passwords']:  # his own pack comes with the opening, which a code skips
            held = {e.get('item') for e in pw['effects'] if e['type'] == 'add_item'}
            pw['effects'][:0] = [ADD(i) for i in ('pliers', 'snips', *(() if 'skillet_bright' in held else ('skillet',))) if i not in held]
        # the proof's milestones: the same states, less everything the puzzles don't turn on (who was chatted to, what was looked at,
        # whose wares were borrowed in which order): a milestone that asks for those makes another player's route look stuck
        TURNS = {
            'wolf_fetched',
            'toll_paid',
            'stone_read',
            'seeds_down',
            'witch_counting',
            'cat_happy',
            'jar_open',
            'have_tick',
            'witch_gone',
        }
        LOOSE = {
            'ball',
            'low_ball',
            'goose',
            'goose_free',
            'goose_nibble',
            'goose_nap',
            'goose_proud',
            'rosette',
            'ribbon',
            'jar_stall',
            'grisle',
            'grisle_sulk',
        }
        need = (
            lambda e: e['type'] != 'add_score'
            and not (e['type'] == 'set_flag' and e['flag'] not in TURNS)
            and e.get('item') not in LOOSE
            and e.get('object') not in LOOSE - {'grisle', 'grisle_sulk'}
        )
        adventure['setting']['dev_skip'] = [
            {'label': f"Skip: {pw['title']}", 'effects': [e for e in pw['effects'] if need(e)]} for pw in adventure['setting']['passwords']
        ]
        # the witch can be sent counting with the loft and the churchyard still to do: that milestone asks for nothing else
        first, second = adventure['setting']['dev_skip'][:2]
        LURED = ('seeds_down', 'witch_counting', 'door_open', 'seeds_spilled', 'witch_count')
        second['effects'] = [e for e in first['effects'] if e['type'] != 'set_view'] + [
            e for e in second['effects'] if (e.get('flag') or e.get('object')) in LURED or e['type'] == 'set_view'
        ]
    check_score(adventure)
    check_views(adventure)
    voice_catch_alls(adventure)
    voicekit.attach(
        adventure,
        VOICES,
        keys=(('text', 'voice'), ('nudge', 'nudge_voice'), ('message', 'voice'), ('prompt', 'voice'), ('reason', 'voice')),
    )
    write_json(adventure, OUT)
    print(
        f"wrote {os.path.relpath(OUT)}: {len(views)} views, {len(objects)} objects, {len(items)} items; walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps; sounds wanted: {len(USED_SFX)}"
    )
