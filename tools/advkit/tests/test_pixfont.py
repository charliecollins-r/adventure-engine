import numpy as np
from PIL import Image, ImageDraw

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import pixfont as F


def ink(im):
    return np.asarray(im.convert('L')) < 128


def test_every_glyph_has_rows_of_one_width():
    for ch in F._RAW:
        rows = F._rows(ch)
        assert len(rows) == F.CAP + F.DESC
        assert len({len(r) for r in rows}) == 1, ch


def test_size_and_spacing():
    assert F.size('I') == (3, 7)
    assert F.size('II') == (7, 7)            # one font pixel between letters
    assert F.size('I I') == (11, 7)          # a space is three, with its gaps
    assert F.size('A', scale=3) == (12, 21)


def test_draw_is_whole_pixels_in_two_colours():
    im = Image.new('RGB', (60, 20), (255, 255, 255))
    F.draw(im, (2, 2), 'Ag', fill=(0, 0, 0), scale=2)
    colours = {c for _, c in im.getcolors()}
    assert colours == {(0, 0, 0), (255, 255, 255)}
    m = ink(im)
    assert m[2:4, 4:8].all()                 # the A's top bar, two game pixels per font pixel
    assert m[2 + 7 * 2:, :].any()            # the g hangs under the baseline


def test_anchors_and_draw_object():
    im = Image.new('RGB', (40, 20), (255, 255, 255))
    box = F.draw(ImageDraw.Draw(im), (20, 10), 'HI', fill=(0, 0, 0), anchor='mm')
    w, h = F.size('HI')
    assert box == (20 - w // 2, 10 - h // 2, 20 - w // 2 + w, 10 - h // 2 + h)
    ys, xs = np.nonzero(ink(im))
    assert xs.min() == box[0] and ys.min() == box[1]


def test_unknown_character_is_a_box_and_scale_must_be_whole():
    im = Image.new('RGB', (10, 10), (255, 255, 255))
    F.draw(im, (0, 0), '\u2603', fill=(0, 0, 0))
    assert ink(im).sum() > 0
    try:
        F.draw(im, (0, 0), 'A', scale=1.5)
    except ValueError:
        return
    raise AssertionError('a fractional scale is refused')
