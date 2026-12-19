"""advkit.wiring: sounds wired to the moments that play them, declared by the generator instead of patched in after it.

Two jobs every adventure with deaths and more than one kind of floor has:

    each death its own sound     death_sound(title, sounds)   -> "audio/deaths/<clip>" when that clip exists, else None
                                 with_death_sound(effect, sounds)  sets (or drops) `sound` on one game_over
                                 wire_deaths(node, sounds)    the same over every losing game_over in a tree
    footsteps by floor           step_set("audio/steps/soft_step_{}.mp3", 6, volume=0.5)  one walk_area.footsteps value
                                 set_footsteps(adventure, view_ids, steps)  on those views' floors (and off any other
                                 view that still carries the same set, so a rebuild that moves a zone stays exact)

A death whose clip is not recorded yet keeps the game's generic sting (`setting.sounds.death`): the generator declares
the final sound at the death, and the clip is picked up on the next build once the file exists (the validator errors on
a `sound` whose file is missing, so never write one before it exists).

`sounds` is either a dict (title -> clip file name) or a list of rules, first match wins:
    ("Purged", "purged.mp3")                                   any death with that title
    ("Caught", lambda ctx: ctx == "event:noise_caught", "caught_curator.mp3")   only where `ctx` passes the test

    from advkit import wiring
    DEATHS = {"Purged": "purged.mp3", "Scalded": "scalded.mp3"}
    def over(title, reason):
        return wiring.with_death_sound({"type": "game_over", "result": "lose", "title": title, "reason": reason}, DEATHS, root=SCN)
"""
import os

__all__ = ["death_sound", "with_death_sound", "wire_deaths", "step_set", "set_footsteps"]


def _rules(sounds):
    if isinstance(sounds, dict):
        return [(t, None, f) for t, f in sounds.items()]
    return [r if len(r) == 3 else (r[0], None, r[1]) for r in sounds]


def death_sound(title, sounds, clip_dir="audio/deaths", root=".", ctx=None):
    """The clip a death with this title plays ("<clip_dir>/<file>", as the adventure refers to it), or None when no rule
    matches or the file does not exist under `root` yet."""
    for t, test, f in _rules(sounds):
        if t == title and (test is None or test(ctx)):
            path = f"{clip_dir}/{f}"
            return path if os.path.exists(os.path.join(root, path)) else None
    return None


def with_death_sound(effect, sounds, clip_dir="audio/deaths", root=".", ctx=None):
    """Put the death's own sound on a losing game_over (in place; returns it). A death with no recorded clip loses any
    `sound` it had, so it falls back to the generic sting. Wins and other effects are returned untouched."""
    if effect.get("type") != "game_over" or effect.get("result") == "win":
        return effect
    path = death_sound(effect.get("title"), sounds, clip_dir, root, ctx)
    if path:
        effect["sound"] = path
    else:
        effect.pop("sound", None)
    return effect


def wire_deaths(node, sounds, clip_dir="audio/deaths", root=".", ctx=None):
    """with_death_sound() on every losing game_over in `node` (an adventure, or any part of one), in place.
    Rule tests get `ctx`; for a whole adventure, each top-level entry's "<kind>:<id>" (e.g. "event:noise_caught").
    Returns (wired: {title: count}, generic: set of titles left on the sting)."""
    wired, generic = {}, set()

    def walk(x, c):
        if isinstance(x, dict):
            if x.get("type") == "game_over" and x.get("result") != "win":
                with_death_sound(x, sounds, clip_dir, root, c)
                if x.get("sound"):
                    wired[x.get("title")] = wired.get(x.get("title"), 0) + 1
                else:
                    generic.add(x.get("title"))
            for v in x.values():
                walk(v, c)
        elif isinstance(x, list):
            for v in x:
                walk(v, c)

    kinds = {"objects": "object", "events": "event", "patrols": "patrol", "pursuers": "pursuer", "meters": "meter",
             "views": "view", "puzzle_widgets": "widget"}
    if isinstance(node, dict) and "views" in node:          # a whole adventure: each entry's ctx is "<kind>:<id>"
        for key, kind in kinds.items():
            for entry in node.get(key, []):
                walk(entry, f"{kind}:{entry.get('id', '')}")
    else:
        walk(node, ctx)
    return wired, generic


def step_set(pattern, count, volume=0.5, start=1):
    """A walk_area.footsteps value: `count` step sounds named by `pattern` ("audio/steps/soft_step_{}.mp3"), one picked
    at random per step, at `volume`."""
    return {"sounds": [pattern.format(i) for i in range(start, start + count)], "volume": volume}


def set_footsteps(adventure, view_ids, steps):
    """Give the floors of `view_ids` these footsteps (views without a walk_area are skipped), and take the same set off
    any other view that carries it (a view that left the zone on a rebuild). Other views keep their own footsteps and
    the rest walk on character.footsteps. Returns how many views got the set."""
    ids, n = set(view_ids), 0
    for v in adventure.get("views", []):
        wa = v.get("walk_area")
        if not wa:
            continue
        if v.get("id") in ids:
            wa["footsteps"] = steps
            n += 1
        elif wa.get("footsteps") == steps:
            del wa["footsteps"]
    return n
