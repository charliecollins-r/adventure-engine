#!/usr/bin/env python3
"""Writes Tilly and the Attic Door's adventure.json. This script is the source of truth: edit it, never the JSON.

Run from the repo root:  python3 adventures/tilly-and-the-attic-door/scripts/build_adventure.py
                         (or name another output path: ... build_adventure.py /tmp/adventure.json)
then:                    python3 adventures/tilly-and-the-attic-door/scripts/make.py check

The game in one breath: Tilly is shut in Grandpa's attic. She takes the magnet off the toy shelf and the yo-yo off
Pepper the rocking horse's ear, ties them into a magnet on a string, fishes the star key out of the floor crack,
opens the star chest with it, finds Grandpa's balloon drawing inside (red, yellow, blue, green) and presses those
colours on the round door's lock. No deaths; the raisin in the crack is a gag.

Structure (each object is declared once, with its lines, sounds, poses and walk spot):
  1. helpers          advkit (tools/advkit/adventure.py, voice.py); the only local ones say where Tilly's files live
  2. the attic        the six things to click, then the art layered over the painting (state sprites and poses)
  3. the toy chest    its close-up: the drawing, the teddy, the boat
  4. items            inventory, the one combination, the colour lock
  5. the views        hints, lights, the floor
  6. the adventure     metadata (the Community card), setting, Tilly's sprite sheets, the spoken opening, events

Art numbers (frame sizes, scales, anchors) are what scripts/build_sprites.py, build_paint_edits.py and
build_chest_lift.py print. Voice clips are audio/voice/<name>.mp3, recorded in Aspyn (ElevenLabs).

Every helper is advkit's (obj, prop, I, U, item, SEQ/BEAT, play_pose, TRAVERSE, H...): nothing here a builder would
have to copy, LINE, THEN, pocket and the score and view checks included. The few local ones are this game's
conventions: SAY and THEN (LINE and THEN with her voices.json), art (a sprite at the painting's scale) and
OPEN_LOCK_AFTER (her line, then the colour lock). Lines that follow lines are SEQ beats
that wait for the voice (after_voice) or land at a mark inside it (at_voice, audio/voice/marks.json): no delay here is
timed to a recording.
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
from advkit.adventure import (  # noqa: E402
    after_line, PLAY_ANIM,
    M, SF, SS, ADD, REM, SHOW, HIDE, VIEW, DELAY, IF, WIN, SOUND, SCORE, ANIM, SEQ, BEAT, TRAVERSE, play_pose,
    F, NF, ST, HAS, NHAS, INV, ANY, ALL, I, U, obj, prop, item, combo, H, sprite, light, write_json,
    LINE, THEN as _THEN, pocket, check_score, check_views, voiced, password_from_route,
)
from advkit import voice as voicekit  # noqa: E402
from advkit import floors  # noqa: E402
from advkit.audio import mp3_seconds  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "adventure.json")
# The ride's and the chair's talking mouths (sprite.talk_overlay): the patch size and anchors build_sprites.py measured
with open(os.path.join(HERE, "talk_overlays.json")) as _f:
    MOUTHS = json.load(_f)
# Biscuit's walk-out: three sheets drawn where each step happens, shown one after another (build_walkout_poses.py)
with open(os.path.join(HERE, "biscuit_trot.json")) as _f:
    TROT = json.load(_f)
VOICE_DIR = os.path.join(os.path.dirname(HERE), "audio", "voice")
# Lines recorded after their text was written are attached by exact text at the end (tools/advkit/voice.py): a line
# that is reworded simply goes silent until it is re-recorded. audio/voice/voices.json is written by `make.py audio`.
with open(os.path.join(VOICE_DIR, "voices.json"), encoding="utf-8") as _f:
    VOICES = json.load(_f)
# The attic's floor mask (scripts/build_floor.py): the walk_area is traced from it, 14 units inside the painted floor
FLOOR_MASK = os.path.join(os.path.dirname(HERE), "backgrounds", "floor_masks", "attic.png")
FLOOR_INSET = 14
# Marks inside recorded lines (the CLINK as the key comes up): seconds into the clip, kept beside the clips
MARK = voicekit.marks(VOICE_DIR)


# ── 1. helpers ───────────────────────────────────────────────────────────────────────────────────────────────────
def V(name):
    """A recorded line: audio/voice/<name>.mp3."""
    return f"audio/voice/{name}.mp3"

# The platform narrator (the opening cinematic's back story and the win card's last word): a caption wired to its
# clip until he records it.
def NARR(clip, text, **kw):
    """A line the platform narrator reads: its take by exact text, else audio/voice/<clip>.mp3 once installed."""
    v = VOICES.get(text) or (V(clip) if os.path.exists(os.path.join(VOICE_DIR, f"{clip}.mp3")) else None)
    return {"text": text, **({"voice": v} if v else {}), **kw}

# Dec 27 2026 (the whole-game polish review): "cocoa" was said three times on a card that already says it twice
# (her line and Grandpa's note): the end-card lint. Re-recorded in David without it (scripts/narrator_takes.json)
WIN_NARRATOR = ("win_narr", "And that is how Tilly opened the round door, just in time for the very first cup.")

def SAY(text, voice=None, lock=False):
    """A line Tilly says (advkit LINE: voice= the clip name under audio/voice/; lock=True keeps clicks off the
    picture while it plays). Every line is centred at the bottom (the owner)."""
    return LINE(text, voice, lock)

def THEN(line, *effects, gap=0.4):
    """Her line, then `effects` once it has been said (advkit THEN: after the recording, or its reading time; a line
    voices.json will voice counts as voiced)."""
    return _THEN(line, *effects, voices=VOICES, gap=gap)

def AFTER(line, *effects, gap=0.4):
    """A SEQ beat that comes once `line` (the beat before's line) has been said (advkit after_line, with her voices)."""
    return after_line(line, *effects, voices=VOICES, gap=gap)

def GRANDPA(text):
    """Grandpa, calling up the stairs from the kitchen (round 12): his own words as his own line, named on the
    subtitle (message.speaker), so they never sit inside one of hers. Voiced (Dec 10 2026, voice_takes.json batch b5):
    voices.json gives each its take by exact text."""
    return M(text, speaker="Grandpa")

# The secret giggles (round 12, the casual panel): six funny extras off the winning route. Round 13: they are bonus
# points (add_score bonus: true), counted apart from the stars, so a straight win reads "20 of 20 stars!" and the card
# adds its own line, "Secret giggles: 2 of 6" (setting.max_bonus, bonus_format), instead of grading a child 20 of 26.
GIGGLES = ["teddy", "raisin"]
# Dec 28 2026 (the independent panel: "both secrets fall out of the direct route", route-check's warning: a second
# Hand on Pepper is the ride, the click every child makes after the yo-yo): the gallop stays as a staged gag, uncounted,
# and the second secret is a deed a curious child has to look for, off every route: a second "Night night" to Mr.
# Buttons in the toy chest, which brings his whisper (Biscuit's snore). The raisin is no longer on the route either:
# a Hand on the emptied crack, which only its own Look invites ("a few very old, very wrinkly raisins. Hmm...").
# metadata.lint.secrets_off_route holds both off the route from now on.
# Dec 27 2026 (the whole-game polish review: two hidden-thing tallies on one win card, "Secret giggles: none found"
# over "Attic secrets: 1 of 2", read as a bug to a parent): the giggles are attic secrets now, one list of eight
# (setting.secrets: each named by the deed, its own twinkle and a toast as it is found, the card's one tally with the
# found ones by title and the rest ???). No bonus points any more; the chip counts them ({secrets} in status_line)
# Dec 27 2026 (the owner: a kids' game has one or two secrets; the polish review's round 2 counted eight): two are
# left, the two with a whole staged moment of her own (the gallop on Pepper, the very old raisin). The chair, the pet,
# the soldiers and showing Biscuit the drawing stay as funny lines and poses, uncounted, so nothing a child finds is
# lost, only the tally is shorter. Named by the deed; no secrets_label, so the toast reads "A secret: Galloped to the
# moon" (a label as its prefix read "Attic secrets: Galloped to the moon") and the card "Secrets: 1 of 2".
def GIGGLE(name):
    """The first time a giggle is found: its flag, which its setting.secrets entry reads."""
    assert name in GIGGLES, name
    # round 17: a little twinkle of its own (audio/sfx/giggle.mp3, make_sfx.py), so a child hears she found one
    return IF([NF(f"giggle_{name}")], [SF(f"giggle_{name}")])

def art(file, w, h, columns=1, fps=0, scale=0.6977, **kw):
    """A pass-through sprite block. 0.6977 is the painting's scale (1376 px wide drawn at 960). A piece cut from the
    painting itself (grain=False) is drawn as painted: no grain and none of the room's warm sprite_filter."""
    if kw.get("grain") is False:
        kw.setdefault("filter", "none")
    return sprite(f"sprites/{file}.png", w, h, columns, 1, fps, scale, pass_through=True, **kw)

# The attic secrets, named by the deed (never the recipe)
SECRET_TITLES = {"teddy": "Heard Mr. Buttons whisper", "raisin": "Ate a very old raisin"}
SECRETS = [{"id": g, "title": SECRET_TITLES[g], "when": [F(f"giggle_{g}")], "sound": "audio/sfx/giggle.mp3"}
           for g in GIGGLES]
SECRET_FLAGS = [c["flag"] for sec in SECRETS for c in sec["when"]]

# A piece cut out of the attic painting at the painting's own drawn scale (1376x768 height-fitted into 960x540) and
# Pepper's centre there (pepper_gone's box: 731 + 347 / 2 painting px, build_sprites.py)
PAINT_SCALE = 0.703125
PEPPER_X = round((731 + 347 / 2) * PAINT_SCALE - 3.75, 2)

# The room's warm lantern light on the drawn sprites (view.sprite_filter), Dec 28 2026
SPRITE_WARM = "sepia(0.16) saturate(1.04) brightness(0.97) contrast(0.96)"

# Conditions used everywhere
DOOR_LOCKED = ST("round_door", "locked")
OPEN_LOCK = {"type": "open_widget", "widget": "color_lock"}

def OPEN_LOCK_AFTER(line):
    """Her line, then the colour lock once it is said (if nobody has solved it meanwhile)."""
    return THEN(line, IF([DOOR_LOCKED], [OPEN_LOCK]))


# ── 2. the attic ─────────────────────────────────────────────────────────────────────────────────────────────────
# Walking out through the open door: she turns her back to us and walks into the doorway (her walk_away set, from
# behind), shrinking with depth, then she is out of sight. Owner, Dec 22 2026: nothing crops her or Biscuit, ever:
# both are drawn whole, on top of the painting and the door's rim, and fade out smoothly as they reach the doorway
# (the rim's lower arc used to be drawn in front of her feet, door_rim_front, and cut her off at the shins before she
# popped out). Biscuit wakes with a "mrrp", stands, hops off her pouf and trots after her (biscuit_trot_a/b/c,
# build_walkout_poses.py: her fade drawn into the trot's last frames); then the cocoa ending.
# All of it is two documented effects: traverse (fade_out, hide_at_end, then) and play_pose.
TROT_SEGS = [f"biscuit_trot_{c}" for c in "abc"]
# Biscuit's mid-game moment: she opens her eyes, looks, and closes them again, with her "mrrp" (biscuit_peek: the
# loaf's own frames, 12 steps at 4 fps, build_sprites.py; round 12). Shown in her loaf's place, then the loaf again.
PEEK = TROT["peek"]
LOAF_FRAMES = [i for i in range(20) if i not in (14, 15)]   # the loaf's 20 frames without the half-blink
PEEK_S = round(PEEK["columns"] / PEEK["fps"], 2)
# Tilly petting Biscuit (build_walkout_poses.py): kneeling against the pouf, her fingers behind Biscuit's ear
PET = TROT["pet"]
PET_S = round(PET["columns"] / PET["fps"], 2)
PET_AT = tuple(PET["position"])        # her feet in the kneel, at the pouf's front: she steps there from PET_SPOT
PET_SPOT = (733, 697, "right")         # her stand spot, the floor's edge just left of the pouf
# Tilly on the toy chest taking the magnet off the shelf (build_walkout_poses.py)
REACH = TROT["reach_shelf"]
REACH_S = round(REACH["columns"] / REACH["fps"], 2)
PEEK_SLOW_FPS = 2                                          # the raisin gag's "Very slowly." (round 3): 6 s
PEEK_SLOW_S = round(PEEK["columns"] / PEEK_SLOW_FPS, 2)
def BISCUIT_PEEKS(after=0.0, slow=False):
    # slow: Dec 28 2026 (the independent panel's round 3: "Biscuit opens her eyes … Very slowly" over a cat whose eyes
    # had shut again 3 s into a 6.4 s line): the same frames at half speed (biscuit_peek_slow), so her eyes are open
    # through "looks at me" and close on "closes them again"
    if slow:
        return [DELAY(after, [play_pose(steps=[("biscuit_peek_slow", PEEK_SLOW_S)], hide_player=False,
                                        instead_of=["biscuit_loaf"])])]
    # the peek plays in the loaf's place (instead_of) and the loaf comes back after; her "mrrp" is on the peek's
    # frame where her eyes open (sprite.frame_sounds), not a delay timed beside it
    return [DELAY(after, [play_pose(steps=[("biscuit_peek", PEEK_S)], hide_player=False, instead_of=["biscuit_loaf"])])]
YOYO_YAWN = "Dangle, dangle... Biscuit yawns right at it. Too busy napping to play."
RAISIN_SNUB = "Biscuit doesn't even open her eyes. She knew that raisin was a bad idea."
# her yawn (build_yawn.py): shut, opening, wide open held, closing, shut, at 4 fps (2.5 s)
YAWN_FPS, YAWN_FRAMES = 4, [0, 1, 2, 2, 2, 2, 2, 2, 1, 0]
YAWN_S = round(len(YAWN_FRAMES) / YAWN_FPS, 2)
# The card shows the moment in the painting (the cocoa, the cookies, Biscuit on her own chair) instead of summing it
# up. Her voice says the first sentence (win_cocoa: the head of the win_1 take, scripts/voice_takes.json); round 13:
# the card is what a child hears, plus one short line (the painting shows the cocoa and the cookies).
WIN_SAID = "Cocoa time! Down the twisty stairs I go, with Biscuit right behind me."
WIN_TEXT = WIN_SAID   # (round 14: the short line after it is an epilogue part)
NOTE = "\"For my best puzzle-solver. The cocoa's warm. Love, Grandpa.\""
# (the secrets found are the card's own line under the stars: setting.secrets)
# The card remembers the game (game_over.epilogue, parts by condition). Round 14: a child who ate the raisin checks
# the cookies in the painting (chocolate chips) first; a player who never turned Grandpa's drawing over still gets his
# note, under her words; one who read it on the back of the drawing doesn't get it twice.
# Round 16: the card is said in turn (game_over.voice_parts): her win line (win_cocoa) reads the reason, then the
# note part in her own voice (win_note: a cut in voice_takes.json from the take that reads the back of the drawing).
# The raisin and chair captions have no take yet (an owner ask): they show on the card and are not counted as voiced.
NOTE_SAID = f"{NOTE} ...He knew I'd do it!"
WIN_CARD = WIN("Hooray, Tilly!", WIN_TEXT,
               image="closeups/win_cocoa.webp",   # the owner's painting (build_win_cocoa.py)
               voice=V("win_cocoa"), voice_parts=True,
               # one short line after her words, never two: the raisin callback takes the chair's place
               # round 17: the note last, so the card ends on Grandpa's words; the chair line says "she", as Biscuit
               # is in the sentence before it
               epilogue=[{"when": [F("raisin_eaten")], "text": "I check the cookies first. Chocolate chips, not raisins. Phew!"},
                         {"when": [NF("raisin_eaten")], "text": "She gets her own chair, right next to mine."},
                         {"when": [NF("drawing_turned")], "text": NOTE_SAID, "voice": V("win_note")},
                         # the narrator closes the book, as he opened it (owner, Dec 19 2026: every win card), on his
                         # own line after hers
                         NARR(*WIN_NARRATOR, narrator=True)])
WALK_OUT_STAGING = [
    # up over the rim onto the old stairs, drawn whole the whole way. Dec 28 2026 (the independent panel's director:
    # "the walk-out steps through the door's rim", her fade starting around y 489, before her feet reached the rim's
    # foot at about 463): she walks up to the wall at full strength, steps up onto the sill (460) and only then fades,
    # over her last 24 of 96 units (0.55 s of 2.2 s), on the old stairs' first step inside the doorway. Round 6 (the
    # polish lead: "her feet sit on the skirting below the door's brass rim" for a beat at full strength): at 2.2 s
    # she crept up the skirting (floor's edge 496 to the rim's foot 467) for 0.8 s; at her walk's own pace (1.5 s, 64
    # units a second) the step up from the floor onto the sill takes 0.35 s, and the fade (0.6 s, her last 38 units)
    # begins at about y 474 as her feet reach the rim, so she is never seen standing on the wall
    TRAVERSE([(400, 532), (399, 498), (397, 462), (393, 446), (392, 436)], 1.5, "walk_away",
             fade_out=0.6, hide_at_end=True,
             then=[SOUND("audio/sfx/stair_creak.mp3"), SCORE("home", 2)]),
    SF("walking_out"), SOUND("audio/sfx/mrrp.mp3"),
    HIDE("biscuit_loaf"),                              # the trot's first frame is her loaf, in the same place
    # her three sheets one after another while Tilly stays drawn (play_pose, hide_player off); the last one is held
    # until the win card, which comes 0.3 s after the trot ends
    play_pose(steps=[(TROT_SEGS[i], round((TROT["segments"][i + 1]["start"] if i + 1 < len(TROT["segments"])
                                          else TROT["seconds"] + 0.3) - seg["start"], 3))
                     for i, seg in enumerate(TROT["segments"])],
              hide_player=False, then=[WIN_CARD]),
]
# Dec 27 2026 (the polish review's climax-hold advisory): the walk-out is a locked moment, so a click during her walk
# and Biscuit's trot only waits instead of being answered over the ending (metadata.lint.climax_hold on)
WALK_OUT = [SEQ(BEAT(WALK_OUT_STAGING), in_view=False, locked=True)]

ASK_GRANDPA = SAY("Grandpa! Is there a clue?")
WARMER = GRANDPA("Did I hear something go clink up there? Getting warmer!")
TREASURE = GRANDPA("Every good puzzle has a treasure chest, Tilly!")
# round 14 (the skeptic): his clue followed the game no further than the chest; once it is open he points at the lid,
# once the drawing is seen he says how to read it (his runbook step records all three)
# round 8 (the independent panel's player: "Look up, Tilly, not down!" read to a child as "don't look in the chest",
# though the clue is pinned inside its lid): a caption until his retake (scripts/pending_lines_dec29.json)
LOOK_UP = GRANDPA("Did you look inside my chest? Check the lid, Tilly!")
KETTLE_CALL = GRANDPA("Kettle's on! Take your time, puzzle-solver.")
LIKE_A_BOOK = GRANDPA("Read my balloons like a book, Tilly. Left to right!")
GRANDPA_CLUE = IF([ST("toy_chest", "locked")], [TREASURE], [IF([F("drawing_seen")], [LIKE_A_BOOK], [LOOK_UP])])
round_door = obj(
    "round_door", "Round Door", "A little round wooden door with four rows of colored buttons.",
    316, 262, 200, 215, color="rgba(100, 150, 255, 0.2)", label="Door", state="locked", walk_to=(400, 532), interactions=[
        # Hand and Move on the locked door open the colour lock (Move after her line); Look and Talk don't (round
        # 16, the veteran: a Look is a look, and the lock popping up over Grandpa's clue cut it off)
        # Dec 28 2026 (the independent panel's player: a child clicking Look waited for buttons that never came, and
        # her line says "I have to press four of them"): Look opens the lock too, once her line is said, like Move
        I("look", OPEN_LOCK_AFTER(SAY("Grandpa's puzzle lock! Eight round buttons. I have to press four of them in the "
                                      "right order.", "round_door_1")), [DOOR_LOCKED]),
        I("look", SAY("The door is open! I can smell the cocoa from here.", "round_door_2")),
        I("hand", OPEN_LOCK, [DOOR_LOCKED]),
        I("hand", WALK_OUT),
        I("move", WALK_OUT, [ST("round_door", "unlocked")]),
        I("move", OPEN_LOCK_AFTER(SAY("I push and push. The door just giggles... no, that was me.", "round_door_3")),
          [DOOR_LOCKED]),
        # her call, then Grandpa's answer as his own line (round 12: his words were inside hers)
        # Dec 27 2026 (the polish review): the 40-second sparkle nudge cut in between her question and his answer;
        # asking_grandpa holds it off while they talk (the nudge reads it when its delay comes due)
        I("talk", SEQ(BEAT(ASK_GRANDPA, SF("asking_grandpa")),
                      AFTER(ASK_GRANDPA, GRANDPA_CLUE, SF("asking_grandpa", "false")), in_view=False),
          [DOOR_LOCKED]),   # (in_view off: he calls up from the kitchen, heard in the close-up too, and the flag clears)
        I("talk", [SAY("\"Thank you, door!\" Creeeak. You're welcome, Tilly."), SOUND("audio/door_creak.mp3")]),
        U("little_key", SAY("This door wants buttons, not keys. My star key is looking for a star... like the one on "
                            "the toy chest!")),
        U("magnet_on_string", SAY("Clonk! The magnet bumps the brass knob and swings back. Doors don't bite on fishing "
                                  "rods.")),
        U("magnet", SAY("Tunk! It sticks to the door's big ring. But the door wants buttons pressed, not magnets!")),
        U("yoyo", SAY("Walk the dog, right up to the door! It doesn't open for yo-yo tricks.")),
        # the drawing held up to the lock (the lock shows it as its reference picture whenever she has it)
        U("grandpas_drawing", [SAY("Grandpa's balloons, right next to his buttons. Now I can copy the colors!"),
                                 OPEN_LOCK], [DOOR_LOCKED]),
    ])

# taking the magnet off the shelf, whichever way she asks (Hand, or the yo-yo held up to it)
# round 16 (the skeptic): the magnet reaches Items as it leaves the shelf in her hand, not as she starts to reach
# Round 18 (the AI Agent): the deed rides on the pose (a step's effects at_frame), never on a delay timed beside it, so
# a pose cut short still hands her the magnet
# where she stands to unhook the yo-yo: the floor's front edge under Pepper's nose (y 548, depth 0.786: the tug sheet
# at her height there), her reaching hand (5.5 px in from the frame's left, flipped to face right) under the yo-yo
UNHOOK_SCALE = 0.224
UNHOOK_AT = (round(561.6 - (170 - 5.5) * UNHOOK_SCALE, 1), 549)


def TRAVERSE(path, **kw):
    """traverse: walk her along `path` ([(x, y), ...] feet); from_here=True walks her there from where she stands."""
    return {"type": "traverse", "path": [list(p) for p in path], **kw}


def pose_deed(pose, at_frame, effects):
    """play_pose of one step whose `effects` run `at_frame` frames into the step's sprite."""
    e = play_pose(steps=[pose])
    e["steps"][0].update(at_frame=at_frame, effects=list(effects))
    return e

# Dec 27 2026 (the polish review: the pose ended mid-line, her face still on it; Ground Rule 27): the reach is seen
# whole (up on tiptoe, the magnet off the shelf, held to her chest with a grin), then she steps down and says it to us
# with her own talking mouth, so no line is said over a pose that has no mouth
# Dec 28 2026 (the independent panel's polish lead: "stray twinkles on Pepper and a soldier read as glitches", and the
# crack's twinkling on after the key came up): the shelf, Pepper and the crack lost their hotspot glimmer. It flashed a
# white star at a fixed point of each hotspot's box (30% down, 40% in), which fell on a soldier, on Pepper's neck and
# on the empty dark of the crack, never on the magnet, the yo-yo or the key; and the crack's went on until the pose
# ended. Each pickup shows itself as drawn: the magnet and the yo-yo are sprites, and the key has its own gold glint
# (key_glint), which goes out on the CLINK.
# Dec 28 2026 (the independent panel's round 4: she popped from the floor onto the lid and back, and "I take the
# magnet" came once she was down, the magnet out of sight): until a climb picture exists, she dissolves up onto the
# chest and back down (the pose sprites' fade_in and fade_out: since round 7 she fades out on the floor before the
# chest figure fades in, one figure at a time, never two of her: GameView, poseFade.ts), the reach plays its first
# six frames, and her line is said up there on the hold (the grin frames, the magnet in both hands, her mouth moving:
# build_pose_talk.py), held for the line and put away when it ends or is skipped (ends_with_line)
_DS = {"far_y": 440, "far": 0.64, "near_y": 712, "near": 1}    # the attic floor's depth_scale (its walk_area)
TIPTOE_SCALE = round(REACH["scale"] / (_DS["far"] + (600 - _DS["far_y"]) / (_DS["near_y"] - _DS["far_y"])
                                       * (_DS["near"] - _DS["far"])), 4)
TOOK_MAGNET = SAY("I take the magnet. It tries to grab my hair clip!", "toy_shelf_1")
REACH_UP_S = round(6 / REACH["fps"], 2)                         # frames 0-5: up on tiptoe, the grab, the lift
# the grab (round 6): sprites/tilly_reach_shelf.png is build_pose_talk.py's six frames, 14 rows of headroom over the
# full sheet's, her right hand closed round the magnet from frame 2, where it leaves the shelf
REACH_UP = {"frame_height": REACH["frame_height"] + 14, "columns": 6, "grab_frame": 2}
HOLD_S = round(mp3_seconds(os.path.join(VOICE_DIR, "toy_shelf_1.mp3")) + 0.6, 2)
TOP_REACH_S = 1.2            # the reach up to the top: frames 0-1 at 2 fps (the spin starts on frame 1), then down
TAKE_MAGNET = [play_pose(steps=[("tilly_reach_shelf", REACH_UP_S), ("tilly_reach_hold", HOLD_S)]),
               SS("toy_shelf", "empty")]
TAKE_MAGNET[0]["steps"][0].update(at_frame=REACH_UP["grab_frame"],
                                  effects=[HIDE("magnet_on_shelf"), ADD("magnet"), SCORE("magnet", 2)])
TAKE_MAGNET[0]["steps"][1]["effects"] = [TOOK_MAGNET]
TAKE_MAGNET[0]["ends_with_line"] = True
toy_shelf = obj(
    "toy_shelf", "Toy Shelf", "A shelf full of toys, with a red magnet on the end.",
    34, 145, 214, 140, color="rgba(220, 80, 60, 0.3)", label="Shelf", state="has_magnet",
    walk_to=(190, 600), look_range=160, interactions=[   # she steps up onto the chest under the shelf to reach it (tilly_reach_shelf)
        # the clue is hers to make (round 11): the look names the magnet; "magnets pick up metal" waits in the hints
        I("look", SAY("Toy soldiers, a spinning top, and a red horseshoe magnet. Grandpa's magnet!"),
           [ST("toy_shelf", "has_magnet")]),
        I("look", SAY("Toy soldiers and a spinning top. The soldiers are guarding nothing. Good job, soldiers.")),
        # on the chest, on tiptoe: the magnet leaves the shelf as her hand closes on it (the owner's sheet,
        # build_walkout_poses.py), then she holds it to her chest
        I("hand", TAKE_MAGNET,
           [ST("toy_shelf", "has_magnet")]),
        # round 22 (the Polish Lead): the top is seen to spin (top_spin, build_top_spin.py: its rings smear, then settle)
        # Dec 28 2026 (the independent panel's round 9 polish lead: it spun by itself while she stood on the floor, though
        # the magnet on the same shelf took a climb onto the chest): up on the chest as for the magnet, her hands up at
        # the top (the reach's open-handed frames, tilly_reach_top), it spins as her hand flicks it, then she is down
        # again saying it with her own mouth while it still spins; the top put back once it has settled
        I("hand", [play_pose(steps=[{"object": "tilly_reach_top", "seconds": TOP_REACH_S, "at_frame": 1,
                                     "effects": [SOUND("audio/sfx/top_spin.mp3"), SHOW("top_spin")]}],
                             then=[SAY("I spin the top. Wheee! Okay, back to work.", "toy_shelf_2"),
                                   DELAY(1.2, [HIDE("top_spin")])])]),
        I("talk", SAY("\"At ease, soldiers.\" They look very relieved.")),
        # round 12: its line promised the magnet and didn't give it; now the yo-yo held up to it is the Hand, line and
        # all (her recorded line: a payoff where points are scored is voiced)
        U("yoyo", TAKE_MAGNET,
            [ST("toy_shelf", "has_magnet")]),
        # the magnet tried on the metal things in the room (round 11): each answers
        U("magnet", SAY("The tin soldiers wobble toward my magnet. Stay, soldiers! You have a shelf to guard.")),
        U("magnet_on_string", SAY("One soldier leans right over to look at my fishing rod. Careful, you'll fall off!")),
        U("little_key", SAY("The soldiers don't have a keyhole. But this key has a star on it... just like my toy "
                            "chest!")),
        U("grandpas_drawing", SAY("I show the soldiers Grandpa's balloons. They stand up extra straight. Ten-hut!")),
    ])

rocking_horse = obj(
    "rocking_horse", "Rocking Horse", "A dappled wooden rocking horse. A yo-yo hangs from its nose strap.",
    # Dec 28 2026 (the independent panel's round 9 polish lead: she got on and off Pepper from in front of her legs):
    # the ride starts and ends at the rocker's front tip, where she unhooks the yo-yo
    520, 290, 220, 232, color="rgba(230, 200, 150, 0.3)", label="Horse", state="has_yoyo", walk_to=UNHOOK_AT,
    interactions=[
        I("look", SAY("Pepper, the rocking horse! My yo-yo is hanging off her nose strap. It has a super long string.",
                       "rocking_horse_1n"), [ST("rocking_horse", "has_yoyo")]),
        I("look", SAY("Pepper, the rocking horse. She's the fastest horse that never goes anywhere.")),
        # Dec 22 2026 (owner: a pickup is seen taken): she reaches up to the yo-yo (tilly_unhook) and lifts it off;
        # it leaves the strap as her hands come up (at_frame 1), not as the line starts
        I("hand", [SAY("I unhook my yo-yo from Pepper's nose strap. Sorry, Pepper.", "rocking_horse_2n"),
                   TRAVERSE([UNHOOK_AT], from_here=True, facing="right", then=[
                       pose_deed(("tilly_unhook", 1.3), 1, [ADD("yoyo"), SS("rocking_horse", "no_yoyo"),
                                                            HIDE("yoyo_on_horse"), SCORE("yoyo", 2)])])],
           [ST("rocking_horse", "has_yoyo")], in_place=True),   # her own walk to the yo-yo (the ride keeps the horse's spot)
        # once the yo-yo is off, Hand is a ride: the painted Pepper is swapped for the rocking tilly_ride sprite
        I("hand", [SAY("Giddy-up, Pepper! Creak, creak, creak... We're galloping all the way to the moon!", "ride_1",
                        lock=True),
                    SOUND("audio/sfx/rocker_creak.mp3"),
                    play_pose("tilly_ride", 6.2, also=["pepper_gone"])]),
        # round 15: the creak of one rock as she says "she rocks" (between "Well, she rocks." and "Same thing.");
        # round 18: a mark in the recording (marks.json), not a delay beside the line
        I("talk", SEQ(BEAT(SAY("\"Good girl, Pepper.\" She nods. Well, she rocks. Same thing.", "rocking_horse_3")),
                      BEAT(SOUND("audio/sfx/rocker_nod.mp3"), at_voice=MARK("rocking_horse_3", "rocks")))),
        U("magnet", SAY("Pepper isn't metal, silly magnet. But my yo-yo up on her nose strap has a really long string!"),
            [ST("rocking_horse", "has_yoyo")]),
        U("yoyo", SAY("I could hang my yo-yo back on Pepper's nose strap... but I think I need it.")),
        U("little_key", SAY("Here, Pepper, a carrot! ...She doesn't want a key carrot. Fussy horse.")),
        U("magnet_on_string", SAY("Here, Pepper, catch! She doesn't even blink. She never blinks.")),
        U("grandpas_drawing", SAY("Pepper looks at the balloons. Pepper is a horse. Pepper can't read.")),
    ])

# the fishing kneel's knees on its last frame (sprites/tilly_fish.png at (423, 627), scale 0.29: the knees' bottom row
# 64 units over the sheet's foot, 4 units right of its centre): where she stands up after it
FISH_AT = (427, 563)
RAISIN_AT = (432, 575)                                          # the raisin kneel's knees on its last frame
CRACK_SPOT = (470, 627)                                         # the crack's stand spot (its walk_to)
floor_crack = obj(
    "floor_crack", "Crack in the Floor", "A gap between two floorboards. Something shiny is down there.",
    330, 560, 130, 158, color="rgba(255, 220, 100, 0.35)", label="Crack", state="key_inside", walk_to=CRACK_SPOT,
    look_range=110, interactions=[
        I("look", [SAY("Something shiny is down in the crack. A little key! It's metal. Too deep for my fingers, "
                        "though.", "floor_crack_1"), SF("crack_seen")], [ST("floor_crack", "key_inside")]),
        I("look", SAY("Just a crack now. And a few very old, very wrinkly raisins. Hmm...")),
        I("hand", [SAY("My fingers are too big! I need something long to reach that key with.", "floor_crack_2"),
                    SF("crack_seen")], [ST("floor_crack", "key_inside")]),
        # the raisin gag (the kids' game has no deaths): she kneels at the crack, fishes it out and holds it up in
        # disgust (tilly_raisin, 7 steps at 2 fps); the sad trombone when her line ends, then Biscuit's verdict, which
        # the picture shows: she lifts her head off the loaf, looks and settles again (biscuit_peek). The sequence
        # follows her (in_view False), like the fishing: the peek always puts the loaf back
        # Dec 28 2026 (the pose-end lint, round 9: the kneel ended 65 units up and left of where she stood up): she steps
        # to the kneel's knees first and back to her spot after, as for the fishing
        I("hand", SEQ(BEAT(SAY("Ooh, a raisin! Finders keepers... crunch. ...Uh-oh. That was a very old raisin.",
                               "raisin_1", lock=True),
                           TRAVERSE([RAISIN_AT], from_here=True, facing="left", then=[
                               play_pose("tilly_raisin", 7.0, then=[TRAVERSE([CRACK_SPOT], from_here=True,
                                                                             facing="down")])])),
                      # Dec 28 2026 (the independent panel's round 7: the secret's toast came up on "Ooh, a raisin!",
                      # before she had eaten it): found once her line, crunch and all, is said, with the trombone
                      BEAT([SOUND("audio/wah_wah.mp3"), SF("raisin_eaten"), GIGGLE("raisin")], after_voice=True),
                      # Dec 28 2026 (the independent panel's round 7: her eyes opening and shutting again was the
                      # CLINK's beat said once more): she sleeps right through it, as the loaf shows; the new words wait
                      # for a take (scripts/pending_lines_dec29.json) and are a caption meanwhile
                      BEAT([SAY(RAISIN_SNUB)], wait=1.2), in_view=False),
          [NF("raisin_eaten")]),
        # the gag plays in full once; after that a quick no-thank-you
        I("hand", SAY("No more raisins for me. Yuck!")),
        # round 17: the gap answers (crack_echo: the tail of her own shout, dulled, make_sfx.py); round 18 (the
        # skeptic): once her whole line is said, so the echo answers her narration instead of being heard, then read out
        I("talk", SEQ(BEAT(SAY("\"Hello down there!\" ...Hello down there, says the echo.", "floor_crack_3")),
                      BEAT(SOUND("audio/sfx/crack_echo.mp3"), after_voice=True, wait=0.3))),
        # fishing: she kneels (tilly_fish, 21 steps at 3 fps); the key comes up at the CLINK in her line (a mark in
        # the recording, audio/voice/marks.json): the glint goes out and the clink sounds right then. Round 13: the key
        # reaches her Items only when the pose ends and she has it in her hand (the pose's then), not before the CLINK.
        # The sequence follows her (in_view False): the key must arrive even if the close-up opens meanwhile.
        # Dec 28 2026 (the independent panel's round 9 polish lead: at the pose's end she popped from kneeling to
        # standing about 45 units right and down, at the crack's stand spot): she steps up to the crack's lip first
        # (FISH_AT, the kneel's own knees on its last frame), kneels and fishes there, stands up in the same place,
        # and steps back to her spot, as at Biscuit's pouf. The moment starts once she is there.
        U("magnet_on_string", TRAVERSE([FISH_AT], from_here=True, facing="left", then=[SEQ(
            BEAT(SAY("I lower the magnet down the crack... wiggle, wiggle... CLINK! I caught a little brass key!",
                     "floor_crack_4", lock=True),
                 play_pose("tilly_fish", 7.2, then=[SS("floor_crack", "empty"), ADD("little_key"),
                                                    SCORE("key", 3),
                                                    TRAVERSE([CRACK_SPOT], from_here=True, facing="down")]),
                 SF("fishing"), REM("magnet_on_string")),
            # Biscuit wakes for the CLINK: her head comes up, a sleepy "mrrp", and she settles again (no line: every
            # line on the winning route is voiced)
            BEAT(HIDE("key_glint"), SOUND("audio/sfx/clink.mp3"), *BISCUIT_PEEKS(0.4),
                 at_voice=MARK("floor_crack_4", "CLINK")),
            BEAT(SOUND("audio/sfx/sparkle.mp3"), wait=0.25),
            # Grandpa heard the CLINK downstairs (round 12): a timed line, so it waits until her line has been said
            BEAT(WARMER, wait=0.6),
            # the moment is over once he has said it: the PEPPER code is shown after this (reveal_when key_caught)
            AFTER(WARMER, SF("key_caught")),
            in_view=False)]), [ST("floor_crack", "key_inside")]),
        U("magnet_on_string", SAY("I fish again. I catch the raisin. I put the raisin back.", "floor_crack_5")),
        # a first try at the crack with the magnet or the yo-yo lets her have the fishing-rod idea (event combine_idea)
        U("magnet", [SAY("The magnet can't reach. If only it was on a long string...", "floor_crack_6"),
                       SF("magnet_tried_crack")]),
        U("yoyo", [SAY("The string goes down, but the key won't hold on to string. I need something that grabs "
                         "metal."), SF("yoyo_tried_crack")]),
        U("grandpas_drawing", SAY("If I drop Grandpa's drawing down there, the raisins will get it. Nope!")),
        U("little_key", SAY("Back down the crack? No way! It took me ages to fish it out.")),
    ])

toy_chest = obj(
    "toy_chest", "Toy Chest", "A blue toy chest painted with stars. Its lock has a star on it.",
    46, 378, 236, 195, color="rgba(80, 120, 220, 0.3)", label="Chest", state="locked", walk_to=(282, 566), look_range=100, interactions=[
        I("look", SAY("Grandpa's toy chest, with stars painted all over. The lock has a little star on it. It's "
                       "locked.", "toy_chest_1"), [ST("toy_chest", "locked")]),
        I("look", VIEW("chest_closeup")),
        # locked: she tugs at the lid (tilly_tug, held at the lid's right end)
        I("hand", [SAY("I tug the lid. Locked! I need a key. Maybe one with a star on it?", "toy_chest_2", lock=True),
                    SOUND("audio/sfx/chest_rattle.mp3"), play_pose("tilly_tug", 6.2)],
           [ST("toy_chest", "locked")]),
        I("hand", VIEW("chest_closeup")),
        # round 17 (Veteran): "Open sesame!" only while it's locked; open, she thanks Grandpa (her drawing_thanks take)
        I("talk", SAY("\"Open sesame!\" Hmm. That only works in stories."), [ST("toy_chest", "locked")]),
        I("talk", SAY("\"Thank you, Grandpa!\"")),
        # the key: the lid pops open in a puff of light (chest_lift, 3 frames), then the open chest stays; it
        # glimmers until the drawing is seen
        # once her line is said, the close-up (it follows her: the close-up is where the drawing is)
        U("little_key", SEQ(BEAT(
            SAY("Star key, star lock. Click! The lid pops open.", "toy_chest_3"),
            SS("toy_chest", "open"), REM("little_key"),
            # her hands on the lid as the key turns (the tug pose, briefly), then the lid pops
            # the lid pops on the tug's third frame (round 18: on the pose, not a delay beside it)
            pose_deed(("tilly_tug", 1.0), 2, [SOUND("audio/chest_open.mp3"), SHOW("chest_lift"),
                                              DELAY(0.85, [SHOW("chest_open"), HIDE("chest_lift")])]),
            ANIM("toy_chest", "glimmer"), SCORE("chest", 2)),
            BEAT(VIEW("chest_closeup"), after_voice=True, wait=0.3), in_view=False), [ST("toy_chest", "locked")]),
        U("magnet_on_string", SAY("The magnet sticks to the lock. Sticking isn't the same as opening.")),
        U("magnet", SAY("Clack! The magnet sticks to the star lock. It holds on tight... but the lock stays shut."),
            [ST("toy_chest", "locked")]),
        U("yoyo", SAY("My yo-yo can't open a lock. It can only go up and down.")),
        U("grandpas_drawing", SAY("Put it back in the chest? Grandpa hid it so I'd find it, not so I'd hide it again.")),
    ])

biscuit_cat = obj(
    "biscuit_cat", "Biscuit the Cat", "Biscuit's squashy cushion, with Biscuit curled up on top.",
    788, 567, 82, 104, color="rgba(240, 160, 60, 0.3)", label="Biscuit",
    # Dec 27 2026 (the polish review: at rest after the pet her dress was drawn over the pouf's left edge, as if she
    # stood on it): her spot is clear left of the pouf, at the floor's edge (PET_SPOT); Dec 28 2026 (the independent
    # panel's round 4: the kneel popped in 75 units right of where she had stopped): she steps up to the pouf's front
    # (PET_AT, the pose's own feet), kneels there and steps back to her spot afterwards
    walk_to=PET_SPOT, interactions=[
        I("look", SAY("Biscuit, curled up like a loaf of bread on her cushion. She won hide-and-seek... then she took "
                       "a nap.", "biscuit_cat_1")),
        # the purr under her "Purrrrrrr" (a mark in the recording)
        # she kneels against the pouf and scratches behind Biscuit's ear (tilly_pet: a smile, eyes shut at the purr,
        # a laugh at the motorboat; the owner's sheet, build_walkout_poses.py)
        I("hand", SEQ(BEAT(SAY("I scratch Biscuit behind the ears. Purrrrrrr. She sounds like a tiny motorboat.",
                               "biscuit_cat_2"),
                           TRAVERSE([PET_AT], from_here=True, facing="right", then=[
                               dict(play_pose("tilly_pet", PET_S, then=[TRAVERSE([PET_SPOT[:2]], from_here=True,
                                                                                route_facing="right", facing="right")]),
                                    # Dec 28 2026 (the independent panel's round 7: a click during the purr was
                                    # answered while she knelt on, laughing, under the next line): a new action or a
                                    # skip puts the kneel away (ends_with_line)
                                    ends_with_line=True)])),
                      BEAT(SOUND("audio/sfx/purr.mp3"), at_voice=MARK("biscuit_cat_2", "Purr")))),
        # round 14: her line has Biscuit answer, and the loaf answered nothing; Dec 28 2026 (round 4): she yawns on
        # "She yawns" (a mark in the take, audio/voice/marks.json), in the loaf's place, then naps on
        I("talk", SEQ(BEAT(SAY("\"Biscuit, do you know the code?\" She yawns a big pink yawn. That's a no.", "biscuit_cat_3")),
                      BEAT(play_pose(steps=[("biscuit_yawn", YAWN_S)], hide_player=False, instead_of=["biscuit_loaf"]),
                           at_voice=MARK("biscuit_cat_3", "yawns")))),
        # Dec 28 2026 (the independent panel's round 5: she opened her eyes and shut them again for the yo-yo, the
        # raisin and the CLINK): the yo-yo gets her yawn instead (biscuit_yawn); the new words wait for a take
        # (scripts/pending_lines_dec29.json) and are a caption meanwhile
        U("yoyo", [SAY(YOYO_YAWN),
                   DELAY(0.6, [play_pose(steps=[("biscuit_yawn", YAWN_S)], hide_player=False, instead_of=["biscuit_loaf"])])]),
        U("magnet_on_string", SAY("I dangle the magnet right over Biscuit's nose. Her whiskers twitch. That's all I get. Rude!")),
        # round 15: she opens her eyes at it as she sniffs (her peek), then back to her nap
        U("magnet", [SAY("Biscuit sniffs the magnet. It doesn't stick to cats. Good!"), *BISCUIT_PEEKS(0.5)]),
        U("little_key", SAY("\"Is this your key, Biscuit?\" Not one whisker moves. Not hers, then.")),
        U("grandpas_drawing", SAY("Look, Biscuit, balloons! She likes the red one best. Probably.")),
        # (the room's move fallback names the thing: "the biscuit the cat" reads wrong, so she has her own)
        I("move", SAY("I can't walk through Biscuit, silly! The way out is the round door.")),
    ])

round_window = obj(
    "round_window", "Round Window", "A round window with rain running down it.",
    758, 58, 150, 190, color="rgba(180, 210, 255, 0.25)", label="Window", interactions=[
        I("look", SAY("Raindrops are racing down the glass. The left one is winning!", "round_window_1")),
        I("hand", SAY("It's stuck shut. Good. It's very wet out there.")),
        I("talk", SAY("\"Rain, rain, go away, come again another day!\" ...It isn't going. Rain doesn't know that song.")),
        U("little_key", SAY("Now it's a raindrop key! It sparkles against the glass. Still not a window key.")),
        U("magnet", SAY("The window frame is wood. My magnet just slides right off.")),
        U("yoyo", SAY("Yo-yo, window, rain... that sounds like a song, not a plan.")),
        U("grandpas_drawing", SAY("Rainy-day balloons! If I opened the window they'd float right away.")),
        U("magnet_on_string", SAY("I dangle my fishing rod at the window. The raindrops race right past it. No fish "
                                  "in the rain!")),
    ])

armchair = obj(
    "armchair", "Grandpa's Armchair", "A squashy green armchair with a knitted blanket.",
    740, 245, 218, 300, color="rgba(90, 160, 90, 0.3)", label="Armchair", walk_to=(732, 598), look_range=200, interactions=[
        I("look", SAY("Grandpa's reading chair. It smells like peppermints and old books.")),
        I("move", SAY("I could sit in it... but the door is the way out!")),
        # climb up (tilly_climb, 0.75 s), sit and talk (tilly_sit, her mouth follows the line), climb down
        I("hand", [
            # (the recorded words, armchair_1: trimmed after "floor!"; the full take is in audio/voice/source/)
            # Dec 27 2026 (Ground Rule 27): the line starts as she sits (its step's effects), where her mouth moves
            # (tilly_sit's talk_overlay); the 0.75 s climb and the climb down are silent. The sit holds 6.2 s, past
            # the 5.7 s take
            # Dec 28 2026 (the polish lead, round 5: the lean beside the chair cut straight to sitting): the climb holds
            # its last frame (sitting sideways on the cushion) a moment, then fades into the sit (tilly_climb's fade_out,
            # then tilly_sit's fade_in: since round 7 one figure at a time, never a cross-dissolve), and the sit into the
            # climb down the same way. Presentation only.
            # Dec 28 2026 (round 6, the builder: a click on the chest during this line skipped it and was lost, as a
            # click on a thing in a locked line outside the opening is by design, heldClick.ts): the line no longer
            # locks input. It is a joke, not a must-hear; a click during it now plays (the pose overtaken, its climb
            # down dropped, engine dropHeroMoves), as a click during the purr does. play.cjs --click-during proves it.
            play_pose(steps=[("tilly_climb", 1.0),
                             {"object": "tilly_sit", "seconds": 6.2,
                              "effects": [SAY("I climb into Grandpa's big chair. My feet don't even reach the floor!",
                                              "armchair_1")]},
                             ("tilly_climb_down", 0.8)]),
        ]),
        I("talk", SAY("\"Hi, chair.\" It's too comfy to answer.")),
        U("little_key", SAY("Hide the key in the cushion... and find it again. Found it! Okay, that was too easy.")),
        U("magnet", SAY("Magnet over the cushion... just cookie crumbs. Crumbs aren't metal.")),
        U("yoyo", SAY("Up, down, up, down, right off the armrest! Fun, but no clue.")),
        U("grandpas_drawing", SAY("Grandpa will want to see this! But first, his door.")),
        # fishing in the cushion: the cushion's own sound under her line
        U("magnet_on_string", [SAY("I fish down the side of Grandpa's cushion... and catch a peppermint wrapper! I "
                                   "put it back."), DELAY(0.6, [SOUND("audio/sfx/cushion.mp3")])]),
    ])

# Big painted things that aren't puzzles still answer (round 6): the hanging lantern and the little wall lamp.
# The items a child tries on the lantern (round 12: item coverage; recorded, so they stay as they are)
LIGHT_KEY = SAY("Lights don't have keyholes. And that's way too high up, anyway!")
LIGHT_YOYO = SAY("Throw my yo-yo up at the light? Grandpa would say, \"Tilly!\" Better not.")
LIGHT_DRAWING = SAY("I hold Grandpa's drawing up to the light. The balloons glow! And I can see writing on the "
                    "back...")
# Dec 28 2026 (the independent panel's designer: one more thing in the room that answers a click with its own
# reaction): the lantern sways on its hook when she reaches under it ("I only touch the air under it") and, more
# gently, when she thanks it. Cut from the painting and swung in code (build_lantern_sway.py); stateless, no new line.
SWAY = json.load(open(os.path.join(HERE, "lantern_sway.json")))
SWAY_FULL = list(range(SWAY["columns"]))                       # out to about 5 degrees and settling
SWAY_SOFT = [0, 13, 14, 15, 16, 17, 18, 19, 20]                # the last, smaller swing only
lantern = obj(
    "lantern", "Hanging Lantern", "An old oil lantern hanging from the rafters.",
    # round 5 (the independent panel's polish lead: from the floor point nearest it, (408, 515), she stood on the round
    # door's bottom rim): as far down the floor as it goes under the lantern, the floor crack's lip (536); Dec 28 2026
    # (round 9's polish lead: her raised right hand landed on the door's brass knob): 20 units left, still under the
    # lantern, both hands up over the door's planks, clear of the knob
    370, 22, 76, 150, color="rgba(255, 200, 100, 0.25)", label="Lantern", walk_to=(388, 532, "down"), interactions=[
        I("look", SAY("Grandpa's old lantern. It makes the whole attic glow like honey.")),
        # Dec 28 2026 (round 4: the tiptoes were told, never shown): she goes up on her tiptoes under it, arms high,
        # and the lantern sways in the air she stirs; then she says it, down again, to us
        I("hand", [{**play_pose(steps=[{"sprite_set": "tiptoe", "seconds": 1.3, "at_frame": 3,
                                        "effects": [PLAY_ANIM("lantern_sway", SWAY_FULL, 9)]}],
                                then=[SAY("Even on my tiptoes I only touch the air under it. Grandpa stands on a chair to fill it.")]),
                    "facing": "down"}]),
        I("talk", [SAY("\"Thank you for the light, lantern.\" It came from Grandpa's grandma's farm. It's seen a LOT of rainy days."),
                   DELAY(1.4, [PLAY_ANIM("lantern_sway", SWAY_SOFT, 6)])]),
        U("magnet", SAY("Up on my tiptoes, magnet high... The lantern is metal, but my arm isn't long enough!")),
        U("magnet_on_string", SAY("Fishing for lanterns? Then I imagine Grandpa's face. Nope!")),
        U("little_key", LIGHT_KEY), U("yoyo", LIGHT_YOYO), U("grandpas_drawing", LIGHT_DRAWING),
    ])

wall_lamp = obj(
    "wall_lamp", "Little Brass Lamp", "A shiny little brass lamp on the beam over the door.",
    454, 122, 56, 74, color="rgba(255, 220, 130, 0.25)", label="Lamp", interactions=[
        I("look", SAY("A little brass lamp on the beam over the door. Grandpa shines it with his hanky.")),
        I("hand", SAY("It's up on the beam over the door. Only Grandpa can reach that.")),
        I("talk", SAY("\"Hi, little lamp.\" No answer. Lamps are shy.")),
        U("magnet", SAY("Magnet up, arm up, tiptoes up... and the lamp is still a whole Grandpa too high.")),
        # round 13: its own answers, not the lantern's word for word (the lantern keeps the recorded ones)
        U("magnet_on_string", SAY("Ting! The magnet taps the lamp. It goes on being a lamp.")),
        U("little_key", SAY("The little lamp makes my key shine gold. Pretty! But there's nothing up there to "
                            "unlock.")),
        U("yoyo", SAY("The lamp is right over the door. One wobbly yo-yo and... no. Not today, yo-yo.")),
        U("grandpas_drawing", SAY("In the lamplight the yellow balloon almost disappears. I'd better remember it's there!")),
    ])

# The art over the attic painting. The painting has no magnet, yo-yo, key glint or open door: each is a sprite here,
# hidden when its moment passes (build_paint_edits.py cuts them from the owner's Gemini edits).
# Biscuit's firmer contact shadow on the cushion (round 11: she read as a sticker on it); the peek has the same
LOAF_SHADOW = {"width": round(81 * TROT["loaf_scale"] / 0.22), "height": 11, "opacity": 0.7,
               "color": "rgba(45,25,30,0.8)", "offset_y": -3}
attic_art = [
    prop("window_rain", "Rain on the window", 834, 253, desc="Raindrops racing down the glass.",
         spr=art("window_rain", 140, 140, 8, 8, scale=1)),
    prop("yoyo_on_horse", "The yo-yo on Pepper's nose strap", 561.6, 447.2, spr=art("yoyo_on_horse", 52, 126)),
    # round 21: the door swings: a half-open frame, then open, played once (door_swing.png, build_paint_edits.py),
    # hinged on the ring's LEFT edge, away from its knob (it used to open on its own knob side over the lock panel)
    prop("door_open", "The round door, open", 355.8, 478.1, visible=False,
         spr=art("door_swing", 308, 225, 2, 5, fade_in=0.1, loop=False, grain=False), layer="floor"),   # under Tilly in the doorway
    # the top on the shelf spinning (build_top_spin.py prints this anchor); a piece of the painting, so no grain
    prop("top_spin", "The spinning top, spinning", 182.1, 245.6, visible=False,
         spr=art("top_spin", 66, 62, 12, 8, loop=False, grain=False)),
    prop("magnet_on_shelf", "The magnet on the shelf", 215.6, 274.7, spr=art("magnet_on_shelf", 66, 62)),
    prop("key_glint", "The key glinting in the crack", 388.6, 668.4, spr=art("key_glint", 34, 47), layer="floor"),
    # Dec 28 2026 (the independent panel's player: the raisin secret hid behind a second Hand nothing invited): the very
    # old raisins her Look names lie in the emptied crack where the key was (drawn in code, build_sprites.py), so a
    # curious child sees them and reaches; they stay ("No more raisins for me") once she has eaten one
    # the hanging lantern's sway (build_lantern_sway.py): frame 0 draws nothing, so at rest it is the painting
    prop("lantern_sway", "The hanging lantern", *SWAY["position"],
         spr=art("lantern_sway", SWAY["frame_width"], SWAY["frame_height"], SWAY["columns"], 9, scale=SWAY["scale"],
                 grain=False, sequence=[0])),
    # (round 6: on the splinter at the crack's right lip, painting (608, 672), not floating in the dark)
    prop("old_raisins", "Very old raisins in the crack", 423.8, 635.0, spr=art("old_raisins", 30, 18, scale=1.1),
         layer="floor", visible_when=[ST("floor_crack", "empty")]),
    prop("chest_open", "The toy chest, open", 150.7, 478.1, visible=False, spr=art("chest_open", 310, 197, grain=False)),
    # Grandpa's drawing on the open lid's lining while it is still pinned there (build_lid_drawing.py; the independent
    # panel's round 8: the room showed a bare lid where the close-up has the drawing), shown over chest_open
    prop("lid_drawing_room", "The drawing on the open chest's lid", 150.7, 478.1,
         spr=art("lid_drawing_room", 310, 197, grain=False),
         visible_when=[{"type": "object_visible", "object": "chest_open"},
                       {"type": "object_visible", "object": "balloon_drawing"}]),
    prop("chest_lift", "The toy chest lid popping open", 150.7, 478.1, visible=False,
         spr=art("chest_lift", 310, 197, 3, 6, loop=False, grain=False,
                 frame_sounds={"2": "audio/sfx/sparkle.mp3"})),   # the puff of light, on the lid's last frame   # pops open in a puff of light (no fade: no ghosting)
    # Dec 28 2026 (the independent panel: Pepper jumped as the ride swapped in): the painting is drawn height-fitted,
    # 768 → 540 screen px (0.703125, its 1376 px width cropped 3.75 px each side), so a piece cut out of it lines up
    # only at that scale and at x = painting x * 0.703125 - 3.75; at art()'s 0.6977 both cut-outs sat about 2 px small
    # and 1 px left of the painted Pepper. The ride is drawn as painted (grain=False: build_sprites.py bakes the warm
    # filter into Tilly alone)
    # Dec 28 2026 (the independent panel's round 9 polish lead: hard cuts onto and off the horse): the ride fades in
    # once her standing figure has faded out, and the Pepper-less floor with it (a pose's `also` fades with its figure,
    # GameView), so the painted Pepper never blinks off; it ends on its resting frame (the loop turned to start one
    # frame in and end on frame 0), so as it fades out it lies exactly over the painted Pepper coming back
    prop("pepper_gone", "The empty spot where Pepper stands", PEPPER_X, 543.8, visible=False,
         spr=art("pepper_gone", 347, 295, grain=False, scale=PAINT_SCALE, fade_in=0.25, fade_out=0.25), layer="floor"),
    # Tilly's poses (build_sprites.py): each is drawn where it happens, in her place while she hides
    prop("tilly_ride", "Tilly riding Pepper", PEPPER_X, 600.0, visible=False,
         spr=art("tilly_ride", 467, 415, 12, 6, scale=PAINT_SCALE, grain=False, talk_overlay=MOUTHS["tilly_ride"],
                 sequence=list(range(1, 12)) + [0], fade_in=0.25, fade_out=0.25)),
    # her size is build_walkout_poses.py's (the trot starts from this loaf frame). Rounds 18-19 (Art and Sound): the
    # loaf plays without its half-blink (frames 14-15 read as a cross stare at this size), so she sleeps content
    # all game; her one look up is the peek
    prop("biscuit_loaf", "Biscuit, lying on her cushion", *PEEK["position"],
         spr=art("biscuit_loaf", 318, 320, 20, 2, scale=TROT["loaf_scale"], sequence=LOAF_FRAMES), shadow=LOAF_SHADOW),
    # the loaf's own frames in the loaf's place and size (build_sprites.py), so only her eyes change when it swaps in
    prop("biscuit_peek", "Biscuit opening her eyes to look", *PEEK["position"], visible=False,
         spr=art("biscuit_peek", PEEK["frame_width"], PEEK["frame_height"], PEEK["columns"], PEEK["fps"],
                 scale=PEEK["scale"], loop=False,
                 frame_sounds={str(round(0.75 * PEEK["fps"])): "audio/sfx/mrrp.mp3"}),   # as her eyes open
         shadow=LOAF_SHADOW),
    # Dec 28 2026 (the independent panel's round 4): her yawn, a big pink one, as the line says it (build_yawn.py: her
    # eyes-shut loaf frame with the mouth opened by code), held open through "a big pink yawn", then shut again
    prop("biscuit_yawn", "Biscuit yawning", *PEEK["position"], visible=False,
         spr=art("biscuit_yawn", PEEK["frame_width"], PEEK["frame_height"], 3, YAWN_FPS, scale=PEEK["scale"],
                 loop=False, sequence=YAWN_FRAMES), shadow=LOAF_SHADOW),
    prop("biscuit_peek_slow", "Biscuit opening her eyes to look", *PEEK["position"], visible=False,
         spr=art("biscuit_peek", PEEK["frame_width"], PEEK["frame_height"], PEEK["columns"], PEEK_SLOW_FPS,
                 scale=PEEK["scale"], loop=False,
                 frame_sounds={str(round(0.75 * PEEK["fps"])): "audio/sfx/mrrp.mp3"}),   # as her eyes open
         shadow=LOAF_SHADOW),
    prop("tilly_reach_shelf", "Tilly on the toy chest, reaching up to the shelf", *REACH["position"], visible=False,
         spr=art("tilly_reach_shelf", REACH["frame_width"], REACH_UP["frame_height"], REACH_UP["columns"], REACH["fps"],
                 scale=REACH["scale"], loop=False, fade_in=0.35)),
    # the reach's grin frames, the magnet held to her chest, with her talking mouth (build_pose_talk.py)
    # the reach's first two frames (both hands up and open, before the magnet is in one): spinning the top
    prop("tilly_reach_top", "Tilly on the toy chest, spinning the top", *REACH["position"], visible=False,
         spr=art("tilly_reach_shelf", REACH["frame_width"], REACH_UP["frame_height"], REACH_UP["columns"], REACH["fps"],
                 scale=REACH["scale"], loop=False, sequence=[0, 1], fade_in=0.35, fade_out=0.35)),
    prop("tilly_reach_hold", "Tilly on the toy chest, holding the magnet", *REACH["position"], visible=False,
         spr=art("tilly_reach_hold", REACH["frame_width"], REACH["frame_height"], 3, REACH["fps"],
                 scale=REACH["scale"], fade_out=0.35, talk_overlay=MOUTHS["tilly_reach_hold"])),
    # kneeling on the boards at the pouf's foot (round 12: a contact shadow under her knees, graded to the corner)
    prop("tilly_pet", "Tilly scratching Biscuit behind the ears", *PET["position"], visible=False,
         spr=art("tilly_pet", PET["frame_width"], PET["frame_height"], PET["columns"], PET["fps"],
                 scale=PET["scale"], loop=False),
         shadow={"width": 50, "height": 9, "opacity": 0.75, "color": "rgba(45,25,30,0.8)", "offset_y": -2}),
    prop("tilly_sit", "Tilly sitting in the armchair", 812, 510, visible=False,
         spr=art("tilly_sit", 366, 592, 11, 2, scale=0.215, talk_overlay=MOUTHS["tilly_sit"], fade_in=0.25, fade_out=0.25)),
    # Dec 28 2026 (round 9's polish lead: no shadow under her feet, and a pop from side-on to facing us as it ended): her
    # own contact shadow (the hero's, at her depth by the chest), and she fades out side-on before she fades back in
    # facing us (one figure at a time, GameView), never a cut between the two
    prop("tilly_tug", "Tilly tugging at the chest", 256, 559, visible=False,
         spr=art("tilly_tug", 340, 561, 18, 3, scale=0.231, talk_overlay=MOUTHS["tilly_tug"], fade_out=0.25),
         shadow={"width": 44, "height": 9, "opacity": 0.8, "color": "rgba(66,36,24,0.75)", "offset_y": -3}),   # build_pose_talk.py
    # the yo-yo off Pepper's nose: the tug sheet's reach (frame 0) and its lift (frame 3), turned to face the horse, her
    # hands (measured on the frames: x 4, y 125 and 74) on the yo-yo's disc at (561, 428), her feet on the floor's edge
    prop("tilly_unhook", "Tilly unhooking the yo-yo", *UNHOOK_AT, visible=False,
         spr=art("tilly_tug", 340, 561, 18, 2, scale=UNHOOK_SCALE, flip=True, sequence=[0, 3], loop=False,
                 talk_overlay=MOUTHS["tilly_tug"])),
    prop("tilly_fish", "Tilly fishing in the crack", 423, 627, visible=False,   # the magnet over the dark gap
         # played once and held on its last frame (the key held up): looped, its 21 frames at 3 fps ran out 0.2 s
         # before the 7.2 s step and flashed the first frame, the magnet back down the crack (the pose-end lint)
         spr=art("tilly_fish", 295, 499, 21, 3, scale=0.29, loop=False)),
    prop("tilly_raisin", "Tilly fishing the raisin out of the crack", 413.9, 576.7, visible=False,
         spr=art("tilly_raisin", 386, 332, 7, 2, scale=0.29, loop=False)),
    *[prop(TROT_SEGS[i], "Biscuit trotting after Tilly", *seg["position"], visible=False,
           spr=art(TROT_SEGS[i], seg["frame_width"], seg["frame_height"], seg["columns"], TROT["fps"],
                   scale=TROT["scale"], loop=False,
                   # Biscuit's paws, on the trot's own frame as she lands off the pouf
                   **({"frame_sounds": {"3": "audio/sfx/paw_pats.mp3"}} if i == 0 else {})))
      for i, seg in enumerate(TROT["segments"])],
    prop("tilly_climb", "Tilly climbing into the armchair", 783.0, 598.6, visible=False,
         # Dec 28 2026 (the independent panel's round 7: three frames popped by in the first 0.6 s): 4 fps fills the
         # step's 1 s, and each change on the chair fades one figure out before the next fades in (GameView, 0.25 s)
         # Dec 28 2026 (round 9's polish lead: from the knee up to the seat she jumped most of a body): two in-betweens
         # drawn from her own frames (build_sprites.py), six frames at 6 fps in the same 1 s
         spr=art("tilly_climb", 519, 703, 6, 6, scale=0.274, loop=False,
                 frame_sounds={"5": "audio/sfx/cushion.mp3"}, fade_out=0.25)),   # the cushion as she lands on it
    prop("tilly_climb_down", "Tilly climbing down from the armchair", 783.0, 598.6, visible=False,
         spr=art("tilly_climb_down", 519, 703, 6, 7.5, scale=0.274, loop=False, fade_in=0.25)),
]


# ── 3. the toy chest close-up ────────────────────────────────────────────────────────────────────────────────────
# Seeing the drawing (Look, Hand or Talk) sets drawing_seen and stops both glimmers. The colours are then on screen,
# so make.py prove's goal flag:drawing_seen=true shows a player can find the code (not only guess it).
SEEN_DRAWING = [SF("drawing_seen"), ANIM("balloon_drawing"), ANIM("toy_chest")]
UNPIN_HEAD = "I unpin Grandpa's drawing."
UNPIN = SAY("I unpin Grandpa's drawing. Four balloons in a row, just like the buttons on his lock! I'll take it with me.",
            "drawing_unpin")

balloon_drawing = obj(
    "balloon_drawing", "Grandpa's Drawing", "A crayon drawing of four balloons tied to a little round door.",
    326, 122, 326, 292, color="rgba(255, 255, 220, 0.35)", label="Drawing", animation="glimmer", interactions=[
        # a clue to notice, not the answer: the line points at the balloons, the picture shows the colours
        I("look", [SAY("Grandpa drew our round door with four balloons floating over it, all in a row. Like the "
                        "buttons on his lock!", "drawing_code"), *SEEN_DRAWING, SCORE("drawing", 2)]),
        # taken after a Look has already said the balloons: just the unpinning (round 11: no near-repeat of the Look;
        # the head and tail of the drawing_unpin take)
        # (the BISCUIT code is shown once her last word is said: drawing_taken, its reveal_when)
        # round 19 (the critic): one line, not two halves of one take (the tail "I'll take it with me." is retired)
        I("hand", SEQ(BEAT(SAY(UNPIN_HEAD, "drawing_unpin_head"),
                           ADD("grandpas_drawing"), SHOW("lid_lining"), HIDE("balloon_drawing"), SHOW("bare_lid"), *SEEN_DRAWING, SCORE("drawing", 2)),
                      AFTER(SAY(UNPIN_HEAD), SF("drawing_taken")), in_view=False),
          [F("drawing_seen")]),
        # one smart click lands here, so the pickup carries the clue too; the empty lid (build_lid_lining.py) shows
        I("hand", SEQ(BEAT(UNPIN, ADD("grandpas_drawing"), SHOW("lid_lining"), HIDE("balloon_drawing"), SHOW("bare_lid"), *SEEN_DRAWING, SCORE("drawing", 2)),
                      AFTER(UNPIN, SF("drawing_taken")), in_view=False)),
        I("talk", [SAY("I count the balloons out loud. One, two, three, four! Four balloons, four buttons!",
                        "balloon_drawing_2"), *SEEN_DRAWING]),
    ])

# Dec 28 2026 (the independent panel's round 4: the bare lid still hovered "Grandpa's Drawing" after she took it): once
# the drawing is unpinned the hotspot is the lid itself, with the lines that answered there after the pickup
bare_lid = obj(
    "bare_lid", "Starry Lid", "The inside of the chest lid, painted with stars. The drawing used to hang here.",
    326, 122, 326, 292, color="rgba(255, 255, 220, 0.2)", label="Lid", visible=False, interactions=[
        I("look", SAY("Just stars on the lid now. Grandpa's drawing is in my Items!", "drawing_lid_look")),
        # (round 11: no second "only stars on the lid" after the Look says it; the head of the drawing_lid_talk take)
        I("talk", SAY("\"Thank you, Grandpa!\"", "drawing_thanks")),
        I("hand", SAY("I've already got Grandpa's drawing with me. It's in my Items!", "drawing_have")),
        U("grandpas_drawing", SAY("Pin it back? Nuh-uh. This drawing is coming to the door with me.")),
    ])

teddy_bear = obj(
    "teddy_bear", "Teddy Bear", "A patched-up teddy bear with one button eye.",
    78, 258, 250, 370, color="rgba(180, 120, 70, 0.3)", label="Teddy", interactions=[
        I("look", SAY("Mr. Buttons! He was Grandpa's teddy when Grandpa was little. That's VERY old.", "teddy_look")),
        I("hand", [SAY("I give Mr. Buttons a big hug. Squeak! His tummy squeaks. I'll bring him a cookie later.", "teddy_hug"),
                    DELAY(0.3, [SOUND("audio/sfx/squeak.mp3")])]),
        # round 17: she hears it first (Biscuit's snore, recorded: make_recorded_sfx.py), then says what it was
        I("talk", SEQ(BEAT(SOUND("audio/sfx/cat_snore.mp3"), GIGGLE("teddy")),
                      BEAT(SAY("He whispered something! ...No, that was Biscuit snoring.", "teddy_whisper"), wait=1.2)),
          [F("teddy_said_night")]),
        I("talk", [SAY("\"Night night, Mr. Buttons.\"", "teddy_bear_1"), SF("teddy_said_night")]),
        U("grandpas_drawing", SAY("Look, Mr. Buttons, Grandpa's balloons! His button eye looks very impressed.")),
    ])

toy_boat = obj(
    "toy_boat", "Toy Boat", "A little wooden sailboat with a striped sail.",
    704, 220, 186, 300, color="rgba(220, 220, 255, 0.3)", label="Boat", interactions=[
        I("look", SAY("A little sailboat. Its sail has red and white stripes, like a candy cane.", "boat_look")),
        I("hand", SAY("I sail it across the chest. Whoosh! It lands safely on a sock.", "boat_hand")),
        I("talk", SAY("\"Ahoy, captain!\" The captain is a sock. The sock says nothing.", "boat_talk")),
        U("grandpas_drawing", SAY("I hold the drawing up like a sail. Full speed ahead, captain! To the round door!")),
    ])

# The order of the objects list is the order of the file (hotspots, then close-up things, then the art).
# the chest lid with the drawing gone (the owner's repaint, merged by build_lid_lining.py): its numbers are the ones that script prints
lid_lining = prop("lid_lining", "The chest lid, its drawing taken", 503.9, 443.4, visible=False,
                  spr=sprite("sprites/lid_lining.png", 576, 360, 1, 1, 0, 0.7031, pass_through=True, grain=False, filter="none"))

objects = [round_door, toy_shelf, rocking_horse, floor_crack, toy_chest, biscuit_cat, round_window, armchair,
           lantern, wall_lamp, balloon_drawing, bare_lid, teddy_bear, toy_boat, *attic_art, lid_lining]
# round 17 (Art and Sound): Biscuit lies in the pouf's cool shade, away from the lantern, so her sprites (the loaf, her
# peek and the trot after Tilly) are drawn a touch darker and cooler than painted, like the cushion under her
BISCUIT_SHADE = "brightness(0.88) saturate(0.9) hue-rotate(-6deg)"
for _o in objects:
    if _o["id"].startswith("biscuit_") and _o.get("sprite"):
        _o["sprite"]["filter"] = BISCUIT_SHADE


# ── 4. items, the combination, the colour lock ───────────────────────────────────────────────────────────────────
# pocket(): advkit's item with its art in items/<id>.png (and a built-in icon as a fallback)

# Grandpa's note on the back of his drawing: found by looking at the drawing in her items (pinned in the journal);
# a player who never looks gets it on the win card (WIN_CARD's epilogue)
DREW = ("Grandpa drew our round door with four balloons floating over it, all in a row. Like the buttons on his "
        "lock!")                                                                                       # drawing_code
# Dec 28 2026 (the independent panel's round 5: the room's Look, the pickup and the item's Look each said "like the
# buttons on his lock"): the item's own Look says what she sees up close instead; a caption until its take is in
# (scripts/pending_lines_dec29.json). DREW stays the room's Look and the hints' nudge
DREW_UP_CLOSE = "Grandpa's balloons, up close. Four colors in a row, floating over our little round door."
BACK_NOTE = f"I turn the drawing over. There's writing on the back! {NOTE} ...He knew I'd do it!"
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
     # round 11: a pointer to the back, where his note is (her Look turns it over)
     "description": "Four crayon balloons over a little round door. There's writing on the back!",
     "icon_file": "items/grandpas_drawing.png",
     # Look shows the front big and says what it shows (the balloons, the hint's "look again" lands here), then
     # turns it over once that is said: Grandpa's note on the back (pinned in the journal)
     "examine": [I("look", SEQ(BEAT({"type": "show_closeup", "image": "closeups/grandpas_drawing.webp"},
                                    SAY(DREW_UP_CLOSE)),
                               BEAT({**M(BACK_NOTE), "journal": True}, SF("drawing_turned"), after_voice=True,
                                    wait=0.6), in_view=False))]},
]

