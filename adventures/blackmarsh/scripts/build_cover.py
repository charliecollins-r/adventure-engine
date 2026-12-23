#!/usr/bin/env python3
"""The card's cover: the chow hall as the player first sees it, with every sprite that shows (advkit.cover.room_as_played),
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
    "panels": [{"view": "chow_hall", "centre": 1300,
                "hero": {"at": (662, 664), "facing": "down", "sprite_set": "idle", "frame": 0}}],
    # the chow hall as he first walks in: Shoes behind the steaming counter, the CO with his wand, the red floor under
    # the green light (owner, Dec 20 2026: a more colourful card than the night cell), and Gus on the red floor near
    # its centre, facing us on his idle frame at play size with his shadow (owner, Dec 22 2026: "put Gus on the red
    # floor center or something on there so that we can see it"; the owner's call over the rule that a card never
    # stands the hero front and centre)
}

if __name__ == '__main__':
    cover_main(SPEC)
