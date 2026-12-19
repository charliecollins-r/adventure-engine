// tools/playthrough/walkthrough.py: an object whose name has its own article ("The gate") is never "the **The gate**".
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');

test('walkthrough: no doubled article before a name that has its own', () => {
  const dir = mkdtempSync(join(tmpdir(), 'walk-'));
  const route = join(dir, 'route.json');
  // Tilly's toy chest renamed "The toy chest" (adventure.json is read through _scn.load, stubbed here)
  writeFileSync(route, JSON.stringify([{ do: 'interact', obj: 'toy_chest', verb: 'look' }]));
  const md = execFileSync('python3', ['-c', `
import sys, re
sys.path.insert(0, ${JSON.stringify(join(root, 'tools/playthrough'))})
import walkthrough as w, _scn
real = _scn.load
def fake(sid):
    S, s, title = real(sid)
    for o in s['objects']:
        if o['id'] == 'toy_chest': o['name'] = 'The toy chest'
    return S, s, title
_scn.load = fake
text = w.build('tilly-and-the-attic-door', route_file=${JSON.stringify(route)})
print(text[0] if isinstance(text, tuple) else text)
`], { encoding: 'utf8' });
  assert.match(md, /Look at \*\*The toy chest\*\*/);
  assert.doesNotMatch(md, /the \*\*The /);
});
