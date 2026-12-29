"""What every room's file uses: the game grid, Jory's sprite sets and poses, who speaks, staged moments, sounds."""

import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
SCN = os.path.dirname(SCRIPTS)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(SCRIPTS, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from advkit.adventure import *
from advkit import voice as voicekit, floors, walk

have = lambda rel: os.path.exists(os.path.join(SCN, rel))
VOICES = json.load(open(os.path.join(SCN, 'audio/voice/voices.json'), encoding='utf-8')) if have('audio/voice/voices.json') else {}
RETAKES = {r['new']: r['old'] for r in json.load(open(os.path.join(SCN, 'scripts/retakes.json'), encoding='utf-8'))}


def RETAKE(line):
    """A better line than the one on tape: said once it has its own take, the recorded one until then."""
    return line if line in VOICES else RETAKES[line]


MARKS = json.load(open(os.path.join(SCN, 'audio/voice/marks.json'), encoding='utf-8')) if have('audio/voice/marks.json') else {}
NAV_COLOR = 'rgba(100,150,255,0.30)'
PIXEL, SCALE = {'width': 480, 'height': 270}, 2.0


# ── places ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def G(x, y, *facing):
    """A game pixel (480x270) as 960x720 units, with a facing if one is given."""
    return (round(x * 2), round(y * 8 / 3), *facing)


def BOX(x0, y0, x1, y1):
    """A hotspot box, given as game pixels, as obj()'s x, y, w, h."""
    return round(x0 * 2), round(y0 * 8 / 3), round((x1 - x0) * 2), round((y1 - y0) * 8 / 3)


# ── sounds: a deed's sound by name; silent until make_audio.py has made it ───────────────────────────────────────────
_CUE, _SEQ = CUE, SEQ


def CUE(cue, **kw):
    """A shake is a jolt, not blood: its tint is the evening's dusk, never the engine's red pulse."""
    if cue == 'shake':
        kw.setdefault('color', [44, 28, 62])
    return _CUE(cue, **kw)


def SEQ(*beats, in_view=True, locked=False):
    """A locked moment can't be walked out of, so it is not tied to the room; an unlocked one is."""
    beats, kw = list(beats), dict(in_view=False if locked else in_view, locked=locked)
    for i in range(len(beats) - 2, -1, -1):  # a beat timed to the end of a pose or a walk starts when it ends, however slow the machine
        e = next((e for e in beats[i]['effects'] if e['type'] in ('play_pose', 'traverse') and not e.get('ends_with_line')), None)
        nxt = beats[i + 1]
        if not e or nxt.get('after_voice') or 'at_voice' in nxt:
            continue
        legs = _legs(e)
        over = round(sum(legs) - nxt.get('wait', 0), 3)
        if not -0.17 <= over <= 0.03:
            continue
        last = hung = json.loads(json.dumps(e))  # a copy: a climb is written once and used in many places
        while _next_leg(last):
            last = _next_leg(last)
        rest = [{k: v for k, v in nxt.items() if k != 'wait'}, *beats[i + 2 :]]
        last['then'] = [*last.get('then', []), _SEQ(*rest, **kw)]
        beats = [*beats[:i], {**beats[i], 'effects': [x for x in beats[i]['effects'] if x is not e] + [hung]}]  # its own deeds first
    return _SEQ(*beats, **kw)


def WHILE_SAID(set_, facing, *effects):
    """The beats of him standing in one of his sets for as long as a line in `effects` is up, and not a moment after a
    skip of it. For lines an event says: a pose's ends_with_line only hears a skip in what a click has started."""
    return [
        BEAT(SET_CHAR(sprite_set=set_, facing=facing), *effects),
        BEAT(SET_CHAR(sprite_set='idle'), after_voice=True, wait=0.4),
    ]


def _next_leg(e):
    """The pose or walk that follows on from this one, if one does."""
    return next((t for t in e.get('then', []) if t['type'] in ('play_pose', 'traverse')), None)


def _legs(e):
    """How long each pose or walk in a chain lasts."""
    here = sum(s['seconds'] for s in e['steps']) if e['type'] == 'play_pose' else e.get('seconds', 0)
    return [here, *(_legs(_next_leg(e)) if _next_leg(e) else [])]


_I = I


def I(verb, then, when=None, item=None, **kw):
    """One answer of a thing (advkit's I). A staged Hand is several effects where a line is one: lists in the list are laid flat."""
    then = [e for t in (then if isinstance(then, (list, tuple)) else [then]) for e in (t if isinstance(t, (list, tuple)) else [t])]
    return _I(verb, then, when, item=item, **kw)


_TRAVERSE = TRAVERSE


def heading(path):
    """The way a route runs, if it is one way all along: left, right, up or down."""
    ways = set()
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        dx, dy = x1 - x0, y1 - y0
        if dx or dy:
            ways.add(('right' if dx > 0 else 'left') if abs(dx) > abs(dy) * 0.75 else ('down' if dy > 0 else 'up'))
    return ways.pop() if len(ways) == 1 else None


def TRAVERSE(path, seconds=None, sprite_set=None, **kw):
    """advkit's, told which way he is going: with nothing said, the player draws a route's first frame facing the way he will
    face at its end, and he flicks round for a frame at every way out."""
    way = heading([tuple(p[:2]) for p in path])
    if (
        way in (('left', 'right') if sprite_set not in (None, 'walk') else ('left', 'right', 'up', 'down'))
        and 'route_facing' not in kw
        and not kw.get('from_here')
    ):
        kw['route_facing'] = way
    return _TRAVERSE(path, seconds, sprite_set, **kw)


_DIE = DIE


def DIE(title, reason, **kw):
    """A death with its own lit picture behind the card (backgrounds/death_<title>.webp, build_props.py)."""
    slug = ''.join(c if c.isalnum() else ' ' for c in title.lower().replace("'", '')).split()
    f = f"backgrounds/death_{'_'.join(slug)}.webp"
    if have(f):
        kw.setdefault('image', f)
    return _DIE(title, reason, **kw)


USED_SFX = set()


def SFX(*names):
    USED_SFX.update(names)
    return [SOUND(f'audio/sfx/{n}.mp3') for n in names if have(f'audio/sfx/{n}.mp3')]


def snd(name):
    USED_SFX.add(name)
    return f'audio/sfx/{name}.mp3' if have(f'audio/sfx/{name}.mp3') else None


# ── words ────────────────────────────────────────────────────────────────────────────────────────────────────────────
TOCK, WITCH, TROLL, WOLF, GHOST, MAGPIE, GOOSE = 'Tock', 'Mother Nettlebone', 'Mossback', 'Grisle', 'Absalom', 'Glint', 'Honoria'


def SAY(text, lock=False, **kw):
    """Jory, to us."""
    return M(text, **({'lock_input': True} if lock else {}), **kw)


def BY(who, text, lock=False, **kw):
    return M(text, speaker=who, **({'lock_input': True} if lock else {}), **kw)


def TALK(*lines, deeds=(), lock=False, gap=0.35, in_view=True):
    """Lines in turn, each once the one before has been said; every deed (flags, items) lands in the first beat, so a talk
    walked out of drops only words."""
    flat = [l for l in lines if l]
    if lock:
        for l in [m for l in flat for m in (l if isinstance(l, tuple) else [l])]:
            if l.get('type') == 'message':
                l['lock_input'] = True
    each = [l if isinstance(l, tuple) else (l,) for l in flat]  # (a turn of his head, the line)
    beats = [BEAT(*deeds, *each[0])] + [BEAT(*l, after_voice=True, wait=gap) for l in each[1:]]
    return SEQ(*beats, in_view=in_view, locked=lock)


def ADVANCE(id_, *steps):
    """Something said differently each time it is asked: the steps in turn, the last one kept."""
    out = steps[-1] if isinstance(steps[-1], list) else [steps[-1]]
    for i in range(len(steps) - 2, -1, -1):
        s = steps[i] if isinstance(steps[i], list) else [steps[i]]
        out = [IF([NF(f'{id_}_{i + 1}')], [SF(f'{id_}_{i + 1}'), *s], out)]
    return out


def mark(clip_text, word, default):
    """Seconds into a recorded line at which a word lands (audio/voice/marks.json), else a default."""
    return MARKS.get(clip_text, {}).get(word, default)


# ── Jory ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
J = json.load(open(os.path.join(SCN, 'sprites/jory.json'), encoding='utf-8'))


def _set(k):
    s = J[k]
    keep = ('file', 'columns', 'rows', 'frame_rate', 'frame_width', 'frame_height', 'directions', 'loop', 'talk_overlay')
    d = {q: s[q] for q in keep if q in s}
    d['scale'] = SCALE
    d.setdefault('frame_rate', 0)
    return d


SETS = {k: _set(k) for k in J}
PACE = walk.numbers(J['walk']['stride_px'] * SCALE, columns=4, seconds_across=8.4)
SETS['walk'].update(frame_rate=PACE['frame_rate'], walk_stride=J['walk']['stride_px'] * SCALE)
SETS['topple'].update(loop=False)
for k in ('flat', 'stiff', 'fall', 'topple', 'dangle_in', 'asleep', 'rub_eyes', 'thorns'):
    SETS[k]['shadow'] = False
for k in ('sit_down', 'sit_tooth'):  # one shadow under all of him: his hand, his seat and his heels
    SETS[k]['shadow'] = {'width': 104, 'height': 12, 'offset_x': -8, 'offset_y': -8, 'color': 'rgba(30,24,60,0.75)', 'opacity': 0.7}
SETS['wind_key'].update(frame_rate=3)
SETS['mantel'].update(frame_rate=1.7, loop=False)  # up goes one hand, then both


def reach(set_, frame=0):
    """How far ahead of his feet and how high the reaching hand is, in 960x720 units."""
    h = J[set_]['hand'][frame]
    return h[0] * 2, h[1] * 8 / 3


def SPOT(set_, x, y, facing, frame=0, floor_y=None):
    """Where he stands so the hand of `set_` lands on game pixel (x, y). floor_y: the row his feet must keep to instead."""
    ax, ay = J[set_]['hand'][frame]
    return G(x - ax if facing == 'right' else x + ax, floor_y or y + ay, facing)


GATHER, POUR = ('gather' if 'gather' in J else 'scatter'), ('pour' if 'pour' in J else 'scatter')


def STEP(set_, seconds, *deeds, sound=None, at_frame=None):
    assert set_ in J, f'no set {set_}: its deeds would be dropped in silence'
    st = {'sprite_set': set_, 'seconds': seconds}
    if sound and snd(sound):
        st['sound'] = snd(sound)
    if deeds:
        st['effects'] = list(deeds)
    if at_frame is not None:
        st['at_frame'] = at_frame
    return st


def POSE(*steps, facing=None, then=(), holds=False):
    """A deed on his own body, where he stands: STEP()s, then `then`. holds: it only lasts as long as the line said over it."""
    e = {'type': 'play_pose', 'steps': list(steps)}
    if facing:
        e['facing'] = facing
    if holds:
        e['ends_with_line'] = True
    if then:
        e['then'] = list(then)
    return e


def SHOWS(set_, line, spare=1.2, **say):
    """He turns to us with the thing in his hand for as long as he is talking about it."""
    return [POSE(STEP(set_, clip_seconds(line, spare)), facing='down', holds=True), SAY(line, **say)]


def drawn(name, else_=None):
    """A sheet or one of his sets by name if it has been drawn, else a stand-in."""
    return name if name in J or have(f'sprites/{name}.json') else else_


def clip_seconds(text, spare=0.0):
    """How long a recorded line is (its own clip's frames), else its reading time."""
    from advkit import audio

    f = VOICES.get(text)
    return round((audio.mp3_seconds(os.path.join(SCN, f)) if f and have(f) else max(1.6, len(text.split()) / 2.8 + 0.6)) + spare, 2)


def TAKE(set_, facing, *deeds, seconds=1.0, sound=None, then=()):
    """The hand goes out (a beat), then the thing is in it."""
    return POSE(STEP(set_, 0.35), STEP(set_, max(0.4, seconds - 0.35), *deeds, sound=sound), facing=facing, then=then)


FACE_US = SET_CHAR(facing='down')


def WALK(path, seconds, **kw):
    return TRAVERSE([G(*p) for p in path], seconds, 'walk', **kw)


# ── things ───────────────────────────────────────────────────────────────────────────────────────────────────────────
MOUTHS = json.load(open(os.path.join(SCN, 'sprites/mouths.json'), encoding='utf-8'))


def REACH(facing, *then, set_='offer', seconds=0.9, sound=None, whole=False):
    """A hand held out to somebody, and what he says of it said while it is out: held to the end of his first sentence,
    and then he turns to us for the rest. Anything that isn't words, a reaction or a sound still waits for the hand."""
    flat = [e for t in then for e in (t if isinstance(t, list) else [t])]
    line = next((e for e in flat if e['type'] == 'message' and 'speaker' not in e), None)
    if not line or any(e['type'] not in ('message', 'play_animation', 'play_sound') for e in flat):
        return POSE(STEP(set_, seconds, sound=sound), facing=facing, then=[*then])
    text = line['text']
    ends = [text.find(m, 12) for m in ('. ', '! ', '? ')]
    first = min((e for e in ends if e > 0), default=len(text))
    said = clip_seconds(text, 0.3)
    held = said if whole or first > 0.8 * len(text) else said * first / len(text) + 0.25
    return [POSE(STEP(set_, round(max(seconds, held), 2), sound=sound), facing=facing, holds=True), *flat]


def spr(name, **kw):
    kw.setdefault('pass_through', True)
    b, at = None, None
    side = json.load(open(os.path.join(SCN, f'sprites/{name}.json'), encoding='utf-8'))
    if name in MOUTHS and 'speaker' in kw:
        kw['talk_overlay'] = MOUTHS[name]
    if side.get('anchor'):
        return sheet(f'sprites/{name}.png', root=SCN, at=True, **kw)
    return sheet(f'sprites/{name}.png', root=SCN, **kw), None


def HE_IS_HOME(where):
    """The Tick set down beside his sister, and the player out of the tower again before the winding: every room says so."""
    return [
        H(f"{where}, and the key in the clock.", [F('tick_home')], nudge="They're side by side in there. All it wants is winding."),
        H(f"{where}, and up the ladder. Glint has the key.", [F('tick_home'), NHAS('winding_key')], nudge="Tick, tock, and no key. Up. In a beak."),
    ]


def still(id_, name, sheet_, at=None, visible=True, frame=None, layer=None, shadow=None, **kw):
    """A drawn thing with no clicks of its own."""
    extra = {k: kw.pop(k) for k in ('visible_with', 'visible_when', 'line') if k in kw}
    if frame is not None:
        kw['frame_when'] = [{'when': [], 'frame': frame}]
    b, a = spr(sheet_, **kw)
    x, y = (a['x'], a['y']) if at is None else G(*at)
    if layer:
        extra['layer'] = layer
    if shadow:
        extra['shadow'] = shadow
    return prop(id_, name, x, y, b, visible=visible, **extra)


def who(id_, name, desc, at, sheet_, acts, size=(60, 160), sprite_kw=None, **kw):
    """Someone (or something) drawn who answers clicks."""
    b, _ = spr(sheet_, pass_through=False, **(sprite_kw or {}))
    x, y = G(*at)
    stand = kw.get('walk_to')
    if size[1] >= 90 and isinstance(stand, tuple) and len(stand) > 2 and not any(a['verb'] == 'move' for a in acts):
        acts = [*acts, I('move', [SET_CHAR(facing=stand[2])])]  # a walk to somebody ends before them, not at the nearest floor behind them
    return obj(id_, name, desc, x, y, *size, acts, sprite=b, **kw)


SHADOW = lambda w=56: {'width': w, 'height': 9, 'color': 'rgba(30,24,60,0.7)', 'opacity': 0.55, 'offset_y': -3}


def talk_sheet(name, rows=3):
    return {'file': f'sprites/{name}_talk.png', 'rows': rows}


def RE(text, frames=(1, 0, 1), fps=4):
    """A catch-all somebody answers with their own frames as it is said."""
    return {'text': text, 'react': {'frames': list(frames), 'fps': fps}}


def way_out(id_, name, look, box, stand, steps, to, at, seconds=0.7, before=(), extra=(), arrow=None, view_kw=None, shut=(), **kw):
    """One way to leave a room, everywhere: Move or Hand walks him to its edge and out; Look says where it goes. `shut`:
    interactions that answer first."""
    go = [
        TRAVERSE(
            [G(*p) for p in steps],
            seconds,
            'walk',
            facing=heading([G(*p)[:2] for p in steps[:2]]) or heading([G(*p)[:2] for p in steps[1:3]]) or stand[2],
            fade_out=0.35,
            hide_at_end=True,
            then=[*before, VIEW(to, at=G(*at)[:2], **(view_kw or {})), *extra],
        )
    ]
    acts = [
        *shut,
        I('look', SAY(look)),
        I('move', go),
        I('hand', go),
        I('talk', SAY(kw.pop('talk', "It's a way out. It leads; I follow. We don't chat."))),
    ]
    if arrow:
        kw['exit_arrow'] = arrow
    return obj(id_, name, look, *BOX(*box), acts, color=NAV_COLOR, walk_to=G(*stand), look_range=False, **kw)


def RUN(id_, start, path, seconds, facing=None, **kw):
    """Put a thing at `start`, show it and send it along `path` (game pixels), so the same run can play again."""
    return [MOVE_OBJ(id_, [G(*start)[:2]], 0, facing=facing), SHOW(id_), MOVE_OBJ(id_, [G(*p)[:2] for p in path], seconds, facing=facing, **kw)]


# how often each creature moves, in frames of its own slow idle
IDLE_SEQ = {
    'crow': [0] * 17 + [1, 1, 1, 0, 1, 0],
    'pigeon': [0] * 9 + [1, 0, 1, 0],
    'sparrow': [0] * 6 + [1, 0, 1, 0, 0, 1],
    'rabbit': [0] * 21 + [1, 0, 1, 0, 1],
    'squirrel': [0] * 11 + [1, 0, 1, 0, 1, 0],
    'frog': [0] * 14 + [1, 1, 0],
    'hedgehog': [0] * 16 + [1, 1, 0, 1, 1],
    'mouse': [0] * 8 + [1, 0, 1, 0, 1],
}


def SCOUR(line, given=False, **say):
    """The pan taken down to its own bright iron. given: the bright one comes from the combination itself."""
    return [
        POSE(
            STEP('scour', 2.0, REM('skillet'), sound='scour'),
            STEP('scour_bright', 1.6, *([] if given else [ADD('skillet_bright')]), SCORE('skillet', 3), sound='scour'),
            facing='right',
            then=SHOWS('show_pan', line, **say),
        )
    ]
