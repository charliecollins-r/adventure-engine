"""Sound and the finishing passes: room beds and music, the sounds table and cues, floors from floors.json, the speakers and
portraits, the people's own item answers, voices attached by text and talk sequences, the lint acceptances and the card's counted numbers.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .setting import *  # noqa: F401,F403  (everything the parts before this one define)

# ═════════════════════════════════════════════════════════════════════════
# 6. SOUND (scripts/make_audio.py makes every file; tools/chiptune.py renders the music from audio/songs/)
# ═════════════════════════════════════════════════════════════════════════
ROOM_SOUND = {   # view: (room bed, music)
    "cell": ("ambient_cell", "music_cell"), "cell_night": ("ambient_cell_night", "music_night"),
    "yard": ("ambient_yard", "music_yard"), "showers": ("ambient_showers", "music_yard"),
    "chow_hall": ("ambient_chow", "music_chow"), "chase_dark": ("ambient_chase", "music_escape"),
    "chase": ("ambient_chase", "music_escape"), "marsh": ("ambient_marsh", "music_dawn"),
}
FLOOR_STEPS = {"showers": "tile", "chase": "brick", "chase_dark": "brick"}   # everywhere else: sandals on concrete
def steps(kind):
    return {"sounds": [f"audio/steps/{kind}_{n}.mp3" for n in range(1, 5)], "volume": 0.5}
FLOORS = json.load(open(os.path.join(HERE, "floors.json")))   # build_floors.py: floors from the painted masks
for vid, wa in FLOORS.items():
    if vid in V:
        V[vid]["walk_area"]["floor"] = wa["floor"]
        if wa.get("blocked"):
            V[vid]["walk_area"]["blocked"] = wa["blocked"]
assert all(v["walk_area"]["floor"] for v in V.values() if "walk_area" in v), "a room has no floor in floors.json"

# ── one small creature a room (the panel's round 21: "the rooms are empty of life") ──
# advkit's creature(): each answers Look, Hand and Talk where Gus stands, and a Hand sends it off the frame (hide=False:
# its visibility never changes, so the soft-lock search carries nothing for it; its spot is put back as he comes in).
# Drawn by code (build_idle_life.py); lines unvoiced until the next voice batch.
CREATURE_ENTER = {}
def _critter(id, name, desc, at, look, hand, talk, sheet, frames, cols, seq, flee, room, size=(30, 30), fps=2):
    spr = sp(sheet, *frames, cols, fps, pass_through=False, hit_min=30, **({"sequence": seq} if seq else {}))
    o, = kit.creature(id, name, desc, at, look, hand, talk, spr, on_enter=CREATURE_ENTER, room=room, flee=flee,
                      size=size, hide=False)
    add(o)
    V[room]["objects"].append(id)
    return o
REST = [0] * 14 + [1, 1, 0, 0, 1]   # mostly still, a twitch now and then
_critter("cell_roach", "Cockroach", "A cockroach on the floor.", (640, 690.0),   # on the pale floor by the door, clear of every stand spot
         "A cockroach the size of my thumb, out for its evening walk. It has the run of the place. Lucky it.",
         "I reach for it, and it's under the door like it has a pass. The only thing in here that comes and goes.",
         "\"Evening.\" It waves an antenna at me. Friendlier than Kroll.",
         "cell_roach", (16, 8), 2, REST, ([(560, 690), (830, 668), (990, 670)], 1.6, "right"), "cell", size=(36, 24))
the("cell_roach")["visible_when"] = [EVENING]   # it comes out at dusk
_critter("yard_crow", "Crow", "A crow on the razor wire.", (701, 346.7),
         "A crow on the razor wire, picking its feet up one at a time. It sits on that wire like it pays rent.",
         "I wave an arm. It drops off the wire and flaps away over the marsh. The easy way out.",
         "\"Caw.\" Not a word back. Even the birds in here know to keep their mouths shut.",
         "yard_crow", (9, 9), 2, [0] * 10 + [1] * 6 + [0] * 4, ([(780, 260), (900, 150), (1010, 80)], 1.1, "right"), "yard")
_critter("chase_rat", "Rat", "A rat on the tunnel floor.", (480, 616),
         "A rat, sleek and wet, sniffing the draft from the left. Rats always know where the water is.",
         "It's off before my hand moves: left along the wall, toward the cold draft. Toward the river.",
         "\"Which way's out?\" No answer, but its nose stays pointed at the left-hand gate.",
         "chase_rat", (21, 9), 2, REST, ([(300, 650), (120, 684), (-60, 692)], 1.3, "left"), "chase", size=(48, 30))
_critter("shower_moth", "Moth", "A moth at the fan.", (156, 132),   # at the fan's right rim (round 27: 40% of the fan was under it; now under 30%)
         "A moth batting at the fan, round and round. That makes two of us in here going nowhere.",
         "I flap a hand at it. It drifts off over the stall and up into the steam.",
         "\"Go toward the light, buddy.\" It goes toward the fan instead.",
         "shower_moth", (40, 30), 12, None, ([(40, 60), (-60, -20)], 1.2, "left"), "showers", size=(40, 40), fps=8)
for _room, _fx in CREATURE_ENTER.items():
    V[_room].setdefault("on_enter", []).extend(_fx)
# The open gate's leaf (sprites/gate_open.png) swings toward us from its hinge at (225, 580) to its free end at (425, 650)
# and is depth-sorted by its base (y 653), so he is drawn behind it anywhere above that line. Behind the leaf (the
# arch, where he goes out) that is right; in front of it, between the leaf's foot and y 653, the bars drew over him
# (the tour's chase-gate-open stop). So while it stands open he never stands there: the floor in front of the leaf is
# blocked, and he reaches the arch round its free end. The chase's start spot is below the line (y 664).
GATE_SWEEP = [[140, 560], [225, 572], [430, 646], [474, 646], [474, 664], [140, 664]]
V["chase"]["walk_area_variants"] = [{"when": [ST("left_gate", "open")],
                                     "walk_area": {**copy.deepcopy(V["chase"]["walk_area"]), "blocked": [GATE_SWEEP]}}]
# Where he stands to use a way out (a door, a gate, the guard at it): inside the room, beside it, facing it. Without a
# walk_to he took the floor point nearest the thing's anchor, which for a guard outside a gate or the bars is the guard's
# own feet: in the yard he stood on Dunleavy, in the chow hall on the CO (Dec 17 2026: `exits` audit of every Move)
EXIT_STANDS = {
    "yard_gate": (235, 645, "left"), "dunleavy_smoke": (235, 645, "left"),          # inside the gate; Dunleavy x 46-171
    "shower_bars": (705, 690, "right"), "shower_dunleavy": (705, 690, "right"),    # inside the bars; the guards x 788 on
    "shower_kroll": (705, 690, "right"),
    "metal_detector": (660, 560, "right"), "chow_guard": (660, 560, "right"),      # left of the CO (x 725-843)
    "chase_hole": (190, 672, "left"),                                              # below the open gate's sweep
}
for _oid, (_x, _y, _f) in EXIT_STANDS.items():
    the(_oid)["walk_to"] = {"x": _x, "y": _y, "facing": _f}
# exit pills whose box's place points them wrong (the shared player picks the arrow from the box since Dec 27 2026,
# exitHint.ts): the grille low in the cell's back wall read ↑, but it is the way down into the tunnels; the chase's
# iron gate, set in the back wall on the left, read ↑ for the way out on the left (the room's own words: "the gate on
# the left"). Every other way out reads right from its box: the doors and bars on their walls, the yard gate ←, the hole
# in the cell's wall ↓, the chase's way back ←.
for _oid, _arrow in {"vent_grille": "down", "left_gate": "left"}.items():
    the(_oid)["exit_arrow"] = _arrow
adventure["character"]["footsteps"] = steps("sandal")
for v in views:
    bed, music = ROOM_SOUND[v["id"]]
    v["ambient_audio"] = f"audio/{bed}.mp3"
    v["music"] = f"audio/{music}.mp3"
    if v["id"] in FLOOR_STEPS:
        v["walk_area"]["footsteps"] = steps(FLOOR_STEPS[v["id"]])
adventure["setting"]["music"] = "audio/music_cell.mp3"
adventure["setting"]["music_volume"] = 0.35
# The opening cinematic (parts/intro.py): the bus on the causeway at night, the door slamming, the cell; no title card
# before it (the adventure card already named the game)
# (written at the end of this part, once every object is built: its last scene draws the cell from them)
# silence where the room's own sound should carry it (round 17): Kroll's 2 a.m. round (his keys, boots and torch on
# the bed track), and the dark pipe chase until the penlight is on (just pipes and drips)
adventure["setting"]["music_variants"] = [
    {"when": [INV("cell_night"), KROLL_NEAR], "music": None},
    {"when": [INV("chase_dark")], "music": None},
]
adventure["setting"]["sounds"] = {
    "item_pickup": "audio/pickup.mp3", "combine": "audio/combine.mp3", "score": "audio/score.mp3", "death": "audio/death.mp3", "win": "audio/win_jingle.mp3",
    **{k: f"audio/{k}.mp3" for k in ("slot_clank", "door_slam", "pipe_knock", "flush", "cough_pipe", "saw_rasp", "drone_buzz",
                                      "camera_servo", "padlock_snap", "kroll_round", "door_clunk", "valve_roar",
                                      "radio_sax", "cuffs", "lighter", "paper_tear", "fence_rattle", "tray_clank", "siren_distant",
                                      "door_bang", "mirror_rattle", "cart_squeak", "steam_hiss", "spork_tink")}}

# Effects are sfx= tags on the lines that make them. These sounds belong to a thing appearing instead:
# breakfast clanks through the slot whenever the tray comes back; the padlock snaps as the gate swings open.
cues = Cues()
cues.add(shows("tray"), "slot_clank")
cues.add(shows("gate_open"), "padlock_snap")
cues.apply(adventure)            # raises if a cue matched nothing; turns every sfx= tag into a play_sound

# The pixel picture: 480 x 270 game pixels, drawn with hard pixels at any window size (ADVENTURE_SCHEMA → Pixel Art)
adventure["setting"]["pixel_art"] = {"width": 480, "height": 270}
# Hovering the cell door (or any way out) when it opens names where it leads; every new item flashes on the Items tab
adventure["setting"]["exit_hints"] = True
adventure["setting"]["item_tab_pulse"] = "every"

# Talking heads (build_people.py): whoever speaks is framed beside their words (Sierra style). Each line names its
# speaker (message.speaker: from the voice cues for a recorded line, stamp_speakers below; in the source for the rest)
# and the engine frames it with that speaker's portrait (setting.speakers; Kroll's night face after dark).
adventure["setting"]["speakers"] = {
    "Shoes": {"portrait": {"image": "portraits/shoes.png", "name": "Shoes"}},
    "Dunleavy": {"portrait": {"image": "portraits/dunleavy.png", "name": "Officer Dunleavy"}},
    "Kroll": {"portrait": {"image": "portraits/kroll.png", "name": "Sgt. Kroll"},
              "variants": [{"when": [NIGHT], "portrait": {"image": "portraits/kroll_night.png", "name": "Sgt. Kroll"}}]},
    # before the pipe talk he is a voice through the wall, no face and no name (first-room panel, round 2): the knock's
    # lines name WALL_VOICE as their speaker (cell.py), which has no portrait
    "Preacher": {"portrait": {"image": "portraits/preacher.png", "name": "Preacher"}},
    "Ruiz": {"portrait": {"image": "portraits/ruiz.png", "name": "Ruiz"}},   # the owner's portrait (build_people.py)
    # his sheet's head and shoulders (build_props.py tank_portrait); top left (polish round 11: on the right, away from
    # Gus at his table, it covered the standing CO for every line; a side the portrait names is kept while it's clear of Gus)
    "Tank": {"portrait": {"image": "portraits/tank.png", "name": "Tank", "side": "left"}},
}
# his own lines: said to the camera rather than with his back to us (the engine turns him to where his mouth is drawn)
adventure["character"]["talk_facing"] = "camera"

# Recorded lines: audio/voice/voices.json (exact line text -> clip, written by scripts/install_voice.py from
# scripts/voice_cues.json) puts `voice` on every message with that text. A reworded line simply goes unvoiced.
import json as _json
# advkit.voice.attach: messages, dialogue prompts (show_dialogue.voice), random_message lines (voices), hints and their
# nudges, end cards; then the combinations' own lines.
voicekit.attach(adventure, VOICES, keys=(("text", "voice"), ("nudge", "nudge_voice"), ("reason", "voice")))
for _c in adventure["combinations"]:
    if _c.get("message") in VOICES and "voice" not in _c:
        _c["voice"] = VOICES[_c["message"]]
# who speaks each recorded line, from the voice it was recorded in (scripts/voice_cues.json): Gus narrating is unnamed
with open(os.path.join(HERE, "voice_cues.json")) as _f:
    voicekit.stamp_speakers(adventure, _json.load(_f), names={"gus": None, "preacher": "Preacher", "preacher_yard": "Preacher",
                                                         "shoes": "Shoes", "dunleavy": "Dunleavy", "kroll": "Kroll",
                                                         "ruiz": "Ruiz", "tank": "Tank", "co": "CO", "narrator": None})
# One clip plays at a time (a new voice stops the last), so where one click says several voiced lines, they become one
# `sequence` (ADVENTURE_SCHEMA → sequence): advkit.voice.chain_all, a pass over the whole file once every line has its
# voice. The first line runs in the first beat, and each later voiced line (with the sounds and unvoiced lines right
# after it) in a beat that waits for the line before it to finish (`after_voice`), so a re-recorded take re-times
# itself. Talk stays skippable (no lock_input; staged moments set it themselves, the owner, Dec 2026). in_view: leaving
# the room drops the words still to come; everything that changes the game (flags, items, states, a branch's deeds)
# runs in the first beat, so nothing is lost. A pause_before() line gets a real silence before it, with a sound in it (a
# cough); a pose held for the talk (kneeling at the pipe) ends after the last line. A deed may not change what a later
# line's branch reads: such a talk is written as two talks, one per branch, in its source.
GAP = 0.5   # breath between one speaker and the next
# One hero at a time: every pose names its sprite as the hiding one_hero_pose (one_hero_pose() and hero_pose() above); nothing may slip back
assert not bare_poses(adventure, "gus_"), f"a pose shown after a bare start_hiding: {bare_poses(adventure, 'gus_')}"
_OPENING = adventure["phases"][0]["on_enter"]
adventure["phases"][0]["on_enter"] = []   # the opening is staged by hand below
voicekit.chain_all(adventure, gap=GAP)
assert not voicekit.unmarked(adventure), f"pause_before() on a line that isn't voiced: {voicekit.unmarked(adventure)}"
# OPENING: he lies on the bunk staring at the light (the lying pose; start_hiding's object and at) through the first
# two lines, gets up off it and walks to the middle as the third starts. One sequence, each beat waiting for the line before it (no clip lengths in here).
# (only if he's still lying there: a click to walk gets him up sooner, and then this does nothing)
# getting up goes through the bunk poses (BED_UP), he stands a moment where he sat, then walks off
# he turns to us at the end of the walk: the third line has started by then, and his talking frames face the camera
GETUP = get_up([{"type": "traverse", "path": [[BED_SPOT["x"], BED_SPOT["y"]], [430, 662], [510, 660]], "seconds": 1.5,
                 "sprite_set": "walk", "facing": "right", "then": [{"type": "set_character", "facing": "down"}]}])
_lights, _danny, *_day = _OPENING
assert _lights["text"] == INTRO_LIGHTS and _danny["text"] == INTRO_DANNY and _day[0]["text"] == INTRO_DAY
# all three opening lines lock input, from the first moment of the wake (the picture fades up under the first line),
# so an early click can't put a room description ahead of the opening (the panel's round 8)
for _m in (_lights, _day[0]): _m["lock_input"] = True
adventure["phases"][0]["on_enter"] = [SEQ(
    BEAT_(LIE),
    BEAT_(_lights, wait=WAKE_HOLD),                  # as the wake starts to fade the room up, after the music's beat alone
    # (Danny's line is no longer here: it is said to Preacher, "What are you in for?", where his answer pays it off;
    # the round 16 panel heard it twice in ten minutes)
    BEAT_(GETUP, after_voice=True, wait=GAP),        # up off the bunk as the third line comes
    BEAT_(_day, wait=0.4))]   # the cough is no longer here: it comes on his first walk back in (BACK_IN, shared.py)
# the cast is credited in parts/setting.py (metadata.credits), by role

# Every conditional hint has a vague first press (H's nudge=, at the hint itself): checked here, nothing patched
for v in views:
    for h in v["hints"]:
        assert not h.get("when") or h.get("nudge"), f"{v['id']}: hint without a vague first press: {h['text'][:60]}"


def _scores(node, out):
    if isinstance(node, dict):
        if node.get("type") == "add_score":
            out[node["id"]] = node["points"]
        for v in node.values():
            _scores(v, out)
    elif isinstance(node, list):
        for v in node:
            _scores(v, out)
    return out
_total = sum(_scores(adventure, {}).values())
assert adventure["setting"]["max_score"] == _total, f"max_score {adventure['setting']['max_score']} != the points on offer, {_total}"
# People answer what's held up to them in their own voice (object fallbacks: an item nobody wrote a line for)
_KROLL = {"use_item": ["Kroll looks at what's in my hand. \"Put that away before I make it evidence, Mulvaney.\""],
          "hand": ["I keep my hands where Kroll can see them. It's the only thing he likes about me."]}
_DUNLEAVY = {"use_item": ["Dunleavy glances at my hand and back at his phone. \"That's not money, Mulvaney.\""],
             "hand": ["Dunleavy steps back. \"Hands to yourself. I've got enough problems.\""]}
_SHOES = {"use_item": ["Shoes squints at it. \"Can't eat it, can't play it. Keep it, D-14.\""]}
_PREACHER = {"use_item": ["\"I've had thirty-one years to want things. That ain't one of them.\""]}
_TANK = {"use_item": ["Tank chews, swallows, and lets it go by without comment."]}
_RUIZ = {"use_item": ["Ruiz glances at what I'm holding and goes back to his notebook. \"That is not music, D-14.\""]}
_CO = {"use_item": ["The CO taps his wand on his palm. \"Whatever that is, it goes back to your cell with you.\""]}
PEOPLE_FALLBACKS = {
    **{o: _KROLL for o in ("kroll_body", "kroll_face", "kroll_day_face", "shower_kroll")},
    **{o: _DUNLEAVY for o in ("dunleavy_body", "dunleavy_face", "dunleavy_waiting", "dunleavy_waiting_body", "dunleavy_smoke", "shower_dunleavy")},
    **{o: _SHOES for o in ("shoes_face", "shoes_body", "chow_shoes")},
    "preacher_yard": _PREACHER,
    # the pipe is Preacher's phone, but the bowl is a bowl: Gus's own line, whatever the water's doing
    "toilet": {"use_item": ["Drop that down the bowl? This plumbing keeps everything. Including grudges."]},
    **{o: _TANK for o in ("tank", "tank_stand", "tank_legs", "tank_stand_legs")},
    **{o: _RUIZ for o in ("ruiz", "ruiz_legs")},
    "chow_guard": _CO,
    # the glass reaches whoever is at it (Talk, round 20): Gus's own line, whoever that is this hour (unvoiced)
    # (two more since the first-room confirmation panel: one line came round on every item)
    "door_window": {"use_item": ["I hold it up to the wired glass. Out on the tier, nobody's buying.",
                                 "Nobody on the tier shops through a window this size.",
                                 "The glass doesn't want it. Wired glass never wants anything."]},
    # Preacher's work and his wall
    "chess_set": {"use_item": ["On Preacher's board? He'd call it cheating. He'd be right."]},
    "left_wall": {"use_item": ["I tap the wall with it. Somebody taps back. Neither of us knows what it means."]},
    # a creature isn't furniture (first-room panel, round 2)
    "cell_roach": {"use_item": ["I hold it out to the roach. It waves an antenna and walks on. Not buying."]},
}
for _o in objects:
    if _o["id"] in PEOPLE_FALLBACKS and "fallbacks" not in _o:
        _o["fallbacks"] = kit.fallback_pools(copy.deepcopy(PEOPLE_FALLBACKS[_o["id"]]), where=_o["id"])
assert {o["id"] for o in objects} >= set(PEOPLE_FALLBACKS), set(PEOPLE_FALLBACKS) - {o["id"] for o in objects}
# The breakfast things answer for themselves (the first-room confirmation panel, Dec 27 2026: the cup, spork and foil
# on the cell's things drew the same four shared catch-alls within a minute). An item's own `fallback` comes after the
# thing's own pool and before the room's, wherever it is held, so no line names the cell or the thing.
ITEM_FALLBACKS = {
    "styrofoam_cup": ["A styrofoam cup won't do that job. It barely does the cup job.",
                      "The cup holds water. That's the one trick it knows."],
    "spork": ["A plastic spork against that? The spork loses. The spork always loses.",
              "Half spoon, half fork, and no use here at all."],
    "butter_foil": ["A square of foil won't fix that. Foil's for something with wires in it.",
                    "Shiny, thin, and useless here. Like most things that shine."],
    "bread_pawn": ["I'm not wasting the pawn on that. It's a weight, not a key.",
                   "Dried bread won't move that. It'd sink a line, though."],
}
for _it in items:
    if _it["id"] in ITEM_FALLBACKS:
        _it["fallback"] = list(ITEM_FALLBACKS[_it["id"]])
assert {i["id"] for i in items} >= set(ITEM_FALLBACKS)
# Preacher's name only once Gus has it (first-impression panel, Dec 27 2026: any item on the wall said "Preacher taps
# back" on day one). A fallback line carries no condition, so the wall's catch-all says "Somebody", and after
# met_preacher every item the wall doesn't answer itself gets the recorded Preacher line (its take, b11_gus_93)
PREACHER_TAP = "I tap the wall with it. Preacher taps back. Neither of us knows what it means."
_wall = next(o for o in objects if o["id"] == "left_wall")
_had = {i.get("item") for i in _wall["interactions"] if i["verb"] == "use_item"}
_wall["interactions"] += [I("use_item", M(PREACHER_TAP, voice=VOICES[PREACHER_TAP]), [F("met_preacher")], item=_it["id"])
                          for _it in adventure["items"] if _it["id"] not in _had]

# Every person answers on screen (parts/reactions.py, the owner's "what the words say, the screen shows"): their own
# frames played on the click, Ruiz's look up and Tank's nod drawn by build_reactions.py, Gus's own beats; after the
# talks are sequences, so a reaction put in front of a line lands in that line's beat
from .reactions import react_pass as _react_pass  # noqa: E402
REACTION_COUNTS = _react_pass(adventure, VOICES)
adventure["metadata"].setdefault("lint", {})["reactions_strict"] = True

# The catch-alls are said too (voice batch 11, Dec 27 2026): every fallback line with a take becomes {text, voice}
# (setting, views', objects' and items' own fallbacks; a person's line keeps its `react`). A line with {item} or
# {object} in it stays words only: no take can say the filled-in name.
def _voice_pool(p):
    if isinstance(p, dict) and "text" not in p:
        return {k: _voice_pool(v) for k, v in p.items()}
    if isinstance(p, list):
        return [_voice_pool(x) for x in p]
    if isinstance(p, str) and p in VOICES:
        return {"text": p, "voice": VOICES[p]}
    if isinstance(p, dict) and p.get("text") in VOICES and "voice" not in p:
        return {**p, "voice": VOICES[p["text"]]}
    return p
for _node in [adventure["setting"], *adventure["views"], *adventure["objects"]]:
    if _node.get("fallbacks"):
        _node["fallbacks"] = _voice_pool(_node["fallbacks"])
for _it in adventure["items"]:
    if _it.get("fallback"):
        _it["fallback"] = _voice_pool(_it["fallback"])

# the hero speaks without a frame by design (the player is looking at him)
adventure["metadata"].setdefault("lint", {}).setdefault("no_portrait", ["Gus"])
adventure["metadata"]["lint"]["no_portrait"] += ["CO"]   # a voice past the detector, never framed
adventure["metadata"]["lint"]["no_portrait"] += [WALL_VOICE]   # Preacher through the wall before he names himself (cell.py)
# stand spots that are right as they are: at the toilet he stands in front of the wall, so at night he covers the hole
# he cut behind the bowl (it is in the wall behind him, not under his feet)
# lying, kneeling and sawing poses are shorter than the standing hero by design, each frame cropped to the figure
adventure["metadata"]["lint"]["pose_fit"] = {
    "gus_lie_back": "lying on the bunk: shorter by design; anchored on the bunk, where he lies, not where he stands to get in",
    "gus_bunk_elbow": "propped on an elbow in the bunk: shorter by design",
    "gus_bunk_knock": "lying on the bunk knocking on the wall above it (polish round 6): shorter by design, anchored on the bunk like gus_lie_back",
    "gus_saw": "kneeling at the grille with the blade: shorter by design",
    "gus_kneel_talk": "kneeling at the bowl: shorter by design",
    "gus_kneel_bail": "kneeling at the bowl: shorter by design",
    "gus_kneel_reach": "kneeling at the bowl, reaching behind it (the mirror's stash): shorter by design",
    "gus_lift": "kneeling at the grille, lifting it out: shorter by design",
    "gus_hook": "his arm raised with the line above his head: the frame is tall, the figure his own height (Gus's second drawing)",
    "gus_mirror": "his arm raised with the mirror above his head: the frame is tall, the figure his own height (Gus's second drawing)",
    "gus_hook_sock": "his arm raised with the sock in his fist, then lowered: the frame is wide for the sock, the figure his own height (polish round 5)",
}
# Validator warnings known and accepted, by class and count, each with its reason (tools/lint/accept.mjs): `make.py
# check --strict` fails on any other class, on a count that rose, and on an entry no warning matches any more
adventure["metadata"]["lint"]["accept"] = {
    "sprite-not-lit-like-its-room": {"count": 7, "why": "Gus lying on the bunk, knocking on the wall from it, up on his elbow and swinging off it (gus_lie_back, gus_bunk_knock, gus_bunk_elbow, gus_bunk_swing) is mostly his orange jumpsuit, read as warm in the cell redrawn cooler on Dec 19 2026 (he walks the same cell in the same suit unflagged); the seated legs under the chow tables (Tank sitting and standing, Ruiz) are the same orange jumpsuit as the busts above the table edge, dimmed for the table's shadow and matched to the busts' saturation (UNDER_TABLE, round 21); the redrawn hall's floor is cool teal, and tinting the legs blue would part them from their own bodies (Dec 19 2026). Shoes in the slot is in its shade since round 21"},
    "exits-answer-different-verbs": {"count": 2, "why": "two ways out take you through on Move only on purpose (exit-verbs.mjs counts a Hand that matches the Move since Dec 22 2026): a Hand on the hole back into the cell is Gus's voiced 'Not yet.' (going back is a choice, never a slip of the hand), and Kroll at the shower bars answers Hand as he answers Talk, with the voiced 'Done, Mulvaney?' prompt, the way out among its choices"},
}
# the day faces at the door window (and Kroll's at the night slot) are read at two sheet pixels a game pixel (art.py face_sp, round 21)
adventure["metadata"]["lint"]["fine_sprites"] = {f"sprites/{f}.png": 2 for f in FINE_FACES}   # (Kroll at the night slot is on the game's grid again since round 30)
# one spelling: American, the setting's (tools/lint/locale.mjs)
adventure["metadata"]["lint"]["deed_before_pose"] = {
    "toilet": "getting up from the bowl (stand_up, the goodbyes): the kneel pose is put away with the hiding, then he "
              "steps off the bowl (polish round 2); the step is the walk after the deed, not a pose the hide runs under"}
adventure["metadata"]["lint"]["locale"] = "en-US"
# every pickup taken on screen, his hand on the thing as it goes (shared.py TAKE; tools/lint/pickups.mjs)
adventure["metadata"]["lint"]["pickups"] = True
# and every item his own words say he takes is taken on him (round 24: the tray, the hair, the strip were only told)
adventure["metadata"]["lint"]["told_pickups"] = True
# a first-person hand deed said over its sound with nothing shown on him (tools/lint/told-deed.mjs; round 24)
# the lint's round 15 verbs (the Marguerite, Dec 23 2026) take in "I fold": the note to Danny is folded as the voiced
# line ends, an aside over the paper's rustle; a fold pose would be a new sheet
adventure["metadata"]["lint"]["told_deed"] = {
    "request_form": "the note to Danny is folded as the voiced line ends, an aside over the paper's rustle"}
adventure["metadata"]["lint"]["covered_hotspot"] = {"chase_hole": "pitch dark: the whole room answers as chase_dark until the penlight is on; the hole is clicked in the lit chase"}
# phrases quoted on purpose: the two verses and the kite's words, read again where the player counts them
# and four sentences said word for word in two voiced lines each: their words can't change without losing the take, so
# they wait for the next voice batch (the owner's voice ask on the dashboard), then come off this list
adventure["metadata"]["lint"]["repetition"] = {"allow": ["And God said, Let there be light", "Our soul is escaped as a bird", "when the watcher looks away",
                                                        "A black square into the crawlspace", "across the hair from the drain", "It needs something to bind it",
                                                        "Pipes ticking, the tier breathing, keys somewhere far off"]}
# lines that say a thing reacts where nothing is drawn (tools/lint/reactions.mjs), right as they are
adventure["metadata"]["lint"]["reactions"] = {
    "treeline": "the butter foil 'winks at the sun' in Gus's own hand: the item glinting, not the pines reacting",
    "yard_camera": "the same foil line; the camera's own whir plays camera_servo",
    "shower_fan": "the fan hums all the time: its blades turn on screen and its hum is in the showers' room bed",
    "shower_mirror": "the mirror is painted on the wall by its last screw: its wobble is heard (mirror_rattle), not drawn",
    "tank_stand": "Tank stands only in the seconds before the Food Fight card; the radio line is his seated answer, copied",
    "tank_stand_legs": "the same standing Tank's legs",
}
adventure["metadata"]["lint"]["stand_spot"] = {
    "preacher_yard": "side-on at the fence (polish round 5), his open palm on the wire over Preacher's hooked hands for the Hand line; his figure's box takes in Preacher's near arm, his body stands clear to the left on film",
    "toilet": "in front of the bowl; the cut grille hole is in the wall behind him",
    "toothpaste_tube": "at the sink beside the bowl; the cut grille hole is in the wall behind him",
    "sink": "at the sink, his fist on the tap (take_up_fist); the cut grille hole is in the wall behind him",
    "toilet_paper_roll": "under the shelf, his fist on the roll (take_up_fist); the cut grille hole is in the wall behind him",
    "chess_set": "under the shelf; the cut grille hole is in the wall behind him",
    "shower_head": "under the shower: the drip falls from the head to the wall's foot behind him, as a shower's should",
    "blanket": "the window's bar of sun lies across the floor by the bunk: he stands in the light, as anyone would",
    "kitchen_door": "the floor's corner by the left table: the spoon lies on the table's near end, drawn in front of him",
    "dish_cart": "the floor's corner by the left table: the spoon lies on the table's near end, drawn in front of him",
    "tank": "level with Tank's end of the table: the spoon lies on its near end, drawn in front of him",
    "tank_stand": "the same spot, Tank standing",
    "tank_legs": "the same spot, Tank's legs under the table",
    "tank_stand_legs": "the same spot, Tank standing",
}
# the card's voiced lines, counted from the adventure itself (advkit.voice's lines, as `voice.py --report` reads them):
# the distinct lines with a take, so the card can't go stale when lines are voiced or reworded (it said 579 from
# voices.json, which counts takes, not lines in the game)
_voiced = {_n.get(_t) for _t, _k, _n in voicekit._lines(adventure, []) if _n.get(_k)}
# and the voiced places a line is said, as `voice.py --report`'s "lines voiced" counts them (the same words said at
# two objects count twice there). The card gives both, so a reader who runs the report gets the same numbers. (The
# report's per-room "unique" sum is neither: cell and cell_night share their objects, so it counts those twice.)
_voiced_all = sum(1 for _t, _k, _n in voicekit._lines(adventure, []) if _n.get(_k))
# ways to die = the distinct death cards (a lose card's title), points = setting.max_score: counted, never typed
_deaths = set()
def _find_deaths(node):
    if isinstance(node, dict):
        if node.get("type") == "game_over" and node.get("result") == "lose":
            _deaths.add(node.get("title") or node.get("reason"))
        for _v in node.values():
            _find_deaths(_v)
    elif isinstance(node, list):
        for _v in node:
            _find_deaths(_v)
_find_deaths(adventure)
# the headline is `voice.py --report`'s own game-wide count (coverage_total: each line once, though cell and
# cell_night share objects), so a reader who runs the report lands on the card's numbers exactly
_cov_voiced, _cov_total = voicekit.coverage_total(adventure)
_all_lines = sum(1 for _t, _k, _n in voicekit._lines(adventure, []))
_counted = {"VOICED": f"{_cov_voiced:,}", "VOICED_LABEL": f"of {_cov_total:,} different lines voiced ({_voiced_all:,} of {_all_lines:,} counting repeats)", "DEATHS": str(len(_deaths)), "MAX_SCORE": str(adventure["setting"]["max_score"])}
for _st in adventure["metadata"]["made_stats"]:
    _st["n"], _st["label"] = _counted.get(_st["n"], _st["n"]), _counted.get(_st["label"], _st["label"])

# The opening cinematic (parts/intro.py): the bus on the causeway at night, the door slamming, the cell; no title card
# before it (the adventure card already named the game). Its last scene is the cell drawn from the built objects as the
# game starts, Gus lying on the bunk as the opening's first beat (LIE) shows him, so the cut into play changes nothing.
from . import intro as _intro  # noqa: E402
_landing = _intro.start_sprites(adventure, adventure["setting"]["initial_view"], extra=[LIE["object"]])
_cell_view = next(v for v in views if v["id"] == adventure["setting"]["initial_view"])
_scenes = _intro.scenes(_landing, _cell_view.get("ambient_lighting", {}).get("lights", []))
if _scenes:
    adventure["setting"]["intro_title"] = False
    adventure["setting"]["intro_scenes"] = _scenes

# One rule for the hero's name tag (round 20 Polish Lead: "Gus" showed over some of his lines only, the ones written
# with speaker="Gus", such as his spoken choices): the box names the others, never Gus; his own words go untagged,
# narrated or said aloud, as stamp_speakers already leaves his recorded lines (names={"gus": None}).
def _untag_hero(node):
    if isinstance(node, dict):
        if node.get("type") in ("message", "show_dialogue") and node.get("speaker") == "Gus":
            del node["speaker"]
        for _v in node.values():
            _untag_hero(_v)
    elif isinstance(node, list):
        for _v in node:
            _untag_hero(_v)
_untag_hero(adventure)

# The passwords last, from the finished game (its own passwords aren't read): each the route's state where its code is
# shown, replayed in the engine (scripts/passwords.py, advkit.adventure.password_from_route).
adventure["setting"]["passwords"] = __import__("passwords").build(adventure)
# walk then shuffle (tools/lint/walk-shuffle.mjs, from this game's tray, Dec 24 2026): on, with the one shuffle kept
adventure["metadata"]["lint"]["walk_shuffle"] = {
    "tray": "paid at the tray (the door, its window, the slot and Dunleavy each take it in one walk, PAY_STAND), bribe() walks him on to the slot; the tray's own stand spot is where his hand takes the breakfast, a far more common click on a yard morning",
    "bunk": "the spork and the dummy head on the bunk go straight to the reach spot (in_place) whenever he is up; only from a hiding pose (lying in it, kneeling at the bowl) does he get up, walk to the bunk's side and reach"}
# the slot pose played from the tray: bribe() walks him to the pose's own spot first (a traverse the lint doesn't follow)
adventure["metadata"]["lint"].setdefault("pose_fit", {})["gus_slot"] = (
    "paid at the tray, bribe() walks him to the slot pose's own spot (PAY_SPOT, the floor point nearest (765, 622)) before it plays (Dec 24 2026)")
# polish round 3: the step-down form is slid under the door crouched at the gap, and the bolted grille's Hand kneels
# with his hands on its bars: each walks him to the pose's own spot first (a traverse the lint doesn't follow)
adventure["metadata"]["lint"]["pose_fit"]["gus_kneel_grille"] = (
    "kneeling at the grille, his hands on the bars: the Hand walks him to the pose's own spot (GRILLE_FEEL) before it plays; shorter by design")
adventure["metadata"]["lint"]["pose_fit"].setdefault("gus_crouch", (
    "crouched at the door's gap: the step-down form's choice walks him there (GAP_CROUCH) before it plays"))
