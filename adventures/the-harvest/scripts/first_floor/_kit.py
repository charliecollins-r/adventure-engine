"""The helpers every first-floor module uses (tools/advkit/adventure.py)."""
import os, sys


def _tools():
    """The repo's tools/ folder: $ADVKIT_TOOLS (make.py sets it, so a copy of this folder elsewhere still builds), else
    the nearest tools/advkit above this file."""
    if os.environ.get('ADVKIT_TOOLS'):
        return os.environ['ADVKIT_TOOLS']
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return os.path.join(d, 'tools')
        d = os.path.dirname(d)
    raise SystemExit('tools/advkit not found: run inside the repo, or set ADVKIT_TOOLS to its tools/ folder')


sys.path.insert(0, _tools())
from advkit.adventure import *  # noqa: F401,F403  (M, I, obj, H, SEQ, light ... : tools/advkit/adventure.py)


# ── cut-outs of a painting: drawn at the painting's own size (backgrounds are 1376 px wide; the stage is 960) ──────
PAINTED = round(960 / 1376, 4)      # a sprite cut from a 1376-wide room painting sits on it pixel for pixel
LIT_BY_ITSELF = "none"              # sprite.filter for cut-outs and things that give off light: never darkened by the room


# ── floors: traced from each room's floor mask (scripts/build_floor_masks.py → scripts/floors.json; CLAUDE.md rule 16)
def FLOOR(view_id, variant=None):
    """walk_area {"floor": [...], "blocked": [...]} for a view (or one of its walk_area_variants), as
    scripts/build_floor_masks.py traced it from backgrounds/floor_masks/<view>.png. Never type a floor by hand: change
    the room's seeds, bounds or excludes there and re-run it."""
    import json
    with open(os.path.join(_SCN, 'scripts', 'floors.json')) as f:
        return json.load(f)[f'{view_id}@{variant}' if variant else view_id]


SOFT_STEPS = {"sounds": [f"audio/steps/soft_step_{i}.mp3" for i in range(1, 7)], "volume": 0.225}   # organic floors


# ── the deck's lighting: one place for "the whole deck goes red" ───────────────────────────────────────────────
HUNT_PULSE = light(0.5, 0.35, 0.8, [255, 30, 25], 1.1, 0.65, 0.13)   # after the Curator sighting: a slow red breath
ALARM_STROBE = light(0.5, 0.3, 0.75, [255, 30, 30], 2.2, 0.6, 0.2)    # after the override: the alarm's fast strobe


def deck_lighting(lighting, alarm=True, alarm_extra=()):
    """A first-floor room's lighting_variants, from its own ambient_lighting: the alarm strobe once the override sounds
    (alarm=False for a room the alarm never reaches; alarm_extra adds the room's own lights to it, e.g. red light from
    an opened vent), and the slow red pulse of the hunt between the Curator sighting and the override."""
    def plus(*extra):
        return {**lighting, "lights": [*lighting["lights"], *extra]}
    out = []
    if alarm:
        out.append({"when": [F("security_locks_overridden")], "lighting": plus(ALARM_STROBE, *alarm_extra)})
    out.append({"when": [F("curator_glimpsed"), NF("security_locks_overridden")], "lighting": plus(HUNT_PULSE)})
    return out


# ── voices recorded after the line was written ─────────────────────────────────────────────────────────────────
_SCN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


_advkit_sprite_file = sprite_file


def sprite_file(path, **kw):
    """advkit's sprite_file() rooted at the adventure folder: the frame size is read from the picture (width // columns,
    height // rows), never copied by hand. Same arguments as sprite() without the two sizes."""
    return _advkit_sprite_file(path, root=_SCN, **kw)


def sidecar(name):
    """A json an art script wrote next to its picture (scripts/<name>): where a cut-out sits, a line's ends, a wearable's
    anchors. Read at build time, so moving the art never means copying numbers by hand."""
    import json
    with open(os.path.join(_SCN, 'scripts', name)) as f:
        return json.load(f)


def VO(clip):
    """A line's clip, audio/voice/<clip>.mp3, once it is installed (scripts/install_voice_takes.py); None until then,
    so the line plays as a subtitle and picks up its voice on the next build."""
    path = f"audio/voice/{clip}.mp3"
    return path if os.path.exists(os.path.join(_SCN, path)) else None


def NARRATED(clip):
    """A death card's narrator clip as DIE() keywords: {"voice": ...} once audio/voice/<clip>.mp3 is installed, else {}.
    The cards are read by the game's own narrator (the pilot never reads his own epitaph; cues in
    voice_cues_upstairs.json, `_narrator`)."""
    v = VO(clip)
    return {"voice": v} if v else {}


def IDLE(name, label):
    """An idle-life loop scripts/build_idle_life.py cut from the room's painting (a ceiling light breathing or
    stuttering): a pass-through prop at the loop's place, with no interactions (the hotspot under it answers)."""
    d = sidecar('idle_life.json')[name]
    return prop(f"idle_{name}", label, d['x'], d['y'], d['sprite'], desc=f"{label}, part of the painting.")
