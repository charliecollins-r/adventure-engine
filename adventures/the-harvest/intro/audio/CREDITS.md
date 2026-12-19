# Intro audio credits

Voices and sound effects generated with [ElevenLabs](https://elevenlabs.io). Some early takes (the tutorial tips among them)
were made on the free plan (attribution required, non-commercial use only); they will be re-recorded on a paid plan before
the release. The "Stargazer" bed (CC BY-NC) that once played here and on the menu was deleted on Dec 19 2026; the spacewalk
plays `bed_space_ambience.mp3`, made from the owner's own menu clip.

| File(s) | Source |
|---|---|
| `v2/c2`–`c4.mp3`, `r1`–`r3.mp3` (Relay Control, Emily voice) | ElevenLabs text to speech ([elevenlabs.io](https://elevenlabs.io)) |
| `v2/p0`, `p1`, `p3`–`p6.mp3`, `v2/voice/s01`–`s25.mp3`, `w01.mp3` (the pilot) | ElevenLabs text to speech, voice "Brian – Deep, Resonant and Comforting", model Eleven v4 with acting cues (`scripts/voice_cues_intro.json`), made through the ElevenLabs connector and installed by `scripts/tts_intro_lines.py --install` (Nov 2026). |
| `v2/voice/t01`–`t10.mp3` (the tutorial tips) | ElevenLabs text to speech, voice "Silas – Weathered Villain" (still the Silas takes: the monthly allowance ran out before they were redone) |
| `v2/breath_loop.mp3` (looped), `v2/panel.mp3`, `v2/stars_out.mp3`, `v2/harvest.mp3`, `v2/scan.mp3`, `v2/pod.mp3`, `v2/heartbeat.mp3`, `v2/glass.mp3` | ElevenLabs sound effects ([elevenlabs.io](https://elevenlabs.io)), for the new intro (not wired in yet) |
| `radio_rock.mp3`, `radio_rock_out.mp3` (and `source/radio_rock.mp3`) | "rock music loop" by Prime45 (https://freesound.org/s/470766/), Creative Commons 0; through a helmet-speaker filter, and crackled out into static, by `scripts/make_radio_rock.py` |
| `source/fm_tuning.wav` (the tuning-in at the start of `radio_rock.mp3`, and the scramble in `radio_rock_out.mp3`) | "FM radio tuning" by MrAuralization (https://freesound.org/s/269702/), Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/); filtered and level-matched by `scripts/make_radio_rock.py` |
| `music_dread.mp3`, `sting_dread.mp3` | Procedural stand-ins synthesised for this project (`scripts/make_intro_placeholders.py`), Creative Commons 0 |

`source/` holds the untouched originals; the files here are loudness-mastered from them by `scripts/master_intro_audio.py`.

- `v2/crash.mp3` (the pod coming down at the end of the abduction cutscene, after the glass gives): "custom_metal_crash_with_glass_debris_03022026" by Artninja, https://freesound.org/s/847085/, Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/). Cut to its first crash (the download holds the same crash twice, 3.9 s apart) and mastered to -19 LUFS by `scripts/master_intro_audio.py` (original in `v2/source/crash.mp3`).
