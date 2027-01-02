#!/usr/bin/env node
// Plays an adventure through the real game in a browser, the way a player would, and records everything:
// every action, the lines it printed, a dialogue's choices, and a screenshot after each step. A step that leaves two
// heroes on screen (the character and one of his poses, or two poses) is a route error.
// The review panel reads the result (log.md + shots/), so a persona judges what a player sees.
//
//   node tools/playthrough/play.cjs <adventure-id> <out-dir> [route.json] [--settle ms] [--base http://localhost:5173] [--engine|--mouse] [--film 041,043]
//
// Each step goes through the player's own click handlers (window.__playerClick and friends in AdventurePlayer), as a
// click would: he walks to his stand spot, into look and talk range, along a traverse, before the thing answers.
// --engine acts through the engine directly instead (the older, faster way: no walking; route-check.mjs is that, in Node).
// --mouse clicks each interact step's object with the real mouse instead, where a player would: at the point of its
// box nearest the middle that a click really reaches (the top element there is the object's own hotspot), after
// right-clicks that turn the cursor to the step's verb. A hotspot another box covers (a letterbox listed before its
// door) fails the step ("a real click can't reach it") and is then acted on by id, so the rest of the route still
// plays. Item uses are hit-tested the same way, then clicked by id with the item (no inventory clicking).
//
// route.json defaults to adventures/<id>/scripts/playthrough/route.json. Needs the dev server (cd client && npm run dev)
// and Playwright with Chromium. --settle: ms the game runs after loading before the first step (default 3000).
// Exits 1 if the route had errors or ended anywhere but a win.
//
// --early-click <obj>[:verb] (verb default hand) plays no route: it loads the game, waits for the opening's staged
// moment (a sequence saying `lock_input` lines, engine.isLockedMoment()) to reach a pause between its lines, clicks
// the object with the real mouse there, as an impatient player does, and films the hero until the game is at rest.
// It fails if the hero is ever drawn twice, if he moves before the moment is over (the click must be held: heldClick.ts),
// if the opening's own pose comes back after he has moved (Follow the Water's round 21: the seated pose replayed at the
// tin), or if the held click never plays (he never reaches the object's stand spot). A Look or Talk the hero answers
// where he sits (within the thing's look or talk range, or in place) needn't move him: it passes once its answer is said
// after the moment is over, and fails if the answer comes while the moment still plays. A click on the hero herself
// (the view's character.object_id) is empty in a moment (heldClick.ts heroClickIsEmpty): it passes when it is skipped and
// never answered (Follow the Water's round 29). A walk the moment plays itself (a traverse in its locked sequence:
// Blackmarsh's Gus up off the bunk and over to the room's middle) is not the click slipping through: the held click
// starts from where that walk ends (Blackmarsh's round 27). A locked moment the held click itself starts once the
// opening is over (Tilly's chest says "Locked!" with lock_input) is not the opening still playing. The hero is counted
// as the page draws him (his element and the poses in the page), not as the engine has him a render ahead.
// Frames in <out-dir>/shots.
// --early-click <obj>:<verb>:line clicks while one of the opening's `lock_input` lines is being said (the picture's
// input lock takes the click) instead of in a pause: the click skips that line and must still be held and played once
// the moment is over (heldClick.ts lockedLineHoldsClick; Tilly's round 3 lost it). Verb `auto` presses no verb key
// (a `setting.simple_verbs` game clicks with the thing's own verb).
// --click-during a[:verb],b[:verb] (verbs default auto) plays no route: the opening skipped, it clicks `a`, and while
// a's line is said (and its pose plays) clicks `b` with the real mouse; it fails if the hero sets off for `b` and is
// walked back (a's pose or walk taking over), or if b's answer is never said (Tilly's polish round 5). A line that
// locks input (a staged moment) is clicked through, as --early-click …:line does: the click must be held and played
// once the moment is over (Tilly's round 6: the chair's locked line refused the click). Frames in <out-dir>/shots,
// the log in click-during.md.
// The route format is documented in tools/playthrough/README.md; in short, a JSON list of steps:
//   {"do": "interact", "obj": "toilet", "verb": "hand", "item": "styrofoam_cup"}   (item optional; verb use_item with an item)
//   {"do": "choose", "label": "words from the choice"}                         a dialogue choice (exact label, else id, else
//                                                                              a label prefix, else the one label containing it)
//   {"do": "combine", "a": "item", "b": "item"}
//   {"do": "examine", "item": "kite"}
//   {"do": "back"}                                                             the close-up's back button
//   {"do": "start", "password": "<id>"}                                        first: where the route starts (also
//                                                                              "dev_skip": N, or "opening": "skip")
//   {"do": "note", "text": "Day 2: the showers"}                               a heading in the log
//   {"do": "wait", "ms": 6000, "text": "the intro plays"}                       stand still; logs what was said
//   {"do": "waitcycle", "cycle": "camera_sweep", "phase": "away"}               wait (up to 20 s) for a cycle's phase
//   {"do": "keypad", "keys": ["Red", "Yellow", "Blue", "Green"]}               press the open keypad's buttons (data-key)
//   {"do": "closewidget", "within": 5000}                                      close an open puzzle widget the way a player
//                                                                              does (its Step away button, else Escape);
//                                                                              waits up to `within` ms for one to open first
//   {"do": "rhythm", "within": 5000}                                           play the open rhythm widget right: waits for
//                                                                              it, shows it, then solves it through the engine
//                                                                              (finishRhythm(true), its on_solve; logged as such)
// A keypad step may carry "walk_away": {"exit": "stern_to_funnel", "until": "I'm coming up", "every": 1500}: from the
// solve, the way out is clicked through the player's click path every `every` ms until the line with `until` has been
// said and the staged moment is over (walkAwayVerdict); a click that takes her out before then is a route error. The
// last held click plays once the moment is over, so the route's next step through the same way out is skipped.
// Since round 17 the clicks go round the way out, a point on no thing (floor or water) and the hero ("also": ["empty",
// "self"] by default, [] for the exit alone), and any line on screen that is not one of the adventure's lock_input
// lines before the moment is over is the error (a click answered mid-moment). Since round 18 the round also takes
// "hero": the real mouse on the hero's click box, and for 3 s after the moment ends a new line in its room that is not
// one of its own is the error (a click held through the moment and answered after: strayAfterMoment). Since round 19
// it also takes "thing": the real mouse on a visible thing that is no way out and not the hero (the stern hull).
// --film numbers are the log's step numbers (log.md, shots/NNN.png): 1-based over the route's steps, "note" steps
// counted, "start" and "answers" steps not; they are not route.json's 0-based indices.
// Optional on any step: "wait" (ms at least, default 300; after it the route waits until the game is at rest: common.idle),
// "maxWait" (ms, default 45000: the cap on that rest), "shot": false.
const fs = require('fs');
const path = require('path');
const { parseArgs, adventureInfo, defaultFile, load, idle, busyReasons, overlaps, itemsCover, harnessTag } = require('./common.cjs');

/** Wait until the game has come to rest (common.idle: nothing timed still to run, no line waiting its turn, no
 *  lock_input line, walk, traverse or cinematic), keeping the line being said on screen for the shot. Logs what kept
 *  it busy if `maxMs` passes first (a looping delay), and carries on. */
async function rest(page, log, maxMs, onPoll = null) {
  if (await idle(page, { maxMs, lines: 'last', onPoll })) return true;
  log.push(`*(still busy after ${Math.round(maxMs / 1000)} s: ${(await busyReasons(page, { lines: 'last' })).join(', ') || 'unknown'}; acting anyway)*`, '');
  return false;
}

/** A step that took the hero out of the room while a moment was still playing there: before = {view, locked,
 *  chain} read just before the step acted (locked: engine.isLockedMoment(), a lock_input sequence's beats still to
 *  come; chain: engine.isChainBusy(), the last action's beats or delays still to come), after = {view}. Returns null,
 *  or {error} (a staged moment walked out of: a player can't, the click is held) or {warning} (the last action still
 *  had beats to play: its words may follow her into the next room). The Marguerite's round 15: the route left the
 *  stern mid-climax and W-H-O, MARCHAND and the lift played at the funnel. */
function leftMidMoment(before, after) {
  if (!before || !after || before.view === after.view) return null;
  if (before.locked) return { error: `left ${before.view} for ${after.view} while a staged moment (a lock_input sequence) was still playing there` };
  if (before.chain) return { warning: `left ${before.view} for ${after.view} while the last action still had beats or delays to play` };
  return null;
}

/** What a walk-away clicks besides the way out, in turn (round 17: a spot on no thing and the hero by id; round 18:
 *  the hero with the real mouse; round 19: a thing that is no way out, with the real mouse). */
