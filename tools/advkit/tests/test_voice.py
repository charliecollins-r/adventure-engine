import json, os, shutil, subprocess, tempfile, unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import voice
from advkit.adventure import M, H, IF, F, DELAY


class Attach(unittest.TestCase):
    def test_attaches_by_exact_text_only(self):
        v = {"Hello there!": "audio/voice/hello.mp3", "Nudge me.": "audio/voice/nudge.mp3"}
        tree = {"objects": [{"interactions": [{"verb": "look", "then": [M("Hello there!"), M("Hello there")]}]}],
                "hints": [H("Hello there!", nudge="Nudge me.")],
                "events": [{"effects": [DELAY(1, [IF([F("a")], [M("Hello there!")])])]}]}
        n = voice.attach(tree, v, keys=(("text", "voice"), ("nudge", "nudge_voice")))
        self.assertEqual(n, 4)
        then = tree["objects"][0]["interactions"][0]["then"]
        self.assertEqual(then[0]["voice"], "audio/voice/hello.mp3")
        self.assertNotIn("voice", then[1])                       # not an exact match: left silent
        self.assertEqual(tree["hints"][0]["nudge_voice"], "audio/voice/nudge.mp3")
        self.assertEqual(tree["events"][0]["effects"][0]["effects"][0]["then"][0]["voice"], "audio/voice/hello.mp3")

    def test_keeps_an_existing_voice(self):
        tree = [M("Hi!", voice="audio/voice/old.mp3")]
        self.assertEqual(voice.attach(tree, {"Hi!": "audio/voice/new.mp3"}), 0)
        self.assertEqual(tree[0]["voice"], "audio/voice/old.mp3")


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class Install(unittest.TestCase):
    def test_trims_masters_and_maps(self):
        with tempfile.TemporaryDirectory() as d:
            take = os.path.join(d, "take.wav")
            # 0.5 s of silence, 1 s of a quiet tone, 0.5 s of silence
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "sine=frequency=330:duration=1,volume=0.05,adelay=500,apad=pad_dur=0.5",
                            "-ar", "44100", take], check=True)
            vd = os.path.join(d, "voice")
            got = voice.install([{"take": take, "clip": "tone", "text": "A tone."},
                                 {"take": os.path.join(d, "missing.wav"), "clip": "x", "text": "Missing."}],
                                voice_dir=vd, log=lambda *_: None)
            self.assertEqual(list(got), ["A tone."])
            clip = os.path.join(vd, "tone.mp3")
            self.assertAlmostEqual(voice.lufs(clip), -16.0, delta=0.5)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", clip], capture_output=True, text=True).stdout)
            self.assertLess(dur, 1.4)                          # the silence was trimmed
            with open(os.path.join(vd, "voices.json")) as f:
                self.assertIn("A tone.", json.load(f))
            mtime = os.path.getmtime(clip)
            voice.install([{"take": take, "clip": "tone", "text": "A tone."}], voice_dir=vd, log=lambda *_: None)
            self.assertEqual(os.path.getmtime(clip), mtime)    # already installed: left alone

    def test_end_keeps_only_the_head_of_a_take(self):
        with tempfile.TemporaryDirectory() as d:
            take = os.path.join(d, "take.wav")
            # two 1 s tones with 0.5 s between them: end=1.25 keeps the first
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "sine=frequency=330:duration=2.5,volume=0.05,"
                            "volume=enable='between(t,1,1.5)':volume=0", "-ar", "44100", take], check=True)
            vd = os.path.join(d, "voice")
            voice.install([{"take": take, "clip": "head", "text": "Head.", "end": 1.25}], voice_dir=vd,
                          log=lambda *_: None)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", os.path.join(vd, "head.mp3")], capture_output=True,
                                       text=True).stdout)
            self.assertLess(dur, 1.3)
            self.assertGreater(dur, 0.8)


