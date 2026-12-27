"""The cell, by day and at night (one set of objects; cell_night shows them under the night light): the door, the bunk, the
book code, Preacher through the pipe, the grille, the dummy.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .shared import *  # noqa: F401,F403  (everything the parts before this one define)

# ── THE CELL ─────────────────────────────────────────────────────────────
WINDOW_LOOK = "A window exactly four inches wide. Sky, a strip of it. Somewhere past that: a marsh, a river, and Danny, who writes every month to say sorry. I never write back."
DOOR_LOOK = "Half an inch of riveted steel. A wired-glass window, a food slot, and a gap underneath you could slide a letter through. Or a line."
DOOR_FIRST = [IF([NF("door_seen")], [M(DOOR_LOOK)]), SF("door_seen")]   # the description, the first Look only
# the obvious tries with the hacksaw (the panel's round 10): the door and its window and slot, the yard's cage, the shower bars
SAW_THE_DOOR = [I("use_item", M("Half an inch of riveted steel, ten feet from Kroll's desk? The grille's the soft spot, and Preacher already did half the work."), item=x)
                for x in ("hacksaw_blade", "wrapped_blade")]
SAW_THE_CAGE = [I("use_item", M("Saw the cage in broad daylight, with Dunleavy right there? Tonight. Through the wall."), item=x)
                for x in ("hacksaw_blade", "wrapped_blade")]
# ── Step-down chow: Dunleavy walks him to the chow hall, three evenings in all ──
CHOW_CALL = "\"Chow, Mulvaney. Step-down. You coming or not?\""
# its take cut at its pauses: "stamped and initialed" and "Approved the same day." (round 27), "D-14," (round 30): 9.95 s, was 11.0
SAME_DAY_SLIP_LINE = "The slot bangs and a slip drops through ahead of the keys: STEP-DOWN PROGRAM, EVENING CHOW, THREE MEALS. Somebody in this building reads the rule book after all."
NOT_A_QUESTION = "\"That's not a question, first night. Hands through the slot.\""
# the first chow's one warning before Tank's question at the table (no near miss there since Dec 19 2026), said by
# Dunleavy in the hall as Gus walks in toward Tank (round 29: chow_hall.py FIRST_MEAL)
TANK_TIP = "\"Free advice, first night. Big fella at the left table, Tank? Whatever he wants off your tray, he gets. Last new fish who argued eats through a straw.\""
CHOW_PAUSE = 1.2   # seconds of quiet in the cell before the slot bangs for the first chow (round 20; 2.5 until round 26's trim)
# its take cut at its pauses (voice_cues.json c_cell_door_10): after "the chow hall." (round 27: the first meal's locked
# stretch), and "the long walk past the other cells, a sally port," (round 30, the independent panel's round 29: the
# take was still 8.0 s): 4.8 s
CHOW_WALK = "Cuffs through the slot, two buzzing doors, and then: the chow hall."
# the drop never goes through the wand (round 17)
# The stash is real (round 20 Veteran: the line hid the blades behind the bowl and they stayed in his pockets): what
# is in the sock leaves his items, one flag each (STASHED), and comes back with him from the hall (SOCK_BACK, the
# detector's walk back: the hall's only way out). The map is paper: it stays on him.
STASHED = {"hacksaw_blade": "stashed_blades", "wrapped_blade": "stashed_wrapped", "penlight": "stashed_light"}
SOCK_AWAY = IF([ANY(*[HAS(i) for i in STASHED])],
               [M("First the sock goes behind the bowl, blades and all. That arch out there sings at steel. I'll fish it out when I'm back."),
                *[IF([HAS(i)], [REM(i), SF(f)]) for i, f in STASHED.items()]])
SOCK_BACK = IF([ANY(*[F(f) for f in STASHED.values()])],
               [M("First thing, I fish the sock out from behind the bowl. Damp, and all there."),
                *[IF([F(f)], [ADD(i), SF(f, "false")]) for i, f in STASHED.items()]])
def chow_count():
    """One of the three meals used: chow_left 3 → 2 → 1 → 0, and ate_chow (tonight's is had)."""
    return [IF([F("chow_left", "3")], [SF("chow_left", "2")], [IF([F("chow_left", "2")], [SF("chow_left", "1")], [SF("chow_left", "0")])]),
            SF("ate_chow")]
def chow_trip():
    """He knocks and says yes (the second and third meals): his "Coming.", the sock's line, the walk, then the chow
    hall. One hand-built sequence (with the choice's own words in it: CH_SAID): since the sock's line is voiced (batch
    11) chain_all can't move its deeds ahead of a line that reads the items they take, as SOCK_BACK's in the hall."""
    return [SEQ(BEAT_(M('"Coming."', speaker="Gus"), *chow_count()),
                BEAT_(copy.deepcopy(SOCK_AWAY), after_voice=True, wait=0.4),
                BEAT_(M(CHOW_WALK, sfx="slot_clank"), *walk_out([ARRIVE("chow_hall", IN_CHOW, **DOOR)]), after_voice=True, wait=0.4),
                in_view=False)]
DOOR_BANG_ZOOM = 1.6       # the push in on the door window as Dunleavy bangs it ("Not yet.")
DOOR_WINDOW = (835, 330)   # the day door's window (art.py SLIT_DAY), a little below for the bang
def forced_chow():
    """The first evening on step-down Dunleavy comes for him, knock or no knock (the owner, Dec 15 2026: players who
    never knocked never met Ruiz, and the debt and the marker made no sense). Staged like forced_shower: the slot
    bangs, Dunleavy's face fills the window and he calls it, the cuffs line, and once it is said Gus walks to the door
    from wherever he is. The meal is counted in the first beat (a knock in a gap can't take him twice). Fired by the
    chow_call event (setting.py) once he is back in the cell on that evening."""
    # Round 20: it landed as six lines in one go on his walk back from the showers. Now the evening has a beat of its
    # own first (CHOW_PAUSE seconds in the quiet cell, his walk-in line said), then the slot bangs and Dunleavy's face
    # comes to the glass with the slip (if it comes today), then his call, each line after the one before it. The deeds
    # stay in the first beat (the meal counted, the slip read); the two shapes are one IF, so no flag remembers the slip.
    # Round 29 (the independent panel's round 28: still about 45 s with no click from the showers' "Done" to Tank's
    # question): his call is a question the player answers (Gus's own recorded "Coming." / "Not yet."), so the stretch is
    # cut in two. The deeds wait for the answer (the meal counted, the slip read): a dialogue can't be left without one,
    # and a save restored with it open leaves the evening as it was (CHOW_DUE: the door, bunk and blanket call him
    # again). "Not yet." earns Dunleavy's "That's not a question"; either way he is cuffed and walked. Tank's tip is said
    # in the hall over his walk to the table (chow_hall.py FIRST_MEAL), where Tank is in view.
    # Round 31 (the independent panel's round 30: "Not yet." changed nothing): it gets an answer: Dunleavy bangs the
    # door as he says it. Round 32 (the panel's round 31: answered twice by the same idea, the hall's "Clock's running."
    # after the door's line, and the bang heard, not seen): one answer, at the door, and the camera jolts in on the
    # window as his fist hits it (a quick push and a hard shake), easing back out as Gus walks
    def go(slip, nag):
        deeds = [*chow_count(), *([SF("slip_day", "old")] if slip else [])]
        nagged = [BEAT_(SOUND("door_bang"), zoom_on(DOOR_WINDOW, DOOR_BANG_ZOOM, 0.25),
                        {"type": "visual_cue", "cue": "shake", "shake": 8, "seconds": 0.5},
                        M(NOT_A_QUESTION, lock_input=True, speaker="Dunleavy"), wait=0.2)] if nag else []
        walk = (after_said(NOT_A_QUESTION, zoom_on(CENTRE, 1, 0.6), *WALK_OFF(), gap=0.3) if nag else BEAT_(*WALK_OFF(), wait=0.3))
        return [SEQ(BEAT_(*deeds), *nagged, walk, BEAT_(*WALK_ON(), after_voice=True, wait=0.4),
                    BEAT_(SOUND("door_clunk"), *walk_out([ARRIVE("chow_hall", IN_CHOW, **DOOR)]), after_voice=True, wait=0.3),
                    in_view=False)]
    # Round 32 (the independent panel's round 31: "Cuffs through the slot, two buzzing doors..." played for about 4 s
    # while he stood idle mid-cell): his walk to the door starts on the line; the room changes once it is said (the
    # next beat's walk_out finishes the walk if he isn't there yet, and is no walk at all if he is)
    # Batch 11: the sock's line is voiced, so it has a beat of its own before the walk's line (chain_all can't move
    # its deeds ahead of a line that reads the items they take); a beat with no line said isn't waited for
    def WALK_OFF():
        return [HIDE("dunleavy_face"), copy.deepcopy(SOCK_AWAY)]
    def WALK_ON():
        return [M(CHOW_WALK, lock_input=True, sfx="slot_clank"),
                IF([F("radio_returned"), NF("radio_heard")], [SOUND("radio_sax")]), *walk_out([])]
    def call(slip):
        return DLG(CHOW_CALL, [CH("Coming.", go(slip, False)), CH("Not yet.", go(slip, True))], speaker="Dunleavy")
    def chow_beats(slip):
        arrive = [HIDE("shoes_face"), SHOW("dunleavy_face"), SOUND("slot_clank")]
        lead = (([BEAT_(*arrive, M(SAME_DAY_SLIP_LINE, lock_input=True), wait=CHOW_PAUSE),
                  after_said(SAME_DAY_SLIP_LINE, call(slip), gap=0.7)]) if slip else
                [BEAT_(*arrive, wait=CHOW_PAUSE), BEAT_(call(slip), wait=0.8)])
        return [SEQ(BEAT_([]), *lead, in_view=False)]
    # approved the same day (SAME_DAY_SLIP): the slip comes through the slot with him
    return [IF([F("slip_day", "new")], chow_beats(True), chow_beats(False))]

CHOW_DUE = [F("chow_privilege"), F("chow_left", "3"), NF("ate_chow")]   # approved, the first meal not had yet (forced_chow's evening)
# The first chow is never skipped (owner, Dec 17 2026: "it's letting me just not go to chow"): on its evening the
# chow_call event takes him as soon as he is back in the cell and on his feet, and anything that could end the evening
# first (the bunk and blanket, the door) is the same forced walk; in the morning, a request written today or approved
# today makes the bunk "Sleep till chow", which wakes him for it (CHOW_COMING).
CHOW_COMING = [ANY(ALL(*CHOW_DUE), F("chow_privilege", "pending"))]
def chow_now():
    """forced_chow() unless it has already started (its first beat counts the meal): a click and a timer can't both take him."""
    return [IF(CHOW_DUE, forced_chow())]
STEP_DOWN_PITCH = [F("chow_privilege", "false"), F("kite_read")]
RUIZ_NEWS = [F("knows_debt"), F("chow_left", "3"), NF("bribed")]
# Extended Stay: Kroll's torch from the window onto him at the door
KROLL_GLARE = [(840, 360), (720, 560), (650, 610)]
# Ring of Steel: the torch from the window across the floor onto him at the grille (round 25)
KROLL_SAW = [(840, 360), (700, 600), (520, 650)]
add(obj("cell_door", "Cell Door", "Riveted steel, painted the green of old hospitals.", 788, 70, 95, 592, [
    bend_spork("I wedge the handle in the door frame and lean till it gives. Plastic folded on itself: now it'll turn a screw."),
    # the door says when it opens (the way out of the cell must never be a guess)
    # the door's description once (door_seen), then only what it says about today
    *[I("look", [*copy.deepcopy(DOOR_FIRST), M(line)], [INV("cell")] + when) for when, line in (
        ([MORNING, YARD_DAY, NOT_OUT], "Out on the tier, Dunleavy's keys are jingling: yard hour. If I want my hour of sky, I knock."),
        ([MORNING, SHOWER_DAY, NOT_OUT], "Somewhere out there Kroll's waiting to march D-Block to the showers. One knock and he comes for me. He'll enjoy it more than I will."),
        ([EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], "Step-down hour. One knock, and somebody walks me to the chow hall."))],
    I("look", [*copy.deepcopy(DOOR_FIRST), M("It's opened for me once today. It won't again till morning.")], [INV("cell"), F("went_out")]),
    I("look", [M(DOOR_LOOK), SF("door_seen")], [INV("cell"), NF("door_seen")]),
    I("look", M("Steel, a window, a slot, and a gap under it."), [INV("cell")]),
    I("look", M("In the dark the door is just a black slab with a thin yellow line under it. Footsteps go past every hour, on the hour.")),
    # morning: the hour out
    *same_as(I("hand", forced_shower(), [MORNING, SHOWER_DAY, NOT_OUT]), "talk", "move"),
    *same_as(I("hand", at_window("dunleavy_face", "\"Yard, Mulvaney. You want your hour or not?\"", [
        CH("Yard. Yes. Fresh air.", [M("\"Hands through the slot.\"", sfx="cuffs"), *TO_YARD]),
        CH("Not today.", [M("\"Suit yourself.\"", sfx="slot_clank"), *TO_EVENING]),
        # Esc steps back from the door with the hour still his to take (first-room panel, round 3: the prompt ignored
        # Esc; "Not today." gives the morning away, so it is not what Esc picks): a knock asks again
        CH("Give me a minute.", [], leave=True),
    ]), [MORNING, YARD_DAY, NOT_OUT]), "talk", "move"),
    # evening: step-down chow (the first one is not a question: forced_chow, as the chow_call event does)
    *same_as(I("hand", chow_now(), [INV("cell"), EVENING, *CHOW_DUE]), "talk", "move"),
    *same_as(I("hand", at_window("dunleavy_face", CHOW_CALL, [
        CH_SAID("Coming.", chow_trip()),
        CH("Not tonight.", [M("\"Suit yourself. Knock before the bell if you change your mind.\"")], leave=True),   # Esc: nothing lost, a knock asks again
    ]), [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")]), "talk", "move"),
    # night: Kroll
    I("talk", at_window("kroll_face", "\"Something to say, Mulvaney?\"", [
        CH("No, Sergeant.", [M("\"Didn't think so.\"", sfx="kroll_round")]),
        # one near miss first, like every other death (the panel's round 8)
        CH("Tell him what you really think of him.", [M("\"Nothing, Sergeant.\"", speaker="Gus"), DELAY(0.1, [M("\"That's what I thought.\"", sfx="kroll_round")]),
            SF("kroll_jab_warned")], [NF("kroll_jab_warned")]),
        # shown (round 21): Kroll's face back at the glass, the door bangs open, the cuffs, then the card
        CH("Tell him what you really think of him. All of it.", [CAUGHT(DIE("Extended Stay",
            "You told Sergeant Kroll exactly what you thought of him, in detail, with gestures. Your sixty days became a hundred and twenty, and the escape plan grew a beard. Some opinions keep better unsaid."),
            # Kroll seen before the cuffs (the independent panel's round 24): his face at the night door's food slot,
            # the camera pushed in on it, as Ring of Steel and Count Off show him (the first-room confirmation panel:
            # the window's night sliver read as an empty window, the torch pool held by nobody), then his torch from
            # the door finds Gus
            STEP_(1.4, HIDE("kroll_face"), SHOW("kroll_slot"), zoom_on(DOOR_SLOT, SLOT_ZOOM, 0.6), sound="slot_clank"),
            STEP_(1.2, zoom_on(CENTRE, 1, 0.6), HIDE("kroll_slot"), *torch_walks(KROLL_GLARE, 1.0), sound="kroll_round"),
            STEP_(1.0, CUE("shake"), sound="door_bang"),
            STEP_(1.6, sound="cuffs", set_="surrender"), facing="right")], [F("kroll_jab_warned")]),
    ]), [NIGHT]),
    I("hand", [KNOCK("right", "door_bang", times=3), M("I bang on the door. Somewhere down the tier, Kroll laughs. I stop banging.")], [NIGHT]),
    I("hand", M("Nobody's opening that door again till the morning count."), [F("went_out")]),
    I("talk", M("\"Hello?\" Nobody. The tier only talks back in the mornings.")),
    I("move", M("Nobody's opening that door again till the morning count. The bunk's the quickest way to tomorrow."), [ANY(F("went_out"), NIGHT)]),
    I("move", M("I'd need the door to open for that. The door has opinions.")),
    # buying Dunleavy (Kroll won't be bought)
    I("use_item", [*kroll_at_window(), M("\"Bribing an officer, Mulvaney? Put that away before I write it down.\""), M("Kroll doesn't take stamps. Kroll takes names.")], [MORNING, SHOWER_DAY], item="stamp_book"),
    I("use_item", bribe([M("\"Twenty stamps, a down payment. A friend outside wires Ruiz the other two-eighty by Friday.\"", sfx="slot_clank", speaker="Gus"),
                         M(SMOKE_SLOW)], "stamp_book"),
      [MORNING, YARD_DAY, F("knows_debt")], item="stamp_book"),
    I("use_item", bribe([M("\"Ruiz... cleared it?\"", sfx="slot_clank"), M("\"Courtesy of D-14.\"", speaker="Gus"),
                         M(SMOKE_SLOW)], "ruiz_marker"),
      [MORNING, YARD_DAY], item="ruiz_marker"),
    I("use_item", [*kroll_at_window(), M("It's Kroll on the door today. The marker's for Dunleavy's eyes only.")], [MORNING, SHOWER_DAY], item="ruiz_marker"),
    I("use_item", M("Dunleavy does the mornings on yard days. I'll show him then."), item="ruiz_marker"),
    I("use_item", M("Offering a guard stamps out of nowhere is a write-up waiting to happen. I need to know he's hungry first."), [MORNING, NF("knows_debt")], item="stamp_book"),
    I("use_item", M("There's nobody at the window to take them. Mornings, the guards come by."), item="stamp_book"),
    *[I("use_item", M("Shoes's radio goes back to Shoes, through the slot, when he brings breakfast. Mornings."), item=x) for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
    *SAW_THE_DOOR,
], walk_to=AT_DOOR, walk_to_variants=PAY_STAND))

# The window's Look says who is in it: whoever's face is shown now (object_visible), first match; with no face in it,
# the plain tier. Shoes's face goes away whenever a guard takes the glass (at_window, kroll_at_window, bribe, the yard
# call) and stays away for the morning, so his Look is never time alone. Faces have no close-up (closeup_on_look).
add(obj("door_window", "Door Window", "A narrow pane of wired glass.", 816, 141, 34, 159, [
    I("look", M("Kroll's face hangs in the dark glass, lit from below by his own flashlight."), [SHOWN("kroll_face")]),
    I("look", M("Kroll, at the glass. He looks at me the way he looks at a spill on the tier."), [SHOWN("kroll_day_face")]),
    I("look", M("Dunleavy's face fills the glass. Whatever he came to say, he's saying it to me."), [SHOWN("dunleavy_face")]),
    I("look", [M("Through the wired glass: Shoes, grinning, with his cart."), M("\"Morning, D-14!\"", speaker="Shoes")], [MORNING, NOT_OUT, SHOWN("shoes_face")]),
    I("look", M("Through the wired glass: a strip of tier, a mop bucket, a CO's back going away. The world, in a slot."), [INV("cell")]),
    I("look", M("The tier is dark except for the night lamp. Every hour the count goes by: a flashlight in the window, a grunt, gone.")),
    I("hand", M("Wired glass. You could hit it with a chair for a week. You'd need a week, and a chair.")),
    I("talk", M("I fog the glass and draw a little sun in it. Morale.")),
    *copy.deepcopy(SAW_THE_DOOR),
], walk_to_variants=PAY_STAND))

SHOES_PREACHER = "\"Old Preacher. Six years. Still next door, if you've got the ears for it.\""
add(obj("shoes_face", "Shoes", "Shoes, the trusty, at the window with his food cart.", 835, 288, 10, 123, [
    # one-time mornings: his radio went to Ruiz; the morning after the sock
    I("talk", [M("\"Heard my radio's playing in Ruiz's cell. Hope it bought you something good, D-14.\"", sfx="slot_clank"),
               M("\"I owe you a saxophone, Shoes.\"", speaker="Gus"), M("\"You owe me a whole band, D-14.\""), SF("shoes_heard")],
      [MORNING, F("marker_given"), NF("radio_returned"), NF("shoes_heard")]),
    I("talk", [M("\"Extra butter today, D-14. Don't ask. For the road. Whatever road.\"", sfx="slot_clank"), SF("shoes_bye")],
      [MORNING, F("sock_got"), NF("shoes_bye"), F("marker_given"), NF("radio_returned")]),
    I("talk", [M("\"You look like a man with weekend plans, D-14. For the road. Whatever road.\"", sfx="slot_clank"), SF("shoes_bye")],
      [MORNING, F("sock_got"), NF("shoes_bye")]),
    I("look", M("Darnell \"Shoes\" Pruitt: trusty, food-cart pilot, the only man on this tier who smiles before noon. \"Shoes\" because he's resoled half the tier with tire rubber.")),
    # the pencil and the radio are offered once Gus has a reason to want them (Preacher's kite, read): asked for when they
    # mean something, and the first day's proof stays small (no chow hall before the plan exists)
    # a conversation (polish round 12): the menu comes back after each answer until "See you, Shoes." (Esc), so the
    # questions are asked in one talk and his greeting is said once; shoes_talking holds the yard call back while it
    # is open (setting.py yard_call)
    I("talk", [SF("shoes_talking"), DLG("\"Morning, D-14! Oatmeal, coffee-flavored water, and the finest butter in the county. No music, though. My radio died. What you need?\"", speaker="Shoes", choices=[
        CH("Got a pencil?", [M("\"For you? Writing your mama? Bring it back when you're famous.\"", sfx="slot_clank"), ADD("pencil_stub"), SF("pencil_given")], [NF("pencil_given"), F("kite_read")]),
        CH("Your radio died?", [M("\"Died on me Tuesday. Night shift without music, man, it's just me and the moths. You were a mechanic, right? Fix that and I'll make it worth your while.\"", sfx="slot_clank"), ADD("broken_radio"), SF("radio_given")], [NF("radio_given"), F("kite_read")]),
        # he says it aloud, then Shoes answers once he has (a spoken choice: c_shoes_face_radio is still to record)
        said(CH("Here's your radio. Fixed.", [SF("shoes_talking", "false"), *shoes_return()], [HAS("fixed_radio")], words="\"Here's your radio. Fixed.\"", ends=True), follow=True),
        # one conditional per answer, none nested (the spoken-choice pass splits words from deeds one level deep):
        # the step-down pitch; else, once he has heard the name in the showers but never been to chow, who Ruiz is
        # (Shoes's chow-hall line); else the gossip
        CH("Any news on the tier?", [IF(STEP_DOWN_PITCH, [
            M("\"Want out of here evenings? Fill out a request form, step-down program. Evening chow with real people. Nobody on this tier ever asks, so nobody ever says no.\"")]),
            IF([NOT(ALL(*STEP_DOWN_PITCH)), *RUIZ_NEWS], [
                M("\"Corner table's Ruiz. Runs the book. Half the COs owe him. Don't sit there unless you've got something he wants.\"", speaker="Shoes")]),
            IF([NOT(ALL(*STEP_DOWN_PITCH)), NOT(ALL(*RUIZ_NEWS))], [RANDOM(
            "\"Dunleavy's in a mood. Owes somebody, is what I hear. Man jumps every time his phone buzzes.\"",
            "\"Kroll wrote up D-9 for humming. HUMMING, man.\"",
            "\"Old man next door to you, Preacher? Knows this building better than the architect did.\"")])]),
        # who had the cell (first-room panel, round 2): a second question on day one, and a pointer at the wall
        CH("Who had this cell before me?", [M(SHOES_PREACHER, speaker="Shoes", sfx="slot_clank")], [NF("met_preacher")]),
        # the way out: Esc picks it (the engine's leave choice, in a one-time menu too)
        CH("See you, Shoes.", [SF("shoes_talking", "false"), M("\"Keep your head up, D-14.\"")], leave=True),
    ], return_=True)], [MORNING]),
    I("use_item", one_hero_pose("gus_slot", 3) + shoes_return(), item="fixed_radio"),
    I("use_item", M("\"Still dead, man. Them contacts are green as a frog.\"", sfx="slot_clank"), item="broken_radio"),
    I("use_item", [M("\"Getting there? It still don't play.\"", sfx="slot_clank"), M("That snapped tab, then.")], item="cleaned_radio"),
    I("hand", M("I wave. He waves back with a ladle.", sfx="pipe_knock")),   # his ladle taps the glass
], visible=True, color=PERSON, sprite=face_sp("face_shoes", 10, hit_min=60, **mouth("face_shoes", "Shoes")), walk_to=AT_DOOR, walk_to_variants=PAY_STAND,
    visible_when=[NOT_PAY_DUE]))   # Dunleavy's face takes the window while he's due to be paid (dunleavy_waiting)

# the slot sits in the middle of the door: at the hours the door opens, a Hand on it is a knock on the door
DOOR_HOURS = [copy.deepcopy(i) for i in the("cell_door")["interactions"] if i["verb"] == "hand" and i.get("when") and i["when"][0] in (MORNING, EVENING)]
assert len(DOOR_HOURS) == 3, len(DOOR_HOURS)
add(obj("food_slot", "Food Slot", "A steel flap at waist height.", 807, 339, 51, 74, [
    I("look", M("The food slot. In the Hole, everything comes through it: food, mail, cuffs. It's the only door that opens.")),
    *DOOR_HOURS,
    I("hand", M("Shut and locked from the outside. It opens when they want it to.")),
    I("talk", M("I put my mouth to the slot. \"Hello?\" It smells of oatmeal and despair.")),
    I("use_item", shoes_return(), [MORNING, NOT_OUT, SHOWN("shoes_face")], item="fixed_radio"),   # only while he's at the glass
    I("use_item", M("Shoes is the man to give that to, and he only comes by with breakfast."), item="fixed_radio"),
    *copy.deepcopy(SAW_THE_DOOR),
], walk_to=AT_DOOR, walk_to_variants=PAY_STAND))

# The open slot's picture (build_props.py food_slot_open) takes no clicks: the tray's own hotspot is only the painted tray
# at the bottom of the opening, so a click on it walks him to the door, side-on to the slot (owner: never his back to
# us, never up by the toilet). Shown exactly while the tray is (visible_with).
add(obj("tray_slot", "Food Slot", "The food slot, open.", 796, 464, 152, 115, [],
        color=ITEMC, sprite=sp("food_slot_open", 304, 228, scale=0.5, filter="none", pass_through=True), visible_with="tray"))
# his hand on the tray's near half, so he stands right of the bowl (polish round 2: from (684, 597) his seat was over
# the toilet as he reached, as if he sat on it to take breakfast)
TRAY_SPOT = take_spot("take", (830, 450), "right")
TRAY_KEEP = "I eat the oatmeal standing up. It doesn't fight back. I keep the cup, the spork and the foil: in here, everything is something else waiting to happen."
TRAY_AGAIN = "Oatmeal again. I eat it. The tray goes back through the slot."
def eat_for(line, *first):
    """The bowl at his chest and the spork to his lips, a bite a second, facing us, for the rest of `line` after the
    reach (build_hands.py eat); `first`: deeds as he turns to eat (the tray off the slot: polish round 6, it vanished
    while his hands were still out at the slot)."""
    steps = [{"sprite_set": "eat", "seconds": 1.0} for _ in range(max(1, reaches_for(line) - 1))]
    if first:
        steps[0]["effects"] = list(first)
    return {"type": "play_pose", "facing": "down", "steps": steps}


def HELD(set_, line, facing="down"):
    """One of his sets held while `line` is said (its clip, else its reading time, and half a second, rounded to 0.1 s;
    a skip ends it): the paper read, the pencil tucked behind his ear (build_hands.py, polish round 6)."""
    secs = round(voicekit.say_seconds(line, VOICES, ADV_ROOT) + 0.5, 1)
    return {"type": "play_pose", "facing": facing, "ends_with_line": True, "steps": [{"sprite_set": set_, "seconds": secs}]}
add(obj("tray", "Breakfast Tray", "A gray plastic tray on the open slot.", 730, 384, 140, 64, [
    I("look", M("Oatmeal, a styrofoam cup of something that was coffee in another life, a plastic spork, and a butter pat in foil."), [ST("tray", "full")]),
    # he eats at the slot side-on, facing it, then turns to face us as he talks (owner: never his back to us)
    # the tray taken off the slot in his hands (the panel's round 24: told over him standing idle), then the line
    # then eaten where he stands, the spork to his lips for the rest of the line (polish round 4: he ate it idle)
    I("hand", [SEQ(BEAT_([M(TRAY_KEEP),
                          REACH(TRAY_SPOT, "take", ADD("styrofoam_cup"), ADD("spork"), ADD("butter_foil"), SF("tray_kept"), SS("tray", "eaten"),
                                then=[eat_for(TRAY_KEEP, HIDE("tray"))])]),
                   BEAT_(FACE_US, wait=1.0))], [NF("tray_kept")]),
    I("hand", [SEQ(BEAT_([M(TRAY_AGAIN, sfx="slot_clank"), REACH(TRAY_SPOT, "take", SS("tray", "eaten"), then=[eat_for(TRAY_AGAIN, HIDE("tray"))])]),
                   BEAT_(FACE_US, wait=1.0))]),
    I("talk", M("\"Thank you, oatmeal.\" Manners cost nothing in here. Nothing does.")),
# walk_to is the reach spot itself (Dec 24 2026, the owner: he walked to the door spot, then up and left to reach it,
# "looks jank"): the approach ends where the reach starts, so REACH's own walk is nothing
], state="full", color=ITEMC, walk_to=TRAY_SPOT))
# Shoes himself through the open slot (build_props.py shoes_in_slot): his shirt tail, belt and trousers fill the opening
# while his face is at the window, while the slot is open with breakfast in it (visible_with, visible_when).
add(obj("shoes_body", "Shoes", "Shoes's belt buckle, through the food slot.", 832, 466.7, 36, 70, [
    I("look", M("Shoes's belt buckle, at slot height. That's the whole view, most mornings.")),
# in the slot's own shade (round 21 Polish: lit as the corridor he was 57% brighter than the door around the slot)
], color=PERSON, sprite=sp("shoes_in_slot", 18, 53, pass_through=True, filter="brightness(0.75)"), visible_with="shoes_face",
    visible_when=[ST("tray", "full")]))
# A slow glint on the cup's rim (build_idle_life.py cup_glint), shown exactly while the tray is: the cup is the first
# thing the player needs, small at the room's right edge.
add(obj("cup_glint", "", "", 779, 469.3, 10, 85, [], visible_with="tray",
        sprite=sp("cup_glint", 5, 32, 16, 4, pass_through=True, filter="none")))
# The guards who come to the window while the slot is open get the same: a uniform through the opening, not a gap
# under a floating face (owner, Dec 5 2026; build_props.py guards_in_slot).
for _g, _face, _name, _look in (("kroll", "kroll_day_face", "Kroll", "Kroll's belt and a ring of keys, through the food slot."),
                                ("dunleavy", "dunleavy_face", "Dunleavy", "Dunleavy's shirt buttons, through the food slot.")):
    add(obj(f"{_g}_body", _name, f"{_name}, through the food slot.", 832, 466.7, 36, 70, [
        I("look", M(_look)),
    ], color=PERSON, sprite=sp(f"{_g}_in_slot", 18, 53, pass_through=True), visible_with=_face,
        visible_when=[ST("tray", "full")]))

FORM_SLIDE = take_spot("crouch_slide", (796, 690), "right")   # the form's front edge at the door's foot
add(obj("door_gap", "Gap Under the Door", "A dark half-inch under the door.", 770, 580, 125, 115, [
    I("look", M("Half an inch of air under the door. Enough for a letter. Enough for a line, if you had one.")),
    I("hand", M("I slide my fingers under. Cold concrete and somebody's lost button.")),
    I("talk", M("I whisper under the door. A cockroach leaves, offended.")),
    *[I("use_item", send_order(), [HAS("order_kite")], item=line) for line in LINES],
    *[I("use_item", held_pose("gus_crouch", M("I slide the line under the door and flick it toward D-13. A pause. Three tugs. I reel in, slow, and a folded paper triangle comes in on the pawn. A kite.", sfx="slot_clank"),
                              now=[SF("kite_received")], late=[ADD("kite")]), [F("met_preacher"), NF("kite_received")], item=line) for line in LINES],
    *[i for line in LINES for i in (
        I("use_item", M("Preacher's got my order. The rest happens in the yard."), [F("order_sent")], item=line),
        I("use_item", M("I flick the line out. Nothing comes back. Preacher's got nothing more to say until I've done my part."), [F("met_preacher")], item=line))],
    *[I("use_item", M("I flick the line out under the door. It comes back with lint and nothing else. Out there, they don't know to tie anything on. Yet."), item=line) for line in LINES],
    I("use_item", send_order(), [ANY(HAS("fishing_line"), HAS("hook_line"))], item="order_kite"),
    I("use_item", M("Sending it needs a line to carry it. I'll tie it on and flick it under."), item="order_kite"),
    I("use_item", M("A thread alone just lies there. It needs a weight to travel."), item="blanket_thread"),
    I("use_item", M("Send his own kite back? He wrote it. My job is to read it, and then answer."), item="kite"),
    I("use_item", M("That's Preacher's answer. Sending it back to him won't make it any easier to read."), item="reply_kite"),
    I("use_item", [SEQ(BEAT_(M("\"I'll see it into the mail sack myself, son.\"", sfx="pipe_knock", speaker="Preacher"),
                             REM("danny_letter"), SF("letter_sent"), SCORE("letter", 2)),
                       after_said("\"I'll see it into the mail sack myself, son.\"", M("\"Your brother's a lucky man, son. Go on, now.\"", speaker="Preacher"), gap=0.5))],
      [ANY(HAS("fishing_line"), HAS("hook_line"))], item="danny_letter"),
    I("use_item", M("Preacher can get a letter into the mail. Getting it to Preacher needs the line."), item="danny_letter"),
], walk_to=AT_DOOR))

def bunk_night_choices(lying=False):
    """The bunk's question at night. `lying`: he is already lying in it (the bunk or blanket clicked from the bunk, in
    place), so he stays put unless he chooses to sleep."""
    sleep_lines = [IF([ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))],
            [M("I fit the cut grille back into its hole so it looks bolted from the door, lie down, and sleep like a man with plans.")],
            [IF([ST("vent_grille", "half")],
                [M("Two bolts cut, two to go. I push the grille square so it looks untouched, lie down, and dream about hacksaws.")],
                [M("I lie down. The count goes past twice. Then it's morning, because it always is.")])])]
    if lying:
        return [CH("Keep my ears open.", [M("I stay where I am, eyes open. Pipes ticking, the tier breathing, keys somewhere far off.")]),
                CH("Sleep till morning.", [*sleep_lines, *fall_asleep(WAKE, lying=True, morning=True)]),
                CH("Not yet.", [M("Not yet. I lie still and listen.")])]
    return [CH("Lie down and keep my ears open.", [M("I lie on my back with my eyes open. Pipes ticking, the tier breathing, keys somewhere far off. I can be up in one step."), *IN_BED]),
            CH("Sleep till morning.", [*sleep_lines, *fall_asleep(WAKE, morning=True)]),
            CH("Not yet.", [M("Not yet. The night's young, and so am I. Relatively.")])]
# Lying in the bunk at night, a Hand on the bunk or the blanket asks its question where he lies (interaction.in_place):
# no getting up, no walk (the owner's call, Dec 5 2026). Sleep fades from where he lies; anything else leaves him there.
LYING = {"type": "is_hiding", "object": "gus_lie_back"}
# the night before the shakedown with the mirror still on him, the question says so (Sleep till morning is the Shakedown)
NIGHT_PROMPT = "Lights out. The bunk."
MIRROR_PROMPT = "Lights out. The bunk. Kroll's shaking the cell down at breakfast, and that mirror's still down my jumpsuit."
MIRROR_ON = [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")]
BUNK_IN_PLACE = [I("hand", DLG(MIRROR_PROMPT, bunk_night_choices(lying=True)), [INV("cell_night"), LYING, *MIRROR_ON], in_place=True),
                 I("hand", DLG(NIGHT_PROMPT, bunk_night_choices(lying=True)), [INV("cell_night"), LYING], in_place=True)]

# Every pickup is taken on screen: he stands where his hand reaches the thing (take_spot, from the hand point measured on
# his take sheets: shared.py) and the item comes as the hand closes (TAKE). The pickup audit, Dec 22 2026.
PAWN_SPOT = take_spot("take_up_fist", (481, 291), "up")                 # the pawn on the shelf's board
ROLL_SPOT = take_spot("take_up_fist", (562, 115 * 720 / 270 - 12), "up")  # the roll on the shelf (SHELF_TOP, below)
PASTE_SPOT = take_spot("take_up_fist", (621, 324), "up")                # the tube on the sink's rim
# the request pad on the shelf: he writes standing under it, between the grille and the bowl (take_spot's hand point
# put him on the night's open grille hole)
FORM_SPOT = (548, 650, "up")
# a step back from the sink: at PASTE_SPOT, turned to us, the shelf's roll sat on his head like a hat (panel polish
# round 1); here his head clears the shelf's things by about 4 game pixels
SINK_STAND = (PASTE_SPOT[0], PASTE_SPOT[1] + 12, "up")
THREAD_AT = (279, 544)                                             # the loose thread, off the folded blanket's end
THREAD_SPOT = take_spot("take", (THREAD_AT[0], THREAD_AT[1] - 16), "left")
DUMMY_SPOT = take_spot("take", (300, 470), "left")                 # the dummy's shoulder under the blanket


def pull_dummy():
    """The dummy out of the bunk, from beside it (in_place on the bunk and blanket: the walk is the traverse here)."""
    return [M("I pull the dummy out from under the blanket and tuck it under my arm. Not tonight, buddy."),
            {"type": "traverse", "from_here": True, "path": [list(DUMMY_SPOT[:2])], "sprite_set": "walk", "facing": "left",
             "then": [TAKE("take", "left", SS("bunk", "empty"), HIDE("dummy_in_bunk"), ADD("dummy_head"))]}]


add(obj("bunk", "Bunk", "A steel bunk bolted to the wall.", 42, 403, 317, 197, [
    *BUNK_IN_PLACE,
    # Kroll's round: into the bunk before his light comes by (with the dummy in it, Kroll's light finds a sleeper anyway)
    I("hand", M("Somebody's already asleep in my bunk, and he's a better sleeper than me. I stand dead still in the shadow and let Kroll's light find him."), [KROLL_NEAR, ST("bunk", "dummy")]),
    I("hand", [IF([ST("vent_grille", "open")], [M("I set the grille back in its hole."), SS("vent_grille", "cut"), HIDE("grille_hole")]),
               M("I'm under the blanket before the keys reach my door. Breathe slow. Snore a little."), *IN_BED], [KROLL_NEAR]),
    I("look", M("The bunk: a two-inch mattress on a steel shelf. The gray blanket's folded at its foot, hem coming loose."), [INV("cell"), NF("thread_taken")]),
    I("look", M("The bunk. A steel shelf with a two-inch mattress, bolted to the wall like everything else in here that might wander off."), [INV("cell")]),
    I("look", M("The bunk, with a lumpy someone asleep under the blanket. He looks peaceful. He looks like me, if I was made of soap."), [ST("bunk", "dummy")]),
    I("look", M("My bunk, striped by the floodlight. Sleep is the only thing in here that makes time go faster.")),
    # day
    # in place: Kroll's call comes where he stands, and walk_out walks him to the door from there (panel polish round 1:
    # he walked to the bunk first, then back across the cell)
    I("hand", forced_shower(), [MORNING, SHOWER_DAY, NOT_OUT], in_place=True),
    # the first step-down day the bunk can't skip the evening (the owner, Dec 15 2026: he slept through day after day
    # and Dunleavy never came): sleep runs the day out to evening chow, he gets up, and the chow_call event takes him
    I("hand", DLG("The bunk. Lie down now and the day's gone, right up to evening chow.", [
        CH("Sleep till chow.", [RANDOM(
            "I lie down and let the afternoon go by without me. Then the slot bangs.",
            "I lie down and plan the cheeseburger. I'm still on the bun when the slot bangs."),
            # he wakes as the evening comes and Dunleavy takes him from the bunk (walk_out gets him up first); a
            # click that gets him up sooner lets the chow_call event take him, and then this does nothing
            *fall_asleep(TO_EVENING, wake=chow_now())]),
        CH("Not yet.", [M("Not yet. There's still day left in this day, such as it is.")]),
    ]), [INV("cell"), MORNING, *CHOW_COMING]),
    # the first chow's evening: lying down is not on the menu, Dunleavy is already on his way (the bunk and the
    # blanket end the evening otherwise: Sleep through to morning skipped the first meal)
    I("hand", chow_now(), [INV("cell"), EVENING, *CHOW_DUE]),
    I("hand", DLG("The bunk. Lie down now and that's today done. Yard one day, showers the next: whatever I miss comes round again.", [
        CH("Sleep, and wake up in the night.", [RANDOM(
            "I lie down and count the ceiling cracks. There are 212. Eventually the lights go out.",
            "I lie down and plan the cheeseburger. Lettuce, no lettuce. I'm still deciding when the lights go out.",
            "I lie down and listen to Preacher's pipes. A hymn, a cough, a hymn. Then the lights go out.",
            "I lie down and do the math on sixty days. It doesn't get shorter. The lights go out anyway."), *fall_asleep(LIGHTS_OUT)]),
        # skip the night (owner, Dec 5 2026: "an option of skipping the night or waking up in the middle of the night"):
        # nothing at night is once-only, every night comes round again; but not with the mirror on him before the
        # shakedown, when the night's whispered warning is what saves him
        CH("Sleep right through to morning.", [RANDOM(
            "I lie down and I'm gone before the lights are. No count, no keys, no dreams. Then breakfast.",
            "I lie down, shut my eyes and let the whole night go by without me. In here that's a holiday."),
            *fall_asleep([*NIGHT_PASSES, *WAKE], morning=True)], [ANY(NF("mirror_taken"), F("shakedown_done"), NHAS("steel_mirror"))]),
        CH("Not yet.", [M("Not yet. There's still day left in this day, such as it is.")]),
    ]), [INV("cell")]),
    # night
    I("hand", pull_dummy(), [ST("bunk", "dummy")], in_place=True),
    # the night before the shakedown: one warning while the mirror's still on me, then morning finds it
    I("hand", [M("I lie down and the mirror digs into my ribs. Shakedown at breakfast. Kroll finds this in four seconds. It wants stashing somewhere he won't look."), SF("shake_warned")],
      [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror"), NF("shake_warned")]),
    # at night the bunk asks: lie still (awake, safe from the count, up again with one step) or sleep the night away
    I("hand", DLG(MIRROR_PROMPT, bunk_night_choices()), MIRROR_ON),
    I("hand", DLG(NIGHT_PROMPT, bunk_night_choices())),
    I("talk", M("\"Goodnight, bunk.\" The bunk says nothing. The bunk has heard it all.")),
    # straight to the reach spot from wherever he stands (in_place: the bunk's walk_to is for lying down, and walking
    # there first made a walk-then-shuffle; the walk shuffle lint); lying in it, he gets up first as before
    {**bend_spork("I hook the spork's handle under the bunk's steel lip and lean. It folds double into a flat, stiff little blade. Not a weapon. A screwdriver, if you squint.",
                  spot=take_spot("take", (300, 556), "left")), "when": [{"type": "not_hiding"}], "in_place": True},   # his hands at the frame's front lip, by the blanket's end
    bend_spork("I hook the spork's handle under the bunk's steel lip and lean. It folds double into a flat, stiff little blade. Not a weapon. A screwdriver, if you squint.",
               spot=take_spot("take", (300, 556), "left")),
    *[I("use_item", TAKE_SAID("I tuck the head on the pillow, roll the blanket into a body under it and pull it up to the hair. Under the floodlight stripe it could be anybody. It has to be me.",
                              "take", "left", REM("dummy_head"), SS("bunk", "dummy"), SHOW("dummy_in_bunk"), SCORE("dummy", 3), spot=DUMMY_SPOT),
        [INV("cell_night"), *([{"type": "not_hiding"}] if up else [])], item="dummy_head", **({"in_place": True} if up else {}))
      for up in (True, False)],   # standing: straight to the bunk's side in one walk (in_place); lying in it: up first
    I("use_item", M("In daylight Kroll would spot that in one look. It waits for lights out."), item="dummy_head"),
    I("use_item", M("Halfway there. A bald paper head in a bunk looks less like a sleeping man and more like a crime scene. It needs hair."), item="blank_head"),
], state="empty", walk_to=(BED_SPOT["x"], BED_SPOT["y"], BED_SPOT["facing"])))

add(obj("dummy_in_bunk", "Dummy", "A lumpy someone asleep under the blanket.", 208, 584, 317, 160, [
    I("look", M("He's got my hair. Well, somebody's hair. He'll do.")),
    I("hand", pull_dummy()),
    I("talk", M("\"Stay asleep, pal. Whatever they ask, you're me.\"", speaker="Gus")),
], visible=False, color=PERSON, sprite=sp("dummy_in_bunk", 632, 316, scale=0.5, filter="none"), walk_to=DUMMY_SPOT))

add(obj("blanket", "Wool Blanket", "A gray state-issue blanket, folded at the foot of the bunk.", 87, 459, 199, 71, [
    *kit.answers_like([
        *copy.deepcopy(BUNK_IN_PLACE),
        I("look", M("Gray wool, scratchy enough to sand furniture with. The hem's coming loose.")),
        # pulled for as long as the line (polish round 4: one 0.8 s reach, then "And pull. And pull." over him idle)
        I("hand", TAKE_SAID("I find the loose end in the hem and pull. And pull. A long gray thread unravels, ten feet if it's an inch.",
                            "take", "left", ADD("blanket_thread"), SF("thread_taken")), [NF("thread_taken")]),
    ], [i for i in the("bunk")["interactions"] if i["verb"] == "hand"]),    # then it's the bunk: sleep, hide, the dummy (no copy its own answers shadow)
    I("talk", M("\"You and me, blanket. Sixty days.\"", speaker="Gus")),
], walk_to=THREAD_SPOT))

add(obj("bunk_sheet", "Sheet", "A thin white sheet over the mattress.", 240, 400, 110, 50, [
    I("look", M("A sheet, thin as the excuses in my file.")),
    I("hand", TAKE_SAID("I tear a long strip off the edge where the stitching's already gone. It'll be the first thing they ask about at inspection. Hopefully they never get to ask.",
                        "take", "left", ADD("sheet_strip"), SF("strip_taken"), sound="paper_tear", spot=DUMMY_SPOT), [NF("strip_taken")]),
    I("hand", M("One strip's plenty. Any more and I'm sleeping on a mattress cover and a prayer.")),
    I("talk", M("I am not talking to a sheet. Yet.")),
    *[I("use_item", M("Saw my own sheet? The stitching's already gone along the edge. My hands will do."), item=x) for x in ("hacksaw_blade", "wrapped_blade")],
]))

add(obj("slit_window", "Slit Window", "A window four inches wide.", 361, 86, 33, 172, [
    # the whole look once (Danny, then the sun-stripe clock); after that one short line that still tells the time.
    # Every Look also shows the window's close-up (closeup_on_look below), so a second Look zooms in too.
    *[I("look", [M(WINDOW_LOOK), M(clock), SF("window_seen")], [INV("cell"), when, NF("window_seen")]) for when, clock in (
        (MORNING, "Mornings it lays a stripe of sun on the floor by the toilet. By chow time the stripe's crawled over to the bunk. Best clock in the building."),
        (EVENING, "The sun's low: its stripe has crawled across the floor to the bunk. Chow soon, then the dark."))],
    I("look", M("Four inches of sky. Stripe by the toilet: morning."), [INV("cell"), MORNING]),
    I("look", M("Four inches of sky. Stripe on the bunk: evening."), [INV("cell")]),
    I("look", M("At night the perimeter floodlight pours one cold stripe through it, across the floor and over my bunk.")),
    I("hand", M("Four inches. Even my ambitions are wider than that.")),
    I("talk", M("\"Hello, sky.\" A gull answers. Rude.")),
    I("use_item", M("Four inches, facing a wall. The pines are only in sight from the yard."), item="steel_mirror"),
]))

# ── the book code: count the word yourself; a wrong count is harmless ──
KITE_TEXT = "\"THE BIRD FLIES WHEN THE WATCHER LOOKS AWAY, AND WHEN THE GUARD DOES TOO. WRITE WHAT YOU NEED.\""
REPLY_TEXT = "\"BIRDIE WATCHES EVERY YARD DAY. HE ANSWERS LIGHT WITH LIGHT.\""

def decode_kite():
    """Every word of the verse up to "snare" is a choice (the panel's round 11: a guess is a long shot, a count is
    sure; round 12: "the" too, so the list's length gives nothing away); a wrong count is free: he counts again."""
    # each miss in its own words (the round 12 skeptic: one refrain on nine lines read as a tic)
    wrong = {"Our": "Our: that's one. Not even close.", "soul": "Our, soul: that's two. Five short.",
             "is": "Our, soul, is: that's three. Slower, Gus.", "escaped": "Our, soul, is, escaped: that's four. Keep counting.",
             "as": "Our, soul, is, escaped, as: that's five. Warmer.", "a": "Our, soul, is, escaped, as, a: six. So close. One more word.",
             "out": "'Out' is the eighth. One too far.", "of": "'Of' is the ninth. Two too far. On my fingers this time.",
             "the": "'The' is the tenth. Way past. Start over at 'Our'."}
    def miss(word):
        return CH(f"\"{word}\"", [M(wrong[word])])
    return DLG("124:7:7. Only the Psalms run to 124. Verse 7: \"Our soul is escaped as a bird out of the snare of the fowlers.\" The seventh word is...", [
        *map(miss, ("Our", "soul", "is", "escaped", "as", "a")),
        CH("\"bird\"", [M("Bird. Then the next group, and the next, each verse with Preacher's faint pencil line under it. Twenty minutes of counting, and the kite reads:"),
                        M(KITE_TEXT, journal=True),
                        M("A bird that flies on cue isn't a bird: somebody outside has a toy. The watcher's a camera, I'd bet. The guard's a guard. And Preacher has a plan."),
                        IF([HAS("pencil_stub")], [M("And I've got a pencil.")], [M("I have a pencil problem.")]),
                        SF("kite_read"), SCORE("kite_read", 2)]),
        *map(miss, ("out", "of", "the")),
        CH("\"snare\"", [M("'Snare' is way past seven. I lost count somewhere.")]),
    ])

GENESIS_TEXT = "And God said, Let there be light: and there was light."
GENESIS_VERSE = f"Genesis 1:3, with Preacher's pencil line under it: \"{GENESIS_TEXT}\""
def decode_reply():
    """The second code tests the first: the reply names no book, so the player picks it (every book has a chapter
    one), then reads the verse in the Bible (its Look) and counts to the word (the panel's round 8)."""
    return DLG("Preacher's answer: 1:3:7. Chapter one, verse three, the seventh word. Every book in here has a chapter one. Where would a preacher start?", [
        CH("The Psalms again.", [M("Psalm 1:3: \"And he shall be like a tree planted by the rivers.\" Seventh word: planted. PLANTED WATCHES EVERY YARD DAY? No. And no pencil line under it.")]),
        # the word list opens as his line ends (the round 16 panel: the puzzle was solved, then the game stopped)
        CH("The first page: Genesis.", [SEQ(BEAT_(M("Genesis. Where else would a preacher start? Chapter one, verse three has his faint pencil line under it. I'll read the verse, then count."), SF("reply_book")),
                                            BEAT_(count_reply(), after_voice=True, wait=0.3))]),
        CH("The last page: Revelation.", [M("Revelation 1:3: \"Blessed is he that readeth.\" Seventh word: readeth. Blessed is he that readeth... no line under it. Preacher starts at the beginning.")]),
    ])

def count_reply():
    """The verse in the prompt itself (the panel's round 11), and every word of it up to "was" a choice, the second
    "and" and "there" labelled "(again)" (round 12: the list used to stop at the answer, which gave it away): a guess
    is a long shot, a count is sure; a wrong count is free."""
    return DLG(f"Genesis 1:3, underlined: \"{GENESIS_TEXT}\" The seventh word is...", [
        CH("\"And\"", [M("And: that's one. Seven's a lot further. Again.")]),
        CH("\"God\"", [M("God's the second word. Even He comes before seven. Again.")]),
        CH("\"said\"", [M("And, God, said. That's three. Preacher didn't count it out for me to rush it. Again.")]),
        CH("\"Let\"", [M("Let's the fourth. Three more. Again.")]),
        CH("\"there\"", [M("Close. There's a 'there' at five. Seven's further. Again.")]),
        CH("\"be\"", [M("'Be' is six. One more. Again.")]),
        CH("\"light\"", [M("Light. I count out the rest, slower, and get:"), M(REPLY_TEXT, journal=True),
                         M("Light with light. Something shiny, a yard day, and the sun. And nobody looking at me while I do it."),
                         # why the hair, the soap and the paper (the owner, Dec 15 2026: "what they're getting the hair
                         # and soap for"): the shower block's makings open up with this answer (showers.py)
                         M("And whatever Birdie brings, I'll need a night in that wall to use it. Kroll's light finds every bunk on the count, so somebody had better be asleep in mine. Hair, soap, a roll of paper: a head, if I'm clever."),
                         SF("reply_read"), SCORE("reply_read", 1)]),
        CH("\"and\" (again)", [M("That's the eighth. Back one. Again.")]),
        CH("\"there\" (again)", [M("The second 'there' is the ninth. Too far. Again.")]),
        CH("\"was\"", [M("'Was' is the tenth. Way past. Again.")]),
    ])

add(obj("bible", "Bible", "A worn black Bible on the shelf.", 403, 274, 54, 34, [
    I("look", M(f"Preacher's Bible, open at the first page. {GENESIS_VERSE}"), [F("reply_book"), NF("reply_read")]),
    I("look", M("Preacher's Bible, the spine taped twice. Shoes slid it in the day before I arrived. \"From next door,\" he said. Pages dog-eared all over."), [F("met_preacher")]),
    I("look", M("A Bible, older than me, the spine taped twice. It was waiting on the shelf when I arrived. Pages dog-eared all over.")),
    I("hand", M(f"I open it at the first page. {GENESIS_VERSE}"), [F("reply_book"), NF("reply_read")]),
    I("hand", M("I flip through it. Somebody's underlined words all over, in pencil, very faintly. Not the holy ones. Just... words.")),
    I("talk", M("I read a verse out loud. Job, chapter 7: \"Am I a sea, or a whale, that thou settest a watch over me?\" Kroll would say yes.")),
    I("use_item", decode_kite(), [NF("kite_read")], item="kite"),
    I("use_item", M("I've read it. I could recite it: when the watcher looks away, and the guard does too."), item="kite"),
    I("use_item", count_reply(), [F("reply_book"), NF("reply_read")], item="reply_kite"),
    I("use_item", decode_reply(), [NF("reply_read")], item="reply_kite"),
    I("use_item", M("Light with light. I don't need the Good Book to remember that."), item="reply_kite"),
], walk_to=(420, 652, "up")))   # below the shelf, clear of the open grille's sprite (a Look from the door stopped him on it)

add(obj("chess_set", "Bread Chess Set", "A chess set molded out of bread.", 464, 272, 63, 35, [
    I("look", M("A chess set made of bread: chewed, molded and dried rock hard, the black pieces rubbed with pencil lead. Preacher's work. A lifetime of patience in thirty-two pieces."), [NF("pawn_taken"), F("met_preacher")]),
    I("look", M("A chess set made of bread: chewed, molded and dried rock hard, the black pieces rubbed with pencil lead. Somebody's work. Somebody with a lot of time."), [NF("pawn_taken")]),
    I("look", M("Thirty-one pieces now. The white side will have to manage.")),
    # the reach with his back to us, then the line turned to us (the independent panel's round 27: pose mouth)
    I("hand", [TAKE("take_up", "up", ADD("bread_pawn"), SF("pawn_taken"), times=2, then=[M("I pry a white pawn off the board. Hard as a pebble and about as heavy. Bread, aged in the Hole.")])], [NF("pawn_taken")]),
    I("hand", M("I play a move against myself. I lose.")),
    I("talk", [M("\"Pawn to king four.\"", speaker="Gus"), M("\"...knight... bishop three...\"", speaker="Preacher")]),
], walk_to=PAWN_SPOT))

# The shelf's little things: a hotspot big enough to click (at least 30x36) and the drawn prop as a separate,
# click-through sprite (shelf_art() below), hidden with it when it's taken.
# The small shelf's top is game rows 113-114 (its back edge's outline is row 112, the front lip row 115): a thing on it
# has its bottom row on 114, so it stands on the shelf (the owner, Dec 19 2026: the roll floated two rows above it).
SHELF_TOP = 115 * 720 / 270
def shelf_art(oid, sprite_name, w, h, x, y, visible=True):
    return add(obj(f"{oid}_art", "", "", x, y, int(w * 2.0), int(h * 2.0 / 0.75), [], visible=visible,
                   sprite=sp(sprite_name, w, h, pass_through=True)))

def order_choice(written=lambda now: now):
    """The shopping list: each line of it is earned (the grille looked at, Preacher's tunnels heard). `written`: what
    the written order's effects become (the form's menu comes back after them: form_menu)."""
    return [
        CH("\"Two hacksaw blades. A light. A map of the tunnels under this floor.\"", written([M("I count out the words and fold it small. An order a man could escape with."), ADD("order_kite")]),
           [F("grille_known"), F("tunnels_known")]),
        CH("\"What I need to get out of here.\"", [
            IF([F("grille_known")], [M("I write \"two hacksaw blades\", for the bolts, and stop. A light? A map? Of what? I don't know what's under this floor. Preacher would.")],
               [M("I start writing and stop. Need for what? I haven't even had a proper look at what's between me and out.")])],
           [ANY(NF("grille_known"), NF("tunnels_known"))]),
        CH("\"A gun.\"", [M("I picture Preacher reading that. I picture his face. I rub it out. I'm not getting anybody shot over me.")]),
        CH("\"A cheeseburger.\"", [M("Tempting. So tempting. I rub it out. Escape first, cheeseburger second.")]),
    ]

READ_TWICE = "I read it twice. Three lines. Two years and one night."
PENCIL_EAR = "I tuck the pencil behind my ear."
LETTER_TEXT = "\"Danny. You were nineteen and I was the one with nothing to lose. We're even. Don't come looking. I'll find you.\" I fold it twice."
def form_menu(done=frozenset()):
    """The pencil on the form: what to write. After each thing written (the order, the step-down request, the letter)
    the menu comes back with what's left and "Nothing more." (the panel's round 11: no re-using the pencil for each),
    once its line has been said. `done`: the things written on the way here (each choice also hides itself by its own
    condition once written; `done` only keeps the build finite)."""
    def written(key, now, *between):
        """`now` (the deed and its line, the first beat), any lines `between`, each after the one before, then the
        menu again with `key` written."""
        lines = [b if isinstance(b, list) else [b] for b in between]   # a line, or [a pose held over it, the line]
        said = [e["text"] for e in now if e.get("type") == "message"][-1:] + [b[-1]["text"] for b in lines]
        return [SEQ(BEAT_(*now), *[after_said(prev, *b) for prev, b in zip(said, lines)],
                    after_said(said[-1], form_menu(done | {key}), gap=0.3))]
    choices = []
    if "order" not in done:
        choices.append(CH("On the back, in Preacher's book code: what I need from outside.",
                          [DLG("In the Good Book's numbers, I write:", order_choice(lambda now: written("order", now)))],
                          [F("kite_read"), NF("order_sent"), NHAS("order_kite")]))
    if "stepdown" not in done:
        # polish round 3: said standing at the shelf; he takes it to the door and slides it under, crouched at the gap
        choices.append(CH("On the front: OTHER. \"Request step-down program. Evening chow.\"", written("stepdown", [
            M("I fill it out in my best capitals and slide it under the door for the morning pickup. Good behavior required, the rule book says. Let's see if anybody reads the rule book.", sfx="slot_clank"),
            SF("chow_privilege", "pending"),
            # polish round 5: a crouch with nothing in his hands; now the form under his palm slid along the floor to
            # the door's foot, then his hand empty where it was (build_floor.py crouch_slide), and up again
            {"type": "traverse", "from_here": True, "path": [list(FORM_SLIDE[:2])], "sprite_set": "walk", "facing": "right",
             "then": [{"type": "play_pose", "facing": "right", "steps": [{"sprite_set": "crouch_slide", "seconds": 2.0}, dict(RISE)],
                       "then": [dict(FACE_US)]}]}]),
            [F("chow_privilege", "false")]))
    if "letter" not in done:
        # polish round 7: written with the pencil on the sheet (build_hands.py gus_write; it was said standing idle), the
        # letter his as the line ends, then read over with his writing on it (gus_read_letter)
        choices.append(CH("A letter to Danny. Tonight, I can finish it.", written("letter", [M(LETTER_TEXT), {**HELD("write", LETTER_TEXT), "then": [ADD("danny_letter"), SF("letter_written")]}],
                          [HELD("read_letter", READ_TWICE), M(READ_TWICE)]), [F("sock_got"), NF("letter_written")]))
    choices.append(CH("A letter to Danny.", [M("I get as far as \"Danny,\" and stop. Some things you say in person. I'm working on the in-person part.")], [NF("sock_got")]))
    if done:
        return DLG("The pencil's still sharp. Anything else?", choices + [CH("Nothing more.", [HELD("pencil", PENCIL_EAR), M(PENCIL_EAR)])])
    return DLG("I lick the pencil and pull a form off the pad. What do I write?",
               choices + [CH("Nothing. Not yet.", [M("I put the pencil down. Blank paper is a promise. I'll keep it for now.")])])

add(obj("request_form", "Request Form", "A pad of inmate request forms.", 526, 270, 28, 37, [
    I("look", M("A pad of INMATE REQUEST forms: medical, dental, legal, other. They come back DENIED in the same handwriting every time. But the backs are blank, and blank paper in here is gold.")),
    I("hand", M("Paper, yes. I'll want the pencil on it."), [HAS("pencil_stub")]),
    I("hand", M("I'd need something to write with.")),
    I("talk", M("\"Dear Warden. Please.\" That's as far as anyone gets.")),
    I("use_item", form_menu(), item="pencil_stub"),
# under the pad, where the pencil's Use writes on it (polish round 3: with no walk_to the Look stopped at the sink and
# the Use then walked him on to the shelf's middle, a walk and a shuffle; LOOK_RANGE keeps the Look's stop here too)
], color=ITEMC, walk_to=FORM_SPOT))
shelf_art("request_form", "shelf_form", 9, 11, 541, SHELF_TOP)

add(obj("wall_shelf", "Upper Shelf", "A second steel shelf bolted above the bunk.", 42, 242, 315, 77, [
    bend_spork("I lever the handle against the shelf lip. It bends double with a crack like a knuckle. Stiff enough to work a screw.", facing="up", set_="take_up"),
    I("look", M("A second steel shelf over the bunk, for the cellmate they promised and never sent. It holds dust and a view of the ceiling.")),
    # shown (polish round 12: told over him standing mid-floor): his hands up on the lip, twice, then the line to us
    I("hand", [TAKE("take_up", "up", times=2, then=[M("Bolted to the wall at both ends. I hang off it for a pull-up. One. Let's call it one.")])]),
    I("talk", M("\"Nice to have the place to myself.\" Nobody argues.")),
]))

add(obj("toilet_paper_roll", "Toilet Paper", "A roll of gray toilet paper.", 554, 270, 24, 37, [
    I("look", M("One roll of state-issue toilet paper. Single ply, if they're being generous.")),
    I("hand", [TAKE("take_up", "up", ADD("toilet_paper"), HIDE("toilet_paper_roll"), HIDE("toilet_paper_roll_art"),
                    then=[M("I take the roll. Toilet paper's the one thing in here they hand out without counting.")])]),
    I("talk", M("I'm not that lonely.")),
], color=ITEMC, walk_to=ROLL_SPOT))
shelf_art("toilet_paper_roll", "shelf_toilet_paper", 8, 9, 562, SHELF_TOP)

add(obj("toothpaste_tube", "Toothpaste", "A squeezed tube of toothpaste.", 605, 294, 30, 36, [
    I("look", M("A flattened tube of prison toothpaste. Gritty. Used for teeth, sticking posters up and, in an emergency, everything else.")),
    # the reach first, then the line turned to us (the independent panel's round 25: said with his back turned)
    I("hand", [TAKE("take_up", "up", ADD("toothpaste"), HIDE("toothpaste_tube"), HIDE("toothpaste_tube_art"),
                    then=[{"type": "traverse", "path": [list(SINK_STAND[:2])], "sprite_set": "walk", "facing": "up",
                           "then": [M("I take the toothpaste. Gritty stuff. Mildly abrasive, my old boss would've said. He cleaned battery terminals with it.")]}])]),
    I("talk", M("\"Minty.\" Barely.")),
], color=ITEMC, walk_to=PASTE_SPOT))
shelf_art("toothpaste_tube", "shelf_toothpaste", 9, 6, 621, 331)

add(obj("vent_grille", "Floor Grille", "A rusted iron grille at the foot of the back wall.", 431, 427, 103, 79, [
    # it folds here too, as it says (the round 16 panel: every other hard edge folds it)
    I("use_item", [M("Plastic on rusted bolts? It just bends. ...Bends. Folded double, it'd be stiff enough for a screw, maybe."), REM("spork"), ADD("bent_spork")], item="spork"),
    # the long look once by day and once by night, then a short one that keeps its clue (a hacksaw; cover for the noise)
    I("look", [M("A rusted iron grille at floor level, four bolt heads, and around it the mortar's crumbling like old cake. Somebody started on it a long time ago. Steel bolts want a hacksaw."), SF("grille_known"), SF("grille_seen")], [ST("vent_grille", "bolted"), INV("cell"), NF("grille_seen")]),
    I("look", M("Four rusted bolts. Bolts want a hacksaw."), [ST("vent_grille", "bolted"), INV("cell")]),
    I("look", [M("The grille. Four bolts. In the dark I can hear the crawlspace breathing behind it. A saw on these bolts would carry the length of the tier, though, unless something louder covered it."), SF("grille_known"), SF("grille_seen_night")], [ST("vent_grille", "bolted"), NF("grille_seen_night")]),
    I("look", [M("Four bolts. A saw needs something louder covering it."), SF("grille_known")], [ST("vent_grille", "bolted")]),
    I("look", M("Two bolts cut, two still holding. Pushed square, it looks untouched from the door."), [ST("vent_grille", "half")]),
    I("look", M("The grille sits in its hole, cut clean through. From the door it looks bolted. From here it looks like a door."), [ST("vent_grille", "cut")]),
    I("look", M("A black square into the crawlspace. The 2 a.m. count shines a light on every bunk; whoever's in mine had better look asleep."), [ST("vent_grille", "open")]),
    # polish round 3 (told from 70 px away, standing idle): he kneels at its left end, his fingers on the mortar
    # (gus_kneel_grille, art.py) for the line, then gets up facing us
    I("hand", [{"type": "traverse", "from_here": True, "path": [list(GRILLE_FEEL[:2])], "sprite_set": "walk", "facing": "right",
                "then": held_pose("gus_kneel_grille", M("Solid. Four bolts, and the old mortar crumbles under my nail. Bolts are the problem. Bolts need cutting."),
                                  now=[SF("grille_known")], late=[dict(FACE_US)])}], [ST("vent_grille", "bolted")], in_place=True),
    I("hand", M("It shifts on two cut bolts and stops dead on the other two."), [ST("vent_grille", "half")]),
    I("hand", M("Kroll walks past every ten minutes in daylight. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    # the lift seen (polish round 4: the kneel cut to idle with the grille already at the wall): his hands on it, then
    # the grille up out of its hole in his hands (behind him), then leant on the wall with a clunk; then a step back
    # off the hole, so the black of it never shows between his arms and his sides, and his line, turned to us
    I("hand", [{"type": "play_pose", "steps": [
        {"object": "gus_lift", "seconds": 0.9},
        {"object": "gus_lift", "seconds": 1.0, "effects": [SHOW("grille_hole_only"), SHOW("grille_held")], "sound": "slot_clank"},
        {"object": "gus_lift", "seconds": 0.5, "effects": [HIDE("grille_held"), HIDE("grille_hole_only"), SS("vent_grille", "open"),
                                                           SHOW("grille_hole")], "sound": "door_clunk"}],
        "then": [{"type": "traverse", "path": [list(OFF_HOLE[:2])], "sprite_set": "walk", "facing": OFF_HOLE[2],
                  "then": [M("I lift the cut grille out and lean it against the wall. Cold air pours out of the dark. It smells like river.")]}]}],
      [ST("vent_grille", "cut")]),
    *into_the_wall(["hand", "move"], [ST("vent_grille", "open")]),
    I("move", M("Not with Kroll strolling past. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    I("move", M("It's cut. I need to lift it out first."), [ST("vent_grille", "cut")]),
    I("move", M("Through four bolts and a grille? Not without cutting something first.")),
    I("use_item", M("I shine it through the bars: brick, pipes, a draft that smells of river. The bolts don't care how well lit they are."), item="penlight"),
    I("talk", M("I whisper into the grille. The crawlspace whispers back. It's the pipes. I hope it's the pipes.")),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="wrapped_blade"),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="hacksaw_blade"),
    I("use_item", M("I try it bare and the blade bites my palm. I need something wrapped round it for a grip."), item="hacksaw_blade"),
    I("use_item", M("Keys on the tier. Not now. Not with the saw in my hand."), [KROLL_NEAR, SAWING], item="wrapped_blade"),
    I("use_item", [SEQ(
        BEAT_({"type": "start_hiding", "object": "gus_saw"}, SHOW("gus_saw"), SS("vent_grille", "half"),
              M("Preacher flushes. Flushes again. The pipes bang like a steel band, and under the racket I saw. Flush, saw, flush, saw.", sfx="flush", lock_input=True), SOUND("saw_rasp")),
        BEAT_(M("Two bolts. Two to go. My arm's on fire, and the count walks this tier every few minutes. Bunk covered, or me in it, when it does.", lock_input=True),
              after_voice=True, wait=0.5),
        BEAT_(HIDE("gus_saw"), dict(STOP_HIDING), *kroll_torch(), after_voice=True, wait=1.2),
        in_view=False)], [ST("vent_grille", "bolted"), F("cover")], item="wrapped_blade"),
    # polish round 3: up from the saw he turned to us (he stood on with his back to us)
    I("use_item", one_hero_pose("gus_saw", 4.5, [dict(FACE_US)]) + [
        M("Flush, saw, flush, saw. The last bolt goes with a tiny ping, and the grille is free in its frame.", sfx="flush"), SOUND("saw_rasp"),
        SS("vent_grille", "cut"), SCORE("grille_cut", 2)], [ST("vent_grille", "half"), F("cover")], item="wrapped_blade"),
    # one warning, then the death: the saw rings without Preacher's cover
    I("use_item", [M("I set the teeth on a bolt and draw once. It rings like a dinner bell. I freeze. Down the tier, a chair scrapes... then nothing.", sfx="saw_rasp"),
                   M("I need something louder than this saw. Preacher's pipes."), SF("saw_warned")], [SAWING, NF("saw_warned")], item="wrapped_blade"),
    # shown (round 21): the one stroke (his saw pose), then the slot bangs and Kroll's face fills the window, the door
    I("use_item", CAUGHT(DIE("Ring of Steel", "One stroke of a hacksaw on a steel bolt at 1 a.m. rings down the tier like a dropped tray. Sergeant Kroll was at your door before the second. Get somebody to make a racket first: a man who can flush on command, for instance."),
                         STEP_(1.2, obj="gus_saw", sound="saw_rasp"),
                         # Kroll seen (the independent panel's round 25: his face is a slit in the window): the camera
                         # pushes in on the window as his face fills it, then his torch walks across the floor onto Gus
                         # round 26: the slit read as a slit even pushed in; the slot bangs open and his face fills it
                         STEP_(1.4, SHOW("kroll_slot"), zoom_on(DOOR_SLOT, SLOT_ZOOM, 0.6), CUE("red_pulse"), sound="slot_clank"),
                         STEP_(1.6, zoom_on(CENTRE, 1, 0.6), HIDE("kroll_slot"), *torch_walks(KROLL_SAW, 1.2), sound="door_clunk", set_="surrender")), [SAWING], item="wrapped_blade"),
    I("use_item", M("It's already cut."), item="wrapped_blade"),
    I("use_item", M("The spork bends against the bolts like it's apologizing."), item="bent_spork"),
    I("use_item", M("The mortar's already soft. Preacher saw to that. It's the bolts that need cutting."), item="steel_spoon"),
], state="bolted", walk_to=AT_GRILLE))

# the lift's two beats (build_deeds.py grille_parts): the hole alone, and the grille raised in his hands behind him
add(obj("grille_hole_only", "", "", 519, 597.3, 222, 107, [], visible=False, layer="floor",
        sprite=sp("grille_hole_only", 444, 284, scale=0.5, filter="none", pass_through=True)))
add(obj("grille_held", "", "", 458, 519, 88, 116, [], visible=False, layer="floor",
        sprite=sp("grille_held", 176, 232, scale=0.5, filter="none", pass_through=True)))
add(obj("grille_hole", "Hole in the Wall", "A black square into the crawlspace.", 519, 597.3, 222, 107, [
    I("look", M("A black square into the crawlspace. Cold air, the smell of the river, and the pipes ticking.")),
    *into_the_wall(["hand", "move"]),
    I("talk", M("\"Anybody down there?\" Just the river, very far off.")),
], visible=False, color=NAV, sprite=sp("grille_open", 444, 284, scale=0.5, filter="none"), walk_to=AT_GRILLE,
   layer="floor"))   # the hole is in the back wall: never drawn over him at the shelf (panel polish round 1)

# the "thirty-one years" refrain is kept for the name and the win (the panel's round 11): elsewhere, other words
GOODBYE_PROMPT = "A lifetime on the other end of that pipe. I owe him more than a goodbye."
GOODBYE_HOLD = 1.5   # the silences in the goodbye (round 20): before Abel gives his name, and after the river line
def goodbye_choices():
    """Gus's goodbye to Preacher (Grille's off): the two answers, offered again after Tank's thanks is passed on.
    Staged at the bowl (round 20: it played over Gus standing mid-floor): he kneels there from the talk's start (the
    toilet's hero_pose) through the whole exchange, each line after the one before it with a real silence where the
    Director asked for one (GOODBYE_HOLD), and he gets up only after "Tell the river I said hello." has hung there.
    One hand-built sequence per answer (kit.CH: no automatic talk), so chain_all leaves its timing alone; the lines
    keep their recorded takes (attached by exact text)."""
    up = [HIDE("gus_kneel_talk"), STOP_HIDING, STEP_OFF_BOWL]
    def said(label, deeds, *steps):
        beats = [BEAT_(M(label, speaker="Gus"), *deeds)]
        for line, wait, sound in steps:
            if sound:
                beats.append(BEAT_(SOUND(sound), after_voice=True, wait=0.5))
                beats.append(BEAT_(line, wait=wait))
            else:
                beats.append(BEAT_(line, after_voice=True, wait=wait))
        beats.append(BEAT_(*up, after_voice=True, wait=GOODBYE_HOLD))
        return kit.CH(label, [SEQ(*beats, in_view=False)])
    return [
        said("\"Come with me.\"", [],
             (M("\"Son, I'm too old to crawl and too wide for your hole. Somebody's got to work this handle.\""), 1.3, "cough_pipe"),
             (M("\"...Go on. Tell the river I said hello.\"", sfx="flush"), 0.5, None)),
        # the route's answer: he corrects Gus, and gives his name again (no secret: the independent panel's round 25
        # found the abel secret on the winning route)
        said("\"Thank you, Preacher.\"", [],
             (M("\"Abel. Name's Abel. Thirty-one years, and nobody's called me it.\""), GOODBYE_HOLD, None),
             (M("\"Go on.\""), 1.2, None),
             (M("\"Tell the river I said hello.\"", sfx="flush"), 0.5, None)),
        # the secret (setting.secrets abel): remembering the name he gave at the first knock; no answer but a long
        # silence on the other end of the pipe, then his two lines
        # round 26 (the independent panel: the secret's payoff was the route's own "Go on."): his own answer, moved
        said("\"Thank you, Abel.\"", [SF("called_abel")],
             (M('"...Abel. Thirty-one years, and you\'re the first one to say it back. Don\'t you go making an old man cry into his plumbing. Go on, son."'), 2 * GOODBYE_HOLD, None),
             (M("\"Tell the river I said hello.\"", sfx="flush"), 0.5, None)),
    ]

PIPE_QUIET = 20   # seconds after Preacher's first pipe scene before Dunleavy's yard call may come (the panel's round 11)

# Up from a kneel at the bowl, he steps back and left of it, facing us (polish round 2: stood up where he knelt, his
# figure overlapped the bowl, as if he sat on it)
OFF_BOWL = (572, 664, "down")
# up off his knees through the half-rise (polish round 5), then the step off the bowl
OFF_BOWL_WALK = {"type": "traverse", "from_here": True, "path": [list(OFF_BOWL[:2])], "sprite_set": "walk", "facing": OFF_BOWL[2]}
STEP_OFF_BOWL = {**RISE_POSE, "then": [OFF_BOWL_WALK]}
FLUSH = {"type": "play_sound", "sound": "flush"}


def stand_up(choice):
    """A dialogue answer that ends the kneeling-at-the-bowl pose."""
    choice["then"] = [HIDE("gus_kneel_talk"), STOP_HIDING, STEP_OFF_BOWL] + choice["then"]
    return choice

add(obj("toilet", "Toilet", "A stainless-steel toilet and sink in one unit.", 604, 370, 94, 202, [
    bend_spork("I lever it against the steel rim. The rim doesn't give. The spork does: folded flat, stiff as a screwdriver."),
    # the stash: behind the bowl, where the pipe goes into the wall (Kroll looks in toilets, not behind them)
    I("use_item", [M("I wedge the mirror into the gap behind the bowl, where the pipe goes into the wall. Kroll looks in toilets. Nobody looks behind them."),
                   POSE_AT("gus_kneel_reach", 3.4, 1, REM("steel_mirror"), SF("mirror_stashed"), then=[STEP_OFF_BOWL])], item="steel_mirror"),
    I("hand", [M("I fish the mirror out from behind the bowl. Damp, but it still throws the light."),
               POSE_AT("gus_kneel_reach", 3.0, 1, ADD("steel_mirror"), SF("mirror_stashed", "false"), then=[STEP_OFF_BOWL])], [F("mirror_stashed")]),
    *[I("use_item", M("Drop Shoes's radio in a toilet? He'd never forgive me. Neither would the radio."), item=x) for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
    I("use_item", M("Not down the pipe. Preacher can mail it, but it goes to him on the line, under the door."), item="danny_letter"),
    I("look", M("A stainless-steel toilet and sink, all in one, so you can wash your hands where you... yes. The pipes behind it run right into the cell next door."), [ST("toilet", "full")]),
    I("look", M("The bowl's bailed dry. Down the pipe I can hear Preacher humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry"), F("met_preacher")]),
    I("look", M("The bowl's bailed dry. Down the pipe, someone next door is humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry")]),
    # the flush shown (first-impression panel, Dec 27 2026: it was a sound with him standing in front of the bowl): his
    # reach at the bowl, the roar as his hand lands (frame 1), then up and the step off it
    I("hand", [M("I flush. It roars like a jet engine and refills itself. Fine."),
               POSE_AT("gus_kneel_reach", 1.8, 1, FLUSH, SS("toilet", "full"), then=[STEP_OFF_BOWL])], [ST("toilet", "dry")]),
    I("hand", [M("I flush. The whole tier hears it. Somewhere, someone flushes back. It's a language. I don't speak it yet."),
               POSE_AT("gus_kneel_reach", 1.8, 1, FLUSH, then=[STEP_OFF_BOWL])]),
    I("talk", M("I say hello into the bowl. The water says \"blub\". The water is in the way."), [ST("toilet", "full")]),
    # up and a step off the bowl facing us at the end (first-impression panel, Dec 27 2026: he rose where he knelt and
    # stood with his back to us as the room's big payoff landed)
    # on_the_pipe: the yard call (events, below) waits until 20 s after the scene's last line (the pose's end runs
    # after the last voice: advkit.voice.chain); the soft-lock search runs delays at once, so it is always false there
    I("talk", one_hero_pose("gus_kneel_talk", 7, [STEP_OFF_BOWL, DELAY(PIPE_QUIET, [SF("on_the_pipe", "false")])]) + [
        SF("on_the_pipe"),
        M("I put my head down to the dry bowl. \"Hello? Anybody down there?\""),
        pause_before(M("\"Well, now. The new man found the phone. Abel Tate, son. They call me Preacher.\""), 1.4),
        M("\"That was my cell you're in, my first six years. Mind the grille. I did some work on it. There's old tunnels under us, son.\""),
        M("\"I need out, Preacher.\"", speaker="Gus"),
        pause_before(M("\"Then make a line, son: a good long thread and a weight. Drop it under your door. I'll tie something on.\""), 1.2),   # his take opens on a cough
        SF("met_preacher"), SCORE("met_preacher", 1)], [ST("toilet", "dry"), NF("met_preacher")]),
    # Gus kneels at the bowl for the whole conversation (the goodbye answer, added last, never had the stand-up)
    # The goodbye ("Grille's off") keeps him kneeling: its answers get him up themselves, after the last line (round 20)
    # kneeling for the whole conversation (panel polish round 1: he stood up between questions, at night back by the
    # bunk): a returning conversation, on his knees at the bowl's own spot, up only on "That's all for now."
    I("talk", [{**START_HIDING, "object": "gus_kneel_talk", "at": {"x": 590, "y": 612, "facing": "right"}}, SHOW("gus_kneel_talk"), DLG("\"Go on, son.\"", [
        CH("Grille's off, Preacher.", [
            pause_before(M("\"Then what are you still doing talking to a toilet, son?\""), 1.6, "cough_pipe"),
            SF("goodbye_said"),
            DLG(GOODBYE_PROMPT, [
                # Gus brings Tank up himself, so the choice needs only a visit to the chow hall (chow_left, already
                # in the proof's state), not a remembered kindness: a tank_fed bit doubled every segment after chow
                CH("Tank, in the chow hall. Big man. Says you looked after him.", [
                    SF("thanks_passed"),
                    M("\"That boy. Ate my cornbread for twelve months.\"", speaker="Preacher"),
                    pause_before(M("\"Tell him... no. He knows.\"", speaker="Preacher"), 1.4, "cough_pipe"),
                    DLG(GOODBYE_PROMPT, goodbye_choices())],
                   [NF("chow_left", "3"), NF("thanks_passed")]),
                *goodbye_choices()])], [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open")), NF("goodbye_said")]),
        *[
        # two choices with the same words, one talk each (a talk's branch says one voiced line at most): the first
        # time he asks, the white king too
        CH("Cover me tonight. I'm cutting the grille.", [
            ADD("white_king"), SF("cover"), SCORE("cover", 1),
            M("\"Lord. All right. I'll flush every minute till my arm falls off. These pipes'll sing like Sunday.\""),
            M("\"And son. Take the white king off my old board. When you're out, hold it up for Birdie. He'll know the white side won.\""),
            M("\"Go on.\"", sfx="flush")],
           [INV("cell_night"), NF("cover"), SAWING, ANY(HAS("wrapped_blade"), HAS("hacksaw_blade")), NHAS("white_king")]),
        CH("Cover me tonight. I'm cutting the grille.", [
            SF("cover"), SCORE("cover", 1),
            M("\"Lord. All right. I'll flush every minute till my arm falls off. These pipes'll sing like Sunday.\""),
            M("\"Go on.\"", sfx="flush")],
           [INV("cell_night"), NF("cover"), SAWING, ANY(HAS("wrapped_blade"), HAS("hacksaw_blade")), HAS("white_king")]),
        # one choice per stage of the plan, each its own talk (Gus asks aloud, Preacher answers after him)
        *[CH("What's the plan?", lines, when) for when, lines in (
            ([NF("kite_received")], [M("\"A line, son. A long thread, a weight. Under your door. Then wait.\"")]),
            ([F("kite_received"), NF("kite_read")], [M("\"Read my kite against the Good Book. Chapter, verse, word. You got time.\"")]),
            ([F("kite_received"), F("kite_read"), NF("order_sent")], [M("\"Write what you need, son. Know what's in your way first, and what's under it. And a man can borrow a pencil, if he's friendly with the cart.\"")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), NF("reply_read")], [M("\"My answer's in numbers, same as before. Count careful.\""),
              M("\"No book named this time. A preacher starts at the beginning.\"", speaker="Preacher")]),
            # Dunleavy: what he's short of, then what pays it, then where to put it (PAY_WITH: what the game takes)
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), NF("knows_debt"), NOT(PAY_WITH)], [M("\"Dunleavy looks away for a living, son. Find out what he's short of. Guards gossip in the showers like old women.\"")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), F("knows_debt"), NOT(PAY_WITH)],
             [M("\"Three hundred to Ruiz, and Friday coming. A scared man takes stamps or music. Find him one or the other.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), HAS("ruiz_marker")],
             [M("\"Ruiz's page, marked paid? Then Dunleavy's square and don't know it yet. Yard morning, it's his face at your door window, not Shoes's. Put it in his hand right there. A paid man smokes slow.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), NHAS("ruiz_marker"), PAY_WITH],
             [M("\"Shoes's stamps? A scared man takes a down payment. Yard morning, it's Dunleavy's face at your door window, not Shoes's. Put them in his hand right there. A paid man smokes slow.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), F("bribed"), NF("sock_got")],
             [M("\"Birdie's patient. That camera's lazy. And you're the clever one, son.\""),
              M("\"Next yard day: sun, that mirror, and wait till the eye on the pole looks at the wall.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), F("bribed"), F("sock_got")], [
                M("\"You got the sock? Then it's a matter of nerve, son. And me, flushing like a fool. And when you're down there: left. Always left.\""),
                M("\"I stoked that boiler house as a trusty, years back. They never shut the right side off. Too cheap, and too scared.\"")]))],
        CH("Tell me about this cell.", [M("\"Built 1911, for the madhouse. Steam tunnels under everything, boiler house to the river. Bricked up the doors in '58 and forgot.\""),
            M("\"My fourth year in here I got the mortar soft round that grille with a spoon and a lot of spit. Then they moved me next door. Somebody ought to use my hole, son.\""),
            SF("tunnels_known")]),
        CH("What are you in for?", [M("\"A man hurt my sister, son. I was quicker than the law. Thirty-one years, and I'd still be quicker.\""),
            M("\"The Hole? They keep me here 'cause I keep walking out of everywhere else. On paper.\""),
            # he asks back, and Gus tells him (the opening's own recorded words), so Danny's letter pays off something said aloud
            M("\"And you, son? They don't put a man in the Hole for parking tickets.\"", speaker="Preacher"),
            M(INTRO_DANNY),
            M("\"Family. Lord. Same sentence, son. Just a different judge.\"", speaker="Preacher")]),
        CH("Who's Birdie?", [M("\"My sister's boy. Six when they put me in. Flies his little machine like it's a kite now. Patient boy.\"")], [F("order_sent")]),
        CH("Why help me?", [M("\"I'm too old to crawl and too stubborn to die in here without winning something.\""),
            M("\"Birdie's flying machines over prison walls for his old uncle. Least I can do is give him somebody worth flying for.\"")]),
        stand_up(CH("That's all for now.", [M("\"Go with God, and go quiet.\"")], leave=True)),
    ]], return_=True)], [ST("toilet", "dry")]),
    I("use_item", held_pose("gus_kneel_bail", M("I bail the bowl with the cup, scoop by scoop, into the sink. Gross. Effective. Without the water in the way, the pipe carries every sound from next door: someone humming a hymn, and a slow cough."),
                            now=[SS("toilet", "dry"), SCORE("bail", 1)], late=[OFF_BOWL_WALK]),   # held_pose rises first
      [ST("toilet", "full")], item="styrofoam_cup"),
    I("use_item", M("It's already dry."), item="styrofoam_cup"),
    I("use_item", M("I am not flushing my only roll of toilet paper. It has a destiny."), item="toilet_paper"),
    I("use_item", M("Down the pipe? Preacher said the line, and he'd know."), item="order_kite"),
    I("use_item", M("\"That's my own hand. You've got the Good Book. Count.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="kite"),
    I("use_item", M("\"Where does any book start, Mulvaney? Count from there.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="reply_kite"),
    I("use_item", M("\"Not yet. Hold it up when you're out.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="white_king"),
], state="full", walk_to=(590, 612, "right"),
   talk_range=60))   # from the bunk at night he gets up and walks to the bowl before he kneels (panel polish round 1)

add(obj("sink", "Sink", "The little steel sink on top of the toilet unit.", 604, 326, 74, 44, [
    I("use_item", M("The sink runs three seconds at a time. It's the bowl where the water's in the way."), item="styrofoam_cup"),
    bend_spork("I lean it on the sink's edge till it creases double. A flat little blade. Prison toolmaking, lesson one.", facing="up", set_="take_up"),
    I("look", M("A push-button tap that runs for exactly three seconds, cold.")),
    # shown (polish round 12): his hands at the tap, twice (the roll's soaking reach), then the line to us
    I("hand", [TAKE("take_up", "up", times=2, then=[M("I splash my face. Three seconds of cold water. Today's highlight.")])]),
    I("talk", M("I gargle a hymn. Preacher gargles back."), [F("met_preacher")]),
    I("talk", M("I gargle a hymn. Somewhere next door, someone gargles back.")),
    # the roll held under the tap, twice (the panel's round 24: told over him standing idle)
    I("use_item", [TAKE("take_up", "up", REM("toilet_paper"), ADD("wet_paper"), times=2,
                        then=[M("I soak the roll under the tap till it's a gray sludge that holds its shape. Papier-mâché, Hole edition.")])], item="toilet_paper"),
    I("use_item", M("Wetting it again won't help. It needs something to bind it."), item="wet_paper"),
], color="rgba(160,200,220,0.35)", walk_to=SINK_STAND))

add(obj("cell_mirror", "Steel Mirror", "A polished-steel mirror bolted over the sink.", 611, 188, 62, 114, [
    I("look", M("Polished steel, not glass: glass is a weapon. My face looks back, blurry and tired. Somebody's going to have to look this tired in my bunk.")),
    I("hand", M("Bolted flush to the wall, no screw heads. This one's going nowhere. Maybe somebody else's isn't.")),
    I("talk", M("\"You can do this.\" The mirror is unconvinced.")),
    I("use_item", M("No screws to turn. Whoever hung this one did it properly."), item="bent_spork"),
]))

# shown (round 21): a white flash at the cage, the shake, the tier's lights flickering out, and the dark. Round 29 (the
# independent panel's round 28: the death stood at the old spot with no reach): staged as the warning is, a walk to
# UNDER_CAGE, up on his toes with the hand at the cage (reach_up), and the flash as the hand gets there (its frame 1)
# Round 30 (the independent panel's round 29: the hand stopped about 150 px under the cage, no spork): the death's own
# set, reach_jab (build_reactions.py), the spork in his fist and a hop on its third frame that puts the tines in the
# cage's foot, the flash as they get there; he is in the air for a beat, then the collapse.
# Round 31 (the independent panel's round 30: the tines short of the cage on an open hand, the hop's frame too quick
# for a film to catch): the spork in a closed fist and the hop a little higher (build_reactions.py), and the hit frame
# held about 0.6 s with the flash and shake on it (the step 1.3 s at the sheet's 3 fps; was 0.95, about 0.3 s up).
# Polish round 6 (the independent panel: the spork poked the wall a head below the light, and no spark landed on the
# fitting): the toes frame before the hop is a dip to spring (build_reactions.py JAB_DIP), so the hop reads as a jump,
# and a spark (cage_spark, drawn in code) bursts at the cage's foot where the tines go in, with the flash
# Polish round 7 (the hop was a straight-legged float, sandals on the wall over the vent): in the air his knees bend,
# shins tucked behind him, held two frames (0.5 s) for the hit, and he lands in the crouch before the collapse
# (five frames at 4 fps in the step's 1.3 s, the landing crouch held its last 0.3 s)
# Polish round 8 (the hop still read as standing on the vent, and he popped from his back in the air to the front-facing
# collapse): in the air his calves fold back with the soles to us, clear wall under him and a small faint shadow on the
# floor (build_reactions.py JAB_CALF, SOLE, the shadow drawn into the sheet); after the crouch, one frame turning
# toward us (jab_turn, his three-quarter figure, 0.2 s) before he falls
# Polish round 9 (the spork blinked out of his fist on the turn frame and never landed): it stays in his fist on the
# turn and the collapse's first frame (build_reactions.py collapse_spork), and as he goes down (the collapse's second
# frame, at_frame 1) it lies on the floor in front of him with a tink (dropped_spork, drawn in code; audio/spork_tink)
# Polish round 12 (the first-room panel, round 3: he hung a metre up the wall, and the lamp glowed on while "the whole
# tier went dark"): the leap has its arc (seven frames at 6 fps, the hit on frame 3 at the top), and the hit puts the
# tier out (tier_dark: the cell's lighting_variants, art.py, a dark wash with the bulb's glow gone)
LIGHTS_OUT_STEPS = ({"sprite_set": "reach_jab", "seconds": 1.2, "effects": [CUE("flash"), CUE("shake"), SHOW("cage_spark"), SF("tier_dark")], "at_frame": 3},
                    STEP_(0.2, CUE("flicker"), HIDE("cage_spark"), set_="jab_turn"),
                    {**STEP_(1.1, SHOW("dropped_spork"), SOUND("spork_tink"), set_="collapse_spork"), "at_frame": 1},
                    # first-room panel, round 2: the fade began as he landed, so he was down under a second before
                    # the card: he lies still 1.5 s in the dimmed room, then the dark comes, then the card
                    STEP_(1.5, set_="flat_spork"),
                    STEP_(1.4, CUE("fade_to_black", seconds=0.9, hold=3, fade_back=0.6), set_="flat_spork"))
def lights_out(die):
    """The walk under the cage (as wet_fingers_warning walks), then the reach, the flash and the fall, held under `die`."""
    return [{"type": "traverse", "from_here": True, "path": [list(UNDER_CAGE[:2])], "sprite_set": "walk", "facing": "up",
             "then": [CAUGHT(die, *LIGHTS_OUT_STEPS, facing="up")]}]
# the spark where the jab's tines meet the cage's foot (the hop frame's spork tip, about (480, 57); bottom centre), shown for the hit
add(obj("cage_spark", "", "", 480, 72, 22, 29, [], visible=False,
        sprite=sp("cage_spark", 11, 11, 3, 8, pass_through=True, filter="none", loop=False)))
# the spork where it fell as he went down (Lights Out): on the floor in front of his right hand, shown only in the death's
# collapse (16 x 5 game pixels; a sprite object stands on its position, bottom centre)
# Polish round 10: he falls 28 game pixels to our right of where he stood (build_reactions.py LIGHTS_OUT_FALL, his
# boots off the bunk's leg), so the spork lies 56 units further right too, by his hand; 16 x 7 with its tines
DROPPED_SPORK_AT = (UNDER_CAGE[0] - 46 + 56, UNDER_CAGE[1] + 14)
add(obj("dropped_spork", "", "", *DROPPED_SPORK_AT, 32, 14, [], visible=False,
        sprite=sp("dropped_spork", 16, 7, 1, 0, pass_through=True, filter="none")))
add(obj("ceiling_light", "Caged Light", "A bulb in a steel cage.", 444, 9, 76, 61, [
    I("look", M("A bulb in a cage. Live wires run in behind it. Live wires and wet hands: pass.")),
    I("hand", M("Hot. And caged. And wired to a building that would love to electrocute me.")),
    I("talk", M("\"Could you be a little less fluorescent?\" It could not.")),
    wet_fingers_warning("bent_spork"),
    I("use_item", lights_out(DIE("Lights Out, Permanently", "You poked a bent spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone.")), item="bent_spork"),
    wet_fingers_warning("spork"),
    I("use_item", lights_out(DIE("Lights Out, Permanently", "You poked a spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone.")), item="spork"),
]))

# The knock on the wall he shares with D-13 (polish round 6: from the floor's corner, facing up, his fist met the back
# wall under the window, and its first frame was an open palm going up that read as a wave): from his bunk, which runs
# along that wall, lying on his back with his far fist on the bricks just above the mattress (gus_bunk_knock,
# build_bed_poses.py: an edit of the lying picture), a fist from the first frame, a rap on each of the last two steps.
# Standing, he lies down first (BED_DOWN); lying, he knocks where he lies (in_place). He stays lying after it: a click
# to walk gets him up (the bunk poses' exit_steps). The deed and his line come once the knock is done (`then`).
KNOCK_STEPS = [("gus_bunk_knock", 0.45, None), ("gus_bunk_knock", 0.35, "pipe_knock"), ("gus_bunk_knock", 0.5, "pipe_knock")]


def WALL_KNOCK(then, lying=False):
    return bunk_moves(KNOCK_STEPS if lying else BED_DOWN + KNOCK_STEPS, "gus_lie_back", then)


KNOCK_BACK = "I knock twice. Two knocks come back. Preacher's still there. So am I."
# Before the pipe talk names him, the voice through the wall is nobody yet (first-room panel, round 2: Preacher's face
# and name came up on the knock, through a wall, before "They call me Preacher"): its own speaker, with no portrait
WALL_VOICE = "Voice next door"
KNOCK_PHONE = [SF("knocked"), DELAY(1.2, [M("\"Use the phone, son. Bail your bowl.\"", speaker=WALL_VOICE)])]
add(obj("left_wall", "Left Wall", "The wall I share with D-13.", 0, 60, 235, 180, [
    I("look", M("The wall I share with D-13. Somebody on the other side coughs at night, like a man with all the time in the world.")),
    I("hand", [WALL_KNOCK([SF("knocked"), M(KNOCK_BACK)], lying=True)], [LYING, F("met_preacher")], in_place=True),
    I("hand", [WALL_KNOCK(KNOCK_PHONE, lying=True)], [LYING], in_place=True),
    I("hand", [WALL_KNOCK([SF("knocked"), M(KNOCK_BACK)])], [F("met_preacher")]),
    I("hand", [WALL_KNOCK(KNOCK_PHONE)]),
    I("talk", [M("\"Hello?\"", speaker="Gus"), M("\"...bowl...\"", speaker=WALL_VOICE)], [NF("met_preacher")]),
    # once they've talked down the pipe, "...bowl..." belongs to before (first-room panel, round 3): a hello through
    # the wall is the knock, two back (his voiced KNOCK_BACK, as Hand does)
    I("talk", [WALL_KNOCK([SF("knocked"), M(KNOCK_BACK)], lying=True)], [LYING], in_place=True),
    I("talk", [WALL_KNOCK([SF("knocked"), M(KNOCK_BACK)])]),
], color=NAV, walk_to=(BED_SPOT["x"], BED_SPOT["y"], BED_SPOT["facing"])))

# Hints: the last match wins, so they run from the least to the most urgent.
CELL_OBJS = ["gus_slot", "gus_crouch", "gus_crouch_dark", "gus_crawl", "dunleavy_face", "kroll_face", "kroll_day_face", "gus_kneel_bail", "gus_kneel_talk", "gus_saw", "gus_lift", "gus_kneel_reach", "gus_kneel_grille",
             "gus_lie_back", "gus_sit_edge", *BED_POSES, "wall_shelf", "cell_door", "door_window", "food_slot", "door_gap",
             "bunk", "blanket", "bunk_sheet", "slit_window", "bible", "chess_set", "request_form", "toilet_paper_roll",
             "toothpaste_tube", "vent_grille", "toilet", "sink", "cell_mirror", "dropped_spork", "ceiling_light", "cage_spark", "left_wall"]
SHELF_ART = ["request_form_art", "toilet_paper_roll_art", "toothpaste_tube_art"]
# The fishing line's two parts drawn where the Hands find them (build_idle_life.py), so the first pickups are things on
# screen, not lines hidden in a big painted thing: the white pawn at the front of the board and the loose thread off
# the blanket's hem, each gone once taken (the flags those Hands already set). They take no clicks: the chess set's
# and the blanket's hotspots answer as before.
add(obj("chess_pawn_art", "", "", 481, 298.7, 10, 19, [], visible_when=[NF("pawn_taken")],
        sprite=sp("chess_pawn", 5, 7, pass_through=True)))
add(obj("blanket_thread_art", "", "", THREAD_AT[0], THREAD_AT[1], 14, 32, [], visible_when=[NF("thread_taken")],
        sprite=sp("blanket_thread", 7, 12, pass_through=True)))
PICKUP_ART = ["chess_pawn_art", "blanket_thread_art"]
# the sun through the slit, on the floor: by the toilet in the morning, over by the bunk in the evening (build_sunbar.py)
add(obj("sunbar", "Stripe of Sun", "Sun from the slit window, lying on the floor.", 510, 714, 420, 136, [], layer="floor",
        sprite=sp("sunbar", 210, 68, cols=2, pass_through=True, filter="none", frame_when=[{"when": [EVENING], "frame": 1}])))
V["cell"] = view("cell", "Cell D-14", None, START,
    ["sunbar", "cell_dust"] + CELL_OBJS[:16] + ["door_waiting", "tray_slot", "shoes_body", "kroll_body", "dunleavy_body", "dunleavy_waiting_body", "shoes_face", "dunleavy_waiting", "cup_glint"] + CELL_OBJS[16:] + ["tray"] + SHELF_ART + PICKUP_ART, bg="cell_day", hints=[
    H("Everything in this cell is something else waiting to happen. Look at everything, then try your hands on it."),
    H("Mornings, the cell door opens: knock on it, and you go out to the yard or the showers, depending on the day. To come back, knock on the gate or the bars, or talk to the guard.", [MORNING, NOT_OUT],
      "Somebody always comes by this door in the mornings. Maybe it opens for you, too."),
    H("Nothing more today. Lie on the bunk to pass the night.", [EVENING], nudge="Days end. You decide when."),
    # the generic time-of-day hints sit early, so every specific hint after them wins (hints are last-match)
    H("Nothing more today. Lie on the bunk to pass the night.", [EVENING, F("order_sent")], nudge="Days end. You decide when."),
    H("Mornings, use the door. It's the yard or the showers, depending on the day.", [MORNING, NOT_OUT, F("order_sent")], nudge="Some things only happen outside this cell."),
    H("Breakfast came with more than breakfast. Take the tray.", [MORNING, NHAS("styrofoam_cup"), NF("tray_kept")], nudge="Nothing that comes through the slot is only what it looks like."),
    H("There's another cell on the other side of the left wall. Knock.", [NF("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "That left wall is all there is between you and the next cell."),
    H("Somebody's coughing through the left wall. Knock.", [NF("knocked"), ST("toilet", "full"), NF("met_preacher"), F("cough_heard")],
      "Somebody's on the other side of that left wall. People who cough can hear knocks."),
    H("The toilet's plumbing runs into his cell: empty the bowl with something that holds water, then talk into it.", [F("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "He told you how to reach him. What's between your bowl and his?"),
    H("The bowl's dry. Talk into it.", [ST("toilet", "dry"), NF("met_preacher")], nudge="Empty bowl, open pipe. Who's on the other end?"),
    H("Preacher wants a line. Make it from a long thread off the blanket and a heavy little weight from the shelf. Click one item, then the other.", [F("met_preacher"), NHAS("fishing_line"), NHAS("hook_line")],
      "Preacher asked for something long and something heavy. You're sitting on one of them."),
    H("Use the fishing line on the gap under the door.", [F("met_preacher"), NF("kite_received"), ANY(HAS("fishing_line"), HAS("hook_line"))],
      "A line that travels. A door with a gap. Preacher's on the other side of it."),
    H("The kite's a book code. Each group is chapter, verse and word. Use it on the Bible, and count the words carefully.", [HAS("kite"), NF("kite_read")],
      "Numbers in threes. There's exactly one book in this cell."),
    H("You need a pencil. Shoes comes by with breakfast; talk to him through the window.", [F("kite_read"), NHAS("pencil_stub")],
      "To write back, you need something to write with. Who comes to your door every morning?"),
    H("Use the pencil on the request form on the shelf to write your order, then send it down the line under the door.", [F("kite_read"), HAS("pencil_stub"), NF("order_sent")],
      "Paper's on the shelf. Your answer goes the way his kite came."),
    H("Preacher's answer is numbers too, but it names no book. Use it on the Bible. A preacher starts at the beginning, so Genesis.", [HAS("reply_kite"), NF("reply_read"), NF("reply_book")],
      "Chapter one, verse three. Every book has one. Where would a preacher start?"),
    H("Use Preacher's answer on the Bible again: Genesis 1:3, the seventh word.", [HAS("reply_kite"), NF("reply_read"), F("reply_book")],
      "You've found the verse. Read it, and count."),
    H("Something shiny to flash. The shower mirror hangs on its last screw, and the spork folds on any hard edge.", [F("reply_read"), NF("mirror_taken")],
      "Birdie answers light with light. What in this prison throws light? Shower days, look at the walls."),
    H("The request form can ask for more than paper dreams. The step-down program gets you evening chow with other people. Use the pencil on it.", [HAS("pencil_stub"), F("chow_privilege", "false"), F("order_sent")],
      "That request form has a front as well as a back."),
    H("Look at Shoes's radio in your items. Corroded contacts want something gritty, a missing tab wants something thin and metal.", [ANY(HAS("broken_radio"), HAS("cleaned_radio")), F("order_sent")],
      "You were a mechanic. Look at the radio closely. Two things are wrong with it."),
    H("Dunleavy needs paying, and you're broke. Shoes's radio died. Ask him about it at breakfast, then fix it.", [F("knows_debt"), NF("bribed"), NHAS("stamp_book"), NHAS("ruiz_marker"), NHAS("fixed_radio"), NHAS("broken_radio"), NHAS("cleaned_radio")],
      "Dunleavy needs money and you have none. Who on this tier would pay for a favor?"),
    H("Shoes only comes round in the morning. Give him the radio then. Or find someone in the chow hall who wants music.", [HAS("fixed_radio"), F("order_sent")],
      "A working radio is worth something to its owner. Maybe to someone else, too."),
    H("Step-down is approved, so in the evening, after your hour out, use the door. Chow hall, three times only.", [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], nudge="That slip in the morning was good news. Evenings, the door."),
    H("Dunleavy runs the yard. On a yard-day morning his face is at your door window instead of Shoes's: give him the stamps or Ruiz's marker then, once you know what he owes.", [ANY(HAS("stamp_book"), HAS("ruiz_marker")), F("order_sent"), NF("bribed")],
      "You've got something a tired guard might want. Mornings, the guards come to your door."),
    H("Next yard day, flash the mirror at the pines while the camera looks at the wall, then hook the sock off the roof.", [F("bribed"), NF("sock_got")],
      "Dunleavy's paid. Next yard day, Birdie's waiting for a signal. Mind the camera."),
    H("Soak the toilet paper at the sink, knead in the soap, press on the hair. A head for your bunk.", [F("sock_got"), NHAS("dummy_head"), NF("dummy_made")],
      "Kroll's light only has to see a head on your pillow. What's pale and shapeable, and what's hair-colored?"),
    H("Wrap a blade in a strip of sheet. Tonight: the dummy in the bunk, Preacher flushing, then cut.", [ANY(HAS("hacksaw_blade"), HAS("wrapped_blade"))],
      "A blade with no handle opens your hand before it opens a bolt. Tonight you'll need a grip, a stand-in for the count, and a lot of noise."),
    # earning the order: what's in the way, and what's under it
    H("Before you write the order, look closely at the floor grille. What would get you through it?", [F("kite_read"), HAS("pencil_stub"), NF("order_sent"), NF("grille_known")],
      "You can't ask for what you need until you know what's in the way."),
    H("Ask Preacher about this cell (talk into the dry toilet): what's under the floor?", [F("kite_read"), F("grille_known"), NF("tunnels_known"), NF("order_sent")],
      "Blades for the bolts, sure. And after the bolts? Preacher knows this building."),
    # the shakedown
    H("The mirror's behind the toilet. Hand the toilet to fish it out.", [F("mirror_stashed"), F("shakedown_done")], nudge="You hid something. Where?"),
    H("It's the last night, and you can finally write to Danny. Pencil on the form, then send it to Preacher on the line.", [F("sock_got"), NF("letter_sent")], nudge="One thing you've never managed to write. Tonight you can."),
    H("Step-down is approved, so in the evening, after your hour out, use the door. Chow hall, three times only.", [EVENING, F("order_sent"), F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], nudge="That slip in the morning was good news. Evenings, the door."),
    H("Shakedown tomorrow. Stash the mirror before you sleep, somewhere Kroll won't look. Behind the toilet, say.", [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")],
      "Kroll's tossing cells for a mirror. Where does nobody ever look?"),
    # the escape night: the chow hall can wait (these come after the step-down hint so they win the evening)
    H("Soak the toilet paper at the sink, knead in the soap, press on the hair. A head for your bunk; then lie down and let the lights go out.",
      [EVENING, F("sock_got"), NHAS("dummy_head"), NF("dummy_made")],
      "The chow hall can wait. Tonight Kroll's light only has to see a head on your pillow."),
    H("Everything's ready. Skip the chow hall tonight. Lie on the bunk and let the lights go out.",
      [EVENING, F("sock_got"), ANY(HAS("dummy_head"), F("dummy_made"))],
      "No more errands. Whatever happens next happens after lights-out."),
    H("That's Dunleavy's face at the door window, not Shoes. Use the stamps or Ruiz's marker on him (or the window, or the slot) before you go out.",
      PAY_DUE, "Look who's at the door window this morning. You've got something he wants."),
    H("Shower day. The loose mirror's in there; bring the folded spork.", [MORNING, SHOWER_DAY, NOT_OUT, F("reply_read"), NF("mirror_taken")], nudge="It's a shower day, and there's something on that wall you want."),
    H("Yard day, and Dunleavy's paid. Go out to the yard and flash the mirror at the pines while the camera looks away.", [MORNING, YARD_DAY, NOT_OUT, F("bribed"), NF("sock_got")], nudge="Dunleavy's paid, and it's a yard day. Birdie's waiting."),
    H("Yard day, and Dunleavy's paid. Fish the mirror out from behind the toilet first, then out to the yard.", [MORNING, YARD_DAY, NOT_OUT, F("bribed"), NF("sock_got"), F("mirror_stashed")],
      "Your signal lamp's still hidden."),
])
# a middle day's surprise (the panel's round 21): once Shoes has his radio back, the next time Gus comes into the cell a
# saxophone drifts down the tier (radio_heard, a first-time flag the proof folds)
RADIO_LINE = "Down the tier, faint and tinny, a saxophone. Shoes's radio, working the shift with him. I did that."
# Round 26 (the independent panel: about 65 s locked from the showers' "Done" to Tank's question): on the first chow's
# evening the line waits for his next walk in (it would come between the door and Dunleavy's slip), and the saxophone
# itself plays faint under Dunleavy's walk past the other cells (forced_chow)
V["cell"]["on_enter"] = [IF([F("radio_returned"), NF("radio_heard"), *NO_CHOW_DUE], [SF("radio_heard"), DELAY(2.0, [M(RADIO_LINE, sfx="radio_sax")])])]
V["cell_night"] = view("cell_night", "Cell D-14, Night", None, START,
    ["door_gap_light", "cell_dust"] + CELL_OBJS + SHELF_ART + PICKUP_ART + ["dummy_in_bunk", "grille_hole_only", "grille_held", "grille_hole", "torch_spot", "kroll_slot"], hints=[
    H("Night. Kroll walks the tier. When you hear his keys, be in your bunk, or leave someone there.", nudge="Night. The toilet's your phone, and the bunk sleeps you to morning."),
    H("Tuck the dummy head into the bunk.", [HAS("dummy_head")], "Your stand-in belongs where Kroll's light will look."),
    H("Before cutting, ask Preacher through the toilet to cover the noise.", [HAS("wrapped_blade"), NF("cover"), SAWING],
      "A saw on steel at night rings like a bell. Who could make a louder noise?"),
    H("Wrap a blade in a strip of sheet first. Bare, it bites.", [HAS("hacksaw_blade")], nudge="Hold a hacksaw blade bare and it saws your palm before the bolt."),
    H("Preacher's flushing. Use the wrapped blade on the grille.", [F("cover"), ST("vent_grille", "bolted")], nudge="The pipes are roaring. Saw while they do."),
    H("Two bolts to go. Wait out Kroll's round (the dummy in the bunk, or you in it), then saw again.", [F("cover"), ST("vent_grille", "half")], nudge="Halfway. The count comes round; then finish it."),
    H("Shakedown at breakfast: stash the mirror behind the toilet before you sleep.", [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")], nudge="The tier said shakedown. Where won't Kroll look?"),
    H("Lift the grille out and crawl in. Make sure someone's asleep in your bunk first.", [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))],
      "The grille's free. The count still checks your bunk."),
    # last, so it wins while Kroll's round is coming (the fair-hunt rule)
    H("Kroll's coming. Into the bunk, or leave somebody in it.", [KROLL_NEAR], "Footsteps and keys: the count."),
])
