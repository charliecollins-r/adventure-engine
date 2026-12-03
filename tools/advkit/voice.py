"""advkit.voice: install recorded voice takes and attach them to the lines they speak.

One shared step for every scenario (it replaces each showcase's own installer):

    takes (raw files, one take per line, kept untouched in audio/voice/source/)
      -> trim the silence at both ends, master to -16 LUFS under a limiter        install()
      -> audio/voice/<clip>.mp3, plus audio/voice/voices.json (exact text -> clip)
      -> the generator puts `voice` on every message whose text matches        attach()

A takes file (JSON) lists what to install:

    {"target_lufs": -16,
     "takes": [{"take": "audio/voice/source/r6/lock_no_clue.mp3", "clip": "lock_no_clue",
                "text": "Hmm. I don't know the colors yet. Grandpa hid a clue somewhere!"}, ...]}

`text` is the line exactly as the game shows it (no performance tags such as [puzzled]); `clip` is the file name
under audio/voice/ without .mp3; optional `start` (seconds) cuts the head of a take (a tag the voice read
out), optional `fx` adds ffmpeg filters (a muffled voice through a door). An installed clip is left alone unless `force=True`, so running it again is a
no-op (a scenario's `make.py audio` can call it every time).

CLI (from a scenario folder):  python3 <path to tools>/advkit/voice.py scripts/voice_takes.json [--force]
Needs ffmpeg.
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


def master(src, dst, target=-16.0, trim=True, fx=None, bitrate="128k", start=0.0):
    """Skip the first `start` seconds (a spoken performance cue to cut), trim (optional), apply extra ffmpeg filters `fx` (optional), and level `src` to `target` LUFS with a
    -1.5 dBTP-ish limiter, mono 44.1 kHz, written to `dst`. Returns the measured loudness of `dst`."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        chain = [TRIM] if trim else []
        if fx:
            chain.append(fx)
        _ff(*(["-ss", f"{start:.3f}"] if start else []), "-i", src, *(["-af", ",".join(chain)] if chain else []), "-ar", "44100", "-ac", "1", wav)
        gain = target - lufs(wav)
        for _ in range(3):   # the limiter shaves a little loudness: measure again and make up for it
            _ff("-i", wav, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false", "-ar", "44100",
                "-ac", "1", "-b:a", bitrate, dst)
            got = lufs(dst)
            if abs(got - target) <= 0.4:
                break
            gain += target - got
    return got


def install(takes, voice_dir="audio/voice", target=-16.0, force=False, map_file="voices.json", log=print):
    """Install each take ({take, clip, text, fx?, start?}) as voice_dir/<clip>.mp3 and merge text -> clip path into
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
            got = master(t["take"], clip, target, fx=t.get("fx"), start=t.get("start", 0.0))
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


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        spec = json.load(f)
    install(spec["takes"], spec.get("voice_dir", "audio/voice"), spec.get("target_lufs", -16.0),
            force="--force" in argv)
    return 0


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        sys.exit("advkit.voice needs ffmpeg")
    sys.exit(main(sys.argv))
