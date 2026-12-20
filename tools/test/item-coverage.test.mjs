// item coverage: pairs no player can try (the item is spent before the room opens) are left out, conservatively.
// Run: node --test tools/test/item-coverage.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { coverage, spentBefore } from '../lint/item-coverage.mjs';

const obj = (id, interactions, initial_state = 'default') => ({ id, name: id, initial_state, interactions });
const look = { verb: 'look', when: [], then: [{ type: 'message', text: 'x' }] };
const st = (object, state) => ({ type: 'object_state', object, state });

// Tilly in small: shelf → magnet, magnet fishes the key out of the crack (spent), the key opens the chest (spent),
// and the chest's close-up opens only once the chest is open (the locked Look comes first: first match).
function game() {
  return {
    setting: { initial_view: 'room' },
    items: ['magnet', 'key', 'drawing'].map((id) => ({ id, name: id, description: '', icon: '', examine: [] })),
    views: [{ id: 'room', objects: ['shelf', 'crack', 'chest', 'lamp'] }, { id: 'chest_closeup', back_label: 'Room', objects: ['teddy', 'paper'] }],
    objects: [
      obj('shelf', [{ verb: 'hand', when: [st('shelf', 'full')], then: [{ type: 'add_item', item: 'magnet' }, { type: 'set_state', object: 'shelf', state: 'empty' }] }, look], 'full'),
      obj('crack', [{ verb: 'use_item', item: 'magnet', when: [st('crack', 'key_inside')], then: [{ type: 'sequence', beats: [{ effects: [{ type: 'set_state', object: 'crack', state: 'empty' }, { type: 'remove_item', item: 'magnet' }, { type: 'add_item', item: 'key' }] }] }] }, look], 'key_inside'),
      obj('chest', [
        { verb: 'look', when: [st('chest', 'locked')], then: [{ type: 'message', text: 'Locked.' }] },
        { verb: 'look', when: [], then: [{ type: 'set_view', view: 'chest_closeup' }] },
        { verb: 'use_item', item: 'key', when: [st('chest', 'locked')], then: [{ type: 'set_state', object: 'chest', state: 'open' }, { type: 'remove_item', item: 'key' }, { type: 'set_view', view: 'chest_closeup' }] },
      ], 'locked'),
      obj('lamp', [look]),
      obj('teddy', [look]),
      obj('paper', [{ verb: 'hand', when: [], then: [{ type: 'add_item', item: 'drawing' }] }]),
    ],
  };
}

test('item coverage: an item spent before the room opens is never held there, so its pairs there drop out', () => {
  const s = game();
  const sb = spentBefore(s);
  assert.deepEqual([...sb.keys()].sort(), ['key', 'magnet']);      // the key spent opening it; the magnet spent before the key exists
  assert.deepEqual([...sb.get('key')], ['chest_closeup']);
  const cv = coverage(s);
  const key = cv.items.find((r) => r.item === 'key');
  assert.deepEqual(key.views, ['room']);
  assert.deepEqual(key.pairs.map((p) => p.object).sort(), ['chest', 'lamp', 'shelf']);   // no teddy, no paper
  assert.equal(cv.untryable, 4);                                                           // key and magnet × teddy, paper
  assert.equal(cv.items.find((r) => r.item === 'drawing').views.length, 2);               // the drawing is held in both
  assert.equal(coverage(s, { allRooms: true }).untryable, 0);                              // --all-rooms keeps them
});

test('item coverage: anything it cannot prove stays counted (conservative)', () => {
  // a second way into the close-up that needs nothing: the key can be held there
  let s = game();
  s.objects.find((o) => o.id === 'lamp').interactions.push({ verb: 'hand', when: [], then: [{ type: 'set_view', view: 'chest_closeup' }] });
  assert.equal(spentBefore(s).size, 0);
  // the shelf gives a magnet again and again: spending one proves nothing
  s = game();
  s.objects.find((o) => o.id === 'shelf').interactions[0].when = [];
  assert.ok(!spentBefore(s).has('magnet'));
  assert.ok(spentBefore(s).has('key'));
  // the key's removal is behind a condition: not sure to happen
  s = game();
  const use = s.objects.find((o) => o.id === 'chest').interactions[2];
  use.then = [{ type: 'set_state', object: 'chest', state: 'open' }, { type: 'conditional_effect', when: [], then: [{ type: 'remove_item', item: 'key' }] }, { type: 'set_view', view: 'chest_closeup' }];
  assert.ok(!spentBefore(s).has('key'));
  // the chest can also be opened another way (a crowbar from anywhere): the key may still be in the pocket
  s = game();
  s.objects.find((o) => o.id === 'lamp').interactions.push({ verb: 'hand', when: [], then: [{ type: 'set_state', object: 'chest', state: 'open' }] });
  assert.equal(spentBefore(s).size, 0);
  // a sequence that may stop when the player leaves (in_view): only its first beat is sure
  s = game();
  s.objects.find((o) => o.id === 'crack').interactions[0].then[0] = { type: 'sequence', in_view: true, beats: [{ effects: [{ type: 'add_item', item: 'key' }, { type: 'set_state', object: 'crack', state: 'empty' }] }, { effects: [{ type: 'remove_item', item: 'magnet' }] }] };
  assert.ok(!spentBefore(s).has('magnet'));
  assert.ok(spentBefore(s).has('key'));
});

