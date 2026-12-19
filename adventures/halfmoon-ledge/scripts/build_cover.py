#!/usr/bin/env python3
"""The card's cover: the keeper's room: a close shot of the storm window with a schooner on the swell, as the game starts, with every sprite that shows (advkit.cover.room_as_played),
so it never gives away a pickup or a later room. One room, no cuts: the "card" layout, a tall slice of the room
(centred on `centre`, in the 1920-wide room) at the top of the card, fading into the card's dark under its title.
Writes covers/cover.webp (metadata.cover); `--spec` prints the panel for tools/cover-video.mjs, which films it live for the
hover loop (covers/cover_live.mp4/.webm, metadata.cover_video)."""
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

SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "layout": "card",               # one room, the Play page card's shape, fading into its dark under the title
    "panels": [{"view": "room", "centre": 640, "middle": 470, "zoom": 1.5, "hero": False}],
    # close on the storm window, the schooner's lantern out on the swell, the reading lamp on the table, no keeper
    # (owner, Dec 17 2026: each card its own subject; zoom 1.5 keeps the 480 grid whole, 6 screen pixels a game pixel)
}

if __name__ == '__main__':
    cover_main(SPEC)
