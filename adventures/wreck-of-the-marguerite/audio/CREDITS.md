# The Wreck of the Marguerite: audio credits

| File | Source | License |
| --- | --- | --- |
| `voice/*.mp3` (the cast's lines) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, through the API on a paid plan, cast by a person on a casting page (Dec 19 2026): Ida in the voice "Emese", Teo in "Géza", Odile in "Nathalie", Anton in "Cyril", Sully in "Steve". One generation per line, never retried; takes, cues and voice ids in `scripts/voice_takes.json`, installed by `tools/advkit/voice.py` (trimmed, -16 LUFS; Teo's hose telephone and Anton's cylinder through a telephone band, a take's own `target` and `fx`) | ElevenLabs paid-plan commercial licence |
| `voice/narrator_*.mp3`, `voice/intro_narr_*.mp3` (the opening, the death cards, the win card's closing line) | ElevenLabs, Eleven v4: the platform narrator "David", the owner's pick for every game's openings (`docs/voice/narrator_batch.json`) | ElevenLabs paid-plan commercial licence |
| `music/salvage_folk.mp3` (topside: the launch, the sunset finale, and the opening's last shot, handed to the launch) | Made for this game with ElevenLabs Music (Dec 20 2026) from a direction a person chose on a music casting page: "salvage folk", musette accordion, nylon guitar, low clarinet and a ship's bell, 72 BPM in three, A minor. One 36 s take in `music/source/salvage_folk.mp3`; a 25 s loop (ten bars) by `scripts/make_audio.py` | ElevenLabs paid-plan commercial licence |
| `music/ghost_waltz.mp3` (the passenger decks inside the wreck: the stair hall, ballroom, cabin 14, dining room, galley, music salon, purser's office, wireless room and bridge; and the opening's sinking) | ElevenLabs Music, the same day: "ghost waltz", a detuned grand piano, glass harmonica and cello, 66 BPM in three, A minor. One 36 s take in `music/source/ghost_waltz.mp3`; a 21.7 s loop (eight bars) | ElevenLabs paid-plan commercial licence |
| `music/deep_water.mp3` (open water: the descent and the outer decks; and the lowest rooms: the hold, engine room, boiler room and stokehold) | ElevenLabs Music, the same day: "deep and spacious", bowed vibraphone, harp, a far-off horn and a heartbeat bass, 60 BPM in four, A minor. One 36 s take in `music/source/deep_water.mp3`; a 32 s loop (eight bars) | ElevenLabs paid-plan commercial licence |
| `death.mp3` | The platform's death sting, `tools/sounds/death_sting.mp3`: ElevenLabs sound generation (Dec 19 2026), written here by `tools/sfx.py` `death_sting()` at about -18 LUFS | ElevenLabs paid-plan commercial licence |

Everything else is made by code in `scripts/make_audio.py`: every effect heard through the helmet (the taps and the
Morse, the boots, the basket, the clamp, the hiss, the breath, the gasp, `blub` and `skitter` for the tenants, …), the
boot steps (`steps/`), the opening's sounds, the room beds (`tools/sfx.py`) and the dusk pulse at the stern (`music_dusk`,
rendered from song data by `tools/chiptune.py`). A real recording replaces any of them at
the same path; credit it here and in `metadata.credits`.
