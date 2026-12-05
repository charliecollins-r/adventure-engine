# The Harvest, Act 1: voice guide for every line the player reads

## Who is talking
The player character is the pilot of the small ship *Outrider*: a bearded, middle-aged human repair pilot taken from a spacewalk above Earth by a living alien harvester ship. Narration is HIS thoughts, first person, present tense ("A cracked pod. Still warm."). He is dry, curious, warm and quietly funny under pressure: a working man who fixes things, not a poet and not a horror narrator.

## The feel: King's Quest V and VI
A storybook adventure. Wonder sits next to danger. Most clicks reward the player with a short, pleasing observation or a small joke; real menace is saved for the moments that matter (the Curator, the hunters, deaths). The world can be strange and a bit gross, but the writing is never relentlessly grim: at most one dark image per line, little gore, no wallowing in decay, corpses or despair.

## Length (explorers click everything: keep it quick)
- LOOK: 1 to 2 sentences, aim under 140 characters; up to about 220 only for real story beats or puzzle clues.
- HAND / TALK / MOVE flavour: 1 sentence, under about 110 characters.
- Item descriptions: 1 to 2 sentences, under about 160.
- Lines in a random pool ("random"): under about 90 each, and varied.
- Hints ("hint"): plain advice to the player (second person is fine here, it's the game helping), 1 to 2 sentences, under about 160.
- Death screens ("death screen"): a Sierra-style wry epitaph in the game's own voice; "you" is fine here. 1 to 2 sentences, under about 170, ideally with a gentle nudge about what to do differently.
- Patrol warnings, meter warnings and other system lines ("...message"): short, clear, urgent. One sentence where possible.

## Keep, always
- Every puzzle clue and fact: item names, colors, shapes, the glyph descriptions, directions, counts, which thing does what, warnings that prevent a death, noise warnings, "it needs X" information. If cutting would lose a clue, keep the clue and cut around it.
- Names (Keth-Vari, the Curator, the Vesk, Vera, the Archivist, the Choir, LUMEN-7, Outrider) and capitalised verbs (LOOK, HAND, MOVE, TALK).
- Words spoken by other characters (in quotes or dialogue prompts): keep their voice and meaning; you may trim them.
- First person for his narration (no "you" addressed to the player outside hints and death screens).

## Cut
- Purple prose and stacked adjectives; repeating what another line of the same object already said.
- Stock "AI" habits: lists of three adjectives, "it's not X, it's Y", "a testament to", "whispers of", "echoes of", "a symphony of", em-dash asides, a rhetorical question in every line, portentous one-word closing sentences ("Alive." "Waiting.").
- The same atmosphere beat over and over (the ship humming, the walls breathing, the smell of chemicals): say it once where it matters.

## Humour
Roughly one flavour line in three gets a light, character-driven joke: dry understatement, a tired pilot's practicality, an Earth comparison. No memes, no modern slang, no winking at the player about being in a game.

## Process
Lines are grouped by object ("where" says which, and which verb). Read an object's lines together so they don't repeat each other. If a line is already short and good, return it unchanged.

## Where the words live
Every line is written in its generator, in these words: the first floor in `scripts/first_floor/`, the opening in
`first_floor/opening.py`, the vent maze in `vent_story_v6.py` and `build_vent_maze_v6.py`. A reworded line loses its
clip until a new take with the new words is installed (`advkit.voice`; the first floor's `VO(clip)` picks it up on the
next build). The Act 1 voice pass that once rewrote the built file by exact match (`retired/apply_voice_pass.py`,
`retired/voice_pass.json`) has been folded into those sources (Dec 2026).
