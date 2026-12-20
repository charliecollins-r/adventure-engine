"""advkit.imagegen: make or edit a picture with a Gemini image model (Nano Banana), from a prompt and references.

The owner's runbook steps become calls: one complete prompt, the pictures to attach in order, and where the result
goes. The API key is never read here: the session's network proxy adds it to requests to the Gemini API (a network
secret on the environment, header x-goog-api-key). Run outside such a session, set GEMINI_API_KEY instead.

    python3 tools/advkit/imagegen.py models                                   # free: the image models this key can use
    python3 tools/advkit/imagegen.py make "prompt" out.png [--ref a.png ...] [--aspect 16:9] [--model m] [--budget 2] [--dry-run]
    python3 tools/advkit/imagegen.py spent adventures/<id>                     # what the adventure's pictures cost so far

    from advkit import imagegen
    imagegen.generate("Repaint ONLY the magenta area ...", "backgrounds/edit_raw/door.png",
                      refs=["backgrounds/attic.webp", "backgrounds/edit_masks/door.png"], aspect="16:9")

Every call is logged (model, prompt, refs, output, its cost) to imagegen-log.jsonl beside the output, so an adventure's art
spend can be counted (`imagegen.py spent adventures/<id>`), and `--budget` (or ADVKIT_IMAGE_BUDGET_USD) refuses a call
that would take the adventure over it. Each picture costs money: the agent guide's "Making the pictures yourself" says
how to spend little (many things on one sheet, the cheap model for icons and props, no test pictures). A reply that holds no picture (a refusal, text only) raises ImageGenError with
the model's own words; nothing is retried here, since every call is billed.
"""
import argparse, base64, hashlib, io, json, os, shutil, sys, time

API = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = os.environ.get("ADVKIT_IMAGE_MODEL", "gemini-3.1-flash-image")  # the house-style model: 2.5 moved layouts and missed grids
# US$ per output picture at the default 1K size (Google's pricing page, Dec 2026; check https://ai.google.dev/pricing).
# A reference picture costs about $0.0006 more, so it is left out. A model not listed counts as the dearest one.
PRICE = {"gemini-2.5-flash-image": 0.039, "gemini-3.1-flash-image": 0.067, "gemini-3.1-flash-image-preview": 0.067,
         "gemini-3-pro-image": 0.134, "gemini-3-pro-image-preview": 0.134}
LOG = "imagegen-log.jsonl"


def price(model):
    return PRICE.get(model, max(PRICE.values()))


def budget_root(out):
    """The folder a budget counts: the nearest folder above `out` holding an adventure.json, else out's own folder."""
    d = os.path.dirname(os.path.abspath(out))
    while True:
        if os.path.exists(os.path.join(d, "adventure.json")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return os.path.dirname(os.path.abspath(out))
        d = up


def spent(root):
    """(US$, pictures) logged under a folder: every imagegen-log.jsonl in it, at today's prices."""
    usd, n = 0.0, 0
    for d, _, files in os.walk(root):
        if LOG in files:
            for line in open(os.path.join(d, LOG)):
                if line.strip():
                    usd += price(json.loads(line)["model"])
                    n += 1
    return round(usd, 3), n
ASPECTS = {"1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"}
MIME = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


class ImageGenError(RuntimeError):
    pass


def _headers():
    h = {"Content-Type": "application/json"}
    key = os.environ.get("GEMINI_API_KEY")
    if key:  # outside a cloud session; inside one the proxy adds it
        h["x-goog-api-key"] = key
    return h


def _post(url, body, timeout=180):
    import requests
    r = requests.post(url, json=body, headers=_headers(), timeout=timeout)
    if r.status_code != 200:
        raise ImageGenError(f"HTTP {r.status_code}: {r.text[:500]}")
    return r.json()


def _get(url, timeout=30):
    import requests
    r = requests.get(url, headers=_headers(), timeout=timeout)
    if r.status_code != 200:
        raise ImageGenError(f"HTTP {r.status_code}: {r.text[:500]}")
    return r.json()


def request_body(prompt, refs=(), aspect=None):
    """The generateContent body: the prompt, then each reference picture in the order given."""
    if not prompt or not prompt.strip():
        raise ValueError("an empty prompt")
    parts = [{"text": prompt}]
    for path in refs:
        ext = os.path.splitext(path)[1].lower()
        if ext not in MIME:
            raise ValueError(f"{path}: references must be PNG, WebP or JPEG")
        with open(path, "rb") as f:
            parts.append({"inline_data": {"mime_type": MIME[ext], "data": base64.b64encode(f.read()).decode()}})
    config = {"responseModalities": ["IMAGE"]}
    if aspect:
        if aspect not in ASPECTS:
            raise ValueError(f"aspect {aspect!r} is not one of {sorted(ASPECTS)}")
        config["imageConfig"] = {"aspectRatio": aspect}
    return {"contents": [{"role": "user", "parts": parts}], "generationConfig": config}


def picture_from(reply):
    """The first picture in a generateContent reply, as a PIL image; ImageGenError with the model's words if none."""
    from PIL import Image
    words = []
    for cand in reply.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            blob = part.get("inlineData") or part.get("inline_data")
            if blob and str(blob.get("mimeType") or blob.get("mime_type") or "").startswith("image/"):
                img = Image.open(io.BytesIO(base64.b64decode(blob["data"], validate=True)))
                img.load()  # a broken file fails here, not later
                return img
            if part.get("text"):
                words.append(part["text"])
        if cand.get("finishReason") not in (None, "STOP"):
            words.append(f"(finish reason {cand['finishReason']})")
    block = (reply.get("promptFeedback") or {}).get("blockReason")
    if block:
        words.append(f"(blocked: {block})")
    raise ImageGenError("no picture in the reply: " + (" ".join(words)[:500] or "empty"))


def generate(prompt, out, refs=(), aspect=None, model=None, dry_run=False, log=True, post=_post, budget=None):
    """Make one picture and save it at out (PNG, WebP or JPEG by extension). Returns the saved path.
    budget: US$ the adventure may spend in all (default ADVKIT_IMAGE_BUDGET_USD); a call that would go over it is
    refused before anything is sent (spent() over budget_root(out))."""
    model = model or DEFAULT_MODEL
    body = request_body(prompt, refs, aspect)
    budget = budget if budget is not None else (float(os.environ["ADVKIT_IMAGE_BUDGET_USD"])
                                                if os.environ.get("ADVKIT_IMAGE_BUDGET_USD") else None)
    if budget is not None:
        usd, n = spent(budget_root(out))
        if usd + price(model) > budget + 1e-9:
            raise ImageGenError(f"over budget: ${usd:.2f} spent on {n} pictures, this one ${price(model):.3f}, "
                                f"budget ${budget:.2f}")
    if dry_run:
        print(f"[dry run] {model}: {len(prompt)} characters, {len(refs)} reference(s) -> {out}")
        return None
    t0 = time.time()
    img = picture_from(post(f"{API}/models/{model}:generateContent", body))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ext = os.path.splitext(out)[1].lower()
    if ext in (".jpg", ".jpeg"):
        img = img.convert("RGB")
    img.save(out, lossless=True) if ext == ".webp" else img.save(out)
    if log:
        root = budget_root(out)
        entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "model": model, "out": _rel(out, root),
                 "refs": [_rel(keep_ref(r, out), root) for r in refs], "aspect": aspect, "size": list(img.size), "seconds": round(time.time() - t0, 1),
                 "usd_est": price(model), "prompt": prompt}
        with open(os.path.join(os.path.dirname(os.path.abspath(out)), LOG), "a") as f:
            f.write(json.dumps(entry) + "\n")
    return out


