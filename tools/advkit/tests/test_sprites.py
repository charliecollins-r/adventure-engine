"""Synthetic sheets (NumPy-drawn figures on #0000FF) through the sprite pipeline."""
import os, tempfile, unittest
import numpy as np
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import sprites as S

BLUE = (0, 0, 255)


def canvas(h, w):
    a = np.zeros((h, w, 3), int)
    a[...] = BLUE
    return a


def figure(a, x, y, w, h, color=(200, 120, 60), head=None):
    """A blocky figure: body box from (x, y) of w x h, with an optional head (hx offset, size) on top."""
    a[y:y + h, x:x + w] = color
    if head:
        hx, hs = head
        a[y - hs:y, x + hx:x + hx + hs] = (230, 190, 160)
    return a


class Keying(unittest.TestCase):
    def test_key_blue(self):
        a = canvas(50, 50)
        figure(a, 10, 10, 20, 30)
        a[5, 5] = (60, 60, 230)          # a bluish-but-not-screen pixel: blue lead 170 > 90, still screen
        a[6, 6] = (100, 100, 180)        # blue clothing: lead 80 < 90, kept
        m = S.key_blue(a)
        self.assertEqual(m.sum(), 20 * 30 + 1)
        self.assertTrue(m[6, 6]); self.assertFalse(m[5, 5]); self.assertFalse(m[0, 0])

    def test_soft_key_and_despill(self):
        a = canvas(10, 10).astype(float)
        a[:, :5] = (200, 100, 50)
        a[:, 5] = (90, 90, 180)          # an edge pixel half into the blue
        rgb, al = S.soft_key(a)
        self.assertEqual(al[0, 0], 1.0)
        self.assertEqual(al[0, 9], 0.0)
        self.assertTrue(0 < al[0, 5] < 1)
        self.assertLessEqual(rgb[0, 5, 2], 90 + 12)   # blue pulled down on the edge

    def test_keyed_file(self):
        a = canvas(20, 20); figure(a, 2, 2, 5, 5)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.png")
            S.save(a.astype(np.uint8), p)
            rgb, m = S.keyed(p)
            self.assertEqual(m.sum(), 25)


class Light(unittest.TestCase):
    def test_room_colour_and_shade_to(self):
        room = np.zeros((72, 96, 3), np.uint8); room[:, 48:] = (100, 50, 100)
        c = S.room_colour(room, (600, 0, 960, 720))
        self.assertEqual(tuple(round(v) for v in c), (100, 50, 100))
        fig = np.full((4, 4, 4), 200, np.uint8); fig[0, 0, 3] = 0
        out = S.shade_to(fig, c, amount=0.2)
        self.assertEqual(tuple(out[1, 1, :3]), (200, 180, 200))   # green pulled 20% toward the half-green shade
        self.assertEqual(out[0, 0, 3], 0)                          # alpha untouched
        self.assertEqual(int(S.shade_to(fig, c, amount=0, darken=0.1)[1, 1, 0]), 180)


class Splitting(unittest.TestCase):
    def test_components_reading_order_and_specks(self):
        a = canvas(200, 300)
        figure(a, 200, 20, 30, 60)       # top row, right
        figure(a, 20, 30, 30, 60)        # top row, left
        figure(a, 100, 130, 30, 60)      # second row
        a[5, 5] = (255, 255, 255)        # a speck
        fs = S.frames(a, S.key_blue(a), min_px=100, row_height=100)
        self.assertEqual(len(fs), 3)
        self.assertEqual([f.shape[:2] for f in fs], [(60, 30)] * 3)
        comps = S.components(S.key_blue(a), 100, row_height=100)
        self.assertEqual([sl[1].start for sl, _ in comps], [20, 200, 100])

    def test_split_touching(self):
        a = canvas(100, 200)
        figure(a, 10, 20, 80, 70)
        figure(a, 110, 20, 80, 70)
        a[50:52, 90:110] = (200, 120, 60)      # hands nearly meeting: a thin bridge joins them
        m = S.key_blue(a)
        self.assertEqual(len(S.components(m, 100)), 1)
        fs = S.frames(a, m, min_px=100, count=2)
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(70 <= f.shape[1] <= 100 for f in fs))

    def test_group_keeps_loose_bits(self):
        a = canvas(100, 200)
        figure(a, 20, 30, 30, 60)
        a[10:20, 55:65] = (240, 240, 240)       # a smoke puff beside his head
        figure(a, 140, 30, 30, 60)
        m = S.key_blue(a)
        self.assertEqual(len(S.components(m, 50)), 3)
        comps = S.components(m, 50, group=8)
        self.assertEqual(len(comps), 2)
        self.assertEqual(comps[0][1].sum(), 30 * 60 + 100)

    def test_fill_holes(self):
        a = canvas(60, 60)
        figure(a, 10, 10, 40, 40)
        a[25:35, 25:35] = BLUE                  # blue between arm and body
        m = S.key_blue(a)
        self.assertEqual(S.frames(a, m, 10)[0][..., 3].astype(bool).sum(), 1600 - 100)
        self.assertEqual(S.frames(a, m, 10, fill_holes=True)[0][..., 3].astype(bool).sum(), 1600)

    def test_drop_ground_line_only_at_bottom(self):
        a = canvas(100, 100)
        a[40:42, :] = (90, 90, 90)              # a fence bar behind him, full width, high up
        figure(a, 40, 20, 20, 70)
        a[92:95, :] = (60, 50, 40)              # the ground line Gemini drew
        m = S.drop_ground_line(S.key_blue(a), bottom_rows=12)
        self.assertFalse(m[92:95].any())
        self.assertTrue(m[40:42].all())         # the bar (and the figure through it) survives

    def test_strip_thin_removes_wires(self):
        a = canvas(120, 120)
        for k in range(0, 120, 10):             # a mesh of 2-px wires
            a[k:k + 2, :] = (150, 150, 150); a[:, k:k + 2] = (150, 150, 150)
        figure(a, 40, 40, 30, 25, color=(220, 60, 60))   # the sock on the mesh
        m = S.strip_thin(S.key_blue(a), iterations=3, regrow=1)
        ys, xs = np.nonzero(m)
        self.assertTrue(ys.min() >= 38 and ys.max() <= 66 and xs.min() >= 38 and xs.max() <= 74)   # wires touching his edge come along; the mesh doesn't
        self.assertTrue(m[45:60, 45:65].all())


