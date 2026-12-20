"""advkit.runbook: a declaration becomes masks, true-size references and a runbook; done steps drop out."""
import json, os, tempfile, unittest
import numpy as np
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import runbook as R
from advkit import voice
from advkit.adventure import M, I, obj, H


def scene(root):
    """A tiny adventure folder: a 192x144 painting, a hero sheet, an adventure.json with voiced and silent lines."""
    os.makedirs(os.path.join(root, "backgrounds"))
    os.makedirs(os.path.join(root, "sprites"))
    os.makedirs(os.path.join(root, "audio", "voice"))
    os.makedirs(os.path.join(root, "scripts"))
    Image.new("RGB", (192, 144), (40, 80, 120)).save(os.path.join(root, "backgrounds", "room.png"))
    hero = np.zeros((40, 20, 4), np.uint8); hero[...] = (200, 50, 50, 255)
    Image.fromarray(hero, "RGBA").save(os.path.join(root, "sprites", "hero.png"))
    scn = {"setting": {}, "character": {"scale": 1.0, "sprite_sets": {"idle": {"file": "sprites/hero.png",
           "frame_width": 20, "frame_height": 40}}, "default_sprite_set": "idle"},
           "views": [{"id": "room", "background_file": "backgrounds/room.png", "objects": ["door"],
                      "hints": [H("Try the door.", nudge="Hmm. That door.")]}],
           "objects": [obj("door", "Door", "A door.", 10, 10, 50, 100, [
               I("look", M("An old door.", voice="audio/voice/door.mp3")),
               I("hand", M("Locked tight.")), I("talk", M("Locked tight.")), I("move", M("Not without a key."))])]}
    json.dump(scn, open(os.path.join(root, "adventure.json"), "w"))
    json.dump({"Not without a key.": "audio/voice/nokey.mp3"}, open(os.path.join(root, "audio/voice/voices.json"), "w"))
    return scn


SPEC = {
    "title": "Room: what's left",
    "intro": "Two pictures and the silent lines.",
    "steps": [
        {"id": "door_edit", "title": "Repaint the door", "why": "It is plain.", "tool": "Gemini",
         "attach": [{"label": "The room with the door masked", "path": "backgrounds/edit_masks/door.png",
                     "mask": {"base": "backgrounds/room.png", "boxes": [[10, 20, 30, 60]], "grow": 2}},
                    {"label": "The hero at his true size", "path": "sprites/raw/ref_door.png",
                     "ref": {"view": "room", "at": [100, 600], "crop": [0, 0, 480, 720], "zoom": 1}},
                    {"label": "Now", "path": "backgrounds/room.png", "role": "now"}],
         "prompt": "Repaint ONLY the magenta area: a green door.", "result": "Drop it in as backgrounds/edit_raw/door.webp.",
         "done_when": "backgrounds/edit_raw/door.webp"},
        {"id": "finished", "title": "Old ask", "prompt": "x", "result": "y", "done": True},
        {"id": "lines", "kind": "unvoiced", "title": "The silent lines", "voice": "a gruff old sailor",
         "default_cue": "gruff", "cues": {"Try the door.": "helpful"}, "batch": "r2",
         "result": "Download each take to its path, then make.py audio."},
    ],
}


