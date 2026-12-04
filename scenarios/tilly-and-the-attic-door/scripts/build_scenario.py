#!/usr/bin/env python3
"""Writes Tilly and the Attic Door's scenario.json. This script is the source of truth: edit it, never the JSON.

Run from the repo root:  python3 scenarios/tilly-and-the-attic-door/scripts/build_scenario.py
                         (or name another output path: ... build_scenario.py /tmp/scenario.json)
then:                    python3 scenarios/tilly-and-the-attic-door/scripts/make.py check

The game in one breath: Tilly is shut in Grandpa's attic. She takes the magnet off the toy shelf and the yo-yo off
Pepper the rocking horse's ear, ties them into a magnet on a string, fishes the star key out of the floor crack,
opens the star chest with it, finds Grandpa's balloon drawing inside (red, yellow, blue, green) and presses those
colours on the round door's lock. No deaths; the raisin in the crack is a gag.

Structure (each object is declared once, with its lines, sounds, poses and walk spot):
  1. helpers          advkit (tools/advkit/scenario.py) plus a few thin local variants, named below
  2. the attic        the six things to click, then the art layered over the painting (state sprites and poses)
  3. the toy chest    its close-up: the drawing, the teddy, the boat
  4. items            inventory, the one combination, the colour lock
  5. the views        hints, lights, the floor
  6. the scenario     metadata (the Community card), setting, Tilly's sprite sheets, the spoken opening, events

Art numbers (frame sizes, scales, anchors) are what scripts/build_sprites.py, build_paint_edits.py and
build_chest_lift.py print. Voice clips are audio/voice/<name>.mp3, recorded in Aspyn (ElevenLabs).

A few local helpers (SAY, PTS, FLAG, NOFLAG, ANIM_OFF) are thin wrappers over the schema: flag conditions with no
`value` mean "true", and set_animation's `value` "" stops a hotspot's glimmer.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
from advkit.scenario import (  # noqa: E402
    M, SF, SS, ADD, REM, SHOW, HIDE, VIEW, DELAY, IF, WIN, SOUND, START_HIDING, play_pose,
    F, ST, HAS, NHAS, INV, ANY, ALL, combo, sprite, write_json,
)
from advkit import scenario as kit  # noqa: E402
from advkit import voice as voicekit  # noqa: E402


def H(text, when=None, nudge=None, voice=None, nudge_voice=None):
    """advkit's hint, plus voice= / nudge_voice=: her recorded clip of the text / the nudge (ViewHint.voice,
    nudge_voice), played when the hint shows, so a child who can't read hears it."""
    d = kit.H(text, when, nudge)
    if voice:
        d["voice"] = voice
    if nudge_voice:
        d["nudge_voice"] = nudge_voice
    return d

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "scenario.json")
# The ride's and the chair's talking mouths (sprite.talk_overlay): the patch size and anchors build_sprites.py measured
with open(os.path.join(HERE, "talk_overlays.json")) as _f:
    MOUTHS = json.load(_f)
# Biscuit's walk-out: three sheets drawn where each step happens, shown one after another (build_poses_r2.py)
with open(os.path.join(HERE, "biscuit_trot.json")) as _f:
    TROT = json.load(_f)


# ── 1. helpers ───────────────────────────────────────────────────────────────────────────────────────────────────
def V(name):
    """A recorded line: audio/voice/<name>.mp3."""
    return f"audio/voice/{name}.mp3"

def SAY(text, voice=None, lock=False):
    """A line Tilly says. voice= the clip name; lock=True keeps clicks off the picture while it plays (a line the
    player must hear: the opening, the ride, the tug, the catch). Every line is centred at the bottom (the owner)."""
    d = M(text, voice=V(voice)) if voice else M(text)
    if lock:
        d["lock_input"] = True
    return d

def PTS(score_id, points):
    """add_score (once per id), written points-first as the file always has."""
    return {"type": "add_score", "points": points, "id": score_id}

def ANIM_OFF(obj_id):
    """Stop a hotspot's glimmer once it has done its job."""
    return {"type": "set_animation", "object": obj_id, "value": ""}

def GLIMMER(obj_id):
    return {"type": "set_animation", "object": obj_id, "value": "glimmer"}

def FLAG(flag):
    """flag_is with no value (the engine reads it as "true")."""
    return {"type": "flag_is", "flag": flag}

def NOFLAG(flag):
    """flag_not with no value (the engine reads it as "true")."""
    return {"type": "flag_not", "flag": flag}

def on(verb, then, when=None, item=None):
    """One interaction. Unlike advkit's I(), an interaction with no conditions has no `when` at all. The engine runs
    the FIRST interaction whose conditions hold, so each object lists its specific answers before its fallback."""
    d = {"verb": verb}
    if item:
        d["item"] = item
    if when:
        d["when"] = list(when)
    d["then"] = list(then) if isinstance(then, (list, tuple)) else [then]
    return d

def use(item_id, then, when=None):
    """Using an inventory item on the object (`item` is the ITEM id)."""
    return on("use_item", then, when, item=item_id)

def thing(id, name, desc, x, y, w, h, color, label, interactions, state="default", walk_to=None, glimmer=False):
    """A clickable hotspot in a painted room: top-left corner x, y and size w, h in the 960x720 space. color and
    label draw the box if the painting is missing. glimmer=True makes it sparkle until a set_animation stops it."""
    d = kit.obj(id, name, desc, x, y, w, h, interactions, state=state, color=color, label=label, walk_to=walk_to)
    if glimmer:
        d["visual"]["animation"] = "glimmer"
    return d

def prop(id, name, x, y, spr, visible=True, desc=None, **extra):
    """Art layered over the painting: a pass-through sprite anchored at its BOTTOM-CENTRE x, y. It has no
    interactions; the hotspot under it answers the clicks. extra: layer="floor", shadow={...}."""
    d = {"id": id, "name": name, "description": desc or f"{name}.",
         "position": {"x": x, "y": y}, "size": {"width": 10, "height": 10},
         "visual": {"color": "transparent", "label": ""}, "sprite": spr,
         "initial_state": "default", "initially_visible": visible}
    d.update(extra)
    return d

def art(file, w, h, columns=1, fps=0, scale=0.6977, **kw):
    """A pass-through sprite block. 0.6977 is the painting's scale (1376 px wide drawn at 960)."""
    return sprite(f"sprites/{file}.png", w, h, columns, 1, fps, scale, pass_through=True, **kw)

def hold_pose(pose_id, seconds, *also):
    """Show a pose sprite in Tilly's place for `seconds`, then bring her back (the play_pose effect). `also` are
    extra objects shown with the pose and hidden after it (the empty floor under the rocking horse)."""
    return [play_pose(pose_id, seconds, also=also)]

# Conditions used everywhere
DOOR_LOCKED = ST("round_door", "locked")
OPEN_LOCK = {"type": "open_widget", "widget": "color_lock"}

def OPEN_LOCK_AFTER(seconds):
    """Open the colour lock once her line is said (if nobody has solved it meanwhile)."""
    return DELAY(seconds, [IF([DOOR_LOCKED], [OPEN_LOCK])])


