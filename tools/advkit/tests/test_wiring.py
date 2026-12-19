"""advkit.wiring: each death's own sound and footsteps by floor, declared by the generator."""
import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import wiring


def die(title):
    return {"type": "game_over", "result": "lose", "title": title, "reason": "..."}


class Deaths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "audio", "deaths"))
        for f in ("gas.mp3", "caught_curator.mp3"):
            open(os.path.join(self.tmp.name, "audio", "deaths", f), "wb").close()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_recorded_clips(self):
        rules = {"Gassed": "gas.mp3", "Purged": "purged.mp3"}
        self.assertEqual(wiring.death_sound("Gassed", rules, root=self.root), "audio/deaths/gas.mp3")
        self.assertIsNone(wiring.death_sound("Purged", rules, root=self.root))      # not recorded yet
        self.assertIsNone(wiring.death_sound("Fell", rules, root=self.root))        # no rule

    def test_with_death_sound_sets_and_drops(self):
        rules = {"Gassed": "gas.mp3", "Purged": "purged.mp3"}
        self.assertEqual(wiring.with_death_sound(die("Gassed"), rules, root=self.root)["sound"], "audio/deaths/gas.mp3")
        stale = dict(die("Purged"), sound="audio/deaths/purged.mp3")
        self.assertNotIn("sound", wiring.with_death_sound(stale, rules, root=self.root))   # back to the generic sting
        win = {"type": "game_over", "result": "win", "title": "Gassed"}
        self.assertNotIn("sound", wiring.with_death_sound(win, rules, root=self.root))

    def test_rules_with_context_over_a_adventure(self):
        rules = [("Caught", lambda ctx: ctx == "event:noise_caught", "caught_curator.mp3"), ("Caught", "gas.mp3")]
        scn = {"views": [], "objects": [{"id": "door", "interactions": [{"then": [die("Caught")]}]}],
               "events": [{"id": "noise_caught", "effects": [die("Caught")]}]}
        wired, generic = wiring.wire_deaths(scn, rules, root=self.root)
        self.assertEqual(scn["events"][0]["effects"][0]["sound"], "audio/deaths/caught_curator.mp3")
        self.assertEqual(scn["objects"][0]["interactions"][0]["then"][0]["sound"], "audio/deaths/gas.mp3")
        self.assertEqual(wired, {"Caught": 2})
        self.assertEqual(generic, set())


class Footsteps(unittest.TestCase):
    def test_step_set(self):
        s = wiring.step_set("audio/steps/soft_{}.mp3", 3, volume=0.4)
        self.assertEqual(s, {"sounds": ["audio/steps/soft_1.mp3", "audio/steps/soft_2.mp3", "audio/steps/soft_3.mp3"],
                             "volume": 0.4})

    def test_set_footsteps_moves_with_the_zone(self):
        soft = wiring.step_set("s{}.mp3", 2)
        metal = {"sounds": ["m.mp3"], "volume": 1}
        scn = {"views": [{"id": "a", "walk_area": {"floor": []}}, {"id": "b", "walk_area": {"footsteps": soft}},
                         {"id": "c", "walk_area": {"footsteps": metal}}, {"id": "d"}]}
        n = wiring.set_footsteps(scn, ["a", "d"], soft)
        self.assertEqual(n, 1)                                          # d has no floor
        self.assertEqual(scn["views"][0]["walk_area"]["footsteps"], soft)
        self.assertNotIn("footsteps", scn["views"][1]["walk_area"])     # left the zone: the set comes off
        self.assertEqual(scn["views"][2]["walk_area"]["footsteps"], metal)   # its own steps stay


if __name__ == "__main__":
    unittest.main()
