#!/usr/bin/env node
/**
 * Soft-lock search: exhaustively explores an adventure with the REAL AdventureEngine
 * and reports every reachable state from which the goal can no longer be reached.
 *
 * Usage:
 *   node tools/softlock-search.mjs adventures/halfmoon-ledge/adventure.json --goal win
 *   node tools/softlock-search.mjs adventures/tilly-and-the-attic-door/adventure.json --goal "state:toy_chest!=locked"
 *
 * Options:
 *   --views <prefix>   Only explore views whose id starts with this (default: all)
 *   --exclude <prefix> Leave out views whose id starts with this (a part of the game proved on its own)
 *   --goal <expr>      win | state:<obj>=<v> | state:<obj>!=<v> | flag:<f>=<v> | item:<id> | view:<prefix>
 *                      (win = any winning game_over effect or matching win_conditions entry: the usual goal)
 *   --max <n>          State cap (default 2,000,000)
 *   --verbose          Print the cone-of-influence variables
 *   --all-deaths       Search every death too: an interaction or event that can end the game counts as relevant, so
 *                      what gates it (a "warned" flag the first careless try sets) joins the state. By default a death
 *                      whose moves change nothing the goal needs is outside the search (the proof's answers don't need
 *                      it), so "deaths reachable" lists only the deaths on the way, and a line says how many groups
 *                      that can end the game were left out. More states; soft-lock and win answers are the same.
 *   --ignore-meters    Meters never cost or run out (sound when running out only ever ends in a death that a checkpoint
 *                      recovers from: then breath can't soft-lock, and leaving it out keeps the state space small);
 *                      they hold their starting values, so a meter_above gate passes as it would with a full meter
 *   --then '<json>'    Run these effects (a JSON array) after the start (the game's, a --from-dev-skip shortcut's or a
 *                      --from-password state) to set up a later start, e.g. a zone's checkpoint (search a maze zone by
 *                      zone when one-way doors separate them). With --milestones: after every segment's start.
 *   --from-dev-skip    Start from the state setting.dev_skip sets up (e.g. the top of the vent maze) instead of the
 *                      adventure's start: search one section on its own
 *   --dev-skip N       With --from-dev-skip, when setting.dev_skip is a list: which shortcut (default 0, the first)
 *   --from-password <id> Start from the state setting.passwords entry <id> sets up, built as the player gets it
 *                      (AdventureEngine.startFromPassword: a fresh game past its opening, then the password's effects):
 *                      prove a code's state reaches the goal. --then works with it too.
 *   --no-layers        Don't search layer by layer (see "Memory" below; same result, more memory)
 *   --progress <n>     Report progress on stderr every n expanded states (default 1,000,000)
 *   --goal skip:N      The state setting.dev_skip N sets up: its flags, object states and items, in its view (the goal
 *                      of one milestone segment; facts no effect in the game can ever set are left out, with a note).
 *                      An item fact also holds while the player has what the item turns into (a combination's
 *                      result, or an item an effect list adds where it removes this one: the fixed radio for the
 *                      broken one, the stamp book it was traded for) or has spent it (a flag set where it is
 *                      removed, as a bribe sets "bribed"): the order a player makes things in is not a milestone
 *   --milestones       Prove the game in milestones with one command: the setting.dev_skip shortcuts in order (see
 *                      --order), each segment searched from one shortcut to the state of the next (goal skip:N), the
 *                      last one to --goal (default win). Every segment is its own child process with this one's heap
 *                      (node --max-old-space-size=…) and the other options (--views, --exclude, --max, --ignore-meters,
 *                      --no-layers, --no-fold, --no-fold-warn, --no-inline, --no-retire, --no-por, --check-por, --then). Prints one table; exits 1 if any
 *                      segment soft-locks or can't reach its goal.
 *   --order <list>     With --milestones: the shortcuts in play order, e.g. "start,2,1,0" ("start" is the adventure's
 *                      start; a shortcut with no effects is the start too). Default: ordered by progress (a shortcut
 *                      whose state already holds more of the others' facts comes later), with the start first.
 *   --jobs <n>         With --milestones: search n segments at once (default 1; each takes its own memory)
 *   --hint-trail [file] Replay the shortest win in a fresh engine and print, for each step, the view, the hint the
 *                      engine shows at that moment (AdventureEngine.getHint: last match wins) and the action taken; warn
 *                      where the hint names none of the things the route does next in that view ("off-route"), or
 *                      keeps pointing at work just done although the step changed the state ("stale"). Markdown, to the
 *                      file if one is given. With --milestones: one trail per segment.
 *                      In a voiced game it also lists the lines said on the route that have no voice ("Unvoiced lines on
 *                      the route"; the validator warns on them for metadata.audience "young").
 *   --summary-json <f> Also write the result as JSON (used by --milestones; with --hint-trail: routeUnvoiced; with
 *                      --milestones: every segment's, for a later --compare)
 *   --no-fold          Keep first-time flags in the state (see "Exact reductions" below)
 *   --no-fold-warn     Fold first-time flags by the older rules only, not "warn, then kill" hazards whose death is staged
 *                      (a pose or traverse ending in the card), sits in a player action, or whose move also sets a flag
 *                      an unconditional answer of the same object sets (a cross-check; see "Exact reductions" below)
 *   --no-inline        Keep open dialogues and keypads as states (see "Exact reductions" below)
 *   --no-retire        Keep retired variables in the state (see "Exact reductions" below)
 *   --no-por           Run every move from every state (see "Partial-order reduction" below)
 *   --check-por        Run the moves the reduction would skip too, and stop if one lands anywhere but where its commuting
 *                      sibling said (a self-test of the reduction: slower than --no-por)
 *   --keep-event-bits  Keep both of every event's bits (fired, trigger held) in the state, read or not (see "Events"
 *                      below; the same answers, more states: a cross-check)
 *
 * A proof bigger than one run (see the agent guide, "A proof bigger than one run"):
 *   --cache <file>     With --milestones: skip a segment whose logic fingerprint, start and goal match a past
 *                      exhaustive, soft-lock-free pass recorded in <file> ("cached (proved <date>)"), and record every
 *                      segment that passes now, each as soon as it finishes (an atomic rewrite of <file>), so a run
 *                      killed part way keeps the segments it finished. The fingerprint is the adventure reduced to
 *                      what the search reads (tools/softlock-fingerprint.mjs: conditions, state effects, items,
 *                      combinations, exits, events, dialogue choices; not words, voices, names, sounds, positions,
 *                      hotspot boxes, walk_to, floors (kept in a game with floor zones), sprites, art, hints, look-only
 *                      objects or interactions whose effects are all presentation), plus every engine source file the
 *                      search bundles (minified), this tool's own source (minified: a comment re-proves nothing),
 *                      the segment's two setting.dev_skip entries and the options that change what is proved (--views,
 *                      --exclude, --ignore-meters, --fair-keypads, --clue; with --fair-keypads the words count too: the
 *                      clue guess reads them). A miss says which part changed. An entry recorded under the previous
 *                      fingerprint by the previous tool (LEGACY_TOOLS) still counts. Not used with --hint-trail (the
 *                      trail needs the run).
 *   --cache-status     With --milestones --cache: fingerprint each segment only (no search) and print "proven (date)" or
 *                      "STALE (what changed)" per segment and a one-line "proof status: N of M segments proven" (exit 0;
 *                      --summary-json gets { status: [...] }). This is the gate for running a proof at all: art, words,
 *                      voices, positions and staging keep every segment proven; only a stale segment needs a run.
 *                      Editing what this tool or the engine runs makes every segment stale.
 *   --time-budget <s>  Stop a search cleanly <s> seconds after the tool starts (per segment with --milestones): the
 *                      report is a lower bound like a capped run's ("OUT OF TIME"), and --summary-json gets the stats
 *                      (states, expanded, frontier, layers, states per second). --milestones exits 3 when a segment ran
 *                      out of time and none failed. Resuming where it stopped is not supported (--resume says so): run
 *                      the segment again with a bigger budget, or split it with a shortcut in between (--emit-skip).
 *   --profile          After the search, the ~10 state variables with the most distinct values among the stored states
 *                      (and the pairs that multiply most, from a sample); into --summary-json too.
 *   --compare <f>      With --profile: compare against an older --summary-json (one search's, or --milestones's, segment
 *                      by segment): which variables grew. Run it before raising --max.
 *   --emit-skip <label> With a state goal (flag:, state:, item:, view:, skip:): print a setting.dev_skip entry that sets
 *                      every tracked variable holding the same value in every reachable state where the goal is first
 *                      met; the ones that differ between routes, retired, folded or outside the search are listed as
 *                      left out.
 *   --emit-route <f>   Write the shortest route to the goal as tools/playthrough route.json steps (play.cjs plays it).
 *
 * Soundness: only variables in the goal's "cone of influence" are tracked — flags,
 * object states, item possession and object visibility that (transitively) gate an
 * interaction which writes a cone variable or changes the view. Everything else
 * (lore flags, flavour text, optional side-quests that never feed the goal) cannot
 * change whether the goal is reachable, so it is dropped from the state and those
 * actions are skipped. Deaths (game_over) are terminal and reported separately;
 * they are not soft-locks.
 *
 * Events (adventure.events) run after every move, as in the game. Whether each has fired (one_shot) and whether its
 * trigger held after the last move are part of the state, and an event that changes what counts or ends the game (an
 * alarm) makes what its trigger reads count too. (Before Dec 5 2026 every engine the search made shared one record of
 * fired events, so a one_shot event fired in the first branch that reached it and never in any other.) Only the bit the
 * engine reads is kept: "fired" for a one_shot event (its "held" bit always equals it), "held" for a repeatable one (its
 * "fired" bit is never read). Exact: states that differ only in a bit nothing reads behave the same move for move;
 * --keep-event-bits keeps both to cross-check (tools/test/softlock-search-events.test.mjs).
 *
 * Puzzle widgets (open_widget): while one is open the search tries the correct code, one
 * wrong code, and closing it. The search knows every solution, so it can't tell whether a
 * code is *discoverable* by the player; it only proves no state is mechanically unwinnable.
 * Attempt counters are not tracked (on_max_fail never locks a widget).
 *
 * Exact reductions (on by default; --no-fold, --no-inline, --no-retire switch them off): a day-loop game lets the player put
 * every step off, so the plain state space multiplies every warning heard or not, and every conversation in progress,
 * by everything else. Two reductions keep the answers exact and drop those factors:
 *  - Folded first-time flags: a flag only ever set to one value and only ever read as "not yet" by the thing that
 *    sets it (a warning: "I start to crawl in, then stop."; a first line; a choice offered until taken) changes
 *    nothing but whether that one click warns. The search starts with it set (as if already said) and leaves it out of
 *    the state. From any state the unwarned twin reaches the goal exactly when the warned one does, so soft-locks,
 *    deaths and whether the goal can be reached are unchanged; the route is replayed to put the warning clicks back.
 *    A first line said on the way counts too (a door that says "...The Choir." the first time and "the humming
 *    corridor" after): a conditional anywhere whose then only sets the flag and whose else does nothing that counts.
 *    And a hazard, "warn, then kill" (the first careless try warns and sets the flag, the second plays the death and
 *    the lose card): the warning is a stutter, so a state wins with it heard iff it wins without it, and the death stays
 *    an edge, reachable and reported (the comment at "warn, then kill" below; --no-fold-warn leaves these to the
 *    older rules). A one-shot reaction beside the line (play_animation: a nod, a glare) doesn't count either when its
 *    object is certainly shown already (the one clicked, or one the interaction's `when` asks to be visible): the engine
 *    only shows the object and plays its frames. Reads in hints and lighting_variants don't count (they change only what is shown). Flags no relevant condition
 *    reads at all (written, never read: flavour) never enter the state in the first place (the cone of influence).
 *  - Inlined dialogues and keypads: a conversation the player can always walk away from (DISMISS, CLOSE) is not kept
 *    as a state; the move that opens it runs on into each choice. A soft-locked conversation leaves a soft-locked
 *    state behind, so none is missed; every click still counts toward the shortest win.
 *  - Retired variables: a flag or object state whose every read that counts (not a line that only changes what is
 *    said, not a hint) sits behind a guard that is false now and can't come back (Preacher's cover once the grille is
 *    cut), or can only come back through a move that sets the variable first (the night that refills the tray), is
 *    set to one fixed value: states that differ only in it behave the same move for move (a bisimulation), so the
 *    soft-locks, the deaths and the shortest win are unchanged. Each guard variable's value graph is checked on every
 *    move; a variable caught off its graph loses it and the search starts over. The clock itself (Blackmarsh's time and
 *    sched) is read everywhere and never retires: no reduction that keeps the shortest win exact can merge two days
 *    (see "retired variables" below).
 * On Blackmarsh's drop day → win segment they take 1.88 M states to 37.5 k (0 soft-locks, the same 20-step win and 5
 * deaths either way). tools/test/softlock-search-reductions.test.mjs checks the answers match with them off.
 * The counts of states and soft-locked states are of the smaller graph, so compare them only between runs with the
 * same switches.
 *
 * Partial-order reduction (on by default; --no-por switches it off): most moves in a room touch different things (take
 * the spoon, read the kite: either order lands in the same state), and most clicks change nothing at all, so the plain
 * search runs each such move again in every state its siblings lead to. While a move runs, the engine's reads and writes
 * of the tracked state are recorded. In a state s first reached by move b from p, a move x that commutes with b at p
 * (neither writes what the other reads or writes, and neither changes the room, a dialogue, an event, a guard or a
 * meter) is not run: s·x is p·x·b, which the search already has (b from p·x), or s itself if x changed nothing at p.
 * Only the running is skipped, never an edge, so the states, edges, soft-locks, deaths and shortest win are exactly the
 * plain search's: the output is the same line for line (tools/test/softlock-search-por.test.mjs checks it, and
 * --check-por runs every skipped move to prove it on a real adventure). The state count doesn't drop (sleep sets keep
 * every state); the time does: on Blackmarsh's drop day → win segment it skips 54% of the moves and the search takes 35%
 * less time. Off when meters are on (every move changes them; --ignore-meters lets moves commute).
 *
 * Memory: a state is stored as a few dozen bytes (each tracked variable as a small number, items and visibilities
 * as bit sets) in byte arenas with their own hash index; the graph is kept as typed arrays (parent, distance, edges).
 * On top of that the search goes layer by layer: a "one-way" variable (a flag or object state only ever set to one
 * value, an object only ever shown or only hidden, an item only ever gained or only ever lost) can only become done,
 * never undone, so every move keeps or raises the number of done one-way variables. States are expanded in order of
 * that number, and when a layer is finished nothing can lead back into it, so its visited set is freed. The graph, the
 * soft-locks and the shortest win are exactly those of a plain search (checked on every move; a variable caught going
 * back is dropped and the search restarts without it). What stays in memory for every state is about 25 bytes plus
 * 4 per transition; only the layers being worked on keep their states' bytes.
 */
import { readFileSync, mkdtempSync, writeFileSync, existsSync, renameSync } from 'fs';
import { createHash } from 'crypto';
import { createRequire } from 'module';
import { tmpdir } from 'os';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';
import { logicFingerprint as fpLogic, effectsForm as fpEffects, LEGACY_TOOLS, legacyLogicFingerprint, legacyEffectsForm } from './softlock-fingerprint.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const arg = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const adventurePath = args[0];
if (!adventurePath || adventurePath.startsWith('--')) { console.log('Usage: node tools/softlock-search.mjs <adventure.json> [--views prefix] --goal expr'); process.exit(1); }
const viewPrefix = arg('--views', '');
const excludePrefix = arg('--exclude', '');   // skip views with this prefix (e.g. act1_v6 to leave out the maze)
const goalExpr = arg('--goal');
const MAX = +arg('--max', 2000000);
const verbose = args.includes('--verbose');
const allDeaths = args.includes('--all-deaths');   // every interaction group that can end the game is relevant
const fromPassword = arg('--from-password', '');
const fromDevSkip = args.includes('--from-dev-skip') || !!fromPassword;
const ignoreMeters = args.includes('--ignore-meters');
const milestonesMode = args.includes('--milestones');
const hintTrailAt = args.indexOf('--hint-trail');
const hintTrail = hintTrailAt >= 0;
const hintTrailFile = hintTrail && args[hintTrailAt + 1] && !args[hintTrailAt + 1].startsWith('--') ? args[hintTrailAt + 1] : '';
const summaryJson = arg('--summary-json', '');
if (!goalExpr && !milestonesMode) { console.error('--goal is required'); process.exit(1); }
// a proof bigger than one run (see the header)
const T_START = Date.now();
const timeBudget = Number(arg('--time-budget', 0));
const DEADLINE = timeBudget > 0 ? T_START + timeBudget * 1000 : Infinity;
const compareFile = arg('--compare', '');
const PROFILE = args.includes('--profile') || !!compareFile;
const emitSkipLabel = arg('--emit-skip', '');
const emitRouteFile = arg('--emit-route', '');
const cacheFile = arg('--cache', '');
if (args.includes('--resume')) {
  console.error('--resume is not supported: a search stopped by --time-budget can\'t be continued (its graph is not saved). Run the segment again with a bigger --time-budget, or split it with a shortcut in between (--emit-skip writes one).');
  process.exit(2);
}
if (cacheFile && !milestonesMode) { console.error('--cache works with --milestones (it skips proven segments)'); process.exit(2); }
const cacheStatus = args.includes('--cache-status');
if (cacheStatus && !(milestonesMode && cacheFile)) { console.error('--cache-status goes with --milestones and --cache <file> (it reads which segments that file holds proven)'); process.exit(2); }
if (emitSkipLabel && (milestonesMode || goalExpr === 'win')) { console.error('--emit-skip needs one search with a state goal (flag:, state:, item:, view:, skip:): a win ends the game, so it has no state to set up'); process.exit(2); }
if (emitRouteFile && milestonesMode) { console.error('--emit-route works on one search (give --goal, and --from-dev-skip for a later start)'); process.exit(2); }
const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16);

// ---- bundle the real engine --------------------------------------------
const require = createRequire(join(root, 'client', 'package.json'));
const esbuild = require('esbuild');
const out = join(mkdtempSync(join(tmpdir(), 'softlock-')), 'engine.cjs');
const built = esbuild.buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
const { AdventureEngine } = createRequire(out)(out);
/** The engine as the search runs it: the bundle minified (comments, whitespace and types gone), so a comment,
 *  a type or a player-only field the engine never reads re-proves nothing; any change to what runs does. */
const engineHash = () => sha(esbuild.buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true,
  platform: 'node', format: 'cjs', write: false, minify: true, legalComments: 'none', logLevel: 'error' }).outputFiles[0].text);

const adventure = JSON.parse(readFileSync(adventurePath, 'utf8'));
// setting.secrets are write-only for logic: no condition can read whether one was found, so they never change what can
// happen. They are left out of the search entirely (its state, its reads, its logic fingerprint), so a proof is the
// same with or without them and adding secrets re-proves nothing.
if (adventure.setting && 'secrets' in adventure.setting) delete adventure.setting.secrets;
const DEV_SKIPS = [].concat(adventure.setting?.dev_skip ?? []);
/** A fresh engine set up the way the search plays: delays at once, no patrols, cutscenes skipped to their effects. */
function newEngine() {
  const e = new AdventureEngine(adventure);
  e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
  return e;
}
// ---- walk_area.zones: flags set by where the hero stands (ADVENTURE_SCHEMA → Size and perspective) ----------------
// The engine sets them when he comes to rest (a walk, an arrival, a Hand or a use's stand spot). The player can walk
// anywhere on the floor at any time, so in a room with zones the search adds one move per zone value ("STAND
// size=big"), standing him on a spot inside it (AdventureEngine.zoneSpots). They are never folded or retired.
const ZONE_FLAGS = new Map();   // flag -> the values its zones give (and "false")
const ZONE_VIEWS = new Set();
for (const v of adventure.views || []) for (const wa of [v.walk_area, ...(v.walk_area_variants || []).map((w) => w.walk_area)]) {
  for (const z of wa?.zones || []) if (z?.flag) {
    ZONE_VIEWS.add(v.id);
    if (!ZONE_FLAGS.has(z.flag)) ZONE_FLAGS.set(z.flag, new Set(['false']));
    ZONE_FLAGS.get(z.flag).add(z.value ?? 'true');
  }
}
// ---- milestones: the state a setting.dev_skip shortcut sets up ------------------
/** Everything a game effect can ever write (setting.dev_skip itself left out): what a milestone's facts may ask for. */
const WRITABLE = (() => {
  const w = new Set();
  const walk = (x) => {
    if (Array.isArray(x)) { for (const y of x) walk(y); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'set_flag' && x.flag) w.add(`flag:${x.flag}=${x.value ?? 'true'}`);
    if (x.type === 'set_state' && x.object) w.add(`state:${x.object}=${x.state}`);
    if (x.type === 'add_item' && x.item) w.add(`item:${x.item}`);
    if (x.type === 'transform_item' && x.into) w.add(`item:${x.into}`);
    for (const [k, y] of Object.entries(x)) if (k !== 'dev_skip' && k !== 'passwords' && y && typeof y === 'object') walk(y);
  };
  walk(adventure);
  for (const c of adventure.combinations || []) w.add(`item:${c.result}`);
  for (const [f, vs] of ZONE_FLAGS) for (const v of vs) w.add(`flag:${f}=${v}`);
  return w;
})();
/** The facts of setting.dev_skip i: flags and object states it changes, the items it leaves held, and its view.
 * Returns { facts, dropped } (dropped: facts no effect in the game can ever set, so no player can reach them). */
function skipFacts(i) {
  const ref = newEngine(), e = newEngine();
  e.runEffects(DEV_SKIPS[i]?.effects || []);
  const facts = [], dropped = [];
  const add = (f) => ((f.kind === 'view' || WRITABLE.has(factKey(f)) || (f.kind === 'item' && ref.inventory.includes(f.name))) ? facts : dropped).push(f);
  for (const [k, v] of Object.entries(e.flags)) if (ref.flags[k] !== v) add({ kind: 'flag', name: k, value: v });
  for (const [k, v] of Object.entries(e.objectStates)) if (ref.objectStates[k] !== v) add({ kind: 'state', name: k, value: v });
  for (const it of [...new Set(e.inventory)].sort()) add({ kind: 'item', name: it });
  add({ kind: 'view', name: e._currentViewId });
  return { facts, dropped, engine: e };
}
function factKey(f) { return f.kind === 'item' ? `item:${f.name}` : f.kind === 'view' ? `view:${f.name}` : `${f.kind}:${f.name}=${f.value}`; }
/** What each item turns into (combinations; effect lists that remove it and add another, or transform it) and the
 *  flags that say it was spent (set in an effect list that removes it), transitively: a milestone's item fact holds
 *  while any of them does, so making the hook line before the shortcut's moment doesn't count as missing the line. */
