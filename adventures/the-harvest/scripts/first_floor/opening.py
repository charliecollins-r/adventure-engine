"""The Harvest's opening: the source of truth for the spacewalk and the panel (views intro_spacewalk and
intro_panel_closeup, objects sw_* and pn_*), the abduction cutscene, setting.prologue, the tutorial, setting.wake (the
wake-up after the cutscene's dark), the first phase's opening line, the pilot's eva sprite sets and the flag it declares.
A module like the rooms: it never reads adventure.json; build_first_floor.py assembles it with the rest of the first floor
(python3 scripts/make.py first_floor, or adventure).

The opening, about 80 seconds (design: the "First Impression" doc), after a narrated lead-in of about 25 s (LEAD_IN,
setting.intro_scenes, at the end of this file: Earth at night, the Outrider at LUMEN-7, a few stars going out, down to
his helmet and a cut into the spacewalk's first frame):
  1+2. The spacewalk (view intro_spacewalk, the prologue), playable from the first frame: it fades up close on his helmet
     and the camera eases out to the whole picture (view enter_camera) while Relay Control asks for eyes on the
     satellite (R1-R3, Relay Control, an android dispatcher); the pilot answers (P0, P1). The spacewalk itself is play, not a cinematic, so the pilot never changes renderer. The tutorial teaches the verbs here: right-click, MOVE to drift, HAND the panel (P3).
  3. The panel (view intro_panel_closeup): LOOK or HAND inside. The boards are gone (P4); Relay answers (C2).
  4. The cutscene "abduction" (setting.cutscenes): the stars go out (P5, C3), the harvest (P6), then "Outrider,
     respond" under the cataloguing, the pods and the dark (C4, fainter each time). Then the wake-up in the Stasis Hold.

Voices: the pilot is the Brian voice (the same voice as in the rooms) with a helmet-mic filter on lines he says
to Control (message style "comms"); Relay Control is the Emily voice through the radio filter (style "radio").
Audio lives in intro/audio/v2/ (mastered by master_intro_audio.py).
"""
import json, os
from PIL import Image

from ._kit import _SCN   # the adventure folder: every file is looked up there, whatever the working directory


def _at(path):
    return os.path.join(_SCN, path)

A = 'intro/audio/v2/'
SPACE = 'intro_spacewalk'
PANEL = 'intro_panel_closeup'

# Relay Control is an android dispatcher: polite, literal, deadpan, and a little proud of its own diligence. The opening is
# an ordinary shift (his radio, a bit of banter, a silent relay to fix); the only seeds are ones that sound like routine:
# LUMEN-7's nine days of silence, and the android's star count, which pays off when the stars go out.
# Relay's lines are r1-r6 (intro/audio/v2/r*.mp3, a new android voice); the pilot's new reply is p0. Each is voiced as
# soon as its clip exists (rebuild: make.py first_floor); until then it plays as a subtitle, with the radio squelch.
R1 = "Outrider, this is Relay Control. Your music is on the open channel. Again."
P0 = "\u201cThat's not noise, Relay. That's morale.\u201d"
R2 = "Noted. Morale is a maintenance item. LUMEN-7 has been silent for nine days. Please make it stop being silent."
P1 = "\u201cEyes on it. Big, expensive, and not talking. Heading for the access panel.\u201d"
R3 = "For your log: star-field reference is nominal. Four thousand, one hundred and twelve stars. I counted them. You are welcome."
P3 = "\u201cPanel's open. ...Huh.\u201d"
P4 = "\u201cControl, the boards are gone. All of them. Nothing's unplugged, nothing's burnt. It's like they just\u2026 evaporated.\u201d"
# Relay's answer to the missing boards is the old Control line (owner: the android's "Recounting" was long and flat; this one is urgent)
C2 = "Say again? Missing? ...Okay. Don't touch anything. I'm pulling up long-range... and long-range is acting up. Great."
P5 = "\u201cControl. The stars.\u201d"
# the harvester's reveal: the old Control line (owner: the android's "Size: large. Distance: zero." fell flat)
C3 = "Outrider, long-range is showing something. It's big. It's right on top of y\u2014"
P6 = "\u201cControl, something's pulling me in, I can't\u2014\u201d"
# the fading calls under the cataloguing and the dark: the old, urgent Control line (owner: "Logging it" was weak)
C4 = "Outrider, respond. Outrider, come back."
SQUELCH = 'intro/audio/radio_squelch.mp3'   # the "chhh" of an incoming transmission (scripts/make_radio_rock.py)




def cline(text, lid, style=None, static=None, pause=0.4):
    """A cutscene line, voiced when its clip exists."""
    ln = {'text': text, 'pause': pause}
    if os.path.exists(_at(A + lid + '.mp3')): ln['voice'] = A + lid + '.mp3'
    if style: ln['style'] = style
    if static is not None: ln['static'] = static
    return ln


SUN = {'x': 0.97, 'y': 0.04, 'radius': 0.22, 'color': [255, 214, 160], 'alpha': 0.3, 'pulse_speed': 0.15, 'pulse_amount': 0.3, 'phase': 0}
START = [330, 450]          # where the pilot floats: the same in the cold open and the playable view
HELMET = [START[0] + 4, START[1] - 118]   # his helmet in the cold open (the float sprite is ~142 tall at EVA_SCALE): the first shot's centre
TETHER_AT = [536, 384]     # his safety tether's hardpoint: the lower-left corner of LUMEN-7's gold body (960x720)
TETHER = {'color': [225, 205, 150], 'width': 2}
def tether_fx(sprite_index, waist, sag=40, **extra):
    """The tether in a cinematic shot: a rope effect from the hardpoint to a sprite's waist (offset in sprite pixels from its feet)."""
    return {'type': 'rope', 'from': TETHER_AT, 'to_sprite': sprite_index, 'offset': [0, -waist], 'sag': sag, **TETHER, **extra}
PANEL_SPOT = [555, 488]     # where he works the panel: beside the service door on LUMEN-7's gold body (owner: Hand floats him there, not left of the box), and where the stars scene finds him
EVA_SCALE = 0.2    # the v3 float sheet (709 px cells): about the same height on screen as the old drift art
# Perspective on the spacewalk (walk_area.depth_scale along a line): drifting toward LUMEN-7 (right and up) he gets
# smaller, down to ~0.74x by the satellite and the docked Outrider (half the height of its gold body; they are at the same depth); toward the left of the
# picture, nearer the camera, he grows to 1.035x; at his start spot he is ~0.92x. He can float almost anywhere in the picture.
DEPTH = {'far_at': [500, 480], 'near_at': [230, 470], 'far': 0.72, 'near': 1.035}   # by the panel ~0.74x: half the height of LUMEN-7's gold body (owner); the satellite and the docked Outrider are at the same, far depth


def depth_at(pt):
    (fx, fy), (nx, ny) = DEPTH['far_at'], DEPTH['near_at']
    dx, dy = nx - fx, ny - fy
    k = ((pt[0] - fx) * dx + (pt[1] - fy) * dy) / (dx * dx + dy * dy)
    return DEPTH['far'] + max(0.0, min(1.0, k)) * (DEPTH['near'] - DEPTH['far'])


PANEL_SCALE = round(EVA_SCALE * depth_at(PANEL_SPOT), 4)   # his size at the panel, where the cutscene picks him up
HELMET = [START[0] + 4, round(START[1] - 118 * depth_at(START))]   # his helmet at his start size: the opening shot's centre
# the drifting pilot (drill on his belt): the spacewalk, the cold open's last frame and the stars scene
def _cell(path, columns):
    """(frame_width, frame_height) of a built sheet, so a rebuild of the art can't leave stale sizes here."""
    w, h = Image.open(_at(path)).size
    return w // columns, h
