"""The chow hall (step-down: three evening meals): Shoes at the counter, Tank, Ruiz, the CO and the metal detector.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .chase import *  # noqa: F401,F403  (everything the parts before this one define)

# ── THE CHOW HALL (step-down: three evening meals) ──────────────────────
KITCHEN_STEEL = ANY(HAS("steel_spoon"), HAS("pie_tin"))
# Beep Beep: he walks off the floor's right edge into the arch (the walk to a death leaves the floor), and the CO
# steps round from his post (art.py chow_guard, feet at 784, 512) to stand behind him
# polish round 5: Gus ended in the arch with his feet at the top of Ruiz's table (it is painted across the arch's foot),
# and the CO, stepped aside to the far post and in from there, stood on the table over Ruiz's head. Now nobody leaves
# the floor: the CO steps off his post to the left, in front of the serving line, as Gus starts for the arch; Gus stops
# on the open floor in front of its left post (clear of the table's corner at x 782), the arch goes off, and the CO
# steps in behind him from the left
ARCH_WALK = [(690, 560), (735, 546)]
CO_STEPS_ASIDE = (612, 526)
CO_STEPS_IN = (632, 536)
add(obj("metal_detector", "Metal Detector", "A walk-through metal detector at the door.", 767, 145, 183, 250, [
    I("look", M("A walk-through metal detector at the only door, a CO beside it with a wand. Since the spoons went missing, they check every man going out for kitchen steel.")),
    # one warning, then the death
    *same_as(I("hand", DLG("\"Done, Mulvaney?\"", [
        # said in the hall first; the steel is found, or the cell comes up, once his line is said (walk_back, shared.py)
        walk_back("Done. Walk me back.", [HIDE("cornbread_tray"), HIDE("cornbread_tray_empty")], [IF([KITCHEN_STEEL], [IF([NF("detector_warned")],
            [M("I'm two steps from the arch when I feel the steel against my ribs. That thing will sing. Put it back where I found it first."), SF("detector_warned")],
            # shown (round 21): the arch goes off (the red pulse, the alarm), and the CO steps in from his post
            # walked (the independent panel's round 24): he goes to the arch with the steel on him, it goes off as he
            # steps under it, and the CO turns from his post onto him
            [MOVE_OBJ("chow_guard", [CO_STEPS_ASIDE], 0.9, facing="left"), TRAVERSE(ARCH_WALK, from_here=True, facing="right", then=[
                CAUGHT(DIE("Beep Beep", "The metal detector at the chow hall door went off like a fire alarm, and the CO found the kitchen's steel on you before you'd cleared it."),
                    STEP_(1.2, CUE("red_pulse"), sound="siren_distant"),
                    STEP_(1.6, MOVE_OBJ("chow_guard", [CO_STEPS_IN], 0.8, facing="right"), sound="cuffs", set_="surrender"), facing="right")])])],
            [SF("tank_standing", "false"), SF("tank_rising", "false"), ARRIVE("cell", IN_CELL, **DOOR), 
             # the sock's line after the bell's (both voiced since batch 7: one hand-built sequence, as chain_all can't
             # move the sock's deeds ahead of a line that reads its flags)
             SEQ(BEAT_(M("The bell. Trays up, one line, through the detector. The CO wands my pockets for kitchen steel and waves me on. The long walk back, and D-14's door bangs shut. Back to the quiet.", sfx="door_slam")),
                 BEAT_(copy.deepcopy(SOCK_BACK), after_voice=True, wait=0.5), in_view=False), *BACK_IN])]),
        CH("Not yet.", [M("\"Bell's soon. Eat.\"", speaker="CO")]),
    ])), "talk", "move"),
    # the obvious tries on the CO at the arch (round 14 Veteran): his wand is for exactly these
    I("use_item", M("Show the man with the wand the exact thing his wand is for? I keep my jumpsuit zipped and my face boring."), item="pie_tin"),
    I("use_item", M("I keep the spoon flat against my wrist and walk the long way round the CO. Not today."), item="steel_spoon"),
    I("use_item", M("Stamps, in front of the whole hall, to a CO who owes nobody? It's Dunleavy who has the debt, not this one."), item="stamp_book"),
], color=NAV, label="Detector (back)"))

# Polish round 10 (a tour stop filmed after his walk): from the floor point nearest the counter's middle (600, 522) he
# stood square in front of Shoes and hid him, ladle and all, while Shoes served him: he takes his tray from the
# counter's left, side-on to Shoes, so the ladle plays beside him
AT_SHOES = (490, 526, "right")
add(obj("serving_line", "Serving Line", "The steam table, and Shoes behind it.", 331, 298, 412, 204, [
    I("look", M("The serving line: steam trays, a sneeze guard nobody has ever sneezed on politely, and Shoes in a hairnet, waving a ladle like a conductor.")),
    I("hand", M("I take a tray. Chili mac. It's mostly mac. The chili is a rumor.", sfx="tray_clank")),
    I("talk", RANDOM(
        "\"Corner table's Ruiz. Runs the book. Half the COs owe him. Don't sit there unless you've got something he wants.\"",
        "\"Big fella at the left table is Tank. Give Tank your cornbread. Everybody gives Tank their cornbread.\"",
        "\"Detector by the door's new. They lost a whole drawer of spoons. Now they wand you for kitchen steel.\"")),
    I("use_item", [M(SHOES_MAGIC, sfx="radio_sax", speaker="Shoes"),
                   M(SHOES_STAMPS, speaker="Shoes"),
                   REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)], item="fixed_radio"),
    I("use_item", M("Shoes sees the shape under my jumpsuit and gets very interested in his steam tray. \"Didn't see that, D-14. Don't make me see it twice.\""), item="pie_tin"),
    I("use_item", M("\"Put that back where it lives,\" Shoes says out of the side of his mouth, still scooping. \"They wand you, then they wand me.\""), item="steel_spoon"),
    I("use_item", M("Shoes winces at his dead radio. \"Don't show me the body, D-14. Bring it back breathing.\""), item="broken_radio"),
    I("use_item", M("Shoes turns the dial. Nothing. \"Nice and shiny, and still dead. One of them battery tabs is gone, man.\""), item="cleaned_radio"),
], walk_to=AT_SHOES))

add(obj("kitchen_door", "Kitchen Door", "A swinging door with a porthole.", 75, 169, 126, 300, [
    I("look", M("The kitchen door, with a porthole window greasy enough to fry on. Through it: steam, knives on chains, and a cook singing opera.")),
    I("hand", M("A CO by the wall clears his throat. I let go of the door like it's hot. It is, a bit.")),
    I("move", M("Inmates on step-down don't go in the kitchen. That's the deal, and the CO's face says it twice.")),
    I("talk", M("Through the porthole, the cook hits a high note. I applaud. He bows.")),
]))

add(obj("dish_cart", "Dish Cart", "A cart of stacked aluminum pie tins.", 209, 300, 122, 197, [
    I("look", M("A cart of aluminum pie tins, stacked and scrubbed so shiny you could signal a ship with one. Which is a thought.")),
    I("hand", [M("I slide a pie tin under my shirt. Cold, shiny, and very, very metal. The detector by the door is going to love this."),
               M("Shiny's good. Shiny that can't get past a detector is just a pie tin."), ADD("pie_tin")], [NHAS("pie_tin")]),
    I("hand", M("One's plenty. One might already be one too many.")),
    I("talk", M("\"Lemon meringue, Thursdays?\" The cart doesn't answer. Carts never do.")),
    I("use_item", [M("I slide the tin back onto the stack. The CO's still watching the clock. I think."), REM("pie_tin")], item="pie_tin"),
]))

# Where he stands for the left table and Tank: the floor's left edge, as near the table end as the floor goes, side-on
# (owner, Dec 17 2026: use things from a spot near them; the floor's corner (370, 712) was the nearest point to the box)
SPOON_AT = (296, 538)                                   # the spoon's middle, near the table's end (art.py)
AT_TABLE = take_spot("take", SPOON_AT, "left")          # his hand on it from the floor's end (shared.py TAKE)
AT_TANK = (380, 556, "left")    # the back of the floor, level with Tank's end of the table
add(obj("left_table", "Steel Table", "A steel table bolted to the floor.", 0, 511, 328, 201, [
    I("look", M("A steel table, bolted down, with stools bolted down, and somebody's spoon left behind on it. A real steel spoon, not a spork. In here that's jewelry."), [NHAS("steel_spoon"), NF("spoon_gone")]),
    I("look", M("A steel table, bolted down. Tank's table. Everything on it is Tank's, including, if he decides so, me.")),
    I("hand", [M("I palm the spoon. Real steel. Preacher did his mortar with one of these. Getting it past that detector is another story."),
               M("And the mortar's done anyway. What that grille wants is a hacksaw, not a spoon."),
               TAKE("take", "left", ADD("steel_spoon"), SF("spoon_gone"), HIDE("spoon_on_table"))], [NF("spoon_gone")]),
    I("hand", M("I wipe the table. Old habits.")),
    I("talk", M("I say grace. Tank stares. I add a line about Tank.")),
    I("use_item", [M("I set the spoon back on the table, casual, like I was admiring the craftsmanship."), REM("steel_spoon"), SF("spoon_gone", "false"), SHOW("spoon_on_table")], item="steel_spoon"),
], walk_to=AT_TABLE))

# Tank: cornbread first, then he talks. On the first meal (chow_left "2": the first visit, the only one Dunleavy
# makes him take) the one free seat is across from Tank, and Tank opens the conversation (FIRST_MEAL, below). The
# right answer buys the lesson every later scene needs: who Ruiz is, and what his marker is worth to a guard.
RUIZ_LESSON = [
    M("\"Since you got manners. Corner table, the neat one with the glasses? Ruiz. Runs the book: dogs, cards, the ball game, anybody's tab.\"", speaker="Tank"),
    M("\"Half the COs on this block are in that little notebook. A guard on Ruiz's pages does what Ruiz says, or the warden reads the page.\"", speaker="Tank"),
    M("\"And a page Ruiz tears out and marks paid? That guard owes whoever brought it. Remember that, new man.\"", speaker="Tank"),
    M("A guard on somebody's books is a guard with a price. Worth knowing, in a place where guards hold every key."),
]
# The deal shown (the independent panel's round 26: the reach landed on the dish cart behind, and no tray moved): he
# stands at the end of Tank's table (AT_TABLE: his hand on its top, side-on), and with his hand on it the tray slides
# down the table to Tank (cornbread_tray, build_reactions.py: a steel tray and its square of cornbread, drawn in code),
# then Tank nods (reactions.py SAID) as he says so. Round 29 (the independent panel's round 28: the tray faded out as it
# arrived): it stops in front of Tank, beside his stack (cornbread_stack, below), and stays for the meal; the walk back
# to the cell puts it away (the detector's walk_back), so each visit starts with the table as it was.
TRAY_FROM, TRAY_TO = (302, 546), (200, 530)    # the tray's bottom-centre under his hand (frame 1's hand at x 308), and in front of Tank
def TRAY_SLIDE():
    return [MOVE_OBJ("cornbread_tray", [TRAY_FROM], 0), SHOW("cornbread_tray"), MOVE_OBJ("cornbread_tray", [TRAY_TO], 0.9)]

def SLID():
    # round 30 (the independent panel's round 29: "Tank eats a square while the tray keeps its own"): the slid tray gives
    # way to the bare one as Tank's chew starts on the first line (reactions.py SAID: the chew, then the nod); a deed, so
    # in the first beat with the line, never a later one
    return [HIDE("cornbread_tray"), SHOW("cornbread_tray_empty"),
            M("I slide it over. Tank nods once. In here that's a friendship. I'll take it."),
            M("\"Your neighbor. The old man. Took care of me my first year. You get him something nice.\"", speaker="Tank")]

# Food Fight's card (round 26: "cornbread" and "Tank" were each said three times; reworded and re-recorded by David)
FOOD_FIGHT = "You told Tank to get his own cornbread. He did, and then he got yours, and then you woke up in the infirmary with thirty more days in the Hole. Everybody gives Tank their cornbread."
# The swing and punch frames (build_reactions.py tank_swing) are 125 game px wide, his body at x `lean` in them
# (1 cocked, 5 punching) where it is at 0 in his 67-wide standing frame: placed so his body stands where it stood, the
# cocked frame's anchor is TANK_STAND_X + (125 - 67) - 2 * lean. He comes TANK_STEP along the table (still behind it:
# the table runs to x 328) so the punch's fist (its frame's column 108) reaches Gus's chest at AT_TABLE.
TANK_STAND_X, TANK_EDGE_Y = 127, 509.3
TANK_SWING_X = TANK_STAND_X + (125 - 67) - 2 * 1
TANK_STEP = 84
TANK_AT_GUS = (TANK_SWING_X + TANK_STEP, TANK_EDGE_Y)
TANK_PUNCH_X = TANK_STAND_X + (125 - 67) - 2 * 5 + TANK_STEP
TANK_LEGS_AT = (129, 669.3)   # his legs under the table (tank_legs, tank_stand_legs), and where the swing carries them
TANK_LEGS_AT_GUS = (TANK_LEGS_AT[0] + TANK_STEP, TANK_LEGS_AT[1])

def tank_talk():
    return DLG("\"That your cornbread?\"", [
        # a new meal each visit, so the kindness can be repeated and nothing remembers it (no bit in the proof); the
        # first meal's answer goes on to Ruiz (chow_left "2" holds only during the first visit)
        # shown, not told (the independent panel's round 25): he steps up to Tank's table and slides the tray over with
        # his own hand-out frame (the reach set, side-on), then says it turned to us while Tank nods (reactions.py SAID)
        CH("\"It's your cornbread, Tank.\"", [TRAVERSE([AT_TABLE[:2]], from_here=True, facing="left", then=[
            {"type": "play_pose", "facing": "left", "steps": [{"sprite_set": "take", "seconds": 1.2, "sound": "tray_clank", "effects": TRAY_SLIDE(), "at_frame": 1}], "then": [
                # one talk per branch (chain_all: a branch inside a talk holds one voiced line, and the Ruiz lesson is
                # voiced since batch 7): the first meal's goes on to Ruiz
                IF([F("chow_left", "2")], SLID() + copy.deepcopy(RUIZ_LESSON), SLID())]}])]),
        # no near miss (the owner, Dec 19 2026: "we don't have to be so forgiving"): Dunleavy warned him as he walked
        # in (TANK_TIP, cell.py), so the wrong answer kills; Tank gets up (tank_stand, below) and the card follows
        # the blow lands (the independent panel's round 26: a fist thrown from a table-width away): Tank up (0.6 s),
        # his fist cocked, along the table to the end where Gus stands (TANK_COMES), then the punch as Gus buckles
        # polish round 6 (the independent panel: seated to standing in one pop, his seated shins under a standing man):
        # halfway up for a beat (tank_rise), then up, his standing legs under the table from the rise on and carried
        # along the table with the swing (tank_stand_legs)
        CH("\"Get your own.\"", [TRAVERSE([AT_TABLE[:2]], from_here=True, facing="left", then=[SF("tank_rising"), CAUGHT(DIE("Food Fight", FOOD_FIGHT), STEP_(0.35), STEP_(0.5, SF("tank_standing")), STEP_(0.5, SF("tank_swing"), sound="tray_clank"), STEP_(0.5, MOVE_OBJ("tank_swing", [TANK_AT_GUS], 0.45), MOVE_OBJ("tank_stand_legs", [TANK_LEGS_AT_GUS], 0.45)), STEP_(1.6, SF("tank_punch"), CUE("flash"), CUE("shake"), set_="collapse"), facing="left")])]),
        CH("\"Look! A guard!\"", [M("Tank doesn't look. Tank laughs, a sound like a truck starting, and takes the cornbread anyway. Fair.")]),
        # asking before paying: the cornbread is the price of the answer
        # since batch 11 every line here is voiced, Gus's question too: one voiced line a branch, so the "Manners
        # first." branch is two IFs (chain_all says each after the one before)
        CH("\"Who's the man in the corner?\"", [IF([F("chow_left", "2")],
            [M("\"Manners first.\"", speaker="Tank")],
            [M("\"Ruiz. Keeps the book. A page he marks paid, the guard owes whoever brought it.\"", speaker="Tank")]),
            IF([F("chow_left", "2")], [M("He taps the bare spot beside his tray where my cornbread ought to be.")])]),
    ])

add(obj("tank", "Tank", "A very large man at the left table.", 128, 509.3, 124, 156, [
    I("look", M("Tank: six-foot-six, arms like the pipes in my wall, and a stack of cornbread in front of him donated by everyone with sense.")),
    I("hand", M("I am not touching Tank. Nobody touches Tank.", sfx="tray_clank")),
    I("use_item", M("Tank looks at it, looks at me, goes back to his cornbread.", sfx="tray_clank"), item="fixed_radio"),   # his spoon comes down on the tray: a warning
    I("use_item", M("I tilt the pie tin so Tank can see himself in it. He checks a front tooth and goes back to eating."), item="pie_tin"),
    I("use_item", M("Tank eats cornbread with his hands. A spork at this table is an insult he decides not to hear."), item="spork"),
    I("use_item", M("Tank already has a spoon. By the size of him he's had several of everybody's."), item="steel_spoon"),
    I("use_item", M("Tank weighs the stamp book in a hand the size of the tray and gives it back. At this table, cornbread spends better."), item="stamp_book"),
    I("talk", tank_talk()),
], color=PERSON, sprite=sp("chow_tank_r", 60, 58, 15, 1.5, **mouth("chow_tank_r", "Tank")), visible_when=[NF("tank_rising")], walk_to=AT_TANK))
# halfway up, a beat before he stands (build_props.py chow_tank_rise: the standing bust half the climb lower)
add(obj("tank_rise", "Tank", "A very large man, getting up.", 127, 509.3, 138, 184, [],
        color=PERSON, sprite=sp("chow_tank_rise", 67, 69, pass_through=True), visible_when=[F("tank_rising"), NF("tank_standing")]))
# Tank on his feet when told to get his own cornbread (build_props.py tank(): the same sheet as the seated Tank), in
# his seat's place, the same table edge under him, as the Food Fight card comes up
add(obj("tank_stand", "Tank", "A very large man, standing.", 127, 509.3, 138, 206, copy.deepcopy(the("tank")["interactions"]),
        color=PERSON, sprite=sp("chow_tank_stand", 67, 79, **mouth("chow_tank_stand", "Tank")), visible_when=[F("tank_standing"), NF("tank_swing")], walk_to=AT_TANK))
# the blow before Food Fight's card (the independent panel's round 25: the card came with no blow shown): Tank's fist
# cocked by his head, leaning two pixels toward Gus (build_reactions.py tank_swing, drawn from his standing frame),
# then a flash and a shake as Gus goes down; a flag set only on the way to the card, read only by these two pictures
add(obj("tank_swing", "Tank", "A very large man, swinging.", TANK_SWING_X, TANK_EDGE_Y, 250, 206, [],
        color=PERSON, sprite=sp("chow_tank_swing", 125, 79, pass_through=True), visible_when=[F("tank_swing"), NF("tank_punch")]))
# the punch, at the table's end (in front of Gus's figure, so the fist lands on him and not behind him)
_punch = add(obj("tank_punch", "Tank", "A very large man, punching.", TANK_PUNCH_X, TANK_EDGE_Y, 250, 206, [],
        color=PERSON, sprite=sp("chow_tank_punch", 125, 79, pass_through=True), visible_when=[F("tank_punch")]))
_punch["layer"] = "front"
# the cornbread's tray, slid down Tank's table (TRAY_SLIDE): shown from the slide until he walks back to the cell
add(obj("cornbread_tray", "", "", TRAY_FROM[0], TRAY_FROM[1], 60, 24, [], visible=False,
        sprite=sp("cornbread_tray", 30, 9, pass_through=True)))
# the same tray bare in front of Tank (round 30, the panel's round 29: he ate a square while the tray kept its own): it
# takes the slid tray's place as Tank chews over his line about the old man (reactions.py SAID), until the walk back
add(obj("cornbread_tray_empty", "", "", TRAY_TO[0], TRAY_TO[1], 60, 24, [], visible=False,
        sprite=sp("cornbread_tray_empty", 30, 9, pass_through=True)))
# Tank's stack of cornbread, between his hands on the table (his Look says it is there: build_reactions.py STACK);
# always shown, clicks go through to Tank
STACK_AT = (146, 528)
add(obj("cornbread_stack", "", "", *STACK_AT, 30, 24, [], sprite=sp("cornbread_stack", 15, 9, pass_through=True)))

def ruiz_takes_radio():
    return [M("I hand him Shoes's little radio. Sorry, Shoes. I'll owe you a saxophone. Ruiz clicks it on and closes his eyes for a whole bar."),
            M("\"Dunleavy's marker. Paid in full. Tell him who paid it.\"", sfx="paper_tear", speaker="Ruiz"),
            REM("fixed_radio"), ADD("ruiz_marker"), SF("marker_given")]

def ruiz_radio_confirm():
    """Giving Ruiz the radio costs Shoes his (and the stamps' points): asked first, by talk or by hand."""
    return DLG("Shoes's radio. He's been waiting on it since Tuesday, and he was going to pay me in stamps. Give it to Ruiz anyway?", [
        CH("Give Ruiz the radio.", ruiz_takes_radio()),
        CH("Not yet. Shoes first, maybe.", [M("I keep the radio in my pocket. Ruiz doesn't even look up.")])])

def _ruiz_ch(label, then, when=None):
    """A choice Gus says aloud to Ruiz, built as its own talk (polish round 11: the automatic talk left him turned to
    camera, where his own line turned him, through Ruiz's answer): his words with the deeds, then each of Ruiz's lines
    after the voice before it, the first turning him back to face Ruiz across the table."""
    quoted = '"' + label.strip().strip('"') + '"'
    lines = [e for e in then if e.get("type") == "message"]
    if not lines or not VOICES.get(quoted, "").startswith("audio/voice/ch_"):
        return CH(label, then, when)
    state = [e for e in then if e.get("type") != "message"]
    beats = [BEAT_(*state, M(quoted, speaker="Gus"))]
    beats += [BEAT_(*([FACE_RUIZ] if i == 0 else []), m, after_voice=True, wait=0.5) for i, m in enumerate(lines)]
    return CH_SAID(label, [SEQ(*beats)], when)

FACE_RUIZ = {"type": "set_character", "facing": "right"}

def ruiz_choices():
    CH = _ruiz_ch   # noqa: N806
    return [
        CH("\"Any of the guards on your books?\"", [M("\"Dunleavy. Three hundred, by Friday. A tired man, Dunleavy. Tired men pay late.\"", speaker="Ruiz"), SF("knows_debt"), SCORE("debt", 2)], [NF("knows_debt")]),
        CH("\"What would it take to clear Dunleavy's marker?\"", [M("\"Clear it? Ha. My cell is quiet as a coffin, Mulvaney. Bring me music and I'll tear the page out.\"", speaker="Ruiz"),
                                                                 M("\"What Dunleavy does then is between him and his conscience. And you.\"", speaker="Ruiz")], [F("knows_debt"), NF("marker_given")]),
        # the trade costs Shoes his radio (and the stamps' three points): Gus says so before it's done, so it's a choice
        CH("\"Here. It plays.\"", [ruiz_radio_confirm()], [HAS("fixed_radio"), NF("marker_given")]),
        CH("\"Heard anything about birds over the yard?\"", [M("\"Birds? Every month, birds. Some carry phones. Some carry worse. A wise man watches the camera, and waves at the trees when it isn't watching.\"", speaker="Ruiz")]),
        CH("\"Never mind.\"", [M("\"Mm.\"", speaker="Ruiz")]),
    ]

# at the near end of his table, side-on to him, on the floor's right edge (the floor nearest Ruiz put Gus over him;
# polish round 6: from (640, 660) he held the conversation from mid-hall, about 250 units off): a row in front of
# the CO at the detector, who stands behind him, and clear of the table's stools
# Polish round 7 (the independent panel asked for (770, 600), left of the first stool): that is the stool itself; the
# floor's right edge at this row is about x 700 (the stools are cut out of the mask, rule 16), so he stands on it,
# the floor point the engine already walked him to, beside the first stool, facing Ruiz
# Polish round 8 (the independent panel: still about 200 units off, 115 short of the table's end): the floor has a
# notch of open tile between the table's end and the near stool (build_floors.py), and he stands in it, about 50
# units from the table's end and clear of both stools
# Polish round 9 (the independent panel: the engine stopped him at (719, 584), where his front lay across the standing
# CO's legs and baton): 29 units further left, so his chest and fist (about 33 units in front of his feet, measured
# on the shot) end short of the CO's baton (from about x 728; the CO's feet at 764, 512); the box keeps off his head
# on its own (DialogueOverlay roomBeside)
# Polish round 10 (the independent panel: clear of the baton, but his face a hand from the CO's chest and Ruiz about
# 170 units off, so the talk read as Gus at the guard): in front of the CO, the CO behind him, on the notch run on
# between the two stools (build_floors.py), facing Ruiz across the table's end about 120 units off
# Polish round 11 (the independent panel: the CO's head sat straight above his, chin on his crown, a two-headed stack):
# 20 units left along the notch, and the CO 20 units right at the detector (art.py), so their heads sit side by side
AT_RUIZ = (745, 594, "right")
add(obj("ruiz", "Ruiz", "A neat man at the corner table.", 890, 510.7, 128, 155, [
    I("look", M("Ruiz: pressed jumpsuit, reading glasses, a little notebook, and nobody within three seats of him unless invited. He runs the book. Half the guards owe him money.")),
    I("hand", M("I keep my hands to myself. Ruiz has a three-seat moat, and I can't swim.")),
    I("talk", DLG("\"Our business is done, D-14. Enjoy your evening.\"", ruiz_choices()[3:]), [F("marker_given")]),
    # the long greeting until they've done business; after that a short one (owner, Dec 21 2026: the long line every
    # time was too much). Keyed on what the game already tracks (the debt asked about, or a later meal), not a flag of
    # its own: a "greeted" flag tripled every proof segment, since the search keeps it as one more bit of state
    I("talk", DLG("\"Mulvaney. Something I can do for you?\"", ruiz_choices()), [ANY(F("knows_debt"), F("chow_left", "1"), F("chow_left", "0"))]),
    I("talk", [DLG("\"D-14. The new man in Preacher's old hole. Sit, if you have business.\"", ruiz_choices())]),
    I("use_item", ruiz_radio_confirm(), [NF("marker_given")], item="fixed_radio"),
    I("use_item", M("\"Stamps I have, Mulvaney. What I don't have is music. My cell is quiet as a coffin.\"", speaker="Ruiz"), item="stamp_book"),
], color=PERSON, sprite=sp("chow_ruiz_r", 64, 65, 4, 1.5, **mouth("chow_ruiz_r", "Ruiz")), walk_to=AT_RUIZ))   # writing in his notebook, at Tank's size (build_props.py people_v2)
# Their shins and sandals under the tables, so they read as sitting, not as busts on the table top (owner, Dec 5 2026);
# shown with the man (visible_with), answering like him. Tank's are his own legs, cut from the same figure as his bust
# (build_props.py tank(), owner, Dec 19 2026: "Tank's legs don't match his body"), sitting and standing; Ruiz's are
# Gus's shins (build_props.py seated_legs)
# the legs are in the table's shadow (the redrawn room's navy and teal under the tables, Dec 19 2026), in the busts'
# own orange (round 21 Polish: at saturate 0.85 they read browner than the man above the table; their jumpsuit is
# drawn deeper, HSV saturation 0.90 against the busts' 0.71-0.77, and 0.75 brings it level at the shadow's brightness)
UNDER_TABLE = "brightness(0.55) saturate(0.75)"
# Polish round 6: Tank's legs by his own flags, not by the bust (the seated pair through the rise, the standing pair
# from when he is up through the swing and the punch, which have no legs of their own)
_LEGS_WHEN = {"tank": dict(visible_when=[NF("tank_standing")]), "tank_stand": dict(visible_when=[F("tank_standing")])}
for _who, _x, _y, _w, _h in (("tank", *TANK_LEGS_AT, 57, 36), ("tank_stand", *TANK_LEGS_AT, 57, 36), ("ruiz", 891, 634.7, 37, 25)):
    add(obj(f"{_who}_legs", the(_who)["name"], f"{the(_who)['name']}'s feet under the table.", _x, _y, _w * 2, round(_h * 2 / 0.75),
            copy.deepcopy(the(_who)["interactions"]), color=PERSON, sprite=sp(f"chow_{_who}_legs", _w, _h, pass_through=True, filter=UNDER_TABLE),
            **_LEGS_WHEN.get(_who, dict(visible_with=_who)), walk_to=AT_RUIZ if _who == "ruiz" else AT_TANK))

add(obj("chow_clock", "Clock", "A big wall clock behind a cage.", 441, 111, 77, 97, [
    I("look", M("A wall clock in a cage. Twenty minutes per meal. The minute hand moves like it's on step-down too.")),
    I("hand", M("Caged. Like the rest of us. At least it's going somewhere.")),
    I("talk", M("\"Slow down.\" It doesn't. Typical.")),
]))

# The first meal: the one table where nobody stares is across from Tank (Dunleavy's tip, said as he walks in, names him);
# Gus walks in from the door and on to the end of Tank's table, and Tank opens with the cornbread question. Round 26
# (the independent panel: about 65 s locked from the showers' "Done" to Tank's question): the stools line that said
# so again is cut (the walk shows it), and the walk to the table is the walk-in's own continuation, held as one locked
# moment (SEQ locked: no click lands mid-walk), so the question comes about 3 s after the door.
# The walk to Tank waits for his walk in from the door to end (WALK_IN_S: a traverse taken during the walk-in is dropped
# by the player's walk-in, so he stood in the aisle while the game had him at the table); the menu waits for the tip,
# which outlasts both walks (about 4.4 s) by several seconds.
WALK_IN_S = 2.0
# Round 29 (the independent panel's round 28: the meal's locked stretch): Dunleavy's tip (TANK_TIP, cell.py) is said
# here, behind him in the doorway, as Gus walks in toward the man it names, and Tank's question waits for it.
# Round 30 (the panel's round 29: Tank's menu came up over Dunleavy's caption, two portraits at once): the question waits
# 0.7 s after the tip's voice, past its caption's half-second hold, and the player holds any menu while a caption is up.
# Round 32 (the panel's round 31): "Not yet." is answered once, at the door (cell.py forced_chow); the hall's "Clock's
# running." after it said the same thing again, so it and its flag are gone.
def _first_meal():
    walk = DELAY(WALK_IN_S, [{"type": "traverse", "from_here": True, "path": [list(AT_TABLE[:2])], "sprite_set": "walk", "facing": AT_TABLE[2]}])
    return SEQ(BEAT_(M(TANK_TIP, lock_input=True, speaker="Dunleavy"), walk),
               after_said(TANK_TIP, tank_talk(), gap=0.7), locked=True)
FIRST_MEAL = [IF([F("chow_left", "2")], [_first_meal()])]

V["chow_hall"] = view("chow_hall", "Chow Hall", None, (540, 640),
    ["chow_shoes", "chow_guard", "serving_line", "kitchen_door", "dish_cart", "left_table", "spoon_on_table", "tank", "tank_rise", "tank_stand", "tank_swing", "tank_punch", "cornbread_tray", "cornbread_tray_empty", "cornbread_stack", "ruiz", "tank_legs", "tank_stand_legs", "ruiz_legs",
     "chow_clock", "metal_detector"], on_enter=FIRST_MEAL,
    hints=[
    H("Twenty minutes with other people. Talk to them: Shoes on the line, Ruiz in the corner, and be nice to Tank."),
    H("Ruiz holds Dunleavy's debt. Ask him what would clear it.", [NF("marker_given"), NF("bribed"), F("knows_debt")], "Debts have owners. Somebody in this room keeps a book."),
    H("Ruiz wants music. Shoes's radio plays, once it's fixed.", [HAS("fixed_radio"), NF("marker_given")], nudge="Ruiz's cell is too quiet. You have something that isn't."),
    H("Anything metal sets off the detector at the door. Put it back where you found it before you leave.", [KITCHEN_STEEL], nudge="That detector at the door doesn't like kitchen steel."),
])

if MARSH:   # a picture to watch, not a room to walk: no floor, nothing to click; Gus (hiding since the pipe) is played
    # by sprites drawn in code from his own frames (build_marsh.py prints the fields). Owner, Dec 24 2026: "have him
    # crawling out of the pipe in an animation and then face away with the dialog and hold up the king stuff": he
    # edges out of the pipe's mouth on his knees (gus_emerge: the dark inside the pipe swallowing what is still in it),
    # gets up, walks along the mud flat (gus_marsh_walk) and wades in to the knee (gus_wade_in), then stands with his
    # back to us looking out at the drone and the tower (gus_king), and raises the king to its camera. He turns to us for
    # his own lines after it, his mouth moving (polish round 6, Ground Rule 27: chase.py in_turn), and back before the card.
    add(obj("gus_emerge", "Gus", "Me, crawling out of the pipe.", *marsh_at(((MARSH_ART.EMERGE_BOX[0] + MARSH_ART.EMERGE_BOX[2]) / 2, MARSH_ART.EMERGE_BOX[3])), 228, 368, [], color=PERSON,
            sprite=sp("gus_emerge", 114, 138, 8, EMERGE_FPS, loop=False, pass_through=True, sequence=EMERGE_SEQ)))
    add(obj("gus_marsh_walk", "Gus", "Me, out of the pipe.", *marsh_at(MARSH_ART.WALK_FROM), 136, 344, [], color=PERSON, visible=False,
            sprite=sp("gus_marsh_walk", 68, 129, 6, 6.5, pass_through=True)))
    add(obj("gus_wade_in", "Gus", "Me, wading into the marsh.", *marsh_at(MARSH_ART.SHORE), 136, 344, [], color=PERSON, visible=False,
            sprite=sp("gus_wade_in", 68, 129, 8, round(8 / WADE_S, 2), loop=False, pass_through=True)))
    # his back to us, knee-deep: arms down, the king in his fist at his head (king_up, on "hold it up"), the king held
    # high against the sky (king_high, a beat later); build_marsh.py king_frames
    add(obj("gus_king", "Gus", "Me, knee-deep in the marsh.", *marsh_at(MARSH_ART.WADE_TO), 164, 333, [], color=PERSON, visible=False,
            sprite=sp("gus_king", 82, 125, 7, 0, pass_through=True, **gus_talk("gus_king"),
                      # facing us with the king still in his raised fist when he carried it out, or arms down; the
                      # three-quarter frame between back and front as he turns each way (polish round 7: the king
                      # vanished as he popped round; build_marsh.py TURN_FRAMES, chase.py TURN/TURN_BACK)
                      frame_when=[{"when": [F("marsh_turned"), F("king_high")], "frame": 4}, {"when": [F("marsh_turned")], "frame": 3},
                                  {"when": [F("marsh_turning"), F("king_high")], "frame": 6}, {"when": [F("marsh_turning")], "frame": 5},
                                  {"when": [F("king_high")], "frame": 2},
                                  {"when": [F("king_up")], "frame": 1}, {"when": [], "frame": 0}])))
    add(obj("marsh_drone", "Drone", "The drone.", *MARSH_ART.DRONE_AT, 84, 35, [], color=PERSON,
            sprite=sp("marsh_drone", 42, 13, 2, 8, pass_through=True)))
    # its light down onto him once its loop ends low over him (build_marsh.py drone_cone: the painted tower's beam ran to
    # the drone, so the drone's light read as pointed at the tower; round 29), as painted (no grade). Round 30 (the
    # independent panel's round 29: in front of him it was a grey veil over his face, cut straight across his chest):
    # behind him (first in the view's objects: the marsh has no floor, so its sprites are drawn in list order; the floor
    # layer says the same wherever there is one), warm, down round him to the water and thinning out there
    _cone = add(obj("marsh_drone_cone", "", "", 601, 618.7, 174, 387, [], visible=False,   # build_marsh.py prints it
                    sprite=sp("marsh_drone_cone", 87, 145, pass_through=True, filter="none")))
    _cone["layer"] = "floor"
    V["marsh"] = {"id": "marsh", "name": "The Marsh", "background_key": "ending_marsh", "background_file": "backgrounds/ending_marsh.webp",
                  "character": {"x": 604, "y": 660, "facing": "up", "sprite_set": "idle"}, "objects": ["marsh_drone_cone", "gus_emerge", "gus_marsh_walk", "gus_wade_in", "gus_king", "marsh_drone"],   # the light first: behind him (no floor here, so drawn in this order)
                  "hints": [H("You made it. Nothing left to do but stand in the water and watch the sun come up.")],
                  "enter_fade": 2.5, "ambient_text": "", "camera_drift": {"zoom": 1.03, "seconds": 24},
                  "sprite_filter": "brightness(0.72) saturate(0.8) sepia(0.25)"}   # first light: the sprites as dim and warm as the dawn
views = [V[v] for v in ("cell", "cell_night", "yard", "showers", "chase_dark", "chow_hall", "chase") + (("marsh",) if MARSH else ())]
