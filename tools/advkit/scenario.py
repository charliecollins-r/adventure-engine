"""Small builders for Adventure Engine scenario JSON, for a scenario's scripts/build_scenario.py.

Write the scenario as Python with these helpers, then `write_json(scenario, path)`. The script is the source of truth;
never edit the generated JSON by hand. Every helper returns a plain dict in the shape docs/SCENARIO_SCHEMA.md
describes, so you can always add a field the helper doesn't know with `**kw` or by setting it afterwards.

    from advkit.scenario import *
    door = obj("cell_door", "Cell Door", "Riveted steel.", 788, 70, 95, 592, [
        I("look", M("Half an inch of riveted steel.")),
        *same_as(I("hand", DLG("\"Yard or not?\"", [CH("Yard.", [VIEW("yard")]), CH("Not today.", [])]), [F("morning")]), "talk"),
        I("use_item", [M("I slide the stamps through the slot.", sfx="slot_clank"), REM("stamps"), SF("bribed")], item="stamps"),
    ])

Effects are UPPER CASE (`M`, `SF`, `SHOW`...), conditions too (`F`, `NF`, `HAS`...), interactions are `I(...)`.
"""
import copy
import json
import os
import re

__all__ = [
    # effects
    "M", "SAY", "RANDOM", "SF", "SS", "ADD", "REM", "SHOW", "HIDE", "VIEW", "SCORE", "DELAY", "IF", "DIE", "WIN",
    "DLG", "CH", "SOUND", "ANIM", "START_HIDING", "STOP_HIDING", "pose", "play_pose",
    "SEQ", "BEAT", "ZOOM", "TRAVERSE", "TRAVERSE_ALONG", "PLAY_ANIM", "CUE", "CLOSEUP", "SET_CHAR", "WIDGET", "CUTSCENE", "CHECKPOINT",
    # conditions
    "F", "NF", "ST", "HAS", "NHAS", "INV", "NOT_IN", "ANY", "ALL", "NEAR", "AFTER", "BEFORE", "PHASE",
    # interactions, objects, items, hints, sprites, lights
    "I", "U", "same_as", "obj", "prop", "item", "combo", "H", "sprite", "light", "depth_at",
    # passes and output
    "Cues", "says", "shows", "effect_is", "walk_effects", "patch", "dumps", "write_json",
    "EFFECT_TYPES", "CONDITION_TYPES",
]

# Every effect and condition type the engine implements (client/src/engine/ScenarioEngine.ts).
EFFECT_TYPES = frozenset("""
message random_message set_flag set_state add_item remove_item set_view open_widget add_noise set_noise show_object
hide_object set_animation show_closeup show_dialogue game_over advance_phase start_hiding stop_hiding play_pose transform_item
trigger_event visual_cue play_sound delay_then conditional_effect set_character equip_item unequip_item add_score
play_animation play_cutscene camera_zoom traverse meter_add meter_set meter_transfer set_checkpoint clear_checkpoint
pursuer_divert pursuer_reset sense sequence
""".split())
CONDITION_TYPES = frozenset("""
flag_is flag_not object_state has_item not_has_item view_is not_in_view noise_above noise_below phase_is time_after
time_before item_count is_hiding not_hiding killer_is widget_solved any_of all_of patrol_near meter_below meter_above
cycle_is patrol_active pursuer_near checkpoint_is
""".split())

# ── effects ──────────────────────────────────────────────────────────────────────────────────────────────────────
def M(text, sfx=None, voice=None, **kw):
    """A line shown as a subtitle (a `message` effect).

    sfx=   a `setting.sounds` key (or a file path) to play with the line. It is a tag until the cue pass runs
           (`Cues.apply`), which turns it into a `play_sound` effect right after the message.
    voice= the line's recorded clip. A path ("audio/voice/door.mp3") is written as the message's `voice` field at
           once; a bare key ("door") is a tag the cue pass resolves to `<voice_dir>/<key>.mp3`.
    Any other schema field passes through: style="radio", spoken=True, lock_input=True...
    """
    d = {"type": "message", "text": text}
    d.update(kw)
    if sfx:
        d["_sfx"] = sfx
    if voice:
        if "/" in voice or "." in voice:
            d["voice"] = voice
        else:
            d["_voice"] = voice
    return d