class Shrinking(unittest.TestCase):
    def test_dithered_art_keeps_its_colour(self):
        # steam: a checkerboard of light pixels on the blue screen
        a = canvas(40, 40)
        yy, xx = np.mgrid[0:40, 0:40]
        a[(yy + xx) % 2 == 0] = (220, 230, 230)
        rgb = a.astype(np.uint8)
        img = np.dstack([rgb, S.key_blue(a) * 255]).astype(np.uint8)
        out = S.shrink(img, 0.25)
        self.assertEqual(out.shape, (10, 10, 4))
        self.assertTrue((out[..., 3] == 255).all())         # half covered -> opaque
        self.assertTrue((np.abs(out[..., :3].astype(int) - (220, 230, 230)) <= 1).all())
        # a plain resize would have averaged the blue in
        naive = np.asarray(__import__("PIL.Image", fromlist=["Image"]).fromarray(rgb).resize((10, 10), 4))
        self.assertGreater(int(naive[..., 2].mean()), 235)

    def test_coverage_and_fringe(self):
        img = np.zeros((10, 10, 4), np.uint8)
        img[:, :5] = (200, 100, 50, 255)
        out = S.shrink(img, 0.5)
        self.assertEqual(out[0, :, 3].tolist(), [255, 255, 255, 0, 0])   # the middle pixel is half covered: opaque
        self.assertEqual(S.shrink(img, 0.5, coverage=0.6)[0, :, 3].tolist(), [255, 255, 0, 0, 0])
        blue = np.zeros((4, 4, 4), np.uint8); blue[...] = (40, 40, 200, 255)
        self.assertEqual(tuple(S.shrink(blue, 0.5)[0, 0, :3]), (60, 60, 66))
        self.assertEqual(tuple(S.shrink(blue, 0.5, fringe=None)[0, 0, :3]), (40, 40, 200))

    def test_scale_to(self):
        fs = [np.full((h, 20, 4), 255, np.uint8) for h in (100, 200, 200)]
        self.assertEqual([f.shape[0] for f in S.scale_to(fs, 50)], [25, 50, 50])
        self.assertEqual([f.shape[0] for f in S.scale_to(fs, 50, measure="max")], [25, 50, 50])
        self.assertEqual(S.scale_to(fs, 10, measure="w")[0].shape[1], 10)


def rgba_fig(w, h, head_off, hs=6, total_w=None):
    """An RGBA figure: body w x h, head of size hs at head_off from the left, total width total_w."""
    W = total_w or w
    f = np.zeros((h + hs, W, 4), np.uint8)
    f[hs:, :w] = (200, 120, 60, 255)
    f[:hs, head_off:head_off + hs] = (230, 190, 160, 255)
    return f


