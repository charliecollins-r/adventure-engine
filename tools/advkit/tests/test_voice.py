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


if __name__ == "__main__":
    unittest.main()
