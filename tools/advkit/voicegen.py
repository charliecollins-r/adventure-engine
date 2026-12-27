"""advkit.voicegen: record voice takes through the ElevenLabs text-to-speech API, one take per line, never fetched twice.

The recording half of the voice pipeline (advkit.voice installs and attaches what this records; musicgen.py and
soundgen.py are its twins for music and effects). It reads the same takes file `voice.py` installs from:

    {"voice_id": "<ElevenLabs voice id, the default for every take>", "model": "eleven_v4", "target_lufs": -16,
     "takes": [{"take": "audio/voice/source/hero_v1/intro_1.mp3", "clip": "intro_1",
                "text": "The line exactly as the game shows it.", "tag": "[dazed, to herself]",
                "voice_id": "<optional: this take's own voice>"}, ...]}

For every take whose raw file (`take`, relative to the adventure folder) doesn't exist yet it POSTs
`{tag} {text}` to /v1/text-to-speech/<voice_id> (model `eleven_v4` unless the file or take names another), saves the
mp3 at `take`, and appends a line to `credits.log` in that take's folder: date, clip, characters sent, credits (the
response's Character-Cost header; else the estimate, marked "~"). A take that exists is skipped, so re-running spends
nothing, and nothing is ever retried: every call is billed. Then `python3 tools/advkit/voice.py <takes file>` trims,
masters and installs the clips, and the generator attaches them by exact text.

The rate: Eleven v4 bills about 0.44 credits a character on the standard library voices the shipped games use, the
narrator "David" included (Blackmarsh's batches 11-13 and Halfmoon's takes: credits / characters in their logs).
RATE is that number; `estimate()` uses it, and the budget is checked before every call against what the adventure's
logs already hold (`spent()` over every credits.log under audio/voice/source/).

The key is never read from a file or printed: the session's network proxy adds it to requests to api.elevenlabs.io
(a network secret on the environment), or set ELEVENLABS_API_KEY outside such a session; it goes to curl through
its config on stdin, never on a command line. Never use the ElevenLabs connector for a batch, and never paste a key
into chat or code.

    python3 tools/advkit/voicegen.py scripts/voice_takes.json --budget 9000 [--dry-run] [clip ...]
    python3 tools/advkit/voicegen.py --spent .            # credits logged under audio/voice/source/ so far
    python3 tools/advkit/voicegen.py --estimate scripts/voice_takes.json   # what the missing takes would cost
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
MODEL = "eleven_v4"
RATE = 0.44          # credits per character sent, Eleven v4, standard library voices (measured, Dec 2026)
NARRATOR = "ppLqTilh7rH7fbUVlXsf"   # "David", the platform narrator (owner's pick, Dec 19 2026)
LOG = "credits.log"
__all__ = ["RATE", "NARRATOR", "spoken", "request_body", "missing", "estimate", "spent", "fetch", "record"]


def spoken(take):
    """What is sent for a take: its performance tag, then its text (the tag is read as direction, not said)."""
    tag = (take.get("tag") or "").strip()
    return f"{tag} {take['text']}".strip() if tag else take["text"]


def request_body(take, model=MODEL):
    return {"text": spoken(take), "model_id": take.get("model") or model}


def missing(spec, root, clips=None):
    """The takes of `spec` to record: those named (all if none) whose raw file doesn't exist under `root`."""
    return [t for t in spec.get("takes", []) if (not clips or t["clip"] in clips)
            and not os.path.exists(os.path.join(root, t["take"]))]


