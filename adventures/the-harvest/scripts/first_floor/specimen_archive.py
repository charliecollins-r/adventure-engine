"""Specimen Archive: The crystal reader, the misplaced log, the hologram, and the benches to hide behind.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *
from .stasis_hold import TALLY, TALLY_TALK, TALLY_WRONG, ASK_TALLY, TALLY_FILTER, TALLY_CHIRP

# ── the view act1_specimen_archive ──────────────────────────────────────────────────────────────────────────────────────
SPECIMEN_ARCHIVE_LIGHTS = {
    "lights": [
        light(0.12, 0.4, 0.25, [140, 80, 200], 0.35, 0.25, 0.3, 0),
        light(0.88, 0.4, 0.25, [120, 60, 180], 0.4, 0.2, 0.25, 1.5),
        light(0.5, 0.3, 0.25, [60, 200, 180], 0.5, 0.3, 0.22, 0.8),
    ],
}

act1_specimen_archive = {
    "id": "act1_specimen_archive",
    "name": "Specimen Archive",
    "objects": [
        "crystal_rack",
        "personal_log_crystal",
        "reading_device",
        "holographic_display",
        "right_crystal_wall",
        "archive_benches",
        "tally_archive",
        "nav_act1_specimen_archive_to_act1_feeding_station",
        "alarm_hunter_specimen_archive",
    ],
    "background_key": "act1_specimen_archive",
    "background_file": "backgrounds/act1_specimen_archive.webp",
    "sprite_filter": "brightness(0.82) saturate(0.7)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF); saturate 0.7: at 0.85 he read warm in the cool room (sprite-light lint)
    "hints": [
        H("The Choir's records of every species they've taken are in here, and the crystals and the reading device are worth a Look.",
          nudge="A library, if libraries kept people instead of books.", nudge_voice=VO("sa_nudge_library")),
        H("When the drone comes, I drop behind the stone benches.", when=[F("curator_glimpsed"), NF("alarm_hunters_out")],
          nudge="If the drone comes through here, those benches look solid."),
        H("One data crystal is out of place, a personal log perhaps, and the reading device could read it.", when=[NHAS("data_crystal_personal_log")],
          nudge="One of those crystals isn't filed like the rest.", nudge_voice=VO("sa_nudge_crystal")),
        H("I put the data crystal into the reading device to decrypt it.", when=[HAS("data_crystal_personal_log"), NF("archive_accessed")],
          nudge="A crystal, and a machine with a slot the right size."),
        H("The hologram over the archive is worth a Look now: every world they've marked in red.", when=[F("archive_accessed"), NF("convergence_history_known")],
          nudge="The display's showing something now. A map, of sorts."),
        H("I've seen how many worlds they've eaten. The archive has told me enough.", when=[F("archive_accessed"), F("convergence_history_known")]),
        H("The drone is coming: behind the stone benches (Hand on them), now.", when=[NEAR("hunter_patrol")]),
    ],
    "character": {"x": 430, "y": 590, "facing": "left", "sprite_set": "idle"},
    "ambient_lighting": SPECIMEN_ARCHIVE_LIGHTS,
    "ambient_audio": "audio/ambient_archive.mp3",
    "walk_area": {**FLOOR("act1_specimen_archive"),   # traced from its floor mask (scripts/build_floor_masks.py)
                  "depth_scale": {"far_y": 527, "far": 0.95, "near_y": 631, "near": 1.1}},   # he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside the furniture)
    "lighting_variants": deck_lighting(SPECIMEN_ARCHIVE_LIGHTS, alarm=False),
    # the data crystals glint in their racks (on the painting's own lit crystals), and a few motes ride up the
    # hologram's beam over the reading device (behind him; still under reduced motion)
    "particles": [
        {"kind": "twinkle", "region": [[0, 20], [300, 20], [300, 360], [0, 360]], "anchor": "bright", "threshold": 170,
         "count": 7, "period": [3, 7], "size": [1.2, 2.2], "color": [215, 205, 255], "opacity": 0.7},
        {"kind": "twinkle", "region": [[775, 20], [960, 20], [960, 340], [775, 340]], "anchor": "bright", "threshold": 170,
         "count": 5, "period": [3, 7], "size": [1.2, 2.2], "color": [215, 205, 255], "opacity": 0.7},
        {"kind": "drift", "region": [[492, 250], [548, 250], [560, 400], [480, 400]], "count": 6, "angle": -90,
         "spread": 10, "speed": 7, "sway": 2, "size": [1, 2], "period": [5, 9], "color": [170, 240, 255], "opacity": 0.3},
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

crystal_rack = obj("crystal_rack", "Data Crystal Archive",
    "Floor-to-ceiling racks of glowing data crystals, each one a species' complete record.",
    0, 0, 318, 503, color="#3a4a5a", label="Crystals",
    interactions=[
        I("look", M("Thousands of crystals, some ancient and faded, some bright and new. Each one an entire species, catalogued and filed.", voice=VO("sa_rack_look"))),
        I("hand", M("I slot a random crystal into the reader. A six-legged, furry, clever-eyed species, a lush green world, and the red symbol: consumed. I put it back.")),
        I("talk", M("\"A library of the dead,\" I whisper.")),
        I("move", M("It's fused to the wall. Whole worlds in it, and not one I could carry home.")),
    ])

personal_log_crystal = obj("personal_log_crystal", "Misplaced Data Crystal",
    "A crystal unlike the others: personal records, not specimen data.",
    103, 346, 26, 68, visual={"color": "#5a6a7a", "label": "Crystal", "animation": "glimmer"},
    sprite=sprite_file("sprites/personal_log_crystal.png", columns=4, frame_rate=2, scale=0.8, filter=LIT_BY_ITSELF),
    interactions=[
        I("look", M("Smaller than the rest, a different hue, misfiled among the specimens. Its pulse is more complex. Personal data: a Choir officer's private log, maybe.", voice=VO("sa_log_look"))),
        I("hand", [
            M("I pocket it. Alien script and maths I can't read yet, but it looks like part of a translation key. Find more fragments and I might read Choir writing.", voice=VO("sa_log_take")),
            ADD("data_crystal_personal_log"),
            HIDE("personal_log_crystal"),
            SF("data_crystal_taken"),
            SOUND("discovery"),
            SF("cipher_fragment_1_found"),
        ], when=[NHAS("data_crystal_personal_log")]),
        I("talk", M("\"Someone was here before me.\" The crystal pulses faintly, as if eager to talk.")),
        I("move", M("It's small enough to carry, if I can get it out of its slot.")),
    ], look_range=140)

reading_device = obj("reading_device", "Crystal Reading Device",
    "A pedestal reader for data crystals that projects them as holograms.",
    458, 394, 141, 183, color="#4a5a6a", label="Reader",
    interactions=[
        I("look", M("A crystal reader on an ornate pedestal. Slot a crystal in and it projects the contents above. Efficient and deeply impersonal.")),
        I("use_item", [
            M("I slot in the personal log. Dense alien text fills the air, threaded with star maps and sketches. Buried in it, partial translation keys. I'd need more fragments to finish the cipher, but it's a start.", voice=VO("sa_reader_log")),
            SF("archive_accessed"),
            SCORE("archive_accessed", 2),
        ], when=[HAS("data_crystal_personal_log")], item="data_crystal_personal_log"),
        I("hand", M("Alien text stirs under my palm, a line or two, then nothing. It needs a crystal.")),
        I("talk", M("\"Find a crystal that fits and I might learn something.\" The empty slot seems to agree.")),
        I("move", M("Cabled into the floor with cords thicker than my arm. Not coming with me.")),
        I("use_item", M("The reader's reservoir already sloshes with something clearer. I'm keeping the sleep-water: the Keth-Vari said I'd need it deeper in."), when=[F("purge_warned")], item="stasis_fluid_vial"),
        I("use_item", M("There's a reservoir in the pedestal, already full of something clearer. I'll hang on to the jar. It took me long enough to fill."), item="stasis_fluid_vial"),
        I("use_item", [
            M("I slot in my tag. Up come my vitals, a small primate from the third planet of a yellow star, and the same ring of seven marks as the lab's schedule, six of them dark. Whatever they do to me, they do to Earth on the same day. Dana's down there. One mark left.", journal=True),
            SOUND("discovery"),
            SF("specimen_classification_known"),
            SCORE("specimen_classification_known", 2),
        ], when=[HAS("specimen_tag")], item="specimen_tag"),
    ])

holographic_display = obj("holographic_display", "Holographic Planet Display",
    "Holograms of catalogued worlds drift above the archive, most marked in red.",
    521, 335, 383, 511, visual={"color": "#2a1a3a", "label": "Holograms", "animation": "pulse"},
    sprite=sprite_file("sprites/holographic_planets.png", columns=4, frame_rate=2, scale=0.4, filter=LIT_BY_ITSELF),
    interactions=[
        I("look", [
            M("Planets drift overhead: lush worlds, ice worlds, gas giants with inhabited moons. Nearly all marked with the red consumption symbol. Not dozens. Thousands, going back billions of years.", voice=VO("sa_holo_look")),
            SOUND("discovery"),
            SF("convergence_history_known"),
            SCORE("convergence_history_known", 1),
            ANIM("holographic_display"),
        ]),
        I("talk", M("\"Some kind of catalogue,\" I say. Glyphs scroll in answer to my voice. I can't read any of them.")),
        I("move", M("I reach for a planet. My hand goes straight through, and its light lies across my glove like frost.")),
        I("hand", [
            M("I flick the hologram. A thousand red-marked worlds spin past like a slot machine and click to a stop on a small blue one. I don't like that at all."),
            SF("hologram_spun"),
            SCORE("hologram_spun", 1),
        ]),
        I("use_item", M("I hold my tag up to the hologram. It spins, clicks, and stops on the small blue one again. It knows where I'm from."), item="specimen_tag"),
    ])

right_crystal_wall = obj("right_crystal_wall", "Dark Crystal Rack",
    "The right wall holds darker crystals, almost black.",
    763, 0, 197, 481, color="#2a1a3a", label="Dark Crystals",
    interactions=[
        I("look", M("Almost black, with violet cores, and labelled differently. Personal logs, mission reports? Not specimen data, anyway.")),
        I("hand", M("Unlike the left rack, these are locked in. The Choir wanted these kept safe.")),
    ])

archive_benches = obj("archive_benches", "Stone Benches",
    "Two worn benches flanking the central pedestal.",
    650, 496, 68, 97, walk_to=(420, 585, "right"), color="#3a3a4a", label="Benches", hiding_spot=True,
    interactions=[
        I("hand", [M("I drop flat behind the benches, cheek to the cold floor. Don't breathe."), START_HIDING], when=[
            NEAR("hunter_patrol"),
        ]),
        I("look", M("Two seats worn smooth. The Choir sat here to admire the worlds they'd stripped. A chapel to their own appetite.")),
        I("hand", M("A bench grown out of the floor, shaped for something with more legs than me. Front-row seat to the end of worlds.")),
    ])

# Tally, the second one (stasis_hold.py has the helpers): filing at the foot of the crystal rack once he has seen
# the lab (lab_visited is set as he walks in there, so it never pops in while he is here). Its flags gate nothing.
TALLY_ARCHIVE_AT = (262, 528)   # its feet, at the back edge of the floor under the rack: he walks in front of it
TALLY_ARCHIVE_CHOICES = [
    ASK_TALLY("Are you the one from the hold?", TALLY("All cataloguers are Tally. It saves time at roll call. That one counts pods. I count worlds. Worlds are easier. They hold still.")),
    ASK_TALLY("How many worlds?", [SF("tally_worlds_counted"), *TALLY("Four thousand and ninety-six. Yours will be four thousand and ninety-seven. I have already cut its crystal. It is blank. It is very nice.")]),
    ASK_TALLY("Lost something?", [*TALLY("One crystal. Misfiled, then missing. I have checked the floor eleven times."),
                                  M("My pocket feels very heavy all of a sudden.")], when=[F("data_crystal_taken")]),
    TALLY_WRONG("I make it four thousand and ninety-eight.", "tally_archive", *TALLY_ARCHIVE_AT, "archive",
                "Recounting. Four thousand and ninety-four, ninety-five, ninety-six, ninety-se. Se. Se.",
                "Six. Ninety-six. You are not good at numbers, specimen. That is why you are in the catalogue and I am not.",
                when=[F("tally_worlds_counted")]),
]

tally_archive = obj("tally_archive", "Cataloguer",
    "A cataloguer parked at the foot of the crystal rack, its jars bubbling.",
    *TALLY_ARCHIVE_AT, 75, 124, walk_to=(300, 560, "left"), visible_when=[F("lab_visited")],
    shadow={"offset_x": 0, "offset_y": 3, "opacity": 0.8, "width": 84, "height": 18},
    sprite=sprite_file("sprites/cataloguer_robot.png", columns=4, frame_rate=2, scale=0.22, filter="saturate(0.4) hue-rotate(-30deg) brightness(0.8)"),
    interactions=[
        I("look", M("Tally, or a Tally, parked at the foot of the rack with its jars bubbling. It has the look of something guarding the shelves."), when=[F("tally_named")]),
        I("look", M("Another cataloguer, or the one from the hold on a day out, parked at the foot of the crystal rack with its jars bubbling.")),
        I("talk", TALLY_TALK("archive", "tally_archive", *TALLY_ARCHIVE_AT, TALLY_ARCHIVE_CHOICES,
                             met=["Specimen four hundred and twelve. Still not in your pod. Well done. Nobody manages that."])),
        I("hand", [M("I tap one of its jars."), *TALLY("One tap. Noted.")]),
        I("move", [M("I lean on it. It's heavier than it looks and doesn't budge."), *TALLY("One shove. Noted.")]),
        I("use_item", [M("I show it the crystal, then put it straight back in my pocket."),
                       *TALLY("Misfiled crystal: found. Misfiled crystal: gone again. That was the worst second of my life.")],
          item="data_crystal_personal_log"),
        I("use_item", [M("I hold up my tag."), *TALLY("Four hundred and twelve. Yes. You keep showing me that.")], item="specimen_tag"),
    ], fallbacks={"use_item": [
        "I hold up the {item}. The cataloguer says \"One,\" and goes back to its crystals.",
        "The cataloguer counts the {item}. One. It doesn't ask what it's for.",
    ]})

nav_act1_specimen_archive_to_act1_feeding_station = obj("nav_act1_specimen_archive_to_act1_feeding_station", "Back to Feeding Station",
    "A passage leading back to the Feeding Station.",
    280, 640, 440, 80, color="rgba(70, 130, 180, 0.25)", label="Exit",
    interactions=[
        I("look", M("The heavy door back to the Feeding Station.")),
        I("move", [
            VIEW("act1_feeding_station", at={"x": 712, "y": 669, "facing": "left"}),
            SF("feeding_station_visited"),
            M("I push back through into the warm, humid feeding station."),
        ]),
        I("hand", M("The passage walls are polished smooth by countless things passing through.")),
        I("talk", M("A low rhythmic pulsing comes from beyond the passage, like a heartbeat.")),
    ])

alarm_hunter_specimen_archive = obj("alarm_hunter_specimen_archive", "Hunter Drone",
    "A hunter drone, answering the alarm.",
    250, 625, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("It hangs among the crystal racks, turning shelf by shelf. Looking for one more to file.")),
    ])

VIEWS = [act1_specimen_archive]
OBJECTS = [
    crystal_rack,
    personal_log_crystal,
    reading_device,
    holographic_display,
    right_crystal_wall,
    archive_benches,
    tally_archive,
    nav_act1_specimen_archive_to_act1_feeding_station,
    alarm_hunter_specimen_archive,
]
