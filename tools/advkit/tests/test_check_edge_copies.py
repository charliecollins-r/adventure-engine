"""check-edge-copies.py: rooms that share a copied edge strip fail; exemptions, close-ups and shared pictures don't."""
import importlib.util
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cec", os.path.join(HERE, "..", "..", "check-edge-copies.py"))
cec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cec)


def picture(path, seed, right=None):
    """A 480x270 picture of random colour blocks; `right` (an array) pasted over its right third."""
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 256, (270, 480, 3), dtype=np.uint8)
    if right is not None:
        img[:, 336:] = right
    Image.fromarray(img).save(path)


def adventure(tmp, views, lint=None):
    path = os.path.join(tmp, 'adventure.json')
    meta = {'lint': {'edge_copies': lint}} if lint else {}
    json.dump({'metadata': meta, 'views': views}, open(path, 'w'))
    return path


def test_copied_right_edge_fails_and_exemption_passes(tmp_path):
    t = str(tmp_path)
    strip = np.random.default_rng(9).integers(0, 256, (270, 144, 3), dtype=np.uint8)
    picture(os.path.join(t, 'a.png'), 1, strip)
    picture(os.path.join(t, 'b.png'), 2, strip)
    picture(os.path.join(t, 'c.png'), 3)
    views = [{'id': 'a', 'background_file': 'a.png'}, {'id': 'b', 'background_file': 'b.png'},
             {'id': 'c', 'background_file': 'c.png'}]
    failures, accepted, stale, pairs = cec.check(adventure(t, views))
    assert [(k, s) for k, s, _ in failures] == [('a|b', 'right')]
    assert failures[0][2] > 90
    assert len(pairs) == 6                        # three pairs, two sides each
    assert cec.main([adventure(t, views)]) == 1
    failures, accepted, stale, _ = cec.check(adventure(t, views, {'b|a': 'one room seen twice'}))
    assert not failures and [k for k, _, _ in accepted] == ['a|b'] and not stale
    assert cec.main([adventure(t, views, {'b|a': 'one room seen twice'})]) == 0


def test_closeups_shared_pictures_and_stale_exemptions(tmp_path):
    t = str(tmp_path)
    picture(os.path.join(t, 'a.png'), 1)
    picture(os.path.join(t, 'b.png'), 2)
    views = [{'id': 'a', 'background_file': 'a.png'},
             {'id': 'a_night', 'background_file': 'a.png'},          # the same picture: compared once
             {'id': 'zoom', 'background_file': 'a.png', 'back_label': 'Back'},
             {'id': 'b', 'background_file': 'b.png'}]
    failures, accepted, stale, pairs = cec.check(adventure(t, views, {'a|b': 'was copied'}))
    assert not failures and not accepted
    assert stale == ['a|b']
    assert len(pairs) == 2


def test_shared_dark_fill_is_not_a_copy():
    dark = np.full((135, 240, 3), 30, dtype=np.int16)          # the same near-black backdrop in both rooms
    assert cec.shared(dark, dark) == {'left': 0.0, 'right': 0.0}
    assert cec.shared(dark, dark, dark=0) == {'left': 100.0, 'right': 100.0}
    leaf = dark.copy()
    leaf[:, :72] = (40, 140, 60)                                 # a bright copied leaf down the left edge
    assert cec.shared(leaf, leaf)['left'] == 100.0
