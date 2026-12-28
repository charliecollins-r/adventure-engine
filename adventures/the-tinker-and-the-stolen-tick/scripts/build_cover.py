#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: the card's cover, one room as the game starts with every sprite that shows (advkit.cover.room_as_played),
so it never gives away a pickup or a solution. Each card has its own subject and framing (CLAUDE.md → Metadata for
cards): pick the room and the crop that sell the place once the real art is in (a creature, a prop, the hero
mid-action, close or wide; never a late room). Writes covers/cover.webp (metadata.cover; make.py adventure runs it).
`--spec` prints the panel for tools/cover-video.mjs, which films it live for the hover loop (covers/cover_live.mp4/
.webm; then add metadata.cover_video in build_adventure.py).
"""

import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))


sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit.cover import cover_main

# time stopped on the Fair Green, in one picture: the juggler looking up at his six balls, and the clock a minute short of
# seven over them. A painting, not a view: tools/cover-video.mjs films its hover loop in the opening scene that uses it
# (advkit.cover.film_scene), so parts/opening.py must have a scene on backgrounds/stopped_fair.webp before `--spec` runs.
SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "layout": "card",
    "panels": [{"image": "backgrounds/stopped_fair.webp", "centre": 960}],
}

if __name__ == '__main__':
    cover_main(SPEC)
