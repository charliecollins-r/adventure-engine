"""Every person answers on screen (the owner, Dec 21 2026: "what the words say, the screen shows"; the reaction audit
found 25 of 153 answers with the character's own reaction). Run by sound.py once the talks are sequences (react_pass).

Three kinds of reaction, all presentation only (no flag, state or item; the soft-lock search reads nothing here):
- a person's own frames played once on the click (`play_animation` `frames`): Tank's glare and laugh, Shoes's ladle,
  his hand to his mouth and his grin, the CO's wand, Preacher's hand to his beard and his look away, Kroll's folded
  arms and turned head, Dunleavy's phone, the faces at the door window, the creatures' twitch. The frames are kept out
  of the idle loop (`sprite.sequence`, IDLE), so nobody replays a reaction on his own;
- frames no sheet had, drawn by build_reactions.py from the sheets that exist (Ruiz looking up over his glasses and
  writing, Tank's nod): their sheets are extended (scripts/reactions.json) and their mouths moved with them;
- Gus's own beat where he stands (`play_pose` `sprite_set`): the chin scratch (scratch) and a hand held out side-on
  (reach), from his own sheets.

Where it goes: REACT puts a reaction in front of an interaction's effects (object, verb[, item]); SAID puts one in
front of a line, wherever that line is said (inside a dialogue choice, a sequence beat, a copy on another hotspot);
CATCH_ALL gives a person's catch-all lines their reaction (a fallback line's `react`, ADVENTURE_SCHEMA → Objects →
fallbacks), so whatever he is offered, he answers on screen as well as in words.
"""
import copy
import json
import os

from ._kit import *  # noqa: F401,F403

def A(obj_id, frames, fps=4):
    return kit.PLAY_ANIM(obj_id, frames=frames, fps=fps)


def GUS(set_name, seconds, facing=None, also=(), instead_of=()):
    """His own beat where he stands, a sprite set of his (build_reactions.py); the line is said over it. `also`: objects
    shown for the beat, `instead_of`: the ones they stand in for (Preacher's palm in place of Preacher)."""
    d = {"type": "play_pose", "steps": [{"sprite_set": set_name, "seconds": seconds}]}
    if facing:
        d["facing"] = facing
    if also:
        d["also"] = list(also)
    if instead_of:
        d["instead_of"] = list(instead_of)
    return d


# ── the reactions, from the frames each sheet has (scripts/build_reactions.py draws the rest) ──
TANK_GLARE = [7, 8, 9, 9, 9, 8, 7]          # he stops chewing and looks at Gus over the beard
TANK_LAUGH = [10, 11, 12, 11, 12, 10]       # the laugh "like a truck starting"
TANK_GRIN = [10, 11, 11, 10]                # teeth shown: the pie tin's "checks a front tooth"
TANK_CHEW = [2, 3, 4, 3, 2]                 # cornbread to his mouth: "chews, swallows"
TANK_NOD = [13, 14, 14, 13, 0]              # build_reactions.py: his head dipped one and two pixels
RUIZ_LOOK = [1, 2, 2, 2, 2, 2, 1, 0]        # build_reactions.py: his head lifted over his glasses, held, back to the page
RUIZ_GLANCE = [1, 2, 1, 0]
RUIZ_TALK = [1] + [2] * 10 + [1, 0]          # looking up over his glasses for as long as a line of his takes
RUIZ_WAIT = [1] + [2] * 40 + [1, 0]          # and while his question waits for Gus's answer (about 11 s)
SHOES_LADLE = [3, 4, 3, 4, 3]
SHOES_MOUTH = [7, 8, 8, 8, 7]               # a hand to his mouth: out of the side of it, wincing
SHOES_GRIN = [11, 12, 12, 11]
CO_WAND = [4, 5, 4, 5, 4]                   # the wand up and tapped
CO_MOUTH = [9, 10, 10, 9]                   # a hand to his mouth: a cough, a look away
PREACHER_BEARD = [7, 8, 8, 8, 7]            # a hand to his beard, looking Gus over
PREACHER_AWAY = [3, 3, 3, 3]
                # his head turned off toward the camera's pole
KROLL_FOLD = [5, 6, 7, 7, 7, 6, 5]          # the baton across his chest
KROLL_TURN = [12, 13, 13, 12]               # his head round to Gus, the glasses catching the light
DUNLEAVY_PHONE = [10, 11, 12, 13, 14, 15]   # the phone up, looked at, and down
FACE_TURN = [2, 3, 3, 2]                    # a face at the door window turning to Gus
FACE_SHAKE = [2, 3, 2, 3, 2]                # a face shaking its head
TWITCH = [1, 0, 1, 0, 1, 0]                 # a creature's own second frame, fast

