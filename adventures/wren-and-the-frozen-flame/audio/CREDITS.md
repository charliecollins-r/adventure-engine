# Wren and the Frozen Flame: audio credits

| File | Source | License |
| --- | --- | --- |
| `voice/intro_narr_*.mp3`, `voice/death_*.mp3`, `voice/win_narr.mp3` | ElevenLabs, Eleven v4: the platform narrator "David" (`scripts/narrator_takes.json`, `docs/voice/narrator_batch.json`) | ElevenLabs paid-plan commercial licence |
| `steps/stone_step_1..6.mp3` (Wren's steps on the Warm House's flagstones) | ElevenLabs sound generation (Dec 27 2026, the owner: the code-made stone steps needed to sound "more real"): one 7 s take of leather boots walking unhurried on bare stone, shared with Follow the Water (its `scripts/recorded_sfx.json`, `stone_steps`; 77 credits, logged there), the raw take in `steps/source/stone_steps.mp3`, cut into six steps at the heel strikes by `scripts/make_steps.py` (`tools/sfx.py` `recorded_steps`) and mastered to -24 LUFS | ElevenLabs paid-plan commercial licence |
| `intro_*.mp3` | Made by code (`scripts/build_intro.py`, `tools/sfx.py`) | Made for this game |
| everything else (`steps/wood_step_*`, the room beds, the music, the effects) | Came with the package, made by code for this game (tools/advkit, `tools/sfx.py`, `tools/chiptune.py`) | Made for this game |
