"""advkit.adventure.DayLoop and the showcase conventions (LINE, THEN, pocket, the score and view checks)."""
import unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit.adventure import *  # noqa: F401,F403
from advkit.adventure import DayLoop, day_loop


def holds(cond, flags):
    t = cond["type"]
    if t == "flag_is":
        return flags.get(cond["flag"], "false") == cond.get("value", "true")
    if t == "any_of":
        return any(holds(c, flags) for c in cond["conditions"])
    if t == "all_of":
        return all(holds(c, flags) for c in cond["conditions"])
    raise ValueError(t)


def run(effects, flags, log=None):
    """The engine's set_flag and conditional_effect, enough to step the loop; other effects are logged."""
    for e in effects:
        if e["type"] == "set_flag":
            flags[e["flag"]] = e["value"]
        elif e["type"] == "conditional_effect":
            ok = all(holds(c, flags) for c in e["when"])
            run(e["then"] if ok else e.get("else", []), flags, log)
        elif log is not None:
            log.append(e)
    return flags


class Loop(unittest.TestCase):
    def setUp(self):
        self.day = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers", "visits"),
                           daily={"went_out": "false"}, on_enter={"night": [VIEW("cell_night")]},
                           on_wake=[VIEW("cell")], day_labels={"yard": "Yard day", "showers": "Shower day"})

    def test_every_slot_and_day_comes_round_in_one_cycle(self):
        # the soft-lock property: from ANY point of the loop, every (slot, day) gate opens again within one cycle
        n = len(self.day.cycle())
        for start_slot, start_day in self.day.cycle():
            flags = self.day.flags(start_slot, start_day)
            seen = {(start_slot, start_day)}
            for _ in range(n):
                run(self.day.next(), flags)
                seen.add((flags["time"], flags["sched"]))
            self.assertEqual(seen, set(self.day.cycle()), (start_slot, start_day))
            self.assertEqual((flags["time"], flags["sched"]), (start_slot, start_day))   # and back where it began

    def test_gates_open_exactly_on_their_slot_and_day(self):
        gate = self.day.when("morning", ("yard", "visits"))
        opened = [(s, d) for s, d in self.day.cycle() if all(holds(c, self.day.flags(s, d)) for c in gate)]
        self.assertEqual(opened, [("morning", "yard"), ("morning", "visits")])
        with self.assertRaises(ValueError):
            self.day.when("noon")

    def test_sleep_resets_the_day_and_runs_the_morning(self):
        flags = {**self.day.flags("night", "visits"), "went_out": "true"}
        log = []
        run(self.day.sleep(M("Six a.m.")), flags, log)
        self.assertEqual((flags["time"], flags["sched"], flags["went_out"]), ("morning", "yard", "false"))
        self.assertEqual([e["type"] for e in log], ["set_view", "message"])        # on_wake, then the extra line
        log = []
        run(self.day.to("night", SF("x")), flags, log)
        self.assertEqual((flags["time"], flags["x"]), ("night", "true"))
        self.assertEqual(log[0]["view"], "cell_night")

    def test_status_line(self):
        lines = self.day.status_line(extra=[([F("went_out", "false")], "knock to go out")], tomorrow_from="evening",
                                     goals=[([F("plan")], "Find a way out")])
        def shown(flags):
            return next(e["text"] for e in lines if all(holds(c, flags) for c in e["when"]))
        f = self.day.flags()
        self.assertEqual(shown(f), "Morning · Yard day: knock to go out")
        self.assertEqual(shown({**f, "went_out": "true"}), "Morning · Yard day")
        self.assertEqual(shown({**self.day.flags("evening", "yard"), "went_out": "true"}), "Evening · Tomorrow: shower day")
        self.assertEqual(shown({**self.day.flags("night", "visits"), "went_out": "true", "plan": "true"}),
                         "Night · Tomorrow: yard day · Find a way out")
        short = self.day.status_line(tomorrow_from="night", tomorrow_labels={"yard": "yard"})
        self.assertEqual(next(e["text"] for e in short if all(holds(c, self.day.flags("night", "visits"))
                                                               for c in e["when"])), "Night · Tomorrow: yard")

    def test_one_day_schedule_and_bad_names(self):
        d = DayLoop(slots=("day", "night"), schedule=("any",))
        flags = run(d.next(), d.flags("night"))
        self.assertEqual((flags["time"], flags["sched"]), ("day", "any"))
        with self.assertRaises(ValueError):
            DayLoop(slots=("a", "a"))
        with self.assertRaises(ValueError):
            DayLoop(on_enter={"noon": []})


