"""advkit.runbook: the owner's art and voice runbook, made from one declaration.

Every ask of the owner must be complete the first time (CLAUDE.md, User Preferences): the pictures to attach
embedded in the order to attach them, one copy-ready prompt, and what to do with the result. Masks and true-size
references made by hand after the fact are why asks used to come in rounds. Here one declaration lists the asks; the
runbook MAKES every mask and reference it needs, drops the steps that are done, gathers every unvoiced line into one
batch of takes, and writes the runbook:

    runbook.json (an adventure's scripts/)                 python3 tools/advkit/runbook.py scripts/runbook.json
      -> masks (magenta boxes on a painting)             [--html out.html] [--md RUNBOOK.md] [--cards cards.json]
      -> true-size references (advkit.refs)
      -> RUNBOOK.md (pictures by relative path, for the repo), a self-contained HTML page (pictures embedded, a Copy
         button on every prompt: publish it or send it), and dashboard improvement cards (the review JSON's shape)

The declaration (paths are relative to the adventure folder, the folder the declaration's "root" names, default the
declaration's parent's parent: scripts/runbook.json -> the adventure):

    {"title": "Tilly: what's left for the owner",
     "intro": "One paragraph: what these are for.",
     "steps": [
       {"id": "pet_pose", "kind": "picture", "title": "A kneel-and-pet pose for Biscuit",
        "why": "Petting the cat: Tilly stands a step away with her hands behind her back.",
        "tool": "Gemini",
        "attach": [
          {"label": "The attic painting (style)", "path": "backgrounds/attic.webp"},
          {"label": "Tilly's true size beside the pouf", "path": "sprites/raw/ref_pet_biscuit.png",
           "ref": {"view": "attic", "at": [738, 652], "layers": ["biscuit_loaf"], "crop": [600, 420, 960, 712]}},
          {"label": "The close-up with the drawing masked", "path": "backgrounds/edit_masks/lid_masked.png",
           "mask": {"base": "backgrounds/chest_closeup.webp", "boxes": [[474, 120, 956, 454]]}}],
        "prompt": "Draw the girl from the third attached picture ...",
        "result": "Drop the sheet into this chat as sprites/raw/tilly_pet_raw.webp; the agent keys it ...",
        "done_when": "sprites/raw/tilly_pet_raw.webp"},
       {"id": "grandpa", "kind": "voice", "title": "Let us hear Grandpa", "voice": "a warm grandfather ...",
        "model": "Eleven v4", "lines": [{"clip": "grandpa_chest", "cue": "calling up the stairs",
                                         "text": "Every good puzzle has a treasure chest, Tilly!"}],
        "result": "..."},
       {"id": "silent", "kind": "unvoiced", "title": "Her remaining silent lines", "voice": "Tilly (Aspyn) ...",
        "adventure": "adventure.json", "default_cue": "cheerful", "cues": {"exact text": "cue"},
        "skip": ["text to leave silent"], "batch": "r12", "result": "..."}]}

Step kinds: "picture" (attach + prompt), "voice" (a list of lines, rendered as one prompt with a cue per line and a
takes block to paste into scripts/voice_takes.json), "unvoiced" (the same, with the lines found in the adventure:
every unique spoken text with no recording, plus the lines advkit.voice --report calls reworded, whose clip says
old words; "reworded": false leaves those out). A step whose `done_when` file exists (or "done":
true) is left out: the runbook is always what's LEFT. An attachment with `mask` or `ref` is (re)made at `path`
before rendering; one with neither must already exist (render() raises, naming it, so a runbook never ships a
missing picture). `role: "now"` marks a picture shown for context (the game as it is), not attached.

Pixel-art games (`setting.pixel_art` in the adventure, or "pixel_art": {"width", "height"} in the declaration): every
picture step's prompt ends by stating the grid, "<W> x <H> game pixels, each a clean square block; match the attached
room's pixel size exactly" (a picture painted on another pixel size is refused at install: advkit.pixgrid.same_grid).
A step can opt out with "pixel_grid": false.

Python: build(spec_path) -> (spec, steps); render_md / render_html / cards(steps). Needs Pillow (masks, refs).

Coverage: coverage(adventure, runbook) lists what the generator declares that is still a stand-in (or missing) and that
no step asks the owner for: an item with no icon picture of its own, a play_pose sprite, a speaker with lines but no
voice step, a room still on a stand-in painting. A thing is real when its file exists and is not a stand-in (a path
with "standin" or "placeholder" in it). A step owns a thing when its "covers" names it ("item:<id>", "pose:<object>",
"voice:<speaker>", "painting:<view>"; "voice:hero" for the hero's lines), or when the step's text names it: the
item's id or icon path, the pose object's id or file, the view's id or painting path; a voice step owns the hero's
lines unless it has a "speaker" (then that speaker's), and also any speaker whose lines it lists or whose name its
title or voice gives. Done steps count (the asset arrived; wiring it in is the agent's). A "voice" step can name its
`speaker`; an "unvoiced" step with a `speaker` gathers only that speaker's lines (the hero: no `speaker`).

    python3 tools/advkit/runbook.py --coverage scripts/runbook.json [adventure.json] [--strict]   # exit 1 under --strict
    python3 tools/advkit/runbook.py scripts/runbook.json --check RUNBOOK.md   # exit 1 if RUNBOOK.md has drifted
    python3 tools/advkit/runbook.py scripts/runbook.json --check              # the same: RUNBOOK.md in the adventure folder
"""
import base64
import html
import json
import mimetypes
import os
import re
import sys

