"""Small builders for Adventure Engine adventure JSON, for an adventure's scripts/build_adventure.py.

Write the adventure as Python with these helpers, then `write_json(adventure, path)`. The script is the source of truth;
never edit the generated JSON by hand. Every helper returns a plain dict in the shape docs/ADVENTURE_SCHEMA.md
describes, so you can always add a field the helper doesn't know with `**kw` or by setting it afterwards.

    from advkit.adventure import *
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
    "DLG", "CH", "SOUND", "ANIM", "START_HIDING", "STOP_HIDING", "pose", "hero_pose", "bare_poses", "play_pose", "pose_step", "lie_down", "steps_seconds",
    "SEQ", "BEAT", "ZOOM", "TRAVERSE", "TRAVERSE_ALONG", "CHAIN", "MOVE_OBJ", "PLAY_ANIM", "CUE", "CLOSEUP", "SET_CHAR", "WIDGET", "CUTSCENE", "CHECKPOINT", "FADE",
    # conditions
    "F", "NF", "ST", "HAS", "NHAS", "INV", "NOT_IN", "ANY", "ALL", "NEAR", "AFTER", "BEFORE", "PHASE", "SHOWN", "GONE",
    # interactions, objects, items, hints, sprites, lights
    "I", "U", "WARNED", "same_as", "answers_like", "fallback_pools", "thin_pools", "POOL_LINES", "drop_shadowed", "shadows", "obj", "prop", "creature", "item", "combo", "H", "sprite", "sprite_file", "sheet", "light", "depth_at",
    # showcase conventions and checks
    "LINE", "voiced", "THEN", "pocket", "score_total", "check_score", "check_views", "DayLoop", "day_loop",
    "password_from_route",
    "design_prompt", "check_painted_keypad", "check_painted_hotspots",
    # passes and output
    "Cues", "says", "shows", "effect_is", "walk_effects", "patch", "dumps", "write_json",
    "EFFECT_TYPES", "CONDITION_TYPES",
]

# Every effect and condition type the engine implements (client/src/engine/AdventureEngine.ts).
EFFECT_TYPES = frozenset("""
message random_message set_flag set_state add_item remove_item set_view open_widget add_noise set_noise show_object
hide_object set_animation show_closeup show_dialogue game_over advance_phase start_hiding stop_hiding play_pose transform_item
trigger_event visual_cue play_sound delay_then conditional_effect set_character equip_item unequip_item add_score
play_animation play_cutscene camera_zoom traverse meter_add meter_set meter_transfer set_checkpoint clear_checkpoint
pursuer_divert pursuer_reset sense sequence move_object
""".split())
CONDITION_TYPES = frozenset("""
flag_is flag_not object_state has_item not_has_item view_is not_in_view noise_above noise_below phase_is time_after
time_before item_count is_hiding not_hiding killer_is widget_solved any_of all_of patrol_near meter_below meter_above
cycle_is patrol_active pursuer_near checkpoint_is object_visible object_hidden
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

def SCORE(score_id, points, bonus=False):
    """add_score: counted once per id, so a repeatable action can't farm points. bonus=True: bonus points (an extra
    off the main path), counted apart from the score and setting.max_score (setting.max_bonus, bonus_format)."""
    d = {"type": "add_score", "id": score_id, "points": points}
    if bonus:
        d["bonus"] = True
    return d

def DELAY(seconds, effects, **kw):
    """delay_then: run `effects` after `seconds` (a death after a fall). kw: chain=True (cancelled by a room change).
    For a staged moment of several beats, timed to its voiced lines, use SEQ instead."""
    d = {"type": "delay_then", "seconds": seconds, "effects": list(effects)}
    d.update(kw)
    return d

def SEQ(*beats, in_view=True, locked=False):
    """sequence: a staged moment, beat by beat (each a BEAT). The first beat runs at once. By default (in_view=True)
    the remaining beats are dropped if the player leaves the room the moment started in, so a conversation, its
    choice box or a voiced line never follows him into the next room (name a view id to tie it to another room).
    in_view=False lets the beats follow him: only for a moment that must finish wherever he is (a death, a deed that
    rides a later beat). Put state changes in the first beat; later beats hold words, sounds and staging.

        SEQ(BEAT(M("Something moves on the feed.", voice="audio/voice/glimpse_1.mp3")),
            BEAT(M("It's at my pod.", voice="audio/voice/glimpse_2.mp3"), after_voice=True, wait=0.4),
            BEAT(ZOOM((480, 360), 1, 1.6), after_voice=True))

    locked=True writes `lock_input: true`: a locked moment even with no locked line in it (a climax in pictures:
    clicks held, its poses part of the moment until their `then` has run).
    """
    d = {"type": "sequence", "beats": list(beats)}
    if locked:
        d["lock_input"] = True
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

def CHAIN(*steps, then=None):
    """Staged moves played one after another: each step (a play_pose or traverse effect) starts once the one before
    it has played to its end, because it is written into that step's `then`; `then` (a list of effects) runs after the
    last. A climb over a ship's side, written flat:

        CHAIN(play_pose(...grab...), TRAVERSE([deck, rail], 0.6, 'rope'), play_pose(...leg over...),
              TRAVERSE([rail, below], 1.0, 'rope'), then=FADE([VIEW('reef')]))

    gives the same JSON as nesting each in the last one's `then` by hand. A step must not have a `then` of its own."""
    if not steps:
        raise ValueError("CHAIN: give at least one step")
    out = list(then) if then is not None else None
    for step in reversed(steps):
        if step.get("type") not in ("play_pose", "traverse"):
            raise ValueError(f"CHAIN: {step.get('type')!r} has no `then` to wait on (play_pose or traverse only)")
        if "then" in step:
            raise ValueError("CHAIN: a step already has a `then`; pass it as the next step or as then=")
        step = dict(step)
        if out is not None:
            step["then"] = out
        out = [step]
    return out[0]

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

def MOVE_OBJ(obj_id, path, seconds=None, speed=None, facing=None, hide_at_end=False, fade_out=None, then=(), size=None):
    """move_object: run a sprite object (an animal, a guard; not the hero) from where it stands along `path`
    ([(x, y), ...] its bottom-centre feet, 960x720) in `seconds` (or at `speed` units a second). facing "left"/"right";
    hide_at_end=True: gone when it arrives, fading over `fade_out` seconds. A cat running off through a doorway:
    [HIDE("cat_sitting"), SHOW("cat_running"), MOVE_OBJ("cat_running", [(740, 610), (775, 585)], 1.2, facing="right",
    hide_at_end=True, fade_out=0.3)]. size=(start, end): the run drawn growing (or shrinking) through the sprite's
    drawn `sizes`, evenly by ratio (a boat coming up a river from far off)."""
    d = {"type": "move_object", "object": obj_id, "path": [list(p) for p in path]}
    if seconds is not None:
        d["seconds"] = seconds
    if speed is not None:
        d["speed"] = speed
    if facing:
        d["facing"] = facing
    if hide_at_end:
        d["hide_at_end"] = True
    if fade_out is not None:
        d["fade_out"] = fade_out
    if size is not None:
        d["size"] = [float(size[0]), float(size[1])]
    if then:
        d["then"] = list(then)
    return d

def PLAY_ANIM(obj_id, frames=None, fps=None):
    """play_animation: restart an object's sprite from its first frame (a one-shot: a line bouncing). frames= (column
    indexes of its sheet) play those once, at fps= (default the sprite's frame_rate), then its own loop again: a
    character's reaction drawn on its idle sheet, a different one per verb."""
    d = {"type": "play_animation", "object": obj_id}
    if frames:
        d["frames"] = [int(f) for f in frames]
        if fps:
            d["fps"] = fps
    return d

def CUE(cue, **kw):
    """visual_cue: "shake", "red_pulse", "flash", "flicker", "dim", "fade_to_black" (kw: seconds=, hold=, color=...)."""
    d = {"type": "visual_cue", "cue": cue}
    d.update(kw)
    return d

