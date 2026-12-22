# Art Guide — Generating, Processing, Sizing, and Placing Adventure Art

> **For:** builders and AI agents making pictures for an adventure. Most of it was learned the slow way on *The Harvest*, then tested on Tilly and Blackmarsh: what made a picture get rejected, and the prompt or script that fixed it.

The engine renders two kinds of art on top of each other: backgrounds, and sprites and item icons laid over them. **The rule is one sentence: every sprite matches the hero's fidelity, not the background's.** What that means depends on the game's art style, which you pick once per adventure and write at the top of its `design.md`:

| Art style | Backgrounds | Hero, sprites, poses and item icons | Example |
|-----------|-------------|-------------------------------------|---------|
| **Pixel-art game (the default)** | Real low-resolution pixel art (`setting.pixel_art`, 480x270 for new games) | The same pixel art on the **same grid** as the rooms ([Pixel-Art Games](#pixel-art-games)), made by [the house style](#the-house-style-follow-the-water) | Follow the Water, Blackmarsh (480x270) |
| **Sierra painted (VGA sprites on gouache)** | 2D gouache, visible brushstrokes (Sierra *King's Quest V/VI* backdrops) | **VGA pixel art**: hand-placed pixels, limited palette, crisp dark outlines, stepped shading. A smoothly painted prop next to a pixel-art hero looks pasted in | The Harvest |
| **Storybook (painted sprites)** | 2D gouache | **The room's own gouache**: hero, creatures, poses and props painted in the same brushwork, with the approved room attached to every prompt as the style reference (agent guide → 3. Style: Match the Room) | Tilly and the Attic Door |

The single most common rejection in review was a sprite whose fidelity didn't match the hero's: *"too painterly"* next to a pixel-art hero in The Harvest, a pixel-art icon next to Tilly's painted one. **Every new adventure is a pixel-art game in [the house style](#the-house-style-follow-the-water) unless the builder asks for painted art** (owner, Dec 15 2026; the house style Dec 16 2026): its recipe and prompt templates are in [The House Style (Follow the Water)](#the-house-style-follow-the-water). The background templates below are the Sierra-painted ones, for a builder who asks for painted rooms; for a storybook game swap the sprite template's pixel-art clauses for "painted in exactly the same gouache style as the attached room".

---

## Table of Contents

1. [Background Prompts](#background-prompts)
2. [Sprite and Item Prompts](#sprite-and-item-prompts)
3. [Processing Pipeline](#processing-pipeline)
4. [Reference Pictures at True Size](#reference-pictures-at-true-size), [Redrawing a Room: One Picture at a Time](#redrawing-a-room-one-picture-at-a-time), [Editing an Approved Painting](#editing-an-approved-painting-masks-never-the-edit-itself), [Floor Masks](#floor-masks-the-floor-he-may-stand-on), [Painted Facts](#painted-facts-reconcile-the-painting-with-the-script)
5. [Sizing](#sizing)
6. [Placement](#placement)
7. [Inventory Icons](#inventory-icons)
8. [Composite and Procedural Sprites](#composite-and-procedural-sprites)
9. [Case Study: The Vent Maze](#case-study-the-vent-maze-rooms-that-belong-together): how to make a set of rooms that belong together
10. [Pixel-Art Games](#pixel-art-games): one pixel grid for rooms, sprites and portraits
11. [The House Style (Follow the Water)](#the-house-style-follow-the-water): the default look, its recipe and its templates
12. [Cover Pictures](#cover-pictures): the picture on the adventure's card
13. [Verifying In-Game](#verifying-in-game)
14. [Checklist](#checklist)

---

## Background Prompts

**Who makes the pictures.** A person can paste these prompts into Gemini, or an agent with a Gemini API key can make them itself with `tools/advkit/imagegen.py`. Every API picture is billed, so the agent guide's "Making the Pictures Yourself" sets the rules: many things to one sheet, the cheap model for icons and props, no test pictures, and a budget.

> These are the **painted** templates, for a builder who asks for painted rooms. A pixel-art game (the default) uses [the house style](#the-house-style-follow-the-water).

Generator: Google Gemini image models ("Nano Banana"). Output 16:9, 1920×1080 or 1376×768.

Every prompt **opens** with:

```
2D gouache illustration, game background art in the style of 1990s Sierra On-Line King's Quest V and King's Quest VI. Visible brushstrokes, soft color gradients, NOT photorealistic, NOT 3D rendered. 16:9 aspect ratio, 1920x1080.
```

and **closes** with:

```
Low camera angle looking UP from knee-height — [what that means in this scene]. Saturated colors despite the dark mood — [palette-specific color description]. No text, no UI elements, no characters.
```

Rules that matter:

- **No characters, no loose props you will want to interact with.** Anything the player picks up should be a separate sprite (it has to disappear when taken). Fixed scenery the player only looks at can be painted in.
- **Anchor a palette per adventure** and repeat it in every prompt (The Harvest: bioluminescent teal/green, amber stasis fluid, rust, bone).
- **Leave walkable floor** in the lower third where the character stands.
- Describe interactive scenery explicitly ("an open morgue drawer at upper left", "a gap in the walkway with torn railing stubs on both sides") so hotspots have something to sit on.
- **No writing anywhere.** Gemini letters every sign, screen and label it paints, in readable English ("CONTAINMENT BREACH - LEVEL RED" on The Harvest's alien corridor) or near-letters, and anti-AI players spot it first. Say "no letters, words, numbers or symbols that look like writing anywhere: screens show abstract shapes and light", and check every screen, sign and label by eye at 2x before installing the painting (OCR and edge heuristics were tried on The Harvest's rooms and were wrong as often as right). A screen that must show something legible gets a glyph sheet attached; a lettered painting gets a masked edit (`advkit.edits`), not a code repair.

Full background workflow and more examples: `.claude/skills/adventure-builder/SKILL.md` § 2.

---

## Sprite and Item Prompts

Generator: Gemini image ("Nano Banana 2" worked well). Square 1:1 output (1024×1024).

### The template

```
Single game [prop sprite | inventory item] in the style of 1990s Sierra On-Line King's Quest V VGA pixel art: visible hand-placed pixels, limited 256-color palette, crisp dark outlines, flat shading with stepped dithered gradients. NOT painterly, NOT airbrushed, NOT 3D rendered.
Subject: [what it is, what it's made of, its size relative to a forearm/hand/body, and the one or two details that make it read at small size].
Colors: [3–5 named colors]. [Wear, stains, damage.]
[View angle: "side view, upright, opening to the right" | "three-quarter top-down, lying flat"].
[Adventure aesthetic: "Dark bio-organic alien starship aesthetic, King's Quest meets H.R. Giger."]
One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.
```

Why each clause is there:

| Clause | Reason |
|--------|--------|
| "VGA pixel art … NOT painterly" | Without it Gemini drifts toward smooth digital painting (the rejected look) |
| "flat solid pure blue (#0000FF)" | Chroma key. Pure blue barely overlaps skin, rust, bone, flesh, or green |
| "no blue tones on the object" | Any blue in the object is deleted by the key. If the object *must* be blue, use a green (#00FF00) key and `--color 0,255,0` |
| "no cast shadow, no floor" | The engine draws its own shadow (`shadow` field); a painted shadow doubles up and breaks the key |
| "one object, centered, generous margin" | Clean trim; nothing cut off at the frame edge |
| "the one or two details that read at small size" | Sprites render 20–150px tall. A barb, an eyelet, a buckle survives; fine engraving doesn't |
| explicit view angle | Must match how the object sits in the background (hanging, lying, wall-mounted) |

### Prompts that shipped (The Harvest grappling-line puzzle)

**Carcass hook** (world sprite and icon):
```
Single game prop sprite in the style of 1990s Sierra On-Line King's Quest V VGA pixel art: visible hand-placed pixels, limited 256-color palette, crisp dark outlines, flat shading with stepped dithered gradients. NOT painterly, NOT airbrushed, NOT 3D rendered. Subject: a heavy alien carcass hook used to drag bodies out of morgue drawers. One curved J-shaped hook of dark grown bio-metal, about forearm length, with a ridged bone-like texture like a vertebra or a talon. The tip is wickedly sharp with a small backward barb. At the top of the straight shank is a thick round eyelet ring big enough to tie a rope through. Colors: warm grey-green gunmetal with rust-orange corrosion, pale bone highlights along the ridges, a dried dark-red stain near the point. Shown upright in side view with the hook opening to the right. Dark bio-organic alien starship aesthetic, King's Quest meets H.R. Giger. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no text, no other objects. Absolutely no blue tones anywhere on the object itself.
```

**Restraint strap** (icon only; the world version is painted into the background):
```
Single game inventory item in the style of 1990s Sierra On-Line King's Quest V VGA pixel art: visible hand-placed pixels, limited 256-color palette, crisp dark outlines, flat shading with stepped dithered gradients. NOT painterly, NOT airbrushed, NOT 3D rendered. Subject: one long severed alien restraint strap, a thick leathery band of grown bio-material in muted fleshy red-brown, worn smooth and glossy from struggling, with pale sinew ribbing along its length. One end has a heavy bone-like buckle with extra smaller holes punched crudely near it; the other end is freshly cut, clean and slightly frayed. Lying in a loose S-curve coil, three-quarter top-down view. Dark bio-organic alien starship aesthetic, King's Quest meets H.R. Giger. One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no text, no other objects. Absolutely no blue tones anywhere on the object itself.
```

**Combined item** (the crafted result gets its own icon so the combination is visible in inventory):
```
Same style and background rules as before. Subject: the same barbed bio-metal carcass hook with the [line] knotted through its eyelet ring, the line trailing off in two loose loops. Compact composition for an inventory icon, centered, generous margin, flat solid pure blue (#0000FF) background, no shadow, no text.
```
Tip: say "the same [object]" and paste the original subject description again, so the combined icon matches the parts. Gemini will still improvise materials (it drew the strap as a golden rope here), so compare it against the part icons before accepting.

### Animated sprites

Ask for a horizontal strip: *"N frames in a single horizontal row, evenly spaced, identical size and position in each frame, only [the moving part] changes"*. Then process with `--cols N`. Check that the object doesn't drift between frames: the corridor emergency panel jittered because its two frames were 96px apart horizontally. Fix drift by cropping per frame or keeping a single frame.

### Guards: one reusable sprite (The Harvest hunter drone)

A guard is a hidden object with a sprite that a widget's `on_max_fail` (or any effect) shows and the room's exit hides again. The same art can block a doorway: place a second object over the door and gate the nav. See ADVENTURE_SCHEMA → "Pattern: noise, guards and hiding". The Harvest's `lab_hunter_drone` uses `sprites/hunter_drone.png`, made from this prompt (Gemini returned all four frames side by side in one image; `adventures/the-harvest/scripts/build_hunter_drone.py` cuts the quarters and keys them with one shared crop):

```
Game character sprite sheet in the style of 1990s Sierra On-Line King's Quest V VGA pixel art: visible hand-placed pixels, limited 256-color palette, crisp dark outlines, flat shading with stepped dithered gradients. NOT painterly, NOT airbrushed, NOT 3D rendered.
Subject: an alien hunter drone that guards rooms on a bio-organic starship. It hovers in mid-air with no legs: a lean, upright body about the height of a crouching adult, shaped like a segmented insect thorax of dark grown bio-metal, with a single large round lens at the top glowing hot red-orange, two long folded mantis-like grabbing arms tucked against its chest, and three short dangling sensor tendrils underneath. Vertebra-like ridges run down its back. It looks patient and predatory, not cute.
Colors: dark gunmetal green-grey body, bone-white ridges and arm tips, hot red-orange lens with a yellow core, faint red glow on the edges facing the lens. Small rust stains.
4 frames in a single horizontal row, evenly spaced, identical size and position in each frame, facing the viewer in a three-quarter front view. Only these change: the body bobs up and down by a few pixels (frame 1 middle, frame 2 up, frame 3 middle, frame 4 down), the lens turns slightly left, centre, right, centre, and the tendrils sway.
Dark bio-organic alien starship aesthetic, King's Quest meets H.R. Giger. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the drone itself.
```

Process it like any animated sprite (`--cols 4`), save as `sprites/hunter_drone.png`, and set the object's `sprite` to the new `file`, `frame_width`/`frame_height` and a `scale` that makes it about as tall as the player's head-to-waist (about 110–140 px on screen; the player is about 143 px). Keep `frame_rate` around 4 so it reads as hovering. A floating guard wants a soft, small shadow well below it (`shadow.offset_y` 20–30) to sell the height.

### Idle animations: one frame plus edits (the black cat)

For a creature or machine that should feel alive but stay in place, don't ask for a multi-frame strip; poses drift between frames, and the old cat even switched from sitting to standing. Instead:

1. **Generate one base frame.**
2. **Generate each motion as an EDIT of the base:** "Keep EVERYTHING identical … change ONLY: the eyes are closed in a slow blink." One small change per edit: a blink, an ear twitch, a tail flick.
3. **Attach the base to every edit, not the previous result.** If Gemini chains edits (the ear frame came back with the blink's closed eyes), you don't need to regenerate. Because the frames are pixel-aligned, transplant just the changed region (the ear box, the tail box) from the edit onto the base. Diff the frames first to find the regions.
4. **Key all frames with ONE shared crop** (the union bounding box). Cropping each frame separately shifts the content between frames and makes the sprite jitter.
5. **Order the sheet for natural rhythm.** Repeat the base frame and drop in each motion once: `base, base, base, ear, base, base, blink, base, base, tail` at 2 fps is a calm 5-second loop with occasional life.

**Dark or bluish subjects need a green key.** A black cat's fur has blue and violet highlights that a blue key would punch holes in. Generate on `#00FF00`, add "no green tones anywhere on the subject", and key green. The cat sheet is `sprites/black-cat.png`: 10 frames of 119×184 at scale 0.19, about 35px tall in the corridor.

### Close-ups from art you already have (the security console)

A close-up doesn't always need a new painting. The room's own background already shows what's behind the object, and a close-up is just a zoom. The security close-up is the Security Hub background cropped to the wall of screens behind the console, scaled to 1920×1080, blurred slightly and darkened (depth of field), with the console's detailed art chroma-keyed and laid across the bottom on a soft drop shadow (the retired script `compose_security_closeup.py`, readable in git history: `git show 650c745:adventures/the-harvest/scripts/retired/compose_security_closeup.py`; the close-up has since been retired). The painted wall screens then become hotspots (surveillance feeds, status screen) for free, and the close-up matches the room exactly because it *is* the room.

Pass `--cols 1` when keying a single wide image with `tools/process-chromakey-sprite.mjs`; without it the image is treated as several frames and cropped per frame, which leaves vertical seams.

### Idle animations for the player character

The same method works on the player, with two extra rules, because a person's colours and proportions are much easier to spoil than a cat's:

- **Make breathing procedurally, not with Gemini.** A "chest rising" edit came back slightly recoloured everywhere, so it flickered against the base. Instead, `adventures/the-harvest/scripts/build_player_idle.py` lifts the head and shoulders by 2px and stretches the torso band down to the waist with NEAREST resampling. The original pixels are kept, so it reads as a breath and not a redraw. It can't lift a frame whose head already touches the top of the cell (the front-facing frame), so that row only gets the base pose.
- **Take only the changed region from an edit, and colour-match it.** For the head turn, only the head box is transplanted from the Gemini edit, matched to the original by per-channel mean and standard deviation, so there is no seam. Gemini's output is mapped back into frame space by undoing the reference placement (centre crop, ×1/3), keyed, and despilled.
- **Reject edits that redraw the body.** A fist clench grew the hand past the outline, and a weight shift repainted the legs and torso; both flickered and weren't used.

The sheet order is `base, base, breath, base, base, breath, base, look, look, look, base, breath`: 12 columns at 2 fps, a 6-second loop. Row 0 faces right and row 1 faces the camera. The helmet rides on the same frames (below), so it rises with each breath.

**Things he wears are one picture, not more sheets.** Give the item a `wearable` with `anchor: "head"` and give each sprite set a `head` point per frame (`anchors`); the engine draws the one picture on the point, so breathing and the walk bob carry over (ADVENTURE_SCHEMA → Character Sprite → Wearables). `tools/advkit/anchors.py` → `head_points()` finds the head in every frame (the top rows of the figure). The Harvest's `scripts/build_helmet_anchors.py` writes the points for the idle, walk and talk sheets and sizes the helmet to 1.8 × the head's width, so the dome encloses the whole head; re-run it whenever the plain sheets change.

**Keep every frame's feet on the bottom row of its cell.** The engine anchors sprites at bottom-centre, so a frame whose figure ends higher up floats. The camera-facing rows of the idle and walk sheets once ended 120 px early (he hovered about 42 screen pixels whenever he faced the camera); check with `Image.getbbox()` per frame that the bottom is within a few pixels of the frame height. The character's shadow is one global `character.shadow` with `offset_y: -5`, so its dark centre sits just above the soles; avoid per-view shadow overrides.

### Walk cycles: name legs by depth, and make the far-leg half in code

In a side view Gemini always draws the leg in front as the near, lit leg, however the prompt names it ("left", "right", "far", or an edit asking to swap them): every stride comes back with the same leg forward, so only one leg ever seems to walk. A prompt can't fix this. Ask for the half it draws well, one sheet of near-leg stride, pass, the same stride with the near arm forward, pass, with an identity sheet (the hero standing, no strides) and a pose guide (mannequins, near limbs orange, far limbs purple) attached. Then make the far-leg frames by swapping the two legs' tone levels in code. Method and code: the agent guide, "Walking: the standard method"; `adventures/halfmoon-ledge/scripts/build_sprites.py` (`swap_legs`) and `make_walk_pose_guide.py`.

### Cleaning up the player's sheets (halo, specks, hops, sliding feet)

Keyed frames look fine on the sheet and janky in motion. `adventures/the-harvest/scripts/clean_player_sprites.py` fixes the player's sheets in one pass. It reads the sheets as made, in `sprites/source/`, which it never writes, and writes `sprites/character_{walk,idle,standup,rope}.png`. Then re-run `build_talk_sheet.py` and `build_helmet_anchors.py`, which are built from them. If you rebuild the idle with `build_player_idle.py`, copy its output into `sprites/source/` first. What it does, and why:

- **Hard alpha.** The walk frames had about 2,800 half-transparent edge pixels each, which drew as a soft light or dark rim over the paintings. Every pixel is now either solid or gone.
- **No halo.** Edge pixels much lighter than the figure just inside them are keying leftovers. They are removed.
- **No specks.** One-pixel whiskers, and any piece not joined to the body, are dropped. The keyed outline had left loose dark fragments around his legs and hair.
- **Solid cloth.** His grey-blue trousers were partly keyed away, leaving pale, see-through patches. Gaps up to about 5 px below the tunic's hem are closed, and the half-transparent pixels are repainted from the solid cloth around them.
- **One ground row.** Every standing frame's lowest pixel goes on row 405. One walk frame had both feet 10 px up, so he hopped once a stride. The walk also stood 4 px lower than the idle, so he dipped when he set off.
- **One facing per row.** The old camera-facing walk row had two side-on frames, so he turned sideways every other step. The six-frame walk below replaced it.

Two more things decide how the walk reads:

- **Smooth scaling when shrunk.** The engine draws character sprites with smooth scaling whenever they are shrunk (scale below 1), and pixel-exact only when they are blown up. At a third of their size, nearest-neighbour drops pixels unevenly and the edges shimmer.
- **Frame rate matched to the stride.** If the cycle moves him less or more than `walk_speed` per second, his feet slide. Follow the planted boot frame by frame on the side row (feet as blobs on the ground row, in units = sheet px × `scale`): it must move back the same amount every frame, and `walk_speed / frame_rate` is that amount. Gus's move 21-24 a frame against his 20. But choose the pace first (about 6 s across the screen at his usual depth): The Harvest's pilot moves his boot 10.0 units a frame, a short drawn stride, so at the pace chosen for it (`walk_speed` 160) he plays at 12 fps and accepts a 35% slide; 50 at 5 fps held the feet still and was "wayyy too slow" (the agent guide, "Choose the pace first").

**The walk came from Gemini, one sheet per direction, on the standard method** (runbook https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp; references from `scripts/build_walk_refs_v3.py`). Each sheet is a 3 × 2 grid of six frames on flat blue, kept in `sprites/raw/walk_v3/` (`side_try2.png`, `front_try2.png`, `back_try1.png`).
- The side frames alternate legs (the near trouser leg is lighter, with a knee patch): 0 near-leg stride, 1 pass, 2 far-leg stride, 3 far-leg stride, 4 pass, 5 near-leg stride. Frames 2 and 5 should have been reaches (the swing foot in the air in front, as the stick guide drew it) but came back as a second stride with both feet down, so in six-frame order the planted boot moved back 15, 11, 0, 16, -3 and 6 units a frame and skated about 9 units every frame. The first whole sheet and the stick-leg swap edit led with the near leg in every frame; this second whole-sheet run alternated them.
- `scripts/build_walk_v3.py` keys the blue (`advkit.keying`), uses frames 0, 1, 3, 4 of every sheet (stride, pass, stride, pass) and scales each frame to the idle's height (276 px side, 281 front and back). Each frame is scaled on its own: Gemini drew each sheet's bottom row with legs about 4% longer than the top row's, and one factor per sheet made his head sink and rise once a cycle.
- It lines up each frame's head and shoulders with the idle's, then shifts the side frames a few pixels (`SIDE_SHIFT`, ±11 sheet px) so the planted boot moves back an even 10.7 units a frame (the head stays within 4 units of still), and puts the planted foot on the ground row. Front frames 2 and 5 came back with darker trousers; `tone_like()` matches them to the others (they are unused in four-frame order).
- It writes `sprites/source/character_walk.png`: 4 × 3, rows right, toward the camera and away. `clean_player_sprites.py` then finishes it.
- A real six-frame cycle (two reach frames) needs a new side sheet, drawn by whoever makes the pictures.
- Don't hold a walk frame as a standing pose: every one has a foot lifted, which looks odd when he stands still. The idle keeps its own frames. With no away row it falls back to the side pose, and the engine skips the talking frames when he faces away.
- Asking for the trousers in "warm grey-brown with no blue tint" kept the keying from eating them.
- From behind, the helmet's visor and hoses would show through his head. The away rows use a back view instead, `sprites/emergency_helmet_back.png` (`build_helmet_back.py`: a shaded copper dome with patina, a ridge and a neck ring).

### Talking: draw only the mouth

A talking pose used to be the whole sheet again once per mouth shape: Tilly's sitting sheet with four mouths was
3.3 MB on top of the 0.85 MB sheet itself, and the rocking-horse ride 1.6 MB. Only the mouth changes, so ship only the
mouth: a `talk_overlay` (ADVENTURE_SCHEMA → "Talking overlays") is a small sheet of mouth patches, one row per shape
(closed to wide open) and one column per frame where the face moves, plus where each patch goes in the frame. The
sprite keeps animating underneath and the patch is drawn over it while the voice plays.

Make the full talking sheet the way you always did (mouths blended onto every frame), then cut it down mechanically:

```python
from advkit import sprites as S
_, spec = S.talk_overlay("sprites/tilly_sit.png", "sprites/tilly_sit_talk.png", 366, 592, columns=11, shapes=4,
                         out="sprites/tilly_sit_mouth.png")
print(spec)   # {file, frame_width, frame_height, shapes, columns, anchor}: paste it as the sprite's "talk_overlay"
```

It finds every pixel that differs from the base frame in any shape, takes the box around them (one size for all
columns), and writes one column if every patch is the same picture. Tilly's sit: 3.3 MB → 0.11 MB (89×51 patches);
the ride: 1.6 MB → 0.03 MB. Then drop the full talk sheet from the package. It only fits a sprite whose frames are the
same face as the talk sheet's: a talk set made from one idle frame (shown frozen while he speaks) is not a per-frame
patch; keep it as a `talk` set unless the idle's face is still in every frame.

### When a result is too painterly

(Sierra-painted games only. In a pixel-art game nothing is ever averaged: see [Pixel-Art Games](#pixel-art-games).) Re-prompt first. If the shape is right but the rendering is too smooth, quantize it:

```python
# 3× downscale + 96-color palette + nearest-neighbour upscale ("more KQ5 pixelation")
from PIL import Image; import numpy as np
im = Image.open('sprite.png').convert('RGBA')
small = im.resize((im.width // 3, im.height // 3), Image.BILINEAR)
q = small.convert('RGB').quantize(colors=96, method=Image.Quantize.MEDIANCUT).convert('RGBA')
a = np.array(q); a[:, :, 3] = np.array(small)[:, :, 3]
Image.fromarray(a).resize(im.size, Image.NEAREST).save('sprite.png')
```
2× / 128 colors is subtle; 4× / 64 colors is too blocky (NES look). 3× / 96 matched the character.

Never "pixelate" by blurring down and back up with bilinear filtering. That produces mush, not pixel art.

---

## Processing Pipeline

**For a new adventure, process sprites with a build script on `tools/advkit`** (`advkit.sprites`: key, clean, split, scale, align, sheet; `advkit.pixgrid` in a pixel-art game), so every picture can be rebuilt the same way (tools/advkit/README.md; agent guide → Build Scripts). The node tool below is the quick path for a one-off single sprite:

```bash
# 1. WebP → PNG (node-canvas may not decode WebP)
convert input.webp input.png

# 2. Key out the blue, despill the edges, trim tight
node tools/process-chromakey-sprite.mjs input.png --cols 1 --padding 0 --threshold 110 --out sprites/thing.png
#    --cols N        frames in a horizontal strip (animated sprites)
#    --threshold     colour distance from the key. 80 is default; 110 handles Gemini's
#                    off-pure blues like rgb(4,53,252). Raise if a blue haze remains,
#                    lower if dark-blue outlines are eaten
#    despill is ON by default: pixels within 2px of the removed background get their
#    blue cast neutralised. Without it you get a purple/blue fringe (the old bones sprite)

# 3. Single-frame sprites: make sure the PNG is trimmed (the tool trims; this is a safety net)
convert sprites/thing.png -trim +repage sprites/thing.png
```

**Verify on both a dark and a light backdrop.** Fringe that's invisible on dark teal shows up on white, and the reverse:

```bash
convert sprites/thing.png -background black -flatten /tmp/check_dark.png
convert sprites/thing.png -background white -flatten /tmp/check_light.png
```

Look for: blue/purple fringe, holes punched through the object (blue inside it got keyed), stray specks extending the bounding box, and enclosed regions that should be transparent (inside an eyelet, between rope loops) that stayed blue.

Keep the processed PNG's real dimensions in the JSON: `frame_width` × `frame_height` must equal the trimmed frame size.

---

## Reference Pictures at True Size

The biggest single fix for sprites that don't fit their room (Tilly, Blackmarsh and The Harvest all paid for it): **Gemini draws a figure at whatever size the reference shows.** Before asking for a pose, a person or a prop the hero stands next to, make a reference picture yourself and attach it:

1. Crop the room painting around where it happens.
2. Paste the hero's real game sprite into it **at the size he is in the game at that spot**: `frame_height × character.scale × the floor's depth_scale at his feet` (in 960×720 units; ×2 for a 1920×1080 painting), feet on the same floor line the new figure will use. In a pixel-art game, at scale 2.0 on the room's grid.
3. Draw thin guide lines at his head, chin and soles if the new figure must line up with him.
4. Attach it to the prompt and say the ratio in words too ("the lid's front edge is at about her shoulder height").

Tilly's first ride came back with her as tall as the rocking horse because the reference showed her that size; `sprites/raw/ref_pepper_and_tilly_v2.png` (true size) fixed it. Make the references with `advkit.refs.true_size(adventure, view, at=(x, y), layers=…, crop=…, zoom=2, guides=True)`, which reads `character.scale`, the frame and `walk_area.depth_scale` from the JSON (never a copied depth formula: it drifts when the floor changes), and keep them under `sprites/raw/` or `art_refs/`. When the pose comes back, check it in place with `node tools/preview-hotspots.mjs adventure.json <view> --pose <object id>` (the pose at its anchor beside a ghost of the hero at the spot he plays it from, with both heights printed). The agent guide's Showcase Recipe has the pose-sheet lessons that go with this.

## Redrawing a Room: One Picture at a Time

**Redraw one picture at a time: one call, evaluate it yourself, get it reviewed, then the next. Never a batch pass** (the owner, Dec 22 2026, after nine of the Marguerite's rooms were redrawn at once, twice, and copied each other's faults). For each room: attach the room's current picture unfiltered, with only its faults masked flat grey, and describe each grey patch positively ("the back wall stands in soft shadow, a deeper teal", not "no light wedge"); make one call; compare it with the room it replaces at 300% yourself, and set it aside unless it is clearly better on every listed fault with no new one; have a fresh reviewer judge that one room from the before, the after and the fault list; then install, refit, check and push before the next room. After two failed tries on one room, stop and work out why the prompt failed. **Never filter a layout reference**: Gemini copies it closely, smears and all.

## Editing an Approved Painting (masks, never the edit itself)

A Gemini ("Nano Banana") edit re-renders **every** pixel a little softer and sometimes repaints outside what it was asked to change (The Stasis Hold lost about 70% of its sharpness; Tilly's attic once lost a screen it was never asked to touch). So:

1. **Make a mask yourself:** the original painting with the area to change filled pure magenta (#FF00FF). Attach the original and the mask, and say "Repaint ONLY the magenta area: <what goes there>. Keep everything else exactly as it is: same size, same framing."
2. **Merge, don't install:** take only the masked area (feathered a little) from the edit and paste it into the original. `advkit.sprites.merge_edit(original, edit, box)` does a box; `advkit.edits.merge(original, edit, magenta(mask))` takes a magenta mask and also aligns an edit that came back rescaled, cropped or as a screenshot (`adventures/the-harvest/scripts/merge_bg_edit.py` is its command line). In a pixel-art game, crop the edit to the original's size (never resample) and read it on the room's grid.
3. **A state change becomes a sprite, not a second painting:** `advkit.sprites.changed_only(before, edit)` cuts out only what the edit changed (a door ajar, a lid open) as an RGBA sprite shown with `show_object`.
4. **A thing the player can take is painted out of the background** (an edit) and becomes a sprite, or it stays on the shelf after pickup.

Keep masks and raw edits under `backgrounds/edit_masks/` and `backgrounds/edit_raw/` (working files the packer leaves out).

## Floor Masks: the Floor He May Stand On

Every room the hero walks in gets one more mask: the painting with **every bit of open floor where a person could stand** pure magenta (#FF00FF), kept as `backgrounds/floor_masks/<view>.png` (a working folder the packer leaves out). The floor polygon is traced from it (`advkit.floors.walk_area_from_mask`) and proved against it (`preview-hotspots --check --mask`), so the floor follows the painting, not a guess. The agent makes the mask itself; no person needs to paint it:

1. **Fill from seeds.** `advkit.floors.floor_mask_from_painting(painting, seeds, out=mask_png)` flood-fills the floor from seed points (960x720 units). Put a seed on every differently lit patch of floor: a pool of lamplight, a sunlit stripe, a puddle, the glow from a doorway. For a pixel-art game pass `grid=` (the cell size of the installed upscale, or `"auto"`): the fill runs on the room's own game pixels, so a dithered floor reads as one colour and a one-pixel outline stops it.
2. **Look at it once** (`node tools/preview-hotspots.mjs adventure.json <view> --clean --mask <mask>` tints it on the room) and fix what colour can't tell, with boxes `[x, y, w, h]` or polygons in 960x720 units:
   - `exclude` furniture that has the floor's colour (a steel bunk on grey concrete), **from its top down to its base**, so the floor behind it goes too: he is always drawn over the painting, and standing behind a thing makes him look like he stands on it;
   - `exclude` walls of the floor's colour along their foot (Blackmarsh's concrete yard: the back wall and both side fences), and a small thing at a wall's foot he must not stand behind (a dandelion, a basketball);
   - `include` floor-level things he may stand on that the fill stops at (a drain grate, a puddle).
   - `exclude` big foreground leaves by box: they are green like ground cover, so a fill or a hand-drawn polygon takes them for floor, and an arrival there puts the hero standing on a leaf in front of the camera (Follow the Water's grove, round 7). `preview-hotspots.mjs --check` notes an arrival on the floor's front edge with no way out in front of it.
   - `exclude` **everything painted in the foreground, from its top to the frame's foot** (owner, Dec 20 2026: "she can't be walking on top of that stuff"): flowers, ferns, grass tufts, roots, rocks, logs, stumps, a fire ring, crates, wreckage. A box `[x0, top, x1 - x0, 720 - top]` cuts the thing and the ground in front of it (Follow the Water's `F(x0, x1, top)` in `build_floors.py`, with shared boxes for the frame plants every room repeats). Then look at the walks (`preview-hotspots.mjs … --walks`), and keep a corridor about 33 units tall and 49 wide where the floor must stay in one piece: the tracer keeps only the largest piece, so a cut that splits the floor silently drops the rest (Follow the Water's `build_floors.py` warns on a split).
3. **A dark copy of a room** (night, lights out) reuses the lit room's mask: `save_floor_mask(day_mask, night_painting, path)`; a dark painting is too dark to tell floor from wall by colour.
4. **Only when the fill can't find the floor** (a floor painted in the walls' colours with no edge between them), ask for it in the runbook: the room painting attached, "Paint every bit of open floor where a person could stand pure magenta (#FF00FF). Change nothing else: same size, same framing, no other edits." It is the same file.

Blackmarsh's `scripts/build_floors.py` is the worked example: seven rooms, the seeds and excludes for each with a comment, masks in `backgrounds/floor_masks/`, floors in `scripts/floors.json`. A painterly game in dark, close colours (The Harvest) floods up the walls on colour alone: there each room also gives `bounds`, the floor's outline where it meets wall, pit, railing or furniture base, read off the painting, and the fill decides inside it (`adventures/the-harvest/scripts/build_floor_masks.py`, fourteen rooms and a ledge).

## Painted Facts: Reconcile the Painting With the Script

When a painting arrives, look at it and list every countable or coloured fact the script, a widget or a clue relies on: buttons and their colours, balloons and their order, what sits on each shelf, how many bars, which way a door opens. Then **change the JSON and the lines to match the painting, or re-prompt**, before any line is recorded. Keep the list as a *Painted facts* table in `design.md`. Tilly's prompt asked for six buttons in six colours; the painting came back with eight (two yellows, two blues), and the keypad, the door's line and its recording all had to change after the fact. Then **rewrite the prompt in `design.md` to describe what was painted** (and the keypad's keys in the painted layout): the prompt is the next agent's template, and a re-generated room must come back the same. Make the build check it: `advkit.adventure.check_painted_keypad(design_prompt("design.md", "### 1."), widget)` fails when a room's prompt no longer names its keypad's key count and colours (Tilly's `make.py check --strict` runs it).

---

## Sizing

The viewport is **960×540 screen pixels**. A sprite's on-screen size is:

```
screen_width  = frame_width  × scale
screen_height = frame_height × scale
```

So: `scale = desired_screen_height / frame_height`.

Note: sprite size is in **screen** pixels; positions are in the **960×720 JSON** space. Y positions get multiplied by 0.75, sprite sizes don't.

### Reference: The Harvest, Act 1 (on-screen heights)

| Thing | Screen height | Notes |
|-------|--------------:|-------|
| Player character (frame) | 144px | 410 × 0.35; the visible figure is **~97px** tall. Compare props to this |
| Cataloguer robot | 112px | Large machine, mid-depth |
| Maintenance hatch | 155px | Wall feature, near the camera |
| Emergency cabinet | 93px | Wall cabinet |
| Nutrient dispenser | 89px | Wall-mounted fixture |
| Carcass hook (morgue) | 60px | Oversized Choir hook on a drawer, mid-depth |
| Black cat | 34px | Small animal near the camera |
| Specimen tag | 26px | Hand-sized pickup |
| Neural tendril | 18px | Small pickup on the floor |

Rules of thumb:

- **Hand-held pickups:** 15–35px. Under ~15px nobody can click them. Note that `visual.animation` (`glimmer`) is only drawn on plain hotspots: an object with a `sprite` is rendered by `SpriteObject`, which ignores it, so a sprite pickup has to be findable by its own size and contrast.
- **Scale with depth.** Objects at the back of the room are smaller than the same object near the camera. Match the painted furniture around them, not an absolute size.
- **Readable beats realistic.** A pickup can be ~1.5× its "true" size if that's what it takes to read. The carcass hook is bigger than a forearm because it's a hook sized for the Choir, who are larger than the player.

---

## Placement

### Anchoring (the most common cause of misplaced sprites)

| Object kind | `position` means | Clickable area |
|-------------|------------------|----------------|
| Plain hotspot (no `sprite`) | **Top-left corner** of the box, in 960×720 space | the `size` box |
| Sprite object (`sprite` set) | **Bottom-center** of the sprite, in 960×720 space | the sprite's rectangle (`size` is only used by the editor) |

So a sprite whose `position.y` sits on the floor line stands on the floor; one whose `position.y` is the underside of a shelf hangs below the shelf.

To place a sprite at a point you measured on the background image:

```
json_x = img_x × (960 / IMG_W)
json_y = img_y × (720 / IMG_H)      ← use the point where the object's BOTTOM-CENTER should touch
```

### Make placement mean something

- **Put it where the story says it is.** The carcass hook hangs from the lip of an open morgue drawer, because it's described as "jammed into the lip of an open drawer".
- **Put it on a surface.** Things rest on floors, shelves, and slabs, or hang from edges. Nothing should float on a wall with no support.
- **Avoid the character's standing spot** and nav hotspots. Overlapping sprites steal clicks.
- **Leave hotspots alone** if the author tuned them in the editor; adjust your sprite instead and note any hotspot you think is off.

---

## Inventory Icons

- File: `items/<item_id>.png`, referenced by the item's `icon_file`.
- Canvas: **326×273 transparent PNG**, object scaled to fit **240×230** and centered. All Harvest icons follow this so they line up in the inventory bar.
- Rendered **28px tall** with smooth (not pixelated) scaling, so silhouette is everything. Pick a view where the shape is unmistakable.
- **Crafted items get their own icon showing the combination** (hook *with* line), so the player can see the state change.

```python
from PIL import Image
im = Image.open('processed.png').convert('RGBA'); im.thumbnail((240, 230), Image.LANCZOS)
c = Image.new('RGBA', (326, 273), (0, 0, 0, 0)); c.paste(im, ((326 - im.width) // 2, (273 - im.height) // 2), im)
c.save('items/my_item.png')
```

A pickup usually needs both: a **world sprite** (`sprites/`, sized for the room) and an **icon** (`items/`). Both can come from the same generated image.

---

## Composite and Procedural Sprites

Some art has to meet exact points in the background, like a line strung between two railing stubs that already exist in the painting. A generated image won't hit those points, so draw it:

1. Measure the anchor points in **screen** space (resize the background to 960×540 and zoom in with a coordinate grid).
2. Draw on a transparent canvas covering just that region at **2× resolution**, so you can use `scale: 0.5`.
3. Reuse processed art where you can (the rigged line reuses the hook sprite, flipped to cup the far railing).
4. Use the object's own palette with a dark outline pass so it matches the pixel-art sprites.
5. `position` = bottom-center of that region: `x = (left + right) / 2`, `y = bottom / 0.75`.

Example: `sprites/grappling_line_rigged.png` in The Harvest. A strap drawn as a quadratic curve from the near railing stump (553, 413) to the hook's eyelet, plus the hook flipped vertically so its curve rests on the far stub (623, 437). The canvas covers screen (538, 392)–(650, 466) at 2×, so `scale: 0.5`, `position: {x: 594, y: 621}`. It starts hidden and appears through `show_object` when the player crosses.

---

## Case Study: The Vent Maze (Rooms That Belong Together)

<p align="center"><img src="images/vent-maze-rooms.webp" width="900" alt="The Harvest's earlier vent maze, as painted: the shaft used as the reference, the junction, three generic duct frames, the gas passage, the fan chamber, the collapsed section and the exit passage" /></p>

These nine paintings were The Harvest's earlier vent maze (13 cells built from them; the shaft, the junction, two of the duct frames, the collapsed section and the exit still appear in the game, beside the generated v6 maze "The Colony"). They came out right on the **first Gemini attempt each**, slotted onto existing hotspots with small nudges, and read as one continuous place. Nothing about it was luck. This is the exact recipe. Use it for any set of rooms that must feel like the same building: a maze, a corridor run, the decks of a ship, the floors of a tower.

The prompts that shipped are in `adventures/the-harvest/vent-maze-design.md`, sections "Background Image Prompts" and "Maze Frame Prompts".

### Step 1: Anchor everything to one approved image

Pick an existing background the user already loves (here, `act1_ventilation_shaft.webp`). **Attach it to every prompt as a reference image**, and also describe its look in words, so the model has two anchors:

```
Same environment as the attached reference image: the interior of a cylindrical alien ventilation tube built from concentric ribbed bands of grown bio-metal, oxblood and rust-red with dark umber gaps between the ribs, glowing red emergency strip lights set into the ribs, thick pipes running along the floor edges, faint teal-green light in the far distance, deep shadowy vignette at the frame edges, claw-scratch marks gouged into the ribs. Keep the same brushwork, palette and lighting as the reference.
```

To write that paragraph, **look at the reference image and name what you actually see**: its geometry, materials, the palette as named colors, the light sources and where they sit, and its signature details. A generic "sci-fi vent" description drifts; a literal description of the reference doesn't. Put the paragraph between the standard opening and closing of the background prompt formula.

### Step 2: Write the composition from the hotspots, not the other way round

The rooms already had hotspots, so every prompt placed each feature where its hotspot already sat, expressed as **fractions of the frame**:

```
fraction_across = json_x / 960        fraction_down = json_y / 720
```

`gas_source` at (80,150) 200×350 became *"LEFT wall (left quarter of the frame, from about 20% to 70% down): a thick bio-organic pipe split open lengthwise…"*. Do this for every interactive object, every exit, and **the floor where the character stands** (*"the floor in the lower center is clear"*). Image models follow "from about A% to B% across, C% to D% down" well; they ignore pixel coordinates. Also state the vanishing point and camera ("tunnel recedes to a vanishing point HIGH in the frame, about 15% down"), because that decides where "forward" lands.

### Step 3: Dodge the "no characters" trap

The standard closing says "no characters". Gemini will then quietly drop skeletons and corpses that the scene needs. Replace it with:

```
No text, no UI elements, no people, no living creatures (the skeletal remains described above are part of the scenery).
```

### Step 4: Review the raw image against the hotspots before installing it

```bash
node tools/preview-hotspots.mjs adventures/the-harvest/adventure.json act1_vent_gas_chamber \
  --image ~/Downloads/gas.webp --out /tmp/gas_preview.png
```

The preview draws the image at the game's 960×540 viewport with every hotspot, sprite anchor, and the character's footprint on top. Then refit to the painting. These are the vent-room fixes, all small:

- **Nudge boxes onto painted features.** The junction's side exits moved inward onto the painted tunnel mouths, and the skeleton box grew to cover skull to feet.
- **Move exits onto what reads as the way forward.** The gas room's forward exit was on the ceiling; it moved to the tunnel's vanishing point.
- **Get the character off hazards and focal points.** In the Exit Passage the character was standing in the hatch hole, so he moved to open floor at lower left. In the fan room he moved left of the hub.
- **Move `ambient_lighting` lights onto painted light sources.** Light `x`/`y` are 0–1 fractions, the same numbers as Step 2. The starlight moved onto the hull crack and the warm glow onto the hatch.

Then screenshot the room in the running game (Step 10) before calling it done.

### Step 5: Generic frames are EDITS of a hero frame, never fresh prompts

For screens that must be interchangeable, pick one **hero frame** (here, the junction) and make every variant by **editing it**. Attach the hero as the reference, and use this pattern:

```
EDIT the attached reference image (the vent T-junction chamber). Keep EVERYTHING identical — the exact camera position and height, the ribbed oxblood-and-rust chamber shape, the curved ceiling with its row of glowing red strip lights and dripping overhead pipe, the rusty floor pipes curving in at the bottom-left and bottom-right corners, the open damp floor in the center, the brushwork, palette and lighting — and change ONLY the following:
1) The flat back wall in the center … is replaced by the dark round mouth of a tunnel continuing STRAIGHT AHEAD … from about 40% to 62% across and 22% to 58% down.
2) The round opening in the LEFT wall stays exactly where it is, but its inside is plain darkness (no yellow-green haze).
3) The RIGHT wall where the right-hand opening was is now solid curved ribbed wall … no opening at all.

Make it look like an ordinary, anonymous stretch of the same duct system: no scratched symbols, arrows or writing anywhere, no debris, no gas or haze, no unique landmarks — it must be indistinguishable from other generic duct screens. …
```

Why it works:
- **Freezing the camera.** "Keep EVERYTHING identical" plus a list of what to keep, naming the hero's own details (the strip lights, the corner pipes), locks camera, lighting and geometry. Fresh prompts never match each other that closely.
- **Numbered changes.** A short numbered list of changes, each tied to a screen region, stops the model "improving" anything else.
- **Clearing the hero's identity.** The hero frame had its own landmarks: scratched symbols and gas haze. The anonymity clause removes them from the variants. If a result adds any landmark (writing, a skeleton, a glowing panel), regenerate it, because landmarks defeat a maze.

### Step 6: Mirror instead of generating

Right-handed variants are horizontal mirrors of left-handed ones: three generations gave five frames.

```python
from PIL import Image, ImageOps
ImageOps.mirror(Image.open('act1_vent_maze_lf.webp').convert('RGB')).save('act1_vent_maze_rf.webp', quality=92, method=6)
```

Mirror the hotspots too: a box spanning `x … x+w` becomes `960−x−w … 960−x`, and mirror the character's `x` (`560` becomes `400`). Never mirror frames that contain text or numbers.

### Step 7: One hotspot geometry for every generic cell

Measure the hero frame once and reuse the same boxes in every cell. That's what makes art and clicks agree across 13 screens:

| Exit | Box (960×720 JSON) | Source |
|------|--------------------|--------|
| Left opening (W) | `(95,187)` 205×347 | junction's painted left mouth |
| Right opening (E) | `(660,187)` 205×347 | mirror of W |
| Forward tunnel (N) | `(380,210)` 220×255, or `(360,210)` on mirrored frames | the edit's forward mouth |
| Back (S) | `(150,660)` 660×60 | bottom edge strip, not painted |

Character at `(560,650)` (`(400,650)` on mirrored frames), clear of the forward mouth so it never covers the exit.

### Step 8: Design the maze for the frames you have

Work in **fixed-compass** terms: the camera always faces north, so left is W, right is E, forward is N and the bottom edge is S. Each cell's frame is determined by which of N/W/E it opens, and S is behind the camera so it needs no art.

| N/W/E openings | Frame |
|----------------|-------|
| N + W | left + forward (generated) |
| N + E | right + forward (mirror) |
| W | left turn (generated) |
| E | right turn (mirror) |
| none | dead end (generated) |

Lay out the grid using **only frame classes you have art for**. The Harvest has no generic T-junction or crossroads, so the only T is the painted junction landmark. Before building:

- every opening must have a matching opening in its neighbour (two-way);
- every cell must be reachable;
- add a loop and a dead end so getting lost is real;
- put the painted special rooms inside the grid as landmarks.

`vent-maze-design.md` has the grid, cell table and checks.

### Step 9: Generate the cells and the map from data

These two v3 scripts are retired (readable in git history: `git show 650c745:adventures/the-harvest/scripts/retired/build_vent_maze.py`, `…/draw_vent_map.py`); the current ones are `adventures/the-harvest/scripts/build_vent_maze_v6.py` and `draw_player_map_v6.py`, which work the same way.

- **`build_vent_maze.py`** (retired) turned the grid (`CELLS`) into views and nav objects using the Step 7 geometry, re-routed the special rooms' exits, and wrote per-cell hints. The hints come from a breadth-first search toward the gas room, so each one names the right direction. The script is idempotent: change the grid, re-run, and it rebuilds.
- **`draw_vent_map.py`** (retired) drew the in-game map from the *same* grid. Anything that must be accurate (a map, a diagram, a code) should be drawn from data, never AI-generated. Technique:
  - multi-scale value noise blended between two rust colors, plus brushed streaks, for the metal plate;
  - a riveted bevel border;
  - engraved strokes (a dark line offset 2px under a light line, three jittered passes) for passages;
  - simple glyphs for landmarks: skull, fan, hatch box, X, gouged bars;
  - yellow chevrons along the true route.

### Step 10: Verify like a player

```bash
node tools/validate-adventure.mjs adventures/the-harvest/adventure.json --views act1
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/the-harvest/adventure.json --views act1 --goal "state:airlock_override_panel!=locked"
```

Then walk it in the browser (Playwright recipe in [Verifying In-Game](#verifying-in-game)), covering:
- the true route;
- the loop;
- the dead end;
- a mirrored cell;
- the branch to the optional room;
- the long way round.

Screenshot every frame class next to the character, and check the map hint in several cells.

### What went wrong (so you don't repeat it)

- **Hint order.** `getHint()` returns the *last* matching hint, and several rooms had their always-true hint last, which masked the specific ones. Put unconditional hints first. The validator now warns about this.
- **Stale text.** After re-routing, old text still said "the right tunnel is a dead end". Grep the special rooms' look/hand text whenever routing changes.
- **WebP in node-canvas.** node-canvas can't decode WebP. `preview-hotspots.mjs` falls back to ImageMagick; other tools may need `convert in.webp in.png` first.

## Pixel-Art Games

A game drawn as real low-resolution pixel art (Blackmarsh: a 1990 VGA look) has one more rule: **everything shares one pixel grid.**

- Turn on `setting.pixel_art`: the engine draws every picture with hard pixels at any window size and snaps sprites to the grid. Without it the browser smooths the scaled-up backgrounds and everything goes soft. **New games use `{ "width": 480, "height": 270 }`** (owner, Dec 16 2026: the 1993 density; each game pixel a 2x2 block on the 960x540 stage, sprites at `scale: 2.0`, the hero 87 game pixels tall outdoors (Follow the Water) to 120 indoors (Blackmarsh)). The chunkier `{ "width": 320, "height": 180 }` (sprites at `scale: 3.0`; Halfmoon Ledge, the Millpond) only when the builder asks for an earlier, chunkier look.
- **Gemini's "pixel art" is already pixel art on its own grid** (Blackmarsh's rooms: about 2.87 raw pixels a cell; sprite sheets 2.7 to 5.7). Never shrink it with an averaging filter (BOX, LANCZOS) onto a grid that doesn't line up with its own: that mixes neighbouring cells and everything comes out blurry. Find the picture's grid (its cell size and where the cells start) and read each cell at its centre, in the picture's own colours, with no palette cut: **`tools/advkit/pixgrid.py`** (`grid_of`, `sample`, `cells`, `read`, `fit`, `upscale`; tested, documented in tools/advkit/README.md → Pixel-art games). Blackmarsh's `scripts/pixgrid.py` is where it started. `advkit.sprites.pixelate()` averages and is not for pixel art (it refuses unless told `allow_average=True`).
- Backgrounds: read on their own grid, one cell per game pixel, and saved 4x with nearest-neighbour (`build_backgrounds.py`). Blackmarsh's rooms come out at 480x270.
- Sprites: pick the size in game pixels (scale k = target / frame height in raw pixels), fit the grid's phase on the whole raw sheet with that step (`grid_of(sheet, 1 / k)`), then read each frame's crop with its offset in the sheet, and draw it at `scale` 2.0 (one sprite pixel = one game pixel; 960 / 480). A pose that "needs to be a bit bigger" gets rebuilt bigger, never drawn at 1.8: that makes its pixels a different size from the room's. For the same reason a pixel-art room has no `depth_scale`: non-integer scaling drops pixel rows and distorts faces.
- **A picture arriving on another pixel grid is a re-prompt, not a GRID override.** When a new picture's own cells are a different size from the room's (Blackmarsh's marsh came back on a coarser 5x grid), ask for it again at the rooms' pixel size; never force it onto the room's grid in a script or let it keep its own: either way its pixels are a different size from everything around it.
- Sprites cut from mask edits: crop Gemini's 1377-wide edit to 1376 (never resample it) and read it on the room's own grid, so its pixels land exactly on the room's (`build_state_sprites.py`).
- The bigger the shrink, the more detail a centre sample can skip (a face 10 pixels high loses its glasses). Make small people bigger in the prompt's layout or accept it; don't blur it back.
- Anything more detailed than the grid looks pasted on. A face seen through a 5-pixel slit is a 5-pixel sliver of face (an eye, the bridge of the nose, a collar), cut to the painted glass exactly and drawn in the room's colours; who it is goes in a framed portrait beside their lines ([Portraits](ADVENTURE_SCHEMA.md#portraits)), the way Sierra did it, at the sheet's own resolution. Blackmarsh's `build_people.py` finds the slit in the painting, reads the face so the head is 19 game pixels, takes the five columns from the near eye to the nose, and keeps a few of the face's own colours (the room has no skin tones).
- **A face the player must recognise is at least about 24 units tall and wide on the 960x720 stage** (frame size x scale; 12 game pixels in a 480x270 game), in any game. Smaller (a face at a door slit, a guard across a yard) is fine only when **every** line that character speaks carries a portrait, and in a game that shows portraits every speaking NPC gets one on every line (the hero, a tannoy and a narrator may be listed in `metadata.lint.no_portrait`). Blackmarsh's guards at the slit are 10 units wide and couldn't be told apart; Ruiz talked with no portrait while the others had one. The validator warns on both (`tools/lint/face-size.mjs`, `speaker-portraits.mjs`).
- **Prove it by numbers, not by eye:** `python3 tools/check-pixel-art.py adventures/<id>/adventure.json` checks that every background is a whole multiple of the game size and drawn in flat k×k blocks, and that every sprite's `scale` lands its pixels on whole game pixels with no soft edges (exit 1 otherwise). The validator also errors on a `depth_scale` in a pixel-art game and warns on an off-grid sprite scale. Headless browsers render in software and hide GPU blur, so a crisp screenshot proves nothing.
- **A small character may be drawn finer, declared:** a figure the grid can't hold (As Big as It Looks' Mrs. Quill, a mouse about 40 game px tall) may be read at 2 sheet pixels a game pixel (`scale` halved) and listed in `metadata.lint.fine_sprites` (`{"sprites/quill.png": 2}`); `check-pixel-art.py` then judges its blocks on its own pixel. Keep it to one or two supporting characters, never the hero or a room, and look at it at 100% beside the hero.
- **Code-drawn sprites are drawn at k=1; never scale a small drawing up for a bigger version.** A fire, a puff or a creature drawn in code is drawn one cell per game pixel at the size it shows; a 12-pixel flame scaled 2x or 3x for the big fire reads as blobs at two or three times the game's pixel (Follow the Water's fires, round 12). `check-pixel-art.py` warns on a sheet whose smallest run of one colour is 2 game pixels or more both across and down; a sheet coarse on purpose goes in `metadata.lint.coarse_sprites` with its reason (`{"sprites/sign.png": "a painted sign, blocky by design"}`).
- Then check it at 1440x900 and 1920x1080 with a zoomed crop: every edge should be a hard step, and a sprite's pixels the same size as the wall's.
- **Taking something out of a picture in code** (a beam, a lamp, a ship drawn into the painting, to make an earlier or later moment of the same shot): fill the hole on the game grid with `advkit.edits.patch_fill(low, hole, source)`, whole pixels copied from clean sky, sea or floor of the same picture at about the same height, the border first. Start the hole at the object's own outline, keep anything in front of it (a rail) out of the hole, and darken a lamp only inside its frame. Never rank-fill (each hole pixel given the colour of the same brightness on its row: the old shape's dither survives as a ghost) and never copy from one fixed offset (its rectangle shows). Look at the result at 200% beside the original, and through any dissolve between the two (Halfmoon Ledge's `build_intro.py`, round 10).
- **Check the filled hole's rim, by code and by eye**: `advkit.edits.seam_report(img, hole, ignore=…)` lists straight runs of the hole's rim (10+ game pixels) where the brightness steps across the rim and not across the lines a few pixels either side, a fill lighter or darker than the ring of picture round it on the same rows (`box`), and one with less pixel-to-pixel contrast (`smooth`); `ignore` is what stands at the edge for real (the tower, a beam drawn back over the sky). Fill each hole from a source that looks like the sky round it, grow it a few pixels past the object's outline, and fail the art script on a finding; save the hole masks under `backgrounds/source/` so the adventure's `make.py check` re-runs the report on the shipped pictures. Halfmoon's ship hole, filled from a light-sky-only source meant for the beam, came back a lighter box with a seam down its right edge that two fix passes missed (round 11); `seam_report` names exactly that box on the old pictures and nothing on the refilled ones. It also reports `residue`: a blob inside the fill darker or lighter than anything in the ring on its rows, sitting in fill that is otherwise flat (a scrap of the old object, or a colour the source shouldn't have carried in). Take the object you are removing out of the fill's read entirely: if you lay it back in somewhere (Halfmoon's turned ship), fill that spot too and draw it over the fill, because pixels you mean to cover still count as known texture to `patch_fill`, which copied her old rigging into the sky as a dark scrap (round 12).

### Prompts for a pixel-art game

Use [The House Style (Follow the Water)](#the-house-style-follow-the-water): the anchor room's opening (drawn from text with only a pixel-size reference), the style paragraph every other room opens with (the anchor attached), the sprite opening, the closings and the slots to fill for a new theme are all there, with the jungle prompts as the worked example.

If a picture comes back smooth, painterly or on another pixel grid than the rooms, re-prompt ("hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width)"); never pixelate it in code.

## The House Style (Follow the Water)

**This is the default look for every new adventure.** The owner called Follow the Water's art "absolutely perfect" (Dec 16 2026). Use this recipe for any theme, a lighthouse, a space station or a haunted school, unless the builder asks for painted art. Every picture in that game was made by the agent through the Gemini API, and each call is logged with its prompt, references and cost in `adventures/follow-the-water/scripts/prompts/` (`pictures.json`). Those prompts are the worked example below.

### What the look is

- **A 1993 VGA adventure screen, 480x270 game pixels.** Each game pixel is a hard square (2x2 on the 960x540 stage). The pixels are fine enough for leaves, faces and buckles, and coarse enough that every edge is a visible step. Nothing is smooth, blurred or painted.
- **Flat colour areas, dithered shading, crisp dark outlines.** Shapes are filled with two or three flat tones each, light falls in steps, and the transition zones are dithered (sun shafts, mist, the far trees). Every object and figure has a dark outline, and on sprites it is a near-black purple (`(24, 20, 30)`), not pure black.
- **Saturated colour even in the shade.** Shadows go teal and blue-violet, never grey or black, and the light is warm and golden. Each room has one or two small accent colours (red and orange flowers in the jungle) that pull the eye. The palette is not cut: a room read at 480x270 keeps Gemini's own colours (the crash clearing has about 42,000), so "a limited 256-colour palette" in the prompt sets the look, not a file limit.
- **Depth by value, not blur.** The foreground is dark and big (huge leaves, ferns and flowers framing the bottom corners), the middle is the lit stage where things happen, and the back fades into pale, dithered, misty colour. The floor where the hero walks is a clear, flat, lit area from about 60-66% down to the bottom.
- **Sprites lit like the rooms.** The hero, the NPCs and the items are drawn with the same outline, the same dithering and the same light: "warm golden sunlight from the upper left, teal and blue-violet shadows". Every sprite pixel is one room pixel (`scale: 2.0`), so the hero sits in the room like a figure painted on it, not a sticker on top.
- **Small life is drawn by code** on the game grid: fires, smoke, drips, glints, butterflies, a blinking frog, the talking mouth (`build_sprites.py`, `view.particles`). Gemini draws everything big; code draws the tiny moving details, which come out cleaner and cost nothing.

### The recipe, in order

Every step is one Gemini call with `tools/advkit/imagegen.py`: one complete prompt (the room or sheet's `.txt` in `scripts/prompts/`), the pictures to attach **in this order**, and where the result goes. Make them in this order, because each step is the style reference for the next.

| # | Picture | Attach, in order | Model, aspect | Comes back |
|---|---------|------------------|---------------|------------|
| 1 | **The anchor room**, drawn from text: the hub, the room the player sees first (Follow the Water's crash clearing) | **only** a pixel-size reference: a 480x270 room of *another* game drawn back at 1920x1080 (Blackmarsh's `adventures/blackmarsh/backgrounds/cell_day.webp`) | `gemini-3.1-flash-image`, 16:9 | 1376x768 on a 2.865-pixel grid: 1376 / 2.865 = 480.3 cells across, a true 480 grid |
| 2 | **Every other room**, one call each | the anchor room (`backgrounds/raw/crash.png`) | `gemini-3.1-flash-image`, 16:9 | the anchor's grid, palette and light (all eight rooms and the win card on 2.865 px) |
| 3 | **The hero's model sheet**: front, side and back standing, one row of three | the anchor room | `gemini-3.1-flash-image`, 16:9 | the identity reference for every later sheet of the hero |
| 4 | **The hero's walk and pose sheets**: the side walk (four frames, near-leg half), toward and away (eight frames), the poses on a 3x3 grid | the model sheet first; for the side walk also a pose guide (four mannequins, near limbs orange, far limbs purple: `pose_guide.py`); for a pose that must fit a room, a true-size reference ([Reference Pictures at True Size](#reference-pictures-at-true-size)) | `gemini-3.1-flash-image`, 21:9 for a row of 4-8, 1:1 for a 3x3 grid | the hero drawn the same in every frame |
| 5 | **NPCs, creatures and props**, a sheet each (a character's frames and his portrait on one sheet) | the anchor room | `gemini-2.5-flash-image`, 16:9 | good enough for anything that isn't the hero, at about half the price |
| 6 | **Every item icon on one sheet** (three rows of four) | the anchor room | `gemini-2.5-flash-image`, 4:3 | twelve icons in one call |
| 7 | **The win picture** | the room it shows (Follow the Water's river), not the anchor | `gemini-3.1-flash-image`, 16:9 | the last room, closer, with the payoff in it |

Settings: the default 1K size (no size option is passed; Gemini 3.1 Flash Image returns 1376x768 for 16:9), one take per picture, never retried, `--budget` set for the whole game. A call, run in the adventure's folder:

```bash
python3 tools/advkit/imagegen.py make @scripts/prompts/creek.txt backgrounds/raw/creek.png \
    --ref backgrounds/raw/crash.png --model gemini-3.1-flash-image --aspect 16:9 --budget 5
```

Done this way from the start, a nine-screen game costs about $1.10 in pictures: nine rooms and the win card at $0.067 ($0.67), four hero sheets at $0.067 ($0.27), and four sheets for the others at $0.039 ($0.16). Follow the Water spent about $1.90 because its rooms were first made on the old 320x180 grid and then made again (below).

**Before installing a room, check its grid**: `advkit.pixgrid.same_grid(new_raw, anchor_raw)` must say yes. A room on another grid is a re-prompt, never a resample.

**Then check its edges against the others.** A room drawn with the anchor attached copies what the prompt leaves unsaid, and that is usually the frame: Follow the Water's jungle rooms all came back with the crash's left third (its dark path climbing up and left) and its right one (a pale trunk with vines, an orange heliconia and a big glossy leaf at the foot) until the owner saw it (Dec 21 2026: "it's going to scream AI created"). Say in every room prompt what stands at each edge. Once the rooms are in, run `python3 tools/check-edge-copies.py adventures/<id>/adventure.json` (every pair of walking rooms, the left and right thirds at 240x135, near-black fill left out; exit 1 over 10%; a game's `make.py check` runs it) and look at the thirds side by side. Fix a copy by **redrawing the room whole**, never by merging a strip onto it (owner, Dec 22 2026: "give it an example and then have it regenerate the entire background ... don't superimpose a bunch of weird shit on it"): one call with the room as built attached as the example of its layout, a prompt that says "Redraw the attached picture as one fresh, finished painting of the same place", lists what stays where by frame fractions (read off its hotspots and floor), describes its two edges new (a place of its own: stone, a tree of another kind, a ruin, a bank, with any way out kept low on its side) and names the shared motifs it must not paint. Read it on its grid, keep the old raw and example in `backgrounds/raw/source/`, refit the floor's foreground cuts, exits and stand spots, and re-prove the floors (Follow the Water's `build_rooms.py` `REDRAWN`, `scripts/prompts/<room>_redraw.txt`: twelve rooms, all first try). A pair alike by design (one room seen twice, a shared stair, open sky) goes in `metadata.lint.edge_copies` with its reason.

### The templates

Copy them as they are and fill each `{{SLOT}}`. The slots are the only words that change between themes; everything else is what makes the look. Keep the prompts in `scripts/prompts/` (a shared `_style.txt` and `_end.txt` stop them drifting).

**1. The anchor room.** Opening:

```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, drawn at a resolution of 480x270 pixels and scaled up 4 times with hard square pixels to 1920x1080: every pixel is a clearly visible 4x4 block, exactly the size of the pixel blocks in the attached picture (use the attached picture ONLY for that pixel size: do NOT copy its room, objects or colours). A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT a smooth digital painting, NOT 3D rendered, NOT photorealistic. 16:9, 1920x1080.
```

Then the room: one paragraph per feature, each placed by its hotspot as frame fractions ("from about 6% to 44% across", "at about 70% down"), every exit described as clearly a way out, the light's source and direction ("a shaft of hazy sunlight falls through the hole the plane tore in the canopy"), and the open floor last ("open, flat, leaf-littered dark earth and short ferns from about 66% down to the bottom, across most of the width, clear where a person would stand"). Never number the features ([Background Prompts](#background-prompts)). Closing:

```
Seen straight on from a little above eye height, with the floor clear and open where a person would stand. Saturated colours even in the shadows: {{PALETTE}}. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.
```

**2. Every other room.** The style paragraph (Follow the Water's `_style.txt` with its slots marked):

```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, the same game as the attached picture: drawn at a resolution of 480x270 pixels and scaled up with hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width). Finer, more detailed pixel art, like a 1993 VGA adventure. Match the attached picture's palette, outlines, dithering, light and level of detail exactly, so the two pictures sit side by side as rooms of one game: {{SETTING}}, {{PALETTE}}. Do NOT copy the attached picture's {{ANCHOR LANDMARKS}} or layout: it is a different place in the same {{WORLD}}. A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT 3D rendered, NOT photorealistic. 16:9.
```

Then the room, placed by frame fractions as above, ending on its open floor, and the closing paragraph (`_end.txt`):

```
Seen straight on from a little above eye height. No people, no living creatures{{, NO ANIMALS: no animals or birds}}. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.
```

**3. Sprite sheets** (the hero's model sheet, NPCs, creatures, props, the item sheet). Opening:

```
Pixel art {{character model sheet | character sprite sheet | sprite sheet | inventory items}} for a 1993 VGA point-and-click adventure game, drawn with the same large, hard square pixels as the attached {{SETTING WORD}} room: visible blocky pixels, a limited palette, flat colour with dithered shading, crisp dark outlines, no anti-aliasing, no blur. NOT painterly, NOT smooth, NOT 3D rendered.
```

(For a sheet drawn from the model sheet: "drawn with exactly the same large, hard square pixels, palette and outlines as the attached picture", and "Subject: exactly the same {{person}} as in the attached model sheet, drawn identically and at the same size".) Then **Subject:** who or what, with every colour and garment named; **Layout:** "one horizontal row of N frames, evenly spaced, the same size and height in every frame, {{feet}} on the same baseline, each figure about 85% of the image height with clear blue space between figures", then each frame in its own sentence. Close with:

```
{{He | She | It}} is lit like the attached room: {{LIGHT}}. The background is a flat, pure blue (#0000FF) everywhere around the figures, from edge to edge, with no blue anywhere on {{him | her | it}}, no shadow on the ground, no floor, no scenery. No text, no letters, numbers or labels.
```

For a small creature, add "A dark one-pixel outline goes all the way round {{it}} in every frame", and pick features that read at a tiny size (the capuchin: "a cream-white face, throat, chest and shoulders, a black cap of fur").

**The slots, and Follow the Water's words for them:**

| Slot | Follow the Water (the worked example) | Another theme (a haunted lighthouse, 1890s Maine) |
|------|---------------------------------------|---------------------------------------------------|
| `{{SETTING}}` | a lush tropical Central American rainforest | a weathered granite lighthouse on the 1890s Maine coast |
| `{{PALETTE}}` | saturated emerald and jungle greens, teal and blue-violet shadows, warm golden sunlight, red and orange flowers as accents | slate blues and sea greens, blue-violet shadows, warm amber lamplight, the red of the keeper's door as an accent |
| `{{LIGHT}}` | warm golden sunlight from the upper left, teal and blue-violet shadows | warm amber lamplight from the upper left, cold blue-violet shadows |
| `{{ANCHOR LANDMARKS}}` | plane, tree | lantern room, stair |
| `{{WORLD}}` | forest | lighthouse |
| `{{SETTING WORD}}` | jungle | lighthouse |

The palette rule holds in any theme: name one warm light, cool coloured shadows (teal, blue-violet), one or two small saturated accents, and say the same words in every prompt of the game.

### How the build scripts read the pictures

Gemini's pixel art is already on its own grid; the scripts find that grid and read one value per cell, at the cell's centre, in the picture's own colours. Nothing is ever averaged, resampled by a non-whole factor or quantized ([Pixel-Art Games](#pixel-art-games)).

- **Rooms** (`adventures/follow-the-water/scripts/build_rooms.py`, 36 lines): `grid = pixgrid.grid_of(raw)` (2.865 px for every room), `low = pixgrid.fit(pixgrid.sample(raw, *grid), (480, 270))`, saved as `backgrounds/source/<room>_low.png` (the game pixels the other scripts read) and drawn back 4x with nearest-neighbour as `backgrounds/<room>.webp` (1920x1080).
- **Sprites** (`build_sprites.py`): each sheet is keyed (`advkit.sprites.keyed` for #0000FF) and cut into figures (`advkit.sprites.components`). Then each figure is read **at the step that makes it its size in the game**, not at its sheet's own grid: `k = drawn height / HERO_H`, `pixgrid.grid_of(sheet, k)` fits the phase on the whole sheet, and `pixgrid.cells(crop, grid, off=...)` reads the frame with its offset. Nell is `HERO_H = 87` game pixels (a third of the picture: outdoor rooms with deep floors; Blackmarsh's indoor hero is 120), drawn 125-170 blocks tall on her sheets, so the read drops detail evenly and every sprite pixel is one room pixel at `scale: 2.0`. Draw figures big (about 85% of the sheet's height) so there is detail to read from.
- **One step per sheet**: all the frames of one sheet are read at one step (the walk at the height she walks; the poses at her standing height in the three upright poses), so she doesn't change size between frames.
- **The key's fringe**: edge pixels with a blue cast become the outline colour (`fringe()`, `(24, 20, 30)`), so no blue halo shows on a green room.
- **Sheets from `gemini-2.5-flash-image` come back on a steel-blue gradient**, not #0000FF: `key_gradient()` keys each pixel against the median of the sheet around it.
- **The far-leg half of the side walk is made in code** (`swap_legs()`, the method from Halfmoon Ledge): Gemini draws only the near-leg half. Frames 3 and 4 get their legs' light and dark tones swapped. Steps land on frames 0 and 2 (`walk_stride` 47, 5.8 fps).
- **Icons** are read 30 cells across their longest side and drawn back whole-number times to about 200 px (`items/<item>.png`).
- **Portraits** come from the same sheet as the NPC, read at their own step and drawn 3x (`portraits/tito.png`).
- **Floors** are drawn as polygons round the open ground (`build_floors.py`), because a jungle floor of a dozen colours floods up every trunk.

### The checks that prove it

- `python3 tools/check-pixel-art.py adventures/<id>/adventure.json`: every room a whole multiple of 480x270 in flat blocks, every sprite's scale landing on whole game pixels, no soft edges (exit 1 otherwise). The validator's `--showcase` runs it as an error.
- `advkit.pixgrid.same_grid(raw, anchor_raw)` on every new room before installing it.
- `node tools/playthrough/footsteps.cjs <id>`: every footstep lands on a plant frame.
- **The hero on every room, by eye**: `node tools/preview-hotspots.mjs adventures/<id>/adventure.json <view> --clean --ghosts` and the tour's screenshots (`tools/playthrough/tour.cjs`). Her outline, dithering and light should match the room's; at a 2x crop her pixels and a leaf's pixels are the same size.
- A composite of each sprite on its room at 3x nearest-neighbour (the hero, Tito on his platform, the capuchin on its branch) before calling the art done.

### Mistakes made along the way (the docs must prevent them)

- **A grid is copied from the attached room of the same game.** The game started on 320x180; when the owner raised it to 480x270, two edits of the 320 crash room asking for 480 (one with Blackmarsh's 480 room attached too) both came back on the old 4.3-pixel grid (1376 / 4.3 = 320): $0.134 thrown away. **To set or change a game's grid, draw a fresh anchor room from text with only a pixel-size reference at the target grid**, never an edit of a room on another grid. Then draw every other room with the new anchor attached.
- **A pixel-size reference leaks its content** unless the prompt says "use the attached picture ONLY for that pixel size: do NOT copy its room, objects or colours".
- **Rooms drawn with the anchor attached copy its landmarks** unless the style paragraph says "Do NOT copy the attached picture's plane, tree or layout: it is a different place in the same forest". They also tend to keep its framing foreground (Follow the Water's red heliconias bottom left and orange flowers bottom right came back in most rooms). That ties the rooms together like a Sierra frame, but a skeptic can spot the repeat: name each room's own foreground plants or props in its prompt when it matters.
- **A dark interior prompt can return no picture at all.** The cave's first wording returned NO_IMAGE (not billed); rewritten as the cave mouth seen from outside, it worked first time.
- **Sprite sheets need not be re-made when the grid changes.** They were drawn finer than the game reads them, so `build_sprites.py` read the same sheets again at the finer step. A sheet drawn *coarser* than the game reads it would need a re-prompt.
- **The cheap model's blue is not #0000FF** (steel-blue gradient): key it with `key_gradient()`, or use `gemini-3.1-flash-image` for a sheet that must key perfectly.
- **The win picture attaches the room it shows**, so the boat lands on the same gravel bar.

## Cover Pictures

Every adventure's card shows one upright picture (`metadata.cover`; without it, the first room's painting): the Play page's cards are about 1:2 on a desktop and narrower on a phone, and the picture fills the card with `background-size: cover`, so a 16:9 picture shows only its middle. **One room per card** (owner, Dec 16 2026: multi-room collages cut on a slant looked too busy next to each other), fading into the card's dark under its title, chips and buttons, but **each card its own subject and framing** (owner, Dec 17 2026: nine cards with the hero standing front and centre "just looks like the same template over and over"): the hook itself (the dragon, the fallen Moon and the heron, the crashed plane, the storm window, the round door), a place with no one in it, or the hero only where the hero is the hook, and then mid-action or seen another way (Ida going down the shot line, Dot towering side-on over the mice's village, the pilot small against a satellite). Mix close shots (`"zoom"` a whole step of the pixel grid: 1.25, 1.5 or 2 for a 480-wide game, 1.5 or 2 for 320, with `"middle"`, the y in the 1920x1080 room the slice centres on) and wide ones, and look at the whole row on the Play page before calling it done. Never a later room, a solved puzzle or a death: the cover must give nothing away. Draw it **as the player first sees it**, with its sprites on: a cover of the bare painting leaves out the magnet, the yo-yo and the key, and so tells the player exactly which things can be picked up (a reviewer caught this on Tilly's card). `tools/advkit/cover.py` builds the cover from the adventure itself:

```python
from advkit.cover import cover_main
SPEC = {"still": "covers/cover.webp", "video": "covers/cover_live",
        "layout": "card",            # one room, the card's shape (686x1384), fading into its dark
        "panels": [{"view": "attic", "centre": 830, "middle": 560, "zoom": 1.5, "hero": False}]}   # centre/middle: x/y in the 1920x1080 room
cover_main(SPEC)        # scripts/build_cover.py: writes the still; --spec prints the panel for tools/cover-video.mjs
```

- `room_as_played(adventure, view, state=None, hero=None)` draws a view the way the game does: the painting filling the 960x540 picture (`object-fit: cover`), every sprite object visible in that state at its anchor (bottom centre), scale, frame (`frame_when` too) and layer order (walking views sort by feet; `floor` under, `front` over), its shadow, the sprite and room filters, and the room's ambient lighting. `hero=True` puts the hero on the view's start spot; a dict moves him (`at`, `facing`, `scale` for a spot a little behind the floor). `state` picks the moment: `{"dev_skip": n}`, `{"effects": [...]}`, or `flags`/`states`/`visible` overrides; the view's `on_enter` runs too. Pixel-art games are drawn nearest-neighbour on their pixel grid. The result is 1920x1080 (zoom 2).
- `collage(..., layout="card")` takes a 686-pixel-wide slice of the room centred on the panel's `centre` (x in the 1920x1080 room; kept inside the room), unscaled, so pixel art keeps its grid, puts it in the top 78% of the card and fades its last 16% into the card's dark. Pick `centre` so the hero and the hook (the dragon, the Moon, the plane) both sit in the slice; look at it on the Play page. `zoom` pushes in, keeping the floor. The older layouts stay for other pictures: `"stack"` (rooms cut on a slant, top to bottom) and `"row"` (side by side, 1920x1080, README.md's first picture).
- `tools/cover-video.mjs` films the same panel live and cuts it the same way for the card's hover loop (a card's loop is its own 686 px wide).
- A panel can be a painting that is no view: `{"image": "backgrounds/intro_sea_lit.webp", "centre": 560}` (Halfmoon's card, Dec 20 2026: the opening's lit tower over the storm, a stronger picture than any room). It is drawn as painted, so use it only for a shot with no pickups in it (an opening or cutscene picture shown before play), and its hover loop films the opening or cutscene scene drawn on that painting (`cover-video.mjs` plays that scene alone, without its words, sound or camera move: the rain, the spray and the lamp's glow; `advkit.cover.film_scene`; a painting no scene uses is filmed still).
- `hero()` and `fit_height()` remain for a figure that isn't the hero or a painting that isn't a view.
- Look at the result: nothing pickup-like missing, nothing floating, the hero's feet on open floor, nothing a player shouldn't know yet.

**The hover loop.** `node tools/cover-video.mjs adventures/<id>` films the same panel live in the running game (dev server on: `cd client && npm run dev`): it opens the view with `?view=<view>&skipIntro&noPatrols` under a fake clock, puts the game in the panel's state (the same visibility, object states and flags as the still; the hero on his spot or out of the picture), hides the HUD and camera moves, screenshots one frame per clock step, then `compose_loop()` cuts each frame like the still, cross-fades the end into the start so it loops without a seam, and writes `covers/cover_live.mp4` (H.264) and `.webm` (VP9), muted (6 s by default; well under 1.5 MB). Set `metadata.cover_video` to both; the card fades the loop in over the still while the pointer is on it.

Every adventure in the menu has a `scripts/build_cover.py` that does this (The Harvest: the Stasis Hold, where the pilot wakes; Tilly: the attic; Blackmarsh: the chow hall; Wren: the den with the dragon; Halfmoon Ledge: the lit tower from its opening; the Millpond: the Moon in the pond with the heron; Follow the Water: the crash). Point `metadata.cover` at the still and `metadata.cover_video` at the loop.

## Verifying In-Game

Do not report art as placed until you've seen it in the running game.

1. Before installing, preview a raw image against the existing hotspots: `node tools/preview-hotspots.mjs <adventure.json> <view_id> --image new.webp`.
2. `cd client && npm run dev`, then open `http://localhost:5173/?dev`. Dev mode skips the intro, shows hotspot outlines, and has a **Views** tab to teleport.
3. `/editor.html` lets you drag sprites and hotspots, tune shadows, and export a position patch.
4. For agents: drive the game with Playwright (Chromium is preinstalled in cloud sessions), or use the shared harness in `tools/playthrough/` (`play.cjs` plays a `route.json`, `tour.cjs` screenshots every state). Gotchas, for the framed layout that `?dev` and `?framed` give you (players get full screen):
   - The game viewport is the 960×540 element. Screen point = `(viewport.x + json_x, viewport.y + json_y × 0.75)`.
   - Click a sprite object at its visual center: `json_y − (frame_height × scale / 2) / 0.75`, not at `position`, which is its bottom edge.
   - There are no verb buttons. Right-click cycles **look → move → hand → talk**, and the default is look.
   - Use an item: click its inventory button (`button[title^="<Item Name> —"]`), dismiss the description message, then click the world object.
   - Messages are dismissed by clicking the panel that contains "click to dismiss".
   - Check: does it sit on a surface, is it the right size next to the ~97px character, does it overlap the character or a nav hotspot, and does the icon read at 28px?

---

## Checklist

- [ ] Prompt uses the template for the game's art style (pixel-art clauses, or the room attached as the style for a storybook game), pure-blue background, no blue in the object, no shadow, one centered object
- [ ] A true-size reference attached for anything the hero stands next to or becomes (poses)
- [ ] Processed by the adventure's build script on advkit (or `process-chromakey-sprite.mjs --padding 0` for a one-off)
- [ ] Checked on dark and light backdrops: no fringe, no holes, no stray specks
- [ ] The same fidelity as the hero: pixel art beside a pixel-art hero, the room's gouache beside a painted one (re-prompt if not)
- [ ] Pixel-art game: `tools/check-pixel-art.py` passes
- [ ] Painted facts (counts, colours, order) match the script, the widgets and the lines
- [ ] `frame_width`/`frame_height` match the trimmed PNG; `scale` from the desired on-screen height
- [ ] `position` is bottom-center for sprites (top-left for plain hotspots)
- [ ] Placed on a surface, consistent with the object's description text
- [ ] Inventory icon on the 326×273 canvas; crafted items have their own combined icon
- [ ] Seen in the running game (screenshot), next to the character

**A card's still draws the hero's line (Dec 18 2026).** `advkit.cover.room_as_played` now draws the view's `character.tether` to the hero (as TetherLine.tsx: from `from` to the set's `anchor` point, else `attach`, sagging, behind him; `hero={"tether": False}` leaves it out), so a card's still matches its hover loop.
