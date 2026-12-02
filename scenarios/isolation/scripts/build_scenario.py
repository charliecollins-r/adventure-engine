#!/usr/bin/env python3
"""Writes Isolation's scenario.json. This script is the source of truth: edit it, never the JSON by hand.

Run from the repo root:  python3 scenarios/isolation/scripts/build_scenario.py scenarios/isolation/scenario.json
then:                    node tools/validate-scenario.mjs scenarios/isolation/scenario.json

It is organised as the game grew: the rooms and their puzzles first, then one block per art round at the end
(poses, faces, yard props, shower props, chow hall people, sound), each block wiring in the sprites that the
build_*.py scripts made. The sprites' frame sizes in those blocks are the ones the build scripts print.
"""
import json, re, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else 'scenarios/isolation/scenario.json'

# ── helpers ──────────────────────────────────────────────────────────────
def M(text, sfx=None, **kw):
    """A line Gus (or someone) says. sfx= names a setting.sounds key played with it (the cue pass adds the play_sound)."""
    d = {"type": "message", "text": text}; d.update(kw)
    if sfx: d["_sfx"] = sfx
    return d
def SF(flag, value="true"): return {"type": "set_flag", "flag": flag, "value": value}
def SS(obj, state): return {"type": "set_state", "object": obj, "state": state}
def ADD(item): return {"type": "add_item", "item": item}
def REM(item): return {"type": "remove_item", "item": item}
def SHOW(o): return {"type": "show_object", "object": o}
def HIDE(o): return {"type": "hide_object", "object": o}
def VIEW(v): return {"type": "set_view", "view": v}
def SCORE(pid, pts): return {"type": "add_score", "id": pid, "points": pts}
def DELAY(s, effs): return {"type": "delay_then", "seconds": s, "effects": effs}
def IF(when, then, els=None):
    d = {"type": "conditional_effect", "when": when, "then": then}
    if els: d["else"] = els
    return d
def DIE(title, reason): return {"type": "game_over", "result": "lose", "title": title, "reason": reason}
def DLG(prompt, choices): return {"type": "show_dialogue", "prompt": prompt, "choices": choices}
def CH(label, then, when=None):
    d = {"label": label, "then": then}
    if when: d["when"] = when
    return d

def F(flag, value="true"): return {"type": "flag_is", "flag": flag, "value": value}
def NF(flag, value="true"): return {"type": "flag_not", "flag": flag, "value": value}
def ST(obj, state): return {"type": "object_state", "object": obj, "state": state}
def HAS(i): return {"type": "has_item", "item": i}
def NHAS(i): return {"type": "not_has_item", "item": i}
def INV(v): return {"type": "view_is", "view": v}
def ANY(*c): return {"type": "any_of", "conditions": list(c)}
def ALL(*c): return {"type": "all_of", "conditions": list(c)}

def I(verb, then, when=None, item=None):
    d = {"verb": verb}
    if item: d["item"] = item
    d["when"] = when or []
    d["then"] = then if isinstance(then, list) else [then]
    return d

def obj(id, name, desc, x, y, w, h, interactions, state="default", visible=True, color="rgba(180,160,120,0.35)", label=None, **extra):
    assert "sprite" in extra or (x + w <= 960 and y + h <= 720), id   # sprites are anchored bottom-centre
    d = {"id": id, "name": name, "description": desc, "position": {"x": x, "y": y}, "size": {"width": w, "height": h},
         "visual": {"color": color, "label": label or name}, "initial_state": state, "initially_visible": visible,
         "interactions": interactions}
    d.update(extra)
    return d

NAV = "rgba(100,150,255,0.30)"
PERSON = "rgba(230,140,90,0.40)"
ITEMC = "rgba(240,220,120,0.50)"

MORNING, EVENING, NIGHT = F("time", "morning"), F("time", "evening"), F("time", "night")
YARD_DAY, SHOWER_DAY = F("sched", "yard"), F("sched", "showers")
NOT_OUT = NF("went_out")

# ── time of day ──────────────────────────────────────────────────────────
WAKE = [
    SF("time", "morning"), SF("went_out", "false"), SF("cover", "false"),
    IF([F("sched", "yard")], [SF("sched", "showers")], [SF("sched", "yard")]),
    IF([ST("vent_grille", "open")], [SS("vent_grille", "cut"), HIDE("grille_hole")]),
    SS("tray", "full"), SHOW("tray"), SHOW("shoes_face"), SF("ate_chow", "false"),
    VIEW("cell"),
    M("Six a.m. The count. A flashlight in the window, a grunt, gone. Then the slot clanks open and breakfast slides in."),
    IF([F("sched", "showers")],
       [M("Kroll's voice rolls down the tier: \"Showers today, D-Block. That's not a question.\"")],
       [M("Down the tier, Dunleavy's keys: yard day. If I want it.")]),
    IF([F("chow_privilege", "pending")], [SF("chow_privilege", "true"), M("A slip comes in with breakfast, stamped and initialled: STEP-DOWN PROGRAM, D-14, EVENING CHOW, THREE MEALS, GOOD BEHAVIOUR REQUIRED. Approved in one night. Nobody reads the rule book.")]),
]
LIGHTS_OUT = [
    SF("time", "night"), HIDE("tray"), HIDE("shoes_face"),
    VIEW("cell_night"),
    M("Lights out. The bulb dies with a tick, and the floodlight outside draws one cold stripe across the floor."),
]
TO_EVENING = [SF("time", "evening"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face")]

FORCED_SHOWER = [
    M("The door bangs. \"Shower, Mulvaney. Hands through the slot.\" Cuffs on, and Kroll walks me down the tier himself."),
    SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), VIEW("showers"),
]
TO_YARD = [SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), VIEW("yard")]

objects = []
ENTER_CHASE = IF([F("chase_lit")], [VIEW("chase")], [VIEW("chase_dark")])

# ── THE CELL ─────────────────────────────────────────────────────────────
objects.append(obj("cell_door", "Cell Door", "Riveted steel, painted the green of old hospitals.", 788, 70, 95, 592, [
    I("look", M("Half an inch of riveted steel. A wired-glass window, a food slot, and a gap underneath you could slide a letter through. Or a line."), [INV("cell")]),
    I("look", M("In the dark the door is just a black slab with a thin yellow line under it. Footsteps go past every hour, on the hour.")),
    # morning: the hour out
    I("hand", FORCED_SHOWER, [MORNING, SHOWER_DAY, NOT_OUT]),
    I("talk", FORCED_SHOWER, [MORNING, SHOWER_DAY, NOT_OUT]),
    I("hand", DLG("Dunleavy's tired face fills the window. \"Yard, Mulvaney. You want your hour or not?\"", [
        CH("Yard. Yes. Fresh air.", [M("\"Hands through the slot.\" Cuffs, a walk up two flights of stairs, and then: sky."), *TO_YARD]),
        CH("Not today.", [M("\"Suit yourself.\" His keys jingle off down the tier."), *TO_EVENING]),
    ]), [MORNING, YARD_DAY, NOT_OUT]),
    I("talk", DLG("Dunleavy's tired face fills the window. \"Yard, Mulvaney. You want your hour or not?\"", [
        CH("Yard. Yes. Fresh air.", [M("\"Hands through the slot.\" Cuffs, a walk up two flights of stairs, and then: sky."), *TO_YARD]),
        CH("Not today.", [M("\"Suit yourself.\" His keys jingle off down the tier."), *TO_EVENING]),
    ]), [MORNING, YARD_DAY, NOT_OUT]),
    # evening: step-down chow
    I("hand", DLG("Keys at the door. \"Chow, Mulvaney. Step-down. You coming or not?\"", [
        CH("Coming.", [M("Cuffs through the slot, the long walk past the other cells, a sally port, two buzzing doors, and then: noise. Trays. Voices. A room full of people."),
            IF([F("chow_left", "3")], [SF("chow_left", "2")], [IF([F("chow_left", "2")], [SF("chow_left", "1")], [SF("chow_left", "0")])]),
            SF("ate_chow"), VIEW("chow_hall")]),
        CH("Not tonight.", [M("\"Suit yourself. Knock before the bell if you change your mind.\"")]),
    ]), [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")]),
    I("talk", DLG("Keys at the door. \"Chow, Mulvaney. Step-down. You coming or not?\"", [
        CH("Coming.", [M("Cuffs through the slot, the long walk past the other cells, a sally port, two buzzing doors, and then: noise. Trays. Voices. A room full of people."),
            IF([F("chow_left", "3")], [SF("chow_left", "2")], [IF([F("chow_left", "2")], [SF("chow_left", "1")], [SF("chow_left", "0")])]),
            SF("ate_chow"), VIEW("chow_hall")]),
        CH("Not tonight.", [M("\"Suit yourself. Knock before the bell if you change your mind.\"")]),
    ]), [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")]),
    # night: Kroll
    I("talk", DLG("Footsteps stop. Kroll's flashlight hits my face through the glass. \"Something to say, Mulvaney?\"", [
        CH("No, Sergeant.", [M("\"Didn't think so.\" The light moves on.")]),
        CH("Tell him what you really think of him.", [DIE("Extended Stay",
            "You told Sergeant Kroll exactly what you thought of him, in detail, with gestures. Your sixty days became a hundred and twenty, and the escape plan grew a beard. Some thoughts are better left as thoughts.")]),
    ]), [NIGHT]),
    I("hand", M("I bang on the door. Somewhere down the tier, Kroll laughs. I stop banging."), [NIGHT]),
    I("hand", M("Nobody's opening that door again till the morning count."), [F("went_out")]),
    I("talk", M("\"Hello?\" Nobody. The tier only talks back in the mornings.")),
    I("move", M("I'd need the door to open for that. The door has opinions.")),
    I("use_item", [M("I hold the stamps up to the glass. Kroll's mirrored glasses look back. \"Bribing an officer, Mulvaney? Put that away before I write it down.\" Kroll doesn't take stamps. Kroll takes names.")], [MORNING, SHOWER_DAY], item="stamp_book"),
    I("use_item", [M("I fold the stamps small and push them through the slot. Dunleavy's eyes go to them, then up and down the tier. \"Three hundred, I heard you owe,\" I say. \"A start. My friends outside cover the rest.\""),
        M("They vanish. \"Yard's in ten minutes,\" he mutters. \"I take a smoke. Twenty minutes. I smoke slow.\""),
        REM("stamp_book"), SF("bribed"), SCORE("bribe", 3)], [MORNING, YARD_DAY, F("knows_debt")], item="stamp_book"),
    I("use_item", [M("I slide the torn marker through the slot. Dunleavy reads it twice, goes white, then pink. \"Ruiz... cleared it?\" \"Courtesy of D-14,\" I say."),
        M("He folds it into his shirt pocket like a love letter. \"Yard's in ten minutes,\" he mutters. \"I take a smoke. Twenty minutes. I smoke slow.\""),
        REM("ruiz_marker"), SF("bribed"), SCORE("bribe", 3)], [MORNING, YARD_DAY], item="ruiz_marker"),
    I("use_item", M("It's Kroll on the door today. The marker's for Dunleavy's eyes only."), [MORNING, SHOWER_DAY], item="ruiz_marker"),
    I("use_item", M("Dunleavy does the mornings on yard days. I'll show him then."), item="ruiz_marker"),
    I("use_item", M("Offering a guard stamps out of nowhere is a write-up waiting to happen. I need to know he's hungry first."), [MORNING, NF("knows_debt")], item="stamp_book"),
    I("use_item", M("There's nobody at the window to take them. Mornings, the guards come by."), item="stamp_book"),
]))

objects.append(obj("door_window", "Door Window", "A narrow pane of wired glass.", 816, 141, 34, 159, [
    I("look", M("Through the wired glass: Shoes, grinning, with his cart. \"Morning, D-14!\""), [MORNING, NOT_OUT]),
    I("look", M("Through the wired glass: a strip of tier, a mop bucket, a CO's back going away. The world, in a slot."), [INV("cell")]),
    I("look", M("The tier is dark except for the night lamp. Every hour the count goes by: a flashlight in the window, a grunt, gone.")),
    I("hand", M("Wired glass. You could hit it with a chair for a week. You'd need a week, and a chair.")),
    I("talk", M("I fog the glass and draw a little sun in it. Morale.")),
]))

objects.append(obj("shoes_face", "Shoes", "Shoes, the trusty, at the window with his food cart.", 816, 141, 34, 159, [
    I("look", M("Darnell \"Shoes\" Pruitt: trusty, food-cart pilot, the only man on this tier who smiles before noon. \"Shoes\" because he's resoled half the tier with tyre rubber.")),
    I("talk", [DLG("\"Morning, D-14! Oatmeal, coffee-flavoured water, and the finest butter in the county. No music, though. My radio died. What you need?\"", [
        CH("Got a pencil?", [M("\"For you? Writing your mama?\" A stub of pencil, sharpened with a fingernail, comes through the slot. \"Bring it back when you're famous.\""), ADD("pencil_stub"), SF("pencil_given")], [NF("pencil_given")]),
        CH("Your radio died?", [M("\"Died on me Tuesday. Night shift without music, man, it's just me and the moths.\" He passes a little transistor radio through the slot. \"You were a mechanic, right? Fix that and I'll make it worth your while.\""), ADD("broken_radio"), SF("radio_given")], [NF("radio_given")]),
        CH("Here's your radio. Fixed.", [M("He clicks it on. A tinny saxophone fills the tier. \"Listen to THAT. Mulvaney, you're a magician.\" A book of stamps comes through the slot. \"Twenty stamps. Don't spend it all on soup.\""), REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)], [HAS("fixed_radio")]),
        CH("Any news on the tier?", [{"type": "random_message", "messages": [
            "\"Dunleavy's in a mood. Owes somebody, is what I hear. Man jumps every time his phone buzzes.\"",
            "\"Kroll wrote up D-9 for humming. HUMMING, man.\"",
            "\"Old man next door to you, Preacher? Knows this building better than the architect did.\""]}]),
        CH("See you, Shoes.", [M("\"Keep your head up, D-14.\"")]),
    ])], [MORNING]),
    I("use_item", [M("He clicks it on. A tinny saxophone fills the tier. \"Listen to THAT. Mulvaney, you're a magician.\" A book of stamps comes through the slot. \"Twenty stamps. Don't spend it all on soup.\""), REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)], item="fixed_radio"),
    I("use_item", M("\"Still dead, man. Them contacts are green as a frog.\" He hands it back."), item="broken_radio"),
    I("use_item", M("\"Getting there? It still don't play.\" He hands it back. That snapped tab, then."), item="cleaned_radio"),
    I("hand", M("I wave. He waves back with a ladle.")),
], visible=True, color=PERSON))

objects.append(obj("food_slot", "Food Slot", "A steel flap at waist height.", 807, 339, 51, 74, [
    I("look", M("The food slot. In the Hole, everything comes through it: food, mail, cuffs. It's the only door that opens.")),
    I("hand", M("Shut and locked from the outside. It opens when they want it to.")),
    I("talk", M("I put my mouth to the slot. \"Hello?\" It smells of oatmeal and despair.")),
    I("use_item", M("Shoes is the man to give that to, and he only comes by with breakfast."), item="fixed_radio"),
]))

objects.append(obj("tray", "Breakfast Tray", "A grey plastic tray on the open slot.", 796.2, 466.7, 152, 115, [
    I("look", M("Oatmeal, a styrofoam cup of something that was coffee in another life, a plastic spork, and a butter pat in foil."), [ST("tray", "full")]),
    I("hand", [M("I eat the oatmeal standing up. It doesn't fight back. I keep the cup, the spork and the foil: in here, everything is something else waiting to happen."),
               ADD("styrofoam_cup"), ADD("spork"), ADD("butter_foil"), SF("tray_kept"), SS("tray", "eaten"), HIDE("tray")], [NF("tray_kept")]),
    I("hand", [M("Oatmeal again. I eat it. The tray goes back through the slot."), SS("tray", "eaten"), HIDE("tray")]),
    I("talk", M("\"Thank you, oatmeal.\" Manners cost nothing in here. Nothing does.")),
], state="full", color=ITEMC, sprite={"file": "sprites/food_slot_open.png", "frame_width": 305, "frame_height": 230, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 0.5}))

objects.append(obj("door_gap", "Gap Under the Door", "A dark half-inch under the door.", 788, 662, 100, 22, [
    I("look", M("Half an inch of air under the door. Enough for a letter. Enough for a line, if you had one.")),
    I("hand", M("I slide my fingers under. Cold concrete and somebody's lost button.")),
    I("talk", M("I whisper under the door. A cockroach leaves, offended.")),
    *[I("use_item", [M("I tie the order kite to the line, slide it under the door and give it a long flick toward D-13. Three tugs: got it."), M("Five minutes later the line comes back with an answer in numbers. I count them against the Bible: \"ANY YARD DAY. BIRDIE IN THE TREES. BUY DUNLEAVY. BRING A MIRROR.\""),
                      REM("order_kite"), SF("order_sent")], [HAS("order_kite")], item=line) for line in ("fishing_line", "hook_line")],
    *[I("use_item", [M("I slide the line under the door and flick it toward D-13. A pause. Three tugs. I reel in, slow, and a folded paper triangle comes in on the pawn. A kite."),
                      ADD("kite"), SF("kite_received")], [F("met_preacher"), NF("kite_received")], item=line) for line in ("fishing_line", "hook_line")],
    *[I("use_item", M("I flick the line out. Nothing comes back. Preacher's got nothing more to say until I've done my part."), [F("met_preacher")], item=line) for line in ("fishing_line", "hook_line")],
    *[I("use_item", M("I flick the line out under the door. It comes back empty. Nobody out there knows to tie anything on. Yet."), item=line) for line in ("fishing_line", "hook_line")],
    I("use_item", M("Sending it needs a line to carry it. I'll tie it on and flick it under."), item="order_kite"),
    I("use_item", M("A thread alone just lies there. It needs a weight to travel."), item="blanket_thread"),
]))

objects.append(obj("bunk", "Bunk", "A steel bunk bolted to the wall.", 42, 403, 317, 197, [
    I("look", M("The bunk. A steel shelf with a two-inch mattress, bolted to the wall like everything else in here that might wander off."), [INV("cell")]),
    I("look", M("The bunk, with a lumpy someone asleep under the blanket. He looks peaceful. He looks like me, if I was made of soap."), [ST("bunk", "dummy")]),
    I("look", M("My bunk, striped by the floodlight. Sleep is the only thing in here that makes time go faster.")),
    # day
    I("hand", FORCED_SHOWER, [MORNING, SHOWER_DAY, NOT_OUT]),
    I("hand", [M("I lie down and count the ceiling cracks. There are 212. I've counted twice. Eventually the lights go out."), *LIGHTS_OUT], [INV("cell")]),
    # night
    I("hand", [M("I pull the dummy out from under the blanket and tuck it under my arm. Not tonight, buddy."), SS("bunk", "empty"), HIDE("dummy_in_bunk"), ADD("dummy_head")], [ST("bunk", "dummy")]),
    I("hand", [M("I fit the cut grille back into its hole so it looks bolted from the door, lie down, and sleep like a man with plans."), *WAKE], [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))]),
    I("hand", [M("I lie down. The count goes past twice. Then it's morning, because it always is."), *WAKE]),
    I("talk", M("\"Goodnight, bunk.\" The bunk says nothing. The bunk has heard it all.")),
    I("use_item", [M("I hook the spork's handle under the bunk's steel lip and lean. It folds double into a flat, stiff little blade. Not a weapon. A screwdriver, if you squint."), REM("spork"), ADD("bent_spork")], item="spork"),
    I("use_item", [M("I tuck the head on the pillow, roll the blanket into a body under it and pull it up to the hair. From the door, in the dark, it's me. Uglier, but me."),
                   REM("dummy_head"), SS("bunk", "dummy"), SHOW("dummy_in_bunk"), SCORE("dummy", 3)], [INV("cell_night")], item="dummy_head"),
    I("use_item", M("In daylight Kroll would spot that in one look. It waits for lights out."), item="dummy_head"),
    I("use_item", M("Halfway there. A bald paper head in a bunk looks less like a sleeping man and more like a crime scene. It needs hair."), item="blank_head"),
], state="empty"))