def _rel(path, root):
    return os.path.relpath(os.path.abspath(path), root).replace(os.sep, "/")


def keep_ref(ref, out):
    """A reference picture the adventure can find again: one already inside the adventure (budget_root(out)) as it is;
    one from anywhere else copied to refs/ beside out (named by its content, so a copy is made once), so every picture
    can be made again from the repository alone. Returns the path to log."""
    root = budget_root(out)
    if os.path.abspath(ref).startswith(root + os.sep):
        return ref
    with open(ref, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:10]
    stem, ext = os.path.splitext(os.path.basename(ref))
    dest = os.path.join(os.path.dirname(os.path.abspath(out)), "refs", f"{stem}-{digest}{ext}")
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(ref, dest)
    return dest


def image_models(get=_get):
    """The model ids this key can call that make pictures (free to ask)."""
    names, token = [], ""
    while True:
        page = get(f"{API}/models?pageSize=200" + (f"&pageToken={token}" if token else ""))
        for m in page.get("models", []):
            name = m.get("name", "").removeprefix("models/")
            if "image" in name and "generateContent" in (m.get("supportedGenerationMethods") or []):
                names.append(name)
        token = page.get("nextPageToken")
        if not token:
            return sorted(names)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("models", help="list the image models this key can use (free)")
    sp = sub.add_parser("spent", help="US$ and pictures logged under a folder (an adventure)")
    sp.add_argument("root")
    mk = sub.add_parser("make", help="make one picture")
    mk.add_argument("prompt", help="the prompt, or @file to read it from a file")
    mk.add_argument("out")
    mk.add_argument("--ref", action="append", default=[], help="a reference picture, in order (repeatable)")
    mk.add_argument("--aspect")
    mk.add_argument("--model")
    mk.add_argument("--dry-run", action="store_true")
    mk.add_argument("--budget", type=float, help="US$ the adventure may spend in all (or ADVKIT_IMAGE_BUDGET_USD)")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "models":
            print("\n".join(image_models()) or "(none)")
            return 0
        if a.cmd == "spent":
            usd, n = spent(a.root)
            print(f"${usd:.2f} on {n} pictures")
            return 0
        prompt = open(a.prompt[1:]).read() if a.prompt.startswith("@") else a.prompt
        saved = generate(prompt, a.out, a.ref, a.aspect, a.model, a.dry_run, budget=a.budget)
        if saved:
            print(saved)
        return 0
    except (ImageGenError, ValueError, OSError) as e:
        print(f"imagegen: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
