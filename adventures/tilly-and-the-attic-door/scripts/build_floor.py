#!/usr/bin/env python3
"""The attic's floor mask, made from the painting with no human in the loop (CLAUDE.md rule 16).

advkit.floors.floor_mask_from_painting() flood-fills the open floorboards from seed points on every differently lit
patch (the warm boards, the purple shade at the front, the window's pale sunlight), stopping at the crack's dark
gap and the wall's lilac. The rafters and the wall planks are the floor's colour, so everything above the skirting
board is cut; so is each piece of furniture from its top down to its base (Tilly is always drawn over the painting:
standing behind the chest or the pouf would put her on top of it). The rug lies flat, so she may stand on it.

Writes backgrounds/floor_masks/attic.png (the painting with its open floor pure magenta, the same file an owner would
paint). build_adventure.py traces the walk_area from it with advkit.floors.walk_area_from_mask().

    python3 adventures/tilly-and-the-attic-door/scripts/build_floor.py

Proof (also run by `make.py check`):
    node tools/preview-hotspots.mjs adventures/tilly-and-the-attic-door/adventure.json attic --check \\
         --mask adventures/tilly-and-the-attic-door/backgrounds/floor_masks/attic.png --clean --ghosts
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
from advkit import floors  # noqa: E402

PAINTING = os.path.join(ROOT, "backgrounds", "attic.webp")
MASK = os.path.join(ROOT, "backgrounds", "floor_masks", "attic.png")

# 960x720 units. Seeds on every differently lit patch of board.
SEEDS = [(150, 650), (290, 600), (480, 540), (600, 560), (620, 640), (520, 700), (250, 700), (700, 610),
         (80, 700), (330, 520), (700, 530), (560, 610), (650, 600), (470, 660), (200, 610)]
EXCLUDE = [
    [0, 0, 960, 498],                                        # walls and rafters: wood the floor's colour
    [[0, 498], [60, 498], [48, 545], [0, 566]],              # the left wall's foot, under the slope
    [[40, 380], [259, 380], [259, 572], [150, 575], [42, 568]],   # the star chest, down to its base
    [512, 380, 236, 152],                                    # Pepper the rocking horse, down to her rockers (y 532)
    [742, 240, 218, 322],                                    # the armchair, down to its feet (y 562)
    [[752, 720], [748, 655], [760, 610], [800, 582], [880, 570], [960, 572], [960, 720]],   # Biscuit's pouf
    [[368, 553], [462, 553], [446, 640], [436, 720], [332, 720], [342, 640]],   # the crack (the hole, and its lip)
    [0, 0, 8, 720], [0, 718, 960, 2],                        # the screen's left and bottom edges: she stays whole
]
INCLUDE = [
    [[632, 552], [770, 540], [806, 612], [700, 622]],         # the rag rug lies flat: she can stand on it
    [360, 498, 110, 55],                                     # the boards behind the crack, seams and all (the door spot)
]


def build(out=MASK):
    return floors.floor_mask_from_painting(PAINTING, SEEDS, tolerance=34, exclude=EXCLUDE, include=INCLUDE, out=out)


if __name__ == "__main__":
    m = build()
    print(f"wrote {MASK}: {int(m.sum())} floor units")
