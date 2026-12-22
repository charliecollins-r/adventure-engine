# Blackmarsh Supermax: audio credits

| File | Source | License |
| --- | --- | --- |
| `ambient_cell_night.mp3` (the coughs), `cough_pipe.mp3`, `ambient_yard.mp3` (the fence rattling), `fence_rattle.mp3`, `intro_gate.mp3` (the gate's rattle) | ElevenLabs sound generation (elevenlabs.io), Dec 20 2026: one take of a man coughing and one of a chain-link fence in the wind (`source/sfx/cough.mp3`, `source/sfx/fence_rattle.mp3`; prompts in `scripts/recorded_sources.json`, 55 credits), mixed into the beds and effects by `scripts/make_audio.py` | ElevenLabs paid-plan output |
| Every effect but `pickup`, `score`, `combine`, `death` and `radio_sax` (`door_clunk`, `slot_clank`, `door_slam`, `kroll_round`, `cuffs`, `tray_clank`, `flush`, `saw_rasp`, `pipe_knock`, `door_bang`, `paper_tear`, `siren_distant`, `camera_servo`, `drone_buzz`, `valve_roar`, `steam_hiss`, `padlock_snap`, `mirror_rattle`, `lighter`, `cart_squeak`), Gus's footsteps (`steps/sandal_*`, `steps/tile_*`, `steps/brick_*`, cut from three recorded walks), and the recorded layers in `ambient_cell.mp3` (the cell block's room tone) and `ambient_chow.mp3` (the hall's murmur and trays) | ElevenLabs sound generation (elevenlabs.io), Dec 22 2026 (round 24, the owner's go for up to 1,000 credits): one take each, never regenerated (`source/sfx/*.mp3`; prompts in `scripts/recorded_sources.json`, 906 credits, `source/sfx/credits.log`), trimmed, cut and mastered to the loudness table by `scripts/make_audio.py` | ElevenLabs paid-plan output |
| `voice/*.mp3` (the cast's lines) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, on a paid plan: Gus in the voice "Jerry B.", Preacher (Abel Tate) in "Brother Wayne Hudson", Dunleavy in "Rory - New England Male", Kroll in "Admiral Action - Military Man", Shoes in "Nate", Ruiz in "Virgo - Calm", Tank in "Coby", the CO at the detector in "Jim Coppertree", and the death cards' dry narrator in "Robert - Measured Thriller Narrator". One generation per line or per take (batches 4 and 5, Dec 10 2026, are longer takes cut at their word timings by `tools/advkit/voice.py`); raw takes in `voice/source/`, prompts and acting cues in `scripts/voice_cues.json`, built by `scripts/install_voice.py` (trimmed, -16 LUFS; Preacher's pipe treatment added there) | ElevenLabs paid-plan commercial licence |

Everything else is a synthesized stand-in made by `scripts/make_audio.py`: the hum, wind, water, drips, steam and
boiler in the beds (`tools/sfx.py`), the effects `pickup`, `score`, `combine` and `radio_sax`, and the music, written as song files in
`songs/` and rendered with AdLib-style FM voices by `tools/chiptune.py`: `music_cell` (the cell by day), `music_night`
(lights out), `music_yard`, `music_showers` (a bell echoing off the tiles), `music_chow` (a walking bass and clattering
hi-hat), `music_escape` (the pipe chase, with a B section), `music_dawn` (the marsh ending: the theme resolved to A
major, played once to a held chord) and `win_jingle` (the win sound: the fanfare alone, no applause). A real recording
replaces any of them at the same path; credit it here and in `metadata.credits`.