combinations = [
    {**combo("magnet", "yoyo", "magnet_on_string",
             "I tie the magnet to the end of the yo-yo string. Double knot. Now it's a fishing rod!",
             voice=V("combine_1")),
     "then": [SCORE("rod", 3)]},
]

DING = "Red, yellow, blue, green... DING! The little round door swings open. I did it!"
FIRST_RED = "The first balloon is red! Then I go right, one balloon at a time."

def key(colour, hex_colour, note=None, label=None):
    """A colour button on the lock; each colour plays its own note."""
    return {"value": colour, "label": label or colour, "color": hex_colour,
            "sound": f"audio/sfx/boop_{(note or colour).lower()}.mp3"}

color_lock = {
    "id": "color_lock",
    "widget_type": "keypad",
    "presentation": "overlay",
    "config": {
        "title": "Puzzle lock",
        # round 11: short for a pre-reader; "left to right" is hers to find (her solve line says it)
        # round 5 (the independent panel's player and designer): the lock named the balloons before any had been seen;
        # until the drawing is seen it says only what the panel is, and the clue's word comes once she has found it
        "prompt": "Four colors, in the right order.",
        "prompt_variants": [{"when": [F("drawing_seen")], "prompt": "Copy Grandpa's balloons!"}],
        # the painted panel's 8 buttons in 8 colours, in the painting's order: red, orange / yellow, pink / green,
        # blue / teal, purple (2 columns, four rows). The painting had two yellows and two blues; round 12's
        # re-review asked for one button per colour, so build_paint_edits.py recolours those two dots on the wall
        # (advkit.edits.recolour_dot) and these keys match them
        "keys": [key("Red", "#d8474a"), key("Orange", "#ec7f45"),
                 key("Yellow", "#f5c842"), key("Pink", "#e86fc0"),
                 key("Green", "#6cbd5c"), key("Blue", "#4a90dc"),
                 key("Teal", "#36c2b4"), key("Purple", "#a46ab2")],
        "solution": ["Red", "Yellow", "Blue", "Green"],
        "fail_text": ["Boop!", "Boop! Boop!"],
        "columns": 2,
        "look": "wood",
        "fail_sound": "audio/sfx/boop_wrong.mp3",
        # with the drawing in her items, the lock shows it above the keys from the first try: the puzzle is finding
        # the drawing and reading it left to right, not remembering four colours (round 10)
        "reference": {"image": "items/grandpas_drawing.png", "when": [HAS("grandpas_drawing")],
                      # the red balloon, leftmost (its centre in items/grandpas_drawing.png, 256x188: (60, 65)), until
                      # the second miss names it red
                      "marks": [{"at": [0.235, 0.35], "radius": 0.1,
                                 "when": [F("lock_pointed"), NF("lock_missed2")]}]},
    },
    "on_solve": [
        SOUND("audio/door_creak.mp3"), SS("round_door", "unlocked"), SHOW("door_open"),
        SCORE("door", 4),
        # the DING, then Grandpa calls up from the kitchen (round 12), if she hasn't set off yet; his note waits for
        # the ending. Round 18 (the critic): her "so proud" beat between them is cut, five celebrations were too many
        SEQ(BEAT(SAY(DING, "door_solved"), DELAY(0.2, [SOUND("audio/sfx/door_chime.mp3")])),
            AFTER(SAY(DING), IF([NF("walking_out")], [GRANDPA("That's my puzzle-solver! The cocoa's on the stove!")]))),
    ],
    # A ladder of misses (round 11): the first gets a word from her; the second, once she has seen the drawing, names
    # the first balloon (FIRST_RED; the hints climb the same rungs: lock_missed, then lock_missed2); the third is
    # on_max_fail's "look again". Only then does the ? give all four colours.
    "on_fail": [IF([F("drawing_seen"), F("lock_missed"), NF("lock_missed2")], [SF("lock_missed2"), SAY(FIRST_RED)]),
                IF([F("drawing_seen")], [SF("lock_missed")]),
                IF([NF("lock_tried")],
                   # round 13: with the drawing held, its picture sits beside the keys: the line points at it
                   [IF([F("drawing_seen"), HAS("grandpas_drawing")],
                       # Dec 28 2026 (the independent panel's round 9: the line read as cut off): the drawing beside
                       # the keys rings its first balloon as she says it (reference.marks, on lock_pointed)
                       [SAY("Hmm... Grandpa's balloons, left to right. The first one is..."), SF("lock_pointed")],
                    [IF([F("drawing_seen")],
                       [SAY("Hmm... I'll go one balloon at a time, starting on the left!")],
                       [SAY("Hmm. I don't know the colors yet. Grandpa hid a clue somewhere!")])]),
                    SF("lock_tried")])],
    "max_attempts": 3,
    # two misses never lock: she points back up the puzzle chain, wherever the player is in it
    "on_max_fail": [IF([F("drawing_seen")],
                       [SAY("Let me look at Grandpa's drawing again. The balloons go from left to right!")],
                       [IF([ST("toy_chest", "open")],
                           [SAY("Guessing is tricky. The toy chest is open now... maybe there's something inside!")],
                           [SAY("Guessing is tricky. The star chest is locked... maybe the shiny thing in the crack "
                                "is its key!")])])],
}


