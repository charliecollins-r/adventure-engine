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

    def test_intro_sounds_at_the_intro_mixer_gains(self):
        scn = {"setting": {"sounds": {}, "ambient_audio": "audio/engine.mp3", "intro_scenes": [
                   {"sound": "audio/crash.mp3", "loop": "audio/engine.mp3", "music": "audio/theme.mp3",
                    "sounds": [{"file": "audio/thud.mp3"}, {"file": "audio/wind.mp3", "loop": True},
                               {"file": "audio/drip_loop.mp3", "loop": True},
                               {"file": "audio/soft.mp3", "volume": 0.4}]},
                   {"music": "audio/theme2.mp3", "music_volume": 0.3}],
               "cutscenes": {"fall": [{"sound": "audio/fall.mp3"}]}},
               "views": [{"id": "crash", "objects": []}],
               "objects": [{"id": "x", "interactions": [{"verb": "hand", "then": [
                   {"type": "play_sound", "sound": "audio/crash.mp3"}, {"type": "play_sound", "sound": "audio/drip.mp3"},
                   {"type": "play_sound", "sound": "audio/drip_loop.mp3"}]}]}]}
        r = audio.sounds_by_role(scn)
        self.assertEqual(r["audio/crash.mp3"], ("effect", 0.9))     # the intro's one-shot, not a room's 0.5
        self.assertEqual(r["audio/thud.mp3"], ("effect", 0.9))
        self.assertEqual(r["audio/engine.mp3"], ("bed", 0.7))       # loops at 0.7: a room's bed is a bed
        self.assertEqual(r["audio/wind.mp3"], ("bed", 0.7))         # an intro-only loop: a bed
        self.assertEqual(r["audio/drip_loop.mp3"], ("effect", 0.7)) # a loop the rooms play as an effect stays one
        self.assertEqual(r["audio/soft.mp3"], ("effect", 0.4))      # its own volume
        self.assertEqual(r["audio/theme.mp3"], ("music", 0.5))
        self.assertEqual(r["audio/theme2.mp3"], ("music", 0.3))
        self.assertEqual(r["audio/fall.mp3"], ("effect", 0.9))      # a cutscene plays through the same mixer
        self.assertEqual(r["audio/drip.mp3"], ("effect", 0.5))      # a room's own sound: the effects volume

    def test_intro_loop_volume(self):
        scn = {"setting": {"sounds": {}, "intro_scenes": [
                   {"loop": "audio/bed.mp3", "loop_volume": 0.35}, {"loop": "audio/wind.mp3", "loop_volume": 3}]},
               "views": [], "objects": []}
        r = audio.sounds_by_role(scn)
        self.assertEqual(r["audio/bed.mp3"], ("bed", 0.35))        # a scene's loop_volume, not the mixer's 0.7
        self.assertEqual(r["audio/wind.mp3"], ("bed", 1.0))        # clamped to 0..1, as the player plays it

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