def FADE(then, seconds=0.45, hold=0.5, back=0.7):
    """A short dip to black with `then` (a set_view, a room change) run inside the hold, so the change comes up out of
    the black: visual_cue fade_to_black plus a delay_then just past the fade. A played room change, never a cut."""
    return [CUE("fade_to_black", seconds=seconds, hold=hold, fade_back=back), DELAY(round(seconds + 0.1, 3), then)]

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

def DLG(prompt, choices, return_=False, **kw):
    """show_dialogue: a prompt and a list of CH(...) choices. return_=True: a conversation, whose menu comes back after
    each answer's words until the player leaves (ADVENTURE_SCHEMA → Dialogue Choices)."""
    d = {"type": "show_dialogue", "prompt": prompt, "choices": list(choices)}
    if return_:
        d["return"] = True
    d.update(kw)
    return d

# Effects that belong in the answer beat of a spoken choice (words, sounds, staging); everything else is state.
_ANSWER_TYPES = frozenset({"message", "random_message", "show_dialogue", "play_sound", "sequence", "visual_cue",
                           "camera_zoom", "play_animation", "set_animation", "show_closeup", "delay_then"})

def CH(label, then, when=None, say=None, words=None, ends=False, leave=False):
    """One dialogue choice. when= hides it until the conditions hold. In a returning conversation (DLG(..., return_=True)):
    ends=True closes it after this answer; leave=True makes this the way out (Esc picks it; no generic "Goodbye." added).

    A choice is something the hero says. Give say= (his recorded clip, or a voice tag) or words= (what he says, first
    person, when the label isn't it: "[Just nod]" -> "I just nod.") and the choice's `then` becomes a SEQ:
      beat 1: the hero says `words` (else the label, without its quotes) with voice=say, plus every state effect in
              `then` (flags, items, score, views...), so leaving the room never undoes the deed;
      beat 2 (after_voice): the rest of `then` (the other character's answer, sounds, staging), once his line ends.
    say=None with words= is a spoken line whose clip is not recorded yet (it picks up its voice when it is).

        CH("Is there a way out?", [SF("asked_way"), M("Down, where the walls are scratched.", style="telepathic",
           voice="audio/voice/keth_way.mp3")], say="audio/voice/pilot_way_out.mp3")
    """
    if say is not None or words is not None:
        if words is None:
            if label.lstrip().startswith("["):
                raise ValueError(f"CH: {label!r} is an action, not words: give words= (first person: 'I just nod.')")
            words = label.strip().strip('"\u201c\u201d')
        effects = list(then) if isinstance(then, (list, tuple)) else [then]
        state = [e for e in effects if e.get("type") not in _ANSWER_TYPES]
        answer = [e for e in effects if e.get("type") in _ANSWER_TYPES]
        beats = [BEAT(M(words, voice=say), *state)]
        if answer:
            beats.append(BEAT(*answer, after_voice=True))
        then = [SEQ(*beats)]
    d = {"label": label, "then": list(then) if isinstance(then, (list, tuple)) else [then]}
    if when:
        d["when"] = list(when)
    if ends:
        d["ends"] = True
    if leave:
        d["leave"] = True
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

def pose(obj_id, seconds, after=(), one_hero=False):
    """Play a pose: hide the player, show the hidden pass_through sprite object `obj_id` in his place, and after
    `seconds` put it away and bring him back, then run `after`. Give the object `walk_to` so he walks there first.
    one_hero=True names `obj_id` as the hiding pose (start_hiding.object), so the engine puts away a pose shown
    before it (lying on the bunk, then kneeling at the bowl) and the hero is never on screen twice; use it whenever
    the hero has other poses (hero_pose() below; the check: bare_poses())."""
    start = {**START_HIDING, "object": obj_id} if one_hero else dict(START_HIDING)
    return [start, SHOW(obj_id), DELAY(seconds, [HIDE(obj_id), dict(STOP_HIDING), *after])]

def hero_pose(obj_id):
    """The start of a pose held by hand (a pose for a whole conversation, ended by its own stop_hiding): start_hiding
    naming `obj_id` as the hiding pose, then show it. The one-hero form of [START_HIDING, SHOW(obj_id)]."""
    return [{**START_HIDING, "object": obj_id}, SHOW(obj_id)]

def bare_poses(node, prefix=""):
    """The pose sprites shown right after a bare start_hiding (one with no `object`), for sprites whose id starts
    with `prefix` (the hero's poses: "gus_"): the engine can't put away a pose shown before such a one, so the hero
    shows twice. Should be empty; build those poses with pose(..., one_hero=True) or hero_pose()."""
    out = []
    if isinstance(node, list):
        for a, b in zip(node, node[1:]):
            if (isinstance(a, dict) and isinstance(b, dict) and a.get("type") == "start_hiding" and "object" not in a
                    and b.get("type") == "show_object" and str(b.get("object", "")).startswith(prefix)):
                out.append(b["object"])
        for v in node:
            out += bare_poses(v, prefix)
    elif isinstance(node, dict):
        for v in node.values():
            out += bare_poses(v, prefix)
    return out

def pose_step(obj_id, seconds, sound=None, effects=(), at_frame=None):
    """One play_pose step: `obj_id` shown for `seconds`, with `sound` as it shows and `effects` run as it shows, or
    `at_frame` frames of its sheet in (the magnet leaves the shelf as her hand closes): the deed on the pose, never a
    delay_then timed beside it. play_pose(steps=[pose_step("reach", 1.2, effects=[HIDE("magnet")], at_frame=3), ...])."""
    st = {"object": obj_id, "seconds": seconds}
    if sound:
        st["sound"] = sound
    if effects:
        st["effects"] = list(effects)
    if at_frame is not None:
        if not effects:
            raise ValueError(f"step {obj_id}: at_frame without effects")
        st["at_frame"] = at_frame
    return st

def play_pose(obj_id=None, seconds=None, steps=None, also=(), then=(), hide_player=True, instead_of=(), sound=None,
              effects=(), at_frame=None):
    """The play_pose effect (one effect instead of pose()'s start_hiding/show/delay_then chain): show the hidden
    pass_through sprite object `obj_id` in the hero's place for `seconds`, or several in turn with
    steps=[(obj, seconds), ...] or [(obj, seconds, sound), ...] (a sound as that step shows: the creak as the lid
    lifts); `also` are shown for the whole pose (the empty floor under a horse); `instead_of` are hidden for it and
    shown again after (the sleeping cat while her peek plays); `then` runs when it ends. hide_player=False keeps the
    hero drawn (someone else's sequence of sheets: a cat trotting off). sound= with obj_id: a sound as it shows.
    A step can also be a dict or pose_step(obj, seconds, sound=, effects=, at_frame=): effects run as it shows, or at_frame
    frames in; with obj_id, effects= and at_frame= make it a one-step pose that carries them."""
    if (obj_id is None) == (steps is None):
        raise ValueError("play_pose: give obj_id and seconds, or steps")
    e = {"type": "play_pose"}
    if steps is None and sound is None and not effects:
        e.update(object=obj_id, seconds=seconds)
    elif steps is None:
        e["steps"] = [pose_step(obj_id, seconds, sound, effects, at_frame)]
    else:
        e["steps"] = [dict(st) if isinstance(st, dict) else pose_step(*st) for st in steps]
    if also:
        e["also"] = list(also)
    if instead_of:
        e["instead_of"] = list(instead_of)
    if not hide_player:
        e["hide_player"] = False
    if then:
        e["then"] = list(then)
    return e

def _pose_steps(steps):
    """[(obj, seconds), (obj, seconds, sound), {"object": ..., ...}, ...] → the steps' JSON shape (PoseStep)."""
    out = []
    for st in steps:
        if isinstance(st, dict):
            out.append(dict(st))
        else:
            out.append({"object": st[0], "seconds": st[1], **({"sound": st[2]} if len(st) > 2 and st[2] else {})})
    for st in out:
        if not st.get("object") or not (st.get("seconds") or 0) > 0:
            raise ValueError(f"pose step needs an object and seconds above 0: {st}")
    return out

