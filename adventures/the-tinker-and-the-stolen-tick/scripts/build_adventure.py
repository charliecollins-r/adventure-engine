#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: adventure.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py adventure check      (from the adventure folder)

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/item() build objects and items, write_json() writes the canonical format.

The house style from the first build, on stand-ins drawn on the 480x270 game grid until the real pictures arrive
(make.py pictures draws each through the Gemini API, one at a time): four rooms (the study, the hall, the garden, the
gate), the hero (sprites/standin/, advkit.sprites.standin_hero, hard-edged; real sheets named in sprites/hero.json
replace them set by set), a floor per room from its mask (advkit.floors), a 20-30 s narrated opening in three
scenes (setting.intro_scenes; the narrator's lines in lines.py), the hero talking to camera on every line, a warned
death staged before its card, three secrets, a password, hover names, the chimes, footsteps and music
(make_audio.py), a walk-out through the gate before the win, look ranges, the card and its cover.
Replace the rooms, the chain and the words with the approved concept's (design.md), keeping each pattern.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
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
from advkit import voice as voicekit, floors, walk
from lines import (OPENING, DRAWER_KEY, DOOR_OPENS, GATE_KEY, GATE_OPENS, WIN_LINE, EPILOGUE, NARRATION, DEATH_HATCH,
                   WIN_NARR, HERO_LINES, NARRATOR_LINES, STANDIN, STANDIN_DIR, SPEAKERS)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')

# Recorded lines are attached by exact text (audio/voice/voices.json, written by `make.py audio` from
# scripts/voice_takes.json): a reworded line simply goes silent until it is re-recorded.
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}

# Never ship a silent game: make_audio.py's stand-ins (make.py audio) are wired in as soon as they exist; real
# recordings replace them file by file under the same names.
def have(rel):
    return os.path.exists(os.path.join(SCN, rel))
def SFX(rel):
    return [SOUND(rel)] if have(rel) else []

def V(clip, text):
    """A line's voice: its recording (voices.json, by exact text), else the stand-in murmur make_audio.py made for
    it (audio/voice/standin/<clip>.mp3), else none."""
    if text in VOICES:
        return VOICES[text]
    rel = f'{STANDIN_DIR}/{clip}.mp3'
    return rel if have(rel) else None

def SAY(text, clip=None, lock=False):
    """A line in the hero's voice. clip= one of lines.py's lines: it is voiced by its recording or its stand-in.
    lock=True keeps clicks off the picture while it plays (a line the player must hear)."""
    v = V(clip, text) if clip else None
    d = M(text, voice=v) if v else M(text)
    if lock:
        d['lock_input'] = True
    return d

def check_runbook_lines():
    """scripts/runbook.json's hero_voice and narrator_voice steps must ask for exactly lines.py's words (until they are
    done), and every speaker in lines.py's SPEAKERS must have a voice step (its "speaker"; the hero's: hero_voice)."""
    rb = json.load(open(os.path.join(HERE, 'runbook.json'), encoding='utf-8'))
    voiced = {s.get('speaker') or 'hero' for s in rb['steps'] if s.get('kind') in ('voice', 'unvoiced')}
    missing = [n for n in SPEAKERS if n not in voiced]
    if missing:
        sys.exit(f'runbook.json has no voice step for {", ".join(missing)} (lines.py SPEAKERS): add one '
                 '({"kind": "unvoiced", "speaker": <name>, "voice": <how they sound>, ...}) with the character')
    for sid, want in (('hero_voice', HERO_LINES), ('narrator_voice', NARRATOR_LINES)):
        st = next((s for s in rb['steps'] if s['id'] == sid), None)
        if st is None or (st.get('done_when') and have(st['done_when'])):
            continue
        if {l['clip']: l['text'] for l in st['lines']} != want:
            sys.exit(f'runbook.json {sid} asks for other words than lines.py: change both together')