# the pilot floating (scripts/build_eva_v3.py, the owner's v3 sheets): two near-identical poses, a slow breathing loop.
# There's no swimming in orbit, so the same loop plays while he drifts to where you click.
DRIFT = {'file': 'intro/sprites/eva_float_v3.png', 'frame_width': _cell('intro/sprites/eva_float_v3.png', 2)[0], 'frame_height': _cell('intro/sprites/eva_float_v3.png', 2)[1], 'columns': 2, 'frame_rate': 0}
# cutscene poses (scripts/build_eva_v3.py): 0 drilling, 1 alarm, 2 taken, 3 limp. 0.6 = the old eva.png's size on screen
EVA = {'file': 'intro/sprites/eva_cutscene_v3.png', 'frame_width': _cell('intro/sprites/eva_cutscene_v3.png', 4)[0], 'frame_height': _cell('intro/sprites/eva_cutscene_v3.png', 4)[1], 'columns': 4, 'frame_rate': 0}
# Where his mouth is in each frame (frame pixels, the middle of the closed mouth, measured on the sheets): it opens
# with his spoken lines (the quoted ones; his thoughts don't move it). See ADVENTURE_SCHEMA "mouth".
MOUTH_FLOAT = {'points': [[200, 139], [182, 139]], 'width': 24}
MOUTH_TUNE = {'points': [[276, 217]], 'width': 34}
MOUTH_RAIL = {'points': [[185, 136], [196, 135], [181, 133], [227, 151]], 'width': 22}
MOUTH_TURN = {'points': [[181, 138], [195, 137], [182, 141], [191, 135]], 'width': 24}
MOUTH_CUTSCENE = {'points': [[235, 153], [229, 132], [215, 170], [249, 157]], 'width': 22}
DRIFT['mouth'] = MOUTH_FLOAT
EVA['mouth'] = MOUTH_CUTSCENE
EVA_K = 419 / EVA['frame_height']
# The ship's approach (the stars shot and the shadow shot) keeps the camera all but still (owner, Dec 5 2026: the old
# push-in panned 115 units right at zoom 1.14, past the painting's edge, and showed a black band on the right halfway
# through). Every camera here stays inside the picture: at zoom z a pan may reach 480*(1-1/z) across and 360*(1-1/z)
# up or down (the player clamps any that don't, introTimeline.coverCamera).
STARS_END = {'zoom': 1.04, 'x': 10, 'y': 8}   # where the stars shot's slow push ends and the shadow shot starts
SHADOW_END = {'zoom': 1.055, 'x': 10, 'y': 8}   # the shadow shot barely creeps in; the beam shot starts on this exact frame
BEAM_END = {'zoom': 1.14, 'x': 0, 'y': -40}   # the beam shot's push up the beam, where the title starts


def msg(text, voice=None, style=None, static=None, lock=False):
    m = {'type': 'message', 'text': text}
    if lock: m['lock_input'] = True       # the player must hear this one: clicks are ignored while it plays
    if voice and os.path.exists(_at(A + voice + '.mp3')): m['voice'] = A + voice + '.mp3'
    if style: m['style'] = style
    if static is not None: m['static'] = static
    return m


def radio(text, lid, static=0.2, lock=False):
    """An incoming transmission from Relay: the squelch, then the line."""
    return [{'type': 'play_sound', 'sound': SQUELCH}, msg(text, lid, 'radio', static, lock)]


def beat(*effects, wait=None, after_voice=False):
    """One beat of a `sequence` (advkit.adventure.BEAT): after_voice waits for the previous beat's voiced line to end
    (its reading time while it isn't recorded), then `wait` more seconds. No clip lengths are measured here, so a
    re-recorded or re-mastered take re-times the opening by itself."""
    b = {}
    if wait:
        b['wait'] = round(wait, 2)
    if after_voice:
        b['after_voice'] = True
    b['effects'] = [x for e in effects for x in (e if isinstance(e, list) else [e])]
    return b


def seq(*beats):
    """A `sequence` effect that follows the player (no in_view): the opening's beats must finish wherever he is."""
    return {'type': 'sequence', 'in_view': False, 'beats': list(beats)}


def obj(oid, name, desc, pos, size, interactions, **extra):
    o = {'id': oid, 'name': name, 'description': desc, 'position': {'x': pos[0], 'y': pos[1]},
         'size': {'width': size[0], 'height': size[1]}, 'visual': {'color': 'transparent', 'label': name},
         'initial_state': 'default', 'interactions': interactions}
    o.update(extra)
    return o


# Every line the player can hear in the opening, by id. The clip for a line is intro/audio/v2/voice/<id>.mp3 (the pilot's
# Brian voice; the t* tips are still Silas takes); a line is wired to its clip as soon as the file exists, so rebuild (make.py first_floor) after adding clips.
# s* = the pilot: his thoughts in the first person, or “quoted” words he says out loud; w01 = waking up; t* = the tutorial tips.
VOICE_DIR = A + 'voice/'
LINES = {
    # the spacewalk
    's01': "LUMEN-7. A relay the size of a delivery van, wrapped in gold foil. Nine days of silence, and not a scratch on her. The service panel's on this side.",
    's02': "\u201cAnybody home?\u201d \u2026It's a satellite. What did I expect?",
    's03': "The Outrider. My ship. Small, old, and paid for.",
    's03b': "Dana's photo is still taped over the nav screen. Home by the weekend, I told her.",
    's04': "The airlock's right there. But the job's not done.",
    's05': "\u201cBack soon,\u201d I tell her. Ships like to hear it.",
    's06': "The main dish. Still pointed at Earth. Still saying nothing.",
    's07': "Hands off the dish. Control would never let me hear the end of it.",
    's08': "\u201cTesting.\u201d Somewhere, probably, nobody hears it.",
    's09': "Solar wings, clean and soaking up the sun. The power's fine. That makes the silence worse.",
    's10': "Not a mark on these cells. Not a smudge. Nobody's been out here but me.",
    's11': "Nothing to say to a solar panel. I've tried.",
    's12': "Home. All of it, every city light still on. Every time. You'd think I'd get used to it.",
    's12b': "Somewhere down there, Dana's telling the cat I'll be late again.",
    's13': "It's a long way down. I'll admire it from here.",
    's14': "I say hello to Earth. It doesn't answer. Best conversation I've had all week.",
    # the panel
    's15': "\u201cControl, you're going to want to see this.\u201d",
    's16': "Rows of empty sockets. Not a scratch on them. The boards didn't come out\u2026 they just stopped being here.",
    's17': "The panel door. The latches weren't forced. Somebody had the key. Or didn't need one.",
    's18': "Not a speck of grit in the hinges. Like somebody oiled them yesterday.",
    's19': "Nothing to say to a door. Not out loud, anyway.",
    's20': "A handrail, bolted under the panel. Something to grab if things go wrong.",
    's21': "Solid. If anything out here goes wrong, that's what I grab first.",
    's22': "I thank the handrail. Most reliable thing up here.",
    's23': "Earth, over my shoulder. Still there. Good.",
    's24': "Earth's a long way past my glove. Back to the panel.",
    's25': "\u201cHold on down there. Won't be long.\u201d",
    # open space around LUMEN-7 and the panel (sw_space, pn_space: so a click on the stars always answers)
    's26': "Stars. Billions of them, and not one is going to fix this relay.",
    's27': "I grab a fistful of nothing. Space is generous like that.",
    's28': "I hum along with the radio. Morale.",
    's29': "Panel, rivets, and my own breath on the visor.",
    's30': "Nothing out there but vacuum, and I'm keeping my glove out of it.",
    's31': "Just my own breathing, loud in the helmet.",
    # the wake-up line (replaces the narrator's "Your eyes open..." once w01.mp3 exists)
    # (owner: the long room description was for when there was no opening; now just a groggy line, said out loud)
    'w01': "\u201cNnngh\u2026 wha\u2026? \u2026Why am I wet?\u201d",
    # tutorial tips (t01-t04 on the spacewalk; t05-t07 only for players who skipped it; t08-t10 in the Stasis Hold)
    't01': 'Your cursor is your eyes and hands. Right-click to change what it does: Look (the eye), Move (the feet), Hand and Talk.',
    't02': "With Move (the feet), click open space to drift there. LUMEN-7's service panel is on the gold body.",
    't03': 'Hand works things. Use it on the gold body to open the service panel.',
    't04': 'Look (the eye) is always safe. Look inside the panel.',
    't05': 'Your cursor is your eyes and hands. Right-click to change what it does: Look (the eye), Move (the feet), Hand and Talk.',
    't06': 'With the Move cursor (the feet), click the floor to walk there.',
    't07': 'Switch to Look (the eye) and click something to examine it. Looking is always safe.',
    't08': 'Hand picks things up and works them. Try the specimen tag hanging from your pod.',
    't09': 'What you carry is in Items, under the picture. Click an item, then click something in the room to use it there. Click one item and then another to combine them.',
    't10': "Stuck? The ? button at the bottom right gives a hint for the room you're in. Good luck.",
}
COMMS = {'s15'}   # said out loud to Control: the helmet-mic filter


