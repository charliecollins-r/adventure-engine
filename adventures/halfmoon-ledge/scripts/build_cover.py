#!/usr/bin/env python3
"""The card's cover: the opening's first shot, the lighthouse lit over the storm (a painting panel, advkit.cover
`image`), shown before play, so it gives away no pickup or later room. One room, no cuts: the "card" layout, a tall slice of the room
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
    "panels": [{"image": "backgrounds/intro_sea_lit.webp", "centre": 560}],
    # the opening's first shot: the tower on its ledge, the lamp lit and its beam out over the storm (owner, Dec 20 2026:
    # "a visually striking screenshot"); a painting, not a view: tools/cover-video.mjs films its hover loop in the
    # opening's first scene, played alone (the rain, the spray, the lamp's glow; advkit.cover.film_scene). Zoom 1 keeps
    # the 480 grid whole, 4 screen pixels a game pixel.
}

if __name__ == '__main__':
    cover_main(SPEC)
