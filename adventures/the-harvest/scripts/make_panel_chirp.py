"""A stand-in for the corridor's emergency status panel answering a touch or a word: two bright notes, a short soft
pair (the panel's lines say it "chirps", so the player hears it). About 0.4 s, mastered to -18 LUFS (an effect).

    cd adventures/the-harvest && python3 scripts/make_panel_chirp.py      # --force overwrites a real recording

Writes audio/panel_chirp.mp3 (never over a file that is there, unless --force). Deterministic (tools/sfx.py).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
import sfx  # noqa: E402

OUT = 'audio/panel_chirp.mp3'
if os.path.exists(OUT) and '--force' not in sys.argv:
    sys.exit(0)
# a rising fifth, glassy and short: an instrument, not an alarm
sfx.save(sfx.chime(notes=(1567.98, 2349.32), gap=0.11), OUT, lufs=-18)
print('wrote', OUT)