def voice_of(lid):
    f = VOICE_DIR + lid + '.mp3'
    return f if os.path.exists(_at(f)) else None


def line(lid):
    m = {'type': 'message', 'text': LINES[lid]}
    if voice_of(lid): m['voice'] = voice_of(lid)
    if lid in COMMS: m['style'] = 'comms'
    return m


def say(verb, lid, **extra):
    return {'verb': verb, 'then': [line(lid)], **extra}


def say_then(verb, lid, then_lid, **extra):
    """Two lines on one click: the second waits for the first one's voice (a sequence that stays in the view)."""
    return {'verb': verb, 'then': [{'type': 'sequence', 'in_view': True,
                                    'beats': [beat(line(lid)), beat(line(then_lid), after_voice=True, wait=0.3)]}], **extra}


def tip(lid, done_when, **extra):
    t = {'text': LINES[lid], 'done_when': done_when, **extra}
    if voice_of(lid): t['voice'] = voice_of(lid)
    return t


# ── 4. The abduction ──────────────────────────────────────────────────────────
# Its last scene is the dark: the pod crashes CRASH_AT s in, the scene holds AFTER_CRASH s more, then the wake-up
# (setting.wake, below) holds WAKE_BLACK s of black before his eyes start to open.
CRASH_AT = 2.6
AFTER_CRASH = 1.2
WAKE_BLACK = 0.4
LOOK_UP = 7.0   # seconds into the stars shot: he looks up (the edge comes across from 3.4 s, the rumble from 4.5 s; his line ~12.4 s)
ABDUCTION = [
    {   # the stars go out, seen from where he is: the same orbit picture as the spacewalk, the pilot at the panel
        'background': 'intro/backgrounds/intro_orbit.webp',
        'loop': A + 'breath_loop.mp3',
        'sound': A + 'stars_out.mp3',
        'sounds': [{'file': 'intro/audio/rumble.mp3', 'volume': 0.85, 'delay': 4.5},   # felt as the edge comes across
                   # and under it a deep bass rumble that builds from the first second to the cut (owner: more bass)
                   {'file': 'intro/audio/rumble_deep.mp3', 'volume': 1.0, 'delay': 1.0}],
        # his radio song keeps going, then crackles out into static as the stars die
        'music': 'intro/audio/radio_rock_out.mp3', 'music_loop': False, 'music_volume': 0.3,
        # a very slow, small push as the stars die (ends where the next shot starts, so the cut doesn't jump)
        'camera': {'from': {'zoom': 1}, 'to': STARS_END, 'seconds': 14},
        'sprites': [
            # the harvester's leading edge slides across the sky from the right, swallowing the stars as it comes
            {'file': 'intro/sprites/harvester_edge.png', 'frame_width': 2000, 'frame_height': 512, 'columns': 1, 'frame_rate': 0, 'frames': [0],
             'scale': 0.6, 'at': [1700, 250], 'move': {'to': [430, 250], 'seconds': 9, 'delay': 3.4}},
            {**DRIFT, 'frames': [0], 'scale': PANEL_SCALE, 'at': PANEL_SPOT, 'bob': {'amount': 4, 'period': 4.5}, 'until_cue': 'line:1', 'fade': 0.01},
            {**DRIFT, 'frames': [1], 'scale': PANEL_SCALE, 'at': PANEL_SPOT, 'bob': {'amount': 4, 'period': 4.5}, 'cue': 'line:1', 'until': LOOK_UP - 2.4, 'fade': 0.01},
            # he looks up in alarm once the edge is rumbling over him and the stars are dying (LOOK_UP s in, under
            # Control's chatter), then says "Control. The stars." (the pose the next shot keeps; its feet sit 25 px higher)
            {**EVA, 'frames': [1], 'scale': PANEL_SCALE, 'at': [PANEL_SPOT[0], PANEL_SPOT[1] + 5], 'bob': {'amount': 4, 'period': 4}, 'delay': LOOK_UP, 'fade': 0.15}],
        'ambient_lighting': {'lights': [SUN]},
        'effects': [
            # something vast slides across the sky: the stars go out in a front from the right, the light dims behind it
            # (they start dying under "long-range is acting up", so Control's joke lands on the sky going dark)
            {'type': 'stars_out', 'area': [0, 0, 960, 330], 'count': 110, 'seconds': 7.5, 'delay': 3.6, 'from': 'right'},
            {'type': 'backdrop', 'image': 'intro/backgrounds/intro_orbit_starless.webp', 'from': 0, 'to': 1, 'seconds': 7, 'delay': 3.8},
            {'type': 'shade', 'color': [0, 0, 0], 'from': 0, 'to': 0.35, 'seconds': 8, 'delay': 4.2, 'direction': 'down', 'area': [0, 0, 960, 720]},
            {'type': 'shake', 'amount': 1.5, 'cue': 'line:1', 'until': 20},
            tether_fx(1, 320, sag=30), tether_fx(2, 320, sag=30), tether_fx(3, 345, sag=30)],
        'lines': [cline(C2, 'c2', 'radio', 0.35, 2.4), cline(P5, 'p5', pause=0.6)],   # C2 waits for his radio to scramble out (2.4 s)
        'hold': 13, 'tail': 0.6, 'fade_in': 0.6, 'transition': 'cut',
    },
    {   # the harvester: revealed out of the dark, enormous and green; Control is cut off
        'background': 'intro/backgrounds/intro_shadow.webp',
        'loop': A + 'breath_loop.mp3',
        'camera': {'from': STARS_END, 'to': SHADOW_END, 'seconds': 8},
        # the alarm pose where the stars shot left him: same spot, same height on screen (its feet sit 25 px higher in the cell)
        'sprites': [{**EVA, 'frames': [1], 'scale': PANEL_SCALE, 'at': [PANEL_SPOT[0], PANEL_SPOT[1] + 5], 'bob': {'amount': 4, 'period': 4}, 'rotate': 8}],
        'ambient_lighting': {'lights': [
            {'x': 0.47, 'y': 0.16, 'radius': 0.3, 'color': [70, 255, 190], 'alpha': 0.22, 'pulse_speed': 0.35, 'pulse_amount': 0.5, 'phase': 0},
            {'x': 0.22, 'y': 0.22, 'radius': 0.18, 'color': [70, 255, 190], 'alpha': 0.14, 'pulse_speed': 0.27, 'pulse_amount': 0.6, 'phase': 1.5},
            {'x': 0.78, 'y': 0.2, 'radius': 0.18, 'color': [70, 255, 190], 'alpha': 0.14, 'pulse_speed': 0.31, 'pulse_amount': 0.6, 'phase': 3.1}]},
        'effects': [
            {'type': 'shade', 'color': [0, 0, 0], 'from': 0.45, 'to': 0, 'seconds': 3, 'direction': 'none'},
            {'type': 'shake', 'amount': 2, 'delay': 0.5, 'until': 8},
            tether_fx(0, 345, sag=4)],   # pulled taut toward the ship
        'lines': [cline(C3, 'c3', 'radio', 0.65, 1.6)],
        'sounds': [{'file': 'intro/audio/sting_dread.mp3', 'volume': 0.65},
                   {'file': 'intro/audio/rumble_hold.mp3', 'volume': 1.0}],   # the rumble at full strength as it looms
        'music': 'intro/audio/music_dread.mp3', 'music_volume': 0.45,
        # "...right on top of y—": the beam shot cuts in on the cut-off word (the clip ends 0.3 s after it)
        'hold': 0, 'tail': 0, 'fade_in': 0.01, 'transition': 'cut',
    },
    {   # the harvest beam
        'background': 'intro/backgrounds/intro_taken.webp',
        'sound': A + 'harvest.mp3',
        'sounds': [{'file': 'intro/audio/rumble_hold.mp3', 'volume': 0.8}],
        'camera': {'from': SHADOW_END, 'to': BEAM_END, 'seconds': 9},
        # he starts exactly where the shadow shot left him (same pose, size, tilt and spot on screen: this shot's camera
        # starts on that shot's last frame), then the beam takes him: the "taken" pose, a slow tumble, up and away
        'sprites': [{**EVA, 'frame_rate': 0.5, 'frames': [1, 2, 2, 2, 2], 'loop': False, 'scale': PANEL_SCALE,
                     'at': [PANEL_SPOT[0], PANEL_SPOT[1] + 5], 'rotate': 8, 'spin': 22,
                     'move': {'to': [482, 110], 'scale': round(0.05 * EVA_K, 3), 'seconds': 8, 'delay': 0.6}}],
        'ambient_lighting': {'lights': [
            {'x': 0.5, 'y': 0.13, 'radius': 0.3, 'color': [230, 255, 170], 'alpha': 0.35, 'pulse_speed': 0.8, 'pulse_amount': 0.25, 'phase': 0},
            {'x': 0.53, 'y': 0.65, 'radius': 0.22, 'color': [230, 255, 170], 'alpha': 0.14, 'pulse_speed': 0.5, 'pulse_amount': 0.3, 'phase': 1}]},
        'effects': [
            {'type': 'particles', 'motion': 'rise', 'area': [360, 130, 260, 590], 'count': 60, 'size': 3, 'color': [240, 255, 200], 'alpha': 0.85, 'speed': 60},
            {'type': 'shake', 'amount': 3, 'delay': 0.5, 'until': 9}],
        'lines': [cline(P6, 'p6', pause=0.6)],
        'hold': 7.5, 'tail': 0.4, 'transition': 'flash',
    },
    {   # the title, straight out of the beam's white flash, over the beam's painting held dark (so the hinge into the
        # game keeps the abduction under it), with the rumble dying away beneath
        'title_card': 'The Harvest',
        'background': 'intro/backgrounds/intro_taken.webp',
        'camera': {'from': BEAM_END, 'to': {'zoom': 1.18, 'x': 0, 'y': -46}, 'seconds': 6},
        'effects': [{'type': 'shade', 'color': [0, 0, 0], 'from': 0.62, 'to': 0.86, 'seconds': 5, 'direction': 'none'}],
        'sound': 'intro/audio/title_hit.mp3',
        'sounds': [{'file': 'intro/audio/blast.mp3', 'volume': 0.5},   # a blast as the title lands (owner); 0.5: heard about -23 LUFS, in the effects' range
                   {'file': 'intro/audio/rumble_hold.mp3', 'volume': 0.3}],   # the beam's rumble, dying away under it
        'hold': 5, 'tail': 0.4, 'fade_in': 0.35,   # at full gold for about 5 s (was 7, but the old fade had it dark after 5 s)
    },
    {   # then 2.5 s of silent black before anything else (owner)
        'black': True, 'hold': 2.5, 'tail': 0, 'fade_in': 0.01,
    },
    {   # catalogued: Control calls into nothing
        'background': 'intro/backgrounds/intro_catalogue.webp',
        'sound': A + 'scan.mp3',
        'camera': {'from': {'zoom': 1.06, 'x': 10}, 'to': {'zoom': 1}, 'seconds': 9},
        'sprites': [
            {'file': 'intro/sprites/specimen_limp.png', 'frame_width': 626, 'frame_height': 112, 'columns': 2, 'frames': [0, 0, 1, 1], 'frame_rate': 1, 'scale': 0.36, 'at': [505, 438], 'rotate': -10},
            {'file': 'sprites/cataloguer_robot.png', 'frame_width': 339, 'frame_height': 562, 'columns': 4, 'frame_rate': 2, 'scale': 0.4, 'at': [840, 640]}],
        'ambient_lighting': {'lights': [
            {'x': 0.59, 'y': 0.17, 'radius': 0.2, 'color': [90, 255, 170], 'alpha': 0.22, 'pulse_speed': 0.4, 'pulse_amount': 0.3},
            {'x': 0.52, 'y': 0.55, 'radius': 0.18, 'color': [90, 255, 170], 'alpha': 0.12, 'pulse_speed': 0.25, 'pulse_amount': 0.3, 'phase': 1}]},
        'effects': [{'type': 'sweep', 'area': [350, 330, 360, 130], 'color': [110, 255, 180], 'period': 3.2, 'alpha': 0.5}],
        'lines': [cline(C4, 'c4', 'radio', 0.55, 1.0)],
        'music': None, 'hold': 4.5, 'tail': 0.5,   # one "Outrider, respond" only (review: two repeats dragged)
    },
    {   # filed away in a pod
        'background': 'intro/backgrounds/intro_pods.webp',
        'loop': A + 'pod.mp3',
        'camera': {'from': {'zoom': 1}, 'to': {'zoom': 1.12, 'y': -10}, 'seconds': 6},
        'sprites': [{'file': 'intro/sprites/pod_float.png', 'frame_width': 306, 'frame_height': 602, 'columns': 3, 'frames': [1], 'frame_rate': 0,
                     'scale': 0.43, 'at': [482, 542], 'bob': {'amount': 5, 'period': 6}, 'opacity': 0.88,
                     'filter': 'sepia(0.55) saturate(1.5) hue-rotate(-10deg) brightness(0.85)'}],
        'ambient_lighting': {'lights': [{'x': 0.5, 'y': 0.45, 'radius': 0.22, 'color': [255, 176, 60], 'alpha': 0.18, 'pulse_speed': 0.2, 'pulse_amount': 0.35, 'phase': 0}]},
        'effects': [{'type': 'particles', 'motion': 'rise', 'area': [418, 110, 135, 440], 'count': 18, 'size': 3, 'color': [255, 236, 180], 'alpha': 0.7, 'speed': 25}],
        'hold': 3.2, 'tail': 0.5,
    },
    {   # the dark: a heartbeat, the glass gives, and the pod comes down hard (the broken pod he wakes beside)
        'sound': A + 'heartbeat.mp3',
        'sounds': [{'file': A + 'glass.mp3', 'delay': 1.6},
                   # "custom_metal_crash_with_glass_debris" by Artninja (freesound.org/s/847085, CC BY 4.0)
                   {'file': A + 'crash.mp3', 'delay': CRASH_AT, 'volume': 0.7}],
        # owner: the crash was several seconds before his eyes opened. The scene ends 1.2 s after the impact and the
        # wake-up's black is 0.4 s (setting.wake.hold_seconds), so his eyes start opening about 1.9 s after it.
        # Review round 5: the dark is shorter (the heartbeat, then the glass and the crash, no second radio call).
        'hold': round(CRASH_AT + AFTER_CRASH, 2), 'tail': 0.3,
    },
]

