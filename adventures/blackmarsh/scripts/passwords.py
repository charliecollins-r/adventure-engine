"""Blackmarsh's passwords (setting.passwords; ADVENTURE_SCHEMA → Passwords): a code at each soft-lock milestone.

Each state is the game as a player leaves it at the step of scripts/playthrough/route.json where its code is shown,
replayed through the real engine (advkit.adventure.password_from_route): the flags, states, points, items and day the
route has there, never a hand-typed list (round 20: the old codes started from the proof's route-neutral dev_skip
shortcuts, so LIGHTS OUT, COLD SOAP and YARD BIRD held other items than a player who got there). Made last, from the
finished adventure (parts/sound.py); a route that no longer reaches a code's reveal_when fails the build. Proven:
softlock-search --from-password <id> --goal win proves a code's own state; make.py prove proves the milestones.
"""
import json
import os

from advkit.adventure import password_from_route

ROUTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playthrough", "route.json")


def _flag(f, v="true"):
    return {"type": "flag_is", "flag": f, "value": v}


# (id, title, code, the route step its code is shown after (the step itself, matched exactly), reveal_when)
CODES = [
    ("met_preacher", "Day one: the voice in the pipe has a name", "TIN CUP",
     {"do": "interact", "obj": "toilet", "verb": "talk"}, [_flag("met_preacher")]),
    ("kite_read", "Preacher's kite, read and understood", "PIPE TALK",
     {"do": "choose", "label": "\"bird\""}, [_flag("kite_read")]),
    ("plan_sent", "The plan has gone down the pipe", "LIGHTS OUT",
     {"do": "interact", "obj": "door_gap", "verb": "use_item", "item": "order_kite"}, [_flag("order_sent")]),
    ("shower_night", "Lights out after the showers: the dummy's made", "COLD SOAP",
     {"do": "combine", "a": "blank_head", "b": "hair_clump"},
     [_flag("dummy_made"), _flag("mirror_taken"), _flag("time", "night")]),
    ("drop_day", "Drop day, and Dunleavy's been paid", "YARD BIRD",
     {"do": "interact", "obj": "dunleavy_waiting", "verb": "use_item", "item": "stamp_book"},
     [_flag("bribed"), _flag("shakedown_done")]),
]


def _until(route, step):
    """The route up to and including the first step that is `step` (its other keys, such as `wait`, ignored)."""
    for i, s in enumerate(route):
        if all(s.get(k) == v for k, v in step.items()):
            return route[:i + 1]
    raise AssertionError(f"passwords: no route step {json.dumps(step)} in {ROUTE}")


def build(adventure):
    route = json.load(open(ROUTE, encoding="utf-8"))
    return [password_from_route(adventure, _until(route, step), pid, title, code, reveal_when=reveal)
            for pid, title, code, step, reveal in CODES]


# A testing shortcut in the ☰ menu (setting.dev_skip with "menu": true; the owner's ask, Dec 19 2026, to be removed
# before release): the chow hall as the route leaves it after Tank's cornbread question on the first step-down meal.
# Appended after the proof's six milestones, so `make.py prove`'s --order indices are unchanged; packages leave it out.
CHOW_TEST_STEP = {"do": "choose", "label": "It's your cornbread"}


def test_skips(adventure):
    route = json.load(open(ROUTE, encoding="utf-8"))
    p = password_from_route(adventure, _until(route, CHOW_TEST_STEP), "test_chow", "", "TESTCHOW")
    return [{"label": "Test: the chow hall", "menu": True, "effects": p["effects"]}]
