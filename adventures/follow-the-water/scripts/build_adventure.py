#!/usr/bin/env python3
"""Follow the Water: the generator. adventure.json is written from this file and nothing else (edit here, never the
JSON; `make.py check --strict` fails on drift).

    python3 adventures/follow-the-water/scripts/build_adventure.py [out.json]

March 1953. Nell Ferris, a mail pilot, has put her Piper Super Cub into the canopy of a valley in the Maya Mountains.
Fifteen screens of jungle (nine on the way, six off it for the view, the danger and the optional crossing): she makes fire, boils water in green bamboo, gets her signal
mirror back from a capuchin, crosses a gully on a liana hand line, makes a fatwood torch, follows the stream through
a cave and signals a launch from the gravel bar of the river. Two meters (Water and Energy) wear down as she travels;
running dry is a collapse she wakes from once; the second time it kills. Water is a lesson: once she drinks water she
boiled herself it is solved and leaves the screen; Energy stays, and most places have food she can name. The jungle
has fair deaths, each warned first (a slick lip, raw water, the gully, dead air, the river, a fer-de-lance, the
berries, jumbie beads, white mushrooms, a loose stair, a crocodile). design.md has the plan and the real technique behind each
puzzle.

Reads: sprites/*.json (build_sprites.py), backgrounds/floor_masks/*.png (build_floors.py), audio/ (make_audio.py),
audio/voice/voices.json (recorded takes, by exact text), scripts/lines.py.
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
import json, re
import numpy as np
from PIL import Image
from advkit.adventure import *
from advkit.adventure import NAV_COLOR
from advkit import adventure as kit
from advkit import voice as voicekit, floors, walk, anchors
from lines import (OPENING, SMOKE_LINE, LAUNCH_LINE, FLASH_LINE, BOATMAN_LINE, WIN_LINE, WIN_NARRATOR, STANDIN_DIR, VOICE_PLAN)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}


def have(rel):
    return os.path.exists(os.path.join(SCN, rel))


def SFX(name):
    rel = f'audio/{name}.mp3'
    return [SOUND(rel)] if have(rel) else []


def NV(clip, text):
    """The platform narrator's take for a line (David): by exact text in voices.json, else audio/voice/<clip>.mp3."""
    if text in VOICES:
        return VOICES[text]
    rel = f'audio/voice/{clip}.mp3'
    return rel if have(rel) else None


_DIE = DIE
def DIE(title, reason, **kw):
    """A death card, read by the platform narrator (David) when his take is in: audio/voice/death_<title slug>.mp3,
    recorded for this exact reason (a reworded reason loses it: re-record under the same name)."""
    slug = re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')
    v = NV(f'death_{slug}', reason) if 'voice' not in kw else None
    return _DIE(title, reason, **({'voice': v} if v else {}), **kw)


def V(clip, text):
    if text in VOICES:
        return VOICES[text]
    rel = f'{STANDIN_DIR}/{clip}.mp3'
    return rel if have(rel) else None


def SAY(text, clip=None, lock=False, **kw):
    v = V(clip, text) if clip else None
    d = M(text, voice=v, **kw) if v else M(text, **kw)
    if lock:
        d['lock_input'] = True
    return d


def TITO(text):
    return M(text, speaker='tito')


# the people's mouths on their own lines (build_sprites.py drawn_mouth_overlay)
# round 19: two cells wide, dark over a lip (build_sprites.py TITO_LIPS)
TITO_MOUTH = {"file": "sprites/tito_mouth.png", "frame_width": 2, "frame_height": 2, "shapes": 3, "columns": 4,
              "anchor": [[27, 16], [27, 16], [27, 16], [22, 16]]}
# round 18 (the owner: her first lines under the wing are the first impression): her mouth on the seated pose and the
# get-up's first frame (build_sprites.py SIT_MOUTH)
SIT_MOUTH = {"file": "sprites/nell_sit_mouth.png", "frame_width": 2, "frame_height": 2, "shapes": 3, "columns": 1,
             "anchor": [[47, 45]]}
GETUP_MOUTH = {"file": "sprites/nell_getup_mouth.png", "frame_width": 2, "frame_height": 2, "shapes": 3, "columns": 3,
               "anchor": [[47, 45], [47, 45], [47, 45]]}
BOATMAN_MOUTH = {"file": "sprites/launch_look_mouth.png", "frame_width": 2, "frame_height": 1, "shapes": 2,
                 "columns": 1, "anchor": [[54, 19]]}


def S(name, **kw):
    return sheet(f'sprites/{name}.png', root=SCN, **kw)


def AT(name):
    """Where an art script drew a sprite: its sidecar's `anchor` (bottom-centre, 960x720), so a canvas laid over the
    painting (the bat's loop, the ants' file, the anole on the rim) lands where it was drawn."""
    x, y = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json'), encoding='utf-8'))['anchor']
    return round(x), round(y)


# the cave bat's loop at 10 fps (build_sprites.py bat_loop: frames 0-2 hang, 3-30 fly): off the lip a moment after
# she comes in, then asleep about twelve seconds (a wing let out, its head turned) before the next flight
BAT_SEQUENCE = [0] * 12 + list(range(3, 31)) + [0] * 40 + [1, 1, 1, 0, 0, 1, 1, 1] + [0] * 36 + [2] * 4 + [0] * 12


NELL = json.load(open(os.path.join(SCN, 'sprites', 'nell.json'), encoding='utf-8'))
STRIDE = NELL['stride_px'] * json.load(open(os.path.join(SCN, 'sprites', 'nell_walk.json')))['scale']   # sheet px x the set's scale
PACE = walk.numbers(STRIDE, columns=4, seconds_across=7.0)
STEPS = [f'audio/steps/leaf_step_{i}.mp3' for i in range(1, 7)]
# footsteps by floor (round 14, the Director and Polish Lead: leaf litter on the river's gravel, the pool's sand and
# the ruin's paving): each of these views plays its own set (walk_area.footsteps; make_steps.py makes them), the
# rest the leaf litter (character.footsteps)
FLOOR_STEPS = {'river': 'gravel', 'pool': 'sand', 'ruin': 'stone', 'cave': 'stone', 'aguada_hill': 'stone',
               'falls': 'stone'}   # round 15: the falls' bare wet rock ledge, from the trail to the lip


def floor_steps(kind):
    files = [f'audio/steps/{kind}_step_{i}.mp3' for i in range(1, 7)]
    return {'sounds': files, 'volume': 0.35} if all(have(f) for f in files) else None
HANDS = NELL['hands']          # her right hand on every idle, walk and talk frame (build_sprites.py): the torch's grip
# polish round 1: the machete in its scabbard on her left hip once she has it (build_machete.py: the pictures, and
# a `hip` point on every frame of her idle, walk, talk and torch carry sets, and (polish round 8) of her three-quarter
# pose sets, read as facing us (`wear_facing`, HIP_POSES); a side-on pose or a chop has none, so it isn't drawn)
MACHETE = json.load(open(os.path.join(SCN, 'scripts', 'machete_worn.json')))
HIP = MACHETE['hip']
IDLE = S('nell_idle', talk='talk', anchors={'hand': HANDS['nell_idle'], 'hip': HIP['idle']})


KNEEL_WORN = ('kneel', 'crouch')    # build_machete.py KNEEL_SETS: the wearable's own `poses.kneel` picture


def HIP_POSE(name, st):
    """A pose set with the scabbard on her hip (build_machete.py POSES): its hip points, its rows read as facing us."""
    if name not in HIP or name in ('idle', 'walk', 'talk', 'idle_torch', 'walk_torch'):
        return st
    if name in KNEEL_WORN:     # polish round 9: side-on kneeling or half crouched, the scabbard at her belt's back
        return {**st, 'anchors': {**st.get('anchors', {}), 'hip': HIP[name]}, 'wear_pose': 'kneel'}
    return {**st, 'anchors': {**st.get('anchors', {}), 'hip': HIP[name]}, 'wear_facing': 'down'}
# the deaths' own sets (owner, Dec 19 2026: "those little one-off animations are what give these games their charm"):
# eating something bad, sickening, slipping, tumbling, sliding, lying where she landed, pulled under by the river or
# the mud, the snake's strike, the torch dying in bad air, and a vulture for the second dry-out
DEATH_SETS = ('poisoned', 'sicken', 'slip', 'tumbling', 'tumble_over', 'slide', 'landed', 'swept', 'mired', 'bitten', 'dead_air',
              'dry_out')


def ANIM(name):
    """Seconds a hero set takes to play once (its frames at its frame rate; build_sprites.py wrote them)."""
    d = json.load(open(os.path.join(SCN, 'sprites', f'nell_{name}.json')))
    return round(d['columns'] / max(1, d['frame_rate']), 2)


character = {
    'name': 'Nell',
    'sprite_sets': {
        'idle': IDLE,
        'walk': S('nell_walk', frame_rate=PACE['frame_rate'], walk_stride=STRIDE,
                  anchors={'hand': HANDS['nell_walk'], 'hip': HIP['walk']}),
        'talk': S('nell_talk', anchors={'hand': HANDS['nell_talk'], 'hip': HIP['talk']}),
        # round 19: carrying the torch, side-on the near forearm up and forward, the torch held up ahead of her
        # (build_sprites.py carry_upper; the torch's wearable `sprite_sets`)
        'idle_torch': S('nell_idle_torch', talk='talk', anchors={'hand': HANDS['nell_idle_torch'],
                                                                  'hip': HIP['idle_torch']}),
        'walk_torch': S('nell_walk_torch', frame_rate=PACE['frame_rate'], walk_stride=STRIDE,
                        anchors={'hand': HANDS['nell_walk_torch'], 'hip': HIP['walk_torch']}),
        # the gully crossing's beats (build_gully.py): down the near bank on the line, the wade, the far bank's
        # roots (and the near bank back up on the line), over the lip, a wipe of the brow
        **{n: S(f'nell_{n}') for n in ('descend', 'ford', 'climb', 'climb_line', 'haul', 'kneel_line', 'brow')},
        'collapse': S('nell_collapse'),          # the faint, played where she stands (FALL below); held under a death card
        'croc_attack': S('nell_croc_attack'),    # the reservoir's crocodile bursting out beside her (CROC_DEATH below)
        **{n: S(f'nell_{n}') for n in DEATH_SETS},   # every death its own moment (build_sprites.py; DEATH below)
        'sit': {**S('nell_sit'), 'talk_overlay': SIT_MOUTH},   # the opening: sitting against the Cub, getting her breath
        'getup': {**S('nell_getup'), 'talk_overlay': GETUP_MOUTH},   # ... then onto her knees and up, a hand to her head (GET_UP below)
        'wave': HIP_POSE('wave', S('nell_wave')),   # the finale: her arm up, waving to the boatman (FLASH below)
        # her gestures for the deeds she describes, played on her where she stands so she isn't turned to the camera
        # to tell them (owner, Dec 21 2026; build_reactions.py: drawn from her pose sheets in whole pixels)
        **{n: HIP_POSE(n, S(f'nell_{n}')) for n in ('reach', 'hand_out', 'kneel', 'eat', 'flinch', 'clap', 'recoil')},
        **{n: HIP_POSE(n, S(f'nell_{n}_r', directions=['right'])) for n in ('chop_up', 'chop_down', 'mirror', 'torch', 'drink')},
        # Dec 24 2026 (the owner: the kneel and reach popped straight from standing): the in-betweens, a half crouch
        # and an arm half up (build_sprites.py, one Gemini sheet), played into and out of them by ease_poses below
        **{n: HIP_POSE(n, S(f'nell_{n}_r', directions=['right'])) for n in ('crouch', 'reach_half')},
    },
    'frame_width': IDLE['frame_width'], 'frame_height': IDLE['frame_height'], 'scale': IDLE['scale'],
    'shadow': {'width': 50, 'height': 9, 'color': 'rgba(18,24,14,0.7)', 'opacity': 0.7, 'offset_y': -2},
    'walk_speed': PACE['walk_speed'],
    'walk_in': True,                # she walks in from the edge she came through (owner, Dec 17 2026)
    'lip_sync': 'always',
    'talk_facing': 'camera',
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── state ────────────────────────────────────────────────────────────────────────────────────────────────────────
pit_bare, pit_laid, pit_lit = ST('fire_pit', 'bare'), ST('fire_pit', 'laid'), ST('fire_pit', 'lit')
drift_bare, drift_laid, drift_lit = ST('driftwood', 'bare'), ST('driftwood', 'laid'), ST('driftwood', 'lit')
monkey_has_mirror = ST('capuchin', 'mirror')
ANY_TUBE = ANY(HAS('bamboo_tube'), HAS('tube_creek'), HAS('tube_boiled'))
NO_TUBE = [NHAS('bamboo_tube'), NHAS('tube_creek'), NHAS('tube_boiled')]
GLOW = {'color': [255, 170, 70], 'radius': 10, 'period': 1.4, 'brightness': 1.35, 'low': 0.45}
TIRED = 'energy'


def ENERGY(n=-1):
    return {'type': 'meter_add', 'meter': 'energy', 'amount': n}


def WATER(n):
    return {'type': 'meter_add', 'meter': 'water', 'amount': n}


def FULL(meter):
    return {'type': 'meter_set', 'meter': meter, 'value': 'max'}


# deaths (owner, Dec 17 2026: King's Quest V danger, fair): each hazard is seen or said first, the first careless try
# only warns (it sets a flag), the second kills. The card ends with what to do instead. Unvoiced lines.
DEATH_SOUND = {'sound': 'audio/death.mp3'} if have('audio/death.mp3') else {}


def COME_TO(then=(), words=()):
    """A collapse she comes round from (round 18, the owner: "she needs to be in that position she was at the plane
    crash ... like when she gets up from that"): she crumples where she stands, the screen goes black on her lying
    there, comes back up on her sitting propped on the ground with a hand to her head (the opening's `sit`), and she
    gets up as she does at the crash (`getup`); all her own sets, drawn at her spot, facing and depth. `words` are said
    as the sit shows (her seated mouth moves on them, SIT_MOUTH, and she goes on talking as she gets up); `then` once
    she stands."""
    return {'type': 'play_pose', 'steps': [
        {'sprite_set': 'collapse', 'seconds': 3.4, 'at_frame': 6,
         'effects': [CUE('fade_to_black', seconds=0.8, hold=1.6, fade_back=1.4)]},   # black from 2.8 s to 4.4 s
        {'sprite_set': 'sit', 'seconds': 3.0, **({'effects': list(words)} if words else {})},   # swapped in the dark
        {'sprite_set': 'getup', 'seconds': 1.7}],
        'then': [{'type': 'set_character', 'sprite_set': 'idle'}, *then]}


def FALL(seconds, sprite_set='collapse', then=(), **step):
    """She crumples where she stands (play_pose with her own `collapse` set, ADVENTURE_SCHEMA → A pose on the hero where
    he stands): down in four frames and held for `seconds`; a game_over in `then` keeps her down under the card."""
    st = {'sprite_set': sprite_set, 'seconds': seconds, **step}
    return {'type': 'play_pose', 'steps': [st], **({'then': list(then)} if then else {})}


def DEATH(line, title, reason, cue='red_pulse', gone=None, fall=False, sets=None, facing=None, go=None,
          then_go=None, via=None, after=(), fade=None, instead=None, at_voice=None, lead=(), quick=False, mid=None,
          going=()):
    """gone=[(x, y), ...]: she walks off along it and out of sight (over the lip, into the gully or the river).
    fall=True: she crumples where she stands as she says it, and stays down under the card.
    sets=[(set, seconds or None), ...]: her own death moment (owner, Dec 19 2026), played where she stands, each set
    at least as long as it takes to play; the card comes in its `then`, so she stays on the last frame under it.
    go=[...]: she walks there first (from wherever she is); via=(path, seconds, set): then she is carried along a path
    drawn with that set before the sets play (down the gully's mud); then_go=(path, seconds, set[, fade_out]): after the
    sets she is carried along a path drawn with that set and gone (over the falls), fading over its last fade_out s;
    going: effects run as that carry starts (the falls: the lip's plants stop drawing over her). after: effects as the card comes.
    mid=(seconds, effects): with at_voice, effects played that far into her voiced line, before the moment (the falls'
    half crouch on "edge out", held to the slip).
    quick=True: the last set plays its own length, not stretched to the line's reading time, and starts late enough in
    her voiced line that she goes under as it ends: a moment that ends with her gone, where the wait for the line's end
    was an empty bank (polish round 5)"""
    off = [TRAVERSE(gone, 1.4, 'walk', from_here=True, hide_at_end=True)] if gone else []
    wait = max(2.6, round(len(line) / 16, 1))
    card = [*after, DIE(title, reason, **DEATH_SOUND)]
    if sets:
        steps = []
        for n, (name, secs) in enumerate(sets):
            st = {'sprite_set': name, 'seconds': secs or ANIM(name) + 0.6}
            if n == len(sets) - 1 and not then_go and not quick:
                st['seconds'] = max(st['seconds'], wait)
            if n == len(sets) - 1 and quick and not secs:
                st['seconds'] = round(ANIM(name) + 0.2, 2)   # polish round 6: the card holds her last frame, not the set
            if fade and n == fade[0]:
                st['effects'] = [CUE('fade_to_black', seconds=fade[1], hold=fade[2], fade_back=fade[3])]
            steps.append(st)
        if then_go:
            path, secs, sset, *fo = then_go
            card = [*going, TRAVERSE(path, secs, sset, hide_at_end=True, **({'fade_out': fo[0]} if fo else {}), then=card)]
        pose = {'type': 'play_pose', 'steps': steps, 'then': card, **({'facing': facing} if facing else {}),
                **({'instead_of': list(instead)} if instead else {})}
        if via:
            pose = TRAVERSE(via[0], via[1], via[2], then=[pose])
        if quick and at_voice is None and V('death', line):
            # ... and the moment is played late in her line, so she goes under as she finishes saying it and the card
            # follows (the card waits for the voice: played at once, the bank stood empty for 4-5 s); her walk to the
            # edge still starts with the line
            moment = sum(st['seconds'] for st in steps) + (via[1] if via else 0)
            # polish round 6: the card now follows a voiced last line a beat after its voice (captionTime.ts
            # endCardDue), so the moment ends 0.3 s before the voice does, not a second: her last frame (a hand above
            # the mud, a head in the river) holds about a second before the card, not two
            at_voice = max(1.4 if go else 0.0, round(voicekit.seconds(V("death", line), SCN) - moment - 0.3, 2))
            if go:
                lead = (*lead, TRAVERSE(go, None, 'walk', from_here=True, **({'facing': facing} if facing else {})))
                go = None
        if go:
            pose = TRAVERSE(go, None, 'walk', from_here=True,
                            **({'facing': facing} if facing else {}), then=[pose])
        if at_voice is not None:
            beats = [BEAT(SAY(line, lock=True), *lead)]
            if mid:
                beats.append(BEAT(*mid[1], at_voice=mid[0]))
            return SEQ(*beats, BEAT(CUE(cue, seconds=1.2), pose, at_voice=at_voice), in_view=False)
        return SEQ(BEAT(SAY(line, lock=True), CUE(cue, seconds=1.2), pose), in_view=False)
    if fall:
        return SEQ(BEAT(SAY(line, lock=True), CUE(cue, seconds=1.2), FALL(wait, then=card)), in_view=False)
    return SEQ(BEAT(SAY(line, lock=True), *off, CUE(cue, seconds=1.2)),
               BEAT(*card, wait=wait), in_view=False)


def WARNED(flag, warn, death, verbs=('hand',), when=(), death_kw=None):
    """The first try warns (sets `flag`), the second dies: one pair of interactions per verb (`death_kw`: extra keys
    on the dying interaction, e.g. in_place when the death walks her itself)."""
    out = []
    for verb in verbs:
        out += [I(verb, [SF(flag), *warn], [*when, NF(flag)]), I(verb, death, [*when, F(flag)], **(death_kw or {}))]
    return out


RAW_DEATH = DEATH("I drink it anyway, cold and sweet, all of it. It tastes of nothing at all.", "Clear as Gin",
                  "Three days later came the fever, then the cramps, and the forest got a pilot instead of the mail. "
                  "Creek water gets boiled: a green bamboo pot, and the fire at the crash.",
                  sets=[('sicken', None)])


# Pruitt's lessons (bonus points, setting.max_bonus): twelve real tricks off the path, each said once (two on the terrace across the reservoir)
def LESSON(text, id):
    return [SCORE(id, 1, bonus=True), SAY(text)]


EXIT_LOOKS = {
    'hill_down': "The old stair going back down to the reservoir, and the wall blocks along the water.",
    'to_creek': "A muddy path, and the sound of running water at the end of it.",
    'to_fig': "A path toward a fig tree taller than anything else around.",
    'to_trail': "A game trail climbing uphill. Something walks it often enough to have worn steps in the clay.",
    'creek_to_falls': "The path follows the creek downstream, toward a roar.",
    'creek_to_crash': "Back toward the Cub.",
    'falls_to_creek': "The path back upstream along the creek.",
    'fig_to_crash': "Back toward the Cub.",
    'trail_to_crash': "The trail back down to the crash.",
    'ridge_to_cave': "A path dropping off the far side of the ridge, toward a cliff.",
    'ridge_to_trail': "Back to my hand line over the gully.",
    'cave_to_ridge': "The path back up to the ridge.",
    # the five side views (Dec 18 2026)
    'crash_to_swath': "The lane my wing tore through the trees, coming in. Daylight at the end of it.",
    'crash_lane_tops': "The lane my wing tore through the trees, coming in. Daylight at the end of it.",
    'creek_to_pool': "A side stream comes down behind the bamboo, clear as air. Somewhere up there it starts.",
    'fig_to_ruin': "A path going on east past the fig, between stones too square to be rocks.",
    'trail_to_chicle': "A path behind his shelter, and trees slashed in zigzags along it.",
    'pool_to_creek': "The path back down beside the stream, to the creek.",
    'swath_to_crash': "Back up the lane to the Cub.",
    'chicle_to_trail': "Back to the old man's camp.",
    'ruin_to_fig': "Back west to the fig.",
    'ruin_to_aguada': "The path goes on east, downhill, toward a smell of still water.",
    'aguada_to_ruin': "Back to the temple mound.",
}
# an exit's Look once she knows his name (round 10: the grove's way back still said "the old man" after he'd told her)
EXIT_LOOKS_MET = {
    'chicle_to_trail': "Back to Don Tito's camp.",
}


def exit_obj(id, name, desc, box, walk_to, then, when_blocked=None, first=None, arrow=None):
    """A way out: Move (and Hand) walks there; `when_blocked` = [(conditions, line)] said instead while they hold;
    `first` = (flag, effects): the first time through, the flag is set and the effects (lines) follow the room change,
    a first line said on the way that the soft-lock search folds. `arrow` = the exit pill's `exit_arrow` where the box's
    own place would point it wrong (exitHint.ts: the ridge's path drops off the cliff to the left)."""
    acts = ([I('look', SAY(EXIT_LOOKS_MET[id]), [F('met_tito')])] if id in EXIT_LOOKS_MET else []) + \
        [I('look', SAY(EXIT_LOOKS[id]))]
    for cond, line in (when_blocked or []):
        acts += [I('move', SAY(line), cond), I('hand', SAY(line), cond)]
    if first:
        flag, effects = first
        then = [*then, IF([NF(flag)], [SF(flag), *effects])]
    acts += [I('move', then), I('hand', then)]
    return obj(id, name, desc, *box, acts, walk_to=walk_to, color=NAV_COLOR, **({'exit_arrow': arrow} if arrow else {}))


def with_talk(o, line):
    """`o` with its own Talk line (first-room panel round 4: a way out answered Talk from the scenery pool)."""
    o['interactions'].append(I('talk', SAY(line)))
    return o


def top_lines(o, **extra):
    """Every line this thing says at the top of the picture (message.position): the fallen tops lie at the foot of the
    crash room, where a bottom subtitle box would cover the thing being talked about (round 10, Polish Lead)."""
    def walk(n):
        if isinstance(n, dict):
            if n.get('type') == 'message':
                n['position'] = 'top'
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(o.get('interactions'))
    o.update(extra)
    return o


# ── the forest's small life (round 12, the World Builder: "the same butterflies in fourteen rooms, and nothing small
# answers a click"): every creature answers Look, Hand and Talk in its own words, in place (she doesn't walk up a tree
# to it), and most go off when she reaches for them. Round 15 (the Builder): the going is the engine's object `leave`
# (ADVENTURE_SCHEMA → Coming and going), drawn out of the picture and back where it was the next time she comes in, with
# nothing in the game's state, and the ruin's coatis walk in with `enter`; so they add no state to the proof at all. Only
# the agouti keeps the effects (the zapote's Hand sends it off too: ON_ENTER below puts it back). Each one has a job: a
# clue (the toucan's and the howlers' water, the kingfisher's falls), a joke, a vista or a warning (the vulture). Their words are captions until a voice batch (voice_pending: hero).
ON_ENTER = {}


def creature(id, name, desc, kind, at, look, hand, talk, flee=None, fly=None, hit=26, size=(30, 30), hide=True, fx=(),
             stateless=True, enter=None, group=None, **spr):
    """advkit.adventure.creature with this game's sheets: `kind` and `fly` name sheets in sprites/ (the resting one
    clickable with a `hit_min` pad, the runner pass-through), and the reservoir's hill creatures live in aguada_hill.
    stateless (the default): its going is the object's `leave` and its coming `enter`, no state; stateless=False: the
    old effects with ON_ENTER (the agouti). group= a pair's ids: a Hand on one sends both (`leave.with`). `spr` passes on to the resting sheet (flip=True, sequence=[...], ...)."""
    flip = {'flip': True} if spr.get('flip') else {}
    return kit.creature(id, name, desc, at, look, hand, talk, S(kind, pass_through=False, hit_min=hit, **spr),
                        on_enter=None if stateless else ON_ENTER, room='aguada_hill' if id.startswith('aguada_hill') else None,
                        flee=flee, fly=S(fly, pass_through=True, **flip) if fly else None, size=size, hide=hide, fx=fx,
                        stateless=stateless, enter=enter, group=group)


def flutter(at, up=-1):
    """A butterfly's way off: up and away out of the top of the picture, zigzagging."""
    x, y = at
    return ([(x + 30 * up, y - 60), (x - 10 * up, y - 130), (x + 50 * up, y - 220), (x + 40 * up, -40)], 2.2,
            'right' if up > 0 else 'left')


def hop(at, dx=-40):
    """A frog's way off: two hops into the leaves."""
    x, y = at
    return ([(x + dx / 2, y - 14), (x + dx, y + 4)], 0.5, 'right' if dx > 0 else 'left')


MORPHO = ('morpho', 'Blue morpho', 'A big blue butterfly.')
SULPHUR = ('sulphur', 'Yellow butterfly', 'A yellow butterfly.')
FROG = ('frog', 'Tree frog', 'A little red-eyed tree frog.')


def butterfly(room, kind, at, look, hand, talk, up=-1, hide=True):
    k, name, desc = kind
    return creature(f'{room}_{k}', name, desc, k, at, look, hand, talk, flee=flutter(at, up), size=(24, 16), hide=hide)


def frog(room, at, look, hand, talk, dx=-40, stay=False, way=None):
    """stay=True: it doesn't hop off but peeps (the reservoir: a hidden frog would be proof state, and it won't go near
    the water). way=[(x, y), ...]: its hops off, ending in the water or the leaves its Hand line names, where it fades
    in a blink (Dec 22 2026, the owner: creatures "evaporate up on the wall"; a frog never vanishes on bare rock)."""
    flee = None if stay else (way, 0.6, 'right' if way[-1][0] > at[0] else 'left') if way else hop(at, dx)
    objs = creature(f'{room}_frog', FROG[1], FROG[2], 'frog', at, look, hand, talk,
                    flee=flee, size=(20, 14), fx=SFX('frog_peep') if stay else ())
    return [{**o, 'leave': {**o['leave'], 'fade_out': 0.15}} if way and o.get('leave') else o for o in objs]


def pose_prop(id, name, at, set_name, side='r'):
    return prop(id, name, *at, S(f'nell_{set_name}_{side}', pass_through=True), visible=False)


# ── the hero herself (character.object_id): eat and drink by using the thing on her ────────────────────────────────
# Water is a lesson, then a milestone (owner, Dec 19 2026: "once they figure out how to do it ... it doesn't become a
# chore"): the first drink of water she boiled herself sets water_solved, said once, and the Water meter stops draining
# and leaves the screen (its active_when and visible_when). Energy stays a meter for good.
WATER_SOLVED = [SF('water_solved'), FULL('water')]
DRINK_NUDGE = "I'm thirsty. I should drink before I walk."   # recorded; the hint's nudge and the first boil's end
EAT_NUDGE = "I'm worn out. I need to eat something."         # recorded; the hint's nudge and the energy_low event


def DRINK_POSE(deeds, words):
    """Polish round 7 (the Polish Lead: the first boiled drink, the moment the Water meter leaves the screen, was told
    at idle): the tube tipped up to her mouth where she stands (her `drink` set, the pose sheet's own green cup), the
    water gone and the meter full as she swallows (the held second half), then her line once the tube is down."""
    return [{'type': 'play_pose', 'steps': [{'sprite_set': 'drink', 'seconds': 0.7},
                                            {'sprite_set': 'drink', 'seconds': 0.9, 'effects': deeds}],
             'then': words}]


DRINK_FIRST = DRINK_POSE([REM('tube_boiled'), ADD('bamboo_tube'), *WATER_SOLVED],
                         [SAY("Boiled, cooled, and the best water I've ever had. Creek, fire, green bamboo: I can make "
                              "safe water now, wherever I am. That's one thing I can stop worrying about.")])
DRINK = DRINK_POSE([REM('tube_boiled'), ADD('bamboo_tube'), FULL('water')],
                   [SAY("Boiled, cooled, and the best water I've ever had. The tube's empty again, and still good for "
                        "another.")])
nell = obj('nell', 'Nell', 'Me.', 0, 0, 1, 1, [
    I('look', SAY("Scraped, sunburned, all my fingers and toes. The Cub came off worse.")),
    I('hand', SAY("Nothing broken. I checked twice.")),
    I('talk', SAY("Talking to myself already. Pruitt said that's fine, as long as I keep listening.")),
    U('tube_boiled', DRINK_FIRST, [NF('water_solved')]),
    U('tube_boiled', DRINK),
    U('tube_creek', [SF('raw_warned'),
                     SAY("I've got it to my lips before I stop. Not raw. Giardia, leptospirosis, and whatever died "
                         "upstream. It gets boiled first.")], [NF('raw_warned')]),
    U('tube_creek', RAW_DEATH),
    U('bamboo_tube', SAY("It's empty. Creek water first, then a fire.")),
    U('bananas', [REM('bananas'), FULL('energy'),
                  SAY("Small, sweet, a little starchy. Wild bananas: the one thing in here I know is safe to eat.")]),
    U('lighter', SAY("Out of fuel. The wheel still sparks, which is something.")),
    U('machete', SAY("I'll keep it for the forest.")),
], color='transparent', label='', walk_to=False, look_range=False)

# ── the crash (the hub): left to the creek, right to the fig, up to the trail ───────────────────────────────────────
CRASH_START = (470, 560)
# the opening (owner, Dec 17 2026: she used to pop in standing mid-frame): she sits under the Cub's wing, propped on one
# arm by the broken propeller, says her opening lines there, gets up and walks out to the middle to face us. The
# intro's last scene shows her sitting on the same spot, so the cut into the game changes nothing on screen.
SIT_AT = (400, 565)
CENTRE_AT = (480, 588)
FIRE_SPOT = (575, 495)          # kneeling left of the ring, her hands on its stones
OCOTE_SMOKE_AT = (FIRE_SPOT[0] + 86, FIRE_SPOT[1] - 70)  # polish round 4: the lit ocote's flame top, from her spot
# a thing picked up off the ground (owner, Dec 22 2026: "the way she picks up the machete looks like shit": she stood
# a stride off and held her arm out at the plane, and the blade vanished as the pose began). She kneels where her
# hand lands on it: the hand point measured on her kneel sheet (advkit.anchors), the spot worked back from the thing
# (or the thing laid under her hand where the floor stops short), and it leaves the ground as her hand closes
_KNEEL_SHEET = os.path.join(SCN, 'sprites', 'nell_kneel.png')
KNEEL_HAND = anchors.grab_offset(anchors.hand_point(_KNEEL_SHEET), *Image.open(_KNEEL_SHEET).size)


def KNEEL_SPOT(grab, facing='left'):
    """Where she kneels, facing `facing`, so her hand is on `grab` (960x720)."""
    return (*anchors.reach_spot(grab, KNEEL_HAND, facing), facing)


def GRAB(spot):
    """Where her hand is when she kneels at `spot` (x, y, facing)."""
    x, y, facing = spot
    dx, dy = KNEEL_HAND
    return (x - dx if facing == 'left' else x + dx, y + dy)


# the machete IN the open tin (round 18, the owner: "the machete's not even in that box"; it lay level on the far rim,
# outside it): tilted down into the opening, the blade inside its walls, the grip up over the far-right rim on the dirt
# by the corner (build_sprites.py machete_in_tin). She kneels on the dirt right of the tin (the floor runs down to the
# ferns' tops there) and her hand closes on the grip: the sheet is drawn grip-left and laid flipped; the grip's middle
# is 33 units right of the sheet's bottom-centre and 49 up (47x27 game pixels, grip middle at column 40, row 8.5)
# round 19: the sheet is 37 rows tall (its tip down on the tin's floor, build_sprites.py MACHETE_SHEAR 0.62), so the
# grip is 76 units over the sheet's foot (was 49 on 27 rows); its top-left must be where build_sprites.py cut it
# against the tin's rim (TIN_AT)
# round 20 (the panel: the grip stood out over the rim on the dirt, no shadow under it): the whole machete lies in
# the opening now, the grip in its back-right just inside the far rim (build_sprites.py TIN_AT, the laid sheet's
# top-left on the painting). She kneels at the floor's corner right of the tin, (454, 617), her hand three game pixels
# over the grip as it closes.
MACHETE_SPOT = (454, 617, 'left')
LANE_SPOT = (548, 636, 'right')    # the chop at the fallen tops (round 20: was (578, 668), in the lane, the pile to her hips;
# round 21: (544, 600) left the stroke in the air over the tangle's corner: she stands at its back-left edge, her front
# boot in its leaves; Dec 27 2026: the strike is drawn down into the tops, build_sprites.py draw_machete)
# round 21 (the designer: the room faded before she walked the lane she had cut): the way down to the swath is taken
# from the lane's head, and she walks it, down between the cut logs and out at the frame's foot, before the room changes
LANE_HEAD = (600, 640, 'down')
# Dec 27 2026 (the owner: "the machete on the brush blocking the swath - animation looks weird"): each stroke is a
# swing (CHOP_SMEAR, build_sprites.py draw_machete), and where the blade bites the tops answer: they shake (their
# sheet's frames 1 and 2, build_sprites.py sway) and a burst of leaf scraps flies up off the blade's tip and fades.
# The tip on the strike frame is 39 game pixels right of her feet and 7 up (her fist leant to (80, 50.5) on chop_down's
# 106x84 frame, a 29-pixel blade at 66 degrees), from her stand spot on the floor's edge, (548, 608): (548 + 78,
# 608 - 19), the leaves' top row; the scraps burst from there (their feet 12 rows under their middle).
LANE_TIP = (626, 589)
LANE_RUSTLE = {'type': 'play_animation', 'object': 'lane_brush', 'frames': [1, 0, 2, 0], 'fps': 10}
LANE_SCRAPS_AT = (LANE_TIP[0], LANE_TIP[1] + 32)
LANE_HIT = [{'type': 'play_animation', 'object': 'lane_brush', 'frames': [1, 2, 1, 0], 'fps': 14},
            {'type': 'play_animation', 'object': 'lane_scraps'},
            MOVE_OBJ('lane_scraps', [LANE_SCRAPS_AT, (LANE_SCRAPS_AT[0] + 12, LANE_SCRAPS_AT[1] - 44)], 0.5,
                     hide_at_end=True, fade_out=0.2)]
# round 22 (the panel: she faded with her head and shoulders still in the frame): she walks on until the whole figure is
# below the frame's foot, at the same pace, before the room changes
LANE_WALK = [TRAVERSE([(600, 640), (602, 672), (605, 704), (608, 760), (612, 960)], 5.2, 'walk', facing='down', hide_at_end=True,
                      then=[VIEW('swath', at=(490, 548))])]
TIN_AT = (156, 220)
_mt = json.load(open(os.path.join(SCN, 'sprites', 'machete_tin.json')))
MACHETE_AT = (round((TIN_AT[0] + _mt['frame_width'] / 2) * 2), round((TIN_AT[1] + _mt['frame_height']) * 720 / 270), 94, 98)
assert (round(MACHETE_AT[0] / 2 - _mt['frame_width'] / 2),
        round(MACHETE_AT[1] * 270 / 720) - _mt['frame_height']) == TIN_AT, 'machete_tin moved off TIN_AT'
# into the fig from the crash: she comes in at the top of the trodden path, where it turns out of the sunlit gap, and
# walks down it to its foot, so the player sees her come in on it (a reviewer, Dec 22 2026: she stood beside it)
FIG_IN = [VIEW('fig', at=(70, 490), walk_in=False),
          TRAVERSE([(70, 490), (74, 520), (84, 548), (98, 566)], 2.2, 'walk', facing='right')]
ITEM_TIP = "Whatever I carry goes in my pockets: click an item, then the thing to use it on. Click it on me to eat or drink."
ITEM_TIP_TOUCH = "Tap an item, then the thing to use it on. Tap it on me to eat or drink."
RING_BARE_HAND = "Cold stones, and nothing in them yet. It wants tinder before it'll take a spark."
crash_objs = [
    obj('cub', 'The Cub', 'My Piper Super Cub, nose down in the ferns.', 85, 130, 385, 370, [
        I('look', SAY("N-1153, Flores to the coast with the mail. One wing's folded up like a newspaper and the prop's "
                      "in the dirt. She won't fly again, but she got me down alive."), [F('machete_taken')]),
        I('look', SAY("My Cub. One wing folded, the prop in the dirt. I got the machete and the survival tin out of "
                      "her before anything else; the machete's lying across the tin.")),
        I('hand', SAY("The radio's smashed and the fuel's gone into the ferns. There's nothing more in her I can use."),
          [F('machete_taken')]),
        I('hand', SAY("Nothing more in her I can use. My machete's over on the tin.")),
        I('talk', SAY("Thanks, old girl.")),
        # first-room panel round 2 (the machete's one catch-all said on four of eight tries here): her own answer
        U('machete', SAY("She's taken enough cuts for one day.")),
        U('lighter', SAY("The fuel's soaked into the ferns. A spark here and I'd lose the forest and the plane.")),
    # first-room round 4 (the Director and Polish Lead: at (340, 546) she stood side-on against the cockpit with the
    # wing at her head, cramped): a step down and right, in front of the cockpit's nose, clear of the strut and wing;
    # round 5 (the Director and Polish Lead: at 410 the bent prop blade ran behind her legs): further right
    ], walk_to=(440, 566, 'left')),
    # the box fitted to the painted stones (first-room panel, Dec 27 2026: it sat 20 units left of the ring)
    obj('fire_pit', 'Fire ring', 'A ring of stones on dry ground at the foot of the big tree.', 615, 435, 95, 57, [
        I('look', SAY("A ring of stones I set out on the dry ground under the big tree's roots, out of the drip. It "
                      "burns now. Nothing in the jungle smells as good."), [pit_lit]),
        I('look', SAY("Termite crumbs in the ring with splinters off the broken wing spar on top. All it needs now is a spark."),
          [pit_laid]),
        I('look', SAY("A ring of stones on dry ground, sheltered by the roots. Everything else in this forest is wet "
                      "through. What I need is tinder dry enough to take a spark.")),
        I('hand', SAY("Warm. I keep it fed with splinters off the spar."), [pit_lit]),
        I('hand', SAY("It's laid. Now a spark."), [pit_laid]),
        # first-room panel (Dec 27 2026): the line above was the ring's only other Hand, unconditioned, so the bare
        # ring said "It's laid" with nothing in it; the bare ring has its own line now
        I('hand', SAY(RING_BARE_HAND)),
        # first-room panel round 4 (Jan 2 2027, voiced): the ring's own Talk, not the scenery pool's "Hello? No. Nothing."
        I('talk', SAY("Stones don't talk. Give them a fire and they'll crackle at me all night.")),
        U('tinder', [REM('tinder'), SS('fire_pit', 'laid'),
                     SAY("I heap the termite crumbs in the ring and lay splinters from the broken wing spar over them. "
                         "Spruce, dry inside.")], [pit_bare]),
        U('tinder', SAY("There's tinder in the ring already."), [pit_laid]),
        U('lighter', [SS('fire_pit', 'lit'), SHOW('crash_fire'), SCORE('fire', 3), *SFX('fire_catch'),
                      SAY("I spin the wheel over the crumbs. Three sparks, a thread of smoke, and I blow on it like "
                          "Pruitt taught us. It takes. Fire!")], [pit_laid]),
        # first-room panel round 3 (the Polish Lead: the Look says the ring is on dry ground, and the sparks "died on
        # the wet litter"): they die on the bare stones
        U('lighter', SAY("I spin the wheel over the ring. Sparks, and they die on the bare stones. A spark needs "
                         "tinder fine as dust to catch."), [pit_bare]),
        # round 18 (the panel: the direct route never drinks it, so the Water milestone never comes): until she has
        # drunk water she boiled herself, the boil ends on her own thirst (the hint's recorded nudge), a prompt to
        # drink it; words only, nothing gated. Polish round 2 (the Polish Lead: "I'm thirsty" said beside 19/20 on the
        # HUD): only when the meter shows it, under 12 of 20; a full meter ends on the boil line alone.
        # Polish round 2 (the Polish Lead: the pot vanished from the coals mid-line as she stood, nothing in her hands):
        # she kneels and stands the bamboo in the coals as the line starts, stands while it boils and the line runs
        # (locked, so the lift can't be left behind), then kneels again and lifts it out as the boiled water is hers
        U('tube_creek', [SEQ(BEAT(play_pose(steps=[pose_step('fire_pit_kneel', 0.9),
                                                   pose_step('fire_pit_kneel', 0.7, effects=[SHOW('boil_pot')])]),
                                  *SFX('boil'),
                                  SAY("I stand the green bamboo in the coals. The water keeps the cane from burning "
                                      "while it boils. A rolling boil, then I let it cool. Safe to drink.", lock=True)),
                             BEAT(play_pose(steps=[pose_step('fire_pit_kneel', 0.9),
                                                   pose_step('fire_pit_kneel', 0.7,
                                                             effects=[HIDE('boil_pot'), REM('tube_creek'),
                                                                      ADD('tube_boiled'), SCORE('boiled', 2)])]),
                                  after_voice=True, wait=0.3),
                             BEAT(IF([NF('water_solved'), {'type': 'meter_below', 'meter': 'water', 'threshold': 12}],
                                     [SAY(DRINK_NUDGE)]), wait=1.8))],
          [pit_lit]),
        U('tube_creek', SAY("No fire yet to boil it on."), [pit_bare]),
        U('tube_creek', SAY("It's laid, not lit. A spark first.")),
        U('bamboo_tube', SAY("The tube's empty. Creek water first, then the fire."), [pit_lit]),
        U('ocote', [REM('ocote'), ADD('torch'), SCORE('torch', 2), *SFX('fire_catch'),
                    SAY("I hold the fat end of the ocote in the flames. The resin catches with a hiss and a black "
                        "curl of smoke. A torch that will burn for an hour.")], [pit_lit]),
        U('ocote', SAY("Ocote takes a flame, not a spark. First a fire.")),
        U('green_leaves', SAY("Green leaves on this fire would make white smoke, under a roof of leaves. "
                              "Nobody would ever see it. Smoke needs open sky.")),
        U('bananas', SAY("Roasted bananas. Later. They're fine raw.")),
        U('torch', SAY("It's lit already.")),
        U('liana', SAY("Burning good rope? No.")),
    ], walk_to=(*FIRE_SPOT, 'right'), look_range=False, state='bare'),
    # centred in the ring's hollow, measured on the painting (owner, Dec 19 2026: it sat left of centre)
    # the tinder laid in the ring, centred where the fire will burn; gone once it is lit
    prop('pit_tinder', 'Tinder', 662, 472, S('pit_tinder', pass_through=True), visible_when=[pit_laid]),
    prop('crash_fire', 'The fire', 662, 472, S('fire', pass_through=True, glow=GLOW), visible=False),
    prop('ocote_smoke', 'Smoke', *OCOTE_SMOKE_AT, S('ocote_smoke', pass_through=True), visible=False),
    prop('boil_pot', 'Bamboo', 666, 474, S('boil_pot', pass_through=True), visible=False),   # the boil: set in, then lifted out
    obj('tin', 'Survival tin', 'My survival tin, pried open.', 255, 590, 170, 90, [
        I('look', SAY("My survival tin, pried open and empty. The signal mirror's gone and the chocolate with it. "
                      "Small muddy hand prints on the lid. Not a thief who wears shoes."), [NF('mirror_taken')]),
        I('look', SAY("Empty. I have the mirror back, and the monkey has my chocolate for good.")),
        I('hand', SAY("Nothing left in it but the smell of chocolate.")),
        # first-room panel round 2: Talk and the machete fell through to the catch-alls here, the things tried first
        I('talk', SAY("You had one job: hold the chocolate.")),
        U('machete', SAY("It's open already, and empty. Chopping won't fill it.")),
    ], walk_to=(450, 600, 'left')),
    # the machete, lying across the open tin where she dropped it (owner, Dec 19 2026: the first thing a player needs,
    # in plain sight and drawn to be picked up; it used to be strapped out of sight behind the Cub's seat). Listed after
    # the tin so its sprite takes the click; drawn in code (build_sprites.py), a glint running down the blade
    obj('machete_tin', 'Machete', 'My machete, lying across the open tin.', *MACHETE_AT, [
        I('look', SAY("My machete, lying across the tin where I dropped it crawling out. Twenty inches of Collins "
                      "steel, and the first thing anybody needs down here.")),
        I('hand', [ADD('machete'), SF('machete_taken'), SCORE('machete', 1),
                   SAY("I pick up the machete, scabbard and all, and buckle it on. Now I can work.")]),
        I('talk', SAY("You and me, then.")),
    ], walk_to=MACHETE_SPOT, sprite=S('machete_tin', pass_through=False, flip=True), look_range=False,
        visible_when=[NHAS('machete')]),
    obj('big_tree', 'Big tree', 'A giant tree with plank buttress roots.', 560, 0, 240, 430, [
        I('look', SAY("A giant with buttress roots taller than I am. The ground under them is the only dry ground "
                      "in this clearing.")),
        I('hand', SAY("Smooth, hard bark. Nothing to climb on.")),
        I('talk', SAY("Four hundred years standing here, and now a plane on your toes. Sorry.")),
        U('machete', SAY("Ironwood, or near enough. The machete would bounce.")),
    ], look_range=False),
    obj('canopy_hole', 'Hole in the canopy', 'The hole my wing tore in the canopy.', 320, 0, 230, 190, [
        I('look', SAY("The hole I tore in the canopy. A slot of sky, no wider than the Cub. Nobody will see it from "
                      "the air unless they fly right over.")),
        I('hand', SAY("Out of reach, and staying that way.")),
        I('talk', SAY("Sorry about your roof. I was in a hurry coming down.")),   # first-room panel round 4 (Jan 2 2027)
    ], look_range=False),
    exit_obj('to_creek', 'Path to the creek', 'A muddy path toward running water.', (0, 340, 100, 380),
             (286, 562, 'left'), [VIEW('creek', at=(650, 566))]),
    exit_obj('to_fig', 'Path to the fig', 'A path toward an enormous fig tree.', (830, 330, 130, 350),
             (674, 548, 'right'), FIG_IN),
    with_talk(exit_obj('to_trail', 'Game trail', 'A game trail climbing uphill.', (425, 180, 115, 220),
             (485, 493, 'up'), [VIEW('trail', at=(416, 506))]),
              "Whatever wore this trail is up there somewhere. I'd rather it didn't answer."),   # first-room panel round 4
    # while the tops lie across it the way is only the strip at the frame's foot under them (the tops take the
    # clicks); once cut, the way out is the whole cleared lane, from where its painted daylight starts to the foot
    # (first-room panel, Dec 27 2026: a 36-unit strip after the cut). The open lane's box takes the floor's lane
    # tongue too: a click down the lane leads out, which is what the lane is for.
    top_lines(exit_obj('crash_lane_tops', 'The lane the Cub cut', 'The lane of broken trees the Cub tore coming in.',
             (510, 684, 180, 36), LANE_HEAD, LANE_WALK,
             when_blocked=[([NF('lane_cut')], "The tops the Cub brought down are lying across the lane. I'd have to "
                                              "cut my way through.")]), visible_when=[NF('lane_cut')],
             # first-room panel round 2: daylight at its end says where it goes, so its pill names the Swath before the
             # chop (a shut way otherwise names only a room already visited: exitHint)
             exit_known=True),
    top_lines(exit_obj('crash_to_swath', 'The lane the Cub cut', 'The lane of broken trees the Cub tore coming in.',
             (530, 628, 170, 92), LANE_HEAD, LANE_WALK), visible_when=[F('lane_cut')]),
    # the lane south made plain (owner, Dec 19 2026): torn earth through the ferns at the bottom edge, drawn in code
    prop('crash_path', 'Lane', 600, 720, S('crash_path', pass_through=True), layer='floor'),
    # round 22 (the panel: no payoff once the lane was cut): daylight from the open swath on the lane's foot
    prop('crash_path_open', 'Lane', 600, 720, S('crash_path_open', pass_through=True, filter='none', fade_in=0.3), layer='floor',
         visible_when=[F('lane_cut')]),
    # round 19: once cut, the tops leave chips, cut lengths and torn leaves either side of the lane (build_sprites.py)
    # (a step down, brightness 0.88, so its fresh chips stay the one light note on the lane, not a lit patch)
    # round 20: two cut lengths of the trunks pushed to the lane's sides, set a little up the lane where the tops lay
    prop('lane_debris', 'Cut tops', 616, 676, S('lane_debris', pass_through=True, filter='brightness(0.88)', fade_in=0.3), layer='floor',
         visible_when=[F('lane_cut')]),
    # and blocked until she cuts it (owner, Dec 19 2026: "make the lane macheteable"): the tops the Cub brought down,
    # lying across the head of the lane in wait-a-bit vine (build_sprites.py); two strokes of the machete (POSED) open
    # it, and the floor runs on down the lane (the crash room's walk_area_variants) to the swath and the mail sack
    # round 20: four uneven tops (Gemini, prompts/fallen_tops_v2.txt), 84x53 game pixels, their foot on the lane
    top_lines(obj('lane_brush', 'Fallen tops', 'Broken treetops and vine lying across the lane.', 616, 700, 168, 141, [
        I('look', SAY("The tops the Cub brought down coming in, lying across the lane in a tangle of wait-a-bit vine. "
                      "The lane goes on past it into daylight. A few strokes of a machete would open it.")),
        # Dec 27 2026: the tops' sheet has its sway frames now, so a bare hand at them rustles the crowns (the thorns
        # catch), a thing that moves answering on screen, not only in words
        I('hand', [LANE_RUSTLE, SAY("Wait-a-bit vine: hooked thorns that hold on to whatever touches them. Not bare-handed.")]),
        I('move', [LANE_RUSTLE, SAY("Wait-a-bit vine: hooked thorns that hold on to whatever touches them. Not bare-handed.")]),
        U('machete', [SF('lane_cut'), *SFX('chop'),
                      SAY("Low strokes, away from my legs, the way Pruitt drilled it. The tangle comes apart, and "
                          "there's the lane, going on down into daylight.")]),
        U('lighter', SAY("Green leaves and wet vine. It would smoke at me and sulk.")),
        I('talk', SAY("Shift, please. No? Then something sharper will have to ask.")),   # first-room panel round 4 (Jan 2 2027)
    # round 18: she stands in the lane's head, the tangle round her boots, so the low stroke lands in the tops
    # round 20: at the pile's back-left edge on the clearing's floor, its leaves in front of her shins, the low
    # strokes struck down into it from the waist
    # first-room panel (Dec 27 2026: the open lane popped in under the tops a frame before they went): the second
    # strike's flag (POSED) hides the tops and shows the lane on the same step, so they cross-fade there, the tops
    # going over 0.3 s as the lane and its cut lengths come up over 0.3 s, under the scraps' burst
    ], walk_to=LANE_SPOT, sprite=S('lane_brush', pass_through=False, fade_out=0.3), look_range=False,
        visible_when=[NF('lane_cut')])),
    # Dec 27 2026 (the owner: the lane's chop looked weird): the leaf scraps each stroke throws up off the tops
    # (build_sprites.py leaf_scraps; LANE_HIT runs them up off the blade and fades them; presentation only)
    prop('lane_scraps', 'Leaf scraps', *LANE_SCRAPS_AT, S('lane_scraps', pass_through=True), visible=False, layer='front'),
]

# ── the creek: water (to boil), the bamboo pot, bananas; left to the falls ──────────────────────────────────────────
# round 19: under the bunch, facing it, so the upward stroke (CHOP_HIT) lands in it
BANANA_SPOT = (764, 586, 'right')
def BANANA_CUT():   # fresh effects for each interaction that cuts the bunch (the machete's, and a Hand with it on her)
    return [ADD('bananas'), SHOW('bananas_cut'), *SFX('chop'), SAY("One swipe and a hand of bananas drops into my arm.")]
creek_objs = [
    obj('creek_water', 'The creek', 'Clear water over stones, running left.', 250, 400, 520, 120, [
        I('look', LESSON("Clear and cold, and full of things I can't see. And leeches in the still water by the "
                         "stones: a pinch of salt or a flame takes them off, never a pull.", 'lesson_leeches')),
        *WARNED('raw_warned', [SAY("I've cupped a handful before I stop myself and let it run out between my "
                                   "fingers. Not raw. Pruitt's rule: boil it or go without.")], RAW_DEATH),
        U('bamboo_tube', [REM('bamboo_tube'), ADD('tube_creek'), *SFX('splash'),
                          SAY("I fill the bamboo at the riffle, where the water runs fastest.")]),
        U('tube_creek', SAY("It's full.")),
        U('tube_boiled', SAY("That's boiled. I'm not mixing it with raw.")),
        U('lighter', SAY("Sparks over water. Useful as a joke.")),
    ], walk_to=(556, 549, 'right')),   # CREEK_KNEEL: the riffle (polish round 6)
    obj('bamboo', 'Green bamboo', 'A clump of thick green bamboo.', 400, 0, 170, 390, [
        I('look', SAY("Green bamboo, thick as my arm. Each joint is closed at the node: cut one below the node and "
                      "it's a pot. Green, it won't burn through while the water in it boils.")),
        I('hand', SAY("Too tough to break by hand. That's a job for the machete.")),
        U('machete', SAY("One pot is plenty."), [ANY_TUBE]),
        U('machete', [ADD('bamboo_tube'), *SFX('chop'),
                      SAY("Two cuts: one below a node, one a joint above it. A green bamboo pot with its own "
                          "bottom.")]),
        U('lighter', SAY("Green bamboo burns with a bang when the air in the joints heats up. Not that.")),
    ], walk_to=(390, 550, 'right')),
    obj('banana_leaves', 'Banana leaves', 'Huge torn banana leaves.', 780, 20, 180, 360, [
        I('look', SAY("Leaves big enough to sleep under. If it rains tonight, I'll be glad of them.")),
        I('hand', SAY("Not tonight's problem.")),
    ], look_range=False),
    # listed after the leaves so the bunch is on top of their big box (owner, Dec 19 2026: the machete kept hitting the leaves)
    obj('bananas_plant', 'Wild bananas', 'Wild banana plants with a bunch of small fruit.', 735, 250, 95, 130, [
        I('look', SAY("Wild bananas, small and freckled. Food I can name. The bunch is barely touched.")),
        I('hand', SAY("The stalk's as tough as rope. I'd need the machete."), [NHAS('machete')]),
        # a playtester, Dec 27 2026 (a Hand with none held got "I have some already"): that line only while she
        # holds some; with the machete on her and none held, a Hand cuts them as the machete does (pose_props stages
        # it the same way: a chop thing's Hand that needs the machete is its machete use)
        I('hand', SAY("I have some already. They'll keep on the plant."), [HAS('bananas')]),
        I('hand', BANANA_CUT(), [HAS('machete')]),
        U('machete', SAY("I have some already. They'll keep on the plant."), [HAS('bananas')]),
        U('machete', BANANA_CUT()),
    ], walk_to=BANANA_SPOT),   # round 19: under the bunch, on the bank's mud (round 18's gravel spot was 250 px short)
    # round 19: the bunch with its lowest hand gone (build_sprites.py `bunch_cut`), shown from the first cut on
    prop('bananas_cut', 'Wild bananas', 782, 368, S('banana_bunch_cut', pass_through=True), visible=False),
    exit_obj('creek_to_falls', 'Downstream', 'The path follows the creek downstream.', (0, 350, 120, 330),
             (318, 578, 'left'), [VIEW('falls', at=(735, 525))]),
    exit_obj('creek_to_crash', 'Back to the crash', 'The path back to the Cub.', (850, 420, 110, 280),
             (658, 576, 'right'), [VIEW('crash', at=(268, 554))]),
    exit_obj('creek_to_pool', 'Side stream', 'A side stream coming down behind the bamboo.', (590, 290, 110, 100),
             (620, 535, 'up'), [VIEW('pool', at=(380, 640))]),
]

# ── the falls: the dead end that shows the goal ──────────────────────────────────────────────────────────────────
falls_objs = [
    obj('waterfall', 'The falls', 'The creek pouring over the edge.', 330, 430, 100, 290, [
        I('look', SAY("The creek goes over in one jump into the spray. There's no way down beside it, just black "
                      "rock and air.")),
        *WARNED('lip_warned', [SAY("I edge out onto the moss for a look over. My boot slides an inch toward the "
                                   "drop and I scramble back onto the rock. That moss is wet as soap.")],
                DEATH("I edge out again for a better look. This time the moss goes first, and I go after it.",
                      "Downhill the Fast Way", "You followed it, all right. Pruitt meant downhill the slow way. The way down "
                      "is over the ridge, not over the falls.", cue='shake', facing='left', sets=[('slip', 0.7)],
                      # polish round 9 (the Polish Lead: she dropped over the ledge's ferns and red flowers, head
                      # first into the subtitle band): she goes over where the creek does, 30-40 units left of the
                      # old line, down into the white water behind the lip's fern and flowers (FALLS_FRONT, the
                      # view's foreground), and is gone there, well above the band
                      # polish round 10 (the Polish Lead: the upright tumbling frame stood on the fern for a beat, and she went in a
                      # little right of the white water): end over end, never upright (`tumble_over`), and the last
                      # two points 12 units left, onto the water's line
                      # Dec 27 2026 (the owner: "at the end of the animation the plant is on top of the main
                      # character"): the lip's fern and flowers (FALLS_FRONT) cut her body in two on the last frames of
                      # the tumble, an arm out one side of the fern and her hair the other. As she goes over they stop
                      # drawing in front of her (`falls_going_over`, read only by FALLS_FRONT's `when`; the card and
                      # Undo follow), and she fades into the spray over the last 0.4 s instead
                      then_go=([(470, 498), (432, 506), (386, 538), (364, 576)], 1.2, 'tumble_over', 0.4),
                      going=[SF('falls_going_over')],
                      # polish round 1: she slips on "goes first" (3.6 s into the take; its pauses end at 2.5 and
                      # 4.7 s) and is over the lip as the line ends, the card straight after
                      # polish round 7 (the Polish Lead: she stood at idle on the lip for about 2.5 s through "I edge
                      # out again"): the slow step out on "edge out", then down into her half crouch, leaning to look
                      # over, held until the slip on "goes first" (a beat 1.3 s into the take, as "edge out" ends,
                      # for 2.2 s, ending a beat before the slip at 3.6)
                      # polish round 8: a one-point path stood her on (476, 500) at once, turned to us for her
                      # line until the crouch; from_here walks the step out from her stand spot (521, 492), side-on
                      at_voice=3.6, lead=[TRAVERSE([(476, 500)], 1.2, 'walk', from_here=True, facing='left')],
                      mid=(1.3, [{'type': 'play_pose', 'steps': [{'sprite_set': 'crouch', 'seconds': 2.2}],
                                  'facing': 'left'}]))),
        I('move', SAY("Climb down a waterfall? I'm a pilot, not a salmon.")),
        U('liana', SAY("One liana won't reach the bottom. And I'd be swinging in the spray.")),
        U('bamboo_tube', SAY("I'll fill it at the creek, where I don't have to lean over a drop.")),
    ], look_range=False, walk_to=(505, 508, 'left')),
    # round 16 (the Player, the Polish Lead): the box fitted to the painted bow, and the river listed after it, so the
    # river's bright bend under the spray answers as the river (its bonus Look); the bow's legs and its arc over the
    # green valley stay the rainbow's
    # round 21 (the panel: the rainbow was 47% under the river's box since the Dec 22 redraw): the river's box ends where
    # the redrawn river's bend does, left of the bow, and the bow's box is fitted to its arc
    obj('rainbow', 'Rainbow', 'A rainbow in the spray.', 316, 214, 172, 186, [
        I('look', SAY("A rainbow, put there for nobody. I'll take it.")),
        I('hand', SAY("If only.")),
    ], look_range=False),
    obj('far_river', 'The river', 'A brown river far down the valley.', 150, 180, 176, 140, [
        I('look', LESSON("A river, way down there, brown and wide. Follow the water: I was right. But not over a "
                         "cliff. Water finds the quick way down; I need the slow one.", 'lesson_falls')),
        I('hand', SAY("Miles off, and a cliff between us.")),
    ], walk_to=(560, 500, 'left'), look_range=False),
    # Dec 22 2026 redraw: the way upstream is the wet stone path low on the right, past the black rock wall
    exit_obj('falls_to_creek', 'Back upstream', 'The path back along the creek.', (790, 450, 170, 270),
             (732, 520, 'right'), [VIEW('creek', at=(322, 576))]),
]

# round 19: his sheets carry the tail round the branch under his feet (build_sprites.py TAIL_PAD, 6 game pixels), so
# his foot is set that much lower and his seat stays where it was
CAP_TAIL_DY = 16
# ── the fig: tinder, rope, water on the go, the capuchin with my mirror ─────────────────────────────────────────────
# round 10 (Film Director, Polish Lead: the snatch was told while he sat high and she stood mid-room): she holds the
# banana up under the branch (the poses sheet's reach_high, a banana drawn in her fist), he lets the mirror fall, drops
# down to her hand and snatches it, and is back on his branch eating while she stands empty-handed
TRADE = [play_pose(steps=[
            pose_step('capuchin_offer', 0.9),
            pose_step('capuchin_offer', 0.6, sound='audio/monkey.mp3' if have('audio/monkey.mp3') else None, effects=[
                SHOW('mirror_drop'), HIDE('capuchin'),
                MOVE_OBJ('mirror_drop', [(330, 590)], 0.8, then=[HIDE('mirror_drop'), SHOW('mirror_ground')]),
                # round 18 (the owner: his tail hooked to the branch, not dragged over): he swings down to her fist on
                # his tail and springs back up along it, one drawn sheet (build_sprites.py capuchin_hang, 1.6 s)
                SHOW('capuchin_hang')]),
            pose_step('capuchin_reach', 1.0, effects=[REM('bananas'), SS('capuchin', 'eating')])],
            then=[HIDE('capuchin_hang'), SHOW('capuchin_eat')]),
         SAY("I hold up a banana. He drops the mirror like it bit him and snatches the banana out of my hand. Fair "
             "trade, as far as he's concerned.")]
# polish round 1 (the climb was a cut: she stood at the trunk, then the treetop showed): she climbs the lattice on
# her own `climb` set, root over root up the trunk's face, and is gone into the leaves as the dip to black takes her
# to the top; the way down (the treetop's "Climb down" bar returns to the fig) is the same climb in reverse, on the
# `fig_climb_down` event, so she comes down the roots to her spot at the foot instead of standing there at once
# polish round 2 (the Polish Lead: the climb ran up the trunk's front straight across the termite nest, x 535-600,
# y 157-253, her shoulder in it): up the root column left of the nest instead, clear of it all the way
FIG_ROOTS = [(520, 512), (490, 452), (462, 384), (446, 316), (448, 262)]   # up the lattice's face, foot to leaves
# polish round 5 (the Polish Lead: she vanished off the trunk half a second before the dip began): the dip starts
# FIG_DIP seconds before the climb ends, so the screen is black as she goes into the leaves, and the treetop comes up
FIG_CLIMB_S, FIG_DIP = 2.6, 0.45
FIG_UP = [SAY("Up the inside of the lattice, root over root. My arms will remember this tomorrow."),
          # polish round 6 (carried: she still vanished before the dip): no hide_at_end, she holds her last climb
          # frame in the leaves until the room changes under the black
          TRAVERSE(FIG_ROOTS, FIG_CLIMB_S, 'climb', route_facing='right',
                   then=[DELAY(0.1, [VIEW('canopy'), SF('up_fig')])]),
          DELAY(round(FIG_CLIMB_S - FIG_DIP, 2), [CUE('fade_to_black', seconds=FIG_DIP, hold=0.6, fade_back=0.7)])]
FIG_DOWN = {'id': 'fig_climb_down', 'one_shot': False,
            'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'fig'}, F('up_fig')]},
            'effects': [SF('up_fig', 'false'),
                        {'type': 'set_character', 'x': FIG_ROOTS[-1][0], 'y': FIG_ROOTS[-1][1], 'facing': 'right'},
                        TRAVERSE(FIG_ROOTS[::-1], 2.4, 'climb', route_facing='right',
                                 then=[{'type': 'set_character', 'sprite_set': 'idle', 'facing': 'down'}])]}
fig_objs = [
    obj('fig_tree', 'Strangler fig', 'A giant strangler fig: a hollow lattice of roots.', 370, 0, 300, 450, [
        I('look', SAY("A strangler fig. It grew down around another tree and the tree inside rotted away, so the "
                      "trunk is a hollow lattice. A ladder, nearly. From the top I could see where I am.")),
        I('move', SAY("Not with my legs like this. I need to eat something first."),
          [{'type': 'meter_below', 'meter': 'energy', 'threshold': 2}]),
        I('move', [ENERGY(-1), *FIG_UP]),
        I('hand', SAY("Not with my legs like this. I need to eat something first."),
          [{'type': 'meter_below', 'meter': 'energy', 'threshold': 2}]),
        I('hand', [ENERGY(-1), *FIG_UP]),
        U('machete', SAY("It's held up this forest for three hundred years. I'll leave it be.")),
    ], walk_to=(520, 520, 'up'), look_range=False),
    # round 23 (the panel: she stood under the nest facing left and chopped into the roots): the box is the painted
    # nest's own (it sat 10 units left of it), and she strikes up into its lower right from under its right side,
    # facing it (POSED, CHOP_HIT 'chop_high'); the crumbs fall to her feet and she kneels to scoop them (THEN_POSE),
    # and the nest keeps the corner she took off (`nest_cut`)
    obj('termite_nest', 'Termite nest', 'A big brown termite nest on the trunk.', 533, 152, 66, 106, [
        I('look', SAY("A termite nest, the size of a pumpkin. They build it out of chewed wood, and the inside "
                      "stays dry in a downpour. Crumble that and it takes a spark like nothing else.")),
        I('hand', SAY("The crust is hard as fired clay. A blade would open it.")),
        U('machete', SAY("I've a pocketful of crumbs already."), [HAS('tinder')]),
        U('machete', [ADD('tinder'), *SFX('chop'),
                      SAY("I hack a corner off the nest. Inside it's dry, brown, crumbly as old cork. I scoop a "
                          "double handful into my pocket while the termites come out to complain.")]),
        U('lighter', SAY("Sparks on the crust do nothing. It's the crumbs inside that catch.")),
    ], walk_to=(628, 524, 'left')),
    obj('lianas', 'Lianas', 'Woody lianas hanging from the canopy.', 660, 40, 120, 480, [
        I('look', SAY("Lianas, thick as my wrist, hanging straight down from the canopy. The "
                      "chicleros use them as rope, just as they come.")),
        I('hand', SAY("I hang my weight on one. It doesn't even creak. I'd have to cut it free.")),
        U('machete', SAY("I've one coil already. That's enough rope for anything I can think of."),
          [ANY(HAS('liana'), F('line_tied'))]),
        U('machete', [ADD('liana'), *SFX('chop'),
                      SAY("I cut one as high as I can reach and pull. Thirty feet of tough, springy vine comes down "
                          "in loops. I coil it over my shoulder.")]),
    ], walk_to=(640, 560, 'right')),
    obj('water_vine', 'Thick vine', 'A thick climbing vine coiled up a small tree.', 90, 100, 80, 340, [
        I('look', SAY("A water vine, as thick as my arm. Cut it right and it runs with clear water. Cut it wrong "
                      "and it all drains back up.")),
        I('hand', SAY("Not by hand. With the machete: high first, then low.")),
        U('machete', [SCORE('lesson_vine', 1, bonus=True), WATER(7), SF('vine_drunk'),
                      SEQ(BEAT(SAY("Cut high first, then low, or the water runs back up the vine. It runs clear and "
                                   "tastes of nothing: that's good. Milky sap would be poison.")),
                          BEAT(SAY("I hold the cut end over my mouth and drink."), after_voice=True, wait=0.4))],
          [NF('vine_drunk')]),
        U('machete', [WATER(7), SAY("Another length, high then low. It runs clear, and I drink it all.")]),
        U('bamboo_tube', SAY("It drips slow. I'll drink it straight from the cut and save the tube for the creek.")),
    ], walk_to=(288, 564, 'left')),
    obj('branch', 'Low branch', 'A low branch of the fig, in the sun.', 260, 250, 200, 50, [
        I('look', SAY("A low branch of the fig, in a shaft of sun.")),
        I('hand', SAY("Out of my reach, and the monkey likes it that way.")),
    ], look_range=False),
    obj('capuchin', 'Capuchin', 'A white-faced capuchin on the branch.', 300, 215, 90, 60, [
        I('look', SAY("A white-faced capuchin with my signal mirror, flashing it at the sun. He's the thief: the "
                      "hand prints on my tin were his. Capuchins will trade, if you've got food."), [monkey_has_mirror]),
        I('talk', [*SFX('monkey'), SAY("Give that back, you little burglar. He tilts the mirror and flashes me in the eye.")]),
        I('hand', [*SFX('monkey'), SAY("He's out of reach, and capuchins bite. Hard.")]),
        U('bananas', TRADE, [monkey_has_mirror]),
        U('machete', SAY("No. He has my mirror and I have a blade, and I'd still lose.")),
        U('lighter', SAY("Shiny, yes, but it's my only lighter. He'd never give it back either.")),
        U('liana', SAY("Lasso a monkey? He'd laugh at me. They do laugh.")),
        U('tinder', SAY("He doesn't even look. Crumbs are no use to a monkey.")),
    ], walk_to=(420, 560, 'left'), look_range=False,
        sprite=S('capuchin', pass_through=False)),
    # after the trade (Dec 21 2026): the eating capuchin is the one she clicks (his lines were unreachable while the
    # mirror capuchin was hidden and this one passed clicks through)
    {**obj('capuchin_eat', 'Capuchin', 'A white-faced capuchin on the branch, eating a banana.', 300, 215, 90, 60, [
        I('look', SAY("Busy with his banana. He's forgotten I exist.")),
        I('hand', [*SFX('monkey'), SAY("He's out of reach, and capuchins bite. Hard.")]),
        U('bananas', SAY("He's got one. Greedy, but not that greedy.")),
    ], walk_to=(420, 560, 'left'), look_range=False, visible=False, sprite=S('capuchin_eat', pass_through=False)),
     'position': {'x': 345, 'y': 270 + CAP_TAIL_DY}},
    prop('mirror_drop', 'Mirror', 340, 262, S('mirror_ground', pass_through=True), visible=False),   # its first frame
    # the swing's sheet stands at the foot of his reach: its top is his seat on the branch (345, 270)
    prop('capuchin_hang', 'Capuchin', 353, 353, S('capuchin_hang', pass_through=True), visible=False),
    prop('capuchin_offer', 'Nell', 420, 560, S('nell_offer_l', pass_through=True), visible=False),
    prop('capuchin_reach', 'Nell', 420, 560, S('nell_reach_high_l', pass_through=True), visible=False),
    obj('mirror_ground', 'Signal mirror', 'My signal mirror, in the leaves.', 330, 592, 70, 40, [
        I('look', SAY("My signal mirror, face up in the leaves.")),
        I('hand', [ADD('mirror'), SF('mirror_taken'), HIDE('mirror_ground'), SCORE('mirror', 3),
                   SAY("My signal mirror. Polished steel with a sighting hole in the middle. On a sunny day it can be "
                       "seen ten miles off.")]),
    ], walk_to=KNEEL_SPOT((330, 581)), visible=False, look_range=False,
        # round 24: it glints in the leaves now and then (build_sprites.py mirror_ground)
        # polish round 1 (a grey speck in the leaves): it flashes as it lands (the loop starts on the glint) and every
        # two seconds after, so it reads as a pickup
        sprite=S('mirror_ground', sequence=[1, 2, 2, 1] + [0] * 8)),
    exit_obj('fig_to_crash', 'Back to the crash', 'The path back to the Cub.', (0, 300, 95, 420),
             (80, 520, 'left'), [VIEW('crash', at=(672, 564))]),   # she walks out on the trodden path
    exit_obj('fig_to_ruin', 'Path east', 'A path going on east past the fig.', (870, 360, 90, 320),
             (684, 540, 'right'), [VIEW('ruin', at=(300, 600))]),
]
# the capuchin's sprite object stands on the branch (bottom-centre at the branch's top)
for o in fig_objs:
    if o['id'] == 'capuchin':
        o['position'] = {'x': 345, 'y': 270 + CAP_TAIL_DY}
        o['initial_state'] = 'mirror'

# ── the canopy: a close-up from the top of the fig ───────────────────────────────────────────────────────────────
canopy_objs = [
    obj('sun', 'Sun', 'The morning sun, low in the east.', 840, 120, 100, 70, [
        I('look', LESSON("The sun's still low on my right, so that's east, and I'm looking north. The ridge, the "
                         "river, the way out: all north. Good to know which way I'm facing.", 'lesson_sun')),
        U('mirror', SAY("I practice: sun on the mirror, the spot on a treetop, sighting through the hole. Easy up "
                        "here. Now I need someone to aim at.")),
    ], look_range=False),
    obj('burnt_ridge', 'Burnt ridge', 'A ridge with black, burnt pines on it.', 0, 150, 410, 250, [
        I('look', SAY("A ridge to the north with black dead pines on it: lightning, years ago. The creek bends "
                      "toward it and disappears into the hill beneath it. Water that goes into a hill comes out "
                      "somewhere lower.")),
    ], look_range=False),
    obj('silver_river', 'The river', 'A thin silver line at the horizon.', 0, 160, 360, 35, [
        I('look', SAY("The river, beyond the ridge, shining. Over the ridge, then, and down the other side.")),
    ], look_range=False),
    obj('camp_smoke', 'Smoke', 'A thread of smoke rising from the trees.', 700, 40, 70, 340, [
        I('look', SAY("Smoke, straight up out of the trees, just uphill from the clearing. Somebody's camp. "
                      "Somebody alive.")),
    ], look_range=False),
    obj('cub_below', 'Treetops to the west', 'The treetops just west of the fig, over the Cub.', 0, 400, 240, 170, [
        I('look', SAY("Down there to the left, a stone's throw west, is the Cub. The fig's own leaves hide the hole "
                      "she tore. If I can't see it from up here, nobody flying over will.")),
    ], look_range=False),
    obj('far_falls', 'The falls', 'Spray rising from a cliff.', 440, 195, 90, 80, [
        I('look', SAY("The spray of the falls, west of the crash. That's the creek going over the edge.")),
    ], look_range=False),
]

# ── the trail: Don Tito's camp and the gully ─────────────────────────────────────────────────────────────────────
# The crossing, played on screen in beats (owner, Dec 20 2026: "Crossing the gully … needs to be dramatically
# improved"): she walks to the lip beside the ceiba, turns her back to the gully and lowers herself down the near bank
# hand over hand on the line (her own `descend` set, `route_facing` left, the line drawn from the knot to her fists:
# the trail's tether), wades the stream on the stones (the painting's own water over her boots: the view's
# foreground), climbs the far bank's roots, hauls over the lip on one knee, wipes her brow and walks up the trail; only
# then does the room change. The way back is the same, the other way (down the roots, across, and up the near bank on
# the line). The line itself lies on the ground (build_gully.py: two turns round the trunk, the knot, down the bank,
# across, a stake at the far bank's foot). Sounds per beat: the mud, the liana creaking, the wade, the scramble.
GULLY = json.load(open(os.path.join(SCN, 'sprites', 'gully.json'), encoding='utf-8'))
# polish round 4: the coil's flight at the ceiba, from her hand held out (hand_out at her tying spot, (388, 472)) to the
# bank's foot where the laid line ends (build_sprites.py liana_coil)
# polish round 5 (the Polish Lead: the throw read as a flat hand on the bark, then a coil at the stream): it leaves
# her outstretched hand (hand_out's fingertips at her spot: 63 units right, 163 up; the coil's bottom centre a little
# under them so it sits in her fist), rises in an arc and drops down the bank
COIL_THROW = ((452, 330), (500, 302), (552, 318), (600, 400), (636, 548))
GULLY_TETHER = {'from': GULLY['knot'], 'anchor': 'hands', 'only_with_anchor': True, 'sag': 4, 'width': 3,
                'color': [96, 76, 40]}
STAIR_TOP = (852, 368)          # a few steps up the far trail, behind its ferns (the trail's foreground)


def _beats(*beats, end):
    """Chain traverses: each beat (sounds, path, seconds, set, extra) starts when the one before it ends."""
    then = list(end)
    for sounds, path, secs, sset, kw in reversed(beats):
        # each beat ends facing the way the next one starts, so the hand-off frame never turns her round
        kw = {**({'facing': kw['route_facing']} if 'route_facing' in kw else {}), **kw}
        then = [*[SFX_ONE(x) for x in sounds], TRAVERSE(path, secs, sset, **kw, then=then)]
    return then


def SFX_ONE(name):
    return SOUND(f'audio/{name}.mp3')


CROSS = [ENERGY(-1),
         *_beats(([], [(420, 474), (462, 452), (496, 432)], 1.0, 'walk', {'facing': 'left'}),
                 # round 12: down on one knee on the lip, fists on the line, then her boots go over first (the
                 # descend starts a little down the bank's face, so her seat is at the lip, not out over the drop)
                 (['gully_creak'], [(496, 432), (499, 436)], 0.8, 'kneel_line', {'route_facing': 'left'}),   # 5 units: a route under 4 is no walk
                 (['gully_squelch'], [(500, 440), (528, 470), (558, 506), (588, 540)], 2.8, 'descend',
                  {'route_facing': 'left'}),
                 (['gully_wade'], [(590, 543), (628, 545)], 1.4, 'ford', {'route_facing': 'right'}),
                 (['gully_squelch'], [(634, 540), (652, 500), (670, 460), (686, 422)], 2.6, 'climb',
                  {'route_facing': 'right'}),
                 (['gully_scramble'], [(688, 420), (694, 417)], 0.8, 'haul', {'route_facing': 'right'}),
                 ([], [(694, 417), (699, 415)], 1.0, 'brow', {'route_facing': 'right'}),
                 ([], [(700, 415), (760, 418), (835, 402), STAIR_TOP], 2.2, 'walk', {'hide_at_end': True}),
                 end=[VIEW('ridge', at=(640, 660))]),
         SAY("Hand over hand down the mud, across the stream on the stones, and up the roots on the far side.")]
CROSS_BACK = _beats(([], [STAIR_TOP, (835, 402), (760, 418), (690, 418)], 2.0, 'walk', {}),
                    (['gully_squelch'], [(688, 420), (670, 460), (652, 500), (634, 540)], 2.4, 'climb',
                     {'route_facing': 'right'}),
                    (['gully_wade'], [(628, 545), (590, 543)], 1.4, 'ford', {'route_facing': 'left'}),
                    (['gully_creak'], [(588, 540), (558, 506), (528, 468), (506, 432)], 3.0, 'climb_line',
                     {'route_facing': 'left'}),
                    (['gully_scramble'], [(504, 432), (498, 433)], 0.8, 'haul', {'route_facing': 'left'}),
                    ([], [(496, 434), (462, 452), (436, 474)], 1.0, 'walk', {'facing': 'left'}),
                    end=[])
def SAYS(label):
    """Nell's own recorded take for a choice she says aloud (the label without its quotes), by exact text."""
    return VOICES.get(label.strip().strip('"\u201c\u201d'))


def ASK(label, answer, when=None, **kw):
    """A question to Tito: she says it aloud (her take), then his answer once her line ends, his lines one after
    another (each waits for the clip before it), never two at once."""
    answer = list(answer)
    state = [e for e in answer if e.get('type') not in ('message', 'sequence')]
    said = [e for e in answer if e.get('type') in ('message', 'sequence')]
    if len(said) > 1:   # voices attach by text after the build, so chain them by hand: each waits for the one before
        said = [SEQ(BEAT(said[0]), *[BEAT(m, after_voice=True, wait=0.4) for m in said[1:]])]
    return CH(label, [*state, *said], when=when, say=SAYS(label), **kw)
TORTILLA_LINE = ("Here, take a tortilla. And the forest is a market, señora: figs where the monkeys eat, nance at the "
                 "falls, jobos by the water, ramón under the old stones, palmito in any young palm you cut.")
TITO_TALK = DLG("¿Qué tal, señora? Sit, sit.", [
    ASK('"Which way to the river?"', [SF('asked_river'), SEQ(BEAT(TITO("Over the ridge, where the old pines burned. Your creek runs into the hill there, under the cliff, and "
             "out again by the river. Take a light. And take water: the dark is longer than it looks.")),
        BEAT(TITO("For a light, cut ocote from the burned stumps. Fat pine. It burns wet or dry, but it wants a flame "
             "to start."), after_voice=True))]),
    ASK('"How do you make fire when everything is wet?"', [SF('asked_fire'),
        TITO("The comején, the termite house, on the big trees. Inside it is dry as bread. I burn it there for the "
             "mosquitoes. With one good spark it is fire.")]),
    ASK('"Is the creek water safe?"', [SF('asked_water'),
        TITO("Boil it. Cut green bamboo below the knot, fill it, stand it in the fire. The water keeps the bamboo "
             "from burning.")]),
    ASK('"How do I get across the gully?"', [SF('asked_gully'),
        TITO("Bejuco. Tie it round the ceiba, there, and go down hand over hand. The mud is like soap. I would lend "
             "you mine, but my mules come Thursday and I need it to tie the chicle.")]),
    ASK('"Will anyone come looking for me?"', [SF('asked_rescue'),
        TITO("The mission launch goes up to the sawmill in the morning. If they see smoke on the gravel bar, they "
             "stop. White smoke: green leaves on a hot fire. And they must see you, not only the smoke.")]),
    ASK('"A monkey stole my signal mirror."', [SF('asked_monkey'),
        TITO("Cara blanca. He steals from me too. Give him something to eat and he forgets what he was holding."),
    ], when=[monkey_has_mirror]),
    ASK('"What should I watch out for?"', [SF('asked_danger'),
        TITO("Barba amarilla, the yellow-chin. It sleeps in the shade, under logs, in the driftwood on the bars. "
             "Never put your hand where you cannot see. Knock first, with the machete, and let it go."),
        TITO("And the water. Never drink what you did not boil, and never stand in the big river. It looks slow. "
             "It is not."),
        TITO("East of the big fig are the stones of the antiguos. Look all you like, but do not climb them: the "
             "steps roll under you. Past them is their old pond, and in it a lagarto as long as my canoe. Stay back "
             "from the edge."),
        TITO("And behind my house the zapotes are dropping. Eat, señora, they are yours.")]),
    ASK('"What is there to eat out here?"', [FULL('energy'), TITO(TORTILLA_LINE),
        TITO("But the red seeds with the black eye, the jumbie beads: one, chewed, and you are with God. White "
             "mushrooms, never. And a fruit nothing has bitten, leave it.")]),
    ASK('"Can you walk me out?"', [
        TITO("My mules come Thursday, and the chicle does not bleed itself. But you are not lost, señora. You are "
             "only early.")]),
    ASK('"Thank you, Don Tito."', [TITO("Go with God, and with water.")], leave=True),
], speaker='tito', return_=True)   # a conversation: the questions come back after each answer (owner, Dec 19 2026)
# Dec 22 2026 (the owner: "they call me here because I am old. What ... does that even mean?"): plain words, the same
# meaning, "Don" a title of respect for an old man; re-recorded in his cast voice
TITO_INTRO = "Tito. Everyone here says Don Tito. The 'Don' is for the gray hair."
trail_objs = [
    obj('tito', 'Old man', 'An old man in a straw hat, sitting on the edge of his shelter.', 183, 340, 115, 125, [
        I('look', SAY("An old man in a straw hat, barefoot, with a coil of rope over his shoulder. A chiclero: they "
                      "tap the sapodilla trees for chewing gum, months at a time out here.")),
        # he says his name before anything calls him by it (met_tito: the reveals lint's flag for "Tito")
        # met_tito set as the talk starts (a deed never waits in a later beat: leaving the room would lose it), and
        # the hover name follows it (round 18: "Old man" stayed after he named himself; named_swap below)
        I('talk', [SF('met_tito'), SEQ(BEAT(SAY("Hello! I came down in a plane, the yellow one in the trees. Nell Ferris.")),
                                       BEAT(TITO(TITO_INTRO), after_voice=True, wait=0.3),
                                       BEAT(TITO_TALK, after_voice=True))], [NF('met_tito')]),
        I('talk', TITO_TALK, [F('met_tito')]),
        I('hand', SAY("I shake his hand. It's like shaking a tree root.")),
        U('bananas', TITO("Thank you, no. I have more than the monkeys.")),
        U('mirror', TITO("Ah, you got it back. Good. Keep it in your pocket, not in the sun.")),
        U('machete', TITO("A good machete. Keep it sharp, keep it dry.")),
        U('liana', TITO("Good bejuco. Round the ceiba, two turns, and a knot that does not slip.")),
        U('ocote', TITO("Good ocote. That will burn all day.")),
        U('torch', TITO("Now you can see in the dark. Go well.")),
        U('lighter', TITO("No gas? Then you need comején. The termite house.")),
        U('tube_creek', TITO("Not on my smudge, señora. It smokes, it does not boil. Make your own fire.")),
    # round 17: (296, 540) is inside the smudge's cut, so the floor snap stood her at (264, 552), right in front of him
    # and over his figure; she talks to him across the smudge from the floor's right side, where she arrives
    # round 19 (the panel: "Hello!" said from three figure widths off): she steps to the floor's left tip, by the
    # smudge's back edge, the nearest open ground to his boards, and a talk walks her there first (talk_range is
    # measured to that spot, so 16: from where she comes in, (403, 477), 42 units off, she still walks over)
    ], walk_to=(362, 468, 'left'), talk_range=16,
        fallbacks={'use_item': ["He looks at the {item} politely and shakes his head."]}),
    # Dec 22 2026 (the owner: "Old man is like superimposed on top of a tree"): he sits on the platform's clear boards
    # between the cohune trunk (x about 167-195) and his pot, not over the trunk; her spots step right to match
    prop('tito_sprite', 'Old man', 240, 465, S('tito', pass_through=True, filter='brightness(0.7) saturate(0.9)',
                                               speaker='tito', talk_overlay=TITO_MOUTH)),
    obj('champa', 'Shelter', 'A palm-thatch shelter on stilts.', 80, 110, 320, 200, [
        I('look', LESSON("His shelter stands on poles, a yard off the ground: snakes, ants and floods go under "
                         "it. A hammock, a sleeping mat, an iron pot. Everything he needs, and none of it on the "
                         "ground.", 'lesson_shelter')),
        I('hand', SAY("It's his house. I'm not going to rummage in it.")),
    ], look_range=False, walk_to=(380, 466, 'up')),   # behind the fire, clear of Tito (round 17: the floor stops at the ring)
    obj('smudge', 'Smudge fire', 'A smoldering smudge in front of the shelter.', 300, 475, 80, 60, [
        I('look', SAY("A smudge: termite nest smoldering on three logs, more smoke than fire. It keeps the "
                      "mosquitoes off. It wouldn't boil an egg.")),
        I('hand', SAY("Warm, smoky, and his.")),
        U('tube_creek', SAY("It's a smudge, all smoke and no flame. I'd be waiting till Thursday.")),
        U('ocote', SAY("Ocote needs a real flame, and this is all smoke. I'll light it at my own fire.")),
        U('tinder', SAY("That's what he burns already. I'll keep mine.")),
    ], walk_to=(404, 474, 'left')),
    obj('ceiba', 'Ceiba', 'A huge pale ceiba at the lip of the gully.', 400, 0, 170, 440, [
        I('look', SAY("A ceiba, smooth and gray, with buttresses like walls. My hand line is tied round it, two "
                      "turns and a bowline."), [F('line_tied')]),
        I('look', SAY("A ceiba right at the lip of the gully, roots like walls. Nothing in this forest is more "
                      "firmly planted.")),
        I('hand', SAY("Smooth and cool. Strong enough to hang the Cub from.")),
        # round 18 (the panel: the rope simply appeared): she reaches up and takes the turns round the trunk, kneels
        # to tie the bowline, and the line is there as the knot is made (presentation only: the deeds as before)
        # polish round 3 (the Polish Lead: she reached high above where the turns go, the turns popped on mid-kneel,
        # and the kneel cut to standing 35 units to the right of where she then stood): she walks straight to her spot
        # a step off the trunk (in place, from wherever she is) and passes the turns round it with her arm out at
        # their height (hand_out), the line there as the second turn and the bowline are made; she ends where she
        # stands, looking at her knot (presentation only: the deeds as before)
        U('liana', [TRAVERSE([(388, 472)], None, 'walk', from_here=True, facing='right',
                             then=[{'type': 'play_pose', 'facing': 'right', 'steps': [
                                       {'sprite_set': 'hand_out', 'seconds': 1.0},
                                       {'sprite_set': 'hand_out', 'seconds': 1.0,
                                        'effects': [REM('liana'), SF('line_tied'), SCORE('line', 2)]},
                                       # polish round 4 (the Polish Lead: "I throw the coil down the bank" and the
                                       # line just appeared): her arm up, then out, the coil flying from her hand
                                       # down the bank, and the line lies there as it lands
                                       # polish round 5: the wind-up is the arm half raised and drawn back (it
                                       # was the high reach, read as a palm on the bark), the coil away from her
                                       # fist as the arm swings out
                                       {'sprite_set': 'reach_half', 'seconds': 0.3},
                                       {'sprite_set': 'hand_out', 'seconds': 0.7,
                                        'effects': [SHOW('liana_coil'),
                                                    MOVE_OBJ('liana_coil', list(COIL_THROW), 0.7,
                                                             hide_at_end=True)]},
                                       {'sprite_set': 'hand_out', 'seconds': 0.6, 'effects': [SHOW('hand_line')]}],
                                   # polish round 5 (the Polish Lead: she finished the line side-on, mouth
                                   # still, for 5 s): the knot made, she turns to us for the rest of it
                                   'then': [{'type': 'set_character', 'facing': 'down'}]}]),
                    SAY("Two turns round the ceiba and a bowline, the way Pruitt drilled it into us at Albrook. I throw "
                        "the coil down the bank. A hand line, down the mud and across.")], in_place=True),
        U('machete', SAY("No. That tree is my anchor.")),
    ], walk_to=(423, 472, 'right'), look_range=False),
    obj('gully', 'Gully', 'A steep, muddy gully with a stream at the bottom.', 470, 400, 260, 280, [
        I('look', SAY("Ten feet of red mud, near enough straight down, and a stream at the bottom. I could get "
                      "down it. I'd never get back up.")),
        *WARNED('gully_warned', [SAY("I sit on the lip with my heels in the mud, and feel it start to go. I grab "
                                     "the ceiba's root and haul myself back. Without a line I'd be at the bottom "
                                     "till the rainy season ends.")],
                DEATH("I sit on the lip and let go. The mud takes me down like a slide, and the stream at the bottom "
                      "is deeper than it looked.", "Mud Season",
                      "Ten feet of soap down and ten back up, and no line. The rain came in the afternoon. Tie a "
                      "liana round the ceiba first: a hand line, down and across.", cue='shake',
                      go=[(520, 500)], facing='right', via=([(548, 536), (590, 600)], 0.8, 'slide'),
                      sets=[('mired', None)], quick=True),
                verbs=('move', 'hand'), when=[NF('line_tied')]),
        I('move', CROSS), I('hand', CROSS),
        U('liana', SAY("Tied to what? It needs an anchor at the top. Something rooted.")),
        U('bamboo_tube', SAY("I'll fill it at the creek by the crash. That stream is half mud.")),
    ], walk_to=(420, 474, 'right'), look_range=False),
    # after the gully, so the rope is on top of the gully's box once it's tied
    obj('hand_line', 'Hand line', 'My liana hand line, tied round the ceiba.', 535, 380, 190, 80, [
        I('look', SAY("My hand line, tied round the ceiba and down across the gully.")),
        I('move', CROSS), I('hand', CROSS),
        U('machete', SAY("Cut my own line? Not while I need it.")),
    ], walk_to=(420, 472, 'right'), visible=False, look_range=False, exit_arrow='right',   # across the gully
    ),
    prop('liana_coil', 'Liana', *COIL_THROW[0], S('liana_coil', pass_through=True), visible=False),
    # the turns and the knot, there as she ties them (line_tied, set on that beat); the rest of the line with the coil
    prop('liana_turns', 'Hand line', GULLY['anchor'][0], GULLY['anchor'][1], S('liana_turns', pass_through=True),
         layer='floor', visible_when=[F('line_tied')]),
    # the line on the ground, shown with it (build_gully.py)
    prop('liana_laid', 'Hand line', GULLY['anchor'][0], GULLY['anchor'][1], S('liana_laid', pass_through=True),
         layer='floor', visible_with='hand_line'),
    obj('far_trail', 'Trail beyond', 'The trail climbing beyond the gully.', 780, 140, 170, 260, [
        I('look', SAY("Beyond the gully the trail climbs toward the sunny ridge.")),
        I('move', SAY("The gully's in the way. Ten feet of mud down, ten up."), [NF('line_tied')]),
        I('hand', SAY("The gully's in the way. Ten feet of mud down, ten up."), [NF('line_tied')]),
        I('move', CROSS), I('hand', CROSS),
    ], walk_to=(420, 472, 'right'), look_range=False, color=NAV_COLOR),
    exit_obj('trail_to_crash', 'Back down to the crash', 'The trail back down to the Cub.', (140, 600, 320, 120),
             (420, 530, 'down'), [VIEW('crash', at=(485, 494))]),
    exit_obj('trail_to_chicle', 'Path behind the shelter', 'A path behind the shelter, into the trees.',
             (0, 360, 110, 320), (362, 466, 'left'), [VIEW('chicle', at=(470, 598))]),
]

# ── the ridge: the ocote stump, the red berries ──────────────────────────────────────────────────────────────────
BERRY_DEATH = DEATH("I eat a handful. Sweet, then bitter. Then my tongue goes numb.", "Pretty Berries",
                    "You broke Pruitt's first rule of food: never eat what you can't name. There were wild bananas by "
                    "the creek, and you knew their name.", sets=[('poisoned', None)])
# the ridge's two amber-hearted stumps answer alike (round 17: the second, at the right edge, said nothing of ocote)
# round 21 (the panel: the stump stayed pixel for pixel the same after "a split stick of heartwood comes away"): the
# split sets `<stump>_split`, and the stump shows its notch and its heart gone to amber pitch (build_sprites.py
# stump_split, drawn over the painting)
STUMP_ANSWERS = lambda id: [
        I('look', SAY("A lightning-burned pine stump. The heartwood is soaked amber with resin: ocote, fatwood. "
                      "Every market from here to Guatemala City sells it for kindling.")),
        I('hand', SAY("Sticky, and it smells like turpentine. The machete will split it.")),
        U('machete', SAY("I have a good stick of it already."), [ANY(HAS('ocote'), HAS('torch'))]),
        U('machete', SAY("My arms are lead. Something to eat first."),
          [{'type': 'meter_below', 'meter': 'energy', 'threshold': 2}]),
        U('machete', [ADD('ocote'), SF(f'{id}_split'), ENERGY(-1), *SFX('chop'),
                      SAY("Ten minutes of hacking and a split stick of heartwood comes away, heavy and sticky. That "
                          "will burn.")]),
        U('lighter', SAY("Sparks bounce off it. Fatwood needs a flame to start, then it won't stop.")),
]
ridge_objs = [
    obj('stump', 'Burnt stump', 'A charred pine stump, its heart glistening with resin.', 460, 250, 140, 280,
        STUMP_ANSWERS('stump'), walk_to=(640, 525, 'left')),
    prop('stump_split', 'Burnt stump', 538, 416, S('stump_split', pass_through=True), visible_when=[F('stump_split')]),
    # round 22 (the panel: the painted hearts glowed like embers): weathered grey wood with one resin streak until split
    prop('stump_whole', 'Burnt stump', 538, 416, S('stump_whole', pass_through=True), visible_when=[NF('stump_split')]),
    obj('berries', 'Red berries', 'A bush hung with shiny red berries.', 690, 360, 270, 190, [
        I('look', SAY("Shiny red berries, and plenty of them. I don't know what they are. That's all I need to "
                      "know about them.")),
        I('hand', [SF('berries_warned'),
                   SAY("I've got a handful halfway to my mouth before I remember: never eat what you can't name. "
                       "The birds haven't touched them, either.")], [NF('berries_warned')]),
        I('hand', BERRY_DEATH),
        U('bamboo_tube', SAY("I'm not collecting them for later either.")),
    ], walk_to=(680, 585, 'right'), look_range=False),
    # after the berries, so the stump takes the clicks on its own trunk
    obj('stump_east', 'Burnt stump', 'Another charred pine, amber at its heart.', 868, 470, 92, 136,
        STUMP_ANSWERS('stump_east'), walk_to=(768, 616, 'right')),
    prop('stump_east_split', 'Burnt stump', 930, 552, S('stump_east_split', pass_through=True),
         visible_when=[F('stump_east_split')]),
    prop('stump_east_whole', 'Burnt stump', 930, 552, S('stump_east_whole', pass_through=True),
         visible_when=[NF('stump_east_split')]),
    obj('dead_pines', 'Burnt pines', 'Tall, black, dead pines.', 0, 0, 960, 220, [
        I('look', SAY("Old pines, killed by lightning years ago and still standing. From the top of the fig they "
                      "looked like burnt matches.")),
        I('hand', SAY("Charcoal to the core, and a long way up.")),
    ], look_range=False),
    obj('valley', 'The valley', 'Blue hills to the north.', 470, 235, 300, 60, [
        I('look', SAY("Blue hills, one behind the other. Somewhere at their feet is the river.")),
    ], look_range=False),
    exit_obj('ridge_to_cave', 'Path down', 'A path down the far side of the ridge, toward a cliff.',
             (70, 350, 190, 115), (180, 475, 'left'), [VIEW('cave', at=(290, 570))], arrow='left'),
    exit_obj('ridge_to_trail', 'Back to the gully', 'The path back to the hand line.', (840, 610, 120, 110),
             (860, 650, 'down'),
             # the way back is played on screen like the way over (Dec 18 2026): she comes in on the far bank and
             # goes down her line, across the stream and up to the ceiba, the crossing's path in reverse
             [ENERGY(-1), VIEW('trail', at=(436, 474), walk_in=False), *CROSS_BACK,
              IF([F('met_tito')], [SAY("Back down my line, across the stream, and up to Tito's side.")],
                 [SAY("Back down my line, across the stream, and up to the old man's side.")])], arrow='down'),
]

# ── the cave: light, water, and the draft ────────────────────────────────────────────────────────────────────────
def _through(line, first):
    # round 19 (the panel: "the flame leans ahead" was said over an upright flame): at the opening she holds the
    # torch out and the flame leans into the dark (the passage's torch_lean pose), then carries it in
    walk_in = TRAVERSE([(352, 512), (420, 505), (415, 480)], 1.8, 'walk', hide_at_end=True,
                       then=[CUE('fade_to_black', seconds=1.0, hold=2.4, fade_back=1.0),
                             DELAY(1.2, [VIEW('river', at=(220, 540))])])
    return [*([SF('cave_known')] if first else []),
            play_pose(steps=[pose_step('passage_torch_lean', 1.4)], then=[walk_in]),
            SAY(line)]


# the boiled water is asked for the first time only: once she knows the way, a dry crossing never strands her
INTO_CAVE_AGAIN = _through("Back into the dark the way I know, the flame leaning ahead of me, out to the river.", False)
INTO_CAVE = _through("Into the dark with the stream at my feet. The flame leans ahead of me the whole way, and the "
                 "water talks to itself. Then daylight, and a sound like wind: a big river.", True)
cave_objs = [
    obj('passage', 'Stream passage', 'A wide, low black opening that the stream runs into.', 340, 355, 140, 110, [
        I('look', SAY("The way I know now, and no need to carry water for it: the river's at the other end. The "
                      "flame still leans in, hard."), [HAS('torch'), F('cave_known')]),
        I('look', SAY("Where the stream goes in. I hold the torch up: the flame leans into the dark, hard. The air "
                      "is going somewhere, and so is the water."), [HAS('torch')]),
        I('look', SAY("The stream runs into a low black opening. Black as the inside of a boot.")),
        I('move', SAY("Not without a light. I'd be crawling blind beside running water."), [NHAS('torch')]),
        I('hand', SAY("Not without a light. I'd be crawling blind beside running water."), [NHAS('torch')]),
        *[I(v, SAY("Not without water I trust. Tito said the dark is longer than it looks. Boiled water in the "
                   "bamboo first."), [NHAS('tube_boiled'), NF('cave_known'), F('met_tito'), F('asked_river')])
          for v in ('move', 'hand')],
        *[I(v, SAY("Not without water I trust. A dark that long, and no telling how far. Boiled water in the "
                   "bamboo first."), [NHAS('tube_boiled'), NF('cave_known')]) for v in ('move', 'hand')],
        I('move', INTO_CAVE_AGAIN, [F('cave_known')]), I('hand', INTO_CAVE_AGAIN, [F('cave_known')]),
        I('move', INTO_CAVE), I('hand', INTO_CAVE),
        U('torch', SAY("I hold the torch at the opening. The flame bends inward, toward the dark. Moving air: "
                       "there's another way out at the other end.")),
    ], walk_to=(352, 512, 'right'), color=NAV_COLOR),
    obj('crack', 'Narrow crack', 'A narrow, tall, dry crack in the rock.', 575, 250, 50, 200, [
        I('look', SAY("A narrow crack. I hold the torch to it and the flame stands straight up: dead air. A dead "
                      "end."), [HAS('torch')]),
        I('look', SAY("A narrow, dry crack going back into the rock.")),
        *WARNED('crack_warned', [SAY("I take three steps in. The flame stands up straight and shrinks, and my head "
                                     "goes light. Dead air, dead end. I back out and breathe.")],
                DEATH("I squeeze in further, past where I turned back. The flame shrinks to a blue bead, my head "
                      "swims, and the walls lean in to meet me.", "Dead Air",
                      "The flame stood straight up and you went in anyway. Still air in a cave is bad air. The torch "
                      "leans toward the way out: the stream passage.", cue='dim', sets=[('dead_air', None)]),
                verbs=('move',), when=[HAS('torch')]),
        I('move', SAY("Into a crack in the dark? Not without a light.")),
        I('hand', SAY("Dry rock, cool and still.")),
        U('torch', SAY("The flame stands straight up. No draft: it goes nowhere.")),
    ], walk_to=(528, 522, 'right')),
    obj('cave_stream', 'The stream', 'The stream running into the cave.', 600, 530, 200, 85, [
        I('look', SAY("My creek, or its cousin, running into the hill. Follow the water.")),
        I('hand', SAY("Cold. Not raw, Nell.")),
        U('bamboo_tube', [REM('bamboo_tube'), ADD('tube_creek'), *SFX('splash'),
                          SAY("I fill the bamboo. It'll need boiling, same as the other.")]),
    ], walk_to=(590, 580, 'right'), look_range=False),
    obj('stalactites', 'Stalactites', 'Stone teeth hanging from the arch.', 330, 80, 310, 190, [
        I('look', SAY("Limestone teeth over the mouth, dripping. This whole hill is limestone, hollow as a "
                      "sponge.")),
    ], look_range=False),
    exit_obj('cave_to_ridge', 'Back up to the ridge', 'The path back up to the ridge.', (0, 400, 195, 300),
             (285, 570, 'left'), [VIEW('ridge', at=(200, 480))]),
]

# ── the river: the signal and the rescue ─────────────────────────────────────────────────────────────────────────
# round 19 (the panel: its mark at (430, 410) was right behind her spot at the fire, so the hull covered her from
# head to chest and her mirror aimed past it at the fire): as the smoke goes up she steps back from the fire to her
# mark on the bar's left end (LAUNCH_MARK, facing the river), and the launch comes on to idle in the near water
# between her and the smoke, clear of her figure (the validator's opt-in `move near` lint checks both)
# round 21 (the panel: its run-in to the bar moved about 16 game pixels, and read as no run at all): it idles further
# out and up the river, (466, 400), left of the smoke column (x 492 and on), so it has 58 game pixels of water to run
# in along to the bar
LAUNCH_AT = (466, 400)
LAUNCH_MARK = (195, 562, 'right')
# round 18 (the owner: "come in from the kind of the middle where the river goes into the back, and have him kind of
# snake through and get larger as he approaches us"): small where the river bends out of the trees, then along its bends (right, back left, in to its mark) in one run,
# growing through its drawn sizes (build_sprites.py launch_w*, move_object `size`) to its full size at its mark, in
# 3.8 s (was 5 s straight in from the left). One run, not a leg per bend: between chained runs the object is drawn
# for a frame at its own (full) size.
# round 19 (the panel: one kink): it snakes down the channel in five bends, each a little wider as it comes on
LAUNCH_FROM = (452, 312)
LAUNCH_PATH = [(478, 324), (436, 338), (486, 356), (412, 376), (428, 390), LAUNCH_AT]
LAUNCH_IN = [SHOW('launch'),   # no motor sound (owner, Dec 26 2026: the 6 s engine grind was out of place)
             MOVE_OBJ('launch', LAUNCH_PATH, 4.6, facing='right', size=(0.21, 1.0),
                      then=[HIDE('launch'), SHOW('launch_look'), SF('launch_here')])]
SMOKE = [REM('green_leaves'), SF('smoke'), SCORE('smoke', 1), *SFX('smoke_hiss'),
         SEQ(BEAT(SAY(SMOKE_LINE, 'smoke', lock=True)),
             BEAT(IF([{'type': 'view_is', 'view': 'river'}],
                     [TRAVERSE([LAUNCH_MARK[:2]], 1.6, 'walk', from_here=True,
                               then=[{'type': 'set_character', 'sprite_set': 'idle', 'facing': 'right'}])]),
                  after_voice=True, wait=0.4),
             BEAT(*LAUNCH_IN, wait=2.1),
             BEAT(SAY(LAUNCH_LINE, 'launch', lock=True), wait=4.0), in_view=False)]
def EP(text, **kw):
    """A win-card epilogue part in her voice: its take by exact text (voices.json) once recorded."""
    return {**kw, 'text': text, **({'voice': VOICES[text]} if text in VOICES else {})}


WIN_CARD = WIN('Follow the Water', WIN_LINE, image='backgrounds/win.webp', celebrate=False,
               voice_parts=True,   # her line, then each shown part in its own take, then the narrator's close
               epilogue=[EP("On Thursday a mule train came out of the hills with Don Tito walking at its head. He "
                            "had my plane's number written on his hand.", when=[F('met_tito')]),
                         EP("Somewhere up that trail, a man had been boiling coffee the whole time. I'd have liked "
                            "to meet him.", when=[NF('met_tito')]),
                         EP("The mail went out on Friday. All of it.", when=[HAS('mail_sack')]),
                         EP("The mail went out on Friday, all but one sack. It's still up that lane somewhere.",
                            when=[NHAS('mail_sack')]),
                         # the narrator closes the book, as he opened it (owner, Dec 19 2026: the Sierra bookend)
                         {'text': WIN_NARRATOR, 'narrator': True,
                          **({'voice': NV('win_narr', WIN_NARRATOR)} if NV('win_narr', WIN_NARRATOR) else {})}],
               **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}),
               **({'sound': 'audio/win.mp3'} if have('audio/win.mp3') else {}))
HAIL_LINE = "Here! Over here!"
# round 21: from its idle out in the river (LAUNCH_AT) it runs in along the near water to a hull's length off her bar,
# its bow clear of her (x 345 and on), throwing a bow wave and a wake (build_sprites.py launch_foam: a floor-layer
# sprite run along the same path, FOAM_DROP game pixels lower, under the hull)
# round 24 (the panel: it moved only from x 424 to 356 and she never went to it, though design.md says she does): it
# runs all the way in, its bow nosing onto the gravel at the bar's near end (LAUNCH_BEACH, the bar's edge about y 455
# there), and she walks down from her mark to meet it at the water's edge (MEET_AT), in front of its bow
# polish round 3 (the Polish Lead: the hull's foot came to rest on the gravel and she stood in front of the boat, the
# card kept that frame): the run ends a hull's draught out in the shallows, its foot 14 units up the water from the
# bar's edge, and she walks down to the water a step left of its bow, clear of the hull (build_win_card.py reads both)
LAUNCH_BEACH = (352, 440)
LAUNCH_WAVE_PATH = [(430, 414), (400, 426), (374, 434), LAUNCH_BEACH]
LAUNCH_RUN = 3.6
MEET_AT = (226, 508, 'right')
FOAM_DY = 8                                    # build_sprites.py FOAM_DROP: 3 game pixels under the hull's foot
# round 20 (the panel: on "Here! Over here!" she stood idle, arms down, while the launch ran in): she waves through her
# call, the launch's run and the dip to black, until the card covers her (five waves of the arm, about 7.5 s: the call
# about 1.9 s, the run 3 s, the fade 1.4 s and its hold)
# round 24: three waves (about 4.5 s: her call and most of his line), then she walks down to the boat as it comes in
WAVE_TIMES = 2                 # polish round 3: two, so the walk down is over well inside his line
WAVE = {'type': 'play_pose', 'steps': [{'sprite_set': 'wave', 'seconds': ANIM('wave')}] * WAVE_TIMES, 'facing': 'right',
        'then': [TRAVERSE([MEET_AT[:2]], None, 'walk', from_here=True, facing=MEET_AT[2],
                          then=[{'type': 'set_character', 'sprite_set': 'idle', 'facing': MEET_AT[2]}])]}
# round 22 (the panel, REAL film 088: the flash came after she had lowered the mirror, a 2.6 s aim under a 7.4 s
# line): the flash lands on "him", the line's last word (a mark in the take, audio/voice/marks.json), and the aim is
# held until the flash has faded (MIRROR_HOLD, read by pose_props for the launch)
FLASH_AT = voicekit.marks(os.path.join(SCN, 'audio', 'voice'))('nell_5f693825', 'him')
FLASH_CUE = 0.6
MIRROR_HOLD = round(FLASH_AT + FLASH_CUE, 2)
HAIL_AFTER = round(FLASH_CUE + 0.1, 2)
# round 24: the dip to black waits, after his line, until she has walked down to the boat: three waves from her call
# (BEAT wait HAIL_AFTER), then the walk; his line starts after her 1.9 s call and runs about 4.1 s
# round 30 (the panel: a click 0.8 s into the boatman's line cut his take, the dip to black came 1 s after it and her
# walk down to the boat played under the black, never seen): the dip waits for the picture, not the words. Its beat is
# timed from the boatman's beat with a plain `wait` (a skip cuts a voice, never a wait), long enough for her three
# waves and her walk to MEET_AT to be over and the launch to be in even when her hail was skipped at once (the
# boatman's beat then comes 0.1 s into the wave); with no clicks it comes about 1.7 s after his line ends. The moment
# stays a locked one all the while (beats still to come), so a click in the hold is held for the card.
WALK_DOWN_S = round(1.5 * float(np.hypot(MEET_AT[0] - LAUNCH_MARK[0], MEET_AT[1] - LAUNCH_MARK[1]))
                    / PACE['walk_speed'], 2)   # her walk down to the boat, with room for the depth's slower pace
MET_REST = 0.4                                  # she stands by the bow a beat before the dip
HAIL_S = voicekit.seconds(V('hail', HAIL_LINE), SCN) if V('hail', HAIL_LINE) else 1.9
BOATMAN_S = voicekit.seconds(V('boatman', BOATMAN_LINE), SCN) if V('boatman', BOATMAN_LINE) else 4.1
# polish round 3 (the Polish Lead: 1.5-3 s with no line before the dim): the dip comes 0.3 s after his voice ends when
# nothing is skipped; still a plain `wait` from his beat (a click on his line doesn't bring it early), and never before
# the picture is over (her waves and walk, counted from her hail's end, and the launch's run)
PICTURE_S = WAVE_TIMES * ANIM('wave') + WALK_DOWN_S + MET_REST
# polish round 5 (the Polish Lead: about 3 s from his last word to the card, half of it black): the dip starts 0.1 s
# after his voice ends (so the card never waits for his line; still never before the picture is over), with a quicker
# fade (DIP_FADE), and the card comes as the black lands (CARD_AFTER_DIP); the hold is only how long the black would
# last, the card keeps it under itself
DIP_WAIT = round(max(BOATMAN_S + 0.1, PICTURE_S - HAIL_S - 0.1, LAUNCH_RUN + MET_REST), 2)
DIP_FADE, DIP_HOLD, CARD_AFTER_DIP = 0.9, 0.6, 1.0
# with her hail skipped at once his beat starts 0.1 s into the wave: the dip must still wait for the picture
assert DIP_WAIT + 0.1 >= PICTURE_S, (DIP_WAIT, PICTURE_S)
# round 23 (the panel: the flash was a faint warm lift of the whole frame): a star of sun opens on her mirror's glass
# and a patch of light sits on the boatman's face (build_sprites.py mirror_glint, flash_spot), each held a moment and
# gone (a run on the spot with hide_at_end: the object is hidden again as the run ends). The mirror's glass is read
# off the aim sheet (its brightest pixels) and the face off the launch's (its skin under the awning).
def _sheet_point(name, pick):
    a = np.array(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA')).astype(int)
    fw = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json')))['frame_width']
    a = a[:, :fw]
    ys, xs = np.nonzero(pick(a))
    return float(np.median(xs)) + 0.5 - fw / 2, a.shape[0] - (float(np.median(ys)) + 0.5)   # from the feet, grid px


_GX, _GY = _sheet_point('nell_mirror_r', lambda a: (a[..., 3] > 0) & (a[..., :3].min(2) > 170))
_FX, _FY = _sheet_point('launch_wave', lambda a: (a[..., 3] > 0) & (a[..., 0] > 150) & (a[..., 0] > a[..., 1] + 20)
                        & (a[..., 1] > a[..., 2] + 10) & (np.arange(a.shape[0])[:, None] > 10)
                        & (np.arange(a.shape[0])[:, None] < 22) & (np.abs(np.arange(a.shape[1])[None, :] - 51) < 6))
GLINT_AT = (round(LAUNCH_MARK[0] + _GX * 2), round(LAUNCH_MARK[1] - (_GY - 7.5) * 720 / 270))
FACE_AT = (round(LAUNCH_AT[0] + _FX * 2), round(LAUNCH_AT[1] - (_FY - 4) * 720 / 270))   # the launch idles at LAUNCH_AT
FLASH_GLINTS = [SHOW('mirror_glint'), MOVE_OBJ('mirror_glint', [GLINT_AT], 1.0, hide_at_end=True, fade_out=0.3),
                SHOW('flash_spot'), MOVE_OBJ('flash_spot', [FACE_AT], 1.6, hide_at_end=True, fade_out=0.5)]
FLASH = [SF('flashed'), SCORE('flash', 2),
         # round 29 (the panel: a Look on her at "Here! Over here!" was answered with her own Look, the boatman's
         # line never came and the card came early): the finale is a locked moment, every line `lock_input`, so a
         # click on her or the floor only skips the line being said, and a click on a thing waits for the card
         SEQ(BEAT(SAY(FLASH_LINE, 'flash', lock=True)),
             # round 25 (the panel: an uneaten anona sat on the launch's hull once it had run in to the bar): the
             # fruit goes under the flash's white, the game's last deed (nothing reads it after: the win follows)
             BEAT(CUE('flash', seconds=FLASH_CUE, color=[255, 250, 220]), *SFX('horn'), HIDE('launch_look'),
                  HIDE('anona'), SHOW('launch_wave'), *FLASH_GLINTS, at_voice=FLASH_AT),
             # round 23 (the panel: his "Hold on, I'm coming in!" came before her "Here! Over here!", and she stood
             # idle 2.8 s between the aim and the wave): the aim ends as the flash fades and she waves and shouts at
             # once; he answers her, and the launch runs in on his line
             BEAT(WAVE, SAY(HAIL_LINE, 'hail', lock=True), wait=HAIL_AFTER),
             BEAT(SAY(BOATMAN_LINE, 'boatman', lock=True, speaker='boatman'),
                  MOVE_OBJ('launch_wave', LAUNCH_WAVE_PATH, LAUNCH_RUN), SHOW('launch_foam'),
                  MOVE_OBJ('launch_foam', [(x, y + FOAM_DY) for x, y in LAUNCH_WAVE_PATH], LAUNCH_RUN,
                           hide_at_end=True, fade_out=0.6),
                  after_voice=True, wait=0.1),
             # round 24 (the panel: the dip to black came back up on the same shot before the card, which read as a
             # bug): once she has met the boat the picture goes to black and the card comes in the black (the fade
             # back runs behind the card); round 25 (the panel: the room brightened behind the card about 1.5 s
             # later): a game that ends in the black now keeps it under the card (the player, fadeCue.ts holdsBlack)
             BEAT(CUE('fade_to_black', seconds=DIP_FADE, hold=DIP_HOLD, fade_back=0.8), wait=DIP_WAIT),
             BEAT(WIN_CARD, wait=CARD_AFTER_DIP), in_view=False)]
# the fer-de-lance asleep at the foot of the heap (owner, Dec 17 2026: danger): seen in the Look, warned on the first
# reach, a bite on the second. Rapping the heap with the machete from the near end sends it off to the river.
SNAKE_HERE = NF('snake_gone')
CANE_SNAKE_LINE = "Not with a fer-de-lance coiled a few feet from the cane. The snake first, then the leaves."
# the bite is staged on her own `bitten` set (the snake composed at her side, build_sprites.py): she walks round to
# stand just right of where it lies, facing it, so the drawn snake lands on the real one's spot (660, 470)
# round 24 (the panel: she walked through the heap and stood on the snake's spot, the snake gone behind her): the spot
# is worked out from where the snake really lies (SNAKE_AT; it was still read from an older place, 24 units off), so she
# stops at its right, facing it, the drawn coil exactly on the real one and none of her over it; the walk there runs
# below the heap (build_floors.py cuts the heap to its painted foot)
SNAKE_AT = (684, 486)                       # on the pale gravel just past the heap's right end, where its dark back reads
_SN = NELL['poses']['bitten']['snake']
# round 25 (the panel: from the river's way in she still walked along the logs' feet, through the heap, and her
# torso crossed the coil before she knelt on its far side): every reach at the snake is made from the near side, in
# front of the heap's right-hand end. She walks round well in front of the heap (on the open gravel the floor reaches
# below it, build_floors.py; round 28: the floor's own path, no waypoint) and kneels at SNAKE_KNEEL facing right, her hand on the heap's end
# and the coil just behind it, up the gravel: her head stays left of the coil's left edge (659, or 641 reared) and
# below its foot band is all of her that shares its height, so no frame of her crosses it from any start (the
# arrival, the view spot and every stand spot: tools/lint/walk-through.mjs)
# round 26 (the panel: "I reach for the heap and stop with my hand an inch away" played with her hand on empty gravel,
# the heap behind her and the reared snake 130 units up and to the right): she kneels flush to the heap's foot, just
# left of its right-hand tips (the floor comes up to the logs' painted foot there, build_floors.py), so her hand ends
# under the tips; at the warning the coil pours down off its spot to REAR_AT, just past the tips, and rears at her
# hand, then slides back home once she is clear (snake_rear, snake_slide). The bite comes the same way.
# Dec 27 2026 (the owner: "shouldnt be able to walk so close to the snake"): while the snake lies there the floor ends
# at the heap's middle (build_floors.py river_snake), so the warning's kneel is in front of the heap's middle, her hand
# under its logs' foot (620), and the coil comes out past the right-hand tips to rear at her hand (REAR_AT, the same
# offset from the kneel as before); she backs down-left from it (RECOIL_AT), where the cane's Hand stands her too
SNAKE_KNEEL = (540, 636)
# polish round 1 (the blade's rap stopped short of the heap's near logs, 30 units in the air): her spot at the heap's
# near end is a step closer, so the chop_down's blade tip comes down on the nearest log
DRIFT_SPOT = (382, 594, 'right')
REAR_AT = (620, 592)
RECOIL_AT = (522, 650)   # round 28: where she stands after the warning, a step down from the kneel (Dec 27 2026: left)
# the strike: she is bitten where she kneels; the drawn coil of her `bitten` set lies at her right, so the snake
# first pours down off the heap's end to that spot (snake_slide), then the set plays (it was staged on the coil's far
# side, which she reached by crossing in front of it)
# polish round 3 (the Polish Lead: curled up at SNAKE_KNEEL she lay against the heap's right front tips, read as fallen
# under them): the bite is played a step right of and below the warning's kneel, on the open gravel clear of the tips
BITE_KNEEL = (614, 614)
BITE_COIL = (round(BITE_KNEEL[0] + _SN[0] * 2), round(BITE_KNEEL[1] - _SN[1] * 720 / 270))
# ... and the lit torch, which her kneel and bitten sets don't draw, is stuck upright in the gravel behind her as she
# goes down (build_sprites.py torch_planted), there through the bite and under the card
# polish round 4: 14 units further left (its flame stood against the heap's dry tips, which never caught), on the open
# gravel behind her back boot
TORCH_PLANTED_AT = (BITE_KNEEL[0] - 68, BITE_KNEEL[1] - 8)
PLANT_TORCH = {'type': 'conditional_effect', 'when': [HAS('torch')], 'then': [SHOW('torch_planted')]}
SNAKE_STRIKES = [HIDE('snake'), SHOW('snake_slide'),
                 MOVE_OBJ('snake_slide', [SNAKE_AT, REAR_AT, BITE_COIL], 0.7, facing='left', hide_at_end=True)]
# the warning's coil: down off its spot to the heap's end as she kneels, rearing there (snake_rear, the sheet's last
# four columns), then back home after she recoils (presentation only: snake hidden and shown again, the same as before)
REAR_COMES = [HIDE('snake'), SHOW('snake_slide'),
              MOVE_OBJ('snake_slide', [SNAKE_AT, REAR_AT], 0.6, facing='left', hide_at_end=True,
                       then=[SHOW('snake_rear')])]
REAR_GOES = [HIDE('snake_rear'), SHOW('snake_slide'),
             MOVE_OBJ('snake_slide', [REAR_AT, SNAKE_AT], 1.1, facing='right', hide_at_end=True, then=[SHOW('snake')])]


def SNAKE_ROUND(then, facing='right', to=SNAKE_KNEEL):
    """From wherever she stands, round in front of the heap to the near side of the snake (round 25).

    Round 28 (the panel: from the cane, or where the warning left her, she walked 150 units down and left to SNAKE_WAY
    under the heap and back, a V, her legs over the front logs' tips): one walk on the floor's own shortest path to the
    kneel. The floor under the heap's left and middle now stops well in front of the logs' feet (build_floors.py), so
    from the left that path runs round below the heap as SNAKE_WAY did, and from the right it goes straight there."""
    return TRAVERSE([to], None, 'walk', from_here=True, facing=facing, then=then)


SNAKE_BITE = SEQ(BEAT(SAY("I reach past it, slow and careful, on the far side. It isn't slow, and it isn't careful.",
                          lock=True),
                      # polish round 2 (the Polish Lead: the red pulse came before she had moved): the shake and its
                      # red edge land on the strike
                      SNAKE_ROUND([{'type': 'play_pose', 'facing': 'right',
                                    # polish round 4 (the Polish Lead: she never got down to reach, and the torch
                                    # was planted while she still held it): down through the half crouch, the torch
                                    # stuck in the gravel as it leaves her hand (the crouch draws no held torch), the
                                    # reach on her kneel as the snake pours down to it, and the bite struck from that
                                    # same kneel (build_sprites.py BITE starts on the kneel's frame)
                                    'steps': [{'sprite_set': 'crouch', 'seconds': 0.25, 'effects': [PLANT_TORCH]},
                                              {'sprite_set': 'kneel', 'seconds': 0.8, 'effects': SNAKE_STRIKES},
                                              {'sprite_set': 'bitten', 'seconds': max(ANIM('bitten') + 0.6, 5.5),
                                               'at_frame': 1, 'effects': [CUE('shake', seconds=1.2)]}],
                                    'then': [HIDE('snake'),
                                             DIE("Yellow Chin", "The barba amarilla doesn't move until it does. "
                                                 "Never put a hand where a snake can reach: rap the heap with the "
                                                 "machete from the near end, and let it go.", **DEATH_SOUND)]}],
                                  to=BITE_KNEEL)),
                in_view=False)
# round 23 (the panel: a first try with fire on the heap read as a death with only an optional Look before it): the
# warning is staged: down at the heap, the snake draws back into its S with its tongue going (its sheet's last four
# columns, a one-shot play_animation: presentation only), and she flinches back from it (pose_props)
SNAKE_REARS = SF('snake_warned')
REAR_UP = {'type': 'play_animation', 'object': 'snake', 'frames': [11, 12, 13, 14, 11, 12, 13, 14], 'fps': 5}
SNAKE_WARN = [SNAKE_REARS,
              SAY("I reach for the heap and stop with my hand an inch away. Coiled just behind it, on the warm "
                  "gravel: a fer-de-lance, yellow chin and all. I take my hand back very, very slowly.")]
SHOO = [SF('snake_gone'), HIDE('snake'), SHOW('snake_slide'), SCORE('snake', 1),
        # polish round 1 (it slid off up into the cane while the line says "into the river"): it pours off the gravel
        # behind the heap's right end and into the brown water above it, a splash as it goes under
        MOVE_OBJ('snake_slide', [SNAKE_AT, (646, 452), (604, 424)], 2.4, facing='left', hide_at_end=True, fade_out=0.5,
                 then=[*SFX('splash')]),
        *SFX('chop'),
        SAY("From the near end of the heap I rap the logs with the flat of the blade, hard, at arm's length. The "
            "snake uncoils without hurrying and pours off across the gravel into the river. I wait a long minute "
            "before I breathe.")]
# polish round 2 (the Polish Lead: the second try walked her across the heap's front to its near end, then back across
# it to the snake): the bite is answered where she stands (in_place), and SNAKE_ROUND walks her once, from there, on
# the floor's shortest path to the kneel; from the warning's recoil spot that is a step or two, never past the heap
BITE_KW = {'in_place': True}
SNAKE_TRIES = [U(it, SNAKE_WARN, [SNAKE_HERE, NF('snake_warned')]) for it in ('torch', 'tinder', 'lighter', 'green_leaves')] + \
              [U(it, SNAKE_BITE, [SNAKE_HERE], **BITE_KW) for it in ('torch', 'tinder', 'lighter', 'green_leaves')]
# back through the hill: she comes out of the stream passage at the cave mouth, the way in played backwards (Dec 18
# 2026: she used to appear standing in front of the mouth)
BACK_UP_CAVE = [VIEW('cave', at=(352, 512), walk_in=False),
                TRAVERSE([(415, 480), (420, 505), (352, 512)], 1.8, 'walk', facing='down'),
                SAY("Back up through the dark, the flame leaning behind me now.")]
river_objs = [
    obj('snake', 'Snake', 'A thick brown snake, coiled on the gravel behind the driftwood.', 660, 470, 70, 30, [
        I('look', SAY("A thick brown snake coiled on the gravel just behind the driftwood: dark diamonds down its "
                      "back, a yellow chin. A fer-de-lance. Barba amarilla, they call it here. The worst snake in "
                      "Central America, asleep exactly where I need to build a fire.")),
        I('talk', SAY("Shoo. Its tongue flicks out and tastes the air between us. It isn't going anywhere.")),
        *WARNED('snake_warned', [SAY("I don't. I get as far as thinking about it, and my hand decides for me.")],
                SNAKE_BITE, death_kw=BITE_KW),
        U('machete', SHOO),
        U('torch', SAY("Fire in its face might move it, or make it angry. I'd rather it left on its own: a knock "
                       "from a distance.")),
        U('bamboo_tube', SAY("I'm not prodding a fer-de-lance with something two feet long.")),
        U('mirror', SAY("A flash in its eyes. It doesn't even blink. Snakes can't.")),
    ], walk_to=DRIFT_SPOT, look_range=False, sprite=S('snake', pass_through=False, sequence=list(range(11))),
        fallbacks={'use_item': ["Not within striking distance, not with the {item}, not with anything."]}),
    prop('snake_slide', 'Snake', 684, 486, S('snake_slide', pass_through=True), visible=False),
    # walk_to False: never clicked (pass-through), so no stand spot to reach on either river floor
    prop('torch_planted', 'Torch', *TORCH_PLANTED_AT, S('torch_planted', pass_through=True), visible=False,
         walk_to=False),
    prop('snake_rear', 'Snake', *REAR_AT, S('snake', pass_through=True, frame_rate=5, sequence=[11, 12, 13, 14]),
         visible=False),
    obj('driftwood', 'Driftwood', 'A heap of bleached driftwood on the bar.', 420, 415, 220, 170, [
        I('look', SAY("My signal fire, burning high on the open bar."), [drift_lit]),
        I('look', SAY("Termite crumbs under the driftwood, ready for a spark."), [drift_laid]),
        I('look', SAY("Driftwood, bleached and bone dry, heaped up by the last flood. Out here on the open bar, "
                      "a fire would be seen from the river. And on the gravel just behind it, by the water, something "
                      "coiled: a snake."), [SNAKE_HERE]),
        I('look', SAY("Driftwood, bleached and bone dry, heaped up by the last flood. Out here on the open bar, "
                      "a fire would be seen from the river.")),
        I('hand', SAY("Hot. I keep my distance."), [drift_lit]),
        *WARNED('snake_warned', SNAKE_WARN[1:], SNAKE_BITE, when=[SNAKE_HERE], death_kw=BITE_KW),
        *SNAKE_TRIES,
        U('machete', SHOO, [SNAKE_HERE]),
        U('machete', SAY("It's firewood already. It needs a flame, not a blade.")),
        I('hand', SAY("Dry as old bones. One flame and it'll go up.")),
        U('torch', [SS('driftwood', 'lit'), REM('torch'), SHOW('signal_fire'), SCORE('signal_fire', 2), *SFX('fire_catch'),
                    SAY("I push the torch into the heap. The dry wood catches all at once. A fire on the open bar.")],
          [ANY(drift_bare, drift_laid)]),
        U('tinder', [REM('tinder'), SS('driftwood', 'laid'),
                     SAY("I pack the termite crumbs under the driftwood.")], [drift_bare]),
        U('lighter', [SS('driftwood', 'lit'), SHOW('signal_fire'), SCORE('signal_fire', 2), *SFX('fire_catch'),
                      SAY("Sparks into the crumbs, a breath of smoke, and the driftwood catches. A fire on the "
                          "open bar.")], [drift_laid]),
        U('lighter', SAY("Sparks on bare driftwood die where they land. It needs tinder, or a flame."), [drift_bare]),
        U('green_leaves', SMOKE, [drift_lit, NF('smoke')]),
        U('green_leaves', SAY("Green leaves on cold wood just makes a pile. The fire first."), [drift_bare]),
        U('green_leaves', SAY("Light it first."), [drift_laid]),
        U('tube_creek', [REM('tube_creek'), ADD('tube_boiled'), *SFX('boil'),
                         SAY("I stand the bamboo at the edge of the fire till it boils.")], [drift_lit]),
        U('mirror', SAY("Flashing the fire? I need something to aim at.")),
    ], walk_to=DRIFT_SPOT, look_range=False, state='bare'),
    prop('signal_fire', 'Signal fire', 530, 525, S('fire_big', pass_through=True, glow=GLOW), visible=False),
    obj('cane', 'Wild cane', 'A tall clump of green wild cane.', 740, 30, 220, 520, [
        I('look', SAY("Wild cane, green and full of sap. Green leaves on a hot fire make thick white smoke, the "
                      "kind you can see for miles against the trees.")),
        I('hand', SAY("The leaves have edges like paper cuts. The machete, then.")),
        # round 30 (the panel: from the warning's spot the cut's blade came down on the reared coil, and from the
        # cane's own spot her body covered it; every way round to the cane passes in front of the coil): while the
        # snake lies there she won't swing a blade beside it, answered where she stands; the river's own hint says
        # the same ("The snake first"), and the cane's leaves are no use before the heap can be lit anyway
        U('machete', SAY(CANE_SNAKE_LINE), [SNAKE_HERE], in_place=True),
        U('machete', SAY("I've an armful already."), [HAS('green_leaves')]),
        U('machete', SAY("The smoke's going up. I don't need more."), [F('smoke')]),
        U('machete', [ADD('green_leaves'), *SFX('chop'),
                      SAY("I cut an armful of the green leaves. They're heavy with sap.")]),
    ], walk_to=(676, 560, 'right'), look_range=False,
        # round 29 (the panel: at the cane's spot her body covered the live coil until the snake was rapped): while
        # it lies there a Hand is answered from where the warning leaves her, the coil clear of her right shoulder
        walk_to_variants=[{'when': [SNAKE_HERE], 'walk_to': {'x': RECOIL_AT[0], 'y': RECOIL_AT[1], 'facing': 'right'}}]),
    obj('river_water', 'The river', 'A wide, brown, slow river.', 170, 300, 600, 115, [   # ends at the driftwood's top
        I('look', SAY("The launch, idling out there, the boatman standing, looking at my smoke."),
          [F('launch_here'), NF('flashed')]),
        I('look', SAY("The river. Brown, wide and slow, going north to the sea. People live on rivers.")),
        *WARNED('river_warned', [SAY("I step in to my ankles. The gravel shifts under my boots and the current "
                                     "leans on my shins like a dog. Too fast and too deep to swim, and there are "
                                     "crocodiles in these rivers. Back on the bar.")],
                DEATH("I wade in to my knees to wave. The gravel slides out from under me, and the river is a lot "
                      "faster than it looks from the bar.", "Brown Water",
                      "The river was always going to the sea, and now so were you. Stay on the bar and let them come "
                      "to you: fire, smoke, the mirror.", cue='shake', go=[(490, 452)], sets=[('swept', None)], quick=True),
                verbs=('move', 'hand')),
        U('mirror', SAY("Nothing out there to aim at but water."), [NF('launch_here')]),
        U('bamboo_tube', SAY("River water's worse than the creek's. My tube's for clear water.")),
    ], look_range=False),
    obj('launch', 'Launch', 'A river launch.', 220, 420, 200, 120, [
        I('look', SAY("A launch coming up the river.")),
    ], visible=False, look_range=False,
        sprite={**S('launch', pass_through=True),
                'sizes': json.load(open(os.path.join(SCN, 'sprites', 'launch_sizes.json')))}),
    obj('launch_look', 'Launch', 'The mission launch, idling in the river.', 505, 440, 200, 120, [
        I('look', SAY("The launch, idling mid-river. The boatman's standing under the awning, shading his eyes, "
                      "looking at the smoke and not at me. Against the bright gravel I'm nothing.")),
        I('talk', SAY("I shout until my throat hurts. The engine's louder than I am.")),
        I('hand', SAY("I wave both arms over my head. He's looking at the smoke. I'm a speck on a bright bar.")),
        U('mirror', FLASH, [NF('flashed')]),
        U('torch', SAY("I wave the torch. In daylight it's a smudge.")),
        U('lighter', SAY("A spark, at three hundred yards. Even I'm laughing.")),
    ], visible=False, look_range=False, sprite=S('launch_look', pass_through=False, speaker='boatman', talk_overlay=BOATMAN_MOUTH),
        walk_to=LAUNCH_MARK),
    prop('launch_wave', 'Launch', 505, 435, S('launch_wave', pass_through=True), visible=False),
    prop('mirror_glint', 'Flash', *GLINT_AT, S('mirror_glint', pass_through=True, filter='none'), visible=False, layer='front'),
    prop('flash_spot', 'Flash', *FACE_AT, S('flash_spot', pass_through=True, filter='none'), visible=False, layer='front'),
    prop('launch_foam', 'Wake', LAUNCH_AT[0], LAUNCH_AT[1] + FOAM_DY, S('launch_foam', pass_through=True),
         visible=False, layer='floor'),
    obj('overhang', 'Stream outlet', 'Where the stream comes out from under the rock.', 0, 330, 120, 200, [
        I('look', SAY("Where the stream and I came out of the hill.")),
        I('move', BACK_UP_CAVE),
        I('hand', BACK_UP_CAVE),
    ], walk_to=(190, 530, 'left'), look_range=False, color=NAV_COLOR),
]
for o in river_objs:
    if o['id'] == 'snake':
        o['position'] = {'x': SNAKE_AT[0], 'y': SNAKE_AT[1]}
    # round 17 (the panel): idling on the water left of the smoke column, the boatman shading his eyes in the clear
    # (at (505, 435) its hull sat on the gravel's edge and the smoke hid him)
    if o['id'] in ('launch', 'launch_look', 'launch_wave'):
        o['position'] = ({'x': LAUNCH_FROM[0], 'y': LAUNCH_FROM[1]} if o['id'] == 'launch'
                         else {'x': LAUNCH_AT[0], 'y': LAUNCH_AT[1]})

# ── the five side views (owner, Dec 18 2026: "more vast", open from the start; two with danger, the rest for the beauty
# of the place). Each hangs off a room of the first minutes: the spring pool up a side stream from the creek, the
# swath the Cub cut coming in (south of the crash), the chicle grove behind Tito's shelter, and the ruin east of the fig
# with its old reservoir beyond. Nothing on the main path needs them; their lines are subtitles (no voice budget).

# ── the spring pool: where the side stream is born (beauty) ─────────────────────────────────────────────────────
pool_objs = [
    obj('spring_pool', 'Spring pool', 'A round pool of jade-green water over white sand.', 150, 300, 560, 230, [
        I('look', LESSON("Water coming up out of the limestone through white sand, clear as window glass. Spring "
                         "water at its source is the safest water there is, and Pruitt still boiled his: safest "
                         "isn't safe.", 'lesson_spring')),
        I('hand', SAY("Cold enough to make my wrist ache. I splash my face and the back of my neck. I don't drink it.")),
        I('move', SAY("A swim? It's ten feet deep in the middle and cold as a bank vault. I'll admire it from here.")),
        U('bamboo_tube', [REM('bamboo_tube'), ADD('tube_creek'), *SFX('splash'),
                          SAY("I fill the bamboo where the water's clearest. It still gets boiled.")]),
        U('tube_creek', SAY("It's full.")),
        U('tube_boiled', SAY("That's boiled. I'm not topping it up with raw.")),
        U('lighter', SAY("Sparks over a spring. Even the water looks unimpressed.")),
    ], walk_to=(520, 575, 'up'), look_range=False),
    obj('spring_boil', 'The spring', 'White sand stirring where the water wells up.', 380, 360, 190, 80, [
        I('look', SAY("The spring itself: a patch of white sand that boils and boils without ever getting hot, the "
                      "grains dancing where the water comes up from under the hill.")),
        I('hand', SAY("Out in the middle, ten feet down. I'll let it boil without me.")),
    ], look_range=False),
    obj('fern_ledges', 'Fern ledges', 'Gray limestone ledges hung with dripping ferns.', 330, 130, 350, 170, [   # up to the trunk
        I('look', SAY("Ledges of gray limestone hung with curtains of maidenhair fern, every frond dripping. The whole "
                      "hill is a sponge, and this is where it's wrung out.")),
        I('hand', SAY("Cool, wet stone and ferns as soft as hair. Too slick to climb, and nothing up there I need.")),
    ], look_range=False),
    obj('trickle', 'Trickle', 'A thin silver fall of water down the ledges.', 290, 160, 50, 170, [
        I('look', SAY("A thread of water running off the ledge into the pool, never louder than a tap left on.")),
    ], look_range=False),
    obj('orchids', 'Orchids', 'Pale pink orchids on the big tree.', 820, 200, 130, 110, [
        I('look', SAY("Orchids, pink and white, growing on the bark with their roots in the air. Somebody in "
                      "Philadelphia would pay a month's wages for that spray. Here they're just Tuesday.")),
        I('hand', SAY("I leave them where they've lived all along.")),
    ], look_range=False),
    obj('pool_tree', 'Big tree', 'A huge old tree with its roots in the water.', 680, 0, 160, 520, [   # the trunk alone
        I('look', SAY("An old tree with its feet in the pool, roots like the fingers of a hand holding on. If I "
                      "lived out here, I'd build my house right here and never leave.")),
        I('hand', SAY("The roots are worn smooth and cool, and slick with moss.")),
    ], look_range=False, walk_to=(600, 584, 'right')),   # round 14: on the sand short of the peccaries
    obj('pool_outflow', 'Outflow', 'The pool spilling over rocks into a little stream.', 60, 470, 200, 110, [
        I('look', SAY("The pool spills over the rocks and runs off downhill: the side stream I followed up here from "
                      "the creek. All water goes the same way in the end.")),
    ], look_range=False),
    exit_obj('pool_to_creek', 'Back down to the creek', 'The path back down beside the stream.', (300, 650, 160, 70),
             (380, 640, 'down'), [VIEW('creek', at=(620, 535))]),
]

# ── the swath: the lane the Cub tore through the trees coming in (beauty) ─────────────────────────────────────────────
# the sack on the bare dirt left of the floor's lower tongue, where she kneels to it (it used to lie in the ferns at
# the frame's foot, 85 units below the floor, and left the ground with no one bending for it)
MAIL_SACK_SPOT = (380, 656, 'left')
MAIL_SACK_AT = (round(GRAB(MAIL_SACK_SPOT)[0]), round(GRAB(MAIL_SACK_SPOT)[1] + 19), 60, 30)  # bottom-centre: 19 under
swath_objs = [
    obj('wing_fabric', 'Yellow fabric', 'A long strip of yellow fabric caught in a broken tree.', 205, 110, 200, 120, [
        I('look', LESSON("Doped yellow fabric off my left wing, streaming like a flag. Pruitt said stay with the "
                         "aircraft, it's bigger than you are. Mine's hidden under the canopy, and from the air this "
                         "rag is all that shows.", 'lesson_fabric')),
        I('hand', SAY("Thirty feet up a broken trunk. It can fly there for me.")),
    ], look_range=False),
    obj('swath_view', 'The valley to the south', 'Blue hills through the end of the lane.', 380, 170, 200, 220, [
        I('look', SAY("The way the Cub and I came in: up that slope, through the treetops, at sixty miles an hour "
                      "with nothing turning in front of me. Hills behind hills to the south, and not a roof in any of "
                      "them.")),
    ], look_range=False),
    obj('snapped_trees', 'Snapped trees', 'Saplings snapped off at the height of a wing.', 220, 300, 110, 160, [
        I('look', SAY("Snapped at the height of my wings, fresh pale wood like broken bread. Every one of them "
                      "slowed me down a little. Thank you, trees.")),
        I('hand', SAY("Splinters like knitting needles. I keep my hands to myself.")),
    ], look_range=False),
    obj('broken_stumps', 'Broken trunks', 'Tall trunks broken off short, white wood showing.', 620, 170, 180, 220, [
        I('look', SAY("Bigger trees, broken off higher up. The Cub hit those with her wheels, I think. I heard it "
                      "happen and thought it was me.")),
    ], look_range=False),
    obj('fallen_log', 'Fallen trunk', 'A tree trunk lying along the edge of the lane.', 580, 400, 260, 120, [
        I('look', SAY("A trunk the Cub knocked flat, roots and all, with the bark split down its length.")),
        I('hand', SAY("I don't put my hand under a log in this country. Tito would tell me that, if I asked."),
          [F('met_tito')]),
        I('hand', SAY("I don't put my hand under a log in this country. Anybody who lives out here would tell me "
                      "that.")),
        U('machete', SAY("Chopping a fallen trunk won't get me anywhere. It's wet right through.")),
    ], look_range=False),
    # the way back is the opening at the top of the lane (owner, Dec 19 2026: she came down into the swath from the
    # top of its path, so the crash is back up it); the floor stops short of the far lane, so she walks to its top edge
    exit_obj('swath_to_crash', 'Back to the crash', 'The lane back up to the Cub.', (410, 375, 160, 165),
             (490, 548, 'up'), [VIEW('crash', at=(600, 676))]),
    # the swath's find (owner, Dec 19 2026: "give the swath something meaningful"): a mail sack thrown out of the Cub
    # at the first trees, lying at the lane's near edge (build_sprites.py). Picked up, the win
    # card's "All of it." is true; left, the mail went out one sack short.
    obj('mail_sack', 'Mail sack', 'A canvas mail sack lying in the lane.', *MAIL_SACK_AT, [
        I('look', SAY("A canvas mail sack, padlocked, half its stencil torn off. It went out the door when the Cub hit "
                      "the first trees. Somebody's letters.")),
        I('hand', [ADD('mail_sack'), SCORE('mail_sack', 1),
                   SAY("One of my sacks, damp and whole, the padlock still on. I was paid to fly these to the coast. "
                       "Now I'm walking them there.")]),
        I('talk', SAY("Don't worry. You're still going.")),
    ], walk_to=MAIL_SACK_SPOT, sprite=S('mail_sack', pass_through=False), look_range=False,
        visible_when=[NHAS('mail_sack')]),
]

# ── the chicle grove: Tito's tapped trees behind his shelter (beauty; fruit she can eat) ──────────────────────────────
EAT_ZAPOTE = [FULL('energy'), SF('ate_zapote')]
chicle_objs = [
    obj('chicle_trees', 'Chicle trees', 'Tall sapodilla trees slashed in zigzags.', 160, 0, 390, 470, [
        I('look', SAY("Sapodilla trees, slashed in zigzags from as high as a man can climb down to a bag at the foot. "
                      "The white sap runs down the cuts like milk down a staircase. That's chicle: boiled down, it's "
                      "the gum in every pack of chewing gum in America.")),
        I('hand', SAY("Sticky as a promise. It's Tito's living, not mine."), [F('met_tito')]),
        I('hand', SAY("Sticky as a promise. It's the chiclero's living, not mine.")),
        U('machete', SAY("Cut Tito's trees? He'd feed me to the monkey, and he'd be right."), [F('met_tito')]),
        U('machete', SAY("Cut the chiclero's trees? He'd feed me to the monkey, and he'd be right.")),
        U('bamboo_tube', SAY("Sap in my water pot? I'd be chewing it till Christmas.")),
    ], walk_to=(268, 592, 'up'), look_range=False),   # the first tree's foot, clear of the agouti (Dec 22 2026 redraw)
    obj('sap_bags', 'Sap bags', 'Canvas bags tied at the foot of each tree.', 190, 450, 340, 110, [
        I('look', SAY("Little canvas bags under each cut, filling drop by drop. Tito waxes them with the sap itself "
                      "so they don't leak."), [F('met_tito')]),
        I('look', SAY("Little canvas bags under each cut, filling drop by drop. The chiclero waxes them with the sap "
                      "itself so they don't leak.")),
        I('hand', SAY("Heavy and warm and none of my business.")),
    ], look_range=False),
    obj('pole_ladder', 'Pole ladder', 'A ladder of poles lashed with vine, leaning on the first tree.', 230, 230, 80, 320, [
        I('look', SAY("A ladder of poles lashed with vine, leaning on the first tree. Tito goes up that with a "
                      "machete in his teeth, at his age."), [F('met_tito')]),
        I('look', SAY("A ladder of poles lashed with vine, leaning on the first tree. The old man goes up that with a "
                      "machete in his teeth, at his age.")),
        I('hand', SAY("I've done my climbing for today. That's his ladder and his tree.")),
    ], look_range=False),
    obj('cauldron', 'Iron cauldron', 'A black iron cauldron steaming over a small fire.', 610, 420, 120, 140, [
        I('look', SAY("A black iron pot on three stones. He boils the sap down in it till it's thick enough to pour "
                      "into blocks. It smells like warm rubber and burnt sugar.")),
        I('hand', SAY("I put my hand near it and take it back. Hot.")),
        U('tube_creek', SAY("It's full of chicle. Boiled water that tastes of gum? My own fire, thank you.")),
        U('ocote', SAY("Light it from his pot fire? It's coals under chicle: I'd come away with a gummy torch. My own "
                       "fire.")),
        U('tinder', SAY("His fire is lit. Mine isn't. The crumbs go in my own ring.")),
    ], walk_to=(560, 585, 'right')),
    obj('zapote', 'Fallen fruit', 'Round brown fruits on the ground.', 390, 500, 80, 60, [
        I('look', SAY("Sapodilla fruit, fallen and ripe: brown and rough outside like a potato, sweet as brown sugar "
                      "inside. Chicozapote. Fruit I can name.")),
        I('hand', [*LESSON("I split one with my thumbs and eat it, seeds spat out. Pruitt's rule for food: eat what "
                           "you can name, and the people who live there eat. Tito's trees, Tito's fruit.",
                           'lesson_zapote'), *EAT_ZAPOTE], [NF('ate_zapote'), F('met_tito')]),
        I('hand', [*LESSON("I split one with my thumbs and eat it, seeds spat out. Pruitt's rule for food: eat what "
                           "you can name, and the people who live there eat. The old man's trees, the old man's "
                           "fruit.", 'lesson_zapote'), *EAT_ZAPOTE], [NF('ate_zapote')]),
        I('hand', [*EAT_ZAPOTE, SAY("Another one, brown-sugar sweet. My legs come back to me.")]),
        U('machete', SAY("They open fine with thumbs.")),
    ], walk_to=(492, 592, 'left')),
    exit_obj('chicle_to_trail', 'Back to the camp', 'The path back to the shelter.', (860, 380, 100, 320),
             (552, 584, 'right'), [VIEW('trail', at=(364, 466), walk_in=False)]),
]

# ── the ruin: a Maya temple mound in the forest (danger: the loose stair) ─────────────────────────────────────────────
# Round 7 (Dec 19 2026): the warning was told, not shown. Now she climbs three steps (STAIR_UP3), a block rocks out from
# under her boot and bounces down past her onto the plaza (stone_block, a stone sound), and she backs down; the death
# is the same climb, the stair going under her, a slide to its foot and the collapse there, held under the card.
# polish round 6 (the Polish Lead: both climbs walked her only to the stair's foot, by `from_here`'s floor path, while the
# lines say "three/four steps up"; the walk back down was a one-point path, so she snapped from the slip to standing
# at the foot; the death's 0.6 s tumble barely read): the interaction's walk_to brings her to the foot, then a plain
# traverse carries her up the painted treads (each tread about 17 units high, the flight's middle measured on the
# painting, kept right of it so her slip, which leans back to the left, stays over the treads), the slip plays up there, the walk back down is its own route
# down the same treads, and the death tumbles the whole flight in 1.1 s.
STAIR_FOOT = (470, 535)
STAIR_TREADS = [STAIR_FOOT, (466, 506), (466, 482), (471, 465), (476, 448), (481, 430), (484, 413)]
STAIR_UP3 = STAIR_TREADS[:6]           # three treads up, as the warning's line says
STAIR_UP4 = STAIR_TREADS                # four treads up, as the death's line says
BLOCK_FALL = [(506, 452), (516, 446), (526, 492), (540, 484), (560, 530), (578, 566)]


def TUMBLE():
    return [SHOW('stone_block'), MOVE_OBJ('stone_block', BLOCK_FALL, 1.2, hide_at_end=True, fade_out=0.3),
            *SFX('stone_tumble')]


# polish round 7 (the Polish Lead: "the next ten come down with me" and only the warning's one block bounced off): in
# the death two more blocks off the treads tumble with her (the same code-drawn stone, turning), and each comes to
# rest at the stair's foot either side of where she lands, a still block there under the card (a show, not a deed:
# the game is over, Undo puts it back). block -> (path from the tread she is on to its rest, seconds)
# (they rest on the plaza just behind where she lies, at her head and at her knees: in front of her they covered her)
# polish round 8 (the Polish Lead: at rest they framed her like bookends): one rolls on past her head onto the plaza
# and lies askew, the other stops on the bottom tread's foot right of her boots, a little up the flight (the slab
# sheet's frames 5 and 4: build_sprites.py stair_slab)
DEATH_BLOCKS = {'stair_block_a': ([(496, 420), (486, 446), (478, 482), (450, 500), (396, 524), (322, 544)], 1.2),
                'stair_block_b': ([(474, 404), (492, 432), (504, 470), (522, 494), (548, 510), (576, 516)], 1.35),
                # polish round 9 (the Polish Lead: "the next ten come down with me", and she lay by two blocks): two
                # more, one stopped on the bottom tread just behind her shoulders (its top over her), the smaller
                # block (the sheet's frame 7) bounced on past her head and the first block, out onto the plaza
                'stair_block_c': ([(482, 438), (470, 470), (458, 492), (446, 500), (440, 503)], 1.3),
                'stair_block_d': ([(478, 414), (468, 448), (458, 486), (420, 506), (360, 530), (300, 556), (262, 566)], 1.45)}
BLOCK_REST = {'stair_block_a': 5, 'stair_block_b': 4, 'stair_block_c': 4, 'stair_block_d': 7}
# ... and the dust they and she throw up at the stair's foot as she lands, lifting and thinning out (build_sprites.py
# stair_dust, the treads' own colours)
STAIR_DUST_AT = (470, 548)
STAIR_DUST = [SHOW('stair_dust'), MOVE_OBJ('stair_dust', [STAIR_DUST_AT, (STAIR_DUST_AT[0] - 4, STAIR_DUST_AT[1] - 14)], 1.1,
                                          hide_at_end=True, fade_out=0.7)]
BLOCK_TUMBLE = [0, 1, 2, 3]      # the quarter turns (frames 4 and 5 are the slab at rest)


def DEATH_TUMBLE():
    return [*TUMBLE(), *[e for b, (path, secs) in DEATH_BLOCKS.items()
                         for e in (SHOW(b), MOVE_OBJ(b, path, secs, hide_at_end=True, then=[SHOW(f'{b}_rest')]))]]


# Dec 21 2026 (the owner: "anytime she's describing it like that, it doesn't make sense for her to be facing us
# talking"): the fumble plays on her while she says it. Up three steps, the block rocks out under her boot (her `slip`
# set on the stair, the block bouncing down past her, the shake) and the line starts on that step, so it is said over
# the slip, not turned to the camera; then she backs down the stair still facing it, the way a cat comes down a tree.
STAIR_WARN = [TRAVERSE(STAIR_UP3, 1.4, 'walk', facing='up', then=[
    {'type': 'play_pose', 'steps': [{'sprite_set': 'slip', 'seconds': 0.9, 'effects': [
        *TUMBLE(), CUE('shake', seconds=0.3),
        SAY("I get three steps up before a block rocks under my boot and goes bouncing down past me. I come back down the "
            "way a cat comes down a tree. The whole stair is sitting on roots and rot.")]}],
     # she backs down the treads facing the stair, then turns to us at its foot for the rest of the line
     'then': [IF([NF('stair_fell')], [TRAVERSE(STAIR_UP3[::-1], 1.8, 'walk', route_facing='up', facing='down')])]}])]
STAIR_DEATH = SEQ(BEAT(SF('stair_fell'), SAY("I'm four steps up when the block under me tips, and the next ten come down with me.", lock=True),
                       TRAVERSE(STAIR_UP4, 1.6, 'walk', facing='up', then=[
                           # polish round 5 (the Polish Lead: the 0.6 s `slip` beat read as her standing upright,
                           # front-on, mid-climb): the stair goes and she tumbles from the step she is on, the whole
                           # flight in 1.1 s (round 6: 0.6 s from the foot barely read)
                           *DEATH_TUMBLE(), CUE('shake', seconds=1.2),
                           TRAVERSE([STAIR_UP4[-1], (474, 450), (466, 482), (464, 510), STAIR_FOOT], 1.1, 'tumbling', facing='left', then=[
                               *STAIR_DUST,
                               FALL(5.2, 'landed', then=[DIE("Ancient History", "The stair stood for a thousand years and was tired of it. Nothing at the top "
                                   "was worth a broken neck: the way out is downhill, not up.", **DEATH_SOUND)])])])),
                  in_view=False)
ruin_objs = [
    obj('stair', 'Stone stair', 'A broken stair straight up the front of the mound.', 420, 190, 140, 290, [
        I('look', SAY("A stair straight up the front of the mound, every block tilted a different way, and a good "
                      "many of them already at the bottom. The roots have been taking it apart for a thousand "
                      "years.")),
        *WARNED('stair_warned', STAIR_WARN, STAIR_DEATH, verbs=('move', 'hand')),
        U('liana', SAY("Tied to what? The only thing up there is the doorway, and it's held up by roots.")),
        U('machete', SAY("Chip at a thousand-year-old stair? It's coming down fine without my help.")),
    ], walk_to=(470, 535, 'up'), look_range=False),
    obj('temple_door', 'Doorway', 'A dark doorway at the top of the mound.', 500, 90, 80, 100, [
        I('look', SAY("A little dark doorway at the top, the lintel still across it. Whatever was kept in there, the "
                      "jungle had it first.")),
        I('hand', SAY("It's at the top of the stair, and the stair is the trouble.")),
    ], look_range=False),
    obj('stela', 'Carved stone', 'A tall carved stone, worn smooth by rain.', 130, 220, 120, 250, [
        I('look', LESSON("A carved stone, taller than I am: a man in a headdress of feathers, worn soft as soap by a "
                         "thousand years of rain. Maya. Pruitt's rule for lost country: where people lived, there was "
                         "water close by. Find their stones and the water isn't far.", 'lesson_stela')),
        I('hand', SAY("Warm from the sun. I don't know who he was, but he's been standing longer than anybody.")),
        U('machete', SAY("No. He's survived worse than me.")),
    ], walk_to=(240, 560, 'left')),
    obj('fallen_blocks', 'Fallen blocks', 'Carved blocks fallen from the stair, half in the leaves.', 300, 400, 120, 90, [
        I('look', SAY("Blocks fallen off the stair, some of them carved with faces. They came down without anybody's "
                      "help. That's worth remembering.")),
        I('hand', SAY("Too heavy to shift, and I'd rather not find out what lives underneath.")),
    ], look_range=False),
    obj('ruin_roots', 'Fig roots', 'Strangler fig roots pouring down the mound.', 580, 130, 160, 360, [
        I('look', SAY("A strangler fig has grown over the side of the mound like candle wax. Give it another "
                      "hundred years and it'll be a fig with a temple inside.")),
    ], look_range=False),
    prop('stone_block', 'Stone block', 498, 428, {**S('stone_block', pass_through=True), 'sequence': BLOCK_TUMBLE},
         visible=False),
    *[p for b, (path, _) in DEATH_BLOCKS.items() for p in (
        prop(b, 'Stone block', *path[0], {**S('stone_block', pass_through=True, **({'flip': True} if b.endswith('b') else {})),
                                          'sequence': BLOCK_TUMBLE}, visible=False),
        # at rest: the slab still on the plaza (flat, or tipped on a corner)
        prop(f'{b}_rest', 'Stone block', *path[-1], {**S('stone_block', pass_through=True), 'sequence': [BLOCK_REST[b]]},
             visible=False))],
    prop('stair_dust', 'Dust', *STAIR_DUST_AT, S('stair_dust', pass_through=True), visible=False),
    exit_obj('ruin_to_fig', 'Back to the fig', 'The path back to the strangler fig.', (0, 380, 100, 300),
             (262, 548, 'left'), [VIEW('fig', at=(684, 540))]),
    exit_obj('ruin_to_aguada', 'Path on', 'A path going on east into the forest.', (880, 360, 80, 260),
             (840, 489, 'right'), [VIEW('aguada', at=(300, 598))],
             first=('aguada_seen', [SAY("That pond's too still, and one of the logs out in the lilies has eyes. "
                                        "I'll keep to the clay path, well back from the edge.")])),
]

# ── the old reservoir: a Maya aguada gone to lilies (danger: the crocodile) ─────────────────────────────────────────
# The owner's note (Dec 19 2026, replacing the warn-then-kill of Dec 18): "warn them once they enter the view itself
# with some kind of thought from the main player ... as soon as they get anywhere close to it, have a crocodile actually
# pop out as a sprite. And death." So: her first step into the room she says she'll keep off the edge (the door's
# first-time `aguada_seen`, a line said on the way); the croc rests far out as eyes and a snout (sprites/croc.png); the clay path is safe, and the grass
# bank between it and the water is the top of the floor, a floor zone (`croc_edge`, ADVENTURE_SCHEMA → Size and
# perspective). The first time she comes to rest on it she is warned and steps back (round 16, CROC_EVENTS); the
# second time she comes to rest on it (a walk there, or a Move, Hand or the bamboo on the bank or the water,
# which walk her to the edge), the event `croc_strikes_*` plays her own sprite set `croc_attack` where she stands: the
# bow wave coming, the burst with its jaws open, the snap with her in it, the crash back in a fountain of spray, the
# rings on the water (build_sprites.py, from one Gemini sheet), held under the card "Water Lily". The zone is split at
# the pond's middle so the croc always comes from the open water beside her, not from off the picture's edge.
EDGE = (480, 572)                                   # on the grass bank, in the croc's zone
CROC_REST = (620, 442)                              # the croc's eyes and snout far out in the open water
EDGE_TOP, EDGE_BOTTOM, EDGE_SPLIT = 540, 577, 560   # the zone: feet between these rows (the path below is safe)
# ... and between these columns: only the bank by the open water where the croc lies, never the path's west end by
# the way back to the ruin or its east end by the reeds (owner, Dec 20 2026: "make sure she can walk to the left
# without engaging that crocodile": since a floor click walks under every verb, a zone across the floor's whole top
# put the ruin door's stand spot and every walk to the left on the bank). tools/lint/death-zone-path.mjs checks it.
EDGE_WEST, EDGE_EAST = 330, 660
ATTACK_SECONDS = 20 / 8                             # nell_croc_attack: 20 frames at 8 fps (build_sprites.py)
BURST_FRAME = 6                                     # ... the croc bursts out of the water on frame 6
CROC_HAND = [I(v, [], [F('croc_struck')]) for v in ('hand', 'move')] + [U('bamboo_tube', [], [F('croc_struck')])]


def CROC_DEATH(facing):
    """The croc bursts out of the pond beside her where she stands (her `croc_attack` set: the croc at her right when
    she faces right, at her left when she faces left), the splash and the shake on the burst, then the card."""
    return [SF('croc_struck'), HIDE('croc'),
            {'type': 'play_pose', 'facing': facing,
             'steps': [{'sprite_set': 'croc_attack', 'seconds': ATTACK_SECONDS + 1.6, 'at_frame': BURST_FRAME,
                        'effects': [*SFX('splash'), CUE('shake', seconds=0.8)]}],
             'then': [DIE("Water Lily", "Still water in crocodile country has a crocodile in it. Keep off the bank, two "
                          "body lengths back from the edge, and drink running water, boiled.", **DEATH_SOUND)]},
            DELAY(1.2, [CUE('red_pulse', seconds=1.2)])]


# A first step onto the bank only warns (round 16, the owner's crocodile note): the knobs turn her way and she steps
# back onto the clay (`croc_warned`; the zone's flag cleared at once so the strike below doesn't fire in the same
# pass); the second time she comes to rest there, it takes her.
CROC_BACK = {'west': (440, 600), 'east': (620, 586)}
CROC_NO_BLADE_LINE = "Bare hands against that. My machete's still lying in the survival tin by the Cub."
CROC_LOOK = 5.2                                     # round 29: "... turn my way." ends about 5.0 s into its take
# round 25: the swimming croc of the warning (build_reactions.py croc_glide), CROC_GLIDE_DOWN rows of wake below it
CROC_GLIDE_REST = (CROC_REST[0], CROC_REST[1] + round(5 * 720 / 270))
CROC_GLIDE = (34, 14)                                # round 25: how far it swims in at her (x toward her, y toward the bank)
CROC_EVENTS = [
    *[{'id': f'croc_warns_{side}',
       'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'aguada'}, F('croc_edge', side),
                                                    NF('croc_warned'), NF('croc_lured')]},
       # round 18: and the knobs are seen to turn, a V of ripples opening behind them (build_reactions.py
       # `croc_turn`), the croc itself back in its place after
       # round 22 (the panel: the warning was told, not staged): she stops on the soft grass facing the water, the
       # knobs come round to her with rings spreading, and only once they have does she back off onto the clay (she
       # stays where she came to rest, so no zone is crossed again: the walk back's end clears the flag)
       # round 23 (the panel: her back to us for about 4 s under the caption): she turns side-on to the knobs (the
       # croc lies right of the west half of the bank and left of the east), and back to us once she is off the grass
       # round 29 (the panel: "the two knobs turn my way" was said to the camera): she stands side-on to the water
       # through the line's first sentence (a pose of her own idle at that facing, which a line never turns: about
       # 5 s, CROC_LOOK), then backs off as "Back onto the clay" comes
       'effects': [SF('croc_warned'), SF('croc_edge', 'false'), {'type': 'set_character', 'facing': facing},
                   {'type': 'play_pose', 'facing': facing, 'steps': [{'sprite_set': 'idle', 'seconds': CROC_LOOK}],
                    'then': [TRAVERSE([CROC_BACK[side]], from_here=True,
                                      then=[{'type': 'set_character', 'facing': 'down'},
                                            # round 30 (the panel: the opening's "First things first: the
                                            # machete in the survival tin." came here, out of place at the
                                            # reservoir): without the machete the scare is her own reason to go back
                                            # for it
                                            {'type': 'conditional_effect', 'when': [NHAS('machete')],
                                             'then': [SAY(CROC_NO_BLADE_LINE)]}])]},
                   SAY("The grass gives under my boot, and out on the water the two knobs turn my way. Back onto the "
                       "clay. Two body lengths, Pruitt said."),
                   # round 25 (the panel: the glide was five game pixels out and back): the croc swims in at her,
                   # CROC_GLIDE units toward her side of the bank, its V of wake trailing, then backs off to its spot
                   HIDE('croc'), SHOW('croc_glide'),
                   MOVE_OBJ('croc_glide', [(CROC_GLIDE_REST[0] + (-1 if side == 'west' else 1) * CROC_GLIDE[0],
                                            CROC_GLIDE_REST[1] + CROC_GLIDE[1])], 1.3,
                            facing='left' if side == 'west' else 'right',
                            then=[MOVE_OBJ('croc_glide', [CROC_GLIDE_REST], 1.6, hide_at_end=True, then=[SHOW('croc')])]),
]}
      for side, facing in (('west', 'right'), ('east', 'left'))],
    # back at the ruin, the croc goes back to its spot (the next visit needs another stone), and where she stood on
    # the bank while it was away is forgotten
    {'id': 'croc_settles', 'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'ruin'},
                                                                         F('croc_lured')]},
     'effects': [SF('croc_lured', 'false'), SF('croc_edge', 'false'), MOVE_OBJ('croc', [CROC_REST], 0.1)]},
    *[{'id': f'croc_strikes_{side}',
       'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'aguada'}, F('croc_edge', side),
                                                    F('croc_warned'), NF('croc_struck'), NF('croc_lured')]},
       'effects': CROC_DEATH(facing)} for side, facing in (('west', 'right'), ('east', 'left'))],
]
CROC_ZONES = [{'flag': 'croc_edge', 'value': side, 'region': [[x0, EDGE_TOP], [x1, EDGE_TOP], [x1, EDGE_BOTTOM],
                                                              [x0, EDGE_BOTTOM]]}
              for side, x0, x1 in (('west', EDGE_WEST, EDGE_SPLIT), ('east', EDGE_SPLIT, EDGE_EAST))]
# The optional crossing (owner, Dec 19 2026: "an optional way to cross that eventually ... some points ... a new view
# or two"): a stone pitched to the far west end sends the croc after the splash (`croc_lured`, Pruitt's rule in the
# pebbles' Look); while it noses about there, the bank is safe and the steps across the water are reached along the
# reeds and the old wall's blocks (a short walk to the east bank and a dip to black), to the terrace on the hill
# (`aguada_hill`): two bonus points, never on the way to the win. Without the stone the steps still walk her onto
# the bank, and the croc takes her.
LURE_SPOT = (250, 466)                               # where the stone went in, far west among the lilies
# polish round 6 (the Polish Lead: "I pitch a stone…" played with her standing still): she stoops for a stone, winds up
# and throws it left (her crouch, reach_half and hand_out sets); the stone leaves her hand as the throw shows, arcs
# over the lilies, and the splash and the croc's turn come as it lands. Her hand on hand_out facing left is 62 units
# out and 165 up from her feet at the pebbles' stand spot (380, 616), measured on the sheet (x 68, y 25 of 74x87)
PEBBLE_ARC = [(296, 400), (270, 410), (LURE_SPOT[0], LURE_SPOT[1] - 2)]
PEBBLE_THROW = {'type': 'play_pose', 'facing': 'left', 'steps': [
    {'sprite_set': 'crouch', 'seconds': 0.5}, {'sprite_set': 'reach_half', 'seconds': 0.35},
    {'sprite_set': 'hand_out', 'seconds': 1.2, 'effects': [
        SHOW('thrown_pebble'), MOVE_OBJ('thrown_pebble', PEBBLE_ARC, 0.7, hide_at_end=True, then=[
            *SFX('splash'), MOVE_OBJ('croc', [LURE_SPOT], 3.0)])]}]}
CROSS_FROM = (676, 574)                              # the east bank by the reeds, where the old wall starts
# polish round 1 (the crossing was a line, a dip to black and her standing on the terrace): one walk from wherever she
# is (the clicks are answered in place, so no stop at the thing's stand spot first) along the path to the reeds and
# off into them toward the wall, the dip to black as she goes; on the terrace she comes up the old stair onto the
# paving (HILL_UP), and the way back is the stair down and out of the reeds (HILL_DOWN, AGUADA_BACK)
CROSS_REEDS = [(742, 560), (812, 536)]               # the reeds' foot at the path's east end, and in among them
HILL_UP = [VIEW('aguada_hill', at=(150, 606), walk_in=False),
           TRAVERSE([(212, 590), (268, 578), (320, 600)], 1.9, 'walk', facing='right')]
# polish round 2 (the Polish Lead: "out onto the old wall, block to block", and she walked into the reeds and faded):
# once she is in the reeds, she is seen far off crossing the old wall's blocks on the far bank (`far_nell`,
# build_far_walk.py: her side walk read at a third of her height), top of the big block, down onto the low ones, the
# small one, the bank, to the foot of the steps, a dip at each step down; the room dips to black only as she reaches
# the steps. Its spots measured on the painting (block tops: x 703-753 at y 302, 638-687 at 332, 593-633 at 318,
# 550-573 at 323, the low block between at 332; the steps' foot about (480, 302)).
FAR_START = (750, 302)
FAR_WALL = [(724, 302), (706, 306), (690, 330), (664, 334), (642, 332), (626, 320), (600, 318), (580, 322),
            (566, 324), (548, 334), (516, 322), (482, 304)]
CROSS = [TRAVERSE([CROSS_FROM], from_here=True, then=[
    SAY("Along the reeds and out onto the old wall, block to block, quick and quiet, with one eye on the far end."),
    TRAVERSE(CROSS_REEDS, 1.3, 'walk', facing='right', hide_at_end=True, then=[
        MOVE_OBJ('far_nell', [FAR_START], 0), SHOW('far_nell'),
        MOVE_OBJ('far_nell', FAR_WALL, 5.4, facing='left', hide_at_end=True, fade_out=0.4, then=FADE(HILL_UP))])])]
AGUADA_BACK = [VIEW('aguada', at=(680, 588))]      # by the reeds at the path's east end, walking in (character.walk_in)
HILL_DOWN = [TRAVERSE([(268, 578), (212, 590), (150, 606)], None, 'walk', from_here=True, facing='left',
                      hide_at_end=True, then=[SAY("Back down and along the wall while it's still nosing round the far "
                                                  "end."), *FADE(AGUADA_BACK)])]
LURED_HAND = [I(v, SAY("It's off at the far end after the stone. I'm still not putting a hand in its water."),
                [F('croc_lured')]) for v in ('hand', 'move')]
aguada_objs = [
    obj('aguada_water', 'Old reservoir', 'A still pond of dark water and lilies.', 200, 340, 660, 180, [
        I('look', SAY("A reservoir the Maya dug and lined with clay to hold the rain, a thousand years ago, and "
                      "it's holding it still. Lilies, still dark water, and out past the lilies two knobs on the "
                      "water that haven't moved since I came.")),
        *LURED_HAND, *CROC_HAND,
        U('lighter', SAY("Sparks over a pond. The lilies don't care, and neither does whatever's in it.")),
    ], walk_to=(EDGE[0], EDGE[1], 'up'), look_range=False),
    obj('bank', "Water's edge", 'The grass bank between the path and the water.', 200, 520, 620, 44, [
        I('look', LESSON("A rim of bare clay where the water meets the grass, and nothing growing on it. Pruitt's rule "
                         "for still water in the lowlands: whatever lives in it comes out to lie on a bank like this, "
                         "so stand two body lengths back from the edge. I'll keep to the path.", 'lesson_bank')),
        *LURED_HAND, *CROC_HAND,
    ], walk_to=(EDGE[0], EDGE[1], 'up'), look_range=False),
    obj('croc', 'Crocodile', "A crocodile's eyes and snout among the lilies.", 480, 440, 80, 26, [
        I('look', SAY("Not a log. Two eyes and the knobs of a snout above the water, watching me without "
                      "blinking. A crocodile, a big one, the kind that lives in these old ponds and waits for "
                      "something thirsty.")),
        I('talk', SAY("Nice crocodile. It says nothing, which is all a crocodile ever says.")),
        I('hand', [MOVE_OBJ('croc', [(596, 452)], 2.2, then=[MOVE_OBJ('croc', [CROC_REST], 2.8)]),
                   SAY("Reach out and pat it? It's twelve feet of crocodile, and I'm staying on the path. It drifts "
                       "a yard nearer anyway, to see if I'll change my mind.")]),
        U('machete', SAY("Twenty inches of machete against twelve feet of crocodile. I'll let it win from where it is.")),
        U('bananas', SAY("It doesn't eat bananas. It eats whatever comes to the water to drink.")),
    ], walk_to=(480, 590, 'up'), look_range=False, sprite=S('croc', pass_through=False)),
    obj('maya_wall', 'Old stones', 'Gray stone blocks half sunk in the far bank.', 540, 290, 230, 120, [
        I('look', SAY("Stone blocks on the far bank, set square by somebody a long time ago: the reservoir's old "
                      "wall. The ruin's people drank from here.")),
        I('move', CROSS, [F('croc_lured')], in_place=True), I('hand', CROSS, [F('croc_lured')], in_place=True),
        I('move', SAY("A dry way over, block to block, if those eyes weren't lying in the water between. Something "
                      "for it to look at first, somewhere else.")),
        I('hand', SAY("Not with it lying between me and the blocks. Something for it to look at first, somewhere else.")),
    ], walk_to=(CROSS_FROM[0] - 10, 600, 'up'), look_range=False),
    obj('pebbles', 'Loose stones', 'Pebbles and chips of old stone in the clay path.', 300, 604, 150, 28, [
        I('look', SAY("Pebbles and chips of the old wall's stone, loose in the clay. Pruitt said a crocodile turns to "
                      "any splash in its water: that's how you get past one, you give it something to go and look at.")),
        I('hand', SAY("It's still nosing about the far end where the stone went in. Now, if I'm going over."),
          [F('croc_lured')]),
        I('hand', [SF('croc_lured'), SAY("I pitch a stone high over the lilies to the far west end. Plop. The two knobs turn, and sink, "
                       "and a V of ripples heads off after the splash."), PEBBLE_THROW]),
    ], walk_to=(380, 616, 'up'), look_range=False),
    prop('thrown_pebble', 'Stone', 318, 451, S('thrown_pebble', pass_through=True), visible=False, layer='front'),
    obj('lilies', 'Water lilies', 'White water lilies on the pond.', 300, 450, 440, 70, [
        I('look', SAY("White water lilies, open in the sun, as if somebody set a table out on the water.")),
        I('hand', SAY("Out on the water, past the edge. I'll look.")),
    ], walk_to=(420, 596, 'up'), look_range=False),
    obj('sky_gap', 'Gap in the canopy', 'Blue sky through a gap in the trees.', 390, 0, 140, 210, [
        I('look', SAY("A round of blue straight up, framed in leaves like the top of a well. Too small for anyone "
                      "flying over to see me through it.")),
    ], look_range=False),
    obj('hill_steps', 'Path up the hill', 'Old steps climbing away from the water into the trees.', 430, 212, 90, 95, [
        I('look', SAY("Old steps climbing away from the water, south and uphill. The river's north.")),
        # the steps are across the water: going for them walks her onto the bank, into the croc's zone, and the croc
        # takes her there as on any walk onto the edge (owner, Dec 19 2026)
        # (with the croc lured off after a stone, she goes round by the reeds and the old wall instead)
        I('move', CROSS, [F('croc_lured')], in_place=True), I('hand', CROSS, [F('croc_lured')], in_place=True),
        # (round 16: she stops on the path first and then makes for the water on purpose, so the steps' approach
        # never ends a walk on the bank; the walk onto it is the deliberate one, warned the first time)
        I('move', [TRAVERSE([EDGE], from_here=True)]), I('hand', [TRAVERSE([EDGE], from_here=True)]),
    ], walk_to=(EDGE[0], 600, 'up'), look_range=False),
    prop('far_nell', 'Nell', *FAR_START, S('far_walk', pass_through=True, fade_in=0.3), visible=False),   # CROSS
    exit_obj('aguada_to_ruin', 'Back to the ruin', 'The path back to the temple mound.', (0, 400, 110, 300),
             (292, 600, 'left'), [VIEW('ruin', at=(840, 489))]),   # on the path, well off the bank's zone
]

# ── the terrace across the reservoir (the optional crossing's reward) ────────────────────────────────────────────
hill_objs = [
    obj('hill_view', 'The view north', 'The forest falling away to a brown river far off.', 230, 100, 600, 250, [
        I('look', LESSON("The whole valley north, treetops like a green sea, and the river winding through it, brown "
                         "and wide. Pruitt's rule in country you don't know: climb and look before you walk. From up "
                         "here a river shows you a day's walk in a minute, and that one's the road out.",
                         'lesson_hill')),
    ], look_range=False),
    obj('altar', 'Carved altar', 'A round carved stone, drum-shaped, mossy on top.', 500, 380, 160, 160, [
        I('look', LESSON("A round altar stone carved with glyphs, on the hill above the reservoir. Pruitt again: old "
                         "stones mean old water. Where people built to stay, there was water all year, and the Maya "
                         "built to stay.", 'lesson_altar')),
        I('hand', SAY("Cool and gritty, worn smooth where hands have rested on it for a thousand years.")),
    ], walk_to=(580, 562, 'up'), look_range=False),
    obj('hill_blocks', 'Tumbled blocks', 'Gray wall blocks fallen in the ferns.', 720, 600, 240, 120, [
        I('look', SAY("More of the old wall, tumbled into the ferns. They built this hill with their hands.")),
    ], look_range=False),
    exit_obj('hill_down', 'Down the steps', 'The old stair going back down to the water.', (90, 430, 190, 150),
             (308, 576, 'left'), HILL_DOWN),   # ends on the path, off the bank's zone
]

for o in aguada_objs:
    if o['id'] == 'croc':
        o['position'] = {'x': CROC_REST[0], 'y': CROC_REST[1]}      # in the open water between the lily pads
aguada_objs.append(prop('croc_glide', 'Crocodile', *CROC_GLIDE_REST, S('react_croc_glide', pass_through=True),
                        visible=False))

# ── the jungle as a larder (owner, Dec 19 2026: "food is available in 75% of the screens ... how rich the jungle is
# in nutrients. So you can find edible food anywhere. So we never get rid of the meter. And we put some like poisonous
# foods throughout as well"): eleven of the fifteen places have food she can name (the bananas and the grove's
# sapodillas from before; figs under the fig and up in it, nance at the falls, jobo plums at the spring, Tito's
# tortilla, ramón fruit at the ruin, cacao by the hill's altar, palm heart in the swath, anona on the gravel bar),
# each eaten where it lies and as often as she likes (no item, no flag: the Energy meter is the only state). Two new
# look-alikes join the ridge's berries, each named for what it is by a Look and by Tito, and warned on the first try:
# jumbie beads in the swath and white mushrooms on the ruin's roots. Fruit drawn in code (build_sprites.py).
NOT_HUNGRY = [{'type': 'meter_above', 'meter': 'energy', 'threshold': 4}]
def FOOD(id, name, desc, at, look, eat, sprite=None, walk_to=None, box=(70, 36), extra=()):
    """Food she can name, eaten where it lies: Look says what it is, Hand eats some (Energy full), as often as she likes."""
    x, y = at
    spr = {'sprite': S(sprite, pass_through=False)} if sprite else {}
    return obj(id, name, desc, x, y, *box, [
        I('look', SAY(look)),
        I('hand', SAY("Later. I'm not hungry yet, and it'll still be here."), NOT_HUNGRY),
        I('hand', [FULL('energy'), SAY(eat)]),
        *extra,
    ], walk_to=walk_to, look_range=False, **spr)

_JUMBIE_MET = DEATH("I crack one between my back teeth to see. Bitter. By the time the shakes start, I know exactly what "
                     "it was.", "Pretty as Beads",
                     "Jumbie beads: red with a black eye, and one chewed seed is enough. Pruitt passed one round the "
                     "class and Tito named them. The forest had figs and fruit in nearly every clearing.", cue='shake',
                     sets=[('poisoned', None)])
_JUMBIE_NEW = DEATH("I crack one between my back teeth to see. Bitter. By the time the shakes start, I know exactly what "
                     "it was.", "Pretty as Beads",
                     "Jumbie beads: red with a black eye, and one chewed seed is enough. Pruitt passed one round the "
                     "class. The forest had figs and fruit in nearly every clearing.", cue='shake',
                     sets=[('poisoned', None)])
# the card names Tito only for a player who has met him (the reveals lint); each card has David's take for its words
JUMBIE_DEATH = IF([F('met_tito')], [_JUMBIE_MET], [_JUMBIE_NEW])
MUSHROOM_DEATH = DEATH("I eat one after all. Mild, nutty, nothing wrong with it. Nothing wrong until the next morning.",
                       "Mycology 101",
                       "Pruitt's rule: every mushroom is poison until somebody who knows says otherwise, and the white "
                       "ones twice over. There was ramón fruit under the same roots.",
                       sets=[('poisoned', 1.4), ('poisoned', 2.4), ('sicken', None)], fade=(1, 1.0, 0.8, 1.0))

# round 23 (the panel: "Tito's tortilla is told, not handed over"): he holds one out across the fire (his own
# react_tito_offer sheet, build_reactions.py), she steps to the floor's west end facing him and puts her hand out, and
# the tortilla goes from his hand to hers (a move_object as his frame 5 shows the hand empty); then she eats it
TAKE_SPOT = (362, 468, 'left')
_TITO_AT = (240, 465)           # tito_sprite's feet; his tortilla's foot at frame (47, 29), her hand 62 left, 157 up


def _tito_px(x, y):
    return round(_TITO_AT[0] + (x - 28.5) * 2), round(_TITO_AT[1] - (61 - y) * 720 / 270)


TOSS_PATH = [_tito_px(47, 29), (290, 334), (TAKE_SPOT[0] - 60, TAKE_SPOT[1] - 146)]
TORTILLA_HANDED = [
    {'type': 'play_pose', 'facing': 'left',
     'steps': [{'sprite_set': 'idle', 'seconds': 1.0}, {'sprite_set': 'hand_out', 'seconds': 0.9},
               {'sprite_set': 'eat', 'seconds': 1.4}]},
    {'type': 'play_pose', 'hide_player': False, 'instead_of': ['tito_sprite'],
     'steps': [{'object': 'tito_sprite__react_tito_offer', 'seconds': 3.4, 'at_frame': 5,
                'effects': [SHOW('tortilla_toss'),
                            MOVE_OBJ('tortilla_toss', TOSS_PATH[1:], 0.45, hide_at_end=True)]}]},
]
# round 17 (the panel): the main route ran Energy down to one square at the gully and the ridge with no food in sight;
# Don Tito's tortillas sit on his shelter's table in plain view, and a Hand is his own offer (his voiced line)
trail_objs += [
    obj('tortillas', 'Tortillas', 'Tortillas wrapped in a cloth on the shelter table.', 355, 384, 46, 26, [
        I('look', SAY("A stack of tortillas wrapped in a cloth on the shelter table, still warm. Somebody up here "
                      "expects company.")),
        I('hand', SAY("Later. I'm not hungry yet, and it'll still be here."), NOT_HUNGRY),
        I('hand', [*TORTILLA_HANDED, FULL('energy'), TITO(TORTILLA_LINE)]),
    ], walk_to=TAKE_SPOT, look_range=False, sprite=S('food_tortillas', pass_through=False)),
    prop('tortilla_toss', 'Tortilla', *TOSS_PATH[0], S('tortilla_toss', pass_through=True), visible=False, layer='front'),
]
# round 24: on the bank's edge, not in the creek; polish round 5 (the Polish Lead: "I fill the bamboo at the riffle"
# was said at the calm edge): at the floor's west end, the white water over the stones just ahead of her
# polish round 6 (the Polish Lead: the tube still stood on the dry bank below the waterline): the floor's west end
# has a band of dry stones between the bank and the water, so she kneels at the floor's top edge by the big stone
# instead, where the white water comes down to the bank: her hand point (tube_in_hand_at.json) lands in the foam
CREEK_KNEEL = (556, 549, 'right')
# the tube in her fist at the creek (HELD_PROP): placed from her kneel's spot by the offset build_reactions.py measured
_TUBE_AT = json.load(open(os.path.join(SCN, 'sprites', 'tube_in_hand_at.json')))['at']
creek_objs += [prop('creek_tube', 'Bamboo', round(CREEK_KNEEL[0] + 2 * _TUBE_AT[0]),
                     round(CREEK_KNEEL[1] - _TUBE_AT[1] * 720 / 270),
                    S('tube_in_hand', pass_through=True), visible=False, layer='front')]


def _at(name):
    """A sheet drawn in place on the painting (its sidecar `<name>_at.json` gives the grid box): its bottom-centre."""
    j = json.load(open(os.path.join(SCN, 'sprites', f'{name}_at.json')))[name]
    return 2 * j['x'] + j['w'], round((j['y'] + j['h']) * 720 / 270)


fig_objs += [
    # round 22: the liana she cuts, falling beside her as she hauls it down (THEN_EFFECTS)
    prop('liana_fall', 'Liana', 704, 330, S('liana_fall', pass_through=True), visible=False),
    # round 23: the corner she cuts off the termite nest (shown from the stroke on) and its crumbs falling (NEST_CRUMBS)
    prop('nest_cut', 'Termite nest', *_at('nest_cut'), S('nest_cut', pass_through=True), visible=False),
    prop('nest_crumbs', 'Crumbs', 592, 250, S('nest_crumbs', pass_through=True), visible=False),
    # polish round 1: moved off the nest's crumb spot (her kneeling hands came down on the figs, not the crumbs)
    # polish round 2 (the Polish Lead: at the trade spot, x 420, they peeked out behind her shin as a purple patch):
    # clear of her right side there, still short of the climb's foot (x 520)
    FOOD('fallen_figs', 'Fallen figs', 'Small purple figs dropped among the roots.', (476, 522),
         "Little purple figs, dropped from the top where the monkeys feed. Strangler figs: fruit I can name, and "
         "everything in this forest eats them.",
         "I split one: pink seeds and honey inside. Three more, and my legs come back.",
         sprite='food_figs', walk_to=(430, 548, 'right')),
]
canopy_objs += [
    FOOD('canopy_figs', 'Ripe figs', 'A cluster of ripe figs on the branch.', (800, 562),
         "Ripe figs right on the branch, the ones the monkeys haven't got to.",
         "I pick a handful off the branch and eat them up here with the whole valley at my feet. The best "
         "breakfast I've ever had.", sprite='food_figs'),
]
# round 21 (the panel: on the main route she reached the ridge, and the stump's chop, on two squares of Energy, with
# nothing she could eat there but the berries): craboo, nance, is the fruit of Belize's own pine ridge, fallen in the
# grass at the clearing's near edge across from the berries she mustn't eat, so the berries' lesson has its answer
# in the same room
# round 23 (the panel: the nance read as a sticker on the grass): each lies on a soft contact shadow
NANCE_SHADOW = {'width': 44, 'height': 6, 'color': 'rgba(18,24,14,0.7)', 'opacity': 0.5, 'offset_y': -1}
ridge_objs += [
    FOOD('ridge_nance', 'Yellow fruit', 'Small yellow fruit fallen in the grass under a pine.', (372, 588),
         "Little yellow cherries in the grass under the pines: nance, craboo. The pine ridge's own fruit. Those "
         "berries over there I can't name; these I can.",
         "Sour, sweet, then that cheesy smell. A handful, and the ridge stops tilting.",
         sprite='food_nance', walk_to=(420, 606, 'left'), box=(60, 30)),
]
ridge_objs[-1]['shadow'] = NANCE_SHADOW
falls_objs += [
    FOOD('nance', 'Yellow fruit', 'Small yellow fruit fallen on the rock.', (612, 462),
         "Little yellow cherries that smell like strong cheese: nance. Craboo, in Belize Town. The market women sell "
         "it by the cupful.",
         "Sour, then sweet, then cheesy. I eat them by the handful and spit the stones over the falls.",
         sprite='food_nance', walk_to=(660, 492, 'left'), box=(60, 30)),
]
falls_objs[-1]['shadow'] = NANCE_SHADOW
pool_objs += [
    FOOD('jobos', 'Yellow plums', 'Yellow plums fallen on the sand under the tree.', (560, 572),
         "Yellow plums, fallen from a tree over the spring: jobos, hog plums. The pigs find them first, usually.",
         "Tart and juicy, more stone than plum. The pigs can have what's left.",
         sprite='food_plums', walk_to=(610, 600, 'left'), box=(60, 30)),
]
ruin_objs += [
    FOOD('ramon', 'Ramón fruit', 'Small orange fruit among the fig roots.', (694, 516),
         "Little orange fruit fallen among the roots: ramón, breadnut. The Maya planted it round their temples, and it "
         "still grows wherever they lived. Fruit I can name.",
         "Sweet orange skins and a nutty seed. A thousand years after they planted it, it's still feeding people.",
         sprite='food_ramon', walk_to=(650, 548, 'right'), box=(60, 30)),
    obj('mushrooms', 'White mushrooms', 'Pale mushrooms growing out of a mossy block.', 300, 508, 54, 30, [
        I('look', SAY("A clump of pure white mushrooms, frilled underneath and lovely. Pruitt's rule: every mushroom "
                      "is poison until somebody who knows says otherwise, and the white ones twice over.")),
        *WARNED('mushroom_warned', [SAY("I've picked one before I hear Pruitt: white ones twice over. I drop it and "
                                        "wipe my hand on my trousers.")], MUSHROOM_DEATH),
        U('machete', SAY("I'll leave them for something that knows what it's doing.")),
    ], walk_to=(345, 545, 'left'), look_range=False, sprite=S('poison_mushrooms', pass_through=False)),
]
hill_objs += [
    FOOD('cacao', 'Yellow pods', 'Ribbed yellow pods fallen by the altar.', (684, 556),
         "Ribbed yellow pods the size of my fist, fallen from a little tree behind the altar: cacao. The Maya "
         "planted it by their shrines. Chocolate, before anybody sweetened it.",
         "I crack a pod on the altar's edge and suck the white pulp off the beans, sweet and lemony. The monkey "
         "can keep my chocolate bar.",
         sprite='food_cacao', walk_to=(640, 585, 'right'), box=(60, 30)),
]
swath_objs += [
    obj('jumbie_beads', 'Red beads', 'A split pod spilling red seeds with black eyes.', 600, 552, 50, 26, [
        I('look', SAY("A dry pod split open, spilling seeds red as sealing wax with one black eye each. Jumbie beads, "
                      "rosary peas. Pruitt passed one round the class: chew one and you're dead.")),
        *WARNED('jumbie_warned', [SAY("Pretty as beads, and that's exactly what they are. I put them down. Chew "
                                      "one and you're dead.")], JUMBIE_DEATH),
        U('machete', SAY("I'm not even going to cut them.")),
    ], walk_to=(650, 580, 'left'), look_range=False, sprite=S('poison_beads', pass_through=False)),
]
for o in swath_objs:
    if o['id'] == 'snapped_trees':   # palm heart: a cohune sapling the Cub snapped, cut open with the machete
        o['interactions'] += [
            U('machete', SAY("Later. I'm not hungry yet."), NOT_HUNGRY),
            U('machete', [FULL('energy'), SAY("One of the snapped saplings is a young cohune palm. I cut it open to the "
                                              "heart, white and crisp as celery. Palmito: the Cub left me a salad.")]),
        ]
river_objs += [
    # round 26 (the panel: from the river's way in, (360, 550), the anona at (330, 476) read as in her hand): left on
    # the gravel, clear of her whole figure as she arrives, and her kneel to it beside it
    FOOD('anona', 'Green fruit', 'A scaly green fruit lying on the gravel.', (284, 500),
         "A green fruit with skin like a pine cone, fallen off a tree at the edge of the bar: anona, the custard "
         "apple. Fruit I can name.",
         "Soft and white inside, custard with black seeds in it. I eat the whole thing with my fingers.",
         sprite='food_anona', walk_to=(342, 515, 'left'), box=(50, 34)),
]

LIFE = {
    # the crash: a hummingbird at the red heliconia (a joke). Round 13 (the Director): it hovers at the bracts of the
    # right-hand pair at the foot of the room, darting between the two flowers (one stateless loop on a canvas whose
    # top-left is painting pixel (52, 204): build_sprites.py hummer_loop; x = 2 * 52 + 45, y = 226 * 8 / 3)
    'crash': creature('crash_hummingbird', 'Hummingbird', 'A green hummingbird at the red flowers.', 'hummingbird',
                      (149, 603),
                      "A hummingbird working the red heliconia, a green spark on a wire. Something in this clearing "
                      "still flies better than the Cub.",
                      "It's gone before my hand is up, at a speed I'd have liked on the way down.",
                      "Sorry about the noise this morning. It hangs there, unimpressed, then goes back to the flowers.",
                      flee=([(110, 540), (60, 470), (-40, 420)], 0.7, 'left'), hit=22, size=(20, 16)),
    'creek': [*butterfly('creek', MORPHO, (592, 285),
                         "A blue morpho, blue as a gas flame. Wings shut, it's a dead brown leaf; open, you could see "
                         "it from the air.",
                         "I reach and it's off, flicking up through the bamboo like a struck match.",
                         "Stay put. I'm not after you; I'm after the water."),
              *frog('creek', (205, 332),
                    "A tree frog with red eyes and orange feet, stuck to the leaf like a stamp. Frogs mean water "
                    "close by. I'd noticed.",
                    "It sticks to my finger for a second, thinks better of it, and hops off into the leaves.",
                    "It has the look of a frog that has heard it all before.",
                    way=[(192, 316), (178, 370)])],             # into the ferns below its boulder
    # the falls: the kingfisher's dive shows where the water goes (below), and a sulphur in the spray
    'falls': butterfly('falls', SULPHUR, (742, 590),
                       "A yellow butterfly drinking off the wet rock in the spray. Butterflies puddle where there's "
                       "water. There's plenty here.",
                       "Off it goes, out over the edge. Which is more than I'm doing.",
                       "Mind the edge. Advice I'm taking myself.", up=1),
    'fig': butterfly('fig', SULPHUR, (800, 318),
                     "A yellow butterfly sunning on the leaves: the only thing at this fig not trying to rob me.",
                     "It loops away up the trunk, high over the monkey's head.",
                     "If you see a little silver mirror up there, it's mine."),
    'trail': butterfly('trail', SULPHUR, (790, 318),
                       "A yellow butterfly on the old man's thatch, sipping at the damp. They come for the salt "
                       "where people live.",
                       "It lifts off in a yellow flutter and goes round the shelter.",
                       "Tell him I'm coming back. It doesn't."),
    'cave': frog('cave', (700, 530),                    # on the rock at the wall's foot (it sat on the wall)
                 "A frog on the wet rock at the cave's mouth. Even it won't go further in without a light.",
                 "It hops back into the ferns, away from the dark. Sensible frog.",
                 "After you. No? Thought not.", way=[(738, 510), (790, 526)]) + [   # into the ferns
        # round 13: a second living thing in the room, a bat under the arch's lip. Round 14 (the Critic, Designer and
        # Polish Lead: "a brown dot"): it drops off the lip a moment after she comes in and every dozen seconds after,
        # flutters a figure-eight in the dark mouth and hangs itself up again, one loop on one pass-through sheet over
        # the arch (build_sprites.py bat_loop, placed by its sidecar's anchor), and a plain hotspot at the roost takes
        # the clicks (like the falls' kingfisher). Stateless: nothing is shown, hidden or moved, so no proof state.
        prop('cave_bat_loop', 'Bat', *AT('bat'), S('bat', pass_through=True, sequence=BAT_SEQUENCE)),
        obj('cave_bat', 'Bat', 'A little bat under the arch.', 456, 198, 44, 52, [
            I('look', SAY("A little bat hung by its toes from the lip of the arch, wrapped up tight. Every so often it "
                          "drops off, flutters a figure-eight in the mouth and hangs itself up again, where the air "
                          "moves."), in_place=True),
            I('hand', [SAY("I reach up and it squeaks at me, thin as a pin, without opening its wings. Let it sleep."),
                       *SFX('bat_squeak')], in_place=True),
            I('talk', SAY("Goodnight. Or good morning, whichever it is for you."), in_place=True),
        ], look_range=False, walk_to=False)],
    'river': frog('river', (162, 440),
                  "A tree frog on the mossy rock, bright as a sweet. Bright means poison, Pruitt said: look, don't "
                  "lick.",
                  "It plops into the river and goes off downstream, the lucky thing.",
                  "If you see a boat, wave.", way=[(140, 424), (108, 458)]),   # into the river
    'pool': [*butterfly('pool', MORPHO, (128, 292),
                        "A blue morpho over the spring, flashing on and off as it flaps: blue, brown, blue. Like a "
                        "signal lamp with a loose wire.",
                        "It flickers away over the water and is gone into the green.",
                        "Show me how you do that flash. I've a mirror and nobody to aim it at."),
             *frog('pool', (300, 548),
                   "A frog sitting where the cold water spills out of the pool. The best seat in the house.",
                   "It's off the stone and into the outflow with a plop.",
                   "Don't get up. It doesn't.", way=[(278, 528), (238, 532)])],  # into the outflow
    'aguada': [*butterfly('aguada', MORPHO, (806, 318),
                          "A blue morpho flicking along the reeds. It never lands near the water. Clever butterfly.",
                          "It goes off over the reeds, well clear of the pond.",
                          "Keep away from the edge. Both of us.", up=1),
               # the reservoir counts every move (the crocodile), so its creatures change no state: the morpho's going
               # is the engine's `leave` (no state), and the frog stays put
               *frog('aguada', (778, 478),
                     "A frog on the reeds, very still. Everything here is very still. I don't like it.",
                     "It peeps at me and shuffles round on its reed to face the water instead. Not going in either, then.",
                     "Anything big down there? It isn't saying.", stay=True)],
}
hill_objs += butterfly('aguada_hill', SULPHUR, (312, 364),
                       "A yellow butterfly on the terrace flowers, as calm as if there'd never been a crocodile.",
                       "It drifts off over the terrace's edge and down toward the water.",
                       "You can fly over the pond. Show-off.")
# round 13: an anole doing push-ups on the altar. Round 14 ("lost on the stone"): lime green, on the altar's rim so it
# and its big red dewlap stand against the dark trees behind, the dewlap out every few seconds (build_sprites.py; its
# sidecar's anchor places it), stateless
hill_objs += creature('aguada_hill_anole', 'Anole', 'A little green lizard on the altar stone.', 'anole', AT('anole'),
                      "An anole on the altar's rim, bobbing up and down and flashing a red throat at me. Whoever "
                      "this place was built for, he's taken it over.",
                      "My hand comes near and his claws scratch on the stone, ready to go. His altar, not mine.",
                      "Yes, your majesty. I'm only passing through.",
                      hit=22, size=(34, 12), fx=SFX('claw_scratch'),
                      sequence=[0] * 8 + [1, 2, 2, 2, 2, 1, 0, 1, 2, 2, 2, 1] + [0] * 6 + [1, 0, 1, 0])

# the big ones: one creature with a job in each room that had none (the World Builder's list, round 12)
# the canopy (a clue): a toucan on the branch beside her, looking west to the river
canopy_objs += creature('canopy_toucan', 'Toucan', 'A toucan on the branch.', 'toucan', (746, 566),
                        "A keel-billed toucan on the branch beside me, beak like a painted banana. It keeps turning "
                        "that beak west, to the silver line in the trees. Even the birds know where the water is.",
                        "It hops twice along the branch, decides I'm not fruit, and flaps off west toward the river.",
                        "Which way's the river? It points that beak west. Show-off.",
                        flee=([(700, 540), (520, 380), (220, 240), (-60, 200)], 2.6, 'left'), fly='toucan_fly', flip=True,
                        size=(56, 52))
# the ridge (a clue): howlers in the dead pines, roaring as she comes up (the roar frame plays its sound)
HOWLER_ROAR = {'1': 'audio/howler_roar.mp3'} if have('audio/howler_roar.mp3') else {}
ridge_objs += [
    *creature('ridge_howler', 'Howler monkeys', 'Two black howler monkeys up in the dead pines.', 'howler', (463, 330),
              "Howler monkeys in the dead pines, roaring at me like lions with colds. Howlers live in big trees, and "
              "the big trees grow down where the water is.",
              "I wave up at them and they roar down at me. They're up a dead tree, and I'd rather they stayed there.",
              "I roar back. They roar louder. Fair enough: it's their ridge.",
              sequence=[1, 1, 1, 1] + [0] * 40, frame_sounds=HOWLER_ROAR, size=(28, 40), fx=SFX('howler_roar')),
    *creature('ridge_howler2', 'Howler monkeys', 'A black howler monkey up in a dead pine.', 'howler', (752, 64),
              "Another one up the tall snag, keeping watch. They roar to tell the next troop where they are. All of "
              "them down the slope, where it's green.",
              "Forty feet up a dead pine, and it roars down at me for asking. It can keep its ridge.",
              "Shh. It roars at me anyway.",
              sequence=[0] * 22 + [1, 1, 1, 1] + [0] * 18, flip=True, size=(28, 40), fx=SFX('howler_roar')),
]
# the chicle grove (a joke): an agouti stealing the fallen zapotes, gone when she stoops for one (AGOUTI_RUN below)
chicle_objs += creature('chicle_agouti', 'Agouti', 'A chestnut agouti by the fallen fruit.', 'agouti', (378, 548),
                        "An agouti, a sort of rabbit-sized guinea pig, stealing the chiclero's fallen zapotes. We're "
                        "in the same line of work.",
                        "One step toward it and it's off into the ferns with a zapote in its teeth.",
                        "Save some for me. It doesn't.",
                        flee=([(300, 545), (150, 530), (-60, 520)], 1.1, 'left'), fly='agouti_run', flip=True, size=(46, 22),
                        sequence=[0] * 14 + [1, 0, 1, 1, 0, 1] + [0] * 10,           # round 13: it nibbles
                        stateless=False)       # the zapote's Hand sends it off too, so its going is the effects
# round 13: a sulphur resting on the red flowers behind the cauldron, opening and shutting its wings (stateless)
chicle_objs += creature('chicle_sulphur', SULPHUR[1], SULPHUR[2], 'sulphur', (591, 299),
                        "A yellow butterfly on the red flowers, opening and shutting its wings, slow as a fan in a "
                        "hot office.",
                        "My hand comes near and its wings whir. I'd only knock the petals off. I leave it be.",
                        "You and me both, looking for something sweet.",
                        size=(24, 16), fx=SFX('wing_whir'), sequence=[5] * 12 + [4, 0, 1, 0, 4] + [5] * 8)
# the ruin (life): two coatis, tails up, walk in across the back of the plaza each time she comes, and root by the stair
# Dec 22 2026 (the owner: "superimposed kind of weirdly on the temple ... have them come up to our character in the
# dirt"): they root on the open dirt right of the stair's base, in front of the fallen blocks (whose bases end about
# y 540), each with a contact shadow; they come in along the plaza's back edge from the east (the floor's own way to
# the aguada, behind the big boulder at the right), round the block's right end, and down onto the dirt
RUIN_COATIS = [('ruin_coati', (590, 550), 4.0, [0] * 16 + [1, 1, 1, 0, 1, 1, 1] + [0] * 12 + [2, 0, 2]),
               ('ruin_coati2', (704, 556), 4.6, [0] * 7 + [2, 0, 2] + [0] * 14 + [1, 1, 0, 1, 1] + [0] * 9)]
COATI_IN = [(1010, 500), (824, 504), (734, 530)]       # the enter's way, before each one's spot
COATI_SHADOW = {'width': 34, 'height': 5, 'color': 'rgba(18,24,14,0.7)', 'opacity': 0.55, 'offset_y': -1}
# Dec 22 2026 (the owner: "they need to like run into that door and disappear. They just like evaporate up on the
# wall"): each runs up the stair (the first on its treads, the second up the stepped side beside them) to the
# doorway at its top (about x 532-568, sill y 187) and goes over the sill into the dark of the door, fading there
COATI_WAYS = {'ruin_coati': [(548, 528), (516, 494), (500, 456), (506, 380), (520, 300), (534, 232), (545, 196), (549, 186), (550, 172)],
              'ruin_coati2': [(660, 552), (612, 548), (546, 526), (526, 490), (574, 420), (578, 344), (566, 258), (557, 204), (553, 188), (552, 176)]}
COATI_FACING = {'ruin_coati': 'right', 'ruin_coati2': 'left'}
ruin_objs += [{**o, 'shadow': COATI_SHADOW, 'leave': {**o['leave'], 'fade_out': 0.3}} if o.get('leave') else o
              for o in (o for cid, at, secs, seq in RUIN_COATIS for o in creature(
    cid, 'Coatis', 'Two coatis rooting at the foot of the stair, tails straight up.', 'coati', at,
    "Two coatis rooting round the foot of the stair, tails straight up like flagpoles. They walked in as if they own "
    "the place. They probably do.",
    "They trot off up the stair with their tails up, offended.",
    "Good morning. They keep rooting. I'm not a beetle, so I'm not interesting.",
    flee=(COATI_WAYS[cid], 3.0, COATI_FACING[cid]), fly='coati_walk', flip=True,
    size=(40, 40), sequence=seq,                          # round 13: rooting (the snout down a row) and a tail flick
    enter=(COATI_IN, secs, 'left'),                       # every visit they walk in from the east, tails up (`enter`)
    group=[c[0] for c in RUIN_COATIS]))]                   # round 16: "They trot off": a Hand on either sends both
# polish round 5 (the Polish Lead: her shoo still began on a hand held out at coatis 300 units off): a Hand walks her
# up to the one she clicked, a body width left of it on the dirt, facing it, and the clap shoos them from there (Look
# and Talk still answer from where she stands)
COATI_REACH = {'ruin_coati': (548, 560), 'ruin_coati2': (662, 566)}
for _o in ruin_objs:
    if _o['id'] in COATI_REACH:
        _o['walk_to'] = {'x': COATI_REACH[_o['id']][0], 'y': COATI_REACH[_o['id']][1], 'facing': 'right'}
        for _it in _o['interactions']:
            if _it['verb'] == 'hand':
                _it.pop('in_place', None)
# ... and (the Polish Lead: the pair read as one frame cloned side by side) the nearer one, once in, turns round to
# root facing the stair and her, the other still facing the way they came
_o = next(o for o in ruin_objs if o['id'] == 'ruin_coati')
_o['sprite'] = {**_o['sprite'], 'flip': False}

# the spring pool (a joke): a peccary pair at the far edge (the jobos' Look names "the pigs"), rooting (their idle frame:
# the snout down). Round 13 moved them off the moss rock; round 14 (the Polish Lead: "on the waterline, without
# shadows"): both stand on the dry white sand below the foam band, left of the rock and behind the tip of her floor
# (painting pixels (345, 210) and (361, 203)), each with a contact shadow like hers, and they trot off up the sand strip
# between the water and the rock to the roots. Round 15: read at their real size (about 30% of her height), the
# pair spread out (at 56 units wide they stood in each other) and the second a row off the foam, behind her floor's tip.
# Round 16 (the Polish Lead: "the leaver is drawn over the foreground boulder"): a Hand on either sends both
# (`group`), each up the sand strip behind the mossy boulder's top edge (about y 525-545 from x 715 to 860), over
# the grey rock behind it and into the dark gap between the roots (painting about (850, 420)), fading as it goes in
POOL_PECCARIES = (('pool_peccary', (668, 563), False, [0] * 10 + [1, 1, 1, 0, 1, 1] + [0] * 8,
                   [(698, 531), (744, 513), (786, 502), (818, 474), (848, 446)], 2.2),
                  ('pool_peccary2', (724, 549), True, [0] * 4 + [1, 1, 0, 1, 1, 1] + [0] * 14,
                   [(736, 522), (772, 508), (806, 484), (836, 456), (862, 436)], 1.9))
PECCARY_SHADOW = {'width': 46, 'height': 6, 'color': 'rgba(18,24,14,0.7)', 'opacity': 0.6, 'offset_y': -1}
pool_objs += [{**o, 'shadow': PECCARY_SHADOW, 'leave': {**o['leave'], 'fade_out': 0.5}}
              for pid, at, fl, seq, way, secs in POOL_PECCARIES
              for o in creature(
    pid, 'Peccaries', 'Two collared peccaries at the far edge of the pool.', 'peccary', at,
    "Two peccaries at the far edge, rooting in the sand: the pigs that eat the jobos. They smell like a wet goat "
    "from here.",
    "I clap. They clack their teeth at me and trot off into the roots. Points to them.",
    "Leave me a jobo or two. They don't look up. That's a no.",
    flee=(way, secs, 'right'), fly='peccary_trot', flip=fl, group=[c[0] for c in POOL_PECCARIES],
    size=(52, 40), sequence=seq)]                         # round 15: read at 20 game pixels tall (build_sprites.py)
# the river (a vista): two egrets fishing the shallows, gone when the fire catches (EGRETS_OFF, the driftwood)
RIVER_EGRETS = [('river_egret', (500, 432)), ('river_egret2', (630, 420))]
river_objs += [o for eid, at in RIVER_EGRETS for o in (
    obj(eid, 'Egrets', 'Two white egrets fishing in the shallows.', at[0], at[1], 26, 44, [
        I('look', SAY("Two white egrets fishing the shallows across the bar, still as posts. They'll be the first to "
                      "see a boat, and the first to go if I make a fuss."), in_place=True),
        I('hand', [SAY("I clap from the bar. One croaks back like a rusty gate and goes on fishing."),
                     *SFX('egret_croak')], in_place=True),
        I('talk', SAY("Keep an eye out for a boat. One lifts a foot and puts it down again. I'll take that as a "
                      "yes."), in_place=True),
    ], sprite=S('egret', pass_through=False, hit_min=26), look_range=False, walk_to=False,
        visible_when=[ANY(drift_bare, drift_laid)]),
    prop(f'{eid}_run', 'Egret', *at, S('egret_fly', pass_through=True), visible=False))]
EGRETS_OFF = [e for i, (eid, (x, y)) in enumerate(RIVER_EGRETS) for e in (
    SHOW(f'{eid}_run'), MOVE_OBJ(f'{eid}_run', [(x + 40, y - 70), (x + 160 + 40 * i, y - 190), (1010, 120 - 30 * i)],
                                 3.2 + 0.4 * i, facing='right', hide_at_end=True))]
# the falls (a clue): a kingfisher on the lip, diving straight down the falls into the pool below and coming back up
# (one tall pass-through sheet, build_sprites.py); a plain hotspot at its perch takes the clicks
falls_objs += [
    prop('falls_kingfisher_dive', 'Kingfisher', 404, 716, S('kingfisher_dive', pass_through=True)),
    obj('falls_kingfisher', 'Kingfisher', 'A kingfisher on the lip of the falls.', 388, 420, 32, 32, [
        I('look', SAY("A kingfisher on the lip of the falls. Every so often it drops straight down the water into the "
                      "pool below and comes up with a fish. The water goes on down there, and so must I."),
          in_place=True),
        I('hand', SAY("It's on the lip of a fifty-foot drop. So, no."), in_place=True),
        I('talk', SAY("Take me with you. It dives without me."), in_place=True),
    ], look_range=False, walk_to=False),
]
# the swath (a warning and a joke): a vulture on the snapped tops, patient; a Hand sends it up, and it lands again
swath_objs += creature('swath_vulture', 'Vulture', 'A black vulture on a snapped tree top.', 'vulture_perch', (655, 254),
                       "A vulture on the snapped tops, looking me over like a menu. Dry season, a crashed plane, a "
                       "woman with no water: he's done the sums. I'll keep my bamboo full.",
                       "Shoo! He flaps off over the trees, slow and heavy. He'll be back. They always are.",
                       "Not today. He looks unconvinced.",
                       flee=([(700, 180), (820, 90), (1020, 40)], 2.4, 'right'), fly='vulture_fly', size=(30, 40),
                       sequence=[0] * 18 + [1, 1, 1, 1, 1] + [0] * 12 + [2, 2, 2])   # round 13: a head turn, a hunch
# round 13: leafcutter ants in file along the fallen log's top edge (build_sprites.py ant_file reads the edge off the
# painting). Round 14 ("two green pixels"): the file runs the log's whole lit top and every other ant holds up a leaf
# scrap 4 x 3 pixels with a lit top; its sidecar's anchor places it. Stateless
swath_objs += creature('swath_ants', 'Leafcutter ants', 'Leafcutter ants in file along the fallen log.', 'ants',
                       AT('ants'),
                       "Leafcutter ants in single file along the log, every other one carrying a scrap of green leaf "
                       "over its head like a sail. They know exactly where they're going.",
                       "Leafcutters bite. I hold my hand near and hear them, a dry ticking of leaf scraps. I leave "
                       "them to it.",
                       "Carry on. Somebody round here knows the way home.",
                       size=(136, 46), fx=SFX('leaf_ticks'))
# the egrets lift off the bar as the fire catches (both ways of lighting it), and the agouti bolts when she stoops for
# a zapote (it slides off on its resting frame if she reaches for the fruit first; already gone, nothing shows)
for o in river_objs:
    if o['id'] == 'driftwood':
        for it in o['interactions']:
            if any(e.get('type') == 'show_object' and e.get('object') == 'signal_fire' for e in it['then']):
                it['then'] += EGRETS_OFF
for o in chicle_objs:
    if o['id'] == 'zapote':
        for it in o['interactions']:
            if it['verb'] == 'hand':
                it['then'].append(MOVE_OBJ('chicle_agouti', [(250, 540), (-60, 520)], 0.9, facing='left',
                                           hide_at_end=True))
for room, objs in (('crash', crash_objs), ('creek', creek_objs), ('falls', falls_objs), ('fig', fig_objs),
                   ('trail', trail_objs), ('cave', cave_objs), ('river', river_objs), ('pool', pool_objs),
                   ('aguada', aguada_objs)):
    objs += LIFE[room]

objects = [nell, *crash_objs, *creek_objs, *falls_objs, *fig_objs, *canopy_objs, *trail_objs, *ridge_objs,
           *cave_objs, *river_objs, *pool_objs, *swath_objs, *chicle_objs, *ruin_objs, *aguada_objs,
           *hill_objs]

# ── items ────────────────────────────────────────────────────────────────────────────────────────────────────────
ITEM_FALLBACK = {
    # first-room panel round 3 (the one line said on eight-plus tries in the crash): a pool of four, and own lines on
    # the tin, the big tree, the sky and the hummingbird (ITEM_LINES)
    # first-room panel round 4 (Jan 2 2027, voiced): two lines that said the same thing replaced, and "Sparks won't do
    # anything there." (heard on the creek path) gone, the path given its own line (ITEM_LINES)
    'lighter': ["I'd only be wasting the flint.",
                "I'd be lighting it for the pleasure of watching the spark go out.",
                "This lighter has a few hundred sparks left in it. I'm not throwing them at that."],
    # first-room panel round 2 (the one line on four of eight tries in the crash): a pool of three
    'machete': ["Not everything needs chopping.", "Save the edge for something in my way.",
                "Swinging at that would only dull the blade."],
    'tinder': "The crumbs are for a fire.",
    'bamboo_tube': "It's a pot, and it's empty. Creek water goes in it.",
    'tube_creek': "That water's for boiling, not pouring around.",
    'tube_boiled': "Boiled water's for drinking. Me, not that.",
    'bananas': "Bananas are for eating, or for trading with a monkey.",
    'mirror': "The mirror's for signalling. There's nobody there to signal.",
    'liana': "Good rope. It needs something strong to tie to.",
    'ocote': "Fatwood needs a real flame.",
    'torch': "The torch is for lighting the way, or lighting a fire.",
    'green_leaves': "Green leaves are for smoke, on a fire, under open sky.",
    'mail_sack': "The mail goes to the coast, not into the jungle.",
}
items = [
    pocket('lighter', 'Lighter', 'My Zippo, out of fuel.', 'lighter',
           "My Zippo. Bone dry since Tuesday. The flint still throws a spark, if I give it something fine enough to catch."),
    pocket('machete', 'Machete', 'A twenty-inch machete.', 'machete',
           "Twenty inches of Collins steel. Every bush pilot down here carries one behind the seat."),
    pocket('tinder', 'Termite crumbs', 'Dry crumbs from a termite nest.', 'tinder',
           "Dry, crumbly, fine as sawdust. Termite nest: the tinder that's dry when nothing else is."),
    pocket('bamboo_tube', 'Bamboo tube', 'A green bamboo pot, empty.', 'bamboo_tube',
           "One joint of green bamboo, the node for a bottom. A pot that won't burn while there's water in it."),
    pocket('tube_creek', 'Creek water', 'Clear and cold, and not safe until it has boiled.', 'tube_creek',
           "Creek water. Clear, cold, and not to be trusted until it's boiled."),
    pocket('tube_boiled', 'Boiled water', 'Safe to drink once it cools, and it travels.', 'tube_boiled',
           "Boiled and cooling. Safe to drink, and safe to carry."),
    pocket('bananas', 'Bananas', 'A hand of small wild bananas.', 'bananas',
           "Small wild bananas, freckled and sweet. Food I can name."),
    pocket('mirror', 'Signal mirror', 'A steel signal mirror with a sighting hole.', 'mirror',
           "Polished steel with a hole in the middle to sight through. Arm out, fingers in a V, and put the light "
           "where you're aiming."),
    pocket('liana', 'Liana', 'A coil of woody liana.', 'liana',
           "Thirty feet of liana, tough and springy. The chicleros call it bejuco and use it as rope."),
    pocket('ocote', 'Ocote', 'A stick of resinous pine heartwood.', 'ocote',
           "Fat pine, heavy with resin. It wants a flame to start and won't go out in the rain."),
    pocket('torch', 'Torch', 'A burning stick of ocote.', 'torch',
           "Burning ocote, bright and smoky. It'll go for an hour."),
    pocket('green_leaves', 'Green leaves', 'An armful of green cane leaves.', 'green_leaves',
           "Green leaves, heavy with sap. On a hot fire they'll smoke white."),
    pocket('mail_sack', 'Mail sack', 'A canvas mail sack off the Cub.', 'mail_sack',
           "Canvas, padlocked, damp. Flores to the coast, and somebody's waiting at the other end."),
]
# the lit torch is in her hand from the fire to the river (a wearable on the sets' `hand` points; it goes into the
# signal fire with `remove_item`). Panel round 2: she talked about the flame with nothing in her hands.
TORCH_HELD = {'slot': 'hand', 'sprite_file': 'sprites/torch_held.png', 'frame_width': NELL['torch']['frame_width'],
              'frame_height': NELL['torch']['frame_height'], 'anchor': 'hand', 'pivot': NELL['torch']['pivot'],
              # round 18 (the owner: the torch in her hand, not on her wrist): out from the fist, leaning clear of her
              # arm, its own picture side-on and from behind (build_sprites.py held_torch)
              'side': NELL['torch']['side'], 'back': NELL['torch']['back'],
              'sprite_sets': {'idle': 'idle_torch', 'walk': 'walk_torch'},
              'auto_equip': True}
for it in items:
    if it['id'] == 'torch':
        it['wearable'] = TORCH_HELD
    if it['id'] == 'machete':
        it['wearable'] = MACHETE['wearable']
    it['icon_file'] = f'items/{it["id"]}.png'
    it.pop('icon', None)
    fb = ITEM_FALLBACK[it['id']]
    it['fallback'] = list(fb) if isinstance(fb, list) else [fb]

COMBOS = [combo(a, b, a, text, consumes=False) for a, b, text in [
    ('lighter', 'tinder', "Not in my pocket. Tinder goes in a fire ring, on dry ground."),
    ('lighter', 'ocote', "Sparks bounce off it. Fatwood needs a flame to get going."),
    ('lighter', 'green_leaves', "Green leaves don't burn. They smoke, once a fire's hot."),
    ('machete', 'ocote', "It's split already."),
    ('machete', 'bamboo_tube', "It's cut. One more cut and it's a pipe instead of a pot."),
    ('liana', 'machete', "Cut good rope shorter? It'll want all its length."),
    ('torch', 'green_leaves', "That'd just put the torch out."),
    ('torch', 'tube_creek', "A torch won't boil water. It needs to sit in coals."),
    ('tinder', 'ocote', "Both of them for a fire, but neither one lights the other."),
    ('mirror', 'torch', "A mirror signals with the sun, not a torch."),
    ('bananas', 'machete', "They peel fine by hand."),
]]

# ── recorded music (owner, Dec 19 2026), the way the old adventure games scored a big world: a few area themes, each
# heard across a stretch of screens, in one earthy palette (gourd marimba, clay ocarina, log drums, shakers). ElevenLabs
# takes, each cut on its own phrase line into a seamless loop (raw takes in audio/music/source/): the jungle theme on
# most screens, the water theme by the creek, falls, pool and river, the ancient one (the fig's loop for now) at the
# fig, the ruin and the reservoir; the opening has its own piece; the cave and the finale their own cues (Dec 20 2026).
# The jungle theme was re-recorded hushed on Dec 21 2026 (the owner: after the crash it was "upbeat and motivational
# almost"): dazed, wary, warm but unresolved, no beat (scripts/make_music.py writes area_jungle.mp3 from jungle_hush_v1).
# RECORDED_MUSIC = False puts the chiptune back everywhere.
RECORDED_MUSIC = all(have(f) for f in ('audio/music/jungle_intro.mp3', 'audio/music/area_jungle.mp3'))
AREA_MUSIC = {'water': ('creek', 'falls', 'pool', 'river'), 'ancient': ('fig', 'ruin', 'aguada', 'aguada_hill')}
AREA_FILE = {'water': 'audio/music/area_water.mp3', 'ancient': 'audio/music/jungle_fig.mp3'}
# the cave's own recorded cue (Dec 20 2026, scripts/make_music.py), else the chiptune
CAVE_MUSIC = ('audio/music/cave.mp3' if RECORDED_MUSIC and have('audio/music/cave.mp3') else 'audio/music_cave.mp3')
# the finale's (the rescue at the river, hopeful and rising: once the smoke is up), else its chiptune
FINALE_MUSIC = ('audio/music/finale.mp3' if RECORDED_MUSIC and have('audio/music/finale.mp3')
                else 'audio/music_finale.mp3' if have('audio/music_finale.mp3') else None)

# ── the intro cinematic (setting.intro_scenes, about 20 s): three scenes that blend like a film, read by the narrator ──
# The platform standard (owner, Dec 19 2026): 15-20 s, two or three scenes joined by dissolves, a few lines of back story
# read by the one narrator every adventure shares (David, library voice ppLqTilh7rH7fbUVlXsf; Follow the Water first, owner Dec 19 2026), ending on the first room.
#   1. Flores at dawn (backgrounds/strip.webp, prompts/strip.txt, Dec 19 2026): the island town across the lake, the
#      mail sacks on the cart, and the Cub (sprites/plane.png) running up, rolling and climbing out to the east. The
#      back story: where, when, who and why she is over the mountains. Dissolves into
#   2. the valley from high above its south end (backgrounds/valley.webp, prompts/valley.txt), drawn for the opening
#      alone (Dec 18 2026, the owner: the opening used to reuse the view from the fig's top, so the Cub went down far
#      out in front of the very tree that stands one screen east of the wreck): the giant fig is the landmark, and the
#      Cub dies over the valley and dives into the plain treetops just west (left) of it, where the map puts the crash;
#      the falls further west, the burnt ridge and the river to the north. The Cub crosses on one long eased path cut at
#      its middle, where it moves at an even speed; at the cut a second copy, nose down, takes over and dives into the
#      trees. That copy's move starts a quarter of the way into its own ease (a negative move delay), so it leaves the
#      hand-off at speed instead of stopping there. Its smoke column dissolves into
#   3. the crash room itself, smoke off the cowling on the same spot of the frame (a match dissolve), Nell sitting under
#      the wing; it cuts onto the same room as play begins, and the game's wake-up fades in on that picture.
# Every narrator line is a caption wired to its clip (NARR: audio/voice/intro_narr_0N.mp3, or a take installed by exact
# text in voices.json), so David's takes attach on the next build. Sounds: make_intro_audio.py (the takeoff's run-up
# at 1.4 s and lift at 3.6 s; the flight's cough at 2.7 s, dead about 4 s, the crash at INTRO_CRASH).
def NARR(clip, text, **kw):
    """An intro line the platform narrator reads: its take by exact text, else audio/voice/<clip>.mp3 once installed."""
    v = NV(clip, text)
    # owner, Dec 19 2026: the narrator 25% down in the opening (the line's `volume`; the clips stay mastered at -16)
    return {'text': text, **({'voice': v, 'volume': 0.75} if v else {}), **kw}

INTRO_LINES = [   # (clip, text): the batch file and the intro read the same words
    ('intro_narr_01', "Flores, in the Petén. March, 1953."),
    ('intro_narr_02', "Twice a week, Nell Ferris flew the mail over the Maya Mountains."),
    ('intro_narr_03', "Two hundred miles of trees. One engine."),
    ('intro_narr_04', "It picked a poor place to quit."),
    # owner, Dec 19 2026: "She walked away from it. Mostly." cut (the wry laugh didn't sit there); Dec 20 2026: "The
    # rest is up to you." (intro_narr_05b, its take since deleted) cut too, so the crash room is the ticking engine and her first line
    # who Pruitt is and what he taught her (owner, Dec 19 2026: "I don't know who Pruitt is"; Dec 20 2026: "he says she
    # was taught 3 things, and then it goes into the next scene without saying anything"): the rule itself, said over
    # the mountains, so her first line, "Pruitt's rules, then", pays off what we heard
    ('intro_narr_06c', "Two years before, at the jungle school in Panama, a sergeant named Pruitt had drilled one rule into her."),
    ('intro_narr_07', "If you come down in the trees, find water, and follow it. Streams find rivers. Rivers find people."),
]
NL = [NARR(c, t) for c, t in INTRO_LINES]

def _ease(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)

PUSH_SECONDS = 1.5


def _plane_scene():
    pw = S('plane')
    plane = {k: pw[k] for k in ('file', 'frame_width', 'frame_height', 'columns')}
    bird = {k: S('bird')[k] for k in ('file', 'frame_width', 'frame_height', 'columns')}
    a_from, a_to, a_secs, cut = (-160, 150), (760, 230), 9.0, 5.4           # sprite A: level flight, cut at `cut` s
    ka = _ease(cut / a_secs)
    hand = (a_from[0] + (a_to[0] - a_from[0]) * ka, a_from[1] + (a_to[1] - a_from[1]) * ka)
    b_to, b_secs, b_lead, b_show = (445, 445), 2.0, 0.5, 1.55               # sprite B: the dive, just west of the fig
    kb = _ease(b_lead / b_secs)
    b_from = tuple(round((h - kb * e) / (1 - kb), 1) for h, e in zip(hand, b_to))
    crash_at = cut + b_show
    return crash_at, {
        'background': 'backgrounds/valley.webp',
        # round 20 (the panel: the crash had no punch): the camera pushes in on the dive and lands on the impact
        # (zoom 1.3 when she hits, the impact on the same spot of the frame as before, so the smoke still matches the
        # cowling's in the dissolve), then holds
        # round 21 (the panel: spread over 7 s, the push-in barely read): held near 1.06, then 1.06 to 1.3 in the last
        # 1.5 s into the flash (camera `delay`)
        'camera': {'from': {'zoom': 1.06, 'x': -10, 'y': 0}, 'to': {'zoom': 1.3, 'x': -40, 'y': 28},
                   'seconds': PUSH_SECONDS, 'delay': round(crash_at + 0.2 - PUSH_SECONDS, 2)},
        'sprites': [
            {**plane, 'frame_rate': 4, 'frames': [0] * 11 + [1, 0, 1, 0, 0, 1, 1], 'loop': False, 'scale': 0.7,
             'at': list(a_from), 'move': {'to': list(a_to), 'seconds': a_secs}, 'bob': {'amount': 2, 'period': 1.7},
             'until': cut, 'fade': 0.05},
            # round 20: the dive grows as it comes down at us (0.7 to 0.95), so the Cub reads larger as it hits
            {**plane, 'frame_rate': 0, 'frames': [1], 'scale': 0.7, 'rotate': 22, 'spin': 12,
             'at': list(b_from), 'move': {'to': list(b_to), 'scale': 0.95, 'seconds': b_secs, 'delay': -b_lead},
             'delay': cut, 'until': cut + b_show, 'fade': 0.05},
            # birds flushed out of the trees by the crash, fanning out over the canopy (round 11: they were sixteen dark
            # squares that read as dead pixels): the bird sheet's two flap frames, each on its own path and beat
            *({**bird, 'frame_rate': 8 + i, 'scale': 2.0, 'at': [b_to[0] + dx, b_to[1] - 40 + dy],
               'move': {'to': [b_to[0] + tx, b_to[1] + ty], 'seconds': 2.2}, 'delay': crash_at + d,
               'until': crash_at + d + 2.2, 'fade': 0.2}
              for i, (dx, dy, tx, ty, d) in enumerate([(-10, 0, -170, -230, 0.10), (12, -6, 190, -220, 0.18),
                                                        (-24, 8, -110, -280, 0.28), (26, 4, 120, -300, 0.36)])),
        ],
        # the flight and the landing are light and a bit comic since Dec 26 2026 (the owner: the grinding engine and
        # the metal crunch were overdone): a putt-putt, a pop, a slide whistle, a leafy thunk (make_intro_audio.py),
        # quieter than the old ones (heard about -27 and -29 LUFS at these gains; advkit/audio.py --check)
        'sounds': [{'file': 'audio/intro_flight.mp3', 'delay': 0, 'volume': 0.6},
                   {'file': 'audio/intro_crash.mp3', 'delay': crash_at - 0.05, 'volume': 0.5}],
        # no flock of birds after the thunk (owner, Dec 26 2026: the screech was too much; keep it light)
        'effects': [
            # polish round 7 (the Polish Lead: a 16-unit shake for 0.7 s, a 70% cream flash and orange fire sparks read
            # as a violent crash under the owner's light, comic landing sound): a small bump for 0.3 s and a faint
            # flash, no fire, so the picture lands as softly as the thunk; the leaves and the birds carry the hit
            {'type': 'shake', 'amount': 5, 'delay': crash_at, 'until': crash_at + 0.3},
            {'type': 'shade', 'color': [255, 246, 220], 'from': 0.2, 'to': 0, 'seconds': 0.25, 'direction': 'none',
             'delay': crash_at},
            # and a burst of torn leaves (pale lime against the canopy's greens) and splintered wood (pale) thrown up out of the canopy where she went in, falling back
            {'type': 'particles', 'kind': 'sparks', 'region': {'x': b_to[0] - 14, 'y': b_to[1] - 10, 'width': 28, 'height': 10},
             'count': 60, 'every': [99, 99], 'first': 0, 'angle': -90, 'spread': 75, 'speed': 300, 'gravity': 300,
             'size': [3, 6], 'period': [1.3, 2.1], 'color': [176, 206, 84], 'opacity': 1, 'layer': 'front',
             'delay': crash_at},
            {'type': 'particles', 'kind': 'sparks', 'region': {'x': b_to[0] - 10, 'y': b_to[1] - 8, 'width': 20, 'height': 8},
             'count': 24, 'every': [99, 99], 'first': 0, 'angle': -90, 'spread': 55, 'speed': 260, 'gravity': 320,
             'size': [3, 6], 'period': [1.0, 1.7], 'color': [222, 196, 140], 'opacity': 1, 'layer': 'front',
             'delay': crash_at + 0.04},
            {'type': 'sparks', 'at': list(b_to), 'color': [86, 120, 48], 'every': 30, 'delay': crash_at,
             'until': crash_at + 0.5},
            # the smoke: one dense, narrow column of overlapping puffs that widens as it climbs (round 10: 40 puffs
            # over 60 units read as scattered squares). Round 12: the room's own round puffs (a room emitter in the
            # intro), born at the treetops one by one and growing as they rise
            {'type': 'particles', 'kind': 'drift', 'region': {'x': b_to[0] - 28, 'y': b_to[1] - 196, 'width': 56, 'height': 220},
             'count': 90, 'angle': -90, 'spread': 6, 'speed': 70, 'sway': 4, 'period': [1.8, 2.6], 'size': [10, 14], 'grow': 2.0,
             'opacity': 0.8, 'shape': 'puff', 'first': 0, 'color': [214, 210, 200], 'delay': crash_at + 0.1},
        ],
        # round 10: "One engine." lands on the cough (2.7 s); round 11: "It picked a poor place to quit." (4.5-6.75 s)
        # over the glide and the dive, the crash landing just after "quit" (6.95 s), then the smoke climbs
        'lines': [{**NL[2], 'pause': 0.3}, {**NL[3], 'pause': 0.3}],
        'hold': 8.0, 'tail': 0.15,
        # the smoke column out of the trees becomes the smoke off the cowling, on the same spot of the frame
        'transition': 'dissolve', 'transition_seconds': 1.3,
    }

def _strip_scene():
    """Flores at dawn: the Cub runs up by the mail cart, rolls east along the strip and climbs out of the picture."""
    pw = S('plane')
    plane = {k: pw[k] for k in ('file', 'frame_width', 'frame_height', 'columns')}
    # round 10: the roll starts 5 s in (was 1.4), so the Cub is still on the strip as line 2 says who flies it
    start, a_to, a_secs, cut, roll_at = (470, 535), (760, 531), 3.0, 2.2, 5.0    # the roll, cut where she lifts off
    ka = _ease(cut / a_secs)
    hand = (start[0] + (a_to[0] - start[0]) * ka, start[1] + (a_to[1] - start[1]) * ka)
    b_to, b_secs, b_lead = (1300, 170), 5.5, 0.9                              # the climb over the lake, off the right edge
    kb = _ease(b_lead / b_secs)
    b_from = tuple(round((h - kb * e) / (1 - kb), 1) for h, e in zip(hand, b_to))
    return {
        'background': 'backgrounds/strip.webp',
        'fade_in': 2.0,
        **({'music': 'audio/music/jungle_intro.mp3', 'music_loop': False, 'music_volume': 0.375} if RECORDED_MUSIC else {}),   # one 40 s piece, no restart; 25% under the default 0.5
        'camera': {'from': {'zoom': 1.0}, 'to': {'zoom': 1.05, 'x': 18, 'y': 6}, 'seconds': 9},
        'sprites': [
            # the Cub on the strip at one and a half times the valley's size (it is near, the valley shot far), beside the shed and the cart of mail sacks
            {**plane, 'frame_rate': 0, 'frames': [0], 'scale': 1.5, 'at': list(start),
             'move': {'to': list(a_to), 'seconds': a_secs, 'delay': roll_at}, 'until': roll_at + cut, 'fade': 0.001},
            {**plane, 'frame_rate': 0, 'frames': [0], 'scale': 1.5, 'rotate': -9,
             'at': list(b_from), 'move': {'to': list(b_to), 'seconds': b_secs, 'delay': -b_lead},
             'delay': roll_at + cut, 'fade': 0.001},
        ],
        'sounds': [{'file': 'audio/intro_takeoff.mp3', 'delay': roll_at - 1.4, 'volume': 0.6}],   # its run-up at 1.4 s
        # dawn mist lifting off the lake, and the dust the roll kicks up off the red earth
        # polish round 2 (the Polish Lead: pale squares of different sizes hung over the water and the sky): the mist is
        # the rooms' round puffs (an intro room emitter, on the game grid), faint, lying along the far shore's foot
        # where water meets land, not out on the open water's flat blue
        'effects': [{'type': 'particles', 'kind': 'drift', 'region': {'x': 0, 'y': 288, 'width': 960, 'height': 30},
                     'count': 14, 'angle': 0, 'spread': 6, 'speed': 5, 'sway': 2, 'period': [10, 16], 'size': [8, 12],
                     'opacity': 0.16, 'shape': 'puff', 'color': [236, 226, 214]},
                    {'type': 'particles', 'motion': 'rise', 'area': [520, 500, 420, 50], 'count': 14, 'color': [176, 104, 72],
                     'size': 6, 'alpha': 0.45, 'speed': 14, 'delay': roll_at + 1.2, 'grow': 1.5}],
        # a breath before each line (owner, Dec 19 2026: space between the lines, a film's pace, not a reading)
        # round 10 (the opening ran 42.5 s; the platform's bar is 20-30): tighter breaths, no hold past the lines
        'lines': [{**NL[0], 'pause': 0.5}, {**NL[1], 'pause': 0.4}],
        'hold': 0, 'tail': 0.2,
        'transition': 'dissolve', 'transition_seconds': 1.4,
    }

def _mountains_scene():
    """Over the Maya Mountains (backgrounds/mountains.webp, prompts/mountains.txt, Dec 19 2026): the Cub small and steady
    across the open sky above ridge after ridge, while the narrator tells who taught her (Pruitt) and what is under her."""
    pw = S('plane')
    plane = {k: pw[k] for k in ('file', 'frame_width', 'frame_height', 'columns')}
    return {
        'background': 'backgrounds/mountains.webp',
        # round 12 (Film Director: one beat for 17 s, and the plane flew out of frame before the dissolve): the camera
        # pushes in after her, and the Cub, losing height, is still in the frame, lower over the ridges, as the scene
        # dissolves into the engine's cough
        'camera': {'from': {'zoom': 1.02, 'x': -14, 'y': 0}, 'to': {'zoom': 1.16, 'x': 48, 'y': 14}, 'seconds': 17},
        # in at the left edge within a third of a second (round 10). First-room panel round 3 (the Director: still in
        # the frame by the fig as the valley dissolved in, the Cub was seen twice, then entered the valley again from
        # the left): she crosses at a steady pace, losing a little height, and leaves the frame's right edge (942 at
        # the camera's 1.16 push) under the last words, about 16.6 s in, half a second before the dissolve (the scene
        # is about 17.3 s: two takes of 7.5 and 7.9 s with their breaths). Exit right, enter left: the valley shot
        # brings her in once. The move is the middle of a long eased glide (a lead of 8 s of its 40), so she enters
        # moving and her pace hardly changes across the frame.
        'sprites': [{**plane, 'frame_rate': 0, 'frames': [0], 'scale': 0.95, 'at': [-233, 246],
                     'move': {'to': [1626, 290], 'seconds': 40, 'delay': -8}, 'bob': {'amount': 2, 'period': 2.1}}],
        **({'sounds': [{'file': 'audio/intro_cruise.mp3', 'delay': 0, 'volume': 0.6}]} if have('audio/intro_cruise.mp3') else {}),
        # the valley mist drifting, far below; round 25 (the panel: 12-unit squares at a quarter alpha read as boxes
        # over the canopy): fine motes of it, one or two game pixels each, more of them
        'effects': [{'type': 'particles', 'motion': 'drift', 'area': [0, 470, 960, 110], 'count': 30, 'color': [232, 238, 244],
                     'size': 4, 'alpha': 0.3, 'speed': 5}],
        # Pruitt and his rule here, a breath between (about 17 s from the dissolve in to the dissolve out); "Two hundred
        # miles of trees. One engine." is the valley's, where the engine dies
        'lines': [{**NL[4], 'pause': 0.5}, {**NL[5], 'pause': 0.4}],
        'hold': 0, 'tail': 0.3,
        'transition': 'dissolve', 'transition_seconds': 1.4,
    }

INTRO_CRASH, _valley = _plane_scene()
# the crash room as the player first finds it, for the intro's last shot (owner, Dec 19 2026: the cut into the room
# must not flicker): the same sprites at their spots (the lane and its fallen tops, the machete's glint, the two
# hummingbird), the room's own light and its cowling smoke, so the hand-over is one picture
CRASH_LIGHT = {'flicker': False, 'lights': [light(0.42, 0.25, 0.25, [255, 230, 160], 0.2, 0.1, 0.12),
                                           # daylight at the foot of the lane, past the fallen tops (round 10)
                                           light(0.625, 0.99, 0.11, [255, 236, 170], 0.15, 0.05, 0.16, phase=1.3)]}
CRASH_SMOKE = {'kind': 'drift', 'region': [[300, 270], [375, 270], [375, 460], [300, 460]], 'count': 24, 'angle': -90,
               'spread': 12, 'speed': 22, 'sway': 6, 'period': [4, 8], 'size': [7, 10], 'opacity': 0.45, 'shape': 'puff',
               'grow': 1.8, 'color': [176, 172, 160], 'when': [NHAS('machete')]}


def _stage(objs, ids):
    """Intro sprites from room objects: each at its own spot, scale and frames (sprite position is the feet)."""
    by = {o['id']: o for o in objs}
    out = []
    for i in ids:
        o, sp = by[i], by[i]['sprite']
        out.append({**{k: sp[k] for k in ('file', 'frame_width', 'frame_height', 'columns', 'frame_rate', 'scale')},
                    # a flipped room sprite stays flipped in the opening (owner, Dec 26 2026: the machete mirrored
                    # itself at the cut from the opening into the crash room)
                    **({'flip': True} if sp.get('flip') else {}),
                    'at': [o['position']['x'], o['position']['y']]})
    return out


CRASH_BACK = _stage(crash_objs, ['crash_path', 'crash_hummingbird'])     # the floor's, then behind her
CRASH_FRONT = _stage(crash_objs, ['machete_tin', 'lane_brush'])                       # nearer the camera than she is

INTRO = [
    _strip_scene(),
    _mountains_scene(),
    _valley,
    {'background': 'backgrounds/crash.webp',
     # no sound of its own: the cooling engine's ticks are gone (owner, Dec 26 2026: a loud, isolated 3 s motor sound)
     **({'loop': 'audio/ambient_jungle.mp3'} if have('audio/ambient_jungle.mp3') else {}),
     # the smoke off the cowling rises left of her head (she sits by the propeller): the room's own emitter, so the cut
     # into the room keeps the same puffs (round 12)
     'effects': [{'type': 'particles', **{k: v for k, v in CRASH_SMOKE.items() if k != 'when'}}],
     'ambient_lighting': CRASH_LIGHT,
     'sprites': [*CRASH_BACK,
                 {'file': 'sprites/nell_shadow.png', 'frame_width': 50, 'frame_height': 9, 'columns': 1, 'frame_rate': 0,
                  'frames': [0], 'scale': 1, 'at': [SIT_AT[0], SIT_AT[1] + 3]},
                 {**{k: S('nell_sit')[k] for k in ('file', 'frame_width', 'frame_height', 'columns')},
                  'frame_rate': 0, 'frames': [0], 'scale': S('nell_sit')['scale'], 'at': list(SIT_AT)},
                 *CRASH_FRONT],
     # the smoke and the ticking engine, no words (the owner cut "The rest is up to you.", Dec 20 2026): a short hold,
     # then the cut into play and her first line
     'hold': 2.2, 'tail': 0.4, 'transition': 'cut'},
]

# ── the opening ──────────────────────────────────────────────────────────────────────────────────────────────────
# round 23 (the panel: about 70 s from the title to the first free action): the first line comes sooner (1.0 s, was
# 2.2) and the pauses between lines and before she gets up are 0.2 s (were 0.4 and 0.5); every take kept, and a click
# or Space still skips each line. She still gets up after the last locked line, not under it: an impatient click held
# through the moment must find her seated until the moment is over (play.cjs --early-click), and a walk under a locked
# line would read as the click let through.
GETUP = {'type': 'play_pose', 'steps': [{'sprite_set': 'getup', 'seconds': 1.7}],
         'then': [{'type': 'set_character', 'sprite_set': 'idle'},
                  TRAVERSE([CENTRE_AT], from_here=True, facing='down',
                           then=[{'type': 'set_character', 'facing': 'down'},
                                 # not once she has it: a click on the tin made on the walk out is played as it
                                 # ends (round 20: it was dropped), and can land before this line
                                 {'type': 'conditional_effect', 'when': [NHAS('machete')],
                                  'then': [SAY("First things first: the machete in the survival tin.")]}])]}
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=1.0),
    *[BEAT(SAY(t, c, lock=True), after_voice=True, wait=0.2) for c, t in OPENING[1:]],
    # she gets up (her own `getup` set where she sits), is herself again (`idle` from here on, in every room: the
    # crash room's placement is the sitting one), walks out to the middle and turns to us
    BEAT(GETUP, after_voice=True, wait=0.2))

# ── meters: water (a collapse, then a death on the second) and energy (a collapse) ─────────────────────────────────────────────────────────────────────
meters = [
    # both start full (owner, Dec 19 2026: let them explore a little before the meters matter)
    # 20 drops in five squares of four (owner, Dec 19 2026: 12 was too few to work the puzzle out the first time)
    {'id': 'water', 'label': 'Water', 'max': 20, 'initial': 20, 'pip_value': 4, 'cost_per_move': 1, 'color': '#5ab4e6',
     # solved once she has drunk water she boiled herself (DRINK_FIRST): no more drain, off the HUD
     'active_when': [NF('water_solved')], 'visible_when': [NF('water_solved')],
     'tip': "Every walk to another place costs a drop, and each square holds four. Drink before it runs dry: creek water boiled in green bamboo, or the water vine at the fig cut with the machete. Never drink it raw.",
     'warnings': [{'at': 6, 'message': "My mouth is dry as paper. Water soon: boiled, or the vine at the fig.",
                   **({'sound': 'audio/thirst.mp3'} if have('audio/thirst.mp3') else {})},
                  {'at': 2, 'message': "My head's pounding. I need to drink, now."}],
     # Running dry never moves her: with boiled water on her she drinks it where she stands; without, she comes to
     # where she fell (it used to carry her back to the crash, from the river too, which read as a bug).
     'on_empty': [IF([HAS('tube_boiled')],
                     [REM('tube_boiled'), ADD('bamboo_tube'), *WATER_SOLVED,
                      SAY("The world tips and goes grey. I get the bamboo to my mouth and drink the boiled water, all "
                          "of it. Better. The tube's empty again.")],
                     [IF([F('collapsed')],
                         # the meter runs dry as she arrives: the fall waits out her walk in (a walk cuts a pose)
                         [DELAY(2.4, [DEATH("My knees go again, and this time the ground comes up and stays.", "Dry Season",
                                "You'd been warned twice and dropped once, and you walked on dry anyway. Drink before "
                                "you walk: boiled water in the bamboo, or the vine at the fig.", cue='dim',
                                sets=[('dry_out', None)])])],
                         # she drops where she is, the screen goes black on her lying there, and she is up again
                         [SF('collapsed'), {'type': 'meter_set', 'meter': 'water', 'amount': 7},
                          DELAY(2.4, [COME_TO(words=[SAY("I came to where I fell, mouth like sand. I'd walked till I "
                                                   "dropped. Next time I won't get up. Drink first, then walk: "
                                                   "boiled water, or the vine at the fig.")])])])])]},
    {'id': 'energy', 'label': 'Energy', 'max': 5, 'initial': 5, 'color': '#e6b85a',
     'tip': "Hard work wears it down. Eat to get it back: the jungle is full of food you can name (bananas, figs, fallen fruit). Never eat what you can't name.",
     # the low mark only (the HUD's warning colour); the words are the one-shot `energy_low` event (round 18: the
     # warning was a caption lost under the action's own line, and said every time)
     'warnings': [{'at': 1}],
     # round 18 (the owner): she sits down where she is, a hand to her head as at the crash, and gets up again
     'on_empty': [CUE('dim', seconds=1.5), {'type': 'meter_set', 'meter': 'energy', 'amount': 2},
                  SAY("Everything goes grey at the edges, and I have to stop and wait it out. Ten minutes, and I "
                      "can go on. I need to eat."),
                  DELAY(0.3, [{'type': 'play_pose', 'steps': [{'sprite_set': 'sit', 'seconds': 2.6},
                                                              {'sprite_set': 'getup', 'seconds': 1.7}],
                               'then': [{'type': 'set_character', 'sprite_set': 'idle'}]}])]},
]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win', 'death') if have(f'audio/{k}.mp3')}

# ── hints (the LAST matching one shows: least to most specific) ─────────────────────────────────────────────────
H_MACHETE = H("My machete is lying across the survival tin by the Cub.", [NHAS('machete')],
              nudge="A bush pilot never goes anywhere without a blade.")
H_DRINK = H("I should drink: use the boiled water on myself, or cut the thick vine at the fig with the machete.",
            [{'type': 'meter_below', 'meter': 'water', 'threshold': 7}, NF('water_solved')], nudge=DRINK_NUDGE)
H_EAT = H("I should eat: figs under the big fig, bananas at the creek, fallen fruit nearly anywhere. Food I can name.",
          [{'type': 'meter_below', 'meter': 'energy', 'threshold': 2}], nudge=EAT_NUDGE)
GLOBAL_HINTS = [H_MACHETE]
hints = {
    'crash': [
        H("Water, fire, get found. The creek is to my left, the fig to my right, the trail uphill.",
          nudge="Pruitt's rules: water, fire, get found."),
        H("I need tinder in the fire ring, termite-nest crumbs from the fig, then the lighter.", [HAS('machete'), pit_bare],
          nudge="The fire ring is dry. Everything else is wet."),
        H("I should put the tinder in the fire ring.", [HAS('tinder'), pit_bare], nudge="I have tinder."),
        H("I should spark the lighter over the tinder in the ring.", [pit_laid], nudge="It's laid. Now a spark."),
        H("I should stand the creek water in the fire to boil it.", [pit_lit, HAS('tube_creek')], nudge="I have water to boil."),
        H("I should hold the ocote in the fire to make a torch.", [pit_lit, HAS('ocote')], nudge="Ocote catches from a flame."),
        H_MACHETE, H_DRINK, H_EAT,
    ],
    'creek': [
        H("I can cut a bamboo joint with the machete, fill it here, and boil it at the fire.",
          nudge="The creek's water, the bamboo's a pot."),
        H("I should fill the bamboo at the creek.", [HAS('bamboo_tube')], nudge="An empty pot, and a creek."),
        H("I should cut some bananas with the machete. That monkey will trade for food.", [monkey_has_mirror, NHAS('bananas')],
          nudge="Someone at the fig likes fruit."),
        H_MACHETE, H_DRINK, H_EAT,
    ],
    'falls': [H("No way down here. The river's my goal, and the way to it is over the ridge.",
                nudge="The water goes down the quick way. I need the slow one.")],
    'fig': [
        H("I can cut the termite nest for tinder and the lianas for rope, both with the machete.",
          nudge="This tree has tinder and rope on it."),
        H("I should give the capuchin bananas from the creek.", [monkey_has_mirror],
          nudge="Capuchins trade for food."),
        H("I should pick my mirror up out of the leaves.", [SHOWN('mirror_ground')], nudge="He dropped it."),
        H_MACHETE, H_DRINK, H_EAT,
    ],
    'canopy': [H("The creek goes into the hill under the burnt ridge, and the river is beyond it. Smoke uphill "
                 "means somebody's camp.", nudge="From up here I can see the way.")],
    'trail': [
        H("I should talk to the old man. He knows this valley.", nudge="Somebody lives here."),
        H("I should tie a liana round the ceiba for a hand line.", [NF('line_tied')],
          nudge="The gully needs a line, tied to something rooted."),
        H("I need a liana: I can cut one at the fig with the machete.", [NF('line_tied'), NHAS('liana')],
          nudge="Rope grows on the fig."),
        H("I can use the hand line to cross to the ridge.", [F('line_tied')], nudge="My line's tied."),
        H("The ocote wants a flame: back down to my fire at the crash, then I'll have a torch for the cave.",
          [F('line_tied'), HAS('ocote')], nudge="Fatwood, and no fire up here."),
        H_DRINK, H_EAT,
    ],
    'ridge': [
        H("I should split ocote from the stump with the machete and light it in my fire for a torch. The cave is "
          "down the far side.", nudge="The burnt stump is fatwood."),
        H("The path down to the cave is at the back left. I'll want a torch and boiled water.",
          [ANY(HAS('ocote'), HAS('torch'))], nudge="Over the ridge and down."),
        H_DRINK, H_EAT,
    ],
    'cave': [
        H("I need a lit torch and boiled water in the bamboo to go in.", nudge="Light and water."),
        H("The torch flame leans into the stream passage. That's my way.", [HAS('torch'), HAS('tube_boiled')],
          nudge="Watch the flame."),
        H_DRINK,
    ],
    'river': [
        H("I should light the driftwood with the torch.", [drift_bare], nudge="A fire on the open bar would be seen."),
        H("The snake first: I'll rap the heap with the machete from the near end, and let it go.", [SNAKE_HERE],
          nudge="Something's sleeping behind that driftwood."),
        H("Green cane leaves on the fire will make white smoke. The machete cuts them.", [drift_lit, NF('smoke')],
          nudge="White smoke: green leaves on a hot fire."),
        H("I should flash the signal mirror at the launch.", [F('launch_here')], nudge="He has to see me, not only the smoke."),
        H("My mirror is with the capuchin at the fig. Bananas from the creek will buy it back.",
          [F('launch_here'), NHAS('mirror')], nudge="I need my signal mirror."),
        H_DRINK, H_EAT,
    ],
    # the five side views (Dec 18 2026)
    'pool': [H("Nothing here I need but the view. The creek's back down the path; my fire's beyond it.",
               nudge="A good place to get my breath back."), H_DRINK, H_EAT],
    'swath': [H("This is the way I came in. The way out is the other way: water, fire, get found.",
                nudge="Where the Cub came down."), H_DRINK, H_EAT],
    'chicle': [H("The fallen fruit here is safe to eat when I'm worn out. Back at the camp, the old man knows the "
                 "valley.", nudge="Fruit I can name."),
               H("Tito's fallen fruit is safe to eat when I'm worn out. Back at his camp, he knows the valley.",
                 [F('met_tito')], nudge="Fruit I can name."), H_DRINK, H_EAT],
    'ruin': [H("That stair is coming apart under its own weight, and there's nothing up there I need.",
               nudge="Not everything old is worth climbing."), H_DRINK, H_EAT],
    'aguada': [H("Something lives in that pond. I'll keep well back from the edge and drink boiled water.",
                 nudge="Still water, and two eyes in it."), H_DRINK, H_EAT],
    'aguada_hill': [H("Nothing to do up here but look. The way back is down the steps and along the wall.",
                      nudge="Look north."), H_DRINK, H_EAT],
}

# ── views ────────────────────────────────────────────────────────────────────────────────────────────────────────
def area(room):
    return floors.walk_area_from_mask(os.path.join(SCN, 'backgrounds', 'floor_masks', f'{room}.png'), inset=(22, 14))


def motes(region, count=8, color=(255, 240, 190), opacity=0.35, **kw):
    return {'kind': 'drift', 'region': region, 'count': count, 'angle': 80, 'spread': 30, 'speed': 6, 'sway': 4,
            'period': [6, 11], 'size': [1, 2], 'opacity': opacity, 'color': list(color), **kw}


def view(id, name, objs, char_at, particles=(), extra=None, walking=True):
    v = {'id': id, 'name': name, 'background_key': id, 'background_file': f'backgrounds/{id}.webp',
         'objects': [o['id'] for o in objs] + (['nell'] if walking else [])}
    if walking:
        v['character'] = {'x': char_at[0], 'y': char_at[1], 'facing': char_at[2],
                          'sprite_set': char_at[3] if len(char_at) > 3 else 'idle', 'object_id': 'nell'}
        v['walk_area'] = area(id)
        if id in FLOOR_STEPS and floor_steps(FLOOR_STEPS[id]):
            v['walk_area']['footsteps'] = floor_steps(FLOOR_STEPS[id])
    if particles:
        v['particles'] = list(particles)
    hs = [h for h in hints.get(id, []) if h is not H_MACHETE]
    v['hints'] = hs[:1] + [H_MACHETE] + hs[1:]
    if extra:
        v.update(extra)
    if ON_ENTER.get(id):                                  # the creatures back where they were
        v['on_enter'] = v.get('on_enter', []) + ON_ENTER[id]
    return v


SHAFT = [[330, 0], [560, 0], [520, 400], [400, 400]]
# the trail: the far bank's ferns stand in front of her as she goes up the steps, and the stream's water over her
# boots as she wades it (view.foreground cuts them from the painting itself)
TRAIL_FRONT = [{'polygon': [[700, 402], [700, 300], [745, 286], [792, 290], [822, 302], [836, 332], [838, 402]],
                'baseline': 402},
               {'polygon': [[866, 402], [862, 334], [884, 302], [925, 290], [960, 278], [960, 402]], 'baseline': 402},
               {'polygon': [[594, 540], [632, 540], [636, 553], [592, 553]], 'baseline': 553}]
# polish round 9: the fern hanging off the falls' lip and the two clumps of red flowers on the ledge face, drawn in front
# of her (view.foreground, no baseline): she never stands there (the floor's left tip is above them), and the falls
# death drops her behind them into the white water instead of over them
# Dec 27 2026 (the owner): not while she goes over the lip (`falls_going_over`): drawn in front of her there they cut
# her in two on the tumble's last frames; she fades into the spray in front of them instead
FALLS_FRONT = [{**m, 'when': [NF('falls_going_over')]} for m in (
               {'polygon': [[340, 470], [352, 452], [372, 448], [392, 452], [402, 462], [402, 500], [398, 540], [388, 562],
                            [366, 566], [346, 552]]},
               {'polygon': [[402, 496], [420, 490], [452, 494], [456, 512], [440, 522], [404, 520]]},
               {'polygon': [[486, 512], [500, 507], [520, 511], [524, 540], [512, 562], [488, 556]]})]
views = [
    view('crash', 'The Crash', crash_objs, (*SIT_AT, 'right', 'sit'), [motes(SHAFT, 10, opacity=0.4), CRASH_SMOKE],
         {'ambient_lighting': CRASH_LIGHT,
          # round 17 (the panel): the band at the foot hid the survival tin each time she spoke: lines sit at the top here
          'subtitle_position': 'top',
          'lighting_variants': [{'when': [pit_lit], 'lighting': {'flicker': True, 'lights': [
              light(0.42, 0.25, 0.25, [255, 230, 160], 0.2, 0.1, 0.12),
              light(0.675, 0.65, 0.12, [255, 150, 60], 1.2, 0.25, 0.22)]}}],
          # the lane is fallen tops until she cuts it: the floor stops at the foot of the clearing (build_floors.py)
          'walk_area_variants': [{'when': [NF('lane_cut')], 'walk_area': area('crash_uncut')}]}),
    view('creek', 'The Creek', creek_objs, (650, 566, 'left'),
         [motes([[300, 0], [640, 0], [600, 380], [340, 380]], 8),
          {'kind': 'twinkle', 'region': {'x': 250, 'y': 400, 'width': 520, 'height': 120}, 'anchor': 'bright',
           'threshold': 150, 'count': 8, 'color': [230, 250, 255], 'opacity': 0.7}],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.5, 0.2, 0.22, [255, 236, 170], 0.18, 0.12, 0.12)]}}),
    view('falls', 'The Falls', falls_objs, (735, 525, 'left'),
         [{'kind': 'drift', 'region': {'x': 320, 'y': 420, 'width': 120, 'height': 300}, 'count': 14, 'angle': -80,
           'spread': 30, 'speed': 18, 'sway': 6, 'period': [2, 4], 'size': [1, 2], 'opacity': 0.5,
           'color': [235, 245, 250]}],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.36, 0.12, 0.3, [255, 240, 180], 0.16, 0.12, 0.12)]},
          'foreground': FALLS_FRONT}),
    view('fig', 'The Strangler Fig', fig_objs, (286, 562, 'right'), [motes([[330, 0], [470, 0], [420, 330], [300, 330]], 8)],
         {'sprite_filter': 'brightness(0.8)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.42, 0.15, 0.22, [255, 236, 170], 0.2, 0.12, 0.12)]}}),
    view('canopy', 'Top of the Fig', canopy_objs, None, [motes({'x': 0, 'y': 0, 'width': 960, 'height': 300}, 5,
                                                              color=(255, 255, 255), opacity=0.25)],
         # round 18 (the owner): no breathing zoom; the whole picture still, zoomed out
         {'back_label': 'Climb down'},
         walking=False),
    view('trail', 'Rough Camp', trail_objs, (416, 506, 'left'),
         [{'kind': 'drift', 'region': {'x': 310, 'y': 300, 'width': 70, 'height': 180}, 'count': 10, 'angle': -90,
           'spread': 10, 'speed': 10, 'sway': 5, 'period': [5, 8], 'size': [2, 4], 'opacity': 0.35,
           'color': [200, 210, 220]}],
         {'sprite_filter': 'brightness(0.85)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.7, 0.12, 0.25, [255, 236, 170], 0.17, 0.12, 0.12),
                                                             light(0.36, 0.68, 0.08, [255, 150, 70], 0.9, 0.25, 0.12),
                                                             # the fire's glow on the old man under the shelter
                                                             light(0.23, 0.6, 0.09, [255, 170, 90], 0.45, 0.2, 0.12)]},
          'foreground': TRAIL_FRONT}),
    view('ridge', 'The Burnt Ridge', ridge_objs, (640, 660, 'left'),
         [motes({'x': 200, 'y': 250, 'width': 600, 'height': 300}, 6, color=(255, 250, 220), opacity=0.3)],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.6, 0.15, 0.35, [255, 245, 200], 0.15, 0.1, 0.1)]}}),
    view('cave', 'The Cave Mouth', cave_objs, (290, 570, 'right'),
         [{'kind': 'drift', 'region': {'x': 330, 'y': 170, 'width': 310, 'height': 330}, 'count': 5, 'angle': 90,
           'spread': 2, 'speed': 90, 'sway': 0, 'period': [1.5, 3], 'size': 1, 'opacity': 0.5,
           'color': [200, 220, 240]},
          # round 18 (the panel: the painted stream widens toward the frame's corner and reads as flowing OUT, while
          # every line says it runs into the hill): flecks of foam riding the water up into the passage, one emitter
          # a stretch of the stream, each along its own bend
          *[{'kind': 'drift', 'region': band, 'count': n, 'angle': ang, 'spread': 4, 'speed': 22, 'sway': 0,
             'period': [1.4, 2.2], 'size': 1, 'opacity': 0.65, 'color': [214, 228, 240]}
            for band, n, ang in (([[432, 462], [600, 519], [600, 535], [432, 476]], 4, -161),
                                 ([[600, 517], [760, 592], [760, 614], [600, 537]], 5, -155),
                                 ([[760, 590], [900, 678], [900, 706], [760, 616]], 5, -147))]],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.5, 0.75, 0.3, [200, 230, 180], 0.2, 0.05, 0.1)]},
          'lighting_variants': [{'when': [HAS('torch')], 'lighting': {'flicker': True, 'lights': [
              light(0.5, 0.75, 0.3, [200, 230, 180], 0.2, 0.05, 0.1),
              light(0.49, 0.55, 0.2, [255, 160, 70], 1.4, 0.25, 0.18)]}}]}),
    view('river', 'The River', river_objs, (220, 540, 'right'),
         [{'kind': 'twinkle', 'region': {'x': 170, 'y': 300, 'width': 600, 'height': 150}, 'anchor': 'bright',
           'threshold': 160, 'count': 14, 'color': [255, 250, 220], 'opacity': 0.8},
          # the white smoke: a dense column of overlapping puffs, narrow at the fire and widening as it climbs (round
          # 10: 260 small puffs over a wide region read as a scatter of grey squares, not a signal). Round 11: round
          # pixel puffs, and two emitters (the engine draws at most 200 each): the foot, from the fire up past the
          # treeline, on the front layer so it rises in front of the launch as she runs in, and the plume behind
          # everything; the two overlap 60 units so the column has no seam
          {'kind': 'drift', 'region': [[506, 300], [566, 300], [552, 505], [518, 505]], 'count': 120, 'angle': -88,
           'spread': 4, 'speed': 30, 'sway': 8, 'period': [6, 10], 'size': [7, 10], 'grow': 2.0, 'opacity': 0.6, 'shape': 'puff',
           'layer': 'front', 'color': [238, 238, 234], 'when': [F('smoke')], 'first': 0},
          {'kind': 'drift', 'region': [[492, 40], [584, 40], [562, 360], [510, 360]], 'count': 160, 'angle': -88,
           'spread': 4, 'speed': 30, 'sway': 10, 'period': [6, 10], 'size': [13, 17], 'grow': 1.6, 'opacity': 0.55, 'shape': 'puff',
           'color': [238, 238, 234], 'when': [F('smoke')], 'first': 0},
          {'kind': 'drift', 'region': {'x': 495, 'y': 330, 'width': 80, 'height': 190}, 'count': 8, 'angle': -90,
           'spread': 10, 'speed': 16, 'sway': 4, 'period': [3, 5], 'size': [2, 4], 'opacity': 0.35,
           'color': [190, 190, 190], 'when': [drift_lit, NF('smoke')]}],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.55, 0.35, 0.2, [255, 236, 170], 0.18, 0.12, 0.12)]},
          'lighting_variants': [{'when': [drift_lit], 'lighting': {'flicker': True, 'lights': [
              light(0.55, 0.35, 0.2, [255, 236, 170], 0.18, 0.12, 0.12),
              light(0.55, 0.7, 0.14, [255, 150, 60], 1.2, 0.25, 0.2)]}}],
          # owner, Dec 27 2026 ("shouldnt be able to walk so close to the snake"): while the fer-de-lance lies by the
          # heap the floor stops short of it (no gravel right of the heap's tips: build_floors.py river_snake), so a
          # click by the coil walks her only to the edge; once it is rapped off the bar the whole floor comes back
          'walk_area_variants': [{'when': [SNAKE_HERE], 'walk_area': area('river_snake')}]}),
    # the five side views (Dec 18 2026): sun on the water, motes in the shafts, the cauldron's steam, mist on the pond
    view('pool', 'The Spring Pool', pool_objs, (380, 640, 'up'),
         [motes([[380, 0], [560, 0], [560, 300], [400, 300]], 10, opacity=0.4),
          {'kind': 'twinkle', 'region': {'x': 160, 'y': 310, 'width': 560, 'height': 210}, 'anchor': 'bright',
           'threshold': 150, 'count': 12, 'color': [230, 255, 250], 'opacity': 0.75},
          {'kind': 'drift', 'region': {'x': 300, 'y': 170, 'width': 30, 'height': 160}, 'count': 6, 'angle': 90,
           'spread': 4, 'speed': 40, 'sway': 0, 'period': [1.5, 3], 'size': 1, 'opacity': 0.5, 'color': [225, 240, 250]}],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.48, 0.3, 0.3, [255, 240, 180], 0.2, 0.12, 0.12)]}}),
    view('swath', 'The Swath', swath_objs, (480, 640, 'up'),
         [motes({'x': 250, 'y': 150, 'width': 460, 'height': 330}, 8, color=(255, 250, 220), opacity=0.3)],
         {'ambient_lighting': {'flicker': False, 'lights': [light(0.5, 0.35, 0.35, [255, 240, 190], 0.18, 0.1, 0.1)]}}),
    view('chicle', 'The Chicle Grove', chicle_objs, (470, 598, 'left'),
         [{'kind': 'drift', 'region': {'x': 650, 'y': 280, 'width': 60, 'height': 160}, 'count': 10, 'angle': -90,
           'spread': 10, 'speed': 10, 'sway': 5, 'period': [5, 8], 'size': [2, 4], 'opacity': 0.35,
           'color': [210, 214, 220]},
          motes([[400, 0], [520, 0], [500, 300], [420, 300]], 6)],
         {'sprite_filter': 'brightness(0.85)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.47, 0.15, 0.22, [255, 236, 170], 0.17, 0.12, 0.12),
                                                             light(0.69, 0.74, 0.08, [255, 150, 70], 0.9, 0.25, 0.12)]}}),
    view('ruin', 'The Ruin', ruin_objs, (300, 600, 'right'),
         [motes([[420, 0], [580, 0], [560, 260], [440, 260]], 10, opacity=0.4)],
         {'sprite_filter': 'brightness(0.85)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.52, 0.28, 0.22, [255, 236, 170], 0.2, 0.12, 0.12)]}}),
    view('aguada', 'The Old Reservoir', aguada_objs, (300, 598, 'right'),
         [{'kind': 'twinkle', 'region': {'x': 220, 'y': 350, 'width': 620, 'height': 170}, 'anchor': 'bright',
           'threshold': 120, 'count': 8, 'color': [230, 250, 255], 'opacity': 0.6},
          {'kind': 'drift', 'region': {'x': 200, 'y': 260, 'width': 600, 'height': 90}, 'count': 10, 'angle': 0,
           'spread': 10, 'speed': 4, 'sway': 3, 'period': [8, 14], 'size': [3, 6], 'opacity': 0.18,
           'color': [235, 235, 210]}],
         {'sprite_filter': 'brightness(0.85)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.48, 0.15, 0.25, [255, 245, 210], 0.18, 0.12, 0.12)]}}),
    view('aguada_hill', 'The Old Steps', hill_objs, (320, 600, 'right'),
         [motes([[300, 60], [760, 60], [740, 320], [320, 320]], 8, color=(255, 250, 225), opacity=0.3)],
         {'sprite_filter': 'brightness(0.9)',
          'ambient_lighting': {'flicker': False, 'lights': [light(0.55, 0.2, 0.3, [255, 245, 210], 0.18, 0.1, 0.1)]}}),
]
# the hand line runs from the ceiba's knot to her fists while she is on it (the descend and climb_line sets give `hands`)
next(v for v in views if v["id"] == "trail")["character"]["tether"] = GULLY_TETHER

for v in views:
    if v['id'] == 'aguada':
        v['walk_area']['zones'] = CROC_ZONES             # the grass bank at the water's edge: the croc's (above)

# every food she can eat, by the interaction that eats it (food_flags() sets ate_<food> on it)
FOODS = {'bananas': ('nell', 'use_item', 'bananas'), 'nance': ('nance', 'hand', None),
         'figs': ('fallen_figs', 'hand', None), 'canopy_figs': ('canopy_figs', 'hand', None),
         'anona': ('anona', 'hand', None), 'jobos': ('jobos', 'hand', None),
         'palmito': ('snapped_trees', 'use_item', 'machete'), 'zapote': ('zapote', 'hand', None),
         'ramon': ('ramon', 'hand', None), 'cacao': ('cacao', 'hand', None),
         'tortillas': ('tortillas', 'hand', None), 'ridge_nance': ('ridge_nance', 'hand', None)}
# round 17 (the owner's rule, Dec 21 2026: every showcase has 3-5): titles name the deed, never the recipe
SECRETS = [
    {'id': 'ate_everything', 'title': 'Ate her way down the valley', 'when': [F(f'ate_{f}') for f in FOODS]},
    {'id': 'heard_tito_out', 'title': 'Heard Don Tito out',
     'when': [F(f'asked_{q}') for q in ('river', 'fire', 'water', 'gully', 'rescue', 'monkey', 'danger')]},
    {'id': 'three_not_eaten', 'title': "Three things she didn't eat",
     'when': [F('berries_warned'), F('jumbie_warned'), F('mushroom_warned')]},
    {'id': 'behind_the_croc', 'title': "Went where the crocodile wasn't looking", 'when': [INV('aguada_hill')]},
]

adventure = {
    'schema_version': '1.0',
    # the crossing's flags start as they end (the floor sets croc_edge, the ruin resets both): one state, not two
    'flags': {'croc_edge': 'false', 'croc_lured': 'false', 'up_fig': 'false'},
    'metadata': {
        'id': 'follow-the-water',
        'title': 'Follow the Water',
        'description': ("March 1953. Mail pilot Nell Ferris puts her Piper Cub into the canopy of a nameless valley "
                        "in the Maya Mountains. Nobody knows where she came down. She has a machete, an empty "
                        "lighter, and an Air Force survival course in her head: water, fire, get found. Fifteen screens "
                        "of jungle, a chicle tapper, a thieving capuchin, a river somewhere downhill, and plenty "
                        "of ways to die on the way to it."),
        'tagline': "Water, fire, get found: a crash in the jungle, solved the way survival schools teach it.",
        'difficulty': 'medium',
        'estimated_minutes': 50,
        'difficulty_rating': 5,
        'play_time': '40-60 min',
        'tags': ['theme: jungle survival', 'theme: 1950s aviation', 'style: pixel art', 'feature: survival meters',
                 'feature: open world', 'feature: rope crossing', 'feature: dialogue', 'feature: particles',
                 'feature: camera drift', 'feature: fair deaths'],
        'version': '1.0',
        'lint': {'hud_words': True, 'accept': {'unused-files': {'count': 7, 'why': (
                     "polish round 9: the plain kneel sheets (nell_kneel_r and the four built on it; since polish "
                     "round 10 also the two lighter kneels) are the sources build_reactions.py and build_machete.py "
                     "draw from; the game plays their _worn copies, the scabbard baked in, and the pack leaves the "
                     "plain ones out")}},
                 'locale': 'en-US', 'told_deed': True, 'pickups': True, 'reactions_strict': True, 'no_portrait': ['boatman'], 'reveals': {'Tito': 'met_tito'},
                 # what the side views' Looks say each painting shows, cropped beside the words by --showcase for the
                 # by-eye pass (round 7: the pole ladder was called a notched pole, the bank had slide marks it lacks)
                 'picture_facts': {
                     'pole_ladder': ['a ladder of poles lashed with vine, leaning on the first tree'],
                     'sap_bags': ['canvas bags tied at the foot of each tree'],
                     'cauldron': ['a black iron pot on three stones over a fire'],
                     'wing_fabric': ['a strip of yellow fabric streaming from a broken tree'],
                     'stela': ['a carved stone taller than she is', 'a man in a feathered headdress'],
                     'stair': ['a stair straight up the mound', 'blocks tilted, some fallen at the bottom'],
                     'bank': ['a rim of bare clay where the water meets the grass'],
                     'sky_gap': ['a round of blue sky framed in leaves'],
                     'hill_steps': ['old steps climbing away from the water'],
                     'orchids': ['pink and white orchids on the bark'],
                     'maya_wall': ['square stone blocks on the far bank']},
                 'pose_fit': {**{k: 'she kneels: the frame is cropped to the kneeling figure' for k in ('fire_pit_kneel', 'creek_water_kneel', 'driftwood_kneel',
                                                                                                      'driftwood_kneel_torch', 'driftwood_kneel_leaves',
                                                                                                      'fire_pit_kneel_ocote', 'fire_pit_kneel_ocote_lit',
                                                                                                      'fire_pit_kneel_lighter', 'fire_pit_kneel_lighter_spark')},
                              # polish round 4: struck from the far bank's ledge, out over the stones (STRIKE_FROM)
                              'bamboo_chop_up': 'struck from the far bank at the clump\'s foot: a ford walk takes her there from bamboo\'s walk_to first (STRIKE_FROM)',
                              # round 19: her reach-high figure at her own size, the blade raised 18 rows over her head
                              'bananas_plant_chop_high': 'the machete raised over her head: her own size, the blade above it',
                              'lianas_chop_high': 'the machete raised over her head: her own size, the blade above it',
                              # round 23: the nest's high stroke and the two kneels she gathers on
                              'termite_nest_chop_high': 'the machete raised over her head: her own size, the blade above it',
                              'termite_nest_kneel': 'she kneels: the frame is cropped to the kneeling figure',
                              'lianas_kneel': 'she kneels: the frame is cropped to the kneeling figure',
                              # Dec 24 2026: the half crouch on her way down to each kneel and back up (ease_poses)
                              **{f'{k}_crouch': 'her half crouch into and out of the kneel: the frame is cropped to the crouching figure'
                                 for k in ('fire_pit_kneel', 'creek_water_kneel', 'driftwood_kneel', 'driftwood_kneel_torch',
                                           'driftwood_kneel_leaves', 'termite_nest_kneel', 'lianas_kneel',
                                           'fire_pit_kneel_ocote', 'fire_pit_kneel_lighter')}},
                 # round 18: he is swapped in from the tail-swing sheet, whose top is his seat (the sheet's foot
                 # is his lowest reach, so the two positions are 82 units apart though he never jumps)
                 'pop_in': {'croc': 'swapped back in for croc_glide as the swim back ends on its own spot (round 25)',
                            'snake': 'swapped back in for snake_slide as the slide home ends on its own spot (round 26)',
                            'capuchin_eat': 'swapped in from capuchin_hang at the top of its swing, on his seat',
                            # round 24: it glints now and then, so it counts as animated
                            'mirror_ground': 'where mirror_drop lands'},
                 'stand_spot': {'launch_look': 'she signals the launch out on the river from her mark on the bar (the mirror, a wave, a shout): across water, never a reach',
                                'far_river': 'a view across the valley from the lip of the plateau: she looks, she does not reach',
                                'orchids': 'high on the tree past the boulder: her Hand declines to pick them, from the path',
                                'snake': 'she keeps the whole heap between her and the snake: the rap comes from the near end',
                                'arrive:fig:286,562': 'the floor\'s far-left tip, on bare dirt: the ferns above her are behind her, at the back of the path',
                                'arrive:falls:756,518': 'the back of the rock shelf, by the tree roots: the notch above her is the roots behind her, nothing at her boots',
                                'arrive:pool:380,640': 'the foot of the path in, on bare sand: the floor narrows to the path there, nothing at her boots',
                                # round 18: the fallen tops sprite (Gemini) sits a little up the lane so the chop lands in it
                                'lane_brush': 'she stands at the tops\' back-left edge with their leaves drawn in front of her shins, so the low stroke lands in them',
                                'arrive:crash:600,676': 'the way up from the swath: only open once the tops are cut, so they are gone (lane_cut)'},
                 # round 11: an arrival at the foot of something cut from the floor (Don Tito's fire stones) warns
                 'stand_spot_cut': True,
                 # the owner asked for Pruitt's rule said in the opening, over the 20-30 s bar (Dec 20 2026)
                 'opening': {'reason': "the owner's ask: Pruitt's rule said in David's voice over the mountains (Dec 20 2026)",
                             'max_seconds': 42, 'max_lines': 6},
                 # round 13: design.md's opening section is checked against setting.intro_scenes (tools/lint/design-opening.mjs)
                 'design_opening': True,
                 # round 19: a run that ends on her, or a pose turned from what she acts on (the launch at the fire)
                 # round 24: at the finale she walks up to the beached launch on the bar, in front of its stern
                 'move_near': {'accept': {'launch_look use_item mirror': 'she meets the beached launch',
                                          # round 25: the first reach is made at the heap's right-hand end, kneeling
                                          # in front of it facing right, the snake behind it (the box's middle is left)
                                          **{f'driftwood {v}': "she reaches for the heap's right-hand end, the snake behind it"
                                             for v in ('hand', 'use_item torch', 'use_item tinder', 'use_item lighter',
                                                       'use_item green_leaves')},
                                          # polish round 6: the creek runs the room's width; she kneels at the white
                                          # water by the big stone, which is on her right, not at the box's middle
                                          'creek_water': 'she faces the white water by the big stone, right of her'}},
                 # round 24: at the heap she kneels at the snake's end, facing the snake, the heap's box behind her
                 'deed_facing': {'driftwood': 'she faces the snake, left of the heap',
                                 'creek_water': 'she fills the tube in the white water by the big stone, right of her'},
                 # round 24: no scripted walk through or onto a sprite (the snake's second try did both); the walk
                 # out down the lane goes only once it is cut, when the fallen tops are hidden
                 # polish round 1: the fatal second look over the falls edges her out onto the wet moss of the lip, off
                 # the floor on purpose, before she slips
                 # polish round 6: both stair tries climb the painted treads, off the floor on purpose (the stair)
                 'traverse_floor': ['waterfall', 'stair'],
                 # polish round 1: every pose she speaks from has a mouth drawn by code (build_pose_talk.py) but two
                 # whose face is hidden: the drink at the water vine (her mouth on it) and the haul up the gully's
                 # line (face down into the bank)
                 'pose_mouth': {'allow': ['water_vine_drink', 'haul']},
                 'walk_through': {'accept': {'crash_to_swath': 'shown only once the tops are cut (visible_when lane_cut), when lane_brush is gone',
                                             'crash_lane_tops': 'its walk runs only once the tops are cut, and by then it is hidden (crash_to_swath takes its place)',
                                             # round 26: the anona lies left of the river's way in now; the flash
                                             # hides it (FLASH) beats before she walks out to meet the launch
                                             'launch_look use_item': 'the anona is hidden by the flash first'}},
                 # fully voiced since Dec 20 2026 (809 of 809 lines; only the four {item}/{object} catch-alls are
                 # captions, by design); the narrator reads nothing else
                 'voice_pending': {'narrator': "David reads the opening, every death card and the win card's close; nothing else is his"}},
        'generated_by': 'scripts/build_adventure.py',
        'audience': 'all',
        'made_note': ("An AI agent laid the foundation: the story, the puzzles, the code, the prompts for every "
                      "picture (made through the Gemini API), and the sounds in code. Then a person played "
                      "it again and again and steered it: Nell waking under the wing of her plane, real danger for "
                      "grown-up players, five more places to explore off the trail, and an opening told like a film. "
                      "The agent built each change; the taste was the person's, the area themes' musical direction "
                      "too (recorded with ElevenLabs Music)."),
        'made_prompt': ("You start in one area and can go left, right or up; open-world travel like the desert in a "
                        "classic 1990 adventure, but lively, in a jungle. Survival-based, with real survival methods."),
        'rooms': 15,
        # first-room panel (Dec 27 2026: About opened on the maker line and closed on 150 words naming the AI tools
        # five times): no made_by (the Build page carries the disclosure, CLAUDE.md User Preferences, Dec 20 2026),
        # and short credits in the Marguerite's and Blackmarsh's shape: who did what, the agent's foundation once;
        # the full list of recordings stays in audio/CREDITS.md
        'credits': ("Voices cast by a person in ElevenLabs: Jessica Anne Bogart (Nell), Paul Urbina (Don Tito), Pedro "
                    "(the boatman) and David (narrator). Music and sound made for this game with ElevenLabs, from "
                    "directions a person chose; the footsteps on gravel and sand are made in code. Pictures drawn "
                    "with Google Gemini. An AI agent laid the foundation: "
                    "the story, the puzzles, the code and the picture prompts. People then spent many rounds playing "
                    "it, judging the art and the staging, sending back what felt off, and choosing the voices and the "
                    "music."),
        **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {}),
        **({'cover_video': ['covers/cover_live.webm', 'covers/cover_live.mp4']} if have('covers/cover_live.webm') else {}),
    },
    'setting': {
        'initial_view': 'crash',
        'ambient_text': 'A clearing torn in the rainforest canopy by a crashed plane, on a steamy morning.',
        'pixel_art': {'width': 480, 'height': 270},
        'subtitle_style': 'box',
        # the talk box moves to the top while her boots would be under it (round 14, the Polish Lead: the Old Steps'
        # four-line Look covered her shins on the game's best vista; its floor starts where a long box's top edge is,
        # so no arrival spot clears it): Halfmoon's fix, the box's height counting the lines a long line wraps to
        'subtitle_avoid': True,
        'exit_hints': True,
        # he is the old man until he says his name (owner, Dec 19 2026: how would she know it?)
        'speakers': {'tito': {'name': 'The old man', 'portrait': {'image': 'portraits/tito.png', 'name': 'The old man'},
                              'variants': [{'when': [F('met_tito')],
                                            'portrait': {'image': 'portraits/tito.png', 'name': 'Don Tito'}}]},
                     'boatman': {'name': 'The boatman'}},
        'fallbacks': {
            'look': ["Green, and more green, and something calling in it.", "Leaves. A whole world of leaves."],
            'hand': ["I'll leave that be. In the jungle, what you touch touches back.",
                     "Not that. I want my hands for the things that matter."],
            # first-room panel round 2 (one line said on five things in the first room): a pool of four
            'talk': ["The jungle doesn't answer. Something in it might.", "I'm not that lost yet.",
                     "Pruitt said talk to yourself out here. Not to the scenery.", "Hello? No. Nothing."],
            'move': ["That's not going anywhere, and neither am I that way."],
            'use_item': ["The {item} won't help there.", "That's no use for the {item}."],
            'combine': ["Those two don't go together."],
            # the first-room panel's confirm round: Talk off the floor (the canopy, the sky) gave the engine's stock
            # second-person line; two of the Talk pool's own takes answer there. An item on empty ground answers with
            # the item's own `fallback` (the engine reads it after the empty pools), so `empty` has no use_item pool.
            'empty': {'look': ["Ferns, leaf litter, a beetle the size of my thumb."],
                      'hand': ["Leaf litter, wet through."],
                      'talk': ["The jungle doesn't answer. Something in it might.", "Hello? No. Nothing."]},
            'self': {'look': ["Nell Ferris, thirty-four, mail pilot. Scraped, sunburned, alive."]},
        },
        'max_score': 22,
        'max_bonus': 12,
        'bonus_format': "Pruitt's lessons remembered: {bonus} of {max_bonus}",
        'bonus_none': "Sergeant Pruitt had {max_bonus} more lessons for this valley, if you'd looked.",
        'verb_nudge': True,
        'item_tab_pulse': True,
        'wake': {'hold_seconds': 0.6, 'fade_seconds': 2.2},
        'intro_title': False,                    # the card already named the game: the intro opens on the valley
        'intro_scenes': INTRO,
        # one proven milestone (Dec 19 2026): with Water's twenty drops in the state, start-to-win passed 6 M states;
        # once she has boiled her own water the meter stops counting, so the proof runs in two exact segments
        # (make.py prove: --milestones start,0). Its state is softlock-search --emit-skip's for flag:water_solved,
        # plus the machete's flag and the full meter the first boiled drink gives.
        'dev_skip': [{'label': 'Skip: safe water',
                      'effects': [SF('water_solved'), ADD('bamboo_tube'), ADD('machete'), SF('machete_taken'),
                                  {'type': 'set_state', 'object': 'fire_pit', 'state': 'lit'}, FULL('water'),
                                  VIEW('crash', at=CENTRE_AT), {'type': 'set_character', 'sprite_set': 'idle'}]}],
        # secrets for replay (owner, Dec 21 2026: "if you eat all the food you can eat in Follow the Water"): read from
        # flags the game already sets (the foods' ate_* flags are set by food_flags() and read by nothing else), so
        # the soft-lock proof leaves them out; the card counts them and names only the ones found
        'secrets_label': 'Bush lore',
        'secrets': SECRETS,
        'passwords': [{'id': 'water', 'title': "Safe water, boiled in green bamboo", 'code': 'GREEN BAMBOO',
                       'from_dev_skip': 0, 'reveal_when': [F('water_solved')]}],
        # first-room panel (Dec 27 2026): no side named, since the tray sits right of the picture or under it. Round 3
        # (the Player and the Polish Lead: "click" on a phone, two lines over the top of the room): a touch screen
        # gets its own shorter words and take (item_tip.touch_text), one line where it fits
        'item_tip': {'text': ITEM_TIP, **({'voice': VOICES[ITEM_TIP]} if ITEM_TIP in VOICES else {}),
                     'touch_text': ITEM_TIP_TOUCH, **({'touch_voice': VOICES[ITEM_TIP_TOUCH]} if ITEM_TIP_TOUCH in VOICES else {})},
        **({'sounds': SOUNDS} if SOUNDS else {}),
        **({'ambient_audio': 'audio/ambient_jungle.mp3'} if have('audio/ambient_jungle.mp3') else {}),
        **({'music': 'audio/music/area_jungle.mp3', 'music_volume': 0.21} if RECORDED_MUSIC
           else {'music': 'audio/music_jungle.mp3', 'music_volume': 0.21} if have('audio/music_jungle.mp3') else {}),
        'music_variants': [*([{'when': [F('smoke')], 'music': FINALE_MUSIC}] if FINALE_MUSIC else []),
                           *([{'when': [INV('cave')], 'music': CAVE_MUSIC}] if have(CAVE_MUSIC) else []),
                           *([{'when': [{'type': 'any_of', 'conditions': [INV(v) for v in vs]}], 'music': AREA_FILE[a]}
                              for a, vs in AREA_MUSIC.items() if have(AREA_FILE[a])] if RECORDED_MUSIC else [])],
    },
    'views': views,
    'items': items,
    'combinations': COMBOS,
    'objects': objects,
    'character': character,
    'meters': meters,
    # an event's trigger is ONE condition (all_of for several): an unknown type is true at once
    'events': [FIG_DOWN,
               {'id': 'through_the_cave', 'trigger': {'type': 'view_is', 'view': 'river'},
                'one_shot': True, 'effects': [SCORE('cave', 2)]},
               # Tito sees her pass with the torch: he hasn't left the story after the gully (round 2, Critic and Game
               # Designer), and he sets up the cave's test (the flame shows where the air goes)
               {'id': 'tito_sees_torch', 'one_shot': True,
                'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'trail'}, HAS('torch')]},
                'effects': [TITO("¡Ocote! Now you smell like a pine stump, señora. In the cave, watch the flame. Where "
                                 "it leans, the air goes, and the air knows the way out.")]},
               *CROC_EVENTS,
               # round 18 (the panel: Energy at 1 of 5 on the route with nothing said): the first time it gets that
               # low she says so, in her recorded hint nudge, after whatever she is saying; once a game
               {'id': 'energy_low', 'one_shot': True,
                'trigger': {'type': 'meter_below', 'meter': 'energy', 'threshold': 2},
                'effects': [SAY(EAT_NUDGE)]},
               # round 22 (the panel: on the main route Energy ran out between the ridge and the second crossing): the
               # first time she comes through Don Tito's camp worn down (two squares or fewer), he offers her a
               # tortilla himself (his recorded line, the one his tortillas' Hand plays), before the second crossing
               {'id': 'tito_feeds_her', 'one_shot': True,
                'trigger': {'type': 'all_of', 'conditions': [{'type': 'view_is', 'view': 'trail'},
                                                             {'type': 'meter_below', 'meter': 'energy', 'threshold': 3}]},
                # round 23: she finishes walking in, steps over to him, and he hands it across (TORTILLA_HANDED)
                'effects': [{'type': 'delay_then', 'seconds': 1.6, 'effects': [
                                TRAVERSE([TAKE_SPOT[:2]], 1.0, 'walk', from_here=True, facing='left',
                                         then=[*TORTILLA_HANDED, FULL('energy'), TITO(TORTILLA_LINE)])]}]}],
    'phases': [{'id': 'start', 'name': 'The crash', 'on_enter': [ADD('lighter'), opening]}],
}

# a view's own bed where it has one (make_audio.py): the creek and falls run water, the cave drips, the river flows,
# the swath has wind, the grove Tito's pot fire, the reservoir frogs and the ruin a hush (round 7)
BED_OF = {'pool': 'creek', 'aguada_hill': 'swath'}   # the spring pool runs water like the creek, the hill has the swath's wind
for v in views:
    bed = f'audio/ambient_{BED_OF.get(v["id"], v["id"])}.mp3'
    if have(bed):
        v['ambient_audio'] = bed


# ── stand spots on the floor: every walk_to, arrival and start spot is moved onto its room's traced floor (the floor
# is traced from the painting's mask, so a spot picked by eye can sit a few units off it); moves over 40 units print
def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _snap(poly, x, y, margin=10):
    """The nearest spot to (x, y) with the floor all round it (margin units each way)."""
    ok = lambda qx, qy: all(_inside(poly, qx + ax, qy + ay)
                            for ax, ay in ((0, 0), (margin, 0), (-margin, 0), (0, margin), (0, -margin)))
    if _inside(poly, x, y):
        return x, y
    best = None
    for dx in range(-240, 241, 4):
        for dy in range(-240, 241, 4):
            d = dx * dx + dy * dy
            if (best is None or d < best[0]) and ok(x + dx, y + dy):
                best = (d, x + dx, y + dy)
    return (best[1], best[2]) if best else (x, y)


# scripted entrances that start off the floor on purpose (a walk_in: false set_view with a walk in after it): up the
# Old Steps' stair (polish round 1)
OFF_FLOOR_ARRIVALS = {('aguada_hill', 150, 606)}


def snap_to_floors(adventure):
    floor = {v['id']: v['walk_area']['floor'] for v in adventure['views'] if 'walk_area' in v}
    where = {oid: v['id'] for v in adventure['views'] for oid in v['objects'] if oid != 'nell'}
    moved = []
    def fix(room, d, label):
        if room not in floor:
            return
        x, y = d['x'], d['y']
        nx, ny = _snap(floor[room], x, y)
        if (nx, ny) != (x, y):
            d['x'], d['y'] = nx, ny
            if abs(nx - x) + abs(ny - y) > 40:
                moved.append(f'{label} ({x},{y})->({nx},{ny})')
    for v in adventure['views']:
        if 'character' in v:
            fix(v['id'], v['character'], f'{v["id"]} start')
    for o in adventure['objects']:
        if o.get('walk_to') and o['id'] in where:
            fix(where[o['id']], o['walk_to'], o['id'])
    def walk(n, label):
        if isinstance(n, dict):
            if n.get('type') == 'set_view' and n.get('at') and not (
                    n.get('walk_in') is False and (n['view'], *(n['at'] if isinstance(n['at'], list) else
                                                                (n['at']['x'], n['at']['y']))) in OFF_FLOOR_ARRIVALS):
                d = {'x': n['at'][0], 'y': n['at'][1]} if isinstance(n['at'], list) else n['at']
                fix(n['view'], d, f'{label} -> {n["view"]}')
                n['at'] = [d['x'], d['y']] if isinstance(n['at'], list) else d
            for x in n.values():
                walk(x, label)
        elif isinstance(n, list):
            for x in n:
                walk(x, label)
    for o in adventure['objects']:
        walk(o.get('interactions'), o['id'])
    walk(adventure['meters'], 'meters')
    # round 17 (the panel): a spot the snap moves far is a spot nobody chose (Don Tito's talk spot landed on him), so a
    # far move fails the build: give the spot by hand, on the floor
    assert not moved, 'stand spots the floor snap moved far (give each by hand, on its floor): ' + '; '.join(moved)


# ── poses: the deed on her own body (a kneel at a fire, two strokes of the machete, the mirror held up). The deed's
# state changes ride the pose's last step (they land as the blade comes down); the words are said beside it.
POSED = {
    'fire_pit': ('kneel', (575, 495, 'right')),
    # round 24 (the panel: she knelt in the water): her knees on the bank's dry edge, her hand at the water
    'creek_water': ('kneel', CREEK_KNEEL),
    'bamboo': ('chop', (390, 550, 'right')),
    'bananas_plant': ('chop', BANANA_SPOT),
    'lianas': ('chop', (640, 560, 'right')),
    'termite_nest': ('chop', (628, 524, 'left')),
    'water_vine': ('chop', (288, 564, 'left')),
    'stump': ('chop', (640, 525, 'left')),
    'stump_east': ('chop', (768, 616, 'right')),
    'lane_brush': ('chop', LANE_SPOT),
    'driftwood': ('kneel', DRIFT_SPOT),
    'launch_look': ('mirror', LAUNCH_MARK),
    # the torch held out at the cave (round 3: "I hold the torch to it" with nothing shown): every Look or use with the
    # torch plays it, the flame at the crack or the opening (the pose holds it out at arm's length, to her right)
    'crack': ('torch', (528, 522, 'right')),
    # round 17: at the opening the flame leans into the dark, as her lines say (build_reactions.py `torch_lean`)
    'passage': ('torch_lean', (352, 512, 'right')),
}
# a deed at a posed thing that is staged on her own sets instead (NELL_DEEDS): round 17, the rap on the driftwood with
# the flat of the blade was a kneel with a bare hand on the logs
POSED_ON_HER = {('driftwood', 'machete')}
# a thing set in place for a kneeling deed, shown for the pose (round 17: "I stand the green bamboo in the coals" with
# nothing in the fire): the bamboo steaming in the coals while she kneels; it is in her hands again as she stands
WITH_PROP = {}   # polish round 2: the boil is staged in its own interaction (the pot set in, then lifted out)
# a stroke struck up at something overhead instead of down (round 19: the creek's banana bunch hangs above her head;
# build_sprites.py `with_machete`)
CHOP_HIT = {'bananas_plant': 'chop_high', 'lane_brush': 'chop_low', 'lianas': 'chop_high', 'termite_nest': 'chop_high'}
# the wind-up before each stroke, when it isn't the blade over her shoulder (round 20, the panel: "Low strokes, away
# from my legs" over an overhead swing): the lane's blade raised from the waist (build_sprites.py `low_stroke`)
CHOP_UP = {}   # Dec 27 2026: the lane's sheared wind-up (chop_low_up) is gone; its swing starts on chop_up too
# ... the frame between the wind-up and the strike, the blade coming through level with a smear behind it, and the
# frame she ends on, the blade lifted out of the tops level (Dec 27 2026, the lane: the owner found the old two-frame
# flap weird), and what each stroke does where it lands (the last one's deed is still the deed)
CHOP_SMEAR = {'lane_brush': 'chop_low_smear'}
CHOP_RECOVER = {'lane_brush': 'chop_low_recover'}   # Dec 27 2026: her drawn machete lifted out at 24 degrees, not chop_down's painted one (build_sprites.py draw_machete)
HIT_EACH = {'lane_brush': LANE_HIT}
# first-room panel round 3 (the Director and the Critic: "a few strokes" shown as one quick swing while the 9.4 s line
# ran on over her standing still): the lane's strokes timed to her line, three of them: each (seconds the blade rests
# in the tops after its bite, seconds she holds the lifted blade before the next wind-up). The words, measured on the
# take's pauses (low_strokes_away_from.mp3): "Low strokes, away from my legs," 0-2.4 s, "the way Pruitt drilled it."
# 2.7-3.9 s, "The tangle comes apart," 4.2-5.7 s. The bites land at 0.37, 1.82 and 4.52 s, the last one (the tops
# going, the lane coming up) on "comes apart"; she stands with the blade lifted out at 5.2 s
STROKE_PLAN = {'lane_brush': [(0.38, 0.7), (0.38, 1.95), (0.38, 0.32)]}
# after the strokes, the pose that finishes the deed: she drinks from the cut vine (round 3: told, not shown)
THEN_POSE = {'water_vine': 'drink',
             # round 22 (the panel: she swung level at air under "I cut one as high as I can reach and pull ... I
             # coil it over my shoulder"): the high stroke, then she hauls the cut vine down (it falls beside her,
             # LIANA_FALL), then stands with the coil over her shoulder as the item is hers
             # round 23 (the panel: the rope pose's head faced away from the vine, so she popped round; no vine was
             # seen to come down): the vine drops from high up as the blade strikes it (HIT_EFFECTS), and she kneels
             # on her right-facing kneel to gather it where it fell, then stands with the coil
             'lianas': ['kneel', 'coil'],
             # round 23: the crumbs fall at her feet as the corner comes off, and she scoops them up kneeling
             'termite_nest': ['kneel']}
THEN_SECONDS = {'drink': 1.8, 'rope': 1.3, 'coil': 1.8, 'kneel': 1.3}
LIANA_FALL = [SHOW('liana_fall'),
              MOVE_OBJ('liana_fall', [(706, 120), (702, 330), (700, 470), (698, 566)], 1.0, hide_at_end=True,
                       fade_out=0.3)]
# the crumbs off the nest's cut corner, falling to the ground just in front of her (build_sprites.py nest_crumbs).
# Polish round 1 (the panel: her kneeling hands landed on the purple fallen figs, the crumbs gone before she knelt):
# they land where the left-facing kneel's hands come down (the kneel's fingertips, 58 units left of her spot, in
# front of the figs) and stay there under her hands until she stands with them (PICKED_UP)
NEST_CRUMBS = [SHOW('nest_cut'), SHOW('nest_crumbs'),
               MOVE_OBJ('nest_crumbs', [(592, 250), (586, 400), (572, 528)], 0.8)]
PICKED_UP = {'termite_nest': [HIDE('nest_crumbs')]}
THEN_EFFECTS = {}
# what the last stroke does to the world as it lands (round 23): the vine comes down, the nest's corner comes off
HIT_EFFECTS = {'lianas': LIANA_FALL, 'termite_nest': NEST_CRUMBS}
# the thing in her hand as she kneels, before the frame the deed lands on (round 18: the signal fire was full on the
# kneel's first frame): the torch held out at the heap, an armful of green leaves (build_reactions.py `kneel_with`)
IN_HAND = {('driftwood', 'torch'): 'kneel_torch', ('driftwood', 'green_leaves'): 'kneel_leaves',
           # polish round 4 (the Polish Lead: she knelt at the fire empty-handed, then stood up with a lit torch): the
           # ocote held into the flames unlit ...
           ('fire_pit', 'ocote'): 'kneel_ocote',
           # polish round 10: the lighter in her fist over the crumbs, then its sparks as the fire takes
           ('fire_pit', 'lighter'): 'kneel_lighter'}
# ... and the frame the deed lands on, when it isn't the plain kneel: the resin caught in the fire, flame on its end,
# a black curl of smoke lifting off it (build_reactions.py smoke_curl) as the line says
DEED_POSE = {('fire_pit', 'ocote'): 'kneel_ocote_lit', ('fire_pit', 'lighter'): 'kneel_lighter_spark'}
DEED_SHOWS = {('fire_pit', 'ocote'): [SHOW('ocote_smoke'),
                                      MOVE_OBJ('ocote_smoke', [OCOTE_SMOKE_AT, (OCOTE_SMOKE_AT[0] - 8, OCOTE_SMOKE_AT[1] - 70)],
                                               1.6, hide_at_end=True, fade_out=0.9)]}
# polish round 10 (the Polish Lead: lighting the fire, her hands rested on the dirt at the ring's outer stones, about
# 20 game px short of the crumbs, with nothing in them): her floor stops short of the ring (the roots and stones are
# cut out of it, rule 16), so the kneel itself reaches in: drawn 20 game px right and 3 up of her stand spot, her back
# boot about where she stood and her hands over the near stones, the lighter in her fist; the crouch on the way down
# goes half as far, so the reach reads as a lunge, not a jump. The tinder laid, the lighter and the boil (pose id ->
# (dx, dy) in units); the ocote's kneel keeps its place (its stick reaches the flames from there)
POSE_SHIFT = {**{k: (40, -6) for k in ('fire_pit_kneel', 'fire_pit_kneel_lighter', 'fire_pit_kneel_lighter_spark')},
              **{f'{k}_crouch': (20, -3) for k in ('fire_pit_kneel', 'fire_pit_kneel_lighter', 'fire_pit_kneel_lighter_spark')}}


def pose_shift(adventure):
    for o in adventure['objects']:
        if o['id'] in POSE_SHIFT:
            dx, dy = POSE_SHIFT[o['id']]
            o['position'] = {'x': o['position']['x'] + dx, 'y': o['position']['y'] + dy}


# round 23 (the panel: she filled the bamboo with an empty hand): the tube in her fist, dipped in the riffle, shown for
# the whole kneel (`also`; build_reactions.py cuts it out at her kneel's hand, `tube_in_hand_at.json`)
HELD_PROP = {('creek_water', 'bamboo_tube'): 'creek_tube'}
# a pose played in deeper shade than the room's open floor (round 18: the lane's head, under the ferns at the frame's
# foot), lit down to it (the sprite-light lint)
POSE_FILTER = {}   # round 20: the lane's chop is struck from the clearing's floor now, lit like it
# polish round 4 (the Polish Lead: the bamboo chop swung at the air over the creek, 130 units short of the clump):
# a thing whose foot is across water from her floor is struck from there: she balances out over the stepping stones
# (her `ford` set, arms out) to the far bank's ledge at its foot, strikes, and comes back the same way to her spot;
# the line is held to the end so a click can't leave her standing in the creek. object -> (spot, via, seconds)
# polish round 7 (the Polish Lead: at (432, 452) her boots stood on the moving water at the clump's edge): the spot is
# up on the painted bank's brown earth at the bamboo's foot (y 432-441 there, measured on creek.webp and on screen),
# clear of the water and its white rim
STRIKE_FROM = {'bamboo': ((456, 435), [(408, 504)], 1.3)}
WORDS = {'message', 'sequence', 'show_dialogue', 'random_message'}
DEEDS = {'add_item', 'remove_item', 'set_state', 'set_flag', 'add_score', 'meter_add', 'show_object', 'hide_object'}


def pose_props(adventure):
    """Pose sprites stand where she stands for the thing (its walk_to, already on the floor); one set per object."""
    views_of = {oid: v for v in adventure['views'] for oid in v['objects']}
    out = []
    for oid, (kind, _) in POSED.items():
        o = next(x for x in adventure['objects'] if x['id'] == oid)
        side = 'l' if o['walk_to'].get('facing') == 'left' else 'r'
        finish = THEN_POSE.get(oid, [])
        finish = [finish] if isinstance(finish, str) else finish
        names = ([CHOP_UP.get(oid, 'chop_up'), *([CHOP_SMEAR[oid]] if oid in CHOP_SMEAR else []),
                  CHOP_HIT.get(oid, 'chop_down'), *([CHOP_RECOVER[oid]] if oid in CHOP_RECOVER else [])]
                 if kind == 'chop' else [kind]) + finish \
            + sorted({n for (o2, _), n in [*IN_HAND.items(), *DEED_POSE.items()] if o2 == oid})
        for n in names:
            pid = f'{oid}_{n}'
            out.append(pid)
            # a side with no sheet of its own is the other side's drawn mirrored (round 23: the termite nest's left-
            # facing high chop and kneel; the package stays in budget)
            other = 'r' if side == 'l' else 'l'
            mirrored = not have(f'sprites/nell_{n}_{side}.png') and have(f'sprites/nell_{n}_{other}.png')
            px, py = STRIKE_FROM[oid][0] if oid in STRIKE_FROM else (o['walk_to']['x'], o['walk_to']['y'])
            adventure['objects'].append(prop(pid, 'Nell', px, py,
                                            S(f'nell_{n}_{other if mirrored else side}', pass_through=True,
                                              **({'flip': True} if mirrored else {}),
                                              **({'filter': POSE_FILTER[oid]} if oid in POSE_FILTER else {})),
                                            visible=False))
            views_of[oid]['objects'].append(pid)
        for it in o['interactions']:
            then = it['then'] if isinstance(it['then'], list) else [it['then']]
            if kind.startswith('torch'):   # no deed: the flame held out while she says what it does
                torch_look = it.get('verb') == 'look' and {'type': 'has_item', 'item': 'torch'} in it.get('when', [])
                if torch_look or (it.get('verb') == 'use_item' and it.get('item') == 'torch'):
                    pose = play_pose(steps=[pose_step(f'{oid}_{kind}', 2.4)])
                    wt = o['walk_to']
                    if torch_look and o.get('look_range') is None:   # an exit: a Look never walks him, so this one does
                        it['then'] = [TRAVERSE([(wt['x'], wt['y'])], from_here=True, facing=wt['facing'],
                                               then=[pose, *then])]
                    else:
                        it['then'] = [pose, *then]
                continue
            # a Hand on a chop thing that needs the machete on her is its machete use, staged the same (the bananas)
            hand_chop = (kind == 'chop' and it.get('verb') == 'hand'
                         and {'type': 'has_item', 'item': 'machete'} in it.get('when', []))
            if (it.get('verb') != 'use_item' and not hand_chop) or not any(e.get('type') in DEEDS for e in then):
                continue
            if (oid, it.get('item')) in POSED_ON_HER:   # staged on her own sets instead (react_pass, NELL_DEEDS)
                continue
            words = [e for e in then if e.get('type') in WORDS]
            sounds = [e['sound'] for e in then if e.get('type') == 'play_sound']
            deeds = [e for e in then if e.get('type') not in WORDS and e.get('type') != 'play_sound']
            snd = sounds[0] if sounds else None
            if kind == 'chop':
                # two swings, the deed on the second; one when her words say one (round 18, the owner: "She says 1
                # swipe ... but the animation shows 2 swipes"), the deed on its hit
                one = 'one swipe' in json.dumps(words).lower()
                hit = CHOP_HIT.get(oid, 'chop_down')
                up = CHOP_UP.get(oid, 'chop_up')
                if oid in CHOP_SMEAR:   # a swing: up, the blade coming through, the bite (sound and the tops' answer)
                    def stroke(last):
                        return [pose_step(f'{oid}_{up}', 0.3), pose_step(f'{oid}_{CHOP_SMEAR[oid]}', 0.07),
                                pose_step(f'{oid}_{hit}', 0.34 if last else 0.3, sound=snd,
                                          effects=[*HIT_EACH.get(oid, []), *(
                                              [*HIT_EFFECTS.get(oid, []), *([] if oid in THEN_POSE else deeds)]
                                              if last else [])])]
                    if oid in STROKE_PLAN:   # strokes timed to the line, the lifted blade held between them
                        plan = STROKE_PLAN[oid]
                        steps = []
                        for i, (bite, hold) in enumerate(plan):
                            st = stroke(i == len(plan) - 1)
                            st[-1]['seconds'] = bite
                            steps += st + [pose_step(f'{oid}_{CHOP_RECOVER[oid]}', hold)]
                    else:
                        steps = ([] if one else stroke(False)) + stroke(True) \
                            + ([pose_step(f'{oid}_{CHOP_RECOVER[oid]}', 0.3)] if oid in CHOP_RECOVER else [])
                else:
                    steps = ([] if one else [pose_step(f'{oid}_{up}', 0.3), pose_step(f'{oid}_{hit}', 0.35, sound=snd)]) \
                        + [pose_step(f'{oid}_{up}', 0.35 if one else 0.3),
                           pose_step(f'{oid}_{hit}', 0.6 if one else 0.45, sound=snd,
                                     effects=[*HIT_EFFECTS.get(oid, []), *([] if oid in THEN_POSE else deeds)])]
                if oid in THEN_POSE:   # the deed lands on the last finishing pose (the water is drunk as she drinks)
                    for i, n in enumerate(finish):
                        last = i == len(finish) - 1
                        steps.append(pose_step(f'{oid}_{n}', THEN_SECONDS[n],
                                               effects=[*THEN_EFFECTS.get((oid, n), []), *(deeds if last else [])]))
            elif (oid, it.get('item')) in WITH_PROP:   # a thing set in place for the deed, there while she kneels
                steps = [pose_step(f'{oid}_{kind}', 1.6, sound=snd), pose_step(f'{oid}_{kind}', 2.0, effects=deeds)]
                it['then'] = [play_pose(steps=steps, also=[WITH_PROP[(oid, it['item'])]]), *words]
                continue
            elif kind == 'kneel' and SNAKE_REARS in deeds:   # round 23: the first reach shows her the snake
                first = IN_HAND.get((oid, it.get('item')), kind)
                steps = [pose_step(f'{oid}_{first}', 0.9),
                         pose_step(f'{oid}_{kind}', 0.6, effects=[REAR_UP]),
                         {**NELL('flinch')['steps'][0], 'effects': deeds}]
            elif kind == 'kneel':   # a beat down on her knee (the thing in her hand, if any), then the deed lands
                first = IN_HAND.get((oid, it.get('item')), kind)
                deed_pose = DEED_POSE.get((oid, it.get('item')), kind)
                steps = [pose_step(f'{oid}_{first}', 0.9),
                         pose_step(f'{oid}_{deed_pose}', 1.1, sound=snd,
                                   effects=[*DEED_SHOWS.get((oid, it.get('item')), []), *deeds])]
                if (oid, it.get('item')) in HELD_PROP:
                    it['then'] = [play_pose(steps=steps, also=[HELD_PROP[(oid, it['item'])]]), *words]
                    continue
            else:
                steps = [pose_step(f'{oid}_{kind}', (MIRROR_HOLD if oid == 'launch_look' else 2.6) if kind == 'mirror' else 1.6,
                                   sound=snd, effects=deeds)]
            if oid in STRIKE_FROM:   # out over the stones to the thing, the deed there, and back to her spot
                spot, via, secs = STRIKE_FROM[oid]
                home = (o['walk_to']['x'], o['walk_to']['y'])
                # polish round 5 (the Polish Lead: back from the ford she finished her line side-on, mouth still,
                # for 2.5 s): home again she faces us (talk_facing "camera"), as a line said at rest turns her
                back = TRAVERSE([*reversed(via), home], secs, 'ford', route_facing='left',
                                then=[{'type': 'set_character', 'facing': 'down'}])
                it['then'] = [TRAVERSE([*via, spot], secs, 'ford', route_facing='right',
                                       then=[play_pose(steps=steps, then=[*PICKED_UP.get(oid, ()), back])]),
                              *[{**w, 'lock_input': True} if w.get('type') == 'message' else w for w in words]]
                continue
            it['then'] = [play_pose(steps=steps, then=PICKED_UP.get(oid, ())), *words]
    return out


def named_swap(adventure, oid, name, flag):
    """A stranger named once he says who he is (ADVENTURE_SCHEMA → Hover names: "a second object, swapped by flag"):
    a copy of the finished hotspot under his name, shown once `flag` is set, the stranger's hidden by it; the same
    interactions, so nothing answers differently (round 18: "Old man" stayed on the hover after "Don Tito")."""
    o = next(x for x in adventure['objects'] if x['id'] == oid)
    named = json.loads(json.dumps(o))
    named.update(id=f'{oid}_named', name=name, visible_when=[F(flag)])
    named['visual'] = {**named.get('visual', {}), 'label': name}
    o['visible_when'] = [*o.get('visible_when', []), NF(flag)]
    adventure['objects'].insert(adventure['objects'].index(o) + 1, named)
    view = next(v for v in adventure['views'] if oid in v['objects'])
    view['objects'].insert(view['objects'].index(oid) + 1, named['id'])


def voice_catch_alls(adventure):
    """The catch-alls (setting, view and object `fallbacks`, each item's `fallback`) and the combination misses with
    a take (voices.json, by exact text) become voiced (Dec 20 2026: the game fully voiced). A catch-all is written
    as a bare string, which voicekit.attach() can't carry a voice on, so it becomes {text, voice}; a line with
    {item}/{object} in it has no take and stays words only (its take couldn't say the filled-in name)."""
    def pool(p):
        if isinstance(p, dict):
            return {k: pool(v) for k, v in p.items()}
        if isinstance(p, list):
            return [{'text': x, 'voice': VOICES[x]} if isinstance(x, str) and x in VOICES else x for x in p]
        return p
    if adventure['setting'].get('fallbacks'):
        adventure['setting']['fallbacks'] = pool(adventure['setting']['fallbacks'])
    for node in adventure['views'] + adventure['objects']:
        if node.get('fallbacks'):
            node['fallbacks'] = pool(node['fallbacks'])
    for it in adventure['items']:
        if it.get('fallback'):
            it['fallback'] = pool(it['fallback'])
    for c in adventure.get('combinations', []):
        if c.get('message') in VOICES and not c.get('voice'):
            c['voice'] = VOICES[c['message']]


# ── reactions: what the words say, the screen shows (owner, Dec 21 2026) ─────────────────────────────────────────────
# "Any kind of character interaction has full cute little animations ... that kind of stuff is what brings these
# things to life", and the capuchin's "He tilts the mirror and flashes me in the eye" with nothing happening. Every
# person and creature answers on screen: its reaction sheet (build_reactions.py, whole pixels from its own frames)
# shown in its place for a moment (play_pose, hide_player false, instead_of the creature), and Nell's own deed played
# on her where she stands (play_pose with her sprite_set: a reach, a hand held out, a kneel, a hand to her mouth, a
# clap), the line said over it (a line said over one of her sets doesn't turn her to the camera). Presentation only:
# nothing here sets a flag, state or item, and every pose puts back what it stood in for, so the proof is unchanged.
RECOIL_HOLD = 1.15   # the recoil's two frames, then its last held (it was eight frames, five the same)


def _anim_secs(name):
    d = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json')))
    return round(d['columns'] / max(1, d['frame_rate'] or 1) + 0.15, 2) if d.get('frame_rate') else 1.0


def NELL(set_name, seconds=None, sound=None, facing=None):
    """Her own deed on her where she stands (one of her gestures, or a pose sheet held `seconds`)."""
    st = {'sprite_set': set_name, 'seconds': seconds or (_anim_secs(f'nell_{set_name}') if set_name in
                                                           ('flinch', 'clap', 'wave') else 1.2)}
    if sound:
        st['sound'] = sound
    return {'type': 'play_pose', 'steps': [st], **({'facing': facing} if facing else {})}


# object -> {key: spec}; key is a verb, or (verb, item); spec: {'r': reaction sheet, 'on': the object it stands in for
# (default the object), 'nell': (set, seconds) or set, 'sound': a sound on the reaction, 'when': only the interaction
# with this exact condition list}
CAPUCHIN_FLASH = {'r': 'react_capuchin_flash'}
REACTIONS = {
    'crash_hummingbird': {'look': {'r': 'react_hummingbird_look'}, 'talk': {'r': 'react_hummingbird_talk'},
                          'hand': {'nell': 'hand_out'}},
    'falls_kingfisher': {v: {'r': 'react_kingfisher', 'on': 'falls_kingfisher_dive', **({'nell': ('hand_out', 0.9)} if v == 'hand' else {})}
                         for v in ('look', 'talk', 'hand')},
    'capuchin': {'look': CAPUCHIN_FLASH,
                 # the flash in her eye, staged on the words: he tilts the steel to the sun, the glint on her eye, her
                 # hand up to her face (the reaction's step carries her flinch, timed to the blaze frame)
                 # round 18 (the panel: no flash reached her): the blaze lands as a white flash over the picture,
                 # her glare, on the same frame as her flinch
                 'talk': {'r': 'react_capuchin_flash', 'nell_at': ('flinch', 2),
                          'cue_at': [CUE('flash', seconds=0.35, color=[255, 255, 240])]},
                 'hand': {'r': 'react_capuchin_hop', 'nell': 'reach'},
                 ('use_item', 'machete'): {'r': 'react_capuchin_hop', 'nell': 'hand_out'},
                 ('use_item', 'lighter'): {'r': 'react_capuchin_flash', 'nell': 'hand_out'},
                 ('use_item', 'liana'): {'r': 'react_capuchin_laugh', 'nell': 'hand_out'},
                 ('use_item', 'tinder'): {'nell': 'hand_out'}},
    'capuchin_eat': {'look': {'r': 'react_capuchin_munch'}, 'hand': {'r': 'react_capuchin_turn', 'nell': 'reach'},
                     ('use_item', 'bananas'): {'r': 'react_capuchin_turn', 'nell': 'reach'}},
    'canopy_toucan': {'look': {'r': 'react_toucan_look'}, 'talk': {'r': 'react_toucan_talk'}, 'hand': {'nell': 'hand_out'}},
    'ridge_howler': {'look': {'r': 'react_howler_roar', 'sound': 'howler_roar'}, 'talk': {'r': 'react_howler_roar'},
                     'hand': {'r': 'react_howler_roar', 'nell': 'wave'}},
    'ridge_howler2': {'look': {'r': 'react_howler_roar', 'sound': 'howler_roar'}, 'talk': {'r': 'react_howler_roar', 'sound': 'howler_roar'},
                      'hand': {'r': 'react_howler_roar', 'nell': 'wave'}},
    'cave_bat': {'look': {'r': 'react_bat_stir', 'on': 'cave_bat_loop'}, 'talk': {'r': 'react_bat_stir', 'on': 'cave_bat_loop'},
                 'hand': {'r': 'react_bat_squeak', 'on': 'cave_bat_loop', 'nell': 'reach'}},
    **{e: {'look': {'r': 'react_egret_look'}, 'hand': {'r': 'react_egret_croak', 'nell': 'clap'},
           'talk': {'r': 'react_egret_foot'}} for e in ('river_egret', 'river_egret2')},
    **{p: {'look': {'r': 'react_peccary_root'}, 'talk': {'r': 'react_peccary_root'}, 'hand': {'nell': 'clap'}}
       for p in ('pool_peccary', 'pool_peccary2')},
    'swath_vulture': {'look': {'r': 'react_vulture_look'}, 'talk': {'r': 'react_vulture_talk'}, 'hand': {'nell': 'wave'}},
    'swath_ants': {'hand': {'r': 'react_ants_stop', 'nell': 'kneel'}, 'talk': {'r': 'react_ants_stop'}},
    'chicle_agouti': {'look': {'r': 'react_agouti_look'}, 'talk': {'r': 'react_agouti_talk'}},
    # polish round 4 (the Polish Lead: her hand_out reached for coatis two body widths off): a clap from where she
    # stands, the shoo the peccaries and egrets get, and they trot off offended
    **{c: {'look': {'r': 'react_coati_look'}, 'talk': {'r': 'react_coati_talk'}, 'hand': {'nell': 'clap'}}
       for c in ('ruin_coati', 'ruin_coati2')},
    'aguada_hill_anole': {'look': {'r': 'react_anole_look'}, 'talk': {'r': 'react_anole_talk'},
                          'hand': {'r': 'react_anole_talk', 'nell': 'hand_out'}},
    'croc': {'look': {'r': 'react_croc_look'}, 'talk': {'r': 'react_croc_look'},
             ('use_item', 'machete'): {'r': 'react_croc_look', 'nell': 'hand_out'},
             ('use_item', 'bananas'): {'r': 'react_croc_look', 'nell': 'hand_out'}},
    'snake': {'look': {'r': 'react_snake'}, 'talk': {'r': 'react_snake'},
              ('use_item', 'mirror'): {'nell': ('mirror', 1.6)}},
    'tito': {'look': {'r': 'react_tito_look', 'on': 'tito_sprite'},
             'talk': {'r': 'react_tito_nod', 'on': 'tito_sprite'},
             'hand': {'r': 'react_tito_nod', 'on': 'tito_sprite', 'nell': 'hand_out'},
             **{('use_item', it): {'r': 'react_tito_nod', 'on': 'tito_sprite', 'nell': 'hand_out'}
                for it in ('bananas', 'mirror', 'machete', 'liana', 'ocote', 'torch', 'lighter', 'tube_creek')}},
    'launch_look': {'talk': {'r': 'react_boatman', 'nell': 'reach'}, 'hand': {'r': 'react_boatman', 'nell': 'wave'},
                    ('use_item', 'torch'): {'r': 'react_boatman', 'nell': ('torch', 1.6)},
                    ('use_item', 'lighter'): {'nell': 'hand_out'}},
}
# butterflies and frogs, wherever they are
for _o in list(objects):
    _k = _o['id']
    if _k.endswith(('_morpho', '_sulphur')):
        kind = 'morpho' if _k.endswith('_morpho') else 'sulphur'
        REACTIONS[_k] = {'look': {'r': f'react_{kind}_look'}, 'talk': {'r': f'react_{kind}_talk'},
                         'hand': ({'r': 'react_sulphur_hand', 'nell': 'hand_out'} if 'leave' not in _o else {'nell': 'reach'})}
    elif _k.endswith('_frog'):
        REACTIONS[_k] = {'look': {'r': 'react_frog_look'}, 'talk': {'r': 'react_frog_talk'},
                         'hand': ({'r': 'react_frog_hand', 'nell': 'hand_out'} if 'leave' not in _o else {'nell': 'hand_out'})}

# the people's mouths stay on through a reaction (their lines are said over it): the mouth points per reaction frame
REACT_MOUTH = {n: json.load(open(os.path.join(SCN, 'sprites', f'{n}_mouth.json')))
               for n in ('react_tito_nod', 'react_tito_look', 'react_tito_offer', 'react_boatman')}

# Nell's own deeds that were told standing (first-person action lines): (object, verb[, item]) -> her steps
# a deed staged only on the interaction that sets this flag (the thing's other answers to the same item are words)
DEED_SETS = {('driftwood', 'use_item', 'machete'): 'snake_gone',
             # polish round 1: the warning's slip-and-scramble only on the warning, not ahead of the fall itself
             ('waterfall', 'hand'): 'lip_warned',
             # round 29: the cut that gives the leaves (an add_item), not "I've an armful already"
             ('cane', 'use_item', 'machete'): 'green_leaves'}
NELL_DEEDS = {
    # things picked up off the ground: down on one knee, her hand on it, and it leaves the ground as her hand closes
    # (a still sheet's deed lands on its second half: react_pass); never a standing arm held out at it
    ('machete_tin', 'hand'): [('kneel', 1.2)],
    ('mirror_ground', 'hand'): [('kneel', 1.1)],
    ('mail_sack', 'hand'): [('kneel', 1.2)],
    ('waterfall', 'hand'): [('slip', 0.6), ('kneel', 0.8)],     # the boot slides toward the drop, she drops low and back
    ('snapped_trees', 'use_item', 'machete'): [('chop_up', 0.3), ('chop_down', 0.35), ('chop_up', 0.3), ('chop_down', 0.45)],
    ('lianas', 'hand'): [('reach', 1.4)],
    ('gully', 'move'): [('sit', 1.2), ('haul', 1.0)],
    ('gully', 'hand'): [('sit', 1.2), ('haul', 1.0)],
    ('driftwood', 'hand'): [('kneel', 1.4)],
    # round 29 (the panel: a first Hand on the snake walked her 310 units off to the heap's far stand spot to say "I
    # don't"): the same staged rear as the heap's first reach (snake_warn_stage: answered in place, round to the
    # near side, kneel, the coil rears, she recoils), so both ways of meeting it teach the same picture
    ('snake', 'hand'): [('kneel', 1.4)],
    ('snake', 'use_item', 'machete'): [('chop_up', 0.3), ('chop_down', 0.35), ('chop_up', 0.3), ('chop_down', 0.35)],   # the rap on the logs
    # round 29: the cane's two strokes on her own sets, where she stands (its stand spot moves while the snake lies
    # there, walk_to_variants; a posed prop stood only at the one spot, so she jumped to it for the strokes)
    ('cane', 'use_item', 'machete'): [('chop_up', 0.3), ('chop_down', 0.35), ('chop_up', 0.3), ('chop_down', 0.45)],
    # round 17: the same rap from the heap's side (it knelt there, a bare hand on the logs under "the flat of the blade")
    ('driftwood', 'use_item', 'machete'): [('chop_up', 0.3), ('chop_down', 0.35), ('chop_up', 0.3), ('chop_down', 0.35)],
    ('river_water', 'move'): [('ford', 1.6)],
    ('river_water', 'hand'): [('ford', 1.6)],
    ('spring_pool', 'hand'): [('kneel', 0.9), ('eat', 1.2)],     # a splash on her face, her hands to it
    ('spring_pool', 'use_item', 'bamboo_tube'): [('kneel', 1.4)],
    ('cave_stream', 'use_item', 'bamboo_tube'): [('kneel', 1.4)],
    ('creek_water', 'use_item', 'bamboo_tube'): [('kneel', 1.4)],
    ('fire_pit', 'use_item', 'lighter'): [('kneel', 1.4)],      # the wheel spun over the wet stones, down at the ring
    ('mushrooms', 'hand'): [('kneel', 0.9), ('hand_out', 0.6)],  # picked, then dropped as Pruitt's rule comes back
    ('launch_look', 'talk'): None,     # (in REACTIONS)
}
_CHOP_SOUND = 'audio/chop.mp3' if have('audio/chop.mp3') else None


def _matches(it, key):
    verb, item = (key, None) if isinstance(key, str) else key
    return it.get('verb') == verb and it.get('item') == item


def _nell_steps(spec):
    sets = spec if isinstance(spec, list) else [spec]
    out = []
    for x in sets:
        name, secs = (x, None) if isinstance(x, str) else x
        st = NELL(name, secs)['steps'][0]
        if name == 'chop_down' and _CHOP_SOUND:
            st['sound'] = _CHOP_SOUND
        out.append(st)
    return out


# round 23 (the panel: 6% of item tries got a specific answer): the people and the creature she trades with answer
# each item she can carry in their own words, and the mirror, torch and liana get their own lines on the big things
# they invite (unvoiced captions; a thing that already answers an item keeps its line)
ITEM_LINES = {
    ('tito', 'tinder'): "Comején. Good. Keep it in your shirt, where the rain can't find it.",
    ('tito', 'bamboo_tube'): "Green bamboo. Fill it at the creek and stand it in the coals.",
    ('tito', 'tube_boiled'): "Boiled? Then drink, señora. Boiled water does not make you sick.",
    ('tito', 'green_leaves'): "Green leaves on a good fire make white smoke. The boats look for white smoke.",
    ('tito', 'mail_sack'): "The mail? Keep it dry. Somebody on the coast is waiting for a letter.",
    ('capuchin', 'bamboo_tube'): "He wants food, not a cup.",
    ('capuchin', 'tube_creek'): "He wants food, not a drink. And not my drink, either.",
    ('capuchin', 'tube_boiled'): "My boiled water, for a thief? Not a drop.",
    ('capuchin', 'ocote'): "Fat pine's no trade for a monkey. It doesn't even taste good.",
    ('capuchin', 'torch'): "Fire under a monkey in a tree is how I lose the tree, and the mirror with it.",
    ('capuchin', 'green_leaves'): "Leaves? He's sitting in a whole tree of them.",
    ('capuchin', 'mail_sack'): "Airmail for a monkey. He'd post it in the creek.",
    ('launch_look', 'liana'): "A line to a moving boat from the bank? He's coming in. I just have to show him where.",
    ('launch_look', 'mail_sack'): "Two weeks of letters. He gets them when I'm aboard, not a sack at his head.",
    ('launch_look', 'machete'): "Waving a blade at the one man who's come to fetch me. Better not.",
    ('launch_look', 'green_leaves'): "The smoke's done its work. Now it's the mirror's turn.",
    ('canopy_hole', 'mirror'): "A slot of sky that narrow? Nobody's flying over it to see a flash.",
    ('canopy_hole', 'liana'): "Fifty feet up. No vine of mine reaches that far.",
    # first-room panel round 3: the lighter's own answers on the crash's things a player tries it on first (the tin's
    # carries the thief's setup), and the liana on the one tree strong enough to tie to (its catch-all asks for one)
    ('canopy_hole', 'lighter'): "Fifty feet of air between me and that. Sparks don't climb.",
    ('tin', 'lighter'): "The thief left nothing in it to burn. Not even the chocolate paper.",
    ('big_tree', 'lighter'): "Live wood, wet to the heart. The sparks just skip off the bark.",
    ('big_tree', 'liana'): "Strong enough to tie to, but it's the gully that needs a line, not this clearing.",
    ('crash_hummingbird', 'lighter'): "Leave the hummingbird out of it. One of us should have a good day.",
    # the strip at the frame's foot is the same tangle as the tops above it: their answer
    ('crash_lane_tops', 'lighter'): "Green leaves and wet vine. It would smoke at me and sulk.",
    # first-room panel round 3's confirm (Critic, Designer: the lighter had its own lines on the living things and the
    # sky, the machete still fell to its pool there): the machete's own answers on the crash's things it can't help
    ('crash_hummingbird', 'machete'): "Put that away. It weighs less than a letter, and it was here first.",
    ('canopy_hole', 'machete'): "The nearest branch up there is fifty feet off. The machete's about two.",
    ('fire_pit', 'machete'): "Stones don't need cutting. When the fire wants splinters, the spar has plenty.",
    ('to_trail', 'machete'): "Something's kept this trail open for me. No need to cut it.",
    ('to_creek', 'machete'): "The path's open. Mud doesn't need a machete, it needs boots.",
    ('to_creek', 'lighter'): "That path's all mud and running water. My lighter would lose that argument.",
    ('to_fig', 'machete'): "The way to the fig is clear already. I'll keep the edge for what isn't.",
    ('waterfall', 'torch'): "Spray and a flame don't mix. I'd lose the torch over the lip.",
    ('waterfall', 'mirror'): "There's sun on the lip, but nobody down there to see it. The river's where the boats are.",
    ('creek_water', 'mirror'): "Under the canopy the creek never sees the sun. No flash here.",
    ('creek_water', 'liana'): "The creek's shallow. It's the gully that needs a line.",
    ('ceiba', 'torch'): "Burn the one tree that can hold my line? No.",
    ('croc', 'torch'): "Fire at a crocodile in its own water. It would only sink and wait.",
    ('croc', 'liana'): "Lasso a crocodile. That is a sentence I won't finish.",
    ('croc', 'mirror'): "Flash it in the eyes. It doesn't blink. Nothing in that water blinks.",
}


def item_lines(adventure):
    objs = {o['id']: o for o in adventure['objects']}
    n = 0
    for (oid, item), line in ITEM_LINES.items():
        o = objs[oid]
        o.setdefault('interactions', [])
        if any(it.get('verb') == 'use_item' and it.get('item') == item for it in o['interactions']):
            continue
        # people's and creatures' answers go before any catch-all use_item the thing has
        said = TITO(line) if oid == 'tito' else SAY(line)
        # said where its other lines are (the fallen tops' at the top of the picture: top_lines), and from where she
        # stands when all its answers are (a creature's: `in_place`, she never walks up to the hummingbird)
        if '"position": "top"' in json.dumps(o['interactions']):
            said = {**said, 'position': 'top'}
        extra = {'in_place': True} if o['interactions'] and all(it.get('in_place') for it in o['interactions']) else {}
        o['interactions'].append(U(item, said, **extra))
        n += 1
    return n


def react_pass(adventure):
    """Put REACTIONS and NELL_DEEDS on the interactions (each matching one, whatever its conditions), and add the
    reaction props beside what they stand in for."""
    objs = {o['id']: o for o in adventure['objects']}
    view_of = {oid: v for v in adventure['views'] for oid in v['objects']}
    made = {}
    counts = {'reactions': 0, 'nell': 0}

    def toward(oid):
        """The side she turns to for a pose on her (her sets are drawn side-on): the way her walk_to faces when that is a
        side, else the side the thing lies on from her spot; none when she isn't walked up to it."""
        o = objs.get(oid) or {}
        wt = o.get('walk_to')
        if not wt:
            return None
        if wt.get('facing') in ('left', 'right'):
            return wt['facing']
        pos = o.get('position', {})
        # round 23: a hotspot's width is in `size` (reading `position.width` took its left edge for its centre)
        cx = pos.get('x', 0) + (0 if o.get('sprite') else o.get('size', pos).get('width', 0) / 2)
        return 'left' if cx < wt['x'] else 'right'

    def nell_pose(oid, **pose):
        f = toward(oid)
        return {'type': 'play_pose', **pose, **({'facing': f} if f else {})}

    def prop_for(on, sheet):
        pid = f'{on}__{sheet}'
        if pid not in made:
            src = objs[on]
            spr = S(sheet, pass_through=True, **({'flip': True} if src.get('sprite', {}).get('flip') else {}),
                    **{k: src['sprite'][k] for k in ('filter', 'grain') if k in src.get('sprite', {})})
            if sheet in REACT_MOUTH:
                spr['talk_overlay'] = REACT_MOUTH[sheet]
                spr['speaker'] = src['sprite'].get('speaker', 'tito' if 'tito' in on else 'boatman')
            p = prop(pid, src['name'], src['position']['x'], src['position']['y'], spr, visible=False,
                     **({'layer': src['layer']} if src.get('layer') else {}))
            adventure['objects'].append(p)
            view_of[on]['objects'].append(pid)
            made[pid] = p
        return pid

    prop_for('tito_sprite', 'react_tito_offer')     # round 23: the tortilla held out (TORTILLA_HANDED plays it)
    for oid, table in REACTIONS.items():
        o = objs[oid]
        for key, spec in table.items():
            hits = [it for it in o.get('interactions', []) if _matches(it, key)]
            assert hits, f'{oid}: no {key} interaction for its reaction'
            for it in hits:
                then = it['then'] if isinstance(it['then'], list) else [it['then']]
                add = []
                if spec.get('r'):
                    on = spec.get('on', oid)
                    pid = prop_for(on, spec['r'])
                    st = {'object': pid, 'seconds': _anim_secs(spec['r'])}
                    if spec.get('sound') and have(f"audio/{spec['sound']}.mp3"):
                        st['sound'] = f"audio/{spec['sound']}.mp3"
                    if spec.get('nell_at'):
                        name, frame = spec['nell_at']
                        st['effects'] = [NELL(name, facing=toward(on)), *spec.get('cue_at', [])]
                        st['at_frame'] = frame
                    add.append({'type': 'play_pose', 'steps': [st], 'hide_player': False, 'instead_of': [on]})
                    counts['reactions'] += 1
                if spec.get('nell'):
                    add.insert(0, nell_pose(oid, steps=_nell_steps(spec['nell'])))
                    counts['nell'] += 1
                it['then'] = add + then
    for key, steps in NELL_DEEDS.items():
        if not steps:
            continue
        oid, rest = key[0], key[1:]
        k = rest[0] if len(rest) == 1 else (rest[0], rest[1])
        hits = [it for it in objs[oid].get('interactions', []) if _matches(it, k)]
        assert hits, f'{oid}: no {k} interaction for her deed'
        for it in hits:
            then = it['then'] if isinstance(it['then'], list) else [it['then']]
            if any(e.get('type') in ('play_pose', 'traverse', 'game_over') for e in then):
                continue          # already staged (a pose, a walk, a death)
            if 'Yellow Chin' in json.dumps(then):
                continue          # round 29: the bite walks her round to the snake and kneels there (SNAKE_BITE),
                                  # never a kneel first where she stood
            need = DEED_SETS.get(key)
            if need and not any((e.get('type') == 'set_flag' and e.get('flag') == need)
                                or (e.get('type') == 'add_item' and e.get('item') == need) for e in then):
                continue          # only the interaction that does the deed (not "It needs a flame, not a blade")
            st = _nell_steps(steps)
            if SNAKE_REARS in then:   # round 23: her first reach at the heap shows her the snake, and she flinches back
                st = [{**st[0], 'seconds': 0.9, 'effects': [REAR_UP]}, NELL('flinch')['steps'][0]]
            # the deed lands as her pose ends (the machete in her hand as she straightens up), not before it
            moved = [e for e in then if e.get('type') in ('add_item', 'remove_item', 'hide_object', 'show_object',
                                                          'move_object')]
            if moved:
                # a step's effects land as it shows, and her sheets are still frames (no at_frame): hold the last
                # pose a beat first, so the thing goes as her hand closes on it, not as she starts down
                # (a stroke's deed stays on the stroke: the blade coming down is the moment)
                if not st[-1]['sprite_set'].startswith('chop') and (len(st) == 1 or st[-1]['sprite_set'] != st[-2]['sprite_set']):
                    hold = round(st[-1]['seconds'] * 0.45, 2)
                    st[-1:] = [{**st[-1], 'seconds': hold}, {'sprite_set': st[-1]['sprite_set'],
                                                             'seconds': round(st[-1]['seconds'] - hold, 2)}]
                st[-1]['effects'] = moved
            # the chop's sound is on the strokes now, not once beside them
            dup = [e for e in then if e.get('type') == 'play_sound' and any(x.get('sound') == e.get('sound') for x in st)]
            it['then'] = [nell_pose(oid, steps=st)] + [e for e in then if e not in moved and e not in dup]
            counts['nell'] += 1
    # food: every Hand that eats (Energy up) plays her eating it where she stands: down to it (up to the branch for the
    # canopy's figs), a hand to her mouth; from her pockets (an item used on her), the hand to her mouth alone
    for o in adventure['objects']:
        for it in o.get('interactions', []):
            then = it['then'] if isinstance(it['then'], list) else [it['then']]
            eats = any(e.get('meter') == 'energy' and (e.get('type') == 'meter_set' or e.get('amount', 0) > 0)
                       for e in then if isinstance(e, dict))
            if not eats or any(e.get('type') == 'play_pose' for e in then):
                continue
            if o['id'] == 'nell' and it.get('verb') == 'use_item':
                steps = [('eat', 1.6)]
            elif it.get('verb') == 'hand':
                steps = [('hand_out', 0.7), ('eat', 1.4)] if o['id'] in HIGH_FOOD else [('kneel', 0.8), ('eat', 1.4)]
            else:
                continue
            it['then'] = [nell_pose(o['id'], steps=_nell_steps(steps))] + then
            counts['nell'] += 1
    return counts


HIGH_FOOD = {'tortillas', 'canopy_figs'}


def food_flags(adventure):
    """Each food eaten sets ate_<food> (unread by any condition: only the secrets read them, so the proof's state never
    holds them). A food is a Hand that puts Energy up (the palmito a machete cut, the bananas eaten from her pockets)."""
    objs = {o['id']: o for o in adventure['objects']}
    def eats(n):
        if isinstance(n, dict):
            if n.get('meter') == 'energy' and (n.get('type') == 'meter_set' or n.get('amount', 0) > 0):
                return True
            return any(eats(v) for v in n.values())
        return isinstance(n, list) and any(eats(v) for v in n)
    for food, (oid, verb, item) in FOODS.items():
        hits = [it for it in objs[oid]['interactions'] if it.get('verb') == verb and it.get('item') == item
                and eats(it['then'])]
        assert hits, f'{food}: no {verb} on {oid} that eats'
        for it in hits:
            then = it['then'] if isinstance(it['then'], list) else [it['then']]
            if not any(e.get('type') == 'set_flag' and e.get('flag') == f'ate_{food}' for e in then):
                it['then'] = then + [SF(f'ate_{food}')]


def snake_warn_stage(adventure):
    """Round 24: every first reach at the heap or the snake that shows her the snake (REAR_UP in a pose) is made at the
    snake's end: answered in place, she walks round in front of the heap (SNAKE_ROUND) to SNAKE_KNEEL, the near side
    of the coil, kneels facing it, the snake
    draws back and she recoils (her own sets, so it plays wherever she comes from); its words and flag follow the walk."""
    n = 0
    for o in adventure['objects']:
        for it in o.get('interactions', []):
            then = it['then'] if isinstance(it['then'], list) else [it['then']]
            pose = next((e for e in then if e.get('type') == 'play_pose'), None)
            if pose is None or REAR_UP not in [x for st in pose['steps'] for x in st.get('effects', [])]:
                continue
            deeds = [x for st in pose['steps'] for x in st.get('effects', []) if x != REAR_UP]
            # round 26: the coil comes down to the heap's end as she kneels and rears at her hand (REAR_COMES), and
            # goes home once she has recoiled (REAR_GOES)
            steps = [{'sprite_set': 'kneel', 'seconds': 0.9, 'effects': REAR_COMES},
                     {'sprite_set': 'kneel', 'seconds': 1.2},
                     {'sprite_set': 'recoil', 'seconds': RECOIL_HOLD, **({'effects': deeds} if deeds else {})}]
            rest = [e for e in then if e is not pose]
            it['in_place'] = True
            it['then'] = [SNAKE_ROUND([{'type': 'play_pose', 'steps': steps, 'facing': 'right',
                                        # round 28 (the panel: standing again at the kneel, her legs were over the
                                        # heap's right front logs): she backs a step down off them, still facing the
                                        # snake, and stands there (RECOIL_AT)
                                        'then': [TRAVERSE([SNAKE_KNEEL, RECOIL_AT], 0.5, 'walk', facing='right',
                                                          route_facing='right',
                                                          then=[{'type': 'set_character', 'sprite_set': 'idle',
                                                                 'facing': 'right'}]),
                                                 *REAR_GOES]},
                                       *rest])]
            n += 1
    assert n >= 5, n
    # round 26 (the panel: a second try walked her 210 units off to the heap's left stand spot, back to us, and then
    # back round to the snake while "It isn't slow" played): every try that kills is answered in place, so SNAKE_ROUND
    # walks her straight round from wherever she stands, as the first try does
    k = 0
    for o in adventure['objects']:
        for it in o.get('interactions', []):
            if 'Yellow Chin' in json.dumps(it.get('then')):
                it['in_place'] = True
                k += 1
    assert k >= 6, k


# ── the in-betweens (Dec 24 2026, the owner: her kneel and reach popped straight from standing to the pose and back):
# every pose of hers that kneels gets the half crouch as a step before its kneel and after it (unless the pose ends
# with her on the ground: a death in `then`, or a step that is itself a fall), and every reach gets the arm half up.
# Each in-between is its own short step, so every deed keeps its step and its `at_frame` (nothing shifts); a pose of
# props (at a fixed spot) gets a prop of the in-between at the same spot and facing, a pose of her own sets gets the
# set. Presentation only: nothing a move reads, so the soft-lock proof is unchanged.
EASE_SECONDS = 0.15
EASE_LOW = 'crouch'           # into and out of a kneel
EASE_HIGH = 'reach_half'      # into and out of a reach
GROUNDED = {'collapse', 'croc_attack', 'getup', 'sit', 'kneel_line', 'descend', *DEATH_SETS}


def _ease_class(step, objs):
    """'low' (a kneel), 'high' (a reach), 'ground' (a fall or a death: no in-between next to it) or None."""
    if 'sprite_set' in step:
        n = step['sprite_set']
        # polish round 8: the drink (the tube tipped up to her mouth) eases in and out on the arm half up too
        return 'low' if n == 'kneel' else 'high' if n in ('reach', 'drink') else 'ground' if n in GROUNDED else None
    f = os.path.basename(objs.get(step.get('object'), {}).get('sprite', {}).get('file', ''))
    if f.startswith('nell_kneel') and 'line' not in f:
        return 'low'
    if f.startswith(('nell_reach_high', 'nell_offer')):
        return 'high'
    return None


def ease_poses(adventure):
    objs = {o['id']: o for o in adventure['objects']}
    views_of = {oid: v for v in adventure['views'] for oid in v['objects']}
    made = {}

    def tween(step, kind):
        name = EASE_LOW if kind == 'low' else EASE_HIGH
        if 'sprite_set' in step:
            return {'sprite_set': name, 'seconds': EASE_SECONDS}
        src = objs[step['object']]
        pid = f"{src['id']}_{name}"
        if pid not in made:
            sp = src['sprite']
            left = os.path.basename(sp['file']).endswith('_l.png') != bool(sp.get('flip'))
            o = json.loads(json.dumps(src))
            o['id'] = pid
            o['sprite'] = {**S(f'nell_{name}_r', pass_through=True), **{k: sp[k] for k in ('filter', 'layer') if k in sp}}
            if left:
                o['sprite']['flip'] = True
            o['sprite'].pop('talk_overlay', None)
            adventure['objects'].append(o)
            objs[pid] = o
            views_of[src['id']]['objects'].append(pid)
            made[pid] = o
        return {'object': pid, 'seconds': EASE_SECONDS}

    done = set()

    def ease(pose):
        # one pose dict can sit in several interactions (the snake's death, shared): eased once
        if pose.get('hide_player') is False or id(pose) in done:
            return 0
        done.add(id(pose))
        if 'steps' not in pose and 'sprite_set' in pose:
            pose['steps'] = [{k: pose.pop(k) for k in ('sprite_set', 'seconds', 'sound', 'effects', 'at_frame') if k in pose}]
        steps = pose.get('steps', [])
        kinds = [_ease_class(st, objs) for st in steps]
        if not any(k in ('low', 'high') for k in kinds):
            return 0
        down = 'game_over' in json.dumps(pose.get('then', []))
        out = []
        for i, (st, k) in enumerate(zip(steps, kinds)):
            prev = kinds[i - 1] if i else None
            if k in ('low', 'high') and prev != k and prev != 'ground':
                out.append(tween(st, k))
            out.append(st)
            nxt = kinds[i + 1] if i + 1 < len(steps) else None
            if k in ('low', 'high') and nxt != k and nxt != 'ground' and not (nxt is None and down) \
                    and not (k == 'high' and nxt == 'low'):   # a reach then a kneel: the crouch alone between them
                out.append(tween(st, k))
        # a thing in her fist for the kneel (HELD_PROP: the tube at the creek) is shown with the kneel, not the whole
        # pose: in the air at the kneel's hand while she is still on her way down it floated
        held = [x for x in pose.get('also', []) if x in HELD_PROP.values()]
        if held:
            pose['also'] = [x for x in pose['also'] if x not in held]
            if not pose['also']:
                del pose['also']
            first = next(i for i, k in enumerate(kinds) if k == 'low')
            steps[first]['effects'] = [*[SHOW(x) for x in held], *steps[first].get('effects', [])]
            last = len(out) - 1 - next(i for i, st in enumerate(reversed(out)) if st in steps and kinds[steps.index(st)] == 'low')
            if last + 1 < len(out) and out[last + 1] not in steps:      # the crouch on her way back up
                out[last + 1]['effects'] = [HIDE(x) for x in held]
            pose['then'] = [*[HIDE(x) for x in held], *pose.get('then', [])]
        pose['steps'] = out
        return 1

    n = 0

    def walk(x):
        nonlocal n
        if isinstance(x, dict):
            if x.get('type') == 'play_pose':
                n += ease(x)
            for v in list(x.values()):
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk([adventure['objects'], adventure['views'], adventure.get('events', []), adventure['setting'], adventure['items']])
    assert n >= 50, n
    return n


# first-room panel round 3 (the Player and the Designer): a click on a thing that lies on, or is part of, another thing
# answers as that thing does. The survival tin's lid, under the machete's blade, takes the machete while it lies there
# (its Hand said "Nothing left in it" with the first pickup across it), and the strip of the lane at the frame's foot,
# under the fallen tops, is cut by the machete like the tops (its Hand says "I'd have to cut my way through"). Each is
# the other thing's own finished interaction (its pose, its deed, its line), after the passes that stage it, behind a
# walk to that thing's spot from wherever she stands (`in_place` + `traverse.from_here`), so the pose is drawn where it
# was made. (source object, verb, item) -> (target object, its spot, extra condition)
FORWARD = {('machete_tin', 'hand', None): ('tin', MACHETE_SPOT, [{'type': 'object_visible', 'object': 'machete_tin'}]),
           ('lane_brush', 'use_item', 'machete'): ('crash_lane_tops', LANE_SPOT, [NF('lane_cut')])}


def forward_uses(adventure):
    objs = {o['id']: o for o in adventure['objects']}
    for (src, verb, item), (dst, (x, y, facing), cond) in FORWARD.items():
        # first-room round 4 (the Polish Lead: "after the chop she stands about a figure-width off where she chopped"):
        # the walk goes to the source's own spot as snapped onto the floor (snap_to_floors), which is where its pose
        # props are drawn; the raw spot (LANE_SPOT's y 636, off the floor's edge at 608) left her idle 28 units below
        # the chop's feet once the pose ended
        wt = objs[src].get('walk_to')
        if wt and (abs(wt['x'] - x) + abs(wt['y'] - y)) <= 40:
            x, y = wt['x'], wt['y']
        it = next(i for i in objs[src]['interactions'] if i['verb'] == verb and i.get('item') == item)
        copy = json.loads(json.dumps(it))
        copy['when'] = [*copy.get('when', []), *cond]
        copy['in_place'] = True
        copy['then'] = [TRAVERSE([(x, y)], from_here=True, facing=facing, then=copy['then'])]
        objs[dst]['interactions'].insert(0, copy)


def pose_mouths(adventure):
    """Her mouth on every pose she speaks from (polish round 1, Ground Rule 27): the talk_overlay blocks that
    build_pose_talk.py drew by code on each pose sheet, put on each sprite set and pose prop drawn from that sheet."""
    talk = json.load(open(os.path.join(SCN, 'scripts', 'pose_talk.json')))
    sheet = lambda sp: os.path.splitext(os.path.basename(sp.get('file', '')))[0]
    n = 0
    for st in adventure['character']['sprite_sets'].values():
        if sheet(st) in talk and 'talk_overlay' not in st:
            st['talk_overlay'] = talk[sheet(st)]
            n += 1
    for o in adventure['objects']:
        sp = o.get('sprite')
        if sp and sheet(sp) in talk and 'talk_overlay' not in sp:
            sp['talk_overlay'] = talk[sheet(sp)]
            n += 1
    assert n >= 40, n


def kneel_props_worn(adventure):
    """Polish round 9 (the Polish Lead: the scabbard blinked out on every kneel): the pose props that stand in for her
    kneeling or half crouched are drawn from their sheets with the scabbard baked in at her belt's back
    (build_machete.py KNEEL_PROPS, `<sheet>_worn.png`). Every one is played only after she has the machete: each is a
    deed done with something the machete cut (the tinder, the bamboo, the liana, the ocote, the leaves) or the
    machete's own stroke. After pose_mouths: the mouth overlays are read off the plain sheet, the same pixels."""
    n = 0
    for o in adventure['objects']:
        sp = o.get('sprite') or {}
        base, ext = os.path.splitext(sp.get('file', ''))
        if os.path.basename(base) in ('nell_kneel_r', 'nell_kneel_torch_r', 'nell_kneel_leaves_r', 'nell_kneel_ocote_r',
                                      'nell_kneel_ocote_lit_r', 'nell_kneel_lighter_r', 'nell_kneel_lighter_spark_r',
                                      'nell_crouch_r') and have(f'{base}_worn{ext}'):
            assert o['id'].startswith(('fire_pit_', 'creek_water_', 'lianas_', 'termite_nest_', 'driftwood_')), o['id']
            sp['file'] = f'{base}_worn{ext}'
            n += 1
    return n


if __name__ == '__main__':
    # one source for a posed thing's spot: its own walk_to must be the pose's (POSED once silently overrode it, which
    # undid a stand-spot fix; panel round 2, Builder)
    for oid, (_, (x, y, facing)) in POSED.items():
        wt = next(o for o in objects if o['id'] == oid)['walk_to']
        assert (wt['x'], wt['y'], wt.get('facing')) == (x, y, facing), f'{oid}: walk_to {wt} is not its pose spot'
    snap_to_floors(adventure)
    pose_props(adventure)
    item_lines(adventure)
    REACTED = react_pass(adventure)
    snake_warn_stage(adventure)
    ease_poses(adventure)
    forward_uses(adventure)
    pose_mouths(adventure)
    kneel_props_worn(adventure)
    pose_shift(adventure)
    food_flags(adventure)
    named_swap(adventure, 'tito', 'Don Tito', 'met_tito')
    check_score(adventure)
    # every object is in exactly one view, except the hero herself (character.object_id), who is in every walking one
    seen = {}
    for v in views:
        for oid in v['objects']:
            if oid != 'nell':
                assert oid not in seen, f'{oid} in {seen[oid]} and {v["id"]}'
                seen[oid] = v['id']
    missing = {o['id'] for o in adventure['objects']} - set(seen) - {'nell'}
    assert not missing, f'objects in no view: {missing}'
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice')))
    voice_catch_alls(adventure)
    write_json(adventure, OUT)
    # catch-all pools of under three lines (advkit.adventure.thin_pools): a note, not a failure (most items here are
    # one line said in a few places; the lighter and the machete, tried everywhere in the first room, have pools)
    print(f"catch-all pools under {kit.POOL_LINES} lines: {len(kit.thin_pools(adventure))}")
    chars = {}
    for rank, who, clip, text in VOICE_PLAN:
        chars[rank] = chars.get(rank, 0) + len(text)
    print(f"wrote {os.path.relpath(OUT)}: {len(views)} views, {len(objects)} objects, {len(items)} items; "
          f"voice plan by rank (characters): {chars}")