class Runbook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        scene(self.root)
        self.decl = os.path.join(self.root, "scripts", "runbook.json")
        json.dump(SPEC, open(self.decl, "w"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_makes_assets_and_renders(self):
        out = os.path.join(self.root, "RUNBOOK.md")
        page = os.path.join(self.root, "out", "runbook.html")
        cards_out = os.path.join(self.root, "out", "cards.json")
        spec, steps = R.build(self.decl, md=out, html_out=page, cards_out=cards_out, log=lambda *_: None)
        self.assertEqual([s["id"] for s in steps], ["door_edit", "lines"])          # the done step dropped
        mask = np.asarray(Image.open(os.path.join(self.root, "backgrounds/edit_masks/door.png")))
        self.assertEqual(tuple(mask[40, 20]), (255, 0, 255)); self.assertEqual(tuple(mask[18, 8]), (255, 0, 255)); self.assertEqual(tuple(mask[17, 8]), (40, 80, 120))
        self.assertEqual(tuple(mask[100, 150]), (40, 80, 120))
        ref = Image.open(os.path.join(self.root, "sprites/raw/ref_door.png"))
        self.assertEqual(ref.size, (96, 144))                                       # the crop, 960x720 -> painting
        md = open(out).read()
        self.assertIn("## 1. Repaint the door", md)
        self.assertIn("![The room with the door masked](backgrounds/edit_masks/door.png)", md)
        self.assertLess(md.index("door masked"), md.index("true size"))             # attach order kept
        self.assertIn("1. [helpful] Try the door.", md)
        self.assertIn("2. [gruff] Hmm. That door.", md); self.assertIn("3. [gruff] Locked tight.", md)
        self.assertEqual(md.count("Locked tight."), 2)                              # once in the prompt, once in the takes
        self.assertNotIn("An old door.", md); self.assertNotIn("Not without a key.", md)   # voiced: own, voices.json
        self.assertIn('"take": "audio/voice/source/r2/locked_tight.mp3"', md)
        h = open(page).read()
        self.assertEqual(h.count("data:image/png;base64,"), 3)                      # two attached + one "now"
        self.assertIn(">Copy</button>", h)
        c = json.load(open(cards_out))
        self.assertEqual(c[0]["attach"][0]["role"], "attach"); self.assertEqual(c[0]["attach"][2]["role"], "now")
        self.assertTrue(all(x["needs_owner"] for x in c))
        self.assertIn("a gruff old sailor", c[1]["prompt"])

    def test_check_md_finds_drift(self):
        out = os.path.join(self.root, "RUNBOOK.md")
        R.build(self.decl, md=out, log=lambda *_: None)
        self.assertEqual(R.check_md(self.decl, out), [])                            # just built: no drift
        spec = json.load(open(self.decl)); spec["intro"] = "One picture now."
        json.dump(spec, open(self.decl, "w"))
        diff = R.check_md(self.decl, out)                                            # the declaration moved on
        self.assertTrue(any(l.startswith("+One picture now.") for l in diff))
        self.assertTrue(any(l.startswith("-Two pictures") for l in diff))

    def test_check_with_no_path_reads_the_adventure_runbook(self):
        # `runbook.py scripts/runbook.json --check` with no path used to crash (IndexError); it reads RUNBOOK.md in
        # the adventure folder (the declaration's root), not one beside the declaration in scripts/
        import contextlib, io
        md = os.path.join(self.root, "RUNBOOK.md")
        self.assertEqual(os.path.normpath(R.default_md(self.decl)), os.path.normpath(md))
        R.build(self.decl, md=md, log=lambda *_: None)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(R.main(["runbook.py", self.decl, "--check"]), 0)
        self.assertIn("up to date", out.getvalue())
        self.assertEqual(R.check_md(self.decl), [])
        spec = json.load(open(self.decl)); spec["intro"] = "One picture now."
        json.dump(spec, open(self.decl, "w"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(R.main(["runbook.py", self.decl, "--check"]), 1)          # drift, found without a path
        self.assertIn("RUNBOOK.md: DRIFT", out.getvalue())

    def test_done_when_drops_a_step(self):
        os.makedirs(os.path.join(self.root, "backgrounds/edit_raw"))
        open(os.path.join(self.root, "backgrounds/edit_raw/door.webp"), "wb").close()
        _, steps = R.build(self.decl, log=lambda *_: None)
        self.assertEqual([s["id"] for s in steps], ["lines"])

    def test_missing_picture_is_an_error(self):
        spec = R.load(self.decl)
        spec["steps"][0]["attach"].append({"label": "Missing", "path": "nowhere.png"})
        with self.assertRaises(FileNotFoundError):
            R.render_md(spec, R.open_steps(spec))

    def test_unvoiced_clip_names_are_unique(self):
        scn = {"objects": [{"interactions": [I("look", M("Hello there friend.")), I("hand", M("Hello there friend!"))]}]}
        lines = R.unvoiced_lines(scn, voices={})
        self.assertEqual([l["clip"] for l in lines], ["hello_there_friend", "hello_there_friend_2"])


    def test_end_card_narrator_part_is_the_narrators(self):
        go = {"type": "game_over", "reason": "She did it.", "voice_parts": True, "celebrate": True,
              "epilogue": [{"text": "And so it ended."}, {"text": "The narrator bows.", "narrator": True}]}
        scn = {"objects": [{"interactions": [I("hand", [go])]}]}
        hero = [l["text"] for l in R.unvoiced_lines(scn, voices={}, speaker="hero")]
        self.assertEqual(hero, ["She did it.", "And so it ended."])
        self.assertEqual([l["text"] for l in R.unvoiced_lines(scn, voices={}, speaker="narrator")], ["The narrator bows."])

    def test_reworded_lines_join_the_batch(self):
        # voice.py --report folded in: a line whose clip was recorded for other words needs a new take too
        scn = {"objects": [{"interactions": [
            I("look", M("The new words.", voice="audio/voice/a.mp3")),
            I("hand", M("Kept as recorded.", voice="audio/voice/b.mp3")),
            I("talk", M("Cocoa time! Down the stairs. And the rest is read.", voice="audio/voice/c.mp3"))]}]}
        voices = {"The old words.": "audio/voice/a.mp3", "Kept as recorded.": "audio/voice/b.mp3",
                  "Cocoa time! Down the stairs.": "audio/voice/c.mp3"}
        self.assertEqual([l["text"] for l in R.unvoiced_lines(scn, voices=voices)], ["The new words."])
        self.assertEqual(R.unvoiced_lines(scn, voices=voices, reworded=False), [])
        self.assertEqual(voice.stale(scn, voices), ["The new words."])   # a voiced head (c) is not reworded

    def test_pixel_art_prompts_state_the_grid(self):
        line = "480 x 270 game pixels, each a clean square block; match the attached room's pixel size exactly."
        spec = R.load(self.decl)
        self.assertIsNone(R.pixel_grid(spec))                                        # a painted game: no grid line
        self.assertNotIn("game pixels", R.step_prompt(spec, spec["steps"][0]))
        scn_path = os.path.join(self.root, "adventure.json")
        scn = json.load(open(scn_path)); scn["setting"]["pixel_art"] = {"width": 480, "height": 270}
        json.dump(scn, open(scn_path, "w"))
        spec = R.load(self.decl)
        self.assertEqual(R.pixel_grid(spec), (480, 270))
        st = spec["steps"][0]
        self.assertTrue(R.step_prompt(spec, st).endswith("Pixel grid: " + line))
        steps = R.open_steps(spec)
        R.make_assets(spec, steps, log=lambda *_: None)
        self.assertIn(line, R.render_md(spec, steps)); self.assertIn("pixel size exactly", R.render_html(spec, steps))
        self.assertIn(line, R.cards(spec, steps)[0]["prompt"])
        self.assertNotIn("game pixels", R.cards(spec, steps)[1]["prompt"])            # voice steps are left alone
        said = dict(st, prompt="A cell, 480 x 270 game pixels, square.")               # already says it: not twice
        self.assertEqual(R.step_prompt(spec, said), said["prompt"])
        self.assertEqual(R.step_prompt(spec, dict(st, pixel_grid=False)), st["prompt"])
        spec["pixel_art"] = {"width": 320, "height": 200}                              # the declaration's own wins
        self.assertIn("320 x 200 game pixels", R.step_prompt(spec, st))



class Coverage(unittest.TestCase):
    """coverage(): what is still a stand-in and has no owner step."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        scn = scene(self.root)
        os.makedirs(os.path.join(self.root, "items"))
        Image.new("RGB", (8, 8)).save(os.path.join(self.root, "items", "key.png"))
        scn["items"] = [{"id": "key", "name": "Key", "icon": "key", "icon_file": "items/key.png"},
                        {"id": "rope", "name": "Rope", "icon": "rope"}]
        scn["views"].append({"id": "cellar", "background_file": "backgrounds/standin/cellar.png", "objects": []})
        scn["objects"].append(obj("pose_reach", "Reach", "", 0, 0, 10, 10, []))
        scn["objects"][-1]["sprite"] = {"file": "sprites/standin/reach.png"}
        scn["objects"][0]["interactions"].append(I("use_item", [M("Gull!", speaker="Gull"), {"type": "play_pose", "object": "pose_reach", "seconds": 1}], item="key"))
        self.scn = scn
        self.spec = {"root": self.root, "steps": []}

    def tearDown(self):
        self.tmp.cleanup()

    def kinds(self, steps):
        return sorted((g["kind"], g["id"]) for g in R.coverage(self.scn, dict(self.spec, steps=steps)))

    def test_lists_what_has_no_owner(self):
        # the key has a real icon and the room a real painting: only the rest is listed
        self.assertEqual(self.kinds([]), [("icon", "rope"), ("painting", "cellar"), ("pose", "pose_reach"),
                                          ("voice", "Gull"), ("voice", "hero")])
        self.assertIn("covers: item:rope", R.format_coverage(R.coverage(self.scn, self.spec)))

    def test_steps_own_by_text_speaker_or_covers(self):
        steps = [{"id": "icon_rope", "title": "The rope's icon", "prompt": "x"},              # the item id in its text
                 {"id": "cellar_painting", "prompt": "x", "done_when": "backgrounds/cellar.webp"},
                 {"id": "reach", "prompt": "x", "covers": ["pose:pose_reach"]},           # named in covers
                 {"id": "lines", "kind": "unvoiced", "voice": "the hero"}]                # no speaker: the hero's
        self.assertEqual(self.kinds(steps), [("voice", "Gull")])
        steps.append({"id": "gull", "kind": "unvoiced", "speaker": "Gull", "voice": "a raspy gull"})
        self.assertEqual(self.kinds(steps), [])
        self.assertEqual(R.format_coverage([])[:17], "runbook coverage:")

    def test_unvoiced_speaker_filter_and_empty_steps_drop_out(self):
        json.dump(self.scn, open(os.path.join(self.root, "adventure.json"), "w"))
        texts = lambda sp: [l["text"] for l in R.unvoiced_lines(os.path.join(self.root, "adventure.json"), speaker=sp)]
        self.assertEqual(texts("Gull"), ["Gull!"])
        self.assertNotIn("Gull!", texts("hero"))
        self.assertIn("Locked tight.", texts("hero"))
        spec = {"root": self.root, "steps": [{"id": "g", "kind": "unvoiced", "speaker": "Gull", "voice": "v"},
                                             {"id": "nobody", "kind": "unvoiced", "speaker": "Crab", "voice": "v"}]}
        self.assertEqual([s["id"] for s in R.open_steps(spec)], ["g"])                # no line left: not an ask

    def test_unvoiced_leaves_out_a_line_another_step_lists(self):
        json.dump(self.scn, open(os.path.join(self.root, "adventure.json"), "w"))
        spec = {"root": self.root, "steps": [{"id": "own", "kind": "voice", "voice": "v", "lines": [{"clip": "c", "text": "Locked tight."}]},
                                             {"id": "rest", "kind": "unvoiced", "voice": "v"}]}
        texts = [l["text"] for l in R.voice_lines(spec, spec["steps"][1])]
        self.assertNotIn("Locked tight.", texts)


if __name__ == "__main__":
    unittest.main()
