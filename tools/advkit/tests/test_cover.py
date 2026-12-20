"""advkit.cover: rooms drawn as the player sees them (sprites in, at their in-game place, size and layer), the
state a cover is drawn in, and the seamless hover loop."""
import os
import tempfile
import unittest
import numpy as np
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import cover


def solid_sheet(path, colours, fw=20, fh=40):
    sheet = Image.new("RGBA", (fw * len(colours), fh), (0, 0, 0, 0))
    for i, c in enumerate(colours):
        sheet.paste(c + (255,), (i * fw, 0, (i + 1) * fw, fh))
    sheet.save(path)


def adventure(d, pixel=False, walk=True):
    Image.new("RGB", (1920, 1080), (40, 40, 40)).save(os.path.join(d, "room.png"))
    solid_sheet(os.path.join(d, "red.png"), [(255, 0, 0), (0, 255, 0)])     # a 2-frame prop: red, then green
    solid_sheet(os.path.join(d, "blue.png"), [(0, 0, 255)])
    solid_sheet(os.path.join(d, "hero.png"), [(255, 255, 0)], fw=50, fh=100)
    view = {"id": "room", "background_file": "room.png", "objects": ["prop", "hidden", "front", "picked"],
            "character": {"x": 300, "y": 600, "facing": "down", "sprite_set": "idle"}}
    if walk:
        view["walk_area"] = {"floor": [[0, 400], [960, 400], [960, 720], [0, 720]]}
    return {
        "setting": {"pixel_art": {"width": 480, "height": 270}} if pixel else {},
        "flags": {"lid": "shut"},
        "character": {"scale": 1, "frame_width": 50, "frame_height": 100,
                      "sprite_sets": {"idle": {"file": "hero.png", "columns": 1, "directions": ["down"]}}},
        "views": [view],
        "objects": [
            {"id": "prop", "position": {"x": 480, "y": 400}, "initially_visible": True,
             "sprite": {"file": "red.png", "frame_width": 20, "frame_height": 40, "columns": 2, "rows": 1, "frame_rate": 2, "scale": 2,
                        "frame_when": [{"when": [{"type": "flag_is", "flag": "lid", "value": "open"}], "frame": 1}]}},
            {"id": "hidden", "position": {"x": 100, "y": 400}, "initially_visible": False,
             "sprite": {"file": "blue.png", "frame_width": 20, "frame_height": 40, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 1}},
            # drawn over the prop although its base is higher up the screen
            {"id": "front", "layer": "front", "position": {"x": 480, "y": 380}, "initially_visible": True,
             "sprite": {"file": "blue.png", "frame_width": 20, "frame_height": 40, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 1}},
            {"id": "picked", "position": {"x": 800, "y": 400}, "initially_visible": True,
             "sprite": {"file": "blue.png", "frame_width": 20, "frame_height": 40, "columns": 1, "rows": 1, "frame_rate": 0, "scale": 1}},
        ],
    }


def box(img, rgb):
    a = np.asarray(img).astype(int)
    m = (np.abs(a - np.array(rgb)).sum(axis=2) < 30)
    ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None


