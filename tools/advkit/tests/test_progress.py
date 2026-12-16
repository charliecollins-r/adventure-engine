"""advkit.progress: the progress dashboard's status file, counted from the scenario and the agent's notes."""
import unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import progress


def scenario():
    say = lambda text, voice=None: {"type": "message", "text": text, **({"voice": voice} if voice else {})}
    return {
        "metadata": {"title": "Test Game"},
        "setting": {"initial_view": "hall", "max_score": 5},
        "items": [{"id": "key"}],
        "views": [
            {"id": "yard", "name": "Yard", "hints": [{"text": "Try the gate.", "nudge": "Hm, that gate."}]},
            {"id": "hall", "name": "Hall"},
            {"id": "desk", "name": "Desk", "back_label": "Back"},
        ],
        "objects": [{"id": "gate", "interactions": [
            {"verb": "look", "then": [say("A gate.", "gate_look")]},
            {"verb": "hand", "then": [say("It opens!"), {"type": "add_score", "points": 5}]},
            {"verb": "talk", "then": [say("Hello, {object}.")]},       # templated: never recorded
            {"verb": "move", "then": [say("A gate.")]},                 # the same words, voiced elsewhere
        ]}],
    }


class Progress(unittest.TestCase):
    def test_lines_once_each_and_templates_left_out(self):
        ls = progress.lines(scenario())
        self.assertEqual(ls, {"A gate.": True, "It opens!": False, "Try the gate.": False, "Hm, that gate.": False})

    def test_finish_splits_payoff_hints_and_the_rest(self):
        parts = {p["part"]: p for p in progress.finish(scenario(), credits_per_char=1)}
        pay = parts["Payoff lines (scores, deaths, the win)"]
        self.assertEqual((pay["lines"], pay["chars"]), (1, len("It opens!")))
        self.assertEqual(parts["Hints and nudges"]["lines"], 2)
        self.assertEqual(parts["Every other line"]["lines"], 0)
        self.assertEqual(sum(p["lines"] for p in parts.values()), 3)

    def test_rooms_leave_out_closeups_and_mark_the_start(self):
        rs = progress.rooms(scenario(), {"yard": "/_blob/1"})
        self.assertEqual([(r["id"], r["image"], r["start"]) for r in rs], [("yard", "/_blob/1", False), ("hall", None, True)])

    def test_status_from_notes(self):
        notes = {"phase": "Panel round 1", "steps": [{"name": "Design", "state": "done"}, {"name": "Art", "state": "doing"}],
                 "checks": {"validator": "0 errors", "proof": None}, "issues": ["one"],
                 "spend": {"gemini_usd": 1.5, "gemini_cap_usd": 5}}
        s = progress.status(scenario(), notes, now="2026-12-16T00:00:00+00:00")
        self.assertEqual(s["title"], "Test Game")
        self.assertEqual((s["now"]["done"], s["now"]["total"], s["now"]["phase"]), (1, 2, "Panel round 1"))
        m = {x["metric"]: x for x in s["metrics"]}
        self.assertEqual((m["Voiced lines"]["value"], m["Voiced lines"]["cap"]), (1, 4))
        self.assertEqual((m["Picture spend"]["value"], m["Picture spend"]["cap"]), (1.5, 5))
        self.assertEqual((m["Rooms"]["value"], m["Points"]["value"], m["Items"]["value"]), (2, 5, 1))
        self.assertEqual(s["checks"][1], {"check": "proof", "result": "not run yet"})
        self.assertEqual(s["issues"], [{"issue": "one"}])


if __name__ == "__main__":
    unittest.main()