def lie_down(pose_id=None, steps=(), then=(), at=None):
    """start_hiding with its way in (ADVENTURE_SCHEMA → Getting into and out of a hiding pose): he hides at once (and
    stands at `at` when he gets up: (x, y), (x, y, facing) or a dict), each of `steps` ((obj, seconds[, sound]) or
    dicts, the same shape as play_pose steps) shows in his place in turn, then the hiding pose `pose_id` (None: out of
    sight), then `then`, only if he is still hiding in it. Instead of a nest of start_hiding + delay_then +
    IF(is_hiding) timed in hand-counted seconds: what comes "once he is lying" goes in `then`.

        lie_down("gus_lie_back", [("gus_sit_edge", 0.6, "bunk_creak"), ("gus_bunk_swing", 0.4)],
                 then=[SF("eyes_shut")], at=(300, 610, "down"))
    """
    e = {"type": "start_hiding"}
    if pose_id:
        e["object"] = pose_id
    if at is not None:
        if isinstance(at, dict):
            e["at"] = dict(at)
        else:
            e["at"] = {"x": at[0], "y": at[1], **({"facing": at[2]} if len(at) > 2 and at[2] else {})}
    if steps:
        e["steps"] = _pose_steps(steps)
    if then:
        e["then"] = list(then)
    return e

def steps_seconds(effect):
    """How long a pose effect takes before its `then`: a play_pose's seconds (its steps' together) or a start_hiding's
    way in (its steps' together; 0 without). Never time a delay_then to it: put the effects in the pose's `then`."""
    if effect.get("steps"):
        return round(sum(st.get("seconds", 0) for st in effect["steps"]), 6)
    return effect.get("seconds", 0) if effect.get("type") == "play_pose" else 0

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

def SHOWN(obj_id):
    """object_visible: the object is shown now (not hidden, and its visible_with / visible_when hold)."""
    return {"type": "object_visible", "object": obj_id}

def GONE(obj_id):
    """object_hidden: the object is not shown now (hidden, or its visible_with / visible_when don't hold)."""
    return {"type": "object_hidden", "object": obj_id}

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

def WARNED(flag, warn, die, when=(), verb=None, item=None):
    """King's Quest fair danger on one verb: the first careless try only warns (and sets `flag`), the second does it.

    Returns the deadly interaction first (first match wins), then the warning: as (effects, conditions) pairs, or,
    with verb= (and item= for use_item), as two I() interactions ready for an object's list.
        *WARNED("brook_warned", [M("Too quick for me.")], [DIE("Swept Away", "...")], verb="move")
    """
    pairs = [(list(die), [*when, F(flag)]), ([SF(flag), *warn], list(when))]
    if verb is None:
        return pairs
    return [I(verb, then, when=cond, item=item) for then, cond in pairs]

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

def _atoms(conditions, out=None):
    """The atoms of an AND-list of conditions, as canonical JSON: all_of opened, flag_is/flag_not with no value read
    as "true" (as the engine does); any other condition (any_of, negations, ...) is one opaque atom."""
    out = set() if out is None else out
    for c in conditions or []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "all_of":
            _atoms(c.get("conditions"), out)
        elif c.get("type") in ("flag_is", "flag_not"):
            out.add(json.dumps({**c, "value": c.get("value", "true")}, sort_keys=True))
        else:
            out.add(json.dumps(c, sort_keys=True))
    return out

def shadows(earlier, later):
    """True when interaction `earlier`, listed before `later`, always wins over it: the same verb (and item, for
    use_item) and conditions that hold whenever `later`'s do (its atoms are a subset). The engine runs the FIRST
    match, so `later` never runs. The validator's shadowed lint (tools/lint/shadowed.mjs) uses the same rule."""
    if earlier.get("verb") != later.get("verb"):
        return False
    if later.get("verb") == "use_item" and earlier.get("item") != later.get("item"):
        return False
    return _atoms(earlier.get("when")) <= _atoms(later.get("when"))

def drop_shadowed(interactions):
    """The interactions without the ones an earlier one always wins over (they could never run)."""
    keep = []
    for it in interactions:
        if not any(shadows(k, it) for k in keep):
            keep.append(it)
    return keep

def answers_like(own, copied):
    """An object's own interactions, then deep copies of another thing's (a person standing at the bars answers
    Hand and Talk like the bars), leaving out every copy the object's own (or an earlier copy) always wins over: a
    copied Look [bribed] after the object's own Look [bribed] would never run, and the validator would warn.

        obj("shower_kroll", ..., answers_like([I("look", M("Kroll, tapping his baton."), [F("knows_debt")])],
                                              byid["shower_bars"]["interactions"]))
    """
    out = list(own)
    for c in copied:
        if not any(shadows(k, c) for k in out):
            out.append(copy.deepcopy(c))
    return out

NAV_COLOR = "rgba(100,150,255,0.30)"