const LATER = (() => {
  const next = new Map(), spent = new Map();
  const link = (m, a, b) => { if (a === b) return; (m.get(a) || m.set(a, new Set()).get(a)).add(b); };
  for (const c of adventure.combinations || []) if (c.consumes !== false) for (const i of c.items || []) link(next, i, c.result);
  const walk = (x) => {
    if (Array.isArray(x)) {
      const rem = x.filter((e) => e && e.type === 'remove_item').map((e) => e.item);
      for (const e of x) {
        if (!e || typeof e !== 'object') continue;
        if (e.type === 'transform_item' && e.item && e.into) link(next, e.item, e.into);
        for (const r of rem) {
          if (e.type === 'add_item') link(next, r, e.item);
          if (e.type === 'set_flag' && e.flag) link(spent, r, `${e.flag}=${e.value ?? 'true'}`);
        }
      }
      x.forEach(walk); return;
    }
    if (x && typeof x === 'object') for (const [k, y] of Object.entries(x)) if (k !== 'dev_skip' && k !== 'passwords' && y && typeof y === 'object') walk(y);
  };
  walk(adventure);
  const out = new Map();
  const close = (item) => {
    if (out.has(item)) return out.get(item);
    const r = { items: new Set([item]), flags: new Set() };
    out.set(item, r);
    const todo = [item];
    while (todo.length) {
      const it = todo.pop();
      for (const f of spent.get(it) || []) r.flags.add(f);
      for (const n of next.get(it) || []) if (!r.items.has(n)) { r.items.add(n); todo.push(n); }
    }
    return r;
  };
  return close;
})();
function factHolds(f, e) {
  switch (f.kind) {
    case 'flag': return e.flags[f.name] === f.value;
    case 'state': return e.objectStates[f.name] === f.value;
    case 'item': {
      const later = LATER(f.name);
      for (const it of later.items) if (e.inventory.includes(it)) return true;
      for (const fv of later.flags) { const k = fv.indexOf('='); if (e.flags[fv.slice(0, k)] === fv.slice(k + 1)) return true; }
      return false;
    }
    default: return e._currentViewId === f.name;
  }
}
const isStartSkip = (i) => !(DEV_SKIPS[i]?.effects || []).length;