class RoomAsPlayed(unittest.TestCase):
    def test_sprites_at_their_in_game_place_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            img = cover.room_as_played(adventure(d), "room", root=d, zoom=2)
            self.assertEqual(img.size, (1920, 1080))
            # prop: 20x40 x scale 2 = 40x80 picture px = 80x160 at zoom 2, feet (bottom centre) at (480, 400*0.75)
            x0, y0, x1, y1 = box(img, (255, 0, 0))
            self.assertEqual((x1 - x0, y1), (80, 600))
            self.assertAlmostEqual((x0 + x1) / 2, 960, delta=1)
            self.assertIsNone(box(img, (0, 255, 0)))                   # frame 0, not frame 1
            # the hidden prop stays out, the visible one is in
            self.assertIsNone(box(img.crop((0, 0, 400, 1080)), (0, 0, 255)))
            self.assertIsNotNone(box(img.crop((1500, 0, 1920, 1080)), (0, 0, 255)))
            # layer "front" is drawn over the prop
            self.assertEqual(tuple(np.asarray(img)[560, 960]), (0, 0, 255))

    def test_state_visibility_frames_and_on_enter(self):
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            img = cover.room_as_played(s, "room", root=d, state={"visible": {"hidden": True, "picked": False}})
            self.assertIsNotNone(box(img.crop((0, 0, 400, 1080)), (0, 0, 255)))
            self.assertIsNone(box(img.crop((1500, 0, 1920, 1080)), (0, 0, 255)))
            # frame_when follows the flags; effects and on_enter change the state the same way
            self.assertIsNotNone(box(cover.room_as_played(s, "room", root=d, state={"flags": {"lid": "open"}}), (0, 255, 0)))
            s["setting"]["dev_skip"] = [{"label": "x", "effects": [{"type": "hide_object", "object": "picked"},
                                                                  {"type": "set_view", "view": "elsewhere"}]}]
            st = cover.play_state(s, "room", {"dev_skip": 0})
            self.assertFalse(st["visible"]["picked"])
            self.assertEqual(st["view"], "room")
            s["views"][0]["on_enter"] = [{"type": "conditional_effect", "when": [{"type": "flag_is", "flag": "lid", "value": "shut"}],
                                          "then": [{"type": "set_flag", "flag": "lid", "value": "open"}]}]
            self.assertEqual(cover.play_state(s, "room")["flags"]["lid"], "open")
            self.assertEqual(cover.play_state(s, "room", on_enter=False)["flags"]["lid"], "shut")
            # an animated sprite shows the frame of its time: 2 frames a second, so frame 1 at 0.6 s
            s["views"][0]["on_enter"] = []
            self.assertIsNotNone(box(cover.room_as_played(s, "room", root=d, t=0.6), (0, 255, 0)))

    def test_hero_sorted_by_his_feet_and_overrides(self):
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            self.assertIsNone(box(cover.room_as_played(s, "room", root=d), (255, 255, 0)))
            img = cover.room_as_played(s, "room", root=d, hero=True)
            x0, y0, x1, y1 = box(img, (255, 255, 0))
            self.assertEqual((x1 - x0, y1 - y0, y1), (100, 200, 900))        # 50x100 at zoom 2, feet at y 600*0.75*2
            img = cover.room_as_played(s, "room", root=d, hero={"at": (480, 420), "scale": 0.5})
            x0, y0, x1, y1 = box(img, (255, 255, 0))
            self.assertEqual((x1 - x0, y1), (50, 630))
            # his feet (420) are below the prop's (400): he is drawn over it
            self.assertEqual(tuple(np.asarray(img)[590, 960]), (255, 255, 0))

    def test_hero_tether_clips_on_at_his_anchor(self):
        """view.character.tether drawn as the game draws it: from its point to the set's `anchor` point on his
        frame (else `attach`), behind him; `tether: False` leaves it out."""
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            s["views"][0]["character"]["tether"] = {"from": [300, 0], "attach": [0.5, 0.55], "anchor": "hose",
                                                    "color": [255, 0, 255], "width": 4, "sag": 0}
            s["character"]["sprite_sets"]["idle"]["anchors"] = {"hose": [[[10, 5]]]}
            img = cover.room_as_played(s, "room", root=d, hero=True)
            x0, y0, x1, y1 = box(img, (255, 0, 255))
            # from the top of the picture straight down to his frame's (10, 5): x 300-25+10 = 285, y 450-100+5 = 355
            self.assertLessEqual(y0, 1)
            self.assertTrue(570 <= (x0 + x1) / 2 <= 600)           # 600 at the top to 570 at his helmet (zoom 2)
            self.assertTrue(700 <= y1 <= 716)                   # stops at the clip point (zoom 2), not past it
            self.assertIsNone(box(cover.room_as_played(s, "room", root=d, hero={"tether": False}), (255, 0, 255)))

    def test_classic_view_and_pixel_grid(self):
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d, pixel=True, walk=False)
            s["objects"][0]["position"]["x"] = 481                          # off the 2-px grid of a 480-wide game
            img = cover.room_as_played(s, "room", root=d, zoom=2)
            x0, _, x1, _ = box(img, (255, 0, 0))
            self.assertEqual(x0 % 4, 0)                                     # snapped to the grid (2 picture px = 4 cover px)
            # no walk area: view order, so "front" still comes after the prop
            self.assertEqual(tuple(np.asarray(img)[560, x0 + 40]), (0, 0, 255))

    def test_view_foreground_over_the_sprites_behind_it(self):
        # the painting (grey) inside the polygon is drawn again over sprites whose feet are above its baseline,
        # as the game draws view.foreground: Blackmarsh's sneeze-guard rail over Shoes behind the counter
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            band = [[400, 320], [560, 320], [560, 360], [400, 360]]          # across the prop (480, 400), cover y 480-540
            px = lambda fg: tuple(np.asarray(cover.room_as_played(dict(s, views=[dict(s["views"][0], foreground=fg)]), "room", root=d))[510, 925])   # the prop, clear of the "front" sprite
            self.assertEqual(px([]), (255, 0, 0))                                          # no foreground: the prop
            self.assertEqual(px([{"polygon": band, "baseline": 450}]), (40, 40, 40))       # the prop stands behind it
            self.assertEqual(px([{"polygon": band, "baseline": 380}]), (255, 0, 0))        # the prop stands in front
            self.assertEqual(px([{"polygon": band}]), (40, 40, 40))                        # no baseline: over everything
            self.assertEqual(px([{"polygon": band, "when": [{"type": "flag_is", "flag": "lid", "value": "open"}]}]), (255, 0, 0))

    def test_css_filter(self):
        px = np.array([[[200, 100, 50]]], dtype=np.uint8)
        self.assertEqual(tuple(cover._css_filter(px, "brightness(0.5)")[0, 0]), (100, 50, 25))
        g = cover._css_filter(px, "grayscale(1)")[0, 0]
        self.assertTrue(abs(int(g[0]) - int(g[1])) <= 1 and abs(int(g[1]) - int(g[2])) <= 1)
        self.assertEqual(tuple(cover._css_filter(px, "none")[0, 0]), (200, 100, 50))