# ── 2. The spacewalk ──────────────────────────────────────────────────────────
OPEN_HOLD = 1.5   # seconds of black with only the radio playing, before the fade up and the move begin
TUNE_END = 5.6   # he tunes his radio (a hand on his helmet) until the song settles (make_radio_rock.py TUNE_SECONDS)
VOICE_AT = OPEN_HOLD + 7   # Relay's first call (owner: two seconds later than at first), well after the radio has settled on the song

# A click on the pilot himself (view fallbacks.self; clicks otherwise pass through him to the hotspot behind).
PILOT_SELF = {'self': {
    'look': ["Suit's green across the board. Tether's clipped. Beard's regrettable."],
    'hand': ["I check my tether clip. Still there. Always still there."],
    'talk': ['"Easy job," I tell myself. "In and out."'],
}}

# Ambient life over the painting (view.particles, the engine's; regions in 960x720, fitted to intro_orbit.webp):
# shooting stars only across the open sky at the upper left, never over Earth, LUMEN-7 or the sun; the painting's own
# stars twinkle (anchor "bright": only its bright pixels), the night side's city lights shimmer warm and very faintly,
# a cloud at the terminator lights from inside now and then, and a few ice specks drift past near the camera. All of it
# behind him ("back") except the specks. The first shooting star comes once the opening fade (hold + 12 s) has ended.
SKY = [[0, 0], [800, 0], [800, 60], [700, 95], [640, 110], [540, 110], [540, 60], [505, 60], [505, 110], [475, 120],
       [475, 280], [310, 285], [300, 420], [0, 495]]   # the starfield: above Earth's rim, around the dish's antenna, short of the sun