def obj(id, name, desc, x, y, w, h, interactions=(), state="default", visible=True, color="rgba(180,160,120,0.35)",
        label=None, walk_to=None, sprite=None, animation=None, fallbacks=None, **extra):
    """A world object. x, y, w, h are the hotspot's TOP-LEFT corner and size in the 960x720 space.

    A sprite object's `position` is instead its BOTTOM-CENTRE anchor (pass sprite= and give x, y as that anchor).
    walk_to=(x, y, facing) or a dict is where the player stands to use it. color/label draw the box when the room has
    no painting yet, so an adventure is playable before the art. animation="glimmer" makes the hotspot sparkle until an
    ANIM(id) stops it. fallbacks={"use_item": [...], "hand": "..."} are the object's own catch-all lines for a verb
    or item it has no interaction for (a guard answering any item in his own voice; `{item}` and `{object}` are filled
    in), winning over the view's and setting.fallbacks; see fallback_pools(). Anything else (layer=, hiding_spot=,
    screen_feed=...) passes through.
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
    if fallbacks:
        d["fallbacks"] = fallback_pools(fallbacks, where=id)
    d.update(extra)
    return d

FALLBACK_VERBS = ("look", "move", "hand", "talk", "use_item")

def fallback_pools(pools, where="fallbacks"):
    """An object's `fallbacks`: verb -> list of lines (a single string is one line). Verb pools only: look, move,
    hand, talk, use_item (an object has no `empty`, `self` or `combine`). `{object}` = the object's name and `{item}` =
    the held item's, both lower case; a line with `{item}` is used only with an item in hand. A Look with no
    interaction still says the object's description, so a `look` pool there is rarely heard. A line may be
    `{"text": ..., "voice": clip}` (a recorded take; write its words out, no `{object}`/`{item}`), with an optional
    `react` (`{"object", "frames", "fps"}`: the thing's reaction frames played once as the line is said)."""
    ok = lambda x: (isinstance(x, str) and x.strip()) or (isinstance(x, dict) and isinstance(x.get("text"), str)
                                                       and x["text"].strip() and set(x) <= {"text", "voice", "react"})
    out = {}
    for verb, lines in pools.items():
        if verb not in FALLBACK_VERBS:
            raise ValueError(f"{where}: fallbacks has unknown key {verb!r} (an object takes {', '.join(FALLBACK_VERBS)})")
        lines = [lines] if isinstance(lines, (str, dict)) else list(lines)
        if not lines or not all(ok(x) for x in lines):
            raise ValueError(f"{where}: fallbacks.{verb} needs one or more non-empty lines")
        out[verb] = lines
    return out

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

def creature(id, name, desc, at, look, hand, talk, spr, *, on_enter=None, room=None, flee=None, fly=None, size=(30, 30),
             hide=True, fx=(), stateless=False, enter=None, group=None):
    """A small creature that answers Look, Hand and Talk where the hero stands, and goes off when she reaches for it
    (Ground Rule 25: a living world; Follow the Water's toucan, coatis and butterflies). Returns a list of objects:
    the creature, and its runner when it has one.

    at=      its bottom-centre feet (960x720). spr= its resting sprite (`sheet(...)`, pass_through=False and a hit_min
             so a small animal is clickable; flip=True faces it left). A resting animal that should read as alive
             gets an idle sheet played as a slow `sequence`, mostly its rest frame (e.g. [0]*30 + [1, 1, 0, 2]).
    look, hand, talk= its answers: a line (a string, said as a message) or one effect or a list of effects. Each is
             `in_place`: she answers from where she stands, never walking up a tree to it.
    flee=    ([(x, y), ...], seconds, facing): the way it goes when she reaches for it (a Hand), hidden at its end
             unless hide=False. on_enter (a dict, view id -> effects, that the caller adds to each view's on_enter)
             gets the effects that put it back at `at` the next time she comes in, so a creature leaves no state
             behind for the soft-lock search beyond the room's own visit.
    fly=     another sprite (its flying or running sheet), shown at its spot for the run instead of sliding the
             resting one; it is the `<id>_run` prop.
    hide=False: a path that ends off the frame and stays shown there, so its visibility never changes (a room where
             every move counts would otherwise carry a hidden creature as state).
    room=    the view it lives in (default: its id up to the first underscore).
    fx=      more effects on the Hand (a sound for one that stays put).
    stateless=True: the engine's object `leave`/`enter` (ADVENTURE_SCHEMA → Coming and going) instead of effects: the
             flee is the object's `leave` (on Hand, drawn with `fly`), gone for the rest of the visit and back the next
             time she comes in, with no hide, show or move in the game's state at all (so nothing for the soft-lock
             search, no on_enter and no `<id>_run` prop; `hide` doesn't apply). on_enter is not needed.
    enter=   with stateless=True: ([(x, y), ...], seconds, facing[, sprite]) the way it comes in to `at` each time she
             enters its room (the points before `at`; sprite= the sheet drawn on the way, default `fly`).
    group=   with stateless=True and flee: the ids of a pair or herd it belongs to (itself may be listed): a Hand on any
             one sends the rest off too, each along its own flee path (`leave.with`), so a plural line ("They trot
             off") is true whichever one she reaches for."""
    x, y = at
    room = room or id.split("_")[0]
    facing = "left" if spr.get("flip") else "right"
    line = lambda a: [M(a)] if isinstance(a, str) else ([a] if isinstance(a, dict) else list(a))
    if stateless:
        extra = {}
        if flee:
            path, secs, way = flee
            extra["leave"] = {"path": [list(p) for p in path], "seconds": secs, "facing": way, **({"sprite": fly} if fly else {})}
            mates = [g for g in (group or ()) if g != id]
            if mates:
                extra["leave"]["with"] = mates
        elif group:
            raise ValueError(f"creature {id}: group= needs flee= (the way it goes)")
        if enter:
            path, secs, way, *rest = enter
            espr = rest[0] if rest else fly
            extra["enter"] = {"path": [list(p) for p in path], "seconds": secs, "facing": way, **({"sprite": espr} if espr else {})}
        return [obj(id, name, desc, x, y, *size, [
            I("look", line(look), in_place=True),
            I("hand", [*line(hand), *fx], in_place=True),
            I("talk", line(talk), in_place=True),
        ], sprite=spr, look_range=False, walk_to=False, **extra)]
    if enter or group:
        raise ValueError(f"creature {id}: {'enter' if enter else 'group'}= needs stateless=True")
    if on_enter is None:
        raise ValueError(f"creature {id}: on_enter= (a dict, view id -> effects) is needed unless stateless=True")
    away = []
    if flee:
        path, secs, way = flee
        runner = f"{id}_run" if fly else id
        away = ([HIDE(id), SHOW(runner)] if fly else []) + [MOVE_OBJ(runner, path, secs, facing=way, hide_at_end=hide)]
        on_enter.setdefault(room, []).extend(
            [SHOW(id), MOVE_OBJ(id, [at], 0, facing=facing)]
            + ([HIDE(runner), MOVE_OBJ(runner, [at], 0, facing=facing)] if fly else []))
    objs = [obj(id, name, desc, x, y, *size, [
        I("look", line(look), in_place=True),
        I("hand", [*line(hand), *fx, *away], in_place=True),
        I("talk", line(talk), in_place=True),
    ], sprite=spr, look_range=False, walk_to=False)]
    if fly:
        objs.append(prop(f"{id}_run", name, x, y, fly, visible=False))
    return objs

POOL_LINES = 3   # a catch-all pool's lines by default (thin_pools): one line said on four things reads as a canned answer

def item(id, name, desc, look, icon=None, icon_file=None, fallback=None, **extra):
    """An inventory item with a Look line (the `examine` interaction). icon= a built-in icon name, icon_file= art.
    fallback= the item's own catch-all for things it doesn't fit: a line or a list of lines (a pool, said without a
    repeat until each has been said; write POOL_LINES or more, in the hero's voice, with no {object} if it may be
    said on bare ground), stored as a list."""
    d = {"id": id, "name": name, "description": desc}
    if icon:
        d["icon"] = icon
    if icon_file:
        d["icon_file"] = icon_file
    d["examine"] = [I("look", M(look) if isinstance(look, str) else look)]
    if fallback is not None:
        d["fallback"] = [fallback] if isinstance(fallback, (str, dict)) else list(fallback)
    d.update(extra)
    return d

def thin_pools(adventure, min_lines=POOL_LINES):
    """The catch-all pools with fewer than `min_lines` lines: each item's `fallback` and the setting's and views' verb
    pools (`use_item`, `hand`, `talk`, `look`, `move`), as ["items.lighter.fallback: 1 line", ...]. A generator prints
    it (or asserts it is empty) so no pool is one line said on every thing a player tries first (Follow the Water's
    first-room panel, round 3: the lighter's one line, eight times in the first room)."""
    out = []
    for it in adventure.get("items", []):
        fb = it.get("fallback")
        if isinstance(fb, list) and 0 < len(fb) < min_lines:
            out.append(f"items.{it['id']}.fallback: {len(fb)} line{'s' if len(fb) != 1 else ''}")
    nodes = [("setting", adventure.get("setting", {}).get("fallbacks"))]
    nodes += [(f"views.{v['id']}", v.get("fallbacks")) for v in adventure.get("views", [])]
    for where, pools in nodes:
        for verb, lines in (pools or {}).items():
            if verb in FALLBACK_VERBS and isinstance(lines, list) and 0 < len(lines) < min_lines:
                out.append(f"{where}.fallbacks.{verb}: {len(lines)} line{'s' if len(lines) != 1 else ''}")
    return out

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
    """An object sprite block. file is relative to the adventure folder ("sprites/tray.png"). kw: loop=False,
    pass_through=True, sync_cycle=..., talk=..., fade_in=..., shadow={...}."""
    d = {"file": file, "frame_width": frame_width, "frame_height": frame_height, "columns": columns, "rows": rows,
         "frame_rate": frame_rate, "scale": scale}
    d.update(kw)
    return d

def sprite_file(path, columns=1, rows=1, frame_rate=0, scale=1.0, root=None, **kw):
    """sprite() with the frame size read from the picture: frame_width = image width // columns, frame_height = image
    height // rows (floor, as the engine cuts a sheet whose width isn't a whole multiple). path is relative to the
    adventure folder ("sprites/hunter_drone.png"); root is that folder (default: the current directory). So a sheet that
    is re-keyed or re-cut never leaves stale, hand-copied sizes in the generator. Same output shape as sprite()."""
    from PIL import Image
    full = path if os.path.isabs(path) else os.path.join(root or os.getcwd(), path)
    if not os.path.exists(full):
        raise FileNotFoundError(f"sprite_file: {full} not found (pass root= the adventure folder)")
    if columns < 1 or rows < 1:
        raise ValueError(f"sprite_file: columns and rows must be >= 1 ({path}: {columns}x{rows})")
    with Image.open(full) as im:
        w, h = im.size
    if w < columns or h < rows:
        raise ValueError(f"sprite_file: {path} is {w}x{h}, too small for {columns}x{rows} frames")
    return sprite(path, w // columns, h // rows, columns=columns, rows=rows, frame_rate=frame_rate, scale=scale, **kw)

def sheet(path, root=None, at=False, **overrides):
    """sprite() from the sheet's sidecar (advkit.sprites.save_sheet or run_sheet wrote it beside the picture):
    sheet("sprites/tilly_tug.png") reads sprites/tilly_tug.json, so the frame size, columns, rows, frame rate and
    scale are the art script's own numbers, never copied off its printout. overrides win (loop=False, scale=0.4).
    root is the adventure folder (default: the current directory). at=True returns (block, position) with the
    sidecar's anchor as {"x", "y"} (an object's position: a sprite stands on its bottom-centre)."""
    base = root or os.getcwd()
    full = path if os.path.isabs(path) else os.path.join(base, path)
    side = os.path.splitext(full)[0] + ".json"
    if not os.path.exists(side):
        raise FileNotFoundError(f"sheet: {side} not found (write it with advkit.sprites.save_sheet)")
    with open(side, encoding="utf-8") as f:
        meta = json.load(f)
    missing = [k for k in ("frame_width", "frame_height") if not isinstance(meta.get(k), (int, float))]
    if missing:
        raise ValueError(f"sheet: {side} has no {', '.join(missing)}")
    rel = meta.get("file") or os.path.relpath(full, base).replace(os.sep, "/")
    nums = ("frame_width", "frame_height", "columns", "rows", "frame_rate", "scale")
    extra = {k: v for k, v in meta.items() if k not in nums + ("file", "anchor", "order")}
    block = sprite(rel, meta["frame_width"], meta["frame_height"], columns=meta.get("columns", 1),
                   rows=meta.get("rows", 1), frame_rate=meta.get("frame_rate", 0), scale=meta.get("scale", 1.0),
                   **extra)
    block.update(overrides)
    if not at:
        return block
    if not meta.get("anchor"):
        raise ValueError(f"sheet: {side} has no anchor (save_sheet(..., anchor=[x, y]))")
    x, y = meta["anchor"]
    return block, {"x": round(x), "y": round(y)}

def depth_at(area, y, x=0.0):
    """The engine's depthScaleAt(): how big the hero is drawn (x his sprite scale) with his feet at (x, y) on a view's
    `walk_area`, both depth_scale forms ({far_y, far, near_y, near} or {far_at, far, near_at, near}) and walk_area
    `scale`. `area` is a walk_area dict, a view dict, or (adventure, view_id). Art scripts size things that stand on the
    floor (a pet's trot, a kneeling pose) with it, read from the adventure, instead of copying the numbers."""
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
    """Call fn(effect_list) on every list of effects anywhere in the adventure (interactions, dialogue choices,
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
        report = cues.apply(adventure, voice_dir="audio/voice")   # raises if a cue matched nothing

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

    def apply(self, adventure, voice_dir=None, strict=True):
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

        walk_effects(adventure, pass_list)
        unmatched = [r["name"] for r in self.rules if not r["hits"]]
        report = {"unmatched": unmatched, "hits": {r["name"]: r["hits"] for r in self.rules}, **counts}
        if strict and unmatched:
            raise ValueError(f"sound cues that matched no line (a reworded line lost its sound): {unmatched}")
        return report

# ── showcase conventions (Tilly's, shared): a line by clip, a deed after the line, items with art, the checks ──
def LINE(text, clip=None, lock=False, voice_dir="audio/voice"):
    """A line in the hero's voice, by clip name: `voice` = <voice_dir>/<clip>.mp3 (or none). lock=True keeps clicks
    off the picture while it plays (a line the player must hear: the opening, a pose, the catch)."""
    d = M(text, voice=f"{voice_dir}/{clip}.mp3") if clip else M(text)
    if lock:
        d["lock_input"] = True
    return d

def voiced(line, voices=()):
    """Whether a line has a recording: its own `voice`, or one `voices` (voices.json: exact text -> clip) attaches."""
    return bool(line.get("voice") or line.get("text") in voices)

def THEN(line, *effects, voices=(), gap=0.4):
    """The line, then `effects` once it has been said: after its recording ends (+ `gap`) when it is voiced (its own
    voice, or its text in `voices`, the voices.json map advkit.voice.attach() will apply), else after its reading
    time (advkit.voice.reading_seconds, the engine's own estimate). Never a number timed to a clip, so a re-recorded
    take re-times itself. A SEQ: the deed waits, the room can't be left mid-line with it pending (in_view)."""
    from .voice import reading_seconds
    if voiced(line, voices):
        return SEQ(BEAT(line), BEAT(*effects, after_voice=True, wait=gap))
    return SEQ(BEAT(line), BEAT(*effects, wait=round(reading_seconds(line["text"]) + gap, 1)))

def after_line(line, *effects, voices=(), gap=0.4):
    """A BEAT for the middle of a SEQ: `effects` once `line` (the beat before's line) has been said, after its
    recording (+ `gap`) when it is voiced, else after its reading time. THEN's rule for one beat of a longer moment:

        SEQ(BEAT(hi), after_line(hi, grandpa_answer, voices=VOICES), after_line(grandpa_answer, SF("done")))
    """
    from .voice import reading_seconds
    if voiced(line, voices):
        return BEAT(*effects, after_voice=True, wait=gap)
    return BEAT(*effects, wait=round(reading_seconds(line["text"]) + gap, 1))

def pocket(id, name, desc, icon, look, folder="items", fallback=None):
    """An item with its own art at <folder>/<id>.png and a built-in `icon` as the fallback (fallback= its catch-all
    lines, as item())."""
    return item(id, name, desc, look, icon=icon, icon_file=f"{folder}/{id}.png", fallback=fallback)

def _scoped_nodes(adventure, prefix="", exclude=None):
    """Every dict in the game, or with `prefix` only the views starting with it (minus `exclude` prefixes), their
    objects, and the game-wide parts (events, phases, items, combinations, patrols, cutscenes)."""
    out = []
    def deep(n):
        if isinstance(n, dict):
            out.append(n)
            for x in n.values():
                deep(x)
        elif isinstance(n, list):
            for x in n:
                deep(x)
    if not prefix and not exclude:
        deep(adventure)
        return out
    skip = tuple(exclude or ())
    objs = {o["id"]: o for o in adventure.get("objects") or []}
    for v in adventure.get("views") or []:
        if not v["id"].startswith(prefix) or (skip and v["id"].startswith(skip)):
            continue
        deep(v)
        for oid in v.get("objects") or []:
            if oid in objs:
                deep(objs[oid])
    for key in ("events", "phases", "items", "combinations", "patrols"):
        deep(adventure.get(key) or [])
    deep((adventure.get("setting") or {}).get("cutscenes") or {})
    return out


def deaths(adventure, prefix="", exclude=None):
    """The ways to die, for the card: the distinct death cards (a lose game_over's title, else its reason)."""
    return {n.get("title") or n.get("reason") for n in _scoped_nodes(adventure, prefix, exclude)
            if n.get("type") == "game_over" and str(n.get("result", "")).lower() != "win"}


def card_counts(adventure, prefix="", exclude=None):
    """The card's numbers, counted from the built game (never typed): {"VOICED", "LINES" (each different line once,
    as `voice.py --report`'s headline), "VOICED_ALL", "LINES_ALL" (every place a line is said, the whole file, as the
    report's first line counts them), "DEATHS", "MAX_SCORE", "PAINTINGS"} as ints; the rest scoped like
    coverage_total (`prefix`, `exclude` view prefixes)."""
    from . import voice as _voice
    v, t = _voice.coverage_total(adventure, prefix, list(exclude) if exclude else None)
    lines = [(n.get(tk), n.get(vk)) for tk, vk, n in _voice._lines(adventure, [])]
    views = [w for w in adventure.get("views") or [] if w["id"].startswith(prefix)
             and not (exclude and w["id"].startswith(tuple(exclude)))]
    return {"VOICED": v, "LINES": t, "VOICED_ALL": sum(1 for _, c in lines if c), "LINES_ALL": len(lines),
            "DEATHS": len(deaths(adventure, prefix, exclude)), "MAX_SCORE": (adventure.get("setting") or {}).get("max_score", 0),
            "PAINTINGS": len({w.get("background_file") for w in views if w.get("background_file")})}


def fill_made_stats(adventure, words=None, prefix="", exclude=None):
    """Replace the placeholders in metadata.made_stats (each stat's "n" and "label") with card_counts(), so the About
    panel's numbers can't go stale: {"n": "DEATHS", "label": "ways to die"} -> {"n": "11", ...}. `words` adds or
    overrides placeholders with your own strings, e.g. {"VOICED_LABEL": "of 781 lines voiced"}; numbers are written
    with thousands commas. Returns the counts."""
    c = card_counts(adventure, prefix, exclude)
    table = {k: f"{x:,}" for k, x in c.items()}
    table.update(words or {})
    for st in (adventure.get("metadata") or {}).get("made_stats") or []:
        for k in ("n", "label"):
            if isinstance(st.get(k), str) and st[k] in table:
                st[k] = table[st[k]]
    return c


def score_total(adventure, bonus=False):
    """The points on offer: every add_score id once (a score given in two places counts once, like the engine).
    bonus=True: the bonus points instead (add_score with `bonus: true`, never part of max_score)."""
    found = {}
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "add_score" and bool(node.get("bonus") is True) == bonus:
                found[node["id"]] = node["points"]
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(adventure)
    return sum(found.values())

def check_score(adventure):
    """Raise unless setting.max_score is exactly the points on offer (the win card's "n of N" must be reachable), and
    setting.max_bonus, when set or when there are bonus points, exactly the bonus points on offer."""
    total, said = score_total(adventure), adventure.get("setting", {}).get("max_score")
    if said != total:
        raise AssertionError(f"max_score {said} != the points on offer, {total}")
    extra, said_extra = score_total(adventure, bonus=True), adventure.get("setting", {}).get("max_bonus")
    if (extra or said_extra is not None) and said_extra != extra:
        raise AssertionError(f"max_bonus {said_extra} != the bonus points on offer, {extra}")
    return total

def password_from_route(adventure, route, id, title, code, reveal_when=None, repo=None, seen=False):
    """A setting.passwords entry whose state is the one a player reaches by playing `route` (route.json steps:
    tools/playthrough/README.md) from the start, replayed through the real engine (route-check.mjs --state): flags,
    object states, shown and hidden things, animations, the points by id (so none is earned twice), items, and a
    set_view last. Never a hand-typed list: a puzzle change (a new flag, a renamed state) changes the code's state with
    it, and a route a player can no longer take fails the build. With `reveal_when`, the build also fails unless it
    holds where the route ends (the code is shown where it starts). `seen=True` adds `seen_views`: the rooms the route
    has been in, so the exit hints after the code name the rooms a player who got there has seen. `adventure` is the
    dict being built (its own passwords are not read)."""
    import subprocess
    import tempfile
    repo = repo or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    with tempfile.TemporaryDirectory() as tmp:
        sp, rp = os.path.join(tmp, "adventure.json"), os.path.join(tmp, "route.json")
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(adventure, f)
        with open(rp, "w", encoding="utf-8") as f:
            json.dump(list(route), f)
        cmd = ["node", os.path.join(repo, "tools", "playthrough", "route-check.mjs"), sp, rp, "--state"]
        if reveal_when:
            cmd += ["--reveal", json.dumps(reveal_when)]
        if seen:
            cmd += ["--seen-views"]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=repo)
    if r.returncode != 0:
        raise AssertionError(f"password {id}: {(r.stderr or r.stdout).strip()}")
    out = json.loads(r.stdout)
    p = {"id": id, "title": title, "code": code, "effects": out["effects"] if seen else out}
    if seen and out["seen_views"]:
        p["seen_views"] = out["seen_views"]
    if reveal_when:
        p["reveal_when"] = list(reveal_when)
    return p

def check_views(adventure):
    """Raise unless every object is listed by exactly one view and every view lists only objects that exist (an
    object left out of every view is silently never drawn)."""
    ids = [o["id"] for o in adventure.get("objects", [])]
    listed = [oid for v in adventure.get("views", []) for oid in v.get("objects", [])]
    missing = sorted(set(ids) - set(listed))
    unknown = sorted(set(listed) - set(ids))
    twice = sorted({x for x in listed if listed.count(x) > 1})
    if missing or unknown or twice:
        raise AssertionError(f"objects in no view: {missing}; listed but not defined: {unknown}; in two views: {twice}")
    return len(ids)

_NUMBER_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()

def design_prompt(design_md, heading):
    """The picture prompt under the design doc's heading that starts with `heading` ("### 1."): the backquoted text
    of its first "Prompt" line. `design_md` is a path or the doc's text. Raises if there is none."""
    text = open(design_md, encoding="utf-8").read() if os.path.exists(str(design_md)) else design_md
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(heading)), None)
    if start is None:
        raise ValueError(f"design doc: no heading starting {heading!r}")
    for l in lines[start + 1:]:
        if l.startswith("#"):
            break
        m = re.search(r"Prompt\*{0,2}:?\*{0,2}:?\s*`([^`]+)`", l)
        if m:
            return m.group(1)
    raise ValueError(f"design doc: no prompt under {heading!r}")