class Aligning(unittest.TestCase):
    def test_head_alignment_keeps_head_still(self):
        # an arm swinging out to the right widens the frame; the head must not move
        a = rgba_fig(10, 30, 2)
        b = rgba_fig(10, 30, 2, total_w=22); b[15:18, 10:22] = (200, 120, 60, 255)
        c = rgba_fig(10, 26, 2)                                  # a shorter frame
        cs, W, H = S.cells([a, b, c], anchor="head")
        heads = [S.head_x(x) for x in cs]
        self.assertEqual(len(set(heads)), 1)
        for x in cs:                                             # feet on the bottom row
            self.assertTrue(x[H - 1, :, 3].any())
            self.assertEqual(x.shape[:2], (H, W))

    def test_pole_and_left_anchor(self):
        f = np.zeros((20, 15, 4), np.uint8)
        f[:5, 0:15] = 255                                         # camera head, wide
        f[5:, 3:6] = 255                                          # pole off-centre
        cell = S.place(f, 30, 25, "pole")
        self.assertAlmostEqual(S.pole_x(cell, 10), 15, delta=0.5)   # the pole, not the head, is centred
        k = S.place(rgba_fig(10, 20, 0), 30, 30, "left", pad=2)
        self.assertEqual(np.nonzero(k[-1, :, 3])[0].min(), 2)

    def test_align_on_points(self):
        a = np.zeros((10, 10, 4), np.uint8); a[3, 7] = 255
        b = np.zeros((20, 5, 4), np.uint8); b[15, 1] = 255
        cs, W, H, (ax, ay) = S.align([a, b], [(7, 3), (1, 15)])
        for c in cs:
            self.assertEqual(c[ay, ax, 3], 255)

    def test_place_at_holds_targets(self):
        fs = [rgba_fig(10, 20, 2), rgba_fig(12, 10, 3)]
        anchors = [S.feet_xy(f) for f in fs]
        sheet, W, H, pos = S.place_at(fs, anchors, [(100, 300), (120, 260)], scale=0.5)
        self.assertEqual(sheet.shape[1], 2 * W)
        # bottom-centre of the box in 960x720 space, the box's left edge on screen
        left = pos[0] - W / 2 * 0.5
        top = pos[1] * 0.75 - H * 0.5
        for i, (f, (ax, ay), (tx, ty)) in enumerate(zip(fs, anchors, [(100, 300), (120, 260)])):
            cell = sheet[:, i * W:(i + 1) * W]
            fx, fy = S.feet_xy(cell)
            self.assertAlmostEqual(left + fx * 0.5, tx, delta=1)
            self.assertAlmostEqual(top + fy * 0.5, ty, delta=1)

    def test_loop_grid_steps(self):
        c = [np.full((4, 3, 4), i, np.uint8) for i in range(3)]
        self.assertEqual(S.loop(c, [0, 0, 2]).shape, (4, 9, 4))
        self.assertEqual(S.grid([c, c]).shape, (8, 9, 4))
        self.assertEqual(len(S.steps(c, 5)), 5)
        self.assertEqual(S.steps(list("abcde"), 6), list("aabcde")[:1] + list("abcde"))


class Colours(unittest.TestCase):
    def test_palette_limits_colours_and_keeps_alpha(self):
        rng = np.random.default_rng(1)
        img = np.zeros((30, 30, 4), np.uint8)
        img[..., :3] = rng.integers(0, 255, (30, 30, 3)); img[5:, :, 3] = 255
        out = S.palette([img], 8)(img)
        self.assertLessEqual(len(np.unique(out[img[..., 3] > 0][:, :3], axis=0)), 8)
        self.assertTrue((out[..., 3] == img[..., 3]).all())

    def test_pixelate_and_grid(self):
        rgb = np.random.default_rng(2).integers(0, 255, (108, 192, 3))
        with self.assertRaises(ValueError):
            S.pixelate(rgb, low=(48, 27), out=(240, 135), colours=6)       # averaging is opt-in
        out = S.pixelate(rgb, low=(48, 27), out=(240, 135), colours=6, allow_average=True)
        self.assertEqual(out.shape, (135, 240, 3))
        self.assertTrue((out[::5, ::5] == out[4::5, 4::5]).all())   # hard 5x pixels
        self.assertLessEqual(len(np.unique(out.reshape(-1, 3), axis=0)), 6)
        self.assertEqual(S.snap_to_grid((12, 3, 21.2, 30)), (10, 0, 25, 30))
        self.assertEqual(S.upscale(np.ones((2, 3, 4)), 5).shape, (10, 15, 4))


