#!/usr/bin/env python3
"""Wren and the Frozen Flame: lay the redrawn art (480x270 VGA pixel art, Dec 16 2026) into adventure.json.

The game arrived as a package without its generator, so this script is the one place the art's numbers enter the
JSON: it rewrites only what the new pictures force and leaves the story, words, puzzles, flags and items alone.

    setting.pixel_art     480x270
    character             the sprite sets from the sheets' sidecars (build_sprites.py): idle and walk in three
                          facings, three talk mouths, scale 2.0, the walk's pace from its drawn stride
    views                 floors from scripts/floors.json (build_floors.py; no depth_scale in pixel art), start
                          spots, lights moved onto the new paintings, the warm house's old fern foreground dropped
                          (the new painting has no fern on the walkable floor)
    objects               hotspots and stand spots refitted to the paintings (game pixels below, read off
                          backgrounds/source/<room>_low.png), Cinder, the poses, the props, the state cut-outs
                          (scripts/states.json, build_states.py) and the room life (scripts/idle_life.json)
    effects               set_view arrivals and the barn doors' walk-out path
    metadata              the credits' art line, the pose_fit notes

Run after the art scripts; it is idempotent (running it twice changes nothing):

    python3 adventures/wren-and-the-frozen-flame/scripts/apply_art.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import walk

PATH = os.path.join(SCN, 'adventure.json')
UX, UY = 2.0, 720 / 270


def load(rel):
    with open(os.path.join(SCN, rel), encoding='utf-8') as f:
        return json.load(f)


def u(x, y):
    """Game pixels → 960x720 units, rounded."""
    return {'x': round(x * UX), 'y': round(y * UY)}


def box(x0, y0, x1, y1):
    """A hotspot from a box in game pixels: (position, size) in units."""
    p = u(x0, y0)
    q = u(x1, y1)
    return p, {'width': q['x'] - p['x'], 'height': q['y'] - p['y']}


def sheet(name, **kw):
    s = load(f'sprites/{name}.json')
    s.update(kw)
    return s


d = load('adventure.json')
views = {v['id']: v for v in d['views']}
objs = {o['id']: o for o in d['objects']}
floors_ = load('scripts/floors.json')
states = load('scripts/states.json')
idle = load('scripts/idle_life.json')
meta = load('sprites/wren.json')

# ── setting and the hero ─────────────────────────────────────────────────────────────────────────────────────────
d['setting']['pixel_art'] = {'width': 480, 'height': 270}
STRIDE = meta['stride_px'] * 2.0                    # the planted foot's travel per step, in units at scale 2
PACE = walk.numbers(STRIDE, columns=4, seconds_across=7.05)   # 136 units/s (owner, Dec 19 2026: "a little bit faster"; was 8.5 s, 113)
ch = d['character']
idle_set = sheet('hero_idle', talk='talk')
walk_set = sheet('hero_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE)
talk_set = sheet('hero_talk')
ch['sprite_sets'] = {'idle': idle_set, 'walk': walk_set, 'talk': talk_set}
ch['frame_width'] = meta['frame_width']
ch['frame_height'] = meta['frame_height']
ch['scale'] = 2.0
ch['shadow'] = {'width': 52, 'height': 10, 'color': 'rgba(30,20,25,0.7)', 'opacity': 0.75, 'offset_y': -2}
ch['walk_speed'] = PACE['walk_speed']
ch['talk_facing'] = 'camera'
ch['walk_in'] = True        # through a door she walks a few steps into the room, never pops in standing at the jamb

# ── views ────────────────────────────────────────────────────────────────────────────────────────────────────────
# start spots on open floor, clear of what she might talk about (the den: by the barn doors, looking at Cinder)
START = {'den': (760, 650, 'left'), 'workshop': (850, 650, 'down'), 'warmhouse': (830, 640, 'down')}
for vid, v in views.items():
    floor = floors_[vid]
    wa = {'floor': floor['floor']}
    if floor.get('blocked'):
        wa['blocked'] = floor['blocked']
    if 'footsteps' in v.get('walk_area', {}):        # the warm house's stone steps stay
        wa['footsteps'] = v['walk_area']['footsteps']
    v['walk_area'] = wa                              # no depth_scale: pixel art never scales
    x, y, f = START[vid]
    v['character'] = {'x': x, 'y': y, 'facing': f, 'sprite_set': 'idle'}
    v.pop('foreground', None)

LIGHT = {  # (view, list index) → (x, y) fractions of the frame, on the new paintings
    'den': [(0.67, 0.65), (0.27, 0.65), (0.15, 0.1)],              # hearth mouth, Cinder, the roof window
    'den_cured': [(0.67, 0.65), (0.5, 0.7), (0.15, 0.1)],
    'workshop': [(0.773, 0.54), (0.08, 0.4)],                      # the firefly jar, the window by the left door
    'warmhouse': [(0.5, 0.15), (0.29, 0.83)],                      # the glass roof, the hot spring
}
for vid in ('den', 'workshop', 'warmhouse'):
    for light, (x, y) in zip(views[vid]['ambient_lighting']['lights'], LIGHT[vid]):
        light['x'], light['y'] = x, y
for light, (x, y) in zip(views['den']['lighting_variants'][0]['lighting']['lights'], LIGHT['den_cured']):
    light['x'], light['y'] = x, y
# the Dec 17 2026 rooms are warmer: the workshop's window lets in golden afternoon light, not a cool green
views['workshop']['ambient_lighting']['lights'][1]['color'] = [255, 222, 160]

# motes drifting down the sunbeams of the Dec 17 2026 paintings (960x720 units; a little life in still rooms)
MOTES = dict(kind='drift', count=9, angle=75, spread=25, speed=5, sway=4, period=[7, 12], size=[1, 2],
             opacity=0.45, color=[255, 236, 180])
views['warmhouse']['particles'] = [dict(MOTES, region=[[110, 0], [340, 0], [440, 400], [200, 400]], count=12)]
views['workshop']['particles'] = [dict(MOTES, region=[[40, 160], [140, 160], [300, 600], [120, 600]], count=7)]

# ── hotspots and stand spots (boxes in game pixels; stand spots in units) ────────────────────────────────────────
HOT = {
    # den
    'cinder': ((65, 148, 192, 206), (400, 615, 'left')),
    'hoard': ((188, 190, 246, 216), (440, 620, 'up')),
    'milk_crock': ((250, 140, 280, 174), (600, 620, 'left')),      # beside the stool, not in front of the crock
    'hearth': ((280, 124, 368, 217), (720, 620, 'left')),          # beside the fire, never in front of it
    'plaques': ((112, 84, 214, 112), (330, 625, 'up')),
    'oda_note': ((350, 97, 374, 130), (780, 615, 'up')),
    'barn_doors': ((400, 45, 479, 240), (860, 650, 'right')),
    'nav_workshop': ((10, 45, 68, 236), (110, 655, 'left')),
    # workshop
    'almanac': ((100, 120, 156, 152), (230, 622, 'up')),
    'herb_cabinet': ((158, 90, 236, 206), (500, 622, 'left')),     # beside the cabinet, its doors in view
    'cauldron': ((262, 160, 301, 198), (500, 632, 'right')),
    'fireflies': ((361, 133, 382, 159), (800, 622, 'left')),
    'nav_warmhouse': ((10, 45, 70, 236), (100, 645, 'left')),
    'nav_den': ((410, 45, 471, 240), (850, 650, 'right')),
    # warm house
    'pepper_plant': ((335, 65, 412, 207), (600, 612, 'right')),
    'smoker': ((238, 118, 266, 150), (565, 610, 'left')),
    'beehive': ((153, 106, 212, 205), (490, 600, 'left')),
    'hot_spring': ((60, 195, 233, 262), (488, 655, 'left')),
    'nav_workshop_back': ((422, 55, 472, 232), (860, 650, 'right')),
}
for oid, (b, (wx, wy, wf)) in HOT.items():
    o = objs[oid]
    o['position'], o['size'] = box(*b)
    o['walk_to'] = {'x': wx, 'y': wy, 'facing': wf}

# Cinder lies in the nest, bottom-centre at game (128, 206)
for oid, name in (('cinder_cold', 'cinder_cold'), ('cinder_warm', 'cinder_warm')):
    objs[oid]['position'] = u(128, 206)
    objs[oid]['sprite'] = sheet(name, pass_through=True)
objs['cinder_cold']['sprite']['filter'] = 'brightness(0.85)'   # her frost-pale hide, dimmed to the barn's light

# props: the mortar on the workshop table, the empty jar on the shelf above it (at its right end, clear of the
# copper pans hung over it since Dec 17 2026), the mitts inside the cabinet
PROPS = {'mortar_obj': ('prop_mortar', 342, 158), 'jar_obj': ('prop_jar', 376, 109),
         'shelf_mitts': ('prop_mitts', 200, 167)}
for oid, (name, gx, gy) in PROPS.items():
    o = objs[oid]
    s = sheet(name)
    if oid == 'shelf_mitts':
        s.update(pass_through=True, filter='none')
    o['sprite'] = s
    o['position'] = u(gx, gy)                        # a sprite stands on its bottom-centre
    if oid != 'shelf_mitts':                         # a pickup: its hotspot the size of the prop, a pixel more
        w, h = s['frame_width'], s['frame_height']
        o['size'] = {'width': round((w + 4) * UX), 'height': round((h + 3) * UY)}
objs['mortar_obj']['walk_to'] = {'x': 640, 'y': 622, 'facing': 'right'}
objs['jar_obj']['walk_to'] = {'x': 640, 'y': 622, 'facing': 'right'}
objs['mortar_obj']['shadow'] = {'width': 40, 'height': 6, 'color': 'rgba(45,28,20,0.7)', 'opacity': 0.7,
                                'offset_y': -1}
objs['jar_obj']['shadow'] = {'width': 20, 'height': 4, 'color': 'rgba(45,28,20,0.7)', 'opacity': 0.7,
                             'offset_y': -1}

# the poses stand where she stands for them (her stand spot; the hand lands on the thing, sprites/wren.json)
POSE_AT = {'jar': (400, 615), 'feed': (400, 615), 'spring': (470, 655), 'hive': (490, 600), 'pepper': (600, 612)}
for oid, o in objs.items():
    if oid.startswith('pose_'):
        _, set_, n = oid.split('_')
        o['sprite'] = sheet(f'pose_{set_}_{n}', pass_through=True, filter='none')
        x, y = POSE_AT[set_]
        o['position'] = {'x': x, 'y': y}

# the changed states and the room life
for oid, st in list(states.items()) + list(idle.items()):
    o = objs[oid]
    o['sprite'] = st['sprite']
    o['position'] = st['position']

# ── effects: arrivals and the walk out of the barn ───────────────────────────────────────────────────────────────
ARRIVE = {  # the door each room's exit leads through, by the object that takes her there, facing into the room
    'nav_workshop': {'x': 850, 'y': 650, 'facing': 'left'},     # den → workshop, in at its right door
    'nav_warmhouse': {'x': 830, 'y': 640, 'facing': 'left'},    # workshop → warm house, in at its right door
    'nav_den': {'x': 110, 'y': 655, 'facing': 'right'},         # workshop → den, in at its left door
    'nav_workshop_back': {'x': 110, 'y': 648, 'facing': 'right'},  # warm house → workshop, in at its left door
}
BARN_PATH = [[860, 650], [895, 628], [920, 610]]   # into the open doorway, then out of sight
CINDER_OUT = [[256, 549], [560, 575], [790, 600], [905, 600]]   # Cinder across the floor, behind Wren, out the doors


def fix(x, owner):
    if isinstance(x, dict):
        t = x.get('type')
        if t == 'set_view':
            x['at'] = dict(ARRIVE[owner])
        if t == 'traverse' and owner == 'barn_doors':
            x['path'] = [list(p) for p in BARN_PATH]
        if owner == 'barn_doors' and x.get('object') == 'cinder_warm' and t in ('hide_object', 'move_object'):
            # "Cinder bounds past me into the sunshine": she runs out through the open doors on screen (she used to
            # vanish where she lay)
            x.clear()
            x.update({'type': 'move_object', 'object': 'cinder_warm', 'path': [list(p) for p in CINDER_OUT],
                      'seconds': 1.1, 'hide_at_end': True, 'fade_out': 0.3})
        for v in x.values():
            fix(v, owner)
    elif isinstance(x, list):
        for v in x:
            fix(v, owner)


for oid, o in objs.items():
    fix(o.get('interactions', []), oid)

# ── metadata ─────────────────────────────────────────────────────────────────────────────────────────────────────
m = d['metadata']
m['credits'] = ("Story and art direction by the game's author. Redrawn as 480x270 VGA pixel art (Dec 16 2026): "
                "the rooms, Wren, Cinder, the items, the poses, the open doors and the win picture drawn with Gemini. "
                "The hearth fire, the room life, the music and the sounds made by code for this game (tools/advkit, "
                "tools/sfx.py, tools/chiptune.py), but for the stone footsteps, cut from an ElevenLabs sound-generation "
                "take; full list in audio/CREDITS.md. The opening is read by David, the platform narrator (ElevenLabs); "
                "everyone else speaks in subtitles.")
fit = m.setdefault('lint', {}).setdefault('pose_fit', {})
for oid in list(fit):
    fit[oid] = ("kneeling on one knee, the frame cropped to her; drawn on the game's grid and sized so her head "
                "matches the standing sheet's (build_sprites.py)")

with open(PATH, 'w', encoding='utf-8') as f:
    json.dump(d, f, indent=2, ensure_ascii=False)
    f.write('\n')
print(f'wrote adventure.json: walk {PACE["walk_speed"]} units/s at {PACE["frame_rate"]} fps, stride {STRIDE}')
