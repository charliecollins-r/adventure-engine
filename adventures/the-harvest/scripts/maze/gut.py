"""The maze: the Gut (zone 2). REVAMP.md section 3 is the contract: view ids, flags in and out, items, points.

The ship's green insides, where the Vesk colony lives. A small loop of rooms round the sinew bridge, where the Queen's
three asks can be met in any order:

    act1_gut_ledge (the Warren) ─E─ act1_gut_vera
        │ N                    └─S─ act1_gut_valve (shut until kin) ──↑── act1_core_duct (the Purge Core)
    act1_gut_bridge (the Warden's crossing) ─E─ act1_gut_camp ─ act1_gut_last_hide (sub-view: Jo Okafor)
        │ N                                  └─W─ act1_gut_hollow ─ act1_gut_archivist (sub-view)
    act1_gut_eggs ── act1_gut_brood (the guards; the drop-hole down to the valve, once kin) ── act1_gut_queen

The people, set up before they pay off:
- Vera Halloran (the alcove off the ledge): the Gut's guide. She names the Queen's three asks, says the Wardens hunt
  by the Choir's smell (the specimen tag), and gives her patch to take her name home (the win card's epilogue).
- Jo Okafor, the escapee: the "M & J. Always." of the wedding ring from the morgue. Her camp's wall has the bearded
  man and the Earth she drew; her journal (her last hide) teaches the greeting, long-short-long, and says the Queen
  turned her away because she wouldn't give up her tag.
- The Archivist: the colony's memory. Fed the odd data crystal from the first floor, it plays a Choir engineer's log
  about the Siphon Root (gut_root_known, optional).
- The Queen: the greeting knocked on her shell (the rhythm widget gut_greeting), the tag swapped for a hollowed one
  (the Wardens lose his smell: the patrol stops), and the promise to carry her egg to the Root. Then the gifts.

In: od_done (set by the Outer Ducts on the move into act1_gut_ledge, with the checkpoint `gut`).
Out: gut_kin, gut_valve_open, gut_root_known (optional), the items lung_sac, call_stone, queen_egg, hollowed_tag
(specimen_tag gone) and maybe mission_patch; the checkpoint `core` through the valve into act1_core_duct.

Declared here and written into adventure.json by scripts/build_maze.py. Edit this file, never adventure.json.
New lines are subtitles (no voice spent). Floors: scripts/maze/floors_gut.py; the valve's cut-out: gut_cutouts.py.
"""
from ._kit import *
from . import gut_cutouts
from advkit.adventure import NAV_COLOR

VIEWS = []
OBJECTS = []
ITEMS = []
EVENTS = []
PATROLS = []
CYCLES = []
METERS = []
PURSUERS = []
PUZZLE_WIDGETS = []
COMBINATIONS = []
ACTIONS = []      # setting.actions (player actions shown on the HUD)

LEDGE, VERA, BRIDGE, CAMP, HIDE = "act1_gut_ledge", "act1_gut_vera", "act1_gut_bridge", "act1_gut_camp", "act1_gut_last_hide"
HOLLOW, ARCH, EGGS, BROOD, QUEEN, VALVE = ("act1_gut_hollow", "act1_gut_archivist", "act1_gut_eggs", "act1_gut_brood",
                                          "act1_gut_queen", "act1_gut_valve")
CORE_ENTRY = {"x": 480, "y": 660, "facing": "up"}       # game.py's MAZE_ENTRY["core"]


def at(x, y, facing):
    return {"x": x, "y": y, "facing": facing}


_ANSWER = {"message", "random_message", "show_dialogue", "play_sound", "sequence", "visual_cue", "camera_zoom", "play_animation"}


def ASK(label, then, when=None, ends=False, leave=False):
    """A dialogue choice the pilot says out loud, then the answer (CH's shape: his words and every deed in the first
    beat, the words and sounds after). Unvoiced for now, so the answer waits on the reading time, not after_voice.
    In a conversation that comes back (DLG(..., return_=True)): ends=True closes it after this answer, leave=True makes
    this the way out (Esc picks it)."""
    words = label.strip().strip('"\u201c\u201d')
    state = [e for e in then if e.get("type") not in _ANSWER]
    answer = [e for e in then if e.get("type") in _ANSWER]
    beats = [BEAT(M(words), *state)] + ([BEAT(*answer, wait=0.3)] if answer else [])
    return {"label": label, "then": [SEQ(*beats)], **({"when": list(when)} if when else {}),
            **({"ends": True} if ends else {}), **({"leave": True} if leave else {})}


# the four rooms on one painted frame (a round green floor between two pipe elbows): the hero grows toward us
FRAME_DEPTH = {"far_y": 516, "far": 0.85, "near_y": 719, "near": 1.15}


def walking(view_id, depth):
    return {**MAZE_FLOOR(view_id), "depth_scale": depth, "footsteps": SOFT_STEPS}


def subview(*args, **kw):
    """A close-up sub-view (back_label, no floor, no hero)."""
    v = maze_view(*args, **kw)
    v.pop("character", None)
    v.pop("enter_sound", None)
    return v


# ── the Queen's three asks, and where each stands: the hint ladder every Gut room shares (last match wins) ──────────
GREETING_KNOWN, GUARDS, GREETED = F("gut_greeting_known"), F("gut_guards_passed"), F("gut_queen_greeted")
HOLLOWED, PROMISED, KIN, OPEN = F("gut_tag_hollowed"), F("gut_promised"), F("gut_kin"), F("gut_valve_open")


def ladder(*last):
    """The Gut's hints, least to most specific: the zone's next goal, then `last` (a Warden near), which must win."""
    return [
        H("I'm not the first human down here. Somebody in the Gut knows how it works: the alcove east of the ledge.",
          nudge="Somebody grew into the wall east of the ledge. Somebody human."),
        H("The Queen wants three things: her own greeting, the Choir's mark off me, and a promise. Her court is north, past the egg sacs.",
          when=[F("gut_asks_known")], nudge="Vera told me what the Queen wants. Three things."),
        H("The woman who came before me wrote the colony's greeting down. Her camp is east of the sinew bridge.",
          when=[F("gut_asks_known"), NF("gut_greeting_known")], nudge="Someone else got this far. Her camp's off the bridge."),
        H("Long, short, long. The guards in the brood chamber want it, then the Queen: I knock it on her shell.",
          when=[GREETING_KNOWN, NF("gut_queen_greeted")], nudge="I know their greeting now. Back over the bridge and past the egg sacs, someone should hear it."),
        H("She heard me. Now the Choir's mark: I give her my specimen tag.",
          when=[GREETED, NF("gut_tag_hollowed")], nudge="She keeps sniffing at my wrist."),
        H("Two asks done. The last is a promise: I talk to her.",
          when=[GREETED, HOLLOWED, NF("gut_promised")], nudge="She's waiting for me to say something."),
        H("I'm kin. The drop-hole in the brood chamber goes down to the Heart Valve, and the valve goes into the Core.",
          when=[KIN], nudge="Kin. The colony will open the way for me now."),
        H("The valve's open. Through it, into the Purge Core.", when=[OPEN]),
        *last,
    ]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 1. The Warren (the ledge): the arrival
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
LEDGE_DEPTH = {"far_y": 596, "far": 0.95, "near_y": 719, "near": 1.15}

