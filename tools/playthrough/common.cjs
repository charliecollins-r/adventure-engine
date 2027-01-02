// Shared by play.cjs and tour.cjs: arguments, the adventure's title, loading the game in a browser.
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', '..');

// positional arguments plus --base <url> and any numeric --<name> <value> options named in `numeric`
function parseArgs(argv, usage, numeric = {}) {
  const pos = [];
  const opts = { ...numeric };
  let base = process.env.PLAYTHROUGH_BASE || 'http://localhost:5173';
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--base') base = argv[++i];
    else if (argv[i] === '--telemetry') continue;   // harnessTag reads it
    else if (argv[i].startsWith('--') && argv[i].slice(2) in numeric) opts[argv[i].slice(2)] = Number(argv[++i]);
    else if (argv[i] === '-h' || argv[i] === '--help') { console.log(usage); process.exit(0); }
    else pos.push(argv[i]);
  }
  if (!pos[0]) { console.error(usage); process.exit(1); }
  return { pos, opts, base: base.replace(/\/$/, '') };
}

function adventureInfo(id) {
  const file = path.join(ROOT, 'adventures', id, 'adventure.json');
  if (!fs.existsSync(file)) { console.error(`no adventure at ${path.relative(ROOT, file)}`); process.exit(1); }
  const s = JSON.parse(fs.readFileSync(file, 'utf8'));
  return { dir: path.dirname(file), title: (s.metadata && s.metadata.title) || id };
}

// the adventure's own route.json / tour.json, if none was named
const defaultFile = (id, name) => path.join(ROOT, 'adventures', id, 'scripts', 'playthrough', name);

async function load(page, base, id, patrols, settle, query = '') {
  await page.goto(`${base}/?play=${encodeURIComponent(id)}${patrols ? '' : '&noPatrols'}${query ? `&${query}` : ''}`);
  await page.waitForFunction(() => window.__engine, null, { timeout: 15000 });
  await page.waitForTimeout(settle);
  await page.addStyleTag({ content: '[data-nudge-calls]{display:none!important}' });   // the right-click badge covers the top of the picture
}

/**
 * Wait until the game has come to rest instead of sleeping a fixed time: the engine has nothing scheduled
 * (engine.isBusy(): lines being said or waiting, delays, sequence beats, a cutscene or traverse to start) and the
 * player is animating nothing (window.__uiBusy(): a walk, a traverse, a lock_input line, a cinematic).
 * `lines: false` doesn't wait for the words (read a line while it is still on screen); `lines: 'last'` waits for the
 * lines still waiting their turn but not the one being said (the screenshot after a step keeps the last line up).
 * Resolves true once it has been
 * at rest for `still` ms, false if `maxMs` passes first (a looping delay, a long cutscene): the caller decides.
 * `onPoll` (async) runs at every poll, e.g. to collect the lines said meanwhile.
 * `timers: false` doesn't wait for the engine's timed work (a `delay_then` still to come, a sequence beat): a long
 * delay meant to fire later, wherever the player is by then, is not waited out before the next click (Halfmoon's
 * `matches-dry-upstairs`: waiting for the matches to dry before the stair click said their line downstairs). Walks,
 * traverses, cutscenes, object runs, a staged moment and the player's own animation are still waited for.
 */
async function idle(page, { maxMs = 15000, lines = true, still = 200, onPoll = null, timers = true } = {}) {
  const t0 = Date.now(); let restSince = 0;
  while (Date.now() - t0 < maxMs) {
    if (onPoll) await onPoll();
    const busy = await page.evaluate(([lines, timers]) => {
      const e = window.__engine;
      if (!e) return true;
      // timers: false: everything isBusy() counts but the pending timers (the same reads as busyReasons below)
      const isBusy = (o) => (timers ? e.isBusy(o)
        : (o.lines !== false && (e.isTalking() || e.getQueuedLines().length > 0 || (e.voiceWaiters || []).length > 0))
          || !!e._pendingCutscene || !!e._traverse || !!e._walkIn || (e._lineRider !== null && e._lineRider !== undefined)
          || e.getObjectMoves().length > 0);
      const engineBusy = lines === 'last' ? isBusy({ lines: false }) || e.getQueuedLines().length > 0 : isBusy({ lines });
      // a staged moment (a sequence that says a lock_input line) with beats still to come: a beat waiting on a voice
      // mark isn't timed work, so without this a route could act in its pauses (the Marguerite's climax, round 15)
      const staged = typeof e.isLockedMoment === 'function' && e.isLockedMoment();
      return engineBusy || staged || !!(window.__uiBusy && window.__uiBusy());
    }, [lines, timers]);
    if (busy) restSince = 0;
    else if (!restSince) restSince = Date.now();
    else if (Date.now() - restSince >= still) return true;
    await page.waitForTimeout(50);
  }
  return false;
}

