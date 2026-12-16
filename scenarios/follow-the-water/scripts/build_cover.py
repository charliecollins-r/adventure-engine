#!/usr/bin/env python3
"""Follow the Water: the card's cover, the room as the game starts with the hero on her spot and every sprite that shows
(advkit.cover.room_as_played), so it never gives away which things are pickups. Writes covers/cover.webp
(metadata.cover; make.py scenario runs it). `--spec` prints the panel for tools/cover-video.mjs, which films it live
for the hover loop (covers/cover_live.mp4/.webm; then add metadata.cover_video in build_scenario.py).
"""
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
    "panels": [{"view": "crash", "centre": 700, "hero": True},     # the crash clearing, Nell beside her Cub
               {"view": "fig", "centre": 820},                     # the strangler fig and the capuchin
               {"view": "river", "centre": 900}],                  # the river: where the water leads
}

if __name__ == '__main__':
    cover_main(SPEC)