def check_painted_keypad(prompt, widget):
    """Raise unless a painting's prompt describes the keypad as built (the painted facts written back into the
    prompt, ART_GUIDE -> Painted Facts): the number of keys (as a word or a digit) and every key's name (its
    colour) must appear in it. `widget` is the puzzle_widgets entry (config.keys: [{value, label?}]). Tilly's
    prompt once asked for six buttons while the painting, and the lock, had eight."""
    keys = widget.get("config", {}).get("keys", [])
    low = prompt.lower()
    n = len(keys)
    missing = []
    if not (re.search(rf"\b{n}\b", low) or (n < len(_NUMBER_WORDS) and re.search(rf"\b{_NUMBER_WORDS[n]}\b", low))):
        missing.append(f"{n} keys")
    for name in dict.fromkeys(str(k.get("value", k.get("label", ""))).lower() for k in keys):
        if name and name not in low:
            missing.append(name)
    if missing:
        raise AssertionError(f"the prompt doesn't describe {widget.get('id')} as built: missing {', '.join(missing)}"
                             " (rewrite the prompt in design.md to what was painted)")
    return n

def _thing_words(x):
    x = re.sub(r"[_\-]+", " ", str(x).lower())
    x = re.sub(r"[^a-z0-9' ]+", " ", x)
    return " ".join(w for w in x.split() if w not in ("the", "a", "an"))