class DayLoopPieces(unittest.TestCase):
    """The parts a generator wires: bunk interactions, room gates, status entries, wake order, day_loop()."""

    def setUp(self):
        self.day = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers"),
                           daily={"went_out": "false"}, day_labels={"yard": "Yard day", "showers": "Shower day"})

    def test_bunk_moves_the_clock_from_every_slot(self):
        staged = []
        inters = self.day.bunk(lines={"night": [M("Lights out.")]}, stage=lambda e: staged.append(1) or [*e, M("z")])
        self.assertEqual([i["verb"] for i in inters], ["hand"] * 3)
        self.assertEqual(len(staged), 3)
        flags = self.day.flags()
        for want in [("evening", "yard"), ("night", "yard"), ("morning", "showers"), ("evening", "showers")]:
            hit = [i for i in inters if all(holds(c, flags) for c in i["when"])]
            self.assertEqual(len(hit), 1)                       # exactly one answers in each slot
            run(hit[0]["then"], flags)
            self.assertEqual((flags["time"], flags["sched"]), want)
        night = inters[2]["then"]
        self.assertEqual((night[0]["text"], night[-1]["text"]), ("Lights out.", "z"))   # lines first, staging last

    def test_gates_per_room(self):
        g = self.day.gates({"yard": ("morning", "yard"), "chow": "evening", "anywhere": (None, None)})
        self.assertEqual(g["yard"], [F("time", "morning"), F("sched", "yard")])
        self.assertEqual(g["chow"], [F("time", "evening")])
        self.assertEqual(g["anywhere"], [])

    def test_status_entries_in_splice_order(self):
        m = self.day.status_entries("morning", extra=[([NF("went_out")], "knock to go out")])
        self.assertEqual([e["text"] for e in m], ["Morning · Yard day: knock to go out",
                                                  "Morning · Shower day: knock to go out",
                                                  "Morning · Yard day", "Morning · Shower day"])
        self.assertEqual(m[0]["when"], [F("time", "morning"), F("sched", "yard"), NF("went_out")])
        later = self.day.status_entries(("evening", "night"), tomorrow=True, fallback=True,
                                        tomorrow_labels={"yard": "yard", "showers": "showers"})
        self.assertEqual([e["text"] for e in later], ["Evening · Tomorrow: showers", "Evening · Tomorrow: yard",
                                                      "Night · Tomorrow: showers", "Night · Tomorrow: yard",
                                                      "Evening", "Night"])
        self.assertEqual(later[-1]["when"], [F("time", "night")])

    def test_wake_order(self):
        d = DayLoop(schedule=("yard", "showers"), daily={"went_out": "false"}, wake_order=("time", "daily", "rotate"))
        w = d.sleep()
        self.assertEqual(w[0], SF("time", "morning")); self.assertEqual(w[1], SF("went_out", "false"))
        self.assertEqual(w[2]["type"], "conditional_effect")
        self.assertEqual(self.day.sleep()[0], SF("went_out", "false"))       # the default: daily flags first
        with self.assertRaises(ValueError):
            DayLoop(wake_order=("time", "daily"))

    def test_day_loop_in_one_call(self):
        out = day_loop(schedule=("yard", "showers"), daily={"went_out": "false"},
                       gates={"yard": ("morning", "yard")}, hud={"tomorrow_from": "evening"})
        self.assertEqual(out["flags"], {"time": "morning", "sched": "yard", "went_out": "false"})
        self.assertEqual(len(out["bunk"]), 3)
        self.assertEqual(out["gates"]["yard"], [F("time", "morning"), F("sched", "yard")])
        self.assertTrue(any(e["text"] == "Evening · Tomorrow: showers" for e in out["hud"]))
        self.assertIsInstance(out["loop"], DayLoop)
        self.assertEqual(day_loop(bunk=False)["bunk"], [])