const WALK_AWAY_ALSO = ['empty', 'self', 'hero', 'thing'];

/** A route step's `walk_away` (the Marguerite's round 16: after W-H-O an exit click walked her to the funnel and the
 *  rest of the climax played there): `samples` are what the game showed every 50 ms while an impatient player clicked
 *  the way out ({view, locked: engine.isLockedMoment(), lines: the lines on screen}), `room` where the moment plays,
 *  `until` words of its last line. The click must be held from the first sample until that line has been said and
 *  the moment is over: a sample in another room before then is the error. Returns {error} or {ok, clicks, heardAt}. */
function walkAwayVerdict(samples, room, until, lockedLines = null) {
  let heard = -1;
  for (let i = 0; i < samples.length; i++) {
    const s = samples[i];
    if (heard < 0 && (s.lines || []).some((l) => l.includes(until))) heard = i;
    const over = heard >= 0 && !s.locked;
    // since round 17 the clicks land on the floor or water and on the hero too: none of them may be answered while
    // the moment plays (a line that is not one of the moment's own lock_input lines is the click's answer)
    if (lockedLines && !over) {
      const stray = (s.lines || []).find((l) => !lockedLines.has(l));
      if (stray) return { error: `answered "${stray.slice(0, 60)}" at sample ${i + 1} of ${samples.length} while the moment still played` };
    }
    if (s.view !== room && !over) {
      return { error: `walked off to ${s.view} at sample ${i + 1} of ${samples.length}, ${heard < 0 ? `before "${until}" was said` : 'while the moment still played'}` };
    }
    if (over) return { ok: true, clicks: i + 1, heardAt: heard + 1 };
  }
  return heard < 0 ? { error: `"${until}" was never said in ${samples.length} samples` } : { error: 'the moment never ended' };
}

/** After a walk-away's moment is over (the Marguerite's round 18): `samples` are what the game showed for about 3 s
 *  after the moment ended, with no more clicks. A held click on the hero was played then, her own Look said over the
 *  moment's last line: any line in `room` that is not one of the moment's own lock_input lines (or one already on
 *  screen as it ended, `before`) is a click answered late. Returns null or {error}. */
function strayAfterMoment(samples, room, lockedLines, before = []) {
  const known = new Set([...(lockedLines || []), ...before]);
  for (let i = 0; i < samples.length; i++) {
    const s = samples[i];
    if (s.view !== room) return null;   // the held way out has played: she is gone
    const stray = (s.lines || []).find((l) => !known.has(l));
    if (stray) return { error: `answered "${stray.slice(0, 60)}" ${((i + 1) * 0.1).toFixed(1)} s after the moment ended (a click held through it and played after)` };
  }
  return null;
}

/** Which of a dialogue's choices a route's `choose` step names: an exact label first (case and spacing aside), then
 *  a choice `id`, then a label that starts with the words, then (for older routes) the one label that contains them.
 *  `choices` is a list of {label, id?}. Returns {index} or {error, closest} (the nearest labels, best first). */
function pickChoice(choices, want) {
  const norm = (t) => String(t ?? '').toLowerCase().replace(/\s+/g, ' ').trim();
  const w = norm(want.label ?? want.id);
  const labels = choices.map((c) => norm(c.label));
  let i = labels.indexOf(w);
  if (i < 0 && (want.id ?? want.label) != null) i = choices.findIndex((c) => c.id != null && norm(c.id) === norm(want.id ?? want.label));
  if (i < 0 && w) i = labels.findIndex((l) => l.startsWith(w));
  if (i < 0 && w) { const hits = labels.map((l, k) => (l.includes(w) ? k : -1)).filter((k) => k >= 0); if (hits.length === 1) i = hits[0]; }
  if (i >= 0) return { index: i };
  const closest = choices.map((c) => ({ label: c.label, d: distance(w, norm(c.label).slice(0, Math.max(w.length, 1) + 8)) }))
    .sort((a, b) => a.d - b.d).slice(0, 3).map((c) => c.label);
  return { error: `choice not found: "${want.label ?? want.id}"; closest is ${closest.map((l) => `"${l}"`).join(', ') || '(no choices)'}`, closest };
}