def check_painted_hotspots(painted, adventure, view):
    """Raise unless every painted thing has an object in the view (review panels found painted things the player
    could click but nothing answered: Tilly round 6). `painted` lists what the painting shows (from its prompt in
    design.md): each entry is a name ("toy boat"), or a tuple/list of names for one thing ("toy chest", "chest").
    A thing matches an object listed in `view` when its words equal the object's id or name, or appear as whole words
    in either ("lantern" matches "Old Lantern" and "lantern_hook"); case, underscores and "the" don't matter.
    Returns {thing: object id}."""
    v = next((x for x in adventure.get("views", []) if x.get("id") == view), None)
    if v is None:
        raise AssertionError(f"no view {view!r} in the adventure")
    objs = {o["id"]: o for o in adventure.get("objects", [])}
    shown = [objs[i] for i in v.get("objects", []) if i in objs]
    found, missing = {}, []
    for thing in painted:
        names = [thing] if isinstance(thing, str) else list(thing)
        hit = None
        for n in names:
            w = _thing_words(n)
            if not w:
                continue
            for o in shown:
                for k in (o["id"], o.get("name", "")):
                    kw = _thing_words(k)
                    if kw == w or re.search(rf"(^| ){re.escape(w)}( |$)", kw):
                        hit = o["id"]
                        break
                if hit:
                    break
            if hit:
                break
        if hit:
            found[names[0]] = hit
        else:
            missing.append(" / ".join(map(str, names)))
    if missing:
        raise AssertionError(f"{view}: painted but no hotspot for {', '.join(missing)} (give each an obj() with a look"
                             " line, or take it out of the painting's prompt)")
    return found