// ---- the logic fingerprint (--cache) -----------------------------------------------------------------------------
// tools/softlock-fingerprint.mjs: the adventure reduced to what the search can read (conditions, state effects, items,
// combinations, exits, events, choices): no words, voices, positions, art, sounds, look-only things or presentation-only
// interactions. Its header says what is kept and why.
const logicFingerprint = (words = false) => fpLogic(adventure, words);
/** This tool as it runs: minified (comments and whitespace gone), so a comment or a help line re-proves nothing. */
const toolHash = (file) => sha(esbuild.transformSync(readFileSync(file, 'utf8').replace(/^#!.*\n/, ''), { minify: true, format: 'esm', loader: 'js', legalComments: 'none' }).code);

if (milestonesMode) {
  await runMilestones();
  process.exit(process.exitCode ?? 0);
}
const base0Phase = adventure.phases?.[0]?.id;
const inScope = v => v.startsWith(viewPrefix) && !(excludePrefix && v.startsWith(excludePrefix));
const scopeViews = adventure.views.filter(v => inScope(v.id));
const scopeObjs = new Set(scopeViews.flatMap(v => v.objects));

// ---- goal ---------------------------------------------------------------
const [gKind, gRest] = [goalExpr.slice(0, goalExpr.indexOf(':')), goalExpr.slice(goalExpr.indexOf(':') + 1)];
let goal, goalVars, goalFacts = null;
const WIN_GOAL = goalExpr === 'win';
if (WIN_GOAL) {
  // Winning ends the game, so a win is reached by the winning action itself (see the search loop), not by a state.
  goal = () => false; goalVars = ['win'];
}
else if (gKind === 'skip' || gKind === 'milestone') {
  const i = Number(gRest);
  if (!DEV_SKIPS[i]) { console.error(`--goal ${goalExpr}: the adventure has no setting.dev_skip ${gRest}`); process.exit(1); }
  const { facts, dropped } = skipFacts(i);
  goalFacts = facts;
  goal = e => facts.every(f => factHolds(f, e));
  goalVars = facts.filter(f => f.kind !== 'view').flatMap(f => (f.kind !== 'item' ? [f.kind + ':' + f.name]
    : [...[...LATER(f.name).items].map((it) => 'item:' + it), ...[...LATER(f.name).flags].map((fv) => 'flag:' + fv.slice(0, fv.indexOf('=')))]));
  console.log(`goal: the state of setting.dev_skip ${i} "${DEV_SKIPS[i].label || ''}": ${facts.length} facts (${facts.map(factKey).join(', ')})`);
  if (dropped.length) console.log(`  left out of the goal (no effect in the game ever sets them, so only the shortcut can): ${dropped.map(factKey).join(', ')}`);
  const later = facts.filter((f) => f.kind === 'item' && (LATER(f.name).items.size > 1 || LATER(f.name).flags.size))
    .map((f) => `${f.name} (or ${[...[...LATER(f.name).items].slice(1), ...LATER(f.name).flags].join(', ')})`);
  if (later.length) console.log(`  item facts also met by what they turn into or are spent on: ${later.join('; ')}`);
}
else if (gKind === 'view') { goal = e => e.currentViewId.startsWith(gRest); goalVars = []; }
else if (gKind === 'item') { goal = e => e.inventory.includes(gRest); goalVars = ['item:' + gRest]; }
else {
  const neg = gRest.includes('!='); const [name, val] = gRest.split(neg ? '!=' : '=');
  const get = gKind === 'flag' ? e => e.flags[name] : e => e.objectStates[name];
  goal = neg ? e => get(e) !== undefined && get(e) !== val : e => get(e) === val;
  goalVars = [(gKind === 'flag' ? 'flag:' : 'state:') + name];
}

// ---- cone of influence ---------------------------------------------------
const WIDGETS = Object.fromEntries((adventure.puzzle_widgets || []).map(w => [w.id, w]));
const openWidgetSeen = new Set();
const widgetSolution = w => { const s = w.config?.solution; return typeof s === 'string' ? s.split('') : (s || []).map(String); };
// --fair-keypads (on with --hint-trail unless --guess-codes): the right code is tried only once its clue flag holds, so the
// route finds the clue the way a player must. The clue is --clue <widget>=<flag>=<value>[,…], metadata.lint.clues, or the best guess
// (clueCandidates: a flag set where the code's keys are named, or named like a clue).
const fairKeypads = (args.includes('--fair-keypads') || (hintTrail && !args.includes('--guess-codes'))) && !milestonesMode;
const CLUE = new Map();   // widget id -> [flag, value]
if (fairKeypads) {
  for (const c of (arg('--clue', '') || '').split(',').filter(Boolean)) {
    const [wid, rest] = [c.slice(0, c.indexOf('=')), c.slice(c.indexOf('=') + 1)];
    const [f, v = 'true'] = rest.replace(/^flag:/, '').split('=');
    if (!WIDGETS[wid]) { console.error(`--clue: no puzzle widget ${wid}`); process.exit(1); }
    CLUE.set(wid, [f, v]);
  }
  for (const [wid, fv] of Object.entries(adventure.metadata?.lint?.clues || {})) if (!CLUE.has(wid) && WIDGETS[wid]) {
    const [f, v = 'true'] = String(fv).replace(/^flag:/, '').split('=');
    CLUE.set(wid, [f, v]);   // metadata.lint.clues: the adventure names its own clue flags
  }
  for (const wid of Object.keys(WIDGETS)) if (!CLUE.has(wid) && widgetSolution(WIDGETS[wid]).length) {
    const best = clueCandidates(wid)[0];
    if (best) { const [f, v] = best.split('='); CLUE.set(wid, [f, v]); }
    else console.log(`fair keypads: no clue flag found for ${wid}, so the search may still guess its code (name one with --clue ${wid}=<flag>=<value>)`);
  }
  if (CLUE.size) console.log(`fair keypads: each code is entered only after its clue: ${[...CLUE].map(([w, [f, v]]) => `${w} after ${f}=${v}`).join(', ')}`);
}
const OBJ_BY_ID = new Map(adventure.objects.map((o) => [o.id, o]));
/** What object_visible / object_hidden on `id` reads (AdventureEngine.isObjectShown): its own show/hide state, its
 *  visible_with leader's (all the way up), and whatever its visible_when reads. */
function shownReads(id, r, seen = new Set()) {
  if (seen.has(id)) return;
  seen.add(id);
  const o = OBJ_BY_ID.get(id);
  r.add('vis:' + id);
  if (o?.visible_with) shownReads(o.visible_with, r, seen);
  for (const c of o?.visible_when || []) { if (c.type === 'object_visible' || c.type === 'object_hidden') shownReads(c.object, r, seen); else condReads([c], r); }
}
function condReads(cs, r) {
  for (const c of cs || []) {
    if (c.type === 'flag_is' || c.type === 'flag_not') r.add('flag:' + c.flag);
    else if (c.type === 'object_state') r.add('state:' + c.object);
    else if (c.type === 'object_visible' || c.type === 'object_hidden') shownReads(c.object, r);
    else if (c.type === 'has_item' || c.type === 'not_has_item' || c.type === 'item_count') r.add('item:' + c.item);
    else if (c.type === 'widget_solved') r.add('wsolved:' + c.widget);
    else if (c.type === 'meter_below' || c.type === 'meter_above') r.add('meter:' + c.meter);
    condReads(c.conditions, r);
  }
}
function effRW(es, r, w) {
  for (const e of es || []) {
    switch (e.type) {
      case 'set_flag': w.add('flag:' + e.flag); break;
      case 'set_state': w.add('state:' + e.object); break;
      case 'add_item': case 'remove_item': w.add('item:' + e.item); break;
      case 'transform_item': w.add('item:' + e.item); w.add('item:' + e.into); break;
      case 'show_object': case 'hide_object': w.add('vis:' + e.object); break;
      case 'move_object': if (e.hide_at_end) w.add('vis:' + e.object); break;   // its run and `then` apply at once
      case 'set_view': w.add('view'); break;
      case 'meter_add': case 'meter_set': w.add('meter:' + e.meter); break;
      case 'meter_transfer': w.add('meter:' + e.meter); w.add('meter:' + e.to); break;
      case 'game_over': w.add('gameover'); if (e.result === 'win') w.add('win'); break;
      case 'show_dialogue': w.add('dialogue'); break;
      case 'open_widget': {
        // Opening a widget can lead to its solve/fail effects, so they count as this group's effects.
        const wd = WIDGETS[e.widget];
        if (wd && !openWidgetSeen.has(e.widget)) {
          openWidgetSeen.add(e.widget);
          w.add('wsolved:' + e.widget);
          for (const k of ['on_solve', 'on_fail', 'on_max_fail']) effRW(wd[k], r, w);
          openWidgetSeen.delete(e.widget);
        }
        break;
      }
    }
    condReads(e.when, r); effRW(e.then, r, w); effRW(e.else, r, w); effRW(e.effects, r, w);
    for (const b of e.beats || []) effRW(b.effects, r, w);   // a sequence's beats
    for (const st of e.steps || []) effRW(st?.effects, r, w);   // play_pose steps[].effects
    for (const ch of e.choices || []) { condReads(ch.when, r); effRW(ch.then, r, w); }
  }
}
const groups = new Map(); // key -> {reads, writes}
const addGroup = (k, list, extraReads = []) => {
  const r = new Set(extraReads), w = new Set();
  for (const it of list) { condReads(it.when, r); effRW(it.then, r, w); }
  groups.set(k, { r, w });
};
for (const o of adventure.objects) if (scopeObjs.has(o.id)) {
  const byKey = {};
  for (const it of o.interactions || []) { const v = it.verb === 'take' ? 'hand' : it.verb; (byKey[v + '|' + (it.item || '')] ||= []).push(it); }
  for (const [k, list] of Object.entries(byKey)) addGroup(o.id + '|' + k, list, ['vis:' + o.id, ...(list[0].item ? ['item:' + list[0].item] : [])]);
}
for (const it of adventure.items) if (it.examine?.length) addGroup('#' + it.id, it.examine, ['item:' + it.id]);
if (ZONE_FLAGS.size) {
  const zoneW = [...ZONE_FLAGS.keys()].map((f) => 'flag:' + f);
  const inZoneView = new Set((adventure.views || []).filter((v) => ZONE_VIEWS.has(v.id)).flatMap((v) => v.objects || []));
  for (const [k, g] of groups) { const [o, v] = k.split('|'); if (inZoneView.has(o) && (v === 'hand' || v === 'use_item')) zoneW.forEach((x) => g.w.add(x)); }
  for (const vid of ZONE_VIEWS) groups.set('^' + vid, { r: new Set(), w: new Set(zoneW) });
}
// setting.actions (hold your breath, squeeze the lung-sac): buttons the player can press anywhere they are shown
for (const a of adventure.setting.actions || []) { const r = new Set(), w = new Set(); condReads(a.when, r); effRW(a.effects, r, w); groups.set('!' + a.id, { r, w }); }
// events (adventure.events): the engine runs them after every move, so one that changes what counts (or ends the game:
// an alarm that kills) makes what its trigger reads count too. Not an action the player takes ('@' groups).
const EVENTS = (adventure.events || []).filter((ev) => ev && ev.id && ev.trigger && typeof ev.trigger.type === 'string');
for (const ev of EVENTS) { const r = new Set(), w = new Set(); condReads([ev.trigger], r); effRW(ev.effects, r, w); groups.set('@' + ev.id, { r, w }); }
// meters are always part of the state (every move can cost them, and running out ends the game)
if (ignoreMeters) for (const m of adventure.meters || []) { m.cost_per_move = 0; m.on_empty = []; }
const METERS = ignoreMeters ? [] : (adventure.meters || []).map((m) => m.id);
const METER_START = Object.fromEntries((adventure.meters || []).map((m) => [m.id, m.initial ?? m.max]));
for (const c of adventure.combinations || []) {
  const w = new Set(['item:' + c.result]); if (c.consumes) c.items.forEach(i => w.add('item:' + i));
  const r = new Set(c.items.map(i => 'item:' + i)); condReads(c.conditions, r);
  groups.set('+' + c.items.join('+'), { r, w });
}
// Items that can actually be obtained within scope; groups that need anything else can never fire.
const obtainable = new Set();
{
  const grants = es => { const out = []; for (const e of es || []) { if (e.type === 'add_item') out.push(e.item); if (e.type === 'transform_item') out.push(e.into); out.push(...grants(e.then), ...grants(e.else), ...grants(e.effects)); for (const b of e.beats || []) out.push(...grants(b.effects)); for (const st of e.steps || []) out.push(...grants(st?.effects)); for (const ch of e.choices || []) out.push(...grants(ch.then)); } return out; };
  const sources = [];
  for (const o of adventure.objects) if (scopeObjs.has(o.id)) for (const it of o.interactions || []) sources.push([it.item, grants(it.then)]);
  for (const it of adventure.items) for (const x of it.examine || []) sources.push([it.id, grants(x.then)]);
  for (const ph of adventure.phases || []) if (ph.id === base0Phase) sources.push([null, grants(ph.on_enter)]);
  // items given by events, and the starts a run can take (a dev_skip, a password, --then): too generous only costs speed,
  // too strict prunes a real use_item move and reports false soft-locks (the Purge Core's gifts came from an event)
  for (const ev of adventure.events || []) sources.push([null, grants(ev.effects)]);
  for (const d of [].concat(adventure.setting?.dev_skip ?? [])) sources.push([null, grants(d.effects)]);
  for (const pw of [].concat(adventure.setting?.passwords ?? [])) sources.push([null, grants(pw.effects)]);
  if (arg('--then', '')) sources.push([null, grants(JSON.parse(arg('--then', '')))]);
  let more = true;
  while (more) {
    more = false;
    for (const [need, out] of sources) if (!need || obtainable.has(need)) for (const i of out) if (!obtainable.has(i)) { obtainable.add(i); more = true; }
    for (const c of adventure.combinations || []) if (c.items.every(i => obtainable.has(i)) && !obtainable.has(c.result)) { obtainable.add(c.result); more = true; }
  }
}
for (const [k] of [...groups]) {
  if (k.startsWith('+')) { if (!k.slice(1).split('+').every(i => obtainable.has(i))) groups.delete(k); continue; }
  const m = k.split('|'); if (m[1] === 'use_item' && !obtainable.has(m[2])) groups.delete(k);
  if (k.startsWith('#') && !obtainable.has(k.slice(1))) groups.delete(k);
}
const cone = new Set(goalVars);
for (const [, [f]] of CLUE) cone.add('flag:' + f);   // --fair-keypads: a code needs its clue
// win_conditions end the game with a win when their conditions hold: what they read leads to the goal
if (WIN_GOAL) for (const wc of adventure.win_conditions || []) { const r = new Set(); condReads(wc.conditions, r); for (const x of r) cone.add(x); }
const relevant = new Set();
let grew = true;
while (grew) {
  grew = false;
  for (const [k, g] of groups) {
    if (relevant.has(k)) continue;
    if ([...g.w].some(x => cone.has(x) || x === 'view' || x.startsWith('meter:') || (x === 'gameover' && (k[0] === '@' || allDeaths)))) {
      relevant.add(k); grew = true;
      for (const x of g.r) cone.add(x);
    }
  }
}
let coneFlags = [...cone].filter(x => x.startsWith('flag:')).map(x => x.slice(5));
// A counter (set_flag with `add`, e.g. the day number) has no fixed value to fold, retire or replay: it may only be
// shown (a status line), never read by a condition, so it never enters the state. Stop if one is read.
{ const counters = new Set(); const walk = (x) => { if (Array.isArray(x)) x.forEach(walk); else if (x && typeof x === 'object') { if (x.type === 'set_flag' && typeof x.add === 'number' && x.flag) counters.add(x.flag); Object.values(x).forEach(walk); } };
  walk(adventure); const read = [...counters].filter((f) => cone.has('flag:' + f));
  if (read.length) { console.error(`counter flag(s) read by a condition the search needs: ${read.join(', ')} (set_flag with "add" may only be shown, e.g. in a status line)`); process.exit(2); } }
const coneStates = [...cone].filter(x => x.startsWith('state:')).map(x => x.slice(6));
const coneItems = new Set([...cone].filter(x => x.startsWith('item:')).map(x => x.slice(5)));
// only visibilities something can change are state (the rest are constant)
const visWritten = new Set(); for (const [, g] of groups) for (const x of g.w) if (x.startsWith('vis:')) visWritten.add(x);
{ const scan = (es) => { for (const e of es || []) { if ((e.type === 'show_object' || e.type === 'hide_object' || (e.type === 'move_object' && e.hide_at_end)) && e.object) visWritten.add('vis:' + e.object); scan(e.then); scan(e.else); scan(e.effects); for (const b of e.beats || []) scan(b.effects); for (const st of e.steps || []) scan(st?.effects); for (const ch of e.choices || []) scan(ch.then); } };
  for (const ev of adventure.events || []) scan(ev.effects); for (const m of adventure.meters || []) scan(m.on_empty); for (const v of adventure.views) scan(v.on_enter); }
const coneVis = [...cone].filter(x => x.startsWith('vis:') && visWritten.has(x)).map(x => x.slice(4));
if (verbose) console.log('cone:', [...cone].sort().join(' '), '\nobtainable items:', [...obtainable].sort().join(' '));

// ---- first-time flags (folded) ---------------------------------------------------------------------------------
// A warning or a first-time line: a flag x that is only ever set to one value v, and is only ever read as
// `flag_not x v` in a "site" whose whole effect on the tracked state is to set x to v: an interaction whose then does
// nothing else that counts (the line "I start to crawl in, then stop."), or a conditional_effect that is the only
// thing that counts in its interaction's then. Then a state u with x not yet v and the same state with x = v, c(u),
// can reach the goal from exactly the same states: from u every action either does what it does from c(u), or fires
// the site and lands on c(u) itself (a stutter). So x is folded: the search starts with x = v and leaves x out of the
// state, which halves the states for every such flag (each warning the player may or may not have heard yet). Exact:
// the soft-locks, the deaths and whether the goal can be reached are the same (the counts of states are smaller).
// --no-fold switches it off.
const FOLDED = new Map();   // flag -> value
if (!args.includes('--no-fold')) {
  const coneFlagSet = new Set(coneFlags), coneStateSet = new Set(coneStates), coneVisSet = new Set(coneVis);
  // the objects shown in the hero's place (start_hiding, play_pose and what a pose shows): if one of them counts,
  // hiding and poses count too
  const poseObjs = new Set();
  const scanPose = (x) => {
    if (Array.isArray(x)) { x.forEach(scanPose); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'start_hiding') { if (x.object) poseObjs.add(x.object); for (const st of x.steps || []) poseObjs.add(st.object); }
    if (x.type === 'play_pose') { if (x.object) poseObjs.add(x.object); for (const st of x.steps || []) poseObjs.add(st.object); for (const a of x.also || []) poseObjs.add(a); }
    for (const y of Object.values(x)) if (y && typeof y === 'object') scanPose(y);
  };
  scanPose(adventure);
  const heroPoseInCone = [...poseObjs].some((o) => coneVisSet.has(o));
  let shownNow = new Set();   // objects certainly shown while a site's effects run (set around each interaction below)
  const NEUTRAL = new Set(['message', 'random_message', 'play_sound', 'camera_zoom', 'visual_cue', 'set_animation', 'add_score']);
  const neutral = (e) => {
    if (!e || typeof e !== 'object') return true;
    if (NEUTRAL.has(e.type)) return true;
    switch (e.type) {
      case 'set_flag': return !coneFlagSet.has(e.flag);
      case 'set_state': return !coneStateSet.has(e.object);
      case 'add_item': case 'remove_item': return !coneItems.has(e.item);
      case 'transform_item': return !coneItems.has(e.item) && !coneItems.has(e.into);
      case 'show_object': case 'hide_object': return !coneVisSet.has(e.object);
      // a one-shot reaction (a nod, a glare): the engine shows the object and plays its frames, nothing else, so it
      // changes nothing
      // when its object is certainly shown already (the one clicked, or one the interaction's `when` asks to be visible):
      // the cone never counts play_animation as showing anything, so on any other object it must count here
      case 'play_animation': return !e.object || (shownNow.has(e.object) && !(heroPoseInCone && poseObjs.has(e.object)));
      case 'sequence': return (e.beats || []).every((b) => (b.effects || []).every(neutral));
      case 'delay_then': return (e.effects || []).every(neutral);
      case 'conditional_effect': return (e.then || []).every(neutral) && (e.else || []).every(neutral);
      // hiding is not part of the search's state; only the poses it shows or puts away could be
      case 'start_hiding': return !heroPoseInCone && (e.then || []).every(neutral);   // its then runs at once here
      case 'stop_hiding': return !heroPoseInCone;
      case 'play_pose': return !heroPoseInCone && (e.then || []).every(neutral) && (e.steps || []).every((st) => (st?.effects || []).every(neutral));
      case 'move_object': return (!e.hide_at_end || !coneVisSet.has(e.object)) && (e.then || []).every(neutral);
      default: return false;
    }
  };
  /** The effects that count, with sequences and delays opened up (a conditional that counts stays one effect). */
  const counting = (list, out = []) => {
    for (const e of list || []) {
      if (neutral(e)) continue;
      if (e.type === 'sequence') for (const b of e.beats || []) counting(b.effects, out);
      else if (e.type === 'delay_then') counting(e.effects, out);
      else out.push(e);
    }
    return out;
  };
  const onlySets = (list, f, v) => { const c = counting(list); return c.length === 1 && c[0].type === 'set_flag' && c[0].flag === f && (c[0].value ?? 'true') === v; };
  const isNot = (c, f, v) => c && c.type === 'flag_not' && c.flag === f && (c.value ?? 'true') === v;
  // every write of each flag (dev_skip and --then included), and every condition that reads it, wherever it is
  // hints and lighting variants only change what is shown, never what can happen: their reads don't count
  const SHOWN_ONLY = new Set(['hints', 'lighting_variants', 'passwords']);   // a password's reveal_when only shows a code
  const writes = new Map(), reads = new Map();
  const note = (m, k, x) => { (m.get(k) || m.set(k, []).get(k)).push(x); };
  const scanAll = (x, inHints) => {
    if (Array.isArray(x)) { for (const y of x) scanAll(y, inHints); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'set_flag' && x.flag) note(writes, x.flag, x.value ?? 'true');
    if (!inHints && (x.type === 'flag_is' || x.type === 'flag_not') && x.flag) note(reads, x.flag, x);
    for (const [k, y] of Object.entries(x)) if (y && typeof y === 'object') scanAll(y, inHints || SHOWN_ONLY.has(k));
  };
  scanAll(adventure, false);
  if (arg('--then', '')) scanAll(JSON.parse(arg('--then', '')), false);
  // the sites: each records the condition objects it accounts for
  const siteReads = new Map();   // flag -> Set of condition objects read at a valid site
  const deathReads = new Set();   // flag_is reads that only offer a death (they count as sites, but don't set the flag)
  const addSite = (f, cond, death) => { (siteReads.get(f) || siteReads.set(f, new Set()).get(f)).add(cond); if (death) deathReads.add(cond); };
  // A conditional_effect site: the only effect that counts in its list, down a chain of such conditionals from the
  // root. Under an interaction the firing lands exactly on c(u). Under a dialogue choice it also closes the dialogue
  // (c(u) then DISMISS), so there the other branch must end the game (a death the warning was about), or the choice
  // could do from c(u) what it can't from u.
  // A death staged first (a pose or a walk whose then holds the card, as the death-staging lint asks) still ends the
  // game: delays apply at once here, so the then runs, and whatever the pose shows before the card is moot.
  const ends = (list) => counting(list).some((e) => (e.type === 'game_over' && e.result !== 'win')
    || ((e.type === 'play_pose' || e.type === 'traverse') && ends(e.then)));
  const chain = (list, root) => {
    const top = counting(list);
    if (top.length !== 1 || top[0].type !== 'conditional_effect') return;
    const ce = top[0];
    for (const c of ce.when || []) if (c?.type === 'flag_not' && onlySets(ce.then, c.flag, c.value ?? 'true') && (root === 'interaction' || ends(ce.else))) addSite(c.flag, c);
    chain(ce.then, root); chain(ce.else, root);
  };
  const shownFor = (o, it) => new Set([o.id, ...(it.when || []).filter((c) => c?.type === 'object_visible').map((c) => c.object)]);
  for (const o of adventure.objects) for (const it of o.interactions || []) {
    shownNow = shownFor(o, it);
    // an interaction whose then only sets the flag: the first-match list falls through to the next one once it is set
    for (const c of it.when || []) if (c?.type === 'flag_not' && onlySets(it.then, c.flag, c.value ?? 'true')) addSite(c.flag, c);
    chain(it.then, 'interaction');
  }
  shownNow = new Set();
  const choices = (x) => {
    if (Array.isArray(x)) { x.forEach(choices); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'show_dialogue') for (const ch of x.choices || []) {
      // a choice offered only until it is taken, that only sets the flag (Preacher's goodbye): from c(u) it is simply
      // not offered, and taking it from u lands on c(u) with the dialogue closed (DISMISS from c(u))
      for (const c of ch.when || []) if (c?.type === 'flag_not' && onlySets(ch.then, c.flag, c.value ?? 'true')) addSite(c.flag, c);
      // and the choice the warning was about, offered once warned, that ends the game (Kroll's "All of it."): c(u)
      // offers one more way to die, which leads nowhere
      for (const c of ch.when || []) if (c?.type === 'flag_is' && ends(ch.then)) addSite(c.flag, c, true);
      chain(ch.then, 'choice');
    }
    for (const y of Object.values(x)) if (y && typeof y === 'object') choices(y);
  };
  choices(adventure.objects);
  // A first line said on the way (a door's "I slip into the corridor. … The Choir.", else "I slip through"): a
  // conditional_effect anywhere, whose then only sets the flag and whose else does nothing that counts. From u and
  // from c(u) every action then does the same, except that from u it may also set x: the successor of c(u) is c of the
  // successor of u, so the fold is exact here whatever else the action does.
  const onTheWay = (x, inHints) => {
    if (Array.isArray(x)) { for (const y of x) onTheWay(y, inHints); return; }
    if (!x || typeof x !== 'object') return;
    if (!inHints && x.type === 'conditional_effect' && counting(x.else).length === 0)
      for (const c of x.when || []) if (c?.type === 'flag_not' && onlySets(x.then, c.flag, c.value ?? 'true')) addSite(c.flag, c);
    for (const [k, y] of Object.entries(x)) if (y && typeof y === 'object') onTheWay(y, inHints || SHOWN_ONLY.has(k));
  };
  onTheWay(adventure, false);
  // ---- "warn, then kill" (--no-fold-warn switches this part off) ----
  // A hazard: the first careless try only warns (a line, and the flag set), the second kills (The Marguerite's HAZARD:
  // the plates, the rail, the grouper, boots off in open water). The site is a conditional_effect
  //     when [flag_not x v]   then: lines and set x = v   else: lines, sounds, poses and a losing game_over
  // in an interaction's then or a player action's effects (setting.actions), or under a dialogue choice. Exactness:
  // from u (x not yet v) the site's move lands on c(u) (x = v) itself, a stutter; from c(u) the same move dies, a
  // terminal edge u can take too, one click later. Every other move does the same from u and from c(u) but for x,
  // since nothing else reads x. So a winning path from c(u) never takes the site (it would end lost) and u can follow
  // it move for move; and a winning path from u that takes the site is the same path from c(u) without that one
  // click. A state wins with the warning heard iff it wins without it: the search starts with x = v, the soft-locks and
  // whether the goal can be reached are unchanged, and the deaths stay edges, reachable and reported. The older rules
  // above catch a hazard only when the conditional is the one thing that counts in an interaction, or under a choice
  // with the card right in its else; this one also opens poses and traverses that end in the card (the death staged
  // in the room), takes player actions, and allows what the move does beside the hazard when an unconditional answer
  // of the same object does exactly that too (the grouper: a Hand that warns also sets met_grouper, which Talk sets
  // on its own; from c(u) Talk then lands where the warning did, so nothing reachable is lost).
  if (!args.includes('--no-fold-warn')) {
    // a staged death: null = something here counts (not a hazard), true = it certainly ends the game lost, false = only
    // staging (a line, a sound, a cue, a pose, the hero's sprite set). Anything before the card is moot (a lost game is
    // terminal), but only staging is allowed, so the rule stays plain.
    const deathList = (list) => { let end = false; for (const e of list || []) { const r = deathStep(e); if (r === null) return null; end = end || r; } return end; };
    const deathStep = (e) => {
      if (!e || typeof e !== 'object') return false;
      switch (e.type) {
        case 'game_over': return e.result === 'win' ? null : true;
        case 'set_character': return false;
        case 'play_pose': case 'traverse': {
          if ((e.steps || []).some((st) => !(st?.effects || []).every(neutral))) return null;
          return deathList(e.then);
        }
        case 'delay_then': return deathList(e.effects);
        case 'sequence': { let end = false; for (const b of e.beats || []) { const r = deathList(b.effects); if (r === null) return null; end = end || r; } return end; }
        case 'conditional_effect': { const t = deathList(e.then), f = deathList(e.else); return t === null || f === null ? null : t && f; }
        default: return neutral(e) ? false : null;
      }
    };
    const hazard = (e) => {
      const c = e?.type === 'conditional_effect' && (e.when || []).length === 1 ? e.when[0] : null;
      return c?.type === 'flag_not' && onlySets(e.then, c.flag, c.value ?? 'true') && deathList(e.else) === true ? c : null;
    };
    // the first answer of each plain verb on an object, when it answers unconditionally: its counting set_flags
    const coverOf = (o) => {
      const out = [];
      for (const verb of ['look', 'hand', 'talk', 'move']) {
        const first = (o.interactions || []).find((it) => it.verb === verb && !it.item);
        if (!first || (first.when || []).length) continue;
        const c = counting(first.then);
        if (c.every((x) => x.type === 'set_flag' && typeof x.add !== 'number')) out.push(c.map((x) => `${x.flag}=${x.value ?? 'true'}`).sort().join('|'));
      }
      return out;
    };
    const site = (list, o) => {
      const top = counting(list);
      const found = top.map((e) => [e, hazard(e)]).filter(([, c]) => c);
      if (found.length !== 1) return;
      const [ce, c] = found[0];
      const others = top.filter((e) => e !== ce);
      if (others.length) {
        // beside the hazard: only plain flag sets, and an unconditional answer of the same object sets exactly those
        if (!o || !others.every((x) => x.type === 'set_flag' && typeof x.add !== 'number' && x.flag !== c.flag)) return;
        const want = others.map((x) => `${x.flag}=${x.value ?? 'true'}`).sort().join('|');
        if (!coverOf(o).includes(want)) return;
      }
      addSite(c.flag, c);
    };
    for (const o of adventure.objects) for (const it of o.interactions || []) { shownNow = shownFor(o, it); site(it.then, o); }
    shownNow = new Set();
    for (const a of adventure.setting?.actions || []) site(a.effects, null);
    const choiceSites = (x) => {
      if (Array.isArray(x)) { x.forEach(choiceSites); return; }
      if (!x || typeof x !== 'object') return;
      if (x.type === 'show_dialogue') for (const ch of x.choices || []) site(ch.then, null);   // the choice closes it: c(u) then DISMISS
      for (const y of Object.values(x)) if (y && typeof y === 'object') choiceSites(y);
    };
    choiceSites(adventure.objects);
  }
  const protectedFlags = new Set([...goalVars.filter((g) => g.startsWith('flag:')).map((g) => g.slice(5)), ...[...CLUE.values()].map(([f]) => f)]);
  if (goalFacts) for (const f of goalFacts) if (f.kind === 'flag') protectedFlags.add(f.name);
  for (const f of coneFlags) {
    if (protectedFlags.has(f) || ZONE_FLAGS.has(f)) continue;
    const ws = new Set(writes.get(f) || []);
    if (ws.size !== 1) continue;
    const v = [...ws][0];
    const rs = reads.get(f) || [], ok = siteReads.get(f);
    if (!rs.length || !ok || !rs.every((c) => ok.has(c) && (isNot(c, f, v) || (deathReads.has(c) && c.type === 'flag_is' && (c.value ?? 'true') === v)))) continue;
    if (!rs.some((c) => isNot(c, f, v))) continue;   // a warning site, not only deaths
    FOLDED.set(f, v);
  }
  if (FOLDED.size) {
    coneFlags = coneFlags.filter((f) => !FOLDED.has(f));
    console.log(`folded ${FOLDED.size} first-time flags (warnings and first lines; the search starts as if each was already said): ${[...FOLDED.keys()].join(', ')}`);
  }
}
console.log(`cone of influence: ${coneFlags.length} flags, ${coneStates.length} object states, ${coneItems.size} items, ${coneVis.length} visibilities; ${relevant.size}/${groups.size} interaction and event groups relevant`);

// ---- compact state <-> engine ------------------------------------------
// delayed effects (a line coming back, a guard catching you) happen in the same step; no patrols; a cutscene's `then`
// effects apply at once (newEngine)
/** The start of the search: the adventure's start or the state a setting.dev_skip shortcut sets up, then --then's effects. */
function startEngine() {
  const e = newEngine();
  if (fromPassword) {
    // a password's state, built the way the player gets it (AdventureEngine.startFromPassword: a fresh, unbegun engine)
    const p = [].concat(adventure.setting?.passwords ?? []).find((x) => x.id === fromPassword);
    if (!p) { console.error(`--from-password: the adventure has no setting.passwords entry "${fromPassword}" (ids: ${[].concat(adventure.setting?.passwords ?? []).map((x) => x.id).join(', ') || 'none'})`); process.exit(1); }
    const pe = new AdventureEngine(adventure, { begin: false });
    pe.immediateDelays = true; pe.patrolsEnabled = false; pe.autoCutscenes = true;
    pe.startFromPassword(p);
    const then = arg('--then', '');
    if (then) pe.runEffects(JSON.parse(then));
    pe._closeupImage = null; pe._messages = [];
    return pe;
  }
  if (fromDevSkip) {
    const which = Number(arg('--dev-skip', '0'));
    if (!DEV_SKIPS[which]) { console.error(`--from-dev-skip: the adventure has no setting.dev_skip ${which}`); process.exit(1); }
    e.runEffects(DEV_SKIPS[which].effects);
  }
  const then = arg('--then', '');
  if (then) e.runEffects(JSON.parse(then));
  if (fromDevSkip || then) { e._closeupImage = null; e._messages = []; }
  return e;
}
const base = startEngine();
for (const [f, v] of FOLDED) base.flags[f] = v;   // folded first-time flags: as if already said
if (fromDevSkip) console.log(fromPassword ? `starting from setting.passwords "${fromPassword}": ${base._currentViewId}` : `starting from setting.dev_skip: ${base._currentViewId}`);

// ---- retired variables (--no-retire) ------------------------------------------------------------------------------
// A tracked flag or object state x is "retired" in a state s when every condition anywhere in the game that reads x
// (hints, lighting variants and the status line only change what is shown: they don't count) is ANDed with a guard
// that is false in s and can never be true again: Preacher's cover only counts while the grille is still bolted or
// half cut, so once it is cut, whether he covered or not changes nothing. From then on x is never read, so two states
// that differ only in x behave the same step for step (the same actions, the same successors but for x, the same
// deaths, the same distance to the goal): x is set to one fixed value and the twins become one state. Exact: the
// soft-locks, the deaths, whether the goal can be reached and the shortest win are all unchanged.
// "Can never be true again" comes from each guard variable's value graph: an edge u → w for every effect that sets the
// variable to w, from the values its own guards allow (a set_state "half" under `object_state bolted` is bolted → half;
// a write with no such guard, or in an action that writes the variable twice, comes from every value). A guard is
// dead when its value can't be reached from the current one. Every move is checked against the graphs; a variable
// caught moving along an edge the graph lacks loses its graph and the search starts over (a wrong guess costs time,
// never exactness). Guard variables are never retired themselves.
const RETIRE = !args.includes('--no-retire');
const RET = { candidates: [], guardFlags: new Set(), guardStates: new Set(), loose: new Set() };
if (RETIRE) {
  const COND_TYPES = new Set(['flag_is', 'flag_not', 'object_state', 'has_item', 'not_has_item', 'item_count', 'view_is', 'not_in_view',
    'phase_is', 'is_hiding', 'not_hiding', 'noise_above', 'noise_below', 'time_after', 'time_before', 'widget_solved', 'meter_below',
    'meter_above', 'cycle_is', 'patrol_near', 'patrol_active', 'pursuer_near', 'checkpoint_is', 'killer_is', 'all_of', 'any_of',
    'object_visible', 'object_hidden']);
  // what only changes what is shown (and dev_skip, which sets up a start, not a move)
  const SHOWN = new Set(['hints', 'lighting_variants', 'status_line', 'walk_area_variants', 'frame_when', 'layers', 'dev_skip', 'passwords']);
  const varOf = (c) => ((c.type === 'flag_is' || c.type === 'flag_not') && c.flag ? 'f:' + c.flag : c.type === 'object_state' && c.object ? 's:' + c.object
    : (c.type === 'has_item' || c.type === 'not_has_item' || c.type === 'item_count') && c.item ? 'i:' + c.item : null);
  const reads = new Map(), writes = [];
  const note = (m, k, x) => { (m.get(k) || m.set(k, []).get(k)).push(x); };
  let countReads = true;
  // K: the variables this action has already set for certain (in its own effect list, or a delay in it, which the
  // search runs in place): a read of one of them doesn't ask what it was before the action (the night's "tray full"
  // right after the night sets it full)
  const visitCond = (c, guards, K) => {
    if (!c || typeof c !== 'object') return;
    const v = varOf(c); if (v && countReads && !K.has(v)) { note(reads, v, guards); readRoots.add(v + '|' + curRoot); }
    if (c.type === 'any_of') for (const s of c.conditions || []) visitCond(s, guards, K);   // or: its siblings guard nothing
    if (c.type === 'all_of') andList(c.conditions || [], guards, K);
    // object_visible / object_hidden read what the object's visible_when reads (and its visible_with leader's), here
    if ((c.type === 'object_visible' || c.type === 'object_hidden') && shownDepth < 8) {
      shownDepth++;
      for (let o = OBJ_BY_ID.get(c.object), n = 0; o && n < 8; o = OBJ_BY_ID.get(o.visible_with), n++) {
        for (const w of o.visible_when || []) visitCond(w, guards, K);
        if (!o.visible_with) break;
      }
      shownDepth--;
    }
  };
  let shownDepth = 0;
  // an AND list: each condition counts only when all the others hold
  const andList = (list, ctx, K) => list.forEach((c, i) => visitCond(c, [...ctx, ...list.filter((_, j) => j !== i)], K));
  const isCondList = (x) => x.length > 0 && x.every((c) => c && typeof c === 'object' && COND_TYPES.has(c.type));
  let rootSeq = 0, curRoot = 0;
  const readRoots = new Set(), sureIn = new Map();   // "v|root": a read of v that counts in that action; root -> what it surely sets
  // ctx: the guards that hold where we are; a new action (an interaction, a dialogue choice, an examine entry, an
  // event, a setting action, a combination, a sequence beat) starts with only its own (a dialogue opened earlier can
  // still be answered after its opener's guards stopped holding). sure: this point runs whenever its action does.
  const walkR = (x, ctx, root, K = new Set(), sure = false) => {
    curRoot = root;
    if (Array.isArray(x)) { if (isCondList(x)) andList(x, ctx, K); else for (const y of x) walkR(y, ctx, root, K, sure); return; }
    if (!x || typeof x !== 'object') return;
    let gate = null;
    if (x.type === 'conditional_effect' && cosmetic(x)) {   // it only changes what is said: its reads don't count
      const was = countReads; countReads = false; walkR(x.when || [], ctx, root, K); countReads = was;
      walkR(x.then || [], ctx, root, K); walkR(x.else || [], ctx, root, K); return;
    }
    if (x.type === 'conditional_effect') gate = x.when || [];
    else if (!x.type && (x.then || x.effects)) { root = ++rootSeq; ctx = []; K = new Set(); sureIn.set(root, K); gate = x.when || x.conditions || x.trigger?.conditions || []; }
    curRoot = root;
    if (x.type === 'set_flag' && x.flag) { writes.push({ v: 'f:' + x.flag, value: x.value ?? 'true', guards: ctx, root, before: new Set(K) }); if (sure) K.add('f:' + x.flag); }
    if (x.type === 'set_state' && x.object) { writes.push({ v: 's:' + x.object, value: x.state, guards: ctx, root, before: new Set(K) }); if (sure) K.add('s:' + x.object); }
    const isGate = (k) => gate && (k === 'when' || k === 'conditions' || k === 'trigger');
    for (const [k, y] of Object.entries(x)) if (isGate(k) && y && typeof y === 'object') walkR(y, ctx, root, K);   // the gate's own reads, first
    for (const [k, y] of Object.entries(x)) {
      if (SHOWN.has(k) || !y || typeof y !== 'object' || isGate(k)) continue;
      {
        // the action's own effect list, and a delay's effects, run for certain; branches, choices and the rest may not
        const s2 = (!x.type && (k === 'then' || k === 'effects')) || (x.type === 'delay_then' && k === 'effects' && sure);
        walkR(y, gate && k !== 'else' ? [...ctx, ...gate] : ctx, root, K, s2);
      }
    }
  };
  const tracked = new Set([...coneFlags.map((f) => 'f:' + f), ...coneStates.map((o) => 's:' + o)]);
  // a conditional whose branches only say things (nothing that counts, as the fold sees it; a game_over counts)
  const SAY = new Set(['message', 'random_message', 'play_sound', 'camera_zoom', 'visual_cue', 'set_animation', 'add_score']);
  const quiet = (e) => {
    if (!e || typeof e !== 'object') return true;
    if (SAY.has(e.type)) return true;
    if (e.type === 'set_flag') return !tracked.has('f:' + e.flag);
    if (e.type === 'set_state') return !tracked.has('s:' + e.object);
    if (e.type === 'conditional_effect') return (e.then || []).every(quiet) && (e.else || []).every(quiet);
    if (e.type === 'sequence') return (e.beats || []).every((b) => (b.effects || []).every(quiet));
    if (e.type === 'delay_then') return (e.effects || []).every(quiet);
    return false;
  };
  const cosmetic = (ce) => (ce.then || []).every(quiet) && (ce.else || []).every(quiet);
  // reads only count in what the search can do: the relevant interaction groups (the rest are never offered), and
  // everything that isn't an interaction, an examine, a combination or a setting action (events, rooms, widgets...)
  countReads = false;
  for (const o of adventure.objects) for (const it of o.interactions || []) walkR(it, [], 0);
  for (const it of adventure.items || []) for (const x of it.examine || []) walkR(x, [], 0);
  for (const c of adventure.combinations || []) walkR(c, [], 0);
  for (const a of adventure.setting?.actions || []) walkR(a, [], 0);
  countReads = true;
  for (const o of adventure.objects) if (scopeObjs.has(o.id)) for (const it of o.interactions || []) {
    if (relevant.has(`${o.id}|${it.verb === 'take' ? 'hand' : it.verb}|${it.item || ''}`)) walkR(it, [], 0);
  }
  for (const it of adventure.items || []) if (relevant.has('#' + it.id)) for (const x of it.examine || []) walkR(x, [], 0);
  for (const c of adventure.combinations || []) if (relevant.has('+' + c.items.join('+'))) walkR(c, [], 0);
  for (const a of adventure.setting?.actions || []) if (relevant.has('!' + a.id)) walkR(a, [], 0);
  walkR({ ...adventure, objects: [], items: [], combinations: [], setting: { ...adventure.setting, actions: [] } }, [], 0);
  const cur = (e, v) => (v[0] === 'f' ? e.flags[v.slice(2)] : e.objectStates[v.slice(2)]);
  // each variable's values (the start's and every value written) and its value graph
  const domain = new Map();
  for (const v of tracked) domain.set(v, new Set([cur(base, v)]));
  for (const w of writes) if (domain.has(w.v)) domain.get(w.v).add(w.value);
  const count = new Map(); for (const w of writes) count.set(w.v + '|' + w.root, (count.get(w.v + '|' + w.root) || 0) + 1);
  /** The values of v a guard allows (null: it doesn't say). */
  const allows = (g, v) => {
    if (!g || typeof g !== 'object') return null;
    const all = domain.get(v);
    if (varOf(g) === v) {
      const want = g.type === 'object_state' ? g.state : g.value ?? 'true';
      return g.type === 'flag_not' ? new Set([...all].filter((x) => x !== want)) : new Set([want]);
    }
    const subs = (g.conditions || []).map((s) => allows(s, v));
    if (g.type === 'any_of' && subs.length && subs.every(Boolean)) return new Set(subs.flatMap((s) => [...s]));
    if (g.type === 'all_of' && subs.some(Boolean)) return subs.filter(Boolean).reduce((a, s) => new Set([...a].filter((x) => s.has(x))));
    return null;
  };
  const edges = new Map();   // v -> Map(from -> Set(to))
  for (const v of tracked) edges.set(v, new Map([...domain.get(v)].map((x) => [x, new Set()])));
  // tests only: leave one write out of the graphs (to check that a wrong graph is caught and dropped)
  const hide = process.env.SOFTLOCK_TEST_HIDE_WRITE;
  for (const w of writes) {
    if (!tracked.has(w.v) || hide === `${w.v}=${w.value}`) continue;
    let from = domain.get(w.v);
    if (count.get(w.v + '|' + w.root) === 1) for (const g of w.guards) { const a = allows(g, w.v); if (a) from = new Set([...from].filter((x) => a.has(x))); }
    for (const x of from) edges.get(w.v).get(x).add(w.value);
  }
  const reachCache = new Map();
  RET.reach = (v, x) => {
    const key = v + '\u0001' + x;
    let r = reachCache.get(key);
    if (r) return r;
    const g = edges.get(v);
    if (RET.loose.has(v) || !g.has(x)) r = null;   // anything (a value the graph doesn't know, or a graph proven wrong)
    else { r = new Set([x]); const todo = [x]; while (todo.length) for (const y of g.get(todo.pop())) if (!r.has(y)) { r.add(y); todo.push(y); } }
    reachCache.set(key, r);
    return r;
  };
  RET.resetCache = () => reachCache.clear();
  // Every write that can make guard g true also sets x first, for certain, in the same action (or sets x somewhere in
  // an action that never reads x): the night that makes it morning also clears "went out". Then while g is false, x
  // will be set again before anything can read it.
  const killCache = new Map();
  const killsFirst = (g, x) => {
    const key = JSON.stringify(g) + '|' + x;
    if (killCache.has(key)) return killCache.get(key);
    const v = varOf(g), want = g.type === 'object_state' ? g.state : g.value ?? 'true';
    const enables = (w) => w.v === v && (g.type === 'flag_not' ? w.value !== want : w.value === want);
    const ok = writes.filter(enables).every((w) => w.before.has(x) || (sureIn.get(w.root)?.has(x) && !readRoots.has(x + '|' + w.root)));
    killCache.set(key, ok);
    return ok;
  };
  /** Guard g can't let a read of x count from state e on: it is false now and can never be true again, or it can only
   *  become true by a write that sets x first. */
  const dead = (g, e, x) => {
    const v = varOf(g);
    if (v) {
      if (!tracked.has(v)) return false;
      const now = cur(e, v), want = g.type === 'object_state' ? g.state : g.value ?? 'true';
      if (g.type === 'flag_not' ? now !== want : now === want) return false;   // true now
      const r = RET.reach(v, now);
      if (r && (g.type === 'flag_not' ? [...r].every((y) => y === want) : !r.has(want))) return true;
      return !RET.loose.has(v) && killsFirst(g, x);
    }
    if (g.type === 'any_of') return (g.conditions || []).every((s) => dead(s, e, x));
    if (g.type === 'all_of') return (g.conditions || []).some((s) => dead(s, e, x));
    return false;
  };
  const guardVarsOf = (g, out) => { const v = varOf(g); if (v && tracked.has(v)) out.add(v); for (const s of (g.type === 'any_of' || g.type === 'all_of') ? g.conditions || [] : []) guardVarsOf(s, out); return out; };
  const protectedVars = new Set([...goalVars.filter((g) => g.startsWith('flag:')).map((g) => 'f:' + g.slice(5)), ...goalVars.filter((g) => g.startsWith('state:')).map((g) => 's:' + g.slice(6)),
    ...[...CLUE.values()].map(([f]) => 'f:' + f), ...(goalFacts || []).filter((f) => f.kind === 'flag' || f.kind === 'state').map((f) => (f.kind === 'flag' ? 'f:' : 's:') + f.name),
    ...goalVars.filter((g) => g.startsWith('item:')).map((g) => 'i:' + g.slice(5))]);
  // Items too, when holding one is only ever asked by conditions: nothing the search offers uses it (no relevant
  // USE, COMBINE or EXAMINE), and no transform_item turns it into something (that asks whether it is held)
  const transformed = new Set(), gained = new Set(), lost = new Set();
  (function scanItems(x) {
    if (Array.isArray(x)) { x.forEach(scanItems); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'transform_item' && x.item) { transformed.add(x.item); lost.add(x.item); gained.add(x.into); }
    if (x.type === 'add_item' && x.item) gained.add(x.item);
    if (x.type === 'remove_item' && x.item) lost.add(x.item);
    for (const [k, y] of Object.entries(x)) if (k !== 'dev_skip' && k !== 'passwords' && y && typeof y === 'object') scanItems(y);
  })(adventure);
  for (const c of adventure.combinations || []) { gained.add(c.result); if (c.consumes) c.items.forEach((i) => lost.add(i)); }
  const usedBySearch = new Set();
  for (const k of relevant) {
    if (k.startsWith('+')) k.slice(1).split('+').forEach((i) => usedBySearch.add(i));
    else if (k.startsWith('#')) usedBySearch.add(k.slice(1));
    else { const [, verb, it] = k.split('|'); if (verb === 'use_item' && it) usedBySearch.add(it); }
  }
  const itemCands = [...coneItems].filter((i) => !transformed.has(i) && !usedBySearch.has(i)).map((i) => 'i:' + i);
  // the candidates: every read has a guard on tracked variables that could die
  const cand = [];
  for (const v of [...tracked, ...itemCands]) {
    if (protectedVars.has(v)) continue;
    const sites = (reads.get(v) || []).map((gs) => gs.filter((g) => guardVarsOf(g, new Set()).size && !guardVarsOf(g, new Set()).has(v)));
    // (never read where it counts: only said, never asked; then it is always retired)
    if (sites.some((gs) => !gs.length)) { if (verbose) console.log(`  not retirable: ${v} (a read with no guard that can die: ${JSON.stringify((reads.get(v) || [])[sites.findIndex((gs) => !gs.length)]).slice(0, 160)})`); continue; }
    cand.push({ v, sites });
  }
  // guard variables are never retired themselves (their real value decides who else is retired)
  for (const c of cand) for (const gs of c.sites) for (const g of gs) for (const v of guardVarsOf(g, new Set())) (v[0] === 'f' ? RET.guardFlags : RET.guardStates).add(v.slice(2));
  // the fixed value: the one value a one-way variable is ever set to (so a retired one counts as done in the layers;
  // an item only ever gained is held), else the start's
  const oneValue = (v) => {
    if (v[0] === 'i') { const i = v.slice(2); return gained.has(i) && !lost.has(i) ? true : lost.has(i) && !gained.has(i) ? false : base.inventory.includes(i); }
    const ws = new Set(writes.filter((w) => w.v === v).map((w) => w.value)); return ws.size === 1 ? [...ws][0] : cur(base, v);
  };
  RET.candidates = cand.filter((c) => !(c.v[0] === 'f' && ZONE_FLAGS.has(c.v.slice(2))))
    .filter((c) => c.v[0] === 'i' || !(c.v[0] === 'f' ? RET.guardFlags : RET.guardStates).has(c.v.slice(2)))
    .map((c) => ({ ...c, kind: c.v[0], flag: c.v[0] === 'f', name: c.v.slice(2), canon: oneValue(c.v) }));
  const guardList = [...[...RET.guardFlags].map((f) => 'f:' + f), ...[...RET.guardStates].map((o) => 's:' + o)];
  const retiredCache = new Map();
  /** The candidates retired in e (cached by the guard variables' values). */
  RET.retired = (e) => {
    let key = ''; for (const v of guardList) key += cur(e, v) + '\u0001';
    let r = retiredCache.get(key);
    if (!r) { r = RET.candidates.filter((c) => c.sites.every((gs) => gs.some((g) => dead(g, e, c.v)))); retiredCache.set(key, r); }
    return r;
  };
  RET.clearRetired = () => retiredCache.clear();
  if (RET.candidates.length) console.log(`retiring: ${RET.candidates.length} variables are dropped from the state once every read of them is behind a guard that can't come back (${RET.candidates.map((c) => c.name).join(', ')})`);
}
/** Set e's retired variables to their fixed values (`list`: the retired ones, when already known). */
function retire(e, list = RET.retired(e)) {
  for (const c of list) {
    if (c.kind === 'f') { if (e.flags[c.name] !== c.canon) e.flags[c.name] = c.canon; }
    else if (c.kind === 's') { if (e.objectStates[c.name] !== c.canon) e.objectStates[c.name] = c.canon; }
    else if (e.inventory.includes(c.name) !== c.canon) e.inventory = c.canon ? [...e.inventory, c.name] : e.inventory.filter((i) => i !== c.name);
  }
}
class NotPermanent extends Error { constructor(v) { super(v); this.v = v; } }
/** Check every guard variable the move changed moved along its value graph (see "retired variables"); returns whether
 *  any guard variable changed (if none did, the move retires what its state retired). */
function checkGuards(c) {
  let changed = false;
  for (const k of Object.keys(c.flags)) if (RET.guardFlags.has(k)) { const was = Object.getPrototypeOf(c.flags)[k]; if (was === c.flags[k]) continue; changed = true; const r = RET.reach('f:' + k, was); if (r && !r.has(c.flags[k])) throw new NotPermanent('f:' + k); }
  for (const k of Object.keys(c.objectStates)) if (RET.guardStates.has(k)) { const was = Object.getPrototypeOf(c.objectStates)[k]; if (was === c.objectStates[k]) continue; changed = true; const r = RET.reach('s:' + k, was); if (r && !r.has(c.objectStates[k])) throw new NotPermanent('s:' + k); }
  return changed;
}
const baseFlags0 = { ...base.flags }, baseStates0 = { ...base.objectStates }, baseInv0 = [...base.inventory];
const rss0 = process.memoryUsage().rss;   // before the search: what a million states cost is measured above this
const VIEWBACK = new Set(adventure.views.filter((v) => v.back_label).map((v) => v.id));

// A state is a short byte string: every tracked variable is a small number (its value's index in that variable's own
// table of the values seen so far), written as a varint, and items, visibilities are bit sets. Most variables take one
// byte, so a state costs tens of bytes instead of a JSON string, a Map entry and arrays per state.
class Interner {
  constructor() { this.map = new Map(); this.vals = []; }
  id(v) { let i = this.map.get(v); if (i === undefined) { i = this.vals.length; this.vals.push(v); this.map.set(v, i); } return i; }
}
const viewI = new Interner(), dlgI = new Interner(), widgetI = new Interner(), solvedI = new Interner();
const flagI = coneFlags.map(() => new Interner()), stateI = coneStates.map(() => new Interner()), meterI = METERS.map(() => new Interner());
const coneItemList = [...coneItems].sort();
const coneItemBit = new Map(coneItemList.map((it, i) => [it, i]));
const VIS_BYTES = (coneVis.length + 7) >> 3, INV_BYTES = (coneItemList.length + 7) >> 3;
const dlgObjects = [];
// events that count (see the cone): whether each has fired (one_shot) and whether its trigger held after the last move
// (an event runs when its trigger has just become true) are part of the state. The engine keeps these in two Sets on
// itself; every engine the search makes gets its own, so no move sees another branch's events.
// Only what the engine reads is kept (exact; --keep-event-bits keeps both bits of every event to cross-check it):
//  - a one_shot event: whether it has fired. Its "trigger held" bit is set only together with "fired" and never read
//    once it has fired (the engine skips a fired one_shot first), so it always equals "fired" (checked on every move).
//  - a repeatable event: whether its trigger held. Its "fired" bit is never read (only a one_shot event asks whether it
//    has fired), so two states that differ only in it behave the same move for move; keeping it split every state
//    after the first time a repeatable event ran (the Keth-Vari's talk dropped, an alarm room entered) into two.
const EV_REL = EVENTS.filter((ev) => relevant.has('@' + ev.id)), EV_BYTES = (EV_REL.length + 3) >> 2;
const EV_ONCE = EV_REL.map((ev) => !!ev.one_shot), EV_CANON = !args.includes('--keep-event-bits');
/** Event i's two bits in engine e as the state keeps them: 1 = fired, 2 = trigger held (see above). */
function evCode(e, i) {
  const id = EV_REL[i].id, fired = e.eventsFired.has(id), held = e.eventsActive.has(id);
  if (!EV_CANON) return (fired ? 1 : 0) | (held ? 2 : 0);
  if (EV_ONCE[i]) {
    if (fired !== held) throw new Error(`internal: one_shot event ${id} ${fired ? 'fired without its trigger held' : 'held without having fired'}`);
    return fired ? 3 : 0;
  }
  return held ? 2 : 0;
}
viewI.id(''); widgetI.id(0); solvedI.id('');

const coneFlagIdx = new Map(coneFlags.map((n, i) => [n, i])), coneStateIdx = new Map(coneStates.map((n, i) => [n, i]));
const fcodes = new Int32Array(coneFlags.length), scodes = new Int32Array(coneStates.length);
let encVis = 0, encInv = 0;   // where the last encodeTo wrote the visibility and item bits (read by layerOfCodes)
/** Write engine e's state into buf; returns the length. With `t` (the template e was made from), flags and object
 * states the move didn't write (not own properties of e's objects) keep the parent's codes without a lookup. */
function encodeTo(e, buf, t) {
  let p = 0;
  const put = (v) => { while (v >= 128) { buf[p++] = (v & 127) | 128; v >>>= 7; } buf[p++] = v; };
  put(viewI.id(e._currentViewId));
  // the previous view only matters where the game shows a Back button (close-ups with a back_label)
  put(viewI.id((VIEWBACK.has(e._currentViewId) && e.viewHistory.at(-1)) || ''));
  if (t && (Object.getPrototypeOf(e.flags) === t.flags || Object.getPrototypeOf(e.flags) === t.flagsP)) {
    fcodes.set(t.fc);
    for (const k of Object.keys(e.flags)) { const i = coneFlagIdx.get(k); if (i !== undefined) fcodes[i] = flagI[i].id(e.flags[k]); }
  } else for (let i = 0; i < coneFlags.length; i++) fcodes[i] = flagI[i].id(e.flags[coneFlags[i]]);
  if (t && (Object.getPrototypeOf(e.objectStates) === t.objectStates || Object.getPrototypeOf(e.objectStates) === t.statesP)) {
    scodes.set(t.sc);
    for (const k of Object.keys(e.objectStates)) { const i = coneStateIdx.get(k); if (i !== undefined) scodes[i] = stateI[i].id(e.objectStates[k]); }
  } else for (let i = 0; i < coneStates.length; i++) scodes[i] = stateI[i].id(e.objectStates[coneStates[i]]);
  for (let i = 0; i < coneFlags.length; i++) put(fcodes[i]);
  for (let i = 0; i < coneStates.length; i++) put(scodes[i]);
  for (let b = 0; b < VIS_BYTES; b++) buf[p + b] = 0;
  encVis = p;
  for (let i = 0; i < coneVis.length; i++) if (e.objectVisibility[coneVis[i]] !== false) buf[p + (i >> 3)] |= 1 << (i & 7);
  p += VIS_BYTES;
  encInv = p;
  for (let b = 0; b < INV_BYTES; b++) buf[p + b] = 0;
  for (const it of e.inventory) { const i = coneItemBit.get(it); if (i !== undefined) buf[p + (i >> 3)] |= 1 << (i & 7); }
  p += INV_BYTES;
  if (e._dialoguePrompt) {
    const k = JSON.stringify([e._dialoguePrompt, e._dialogueChoices]);
    const before = dlgI.vals.length, id = dlgI.id(k);
    if (id === before) dlgObjects[id] = [e._dialoguePrompt, e._dialogueChoices];
    put(id + 1);
  } else put(0);
  put(widgetI.id(e._activeWidgetId || 0));
  put(solvedI.id(Object.keys(e.solvedWidgets || {}).filter(k => e.solvedWidgets[k]).sort().join('\n')));
  for (let i = 0; i < METERS.length; i++) put(meterI[i].id(e.meterValues?.[METERS[i]] ?? 0));
  for (let b = 0; b < EV_BYTES; b++) buf[p + b] = 0;
  for (let i = 0; i < EV_REL.length; i++) buf[p + (i >> 2)] |= evCode(e, i) << ((i & 3) * 2);
  p += EV_BYTES;
  return p;
}
function unpackBytes(bytes, p0) {
  let p = p0;
  const get = () => { let v = 0, s = 0, b; do { b = bytes[p++]; v += (b & 127) * 2 ** s; s += 7; } while (b & 128); return v; };
  const view = viewI.vals[get()], back = viewI.vals[get()];
  const fc = Int32Array.from(coneFlags, get), sc = Int32Array.from(coneStates, get);
  const f = Array.from(fc, (c, i) => flagI[i].vals[c]), s = Array.from(sc, (c, i) => stateI[i].vals[c]);
  const v = coneVis.map((_, i) => (bytes[p + (i >> 3)] >> (i & 7)) & 1); p += VIS_BYTES;
  const inv = coneItemList.filter((_, i) => (bytes[p + (i >> 3)] >> (i & 7)) & 1); p += INV_BYTES;
  const d = get(); const dlg = d ? dlgObjects[d - 1] : 0;
  const awc = get(), aw = widgetI.vals[awc];
  const svc = get(), solvedStr = solvedI.vals[svc]; const solved = solvedStr ? solvedStr.split('\n') : [];
  const mc = METERS.map(() => get()), meters = mc.map((c, i) => meterI[i].vals[c]);
  const ev = EV_REL.map((_, i) => (bytes[p + (i >> 2)] >> ((i & 3) * 2)) & 3);
  return { view, back, f, s, v, inv, dlg, aw, solved, meters, fc, sc, ev, dc: d, awc, svc, mc };
}
// ---- partial-order reduction: what a move reads and writes -----------------------------------------------------------
// Most moves in a room touch different things: the player can take the spoon, then read the kite, or read the kite,
// then take the spoon, and land in the same state either way; most clicks (a Look, a door that's locked) change
// nothing at all. The plain search runs every move from every state, so it runs each such move again in every state
// its siblings lead to. Under the reduction, while a move runs, the engine reads and writes the state through
// recorders: which tracked flags, object states, visibilities and items it read (a has_item asks about one item; a
// filter over the whole inventory reads them all) and which it wrote. Two moves x and b from a state p commute when
// neither writes anything the other reads or writes, and neither changes the room, the Back target, a dialogue, a
// keypad, an event, a guard of a retired variable, or the meters (those count as read by every move). The engine is a
// function of what it reads, so then x run after b reads the same values and does the same thing, and b after x too:
// p·b·x = p·x·b. So in state s = p·b (b the move that first reached s), a move x that commutes with b at p is not run
// again: its result is read off the sibling q = p·x, whose own move b already led to p·x·b (if x changed nothing at p,
// x changes nothing at s either). The record of x (what it read and wrote) goes with s, so s's own children can skip it
// too. Only the running is skipped: every edge is still there, every state is found from the same move as in a plain
// search, so the states, soft-locks, deaths, distances and the shortest win are exactly those of a plain search
// (a move whose sibling result isn't known yet, or that would find a state by a shorter way, simply runs).
// --no-por runs every move; --check-por runs the skipped moves too and stops if one lands anywhere else.
const POR = !args.includes('--no-por') && !METERS.length;   // meters change on every move: nothing would commute
const CHECK_POR = POR && args.includes('--check-por');
let REC = null;   // while a recorded move runs: { r: Set, w: Set, ai: reads the whole inventory }
const S0 = coneFlags.length, V0 = S0 + coneStates.length, I0 = V0 + coneVis.length;
// The tracked flags, object states and visibilities are read through one shared object each, with a getter and setter
// per tracked name in front of the base engine's values: the getter notes the read and answers from the state the
// engine was made from (CUR, set by materialize; engines are used one at a time), the setter notes the write and puts
// the value on the engine's own table, as a plain write would.
let CUR = null;
function recorders(names, base, off, value) {
  const o = Object.create(base);
  names.forEach((name, i) => Object.defineProperty(o, name, {
    enumerable: true, configurable: true,
    get() { if (REC !== null) REC.r.add(off + i); return value(CUR, i); },
    set(v) { if (REC !== null) REC.w.add(off + i); Object.defineProperty(this, name, { value: v, writable: true, enumerable: true, configurable: true }); },
  }));
  return o;
}
const INV_REC = {
  get(raw, k) {
    if (REC !== null) {
      if (k === 'includes' || k === 'indexOf') return (it, ...more) => { const i = coneItemBit.get(it); if (i !== undefined) REC.r.add(I0 + i); return raw[k](it, ...more); };
      if (k === 'push') return (...its) => { for (const it of its) { const i = coneItemBit.get(it); if (i !== undefined) REC.w.add(I0 + i); } return raw.push(...its); };
      // the engine's filters remove items by id (remove_item, a combination that uses its items up): each item the
      // test turns away is written, held or not; the items it keeps stay as they were
      if (k === 'filter') return (cb) => { REC.filt = true; for (const [it, i] of coneItemBit) if (!cb(it)) REC.w.add(I0 + i); return raw.filter(cb); };
      REC.ai = true;   // anything else (length, an index, a filter, a loop) reads the whole inventory
    }
    return raw[k];
  },
  set(raw, k, v) {
    if (REC !== null) { REC.ai = true; for (const it of [raw[k], v]) { const i = coneItemBit.get(it); if (i !== undefined) REC.w.add(I0 + i); } }
    raw[k] = v; return true;
  },
};
const recI = new Interner(), RECS = [];
/** Whether a move that ran from template t (the state it started in) into engine c changed something every move reads:
 *  the room, the Back target, a dialogue or keypad left open, a solved widget, an event, a guard of a retired variable;
 *  or swapped a whole table the recorders can't follow. Such a move is never reused, and nothing is reused after it. */
function changesAll(c, t, guardsMoved) {
  if (guardsMoved || c._currentViewId !== t.view || ((VIEWBACK.has(c._currentViewId) && c.viewHistory.at(-1)) || '') !== t.back) return true;
  if (c._dialoguePrompt || c._activeWidgetId) return true;
  if (Object.keys(c.solvedWidgets || {}).filter((k) => c.solvedWidgets[k]).length !== Object.keys(t.solved).length) return true;
  for (let i = 0; i < EV_REL.length; i++) if (evCode(c, i) !== t.ev[i]) return true;
  return Object.getPrototypeOf(c.flags) !== ACC_F || Object.getPrototypeOf(c.objectStates) !== ACC_S || Object.getPrototypeOf(c.objectVisibility) !== ACC_V;
}
/** The record id of a move's reads and writes. */
function recordOf(rw) {
  const r = [...rw.r].sort((a, b) => a - b), w = [...rw.w].sort((a, b) => a - b);
  const key = r.join(',') + '|' + w.join(',') + '|' + (rw.ai ? 1 : 0);
  const before = recI.vals.length, id = recI.id(key);
  if (id === before) RECS[id] = { r: new Set(r), w, ai: rw.ai, wi: w.some((x) => x >= I0) };
  return id;
}
const indepMemo = new Map();
/** Whether two recorded moves commute: neither writes what the other reads or writes. */
function indep(a, b) {
  const k = a < b ? a * 1048576 + b : b * 1048576 + a;
  let v = indepMemo.get(k);
  if (v === undefined) {
    const A = RECS[a], B = RECS[b];
    v = !(A.ai && B.wi) && !(B.ai && A.wi) && !A.w.some((x) => B.r.has(x) || B.w.includes(x)) && !B.w.some((x) => A.r.has(x));
    indepMemo.set(k, v);
  }
  return v;
}

// Engines are built from a prototype holding the base engine's fields (adventure, tables, settings), so making one per
// action costs only the few fields that differ. The journal is display-only, so it is switched off.
base.journalLog = null;
const proto = Object.create(AdventureEngine.prototype); Object.assign(proto, base);
const baseFlags = { ...base.flags }, baseStates = { ...base.objectStates }, baseVis = { ...base.objectVisibility };
const ACC_F = POR ? recorders(coneFlags, baseFlags, 0, (t, i) => t.f[i]) : null;
const ACC_S = POR ? recorders(coneStates, baseStates, S0, (t, i) => t.s[i]) : null;
const ACC_V = POR ? recorders(coneVis, baseVis, V0, (t, i) => !!t.v[i]) : null;
const cyclePhase = (id) => ((adventure.cycles || []).find((c) => c.id === id)?.phases?.[0]?.id ?? '');
const pursuerJson = JSON.stringify(base.pursuerState || {});
/** What a state's engines share: built once per state; each action's engine reads through it (prototype chains), so
 * making one copies nothing but the few fields an action replaces. */
const pursuerEmpty = pursuerJson === '{}';
const baseFired = [...(base.eventsFired || [])], baseActive = [...(base.eventsActive || [])];
function template({ view, back, f, s, v, inv, dlg, aw, solved, meters, fc, sc, ev }) {
  const flags = Object.create(baseFlags), objectStates = Object.create(baseStates), objectVisibility = Object.create(baseVis);
  coneFlags.forEach((n, i) => { flags[n] = f[i]; });
  coneStates.forEach((n, i) => { objectStates[n] = s[i]; });
  coneVis.forEach((n, i) => { objectVisibility[n] = !!v[i]; });
  // under the partial-order reduction a move's engine reads the state through recorders (see "partial-order reduction")
  const P = POR ? { flagsP: ACC_F, statesP: ACC_S, visP: ACC_V, f, s, v } : null;
  return { view, back, flags, objectStates, objectVisibility, fc, sc, inv, dlg, aw, ev, ...P, solved: Object.fromEntries(solved.map(id => [id, true])), meters: Object.fromEntries(METERS.map((m, i) => [m, meters[i] ?? 0])) };
}
function materialize(t) {
  const e = Object.create(proto);
  if (POR) {
    CUR = t;
    e.flags = Object.create(t.flagsP); e.objectStates = Object.create(t.statesP); e.objectVisibility = Object.create(t.visP);
    e.inventory = e._porInv = new Proxy(t.inv.slice(), INV_REC);
  } else {
    e.flags = Object.create(t.flags); e.objectStates = Object.create(t.objectStates); e.objectVisibility = Object.create(t.objectVisibility);
    e.inventory = t.inv.slice();
  }
  e._currentViewId = t.view; e.viewHistory = t.back ? [t.back] : [];
  e.objectAnimations = {}; e.objectPositions = {}; e.objectFlips = {}; e._objectMoves = []; e._gameOver = null; e._messages = []; e._pendingSounds = []; e._noiseLevel = 0; e._characterOverride = null; e.equippedItems = new Map();
  e._dialoguePrompt = t.dlg ? t.dlg[0] : null; e._dialogueChoices = t.dlg ? t.dlg[1] : [];
  e._activeWidgetId = t.aw || null; e.widgetAttempts = {}; e.solvedWidgets = { ...t.solved };
  // meters from the state; cycles always on their in-breath (the player can wait for it); no patrols, pursuers or checkpoints
  // (--ignore-meters: they hold their starting values, so a meter_above gate reads them full, never 0)
  e.meterValues = ignoreMeters ? { ...METER_START } : { ...t.meters }; e.meterEmptied = new Set();
  e.pursuerState = pursuerEmpty ? {} : JSON.parse(pursuerJson); e._checkpoint = null; e.patrolsEnabled = false;
  e.getCyclePhase = cyclePhase;
  e._closeupImage = null; e._closeupLayers = [];
  if (EVENTS.length) {
    e.eventsFired = new Set(baseFired); e.eventsActive = new Set(baseActive);
    for (let i = 0; i < EV_REL.length; i++) {
      const id = EV_REL[i].id;
      if (t.ev[i] & 1) e.eventsFired.add(id); else e.eventsFired.delete(id);
      if (t.ev[i] & 2) e.eventsActive.add(id); else e.eventsActive.delete(id);
    }
  }
  return e;
}
// The relevant interactions per object, worked out once (labels included).
const OBJ_VERBS = new Map(), OBJ_USES = new Map(), COMBOS = new Set();
for (const k of relevant) {
  if (k.startsWith('+')) { const [a, b] = k.slice(1).split('+'); COMBOS.add(a + '+' + b); COMBOS.add(b + '+' + a); continue; }
  const [o, v, it] = k.split('|');
  if (v === undefined || k.startsWith('#') || k.startsWith('!')) continue;
  if (v === 'use_item') { if (!OBJ_USES.has(o)) OBJ_USES.set(o, new Map()); OBJ_USES.get(o).set(it, `USE ${it} ON ${o}`); }
  else if (['look', 'move', 'hand', 'talk'].includes(v) && !it) { if (!OBJ_VERBS.has(o)) OBJ_VERBS.set(o, []); OBJ_VERBS.get(o).push([v, `${v.toUpperCase()} ${o}`]); }
}
for (const l of OBJ_VERBS.values()) l.sort((x, y) => ['look', 'move', 'hand', 'talk'].indexOf(x[0]) - ['look', 'move', 'hand', 'talk'].indexOf(y[0]));
const ZONE_SPOTS = new Map();   // walk area -> its zoneSpots(), worked out once
function actions(e) {
  const out = [];
  if (e._activeWidgetId) {
    // The player either knows the code or doesn't: try the solution, one wrong entry, and walking away.
    const w = WIDGETS[e._activeWidgetId]; const sol = widgetSolution(w);
    const clue = CLUE.get(w.id);
    if (!clue || e.flags[clue[0]] === clue[1]) out.push([`ENTER ${w.id} = ${sol.join(',')}`, x => x.submitWidget(sol)]);
    out.push([`ENTER ${w.id} = (wrong)`, x => x.submitWidget(sol.map((_, i) => (i === 0 ? '__wrong__' : sol[i])))]);
    out.push([`CLOSE ${w.id}`, x => x.closeWidget()]);
    return out;
  }
  if (e._dialoguePrompt) {
    // the choices offered now (a choice's `when` is checked as the dialogue shows): selectDialogueChoice counts in these
    e.getDialogue().choices.forEach((ch, i) => out.push([`CHOOSE "${ch.label}"`, x => x.selectDialogueChoice(i)]));
    out.push(['DISMISS dialogue', x => x.dismissDialogue()]);
    return out;
  }
  for (const o of e.getVisibleObjects()) {
    const verbs = OBJ_VERBS.get(o.id);
    if (verbs) for (const [v, label] of verbs) out.push([label, x => x.interact(o.id, v)]);
    const uses = OBJ_USES.get(o.id);
    if (uses) for (const it of e.inventory) { const label = uses.get(it); if (label) out.push([label, x => x.interact(o.id, 'use_item', it)]); }
  }
  const inv = [...e.inventory];   // (a copy: the moves below must not read this engine's inventory when they run)
  for (let i = 0; i < inv.length; i++) {
    const a = inv[i];
    if (relevant.has('#' + a)) out.push([`EXAMINE ${a}`, x => x.examineItem(a, 'look')]);
    for (let j = i + 1; j < inv.length; j++) { const b = inv[j]; if (COMBOS.has(a + '+' + b)) out.push([`COMBINE ${a} + ${b}`, x => x.combineItems(a, b)]); }
  }
  if (e.canGoBack() && VIEWBACK.has(e._currentViewId)) out.push(['BACK', x => x.navigateBack()]);
  if (ZONE_VIEWS.has(e._currentViewId) && relevant.has('^' + e._currentViewId)) {
    const area = e.getWalkArea();
    let spots = area && ZONE_SPOTS.get(area);
    if (area && !spots) { spots = e.zoneSpots(); ZONE_SPOTS.set(area, spots); }
    for (const sp of spots || []) out.push([`STAND ${sp.label} AT ${sp.x},${sp.y}`, x => x.setCharacterPosition({ x: sp.x, y: sp.y })]);
  }
  for (const a of e.getActions ? e.getActions() : []) if (relevant.has('!' + a.id)) out.push([`ACTION ${a.id}`, x => x.runAction(a.id)]);
  return out;
}

// ---- storage ----------------------------------------------------------------
// Growable typed arrays and byte arenas with open-addressing hash tables: no per-state JS objects at all.
class Vec {
  constructor(T, n = 1 << 12) { this.T = T; this.a = new T(n); this.n = 0; }
  push(x) { if (this.n === this.a.length) this.reserve(this.n + 1); this.a[this.n++] = x; }
  reserve(m) { if (m <= this.a.length) return; const b = new this.T(Math.max(m, Math.ceil(this.a.length * 1.5))); b.set(this.a); this.a = b; }
}
const CHUNK = 1 << 24;
/** One layer's visited set: the states' bytes, their global ids, and a hash index over them. */
class LayerStore {
  constructor() {
    this.chunks = []; this.pos = CHUNK;
    this.start = new Vec(Float64Array); this.len = new Vec(Uint16Array); this.hash = new Vec(Uint32Array); this.gid = new Vec(Int32Array);
    this.table = new Int32Array(1 << 10); this.mask = this.table.length - 1;
  }
  get size() { return this.gid.n; }
  static hashOf(buf, n) { let h = 0x811c9dc5; for (let i = 0; i < n; i++) h = Math.imul(h ^ buf[i], 0x01000193); h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); return (h ^ (h >>> 12)) >>> 0; }
  bytes(i) { const st = this.start.a[i]; return [this.chunks[Math.floor(st / CHUNK)], st % CHUNK]; }
  same(i, buf, n) {
    if (this.len.a[i] !== n) return false;
    const [c, o] = this.bytes(i);
    for (let k = 0; k < n; k++) if (c[o + k] !== buf[k]) return false;
    return true;
  }
  /** The local index of this state, or -1 after adding it as local index `size - 1` with global id `g`. */
  find(buf, n, g) {
    const h = LayerStore.hashOf(buf, n);
    let i = h & this.mask;
    for (let t; (t = this.table[i]) !== 0; i = (i + 1) & this.mask) if (this.hash.a[t - 1] === h && this.same(t - 1, buf, n)) return t - 1;
    if (this.pos + n > CHUNK) { this.chunks.push(new Uint8Array(CHUNK)); this.pos = 0; }
    this.chunks.at(-1).set(buf.subarray(0, n), this.pos);
    this.start.push((this.chunks.length - 1) * CHUNK + this.pos); this.pos += n;
    this.len.push(n); this.hash.push(h); this.gid.push(g);
    this.table[i] = this.gid.n;
    if (this.gid.n * 2 > this.table.length) {
      const t = new Int32Array(this.table.length * 2), m = t.length - 1;
      for (let k = 0; k < this.gid.n; k++) { let j = this.hash.a[k] & m; while (t[j] !== 0) j = (j + 1) & m; t[j] = k + 1; }
      this.table = t; this.mask = m;
    }
    return -1;
  }
  get bytesUsed() { return this.chunks.length * CHUNK + this.start.a.byteLength + this.len.a.byteLength + this.hash.a.byteLength + this.gid.a.byteLength + this.table.byteLength; }
}

// ---- one-way variables (the layers) ------------------------------------------
// A variable is one-way if the game can only ever move it one way: a flag or object state only ever set to one value,
// an object only ever shown (or only hidden), an item only ever gained (or only ever lost). Its "done" bit can then go
// from 0 to 1 but never back, so the number of done bits never falls along any move. The search expands states in
// order of that number (layer by layer), and once a layer is finished no move can ever lead back into it, so its
// visited set (all its states' bytes and their hash index) is freed. The graph and the result are exactly those of a
// plain search: every state is still found once and expanded once, only sooner forgotten. The static scan below only
// proposes candidates; every single move is checked, and if one ever clears a done bit the search starts over without
// that variable (so a wrong guess costs time, never exactness).
function oneWayCandidates() {
  const flagVals = new Map(), stateVals = new Map(), visDir = new Map(), itemDir = new Map();
  const note = (m, k, v) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(v); };
  const walk = (x) => {
    if (Array.isArray(x)) { for (const y of x) walk(y); return; }
    if (!x || typeof x !== 'object') return;
    switch (x.type) {
      case 'set_flag': if (x.flag) note(flagVals, x.flag, x.value ?? 'true'); break;
      case 'set_state': if (x.object && x.state) note(stateVals, x.object, x.state); break;
      case 'show_object': case 'play_animation': if (x.object) note(visDir, x.object, 1); break;
      case 'hide_object': if (x.object) note(visDir, x.object, 0); break;
      case 'move_object': if (x.object && x.hide_at_end) note(visDir, x.object, 0); break;
      case 'add_item': if (x.item) note(itemDir, x.item, 1); break;
      case 'remove_item': if (x.item) note(itemDir, x.item, 0); break;
      case 'transform_item': if (x.item) note(itemDir, x.item, 0); if (x.into) note(itemDir, x.into, 1); break;
    }
    for (const [k, y] of Object.entries(x)) if (k !== 'dev_skip' && k !== 'passwords' && y && typeof y === 'object') walk(y);
  };
  walk(adventure);
  for (const c of adventure.combinations || []) { note(itemDir, c.result, 1); if (c.consumes) for (const i of c.items) note(itemDir, i, 0); }
  const out = [];
  // `fast`: the same test read off the state's codes (see layerOfCodes in search()): k 0 a flag's code, 1 an object
  // state's code, 2 a visibility bit, 3 an item bit; equal to `c` when done
  for (const [i, f] of coneFlags.entries()) { const vs = flagVals.get(f); if (vs?.size === 1) { const v = [...vs][0]; out.push({ name: 'flag:' + f, done: (e) => e.flags[f] === v, fast: { k: 0, i, c: flagI[i].id(v) } }); } }
  for (const [i, o] of coneStates.entries()) { const vs = stateVals.get(o); if (vs?.size === 1) { const v = [...vs][0]; out.push({ name: 'state:' + o, done: (e) => e.objectStates[o] === v, fast: { k: 1, i, c: stateI[i].id(v) } }); } }
  for (const [i, o] of coneVis.entries()) { const d = visDir.get(o); if (d?.size === 1) { const show = d.has(1); out.push({ name: 'vis:' + o, done: (e) => (e.objectVisibility[o] !== false) === show, fast: { k: 2, i, c: show ? 1 : 0 } }); } }
  for (const it of coneItems) { const d = itemDir.get(it); if (d?.size === 1) { const gain = d.has(1); out.push({ name: 'item:' + it, done: (e) => e.inventory.includes(it) === gain, fast: { k: 3, i: coneItemBit.get(it), c: gain ? 1 : 0 } }); } }
  // tests only: force a flag in as one-way (to check that a wrong guess is caught and dropped)
  const force = process.env.SOFTLOCK_TEST_FORCE_ONE_WAY;
  if (force) { const [f, v] = force.slice(5).split('='); out.unshift({ name: 'flag:' + f, done: (e) => e.flags[f] === v }); }
  return out;
}

// ---- --profile: which variables make the states --------------------------------------------------------------------
// Every stored state's variables as codes: the distinct values of each (and how evenly they split, in bits), and a
// sample of whole states for the pairs: two variables that move independently multiply the states (a day clock and a
// schedule), two that move together don't.
const PVARS = PROFILE ? ['view', 'back target', ...coneFlags.map((f) => 'flag:' + f), ...coneStates.map((o) => 'state:' + o), ...coneVis.map((o) => 'shown:' + o),
  ...coneItemList.map((i) => 'item:' + i), 'dialogue', 'keypad', 'solved widgets', ...METERS.map((m) => 'meter:' + m), ...EV_REL.map((ev) => 'event:' + ev.id)] : [];
const PSAMPLE = 50000;
const newProfile = () => ({ counts: PVARS.map(() => new Map()), n: 0, sample: [], rng: 12345 });
function profileAdd(P, v) {
  const codes = new Int32Array(PVARS.length);
  let k = 0;
  codes[k++] = viewI.id(v.view); codes[k++] = viewI.id(v.back);
  for (const c of v.fc) codes[k++] = c;
  for (const c of v.sc) codes[k++] = c;
  for (const b of v.v) codes[k++] = b;
  const inv = new Set(v.inv); for (const it of coneItemList) codes[k++] = inv.has(it) ? 1 : 0;
  codes[k++] = v.dc; codes[k++] = v.awc; codes[k++] = v.svc;
  for (const c of v.mc) codes[k++] = c;
  for (const c of v.ev) codes[k++] = c;
  for (let i = 0; i < codes.length; i++) { const m = P.counts[i]; m.set(codes[i], (m.get(codes[i]) || 0) + 1); }
  P.n++;
  if (P.sample.length < PSAMPLE) P.sample.push(codes);
  else { P.rng = (Math.imul(P.rng, 1103515245) + 12345) >>> 0; const j = P.rng % P.n; if (j < PSAMPLE) P.sample[j] = codes; }   // (a fixed seed: the same run, the same sample)
}
/** { states, top: [{name, values, bits}], pairs: [{a, b, combinations, values: [va, vb]}], all: {name: {values, bits}} } */
function profileOf(P) {
  const bits = (m) => { let h = 0; for (const c of m.values()) { const p = c / P.n; h -= p * Math.log2(p); } return Math.round(h * 100) / 100; };
  const vars = PVARS.map((name, i) => ({ name, i, values: P.counts[i].size, bits: bits(P.counts[i]) }));
  const all = Object.fromEntries(vars.map((x) => [x.name, { values: x.values, bits: x.bits }]));
  const top = vars.filter((x) => x.values > 1).sort((a, b) => b.values - a.values || b.bits - a.bits).slice(0, 10).map(({ name, values, bits: b }) => ({ name, values, bits: b }));
  // pairs: among the 12 variables that carry the most information, those whose combinations most outnumber either alone
  const cand = vars.filter((x) => x.values > 1).sort((a, b) => b.bits - a.bits || b.values - a.values).slice(0, 12);
  const inSample = (i) => new Set(P.sample.map((s) => s[i])).size;
  const pairs = [];
  for (let a = 0; a < cand.length; a++) for (let b = a + 1; b < cand.length; b++) {
    const seen = new Set(); for (const s of P.sample) seen.add(s[cand[a].i] * 67108864 + s[cand[b].i]);
    const most = Math.max(inSample(cand[a].i), inSample(cand[b].i));
    if (seen.size > most) pairs.push({ a: cand[a].name, b: cand[b].name, combinations: seen.size, values: [cand[a].values, cand[b].values], factor: Math.round((seen.size / most) * 100) / 100 });
  }
  pairs.sort((x, y) => y.factor - x.factor || y.combinations - x.combinations);
  return { states: P.n, sample: P.sample.length, top, pairs: pairs.slice(0, 5), all };
}
function printProfile(p) {
  console.log(`\nprofile (${p.states.toLocaleString()} stored states): the variables with the most distinct values`);
  const w = Math.max(8, ...p.top.map((x) => x.name.length));
  for (const x of p.top) console.log(`  ${x.name.padEnd(w)}  ${String(x.values).padStart(5)} values, ${x.bits.toFixed(2)} bits`);
  if (!p.top.length) console.log('  (every variable holds one value)');
  if (p.pairs.length) {
    console.log(`pairs that multiply most (in a sample of ${p.sample.toLocaleString()} states):`);
    for (const x of p.pairs) console.log(`  ${x.a} × ${x.b}: ${x.combinations} combinations of ${x.values[0]} × ${x.values[1]} values (${x.factor}× either alone)`);
  }
}
/** Lines comparing two --profile results (an older summary's and this one's): which variables grew. */
function compareProfiles(old, now, indent = '  ') {
  if (!old) return [`${indent}(the older summary has no profile: run it with --profile)`];
  const out = [`${indent}states ${old.states.toLocaleString()} → ${now.states.toLocaleString()} (${(now.states / Math.max(1, old.states)).toFixed(2)}×)`];
  const rows = [];
  for (const name of new Set([...Object.keys(old.all), ...Object.keys(now.all)])) {
    const a = old.all[name]?.values ?? 0, b = now.all[name]?.values ?? 0;
    if (a !== b) rows.push({ name, a, b, g: a ? b / a : Infinity });
  }
  rows.sort((x, y) => y.g - x.g || y.b - x.b);
  const grew = rows.filter((r) => r.b > r.a), shrank = rows.filter((r) => r.b < r.a);
  for (const r of grew.slice(0, 10)) out.push(`${indent}grew: ${r.name}: ${r.a ? `${r.a} → ${r.b} values` : `new in the state (${r.b} values)`}`);
  if (grew.length > 10) out.push(`${indent}… and ${grew.length - 10} more grew`);
  for (const r of shrank.slice(0, 5)) out.push(`${indent}shrank: ${r.name}: ${r.a} → ${r.b ? `${r.b} values` : 'no longer in the state'}`);
  if (!grew.length && !shrank.length) out.push(`${indent}no variable changed its number of values`);
  return out;
}

// ---- --emit-skip: the state every route reaches the goal in ----------------------------------------------------------
const newEmit = () => ({ n: 0, vals: new Map(), retired: new Set() });
function emitAdd(E, e, v) {
  E.n++;
  const ret = RET.candidates.length ? new Set(RET.retired(e).map((c) => (c.kind === 'f' ? 'flag:' : c.kind === 's' ? 'state:' : 'item:') + c.name)) : null;
  const note = (name, val) => {
    if (ret && ret.has(name)) { E.retired.add(name); return; }
    (E.vals.get(name) || E.vals.set(name, new Set()).get(name)).add(JSON.stringify(val ?? null));
  };
  note('view', v.view);
  coneFlags.forEach((f, i) => note('flag:' + f, v.f[i]));
  coneStates.forEach((o, i) => note('state:' + o, v.s[i]));
  coneVis.forEach((o, i) => note('shown:' + o, !!v.v[i]));
  const inv = new Set(v.inv); coneItemList.forEach((it) => note('item:' + it, inv.has(it)));
  METERS.forEach((m, i) => note('meter:' + m, v.meters[i]));
}
/** The effect that sets a variable to a value in a fresh game (null: the fresh game already has it; undefined: no effect can). */
function effectFor(name, val, fresh) {
  const k = name.indexOf(':'), kind = k < 0 ? name : name.slice(0, k), id = name.slice(k + 1);
  switch (kind) {
    case 'view': return fresh._currentViewId === val ? null : { type: 'set_view', view: val };
    case 'flag': return fresh.flags[id] === val ? null : val === null ? undefined : { type: 'set_flag', flag: id, value: val };
    case 'state': return fresh.objectStates[id] === val ? null : val === null ? undefined : { type: 'set_state', object: id, state: val };
    case 'shown': return (fresh.objectVisibility[id] !== false) === val ? null : { type: val ? 'show_object' : 'hide_object', object: id };
    case 'item': return fresh.inventory.includes(id) === val ? null : { type: val ? 'add_item' : 'remove_item', item: id };
    case 'meter': return (fresh.meterValues?.[id] ?? 0) === val ? null : { type: 'meter_set', meter: id, amount: val };
    default: return undefined;
  }
}
/** The --emit-skip report: { skip: {label, effects}, varies, retired, folded, outside, unsettable, states }. */
function emitSkipOf(E, route) {
  const fresh = newEngine();
  const effects = [], varies = [], unsettable = [];
  let viewEff = null;
  for (const [name, set] of [...E.vals].sort(([a], [b]) => a.localeCompare(b))) {
    if (E.retired.has(name)) continue;
    const vals = [...set].map((s) => JSON.parse(s));
    if (vals.length > 1) { varies.push({ name, values: vals.slice(0, 6) }); continue; }
    const eff = effectFor(name, vals[0], fresh);
    if (eff === undefined) unsettable.push({ name, value: vals[0] });
    else if (eff && eff.type === 'set_view') viewEff = eff;
    else if (eff) effects.push(eff);
  }
  // what the search doesn't keep: the shortest route's own values, for flags, object states and items it never tracked
  const outside = [];
  if (route) {
    const e = replayRoute(route);
    if (e) {
      const tracked = new Set(E.vals.keys());
      const cand = [...Object.keys(e.flags).filter((f) => !FOLDED.has(f)).map((f) => ['flag:' + f, e.flags[f]]),
        ...Object.keys(e.objectStates).map((o) => ['state:' + o, e.objectStates[o]]),
        ...[...new Set([...e.inventory, ...fresh.inventory])].map((i) => ['item:' + i, e.inventory.includes(i)])];
      for (const [name, val] of cand.sort(([a], [b]) => a.localeCompare(b))) {
        if (tracked.has(name) || E.retired.has(name)) continue;
        const eff = effectFor(name, val ?? null, fresh);
        if (eff) outside.push({ name, value: val, effect: eff });
      }
    }
  }
  return { states: E.n, skip: { label: emitSkipLabel, effects: viewEff ? [...effects, viewEff] : effects }, varies, retired: [...E.retired].sort(),
    folded: [...FOLDED.keys()], outside, unsettable };
}
function printEmitSkip(r) {
  console.log(`\ndev_skip "${r.skip.label}": the tracked variables that hold one value in ${r.states === 1 ? 'the one state' : `all ${r.states.toLocaleString()} states`} where the goal is first met`);
  // (one effect a line, ready to paste into setting.dev_skip, or into the generator that writes it)
  console.log(`  {\n    "label": ${JSON.stringify(r.skip.label)},\n    "effects": [\n${r.skip.effects.map((x) => '      ' + JSON.stringify(x)).join(',\n')}\n    ]\n  }`);
  if (r.varies.length) console.log(`  left out, route-specific (different on different routes): ${r.varies.map((x) => `${x.name} (${x.values.map((v) => JSON.stringify(v)).join(', ')})`).join('; ')}`);
  if (r.retired.length) console.log(`  left out, retired (nothing reads them any more, so the search doesn't keep their value): ${r.retired.join(', ')}`);
  if (r.folded.length) console.log(`  left out, first-time flags (folded: the search counts them as said): ${r.folded.join(', ')}`);
  if (r.unsettable.length) console.log(`  left out, no effect can set them back: ${r.unsettable.map((x) => `${x.name} (${JSON.stringify(x.value)})`).join(', ')}`);
  if (r.outside.length) {
    console.log(`  left out, outside the search (the goal doesn't depend on them, so only the shortest route's values are known; add the ones the next segment needs):`);
    for (const x of r.outside) console.log(`    ${JSON.stringify(x.effect)}`);
  }
}
/** The move with this label in engine e. A combination is the same either way round: the search keeps the inventory
 *  sorted, a replayed game keeps it in the order things were picked up (so the route's "COMBINE a + b" may be offered
 *  there as "COMBINE b + a"). */
function findAction(e, label) {
  const all = actions(e), hit = all.find(([l]) => l === label);
  if (hit || !label.startsWith('COMBINE ')) return hit;
  const [a, b] = label.slice(8).split(' + ');
  return all.find(([l]) => l === `COMBINE ${b} + ${a}`);
}
/** A fresh engine (the search's start) that has played these route labels, or null if the replay can't follow them. */
function replayRoute(labels) {
  const e = startEngine();
  e.getCyclePhase = cyclePhase;
  for (const label of labels) {
    const act = findAction(e, label);
    if (!act) return null;
    e._messages = [];
    act[1](e);
  }
  return e;
}
/** The route as tools/playthrough route.json steps; unknown: the labels play.cjs has no step for. */
function routeSteps(labels) {
  const steps = [], unknown = [];
  for (const l of labels) {
    let m;
    if ((m = l.match(/^(LOOK|MOVE|HAND|TALK) (\S+)$/))) steps.push({ do: 'interact', obj: m[2], verb: m[1].toLowerCase() });
    else if ((m = l.match(/^USE (\S+) ON (\S+)$/))) steps.push({ do: 'interact', obj: m[2], verb: 'use_item', item: m[1] });
    else if ((m = l.match(/^COMBINE (\S+) \+ (\S+)$/))) steps.push({ do: 'combine', a: m[1], b: m[2] });
    else if ((m = l.match(/^EXAMINE (\S+)$/))) steps.push({ do: 'examine', item: m[1] });
    else if (l === 'BACK') steps.push({ do: 'back' });
    else if ((m = l.match(/^CHOOSE "(.*)"$/s))) steps.push({ do: 'choose', label: m[1] });
    else if ((m = l.match(/^ENTER (\S+) = /)) && !l.endsWith('(wrong)') && WIDGETS[m[1]]) steps.push({ do: 'keypad', keys: widgetSolution(WIDGETS[m[1]]) });
    else if ((m = l.match(/^CLOSE (\S+)$/))) steps.push({ do: 'closewidget' });
    else if ((m = l.match(/^STAND .* AT (-?\d+),(-?\d+)$/))) steps.push({ do: 'walk', to: [+m[1], +m[2]] });
    else { unknown.push(l); steps.push({ do: 'note', text: `(no route step for "${l}": take it by hand)` }); }
  }
  return { steps, unknown };
}

// ---- the search ----------------------------------------------------------------
const useLayers = !args.includes('--no-layers');
// Dialogues and keypads: a dialogue (or keypad) the player opens is a state he can always leave (DISMISS, CLOSE), so it
// can reach the goal exactly when the state he leaves it in can, and if it is soft-locked, that state is too (a
// soft-lock's every successor is soft-locked). So the search doesn't keep it: a move that opens one goes on at once
// into each choice (and leaving it), as one longer move that counts every click toward the shortest win. A dialogue
// that opens itself again, or a chain of eight, is kept as a state. Exact: whether each kept state can reach the goal,
// the soft-locks (as states left in) and the deaths are the same, with far fewer states (often most of them were a
// conversation in progress). --no-inline keeps them all.
const INLINE = !args.includes('--no-inline');
const progressEvery = +arg('--progress', 1000000);
class NotOneWay extends Error { constructor(v) { super(v.name); this.v = v; } }

function search(oneWay) {
  const t0 = Date.now();
  const W = oneWay.length;
  /** The layer of an engine: how many one-way variables are done. With `was` (the parent's done bits), also checks no bit cleared. */
  const layerOf = (e, into, was) => {
    let L = 0;
    for (let i = 0; i < W; i++) {
      const d = oneWay[i].done(e) ? 1 : 0;
      if (was && was[i] && !d) throw new NotOneWay(oneWay[i]);
      if (into) into[i] = d;
      L += d;
    }
    return L;
  };
  const pBits = new Uint8Array(W);
  // The same layer read off codes instead of the engine (exact: the codes are the state's own, made from the same
  // engine; reading the engine went through the recorders' getters and was the search's hottest spot): `fc`, `sc` the
  // flag and object-state codes, `bits(k, i)` a visibility (k 2) or item (k 3) bit. Used when every candidate has one.
  const FAST = W > 0 && oneWay.every((w) => w.fast);
  const layerOfCodes = (fc, sc, bits, into, was) => {
    let L = 0;
    for (let i = 0; i < W; i++) {
      const { k, i: j, c } = oneWay[i].fast;
      const d = (k === 0 ? fc[j] : k === 1 ? sc[j] : bits(k, j)) === c ? 1 : 0;
      if (was && was[i] && !d) throw new NotOneWay(oneWay[i]);
      if (into) into[i] = d;
      L += d;
    }
    return L;
  };
  /** The layer of the state encodeTo just wrote into buf (with `was`: checks no done bit cleared). */
  const layerOfBuf = (buf, was) => layerOfCodes(fcodes, scodes, (k, j) => k === 2 ? (buf[encVis + (j >> 3)] >> (j & 7)) & 1 : (buf[encInv + (j >> 3)] >> (j & 7)) & 1, null, was);
  // per state, global: how it was first reached (shortest), its distance, its edges
  const parent = new Vec(Int32Array), via = new Vec(Int32Array), dist = new Vec(Int32Array), mark = new Vec(Uint8Array);
  const estart = new Vec(Float64Array), elen = new Vec(Uint16Array), edges = new Vec(Int32Array, 1 << 16);
  const TERMINAL = 1, EXPANDED = 2;
  const labelI = new Interner(); labelI.id('');
  const layers = [];            // layer number -> LayerStore (null once finished and freed)
  const layerMask = [];         // a mask of each state's done bits is only kept while its layer is open
  const seen = { views: new Set(), items: new Set(), flags: coneFlags.map(() => new Set()), facts: new Uint8Array(goalFacts?.length || 0) };
  // partial-order reduction (see "partial-order reduction" above). Per state: the move that first reached it (its
  // record, its action, and which branch: a move that opens a conversation goes on into each choice; -1 when it can't
  // be reused), and what each of its own moves did: the move's action and record, and per branch its label and the
  // state it led to (-1: back to this state).
  const arrRec = new Vec(Int32Array), arrAct = new Vec(Int32Array), arrBr = new Vec(Int32Array), exStart = new Vec(Float64Array), exLen = new Vec(Uint16Array);
  const exAct = new Vec(Int32Array, 1 << 16), exRec = new Vec(Int32Array, 1 << 16), exB0 = new Vec(Float64Array, 1 << 16), exBn = new Vec(Uint16Array, 1 << 16);
  const brLab = new Vec(Int32Array, 1 << 16), brTgt = new Vec(Int32Array, 1 << 16);
  const actI = new Interner(), labLen = [];
  const lenOf = (lab) => (labLen[lab] ??= labelI.vals[lab].split('\n').length);
  let porSkipped = 0, porChecked = 0, moves = 0;
  const newState = (par, label, d, term) => {
    parent.push(par); via.push(labelI.id(label)); dist.push(d); mark.push(term ? TERMINAL : 0); estart.push(0); elen.push(0);
    if (POR) { arrRec.push(-1); arrAct.push(-1); arrBr.push(-1); exStart.push(0); exLen.push(0); }
    return parent.n - 1;
  };
  /** The state move `act` (branch `lab`) led to from expanded state q, as recorded; -2 if it isn't recorded. */
  const resultOf = (q, act, lab) => {
    for (let k = exStart.a[q], k2 = k + exLen.a[q]; k < k2; k++) if (exAct.a[k] === act) {
      for (let b = exB0.a[k], b2 = b + exBn.a[k]; b < b2; b++) if (brLab.a[b] === lab) return brTgt.a[b] === -1 ? q : brTgt.a[b];
      return -2;
    }
    return -2;
  };
  const scratch = new Uint8Array(65536), inlineBuf = new Uint8Array(65536);
  let peakLayerBytes = 0, maxLayer = 0, total = 0, liveStates = 0, peakLive = 0;
  const prof = PROFILE ? newProfile() : null, emit = emitSkipLabel ? newEmit() : null;
  const intern = (e, n, par, label, d, term, L) => {
    if (L > maxLayer) maxLayer = L;
    if (layers[L] === null) throw new Error(`internal: a move led back into finished layer ${L}`);
    const st = (layers[L] ||= new LayerStore());
    const g = parent.n;
    const local = st.find(scratch, n, g);
    if (local >= 0) {
      const id = st.gid.a[local];
      if (d < dist.a[id] && !(mark.a[id] & EXPANDED)) {
        dist.a[id] = d; parent.a[id] = par; via.a[id] = labelI.id(label); if (POR) arrRec.a[id] = -1;   // (set again once the move is recorded)
        if (!(mark.a[id] & TERMINAL)) pending(L, local, d);
      }
      return id;
    }
    newState(par, label, d, term); total++; liveStates++; if (liveStates > peakLive) peakLive = liveStates;
    const v = unpackBytes(scratch, 0); seen.views.add(v.view); v.inv.forEach(i => seen.items.add(i)); v.f.forEach((x, j) => seen.flags[j].add(x));
    if (goalFacts) goalFacts.forEach((f, j) => { if (!seen.facts[j] && factHolds(f, e)) seen.facts[j] = 1; });
    if (prof) profileAdd(prof, v);
    if (emit && term && goal(e)) emitAdd(emit, e, v);
    if (!term) pending(L, st.size - 1, d);
    return g;
  };
  // the open layer's work list: buckets by distance, so parents (and the shortest win) are true shortest paths
  let curLayer = -1, buckets = null, curD = 0;
  const later = [];             // layer -> [local, dist] pairs found before that layer opened (rebuilt into buckets)
  function pending(L, local, d) {
    if (L === curLayer) { (buckets[d] ||= []).push(local); if (d < curD) curD = d; }
    else (later[L] ||= []).push(local);
  }
  if (RET.candidates.length) { base.flags = { ...baseFlags0 }; base.objectStates = { ...baseStates0 }; base.inventory = [...baseInv0]; retire(base); }
  intern(base, encodeTo(base, scratch), -1, '', 0, false, layerOf(base));
  let winId = -1, capped = false, timedOut = false, nextProgress = progressEvery, expandedCount = 0, stopLayer = -1;
  const deaths = new Map();
  const succ = [];
  outer:
  for (let L = 0; L <= maxLayer; L++) {
    const st = layers[L];
    if (!st) continue;
    curLayer = L; buckets = []; curD = Infinity;
    for (const local of later[L] || []) { const d = dist.a[st.gid.a[local]]; (buckets[d] ||= []).push(local); if (d < curD) curD = d; }
    later[L] = null;
    for (; curD < buckets.length; curD++) {
      const bucket = buckets[curD]; if (!bucket) continue;
      for (let bi = 0; bi < bucket.length; bi++) {
        const local = bucket[bi], qi = st.gid.a[local];
        if (mark.a[qi] & EXPANDED || dist.a[qi] !== curD) continue;
        if (total > MAX) { capped = true; break outer; }
        if ((expandedCount & 255) === 0 && Date.now() > DEADLINE) { capped = true; timedOut = true; stopLayer = L; break outer; }
        mark.a[qi] |= EXPANDED; expandedCount++;
        if (expandedCount >= nextProgress) { nextProgress += progressEvery; process.stderr.write(`  … expanded ${expandedCount.toLocaleString()} of ${total.toLocaleString()} states (layer ${L}), ${(process.memoryUsage().rss / 2 ** 30).toFixed(2)} GB, ${((Date.now() - t0) / 1000).toFixed(0)} s\n`); }
        const [bytes, off] = st.bytes(local);
        const u = unpackBytes(bytes, off), vals = template(u);
        if (FAST) { const inv = new Set(u.inv); layerOfCodes(u.fc, u.sc, (k, j) => k === 2 ? u.v[j] : inv.has(coneItemList[j]) ? 1 : 0, pBits, null); }
        else if (W) layerOf(materialize(vals), pBits);
        succ.length = 0;
        // One move, and (inlined) the dialogue or keypad it opens: see "Dialogues and keypads" below
        // `X`: the record of the move this is (a branch of), under the partial-order reduction: what it read and wrote, the
        // state it started in, whether it can be reused (ok), and each branch's label and result
        const expand = (tmpl, fn, labels, open, X) => {
          let c = materialize(tmpl);
          REC = X ? X.rw : null;
          try { fn(c); } catch (err) {
            REC = null;
            let threw = err;
            if (POR) {
              // a move that copies the whole state (set_checkpoint's snapshot) can't copy the recording inventory: run it
              // again with a plain one, and never reuse it
              if (X) X.ok = false;
              c = materialize(tmpl); c.inventory = c._porInv = [...tmpl.inv];
              try { fn(c); threw = null; } catch (err2) { threw = err2; }
            }
            if (threw) { if (X) X.ok = false; console.log('ENGINE THREW on', labels.join(' → '), '-', threw.message); return; }
          }
          REC = null;
          if (X && c.inventory !== c._porInv) {
            // the engine put a new inventory in place (a filter that removes something): what changed was written
            const was = new Set(tmpl.inv), now = new Set(c.inventory);
            for (const [it, i] of coneItemBit) if (was.has(it) !== now.has(it)) X.rw.w.add(I0 + i);
            if (!X.rw.ai && !X.rw.filt) for (let i = 0; i < coneItemList.length; i++) X.rw.w.add(I0 + i);
          }
          const guardsMoved = RET.candidates.length && checkGuards(c);
          const label = labels.join('\n'), d = curD + labels.length;
          if (c._gameOver && WIN_GOAL && c._gameOver.won) {
            // the winning action: one shared goal state
            if (winId < 0) { winId = newState(qi, label, d, true); total++; }
            else if (d < dist.a[winId]) { dist.a[winId] = d; parent.a[winId] = qi; via.a[winId] = labelI.id(label); }
            if (X) X.br.push(labelI.id(label), winId);
            succ.push(winId); return;
          }
          // a death: the same death from wherever the move is reused (it reads the same), so it doesn't stop a reuse
          if (c._gameOver) { const t = String(c._gameOver.text || c._gameOver.conditionId).replace(/\s+/g, ' '); if (!deaths.has(t)) deaths.set(t, [qi, labels.join(' → ')]); return; }
          if (X && guardsMoved) X.ok = false;
          if (RET.candidates.length) retire(c, guardsMoved ? RET.retired(c) : (tmpl.retired ||= RET.retired(materialize(tmpl))));
          const term = goal(c) || !inScope(c._currentViewId);
          if (INLINE && !term && (c._dialoguePrompt || c._activeWidgetId) && labels.length < 8) {
            REC = X ? X.rw : null;   // which choices are offered is part of what the move reads
            const k = (c._activeWidgetId || '') + '\u0001' + (c._dialoguePrompt || '') + '\u0001' + (c._dialoguePrompt ? c.getDialogue().choices.map((ch) => ch.label).join('\u0002') : '');
            REC = null;
            if (!open.has(k)) {
              // go on from the conversation as the search would from a kept state (its tracked variables), without keeping it
              const n = encodeTo(c, inlineBuf, tmpl);
              if (FAST) layerOfBuf(inlineBuf, pBits); else if (W) layerOf(c, null, pBits);   // still checks no one-way variable went back
              const sub = template(unpackBytes(inlineBuf, 0));
              open.add(k);
              const m = materialize(sub);
              REC = X ? X.rw : null;
              const more = actions(m);
              REC = null;
              for (const [l2, f2] of more) expand(sub, f2, [...labels, l2], open, X);
              open.delete(k);
              return void n;
            }
          }
          if (X && X.ok && changesAll(c, X.t0, guardsMoved)) X.ok = false;
          const n = encodeTo(c, scratch, tmpl);
          const id = intern(c, n, qi, label, d, term, FAST ? layerOfBuf(scratch, pBits) : W ? layerOf(c, null, pBits) : 0);
          if (X) X.br.push(labelI.id(label), id === qi ? -1 : id);
          if (id !== qi) succ.push(id);
        };
        // partial-order reduction: the moves of the state s was reached from (p), and the move that reached s (b)
        let pEx = null, bRec = -1, bAct = -1, bBr = -1;
        if (POR) {
          bRec = arrRec.a[qi]; bAct = arrAct.a[qi]; bBr = arrBr.a[qi];
          const p = parent.a[qi];
          if (bRec >= 0 && p >= 0 && mark.a[p] & EXPANDED) { pEx = new Map(); for (let j = exStart.a[p], j2 = j + exLen.a[p]; j < j2; j++) pEx.set(exAct.a[j], j); }
          exStart.a[qi] = exAct.n;
        }
        let exCount = 0;
        const keep = (act, rec, br) => {   // what move `act` did here, for the moves after it
          exAct.push(act); exRec.push(rec); exB0.push(brLab.n); exBn.push(br.length >> 1); exCount++;
          for (let i = 0; i < br.length; i += 2) { brLab.push(br[i]); brTgt.push(br[i + 1]); }
        };
        for (const [label, fn] of actions(materialize(vals))) {
          if (!POR) { expand(vals, fn, [label], new Set(), null); continue; }
          moves++;
          const act = actI.id(label);
          // x = this move. If x commutes with b at p, each branch of x here leads where b led from x's branch at p
          let reuse = null, xRec = -1;
          const j = pEx && pEx.get(act);
          if (j !== undefined && j !== null && indep(exRec.a[j], bRec)) {
            xRec = exRec.a[j]; reuse = [];
            for (let b = exB0.a[j], b2 = b + exBn.a[j]; b < b2; b++) {
              const q = brTgt.a[b];
              const t = q === -1 ? qi : mark.a[q] & EXPANDED ? resultOf(q, bAct, bBr) : -2;
              // not known yet, or found by a shorter way than the plain search found it: let the move run
              if (t < 0 || (t !== qi && !(mark.a[t] & EXPANDED) && curD + lenOf(brLab.a[b]) < dist.a[t])) { reuse = null; break; }
              reuse.push(brLab.a[b], t === qi ? -1 : t);
            }
          }
          if (reuse && !CHECK_POR) {
            porSkipped++;
            for (let i = 1; i < reuse.length; i += 2) if (reuse[i] !== -1) succ.push(reuse[i]);
            keep(act, xRec, reuse);
            continue;
          }
          const X = { rw: { r: new Set(), w: new Set(), ai: false, filt: false }, t0: vals, ok: true, br: [] };
          expand(vals, fn, [label], new Set(), X);
          if (reuse) {
            porChecked++;
            const show = (br) => { const o = []; for (let i = 0; i < br.length; i += 2) o.push(`${labelI.vals[br[i]].split('\n').join(' → ')}: ${br[i + 1]}`); return o.sort().join('; '); };
            if (!X.ok || show(X.br) !== show(reuse)) throw new Error(`--check-por: ${label} after ${labelI.vals[via.a[qi]].split('\n').join(' → ')} ran to [${X.ok ? show(X.br) : 'a move that changes everything'}], but its commuting sibling says [${show(reuse)}]`);
          }
          if (X.ok) {
            const rec = recordOf(X.rw);
            keep(act, rec, X.br);
            // the states this move reached first: b, for their own moves
            for (let i = 0; i < X.br.length; i += 2) {
              const t = X.br[i + 1];
              if (t >= 0 && parent.a[t] === qi && via.a[t] === X.br[i]) { arrRec.a[t] = rec; arrAct.a[t] = act; arrBr.a[t] = X.br[i]; }
            }
          }
        }
        if (POR) exLen.a[qi] = exCount;
        succ.sort((a, b) => a - b);
        estart.a[qi] = edges.n;
        let k = 0;
        for (let i = 0; i < succ.length; i++) if (i === 0 || succ[i] !== succ[i - 1]) { edges.push(succ[i]); k++; }
        elen.a[qi] = k;
      }
      buckets[curD] = null;
    }
    // layer L is finished: no move can lead back into it (done bits never clear), so forget its visited set
    peakLayerBytes = Math.max(peakLayerBytes, st.bytesUsed);
    liveStates -= st.size; layers[L] = null; buckets = null;
  }
  const searchSeconds = (Date.now() - t0) / 1000;
  return { parent, via, dist, mark, estart, elen, edges, labelI, winId, capped, timedOut, stopLayer, maxLayer, expandedCount, prof, emit, deaths, seen, searchSeconds, peakLive, peakLayerBytes, EXPANDED, TERMINAL, porSkipped, porChecked, moves };
}

let oneWay = useLayers ? oneWayCandidates() : [];
let R;
for (;;) {
  try { R = search(oneWay); break; }
  catch (err) {
    if (err instanceof NotPermanent) {
      console.log(`  (${err.v} moved where its value graph says it can't: searching again without its graph)`);
      RET.loose.add(err.v); RET.resetCache(); RET.clearRetired(); continue;
    }
    if (!(err instanceof NotOneWay)) throw err;
    console.log(`  (${err.v.name} is not one-way after all: searching again without it)`);
    oneWay = oneWay.filter((v) => v !== err.v);
  }
}
if (POR) console.log(`partial-order reduction: ${R.porSkipped.toLocaleString()} of ${R.moves.toLocaleString()} moves (${(100 * R.porSkipped / Math.max(1, R.moves)).toFixed(0)}%) read off a commuting sibling instead of run${CHECK_POR ? ` (--check-por: ${R.porChecked.toLocaleString()} run anyway, every one landed where its sibling said)` : ''}`);
else if (METERS.length && !args.includes('--no-por')) console.log('partial-order reduction: off (meters change on every move; --ignore-meters lets moves commute)');
if (useLayers) console.log(`layers: ${oneWay.length} one-way variables${verbose ? ' (' + oneWay.map((v) => v.name).join(' ') + ')' : ''}; at most ${R.peakLive.toLocaleString()} states held in memory at once`);

// ---- analysis ------------------------------------------------------------------
const { parent, via, dist, mark, estart, elen, edges, labelI, winId, capped, deaths, seen } = R;
const N = parent.n;
const terminal = (i) => mark.a[i] & R.TERMINAL, expanded = (i) => mark.a[i] & R.EXPANDED;
// predecessors (compressed rows)
const predStart = new Float64Array(N + 1), predEdges = new Int32Array(edges.n);
for (let i = 0; i < edges.n; i++) predStart[edges.a[i] + 1]++;
for (let i = 0; i < N; i++) predStart[i + 1] += predStart[i];
{ const fill = predStart.slice(0, N); for (let s = 0; s < N; s++) for (let k = estart.a[s], e = k + elen.a[s]; k < e; k++) predEdges[fill[edges.a[k]]++] = s; }
const edgeCount = edges.n; edges.a = null;
const backward = (seeds, m) => {
  const stack = new Vec(Int32Array);
  for (const g of seeds) { m[g] = 1; stack.push(g); }
  while (stack.n) { const n = stack.a[--stack.n]; for (let k = predStart[n]; k < predStart[n + 1]; k++) { const p = predEdges[k]; if (!m[p]) { m[p] = 1; stack.push(p); } } }
};
const goals = []; for (let i = 0; i < N; i++) if (terminal(i)) goals.push(i);
const win = new Uint8Array(N); backward(goals, win);
const path = i => { const p = []; while (i > 0) { p.push(labelI.vals[via.a[i]]); i = parent.a[i]; } return p.reverse().flatMap((l) => l.split('\n')); };
// A state is soft-locked only if it was fully expanded and cannot reach a goal. Unexpanded frontier
// states (when capped) are unknown, and their ancestors may be judged too pessimistically, so a
// capped run reports only states whose entire forward closure was expanded.
let touchesFrontier = null;
if (capped) { touchesFrontier = new Uint8Array(N); const fr = []; for (let i = 0; i < N; i++) if (!expanded(i) && !terminal(i)) fr.push(i); backward(fr, touchesFrontier); }
const locked = []; for (let i = 0; i < N; i++) if (expanded(i) && !win[i] && !terminal(i) && !(touchesFrontier && touchesFrontier[i])) locked.push(i);

let frontier = 0; if (capped) for (let i = 0; i < N; i++) if (!expanded(i) && !terminal(i)) frontier++;
console.log(`\nexplored ${N} states ${R.timedOut ? `(OUT OF TIME after the --time-budget of ${timeBudget} s, in layer ${R.stopLayer} (the highest seen: ${R.maxLayer}): ${R.expandedCount.toLocaleString()} expanded, ${frontier.toLocaleString()} still to expand — results are a lower bound)` : capped ? '(CAPPED — results are a lower bound)' : '(exhaustive)'}; ${goals.length} reach the goal`);
console.log(`start state can win: ${win[0] ? 'YES' : 'NO'}`);
console.log(`SOFT-LOCKED states: ${locked.length}${capped ? ' (only states whose whole future was explored are counted)' : ''}`);
const doom = new Map();
for (const i of locked) { const lab = labelI.vals[via.a[i]].split('\n').join(' → '); if (parent.a[i] >= 0 && win[parent.a[i]] && !doom.has(lab)) doom.set(lab, i); }
for (const [a, i] of doom) console.log(`\n  ✗ dooming action: ${a}\n    reachable via: ${path(i).join(' → ')}`);
let best = -1, winPath = null;
if (goals.length) {
  best = goals[0]; for (const g of goals) if (dist.a[g] < dist.a[best]) best = g;
  winPath = path(best);
  // With folded first-time flags the route skips the first-time lines: replay it in a fresh engine and say each
  // warning's click twice where the real game needs it (the first click only warns), so the route plays as printed.
  if (FOLDED.size) winPath = unfoldRoute(winPath);
  console.log(`\nshortest win (${winPath.length} goal-relevant actions${FOLDED.size && winPath.length !== dist.a[best] ? `; ${winPath.length - dist.a[best]} of them a first click that only warns` : ''}):\n  ` + winPath.join('\n  '));
  // The search knows every keypad code, so a win that types one proves nothing about the clue. Say so, and suggest
  // the flags the clue probably sets (an interaction that sets a flag named like a clue, or whose text names the code).
  const entered = [...new Set(winPath.filter((l) => /^ENTER /.test(l) && !l.endsWith('(wrong)')).map((l) => l.slice(6).split(' = ')[0]))];
  for (const wid of entered) {
    if (CLUE.has(wid)) continue;   // --fair-keypads: the code was entered only once its clue was found
    const sol = widgetSolution(WIDGETS[wid]);
    const best3 = clueCandidates(wid).slice(0, 3).map((f) => `--goal flag:${f}`);
    console.log(`\n  note: this win guesses a code: it enters ${wid} (${sol.join(',')}) and the search knows every solution, so it` +
      ` doesn't show the player can find the clue. Prove the clue with ${best3.length ? best3.join(' or ') : '--goal flag:<flag>=<value> (nothing sets a flag where the code is shown: give the clue\'s look a set_flag first)'}` +
      `${best3.length ? ' (flags set near the clue), or search with --fair-keypads' : ''}.`);
  }
}
if (!win[0]) {
  // Diagnose: what never happened anywhere in the explored space?
  console.log('\nGOAL UNREACHABLE — diagnostics:');
  console.log('  views never entered:', scopeViews.map(v => v.id).filter(v => !seen.views.has(v)).join(', ') || '(none)');
  console.log('  cone items never obtained:', [...coneItems].filter(i => !seen.items.has(i)).join(', ') || '(none)');
  console.log('  cone flags never changed:', coneFlags.filter((_, j) => seen.flags[j].size < 2).join(', ') || '(none)');
  if (goalFacts) console.log('  goal facts never true in any explored state:', goalFacts.filter((_, j) => !seen.facts[j]).map(factKey).join(', ') || '(none: each held somewhere, just never all at once)');
}
console.log(`\ndeaths reachable (${deaths.size})${allDeaths ? ', every death searched (--all-deaths)' : ' on the way to the goal'}:`);
for (const [t, [, l]] of deaths) console.log(`  ☠ ${l} — ${t.slice(0, 110)}`);
// deaths outside the search: interaction groups that can end the game but change nothing the goal needs
const unsearchedDeaths = allDeaths ? [] : [...groups].filter(([k, g]) => !relevant.has(k) && g.w.has('gameover') && !g.w.has('win')).map(([k]) => k);
if (unsearchedDeaths.length) console.log(`  (+ ${unsearchedDeaths.length} move(s) that can end the game left outside the search, since they change nothing the goal needs: ${unsearchedDeaths.slice(0, 6).map((k) => k.replace(/\|+$/, '').replace(/\|/g, ' ')).join(', ')}${unsearchedDeaths.length > 6 ? ', …' : ''}; --all-deaths searches them too)`);
const peakBytes = process.resourceUsage().maxRSS * 1024;
const mbPerMillion = N >= 100000 ? (peakBytes - rss0) / 2 ** 20 / (N / 1e6) : null;
console.log(`\nsearch: ${R.searchSeconds.toFixed(1)} s, ${edgeCount.toLocaleString()} transitions, peak memory ${(peakBytes / 2 ** 30).toFixed(2)} GB` +
  (mbPerMillion !== null ? ` (${mbPerMillion.toFixed(0)} MB per million states above the ${(rss0 / 2 ** 20).toFixed(0)} MB start)` : ''));

// ---- --profile, --compare, --emit-skip, --emit-route ---------------------------------------------------------------
const profile = R.prof ? profileOf(R.prof) : null;
if (profile) {
  printProfile(profile);
  if (compareFile) {
    let old = null; try { old = JSON.parse(readFileSync(compareFile, 'utf8')); } catch (err) { console.log(`\n--compare: can't read ${compareFile}: ${err.message}`); }
    if (old) { console.log(`\ncompared with ${compareFile}:`); console.log(compareProfiles(old.profile, profile).join('\n')); }
  }
}
const emitted = R.emit ? emitSkipOf(R.emit, winPath) : null;
if (emitted) {
  if (!R.emit.n) console.log(`\n--emit-skip: no explored state meets the goal, so there is no shortcut to write`);
  else printEmitSkip(emitted);
  if (capped) console.log('  (the search did not finish: these values hold in the states explored, not necessarily in all)');
}
if (emitRouteFile) {
  if (!winPath) console.log('\n--emit-route: no route reaches the goal, nothing written');
  else {
    const { steps, unknown } = routeSteps(winPath);
    const head = [{ do: 'note', text: `The shortest route to ${goalExpr} (tools/softlock-search.mjs${fromPassword ? `, from setting.passwords ${fromPassword}` : fromDevSkip ? `, from setting.dev_skip ${arg('--dev-skip', '0')}` : ''})` }];
    writeFileSync(emitRouteFile, JSON.stringify([...head, ...steps], null, 2) + '\n');
    console.log(`\nroute: ${steps.length} steps → ${emitRouteFile}${unknown.length ? ` (${unknown.length} with no route step, left as notes: ${unknown.join('; ')})` : ''}` +
      `${fromDevSkip ? '\n  note: it starts from a setting.dev_skip state; play.cjs plays from the adventure\'s start' : ''}`);
  }
}

// ---- the hint trail along the shortest win ------------------------------------------
const VOICED = voicedTexts(adventure);
let trail = null;
if (hintTrail) {
  trail = winPath ? hintTrailOf(winPath) : { markdown: '_No route reaches the goal, so there is no hint trail._\n', warnings: [], counts: {} };
  if (hintTrailFile) { writeFileSync(hintTrailFile, trail.markdown); console.log(`\nhint trail: ${winPath ? winPath.length : 0} steps, ${trail.warnings.length} warnings → ${hintTrailFile}`); }
  else console.log('\n' + trail.markdown);
}
if (summaryJson) writeFileSync(summaryJson, JSON.stringify({
  states: N, exhaustive: !capped, capped, locked: locked.length, canWin: !!win[0], shortest: best >= 0 ? dist.a[best] : null,
  seconds: R.searchSeconds, transitions: edgeCount, moves: R.moves, porSkipped: R.porSkipped, peakBytes, startBytes: rss0, mbPerMillion,
  dooming: [...doom.keys()], deaths: deaths.size, deathsUnsearched: unsearchedDeaths.length,
  factsNeverMet: goalFacts && !win[0] ? goalFacts.filter((_, j) => !seen.facts[j]).map(factKey) : [],
  hintWarnings: trail ? trail.counts : null,
  routeUnvoiced: trail ? trail.unvoiced : null,
  timedOut: R.timedOut, expanded: R.expandedCount, frontier, layers: R.maxLayer + 1, stopLayer: R.timedOut ? R.stopLayer : null,
  statesPerSecond: R.searchSeconds > 0 ? Math.round(N / R.searchSeconds) : null,
  ...(profile ? { profile } : {}), ...(emitted ? { emitSkip: emitted } : {}),
}));

/** A route found with folded first-time flags, replayed in a fresh engine: where a step only set a folded flag (a
 *  warning, a first line), it is taken again, as a player would. Returns the labels as the real game needs them. */
function unfoldRoute(labels) {
  const e = startEngine();
  e.getCyclePhase = cyclePhase;
  const snap = (x) => JSON.stringify([x._currentViewId, x.objectStates, [...x.inventory].sort(), x.objectVisibility, x.solvedWidgets, x._dialoguePrompt,
    Object.fromEntries(Object.entries(x.flags).filter(([k]) => !FOLDED.has(k)))]);
  const out = [];
  for (const label of labels) {
    for (let tries = 0; tries < 3; tries++) {
      const act = findAction(e, label);
      if (!act) return labels;   // the replay can't follow it: print the route as found
      const before = snap(e), folded = JSON.stringify([...FOLDED.keys()].map((f) => e.flags[f]));
      e._messages = [];
      act[1](e);
      out.push(label);
      if (e._gameOver || snap(e) !== before || JSON.stringify([...FOLDED.keys()].map((f) => e.flags[f])) === folded) break;
    }
  }
  return out;
}

/**
 * Replay a route in a fresh engine and note, before each step, the view and the hint the engine would show (the real
 * AdventureEngine.getHint: the LAST hint whose `when` holds; its nudge on the first ask). Warns:
 *  - off-route: the hint names none of the things the route uses next (the objects and items of the remaining steps in
 *    this room and in the room it goes to next, and that room's name);
 *  - stale: the step changed the state but the same hint still shows, and it names none of what comes next here;
 *  - no hint: a room on the route with nothing to say at that moment.
 */
function hintTrailOf(labels) {
  const e = startEngine();
  e.getCyclePhase = cyclePhase;
  const OBJ = new Map(adventure.objects.map((o) => [o.id, o])), ITEM = new Map((adventure.items || []).map((i) => [i.id, i]));
  const VIEW = new Map(adventure.views.map((v) => [v.id, v]));
  const STOP = new Set('the a an of and or with your his her its their old small big little large tiny on in at to for from by some pair piece bit thing stuff this that one two'.split(' '));
  const wordsOf = (...names) => [...new Set(names.filter(Boolean).flatMap((n) => String(n).toLowerCase().split(/[^a-z0-9]+/)).filter((w) => w.length >= 3 && !STOP.has(w)))];
  const tokens = (text) => String(text || '').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
  const names = (toks, words) => words.some((w) => toks.some((t) => t === w || (t.startsWith(w) && t.length - w.length <= 2) || (t.length >= 4 && w.startsWith(t) && w.length - t.length <= 2)));
  const snap = (x) => JSON.stringify([x.flags, x.objectStates, [...x.inventory].sort(), x.objectVisibility, x.solvedWidgets]);
  const activeHint = (x) => {
    const v = x.getCurrentView(); const hs = v?.hints || [];
    // the engine's own pick (getHint), asked as a first-time asker so a nudge shows; the index is found the same way
    const saved = x.hintsNudged; x.hintsNudged = new Set();
    const shown = x.getHint();
    x.hintsNudged = saved;
    let index = -1; hs.forEach((h, i) => { if (x.checkConditions(h.when)) index = i; });
    if (index < 0) return null;
    return { index, shown, text: hs[index].text, nudge: hs[index].nudge };
  };
  const steps = [];
  let diverged = null;
  for (const label of labels) {
    const view = e._currentViewId, busy = !!(e._dialoguePrompt || e._activeWidgetId);
    const hint = activeHint(e);
    const act = findAction(e, label);
    if (!act) { diverged = label; break; }
    const before = snap(e);
    e._messages = [];
    try { act[1](e); } catch (err) { diverged = `${label} (the engine threw: ${err.message})`; break; }
    const lines = e.getMessages ? e.getMessages() : [];
    const said = lines.join(' ').replace(/\s+/g, ' ');
    const after = e._currentViewId;
    // what the hint should be pointing at: the object and item(s) of the step, and the room a step leaves for
    const m = label.match(/^(?:LOOK|MOVE|HAND|TALK) (.+)$/), u = label.match(/^USE (\S+) ON (\S+)$/), c = label.match(/^COMBINE (\S+) \+ (\S+)$/), x = label.match(/^EXAMINE (\S+)$/);
    const objs = m ? [m[1]] : u ? [u[2]] : [], items = u ? [u[1]] : c ? [c[1], c[2]] : x ? [x[1]] : [];
    const words = wordsOf(...objs.flatMap((o) => [OBJ.get(o)?.name, o]), ...items.flatMap((i) => [ITEM.get(i)?.name, i]),
      ...(after !== view && !e._gameOver ? [VIEW.get(after)?.name] : []));
    steps.push({ view, busy, hint, label, words, changed: snap(e) !== before, said, left: after !== view || !!e._gameOver,
      unvoiced: lines.filter((t) => !VOICED.has(norm(t))) });
  }
  // warnings, once per room and hint
  const warnings = [], once = new Set();
  const warn = (kind, i, msg) => { const s = steps[i], k = `${kind}|${s.view}|${s.hint ? s.hint.index : '-'}`; if (once.has(k)) return; once.add(k); warnings.push({ kind, step: i + 1, view: s.view, msg }); s.warn = (s.warn ? s.warn + ', ' : '') + kind; };
  // what the route does next: the rest of this visit to the room, and the next room's steps (a hint may say where to go)
  const nextHere = (i) => { const w = []; let visits = 0; for (let j = i; j < steps.length; j++) { w.push(...steps[j].words); if (steps[j].left && ++visits === 2) break; } return [...new Set(w)]; };
  const hintToks = (h) => tokens(`${h.nudge || ''} ${h.text || ''}`);
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i], prev = steps[i - 1], sameVisit = prev && !prev.left && prev.view === s.view;
    if (s.busy) continue;
    if (!s.hint) { warn('no hint', i, `no hint shows in ${s.view} here (before: ${s.label})`); continue; }
    const ahead = nextHere(i);
    const newHint = !sameVisit || !prev.hint || prev.hint.index !== s.hint.index;
    if (newHint && ahead.length && !names(hintToks(s.hint), ahead)) warn('off-route', i, `"${short(s.hint.shown, 110)}" names none of what the route does next here: ${ahead.join(', ')}`);
    else if (!newHint && prev.changed && ahead.length && !names(hintToks(s.hint), ahead)) warn('stale', i, `"${short(s.hint.shown, 110)}" still shows after "${prev.label}" changed the state; next here: ${ahead.join(', ')}`);
  }
  const counts = {}; for (const w of warnings) counts[w.kind] = (counts[w.kind] || 0) + 1;
  const cell = (t) => String(t ?? '').replace(/\|/g, '\\|').replace(/\n/g, ' ');
  let md = `| # | View | Hint shown (first ask) | Action | Changed | Warning |\n|---|---|---|---|---|---|\n`;
  steps.forEach((s, i) => {
    const h = s.hint ? `${s.hint.nudge ? '_' + short(s.hint.nudge, 70) + '_ → ' : ''}${short(s.hint.text, 110)}` : '—';
    md += `| ${i + 1} | ${cell(s.view)} | ${cell(s.busy ? '(in a dialogue or keypad)' : h)} | ${cell(s.label)} | ${s.changed ? 'yes' : ''} | ${cell(s.warn || '')} |\n`;
  });
  if (diverged) md += `\n**The replay stopped:** the route's next step "${diverged}" is not possible in the replayed game.\n`;
  const unvoiced = [...new Set(steps.flatMap((x) => x.unvoiced))];
  if (VOICED.size) md += `\n**Unvoiced lines on the route: ${unvoiced.length}**${unvoiced.length ? '\n' + unvoiced.map((t) => `- "${cell(short(t, 140))}"`).join('\n') : ''}\n`;
  md += `\n**Hint warnings: ${warnings.length}**${warnings.length ? ' (' + Object.entries(counts).map(([k, v]) => `${v} ${k}`).join(', ') + ')' : ''}\n`;
  for (const w of warnings) md += `- **${w.kind}**, step ${w.step}, \`${w.view}\`: ${cell(w.msg)}\n`;
  return { markdown: md, warnings, counts, steps: steps.length, diverged, unvoiced: VOICED.size ? unvoiced : [] };
}
/** Every line text the adventure gives a voice somewhere (a message's, a hint's voice or nudge_voice, a combination's),
 *  normalised. */
