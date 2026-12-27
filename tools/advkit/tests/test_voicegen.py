import json
import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import voicegen


def _adventure(tmp, takes, **top):
    os.makedirs(os.path.join(tmp, "scripts"))
    p = os.path.join(tmp, "scripts", "voice_takes.json")
    with open(p, "w") as f:
        json.dump({"takes": takes, **top}, f)
    return p


class VoiceGen(unittest.TestCase):
    def test_tag_is_sent_before_the_text(self):
        t = {"clip": "a", "text": "Hello there.", "tag": "[dry]"}
        self.assertEqual(voicegen.request_body(t), {"text": "[dry] Hello there.", "model_id": "eleven_v4"})
        self.assertEqual(voicegen.spoken({"clip": "b", "text": "Hi."}), "Hi.")

    def test_estimate_uses_the_measured_rate(self):
        self.assertEqual(voicegen.RATE, 0.44)
        self.assertEqual(voicegen.estimate([{"clip": "a", "text": "x" * 100}]), 44)
        self.assertEqual(voicegen.estimate([{"clip": "a", "text": "x" * 101}]), 45)   # rounded up

    def test_records_only_missing_takes_and_logs_spend(self):
        with tempfile.TemporaryDirectory() as tmp:
            takes = [{"take": "audio/voice/source/v1/a.mp3", "clip": "a", "text": "One."},
                     {"take": "audio/voice/source/v1/b.mp3", "clip": "b", "text": "Two.", "voice_id": "other"}]
            spec = _adventure(tmp, takes, voice_id="hero")
            os.makedirs(os.path.join(tmp, "audio/voice/source/v1"))
            open(os.path.join(tmp, "audio/voice/source/v1/a.mp3"), "w").close()
            seen = []

            def fake(take, voice_id, root, model):
                seen.append((take["clip"], voice_id, model))
                with open(os.path.join(root, "audio/voice/source/v1", voicegen.LOG), "a") as f:
                    f.write(f"2026-12-27 10:00\t{take['clip']}\t4\t2\n")
                return 2
            n, used = voicegen.record(spec, fetch_fn=fake)
            self.assertEqual((n, used), (1, 2))
            self.assertEqual(seen, [("b", "other", "eleven_v4")])
            self.assertEqual(voicegen.spent(tmp), 2)

    def test_budget_stops_before_the_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = _adventure(tmp, [{"take": "audio/voice/source/v1/a.mp3", "clip": "a", "text": "x" * 1000}],
                              voice_id="hero")
            with self.assertRaises(SystemExit):
                voicegen.record(spec, budget=100, fetch_fn=lambda *a: self.fail("sent over budget"))

    def test_a_patched_module_fetch_is_the_one_called(self):
        # record() must look fetch up when it runs: a default bound at definition time once sent real takes
        with tempfile.TemporaryDirectory() as tmp:
            spec = _adventure(tmp, [{"take": "audio/voice/source/v1/a.mp3", "clip": "a", "text": "Hi."}],
                              voice_id="hero")
            calls = []
            real = voicegen.fetch
            voicegen.fetch = lambda take, voice_id, root, model: calls.append(take["clip"]) or 0
            try:
                voicegen.record(spec)
            finally:
                voicegen.fetch = real
            self.assertEqual(calls, ["a"])

    def test_no_voice_id_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = _adventure(tmp, [{"take": "audio/voice/source/v1/a.mp3", "clip": "a", "text": "Hi."}])
            with self.assertRaises(SystemExit):
                voicegen.record(spec, fetch_fn=lambda *a: self.fail("sent with no voice"))


if __name__ == "__main__":
    unittest.main()
