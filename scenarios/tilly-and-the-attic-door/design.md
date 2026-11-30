# Tilly and the Attic Door — Design Documentation

## Story Synopsis

Tilly (about eight) is playing hide-and-seek with Biscuit the cat in Grandpa's cosy attic on a rainy evening. The little round attic door clicks shut behind her, and it has one of Grandpa's puzzle locks: six colored buttons. Grandpa calls up that the cocoa is ready and that she can solve it. No danger, no deaths: just a warm room, a few toys and a friendly first-person voice.

Difficulty: easy. About 10 minutes. Every line is short and in Tilly's voice; hints always say the next step plainly.

## Puzzle Chain

1. **Magnet fishing (combination).** A brass key glints in a crack between the floorboards, too deep for fingers. Take the horseshoe magnet from the toy shelf and the yo-yo from the rocking horse's ear, combine them into a Magnet on a String, use it on the crack: Little Brass Key (star on the bow).
2. **Star key, star chest.** Use the key on the star-painted toy chest. It opens into a close-up.
3. **Balloon code (read in the room).** Inside the chest, Grandpa's crayon drawing shows the round door with four balloons: red, yellow, blue, green. Hand the door: the colored-button keypad. Enter Red, Yellow, Blue, Green. Wrong tries just blink and reset; two misses point back to the toy chest. Click the open door: "Cocoa Time!" win.

Objects: round door, toy shelf, rocking horse (Pepper), floor crack, toy chest, Biscuit the cat, round window, Grandpa's armchair; close-up: drawing, teddy (Mr. Buttons), toy boat.

## Image Descriptions & Generation Prompts

### How to Use These Prompts
Paste each prompt into Gemini as written. Backgrounds are painterly gouache; item icons are VGA pixel art on pure blue for chroma keying (`tools/process-chromakey-sprite.mjs`). After generating the background, add `"background_file"` to the view and check the hotspots with `node tools/preview-hotspots.mjs scenarios/tilly-and-the-attic-door/scenario.json attic --image <file>`. The balloon colors are the code: check them in the final close-up image, or paint the balloons as a separate sprite if they come out wrong.

### 1. `backgrounds/attic.webp` — Grandpa's Attic
> **Gemini Prompt**: `2D gouache illustration, game background art in the style of 1990s Sierra On-Line King's Quest V and King's Quest VI. Visible brushstrokes, soft color gradients, NOT photorealistic, NOT 3D rendered. 16:9 aspect ratio, 1920x1080. A cosy, friendly attic playroom under a sloping wooden roof on a rainy evening, for a children's game. In the centre of the back wall, from about 42% to 59% across and 20% to 57% down, a small round wooden door with a brass rim and six round colored buttons (red, orange, yellow, green, blue, purple) in a little panel beside its handle. On the upper left, from about 6% to 29% across and 17% to 39% down, a wooden wall shelf with toy soldiers, a spinning top and a bright red horseshoe magnet at its end. Below it on the floor, from about 6% to 29% across and 53% to 76% down, a blue wooden toy chest painted with yellow stars, its brass lock shaped like a star. On the right of the floor, from about 65% to 85% across and 46% to 76% down, a dappled grey wooden rocking horse with a red wooden yo-yo hanging from one ear. In the front floor, from about 31% to 54% across and 78% to 86% down, a dark crack between two old floorboards with a tiny golden glint deep inside. On the far right, from about 85% to 99% across and 36% to 64% down, a squashy green armchair with a knitted patchwork blanket. High on the right wall, from about 73% to 90% across and 8% to 29% down, a round window with rain running down the glass. In the bottom right corner, from about 79% to 95% across and 78% to 92% down, a round cushion on the floor. Clear open floorboards in the middle. Warm amber light from a hanging oil lantern and a little brass lamp, cool blue rain-light from the window. Low camera angle looking UP from knee-height — the sloping rafters rise overhead like a friendly tent and the round door sits just at a child's eye level. Saturated colors despite the rainy evening — honey-gold lantern light, cherry-red and cornflower-blue toys, mossy green chair, soft lavender shadows in the rafters. Gentle and welcoming, nothing scary. No text, no UI elements, no people, no animals.`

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
- Intro line 3: "Grandpa says the cocoa is ready. But the door has a funny lock with colored buttons. I need to work it out!"
- Drawing (LOOK): "Grandpa drew our round door with four balloons on top. Left to right: RED, YELLOW, BLUE, GREEN. That's the door code!"
- Floor crack (magnet): "I lower the magnet down the crack... wiggle, wiggle... CLINK! I caught a little brass key!"
- Door (TALK, locked): Grandpa's answer, "It's a puzzle door, Tilly! You can do it!"

## Bringing the Attic to Life (added after the first build)

Already in, with no new art: rain on the roof (`audio/attic_rain.mp3`), music-box chimes for picking up, combining and winning (`audio/pickup.mp3`, `combine.mp3`, `win.mp3`), all from `scripts/make_ambience.py`; the lantern, lamp and window glow and the key glints in the crack (`ambient_lighting`); rain running down the round window (`sprites/window_rain.png`, 8 frames from `scripts/draw_window_rain.py`). 30 of the 55 lines are voiced (Aspyn, Eleven v4, one take each).

Sprites to make in Gemini (same storybook gouache as the paintings, so they sit in the room; each on a flat pure blue #0000FF background, no blue in the subject, no cast shadow, frames side by side in one row, evenly spaced, same size and position in every frame):

1. **Biscuit peeking** (4 frames): "The top of a fluffy orange tabby cat's head peeking up from behind something: two pointed ears, round green eyes, a pink nose, seen from the front at a child's eye level. Frame 1 ears up, eyes open. Frame 2 the left ear twitches. Frame 3 eyes half closed in a slow blink. Frame 4 eyes open, looking slightly to the left. Soft storybook gouache with gentle brushwork and a thin dark outline, warm lantern light from the upper left. Only the head down to just below the nose, cut off flat at the bottom."
2. **Tilly** (idle, 4 frames): "A cheerful 7-year-old girl with curly auburn hair in two puffy pigtails with yellow ribbons, freckles, a red cardigan over a yellow dress, striped socks and brown shoes, standing facing the viewer, full body. Frame 1 standing, hands behind her back. Frame 2 rising on her toes. Frame 3 a small sway to the left. Frame 4 tilting her head, smiling. Soft storybook gouache with a thin dark outline, warm lantern light from the upper left."
3. **The open round door** (1 frame, a replacement for the door area once solved): "The same round wooden door with a brass rim, swung open inward, warm golden light and a glimpse of a staircase going down beyond it." Use a magenta mask over the door in `attic.webp` and merge the edit (see Editing a Painting in the agent guide).