SPACE_PARTICLES = [
    {'kind': 'shooting_star', 'region': [[20, 20], [470, 20], [470, 190], [20, 300]],
     'first': 15, 'every': [6, 12], 'angle': 158, 'spread': 14, 'speed': 460, 'length': 150, 'size': 2.8,
     'color': [255, 246, 228], 'opacity': 0.9},
    {'kind': 'twinkle', 'region': SKY, 'anchor': 'bright', 'threshold': 105, 'count': 14, 'size': [1.4, 2.6],
     'period': [2.5, 5.5], 'color': [228, 236, 255], 'opacity': 0.8},
    {'kind': 'twinkle', 'region': [[0, 620], [150, 575], [330, 560], [350, 720], [0, 720]], 'anchor': 'bright',
     'threshold': 140, 'count': 10, 'size': [1, 1.8], 'period': [3, 7], 'color': [255, 206, 130], 'opacity': 0.32},
    {'kind': 'flash', 'region': [[330, 575], [470, 545], [490, 720], [345, 720]], 'first': 22, 'every': [10, 20],
     'size': [16, 26], 'period': [0.45, 0.7], 'color': [214, 228, 255], 'opacity': 0.3},
    {'kind': 'drift', 'layer': 'front', 'count': 6, 'angle': 200, 'spread': 20, 'speed': 7, 'sway': 3,
     'size': [1.2, 2.4], 'period': [10, 16], 'color': [220, 235, 255], 'opacity': 0.2},
]

SPACE_VIEW = {
    'id': SPACE, 'name': 'LUMEN-7, High Orbit',
    'fallbacks': PILOT_SELF,
    'look_range': False,   # he floats and everything here is huge or far (the sky, the station): Looks never walk him
    'background_key': SPACE, 'background_file': 'intro/backgrounds/intro_orbit.webp',
    'objects': ['sw_space', 'sw_lumen_body', 'sw_outrider', 'sw_dish', 'sw_solar_wing', 'sw_earth'],
    'character': {'x': START[0], 'y': START[1], 'facing': 'right', 'sprite_set': 'eva_tune', 'shadow': {'opacity': 0},   # tuning his radio
                  'tether': {'from': TETHER_AT, 'attach': [0.5, 0.55], 'sag': 40, **TETHER}},   # clipped to LUMEN-7 wherever he drifts
    # the opening shot: a fade up from black that lasts the whole move, close on his helmet, easing out to the whole
    # picture, with his breathing and the ambient bed from the first frame; no voices until VOICE_AT
    'enter_camera': {'focus': HELMET, 'zoom': 2.3, 'seconds': 12, 'fade_in': 12, 'hold': OPEN_HOLD},
    # then the shot never quite sits still: a slow drift, like floating 400 km up
    'camera_drift': {'zoom': 1.045, 'seconds': 16, 'pan': [-12, 6]},
    # nearly the whole picture: he floats where he likes (the top edge stays low enough on the left, where he's big,
    # to keep his helmet on screen)
    'walk_area': {'floor': [[40, 270], [260, 225], [520, 110], [930, 70], [930, 700], [40, 700]],
                  'motion': 'smooth', 'speed': 0.85, 'footsteps': False, 'depth_scale': DEPTH},
    'ambient_lighting': {'lights': [SUN]},
    'particles': SPACE_PARTICLES,
    'ambient_audio': [A + 'breath_loop.mp3', 'intro/audio/bed_space_ambience.mp3'],   # his breathing and the space bed
    'ambient_text': 'Four hundred kilometres up. The only sound is my own breathing, and LUMEN-7 saying nothing at all.',
    'music': 'intro/audio/radio_rock.mp3',   # his helmet radio: easy rock while he works (scripts/make_radio_rock.py)
    'enter_sound': None,
    'on_enter': [{'type': 'conditional_effect', 'when': [{'type': 'flag_not', 'flag': 'sw_briefed', 'value': 'true'}], 'then': [
        {'type': 'set_flag', 'flag': 'sw_briefed', 'value': 'true'},
        # one sequence: each line waits for the voice before it (after_voice), never for a measured clip length
        seq(
            beat(),
            # he lets go of his helmet as the radio settles on the song
            beat({'type': 'set_character', 'sprite_set': 'eva'}, wait=TUNE_END),
            # Relay calls once his radio has settled on the song; a bit of banter, then the job
            # the briefing is locked (lock_input): it sets up the whole story, so clicks wait until it is over
            beat(radio(R1, 'r1', lock=True), wait=VOICE_AT - TUNE_END),
            beat(msg(P0, 'p0', 'comms', lock=True), after_voice=True, wait=0.5),
            beat(radio(R2, 'r2', lock=True), after_voice=True, wait=0.6),
            beat(msg(P1, 'p1', 'comms', lock=True), after_voice=True, wait=0.5),
            # the tips wait for this exchange to finish, so a spoken tip never talks over it
            beat({'type': 'set_flag', 'flag': 'sw_briefed_done', 'value': 'true'}, after_voice=True, wait=0.6),
            # a while later, if he's still out here: the android's star count (it pays off when the stars go out)
            beat({'type': 'conditional_effect', 'when': [{'type': 'view_is', 'view': SPACE},
                                                         {'type': 'flag_not', 'flag': 'sw_panel_open', 'value': 'true'}],
                  'then': radio(R3, 'r3')}, wait=18),
        ),
    ]}],
    'hints': [{'text': "Right-click until you see the hand, then click the gold satellite."}],
}