function norm(t) { return String(t ?? '').replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim(); }
function voicedTexts(root) {
  const out = new Set();
  (function walk(x) {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'message' && x.voice && x.text) out.add(norm(x.text));
    if (!x.type && typeof x.text === 'string' && x.voice) out.add(norm(x.text));
    if (!x.type && typeof x.nudge === 'string' && x.nudge_voice) out.add(norm(x.nudge));
    if (Array.isArray(x.items) && typeof x.message === 'string' && x.voice) out.add(norm(x.message));   // a combination
    for (const v of Object.values(x)) walk(v);
  })(root);
  return out;
}
function short(t, n) { t = String(t ?? '').replace(/\s+/g, ' ').trim(); return t.length > n ? t.slice(0, n - 1) + '…' : t; }

/** Flags (as "flag=value") a keypad's clue probably sets, best first: an interaction that sets a flag named like a clue,
 * or whose lines name the code's keys. */
function clueCandidates(wid) {
  const w = WIDGETS[wid]; const sol = widgetSolution(w);
  const keys = (w.config?.keys || []).map((k) => (typeof k === 'string' ? { value: k } : k));
  const tokens = [...new Set(sol.flatMap((v) => [v, ...keys.filter((k) => k.value === v).map((k) => k.label)]).filter(Boolean)
    .map((t) => String(t).toLowerCase()).filter((t) => t.length >= 3))];
  const cand = new Map();   // "flag=value" -> score
  const scan = (es, texts, sets) => { for (const e of es || []) {
    if (e.type === 'message' && e.text) texts.push(String(e.text).toLowerCase());
    if (e.type === 'set_flag' && e.flag) sets.push(`${e.flag}=${e.value ?? 'true'}`);
    for (const k of ['then', 'else', 'effects']) scan(e[k], texts, sets);
    for (const b of e.beats || []) scan(b.effects, texts, sets);   // a sequence's beats
    for (const st of e.steps || []) scan(st?.effects, texts, sets);   // play_pose steps[].effects
    for (const ch of e.choices || []) scan(ch.then, texts, sets);
  } };
  const consider = (es, extra = '') => {
    const texts = extra ? [extra.toLowerCase()] : [], sets = [];
    scan(es, texts, sets);
    const named = new Set(tokens.filter((t) => texts.some((x) => new RegExp(`\\b${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`).test(x))));
    for (const f of sets) {
      const score = (named.size >= Math.min(2, tokens.length) ? 2 : 0) + (/code|clue|combination|cipher|sequence|order/i.test(f.split('=')[0]) ? 1 : 0);
      if (score && !(goalExpr || '').includes(f.split('=')[0])) cand.set(f, Math.max(score, cand.get(f) || 0));
    }
  };
  for (const o of adventure.objects) for (const it of o.interactions || []) consider(it.then, it.response || '');
  for (const it of adventure.items || []) for (const x of it.examine || []) consider(x.then);
  for (const ev of adventure.events || []) consider(ev.effects);
  return [...cand].sort((a, b) => b[1] - a[1]).map(([f]) => f);
}

