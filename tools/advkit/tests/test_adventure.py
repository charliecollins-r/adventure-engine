import json, os, tempfile, unittest

import pytest
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit.adventure import *


def tiny():
    return {
        "id": "t", "setting": {"sounds": {"door_slam": "audio/door.mp3"}},
        "views": [{"id": "cell", "objects": ["door"], "walk_area": {"points": [[10, 20], [30.5, -4], [1e3, 2]]},
                   "on_enter": [M("The cell. Again.")]}],
        "objects": [obj("door", "Door", "Steel.", 10, 10, 100, 200, [
            I("look", M("Riveted steel, painted green. Café-green.", voice="door_look")),
            *same_as(I("hand", DLG("\"Out?\"", [CH("Yes.", [M("The door bangs shut behind me."), VIEW("yard", at=(480, 600))]),
                                              CH("No.", [M("Fine.", sfx="door_slam")])]), [F("morning")]), "talk"),
            I("use_item", [M("I slide the stamps through.", sfx="slot_clank"), REM("stamps"), SCORE("bribe", 3)],
              [ANY(F("morning"), HAS("stamps"))], item="stamps"),
        ])],
        "combinations": [combo("a", "b", "c", "Tied.", then=[M("The door bangs shut, somewhere.")])],
        "phases": [{"id": "p", "on_enter": [IF([NF("seen")], [M("First time."), SF("seen")], [M("Again.")])]}],
    }


