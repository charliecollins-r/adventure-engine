"""Art wiring: Gus's pose sprites, the guards' faces at the door window, ambient props, people who answer like what they
stand at, the rooms' light (L(), LIGHT) and the per-room item answers (ROOM_USE).

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .items import *  # noqa: F401,F403  (everything the parts before this one define)

# ═════════════════════════════════════════════════════════════════════════
# 4. ART WIRING (sprite-only objects; frame sizes are what the build_*.py scripts print)
# ═════════════════════════════════════════════════════════════════════════
# ── Gus's poses: shown in his place while they play (see one_hero_pose()); hotspot = the sprite's screen size ──
# Gus's second drawing at his size (Dec 23 2026: 126 game px standing, gus_v2.HEIGHT): the sizes build_gus.py,
# build_deeds.py and build_bed_poses.py print. A pose whose hand must land on something (the bowl, the slot) is
# placed from that hand: at his size it reaches less far, so the spot moves to keep the hand where it was.
SAW_AT = (485.0, 653.3)   # the saw's feet, from its edit of the cell (build_deeds.py prints it)
for oid, x, y, w, h, cols, fps, scale, extra in [
        ("gus_kneel_bail", 602, 612, 98, 123, 2, 2, 2.0, {}),
        ("gus_kneel_talk", 602, 612, 98, 123, 1, 0, 2.0, {}),
        ("gus_saw", *SAW_AT, 93, 100, 4, 4, 2.0, {}),   # cut from its own edit of the cell (build_deeds.py)
        ("gus_lift", *SAW_AT, 93, 100, 2, 2, 2.0, {"loop": False}),          # the grille out of its hole (build_deeds.py)
        ("gus_kneel_reach", 602, 612, 98, 123, 3, 2, 2.0, {"loop": False}),   # the mirror behind the bowl (build_deeds.py)
        ("gus_lie_back", *BED_LIE["anchor"], BED_LIE["frame_width"], BED_LIE["frame_height"], 2, 0, 2.0, {"frame_when": [{"when": [F("eyes_shut")], "frame": 1}]}),   # along the bunk; frame 1 eyes shut (build_bed_poses.py)
        ("gus_sit_edge", *BED_SIT["anchor"], BED_SIT["frame_width"], BED_SIT["frame_height"], 1, 0, 2.0, {}),   # sitting on the bunk's edge, between lying and standing (build_bed_poses.py)
        ("gus_slot", 765, 622, 91, 128, 1, 0, 2.0, {}),   # his hand on the slot: a step nearer the door than AT_DOOR
        ("gus_crouch", 765, 640, 91, 128, 1, 0, 2.0, {}),
        ("gus_crawl", 482.5, 663.3, 99, 130, 4, 2, 2.0, {"loop": False}),   # the hole's black on the painted hole (build_gus.py)
        ("gus_mirror", AT_PINES[0], AT_PINES[1], 75, 156, 2, 2, 2.0, {}),
        ("gus_hook", 465, 600, 73, 181, 2, 2, 2.0, {"sequence": [0]}),   # held reaching up, his back to us (polish round 4)
        # the sock caught in his raised fist, then his arm brought down with it (build_deeds.py hook_sock: polish round 5)
        ("gus_hook_sock", 465, 600, 140, 181, 2, 1, 2.0, {"loop": False}),
        # the bunk's in-between poses that exist (build_bed_poses.py → sprites/bed_poses.json; BED_UP, BED_DOWN)
        *[(oid, *b["anchor"], b["frame_width"], b["frame_height"], 1, 0, 2.0, {}) for oid, b in BED_POSES.items()]]:
    o = add(obj(oid, "Gus", "Me.", x, y, int(w * scale), int(h * scale / 0.75), [], visible=False, color=PERSON,
                sprite=sp(oid, w, h, cols, fps, scale, pass_through=True, **extra, **gus_talk(oid))))   # his mouth where he speaks (build_gus_talk.py)
    if oid == "gus_crawl":
        o["layer"] = "front"     # in front of the open grille's sprite, which anchors lower
    if oid in BED_EXIT:
        o["exit_steps"] = BED_EXIT[oid]   # how he gets up from this bunk pose when a click walks him off

# Kneeling at the grille's left end, his fingers on its crumbling mortar (polish round 3: "the old mortar crumbles under
# my nail" was said standing 70 px off): the bowl's kneeling reach (build_deeds.py gus_kneel_reach, drawn facing right)
# at GRILLE_FEEL, its middle frame leaning in. The sheet's own mouth (build_gus_talk.py POSES).
add(obj("gus_kneel_grille", "Gus", "Me.", *GRILLE_FEEL[:2], 196, int(123 * 2.0 / 0.75), [], visible=False, color=PERSON,
        sprite=sp("gus_kneel_reach", 98, 123, 3, 2, 2.0, pass_through=True, loop=False, **gus_talk("gus_kneel_reach"))))

# Pressed into the dark beside the bowl while Kroll's torch goes by (the independent panel's round 28: "I flatten myself
# into the dark" was said over him kneeling upright, plainly lit): his low crouch (gus_crouch, side-on toward the bowl)
# drawn darker than the night room's own filter, in the bowl's shadow. Shown only for that beat (shared.py near miss).
# Round 30 (the independent panel's round 29: at half the night grade his grey hair and beard read black and his skin
# brown, a different man, crouched on the lit floor): the night grade with only its value dropped, by as much as the
# painting's own floor drops from the light's pool to the shadow right of the bowl (about 86 to 70: 0.62 x 0.81 = 0.5),
# hue and saturation as the room's; and he crouches in that shadow, between the bowl and the door's wall, turned to the
# bowl (flip: the sheet faces right).
# Round 31 (the independent panel's round 30: right of the bowl his boots sat in the door's yellow strip, and his hair
# still read near black): he crouches on the bowl's far side from the door, in the shadow under the sink, turned to the
# bowl and the door as if peeking round it (the sheet as drawn, facing right), and the sheet is gus_crouch_dark
# (build_reactions.py: his grey hair lifted so the grade leaves it grey).
NEAR_MISS_DARK = "brightness(0.5) saturate(0.7) sepia(0.2) hue-rotate(185deg)"   # cell_night's grade at the shadow's value
add(obj("gus_crouch_dark", "Gus", "Me.", *NEAR_MISS_AT, 182, int(128 * 2.0 / 0.75), [], visible=False, color=PERSON,
        sprite=sp("gus_crouch_dark", 91, 128, 1, 0, 2.0, pass_through=True, filter=NEAR_MISS_DARK, **gus_talk("gus_crouch"))))

# ── the guards' faces at the door window ──
# Sierra style: only the painted slit shows them (5 x 47 game px, build_people.py); in conversation their talking head
# sits beside the line (PORTRAITS below). Bottom-centre anchors on the slit: by day game x 415-419, at night x 417-421, bottom y 108.
SLIT_DAY, SLIT_NIGHT = (835, 288), (839, 288)
for who, name, face, (x, y) in (("dunleavy", "Dunleavy", "face_dunleavy", SLIT_DAY), ("kroll", "Kroll", "face_kroll_night", SLIT_NIGHT), ("kroll_day", "Kroll", "face_kroll", SLIT_DAY)):
    add(obj(f"{who}_face", name, f"{name}, at the door window.", x, y, 10, 123, [], visible=False, color=PERSON,
            sprite=face_sp(face, 8, pass_through=True, **mouth(face, name))))

# Kroll bent to the night door's food slot (the independent panel's round 26: the window's 5-pixel sliver read as a
# slit even with the camera pushed in): his cap brim and mirrored lenses fill the slot's opening, lit by the night and
# his torch (build_reactions.py kroll_slot, drawn by hand on the game's grid since round 30). Shown only in Ring of Steel and Count Off.
add(obj("kroll_slot", "Kroll", "Kroll, at the food slot.", 830, 405.3, 36, 51, [], visible=False, color=PERSON,
        sprite=sp("kroll_slot_night", 18, 19, pass_through=True, filter="none")))   # graded in its pixels (the night's colours, his torch below), drawn on the game's grid so the 3x push shows the door's pixels (build_reactions.py kroll_slot, round 30)

# Dunleavy waiting to be paid (owner, Dec 5 2026: the stamps were "a pixel thing", and the window looked like Shoes):
# his own face at the window instead of Shoes's, exactly while he's due (PAY_DUE), his uniform through the open slot,
# a hotspot as big as the glass, and every part of the door takes the payment. Shoes is back once Dunleavy's paid.
_door = the("cell_door")["interactions"]
PAYS = [copy.deepcopy(i) for i in _door if i["verb"] == "use_item" and YARD_DAY in (i.get("when") or [])
        and i["item"] in ("stamp_book", "ruiz_marker")]
assert len(PAYS) == 2, len(PAYS)
for _i in PAYS:
    _i["when"] = [c for c in _i["when"] if c != MORNING and c != YARD_DAY] + PAY_DUE
YARD_KNOCK = next(copy.deepcopy(i) for i in _door if i["verb"] == "hand" and i.get("when") == [MORNING, YARD_DAY, NOT_OUT])
_pay_with = {i["item"]: i["then"] for i in PAYS}
add(obj("dunleavy_waiting", "Dunleavy", "Dunleavy, at the door window, waiting to be paid.", *SLIT_DAY, 10, 123, [
    I("look", M("Not Shoes: Dunleavy, at the glass. He keeps glancing down the tier, then back at me. A man waiting to be paid.")),
    *PAYS,
    I("talk", [DLG(DUNLEAVY_ASKS, speaker="Dunleavy", choices=[
        CH("Twenty stamps. A down payment.", copy.deepcopy(_pay_with["stamp_book"]), [HAS("stamp_book"), F("knows_debt")]),
        CH("Ruiz says your debt's clear.", copy.deepcopy(_pay_with["ruiz_marker"]), [HAS("ruiz_marker")]),
        CH("Just the yard.", copy.deepcopy(YARD_KNOCK["then"][-1]["choices"][0]["then"])),
        CH("Not yet.", [M("\"Clock's ticking, Mulvaney.\"", speaker="Dunleavy")]),
    ])]),
    *same_as(I("hand", copy.deepcopy(YARD_KNOCK["then"])), "move"),
    *[I("use_item", M("Shoes's radio goes back to Shoes, and it's Dunleavy at the glass this morning. Shoes comes by tomorrow."), item=x)
      for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
], color=PERSON, sprite=face_sp("face_dunleavy", 8, hit_min=90, **mouth("face_dunleavy", "Dunleavy")), walk_to=AT_DOOR, walk_to_variants=PAY_STAND, visible_when=PAY_DUE))
add(obj("dunleavy_waiting_body", "Dunleavy", "Dunleavy, through the food slot.", 832, 466.7, 36, 70, [
    I("look", M("Dunleavy's shirt buttons, through the food slot. He's in no hurry to move along.")),
    *copy.deepcopy(PAYS),
], color=PERSON, sprite=sp("dunleavy_in_slot", 18, 53, pass_through=True), visible_with="dunleavy_waiting",
    visible_when=[ST("tray", "full")], walk_to=PAY_SPOT))   # shown only while he can be paid: at the slot in one walk
# the rest of the door takes the payment too, first; while only Shoes is there it says so (not "nobody's there")
def _shoes_not_dunleavy(item):
    return [I("use_item", M("That's Shoes at the slot, not Dunleavy. Dunleavy's business waits for a yard-day morning, when he works the door."),
              [MORNING, NOT_OUT, SHOWN("shoes_face"), F("knows_debt")], item=item),
            I("use_item", M("That's Shoes at the slot. He's the one paying me in stamps, not the other way round."), [MORNING, NOT_OUT, SHOWN("shoes_face")], item=item)]
NOT_SHOES = [I("use_item", M("Shoes's radio goes back to Shoes, and it's Dunleavy at the glass this morning. Shoes comes by tomorrow."), PAY_DUE, item=x)
             for x in ("fixed_radio",)]
for _oid in ("door_window", "food_slot", "tray", "shoes_face"):
    _o = the(_oid)
    _o["interactions"][:0] = ([copy.deepcopy(i) for i in PAYS] + copy.deepcopy(NOT_SHOES)
                              + _shoes_not_dunleavy("stamp_book") + _shoes_not_dunleavy("ruiz_marker"))
the("door_window")["interactions"].insert(0, I("look", [M("Through the wired glass: Dunleavy, not Shoes. He's waiting on me."), M(DUNLEAVY_ASKS, speaker="Dunleavy")],
                                                PAY_DUE))
# Talk on the window is talk to whoever is at the glass (round 20 Casual: talking to Shoes through the window got the
# fog joke, his clickable face being a thin strip): each face's own talk answers, copied ahead of the fog line, only
# while that face shows. The faces' hit boxes are widened to the glass too (hit_min).
_win = the("door_window")["interactions"]
_fog = next(i for i, x in enumerate(_win) if x["verb"] == "talk")
for _face in ("dunleavy_waiting", "shoes_face"):
    _win[_fog:_fog] = [{**copy.deepcopy(x), "when": [SHOWN(_face), *copy.deepcopy(x["when"])]}
                       for x in the(_face)["interactions"] if x["verb"] == "talk"]
    _fog = next(i for i, x in enumerate(_win) if x["verb"] == "talk" and not x["when"])
the("shoes_face")["sprite"]["hit_min"] = 90

# ── what's out there (the owner's pictures; each goes in once its file exists, nothing shows before) ──
# Look shows a close-up of what's out there, then he says what he sees: the slit window (the marsh; backgrounds/raw/
# window_<light>_raw.webp) and the door's wired glass (the tier; door_window_<light>_raw.webp), each read by
# build_backgrounds.py like a room. Day pictures for the cell by day, night ones at night (none until it exists).
# The door's morning Look is Shoes at the glass, not the empty tier: no close-up there. The slit window zooms on
# every Look, mornings too (the two windows are the only things that zoom: glass you look through).
def closeup_on_look(oid, pic_name, skip_when=None):
    pics = {light: f"backgrounds/{pic_name}_{light}.webp" for light in ("day", "night") if have(f"backgrounds/{pic_name}_{light}.webp")}
    for inter in next(o for o in objects if o["id"] == oid)["interactions"]:
        if inter["verb"] != "look" or (skip_when and skip_when in inter.get("when", [])):
            continue
        if any(c.get("type") == "object_visible" for c in inter.get("when", [])):
            continue   # a face in the glass: the words are about the face, not the empty tier behind it
        light = "day" if any(c.get("view") == "cell" for c in inter.get("when", [])) else "night"
        pic = pics.get(light)   # never the day picture at night: the words would contradict it
        if pic:
            then = inter["then"] if isinstance(inter["then"], list) else [inter["then"]]
            inter["then"] = [{"type": "show_closeup", "image": pic}] + then
closeup_on_look("slit_window", "window")
closeup_on_look("door_window", "door_window", skip_when=MORNING)
# the ending's picture, the marsh at first light (backgrounds/raw/ending_marsh_raw.webp): win_card() puts it on the win

# ── props and people (build_props.py, build_people.py) ──
byid = {o["id"]: o for o in objects}
def answers_as(at, own=()):
    """A person standing at something answers clicks the way that thing does, after his own answers (advkit's
    answers_like: no copy that one of his own, or an earlier copy, always wins over)."""
    return kit.answers_like(list(own), byid[at]["interactions"])

add(obj("spoon_on_table", "Spoon", "A steel spoon left on the table.", SPOON_AT[0], SPOON_AT[1] + 13.7,   # moved along the table to where his hand reaches (the spoon alone: build_state_sprites.py)
        65, 43, [], color=ITEMC,
        sprite=sp("spoon_on_table", 128, 68, scale=0.5, pass_through=True)))
add(obj("dunleavy_smoke", "Dunleavy", "Dunleavy, outside the gate.", 108, 701.3, 125, 533, answers_as("yard_gate"), color=PERSON,
        # unpaid he's on duty, watch in hand, no cigarette (the last column); paid, he smokes slow (the loop: the cigarette
        # in his fingers at his lips or in his lips on every frame, build_props.py dunleavy)
        sprite=sp("dunleavy_smoke", 64, 201, 21, 2, sequence=list(range(20)), frame_when=[{"when": [NF("bribed")], "frame": 20}],
                  **mouth("dunleavy_smoke", "Dunleavy"))))
add(obj("camera_head", "Camera", "A security camera on a pole.", 609, 218.7, 85, 100, [], color=PERSON,
        sprite=sp("yard_camera", 46, 42, 14, 0, pass_through=True, sync_cycle="camera_sweep")))
add(obj("shower_fan_blades", "Fan", "An extractor fan behind bars.", 104, 152, 38, 87, [], color=PERSON,
        sprite=sp("shower_fan", 18, 32, 4, 8, pass_through=True)))
# a drop from the shower head's face to the tiles, drawn by code (build_idle_life.py shower_drip)
add(obj("shower_drips", "Drips", "Water dripping.", 477, 570.7, 18, 437, [], color=PERSON,
        sprite=sp("shower_drip", 9, 164, 16, 8, pass_through=True)))
# idle life for the still rooms (scripts/build_idle_life.py: drawn by code from the rooms' colours, one sprite pixel
# per game pixel): dust in the window light, boots passing the door gap at night (the
# cell's moth at the bulb is gone since Dec 27 2026: two pixels wide under the Caged Light's box, a named thing nothing
# could reach), steam and a drip
# in the tunnel, and the boiler's glow breathing in the dark
for oid, name, sheet, x, y, w, h, cols, fps, extra in [
        ("cell_dust", "Dust", "cell_dust", 380, 410.7, 44, 60, 16, 3, {}),
        ("door_gap_light", "Light Under the Door", "door_gap", 830, 674.7, 46, 33, 24, 3, {}),
        ("chase_steam", "Steam", "chase_steam", 648, 602.7, 104, 130, 12, 4, {}),
        ("chase_steam_dark", "Steam", "chase_steam", 648, 602.7, 104, 130, 12, 4, {"filter": "brightness(0.35) saturate(0.7)"}),
        ("chase_drip", "Drip", "chase_drip", 513, 581.3, 9, 146, 16, 8, {}),
        ("chase_glow", "Glow", "chase_glow", 652, 613.3, 100, 80, 8, 3, {"filter": "none"})]:
    o = add(obj(oid, name, "", x, y, int(w * 2.0), int(h * 2.0 / 0.75), [], color=PERSON,
                sprite=sp(sheet, w, h, cols, fps, pass_through=True, **extra)))
    if oid == "door_gap_light":
        o["layer"] = "floor"
# The door is knockable (someone outside answers a knock: the yard or showers hour, step-down chow): light under the
# door with a guard's boots standing in it (build_idle_life.py door_waiting; the owner's ask, Dec 5 2026). The same
# conditions as the door's own answers, so the picture is always in step with it.
KNOCKABLE = [ANY(ALL(MORNING, NOT_OUT), ALL(EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")))]
add(obj("torch_spot", "Torchlight", "", *TORCH_IN[0], 72, 37, [], visible=False, layer="front",
        sprite=sp("torch_spot", 36, 14, pass_through=True, filter="none")))
o = add(obj("door_waiting", "Light Under the Door", "", 830, 674.7, 92, 88, [], color=PERSON,
            sprite=sp("door_waiting", 46, 33, 8, 2, pass_through=True), visible_when=KNOCKABLE))
o["layer"] = "floor"
add(obj("chow_shoes", "Shoes", "Shoes, behind the counter.", 600, 357.3, 108, 123, answers_as("serving_line"), color=PERSON, walk_to=AT_SHOES,
        sprite=sp("chow_shoes", 56, 46, 13, 1.5, **mouth("chow_shoes", "Shoes"))))
# The sneeze guard's top rail (game rows 112-117) in front of Shoes, cut from the painting: with the pans hiding him
# below row 134 he reads as standing behind the counter, not cut into it (owner, Dec 5 2026). The baseline keeps Gus,
# whose feet are always on the floor below it, in front.
# a failed try names the room it happens in (the panel's round 16: ~1,300 item x thing pairs fell through to two lines);
# each room's pool replaces setting.fallbacks.use_item there, so the two general lines come along. Unvoiced.
_GENERAL_USE = ["That doesn't go with that. Twenty years a mechanic, and I know a part that won't fit.", "I try it. Nothing. Wrong tool."]
ROOM_USE = {
    # (round 17: no {item} here, since the engine writes names in lower case and "the letter to danny" reads as a
    # template; every line true on any day, to what the room shows; ", Gus." in one room only)
    # (first-room panel, round 2: "On the cockroach? This cell has enough broken stuff in it." and "showing the
    # furniture my things" at the food slot: two lines that fit anything in the cell, the roach and the mirror too,
    # with no name in them, so they're said)
    "cell": ["I try it there. Nothing. Give it sixty days and I'll have tried everything on everything.",
             "No. Nothing in this cell needs that, and nothing in this cell gets it."],
    "cell_night": ["That and the {object}, in the dark, with Kroll walking? No.",
                   "I feel it against the {object}. Nothing catches. I put it away before the light comes round."],
    "yard": ["Waving that at the {object}, under a camera. Smart.",
             "Not out here. It stays in my jumpsuit till it means something."],
    "showers": ["That and the {object}. Wet tile and a bad idea.",
                "Two guards at the bars, and I spend my water on the {object}? Think."],
    "chow_hall": ["Not in front of the CO. It stays zipped in my jumpsuit.",
                  "A handful of men eating, a CO with a wand, and I'm fooling with the {object}. Eat your tray, Gus."],
    "chase": ["No time for the {object}. The count doesn't wait for me.", "On the {object}? Keep moving."],
    "chase_dark": ["I fumble it at something I can't see. Light first.", "In this dark I can't even find my own feet."],
}
for _v, _lines in ROOM_USE.items():
    V[_v].setdefault("fallbacks", {})["use_item"] = _lines + _GENERAL_USE
# a click on bare wall or floor in the rooms that aren't concrete (round 20 Veteran: the tunnel's brick was "concrete")
ROOM_EMPTY = {
    "chase": {"look": ["Old brick, sweating. Somebody laid every one of these by hand in 1911 and never thought of me."],
              "move": ["Brick that way. The ways out are the gate on the left and the glow on the right, and Birdie only likes one of them."]},
    "chase_dark": {"look": ["Black. Brick, probably. I can hear it dripping."],
                   "move": ["Not a step more till I can see where I'm putting my feet."]},
    "showers": {"look": ["Wet tile, green with old soap. Everything in here sweats, including me."],
                "move": ["Wet tile and a drain. Fall on that and I'd be the morning's entertainment."]},
}
for _v, _pools in ROOM_EMPTY.items():
    V[_v].setdefault("fallbacks", {})["empty"] = _pools
V["chow_hall"]["foreground"] = [{"polygon": [[520, 298.7], [680, 298.7], [680, 314.7], [520, 314.7]], "baseline": 400}]
# polish round 11: 20 units right, nearer the detector arch's middle, so his head is clear of Gus's at Ruiz's table
add(obj("chow_guard", "Guard", "The CO at the detector.", 784, 512, 152, 308, answers_as("metal_detector"), color=PERSON,
        sprite=sp("chow_guard", 86, 116, 15, 1.5, **mouth("chow_guard", "CO"))))
# the drone flies in from the treeline, hovers, drops the sock and leaves (32 frames at 8 fps, one-shot)
add(obj("drone_flyin", "Drone", "A small black drone.", 425, 266.7, 650, 267, [
    I("look", M("A black quadcopter, buzzing like a wasp. Birdie's bird.")),
    I("hand", M("Gone before I can even reach up.", sfx="drone_buzz")),
    I("talk", M("\"Thank you!\" I whisper. It's already going.")),
], visible=False, color=PERSON,
        sprite=sp("drone_flyin", 325, 100, 32, 8, loop=False)))
# Dunleavy and Kroll outside the bars, each his own sprite, idle loop and hotspot (build_props.py shower_guards; owner,
# Dec 5 2026), grown men at Gus's size or bigger (Dec 7 2026: Dunleavy 125 game px,
# Kroll 133 on his own sheet, Gus 120): a Look names the one you clicked; everything else answers like the bars (Hand/Talk: "Done?")
add(obj("shower_dunleavy", "Dunleavy", "Dunleavy, outside the bars.", 830, 712, 84, 333, answers_as("shower_bars", [
    I("look", M("Dunleavy, staring at his phone like it owes him money. Which, the way I hear it, it might."), [F("knows_debt"), NF("bribed")]),
    I("look", M("Dunleavy, looking rested. Paid men sleep."), [F("bribed")]),
]), color=PERSON, sprite=sp("shower_dunleavy", 56, 125, 20, 2, **mouth("shower_dunleavy", "Dunleavy"))))
add(obj("shower_kroll", "Kroll", "Kroll, outside the bars.", 892, 704, 64, 355, answers_as("shower_bars", [
    I("look", M("Kroll, tapping his baton on his palm, staring at me like I owe him money."), [F("knows_debt")]),
    # his own answers first (the panel's round 11: the bars' answers were Dunleavy's and the bars')
    *[I("use_item", M("Pay Kroll? He'd take it, then take me, and then go looking for whoever I'm paying."), item=x) for x in ("stamp_book", "ruiz_marker")],
    I("use_item", M("Wave a spork at Sergeant Kroll? I'd like to keep my teeth."), item="spork"),
]), color=PERSON, sprite=sp("shower_kroll", 34, 133, 20, 2, **mouth("shower_kroll", "Kroll"))))

# contact shadows: the people stand on the ground like Gus does (his is 52 wide at 0.55)
# (not Dunleavy: he stands outside the gate, feet hidden by its bottom rail, and a shadow on the cage floor floated in front of it)
for oid, w in (("preacher_yard", 46), ("chow_guard", 48)):
    next(o for o in objects if o["id"] == oid)["shadow"] = {"width": w, "height": 9, "opacity": 0.45, "offset_y": -2}

# ── room light: sprites drawn for a room get its light (sprites cut from the paintings carry it already: filter "none") ──
SPRITE_FILTER = {"cell_night": "brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)",
                 "chase_dark": "brightness(0.16) saturate(0.3)",      # Gus a silhouette in the dark, not warmer than it
                 "chase": "brightness(0.9)"}
for vid, f in SPRITE_FILTER.items():
    V[vid]["sprite_filter"] = f

# ── moving light: every room breathes a little (x, y are fractions of the picture; pulse_speed is in Hz) ──
def L(x, y, radius, color, alpha, speed, amount, phase=0):
    return {"x": x, "y": y, "radius": radius, "color": list(color), "alpha": alpha, "pulse_speed": speed, "pulse_amount": amount, "phase": phase}
LIGHT = {
    "cell": {"flicker": True, "lights": [L(0.5, 0.07, 0.32, (255, 232, 160), 0.16, 0.35, 0.2),            # the caged bulb, buzzing
                                         L(0.39, 0.25, 0.1, (210, 225, 255), 0.1, 0.12, 0.3, 1.0)]},       # daylight in the slit
    "cell_night": {"lights": [L(0.39, 0.25, 0.1, (170, 200, 255), 0.26, 0.11, 0.35),                         # floodlight in the slit, clouds across it
                              L(0.48, 0.8, 0.3, (150, 180, 255), 0.16, 0.09, 0.45, 2.0),                    # its stripe on the floor
                              L(0.885, 0.865, 0.09, (255, 214, 130), 0.3, 0.33, 0.65, 0.5),                 # the yellow line under the door: the tier lamp, people passing
                              L(0.876, 0.31, 0.05, (205, 222, 255), 0.26, 0.8, 0.55, 1.2),                  # the tier's night lamp buzzing in the door slit
                              L(0.62, 0.46, 0.11, (160, 190, 255), 0.13, 0.07, 0.25, 0.9),                  # floodlight spill on the shelf and the sink
                              L(0.5, 0.65, 0.09, (150, 180, 255), 0.12, 0.06, 0.3, 2.6)]},                  # and on the grille at the foot of the wall
    "yard": {"lights": [L(0.5, 0.08, 0.5, (255, 246, 215), 0.1, 0.05, 0.3),                                 # overcast sun, clouds passing
                        L(0.5, 0.32, 0.25, (230, 240, 210), 0.06, 0.09, 0.4, 1.5)]},
    "showers": {"lights": [L(0.5, 0.3, 0.35, (230, 240, 255), 0.14, 0.18, 0.45),                            # steam rolling
                           L(0.12, 0.18, 0.12, (220, 235, 255), 0.14, 0.25, 0.3, 0.7),                      # the fan's window
                           L(0.6, 0.62, 0.25, (210, 230, 250), 0.08, 0.13, 0.5, 2.2)]},
    "chow_hall": {"flicker": True, "lights": [L(0.5, 0.06, 0.5, (235, 255, 235), 0.1, 0.5, 0.08),          # tube lights humming
                                              L(0.55, 0.45, 0.25, (255, 220, 160), 0.08, 0.2, 0.3, 1.1)]},   # the steam table
    "chase": {"lights": [L(0.67, 0.5, 0.3, (255, 130, 40), 0.28, 0.22, 0.35),                               # the boiler, breathing
                         L(0.35, 0.45, 0.15, (170, 200, 230), 0.1, 0.07, 0.3, 1.3)]},                       # cold gray light past the gate
    "chase_dark": {"lights": [L(0.67, 0.5, 0.2, (255, 120, 40), 0.14, 0.24, 0.6),                           # the boiler's glow at the tunnel mouth, breathing
                              L(0.7, 0.62, 0.1, (255, 150, 60), 0.12, 0.5, 0.5, 1.7),                        # its embers flaring on the pipes
                              L(0.1, 0.72, 0.12, (150, 180, 255), 0.14, 0.1, 0.45)]},                       # the cell, behind
}
for vid, lighting in LIGHT.items():
    V[vid]["ambient_lighting"] = lighting
# evening in the cell: the slit glows orange and the low sun warms the bunk side (the stripe itself is the sunbar sprite)
# Lights Out (polish round 12): the tier goes dark as the spork goes in (tier_dark, set on the hit), the bulb's glow
# gone and the room under a dark wash; first, so it holds in the evening too. Undo takes the flag back.
TIER_DARK = {"when": [F("tier_dark")], "lighting": {"lights": [
    L(0.5, 0.5, 1.0, (6, 8, 18), 0.66, 0.02, 0.02),
    L(0.5, 0.08, 0.14, (4, 4, 10), 0.6, 0.02, 0.02, 0.5)]}}
V["cell"]["lighting_variants"] = [TIER_DARK, {"when": [EVENING], "lighting": {"flicker": True, "lights": [
    # (round 17: evening read as morning) dusk washes the room cool and dim, deepest on the left wall where the painted
    # daylight shaft falls, the slit glows orange, and the low sun lays its stripe on the floor
    L(0.5, 0.55, 0.75, (34, 26, 70), 0.2, 0.04, 0.08),
    L(0.14, 0.5, 0.32, (28, 22, 64), 0.22, 0.04, 0.08, 0.7),
    LIGHT["cell"]["lights"][0],
    L(0.39, 0.25, 0.06, (255, 150, 70), 0.32, 0.1, 0.25, 1.0),
    L(0.22, 0.75, 0.22, (255, 160, 80), 0.07, 0.06, 0.3, 0.4)]}}]
# The ending: once he's through the gate, the dawn comes up the passage he left by, and the boiler's glow sinks
V["chase"]["lighting_variants"] = [{"when": [F("escaped")], "lighting": {"lights": [
    L(0.67, 0.5, 0.22, (255, 130, 40), 0.14, 0.22, 0.35),
    L(0.33, 0.42, 0.32, (226, 210, 228), 0.34, 0.06, 0.25, 0.4),
    L(0.33, 0.72, 0.26, (250, 214, 190), 0.18, 0.08, 0.3, 1.1)]}}]
# Kroll's flashlight sweeps the cell while his round comes by
V["cell_night"]["lighting_variants"] = [{"when": [KROLL_NEAR], "lighting": {"lights": LIGHT["cell_night"]["lights"] + [
    L(0.875, 0.36, 0.2, (255, 236, 175), 0.32, 0.6, 0.4),
    L(0.3, 0.72, 0.2, (255, 236, 175), 0.2, 0.45, 0.7, 1.6)]}}]
