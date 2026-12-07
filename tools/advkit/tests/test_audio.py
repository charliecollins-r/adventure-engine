import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import audio


class Master(unittest.TestCase):
    def test_lands_on_target_long_and_short(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            sr = 44100
            t = np.arange(int(sr * 2.0)) / sr
            tone = 0.02 * np.sin(2 * np.pi * 440 * t)                       # quiet: needs a lot of gain
            out = os.path.join(d, "tone.mp3")
            got = audio.master_array(tone, sr, out, -18)
            self.assertAlmostEqual(got, -18, delta=0.5)
            self.assertAlmostEqual(audio.lufs(out), -18, delta=0.5)
            self.assertLess(audio.peak(out), -0.5)                          # the limiter holds the peaks
            click = np.sin(2 * np.pi * 900 * np.arange(int(sr * 0.2)) / sr) * np.exp(-np.arange(int(sr * 0.2)) / sr * 20)
            out2 = os.path.join(d, "step.mp3")
            got = audio.master_array(click, sr, out2, -24)                 # 0.2 s: measured looped
            self.assertAlmostEqual(got, -24, delta=0.6)
            self.assertGreater(audio.lufs(out2), -40)                       # a real figure, not -inf

    def test_a_clip_under_short_secs_is_measured_looped(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            sr = 44100
            burst = np.sin(2 * np.pi * 700 * np.arange(int(sr * 0.42)) / sr) * 0.3   # a 0.42 s squelch read -70 LUFS
            out = os.path.join(d, "squelch.mp3")
            got = audio.master_array(burst, sr, out, -20)
            self.assertAlmostEqual(got, -20, delta=0.6)
            self.assertAlmostEqual(audio.lufs(out), -20, delta=0.6)


class Roles(unittest.TestCase):
    SCN = {
        "character": {"name": "Pilot"},
        "setting": {"sounds": {"room_transition": "audio/door.mp3", "hum": "audio/vents/hum.mp3", "click": "audio/click.mp3"},
                    "cutscenes": {"c": [{"lines": [{"text": "Outrider, respond.", "voice": "v/c1.mp3", "style": "radio"},
                                                   {"text": "Me.", "voice": "v/c2.mp3"}]}]}},
        "views": [
            {"id": "act1_hold", "objects": ["pod"], "music": "audio/hold.mp3"},
            {"id": "act1_v6_1", "objects": ["grate"], "music": "audio/core.mp3"},
        ],
        "objects": [
            {"id": "pod", "interactions": [{"verb": "look", "then": [
                {"type": "message", "text": "Control, the boards are gone.", "style": "comms", "voice": "v/p4.mp3"},
                {"type": "message", "text": "Copy that.", "style": "comms", "speaker": "Control", "voice": "v/r1.mp3"},
                {"type": "message", "text": "Static.", "style": "radio", "voice": "v/r2.mp3"},
                {"type": "play_sound", "sound": "click"}]}]},
            {"id": "grate", "interactions": [{"verb": "hand", "then": [{"type": "play_sound", "sound": "hum"}]}]},
        ],
        "cycles": [{"id": "v6_gas", "phases": [{"sound": "hum"}]}],
    }

    def test_comms_is_the_hero_radio_is_a_speaker(self):
        r = audio.sounds_by_role(self.SCN)
        self.assertEqual(r["v/p4.mp3"][0], "voice")      # comms: the hero on his helmet radio
        self.assertEqual(r["v/r1.mp3"][0], "radio")      # comms said by someone else
        self.assertEqual(r["v/r2.mp3"][0], "radio")
        self.assertEqual(r["v/c1.mp3"][0], "radio")      # a cutscene line, by its style
        self.assertEqual(r["v/c2.mp3"][0], "voice")

    def test_scope_leaves_out_excluded_rooms_and_their_named_sounds(self):
        full = audio.sounds_by_role(self.SCN)
        self.assertIn("audio/core.mp3", full)
        self.assertIn("audio/vents/hum.mp3", full)
        r = audio.sounds_by_role(self.SCN, views="act1", exclude=["act1_v6"])
        self.assertIn("audio/hold.mp3", r)
        self.assertNotIn("audio/core.mp3", r)
        self.assertNotIn("audio/vents/hum.mp3", r)      # named only by the maze's object and cycle
        self.assertIn("audio/click.mp3", r)              # named in scope
        self.assertIn("audio/door.mp3", r)               # the player's own (room_transition)


if __name__ == "__main__":
    unittest.main()