gut_ledge_duct = obj("gut_ledge_duct", "The Sealed Duct", "The duct I came out of. The membrane has closed over it.",
    0, 380, 150, 180, walk_to=(130, 650, "left"), label="The sealed duct", color=NAV_COLOR, interactions=[
        I("look", M("The duct I came out of. The membrane has grown shut over it, the gas behind. No going back that way.")),
        I("move", M("The membrane has sealed behind me. Warm, and it pushes back.")),
        I("hand", M("Warm, and it pushes back. The ship doesn't want me back in its gas either.")),
        I("talk", M("I listen at the membrane. On the other side, the gas, sighing.")),
    ])

gut_ledge_city = obj("gut_ledge_city", "The Warren", "A city of honeycomb homes on the ribs, over a glowing pool.",
    300, 190, 420, 360, walk_to=(480, 652, "up"), look_range=False, label="The Warren", interactions=[
        I("look", M("A city. Honeycomb homes glued along every rib, lamp-eyes in the cells, and far down a pool lit green from inside. "
                    "A whole people has lived here a long time, right under the Choir's skin.")),
        I("hand", M("The lip of the ledge, then nothing but green light a long way down. I keep my hands on the ribs.")),
        I("talk", M("\"Hello?\" My voice carries out over the city and comes back as clicking, from a hundred cells at once. Then nothing.")),
    ])

gut_ledge_scout = prop("gut_ledge_scout", "A Vesk Scout", 330, 652,
    sprite_file("sprites/vesk_scout.png", columns=2, scale=0.14, frame_when=[{"when": [], "frame": 1}]),
    desc="A pale scout, bolting.")

gut_ledge_to_vera = EXIT("gut_ledge_to_vera", "Vera's Alcove", 880, 440, 80, 150, VERA, at(480, 690, "up"),
    look="An alcove off the ledge, east. In there, a breath slower than the ship's.", arrow="→")
gut_ledge_to_bridge = EXIT("gut_ledge_to_bridge", "The Sinew Bridge", 430, 260, 130, 260, BRIDGE, at(480, 462, "up"),
    look="Straight on, north: a bridge of sinew across the Warren.", arrow="↑")
gut_ledge_to_valve = EXIT("gut_ledge_to_valve", "Down to the Heart Valve", 380, 692, 220, 28, VALVE, at(480, 690, "up"),
    look="A ramp of rib down under the ledge, to a valve the size of a door.", arrow="↓")

VIEWS.append(maze_view(LEDGE, "The Warren", "backgrounds/maze/maze_warren_1.webp", "gut", at(160, 660, "right"),
    ["gut_ledge_duct", "gut_ledge_city", "gut_ledge_scout", "gut_ledge_to_vera", "gut_ledge_to_bridge", "gut_ledge_to_valve"],
    ladder(), walk_area=walking(LEDGE, LEDGE_DEPTH),
    particles=[{"kind": "drift", "region": [[330, 500], [720, 500], [720, 610], [330, 610]], "count": 10, "angle": -90,
                "spread": 25, "speed": 6, "sway": 6, "size": [3, 6], "period": [6, 11], "color": [150, 255, 190], "opacity": 0.14}]))
OBJECTS += [gut_ledge_duct, gut_ledge_city, gut_ledge_scout, gut_ledge_to_vera, gut_ledge_to_bridge, gut_ledge_to_valve]

EVENTS.append({"id": "gut_scouts_scatter", "one_shot": True, "trigger": INV(LEDGE), "effects": [
    SOUND("vesk_chitter_1"),
    MOVE_OBJ("gut_ledge_scout", [(560, 650), (990, 610)], 1.4, facing="right", hide_at_end=True, fade_out=0.3),
    M("Something pale bolts along the ledge and away into the city. I smell of the Choir. Down here, that must be the smell of whatever burns them."),
]})


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2. Vera's Alcove: the Gut's guide
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
VERA_ASKS = [
    M("\"Three things. She has to hear you speak her way: the colony's greeting. The woman before you wrote it down; her camp's past the bridge, east.\""),
    M("\"She won't have the Choir's mark near her brood. That tag on your wrist. Give it up.\""),
    M("\"And a promise. She'll tell you what. Don't make it unless you mean it. She can smell a lie.\""),
]

vera_talk = DLG("\"Thirty years,\" she says, thin as paper. \"The Choir threw me down here to die. The Vesk grew me into the wall to live. "
                "My lungs clean their air.\" Her eyes find mine. \"Ask.\"", [
    ASK('"Who are you?"', [M("\"Vera Halloran. Life support, on a little station nobody remembers. They took the whole crew. I'm what's left.\""),
                          M("\"Don't look so sorry. They chose kindness. Most things down here did.\"")]),
    ASK('"How do I get out of here?"', [SF("gut_asks_known"),
        M("\"Through the Core. The colony can't go there, but you can, if they let you through the Heart Valve. And they only open it for kin.\""),
        M("\"Be kin, then. The Queen asks three things of anyone who wants to be.\""), *VERA_ASKS], when=[NF("gut_asks_known")]),
    ASK('"What does the Queen want?"', [*VERA_ASKS], when=[F("gut_asks_known")]),
    ASK('"What hunts down here?"', [
        M("\"Wardens. The ship's own white cells. Long and pale and blind, and they hunt by smell: the Choir's smell on something that isn't Choir.\""),
        M("\"That tag of yours stinks of it. When you hear dry clicking, get into a fold and hold still.\"")]),
    ASK('"Can I do anything for you?"', [ADD("mission_patch"), SF("gut_patch_taken"), SCORE("gut_vera_patch", 2),
        M("With stiff fingers she works the patch off her old suit and presses it into my hand."),
        M("\"Halloran. Life support. Take my name home. Tell them I kept the air clean to the end.\"")],
        when=[NF("gut_patch_taken")]),
    ASK('"I\'ll come back."', [M("\"I'll be here,\" she says. \"I'm not going anywhere.\" Then, drier: \"That was a joke.\"")], leave=True),
], return_=True)   # a conversation: her questions come back after each answer until he says goodbye (owner, Dec 19 2026)

gut_vera = obj("gut_vera", "Vera Halloran", "A woman grown into the wall, breathing slits glowing round her.",
    350, 150, 260, 330, walk_to=(480, 560, "up"), interactions=[
        I("look", M("A woman the colony grew into the wall, long grey hair threaded with roots, Vesk breathing-slits glowing in the flesh round her. "
                    "Her old suit still has a name on it: HALLORAN.")),
        I("talk", vera_talk),
        I("hand", M("Her hand is cool and dry where it comes out of the wall. She squeezes back, faintly.")),
        U("specimen_tag", M("\"Not to me,\" Vera says. \"To her. The Queen. She's the one who wants it gone.\"")),
        U("wedding_ring", M("\"M and J,\" she reads. \"There was a J. Okafor down here. Orange suit, kept a camp past the bridge. "
                            "Went to the Core alone. Go and see her.\"")),
        U("data_crystal_personal_log", M("\"Choir writing. I can't read it. The Archivist eats things like that, in the hollow past the bridge. West.\"")),
    ], fallbacks={"use_item": ["\"Keep your {item},\" Vera says. \"I've got all I need. Air.\"",
                               "She looks at the {item} a long time. \"I'd forgotten things like that.\""]})

