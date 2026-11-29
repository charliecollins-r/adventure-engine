# The Silas voice, backed up

The opening's pilot lines as they were in the ElevenLabs voice "Silas – Weathered Villain", before they were
regenerated in "Brian – Deep, Resonant and Comforting" (Nov 2026). Same layout as `intro/audio/`:

- `v2/p0..p6.mp3` (+ `v2/source/`): the spoken exchanges with Relay and the cutscene lines
- `v2/voice/*.mp3` (+ `v2/voice/source/`): s01-s25 (his thoughts), w01 (the wake-up line), t01-t10 (the tips)

To go back to Silas, from `scenarios/the-harvest`:

```bash
cp -r intro/audio/silas_backup/v2/. intro/audio/v2/
python3 scripts/build_intro_v2.py
```

(`build_intro_v2.py` re-times the opening from the clips' lengths.)
