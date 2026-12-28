# Tilly and the Attic Door — Design Documentation

## Story Synopsis

Tilly (about seven) is in Grandpa's cosy attic on a rainy evening, with Biscuit the cat asleep on her pouf. Grandpa has
turned the little round attic door into one of his puzzles, on purpose: whoever opens it gets the first cup of cocoa.
He has hidden clues all over the attic. No danger, no deaths: a warm room, a few toys, a friendly first-person voice,
and a cocoa ending in the kitchen at the bottom of the twisty stairs.

Difficulty: easy (2/10). 10 to 20 minutes on a first play (the card's `play_time`). One smart click (`setting.simple_verbs`): a click handles a thing when it
answers to a hand, walks through an exit, and otherwise looks. Hints are a ladder: the first press nudges, the next
names the step.

## The Opening

The opening plays in about 27 s (26.6 s measured by `tools/playthrough/intro.cjs` on Dec 28 2026; `setting.intro_scenes`; Dec 16 2026,
lengthened Dec 19 2026 to the platform's 20-30 s narrated intro), three scenes joined by dissolves, showing what
happened before play: the attic painting with the room's own sprites, and,
since Dec 28 2026 (the owner's go), one new picture of Grandpa himself (`backgrounds/intro_grandpa_lock.webp`, one
Gemini picture, `scripts/prompts/pictures.json`). The platform narrator, David, warm and gentle, reads five lines of back
story (all recorded: `audio/voice/intro_narr_01`, `_02`, `_03c`, `_03d`, `_04`; the middle two are one take cut at its
pause). Shot 1: close on the round window
in the rain, drifting down over the patchwork chair to Biscuit asleep on her pouf ("A rainy evening at Grandpa's
house." / "All week, Tilly has wondered what is behind the little round door in the attic."). A dissolve to shot 2:
Grandpa at the round door, a mug of cocoa in one hand, pressing a colour button as his lock clicks shut and the buttons
twinkle ("Click! The round door is locked,"). A dissolve, onto the same door in the same place in the frame with no
one at it, as he goes ("and Grandpa creaks off downstairs.", his steps creaking away), to shot 3: the camera holds the
empty door, then pulls back to the whole attic as Tilly walks over from the window and stops where play starts her ("Now it's just Tilly, Biscuit, and the
rain."). It cuts onto the room, and she says her three intro lines, all voiced (the first two hold clicks; the third
plays while she can already click). The narrator also closes the win card, on his own line after hers ("And that is how
Tilly opened the round door, just in time for the very first cup.", `win_narr`).

## Puzzle Chain

1. **Magnet fishing (combination).** A brass key glints in a crack between the floorboards, too deep for fingers.
   Take the horseshoe magnet from the toy shelf and the yo-yo from Pepper the rocking horse's nose strap, combine them into a
   Magnet on a String, use it on the crack: she kneels, fishes, and comes up with the Little Brass Key (a star on its
   bow): the clink sounds at the CLINK in her line, and the key reaches her Items when the pose ends and she stands up
   with it. Biscuit opens her eyes at the CLINK, gives a sleepy "mrrp" and shuts them again (biscuit_peek), and Grandpa
   calls up the stairs. The idea of tying them together is the child's: after trying both at the crack
   she says it only 20 s later (or after 45 s of holding both), and the hint ladder has it before that.
2. **Star key, star chest.** Use the key on the star-painted toy chest: it opens, and the close-up shows what's inside.
3. **Balloon code.** Grandpa's crayon drawing is pinned inside the lid: the round door with four balloons over it, red,
   yellow, blue, green from left to right. The line points at the balloons; it never reads the colours out. Taking the
   drawing puts it in her items, and looking at it there shows the front big and says what it shows (the balloons in a
   row, `drawing_code`), then turns it over: Grandpa's note on the back ("For my best puzzle-solver. The cocoa's warm.
   Love, Grandpa."). A player who never looks reads the note on the win card. The hint
   after the drawing says how to read it (left to right); it names the colours only after a miss at the lock.
4. **The colour lock.** The door's panel has eight round buttons in eight colours, laid out on the lock as they are
   on the wall (red, orange / yellow, pink / green, blue / teal, purple; the painting came back with two yellows and
   two blues, and `build_paint_edits.py` recolours the second of each pink and teal with `advkit.edits.recolour_dot`,
   round 12). A Hand, a Move or a Look on the locked door opens the lock (the Look and the Move after her line; Dec 28
   2026: her Look ends on "I have to press four of them", so a child's first click opens it). The lock says "Copy Grandpa's balloons!". Press red, yellow, blue, green. Once she holds the drawing, the lock shows it from
   the first try (beside the keys on a landscape screen, so the whole panel fits a 1280x720 window). Wrong tries
   boop and reset, in a ladder: the first gets a word from her, the second (after the drawing) names the first
   balloon, the third points back up the chain, wherever she is in it; the ? climbs the same rungs before it gives
   all four colours. The lock never locks. Why a copy and not a decode (round 17): for ages 5-7 matching four colours in order
   is the puzzle, and finding the drawing that holds them is the clever part; a decode (a rhyme's order, balloons tied
   to the toys they match) suits about eight and up. The lines that name the lock are voiced, so a new puzzle would
   also be an owner's voice batch.
5. **Out.** Click the open door: she walks up into the doorway (one `traverse` of 1.5 s, drawn whole and fading out
   over its last 0.6 s inside the round opening, `traverse.fade_out`, so her feet never stand on the skirting below
   it; no rim occluder: it was retired on Dec 22 2026), Biscuit trots after her, and the cocoa painting ends the game: the card shows
   the moment (the first cocoa, the cookies, Biscuit on her own chair), her voiced sentence and one short line, "20 of
   20 stars!" (`setting.max_score` 20), and the secrets on their own line. Grandpa's note is on the card only
   for a player who never turned the drawing over.

**The secrets.** Two, as a kids' game has (owner, Dec 2026: one or two), both deeds a curious child has to look for,
never on the winning route (Dec 28 2026, the independent panel: the gallop on Pepper, a second Hand once the yo-yo is
off, was found on every first play; `metadata.lint.secrets_off_route` now fails route-check on one): saying "Night
night" to Mr. Buttons a second time, which brings his whisper (Biscuit snoring), and eating the very old raisin from the
emptied crack (`setting.secrets`, named by the deed, read from flags the game sets, so nothing reads them). Each has a
seen cue that invites the second try without a word (Dec 28 2026): after the first goodnight Mr. Buttons's button eye
glints in the close-up until she talks to him again, and the very old raisins lie drawn in the emptied crack. Each twinkles
with a quiet toast ("A secret: Heard Mr. Buttons whisper"), the chip at the top left counts them once one is found
("Secrets: 1 of 2"), and the win card says "Secrets: 1 of 2" with the found one by title and the other `???`. No bonus
points: the stars stay 20 of 20. The other funny extras (the gallop on Pepper, the armchair, petting Biscuit, the
soldiers, showing Biscuit the drawing, the note on the back of the drawing) stay in the game, uncounted.

**The passwords.** Two codes for a grown-up to type on the card's **Code** button or ☰ → Enter a code: PEPPER (the key
fished out) and BISCUIT (the chest open, the drawing taken). Each shows once its moment is over (after Grandpa's
"Getting warmer!", after her last word at the chest), worded for the grown-up. Their states are the routes to them
replayed in the engine (`PASSWORDS`, `advkit.adventure.password_from_route`), and `make.py prove` proves each to the
win.

The game is `metadata.audience: "young"`: no deaths (the validator holds it to that), every hint is a nudge before its
answer, and a click on the shelf or on Biscuit walks her there first. No delay is timed to a recording: lines follow
lines with `sequence` beats (`after_voice`), and the two moments inside a line (the CLINK as the key comes up, the purr)
are marks in `audio/voice/marks.json` (`at_voice`).

Objects: round door, toy shelf, rocking horse (Pepper), floor crack, toy chest, Biscuit, round window, Grandpa's
armchair; close-up: the drawing (the starry lid once it is taken), the teddy (Mr. Buttons), the toy boat. Every
physical action has a pose: the tug on the locked lid, the ride on Pepper, the climb into the armchair, the kneel at
the crack (fishing, and the raisin gag), the reach for the magnet (she fades from the floor, then fades in up on the
chest, one figure at a time, never two of her at once; takes it, and says her line holding it to her chest, her mouth
moving), the kneel to scratch Biscuit's ear (a step to the pouf's foot
first), and her tiptoes under the lantern (the reach's first frames as a sprite set on her). Biscuit yawns on "She
yawns" (`build_yawn.py`, her loaf frame with the mouth opened in code).
Her walk is a child's bouncy stride, as its prompt asked ("a bouncy, happy stride"): the passing frames (2 and 5 of
the side and back rows) lift the knee high, a skip in every step. Kept as drawn (Dec 28 2026, the independent panel's
round 7 asked to calm it or say so): a whole-pixel lowering of a painted shin leaves a gap at the knee, and the
footsteps land on the plant frames either way (`footsteps.cjs`); a calmer walk is a new walk sheet.
Each is one `play_pose` effect (a sprite shown in her place for a set time, then she is back), and Biscuit's trot
after her at the end is a `play_pose` of three sheets with `hide_player: false`. The full map of feature → object →
script is `scripts/README.md`.

## Image Descriptions & Generation Prompts

### How to Use These Prompts
Paste each prompt into Gemini as written. Backgrounds are painterly gouache; item icons are VGA pixel art on pure blue for chroma keying (`tools/process-chromakey-sprite.mjs`). After generating the background, add `"background_file"` to the view and check the hotspots with `node tools/preview-hotspots.mjs adventures/tilly-and-the-attic-door/adventure.json attic --image <file>`. The balloon colors are the code: check them in the final close-up image, or paint the balloons as a separate sprite if they come out wrong.

### 1. `backgrounds/attic.webp` — Grandpa's Attic
> **Gemini Prompt**: `2D gouache illustration, game background art in the style of 1990s Sierra On-Line King's Quest V and King's Quest VI. Visible brushstrokes, soft color gradients, NOT photorealistic, NOT 3D rendered. 16:9 aspect ratio, 1920x1080. A cosy, friendly attic playroom under a sloping wooden roof on a rainy evening, for a children's game. In the centre of the back wall, from about 42% to 59% across and 20% to 57% down, a small round wooden door with a brass rim; beside it on the wall, a little grey metal panel with eight round colored buttons in four rows of two: red and orange, yellow and pink, green and blue, teal and purple. On the upper left, from about 6% to 29% across and 17% to 39% down, a wooden wall shelf with toy soldiers, a spinning top and a bright red horseshoe magnet at its end. Below it on the floor, from about 6% to 29% across and 53% to 76% down, a blue wooden toy chest painted with yellow stars, its brass lock shaped like a star. On the right of the floor, from about 65% to 85% across and 46% to 76% down, a dappled grey wooden rocking horse with a red wooden yo-yo hanging from one ear. In the front floor, from about 31% to 54% across and 78% to 86% down, a dark crack between two old floorboards with a tiny golden glint deep inside. On the far right, from about 85% to 99% across and 36% to 64% down, a squashy green armchair with a knitted patchwork blanket. High on the right wall, from about 73% to 90% across and 8% to 29% down, a round window with rain running down the glass. In the bottom right corner, from about 79% to 95% across and 78% to 92% down, a round cushion on the floor. Clear open floorboards in the middle. Warm amber light from a hanging oil lantern and a little brass lamp, cool blue rain-light from the window. Low camera angle looking UP from knee-height — the sloping rafters rise overhead like a friendly tent and the round door sits just at a child's eye level. Saturated colors despite the rainy evening — honey-gold lantern light, cherry-red and cornflower-blue toys, mossy green chair, soft lavender shadows in the rafters. Gentle and welcoming, nothing scary. No text, no UI elements, no people, no animals.`

### 2. `backgrounds/chest_closeup.webp` — Inside the Toy Chest
> **Gemini Prompt**: `2D gouache illustration, game background art in the style of 1990s Sierra On-Line King's Quest V and King's Quest VI. Visible brushstrokes, soft color gradients, NOT photorealistic, NOT 3D rendered. 16:9 aspect ratio, 1920x1080. A close-up looking down into an open blue wooden toy chest painted with yellow stars, its lid propped open at the top of the frame. On the left, from about 4% to 27% across and 50% to 92% down, a patched brown teddy bear with one button eye, sitting up. On the right, from about 73% to 96% across and 53% to 88% down, a small wooden sailboat with a red and white striped sail resting on a rolled-up sock. In the centre, from about 31% to 69% across and 22% to 61% down, a child's crayon drawing on cream paper, pinned to the inside of the lid: a little round brown door with four balloons floating above it on strings, in order from left to right RED, YELLOW, BLUE, GREEN, each balloon a clear solid color and the same size. Marbles, wooden blocks and a knitted scarf fill the bottom of the chest. Warm amber lantern light from above. Low camera angle looking UP from knee-height — the open lid and the drawing loom up like a treasure being revealed. Saturated colors despite the evening — cornflower-blue wood, golden stars, cherry red, sunny yellow, sky blue and grass green balloons. No text, no letters, no UI elements, no people, no animals.`

### 3. `items/magnet.png` — Horseshoe Magnet (icon)
> **Gemini Prompt**: `VGA pixel art inventory icon in the style of 1990s Sierra On-Line King's Quest V and VI: visible square pixels, limited palette, crisp dark outlines. A bright red horseshoe magnet with silver tips. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.`

### 4. `items/yoyo.png` — Yo-Yo (icon)
> **Gemini Prompt**: `VGA pixel art inventory icon in the style of 1990s Sierra On-Line King's Quest V and VI: visible square pixels, limited palette, crisp dark outlines. A red-and-cream wooden yo-yo with a long loose white string curling beside it. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.`

### 5. `items/magnet_on_string.png` — Magnet on a String (icon)
> **Gemini Prompt**: `VGA pixel art inventory icon in the style of 1990s Sierra On-Line King's Quest V and VI: visible square pixels, limited palette, crisp dark outlines. A red-and-cream wooden yo-yo whose long white string is tied in a big double knot to a bright red horseshoe magnet with silver tips, like a little fishing rod. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.`

### 6. `items/little_key.png` — Little Brass Key (icon)
> **Gemini Prompt**: `VGA pixel art inventory icon in the style of 1990s Sierra On-Line King's Quest V and VI: visible square pixels, limited palette, crisp dark outlines. A tiny shiny brass key with a five-pointed star cut into its round bow. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.`

## Voice Recording Priorities

Tilly is Aspyn (Eleven v4, one take each). How many lines are voiced is counted, never typed here: `audio.md` (from
`make.py play`) lists every clip and every unvoiced line, and `python3 tools/advkit/voice.py --report adventure.json`
prints the totals. New takes go in `scripts/voice_takes.json` and are installed by `make.py audio`
(`tools/advkit/voice.py`: trimmed, -16 LUFS, `audio/voice/voices.json`); `build_adventure.py` attaches each clip to
the line whose text matches exactly. Every line is voiced (`voice.py --report`: all of them): Grandpa is Frank
Sullivan, a warm, slightly raspy grandfather calling up the stairs (a touch of distance added at install); Tilly's
lines, the catch-alls, the item tip and the win card's parts are Aspyn's (the last batch, Dec 27 2026, through the
HTTP API: `tools/advkit/voicegen.py`); the narrator is David. Hints say what she does in words that fit a mouse and a
touch screen alike ("I'll try my magnet on my yo-yo", never "click"). A new or reworded line goes silent until it is
recorded: add its take to `scripts/voice_takes.json`, record it with `voicegen.py`, install it with `make.py audio`.

## Every picture in the game and where its prompt is

| Picture (raw file) | Made into | Prompt |
| --- | --- | --- |
| `backgrounds/source/attic_original.webp` | `backgrounds/attic.webp` (after the edits below) | section 1 above |
| `backgrounds/chest_closeup.webp` | the chest close-up; `build_drawing_item.py`, `build_lid_lining.py` cut from it | section 2 above |
| `items/magnet.png`, `yoyo.png`, `magnet_on_string.png`, `little_key.png` | the four item icons | sections 3 to 6 above |
| `backgrounds/edit_raw/attic_door_open.webp`, `attic_no_yoyo.webp` | `door_open`, `yoyo_on_horse` (`build_paint_edits.py`) | "Bringing the Attic to Life" steps 4 and 5 |
| `backgrounds/edit_raw/attic_no_magnet_glint.webp`, `attic_chest_open.webp` | `magnet_on_shelf`, `key_glint`, `chest_open` | "Pass 2 art" steps 1 and 2 |
| `backgrounds/edit_raw/attic_no_pepper.webp` | `pepper_gone` (the floor under Pepper during the ride) | the Pass 2 mask edit: "Repaint ONLY the magenta area" with the rocking horse masked, painting the floor and wall behind it |
| `sprites/raw/tilly_idle_raw.webp`, `tilly_walk_raw.webp` | `tilly_idle.png`, `tilly_walk.png` (`build_sprites.py`) | "Bringing the Attic to Life" prompts 2 and 3 |
| `sprites/raw/tilly_talk_raw.webp` | the talk mouths | "Pass 2 art" step 3 |
| `sprites/raw/biscuit_loaf_raw.webp` | `biscuit_loaf.png` | the same cat lying in a loaf on the pouf, attached `ref_pouf_and_biscuit.png` |
| `sprites/raw/tilly_tug_raw.webp`, `tilly_sit_raw.webp`, `tilly_climb_raw.webp`, `tilly_fish_raw.webp`, `tilly_ride_raw.webp` | the poses (`build_sprites.py`) | the shared sprite ending in "Bringing the Attic to Life" plus the pose, with its true-size reference attached first: `ref_chest_and_tilly.png` (the tug at the chest), `ref_chair_and_tilly.png` and `ref_climb_chair.png` (the chair), `ref_crack_and_tilly.png` (kneeling at the crack), `ref_pepper_and_tilly.png` and `ref_ride_in_saddle.png` (the ride); the full prompts are in the review files under `reviews/tilly-and-the-attic-door/` |
| `sprites/raw/tilly_walk_away_raw.webp`, `biscuit_trot_raw.webp`, `tilly_raisin_raw.webp` | `build_walkout_poses.py` | her back as she walks away, Biscuit waking and trotting, the raisin kneel; attached `ref_door_walkout.png` (her true size in the doorway) and `ref_pouf_to_door.png` (Biscuit's pouf and the door); the full prompts are in the review files |
| `closeups/raw/win_cocoa_raw.webp` | `closeups/win_cocoa.webp` | the cocoa kitchen with Grandpa, Tilly and Biscuit (the prompt is in the review files) |

The prompts not quoted here were written in chat with the owner before they were kept in the repo; from now on every
new prompt goes in this table with its text.

## Bringing the Attic to Life (history: added after the first build)

Already in, with no new art: rain on the roof (`audio/attic_rain.mp3`), music-box chimes for picking up, combining and winning (`audio/pickup.mp3`, `combine.mp3`, `win.mp3`), all from `scripts/make_ambience.py`; the lantern, lamp and window glow and the key glints in the crack (`ambient_lighting`); rain running down the round window (`sprites/window_rain.png`, 8 frames from `scripts/draw_window_rain.py`). At the time, 30 of the 55 lines were voiced (Aspyn, Eleven v4, one take each).

Sprites to make in Gemini. The first try (Nov 2026) came back close, but not usable as is:
- **Background:** both came on cream, not blue, so they can't be keyed cleanly. Tilly's white socks and the cat's pale ear fur would vanish with the cream.
- **The cat's style:** clean vector "sticker" art with a thick, even outline. The attic is loose gouache with visible brushwork and lavender shadows, so the cat would look pasted on.
- **The cat sheet:** 8 heads in two rows, where the second row repeats the first.
- **Tilly's frames:** the figures change size and drift from frame to frame, and each stands on a painted ground shadow (the engine draws its own).

The fix for all of these is in the prompts below. **Attach `backgrounds/attic.webp` to every prompt** as the style reference, then paste the prompt.

**Every sprite prompt ends with this (copy it in full):**
> Use the attached painting ONLY as a style reference: match its loose gouache brushwork, soft painted texture, thin warm-brown ink outline that varies in thickness, warm amber lantern light from the upper left and soft lavender-violet shadows. Do NOT draw the room. NOT vector art, NOT a sticker, NOT a thick even outline, NOT cel-shaded. Background: one solid, flat, pure blue (#0000FF) from edge to edge, like a blue screen, with no gradient, no floor, no ground shadow and no blue anywhere on the subject. Exactly 4 frames in ONE row, evenly spaced with clear blue gaps between them; the subject is the same size and in the same place in every frame (only the described part changes). 16:9.

1. **Biscuit peeking** (one row of 4): "An orange tabby cat's head peeking up from behind a cushion, seen from the front: two pointed ears with pale pink insides, round green eyes, a small pink nose, soft fluffy cheek fur, warm ginger with darker painted stripes. Cut off flat just below the nose (the cushion hides the rest). Frame 1: ears up, eyes wide open. Frame 2: same, but the left ear flicks sideways. Frame 3: a slow sleepy blink, eyes half closed. Frame 4: eyes open, glancing to the left." + the ending above.

2. **Tilly standing** (one row of 4, full body, facing the viewer): "A cheerful 7-year-old girl, small and round-faced, with curly auburn hair in two puffy pigtails tied with yellow ribbons, freckles, a red knitted cardigan over a yellow dress, red-and-white striped socks and brown shoes. Her feet are on the same line in every frame. Frame 1: standing, hands behind her back, smiling. Frame 2: up on her toes. Frame 3: leaning a little to her left. Frame 4: head tilted, big grin." + the ending above.

3. **Tilly walking** (optional, one row of 6, side view facing right): "The same girl walking to the right in a bouncy, happy stride, a full walk cycle in 6 frames, arms swinging, pigtails bouncing; same size and the same foot line in every frame." + the ending above, with "Exactly 6 frames" in place of 4.

4. **The open round door** (a painting edit, not a sprite): in Gemini, attach `backgrounds/edit_masks/attic_door_masked.png` (the wooden door filled magenta) and say: "Repaint ONLY the solid magenta area of this painting, and keep every other pixel exactly as it is. The magenta circle is the inside of a round wooden door in a brass rim. Paint the door swung open inward and away from us, so we see through the round doorway: warm golden lamplight spilling out, and the top of a narrow wooden staircase going down beyond it. Match the painting's loose gouache brushwork, thin warm-brown ink outline and lantern light. Keep the brass rim untouched. No magenta left anywhere."

5. **Pepper without the yo-yo** (a painting edit): attach `backgrounds/edit_masks/attic_yoyo_masked.png` (the yo-yo and its string filled magenta) and say: "Repaint ONLY the solid magenta area of this painting, and keep every other pixel exactly as it is. Paint what is behind it: the rocking horse's dappled grey chest and leg, and the pale lavender wall behind, continuing the shapes and brushwork around the magenta exactly. No yo-yo, no string, no magenta left anywhere."

Done (Nov 2026): both edits are in. From these I cut two sprites: the open door, shown once the code is entered, and the yo-yo, which becomes a sprite on Pepper's nose strap that disappears when Tilly takes it. The room's background becomes the yo-yo-free painting. Edits are merged into the original with only the edited area blended in, so the rest of the room keeps its sharpness.

Send the results as they are; I key the blue, trim, line the frames up on the feet and place them in the room.

## Pass 2 art (history, Dec 2026)

1. **Magnet and key glint painted out**: attach `backgrounds/edit_masks/attic_magnet_glint_masked.png`. "Repaint ONLY the two solid magenta areas of this painting, and keep every other pixel exactly as it is. Paint what is behind them: on the shelf, the bare wooden shelf top and the wall behind it (no magnet); in the floor crack, the dark empty gap between the boards (no key, no sparkle). Match the painting's brushwork, outline and light. No magenta left anywhere."
2. **The toy chest open**: attach `backgrounds/edit_masks/attic_chest_open_masked.png`. "Repaint ONLY the solid magenta area of this painting, and keep every other pixel exactly as it is. The magenta covers the top of the blue star-painted toy chest and the wall above it. Paint the chest's domed lid swung open and leaning back against the wall, its inside showing, with a teddy bear's ears and the top of a striped toy sailboat peeking out. Same chest, same blue and gold stars, same brushwork, outline and lantern light. No magenta left anywhere."
3. **Tilly talking** (a sprite sheet): attach `sprites/raw/tilly_idle_raw.webp` and say: "Use the attached sheet's FIRST girl as the exact model: same girl, same pose (hands behind her back, facing the viewer), same size, same clothes, same painted style and outline. Draw her 4 times in ONE row, evenly spaced with clear blue gaps, identical in every frame except her mouth: Frame 1 mouth closed in a soft smile. Frame 2 mouth slightly open. Frame 3 mouth open wide, as if saying 'ah', a little of her teeth and tongue showing. Frame 4 mouth small and round, as if saying 'oo'. Background: one solid, flat, pure blue (#0000FF) from edge to edge, like a blue screen, no gradient, no floor, no ground shadow, no blue on the girl. 16:9."
