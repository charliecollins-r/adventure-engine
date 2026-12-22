import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import soundgen


class SoundGen(unittest.TestCase):
    def test_body_and_bounds(self):
        b = soundgen.request_body({"name": "x", "seconds": 1.2, "prompt": "a creak"})
        self.assertEqual(b, {"text": "a creak", "duration_seconds": 1.2, "prompt_influence": 0.5})
        with self.assertRaises(ValueError):
            soundgen.request_body({"name": "x", "seconds": 0.2, "prompt": "p"})

    def test_loop_asks_for_a_seamless_take(self):
        b = soundgen.request_body({"name": "bed", "seconds": 20, "prompt": "a jungle", "loop": True})
        self.assertTrue(b["loop"])
        self.assertNotIn("loop", soundgen.request_body({"name": "x", "seconds": 1, "prompt": "p"}))

    def test_missing_skips_takes_unless_redo(self):
        spec = {"sounds": [{"name": "a", "seconds": 1, "prompt": "p"}, {"name": "b", "seconds": 1, "prompt": "p"}]}
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "a.mp3"), "w").close()
            self.assertEqual([s["name"] for s in soundgen.missing(spec, d)], ["b"])
            self.assertEqual([s["name"] for s in soundgen.missing(spec, d, ["a"], redo=True)], ["a"])

    def test_spent_sums_the_log(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "credits.log"), "w") as f:
                f.write("t\ta\t1 s\t11\nt\tb\t2 s\t24\nt\tc\t1 s\t?\n")
            self.assertEqual(soundgen.spent(d), 35)


if __name__ == "__main__":
    unittest.main()