gut_vera_slits = obj("gut_vera_slits", "Breathing Slits", "Glowing slits in the flesh round Vera, opening and closing.",
    240, 170, 100, 240, walk_to=(400, 560, "up"), look_range=False, interactions=[
        I("look", M("The slits glow amber, open, close, in time with her breathing. The colony's air goes in dirty and comes out clean. She's a lung.")),
        I("hand", M("Warm air puffs out against my palm. Clean. Cleaner than anything up on the deck.")),
    ])

gut_vera_back = EXIT("gut_vera_back", "Back to the Warren", 380, 692, 220, 28, LEDGE, at(860, 650, "left"),
    look="Back out onto the ledge.", arrow="↓")

VIEWS.append(maze_view(VERA, "Vera's Alcove", "backgrounds/maze/maze_vera.webp", "gut", at(480, 690, "up"),
    ["gut_vera", "gut_vera_slits", "gut_vera_back"], ladder(), walk_area=walking(VERA, FRAME_DEPTH),
    ambient_lighting={"lights": [light(0.29, 0.38, 0.12, [255, 150, 60], 0.6, 0.3, 0.12), light(0.69, 0.38, 0.12, [255, 150, 60], 0.6, 0.3, 0.12)]}))
OBJECTS += [gut_vera, gut_vera_slits, gut_vera_back]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3. The Sinew Bridge: the Warden's crossing
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
BRIDGE_DEPTH = {"far_y": 406, "far": 0.7, "near_y": 476, "near": 0.76}
PILLARS = [[[298, 0], [364, 0], [364, 720], [298, 720]], [[714, 0], [774, 0], [774, 720], [714, 720]]]


def fold(id, x, label, stand):
    return obj(id, label, "A cold fold of sinew behind the pillar, just big enough for me.", x - 36, 330, 72, 170,
        walk_to=stand, hiding_spot=True, interactions=[
            I("hand", [M("Into the fold behind the pillar. I press my back into the cold sinew and stop breathing."), START_HIDING],
              when=[NEAR("gut_warden")]),
            I("look", M("A fold of cold sinew behind the pillar, out of the air that moves along the bridge. Room for one, if I breathe shallow.")),
            I("hand", [M("I tuck myself into the fold to try it. Cold, tight, and nothing moving past could smell me in here."), START_HIDING]),
            I("talk", M("I whisper into the fold. It swallows the sound whole. Good.")),
        ])


gut_bridge_fold_w = fold("gut_bridge_fold_w", 331, "The West Fold", (332, 456, "right"))
gut_bridge_fold_e = fold("gut_bridge_fold_e", 744, "The East Fold", (744, 452, "left"))

gut_bridge_drop = obj("gut_bridge_drop", "The Drop", "Mist, a long way down.", 380, 500, 300, 160, look_range=False, interactions=[
    I("look", M("Under the bridge, green mist, and under the mist, more mist. Nothing I'd want to fall into.")),
    I("hand", M("I am not reaching over the edge of a bridge made of muscle.")),
])

gut_bridge_to_hollow = EXIT("gut_bridge_to_hollow", "The Archivist's Hollow", 0, 360, 50, 110, HOLLOW, at(480, 690, "up"),
    look="West, off the end of the bridge: a hollow lined with something pale.", arrow="←")
gut_bridge_to_camp = EXIT("gut_bridge_to_camp", "The Escapee's Camp", 910, 350, 50, 110, CAMP, at(480, 690, "up"),
    look="East, off the end of the bridge: a warm light, like a lantern. Somebody's camp.", arrow="→")
gut_bridge_to_eggs = EXIT("gut_bridge_to_eggs", "The Egg Sacs", 450, 200, 150, 200, EGGS, at(480, 690, "up"),
    look="North, where the bridge meets the far wall: a glow the colour of honey. The nursery.", arrow="↑")
gut_bridge_to_ledge = EXIT("gut_bridge_to_ledge", "Back to the Warren", 400, 676, 180, 44, LEDGE, at(480, 652, "down"),
    look="Back to the ledge where I came in.", arrow="↓")

VIEWS.append(maze_view(BRIDGE, "The Sinew Bridge", "backgrounds/maze/maze_warren_2.webp", "gut", at(480, 462, "up"),
    ["gut_bridge_fold_w", "gut_bridge_fold_e", "gut_bridge_drop", "gut_bridge_to_hollow", "gut_bridge_to_camp",
     "gut_bridge_to_eggs", "gut_bridge_to_ledge"],
    ladder(H("Clicking. A Warden's coming along the bridge: into the fold behind a pillar, now, or off the bridge.",
             when=[NEAR("gut_warden")])),
    walk_area=walking(BRIDGE, BRIDGE_DEPTH),
    foreground=[{"polygon": p} for p in PILLARS]))
OBJECTS += [gut_bridge_fold_w, gut_bridge_fold_e, gut_bridge_drop, gut_bridge_to_hollow, gut_bridge_to_camp,
            gut_bridge_to_eggs, gut_bridge_to_ledge]

PATROLS.append({
    "id": "gut_warden", "name": "A Warden crossing the sinew bridge",
    # it hunts the Choir's smell: once the brood have eaten the tag hollow, it never comes for him again
    "when": [F("od_done"), NF("gut_tag_hollowed")],
    "first_after": 25, "period": 40, "warn_seconds": 8, "notice_seconds": 0.6,
    "warn_sound": "warden_click", "enter_sound": "warden_click", "nearby_sound": "warden_click_far",
    "warn_message": "Dry clicking, getting closer. A Warden.",
    "warn_cue": {"shake": 1.5, "color": [140, 255, 170]},
    "sprite": sprite_file("sprites/warden_crawl.png", columns=4, frame_rate=5, scale=0.3),
    "shadow": {"width": 150, "height": 10, "opacity": 0.4, "offset_y": -2},
    "stops": [{"views": [BRIDGE], "enter": 0, "leave": 10, "path": [[1010, 398], [720, 448], [480, 466], [300, 452], [-60, 398]],
               "flip": True,
               "warn_message": "Dry clicking from the far end of the bridge, coming my way: a Warden. Into a fold behind a pillar, or off the bridge.",
               "nearby_message": "Out on the sinew bridge, dry clicking goes past: a Warden crossing. I stay put till it's gone."}],
    "on_caught": [IF([NF("gut_warden_grace")],
        [SF("gut_warden_grace"), SOUND("warden_click"), CUE("red_pulse"),
         M("It stops over me. A blind head the size of my chest sniffs down my arm to the tag, and stops there, puzzled: Choir, and not Choir. "
           "It clicks, and moves on. It won't be puzzled twice.")],
        [DIE("Smelled", "The Warden found the Choir's smell on your wrist and took you for something the ship had lost.\n\n"
             "A Warden crosses the sinew bridge every forty seconds, and you hear it clicking before it comes. Hide in a fold behind a pillar, "
             "or be off the bridge. The Queen can take that smell off you for good.", sound="warden_click")])],
})


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4. The Escapee's Camp and her last hide: Jo Okafor, who taught herself the greeting
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
gut_camp_tally = obj("gut_camp_tally", "Tally Marks", "Rows and rows of tally marks, scratched into the wall.",
    380, 280, 230, 170, walk_to=(480, 560, "up"), interactions=[
        I("look", M("Tally marks, in fives, row after row. I count the rows and stop counting. She was down here more than a year, marking every day.")),
        I("hand", M("The scratches are deep, made with something sharp and a lot of patience. Day after day after day.")),
    ])