# ── 5. the views ─────────────────────────────────────────────────────────────────────────────────────────────────
# Hints: getHint() returns the LAST one whose conditions hold, so they run from general to specific.
KEY_INSIDE = ST("floor_crack", "key_inside")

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
# DREW (drawing_code) is defined with the items, where the drawing's Look says it
COCOA = "The door is open! I can smell the cocoa from here."                                            # round_door_2
PEPPER = "Pepper, the rocking horse! My yo-yo is hanging off her nose strap. It has a super long string."  # rocking_horse_1n
# recorded for the hints and lock in round 6 (scripts/voice_takes.json)
SPARKLE = "Something is sparkling down in that crack in the floor... I should look!"                    # hint_sparkle
COLOURS = "Red... yellow... blue... green! I press the door's buttons in that order."                   # hint_colours
LOOK_AGAIN = "Let me look at Grandpa's drawing again. The balloons go from left to right!"              # lock_look_again
MISSED = "Wait! There was a drawing in the chest lid. I should look at it!"                             # drawing_missed

attic = {
    "id": "attic",
    "name": "Grandpa's Attic",
    "background_key": "attic",
    # Dec 28 2026 (the polish lead, round 5: 'Grandpa's Attic' bottom right sat on Biscuit's pouf, and on a phone on
    # Tilly's legs beside it): the name goes to the bottom left, bare floor left of the crack
    "name_corner": "left",
    # Dec 28 2026 (the independent panel's player: the "Round Door" hover name sat on the lock's bottom row, the very
    # buttons the puzzle is about): the painted colour panel, part of the door's hotspot, is kept clear of the name
    "hover_clear": [[465, 318, 48, 103]],
    "objects": ["round_door", "toy_shelf", "rocking_horse", "floor_crack", "toy_chest", "biscuit_cat", "round_window",
                "armchair", "window_rain", "yoyo_on_horse", "door_open", "top_spin", "magnet_on_shelf", "key_glint", "old_raisins", "chest_open", "lid_drawing_room",
                "chest_lift", "pepper_gone", "tilly_ride", "biscuit_loaf", "tilly_sit", "tilly_tug", "tilly_unhook", "tilly_fish",
                "tilly_climb", "tilly_climb_down", "tilly_reach_top", "tilly_raisin", "biscuit_trot_a", "biscuit_trot_b", "biscuit_trot_c",
                "lantern", "lantern_sway", "wall_lamp", "biscuit_peek", "biscuit_peek_slow", "biscuit_yawn", "tilly_pet", "tilly_reach_shelf",
                "tilly_reach_hold"],
    # A ladder: each state's first ask is a nudge, the next one the answer (nudge=). The crack comes first: until
    # she has looked at it (crack_seen) the ? points there, not at the magnet and the yo-yo.
    # Every first press points at something concrete, and almost every answer is spoken: a child who can't read
    # leans on the ? button. Lines with a clip get it from audio/voice/voices.json (attach() below) or V(...).
    "hints": [
        H(THINK, voice=V("intro_3")),                                    # (only when nothing below fits)
        H(SHINY, [KEY_INSIDE, NHAS("magnet_on_string"), NF("crack_seen")], voice=V("floor_crack_1"),
          nudge=SPARKLE),
        # one hint per missing tool (the yo-yo's answer is her voiced Look at Pepper)
        H("The red magnet on the shelf! Magnets pick up metal things... like little keys!",
          [KEY_INSIDE, F("crack_seen"), ST("toy_shelf", "has_magnet")],
          nudge=FINGERS, nudge_voice=V("floor_crack_2")),
        H(PEPPER, [KEY_INSIDE, F("crack_seen"), ST("rocking_horse", "has_yoyo")], voice=V("rocking_horse_1n"),
          nudge=FINGERS, nudge_voice=V("floor_crack_2")),
        H("I'll try my magnet on my yo-yo. I can tie them together!",
          [HAS("magnet"), HAS("yoyo")],
          nudge=REACH, nudge_voice=V("floor_crack_6")),
        H("I'll try my fishing rod on the crack. Time to go fishing!",
          [HAS("magnet_on_string"), KEY_INSIDE], nudge=SHINY, nudge_voice=V("floor_crack_1")),
        H("A little key with a star! I'll try it on the toy chest. It has a star too.", [HAS("little_key")],
          nudge=STAR_KEY, nudge_voice=V("little_key_1")),
        H("Here it comes... the magnet is pulling something up!",
          [F("fishing"), KEY_INSIDE],
          nudge="Wiggle, wiggle... hold on tight!"),
        H(MISSED, [ST("toy_chest", "open"), NF("drawing_seen")],
          nudge="The chest is open! I wonder what Grandpa put inside."),
        # the last puzzle stays hers: after the drawing, the hint says how to read it (left to right); the colours
        # themselves only once she has tried the lock and missed
        H(LOOK_AGAIN, [F("drawing_seen"), DOOR_LOCKED], nudge=DREW, nudge_voice=V("drawing_code")),
        # a miss: look again, then the first balloon; a second miss: the first balloon, then all four (round 11)
        H(FIRST_RED, [F("lock_missed"), DOOR_LOCKED], nudge=LOOK_AGAIN),
        H(COLOURS, [F("lock_missed2"), DOOR_LOCKED], nudge=FIRST_RED),
        H("The door is open! I'll go through it and down for cocoa.", [ST("round_door", "unlocked")],
          nudge=COCOA, nudge_voice=V("round_door_2")),
    ],
    "background_file": "backgrounds/attic.webp",
    # lantern, lamp, the rainy window, and the key's glint in the crack (which goes out once she has the key)
    "ambient_lighting": {"flicker": True, "lights": [LANTERN, LAMP, WINDOW, KEY_GLINT]},
    # Dec 28 2026 (the independent panel's critic: her clean cel shading read as a second artist on the gouache): the
    # hero and every drawn sprite warmed a little toward the lantern and softened a touch, with the paper grain
    # (setting.sprite_grain); pieces cut from the painting are drawn as painted (art(grain=False) → filter "none")
    "sprite_filter": SPRITE_WARM,
    # round 17 (Art and Sound): a few dust motes in the lantern's warm glow and the rainy window's cool light, slow
    # and faint (restraint: a handful, never a screensaver)
    "particles": [
        {"kind": "drift", "region": {"x": 330, "y": 60, "width": 240, "height": 230}, "count": 7, "angle": -80,
         "spread": 40, "speed": 5, "sway": 6, "period": [8, 14], "size": [1.2, 2.2], "color": [255, 214, 150],
         "opacity": 0.3},
        {"kind": "drift", "region": {"x": 770, "y": 90, "width": 160, "height": 200}, "count": 4, "angle": 100,
         "spread": 30, "speed": 4, "sway": 4, "period": [9, 15], "size": [1, 1.8], "color": [200, 215, 255],
         "opacity": 0.22},
    ],
    "character": {"x": 488, "y": 640, "facing": "down", "sprite_set": "idle"},
    # open floor only (rule 16): traced 14 units inside the floor mask build_floor.py flood-fills from the painting
    # (the crack, the chest, Pepper, the armchair and the pouf cut out); she shrinks toward the door (depth)
    "walk_area": {
        **floors.walk_area_from_mask(FLOOR_MASK, inset=FLOOR_INSET),
        "depth_scale": {"far_y": 440, "far": 0.64, "near_y": 712, "near": 1},
    },
    "lighting_variants": [
        # round 18 (Art and Sound): the glint's light goes out with the glint at the CLINK, not when the pose ends
        {"when": [{"type": "object_hidden", "object": "key_glint"}],
         "lighting": {"flicker": True, "lights": [LANTERN, LAMP, WINDOW]}, "sprite_filter": SPRITE_WARM},
    ],
}