test('item coverage: a person\'s own fallbacks.use_item line half-covers every item; people under half warn in any game', async () => {
  const { check, format, PERSON_MIN } = await import('../lint/item-coverage.mjs');
  const talk = { verb: 'talk', when: [], then: [{ type: 'message', text: 'Move along.', speaker: 'Kroll' }] };   // someone else speaks: a person
  const s = {
    setting: { initial_view: 'yard' },
    items: ['spoon', 'soap', 'cash'].map((id) => ({ id, name: id, description: '', icon: '', examine: [] })),
    views: [{ id: 'yard', objects: ['bench', 'guard', 'prisoner'] }, { id: 'cell', objects: ['bunk'] }],
    objects: [
      obj('bench', [{ verb: 'hand', when: [], then: [{ type: 'add_item', item: 'spoon' }, { type: 'add_item', item: 'soap' }, { type: 'add_item', item: 'cash' }, { type: 'set_view', view: 'cell' }] }]),
      { ...obj('guard', [talk, { verb: 'use_item', item: 'cash', when: [], then: [] }]), fallbacks: { use_item: ['"Keep your {item}, inmate."'] } },
      { ...obj('prisoner', [talk]), fallbacks: { use_item: [] } },   // no line of his own yet
      obj('bunk', [look, { verb: 'talk', when: [], then: [{ type: 'message', text: '"Night, bunk."', speaker: 'Gus' }] }]),   // the hero talks to it: not a person
    ],
    character: { name: 'Gus' },
  };
  const cv = coverage(s);
  const guard = cv.items.flatMap((r) => r.pairs).filter((p) => p.object === 'guard');
  assert.deepEqual(guard.map((p) => [p.covered, p.half]).sort(), [[false, true], [false, true], [true, false]]);
  assert.equal(cv.half, 2);
  assert.equal(cv.covered, 1);
  // guard: cash 1 + spoon 0.5 + soap 0.5 = 2/3; prisoner 0/3; bunk 0/3 → (1 + 1) / 9
  assert.equal(cv.ratio, 2 / 9);
  const persons = Object.fromEntries(cv.persons.map((r) => [r.object, r.ratio]));
  assert.deepEqual(persons, { guard: 2 / 3, prisoner: 0 });
  assert.equal(cv.oneRoom, false);
  const ws = check(s);
  assert.equal(ws.length, 1);
  assert.match(ws[0], /1 person\(s\) answer under 50% .*prisoner \(0% of 3\)/);
  assert.ok(PERSON_MIN === 0.5);
  assert.match(format(cv), /2 half/);
  // metadata.lint.people names one the rule can't see
  s.metadata = { lint: { people: ['bunk'] } };
  assert.match(check(s)[0], /2 person\(s\).*bunk/);
  delete s.metadata;
  // the prisoner gets a line of his own, naming the item or not: half of every item, exactly the bar
  s.objects.find((o) => o.id === 'prisoner').fallbacks.use_item.push('"Not interested."');
  assert.deepEqual(check(s), []);
  s.objects.find((o) => o.id === 'prisoner').fallbacks.use_item = ['"A {item}? What would I do with a {item}?"'];
  assert.deepEqual(check(s), []);
  // an item's own fallback half-covers that item on every thing
  s.items.find((i) => i.id === 'soap').fallback = ['The soap slips off the {object}.'];
  const bunkSoap = coverage(s).items.find((r) => r.item === 'soap').pairs.find((p) => p.object === 'bunk');
  assert.equal(bunkSoap.half, true);
});