__all__ = ["load", "check_md", "make_assets", "open_steps", "pixel_grid", "step_prompt", "unvoiced_lines", "voice_lines", "render_md", "render_html", "cards",
           "build", "magenta_mask", "coverage", "format_coverage"]

MAGENTA = (255, 0, 255)


# ── declaration ───────────────────────────────────────────────────────────────────────────────────────────────────
def load(path):
    """The declaration, with `root` resolved (the adventure folder: default the declaration's folder's parent)."""
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    here = os.path.dirname(os.path.abspath(path))
    spec["root"] = os.path.normpath(os.path.join(here, spec.get("root", "..")))
    return spec


def _p(spec, rel):
    return rel if os.path.isabs(rel) else os.path.join(spec["root"], rel)


# ── pictures the runbook makes ───────────────────────────────────────────────────────────────────────────────────
def magenta_mask(base, boxes, out, grow=0):
    """The painting `base` with each box (x0, y0, x1, y1, in the painting's own pixels, inclusive) filled solid
    magenta, grown by `grow` px: what an edit prompt says to repaint ("repaint ONLY the magenta area"). Saved at
    `out` (PNG). Merge the edit back with advkit.sprites.merge_edit over the same box."""
    from PIL import Image, ImageDraw
    im = Image.open(base).convert("RGB")
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1 in boxes:
        d.rectangle((x0 - grow, y0 - grow, x1 + grow, y1 + grow), fill=MAGENTA)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.save(out)
    return out


def make_assets(spec, steps=None, log=print):
    """Make every mask and reference the open steps attach (each at its `path`). Returns the paths written."""
    made = []
    for st in steps if steps is not None else open_steps(spec):
        for a in st.get("attach", []):
            out = _p(spec, a["path"])
            if "mask" in a:
                m = a["mask"]
                magenta_mask(_p(spec, m["base"]), m["boxes"], out, m.get("grow", 0))
            elif "ref" in a:
                from advkit import refs
                r = dict(a["ref"])
                view = r.pop("view")
                for k in ("at", "scale_at", "crop"):
                    if k in r and r[k] is not None:
                        r[k] = tuple(r[k])
                if "extras" in r:
                    r["extras"] = [(oid, tuple(pos)) for oid, pos in r["extras"]]
                scn = _p(spec, r.pop("adventure", spec.get("adventure", "adventure.json")))
                os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
                refs.true_size(scn, view, **r).save(out)
            else:
                continue
            made.append(a["path"])
            log(f"made {a['path']}")
    return made


def open_steps(spec):
    """The steps still to do: not marked done, whose done_when file doesn't exist yet, and (kind "unvoiced") with a
    line left to record."""
    out = []
    for st in spec.get("steps", []):
        if st.get("done") or (st.get("done_when") and os.path.exists(_p(spec, st["done_when"]))):
            continue
        if st.get("kind") == "unvoiced" and os.path.exists(_p(spec, st.get("adventure", spec.get("adventure", "adventure.json")))) \
                and not voice_lines(spec, st):
            continue
        out.append(st)
    return out


