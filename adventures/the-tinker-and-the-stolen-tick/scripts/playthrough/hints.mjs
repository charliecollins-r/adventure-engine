#!/usr/bin/env node
/** The hint the game would give before every step of the route, and of a few orders a player really wanders into (the witch
 *  first, the wax forgotten, the cloves forgotten): read down it and see that each one points at the next thing to do.
 *
 *      node scripts/playthrough/hints.mjs [route|witch_first|lore_first|no_wax|no_cloves|set_down]     (none: all)
 *
 *  At every step it also asks what the four rooms along the road would each say, and fails if one sends him east while a room
 *  further on sends him back west: two hints pointing at each other. */
import { readFileSync, mkdtempSync } from 'fs';
import { dirname, join, resolve } from 'path';
import { tmpdir } from 'os';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
const here = dirname(fileURLToPath(import.meta.url)), scn = resolve(here, '../..'), root = process.env.ADVENTURE_ENGINE ?? resolve(scn, '../..');
const need = createRequire(join(root, 'client/package.json'));
const out = join(mkdtempSync(join(tmpdir(), 'hints-')), 'engine.cjs');
need('esbuild').buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
const { AdventureEngine } = createRequire(out)(out);
const adventure = JSON.parse(readFileSync(join(scn, 'adventure.json'), 'utf8'));
const go = (obj) => ({ do: 'interact', obj, verb: 'move' }), hand = (obj) => ({ do: 'interact', obj, verb: 'hand' }), look = (obj) => ({ do: 'interact', obj, verb: 'look' });
const talk = (obj, ...labels) => [{ do: 'interact', obj, verb: 'talk' }, ...labels.map((label) => ({ do: 'choose', label }))];
const use = (item, obj) => ({ do: 'interact', obj, verb: 'use_item', item });
const START = [hand('low_ball'), go('to_tower'), ...talk('tock_new'), go('tower_out')];
const WOLF = [go('to_cross'), ...talk('grisle'), use('ball', 'grisle')];
const LORE = ['"How do you get a witch out of her house?"', '"What is a witch afraid of?"', '"Does she live alone?"', '"Rest well, Mister Quill."'];
const TOOTH = [use('cloves', 'troll'), use('pliers', 'troll_numb'), hand('beach')];
const ORDERS = {
  route: JSON.parse(readFileSync(join(here, 'route.json'), 'utf8')),
  no_cloves: [...START, use('snips', 'goose'), ...WOLF, go('cross_east'), ...talk('troll'), go('bridge_west'), go('cross_west'), hand('bowl'), go('to_cross'), go('cross_east'), ...TOOTH],
  witch_first: [...START, hand('bowl'), hand('jar_stall'), hand('wax_slab'), ...WOLF, go('cross_east'), ...talk('troll'), ...TOOTH, go('span'), look('window'), go('garden_west'), go('bridge_west'), go('cross_west'), go('to_church'), use('sand', 'stone'),
    ...talk('ghost', LORE[0], LORE[3]), go('church_out'), use('jar', 'seed_clock'), go('to_cross'), go('cross_east'), go('span')],
  lore_first: [...START, hand('jar_stall'), ...WOLF, go('cross_east'), hand('beach'), go('bridge_west'), go('cross_west'), go('to_church'), use('sand', 'stone'), ...talk('ghost', ...LORE), go('church_out'), use('jar', 'seed_clock'),
    { do: 'combine', a: 'skillet', b: 'sand' }, go('to_cross'), go('cross_east'), ...talk('troll'), go('bridge_west'), go('cross_west'), hand('bowl'), go('to_cross'), go('cross_east'), use('cloves', 'troll'), use('pliers', 'troll_numb'), go('span')],
  no_wax: [...START, hand('bowl'), hand('jar_stall'), ...WOLF, go('cross_east'), ...talk('troll'), ...TOOTH, go('bridge_west'), go('cross_west'), go('to_church'), use('sand', 'stone'), ...talk('ghost', ...LORE), go('church_out'), use('jar', 'seed_clock'),
    { do: 'combine', a: 'skillet', b: 'sand' }, go('to_cross'), go('cross_east'), go('span'), use('jar_seeds', 'path'), use('snips', 'catmint'), hand('bell'), go('door'), use('catmint', 'cat'), go('parlour_out'), go('garden_west'), go('bridge_west'), go('cross_west'),
    hand('wax_slab'), go('to_cross'), go('cross_east'), go('span'), go('door'), use('wax', 'bell_jar'), go('parlour_out'), go('door'), use('jar', 'tick'), go('parlour_out'), use('skillet_bright', 'witch_hold'), go('garden_west'), go('bridge_west'), go('cross_west')],
};
ORDERS.set_down = [...ORDERS.route.slice(0, ORDERS.route.findIndex((s) => s.item === 'jar_tick') + 1), go('tower_out')];  // beside his sister, and out again unwound
const ROAD = ['green', 'cross', 'bridge', 'garden'];
const hintIn = (e, id) => { const h = adventure.views.find((v) => v.id === id).hints ?? []; return h[h.reduce((b, x, k) => (e.evaluateConditions(x.when) ? k : b), -1)]?.text ?? ''; };
const EAST = /\beast\b|over the bridge|to the bridge|bridge road/i, WEST = /\bwest\b|at the fair|to the fair|in the churchyard/i;
/** Which way along the road each room's hint sends him: 1 east, -1 west, 0 neither (or both). */
const way = (e, id) => { const t = hintIn(e, id); return Number(EAST.test(t)) - Number(id !== 'green' && WEST.test(t)); };
let bad = 0;
for (const name of process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(ORDERS)) {
  const e = new AdventureEngine(adventure, { begin: false });
  e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
  e.beginGame();
  console.log(`\n== ${name}`);
  let last = '';
  for (const s of ORDERS[name]) {
    if (['note', 'wait'].includes(s.do)) continue;
    if (e.getCloseupImage?.()) e.dismissCloseup();
    if (!e.getDialogue() && e.hasDialogueReturn?.()) e.reopenDialogue();
    const v = e.getCurrentView(), i = (v.hints ?? []).reduce((b, h, k) => (e.evaluateConditions(h.when) ? k : b), -1);
    const line = `${v.id}: ${v.hints?.[i]?.text ?? '-'}`;
    if (s.do !== 'choose') { console.log(`${line === last ? '   (same)' : line}\n      > ${s.verb ?? s.do} ${s.item ? `${s.item} on ` : ''}${s.obj ?? `${s.a}+${s.b}`}`); last = line; }
    const ways = ROAD.map((id) => way(e, id));
    for (let a = 0; a < ROAD.length; a++) for (let b = a + 1; b < ROAD.length; b++)
      if (ways[a] > 0 && ways[b] < 0) { console.log(`      !! ${ROAD[a]} says "${hintIn(e, ROAD[a])}" and ${ROAD[b]} says "${hintIn(e, ROAD[b])}"`); bad += 1; }
    if (s.do === 'interact') {
      if (!e.getVisibleObjects?.().some((o) => o.id === s.obj)) { console.log(`      !! ${s.obj} is not here`); bad += 1; break; }
      e.interact(s.obj, s.verb, s.item);
    } else if (s.do === 'combine') e.combineItems(s.a, s.b);
    else if (s.do === 'choose') { const d = e.getDialogue(); const k = [...d.choices.map((c) => c.label), d.leave].indexOf(s.label); if (k < 0) { console.log(`      !! no choice ${s.label}`); bad += 1; break; } e.selectDialogueChoice(k); }
  }
  if (name === 'set_down') for (const v of adventure.views) {
    const t = hintIn(e, v.id);
    if (v.id !== 'tower' && !/key/.test(t)) { console.log(`      !! he is home, and ${v.id} says "${t}"`); bad += 1; }
  }
}
process.exit(bad ? 1 : 0);