# ── 2. the attic ─────────────────────────────────────────────────────────────────────────────────────────────────
# Walking out through the open door: she turns her back to us and walks into the doorway (her walk_away set, from
# behind), shrinking with depth, then she is out of sight. The rim's lower arc (door_rim_front, build_door_rim.py) is
# drawn in front of her from the moment her feet cross it. Biscuit wakes with a "mrrp", stands, hops off her pouf and
# trots after her (biscuit_trot_a/b/c, build_poses_r2.py), fading past the rim; then the cocoa ending.
TROT_SEGS = [f"biscuit_trot_{c}" for c in "abc"]
WIN_CARD = WIN("Hooray, Tilly!", "Cocoa time! Down the twisty stairs I go, with Biscuit right behind me. Grandpa says "
               "I'm the best puzzle-solver in the whole family!", voice=V("win_1"),
               image="closeups/win_cocoa.webp")   # the owner's painting (build_win_cocoa.py)
WALK_OUT = [
    {"type": "traverse", "path": [[400, 532], [398, 500], [394, 474], [392, 446]], "seconds": 1.8,
     "sprite_set": "walk_away"},
    SF("walking_out"), SOUND("audio/sfx/mrrp.mp3"),
    HIDE("biscuit_loaf"),                              # the trot's first frame is her loaf, in the same place
    # her three sheets one after another while Tilly stays drawn (play_pose, hide_player off); the last one is held
    # until the win card, which comes 0.3 s after the trot ends
    play_pose(steps=[(TROT_SEGS[i], round((TROT["segments"][i + 1]["start"] if i + 1 < len(TROT["segments"])
                                          else TROT["seconds"] + 0.3) - seg["start"], 3))
                     for i, seg in enumerate(TROT["segments"])],
              hide_player=False, then=[WIN_CARD]),
    DELAY(0.4, [SOUND("audio/sfx/paw_pats.mp3")]),        # Biscuit's paws, under the trot
    DELAY(1.5, [SHOW("door_rim_front"), SOUND("audio/sfx/stair_creak.mp3")]),   # her feet above the rim's bottom
                                                           # (y 462: 70 of the route's 86 px), onto the old stairs
    DELAY(1.8, [START_HIDING, PTS("home", 2)]),
]

round_door = thing(
    "round_door", "Round Door", "A little round wooden door with four rows of colored buttons.",
    316, 262, 200, 215, "rgba(100, 150, 255, 0.2)", "Door", state="locked", walk_to=(400, 532), interactions=[
        # Look, Move and Talk on the locked door all end at the colour lock, after her line
        on("look", [SAY("Grandpa's puzzle lock! Eight round buttons. I have to press four of them in the right order.",
                        "round_door_1"), OPEN_LOCK_AFTER(3.0)], [DOOR_LOCKED]),
        on("look", SAY("The door is open! I can smell the cocoa from here.", "round_door_2")),
        on("hand", OPEN_LOCK, [DOOR_LOCKED]),
        on("hand", WALK_OUT),
        on("move", WALK_OUT, [ST("round_door", "unlocked")]),
        {**on("move", [SAY("I push and push. The door just giggles... no, that was me.", "round_door_3"),
                       OPEN_LOCK_AFTER(2.6)]),
         "when": [DOOR_LOCKED]},                                  # (its `when` is written after `then`)
        on("talk", [SAY("\"Grandpa! Is there a clue?\" \"Every good puzzle has a treasure chest, Tilly!\" he calls back."),
                    OPEN_LOCK_AFTER(4.5)], [DOOR_LOCKED]),
        on("talk", SAY("\"Thank you, door!\" It creaks. I think that means you're welcome.")),
        use("little_key", SAY("The door has buttons, not a keyhole. This key has a star, like the toy chest.")),
        use("magnet_on_string", SAY("The magnet slides off the brass knob. And the door has buttons, not a keyhole!")),
        # the drawing held up to the lock: the lock shows it as its reference picture
        use("grandpas_drawing", [SAY("I hold Grandpa's drawing up next to the buttons. Now I can copy the colors!"),
                                 SF("drawing_held_up"), OPEN_LOCK], [DOOR_LOCKED]),
    ])

toy_shelf = thing(
    "toy_shelf", "Toy Shelf", "A shelf full of toys, with a red magnet on the end.",
    34, 145, 214, 140, "rgba(220, 80, 60, 0.3)", "Shelf", state="has_magnet", glimmer=True, interactions=[
        on("look", SAY("Toy soldiers, a spinning top, and a red horseshoe magnet. Magnets pick up metal things!"),
           [ST("toy_shelf", "has_magnet")]),
        on("look", SAY("Toy soldiers and a spinning top. The soldiers are guarding nothing. Good job, soldiers.")),
        on("hand", [SAY("I take the magnet. It tries to grab my hair clip!", "toy_shelf_1"), ADD("magnet"),
                    SS("toy_shelf", "empty"), ANIM_OFF("toy_shelf"), HIDE("magnet_on_shelf"), PTS("magnet", 2)],
           [ST("toy_shelf", "has_magnet")]),
        on("hand", [SAY("I spin the top. Wheee! Okay, back to work.", "toy_shelf_2"), SOUND("audio/sfx/top_spin.mp3")]),
        on("talk", SAY("\"At ease, soldiers.\" They look very relieved.")),
        use("yoyo", SAY("My yo-yo can't pick up the magnet... but I can! I'll just take it."),
            [ST("toy_shelf", "has_magnet")]),
    ])

rocking_horse = thing(
    "rocking_horse", "Rocking Horse", "A dappled wooden rocking horse. A yo-yo hangs from its ear.",
    520, 290, 220, 232, "rgba(230, 200, 150, 0.3)", "Horse", state="has_yoyo", glimmer=True, interactions=[
        on("look", SAY("Pepper, the rocking horse! My yo-yo is hanging off her ear. It has a super long string.",
                       "rocking_horse_1"), [ST("rocking_horse", "has_yoyo")]),
        on("look", SAY("Pepper, the rocking horse. She's the fastest horse that never goes anywhere.")),
        on("hand", [SAY("I unhook my yo-yo from Pepper's ear. Sorry, Pepper.", "rocking_horse_2"), ADD("yoyo"),
                    SS("rocking_horse", "no_yoyo"), ANIM_OFF("rocking_horse"), HIDE("yoyo_on_horse"), PTS("yoyo", 2)],
           [ST("rocking_horse", "has_yoyo")]),
        # once the yo-yo is off, Hand is a ride: the painted Pepper is swapped for the rocking tilly_ride sprite
        on("hand", [SAY("Giddy-up, Pepper! Creak, creak, creak... We're galloping all the way to the moon!", "ride_1",
                        lock=True),
                    SOUND("audio/sfx/rocker_creak.mp3"),
                    play_pose("tilly_ride", 6.2, also=["pepper_gone"])]),
        on("talk", SAY("\"Good girl, Pepper.\" She nods. Well, she rocks. Same thing.", "rocking_horse_3")),
        use("magnet", SAY("Pepper isn't metal, silly magnet. But my yo-yo up on her ear has a really long string!"),
            [ST("rocking_horse", "has_yoyo")]),
        use("yoyo", SAY("I could hang my yo-yo back on Pepper's ear... but I think I need it.")),
        use("little_key", SAY("Pepper doesn't have a keyhole. She has a saddle and a very nice tail.")),
        use("magnet_on_string", SAY("I dangle my fishing rod in front of Pepper. She's a horse, not a fish!")),
        use("grandpas_drawing", SAY("Pepper looks at the balloons. Pepper is a horse. Pepper can't read.")),
    ])