OPEN_PANEL = [
    {'type': 'conditional_effect', 'when': [{'type': 'flag_not', 'flag': 'sw_panel_open', 'value': 'true'}],
     # straight to the close-up: the door is seen swinging open there, and only then does he say it's open
     'then': [{'type': 'set_flag', 'flag': 'sw_panel_open', 'value': 'true'}, {'type': 'set_view', 'view': PANEL},
              seq(beat(), beat(msg(P3, 'p3', 'comms'), wait=1.5))],
     'else': [{'type': 'set_view', 'view': PANEL}]},
]

SPACE_OBJECTS = [
    # open space: first in the view's list, so every other hotspot sits on top of it; Move on it still drifts him there
    obj('sw_space', 'Open Space', "Stars, and a very long way down.", (0, 0), (960, 720),
        [say('look', 's26'), say('hand', 's27'), say('talk', 's28')], walk_to=False),
    obj('sw_lumen_body', 'LUMEN-7', "LUMEN-7, a relay satellite.", (525, 222), (165, 232), [
        say('look', 's01'),
        {'verb': 'hand', 'then': OPEN_PANEL},   # Move only drifts him around (owner: walking never opens the close-up)
        say('talk', 's02'),
    ], walk_to={'x': PANEL_SPOT[0], 'y': PANEL_SPOT[1], 'facing': 'right'}),
    obj('sw_outrider', 'The Outrider', "Your ship, docked at LUMEN-7's service port.", (700, 382), (135, 168),
        [say_then('look', 's03', 's03b'), say('hand', 's04'), say('talk', 's05')], walk_to={'x': 690, 'y': 500, 'facing': 'right'}),
    obj('sw_dish', 'Main Dish', "LUMEN-7's main dish.", (482, 105), (135, 135),
        [say('look', 's06'), say('hand', 's07'), say('talk', 's08')], walk_to={'x': 470, 'y': 250, 'facing': 'right'}),
    obj('sw_solar_wing', 'Solar Wing', "LUMEN-7's solar wings.", (318, 300), (205, 140),
        [say('look', 's09'), say('hand', 's10'), say('talk', 's11')], walk_to={'x': 330, 'y': 450, 'facing': 'right'}),
    obj('sw_earth', 'Earth', "Home.", (0, 500), (700, 220),
        [say_then('look', 's12', 's12b'), say('hand', 's13'), say('talk', 's14')], walk_to=False),
]

# ── 3. The panel ──────────────────────────────────────────────────────────────
BOARDS_GONE = [
    {'type': 'conditional_effect', 'when': [{'type': 'flag_not', 'flag': 'sw_boards_seen', 'value': 'true'}],
     'then': [{'type': 'set_flag', 'flag': 'sw_boards_seen', 'value': 'true'},
              {'type': 'hide_object', 'object': 'pn_pilot_open'}, {'type': 'show_object', 'object': 'pn_pilot_turn'},   # he turns to us
              # Relay's reply (C2) is the cutscene's first line, over the stars going out: it waits for his line
              seq(beat(msg(P4, 'p4', 'comms', lock=True)),
                  beat({'type': 'play_cutscene', 'cutscene': 'abduction', 'wake': True,
                        'then': [{'type': 'set_view', 'view': 'act1_stasis_hold', 'sound': None}]}, after_voice=True, wait=0.5))],
     'else': [line('s16')]},
]

PANEL_VIEW = {
    'id': PANEL, 'name': 'LUMEN-7 Service Panel',
    'fallbacks': PILOT_SELF,
    'background_key': PANEL, 'background_file': 'intro/backgrounds/intro_panel_gutted.webp',   # door removed, boards painted out (the owner's edit over scripts/gut_panel.py's base)
    # the door and the pilot are sprites over the painting with its door removed: the door swings open as he pulls
    'objects': ['pn_space', 'pn_door_swing', 'pn_pilot_open', 'pn_pilot_turn', 'pn_boards', 'pn_door', 'pn_handrail', 'pn_earth'],
    # the door swings open a moment after he arrives (a sequence beat; in_view false like the delay it replaced, so
    # the flag is set even if he backs out at once: a state change never belongs in a beat a room exit can drop)
    'on_enter': [{'type': 'sequence', 'in_view': False,
                  'beats': [beat(), beat({'type': 'set_flag', 'flag': 'sw_door_swung', 'value': 'true'}, wait=1.2)]}],
    'enter_fade': 0.35,   # quick, so the door is seen swinging open
    'back_label': 'LUMEN-7',
    'ambient_text': "LUMEN-7's service panel, open. My breath fogs the bottom of my visor.",
    'ambient_audio': [A + 'breath_loop.mp3', 'intro/audio/bed_space_ambience.mp3'],   # his breathing and the space bed
    'music': 'intro/audio/radio_rock.mp3',   # his helmet radio: easy rock while he works (scripts/make_radio_rock.py)
    'enter_sound': A + 'panel.mp3',
    'ambient_lighting': {'lights': [{'x': 0.76, 'y': 0.45, 'radius': 0.16, 'color': [150, 190, 255], 'alpha': 0.06, 'pulse_speed': 0.2, 'pulse_amount': 0.2, 'phase': 0}]},
    'hints': [{'text': 'Look inside the panel.'}],
}

# The v3 rail sheets (scripts/build_eva_v3.py) share one cell, anchored on the end of the red placeholder bar his glove
# held: that point goes on the painting's yellow-black handrail, at the hatch's lower left corner.
with open(_at('intro/sprites/eva_rail_v3.json')) as _f:
    RAIL = json.load(_f)
# clipped from the front of his belt to a hardpoint on the hull below the handrail, in front of him (from below the
# frame his own legs hid it)
PANEL_TETHER = {'from': [585, 650], 'attach': [0.66, 0.6], 'sag': 26, **TETHER, 'width': 4}
RAIL_GRIP = (561, 365)                 # the handrail's left end, where it bends up into its bracket, in the 960x540 picture (raised 12 px: he sat low in the shot)
RAIL_SCALE = 0.92      # twice the half-gold-body proportion (owner): a close-up, so his legs run off the bottom; anchored on the rail by his glove
PILOT_AT_PANEL = {'x': round(RAIL_GRIP[0] - (RAIL['anchor_x'] - RAIL['frame_width'] / 2) * RAIL_SCALE),
                  'y': round((RAIL_GRIP[1] + (RAIL['frame_height'] - RAIL['anchor_y']) * RAIL_SCALE) / 0.75)}   # sprite bottom-centre, 960x720
