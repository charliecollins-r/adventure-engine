# Attribution

Who and what made the pictures, voices, music and sounds in the adventures that ship with Adventure Engine. Each game's own credits are under **About** on its card, and the games with recorded audio list every file in their `audio/CREDITS.md`.

The pictures were made with Google Gemini, in the first games by a person from the agents' prompts and in the later ones by the agents themselves through the Gemini API, then keyed, scaled and placed by scripts. Voices and some sound effects come from ElevenLabs. The music is recorded in five of the games (Follow the Water, the Marguerite, Halfmoon Ledge, Tilly and Blackmarsh), with their room sounds recorded too in Follow the Water, the Marguerite and Tilly; the others still play music and sounds made by code.

## Voices and AI-generated sound

[![Voices by ElevenLabs](https://img.shields.io/badge/voices%20by-ElevenLabs-black)](https://elevenlabs.io)

Voices and several sound effects were generated with **[ElevenLabs](https://elevenlabs.io)**.

- **Tilly and the Attic Door**: Tilly's voice "Aspyn" and Grandpa's "Frank Sullivan - Warm & Authentic", recorded on a paid plan.
- **Follow the Water**: Nell in "Jessica Anne Bogart", Don Tito in "Paul Urbina", the boatman in "Pedro" and the narrator in "David", from the ElevenLabs library, on a paid plan (the owner's casting, Dec 19 2026). Its area themes, its opening piece and its cave and finale cues were made with ElevenLabs Music, the direction chosen by a person (Dec 19-21 2026), and its room sounds with ElevenLabs sound generation (Dec 22 2026), on a paid plan; `adventures/follow-the-water/audio/CREDITS.md` lists every file.
- **The Wreck of the Marguerite**: Ida in "Emese", Teo in "Géza", Odile in "Nathalie", Anton in "Cyril", Sully in "Steve" and the narrator in "David", from the ElevenLabs library, on a paid plan (the owner's casting, Dec 19 2026). Its music (a folk band topside, a ghost waltz on piano on the wreck's passenger decks, a deep-water piece for open water and her lowest rooms, and the dusk cue) was made with ElevenLabs Music on a paid plan, the directions chosen by a person (Dec 20-22 2026), and its room sounds with ElevenLabs sound generation; `adventures/wreck-of-the-marguerite/audio/CREDITS.md` lists every file.
- **The Light at Halfmoon Ledge**: the keeper, Amos, in "Grampa Werthers - Old & Cranky" (every line, the owner's casting, Dec 20 2026) and the narrator in "David", from the ElevenLabs library, on a paid plan. Its music (a sea-song and a gale piece for a small band) was made with ElevenLabs Music on a paid plan, the direction chosen by a person (Dec 20 2026); `adventures/halfmoon-ledge/audio/CREDITS.md` lists every file.
- **The Moon Fell in the Millpond**: Tamsin in "Emmaline - young British girl", the Moon in "Imogen - Warm & Professional British Storyteller", Sir Gideon in "Daniel - Steady Broadcaster" and the narrator in "David", on a paid plan.
- **As Big as It Looks**, **Tilly and the Attic Door** and **Wren and the Frozen Flame**: the narrator "David" reads their openings (and As Big as It Looks' death cards and the last word of its win), on a paid plan. One narrator reads every game's opening.
- **Every death card** plays one shared sting, made with ElevenLabs sound generation on a paid plan (`tools/sounds/death_sting.mp3`).
- **Blackmarsh Supermax** (`blackmarsh`): Gus in "Jerry B.", Preacher in "Brother Wayne Hudson", and from the ElevenLabs library Dunleavy in "Rory", Kroll in "Admiral Action", Shoes in "Nate", Ruiz in "Virgo - Calm", Tank in "Coby", the CO in "Jim Coppertree" and the narrator (the opening, the death cards and the win's last word) in "David", recorded on a paid plan. Its theme in the cell and its dawn cue in the marsh were made with ElevenLabs Music (Dec 23 2026), on a paid plan; `adventures/blackmarsh/audio/CREDITS.md` lists every file.

## Audio

- **Recorded sound effects** in Follow the Water (its room beds, the opening's flight and its chimes), The Wreck of the Marguerite (the launch, the night sea, the Edison's crackle, the hose and its chimes), Tilly and the Attic Door (the stairs, the lock, the kettle, Biscuit, Pepper, the round door and the win applause) and Blackmarsh Supermax (the night coughs and the yard's chain-link fence): ElevenLabs sound generation, on a paid plan. No third-party recordings remain outside The Harvest.

Synthesised stand-ins (music from `tools/chiptune.py`, effects and room sound from `tools/sfx.py` and the adventures' own scripts) were made for this project. Follow the Water, the Marguerite, Halfmoon Ledge, Blackmarsh and Tilly each list every file in an `audio/CREDITS.md`.

All of it is covered by the repository's [license](README.md#license); the third-party sounds listed here keep their own licenses.
