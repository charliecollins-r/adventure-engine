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

# the Fair Green, close: the juggler, his ring of balls stopped in the air, and Jory reaching for the low one
SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "layout": "card",
    "panels": [{"view": "green", "centre": 1000, "hero": {"at": [578, 659], "facing": "left", "sprite_set": "pluck"}}],
}

if __name__ == '__main__':
    cover_main(SPEC)