PANEL_OBJECTS = [
    obj('pn_space', 'Open Space', "Space, around LUMEN-7's panel.", (0, 0), (960, 720),
        [say('look', 's29'), say('hand', 's30'), say('talk', 's31')], walk_to=False),
    obj('pn_door_swing', 'Panel Door', "The service panel's door.", (716, 664), (1, 1), [], walk_to=False,
        sprite={'file': 'intro/sprites/panel_door.png', 'frame_width': 626, 'frame_height': 605, 'columns': 8, 'rows': 1, 'frame_rate': 9,
                'scale': 0.7031, 'loop': False, 'pass_through': True,
                'frame_when': [{'when': [{'type': 'flag_is', 'flag': 'sw_door_swung', 'value': 'true'}], 'frame': 7}]}),
    # grabs the rail, swings in, reaches up as the door opens, then leans in to look
    obj('pn_pilot_open', 'You', "", (PILOT_AT_PANEL['x'], PILOT_AT_PANEL['y']), (1, 1), [], walk_to=False,
        sprite={'file': 'intro/sprites/eva_rail_v3.png', 'frame_width': RAIL['frame_width'], 'frame_height': RAIL['frame_height'], 'columns': 4, 'rows': 1, 'frame_rate': 2.4,
                'scale': RAIL_SCALE, 'loop': False, 'pass_through': True, 'tether': PANEL_TETHER, 'mouth': MOUTH_RAIL,
                'frame_when': [{'when': [{'type': 'flag_is', 'flag': 'sw_door_swung', 'value': 'true'}], 'frame': 3}]}),
    # the boards are gone: an uneasy look back at us, then he lets go of the rail, alarmed
    obj('pn_pilot_turn', 'You', "", (PILOT_AT_PANEL['x'], PILOT_AT_PANEL['y']), (1, 1), [], walk_to=False, initially_visible=False,
        sprite={'file': 'intro/sprites/eva_turn_v3.png', 'frame_width': RAIL['frame_width'], 'frame_height': RAIL['frame_height'], 'columns': 4, 'rows': 1, 'frame_rate': 1.4,
                'scale': RAIL_SCALE, 'loop': False, 'pass_through': True, 'tether': PANEL_TETHER, 'mouth': MOUTH_TURN}),
    obj('pn_boards', 'Inside the Panel', "The inside of LUMEN-7's service panel.", (598, 195), (186, 265), [
        {'verb': 'look', 'then': BOARDS_GONE},
        {'verb': 'hand', 'then': BOARDS_GONE},
        say('talk', 's15'),
    ]),
    obj('pn_door', 'Panel Door', "The service panel's door, hanging open.", (785, 125), (135, 520),
        [say('look', 's17'), say('hand', 's18'), say('talk', 's19')]),
    obj('pn_handrail', 'Handrail', "A yellow and black handrail.", (525, 485), (300, 110),
        [say('look', 's20'), say('hand', 's21'), say('talk', 's22')]),
    obj('pn_earth', 'Earth', "Earth, over your shoulder.", (0, 430), (380, 290),
        [say('look', 's23'), say('hand', 's24'), say('talk', 's25')]),
]

# ── Tutorial: the verbs on the spacewalk, the rest in the Stasis Hold ─────────
IN_SHIP = [{'type': 'not_in_view', 'view': SPACE}, {'type': 'not_in_view', 'view': PANEL}]
TUTORIAL = [
    tip('t01', 'verb_changed', prologue='only', when=[{'type': 'view_is', 'view': SPACE}, {'type': 'flag_is', 'flag': 'sw_briefed_done', 'value': 'true'}]),
    tip('t02', 'walked', prologue='only', when=[{'type': 'view_is', 'view': SPACE}, {'type': 'flag_is', 'flag': 'sw_briefed_done', 'value': 'true'}]),
    tip('t03', 'handled', prologue='only', when=[{'type': 'view_is', 'view': SPACE}, {'type': 'flag_is', 'flag': 'sw_briefed_done', 'value': 'true'}]),
    tip('t04', 'looked', prologue='only', when=[{'type': 'view_is', 'view': PANEL}]),
    tip('t05', 'verb_changed', prologue='if_skipped'),
    tip('t06', 'walked', prologue='if_skipped'),
    tip('t07', 'looked', prologue='if_skipped'),
    tip('t08', 'item_taken', when=IN_SHIP),
    tip('t09', 'item_selected', when=IN_SHIP),
    tip('t10', 'next', when=IN_SHIP),
]


# every incoming Relay line in the cutscene opens with the radio squelch, as it does in play
for _scene in ABDUCTION:
    for _i, _ln in enumerate(_scene.get('lines', [])):
        if _ln.get('style') == 'radio':
            _scene.setdefault('sounds', []).append({'file': SQUELCH, 'cue': f'line:{_i + 1}', 'volume': 0.8})


# ── What build_first_floor.py assembles ───────────────────────────────────────
VIEWS = [SPACE_VIEW, PANEL_VIEW]
OBJECTS = SPACE_OBJECTS + PANEL_OBJECTS
CUTSCENES = {'abduction': ABDUCTION}

# The wake-up in the Stasis Hold, straight after the abduction's dark (review round 5: the eyes open faster and he is
# up sooner; was fade 5.5, stand_by 9.4).
WAKE = {'hold_seconds': WAKE_BLACK, 'fade_seconds': 4.2, 'voice_delay': 0.5, 'stand_by': 6.8, 'blink': True, 'stand_from': 2.5}

# setting keys the opening owns (merged into setting where each key already sits)
SETTING = {
    'wake': WAKE,
    'tutorial': {'style': 'nudge', 'steps': TUTORIAL},   # a quiet right-click badge; the tip boxes broke the mood
    'prologue': {'view': SPACE},
    'narration': 'first_person',   # the engine's own lines in his voice too ("I can't go that way.")
    'intro_title': False,   # the title card plays after the abduction instead (a title_card scene)
}
RETIRED_SETTING = []   # (intro_scenes is the narrated lead-in now: SETTING['intro_scenes'], at the end of this file)

# The wake-up line: his own groggy thought, the first phase's opening message (first_floor/game.py PHASES), voiced by
# setting.sounds.intro_voice once w01.mp3 exists.
WAKE_LINE = {'type': 'message', 'text': LINES['w01']}
SOUNDS = {'intro_voice': voice_of('w01')} if voice_of('w01') else {}

FLAGS = {'sw_panel_open': 'false'}   # read by the spacewalk's delayed star-count line

# The pilot in his suit: floating still (drift frame 1), a slow swim as he moves, and the opening pose (a hand on his
# helmet, tuning his radio: scripts/build_eva_tune.py), the same height as the float pose.
_TUNE_W, _TUNE_H = Image.open(_at('intro/sprites/eva_tune.png')).size
SPRITE_SETS = {
    'eva': {
        'file': DRIFT['file'], 'columns': 2, 'rows': 1, 'frame_rate': 0.7, 'directions': ['right'],
        'frame_width': DRIFT['frame_width'], 'frame_height': DRIFT['frame_height'], 'scale': EVA_SCALE, 'bob': {'amount': 5, 'period': 4.5}, 'walk': 'eva_drift', 'mouth': MOUTH_FLOAT},
    'eva_drift': {
        'file': DRIFT['file'], 'columns': 2, 'rows': 1, 'frame_rate': 1.2, 'directions': ['right'],
        'frame_width': DRIFT['frame_width'], 'frame_height': DRIFT['frame_height'], 'scale': EVA_SCALE, 'bob': {'amount': 4, 'period': 3}, 'mouth': MOUTH_FLOAT},
    'eva_tune': {
        'file': 'intro/sprites/eva_tune.png', 'columns': 1, 'rows': 1, 'frame_rate': 0, 'directions': ['right'],
        'frame_width': _TUNE_W, 'frame_height': _TUNE_H, 'scale': round(EVA_SCALE * 698 / _TUNE_H, 4), 'bob': {'amount': 5, 'period': 4.5}, 'walk': 'eva_drift', 'mouth': MOUTH_TUNE},
}


