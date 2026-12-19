#!/usr/bin/env python3
"""The card's cover: the cell after lights out: moonlight through the slit window across the bunk, with no one in it, as the player first sees it, with every sprite that shows (advkit.cover.room_as_played),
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
    "panels": [{"view": "cell_night", "centre": 700, "hero": False}],
    # the cell after lights out, the moon through the slit window across the bunk, no Gus (owner, Dec 17 2026: the
    # row read as one template with the hero front and centre in every card)
}

if __name__ == '__main__':
    cover_main(SPEC)
