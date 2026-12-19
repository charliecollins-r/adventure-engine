"""advkit.adventure.CH: a spoken choice is a SEQ, the hero's line first (with the state), the answer after his voice."""
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit.adventure import CH, M, SF, SCORE, SOUND, REM


class SpokenChoice(unittest.TestCase):
    def test_plain_choice_unchanged(self):
        self.assertEqual(CH("Yes.", [SF("x")]), {"label": "Yes.", "then": [SF("x")]})
        self.assertEqual(CH("Yes.", SF("x"), when=[{"type": "flag_is", "flag": "y"}])["when"], [{"type": "flag_is", "flag": "y"}])

    def test_say_builds_two_beats(self):
        answer = M("Down, where the walls are scratched.", style="telepathic", voice="audio/voice/keth_way.mp3")
        c = CH("\"Is there a way out?\"", [SF("asked"), SCORE("asked", 2), answer, SOUND("discovery")],
               say="audio/voice/pilot_way_out.mp3")
        (seq,) = c["then"]
        self.assertEqual(seq["type"], "sequence")
        self.assertTrue(seq["in_view"])
        first, second = seq["beats"]
        self.assertEqual(first["effects"][0], {"type": "message", "text": "Is there a way out?", "voice": "audio/voice/pilot_way_out.mp3"})
        self.assertEqual([e["type"] for e in first["effects"][1:]], ["set_flag", "add_score"])
        self.assertTrue(second["after_voice"])
        self.assertEqual(second["effects"], [answer, SOUND("discovery")])

    def test_words_for_an_action_label(self):
        c = CH("[Offer it the paste]", [REM("paste")], words="I push the paste through the gap.")
        (seq,) = c["then"]
        self.assertEqual(len(seq["beats"]), 1)           # no answer: one beat
        self.assertEqual(seq["beats"][0]["effects"][0]["text"], "I push the paste through the gap.")
        self.assertNotIn("voice", seq["beats"][0]["effects"][0])    # not recorded yet
        with self.assertRaises(ValueError):
            CH("[Just nod]", [SF("x")], say="audio/voice/nod.mp3")


if __name__ == "__main__":
    unittest.main()
