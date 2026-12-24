"""ElevenLabs sound generation: one raw take per sound, declared in a spec JSON, never fetched twice.

A spec is {"sounds": [{"name", "seconds", "prompt", "influence"?: 0.5, "loop"?: false, ...}, ...]}; every other key (where the
take is mastered to, its loudness) belongs to the adventure's own script. Each take lands at <raw>/<name>.mp3 and
each call's credit cost (the response's character-cost header) is appended to <raw>/credits.log. A sound that
already has a take is skipped, so re-running spends nothing; --redo fetches a plainly wrong take again (counted).

Needs ELEVENLABS_API_KEY (sent in the xi-api-key header through curl's config on stdin: never on a command line,
never printed). Not part of any build step, since it spends credits: run it by hand, then the adventure's build
masters the takes.

    python3 tools/advkit/soundgen.py --spec scripts/recorded_sfx.json --raw audio/source/sfx [--redo] [name ...]
    python3 tools/advkit/soundgen.py --spent audio/source/sfx      # credits logged so far
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

URL = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128"
__all__ = ["request_body", "missing", "fetch", "spent"]


def request_body(s):
    """The JSON body for one sound: its prompt, length (0.5-30 s) and prompt influence (default 0.5); `loop: true`
    asks for a take that loops seamlessly (a room bed: its end runs into its start, so it is played as cut)."""
    secs = float(s["seconds"])
    if not 0.5 <= secs <= 30:
        raise ValueError(f"{s['name']}: seconds must be 0.5-30, not {secs}")
    body = {"text": s["prompt"], "duration_seconds": secs, "prompt_influence": s.get("influence", 0.5)}
    if s.get("loop"):
        body["loop"] = True
    return body


def missing(spec, raw, names=None, redo=False):
    """The sounds of `spec` to fetch: those named (all if none) without a take in `raw` (or all named, with redo)."""
    return [s for s in spec["sounds"] if (not names or s["name"] in names)
            and (redo or not os.path.exists(os.path.join(raw, f"{s['name']}.mp3")))]


def spent(raw):
    """Credits logged in <raw>/credits.log."""
    log = os.path.join(raw, "credits.log")
    if not os.path.exists(log):
        return 0
    return sum(int(l.split("\t")[3]) for l in open(log) if l.count("\t") >= 3 and l.split("\t")[3].strip().isdigit())


def fetch(s, raw):
    """Fetch one take to <raw>/<name>.mp3; returns its credit cost (an int, or None on failure)."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set")
    os.makedirs(raw, exist_ok=True)
    body = json.dumps(request_body(s))
    with tempfile.TemporaryDirectory() as tmp:
        hdr, out = os.path.join(tmp, "h"), os.path.join(tmp, "x.mp3")
        r = subprocess.run(["curl", "-sS", "-K", "-", "-X", "POST", URL, "-H", "Content-Type: application/json",
                            "--data-binary", body, "-D", hdr, "-o", out, "-w", "%{http_code}"],
                           input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
        heads = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip()
                 for l in open(hdr).read().splitlines() if ":" in l} if os.path.exists(hdr) else {}
        if r.stdout.strip() != "200":
            print(f"  {s['name']}: HTTP {r.stdout.strip()}: {open(out, errors='replace').read()[:300] if os.path.exists(out) else r.stderr}")
            return None
        os.replace(out, os.path.join(raw, f"{s['name']}.mp3"))
    cost = heads.get("character-cost", "?")
    with open(os.path.join(raw, "credits.log"), "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{s['name']}\t{s['seconds']} s\t{cost}\n")
    print(f"  {s['name']}: {s['seconds']} s, {cost} credits -> {raw}/{s['name']}.mp3")
    return int(cost) if cost.isdigit() else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--spent", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args(argv)
    if a.spent or not a.spec:
        print(f"{spent(a.raw)} credits logged in {a.raw}/credits.log")
        return
    for s in missing(json.load(open(a.spec)), a.raw, a.names, a.redo):
        fetch(s, a.raw)
    print(f"{spent(a.raw)} credits logged in {a.raw}/credits.log")


if __name__ == "__main__":
    main()