class HelperShapes(unittest.TestCase):
    def test_effects_and_conditions(self):
        self.assertEqual(SF("x"), {"type": "set_flag", "flag": "x", "value": "true"})
        self.assertEqual(IF([F("a")], [SHOW("o")])["type"], "conditional_effect")
        self.assertNotIn("else", IF([F("a")], [SHOW("o")]))
        self.assertEqual(DIE("T", "R")["result"], "lose")
        self.assertEqual(WIN("T", "R", voice="v.mp3")["voice"], "v.mp3")
        self.assertEqual(VIEW("y", at=(1, 2))["at"], {"x": 1, "y": 2})
        self.assertEqual(ALL(F("a"), HAS("b"))["conditions"][1], {"type": "has_item", "item": "b"})
        p = pose("gus_kneel", 3, [SF("done")])
        self.assertEqual([e["type"] for e in p], ["start_hiding", "show_object", "delay_then"])
        self.assertEqual(p[2]["effects"][-1]["flag"], "done")
        pp = play_pose("tilly_ride", 6, also=["pepper_gone"], then=[SF("rode")])
        self.assertEqual(pp, {"type": "play_pose", "object": "tilly_ride", "seconds": 6, "also": ["pepper_gone"],
                              "then": [SF("rode")]})
        seq = play_pose(steps=[("climb", 0.75), ("sit", 5)], hide_player=False)
        self.assertEqual(seq["steps"][1], {"object": "sit", "seconds": 5})
        self.assertIs(seq["hide_player"], False)
        with self.assertRaises(ValueError):
            play_pose("a", 1, steps=[("b", 1)])
        # instead_of (hidden for the pose, back after) and a sound on a step, instead of hand-timed delays
        peek = play_pose(steps=[("peek", 0.3), ("peek_b", 0.5, "mrrp")], hide_player=False, instead_of=["loaf"])
        self.assertEqual(peek["steps"], [{"object": "peek", "seconds": 0.3}, {"object": "peek_b", "seconds": 0.5, "sound": "mrrp"}])
        self.assertEqual(peek["instead_of"], ["loaf"])
        self.assertEqual(play_pose("lid", 0.8, sound="creak")["steps"], [{"object": "lid", "seconds": 0.8, "sound": "creak"}])
        # a step carries its deeds: effects as it shows, or at_frame frames in (tuple, pose_step() or a dict)
        deed = [{"type": "hide_object", "object": "magnet"}]
        want = {"object": "reach", "seconds": 1.2, "effects": deed, "at_frame": 3}
        self.assertEqual(play_pose(steps=[("reach", 1.2, None, deed, 3)])["steps"], [want])
        self.assertEqual(play_pose(steps=[pose_step("reach", 1.2, effects=deed, at_frame=3)])["steps"], [want])
        self.assertEqual(play_pose("reach", 1.2, effects=deed, at_frame=3)["steps"], [want])
        self.assertEqual(play_pose(steps=[dict(want), ("sit", 2)])["steps"][1], {"object": "sit", "seconds": 2})
        with self.assertRaises(ValueError):
            pose_step("reach", 1, at_frame=2)

    def test_chain_nests_each_step_in_the_last(self):
        grab = {"type": "play_pose", "steps": [{"sprite_set": "grab", "seconds": 0.6}]}
        up = TRAVERSE([(0, 0), (10, -10)], 0.6, "rope")
        down = TRAVERSE([(10, -10), (10, 200)], 1.0, "rope")
        c = CHAIN(grab, up, down, then=[VIEW("reef")])
        self.assertEqual(c, {**grab, "then": [{**up, "then": [{**down, "then": [VIEW("reef")]}]}]})
        self.assertNotIn("then", grab)                       # the steps given are not changed
        self.assertNotIn("then", CHAIN(grab))
        with self.assertRaises(ValueError):
            CHAIN({**grab, "then": []}, up)
        with self.assertRaises(ValueError):
            CHAIN(M("Not a move."))

    def test_lie_down(self):
        # the way into a hiding pose: steps like play_pose's, then once he is in it, at where he gets up
        e = lie_down("lying", [("sit", 0.6, "creak"), ("swing", 0.4)], then=[SF("eyes_shut")], at=(300, 610, "down"))
        self.assertEqual(e, {"type": "start_hiding", "object": "lying", "at": {"x": 300, "y": 610, "facing": "down"},
                             "steps": [{"object": "sit", "seconds": 0.6, "sound": "creak"}, {"object": "swing", "seconds": 0.4}],
                             "then": [SF("eyes_shut")]})
        self.assertEqual(steps_seconds(e), 1.0)
        # bare: just start_hiding; dict steps and a dict at pass through
        self.assertEqual(lie_down(), {"type": "start_hiding"})
        d = lie_down("crouch", [{"object": "duck", "seconds": 0.3}], at={"x": 1, "y": 2})
        self.assertEqual(d["steps"], [{"object": "duck", "seconds": 0.3}])
        self.assertEqual(d["at"], {"x": 1, "y": 2})
        self.assertNotIn("then", d)
        self.assertEqual(lie_down("p", at=(5, 6))["at"], {"x": 5, "y": 6})
        with self.assertRaises(ValueError):
            lie_down("lying", [("sit", 0)])
        self.assertEqual(steps_seconds(play_pose("a", 2)), 2)
        self.assertEqual(steps_seconds(START_HIDING), 0)

    def test_message_tags(self):
        self.assertEqual(M("x", voice="audio/voice/x.mp3")["voice"], "audio/voice/x.mp3")
        self.assertEqual(M("x", voice="x")["_voice"], "x")
        self.assertEqual(M("x", sfx="clank")["_sfx"], "clank")
        self.assertEqual(M("x", style="radio")["style"], "radio")

    def test_interaction_rules(self):
        self.assertEqual(I("look", M("x"))["when"], [])
        with self.assertRaises(ValueError):
            I("use_item", M("x"))
        with self.assertRaises(ValueError):
            obj("o", "O", "d", 900, 10, 100, 10)            # off the canvas
        o = obj("o", "O", "d", 480, 600, 50, 50, sprite=sprite("sprites/o.png", 10, 10), walk_to=(1, 2, "left"))
        self.assertEqual(o["walk_to"], {"x": 1, "y": 2, "facing": "left"})

    def test_same_as_copies_independently(self):
        a, b = same_as(I("hand", DLG("p", [CH("c", [SF("x")])]), [F("m")]), "talk")
        self.assertEqual((a["verb"], b["verb"]), ("hand", "talk"))
        self.assertEqual(a["then"], b["then"])
        b["then"][0]["choices"][0]["then"].append(SF("y"))
        self.assertEqual(len(a["then"][0]["choices"][0]["then"]), 1)

    def test_patch_fails_loudly(self):
        xs = [{"v": 1}, {"v": 2}]
        self.assertEqual(patch(xs, lambda x: x["v"] == 2, lambda x: x.update(v=3)), 1)
        with self.assertRaises(ValueError):
            patch(xs, lambda x: x["v"] == 99, lambda x: None, what="the toilet patch")