objects.append(obj("dummy_in_bunk", "Dummy", "A lumpy someone asleep under the blanket.", 208.8, 586.7, 317, 160, [
    I("look", M("He's got my hair. Well, somebody's hair. He'll do.")),
    I("hand", [M("I pull the dummy out from under the blanket and tuck it under my arm. Not tonight, buddy."), SS("bunk", "empty"), HIDE("dummy_in_bunk"), ADD("dummy_head")]),
    I("talk", M("\"Stay asleep, pal. Whatever they ask, you're me.\"")),
], visible=False, color=PERSON, sprite={"file": "sprites/dummy_in_bunk.png", "frame_width": 635, "frame_height": 320, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 0.5}))

objects.append(obj("blanket", "Wool Blanket", "A grey state-issue blanket, folded at the foot of the bunk.", 87, 459, 199, 71, [
    I("look", M("Grey wool, scratchy enough to sand furniture with. The hem's coming loose.")),
    I("hand", [M("I find the loose end in the hem and pull. And pull. A long grey thread unravels, ten feet if it's an inch."), ADD("blanket_thread"), SF("thread_taken")], [NF("thread_taken")]),
    I("hand", M("I've unravelled enough of the only warm thing I own.")),
    I("talk", M("\"You and me, blanket. Sixty days.\"")),
]))

objects.append(obj("bunk_sheet", "Sheet", "A thin white sheet over the mattress.", 240, 400, 110, 50, [
    I("look", M("A sheet, thin as the excuses in my file.")),
    I("hand", [M("I tear a long strip off the edge where the stitching's already gone. It'll be the first thing they ask about at inspection. Hopefully they never get to ask."), ADD("sheet_strip"), SF("strip_taken")], [NF("strip_taken")]),
    I("hand", M("One strip's plenty. Any more and I'm sleeping on a mattress cover and a prayer.")),
    I("talk", M("I am not talking to a sheet. Yet.")),
]))

objects.append(obj("slit_window", "Slit Window", "A window four inches wide.", 361, 86, 33, 172, [
    I("look", M("A window exactly four inches wide. Sky, a strip of it. Somewhere past that: a marsh, a river, and Danny, who writes every month to say sorry. I never write back."), [INV("cell")]),
    I("look", M("At night the perimeter floodlight pours one cold stripe through it, across the floor and over my bunk.")),
    I("hand", M("Four inches. Even my ambitions are wider than that.")),
    I("talk", M("\"Hello, sky.\" A gull answers. Rude.")),
]))

objects.append(obj("bible", "Bible", "A worn black Bible on the shelf.", 403, 274, 54, 34, [
    I("look", M("Preacher's Bible, the spine taped twice. Shoes slid it in the day before I arrived. \"From next door,\" he said. Pages dog-eared all over."), [F("met_preacher")]),
    I("look", M("A Bible, older than me, the spine taped twice. It was waiting on the shelf when I arrived. Pages dog-eared all over.")),
    I("hand", M("I flip through it. Somebody's underlined words all over, in pencil, very faintly. Not the holy ones. Just... words.")),
    I("talk", M("I read a verse out loud. Job, chapter 7: \"Am I a sea, or a whale, that thou settest a watch over me?\" Kroll would say yes.")),
    I("use_item", [M("Kite on the Bible, chapter, verse, word. 4:1:7 is \"the\". 9:2:3 is \"bird\". Twenty minutes of counting later, the message reads:"),
                   M("\"THE BIRD FLIES WHEN THE WATCHER LOOKS AWAY. A MIRROR TALKS TO THE TREES. A GUARD MUST LOOK AT HIS SHOES. WRITE WHAT YOU NEED.\""),
                   M("His shoes. Not Shoes: a guard looking down, looking away. And a bird that flies on cue isn't a bird. Somebody outside has a toy, and Preacher has a plan."),
                   IF([HAS("pencil_stub")], [M("And I've got a pencil.")], [M("I have a pencil problem.")]),
                   SF("kite_read"), SCORE("kite_read", 2)], [NF("kite_read")], item="kite"),
    I("use_item", M("I've read it. I could recite it. \"A mirror talks to the trees.\""), item="kite"),
]))

objects.append(obj("chess_set", "Bread Chess Set", "A chess set moulded out of bread.", 464, 272, 72, 35, [
    I("look", M("A chess set made of bread: chewed, moulded and dried rock hard, the black pieces rubbed with pencil lead. Preacher's work. Thirty-one years of patience in thirty-two pieces."), [NF("pawn_taken"), F("met_preacher")]),
    I("look", M("A chess set made of bread: chewed, moulded and dried rock hard, the black pieces rubbed with pencil lead. Somebody's work. Somebody with a lot of time."), [NF("pawn_taken")]),
    I("look", M("Thirty-one pieces now. The white side will have to manage.")),
    I("hand", [M("I pry a white pawn off the board. Hard as a pebble and about as heavy. Bread, aged in the Hole."), ADD("bread_pawn"), SF("pawn_taken")], [NF("pawn_taken")]),
    I("hand", M("I play a move against myself. I lose.")),
    I("talk", M("\"Pawn to king four.\" Through the wall, muffled: \"...knight... bishop three...\" Whoever's over there always opens like that.")),
]))

objects.append(obj("request_form", "Request Form", "A pad of inmate request forms.", 538, 268, 16, 30, [
    I("look", M("A pad of INMATE REQUEST forms: medical, dental, legal, other. Nobody gets anything with one. Almost nobody. But the backs are blank, and blank paper in here is gold.")),
    I("hand", M("Paper, yes. I'll want the pencil on it."), [HAS("pencil_stub")]),
    I("hand", M("I'd need something to write with.")),
    I("talk", M("\"Dear Warden. Please.\" That's as far as anyone gets.")),
    I("use_item", DLG("I lick the pencil and pull a form off the pad. What do I write?", [
        CH("On the back, in Preacher's book code: what I need from outside.", [DLG("In the Good Book's numbers, I write:", [
            CH("\"Two hacksaw blades. A light. A map of whatever's under this floor.\"", [M("I count out the words and fold it small. An order a man could escape with."), ADD("order_kite")]),
            CH("\"A gun.\"", [M("I picture Preacher reading that. I picture his face. I rub it out. Nobody's getting shot over me.")]),
            CH("\"A cheeseburger.\"", [M("Tempting. So tempting. I rub it out. Escape first, cheeseburger second.")]),
        ])], [F("kite_read"), NF("order_sent"), NHAS("order_kite")]),
        CH("On the front: OTHER. \"Request step-down program. Evening chow.\"", [M("I fill it out in my best capitals and slide it under the door for the morning pickup. Good behaviour required, the rule book says. Let's see if anybody reads the rule book."), SF("chow_privilege", "pending")], [F("chow_privilege", "false")]),
        CH("A letter to Danny.", [M("I get as far as \"Danny,\" and stop. Some things you say in person. I'm working on the in-person part.")]),
        CH("Nothing. Not yet.", [M("I put the pencil down. Blank paper is a promise. I'll keep it for now.")]),
    ]), item="pencil_stub"),
]))

objects.append(obj("wall_shelf", "Upper Shelf", "A second steel shelf bolted above the bunk.", 42, 242, 315, 77, [
    I("look", M("A second steel shelf over the bunk, for the cellmate they promised and never sent. It holds dust and a view of the ceiling.")),
    I("hand", M("Bolted to the wall at both ends. I hang off it for a pull-up. One. Let's call it one.")),
    I("talk", M("\"Nice to have the place to myself.\" Nobody argues.")),
]))

objects.append(obj("toilet_paper_roll", "Toilet Paper", "A roll of grey toilet paper.", 556, 272, 14, 26, [
    I("look", M("One roll of state-issue toilet paper. Single ply, if they're being generous.")),
    I("hand", [M("I take the roll. Nobody counts toilet paper. That's the beauty of it."), ADD("toilet_paper"), HIDE("toilet_paper_roll")]),
    I("talk", M("I'm not that lonely.")),
], color=ITEMC))

objects.append(obj("toothpaste_tube", "Toothpaste", "A squeezed tube of toothpaste.", 571, 284, 14, 14, [
    I("look", M("A flattened tube of prison toothpaste. Gritty. Used for teeth, sticking posters up and, in an emergency, everything else.")),
    I("hand", [M("I take the toothpaste. Gritty stuff. Mildly abrasive, my old boss would've said. He cleaned battery terminals with it."), ADD("toothpaste"), HIDE("toothpaste_tube")]),
    I("talk", M("\"Minty.\" Barely.")),
], color=ITEMC))

