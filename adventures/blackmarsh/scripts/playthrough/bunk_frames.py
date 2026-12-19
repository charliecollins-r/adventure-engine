#!/usr/bin/env python3
"""Check every captured frame of Gus getting in and out of his bunk (bunk_frames.cjs) for a missing head.

    python3 adventures/blackmarsh/scripts/playthrough/bunk_frames.py <raw-dir> <out-dir> [--prefix after_]

For each frame: the Gus the page drew at that moment (bunk_frames.cjs's log: the pose object or his standing sprite,
its box, the frame of its sheet it shows and its CSS filter) is the expected figure. The captured frame is cut back to
that sprite's own pixels, and each of its opaque pixels is scored in sprite space against the room painting the engine
shows (two robust per-channel colour fits soak up the camera, the evening dimming and the night filter). Only pixels
whose sprite colour stands out from the painting under them count. His head is the top quarter of the figure's
opaque rows. A frame is flagged when
  - fewer than 90% of his head's distinctive pixels show him (the head is missing or cut),
  - fewer than 85% of the whole figure's do (a blank or half-drawn frame), or
  - no Gus at all, or two at once, is drawn.
Frames with a dialogue box up are skipped (the box dims the stage), and so are black frames (the wake's black
hold, a fade to black for sleep): their brightest 2% darker than DARK.
Writes <out-dir>/<prefix><sequence>_frames.png (every frame, flagged ones framed in red) and
<out-dir>/<prefix><sequence>_flagged.png, and prints a table. Exit 1 when any frame is flagged.
"""
import bisect
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
SCN = os.path.join(ROOT, 'adventures', 'blackmarsh')
_sheets = {}
HEAD_MIN, BODY_MIN = 0.9, 0.85
DARK = 24          # a frame whose brightest 2% is darker than this is a fade to black: nothing to see, nothing to check


def sheet(url):
    path = os.path.join(ROOT, 'adventures', url.split('/adventures/', 1)[1].split('?')[0])
    if path not in _sheets:
        _sheets[path] = Image.open(path).convert('RGBA')
    return _sheets[path]


def px(v):
    return [float(x) for x in re.findall(r'-?[\d.]+', v)]


def shown_sprite(g):
    """The part of its sheet the page shows in the box (RGBA, sheet pixels), as the box's CSS background says."""
    im = sheet(g['url'])
    sw, sh = px(g['size']) if g['size'] not in ('auto', '') else (im.width, im.height)
    bx, by = px(g['pos'])[:2]
    kx, ky = im.width / sw, im.height / sh
    # the box's own size (cw x ch) is in stage px, before the stage's zoom and the camera; w x h is on screen
    crop = im.crop((round(-bx * kx), round(-by * ky), round((-bx + g['cw']) * kx), round((-by + g['ch']) * ky)))
    return np.asarray(crop).astype(int)


_bgs = {}


def background(file):
    if file not in _bgs:
        _bgs[file] = np.asarray(Image.open(os.path.join(SCN, file)).convert('RGB')).astype(int)
    return _bgs[file]


def css_filter(rgb, f):
    """A CSS filter chain (brightness, saturate, sepia, hue-rotate, contrast) on an RGB array, as the Filter Effects
    spec defines them: the room's sprite_filter (night) applied to the figure the page should draw."""
    out = rgb.astype(float) / 255
    for name, arg in re.findall(r'([a-z-]+)\(([^)]*)\)', f or ''):
        v = float(re.findall(r'-?[\d.]+', arg)[0]) / (100 if arg.strip().endswith('%') else 1)
        if name == 'brightness':
            out = out * v
        elif name == 'contrast':
            out = (out - 0.5) * v + 0.5
        else:
            if name == 'saturate':
                M = [[.213 + .787 * v, .715 - .715 * v, .072 - .072 * v], [.213 - .213 * v, .715 + .285 * v, .072 - .072 * v],
                     [.213 - .213 * v, .715 - .715 * v, .072 + .928 * v]]
            elif name == 'sepia':
                a = 1 - v
                M = [[.393 + .607 * a, .769 - .769 * a, .189 - .189 * a], [.349 - .349 * a, .686 + .314 * a, .168 - .168 * a],
                     [.272 - .272 * a, .534 - .534 * a, .131 + .869 * a]]
            elif name == 'hue-rotate':
                c, s_ = np.cos(np.radians(v)), np.sin(np.radians(v))
                M = [[.213 + c * .787 - s_ * .213, .715 - c * .715 - s_ * .715, .072 - c * .072 + s_ * .928],
                     [.213 - c * .213 + s_ * .143, .715 + c * .285 + s_ * .140, .072 - c * .072 - s_ * .283],
                     [.213 - c * .213 - s_ * .787, .715 - c * .715 + s_ * .715, .072 + c * .928 + s_ * .072]]
            else:
                continue
            out = out @ np.array(M).T
        out = out.clip(0, 1)
    return (out * 255).round().astype(int)