class Talk(unittest.TestCase):
    def test_lines_wait_for_each_other_and_deeds_run_first(self):
        a = M("One.", voice="audio/voice/a.mp3")
        b = M("Two.", voice="audio/voice/b.mp3")
        c = M("Three.", voice="audio/voice/c.mp3")
        out = voice.talk(a, M("(unvoiced aside)"), b, {"type": "set_flag", "flag": "met", "value": "true"},
                         IF([F("x")], [M("Four."), {"type": "add_item", "item": "slip"}]), c)
        self.assertEqual(len(out), 1)
        seq = out[0]
        self.assertEqual(seq["type"], "sequence")
        self.assertTrue(seq["in_view"])
        beats = seq["beats"]
        self.assertEqual(len(beats), 3)
        # beat 1: the deeds first (the flag, the item branch), then the first line and its aside
        kinds = [e["type"] for e in beats[0]["effects"]]
        self.assertEqual(kinds, ["set_flag", "conditional_effect", "message", "message"])
        self.assertEqual(beats[0]["effects"][1]["then"], [{"type": "add_item", "item": "slip"}])
        # later beats wait for the voice before them, and carry only words
        self.assertTrue(beats[1]["after_voice"] and beats[2]["after_voice"])
        self.assertEqual(beats[1]["effects"][0]["text"], "Two.")
        self.assertEqual(beats[1]["effects"][1]["then"], [{"type": "message", "text": "Four."}])
        # ordinary talk is skippable: nothing locks unless asked
        self.assertFalse(any("lock_input" in m for m in (a, b, c)))

    def test_lock_is_for_staged_moments(self):
        a, b = M("One.", voice="audio/voice/a.mp3"), M("Two.", voice="audio/voice/b.mp3")
        voice.talk(a, b, lock=True)
        self.assertTrue(a["lock_input"])
        self.assertNotIn("lock_input", b)

    def test_beat_and_held_pose(self):
        a = M("Psst.", voice="audio/voice/a.mp3")
        b = voice.beat(M("Who?", voice="audio/voice/b.mp3"), 1.5, "cough")
        c = voice.beat(M("Me.", voice="audio/voice/c.mp3"), 0.6)
        up = {"type": "delay_then", "seconds": 3, "effects": [{"type": "stop_hiding"}]}
        seq = voice.talk(a, up, b, c, gap=0.5, hold_pose_until_end=True)[0]
        beats = seq["beats"]
        self.assertNotIn("in_view", seq)                              # the pose must end wherever he is
        self.assertEqual(beats[1], {"after_voice": True, "wait": 0.5, "effects": [{"type": "play_sound", "sound": "cough"}]})
        self.assertEqual(beats[2]["wait"], 1.5)
        self.assertNotIn("after_voice", beats[2])
        self.assertEqual(beats[3]["wait"], 1.1)
        self.assertEqual(beats[-1], {"after_voice": True, "effects": [{"type": "stop_hiding"}]})
        self.assertFalse(any(k.startswith("_beat") for m in (a, b, c) for k in m))

    def test_refuses_a_deed_that_turns_a_later_line(self):
        # every deed runs as the talk starts, so a later line that reads what a deed at or after it sets would take
        # the other branch (the guard Blackmarsh's _chain kept by hand)
        from advkit.adventure import SF, NF
        a = [M("Here's your radio.", voice="audio/voice/a.mp3"), M("Fixed.", voice="audio/voice/f.mp3")]
        b = IF([NF("radio_back")], [M("Thanks, kid.", voice="audio/voice/b.mp3"), SF("radio_back")],
               [M("You again.", voice="audio/voice/c.mp3")])
        with self.assertRaisesRegex(ValueError, r"reads flag radio_back"):
            voice.talk(a, b)
        with self.assertRaisesRegex(ValueError, r"Thanks, kid"):
            voice.talk(a, IF([NF("radio_back")], [M("Thanks, kid.", voice="audio/voice/b.mp3")]), SF("radio_back"))
        # a deed before the line it turns ran first anyway: allowed
        seq = voice.talk(SF("radio_back"), a, IF([NF("radio_back")], [M("Thanks, kid.", voice="audio/voice/b.mp3")]))
        self.assertEqual(seq[0]["type"], "sequence")


