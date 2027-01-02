# The Tinker and the Stolen Tick: audio credits

| File | Source | License |
| --- | --- | --- |
| `voice/narr_*.mp3` | ElevenLabs, Eleven v4: the platform narrator "David" (the opening, the eight death cards, the win card's last word) | ElevenLabs paid-plan commercial licence |
| `voice/jory_*`, `tock_*`, `witch_*`, `troll_*`, `wolf_*`, `ghost_*`, `glint_*`, `goose_*`, `mayor_*` | ElevenLabs, Eleven v4, one generation a line, never retried, cast by the agent from auditions (`scripts/casting.json`): Jory "Arthur", Tock "Leanne", Mother Nettlebone "Harriet", Mossback "Gravel Midnight", Grisle "Lance Blackwood", Absalom "Alistair", Glint "Peanut", Dame Honoria "Natalie", the mayor "Lord Alistair". Takes, tags and voice ids: `scripts/voice_takes.json`; raw takes in `voice/source/`. A `_cut` clip is the start of a longer take | ElevenLabs paid-plan commercial licence |
| `music/wood.mp3`, `fen.mp3`, `curse.mp3`, `fair.mp3` | ElevenLabs Music, one generation each from `scripts/music.json`, cut into loops by `scripts/make_audio.py`; raw takes in `source/music/` | ElevenLabs paid-plan commercial licence |
| `music/village_stopped.mp3`, `churchyard.mp3`, `homeward.mp3`, `winding_down.mp3`, `seven_film.mp3` | Made in code from the recorded village, fair and finale takes: the tune with its beat taken out, the same slowed in a stone room, the same with a clock's beat laid over it, the fair's band running down to a stop, and the finale under seven strokes of the bell | as the takes they are made from |
| `sfx/` (the names in `scripts/recorded_sfx.json`), the fire under `beds/parlour.mp3` | ElevenLabs sound generation, one generation a sound; raw takes in `source/sfx/` | ElevenLabs paid-plan commercial licence |
| `steps/*_step_*.mp3` | The shared footstep library (`tools/sounds/footsteps`: one ElevenLabs sound-generation take per surface, cut into single steps), copied in by `scripts/build_adventure.py` | ElevenLabs paid-plan commercial licence |
| `death.mp3` | The platform's death sting (`tools/sounds/death_sting.mp3`, ElevenLabs sound generation) | ElevenLabs paid-plan commercial licence |

Made in code (`scripts/make_audio.py`, `tools/sfx.py`): the other effects, the chimes and the crackles over the parlour's fire.