class CuePass(unittest.TestCase):
    def test_cues_tags_and_report(self):
        s = tiny()
        cues = Cues().add(says("bangs shut"), "door_slam").add(shows("never_shown"), "padlock")
        with self.assertRaises(ValueError) as e:
            cues.apply(s, voice_dir="audio/voice")
        self.assertIn("padlock", str(e.exception))

        s = tiny()
        rep = Cues().add(says("bangs shut"), "door_slam").add(shows("never_shown"), "padlock").apply(
            s, voice_dir="audio/voice", strict=False)
        self.assertEqual(rep["unmatched"], ["padlock"])
        # 2 choices x (hand, talk) say "bangs shut" in the dialogue + 1 in the combination
        self.assertEqual(rep["hits"]["door_slam"], 3)
        self.assertEqual(rep["sfx_tags"], 3)   # "Fine." on hand and talk, the stamps line
        self.assertEqual(rep["voice_tags"], 1)

        door = s["objects"][0]
        look = door["interactions"][0]["then"]
        self.assertEqual(look[0]["voice"], "audio/voice/door_look.mp3")
        yes = door["interactions"][1]["then"][0]["choices"][0]["then"]
        self.assertEqual([e["type"] for e in yes], ["message", "play_sound", "set_view"])
        use = door["interactions"][3]
        self.assertEqual(use["then"][1], {"type": "play_sound", "sound": "slot_clank"})
        self.assertEqual(len(use["when"]), 1)     # conditions untouched
        self.assertEqual(s["combinations"][0]["then"][1]["sound"], "door_slam")
        self.assertNotIn("_sfx", dumps(s))

    def test_voice_tag_needs_dir(self):
        with self.assertRaises(ValueError):
            Cues().apply({"objects": [obj("o", "O", "d", 0, 0, 1, 1, [I("look", M("x", voice="k"))])]})

    def test_conditions_are_never_cued(self):
        s = {"objects": [obj("o", "O", "d", 0, 0, 1, 1, [I("look", [M("hi")], [F("x")])])]}
        rep = Cues().add(effect_is("flag_is", flag="x"), "nope").apply(s, strict=False)
        self.assertEqual(rep["unmatched"], ["nope"])


class JsonFormat(unittest.TestCase):
    def test_canonical_format(self):
        s = tiny()
        Cues().apply(s, voice_dir="audio/voice")
        txt = dumps(s)
        self.assertTrue(txt.endswith("}\n"))
        self.assertIn("[10, 20]", txt)
        self.assertIn("[30.5, -4]", txt)
        self.assertIn("[1000.0, 2]", txt)
        self.assertIn("Café-green", txt)                  # ensure_ascii False
        self.assertIn('\n  "id": "t"', txt)                # indent 2
        self.assertEqual(json.loads(txt), s)               # still the same data

    def test_untranslated_tag_refused(self):
        with self.assertRaises(ValueError):
            dumps({"x": [M("a", sfx="b")]})

    def test_write_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_json({"a": [[1, 2]], "b": "é"}, os.path.join(d, "sub", "adventure.json"))
            self.assertEqual(open(p, encoding="utf-8").read(), '{\n  "a": [\n    [1, 2]\n  ],\n  "b": "é"\n}\n')


class ObjectFallbacks(unittest.TestCase):
    def test_obj_takes_fallbacks(self):
        o = obj("kroll", "Officer Kroll", "A wall in a uniform.", 10, 10, 50, 120, [I("talk", M("Move along."))],
                fallbacks={"use_item": ['"Keep your {item}, inmate."'], "hand": '"Hands off."'})
        self.assertEqual(o["fallbacks"], {"use_item": ['"Keep your {item}, inmate."'], "hand": ['"Hands off."']})
        self.assertNotIn("fallbacks", obj("o", "O", "d", 0, 0, 1, 1))

    def test_bad_fallbacks_refused(self):
        with self.assertRaises(ValueError):
            obj("o", "O", "d", 0, 0, 1, 1, fallbacks={"self": ["x"]})     # view/setting only
        with self.assertRaises(ValueError):
            obj("o", "O", "d", 0, 0, 1, 1, fallbacks={"use_item": []})

    def test_fallback_line_with_react(self):
        # the Marguerite's first-room panel round 2: Teo looks at a held item as Ida's line is said
        line = {"text": "Teo glances at it.", "react": {"object": "teo", "frames": [3, 0], "fps": 4}}
        o = obj("teo", "Teo", "d", 0, 0, 1, 1, fallbacks={"use_item": [line]})
        self.assertEqual(o["fallbacks"]["use_item"], [line])
        with self.assertRaises(ValueError):
            obj("o", "O", "d", 0, 0, 1, 1, fallbacks={"use_item": [{"text": "x", "wave": 1}]})


if __name__ == "__main__":
    unittest.main()


