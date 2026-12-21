# Follow the Water: audio credits

| File | Source | License |
| --- | --- | --- |
| `music/area_jungle.mp3`, `music/area_water.mp3`, `music/jungle_fig.mp3` (the area themes: the jungle on most screens; the water by the creek, falls, pool and river; the fig, the ruin and the reservoir) `music/jungle_intro.mp3` (the opening's piece) `music/cave.mp3` (the cave's cue, Dec 20 2026: tense and close, with drips) and `music/finale.mp3` (the rescue at the river, Dec 20 2026: hopeful and rising, no brass) | Made for this game with ElevenLabs Music (Dec 19 2026) from a direction a person chose: an earthy palette of gourd marimba, clay ocarina, log drums and shakers. The raw takes are untouched in `music/source/`; each is cut on its own phrase line into a seamless loop (the opening plays once; the cave's and the finale's by `scripts/make_music.py`) | ElevenLabs paid-plan commercial licence |
| `voice/*.mp3` (Nell, Don Tito, the boatman) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, through the API on a paid plan, cast by a person on a casting page (Dec 19 2026): Nell in the voice "Jessica Anne Bogart", Don Tito in "Paul Urbina", the boatman in "Pedro". One generation per line, never retried (every line but the four catch-alls that fill in a name since Dec 20 2026); takes, tags and voice ids in `scripts/voice_takes.json`, installed by `tools/advkit/voice.py` | ElevenLabs paid-plan commercial licence |
| `voice/intro_narr_*.mp3`, `voice/death_*.mp3`, `voice/win_narr.mp3` (the opening, the death cards, the win card's closing line) | ElevenLabs, Eleven v4: the platform narrator "David", a person's pick for every game's narration (`docs/voice/narrator_batch.json`) | ElevenLabs paid-plan commercial licence |
| `death.mp3` | The platform's death sting, `tools/sounds/death_sting.mp3`: ElevenLabs sound generation (Dec 19 2026), written here by `tools/sfx.py` `death_sting()` at about -18 LUFS | ElevenLabs paid-plan commercial licence |

Everything else is made by code: the effects, the opening's sounds
(`scripts/make_intro_audio.py`), the room beds and the boot steps on leaf, gravel, sand and stone (`steps/`,
`scripts/make_steps.py`, `tools/sfx.py`). A real recording replaces any of them at the same path; credit it here and in `metadata.credits`.
