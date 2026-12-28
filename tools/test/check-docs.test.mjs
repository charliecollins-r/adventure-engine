// The guides carry no retired facts (tools/check-docs.mjs): a fact someone retired must not come back.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findRetired, RETIRED, schemaDrift, buildNumbersDrift, repoDrift, promptSectionsDrift, featuresDrift, publicNames, readmeDrift, panelAverage, README_FACT_FILES } from '../check-docs.mjs';
import { mkdtempSync, mkdirSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join } from 'path';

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
  const seeAlso = builder.replace('| Carry him |', '| Carry him (see ADVENTURE_SCHEMA) |').replace('## Next', '| `add_item` | `item` | Add |\n\n## Next');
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
    'AdventureLoader.tsx': "const REPO = 'https://github.com/owner/adventure-engine';\n1. Clone https://github.com/owner/old-name (branch main).",
    'README.md': '[![CI](https://github.com/owner/adventure-engine/actions/workflows/ci.yml/badge.svg)]\ngit clone https://github.com/owner/adventure-engine.git',
  };
  assert.deepEqual(repoDrift({ pkg, texts }), ["AdventureLoader.tsx: github.com/owner/old-name, but client/package.json's repository is github.com/owner/adventure-engine"]);
  assert.deepEqual(repoDrift({ pkg, texts: { 'README.md': 'https://github.com/user-attachments/assets/fa6d3413-04ef-4774-97f3-4e35476da076' } }), []);
  assert.match(repoDrift({ pkg: {}, texts })[0], /no "repository"/);
});

test('a guide section the Build page prompt names must be a heading in the agent guide', () => {
  assert.deepEqual(promptSectionsDrift(), []);
  const loader = 'const AGENT_PROMPT = `read the Ground Rules and "The Art List"`;';
  assert.deepEqual(promptSectionsDrift({ loader, skill: '## Ground Rules (read these first)\n## The Art List\n' }), []);
  assert.match(promptSectionsDrift({ loader, skill: '## Ground Rules\n' })[0], /"The Art List"/);
});

test('FEATURES.md: a row whose "Built by" module never names its id is drift', () => {
  const root = mkdtempSync(join(tmpdir(), 'features-'));
  const d = join(root, 'adventures', 'g');
  mkdirSync(join(d, 'scripts', 'rooms'), { recursive: true });
  writeFileSync(join(d, 'adventure.json'), JSON.stringify({ metadata: {}, views: [{ id: 'hall' }, { id: 'lab' }],
    objects: [{ id: 'lamp', sprite: { file: 'sprites/hall_lamp.png' } }, { id: 'v6_cell_3' }] }));
  writeFileSync(join(d, 'scripts', 'rooms', 'hall.py'), "view('hall')\n");
  writeFileSync(join(d, 'scripts', 'rooms', 'lab.py'), "view('lab')\nsave('hall_lamp')\n");
  writeFileSync(join(d, 'scripts', 'maze.py'), "f'v6_cell_{n}'\n");
  writeFileSync(join(d, 'FEATURES.md'), [
    '| What | Where | Section | Built by |', '| --- | --- | --- | --- |',
    '| The hall | view `hall` | Views | `rooms/hall.py` |',            // right
    '| The lab | view `lab` | Views | `rooms/hall.py` |',              // wrong module
    '| The lamp | object `lamp` | Objects | `rooms/lab.py` |',        // its picture is made there: right
    '| A cell | object `v6_cell_3` | Objects | `rooms/hall.py` |',   // built from parts: unchecked
    '| Gone | view `hall` | Views | `rooms/gone.py` |',              // no such module
  ].join('\n'));
  const out = featuresDrift({ root });
  assert.equal(out.length, 2, out.join('\n'));
  assert.match(out[0], /FEATURES\.md:4: `lab` is not in `rooms\/hall\.py`/);
  assert.match(out[1], /FEATURES\.md:7: "Built by" names `rooms\/gone\.py`/);
});

test('FEATURES.md: a generator that only runs a parts folder counts as its parts', () => {
  const root = mkdtempSync(join(tmpdir(), 'features-'));
  const d = join(root, 'adventures', 'g');
  mkdirSync(join(d, 'scripts', 'parts'), { recursive: true });
  writeFileSync(join(d, 'adventure.json'), JSON.stringify({ metadata: { generated_by: 'scripts/build_adventure.py' },
    views: [{ id: 'cell' }], objects: [{ id: 'drone' }, { id: 'legs', sprite: { file: 'sprites/legs.png' } }] }));
  writeFileSync(join(d, 'scripts', 'build_adventure.py'), 'from parts.sound import adventure\n');
  writeFileSync(join(d, 'scripts', 'parts', 'cell.py'), "view('cell')\nobj('legs')\n");
  writeFileSync(join(d, 'scripts', 'parts', 'yard.py'), "obj('drone')\n");
  writeFileSync(join(d, 'scripts', 'build_props.py'), "save('seated')\n");
  writeFileSync(join(d, 'FEATURES.md'), [
    '| What | Where | Section | Built by |', '| --- | --- | --- | --- |',
    '| Shins | object `legs` | Objects | the loop (sprites from `build_props.py`) |',   // art module + the generator: right
    '| The drop | object `drone` | Effects | `parts/cell.py` |',                      // a part, the wrong one
  ].join('\n'));
  const out = featuresDrift({ root });
  assert.equal(out.length, 1, out.join('\n'));
  assert.match(out[0], /FEATURES\.md:4: `drone` is not in `parts\/cell\.py`/);
});

