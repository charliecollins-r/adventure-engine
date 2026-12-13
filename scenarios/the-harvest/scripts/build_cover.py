#!/usr/bin/env python3
"""The Community card's cover: the spacewalk above Earth, the Stasis Hold, and the Specimen Archive with the pilot
standing at the base of its pedestal (the owner's call: he was hard to see in the Hold), cut on a slant and stacked. Each room is
drawn as the player first sees it, with every sprite that shows (tools/advkit/cover.py room_as_played: the log
crystal, the holographic planets, the cataloguer...), so the cover never gives away which things are pickups.
Writes covers/cover_collage.webp (1080x1728, the three rooms stacked on the upright card, metadata.cover); `--spec` prints the panels for tools/cover-video.mjs,
which films the same slices live for the hover loop (covers/cover_live.mp4/.webm, metadata.cover_video).
The pilot stands at 0.9 of his floor size: the pedestal stands a little behind the floor where he walks."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover_collage.webp",
    "video": "covers/cover_live",
    "layout": "stack",              # stacked top to bottom for the Play page's upright card
    "slant": 90,
    "panels": [
        {"view": "intro_spacewalk", "centre": 1192, "hero": False},
        {"view": "act1_stasis_hold", "centre": 960, "hero": False},
        # on the grating, left of the pedestal's base, facing right to it
        {"view": "act1_specimen_archive", "centre": 960, "hero": {"at": [434, 576], "facing": "right", "scale": 0.9}},
    ],
}

if __name__ == '__main__':
    cover_main(SPEC)
