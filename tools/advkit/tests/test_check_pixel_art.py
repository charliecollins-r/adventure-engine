"""check-pixel-art.py's coarse-sprite test: min_run finds the shortest run of one opaque colour."""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cpa", os.path.join(HERE, "..", "..", "check-pixel-art.py"))
cpa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpa)


def sheet(cells):
    """A sheet from rows of colour ids (0 = see-through)."""
    cols = {0: (0, 0, 0, 0), 1: (200, 40, 40, 255), 2: (40, 200, 40, 255)}
    return np.array([[cols[c] for c in row] for row in cells], dtype=np.uint8)


def test_one_cell_detail_is_fine():
    img = sheet([[0, 1, 2, 0], [0, 1, 1, 0]])
    assert cpa.min_run(img, 1) == 1
    assert cpa.min_run(img, 0) == 1


def test_scaled_up_drawing_is_coarse():
    small = sheet([[0, 1, 2], [1, 2, 1]])
    big = small.repeat(2, axis=0).repeat(2, axis=1)
    assert cpa.min_run(big, 1) == 2
    assert cpa.min_run(big, 0) == 2


def test_see_through_is_not_a_run():
    img = sheet([[0, 0, 0, 0], [0, 1, 1, 0]])
    assert cpa.min_run(img, 1) == 2
    assert cpa.min_run(sheet([[0, 0]]), 1) == 0
