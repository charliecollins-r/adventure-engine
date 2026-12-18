#!/usr/bin/env python3
"""The card's cover: the spacewalk the game opens on: the pilot small just below and left of the satellite, Earth below, as the game starts, with every sprite that shows (advkit.cover.room_as_played),
so it never gives away a pickup or a later room. One room, no cuts: the "card" layout, a tall slice of the room
(centred on `centre`, in the 1920-wide room) at the top of the card, fading into the card's dark under its title.
Writes covers/cover_collage.webp (metadata.cover); `--spec` prints the panel for tools/cover-video.mjs, which films it live for the
hover loop (covers/cover_live.mp4/.webm, metadata.cover_video)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover_collage.webp",
    "video": "covers/cover_live",
    "layout": "card",               # one room, the Play page card's shape, fading into its dark under the title
    "panels": [{"view": "intro_spacewalk", "centre": 1120, "hero": {"sprite_set": "eva_tune", "at": (500, 530)}}],
    # the spacewalk the game opens on: the pilot small against the satellite, Earth below (owner, Dec 17 2026: each
    # card its own subject and framing; the opening, so nothing is given away); the slice on the satellite, dish to
    # boom, with him floating just below and to the left of its body (owner, Dec 17 2026: "framed a little weird" with
    # him on the card's edge)
}

if __name__ == '__main__':
    cover_main(SPEC)