/** What keeps the game from resting (for a log line when idle() gives up): only what idle() itself waits on, with the
 *  same `lines` mode (with lines: 'last' a line being said is not a reason: idle() lets it stay on screen), each with
 *  what holds it (the timer count, the voice and how long it has played, the object being run). Round 20 of the
 *  Marguerite: the log listed every reason, the line being said and the input lock included, which idle() never read. */
function busyReasons(page, { lines = 'last' } = {}) {
  return page.evaluate((lines) => {
    const e = window.__engine; const r = [];
    if (!e) return ['no engine'];
    if (lines !== 'last' && lines !== false && e.isTalking && e.isTalking()) {
      const v = e.voicePlaying;
      r.push(`a line is being said${v ? ` (voice ${v.file}, ${((Date.now() - v.at) / 1000).toFixed(1)} s in)` : ''}`);
    }
    const q = e.getQueuedLines ? e.getQueuedLines() : [];
    if (q.length && lines !== false) r.push(`${q.length} line(s) waiting their turn ("${String(q[0]).slice(0, 40)}")`);
    if (lines === true && e.voiceWaiters && e.voiceWaiters.length) r.push(`${e.voiceWaiters.length} beat(s) waiting for a voice`);
    if (e.pendingWork > 0) r.push(`${e.pendingWork} timer(s) running (a delay or a sequence beat)`);
    if (e._pendingCutscene) r.push('a cutscene the player has not started');
    if (e._traverse) r.push('a traverse the player has not taken');
    if (e._walkIn) r.push('a walk-in the player has not taken');
    if (e._lineRider !== null && e._lineRider !== undefined) r.push('the hero riding a line');
    const moves = e.getObjectMoves ? e.getObjectMoves() : [];
    if (moves.length) r.push(`object run(s): ${moves.map((m) => m.object ?? m.id ?? '?').join(', ')}`);
    if (e.isLockedMoment && e.isLockedMoment()) r.push(`a staged moment (a lock_input sequence) still playing (${e.lockedWork ?? 0} locked beat(s), lines ${JSON.stringify((e._lines || []).map((l) => String(l).slice(0, 30)))})`);
    if (window.__uiBusy && window.__uiBusy()) r.push('the player is animating (a walk, a traverse, a cinematic)');
    return r;
  }, lines);
}

/** The on-screen boxes that must never cover each other: the subtitle, the password banner, the keypad and the HUD's
 *  controls (items tab or tray, hint, ☰, score, status line, room name) and the verb label. Returns one line per pair that intersects by
 *  more than 4 px each way, e.g. "password banner over subtitle"; empty when the screen reads cleanly. A box that is
 *  invisible (no size, display none, opacity 0, faded HUD) is not counted. */
function overlaps(page) {
  return page.evaluate(() => {
    const parts = [
      ['subtitle', '[data-subtitle-style]'], ['password banner', '[data-code-reveal]'], ['keypad', '[data-keypad-look]'],
      ['items tab', '[data-items-tab]'], ['items', '[data-items-tray][data-items-open]'], ['hint button', '[data-hint-button]'],
      ['menu button', '[data-hud-menu]'], ['score', '[data-score]'], ['status line', '[data-status-line]'], ['room name', '[data-room-name]'],
      ['verb label', '[data-verb-label]'], ['meters', '[data-meters]'], ['line portrait', '[data-lines] [data-portrait]'],
      ['item tip', '[data-item-tip]'], ['verb nudge', '[data-verb-nudge="shown"]'],
    ];
    const seen = (el) => {
      for (let e = el; e && e !== document.body; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) < 0.05) return false;
      }
      return true;
    };
    const boxes = [];
    for (const [name, sel] of parts) {
      for (const el of document.querySelectorAll(sel)) {
        const r = el.getBoundingClientRect();
        if (r.width < 2 || r.height < 2 || !seen(el)) continue;
        boxes.push({ name, el, r });
      }
    }
    // the verb label lives in the picture (GameView), not the HUD's layout: it is checked against the HUD too
    const hud = (n) => !['subtitle', 'password banner', 'keypad', 'verb label', 'line portrait', 'item tip', 'verb nudge'].includes(n);
    const out = [];
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.name === b.name || (hud(a.name) && hud(b.name))) continue;   // the HUD lays itself out; nested boxes are one thing
      if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
      const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      // the right-click badge sits on the top band's edge on a phone: even a 3 px overlap shows on its frame
      const min = a.name === 'verb nudge' || b.name === 'verb nudge' ? 1 : 4;
      if (w > min && h > min) out.push(`${a.name} over ${b.name} (${Math.round(w)}x${Math.round(h)} px)`);
    }
    return out;
  });
}