def _gemini_pictures():
    """The pictures a person made in Gemini, counted from the folders that keep them: every raw
    generation (the true-size `ref_*` pictures attached to prompts are the agent's, not counted, and neither are the
    agent's own Gemini API edits, listed in an imagegen-log.jsonl beside them: round 21). The close-up painting as it
    came is kept in backgrounds/source/ (closeups/grandpas_drawing.webp is cut from the close-up by
    build_drawing_item.py, so it isn't counted: round 16, the builder)."""
    root = os.path.dirname(HERE)
    raw = ["backgrounds/source", "backgrounds/edit_raw", "sprites/raw", "closeups/raw"]
    return sum(1 for d in raw for f in os.listdir(os.path.join(root, d))
               if f.endswith((".webp", ".png", ".jpg")) and not f.startswith("ref_")
               and f"{d}/{f}" not in _agent_pictures())


def _agent_pictures():
    """The pictures the agent made itself through the Gemini API (tools/advkit/imagegen.py logs each one)."""
    root = os.path.dirname(HERE)
    out = set()
    for d, _, fs in os.walk(root):
        if "imagegen-log.jsonl" in fs:
            for line in open(os.path.join(d, "imagegen-log.jsonl")):
                if line.strip():
                    out.add(json.loads(line)["out"])   # relative to the adventure folder
    return out