# ── pixel-art games: every picture states the grid ──────────────────────────────────────────────────────────────
GRID_LINE = "{w} x {h} game pixels, each a clean square block; match the attached room's pixel size exactly."


def pixel_grid(spec):
    """(width, height) of a pixel-art game's grid: the declaration's "pixel_art", else the adventure's
    setting.pixel_art (the declaration's "adventure", default adventure.json in the root); None for a painted game."""
    pa = spec.get("pixel_art")
    if pa is None:
        path = _p(spec, spec.get("adventure", "adventure.json"))
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                pa = (json.load(f).get("setting") or {}).get("pixel_art")
    if not pa:
        return None
    return int(pa["width"]), int(pa["height"])


def step_prompt(spec, st):
    """A picture step's prompt as the owner copies it: in a pixel-art game it ends with the grid (GRID_LINE), unless the
    prompt already says it or the step has "pixel_grid": false."""
    prompt = st["prompt"]
    grid = pixel_grid(spec) if st.get("pixel_grid", True) else None
    if not grid:
        return prompt
    line = GRID_LINE.format(w=grid[0], h=grid[1])
    if f"{grid[0]} x {grid[1]} game pixels" in prompt:
        return prompt
    return prompt.rstrip() + ("\n\n" if "\n" in prompt else " ") + "Pixel grid: " + line


# ── voice ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _slug(text, words=4):
    w = re.findall(r"[a-z0-9]+", text.lower())[:words]
    return "_".join(w) or "line"


def unvoiced_lines(adventure, voices=None, skip=(), cues=None, default_cue=None, reworded=True, speaker=None):
    """Every unique spoken text in `adventure` (a dict or a path) with no recording: no `voice` of its own and not in
    `voices` (voices.json: text -> clip; read beside the adventure when None). With `reworded` (the default), also
    every line whose `voice` was recorded for other words (advkit.voice.report's "reworded": it says the old words,
    so it needs a new take too). In the order the adventure has them. `speaker`: only that speaker's lines (a message's
    `speaker`; "hero" for the lines with none, or with the hero's own `character.name`); None: every line.
    Returns [{"clip", "cue", "text"}] with a clip name made from the first words (made unique)."""
    from advkit.voice import _lines, stale
    root = None
    if isinstance(adventure, str):
        root = os.path.dirname(os.path.abspath(adventure))
        with open(adventure, encoding="utf-8") as f:
            adventure = json.load(f)
    if voices is None:
        vmap = os.path.join(root or ".", "audio", "voice", "voices.json")
        voices = json.load(open(vmap, encoding="utf-8")) if os.path.exists(vmap) else {}
    cues, skip = cues or {}, set(skip)
    voiced, seen, out, clips = set(), set(), [], set()
    found = _lines(adventure, [])
    redo = set(stale(adventure, voices)) if reworded else set()
    for tk, vk, n in found:
        if n.get(vk) and isinstance(n.get(tk), str) and n[tk] not in redo:
            voiced.add(n[tk])
    if speaker is not None:
        found = [(tk, vk, n) for tk, vk, n in found if _speaker_of(n, adventure) == speaker]
    for tk, vk, n in found:
        t = n.get(tk)
        if (not isinstance(t, str) or not t.strip() or t in seen or t in skip or t in voiced
                or (t in voices and t not in redo)):
            continue
        seen.add(t)
        clip = base = _slug(t)
        k = 2
        while clip in clips:
            clip, k = f"{base}_{k}", k + 1
        clips.add(clip)
        out.append({"clip": clip, "cue": cues.get(t, default_cue), "text": t})
    return out


def _speaker_of(node, adventure):
    """Who says a line: its `speaker`, "narrator" for an end card's narrator part (`narrator: true`), or "hero" (no
    speaker, or the hero's own character.name)."""
    if node.get("narrator") is True and not node.get("speaker"):
        return "narrator"
    sp = node.get("speaker")
    return "hero" if not sp or sp == ((adventure or {}).get("character") or {}).get("name") else sp


