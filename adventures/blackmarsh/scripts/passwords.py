"""Blackmarsh's passwords (setting.passwords; ADVENTURE_SCHEMA → Passwords): a code at each soft-lock milestone.

Each starts from the setting.dev_skip milestone the proof uses (`from_dev_skip`, build_adventure.py's order: 0 drop day,
1 plan sent, 2 kite read, 3 the start, 4 met Preacher, 5 shower-day night), adds the points a player has earned by then
(each with its id, so none can be earned twice), and is shown to Gus when he gets there. Proven: make.py prove proves
every milestone segment to the win, and softlock-search --from-password <id> --goal win proves a code's own state.
"""

def _flag(f, v="true"):
    return {"type": "flag_is", "flag": f, "value": v}


def _points(*ids):
    return [{"type": "add_score", "id": i, "points": n} for i, n in ids]


# the points on the way, milestone by milestone (the SCORE ids in build_adventure.py)
_MET = (("bail", 1), ("met_preacher", 1))
_KITE = _MET + (("line", 2), ("kite_read", 2))
_PLAN = _KITE                                   # the answer comes back with the plan; reading it scores later
_NIGHT = _PLAN + (("reply_read", 1), ("debt", 2), ("mirror", 2), ("dummy", 3))   # the dummy is made (its reveal)
_DROP = _NIGHT + (("bribe", 3), ("shakedown", 1))

PASSWORDS = [
    {"id": "met_preacher", "title": "Day one: the voice in the pipe has a name", "code": "TIN CUP", "from_dev_skip": 4,
     "effects": _points(*_MET), "reveal_when": [_flag("met_preacher")]},
    {"id": "kite_read", "title": "Preacher's kite, read and understood", "code": "PIPE TALK", "from_dev_skip": 2,
     "effects": _points(*_KITE), "reveal_when": [_flag("kite_read")]},
    {"id": "plan_sent", "title": "The plan has gone down the pipe", "code": "LIGHTS OUT", "from_dev_skip": 1,
     "effects": _points(*_PLAN), "reveal_when": [_flag("order_sent")]},
    {"id": "shower_night", "title": "Lights out after the showers: the dummy's made", "code": "COLD SOAP", "from_dev_skip": 5,
     "effects": _points(*_NIGHT), "reveal_when": [_flag("dummy_made"), _flag("mirror_taken"), _flag("time", "night")]},
    {"id": "drop_day", "title": "Drop day, and Dunleavy's been paid", "code": "YARD BIRD", "from_dev_skip": 0,
     "effects": _points(*_DROP), "reveal_when": [_flag("bribed"), _flag("shakedown_done")]},
]
