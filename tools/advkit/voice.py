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

Who speaks (`stamp_speakers`): `message.speaker` from the voice cues' parts (the voice each clip is spoken in), so
the engine frames the line with that speaker's `setting.speakers` portrait; no guessing from quotation marks.

Lines that follow each other (`talk`, `queue_lines`): one clip plays at a time, so where one click says several voiced
lines, the later ones must wait for the clip before them. Never hand-time that from clip lengths: `talk()` builds one
`sequence` effect whose beats wait for the previous voice (`after_voice`), so a re-recorded take re-times itself and an
unvoiced line waits its reading time; ordinary talk stays skippable (lock=False; lock=True for a staged moment).
`queue_lines(scenario)` does it for every effect list with two or more voiced
lines (the pass Blackmarsh's generator wrote by hand as _chain). State changes run when the talk starts; only words,
sounds and staging wait, so leaving the room mid-talk drops words, never a flag or an item.

Checks (`report`): which lines are voiced, which are not, which `voice` now points at a clip recorded for other words
(a reworded line), and which clips no line uses. A scenario's `make.py check` prints it.

CLI (from a scenario folder):  python3 <path to tools>/advkit/voice.py scripts/voice_takes.json [--force]
                               python3 <path to tools>/advkit/voice.py --report scenario.json [--views p] [--exclude p[,p]]
                                   [--payoff]   (also list the unvoiced lines said as the player scores, dies, wins
                                   or opens a phase: the batch to hand the owner first)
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


_READS = {"flag_is": "flag", "flag_not": "flag", "object_state": "object", "has_item": "item",
          "not_has_item": "item", "item_count": "item"}
_WRITES = {"set_flag": ("flag", "flag"), "set_state": ("object", "object"), "add_item": ("item", "item"),
           "remove_item": ("item", "item"), "transform_item": ("item", "item")}


def _reads(conds, out):
    for c in conds or []:
        if isinstance(c, dict):
            if c.get("type") in _READS:
                k = _READS[c["type"]]
                out.add((k, c.get(k)))
            _reads(c.get("conditions"), out)
    return out


def _writes(node, out):
    if isinstance(node, dict):
        kind = _WRITES.get(node.get("type"))
        if kind:
            out.add((kind[0], node.get(kind[1])))
            if node.get("type") == "transform_item":
                out.add(("item", node.get("into") or node.get("to")))
        for v in node.values():
            _writes(v, out)
    elif isinstance(node, list):
        for v in node:
            _writes(v, out)
    return out


def _guard(effects):
    """talk() runs every deed when the talk starts, so a conditional line said later must not read what a deed at or
    after it changes: its words would take the other branch from the one the player was promised (the deed it shares
    a branch with, or a later one, has already run). Raises ValueError naming the line and what it reads."""
    for i, e in enumerate(effects):
        if not (isinstance(e, dict) and e.get("type") == "conditional_effect"):
            continue
        words, _ = _split(e)
        if words is None:
            continue
        read = _reads(e.get("when"), set())
        clash = read & _writes(effects[i:], set())
        if clash:
            line = next((x.get("text") for x in words.get("then", []) + words.get("else", []) if x.get("type") == "message"), "")
            what = ", ".join(f"{k} {v}" for k, v in sorted(clash, key=str))
            raise ValueError(f"talk(): the line \"{line[:60]}\" reads {what}, which a deed in this talk changes when "
                             f"the talk starts, before the line is said: it would take the other branch. Read it "
                             f"before the talk (split the talk there), or set it after the last line.")


def beat(line, seconds, sound=None):
    """Mark a voiced line for talk(): a real silence of `seconds` before it (after the line before it ends), with
    `sound` (a setting.sounds key: a cough down the pipe) played in that silence. Returns the line. Build-only keys,
    removed by talk()."""
    line["_beat"] = seconds
    if sound:
        line["_beat_sound"] = sound
    return line


def _pose_end(e):
    """A delay_then that ends a pose (its effects stop hiding): held until the last line instead (hold_pose_until_end)."""
    return isinstance(e, dict) and e.get("type") == "delay_then" and any(
        isinstance(x, dict) and x.get("type") == "stop_hiding" for x in e.get("effects", []))


def talk(*effects, gap=0.4, in_view=True, lock=False, hold_pose_until_end=False):
    """One `sequence` effect that says `effects` in order, each voiced line after the clip before it ends (plus `gap`
    seconds). Unvoiced lines and sounds ride with the voiced line before them. Every state change (flags, items,
    states, objects shown or hidden, score, a room change) runs in the first beat, so a talk cut short by leaving the
    room (in_view=True) drops only words. Returns a list of effects (one sequence, or the effects as they are when
    fewer than two lines are voiced).

    lock=False (the default since Dec 2026): ordinary talk is skippable, a click skips a line and a new action drops
    the rest (the engine keeps every deed). lock=True sets lock_input on every voiced line but the last, for a staged
    moment the player must hear whole.
    beat(line, seconds, sound): a later line waits that much longer, with a sound in the silence (a cough).
    A conditional line whose condition reads a flag, state or item that a deed at or after it changes raises
    ValueError: the deed would run first and turn the line to its other branch (split the talk there instead).
    hold_pose_until_end=True: a delay_then that ends a pose (stop_hiding: kneeling at the pipe) moves to a last beat
    after the final line, and the talk follows him out of the room (in_view off) so the pose always ends.

        talk(M("Psst. Pipe's open.", voice="audio/voice/p1.mp3"),
             M("Who's there?", voice="audio/voice/g1.mp3"), SF("met_preacher"),
             beat(M("A friend.", voice="audio/voice/p2.mp3"), 1.5, "cough_pipe"))
    """
    effects = [e for e in effects for e in (e if isinstance(e, (list, tuple)) else [e])]
    if sum(_voiced(e) for e in effects) < 2:
        for e in effects:
            if isinstance(e, dict):
                e.pop("_beat", None), e.pop("_beat_sound", None)
        return list(effects)
    _guard(effects)
    pose_end = [e for e in effects if hold_pose_until_end and _pose_end(e)]
    beats, deeds = [[]], []
    for e in effects:
        if any(e is x for x in pose_end):
            continue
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
    for m in voiced[:1]:
        m.pop("_beat", None), m.pop("_beat_sound", None)
    out = [{"effects": deeds + beats[0]}]
    for b in beats[1:]:
        line = next(x for x in b if _voiced(x))
        wait, sound = line.pop("_beat", 0), line.pop("_beat_sound", None)
        if sound:   # the silence, with its sound in it, then the line
            out.append({"after_voice": True, **({"wait": gap} if gap else {}),
                        "effects": [{"type": "play_sound", "sound": sound}]})
            out.append({"wait": wait, "effects": b})
            continue
        beat_ = {"after_voice": True}
        if gap or wait:
            beat_["wait"] = round(gap + wait, 2)
        beat_["effects"] = b
        out.append(beat_)
    if pose_end:
        out.append({"after_voice": True, "effects": [x for d in pose_end for x in d["effects"]]})
        in_view = False
    seq = {"type": "sequence", "beats": out}
    if in_view:
        seq["in_view"] = in_view
    return [seq]


def queue_lines(node, gap=0.4, in_view=True, lock=False, hold_pose_until_end=False):
    """Run talk() on every effect list in a scenario (or part of one) that says two or more voiced lines at once,
    in place. Lists already inside a sequence are left alone. Returns how many lists it turned into a talk."""
    n = 0
    if isinstance(node, dict):
        if node.get("type") == "sequence":
            return 0
        for k, v in list(node.items()):
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any("type" in x for x in v) \
                    and sum(_voiced(x) for x in v) >= 2 and k not in ("when", "conditions"):
                node[k] = talk(*v, gap=gap, in_view=in_view, lock=lock, hold_pose_until_end=hold_pose_until_end)
                n += 1
            n += queue_lines(node[k], gap, in_view, lock, hold_pose_until_end)
    elif isinstance(node, list):
        for v in node:
            n += queue_lines(v, gap, in_view, lock, hold_pose_until_end)
    return n


# ── who is speaking ───────────────────────────────────────────────────────────────────────────────────────────────
def speakers_by_clip(cues, voice_dir="audio/voice"):
    """clip path -> the set of voices its parts are spoken in, from a voice cues file's lines (each {"file" or
    "clip", "parts": [{"voice": ...}]})."""
    lines = cues.get("lines", cues) if isinstance(cues, dict) else cues
    lines = lines.values() if isinstance(lines, dict) else lines
    out = {}
    for l in lines:
        f = l.get("file") or (f"{voice_dir}/{l['clip']}.mp3" if l.get("clip") else None)
        if f:
            out[f] = {pt["voice"] for pt in l.get("parts", []) if pt.get("voice")}
    return out


def stamp_speakers(scenario, cues, names, voice_dir="audio/voice"):
    """Set `speaker` on every voiced message from who speaks its clip in the voice cues (no guessing from the text):
    `names` maps a cue voice to the speaker's name (setting.speakers key), or None for the hero narrating (left
    unnamed). A clip spoken in one voice gets that voice's name; a clip with several voices gets no speaker and
    `lip_sync: false` when any of them isn't the hero's (`names` value None), so his mouth stays still while someone
    else talks. A line that already has a `speaker` or `portrait` is left alone. Returns how many lines it named."""
    by_clip = speakers_by_clip(cues, voice_dir)
    hero = {v for v, n in names.items() if n is None}
    n = 0
    for m in _messages(scenario, []):
        vs = by_clip.get(m.get("voice"))
        if not vs or "speaker" in m or m.get("portrait"):
            continue
        if len(vs) == 1:
            v = next(iter(vs))
            if v not in names:
                raise KeyError(f"stamp_speakers: voice {v!r} (in {m['voice']}) has no entry in names")
            if names[v]:
                m["speaker"] = names[v]
                n += 1
        elif vs - hero:
            m["lip_sync"] = False
    return n


def _messages(node, out):
    if isinstance(node, dict):
        if node.get("type") == "message":
            out.append(node)
        for v in node.values():
            _messages(v, out)
    elif isinstance(node, list):
        for v in node:
            _messages(v, out)
    return out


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
            # an epilogue card (game_over.epilogue): the clip may read the reason and one of its parts
            alts = [f"{text} {p.get('text', '')}" for p in n.get("epilogue", [])] if n.get("type") == "game_over" else []
            if clip in by_clip and not any(t in by_clip[clip] or _head_of(t, by_clip[clip]) for t in [text] + alts):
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


def _excludes(exclude):
    """--exclude takes one prefix, a comma list or a list."""
    if not exclude:
        return []
    return [e for e in (exclude.split(",") if isinstance(exclude, str) else exclude) if e]


def _in_scope(vid, prefix="", exclude=None):
    return vid.startswith(prefix) and not any(vid.startswith(e) for e in _excludes(exclude))


def _objects_by_view(scenario, prefix="", exclude=None):
    objs = {o.get("id"): o for o in scenario.get("objects", [])}
    for v in scenario.get("views", []):
        if not _in_scope(v.get("id", ""), prefix, exclude):
            continue
        yield v, [objs[i] for i in v.get("objects", []) if i in objs]


def _view_events(scenario, vid):
    """Events whose trigger names this view (view_is, however deep): their lines are said in it."""
    def names(c):
        if isinstance(c, dict):
            return (c.get("type") == "view_is" and c.get("view") == vid) or any(names(x) for x in c.get("conditions", []))
        return isinstance(c, list) and any(names(x) for x in c)
    return [e for e in scenario.get("events", []) if names(e.get("trigger"))]


def scoped(scenario, prefix="", exclude=None):
    """The scenario as a scoped report sees it: the views in scope, the objects they list, the events said in them.
    Unscoped (no prefix, no exclude) it is the scenario itself."""
    if not prefix and not _excludes(exclude):
        return scenario
    views, objs, evs = [], {}, {}
    for v, os_ in _objects_by_view(scenario, prefix, exclude):
        views.append(v)
        objs.update({o["id"]: o for o in os_})
        evs.update({id(e): e for e in _view_events(scenario, v["id"])})
    return {"views": views, "objects": list(objs.values()), "events": list(evs.values())}


def coverage(scenario, prefix="", exclude=None):
    """Voice coverage by room: for each view (id starting with `prefix`, not with any `exclude` prefix), the unique
    spoken texts in its objects' interactions, its hints, its on_enter and the events that fire in it, and how many
    are voiced. Works from the lines' own `voice` fields (no voices.json needed). Returns [(view id, voiced, total)]."""
    rows = []
    for v, objs in _objects_by_view(scenario, prefix, exclude):
        seen = {}
        for tk, vk, n in _lines([objs, v.get("hints", []), v.get("on_enter", []), _view_events(scenario, v["id"])], []):
            t = n.get(tk)
            if isinstance(t, str) and t.strip():
                seen[t] = seen.get(t) or bool(n.get(vk))
        if seen:
            rows.append((v["id"], sum(seen.values()), len(seen)))
    return rows


PAYOFF = {"add_score": "scores", "advance_phase": "opens a phase", "game_over": None}


def _effect_list(x):
    return isinstance(x, list) and any(isinstance(e, dict) and isinstance(e.get("type"), str) for e in x)


def _types_deep(node, out):
    if isinstance(node, dict):
        if isinstance(node.get("type"), str):
            out.add(node["type"] if node["type"] != "game_over" else
                    "win" if str(node.get("result", "")).lower() == "win" else "death")
        for v in node.values():
            _types_deep(v, out)
    elif isinstance(node, list):
        for v in node:
            _types_deep(v, out)
    return out


def payoff(scenario):
    """The unvoiced lines the player hears at a payoff, the batch to record first: every line said in an action that
    scores (add_score), opens a phase (advance_phase), kills or wins (game_over), and the death and win cards' own
    words. An action is an effect list as a whole (an interaction's then, an event's effects, a choice's then), so a
    line in a branch beside the score counts. Returns [{"text", "why"}] in file order, each text once, where why is
    "scores", "opens a phase", "death" or "win" (several joined with ", ")."""
    out, seen = [], set()
    names = {"add_score": "scores", "advance_phase": "opens a phase", "death": "death", "win": "win"}

    def note(text, why):
        if isinstance(text, str) and text.strip() and text not in seen and why:
            seen.add(text)
            out.append({"text": text, "why": ", ".join(why)})

    def visit(node, why):
        if _effect_list(node):
            t = _types_deep(node, set())
            why = sorted(set(why) | {names[k] for k in t if k in names})
            for e in node:
                visit(e, why)
        elif isinstance(node, dict):
            if node.get("type") == "message" and not node.get("voice"):
                note(node.get("text"), why)
            elif node.get("type") == "game_over" and not node.get("voice"):
                note(node.get("reason"), ["win" if str(node.get("result", "")).lower() == "win" else "death"])
            for k, v in node.items():
                if k not in ("when", "conditions", "trigger"):
                    visit(v, why if isinstance(node.get("type"), str) else [])
        elif isinstance(node, list):
            for v in node:
                visit(v, why)
    visit(scenario, [])
    return out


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
        prefix, exclude = opt("--views") or "", opt("--exclude")
        r = report(scoped(scn, prefix, exclude), voices)
        if prefix or exclude:
            r["unused"] = report(scn, voices)["unused"]   # a clip is unused only if no line anywhere plays it
            print(f"scope: views {prefix or ''}*{f', not {exclude}*' if exclude else ''} (their objects, hints, entry lines and events)")
        print_report(r)
        if "--payoff" in argv:
            pay = payoff(scoped(scn, prefix, exclude))
            print(f"payoff lines not voiced (scored, a death, a win, a new phase: record these first): {len(pay)}")
            for x in pay:
                print(f"  [{x['why']}] {x['text'][:100]}")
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