floor_crack = thing(
    "floor_crack", "Crack in the Floor", "A gap between two floorboards. Something shiny is down there.",
    330, 560, 130, 158, "rgba(255, 220, 100, 0.35)", "Crack", state="key_inside", walk_to=(470, 627), glimmer=True,
    interactions=[
        on("look", [SAY("Something shiny is down in the crack. A little key! It's metal. Too deep for my fingers, "
                        "though.", "floor_crack_1"), SF("crack_seen")], [ST("floor_crack", "key_inside")]),
        on("look", SAY("Just a crack now. And a few very old, very wrinkly raisins. Hmm...")),
        on("hand", [SAY("My fingers are too big! I need something long to reach that key with.", "floor_crack_2"),
                    SF("crack_seen")], [ST("floor_crack", "key_inside")]),
        # the raisin gag (the kids' game has no deaths): a plop, then the sad trombone
        # (the recorded words, raisin_1: the sad trombone lands after "a very old raisin")
        # she kneels at the crack, fishes it out and holds it up in disgust (tilly_raisin, 7 steps at 2 fps)
        on("hand", [SAY("Ooh, a raisin! Finders keepers... crunch. ...Uh-oh. That was a very old raisin.", "raisin_1",
                        lock=True),
                    *hold_pose("tilly_raisin", 7.0), SF("raisin_eaten"),
                    DELAY(6.4, [SOUND("audio/wah_wah.mp3")])], [NOFLAG("raisin_eaten")]),
        # the gag plays in full once; after that a quick no-thank-you
        on("hand", SAY("No more raisins for me. Yuck!")),
        on("talk", SAY("\"Hello down there!\" ...Hello down there, says the echo.", "floor_crack_3")),
        # fishing: she kneels (tilly_fish, 21 steps at 3 fps); the key comes up at "CLINK!" (4.7 s), when the glint
        # goes out, and reaches her items when the line ends
        use("magnet_on_string", [
            SAY("I lower the magnet down the crack... wiggle, wiggle... CLINK! I caught a little brass key!",
                "floor_crack_4", lock=True),
            # queued straight after the catch line, so it can't drift into a later scene
            SAY("Biscuit gives a sleepy \"mrrp!\" Even SHE is impressed!"),
            play_pose("tilly_fish", 7.2, then=[DELAY(0.6, [SOUND("audio/sfx/mrrp.mp3")])]),
            SS("floor_crack", "empty"), ANIM_OFF("floor_crack"), REM("magnet_on_string"), PTS("key", 3),
            # the key reaches her items at the CLINK, so the items and the hint never wait on the end of the line
            DELAY(4.7, [HIDE("key_glint"), SOUND("audio/sfx/clink.mp3"), ADD("little_key"),
                        DELAY(0.25, [SOUND("audio/sfx/sparkle.mp3")])]),
        ], [ST("floor_crack", "key_inside")]),
        use("magnet_on_string", SAY("I fish again. I catch the raisin. I put the raisin back.", "floor_crack_5")),
        # a first try at the crack with the magnet or the yo-yo lets her have the fishing-rod idea (event combine_idea)
        use("magnet", [SAY("The magnet can't reach. If only it was on a long string...", "floor_crack_6"),
                       SF("magnet_tried_crack")]),
        use("yoyo", [SAY("The string goes down, but the key won't hold on to string. I need something that grabs "
                         "metal."), SF("yoyo_tried_crack")]),
        use("grandpas_drawing", SAY("If I drop Grandpa's drawing down there, the raisins will get it. Nope!")),
    ])

toy_chest = thing(
    "toy_chest", "Toy Chest", "A blue toy chest painted with stars. Its lock has a star on it.",
    46, 378, 236, 195, "rgba(80, 120, 220, 0.3)", "Chest", state="locked", walk_to=(275, 566), interactions=[
        on("look", SAY("Grandpa's toy chest, with stars painted all over. The lock has a little star on it. It's "
                       "locked.", "toy_chest_1"), [ST("toy_chest", "locked")]),
        on("look", VIEW("chest_closeup")),
        # locked: she tugs at the lid (tilly_tug, held at the lid's right end)
        on("hand", [SAY("I tug the lid. Locked! I need a key. Maybe one with a star on it?", "toy_chest_2", lock=True),
                    SOUND("audio/sfx/chest_rattle.mp3"), *hold_pose("tilly_tug", 6.2)],
           [ST("toy_chest", "locked")]),
        on("hand", VIEW("chest_closeup")),
        on("talk", SAY("\"Open sesame!\" Hmm. That only works in stories.")),
        # the key: the lid pops open in a puff of light (chest_lift, 3 frames), then the open chest stays; it
        # glimmers until the drawing is seen
        use("little_key", [
            SAY("Star key, star lock. Click! The lid pops open.", "toy_chest_3"),
            SS("toy_chest", "open"), REM("little_key"),
            # her hands on the lid as the key turns (the tug pose, briefly), then the lid pops
            *hold_pose("tilly_tug", 1.0),
            DELAY(0.8, [SOUND("audio/chest_open.mp3"), DELAY(0.3, [SOUND("audio/sfx/sparkle.mp3")]),
                        SHOW("chest_lift"), DELAY(0.85, [SHOW("chest_open"), HIDE("chest_lift")])]),
            GLIMMER("toy_chest"), PTS("chest", 2),
            DELAY(3.2, [VIEW("chest_closeup")]),
        ], [ST("toy_chest", "locked")]),
        use("magnet_on_string", SAY("The magnet sticks to the lock. Sticking isn't the same as opening.")),
        use("magnet", SAY("Clack! The magnet sticks to the star lock. It holds on tight... but the lock stays shut."),
            [ST("toy_chest", "locked")]),
        use("yoyo", SAY("My yo-yo can't open a lock. It can only go up and down.")),
        use("grandpas_drawing", SAY("Back in the lid? No way! I need it for the door.")),
    ])

biscuit_cat = thing(
    "biscuit_cat", "Biscuit the Cat", "Biscuit's squashy cushion, with Biscuit curled up on top.",
    818, 560, 82, 104, "rgba(240, 160, 60, 0.3)", "Biscuit", interactions=[
        on("look", SAY("Biscuit, curled up like a loaf of bread on her cushion. She won hide-and-seek... then she took "
                       "a nap.", "biscuit_cat_1")),
        on("hand", [SAY("I scratch Biscuit behind the ears. Purrrrrrr. She sounds like a tiny motorboat.",
                        "biscuit_cat_2"), DELAY(1.4, [SOUND("audio/sfx/purr.mp3")])]),
        on("talk", SAY("\"Biscuit, do you know the code?\" She yawns a big pink yawn. That's a no.", "biscuit_cat_3")),
        use("yoyo", SAY("I dangle the yo-yo in front of Biscuit. A paw bats it twice, then she goes back to her nap. "
                        "Busy cat.")),
        use("magnet_on_string", SAY("Biscuit's pink nose sniffs the magnet. Not a fish. She's not impressed.")),
        use("magnet", SAY("Biscuit sniffs the magnet. It doesn't stick to cats. Good!")),
        use("little_key", SAY("\"Is this your key, Biscuit?\" She sniffs it and closes her eyes. Not hers.")),
        use("grandpas_drawing", SAY("I show Biscuit the balloons. She likes the red one best. Probably.")),
    ])