def head_mask(alpha):
    """His head: the top quarter of the figure's rows."""
    ys = np.nonzero(alpha.any(1))[0]
    m = alpha.copy()
    if len(ys):
        m[int(ys.min() + 0.25 * (ys.max() - ys.min() + 1)):] = False
    return m


def fit(X, Y):
    """Per-channel gain and offset that takes colours X to Y, refitted on the pixels that agree (robust)."""
    keep = np.ones(len(X), bool)
    for _ in range(3):
        f = [np.polyfit(X[keep, c], Y[keep, c], 1) for c in range(3)]
        res = np.abs(np.stack([np.polyval(f[c], X[:, c]) for c in range(3)], 1) - Y).sum(1)
        nk = res < max(np.percentile(res, 70), 25)
        if nk.sum() < 20:
            break
        keep = nk
    return lambda Z: np.stack([np.polyval(f[c], Z[..., c]) for c in range(3)], -1)


def match(fr, g, bg_file):
    """(head, figure): of his pixels that stand out from the room behind him, the share the frame shows as him.

    Worked in the sprite's own pixels: each is found on screen through the box the page drew (getBoundingClientRect:
    the stage's zoom and the camera included) and in the room's painting through the box's stage position. The room's
    light (the evening dimming, the night's floodlight, a dialogue's shade) falls on both, so two colour fits are made:
    sprite → frame over his figure, painting → frame over the room round him. A pixel shows him when the frame is
    nearer his fitted colour than the room's. Only pixels where those two differ clearly are counted, and not the
    figure's edge (the screencast's frame is scaled down from deviceScaleFactor 2)."""
    S = shown_sprite(g)
    hs, ws = S.shape[:2]
    if hs < 4 or ws < 4:
        return None
    alpha = S[..., 3] > 128
    filt = g.get('filter')
    rgb = css_filter(S[..., :3], filt) if filt not in (None, 'none') else S[..., :3]
    flip = (g.get('tf') or '').startswith('matrix(-1')
    jj, ii = np.meshgrid(np.arange(-3, ws + 3), np.arange(-3, hs + 3))
    jx = (ws - 1 - jj) if flip else jj
    sx = g['x'] + (jx + 0.5) * g['w'] / ws          # screen
    sy = g['y'] + (ii + 0.5) * g['h'] / hs
    bgi = background(bg_file)
    gx = (g['left'] + (jj + 0.5) * g['cw'] / ws) * bgi.shape[1] / 960     # the painting (stage px → its pixels)
    gy = (g['top'] + (ii + 0.5) * g['ch'] / hs) * bgi.shape[0] / 540
    inside = (sx >= 0) & (sy >= 0) & (sx < fr.shape[1]) & (sy < fr.shape[0]) & (gx >= 0) & (gy >= 0) & (gx < bgi.shape[1]) & (gy < bgi.shape[0])
    F = np.zeros(sx.shape + (3,)); R = np.zeros(sx.shape + (3,))
    F[inside] = fr[sy[inside].astype(int), sx[inside].astype(int)]
    R[inside] = bgi[gy[inside].astype(int), gx[inside].astype(int)]
    A = np.zeros(sx.shape, bool); A[3:-3, 3:-3] = alpha
    G = np.zeros(sx.shape + (3,)); G[3:-3, 3:-3] = rgb
    body = ndimage.binary_erosion(A, iterations=1) & inside
    ring = ndimage.binary_dilation(A, iterations=3) & ~ndimage.binary_dilation(A, iterations=1) & inside
    if body.sum() < 30 or ring.sum() < 30:
        return None
    pg, pr = fit(G[body], F[body])(G), fit(R[ring], F[ring])(R)
    stands = body & (np.abs(pg - pr).sum(-1) > 60)
    shows = np.abs(F - pg).sum(-1) < np.abs(F - pr).sum(-1)
    H = np.zeros(sx.shape, bool); H[3:-3, 3:-3] = head_mask(alpha)
    hm = stands & H
    return (shows & hm).sum() / max(hm.sum(), 1), (shows & stands).sum() / max(stands.sum(), 1)