gut_camp_drawing = obj("gut_camp_drawing", "A Drawing", "A charcoal drawing of a bearded man, and a little Earth beside him.",
    420, 140, 140, 130, walk_to=(480, 560, "up"), interactions=[
        I("look", M("A bearded man in charcoal, smiling, and beside him a little Earth. Under him, one letter: M. "
                    "The lab wall said M. OKAFOR. The man in the morgue had a beard."), when=[F("scrawl_read")]),
        I("look", M("A bearded man in charcoal, smiling, and beside him a little Earth. Under him, one letter: M. Somebody she missed.")),
        I("hand", M("Charcoal smudges my thumb. She drew him over and over; there are ghost lines of other tries underneath.")),
        U("wedding_ring", M("I hold the ring up to the drawing. M and J. Always. He died upstairs on day three. She lived down here a year, drawing his face.")),
    ])

gut_camp_bedroll = obj("gut_camp_bedroll", "Her Bedroll", "A thermal blanket and a folded flight jacket.",
    245, 462, 200, 128, walk_to=(360, 610, "left"), interactions=[
        I("look", M("A thermal blanket, rolled neat, and a flight jacket folded for a pillow. Somebody who kept her things tidy because it was the last thing she could keep.")),
        I("hand", M("Cold. Nobody's slept in it for a long time.")),
    ])

gut_camp_lantern = obj("gut_camp_lantern", "The Lantern", "A lantern burning fat.",
    684, 470, 72, 96, walk_to=(620, 600, "right"), interactions=[
        I("look", M("A lantern burning a lump of rendered fat. Still burning. The colony keeps it fed, long after she stopped.")),
        I("hand", M("Warm. The fat's fresh. The colony keeps her lamp lit.")),
    ])

gut_camp_map = obj("gut_camp_map", "Her Map", "A map scratched on a scrap of hide.", 760, 500, 150, 170, walk_to=(612, 652, "right"),
    interactions=[
        I("look", M("Her map of the Gut, in a careful human hand: the ledge, the bridge, this camp, a curl for the court in the north. "
                    "Under the ledge, a ring with three lines in it, and beside it: KIN ONLY.")),
    ])

gut_camp_to_hide = obj("gut_camp_to_hide", "Her Last Hide", "A gap between the ribs where the lantern light doesn't reach.",
    40, 190, 150, 330, walk_to=(350, 660, "left"), label="Her last hide", color=NAV_COLOR, interactions=[
        I("look", M("A gap between the ribs, west, where the lantern light gives up. A smear of orange, in there.")),
        I("move", VIEW(HIDE)),
        I("hand", VIEW(HIDE)),
    ])
gut_camp_back = EXIT("gut_camp_back", "Back to the bridge", 380, 692, 220, 28, BRIDGE, at(880, 427, "left"),
    look="Back out to the sinew bridge.", arrow="↓")

VIEWS.append(maze_view(CAMP, "The Escapee's Camp", "backgrounds/maze/maze_camp.webp", "gut", at(480, 690, "up"),
    ["gut_camp_tally", "gut_camp_drawing", "gut_camp_bedroll", "gut_camp_lantern", "gut_camp_map", "gut_camp_to_hide", "gut_camp_back"],
    ladder(), walk_area=walking(CAMP, FRAME_DEPTH),
    ambient_lighting={"lights": [light(0.75, 0.72, 0.2, [255, 170, 80], 0.9, 0.35, 0.22)]}))
OBJECTS += [gut_camp_tally, gut_camp_drawing, gut_camp_bedroll, gut_camp_lantern, gut_camp_map, gut_camp_to_hide, gut_camp_back]

JOURNAL = M("Her journal, in the same careful hand as the map: \"Their greeting is knocked, not said. LONG, short, LONG. It means 'I come to listen.' "
            "The guards let me by for it. The Queen didn't. She smelled the tag on me, the Choir's mark, and I couldn't give it up. "
            "It was clipped on me the day they took us both. It's the last thing I've got from the day I last saw Mike. "
            "So I'll try the Core alone.\" The rest of the pages are blank.")

gut_hide_jo = obj("gut_hide_jo", "Jo Okafor", "A woman in an orange flight suit, curled on her side. Long dead.",
    450, 460, 430, 240, interactions=[
        I("look", M("A woman in a burned orange flight suit, curled toward the wall, scorched down one side the way only a furnace burns. "
                    "The name tape reads J. OKAFOR. She tried the Core alone, came back, and lay down.")),
        I("hand", M("There's nothing left to close her eyes over. I pull the blanket up over her shoulder instead.")),
        I("talk", M("\"He didn't get far, Jo. Day three. But I've got his ring.\" Saying it out loud helps. I don't know who.")),
        U("wedding_ring", [M("I hold Mike's ring beside her hand, gold against bone. There's a band on her finger, the same plain gold. "
                             "M and J. Always. I'll take his home. She can keep hers."), SCORE("gut_okafor_rings", 1, bonus=True)]),
    ], fallbacks={"use_item": "I'm not leaving the {item} with her. Someone should get home with something."})

gut_hide_journal = obj("gut_hide_journal", "Her Journal", "A journal, open by her hand.", 420, 572, 150, 92, interactions=[
    I("look", [JOURNAL, SF("gut_greeting_known"), SCORE("gut_greeting_read", 1)]),
    I("hand", [M("I read it through twice. Long, short, long: a knock, not a word. And she was turned away for the tag."),
               SF("gut_greeting_known"), SCORE("gut_greeting_read", 1)]),
])

gut_hide_map = obj("gut_hide_map", "A Pinned Map", "A map pinned to the rib with a bone needle.", 130, 220, 120, 210, interactions=[
    I("look", M("An older copy of her map, pinned with a bone needle: the Core marked in heavy strokes, and a heart drawn in it with a line through it.")),
])

VIEWS.append(subview(HIDE, "Her Last Hide", "backgrounds/maze/maze_last_hide.webp", "gut", {},
    ["gut_hide_jo", "gut_hide_journal", "gut_hide_map"], ladder(), back_label="The camp"))
OBJECTS += [gut_hide_jo, gut_hide_journal, gut_hide_map]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 5. The Archivist's Hollow: the colony's memory (optional: the Siphon Root)
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
gut_hollow_ears = obj("gut_hollow_ears", "Walls of Ears", "Thousands of small grown ears.", 60, 120, 280, 400,
    walk_to=(360, 560, "left"), look_range=False, interactions=[
        I("look", M("Ears. Thousands of small soft ears grown out of the walls, every one turned toward the dark at the end of the hollow.")),
        I("hand", M("I touch one. Soft as a real ear, and as warm. Still pointed at the dark, listening for something.")),
        I("talk", M("\"Hello,\" I whisper. Every ear in the hollow turns to me at once. I don't say anything else.")),
    ])
