"""Feeding Station: The Keth-Vari in its cell: the conversation, the paste, the promise, and after the override the scratched route.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_feeding_station ───────────────────────────────────────────────────────────────────────────────────────
FEEDING_STATION_LIGHTS = {
    "lights": [
        light(0.18, 0.4, 0.2, [140, 60, 200], 0.6, 0.35, 0.3, 0),
        light(0.15, 0.55, 0.15, [160, 70, 220], 0.5, 0.3, 0.22, 1.2),
        light(0.6, 0.35, 0.2, [60, 200, 140], 0.4, 0.25, 0.22, 0.5),
        light(0.85, 0.4, 0.2, [50, 180, 120], 0.55, 0.3, 0.18, 2),
    ],
    "flicker": True,
}

act1_feeding_station = {
    "id": "act1_feeding_station",
    "name": "Feeding Station",
    "objects": [
        "idle_feeding_tube",
        "nutrient_dispenser",
        "feeding_troughs",
        "energy_barrier_enclosures",
        "caged_prisoner",
        "enclosure_monitors",
        "nav_act1_feeding_station_to_act1_morgue",
        "nav_act1_feeding_station_to_act1_containment_corridor",
        "nav_act1_feeding_station_to_act1_specimen_archive",
        "prisoner_cage_scratches",
    ],
    "background_key": "act1_feeding_station",
    "background_file": "backgrounds/act1_feeding_station.webp",
    "sprite_filter": "brightness(0.85) saturate(0.85)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF)
    "hints": [
        H("The morgue is to the left and the specimen archive to the right, and both are worth exploring.",
          nudge="Passages left and right. Something here feeds the prisoners. Something else... doesn't."),
        H("The nutrient dispenser still works, and its paste might have uses besides eating.", when=[NHAS("nutrient_paste_tube")],
          nudge="That dispenser's still working. Breakfast, maybe. Maybe not for me."),
        H("The morgue through the left passage and the archive to the right may both hold things I need.", when=[HAS("nutrient_paste_tube"), NF("morgue_visited")],
          nudge="I haven't been through the left passage yet."),
        H("I haven't found a way off this deck yet, so I search the morgue and the archive properly.", when=[HAS("nutrient_paste_tube"), F("morgue_visited"), NF("security_locks_overridden")],
          nudge="I've seen most of this end. Have I looked properly, though?"),
        H("The caged creature wants something from me, so I Talk to it again.", when=[F("prisoner_spoken"), NF("promised_freedom"), NF("prisoner_freed")],
          nudge="The Keth-Vari keeps watching me. I don't think it's finished talking."),
        H("I promised to open its cage, and the override in Security opens every lock on this deck.", when=[F("promised_freedom"), NF("prisoner_freed")],
          nudge="I made a promise. Whatever opens the locks on this deck opens that cage."),
        H("The cage is open, and the creature left scratches on its floor for me to Look at.", when=[F("prisoner_freed"), NF("vent_route_known"), ANY(F("promised_freedom"), F("prisoner_fed"))],
          nudge="The cage is empty. Not quite empty: something's scratched into the floor."),
        H("The override opened the grate in the corridor floor. That's my way down.", when=[F("security_locks_overridden"), ANY(F("vent_route_known"), NF("prisoner_freed"))],
          nudge="Every lock on the deck let go. The corridor floor included."),
        H("The drone is coming: out to the morgue or the archive until it passes.", when=[NEAR("hunter_patrol")]),
    ],
    "character": {"x": 161, "y": 637, "facing": "right", "sprite_set": "idle"},
    "ambient_lighting": FEEDING_STATION_LIGHTS,
    "walk_area": {
        "footsteps": SOFT_STEPS,   # the organic floor: soft, wet steps (metal elsewhere)
        **FLOOR("act1_feeding_station"),   # traced from its floor mask (scripts/build_floor_masks.py)
        "depth_scale": {"far_y": 507, "far": 0.9, "near_y": 719, "near": 1.2},   # he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside the furniture)
    },
    "lighting_variants": deck_lighting(FEEDING_STATION_LIGHTS),
    # the nearest barrier spits a few violet sparks now and then while it holds (gone once the override drops it), and
    # warm breath curls off the paste in the trough (behind him)
    "particles": [
        {"kind": "sparks", "region": [[212, 200], [282, 200], [282, 300], [212, 300]], "count": 5, "every": [4, 9],
         "first": 3, "angle": 60, "spread": 50, "speed": 90, "gravity": 260, "period": [0.3, 0.7], "size": [1, 2],
         "color": [205, 170, 255], "opacity": 0.8, "when": [NF("security_locks_overridden")]},
        {"kind": "drift", "region": [[515, 360], [645, 360], [650, 430], [505, 430]], "count": 6, "angle": -90,
         "spread": 20, "speed": 5, "sway": 5, "size": [3, 5], "period": [6, 10], "color": [200, 225, 205], "opacity": 0.1},
    ],
    "ambient_audio": "audio/ambient_feeding.mp3",
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

nutrient_dispenser = obj("nutrient_dispenser", "Nutrient Dispenser",
    "A dispenser that drips grey nutrient paste into the troughs on a timer.",
    544, 429, 52, 120, visual={"color": "#4a4a3a", "label": "Dispenser", "animation": "glimmer"},
    sprite=sprite_file("sprites/nutrient_dispenser.png", scale=0.12),
    interactions=[
        I("look", M("An arm squirts grey slurry into the troughs on a timer. It smells like wet cardboard and pennies. Sustenance, barely.")),
        I("hand", [
            M("I fill a tube with grey paste. On a ship this hungry, food is currency."),
            ADD("nutrient_paste_tube"),
            SF("nutrient_paste_taken"),
        ], when=[NHAS("nutrient_paste_tube")]),
        I("move", M("It's plumbed into the wall. A tank inside sloshes when I push.")),
        I("talk", M("Pale green fluid still cycles through the tubes to the cages. Fed on a timer, like livestock.")),
        I("use_item", M("I hold the jar under the spout. Not a drop. Probably for the best."), item="empty_sample_jar"),
    ], look_range=180)

feeding_troughs = obj("feeding_troughs", "Feeding Troughs",
    "Long troughs of grey nutrient paste for living specimens.",
    483, 451, 190, 194, color="#3a3a2a", label="Troughs",
    interactions=[
        I("look", M("Half-eaten paste, topped up automatically. Fresh scoop marks: something fed here recently.")),
        I("hand", M("Thick, lukewarm, faintly coppery. I wipe it on the trough's rim, which has seen worse.")),
        I("move", M("The trough stands on legs that grow out of the deck. I push; the paste doesn't even ripple. The rim is worn smooth by mouths.")),
        I("talk", M("\"What did they feed in here?\" The scrape marks on the rim all run toward the cages, not away.")),
        I("use_item", M("Scoop up a sample of the trough? I'm not that hungry. Yet."), item="empty_sample_jar"),
    ], look_range=180)

energy_barrier_enclosures = obj("energy_barrier_enclosures", "Specimen Enclosures",
    "Small enclosures behind shimmering energy barriers, holding living specimens.",
    210, 208, 243, 203, color="#2a3a4a", label="Enclosures",
    interactions=[
        I("look", M("The other barriers still hum, but the nearest cage stands empty behind its own. The override let it out, and the Keth-Vari didn't wait around."), when=[F("prisoner_freed")]),
        I("look", M("Behind flickering barriers pace a dog-like thing with too many legs and something mostly tentacles. They watch me like another prisoner, which I am.")),
        I("talk", M("I make a sound at the nearest creature. It answers with a low, mournful one. No shared language, but a shared situation.")),
        I("hand", M("Inches away, the hair on my arm stands up. Invisible barrier, very real static. I'll pass.")),
        I("move", M("The emitters are sunk into the ceiling and the floor, out of reach.")),
        I("use_item", M("The shard sparks off the static and nearly takes my eyebrows with it."), item="pod_glass_shard"),
    ])

# The conversation's words: the pilot says each choice aloud (his voiced line), and the Keth-Vari's answer waits for it.
PRISONERS = "\"We're both prisoners here, aren't we?\""
WAY_OUT = "\"Do you know a way out of here?\""
WHAT_ARE_THEY = "\"What are they? The ones who put us here?\""
DUCTS = "\"Do you know the ducts? Is there a safe way through?\""
PROMISE = "\"I'll find a way to open your cage. I promise.\""
GO = "\"I have to go.\""

def ASK(words, clip):
    """The pilot says a dialogue choice out loud: the choice's own words, with his recorded clip."""
    return M(words, voice=VO(clip))

