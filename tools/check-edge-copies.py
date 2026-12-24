#!/usr/bin/env python3
"""Rooms must never share a copied edge strip.

Gemini, handed one room as a reference, copies its frame: the same trunk, vines, flowers and big leaf down one side of
every room drawn with it attached (Follow the Water, Dec 21 2026: up to 59% of the right third identical between two
rooms; the owner: "it's going to scream AI created"). This tool compares every pair of rooms in an adventure, side by
side, on the left third and the right third: the share of near-identical pixels (sum of |R|+|G|+|B| differences at most
12) with both pictures read at 240x135, nearest neighbour. Near-black pixels (no channel over 40) don't count: every room
of a game shares its shadow and backdrop fill from one palette, which matched up to 13% between Follow the Water rooms
drawn apart, while a copied strip matches in its leaves, trunks and flowers (35-43% with them alone).

    python3 tools/check-edge-copies.py adventures/<id>/adventure.json [--max 10] [--dark 40] [--all] [--json]

A pair over --max percent (default 10) on either side fails (exit 1). Close-ups (views with `back_label`) are skipped,
and a picture used by two views is compared once. Accept a pair by design in the adventure's
`metadata.lint.edge_copies`, an object of "a|b": "reason" (view ids, either order): one room seen twice, a stair two
rooms share. A stale entry (the pair is under the bar) is reported, not failed.
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np
from PIL import Image

SIZE = (240, 135)
THIRD = 72          # 30% of 240
TOLERANCE = 12      # sum of absolute RGB differences that still counts as the same pixel
DARK = 40           # a pixel with no channel over this is shadow or backdrop fill, never counted (--dark 0 counts it)


def read(path):
    return np.asarray(Image.open(path).convert('RGB').resize(SIZE, Image.NEAREST)).astype(np.int16)


def shared(a, b, dark=DARK):
    """{'left': %, 'right': %}: the share of each outer third of two pictures that is near-identical in both and
    brighter than `dark` (near-black shadow fill is left out)."""
    out = {}
    for side, sl in (('left', slice(0, THIRD)), ('right', slice(SIZE[0] - THIRD, SIZE[0]))):
        same = np.abs(a[:, sl] - b[:, sl]).sum(2) <= TOLERANCE
        if dark:
            same &= np.maximum(a[:, sl].max(2), b[:, sl].max(2)) > dark
        out[side] = float(same.mean() * 100)
    return out


def rooms(adventure_path):
    """[(view id, picture path)] for every walking room (no close-ups), one per picture."""
    adv = json.load(open(adventure_path, encoding='utf-8'))
    base = os.path.dirname(os.path.abspath(adventure_path))
    views = adv.get('views', [])
    if isinstance(views, dict):
        views = [dict(id=k, **v) for k, v in views.items()]
    seen, out = set(), []
    for v in views:
        bg = v.get('background_file') or v.get('background')
        if not isinstance(bg, str) or v.get('back_label'):
            continue
        path = os.path.join(base, bg)
        if path in seen or not os.path.exists(path):
            continue
        seen.add(path)
        out.append((v['id'], path))
    return adv, out


def pair_key(a, b):
    return '|'.join(sorted((a, b)))


def check(adventure_path, limit=10.0, dark=DARK):
    """(failures, accepted, stale, all pairs): each pair as (key, side, percent)."""
    adv, rs = rooms(adventure_path)
    exempt = {pair_key(*k.split('|', 1)): why
              for k, why in ((adv.get('metadata') or {}).get('lint') or {}).get('edge_copies', {}).items()}
    pics = {vid: read(path) for vid, path in rs}
    pairs, failures, accepted = [], [], []
    over = set()
    for (va, _), (vb, _) in itertools.combinations(rs, 2):
        key = pair_key(va, vb)
        for side, pct in shared(pics[va], pics[vb], dark).items():
            pairs.append((key, side, pct))
            if pct > limit:
                over.add(key)
                (accepted if key in exempt else failures).append((key, side, pct))
    stale = sorted(k for k in exempt if k not in over)
    return failures, accepted, stale, pairs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('adventure')
    ap.add_argument('--max', type=float, default=10.0, help='the most a pair may share on one side, in percent')
    ap.add_argument('--dark', type=int, default=DARK, help='pixels with no channel over this are not counted (0: all)')
    ap.add_argument('--all', action='store_true', help='print every pair, highest first')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    failures, accepted, stale, pairs = check(args.adventure, args.max, args.dark)
    if args.json:
        print(json.dumps({'failures': failures, 'accepted': accepted, 'stale': stale}, indent=2))
    else:
        name = os.path.basename(os.path.dirname(os.path.abspath(args.adventure)))
        top = sorted(pairs, key=lambda p: -p[2])
        for key, side, pct in (top if args.all else []):
            print(f'  {pct:5.1f}%  {side:5}  {key}')
        for key, side, pct in sorted(accepted, key=lambda p: -p[2]):
            print(f'accepted: {key} share {pct:.0f}% of the {side} third (metadata.lint.edge_copies)')
        for key in stale:
            print(f'stale exemption: {key} is under {args.max:g}% on both sides; drop it from metadata.lint.edge_copies')
        for key, side, pct in sorted(failures, key=lambda p: -p[2]):
            print(f'COPIED EDGE: {key} share {pct:.0f}% of the {side} third (bar {args.max:g}%): give each room its '
                  f'own edge (redraw the room whole with the old one attached as an example)')
        worst = f', worst {top[0][2]:.0f}% ({top[0][1]}, {top[0][0]})' if top else ''
        print(f'{name}: {len(pairs) // 2} room pairs checked{worst}; {len(failures)} over {args.max:g}%')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
