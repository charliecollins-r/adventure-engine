#!/usr/bin/env python3
"""Blackmarsh's walkthrough.md from route.json: the shared tools/playthrough/walkthrough.py with this adventure's wording.

    python3 adventures/blackmarsh/scripts/playthrough/walkthrough.py [log.md] [--out FILE]
"""
import os, runpy, sys
INTRO = ('Spoilers: the whole escape, in the order a person might play it (about four days). '
         'Generated from `scripts/playthrough/route.json` by `scripts/playthrough/walkthrough.py`; '
         '`play.cjs` plays the same route through the real game and wins with no errors. '
         'Hints in the game (the **?** button) give the same steps one at a time.')
sys.argv = [sys.argv[0], 'blackmarsh', *sys.argv[1:], '--intro', INTRO, '--people-like', 'ruiz',
            '--wait-text', 'Wait until the camera turns to the wall.']
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools/playthrough/walkthrough.py'), run_name='__main__')