/** Levenshtein distance (small strings: dialogue labels). */
function distance(a, b) {
  const row = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    let prev = row[0]; row[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const t = row[j];
      row[j] = Math.min(row[j] + 1, row[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = t;
    }
  }
  return row[b.length];
}

/** Where a route's "start" step starts: { password } (a setting.passwords entry, or a synthetic one for a dev_skip
 *  milestone: { from_dev_skip: N }, which AdventureEngine.startFromPassword starts the same way), { opening: 'skip' },
 *  or { error }. The browser starts there with ?password=<id> or ?devSkip=<N>, or by the skip button. */
function routeStart(adventure, step) {
  const pws = [].concat(adventure.setting?.passwords ?? []);
  const skips = [].concat(adventure.setting?.dev_skip ?? []);
  if (step.password != null) {
    const p = pws.find((x) => x.id === step.password);
    return p ? { password: p, query: `password=${encodeURIComponent(p.id)}` } : { error: `no setting.passwords "${step.password}" (ids: ${pws.map((x) => x.id).join(', ') || 'none'})` };
  }
  if (step.dev_skip != null) {
    const n = Number(step.dev_skip);
    if (!skips[n]) return { error: `no setting.dev_skip ${step.dev_skip} (the adventure has ${skips.length})` };
    return { password: { id: `dev_skip:${n}`, title: skips[n].label || `dev_skip ${n}`, code: '', from_dev_skip: n }, query: `devSkip=${n}` };
  }
  if (step.opening === 'skip') return { opening: 'skip' };
  return { error: 'a start step names "password", "dev_skip" or "opening": "skip"' };
}

const USAGE = 'usage: node tools/playthrough/play.cjs <adventure-id> <out-dir> [route.json] [--settle ms] [--base http://localhost:5173] [--engine|--mouse] [--film 041,043] [--early-click obj[:verb]] [--click-during a[:verb],b[:verb]]';

/** The number key that picks `verb` by name, in the player's own order (AdventurePlayer VERB_ORDER): a
 *  `setting.simple_verbs` game puts its smart `auto` first, so key 3 is Move there, not Hand (Tilly's polish round 5). */
async function verbKey(page, verb) {
  const simple = await page.evaluate(() => !!window.__engine.getAdventure().setting?.simple_verbs);
  const order = simple ? ['auto', 'look', 'move', 'hand', 'talk'] : ['look', 'move', 'hand', 'talk'];
  const i = order.indexOf(verb);
  if (i < 0) throw new Error(`no verb \`${verb}\` (the verbs: ${order.join(', ')})`);
  return String(i + 1);
}

/** --early-click: a click during the opening's staged moment is held, and the hero is drawn once, where he should be. */
async function earlyClick(page, out, spec) {
  const [obj, verb0 = 'hand', mode = ''] = spec.split(':');
  const duringLine = mode === 'line';
  // `auto`: no verb key; the verb is the one the thing answers to (simple_verbs), read once the click is placed
  let verb = verb0;
  const fails = [];
  // a walk the locked moment plays itself (a traverse inside the opening's sequence: Blackmarsh's Gus up off the bunk
  // and over to the room's middle) is the moment's own, not the held click's: every traverse the UI takes while the
  // moment is locked is recorded with where it ends, and the hero walking it is not a click that slipped through
  await page.evaluate(() => {
    const e = window.__engine;
    if (e.__walksWrapped) return;
    e.__walksWrapped = true;
    window.__momentWalks = [];
    const take = e.takeTraverse.bind(e);
    e.takeTraverse = () => {
      const tr = take();
      if (tr && e.isLockedMoment()) window.__momentWalks.push({ x: tr.end.x, y: tr.end.y });
      return tr;
    };
  });
  const sample = () => page.evaluate(() => {
    const e = window.__engine; const p = e.getCharacterPlacement() || {};
    return { locked: e.isLockedMoment(), staging: e.isStaging(), inputLocked: !!(window.__inputLocked && window.__inputLocked()),
      wake: !!document.querySelector('[data-wake-hold], [data-skip-intro], [data-skip-prologue]'),
      // what is drawn: the hero's own element and each pose standing in for him that is in the page (an engine read
      // alone counted a pose the page hadn't drawn yet beside the hero it was about to replace: Tilly's round 4)
      heroes: document.querySelectorAll('[data-character]').length
        + e.getHeroPosesShown().filter((id) => document.querySelector(`[data-object-id="${id}"]`)).length,
      set: p.sprite_set || '-', x: Math.round(p.x || 0), y: Math.round(p.y || 0), line: (e.getMessages()[0] || '').slice(0, 50),
      items: e.getInventoryIds(), rest: e.isAtRest() && !(window.__uiBusy && window.__uiBusy()), view: e.getCurrentView().id,
      walk: (window.__momentWalks || []).slice(-1)[0] || null };
  });
  // a pause between the opening's lines, at least one said, nothing covering the picture
  // (EARLY_ANY=1: any pause after a line, isLockedMoment() or not: shows the old behaviour when the hold is switched off)
  let at = null, pt = null, keyed = false, first = null;
  for (let t = 0; t < 2400; t++) {
    const s = await sample();
    if (!s.wake && !first) first = s.set;   // how the room shows him as it comes up (sitting under the wing)
    const when = duringLine ? s.locked && s.inputLocked && !!s.line && !s.wake
      : (s.locked || (process.env.EARLY_ANY && first && s.set === first)) && !s.inputLocked && !s.wake;
    if (when) {
      if (!keyed && verb !== 'auto') await page.keyboard.press(await verbKey(page, verb));
      keyed = true;
      pt = await page.evaluate(reachPoint, [obj, duringLine]);
      if (pt.x !== undefined) { at = s; break; }
    }
    await page.waitForTimeout(30);
  }
  if (!at) return { fails: [`the opening never had a pause between locked lines where a real click reaches \`${obj}\` (${pt ? pt.blocked || 'not shown' : 'no staged moment?'})`], log: [] };
  if (verb === 'auto') verb = await page.evaluate((o) => window.__engine.smartVerb(o), obj);
  const seat = at.set;
  let home = [at.x, at.y];
  const STANDING = new Set(['idle', 'standup', 'stand', '-']);
  // a Look or Talk answered where he sits: the answer's first line, read from the first interaction that holds now
  const answer = (verb === 'look' || verb === 'talk') ? await page.evaluate(([o, v]) => {
    const e = window.__engine;
    const ob = (e.getAdventure().objects || []).find((x) => x.id === o);
    const it = (ob?.interactions || []).find((i) => i.verb === v && e.conditionsHold(i.when));
    const first = (effs) => {
      for (const f of [].concat(effs || [])) {
        if (!f || typeof f !== 'object') continue;
        if (f.type === 'message' && f.text) return f.text;
        const k = first(f.beats ? f.beats.map((b) => b.effects).flat() : f.then || f.effects || f.steps?.map((st) => st.effects).flat());
        if (k) return k;
      }
      return null;
    };
    const inRange = !e.getLookApproach(o, e.getCharacterPlacement() || undefined, v);
    // a click on the hero's own object in a moment is an empty click (heldClick.ts heroClickIsEmpty): never answered
    const hero = (e.getCurrentView().character || {}).object_id === o;
    return { text: it ? first(it.then) || (typeof it.response === 'string' ? it.response : null) : null, inRange, hero };
  }, [obj, verb]) : null;
  // the rooms the click can lead to (a way out: a set_view among the effects of its verb's or Move's interactions that
  // hold now): once the room has changed to one of them the click has played, wherever the stand spot of the old room
  const targets = await page.evaluate(([o, v]) => {
    const e = window.__engine;
    const ob = (e.getAdventure().objects || []).find((x) => x.id === o);
    const out = [];
    const walk = (effs) => {
      for (const f of [].concat(effs || [])) {
        if (!f || typeof f !== 'object') continue;
        if (f.type === 'set_view' && f.view) out.push(f.view);
        walk(f.then); walk(f.else); walk(f.effects);
        (f.beats || []).forEach((bt) => walk(bt.effects));
        (f.steps || []).forEach((st) => walk(st.effects));
      }
    };
    for (const it of ob?.interactions || []) if ((it.verb === v || it.verb === 'move') && e.conditionsHold(it.when)) walk(it.then);
    return out;
  }, [obj, verb]);
  const startView = at.view;
  await page.mouse.click(pt.x, pt.y);
  const log = [`clicked \`${obj}\` with ${verb} at ${Math.round(pt.x)},${Math.round(pt.y)} ${duringLine ? `while the opening's locked line "${at.line}" was said` : 'in a pause of the opening'}; the hero sat as \`${seat}\` at (${home})`];
  let moved = false, k = 0, restFor = 0, answeredEarly = false, answered = false;
  // once the opening's moment is over, a locked moment after it is the held click's own (Tilly's chest: "Locked!"
  // said with lock_input), not the opening still playing
  let openingOver = false;
  const said = (s) => answer?.text && s.line && answer.text.startsWith(s.line.slice(0, 40));
  for (let t = 0; t < 600; t++) {
    const s = await sample();
    if (t % 4 === 0) {
      const f = `early-${String(k++).padStart(3, '0')}.png`;
      await page.screenshot({ path: path.join(out, 'shots', f) }).catch(() => {});
      log.push(`${f}: ${s.set} at (${s.x}, ${s.y})${s.locked ? ' [moment]' : ''}${s.staging ? ' [staging]' : ''} | ${s.line}`);
    }
    if (s.heroes > 1) fails.push(`the hero is drawn ${s.heroes} times (${s.set} at ${s.x},${s.y})`);
    if (!s.locked) openingOver = true;
    const openingLocked = s.locked && !openingOver;
    let away = Math.hypot(s.x - home[0], s.y - home[1]) > 4;
    if (openingLocked && away && !moved && s.walk) {
      // the moment's own walk: on its way he is not away; at its end, that is where the held click starts from
      if (Math.hypot(s.x - s.walk.x, s.y - s.walk.y) <= 4) home = [s.walk.x, s.walk.y];
      away = false;
    }
    if (openingLocked && away && !moved) fails.push(`the hero moved to (${s.x}, ${s.y}) while the opening was still playing: the click was not held`);
    if (away) moved = true;
    if (s.view !== startView && targets.includes(s.view)) moved = true;
    // a pose the opening put him in (Follow the Water's seated `sit`), never his own standing set: a hero who opens
    // standing (the Marguerite's `idle`) is back in it at rest wherever he walked
    if (moved && s.set === seat && !STANDING.has(seat)) fails.push(`the opening's pose \`${seat}\` came back at (${s.x}, ${s.y}) after the hero had moved`);
    if (said(s)) { if (openingLocked) answeredEarly = true; else answered = true; }
    if (answer?.inRange && answered && !s.locked && restFor > 10) break;
    if (answer?.hero && !s.locked && restFor > 20) break;   // the hero's own: wait a little past the moment for nothing
    restFor = s.rest && !s.locked ? restFor + 1 : 0;
    if (restFor > 10 && moved) break;
    await page.waitForTimeout(50);
  }
  const end = await sample();
  const stand = await page.evaluate((o) => { const a = window.__engine.getApproach(o); return a ? { x: Math.round(a.x), y: Math.round(a.y) } : null; }, obj);
  log.push(`at rest: ${end.set} at (${end.x}, ${end.y}); items: ${end.items.join(', ') || 'none'}; the stand spot: ${stand ? `(${stand.x}, ${stand.y})` : 'none'}`);
  if (answer?.text) log.push(`the ${verb} answer: "${answer.text.slice(0, 60)}"${answer.inRange ? ' (answered where he is)' : ''}; said ${answeredEarly ? 'DURING' : answered ? 'after' : 'never in'} the moment`);
  if (answeredEarly) fails.push(`the ${verb} on \`${obj}\` was answered while the opening was still playing: the click was not held`);
  // the hero clicked in a moment (heroClickIsEmpty): it only skips the line, is never held, never answered after
  if (answer?.hero) {
    if (answered) fails.push(`the ${verb} on the hero (\`${obj}\`) was answered after the moment: a click on the hero in a moment is empty (heroClickIsEmpty), never held`);
    if (!answered) log.push(`a click on the hero in the moment: skipped the line, never answered (heroClickIsEmpty)`);
    return { fails: [...new Set(fails)], log };
  }
  if (answer?.inRange) {
    if (!answered && !answeredEarly) fails.push(`the held ${verb} on \`${obj}\` was never answered`);
    return { fails: [...new Set(fails)], log };
  }
  if (end.view !== startView && targets.includes(end.view)) {
    log.push(`the click led out of \`${startView}\` to \`${end.view}\`, as its way out does: played`);
    return { fails: [...new Set(fails)], log };
  }
  if (!moved) fails.push('the held click never played: the hero never left the opening\'s spot');
  if (stand && Math.hypot(end.x - stand.x, end.y - stand.y) > 40) fails.push(`the hero ended at (${end.x}, ${end.y}), not at \`${obj}\`'s stand spot (${stand.x}, ${stand.y})`);
  return { fails: [...new Set(fails)], log };
}

/** --click-during a[:verb],b[:verb]: the opening skipped, click `a`; while its answer's line is said (and its pose
 *  plays, if it has one) click `b` with the real mouse. `b` must win: its answer said, or the hero at its stand spot at
 *  rest, never walked back to `a` (Tilly's polish round 5: the pet pose's walk back to the pouf overrode the walk to the
 *  shelf and the click was lost; engine dropHeroMoves). */
async function clickDuring(page, out, spec) {
  const [sa = '', sb = ''] = spec.split(',');
  const [a, va = 'auto'] = sa.split(':');
  const [b, vb = 'auto'] = sb.split(':');
  const fails = [], log = [];
  if (!a || !b) return { fails: ['usage: --click-during a[:verb],b[:verb]'], log };
  for (let i = 0; i < 4; i++) {
    const btn = page.locator('[data-skip-prologue], [data-skip-intro]').first();
    if (!(await btn.count())) break;
    await btn.click().catch(() => {});
    await page.waitForTimeout(600);
  }
  await idle(page, { maxMs: 60000, still: 600 });
  const answerOf = (o, v) => page.evaluate(([o, v]) => {
    const e = window.__engine;
    const verb = v === 'auto' ? e.smartVerb(o) : v;
    const ob = (e.getAdventure().objects || []).find((x) => x.id === o);
    const it = (ob?.interactions || []).find((i) => i.verb === verb && e.conditionsHold(i.when));
    const first = (effs) => {
      for (const f of [].concat(effs || [])) {
        if (!f || typeof f !== 'object') continue;
        if (f.type === 'message' && f.text) return f.text;
        const k = first(f.beats ? f.beats.map((bt) => bt.effects).flat() : f.then || f.effects || f.steps?.map((st) => st.effects).flat());
        if (k) return k;
      }
      return null;
    };
    const st = e.getApproach(o);
    return { verb, text: it ? first(it.then) : null, stand: st ? { x: Math.round(st.x), y: Math.round(st.y) } : null };
  }, [o, v]);
  const hero = () => page.evaluate(() => {
    const e = window.__engine; const p = e.getCharacterPlacement() || {};
    return { x: Math.round(p.x || 0), y: Math.round(p.y || 0), line: e.getMessages()[0] || '', posing: e.isPosing(), poses: e.getHeroPosesShown().length,
      rest: e.isAtRest() && !(window.__uiBusy && window.__uiBusy()) };
  });
  // a's line may lock input (a staged moment: Tilly's climb into the chair says "Up I go!" with lock_input): the
  // picture's input lock takes the click then, so b is aimed through it, as --early-click …:line does, and the click
  // must skip the line, be held and be played once the moment is over (heldClick.ts lockedLineHoldsClick)
  let throughLock = false;
  const click = async (o, v) => {
    if (v !== 'auto') await page.keyboard.press(await verbKey(page, v));
    throughLock = await page.evaluate(() => !!(window.__inputLocked && window.__inputLocked()));
    const pt = await page.evaluate(reachPoint, [o, throughLock]);
    if (pt.x === undefined) return `a real click can't reach \`${o}\` (${pt.blocked || 'not shown'})`;
    await page.mouse.click(pt.x, pt.y);
    return null;
  };
  const A = await answerOf(a, va);
  const errA = await click(a, va);
  if (errA) return { fails: [errA], log };
  log.push(`clicked \`${a}\` (${A.verb}); its answer: "${(A.text || '').slice(0, 60)}"`);
  // wait for a's line (and its pose, if one comes) to be up
  let up = null;
  for (let t = 0; t < 300; t++) {
    const h = await hero();
    if (h.line && (h.posing || h.poses)) { up = h; break; }
    if (h.line && t > 120) { up = h; break; }
    await page.waitForTimeout(50);
  }
  if (!up) return { fails: [`\`${a}\` never said a line to click through`], log };
  await page.waitForTimeout(500);
  const B = await answerOf(b, vb);
  await page.screenshot({ path: path.join(out, 'shots', 'during-000.png') }).catch(() => {});
  const errB = await click(b, vb);
  if (errB) return { fails: [errB], log };
  log.push(`clicked \`${b}\` (${B.verb}) while "${up.line.slice(0, 50)}" was said${up.posing || up.poses ? ' and the pose played' : ''}${throughLock ? ' (through the line\'s input lock: the click must be held and played after the moment)' : ''}; its answer: "${(B.text || '').slice(0, 60)}"; its stand spot: ${B.stand ? `(${B.stand.x}, ${B.stand.y})` : 'none'}`);
  let said = false, restFor = 0, nearest = Infinity, back = false, k = 1, last = null;
  for (let t = 0; t < 500; t++) {
    const h = await hero();
    last = h;
    if (B.text && h.line && B.text.startsWith(h.line.slice(0, 40))) said = true;
    if (B.stand) {
      const d = Math.hypot(h.x - B.stand.x, h.y - B.stand.y);
      if (d < nearest) nearest = d;
      if (nearest < 200 && d > nearest + 60) back = true;
    }
    if (t % 10 === 0) {
      const f = `during-${String(k++).padStart(3, '0')}.png`;
      await page.screenshot({ path: path.join(out, 'shots', f) }).catch(() => {});
      log.push(`${f}: (${h.x}, ${h.y})${h.posing ? ' [pose]' : ''} | ${h.line.slice(0, 50)}`);
    }
    restFor = h.rest ? restFor + 1 : 0;
    if (restFor > 20 && t > 40) break;
    await page.waitForTimeout(50);
  }
  log.push(`at rest at (${last.x}, ${last.y}); \`${b}\`'s answer ${said ? 'said' : 'never said'}`);
  if (back) fails.push(`the hero set off for \`${b}\` and was walked back (nearest ${Math.round(nearest)} units from its stand spot): the old action's walk took over`);
  if (B.text && !said) fails.push(`\`${b}\`'s answer ("${B.text.slice(0, 40)}") was never said: the click was lost`);
  if (!B.text && B.stand && Math.hypot(last.x - B.stand.x, last.y - B.stand.y) > 40) fails.push(`the hero ended at (${last.x}, ${last.y}), not at \`${b}\`'s stand spot`);
  return { fails: [...new Set(fails)], log };
}

/** --mouse: where a real click on this object lands. Samples its hotspot elements' boxes (a 9x9 grid, nearest the
 *  middle first) and returns the first point whose top element (elementFromPoint: what a click would hit) is one of
 *  the object's own hotspots; else what takes the clicks at its middle. Runs in the page. */
function reachPoint(arg) {
  // [obj, throughLock]: with throughLock the picture's input lock (a lock_input line's click catcher) is looked through
  const [obj, throughLock] = Array.isArray(arg) ? arg : [arg, false];
  const elementFromPoint = (x, y) => throughLock
    ? document.elementsFromPoint(x, y).find((el) => !el.closest('[data-input-locked]')) || null
    : document.elementFromPoint(x, y);
  const els = [...document.querySelectorAll('[data-object-hotspot]')].filter((el) => el.dataset.objectId === obj);
  if (!els.length) return { none: true };
  const owner = (el) => { const h = el && el.closest('[data-object-hotspot]'); return h ? h.dataset.objectId : null; };
  const isHero = (el) => !!(el && el.closest('[data-character]'));
  // what a click here would hit if the hero weren't standing on it
  const beneath = (x, y) => document.elementsFromPoint(x, y).find((el) => !isHero(el) && !el.closest('[data-input-locked]')) || null;
  const name = (el) => !el ? 'nothing' : owner(el) ? `\`${owner(el)}\`` : `<${el.tagName.toLowerCase()}${[...el.attributes].filter((a) => a.name.startsWith('data-')).map((a) => ' ' + a.name).join('')}>`;
  let middle = null, underHero = false;
  for (const el of els) {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    if (!middle) middle = name(beneath(cx, cy));
    const pts = [];
    for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) pts.push([r.left + r.width * (i + 0.5) / 9, r.top + r.height * (j + 0.5) / 9]);
    pts.sort((a, b) => Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy));
    for (const [x, y] of pts) {
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
      const top = elementFromPoint(x, y);
      if (owner(top) === obj && !isHero(top)) return { x, y };
      if (isHero(top) && owner(beneath(x, y)) === obj) underHero = true;
    }
  }
  // only the hero is in the way (he stands on it): a player walks aside first; anything else covers it for good
  return { blocked: underHero ? 'hero' : (middle || 'nothing (it has no size on screen)') };
}

