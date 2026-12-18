#!/usr/bin/env python3
"""Writes Blackmarsh's scenario.json. The generator is the source of truth: edit scripts/parts/, never the JSON by hand.

Run from the repo root:  python3 scenarios/blackmarsh/scripts/build_scenario.py scenarios/blackmarsh/scenario.json
then:                    node tools/validate-scenario.mjs scenarios/blackmarsh/scenario.json
(or `python3 scenarios/blackmarsh/scripts/make.py scenario check`)

The declarations live in scripts/parts/, one file per part. Each part starts with `from .<the part before> import *`,
so it sees everything declared before it, in this order (each object is defined once, in its room, with its poses,
sprite, walk spot and warnings):
  _kit.py       tools/advkit's helpers, the thin local variants (obj, sp, inv_item, CH), the day loop, where Gus stands
  shared.py     the day loop's moments (wake, lights out, the hour out), the bunk, Gus at the door, view()
  cell.py       the cell (by day and at night: one set of objects), the book code, the grille
  yard.py       the yard: the camera's sweep, the drone drop, the mirror flash
  showers.py    the showers: the mirror, soap and hair, the guards' debt
  chase.py      the pipe chase, the dark tunnel and the padlock climax
  chow_hall.py  the chow hall (step-down: three evening meals), the metal detector
  items.py      inventory, combinations (near misses last), flags
  art.py        pose sprites, faces at the door window, ambient props, people who answer like what they stand at
                (the build_*.py scripts print the frame sizes used here), room light filters
  setting.py    setting, metadata (the card), character, the camera's cycle, Kroll's night round, the status line
  sound.py      room beds and music, the sounds table (effects are sfx= tags on the lines that make them, plus a short
                Cues table for objects whose appearance makes a sound), the voices' sequences, the card's counts, and
                the opening cinematic from intro.py (setting.intro_scenes: its last scene is the cell as built)

Helpers come from tools/advkit (advkit.scenario). This file only runs the parts in order and writes the result.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # parts/ and passwords.py, from any folder
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'scenario.json')

from parts.sound import scenario, objects, items, views, write_json  # noqa: E402  (runs every part, in order)

write_json(scenario, OUT)
print("objects", len(objects), "items", len(items), "views", len(views))