gut_hollow_to_arch = obj("gut_hollow_to_arch", "The Archivist", "The dark at the end of the hollow.", 430, 220, 120, 260,
    walk_to=(480, 540, "up"), label="↑ The Archivist", color=NAV_COLOR, interactions=[
        I("look", M("The dark at the end of the hollow, where every ear is pointing. In there, slow and huge, a breath goes in and out.")),
        I("move", VIEW(ARCH)), I("hand", VIEW(ARCH)),
    ])
gut_hollow_back = EXIT("gut_hollow_back", "Back to the bridge", 380, 692, 220, 28, BRIDGE, at(80, 424, "right"),
    look="Back out to the sinew bridge.", arrow="↓")

VIEWS.append(maze_view(HOLLOW, "The Archivist's Hollow", "backgrounds/maze/maze_archivist_1.webp", "gut", at(480, 690, "up"),
    ["gut_hollow_ears", "gut_hollow_to_arch", "gut_hollow_back"], ladder(), walk_area=walking(HOLLOW, FRAME_DEPTH)))
OBJECTS += [gut_hollow_ears, gut_hollow_to_arch, gut_hollow_back]

arch_talk = DLG("The Archivist turns its blind head toward me. Its whole body is a throat. What do I ask it to play?", [
    ASK('"Where are you from?"', [M("Rain, on a warm wet world. Then the sky tearing open, siphon beams, soil and larvae riding up into the dark. "
                                   "The Choir drank their world dry. The Vesk lived on inside the thing that drank it.")]),
    ASK('"Did a woman come here before me?"', [M("A hoarse woman's voice, out of its throat: \"She won't take me while the Choir's mark is on me. "
                                                "And I can't give it up. I can't.\" Crying, then footsteps going away down a duct.")]),
    ASK('"Play me anything."', [M("Static, then, crisp and impossible: \"Outrider, this is Relay Control, do you read?\" "
                                 "My own call sign, in a voice from home. It heard that once, through the hull. It kept it.")]),
    ASK('"Never mind."', [M("Nothing more. It has played what it wanted to.")], leave=True),
], return_=True)

gut_archivist = obj("gut_archivist", "The Archivist", "A vast, blind grub that remembers everything it hears.", 290, 110, 440, 420,
    interactions=[
        I("look", M("A vast pale grub, half sunk in a pool and ringed by ears. The colony's memory: everything the ship ever ate, it heard go down. "
                    "It eats what's left. Memories, mostly.")),
        I("talk", arch_talk),
        I("hand", M("Soft and warm, like a loaf just out of the oven. An enormous loaf that remembers everything.")),
        U("data_crystal_personal_log", [REM("data_crystal_personal_log"), SF("gut_root_known"), SCORE("gut_root_known", 2), SEQ(
            BEAT(M("I hold out the odd crystal from the archive. The Archivist's head comes down, slow, and takes it off my palm like a horse takes sugar. Crunch.")),
            BEAT(M("A cold chord of a voice comes out of it, Choir, and somehow I understand: \"Engineer's log. The Root holds. Every beam on the harvest "
                   "drinks through one nerve. If the Root sickens, the beams go dark.\""), wait=0.4),
            BEAT(M("\"The Heart guards the Root from the vermin. No vermin passes the Heart.\" The voice stops. The Archivist swallows."), wait=0.3),
            BEAT(M("One nerve. All the beams over Earth drink through one nerve. And the Vesk can't get to it. But I'm not Vesk."), wait=0.4),
        )]),
    ], fallbacks={"use_item": ["The Archivist tastes the {item} with the tip of its blind head and turns away. It eats memories, not things.",
                               "It listens to the {item} a moment. Nothing in it worth keeping, apparently."]})
gut_arch_pool = obj("gut_arch_pool", "The Pool", "A pool of warm green fluid.", 100, 540, 760, 170, interactions=[
    I("look", M("Warm green fluid, still as glass. The Archivist's tail curls away under it, further than I'd like.")),
    I("hand", M("Warm as a bath. I take my hand back before anything decides to taste it.")),
])
VIEWS.append(subview(ARCH, "The Archivist", "backgrounds/maze/maze_archivist_2.webp", "gut", {},
    ["gut_archivist", "gut_arch_pool"], ladder(), back_label="The hollow"))
OBJECTS += [gut_archivist, gut_arch_pool]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 6. The Egg Sacs and the Brood Chamber: the nursery and its guards
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
EGG_DEPTH = {"far_y": 561, "far": 0.85, "near_y": 719, "near": 1.1}

gut_eggs_sacs = obj("gut_eggs_sacs", "Egg Sacs", "Hundreds of amber egg sacs, glowing in the walls.", 20, 20, 290, 520,
    walk_to=(400, 620, "left"), look_range=False, interactions=[
        I("look", M("Hundreds of egg sacs glowing amber in the walls, each with something curled inside. A whole generation, waiting.")),
        I("hand", M("Warm. Something inside turns toward my hand, the way a plant turns to a window.")),
        I("talk", M("\"Hi,\" I tell a sac. The thing inside uncurls one limb at me. I'll take that.")),
    ])
gut_eggs_clutch = obj("gut_eggs_clutch", "A Bright Clutch", "A clutch of eggs glowing brighter than the rest.", 660, 430, 140, 150,
    walk_to=(610, 660, "right"), interactions=[
        I("look", M("One clutch glows brighter than the rest, almost hot. About to hatch. These are the ones the Choir's purges kill first.")),
        I("hand", M("Hot to the touch. They're nearly ready.")),
    ])
gut_eggs_to_brood = EXIT("gut_eggs_to_brood", "The Brood Chamber", 380, 190, 200, 280, BROOD, at(300, 690, "up"),
    look="North, deeper: the brood chamber, and the Queen beyond it.", arrow="↑")
gut_eggs_back = EXIT("gut_eggs_back", "Back to the bridge", 380, 692, 220, 28, BRIDGE, at(540, 462, "down"),
    look="Back out to the sinew bridge.", arrow="↓")

VIEWS.append(maze_view(EGGS, "The Egg Sacs", "backgrounds/maze/maze_nursery.webp", "gut", at(480, 690, "up"),
    ["gut_eggs_sacs", "gut_eggs_clutch", "gut_eggs_to_brood", "gut_eggs_back"], ladder(), walk_area=walking(EGGS, EGG_DEPTH),
        ambient_lighting={"lights": [light(0.76, 0.68, 0.18, [255, 180, 70], 0.5, 0.3, 0.2)]}))
OBJECTS += [gut_eggs_sacs, gut_eggs_clutch, gut_eggs_to_brood, gut_eggs_back]

BROOD_DEPTH = {"far_y": 486, "far": 0.85, "near_y": 719, "near": 1.15}
GUARD_SPRITE = sprite_file("sprites/vesk_worker.png", columns=6, frame_rate=0, scale=0.24, filter="brightness(0.62) sepia(0.2)")


