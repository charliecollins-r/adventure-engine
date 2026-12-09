# Blackmarsh Supermax: audio credits

| File | Source | Licence |
| --- | --- | --- |
| `ambient_cell_night.mp3` (the coughs) | "Cough (3)" by OwlStorm, https://freesound.org/s/151217/ (original in `source/cough_owlstorm_151217.wav`) | CC0 |
| `ambient_yard.mp3` (the fence rattling), `fence_rattle.mp3` | "shaking chain link fence vibration" by FartMuffin, https://freesound.org/s/571421/ (original in `source/fence_rattle_fartmuffin_571421.mp3`; the first 3 seconds are used) | CC0 |
| `voice/*.mp3` (the cast's lines) | Generated with ElevenLabs (elevenlabs.io), Eleven v4, on a paid plan: Gus in the voice "Jerry B.", Preacher (Abel Tate) in "Brother Wayne Hudson", Dunleavy in "Rory - New England Male", Kroll in "Admiral Action - Military Man", Shoes in "Nate". One take per line; raw takes in `voice/source/`, prompts and acting cues in `scripts/voice_cues.json`, built by `scripts/install_voice.py` (trimmed, -16 LUFS; Preacher's pipe treatment added there) | ElevenLabs paid-plan commercial licence |

Everything else is a synthesised stand-in made by `scripts/make_audio.py`: the room tone, wind, hum, drips, steam and
boiler in the beds (`tools/sfx.py`), every effect (`slot_clank`, `door_slam`, `pipe_knock`, `flush`, `saw_rasp`,
`drone_buzz`, `camera_servo`, `padlock_snap`, `pickup`, `score`, `death`, `combine`, `door_clunk`), Gus's rubber-sandal
footsteps (`steps/sandal_1..4` on concrete, `steps/tile_1..4` on wet tile, `steps/brick_1..4` on gritty tunnel brick,
from `sfx.footstep()`), and the music, written as song files in
`songs/` and rendered with AdLib-style FM voices by `tools/chiptune.py`: `music_cell` (the cell by day), `music_night`
(lights out), `music_yard`, `music_showers` (a bell echoing off the tiles), `music_chow` (a walking bass and clattering
hi-hat), `music_escape` (the pipe chase, with a B section), `music_dawn` (the marsh ending: the theme resolved to A
major, played once to a held chord) and `win_jingle` (the win sound: the fanfare alone, no applause). A real recording
replaces any of them at the same path; credit it here and in `metadata.credits`.

- `win_applause.mp3`: the win sting mixed with **SW_DHBP_Applause_3** by jppi_Stu, https://freesound.org/s/33564/, licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Trimmed to 7 s, faded, levelled and mixed by `scripts/make_win_applause.py`; the original is `audio/source/applause_jppi_stu.flac`.