# ── the pixel grid ───────────────────────────────────────────────────────────────────────────────────────────────
# 480x270 game pixels (ART_GUIDE → The House Style): every room is read on its own grid and drawn back 4x
# (build_rooms.py), every sprite pixel is one game pixel (scale 2.0), and tools/check-pixel-art.py proves it.
PIXEL = {'width': 480, 'height': 270}
SCALE = 2.0

def painting(view):
    """The room's picture: the real one (backgrounds/<view>.webp, from build_rooms.py) or the stand-in."""
    return f'backgrounds/{view}.webp' if have(f'backgrounds/{view}.webp') else f'backgrounds/standin/{view}.png'

def floor(view):
    """The walk_area traced from the room's floor mask (build_floors.py; CLAUDE.md rule 16), 14 units in from the
    painted floor front and back and about half his stance sideways."""
    return floors.walk_area_from_mask(os.path.join(SCN, f'backgrounds/floor_masks/{view}.png'), inset=(22, 14))

# ── the hero ─────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/standin/hero.json is the stand-in build_standins.py draws (hard-edged, on the game grid). As the real sheets
# arrive (runbook.json's hero_* steps, drawn by make.py pictures and read on the grid by the script that keys them),
# that script writes sprites/hero.json:
#   {"sets": {"walk": {"file": "sprites/hero_walk.png", "frame_width": .., "frame_height": .., "columns": 6,
#                      "stride_px": ..}}}
# and every set it names replaces the stand-in's. Every sheet is drawn one sheet pixel to one game pixel (scale 2.0).
def hero_sets():
    st = json.load(open(os.path.join(SCN, 'sprites', 'standin', 'hero.json'), encoding='utf-8'))
    sets = {k: {'file': f"sprites/standin/{st['files'][k]}", 'frame_width': st['frame_width'],
                'frame_height': st['frame_height'], 'columns': st['columns'][k]} for k in ('idle', 'walk', 'talk')}
    sets['walk']['stride_px'] = st['stride_px']
    if have('sprites/hero.json'):
        sets.update(json.load(open(os.path.join(SCN, 'sprites', 'hero.json'), encoding='utf-8')).get('sets', {}))
    return sets
HERO = hero_sets()
def hero_set(k, **kw):
    s = HERO[k]
    return {'file': s['file'], 'columns': s['columns'], 'rows': 1, **kw, 'frame_width': s['frame_width'],
            'frame_height': s['frame_height'], 'scale': SCALE}