class ShowcaseConventions(unittest.TestCase):
    def test_line_and_then(self):
        l = LINE("Hi!", "hi", lock=True)
        self.assertEqual(l, {"type": "message", "text": "Hi!", "voice": "audio/voice/hi.mp3", "lock_input": True})
        self.assertNotIn("voice", LINE("Hi!"))
        seq = THEN(l, SF("done"))
        self.assertEqual(seq["beats"][1], {"wait": 0.4, "after_voice": True, "effects": [SF("done")]})
        plain = THEN(M("Twelve characters"), SF("done"))           # unvoiced: its reading time + gap
        self.assertEqual(plain["beats"][1]["wait"], round(1.2 + 17 * 0.07 + 0.4, 1))
        self.assertTrue(THEN(M("Said"), SF("x"), voices={"Said": "audio/voice/said.mp3"})["beats"][1]["after_voice"])

    def test_pocket_and_checks(self):
        p = pocket("key", "Key", "A key.", "key", "A small key.")
        self.assertEqual(p["icon_file"], "items/key.png")
        scn = {"setting": {"max_score": 5}, "views": [{"id": "r", "objects": ["a", "b"]}],
               "objects": [{"id": "a", "interactions": [I("hand", [SCORE("got", 3)]), I("look", [SCORE("got", 3)])]},
                           {"id": "b", "interactions": [I("hand", [SCORE("other", 2)])]}]}
        self.assertEqual(check_score(scn), 5)
        self.assertEqual(check_views(scn), 2)
        scn["setting"]["max_score"] = 8
        with self.assertRaises(AssertionError):
            check_score(scn)
        # bonus points (an extra off the main path) are apart from max_score, and must match max_bonus
        scn["setting"]["max_score"] = 5
        scn["objects"][1]["interactions"].append(I("talk", [SCORE("giggle", 1, bonus=True)]))
        with self.assertRaises(AssertionError):
            check_score(scn)
        scn["setting"]["max_bonus"] = 1
        self.assertEqual(check_score(scn), 5)
        self.assertEqual(score_total(scn, bonus=True), 1)
        scn["objects"].append({"id": "c", "interactions": []})
        with self.assertRaises(AssertionError):
            check_views(scn)


class PaintedFacts(unittest.TestCase):
    DOC = """# Game

### 1. `backgrounds/attic.webp` - The attic
> **Gemini Prompt**: `A panel with eight round buttons in four rows: red and orange, yellow and yellow, green and blue, blue and purple.`

### 2. `backgrounds/other.webp`
> **Gemini Prompt**: `Six buttons: red, orange, yellow, green, blue, purple.`
"""
    LOCK = {"id": "color_lock", "config": {"keys": [{"value": c} for c in
            ("Red", "Orange", "Yellow", "Yellow", "Green", "Blue", "Blue", "Purple")]}}

    def test_prompt_matches_the_lock(self):
        p = design_prompt(self.DOC, "### 1.")
        self.assertTrue(p.startswith("A panel with eight"))
        self.assertEqual(check_painted_keypad(p, self.LOCK), 8)

    def test_a_stale_prompt_fails(self):
        with self.assertRaises(AssertionError) as e:
            check_painted_keypad(design_prompt(self.DOC, "### 2."), self.LOCK)
        self.assertIn("8 keys", str(e.exception))
        with self.assertRaises(ValueError):
            design_prompt(self.DOC, "### 9.")


class StatusLineGoals(unittest.TestCase):
    """advkit.adventure.status_line: times x goals, a prefix, entries put first, a goal with its own times."""
    def test_goals_prefix_first(self):
        from advkit.adventure import status_line
        times = [{"when": [F("time", "night")], "text": "Night · Tomorrow: yard"}, {"when": [F("time", "night")], "text": "Night"}]
        plain = [t for t in times if "Tomorrow:" not in t["text"]]
        out = status_line(times, goals=[([F("sock")], "Out tonight", plain), ([F("bribed")], "Signal")],
                          prefix="Day {flag:day}", first=[([F("escaped")], "Dawn · Free")])
        self.assertEqual(out[0], {"when": [F("escaped")], "text": "Dawn · Free"})
        self.assertEqual([e["text"] for e in out[1:]], [
            "Day {flag:day} · Night · Out tonight",
            "Day {flag:day} · Night · Tomorrow: yard · Signal", "Day {flag:day} · Night · Signal",
            "Day {flag:day} · Night · Tomorrow: yard", "Day {flag:day} · Night"])
        self.assertEqual(out[1]["when"], [F("sock"), F("time", "night")])
        self.assertEqual(times[0]["text"], "Night · Tomorrow: yard")   # the input is left as it was

    def test_no_goals(self):
        from advkit.adventure import status_line
        self.assertEqual(status_line([{"when": [], "text": "Morning"}]), [{"when": [], "text": "Morning"}])


if __name__ == "__main__":
    unittest.main()


class TestDayCounter(unittest.TestCase):
    def test_counter_starts_at_one_and_counts_each_wake(self):
        d = DayLoop(slots=("day", "night"), schedule=("a", "b"), counter="day_n")
        self.assertEqual(d.flags()["day_n"], "1")
        self.assertIn({"type": "set_flag", "flag": "day_n", "add": 1}, d.sleep())
        self.assertNotIn("add", str(d.to("night")))
        self.assertEqual(d.counter_text(), "Day {flag:day_n}")

    def test_no_counter_by_default(self):
        d = DayLoop(slots=("day", "night"), schedule=("a",))
        self.assertNotIn("add", str(d.sleep()))
        with self.assertRaises(ValueError):
            d.counter_text()