def KETH_RUN():
    return M("Both caught. Both counted. But your cage has no door, small one. Run. Do what I cannot.", style="telepathic", voice="audio/voice/keth_run.mp3")
def KETH_WAY():
    return M("Down, where the walls are scratched. Follow them to where the ship breathes out into the dark: a door onto the stars. I know the way. I cannot walk it.", style="telepathic", voice=VO("keth_way"))
def KETH_CHOIR():
    return M("You named them already, in your head. The Choir. It is a good name. They are not on the ship. They are the ship. Every wall listens. Every vein sings.", style="telepathic", voice=VO("keth_choir_named"))

def CHOIR_HANDS():
    # the pilot squares "they are the ship" with the Choir hands, skulls and officers the floor shows (unvoiced)
    return M("So every lock shaped for those broad hands, every one of them I meet: fingers on one body. And I'm walking around inside it.")

# Feeding it (the dialogue's choice and the paste used on it): the item goes at once, its thanks wait for his line.
def FEED_PASTE():
    return SEQ(
        BEAT(M("I push the paste through the gap at the barrier's base. It sniffs, then wolfs it down.", voice=VO("pilot_keth_paste")),
             SF("prisoner_fed"), SCORE("prisoner_fed", 3), REM("nutrient_paste_tube"), SF("keth_talking", "false"), SF("keth_facing", "false")),
        # the gulp on "then wolfs it down" (the take's pauses: "It sniffs," ends 4.38 s, "then wolfs" starts 4.72 s)
        BEAT(SOUND("throat_gulp"), at_voice=4.9),
        BEAT(M("Warm. Thank you. You have a friend in this place now.", style="telepathic", voice="audio/voice/keth_fed.mp3"), after_voice=True),
    )

