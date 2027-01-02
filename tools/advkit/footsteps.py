"""The shared footstep library: recorded steps on fifteen surfaces that any adventure can use.

tools/sounds/footsteps/<surface>/step_01.mp3 … are single steps cut from one ElevenLabs sound-generation take per
surface (one person walking in soft-soled leather boots, close and dry), mastered mono at 64 kbps to the footsteps
target (-24 LUFS, tools/advkit/audio.py TARGETS; measured looped as the loudness check measures a short clip).
tools/sounds/footsteps/index.json lists every surface: its files, their measured loudness, the take's prompt and
what it cost. The takes themselves are kept, mono 64 kbps, in tools/sounds/footsteps/source/<surface>.mp3, so the
steps can be cut again (`build()`).

An adventure never points at the library: a package must carry its own files. `use_surface()` copies a surface's
steps into the adventure's audio folder and returns the block the schema takes, for `character.footsteps` or a
view's `walk_area.footsteps`:

    from advkit import footsteps
    steps = footsteps.use_surface(SCN, "wood_boards")              # → audio/steps/wood_boards_step_1.mp3 …
    character["footsteps"] = steps                                 # {"sounds": [...], "volume": 0.4}
    view["walk_area"]["footsteps"] = footsteps.use_surface(SCN, "carpet", volume=0.35)

A builder who wants another surface records their own take (advkit.soundgen, a 5 s take of someone walking) and
cuts it with `cut_steps()`; never code-made noise steps (tools/sfx.py footstep() is a stand-in only).

    python3 tools/advkit/footsteps.py --list                       # the surfaces
    python3 tools/advkit/footsteps.py --build [surface ...]        # re-cut steps from the kept takes (no credits)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(os.path.dirname(HERE), "sounds", "footsteps")
INDEX = os.path.join(LIBRARY, "index.json")
SR = 44100
TARGET = -24.0          # audio.TARGETS["footsteps"] is the heard range; the files are mastered to -24
BITRATE = "64k"
__all__ = ["LIBRARY", "surfaces", "steps", "use_surface", "cut_steps", "step_period", "build"]


def _index(index=None):
    with open(index or INDEX) as f:
        return json.load(f)


def surfaces(index=None):
    """The library's surface names, in index order."""
    return [s["name"] for s in _index(index)["surfaces"]]


def steps(surface, index=None, library=None):
    """Absolute paths of a surface's step files, in order. Raises KeyError for an unknown surface."""
    for s in _index(index)["surfaces"]:
        if s["name"] == surface:
            return [os.path.join(library or LIBRARY, surface, f) for f in s["files"]]
    raise KeyError(f"footsteps: no surface {surface!r} (one of {', '.join(surfaces(index))})")


def use_surface(adventure_dir, surface, dest="audio/steps", volume=0.4, count=None, prefix=None, index=None,
                library=None):
    """Copy `surface`'s steps into `<adventure_dir>/<dest>/` as `<prefix>_step_N.mp3` (prefix: the surface name) and
    return the footsteps block, `{"sounds": [relative paths], "volume": volume}`, for `character.footsteps` or a
    view's `walk_area.footsteps`. `count` takes only the first N steps (the engine wants at least two so no step
    plays twice running). Files already there with the same bytes are left alone, so a generator can call it on
    every build."""
    src = steps(surface, index, library)
    if count is not None:
        if count < 2:
            raise ValueError("footsteps: count must be 2 or more (the engine never plays one step twice running)")
        src = src[:count]
    prefix = prefix or surface
    out_dir = os.path.join(adventure_dir, dest)
    os.makedirs(out_dir, exist_ok=True)
    sounds = []
    for i, path in enumerate(src, 1):
        name = f"{prefix}_step_{i}.mp3"
        dst = os.path.join(out_dir, name)
        if not (os.path.exists(dst) and _same(path, dst)):
            shutil.copyfile(path, dst)
        sounds.append(f"{dest.strip('/')}/{name}")
    return {"sounds": sounds, "volume": volume}


def _same(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read() == fb.read()


# ── cutting a take into steps ────────────────────────────────────────────────────────────────────────────────────

def _load(path):
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "s.f32")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", raw],
                       check=True)
        return np.fromfile(raw, "<f4").astype(np.float64)


def _envelope(x, secs=0.03, hop=0.005):
    w = max(1, int(SR * secs))
    e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same"))
    return e[::max(1, int(SR * hop))]