class Loop(unittest.TestCase):
    def test_cut_on_the_bar_and_a_smooth_seam(self):
        import numpy as np
        sr, bpm = 22050, 120
        beat = sr * 60 // bpm
        t = np.arange(beat * 20) / sr
        # a 4-beat phrase (a chord that changes each beat), played five times, then a fade the loop must not keep
        f = np.array([220, 277, 330, 262])[(np.arange(len(t)) // beat) % 4]
        x = 0.3 * np.sin(2 * np.pi * np.cumsum(f) / sr)
        x[beat * 17:] *= np.linspace(1, 0, len(x) - beat * 17)
        cut = audio.loop_point(x, sr, bpm, 16)
        self.assertLess(abs(cut - 16 * beat), beat // 4)        # on the bar, within a sixteenth
        loop = audio.make_loop(x, sr, cut, 0.2)
        self.assertEqual(len(loop), cut)
        for _sec, near, around, step in audio.seam_steps(loop, sr):
            self.assertLess(step, 0.2)                          # no click
            self.assertGreater(near, around - 6)                # no gap
        with self.assertRaises(ValueError):
            audio.loop_point(x, sr, bpm, 40)                    # past the end

class SmallSpeaker(unittest.TestCase):
    """Music read as a phone or laptop plays it (a 200 Hz high-pass), and the tone curve that lifts a tune out of
    the bass."""

    def _piece(self, d, name, bass, mid):
        import numpy as np
        sr = 44100
        t = np.arange(sr * 4) / sr
        x = bass * np.sin(2 * np.pi * 90 * t) + mid * np.sin(2 * np.pi * 660 * t)
        out = os.path.join(d, name)
        audio.master_array(x, sr, out, -23)
        return out

    def test_a_bass_piece_reads_far_lower_through_the_high_pass(self):
        with tempfile.TemporaryDirectory() as d:
            bassy = self._piece(d, "bassy.wav", 1.0, 0.02)
            tune = self._piece(d, "tune.wav", 0.3, 0.3)
            self.assertGreater(audio.lufs(bassy) - audio.small_speaker(bassy), audio.SMALL_SPEAKER_GAP)
            self.assertLess(audio.lufs(tune) - audio.small_speaker(tune), 6)

    def test_eq_turns_the_bass_down_and_keeps_time(self):
        import numpy as np
        sr = 44100
        t = np.arange(sr * 2) / sr
        low, mid = np.sin(2 * np.pi * 80 * t), np.sin(2 * np.pi * 600 * t)
        x = np.stack([low + mid, low + mid], axis=1)
        y = audio.eq(x, sr, low_shelf=(200, -18), bell=(600, 6, 4))
        self.assertEqual(y.shape, x.shape)
        spec = lambda a, hz: np.abs(np.fft.rfft(a[:, 0]))[int(hz * 2)]       # 2 s: bins are 0.5 Hz
        self.assertAlmostEqual(20 * np.log10(spec(y, 80) / spec(x, 80)), -18 / (1 + (80 / 200) ** 2) + 6 * np.exp(-0.5 * (np.log2(80 / 600) / 2) ** 2), delta=0.3)
        self.assertAlmostEqual(20 * np.log10(spec(y, 600) / spec(x, 600)), 6 - 18 / 10, delta=0.3)
        # zero-phase: the mid tone's peaks stay where they were
        self.assertGreater(np.corrcoef(y[:, 0] - 0, low * 10 ** (-15.4 / 20) + mid * 10 ** (4.2 / 20))[0, 1], 0.99)
        mono = audio.eq(low + mid, sr, low_shelf=(200, -18))
        self.assertEqual(mono.shape, (sr * 2,))

    def test_check_warns_on_mostly_bass_music_without_failing(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            self._piece(d, "bassy.mp3", 1.0, 0.02)
            self._piece(d, "tune.mp3", 0.3, 0.3)
            adv = os.path.join(d, "adventure.json")
            with open(adv, "w") as f:
                json.dump({"setting": {"music": "bassy.mp3", "music_volume": 0.3,
                                       "music_variants": [{"when": [], "music": "tune.mp3"}]}, "views": []}, f)
            warns = []
            problems = audio.check(adv, log=lambda *_: None, warnings=warns)
            self.assertEqual(problems, [])                                   # a warning, never off the table
            self.assertEqual(len(warns), 1)
            self.assertIn("bassy.mp3", warns[0])
            self.assertIn("mostly bass", warns[0])
            self.assertEqual(audio.check(adv, log=lambda *_: None), [])      # no list: not measured at all

    def test_check_warns_on_a_short_room_bed_without_failing(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            self._piece(d, "short.mp3", 0.1, 0.1)                            # 4 s, a room's bed
            self._piece(d, "intro.mp3", 0.1, 0.1)                            # 4 s, an intro scene's loop only
            adv = os.path.join(d, "adventure.json")
            with open(adv, "w") as f:
                json.dump({"setting": {"intro_scenes": [{"loop": "intro.mp3"}]},
                           "views": [{"id": "a", "ambient_audio": "short.mp3"}]}, f)
            warns = []
            audio.check(adv, log=lambda *_: None, warnings=warns)
            self.assertEqual(len(warns), 1)
            self.assertIn("short.mp3", warns[0])
            self.assertIn("room bed", warns[0])


if __name__ == "__main__":
    unittest.main()


def test_steady_turns_down_a_bump_and_leaves_the_rest():
    import numpy as np
    from advkit import audio
    sr = 8000
    x = np.random.default_rng(0).standard_normal(sr * 10) * 0.05
    x[sr * 4:sr * 5] *= 5                                  # a 14 dB groan for one second
    y = audio.steady(x, sr, over_db=4)
    lvl = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()))
    assert lvl(y[sr * 4 + 2000:sr * 5 - 2000]) - lvl(y[:sr * 3]) < 7
    assert abs(lvl(y[:sr * 2]) - lvl(x[:sr * 2])) < 0.5


def test_joined_lays_takes_end_to_end_at_one_level():
    import numpy as np
    from advkit import audio
    sr = 8000
    a = np.ones(sr * 3) * 0.1
    b = np.ones(sr * 3) * 0.4
    y = audio.joined([a, b], sr, crossfade=1.0)
    assert len(y) == sr * 5
    assert abs(y[-10:].mean() - 0.1) < 1e-6


def test_master_keeps_a_loop_starting_on_its_first_sample(tmp_path):
    import numpy as np, wave
    from advkit import audio
    sr = 44100
    t = np.arange(sr * 2) / sr
    x = np.sin(2 * np.pi * 220 * t) * 0.3
    src = tmp_path / "s.wav"
    with wave.open(str(src), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    dst = tmp_path / "d.wav"
    audio.master(str(src), str(dst), -20, channels=2)
    y, _ = audio._load_stereo(str(dst))
    assert int(np.argmax(np.abs(y.mean(1)) > 0.01)) < 20       # no 5 ms (220 samples) of the limiter's delay


def test_regrained_plays_each_piece_forward_in_reverse_order():
    import numpy as np
    from advkit import audio
    sr = 1000
    x = np.arange(sr * 10, dtype=float)                    # a ramp: each sample says where it came from
    y = audio.regrained(x, sr, grain=2.5, crossfade=0.1)
    k = int(0.1 * sr)
    assert len(y) == len(x) - 3 * k                        # four pieces, three joins
    assert y[0] == 7500 and y[100] == 7600                 # the last piece first, played forward
    assert y[-1] == 2499                                   # the first piece last
    st = np.stack([x, x], 1)
    assert audio.regrained(st, sr).shape[1] == 2


def _calls_bed(seed=1, secs=20, sr=16000, base=600):
    """A quiet noise bed with a distinct chirp (a rising tone, its own pitch) every two seconds or so."""
    import numpy as np
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(secs * sr) * 0.01
    t = np.arange(int(0.3 * sr)) / sr
    for i, at in enumerate(np.arange(1.0, secs - 1, 2.1)):
        f0 = base + 220 * (i % 7) + 37 * i              # each chirp its own pitch
        chirp = np.sin(2 * np.pi * (f0 * t + 900 * t * t)) * np.hanning(len(t)) * 0.3
        a = int(at * sr) + int(rng.integers(0, sr // 4))
        x[a:a + len(t)] += chirp
    return x, sr


def test_calls_marks_the_frames_over_the_median():
    import numpy as np
    from advkit import audio
    x, sr = _calls_bed()
    c = audio.calls(x, sr)
    assert len(c) == len(x) // int(audio.CALL_HOP * sr)
    assert 0.02 < c.mean() < 0.3                           # the chirps, not the bed


def test_self_correlation_hears_a_bed_whose_calls_come_back():
    from advkit import audio
    x, sr = _calls_bed()
    twice = audio.joined([x, audio.regrained(x, sr)], sr)  # the round-21 re-cut: the same chirps again in a new order
    assert audio.self_correlation(twice, sr)[0] >= audio.REPEAT_CORR
    once = audio.joined([x, _calls_bed(seed=9, base=2300)[0]], sr)    # a second, different take: each chirp heard once
    assert audio.self_correlation(once, sr)[0] < audio.REPEAT_CORR
    import numpy as np
    assert audio.self_correlation(np.random.default_rng(0).standard_normal(sr * 20) * 0.01, sr)[0] < audio.REPEAT_CORR


def test_regrained_with_jitter_avoids_the_calls_and_keeps_the_length():
    import numpy as np
    from advkit import audio
    x, sr = _calls_bed()
    c = audio.calls(x, sr)
    y = audio.regrained(x, sr, grain=0.8, crossfade=0.15, jitter=0.4, seed=3, avoid=c)
    assert len(y) == len(x)
    assert np.abs(y).max() < 0.1                           # no chirp drawn into the re-cut
    assert audio.self_correlation(audio.joined([x, y], sr), sr)[0] < audio.REPEAT_CORR
    again = audio.regrained(x, sr, grain=0.8, crossfade=0.15, jitter=0.4, seed=3, avoid=c)
    assert np.array_equal(y, again)                        # seeded: the same bed every build


def _mp3_frames(n, kbps=128, rate=44100, xing=False):
    """n silent MPEG-1 layer III frame shells (a header and zeros): enough for a frame counter, no decoder needed."""
    bi = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320).index(kbps)
    ri = (44100, 48000, 32000).index(rate)
    size = 1152 // 8 * kbps * 1000 // rate
    hdr = bytes([0xFF, 0xFB, (bi << 4) | (ri << 2), 0x44])        # MPEG-1, layer III, no CRC, joint stereo
    frame = hdr + bytes(size - 4)
    out = b""
    if xing:
        out += hdr + bytes(32) + b"Info" + bytes(size - 4 - 32 - 4)
    return out + frame * n


def test_mp3_seconds_counts_frames_and_skips_tags_and_the_info_frame(tmp_path):
    p = tmp_path / "a.mp3"
    tag = b"ID3" + bytes([4, 0, 0, 0, 0, 0, 20]) + bytes(20)       # a 20-byte ID3v2 tag
    p.write_bytes(tag + _mp3_frames(100, xing=True))
    assert abs(audio.mp3_seconds(str(p)) - 100 * 1152 / 44100) < 1e-9
    q = tmp_path / "b.mp3"
    q.write_bytes(b"not audio at all")
    assert audio.mp3_seconds(str(q)) == 0.0


def test_mp3_seconds_agrees_with_ffprobe_on_a_real_clip(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("ffmpeg"):
        return
    p = tmp_path / "tone.mp3"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=440:d=2.5", "-c:a", "libmp3lame",
                    "-b:a", "96k", str(p)], check=True)
    assert abs(audio.mp3_seconds(str(p)) - audio.duration(str(p))) < 0.06