def guard_lines():
    return [
        I("look", M("Two Vesk workers, bigger than the rest, standing across the way north with their slits wide. Guards. Nobody passes without the colony's greeting."),
          when=[NF("gut_guards_passed")]),
        I("look", M("The guards, stood aside. They watch me go by, slits half shut. Polite, now.")),
        I("hand", [M("I knock on the floor in front of them, the way Jo wrote it. LONG. Short. LONG."), SOUND("breath_long"),
                   SF("gut_guards_passed"), SCORE("gut_guards_passed", 2),
                   SEQ(BEAT(SOUND("vesk_chitter_2"),
                            MOVE_OBJ("gut_brood_guard_w", [(240, 530), (130, 540)], 1.2, facing="left"),
                            MOVE_OBJ("gut_brood_guard_e", [(560, 610), (720, 690)], 1.4, facing="right")),
                       BEAT(M("They lower their heads to the floor, and step aside. I come to listen. It worked."), wait=0.3))],
          when=[GREETING_KNOWN, NF("gut_guards_passed")]),
        I("hand", [SOUND("vesk_chitter_3"), M("I reach toward the nearer one. It rises, hissing, and keeps rising. I put my hand down. "
                    "They want something from me first, some way of speaking. Someone in the Gut must know it.")],
          when=[NF("gut_guards_passed")]),
        I("hand", [SOUND("vesk_chitter_1"), M("It lets me touch its head, once, and chitters. Dry and warm.")]),
        I("talk", [SOUND("vesk_chitter_3"), M("\"Please?\" My voice means nothing to them. They hiss. It isn't words they want.")], when=[NF("gut_guards_passed")]),
        I("talk", M("They tilt their heads at my voice, and go back to watching the brood.")),
    ]


gut_brood_guard_w = obj("gut_brood_guard_w", "A Guard", "A big Vesk worker on guard.", 330, 508, 100, 70,
    sprite=GUARD_SPRITE, walk_to=(300, 600, "up"), interactions=guard_lines(),
    fallbacks={"use_item": "The guard sniffs the {item}, and hisses. Not what it's waiting for."})
gut_brood_guard_e = obj("gut_brood_guard_e", "A Guard", "A big Vesk worker on guard.", 520, 500, 100, 70,
    sprite=dict(GUARD_SPRITE, flip=True), walk_to=(460, 600, "up"), interactions=guard_lines(),
    fallbacks={"use_item": "The guard sniffs the {item}, and hisses. Not what it's waiting for."})

gut_brood_young = obj("gut_brood_young", "The Young", "A woven basket full of Vesk young.", 280, 330, 400, 130,
    walk_to=(480, 560, "up"), interactions=[
        I("look", M("A basket woven of sinew, full of pale young with their eyes still sealed, all pressed together for warmth. They hiss at me, tiny and furious.")),
        I("hand", [SOUND("vesk_chitter_3"), M("The whole basket of small heads turns and hisses. I keep my hands to myself.")]),
        I("talk", [SOUND("vesk_chitter_2"), M("\"Shh,\" I tell them. The basket hisses back in chorus.")]),
    ])
gut_brood_to_queen = EXIT("gut_brood_to_queen", "The Queen", 410, 100, 150, 220, QUEEN, at(220, 630, "right"),   # through the arch at the left, the way back
    look="North, through the arch: the Queen's chamber. The air from it is warm and smells of milk.", arrow="↑",
    when=[GUARDS], blocked="The guards close ranks across the way, slits wide. Not without the colony's greeting.")
gut_brood_drop = EXIT("gut_brood_drop", "The Drop-hole", 590, 500, 300, 140, VALVE, at(480, 640, "up"),
    look="A hole in the floor rimmed with woven sinew, going straight down. Down to the Heart Valve, by the smell of it.", arrow="↓",
    when=[KIN], blocked="The young in the basket hiss at me. The drop-hole goes straight down to the valve, and it isn't for strangers.",
    move_then=[M("I let myself down the drop-hole. Warm hands pass me down in the dark, quick and careful, and set me on my feet by the valve.")])
gut_brood_back = EXIT("gut_brood_back", "Back to the egg sacs", 140, 692, 280, 28, EGGS, at(480, 600, "down"),
    look="Back to the egg sacs.", arrow="↓")

VIEWS.append(maze_view(BROOD, "The Brood Chamber", "backgrounds/maze/maze_court_2.webp", "gut", at(300, 690, "up"),
    ["gut_brood_young", "gut_brood_guard_w", "gut_brood_guard_e", "gut_brood_to_queen", "gut_brood_drop", "gut_brood_back"],
    ladder(), walk_area=walking(BROOD, BROOD_DEPTH)))
OBJECTS += [gut_brood_young, gut_brood_guard_w, gut_brood_guard_e, gut_brood_to_queen, gut_brood_drop, gut_brood_back]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 7. The Queen: three asks, then the gifts
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
PUZZLE_WIDGETS.append({
    "id": "gut_greeting", "widget_type": "rhythm", "presentation": "overlay",
    "config": {"title": "She Who Breathes For Us",
               "prompt": "She knocks a phrase back through her shell. Answer it: hold for a long knock, tap for a short one (mouse or Space), in time.",
               "phrases": ["LSL", "LSLL", "LSSLS"], "beat_ms": 650, "long_ms": 300, "max_errors": 3, "slow_after": 2, "slow_factor": 1.5,
               "hint_when": [], "long_sound": "breath_long", "short_sound": "breath_short",
               "lines": {"start": "Knock", "call": "She breathes: long, short, long.", "your_turn": "Your turn. Knock it back.",
                         "good": "The brood go still. She breathes again.", "wanted_long": "That wanted a long knock.",
                         "wanted_short": "That wanted a short knock.", "off_beat": "Off the beat. The brood hiss.",
                         "solved": "She goes still. She heard me.", "failed": "The brood hiss and turn their backs. Try again."}},
    "on_solve": [SF("gut_queen_greeted"), SCORE("gut_queen_greeted", 5), SOUND("queen"),
                 M("She's quiet. Then the whole chamber breathes out, warm, and something speaks without a mouth: "
                   "\"You come to listen. Then listen.\"")],
    "on_fail": [M("The brood hiss, and the Queen goes still. Nothing's lost. Long, short, long, and I try again when I'm ready.")],
})

PROMISE = DLG("\"They burn my young with the Heart, and through the Root they drink your world,\" breathes through the chamber. "
              "\"Carry my egg past the Heart, to the Root. Promise it.\"", [
    ASK('"I promise."', [SF("gut_promised"), SCORE("gut_promised", 3),
                         M("I mean it. She can tell. The brood climb down her sides and touch my boots, one after another, like a receipt.")],
        ends=True),
    ASK('"What is the Root?"', [M("\"A nerve as thick as a hill, in the Core. Every beam the Choir drop on a world drinks through it. "
                                 "My young could sicken it, if they could reach it. They cannot pass the Heart.\" Then, again: \"Promise it.\"")]),
    ASK('"Not yet."', [M("\"Then not yet,\" she breathes. \"I have waited three hundred cycles. I can wait for you.\"")], leave=True),
], return_=True)

