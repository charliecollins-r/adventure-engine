"""advkit.voice: install recorded voice takes and attach them to the lines they speak.

One shared step for every adventure (it replaces each showcase's own installer):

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
no-op (an adventure's `make.py audio` can call it every time).

Who speaks (`stamp_speakers`): `message.speaker` from the voice cues' parts (the voice each clip is spoken in), so
the engine frames the line with that speaker's `setting.speakers` portrait; no guessing from quotation marks.

Lines that follow each other (`talk`, `queue_lines`): one clip plays at a time, so where one click says several voiced
lines, the later ones must wait for the clip before them. Never hand-time that from clip lengths: `talk()` builds one
`sequence` effect whose beats wait for the previous voice (`after_voice`), so a re-recorded take re-times itself and an
unvoiced line waits its reading time; ordinary talk stays skippable (lock=False; lock=True for a staged moment).
`queue_lines(adventure)` does it for every effect list with two or more voiced
lines; `chain_all(adventure)` is the same pass with Blackmarsh's conversation rules (see chain()). State changes run when the talk starts; only words,
sounds and staging wait, so leaving the room mid-talk drops words, never a flag or an item.

Checks (`report`): which lines are voiced, which are not, which `voice` now points at a clip recorded for other words
(a reworded line), and which clips no line uses; an unused clip whose recorded words are 75% like a line that now
has no voice is reported as that line reworded (`rewordings`), so the two halves of one edit read as one. An adventure's
`make.py check` prints it.

CLI (from an adventure folder):  python3 <path to tools>/advkit/voice.py scripts/voice_takes.json [--force]
                               python3 <path to tools>/advkit/voice.py --report adventure.json [--views p] [--exclude p[,p]]
                                   [--payoff]   (also list the unvoiced lines said as the player scores, dies, wins
                                   or opens a phase: the batch to hand the owner first)
                                   The counts include combination messages and the catch-alls (`fallbacks`, an
                                   item's `fallback`); a catch-all with {item} or {object} in it is listed apart
                                   as a caption by design.
                               python3 <path to tools>/advkit/voice.py --write-map adventure.json   (voices.json from
                               the lines' own voice fields, for an adventure that never kept one)
Needs ffmpeg (install, master, seconds).
"""
import difflib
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
    """Install each take ({take, clip, text, fx?, start?, end?, target?}) as voice_dir/<clip>.mp3 (a take's own `target`
    LUFS wins over the file's: a radio or telephone line sits lower, advkit.audio TARGETS) and merge text -> clip path into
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
            got = master(t["take"], clip, t.get("target", target), fx=t.get("fx"), start=t.get("start", 0.0),
                         end=t.get("end"))
            log(f"{t['clip']}: installed, {got:.1f} LUFS")
        voices[t["text"]] = clip.replace(os.sep, "/")
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(voices.items(), key=lambda kv: kv[1])), f, indent=2, ensure_ascii=False)
        f.write("\n")
    return voices


def attach(node, voices, keys=(("text", "voice"),), only_missing=True):
    """Walk an adventure (or any part of it) and set `voice` on every message whose text is a key of `voices`
    (exact match). `keys` lists (text field, voice field) pairs to look at on any dict: add ("nudge",
    "nudge_voice") for hints, ("reason", "voice") for end screens. A show_dialogue's `prompt` gets its `voice`, and a
    random_message's `messages` their `voices` (same order, null for a line with no take). Returns how many were attached."""
    n = 0
    if isinstance(node, dict) and node.get("type") == "show_dialogue":
        p = node.get("prompt")
        if isinstance(p, str) and p in voices and not (only_missing and node.get("voice")):
            node["voice"] = voices[p]
            n += 1
    if isinstance(node, dict) and node.get("type") == "random_message" and isinstance(node.get("messages"), list):
        old = list(node.get("voices") or [])
        got = [(old[i] if i < len(old) and old[i] and only_missing else voices.get(m)) for i, m in enumerate(node["messages"])]
        if any(got):
            n += sum(1 for i, g in enumerate(got) if g and not (i < len(old) and old[i] == g))
            node["voices"] = got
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
    """A clip's length in seconds, cached. `path` is as the adventure writes it (audio/voice/x.mp3), read
    under `root` (the adventure folder). For staging that must last as long as a line (a pose held while she speaks);
    lines that follow lines use talk() instead. An MP3 is measured from its own frames (advkit.audio.mp3_seconds),
    the same on every machine: ffprobe's figure moves by a tenth of a second between ffmpeg versions, which made
    Blackmarsh's craft poses rebuild differently in CI (Dec 26 2026). Other formats still use ffprobe."""
    full = os.path.join(root, path)
    if full not in _SECONDS and full.lower().endswith(".mp3") and os.path.exists(full):
        try:
            from advkit.audio import mp3_seconds
        except ImportError:                                    # run from inside tools/advkit
            from audio import mp3_seconds
        secs = mp3_seconds(full)
        if secs > 0:
            _SECONDS[full] = secs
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

    A mark can name its word instead of a time, so a re-take re-times itself: {"floor_crack_4": {"CLINK": {"word":
    "CLINK", "nth": 1, "seconds": 4.7}}} is read from the clip's word timings, audio/voice/<clip>.words.json (a list of
    {"text", "start", "end"} in seconds into the installed clip: the alignment the take came with, shifted by its cut),
    the nth time the word is said (matched without case or punctuation); without timings it falls back to "seconds".
    """
    path = os.path.join(voice_dir, file)
    with open(path, encoding="utf-8") as f:
        table = json.load(f)

    def mark(clip, word):
        if clip not in table or word not in table[clip]:
            raise KeyError(f"{path}: no mark {word!r} for {clip}")
        at = _resolve_mark(voice_dir, clip, word, table[clip][word], path)
        audio = os.path.join(voice_dir, f"{clip}.mp3")
        if os.path.exists(audio) and at >= seconds(audio):
            raise ValueError(f"{path}: {clip} {word} at {at} s is past the end of the clip ({seconds(audio):.2f} s)")
        return at
    return mark


def _resolve_mark(voice_dir, clip, name, value, path):
    """A mark's time: a number as it is, or {"word", "nth", "seconds"} from the clip's word timings (else seconds)."""
    if not isinstance(value, dict):
        return float(value)
    timings = os.path.join(voice_dir, f"{clip}.words.json")
    if os.path.exists(timings):
        with open(timings, encoding="utf-8") as f:
            words = json.load(f)
        norm = lambda t: re.sub(r"[^a-z0-9']+", "", str(t).lower())
        want, nth = norm(value.get("word", name)), int(value.get("nth", 1))
        hits = [w for w in words if norm(w.get("text", "")) == want]
        if len(hits) >= nth:
            return float(hits[nth - 1]["start"])
        raise KeyError(f"{timings}: {value.get('word', name)!r} is said {len(hits)} time(s), not {nth} (re-mark {clip})")
    if "seconds" in value:
        return float(value["seconds"])
    raise KeyError(f"{path}: {clip} {name}: no word timings ({timings}) and no \"seconds\" to fall back on")


# ── lines that wait for each other ────────────────────────────────────────────────────────────────────────────────
# Effects that only show or sound (dropped harmlessly if the player leaves mid-talk) wait with their line; everything
# else changes the game and runs when the talk starts.
STAGING = frozenset("""message random_message play_sound visual_cue camera_zoom set_animation play_animation
set_character show_closeup""".split())


def _voiced(e):
    """A line with a voice: a voiced message, or a random_message with a clip for any of its lines."""
    if not isinstance(e, dict):
        return False
    if e.get("type") == "message":
        return bool(e.get("voice"))
    return e.get("type") == "random_message" and any(e.get("voices") or [])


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
    """Run talk() on every effect list in an adventure (or part of one) that says two or more voiced lines at once,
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