class StampSpeakers(unittest.TestCase):
    def test_names_from_the_cues(self):
        cues = {"lines": {
            "k1": {"file": "audio/voice/k1.mp3", "parts": [{"voice": "kroll"}]},
            "g1": {"file": "audio/voice/g1.mp3", "parts": [{"voice": "gus"}]},
            "mix": {"file": "audio/voice/mix.mp3", "parts": [{"voice": "gus"}, {"voice": "kroll"}]}}}
        k, g, mix = (M("x", voice="audio/voice/k1.mp3"), M("y", voice="audio/voice/g1.mp3"),
                     M("z", voice="audio/voice/mix.mp3"))
        own = M("w", voice="audio/voice/k1.mp3", speaker="CO")
        tree = {"objects": [{"interactions": [{"then": [k, g, mix, own, M("unvoiced")]}]}]}
        self.assertEqual(voice.stamp_speakers(tree, cues, {"kroll": "Kroll", "gus": None}), 1)
        self.assertEqual(k["speaker"], "Kroll")
        self.assertNotIn("speaker", g)
        self.assertEqual(mix.get("lip_sync"), False)
        self.assertEqual(own["speaker"], "CO")
        with self.assertRaises(KeyError):
            voice.stamp_speakers({"m": [M("x", voice="audio/voice/k1.mp3")]}, cues, {"gus": None})

    def test_one_voiced_line_is_left_alone(self):
        effs = [M("One.", voice="audio/voice/a.mp3"), M("Two.")]
        self.assertEqual(voice.talk(*effs), effs)

    def test_queue_lines_pass(self):
        tree = {"objects": [{"interactions": [{"verb": "talk", "when": [F("x")], "then": [
            M("A.", voice="audio/voice/a.mp3"), M("B.", voice="audio/voice/b.mp3")]}]}]}
        self.assertEqual(voice.queue_lines(tree), 1)
        then = tree["objects"][0]["interactions"][0]["then"]
        self.assertEqual(then[0]["type"], "sequence")
        self.assertEqual(voice.queue_lines(tree), 0)            # idempotent: a sequence is left alone

    def test_reading_seconds(self):
        self.assertAlmostEqual(voice.reading_seconds("x" * 10), 1.9)
        self.assertEqual(voice.say_seconds("x" * 1000), 14.0)


