"""advkit.progress: the progress dashboard's status file, counted from the adventure and the agent's notes."""
import unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import progress


def adventure():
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
        ls = progress.lines(adventure())
        self.assertEqual(ls, {"A gate.": True, "It opens!": False, "Try the gate.": False, "Hm, that gate.": False})

    def test_finish_splits_payoff_hints_and_the_rest(self):
        parts = {p["part"]: p for p in progress.finish(adventure(), credits_per_char=1)}
        pay = parts["Payoff lines (scores, deaths, the win)"]
        self.assertEqual((pay["lines"], pay["chars"]), (1, len("It opens!")))
        self.assertEqual(parts["Hints and nudges"]["lines"], 2)
        self.assertEqual(parts["Every other line"]["lines"], 0)
        self.assertEqual(sum(p["lines"] for p in parts.values()), 3)

    def test_rooms_leave_out_closeups_and_mark_the_start(self):
        rs = progress.rooms(adventure(), {"yard": "/_blob/1"})
        self.assertEqual([(r["id"], r["image"], r["start"]) for r in rs], [("yard", "/_blob/1", False), ("hall", None, True)])

    def test_status_from_notes(self):
        notes = {"phase": "Panel round 1", "steps": [{"name": "Design", "state": "done"}, {"name": "Art", "state": "doing"}],
                 "checks": {"validator": "0 errors", "proof": None}, "issues": ["one"],
                 "spend": {"gemini_usd": 1.5, "gemini_cap_usd": 5}}
        s = progress.status(adventure(), notes, now="2026-12-16T00:00:00+00:00")
        self.assertEqual(s["title"], "Test Game")
        self.assertEqual((s["now"]["done"], s["now"]["total"], s["now"]["phase"]), (1, 2, "Panel round 1"))
        m = {x["metric"]: x for x in s["metrics"]}
        self.assertEqual((m["Voiced lines"]["value"], m["Voiced lines"]["cap"]), (1, 4))
        self.assertEqual((m["Picture spend"]["value"], m["Picture spend"]["cap"]), (1.5, 5))
        self.assertEqual((m["Rooms"]["value"], m["Points"]["value"], m["Items"]["value"]), (2, 5, 1))
        self.assertEqual(s["checks"][1], {"check": "proof", "result": "not run yet"})
        self.assertEqual(s["issues"], [{"issue": "one"}])

    def test_old_notes_keep_working(self):
        s = progress.status(adventure(), {"credits_per_char": 1}, now="x")
        self.assertNotIn("credits_high", s["finish"][0])
        self.assertEqual(s["finish"][0]["credits"], 10)              # 9 characters at 1, rounded to 10
        self.assertEqual((s["other_cost"], s["panel_now"], s["panel_latest"], s["panel"]), ([], None, [], []))
        self.assertIn("Payoff first", s["finish_note"])

    def test_voice_rate_extra_rows_and_other_cost(self):
        notes = {"voice_rate": {"likely": 1, "cautious": 3, "note": "measured"},
                 "finish_extra": [{"part": "Re-records", "lines": 2, "chars": 100}, {"part": "Fixed", "credits": 70}],
                 "other_cost": [{"what": "Pictures: two", "count": 2, "usd": 0.13}, {"item": "Music", "count": 1}],
                 "spend_note": "made in the app"}
        s = progress.status(adventure(), notes, now="x")
        rows = {r["part"]: r for r in s["finish"]}
        self.assertEqual((rows["Re-records"]["credits"], rows["Re-records"]["credits_high"]), (100, 300))
        self.assertEqual(rows["Fixed"]["credits"], 70)
        pay = rows["Payoff lines (scores, deaths, the win)"]
        self.assertEqual((pay["credits"], pay["credits_high"]), (10, 30))
        self.assertEqual([x["item"] for x in s["other_cost"]], ["Pictures: two", "Music"])
        self.assertNotIn("what", s["other_cost"][0])
        self.assertEqual(s["issues"][-1], {"issue": "Spend on record: made in the app"})
        self.assertIn("1 credits a character likely, 3 cautious (measured)", s["finish_note"])

    def test_panel_from_reviews(self):
        latest = {"round": 2, "date": "2026-12-17", "status": "red",
                  "personas": [{"persona": "critic", "score": 8, "ready": True}, {"persona": "ai_skeptic", "score": 7}]}
        rounds = {1: {"average": 6.5}, 2: {"average": 9.9}, 3: {"personas": []}}
        s = progress.status(adventure(), {}, now="x", latest=latest, rounds=rounds)
        self.assertEqual(s["panel_now"], {"round": 2, "date": "2026-12-17", "status": "red", "average": 7.5,
                                          "ready": 1, "personas": 2})
        self.assertEqual(s["panel_latest"][1], {"persona": "AI skeptic", "score": 7, "ready": False})
        self.assertEqual(s["panel"], [{"round": 1, "average": 6.5}, {"round": 2, "average": 7.5}])
        self.assertEqual(progress.status(adventure(), {"panel": [{"round": 9, "average": 1}]}, now="x",
                                         latest=latest, rounds=rounds)["panel"], [{"round": 9, "average": 1}])

    def test_route_batch_in_the_note(self):
        route = [{"text": "It opens!"}, {"text": "It opens!"}, {"text": "A gate.", "voice": "v.mp3"}, {"text": "Hi {item}"}]
        s = progress.status(adventure(), {"credits_per_char": 2}, now="x", route_lines=route)
        self.assertIn("Route only (the silent lines on the winning path): 1 lines, ~20 credits.", s["finish_note"])


if __name__ == "__main__":
    unittest.main()