def voice_lines(spec, st):
    """A voice step's lines: its own `lines`, or (kind "unvoiced") the adventure's unvoiced lines (only its `speaker`'s,
    "hero" for the hero's, when it names one) less those another voice step lists."""
    if st.get("kind") == "unvoiced":
        # a line another step already asks for (a voice step's own `lines`) is not asked twice
        listed = {l.get("text") for o in spec.get("steps", []) if o is not st and o.get("kind") == "voice"
                  for l in o.get("lines") or []}
        return unvoiced_lines(_p(spec, st.get("adventure", spec.get("adventure", "adventure.json"))),
                              skip=set(st.get("skip", ())) | listed, cues=st.get("cues"), default_cue=st.get("default_cue"),
                              reworded=st.get("reworded", True), speaker=st.get("speaker"))
    return st.get("lines", [])


def _voice_prompt(st, lines):
    head = (f"ElevenLabs, {st.get('model', 'Eleven v4')}. Voice: {st['voice']}. One take per line, each line its own "
            "generation, the cue in square brackets read as direction, not spoken.")
    body = "\n".join(f"{i}. [{l['cue']}] {l['text']}" if l.get("cue") else f"{i}. {l['text']}"
                     for i, l in enumerate(lines, 1))
    return f"{head}\n\n{body}"


def _takes(st, lines):
    batch = st.get("batch", st["id"])
    return [{"take": f"audio/voice/source/{batch}/{l['clip']}.mp3", "clip": l["clip"], "text": l["text"]}
            for l in lines]


# ── rendering ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _check_files(spec, steps):
    missing = [a["path"] for st in steps for a in st.get("attach", []) if not os.path.exists(_p(spec, a["path"]))]
    if missing:
        raise FileNotFoundError("runbook: pictures to attach that don't exist (make them, or give them a mask/ref): "
                                + ", ".join(missing))


def _attach_lists(st):
    att = [a for a in st.get("attach", []) if a.get("role", "attach") == "attach"]
    now = [a for a in st.get("attach", []) if a.get("role") == "now"]
    return att, now


def render_md(spec, steps, out_dir=None):
    """Markdown: pictures by path relative to `out_dir` (default the adventure folder), so the file reads with its
    pictures in the repo. One section per open step, numbered in order."""
    _check_files(spec, steps)
    out_dir = out_dir or spec["root"]
    rel = lambda p: os.path.relpath(_p(spec, p), out_dir).replace(os.sep, "/")
    md = [f"# {spec['title']}", "", "<!-- Generated by tools/advkit/runbook.py from the declaration; edit that, "
          "then rebuild. Finished steps drop out by themselves. -->", ""]
    if spec.get("intro"):
        md += [spec["intro"], ""]
    if not steps:
        md += ["Nothing left: every step is done.", ""]
    for i, st in enumerate(steps, 1):
        md += [f"## {i}. {st['title']}", ""]
        if st.get("why"):
            md += [st["why"], ""]
        att, now = _attach_lists(st)
        if st.get("kind", "picture") == "picture":
            if att:
                md += [f"**Attach, in this order ({st.get('tool', 'Gemini')}):**", ""]
                for k, a in enumerate(att, 1):
                    md += [f"{k}. {a['label']} (`{a['path']}`)", "", f"   ![{a['label']}]({rel(a['path'])})", ""]
            md += [f"**Prompt ({st.get('tool', 'Gemini')}):**", "", "```text", step_prompt(spec, st), "```", ""]
        else:
            lines = voice_lines(spec, st)
            md += [f"**{len(lines)} line{'s' if len(lines) != 1 else ''}, one take each. Prompt:**", "", "```text",
                   _voice_prompt(st, lines), "```", "",
                   "**Takes to add to `scripts/voice_takes.json`** (save each take at its `take` path):", "",
                   "```json", json.dumps(_takes(st, lines), indent=1, ensure_ascii=False), "```", ""]
        if now:
            md += ["**How it looks now:**", ""] + [f"![{a['label']}]({rel(a['path'])})" for a in now] + [""]
        md += [f"**Then:** {st['result']}", ""]
    return "\n".join(md)


def _data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    if path.endswith(".webp"):
        mime = "image/webp"
    with open(path, "rb") as f:
        data = f.read()
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


