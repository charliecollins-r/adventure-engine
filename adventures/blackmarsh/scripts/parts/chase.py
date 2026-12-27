"""The pipe chase: the dark pipe, the penlight, the junction, the steam valve, the padlocked gate, the marsh and the win card.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .showers import *  # noqa: F401,F403  (everything the parts before this one define)

# ── THE PIPE CHASE ───────────────────────────────────────────────────────
# The ending: Gus walks through the open gate into the arch and is gone, the passage fills with the grey dawn light
# (the chase's lighting_variants on `escaped`), and only then do the closing lines play, out in the marsh.
# The owner's ending painting (backgrounds/raw/ending_marsh_raw.webp → build_backgrounds.py): once it's in, the closing
# lines play over it in the `marsh` view. The painting is empty: Gus and the drone (marsh_drone) are sprites
# (build_marsh.py): he crawls out of the pipe, walks out and wades in, and stands with his back to us (gus_king) while
# the drone circles him and dips on the first line; with the king in his pocket he raises it as he says so. The hero
# himself stays hidden from the pipe onwards. The win card's picture is the marsh with both pasted in
# (ending_marsh_card.webp, ending_marsh_card_king.webp).
MARSH = have("backgrounds/ending_marsh.webp")
sys.path.insert(0, HERE)
import build_marsh as MARSH_ART  # noqa: E402  (the marsh figures' places and the crawl's frames, game px)
WIN_LINE = ("I walked out of the Hole at Blackmarsh Supermax through a 1911 steam tunnel. Behind me, an old man flushed a toilet"
            " for an hour and a half, and for once in thirty-one years, Preacher won something. So did I.")
# VOICES (exact line text -> clip) is loaded at the top: spoken choices need it
WIN_HEAD, WIN_TAIL = WIN_LINE.split(" Preacher won")   # the spoken line names him Preacher; the card, as the player knew him
WIN_NARRATOR = "Twice a day, Blackmarsh still counts D-tier. Twice a day, it comes up one short."
WIN_ABEL = WIN_HEAD + " Abel Tate won" + WIN_TAIL   # the same line for a player who learned his name (its own take, r_win_abel)
def win_card(king=False):
    """The ending's card is about people, not points (the panel's round 8): Preacher is Abel Tate to a player who
    thanked him by name, Danny's letter if it went, and Shoes's radio either way (the score badge keeps the points).
    One game_over: the card's later parts are its epilogue, each where its condition holds. The whole card is said
    (voice_parts: each shown part's take in turn; the owner, Dec 15 2026: an unvoiced ending was the big letdown).
    The reason has no take of its own: the name part's take reads it with "Preacher won …" or "Abel Tate won …"
    (WIN_LINE, WIN_ABEL), so each name has its own recording and the card never says the wrong one."""
    vo = lambda text: {"voice": VOICES[text]} if text in VOICES else {}
    parts = [([F("called_abel")], "Abel Tate won" + WIN_TAIL, WIN_ABEL),
             ([NF("called_abel")], "Preacher won" + WIN_TAIL, WIN_LINE),
             ([F("letter_sent")], "Danny wrote back the same week, to D-14, Blackmarsh. It came back stamped NO SUCH INMATE.", None),
             ([F("thanks_passed")], "In the chow hall, Tank never heard from Abel. He didn't need to.", None),
             ([F("radio_returned")], "On D-tier, a tinny saxophone played Shoes through the night shift.", None),
             ([NF("radio_returned")], "Somewhere on D-tier, Shoes pushed his cart through the night shift in silence. I still owe that man a band.", None)]
    # the platform narrator closes the card, as he opened the game (owner, Dec 19 2026), said last; a caption until
    # his take (win_narr) is recorded
    narr = {"text": WIN_NARRATOR, "narrator": True,
            **({"voice": VOICES[WIN_NARRATOR]} if WIN_NARRATOR in VOICES else
               {"voice": "audio/voice/win_narr.mp3"} if have("audio/voice/win_narr.mp3") else {})}
    return {**WIN("Free", WIN_HEAD, epilogue=[{"when": when, "text": text, **vo(said or text)} for when, text, said in parts] + [narr],
               voice_parts=True, **({"image": "backgrounds/ending_marsh_card_king.webp"} if king and have("backgrounds/ending_marsh_card_king.webp") else
          {"image": "backgrounds/ending_marsh_card.webp"} if have("backgrounds/ending_marsh_card.webp") else
          {"image": "backgrounds/ending_marsh.webp"} if have("backgrounds/ending_marsh.webp") else {}))}

# the marsh is a locked moment (Follow the Water's round 29 checklist row): every closing line is lock_input, so a
# click skips a line and waits, never answering with its own line over the ending
LINE_OUT = M("I crawl out of the outfall pipe into the reeds and the cold. The sky over the marsh is going gray. A buzz overhead: the drone circles me once and dips.", lock_input=True)
KING_LINE = M("I find the bread king in my pocket and hold it up so the drone's camera can see it. Tell him, kid. The white side won.", lock_input=True)
LETTER_LINE = M("Danny will have my letter by Tuesday, from Preacher's mail sack. After a cheeseburger, I'll be right behind it.", lock_input=True)
BROTHER_LINE = M("First thing out here, after a cheeseburger: find my brother and tell him we're even.", lock_input=True)
SIREN_LINE = M("Behind me, faint across the water, the six o'clock count siren starts to wail. One short. Kroll searched my cell. He never thought to search the wall.",
               sfx="siren_distant", lock_input=True)   # make_audio.py: a distant two-tone wail with a long tail
# He turns to us for his own spoken lines (polish round 6: Ground Rule 27, the hero talks on screen; he said them with
# his back to us): gus_king's frame facing us, with his mouth (build_marsh.py FRONT, build_gus_talk.py), while
# `marsh_turned` holds. The drone line keeps his back (he is holding the king up to its camera), and he turns back to
# the drone and the tower before the card (the owner's close: his back to us, the king high on the card's picture).
# Polish round 7: he turns through his three-quarter frame each way (marsh_turning; it popped from back to front), the
# king kept in his raised fist when he carried it out (build_marsh.py TURN_FRAMES), and turns back before the card
# comes, not under it.
TURN_S = 0.2
TURN = [SF("marsh_turning"), DELAY(TURN_S, [SF("marsh_turned")])]
TURN_BACK = [SF("marsh_turned", "false"), DELAY(TURN_S, [SF("marsh_turning", "false")])]
def in_turn(lines, last, marks=(), turn_from=0):
    """The closing lines one after another, then `last` (the win) once the final line is said: each beat waits for
    the line before it (after_voice: its clip, or its reading time while it has none; the marsh's voices are an owner
    ask), so nothing here is timed by hand. marks=[(effects, seconds), ...]: beats inside the first line (at_voice).
    turn_from: the first line he says facing us (TURN); the card's beat turns him back."""
    first = [lines[0]] if isinstance(lines[0], dict) else list(lines[0])
    beats = [BEAT_(*(TURN if turn_from == 0 else []), *first)]
    for effects, at in marks:
        beats.append(BEAT_(*effects, at_voice=at))
    beats += [BEAT_(*(TURN if i == turn_from else []), m, after_voice=True, wait=0.4) for i, m in enumerate(lines[1:], 1)]
    # the card a second after his last word (owner, Dec 24 2026: "such a long pause after gus stops speaking at the
    # end"; the player shows it at once now that the voice has been heard, AdventurePlayer END_AFTER_VOICE_MS)
    beats.append(BEAT_(*TURN_BACK, after_voice=True, wait=CARD_AFTER_S - TURN_S - 0.1))
    beats.append(BEAT_(*last, wait=TURN_S + 0.1))
    return SEQ(*beats, in_view=False)
CARD_AFTER_S = 0.8
# The king goes up on "hold it up" (the independent panel's round 24: it went up as he began the line, before it was
# found in his pocket): his fist with the king comes up to his head on the word (king_up), and his arm goes straight
# up with it a beat later (king_high), held there against the sky; gus_king shows each on its flag (frame_when). The
# mark is measured from the take, audio/voice/marks.json, read by advkit.voice.marks()
_KING_CLIP = os.path.splitext(os.path.basename(VOICES.get(KING_LINE["text"], "")))[0]
_KING_AT = voicekit.marks(os.path.join(HERE, "../audio/voice"))(_KING_CLIP, "hold it up") if MARSH and _KING_CLIP else None
KING_MARKS = [([SF("king_up")], _KING_AT), ([SF("king_high")], round(_KING_AT + 0.3, 2))] if _KING_AT is not None else []
WIN_END = [win_card()]
WIN_END_KING = [win_card(king=True)]   # the card's picture as the ending leaves him: the king held high (build_marsh.py)
LINES_AFTER = [IF([HAS("white_king")],
                  [IF([F("letter_sent")], [in_turn([[KING_LINE], LETTER_LINE, SIREN_LINE], WIN_END_KING, marks=KING_MARKS, turn_from=1)],
                                          [in_turn([[KING_LINE], BROTHER_LINE, SIREN_LINE], WIN_END_KING, marks=KING_MARKS, turn_from=1)])],
                  [IF([F("letter_sent")], [in_turn([LETTER_LINE, SIREN_LINE], WIN_END)],
                                          [in_turn([BROTHER_LINE, SIREN_LINE], WIN_END)])])]
# the drone's loop around him (bottom centre, 960x720): out left, over his head, round the right and back, dipping low
# round 29: it ends low over him, and its light comes on; Dec 24 2026: round him where he now wades in, left of the
# wall, its dip in front of him and clear of the king he raises (build_marsh.py DRONE_DIP), the loop as long as the line
# that says it ("the drone circles me once and dips")
# Polish round 11 (the independent panel: its rotors sat on his crown for a frame or two as he walked the flat, about
# 5.9-6.3 s in, on the loop's lower leg at y 192-204): the lower leg flattened to y 156-160, so it passes at least 30
# units over his head (about 11 game px) while he walks under it; the dip in front of him at the end is kept
DRONE_LOOP = [(374, 150), (424, 128), (529, 118), (634, 130), (679, 150), (629, 160), (529, 158), (426, 156), (520, 222), MARSH_ART.DRONE_DIP]
DRONE_LIGHT = [SHOW("marsh_drone_cone")] if MARSH else []
# Owner, Dec 24 2026: "have him crawling out of the pipe in an animation and then face away with the dialog and hold up
# the king stuff". As the marsh comes up he edges out of the outfall pipe on his knees (gus_emerge, its frames held by
# EMERGE_SEQ), stands, walks along the mud flat (gus_marsh_walk) and wades in to the knee (gus_wade_in), and stops with
# his back to us looking out at the drone and the tower (gus_king) while his first line is still being said. Each leg
# starts when the last ends (the move's own `then`); only the crawl, a sprite's own frames, is timed (EMERGE_S).
marsh_at = lambda at: [at[0] * 2, round(at[1] * 720 / 270, 2)]   # game px (build_marsh.py) -> 960x720
EMERGE_FPS = MARSH_ART.EMERGE_FPS
EMERGE_SEQ = [i for i, n in enumerate(MARSH_ART.EMERGE_HOLDS) for _ in range(n)]
EMERGE_S = round(len(EMERGE_SEQ) / EMERGE_FPS + 0.15, 2)   # the crawl's frames, and a moment on its last (he stands)
WALK_S = 1.5                                               # the walk along the flat (about his walk_speed: 168 units)
WADE_S = 1.6                                               # the wade in, slower in the water
CRAWL_OUT = [DELAY(EMERGE_S, [HIDE("gus_emerge"), SHOW("gus_marsh_walk"),
                              MOVE_OBJ("gus_marsh_walk", [marsh_at(MARSH_ART.WALK_VIA), marsh_at(MARSH_ART.SHORE)], WALK_S, hide_at_end=True, then=[
                                  SHOW("gus_wade_in"),
                                  MOVE_OBJ("gus_wade_in", [marsh_at(MARSH_ART.WADE_TO)], WADE_S, hide_at_end=True, then=[SHOW("gus_king")])])])] if MARSH else []
ESCAPE_LINES = [SEQ(BEAT_(*([MOVE_OBJ("marsh_drone", DRONE_LOOP, 9.0)] if MARSH else []), *CRAWL_OUT, LINE_OUT),
                    BEAT_(*DRONE_LIGHT, *LINES_AFTER, after_voice=True, wait=0.3), in_view=False)]
AT_GATE = (336, 592, "up")   # in the arch, behind the open leaf: where the walk out through the gate starts
# Where he saws the padlock and walks up to the gate from: right of the open leaf's free end (the leaf reaches x 457 at
# its foot, build_state_sprites.py), outside its sweep (GATE_SWEEP in sound.py), facing the lock. Round 20.
# He saws the padlock from in front of the gate, back to us, his fist and blade on the lock (build_deeds.py
# gus_saw_up; the panel's round 24: the cut was told over him standing idle). The lock hangs above the floor's far
# edge, out of a side-on reach; from here the open leaf swings behind him (GATE_SWEEP stops at y 664).
SAW_SPOT = take_spot("saw_up", (405, 407), "up")
SAW_STROKE = {"sprite_set": "saw_up", "seconds": 1.0, "sound": "saw_rasp"}   # two strokes of the blade on the lock
GATE_OPENS = "Ten minutes, and the shackle parts with a clank. The lock swings open on its hasp, and the gate groans open."
TORCH_LINE = "Right about now, Kroll's torch is walking across my bunk. Across the hair from the drain. And stopping."
# The cut to the cell under the torch line (round 20: "the finale's best beat is still two narrated lines over a
# padlock"): the cell at night, close on the bunk (zoom 2: one game pixel to four units, crisp), the dummy under the
# blanket and the hole where the grille was, as they are by now (the crawl in needs the dummy in the bunk), and Kroll's
# torch pool coming in from the door and walking up the bunk to the hair (the night round's own torch_spot and
# TORCH_IN path), on his keys and boots. Existing art only; the line keeps its recorded take.
def _scene_sprite(oid, **kw):
    o = the(oid); sp_ = o["sprite"]
    d = {"file": sp_["file"], "frame_width": sp_["frame_width"], "frame_height": sp_["frame_height"], "columns": sp_.get("columns", 1),
         "scale": sp_["scale"], "frame_rate": sp_.get("frame_rate", 0), "at": [o["position"]["x"], o["position"]["y"]], "fade": 0}
    d.update(kw)
    return d
def torch_cut():
    legs = list(zip(TORCH_IN[1:], TORCH_IN[2:]))
    secs = [1.4, 0.9, 1.0]
    torch, t = [], 0.6
    for i, ((a, b), s_) in enumerate(zip(legs, secs)):
        last = i == len(legs) - 1
        torch.append(_scene_sprite("torch_spot", at=list(a), move={"to": list(b), "seconds": s_}, delay=t,
                                   **({} if last else {"until": t + s_})))
        t += s_
    return [{"background": "backgrounds/cell_night.webp", "sound": "audio/kroll_round.mp3",
             "camera": {"from": {"zoom": 2, "x": -240, "y": 140}, "to": {"zoom": 2, "x": -240, "y": 140}, "seconds": 1},
             "sprites": [_scene_sprite("dummy_in_bunk"), _scene_sprite("grille_hole"), *torch],
             "lines": [{"text": TORCH_LINE, **({"voice": VOICES[TORCH_LINE]} if TORCH_LINE in VOICES else {}), "pause": 0.8}],
             "hold": 4.5, "tail": 0.8, "fade_in": 0.5, "transition": "fade"}]
# what he pictures, not hears: the valve's roar has swallowed the flushing (the panel's round 12 caught the contradiction)
GATE_BREATH = "Somewhere above me, under the roar, an old man's arm is giving out. I can't hear it. I know it anyway."
# the night count's warning, read by Gus (voice batch 5): the patrol plays its clip with the line (patrols[].warn_voice)
KROLL_WARN = "Footsteps on the tier, and keys. The count. Kroll's coming: into the bunk, or leave somebody in it."
# through the gate, then into the dark: the walk's own `then`, so it stays in step if the walk's seconds change
# He comes from SAW_SPOT (the gate's walk_to, right of the open leaf): round the leaf's free end into the arch by the
# floor's own path (from_here; the leaf's sweep is blocked while it stands open), then the fixed walk into the dark.
ESCAPE = [{"type": "traverse", "path": [list(AT_GATE[:2])], "from_here": True, "facing": "up",
           "then": [{"type": "traverse", "path": [list(AT_GATE[:2]), [342, 578]], "seconds": 0.8, "sprite_set": "walk", "facing": "up",
                     "then": [START_HIDING, SF("escaped"), DELAY(1.1, ([VIEW("marsh")] if MARSH else []) + ESCAPE_LINES)]}]}]

add(obj("chase_dark", "Darkness", "Pitch black.", 0, 0, 960, 720, [
    # the line in the dark, then the light (the panel's round 12: the tunnel lit before "I can't see my own hand")
    I("hand", [lit_after("I fumble the penlight out of my sock pocket.")], [HAS("penlight")]),
    I("look", [lit_after("Black. I can't see my own hand. Good thing that sock had a light in it.")], [HAS("penlight")]),
    I("look", M("Black. Total. I can hear pipes ticking, water dripping, and far off, something hissing like a kettle the size of a house.")),
    I("hand", M("I feel my way along a pipe. It's warm, then wet, then I bang my head. I'm not going anywhere blind.")),
    I("move", M("I'm not crawling blind. Something in that sock was a light."), [HAS("penlight")]),
    I("move", M("I'm not crawling anywhere I can't see. I'll find the way back through the wall and that's it.")),
    I("talk", M("\"Hello?\" Hello. Hello. Hello. The echo's huge. So is the dark.")),
    I("use_item", light_up(), item="penlight"),
], color="rgba(0,0,0,0.85)", label="Darkness (use the penlight)"))

# Kroll's torch coming down the hole after the saw's racket (Echo Chamber): the night round's own pool of light
# (sprites/torch_spot.png), out of the hole's mouth and along the floor to Gus at the gate. Never shown otherwise.
CHASE_TORCH = [(300, 662), (470, 652)]
add(obj("chase_torch", "Torchlight", "", 160, 640, 72, 37, [], visible=False, layer="front",
        sprite=sp("torch_spot", 36, 14, pass_through=True, filter="none")))

add(obj("chase_hole", "Way Back", "The hole back into my cell.", 60, 430, 85, 155, [
    I("look", M("The square of my cell, behind me, striped by the floodlight. I'm not going back. Probably.")),
    I("move", [M("I wriggle back through the wall into D-14. The dummy doesn't look up."), VIEW("cell_night")]),
    I("hand", M("I put a hand on the brick lip. My cell's on the other side, a short crawl back if I walk into it. Not yet.")),   # Move is the door verb
    I("talk", M("\"Preacher?\" Faint, through the pipes: a flush. A thumbs-up, in plumbing.")),
    I("use_item", light_up(), [NF("chase_lit")], item="penlight"),
], color=NAV, label="← Cell"))

add(obj("left_gate", "Iron Gate", "A rusted gate across the left passage.", 225, 150, 225, 400, [
    # the long look once (gate_seen), then short ones that keep the map's clue
    I("look", [M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, cold air and the river. Birdie's map has a little sun drawn this way."), SF("gate_seen")], [ST("left_gate", "locked"), HAS("tunnel_map"), NF("gate_seen")]),
    I("look", [M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, the brick passage runs down toward cold air and the smell of the river."), SF("gate_seen")], [ST("left_gate", "locked"), NF("gate_seen")]),
    I("look", M("Padlocked. The map's little sun is this way."), [ST("left_gate", "locked"), HAS("tunnel_map")]),
    I("look", M("Padlocked. Past it, cold air and the river."), [ST("left_gate", "locked")]),
    I("look", M("The gate hangs open. The passage beyond slopes down toward the river, and the gray light at the end of it is getting stronger.")),
    I("hand", M("Padlocked. I rattle it. A shower of rust and a very old bat. No give."), [ST("left_gate", "locked")]),
    I("move", M("The gate's padlocked. The padlock's older than my grandfather, and a lot harder to argue with."), [ST("left_gate", "locked")]),
    I("move", ESCAPE),
    I("hand", ESCAPE),
    I("use_item", M("Left: the river, and a little sun. Right: a fire, and NO, underlined twice. Left it is."), item="tunnel_map"),
    I("use_item", M("Rust, a padlock the size of my fist, and brick sloping down beyond. Light doesn't open locks. Steel does."), [ST("left_gate", "locked")], item="penlight"),
    I("talk", M("I whisper \"thank you\" to whoever built a tunnel to the river in 1911.")),
    # the climax (the panel's round 8): the cell taught that noise needs cover, and down here nobody flushes for him.
    # Under the valve's roar the saw goes unheard; without it, one warning stroke, then the death.
    # He saws from SAW_SPOT (the gate's walk_to), right of the leaf's swing, so the opening leaf never draws over him
    # (the panel's round 20: he stood where the open leaf is drawn and read as shredded behind the bars); the padlock
    # comes off the hasp with it (gate_open's sprite: the lock on the floor, build_state_sprites.py lock_off_the_hasp).
    # three strokes on him, the lock off as the last one lands, then the words and the breath before the marsh
    I("use_item", [{"type": "play_pose", "facing": "up", "steps": [
                       SAW_STROKE, SAW_STROKE,
                       {**SAW_STROKE, "effects": [SS("left_gate", "open"), SHOW("gate_open"), SCORE("padlock", 1)], "at_frame": 3}],
                    "then": [SEQ(
        BEAT_(M(GATE_OPENS)),
        # a breath before the marsh: Gus pictures Preacher's arm giving out, then the bed check up there (he can't
        # hear Kroll a hundred feet up through the valve's roar: the panel's round 10), shown, not told (round 20):
        # the cut to his bunk under Kroll's torch (setting.cutscenes kroll_torch_gate), then his answer at the gate
        after_said(GATE_OPENS, M(GATE_BREATH), gap=0.4),
        after_said(GATE_BREATH, CUTSCENE("kroll_torch_gate", then=[M("\"Sleep tight yourself, Sergeant.\"", speaker="Gus")]), gap=0.6),
        in_view=False)]}],
      [ST("left_gate", "locked"), F("chase_cover")], item="wrapped_blade"),
    I("use_item", [{"type": "play_pose", "facing": "up", "steps": [{**SAW_STROKE, "effects": [SF("padlock_warned")], "at_frame": 1}],
                    # the stroke with his back to us, then the line turned to us (round 27: pose mouth)
                    "then": [M("The first stroke shrieks off the brick. Up the crawlspace, faint: Kroll's keys stop walking. I freeze. Too loud. Down here there's nobody to flush for me.")]}],
      [ST("left_gate", "locked"), NF("padlock_warned")], item="wrapped_blade"),
    # shown (round 21): two strokes ringing off the brick, then Kroll's keys and his torch coming down the hole after him
    I("use_item", CAUGHT(DIE("Echo Chamber", "A hacksaw in a brick tunnel is a church organ. Sergeant Kroll followed the hymn straight down your hole. Find yourself some racket first: these pipes are full of it."),
                         STEP_(1.0, sound="saw_rasp", set_="saw_up"), STEP_(1.1, sound="saw_rasp", set_="saw_up"),
                         STEP_(2.6, SHOW("chase_torch"), MOVE_OBJ("chase_torch", CHASE_TORCH, 2.2), sound="kroll_round"),
                         STEP_(1.6, CUE("red_pulse"), set_="surrender"), facing="up"),
      [ST("left_gate", "locked")], item="wrapped_blade"),
    I("use_item", M("Bare, the blade bites my palm. The strip of sheet is still round the other one."), [ST("left_gate", "locked")], item="hacksaw_blade"),
], state="locked", color=NAV, label="Left: gate", walk_to=SAW_SPOT))

# the valve wheel painted on the left-hand pipes: the tunnel's racket, the cover the padlock needs
CHAIN_AT = (117, 521)                                  # the chain's foot (bottom-centre), under the wheel's right rim
# polish round 5: placed from take's open hand (frame 0), its closed fist (frame 1, 12 units back toward him) and the
# old `reach` frame (27 back) closed on the bricks right of the chain. Now between the two: the open hand a hair past
# the chain's left side, the fist on its right, both on the links (take: open hand 88, fist 76 in front of his middle)
CHAIN_SPOT = (198, 659, "left")
VALVE_OPEN = "I put my whole back into the wheel. A quarter turn, then a long wet roar fills the tunnel. Under it, nobody hears a thing. Thanks for the lesson, Abel."
add(obj("valve_wheel", "Valve Wheel", "A rusted valve wheel on the left-hand pipes.", 60, 165, 110, 100, [
    I("look", M("A valve wheel, rusted stiff, on a pipe stenciled BOILER RETURN. Open that and this tunnel would scream like a kettle."), [NF("chase_cover")]),
    I("look", M("The boiler return, wide open and roaring. Under that, nobody hears a thing.")),
    # (the round 16 panel cut the beat after it, "I can't hear the flushing any more": three hearing lines in 30 s)
    # he hauls the wheel's chain hand over hand (build_deeds.py valve_chain; the panel's round 24: told over him idle)
    # and the wheel turns as he hauls (build_deeds.py valve_turn, over the painted one while the pose plays), four
    # hauls to "A quarter turn, then a long wet roar", the roar and the steam on the last (panel polish round 1)
    # polish round 3: one `take` held four times read as a single push forward; each haul is now the reach up to the
    # chain and the grab (take, its fist on frame 1), then the fist hauled low with his weight behind it (reach), so
    # the hand comes down the chain four times, the roar on the last pull
    # polish round 5: the `reach` frames (an older, smaller drawing) are gone: each haul is take's open hand up on the
    # links, then the fist closed on them, and the chain itself runs through his hands while he hauls (build_deeds.py
    # valve_chain_pull) as the wheel turns
    I("hand", [{"type": "play_pose", "facing": "left", "steps": [
                    {"sprite_set": "take", "seconds": 1.0, "effects": [SHOW("valve_turn"), SHOW("valve_chain_pull"), HIDE("valve_chain")]},
                    {"sprite_set": "take", "seconds": 1.0}, {"sprite_set": "take", "seconds": 1.0},
                    {"sprite_set": "take", "seconds": 1.0, "effects": [SF("chase_cover")], "at_frame": 1, "sound": "valve_roar"}],
                "then": [HIDE("valve_turn"), HIDE("valve_chain_pull"), SHOW("valve_chain")]}, M(VALVE_OPEN)], [NF("chase_cover")]),
    I("hand", M("It's open as far as it goes, and roaring. Any more and I'd be the one with the steam bath.")),
    I("talk", M("\"Sing, you old kettle.\" It does.", sfx="valve_roar"), [F("chase_cover")]),
    I("talk", M("\"Got any noise in you?\" The pipe ticks, which is a yes.")),
    I("use_item", M("It isn't the wheel that wants cutting. It's the padlock, once something's louder than the saw."), item="wrapped_blade"),
], color=NAV, walk_to=CHAIN_SPOT))

# the painted wheel turning (build_deeds.py valve_turn: spokes and a handle knob going round in the rim's own colours, so no filter; a full turn a second), shown while he hauls
add(obj("valve_turn", "Valve Wheel", "The valve wheel, turning.", 108, 88 * 720 / 270, 40, 64, [], visible=False, color=NAV,
        sprite=sp("valve_turn", 20, 24, 8, 8, pass_through=True, filter="none"), hover=False))

# the wheel's chain (build_deeds.py): hanging from the painted wheel's rim to his hand, behind him
add(obj("valve_chain", "Valve Chain", "A chain hanging from the valve wheel.", CHAIN_AT[0], CHAIN_AT[1], 10, 275, [], color=NAV,
        sprite=sp("valve_chain", 5, 111, pass_through=True), hover=False))
# the same chain hauled, its links running (build_deeds.py valve_chain_pull: polish round 5), shown while he hauls
add(obj("valve_chain_pull", "Valve Chain", "The chain, running.", CHAIN_AT[0], CHAIN_AT[1], 10, 275, [], visible=False, color=NAV,
        sprite=sp("valve_chain_pull", 5, 111, 4, 8, pass_through=True), hover=False))

# The right-hand valve wheel and the pressure gauge painted by the hot passage (round 20 Veteran: the most obvious wheel
# in the tunnel did nothing, and a click on it got the empty-floor line). Both point back at the left-hand wheel and the
# map: this side is the boiler, and Birdie's NO. Walked to from the floor's right side, clear of the passage's mouth.
add(obj("right_valve", "Valve Wheel", "A valve wheel low on the right-hand pipes.", 797, 512, 55, 75, [
    I("look", M("Another wheel, on the pipe that feeds the hot side. Its stencil's burnt off. The one I want is on the left: BOILER RETURN.")),
    I("hand", M("I touch the rim and snatch my hand back. This one's on the boiler side, and it's hot enough to brand cattle. Leave it.")),
    I("move", M("Turn that and I'd be feeding the fire Birdie drew. Left-hand wheel, Gus.")),
    I("talk", M("\"Not you.\" It ticks, hot and offended.")),
    I("use_item", M("Not this wheel. The padlock's the thing to cut, and the left-hand pipes are the thing to open."), item="wrapped_blade"),
], color=NAV, walk_to=(760, 640, "right")))
add(obj("pressure_gauge", "Pressure Gauge", "A pressure gauge on the right-hand wall.", 822, 245, 58, 72, [
    I("look", M("A pressure gauge, its needle leaning hard into the red. Whatever's down the right-hand tunnel has been building since 1911. Birdie's NO makes more sense every second.")),
    I("hand", M("Glass, hot to the touch, and the needle quivers when I tap it. I stop tapping it.")),
    I("talk", M("\"Easy.\" The needle doesn't listen.")),
], walk_to=(760, 640, "right"), look_range=False))

# the swung-open gate stays behind Gus (it anchors lower than his start spot and drew over him)
add(obj("gate_open", "Open Gate", "The gate, swung open.", 341, 653.3, 267, 410, [], visible=False,
        sprite=sp("gate_open", 532, 812, scale=0.5, pass_through=True, filter="none")))   # depth-sorted: the leaf swings toward us, so it is drawn over him behind it (round 17)

add(obj("right_passage", "Right Passage", "A hot, hissing tunnel lit orange.", 527, 122, 240, 497, [
    I("look", M("Heat, hiss and an orange glow. On Birdie's map: a little fire, and NO, underlined twice."), [HAS("tunnel_map")]),
    I("look", M("Heat. Hiss. An orange glow and a pressure gauge with its needle well into the red. Birdie's map has a little fire drawn here, and an X through it.")),
    I("hand", M("The pipe at the entrance is hot enough to fry an egg. Two eggs.")),
    # shown (the independent panel's round 25: told over him standing still): two steps in toward the glow, the
    # valve's cough, and he backs out facing it (route_facing), then says it turned to us
    I("move", [SF("steam_warned"),
               {"type": "traverse", "from_here": True, "path": [[647, 607]], "sprite_set": "walk", "facing": "up", "then": [
                   SOUND("steam_hiss"),
                   {"type": "traverse", "path": [[647, 607], [640, 690]], "seconds": 1.6, "sprite_set": "walk", "route_facing": "up", "facing": "down", "then": [
                       M("Two steps in and the heat slaps my face. A valve somewhere ahead coughs like it's clearing its throat. I back out. NO, underlined twice.")]}]}],
      [NF("steam_warned")]),
    # shown (round 21): the hiss, the valve's roar and the shake, a white flash of steam, then the card
    I("move", CAUGHT(DIE("Steam Bath", "You took the right-hand tunnel toward the glow. The asylum's boiler house was never shut off, and a 1911 steam valve chose that moment to remember its job. Read the map: left, toward the river."),
                     STEP_(0.9, sound="steam_hiss"),
                     STEP_(1.0, CUE("shake"), sound="valve_roar"),
                     STEP_(1.4, CUE("flash", color=[255, 244, 230], seconds=1.4), set_="collapse"), facing="right")),
    I("talk", M("The tunnel hisses back. I don't speak boiler, but I know a threat when I hear one.", sfx="steam_hiss")),
    I("use_item", M("Birdie's map has a fire drawn here, and NO, underlined twice. I believe the map."), item="tunnel_map"),
], color="rgba(230,120,40,0.35)", label="Right: glow"))

add(obj("chase_pipes", "Pipes", "Sweating iron pipes.", 440, 0, 120, 180, [
    I("look", M("Iron pipes, sweating, ticking, and roaring now where I opened the boiler return."), [F("chase_cover")]),
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, an old man is flushing for me. Down here, the only racket is whatever these pipes have in them."), [F("cover")]),
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, Preacher's asleep. He's earned it.")),
    I("hand", M("Warm. I give them two knocks. Two knocks come back.", sfx="pipe_knock")),
    I("talk", M("\"Thank you, Preacher.\" The pipes gurgle. Close enough.")),
]))

V["chase_dark"] = view("chase_dark", "The Pipe Chase", None, (230, 666), ["chase_glow", "chase_steam_dark", "chase_hole", "chase_dark"], facing="right",
    hints=[H("It's pitch black. Click the penlight in your items, then click anywhere in the dark.",
             nudge="It's dark. You brought something for that.")])
V["chase"] = view("chase", "The Pipe Chase", None, (230, 666), ["chase_steam", "chase_drip", "chase_hole", "chase_pipes", "valve_wheel", "valve_turn", "valve_chain", "valve_chain_pull", "left_gate", "gate_open", "right_passage", "right_valve", "pressure_gauge", "chase_torch"], facing="right",
    # Preacher's flushing, felt (the panel's round 11): the first time the tunnel is lit, he's tiring (a first-time
    # line: the proof folds its flag)
    on_enter=[IF([NF("heard_flushing")], [SF("heard_flushing"), M("Up the crawlspace, faint: flush... flush. Slower than before. He's tiring.")])],
    # the open valve's steam (panel polish round 1): puffs off the boiler return by the wheel while it roars
    particles=[{"kind": "drift", "region": [[70, 190], [150, 190], [150, 250], [70, 250]], "count": 18, "angle": -95,
                "spread": 20, "speed": 26, "sway": 6, "period": [2.5, 4.5], "size": [4, 7], "opacity": 0.4,
                "shape": "puff", "grow": 2.0, "color": [196, 196, 200], "when": [F("chase_cover")]}],
    hints=[
    H("Read the map in your items: left or right?"),
    H("The map says left, to the river. The left gate's padlocked, and you still have a wrapped blade.", [ST("left_gate", "locked")], nudge="Birdie's map is very sure of itself. The way it points is locked."),
    H("A saw down here echoes up to the tier. Open the valve wheel on the left-hand pipes first: its roar covers the saw.", [ST("left_gate", "locked"), F("padlock_warned"), NF("chase_cover")],
      "In the cell, Preacher's flushing covered the saw. What down here could make a racket?"),
    H("The valve's roaring. Now saw the padlock with the wrapped blade.", [ST("left_gate", "locked"), F("chase_cover")],
      "The valve's roar fills the tunnel. Cut while it does."),
    H("Through the gate, toward the river.", [ST("left_gate", "open")], nudge="The way's open."),
])