caged_prisoner = obj("caged_prisoner", "Caged Creature",
    "A creature standing behind the nearest energy barrier, watching me with clever, sad eyes.",
    242, 448, 75, 69, state="pacing", color="#3a2a4a", label="Prisoner",
    # the owner's sheet (build_keth_sheet.py): stands still on frame 0 (side-on, facing the room; the owner, Dec 11
    # 2026: its walking in place looked wrong), turns to face the pilot on frame 3 from his first word until he picks
    # what to say (keth_talking); a head taller than him (332 px x 0.35), inside the barrier's frame
    sprite=sprite_file("sprites/caged_prisoner.png", columns=4, frame_rate=2, scale=0.35, sequence=[0],
                       frame_when=[{"when": [ANY(F("keth_talking"), F("keth_facing"))], "frame": 3}],
                       # lit by its cage: the room's light, and a slow violet rim from the energy barrier around it
                       # (round 12; sprite.glow, not a drop-shadow in the filter, which the sprite-light lint can't read)
                       filter="brightness(0.85) saturate(0.85)",
                       glow={"color": [170, 80, 255], "radius": 9, "period": 4.0, "brightness": 1.0, "low": 0.6}),
    interactions=[
        I("look", M("A lean, lilac-grey creature with three eyes and long, shackled hands stands behind the nearest barrier, tracking me. Its monitor shows a little mouth and an open hand. Someone here thinks it talks. Maybe we can."), when=[NF("prisoner_spoken"), NF("prisoner_freed")]),
        I("look", M("The Keth-Vari watches me, its chain hanging between its wrists. Two prisoners, both a long way from home."), when=[F("prisoner_spoken"), NF("prisoner_freed")]),
        I("hand", SEQ(
            BEAT(M("Static crackles as I reach out.", voice=VO("pilot_keth_static"))),
            BEAT(M("No. The light bites. I have counted its teeth.", style="telepathic", voice="audio/voice/keth_light.mp3"), after_voice=True),
        )),
        # A Talk while the first meeting is still playing: it is already in his head (keth_talking is cleared by
        # every answer, and by the event keth_talk_dropped if he walks out before the choices come).
        I("talk", M("Not yet, small one. Listen first.", style="telepathic", voice=VO("keth_not_yet")), when=[F("keth_talking"), NF("prisoner_spoken")]),
        I("talk", SEQ(   # the first meeting, a line at a time: each waits for the voice before it; it stays in this
            # room (in_view): walk out before the choices and it is dropped, and the next Talk starts it again
            BEAT(M("\"Hello? Can you... understand me?\"", voice=VO("pilot_keth_hello")), SF("keth_talking")),
            BEAT(M("Not with ears, small one. Here.", style="telepathic", voice="audio/voice/keth_ears.mp3", lock_input=True), after_voice=True, wait=0.4),
            BEAT(M("Its voice isn't in the room. It's in my head, soft, like several people talking at once.", voice=VO("pilot_keth_in_head")), after_voice=True),
            BEAT(M("Keth-Vari. That is what I am. You are the new one. The wet one.", style="telepathic", voice="audio/voice/keth_name.mp3", lock_input=True), after_voice=True, wait=0.4),
            BEAT(DLG("It waits, humming at the back of my skull. What do I say?", [
                CH(PRISONERS, SEQ(
                    BEAT(ASK(PRISONERS, "pilot_keth_prisoners"), SF("keth_talking", "false"),
                         SF("prisoner_spoken"), SCORE("prisoner_spoken", 2), SF("prisoner_bond", "empathy")),
                    BEAT(KETH_RUN(), SOUND("discovery"), after_voice=True),
                )),
                CH(WAY_OUT, SEQ(
                    BEAT(ASK(WAY_OUT, "pilot_keth_way_out"), SF("keth_talking", "false"),
                         SF("prisoner_spoken"), SCORE("prisoner_spoken", 2), SF("prisoner_bond", "pragmatic"),
                         SF("airlock_hinted")),
                    BEAT(KETH_WAY(), SOUND("discovery"), after_voice=True),
                )),
                CH(WHAT_ARE_THEY, SEQ(
                    BEAT(ASK(WHAT_ARE_THEY, "pilot_keth_what_are_they"), SF("keth_talking", "false"),
                         SF("prisoner_spoken"), SCORE("prisoner_spoken", 2), SF("prisoner_bond", "knowledge"), SF("choir_nature_known")),
                    BEAT(KETH_CHOIR(), SOUND("discovery"), after_voice=True),
                    BEAT(CHOIR_HANDS(), after_voice=True),
                )),
                CH("[Say nothing. Just nod]", SEQ(
                    BEAT(M("I just nod.", voice=VO("pilot_keth_nod")), SF("keth_talking", "false"),
                         SF("prisoner_spoken"), SCORE("prisoner_spoken", 2), SF("prisoner_bond", "silent")),
                    BEAT(M("Quiet. Good. The quiet ones last longest here. Remember me.", style="telepathic", voice="audio/voice/keth_quiet.mp3"),
                         SOUND("discovery"), after_voice=True),
                )),
            ]), after_voice=True),
            in_view=True,
        ), when=[NF("prisoner_spoken")]),
        # A conversation (owner, Dec 19 2026): the questions come back after each answer until he says he has to go
        # (the way out; Esc too). It faces him while the choices are open (keth_facing: the way out and the paste clear
        # it, and keth_face_dropped if he walks out with the choices open). Its own flag, not keth_talking: nothing but the
        # sprite reads it, so the soft-lock search keeps it out of the state and folds the once-only choices
        # (airlock_hinted, choir_nature_known) again (segment 1 had grown about 3x without that)
        I("talk", [SF("keth_facing"), DLG("The Keth-Vari turns to me, chain swinging.", [
            CH(WAY_OUT, SEQ(
                BEAT(ASK(WAY_OUT, "pilot_keth_way_out"), SF("airlock_hinted")),
                BEAT(KETH_WAY(), after_voice=True),
            ), when=[NF("airlock_hinted")]),
            CH(WHAT_ARE_THEY, SEQ(
                BEAT(ASK(WHAT_ARE_THEY, "pilot_keth_what_are_they"), SF("choir_nature_known")),
                BEAT(KETH_CHOIR(), after_voice=True),
                BEAT(CHOIR_HANDS(), after_voice=True),
            ), when=[NF("choir_nature_known")]),
            CH(DUCTS, SEQ(
                BEAT(ASK(DUCTS, "pilot_keth_ducts"), SF("purge_warned"), SF("keth_sleep_water_told")),
                BEAT(M("The walls breathe hot. Where a mouth is scorched black, do not crawl in: that breath cooks. I know the way through. Open my cage, and I will show you.", style="telepathic", voice="audio/voice/keth_purge.mp3"), after_voice=True),
                # the stasis fluid's "for later": plants the Heart Valve in the Gut
                BEAT(M("And carry the sleep-water from your pod. Deep in, where the ship's heart clenches shut, it softens what it touches.", style="telepathic", journal=True, voice=VO("keth_sleep_water")), after_voice=True),
            ), when=[
                ANY(F("prisoner_bond", "empathy"), F("prisoner_bond", "pragmatic"), F("prisoner_bond", "knowledge"),
                    F("prisoner_bond", "silent")),
            ]),
            CH(PROMISE, SEQ(
                BEAT(ASK(PROMISE, "pilot_keth_promise"), SF("promised_freedom"), SCORE("promised_freedom", 2), SF("prisoner_bond", "empathy")),
                BEAT(M("Many have said this. I will believe you. Do not make me sorry, small one.", style="telepathic", voice="audio/voice/keth_promise.mp3"), after_voice=True),
            ), when=[NF("promised_freedom")]),
            CH("[Offer it the nutrient paste]", FEED_PASTE(), when=[HAS("nutrient_paste_tube"), NF("prisoner_fed")]),
            CH(GO, SEQ(
                BEAT(ASK(GO, "pilot_keth_go"), SF("keth_facing", "false")),
                BEAT(M("Go. I will be here. I am always here.", style="telepathic", voice="audio/voice/keth_go.mp3"), after_voice=True),
            ), leave=True),
        ], return_=True)], when=[F("prisoner_spoken"), NF("prisoner_freed")]),
        I("use_item", FEED_PASTE(), when=[HAS("nutrient_paste_tube"), NF("prisoner_fed")], item="nutrient_paste_tube"),
        I("use_item", M("I hold up the shard. The Keth-Vari's three eyes follow it, then me. It's seen braver plans."), item="pod_glass_shard"),
        I("use_item", M("I poke the scalpel at the barrier. It spits sparks up my arm. The Keth-Vari watches me with something like pity."), item="surgical_probe"),
        # it answers the likely items in its own (telepathic) voice; the rest get its fallback below
        I("use_item", M("Someone's promise. Carry it home for them, small one.", style="telepathic"), item="wedding_ring"),
        I("use_item", M("Not for my door. Mine opens from far away, in the room of watching eyes.", style="telepathic"), item="containment_key_card"),
        I("use_item", M("Your mark. I wore one too, once. I bit it off.", style="telepathic"), item="specimen_tag"),
        I("use_item", M("Sleep-water. I slept in it longer than you have been alive. Keep it close.", style="telepathic"), item="stasis_fluid_vial"),
        I("use_item", M("A rope with a tooth. Clever. The wet ones are always clever when they are frightened.", style="telepathic"), item="grappling_line"),
    ], fallbacks={"use_item": [
        "I hold up the {item}. The Keth-Vari tilts its head, and the answer arrives in my skull: keep it, small one. Your hands need it more than mine.",
        "The Keth-Vari looks at the {item}, then at me. Something like a laugh hums at the back of my head. Not that.",
    ]})

