"""The adventure: metadata (the card), setting (dev_skip milestones, passwords, fallbacks), the character, the yard
camera's cycle, events and Kroll's night round.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .art import *  # noqa: F401,F403  (everything the parts before this one define)
from .art import _GENERAL_USE  # noqa: F401

# ═════════════════════════════════════════════════════════════════════════
# 5. THE ADVENTURE
# ═════════════════════════════════════════════════════════════════════════
# "How it was made", counted from the repo so the card never goes stale: pictures = backgrounds/raw + backgrounds/edits
# + sprites/raw (less the agents' ref_* sheets and the pictures an agent made, counted on their own line);
# voiced lines = counted from the built adventure just before it is written (below).
# Only files git tracks count, so a local scratch file (a mask, an edit in progress) never changes the card and the
# build is the same on every checkout (CI's drift check).
def _count_files(rel, skip=lambda n: False):
    d = os.path.normpath(os.path.join(HERE, '..', rel))
    if not os.path.isdir(d):
        return 0
    import subprocess
    tracked = subprocess.run(['git', 'ls-files', '-z', '--', '.'], cwd=d, capture_output=True, check=True).stdout
    names = [n for n in tracked.decode().split('\0') if n and '/' not in n]
    return sum(1 for n in names if n.endswith(('.webp', '.png', '.jpg')) and os.path.isfile(os.path.join(d, n)) and not skip(n))
# The pictures an agent made through the Gemini API (scripts/prompts/pictures.json, Dec 19 2026 on) are counted apart,
# so the card says how many of the pictures were the agent's (one line, so the About keeps its six numbers).
with open(os.path.join(HERE, "prompts", "pictures.json")) as _f:
    _AGENT_MADE = {os.path.basename(_p["out"]) for _p in json.load(_f)["pictures"] if "(discarded)" not in _p["out"]}
_AGENT_PICTURES = len(_AGENT_MADE)
_PICTURES = (_count_files('backgrounds/raw', lambda n: n in _AGENT_MADE) + _count_files('backgrounds/edits', lambda n: n in _AGENT_MADE)
             + _count_files('sprites/raw', lambda n: n.startswith('ref_') or n in _AGENT_MADE)
             + _count_files('sprites/raw/source/v1', lambda n: n in _AGENT_MADE))   # Gus's first sheets, kept beside his second drawing
# voices cast = the distinct ElevenLabs voices in scripts/voice_cues.json (Preacher up the pipe and in the yard are one)
with open(os.path.join(HERE, "voice_cues.json")) as _f:
    _CAST = len({_v["voice_id"] for _v in json.load(_f)["voices"].values()})
_CAST_WORD = "zero one two three four five six seven eight nine ten eleven twelve".split()[_CAST] if _CAST <= 12 else str(_CAST)
# Look range (ADVENTURE_SCHEMA → Look range): small print, a label, a tiny thing on a shelf or a face behind glass
# can't be made out from across the room, so a Look on one walks him into range first (game units, from his feet to
# the object's stand point; the rooms are small, so these only trigger from the far side). No default: walls, the
# window, the bunk, the light and the yard's far things are looked at from anywhere. cell and cell_night share these
# objects. Safe for the staged moments: a hero in hiding (the bunk, the saw, the opening's lie) looks from where he
# is; no ranged look sets state; and at night the count only asks whether the bunk is filled, not where he stands.
LOOK_RANGE = {
    # the cell: the shelf's small things, the mirror, the door's glass and slot, the blanket's loose hem
    "bible": 100, "chess_set": 170, "request_form": 30, "toilet_paper_roll": 150, "toothpaste_tube": 160,
    "cell_mirror": 150, "door_window": 190, "shoes_face": 180, "tray": 190, "door_gap": 160, "blanket": 160,
    # the yard, the showers, the chow hall (the spoon on the big table; Ruiz's notebook), the chase's stencil
    "dandelion": 140, "yard_drain": 140,
    "soap_dish": 140, "soap_on_dish": 140, "shower_drain": 130, "shower_mirror": 150, "mirror_gone": 150,
    "left_table": 140, "ruiz": 220, "kitchen_door": 160,
    "valve_wheel": 160,
}
for _oid, _r in LOOK_RANGE.items():
    the(_oid)["look_range"] = _r
# Talk range (ADVENTURE_SCHEMA → Talk range): he walks up to a person before he talks to them, never across the room
# (owner, Dec 5 2026: "you should have to go up to somebody to talk to him"). Game units from his feet to the
# person's stand point (the floor nearest them); a hero in hiding talks from where he is (the bunk, the bowl).
TALK_RANGE = 60
for _oid in ("shoes_face", "dunleavy_waiting", "chow_shoes", "chow_guard", "tank", "tank_stand", "tank_legs", "ruiz", "ruiz_legs",
             "dunleavy_smoke", "preacher_yard", "shower_dunleavy", "shower_kroll"):
    the(_oid)["talk_range"] = TALK_RANGE
# Ruiz sits at the far end of his table, past the floor's edge: a Talk from 60 units out stopped Gus mid-aisle, about
# 150 units off (polish round 7), so a Talk walks him all the way to his stand spot beside the first stool
for _oid in ("ruiz", "ruiz_legs"):
    the(_oid)["talk_range"] = 12

# Sprites that reach a frame edge on purpose (tools/check-pixel-art.py warns about any other figure cut off at a
# frame's top, left or right edge): patches cut from a room's painting, busts and props a frame edge crops on purpose
EDGE_OK = {
    "dummy_in_bunk": ["top", "right"], "food_slot_open": ["top", "right", "left"], "grille_open": ["top", "right"],
    "mirror_gone": ["top", "left", "right"], "spoon_on_table": ["top", "left", "right"],   # patches of the painting
    "face_shoes": ["top", "left", "right"], "face_kroll": ["top", "left", "right"],        # talk patches over a face
    "face_kroll_night": ["top", "left", "right"], "face_dunleavy": ["top", "left", "right"],
    "shoes_in_slot": ["top", "left", "right"],     # only what the slot's opening shows of him
    "kroll_in_slot": ["top", "left", "right"], "dunleavy_in_slot": ["top", "left", "right"],
    "drone_flyin": ["top", "right"],               # flies in and out past the frame
    "shower_dunleavy": ["left", "right"], "shower_kroll": ["top", "left", "right"],   # each cut to his own slice of the corridor
                                                   # (Kroll's crown is under the gate's crossbar, drawn in front of him)
    "gus_sit_edge": ["right"],                     # the bunk's re-toned edge beside him, not Gus
    "shower_fan": ["left", "right"], "shelf_form": ["top", "left"], "shelf_toilet_paper": ["top", "left", "right"],  # small props with no outline
    "chow_ruiz_r": ["left", "right"], "chow_tank_r": ["left", "right"], "chow_tank_stand": ["left", "right"], "chow_tank_rise": ["left", "right"],   # busts behind the table
    "chow_tank_legs": ["top", "left", "right"], "chow_tank_stand_legs": ["top", "left", "right"], "chow_ruiz_legs": ["top", "left", "right"],   # shins under the table top
    "marsh_drone": ["top"],                        # its rotor blades are its top row
}
for _o in objects:
    _sp = _o.get("sprite") or {}
    _name = os.path.splitext(os.path.basename(_sp.get("file", "")))[0]
    if _name in EDGE_OK:
        _sp["edge_ok"] = EDGE_OK[_name]

# The status chip: "Day 3 · Evening · Tomorrow: showers · Write what you need": the day count (DAY's counter, +1 at
# every wake; the owner's ask, Dec 5 2026), the time of day, and the next goal (the furthest one reached wins;
# advkit.adventure.status_line). The day plan says what tomorrow brings, so a wait never looks like a mistake (the
# panel's round 8), except on the escape night, where "Tomorrow: showers" beside "Out tonight" read as a reason to
# wait (the panel's round 10).
TIMES = [
    *DAY.status_entries("morning", extra=[(PAY_DUE[1:], "Dunleavy's at the door"), ([NOT_OUT], "knock to go out")]),
    {"when": [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], "text": "Evening · Chow: knock, {flag:chow_left} left"},
    {"when": [EVENING, F("chow_privilege"), NF("chow_left", "0")], "text": "Evening · Chow: {flag:chow_left} left"},
    *DAY.status_entries(("evening", "night"), tomorrow=True, fallback=True, tomorrow_labels={"yard": "yard", "showers": "showers"}),
]
# The evening names what the night holds before the bunk asks how to spend it (the panel's round 21: "Sleep, and wake
# up in the night" or "right through to morning" read like a gamble in a game with real deaths), from the flags the
# hints read: the night before the shakedown the mirror wants stashing, else nothing at night is once-only. The escape
# night has its own goal ("Out through the wall, tonight") and no day plan (TONIGHT below).
SHAKEDOWN_NIGHT = [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")]
def _tonight(entries):
    out = []
    for t in entries:
        if EVENING in t["when"] and "Tomorrow:" in t["text"]:
            slot, rest = t["text"].split(" · ", 1)
            out.append({"when": t["when"] + SHAKEDOWN_NIGHT, "text": f"{slot} · Tonight: stash the mirror · {rest}"})
            out.append({"when": t["when"], "text": f"{slot} · Tonight: nothing new · {rest}"})
        else:
            out.append(t)
    return out
TIMES = _tonight(TIMES)
TONIGHT = [t for t in TIMES if "Tomorrow:" not in t["text"]]   # the escape night: no day plan
# The middle goals (the panel's round 11): the mirror and Dunleavy's debt can come in either order, so each pair of
# them has its own line, and each only names what the player has already seen or been told.
GOALS = [
    ([F("sock_got")], "Out through the wall, tonight", TONIGHT),
    ([F("bribed"), F("mirror_taken")], "Signal the pines on a yard day"),
    ([F("bribed")], "A mirror from the showers, then the pines"),
    ([F("reply_read"), F("mirror_taken"), PAY_WITH], "Pay Dunleavy at the door, yard morning"),
    ([F("reply_read"), F("mirror_taken"), F("knows_debt")], "Dunleavy owes $300: find the money"),
    ([F("reply_read"), F("mirror_taken")], "Find out what Dunleavy wants"),
    ([F("reply_read"), PAY_WITH], "A shower mirror, and pay Dunleavy at the door"),
    ([F("reply_read"), F("knows_debt")], "A shower mirror, and $300 for Dunleavy"),
    ([F("reply_read")], "A mirror from the showers"),
    ([F("order_sent")], "Read Preacher's answer"),
    ([F("kite_read")], "Write what you need"),
    ([F("kite_received")], "Read Preacher's kite"),
    ([F("met_preacher")], "A line under the door"),
    ([], "Who's coughing next door?"),   # the opening: the wall, not the yard
]
STATUS_LINE = kit.status_line(TIMES, GOALS, prefix=DAY.counter_text(), first=[([F("escaped")], "Dawn · Free")])   # out in the marsh, not "Night"

# The first morning's yard call (the yard_call event below): Dunleavy at the glass, then gone after five seconds
DUNLEAVY_YARD_CALL = [HIDE("shoes_face"), SHOW("dunleavy_face"), SOUND("kroll_round"),
                      M("\"Yard's open, D-14. You get an hour outside today. Knock on the door if you want it.\"",   # "but only if you go now" cut from the take by its pauses (the panel's round 12)
                        speaker="Dunleavy"),
                      DELAY(5, [HIDE("dunleavy_face")])]
SLOT_BACK = "Shoes slides the cup and spork back through the slot."
KEEP_EM = "\"Keep 'em, D-14. I order sporks by the thousand.\""

# The opening: seconds of black with only the music (and the cell's bed) before the room fades up and Gus speaks
WAKE_HOLD = 2.8

adventure = {
    "schema_version": "1.0",
    "metadata": {
        # plain words, the people's part first (first-impression panel, Dec 27 2026: the credits named ElevenLabs six
        # times with library voice labels and a plan name, and the About opened "Made by an AI agent")
        "credits": ("Voices cast by a person in ElevenLabs: Gus (Jerry B.), Preacher (Brother Wayne Hudson), Dunleavy"
                    " (Rory), Kroll (Admiral Action), Shoes (Nate), Ruiz (Virgo), Tank (Coby), the CO (Jim Coppertree)"
                    " and the narrator (David). Music and sound made for this game with ElevenLabs; the win jingle and a"
                    " few chimes are synthesized. Pictures drawn with Google Gemini. An AI agent laid the foundation: the"
                    " design, the words, the code and the picture prompts. People then spent many rounds playing it,"
                    " judging the art and the staging, sending back what felt off, and choosing the voices and the music."),
        "id": "blackmarsh", "title": "Blackmarsh Supermax", "generated_by": "scripts/build_adventure.py",
        "description": "You're in the Hole at Blackmarsh Supermax. The man next door talks through the toilet, one guard owes money, and something is waiting out in the pines. Drawn like a 1990 VGA adventure.",
        "tagline": "Sixty days in the Hole, a guard with debts, and an old man down the toilet pipe.",
        "cover": "covers/cover_collage.webp",
        "cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"],   # the hover loop: tools/cover-video.mjs
        "author": "Adventure Engine", "difficulty": "medium", "estimated_minutes": 105,
        "difficulty_rating": 6, "play_time": "1.5-2 hours", "rooms": 4,
        # what makes it distinct (ADVENTURE_SCHEMA → Tags): chips on its card, later its Steam Workshop tags
        "tags": ["theme: prison break", "style: VGA pixel art", "feature: day loop", "feature: bribes and kites",
                 "feature: hiding", "feature: patrols", "style: voiced cast", "feature: passwords"],
        "showcase": True,   # one of the three Showcase adventures: a small badge on its card
        "version": "0.1",
        "made_stats_title": "By the numbers",
        "made_stats": [
            {"n": "4", "label": "rooms, and a night run"},
            {"n": str(_PICTURES + _AGENT_PICTURES), "label": f"pictures made in Gemini ({_AGENT_PICTURES} by an agent)"},
            {"n": str(_CAST), "label": "voices a person cast"},
            {"n": "VOICED", "label": "VOICED_LABEL"},
            {"n": "DEATHS", "label": "ways to die"},
            {"n": "MAX_SCORE", "label": "points to earn"},
        ],
        "made_note": f"A person gave AI agents one prompt, and the agents built the foundation from it: the design, the words, the build and the tests. The rest took many rounds with a person, who made the pictures in Gemini from the agents' prompts and picked the keepers (later an agent redrew five rooms and one sheet the same way, from the person's notes), cast the {_CAST_WORD} voices in ElevenLabs, and played it through again and again, sending back notes until it felt right.",
    },
    "setting": {
        "initial_view": "cell",
        # the climax's cut to the bunk under Kroll's torch (chase.py torch_cut; round 20)
        "cutscenes": {"kroll_torch_gate": torch_cut()},
        "ambient_text": "The Hole at Blackmarsh hums: a bulb, a pipe, a cough through the left wall.",
        "room_style": {"background_color": "#1c2a22", "wall_color": "#4a6b4f", "floor_color": "#5c5c57"},
        "max_score": 34,
        # the owner's talk box: a Sierra-style translucent box with a double rule, naming who speaks (message.speaker)
        "subtitle_style": "box",
        "subtitle_avoid": True,   # the talk box moves to the top while his feet are under it (panel polish round 1: it cut him off at the shins)
        # a slow start: the music alone on black for WAKE_HOLD seconds (the owner: "let the music play for like 2-3 seconds
        # before you start anything"; the engine keeps the HUD, tips and clicks away during the hold), then the cell fades
        # up over 4 s (the owner found the quick fade abrupt) as Gus's first line starts (the opening's sequence, below)
        "wake": {"hold_seconds": WAKE_HOLD, "fade_seconds": 4.0},
        # milestones: the proof and the passwords start here; keep them (setting.passwords builds on them, scripts/passwords.py)
        # each sets the day number the route reaches it on (DAY.counter, shown on the chip only), so a password's chip
        # doesn't say "Day 1" on the drop day
        # drop day with Dunleavy already paid: the stamps (the radio back to Shoes) and Ruiz's marker (the radio to Ruiz) both
        # end in "bribed", so the milestone holds on either route (a shortcut holding the stamps made every Ruiz state look stuck)
        "dev_skip": [{"label": "Skip: drop day, Dunleavy paid", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "hook_line", "pencil_stub", "steel_mirror", "dummy_head", "sheet_strip")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "bribed",
                              "knows_debt", "tray_kept", "thread_taken", "pawn_taken", "strip_taken", "hair_taken", "soap_taken", "mirror_taken",
                              "reply_read", "grille_known", "tunnels_known", "shakedown_done", "dummy_made")],
            SF("time", "morning"), SF("sched", "yard"), SF(DAY.counter, "3"), SF("went_out", "false"), SS("toilet", "dry"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube", "soap_on_dish", "shower_mirror")],
            VIEW("cell")]}, {"label": "Skip: plan sent", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "bent_spork", "fishing_line", "pencil_stub", "toilet_paper", "broken_radio", "toothpaste", "butter_foil")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "tray_kept", "thread_taken", "pawn_taken",
                              "reply_read", "grille_known", "tunnels_known")],
            SF("time", "morning"), SF("sched", "showers"), SF(DAY.counter, "2"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube")],
            VIEW("cell")]}, {"label": "Skip: kite read", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "spork", "butter_foil", "fishing_line", "kite")],
            # grille_known and tunnels_known only ever turn true (they unlock the order's lines): set here to keep the proof in reach
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "tray_kept", "thread_taken", "pawn_taken", "grille_known", "tunnels_known")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            VIEW("cell")]},
            # the start itself, for the soft-lock proof: --from-dev-skip --dev-skip 3 --then '<the warned flags set>' lets the search
            # treat the four one-time warnings as already seen (they only print a line and set their own flag), which halves the states
            {"label": "Skip: none (the start, for proofs)", "effects": []},
            # the first day's first half, a milestone for the proof (the day loop makes start → kite read too big for one
            # search): breakfast kept, the bowl bailed, Preacher met on the pipe, still the first (yard-day) morning
            {"label": "Skip: met Preacher", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "spork", "butter_foil")],
            *[SF(f) for f in ("met_preacher", "tray_kept")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            VIEW("cell")]},
            # between plan sent and drop day, a milestone for the proof: lights out after the shower day, the radio fixed, the
            # dummy made and the mirror still down his jumpsuit (the shakedown comes at breakfast)
            {"label": "Skip: shower-day night", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "bent_spork", "fishing_line", "pencil_stub", "fixed_radio", "dummy_head", "steel_mirror")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "tray_kept", "thread_taken", "pawn_taken",
                              "reply_read", "grille_known", "tunnels_known", "knows_debt", "soap_taken", "hair_taken", "mirror_taken", "dummy_made")],
            SF("time", "night"), SF("sched", "showers"), SF(DAY.counter, "2"), SF("went_out", "true"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube", "soap_on_dish", "shower_mirror")], SHOW("mirror_gone"),
            VIEW("cell_night")]}],
        "passwords": [],   # a code at each milestone above, made last from the route (parts/sound.py, scripts/passwords.py)
        # secrets for replay (owner, Dec 21 2026: the mystery is the point; the win card says how many, never what): small
        # things off the main path, each read from flags the game already sets, so nothing they need changes the proof
        "secrets": [
            {"id": "abel", "title": "Thanked him by name", "when": [F("called_abel")], "points": 1},
            {"id": "shoes_send_off", "title": "Every word from Shoes", "when": [F("shoes_heard"), F("shoes_bye")], "points": 1},
            # three warnings lived through (the wet light cage, the steam tunnel, the metal detector): no route takes them
            {"id": "close_shaves", "title": "Three close shaves", "when": [F("light_warned"), F("steam_warned"), F("detector_warned")], "points": 1},
        ],
        "fallbacks": {
            "look": ["I give it a long look. It gives me nothing back. Fair trade."],
            "hand": ["I try it with both hands. Nothing moves but me.", "Nothing doing. It's as stuck as I am."],
            "talk": ["I talk to it. Sixty days of this and it'll start answering.", "I say something to it. The lights hum back. That's the whole conversation."],
            "move": ["Walk into that? I've had enough walls for one lifetime."],
            "combine": ["Those two? Not unless I want to look stupid with both.", "I try them together. Nothing. Wrong order, or wrong idea."],
            "use_item": _GENERAL_USE,
            "empty": {"look": ["Concrete. Painted, unpainted, peeling. It's all concrete in the end."], "hand": ["I grab a handful of air. Plenty of that. They ration everything else."], "talk": ["I say it to the empty air. Even the man next door coughs back, sometimes."], "move": ["Three steps that way and I'm at a wall. Three steps back. Repeat for sixty days."], "use_item": ["Nothing there to use it on."]},
            "self": {"look": ["Gus Mulvaney. Forty, broke, and doing twelve years for my kid brother's worst night."], "hand": ["I pinch myself. Still here."], "talk": ["\"You're going to get out of here, Gus.\" I almost believe me."], "use_item": ["I'd rather not."]},
        },
        "status_line": STATUS_LINE,   # what time it is, and the next goal (below the adventure's flags)
    },
    "character": {
        "name": "Gus",   # his own lines carry message.speaker "Gus"; other people's lines never move his mouth
        # his mouth moves on every line of his, thoughts included (owner, Dec 21 2026: "whenever Gus is thinking out
        # loud ... he's using his mouth"; it reverses the Dec 8 2026 call): a mouth drawn by code on the row that faces
        # us (build_gus_talk.py), and talk_facing "camera" (parts/sound.py) turns him to us for his lines
        "sprite_sets": {
            # the idle loop: 105 frames at 6 fps (17.5 s), his eyes drawn by code (build_gus.py): a blink every few
            # seconds at uneven gaps, a glance aside now and then, the weight shifted, a hand to his chin
            "idle": {"file": "sprites/gus_idle.png", "columns": 105, "rows": 3, "frame_rate": 6, "directions": ["down", "right", "up"], **gus_talk("idle")},
            "walk": {"file": "sprites/gus_walk.png", "columns": 6, "rows": 3, "frame_rate": 6.5, "directions": ["right", "down", "up"], **gus_talk("walk")},
        },
        "lip_sync": "always",   # every voiced line of his moves it, the asides to us as well as the quoted words
        # Gus's second drawing (Dec 22 2026, the owner: 20% bigger) at 146 game px stood over the whole cast; read at
        # 126 since Dec 23 2026 (the owner: "Gus is way too big now"; gus_v2.HEIGHT), Tank 139 and Kroll 133 above him.
        # walk_speed goes with his stride (130 at 146 px), so his planted foot doesn't slide
        "frame_width": 68, "frame_height": 129, "scale": 2.0, "walk_speed": 112,
        # he walks in from the door he came through (the set_view's "at", IN_* in _kit.py) instead of appearing mid-room
        # (owner, Dec 17 2026: "render the character as if he's coming from that direction")
        "walk_in": True,
        "shadow": {"width": 54, "height": 11, "opacity": 0.55, "offset_y": -2},
    },
    # No phase messages: a cycle's message replaces whatever line is showing (it wiped Gus's sock line in the
    # playthrough). The camera sprite turns on screen and its motor whirs (camera_servo) on every turn instead.
    "cycles": [{"id": "camera_sweep", "phases": [
        {"id": "away", "seconds": 8, "sound": "camera_servo"},
        {"id": "watching", "seconds": 6, "sound": "camera_servo"}], "views": ["yard"]}],
    "views": views,
    "flags": flags,
    "items": items,
    "combinations": combinations,
    "objects": objects,
    # The first morning, if he hasn't gone out yet: Dunleavy stops at the door and says the door is how you leave.
    # 70 s in, so a new player has time to look around and take the tray first; Shoes takes the tray when Dunleavy comes,
    # and if it was never taken he leaves the cup, spork and foil (the cup bails the bowl: the first puzzle)
    # (not while he's kneeling or lying down, nor during or just after Preacher's first pipe scene: on_the_pipe; a line
    # still being said finishes first: lines wait their turn)
    "events": [{"id": "yard_call", "one_shot": True, "trigger": ALL(
        {"type": "time_after", "seconds": 70}, {"type": "time_before", "seconds": 900}, INV("cell"), MORNING, YARD_DAY, NOT_OUT,
        {"type": "not_hiding"}, NF("on_the_pipe"),   # never during Preacher's first pipe scene, nor in the 20 s after it
        # nor while Shoes's conversation is open (polish round 12: he left mid-talk, so his questions went unheard);
        # a talk left by a click in the room keeps shoes_talking set, so by 200 s the call comes anyway
        ANY(NF("shoes_talking"), {"type": "time_after", "seconds": 200})),
        # the breakfast never taken: Shoes takes the tray back and slides the cup, spork and foil out to Gus, who walks
        # over and takes them off the slot in his hand (the first-room confirmation panel: they landed in Items with no
        # one seen taking them; the tray's own reach, TRAY_SPOT, the deed on its closed-hand frame); Dunleavy comes to
        # the glass only once Shoes has said his piece
        "effects": [IF([ST("tray", "full"), NF("tray_kept")], [
                        M(SLOT_BACK, sfx="slot_clank"),
                        REACH(TRAY_SPOT, "take", ADD("styrofoam_cup"), ADD("spork"), ADD("butter_foil"), SF("tray_kept"),
                              SS("tray", "eaten"), HIDE("tray"),
                              then=[SEQ(BEAT_(FACE_US, M(KEEP_EM, speaker="Shoes")),
                                        BEAT_(*DUNLEAVY_YARD_CALL, after_voice=True, wait=0.3), in_view=False)])],
                       [IF([ST("tray", "full")], [SS("tray", "eaten"), HIDE("tray"), SOUND("slot_clank")]),
                        *DUNLEAVY_YARD_CALL])]},
               # The first evening on step-down Dunleavy takes him to the chow hall whether he knocks or not, so every
               # player who signs up meets Tank and Ruiz (the owner, Dec 15 2026). The second and third meals are a knock.
               {"id": "chow_call", "one_shot": True, "trigger": ALL(
                   INV("cell"), EVENING, F("chow_privilege"), F("chow_left", "3"), NF("ate_chow"), {"type": "not_hiding"}),
                "effects": forced_chow()}],
    # The opening: he lies on the bunk, staring at the light; he gets up during the second line (GETUP, below)
    # (lying there: the lights, then Danny; up off the bunk; then the room and breakfast through the slot. The cough
    # through the wall comes later, on his first walk back in: BACK_IN, shared.py)
    "phases": [{"id": "hole", "on_enter": [M(INTRO_LIGHTS), M(INTRO_DANNY), M(INTRO_DAY, sfx="slot_clank")]}],
    # Kroll walks the tier at night: be in the bunk (or leave the dummy there) when his light comes by (the bunk's first Hand)
    "patrols": [{
        "id": "kroll_round", "when": [NIGHT], "first_after": 30, "period": 75, "warn_seconds": 7, "notice_seconds": 1.5,
        "warn_sound": "kroll_round", "warn_cue": {"shake": 1, "color": [255, 228, 150]},
        "warn_message": KROLL_WARN, **({"warn_voice": VOICES[KROLL_WARN]} if KROLL_WARN in VOICES else {}),
        "sprite": sp("face_kroll_night", 5, 47, 8, 2),
        "stops": [{"views": ["cell_night"], "enter": 0, "leave": 6, "path": [list(SLIT_NIGHT), list(SLIT_NIGHT)], "safe_when": [ST("bunk", "dummy")]}],
        # the first time, he lets it go with a warning, so the rule is learnt before it kills (the fair-hunt rule)
        "on_caught": [IF([NF("kroll_grace")], [SF("kroll_grace"), SOUND("kroll_round"), {"type": "visual_cue", "cue": "red_pulse"},
            M("\"On your feet at two a.m., Mulvaney? In the bunk. Next time it's a write-up, and you won't like what's in it.\"",
              speaker="Kroll")],
            # shown (round 21): his torch comes in under the window and sweeps across the empty bunk, the siren.
            # Round 31 (the independent panel's round 30: the warning's caption stayed up through the whole death and
            # Kroll was never seen): his line said at once (interrupt), cutting the warning off on the catch
            [CAUGHT(DIE("Bed Check", "Sergeant Kroll's flashlight found you on your feet at two in the morning, and he wanted to know why. So did the warden. You can hear the count coming, footsteps and keys: be in your bunk, or leave someone there who looks like you."),
            # Round 32 (the independent panel's round 31: the window face a five-pixel smudge, and "That's what I
            # thought." answered nothing): the camera pushes in on his face at the food slot (as Count Off's does),
            # and he says his warning's own opening, cut from its take, on the catch
                    STEP_(0.3),   # a beat for the catch: a push in the catch's own tick is never drawn
                    STEP_(2.0, SOUND("slot_clank"), SHOW("kroll_slot"), zoom_on(DOOR_SLOT, SLOT_ZOOM, 0.6),
                          M("\"On your feet at two a.m., Mulvaney?\"", speaker="Kroll", interrupt=True), sound="kroll_round"),
                    STEP_(2.4, zoom_on(CENTRE, 1, 0.6), HIDE("kroll_slot"), *torch_walks(TORCH_IN, 2.2)),
                    # polish round 4 (Bed Check told over idle): turned to the door as the slot opens, his hands up
                    # in the torch at the end, held under the card
                    STEP_(1.6, CUE("red_pulse"), sound="siren_distant", set_="surrender"), facing="right")])],
    }],
}