SAY = M

def RANDOM(*messages):
    """One of several lines, at random (`random_message`): replay variety for a click players repeat."""
    return {"type": "random_message", "messages": list(messages)}

def SF(flag, value="true"):
    """set_flag. Flags are strings: SF("time", "night"); a bare SF("bribed") sets "true"."""
    return {"type": "set_flag", "flag": flag, "value": value}

def SS(obj_id, state):
    """set_state on an object."""
    return {"type": "set_state", "object": obj_id, "state": state}

def ADD(item_id):
    """add_item. Takes the ITEM id, never the world object that yields it."""
    return {"type": "add_item", "item": item_id}

def REM(item_id):
    """remove_item. Consumption is always explicit: check every later use of the item first (no soft-locks)."""
    return {"type": "remove_item", "item": item_id}

def SHOW(obj_id):
    return {"type": "show_object", "object": obj_id}

def HIDE(obj_id):
    return {"type": "hide_object", "object": obj_id}

def VIEW(view_id, at=None, **kw):
    """set_view. at=(x, y) is the arrival spot in a walking view; kw passes sound=, walk_in=False..."""
    d = {"type": "set_view", "view": view_id}
    if at is not None:
        d["at"] = {"x": at[0], "y": at[1]} if isinstance(at, (tuple, list)) else at
    d.update(kw)
    return d

def SCORE(score_id, points):
    """add_score: counted once per id, so a repeatable action can't farm points."""
    return {"type": "add_score", "id": score_id, "points": points}

def DELAY(seconds, effects, **kw):
    """delay_then: run `effects` after `seconds` (a death after a fall). kw: chain=True (cancelled by a room change).
    For a staged moment of several beats, timed to its voiced lines, use SEQ instead."""
    d = {"type": "delay_then", "seconds": seconds, "effects": list(effects)}
    d.update(kw)
    return d

def SEQ(*beats, in_view=True):
    """sequence: a staged moment, beat by beat (each a BEAT). The first beat runs at once. By default (in_view=True)
    the remaining beats are dropped if the player leaves the room the moment started in, so a conversation, its
    choice box or a voiced line never follows him into the next room (name a view id to tie it to another room).
    in_view=False lets the beats follow him: only for a moment that must finish wherever he is (a death, a deed that
    rides a later beat). Put state changes in the first beat; later beats hold words, sounds and staging.

        SEQ(BEAT(M("Something moves on the feed.", voice="audio/voice/glimpse_1.mp3")),
            BEAT(M("It's at my pod.", voice="audio/voice/glimpse_2.mp3"), after_voice=True, wait=0.4),
            BEAT(ZOOM((480, 360), 1, 1.6), after_voice=True))
    """
    d = {"type": "sequence", "beats": list(beats)}
    if in_view is not None:
        d["in_view"] = in_view   # false is written too: it says "this follows him on purpose" (tools/lint/roaming-talk)
    return d

def BEAT(*effects, wait=None, after_voice=False, at_voice=None):
    """One beat of a SEQ: its effects (one per argument, or one list). after_voice=True waits for the previous beat's
    voiced line to finish (so a re-recorded line never breaks the timing), then wait= more seconds. at_voice=N runs
    it N seconds into the previous beat's clip instead (a mark in the recording, from advkit.voice.marks(): the CLINK
    as the key comes up), at the latest when the clip ends."""
    if len(effects) == 1 and isinstance(effects[0], (list, tuple)):
        effects = effects[0]
    if at_voice is not None and (wait or after_voice):
        raise ValueError("BEAT: at_voice goes alone (not with wait or after_voice)")
    d = {}
    if wait:
        d["wait"] = wait
    if after_voice:
        d["after_voice"] = True
    if at_voice is not None:
        d["at_voice"] = at_voice
    d["effects"] = list(effects)
    return d