# the idle loops without the reactions in them (keep a reaction out of sprite.sequence: ADVENTURE_SCHEMA → play_animation)
IDLE = {
    "chow_tank_r": [0, 1, 0, 1, 2, 3, 4, 3, 2, 0, 1, 5, 6, 5, 6],
    "chow_ruiz_r": [0, 0, 0, 3, 0, 3, 0, 0, 0, 3],
    # the ladle waved like a conductor's baton between servings, as the serving line's Look says (polish round 6: it
    # showed only on his reaction frames)
    "chow_shoes": [0, 3, 4, 3, 4, 1, 2, 5, 3, 4, 3, 6, 9, 10],
    "chow_guard": [0, 1, 2, 3, 6, 7, 8, 11, 12, 13, 14],
    "preacher": [0, 1, 2, 4, 5, 6, 9, 10, 11, 12],
    "shower_kroll": [0, 1, 2, 3, 4, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19],
    "shower_dunleavy": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 17, 18, 19],
}

# (object, verb[, item]) -> effects put in front of that interaction's own (every match, whatever its conditions)
TANKS = ("tank", "tank_legs")
RUIZES = ("ruiz", "ruiz_legs")
REACT = {
    **{(t, "hand"): [A("tank", TANK_GLARE), GUS("scratch", 1.2, "down")] for t in TANKS},
    **{(t, "use_item", "fixed_radio"): [A("tank", TANK_GLARE)] for t in TANKS},
    **{(t, "use_item", "pie_tin"): [A("tank", TANK_GRIN, 3)] for t in TANKS},
    **{(t, "use_item", x): [A("tank", TANK_GLARE)] for t in TANKS for x in ("spork", "steel_spoon", "stamp_book")},
    ("left_table", "talk"): [A("tank", TANK_GLARE)],                       # "I say grace. Tank stares."
    **{(r, "hand"): [A("ruiz", RUIZ_GLANCE), GUS("scratch", 1.2, "down")] for r in RUIZES},
    **{(r, "talk"): [A("ruiz", RUIZ_LOOK)] for r in RUIZES},
    **{(r, "use_item", x): [A("ruiz", RUIZ_LOOK)] for r in RUIZES for x in ("fixed_radio", "stamp_book")},
    **{(s, "hand"): [A("chow_shoes", SHOES_LADLE)] for s in ("serving_line", "chow_shoes")},
    **{(s, "talk"): [A("chow_shoes", SHOES_GRIN)] for s in ("serving_line", "chow_shoes")},
    **{(s, "use_item", x): [A("chow_shoes", SHOES_MOUTH)] for s in ("serving_line", "chow_shoes")
       for x in ("pie_tin", "steel_spoon", "broken_radio", "cleaned_radio")},
    **{(s, "use_item", "fixed_radio"): [A("chow_shoes", SHOES_GRIN + SHOES_LADLE)] for s in ("serving_line", "chow_shoes")},
    **{(c, "use_item", x): [A("chow_guard", CO_WAND)] for c in ("chow_guard", "metal_detector") for x in ("pie_tin", "steel_spoon")},
    **{(c, "use_item", "stamp_book"): [A("chow_guard", CO_MOUTH)] for c in ("chow_guard", "metal_detector")},
    # his palm held on the wire while Preacher's hands stay hooked in it on the other side (polish round 5: Gus's
    # waist-high reach was over before Preacher's hand came up, and that hand went to his beard, off the fence)
    # his palm to the wire and Preacher's lifted to meet it (build_hands.py: polish round 6)
    ("preacher_yard", "hand"): [GUS("palm", 3.0, "right", also=["preacher_palm"], instead_of=["preacher_yard"])],
    ("preacher_yard", "use_item", "steel_mirror"): [A("preacher_yard", PREACHER_AWAY, 3)],
    **{("preacher_yard", "use_item", x): [A("preacher_yard", PREACHER_AWAY, 3)] for x in ("hacksaw_blade", "penlight", "wrapped_blade")},
    **{("preacher_yard", "use_item", x): [A("preacher_yard", PREACHER_BEARD, 3)]
       for x in ("kite", "reply_kite", "white_king", "fixed_radio", "tunnel_map", "stamp_book")},
    ("shower_kroll", "look"): [A("shower_kroll", KROLL_FOLD)],             # "tapping his baton on his palm"
    ("shower_kroll", "use_item", "spork"): [A("shower_kroll", KROLL_FOLD)],
    **{("shower_kroll", "use_item", x): [A("shower_kroll", KROLL_TURN, 3)] for x in ("stamp_book", "ruiz_marker")},
    **{("shower_kroll", v): [A("shower_kroll", KROLL_TURN, 3)] for v in ("hand", "talk")},
    **{("shower_dunleavy", v): [A("shower_dunleavy", DUNLEAVY_PHONE, 5)] for v in ("look",)},
    ("shoes_face", "talk"): [A("shoes_face", FACE_TURN, 3)],
    **{("shoes_face", "use_item", x): [A("shoes_face", FACE_SHAKE, 5)] for x in ("broken_radio", "cleaned_radio")},
    ("shoes_face", "hand"): [GUS("reach", 1.2, "right"), A("shoes_face", FACE_TURN, 3)],
    ("cell_roach", "talk"): [A("cell_roach", TWITCH, 8)],                  # "It waves an antenna at me."
    ("yard_crow", "talk"): [A("yard_crow", TWITCH, 6)],
    ("chase_rat", "talk"): [A("chase_rat", TWITCH, 8)],
}

