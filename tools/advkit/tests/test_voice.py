import json, os, shutil, subprocess, tempfile, unittest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import voice
from advkit.scenario import M, H, IF, F, DELAY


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
            self.assertAlmostEqual(voice.lufs(clip), -16.0, delta=0.6)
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
        self.assertTrue(a["lock_input"] and b["lock_input"])
        self.assertNotIn("lock_input", c)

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
