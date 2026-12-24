"""advkit.adventure.password_from_route: a password's state is the one the route reaches, replayed in the engine."""
import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from advkit.adventure import ADD, F, SCORE, SF, SS, HIDE, I, password_from_route  # noqa: E402


def scn():
    def o(id, interactions, **kw):
        return {"id": id, "name": id, "description": "", "position": {"x": 0, "y": 0},
                "size": {"width": 10, "height": 10}, "visual": {"color": "", "label": ""},
                "initial_state": "shut", "initially_visible": True, "interactions": interactions, **kw}
    return {
        "schema_version": "1.0", "metadata": {"id": "pw", "title": "PW"},
        "setting": {"initial_view": "room"}, "flags": {}, "phases": [{"id": "p"}],
        "items": [{"id": "key", "name": "Key"}],
        "views": [{"id": "room", "name": "Room", "background_key": "room", "objects": ["box", "glint"]}],
        "objects": [o("box", [I("hand", [SS("box", "open"), ADD("key"), HIDE("glint"), SCORE("box", 2),
                                         SCORE("giggle", 1, bonus=True), SF("opened")], [{"type": "object_state", "object": "box", "state": "shut"}])]),
                    o("glint", [])],
    }


@unittest.skipUnless(shutil.which("node"), "needs node")
class PasswordFromRoute(unittest.TestCase):
    def test_state_from_route(self):
        p = password_from_route(scn(), [{"do": "interact", "obj": "box", "verb": "hand"}], "box", "Box open", "BOXED",
                                reveal_when=[F("opened")])
        eff = p["effects"]
        self.assertIn({"type": "set_flag", "flag": "opened", "value": "true"}, eff)
        self.assertIn({"type": "set_state", "object": "box", "state": "open"}, eff)
        self.assertIn({"type": "hide_object", "object": "glint"}, eff)
        self.assertIn({"type": "add_score", "id": "box", "points": 2}, eff)
        self.assertIn({"type": "add_score", "id": "giggle", "points": 1, "bonus": True}, eff)
        self.assertIn({"type": "add_item", "item": "key"}, eff)
        self.assertEqual(eff[-1], {"type": "set_view", "view": "room"})
        self.assertEqual(p["reveal_when"], [F("opened")])

    def test_seen_views_from_route(self):
        a = scn()
        a["views"].append({"id": "hall", "name": "Hall", "background_key": "hall", "objects": ["back"]})
        a["views"][0]["objects"].append("door")
        o = a["objects"][0]
        a["objects"] += [dict(o, id="door", interactions=[I("move", [{"type": "set_view", "view": "hall"}])]),
                         dict(o, id="back", interactions=[I("move", [{"type": "set_view", "view": "room"}])])]
        route = [{"do": "interact", "obj": "door", "verb": "move"}, {"do": "interact", "obj": "back", "verb": "move"}]
        p = password_from_route(a, route, "back", "Back", "BACKED", seen=True)
        self.assertEqual(p["seen_views"], ["hall"])          # the room it ends in is not listed
        self.assertNotIn("seen_views", password_from_route(a, route, "back", "Back", "BACKED"))

    def test_route_a_player_cannot_take_fails(self):
        with self.assertRaises(AssertionError):
            password_from_route(scn(), [{"do": "interact", "obj": "nothing", "verb": "hand"}], "x", "X", "XXXX")

    def test_reveal_must_hold_where_it_starts(self):
        with self.assertRaises(AssertionError):
            password_from_route(scn(), [{"do": "interact", "obj": "box", "verb": "hand"}], "x", "X", "XXXX",
                                reveal_when=[F("never")])


if __name__ == "__main__":
    unittest.main()