gut_queen = obj("gut_queen", "She Who Breathes For Us", "The Queen: vast and pale, fed by her brood.", 290, 240, 470, 320,
    walk_to=(480, 628, "up"), interactions=[
        I("look", M("The Queen fills the chamber, vast and pale, amber slits glowing down her side, brood crawling over her. "
                    "For three hundred cycles she has watched the Choir burn her children."), when=[NF("gut_kin")]),
        I("look", M("The Queen, breathing slow. When she breathes out, the whole Gut breathes out with her. I'm kin, apparently.")),
        I("hand", [M("I knock on her shell, the way Jo wrote it, and wait for an answer."), WIDGET("gut_greeting")],
          when=[GREETING_KNOWN, NF("gut_queen_greeted")]),
        I("hand", M("I lay my palm on her shell. She holds still, waiting for something I don't know how to say. "
                    "Not words. Someone down here must know how they speak."), when=[NF("gut_queen_greeted")]),
        I("hand", M("Her side is warm and vast. She breathes in, and lifts me off my feet, and sets me down.")),
        I("talk", M("I speak to her. My words mean nothing; she only waits, slits half shut. Whatever she wants to hear, it isn't words."),
          when=[NF("gut_queen_greeted")]),
        I("talk", PROMISE, when=[NF("gut_promised")]),
        I("talk", M("She breathes over my wrist, at the tag. The Choir's mark, still on me. She won't have it near her brood."),
          when=[NF("gut_tag_hollowed"), HAS("specimen_tag")]),
        I("talk", [SF("gut_tag_hollowed"), SCORE("gut_tag_hollowed", 3),
                   M("She breathes over my wrist where the tag used to be. The brood swarm up my arm and lick away the last of the Choir's smell.")],
          when=[NF("gut_tag_hollowed")]),
        I("talk", M("\"Go, kin. Down by the drop-hole. The valve will open for you.\""), when=[KIN]),
        I("talk", M("She waits for the rest of what she asked.")),
        U("specimen_tag", [REM("specimen_tag"), ADD("hollowed_tag"), SF("gut_tag_hollowed"), SCORE("gut_tag_hollowed", 3),
            SEQ(BEAT(M("I hold out my wrist with the tag on it. The Choir's mark. Proof of what I am to them."), SOUND("vesk_chitter_3"), CUE("shake", seconds=0.6)),
                BEAT(M("The brood swarm up my arm, tiny and hot, and eat. When they climb down, the tag's a shell: bored full of holes, "
                       "its seven marks dark. The Choir have lost my smell."), wait=0.3),
                BEAT(M("Jo couldn't do this. It was all she had left of the day they took her. I've got Mike's ring, and my own way home to find."),
                     wait=0.4))],
          when=[NF("gut_tag_hollowed")]),
        U("wedding_ring", M("I show her the ring. She smells it, and the brood go quiet. \"The one who would not give up the mark,\" she breathes. \"We kept her lamp lit.\"")),
        U("data_crystal_personal_log", M("She smells the crystal and wants none of it. Choir. \"Give that to the one who eats memories.\"")),
    ], fallbacks={"use_item": ["She smells the {item} and lets it go. She wants me, not my things.",
                               "The brood carry the {item} up to her, and carry it back down. Not this."]})

gut_queen_brood = obj("gut_queen_brood", "Her Brood", "Small pale Vesk, crawling over the Queen and at her feet.", 380, 480, 360, 110,
    walk_to=(560, 628, "up"), interactions=[
        I("look", M("Small pale Vesk, dozens of them, feeding her, cleaning her, carrying eggs away down the chamber. "
                    "One stops to look at me with no eyes at all.")),
        I("hand", M("One climbs onto my glove, tastes it, and climbs off, unimpressed.")),
    ])
gut_queen_back = EXIT("gut_queen_back", "Back to the brood chamber", 0, 540, 110, 180, BROOD, at(470, 530, "down"),
    look="Back to the brood chamber.", arrow="←")

VIEWS.append(maze_view(QUEEN, "The Queen", "backgrounds/maze/maze_court_3.webp", "gut", at(480, 630, "up"),
    ["gut_queen", "gut_queen_brood", "gut_queen_back"], ladder(), walk_area=walking(QUEEN, {"far_y": 606, "far": 0.95, "near_y": 646, "near": 1.0}),
        ambient_lighting={"lights": [light(0.25, 0.42, 0.18, [255, 140, 50], 0.4, 0.3, 0.15), light(0.78, 0.42, 0.18, [255, 140, 50], 0.4, 0.3, 0.15)]}))
OBJECTS += [gut_queen, gut_queen_brood, gut_queen_back]

# the gifts: as soon as the third ask is met, wherever it was met (an event, so any order works)
EVENTS.append({"id": "gut_queen_gifts", "one_shot": True, "trigger": ALL(GREETED, HOLLOWED, PROMISED), "effects": [
    SF("gut_kin"), ADD("lung_sac"), ADD("call_stone"), ADD("queen_egg"), SCORE("gut_kin", 5), SOUND("queen"),
    SEQ(BEAT(M("The chamber breathes out all at once. The brood climb down her side carrying three things to me, one by one.")),
        BEAT(M("A lung-sac, tied off with sinew, \"to carry air where there is none.\" A call-stone, a hollow shell full of holes, "
               "\"to make my people knock where you need them.\" And an egg, warm in a cradle of sinew: \"for the Root.\""), wait=0.3),
        BEAT(M("\"Go, kin,\" she breathes. \"Down by the drop-hole. The valve will open for you.\""), wait=0.3)),
]})


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 8. The Heart Valve: into the Core, once kin
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
_V = gut_cutouts.valve()
gut_valve_open_art = prop("gut_valve_open_art", "The Valve, Open", _V["x"], _V["y"],
    sprite_file("sprites/maze_gut_valve_open.png", scale=_V["scale"], filter=LIT_BY_ITSELF, pass_through=True, fade_in=1.6),
    desc="The Heart Valve, its leaflets folded back.", visible_when=[OPEN], layer="floor")
gut_valve_worker = prop("gut_valve_worker", "A Vesk Worker", 200, 640,
    sprite_file("sprites/vesk_worker.png", columns=6, frame_rate=8, scale=0.22, pass_through=True, filter="brightness(0.62) sepia(0.2)"), visible=False,
    desc="A worker, running to the valve.")

VALVE_SHUT = "The leaflets are clenched tight. Pushing does nothing. The colony opens this for its own."
gut_valve = EXIT("gut_valve", "The Heart Valve", 330, 150, 300, 420, "act1_core_duct", CORE_ENTRY,
    move_then=[ZONE_CHECKPOINT("core")], when=[OPEN], blocked=VALVE_SHUT, arrow="↑",
    look="The valve hangs open, the leaflets folded back like petals. Beyond it, heat, and an orange light. The Core.")
