/**
 * Tiny adventures and a runner for the soft-lock search tests (softlock-search-milestones.test.mjs,
 * softlock-search-hint-trail.test.mjs). Each test writes its adventure to a temp file and runs the real tool on it.
 */
import { spawnSync } from 'child_process';
import { mkdtempSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';

export const TOOL = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'softlock-search.mjs');
export const dir = mkdtempSync(join(tmpdir(), 'softlock-fixture-'));
let n = 0;

export const msg = (text) => ({ type: 'message', text });
export const flagIs = (flag, value = 'true') => ({ type: 'flag_is', flag, value });
export const has = (item) => ({ type: 'has_item', item });
export const setFlag = (flag, value = 'true') => ({ type: 'set_flag', flag, value });
export const addItem = (item) => ({ type: 'add_item', item });
export const removeItem = (item) => ({ type: 'remove_item', item });
export const hide = (object) => ({ type: 'hide_object', object });
export const go = (view) => ({ type: 'set_view', view });
export const win = { type: 'game_over', result: 'win', reason: 'You win.' };
export const obj = (id, interactions, name = id) => ({ id, name, description: id, position: { x: 10, y: 10 }, size: { width: 50, height: 50 }, initial_state: 'default', initially_visible: true, interactions });
export const door = (id, to, when = [], name = id) => obj(id, [{ verb: 'move', when, then: [go(to)] }], name);
export const pickup = (id, item, when = [], name = id) => obj(id, [{ verb: 'hand', when, then: [addItem(item), hide(id)] }], name);

export function adventure({ views, objects, items = [], combinations = [], widgets = [], devSkip, start = views[0].id }) {
  return {
    schema_version: '1.0', metadata: { id: 'fixture', title: 'Fixture' },
    setting: { initial_view: start, ambient_text: '', ...(devSkip ? { dev_skip: devSkip } : {}) },
    views: views.map((v) => ({ name: v.id, background_key: v.id, ...v })),
    flags: {}, items: items.map((i) => (typeof i === 'string' ? { id: i, name: i, description: i } : i)), combinations, objects, puzzle_widgets: widgets,
  };
}

/** Run the tool on an adventure; returns { out, err, code }. */
export function run(sc, ...args) {
  const p = join(dir, `s${n++}.json`);
  writeFileSync(p, JSON.stringify(sc));
  const r = spawnSync(process.execPath, [TOOL, p, ...args], { encoding: 'utf8' });
  return { out: r.stdout, err: r.stderr, code: r.status, path: p };
}
export const tmpFile = (name) => join(dir, `${n++}-${name}`);