# ── a whole conversation, written as one list (Blackmarsh's way) ──────────────────────────────────────────────────
# chain()/chain_all() are talk()/queue_lines() for a generator that writes each exchange as one plain list of effects
# and turns them all into talks in one pass at the end. They differ from talk() where a live conversation needs it:
#   - a conditional_effect whose branches hold a voiced line counts as a voiced line (it starts its own beat);
#   - only `words` (messages and sounds) wait with their line; everything else runs in the first beat, which keeps the
#     effects before the second voiced line in their written order, the later lines' deeds just before the first line;
#   - a lone voiced line marked with beat() still gets its silence (and its sound) before it;
#   - a delay_then that ends a pose (stop_hiding) always waits for the last line, and that talk follows him out;
#   - a deed may not change what a later line's branch reads, and a branch may say one voiced line at most
#     (AssertionError naming the line: write two talks instead).
CHAIN_WORDS = frozenset({"message", "random_message", "play_sound"})   # words: said in their turn, never run ahead as deeds


def _said(e):
    """The voiced lines an effect says now: a voiced message (or random_message), or a conditional line's voiced branches."""
    if not isinstance(e, dict):
        return []
    if e.get("type") in ("message", "random_message"):
        return [e] if _voiced(e) else []
    if e.get("type") == "conditional_effect":
        return [x for x in e.get("then", []) + e.get("else", []) if isinstance(x, dict) and _voiced(x)]
    return []