chest_closeup = {
    "id": "chest_closeup",
    "name": "Inside the Toy Chest",
    "background_key": "chest_closeup",
    "back_label": "Attic",
    "objects": ["balloon_drawing", "bare_lid", "teddy_bear", "toy_boat", "lid_lining"],
    "hints": [
        H("I should look at Grandpa's drawing. I can take it with me, too!",
          nudge=DREW, nudge_voice=V("drawing_code")),
        H(LOOK_AGAIN, [F("drawing_seen")], nudge=DREW, nudge_voice=V("drawing_code")),
        # taken but never turned over: point at the back (Grandpa's note), round 11; round 16 (the veteran): only once
        # the door is open, so a child still at the lock is pointed at the balloons, not at an extra
        H("I'll look at Grandpa's drawing in my Items. There's writing on the back!",
          [HAS("grandpas_drawing"), NF("drawing_turned"), ST("round_door", "unlocked")],
          nudge="Grandpa's drawing is in my Items now... I wonder what's on the back?"),
        H(FIRST_RED, [F("lock_missed")], nudge=LOOK_AGAIN),
        H(COLOURS, [F("lock_missed2")], nudge=FIRST_RED),
    ],
    "background_file": "backgrounds/chest_closeup.webp",
    "on_enter": [SF("chest_visited")],   # for the drawing_missed event below
    # Dec 28 2026 (the independent panel's player: the Mr. Buttons secret hid behind a second "Night night" nothing
    # invited): once she has said goodnight, his button eye winks, a slow warm glint on the button (its centre about
    # (171, 353): painting px (264, 377), cover-fit x * 0.703 - 15, y * 0.9375), until she talks to him again and
    # hears the whisper. No word, no puzzle step: a curious child says goodnight once more
    "particles": [
        {"kind": "twinkle", "region": {"x": 163, "y": 345, "width": 16, "height": 16}, "count": 1,
         "period": [2.8, 4.2], "size": [3.2, 4.2], "color": [255, 240, 205], "opacity": 0.95, "first": 1.2,
         "when": [F("teddy_said_night"), NF("giggle_teddy")]},
    ],
}


