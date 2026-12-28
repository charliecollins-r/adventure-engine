#!/usr/bin/env python3
"""The card's cover: Biscuit asleep on her pouf under the rainy round window, beside the patchwork armchair, as the
game starts, with every sprite that shows (advkit.cover.room_as_played),
so it never gives away a pickup or a later room. One room, no cuts: the "card" layout, a tall slice of the room
(centred on `centre`, in the 1920-wide room) at the top of the card, fading into the card's dark under its title.
Writes covers/cover.webp (metadata.cover); `--spec` prints the panel for tools/cover-video.mjs, which films it live for the
hover loop (covers/cover_live.mp4/.webm, metadata.cover_video)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "layout": "card",               # one room, the Play page card's shape, fading into its dark under the title
    "panels": [{"view": "attic", "centre": 1560, "middle": 900, "zoom": 1.5,
                "hero": {"at": [733, 697], "facing": "down"}}],
    # no Tilly (owner, Dec 17 2026: the row of cards read as one template with the same hero standing in every room;
    # each card has its own subject). Dec 28 2026 (the independent panel's critic: the close crop of the door, zoomed
    # 1.5, read as a soft, upscaled empty wall): a subject, Biscuit on her pouf with the rain on the round window
    # above her, at zoom 1.2, nearer the room's own resolution
    # Dec 28 2026 (the independent panel's round 7: the armchair was the subject and Biscuit lay under the title's fade,
    # Tilly nowhere): zoom 1.5 with the floor kept, so Biscuit on her pouf sits above the title and Tilly stands at her
    # stand spot beside it, left of centre (her pet spot, where a player first meets the cat), smiling at us
}

if __name__ == '__main__':
    cover_main(SPEC)
