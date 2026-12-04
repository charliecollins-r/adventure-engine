// The guides carry no retired facts (tools/check-docs.mjs): a fact someone retired must not come back.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findRetired, RETIRED, schemaDrift } from '../check-docs.mjs';

test('the retired-facts patterns catch what they retire', () => {
  const samples = ['S.pixelate(rgb, low=(384, 216), out=(1920, 1080))', 'each room at 384x216 game pixels', 'run the five review personas',
    'master the bed to about -30 LUFS', 'Chain voiced lines by delaying each by the clip lengths before it.'];
  for (const s of samples) assert.ok(RETIRED.some(([re]) => re.test(s)), s);
  assert.ok(!RETIRED.some(([re]) => re.test('a 480x270 game drawn 4x at scale 2.0, six personas')));
});

test('no retired facts in the docs', () => {
  assert.deepEqual(findRetired(), []);
});

test('the schema docs are in step with types.ts (tools/schema-keys.json)', () => {
  assert.deepEqual(schemaDrift(), []);
});

test('a field one guide names and the other leaves out is caught', () => {
  const keys = { effect: { keys: ['type', 'path', 'along', 'seconds', 'item'], types: ['traverse', 'add_item'] }, view: { keys: ['id'] }, object: { keys: [] }, sprite: { keys: [] } };
  const schema = '### Effect Types\n\n| Type | Fields | What |\n|--|--|--|\n| `traverse` | `path` or `along`, `seconds` | Carry him |\n| `add_item` | `item` | Add |\n\n## Next\n`id`';
  const builder = '## Effects Reference\n\n| Type | Fields | What |\n|--|--|--|\n| `traverse` | `path`, `seconds` | Carry him |\n\n## Next';
  const out = schemaDrift({ keys, schema, builder });
  assert.ok(out.some((l) => /`traverse` row doesn't name `along`/.test(l)), out.join('\n'));
  assert.ok(out.some((l) => /no row for the effect `add_item`/.test(l)), out.join('\n'));
  const seeAlso = builder.replace('| Carry him |', '| Carry him (see SCENARIO_SCHEMA) |').replace('## Next', '| `add_item` | `item` | Add |\n\n## Next');
  assert.deepEqual(schemaDrift({ keys, schema, builder: seeAlso }), []);
});