class Compositing(unittest.TestCase):
    def test_behind_structure(self):
        bg = np.zeros((20, 20, 3), np.uint8); bg[...] = (10, 200, 10)
        cell = np.zeros((20, 20, 4), np.uint8); cell[5:15, 5:15] = (200, 50, 50, 255)
        rail = np.zeros((20, 20), bool); rail[9:11, :] = True
        out = S.behind(cell, bg, rail, mesh=S.lattice((20, 20), 4))
        self.assertEqual(tuple(out[10, 7, :3]), (10, 200, 10))          # the rail in front of him
        self.assertEqual(out[0, 0, 3], 0)                                # outside him stays transparent
        self.assertEqual(tuple(out[8, 8, :3]), (122, 131, 136))          # chain-link across him ((8+8) % 4 == 0)
        self.assertEqual(tuple(out[6, 7, :3]), (200, 50, 50))

    def test_merge_edit_and_changed_only(self):
        orig = np.zeros((40, 60, 3), np.uint8); orig[...] = 100
        edit = np.zeros((20, 30, 3), np.uint8); edit[...] = 200       # half size, as generators often return
        out = S.merge_edit(orig, edit, (10, 10, 30, 20))
        self.assertTrue((out[10:20, 10:30] > 150).all())
        self.assertTrue((out[:10] == 100).all() and (out[:, 30:] == 100).all())
        e2 = orig.copy(); e2[5:8, 5:8] = 255; e2[30:35, 50:55] = 0
        spr = S.changed_only(orig, e2, ignore=[(45, 25, 60, 40)])
        self.assertEqual(int((spr[..., 3] > 0).sum()), 9)

    def test_align_edit_lines_up_a_shifted_rescaled_edit(self):
        import cv2
        rng = np.random.default_rng(3)
        orig = np.full((240, 320, 3), 90, np.uint8)
        for _ in range(120):                                              # a busy "painting": random boxes to match on
            x, y = int(rng.integers(0, 300)), int(rng.integers(0, 220))
            w, h = int(rng.integers(6, 30)), int(rng.integers(6, 30))
            orig[y:y + h, x:x + w] = rng.integers(0, 255, 3)
        box = (140, 100, 190, 150)
        painted = orig.copy(); painted[box[1]:box[3], box[0]:box[2]] = (250, 20, 200)   # the edit paints the box
        # the generator hands it back 3% bigger and shifted by (6, 4)
        M = np.float32([[1.03, 0, 6], [0, 1.03, 4]])
        edit = cv2.warpAffine(painted, M, (330, 250), borderMode=cv2.BORDER_REPLICATE)
        al = S.align_edit(orig, edit, keep_out=box)
        self.assertEqual(al.shape, orig.shape)
        outside = np.ones(orig.shape[:2], bool); outside[90:160, 130:200] = False
        err = np.abs(al.astype(int) - orig.astype(int)).max(2)[outside]
        self.assertLess(float(np.median(err)), 3)                         # lined up on the unchanged parts
        out = S.merge_edit(orig, edit, box, align=True, feather=3)
        self.assertTrue((np.abs(out[125, 165].astype(int) - (250, 20, 200)) < 30).all())   # the box is the edit's
        self.assertTrue((out[:80] == orig[:80]).all())                    # far outside is the original, untouched
        spr, sbox = S.state_sprite(out, orig, (130, 90, 200, 160), feather=2)
        self.assertEqual(spr.shape[2], 4)
        self.assertTrue(130 <= sbox[0] <= 142 and 188 <= sbox[2] <= 200)  # trimmed to what changed
        self.assertGreater(int(spr[spr.shape[0] // 2, spr.shape[1] // 2, 3]), 200)

    def test_outline_and_mirror(self):
        f = np.zeros((3, 4, 4), np.uint8); f[1, 0] = 255
        self.assertEqual(S.mirror(f)[1, 3, 3], 255)
        o = S.outline(f)
        self.assertEqual(o.shape, (5, 6, 4))
        self.assertEqual(int((o[..., 3] > 0).sum()), 5)    # the pixel and its four neighbours


if __name__ == "__main__":
    unittest.main()


class TalkOverlay(unittest.TestCase):
    """A synthetic base sheet (3 frames, the face moving one column) and its full talk sheet (4 mouth shapes)."""

    def sheets(self, move=True):
        fw, fh, cols, shapes = 40, 60, 3, 4
        base = np.zeros((fh, cols * fw, 4), np.uint8)
        talk = np.zeros((shapes * fh, cols * fw, 4), np.uint8)
        for c in range(cols):
            base[5:55, c * fw + 5:c * fw + 35] = (200, 150, 120, 255)               # the face, shaded left to right
            base[5:55, c * fw + 5:c * fw + 35, 0] = np.arange(30, dtype=np.uint8)[None, :] * 3 + 100
            for r in range(shapes):
                talk[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] = base[:, c * fw:(c + 1) * fw]
                mx = c * fw + 15 + (c if move else 0)                                # the mouth moves right per column
                talk[r * fh + 30:r * fh + 31 + r * 2, mx:mx + 8] = (40, 10, 10, 255) # row r: opened r*2 px
        return base, talk, fw, fh, cols, shapes

    def test_patches_and_anchors(self):
        base, talk, fw, fh, cols, shapes = self.sheets()
        sheet, spec = S.talk_overlay(base, talk, fw, fh, cols, shapes, pad=1)
        self.assertEqual(spec["shapes"], 4)
        self.assertEqual(spec["columns"], 3)                     # the mouth moves, so one patch per column
        self.assertEqual(len(spec["anchor"]), 3)
        pw, ph = spec["frame_width"], spec["frame_height"]
        self.assertEqual(sheet.shape, (4 * ph, 3 * pw, 4))
        self.assertLess(pw * ph, fw * fh / 4)                    # far smaller than a frame
        # putting each patch back over the base reproduces the talk sheet exactly
        for c in range(cols):
            x, y = spec["anchor"][c]
            for r in range(shapes):
                f = base[:, c * fw:(c + 1) * fw].copy()
                f[y:y + ph, x:x + pw] = sheet[r * ph:(r + 1) * ph, c * pw:(c + 1) * pw]
                np.testing.assert_array_equal(f, talk[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw])

    def test_same_patch_everywhere_is_one_column(self):
        base, talk, fw, fh, cols, shapes = self.sheets(move=False)
        sheet, spec = S.talk_overlay(base, talk, fw, fh, cols, shapes)
        self.assertEqual(spec["columns"], 1)
        self.assertEqual(len(spec["anchor"]), 3)                 # still one anchor per base column
        self.assertEqual(sheet.shape[1], spec["frame_width"])

    def test_saves_and_refuses_identical_sheets(self):
        base, talk, fw, fh, cols, shapes = self.sheets()
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "mouth.png")
            _, spec = S.talk_overlay(base, talk, fw, fh, cols, shapes, out=out)
            self.assertEqual(spec["file"], out)
            self.assertTrue(os.path.exists(out))
        same = np.concatenate([base] * shapes, 0)
        with self.assertRaises(ValueError):
            S.talk_overlay(base, same, fw, fh, cols, shapes)


    def test_keep_nose_keeps_the_base_nose(self):
        # the talk drawings repaint the nose (a pale band at rows 20-23) above every open mouth (rows 30+)
        fw, fh, shapes = 40, 60, 4
        base = np.zeros((fh, fw, 4), np.uint8)
        base[5:55, 5:35] = (230, 190, 160, 255)
        base[20:24, 16:24] = (190, 140, 150, 255)                      # the nose
        talk = np.concatenate([base] * shapes, 0).copy()
        for r in range(1, shapes):
            talk[r * fh + 20:r * fh + 23, 17:23] = (240, 200, 175, 255)   # a slimmer, paler nose
            talk[r * fh + 30:r * fh + 33 + r * 2, 12:28] = (60, 20, 20, 255)
        for keep in (0, 6):
            sheet, spec = S.talk_overlay(base, talk, fw, fh, 1, shapes, keep_nose=keep)
            x, y = spec["anchor"][0]
            ph, pw = spec["frame_height"], spec["frame_width"]
            for r in range(1, shapes):
                f = base.copy()
                f[y:y + ph, x:x + pw] = sheet[r * ph:(r + 1) * ph, :pw]
                same_nose = np.array_equal(f[20:24, 16:24], base[20:24, 16:24])
                self.assertEqual(same_nose, bool(keep))
                np.testing.assert_array_equal(f[30:33, 12:28], talk[r * fh + 30:r * fh + 33, 12:28])   # mouth kept

class Decal(unittest.TestCase):
    def test_lies_in_the_floor_quad(self):
        flat = np.zeros((20, 40, 4), np.uint8); flat[...] = (200, 180, 120, 255)
        quad = [(30, 10), (70, 10), (90, 40), (10, 40)]        # far edge 40 px, near edge 80 px
        out, (left, top) = S.decal(flat, quad)
        self.assertEqual((left, top), (10, 10))
        self.assertEqual(out.shape[:2], (30, 80))
        solid = out[..., 3] > 0
        far, near = solid[1].sum(), solid[-2].sum()
        self.assertTrue(abs(far - 40) <= 3 and abs(near - 78) <= 4, (far, near))
        self.assertEqual(set(np.unique(out[..., 3])) - {0, 255}, set())    # nearest: no averaged alpha


def face(h, w, cx, cy, s=1.0, mouth_open=0):
    """A drawn face (RGBA float): skin oval, two eyes, a nose and a mouth that opens by `mouth_open` px."""
    a = np.zeros((h, w, 4)); a[..., 3] = 255; a[..., :3] = (40, 60, 90)
    yy, xx = np.mgrid[0:h, 0:w]
    a[((xx - cx) / (50 * s)) ** 2 + ((yy - cy) / (70 * s)) ** 2 <= 1, :3] = (230, 190, 160)
    for ex in (-18, 18):
        a[((xx - cx - ex * s) / (7 * s)) ** 2 + ((yy - cy + 25 * s) / (5 * s)) ** 2 <= 1, :3] = (30, 20, 20)
    a[(abs(xx - cx) <= 3 * s) & (yy >= cy - 15 * s) & (yy <= cy - 2 * s), :3] = (190, 140, 120)
    a[(abs(xx - cx) <= 12 * s) & (yy >= cy + 18 * s) & (yy <= cy + 20 * s + mouth_open * s), :3] = (120, 30, 40)
    return a


class MouthBlending(unittest.TestCase):
    def setUp(self):
        self.base = face(200, 160, 80, 90)
        # generated talking frames: a slightly bigger head, shifted, each with a different mouth
        self.talk = [face(230, 190, 100, 110, s=1.1, mouth_open=k) for k in (8, 3, 5)]
        self.mouth = (80, 109)

    def test_only_the_mouth_moves(self):
        frames, matches = S.blend_mouths(self.base, self.talk, self.mouth, radius=(20, 12), offset=(0, 0),
                                         box=(40, 50, 120, 85), order=[None, 1, 2, 0])
        self.assertEqual(len(frames), 4)
        np.testing.assert_array_equal(frames[0], self.base)        # None: the base itself
        for v, s in matches:
            self.assertGreater(v, 0.9); self.assertAlmostEqual(s, 1 / 1.1, delta=0.05)
        far = np.ones(self.base.shape[:2], bool); far[85:135, 50:110] = False
        dark = lambda f: (f[100:135, 70:90, 0] < 160).sum()        # open mouth: more dark-red pixels
        self.assertGreater(dark(frames[3]), dark(frames[1]))      # mouth_open 8 > 3
        self.assertGreater(dark(frames[2]), dark(frames[1]))      # 5 > 3
        for f in frames[1:]:
            np.testing.assert_array_equal(f[far], self.base[far])  # the eyes, the outline: untouched

    def test_onto_another_pose_sheet(self):
        frames, _ = S.blend_mouths(self.base, self.talk, self.mouth, radius=(20, 12), offset=(0, 0),
                                   box=(40, 50, 120, 85))
        # a sitting sheet: the same face drawn smaller in 3 columns
        cell = face(160, 130, 60, 70, s=0.9)
        sheet = np.concatenate([cell] * 3, 1)
        rows, score, scale = S.mouths_onto(sheet, 3, self.base, frames[1:], self.mouth, radius=(20, 12),
                                           offset=(0, 0), box=(40, 50, 120, 85))
        self.assertEqual(len(rows), 4)
        self.assertGreater(score, 0.9); self.assertAlmostEqual(scale, 0.9, delta=0.03)
        np.testing.assert_array_equal(rows[0], sheet)
        for c in range(3):                                        # the open mouth lands in every column
            w = 130
            self.assertGreater((rows[1][82:100, c * w + 50:c * w + 70, 0] < 160).sum(),
                               (sheet[82:100, c * w + 50:c * w + 70, 0] < 160).sum())

    def test_face_box_and_mask(self):
        self.assertEqual(S.face_box((150, 150)), (90, 75, 210, 135))
        m = S.mouth_mask((40, 60), (30, 20), (10, 5))
        self.assertEqual(m.shape, (40, 60, 1))
        self.assertEqual(m[20, 30, 0], 1.0); self.assertEqual(m[0, 0, 0], 0.0)


class IdleLife(unittest.TestCase):
    def painting(self):
        p = np.zeros((60, 80, 3), np.uint8); p[...] = (30, 30, 40)
        p[10:20, 10:30] = (200, 160, 60)              # a lamp
        return p

    def test_pulse_starts_seamless_and_breathes(self):
        fr = S.pulse(self.painting(), (5, 5, 35, 25), frames=8, amount=0.2)
        self.assertEqual(len(fr), 8)
        lamp = fr[0][5:15, 5:25]
        self.assertTrue((lamp[..., :3] == (200, 160, 60)).all() and (lamp[..., 3] == 255).all())
        self.assertEqual(fr[0][0, 0, 3], 0)           # the dark wall is left to the painting
        self.assertGreater(fr[2][10, 10, 0], 200); self.assertLess(fr[6][10, 10, 0], 200)
        self.assertEqual(len(np.unique(fr[2][5:15, 5:25, :3].reshape(-1, 3), axis=0)), 1)   # flat stays flat

    def test_flicker_follows_the_pattern(self):
        fr = S.flicker(self.painting(), (5, 5, 35, 25), pattern="maz", amount=1.0)
        self.assertEqual(len(fr), 3)
        self.assertEqual(tuple(fr[0][10, 10, :3]), (200, 160, 60))
        self.assertEqual(tuple(fr[1][10, 10, :3]), (0, 0, 0))
        self.assertEqual(fr[2][10, 10, 0], 255)

    def test_drip_and_motes(self):
        fr = S.drip(40, frames=16)
        self.assertEqual(len(fr), 16); self.assertEqual(fr[0].shape, (40, 9, 4))
        ys = [np.nonzero(f[..., 3])[0].max() for f in fr[9:14]]
        self.assertEqual(ys, sorted(ys))                # falling down
        self.assertTrue(fr[-1][-1, 4, 3])               # the splash on the floor row
        m1, m2 = S.motes((30, 40), seed=3), S.motes((30, 40), seed=3)
        self.assertTrue(all(np.array_equal(a, b) for a, b in zip(m1, m2)))
        self.assertTrue(all(0 < (f[..., 3] > 0).sum() <= 7 for f in m1))

    def test_motes_by_hand(self):
        fr = S.motes((20, 20), frames=8, specks=[(10, 10, 2, 2, 0.0, 0)])
        self.assertEqual(fr[0][..., 3].sum(), 0)        # twinkle offset 0: out on frame 0
        self.assertEqual(tuple(np.argwhere(fr[2][..., 3])[0]), (12, 10))   # a quarter turn: (10, 10 + 2)

    def test_orbit_circles_and_beats(self):
        fr = S.orbit((50, 34), (25, 17), (21, 13), frames=12)
        self.assertEqual(len(fr), 12)
        self.assertTrue(all((f[..., 3] > 0).sum() == 3 for f in fr))         # body and two wings
        xs = [int(np.argwhere(f[..., 3])[:, 1].mean()) for f in fr]
        self.assertGreater(max(xs) - min(xs), 30)                              # goes round
        up = np.argwhere(fr[1][..., 3]); out = np.argwhere(fr[0][..., 3])
        self.assertEqual(len(set(up[:, 0])), 2); self.assertEqual(len(set(out[:, 0])), 1)

    def test_steam_rises_and_thins(self):
        fr = S.steam((60, 100), [(30, 0.0)], frames=10)
        def centre_y(f):
            ys = np.nonzero(f[..., 3])[0]
            return ys.mean() if len(ys) else None
        self.assertGreater(centre_y(fr[0]), centre_y(fr[5]))                 # higher later
        self.assertGreater(fr[0][..., 3].max(), fr[5][..., 3].max())          # and fainter
        self.assertTrue(all(not ((f[:, 1:, 3] > 0) & (f[:, :-1, 3] > 0)).any() for f in fr))   # dithered

    def test_glow_breathes(self):
        fr = S.glow((40, 30), frames=8, colour=(255, 120, 40))
        self.assertGreater(fr[2][..., 3].max(), fr[6][..., 3].max())
        self.assertEqual(fr[0][0, 0, 3], 0)                                   # outside the ellipse

    def test_passing_shadow(self):
        crop = np.full((3, 20, 3), 200, np.uint8)
        lit = np.zeros((3, 20), bool); lit[1] = True
        fr = S.passing_shadow(crop, lit, frames=8, walk=4, half_width=2, gaps=(1,))
        self.assertTrue(all((f[1, :, 0] == 200).all() for f in fr[:4]))      # steady first
        self.assertEqual(fr[0][0, 0, 3], 0)                                   # unlit pixels stay clear
        dark = [np.nonzero(f[1, :, 0] < 200)[0] for f in fr[4:]]
        self.assertTrue(all(len(d) for d in dark))
        self.assertEqual([int(d.mean()) for d in dark], sorted(int(d.mean()) for d in dark))   # left to right
        self.assertEqual(fr[4][1, 2, 0], 70)                                  # 200 * 0.35 at the middle

    def test_idle_loop_names(self):
        self.assertTrue(all(np.array_equal(a, b) for a, b in zip(S.idle_loop("drip", 40), S.drip(40))))
        self.assertIs(S.IDLE_KINDS["moth"], S.orbit)
        with self.assertRaises(ValueError):
            S.idle_loop("fireflies", (10, 10))

    def test_idle_sheet(self):
        fr = S.drip(40, frames=4)
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "drip.png")
            spr, pos = S.idle_sheet(fr, out, (100, 50), (480, 270), frame_rate=8, file="sprites/drip.png",
                                    pass_through=True)
            self.assertEqual(Image.open(out).size, (36, 40))
        self.assertEqual(spr["file"], "sprites/drip.png"); self.assertEqual(spr["scale"], 2.0)
        self.assertEqual((spr["columns"], spr["frame_width"], spr["frame_height"]), (4, 9, 40))
        self.assertTrue(spr["pass_through"])
        self.assertEqual(pos, (209.0, 240.0))           # (100 + 4.5) * 2, (50 + 40) * 720 / 270


class RunSheet(unittest.TestCase):
    """A gallop sheet: three 'animals' on blue, a body box with a head box sticking out front and up, drawn at
    different heights and offsets, as a generated sheet comes back."""

    def sheet(self):
        a = canvas(200, 600)
        for i, (bx, by, bw, bh) in enumerate([(20, 120, 120, 40), (220, 100, 150, 30), (420, 110, 100, 50)]):
            a[by:by + bh, bx:bx + bw] = (90, 60, 40)                       # body
            a[by - 30:by + 10, bx + bw - 10:bx + bw + 30] = (120, 80, 50)  # head, in front and above
        return a.astype(np.uint8)

    def test_nose_aligned_feet_on_one_row_and_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            out, side = os.path.join(d, "run.png"), os.path.join(d, "run.json")
            r = S.run_sheet(self.sheet(), (20, 40), measure="head", order=[1, 0, 2], out=out, sidecar=side, count=3,
                            min_px=500, frame_rate=10)
            self.assertAlmostEqual(r["scale"], 0.5)
            self.assertEqual(r["columns"], 3)
            noses = [S.nose_xy(c) for c in r["cells"]]
            self.assertLessEqual(max(x for x, _ in noses) - min(x for x, _ in noses), 1)   # heads at one x
            self.assertEqual(len({y for _, y in noses}), 1)                                 # feet on one row
            # trimmed: the outermost opaque column sits pad (2) in from each side of the cell
            used = np.nonzero(np.any([c[..., 3].any(0) for c in r["cells"]], axis=0))[0]
            self.assertEqual((used.min(), r["frame_width"] - 1 - used.max()), (2, 2))
            im = Image.open(out)
            self.assertEqual(im.size, (3 * r["frame_width"], r["frame_height"]))
            import json
            meta = json.load(open(side))
            self.assertEqual(list(meta), ["file", "frame_width", "frame_height", "columns", "frame_rate", "order"])
            self.assertEqual((meta["file"], meta["order"], meta["frame_rate"]), ("sprites/run.png", [1, 0, 2], 10))

    def test_count_and_measures(self):
        with self.assertRaises(ValueError):
            S.run_sheet(self.sheet(), (20, 40), count=6, min_px=500)
        r = S.run_sheet(self.sheet(), 0.25, measure="k", min_px=500)
        self.assertEqual(r["order"], [0, 1, 2])
        self.assertAlmostEqual(r["scale"], 0.25)
        # by height: the median figure is 70 px tall (head top to body bottom) -> 35
        r = S.run_sheet(self.sheet(), 35, measure="h", min_px=500, anchor="feet")
        self.assertAlmostEqual(r["scale"], 0.5)
        with self.assertRaises(ValueError):
            S.run_sheet(self.sheet(), 1, measure="width", min_px=500)


class DrawnMouthOverlay(unittest.TestCase):
    """drawn_mouth_overlay: a talking mouth drawn on a pixel-art sheet's own grid from a mouth point per column."""

    def sheet(self):
        skin, shadow, outline = (200, 150, 110), (150, 100, 70), (40, 20, 15)
        a = np.zeros((20, 30, 4), np.uint8)
        for c in range(3):
            f = a[:, c * 10:(c + 1) * 10]
            f[2:12, 1:9] = (*skin, 255)
            f[9, 2:8] = (*shadow, 255)
            f[2, 1:9] = (*outline, 255)
        a[5, 25] = (0, 0, 255, 255)    # column 2 differs, so the patches are one per column
        return a

    def test_shapes_and_grid(self):
        base = self.sheet()
        sheet, spec = S.drawn_mouth_overlay(base, 10, 20, 3, [(4, 7), (4, 7), (5, 7)], width=3, shapes=4)
        self.assertEqual(spec["frame_width"], 3)
        self.assertEqual(spec["frame_height"], 3)
        self.assertEqual(spec["shapes"], 4)
        self.assertEqual(spec["anchor"], [[3, 7], [3, 7], [4, 7]])
        self.assertEqual(sheet.shape, (12, 3 * spec["columns"], 4))
        # row 0 is the base, pixel for pixel
        np.testing.assert_array_equal(sheet[0:3, 0:3], base[7:10, 3:6])
        # the colours come from the sprite itself: the darkest near the mouth is the jaw shadow, the lip is skin
        used = {tuple(p) for p in sheet[..., :3].reshape(-1, 3)}
        own = {tuple(p) for p in base[..., :3].reshape(-1, 3)}
        self.assertTrue(used <= own)
        # one pixel open, then two, then three with the corners kept and a lip in the middle
        self.assertEqual(tuple(sheet[3, 1, :3]), (150, 100, 70))
        self.assertEqual(tuple(sheet[4, 1, :3]), (200, 150, 110))
        self.assertEqual(tuple(sheet[7, 1, :3]), (150, 100, 70))
        self.assertEqual(tuple(sheet[11, 0, :3]), tuple(base[9, 3, :3]))
        self.assertEqual(tuple(sheet[11, 1, :3]), (200, 150, 110))

    def test_small_mouth_with_a_lip(self):
        base = self.sheet()
        dark, lip = (60, 26, 28), (122, 66, 58)
        sheet, spec = S.drawn_mouth_overlay(base, 10, 20, 3, [(4, 7)] * 3, width=2, shapes=3, colours=(dark, lip),
                                            lip_from=2)
        self.assertEqual((spec["frame_width"], spec["frame_height"]), (2, 2))
        # one pixel open: a dark line; two: dark over a lip, the whole width (no corners on a two-pixel mouth)
        self.assertEqual({tuple(p) for p in sheet[2, :, :3]}, {dark})
        self.assertEqual({tuple(p) for p in sheet[4, :, :3]}, {dark})
        self.assertEqual({tuple(p) for p in sheet[5, :, :3]}, {lip})

    def test_same_patch_folds_to_one_column_and_saves(self):
        base = self.sheet()
        base[5, 25] = base[5, 5]
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "m.png")
            sheet, spec = S.drawn_mouth_overlay(base, 10, 20, 3, [(4, 7)] * 3, out=out)
            self.assertEqual(spec["columns"], 1)
            self.assertEqual(spec["file"], out)
            self.assertEqual(Image.open(out).size, (3, 12))

    def test_turned_away_column_keeps_the_base(self):
        base = self.sheet()
        sheet, spec = S.drawn_mouth_overlay(base, 10, 20, 3, [(4, 7), None, (4, 7)], shapes=3)
        self.assertEqual(spec["anchor"][1], [3, 7])
        for r in range(3):
            np.testing.assert_array_equal(sheet[r * 2:(r + 1) * 2, 3:6], base[7:9, 13:16])

    def test_rejects_wrong_counts(self):
        with self.assertRaises(ValueError):
            S.drawn_mouth_overlay(self.sheet(), 10, 20, 3, [(4, 7)])