def ZOOM(focus, zoom, seconds, **kw):
    """camera_zoom: push the camera in on focus=(x, y) (960x720) to `zoom` over `seconds`; ZOOM(c, 1, s) eases back."""
    d = {"type": "camera_zoom", "focus": list(focus), "zoom": zoom, "seconds": seconds}
    d.update(kw)
    return d

def TRAVERSE(path, seconds=None, sprite_set=None, **kw):
    """traverse: carry the hero along `path` ([(x, y), ...] feet positions) in `seconds`, drawn with `sprite_set`."""
    d = {"type": "traverse", "path": [list(p) for p in path]}
    if seconds is not None:
        d["seconds"] = seconds
    if sprite_set:
        d["sprite_set"] = sprite_set
    d.update(kw)
    return d

def TRAVERSE_ALONG(line_obj, seconds=None, sprite_set=None, grip=None, get_on=None, get_off=None, **kw):
    """traverse along a line object (its `line`): from the line's end nearer the hero to the other, sinking under him;
    `grip` = how far above the line the route runs (a hanging pose's frame top over its fists), `get_on`/`get_off` =
    points before and after the line."""
    d = {"type": "traverse", "along": line_obj}
    for k, v in (("seconds", seconds), ("sprite_set", sprite_set), ("grip", grip)):
        if v is not None:
            d[k] = v
    if get_on:
        d["get_on"] = [list(p) for p in get_on]
    if get_off:
        d["get_off"] = [list(p) for p in get_off]
    d.update(kw)
    return d

def PLAY_ANIM(obj_id):
    """play_animation: restart an object's sprite from its first frame (a one-shot: a line bouncing)."""
    return {"type": "play_animation", "object": obj_id}

def CUE(cue, **kw):
    """visual_cue: "shake", "red_pulse", "flash", "flicker", "dim", "fade_to_black" (kw: seconds=, hold=, color=...)."""
    d = {"type": "visual_cue", "cue": cue}
    d.update(kw)
    return d

def CLOSEUP(image, **kw):
    """show_closeup: a picture over the room until the player clicks (kw: layers=[...])."""
    d = {"type": "show_closeup", "image": image}
    d.update(kw)
    return d

def SET_CHAR(**kw):
    """set_character: change how the hero stands (facing=, sprite_set=, x=, y=)."""
    return {"type": "set_character", **kw}

def WIDGET(widget_id):
    """open_widget: open a puzzle widget (a keypad)."""
    return {"type": "open_widget", "widget": widget_id}

def CUTSCENE(name, **kw):
    """play_cutscene: a named setting.cutscenes cinematic."""
    d = {"type": "play_cutscene", "cutscene": name}
    d.update(kw)
    return d

def CHECKPOINT(cp_id, **kw):
    """set_checkpoint: where "Restart from..." puts the player after a death (kw: label=, view=, at=...)."""
    d = {"type": "set_checkpoint", "id": cp_id}
    d.update(kw)
    return d

def IF(when, then, els=None):
    """conditional_effect: `then` when every condition in `when` holds, else `els`."""
    d = {"type": "conditional_effect", "when": list(when), "then": list(then)}
    if els:
        d["else"] = list(els)
    return d

def DIE(title, reason, **kw):
    """A fair death (`game_over`, result lose). The reason should end with a hint at what to do instead."""
    d = {"type": "game_over", "result": "lose", "title": title, "reason": reason}
    d.update(kw)
    return d

def WIN(title, reason, **kw):
    """The ending (`game_over`, result win). kw: voice=, sound=."""
    d = {"type": "game_over", "result": "win", "title": title, "reason": reason}
    d.update(kw)
    return d

def DLG(prompt, choices, **kw):
    """show_dialogue: a prompt and a list of CH(...) choices."""
    d = {"type": "show_dialogue", "prompt": prompt, "choices": list(choices)}
    d.update(kw)
    return d

def CH(label, then, when=None):
    """One dialogue choice. when= hides it until the conditions hold."""
    d = {"label": label, "then": list(then) if isinstance(then, (list, tuple)) else [then]}
    if when:
        d["when"] = list(when)
    return d

def SOUND(sound):
    """play_sound: a `setting.sounds` key or a file path."""
    return {"type": "play_sound", "sound": sound}