_CSS = """
:root{--bg:#f7f4ee;--fg:#1f1d1a;--muted:#6b655c;--card:#fffdf8;--line:#e3dccf;--accent:#8a4b1f}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1b1a18;--fg:#ece6dc;--muted:#a59d90;
--card:#24221f;--line:#3a3631;--accent:#e0a36b}}
:root[data-theme="dark"]{--bg:#1b1a18;--fg:#ece6dc;--muted:#a59d90;--card:#24221f;--line:#3a3631;--accent:#e0a36b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}
main{max-width:920px;margin:0 auto;padding:24px 16px 64px}h1{font-size:1.7rem;margin:.2em 0 .4em}
.intro{color:var(--muted)}section{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:18px;margin:20px 0}h2{font-size:1.2rem;margin:0 0 .4em}.why{color:var(--muted);margin:0 0 12px}
h3{font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:16px 0 8px}
ol.att{padding-left:1.3em}ol.att li{margin:0 0 14px}figure{margin:6px 0 0}img{max-width:100%;height:auto;
border-radius:6px;border:1px solid var(--line)}figcaption{font-size:.85rem;color:var(--muted)}
.prompt{position:relative}pre{white-space:pre-wrap;word-break:break-word;background:var(--bg);
border:1px solid var(--line);border-radius:8px;padding:12px 12px 12px;margin:0;font:13px/1.5 ui-monospace,monospace}
button{position:absolute;top:8px;right:8px;font:inherit;font-size:.8rem;padding:4px 10px;border-radius:6px;
border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
.then{border-left:3px solid var(--accent);padding-left:10px}
"""


def render_html(spec, steps):
    """One self-contained page: every picture embedded in attach order, a Copy button on each prompt."""
    _check_files(spec, steps)
    e = html.escape
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
             f"content='width=device-width,initial-scale=1'><title>{e(spec['title'])}</title><style>{_CSS}</style>"
             f"</head><body><main><h1>{e(spec['title'])}</h1>"]
    if spec.get("intro"):
        parts.append(f"<p class='intro'>{e(spec['intro'])}</p>")
    if not steps:
        parts.append("<p>Nothing left: every step is done.</p>")

    def prompt_block(text):
        return (f"<div class='prompt'><pre>{e(text)}</pre><button type='button' "
                f"onclick='navigator.clipboard.writeText(this.previousElementSibling.textContent);"
                f"this.textContent=\"Copied\"'>Copy</button></div>")

    for i, st in enumerate(steps, 1):
        parts.append(f"<section id='{e(st['id'])}'><h2>{i}. {e(st['title'])}</h2>")
        if st.get("why"):
            parts.append(f"<p class='why'>{e(st['why'])}</p>")
        att, now = _attach_lists(st)
        if st.get("kind", "picture") == "picture":
            if att:
                parts.append(f"<h3>Attach, in this order ({e(st.get('tool', 'Gemini'))})</h3><ol class='att'>")
                for a in att:
                    parts.append(f"<li>{e(a['label'])}<figure><img alt='{e(a['label'])}' "
                                 f"src='{_data_uri(_p(spec, a['path']))}'><figcaption>{e(a['path'])}</figcaption>"
                                 "</figure></li>")
                parts.append("</ol>")
            parts.append(f"<h3>Prompt ({e(st.get('tool', 'Gemini'))})</h3>{prompt_block(step_prompt(spec, st))}")
        else:
            lines = voice_lines(spec, st)
            parts.append(f"<h3>Prompt: {len(lines)} line{'s' if len(lines) != 1 else ''}, one take each</h3>"
                         f"{prompt_block(_voice_prompt(st, lines))}"
                         f"<h3>Takes for scripts/voice_takes.json</h3>"
                         f"{prompt_block(json.dumps(_takes(st, lines), indent=1, ensure_ascii=False))}")
        if now:
            parts.append("<h3>How it looks now</h3>" + "".join(
                f"<figure><img alt='{e(a['label'])}' src='{_data_uri(_p(spec, a['path']))}'>"
                f"<figcaption>{e(a['label'])}</figcaption></figure>" for a in now))
        parts.append(f"<h3>Then</h3><p class='then'>{e(st['result'])}</p></section>")
    parts.append("</main></body></html>")
    return "".join(parts)


def cards(spec, steps):
    """The open steps as Adventure Progress dashboard improvement cards (the review JSON's improvement shape:
    title, summary, prompt, prompt_label, attach [{label, path, role}], result, needs_owner)."""
    out = []
    for st in steps:
        kind = st.get("kind", "picture")
        if kind == "picture":
            prompt, label = step_prompt(spec, st), f"Prompt ({st.get('tool', 'Gemini')})"
        else:
            prompt, label = _voice_prompt(st, voice_lines(spec, st)), "Prompt (ElevenLabs)"
        out.append({"title": st["title"], "summary": st.get("why", ""), "needs_owner": True, "prompt": prompt,
                    "prompt_label": label,
                    "attach": [{"label": a["label"], "path": a["path"], "role": a.get("role", "attach")}
                               for a in st.get("attach", [])],
                    "result": st["result"]})
    return out


