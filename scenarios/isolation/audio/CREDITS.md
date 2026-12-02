# Isolation: audio credits

| File | Source | Licence |
| --- | --- | --- |
| `ambient_cell_night.mp3` (the coughs) | "Cough (3)" by OwlStorm, https://freesound.org/s/151217/ (original in `source/cough_owlstorm_151217.wav`) | CC0 |
| `ambient_yard.mp3` (the fence rattling) | "shaking chain link fence vibration" by FartMuffin, https://freesound.org/s/571421/ (original in `source/fence_rattle_fartmuffin_571421.mp3`; the first 3 seconds are used) | CC0 |

Everything else is a synthesised stand-in made by `scripts/make_audio.py`: the room tone, wind, hum, drips, steam and
boiler in the beds (`tools/sfx.py`), every effect (`slot_clank`, `door_slam`, `pipe_knock`, `flush`, `saw_rasp`,
`drone_buzz`, `camera_servo`, `padlock_snap`, `pickup`, `score`, `death`, `combine`, `door_clunk`), Gus's rubber-sandal
footsteps (`steps/sandal_1..4` on concrete, `steps/tile_1..4` on wet tile, `steps/brick_1..4` on gritty tunnel brick,
from `sfx.footstep()`), and the music, written as song files in
`songs/` and rendered with AdLib-style FM voices by `tools/chiptune.py`. A real recording replaces any of them at the
same path; credit it here and in `metadata.credits`.
