#!/usr/bin/env python3
"""The air hose in the opening's last shot, as the game draws it when play starts. First-room panel round 7 (the
director and the polish lead: at the cut from the opening to play the hose jumped onto Ida, from the painted coil's
loose end to a line running to her boots). The engine draws the hose itself (a pixel-art tether, engine/pixelTether.ts)
and an intro scene has no tether, so this reads the one the game draws at the start, in whole game pixels, and saves
it as one sprite the size of the room: sprites/hose_landing.png. build_adventure.py's landing_sprites() lays it under
Ida in the opening's last scene, so the cut adds only the HUD.

It reads the running game: start the dev server first (cd client && npm run dev), then
    python3 scripts/build_hose_landing.py [--base http://localhost:5173]
Re-run it after a change to the launch's hose (HOSE_FROM['launch'], the coil, Ida's start spot or the tether's colour),
then rebuild the adventure. No picture is generated."""
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))


ROOT = _engine_root()
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from advkit import sprites as S

GRID = (480, 270)          # the game's pixel grid (setting.pixel_art)

# the tether's layers as the player draws them: one <svg data-pixel-tether>, its paths in game-pixel squares in the
# 960x540 picture (two units a game pixel), each with its fill
JS = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto(process.argv[1] + '/?play=wreck-of-the-marguerite&skipIntro');
  await p.waitForSelector('svg[data-pixel-tether] path', { timeout: 30000 });
  await p.waitForTimeout(3000);
  const out = await p.evaluate(() => [...document.querySelectorAll('svg[data-pixel-tether]')].map((s) =>
    [...s.querySelectorAll('path')].map((q) => [q.getAttribute('fill'), q.getAttribute('d') || ''])));
  console.log(JSON.stringify(out));
  await b.close();
})();
"""


def read_tether(base):
    env = {**os.environ, 'NODE_PATH': os.pathsep.join(filter(None, [os.environ.get('NODE_PATH'),
                                                                       os.path.join(ROOT, 'node_modules'),
                                                                       '/opt/node-tools/node_modules']))}
    r = subprocess.run(['node', '-e', JS, base], capture_output=True, text=True, env=env, timeout=120)
    if r.returncode:
        sys.exit(f'build_hose_landing: could not read the game at {base} (is the dev server up?)\n{r.stderr[-800:]}')
    svgs = json.loads(r.stdout.strip().splitlines()[-1])
    if len(svgs) != 1:
        sys.exit(f'build_hose_landing: expected one hose on the launch, found {len(svgs)}')
    return svgs[0]


def rasterize(paths):
    img = np.zeros((GRID[1], GRID[0], 4), np.uint8)
    for fill, d in paths:               # outline, body, rim, in the order the player draws them
        rgb = [int(v) for v in re.findall(r'\d+', fill)[:3]]
        for x, y, w, h in re.findall(r'M(-?[\d.]+) (-?[\d.]+)h(-?[\d.]+)v(-?[\d.]+)', d):
            x0, y0 = round(float(x) / 2), round(float(y) / 2)
            x1, y1 = round((float(x) + float(w)) / 2), round((float(y) + float(h)) / 2)
            x0, x1 = sorted((x0, x1))
            img[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = [*rgb, 255]
    return img


if __name__ == '__main__':
    base = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else 'http://localhost:5173'
    os.chdir(SCN)
    img = rasterize(read_tether(base))
    if not img[..., 3].any():
        sys.exit('build_hose_landing: the hose drew nothing')
    S.save_sheet([img], 'sprites/hose_landing.png', frame_rate=0, scale=2.0)
    print(f'wrote sprites/hose_landing.png ({int((img[..., 3] > 0).sum())} hose pixels)')
