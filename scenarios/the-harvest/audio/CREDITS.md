# Audio credits

| File(s) | Source | License |
|---|---|---|
| `steps/metal_step_1..4.mp3` | Four steps cut from "Metal Steps" by Phil25, https://freesound.org/s/208101/ (trimmed, faded, peak-normalised to -4 dB) | Creative Commons 0 |
| `noise_clang.mp3`, `alarm.mp3`, `curator_steps.mp3` | Derived from the same "Metal Steps" recording by Phil25 (pitched down, layered, filtered) | Creative Commons 0 |
| `discovery.wav` | Synthesised for this project (a rising four-note chime) | Creative Commons 0 |
| `voice/*.mp3` | ElevenLabs text-to-speech, voice "Silas – Weathered Villain" ([elevenlabs.io](https://elevenlabs.io)); attribution required, non-commercial on the free plan | ElevenLabs terms |
| `death_sting.mp3` | Synthesised for this project (a low hit and a falling dissonant cluster) | Creative Commons 0 |
| `patrol_skitter.mp3` | Synthesised for this project (metal leg ticks and a servo whine, getting closer; loudness-normalised with ffmpeg) | Creative Commons 0 |
| `patrol_skitter_far.mp3` | `patrol_skitter.mp3`, softened with a slight room echo (heard through a wall), made with ffmpeg | Creative Commons 0 |
| `deaths/caught_drone.mp3`, `deaths/fall_gap.mp3`, `deaths/gas.mp3`, `deaths/fan.mp3` | ElevenLabs sound effects ([elevenlabs.io](https://elevenlabs.io)); originals in `deaths/source/`, mastered by `scripts/master_intro_audio.py` | ElevenLabs terms (see README → Attribution) |
| `ambient_ship_drone.mp3` (the ship's default bed, also the Security Hub's), `ambient_feeding.mp3` (the Feeding Station: the barrier's hum and crackle, drips, the trough's gurgle) | Synthesised for this project by `scripts/make_room_beds.py` (tools/sfx.py), -20 LUFS loops | Creative Commons 0 |
| `door_open_close.mp3` | "door_open_close" by primeval_polypod, https://freesound.org/s/156507/ (tail cut to 1.1 s, mastered to -24 LUFS by `scripts/make_room_beds.py`; original in `source/door_open_close.wav`) | Attribution NonCommercial 3.0 |
| `source/alarm.mp3` | The original of `alarm.mp3` (now -20 LUFS), mastered by `scripts/make_room_beds.py` | as the file it comes from |
| `music/the_hold.mp3` ("The Hold": the Stasis Hold, its close-up, the Curator glimpse), `music/corridors.mp3` ("Corridors": the other first-floor rooms), `music/alarm.mp3` ("Alarm": while the hunters are out) | The owner's score, made with ElevenLabs Music (Dec 10 2026; originals "Living Hull", "Deep Hull Loop" and "Pursuit Loop" in `music/source/`), cut to seamless loops at the beat and mastered by `scripts/install_music.py` | ElevenLabs terms (see README → Attribution) |
| `ambient_stasis_hold.mp3` (the Stasis Hold and its cataloguer close-up: pod hum, drips, a slow pump), `ambient_morgue.mp3` (a cold compressor hum, ticks of cooling metal), `ambient_archive.mp3` (a low drone under a crystalline shimmer) | Synthesised for this project by `scripts/make_room_beds.py` (tools/sfx.py): -21, -24 and -21 LUFS loops | Creative Commons 0 |
| `ambient_lab.mp3` | A seamless 90 s loop cut from the original 10-minute lab ambience (`source/ambient_lab.mp3`) and mastered to -20 LUFS by `scripts/make_room_beds.py`. The original's source and licence are not recorded here: check before release | unknown: check before release |
| `source/curator_steps.mp3`, `source/score.mp3`, `source/death_sting.mp3` | Originals of `curator_steps.mp3` (now -26 LUFS, filtered, with a long tail), `score.mp3` and `death_sting.mp3` (both now about -20 LUFS), mastered by `scripts/make_room_beds.py` | as the files they come from |

Intro cinematic audio: see `../intro/audio/CREDITS.md`.

## Soft footsteps (the Gut)

`steps/soft_step_1..6.mp3`: six single steps cut from "Rug Doll Footsteps" by IENBA, https://freesound.org/s/757485/, Creative Commons 0 (the same steps Tilly and the Attic Door uses; wired onto the Gut's views by `scripts/wire_footsteps.py`).