def _beat_mark(e):
    """A line marked with beat(): (seconds of silence before it, the sound in that silence), popped; else None."""
    if isinstance(e, dict) and e.get("type") == "message" and "_beat" in e:
        return e.pop("_beat"), e.pop("_beat_sound", None)
    return None


def _split_words(e, words):
    """(words, deeds) of one effect: a conditional_effect splits into a words-only and a deeds-only copy."""
    if e.get("type") in words:
        return e, None
    if e.get("type") == "conditional_effect":
        def part(keep):
            d = {**e, "then": [x for x in e.get("then", []) if keep(x)], "else": [x for x in e.get("else", []) if keep(x)]}
            if not d["else"]:
                d.pop("else")
            return d if d["then"] or d.get("else") else None
        return part(lambda x: x.get("type") in words), part(lambda x: x.get("type") not in words)
    return None, e


def _reads_deep(n, out):
    """The flags, items and object states any condition under n reads."""
    if isinstance(n, dict):
        if n.get("type") in ("flag_is", "flag_not"):
            out.add(("flag", n["flag"]))
        if n.get("type") in ("has_item", "not_has_item"):
            out.add(("item", n["item"]))
        if n.get("type") == "object_state":
            out.add(("state", n["object"]))
        for v in n.values():
            _reads_deep(v, out)
    elif isinstance(n, list):
        for v in n:
            _reads_deep(v, out)
    return out


def _writes_basic(n, out):
    """The flags, items and object states any effect under n changes (same keys as _reads_deep)."""
    if isinstance(n, dict):
        t = n.get("type")
        if t == "set_flag":
            out.add(("flag", n["flag"]))
        if t in ("add_item", "remove_item"):
            out.add(("item", n["item"]))
        if t == "set_state":
            out.add(("state", n["object"]))
        for v in n.values():
            _writes_basic(v, out)
    elif isinstance(n, list):
        for v in n:
            _writes_basic(v, out)
    return out


def _bt(effects, wait=None, after_voice=False):   # a sequence beat, keys in advkit.adventure.BEAT's order
    d = {}
    if wait:
        d["wait"] = wait
    if after_voice:
        d["after_voice"] = True
    d["effects"] = list(effects)
    return d


def _seq(*beats, in_view=True):                    # advkit.adventure.SEQ
    return {"type": "sequence", "beats": list(beats), "in_view": in_view}


def chain(effects, gap=0.5, words=CHAIN_WORDS):
    """One effect list said as a conversation: returns the list to put in its place (a one-sequence list, or the
    effects as they are when there is nothing to wait for). Each voiced line after the first waits for the clip before
    it (after_voice) plus `gap` seconds and its beat() silence; a beat() with a sound plays that sound in the silence.
    No lock_input: a click skips a line and a new action drops the rest (the engine keeps every deed).

        chain([M("Psst.", voice=...), M("Who's there?", voice=...), SF("met"),
               beat(M("A friend.", voice=...), 1.5, "cough_pipe")])
    """
    voiced = [i for i, e in enumerate(effects) if _said(e)]
    if len(voiced) < 2:
        b = _beat_mark(effects[voiced[0]]) if voiced else None
        if b:   # a lone line after a beat: what changes the game at once, then the silence and the line
            i = voiced[0]
            stay = lambda e: e.get("type") in words or e.get("type") == "show_dialogue"
            return [_seq(_bt(effects[:i] + [e for e in effects[i + 1:] if not stay(e)] + ([{"type": "play_sound", "sound": b[1]}] if b[1] else [])),
                         _bt([effects[i]] + [e for e in effects[i + 1:] if stay(e)], wait=b[0]))]
        return effects
    now, later, deeds, pose_end = [], [], [], []   # now: up to the second voiced line; later: one list per later line
    for i, e in enumerate(effects):
        if _pose_end(e):
            pose_end.append(e)
        elif i < voiced[1]:
            now.append(e)
        else:
            if i in voiced:
                later.append([])
            w, d = _split_words(e, words)
            if d is not None:
                deeds.append(d)
            if w is not None:
                later[-1].append(w)
    for e in effects:
        if e.get("type") == "conditional_effect":
            for br in (e.get("then", []), e.get("else", [])):
                assert sum(bool(_said(x)) for x in br) < 2, \
                    f"a branch with several voiced lines inside a talk: {[x.get('text', '')[:40] for x in br]}"
    clash = _writes_basic(deeds, set()) & _reads_deep(later, set())
    assert not clash, f"a deed in this talk changes what a later line reads: {clash}: {[m['text'][:40] for m in _said(effects[voiced[0]])]}"
    first = now.index(effects[voiced[0]])
    b0 = _beat_mark(effects[voiced[0]])
    if b0:
        beats = [_bt(now[:first] + deeds + ([{"type": "play_sound", "sound": b0[1]}] if b0[1] else [])), _bt(now[first:], wait=b0[0])]
    else:
        beats = [_bt(now[:first] + deeds + now[first:])]
    for step in later:
        line = next(x for x in step if _said(x))
        b = _beat_mark(line) if line.get("type") == "message" else None
        if b and b[1]:   # a real silence, with its sound (a cough down the pipe), before the next speaker
            beats += [_bt([{"type": "play_sound", "sound": b[1]}], after_voice=True, wait=gap), _bt(step, wait=b[0])]
        else:
            beats.append(_bt(step, after_voice=True, wait=round(gap + (b[0] if b else 0), 2)))
    if pose_end:   # a pose held for the talk ends once the last line has been said, wherever he is by then
        beats.append(_bt([x for d in pose_end for x in d["effects"]], after_voice=True))
        return [_seq(*beats, in_view=False)]
    return [_seq(*beats)]


