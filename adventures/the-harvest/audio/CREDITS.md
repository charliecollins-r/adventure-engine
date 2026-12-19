# Audio credits

| File(s) | Source | License |
|---|---|---|
| `steps/metal_step_1..4.mp3` | Four steps cut from "Metal Steps" by Phil25, https://freesound.org/s/208101/ (trimmed, faded, peak-normalised to -4 dB) | Creative Commons 0 |
| `noise_clang.mp3`, `alarm.mp3`, `curator_steps.mp3` | Derived from the same "Metal Steps" recording by Phil25 (pitched down, layered, filtered) | Creative Commons 0 |
| `discovery.wav` | Synthesised for this project (a rising four-note chime) | Creative Commons 0 |
| `voice/*.mp3` | ElevenLabs text-to-speech ([elevenlabs.io](https://elevenlabs.io)): the pilot in "Brian – Deep, Resonant and Comforting", the Keth-Vari in a voice designed for the game, the death cards in "Older Joe", and the game's other speakers. No room line is "Silas" any more: that voice reads only the opening's ten tutorial tips (`../intro/audio/CREDITS.md`). Some early takes were made on the free plan (attribution required, non-commercial only) and will be re-recorded on a paid plan before the release | ElevenLabs terms |
| `death_sting.mp3` | Synthesised for this project (a low hit and a falling dissonant cluster) | Creative Commons 0 |
| `patrol_skitter.mp3` | Synthesised for this project (metal leg ticks and a servo whine, getting closer; loudness-normalised with ffmpeg) | Creative Commons 0 |
| `patrol_skitter_far.mp3` | `patrol_skitter.mp3`, softened with a slight room echo (heard through a wall), made with ffmpeg | Creative Commons 0 |
| `deaths/caught_drone.mp3`, `deaths/fall_gap.mp3`, `deaths/gas.mp3`, `deaths/fan.mp3` | ElevenLabs sound effects ([elevenlabs.io](https://elevenlabs.io)); originals in `deaths/source/`, mastered by `scripts/master_intro_audio.py` | ElevenLabs terms (see README → Attribution) |
| `ambient_ship_drone.mp3` (the ship's default bed, also the Security Hub's), `ambient_feeding.mp3` (the Feeding Station: the barrier's hum and crackle, drips, the trough's gurgle) | Synthesised for this project by `scripts/make_room_beds.py` (tools/sfx.py), -20 LUFS loops | Creative Commons 0 |
| `door_open_close.mp3` (the room-change door) | Synthesised for this project by `scripts/make_room_beds.py` (`ship_door()`: a living ship's iris unsealing with a breath of air, sliding open with a wet rasp over a servo's moan, seating with a soft thud), 1.1 s at -22.5 LUFS. It replaced a CC BY-NC recording (freesound 156507) on Dec 19 2026, deleted with its original | Creative Commons 0 |
| `source/alarm.mp3` | The original of `alarm.mp3` (now -20 LUFS), mastered by `scripts/make_room_beds.py` | as the file it comes from |
| `music/the_hold.mp3` ("The Hold": the Stasis Hold, its close-up, the Curator glimpse), `music/corridors.mp3` ("Corridors": the other first-floor rooms), `music/alarm.mp3` ("Alarm": while the hunters are out) | The owner's score, made with ElevenLabs Music (Dec 10 2026; originals "Living Hull", "Deep Hull Loop" and "Pursuit Loop" in `music/source/`), cut to seamless loops at the beat and mastered by `scripts/install_music.py` | ElevenLabs terms (see README → Attribution) |
| `ambient_stasis_hold.mp3` (the Stasis Hold and its cataloguer close-up: pod hum, drips, a slow pump), `ambient_morgue.mp3` (a cold compressor hum, ticks of cooling metal), `ambient_archive.mp3` (a low drone under a crystalline shimmer) | Synthesised for this project by `scripts/make_room_beds.py` (tools/sfx.py): -21, -24 and -21 LUFS loops | Creative Commons 0 |
| `ambient_lab.mp3` (the Processing Lab) | Synthesised for this project by `scripts/make_room_beds.py` (`lab_bed()`: equipment hum, vent air, bubbling specimen tanks, alien instruments chirping, a scanner sweep), a seamless 90 s stereo loop at -20 LUFS. It replaced a recording whose licence couldn't be shown (the README credited freesound 212025, this file said unknown, and the file carried no tags) on Dec 19 2026, deleted with its original | Creative Commons 0 |
| `item_pickup.wav` (and `source/item_pickup.wav`) | "Synth glockenspiel bell item money gold coin pick up.wav" by ryusa, https://freesound.org/s/531175/, mastered to -21 LUFS by `scripts/make_room_beds.py` | Attribution 4.0 |
| `ambient_industrial.mp3` (the corridor and the shaft; from `source/ambient_industrial.wav`) | "Large ventilation system" by kevp888 (freesound), cut to a seamless 24 s loop at -20 LUFS by `scripts/make_room_beds.py` | Attribution 4.0 |
| `source/curator_steps.mp3`, `source/score.mp3`, `source/death_sting.mp3` | Originals of `curator_steps.mp3` (now -26 LUFS, filtered, with a long tail), `score.mp3` and `death_sting.mp3` (both now about -20 LUFS), mastered by `scripts/make_room_beds.py` | as the files they come from |

Intro cinematic audio: see `../intro/audio/CREDITS.md`.

## Soft footsteps (the Gut)

`steps/soft_step_1..6.mp3`: six single steps cut from "Rug Doll Footsteps" by IENBA, https://freesound.org/s/757485/, Creative Commons 0 (the same steps Tilly and the Attic Door uses; wired onto the Gut's views by `scripts/wire_footsteps.py`).