round_window = thing(
    "round_window", "Round Window", "A round window with rain running down it.",
    758, 58, 150, 190, "rgba(180, 210, 255, 0.25)", "Window", interactions=[
        on("look", SAY("Raindrops are racing down the glass. The left one is winning!", "round_window_1")),
        on("hand", SAY("It's stuck shut. Good. It's very wet out there.")),
        on("talk", SAY("\"Rain, rain, go away.\" It doesn't listen either.")),
        use("little_key", SAY("The window has no keyhole. And I don't want to go out in the rain!")),
        use("grandpas_drawing", SAY("Rainy-day balloons! If I opened the window they'd float right away.")),
    ])

armchair = thing(
    "armchair", "Grandpa's Armchair", "A squashy green armchair with a knitted blanket.",
    740, 245, 218, 300, "rgba(90, 160, 90, 0.3)", "Armchair", walk_to=(732, 598), interactions=[
        on("look", SAY("Grandpa's reading chair. It smells like peppermints and old books.")),
        on("move", SAY("I could sit in it... but the door is the way out!")),
        # climb up (tilly_climb, 0.75 s), sit and talk (tilly_sit, her mouth follows the line), climb down
        on("hand", [
            # (the recorded words, armchair_1: trimmed after "floor!"; the full take is in audio/voice/source/)
            SAY("I climb into Grandpa's big chair. My feet don't even reach the floor!", "armchair_1", lock=True),
            DELAY(0.6, [SOUND("audio/sfx/cushion.mp3")]),
            play_pose(steps=[("tilly_climb", 0.75), ("tilly_sit", 5.4), ("tilly_climb_down", 0.8)]),
        ]),
        on("talk", SAY("\"Hi, chair.\" It's too comfy to answer.")),
        use("little_key", SAY("No keyhole in Grandpa's chair. Just cookie crumbs.")),
        use("grandpas_drawing", SAY("Grandpa will want to see this! But first, his door.")),
    ])

# Big painted things that aren't puzzles still answer (round 6): the hanging lantern and the little wall lamp.
lantern = thing(
    "lantern", "Hanging Lantern", "An old oil lantern hanging from the rafters.",
    370, 22, 76, 150, "rgba(255, 200, 100, 0.25)", "Lantern", interactions=[
        on("look", SAY("Grandpa's old lantern. It makes the whole attic glow like honey.")),
        on("hand", SAY("It's way up high. Grandpa says lanterns are for looking at, not for touching.")),
        on("talk", SAY("\"Thank you for the light, lantern.\" It flickers. I think that's a yes.")),
    ])

wall_lamp = thing(
    "wall_lamp", "Little Brass Lamp", "A shiny little brass lamp on the wall.",
    454, 122, 56, 74, "rgba(255, 220, 130, 0.25)", "Lamp", interactions=[
        on("look", SAY("A shiny little brass lamp. It's already on, so the attic stays cosy.")),
        on("hand", SAY("I can't reach it. It's up on the wall, keeping watch.")),
        on("talk", SAY("\"Hi, little lamp.\" It just keeps glowing.")),
    ])

# The art over the attic painting. The painting has no magnet, yo-yo, key glint or open door: each is a sprite here,
# hidden when its moment passes (build_paint_edits.py cuts them from the owner's Gemini edits).
attic_art = [
    prop("window_rain", "Rain on the window", 834, 253, desc="Raindrops racing down the glass.",
         spr=art("window_rain", 140, 140, 8, 8, scale=1)),
    prop("yoyo_on_horse", "The yo-yo on Pepper's ear", 561.6, 447.2, spr=art("yoyo_on_horse", 52, 126)),
    prop("door_open", "The round door, open", 422.1, 478.1, visible=False,
         spr=art("door_open", 308, 225, fade_in=1.2), layer="floor"),   # under Tilly as she walks into the doorway
    prop("door_rim_front", "The round door's brass rim, in front of Tilly as she steps through", 422.1, 478.1,
         visible=False, spr=art("door_rim_front", 308, 225), layer="front"),
    prop("magnet_on_shelf", "The magnet on the shelf", 215.6, 274.7, spr=art("magnet_on_shelf", 66, 62)),
    prop("key_glint", "The key glinting in the crack", 388.6, 668.4, spr=art("key_glint", 34, 47), layer="floor"),
    prop("chest_open", "The toy chest, open", 150.7, 478.1, visible=False, spr=art("chest_open", 310, 196)),
    prop("chest_lift", "The toy chest lid popping open", 150.7, 478.1, visible=False,
         spr=art("chest_lift", 310, 196, 3, 6, loop=False)),   # pops open in a puff of light (no fade: no ghosting)
    prop("pepper_gone", "The empty spot where Pepper stands", 631.0, 543.8, visible=False,
         spr=art("pepper_gone", 347, 295), layer="floor"),
    # Tilly's poses (build_sprites.py): each is drawn where it happens, in her place while she hides
    prop("tilly_ride", "Tilly riding Pepper", 631.0, 600.0, visible=False,
         spr=art("tilly_ride", 467, 415, 12, 6, talk_overlay=MOUTHS["tilly_ride"])),
    prop("biscuit_loaf", "Biscuit, lying on her cushion", 858, 660, spr=art("biscuit_loaf", 318, 320, 20, 2, scale=0.22),
         shadow={"width": 70, "height": 10, "opacity": 0.5, "color": "rgba(45,25,30,0.8)", "offset_y": -3}),
    prop("tilly_sit", "Tilly sitting in the armchair", 812, 510, visible=False,
         spr=art("tilly_sit", 366, 592, 11, 2, scale=0.215, talk_overlay=MOUTHS["tilly_sit"])),
    prop("tilly_tug", "Tilly tugging at the chest", 256, 559, visible=False,
         spr=art("tilly_tug", 340, 561, 18, 3, scale=0.231)),
    prop("tilly_fish", "Tilly fishing in the crack", 432, 627, visible=False,
         spr=art("tilly_fish", 295, 499, 21, 3, scale=0.29)),
    prop("tilly_raisin", "Tilly fishing the raisin out of the crack", 413.9, 576.7, visible=False,
         spr=art("tilly_raisin", 386, 332, 7, 2, scale=0.29, loop=False)),
    *[prop(TROT_SEGS[i], "Biscuit trotting after Tilly", *seg["position"], visible=False,
           spr=art(TROT_SEGS[i], seg["frame_width"], seg["frame_height"], seg["columns"], TROT["fps"],
                   scale=TROT["scale"], loop=False)) for i, seg in enumerate(TROT["segments"])],
    prop("tilly_climb", "Tilly climbing into the armchair", 783.0, 598.6, visible=False,
         spr=art("tilly_climb", 519, 703, 4, 5, scale=0.274, loop=False)),
    prop("tilly_climb_down", "Tilly climbing down from the armchair", 783.0, 598.6, visible=False,
         spr=art("tilly_climb_down", 519, 703, 4, 5, scale=0.274, loop=False)),
]


# ── 3. the toy chest close-up ────────────────────────────────────────────────────────────────────────────────────
# Seeing the drawing (Look, Hand or Talk) sets drawing_seen and stops both glimmers. The colours are then on screen,
# so make.py prove's goal flag:drawing_seen=true shows a player can find the code (not only guess it).
SEEN_DRAWING = [SF("drawing_seen"), ANIM_OFF("balloon_drawing"), ANIM_OFF("toy_chest")]