def step_period(x, lo=0.38, hi=0.85, hop=0.005):
    """The walk's step period in seconds, from the autocorrelation of the envelope's rises between `lo` and `hi`. A
    take whose feet alternate loud and soft also peaks at two steps, so the shortest lag in range that is a local peak
    at 0.6 of the best is taken as the period."""
    e = _envelope(x, hop=hop)
    d = np.maximum(np.diff(e), 0.0)
    d = d - d.mean()
    ac = np.correlate(d, d, "full")[len(d) - 1:]
    a, b = int(lo / hop), min(len(ac) - 1, int(hi / hop) + 1)
    if b <= a + 2:
        return lo
    seg = ac[a:b]
    top = float(seg.max())
    for k in range(1, len(seg) - 1):          # the shortest lag that is a strong local peak
        if seg[k] >= seg[k - 1] and seg[k] >= seg[k + 1] and seg[k] >= 0.6 * top:
            return (a + k) * hop
    return (a + int(np.argmax(seg))) * hop


def cut_steps(x, n=8, secs=0.5, period=None, thresh=0.25, lead=0.015, pre=0.35):
    """Single steps cut from a take of someone walking (`x`: mono samples at SR, or a file path). Onsets are found on
    a 30 ms envelope at `thresh` of its peak, at least 0.6 of the step period apart (`period`, else step_period());
    each step runs from `lead` before its onset for `secs` or until just before the next onset, with a 3 ms fade in
    and a fade out over its last 60%. A step whose lead-in is already louder than `pre` of its own peak (the last step's tail) is dropped. Of the
    rest, the `n` whose peaks sit nearest the median are kept (the most even set), in the take's order."""
    if isinstance(x, str):
        x = _load(x)
    x = np.asarray(x, dtype=np.float64)
    pre_ratio = pre
    hop = 0.005
    per = period or step_period(x)
    e = _envelope(x, hop=hop)
    pk = float(e.max()) or 1.0
    gap = int(0.6 * per / hop)
    onsets, i = [], 0
    while i < len(e):
        if e[i] > pk * thresh:
            j = i
            while j > 0 and e[j - 1] < e[j] and e[j - 1] > pk * 0.05:
                j -= 1
            onsets.append(j)
            i = j + gap
        else:
            i += 1
    cuts = []
    for k, o in enumerate(onsets):
        start = max(0, int((o * hop - lead) * SR))
        end = int(o * hop * SR + secs * SR)
        if k + 1 < len(onsets):
            end = min(end, int((onsets[k + 1] * hop - lead) * SR))
        c = x[start:end].copy()
        if len(c) < int(0.18 * SR):
            continue
        pre = e[max(0, o - int(0.05 / hop)):max(1, o - 1)]
        if len(pre) and pre.max() > pre_ratio * e[o:o + int(0.2 / hop)].max():
            continue                                    # still ringing from the last step
        fi = int(0.003 * SR)
        c[:fi] *= np.linspace(0, 1, fi)
        fo = int(len(c) * 0.6)
        c[-fo:] *= np.linspace(1, 0, fo) ** 1.5
        cuts.append(c)
    if not cuts:
        return []
    peaks = np.array([np.abs(c).max() for c in cuts])
    keep = np.argsort(np.abs(peaks - np.median(peaks)))[:n]
    return [cuts[k] for k in sorted(keep)]


def _save(x, dst):
    """Mastered mono at BITRATE to TARGET (measured looped, as the loudness check does); returns the LUFS."""
    sys.path.insert(0, os.path.dirname(HERE))
    from advkit import audio
    x = np.asarray(x, dtype=np.float64)
    x = x / max(1e-9, float(np.abs(x).max())) * 0.7
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "x.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        wav], input=(x * 32767).astype("<i2").tobytes(), check=True)
        return audio.master(wav, dst, TARGET, channels=1, bitrate=BITRATE, short=True)


def build(names=None, index=None, library=None):
    """Re-cut every surface (or those named) from its kept take, source/<surface>.mp3, into <surface>/step_NN.mp3,
    and write each surface's files and measured loudness back into index.json. Spends no credits. A surface's
    `cut` entry in the index overrides cut_steps()'s arguments (`period`, `secs`, `thresh`, `n`, `pre`)."""
    library = library or LIBRARY
    index = index or os.path.join(library, "index.json")
    data = _index(index)
    for s in data["surfaces"]:
        if names and s["name"] not in names:
            continue
        cuts = cut_steps(os.path.join(library, "source", f"{s['name']}.mp3"), **s.get("cut", {}))
        d = os.path.join(library, s["name"])
        if os.path.isdir(d):
            shutil.rmtree(d)
        files, levels = [], []
        for i, c in enumerate(cuts, 1):
            f = f"step_{i:02d}.mp3"
            levels.append(round(_save(c, os.path.join(d, f)), 1))
            files.append(f)
        s["files"], s["lufs"] = files, levels
        print(f"{s['name']:14s} {len(files)} steps  " + " ".join(f"{v:.1f}" for v in levels))
    with open(index, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", action="store_true", help="list the surfaces")
    ap.add_argument("--build", action="store_true", help="re-cut the steps from the kept takes")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args(argv)
    if a.build:
        build(a.names or None)
    else:
        for s in _index()["surfaces"]:
            print(f"{s['name']:14s} {len(s['files'])} steps  {s['label']}")


if __name__ == "__main__":
    main()