enclosure_monitors = obj("enclosure_monitors", "Enclosure Monitors",
    "Small screens above each enclosure showing specimen data.",
    119, 207, 86, 329, color="#1a2a3a", label="Monitors",
    interactions=[
        I("look", M("Alien script, but tally marks are tally marks: some of these creatures have been here for decades. Its cage's screen has three times as many notes as the rest.")),
        I("hand", M("Little pictures flick past: a heart, a scale, a bared tooth. Beside the nearest cage, a mouth and an open hand. It talks, and it's tame. Or it fooled them.")),
    ], look_range=160)

nav_act1_feeding_station_to_act1_morgue = obj("nav_act1_feeding_station_to_act1_morgue", "Left Passage",
    "A dark passage on the left side of the feeding station, leading deeper into the ship.",
    0, 60, 120, 580, color="rgba(70, 130, 180, 0.25)", label="Morgue",
    interactions=[
        I("move", [
            M("Cold air, and in it a busy clicking, like someone sorting cutlery. Something's in the morgue. I'll come back when they've finished laying the table."),
            SF("door_warned_morgue"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), NF("door_warned_morgue")]),
        I("look", M("A passage at the far end. A faint chemical smell drifts out.")),
        I("move", [
            VIEW("act1_morgue", at={"x": 743, "y": 719, "facing": "down"}),
            SF("morgue_visited"),
            M("I duck through the low passage. Colder air, stronger chemicals."),
        ]),
        I("hand", M("The membrane door quivers under my palm like wet tissue. It would part if I just walked through.")),
        I("talk", M("Cold, sterile air rolls out of the doorway. Chemicals, and something older under them.")),
    ])