# ── a day loop: parts of the day, a rotating schedule, nights ──────────────────────────────────────────────────
class DayLoop:
    """A multi-room game that runs on days (Blackmarsh's pattern, declared once): each day goes through `slots`
    (parts of the day, e.g. morning, evening, night), and the days rotate through `schedule` (what is on: yard day,
    shower day...). Two flags hold it: `time_flag` = the slot, `sched_flag` = today's schedule entry. Rooms and
    people open by slot and day (when()), the hero moves the clock on (to(), sleep()), and the status chip says
    where in the loop he is (status_line()).

    Why it keeps a game soft-lock free: whatever a slot or a day gates comes round again within one cycle
    (len(slots) x len(schedule) steps, cycle()), as long as every slot has a way on (a door, a bunk) and nothing
    else writes the two flags. Flags that matter only for a day (went out, ate) are put back at the wake (`daily`),
    so a day's leftovers never split the rest of the game in two (and the soft-lock search stays small).

        day = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers"),
                      daily={"went_out": "false", "ate": "false"},
                      on_enter={"morning": [SS("tray", "full"), SHOW("tray")], "night": [VIEW("cell_night")]},
                      labels={"morning": "Morning", "evening": "Evening", "night": "Night"},
                      day_labels={"yard": "Yard day", "showers": "Shower day"})
        adventure["setting"]["flags"] = {**day.flags(), ...}              # the first day: morning, yard
        # counter="day": a day number for the chip (day.counter_text() -> "Day {flag:day}"), +1 at every wake
        I("hand", day.to("evening", SF("went_out")), day.when("morning", "yard"))   # the door, on yard days
        I("hand", day.sleep(M("Lights out.")), day.when("night"))                   # the bunk: on to tomorrow
        adventure["setting"]["status_line"] = day.status_line(extra=[([F("went_out", "false")], "knock to go out")])

    Effects are plain lists (splice them: [*day.to("evening"), ...]); conditions are lists for `when`.
    """

    def __init__(self, slots=("morning", "evening", "night"), schedule=("odd", "even"), time_flag="time",
                 sched_flag="sched", daily=None, on_enter=None, on_wake=(), labels=None, day_labels=None,
                 wake_order=("daily", "rotate", "time"), counter=None):
        if len(set(slots)) != len(slots) or not slots:
            raise ValueError("DayLoop: slots must be distinct and not empty")
        if len(set(schedule)) != len(schedule) or not schedule:
            raise ValueError("DayLoop: schedule entries must be distinct and not empty")
        self.slots, self.schedule = tuple(slots), tuple(schedule)
        self.time_flag, self.sched_flag = time_flag, sched_flag
        self.daily = dict(daily or {})
        self.on_enter = {k: list(v) for k, v in (on_enter or {}).items()}
        bad = set(self.on_enter) - set(self.slots)
        if bad:
            raise ValueError(f"DayLoop: on_enter names no slot: {sorted(bad)}")
        self.on_wake = list(on_wake)
        self.labels = {s: s.capitalize() for s in self.slots} | dict(labels or {})
        self.day_labels = {d: d.capitalize() for d in self.schedule} | dict(day_labels or {})
        if sorted(wake_order) != ["daily", "rotate", "time"]:
            raise ValueError("DayLoop: wake_order is an order of 'daily', 'rotate' and 'time'")
        self.wake_order = tuple(wake_order)
        # `counter`: a flag that counts the days (1 on the first, +1 at every wake: set_flag `add`), shown with
        # counter_text() in a status line. Never read it in a condition: then the soft-lock proof never sees it.
        self.counter = counter

    # conditions
    def when(self, slot=None, day=None):
        """Conditions: the slot is `slot` (a name or a tuple of names) and today is `day` (likewise). None: any."""
        out = []
        for flag, val, known in ((self.time_flag, slot, self.slots), (self.sched_flag, day, self.schedule)):
            if val is None:
                continue
            vals = (val,) if isinstance(val, str) else tuple(val)
            unknown = [v for v in vals if v not in known]
            if unknown:
                raise ValueError(f"DayLoop.when: {unknown} not in {known}")
            out.append(F(flag, vals[0]) if len(vals) == 1 else ANY(*[F(flag, v) for v in vals]))
        return out

    # effects
    def flags(self, slot=None, day=None):
        """The initial flags: the first slot of the first day (or the ones named), and the daily flags' values."""
        return {self.time_flag: slot or self.slots[0], self.sched_flag: day or self.schedule[0], **self.daily,
                **({self.counter: "1"} if self.counter else {})}

    def counter_text(self, label="Day"):
        """The day number for a status line: "Day {flag:day}" (the engine fills it in)."""
        if not self.counter:
            raise ValueError("DayLoop.counter_text: no counter flag (DayLoop(counter=...))")
        return f"{label} {{flag:{self.counter}}}"

    def to(self, slot, *extra):
        """Effects: move the clock to `slot` today (its on_enter effects follow), then `extra`. To go past the last
        slot use sleep()."""
        if slot not in self.slots:
            raise ValueError(f"DayLoop.to: {slot!r} not in {self.slots}")
        return [SF(self.time_flag, slot), *self.on_enter.get(slot, []), *_flat(extra)]

    def next(self, *extra):
        """Effects: on to the next slot (from the last one: the next day, as sleep()). One IF per slot."""
        chain = None
        for i in range(len(self.slots) - 1, -1, -1):
            s = self.slots[i]
            step = self.to(self.slots[i + 1]) if i + 1 < len(self.slots) else self._wake()
            chain = [IF([F(self.time_flag, s)], step, chain)] if chain else [IF([F(self.time_flag, s)], step)]
        return [*chain, *_flat(extra)]

    def _rotate(self):
        n = len(self.schedule)
        if n == 1:
            return []
        chain = None
        for i in range(n - 2, -1, -1):
            step = [SF(self.sched_flag, self.schedule[i + 1])]
            chain = [IF([F(self.sched_flag, self.schedule[i])], step, chain or [SF(self.sched_flag, self.schedule[0])])]
        return chain

    def _wake(self):
        parts = {"daily": [SF(k, v) for k, v in self.daily.items()], "rotate": self._rotate(),
                 "time": self.to(self.slots[0])[:1]}
        count = [{"type": "set_flag", "flag": self.counter, "add": 1}] if self.counter else []
        return [*[e for k in self.wake_order for e in parts[k]], *count, *self.on_wake, *self.on_enter.get(self.slots[0], [])]

    def sleep(self, *extra):
        """Effects: the night is over: the daily flags are put back, the schedule turns to the next day, the clock
        goes to the first slot (its on_enter, after the `on_wake` effects), then `extra` (the morning's lines)."""
        return [*self._wake(), *_flat(extra)]

    # interactions
    def bunk(self, verb="hand", lines=None, stage=None, when=(), **kw):
        """Interactions that move the clock on, one per slot (put them on the bunk, a clock, a door home): from each
        slot to the next, from the last to the next morning (sleep()). `lines` ({slot: effects}) go first, `stage`
        (a function: effects -> effects) wraps the move (lie down, fade to black, then the move), `when` is added to
        every one. Spread them into the object's interactions after its special cases (the first match wins)."""
        lines = lines or {}
        out = []
        for i, s in enumerate(self.slots):
            step = self.to(self.slots[i + 1]) if i + 1 < len(self.slots) else self.sleep()
            step = stage(step) if stage else step
            out.append(I(verb, [*_flat([lines.get(s, [])]), *step], [*self.when(s), *when], **kw))
        return out

    def gates(self, rooms):
        """Per-room conditions: {room: (slot, day)} (either may be None: any; a tuple of names: any of them) ->
        {room: conditions}. Use them on the door that leads there and on the room's own events."""
        return {room: self.when(*(spec if isinstance(spec, (list, tuple)) else (spec,)))
                for room, spec in rooms.items()}

    # the status chip, piece by piece
    def status_entries(self, slots=None, extra=(), tomorrow=False, fallback=False, sep=" · ", tomorrow_labels=None):
        """setting.status_line entries for some slots (a name or a tuple; None: all), in an order a generator can
        splice between its own entries: first every `extra` entry ((conditions, text) pairs, "Morning · Yard day:
        knock to go out"), then "Morning · Yard day" for each slot and day (with `tomorrow`: "Evening · Tomorrow:
        showers", so a wait never looks like a mistake), then, with `fallback`, a bare "Evening" per slot.
        `tomorrow_labels` ({day: text}) words the "Tomorrow:" part (default: the day label in lower case)."""
        slots = self.slots if slots is None else ((slots,) if isinstance(slots, str) else tuple(slots))
        tl = {d: self.day_labels[d].lower() for d in self.schedule} | dict(tomorrow_labels or {})
        text = {(s, d): (f"{self.labels[s]}{sep}Tomorrow: {tl[self.tomorrow(d)]}" if tomorrow
                         else f"{self.labels[s]}{sep}{self.day_labels[d]}") for s in slots for d in self.schedule}
        out = [{"when": self.when(s, d) + list(conds), "text": f"{text[s, d]}: {more}"}
               for conds, more in extra for s in slots for d in self.schedule]
        out += [{"when": self.when(s, d), "text": text[s, d]} for s in slots for d in self.schedule]
        if fallback:
            out += [{"when": self.when(s), "text": self.labels[s]} for s in slots]
        return out

    # the plan
    def cycle(self):
        """Every (slot, day) in the order the loop visits them, starting from the first: one full cycle."""
        return [(s, d) for d in self.schedule for s in self.slots]

    def tomorrow(self, day):
        return self.schedule[(self.schedule.index(day) + 1) % len(self.schedule)]

    def status_line(self, extra=(), tomorrow_from=None, goals=(), sep=" · ", tomorrow_labels=None):
        """setting.status_line entries for the loop: "Morning · Yard day" for every slot and day; from the slot
        `tomorrow_from` on (e.g. "evening"), "Evening · Tomorrow: showers" instead, so a wait never looks like a
        mistake. `extra`: (conditions, text) pairs added to a slot's text when they hold ("Morning · Yard day:
        knock to go out"), checked first. `goals`: (conditions, text) pairs, the furthest goal first; each entry is
        repeated per goal with " · <goal>" after it, so the chip also says what to do next. `tomorrow_labels`
        ({day: text}) words the "Tomorrow:" part (default: the day label in lower case)."""
        tl = {d: self.day_labels[d].lower() for d in self.schedule} | dict(tomorrow_labels or {})
        later = self.slots[self.slots.index(tomorrow_from):] if tomorrow_from else ()
        base = []
        for s in self.slots:
            for d in self.schedule:
                when = self.when(s, d)
                text = (f"{self.labels[s]}{sep}Tomorrow: {tl[self.tomorrow(d)]}"
                        if s in later else f"{self.labels[s]}{sep}{self.day_labels[d]}")
                for conds, more in extra:
                    base.append({"when": when + list(conds), "text": f"{text}: {more}"})
                base.append({"when": when, "text": text})
        # extra entries first (more specific), keeping slot order
        base.sort(key=lambda e: 0 if len(e["when"]) > 2 else 1)
        out = [{"when": list(g) + e["when"], "text": f"{e['text']}{sep}{t}"} for g, t in goals for e in base]
        return out + base

