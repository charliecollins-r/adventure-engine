#!/usr/bin/env python3
"""The card's cover: the bow, an early room: Ida, her boots off, swimming in the open blue water off the liner's
bow, the shot line beside her, with every sprite that shows as she first sees the room (advkit.cover.room_as_played),
so it gives away no pickup, no late room and nothing of the ending. Her tan suit and copper helmet sit against open
water, not wood or brass, so she reads as a diver at card size (the owner: the music salon "bled together").
One room, no cuts: the "card" layout, a tall slice of the room (centred on `centre`, in the 1920-wide room) at the
top of the card, fading into the card's dark under its title.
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
    # a little lower in the water than at first (owner, Dec 19 2026), the hose from the surface above the shot line as
    # in the game (HOSE_FROM["bow"]), the same in the still and the hover loop
    # her swim frames carry the helmet on the hose point (build_sprites.helmet_on_hose), so her feet point sits
    # about 100 below and 94 right of the drawn swimmer
    # the eagle ray (bow_ray_0) is left out of the card: at her new depth it crossed her helmet
    "panels": [{"view": "bow", "centre": 1260, "state": {"flags": {"afloat": "true"}, "visible": {"bow_ray_0": False}},
                "hero": {"at": [699, 410], "sprite_set": "swim", "facing": "right", "frame": 0, "shadow": False}}],
    # the owner (Dec 17 2026): Ida swimming, "a preview image of her swimming", early-to-mid room, no spoilers; then:
    # the swimmer must not blend into the background (the music salon's piano and wood are her colours), so open water
}

if __name__ == '__main__':
    cover_main(SPEC)