balloon_drawing = thing(
    "balloon_drawing", "Grandpa's Drawing", "A crayon drawing of four balloons tied to a little round door.",
    326, 122, 326, 292, "rgba(255, 255, 220, 0.35)", "Drawing", glimmer=True, interactions=[
        # a clue to notice, not the answer: the line points at the balloons, the picture shows the colours
        on("look", SAY("Just stars on the lid now. Grandpa's drawing is in my Items!", "drawing_lid_look"), [HAS("grandpas_drawing")]),
        on("talk", SAY("\"Thank you, Grandpa!\" The lid has only stars on it now.", "drawing_lid_talk"), [HAS("grandpas_drawing")]),
        on("look", [SAY("Grandpa drew our round door with four balloons floating over it, all in a row. Like the "
                        "buttons on his lock!", "drawing_code"), *SEEN_DRAWING, PTS("drawing", 2)]),
        on("hand", SAY("I've already got Grandpa's drawing with me. It's in my Items!", "drawing_have"), [HAS("grandpas_drawing")]),
        # one smart click lands here, so the pickup carries the clue too; the empty lid (build_lid_lining.py) shows
        on("hand", [SAY("I unpin Grandpa's drawing. Four balloons in a row, just like the buttons on his lock! I'll "
                        "take it with me.", "drawing_unpin"),
                    ADD("grandpas_drawing"), SHOW("lid_lining"), *SEEN_DRAWING, PTS("drawing", 2)]),
        on("talk", [SAY("I count the balloons out loud. One, two, three, four! Four balloons, four buttons!",
                        "balloon_drawing_2"), *SEEN_DRAWING]),
    ])

teddy_bear = thing(
    "teddy_bear", "Teddy Bear", "A patched-up teddy bear with one button eye.",
    78, 258, 250, 370, "rgba(180, 120, 70, 0.3)", "Teddy", interactions=[
        on("look", SAY("Mr. Buttons! He was Grandpa's teddy when Grandpa was little. That's VERY old.", "teddy_look")),
        on("hand", [SAY("I give Mr. Buttons a big hug. Squeak! His tummy squeaks. I'll bring him a cookie later.", "teddy_hug"),
                    DELAY(0.3, [SOUND("audio/sfx/squeak.mp3")])]),
        on("talk", SAY("He whispered something! ...No, that was Biscuit snoring.", "teddy_whisper"), [FLAG("teddy_said_night")]),
        on("talk", [SAY("\"Night night, Mr. Buttons.\"", "teddy_bear_1"), SF("teddy_said_night")]),
    ])

toy_boat = thing(
    "toy_boat", "Toy Boat", "A little wooden sailboat with a striped sail.",
    704, 220, 186, 300, "rgba(220, 220, 255, 0.3)", "Boat", interactions=[
        on("look", SAY("A little sailboat. Its sail has red and white stripes, like a candy cane.", "boat_look")),
        on("hand", SAY("I sail it across the chest. Whoosh! It lands safely on a sock.", "boat_hand")),
        on("talk", SAY("\"Ahoy, captain!\" The captain is a sock. The sock says nothing.", "boat_talk")),
    ])

# The order of the objects list is the order of the file (hotspots, then close-up things, then the art).
# the chest lid with the drawing gone (build_lid_lining.py): its numbers are the ones that script prints
lid_lining = prop("lid_lining", "The chest lid, its drawing taken", 492.0, 445.3, visible=False,
                  spr=sprite("sprites/lid_lining.png", 544, 358, 1, 1, 0, 0.7031, pass_through=True))

objects = [round_door, toy_shelf, rocking_horse, floor_crack, toy_chest, biscuit_cat, round_window, armchair,
           lantern, wall_lamp, balloon_drawing, teddy_bear, toy_boat, *attic_art, lid_lining]


# ── 4. items, the combination, the colour lock ───────────────────────────────────────────────────────────────────
def pocket(id, name, desc, icon, look):
    """An inventory item: a built-in icon as a fallback, its art in items/<id>.png, and a Look line."""
    return {"id": id, "name": name, "description": desc, "icon": icon,
            "examine": [on("look", look)], "icon_file": f"items/{id}.png"}

BACK_NOTE = ("I turn the drawing over. There's writing on the back! \"For my best puzzle-solver. The cocoa's warm. "
             "Love, Grandpa.\" ...He knew I'd do it!")
# the note read at the door, for a player who never turned the drawing over (Grandpa has the last word)
BACK_NOTE_READ = {**M("Hey, there's writing on the back of Grandpa's drawing! \"For my best puzzle-solver. The cocoa's "
                      "warm. Love, Grandpa.\""), "journal": True}
items = [
    pocket("magnet", "Horseshoe Magnet", "A red horseshoe magnet. It sticks to metal things!", "gear",
           SAY("A red magnet shaped like a horseshoe. It grabbed a spoon at breakfast once.")),
    pocket("yoyo", "Yo-Yo", "A wooden yo-yo with a long string.", "rope",
           SAY("My yo-yo! The string is really, really long.", "yoyo_1")),
    pocket("magnet_on_string", "Magnet on a String",
           "The magnet tied to the yo-yo string. A fishing rod for metal things!", "rope",
           SAY("A magnet fishing rod. I am a genius. A small, cocoa-wanting genius.", "magnet_on_string_1")),
    pocket("little_key", "Little Brass Key", "A tiny brass key with a star on it.", "key",
           SAY("A tiny key with a star on it. The toy chest has a star on its lock too!", "little_key_1")),
    # the drawing (added later, so its keys sit in another order): Look shows it big
    {"id": "grandpas_drawing", "name": "Grandpa's Drawing", "icon": "scroll",
     "description": "Four crayon balloons over a little round door.", "icon_file": "items/grandpas_drawing.png",
     # the first Look shows it big; the next turns it over: Grandpa's note on the back (pinned in the journal)
     "examine": [on("look", [{"type": "show_closeup", "image": "closeups/grandpas_drawing.webp"},
                             {**M(BACK_NOTE), "journal": True}, SF("drawing_turned")], [FLAG("drawing_looked")]),
                 on("look", [{"type": "show_closeup", "image": "closeups/grandpas_drawing.webp"},
                             SAY("Grandpa's drawing. Four balloons over our round door, from left to right. Ooh, there's writing on the back!"),
                             SF("drawing_looked")])]},
]

combinations = [
    {**combo("magnet", "yoyo", "magnet_on_string",
             "I tie the magnet to the end of the yo-yo string. Double knot. Now it's a fishing rod!",
             voice=V("combine_1")),
     "then": [PTS("rod", 3)]},
]

def key(colour, hex_colour, note=None):
    """A colour button on the lock; each colour plays its own note (two yellows and two blues share one)."""
    return {"value": colour, "label": colour, "color": hex_colour,
            "sound": f"audio/sfx/boop_{(note or colour).lower()}.mp3"}

