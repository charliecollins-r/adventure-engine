#!/usr/bin/env python3
"""The card's cover: the music salon, a mid-game room: Ida, her boots off, swimming over the drowned grand piano
towards the gramophone, the sun coming down through the open deck, with every sprite that shows as she first sees the
room (advkit.cover.room_as_played), so it gives away no pickup, no late room and nothing of the ending. One room, no cuts: the "card" layout, a tall slice of the room
(centred on `centre`, in the 1920-wide room) at the top of the card, fading into the card's dark under its title.
Writes covers/cover.webp (metadata.cover); `--spec` prints the panel for tools/cover-video.mjs, which films it live for the
hover loop (covers/cover_live.mp4/.webm, metadata.cover_video)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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
    "panels": [{"view": "music", "centre": 880, "state": {"flags": {"afloat": "true"}},
                "hero": {"at": [440, 340], "sprite_set": "swim", "facing": "right", "frame": 0, "shadow": False}}],
    # the owner (Dec 17 2026): the bow or the music salon, and Ida swimming, "a preview image of her swimming", in an
    # early-to-mid room with no spoilers; a hero only where the hero is the hook, and then mid-action
}

if __name__ == '__main__':
    cover_main(SPEC)