def chain_all(node, gap=0.5, words=CHAIN_WORDS):
    """chain() on every effect list in an adventure (or part of one), in place, outside in: a list's own result is
    walked too, so a branch inside a talk is chained in its turn. Lists with fewer than two voiced lines and no
    beat() come back unchanged (a condition list too)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any(x.get("type") for x in v):
                node[k] = chain(v, gap, words)
            chain_all(node[k], gap, words)
    elif isinstance(node, list):
        for v in node:
            chain_all(v, gap, words)


def unmarked(node):
    """The texts of lines still carrying a beat() mark (a beat on a line that is not voiced): should be empty."""
    out = []
    if isinstance(node, dict):
        if "_beat" in node:
            out.append(node.get("text"))
        for v in node.values():
            out += unmarked(v)
    elif isinstance(node, list):
        for v in node:
            out += unmarked(v)
    return out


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


def stamp_speakers(adventure, cues, names, voice_dir="audio/voice"):
    """Set `speaker` on every voiced message (and dialogue prompt, and random_message) from who speaks its clip in the voice cues (no guessing from the text):
    `names` maps a cue voice to the speaker's name (setting.speakers key), or None for the hero narrating (left
    unnamed). A clip spoken in one voice gets that voice's name; a clip with several voices gets no speaker and
    `lip_sync: false` when any of them isn't the hero's (`names` value None), so his mouth stays still while someone
    else talks. A line that already has a `speaker` or `portrait` is left alone. Returns how many lines it named."""
    by_clip = speakers_by_clip(cues, voice_dir)
    hero = {v for v, n in names.items() if n is None}
    n = 0
    for m in _messages(adventure, [], ("message", "show_dialogue", "random_message")):
        if m.get("type") == "random_message":   # every voiced line of it, one speaker between them
            vs = set().union(*[by_clip.get(c) or set() for c in m.get("voices") or [] if c]) if any(m.get("voices") or []) else None
        else:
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


def _messages(node, out, types=("message",)):
    if isinstance(node, dict):
        if node.get("type") in types:
            out.append(node)
        for v in node.values():
            _messages(v, out, types)
    elif isinstance(node, list):
        for v in node:
            _messages(v, out, types)
    return out


# ── what is voiced, and what lost its voice ───────────────────────────────────────────────────────────────────────
def _lines(node, out):
    """(text field, voice field, owner dict) for every spoken line: messages, random_message lines, dialogue prompts,
    hints (text and nudge), end screens, patrol warnings (warn_message, warn_voice), setting.item_tip."""
    if isinstance(node, dict):
        if node.get("type") == "message" and isinstance(node.get("text"), str):
            out.append(("text", "voice", node))
        elif node.get("type") == "show_dialogue" and isinstance(node.get("prompt"), str):
            out.append(("prompt", "voice", node))
        elif node.get("type") == "random_message" and isinstance(node.get("messages"), list):
            vs = node.get("voices") or []
            for i, m in enumerate(node["messages"]):
                out.append(("text", "voice", {"text": m, "voice": vs[i] if i < len(vs) else None}))
        elif node.get("type") == "game_over" and isinstance(node.get("reason"), str):
            if node.get("voice_parts"):   # said in turn: the reason alone, then each part alone (its own line)
                # a reason with no take of its own may be read by a part's take (reason + part: one recording per
                # name, Blackmarsh's win card): report() checks the part against both wordings (`_with_reason`)
                bare = not node.get("voice")
                out.append(("reason", "voice", node))
                for p in node.get("epilogue") or []:
                    if isinstance(p, dict) and isinstance(p.get("text"), str):
                        out.append(("text", "voice", {**p, "_with_reason": f"{node['reason']} {p['text']}",
                                                      "_reason_of": node}
                                    if bare and p.get("voice") and not p.get("narrator") else p))
                for k, v in node.items():
                    if k != "epilogue":
                        _lines(v, out)
                return out
            parts = [p for p in node.get("epilogue") or [] if isinstance(p, dict) and p.get("voice")
                     and not p.get("narrator")]
            for p in node.get("epilogue") or []:   # a narrator's closing line is its own take, said last
                if isinstance(p, dict) and p.get("narrator") and isinstance(p.get("text"), str):
                    out.append(("text", "voice", p))
            if node.get("voice") or not parts:
                out.append(("reason", "voice", node))
            # a part's own voice reads the reason with that part (the card's voice when the game_over has none)
            for p in parts:
                out.append(("text", "voice", {"text": f"{node['reason']} {p.get('text', '')}", "voice": p["voice"]}))
            for k, v in node.items():
                if k != "epilogue":
                    _lines(v, out)
            return out
        elif isinstance(node.get("warn_message"), str):   # a patrol's (or a stop's) warning, read with warn_voice
            out.append(("warn_message", "warn_voice", node))
        elif "type" not in node and isinstance(node.get("text"), str) and ("nudge" in node or "voice" in node):
            out.append(("text", "voice", node))
            if isinstance(node.get("nudge"), str):
                out.append(("nudge", "nudge_voice", node))
        # setting.item_tip: a line the player reads (voiced only in its object form, {text, voice})
        tip = node.get("item_tip")
        if isinstance(tip, str):
            out.append(("text", "voice", {"text": tip}))
        elif isinstance(tip, dict) and isinstance(tip.get("text"), str):
            out.append(("text", "voice", tip))
            if isinstance(tip.get("touch_text"), str):   # the words a touch screen shows, with their own take
                out.append(("touch_text", "touch_voice", tip))
        for k, v in node.items():
            if k != "item_tip":
                _lines(v, out)
    elif isinstance(node, list):
        for v in node:
            _lines(v, out)
    return out


TEMPLATED = re.compile(r"\{(item|object)\}", re.I)


def _catch_alls(node, out=None):
    """The lines _lines() doesn't see, for report(): a combination's `message` (with its `voice`), and every catch-all
    written as a bare string or a `{text}` with no voice (setting, view and object `fallbacks`, an item's `fallback`;
    a `{text, voice}` entry is already one of _lines()'s). Returns [(text field, voice field, owner dict, kind)] with
    kind "combination", "catch-all" or "templated" (a catch-all with {item} or {object} in it: no take can say the
    filled-in name, so it is a caption by design, counted on its own)."""
    out = [] if out is None else out

    def pool(p):
        if isinstance(p, dict) and "text" not in p:        # fallbacks: {verb: [lines], empty: {...}, self: {...}}
            for v in p.values():
                pool(v)
        elif isinstance(p, list):
            for x in p:
                pool(x)
        elif isinstance(p, str) or (isinstance(p, dict) and isinstance(p.get("text"), str)
                                    and "voice" not in p and "nudge" not in p):
            n = {"text": p} if isinstance(p, str) else p
            if n["text"].strip():
                out.append(("text", "voice", n, "templated" if TEMPLATED.search(n["text"]) else "catch-all"))
    if isinstance(node, dict):
        for key in ("fallbacks", "fallback"):
            if isinstance(node.get(key), (dict, list, str)):
                pool(node[key])
        if isinstance(node.get("combinations"), list):
            for c in node["combinations"]:
                if isinstance(c, dict) and isinstance(c.get("message"), str) and c["message"].strip():
                    out.append(("message", "voice", c, "combination"))
        for k, v in node.items():
            if k not in ("fallbacks", "fallback", "combinations"):
                _catch_alls(v, out)
    elif isinstance(node, list):
        for v in node:
            _catch_alls(v, out)
    return out


def _head_of(text, recorded):
    """The clip says the line's first words exactly (a win card's first sentence voiced, the rest read): not reworded."""
    return isinstance(text, str) and any(text.startswith(r.rstrip()) and len(r.strip()) >= 12 for r in recorded)


def stale(adventure, voices):
    """The texts of lines whose `voice` is a clip recorded for other words (report()'s "reworded"): they need a new take."""
    return [r["text"] for r in report(adventure, voices)["reworded"]]


def report(adventure, voices):
    """What is voiced. `voices` is the text -> clip map (audio/voice/voices.json). Returns a dict:
    voiced / unvoiced (line counts), reworded (lines whose `voice` is a clip recorded for other words: they say the
    old words; a clip that says the line's first words exactly is a voiced head, not reworded), could_attach (lines with a recorded take but no `voice`) and unused (clips in the map no line uses).
    The counts include what a stuck player hears: combination messages and the catch-alls (setting, view and object
    `fallbacks`, an item's `fallback`); `silent` says how many of the unvoiced are which ({"combination": n,
    "catch-all": n}), and `templated` counts the catch-alls with {item} or {object} in them, which are captions by
    design (no take can say the filled-in name) and are in neither count.
    Missing files are the validator's job."""
    by_clip = {}
    for text, clip in voices.items():
        by_clip.setdefault(clip, []).append(text)
    voiced = unvoiced = templated = 0
    reworded, could, used, silent = [], [], set(), {}
    extra = _catch_alls(adventure)
    templated = sum(1 for *_, kind in extra if kind == "templated")
    kinds = {id(n): kind for _, _, n, kind in extra}
    lines = _lines(adventure, []) + [x[:3] for x in extra if x[3] != "templated"]
    # a voice_parts card's unvoiced reason that a part's take reads (recorded as reason + part) is voiced with that part
    read = {id(n["_reason_of"]) for _, _, n in lines
            if n.get("_with_reason") in by_clip.get(n.get("voice"), ())}
    for tk, vk, n in lines:
        text, clip = n.get(tk), n.get(vk)
        if not clip and tk == "reason" and id(n) in read:
            continue
        if not clip and id(n) in kinds:
            silent[kinds[id(n)]] = silent.get(kinds[id(n)], 0) + 1
        if clip:
            voiced += 1
            used.add(clip)
            # an epilogue card (game_over.epilogue): the clip may read the reason and one of its parts
            alts = [f"{text} {p.get('text', '')}" for p in n.get("epilogue", [])] \
                if n.get("type") == "game_over" and not n.get("voice_parts") else \
                [n["_with_reason"]] if n.get("_with_reason") else []
            if clip in by_clip and not any(t in by_clip[clip] or _head_of(t, by_clip[clip]) for t in [text] + alts):
                reworded.append({"text": text, "voice": clip, "recorded": by_clip[clip][0]})
        else:
            unvoiced += 1
            if text in voices:
                could.append({"text": text, "voice": voices[text]})
    unused = sorted(c for c in by_clip if c not in used)
    return {"voiced": voiced, "unvoiced": unvoiced, "reworded": reworded, "could_attach": could, "unused": unused,
            "rewordings": rewordings(adventure, voices, unused), "silent": silent, "templated": templated}


REWORDED_RATIO = 0.75


def _norm(t):
    return re.sub(r"\s+", " ", str(t).replace("\u201c", '"').replace("\u201d", '"')
                  .replace("\u2018", "'").replace("\u2019", "'")).strip()


def rewordings(adventure, voices, unused, min_ratio=REWORDED_RATIO):
    """For each unused clip, the unvoiced line it was most likely recorded for: a line reworded after recording loses
    its clip (voices attach by exact text), so its clip goes unused and the line goes silent. Pairs a clip's recorded
    words (voices.json) with the closest unvoiced line by difflib ratio (at least `min_ratio`). Returns
    [{"clip", "recorded", "now", "ratio"}]. The validator does the same (tools/lint/reworded.mjs)."""
    by_clip = {}
    for text, clip in voices.items():
        by_clip.setdefault(clip, []).append(text)
    lines, seen = [], set()
    for tk, vk, n in _lines(adventure, []):
        t = n.get(tk)
        if isinstance(t, str) and not n.get(vk) and t not in seen:
            seen.add(t)
            lines.append((t, _norm(t)))
    out = []
    for clip in unused:
        best = None
        for rec in by_clip.get(clip, []):
            r = _norm(rec)
            for t, nt in lines:
                if 2 * min(len(r), len(nt)) / ((len(r) + len(nt)) or 1) < min_ratio:
                    continue
                q = difflib.SequenceMatcher(None, r, nt).ratio()
                if q >= min_ratio and (best is None or q > best["ratio"]):
                    best = {"clip": clip, "recorded": rec, "now": t, "ratio": q}
        if best:
            out.append(best)
    return out


def _around(a, b, n=90):
    """Both texts from a little before where they first differ (a shared opening shown as "…"), at most n long."""
    k = 0
    while k < len(a) and k < len(b) and a[k] == b[k]:
        k += 1
    start = a.rfind(" ", 0, k - 20) + 1 if k > 30 else 0

    def cut(t):
        x = ("…" if start else "") + t[start:]
        return x[:n - 1] + "…" if len(x) > n else x
    return cut(a), cut(b)


def say_reworded(p):
    """The line --report (and the validator) prints for a rewording."""
    was, now = _around(p["recorded"], p["now"])
    return (f"reworded: \"{was}\" (clip {p['clip']}) is now \"{now}\" ({round(p['ratio'] * 100)}% alike): "
            f"revert the words, split the new words into their own line, or re-record")


def map_from_adventure(adventure):
    """The text -> clip map an adventure's own `voice` fields make (for an adventure that never kept a voices.json):
    every voiced line's exact text and its clip. Used by --report when audio/voice/voices.json is missing, and by
    --write-map to start one."""
    out = {}
    for tk, vk, n in _lines(adventure, []):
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


def _objects_by_view(adventure, prefix="", exclude=None):
    objs = {o.get("id"): o for o in adventure.get("objects", [])}
    for v in adventure.get("views", []):
        if not _in_scope(v.get("id", ""), prefix, exclude):
            continue
        yield v, [objs[i] for i in v.get("objects", []) if i in objs]


def _view_events(adventure, vid):
    """Events whose trigger names this view (view_is, however deep): their lines are said in it."""
    def names(c):
        if isinstance(c, dict):
            return (c.get("type") == "view_is" and c.get("view") == vid) or any(names(x) for x in c.get("conditions", []))
        return isinstance(c, list) and any(names(x) for x in c)
    return [e for e in adventure.get("events", []) if names(e.get("trigger"))]


def scoped(adventure, prefix="", exclude=None):
    """The adventure as a scoped report sees it: the views in scope, the objects they list, the events said in them.
    Unscoped (no prefix, no exclude) it is the adventure itself."""
    if not prefix and not _excludes(exclude):
        return adventure
    views, objs, evs = [], {}, {}
    for v, os_ in _objects_by_view(adventure, prefix, exclude):
        views.append(v)
        objs.update({o["id"]: o for o in os_})
        evs.update({id(e): e for e in _view_events(adventure, v["id"])})
    return {"views": views, "objects": list(objs.values()), "events": list(evs.values())}


def coverage(adventure, prefix="", exclude=None):
    """Voice coverage by room: for each view (id starting with `prefix`, not with any `exclude` prefix), the unique
    spoken texts in its objects' interactions, its hints, its on_enter and the events that fire in it, and how many
    are voiced. Works from the lines' own `voice` fields (no voices.json needed). Returns [(view id, voiced, total)]."""
    return [(vid, sum(seen.values()), len(seen)) for vid, seen in _coverage_seen(adventure, prefix, exclude)]


def _coverage_seen(adventure, prefix="", exclude=None):
    """[(view id, {text: voiced})] for coverage() and coverage_total()."""
    out = []
    for v, objs in _objects_by_view(adventure, prefix, exclude):
        seen = {}
        for tk, vk, n in _lines([objs, v.get("hints", []), v.get("on_enter", []), _view_events(adventure, v["id"])], []):
            t = n.get(tk)
            if isinstance(t, str) and t.strip():
                seen[t] = seen.get(t) or bool(n.get(vk))
        if seen:
            out.append((v["id"], seen))
    return out


def coverage_total(adventure, prefix="", exclude=None):
    """The rooms' lines counted once across the game (a line two rooms share, like cell and cell_night's objects,
    counts once): (voiced, total). coverage()'s per-room rows summed count such a line in each room."""
    allseen = {}
    for _, seen in _coverage_seen(adventure, prefix, exclude):
        for t, ok in seen.items():
            allseen[t] = allseen.get(t) or ok
    return sum(allseen.values()), len(allseen)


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


def payoff(adventure):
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
            elif node.get("type") == "game_over" and not node.get("voice") and not any(
                    isinstance(p, dict) and p.get("voice") for p in node.get("epilogue") or []):
                note(node.get("reason"), ["win" if str(node.get("result", "")).lower() == "win" else "death"])
            for k, v in node.items():
                if k not in ("when", "conditions", "trigger"):
                    visit(v, why if isinstance(node.get("type"), str) else [])
        elif isinstance(node, list):
            for v in node:
                visit(v, why)
    visit(adventure, [])
    return out


def print_report(r, log=print):
    log(f"voices: {r['voiced']} lines voiced, {r['unvoiced']} not; {len(r['reworded'])} reworded since recording, "
        f"{len(r['could_attach'])} could be attached, {len(r['unused'])} clips unused")
    sil = r.get("silent") or {}
    if sil:
        log("  of the lines not voiced: " + ", ".join(
            f"{n} {'combination line' if k == 'combination' else 'catch-all'}{'' if n == 1 else 's'}"
            for k, n in sorted(sil.items())) + " (what a player hears trying an item on the wrong thing)")
    if r.get("templated"):
        log(f"  captions by design: {r['templated']} catch-all line{'' if r['templated'] == 1 else 's'} with "
            f"{{item}} or {{object}} in {'it' if r['templated'] == 1 else 'them'} (no take can say the filled-in "
            f"name; counted in neither number: a name-free line can be recorded)")
    for x in r["reworded"]:
        log(f"  reworded: \"{x['text'][:70]}\" plays {x['voice']} (recorded as \"{x['recorded'][:50]}\")")
    paired = {p["clip"] for p in r.get("rewordings", [])}
    for p in r.get("rewordings", []):
        log(f"  {say_reworded(p)}")
    for c in r["unused"]:
        if c not in paired:
            log(f"  unused clip: {c}")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 else 2
    if argv[1] in ("--report", "--write-map"):
        rest = [a for a in argv[2:] if not a.startswith("--")]
        opt = lambda name: argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
        path = next((a for a in rest if a.endswith(".json")), "adventure.json")
        with open(path, encoding="utf-8") as f:
            scn = json.load(f)
        vmap = os.path.join(os.path.dirname(os.path.abspath(path)), "audio", "voice", "voices.json")
        if argv[1] == "--write-map":
            # start (or refresh) voices.json from the lines' own voice fields; entries already in it are kept
            old = {}
            if os.path.exists(vmap):
                with open(vmap, encoding="utf-8") as f:
                    old = json.load(f)
            new = {**map_from_adventure(scn), **old}
            with open(vmap, "w", encoding="utf-8") as f:
                json.dump(dict(sorted(new.items())), f, indent=2, ensure_ascii=False)
                f.write("\n")
            print(f"{vmap}: {len(new)} lines ({len(new) - len(old)} new)")
            return 0
        if os.path.exists(vmap):
            with open(vmap, encoding="utf-8") as f:
                voices = json.load(f)
        else:
            voices = map_from_adventure(scn)
            print(f"note: no {os.path.relpath(vmap)}; using the adventure's own voice fields (start one with --write-map)")
        prefix, exclude = opt("--views") or "", opt("--exclude")
        r = report(scoped(scn, prefix, exclude), voices)
        if prefix or exclude:
            full = report(scn, voices)   # a clip is unused only if no line anywhere plays it
            r["unused"], r["rewordings"] = full["unused"], full["rewordings"]
            print(f"scope: views {prefix or ''}*{f', not {exclude}*' if exclude else ''} (their objects, hints, entry lines and events)")
        print_report(r)
        if "--payoff" in argv:
            pay = payoff(scoped(scn, prefix, exclude))
            print(f"payoff lines not voiced (scored, a death, a win, a new phase: record these first): {len(pay)}")
            for x in pay:
                print(f"  [{x['why']}] {x['text'][:100]}")
        rows = coverage(scn, prefix, exclude)
        if rows:
            tv, tt = coverage_total(scn, prefix, exclude)
            print(f"coverage by room{f' ({prefix}*)' if prefix else ''}{f', not {exclude}*' if exclude else ''}: "
                  f"{tv} of {tt} different lines voiced ({100 * tv // max(1, tt)}%; each counted once, though a "
                  f"room's own count below includes the lines it shares with another room)")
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