nav_act1_feeding_station_to_act1_containment_corridor = obj("nav_act1_feeding_station_to_act1_containment_corridor", "Corridor Entrance",
    "A passage leading back to the containment corridor.",
    280, 652, 473, 68, color="rgba(70, 130, 180, 0.25)", label="Corridor",
    interactions=[
        I("look", M("A dark passage on the far left leads back to the Containment Corridor. Its orange light bleeds through.")),
        I("move", [
            IF([F("corridor_visited"), NF("cat_petted")], [SHOW("black_cat"), SF("cat_seen")]),
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 583, "y": 421, "facing": "down"}),
            M("I head back toward the Containment Corridor."),
        ]),
        I("hand", M("I duck under an arch of fused bone and chitin, back toward the main corridor.")),
        I("talk", M("The corridor echoes back, wet and hollow.")),
    ])

nav_act1_feeding_station_to_act1_specimen_archive = obj("nav_act1_feeding_station_to_act1_specimen_archive", "Right Passage",
    "A sealed doorway on the right wall of the feeding station, leading to the Specimen Archive.",
    743, 237, 89, 200, color="rgba(70, 130, 180, 0.25)", label="Archive",
    interactions=[
        I("move", [
            M("The crystal hum in there has a new note in it: legs, tapping on stone. I let the door stay shut."),
            SF("door_warned_archive"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), NF("door_warned_archive")]),
        I("look", M("A heavy door on the right wall. Through its viewport: rows of specimen containers and data crystals.")),
        I("move", [
            VIEW("act1_specimen_archive", at={"x": 434, "y": 593, "facing": "left"}),
            M("I push through into cold, dry air and a soft crystal hum."),
        ]),
        I("hand", M("The door slides smoothly, the only well-maintained thing I've seen aboard.")),
        I("talk", M("Faint crystal harmonics drift through the door, just at the edge of hearing.")),
    ])