# ── coverage: what still needs the owner, and has no step ───────────────────────────────────────────────────────
STANDIN_MARKS = ("standin", "placeholder")


def _real(root, rel):
    """A committed real asset: the file exists and its path is not a stand-in's."""
    return bool(rel) and isinstance(rel, str) and not any(m in rel.lower() for m in STANDIN_MARKS) \
        and os.path.exists(os.path.join(root, rel))


def _pose_objects(adventure):
    out, seen = [], set()

    def walk(x):
        if isinstance(x, dict):
            if x.get("type") == "play_pose":
                for o in [x.get("object")] + [s.get("object") for s in x.get("steps") or [] if isinstance(s, dict)]:
                    if o and o not in seen:
                        seen.add(o)
                        out.append(o)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk([adventure.get("objects"), adventure.get("views"), adventure.get("items"), adventure.get("combinations"),
          adventure.get("events"), adventure.get("setting")])
    return out


def coverage(adventure, runbook):
    """What the generator declares that is still a stand-in (or missing) and no runbook step owns (see the module
    docstring). `adventure`: a dict or a path; `runbook`: a declaration dict (load()) or its path. Returns
    [{"kind": "icon"|"pose"|"voice"|"painting", "id", "what", "covers"}] in that order; "covers" is the key a step can
    name to own it."""
    from advkit.voice import _lines
    spec = load(runbook) if isinstance(runbook, str) else runbook
    root = spec["root"]
    if isinstance(adventure, str):
        with open(adventure, encoding="utf-8") as f:
            adventure = json.load(f)
    steps = spec.get("steps", [])
    text = [json.dumps({k: v for k, v in st.items() if k != "covers"}, ensure_ascii=False).lower() for st in steps]
    covers = [set(st.get("covers") or []) for st in steps]

    def owned(key, *names):
        names = [n.lower() for n in names if n]
        return any(key in c for c in covers) or any(any(n in tx for n in names) for tx in text)

    gaps = []
    for it in adventure.get("items") or []:
        icon = it.get("icon_file")
        if _real(root, icon) or owned(f"item:{it['id']}", it["id"], icon):
            continue
        gaps.append({"kind": "icon", "id": it["id"], "covers": f"item:{it['id']}",
                     "what": f"item {it['id']} ({it.get('name', '')}): " + (f"icon {icon} is a stand-in or missing" if icon else "no icon picture (a built-in icon)")})
    objs = {o["id"]: o for o in adventure.get("objects") or []}
    for oid in _pose_objects(adventure):
        f = ((objs.get(oid) or {}).get("sprite") or {}).get("file")
        if _real(root, f) or owned(f"pose:{oid}", oid, f):
            continue
        gaps.append({"kind": "pose", "id": oid, "covers": f"pose:{oid}",
                     "what": f"pose {oid}: " + (f"sprite {f} is a stand-in or missing" if f else "no sprite")})
    # speakers: every line, by who says it; a speaker with an unrecorded line needs a voice step
    lines = {}
    for tk, vk, n in _lines(adventure, []):
        if isinstance(n.get(tk), str) and n[tk].strip():
            sp = _speaker_of(n, adventure)
            lines.setdefault(sp, []).append((n[tk], n.get(vk)))
    for sp, ls in lines.items():
        silent = [t for t, v in ls if not _real(root, v)]
        if not silent:
            continue
        texts = {t.lower() for t, _ in ls}
        hit = False
        for st, c in zip(steps, covers):
            if st.get("kind") not in ("voice", "unvoiced"):
                continue
            who = st.get("speaker") or "hero"
            listed = {str(l.get("text", "")).lower() for l in st.get("lines") or []}
            named = sp != "hero" and any(sp.lower() in str(st.get(k, "")).lower() for k in ("title", "voice", "id"))
            if f"voice:{sp}" in c or who == sp or (listed & texts) or named:
                hit = True
                break
        if not hit:
            gaps.append({"kind": "voice", "id": sp, "covers": f"voice:{sp}",
                         "what": f"{'the hero' if sp == 'hero' else sp}: {len(silent)} of {len(ls)} line(s) unrecorded and no voice step"})
    for v in adventure.get("views") or []:
        bg = v.get("background_file") or v.get("background")
        if not bg or _real(root, bg) or owned(f"painting:{v['id']}", f"backgrounds/{v['id']}.", bg):
            continue
        gaps.append({"kind": "painting", "id": v["id"], "covers": f"painting:{v['id']}",
                     "what": f"view {v['id']}: painting {bg} is a stand-in or missing"})
    return gaps