def estimate(takes, rate=RATE):
    """Credits the takes would cost at `rate` a character (rounded up)."""
    n = sum(len(spoken(t)) for t in takes)
    return int(-(-n * rate // 1))


def spent(root):
    """Credits logged under <root>/audio/voice/source (every credits.log there; estimates counted as logged)."""
    total = 0
    base = os.path.join(root, "audio", "voice", "source")
    for d, _, files in os.walk(base):
        if LOG not in files:
            continue
        for line in open(os.path.join(d, LOG), encoding="utf-8"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 4 and parts[3].lstrip("~").isdigit():
                total += int(parts[3].lstrip("~"))
    return total


def fetch(take, voice_id, root, model=MODEL):
    """Record one take to <root>/<take>; returns its credit cost (logged or estimated), or None on failure."""
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    out_path = os.path.join(root, take["take"])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    body = json.dumps(request_body(take, model))
    with tempfile.TemporaryDirectory() as tmp:
        hdr, out = os.path.join(tmp, "h"), os.path.join(tmp, "x.mp3")
        cfg = f'header = "xi-api-key: {key}"\n' if key else ""
        r = subprocess.run(["curl", "-sS", "-K", "-", "-X", "POST", API.format(voice=voice_id),
                            "-H", "Content-Type: application/json", "--max-time", "300", "--data-binary", body,
                            "-D", hdr, "-o", out, "-w", "%{http_code}"], input=cfg, capture_output=True, text=True)
        heads = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip()
                 for l in open(hdr).read().splitlines() if ":" in l} if os.path.exists(hdr) else {}
        if r.stdout.strip() != "200":
            print(f"  {take['clip']}: HTTP {r.stdout.strip()}: "
                  f"{open(out, errors='replace').read()[:300] if os.path.exists(out) else r.stderr}")
            return None
        os.replace(out, out_path)
    cost = heads.get("character-cost")
    logged = cost if cost and cost.isdigit() else f"~{estimate([take])}"
    with open(os.path.join(os.path.dirname(out_path), LOG), "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{take['clip']}\t{len(spoken(take))}\t{logged}\n")
    print(f"  {take['clip']}: {len(spoken(take))} characters, {logged} credits -> {take['take']}")
    return int(logged.lstrip("~"))


def record(spec_path, budget=None, clips=None, dry_run=False, root=None, fetch_fn=None):
    """Record every missing take of the takes file at `spec_path` (root: the adventure folder, default the file's
    folder's parent). A take that would take the logged spend over `budget` stops the run before it is sent.
    Returns (takes recorded, credits)."""
    # looked up at call time, so a test's fake fetch (patched on the module) is the one that runs
    if fetch_fn is None:
        fetch_fn = globals()['fetch']
    spec = json.load(open(spec_path, encoding="utf-8"))
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(spec_path)))
    todo = missing(spec, root, clips)
    used, n = 0, 0
    print(f"{len(todo)} take(s) to record, about {estimate(todo)} credits at {RATE} a character; "
          f"{spent(root)} logged so far" + (f", budget {budget}" if budget is not None else ""))
    for t in todo:
        voice_id = t.get("voice_id") or spec.get("voice_id")
        if not voice_id:
            sys.exit(f"{t['clip']}: no voice_id (cast the speaker first: the concept doc's candidates, then the "
                     "casting page; put the id on the take or the file)")
        if budget is not None and spent(root) + estimate([t]) > budget:
            sys.exit(f"over budget: {spent(root)} credits logged, {t['clip']} about {estimate([t])}, budget {budget}: "
                     "ask the owner before going over the approved cap")
        if dry_run:
            print(f"  [dry run] {t['clip']}: {len(spoken(t))} characters, about {estimate([t])} credits")
            continue
        c = fetch_fn(t, voice_id, root, t.get("model") or spec.get("model") or MODEL)
        if c is None:
            sys.exit(f"{t['clip']} failed: nothing retried (every call is billed); fix the cause and run again")
        used, n = used + c, n + 1
    return n, used


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("takes", nargs="?")
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--budget", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--spent")
    ap.add_argument("--estimate", action="store_true")
    a = ap.parse_args(argv)
    if a.spent:
        print(f"{spent(a.spent)} credits logged under {a.spent}/audio/voice/source")
        return
    if not a.takes:
        ap.error("a takes file (scripts/voice_takes.json)")
    if a.estimate:
        spec = json.load(open(a.takes, encoding="utf-8"))
        todo = missing(spec, os.path.dirname(os.path.dirname(os.path.abspath(a.takes))), a.clips)
        print(f"{len(todo)} take(s), {sum(len(spoken(t)) for t in todo)} characters, about {estimate(todo)} credits")
        return
    n, used = record(a.takes, a.budget, a.clips, a.dry_run)
    print(f"recorded {n} take(s), {used} credits")


if __name__ == "__main__":
    main()