color_lock = {
    "id": "color_lock",
    "widget_type": "keypad",
    "presentation": "overlay",
    "config": {
        "title": "Puzzle lock",
        "prompt": "Eight round buttons, and the twins are the same color. Press four colors in the right order.",
        # the painted panel's 8 buttons in its 6 colours (the twin blues are a shade apart, like the yellows:
        # a sky blue and a royal blue read as two different colours)
        "keys": [key("Red", "#d8474a"), key("Orange", "#ec7f45"), key("Yellow", "#f5c842"),
                 key("Yellow", "#f2d05a"), key("Green", "#6cbd5c"), key("Blue", "#4a90dc"),
                 key("Blue", "#4384d4"), key("Purple", "#a46ab2")],
        "solution": ["Red", "Yellow", "Blue", "Green"],
        "fail_text": ["Boop!", "Boop! Boop!"],
        "columns": 2,
        "look": "wood",
        "fail_sound": "audio/sfx/boop_wrong.mp3",
        # with the drawing in her items, the lock shows it above the keys once she has had one go from memory (or
        # held the drawing up to the door), so the first try is hers: "which balloon came first?"
        "reference": {"image": "items/grandpas_drawing.png",
                      "when": [HAS("grandpas_drawing"), ANY(FLAG("lock_tried"), FLAG("drawing_held_up"))]},
    },
    "on_solve": [
        SOUND("audio/door_creak.mp3"), SS("round_door", "unlocked"), SHOW("door_open"),
        SAY("Red, yellow, blue, green... DING! The little round door swings open. I did it!", "door_solved"),
        # Grandpa has the last word: a player who never turned his drawing over hears his note now (held, so the
        # walk-out can't cut it)
        IF([NOFLAG("drawing_turned")], [{**BACK_NOTE_READ, "lock_input": True}, SF("drawing_turned")]),
        DELAY(0.2, [SOUND("audio/sfx/door_chime.mp3")]),
        DELAY(9.6, [IF([NOFLAG("walking_out")], [SAY("Left to right, just like reading! Grandpa's going to be so proud.")])]),
        PTS("door", 4),
    ],
    # a miss after seeing the drawing turns on the hint that names the colours; the first miss gets a word from her
    # (the second is on_max_fail's), and from then on the lock shows the drawing
    "on_fail": [IF([FLAG("drawing_seen")], [SF("lock_missed")]),
                IF([NOFLAG("lock_tried")],
                   [IF([FLAG("drawing_seen")],
                       [SAY("Hmm... I'll go one balloon at a time, starting on the left!")],
                       [SAY("Hmm. I don't know the colors yet. Grandpa hid a clue somewhere!")]),
                    SF("lock_tried")])],
    "max_attempts": 2,
    # two misses never lock: she points back up the puzzle chain, wherever the player is in it
    "on_max_fail": [IF([FLAG("drawing_seen")],
                       [SAY("Let me look at Grandpa's drawing again. The balloons go from left to right!")],
                       [IF([ST("toy_chest", "open")],
                           [SAY("Guessing is tricky. The toy chest is open now... maybe there's something inside!")],
                           [SAY("Guessing is tricky. The star chest is locked... maybe the shiny thing in the crack "
                                "is its key!")])])],
}


# ── 5. the views ─────────────────────────────────────────────────────────────────────────────────────────────────
# Hints: getHint() returns the LAST one whose conditions hold, so they run from general to specific.
KEY_INSIDE = ST("floor_crack", "key_inside")

def light(x, y, radius, color, pulse_speed, pulse_amount, alpha, phase):
    return {"x": x, "y": y, "radius": radius, "color": color, "pulse_speed": pulse_speed,
            "pulse_amount": pulse_amount, "alpha": alpha, "phase": phase}

LANTERN = light(0.43, 0.16, 0.3, [255, 190, 90], 1.6, 0.18, 0.32, 0)
LAMP = light(0.5, 0.21, 0.12, [255, 210, 120], 0.7, 0.1, 0.22, 1.1)
WINDOW = light(0.87, 0.22, 0.2, [120, 160, 255], 0.35, 0.25, 0.22, 2.0)
KEY_GLINT = light(0.4, 0.9, 0.05, [255, 220, 110], 1.2, 0.6, 0.35, 0.4)

# Hints a pre-reader can hear: where one of her recorded lines says the same thing, the hint IS that line, with its
# clip (no new recording). The words must match the clip exactly.
THINK = "He hid clues all over the attic. Okay, Tilly. Think!"                                          # intro_3
SHINY = "Something shiny is down in the crack. A little key! It's metal. Too deep for my fingers, though."  # floor_crack_1
FINGERS = "My fingers are too big! I need something long to reach that key with."                       # floor_crack_2
REACH = "The magnet can't reach. If only it was on a long string..."                                    # floor_crack_6
STAR_KEY = "A tiny key with a star on it. The toy chest has a star on its lock too!"                     # little_key_1
DREW = ("Grandpa drew our round door with four balloons floating over it, all in a row. Like the buttons on his "
        "lock!")                                                                                       # drawing_code
COCOA = "The door is open! I can smell the cocoa from here."                                            # round_door_2
PEPPER = "Pepper, the rocking horse! My yo-yo is hanging off her ear. It has a super long string."       # rocking_horse_1
# recorded for the hints and lock in round 6 (scripts/voice_takes.json)
SPARKLE = "Something is sparkling down in that crack in the floor... I should look!"                    # hint_sparkle
COLOURS = "Red... yellow... blue... green! I press the door's buttons in that order."                   # hint_colours
LOOK_AGAIN = "Let me look at Grandpa's drawing again. The balloons go from left to right!"              # lock_look_again
MISSED = "Wait! There was a drawing in the chest lid. I should look at it!"                             # drawing_missed

attic = {
    "id": "attic",
    "name": "Grandpa's Attic",
    "background_key": "attic",
    "objects": ["round_door", "toy_shelf", "rocking_horse", "floor_crack", "toy_chest", "biscuit_cat", "round_window",
                "armchair", "window_rain", "yoyo_on_horse", "door_open", "magnet_on_shelf", "key_glint", "chest_open",
                "chest_lift", "pepper_gone", "tilly_ride", "biscuit_loaf", "tilly_sit", "tilly_tug", "tilly_fish",
                "tilly_climb", "tilly_climb_down", "tilly_raisin", "biscuit_trot_a", "biscuit_trot_b", "biscuit_trot_c",
                "door_rim_front", "lantern", "wall_lamp"],
    # A ladder: each state's first ask is a nudge, the next one the answer (nudge=). The crack comes first: until
    # she has looked at it (crack_seen) the ? points there, not at the magnet and the yo-yo.
    # Every first press points at something concrete, and almost every answer is spoken: a child who can't read
    # leans on the ? button. Lines with a clip get it from audio/voice/voices.json (attach() below) or V(...).
    "hints": [
        H(THINK, voice=V("intro_3")),                                    # (only when nothing below fits)
        H(SHINY, [KEY_INSIDE, NHAS("magnet_on_string"), NOFLAG("crack_seen")], voice=V("floor_crack_1"),
          nudge=SPARKLE),
        # one hint per missing tool (the yo-yo's answer is her voiced Look at Pepper)
        H("The red magnet on the shelf! Magnets pick up metal things... like little keys!",
          [KEY_INSIDE, FLAG("crack_seen"), ST("toy_shelf", "has_magnet")],
          nudge=FINGERS, nudge_voice=V("floor_crack_2")),
        H(PEPPER, [KEY_INSIDE, FLAG("crack_seen"), ST("rocking_horse", "has_yoyo")], voice=V("rocking_horse_1"),
          nudge=FINGERS, nudge_voice=V("floor_crack_2")),
        H("I click my magnet in my Items, then my yo-yo. I can tie them together!",
          [HAS("magnet"), HAS("yoyo")],
          nudge=REACH, nudge_voice=V("floor_crack_6")),
        H("I click my fishing rod, then the crack. Time to go fishing!",
          [HAS("magnet_on_string"), KEY_INSIDE], nudge=SHINY, nudge_voice=V("floor_crack_1")),
        H("A little key with a star! I'll click it, then click the toy chest. It has a star too.", [HAS("little_key")],
          nudge=STAR_KEY, nudge_voice=V("little_key_1")),
        H("Here it comes... the magnet is pulling something up!",
          [ST("floor_crack", "empty"), NHAS("little_key"), ST("toy_chest", "locked")]),
        H(MISSED, [ST("toy_chest", "open"), NOFLAG("drawing_seen")],
          nudge="The chest is open! I wonder what Grandpa put inside."),
        H(COLOURS, [FLAG("drawing_seen"), DOOR_LOCKED], nudge=DREW, nudge_voice=V("drawing_code")),
        H(COLOURS, [FLAG("lock_missed"), DOOR_LOCKED], nudge=LOOK_AGAIN),
        H("The door is open! I click it to go down for cocoa.", [ST("round_door", "unlocked")],
          nudge=COCOA, nudge_voice=V("round_door_2")),
    ],
    "background_file": "backgrounds/attic.webp",
    # lantern, lamp, the rainy window, and the key's glint in the crack (which goes out once she has the key)
    "ambient_lighting": {"flicker": True, "lights": [LANTERN, LAMP, WINDOW, KEY_GLINT]},
    "character": {"x": 488, "y": 640, "facing": "down", "sprite_set": "idle"},
    # open floor only, with the crack cut out as a notch (318-462); she shrinks toward the door (depth)
    "walk_area": {
        "floor": [[22, 610], [255, 578], [264, 524], [518, 520], [525, 550], [739, 550], [746, 584], [739, 712],
                  [462, 712], [462, 552], [318, 552], [318, 712], [22, 712]],
        "depth_scale": {"far_y": 440, "far": 0.64, "near_y": 712, "near": 1},
    },
    "lighting_variants": [
        {"when": [ST("floor_crack", "empty")], "lighting": {"flicker": True, "lights": [LANTERN, LAMP, WINDOW]}},
    ],
}

