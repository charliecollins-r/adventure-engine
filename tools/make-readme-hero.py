#!/usr/bin/env python3
"""README.md's first picture: one scene from each of five adventures, cut on a slant like the adventure cards' covers.

    python3 tools/make-readme-hero.py            # writes docs/images/readme-hero.webp (2400x1080)

Each panel is drawn from the game itself (tools/advkit/cover.py room_as_played: the room as the player first sees it,
with every sprite that shows and the hero on his spot) and the three are cut with advkit.cover.collage, the same
slant and dark-gold dividers as the card covers, in the Play page's order: Follow the Water's crash (Nell under the
Cub's wing), the Marguerite's bow (Ida swimming), Tilly's attic in the middle (the warmest, so the eye lands there),
Blackmarsh's chow hall and Halfmoon Ledge's gallery in the gale: one from each of the five adventures that ship (owner,
Dec 27 2026; As Big as It Looks' village stood in the middle before it left the menu). Re-run it when one of those
rooms changes.
"""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import json
from advkit.cover import room_as_played, collage

# (adventure folder, view, the x in the 1920-wide room that sits at the panel's centre, the hero, the state), the hero
# and state as each game's own scripts/build_cover.py draws them where it shows him
PANELS = [
    ('follow-the-water', 'crash', 700, True, None),
    ('wreck-of-the-marguerite', 'bow', 1220, {'at': (699, 347), 'sprite_set': 'swim', 'facing': 'right', 'frame': 0,
                                              'shadow': False}, {'flags': {'afloat': 'true'}}),
    ('tilly-and-the-attic-door', 'attic', 960, True, None),
    ('blackmarsh', 'chow_hall', 1040, True, None),
    ('halfmoon-ledge', 'gallery', 760, True, None),
]
SIZE = (2400, 1080)
OUT = os.path.join(ROOT, 'docs', 'images', 'readme-hero.webp')


def main():
    panels = []
    for folder, view, centre, hero, state in PANELS:
        root = os.path.join(ROOT, 'adventures', folder)
        with open(os.path.join(root, 'adventure.json'), encoding='utf-8') as f:
            adventure = json.load(f)
        panels.append((room_as_played(adventure, view, state=state, hero=hero, root=root), centre))
    collage(panels, OUT, size=SIZE, quality=86, nearest=True)
    print(f'wrote {os.path.relpath(OUT, ROOT)}')


if __name__ == '__main__':
    main()