# Pace first (about 9 s across the screen), then the legs: the frame rate that keeps the planted foot still for the
# drawn stride (advkit.walk; the agent guide, "Walking: the standard method"). Steps play on frames 0 and columns/2.
W_ = HERO['walk']
PACE = walk.numbers(W_['stride_px'] * SCALE, columns=W_['columns'], seconds_across=9.0)
STEPS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]
character = {
    'name': 'hero',
    'sprite_sets': {
        'idle': hero_set('idle', frame_rate=2, directions=['down'], talk='talk'),
        'walk': hero_set('walk', frame_rate=PACE['frame_rate'], directions=['right']),
        'talk': hero_set('talk', frame_rate=0, directions=['down']),   # four mouths the voice drives
    },
    **{k: hero_set('idle')[k] for k in ('frame_width', 'frame_height', 'scale')},
    'shadow': {'width': 50, 'height': 10, 'color': 'rgba(30,20,25,0.7)', 'opacity': 0.8, 'offset_y': -3},
    'walk_speed': PACE['walk_speed'],
    # the hero always talks on screen, to camera, thinking aloud included (Ground Rule 27; CLAUDE.md User Preferences)
    'lip_sync': 'always',
    'talk_facing': 'camera',
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── the rooms: the study (start), the hall, the garden, the gate ──────────────────────────────────────────────────
# Every way out answers Look, Move and Hand the same everywhere (the exit-verbs lint), and the hero walks to the
# edge before the room changes. Replace these with the approved concept's map (design.md → Rooms).
def exit_to(id_, name, desc, x, w, to, at, stand):
    go = [VIEW(to, at=at)]
    return obj(id_, name, desc, x, 260, w, 400, [I('look', SAY(desc)), I('move', go), I('hand', go)],
               color='rgba(90,140,200,0.35)', walk_to=stand, look_range=False)

drawer_closed = ST('drawer', 'closed')
door_locked, door_open = ST('door', 'locked'), ST('door', 'open')
gate_locked, gate_open = ST('gate', 'locked'), ST('gate', 'open')

# A warned death, King's Quest style (Ground Rule 23): the first careless try only warns, the second kills, and the
# death is a little scene before the narrator's card (a pose on the hero where he stands, a cue and a sound: the
# death-staging lint), never words cutting to a card.
FALL = play_pose(steps=[{'sprite_set': 'idle', 'seconds': 0.9, 'effects': [CUE('shake'), *SFX('audio/thud.mp3')]}],
                 then=[DIE('Mind the Step', DEATH_HATCH, **({'voice': V('death_hatch', DEATH_HATCH)} if V('death_hatch', DEATH_HATCH) else {}))])
HATCH_WARN = [SAY("It's pitch black down there. I'm not climbing into that blind.")]

# The ending: he walks out through the open gate (traverse: hide_at_end, he is gone), then the win card: his line,
# the part for how it was played (voice_parts says each in turn) and the narrator's last word (narrator: True).
def _part(clip, flag, text):
    p = {'text': text, **({'when': [F(flag)]} if flag else {'when': [NF(f) for _, f, _ in EPILOGUE if f]})}
    return {**p, 'voice': V(clip, text)} if V(clip, text) else p
WIN_CARD = WIN('Out!', WIN_LINE, **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}),
               epilogue=[_part(*e) for e in EPILOGUE]
                        + [{'text': WIN_NARR, 'narrator': True, **({'voice': V('win_narr', WIN_NARR)} if V('win_narr', WIN_NARR) else {})}],
               voice_parts=True)
WALK_OUT = [SEQ(BEAT(TRAVERSE([(480, 600), (480, 560), (480, 540)], 1.6, 'walk', hide_at_end=True, then=[WIN_CARD])),
                locked=True)]