def ANIM(obj_id, animation=""):
    """set_animation on a hotspot: its visual.animation becomes `animation` ("glimmer", "pulse", ...); "" or "none"
    stops it (e.g. a glimmer once it has done its job)."""
    return {"type": "set_animation", "object": obj_id, "value": "" if animation == "none" else animation}

START_HIDING = {"type": "start_hiding"}
STOP_HIDING = {"type": "stop_hiding"}

def pose(obj_id, seconds, after=()):
    """Play a pose: hide the player, show the hidden pass_through sprite object `obj_id` in his place, and after
    `seconds` put it away and bring him back, then run `after`. Give the object `walk_to` so he walks there first."""
    return [dict(START_HIDING), SHOW(obj_id), DELAY(seconds, [HIDE(obj_id), dict(STOP_HIDING), *after])]

def play_pose(obj_id=None, seconds=None, steps=None, also=(), then=(), hide_player=True):
    """The play_pose effect (one effect instead of pose()'s start_hiding/show/delay_then chain): show the hidden
    pass_through sprite object `obj_id` in the hero's place for `seconds`, or several in turn with
    steps=[(obj, seconds), ...]; `also` are shown for the whole pose (the empty floor under a horse); `then` runs when
    it ends. hide_player=False keeps the hero drawn (someone else's sequence of sheets: a cat trotting off)."""
    if (obj_id is None) == (steps is None):
        raise ValueError("play_pose: give obj_id and seconds, or steps")
    e = {"type": "play_pose"}
    if steps is None:
        e.update(object=obj_id, seconds=seconds)
    else:
        e["steps"] = [{"object": o, "seconds": t} for o, t in steps]
    if also:
        e["also"] = list(also)
    if not hide_player:
        e["hide_player"] = False
    if then:
        e["then"] = list(then)
    return e

# ── conditions ───────────────────────────────────────────────────────────────────────────────────────────────────
def F(flag, value="true"):
    return {"type": "flag_is", "flag": flag, "value": value}

def NF(flag, value="true"):
    return {"type": "flag_not", "flag": flag, "value": value}

def ST(obj_id, state):
    return {"type": "object_state", "object": obj_id, "state": state}

def HAS(item_id):
    return {"type": "has_item", "item": item_id}

def NHAS(item_id):
    return {"type": "not_has_item", "item": item_id}

def INV(view_id):
    """view_is: the player is in this view."""
    return {"type": "view_is", "view": view_id}

def NOT_IN(view_id):
    return {"type": "not_in_view", "view": view_id}

def NEAR(patrol_id):
    """patrol_near: the patrol is about to come into, or is in, the player's room."""
    return {"type": "patrol_near", "patrol": patrol_id}

def AFTER(seconds):
    """time_after: the game clock has passed `seconds`."""
    return {"type": "time_after", "seconds": seconds}

def BEFORE(seconds):
    """time_before: the game clock hasn't reached `seconds`."""
    return {"type": "time_before", "seconds": seconds}

def PHASE(phase_id):
    """phase_is."""
    return {"type": "phase_is", "phase": phase_id}

def ANY(*conditions):
    return {"type": "any_of", "conditions": list(conditions)}

def ALL(*conditions):
    return {"type": "all_of", "conditions": list(conditions)}

# ── interactions ─────────────────────────────────────────────────────────────────────────────────────────────────
def I(verb, then, when=None, item=None, **kw):
    """One interaction: verb ("look", "move", "hand", "talk", "use_item"), effects, conditions.

    The engine runs the FIRST interaction whose conditions hold, so put the specific ones before the general ones.
    item= is required for use_item (the ITEM id). `then` may be one effect or a list.
    """
    d = {"verb": verb}
    if item:
        d["item"] = item
    elif verb == "use_item":
        raise ValueError("use_item needs item=")
    d["when"] = list(when or [])
    d["then"] = list(then) if isinstance(then, (list, tuple)) else [then]
    d.update(kw)
    return d