chest_closeup = {
    "id": "chest_closeup",
    "name": "Inside the Toy Chest",
    "background_key": "chest_closeup",
    "back_label": "Attic",
    "objects": ["balloon_drawing", "teddy_bear", "toy_boat", "lid_lining"],
    "hints": [
        H("I should look at Grandpa's drawing. I can take it with me, too!",
          nudge=DREW, nudge_voice=V("drawing_code")),
        H(COLOURS, [F("drawing_seen")], nudge=LOOK_AGAIN),
    ],
    "background_file": "backgrounds/chest_closeup.webp",
    "on_enter": [SF("chest_visited")],   # for the drawing_missed event below
}


# The card's build-script count, counted, not typed: every Python line under scripts/ (rounded to the hundred)
def _script_lines():
    n = 0
    for d, _, fs in os.walk(HERE):
        for f in fs:
            if f.endswith(".py"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    n += sum(1 for _ in fh)
    return round(n, -2)

SCRIPT_LINES = _script_lines()

# ── 6. the scenario ──────────────────────────────────────────────────────────────────────────────────────────────
metadata = {
    "id": "tilly-and-the-attic-door",
    "title": "Tilly and the Attic Door",
    "description": "Grandpa has turned the little round attic door into a puzzle, and the first cup of cocoa goes to "
                   "whoever opens it. Can you help Tilly find his clues?",
    "tagline": "Grandpa's cocoa is ready, but the attic door is one of his puzzles.",
    "author": "builder",
    "difficulty": "easy",
    "estimated_minutes": 10,
    "tags": ["escape", "family", "kids", "cozy"],
    "version": "1.0",
    # the Community card: keep these honest (the build-script line count is counted above, at build time)
    "made_by": "an AI agent",
    "rooms": 1,
    "made_note": "An AI agent built the playable game from one sentence in about two minutes. Tilly was our first "
                 "test, so a person helped polish it: feedback on poses and timing, and the Gemini pictures. "
                 "Everything else, including the build scripts, was written by agents. Her voice used under 10,000 "
                 "ElevenLabs credits, about one free month's allowance, recorded on a paid plan for the licence.",
    "cover": "covers/cover.webp",
    # human time: an estimate from the git history (24 pictures delivered over about 4 sittings, ~5 min each, plus
    # about 8 feedback rounds); the voice credits are the ones logged per batch in CLAUDE.md (~4,200)
    "made_stats": [
        {"n": "1", "label": "prompt to a playable game"},
        {"n": "~2 min", "label": "for the agent to build it"},
        {"n": "~2–4 h", "label": "of a person's time, est. (pictures and feedback)"},
        {"n": "24", "label": "free Gemini pictures, made by a person"},
        {"n": "<10k", "label": "ElevenLabs credits for her voice (about a free month's worth)"},
        {"n": "0", "label": f"of ~{SCRIPT_LINES:,} build-script lines written by a person"},
    ],
    "play_time": "5–15 min",
    "difficulty_rating": 2,
    "credits": "Voice by ElevenLabs (elevenlabs.io), recorded on a paid plan for the licence. Music: Nursery Rhyme by PMBROWNE "
               "(freesound.org/s/221674), CC BY 4.0. Applause: SW_DHBP_Applause_3 by jppi_Stu (freesound.org/s/33564), CC BY 4.0. "
               "Footsteps: Rug Doll Footsteps by IENBA (freesound.org/s/757485), "
               "CC0.",
    "made_prompt": "A one-room escape room made for a kid to solve. Sierra-style background, easy difficulty, just a "
                   "couple of items and a couple of puzzles.",
    # the visual editor refuses to save into a generated scenario (the next build would wipe the edit)
    "generated_by": "scripts/build_scenario.py",
    # poses checked by eye in the game (tools/preview-hotspots.mjs --pose): the validator's size/anchor check accepts them
    "lint": {"pose_fit": {
        "tilly_raisin": "kneels over the crack: shorter than standing, anchored on the crack's edge where she leans",
        "tilly_fish": "kneels at the crack; the floor is cut away under it, so her walk_to stands 38 units to its right",
        "tilly_climb": "climbs onto the armchair: the frame holds her reach up the seat, anchored at the chair, off the floor",
        "tilly_climb_down": "the climb in reverse, on the armchair",
    }},
}

setting = {
    "initial_view": "attic",
    "ambient_text": "Rain pitter-patters on the roof. Somewhere downstairs, a kettle whistles.",
    "room_style": {"background_color": "#2a1f2e", "wall_color": "#6b4a36", "floor_color": "#8a5a3a"},
    "sounds": {"item_pickup": "audio/pickup.mp3", "combine": "audio/combine.mp3", "win": "audio/win_applause.mp3",
               "score": "audio/score.mp3"},
    "ambient_audio": "audio/attic_rain.mp3",
    # her own catch-all lines, so no click falls through to the engine's generic ones
    "fallbacks": {
        "hand": ["I wiggle the {object}. Nothing happens.", "I poke the {object}. Boop. Nothing.",
                 "Hmm. The {object} doesn't do anything when I touch it."],
        "talk": ["\"Hello, {object}!\" It doesn't say anything back.", "I tell the {object} a secret. It keeps it.",
                 "The {object} is a very good listener. A very quiet one."],
        "move": ["I can't go in there, silly!", "That's not a door. The door is the round one!"],
        "use_item": ["Hmm. My {item} doesn't do anything there.", "I try my {item}. Nope! That's not what it's for.",
                     "Silly me. My {item} isn't for that."],
        "empty": {   # clicks on nothing
            "look": ["Nothing special there. Just attic. And some dust bunnies.", "Nothing there. Just the rain going pitter-patter.",
                     "I look and look. Nope, nothing."],
            "hand": ["I wave at nothing. Hi, nothing!", "My hand finds only air.", "Nothing there to grab."],
            "talk": ["\"Hello?\" The attic is quiet. Just the rain.", "\"Anybody there?\" Only Biscuit, and she's busy."],
            "use_item": ["There's nothing there to use it on.", "I need to use it ON something!"],
        },
        "self": {    # clicks on Tilly
            "look": ["That's me! Tilly. I have very good pigtails.", "That's me. Freckles and all."],
            "hand": ["I give myself a big hug.", "I tickle myself. Hee hee!"],
            "talk": ["\"Hi, Tilly!\" Hi, me!", "I tell myself a joke. I laugh. It was a good one."],
            "use_item": ["I don't need that on me. I need it on something!"],
        },
    },
    "max_score": 20,
    "score_format": "{score} of {max} stars!",
    "item_tip": "Ooh, my Items are on the right edge! I click one, then click something in the room to try it.",
    "subtitle_scale": 1.2,   # a little bigger for beginner readers (round 6)
    "subtitle_style": "soft",   # outlined words over the room, no dark box (owner: the band covered her); bigger for beginner readers
    "music": "audio/music_nursery_rhyme.mp3",
    "music_volume": 0.2,   # owner: lower, under her voice
    # owner: the nursery rhyme waits until she has fished the key out of the crack (the game's turn), not from the start
    "music_when": [{"type": "any_of", "conditions": [{"type": "has_item", "item": "little_key"},
                                                      {"type": "flag_is", "flag": "chest_visited"}]}],
    "wake": {"hold_seconds": 0.2, "fade_seconds": 3.5},   # owner: the attic fades in slowly out of black (3-4 s)
    "simple_verbs": True,
    "verb_nudge": False,
}

TILLY = {"frame_width": 307, "frame_height": 545, "scale": 0.293}
character = {
    "sprite_sets": {
        "idle": {"file": "sprites/tilly_idle.png", "columns": 16, "rows": 1, "frame_rate": 2, "directions": ["down"],
                 **TILLY, "talk": "talk"},
        "walk": {"file": "sprites/tilly_walk.png", "columns": 5, "rows": 1, "frame_rate": 7, "directions": ["right"],
                 "frame_width": 223, "frame_height": 411, "scale": 0.39},
        # from behind, walking away (the walk-out through the round door)
        "walk_away": {"file": "sprites/tilly_walk_away.png", "columns": 6, "rows": 1, "frame_rate": 7,
                      "directions": ["up"], "frame_width": 215, "frame_height": 403, "scale": 0.39},
        "talk": {"file": "sprites/tilly_talk.png", "columns": 4, "rows": 1, "frame_rate": 0, "directions": ["down"],
                 **TILLY},   # four mouths (closed, oo, oh, ah) that follow her voice
    },
    **TILLY,
    "shadow": {"width": 52, "height": 11, "color": "rgba(45,25,30,0.75)", "opacity": 0.85, "offset_y": -4},
    "walk_speed": 140,
    "lip_sync": "always",
    "footsteps": {"sounds": [f"audio/steps/rug_step_{i}.mp3" for i in range(1, 7)], "volume": 0.35},
}

# The opening is the room itself: her three intro lines, voiced, chained one after another. The first two hold clicks
# (the premise must be heard); the third plays while she can already click.
phases = [{
    "id": "attic",
    "name": "In the attic",
    # a timed line waits until the line being said has finished, so each follows the last with a short beat (0.5 s)
    # and nothing is timed to a clip's length
    "on_enter": [DELAY(3.0, [   # her first line as the attic finishes fading in (wake fade 3.5 s)
        SAY("I'm Tilly, and this is Grandpa's attic. It's the best room in the whole house.", "intro_1", lock=True),
        DELAY(0.5, [
            SAY("Grandpa turned the attic door into a puzzle! He says if I can open it, the first cocoa is mine.",
                "intro_2", lock=True),
            DELAY(0.5, [SAY("He hid clues all over the attic. Okay, Tilly. Think!", "intro_3")]),   # unlocked: play starts
        ]),
    ])],
}]

IDEA = "Ooh! What if I tie my magnet to my yo-yo?"
events = [{
    "id": "combine_idea",
    "description": "She holds the magnet and the yo-yo for the first time: the idea, said once",
    # the idea is the child's first: it comes after trying BOTH at the crack (each fails its own way), or after
    # 45 s of holding both (combine_idea_late), never straight after the second pickup
    "trigger": ALL(HAS("magnet"), HAS("yoyo"), FLAG("magnet_tried_crack"), FLAG("yoyo_tried_crack"), NOFLAG("idea_said")),
    "effects": [SF("idea_said"), DELAY(4.4, [IF([HAS("magnet"), HAS("yoyo")], [SAY(IDEA)])])],   # after her crack line
}, {
    "id": "combine_idea_late",
    "description": "She has held the magnet and the yo-yo for 45 s without trying them together",
    "trigger": ALL(HAS("magnet"), HAS("yoyo")),
    "effects": [DELAY(45, [IF([HAS("magnet"), HAS("yoyo"), NOFLAG("idea_said")], [SF("idea_said"), SAY(IDEA)])])],
}, {
    "id": "drawing_missed",
    "description": "She leaves the open chest's close-up without looking at the drawing",
    "trigger": ALL(INV("attic"), ST("toy_chest", "open"), NOFLAG("drawing_seen"), FLAG("chest_visited")),
    "effects": [SAY("Wait! There was a drawing in the chest lid. I should look at it!")],
}]

scenario = {
    "schema_version": "1.0",
    "metadata": metadata,
    "setting": setting,
    "views": [attic, chest_closeup],
    "flags": {"drawing_seen": "false", "lock_missed": "false", "chest_visited": "false",
              "teddy_said_night": "false", "walking_out": "false", "crack_seen": "false", "lock_tried": "false",
              "drawing_held_up": "false", "magnet_tried_crack": "false", "yoyo_tried_crack": "false", "idea_said": "false",
              "raisin_eaten": "false",
              "drawing_turned": "false", "drawing_looked": "false"},
    "items": items,
    "combinations": combinations,
    "objects": objects,
    "puzzle_widgets": [color_lock],
    "character": character,
    "phases": phases,
    "events": events,
}


# ── checks, then write ───────────────────────────────────────────────────────────────────────────────────────────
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

_total = sum(_scores(scenario, {}).values())
assert setting["max_score"] == _total, f"max_score {setting['max_score']} != the points on offer, {_total}"
_ids = [o["id"] for o in objects]
assert sorted(_ids) == sorted(attic["objects"] + chest_closeup["objects"]), "an object is missing from its view"

# Lines recorded after their text was written are attached by exact text (tools/advkit/voice.py): a line that is
# reworded simply goes silent until it is re-recorded. audio/voice/voices.json is written by `make.py audio`.
with open(os.path.join(os.path.dirname(HERE), "audio", "voice", "voices.json"), encoding="utf-8") as _f:
    _VOICES = {t: c for t, c in json.load(_f).items()}
voicekit.attach(scenario, _VOICES, keys=(("text", "voice"), ("nudge", "nudge_voice")))

write_json(scenario, OUT)
print(f"wrote {OUT}: {len(objects)} objects, {len(items)} items, {len(scenario['views'])} views")