# ── 6. the adventure ──────────────────────────────────────────────────────────────────────────────────────────────
metadata = {
    "id": "tilly-and-the-attic-door",
    "title": "Tilly and the Attic Door",
    "description": "Grandpa has turned the little round attic door into a puzzle, and the first cup of cocoa goes to "
                   "whoever opens it. Can you help Tilly find his clues?",
    "tagline": "Grandpa's cocoa is ready, but the attic door is one of his puzzles.",
    "author": "builder",
    "difficulty": "easy",
    "audience": "young",   # the validator holds it to the gentle rules (no deaths)
    "estimated_minutes": 15,
    # what makes it distinct (ADVENTURE_SCHEMA → Tags): chips on its card, later its Steam Workshop tags
    "tags": ["theme: cozy", "theme: one-room escape", "feature: color-code lock", "style: painterly",
             "feature: poses", "theme: no deaths", "style: fully voiced"],
    "showcase": True,   # one of the three Showcase adventures: a small badge on its card
    "version": "1.0",
    # the Community card: keep these honest. No made_by (Dec 28 2026, the independent panel; owner, Dec 20 2026: no
    # maker line on the card): it made the About open "Made by an AI agent, …"; the card reads "Made with Adventure
    # Engine", and made_note says what the agent and the person each did (check-docs' makerBoast holds it)
    "rooms": 1,
    "made_note": "Tilly began as one sentence, given to an AI agent (the prompt is below), which built a rough playable "
                 "draft from it. A person then shaped it over many rounds: notes on every pose and pause, the pictures "
                 "made in Gemini, her two poses, the two songs, and choosing the voices for Tilly and Grandpa. Agents "
                 "wrote the script and the build scripts and tested every change.",
    "cover": "covers/cover.webp",
    # Biscuit on her pouf (about 66% from the cover's top, build_cover.py), held in view on a wide phone card: a
    # background-position of 80% puts her in the upper middle of a short card's band, clear of the title under it
    # (Dec 28 2026, round 4: at 62% an 844x390 card showed the chair's top and cut her off at the band's foot)
    "cover_focus": 58,   # Tilly's face and Biscuit on the pouf (the cover, Dec 28 2026)
    # the cover come alive on hover: filmed live by `node tools/cover-video.mjs adventures/tilly-and-the-attic-door --width 800`
    # (800 px keeps the package under its 10 MB budget)
    "cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"],
    "made_stats_title": "By the numbers",
    # "VOICED" is counted from the built adventure at the end (every line with a take, as voice.py --report counts them)
    "made_stats": [
        {"n": "1", "label": "attic, one round door"},
        {"n": "VOICED", "label": "lines, every one voiced"},
        # Dec 28 2026 (the independent panel's round 9: the count left out the agent's own Gemini pictures, the opening's
        # Grandpa at the lock among them, and the narrator's voice): every picture drawn in Gemini, whoever made it
        {"n": "3", "label": "voices: Tilly, Grandpa and the narrator"},
        {"n": str(_gemini_pictures() + len(_agent_pictures())),
         "label": f"pictures drawn in Gemini ({len(_agent_pictures())} of them by the agent)"},
        {"n": "2", "label": "songs made for it"},
        {"n": str(len(SECRETS)), "label": "secrets to find"},
    ],
    "play_time": "10-20 min",   # a first play; the full-score route replayed with its voices is 11.4 min (Dec 20 2026)
    "difficulty_rating": 2,
    # Dec 28 2026 (the independent panel's round 4: the card named neither the narrator nor who made the pictures):
    # in the house wording the shipped cards share (Halfmoon Ledge's, Follow the Water's)
    "credits": "Voices cast by a person in ElevenLabs: Aspyn (Tilly), Frank Sullivan (Grandpa) and David (the narrator). Music: \"Attic "
               "Door Adventure\" and \"The Secret Round Door\", made for this game. Rain, the applause, the creaks, clicks, purrs and the "
               "rest of the room's sounds: ElevenLabs Sound Effects, made for this game; the footsteps, chimes and the lock's button notes "
               "are made in code. Pictures drawn with Google Gemini. An AI agent laid the foundation: the story, the puzzles, the code and "
               "the picture prompts. People then spent many rounds playing it, judging the art and the staging, sending back what felt "
               "off, and choosing the voices and the music.",
    # the owner's rule (Dec 12): no studio named in public copy, so the prompt's "Sierra-style" reads as the style it meant
    "made_prompt": "A gentle one-room escape room. An early-90s point-and-click style background, easy "
                   "difficulty, just a couple of items and a couple of puzzles.",
    # the visual editor refuses to save into a generated adventure (the next build would wipe the edit)
    "generated_by": "scripts/build_adventure.py",
    # poses checked by eye in the game (tools/preview-hotspots.mjs --pose): the validator's size/anchor check accepts them
    # the colour lock's clue: the soft-lock search's hint trail (and the validator's route voice check) enters the
    # code only once the drawing has been seen, the way a player must
    "lint": {"design_opening": True, "hud_words": True, "locale": "en-US", "pickups": True,  # one spelling: American, as the script is written ("colors")
             # Dec 28 2026: the yo-yo's old take waits for its replacement (scripts/pending_lines_dec29.json)
             "accept": {"unused-voice": {"count": 2, "why": "b5_biscuit_cat_yoyo.mp3 and b5_floor_crack_hand.mp3 kept until the reworded yo-yo and raisin lines are recorded (pending_lines_dec29.json)"},
                        "reworded": {"count": 1, "why": "Grandpa's door hint reworded in round 8 (\"Check the lid, Tilly!\"): a caption until his retake (pending_lines_dec29.json), grandpa_look_up.mp3 kept until then"}},
             "clues": {"color_lock": "drawing_seen=true"},
             # what the clue pictures must show (validate --showcase crops each beside its facts for the panel to read);
             # the round door is still an arch in the drawing: RUNBOOK step 1 (the owner)
             "picture_facts": {"balloon_drawing": ["a round door", "balloons red, yellow, blue, green, left to right"],
                               "item:grandpas_drawing": ["a round door"],
                               "closeups/grandpas_drawing.webp": ["a round door", "balloons red, yellow, blue, green, left to right"]},
             # Ground Rule 27: every line of hers is said over a face with a moving mouth; the armchair's climb up and
             # down are silent (her line starts on tilly_sit's step), so only they are allowed
             "pose_mouth": {"allow": ["tilly_climb", "tilly_climb_down"]},
             "climax_hold": True,   # the walk-out is a locked moment
             # Dec 28 2026 (round 9): every pose ends with her feet where she stands after it (tools/lint/pose-end.mjs)
             "pose_end": True,
             # Dec 28 2026 (the independent panel's player): Look on the locked door opens the lock once her line is
             # said ("I have to press four of them"), as Move does; a child's first click on it should open it
             "widget_verb": {"round_door": "her Look ends on pressing the buttons, so the lock opens after her line"},
             # both secrets are deeds a curious player looks for, never on the winning route (route-check fails one)
             "secrets_off_route": True,
             # the crack's lip, where she kneels to fish, is cut out of the floor: she steps 77 units up from her spot
             "walk_shuffle": {"floor_crack": "the fishing kneel is on the crack's lip, off the floor; she steps there and back (FISH_AT)"},
             "pose_fit": {
        "tilly_raisin": "kneels over the crack: shorter than standing, anchored on the crack's edge where she leans",
        "tilly_fish": "kneels at the crack's lip; the floor is cut away there, so she steps up from her walk_to to the kneel's knees (FISH_AT, a from_here traverse), kneels, stands up in the same place and steps back",
        "tilly_reach_shelf": "stands on the closed toy chest under the shelf: her feet on the lid, above her walk_to on the floor in front of it, at her size there (true-size reference)",
        "tilly_reach_top": "the reach's first two frames, both hands up at the top, up on the same chest at the reach's own anchor",
        "tilly_ride": "the ride is the whole horse with her on it, drawn over the painted Pepper (taller than she is); she fades into it from the rocker's front tip",
        "tilly_reach_hold": "the reach's last frames, the magnet held to her chest, up on the same chest at the reach's own anchor",
        "tilly_pet": "kneels against the pouf's front (shorter than standing); the floor stops at the pouf's left side, so she steps right from her walk_to to the kneel's feet (a from_here traverse) and kneels where her hand reaches Biscuit's ear",
        "tilly_climb": "climbs onto the armchair: the frame holds her reach up the seat, anchored at the chair, off the floor",
        "tilly_climb_down": "the climb in reverse, on the armchair",
    }},
}

ITEM_TIP = "Ooh, that went in my Items! I pick one, then pick something in the room to try it."

def VOICED_POOL(p):
    """Every catch-all as {text, voice} once its take is in audio/voice/voices.json (batch r27, Dec 27 2026: all 28)."""
    if isinstance(p, dict):
        return {k: VOICED_POOL(v) for k, v in p.items()}
    if isinstance(p, list):
        return [VOICED_POOL(x) for x in p]
    return {"text": p, "voice": VOICES[p]} if p in VOICES else p