/** The item tray over the room's clickable things (a playtester, Dec 27 2026: at 1016x900 Follow the Water's right-hand
 *  ways out lay under the items, so a click on the way out picked up the bananas). Returns `{ errors, notes }`: an
 *  error for an open tray's button (not one the mouse is over: a peek opened from the tab covers on purpose) over
 *  any hotspot, sprite or hit pad that takes clicks, or the closed tab blocking a way out (across more than half its
 *  width: itemTray.ts blocksExit); a note for the tab over any other thing or the edge of a wide way out (it moves to
 *  the first clear spot on the edge, client/src/itemTray.ts, and some rooms have none). */
function itemsCover(page) {
  return page.evaluate(() => {
    const e = window.__engine;
    const tray = document.querySelector('[data-items-tray]');
    const errors = [], notes = [];
    if (!tray || !e) return { errors, notes };
    const seen = (el) => { for (let x = el; x && x !== document.body; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) < 0.05) return false; } return true; };
    if (!seen(tray)) return { errors, notes };
    const things = [];
    for (const el of document.querySelectorAll('[data-game-view] [data-object-id], [data-game-view] [data-object-hit-pad]')) {
      if (tray.contains(el) || el.closest('[data-character]')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2 || getComputedStyle(el).pointerEvents === 'none' || !seen(el)) continue;
      const id = el.getAttribute('data-object-id') || el.getAttribute('data-object-hit-pad');
      things.push({ id, r, exit: !!e.isExit(id) });
    }
    const over = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 4 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 4;
    const peek = tray.matches(':hover');
    const open = tray.hasAttribute('data-items-open');
    for (const b of tray.querySelectorAll('button')) {
      const r = b.getBoundingClientRect();
      if (r.width < 2) continue;
      const name = b.getAttribute('data-item-id') || (b.hasAttribute('data-items-tab') ? 'items tab' : 'items button');
      for (const t of things) {
        if (!over(r, t.r)) continue;
        const line = `${name} over \`${t.id}\`${t.exit ? ' (a way out)' : ''}`;
        const blocks = Math.min(r.right, t.r.right) - Math.max(r.left, t.r.left) > 0.5 * t.r.width;
        if (open && !peek) errors.push(line);
        else if (!open && t.exit && blocks) errors.push(line);
        else if (!open) notes.push(line);
      }
    }
    return { errors, notes };
  });
}


/**
 * Telemetry tagging (client/src/telemetry.ts): every page this browser opens carries `telemetry=harness&tool=<tool>`,
 * added to its address by an init script before the app reads it, so a run against the public site or the desktop app
 * is counted as ours (source "harness"), never as a player. Against the dev server (localhost) nothing is added and
 * nothing is sent, unless PLAYTHROUGH_TELEMETRY=1 or --telemetry asks to test the telemetry itself.
 */
function harnessTag(browser, tool) {
  const optIn = process.env.PLAYTHROUGH_TELEMETRY === '1' || process.argv.includes('--telemetry');
  const script = ({ tool, optIn }) => {
    try {
      const local = /^(localhost|127(\.\d+){3}|\[::1\]|0\.0\.0\.0)$/.test(location.hostname);
      if (local && !optIn) return;
      const u = new URL(location.href);
      if (u.searchParams.get('telemetry') === 'off' || u.searchParams.has('telemetry')) return;
      u.searchParams.set('telemetry', 'harness');
      u.searchParams.set('tool', tool);
      history.replaceState(history.state, '', u.toString());
    } catch { /* about:blank and the like */ }
  };
  const arg = { tool: String(tool).replace(/[^a-z0-9_-]/gi, '').slice(0, 40), optIn };
  const newContext = browser.newContext.bind(browser);
  browser.newContext = async (...a) => { const ctx = await newContext(...a); await ctx.addInitScript(script, arg); return ctx; };
  const newPage = browser.newPage.bind(browser);
  browser.newPage = async (...a) => { const page = await newPage(...a); await page.context().addInitScript(script, arg); return page; };
  return browser;
}

module.exports = { ROOT, harnessTag, parseArgs, adventureInfo, defaultFile, load, idle, busyReasons, overlaps, itemsCover };