# a line -> what plays as it is said, wherever it is said (a dialogue choice, a beat, a copy on another hotspot)
SAID = {
    # he takes the slid tray's square to his mouth, then nods (round 30: the tray empties as the chew starts, SLID in
    # chow_hall.py)
    "I slide it over. Tank nods once.": [A("tank", TANK_CHEW + TANK_NOD, 3)],
    "Tank doesn't look. Tank laughs": [A("tank", TANK_LAUGH, 5)],
    "\"Manners first.\"": [A("tank", TANK_GLARE)],
    "Ruiz clicks it on and closes his eyes": [A("ruiz", RUIZ_LOOK)],
    "\"So that's the face that goes with the voice.\"": [A("preacher_yard", PREACHER_BEARD, 3)],
    "Shoes sees the shape under my jumpsuit": [A("chow_shoes", SHOES_MOUTH)],
}

# a speaker -> what plays as each of his lines is said (every message and dialogue prompt with that speaker, unless a
# reaction of his already starts it): Ruiz looks up from his ledger to talk to Gus, instead of answering the page
SPOKEN = {
    "Ruiz": (A("ruiz", RUIZ_TALK), A("ruiz", RUIZ_WAIT)),   # (a line, a dialogue's prompt)
}

# a person's catch-all line that describes a reaction -> that reaction, played with it on every item he has no line for
def R(obj_id, frames, fps=4):
    """A catch-all line's own reaction (FallbackLine `react`: the engine plays it as the line is said)."""
    return {"object": obj_id, "frames": frames, "fps": fps}


CATCH_ALL = {
    TANKS: R("tank", TANK_CHEW, 3),
    RUIZES: R("ruiz", RUIZ_GLANCE),
    ("chow_guard",): R("chow_guard", CO_WAND),
    ("shower_kroll",): R("shower_kroll", KROLL_TURN, 3),
    ("dunleavy_waiting",): R("dunleavy_waiting", FACE_TURN, 3),
    ("shower_dunleavy",): R("shower_dunleavy", DUNLEAVY_PHONE, 5),
    ("shoes_face",): R("shoes_face", FACE_TURN, 3),
    ("chow_shoes",): R("chow_shoes", SHOES_MOUTH),
    ("preacher_yard",): R("preacher_yard", PREACHER_BEARD, 3),
}
CATCH_ALL_HAND = ()   # people whose Hand catch-all reacts too (none yet: each has his own Hand answer above)


def _sheet(o):
    f = (o.get("sprite") or {}).get("file", "")
    return os.path.splitext(os.path.basename(f))[0]


def _matches(it, key):
    verb, item = key[1], (key[2] if len(key) > 2 else None)
    return it.get("verb") == verb and it.get("item") == item


def _lists(node):
    """Every effects list in the tree (an interaction's then, a choice's then, a beat's effects, a branch ...)."""
    if isinstance(node, dict):
        for v in node.values():
            yield from _lists(v)
    elif isinstance(node, list):
        if any(isinstance(e, dict) and "type" in e for e in node):
            yield node
        for v in node:
            yield from _lists(v)


