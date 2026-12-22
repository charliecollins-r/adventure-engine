"""ElevenLabs Music: one raw take per piece, declared in a spec JSON, never fetched twice (soundgen.py's twin).

A spec is {"pieces": [{"name", "seconds", "prompt", "est_credits"?, ...}, ...]}; every other key (the loop's tempo and
beats, its loudness, where it plays) belongs to the adventure's own music script. Each take lands at
<raw>/<name>.mp3 and each call is appended to <raw>/credits.log: the response's character-cost header when it sends
one, else the spec's `est_credits` marked "~" (the Music API has returned no cost header so far, so the estimate is
what is counted). A piece that already has a take is skipped, so re-running spends nothing.

Needs ELEVENLABS_API_KEY (sent in the xi-api-key header through curl's config on stdin: never on a command line,
never printed). Not part of any build step, since it spends credits: run it by hand, then the adventure's build cuts
the loops.

    python3 tools/advkit/musicgen.py --spec scripts/music_takes.json --raw audio/music/source [name ...]
    python3 tools/advkit/musicgen.py --spent audio/music/source      # credits logged so far
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

URL = "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128"
__all__ = ["request_body", "missing", "fetch", "spent"]


def request_body(p):
    """The JSON body for one piece: its prompt and length (10-120 s here), always instrumental."""
    secs = float(p["seconds"])
    if not 10 <= secs <= 120:
        raise ValueError(f"{p['name']}: seconds must be 10-120, not {secs}")
    return {"prompt": p["prompt"], "music_length_ms": int(secs * 1000), "model_id": p.get("model", "music_v1"),
            "force_instrumental": True}


def missing(spec, raw, names=None):
    """The pieces of `spec` to fetch: those named (all if none) without a take in `raw`."""
    return [p for p in spec["pieces"] if (not names or p["name"] in names)
            and not os.path.exists(os.path.join(raw, f"{p['name']}.mp3"))]


def spent(raw):
    """Credits logged in <raw>/credits.log (estimates, marked ~, counted as logged)."""
    log = os.path.join(raw, "credits.log")
    if not os.path.exists(log):
        return 0
    total = 0
    for line in open(log):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 4 and parts[3].lstrip("~").isdigit():
            total += int(parts[3].lstrip("~"))
    return total


def fetch(p, raw):
    """Fetch one take to <raw>/<name>.mp3; returns its credit cost (logged or estimated), or None on failure."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set")
    os.makedirs(raw, exist_ok=True)
    body = json.dumps(request_body(p))
    with tempfile.TemporaryDirectory() as tmp:
        hdr, out = os.path.join(tmp, "h"), os.path.join(tmp, "x.mp3")
        r = subprocess.run(["curl", "-sS", "-K", "-", "-X", "POST", URL, "-H", "Content-Type: application/json",
                            "--max-time", "600", "--data-binary", body, "-D", hdr, "-o", out, "-w", "%{http_code}"],
                           input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
        heads = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip()
                 for l in open(hdr).read().splitlines() if ":" in l} if os.path.exists(hdr) else {}
        if r.stdout.strip() != "200":
            print(f"  {p['name']}: HTTP {r.stdout.strip()}: {open(out, errors='replace').read()[:300] if os.path.exists(out) else r.stderr}")
            return None
        os.replace(out, os.path.join(raw, f"{p['name']}.mp3"))
    cost = heads.get("character-cost")
    logged = cost if cost and cost.isdigit() else f"~{int(p.get('est_credits', 0))}"
    with open(os.path.join(raw, "credits.log"), "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{p['name']}\t{p['seconds']} s\t{logged}\n")
    print(f"  {p['name']}: {p['seconds']} s, {logged} credits -> {raw}/{p['name']}.mp3")
    return int(logged.lstrip("~"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--spent", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args(argv)
    if a.spent or not a.spec:
        print(f"{spent(a.raw)} credits logged in {a.raw}/credits.log")
        return
    for p in missing(json.load(open(a.spec)), a.raw, a.names):
        fetch(p, a.raw)
    print(f"{spent(a.raw)} credits logged in {a.raw}/credits.log")


if __name__ == "__main__":
    main()
