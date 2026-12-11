#!/usr/bin/env python3
"""README.md's first picture: one scene from each showcase, cut on a slant like the adventure cards' covers.

    python3 tools/make-readme-hero.py            # writes docs/images/readme-hero.webp (1920x1080)

Each panel is drawn from the game itself (tools/advkit/cover.py room_as_played: the room as the player first sees it,
with every sprite that shows and the hero on his spot) and the three are cut with advkit.cover.collage, the same
slant and dark-gold dividers as the card covers. The Harvest's Specimen Archive, Tilly's attic in the middle (the
brightest, so the eye lands there), Blackmarsh's chow hall. Re-run it when one of those rooms changes.
"""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import json
from advkit.cover import room_as_played, collage

# (scenario folder, view, the x in the 1920-wide room that sits at the panel's centre, the hero), as each game's own
# scripts/build_cover.py draws it
PANELS = [
    ('the-harvest', 'act1_specimen_archive', 760, {'at': (434, 576), 'facing': 'right', 'scale': 0.9}),
    ('tilly-and-the-attic-door', 'attic', 1000, True),
    ('blackmarsh', 'chow_hall', 1040, True),
]
OUT = os.path.join(ROOT, 'docs', 'images', 'readme-hero.webp')


def main():
    panels = []
    for folder, view, centre, hero in PANELS:
        root = os.path.join(ROOT, 'scenarios', folder)
        with open(os.path.join(root, 'scenario.json'), encoding='utf-8') as f:
            scenario = json.load(f)
        panels.append((room_as_played(scenario, view, hero=hero, root=root), centre))
    collage(panels, OUT, quality=88)
    print(f'wrote {os.path.relpath(OUT, ROOT)}')


if __name__ == '__main__':
    main()
