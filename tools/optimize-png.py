#!/usr/bin/env python3
"""Shrink PNGs for an adventure package. Used by tools/pack-adventure.mjs on the packed COPIES only; never run it on a
adventure's own files.

Reads a JSON list of jobs on stdin, [{"in": path, "out": path}, ...], writes each smaller PNG to "out" and prints one
JSON line per job: {"in", "out", "before", "after", "how"}. When nothing beats the original, "out" is not written and
"after" equals "before".

Lossless (default): oxipng or optipng if installed; otherwise Pillow with zlib level 9 and the smallest pixel format
that holds the picture exactly (a palette when it has 256 colours or fewer, RGB when every pixel is opaque, grey when
it has no colour). Every result is decoded again and compared with the original: if a single pixel differs, it is
thrown away.

--lossy (or "lossy": true on one job): pngquant if installed, else Pillow's 256-colour quantizer (with dithering). Pixels change; check the sprites
in the game before you publish a lossy package.

Needs Pillow and NumPy (pip install pillow numpy).
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

LOSSY = '--lossy' in sys.argv


def rgba(data):
    im = Image.open(io.BytesIO(data))
    im.load()
    return np.asarray(im.convert('RGBA'))


def cli(cmd, src_bytes):
    """Run a PNG optimiser on a temp copy; return the new bytes (or None)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'a.png')
        with open(p, 'wb') as f:
            f.write(src_bytes)
        r = subprocess.run([c.replace('{f}', p) for c in cmd], capture_output=True)
        if r.returncode not in (0, 98, 99) or not os.path.exists(p):   # pngquant: 98/99 = quality/size not met
            return None
        with open(p, 'rb') as f:
            return f.read()


def pillow_lossless(data):
    im = Image.open(io.BytesIO(data))
    im.load()
    icc = im.info.get('icc_profile')
    a = np.asarray(im.convert('RGBA'))
    cands = []

    def enc(img, **kw):
        b = io.BytesIO()
        if icc:
            kw['icc_profile'] = icc
        img.save(b, 'PNG', optimize=True, **kw)
        return b.getvalue()

    opaque = bool((a[..., 3] == 255).all())
    grey = bool((a[..., 0] == a[..., 1]).all() and (a[..., 1] == a[..., 2]).all())
    if grey:
        cands.append(enc(Image.fromarray(a[..., 0], 'L') if opaque else Image.fromarray(a[..., [0, 3]], 'LA')))
    cands.append(enc(Image.fromarray(a[..., :3], 'RGB') if opaque else Image.fromarray(a, 'RGBA')))
    flat = a.reshape(-1, 4)
    keys = flat.view(np.uint32).ravel()
    uniq, inv = np.unique(keys, return_inverse=True)
    if len(uniq) <= 256:
        pal = uniq.view(np.uint8).reshape(-1, 4)
        p = Image.fromarray(inv.reshape(a.shape[:2]).astype(np.uint8), 'P')
        p.putpalette(pal[:, :3].ravel().tolist())
        kw = {}
        if not opaque:
            kw['transparency'] = bytes(pal[:, 3].tolist())
        cands.append(enc(p, **kw))
    return min(cands, key=len)


def pillow_lossy(data):
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    q = im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    b = io.BytesIO()
    q.save(b, 'PNG', optimize=True)
    return b.getvalue()


def job(j):
    with open(j['in'], 'rb') as f:
        src = f.read()
    best, how = src, []
    if j.get('lossy', LOSSY):   # one lossy pass (--lossy, or a job's own "lossy": true): the smallest quantized picture
        lossy = []
        if shutil.which('pngquant'):
            lossy.append(('pngquant', lambda: cli(['pngquant', '--force', '--skip-if-larger', '--speed', '1', '--output', '{f}', '{f}'], src)))
        else:
            lossy.append(('pillow-quantize', lambda: pillow_lossy(src)))
        for name, fn in lossy:
            try:
                out = fn()
            except Exception:
                out = None
            if out and len(out) < len(best):
                best, how = out, [name]
    # lossless passes on whatever we have now; each must decode to exactly the same pixels
    lossless = []
    if shutil.which('oxipng'):
        lossless.append(('oxipng', lambda b: cli(['oxipng', '-o', '4', '--strip', 'safe', '-q', '{f}'], b)))
    elif shutil.which('optipng'):
        lossless.append(('optipng', lambda b: cli(['optipng', '-o2', '-quiet', '{f}'], b)))
    lossless.append(('pillow', pillow_lossless))
    ref = rgba(best)
    for name, fn in lossless:
        try:
            out = fn(best)
        except Exception:
            continue
        if not out or len(out) >= len(best):
            continue
        got = rgba(out)
        if got.shape != ref.shape or not np.array_equal(got, ref):
            continue   # not pixel-identical: never ship it as lossless
        best = out
        how.append(name)
    if best is not src:
        with open(j['out'], 'wb') as f:
            f.write(best)
    return {'in': j['in'], 'out': j['out'], 'before': len(src), 'after': len(best), 'how': '+'.join(how) or 'kept'}


def main():
    jobs = json.load(sys.stdin)
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as ex:
        for r in ex.map(job, jobs):
            print(json.dumps(r), flush=True)


if __name__ == '__main__':
    main()