study = [
    obj('door', 'Door', 'A heavy wooden door with a brass lock.', 640, 170, 180, 370, [
        I('look', SAY("A heavy wooden door. The brass lock is the only shiny thing in the room."), [door_locked]),
        I('look', SAY("The door stands open onto the hall.")),
        I('use_item', [SS('door', 'open'), SHOW('door_open'), SCORE('door_opened', 5), *SFX('audio/key_turn.mp3'),
                       SAY(DOOR_OPENS, 'door_opens')], [door_locked], item='brass_key'),
        I('use_item', SAY("It's open already."), item='brass_key'),
        I('hand', [SAY('Locked. The keyhole is small and brass.'), SF('tried_door')], [door_locked]),
        I('hand', [VIEW('hall', at=(140, 640))]),
        I('move', [SAY("It's locked. Something in here must open it."), SF('tried_door')], [door_locked]),
        I('move', [VIEW('hall', at=(140, 640))]),
    ], state='locked', color='rgba(150,110,70,0.45)', walk_to=(730, 600, 'up'), look_range=False),
    obj('drawer', 'Desk Drawer', 'A desk drawer, slightly ajar.', 175, 476, 230, 52, [
        I('look', SAY('A desk drawer, open a crack. Something glints inside.'), [drawer_closed]),
        I('look', SAY('An empty drawer.')),
        I('hand', [SAY(DRAWER_KEY, 'drawer_key'), *SFX('audio/drawer.mp3'), ADD('brass_key'),
                   SS('drawer', 'open'), SCORE('key_found', 5)], [drawer_closed]),
        I('hand', SAY('Empty. I already took the key.')),
    ], state='closed', color='rgba(120,90,60,0.45)', walk_to=(300, 618, 'up')),
    # the open doorway, shown when the key turns (build_standins.py draws the stand-in on the game grid)
    prop('door_open', 'Open Door', 730, 540, sprite('sprites/standin/door_open.png', 90, 139, scale=SCALE, pass_through=True),
         visible=False),
]
hall = [
    exit_to('hall_back', 'The Study', 'Back into the study.', 0, 90, 'room', (700, 620), (60, 640, 'left')),
    exit_to('hall_on', 'The Garden', 'A doorway out to the garden. Daylight, and birds.', 870, 90, 'garden', (130, 640), (900, 640, 'right')),
    obj('hatch', 'Cellar Hatch', 'An open hatch in the floor, steps going down into the dark.', 390, 500, 180, 50, [
        I('look', SAY("The cellar hatch is open. Stone steps, then nothing but dark.")),
        *WARNED('hatch_warned', HATCH_WARN, [FALL], verb='move'),
        *WARNED('hatch_warned', HATCH_WARN, [FALL], verb='hand'),
    ], color='rgba(40,30,40,0.5)', walk_to=(480, 600, 'up')),
    obj('portrait', 'Portrait', 'A portrait of a stern old woman in a garden.', 380, 150, 200, 220, [
        I('look', [SAY("Great-aunt somebody, leaning on a blue flowerpot like she owns it. Which she probably did."), SF('portrait_seen')]),
        I('hand', SAY("It's screwed to the wall. She's not going anywhere, and neither is her pot.")),
        I('talk', SAY("Afternoon. Lovely pot.")),
    ], walk_to=(480, 620, 'up')),
]
garden = [
    exit_to('garden_back', 'The Hall', 'Back into the house.', 0, 90, 'hall', (820, 640), (60, 640, 'left')),
    exit_to('garden_on', 'The Gate', 'The path runs on round the side of the house to the gate.', 870, 90, 'gate', (130, 640), (900, 640, 'right')),
    obj('blue_pot', 'Blue Flowerpot', 'A blue flowerpot full of geraniums.', 600, 470, 90, 80, [
        I('look', SAY('A blue flowerpot. The same blue as the one in the portrait.')),
        I('hand', [SAY(GATE_KEY, 'gate_key'), ADD('gate_key'), SF('pot_lifted'), SCORE('gate_key', 5)], [NF('pot_lifted')]),
        I('hand', SAY('Nothing else under there but a worm, and he was here first.')),
    ], color='rgba(70,110,200,0.45)', walk_to=(645, 610, 'up')),
    # a creature with no state (Ground Rule 25: a living world): it answers where he stands and flies off on a Hand,
    # back next visit (object leave, ADVENTURE_SCHEMA → Coming and going)
    *creature('garden_crow', 'Crow', 'A crow on the wall, watching me.', (300, 330),
              "A crow on the wall. It's looking at my pockets.", "It hops away from my hand and flaps off over the wall.",
              [SAY("Hello, crow."), SF('crow_greeted')],
              sprite('sprites/standin/crow.png', 14, 12, columns=2, frame_rate=1.5, scale=SCALE),
              stateless=True, flee=([(420, 160), (700, -40)], 1.4, 'right'), size=(40, 36)),
]
gate = [
    exit_to('gate_back', 'The Garden', 'Back round to the garden.', 0, 90, 'garden', (820, 640), (60, 640, 'left')),
    obj('gate', 'Iron Gate', 'A tall iron gate onto the lane, locked.', 380, 170, 200, 370, [
        I('look', SAY('A tall iron gate, and the lane beyond it. The lock is the size of my fist.'), [gate_locked]),
        I('look', SAY('The gate stands open. The lane, and the way home.')),
        I('use_item', [SS('gate', 'open'), SHOW('gate_open'), SCORE('gate_opened', 5), *SFX('audio/key_turn.mp3'),
                       SAY(GATE_OPENS, 'gate_opens')], [gate_locked], item='gate_key'),
        I('use_item', SAY('It\'s open. No need to lock it again.'), item='gate_key'),
        I('use_item', SAY('That key is far too small for a lock this big.'), [gate_locked], item='brass_key'),
        I('hand', [SAY('Locked tight. It rattles, and that is all it does.'), *SFX('audio/gate_rattle.mp3')], [gate_locked]),
        I('hand', WALK_OUT),
        I('move', SAY('Not through a locked gate, I\'m not.'), [gate_locked]),
        I('move', WALK_OUT),
    ], state='locked', color='rgba(60,60,70,0.45)', walk_to=(480, 600, 'up'), look_range=False),
    prop('gate_open', 'Open Gate', 480, 540, sprite('sprites/standin/gate_open.png', 100, 139, scale=SCALE, pass_through=True),
         visible=False),
]

