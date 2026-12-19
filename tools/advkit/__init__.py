"""advkit: shared build helpers for Adventure Engine adventures.

    import sys; sys.path.insert(0, "tools")       # from the repo root (or the path to tools/ from your script)
    from advkit.adventure import *                 # effect/condition/interaction/object helpers, Cues, write_json
    from advkit import sprites as S               # keying, splitting, scaling, aligning, palettes, compositing
    from advkit import sfx, chiptune              # tools/sfx.py and tools/chiptune.py, re-exported
    from advkit import voice                      # install voice takes (trim, -16 LUFS) and attach them by text
    from advkit import pixgrid as P               # pixel-art games: read a picture on its own grid, never average
    from advkit import refs                       # true-size reference pictures read from adventure.json
    from advkit import anchors as A               # body points per frame (a helmet that follows the head)
    from advkit import runbook                    # the owner's art and voice runbook from one declaration

See tools/advkit/README.md.
"""
import importlib
import os
import sys

__all__ = ["adventure", "sprites", "anchors", "voice", "pixgrid", "refs", "cover", "runbook", "sfx", "chiptune"]

_TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def __getattr__(name):
    # sfx and chiptune live next to the package (tools/sfx.py, tools/chiptune.py); import them on first use so
    # importing advkit never needs ffmpeg or touches the audio code.
    if name in ("sfx", "chiptune"):
        if _TOOLS not in sys.path:
            sys.path.insert(0, _TOOLS)
        mod = importlib.import_module(name)
        globals()[name] = mod
        return mod
    if name in ("adventure", "sprites", "anchors", "voice", "pixgrid", "refs", "cover", "runbook"):
        mod = importlib.import_module(f"{__name__}.{name}")
        globals()[name] = mod
        return mod
    raise AttributeError(name)