class Report(unittest.TestCase):
    def test_reworded_unused_and_attachable(self):
        vmap = {"Hello there!": "audio/voice/hello.mp3", "Old words.": "audio/voice/old.mp3",
                "Spare.": "audio/voice/spare.mp3", "Bye.": "audio/voice/bye.mp3"}
        scn = {"objects": [{"interactions": [{"verb": "look", "then": [
            M("Hello there!", voice="audio/voice/hello.mp3"),
            M("New words.", voice="audio/voice/old.mp3"),      # reworded after recording: says the old words
            M("Bye."),                                         # a take exists, not attached
            M("Never recorded.")]}]}],
            "views": [{"hints": [H("Bye.", nudge="Nudge.")]}]}
        r = voice.report(scn, vmap)
        self.assertEqual(r["voiced"], 2)
        self.assertEqual(r["unvoiced"], 4)
        self.assertEqual([x["text"] for x in r["reworded"]], ["New words."])
        self.assertEqual([x["text"] for x in r["could_attach"]], ["Bye.", "Bye."])
        self.assertEqual(r["unused"], ["audio/voice/bye.mp3", "audio/voice/spare.mp3"])

    def test_scoped_coverage_without_a_voices_map(self):
        # The Harvest attaches clips in its generators (VO()) and keeps no voices.json: the report reads the lines'
        # own voice fields, per in-scope view (--views/--exclude, a comma list), events said in a view included
        look = lambda *ms: {"interactions": [{"verb": "look", "then": list(ms)}]}
        scn = {"objects": [{"id": "a", **look(M("One.", voice="audio/voice/one.mp3"), M("Two."))},
                           {"id": "b", **look(M("Three."))}, {"id": "c", **look(M("Four.", voice="audio/voice/four.mp3"))}],
               "views": [{"id": "act1_hold", "objects": ["a"]}, {"id": "act1_v6_duct", "objects": ["b"]},
                         {"id": "act1_x_maze", "objects": ["c"]}],
               "events": [{"id": "e", "trigger": {"type": "all_of", "conditions": [{"type": "view_is", "view": "act1_hold"}]},
                           "effects": [M("Five.")]}]}
        self.assertEqual(voice.coverage(scn, "act1", "act1_v6,act1_x"), [("act1_hold", 1, 3)])
        part = voice.scoped(scn, "act1", "act1_v6")
        self.assertEqual(sorted(o["id"] for o in part["objects"]), ["a", "c"])
        r = voice.report(part, voice.map_from_adventure(scn))
        self.assertEqual((r["voiced"], r["unvoiced"]), (2, 2))
        self.assertIs(voice.scoped(scn), scn)

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "adventure.json")
            with open(path, "w") as f:
                json.dump(scn, f)
            here = os.path.dirname(os.path.abspath(__file__))
            out = subprocess.run(["python3", os.path.join(here, "..", "voice.py"), "--report", path, "--views", "act1",
                                  "--exclude", "act1_v6,act1_x"], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("act1_hold: 1/3", out.stdout)
            self.assertNotIn("act1_x_maze", out.stdout)

    def test_coverage_total_counts_a_shared_room_line_once(self):
        # cell and cell_night share their objects: per room each counts the line, the game-wide total once
        look = lambda *ms: {"interactions": [{"verb": "look", "then": list(ms)}]}
        scn = {"objects": [{"id": "bunk", **look(M("A bunk.", voice="audio/voice/bunk.mp3"))}, {"id": "moon", **look(M("The moon."))}],
               "views": [{"id": "cell", "objects": ["bunk"]}, {"id": "cell_night", "objects": ["bunk", "moon"]}]}
        self.assertEqual(voice.coverage(scn), [("cell", 1, 1), ("cell_night", 1, 2)])
        self.assertEqual(voice.coverage_total(scn), (1, 2))

    def test_payoff_lines_first(self):
        # the unvoiced lines said as the player scores, dies, wins or opens a phase: the batch to record first
        from advkit.adventure import SCORE, DIE, WIN, IF, F
        act = lambda *es: {"interactions": [{"verb": "hand", "then": list(es)}]}
        scn = {"objects": [
            {"id": "lock", **act(M("It clicks open!"), SCORE("lock", 3), M("Voiced.", voice="audio/voice/v.mp3"))},
            {"id": "pit", **act(IF([F("rope")], [M("I climb down.")], [DIE("Splat", "I fell.")]))},
            {"id": "door", **act(M("Out!"), WIN("Free", "I'm out.", voice="audio/voice/out.mp3"),
                                 {"type": "advance_phase"})},
            {"id": "lamp", **act(M("Just a lamp."))}]}
        got = {x["text"]: x["why"] for x in voice.payoff(scn)}
        self.assertEqual(got, {"It clicks open!": "scores", "I climb down.": "death", "I fell.": "death",
                               "Out!": "opens a phase, win"})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "adventure.json")
            with open(path, "w") as f:
                json.dump(scn, f)
            here = os.path.dirname(os.path.abspath(__file__))
            out = subprocess.run(["python3", os.path.join(here, "..", "voice.py"), "--report", path, "--payoff"],
                                 capture_output=True, text=True)
            self.assertIn("payoff lines not voiced", out.stdout)
            self.assertIn("[scores] It clicks open!", out.stdout)

    def test_an_unused_clip_pairs_with_its_reworded_line(self):
        old = "Click. The penlight's beam swings round a brick tunnel. Sweating pipes. To the left, an old iron gate."
        new = "Click. The penlight's beam swings round a brick tunnel. Sweating pipes, and up on the left a valve wheel."
        vmap = {old: "audio/voice/hole.mp3", "Tank nods. We're square.": "audio/voice/retired.mp3"}
        scn = {"objects": [{"interactions": [{"verb": "look", "then": [M(new), M("Cornbread. Fair trade.")]}]}]}
        r = voice.report(scn, vmap)
        self.assertEqual(r["unused"], ["audio/voice/hole.mp3", "audio/voice/retired.mp3"])
        self.assertEqual([(p["clip"], p["now"]) for p in r["rewordings"]], [("audio/voice/hole.mp3", new)])
        self.assertGreaterEqual(r["rewordings"][0]["ratio"], 0.75)
        lines = []
        voice.print_report(r, log=lines.append)
        said = "\n".join(lines)
        self.assertIn('reworded: "…tunnel. Sweating pipes. To the left, an old iron gate."', said)
        self.assertIn("(clip audio/voice/hole.mp3) is now", said)
        self.assertIn("revert the words, split the new words into their own line, or re-record", said)
        self.assertIn("unused clip: audio/voice/retired.mp3", said)       # nothing like it: a retired take
        self.assertNotIn("unused clip: audio/voice/hole.mp3", said)


if __name__ == "__main__":
    unittest.main()