async function main(argv) {
  const direct = argv.includes('--engine');   // act through the engine, not the player's click path
  const mouse = !direct && argv.includes('--mouse');   // click with the real mouse where a player would
  // --film 041,043: those steps are filmed (a frame every 0.4 s from the click until the game is at rest, with the
  // hero's set, facing and the line on screen in film.md), so a deed told in a line can be checked as it plays
  const fi = argv.indexOf('--film');
  const film = new Set(fi >= 0 ? String(argv[fi + 1] || '').split(',').map((n) => n.trim().padStart(3, '0')) : []);
  const filmLog = [];
  const ei0 = argv.indexOf('--early-click');
  const ci0 = argv.indexOf('--click-during');
  const { pos, opts, base } = parseArgs(argv.filter((a, i) => a !== '--engine' && a !== '--mouse' && (fi < 0 || (i !== fi && i !== fi + 1)) && (ei0 < 0 || (i !== ei0 && i !== ei0 + 1)) && (ci0 < 0 || (i !== ci0 && i !== ci0 + 1))), USAGE, { settle: 3000 });
  const id = pos[0];
  const out = pos[1] || path.join('playthrough-out', id, 'play');
  const routeFile = pos[2] || defaultFile(id, 'route.json');
  const { title } = adventureInfo(id);
  const route = JSON.parse(fs.readFileSync(routeFile, 'utf8'));
  fs.mkdirSync(path.join(out, 'shots'), { recursive: true });

  const { chromium } = require('playwright');
  const browser = harnessTag(await chromium.launch(), 'play');
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  // a "start" step (first, before any action) says where the route starts: a password's or dev_skip's state, loaded
  // the way a player gets it (?password=, ?devSkip=), or the game's start with the opening skipped (the skip button)
  const startStep = route.find((s) => s.do === 'start');
  const startPoint = startStep ? routeStart(JSON.parse(fs.readFileSync(path.join(adventureInfo(id).dir, 'adventure.json'), 'utf8')), startStep) : null;
  if (startPoint?.error) { console.error(`${id}: the route's start step: ${startPoint.error}`); process.exit(1); }
  const ei = argv.indexOf('--early-click');
  if (ei >= 0) {
    await load(page, base, id, false, 0);
    const r = await earlyClick(page, out, String(argv[ei + 1] || ''));
    const text = [`# ${title}: a click during the opening`, '', ...r.log.map((l) => `- ${l}`), '', r.fails.length ? r.fails.map((f) => `> ERROR: ${f}`).join('\n') : 'OK: the click was held through the opening, then played; the hero drawn once throughout.', ''].join('\n');
    fs.writeFileSync(path.join(out, 'early-click.md'), text);
    console.log(r.fails.length ? r.fails.join('\n') : 'early click: OK');
    await browser.close();
    return { failures: r.fails.length, won: true };
  }
  if (ci0 >= 0) {
    await load(page, base, id, false, opts.settle);
    const r = await clickDuring(page, out, String(argv[ci0 + 1] || ''));
    const text = [`# ${title}: a click during a line`, '', ...r.log.map((l) => `- ${l}`), '', r.fails.length ? r.fails.map((f) => `> ERROR: ${f}`).join('\n') : 'OK: the second click won; the first action never walked the hero back.', ''].join('\n');
    fs.writeFileSync(path.join(out, 'click-during.md'), text);
    console.log(r.fails.length ? r.fails.join('\n') : 'click during a line: OK');
    await browser.close();
    return { failures: r.fails.length, won: true };
  }
  await load(page, base, id, false, opts.settle, startPoint?.query || '');
  if (startPoint?.opening === 'skip') {
    // the player's skip button, as often as the opening offers one (the intro's, then the prologue's)
    for (let i = 0; i < 4; i++) {
      const btn = page.locator('[data-skip-prologue], [data-skip-intro]').first();
      if (!(await btn.count())) break;
      await btn.click().catch(() => {});
      await page.waitForTimeout(600);
    }
  }
  // a dev-server hot reload mid-run restarts the game and garbles the rest of the route: count it, say so
  let reloads = 0;
  page.on('load', () => { reloads += 1; });
  // a reached password's banner closes itself after 9 s; one still up after 20 s is stuck (it once stayed the whole game)
  await page.evaluate(() => {
    let last = null, since = 0;
    setInterval(() => {
      const el = document.querySelector('[data-code-reveal]');
      if (el !== last) { last = el; since = Date.now(); }
      else if (el && Date.now() - since > 20000 && !window.__stuckReveal) window.__stuckReveal = el.textContent.trim().slice(0, 80);
    }, 1000);
  });

  const log = [`# ${title} playthrough`, '', `Route: ${path.basename(routeFile)}, ${route.length} steps, ${direct ? 'through the engine (--engine)' : mouse ? 'with the real mouse (--mouse)' : "through the player's clicks"}.`, ''];
  const state = () => page.evaluate(() => {
    const e = window.__engine;
    const d = e.getDialogue();
    return {
      view: e.getCurrentView().id, messages: e.getMessages(), items: e.getInventoryIds(), score: e.getScore(),
      dialogue: d ? { prompt: d.prompt, choices: d.choices.map((c) => c.label) } : null,
      over: e.isGameOver() ? (({ won, title, text }) => ({ result: won ? 'win' : 'lose', title, reason: text }))(e.getGameOverResult()) : null,
    };
  });
  const logOver = (st) => { if (st.over) log.push(`> **GAME OVER (${st.over.result}): ${st.over.title || ''}** ${st.over.reason || ''}`); };
  const opening = await state();
  log.push(`**Start** in \`${opening.view}\`: ${opening.messages.join(' ') || '(no line)'}`, '');
  let n = 0, failures = 0, reached = false;
  const offscreen = [];   // steps on an object a player couldn't click (not on screen): acted through the engine
  // every screenshot is also read for boxes that cover each other (subtitle, password banner, keypad, HUD)
  const shot = async (file) => {
    await page.screenshot({ path: path.join(out, 'shots', file) });
    for (const o of await overlaps(page)) { failures += 1; log.push(`> ROUTE ERROR: ${o} in ${file}`); console.log(`overlap in ${file}: ${o}`); }
    for (const o of (await itemsCover(page)).errors) { failures += 1; log.push(`> ROUTE ERROR: ${o} in ${file}`); console.log(`items cover the room in ${file}: ${o}`); }
  };
  await shot('000-start.png');

  // A close-up (show_closeup) stays up until the player's next click closes it (CloseupOverlay's onClose). The route
  // acts through the engine, not clicks, so once a step's lines have shown and its shot is taken, close it the same
  // way (engine.dismissCloseup + a re-render); otherwise it would cover every later screenshot.
  const closeCloseup = async () => {
    const was = await page.evaluate(() => {
      const e = window.__engine; const img = e.getCloseupImage && e.getCloseupImage();
      if (!img) return null;
      e.dismissCloseup(); window.__bump && window.__bump(); return img;
    });
    if (was) { log.push(`*(closes the close-up ${path.basename(was)})*`, ''); await page.waitForTimeout(200); }
  };
  let lastLogged = opening.messages.slice();   // a line still on screen from the step before isn't logged twice
  const fresh = (ms) => { const o = ms.filter((m) => !lastLogged.includes(m)); lastLogged = ms.slice(); return o; };
  // {"do": "answers", "map": {"prompt prefix": "choice words"}}: from then on, a dialogue whose prompt starts with a
  // prefix is answered with that choice before the next step (a route that answers on purpose without a step each)
  let answers = {};
  const ACTS = new Set(['interact', 'combine', 'examine', 'back']);
  // a walk_away step's last held click plays once the moment is over and takes her out: the route's next step through
  // that same way out is then already taken
  let walkAway = null;
  for (let step of route) {
    n += 1;
    const sid = String(n).padStart(3, '0');
    if (step.do === 'answers') { answers = { ...answers, ...(step.map || {}) }; n -= 1; continue; }
    if (step.do === 'start') { log.push(`*(starts ${startPoint.password ? `from ${startPoint.password.from_dev_skip != null && !startStep.password ? `setting.dev_skip ${startPoint.password.from_dev_skip}` : `the password "${startPoint.password.id}"`}` : 'at the game\'s start, the opening skipped'})*`, ''); n -= 1; continue; }
    // Never act before the player could: the opening (or the step before) may still hold the picture with a line
    // that locks input, have timed lines waiting, or be walking. Wait until the game is at rest before every step
    // (the first one too: an opening's lock_input sequence can start a moment after load).
    await rest(page, log, step.maxWait ?? 45000);
    // A real player can't act while a dialogue is open (it is modal): answer it from the map, else the step is a
    // route error, so a conversation that opened in the wrong room, or was never answered, can't pass unnoticed.
    if (ACTS.has(step.do) || step.do === 'keypad') {
      let open = await state();
      const key = open.dialogue && Object.keys(answers).find((k) => open.dialogue.prompt.toLowerCase().startsWith(k.toLowerCase()));
      if (key) {
        const offered = await page.evaluate(() => { const d = window.__engine.getDialogue(); return d ? d.choices.map((c) => ({ label: c.label, id: c.id })) : []; });
        const pick = pickChoice(offered, { label: answers[key] });
        const picked = pick.error ? null : await page.evaluate((i) => {
          const e = window.__engine; const l = e.getDialogue().choices[i].label;
          e.selectDialogueChoice(i); window.__bump && window.__bump(); return l;
        }, pick.index);
        log.push(`*(answers "${open.dialogue.prompt}" with ${picked ? `"${picked}"` : `nothing: ${pick.error}`})*`, '');
        if (!picked) failures += 1;
        await page.waitForTimeout(900);
        open = await state();
      }
      if (open.dialogue) {
        failures += 1;
        log.push(`**${sid}. ${step.do}${step.obj ? ` ${step.obj}` : ''}** (in \`${open.view}\`)`,
          `> ROUTE ERROR: step ${sid}: dialogue "${open.dialogue.prompt}" is open in ${open.view}; answer it first (a "choose" step, or an "answers" map)`, '');
        continue;
      }
    }
    if (step.do === 'note') { log.push('', `## ${step.text}`, ''); continue; }
    if (walkAway && step.do === 'interact') {
      const wa = walkAway; walkAway = null;
      const at = await page.evaluate(() => window.__engine.getCurrentView().id);
      if (step.obj === wa.exit && at !== wa.room) { log.push(`**${sid}. ${step.verb} ${step.obj}**: already taken (the walk-away's held click played once the moment was over; in \`${at}\`)`, ''); continue; }
    }
    if (step.do === 'reach') { // a route that proves a part of the game ends here (README → route.json)
      const at = await page.evaluate(() => window.__engine.currentViewId);
      if (step.view && at !== step.view) { failures += 1; log.push(`> ROUTE ERROR: the route is in ${at}, not ${step.view}`, ''); }
      else reached = true;
      break;
    }
    if (step.do === 'waitcycle') {
      try {
        await page.waitForFunction(([c, ph]) => window.__engine.getCyclePhase(c) === ph, [step.cycle, step.phase], { timeout: step.timeout ?? 20000, polling: 100 });
      } catch {
        failures += 1; log.push(`> ROUTE ERROR: the ${step.cycle} never reached ${step.phase}`, ''); continue;
      }
      await page.waitForTimeout(400);
      log.push(`*(waits until the ${step.cycle} is ${step.phase})*`, '');
      continue;
    }
    if (step.do === 'wait') {
      await page.waitForTimeout(step.ms ?? 3000);
      const st = await state();
      log.push(`**${sid}. waits ${((step.ms ?? 3000) / 1000).toFixed(1)} s${step.text ? `: ${step.text}` : ''}** (in \`${st.view}\`)`);
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      logOver(st);
      log.push('');
      if (step.shot !== false) await shot(`${sid}.png`);
      if (st.over && st.over.result !== 'win') { log.push('Stopped: the route died.'); break; }
      await closeCloseup();
      continue;
    }
    if (step.do === 'closewidget') {
      // a widget that opens after a line (Look on a locked door) may still be on its way: wait for it
      const open = await page.waitForFunction(() => !!window.__engine.getActiveWidget(), null, { timeout: step.within ?? 5000, polling: 100 })
        .then(() => true, () => false);
      let how = 'nothing was open';
      if (open) {
        if (step.shot !== false) await shot(`${sid}a-widget.png`);
        const btn = page.locator('[data-keypad-close]').first();
        if (await btn.count()) { await btn.click(); how = 'Step away'; } else { await page.keyboard.press('Escape'); how = 'Escape'; }
        await page.waitForTimeout(300);
        if (await page.evaluate(() => !!window.__engine.getActiveWidget())) { failures += 1; how += ' (ROUTE ERROR: it stayed open)'; }
      }
      await page.waitForTimeout(step.wait ?? 600);
      const st = await state();
      log.push(`**${sid}. closes the puzzle widget: ${how}** (in \`${st.view}\`)`);
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      log.push('');
      if (step.shot !== false) await shot(`${sid}.png`);
      continue;
    }
    if (step.do === 'rhythm') {
      // the widget claps on the beat; a route can't clap in time, so it is shown and then solved through the engine
      const open = await page.waitForFunction(() => !!window.__engine.getRhythmSetup(), null, { timeout: step.within ?? 5000, polling: 100 })
        .then(() => true, () => false);
      if (open) {
        await page.waitForTimeout(800);
        if (step.shot !== false) await shot(`${sid}a-rhythm.png`);
        await page.evaluate(() => { window.__engine.finishRhythm(true); window.__bump && window.__bump(); });
      } else failures += 1;
      await page.waitForTimeout(step.wait ?? 1200);
      const st = await state();
      log.push(`**${sid}. plays the rhythm widget right** (in \`${st.view}\`; solved through the engine: the route doesn't clap)`);
      if (!open) log.push('> ROUTE ERROR: no rhythm widget opened');
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      logOver(st);
      log.push('');
      if (step.shot !== false) await shot(`${sid}.png`);
      continue;
    }
    if (step.do === 'keypad') {
      const pressed = [];
      let err = null;
      for (const k of step.keys) {
        const btn = page.locator(`[data-key="${k}"]`).first();
        if (!(await btn.count())) { err = `no keypad button "${k}" on screen`; break; }
        await btn.click();
        pressed.push(k);
        await page.waitForTimeout(350);
      }
      if (step.shotBefore !== false && !err) await shot(`${sid}a-keypad.png`);
      let walkNote = null;
      if (step.walk_away && !err && !direct) {
        // an impatient player: the way out clicked every `every` ms from the solve until the moment's last line
        const wa = step.walk_away;
        const room = await page.evaluate(() => window.__engine.getCurrentView().id);
        // what the game shows, read every 100 ms (a skipped line is up for less than a click's 1.5 s); the way out
        // clicked every `every` ms
        const samples = [];
        // the clicks go round the way out, a click on no thing (open floor or water) and one on the hero (round 17:
        // "Water, and the light moving in it." was said six times over the climax); `also: []` clicks only the exit
        // since round 18 also 'hero': the real mouse on the hero's own click box (her object, `ida`), the click a
        // player makes; a held one was answered after the moment, over its last line
        // since round 19 also 'thing': the real mouse on a visible thing that is no way out and not the hero (the stern
        // hull), whose Look was held through the climax and said after it with a line gone stale
        const targets = ['exit', ...(wa.also ?? WALK_AWAY_ALSO)];
        const lockedLines = new Set();
        (function collect(x) {
          if (Array.isArray(x)) { x.forEach(collect); return; }
          if (x && typeof x === 'object') { if (x.lock_input === true && typeof x.text === 'string') lockedLines.add(x.text); Object.values(x).forEach(collect); }
        })(JSON.parse(fs.readFileSync(path.join(adventureInfo(id).dir, 'adventure.json'), 'utf8')));
        let clicks = 0, lastClick = 0;
        const clicked = {};
        for (let t0 = Date.now(); Date.now() - t0 < (wa.max ?? 120000);) {
          const now = Date.now();
          const doClick = now - lastClick >= (wa.every ?? 1500);
          const what = doClick ? targets[clicks % targets.length] : null;
          if (doClick) { lastClick = now; clicks += 1; clicked[what] = (clicked[what] ?? 0) + 1; }
          if (what === 'hero') {
            const box = await page.evaluate(() => {
              const el = document.querySelector('[data-character-box]') || document.querySelector('[data-character]');
              const r = el && el.getBoundingClientRect();
              return r && r.width > 2 ? { x: r.x + r.width / 2, y: r.y + r.height * 0.4 } : null;
            });
            if (box) await page.mouse.click(box.x, box.y); else clicked.hero_missed = (clicked.hero_missed ?? 0) + 1;
          }
          if (what === 'thing') {
            const ids = await page.evaluate(() => {
              const e = window.__engine; const hero = e.getCharacterPlacement()?.object_id;
              return e.getVisibleObjects().filter((o) => o.id !== hero && !e.isExit(o.id) && o.position && o.size).map((o) => o.id);
            });
            let hit = null;
            for (const o of ids) { const pt = await page.evaluate(reachPoint, o); if (pt.x !== undefined) { hit = { o, pt }; break; } }
            if (hit) { await page.mouse.click(hit.pt.x, hit.pt.y); clicked.things = [...new Set([...(clicked.things ?? []), hit.o])]; }
            else clicked.thing_missed = (clicked.thing_missed ?? 0) + 1;
          }
          samples.push(await page.evaluate(([exit, what]) => {
            const e = window.__engine;
            if (what === 'exit' && e.getVisibleObjects().some((o) => o.id === exit)) window.__playerClick(exit, 'move');
            else if (what === 'self') {
              const pl = e.getCharacterPlacement();
              if (pl) window.__playerEmptyClick(pl.x, pl.y - 30);
            } else if (what === 'empty') {
              // a point on no thing and off the hero: the first on a coarse grid, top rows first (water, sky, wall)
              const boxes = e.getVisibleObjects().map((o) => o.position && o.size ? [o.position.x, o.position.y, o.size.width, o.size.height] : null).filter(Boolean);
              const pl = e.getCharacterPlacement();
              for (let y = 40; y < 700; y += 40) {
                const x = [120, 480, 840].find((px) => !boxes.some(([bx, by, bw, bh]) => px >= bx && px <= bx + bw && y >= by && y <= by + bh)
                  && !(pl && Math.abs(px - pl.x) < 80 && y > pl.y - 220 && y < pl.y + 20));
                if (x !== undefined) { window.__playerEmptyClick(x, y); break; }
              }
            }
            if (what) window.__bump && window.__bump();
            return { view: e.getCurrentView().id, locked: !!e.isLockedMoment(), lines: e.getMessages() };
          }, [wa.exit, what]));
          const v = walkAwayVerdict(samples, room, wa.until, lockedLines);
          if (v.ok || (v.error && !/never/.test(v.error))) break;
          await page.waitForTimeout(100);
        }
        let v = walkAwayVerdict(samples, room, wa.until, lockedLines);
        if (v.ok) {
          // round 18: no click made during the moment may be answered after it (a held click on the hero said her
          // own Look over "Teo, I'm coming up."): read the next 3 s with no more clicks
          const endLines = samples[samples.length - 1].lines || [];
          const after = [];
          for (let k = 0; k < 30; k++) {
            await page.waitForTimeout(100);
            after.push(await page.evaluate(() => ({ view: window.__engine.getCurrentView().id, lines: window.__engine.getMessages() })));
          }
          const late = strayAfterMoment(after, room, lockedLines, endLines);
          if (late) v = late;
        }
        walkNote = v.ok ? `*(walk-away: ${clicks} clicks every ${((wa.every ?? 1500) / 1000).toFixed(1)} s (${Object.entries(clicked).map(([k, n]) => `${k === 'exit' ? `the way out \`${wa.exit}\`` : k === 'empty' ? 'no thing' : k === 'hero' ? 'the hero (real mouse)' : k === 'hero_missed' ? 'the hero not found' : k === 'thing' ? 'a thing (real mouse)' : k === 'things' ? 'on' : k === 'thing_missed' ? 'no thing found' : 'the hero'} ${Array.isArray(n) ? n.map((x) => `\`${x}\``).join(', ') : n}`).join(', ')}), from the solve to "${wa.until}": every click held in ${room}, none answered)*`
          : `> ROUTE ERROR: walk-away: ${v.error}`;
        if (!v.ok) {
          failures += 1;
          // what the game showed (each change), so the gap can be found: the room, whether the moment held, the line
          walkNote += '\n' + samples.filter((x, k) => k === 0 || JSON.stringify(x) !== JSON.stringify(samples[k - 1]))
            .map((x) => `>   ${x.view}${x.locked ? ' (held)' : ''} | ${(x.lines[0] || '').slice(0, 70)}`).join('\n');
        }
        console.log(`walk-away: ${v.ok ? `OK (${clicks} clicks held)` : v.error}`);
        walkAway = { exit: wa.exit, room };
      }
      await page.waitForTimeout(step.wait ?? 1500);
      // a solve can start a staged moment (the Marguerite's climax): wait for it like any step, collecting its lines
      const kHeard = [];
      await rest(page, log, step.maxWait ?? 45000, () => page.evaluate(() => window.__engine.getMessages())
        .then((ms) => { for (const m of ms) if (!kHeard.includes(m)) kHeard.push(m); }));
      const st = await state();
      st.messages = [...new Set([...kHeard, ...st.messages])];
      const fb = await page.evaluate(() => { const el = document.querySelector('[data-keypad-look]'); return el ? el.innerText.replace(/\s+/g, ' ').trim() : null; });
      log.push(`**${sid}. presses the keypad: ${pressed.join(', ')}** (in \`${st.view}\`)`);
      if (walkNote) log.push(walkNote);
      if (err) { failures += 1; log.push(`> ROUTE ERROR: ${err}`); }
      log.push(fb ? `> *Keypad still open, it reads:* ${fb}` : '> *Keypad closed.*');
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      logOver(st);
      log.push('');
      if (step.shot !== false) await shot(`${sid}.png`);
      continue;
    }
    if (step.do === 'choose') {
      // a returning conversation (show_dialogue.return) comes back once the last answer's lines are said and the game
      // is at rest: wait for it, as a player does (capped like a step's rest)
      for (let t0 = Date.now(); Date.now() - t0 < (step.maxWait ?? 60000);) {
        const w = await page.evaluate(() => { const e = window.__engine; return { open: !!e.getDialogue(), ret: !!(e.hasDialogueReturn && e.hasDialogueReturn()) }; });
        if (w.open || !w.ret) break;
        await page.waitForTimeout(100);
      }
      const offered = await page.evaluate(() => { const d = window.__engine.getDialogue(); return d ? [...d.choices.map((c) => ({ label: c.label, id: c.id })), ...(d.leave ? [{ label: d.leave }] : [])] : null; });   // + a returning conversation's way out
      const pick = offered ? pickChoice(offered, { label: step.label, id: step.id }) : null;
      if (pick && pick.error) console.error(`step ${sid}: ${pick.error}`);
      step = { ...step, index: pick ? (pick.error ? -1 : pick.index) : undefined, pickError: pick && pick.error };
    }
    // --film: frames from the click until the step is at rest
    let filming = null, filmDone = false;
    if (film.has(sid)) {
      filming = (async () => {
        for (let k = 0; k < 60 && !filmDone; k++) {
          const f = `${sid}-film-${String(k).padStart(2, '0')}.png`;
          await page.screenshot({ path: path.join(out, 'shots', f) }).catch(() => {});
          const at = await page.evaluate(() => { const e = window.__engine; const p = e.getCharacterPlacement() || {};
            // a pose object standing in for the hero (or a creature) is named: the hero's own set reads "idle" under it
            const posing = typeof e.getPosingObjects === 'function' ? e.getPosingObjects() : [];
            return { set: p.sprite_set || '-', facing: p.facing || '-', frame: p.frame, x: Math.round(p.x || 0), y: Math.round(p.y || 0), line: (e.getMessages()[0] || '').slice(0, 60), posing }; }).catch(() => ({}));
          const shown = at.posing && at.posing.length ? `pose ${at.posing.join('+')}` : `${at.set}${at.frame !== undefined ? `#${at.frame}` : ''}`;
          filmLog.push(`${f}: ${shown} facing ${at.facing} at (${at.x}, ${at.y}) | ${at.line}`);
          await page.waitForTimeout(400);
        }
      })();
    }
    // what was still playing before the step acted (leftMidMoment: a room left mid-moment)
    const before = await page.evaluate(() => { const e = window.__engine; return { view: e.getCurrentView().id,
      locked: !!(e.isLockedMoment && e.isLockedMoment()), chain: !!(e.isChainBusy && e.isChainBusy()) }; });
    // --mouse: an interact step is a real click where a player would click (see reachPoint); a covered hotspot fails
    let mouseResult = null;
    const mouseNotes = [];   // logged under the step's heading
    if (mouse && step.do === 'interact') {
      const at = await page.evaluate(reachPoint, step.obj);
      if (at.blocked === 'hero') {
        // he stands over it (where the last step left him): a player clicks the floor beside it first
        mouseNotes.push(`> ROUTE WARNING: a real click can't reach \`${step.obj}\` while the hero stands over it (a player has to walk aside first; acted on by id)`);
      } else if (at.blocked) {
        failures += 1;
        mouseNotes.push(`> ROUTE ERROR: a real click can't reach \`${step.obj}\`: ${at.blocked} takes the clicks on it (acted on by id)`);
      } else if (at.x !== undefined && !step.item) {
        // turn the cursor to the step's verb with right-clicks, as a player does (the verb chip reads it)
        const want = step.verb === 'auto' ? '' : step.verb.charAt(0).toUpperCase() + step.verb.slice(1);
        const label = () => page.evaluate(() => (document.querySelector('[data-verb-label]')?.textContent || '').trim());
        await page.mouse.move(at.x, at.y);
        for (let k = 0; k < 6 && (await label()) !== want; k++) { await page.mouse.click(at.x, at.y, { button: 'right' }); await page.waitForTimeout(80); }
        if ((await label()) === want) {
          const locked = await page.evaluate(() => !!(window.__inputLocked && window.__inputLocked()));
          if (!locked) {
            await page.mouse.click(at.x, at.y);
            mouseResult = await page.evaluate(() => { window.__bump && window.__bump(); return { ok: true, said: window.__engine.getMessages() }; });
          }
        } else mouseNotes.push(`> ROUTE WARNING: the cursor never turned to ${step.verb} (acted on by id)`);
      }
    }
    const result = mouseResult || await page.evaluate(([s, direct]) => {
      const e = window.__engine;
      // the player's click path (AdventurePlayer's __playerClick …), unless --engine or an older player without it
      const click = !direct && typeof window.__playerClick === 'function';
      if (!click) e.dismissMessages();
      let r;
      try {
        if (s.do === 'interact') {
          if (!click) r = e.interact(s.obj, s.verb, s.item);
          else if (!e.getVisibleObjects().some((o) => o.id === s.obj)) {
            // a player couldn't click it (a timed event took it away while the route waited for its lines): say so,
            // and act through the engine so the rest of the route still plays
            e.dismissMessages();
            r = e.interact(s.obj, s.verb, s.item);
            window.__bump && window.__bump();
            return { ok: true, offscreen: `${s.obj} is not on screen in ${e.getCurrentView().id}: a player couldn't click it (acted through the engine)`, said: e.getMessages() };
          } else if (!window.__playerClick(s.obj, s.item ? 'use_item' : s.verb, s.item)) return { error: `the click on ${s.obj} was refused (he is mid-crossing)` };
        } else if (s.do === 'combine') {
          const held = e.getInventoryIds();
          const missing = [s.a, s.b].filter((i) => !held.includes(i));
          if (missing.length) return { error: `combine ${s.a} + ${s.b}: not held: ${missing.join(', ')}` };
          r = click && window.__playerCombine ? window.__playerCombine(s.a, s.b) : e.combineItems(s.a, s.b);
          if (r && r.success === false) return { error: `${s.a} and ${s.b} don't combine: ${(r.messages || []).join(' ')}`, said: e.getMessages() };
        }
        else if (s.do === 'examine') { if (click) window.__playerExamine(s.item); else r = e.examineItem(s.item, s.verb || 'look'); }
        else if (s.do === 'walk') {
          if (click && window.__playerWalk) { if (!window.__playerWalk(s.to[0], s.to[1])) return { error: 'the walk was refused (he is mid-crossing or can\'t walk here)' }; }
          else e.setCharacterPosition({ x: s.to[0], y: s.to[1] });
          r = {};
        }
        else if (s.do === 'back') { if (!e.canGoBack()) return { error: 'no back button here' }; if (click) window.__playerBack(); else e.navigateBack(); r = {}; }
        else if (s.do === 'choose') {
          const d = e.getDialogue();
          if (!d) return { error: 'no dialogue open' };
          if (s.index == null || s.index < 0) return { error: s.pickError || `choice not found: "${s.label ?? s.id}"` };
          if (click) window.__playerChoose(s.index); else e.selectDialogueChoice(s.index);
          r = {};
        } else return { error: `unknown step "do": ${JSON.stringify(s.do)}` };
      } catch (err) { return { error: String(err) }; }
      window.__bump && window.__bump();
      return { ok: true, handled: r && r.handled, said: e.getMessages() };
    }, [step, direct]);
    // the step's own wait, then (below) as long as a player would have to: every line said meanwhile is collected
    const heard = [];
    const listen = () => page.evaluate(() => {
      const e = window.__engine;
      return { locked: !!(window.__inputLocked && window.__inputLocked()), queued: e.getQueuedLines ? e.getQueuedLines().length : 0, lines: e.getMessages() };
    }).then((b) => { for (const m of b.lines) if (!heard.includes(m)) heard.push(m); return b; });
    for (let t0 = Date.now(); Date.now() - t0 < (step.wait ?? 300);) { await listen(); await page.waitForTimeout(100); }
    // Wait like a player, until the game has come to rest (no fixed sleep): delays, sequence beats and poses have run,
    // no lock_input line holds the picture and no timed line waits its turn. Every line said meanwhile is collected
    // for the log. (Capped, so a stuck lock or a looping delay is a slow step, not a hung run.)
    // its note goes under this step's heading, pushed below (round 20 of the Marguerite: written straight to the log it
    // landed above the heading, under the step before, and read as that step's busy room)
    const restNote = [];
    await rest(page, restNote, step.maxWait ?? 45000, listen);
    if (filming) { filmDone = true; await filming; }
    const st = await state();
    st.heard = heard;
    const what = step.do === 'interact' ? `${step.verb}${step.item ? ` ${step.item} on` : ''} ${step.obj}`
      : step.do === 'combine' ? `combine ${step.a} + ${step.b}` : step.do === 'examine' ? `look at ${step.item}`
      : step.do === 'back' ? 'back to the room' : step.do === 'choose' ? `choose "${step.label}"` : String(step.do);
    log.push(`**${sid}. ${what}** (in \`${st.view}\`)`);
    log.push(...mouseNotes);
    log.push(...restNote);
    if (result.error) { failures += 1; log.push(`> ROUTE ERROR: ${result.error}`); }
    if (result.offscreen) { offscreen.push(`${sid} ${step.obj}`); log.push(`> ROUTE WARNING: ${result.offscreen}`); }
    const left = leftMidMoment(before, { view: st.view });
    if (left && left.error) { failures += 1; log.push(`> ROUTE ERROR: ${left.error}`); }
    else if (left && left.warning) log.push(`> ROUTE WARNING: ${left.warning}`);
    // One hero at a time: the character drawn while one of his poses shows, or two poses at once, is a double hero
    const heroes = await page.evaluate(() => {
      const e = window.__engine;
      const poses = e.getHeroPosesShown ? e.getHeroPosesShown() : [];
      // the character counts when the game draws him: not hiding, and his element is on screen and not faded out
      let el = document.querySelector('[data-character]'), seen = !!el && !e.isHiding() && el.getBoundingClientRect().width > 0;
      for (let n = el; seen && n && n !== document.body; n = n.parentElement) { const cs = getComputedStyle(n); if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0) seen = false; }
      return { poses: poses.filter((id) => e.getVisibleObjects().some((o) => o.id === id)), drawn: seen };
    });
    if (heroes.poses.length + (heroes.drawn ? 1 : 0) > 1) {
      failures += 1;
      log.push(`> ROUTE ERROR: two heroes on screen (${heroes.drawn ? 'the character, ' : ''}${heroes.poses.join(', ')})`);
    }
    lastLogged = [];
    for (const m of fresh([...new Set([...(result.said || []), ...st.heard, ...st.messages])])) log.push(`> ${m}`);
    lastLogged = st.messages.slice();
    if (st.dialogue) log.push(`> *Dialogue:* ${st.dialogue.prompt}`, ...st.dialogue.choices.map((c) => `>   - ${c}`));
    logOver(st);
    log.push('');
    if (step.shot !== false) await shot(`${sid}.png`);
    if (st.over && st.over.result !== 'win') { log.push('Stopped: the route died.'); break; }
    await closeCloseup();
  }
  const end = await state();
  const stuck = await page.evaluate(() => window.__stuckReveal || null);
  if (stuck) { failures += 1; log.push('', `> ERROR: a password banner stayed on screen over 20 s ("${stuck}")`); console.log(`stuck password banner: ${stuck}`); }
  log.push('', `**End:** view \`${end.view}\`, score ${end.score}, ${end.over ? `game over (${end.over.result})` : 'still playing'}.`);
  log.push(`Route errors: ${failures}. Page errors: ${errors.length ? errors.join(' | ') : 'none'}.`);
  if (offscreen.length) log.push(`Steps on an object not on screen (a player couldn't click it; acted through the engine): ${offscreen.join(', ')}.`);
  if (reloads) log.push(`The page reloaded ${reloads} time(s) during the run (a dev-server hot reload after a file changed?): the game restarted, so the steps after it are not a real playthrough. Run it again.`);
  fs.writeFileSync(path.join(out, 'log.md'), log.join('\n') + '\n');
  if (filmLog.length) fs.writeFileSync(path.join(out, 'film.md'), filmLog.join('\n') + '\n');
  console.log(`${id}: steps ${n}, route errors ${failures}, page errors ${errors.length}, end ${end.over ? end.over.result : end.view}`
    + (offscreen.length ? `, ${offscreen.length} step(s) on an object not on screen (${offscreen.join(', ')}): see the log` : '')
    + (reloads ? `, PAGE RELOADED ${reloads}x mid-run (hot reload?): run it again` : ''));
  await browser.close();
  return { failures: failures + reloads, pageErrors: errors.length, reloads, won: reached || !!(end.over && end.over.result === 'win') };
}

module.exports = { main, pickChoice, routeStart, leftMidMoment, walkAwayVerdict, strayAfterMoment, WALK_AWAY_ALSO };
if (require.main === module) {
  main(process.argv.slice(2)).then((r) => { process.exitCode = r.failures || !r.won ? 1 : 0; })
    .catch((e) => { console.error(e); process.exit(1); });
}
