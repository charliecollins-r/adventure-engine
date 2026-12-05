"""advkit.voice: install recorded voice takes and attach them to the lines they speak.

One shared step for every scenario (it replaces each showcase's own installer):

    takes (raw files, one take per line, kept untouched in audio/voice/source/)
      -> trim the silence at both ends, master to -16 LUFS under a limiter,      install()
         re-measured until within ±0.5 LU (level())
      -> audio/voice/<clip>.mp3, plus audio/voice/voices.json (exact text -> clip)
      -> the generator puts `voice` on every message whose text matches        attach()

A takes file (JSON) lists what to install:

    {"target_lufs": -16,
     "takes": [{"take": "audio/voice/source/r6/lock_no_clue.mp3", "clip": "lock_no_clue",
                "text": "Hmm. I don't know the colors yet. Grandpa hid a clue somewhere!"}, ...]}

`text` is the line exactly as the game shows it (no performance tags such as [puzzled]); `clip` is the file name
under audio/voice/ without .mp3; optional `start` (seconds) cuts the head of a take (a tag the voice read
out), optional `end` (seconds into the take) keeps only what comes before it (the first sentences of a longer take,
cut in a pause), optional `fx` adds ffmpeg filters (a muffled voice through a door). An installed clip is left alone unless `force=True`, so running it again is a
no-op (a scenario's `make.py audio` can call it every time).

Lines that follow each other (`talk`, `queue_lines`): one clip plays at a time, so where one click says several voiced
lines, the later ones must wait for the clip before them. Never hand-time that from clip lengths: `talk()` builds one
`sequence` effect whose beats wait for the previous voice (`after_voice`), so a re-recorded take re-times itself and an
unvoiced line waits its reading time. `queue_lines(scenario)` does it for every effect list with two or more voiced
lines (the pass Isolation's generator wrote by hand as _chain). State changes run when the talk starts; only words,
sounds and staging wait, so leaving the room mid-talk drops words, never a flag or an item.

Checks (`report`): which lines are voiced, which are not, which `voice` now points at a clip recorded for other words
(a reworded line), and which clips no line uses. A scenario's `make.py check` prints it.

CLI (from a scenario folder):  python3 <path to tools>/advkit/voice.py scripts/voice_takes.json [--force]
                               python3 <path to tools>/advkit/voice.py --report scenario.json [--views p] [--exclude p]
                               python3 <path to tools>/advkit/voice.py --write-map scenario.json   (voices.json from
                               the lines' own voice fields, for a scenario that never kept one)
Needs ffmpeg (install, master, seconds).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TRIM = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
        "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse")


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def lufs(path):
    """Integrated loudness of a file, in LUFS (ffmpeg's ebur128)."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])


TOLERANCE = 0.5   # LU: a mastered clip lands within this of its target, or level() says so


def level(src, dst, target=-16.0, tol=TOLERANCE, tries=6, limit=0.84, bitrate="128k", log=None):
    """Level the (trimmed, mono 44.1 kHz) file `src` to `target` LUFS under a limiter (`limit` linear: 0.84 is about
    -1.5 dBTP) into `dst`: measure, gain, limit, encode, then MEASURE THE RESULT and re-gain until it is within
    `tol` LU of the target (the limiter and the encoder each shave a little, most on short or peaky takes: one pass
    left clips up to 2 LU under). At most `tries` passes. Returns the measured loudness of `dst`; if it never got
    within `tol` (a take so peaky the limiter eats every gain), `log` (default: print) says so."""
    gain = target - lufs(src)
    got = None
    for _ in range(tries):
        _ff("-i", src, "-af", f"volume={gain:.2f}dB,alimiter=limit={limit}:level=false", "-ar", "44100",
            "-ac", "1", "-b:a", bitrate, dst)
        got = lufs(dst)
        if abs(got - target) <= tol:
            return got
        gain += target - got
    (log or print)(f"{os.path.basename(dst)}: {got:.1f} LUFS after {tries} passes, not within {tol} of {target} "
                   "(the limiter holds it down: a quieter, less peaky take, or a lower limiter ceiling)")
    return got


def master(src, dst, target=-16.0, trim=True, fx=None, bitrate="128k", start=0.0, end=None, tol=TOLERANCE):
    """Skip the first `start` seconds (a spoken performance cue to cut), stop at `end` seconds into `src` (optional), trim (optional), apply extra ffmpeg filters `fx` (optional), and level `src` to `target` LUFS with a
    -1.5 dBTP-ish limiter, mono 44.1 kHz, written to `dst`, re-measured until within `tol` LU (level()). Returns the
    measured loudness of `dst`."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        chain = [TRIM] if trim else []
        if fx:
            chain.append(fx)
        _ff(*(["-ss", f"{start:.3f}"] if start else []), *(["-to", f"{end:.3f}"] if end else []), "-i", src, *(["-af", ",".join(chain)] if chain else []), "-ar", "44100", "-ac", "1", wav)
        return level(wav, dst, target, tol=tol, bitrate=bitrate)


def install(takes, voice_dir="audio/voice", target=-16.0, force=False, map_file="voices.json", log=print):
    """Install each take ({take, clip, text, fx?, start?, end?}) as voice_dir/<clip>.mp3 and merge text -> clip path into
    voice_dir/<map_file>. Missing takes are reported and skipped. Returns the {text: path} map."""
    os.makedirs(voice_dir, exist_ok=True)
    map_path = os.path.join(voice_dir, map_file)
    voices = {}
    if os.path.exists(map_path):
        with open(map_path, encoding="utf-8") as f:
            voices = json.load(f)
    for t in takes:
        clip = os.path.join(voice_dir, f"{t['clip']}.mp3")
        if not os.path.exists(t["take"]):
            log(f"{t['clip']}: no take at {t['take']}, skipped")
            continue
        if force or not os.path.exists(clip):
            got = master(t["take"], clip, target, fx=t.get("fx"), start=t.get("start", 0.0),
                         end=t.get("end"))
            log(f"{t['clip']}: installed, {got:.1f} LUFS")
        voices[t["text"]] = clip.replace(os.sep, "/")
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(voices.items(), key=lambda kv: kv[1])), f, indent=2, ensure_ascii=False)
        f.write("\n")
    return voices


def attach(node, voices, keys=(("text", "voice"),), only_missing=True):
    """Walk a scenario (or any part of it) and set `voice` on every message whose text is a key of `voices`
    (exact match). `keys` lists (text field, voice field) pairs to look at on any dict: add ("nudge",
    "nudge_voice") for hints, ("reason", "voice") for end screens. Returns how many were attached."""
    n = 0
    if isinstance(node, dict):
        is_line = node.get("type") == "message" or "nudge" in node or node.get("type") == "game_over" \
            or ("text" in node and "type" not in node)
        if is_line:
            for tk, vk in keys:
                text = node.get(tk)
                if isinstance(text, str) and text in voices and not (only_missing and node.get(vk)):
                    node[vk] = voices[text]
                    n += 1
        for v in node.values():
            n += attach(v, voices, keys, only_missing)
    elif isinstance(node, list):
        for v in node:
            n += attach(v, voices, keys, only_missing)
    return n


# ── how long a line takes ─────────────────────────────────────────────────────────────────────────────────────────
_SECONDS = {}


def seconds(path, root="."):
    """A clip's length in seconds (ffprobe), cached. `path` is as the scenario writes it (audio/voice/x.mp3), read
    under `root` (the scenario folder). For staging that must last as long as a line (a pose held while she speaks);
    lines that follow lines use talk() instead."""
    full = os.path.join(root, path)
    if full not in _SECONDS:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", full],
                             capture_output=True, text=True).stdout.strip()
        if not out:
            raise FileNotFoundError(f"no clip at {full}")
        _SECONDS[full] = float(out)
    return _SECONDS[full]


def reading_seconds(text):
    """How long an unvoiced line stays readable: the engine's own estimate (1.2 s + 0.07 s a character, at most 14)."""
    return min(14.0, 1.2 + len(text) * 0.07)


def say_seconds(text, voices=None, root="."):
    """The length of a line: its recorded clip if `voices` (text -> path) has one, else its reading time."""
    if voices and text in voices:
        return seconds(voices[text], root)
    return reading_seconds(text)


def marks(voice_dir="audio/voice", file="marks.json"):
    """Marks inside recorded lines, for a SEQ beat that lands mid-line (BEAT(..., at_voice=...)): the file maps a clip
    name to {word: seconds into the clip}, e.g. {"floor_crack_4": {"CLINK": 4.7}}, measured by ear from the take and
    kept next to it, so a new take is re-marked where it lives. Returns a function: mark("floor_crack_4", "CLINK") ->
    4.7. A mark past the end of its clip (or a missing clip or word) raises, so a shorter re-take can't drift silently.
    """
    path = os.path.join(voice_dir, file)
    with open(path, encoding="utf-8") as f:
        table = json.load(f)

    def mark(clip, word):
        if clip not in table or word not in table[clip]:
            raise KeyError(f"{path}: no mark {word!r} for {clip}")
        at = float(table[clip][word])
        audio = os.path.join(voice_dir, f"{clip}.mp3")
        if os.path.exists(audio) and at >= seconds(audio):
            raise ValueError(f"{path}: {clip} {word} at {at} s is past the end of the clip ({seconds(audio):.2f} s)")
        return at
    return mark


# ── lines that wait for each other ────────────────────────────────────────────────────────────────────────────────
# Effects that only show or sound (dropped harmlessly if the player leaves mid-talk) wait with their line; everything
# else changes the game and runs when the talk starts.
STAGING = frozenset("""message random_message play_sound visual_cue camera_zoom set_animation play_animation
set_character show_closeup""".split())


def _voiced(e):
    return isinstance(e, dict) and e.get("type") == "message" and bool(e.get("voice"))


def _split(e):
    """(words, deeds) of one effect: a conditional_effect is split into a words-only and a deeds-only copy (both read
    the same condition, words first) so a cancelled line never loses what its branch changes."""
    t = e.get("type")
    if t in STAGING:
        return e, None
    if t == "conditional_effect":
        th, el = e.get("then", []), e.get("else", [])
        w = [x for x in th if x.get("type") in STAGING], [x for x in el if x.get("type") in STAGING]
        d = [x for x in th if x.get("type") not in STAGING], [x for x in el if x.get("type") not in STAGING]
        words = {**e, "then": w[0], "else": w[1]} if (w[0] or w[1]) else None
        deeds = {**e, "then": d[0], "else": d[1]} if (d[0] or d[1]) else None
        for x in (words, deeds):
            if x is not None and not x["else"]:
                x.pop("else")
        return words, deeds
    return None, e


def talk(*effects, gap=0.4, in_view=True, lock=True):
    """One `sequence` effect that says `effects` in order, each voiced line after the clip before it ends (plus `gap`
    seconds). Unvoiced lines and sounds ride with the voiced line before them. Every state change (flags, items,
    states, objects shown or hidden, score, a room change) runs in the first beat, so a talk cut short by leaving the
    room (in_view=True) drops only words. lock=True sets lock_input on every voiced line but the last, so the exchange
    is heard. Returns a list of effects (one sequence, or the effects as they are when fewer than two lines are voiced).

        talk(M("Psst. Pipe's open.", voice="audio/voice/p1.mp3"),
             M("Who's there?", voice="audio/voice/g1.mp3"), SF("met_preacher"),
             M("A friend.", voice="audio/voice/p2.mp3"))
    """
    effects = [e for e in effects for e in (e if isinstance(e, (list, tuple)) else [e])]
    if sum(_voiced(e) for e in effects) < 2:
        return list(effects)
    beats, deeds = [[]], []
    for e in effects:
        if _voiced(e) and any(_voiced(x) for x in beats[-1]):
            beats.append([])
        words, deed = _split(e)
        if deed is not None:
            deeds.append(deed)
        if words is not None:
            beats[-1].append(words)
    voiced = [x for b in beats for x in b if _voiced(x)]
    if lock:
        for m in voiced[:-1]:
            m["lock_input"] = True
    out = [{"effects": deeds + beats[0]}]
    for b in beats[1:]:
        beat = {"after_voice": True}
        if gap:
            beat["wait"] = gap
        beat["effects"] = b
        out.append(beat)
    seq = {"type": "sequence", "beats": out}
    if in_view:
        seq["in_view"] = in_view
    return [seq]


def queue_lines(node, gap=0.4, in_view=True, lock=True):
    """Run talk() on every effect list in a scenario (or part of one) that says two or more voiced lines at once,
    in place. Lists already inside a sequence are left alone. Returns how many lists it turned into a talk."""
    n = 0
    if isinstance(node, dict):
        if node.get("type") == "sequence":
            return 0
        for k, v in list(node.items()):
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any("type" in x for x in v) \
                    and sum(_voiced(x) for x in v) >= 2 and k not in ("when", "conditions"):
                node[k] = talk(*v, gap=gap, in_view=in_view, lock=lock)
                n += 1
            n += queue_lines(node[k], gap, in_view, lock)
    elif isinstance(node, list):
        for v in node:
            n += queue_lines(v, gap, in_view, lock)
    return n


# ── what is voiced, and what lost its voice ───────────────────────────────────────────────────────────────────────
def _lines(node, out):
    """(text field, voice field, owner dict) for every spoken line: messages, hints (text and nudge), end screens."""
    if isinstance(node, dict):
        if node.get("type") == "message" and isinstance(node.get("text"), str):
            out.append(("text", "voice", node))
        elif node.get("type") == "game_over" and isinstance(node.get("reason"), str):
            out.append(("reason", "voice", node))
        elif "type" not in node and isinstance(node.get("text"), str) and ("nudge" in node or "voice" in node):
            out.append(("text", "voice", node))
            if isinstance(node.get("nudge"), str):
                out.append(("nudge", "nudge_voice", node))
        for v in node.values():
            _lines(v, out)
    elif isinstance(node, list):
        for v in node:
            _lines(v, out)
    return out


def _head_of(text, recorded):
    """The clip says the line's first words exactly (a win card's first sentence voiced, the rest read): not reworded."""
    return isinstance(text, str) and any(text.startswith(r.rstrip()) and len(r.strip()) >= 12 for r in recorded)


def stale(scenario, voices):
    """The texts of lines whose `voice` is a clip recorded for other words (report()'s "reworded"): they need a new take."""
    return [r["text"] for r in report(scenario, voices)["reworded"]]


def report(scenario, voices):
    """What is voiced. `voices` is the text -> clip map (audio/voice/voices.json). Returns a dict:
    voiced / unvoiced (line counts), reworded (lines whose `voice` is a clip recorded for other words: they say the
    old words; a clip that says the line's first words exactly is a voiced head, not reworded), could_attach (lines with a recorded take but no `voice`) and unused (clips in the map no line uses).
    Missing files are the validator's job."""
    by_clip = {}
    for text, clip in voices.items():
        by_clip.setdefault(clip, []).append(text)
    voiced = unvoiced = 0
    reworded, could, used = [], [], set()
    for tk, vk, n in _lines(scenario, []):
        text, clip = n.get(tk), n.get(vk)
        if clip:
            voiced += 1
            used.add(clip)
            if clip in by_clip and text not in by_clip[clip] and not _head_of(text, by_clip[clip]):
                reworded.append({"text": text, "voice": clip, "recorded": by_clip[clip][0]})
        else:
            unvoiced += 1
            if text in voices:
                could.append({"text": text, "voice": voices[text]})
    unused = sorted(c for c in by_clip if c not in used)
    return {"voiced": voiced, "unvoiced": unvoiced, "reworded": reworded, "could_attach": could, "unused": unused}


def map_from_scenario(scenario):
    """The text -> clip map a scenario's own `voice` fields make (for a scenario that never kept a voices.json):
    every voiced line's exact text and its clip. Used by --report when audio/voice/voices.json is missing, and by
    --write-map to start one."""
    out = {}
    for tk, vk, n in _lines(scenario, []):
        if n.get(vk) and isinstance(n.get(tk), str):
            out.setdefault(n[tk], n[vk])
    return out


def _objects_by_view(scenario, prefix="", exclude=None):
    objs = {o.get("id"): o for o in scenario.get("objects", [])}
    for v in scenario.get("views", []):
        vid = v.get("id", "")
        if not vid.startswith(prefix) or (exclude and vid.startswith(exclude)):
            continue
        yield v, [objs[i] for i in v.get("objects", []) if i in objs]


def coverage(scenario, prefix="", exclude=None):
    """Voice coverage by room: for each view (id starting with `prefix`, not with `exclude`), the unique spoken
    texts in its objects' interactions and its hints, and how many are voiced. Returns [(view id, voiced, total)]."""
    rows = []
    for v, objs in _objects_by_view(scenario, prefix, exclude):
        seen = {}
        for tk, vk, n in _lines([objs, v.get("hints", []), v.get("on_enter", [])], []):
            t = n.get(tk)
            if isinstance(t, str) and t.strip():
                seen[t] = seen.get(t) or bool(n.get(vk))
        if seen:
            rows.append((v["id"], sum(seen.values()), len(seen)))
    return rows


def print_report(r, log=print):
    log(f"voices: {r['voiced']} lines voiced, {r['unvoiced']} not; {len(r['reworded'])} reworded since recording, "
        f"{len(r['could_attach'])} could be attached, {len(r['unused'])} clips unused")
    for x in r["reworded"]:
        log(f"  reworded: \"{x['text'][:70]}\" plays {x['voice']} (recorded as \"{x['recorded'][:50]}\")")
    for c in r["unused"]:
        log(f"  unused clip: {c}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] in ("--report", "--write-map"):
        rest = [a for a in argv[2:] if not a.startswith("--")]
        opt = lambda name: argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
        path = next((a for a in rest if a.endswith(".json")), "scenario.json")
        with open(path, encoding="utf-8") as f:
            scn = json.load(f)
        vmap = os.path.join(os.path.dirname(os.path.abspath(path)), "audio", "voice", "voices.json")
        if argv[1] == "--write-map":
            # start (or refresh) voices.json from the lines' own voice fields; entries already in it are kept
            old = {}
            if os.path.exists(vmap):
                with open(vmap, encoding="utf-8") as f:
                    old = json.load(f)
            new = {**map_from_scenario(scn), **old}
            with open(vmap, "w", encoding="utf-8") as f:
                json.dump(dict(sorted(new.items())), f, indent=2, ensure_ascii=False)
                f.write("\n")
            print(f"{vmap}: {len(new)} lines ({len(new) - len(old)} new)")
            return 0
        if os.path.exists(vmap):
            with open(vmap, encoding="utf-8") as f:
                voices = json.load(f)
        else:
            voices = map_from_scenario(scn)
            print(f"note: no {os.path.relpath(vmap)}; using the scenario's own voice fields (start one with --write-map)")
        r = report(scn, voices)
        print_report(r)
        prefix, exclude = opt("--views") or "", opt("--exclude")
        rows = coverage(scn, prefix, exclude)
        if rows:
            tv, tt = sum(x[1] for x in rows), sum(x[2] for x in rows)
            print(f"coverage by room{f' ({prefix}*)' if prefix else ''}{f', not {exclude}*' if exclude else ''}: "
                  f"{tv} of {tt} unique lines voiced ({100 * tv // max(1, tt)}%)")
            for vid, a, b in sorted(rows, key=lambda x: x[1] / x[2]):
                print(f"  {vid}: {a}/{b}")
        return 1 if r["reworded"] else 0
    with open(argv[1], encoding="utf-8") as f:
        spec = json.load(f)
    install(spec["takes"], spec.get("voice_dir", "audio/voice"), spec.get("target_lufs", -16.0),
            force="--force" in argv)
    return 0


if __name__ == "__main__":
    if "--report" not in sys.argv and not shutil.which("ffmpeg"):
        sys.exit("advkit.voice needs ffmpeg")
    sys.exit(main(sys.argv))