def check(raw, name):
    d = os.path.join(raw, name)
    L = json.load(open(os.path.join(d, 'log.json')))
    clip, dpr = L['clip'], L['dpr']
    log, lt = L['log'], [e['t'] for e in L['log']]
    rows = []
    for i, t in enumerate(L['frames']):
        fr = np.asarray(Image.open(os.path.join(d, f'frame_{i:04d}.png')).convert('RGB')).astype(int)
        # the frame was painted after the page's last animation frame before it: that state, and the one before it
        # (a paint can lag one animation frame), are the candidates
        k = max(bisect.bisect(lt, t) - 1, 0)
        live = lambda gs: [g for g in gs if g['op'] > 0.05 and g['vis'] != 'hidden' and g['w'] > 0]
        states = [live(log[j]['gus']) for j in range(max(k - 2, 0), k + 1)]
        gus = states[-1]
        cands, seen = [], set()
        for s_ in states:
            for g in s_:
                key = (g['id'], round(g['x']), round(g['y']), g['pos'], g['frame'])
                if key not in seen:
                    seen.add(key); cands.append(g)
        why, head, body, who = [], 1.0, 1.0, ','.join(g['id'] for g in gus) or '-'
        if all(not s_ for s_ in states):
            why.append('no Gus drawn')
        elif all(len(s_) > 1 for s_ in states):
            why.append('two Gus drawn: ' + ','.join(g['id'] for g in states[-1]))
        best = None
        if np.percentile(fr.mean(-1), 98) < DARK:
            rows.append({'i': i, 't': t - L['frames'][0], 'who': 'dark', 'head': 1.0, 'body': 1.0, 'why': []})
            continue
        if any(log[j].get('dlg') for j in range(max(k - 2, 0), k + 1)):
            cands = []          # a dialogue's choices are up: its box and shade cover the room (and him) on purpose
            who += ' (dialogue up)'
        for cand in cands:
            m = match(fr, cand, log[k]['bg'])
            if m and (best is None or sum(m) > best[0] + best[1]):
                best = (m[0], m[1], cand['id'])
        if best and best[0] < HEAD_MIN:
            # his mouth follows the voice and his walk its own clock, so the column painted can be one the log missed:
            # the same row's other columns of the hero's sheet are candidates too
            for cand in [c for c in cands if c['id'] == 'hero' and c['size'] not in ('auto', '')]:
                sw = px(cand['size'])[0]
                bx, by = px(cand['pos'])[:2]
                for col in range(round(sw / cand['cw'])):
                    m = match(fr, dict(cand, pos=f'{-col * cand["cw"]}px {by}px'), log[k]['bg'])
                    if m and sum(m) > best[0] + best[1]:
                        best = (m[0], m[1], 'hero')
        if best:
            head, body, who = best
            if head < HEAD_MIN:
                why.append(f'head {head:.0%} drawn')
            if body < BODY_MIN:
                why.append(f'figure {body:.0%} drawn')
        rows.append({'i': i, 't': t - L['frames'][0], 'who': who, 'head': head, 'body': body, 'why': why})
    return rows


def sheet_png(raw, name, rows, out, only_flagged=False, cols=12, w=190):
    d = os.path.join(raw, name)
    pick = [r for r in rows if r['why']] if only_flagged else rows
    if not pick:
        return None
    first = Image.open(os.path.join(d, 'frame_0000.png'))
    h = round(w * first.height / first.width)
    n = len(pick)
    S = Image.new('RGB', (cols * w, ((n + cols - 1) // cols) * (h + 14)), (16, 16, 20))
    dr = ImageDraw.Draw(S)
    for k, r in enumerate(pick):
        im = Image.open(os.path.join(d, f'frame_{r["i"]:04d}.png')).convert('RGB').resize((w, h), Image.BOX)
        x, y = (k % cols) * w, (k // cols) * (h + 14)
        S.paste(im, (x, y + 14))
        dr.text((x + 2, y + 1), f'{r["t"] / 1000:5.2f}s {r["who"].replace("gus_", "")[:14]} h{r["head"]:.0%}',
                fill=(255, 90, 90) if r['why'] else (200, 200, 200))
        if r['why']:
            dr.rectangle((x, y + 14, x + w - 1, y + 13 + h), outline=(255, 0, 0), width=3)
    S.save(out)
    return out


def main(argv):
    prefix = ''
    if '--prefix' in argv:
        i = argv.index('--prefix'); prefix = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    raw, out = argv[0], argv[1]
    names = argv[2:] or sorted(n for n in os.listdir(raw) if os.path.exists(os.path.join(raw, n, 'log.json')))
    os.makedirs(out, exist_ok=True)
    bad_total = 0
    for name in names:
        rows = check(raw, name)
        bad = [r for r in rows if r['why']]
        bad_total += len(bad)
        a = sheet_png(raw, name, rows, os.path.join(out, f'{prefix}{name}_frames.png'))
        b = sheet_png(raw, name, rows, os.path.join(out, f'{prefix}{name}_flagged.png'), only_flagged=True, cols=6, w=380)
        print(f'{name}: {len(rows)} frames, {len(bad)} flagged  → {a}' + (f', {b}' if b else ''))
        for r in bad[:40]:
            print(f'   frame {r["i"]:4d} {r["t"] / 1000:6.2f}s {r["who"]:16s} head {r["head"]:.0%} figure {r["body"]:.0%}: {"; ".join(r["why"])}')
    return 1 if bad_total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