setting = {
    "initial_view": "attic",
    "ambient_text": "Rain pitter-patters on the roof. Somewhere downstairs, a kettle whistles.",
    "room_style": {"background_color": "#2a1f2e", "wall_color": "#6b4a36", "floor_color": "#8a5a3a"},
    "sounds": {"item_pickup": "audio/pickup.mp3", "combine": "audio/combine.mp3", "win": "audio/win_applause.mp3",
               "score": "audio/score.mp3"},
    "ambient_audio": "audio/attic_rain.mp3",
    # her own catch-all lines, so no click falls through to the engine's generic ones
    "fallbacks": VOICED_POOL({
        # round 18 (the AI Agent, the skeptic): no {object} or {item} in any catch-all, so each can carry a recorded
        # voice ({text, voice}) once the owner records them (RUNBOOK); the talk lines no longer repeat the
        # thing-doesn't-answer joke the voiced talk lines already make
        "hand": ["I give it a wiggle. Nothing happens.", "I poke it. Boop. Nothing.",
                 "Hmm. It doesn't do anything when I touch it."],
        # round 19 (the critic, the casual player): a joke that lands, and no reaction the picture doesn't show
        "talk": ["I ask it for the door's colors. It keeps the secret.", "\"Psst!\" No answer. Wrong listener.",
                 "Grandpa says everything up here has a story. Not this one, I guess."],
        # round 12: "I can't go in there" read oddly on the cat
        # round 17: no {object} here (names read oddly mid-sentence); the way out is always the round door
        # round 19 (the critic): not a copy of Biscuit's voiced move line
        "move": ["Bonk! Not that way. Grandpa's round door goes down to the cocoa.",
                 "That's not a door. The door is the round one!"],
        "use_item": ["Hmm. That doesn't do anything there.", "Nope! That's not what it's for.",
                     "Those two don't go together."],
        "empty": {   # clicks on nothing
            "look": ["Nothing special there. Just attic. And some dust bunnies.", "Nothing there. Just the rain going pitter-patter.",
                     "I look and look. Nope, nothing."],
            "hand": ["I wave at nothing. Hi, nothing!", "My hand finds only air.", "Nothing there to grab."],
            "talk": ["\"Hello?\" The attic is quiet. Just the rain.", "\"Anybody there?\" Just me and the raindrops."],
            "use_item": ["There's nothing there to use it on.", "I need to use it ON something!"],
        },
        "self": {    # clicks on Tilly
            "look": ["That's me! Tilly. I have very good pigtails.", "That's me. Freckles and all."],
            "hand": ["I give myself a big hug.", "I tickle myself. Hee hee!"],
            "talk": ["\"Hi, Tilly!\" Hi, me!", "I tell myself a joke. I laugh. It was a good one."],
            "use_item": ["I don't need that on me. I need it on something!"],
        },
    }),
    "max_score": 20,   # the stars on the way out (the attic secrets are their own tally, never the score)
    "score_format": "{score} of {max} stars!",
    # round 21 (the Game Designer): the secrets are counted during play, not only on the end card: the chip at the top
    # left counts them from the first one found (the engine's own count: {secrets} of {secrets_total})
    "status_line": [{"when": [ANY(*[F(f) for f in SECRET_FLAGS])], "text": "Secrets: {secrets} of {secrets_total}"}],
    # secrets for replay (owner, Dec 21 2026; a kids' game has one or two): two funny extras off the way out; the win
    # card says how many, and names only the ones found. Read from flags the game already sets; each twinkles as found
    "secrets": SECRETS,
    # round 13: a child didn't find the Items tab; it pulses (with the new thing's picture) every time she gets one,
    # and the first tip says what to do with it (never which side: the tray moves, into the letterbox or to either edge)
    "item_tab_pulse": "every",
    # Dec 27 2026: said in her voice (batch r27), and worded for a mouse and a touch screen alike ("pick", not "click")
    "item_tip": {"text": ITEM_TIP, **({"voice": VOICES[ITEM_TIP]} if ITEM_TIP in VOICES else {})},
    "subtitle_scale": 1.2,   # a little bigger for beginner readers (round 6)
    # round 16 (Art and Sound, the skeptic: "a clean cartoon sticker on a gouache room"): paper grain on her and every
    # sprite, inside the outlines and lit like the room (0.35 already reads dirty on her face at 1920)
    # round 22: not on the pieces cut from the painting itself (the open chest and door, the empty lid, Pepper's empty
    # spot): they carry the gouache already, and the grain on top read as a stippled patch on the lid's flat blue
    "sprite_grain": 0.3,
    # Dec 28 2026 (the independent panel's director: Grandpa's captions sat on her boots by the crack): the line keeps
    # off her whole drawn figure, as in the other showcases (client/src/subtitleBand.ts)
    "subtitle_avoid": True,
    "subtitle_style": "soft",   # outlined words over the room, no dark box (owner: the band covered her); bigger for beginner readers
    "music": "audio/music_attic.mp3",   # the owner's "Attic Door Adventure", looped (make_music.py)
    # owner: lower, under her voice. Dec 28 2026 (the independent panel's director: at 0.2 the theme read as a far radio
    # under the rain bed, about -34 heard): 0.3, still under her voice on the loudness table (advkit/audio.py --check)
    "music_volume": 0.3,
    # owner, Dec 5 2026: from the very beginning, to set the mood (under the wake fade-in and her opening lines, at
    # 0.2 it sits well under her voice); it fades as she walks out, so the win music (setting.sounds.win) plays on its
    # own under the end card
    "music_when": [NF("walking_out")],
    "wake": {"hold_seconds": 0.2, "fade_seconds": 3.5},   # owner: the attic fades in slowly out of black (3-4 s)
    "simple_verbs": True,
    "verb_nudge": False,
}

# Passwords (ADVENTURE_SCHEMA → Passwords): friendly toy words a grown-up can type, shown when she gets there (round
# 13: once the moment is over, worded for the grown-up). Each state is the game as a player leaves it after the
# shortest route there, replayed through the real engine (advkit.adventure.password_from_route; made at the end, from
# the finished adventure), never a hand-typed list: a puzzle change changes the codes' states with it. Proven to the
# win: softlock-search --from-password <id> --goal win (make.py prove).
ROUTE_KEY = [{"do": "interact", "obj": "rocking_horse", "verb": "hand"},
             {"do": "interact", "obj": "toy_shelf", "verb": "hand"},
             {"do": "combine", "a": "magnet", "b": "yoyo"},
             {"do": "interact", "obj": "floor_crack", "verb": "use_item", "item": "magnet_on_string"}]
ROUTE_DRAWING = ROUTE_KEY + [{"do": "interact", "obj": "toy_chest", "verb": "use_item", "item": "little_key"},
                             {"do": "interact", "obj": "balloon_drawing", "verb": "hand"},
                             {"do": "back"}]
PASSWORDS = [
    ("key", "I fished the little key out of the crack!", "PEPPER", ROUTE_KEY, [F("key_caught")]),
    ("drawing", "The chest is open, and Grandpa's drawing is in my Items!", "BISCUIT", ROUTE_DRAWING,
     [F("drawing_taken")]),
]

TILLY = {"frame_width": 307, "frame_height": 545, "scale": 0.293}
character = {
    "sprite_sets": {
        # her mouth over whichever idle frame shows (round 6: the old four-mouth `talk` set was the straight frame only,
        # so a line begun on the lean or the head tilt swapped her whole head): build_pose_talk.py
        "idle": {"file": "sprites/tilly_idle.png", "columns": 16, "rows": 1, "frame_rate": 2, "directions": ["down"],
                 **TILLY, "talk_overlay": MOUTHS["tilly_idle"]},
        # six frames, feet planting on 0 and 3 where the engine plays her steps (build_sprites.py, the agent guide's
        # "Walking: the standard method"). Footfall = walk_speed x 3 / frame_rate = 130 x 3 / 7.5 = 52 units, her art's
        # own stride (132 raw px x 0.39), so the planted foot holds still on the boards; 2.5 steps a second, a child's pace
        "walk": {"file": "sprites/tilly_walk.png", "columns": 6, "rows": 1, "frame_rate": 7.5, "directions": ["right"],
                 "frame_width": 223, "frame_height": 411, "scale": 0.39},
        # from behind, walking away (the walk-out through the round door)
        "walk_away": {"file": "sprites/tilly_walk_away.png", "columns": 6, "rows": 1, "frame_rate": 7,
                      "directions": ["up"], "frame_width": 215, "frame_height": 403, "scale": 0.39},
        # Dec 28 2026 (round 4): up on her tiptoes, arms high, hands empty (the shelf reach's first four frames,
        # build_pose_talk.py), played on her where she stands. Its scale is the reach's (0.2364, drawn on the chest at
        # her size at the shelf's walk_to) over the floor's depth there, so she is the same girl at any depth
        "tiptoe": {"file": "sprites/tilly_tiptoe.png", "columns": 4, "rows": 1, "frame_rate": 5, "directions": ["down"],
                   "loop": False, "frame_width": 297, "frame_height": 607, "scale": TIPTOE_SCALE},
    },
    **TILLY,
    # Dec 28 2026 (the independent panel's critic: warm the shadows toward the lantern): a warm umber, not a cool plum
    "shadow": {"width": 52, "height": 11, "color": "rgba(66,36,24,0.75)", "opacity": 0.85, "offset_y": -4},
    "walk_speed": 130,   # set first, for the room (about 6 s across the floor); then frame_rate for the feet
    "lip_sync": "always",
    # Ground Rule 27 (the hero always talks on screen): she turns to us for every line of hers, mid-walk included
    "talk_facing": "camera",
    # her shoes on the bare floorboards (make_sfx.py, tools/sfx.py footstep surface "wood")
    "footsteps": {"sounds": [f"audio/steps/wood_step_{i}.mp3" for i in range(1, 7)], "volume": 0.35},
}

# ── the opening cinematic (setting.intro_scenes, about 22 s; owner, Dec 16 2026: every game opens on what happened;
# Dec 19 2026: "a good 20 to 30 second narrated intro, multi-scene", Follow the Water's the model) ─────────────────
# Gentle, for a young child: the attic painting and the room's own sprites, and one new picture (Dec 28 2026, the
# owner's go: Grandpa setting the lock), in three shots, with four short lines of back story for the platform narrator
# (warm and gentle here; recorded in David's voice, audio/voice/intro_narr_0N.mp3; NARR is with the helpers).
#   1. The lead-in: close on the round window, rain running down it, the camera drifting down over the patchwork
#      chair to Biscuit asleep on her pouf (a soft snore): where, when, and the door Tilly has wondered about all week.
#      Dissolves into
#   2. Grandpa at the round door, pressing a colour button with a mug of cocoa in his other hand, as his lock clicks
#      shut (a tiny shake, a twinkle on the buttons) and his steps creak off down the stairs: a new picture
#      (backgrounds/intro_grandpa_lock.webp), the camera easing in on him. It dissolves, onto the same door in the
#      same place in the frame, into
#   3. the camera pulling back to the whole attic as Tilly walks over from the window (she was up here all along), at
#      her own pace and step sounds, and stops where play starts her (attic's character spot), facing us, while the
#      narrator hands over to her. It lands on the attic with transition "cut", so the room and her spoken opening
#      start from the same picture. Her own lines say the premise (the puzzle, the cocoa), so the narrator doesn't.
# Sounds: the attic's rain, Biscuit's snore, lock_click and the stairs near and far (recorded, make_recorded_sfx.py), the sparkle, her wood
# steps. The card already named the game, so no title card.
INTRO_LINES = [   # (clip, text): the batch file and the intro read the same words
    # Dec 27 2026 (the polish review, round 2): line 3 said "Grandpa locks the round door" over a shot of the door
    # alone (no Grandpa art exists, and no new picture is made for the opening); it now says what the shot shows and
    # the sounds tell: the door is locked, and he creaks off down the stairs (re-recorded in David, intro_narr_03b)
    ("intro_narr_01", "A rainy evening at Grandpa's house."),
    ("intro_narr_02", "All week, Tilly has wondered what is behind the little round door in the attic."),
    # Dec 28 2026 (the independent panel, round 5: he "creaks off downstairs" while shot 2 still held him at the
    # lock): the same take cut in two at its pause (scripts/narrator_takes.json, no new recording); shot 2 ends on
    # "locked," and dissolves onto the attic's empty door as "and Grandpa creaks off downstairs" is said over it
    ("intro_narr_03c", "Click! The round door is locked,"),
    ("intro_narr_03d", "and Grandpa creaks off downstairs."),
    ("intro_narr_04", "Now it's just Tilly, Biscuit, and the rain."),
]
NL = [NARR(c, t) for c, t in INTRO_LINES]
_ROOM_SPRITES = []      # the attic's sprites as play starts, so the cut to the room changes nothing
for _oid in ("window_rain", "yoyo_on_horse", "magnet_on_shelf", "key_glint", "biscuit_loaf"):
    _o = next(o for o in objects if o["id"] == _oid)
    _sp = _o["sprite"]
    _s = {"file": _sp["file"], "frame_width": _sp["frame_width"], "frame_height": _sp["frame_height"],
          "columns": _sp.get("columns", 1), "frame_rate": _sp.get("frame_rate", 0), "scale": _sp["scale"],
          "at": [_o["position"]["x"], _o["position"]["y"]]}
    if _sp.get("sequence"):
        _s["frames"] = _sp["sequence"]
    if _sp.get("filter"):
        _s["filter"] = _sp["filter"]
    _ROOM_SPRITES.append(_s)
# Dec 28 2026 (the independent panel: mid-dissolve two round doors, two button panels and Pepper's head ghosted over
# Grandpa): the pull back starts on the attic's door exactly where, and as big as, Grandpa's door ends scene 2. The
# brass rims measured with cv2.HoughCircles on the paintings (1376x768, cover-fit into 960x720 as the intro draws them:
# x * 0.703 - 3.75, y * 0.9375): Grandpa's door (455.4, 429.0) r 209.5 → (316.5, 402.2) r 147.3; the attic's door
# (558.6, 391.8) r 104.8 → (389.0, 367.3) r 73.7. Scene 2 ends at zoom 1.15, x 60, y -10, which puts his door's centre
# on screen at (223.0, 420.0), r 169.4; the attic's door lands there at zoom 169.4 / 73.7 and the pan that solves
# (389.0 - 480 - x) * zoom + 480 = 223.0 and (367.3 - 360 - y) * zoom + 360 = 420.0. The panels do not line up (round 8,
# measured from the buttons: Grandpa's grid centre sits 1.55 radii right of and 0.19 radii below his door's centre, the
# attic's 1.36 right and 0.02 below, and his buttons are 0.20 radii apart, the attic's 0.22), so the dissolve is short.
_GP_END = {"zoom": 1.15, "x": 60, "y": -10}              # scene 2's last frame (the dissolve's outgoing picture)
def _door_match():
    gp_u, gp_r = (455.4 * 1.40625 - 7.5) / 2, 209.5 * 1.40625 / 2
    gp_v = 429.0 * 0.9375
    at_u, at_v, at_r = (558.6 * 1.40625 - 7.5) / 2, 391.8 * 0.9375, 104.8 * 1.40625 / 2
    z0 = _GP_END["zoom"]
    sx, sy, R = (gp_u - 480 - _GP_END["x"]) * z0 + 480, (gp_v - 360 - _GP_END["y"]) * z0 + 360, gp_r * z0
    z = R / at_r
    return {"zoom": round(z, 3), "x": round(at_u - 480 - (sx - 480) / z, 1), "y": round(at_v - 360 - (sy - 360) / z, 1)}
_DOOR_SHOT = _door_match()                               # about zoom 2.3, x 20.8, y -18.8
_WALK = character["sprite_sets"]["walk"]
_IDLE = character["sprite_sets"]["idle"]
_START = (488, 640)                                      # the attic's character spot
# round 21 (the critic): she used to walk in from the left edge, as if up some stairs there, which left a child
# asking why she can't go back down them. She has been up here all along, watching the rain at the round window
# (shot 1 starts there): she walks over from the window side, out of frame until the camera pulls back
_WALK_FROM = (705, 624)
# Her size in the room where she stands (the attic floor's depth_scale, as the engine's depthScaleAt reads it): the
# opening walks her at these sizes and gives her the room's shadow, so nothing about her changes at the cut into play
# (owner, Dec 21 2026: her size jumped at the hand-over)
def _depth_at(y):
    ds = attic["walk_area"]["depth_scale"]
    t = max(0.0, min(1.0, (y - ds["far_y"]) / (ds["near_y"] - ds["far_y"])))
    return round(ds["far"] + t * (ds["near"] - ds["far"]), 4)