def react_pass(adventure, voices):
    objs = {o["id"]: o for o in adventure["objects"]}
    counts = {"interactions": 0, "lines": 0, "catch_all": 0}
    for o in adventure["objects"]:
        sheet = _sheet(o)
        if sheet in IDLE:
            o["sprite"]["sequence"] = list(IDLE[sheet])
    # Gus's own beats: his chin scratch and a hand held out (build_reactions.py), caught (build_caught.py), taking (build_take.py)
    sets = adventure["character"]["sprite_sets"]
    for name, dirs, extra in (("scratch", ["down"], {"loop": False}), ("reach", ["right"], {}),
                              # the oatmeal eaten at the slot, the spork to his lips (build_reactions.py: polish round 4)
                              ("eat", ["down"], {}), ("read", ["down"], {}), ("write", ["down"], {}), ("read_letter", ["down"], {}), ("pencil", ["down"], {"loop": False}),
                              ("caught", ["down"], {"loop": False}), ("collapse", ["down"], {"loop": False}),
                              # hands up, held under the card where he is caught standing (build_caught.py: polish round 4)
                              ("surrender", ["down"], {"loop": False}),
                              ("flat", ["down"], {}), ("take", ["right"], {"loop": False}),
                              # the spork bent on an edge, in his hand (build_deeds.py: polish round 4)
                              ("take_spork", ["right"], {"loop": False}),
                              ("take_up", ["up"], {"loop": False}),
                              # the shower mirror caught: the open hand at it, the fist down with it (build_deeds.py, polish round 7)
                              ("take_mirror", ["up"], {"loop": False}),
                              # the Lights Out warning: up on his toes under the cage, the hand up (build_reactions.py)
                              ("reach_up", ["up"], {"loop": False}),
                              # the Lights Out death: the same reach, then a hop that puts the spork in the cage (round 30)
                              # (its shadow is drawn into the sheet: small under the hop, polish round 8), then the
                              # one frame turning toward us before the collapse
                              ("reach_jab", ["up"], {"loop": False, "shadow": False}), ("jab_turn", ["down"], {"loop": False}),
                              # its collapse with the spork still in his fist on the first frame (polish round 9)
                              ("collapse_spork", ["down"], {"loop": False}),
                              # and lying where that collapse put him, 28 game pixels right (polish round 10)
                              ("flat_spork", ["down"], {}),
                              # the hair out of the drain and the padlock sawn standing (build_deeds.py)
                              ("crouch_down", ["right"], {"loop": False}), ("saw_up", ["up"], {"loop": False}),
                              # at floor level, a thing in his hand, and halfway up again (build_floor.py: polish round 5)
                              ("crouch_reach", ["right"], {"loop": False}), ("crouch_slide", ["right"], {"loop": False}),
                              ("rise", ["right"], {"loop": False}), ("palm", ["right"], {"loop": False}),
                              # a craft worked in his hands, facing us (build_work.py: polish round 2)
                              ("work", ["down"], {}),
                              # the same with the thing each craft makes in his fists (build_work.py PROPS, polish round 3)
                              *((f"work_{p}", ["down"], {}) for p in ("line", "hook", "radio", "foil", "head", "hair", "blade", "mirror"))):
        meta = json.load(open(os.path.join(HERE, "..", "sprites", f"gus_{name}.json"), encoding="utf-8"))
        sets[name] = {k: meta[k] for k in ("file", "frame_width", "frame_height", "columns", "rows", "frame_rate")}
        sets[name].update(directions=dirs, **extra, **gus_talk(name))   # his mouth on the sets he speaks over (build_gus_talk.py)
    for key, fx in REACT.items():
        hits = [it for it in objs[key[0]].get("interactions", []) if _matches(it, key)]
        assert hits, f"reactions: {key} has no interaction"
        for it in hits:
            then = it["then"] if isinstance(it["then"], list) else [it["then"]]
            it["then"] = copy.deepcopy(fx) + then
            counts["interactions"] += 1
    for key, fx in SAID.items():
        found = 0
        for lst in list(_lists(adventure["objects"])):
            for i in range(len(lst) - 1, -1, -1):
                e = lst[i]
                if isinstance(e, dict) and key in str(e.get("text") if e.get("type") == "message" else
                                                       e.get("prompt") if e.get("type") == "show_dialogue" else ""):
                    lst[i:i] = copy.deepcopy(fx)
                    found += 1
        assert found, f"reactions: no line says {key!r}"
        counts["lines"] += found
    counts["spoken"] = 0
    for who, (said, asked) in SPOKEN.items():
        for lst in list(_lists(adventure["objects"])):
            for i in range(len(lst) - 1, -1, -1):
                e = lst[i]
                if not (isinstance(e, dict) and e.get("speaker") == who and e.get("type") in ("message", "show_dialogue")):
                    continue
                prev = lst[i - 1] if i else None
                fx = asked if e["type"] == "show_dialogue" else said
                if isinstance(prev, dict) and prev.get("type") == "play_animation" and prev.get("object") == fx["object"]:
                    prev.update(copy.deepcopy(fx))   # a reaction of his already starts it: held as long as the line
                    continue
                lst[i:i] = [copy.deepcopy(fx)]
                counts["spoken"] += 1
        assert counts["spoken"], f"reactions: no line of {who}'s"
    for group, fx in CATCH_ALL.items():
        for oid in group:
            pools = objs[oid].get("fallbacks") or {}
            assert pools.get("use_item"), f"reactions: {oid} has no catch-all line"
            for verb, react in (("use_item", fx), ("hand", fx if oid in CATCH_ALL_HAND else None)):
                if not react:
                    continue
                lines = pools.get(verb) or []
                pools[verb] = [{**({"text": l} if isinstance(l, str) else l), "react": copy.deepcopy(react)} for l in lines]
                counts["catch_all"] += len(lines)
    return counts
