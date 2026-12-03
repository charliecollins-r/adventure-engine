#!/usr/bin/env python3
"""The Community card's cover: the attic as the game starts, with Tilly on her start spot and every sprite that shows
(tools/advkit/cover.py room_as_played: the magnet on the shelf, the yo-yo on the horse, the key glinting in the crack,
Biscuit on his cushion, the rain on the window), so the cover never gives away which things are pickups. Writes
covers/cover.webp (1920x1080, metadata.cover); `--spec` prints the panel for tools/cover-video.mjs, which films it
live for the hover loop (covers/cover_live.mp4/.webm, metadata.cover_video)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "panels": [{"view": "attic", "centre": 960, "hero": True}],   # one panel: the whole attic
}

if __name__ == '__main__':
    cover_main(SPEC)