class Marks(unittest.TestCase):
    def test_marks_read_and_checked(self):
        from advkit import voice as V
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "marks.json"), "w") as f:
                json.dump({"catch": {"CLINK": 4.7}}, f)
            mark = V.marks(d)
            self.assertEqual(mark("catch", "CLINK"), 4.7)       # no clip on disk: not checked against a length
            with self.assertRaises(KeyError):
                mark("catch", "BOING")
            V._SECONDS[os.path.join(".", os.path.join(d, "catch.mp3"))] = 3.0   # a shorter re-take
            open(os.path.join(d, "catch.mp3"), "wb").close()
            with self.assertRaises(ValueError):
                mark("catch", "CLINK")

    def test_marks_from_word_timings(self):
        """A mark that names its word is read from the clip's word timings, so a re-take re-times itself."""
        from advkit import voice as V
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "marks.json"), "w") as f:
                json.dump({"catch": {"CLINK": {"word": "clink", "nth": 2, "seconds": 4.7}},
                           "purr": {"Purr": {"seconds": 1.4}}}, f)
            mark = V.marks(d)
            self.assertEqual(mark("catch", "CLINK"), 4.7)            # no timings yet: the seconds
            self.assertEqual(mark("purr", "Purr"), 1.4)
            with open(os.path.join(d, "catch.words.json"), "w") as f:
                json.dump([{"text": "Clink,", "start": 1.0, "end": 1.3}, {"text": "wiggle", "start": 2.0, "end": 2.4},
                           {"text": "CLINK!", "start": 3.25, "end": 3.6}], f)
            self.assertEqual(mark("catch", "CLINK"), 3.25)           # the second "clink", from the take itself
            with open(os.path.join(d, "catch.words.json"), "w") as f:
                json.dump([{"text": "clink", "start": 1.0, "end": 1.3}], f)
            with self.assertRaises(KeyError):                          # said once now: re-mark it
                mark("catch", "CLINK")


class Level(unittest.TestCase):
    """level(): measure the result and re-gain until within ±0.5 LU (a fake ffmpeg whose limiter shaves loudness)."""

    def fake(self, src_lufs, shave):
        """`shave(gain)`: the LU the limiter and encoder take off at that gain."""
        state = {"passes": 0, "gain": None}

        def ff(*args):
            af = args[args.index("-af") + 1]
            state["gain"] = float(af.split("volume=")[1].split("dB")[0])
            state["passes"] += 1

        def meas(path):
            return src_lufs if path == "src" else src_lufs + state["gain"] - shave(state["gain"])
        return state, ff, meas

    def run_level(self, src_lufs, shave, **kw):
        state, ff, meas = self.fake(src_lufs, shave)
        old = voice._ff, voice.lufs
        voice._ff, voice.lufs = ff, meas
        msgs = []
        try:
            got = voice.level("src", "dst.mp3", -16.0, log=msgs.append, **kw)
        finally:
            voice._ff, voice.lufs = old
        return got, state["passes"], msgs

    def test_one_pass_when_nothing_shaves(self):
        got, passes, msgs = self.run_level(-30.0, lambda g: 0.0)
        self.assertEqual((round(got, 2), passes, msgs), (-16.0, 1, []))

    def test_re_gains_until_within_half_a_unit(self):
        # a peaky take: the limiter takes off a fifth of every dB of gain over 10
        got, passes, msgs = self.run_level(-30.0, lambda g: max(0.0, g - 10) * 0.2)
        self.assertLessEqual(abs(got + 16.0), 0.5)
        self.assertGreater(passes, 1)
        self.assertEqual(msgs, [])

    def test_the_old_one_pass_miss_is_caught(self):
        # 2.2 LU shaved at any gain: one pass would ship -18.2 (Blackmarsh's c_toilet clips, round 8)
        got, passes, _ = self.run_level(-25.0, lambda g: 2.2)
        self.assertLessEqual(abs(got + 16.0), 0.5)
        self.assertEqual(passes, 2)

    def test_says_so_when_the_limiter_wins(self):
        got, passes, msgs = self.run_level(-30.0, lambda g: max(0.0, g - 5), tries=4)   # nothing gets past 5 dB
        self.assertEqual(passes, 4)
        self.assertAlmostEqual(got, -25.0)
        self.assertEqual(len(msgs), 1)
        self.assertIn("not within 0.5", msgs[0])