test('public copy: no studio or console names in the README or the card words', () => {
  const root = mkdtempSync(join(tmpdir(), 'names-'));
  mkdirSync(join(root, 'adventures', 'g'), { recursive: true });
  writeFileSync(join(root, 'README.md'), '# Engine\n\nPlay it like King\'s Quest.\nAn early-90s painted adventure.\n');
  writeFileSync(join(root, 'adventures', 'g', 'adventure.json'), JSON.stringify({ metadata: { made_note: 'In the Sierra mould.', tagline: 'Fine.' } }));
  const { errors, notes } = publicNames({ root });
  assert.equal(errors.length, 2);
  assert.match(errors[0], /README\.md:3: names "King's Quest"/);
  assert.match(errors[1], /metadata\.made_note names "Sierra"/);
  assert.equal(notes.length, 0);
});

test('public copy may not claim a finished game from one prompt (owner, Dec 19 2026)', async () => {
  const { oneShotClaims, ONE_SHOT } = await import('../check-docs.mjs');
  const bad = ['Built by agents from one prompt; most lines are voiced.', 'A real game made from one sentence', 'one sentence → a game',
    'It was a one-shot prompt.', 'The whole adventure was built in one shot.', '1 prompt to a playable game', 'Made entirely by AI.',
    'a finished, winnable adventure from one prompt'];
  for (const s of bad) assert.ok(ONE_SHOT.some((re) => re.test(s)), s);
  const fine = ['Agents built its foundation from one prompt, and many rounds of play and polish with a person made it the game it is.',
    'An agent built the first playable draft from one sentence; the pictures and the polish took many rounds with a person.',
    'use sprite.loop: false for one-shot animations', 'a one-shot dialogue choice', 'Lay the foundation from one line'];
  for (const s of fine) assert.ok(!ONE_SHOT.some((re) => re.test(s)), s);
  const out = oneShotClaims({ texts: { 'README.md': 'Fine line.\nBuilt by agents from one prompt.' } });
  assert.equal(out.length, 1);
  assert.match(out[0], /README\.md:2: claims a game from one prompt/);
  assert.deepEqual(oneShotClaims(), []);
});

test('card words may not open with "Made by an AI agent"', async () => {
  const { AI_BOAST_OPENING } = await import('../check-docs.mjs');
  for (const s of ['Made by an AI agent: story, puzzles, code.', 'made by AI.', 'Made entirely by an AI agent'])
    assert.ok(AI_BOAST_OPENING.test(s), s);
  // a bare made_by such as "an AI agent, plus some human love" passes as a string; the card's maker line built from
  // it does not (makerBoast, below)
  for (const s of ['An AI agent laid the foundation: the story, the puzzles.', 'an AI agent, plus some human love',
    'Pictures by Google Gemini. Made by a person and an AI agent.', 'Made by hand'])
    assert.ok(!AI_BOAST_OPENING.test(s), s);
});

test('a made_by whose card line reads "Made by an AI agent" is caught (Dec 28 2026)', async () => {
  const { makerBoast } = await import('../check-docs.mjs');
  assert.equal(makerBoast('an AI agent, plus some human love'), 'Made by an AI agent, plus some human love');
  assert.equal(makerBoast('Made by AI'), 'Made by AI');
  for (const s of [undefined, '', 'a person and an AI agent', 'hand, over many evenings', 'Made with Adventure Engine'])
    assert.equal(makerBoast(s), null, String(s));
});

test("the README's and the adventures page's adventures, play times, rounds and panel averages are the data's", () => {
  for (const file of README_FACT_FILES) assert.deepEqual(readmeDrift({ file }), [], file);
});