# ── staged moments and the smaller effect helpers ──────────────────────────────────────────────────────────────
def test_seq_and_beat():
    s = SEQ(BEAT(M("A.", voice="audio/voice/a.mp3")), BEAT([SF("b")], after_voice=True, wait=0.4), in_view=True)
    assert s == {"type": "sequence", "in_view": True, "beats": [
        {"effects": [{"type": "message", "text": "A.", "voice": "audio/voice/a.mp3"}]},
        {"wait": 0.4, "after_voice": True, "effects": [{"type": "set_flag", "flag": "b", "value": "true"}]}]}
    assert "sequence" in EFFECT_TYPES
    # a sequence stays in its room unless told otherwise; in_view=False lets it follow the player
    assert SEQ(BEAT(M("A.")))["in_view"] is True
    assert SEQ(BEAT(M("A.")), in_view=False)["in_view"] is False
    assert SEQ(BEAT(M("A.")), in_view="v")["in_view"] == "v"
    # walk_effects reaches the beats (a cue pass sees lines inside a sequence)
    seen = []
    walk_effects({"x": [s]}, lambda effs: seen.extend(e["type"] for e in effs) or effs)
    assert "message" in seen and "set_flag" in seen


def test_small_effect_helpers():
    assert ZOOM((10, 20), 1.6, 2) == {"type": "camera_zoom", "focus": [10, 20], "zoom": 1.6, "seconds": 2}
    assert TRAVERSE([(1, 2), (3, 4)], 1.5, "walk") == {"type": "traverse", "path": [[1, 2], [3, 4]], "seconds": 1.5, "sprite_set": "walk"}
    assert TRAVERSE_ALONG("rope", 4, "climb", grip=24, get_on=[(1, 2)]) == {
        "type": "traverse", "along": "rope", "seconds": 4, "sprite_set": "climb", "grip": 24, "get_on": [[1, 2]]}
    assert PLAY_ANIM("x") == {"type": "play_animation", "object": "x"}
    assert PLAY_ANIM("x", frames=[2, 3], fps=6) == {"type": "play_animation", "object": "x", "frames": [2, 3], "fps": 6}
    assert ANIM("x", "none") == {"type": "set_animation", "object": "x", "value": ""}
    assert ANIM("x", "pulse") == {"type": "set_animation", "object": "x", "value": "pulse"}
    assert CUE("shake") == {"type": "visual_cue", "cue": "shake"}
    assert CLOSEUP("c.webp") == {"type": "show_closeup", "image": "c.webp"}
    assert SET_CHAR(facing="down") == {"type": "set_character", "facing": "down"}
    assert WIDGET("k") == {"type": "open_widget", "widget": "k"}
    assert DELAY(1, [], chain=True)["chain"] is True
    assert NEAR("p") == {"type": "patrol_near", "patrol": "p"}
    assert AFTER(5) == {"type": "time_after", "seconds": 5} and BEFORE(5)["type"] == "time_before"
    assert light(0.5, 0.1, 0.3, (1, 2, 3), 0.2, 0.1, 0.2, 0) == {"x": 0.5, "y": 0.1, "radius": 0.3, "color": [1, 2, 3],
                                                              "pulse_speed": 0.2, "pulse_amount": 0.1, "alpha": 0.2, "phase": 0}


class StagingHelpers(unittest.TestCase):
    def test_beat_at_voice(self):
        self.assertEqual(BEAT(SF("clink"), at_voice=4.7), {"at_voice": 4.7, "effects": [SF("clink")]})
        with self.assertRaises(ValueError):
            BEAT(SF("x"), at_voice=1, after_voice=True)

    def test_prop_and_use_and_animation(self):
        p = prop("door_open", "The door, open", 422, 478, sprite("sprites/door_open.png", 308, 225, pass_through=True),
                 visible=False, layer="floor")
        self.assertEqual(p["position"], {"x": 422, "y": 478})
        self.assertFalse(p["initially_visible"])
        self.assertEqual(p["layer"], "floor")
        self.assertNotIn("interactions", p)
        self.assertEqual(U("key", M("Click!"))["item"], "key")
        self.assertEqual(U("key", M("Click!"))["verb"], "use_item")
        o = obj("crack", "Crack", "A gap.", 1, 2, 3, 4, animation="glimmer")
        self.assertEqual(o["visual"]["animation"], "glimmer")
        self.assertNotIn("animation", obj("crack", "Crack", "A gap.", 1, 2, 3, 4)["visual"])