# Drawn by scripts/build_cage_scratches.py, on the floor of the Keth-Vari's own cage (the nearest one, where it paced).
prisoner_cage_scratches = obj("prisoner_cage_scratches", "Scratches in the Empty Cage",
    "Fresh scratches on the floor of the open cage.",
    246, 462, 80, 50, visible=False,
    visual={"color": "rgba(200, 180, 120, 0.15)", "label": "Scratches", "animation": "glimmer"},
    sprite=sprite_file("sprites/cage_scratches.png", scale=1, filter=LIT_BY_ITSELF, fade_in=0.8),
    interactions=[
        I("look", M("Frantic gouges round and round the cage floor, long-fingered. Years of pacing, written into the floor."), when=[ALL(NF("promised_freedom"), NF("prisoner_fed"))]),
        I("hand", M("Grooves worn smooth in the middle. It wasn't writing to anyone."), when=[ALL(NF("promised_freedom"), NF("prisoner_fed"))]),
        I("look", M("Fresh gouges in the cage floor: a long winding line through a grid of little squares, three squares crossed out hard. The ducts. The Keth-Vari kept its promise."), when=[F("promised_freedom"), NF("vent_route_known")]),
        I("look", M("Fresh gouges in the cage floor: a long winding line through a grid of little squares, three squares crossed out hard. The ducts. The Keth-Vari paid me back."), when=[F("prisoner_fed"), NF("vent_route_known")]),
        I("look", M("The scratched route. It's copied onto my map now."), when=[ANY(F("promised_freedom"), F("prisoner_fed")), F("vent_route_known")]),
        I("hand", [
            M("I copy every turn onto my map, and cross out the three squares it crossed out. Now I know the way through the ducts."),
            SF("vent_route_known"),
            SCORE("vent_route_known", 3),
            ANIM("prisoner_cage_scratches"),
            SOUND("discovery"),
        ], when=[ANY(F("promised_freedom"), F("prisoner_fed")), NF("vent_route_known")]),
        I("hand", M("I've already copied the route."), when=[
            ANY(F("promised_freedom"), F("prisoner_fed")),
            F("vent_route_known"),
        ]),
        I("talk", M("\"Thank you,\" I tell the empty cage. Somewhere above, something long-limbed is moving fast.")),
    ], look_range=130)

VIEWS = [act1_feeding_station]
OBJECTS = [
    IDLE("feeding_tube", "Ceiling tube"),
    nutrient_dispenser,
    feeding_troughs,
    energy_barrier_enclosures,
    caged_prisoner,
    enclosure_monitors,
    nav_act1_feeding_station_to_act1_morgue,
    nav_act1_feeding_station_to_act1_containment_corridor,
    nav_act1_feeding_station_to_act1_specimen_archive,
    prisoner_cage_scratches,
]