def format_coverage(gaps):
    if not gaps:
        return "runbook coverage: every stand-in, silent speaker, icon and pose has an owner step or a real asset"
    out = [f"runbook coverage: {len(gaps)} thing(s) with no owner step and no real asset (add a step to "
           "scripts/runbook.json, or name them in a step's \"covers\"):"]
    out += [f"  {g['kind']}: {g['what']}  [covers: {g['covers']}]" for g in gaps]
    return "\n".join(out)


def default_md(spec_path):
    """Where the runbook lives when no path is given: RUNBOOK.md in the adventure folder (the declaration's root)."""
    return os.path.join(load(spec_path)["root"], "RUNBOOK.md")


def check_md(spec_path, md=None):
    """Is the committed RUNBOOK.md what the declaration makes now? Returns the unified diff lines ([] when it is):
    a declaration edited without `make.py runbook`, or a step whose result arrived, leaves the doc stale.
    Writes nothing (no masks or references are made: the ones the doc shows must already exist).
    `md` defaults to RUNBOOK.md in the adventure folder (default_md)."""
    import difflib
    md = md or default_md(spec_path)
    spec = load(spec_path)
    want = render_md(spec, open_steps(spec), os.path.dirname(os.path.abspath(md)))
    have = open(md, encoding="utf-8").read() if os.path.exists(md) else ""
    if have == want:
        return []
    return list(difflib.unified_diff(have.splitlines(), want.splitlines(), f"{md} (committed)", f"{md} (rebuilt)",
                                     n=0, lineterm=""))


def build(spec_path, md=None, html_out=None, cards_out=None, log=print):
    """Load the declaration, make its masks and references, and write what was asked. Returns (spec, open steps)."""
    spec = load(spec_path)
    steps = open_steps(spec)
    make_assets(spec, steps, log)
    if md:
        with open(md, "w", encoding="utf-8") as f:
            f.write(render_md(spec, steps, os.path.dirname(os.path.abspath(md))))
        log(f"wrote {md}")
    if html_out:
        os.makedirs(os.path.dirname(os.path.abspath(html_out)), exist_ok=True)
        with open(html_out, "w", encoding="utf-8") as f:
            f.write(render_html(spec, steps))
        log(f"wrote {html_out}")
    if cards_out:
        with open(cards_out, "w", encoding="utf-8") as f:
            json.dump(cards(spec, steps), f, indent=1, ensure_ascii=False)
            f.write("\n")
        log(f"wrote {cards_out}")
    done = len(spec.get("steps", [])) - len(steps)
    log(f"runbook: {len(steps)} step(s) left, {done} done")
    return spec, steps


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    if argv[1] == "--coverage":
        spec = load(argv[2])
        rest = [a for a in argv[3:] if not a.startswith("--")]
        scn = rest[0] if rest else _p(spec, spec.get("adventure", "adventure.json"))
        gaps = coverage(scn, spec)
        print(format_coverage(gaps))
        return 1 if gaps and "--strict" in argv else 0
    if "--check" in argv:
        i = argv.index("--check")
        nxt = argv[i + 1] if i + 1 < len(argv) else None
        md = nxt if nxt and not nxt.startswith("--") else default_md(argv[1])   # no path: RUNBOOK.md in the adventure
        diff = check_md(argv[1], md)
        if diff:
            print(f"{md}: DRIFT, {sum(1 for l in diff[2:] if l[:1] in '+-')} lines differ from {argv[1]} "
                  "(rebuild it: make.py runbook)")
            for l in diff[2:16]:
                print("    " + l[:150])
            return 1
        print(f"{md}: up to date (matches {argv[1]})")
        return 0
    build(argv[1], md=opt("--md"), html_out=opt("--html"), cards_out=opt("--cards"))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.exit(main(sys.argv))
