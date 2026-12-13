#!/usr/bin/env python3
"""The Community card's cover: the cell, the chow hall with Gus standing on his start spot, and the showers, cut on a
slant, so the card shows a whole prison break rather than one cell. Each room is drawn as the player first sees it,
with every sprite that shows (tools/advkit/cover.py room_as_played: the shelf things, the tray, the soap, the
inmates and guards), nearest-neighbour on the game's pixel grid, so the cover never gives away which things are
pickups. Writes covers/cover_collage.webp (1440x2100, the three rooms stacked on the upright card, metadata.cover); `--spec` prints the panels for
tools/cover-video.mjs, which films the same slices live for the hover loop (covers/cover_live.mp4/.webm,
metadata.cover_video)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover_collage.webp",
    "video": "covers/cover_live",
    "layout": "stack",              # stacked top to bottom for the Play page's upright card
    "size": [1440, 2100],           # 3x the game's 480-pixel grid, so the pixels stay whole
    "slant": 110,
    "panels": [
        {"view": "cell", "centre": 960, "hero": False},
        {"view": "chow_hall", "centre": 960, "hero": True},      # Gus on the chow hall's start spot (540, 640)
        {"view": "showers", "centre": 960, "hero": False},
    ],
}

if __name__ == '__main__':
    cover_main(SPEC)