class Chain(unittest.TestCase):
    """chain()/chain_all(): a whole exchange written as one list (Blackmarsh's talks)."""

    def test_two_lines_keep_order_and_deeds_run_first(self):
        from advkit.adventure import SF
        a, b = M("One.", voice="audio/voice/a.mp3"), M("Two.", voice="audio/voice/b.mp3")
        pre = {"type": "show_object", "object": "gus_kneel"}
        out = voice.chain([pre, a, M("(aside)"), b, SF("met"), {"type": "play_sound", "sound": "clank"}])
        self.assertEqual(out, [{"type": "sequence", "in_view": True, "beats": [
            {"effects": [pre, SF("met"), a, M("(aside)")]},
            {"after_voice": True, "wait": 0.5, "effects": [b, {"type": "play_sound", "sound": "clank"}]}]}])

    def test_a_conditional_line_is_a_line_and_splits(self):
        from advkit.adventure import NF
        a = M("One.", voice="audio/voice/a.mp3")
        cond = IF([F("x")], [M("Two.", voice="audio/voice/b.mp3"), {"type": "add_item", "item": "slip"}])
        seq = voice.chain([a, cond])[0]
        first, second = seq["beats"]
        self.assertEqual(first["effects"][0]["then"], [{"type": "add_item", "item": "slip"}])   # the deed, at once
        self.assertEqual(second["effects"][0]["then"], [M("Two.", voice="audio/voice/b.mp3")])   # the words wait
        self.assertNotIn("else", second["effects"][0])

    def test_beats_and_a_held_pose(self):
        a = voice.beat(M("Hello?", voice="audio/voice/a.mp3"), 1.0)
        b = voice.beat(M("Psst.", voice="audio/voice/b.mp3"), 1.4, "cough")
        c = voice.beat(M("Me.", voice="audio/voice/c.mp3"), 0.6)
        up = DELAY(7, [{"type": "stop_hiding"}])
        seq = voice.chain([a, up, b, c], gap=0.5)[0]
        self.assertFalse(seq["in_view"])                                   # the pose ends wherever he is
        self.assertEqual(seq["beats"], [
            {"effects": []}, {"wait": 1.0, "effects": [a]},
            {"after_voice": True, "wait": 0.5, "effects": [{"type": "play_sound", "sound": "cough"}]},
            {"wait": 1.4, "effects": [b]},
            {"wait": 1.1, "after_voice": True, "effects": [c]},
            {"after_voice": True, "effects": [{"type": "stop_hiding"}]}])
        self.assertEqual(voice.unmarked([a, b, c]), [])

    def test_a_lone_line_after_a_beat(self):
        from advkit.adventure import SF
        a = voice.beat(M("Then what?", voice="audio/voice/a.mp3"), 1.6, "cough")
        dlg = {"type": "show_dialogue", "choices": []}
        out = voice.chain([a, SF("bye"), dlg])
        self.assertEqual(out, [{"type": "sequence", "in_view": True, "beats": [
            {"effects": [SF("bye"), {"type": "play_sound", "sound": "cough"}]},
            {"wait": 1.6, "effects": [a, dlg]}]}])
        self.assertEqual(voice.chain([M("Alone.", voice="x.mp3"), SF("y")]), [M("Alone.", voice="x.mp3"), SF("y")])

    def test_refuses_what_would_talk_over_or_turn_a_line(self):
        from advkit.adventure import SF
        a = M("One.", voice="audio/voice/a.mp3")
        two = IF([F("x")], [M("Two.", voice="b.mp3"), M("Three.", voice="c.mp3")])
        with self.assertRaisesRegex(AssertionError, "several voiced lines"):
            voice.chain([a, M("B.", voice="d.mp3"), two])
        with self.assertRaisesRegex(AssertionError, "changes what a later line reads"):
            voice.chain([a, IF([F("met")], [M("Again.", voice="b.mp3")]), SF("met")])

    def test_chain_all_walks_the_result_and_leaves_conditions(self):
        inner = [M("A.", voice="a.mp3"), M("B.", voice="b.mp3")]
        tree = {"objects": [{"interactions": [{"when": [F("x")], "then": [
            M("One.", voice="1.mp3"), M("Two.", voice="2.mp3"), DELAY(2, inner)]}]}]}
        voice.chain_all(tree)
        it = tree["objects"][0]["interactions"][0]
        self.assertEqual(it["when"], [F("x")])
        seq = it["then"][0]
        self.assertEqual(seq["type"], "sequence")
        delay = seq["beats"][0]["effects"][0]                              # a deed: runs at once
        self.assertEqual(delay["effects"][0]["type"], "sequence")          # and its own talk was chained in turn
        self.assertEqual(voice.unmarked({"m": [voice.beat(M("silent"), 1)]}), ["silent"])


