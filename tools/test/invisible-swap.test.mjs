// The invisible-swap lint (tools/lint/invisible-swap.mjs + invisible_swap.py): a hide/show pair in the same spot
// whose pictures barely differ.   node --test tools/test/invisible-swap.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, copyFileSync } from 'fs';
import { tmpdir } from 'os';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import * as invisibleSwap from '../lint/invisible-swap.mjs';
import * as toldDeed from '../lint/told-deed.mjs';
import { CHECKS } from '../lint/index.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const MARG = join(ROOT, 'adventures', 'wreck-of-the-marguerite', 'sprites');

/** A folder with sprites/<name>.png for each [name, png Buffer or path], and an adventure.json that hides `a` and
 *  shows `b` in one beat, both at (x, y). */
async function fixture(files, a, b, { bx = 640, extra = {} } = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'invisible-swap-'));
  mkdirSync(join(dir, 'sprites'));
  const sprite = {};
  const { loadImage } = await import('canvas');
  for (const [name, src] of files) {
    const out = join(dir, 'sprites', `${name}.png`);
    if (typeof src === 'string') copyFileSync(src, out); else writeFileSync(out, src);
    const img = await loadImage(out);
    sprite[name] = { file: `sprites/${name}.png`, frame_width: img.width, frame_height: img.height, columns: 1, rows: 1,
      frame_rate: 0, scale: 2.0, pass_through: true };
  }
  const obj = (id, x) => ({ id, name: id, position: { x, y: 600 }, size: { width: 10, height: 10 }, sprite: sprite[id] });
  const s = { metadata: { id: 't', title: 'T', ...extra }, views: [{ id: 'stern', objects: [a, b] }],
    objects: [obj(a, 640), obj(b, bx), { id: 'hull', interactions: [{ verb: 'use_item', item: 'hammer', then: [
      { type: 'sequence', beats: [{ effects: [{ type: 'message', text: 'He turns.' }] },
        { effects: [{ type: 'hide_object', object: a }, { type: 'show_object', object: b }] }] }] }] }] };
  const file = join(dir, 'adventure.json');
  writeFileSync(file, JSON.stringify(s));
  return { s, file };
}

/** A copy of a PNG with `n` of its opaque pixels' colours inverted (a change a viewer can't see). */
async function nearCopy(path, n) {
  const { createCanvas, loadImage } = await import('canvas');
  const img = await loadImage(path);
  const c = createCanvas(img.width, img.height); const g = c.getContext('2d');
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, img.width, img.height);
  for (let i = 0, k = 0; i < d.data.length && k < n; i += 4 * 97) {
    if (d.data[i + 3] > 0) { for (let j = 0; j < 3; j++) d.data[i + j] = 255 - d.data[i + j]; k++; }
  }
  g.putImageData(d, 0, 0);
  return c.toBuffer('image/png');
}

test('is one of the validator checks', () => {
  assert.equal(CHECKS['invisible-swap'], invisibleSwap);
});

test("flags a swap for a near copy (Sully's crouch with a few pixels changed), naming both files", async () => {
  const { s, file } = await fixture([['sully_charge', join(MARG, 'source', 'sully_charge.png')],
    ['sully_turn', await nearCopy(join(MARG, 'source', 'sully_charge.png'), 6)]], 'sully_charge', 'sully_turn');
  const ws = invisibleSwap.check(s, { file });
  assert.equal(ws.length, 1);
  assert.match(ws[0], /invisible swap: hiding sully_charge and showing sully_turn changes \d\.\d% .*sprites\/sully_charge\.png vs sprites\/sully_turn\.png/);
});

test("passes real swaps: Sully's turned helmet, his hammer lifted (about 5% of a kneeling man), the grouper's lunge", async () => {
  for (const [a, b] of [['sully_charge', 'sully_turn'], ['sully_turn', 'sully_charge'], ['grouper', 'grouper_gape']]) {
    // sully_charge is a build input in sprites/source/ since the Marguerite's round 11
    const at = (n) => join(MARG, ...(n === 'sully_charge' ? ['source'] : []), `${n}.png`);
    const { s, file } = await fixture([[a, at(a)], [b, at(b)]], a, b);
    assert.deepEqual(invisibleSwap.check(s, { file }), [], `${a} -> ${b}`);
  }
  // the tap sheet's first frame (the hammer lifted) against the turned crouch it was drawn from
  const { createCanvas, loadImage } = await import('canvas');
  const tap = await loadImage(join(MARG, 'sully_tap.png'));
  const c = createCanvas(tap.width / 3, tap.height); c.getContext('2d').drawImage(tap, 0, 0);
  const { s, file } = await fixture([['sully_turn', join(MARG, 'sully_turn.png')], ['sully_tap', c.toBuffer('image/png')]],
    'sully_turn', 'sully_tap');
  assert.deepEqual(invisibleSwap.check(s, { file }), []);
});

test('leaves alone a pair far apart, and accepts a pair by "hidden>shown" with why', async () => {
  const files = async () => [['a', join(MARG, 'source', 'sully_charge.png')], ['b', await nearCopy(join(MARG, 'source', 'sully_charge.png'), 6)]];
  let f = await fixture(await files(), 'a', 'b', { bx: 400 });
  assert.deepEqual(invisibleSwap.check(f.s, { file: f.file }), []);
  f = await fixture(await files(), 'a', 'b', { extra: { lint: { invisible_swap: { 'a>b': 'a blink, meant to be quiet' } } } });
  assert.deepEqual(invisibleSwap.check(f.s, { file: f.file }), []);
});

test('never reads a sprite outside the adventure folder', async () => {
  const f = await fixture([['a', join(MARG, 'source', 'sully_charge.png')], ['b', join(MARG, 'source', 'sully_charge.png')]], 'a', 'b');
  f.s.objects[1].sprite.file = '../../../../etc/passwd';
  writeFileSync(f.file, JSON.stringify(f.s));
  assert.deepEqual(invisibleSwap.check(f.s, { file: f.file }), []);
});

test('a swap is no deed for told-deed: "I tap" over a sound with only a sprite swap still warns', () => {
  const s = { metadata: { lint: { told_deed: true } }, character: { name: 'Ida' },
    views: [{ id: 'stern', objects: ['hull'] }],
    objects: [{ id: 'hull', interactions: [{ verb: 'use_item', item: 'hammer', then: [
      { type: 'play_sound', sound: 'audio/tap.mp3' }, { type: 'hide_object', object: 'a' },
      { type: 'show_object', object: 'b' }, { type: 'message', text: 'I tap the only answer there is.' }] }] }] };
  assert.equal(toldDeed.check(s).length, 1);
});