# things that move (build_idle_life.py): drawn over the painting on the game grid, no clicks of their own
IDLE_FILE = os.path.join(HERE, 'idle_life.json')
IDLE = json.load(open(IDLE_FILE, encoding='utf-8')) if os.path.exists(IDLE_FILE) else {}
idle = {v: [prop(k, d['name'], *d['position'], d['sprite']) for k, d in IDLE.items() if d['view'] == v]
        for v in ('room', 'hall', 'garden', 'gate')}
objects = study + hall + garden + gate + [o for v in idle.values() for o in v]

# Items with their own art: pocket(id, name, desc, icon, look) wants items/<id>.png (the built-in icon is the
# fallback). Each item has its own catch-all line for things it doesn't fit (no {object}: a line that can be recorded).
def key_item(id_, name, desc, look, fb):
    if have(f'items/{id_}.png'):
        return pocket(id_, name, desc, 'key', SAY(look), fallback=fb)
    return item(id_, name, desc, SAY(look), icon='key', fallback=fb)
items = [
    key_item('brass_key', 'Brass Key', 'Still warm from the drawer.', "A small brass key. It looks about the size of that door's lock.",
             "The brass key doesn't go with that."),
    key_item('gate_key', 'Iron Key', 'A big iron key, cold as a fish.', 'A big iron key. Made for a big iron lock.',
             "The iron key won't do anything there."),
]

# ── the opening: a narrated animated intro (20-30 s, three scenes that dissolve), then the hero's first words ─────
# The model is Follow the Water's and Halfmoon's (agent guide → The Opening Cinematic): a lead-in (who, where, when),
# the inciting event moving on screen with a sound, the landing on the first room's picture with a cut. The
# narrator's lines are captions on stand-in murmurs until David's takes are recorded (make.py voices).
def narr(clip, text, pause=0.3):
    v = V(clip, text)
    return {'text': text, **({'voice': v} if v else {}), 'pause': pause}
CROW_FLY = {'file': 'sprites/standin/crow.png', 'frame_width': 14, 'frame_height': 12, 'columns': 2, 'frame_rate': 6,
            'scale': SCALE, 'at': [-40, 200], 'move': {'to': [1000, 120], 'seconds': 7.0, 'delay': 1.0}}