def test_report_epilogue_part_voice():
    """A game_over with no voice whose epilogue part carries one (a take reading the reason with that part, the card's
    voice when that part shows): the clip is used, not reworded, and the reason is not counted silent on its own."""
    from advkit import voice as v
    card = {"type": "game_over", "result": "win", "reason": "I walked out.", "epilogue": [
        {"when": [], "text": "Abel won."}, {"when": [], "text": "Preacher won.", "voice": "audio/voice/win.mp3"}]}
    r = v.report({"objects": [{"interactions": [{"then": [card]}]}]}, {"I walked out. Preacher won.": "audio/voice/win.mp3"})
    assert r["unused"] == [] and r["reworded"] == [] and r["voiced"] == 1 and r["unvoiced"] == 0
    assert v.payoff({"objects": [{"interactions": [{"then": [card]}]}]}) == []


def test_report_voice_parts():
    """game_over voice_parts: the reason and each part are lines of their own, each read by its own take."""
    from advkit import voice as v
    card = {"type": "game_over", "result": "win", "reason": "I walked out.", "voice": "audio/voice/out.mp3",
            "voice_parts": True, "epilogue": [{"when": [], "text": "Abel won.", "voice": "audio/voice/abel.mp3"},
                                              {"text": "Shoes played on."}]}
    r = v.report({"objects": [{"interactions": [{"then": [card]}]}]},
                 {"I walked out.": "audio/voice/out.mp3", "Abel won.": "audio/voice/abel.mp3"})
    assert r["unused"] == [] and r["reworded"] == [] and r["voiced"] == 2 and r["unvoiced"] == 1


def test_report_voice_parts_take_reads_the_reason():
    """voice_parts with no take on the reason: a part's take recorded as reason + part (one recording per name) is
    that part's voice, not a rewording, and the reason it reads is not counted silent."""
    from advkit import voice as v
    card = {"type": "game_over", "result": "win", "reason": "I walked out, and", "voice_parts": True, "epilogue": [
        {"when": [], "text": "Abel won.", "voice": "audio/voice/abel.mp3"},
        {"when": [], "text": "Preacher won.", "voice": "audio/voice/pre.mp3"},
        {"text": "Shoes played on.", "voice": "audio/voice/shoes.mp3"}]}
    adv = {"objects": [{"interactions": [{"then": [card]}]}]}
    r = v.report(adv, {"I walked out, and Abel won.": "audio/voice/abel.mp3",
                       "I walked out, and Preacher won.": "audio/voice/pre.mp3", "Shoes played on.": "audio/voice/shoes.mp3"})
    assert r["unused"] == [] and r["reworded"] == [] and r["voiced"] == 3 and r["unvoiced"] == 0
    # a part's take recorded for other words is still a rewording, and then nothing reads the reason
    r = v.report(adv, {"I ran, and Abel won.": "audio/voice/abel.mp3", "Shoes played on.": "audio/voice/shoes.mp3"})
    assert [x["text"] for x in r["reworded"]] == ["Abel won."] and r["unvoiced"] == 1


def test_report_counts_item_tip():
    """setting.item_tip is a line the player reads: voiced only in its object form with a voice."""
    from advkit import voice as v
    assert v.report({"setting": {"item_tip": "Pick a thing, then click."}}, {})["unvoiced"] == 1
    r = v.report({"setting": {"item_tip": {"text": "Pick a thing.", "voice": "audio/voice/tip.mp3"}}}, {"Pick a thing.": "audio/voice/tip.mp3"})
    assert r["voiced"] == 1 and r["unvoiced"] == 0 and r["unused"] == []
    assert v.report({"setting": {"item_tip": True}}, {})["unvoiced"] == 0


def test_chain_keeps_a_random_line_in_its_turn():
    """The tier news (Blackmarsh, Dec 10 2026): a spoken choice, then a conditional answer whose else is a
    random_message. The random line is words, not a deed: it waits in the answer's beat instead of being said ahead of
    the choice (where his voice cut it off and nothing was heard)."""
    from advkit.adventure import RANDOM
    ask = M('"Any news on the tier?"', voice="audio/voice/ch_news.mp3")
    news = RANDOM('"Kroll wrote up D-9."', '"Dunleavy owes somebody."')
    news["voices"] = ["audio/voice/n0.mp3", "audio/voice/n1.mp3"]
    answer = IF([F("form")], [M('"Fill out a form."', voice="audio/voice/form.mp3")], [news])
    out = voice.chain([ask, answer])
    beats = out[0]["beats"]
    assert beats[0]["effects"] == [ask]
    assert beats[1]["after_voice"] and beats[1]["effects"][0]["else"] == [news]
    # an unvoiced random answer still waits its turn
    plain = IF([F("form")], [M('"Fill out a form."', voice="audio/voice/form.mp3")], [RANDOM('"Mm."')])
    assert voice.chain([ask, plain])[0]["beats"][1]["effects"][0]["else"][0]["type"] == "random_message"


