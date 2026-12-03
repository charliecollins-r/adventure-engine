"""The helpers every first-floor module uses (tools/advkit/scenario.py)."""
import os, sys


def _tools():
    """The repo's tools/ folder: $ADVKIT_TOOLS (make.py sets it, so a copy of this folder elsewhere still builds), else
    the nearest tools/advkit above this file."""
    if os.environ.get('ADVKIT_TOOLS'):
        return os.environ['ADVKIT_TOOLS']
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return os.path.join(d, 'tools')
        d = os.path.dirname(d)
    raise SystemExit('tools/advkit not found: run inside the repo, or set ADVKIT_TOOLS to its tools/ folder')


sys.path.insert(0, _tools())
from advkit.scenario import (M, SF, SS, ADD, REM, SHOW, HIDE, VIEW, SCORE, DELAY, IF, DIE, WIN, DLG, CH, SOUND, ANIM,  # noqa: F401
                             F, NF, ST, HAS, NHAS, INV, NOT_IN, ANY, ALL, I)