# ── The narrated lead-in (setting.intro_scenes, about 25 s), before the playable spacewalk ─────────────────────────────
# The platform standard (owner, Dec 19 2026: "a good 20 to 30 second narrated intro, multi-scene for each of the
# adventures"): three scenes that blend like a film, a few lines of back story read by the one narrator every adventure
# shares (Older Joe), then the game. The pilot's own words stay his: the narrator only sets the table before he speaks.
#   1. Earth at night, close (closeups/earth_siphon_dark.webp, the ending's picture, framed on the lit continent so
#      none of the harvester's frame shows: the game opens and closes on the same Earth). Who and where. Dissolves into
#   2. the Outrider docked at LUMEN-7 (the spacewalk's own painting), the camera easing back off the ship and the gold
#      relay, the pilot small at the left on his tether. Why he is there: the silent relay, a routine house call.
#      Dissolves into
#   3. the stars over LUMEN-7 on the same painting, close: a band of them winks out in a front crossing from the right
#      (stars_out, with a deep rumble felt more than heard), the hint of the harvester out in the dark, while the camera
#      pans down to his helmet and lands on exactly the frame the spacewalk opens on (its enter_camera: zoom 2.3 on
#      HELMET), with him in the same tuning pose and spot, so the `cut` into play is seamless. His radio song starts
#      on the cut, as he tunes in (the spacewalk's own music).
# Narrator lines are captions wired to their clips (audio/voice/harvest_intro_narr_0N.mp3, attached on the next build
# once installed); none is recorded yet.
INTRO_NARR = [   # (clip, text)
    ('harvest_intro_narr_01', "High orbit. Four hundred kilometres above everyone he knows."),
    ('harvest_intro_narr_02', "The Outrider's pilot fixes satellites. Alone, mostly."),
    ('harvest_intro_narr_03', "LUMEN-7 went quiet nine days ago. Nobody could say why."),
    ('harvest_intro_narr_04', "So: a house call. Routine. They always are."),
    ('harvest_intro_narr_05', "Nobody out here watches the stars."),
    ('harvest_intro_narr_06', "Which is a pity. A few of them have just gone out."),
]


def narr(i, pause=0.4):
    """A narrator line of the lead-in: its caption, and its clip once audio/voice/<clip>.mp3 is installed."""
    clip, text = INTRO_NARR[i]
    ln = {'text': text, 'pause': pause}
    if os.path.exists(_at(f'audio/voice/{clip}.mp3')):
        ln['voice'] = f'audio/voice/{clip}.mp3'
    return ln


def _cam(focus, zoom):
    """An intro camera state centred on a 960x720 point (the intro's x/y are offsets from the frame's centre)."""
    return {'zoom': zoom, 'x': round(focus[0] - 480, 1), 'y': round(focus[1] - 360, 1)}


# the pilot as the spacewalk shows him at its first frame: the tuning pose at START, at his depth there
_TUNE_SCALE = round(SPRITE_SETS['eva_tune']['scale'] * depth_at(START), 4)
# where the room's tether (attach [0.5, 0.55]) leaves him, as sprite pixels from his feet: measured on screen against the
# spacewalk's first frame, so the rope doesn't jump on the cut
_TUNE_CLIP = [-45, -643]


def _tune_tether():
    return {'type': 'rope', 'from': TETHER_AT, 'to_sprite': 0, 'offset': _TUNE_CLIP, 'sag': 40, **TETHER}


def _tuning_pilot(bob=True):
    sp = {'file': 'intro/sprites/eva_tune.png', 'frame_width': _TUNE_W, 'frame_height': _TUNE_H, 'columns': 1,
          'frame_rate': 0, 'frames': [0], 'scale': _TUNE_SCALE, 'at': list(START)}
    if bob:
        sp['bob'] = {'amount': 5, 'period': 4.5}
    return sp


LEAD_IN = [
    {   # 1. Earth at night: who and where
        'background': 'closeups/earth_siphon_dark.webp',
        'fade_in': 2.0,
        'loop': 'intro/audio/bed_space_ambience.mp3',
        'camera': {'from': {'zoom': 2.3, 'x': 30, 'y': 90}, 'to': {'zoom': 2.45, 'x': 40, 'y': 100}, 'seconds': 10},
        'effects': [   # a few glints of high-altitude dust drifting past the lens
            {'type': 'particles', 'motion': 'drift', 'area': [0, 0, 960, 720], 'count': 10, 'color': [220, 235, 255],
             'size': 1.3, 'alpha': 0.25, 'speed': 6}],
        'lines': [narr(0, pause=1.0), narr(1)],
        'hold': 8.6, 'tail': 0.4,
        'transition': 'dissolve', 'transition_seconds': 1.5,
    },
    {   # 2. the Outrider docked at LUMEN-7: why he is there
        'background': 'intro/backgrounds/intro_orbit.webp',
        'loop': 'intro/audio/bed_space_ambience.mp3',
        'camera': {'from': {'zoom': 1.6, 'x': 180, 'y': -20}, 'to': {'zoom': 1.4, 'x': 130, 'y': -10}, 'seconds': 9},
        'ambient_lighting': {'lights': [SUN]},
        'sprites': [_tuning_pilot()],
        'effects': [_tune_tether(),
                    {'type': 'particles', 'motion': 'drift', 'area': [300, 80, 660, 520], 'count': 8,
                     'color': [255, 236, 200], 'size': 1.8, 'alpha': 0.22, 'speed': 5}],
        'lines': [narr(2, pause=0.6), narr(3)],
        'hold': 7.8, 'tail': 0.6,
        'transition': 'dissolve', 'transition_seconds': 1.4,
    },
    {   # 3. the stars go out where nobody is looking; down to his helmet, the spacewalk's first frame
        'background': 'intro/backgrounds/intro_orbit.webp',
        'loop': A + 'breath_loop.mp3',
        'sounds': [{'file': 'intro/audio/rumble_deep.mp3', 'cue': 'line:2', 'volume': 0.35}],   # felt more than heard
        # the camera lands on enter_camera's opening frame (zoom 2.3 on HELMET) well before the scene ends, and holds
        'camera': {'from': {'zoom': 2.3, 'x': -271, 'y': -203}, 'to': _cam(HELMET, 2.3), 'seconds': 7},
        'ambient_lighting': {'lights': [SUN]},
        'sprites': [_tuning_pilot(bob=False)],   # no bob: the room's own bob starts from rest on the cut
        'effects': [_tune_tether(),
                    # a band of stars dying in a front from the right: something vast and dark crossing far out
                    # (left of him, in sky the camera keeps in view all the way down; small, as the camera is close)
                    {'type': 'stars_out', 'area': [100, 190, 260, 110], 'count': 40, 'seconds': 3.5, 'from': 'right',
                     'size': 1.4, 'color': [236, 240, 255], 'delay': 4.4}],   # there from the first frame, dying as line 2 starts
        'lines': [narr(4, pause=0.8), narr(5, pause=0.6)],
        'hold': 8.2, 'tail': 1.0,
        'transition': 'cut',
    },
]
SETTING['intro_scenes'] = LEAD_IN