def test_attach_prompts_and_random_lines():
    dlg = {"type": "show_dialogue", "prompt": '"Yard?"', "choices": []}
    rnd = {"type": "random_message", "messages": ["A.", "B.", "C."]}
    n = voice.attach({"x": [dlg, rnd]}, {'"Yard?"': "audio/voice/yard.mp3", "A.": "a.mp3", "C.": "c.mp3"})
    assert n == 3 and dlg["voice"] == "audio/voice/yard.mp3" and rnd["voices"] == ["a.mp3", None, "c.mp3"]
    r = voice.report({"x": [dlg, rnd]}, {'"Yard?"': "audio/voice/yard.mp3", "A.": "a.mp3", "C.": "c.mp3"})
    assert r["voiced"] == 3 and r["unvoiced"] == 1 and r["unused"] == []


def test_stamp_speakers_on_prompts_and_random_lines():
    dlg = {"type": "show_dialogue", "prompt": '"Yard?"', "voice": "audio/voice/yard.mp3", "choices": []}
    rnd = {"type": "random_message", "messages": ["A."], "voices": ["audio/voice/a.mp3"]}
    cues = {"lines": {"yard": {"file": "audio/voice/yard.mp3", "parts": [{"voice": "dunleavy"}]},
                      "a": {"file": "audio/voice/a.mp3", "parts": [{"voice": "shoes"}]}}}
    assert voice.stamp_speakers({"x": [dlg, rnd]}, cues, {"dunleavy": "Dunleavy", "shoes": "Shoes", "gus": None}) == 2
    assert dlg["speaker"] == "Dunleavy" and rnd["speaker"] == "Shoes"


def test_report_counts_combinations_and_catch_alls():
    """A stuck player's wrong tries are lines too (Halfmoon round 17: the report said "0 not" with 16 silent): a
    combination's message, and the catch-alls in setting, view and object fallbacks and an item's own fallback.
    One with {item} or {object} in it is a caption by design, counted apart."""
    from advkit import voice as v
    scn = {"setting": {"fallbacks": {"use_item": ["The {item} won't help there.", "Not tonight."],
                                     "hand": [{"text": "That stays.", "voice": "audio/voice/stays.mp3"}],
                                     "empty": {"look": ["Granite."]}}},
           "items": [{"id": "key", "fallback": ["The key's not for the {object}."]},
                     {"id": "can", "fallback": [{"text": "It comes with me.", "voice": "audio/voice/can.mp3"}]}],
           "views": [{"id": "room", "fallbacks": {"talk": [{"text": "Nobody there."}]}}],
           "objects": [{"id": "cat", "fallbacks": {"use_item": ["He ignores the {Item}."]}}],
           "combinations": [{"items": ["a", "b"], "result": "a", "message": "A full set of nothing."},
                            {"items": ["a", "c"], "result": "a", "message": "It goes in dry.",
                             "voice": "audio/voice/dry.mp3"}]}
    vmap = {"That stays.": "audio/voice/stays.mp3", "It comes with me.": "audio/voice/can.mp3",
            "It goes in dry.": "audio/voice/dry.mp3", "Granite.": "audio/voice/granite.mp3"}
    r = v.report(scn, vmap)
    assert (r["voiced"], r["unvoiced"], r["templated"]) == (3, 4, 3)
    assert r["silent"] == {"combination": 1, "catch-all": 3}
    assert r["unused"] == ["audio/voice/granite.mp3"]            # the combination's clip is used, not "unused"
    assert [x["text"] for x in r["could_attach"]] == ["Granite."]
    out = []
    v.print_report(r, log=out.append)
    assert "3 lines voiced, 4 not" in out[0]
    assert any("3 catch-alls, 1 combination line " in l for l in out)
    assert any("captions by design: 3 catch-all lines" in l for l in out)
    # a game with none of them prints what it always did
    quiet = v.report({"objects": [{"interactions": [{"then": [{"type": "message", "text": "Hello."}]}]}]}, {})
    out = []
    v.print_report(quiet, log=out.append)
    assert len(out) == 1 and quiet["silent"] == {} and quiet["templated"] == 0
