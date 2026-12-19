"""check_painted_hotspots: every thing a painting shows has an object in its view."""
import unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit.adventure import obj, I, M, check_painted_hotspots


def attic():
    return {
        "views": [{"id": "attic", "objects": ["old_lantern", "toy_chest", "boat"]}, {"id": "hall", "objects": ["teddy"]}],
        "objects": [obj("old_lantern", "Lantern", "", 10, 10, 40, 40, [I("look", M("A lantern."))]),
                    obj("toy_chest", "Grandpa's Toy Chest", "", 100, 100, 200, 120, [I("look", M("A chest."))]),
                    obj("boat", "Toy Boat", "", 300, 300, 40, 30, [I("look", M("A boat."))]),
                    obj("teddy", "Teddy Bear", "", 0, 0, 50, 50, [I("look", M("A bear."))])],
    }


class PaintedHotspots(unittest.TestCase):
    def test_every_thing_found_by_id_name_or_word(self):
        got = check_painted_hotspots(["lantern", "the toy chest", "Toy_Boat", ("round window", "chest")], attic(), "attic")
        self.assertEqual(got, {"lantern": "old_lantern", "the toy chest": "toy_chest", "Toy_Boat": "boat",
                               "round window": "toy_chest"})

    def test_missing_thing_fails_and_names_it(self):
        with self.assertRaises(AssertionError) as cm:
            check_painted_hotspots(["lantern", "teddy bear", ("round window", "porthole")], attic(), "attic")
        msg = str(cm.exception)
        self.assertIn("teddy bear", msg)          # in another view only: not this one
        self.assertIn("round window / porthole", msg)
        self.assertNotIn("lantern", msg)

    def test_partial_word_is_not_a_match(self):
        with self.assertRaises(AssertionError):
            check_painted_hotspots(["lant"], attic(), "attic")

    def test_unknown_view(self):
        with self.assertRaises(AssertionError):
            check_painted_hotspots(["lantern"], attic(), "cellar")


if __name__ == "__main__":
    unittest.main()