objects.append(obj("vent_grille", "Floor Grille", "A rusted iron grille at the foot of the back wall.", 431, 427, 103, 79, [
    I("look", M("A rusted iron grille at floor level, four bolt heads, and around it the mortar's crumbling like old cake. Somebody started on it a long time ago."), [ST("vent_grille", "bolted"), INV("cell")]),
    I("look", M("The grille. Four bolts. In the dark I can hear the crawlspace breathing behind it. A saw on these bolts would ring down the whole tier like a church bell, though, unless something louder covered it."), [ST("vent_grille", "bolted")]),
    I("look", M("The grille sits in its hole, cut clean through. From the door it looks bolted. From here it looks like a door."), [ST("vent_grille", "cut")]),
    I("look", M("A black square into the crawlspace. The 2 a.m. count shines a light on every bunk; whoever's in mine had better look asleep."), [ST("vent_grille", "open")]),
    I("hand", M("Solid. Four bolts, and the old mortar crumbles under my nail. Bolts are the problem. Bolts need cutting."), [ST("vent_grille", "bolted")]),
    I("hand", M("Kroll walks past every ten minutes in daylight. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    I("hand", [M("I lift the cut grille out and lean it against the wall. Cold air pours out of the dark. It smells like river."), SS("vent_grille", "open"), SHOW("grille_hole")], [ST("vent_grille", "cut")]),
    I("hand", [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."), ENTER_CHASE], [ST("vent_grille", "open"), ST("bunk", "dummy")]),
    I("hand", DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain."), [ST("vent_grille", "open")]),
    I("move", [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."), ENTER_CHASE], [ST("vent_grille", "open"), ST("bunk", "dummy")]),
    I("move", DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain."), [ST("vent_grille", "open")]),
    I("move", M("Not with Kroll strolling past. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    I("move", M("It's cut. I need to lift it out first."), [ST("vent_grille", "cut")]),
    I("move", M("Through four bolts and a grille? Not without cutting something first.")),
    I("talk", M("I whisper into the grille. The crawlspace whispers back. It's the pipes. I hope it's the pipes.")),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="wrapped_blade"),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="hacksaw_blade"),
    I("use_item", M("I try it bare and the blade bites my palm. I need something wrapped round it for a grip."), item="hacksaw_blade"),
    I("use_item", [M("Preacher flushes. Flushes again. The pipes bang like a steel band, and under the racket I saw. Flush, saw, flush, saw, for an hour and a half."),
                   M("The last bolt goes with a tiny ping, and the grille is free in its frame."),
                   SS("vent_grille", "cut"), SCORE("grille_cut", 2),
                   IF([ST("bunk", "dummy")], [DELAY(6, [M("Kroll's light stops on my bunk. Longer than usual. \"Sleep tight, Mulvaney.\" It moves on. The dummy didn't blink. Neither did I.")])])], [ST("vent_grille", "bolted"), F("cover")], item="wrapped_blade"),
    I("use_item", DIE("Ring of Steel", "One stroke of a hacksaw on a steel bolt at 1 a.m. rings down the tier like a church bell. Sergeant Kroll was at your door before the second. Get somebody to make a racket first: a man who can flush on command, for instance."), [ST("vent_grille", "bolted")], item="wrapped_blade"),
    I("use_item", M("It's already cut."), item="wrapped_blade"),
    I("use_item", M("The spork bends against the bolts like it's apologising."), item="bent_spork"),
], state="bolted"))

objects.append(obj("grille_hole", "Hole in the Wall", "A black square into the crawlspace.", 521.2, 600, 222, 107, [
    I("look", M("A black square into the crawlspace. Cold air, the smell of the river, and the pipes ticking.")),
    I("hand", [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."), ENTER_CHASE], [ST("bunk", "dummy")]),
    I("hand", DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain.")),
    I("move", [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."), ENTER_CHASE], [ST("bunk", "dummy")]),
    I("move", DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain.")),
    I("talk", M("\"Anybody down there?\" Just the river, very far off.")),
], visible=False, color=NAV, sprite={"file": "sprites/grille_open.png", "frame_width": 445, "frame_height": 285, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 0.5}))

objects.append(obj("toilet", "Toilet", "A stainless-steel toilet and sink in one unit.", 604, 370, 94, 202, [
    I("look", M("A stainless-steel toilet and sink, all in one, so you can wash your hands where you... yes. The pipes behind it run right into the cell next door."), [ST("toilet", "full")]),
    I("look", M("The bowl's bailed dry. Down the pipe I can hear Preacher humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry"), F("met_preacher")]),
    I("look", M("The bowl's bailed dry. Down the pipe, someone next door is humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry")]),
    I("hand", [M("I flush. It roars like a jet engine and refills itself. Fine."), SS("toilet", "full")], [ST("toilet", "dry")]),
    I("hand", M("I flush. The whole tier hears it. Somewhere, someone flushes back. Nobody understands what anyone is saying.")),
    I("talk", M("I say hello into the bowl. The water says \"blub\". The water is in the way."), [ST("toilet", "full")]),
    I("talk", [M("I put my head down to the dry bowl. \"Hello? Anybody down there?\""),
               M("A slow voice comes up the pipe, warm as a radiator: \"Well, now. The new man found the phone. Abel Tate, son. They call me Preacher.\""),
               M("\"That was my cell you're in, my first six years. Mind the grille. I did some work on it. There's old tunnels under us, son.\""),
               M("\"I need out, Preacher.\" A long pause, a cough. \"Then make a line, son: a good long thread and a weight. Drop it under your door. I'll tie something on.\""),
               SF("met_preacher"), SCORE("met_preacher", 1)], [ST("toilet", "dry"), NF("met_preacher")]),
    I("talk", DLG("Preacher's voice comes up the pipe. \"Go on, son.\"", [
        CH("Cover me tonight. I'm cutting the grille.", [M("\"Lord. All right. I'll flush every minute till my arm falls off. These pipes'll sing like Sunday.\""),
            IF([NHAS("white_king")], [M("\"And son. Take the white king off my old board. When you're out, hold it up for Birdie. He'll know the white side won.\" I pocket it."), ADD("white_king")]),
            M("\"Go on.\" The first flush roars. The pipes bang."), SF("cover"), SCORE("cover", 1)],
           [INV("cell_night"), NF("cover"), ST("vent_grille", "bolted"), ANY(HAS("wrapped_blade"), HAS("hacksaw_blade"))]),
        CH("What's the plan?", [IF([NF("kite_received")], [M("\"A line, son. A long thread, a weight. Under your door. Then wait.\"")],
            [IF([NF("kite_read")], [M("\"Read my kite against the Good Book. Chapter, verse, word. You got time.\"")],
            [IF([NF("order_sent")], [M("\"Write what you need, son. A man can borrow a pencil, if he's friendly with the cart.\"")],
            [IF([NF("bribed")], [M("\"Every guard in this place wants something. Dunleavy wants it worse. Listen when they think you're furniture.\"")],
            [IF([NF("sock_got")], [M("\"Birdie's patient. That camera's lazy. And you're the clever one, son.\"")],
            [M("\"You got the sock? Then it's a matter of nerve, son. And me, flushing like a fool. And when you're down there: left. Always left.\""),
             M("\"I stoked that boiler house as a trusty, years back. They never shut the right side off. Too cheap, and too scared.\"")])])])])])]),
        CH("Tell me about this cell.", [M("\"Built 1911, for the madhouse. Steam tunnels under everything, boiler house to the river. Bricked up the doors in '58 and forgot.\""),
            M("\"My fourth year in here I got the mortar soft round that grille with a spoon and a lot of spit. Then they moved me next door. Somebody ought to use my hole, son.\"")]),
        CH("What are you in for?", [M("\"A man hurt my sister, son. I was quicker than the law. Thirty-one years, and I'd still be quicker.\""),
            M("\"The Hole? They keep me here 'cause I keep walking out of everywhere else. On paper.\"")]),
        CH("Who's Birdie?", [M("\"My sister's boy. Six when they put me in. Flies his little machine like it's a kite now. Patient boy.\"")], [F("order_sent")]),
        CH("Why help me?", [M("\"Thirty-one years. I'm too old to crawl and too stubborn to die in here without winning something.\""),
            M("\"Birdie's flying machines over prison walls for his old uncle. Least I can do is give him somebody worth flying for.\"")]),
        CH("That's all for now.", [M("\"Go with God, and go quiet.\"")]),
    ]), [ST("toilet", "dry")]),
    I("use_item", [M("I bail the bowl with the cup, scoop by scoop, into the sink. Gross. Effective. Without the water in the way, the pipe carries every sound from next door: someone humming a hymn, and a slow cough."), SS("toilet", "dry"), SCORE("bail", 1)], [ST("toilet", "full")], item="styrofoam_cup"),
    I("use_item", M("It's already dry."), item="styrofoam_cup"),
    I("use_item", M("I am not flushing my only roll of toilet paper. It has a destiny."), item="toilet_paper"),
], state="full"))

objects.append(obj("sink", "Sink", "The little steel sink on top of the toilet unit.", 604, 326, 74, 44, [
    I("look", M("A push-button tap that runs for exactly three seconds, cold.")),
    I("hand", M("I splash my face. Three seconds of cold water. Today's highlight.")),
    I("talk", M("I gargle a hymn. Preacher gargles back."), [F("met_preacher")]),
    I("talk", M("I gargle a hymn. Somewhere next door, someone gargles back.")),
    I("use_item", [M("I soak the roll under the tap till it's a grey sludge that holds its shape. Papier-mâché, Hole edition."), REM("toilet_paper"), ADD("wet_paper")], item="toilet_paper"),
    I("use_item", M("Wetting it again won't help. It needs something to bind it."), item="wet_paper"),
], color="rgba(160,200,220,0.35)"))

objects.append(obj("cell_mirror", "Steel Mirror", "A polished-steel mirror bolted over the sink.", 611, 188, 62, 114, [
    I("look", M("Polished steel, not glass: glass is a weapon. My face looks back, blurry and tired. Somebody's going to have to look this tired in my bunk.")),
    I("hand", M("Bolted flush to the wall, no screw heads. This one's going nowhere. Maybe somebody else's isn't.")),
    I("talk", M("\"You can do this.\" The mirror is unconvinced.")),
    I("use_item", M("No screws to turn. Whoever hung this one did it properly."), item="bent_spork"),
]))

objects.append(obj("ceiling_light", "Caged Light", "A bulb in a steel cage.", 444, 9, 76, 61, [
    I("look", M("A bulb in a cage. Live wires run in behind it. Live wires and wet hands: pass.")),
    I("hand", M("Hot. And caged. And wired to a building that would love to electrocute me.")),
    I("talk", M("\"Could you be a little less fluorescent?\" It could not.")),
    I("use_item", DIE("Lights Out, Permanently", "You poked a bent spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone."), item="bent_spork"),
    I("use_item", DIE("Lights Out, Permanently", "You poked a spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone."), item="spork"),
]))

objects.append(obj("left_wall", "Left Wall", "The wall I share with D-13.", 0, 60, 235, 180, [
    I("look", M("The wall I share with D-13. Somebody on the other side coughs at night, like a man with all the time in the world.")),
    I("hand", [M("I knock twice. Two knocks come back. Preacher's still there. So am I."), SF("knocked")], [F("met_preacher")]),
    I("hand", [M("I knock three times. Three knocks come back. Then a muffled voice: \"Use the phone, son. Bail your bowl.\""), SF("knocked")]),
    I("talk", M("\"Hello?\" Through a foot of 1911 concrete: \"...bowl...\" Then nothing.")),
], color=NAV))

# ── THE YARD ─────────────────────────────────────────────────────────────
PATDOWN = IF([F("sock_got")], [M("At the gate Dunleavy pats me down like he's dusting a shelf. He doesn't look at my socks. He doesn't look at anything.")], [M("Dunleavy pats me down and walks me back to the Hole.")])
objects.append(obj("yard_gate", "Cage Gate", "The cage's gate, and Dunleavy outside it.", 35, 155, 132, 515, [
    I("look", M("The gate. Dunleavy's outside it, leaning on the fence, smoking slow. He's not looking at me. That's the point."), [F("bribed")]),
    I("look", M("The gate, and Dunleavy beyond it, watching me the way you'd watch a dog you've been told bites.")),
    I("move", [PATDOWN, *TO_EVENING, VIEW("cell")]),
    I("hand", M("I rattle the gate. Locked. Walking back to it means my hour's over, and I'm not done.")),
    *[I("use_item", M("Not out here, with the camera on us. Mornings, through the slot."), item=x) for x in ("stamp_book", "ruiz_marker")],
    I("talk", M("\"Twenty minutes, Mulvaney. I said twenty.\" He doesn't turn round."), [F("bribed")]),
    I("talk", M("\"Got something to say, say it to the camera.\"")),
], color=NAV, label="Gate (back)"))

objects.append(obj("yard_camera", "Camera", "A security camera on a pole.", 555, 117, 69, 342, [
    I("look", M("A camera on a pole. It swings toward me, holds, then swings away to the wall, then back, all day long. I'd hate to be on the wrong end of it when I'm doing something interesting.")),
    I("look", M("Right now it's staring straight at me. I smile. Nobody smiles back."), [{"type": "cycle_is", "cycle": "camera_sweep", "phase": "watching"}]),
    I("hand", M("It's outside the cage and up a pole. Which is the whole idea.")),
    I("talk", M("\"Morning, camera.\" It whirs. That's either hello or a report.")),
    I("use_item", M("Flash the camera? That's how you lose a yard. The pines are where the mirror talks."), item="steel_mirror"),
], color="rgba(220,90,90,0.40)"))

objects.append(obj("treeline", "Treeline", "Pines and marsh beyond the wall.", 202, 183, 586, 126, [
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Somewhere in there, if Preacher's right, Birdie is waiting."), [F("order_sent")]),
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Freedom, a quarter mile off, with a wall in the way.")),
    I("hand", M("It's a quarter mile away and there's a wall in between. I can wave.")),
    I("talk", M("I whistle. A heron takes off. That's not who I meant.")),
    I("use_item", M("Not with Dunleavy watching me like a dog he's been told bites. He's got to be looking somewhere else."), [NF("bribed")], item="steel_mirror"),
    I("use_item", M("Flash at who? Nobody out there knows to look. Not yet. I need to get word out first."), [NF("order_sent")], item="steel_mirror"),
    I("use_item", M("Birdie's done his part. No sense lighting up the yard twice."), [F("sock_got")], item="steel_mirror"),
    I("use_item", M("I've signalled. Now the sock's up there on the roof, waiting."), [F("drone_dropped")], item="steel_mirror"),
    I("use_item", M("Something flashed back from the pines. Now I wait."), [F("signal_sent"), NF("drone_dropped")], item="steel_mirror"),
    I("use_item", DIE("Lights, Camera, Lockdown", "You flashed a signal mirror straight down the lens of a security camera. Somewhere a monitor lit up like the Fourth of July. The yard closed, and so did the plan. Watch the camera: it looks at you, then it looks away."), [{"type": "cycle_is", "cycle": "camera_sweep", "phase": "watching"}], item="steel_mirror"),
    I("use_item", [M("The camera's facing the wall. I catch the sun in the mirror and flick it at the pines. Once. Twice. Three times. Nothing. Then, from the trees: a tiny flash, back."),
                   SF("signal_sent"), SCORE("signal", 3),
                   DELAY(3, [M("A buzz like an angry wasp. A black drone skims the razor wire, hangs over the cage, and lets go of something. Thump: a knotted grey sock lands on the mesh roof. The drone's already gone."),
                             SHOW("drone"), SF("drone_dropped")]),
                   DELAY(5, [HIDE("drone"), SHOW("sock_on_roof")])], item="steel_mirror"),
]))

objects.append(obj("cage_roof", "Mesh Roof", "Chain-link across the top of the cage.", 0, 0, 960, 85, [
    I("look", M("Chain-link across the top of the cage, so nobody climbs out. Or so nothing drops in. Thanks, architects."), [NF("drone_dropped")]),
    I("look", M("Chain-link and pigeons. Birdie's delivery is down my jumpsuit leg."), [F("sock_got")]),
    I("look", M("A grey sock lies on the mesh, knotted at the top and bulging. Just out of reach.")),
    I("hand", M("I jump. I miss. I'm forty.")),
    I("talk", M("\"Down here.\" The roof does not oblige.")),
    I("use_item", [M("I thread the hook up through the mesh, snag the knot, and work it to the edge. The sock flops through a gap into my hands: two hacksaw blades, a penlight and a folded map, hand-drawn. I stuff it all down my jumpsuit leg."),
                   HIDE("sock_on_roof"), ADD("hacksaw_blade"), ADD("penlight"), ADD("tunnel_map"), SF("sock_got"), SCORE("sock", 3)], [F("drone_dropped"), NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), [F("drone_dropped"), NF("sock_got")], item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), [F("drone_dropped"), NF("sock_got")], item="bent_spork"),
    *[I("use_item", M("Nothing up there but sky and pigeons."), item=x) for x in ("hook_line", "fishing_line")],
], color="rgba(200,200,200,0.25)"))

objects.append(obj("sock_on_roof", "Sock", "A knotted grey sock on the mesh roof.", 420, 20, 90, 50, [
    I("look", M("A grey tube sock, knotted and bulging, lying on the mesh. Birdie's delivery.")),
    I("hand", M("I jump. I miss. Forty-year-old knees file a complaint.")),
    I("talk", M("\"Come to Papa.\" It does not.")),
    I("use_item", [M("I thread the hook up through the mesh, snag the knot, and work it to the edge. The sock flops through a gap into my hands: two hacksaw blades, a penlight and a folded map, hand-drawn. I stuff it all down my jumpsuit leg."),
                   HIDE("sock_on_roof"), ADD("hacksaw_blade"), ADD("penlight"), ADD("tunnel_map"), SF("sock_got"), SCORE("sock", 3)], [NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), item="bent_spork"),
], visible=False, color=ITEMC))

objects.append(obj("drone", "Drone", "A small black drone.", 400, 60, 120, 60, [
    I("look", M("A black quadcopter, buzzing like a wasp. Birdie's bird.")),
    I("hand", M("Gone before I can even reach up.")),
    I("talk", M("\"Thank you!\" I whisper. It's already gone.")),
], visible=False, color=PERSON))

def YARD_PREACHER_DLG(prompt):
    return DLG(prompt, [
        CH("Tell me about the camera.", [M("\"That camera's got a lazy eye, son. Spend a minute watching it, you'll see.\"")]),
        CH("Where's Birdie?", [M("He points at the pines with his eyes. \"In there. Patient boy. Gets it from his uncle.\"")], [F("order_sent")]),
        CH("How do I get Dunleavy to look away?", [M("\"Every guard in this place wants something, son. Dunleavy wants it worse. And guards talk like we're furniture.\"")], [F("kite_read"), NF("bribed")]),
        CH("Nice day.", [M("\"Every day's a nice day you're still breathing, son.\"")]),
    ])
objects.append(obj("preacher_yard", "Preacher", "An old man in the next cage.", 800, 250, 150, 400, [
    I("look", M("Preacher, in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war."), [F("met_preacher")]),
    I("look", M("An old man in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war.")),
    I("hand", M("I put my hand to the fence. He puts his to the other side. Neither of us says anything about it.")),
    I("talk", M("The old man in the next cage squints at me. \"New man in D-14? Bail your bowl, son. Pipes carry. We'll talk proper.\""), [NF("met_preacher")]),
    I("talk", [SF("yard_met"), YARD_PREACHER_DLG("Preacher squints at me through two fences. \"So that's the face that goes with the voice.\"")], [NF("yard_met")]),
    I("talk", YARD_PREACHER_DLG("Preacher nods through the wire. \"Son.\"")),
], color=PERSON))

objects.append(obj("yard_drain", "Drain Grate", "A small iron drain in the cage floor.", 440, 606, 87, 52, [
    I("look", M("A drain. Four-inch holes. Don't think it. I'm not that thin, and neither is anyone.")),
    I("hand", M("Welded shut. And full of cigarette butts.")),
    I("talk", M("\"Anybody down there?\" A rat's echo says no.")),
]))

objects.append(obj("dandelion", "Dandelion", "A dandelion in a crack.", 255, 480, 62, 85, [
    I("look", M("A dandelion, growing out of a crack in the concrete. Doing time like the rest of us, and blooming anyway.")),
    I("hand", M("I leave it be. It's the only other thing up here that grew where it wasn't supposed to.")),
    I("talk", M("\"Keep going, kid.\"")),
], color="rgba(240,220,60,0.45)"))

objects.append(obj("basketball", "Basketball", "A deflated basketball.", 760, 500, 58, 76, [
    I("look", M("A basketball, flat as a pancake. There's no hoop. There's never been a hoop. Somebody's idea of a joke, or of rehabilitation.")),
    I("hand", M("I dribble it. It goes \"fwump\" and stays on the floor.")),
    I("talk", M("\"Nice dribble,\" I tell it. It does not dribble.")),
], color="rgba(220,120,60,0.40)"))

# ── THE SHOWERS ──────────────────────────────────────────────────────────
objects.append(obj("shower_bars", "Bars", "The stall's barred door, and the guards outside.", 788, 20, 172, 680, [
    I("look", [M("Through the bars, Dunleavy and Kroll, with their backs to me. I keep my head down and my ears open."),
               M("Kroll, low: \"...three hundred, Dunleavy? To RUIZ? You know what Ruiz does to people who are late?\""),
               M("Dunleavy: \"Friday. I'll have it Friday. I'll have it somehow.\""),
               M("Three hundred dollars by Friday. A tired man who needs money is a man who might look the other way."),
               SF("knows_debt"), SCORE("debt", 2)], [NF("knows_debt")]),
    I("talk", [M("I keep my mouth shut and my ears open. Through the bars, Dunleavy and Kroll have their backs to me."),
               M("Kroll, low: \"...three hundred, Dunleavy? To RUIZ? You know what Ruiz does to people who are late?\""),
               M("Dunleavy: \"Friday. I'll have it Friday. I'll have it somehow.\""),
               M("Three hundred dollars by Friday. A tired man who needs money is a man who might look the other way."),
               SF("knows_debt"), SCORE("debt", 2)], [NF("knows_debt")]),
    I("look", M("Kroll, to Dunleavy: \"You look rested. Pay somebody off?\" Dunleavy says nothing, very loudly."), [F("bribed")]),
    I("look", M("Dunleavy, staring at his phone like it owes him money. Kroll, staring at me like I do.")),
    I("talk", M("\"Ten minutes, Mulvaney. Wash, don't talk.\"")),
    I("move", [M("\"Time.\" Cuffs through the bars, the walk back down the tier, and the door bangs shut behind me."), *TO_EVENING, VIEW("cell")]),
    I("hand", M("I wrap my hands round the bars. Kroll taps my knuckles with his keys. I let go.")),
    *[I("use_item", M("With Kroll standing right beside him? Not a chance."), item=x) for x in ("stamp_book", "ruiz_marker")],
], color=NAV, label="Bars (back)"))

objects.append(obj("shower_head", "Shower", "A push-button shower head.", 430, 80, 100, 300, [
    I("look", M("A push-button shower: thirty seconds of water per push, either boiling or freezing, never anything in between. Steam rolls off the tiles.")),
    I("hand", M("I push the button. Thirty seconds of scalding rain. I'm cleaner than I've been in a week, and twice as pink.")),
    I("talk", M("I sing in the shower. \"Jailhouse Rock.\" Kroll bangs the bars. Critics.")),
]))

objects.append(obj("shower_drain", "Drain", "A round floor drain.", 446, 606, 74, 44, [
    I("look", M("A floor drain, and caught in its grate, a big clump of dark hair from a hundred men's showers. Disgusting. Also exactly the colour of mine."), [NF("hair_taken")]),
    I("look", M("A drain. Clean, now. You're welcome, Saltmarsh.")),
    I("hand", [M("I peel the clump of hair out of the grate. It comes away in one horrible piece. I hold my breath and pocket it. Ugh. Ugh. Necessary. Ugh."), ADD("hair_clump"), SF("hair_taken")], [NF("hair_taken")]),
    I("hand", M("Once was enough. Once was more than enough.")),
    I("talk", M("I am not talking to a drain. I have standards. They're low, but I have them.")),
], color=ITEMC))

objects.append(obj("soap_on_dish", "Soap", "A fresh bar of white soap in the dish.", 567, 315, 56, 40, [
    I("look", M("A fresh bar of soap, white and brick-shaped, the kind Shoes leaves in every stall.")),
    I("hand", [M("I take the soap. Shoes stocks these by the case. Nobody will miss one, and one is all a head needs."), ADD("soap_bar"), HIDE("soap_on_dish"), SF("soap_taken")]),
    I("talk", M("\"Don't drop the... no. Not doing that joke.\"")),
], color=ITEMC))

objects.append(obj("soap_dish", "Soap Dish", "A small steel soap dish.", 567, 315, 56, 40, [
    I("look", M("A steel soap dish, and in it a fresh bar of soap."), [NF("soap_taken")]),
    I("hand", [M("I take the soap. Shoes stocks these by the case. Nobody will miss one, and one is all a head needs."), ADD("soap_bar"), HIDE("soap_on_dish"), SF("soap_taken")], [NF("soap_taken")]),
    I("look", M("An empty soap dish. Shoes will fill it again on Thursday.")),
    I("hand", M("Empty. Even the soap got out.")),
    I("talk", M("I've got nothing to say to a dish. It's got nothing to say back. We understand each other.")),
]))

objects.append(obj("shower_mirror", "Loose Mirror", "A small steel mirror hanging by one screw.", 701, 159, 59, 164, [
    I("look", M("A little steel mirror, hanging crooked by its last screw. Somebody got three out with their fingernails. The fourth won the argument.")),
    I("hand", M("One screw holds it. My fingernails won't turn it. I need something flat and stiff.")),
    I("talk", M("\"Mirror, mirror, on the wall...\" It wobbles. That's as far as it gets.")),
    I("use_item", M("The spork's too flimsy straight. If it were folded double, it'd make a decent screwdriver."), item="spork"),
    *[I("use_item", [M(f"{opening} fits the screw slot. A quarter turn, a squeak, another, and the mirror drops into my hand."),
                     M("Polished steel, the size of a paperback, and it throws the light like a signal lamp. Into the jumpsuit it goes."),
                     ADD("steel_mirror"), HIDE("shower_mirror"), SHOW("mirror_gone"), SF("mirror_taken"), SCORE("mirror", 2)], item=x)
      for x, opening in (("bent_spork", "The folded spork handle"), ("hook_line", "The spork on the end of my line"))],
], color=ITEMC))

objects.append(obj("mirror_gone", "Screw Holes", "Where the mirror used to hang.", 732.5, 376.7, 85, 177, [
    I("look", M("A pale square of tile and four screw holes where the mirror used to hang. Nobody looks at a wall in a shower. I'm counting on it.")),
    I("hand", M("Nothing left to unscrew.")),
    I("talk", M("\"You won't be missed.\" The tiles agree.")),
], visible=False, sprite={"file": "sprites/mirror_gone.png", "frame_width": 170, "frame_height": 355, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 0.5}))

objects.append(obj("mop_cart", "Mop Bucket", "Shoes's mop bucket on wheels.", 150, 262, 153, 399, [
    I("look", M("Shoes's mop bucket, with a mop that has seen things. The water's grey and has seen things too.")),
    I("hand", M("I give it a push. It squeaks across the tiles and bumps the wall. Kroll looks round. I look innocent. I'm very good at looking innocent; I had a whole trial's practice.")),
    I("talk", M("\"Long day?\" The mop drips. Yes.")),
]))

objects.append(obj("shower_fan", "Extractor Fan", "A fan behind bars, high on the wall.", 61, 28, 101, 158, [
    I("look", M("A barred window with an extractor fan, turning slow, sucking steam out into the sky. Even the steam gets out of here before I do.")),
    I("hand", M("Twelve feet up, barred and spinning. No.")),
    I("talk", M("\"Take me with you.\" The fan hums. It's heard that one before.")),
]))

# ── THE PIPE CHASE ───────────────────────────────────────────────────────
WIN = [M("I crawl out of the outfall pipe into the reeds and the cold. The sky over the marsh is going grey. A buzz overhead: the drone circles me once and dips."),
       IF([HAS("white_king")], [M("I find the bread king in my pocket and hold it up so the drone's camera can see it. Tell him, kid. The white side won.")]),
       M("First thing out here, after a cheeseburger: find my brother and tell him we're even."),
       M("Behind me, faint across the water, the six o'clock count siren starts to wail. One short. Sorry, Sergeant."),
       DELAY(6, [{"type": "game_over", "result": "win", "title": "Free",
                   "reason": "Gus Mulvaney walked out of the Hole through a 1911 steam tunnel. Behind him, an old man flushed a toilet for an hour and a half, and for once in thirty-one years, Preacher won something. So did you."}])]
objects.append(obj("chase_dark", "Darkness", "Pitch black.", 0, 0, 960, 720, [
    I("look", M("Black. Total. I can hear pipes ticking, water dripping, and far off, something hissing like a kettle the size of a house.")),
    I("hand", M("I feel my way along a pipe. It's warm, then wet, then I bang my head. I'm not going anywhere blind.")),
    I("move", M("I'm not crawling anywhere I can't see. I'll find the way back through the wall and that's it.")),
    I("talk", M("\"Hello?\" Hello. Hello. Hello. The echo's huge. So is the dark.")),
    I("use_item", [M("Click. The penlight's beam swings round a brick tunnel. Sweating pipes. To the left, an old iron gate with a padlock, and beyond it a cold draught and, very faint, grey light. To the right, steam, and an orange glow."), SF("chase_lit"), SCORE("lit", 1), VIEW("chase")], item="penlight"),
], color="rgba(0,0,0,0.85)", label="Darkness (use the penlight)"))

objects.append(obj("chase_hole", "Way Back", "The hole back into my cell.", 60, 430, 85, 155, [
    I("look", M("The square of my cell, behind me, striped by the floodlight. I'm not going back. Probably.")),
    I("move", [M("I wriggle back through the wall into D-14. The dummy doesn't look up."), VIEW("cell_night")]),
    I("hand", [M("I wriggle back through the wall into D-14. The dummy doesn't look up."), VIEW("cell_night")]),
    I("talk", M("\"Preacher?\" Faint, through the pipes: a flush. A thumbs-up, in plumbing.")),
], color=NAV, label="← Cell"))

objects.append(obj("left_gate", "Iron Gate", "A rusted gate across the left passage.", 225, 150, 225, 400, [
    I("look", M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, the brick passage runs down toward cold air and the smell of the river."), [ST("left_gate", "locked")]),
    I("look", M("The gate hangs open. The passage beyond slopes down toward the river, and the grey light at the end of it is getting stronger.")),
    I("hand", M("Padlocked. I rattle it. A shower of rust and a very old bat. No give."), [ST("left_gate", "locked")]),
    I("move", M("The gate's padlocked. The padlock's older than my grandfather, and a lot harder to argue with."), [ST("left_gate", "locked")]),
    I("move", WIN),
    I("hand", WIN),
    I("use_item", M("Left: the river, and a little sun. Right: a fire, and NO, underlined twice. Left it is."), item="tunnel_map"),
    I("talk", M("I whisper \"thank you\" to whoever built a tunnel to the river in 1911.")),
    I("use_item", [M("The blade bites into rust. Ten minutes, and the padlock's shackle drops into the dark with a clank. The gate groans open."), SS("left_gate", "open"), SHOW("gate_open"), SCORE("padlock", 1)], [ST("left_gate", "locked")], item="wrapped_blade"),
], state="locked", color=NAV, label="Left: gate"))

objects.append(obj("gate_open", "Open Gate", "The gate, swung open.", 341.2, 656.7, 267, 410, [], visible=False,
    sprite=dict({"file": "sprites/gate_open.png", "frame_width": 535, "frame_height": 820, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 0.5}, pass_through=True)))

objects.append(obj("right_passage", "Right Passage", "A hot, hissing tunnel lit orange.", 527, 122, 240, 497, [
    I("look", M("Heat. Hiss. An orange glow and a pressure gauge with its needle well into the red. Birdie's map has a little fire drawn here, and an X through it.")),
    I("hand", M("The pipe at the entrance is hot enough to fry an egg. Two eggs.")),
    I("move", DIE("Steam Bath", "You took the right-hand tunnel toward the glow. The asylum's boiler house was never shut off, and a 1911 steam valve chose that moment to remember its job. Read the map: left, toward the river.")),
    I("talk", M("The tunnel hisses back. I don't speak boiler, but I know a threat when I hear one.")),
    I("use_item", M("Birdie's map has a fire drawn here, and NO, underlined twice. I believe the map."), item="tunnel_map"),
], color="rgba(230,120,40,0.35)", label="Right: glow"))

objects.append(obj("chase_pipes", "Pipes", "Sweating iron pipes.", 440, 0, 120, 180, [
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, an old man is flushing for me."), [F("cover")]),
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, Preacher's asleep. He's earned it.")),
    I("hand", M("Warm. I give them two knocks. Two knocks come back.")),
    I("talk", M("\"Thank you, Preacher.\" The pipes gurgle. Close enough.")),
]))


# ── THE CHOW HALL (step-down: three evening meals) ──────────────────────
LEAVE_CHOW = [M("The bell. Trays up, one line, through the detector. The CO wands my pockets for kitchen steel and waves me on. The long walk back, and D-14's door bangs shut. Back to the quiet."), VIEW("cell")]
BEEP = DIE("Beep Beep", "The metal detector at the chow hall door sang like a choir, and the CO found the kitchen's steel on you in about four seconds. The step-down program ended there, and so did your privileges. Kitchen steel stays in the chow hall.")
objects.append(obj("metal_detector", "Metal Detector", "A walk-through metal detector at the door.", 767, 145, 183, 250, [
    I("look", M("A walk-through metal detector at the only door, a CO beside it with a wand. Since the spoons went missing, they check every man going out for kitchen steel.")),
    I("move", BEEP, [ANY(HAS("steel_spoon"), HAS("pie_tin"))]),
    I("hand", M("Not yet. Once I walk through, I'm leaving, and right now this thing would sing."), [ANY(HAS("steel_spoon"), HAS("pie_tin"))]),
    I("hand", M("Through there is the long walk back. I'll go when I'm ready.")),
    I("move", LEAVE_CHOW),
    I("talk", M("\"Evening, officer.\" \"Keep walking, Mulvaney.\"")),
], color=NAV, label="Detector (back)"))

objects.append(obj("serving_line", "Serving Line", "The steam table, and Shoes behind it.", 331, 298, 412, 204, [
    I("look", M("The serving line: steam trays, a sneeze guard nobody has ever sneezed on politely, and Shoes in a hairnet, waving a ladle like a conductor.")),
    I("hand", M("I take a tray. Chili mac. It's mostly mac. The chili is a rumour.")),
    I("talk", {"type": "random_message", "messages": [
        "Shoes, out of the side of his mouth: \"Corner table's Ruiz. Runs the book. Half the COs owe him. Don't sit there unless you've got something he wants.\"",
        "Shoes: \"Big fella at the left table is Tank. Give Tank your cornbread. Everybody gives Tank their cornbread.\"",
        "Shoes: \"Detector by the door's new. They lost a whole drawer of spoons. Now they wand you for kitchen steel.\""]}),
]))

objects.append(obj("kitchen_door", "Kitchen Door", "A swinging door with a porthole.", 75, 169, 126, 300, [
    I("look", M("The kitchen door, with a porthole window greasy enough to fry on. Through it: steam, knives on chains, and a cook singing opera.")),
    I("hand", M("A CO by the wall clears his throat. I let go of the door like it's hot. It is, a bit.")),
    I("move", M("Inmates on step-down don't go in the kitchen. That's the deal, and the CO's face says it twice.")),
    I("talk", M("Through the porthole, the cook hits a high note. I applaud. He bows.")),
]))

objects.append(obj("dish_cart", "Dish Cart", "A cart of stacked aluminium pie tins.", 209, 300, 122, 197, [
    I("look", M("A cart of aluminium pie tins, stacked and scrubbed so shiny you could signal a ship with one. Which is a thought.")),
    I("hand", [M("I slide a pie tin under my shirt. Cold, shiny, and very, very metal. The detector by the door is going to love this."), ADD("pie_tin")], [NHAS("pie_tin")]),
    I("hand", M("One's plenty. One might already be one too many.")),
    I("talk", M("\"Lemon meringue, Thursdays?\" The cart doesn't know. Nobody knows.")),
    I("use_item", [M("I slide the tin back onto the stack. Nobody saw. Probably."), REM("pie_tin")], item="pie_tin"),
]))

objects.append(obj("left_table", "Steel Table", "A steel table bolted to the floor.", 0, 511, 328, 201, [
    I("look", M("A steel table, bolted down, with stools bolted down, and somebody's spoon left behind on it. A real steel spoon, not a spork. In here that's jewellery."), [NHAS("steel_spoon"), NF("spoon_gone")]),
    I("look", M("A steel table, bolted down. Tank's table. Everything on it is Tank's, including, if he decides so, me.")),
    I("hand", [M("I palm the spoon. Real steel. Preacher did his mortar with one of these. Getting it past that detector is another story."), ADD("steel_spoon"), SF("spoon_gone")], [NF("spoon_gone")]),
    I("hand", M("I wipe the table. Old habits.")),
    I("talk", M("I say grace. Tank stares. I add a line about Tank.")),
    I("use_item", [M("I set the spoon back on the table, casual, like I was admiring the craftsmanship."), REM("steel_spoon"), SF("spoon_gone", "false")], item="steel_spoon"),
]))

objects.append(obj("tank", "Tank", "A very large man at the left table.", 105, 394, 125, 131, [
    I("look", M("Tank: six-foot-six, arms like the pipes in my wall, and a stack of cornbread in front of him donated by everyone with sense.")),
    I("hand", M("I am not touching Tank. Nobody touches Tank.")),
    I("talk", [M("Tank leans over. \"Your neighbour. The old man. Took care of me my first year. You get him something nice.\" Then he takes my cornbread again."), SF("tank_told")], [F("tank_fed"), NF("tank_told")]),
    I("talk", M("Tank nods. We're square."), [F("tank_fed")]),
    I("talk", DLG("Tank looks at my tray. Then at me. \"That your cornbread?\"", [
        CH("\"It's your cornbread, Tank.\"", [M("I slide it over. Tank nods once. In here that's a friendship. I'll take it."), SF("tank_fed")]),
        CH("\"Get your own.\"", [DIE("Food Fight", "You told Tank to get his own cornbread. Tank got his own cornbread, and then he got yours, and then you woke up in the infirmary with thirty more days in the Hole. Everybody gives Tank their cornbread.")]),
        CH("\"Look! A guard!\"", [M("Tank doesn't look. Tank laughs, a sound like a truck starting, and takes the cornbread anyway. Fair.")]),
    ])),
], color=PERSON))

import copy
RUIZ_RADIO = [M("I hand him Shoes's little radio. Sorry, Shoes. I'll owe you a saxophone. Ruiz clicks it on and closes his eyes for a whole bar."),
              M("Then he tears a page out of the notebook and hands it to me. \"Dunleavy's marker. Paid in full. Tell him who paid it.\""),
              REM("fixed_radio"), ADD("ruiz_marker"), SF("marker_given")]
RUIZ_CHOICES = [
    CH("\"Any of the guards on your books?\"", [M("Ruiz smiles like a closing door. \"Dunleavy. Three hundred, by Friday. A tired man, Dunleavy. Tired men pay late.\""), SF("knows_debt"), SCORE("debt", 2)], [NF("knows_debt")]),
    CH("\"What would it take to clear Dunleavy's marker?\"", [M("\"Clear it? Ha.\" He taps the notebook. \"My cell is quiet as a coffin, Mulvaney. Bring me music and I'll tear the page out.\""),
                                                             M("\"What Dunleavy does then is between him and his conscience. And you.\"")], [F("knows_debt"), NF("marker_given")]),
    CH("\"Here. It plays.\"", copy.deepcopy(RUIZ_RADIO), [HAS("fixed_radio"), NF("marker_given")]),
    CH("\"Heard anything about birds over the yard?\"", [M("\"Birds?\" He turns a page. \"Every month, birds. Some carry phones. Some carry worse. A wise man watches the camera, and waves at the trees when it isn't watching.\"")]),
    CH("\"Never mind.\"", [M("\"Mm.\" He's already back in his notebook.")]),
]
objects.append(obj("ruiz", "Ruiz", "A neat man at the corner table.", 790, 390, 140, 130, [
    I("look", M("Ruiz: pressed jumpsuit, reading glasses, a little notebook, and nobody within three seats of him unless invited. He runs the book. Half the guards owe him money.")),
    I("hand", M("I keep my hands to myself. Ruiz has a three-seat moat, and I can't swim.")),
    I("talk", DLG("Ruiz doesn't look up. \"Our business is done, D-14. Enjoy your evening.\"", copy.deepcopy(RUIZ_CHOICES[3:])), [F("marker_given")]),
    I("talk", DLG("Ruiz looks at me over his glasses. \"D-14. The new man in Preacher's old hole. Sit, if you have business.\"", RUIZ_CHOICES)),
    I("use_item", RUIZ_RADIO, [NF("marker_given")], item="fixed_radio"),
], color=PERSON))

objects.append(obj("chow_clock", "Clock", "A big wall clock behind a cage.", 441, 111, 77, 97, [
    I("look", M("A wall clock in a cage. Twenty minutes per meal. The minute hand moves like it's on step-down too.")),
    I("hand", M("Caged. Like the rest of us. At least it's going somewhere.")),
    I("talk", M("\"Slow down.\" It doesn't. Typical.")),
]))

# ── items ────────────────────────────────────────────────────────────────
def item(id, name, desc, icon, look):
    return {"id": id, "name": name, "description": desc, "icon": icon, "examine": [I("look", M(look))]}
items = [
    item("styrofoam_cup", "Styrofoam Cup", "A squashable white cup.", "tube", "A styrofoam cup. Holds coffee, water, or the contents of a toilet bowl, scoop by scoop."),
    item("butter_foil", "Butter Foil", "The foil from a butter pat.", "chip", "A square of foil, licked clean. Thin, shiny, and it conducts electricity, which is more than most things in here do."),
    item("spork", "Spork", "A white plastic spork.", "knife", "A spork. Half spoon, half fork, all disappointment. Folded double, the handle would be stiff."),
    item("bent_spork", "Bent Spork", "A spork folded double into a stiff little blade.", "wrench", "The handle's folded double: flat, stiff, about the width of a screw slot."),
    item("blanket_thread", "Blanket Thread", "Ten feet of grey wool thread.", "rope", "Ten feet of grey thread. On its own it won't go anywhere: it needs something heavy on the end."),
    item("bread_pawn", "Bread Pawn", "A chess pawn made of rock-hard bread.", "gem", "A white pawn made of bread, chewed, moulded and dried hard. A tiny, heavy, edible paperweight."),
    item("fishing_line", "Fishing Line", "Blanket thread tied to a bread pawn.", "rope", "Thread and a weight: a line. Flick it under a door and it'll travel."),
    item("hook_line", "Hook Line", "The fishing line with the bent spork tied on as a hook.", "rope", "The line with the bent spork tied on as a hook. Still slides under doors. Now it grabs things, too."),
    item("kite", "Kite", "A folded paper triangle covered in numbers.", "note", "Rows of numbers in pencil: 4:1:7, 9:2:3, 12:5:1... Chapter, verse, word. It's a book code, and I know which book."),
    item("pencil_stub", "Pencil Stub", "A short pencil, fingernail-sharpened.", "matches", "Two inches of pencil. In the Hole that's a printing press."),
    item("order_kite", "Order Kite", "Gus's order, in Preacher's book code.", "document", "Two hacksaw blades, a light, a map of whatever's under this floor. In numbers. Folded small."),
    item("broken_radio", "Broken Radio", "Shoes's dead transistor radio.", "box", "A little transistor radio. I pop the battery door: the contacts are green with corrosion, and one tab has snapped clean off. Two problems. Both fixable."),
    item("toothpaste", "Toothpaste", "A squeezed tube of gritty toothpaste.", "tube", "Gritty. Mildly abrasive. My old boss cleaned battery terminals with this stuff."),
    item("cleaned_radio", "Cleaned Radio", "The radio, contacts scrubbed clean.", "box", "The contacts shine now. But one tab's still snapped off. Something thin and metal could bridge the gap."),
    item("fixed_radio", "Fixed Radio", "Shoes's radio, working.", "antenna", "It crackles, then a saxophone. Shoes is going to cry."),
    item("stamp_book", "Book of Stamps", "Twenty postage stamps. Prison money.", "card", "Twenty stamps. Not a fortune, but real money in here, if you know who needs it."),
    item("steel_mirror", "Steel Mirror", "A small polished-steel mirror.", "mirror", "Polished steel the size of a paperback. It throws the light like a signal lamp."),
    item("soap_bar", "Soap", "A fresh bar of white soap.", "box", "A brick of white soap. Soft enough to shape, if you add something to it."),
    item("hair_clump", "Hair", "A clump of dark hair from the shower drain.", "tendril", "Dark hair, a hundred men's worth. I hold it at arm's length. It looks like mine from a distance, which is the point."),
    item("toilet_paper", "Toilet Paper", "A roll of grey toilet paper.", "scroll", "One roll. Soaked, it'd mould like clay."),
    item("wet_paper", "Wet Paper", "A grey sludge of soaked toilet paper.", "flask", "Papier-mâché, Hole edition. It needs something to bind it."),
    item("blank_head", "Blank Head", "A pale papier-mâché head.", "crystal", "A head the size of mine, pale and bald, with a thumbprint nose. It needs hair."),
    item("dummy_head", "Dummy Head", "A papier-mâché head with real hair.", "badge", "From the door, in the dark, under a blanket: me. A worse-looking me."),
    item("sheet_strip", "Sheet Strip", "A long strip of white sheet.", "rope", "A long strip of sheet. Good for bandages, or a grip."),
    item("hacksaw_blade", "Hacksaw Blades", "Two fine-toothed hacksaw blades.", "knife", "Two hacksaw blades, no handle. The teeth bite my fingers just holding them. They need a grip."),
    item("wrapped_blade", "Wrapped Blade", "Two hacksaw blades, one with a sheet-strip grip.", "weapon", "Two blades: one wrapped for a grip, the spare tucked in the wrap. Now I can saw without sawing myself."),
    item("penlight", "Penlight", "A tiny flashlight.", "flashlight", "A penlight. Click: a beam the size of a dime. In the Hole, that's the sun."),
    item("steel_spoon", "Steel Spoon", "A real steel spoon from the chow hall.", "knife", "A steel spoon. Heavy, real, and exactly the kind of metal a metal detector was built for."),
    item("pie_tin", "Pie Tin", "A shiny aluminium pie tin.", "mirror", "An aluminium pie tin, polished like a mirror. A signal lamp in a pinch. Also metal. Very, very metal."),
    item("ruiz_marker", "Dunleavy's Marker", "A page torn from Ruiz's notebook.", "note", "A notebook page: DUNLEAVY, $300, crossed out twice and marked PAID in Ruiz's tidy hand. Worth more than stamps to the right man."),
    item("white_king", "White King", "The white king from Preacher's bread chess set.", "gem", "The white king, moulded out of bread by a patient man. When I'm out, I hold it up for Birdie. The white side won."),
    item("tunnel_map", "Tunnel Map", "A hand-drawn map of the steam tunnels.", "map", "Birdie's drawing, from the county records: my cell, a crawlspace, a ladder, a junction. LEFT goes to the river outfall, with an X and a little sun. RIGHT has a little fire drawn on it and the word NO, underlined twice."),
]

combinations = [
    {"items": ["blanket_thread", "bread_pawn"], "result": "fishing_line", "consumes": True, "message": "I tie the thread round the pawn's neck. Thread and weight: a fishing line, Hole style.", "then": [SCORE("line", 2)]},
    {"items": ["fishing_line", "bent_spork"], "result": "hook_line", "consumes": True, "message": "I tie the bent spork to the end of the line: a hook. It'll still slide under a door, and now it'll grab what it finds."},
    {"items": ["broken_radio", "toothpaste"], "result": "cleaned_radio", "consumes": True, "message": "I scrub the green crust off the contacts with a dab of gritty toothpaste. They come up shining. One tab is still snapped off, though."},
    {"items": ["cleaned_radio", "butter_foil"], "result": "fixed_radio", "consumes": True, "message": "I fold the foil into a tight little strip and wedge it in where the tab snapped. Click: static, then a saxophone. I turn it off before Kroll hears."},
    {"items": ["wet_paper", "soap_bar"], "result": "blank_head", "consumes": True, "message": "I knead the soap into the wet paper until it holds a shape, and sculpt a head. A thumb for a nose. It's pale, bald and frankly upsetting."},
    {"items": ["blank_head", "hair_clump"], "result": "dummy_head", "consumes": True, "message": "I press the hair onto the head while the soap's still tacky. It's me. A worse-looking me, from the door, in the dark."},
    {"items": ["hacksaw_blade", "sheet_strip"], "result": "wrapped_blade", "consumes": True, "message": "I wrap the strip tight round one end of a blade and tuck the spare in the wrap. A handle. Now I can saw without sawing myself."},
]

# ── views ────────────────────────────────────────────────────────────────
CELL_OBJS = ["gus_slot", "gus_crouch", "gus_crawl", "dunleavy_face", "kroll_face", "gus_kneel_bail", "gus_kneel_talk", "gus_saw", "gus_lie_back", "gus_lie_side", "wall_shelf", "cell_door", "door_window", "food_slot", "door_gap", "bunk", "blanket", "bunk_sheet", "slit_window",
             "bible", "chess_set", "request_form", "toilet_paper_roll", "toothpaste_tube", "vent_grille", "toilet", "sink",
             "cell_mirror", "ceiling_light", "left_wall"]
def H(text, when=None, nudge=None):
    """A hint. The last one whose conditions hold is shown; with a nudge, the first ask shows the nudge, the next the answer."""
    d = {"text": text}
    if when: d["when"] = when
    if nudge: d["nudge"] = nudge
    return d
# Hints: the last match wins, so they run from the least to the most urgent.
cell_hints = [
    H("Everything in this cell is something else waiting to happen. Look at everything, then try your hands on it."),
    H("Mornings, use the door: yard or showers, depending on the day.", [MORNING, NOT_OUT, F("met_preacher")]),
    H("Nothing more today. Lie on the bunk to pass the night.", [EVENING]),
    H("Breakfast came with more than breakfast. Take the tray.", [MORNING, NHAS("styrofoam_cup"), NF("tray_kept")]),
    H("Somebody's coughing through the left wall. Knock.", [NF("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "Somebody's on the other side of that left wall. People who cough can hear knocks."),
    H("The toilet's plumbing runs into his cell: empty the bowl with something that holds water, then talk into it.", [F("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "He told you how to reach him. What's between your bowl and his?"),
    H("The bowl's dry. Talk into it.", [ST("toilet", "dry"), NF("met_preacher")]),
    H("Preacher wants a line: a long thread from the blanket and a heavy little weight from the shelf. Click one item, then the other.", [F("met_preacher"), NHAS("fishing_line"), NHAS("hook_line")],
      "Preacher asked for something long and something heavy. You're sitting on one of them."),
    H("Use the fishing line on the gap under the door.", [F("met_preacher"), NF("kite_received"), ANY(HAS("fishing_line"), HAS("hook_line"))],
      "A line that travels. A door with a gap. Preacher's on the other side of it."),
    H("The kite's a book code: chapter, verse, word. Use it on the Bible.", [HAS("kite"), NF("kite_read")],
      "Numbers in threes. There's exactly one book in this cell."),
    H("You need a pencil. Shoes comes by with breakfast; talk to him through the window.", [F("kite_read"), NHAS("pencil_stub")],
      "To write back, you need something to write with. Who comes to your door every morning?"),
    H("Write your order: use the pencil on the request form on the shelf, then send it down the line under the door.", [F("kite_read"), HAS("pencil_stub"), NF("order_sent")],
      "Paper's on the shelf. Your answer goes the way his kite came."),
    H("A mirror and a hook. The spork bends on any hard edge in here; the shower mirror has one screw left.", [F("order_sent"), NF("mirror_taken")],
      "The kite asked for a mirror. Shower days, look at the walls. And a spork's no good straight."),
    H("The request form can ask for more than paper dreams: the step-down program gets you evening chow with other people. Use the pencil on it.", [HAS("pencil_stub"), F("chow_privilege", "false"), F("order_sent")],
      "That request form has a front as well as a back."),
    H("Shoes's radio: look at it in your items. Corroded contacts want something gritty, a missing tab wants something thin and metal.", [ANY(HAS("broken_radio"), HAS("cleaned_radio")), F("order_sent")],
      "You were a mechanic. Look at the radio closely: two things are wrong with it."),
    H("Dunleavy needs paying, and you're broke. Shoes's radio died: ask him about it at breakfast, then fix it.", [F("knows_debt"), NF("bribed"), NHAS("stamp_book"), NHAS("ruiz_marker"), NHAS("fixed_radio"), NHAS("broken_radio"), NHAS("cleaned_radio")],
      "Dunleavy needs money and you have none. Who on this tier would pay for a favour?"),
    H("Shoes only comes round in the morning. Give him the radio then. Or find someone in the chow hall who wants music.", [HAS("fixed_radio"), F("order_sent")],
      "A working radio is worth something to its owner. Maybe to someone else, too."),
    H("Step-down approved: in the evening, after your hour out, use the door. Chow hall, three times only.", [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")]),
    H("Dunleavy runs the yard. On a yard-day morning, slip him the stamps or Ruiz's marker through the door, once you know what he owes.", [ANY(HAS("stamp_book"), HAS("ruiz_marker")), F("order_sent"), NF("bribed")],
      "You've got something a tired guard might want. Mornings, the guards come to your door."),
    H("Next yard day: the mirror at the pines while the camera looks at the wall, then hook the sock off the roof.", [F("bribed"), NF("sock_got")],
      "Dunleavy's paid. Next yard day, Birdie's waiting for a signal. Mind the camera."),
    H("Soak the toilet paper at the sink, knead in the soap, press on the hair. A head for your bunk.", [F("sock_got"), NHAS("dummy_head"), NF("dummy_made")],
      "Kroll's light only has to see a head on your pillow. What in here is pale and shapeable, and what's hair-coloured?"),
    H("Wrap a blade in a strip of sheet. Tonight: the dummy in the bunk, Preacher flushing, then cut.", [ANY(HAS("hacksaw_blade"), HAS("wrapped_blade"))],
      "Bare blades bite. Tonight you'll need a grip, a stand-in for the count, and a lot of noise."),
]
night_hints = [
    H("Night. Preacher's awake: the toilet's your phone. The bunk sleeps you to morning. Kroll walks the tier: be in your bunk, or leave someone there, when he comes."),
    H("Tuck the dummy head into the bunk.", [HAS("dummy_head")], "Your stand-in belongs where Kroll's light will look."),
    H("Before cutting, ask Preacher through the toilet to cover the noise.", [HAS("wrapped_blade"), NF("cover"), ST("vent_grille", "bolted")],
      "A saw on steel at night rings like a bell. Who could make a louder noise?"),
    H("Wrap a blade in a strip of sheet first: bare, it bites.", [HAS("hacksaw_blade")]),
    H("Preacher's flushing. Use the wrapped blade on the grille.", [F("cover"), ST("vent_grille", "bolted")]),
    H("Lift the grille out and crawl in. Make sure someone's asleep in your bunk first.", [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))],
      "The grille's free. The count still checks your bunk."),
]
views = [
    {"id": "cell", "walk_area": {"floor": [[380, 585], [770, 585], [790, 700], [385, 705]]}, "character": {"x": 560, "y": 660, "facing": "down", "sprite_set": "idle"}, "name": "Cell D-14", "background_key": "cell_day", "background_file": "backgrounds/cell_day.webp",
     "objects": CELL_OBJS[:15] + ["tray", "shoes_face"] + CELL_OBJS[15:], "hints": cell_hints},
    {"id": "cell_night", "walk_area": {"floor": [[380, 585], [770, 585], [790, 700], [385, 705]]}, "character": {"x": 560, "y": 660, "facing": "down", "sprite_set": "idle"}, "name": "Cell D-14, Night", "background_key": "cell_night", "background_file": "backgrounds/cell_night.webp",
     "objects": CELL_OBJS + ["dummy_in_bunk", "grille_hole"], "hints": night_hints},
    {"id": "yard", "walk_area": {"floor": [[200, 545], [760, 545], [860, 705], [110, 705]], "depth_scale": {"far_y": 545, "far": 0.8, "near_y": 705, "near": 1.0}}, "character": {"x": 430, "y": 640, "facing": "down", "sprite_set": "idle"}, "name": "Yard Cage", "background_key": "yard", "background_file": "backgrounds/yard.webp",
     "objects": ["cage_roof", "yard_gate", "yard_camera", "treeline", "preacher_yard", "yard_drain", "dandelion", "basketball", "sock_on_roof", "drone", "gus_mirror", "gus_hook"],
     "on_enter": [IF([F("bribed"), F("order_sent"), NF("sock_got")], [M("Dunleavy locks the gate, lights a cigarette and turns his back. \"Twenty minutes,\" he says to nobody. \"I smoke slow.\"")],
                     [M("Dunleavy locks the gate behind me and leans on the fence outside, watching.")])],
     "hints": [
        {"text": "Fresh air. Preacher's in the next cage; talk to him. And watch that camera."},
        {"text": "Nobody outside knows to look for you yet. Get word to Preacher first.", "when": [NF("order_sent")]},
        H("Dunleavy has to look away. In the showers you'll learn what he needs.", [F("order_sent"), NF("bribed"), NF("knows_debt")], "Guards talk where they think nobody's listening."),
        {"text": "Dunleavy owes three hundred. Pay him on a yard-day morning, through the door: Shoes's stamps, or Ruiz's marker.", "when": [F("order_sent"), NF("bribed"), F("knows_debt")]},
        {"text": "You need a mirror for the signal. There's a loose one in the showers.", "when": [F("bribed"), NHAS("steel_mirror"), NF("drone_dropped")]},
        H("Watch the camera: when it turns to the wall (listen for its motor), use the mirror on the treeline.", [F("bribed"), HAS("steel_mirror"), NF("drone_dropped")],
          "A man with a mirror only flashes while somebody's looking the other way. Including machines."),
        H("The sock's on the roof. Tie the bent spork to the fishing line for a hook, then use it on the sock.", [F("drone_dropped"), NF("sock_got")],
          "It's out of reach. Your line goes under doors; could it go up through mesh, with something to grab?"),
     ]},
    {"id": "showers", "walk_area": {"floor": [[330, 590], [770, 590], [775, 705], [330, 705]]}, "character": {"x": 560, "y": 650, "facing": "down", "sprite_set": "idle"}, "name": "Shower Block", "background_key": "showers", "background_file": "backgrounds/showers.webp",
     "objects": ["shower_bars", "shower_head", "shower_drain", "soap_dish", "soap_on_dish", "shower_mirror", "mirror_gone", "mop_cart", "shower_fan"],
     "on_enter": [IF([NF("knows_debt")], [M("Outside the bars, Dunleavy and Kroll are talking in low voices. Something about money.")])],
     "hints": [
        {"text": "Ten minutes alone in a stall, with the guards talking outside. Listen, and look around."},
        H("That mirror has one screw left. Something flat and stiff would turn it: a spork, folded double.", [NF("mirror_taken")],
          "One screw, no screwdriver. What have you got that could be made flat and stiff?"),
        {"text": "Soap and hair: everything a head needs.", "when": [F("mirror_taken"), ANY(NF("hair_taken"), NF("soap_taken"))]},
        {"text": "Listen in: look at the guards through the bars.", "when": [NF("knows_debt")]},
     ]},
    {"id": "chase_dark", "walk_area": {"floor": [[175, 590], [800, 590], [815, 705], [165, 705]]}, "character": {"x": 230, "y": 650, "facing": "right", "sprite_set": "idle"}, "name": "The Pipe Chase", "background_key": "chase_dark", "background_file": "backgrounds/chase_dark.webp",
     "objects": ["chase_hole", "chase_dark"],
     "hints": [{"text": "It's pitch black. Use the penlight: on anything."}]},
    {"id": "chow_hall", "walk_area": {"floor": [[345, 530], [735, 530], [735, 705], [345, 705]]}, "character": {"x": 540, "y": 640, "facing": "down", "sprite_set": "idle"}, "name": "Chow Hall", "background_key": "chow_hall", "background_file": "backgrounds/chow_hall.webp",
     "objects": ["serving_line", "kitchen_door", "dish_cart", "left_table", "spoon_on_table", "tank", "ruiz", "chow_clock", "metal_detector"],
     "hints": [
        {"text": "Twenty minutes with other people. Talk to them: Shoes on the line, Ruiz in the corner, and be nice to Tank."},
        H("Ruiz holds Dunleavy's debt. Ask him what would clear it.", [NF("marker_given"), NF("bribed"), F("knows_debt")], "Debts have owners. Somebody in this room keeps a book."),
        {"text": "Ruiz wants music. Shoes's radio plays, once it's fixed.", "when": [HAS("fixed_radio"), NF("marker_given")]},
        {"text": "Anything metal sets off the detector at the door. Put it back where you found it before you leave.", "when": [ANY(HAS("steel_spoon"), HAS("pie_tin"))]},
     ]},
    {"id": "chase", "walk_area": {"floor": [[175, 590], [800, 590], [815, 705], [165, 705]]}, "character": {"x": 230, "y": 650, "facing": "right", "sprite_set": "idle"}, "name": "The Pipe Chase", "background_key": "chase", "background_file": "backgrounds/chase.webp",
     "objects": ["chase_hole", "chase_pipes", "left_gate", "gate_open", "right_passage"],
     "hints": [
        {"text": "Read the map in your items: left or right?"},
        {"text": "The map says left, to the river. The left gate's padlocked, and you still have a wrapped blade.", "when": [ST("left_gate", "locked")]},
        {"text": "Through the gate, toward the river.", "when": [ST("left_gate", "open")]},
     ]},
]

flags = {f: "false" for f in ["went_out", "cover", "knocked", "met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given",
         "radio_given", "radio_returned", "knows_debt", "bribed", "signal_sent", "drone_dropped", "sock_got", "tray_kept", "thread_taken",
         "strip_taken", "soap_taken", "pawn_taken", "hair_taken", "mirror_taken", "chase_lit"]}
flags["time"] = "morning"; flags["sched"] = "yard"
flags.update({f: "false" for f in ("yard_met", "crawl_warned", "tank_told", "shoes_heard", "shoes_bye")})
flags.update({"chow_privilege": "false", "chow_left": "3", "ate_chow": "false", "spoon_gone": "false", "tank_fed": "false", "marker_given": "false"})


# ── Gus's poses: he kneels at the toilet and lies on the bunk (the pose replaces him while it plays) ──
def pose_sprite(f, w, h, cols, fps):
    return {"file": f"sprites/{f}.png", "frame_width": w, "frame_height": h, "columns": cols, "rows": 1, "frame_rate": fps, "scale": 2.5, "pass_through": True}
for oid, f, x, y, w, h, cols, fps in [("gus_kneel_bail", "gus_kneel_bail", 598, 612, 53, 76, 2, 2),
                                      ("gus_kneel_talk", "gus_kneel_talk", 598, 612, 53, 76, 1, 0),
                                      ("gus_saw", "gus_saw", 482, 600, 57, 72, 4, 4),
                                      ("gus_lie_back", "gus_lie_back", 218, 522, 97, 36, 6, 1.5),
                                      ("gus_lie_side", "gus_lie_side", 218, 522, 97, 36, 1, 0)]:
    objects.append(obj(oid, "Gus", "Me.", x, y, int(w * 2.5), int(h * 2.5 / 0.75), [], visible=False, color=PERSON, sprite=pose_sprite(f, w, h, cols, fps)))
POSE_IDS = ["gus_kneel_bail", "gus_kneel_talk", "gus_saw", "gus_lie_back", "gus_lie_side"]
START, STOP = {"type": "start_hiding"}, {"type": "stop_hiding"}
def pose(o, secs, after=()):
    return [START, SHOW(o), DELAY(secs, [HIDE(o), STOP, *after])]
byid = {o["id"]: o for o in objects}
byid["toilet"]["walk_to"] = {"x": 560, "y": 612, "facing": "right"}
byid["bunk"]["walk_to"] = {"x": 395, "y": 615, "facing": "left"}
byid["vent_grille"]["walk_to"] = {"x": 482, "y": 600, "facing": "up"}
for it in byid["vent_grille"]["interactions"]:
    if it["verb"] == "use_item" and it.get("item") == "wrapped_blade" and F("cover") in it["when"]:
        it["then"] = pose("gus_saw", 4.5) + it["then"]
for it in byid["toilet"]["interactions"]:
    if it["verb"] == "use_item" and it.get("item") == "styrofoam_cup" and it["when"]:
        it["then"] = pose("gus_kneel_bail", 3.2) + it["then"]
    if it["verb"] == "talk" and it["when"] and it["when"][0] == ST("toilet", "dry"):
        if any(t.get("type") == "show_dialogue" for t in it["then"]):
            dlg = it["then"][0]
            for ch in dlg["choices"]:
                ch["then"] = [HIDE("gus_kneel_talk"), STOP] + ch["then"]
            it["then"] = [START, SHOW("gus_kneel_talk"), dlg]
        else:
            it["then"] = pose("gus_kneel_talk", 7) + it["then"]
for it in byid["bunk"]["interactions"]:
    if it["verb"] != "hand":
        continue
    effs = it["then"]
    if any(e.get("view") == "cell_night" for e in effs if e.get("type") == "set_view"):      # lights out
        msg = effs[0]
        it["then"] = [msg] + pose("gus_lie_back", 4, effs[1:])
    elif any(e.get("type") == "set_flag" and e.get("flag") == "went_out" and e.get("value") == "false" for e in effs) and effs[0].get("type") == "message":   # sleep to morning
        msg = effs[0]
        it["then"] = [msg] + pose("gus_lie_side", 3.5, effs[1:])

# ── the script audit (story, every line, text against logic): more replies, one-time beats, warnings ──
import copy
byid = {o["id"]: o for o in objects}
def first_index(oid, test):
    for i, it in enumerate(byid[oid]["interactions"]):
        if test(it):
            return i
    return len(byid[oid]["interactions"])
SHOES_RETURN = [M("He clicks it on. A tinny saxophone fills the tier. \"Listen to THAT. Mulvaney, you're a magician.\""),
                M("A book of stamps comes through the slot. \"Twenty stamps. Don't spend it all on soup.\""),
                REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)]
for it in byid["shoes_face"]["interactions"]:
    for e in it["then"]:
        if e.get("type") == "show_dialogue":
            for ch in e["choices"]:
                if ch["label"].startswith("Here's your radio"):
                    ch["then"] = copy.deepcopy(SHOES_RETURN)
    if it["verb"] == "use_item" and it.get("item") == "fixed_radio":
        it["then"] = copy.deepcopy(SHOES_RETURN)
# Shoes's one-time mornings: his radio went to Ruiz; the morning after the sock
byid["shoes_face"]["interactions"][0:0] = [
    I("talk", [M("\"Heard my radio's playing in Ruiz's cell.\" Shoes shrugs. \"Hope it bought you something good, D-14.\""),
                M("\"I owe you a saxophone, Shoes.\" \"You owe me a whole band, D-14.\" But he's grinning."), SF("shoes_heard")],
      [MORNING, F("marker_given"), NF("radio_returned"), NF("shoes_heard")]),
    I("talk", [M("\"You look like a man with weekend plans, D-14.\" An extra butter pat comes through the slot. \"For the road. Whatever road.\""), SF("shoes_bye")],
      [MORNING, F("sock_got"), NF("shoes_bye")]),
]
byid["food_slot"]["interactions"].insert(first_index("food_slot", lambda it: it.get("item") == "fixed_radio"),
    I("use_item", copy.deepcopy(SHOES_RETURN), [MORNING, NOT_OUT], item="fixed_radio"))
byid["serving_line"]["interactions"].append(
    I("use_item", [M("Shoes spots it across the counter and lights up. He clicks it on under the sneeze guard: a saxophone. \"Mulvaney, you're a magician.\""),
                   M("A book of stamps slides under my tray. \"Twenty stamps. Don't spend it all on soup.\""),
                   REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)], item="fixed_radio"))
# the line under the door: after the order is sent; sending the order kite straight from the kite
for line in ("fishing_line", "hook_line"):
    i = first_index("door_gap", lambda it: it.get("item") == line and it["when"] == [F("met_preacher")])
    byid["door_gap"]["interactions"].insert(i, I("use_item", M("Preacher's got my order. The rest happens in the yard."), [F("order_sent")], item=line))
send = next(it for it in byid["door_gap"]["interactions"] if it.get("item") == "fishing_line" and HAS("order_kite") in it["when"])
byid["door_gap"]["interactions"].insert(first_index("door_gap", lambda it: it.get("item") == "order_kite"),
    I("use_item", copy.deepcopy(send["then"]), [ANY(HAS("fishing_line"), HAS("hook_line"))], item="order_kite"))
byid["toilet"]["interactions"].append(I("use_item", M("Down the pipe? Preacher said the line, and he'd know."), item="order_kite"))
byid["slit_window"]["interactions"].append(I("use_item", M("Four inches, facing a wall. The pines are only in sight from the yard."), item="steel_mirror"))
penlight = next(it for it in byid["chase_dark"]["interactions"] if it.get("item") == "penlight")
byid["chase_hole"]["interactions"].append(I("use_item", copy.deepcopy(penlight["then"]), [NF("chase_lit")], item="penlight"))
# one warning before the empty-bunk death
WARN = "I start to crawl in, then stop. The two a.m. count shines a light on every bunk, and mine's empty."
for oid in ("vent_grille", "grille_hole"):
    out = []
    for it in byid[oid]["interactions"]:
        if it["verb"] in ("hand", "move") and any(e.get("type") == "game_over" for e in it["then"]):
            out.append(I(it["verb"], [M(WARN), SF("crawl_warned")], it["when"] + [NF("crawl_warned")]))
        out.append(it)
    byid[oid]["interactions"] = out

# ── round three: Gus at the slot, the gap, the trees, the roof and the hole; the faces; Preacher; the spoon ──
def sp(f, w, h, cols=1, fps=0, scale=2.5, **kw):
    d = {"file": f"sprites/{f}.png", "frame_width": w, "frame_height": h, "columns": cols, "rows": 1, "frame_rate": fps, "scale": scale}
    d.update(kw); return d
for oid, f, x, y, w, h, cols, fps, scale, extra in [
        ("gus_slot", "gus_slot", 760, 640, 61, 98, 1, 0, 2.5, {}),
        ("gus_crouch", "gus_crouch", 760, 640, 61, 98, 1, 0, 2.5, {}),
        ("gus_crawl", "gus_crawl", 486.5, 596, 64, 87, 4, 2, 2.5, {"loop": False}),
        ("gus_mirror", "gus_mirror", 430, 640, 56, 127, 2, 2, 2.3, {}),
        ("gus_hook", "gus_hook", 465, 600, 56, 127, 2, 2, 2.17, {})]:
    objects.append(obj(oid, "Gus", "Me.", x, y, int(w * scale), int(h * scale / 0.75), [], visible=False, color=PERSON,
                       sprite=sp(f, w, h, cols, fps, scale, pass_through=True, **extra)))
for who, name, cols in (("dunleavy", "Dunleavy", 8), ("kroll", "Kroll", 8)):
    objects.append(obj(f"{who}_face", name, f"{name}, at the door window.", 833, 300, 34, 159, [], visible=False, color=PERSON,
                       sprite=sp(f"face_{who}", 34, 119, cols, 2, 1.0, pass_through=True)))
objects.append(obj("spoon_on_table", "Spoon", "A steel spoon left on the table.", 240, 556.7, 65, 43, [], color=ITEMC,
                   sprite=sp("spoon_on_table", 130, 65, scale=0.5, pass_through=True)))
byid = {o["id"]: o for o in objects}
byid["gus_crawl"]["layer"] = "front"     # in front of the open grille's sprite, which anchors lower
byid["gate_open"]["layer"] = "floor"     # the swung-open gate stays behind Gus (it anchors lower than his start spot and drew over him)
byid["shoes_face"]["sprite"] = sp("face_shoes", 34, 119, 10, 2, 1.0)
byid["shoes_face"]["position"] = {"x": 833, "y": 300}
byid["preacher_yard"]["sprite"] = sp("preacher", 36, 94, 13, 1.5, 2.0)
byid["preacher_yard"]["position"] = {"x": 875, "y": 600}
for oid in ("cell_door", "shoes_face", "food_slot", "door_gap"):
    byid[oid]["walk_to"] = {"x": 760, "y": 640, "facing": "right"}
byid["treeline"]["walk_to"] = {"x": 430, "y": 640, "facing": "up"}
byid["cage_roof"]["walk_to"] = {"x": 465, "y": 600, "facing": "up"}
byid["sock_on_roof"]["walk_to"] = {"x": 465, "y": 600, "facing": "up"}
byid["grille_hole"]["walk_to"] = {"x": 482, "y": 600, "facing": "up"}

def has(effs, kind, **kv):
    return any(e.get("type") == kind and all(e.get(k) == v for k, v in kv.items()) for e in effs)
def show_face(who, effs):
    return [HIDE("shoes_face"), SHOW(who)] + effs
def wrap_dialogue(it, who):
    dlg = it["then"][0]
    for ch in dlg["choices"]:
        ch["then"] = [HIDE(who)] + ch["then"]
    it["then"] = [HIDE("shoes_face"), SHOW(who), dlg]
for it in byid["cell_door"]["interactions"]:
    effs = it["then"]
    if effs and effs[0].get("type") == "show_dialogue":
        wrap_dialogue(it, "kroll_face" if "Kroll" in effs[0]["prompt"] else "dunleavy_face")
    elif it["verb"] == "use_item" and has(effs, "set_flag", flag="bribed"):
        it["then"] = pose("gus_slot", 3) + [HIDE("shoes_face"), SHOW("dunleavy_face"), DELAY(5, [HIDE("dunleavy_face")])] + effs
for it in byid["shoes_face"]["interactions"]:
    if it["verb"] == "use_item" and it.get("item") == "fixed_radio":
        it["then"] = pose("gus_slot", 3) + it["then"]
for it in byid["door_gap"]["interactions"]:
    if it["verb"] == "use_item" and (has(it["then"], "set_flag", flag="order_sent") or has(it["then"], "set_flag", flag="kite_received")):
        it["then"] = pose("gus_crouch", 3) + it["then"]
for it in byid["treeline"]["interactions"]:
    if it["verb"] == "use_item" and has(it["then"], "set_flag", flag="signal_sent"):
        it["then"] = pose("gus_mirror", 3) + it["then"]
for oid in ("cage_roof", "sock_on_roof"):
    for it in byid[oid]["interactions"]:
        if it["verb"] == "use_item" and has(it["then"], "set_flag", flag="sock_got"):
            it["then"] = pose("gus_hook", 3) + it["then"]
for oid in ("vent_grille", "grille_hole"):
    for it in byid[oid]["interactions"]:
        if any(e.get("type") == "conditional_effect" and e["when"] == [F("chase_lit")] for e in it["then"]):
            msg = [e for e in it["then"] if e.get("type") == "message"]
            it["then"] = msg + [START, SHOW("gus_crawl"), DELAY(2.2, [HIDE("gus_crawl"), STOP, ENTER_CHASE])]
for it in byid["left_table"]["interactions"]:
    if it["verb"] == "hand" and has(it["then"], "add_item", item="steel_spoon"):
        it["then"] = it["then"] + [HIDE("spoon_on_table")]
    if it["verb"] == "use_item" and it.get("item") == "steel_spoon":
        it["then"] = it["then"] + [SHOW("spoon_on_table")]

# ── round four: Dunleavy smoking behind the gate, the camera turning, the drone, the sock, the tray (build_props.py) ──
objects.append(obj("dunleavy_smoke", "Dunleavy", "Dunleavy, outside the gate.", 107.5, 700, 125, 533, [], color=PERSON,
                   sprite=sp("dunleavy_smoke", 50, 160, 20, 2, 2.5, pass_through=True)))
objects.append(obj("camera_head", "Camera", "A security camera on a pole.", 606.25, 220, 85, 100, [], color=PERSON,
                   sprite=sp("yard_camera", 34, 30, 14, 0, 2.5, pass_through=True, sync_cycle="camera_sweep")))
byid = {o["id"]: o for o in objects}
byid["drone"]["sprite"] = sp("drone", 34, 29, 2, 8, 2.5)
byid["drone"]["position"] = {"x": 465, "y": 108}
byid["drone"]["size"] = {"width": 85, "height": 97}
byid["sock_on_roof"]["sprite"] = sp("sock_on_roof", 22, 21, scale=2.5)
byid["sock_on_roof"]["position"] = {"x": 465, "y": 78}
byid["sock_on_roof"]["size"] = {"width": 55, "height": 70}
# the camera's "watching" look must come before the always-true one (the first match wins)
cam = byid["yard_camera"]["interactions"]
cam.sort(key=lambda it: 0 if it.get("when") else 1)
for it in byid["yard_gate"]["interactions"]:
    if it["verb"] == "look" and not it.get("when"):
        it["then"] = [M("The gate, and Dunleavy beyond it, smoking, with one eye on me the way you'd watch a dog you've been told bites.")]
for v in views:
    if v["id"] == "yard":
        v["objects"] = ["dunleavy_smoke", "camera_head"] + v["objects"]

# ── round five: the shower fan and drips, the shelf items, the soap in the dish, icons (build_props.py) ──
objects.append(obj("shower_fan_blades", "Fan", "An extractor fan behind bars.", 103.75, 153.3, 38, 87, [], color=PERSON,
                   sprite=sp("shower_fan", 15, 26, 4, 8, 2.5, pass_through=True)))
objects.append(obj("shower_drips", "Drips", "Water dripping.", 478.75, 346.7, 78, 213, [], color=PERSON,
                   sprite=sp("shower_drips", 31, 64, 4, 3, 2.5, pass_through=True)))
byid = {o["id"]: o for o in objects}
for oid, f, w, h, x in (("request_form", "shelf_form", 7, 9, 545), ("toilet_paper_roll", "shelf_toilet_paper", 6, 7, 562.5),
                        ("toothpaste_tube", "shelf_toothpaste", 8, 5, 577.5)):
    byid[oid]["sprite"] = sp(f, w, h, scale=2.5)
    byid[oid]["position"] = {"x": x, "y": 296.7}
    byid[oid]["size"] = {"width": round(w * 2.5), "height": round(h * 10 / 3)}
byid["soap_on_dish"]["sprite"] = sp("dish_soap", 10, 7, scale=2.5)
byid["soap_on_dish"]["position"] = {"x": 595, "y": 340}
byid["soap_on_dish"]["size"] = {"width": 30, "height": 30}
ICON_FILES = ["styrofoam_cup", "butter_foil", "spork", "bent_spork", "blanket_thread", "bread_pawn", "fishing_line",
              "hook_line", "kite", "pencil_stub", "order_kite", "broken_radio", "cleaned_radio", "toothpaste", "fixed_radio"]
for it in items:
    if it["id"] in ICON_FILES:
        it["icon_file"] = f"items/{it['id']}.png"
for v in views:
    if v["id"] == "showers":
        v["objects"] = ["shower_fan_blades", "shower_drips"] + v["objects"]

# ── round six: Ruiz and Tank at the chow hall tables, the last icons (build_props.py) ──
byid = {o["id"]: o for o in objects}
for oid, f, w, h, x, loopn in (("tank", "chow_tank", 65, 34, 130, 13), ("ruiz", "chow_ruiz", 38, 32, 870, 13)):
    byid[oid]["sprite"] = sp(f, w, h, loopn, 1.5, 2.5)
    byid[oid]["position"] = {"x": x, "y": 510.7}
    byid[oid]["size"] = {"width": round(w * 2.5), "height": round(h * 10 / 3)}
ICON_FILES += ["stamp_book", "steel_mirror", "soap_bar", "hair_clump", "toilet_paper", "wet_paper", "blank_head",
               "dummy_head", "sheet_strip", "hacksaw_blade", "wrapped_blade", "penlight", "tunnel_map",
               "steel_spoon", "pie_tin", "ruiz_marker"]
for it in items:
    if it["id"] in ICON_FILES:
        it["icon_file"] = f"items/{it['id']}.png"

# ── round seven: Shoes behind the serving counter, the guard by the detector (Step 37b) ──
objects.append(obj("chow_shoes", "Shoes", "Shoes, behind the counter.", 600, 393.3, 108, 160, [], color=PERSON,
                   sprite=sp("chow_shoes", 43, 48, 13, 1.5, 2.5, pass_through=True)))
objects.append(obj("chow_guard", "Guard", "The CO at the detector.", 765, 513.3, 138, 280, [], color=PERSON,
                   sprite=sp("chow_guard", 55, 84, 15, 1.5, 2.5, pass_through=True)))
for v in views:
    if v["id"] == "chow_hall":
        v["objects"] = ["chow_shoes", "chow_guard"] + v["objects"]

# ── round eight: the round-1 review panel's content fixes ──
byid = {o["id"]: o for o in objects}
def insert_before(oid, test, new):
    """Insert interactions before the first one matching test (asserts it matched, so a reword can't silently drop it)."""
    lst = byid[oid]["interactions"]
    i = next((n for n, it in enumerate(lst) if test(it)), None)
    assert i is not None, f"no match in {oid}"
    lst[i:i] = new if isinstance(new, list) else [new]
def dies(it):
    return any(e.get("type") == "game_over" for e in it["then"])
WATCHING = {"type": "cycle_is", "cycle": "camera_sweep", "phase": "watching"}
# one fair warning before four deaths: the second try is the death
insert_before("metal_detector", lambda it: it["verb"] == "move" and dies(it),
    I("move", [M("I'm two steps from the arch when I feel the steel against my ribs. That thing will sing. Put it back where I found it first."), SF("detector_warned")],
      [ANY(HAS("steel_spoon"), HAS("pie_tin")), NF("detector_warned")]))
insert_before("vent_grille", lambda it: it.get("item") == "wrapped_blade" and dies(it),
    I("use_item", [M("I set the teeth on the first bolt and draw once. It rings like a dinner bell. I freeze. Down the tier, a chair scrapes... then nothing.", sfx="saw_rasp"),
                   M("I need something louder than this saw. Preacher's pipes."), SF("saw_warned")], [ST("vent_grille", "bolted"), NF("saw_warned")], item="wrapped_blade"))
for spork in ("spork", "bent_spork"):
    insert_before("ceiling_light", lambda it, sp=spork: it.get("item") == sp and dies(it),
        I("use_item", [M("I reach up toward the cage and my wet fingers tingle before I even touch it. Every hair on my arm stands up. ...No. Not that."), SF("light_warned")],
          [NF("light_warned")], item=spork))
insert_before("treeline", lambda it: it.get("item") == "steel_mirror" and dies(it),
    I("use_item", [M("I raise the mirror, and the camera's lens swings round onto me. I drop my hand and scratch my ear like a man with nothing to hide. Wait for it to look at the wall."), SF("cam_warned")],
      [WATCHING, NF("cam_warned")], item="steel_mirror"))
byid["vent_grille"]["interactions"].append(I("use_item", M("The mortar's already soft. Preacher saw to that. It's the bolts that need cutting."), item="steel_spoon"))
# the spork bends on any hard edge in the cell; a near miss on the grille
BEND = [REM("spork"), ADD("bent_spork")]
for oid, line in (("wall_shelf", "I lever the handle against the shelf lip and lean."), ("toilet", "I lever the handle against the steel rim and lean."),
                  ("sink", "I lever the handle against the edge of the sink and lean."), ("cell_door", "I wedge the handle in the door frame and lean.")):
    insert_before(oid, lambda it: True, I("use_item", [M(f"{line} It folds double: a flat, stiff little blade. A screwdriver, if you squint."), *BEND], item="spork"))
insert_before("vent_grille", lambda it: True, I("use_item", M("Plastic on rusted bolts? It just bends. ...Bends. Folded double, it'd be stiff enough for a screw, maybe."), item="spork"))
# near misses: a line instead of the generic one, and nothing is used up (the result is an input, already held)
combinations.extend([
    {"items": ["toilet_paper", "soap_bar"], "result": "toilet_paper", "consumes": False, "message": "Dry paper and soap just crumble. Wet, though, this would hold a shape."},
    {"items": ["soap_bar", "hair_clump"], "result": "soap_bar", "consumes": False, "message": "Hair needs something to stick to. Something head-shaped, first."},
    {"items": ["kite", "pencil_stub"], "result": "kite", "consumes": False, "message": "Write on his kite? My answer gets its own paper, once I know what I'm asking for."},
    {"items": ["wet_paper", "hair_clump"], "result": "wet_paper", "consumes": False, "message": "Hair on sludge just sinks in. It needs the soap kneaded through first."},
])
insert_before("sink", lambda it: True, I("use_item", M("The sink runs three seconds at a time. It's the bowl where the water's in the way."), item="styrofoam_cup"))
byid["preacher_yard"]["interactions"].append(I("use_item", M("\"Not at me, son. At the trees. And not while that thing's looking.\""), item="steel_mirror"))
# the bunk asks before ending the day
DAY_BUNK = lambda it: it["verb"] == "hand" and INV("cell") in it.get("when", [])
lie_down = next(it for it in byid["bunk"]["interactions"] if DAY_BUNK(it))
byid["bunk"]["interactions"][byid["bunk"]["interactions"].index(lie_down)] = I("hand", DLG("The bunk. Lie down now and that's today done.", [
    CH("Sleep till lights out.", copy.deepcopy(lie_down["then"])),
    CH("Not yet.", [M("Not yet. There's still day left in this day, such as it is.")]),
]), [INV("cell")])
byid["bunk"]["interactions"].insert(0, I("look", M("The bunk: a two-inch mattress on a steel shelf. The grey blanket's folded at its foot, hem coming loose."), [INV("cell"), NF("thread_taken")]))
# Preacher's goodbye, once the grille is free; Shoes's radio exchange is in his morning line
for it in byid["toilet"]["interactions"]:
    for e in it["then"]:
        if e.get("type") == "show_dialogue" and e.get("prompt", "").startswith("Preacher's voice"):
            e["choices"].insert(0, CH("Grille's off, Preacher.", [
                M("A long pause. A cough. \"Then what are you still doing talking to a toilet, son?\""),
                M("\"...Go on. Tell the river I said hello.\" One last flush, a beat longer than the others.", sfx="flush"),
                SF("goodbye_said")], [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open")), NF("goodbye_said")]))
# the tunnel: the penlight on anything in the dark lights it; the passages say what the map shows
LIGHT = copy.deepcopy(next(it for it in byid["chase_dark"]["interactions"] if it.get("item") == "penlight")["then"])
byid["chase_dark"]["interactions"].insert(0, I("hand", [M("I fumble the penlight out of my sock pocket."), *copy.deepcopy(LIGHT)], [HAS("penlight")]))
for it in items:
    if it["id"] == "penlight":
        it["examine"].insert(0, I("look", [M("Of course. The penlight."), *copy.deepcopy(LIGHT)], [INV("chase_dark")]))
insert_before("left_gate", lambda it: it["verb"] == "look", I("look", M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, cold air and the river. Birdie's map has a little sun drawn this way."), [ST("left_gate", "locked"), HAS("tunnel_map")]))
insert_before("right_passage", lambda it: it["verb"] == "look", I("look", M("Heat, hiss and an orange glow. On Birdie's map: a little fire, and NO, underlined twice."), [HAS("tunnel_map")]))
# the drone flies in from the treeline, hovers, drops the sock and leaves (drone_flyin: 32 frames at 8 fps, one-shot)
objects.append(obj("drone_flyin", "Drone", "A small black drone.", 425, 266.7, 650, 267, copy.deepcopy(byid["drone"]["interactions"]), visible=False, color=PERSON,
                   sprite=sp("drone_flyin", 260, 80, 32, 8, 2.5, loop=False)))
for it in byid["treeline"]["interactions"]:
    if it.get("item") == "steel_mirror" and has(it["then"], "set_flag", flag="signal_sent"):
        old_drone = lambda e: e.get("type") == "delay_then" and any(x.get("object") in ("drone", "sock_on_roof") for x in e["effects"])
        keep = [e for e in it["then"] if not old_drone(e)]
        it["then"] = keep + [
            DELAY(2, [M("A buzz like an angry wasp. A black drone skims the razor wire, hangs over the cage, and lets go of something. Thump: a knotted grey sock lands on the mesh roof.", sfx="drone_buzz"),
                      SHOW("drone_flyin"), SF("drone_dropped")]),
            DELAY(6.2, [HIDE("drone_flyin"), SHOW("sock_on_roof")])]
for v in views:
    if v["id"] == "yard":
        v["objects"] = [o for o in v["objects"] if o != "drone"] + ["drone_flyin"]
byid["sock_on_roof"]["sprite"] = sp("sock_on_roof", 24, 23, scale=2.5)
# Kroll and Dunleavy in the corridor beyond the shower bars (answer clicks like the bars)
objects.append(obj("shower_guards", "Guards", "Dunleavy and Kroll, outside the bars.", 870, 706.7, 180, 373, [], color=PERSON,
                   sprite=sp("shower_guards", 72, 112, scale=2.5)))
for v in views:
    if v["id"] == "showers":
        v["objects"] = v["objects"] + ["shower_guards"]
# the dummy-head hint retires once the dummy is made
for c in combinations:
    if c["result"] == "dummy_head":
        c["then"] = c.get("then", []) + [SF("dummy_made")]
flags.update({f: "false" for f in ("detector_warned", "saw_warned", "light_warned", "cam_warned", "goodbye_said", "dummy_made")})
# sprites cut from the paintings already carry the room's light: the room's sprite_filter must not tint them again
for oid in ("dummy_in_bunk", "grille_hole", "gate_open", "tray", "mirror_gone"):
    byid[oid]["sprite"]["filter"] = "none"

# ── people in the chow hall and at the yard gate answer clicks like what they stand at ──
byid = {o["id"]: o for o in objects}
for person, at in (("chow_shoes", "serving_line"), ("chow_guard", "metal_detector"), ("dunleavy_smoke", "yard_gate"), ("shower_guards", "shower_bars")):
    byid[person]["sprite"].pop("pass_through", None)
    byid[person]["interactions"] = copy.deepcopy(byid[at]["interactions"])
    if "walk_to" in byid[at]:
        byid[person]["walk_to"] = dict(byid[at]["walk_to"])

scenario = {
    "schema_version": "1.0",
    "metadata": {
        "credits": "Sound: Cough (3) by OwlStorm (freesound.org/s/151217) and shaking chain link fence vibration by FartMuffin (freesound.org/s/571421), both CC0. Music and the other effects are synthesised stand-ins.",
        "id": "isolation", "title": "Isolation",
        "description": "Sixty days in the Hole, a neighbour who talks through the toilet, a guard with debts, and a drone in the pines. A four-room prison break, and a tunnel, in the style of a 1990 VGA adventure.",
        "tagline": "Four rooms. Sixty days. One way out.",
        "author": "Adventure Engine", "difficulty": "medium", "estimated_minutes": 60,
        "difficulty_rating": 6, "play_time": "45–90 min",
        "tags": ["prison", "escape", "puzzle", "retro"], "version": "0.1",
    },
    "setting": {
        "initial_view": "cell",
        "ambient_text": "The Hole hums: a bulb, a pipe, a cough through the left wall.",
        "room_style": {"background_color": "#1c2a22", "wall_color": "#4a6b4f", "floor_color": "#5c5c57"},
        "max_score": 30,
        "dev_skip": [{"label": "Skip: drop day", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "hook_line", "pencil_stub", "stamp_book", "steel_mirror", "dummy_head", "sheet_strip")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "radio_returned",
                              "knows_debt", "tray_kept", "thread_taken", "pawn_taken", "strip_taken", "hair_taken", "soap_taken", "mirror_taken")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube", "soap_on_dish", "shower_mirror")],
            VIEW("cell")]}, {"label": "Skip: plan sent", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "bent_spork", "fishing_line", "pencil_stub", "toilet_paper", "broken_radio", "toothpaste", "butter_foil")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "tray_kept", "thread_taken", "pawn_taken")],
            SF("time", "morning"), SF("sched", "showers"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube")],
            VIEW("cell")]}, {"label": "Skip: kite read", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "spork", "butter_foil", "fishing_line", "kite")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "tray_kept", "thread_taken", "pawn_taken")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            VIEW("cell")]},
            # the start itself, for the soft-lock proof: --from-dev-skip --dev-skip 3 --then '<the warned flags set>' lets the search
            # treat the four one-time warnings as already seen (they only print a line and set their own flag), which halves the states
            {"label": "Skip: none (the start, for proofs)", "effects": []}],
        "fallbacks": {
            "look": ["In here, even that's interesting. For about a minute."],
            "hand": ["I give it a try. It gives me nothing back. Very prison of it.", "Nothing doing. It's as stuck as I am."],
            "talk": ["I talk to it. Sixty days of this and it'll start answering.", "\"Hello?\" Silence. Tough crowd."],
            "move": ["Walk into that? I've had enough walls for one lifetime."],
            "combine": ["The {a} and the {b}? Not even in here.", "I try the {a} with the {b}. Nothing. Wrong order, or wrong idea."],
            "use_item": ["That doesn't go with that. Not even in here.", "I try it. Nothing. Wrong tool, Gus."],
            "empty": {"look": ["Concrete. Painted, unpainted, peeling. It's all concrete in the end."], "hand": ["I grab a handful of air. It's the only thing in here they don't count."], "talk": ["I talk to nobody. Nobody listens. Fair."], "move": ["Three steps that way and I'm at a wall. Three steps back. Repeat for sixty days."], "use_item": ["Nothing there to use it on."]},
            "self": {"look": ["Gus Mulvaney. Forty, broke, and doing twelve years for my kid brother's worst Tuesday."], "hand": ["I pinch myself. Still here."], "talk": ["\"You're going to get out of here, Gus.\" I almost believe me."], "use_item": ["I'd rather not."]},
        },
    },
    "character": {
        "sprite_sets": {
            "idle": {"file": "sprites/gus_idle.png", "columns": 12, "rows": 3, "frame_rate": 2, "directions": ["down", "right", "up"], "talk": "talk"},
            "walk": {"file": "sprites/gus_walk.png", "columns": 6, "rows": 3, "frame_rate": 8, "directions": ["right", "down", "up"]},
            "talk": {"file": "sprites/gus_talk.png", "columns": 4, "rows": 1, "frame_rate": 0, "directions": ["down"]},
        },
        "lip_sync": "always",
        "frame_width": 55, "frame_height": 99, "scale": 2.5, "walk_speed": 130,
        "shadow": {"width": 52, "height": 10, "opacity": 0.55, "offset_y": -2},
    },
    # No phase messages: a cycle's message replaces whatever line is showing (it wiped Gus's sock line in the
    # playthrough). The camera sprite turns on screen and its motor whirs (camera_servo) on every turn instead.
    "cycles": [{"id": "camera_sweep", "phases": [
        {"id": "away", "seconds": 8},
        {"id": "watching", "seconds": 6}], "views": ["yard"]}],
    "views": views,
    "flags": flags,
    "items": items,
    "combinations": combinations,
    "objects": objects,
    "phases": [{"id": "hole", "on_enter": [M("Day one of sixty in the Hole. Cell D-14: seven feet by ten, a bunk, a steel toilet, a shelf and a door. Breakfast just came through the slot."),
                                         M("Twelve years for a robbery my kid brother Danny pulled. He was nineteen. I was the one with no record to lose."),
                                         M("Somebody on the other side of my left wall is coughing, slow and patient.")]}],
}

# ── Kroll walks the tier at night: be in the bunk (or leave the dummy there) when his light comes by ──
scenario["patrols"] = [{
    "id": "kroll_round", "when": [NIGHT], "first_after": 30, "period": 75, "warn_seconds": 5, "notice_seconds": 1.5,
    "warn_sound": "kroll_round", "warn_cue": {"shake": 1, "color": [255, 228, 150]},
    "warn_message": "Footsteps on the tier, and keys. The count. Kroll's coming: into the bunk, or leave somebody in it.",
    "sprite": sp("face_kroll", 34, 119, 8, 2, 1.0),
    "stops": [{"views": ["cell_night"], "enter": 0, "leave": 6, "path": [[833, 300], [833, 300]], "safe_when": [ST("bunk", "dummy")]}],
    "on_caught": [DIE("Count Off", "Sergeant Kroll's flashlight found you on your feet at two in the morning, and he wanted to know why. So did the warden. You can hear the count coming, footsteps and keys: be in your bunk, or leave someone there who looks like you.")],
}]
NEAR = {"type": "patrol_near", "patrol": "kroll_round"}
for o in scenario["objects"]:
    if o["id"] == "bunk":
        o["interactions"].insert(0, I("hand", [IF([ST("vent_grille", "open")], [M("I set the grille back in its hole."), SS("vent_grille", "cut"), HIDE("grille_hole")]),
                                               M("I'm under the blanket before the keys reach my door. Breathe slow. Snore a little."), START], [NEAR]))
# what time it is (the engine's status line), and the light the people stand in
scenario["setting"]["status_line"] = [
    {"when": [MORNING, YARD_DAY], "text": "Morning \u00b7 Yard day"},
    {"when": [MORNING, SHOWER_DAY], "text": "Morning \u00b7 Shower day"},
    {"when": [EVENING, F("chow_privilege"), NF("chow_left", "0")], "text": "Evening \u00b7 Chow: {flag:chow_left} left"},
    {"when": [EVENING], "text": "Evening"},
    {"when": [NIGHT], "text": "Night"},
]
for v in scenario["views"]:
    v_filter = {"cell_night": "brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)", "chase_dark": "brightness(0.25)", "chase": "brightness(0.9)"}.get(v["id"])
    if v_filter:
        v["sprite_filter"] = v_filter

# ── sound (scripts/make_audio.py makes every file; tools/chiptune.py renders the music from audio/songs/) ──
ROOM_SOUND = {   # view: (room bed, music; None keeps the music that's playing)
    "cell": ("ambient_cell", "music_cell"), "cell_night": ("ambient_cell_night", "music_night"),
    "yard": ("ambient_yard", "music_yard"), "showers": ("ambient_showers", "music_cell"),
    "chow_hall": ("ambient_chow", "music_cell"), "chase_dark": ("ambient_chase", "music_escape"),
    "chase": ("ambient_chase", "music_escape"),
}
for v in scenario["views"]:
    bed, music = ROOM_SOUND[v["id"]]
    v["ambient_audio"] = f"audio/{bed}.mp3"
    v["music"] = f"audio/{music}.mp3"
scenario["setting"]["music"] = "audio/music_cell.mp3"
scenario["setting"]["music_volume"] = 0.35
scenario["setting"]["sounds"] = {
    "item_pickup": "audio/pickup.mp3", "score": "audio/score.mp3", "death": "audio/death.mp3", "win": "audio/jingle_win.mp3",
    **{k: f"audio/{k}.mp3" for k in ("slot_clank", "door_slam", "pipe_knock", "flush", "saw_rasp", "drone_buzz",
                                      "camera_servo", "padlock_snap", "kroll_round")}}
for ph in scenario["cycles"][0]["phases"]:
    ph["sound"] = "camera_servo"

# effects on the moments that make them: (test on a message's text or an effect, sound to play with it)
def says(*words):
    return lambda e: e.get("type") == "message" and any(w in e.get("text", "") for w in words)
def shows(obj):
    return lambda e: e.get("type") == "show_object" and e.get("object") == obj
CUES = [
    (says("I flush.", "The first flush roars", "Preacher flushes. Flushes again."), "flush"),
    (says("Preacher flushes. Flushes again."), "saw_rasp"),
    (says("I knock three times", "I knock twice", "I give them two knocks"), "pipe_knock"),
    (says("door bangs shut", "walks me back to the Hole", "pats me down like"), "door_slam"),
    (says("through the slot", "slide it under the door", "slide the line under the door"), "slot_clank"),
    (shows("tray"), "slot_clank"),
    (shows("gate_open"), "padlock_snap"),
]
HITS = [0] * len(CUES)
def cue(effects):
    out = []
    for e in effects:
        out.append(e)
        tag = e.pop("_sfx", None) if isinstance(e, dict) else None
        if tag:
            out.append({"type": "play_sound", "sound": tag})
        for key in ("then", "else", "effects"):
            if isinstance(e.get(key), list):
                e[key] = cue(e[key])
        for ch in e.get("choices", []):
            ch["then"] = cue(ch.get("then", []))
        for n, (test, sound) in enumerate(CUES):
            if test(e):
                out.append({"type": "play_sound", "sound": sound})
                HITS[n] += 1
    return out
for o in scenario["objects"]:
    for it in o.get("interactions", []):
        it["then"] = cue(it.get("then", []))
for ph in scenario["phases"]:
    ph["on_enter"] = cue(ph.get("on_enter", []))
for d in scenario["setting"].get("dev_skip", []):
    d["effects"] = cue(d.get("effects", []))
for v in scenario["views"]:
    if v.get("on_enter"):
        v["on_enter"] = cue(v["on_enter"])
for it in scenario["items"]:
    for ex in it.get("examine", []):
        ex["then"] = cue(ex["then"])
for c in scenario["combinations"]:
    if c.get("then"):
        c["then"] = cue(c["then"])
unmatched = [CUES[n][1] for n, h in enumerate(HITS) if not h]
assert not unmatched, f"sound cues that matched no line (a reworded line lost its sound): {unmatched}"
assert '"_sfx"' not in json.dumps(scenario), "an sfx tag was left untranslated (a line outside the cue pass)"

txt = json.dumps(scenario, indent=2, ensure_ascii=False)
txt = re.sub(r"\[\s*(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)\s*\]", r"[\1, \2]", txt)
open(OUT, "w").write(txt + "\n")
print("objects", len(objects), "items", len(items), "views", len(views))