class HeadFacingTest(unittest.TestCase):
    """head_facing: the face (skin) lies on the side of the hair the figure looks (Follow the Water round 23)."""

    @staticmethod
    def figure(face_right=True):
        a = np.zeros((40, 16, 4), np.uint8)
        a[2:9, 4:12] = (60, 40, 28, 255)                      # hair
        fx = slice(9, 13) if face_right else slice(3, 7)
        a[4:9, fx] = (220, 170, 130, 255)                      # the face, on one side of the hair
        a[9:38, 5:11] = (90, 110, 70, 255)                     # body
        return a

    def test_right_and_left(self):
        self.assertEqual(S.head_facing(self.figure(True)), 'right')
        self.assertEqual(S.head_facing(self.figure(False)), 'left')
        self.assertEqual(S.head_facing(S.mirror(self.figure(True))), 'left')

    def test_unreadable_is_none(self):
        self.assertIsNone(S.head_facing(np.zeros((10, 10, 4), np.uint8)))
        bald = self.figure(True)
        bald[..., :3][(bald[..., 0] == 60)] = (90, 110, 70)    # no hair: can't tell
        self.assertIsNone(S.head_facing(bald))

    def test_check_sheet_facing(self):
        cells = [self.figure(True), self.figure(False)]
        self.assertEqual(S.check_sheet_facing(cells, 'right'), [(1, 'left')])
        self.assertEqual(S.check_sheet_facing(cells[:1], 'right'), [])


def test_no_key_blue_takes_the_darkest_neighbour():
    import numpy as np
    from advkit import sprites as S
    c = np.zeros((3, 3, 4), np.uint8)
    c[..., 3] = 255
    c[..., :3] = (90, 80, 70)
    c[0, 0, :3] = (30, 28, 26)              # the outline: darkest neighbour
    c[1, 1, :3] = (0, 0, 71)                # key blue
    c[2, 2, 3] = 0                          # transparent: never chosen, never changed
    c[2, 2, :3] = (0, 0, 200)
    out = S.no_key_blue(c)
    assert tuple(out[1, 1, :3]) == (30, 28, 26)
    assert tuple(out[2, 2, :3]) == (0, 0, 200) and out[2, 2, 3] == 0
    assert (out[..., 3] == c[..., 3]).all()
    mask = np.ones((3, 3), bool); mask[1, 1] = False
    assert (out[mask] == c[mask]).all()
