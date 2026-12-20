# The Light at Halfmoon Ledge: audio credits

| File | Source | License |
| --- | --- | --- |
| `music/keeper_song.mp3`, `music/lamp_lit.mp3` (the theme, and the same song from its fiddle's climb once the lamp is lit) | Made for this game with ElevenLabs Music (Dec 20 2026) from a direction a person chose on a casting page: a keeper's sea-song for a small band (concertina, plucked upright bass, a quiet fiddle, a cello drone), D minor in three, kept low. One 36 s take, untouched in `music/source/keeper_song.mp3`; cut into a 31.5 s loop and mastered by `scripts/make_audio.py` (`tools/advkit/audio.py`) | ElevenLabs paid-plan commercial licence |
| `music/gale.mp3` (the gallery, and every room once the schooner is in the broken water) | ElevenLabs Music, the same day and band, urgent. One 36 s take in `music/source/gale.mp3`; a 28.8 s loop by `scripts/make_audio.py` | ElevenLabs paid-plan commercial licence |
| `voice/amos_*.mp3`, `voice/intro_1`-`3.mp3`, `voice/key_found.mp3`, `voice/cat_jumps.mp3`, `voice/win.mp3` (Amos Pell) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, through the API on a paid plan, in the library voice "Grampa Werthers - Old & Cranky", a person's pick from a casting page (Dec 20 2026). One generation per line, never retried; takes and acting tags in `scripts/voice_takes.json`, raw takes in `voice/source/werthers/`, installed by `tools/advkit/voice.py` | ElevenLabs paid-plan commercial licence |
| `voice/intro_narr_*.mp3`, `voice/death_*.mp3`, `voice/win_narr.mp3` (the opening, the death cards, the win card's closing line) | ElevenLabs, Eleven v4: the platform narrator "David" (`scripts/narrator_takes.json`, `docs/voice/narrator_batch.json`) | ElevenLabs paid-plan commercial licence |
| `death.mp3` | The platform's death sting, `tools/sounds/death_sting.mp3`: ElevenLabs sound generation (Dec 19 2026), written here by `tools/sfx.py` `death_sting()` at about -18 LUFS | ElevenLabs paid-plan commercial licence |

Everything else is made by code in `scripts/make_audio.py` (`tools/sfx.py`): the effects (pour, padlock, cat, the
matchbox's hiss, the stair, the snip, the gallery door, the lamp catching, the blast), the opening's fog horn and
thunderclap, the schooner's bell, the chimes, the footsteps on boards, grating and plate (`steps/`) and the four
rooms' storm beds. A real recording replaces any of them at the same path; credit it here and in `metadata.credits`.