_K_FROM, _K_START = _depth_at(_WALK_FROM[1]), _depth_at(_START[1])
# the hero's shadow as CharacterSprite draws it: an ellipse of character.shadow's width x height (screen px, times
# the depth size), its colour solid to 40% of the radius and fading out at the edge, centred offset_y below her feet.
# Drawn at 2x into sprites/intro_shadow.png and placed by its bottom centre (screen y = 0.75 x authoring y).
_SH = character["shadow"]
def _intro_shadow():
    from PIL import Image
    import numpy as _np, re as _re
    W, H = _SH["width"] * 2, _SH["height"] * 2
    r, g, b, a = [float(v) for v in _re.findall(r"[\d.]+", _SH["color"])]
    yy, xx = _np.mgrid[0:H, 0:W]
    d = _np.sqrt(((xx + 0.5 - W / 2) / (W / 2)) ** 2 + ((yy + 0.5 - H / 2) / (H / 2)) ** 2)
    alpha = _np.clip(_np.where(d <= 0.4, 1.0, (1.0 - d) / 0.6), 0, 1) * a * 255
    px = _np.dstack([_np.full((H, W), c) for c in (r, g, b)] + [alpha]).round().astype(_np.uint8)
    out = os.path.join(os.path.dirname(HERE), "sprites", "intro_shadow.png")
    Image.fromarray(px, "RGBA").save(out, optimize=True)
    return {"file": "sprites/intro_shadow.png", "frame_width": W, "frame_height": H, "columns": 1, "frame_rate": 0,
            "scale": 0.5, "opacity": _SH.get("opacity", 0.6)}
def _shadow_y(y, k):      # authoring y of the shadow's bottom centre for feet at y, size k
    return round(y + ((_SH.get("offset_y", 0) + _SH["height"] / 2) * k) / 0.75, 2)
_WALK_S = round(((_WALK_FROM[0] - 488) ** 2 + (_WALK_FROM[1] - 640) ** 2) ** 0.5 / 130, 2)   # her walk_speed (130)
_STEP = 3 / _WALK["frame_rate"]                          # a footfall every 3 frames (plants on 0 and 3)
# The rain bed under the opening: a looped `sounds` entry, so it carries its own volume (a scene's `loop` plays at the
# intro mixer's 0.7, about -23.5 LUFS as heard: too hot for a bed, whose range is -40 to -28). 0.3 lands it near -31.
_INTRO_RAIN = {"file": "audio/attic_rain.mp3", "loop": True, "volume": 0.3}
_HOLD_DOOR = 1.8                                         # shot 3 holds the empty door through the dissolve
_WINDOW_SHOT = {"zoom": 2.2, "x": 250, "y": -190}        # the round window, rain on the glass
_POUF_SHOT = {"zoom": 2.0, "x": 230, "y": 160}           # the patchwork chair and Biscuit asleep on the pouf
INTRO = [{
    "background": "backgrounds/attic.webp",
    "fade_in": 1.5,
    # the attic theme under the narrator from the first shot (owner, Dec 21 2026), at the room's own music_volume, so
    # the room carries the same track on at the same level when play starts
    "music": "audio/music_attic.mp3", "music_volume": setting["music_volume"],
    "camera": {"from": _WINDOW_SHOT, "to": _POUF_SHOT, "seconds": 9.5},
    "ambient_lighting": attic["ambient_lighting"],
    "sprites": _ROOM_SPRITES,
    "effects": [
        {"type": "particles", "motion": "fall", "area": [792, 92, 84, 120], "count": 26, "color": [200, 215, 245],
         "size": 1.4, "alpha": 0.55, "speed": 140},                          # rain past the round window
    ],
    "sounds": [_INTRO_RAIN,
               {"file": "audio/sfx/cat_snore.mp3", "cue": "line:2", "delay": 1.6, "volume": 0.5}],   # Biscuit, asleep
    "lines": [{**NL[0], "pause": 1.4}, {**NL[1], "pause": 0.6}],
    "hold": 10.5, "tail": 0.8, "transition": "dissolve", "transition_seconds": 1.6,
}, {
    # Dec 28 2026 (the owner's go, after the independent panel: "Grandpa locking the door is told, never shown"; the
    # Dec 22 rule: an opening shows new pictures and lands on the room last): Grandpa himself at the round door,
    # pressing the colour lock with a mug of cocoa in his other hand (backgrounds/intro_grandpa_lock.webp, one Gemini
    # picture, scripts/prompts/pictures.json), a slow push in on him and the buttons; it dissolves into the attic's own
    # door shot (the same door, the same place in the frame), and the pull back hands over to her
    "background": "backgrounds/intro_grandpa_lock.webp",
    # Dec 28 2026 (the independent panel's round 3: an 8 s still of him "creaking off" while he stood there): the
    # line starts at once, so "Click!" lands on the bolt; since round 5 the scene ends on "locked," (about 3.1 s) and
    # dissolves over 1.8 s onto the attic's own door with no one at it as "and Grandpa creaks off downstairs" is said
    # and his steps go down the stairs: he is gone as the words say.
    # Round 5: the scene ends on "locked," (about 3.1 s), the push in with it; the creaks go with the next shot
    "camera": {"from": {"zoom": 1.0, "x": 0, "y": 0}, "to": _GP_END, "seconds": 3.1},
    "effects": [
        {"type": "particles", "motion": "fall", "area": [862, 40, 86, 150], "count": 18, "color": [200, 215, 245],
         "size": 1.4, "alpha": 0.5, "speed": 140},                          # rain past the round window, top right
        {"type": "shake", "amount": 2, "cue": "line:1", "delay": 0.62, "until": 0.9},   # the lock's bolt (0.64 s into lock_click)
        {"type": "particles", "motion": "twinkle", "area": [478, 314, 72, 176], "count": 9, "color": [255, 238, 170],
         "size": 2.2, "alpha": 0.8, "cue": "line:1", "delay": 0.25},       # the colour buttons twinkle: a puzzle
    ],
    "sounds": [_INTRO_RAIN,
               {"file": "audio/sfx/lock_click.mp3", "cue": "line:1", "volume": 0.4},   # heard ~-25, mid effect range
               {"file": "audio/sfx/sparkle.mp3", "cue": "line:1", "delay": 0.35, "volume": 0.7}],
    # round 8 (the independent panel's polish lead: "Click! The round door is locked," came up while shot 1's attic
    # was still mostly on screen, Grandpa a ghost): the line waits 1.1 s, past the 1.6 s dissolve's midpoint; the bolt's
    # shake, sparkle and click are cued on the line, so they move with it
    "lines": [{**NL[2], "pause": 1.1}],
    # round 8 (the independent panel: mid-dissolve two lock panels 50 px apart and his ghost over Pepper): the doors
    # are matched (_DOOR_SHOT), but the panels sit at a different place beside the door in the two paintings, so no
    # camera matches both; the cross-fade is 0.6 s, so the doubled panel is never held
    "hold": 4.5, "tail": 0.0, "transition": "dissolve", "transition_seconds": 0.6,
}, {
    "background": "backgrounds/attic.webp",
    # round 5: the empty door holds while he "creaks off downstairs" (the dissolve and the line), then pulls back
    "camera": {"from": _DOOR_SHOT, "to": {"zoom": 1.0, "x": 0, "y": 0}, "seconds": 2.8, "delay": _HOLD_DOOR},
    "ambient_lighting": attic["ambient_lighting"],
    "sprites": _ROOM_SPRITES + [
        {**_intro_shadow(), "size": _K_FROM, "at": [_WALK_FROM[0], _shadow_y(_WALK_FROM[1], _K_FROM)],
         "move": {"to": [_START[0], _shadow_y(_START[1], _K_START)], "size": _K_START, "seconds": _WALK_S, "delay": _HOLD_DOOR}},
        {"file": _WALK["file"], "frame_width": _WALK["frame_width"], "frame_height": _WALK["frame_height"],
         "columns": _WALK["columns"], "frame_rate": _WALK["frame_rate"], "scale": _WALK["scale"],
         "size": _K_FROM, "at": list(_WALK_FROM), "move": {"to": list(_START), "size": _K_START, "seconds": _WALK_S, "delay": _HOLD_DOOR},
         "flip": True,
         "until": _HOLD_DOOR + _WALK_S, "fade": 0.05},
        {"file": _IDLE["file"], "frame_width": _IDLE["frame_width"], "frame_height": _IDLE["frame_height"],
         "columns": _IDLE["columns"], "frames": [0], "frame_rate": 0, "scale": _IDLE["scale"],
         "size": _K_START, "at": list(_START), "delay": _HOLD_DOOR + _WALK_S, "fade": 0.05},
    ],
    # Grandpa going down: his first steps near, then the stairs further down through the floor (recorded in
    # ElevenLabs, make_recorded_sfx.py), under "and Grandpa creaks off downstairs" and the empty door
    "sounds": [_INTRO_RAIN,
               {"file": "audio/sfx/stair_creak.mp3", "cue": "line:1", "delay": 0.5, "volume": 0.6},       # on "creaks off"
               {"file": "audio/sfx/stair_creak_far.mp3", "cue": "line:1", "delay": 2.2, "volume": 0.45}]
              + [{"file": f"audio/steps/wood_step_{i % 6 + 1}.mp3", "delay": round(_HOLD_DOOR + 0.15 + i * _STEP, 2), "volume": 0.8}
                 for i in range(int(_WALK_S / _STEP))],
    "lines": [{**NL[3], "pause": 0.2}, {**NL[4], "pause": 0.6}],
    "hold": 4.4, "tail": 0.5, "transition": "cut",
}]
setting["intro_title"] = False      # the card already named the game: the intro opens on the rain
setting["intro_scenes"] = INTRO

# The opening is the room itself: her three intro lines, voiced, one sequence beat by beat. The first two hold clicks
# (the premise must be heard); the third plays while she can already click.
phases = [{
    "id": "attic",
    "name": "In the attic",
    # each line follows the last once its voice has finished (after_voice) plus a short breath (the 0.35 s a queued
    # line would wait), so nothing is timed to a clip's length
    "on_enter": [SEQ(
        # her first line as the attic finishes fading in (wake fade 3.5 s)
        BEAT(SAY("I'm Tilly, and this is Grandpa's attic. It's the best room in the whole house.", "intro_1", lock=True),
             wait=3.0),
        BEAT(SAY("Grandpa turned the attic door into a puzzle! He says if I can open it, the first cocoa is mine.",
                 "intro_2", lock=True), after_voice=True, wait=0.35),
        BEAT(SAY("He hid clues all over the attic. Okay, Tilly. Think!", "intro_3"),   # unlocked: play starts
             after_voice=True, wait=0.35),
    )],
}]

IDEA = "Ooh! What if I tie my magnet to my yo-yo?"
events = [{
    "id": "combine_idea",
    "description": "She has tried the magnet and the yo-yo at the crack: 20 s later, the idea, said once",
    # the idea is the child's to have: after trying BOTH at the crack (each fails its own way: "a long string...",
    # "something that grabs metal") she gets 20 s to put them together herself before she says it; otherwise 45 s
    # of holding both (combine_idea_late). Never straight after the second try (round 10: it gave the aha away).
    "trigger": ALL(HAS("magnet"), HAS("yoyo"), F("magnet_tried_crack"), F("yoyo_tried_crack"), NF("idea_said")),
    # ambient (round 6: the 45 s wait kept the magnet's autosave and the code banner waiting 49 s; a nudge, so a
    # save need not wait for it, and a restore may drop it)
    "effects": [DELAY(20, [IF([HAS("magnet"), HAS("yoyo"), NF("idea_said")], [SF("idea_said"), SAY(IDEA)])], ambient=True)],
}, {
    "id": "combine_idea_late",
    "description": "She has held the magnet and the yo-yo for 45 s without trying them together",
    "trigger": ALL(HAS("magnet"), HAS("yoyo")),
    "effects": [DELAY(45, [IF([HAS("magnet"), HAS("yoyo"), NF("idea_said")], [SF("idea_said"), SAY(IDEA)])], ambient=True)],
}, {
    "id": "sparkle_nudge",
    "description": "Round 19 (the casual player): a child who wanders for 40 s without finding the crack hears her "
                   "point at it (the attic's first hint nudge, already voiced); 20 s before the kettle. The 40 s only "
                   "makes it due (sparkle_due); sparkle_say says it",
    "trigger": ALL(INV("attic")),
    "one_shot": True,
    "effects": [DELAY(40, [SF("sparkle_due")], ambient=True)],   # a nudge: nothing waits for it
}, {
    # Dec 27 2026 (the polish review, round 2): the nudge read asking_grandpa once at 40 s and was dropped for good if
    # Grandpa was answering then, the child who most needed it. Now it waits: a repeatable event, so when the talk ends
    # (or anything else that held it back clears) its trigger holds again and it fires; sparkle_said stops it after
    # once. The short delay lets Grandpa's line finish first (a timed line also waits for the line being said)
    "id": "sparkle_say",
    "description": "The sparkle nudge, once it is due and nothing holds it back: not while Grandpa answers, not once "
                   "the crack is found or she is walking out",
    "trigger": ALL(F("sparkle_due"), NF("sparkle_said"), KEY_INSIDE, NF("crack_seen"), NHAS("magnet_on_string"),
                   NF("walking_out"), NF("asking_grandpa")),
    "effects": [DELAY(1.5, [IF([NF("sparkle_said"), KEY_INSIDE, NF("crack_seen"), NHAS("magnet_on_string"),
                                NF("walking_out"), NF("asking_grandpa")], [SF("sparkle_said"), SAY(SPARKLE)])],
                         # Dec 28 2026 (the independent panel's round 7: on a first Look at the door it was said over
                         # the colour lock): it waits until the game is at rest, the lock closed (delay_then at_rest)
                         ambient=True, at_rest=True)],
}, {
    "id": "kettle",
    "description": "Grandpa's kettle whistles downstairs, once, about a minute in (the ambient text's kettle, round 12)",
    "trigger": ALL(INV("attic")),
    "one_shot": True,
    # round 14 (the critic): Grandpa is a presence before the end, calling up over his kettle (silent until his voice)
    "effects": [DELAY(60, [IF([NF("walking_out")], [SOUND("audio/sfx/kettle.mp3"),
                                                    DELAY(2.5, [IF([NF("walking_out")], [KETTLE_CALL])])])],
                         ambient=True)],   # nothing waits for the kettle (round 6)
}, {
    "id": "drawing_missed",
    "description": "She leaves the open chest's close-up without looking at the drawing",
    "trigger": ALL(INV("attic"), ST("toy_chest", "open"), NF("drawing_seen"), F("chest_visited")),
    "effects": [SAY("Wait! There was a drawing in the chest lid. I should look at it!")],
}]

adventure = {
    "schema_version": "1.0",
    "metadata": metadata,
    "setting": setting,
    "views": [attic, chest_closeup],
    "flags": {"drawing_seen": "false", "lock_missed": "false", "lock_missed2": "false", "chest_visited": "false",
              "teddy_said_night": "false", "walking_out": "false", "crack_seen": "false", "lock_tried": "false", "lock_pointed": "false",
              "magnet_tried_crack": "false", "yoyo_tried_crack": "false", "idea_said": "false",
              "raisin_eaten": "false",
              "drawing_turned": "false", "fishing": "false", "asking_grandpa": "false", "sparkle_due": "false", "sparkle_said": "false", "key_caught": "false", "drawing_taken": "false", **{f"giggle_{g}": "false" for g in GIGGLES}},
    "items": items,
    "combinations": combinations,
    "objects": objects,
    "puzzle_widgets": [color_lock],
    "character": character,
    "phases": phases,
    "events": events,
}


# ── checks, then write ───────────────────────────────────────────────────────────────────────────────────────────
# the passwords' states, from the finished game (its own passwords aren't read): each route replayed in the engine
# round 17 (Veteran, Casual): a ten-minute kids' game keeps its codes out of play: no banner, the journal and ☰ → Codes
setting["passwords_banner"] = False
setting["passwords"] = [password_from_route(adventure, route, pid, title, code, reveal_when=reveal)
                        for pid, title, code, route, reveal in PASSWORDS]
check_score(adventure)      # max_score is exactly the points on offer
check_views(adventure)      # every object in its view

# Lines recorded after their text was written get their clips by exact text (VOICES, read at the top)
voicekit.attach(adventure, VOICES, keys=(("text", "voice"), ("nudge", "nudge_voice")))
# the card's voiced lines: voice.py --report's own first number ("voices: N lines voiced"), so the About panel and
# the report can never disagree; the label says "every one voiced" only while no line is silent
_vr = voicekit.report(adventure, VOICES)
for _st in metadata["made_stats"]:
    if _st["n"] == "VOICED":
        _st["n"] = str(_vr["voiced"])
        if _vr["unvoiced"]:
            _st["label"] = f"lines voiced (of {_vr['voiced'] + _vr['unvoiced']})"
# the card's "fully voiced" tag, only while it's true (round 16: two win-card captions wait on their takes)
if _vr["unvoiced"]:
    metadata["tags"] = ["style: voiced" if t == "style: fully voiced" else t for t in metadata["tags"]]

write_json(adventure, OUT)
print(f"wrote {OUT}: {len(objects)} objects, {len(items)} items, {len(adventure['views'])} views")