// ---- --milestones: prove the game segment by segment ---------------------------------
/** Order the shortcuts, search each segment in a child process (its own heap), print one table, set the exit code. */
async function runMilestones() {
  const { spawn } = await import('child_process');
  if (!DEV_SKIPS.length) { console.error('--milestones: the adventure has no setting.dev_skip shortcuts (see ADVENTURE_SCHEMA → Testing)'); process.exitCode = 1; return; }
  const finalGoal = goalExpr || 'win';
  const info = DEV_SKIPS.map((_, i) => skipFacts(i));
  const name = (i) => (i === 'start' ? 'the start' : `${i}: ${String(DEV_SKIPS[i].label || 'dev_skip ' + i).replace(/^Skip:\s*/i, '')}`);
  // the order: given, or by progress (how much of the other shortcuts' facts a shortcut's state already holds)
  let order;
  const given = arg('--order', '');
  if (given) {
    order = given.split(',').map((t) => t.trim()).map((t) => (t === 'start' ? 'start' : Number(t)));
    const bad = order.filter((t) => t !== 'start' && !DEV_SKIPS[t]);
    if (bad.length) { console.error(`--order: no setting.dev_skip ${bad.join(', ')} (there are ${DEV_SKIPS.length})`); process.exitCode = 1; return; }
  } else {
    const flagFacts = info.map((x) => x.facts.filter((f) => f.kind === 'flag'));
    // a shortcut whose state holds more of the other shortcuts' flags comes later (flags only: they mostly only move
    // forward, while items come and go and every shortcut has a view). A guess: say the order with --order when the
    // shortcuts set up different parts of the game.
    const otherFacts = info.map((x) => x.facts.filter((f) => f.kind !== 'flag' && f.kind !== 'view'));
    const share = (sets, a, i) => sets.reduce((sum, fs, j) => sum + (i === j || !fs.length ? 0 : fs.filter((f) => factHolds(f, a.engine)).length / fs.length), 0);
    const progress = info.map((a, i) => share(flagFacts, a, i) + share(otherFacts, a, i) / 1000 + a.facts.length / 1e6);   // then items and states, then size
    const real = DEV_SKIPS.map((_, i) => i).filter((i) => !isStartSkip(i)).sort((a, b) => progress[a] - progress[b] || a - b);
    order = ['start', ...real];
    console.log(`milestone order (by progress; set it with --order ${order.join(',')}): ${order.map(name).join(' → ')}`);
  }
  order = order.map((t) => (t !== 'start' && isStartSkip(t) ? 'start' : t));
  const segs = [];
  // a final goal of skip:N is milestone N: the segment is the same one a longer --order would search (same label, same
  // cache entry), so a proof can run as two queues side by side (--order start,4,2 --goal skip:1, and --order 1,5,0)
  const lastSkip = /^skip:(\d+)$/.exec(finalGoal);
  if (lastSkip && !DEV_SKIPS[Number(lastSkip[1])]) { console.error(`--goal ${finalGoal}: no setting.dev_skip ${lastSkip[1]}`); process.exitCode = 1; return; }
  for (let k = 0; k < order.length; k++) {
    const from = order[k], to = k + 1 < order.length ? order[k + 1] : lastSkip ? Number(lastSkip[1]) : null;
    segs.push({ from, to, label: `${name(from)} → ${to === null ? finalGoal : name(to)}`, goal: to === null ? finalGoal : `skip:${to}` });
  }
  // pass the search options on; each child gets this process's node options (its heap size)
  const pass = [];
  for (const f of ['--views', '--exclude', '--max', '--progress', '--time-budget', '--then']) if (arg(f) !== undefined) pass.push(f, arg(f));
  for (const f of ['--ignore-meters', '--no-layers', '--no-fold', '--no-fold-warn', '--no-inline', '--no-retire', '--no-por', '--check-por', '--keep-event-bits', '--verbose', '--fair-keypads', '--guess-codes', '--all-deaths']) if (args.includes(f)) pass.push(f);
  if (PROFILE) pass.push('--profile');
  if (arg('--clue') !== undefined) pass.push('--clue', arg('--clue'));
  const tmp = mkdtempSync(join(tmpdir(), 'milestones-'));
  const jobs = Math.max(1, Number(arg('--jobs', '1')));
  const self = fileURLToPath(import.meta.url);
  // --cache: a segment whose fingerprint matches a past exhaustive pass is not searched again
  const cache = cacheFile ? readCache(cacheFile) : null;
  if (cache) {
    const words = args.includes('--fair-keypads');
    const common = { logic: logicFingerprint(words), engine: engineHash(), tool: toolHash(self),
      options: sha(JSON.stringify({ views: arg('--views', ''), exclude: arg('--exclude', ''), ignoreMeters: args.includes('--ignore-meters'), fair: words, clue: arg('--clue', ''), ...(allDeaths ? { allDeaths: true } : {}), ...(arg('--then') !== undefined ? { then: arg('--then') } : {}) })) };
    const skipForm = (i) => fpEffects(adventure, DEV_SKIPS[i].effects, words);
    for (const s of segs) {
      s.parts = { ...common, start: s.from === 'start' ? 'start' : skipForm(s.from), goal: s.to === null ? s.goal : `skip:${skipForm(s.to)}` };
      s.key = sha(JSON.stringify(s.parts));
      let hit = cache.segments[s.key];
      // a proof recorded under the previous fingerprint (softlock-fingerprint.mjs LEGACY_TOOLS) still counts
      const lskip = (i) => legacyEffectsForm(DEV_SKIPS[i].effects, words);
      const lparts = { ...s.parts, logic: legacyLogicFingerprint(adventure, words), start: s.from === 'start' ? 'start' : lskip(s.from),
        goal: s.to === null ? s.goal : `skip:${lskip(s.to)}` };
      if (!hit && !hintTrail) for (const tool of LEGACY_TOOLS) { hit = cache.segments[sha(JSON.stringify({ ...lparts, tool }))]; if (hit) break; }
      if (hit && !hintTrail) { s.cached = hit; continue; }
      if (hintTrail) continue;
      // a miss: say what changed since this segment's last pass
      const last = Object.values(cache.segments).filter((c) => c.label === s.label).sort((a, b) => String(b.proved).localeCompare(String(a.proved)))[0];
      // (one recorded by the previous tool is compared in its own terms, so the old fingerprint's form is no "change")
      const mine = LEGACY_TOOLS.has(last?.parts?.tool) ? { ...lparts, tool: last.parts.tool } : s.parts;
      if (last?.parts) s.miss = Object.keys(s.parts).filter((p) => last.parts[p] !== mine[p]);
    }
    if (hintTrail) console.log('--cache: not used with --hint-trail (every trail needs its search, and the trail enters keypad codes only after their clues, a different proof)');
  }
  // --cache-status: fingerprint each segment, say proven (date) or stale, search nothing
  if (cacheStatus) {
    for (const [k, s] of segs.entries()) {
      const why = s.miss ? (s.miss.length ? `${s.miss.join(', ')} changed since its last pass` : 'its last pass did not finish clean') : 'never proven';
      console.log(`  [${k + 1}] ${s.label}: ${s.cached ? `proven (${String(s.cached.proved).slice(0, 10)}, ${Number(s.cached.result?.states ?? 0).toLocaleString()} states)` : `STALE (${why})`}`);
    }
    const stale = segs.filter((s) => !s.cached).length;
    const dates = segs.filter((s) => s.cached).map((s) => String(s.cached.proved).slice(0, 10)).sort();
    console.log(`proof status: ${segs.length - stale} of ${segs.length} segments proven${dates.length ? ` (${dates[0] === dates.at(-1) ? dates[0] : `${dates[0]} to ${dates.at(-1)}`})` : ''}${stale ? `, ${stale} stale: run the proof (--milestones --cache without --cache-status)` : ''}`);
    if (summaryJson) writeFileSync(summaryJson, JSON.stringify({ status: segs.map((s) => ({ label: s.label, proven: !!s.cached, proved: s.cached?.proved ?? null, changed: s.miss ?? null })) }));
    return;
  }
  const todo = segs.filter((s) => !s.cached);
  console.log(`${segs.length} segments${cache ? ` (${segs.length - todo.length} cached)` : ''}, ${jobs} at a time${process.execArgv.length ? ' (node ' + process.execArgv.join(' ') + ')' : ''}\n`);
  for (const [k, s] of segs.entries()) {
    if (s.cached) {
      s.result = { ...s.cached.result, cached: true }; s.wall = 0;
      process.stderr.write(`  [${k + 1}] ${s.label}: cached (proved ${String(s.cached.proved).slice(0, 10)})\n`);
    } else if (s.miss) process.stderr.write(`  [${k + 1}] ${s.label}: not cached: ${s.miss.length ? `${s.miss.join(', ')} changed since its last pass` : 'its last pass did not finish clean'}\n`);
  }
  // --cache: record a segment the moment it passes exhaustively, so a run killed later (a container restart) keeps it.
  // Node runs the close handlers one at a time and record() is synchronous, so writes never overlap (--jobs N); each
  // re-reads the file, merges this one entry and replaces the file atomically (temp file + rename).
  let recorded = 0;
  const record = (s) => {
    const r = s.result;
    if (!cache || hintTrail || !s.key || !r || r.cached || r.capped || r.locked > 0 || !r.canWin) return;
    const disk = readCache(cacheFile);
    for (const [key, c] of Object.entries(disk.segments)) if (c.label === s.label && c.parts?.options === s.parts.options) delete disk.segments[key];   // its older passes
    const { states, shortest, seconds, locked, deaths, transitions } = r;
    disk.segments[s.key] = { label: s.label, goal: s.goal, proved: new Date().toISOString(), parts: s.parts, result: { states, shortest, seconds, locked, deaths, transitions, canWin: true, capped: false } };
    const part = `${cacheFile}.${process.pid}.tmp`;
    writeFileSync(part, JSON.stringify(disk, null, 2) + '\n');
    renameSync(part, cacheFile);
    recorded++;
  };
  const runSeg = (s, k) => new Promise((done) => {
    const sum = join(tmp, `seg${k}.json`), md = join(tmp, `seg${k}.md`);
    const a = [...process.execArgv, self, adventurePath, ...(s.from === 'start' ? [] : ['--from-dev-skip', '--dev-skip', String(s.from)]),
      '--goal', s.goal, ...pass, '--summary-json', sum, ...(hintTrail ? ['--hint-trail', md] : [])];
    const t0 = Date.now();
    const child = spawn(process.execPath, a, { stdio: ['ignore', 'pipe', 'pipe'] });
    let outText = '', errText = '';
    child.stdout.on('data', (d) => { outText += d; });
    child.stderr.on('data', (d) => { errText += d; for (const line of String(d).split('\n')) if (line.trim()) process.stderr.write(`  [${k + 1}] ${line.trim()}\n`); });
    child.on('close', (code) => {
      let r = null; try { r = JSON.parse(readFileSync(sum, 'utf8')); } catch { /* crashed */ }
      s.result = r; s.code = code; s.out = outText; s.err = errText; s.wall = (Date.now() - t0) / 1000;
      if (hintTrail) { try { s.trail = readFileSync(md, 'utf8'); } catch { s.trail = null; } }
      const ok = r && r.canWin && r.locked === 0;
      record(s);   // --cache: saved before its ok line, so a run killed on seeing that line (or later) keeps this segment
      process.stderr.write(`  [${k + 1}] ${s.label}: ${r ? `${ok ? 'ok' : 'FAILED'}, ${r.states.toLocaleString()} states, ${r.seconds.toFixed(0)} s` : `crashed (exit ${code})`}\n`);
      done();
    });
  });
  let next = 0;
  const queue = segs.map((s, k) => [s, k]).filter(([s]) => !s.cached);
  await Promise.all(Array.from({ length: Math.min(jobs, queue.length) }, async () => { while (next < queue.length) { const [s, k] = queue[next++]; await runSeg(s, k); } }));
  // the table
  const rows = segs.map((s, k) => {
    const r = s.result;
    if (!r) return [k + 1, s.label, '-', '-', '-', '-', s.wall.toFixed(0), '-', '-', `CRASHED (exit ${s.code})`];
    if (r.cached) return [k + 1, s.label, r.states.toLocaleString(), r.locked, 'yes', r.shortest ?? '-', '-', '-', '-', `cached (proved ${String(s.cached.proved).slice(0, 10)})`];
    const verdict = r.locked > 0 ? `SOFT-LOCK (${r.locked})` : !r.canWin ? (r.timedOut ? 'not reached (out of time)' : r.capped ? 'not reached (capped)' : 'GOAL UNREACHABLE')
      : r.timedOut ? 'ok so far (out of time)' : r.capped ? 'ok (capped)' : 'ok';
    return [k + 1, s.label, r.states.toLocaleString(), r.locked, r.capped ? 'no' : 'yes', r.shortest ?? '-', r.seconds.toFixed(1),
      r.mbPerMillion === null ? '-' : r.mbPerMillion.toFixed(0), r.moves ? `${(100 * r.porSkipped / r.moves).toFixed(0)}%` : '-', verdict];
  });
  const head = ['#', 'segment', 'states', 'soft-locked', 'exhaustive', 'shortest', 'seconds', 'MB/1M states', 'moves reused', 'result'];
  const w = head.map((h, c) => Math.max(h.length, ...rows.map((r) => String(r[c]).length)));
  const line = (r) => '| ' + r.map((x, c) => String(x).padEnd(w[c])).join(' | ') + ' |';
  console.log(line(head)); console.log('|' + w.map((n) => '-'.repeat(n + 2)).join('|') + '|');
  for (const r of rows) console.log(line(r));
  const ran = segs.filter((s) => !s.result?.cached);
  const total = ran.reduce((a, s) => a + (s.result?.states || 0), 0), secs = ran.reduce((a, s) => a + (s.result?.seconds || 0), 0);
  const peak = Math.max(0, ...ran.map((s) => s.result?.peakBytes || 0));
  const nCached = segs.length - ran.length;
  console.log(`\n${total.toLocaleString()} states in all, ${secs.toFixed(0)} s of search, the biggest segment peaked at ${(peak / 2 ** 30).toFixed(2)} GB${nCached ? ` (${nCached} cached segment${nCached > 1 ? 's' : ''} not searched)` : ''}`);
  // --profile and --compare, per segment
  let older = null;
  if (compareFile) { try { older = JSON.parse(readFileSync(compareFile, 'utf8')); } catch (err) { console.log(`\n--compare: can't read ${compareFile}: ${err.message}`); } }
  if (PROFILE) for (const [k, s] of segs.entries()) {
    const p = s.result?.profile;
    if (!p) { if (!s.result?.cached) console.log(`\n--- segment ${k + 1}: ${s.label}: no profile ---`); continue; }
    console.log(`\n--- segment ${k + 1}: ${s.label} ---`);
    printProfile(p);
    if (older) {
      const o = (older.segments || []).find((x) => x.label === s.label);
      console.log(o ? `compared with ${compareFile}:\n${compareProfiles(o.result?.profile, p).join('\n')}` : `(no segment "${s.label}" in ${compareFile})`);
    }
  }
  // what went wrong, per failing segment
  let failed = 0, outOfTime = 0;
  for (const [k, s] of segs.entries()) {
    const r = s.result, bad = !r || r.locked > 0 || (!r.canWin && !r.timedOut);
    if (r && r.timedOut && !bad) outOfTime++;
    if (!bad) continue;
    failed++;
    console.log(`\n--- segment ${k + 1}: ${s.label} ---`);
    if (!r) { console.log((s.out + s.err).trim().split('\n').slice(-30).join('\n')); continue; }
    if (r.capped && !r.canWin) console.log(`  capped at --max before reaching the goal: run it with --profile and --compare to see which variable grew (name it before raising --max and the heap), or add a shortcut in between`);
    if (r.factsNeverMet?.length) console.log(`  goal facts never true in any explored state: ${r.factsNeverMet.join(', ')}`);
    const keep = s.out.split('\n').filter((l) => /^goal:|left out of the goal|dooming action|reachable via|GOAL UNREACHABLE|never entered|never obtained|never changed|ENGINE THREW/.test(l.trim()));
    console.log(keep.map((l) => '  ' + l.trim()).join('\n'));
  }
  if (args.includes('--verbose')) for (const [k, s] of segs.entries()) console.log(`\n=== segment ${k + 1}: ${s.label} ===\n${s.out}`);
  // the hint trails
  if (hintTrail) {
    let md = `# Hint trail: ${adventure.metadata?.title || adventurePath}\n\nThe shortest route through each milestone segment, with the hint the engine shows before each step.\n`;
    const counts = {};
    for (const [k, s] of segs.entries()) {
      md += `\n## Segment ${k + 1}: ${s.label}\n\n${s.trail || '_No trail (the segment did not finish)._\n'}`;
      for (const [kind, n] of Object.entries(s.result?.hintWarnings || {})) counts[kind] = (counts[kind] || 0) + n;
    }
    const summary = Object.entries(counts).map(([kind, n]) => `${n} ${kind}`).join(', ') || 'none';
    if (hintTrailFile) { writeFileSync(hintTrailFile, md); console.log(`\nhint trail → ${hintTrailFile} (warnings: ${summary})`); }
    else console.log('\n' + md + `\nhint warnings in all: ${summary}`);
  }
  // --cache: every segment that passed exhaustively was recorded as it finished (record() above)
  if (recorded) console.log(`\n--cache: ${recorded} segment${recorded > 1 ? 's' : ''} recorded in ${cacheFile}`);
  if (summaryJson) writeFileSync(summaryJson, JSON.stringify({ segments: segs.map((s) => ({ label: s.label, from: s.from, goal: s.goal, cached: !!s.result?.cached, result: s.result })) }));
  console.log(failed ? `\nFAILED: ${failed} of ${segs.length} segments soft-lock or can't reach their goal`
    : outOfTime ? `\nOUT OF TIME: ${outOfTime} of ${segs.length} segments stopped at --time-budget before finishing (no soft-lock found so far; not proven)`
      : `\nall ${segs.length} segments proven${segs.some((s) => s.result.capped) ? ' (some capped: see "exhaustive")' : ''}`);
  process.exitCode = failed ? 1 : outOfTime ? 3 : 0;
}
/** The --cache file ({ segments: { key: record } }); a missing file is an empty cache. */
function readCache(file) {
  if (!existsSync(file)) return { about: 'tools/softlock-search.mjs --milestones --cache: segments proven exhaustive with no soft-lock, by logic fingerprint (see the tool\'s header)', segments: {} };
  try { const c = JSON.parse(readFileSync(file, 'utf8')); c.segments ||= {}; return c; }
  catch (err) { console.error(`--cache: ${file} is not JSON (${err.message}); starting a new one`); return { segments: {} }; }
}
