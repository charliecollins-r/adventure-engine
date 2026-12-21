#!/usr/bin/env node
/**
 * The keys the engine knows, per node kind, read from client/src/engine/types.ts (and the condition and effect types
 * from AdventureEngine.ts's switches). tools/schema-keys.json is the checked-in copy the validator reads; this script
 * rebuilds it, and tools/test/lint.test.mjs fails when types.ts changed and the copy wasn't rebuilt.
 *
 *   node tools/lint/schema-keys.mjs           # rebuild tools/schema-keys.json
 *   node tools/lint/schema-keys.mjs --check   # exit 1 if it is out of date
 *
 * For each kind: `keys` (every property the interface declares, including those of interfaces it extends) and
 * `unread` (declared keys no other file in client/src mentions: nothing reads them, so an adventure that sets one
 * gets nothing for it). Effects and conditions also list their `types`.
 */
import { readFileSync, writeFileSync, readdirSync, statSync, existsSync } from 'fs';
import { createHash } from 'crypto';
import { createRequire } from 'module';
import { join, resolve, dirname, relative } from 'path';
import { fileURLToPath } from 'url';

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
export const KEYS_FILE = join(ROOT, 'tools', 'schema-keys.json');
const TYPES = join(ROOT, 'client', 'src', 'engine', 'types.ts');
const ENGINE = join(ROOT, 'client', 'src', 'engine', 'AdventureEngine.ts');

/** Node kind → the interface in types.ts that describes it. */
export const KINDS = {
  adventure: 'Adventure', metadata: 'Metadata', setting: 'Setting',
  view: 'View', view_hint: 'ViewHint', walk_area: 'WalkArea', view_character: 'CharacterPlacement',
  object: 'AdventureObject', sprite: 'ObjectSprite', interaction: 'Interaction',
  effect: 'Effect', condition: 'Condition', dialogue_choice: 'DialogueChoice',
  item: 'Item', combination: 'Combination',
  character: 'CharacterConfig', sprite_set: 'SpriteSet',
  patrol: 'Patrol', patrol_stop: 'PatrolStop',
  particle_emitter: 'ParticleEmitter',
  intro_emitter: 'IntroEmitter',
  secret: 'Secret',
};

/** Keys a tool (not the engine) reads: the validator, the packer, the generators. Documented in ADVENTURE_SCHEMA. */
export const TOOL_KEYS = {
  metadata: ['audience', 'generated_by', 'rooms', 'lint'],
  adventure: ['$schema', '_comment'],
  sprite: ['edge_ok', 'frames'],       // tools/check-pixel-art.py
  sprite_set: ['edge_ok', 'frames', 'walk_stride'],   // walk_stride: tools/lint/walk-slide.mjs
};

/** Declared keys that are for people and listings, or read only by the validator: never reported as unread. */
export const NOT_ENGINE_KEYS = {
  adventure: ['schema_version', 'solution_paths'],
  metadata: ['author', 'patterns_used', 'tags', 'version'],
  view: ['background_key'],
  object: ['hiding_spot'],   // the validator's fair-hunt check reads it; the engine hides with start_hiding
};

const hash = (p) => createHash('sha256').update(readFileSync(p)).digest('hex').slice(0, 16);

function sourceFiles(dir, out = []) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) sourceFiles(p, out);
    else if (/\.(ts|tsx)$/.test(f) && !/\.test\.tsx?$/.test(f) && p !== TYPES) out.push(p);
  }
  return out;
}

/** Condition and effect type names: the `case '...'` labels of evaluateCondition and applyEffects. */
function switchTypes(src, fn) {
  const at = src.indexOf(`private ${fn}(`);
  if (at < 0) throw new Error(`AdventureEngine.ts: no ${fn}()`);
  const body = src.slice(at, src.indexOf('\n  }\n', at));
  return [...new Set([...body.matchAll(/^\s{6,8}case '([a-z_]+)':/gm)].map((m) => m[1]))].sort();
}

export function buildSchemaKeys() {
  const req = createRequire(join(ROOT, 'client', 'package.json'));
  const ts = req('typescript');
  const sf = ts.createSourceFile('types.ts', readFileSync(TYPES, 'utf8'), ts.ScriptTarget.Latest, true);
  const ifaces = new Map();   // name → { props: string[], extends: string[] }
  sf.forEachChild((n) => {
    if (!ts.isInterfaceDeclaration(n)) return;
    const props = n.members.filter((m) => m.name && (ts.isPropertySignature(m))).map((m) => m.name.text ?? m.name.getText(sf).replace(/['"]/g, ''));
    const ext = (n.heritageClauses || []).flatMap((h) => h.types.map((t) => t.expression.getText(sf)));
    ifaces.set(n.name.text, { props, ext });
  });
  const keysOf = (name) => {
    const i = ifaces.get(name);
    if (!i) throw new Error(`types.ts: no interface ${name}`);
    return [...new Set([...i.props, ...i.ext.flatMap((e) => (ifaces.has(e) ? keysOf(e) : []))])];
  };
  const others = sourceFiles(join(ROOT, 'client', 'src')).map((p) => readFileSync(p, 'utf8')).join('\n');
  const mentioned = (k) => new RegExp(`(?<![\\w$])${k.replace(/\$/g, '\\$')}(?![\\w$])`).test(others);
  const kinds = {};
  for (const [kind, iface] of Object.entries(KINDS)) {
    const keys = [...keysOf(iface), ...(TOOL_KEYS[kind] || [])].sort();
    kinds[kind] = { interface: iface, keys, unread: keys.filter((k) => ![...(TOOL_KEYS[kind] || []), ...(NOT_ENGINE_KEYS[kind] || [])].includes(k) && !mentioned(k)) };
  }
  const engine = readFileSync(ENGINE, 'utf8');
  kinds.effect.types = switchTypes(engine, 'applyEffects');
  kinds.condition.types = [...switchTypes(engine, 'evaluateCondition')];
  return {
    _comment: 'Generated by tools/lint/schema-keys.mjs from client/src/engine/types.ts and AdventureEngine.ts. Do not edit: run `node tools/lint/schema-keys.mjs`.',
    _sources: { [relative(ROOT, TYPES)]: hash(TYPES), [relative(ROOT, ENGINE)]: hash(ENGINE) },
    kinds,
  };
}

/** The checked-in key map, rebuilt in memory when the engine's sources changed since (and TypeScript is installed). */
export function loadSchemaKeys() {
  const saved = existsSync(KEYS_FILE) ? JSON.parse(readFileSync(KEYS_FILE, 'utf8')) : null;
  const fresh = saved && existsSync(TYPES) && Object.entries(saved._sources || {}).every(([p, h]) => existsSync(join(ROOT, p)) && hash(join(ROOT, p)) === h);
  if (saved && (fresh || !existsSync(TYPES))) return saved;
  try { return buildSchemaKeys(); } catch { return saved; }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const json = JSON.stringify(buildSchemaKeys(), null, 2) + '\n';
  if (process.argv.includes('--check')) {
    const same = existsSync(KEYS_FILE) && readFileSync(KEYS_FILE, 'utf8') === json;
    console.log(same ? 'tools/schema-keys.json is up to date' : 'tools/schema-keys.json is out of date: run node tools/lint/schema-keys.mjs');
    process.exit(same ? 0 : 1);
  }
  writeFileSync(KEYS_FILE, json);
  console.log(`wrote ${relative(ROOT, KEYS_FILE)}`);
}
