# The Wreck of the Marguerite: audio credits

| File | Source | License |
| --- | --- | --- |
| `voice/*.mp3` (the cast's lines) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, through the API on a paid plan, cast by a person on a casting page (Dec 19 2026): Ida in the voice "Emese", Teo in "Géza", Odile in "Nathalie", Anton in "Cyril", Sully in "Steve". One generation per line, never retried; takes, cues and voice ids in `scripts/voice_takes.json`, installed by `tools/advkit/voice.py` (trimmed, -16 LUFS; Teo's hose telephone and Anton's cylinder through a telephone band, a take's own `target` and `fx`) | ElevenLabs paid-plan commercial licence |
| `voice/narrator_*.mp3`, `voice/intro_narr_*.mp3` (the opening, the death cards, the win card's closing line) | ElevenLabs, Eleven v4: the platform narrator "David", the owner's pick for every game's openings (`docs/voice/narrator_batch.json`) | ElevenLabs paid-plan commercial licence |
| `death.mp3` | The platform's death sting, `tools/sounds/death_sting.mp3`: ElevenLabs sound generation (Dec 19 2026), written here by `tools/sfx.py` `death_sting()` at about -18 LUFS | ElevenLabs paid-plan commercial licence |

Everything else is made by code in `scripts/make_audio.py`: every effect heard through the helmet (the taps and the
Morse, the boots, the basket, the clamp, the hiss, the breath, the gasp, `blub` and `skitter` for the tenants, …), the
boot steps (`steps/`), the opening's sounds, the room beds (`tools/sfx.py`) and the music (`music_reef`, `music_deep`,
`music_dusk`, `music_launch`, rendered from song data by `tools/chiptune.py`). A real recording replaces any of them at
the same path; credit it here and in `metadata.credits`.