def same_as(interaction, *verbs):
    """The interaction plus a deep copy for each other verb, so one dialogue answers both Hand and Talk:

        *same_as(I("hand", DLG(...), [MORNING]), "talk")

    The copies are independent (editing one later never changes the other)."""
    if not verbs:
        raise ValueError("same_as needs at least one other verb")
    out = [interaction]
    for v in verbs:
        c = copy.deepcopy(interaction)
        c["verb"] = v
        out.append(c)
    return out

NAV_COLOR = "rgba(100,150,255,0.30)"

def obj(id, name, desc, x, y, w, h, interactions=(), state="default", visible=True, color="rgba(180,160,120,0.35)",
        label=None, walk_to=None, sprite=None, animation=None, **extra):
    """A world object. x, y, w, h are the hotspot's TOP-LEFT corner and size in the 960x720 space.

    A sprite object's `position` is instead its BOTTOM-CENTRE anchor (pass sprite= and give x, y as that anchor).
    walk_to=(x, y, facing) or a dict is where the player stands to use it. color/label draw the box when the room has
    no painting yet, so a scenario is playable before the art. animation="glimmer" makes the hotspot sparkle until an
    ANIM(id) stops it. Anything else (layer=, hiding_spot=, screen_feed=...) passes through.
    """
    if sprite is None and not (x >= 0 and y >= 0 and x + w <= 960 and y + h <= 720):
        raise ValueError(f"{id}: hotspot ({x}, {y}, {w}x{h}) runs off the 960x720 canvas")
    d = {"id": id, "name": name, "description": desc, "position": {"x": x, "y": y},
         "size": {"width": w, "height": h}, "visual": {"color": color, "label": label or name},
         "initial_state": state, "initially_visible": visible, "interactions": list(interactions)}
    if animation:
        d["visual"]["animation"] = animation
    if walk_to is not None:
        if isinstance(walk_to, (tuple, list)):
            walk_to = {"x": walk_to[0], "y": walk_to[1], **({"facing": walk_to[2]} if len(walk_to) > 2 else {})}
        d["walk_to"] = walk_to
    if sprite is not None:
        d["sprite"] = sprite
    d.update(extra)
    return d

def U(item_id, then, when=None, **kw):
    """Using an inventory item on the object: I("use_item", ..., item=item_id). `item_id` is the ITEM id, never the
    world object that gave it."""
    return I("use_item", then, when, item=item_id, **kw)

def prop(id, name, x, y, spr, visible=True, desc=None, **extra):
    """Art layered over the painting: an object with a pass-through sprite (sprite(..., pass_through=True)) anchored
    at its BOTTOM-CENTRE x, y and no interactions of its own (the hotspot under it answers the clicks): a state sprite
    (the yo-yo on the horse's ear, the open door), a pose for play_pose, a cat for a pose's steps. extra: layer="floor"
    (under the hero) or "front" (over him), shadow={...}, walk_to=..."""
    d = {"id": id, "name": name, "description": desc or f"{name}.",
         "position": {"x": x, "y": y}, "size": {"width": 10, "height": 10},
         "visual": {"color": "transparent", "label": ""}, "sprite": spr,
         "initial_state": "default", "initially_visible": visible}
    d.update(extra)
    return d

def item(id, name, desc, look, icon=None, icon_file=None, **extra):
    """An inventory item with a Look line (the `examine` interaction). icon= a built-in icon name, icon_file= art."""
    d = {"id": id, "name": name, "description": desc}
    if icon:
        d["icon"] = icon
    if icon_file:
        d["icon_file"] = icon_file
    d["examine"] = [I("look", M(look) if isinstance(look, str) else look)]
    d.update(extra)
    return d

def combo(a, b, result, message, consumes=True, then=None, **extra):
    """A combination: click item a, then item b. consumes=True removes both."""
    d = {"items": [a, b], "result": result, "consumes": consumes, "message": message}
    if then:
        d["then"] = list(then)
    d.update(extra)
    return d