gut_valve["description"] = "Three leaflets of muscle in a ring of cartilage."
gut_valve["interactions"] = [
    I("look", M("The Heart Valve: three pink leaflets of muscle clenched in a ring of cartilage, big enough to crawl through if it ever opened. "
                "Jo's map said KIN ONLY."), when=[NF("gut_valve_open")]),
    *[x for x in gut_valve["interactions"] if x["verb"] != "talk"],
    I("talk", M("I knock long, short, long on the cartilage. Nothing. It's not the valve I have to convince."), when=[GREETING_KNOWN, NF("gut_kin")]),
    I("talk", M("I hum at it. It doesn't care for my singing.")),
]
gut_valve_back = EXIT("gut_valve_back", "Back up to the Warren", 380, 692, 220, 28, LEDGE, at(480, 680, "up"),
    look="Back up the rib ramp to the ledge.", arrow="↓")

VIEWS.append(maze_view(VALVE, "The Heart Valve", "backgrounds/maze/maze_valve_closed.webp", "gut", at(480, 690, "up"),
    ["gut_valve_open_art", "gut_valve", "gut_valve_worker", "gut_valve_back"], ladder(), walk_area=walking(VALVE, FRAME_DEPTH)))
OBJECTS += [gut_valve_open_art, gut_valve, gut_valve_worker, gut_valve_back]

# the colony pries the valve open the first time he comes to it as kin
EVENTS.append({"id": "gut_valve_opens", "one_shot": True, "trigger": ALL(INV(VALVE), KIN), "effects": [
    SF("gut_valve_open"), SCORE("gut_valve_open", 2), SHOW("gut_valve_worker"), SOUND("vesk_chitter_2"), SOUND("valve_squelch"),
    MOVE_OBJ("gut_valve_worker", [(330, 600), (470, 560)], 1.0, facing="right", hide_at_end=True, fade_out=0.3),
    CUE("shake", seconds=0.8),
    M("Workers come pouring out of the walls and pile onto the leaflets, and pull. The valve gives with a long wet sigh and folds open. "
      "Heat breathes through it, and an orange light. The Core."),
]})


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# Life: lights that breathe, and the colony's young stirring in their nests (Ground Rule 13)
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
GLOW = {
    LEDGE: [light(0.52, 0.8, 0.25, [120, 255, 150], 0.35, 0.3, 0.16)],                   # the pool's green light below the lip
    BRIDGE: [light(0.5, 0.88, 0.3, [110, 230, 190], 0.3, 0.3, 0.14)],                     # the mist under the bridge
    HOLLOW: [light(0.5, 0.45, 0.12, [90, 200, 170], 0.25, 0.35, 0.12)],                   # the dark at the hollow's end
    BROOD: [light(0.08, 0.25, 0.16, [255, 170, 70], 0.45, 0.3, 0.16), light(0.9, 0.25, 0.16, [255, 170, 70], 0.5, 0.3, 0.16)],
    VALVE: [light(0.5, 0.45, 0.2, [255, 170, 170], 0.5, 0.3, 0.12)],                      # the valve's leaflets, pulsing
}
NEST = sprite_file("sprites/vesk_larvae.png", columns=4, frame_rate=3, scale=0.16, pass_through=True, filter="brightness(0.62) sepia(0.2)")
NESTS = {EGGS: [("gut_eggs_nest", 330, 712), ("gut_eggs_nest_2", 620, 712)],
         BROOD: [("gut_brood_nest", 160, 712), ("gut_brood_nest_2", 880, 712)],
         QUEEN: [("gut_queen_nest", 760, 702), ("gut_queen_nest_2", 200, 702)],
         CAMP: [("gut_camp_nest", 300, 712), ("gut_camp_nest_2", 860, 712)],
         LEDGE: [("gut_ledge_nest", 820, 712), ("gut_ledge_nest_2", 640, 712)],
         VERA: [("gut_vera_nest", 150, 712), ("gut_vera_nest_2", 800, 712)],
         HOLLOW: [("gut_hollow_nest", 150, 712), ("gut_hollow_nest_2", 810, 712)],
         VALVE: [("gut_valve_nest", 140, 712), ("gut_valve_nest_2", 820, 712)],
         BRIDGE: [("gut_bridge_nest", 80, 712), ("gut_bridge_nest_2", 880, 712)]}
for v in VIEWS:
    if v["id"] in GLOW:
        v.setdefault("ambient_lighting", {"lights": []})["lights"] += GLOW[v["id"]]
    for nid, x, y in NESTS.get(v["id"], []):
        dark = v["id"] == QUEEN or (nid.endswith("_2") and v["id"] in (VERA, VALVE))    # the court and the far corners are darker
        nest = dict(NEST, filter="brightness(0.4) sepia(0.3)") if dark else NEST
        if nid.endswith("_2") and v["id"] in (CAMP, EGGS):
            nest = dict(NEST, filter="brightness(0.32) sepia(0.3)")                         # the dim corners away from the lamp
        OBJECTS.append(prop(nid, "A Nest of Young", x, y, nest, desc="Pale grubs in a nest of shed skins, squirming.", layer="front"))
        v["objects"].append(nid)


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# Items
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
ITEMS += [
    item("lung_sac", "Lung-sac", "A living air bladder from the Queen. It holds four breaths for the Core's thin air.",
         "A plump amber-veined sac tied off with sinew, warm and faintly breathing. Four breaths in it, for the Core, where the air is thin and hot.",
         icon_file="items/lung_sac.png", fallback=["The lung-sac is for breathing, not for the {object}.", "I keep the lung-sac tied off. The Core will need every breath in it."]),
    item("call_stone", "Call-stone", "A hollow shell with breathing holes. Knocked on a grate, it sets the colony knocking far away.",
         "A hollow shell full of holes. Knock it on a grate and the colony knocks back, somewhere far off. Anything listening goes to look.",
         icon_file="items/call_stone.png", fallback=["The call-stone is for a grate in the Core. Not the {object}.", "I could knock the call-stone on the {object}, but nothing here would come."]),
    item("queen_egg", "The Queen's Egg", "One of the colony's eggs, in a cradle of sinew. For the Siphon Root.",
         "A hen's-egg-sized sac of glowing amber with a curled larva inside. It's warm, and now and then it breathes. I promised to carry it to the Root.",
         icon_file="items/queen_egg.png", fallback=["The egg is for the Root. I promised.", "I keep the egg warm against me and away from the {object}."]),
    item("hollowed_tag", "Hollowed Tag", "My specimen tag, eaten hollow by the brood. The Choir have lost my smell.",
         "Riddled with bore holes, its seven marks dark. The brood ate the signal and the countdown with it. It still says what I am, just not where.",
         icon_file="items/hollowed_tag.png", fallback=["The hollowed tag does nothing now. That's the point of it.", "Dead as the tag is, it has nothing to say to the {object}."]),
    item("mission_patch", "Vera's Patch", "Vera Halloran's mission patch, torn from her flight suit. Her name, to take home.",
         "Faded orange, a rocket in a ring of stars. On the back in marker: V. HALLORAN, LIFE SUPPORT. I'll take her name home.",
         icon_file="items/mission_patch.png", fallback=["Vera's patch goes home with me, not on the {object}.", "I keep Vera's name in my pocket."]),
]