test('a stale README score, round, play time or order is caught', () => {
  const root = mkdtempSync(join(tmpdir(), 'readme-drift-'));
  const adv = (id, play_time) => { mkdirSync(join(root, 'adventures', id), { recursive: true }); writeFileSync(join(root, 'adventures', id, 'adventure.json'), JSON.stringify({ metadata: { play_time } })); };
  const review = (id, data) => { mkdirSync(join(root, 'reviews', id), { recursive: true }); writeFileSync(join(root, 'reviews', id, 'latest.json'), JSON.stringify(data)); };
  mkdirSync(join(root, 'adventures'), { recursive: true });
  writeFileSync(join(root, 'adventures', 'manifest.json'), JSON.stringify(['river', 'tower', 'cellar']));
  adv('river', '40-60 min'); adv('tower', '15-25 min'); adv('cellar', '1-2 hours');
  review('river', { round: 4, personas: [{ score: 9.4 }, { score: 9.42 }] });   // mean 9.41
  review('tower', { round: 2, average: 8.5, personas: [{ score: 1 }] });        // a written average wins
  const good = ['| Adventure | Hook | Time |', '|---|---|---|',
    '| [**River**](adventures/river/) | Wet. | 40-60 min |', '| [**Tower**](adventures/tower/) | Tall. | 15-25 min |', '| [**Cellar**](adventures/cellar/) | Dark. | 1-2 hours |', '',
    '| Adventure | Round | Average |', '|---|---|---|',
    '| River | [4](reviews/river/round-4.json) | **9.41** |', '| Tower | [2](reviews/tower/round-2.json) | **8.50** |', '',
    '<img src="docs/images/readme-panel.svg" alt="rising (now 9.41 and 8.50), six reviewers" />'].join('\n');
  assert.deepEqual(readmeDrift({ root, readme: good }), []);
  const has = (readme, re) => { const out = readmeDrift({ root, readme }); assert.ok(out.some((l) => re.test(l)), out.join('\n') || '(nothing reported)'); };
  has(good.replace('40-60 min', '40–60 min'), /`river`'s row doesn't say its card's play time, "40-60 min"/);
  has(good.replace('**9.41**', '**8.89**'), /doesn't give `river`'s newest panel average, \*\*9\.41\*\*/);
  has(good.replace('[4](reviews/river/round-4.json)', '[3](reviews/river/round-3.json)'), /`river`'s round 3; its newest is round 4/);
  has(good.replace('| Tower | [2](reviews/tower/round-2.json) | **8.50** |\n', ''), /scores table has no row for `tower`/);
  has(good.replace('(now 9.41 and', '(now 8.64 and'), /alt text says 8\.64/);
  has(good.replace('| [**River**](adventures/river/) | Wet. | 40-60 min |\n', ''), /no row in the adventures table for `river`/);
  const swapped = good.split('\n'); [swapped[2], swapped[3]] = [swapped[3], swapped[2]];
  has(swapped.join('\n'), /adventures table is in the order tower, river, cellar/);
  // the README's one table: the average linked to its round, in the same row as the play time
  const merged = ['| [**River**](adventures/river/) | Wet. | 40-60 min | [**9.41**](reviews/river/round-4.json) |',
    '| [**Tower**](adventures/tower/) | Tall. | 15-25 min | [**8.50**](reviews/tower/round-2.json) |', '| [**Cellar**](adventures/cellar/) | Dark. | 1-2 hours | none yet |'].join('\n');
  assert.deepEqual(readmeDrift({ root, readme: merged }), []);
  has(merged.replace('[**9.41**](reviews/river/round-4.json)', '[**9.41**](reviews/river/round-3.json)'), /`river`'s round 3/);
  // the adventures page, linking from inside adventures/, names itself in what it reports
  const page = good.replace(/\(adventures\//g, '(').replace(/\(reviews\//g, '(../reviews/');
  assert.deepEqual(readmeDrift({ root, readme: page, file: 'adventures/README.md' }), []);
  const stale = readmeDrift({ root, readme: page.replace('**8.50**', '**8.40**'), file: 'adventures/README.md' });
  assert.ok(stale.some((l) => /^adventures\/README\.md:\d+: the scores table doesn't give `tower`'s newest panel average/.test(l)), stale.join('\n'));
  assert.equal(panelAverage({ personas: [] }), null);
  assert.deepEqual(readmeDrift({ root, readme: 'No blurbs here.' }), []);
  // A table with no scores column at all is fine (the README); one score row present still needs the rest.
  assert.deepEqual(readmeDrift({ root, readme: good.replace(/^\| Tower \| \[2\].*\n/m, '').replace(/^\| River \| \[4\].*\n/m, '') }).filter((l) => /scores table has no row/.test(l)), []);
});

test('public copy never calls the engine open source, but may say it is not', async () => {
  const { openSourceClaims } = await import('../check-docs.mjs');
  const out = openSourceClaims({ texts: { 'x.tsx': "A free, open-source engine.\nFree to build with doesn't mean open source.\nThe engine itself is not open source." } });
  assert.equal(out.length, 1);
  assert.match(out[0], /^x\.tsx:1:/);
  assert.deepEqual(openSourceClaims(), []);
});