def H(text, when=None, nudge=None, voice=None, nudge_voice=None):
    """A hint. getHint() returns the LAST one whose conditions hold, so order them least to most specific, with the
    unconditional one first. nudge= is shown on the first ask, the answer on the next. voice= / nudge_voice= are clips
    that speak them (an existing clip whose words match exactly is fine)."""
    d = {"text": text}
    if when:
        d["when"] = list(when)
    if nudge:
        d["nudge"] = nudge
    if voice:
        d["voice"] = voice
    if nudge_voice:
        d["nudge_voice"] = nudge_voice
    return d

def sprite(file, frame_width, frame_height, columns=1, rows=1, frame_rate=0, scale=1.0, **kw):
    """An object sprite block. file is relative to the scenario folder ("sprites/tray.png"). kw: loop=False,
    pass_through=True, sync_cycle=..., talk=..., fade_in=..., shadow={...}."""
    d = {"file": file, "frame_width": frame_width, "frame_height": frame_height, "columns": columns, "rows": rows,
         "frame_rate": frame_rate, "scale": scale}
    d.update(kw)
    return d

def depth_at(area, y, x=0.0):
    """The engine's depthScaleAt(): how big the hero is drawn (x his sprite scale) with his feet at (x, y) on a view's
    `walk_area`, both depth_scale forms ({far_y, far, near_y, near} or {far_at, far, near_at, near}) and walk_area
    `scale`. `area` is a walk_area dict, a view dict, or (scenario, view_id). Art scripts size things that stand on the
    floor (a pet's trot, a kneeling pose) with it, read from the scenario, instead of copying the numbers."""
    if isinstance(area, tuple):
        scn, view_id = area
        area = next(v for v in scn["views"] if v["id"] == view_id)
    if "walk_area" in area:
        area = area["walk_area"]
    k = area.get("scale", 1)
    ds = area.get("depth_scale")
    if not ds:
        return k
    if ds.get("far_at") and ds.get("near_at"):
        (fx, fy), (nx, ny) = ds["far_at"], ds["near_at"]
        dx, dy = nx - fx, ny - fy
        if not dx * dx + dy * dy:
            return k
        t = ((x - fx) * dx + (y - fy) * dy) / (dx * dx + dy * dy)
    else:
        if ds.get("far_y") is None or ds.get("near_y") is None or ds["near_y"] == ds["far_y"]:
            return k
        t = (y - ds["far_y"]) / (ds["near_y"] - ds["far_y"])
    t = max(0.0, min(1.0, t))
    return k * (ds["far"] + t * (ds["near"] - ds["far"]))

def light(x, y, radius, color, speed=0.3, amount=0.2, alpha=0.2, phase=None, **kw):
    """One ambient light (view.ambient_lighting.lights): x, y and radius as fractions of the picture, color [r, g, b],
    pulse speed and amount, alpha, and an optional phase so neighbouring lights don't pulse together."""
    d = {"x": x, "y": y, "radius": radius, "color": list(color), "pulse_speed": speed, "pulse_amount": amount,
         "alpha": alpha}
    if phase is not None:
        d["phase"] = phase
    d.update(kw)
    return d

# ── walking effect lists ─────────────────────────────────────────────────────────────────────────────────────────
_CONDITION_KEYS = {"when", "conditions", "done_when", "safe_when", "requires"}

def walk_effects(node, fn, _key=None):
    """Call fn(effect_list) on every list of effects anywhere in the scenario (interactions, dialogue choices,
    conditional branches, delays, on_enter, on_solve, events, combinations...) and replace it with the result.
    A list counts as effects when any element is a dict whose `type` is an engine effect type; condition lists
    (under when/conditions/...) are never touched."""
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if k in _CONDITION_KEYS:
                continue
            node[k] = walk_effects(v, fn, k)
        return node
    if isinstance(node, list):
        items = [walk_effects(v, fn, _key) for v in node]
        if any(isinstance(e, dict) and e.get("type") in EFFECT_TYPES for e in items):
            return fn(items)
        return items
    return node

# ── the cue pass ─────────────────────────────────────────────────────────────────────────────────────────────────
def says(*words):
    """A cue test: a message whose text contains any of these words."""
    return lambda e: e.get("type") == "message" and any(w in e.get("text", "") for w in words)