def status_line(times, goals=(), prefix=None, first=(), sep=" · "):
    """setting.status_line from the time of day and the next goal: every `times` entry ({when, text}: DayLoop's
    status_entries(), or your own) once per goal with " · <goal>" after it, the furthest goal first (the engine shows
    the first entry that holds), then the bare times. A goal is (conditions, text), or (conditions, text, times) to
    pair it with other time entries (the escape night: no "Tomorrow: showers" beside "Out tonight"). `prefix` goes
    before every one of those ("Day {flag:day}": DayLoop.counter_text()); `first` are (conditions, text) entries put
    ahead of everything as they are ("Dawn · Free" once he is out).

        status_line(day.status_entries(), goals=[([F("sock_got")], "Out tonight", plain), ([F("bribed")], "Signal")],
                    prefix=day.counter_text(), first=[([F("escaped")], "Dawn · Free")])
    """
    out = []
    for goal in goals:
        conds, text, ts = goal[0], goal[1], (goal[2] if len(goal) > 2 else times)
        out += [{"when": list(conds) + list(t["when"]), "text": f"{t['text']}{sep}{text}"} for t in ts]
    out += [{"when": list(t["when"]), "text": t["text"]} for t in times]
    if prefix:
        for e in out:
            e["text"] = f"{prefix}{sep}{e['text']}"
    return [{"when": list(c), "text": t} for c, t in first] + out

def day_loop(slots=("morning", "evening", "night"), schedule=("odd", "even"), gates=None, bunk=None, hud=None,
             **loop_kw):
    """A day loop in one call: the DayLoop (loop_kw: time_flag, sched_flag, daily, on_enter, on_wake, labels,
    day_labels, wake_order) and what a generator wires from it. Returns a dict:

        "loop"   the DayLoop (when(), to(), next(), sleep(), status_entries() for anything more)
        "flags"  the initial flags (setting.flags): the first slot of the first day, the daily flags
        "bunk"   the clock-moving interactions, one per slot (DayLoop.bunk(**bunk); bunk=False: none)
        "gates"  {room: conditions} from gates={room: (slot, day)} (DayLoop.gates)
        "hud"    setting.status_line entries (DayLoop.status_line(**hud))

        day = day_loop(schedule=("yard", "showers"), daily={"went_out": "false"},
                       gates={"yard": ("morning", "yard"), "showers": ("morning", "showers"), "chow_hall": "evening"},
                       bunk={"stage": fall_asleep}, hud={"tomorrow_from": "evening"})
        setting["flags"].update(day["flags"]); setting["status_line"] = day["hud"]
        bunk_obj["interactions"] += day["bunk"]
        door["interactions"].insert(0, I("hand", VIEW("yard"), day["gates"]["yard"]))
    """
    loop = DayLoop(slots, schedule, **loop_kw)
    return {"loop": loop, "flags": loop.flags(), "bunk": [] if bunk is False else loop.bunk(**(bunk or {})),
            "gates": loop.gates(gates or {}), "hud": loop.status_line(**(hud or {}))}


def _flat(effects):
    out = []
    for e in effects:
        out.extend(e if isinstance(e, (list, tuple)) else [e])
    return out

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

def dumps(adventure):
    """The canonical adventure.json text: indent 2, real UTF-8 (ensure_ascii False), every [x, y] number pair on one
    line (floors and paths stay readable and diffs stay small), and a final newline.

    Raises if a cue tag (_sfx, _voice) was left untranslated: run Cues().apply() before writing."""
    txt = json.dumps(adventure, indent=2, ensure_ascii=False)
    if '"_sfx"' in txt or '"_voice"' in txt:
        raise ValueError("an sfx= or voice= tag was left untranslated: run Cues().apply(adventure) before writing")
    return _PAIR.sub(r"[\1, \2]", txt) + "\n"

def write_json(adventure, path):
    """Write adventure.json in the canonical format (see dumps). Returns the path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dumps(adventure))
    return path