INTRO = [
    {'background': painting('garden'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35, 'fade_in': 2.0,
     'camera': {'from': {'zoom': 1.15, 'x': -60, 'y': -30}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 9.0},
     'sprites': [CROW_FLY], 'lines': [narr(*NARRATION[0]), narr(*NARRATION[1])], 'hold': 9.0, 'tail': 0.3,
     'transition': 'dissolve', 'transition_seconds': 1.6},
    {'background': painting('hall'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35,
     **({'sounds': [{'file': 'audio/door_slam.mp3', 'at': 0.8, 'volume': 0.5}]} if have('audio/door_slam.mp3') else {}),
     'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.12, 'x': 0, 'y': 20}, 'seconds': 6.0},
     'lines': [narr(*NARRATION[2])], 'hold': 6.0, 'tail': 0.2, 'transition': 'dissolve', 'transition_seconds': 1.6},
    {'background': painting('room'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35,
     'lines': [narr(*NARRATION[3])], 'hold': 4.0, 'tail': 0.3, 'transition': 'cut'},
]
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=1.2),          # as the room finishes fading in
    *[BEAT(SAY(t, c), after_voice=True, wait=0.4) for c, t in OPENING[1:]])

# ── secrets for replay (CLAUDE.md User Preferences): named by the deed, never by the recipe, read from flags the game
# already sets, never needed to win; the win card counts them and leaves the rest ??? ──────────────────────────────
SECRETS = [
    {'id': 'rattled', 'title': 'Tried the door first', 'when': [F('tried_door')]},
    {'id': 'leaned', 'title': 'Looked into the dark and lived', 'when': [F('hatch_warned')]},
    {'id': 'crow', 'title': 'Passed the time of day', 'when': [F('crow_greeted')]},
]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win') if have(f'audio/{k}.mp3')}
HINTS = {
    'room': [H('Look around the room. Something here must open that door.', nudge='That door has a lock. Locks have keys.'),
             H('The desk drawer is open a crack. I should open it all the way.', [NHAS('brass_key')],
               nudge='Desks have drawers, and drawers have things in them.'),
             H('Click the brass key in your items, then click the door.', [HAS('brass_key'), door_locked],
               nudge='A brass key, and a door with a brass lock...'),
             H('The door is open. The hall is through it.', [door_open], nudge='The way out of here is open.')],
    'hall': [H('Not the cellar: the garden is through the doorway on the right.', nudge='Daylight to the right.'),
             H('The portrait shows a blue flowerpot. The garden might have one.', [F('portrait_seen'), NHAS('gate_key')],
               nudge='She looks very pleased with that pot.')],
    'garden': [H('Look under the blue flowerpot.', [NHAS('gate_key')], nudge='One of these pots is a very particular blue.'),
               H('The gate is round the side, to the right.', [HAS('gate_key')], nudge='A key that big wants a gate.')],
    'gate': [H('Use the iron key on the gate.', [HAS('gate_key'), gate_locked], nudge='A big key, a big lock.'),
             H('The gate is open. Walk through it.', [gate_open], nudge='The lane, and home.')],
}
def view(id_, name, objs, at, **kw):
    return {'id': id_, 'name': name, 'background_key': id_, 'background_file': painting(id_),
            'objects': [o['id'] for o in objs], 'character': {'x': at[0], 'y': at[1], 'facing': at[2], 'sprite_set': 'idle'},
            'walk_area': floor(id_), 'hints': HINTS[id_], **kw}

adventure = {
    'schema_version': '1.0',
    'metadata': {**{
        "id": "the-tinker-and-the-stolen-tick",
        "title": "The Tinker and the Stolen Tick",
        "description": "The Tinker and the Stolen Tick: a one-room adventure, freshly scaffolded. Replace this with the pitch.",
        "tagline": "A locked house, and two keys somewhere in it.",
        "difficulty": "easy",
        "estimated_minutes": 15,
        "difficulty_rating": 3,
        "play_time": "10-20 min",
        "tags": [
            "theme: mystery",
            "style: pixel art",
            "feature: narrated opening"
        ],
        "version": "0.1",
        "status": "under_construction",
        "status_note": "Just started: one room, stand-in art.",
        "lint": {
            "locale": "en-GB"
        },
        "generated_by": "scripts/build_adventure.py",
        "audience": "all",
        "rooms": 4,
        "credits": "Stand-in art, sounds, music and voices made by code for this game (tools/advkit, tools/sfx.py, tools/chiptune.py), replaced as the real ones arrive."
    },
                 **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {})},
    'setting': {**{
        "initial_view": "room",
        "ambient_text": "A small, quiet room. The door is shut.",
        "room_style": {
            "background_color": "#1c1a24",
            "wall_color": "#2c2838",
            "floor_color": "#3a2e22"
        },
        "fallbacks": {
            "look": [
                "Nothing new there.",
                "I look again. Still nothing."
            ],
            "hand": [
                "I give it a try. Nothing happens.",
                "It won't do anything for me."
            ],
            "talk": [
                "No answer. I didn't really expect one."
            ],
            "move": [
                "That's not a way out."
            ],
            "use_item": [
                "That doesn't do anything here.",
                "No, that does nothing."
            ],
            "combine": [
                "Those two don't go together."
            ],
            "empty": {
                "look": [
                    "Bare wall."
                ],
                "hand": [
                    "Nothing there to grab."
                ],
                "talk": [
                    "Hello? No. Nobody there."
                ]
            },
            "self": {
                "look": [
                    "That's me. Still here."
                ],
                "hand": [
                    "I pat my pockets. All present."
                ],
                "talk": [
                    "Talking to myself again. At least I listen."
                ]
            }
        }
    }, 'max_score': 20,
                'pixel_art': PIXEL,
                'intro_scenes': INTRO,
                'wake': {'hold_seconds': 0.3, 'fade_seconds': 1.2},
                'hover_names': True,   # the lit cursor and the thing's name (on by default; the house keeps it on)
                'saves': True,         # Save, Restore and Continue (on by default)
                'secrets': SECRETS,
                'look_range': 220,     # small details make him walk closer to look (ADVENTURE_SCHEMA → Look range)
                **({'sounds': SOUNDS} if SOUNDS else {}),
                **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
                **({'music': 'audio/music_room.mp3', 'music_volume': 0.3} if have('audio/music_room.mp3') else {})},
    'views': [
        view('room', 'The Study', study + idle['room'], (480, 640, 'down'),
             ambient_lighting={'flicker': False, 'lights': [light(0.16, 0.27, 0.22, [150, 180, 255], 0.35, 0.2, 0.2, 0)]}),
        view('hall', 'The Hall', hall + idle['hall'], (140, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.95, 0.55, 0.25, [255, 240, 200], 0.3, 0.2, 0.15, 0)]}),
        view('garden', 'The Garden', garden + idle['garden'], (130, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.3, 0.1, 0.4, [255, 236, 180], 0.3, 0.15, 0.12, 0)]}),
        view('gate', 'The Gate', gate + idle['gate'], (130, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.5, 0.35, 0.3, [255, 236, 180], 0.3, 0.15, 0.12, 0)]}),
    ],
    'items': items,
    'combinations': [],
    'objects': objects,
    'character': character,
    'phases': [{'id': 'start', 'name': 'The house', 'on_enter': [opening]}],
}

# A password a player is shown on reaching the hall, which starts a fresh game there (ADVENTURE_SCHEMA → Passwords):
# its state is the route's own, replayed through the engine (never a hand-typed list), so it can't drift.
ROUTE = json.load(open(os.path.join(HERE, 'playthrough', 'route.json'), encoding='utf-8'))
TO_HALL = ROUTE[:next(i for i, s in enumerate(ROUTE) if s.get('do') == 'note' and s.get('text') == 'The hall')]
adventure['setting']['passwords'] = [password_from_route(adventure, TO_HALL, 'hall', 'Into the hall', 'HALLWAY',
                                                         reveal_when=[door_open])]

if __name__ == '__main__':
    check_runbook_lines()      # the voice steps ask for the words the game says
    check_score(adventure)      # max_score is exactly the points on offer
    check_views(adventure)      # every object is in exactly one view
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice')))
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(adventure['views'])} views, {len(objects)} objects, {len(items)} items; "
          f"walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps ({PACE['seconds_across']} s across)")