def shows(obj_id):
    """A cue test: the object is shown."""
    return lambda e: e.get("type") == "show_object" and e.get("object") == obj_id

def effect_is(kind, **fields):
    """A cue test: an effect of this type with these field values (effect_is("set_view", view="yard"))."""
    return lambda e: e.get("type") == kind and all(e.get(k) == v for k, v in fields.items())

class Cues:
    """Sounds on the moments that make them, written once, in one table, instead of on every line.

        cues = Cues()
        cues.add(says("door bangs shut"), "door_slam")
        cues.add(shows("tray"), "slot_clank")
        report = cues.apply(scenario, voice_dir="audio/voice")   # raises if a cue matched nothing

    apply() also turns M(..., sfx=) tags into play_sound effects and M(..., voice="key") tags into voice paths.
    A cue that matches nothing usually means a line was reworded and silently lost its sound, so apply() raises
    (strict=True) or reports it in report["unmatched"].
    """

    def __init__(self):
        self.rules = []

    def add(self, test, sound, name=None):
        """test: a function of one effect dict (says(), shows(), effect_is() or your own). sound: what to play."""
        self.rules.append({"test": test, "sound": sound, "name": name or sound, "hits": 0})
        return self

    def apply(self, scenario, voice_dir=None, strict=True):
        for r in self.rules:
            r["hits"] = 0
        counts = {"sfx_tags": 0, "voice_tags": 0, "cued": 0}

        def pass_list(effects):
            out = []
            for e in effects:
                out.append(e)
                if not isinstance(e, dict):
                    continue
                tag = e.pop("_sfx", None)
                if tag:
                    out.append(SOUND(tag))
                    counts["sfx_tags"] += 1
                key = e.pop("_voice", None)
                if key:
                    if not voice_dir:
                        raise ValueError(f"voice tag {key!r} needs apply(..., voice_dir=...)")
                    e["voice"] = f"{voice_dir.rstrip('/')}/{key}.mp3"
                    counts["voice_tags"] += 1
                for r in self.rules:
                    if r["test"](e):
                        out.append(SOUND(r["sound"]))
                        r["hits"] += 1
                        counts["cued"] += 1
            return out

        walk_effects(scenario, pass_list)
        unmatched = [r["name"] for r in self.rules if not r["hits"]]
        report = {"unmatched": unmatched, "hits": {r["name"]: r["hits"] for r in self.rules}, **counts}
        if strict and unmatched:
            raise ValueError(f"sound cues that matched no line (a reworded line lost its sound): {unmatched}")
        return report

# ── patching (prefer declaring at the object) ────────────────────────────────────────────────────────────────────
def patch(things, test, fn, min_hits=1, what="patch"):
    """Apply fn(x) to every x in `things` where test(x) holds, and fail if fewer than min_hits matched.

    Declaring everything at the object is better; when you must patch by search, this makes a patch that stopped
    matching (a reworded line, a reordered condition) fail loudly instead of silently doing nothing."""
    hits = 0
    for x in things:
        if test(x):
            fn(x)
            hits += 1
    if hits < min_hits:
        raise ValueError(f"{what} matched {hits} time(s), expected at least {min_hits}")
    return hits

# ── output ───────────────────────────────────────────────────────────────────────────────────────────────────────
_PAIR = re.compile(r"\[\s*(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?),\s*(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*\]")

def dumps(scenario):
    """The canonical scenario.json text: indent 2, real UTF-8 (ensure_ascii False), every [x, y] number pair on one
    line (floors and paths stay readable and diffs stay small), and a final newline.

    Raises if a cue tag (_sfx, _voice) was left untranslated: run Cues().apply() before writing."""
    txt = json.dumps(scenario, indent=2, ensure_ascii=False)
    if '"_sfx"' in txt or '"_voice"' in txt:
        raise ValueError("an sfx= or voice= tag was left untranslated: run Cues().apply(scenario) before writing")
    return _PAIR.sub(r"[\1, \2]", txt) + "\n"

def write_json(scenario, path):
    """Write scenario.json in the canonical format (see dumps). Returns the path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dumps(scenario))
    return path
