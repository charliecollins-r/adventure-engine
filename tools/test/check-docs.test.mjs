// The guides carry no retired facts (tools/check-docs.mjs): a fact someone retired must not come back.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findRetired, RETIRED, schemaDrift, buildNumbersDrift, repoDrift, promptSectionsDrift } from '../check-docs.mjs';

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

test("the Build page's numbers are counted from the capability map, in step with the schema", () => {
  assert.deepEqual(buildNumbersDrift(), []);
});

test('a type missing from the capability map, or a number typed in, is caught', () => {
  const keys = { effect: { types: ['message', 'equip_item', 'unequip_item', 'trigger_event'] }, condition: { types: ['flag_is', 'all_of', 'meter_above', 'meter_below'] } };
  const matrix = "const EFFECTS: [string, string][] = [\n  ['message', 'a'], ['equip_item', 'b'],\n];\nconst CONDITIONS: [string, string][] = [\n  ['flag_is', 'c'], ['meter_below', 'd'],\n];\nconst PLANNED = new Set(['trigger_event']);";
  const loader = "const BUILD_NUMBERS: X[] = [\n  { n: '42', label: 'working effects' },\n];";
  const claude = 'Effect Types has 43 rows (x); 42 work.';
  const out = buildNumbersDrift({ keys, matrix, loader, claude });
  assert.ok(out.some((l) => /EFFECTS: missing the effect type\(s\) `trigger_event`/.test(l)), out.join('\n'));
  assert.ok(out.some((l) => /BUILD_NUMBERS/.test(l)), out.join('\n'));
  assert.ok(out.some((l) => /CLAUDE\.md: "Effect Types has 43/.test(l)), out.join('\n'));
  assert.ok(!out.some((l) => /CONDITIONS:/.test(l)), out.join('\n'));
});

test('the clone URL on the Build page and in the README is the repository package.json names', () => {
  assert.deepEqual(repoDrift(), []);
  const pkg = { repository: { type: 'git', url: 'https://github.com/owner/adventure-engine.git' } };
  const texts = {
    'ScenarioLoader.tsx': "const REPO = 'https://github.com/owner/adventure-engine';\n1. Clone https://github.com/owner/old-name (branch main).",
    'README.md': '[![CI](https://github.com/owner/adventure-engine/actions/workflows/ci.yml/badge.svg)]\ngit clone https://github.com/owner/adventure-engine.git',
  };
  assert.deepEqual(repoDrift({ pkg, texts }), ["ScenarioLoader.tsx: github.com/owner/old-name, but client/package.json's repository is github.com/owner/adventure-engine"]);
  assert.match(repoDrift({ pkg: {}, texts })[0], /no "repository"/);
});

test('a guide section the Build page prompt names must be a heading in the agent guide', () => {
  assert.deepEqual(promptSectionsDrift(), []);
  const loader = 'const AGENT_PROMPT = `read the Ground Rules and "The Art List"`;';
  assert.deepEqual(promptSectionsDrift({ loader, skill: '## Ground Rules (read these first)\n## The Art List\n' }), []);
  assert.match(promptSectionsDrift({ loader, skill: '## Ground Rules\n' })[0], /"The Art List"/);
});