class DepthAt(unittest.TestCase):
    def test_both_forms_like_the_engine(self):
        vert = {"walk_area": {"depth_scale": {"far_y": 440, "far": 0.64, "near_y": 712, "near": 1}}}
        self.assertAlmostEqual(depth_at(vert, 440), 0.64)
        self.assertAlmostEqual(depth_at(vert, 576), 0.82)
        self.assertAlmostEqual(depth_at(vert, 900), 1.0)            # held beyond near_y
        line = {"depth_scale": {"far_at": [520, 380], "near_at": [80, 560], "far": 0.75, "near": 1.337}, "scale": 2}
        self.assertAlmostEqual(depth_at(line, 380, 520), 1.5)
        self.assertAlmostEqual(depth_at(line, 560, 80), 2.674)
        scn = {"views": [{"id": "attic", **vert}]}
        self.assertAlmostEqual(depth_at((scn, "attic"), 700), 0.64 + 260 / 272 * 0.36)
        self.assertEqual(depth_at({"walk_area": {}}, 500), 1)


class SpriteFile(unittest.TestCase):
    def test_reads_the_frame_size_from_the_picture(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sprites"))
            Image.new("RGBA", (1357, 548)).save(os.path.join(d, "sprites", "growth.png"))
            got = sprite_file("sprites/growth.png", columns=4, frame_rate=2, scale=0.22, root=d, filter="none")
            # the same dict (and key order) as the hand-written sprite(); a width that isn't a multiple floors
            want = sprite("sprites/growth.png", 339, 548, columns=4, frame_rate=2, scale=0.22, filter="none")
            self.assertEqual(got, want)
            self.assertEqual(list(got), list(want))
            Image.new("RGBA", (120, 90)).save(os.path.join(d, "sprites", "grid.png"))
            g = sprite_file("sprites/grid.png", columns=3, rows=2, root=d)
            self.assertEqual((g["frame_width"], g["frame_height"], g["rows"]), (40, 45, 2))
            with self.assertRaises(FileNotFoundError):
                sprite_file("sprites/missing.png", root=d)
            with self.assertRaises(ValueError):
                sprite_file("sprites/grid.png", columns=0, root=d)


class Sheet(unittest.TestCase):
    """save_sheet() writes a sheet and its sidecar; sheet() builds the sprite block from it, so a generator never
    holds a number an art script measured (Tilly's literals once drifted from rebuilt sheets)."""

    def test_sidecar_round_trip(self):
        import numpy as np
        from PIL import Image
        from advkit.sprites import save_sheet
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sprites"))
            cell = np.zeros((561, 340, 4), np.uint8)
            meta = save_sheet([cell] * 18, os.path.join(d, "sprites", "tug.png"), frame_rate=6, scale=0.4,
                              anchor=(512.26, 640), loop=False)
            self.assertEqual(meta, {"file": "sprites/tug.png", "frame_width": 340, "frame_height": 561, "columns": 18,
                                    "rows": 1, "frame_rate": 6, "scale": 0.4, "anchor": [512.3, 640.0], "loop": False})
            self.assertEqual(Image.open(os.path.join(d, "sprites", "tug.png")).size, (6120, 561))
            block = sheet("sprites/tug.png", root=d)
            self.assertEqual(block, sprite("sprites/tug.png", 340, 561, columns=18, frame_rate=6, scale=0.4, loop=False))
            block, pos = sheet("sprites/tug.png", root=d, at=True, scale=0.5)
            self.assertEqual((block["scale"], pos), (0.5, {"x": 512, "y": 640}))
            # rows of cells: one row per mouth shape
            meta = save_sheet([[cell[:10, :20]] * 3] * 2, os.path.join(d, "sprites", "talk.png"))
            self.assertEqual((meta["columns"], meta["rows"]), (3, 2))
            with self.assertRaises(ValueError):
                save_sheet([cell, cell[:10]], os.path.join(d, "sprites", "bad.png"))
            with self.assertRaises(FileNotFoundError):
                sheet("sprites/none.png", root=d)
            with self.assertRaises(ValueError):
                sheet("sprites/talk.png", root=d, at=True)   # no anchor in its sidecar


class OneHero(unittest.TestCase):
    def test_pose_names_its_sprite_and_bare_poses_finds_the_rest(self):
        from advkit.adventure import pose, hero_pose, bare_poses
        self.assertEqual(pose("gus_kneel", 3, one_hero=True)[0], {"type": "start_hiding", "object": "gus_kneel"})
        self.assertEqual(pose("gus_kneel", 3)[0], {"type": "start_hiding"})        # the default is unchanged
        self.assertEqual(hero_pose("gus_talk"), [{"type": "start_hiding", "object": "gus_talk"},
                                                 {"type": "show_object", "object": "gus_talk"}])
        tree = {"objects": [{"interactions": [{"then": pose("gus_a", 1)}, {"then": pose("gus_b", 1, one_hero=True)},
                                              {"then": [DELAY(1, pose("cat_jump", 1))]}]}]}
        self.assertEqual(bare_poses(tree, "gus_"), ["gus_a"])
        self.assertEqual(bare_poses(tree), ["gus_a", "cat_jump"])


class AnswersLike(unittest.TestCase):
    def test_copies_the_object_already_answers_are_left_out(self):
        own = [I("look", M("Dunleavy, rested."), [F("bribed")]),
               I("look", M("Dunleavy, on his phone."), [F("knows_debt"), NF("bribed")])]
        bars = [I("look", M("Pay somebody off?"), [ALL(F("bribed", "true"))]),   # the same as own #0: dead
                I("look", M("Rested and smug."), [F("bribed"), F("night")]),        # a superset of own #0: dead
                I("look", M("Bars."), [ANY(F("bribed"), F("night"))]),             # any_of is opaque: kept
                I("hand", M("Done?")),
                I("hand", M("Done, I said.")),                                    # after an unconditional hand: dead
                I("use_item", M("Soap?"), item="soap"),
                I("use_item", M("A mirror?"), item="mirror")]
        out = answers_like(own, bars)
        said = [i["then"][0]["text"] for i in out]
        self.assertEqual(said, ["Dunleavy, rested.", "Dunleavy, on his phone.", "Bars.", "Done?", "Soap?", "A mirror?"])
        out[3]["then"][0]["text"] = "changed"
        self.assertEqual(bars[3]["then"][0]["text"], "Done?")   # deep copies

    def test_shadows_and_drop_shadowed(self):
        self.assertTrue(shadows(I("look", M("a")), I("look", M("b"), [F("x")])))
        self.assertFalse(shadows(I("look", M("a"), [F("x")]), I("look", M("b"))))
        self.assertFalse(shadows(I("look", M("a")), I("talk", M("b"))))
        self.assertTrue(shadows({"verb": "look", "when": [{"type": "flag_is", "flag": "x"}]}, I("look", M("b"), [F("x")])))
        self.assertFalse(shadows(I("use_item", M("a"), item="p"), I("use_item", M("b"), item="q")))
        its = [I("look", M("a"), [F("x")]), I("look", M("b"), [F("x")]), I("look", M("c"))]
        self.assertEqual([i["then"][0]["text"] for i in drop_shadowed(its)], ["a", "c"])


def test_after_line_waits_for_the_voice_or_the_reading_time():
    """after_line: a middle beat of a SEQ waits for the beat before's line, its take when voiced, else its reading time."""
    from advkit.adventure import after_line, M, SF
    from advkit.voice import reading_seconds
    said = M("Getting warmer!", voice="audio/voice/warm.mp3")
    assert after_line(said, SF("x")) == {"after_voice": True, "wait": 0.4, "effects": [SF("x")]}
    quiet = M("Getting warmer!")
    assert after_line(quiet, SF("x"), voices={"Getting warmer!": "audio/voice/warm.mp3"})["after_voice"] is True
    b = after_line(quiet, SF("x"), gap=0.5)
    assert "after_voice" not in b and b["wait"] == round(reading_seconds("Getting warmer!") + 0.5, 1)


def test_card_counts_and_fill_made_stats():
    """The About panel's numbers counted from the game: deaths by distinct card, points, voiced lines; placeholders
    in made_stats replaced, the builder's own words kept."""
    from advkit.adventure import card_counts, fill_made_stats, deaths
    die = lambda t: {"type": "game_over", "result": "lose", "title": t, "reason": "Oops."}
    s = {"setting": {"max_score": 12},
         "views": [{"id": "a_room", "objects": ["x"], "background_file": "backgrounds/a.png"},
                   {"id": "b_room", "objects": ["y"], "background_file": "backgrounds/b.png"}],
         "objects": [{"id": "x", "interactions": [{"verb": "hand", "then": [die("Zap"), die("Zap"), M("Hot.", voice="v.mp3")]}]},
                     {"id": "y", "interactions": [{"verb": "hand", "then": [die("Splat"), M("Cold.")]}]}],
         "metadata": {"made_stats": [{"n": "DEATHS", "label": "ways to die"}, {"n": "VOICED", "label": "VOICED_LABEL"},
                                     {"n": "MAX_SCORE", "label": "points"}]}}
    assert deaths(s) == {"Zap", "Splat"} and deaths(s, "a_") == {"Zap"}
    c = card_counts(s)
    assert (c["DEATHS"], c["MAX_SCORE"], c["VOICED_ALL"], c["PAINTINGS"]) == (2, 12, 1, 2)
    fill_made_stats(s, {"VOICED_LABEL": "lines voiced"})
    assert s["metadata"]["made_stats"] == [{"n": "2", "label": "ways to die"}, {"n": str(c["VOICED"]), "label": "lines voiced"},
                                           {"n": "12", "label": "points"}]


def test_fade_changes_the_room_inside_the_hold():
    cue, delay = FADE([VIEW("lane")])
    assert cue == {"type": "visual_cue", "cue": "fade_to_black", "seconds": 0.45, "hold": 0.5, "fade_back": 0.7}
    assert delay["type"] == "delay_then" and delay["effects"] == [VIEW("lane")]
    assert cue["seconds"] < delay["seconds"] < cue["seconds"] + cue["hold"]   # the change lands in the black
    assert FADE([], seconds=1.0)[1]["seconds"] == 1.1


def test_warned_kills_only_on_the_second_try():
    die = [DIE("Swept Away", "The brook won.")]
    pairs = WARNED("brook_warned", [M("Too quick for me.")], die, when=[HAS("boat")])
    assert pairs[0] == (die, [HAS("boat"), F("brook_warned")])            # deadly one first: first match wins
    assert pairs[1] == ([SF("brook_warned"), M("Too quick for me.")], [HAS("boat")])
    a, b = WARNED("brook_warned", [M("Too quick.")], die, verb="use_item", item="pin")
    assert (a["verb"], a["item"], a["when"], a["then"]) == ("use_item", "pin", [F("brook_warned")], die)
    assert b["then"][0] == SF("brook_warned") and b["when"] == []


def test_creature_answers_in_place_flees_and_comes_back():
    on_enter = {}
    rest = sprite("sprites/coati.png", 19, 20, columns=3, frame_rate=4, scale=2.0, flip=True, sequence=[0, 0, 1])
    run = sprite("sprites/coati_walk.png", 19, 20, columns=4, frame_rate=6, scale=2.0, flip=True)
    c, r = creature("ruin_coati", "Coati", "A coati.", (520, 482), "Ringed tail up.", "It trots off.",
                    [M("It ignores me."), SF("x")], rest, on_enter=on_enter,
                    flee=([(600, 470), (1010, 470)], 4.0, "right"), fly=run)
    assert c["position"] == {"x": 520, "y": 482} and c["sprite"] is rest
    assert c["look_range"] is False and c["walk_to"] is False
    look, hand, talk = c["interactions"]
    assert all(i["in_place"] for i in (look, hand, talk))
    assert look["then"] == [M("Ringed tail up.")] and talk["then"] == [M("It ignores me."), SF("x")]
    assert hand["then"] == [M("It trots off."), HIDE("ruin_coati"), SHOW("ruin_coati_run"),
                            MOVE_OBJ("ruin_coati_run", [(600, 470), (1010, 470)], 4.0, facing="right", hide_at_end=True)]
    assert r["id"] == "ruin_coati_run" and r["initially_visible"] is False and r["sprite"] is run
    # the room puts it back, facing the way its sheet is flipped
    assert on_enter == {"ruin": [SHOW("ruin_coati"), MOVE_OBJ("ruin_coati", [(520, 482)], 0, facing="left"),
                                 HIDE("ruin_coati_run"), MOVE_OBJ("ruin_coati_run", [(520, 482)], 0, facing="left")]}


def test_creature_that_stays_or_stays_shown_adds_no_visibility():
    on_enter = {}
    (frog,) = creature("aguada_hill_frog", "Frog", "A frog.", (300, 500), "Red eyes.", "Peep.", "Peep.",
                       sprite("sprites/frog.png", 9, 6), on_enter=on_enter, fx=[SOUND("audio/peep.mp3")])
    assert on_enter == {} and frog["interactions"][1]["then"] == [M("Peep."), SOUND("audio/peep.mp3")]
    (bf,) = creature("aguada_hill_morpho", "Morpho", "Blue.", (312, 364), "Blue.", "Gone up.", "Shh.",
                     sprite("sprites/morpho.png", 11, 7), on_enter=on_enter, room="aguada_hill",
                     flee=([(340, 300), (350, -40)], 2.2, "right"), hide=False)
    assert "hide_at_end" not in bf["interactions"][1]["then"][-1]          # flies off the frame, stays shown
    assert list(on_enter) == ["aguada_hill"]


def test_creature_stateless_leaves_and_enters_with_no_effects():
    rest = sprite("sprites/coati.png", 19, 20, columns=3, frame_rate=4, scale=2.0, flip=True)
    run = sprite("sprites/coati_walk.png", 19, 20, columns=4, frame_rate=6, scale=2.0, flip=True)
    objs = creature("ruin_coati", "Coati", "A coati.", (520, 482), "Ringed tail up.", "It trots off.", "Nothing.",
                    rest, flee=([(600, 470), (1010, 470)], 4.0, "right"), fly=run, stateless=True,
                    enter=([(1010, 476)], 3.0, "left"))
    assert len(objs) == 1                                            # no `_run` prop
    (c,) = objs
    assert c["leave"] == {"path": [[600, 470], [1010, 470]], "seconds": 4.0, "facing": "right", "sprite": run}
    assert c["enter"] == {"path": [[1010, 476]], "seconds": 3.0, "facing": "left", "sprite": run}
    # nothing in the game's state: the Hand only says its line
    assert c["interactions"][1]["then"] == [M("It trots off.")]
    own = creature("x_bird", "Bird", "A bird.", (100, 300), "L.", "H.", "T.", rest, stateless=True,
                   enter=([(-40, 200)], 1.0, "right", run))
    assert own[0]["enter"]["sprite"] is run and "leave" not in own[0]


def test_creature_group_leaves_together():
    rest = sprite("sprites/peccary.png", 26, 20)
    a, = creature("pool_peccary", "Peccaries", "P.", (668, 563), "L.", "They trot off.", "T.", rest,
                  flee=([(700, 530)], 1.8, "right"), stateless=True, group=("pool_peccary", "pool_peccary2"))
    assert a["leave"]["with"] == ["pool_peccary2"]                   # itself left out
    lone, = creature("x_bird", "Bird", "B.", (1, 2), "L", "H", "T", rest, flee=([(0, 0)], 1, "left"), stateless=True)
    assert "with" not in lone["leave"]
    with pytest.raises(ValueError):                                  # a group needs a way to go, and the engine's leave
        creature("x_bird", "Bird", "B.", (1, 2), "L", "H", "T", rest, stateless=True, group=("x_bird", "y"))
    with pytest.raises(ValueError):
        creature("x_bird", "Bird", "B.", (1, 2), "L", "H", "T", rest, on_enter={}, flee=([(0, 0)], 1, "left"), group=("y",))


def test_creature_enter_needs_stateless_and_state_mode_needs_on_enter():
    rest = sprite("sprites/frog.png", 9, 6)
    with pytest.raises(ValueError):
        creature("a_frog", "Frog", "F.", (1, 2), "L", "H", "T", rest, on_enter={}, enter=([(0, 0)], 1, "left"))
    with pytest.raises(ValueError):
        creature("a_frog", "Frog", "F.", (1, 2), "L", "H", "T", rest)


def test_move_obj_size_grows_a_run():
    d = MOVE_OBJ("launch", [(430, 410)], 2.0, facing="right", size=(0.25, 1))
    assert d["size"] == [0.25, 1.0]
    assert "size" not in MOVE_OBJ("cat", [(1, 2)], 1.0)


def test_item_fallback_pool_and_thin_pools():
    from advkit.adventure import item, pocket, thin_pools, POOL_LINES
    one = pocket("lighter", "Lighter", "A Zippo.", "lighter", "Dry.", fallback="Sparks won't do anything there.")
    assert one["fallback"] == ["Sparks won't do anything there."]
    many = item("machete", "Machete", "A blade.", "Steel.", fallback=("Not that.", "Save the edge.", "No."))
    assert many["fallback"] == ["Not that.", "Save the edge.", "No."]
    assert "fallback" not in item("rope", "Rope", "Rope.", "Rope.")
    adv = {"items": [one, many], "setting": {"fallbacks": {"use_item": ["Nope."], "empty": {"look": ["Dirt."]}}},
           "views": [{"id": "crash", "fallbacks": {"talk": ["a", "b", "c"]}}]}
    assert POOL_LINES == 3
    assert thin_pools(adv) == ["items.lighter.fallback: 1 line", "setting.fallbacks.use_item: 1 line"]
    assert thin_pools(adv, min_lines=4) == ["items.lighter.fallback: 1 line", "items.machete.fallback: 3 lines",
                                            "setting.fallbacks.use_item: 1 line", "views.crash.fallbacks.talk: 3 lines"]