class Loop(unittest.TestCase):
    def test_seamless_loop(self):
        frames = [Image.new("RGB", (4, 4), (i * 10, 0, 0)) for i in range(20)]
        out = [int(np.asarray(f)[0, 0, 0]) for f in cover.loop_frames(frames, fps=10, fade=0.4)]
        self.assertEqual(len(out), 16)
        self.assertEqual(out[0], 40)                                         # starts after the fade
        steps = np.diff(out + [out[0]])                                     # ...and the last frame leads back to it:
        self.assertTrue(all(abs(x) <= 35 for x in steps), steps)           # no jump anywhere, the seam included

    def test_collage_one_panel_is_a_centred_crop(self):
        room = Image.new("RGB", (1920, 1080), (0, 0, 0))
        room.paste((255, 0, 0), (900, 0, 1020, 1080))
        img = cover.collage([(room, 960)], None)
        self.assertEqual(img.size, (1920, 1080))
        self.assertEqual(tuple(np.asarray(img)[540, 960]), (255, 0, 0))
        self.assertEqual(tuple(np.asarray(img)[540, 10]), (0, 0, 0))

    def test_painting_panel_and_its_folder(self):
        # a panel from a painting alone (an opening shot), never from outside the adventure folder
        with tempfile.TemporaryDirectory() as d:
            sea = Image.new("RGB", (1920, 1080), (0, 0, 90))
            sea.paste((255, 220, 0), (500, 100, 540, 900))               # the tower's light
            sea.save(os.path.join(d, "sea.png"))
            import json
            with open(os.path.join(d, "adventure.json"), "w") as f:
                json.dump({"views": []}, f)
            spec = {"still": "c.webp", "layout": "card", "panels": [{"image": "sea.png", "centre": 520}]}
            img = cover.build_cover(spec, d)
            a = np.asarray(img)
            self.assertEqual(img.size, cover.CARD_SIZE)
            self.assertGreater(int(a[400, 343][0]), 200)                 # the light at the card's middle
            with self.assertRaises(ValueError):
                cover.build_cover({**spec, "panels": [{"image": "../x.png", "centre": 0}]}, d)
            # its hover loop films the cinematic scene drawn on that painting, without words, sound, camera or timing
            with open(os.path.join(d, "adventure.json"), "w") as f:
                json.dump({"views": [], "setting": {"intro_scenes": [
                    {"background": "other.png", "lines": [{"text": "x"}]},
                    {"background": "sea.png", "camera": {"seconds": 9}, "lines": [{"text": "The coast."}],
                     "loop": "rain.mp3", "hold": 11, "transition": "dissolve",
                     "effects": [{"type": "particles", "motion": "fall"}]}]}}, f)
            scene = cover.resolved_spec(spec, d)["panels"][0]["scene"]
            self.assertEqual(scene, {"background": "sea.png", "effects": [{"type": "particles", "motion": "fall"}],
                                     "fade_in": 0.05})
            self.assertEqual(cover.film_scene({"views": []}, "sea.png", d), {"background": "sea.png", "fade_in": 0.05})
            with self.assertRaises(ValueError):
                cover.resolved_spec({**spec, "panels": [{"image": "../x.png", "centre": 0}]}, d)

    def test_collage_stack_for_upright_cards(self):
        # three rooms stacked top to bottom, each scaled to the cover's width; a short room is zoomed to fill its band
        rooms = []
        for c in [(255, 0, 0), (0, 255, 0), (0, 0, 255)]:
            r = Image.new("RGB", (1920, 1080), c)
            r.paste((255, 255, 255), (950, 530, 970, 550))               # a white dot at the room's centre
            rooms.append(r)
        img = cover.collage([(rooms[0], 960), (rooms[1], 960, 540), (rooms[2], 960, None, 1.5)], None, layout="stack")
        self.assertEqual(img.size, (1080, 1728))
        a = np.asarray(img)
        self.assertEqual(tuple(a[100, 540]), (255, 0, 0))
        self.assertEqual(tuple(a[870, 100]), (0, 255, 0))
        self.assertEqual(tuple(a[1600, 540]), (0, 0, 255))
        self.assertEqual(tuple(a[864, 540]), (255, 255, 255))           # the middle room's centre at its band's centre
        for y in (5, 1720):                                             # no bare corners anywhere
            for x in (2, 1077):
                self.assertNotEqual(tuple(a[y, x]), (10, 9, 7))
        # a divider leans like the row layout's: lower on the left than on the right
        gold = lambda x: [y for y in range(500, 700) if tuple(a[y, x]) == cover.GOLD]
        self.assertGreater(min(gold(5)), min(gold(1070)))

    def test_collage_stack_pixel_art_refuses_to_blur(self):
        room = Image.new("RGB", (1920, 1080), (9, 9, 9))
        with self.assertRaises(ValueError):                             # 1440 wide: the room 810 tall, its band taller
            cover.collage([(room, 960)] * 3, None, layout="stack", size=(1440, 2304), nearest=True)
        img = cover.collage([(room, 960)] * 3, None, layout="stack", size=(1440, 2100), nearest=True)
        self.assertEqual(img.size, (1440, 2100))

    def test_collage_card_one_room_fading_into_the_dark(self):
        room = Image.new("RGB", (1920, 1080), (200, 0, 0))
        room.paste((0, 200, 0), (1000, 0, 1920, 1080))                 # the right part green
        bg = (12, 9, 6)
        img = cover.collage([(room, 1300)], None, layout="card", bg=bg)
        self.assertEqual(img.size, cover.CARD_SIZE)
        W, H = img.size
        a = np.asarray(img).astype(int)
        # unscaled: x 957..1643 of the room, so the green starts 43 px in; the room keeps its pixels up top
        self.assertEqual(tuple(a[10, 30]), (200, 0, 0))
        self.assertEqual(tuple(a[10, 60]), (0, 200, 0))
        self.assertEqual(tuple(a[H - 1, W // 2]), bg)                   # the card's foot is the dark
        self.assertEqual(tuple(a[1079, 60]), bg)                         # the room's last row has faded out
        self.assertLess(a[1000, 60, 1], 200)                             # fading on the way
        # a centre past the edge stays inside the room
        edge = np.asarray(cover.collage([(room, 1919)], None, layout="card")).astype(int)
        self.assertEqual(tuple(edge[10, W - 1]), (0, 200, 0))
        with self.assertRaises(ValueError):
            cover.collage([(room, 960)] * 2, None, layout="card")

    def test_card_zoomed_on_a_middle(self):
        room = Image.new("RGB", (1920, 1080), (200, 0, 0))
        room.paste((0, 0, 200), (0, 0, 1920, 300))                     # a blue band up top: the subject
        floor = np.asarray(cover.collage([(room, 960, None, 1.5)], None, layout="card")).astype(int)
        self.assertEqual(tuple(floor[10, 300]), (200, 0, 0))            # no middle: the floor kept, the top cropped
        top = np.asarray(cover.collage([(room, 960, 200, 1.5)], None, layout="card", nearest=True)).astype(int)
        self.assertEqual(tuple(top[10, 300]), (0, 0, 200))               # a middle near the top: the band in view
        self.assertEqual(tuple(top[500, 300]), (200, 0, 0))

    def test_card_spec_builds_the_still(self):
        with tempfile.TemporaryDirectory() as d:
            import json
            with open(os.path.join(d, "adventure.json"), "w") as f:
                json.dump(adventure(d), f)
            spec = {"still": "covers/cover.webp", "layout": "card", "panels": [{"view": "room", "centre": 960, "hero": True}]}
            img = cover.build_cover(spec, d)
            self.assertEqual(img.size, cover.CARD_SIZE)
            self.assertTrue(os.path.exists(os.path.join(d, "covers", "cover.webp")))


if __name__ == "__main__":
    unittest.main()


class PickSizeTest(unittest.TestCase):
    """pick_size mirrors the engine's pickSize (client/src/engine/sizes.ts): nearest by ratio, exact in pixel art."""
    SET = {"file": "dot.png", "frame_width": 40, "frame_height": 80, "scale": 2.0,
           "sizes": [{"size": 0.5, "file": "dot_50.png", "frame_width": 20, "frame_height": 40},
                     {"size": 2, "file": "dot_200.png", "frame_width": 80, "frame_height": 160}]}

    def test_nearest_by_ratio(self):
        self.assertEqual(cover.pick_size(self.SET, 0.7, True)["file"], "dot_50.png")   # 0.7 is nearer 0.5 than 1
        self.assertEqual(cover.pick_size(self.SET, 0.72, True)["file"], "dot.png")
        big = cover.pick_size(self.SET, 2.0, True)
        self.assertEqual((big["file"], big["frame_width"], big["frame_height"], big["scale"]), ("dot_200.png", 80, 160, 2.0))

    def test_painted_scales_on_by_what_is_left(self):
        p = cover.pick_size(self.SET, 1.8, False)
        self.assertEqual(p["file"], "dot_200.png")
        self.assertAlmostEqual(p["scale"], 2.0 * 1.8 / 2)

    def test_a_size_without_a_file_scales_the_set(self):
        s = {**self.SET, "sizes": [{"size": 2}]}
        self.assertEqual(cover.pick_size(s, 2, True)["scale"], 4.0)

    def test_room_as_played_draws_the_drawn_size(self):
        with tempfile.TemporaryDirectory() as d:
            sc = adventure(d, pixel=True, walk=False)
            solid_sheet(os.path.join(d, "hero_big.png"), [(0, 255, 255)], fw=100, fh=200)
            sc["character"]["sprite_sets"]["idle"]["sizes"] = [{"size": 2, "file": "hero_big.png", "frame_width": 100, "frame_height": 200}]
            sc["views"][0]["character"]["scale"] = 2
            img = np.asarray(cover.room_as_played(sc, "room", hero=True, root=d, zoom=1))
            cyan = (img[..., 0] < 30) & (img[..., 1] > 220) & (img[..., 2] > 220)
            yellow = (img[..., 0] > 220) & (img[..., 1] > 220) & (img[..., 2] < 30)
            self.assertFalse(yellow.any(), "the size-1 sheet scaled up was drawn instead of the drawn size")
            ys, xs = np.nonzero(cyan)
            # 100x200 sheet px at the set's own scale 1, exactly (not the 50x100 sheet at 2)
            self.assertEqual((xs.max() - xs.min() + 1, ys.max() - ys.min() + 1), (100, 200))
