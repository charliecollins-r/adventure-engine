# The Snowbound Observatory — Design Documentation

## Story Synopsis

February 1924. A young assistant arrives at the Kessler Observatory, high in the Alps, three days late on a supply sledge. Professor Albrecht Kessler is gone: the door was open, the cot slept-in and abandoned, and the snow has since buried the way in. The only way out is the iron door to the dome's outer gallery, locked with a four-dial brass lock.

The professor's last logbook entry, readable only by lamplight, gives the new combination (the comet's catalogue number, 3-1-1-7) and a warning: "It is calling from beyond the shutter. Don't follow me up." The player follows anyway. (Hook for a sequel.)

## Puzzle Chain (one room)

1. HAND the oil lamp on the shelf → Empty Oil Lamp (warmth -1).
2. LOOK the cot (bulge underneath) → HAND it → Kerosene Tin (warmth -1).
3. Combine lamp + tin → Filled Oil Lamp (`combinations`, consumes both).
4. Use Filled Lamp on the stove → Lit Oil Lamp (warmth -1).
5. Use Lit Lamp on the writing desk → reads "3, 1, 1, 7" (flag `code_read`, warmth -1).
6. HAND the dome door → keypad `dome_lock` → 3-1-1-7 → unlocked → HAND/MOVE the door → win.

**Time pressure**: the `warmth` meter (max 6, bar) drops on each one-time progress step, warns at 3 and 1, and kills at 0. HAND the stove refills it at any time, so no state is doomed (the death is a death, never a doom).

**Fair death**: the iced ladder. LOOK warns ("one slip and I'd meet the floor from thirty feet"), and so does the first HAND (his boot skates off; `ladder_warned`); a HAND after a warning kills, with a hint back to the door.

## Image Descriptions & Generation Prompts

### How to Use These Prompts
Paste into Gemini (Imagen 3). After installing, add `"background_file"` to the view and refit hotspots with `tools/preview-hotspots.mjs --image`. The code clue is in text only, so no lettering is needed in the painting.

### View 1: `backgrounds/observatory.webp` — The dome interior
> **Gemini Prompt**: `2D gouache illustration, game background art in the style of 1990s Sierra On-Line King's Quest V and King's Quest VI. Visible brushstrokes, soft color gradients, NOT photorealistic, NOT 3D rendered. 16:9 aspect ratio, 1920x1080. Interior of a small 1920s mountain observatory dome at night during a blizzard. Centre, from about 17% to 60% down and 42% to 58% across: an iron door with rivets and a round four-dial brass combination lock. Upper right, from 8% to 50% down and 62% to 90% across: a great brass refractor telescope on a cast-iron mount, aimed at a closed dome shutter. Far right edge: an iron ladder to a high catwalk, every rung glazed with ice and icicles. Upper left: a small frosted window packed with snow, and below it a wooden shelf holding a brass hurricane lamp. Lower left, in deep shadow: a roll-top desk with an open logbook. Lower middle-left: a pot-bellied iron stove with a faint orange ember glow, the only warm light. Lower right: a narrow camp cot with blankets thrown back. Clear wooden plank floor across the lower centre. Low camera angle looking UP from knee-height — the telescope and the curved ribs of the dome loom overhead, the iced ladder climbs into darkness. Saturated colors despite the dark mood — deep Prussian blue and violet shadows, frost-white highlights, warm amber ember light from the stove, tarnished gold brass. No text, no UI elements, no characters.`
