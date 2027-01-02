#!/usr/bin/env node
// A screenshot of every room in every state it can be in, every person and pose, every death and the win,
// for the review panel's Art and Sound Director (and everyone else). Each stop starts from a fresh load.
//
//   node tools/playthrough/tour.cjs <adventure-id> <out-dir> [tour.json] [--settle ms] [--viewport WxH] [--base http://localhost:5173]
//
// --viewport: the browser window (default 1920x1080; e.g. 1440x900 or 1280x720 to see how a laptop sees it).
// --settle: how long to let the game run after loading, before setting a stop's state (default 2500 ms; a spoken
// opening on timers needs longer, or its lines land on every picture). A stop's own "settle" overrides it.
// tour.json defaults to adventures/<id>/scripts/playthrough/tour.json; its format is in tools/playthrough/README.md.
// In short, a list of stops: { "name": "cell-night", "effects": [ ...engine effects that set the state... ],
//   "steps": [ ...play.cjs-style interact/combine/choose/examine/keypad steps run after ... ], "wait": ms before the shot,
//   "until": ["camera_sweep", "watching"] (advance the game clock until that cycle is in that phase),
//   "settle": ms after load before the state is set (0 catches the opening itself),
//   "opening": true (the stop shoots the opening while it plays: by default every stop waits, after the settle, until
//   the opening's lines, poses and walks are done, skipping the lines as a player's Space does),
//   "patrols": true (load with patrols on), "tips": true (keep the first-play tips on; off by default, since every
//   stop is a fresh game that is handed its items at once), "advance": seconds to run the game clock first,
//   "until_end_card": true or seconds (wait, up to 90 s or that many in all, while a voice still plays or a line is
//   being said or waits its turn, then for the end card ([data-game-over]) before the shot: full screen holds the card
//   back until the last line has been read, so an ending told in several voiced lines takes as long as its voices),
//   (an expect may also say "in_front": [["cat_eating", "chair"]]: where the two sprites overlap, the first is on top)
//   "expect": { "line": "substring", "pose": "object id", "visible": [ids], "hidden": [ids], "game_over": "win" |
//   "lose" | true, "reason": "substring of the end line", "heroes": 1, "hero_match": "^gus_", "sprite_set": "float",
//   "hero_near": [x, y, within] (where she stands, 960x720; within defaults to 24), "hero_sheet": "tumble_over" (a
//   substring of the sheet her figure is drawn from), "foreground_over_hero": false (no view.foreground mask drawn over
//   her box) }
//   (checked at the moment
//   of the shot: the line on screen in the subtitles, and said by this stop, not left over from the load; the objects
//   shown or not; the game over and its line; how many heroes are drawn: the character unless he hides, plus every
//   pose of his that shows (start_hiding objects, play_pose steps, and visible objects whose id matches hero_match,
//   or --hero-match); a miss is a step error, so a stop can't claim a moment its picture doesn't show),
//   "capture": "on_expect" (shoot as soon as `expect` holds, instead of after the whole `wait`: the paused game is
//   stepped 100 ms at a time and checked after each step, up to `wait` of game time),
//   "dev_skip": N (stage the state setting.dev_skip N sets up first, then the stop's own effects),
//   "wait_for": "sprite:<object>" | "widget" | "dialogue" | "closeup" | "game_over" | "idle" (or a list): wait, up to
//   "wait_for_ms" (default 10000), until it is drawn on screen before the `wait` and the shot; never drawn is a step
//   error, so a keypad stop can't shoot an empty room or a death stop the room behind its card; "idle": until the
//   game has come to rest, common.idle with the words left on screen: delays, beats, poses and walks done),
//   "dark": true (the frame is meant to be near black: a dark room before the light),
//   "clicks": true (play the stop's steps through the player's own clicks, as play.cjs does: he walks to his stand
//   spot and into look/talk range first, so the shot shows him where a player would see him; with capture
//   "on_expect" the running game is frozen and checked every 100 ms after the last click instead of stepped; a {"do": "walk", "to": [x, y]} step walks him there as a click on the floor; a stop with a Hand or
//   item step and no "clicks" key is a warning: say true, or false where a click can't reach it),
//   "wait_timers": false (with "clicks": between steps, don't wait out the engine's timed work: a delay meant to fire
//   later, wherever he is by then, such as matches drying on the stove while he goes upstairs; walks, poses and the
//   lines waiting their turn are still waited for),
//   "score_ok": true (a win card may show a score of 0; otherwise a scored game's win card at 0 is a step error),
//   "phase_on_enter": true (run an advance_phase in the stop's effects as the game does, its on_enter lines and all; by
//   default a stop's phase is set first and silently, since a state's phase is where the game is, not a change seen
//   now: the Marguerite's "Afternoon, Ida…" used to play over nine stops, by radio even beside Teo on the launch),
//   "code_banner": true (show the banner of a password the stop's state has reached; by default it counts as shown
//   when the player got there, as a phase does: a code reached by the stop's steps still shows),
//   "fade": true (keep the room's fade up from black and the opening's wake: the tour hides the one and waits out the
//   other before any stop, settle 0 excepted),
//   expect "clear_of": {"hero" | object id: share} (the line's words and portrait cover at most that share of the
//   figure's box; the key "items" turns it round: the items column covers at most that share of the line, the
//   portrait and an open conversation panel, and passes when the column isn't drawn; "chip" the same for the status
//   chip, passing while it is faded out under them), "viewport": "844x390" (the stop shot in a window that size: a phone),
//   expect "frames": {object: n | [n, …]} (the sheet frame a sprite shows: a play_animation `frames` reaction),
//   expect "in_view": [CSS selector, …] (each matches an element drawn wholly inside the window: a phone's way out of a
//   long conversation, "[data-choice-leave]", and its scroll cue, "[data-dialogue-more-cue]"),
//   "hover": "hero" | object id | [x, y] (a 960x720 point: the dish beside his legs), "hold": item id (in hand first) (the mouse rests on it before the check; with expect "hover_name": "Amos" | null, the
//   name shown beside the cursor; an exit shows a pill instead, checked with expect "exit_hint": "The Swath"),
//   "hover_click": true (then a real mouse click there, so expect "line" reads what it
//   answers; "hover_click_wait" ms after it, default 1200),
//   "film": true | seconds | {"every": s, "max": s} (after the steps, a frame every 2 s or `every` s, written as
//   <name>_film_01.png…, with the subtitles on screen logged in index.md, until the game comes to rest or `max` s
//   (default 90): a climax or a finale filmed beat by beat; then the stop's own wait, expect and shot as usual) }
// The tour hides the room's fade up from black (its state jumps aren't arrivals; "fade": true keeps it, and the shot
// then waits it out), and a frame under 3% mean brightness is a step error unless the stop is marked "dark"
// (Blackmarsh's round 12 tour shot fifteen stops mid-fade, as near-black squares).
// Every id in expect.pose / expect.visible that has a sprite must also be drawn in the shot: in the page, inside the
// picture, not see-through (an object the engine shows but the screen doesn't, a cat behind a fade, is a miss).
// A stop named for a death, a pose or the win (death-*, pose-*, win-*, also after a number: 06-pose-ride; or with "kind": "death" | "pose" | "win") must
// say what it expects: without an `expect` it is a step error (the tour exits 1); --lenient makes it a warning.
// Every stop starts from a fresh load with the lines dismissed, and a line already on screen before the stop's state
// is set never counts as its expect (so a line left over from the opening or another stop can't match).
// The game's clock is paused for every shot, so the expect, the picture and the drawn check see one moment.
// Writes <out-dir>/<name>.png and <out-dir>/index.md. Exits 1 on page errors or a step that failed.
const fs = require('fs');
const path = require('path');
const { parseArgs, adventureInfo, defaultFile, load, idle, overlaps, itemsCover, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/tour.cjs <adventure-id> <out-dir> [tour.json] [--settle ms] [--viewport WxH] [--lenient] [--hero-match regex] [--base http://localhost:5173]';
/** The kind of moment a stop claims, from its "kind" or its name (death-…, pose-…, win-…): such a stop needs an expect. */
const kindOf = (stop) => stop.kind || (/(?:^|[-_\d])(death|pose|win)(?=$|[-_])/.exec(stop.name || '') || [])[1] || null;
/** The checks a stop of that kind should carry. */
const NEEDS = { death: '"game_over": "lose" (and "reason")', win: '"game_over": "win"', pose: '"pose" and "heroes": 1' };

/** A stop's "film": true (a frame every 2 s, up to 90 s), a number (every that many seconds) or {every, max}. */
const filmOf = (f) => ({ every: Math.max(0.5, Number(typeof f === 'object' ? f.every : f === true ? 2 : f) || 2),
  max: Math.max(1, Number(typeof f === 'object' ? f.max : 0) || 90) });

/** Why the element a selector names is not drawn in the picture now ('' if it is): missing, outside the window,
 *  no size, hidden, or see-through (its opacity, times its parents', under 0.1). */
async function drawn(page, selector) {
  return page.evaluate((sel) => {
    const els = [...document.querySelectorAll(sel)];
    if (!els.length) return 'not in the page';
    const reasons = [];
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) { reasons.push('no size'); continue; }
      if (r.right <= 0 || r.bottom <= 0 || r.left >= innerWidth || r.top >= innerHeight) { reasons.push('outside the window'); continue; }
      let op = 1, hidden = false;
      for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
        const cs = getComputedStyle(n);
        if (cs.display === 'none' || cs.visibility === 'hidden') { hidden = true; break; }
        op *= Number(cs.opacity);
      }
      if (hidden) { reasons.push('hidden'); continue; }
      if (op < 0.1) { reasons.push(`see-through (opacity ${op.toFixed(2)})`); continue; }
      return '';
    }
    return reasons.join(', ');
  }, selector);
}

const WAIT_FOR = { widget: '[data-keypad-look], [data-rhythm-stage]', dialogue: '[data-dialogue]', closeup: '[data-closeup-layer]', game_over: '[data-game-over]' };
/** Wait until a stop's wait_for is drawn; returns why not after `ms` ('' once it is). */
async function waitDrawn(page, what, ms, paused) {
  if (what === 'idle') {
    if (!paused) return (await idle(page, { maxMs: ms, lines: false })) ? '' : `the game was still busy after ${ms} ms`;
    // the clock is held for the stop: step it on until nothing timed is left (the UI's walks run on that clock too)
    for (const until = Date.now() + ms; Date.now() < until;) {
      if (!(await page.evaluate(() => window.__engine.isBusy({ lines: false }) || !!(window.__uiBusy && window.__uiBusy())))) return '';
      await page.clock.runFor(100);
      await page.waitForTimeout(30);
    }
    return `the game was still busy after ${ms} ms`;
  }
  const m = /^sprite:(.+)$/.exec(what);
  const sel = m ? `[data-frame][data-object-id="${m[1]}"], [data-sprite-object="${m[1]}"]` : WAIT_FOR[what];
  if (!sel) return `unknown (use sprite:<object>, ${Object.keys(WAIT_FOR).join(', ')})`;
  const until = Date.now() + ms;
  let why = '';
  do {
    why = await drawn(page, sel);
    if (!why) return '';
    if (paused) await page.clock.runFor(100);   // the game's clock is held for the stop: step it on
    await page.waitForTimeout(100);
  } while (Date.now() < until);
  return `not drawn within ${ms} ms (${why})`;
}

/** Wait until no room fade-in is running (GameView's black: held while the room's picture decodes, then its
 *  room-fade-in animation); '' when done, else why not. */
async function roomFadeDone(page, ms) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const fading = await page.evaluate(() => !!document.querySelector('[data-room-fade="hold"]') || document.getAnimations().some((a) => a.animationName === 'room-fade-in' && a.playState === 'running')).catch(() => false);
    if (!fading) return '';
    await page.waitForTimeout(100);
  }
  return `the room was still fading in after ${ms} ms`;
}

const DARK_FRAME = 0.03;
/** A screenshot's mean brightness, 0 to 1 (Rec. 601 luma over every pixel), or null when no PNG reader is installed. */
async function meanBrightness(png) {
  let canvas;
  try { canvas = require('canvas'); } catch { return null; }
  const img = await canvas.loadImage(png);
  const c = canvas.createCanvas(img.width, img.height);
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, img.width, img.height).data;
  let sum = 0;
  for (let i = 0; i < d.length; i += 4) sum += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  return sum / (d.length / 4) / 255;
}

async function main(argv) {
  let viewport = { width: 1920, height: 1080 };
  const vi = argv.indexOf('--viewport');
  if (vi >= 0) {
    const m = /^(\d+)x(\d+)$/.exec(argv[vi + 1] || '');
    if (!m) { console.error(`--viewport takes WxH, e.g. 1440x900\n${USAGE}`); process.exit(1); }
    viewport = { width: Number(m[1]), height: Number(m[2]) };
    argv = argv.slice(0, vi).concat(argv.slice(vi + 2));
  }
  // a death, pose or win stop with no expect fails the tour unless --lenient (--strict, the old switch, is now the default)
  const strict = !argv.includes('--lenient');
  argv = argv.filter((a) => a !== '--strict' && a !== '--lenient');
  const hm = argv.indexOf('--hero-match');
  const heroMatch = hm >= 0 ? argv[hm + 1] : '';
  if (hm >= 0) argv = argv.slice(0, hm).concat(argv.slice(hm + 2));
  const { pos, opts, base } = parseArgs(argv, USAGE, { settle: 2500 });
  const id = pos[0];
  const out = pos[1] || path.join('playthrough-out', id, 'tour');
  const tour = JSON.parse(fs.readFileSync(pos[2] || defaultFile(id, 'tour.json'), 'utf8'));
  const { title, dir } = adventureInfo(id);
  const adventure = JSON.parse(fs.readFileSync(path.join(dir, 'adventure.json'), 'utf8'));
  const skips = [].concat(adventure.setting?.dev_skip || []);
  let openingRests;   // undefined until a stop has waited for the opening; false: it never rests, don't wait again
  const sprited = new Set((adventure.objects || []).filter((o) => o.sprite).map((o) => o.id));
  fs.mkdirSync(out, { recursive: true });

  const { chromium } = require('playwright');
  const browser = harnessTag(await chromium.launch(), 'tour');
  const page = await browser.newPage({ viewport });
  // The game's clock (timers, frames, Date) is Playwright's, running at real speed, so the tour can stop it for the
  // shot: a screenshot takes half a second or more on a busy machine, longer than a pose step lasts (Tilly climbs
  // into the armchair in 0.75 s), so a picture taken while the game runs can't be checked against the state.
  await page.clock.install();
  const errors = [];
  const stepErrors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const index = [`# ${title} tour`, ''];
  const warnings = [];
  for (const stop of tour) {
    const kind = kindOf(stop);
    if (kind && !stop.expect) {
      const m = `${stop.name}: a ${kind} stop with no "expect" (add ${NEEDS[kind]}), so nothing proves the picture shows it`;
      if (strict) stepErrors.push(m); else warnings.push(m);
    }
    // the Marguerite's round 15 (the builder: a stop's Hand on the puffer was shot with her across the room, since the
    // step ran on the engine): a stop with a Hand or item step says how it plays, clicks or not
    if (stop.clicks === undefined && (stop.steps || []).some((st) => st?.do === 'interact' && (st.verb === 'hand' || st.verb === 'use_item'))) {
      warnings.push(`${stop.name}: a Hand or item step played on the engine, so the shot shows the hero wherever the state left him, not at his stand spot: set "clicks": true (or "clicks": false where a click can't reach it)`);
    }
    // a stop's state hands items over at once, so the one-time items tip would show on every stop: tips are off
    // unless the stop asks for them ("tips": true)
    // "viewport": "844x390": this stop is shot in a window that size (a phone held sideways), the rest in the tour's
    await page.setViewportSize(stop.viewport ? (() => { const [w, h] = String(stop.viewport).split('x').map(Number); return { width: w, height: h }; })() : viewport);
    if (!page.url().startsWith(base)) await page.goto(base);   // localStorage needs the game's origin
    await page.evaluate(([k, off]) => { try { off ? localStorage.setItem(k, '1') : localStorage.removeItem(k); } catch { /* */ } },
      [`kq-tips-off:${id}`, !stop.tips]).catch(() => {});
    // the intro cinematic is skipped (a 20 s opening outlasts the wait for the wake); "fade": true plays it, wake and all
    await load(page, base, id, stop.patrols, stop.settle ?? opts.settle, stop.fade ? '' : 'skipIntro');
    // a stop's state jumps rooms at once, and the game's fade up from black (GameView's room-fade-in, on a timer the
    // paused clock holds) is not a real arrival: hidden, so no shot is a black square (Blackmarsh's round 12 tour shot
    // fifteen stops mid-fade); "fade": true keeps it for a stop about the fade itself
    if (!stop.fade) await page.addStyleTag({ content: '[data-room-fade], div[style*="room-fade-in"] { display: none !important; }' }).catch(() => {});
    // the opening's wake (its black hold, then the eyes opening) runs on the game's timers: let it finish before a stop
    // pauses the clock, or every stop shot on its expect is taken through the closed eyes (unless it shoots the wake)
    if (!stop.fade && !(stop.settle === 0)) {
      await page.waitForFunction(() => !document.querySelector('[data-eye-open], [data-wake-hold]'), null, { timeout: 15000 })
        .catch(() => warnings.push(`${stop.name}: the opening's wake was still on screen after 15 s`));
    }
    // a spoken or staged opening (lines said in turn with input locked, a wake pose, a walk-in) is still playing after
    // the settle. A stop that looks or clicks would act while it runs, which no player can; a stop that jumps to a
    // state drops the opening's timed work but not the pose it had reached: either way the shot shows the hero still
    // in the opening's pose (Halfmoon's round 18: Amos asleep at the table under a later line, and waking in his
    // chair with the cat already fed). So every stop first lets the opening come to rest, skipping its lines as a
    // player's Space does (the poses and walks still take their time). A stop that shoots the opening itself says
    // "settle": 0, "fade": true or "opening": true. An opening that never rests (a looping delay) is waited for once.
    if (!stop.fade && stop.settle !== 0 && !stop.opening && openingRests !== false) {
      const rested = await idle(page, { maxMs: 25000, onPoll: () => page.keyboard.press('Space').catch(() => {}) });
      if (!rested && openingRests === undefined) warnings.push(`${stop.name}: the opening had not come to rest after 25 s; stops are shot without waiting for it`);
      openingRests = rested;
    }
    const subsNow = () => page.evaluate(() => [...document.querySelectorAll('[data-subtitle-style]')].map((n) => n.innerText).join(' ').replace(/\s+/g, ' ')).catch(() => '');
    const before = await subsNow();   // a line already on screen from the load can't count as this stop's
    let effects = stop.effects;
    const pre = [];
    if (stop.dev_skip !== undefined) {
      const sk = skips[stop.dev_skip];
      if (!sk) pre.push(`no setting.dev_skip ${stop.dev_skip} (the adventure has ${skips.length})`);
      else effects = [...(sk.effects || []), ...(effects || [])];
    }
    // The game is held still (its clock paused, the page left 100 ms to draw what it already holds) while the
    // expect is checked, the picture taken and the sprites looked for, so all three see the same moment.
    const freeze = async () => {
      // pauseAt takes a moment still to come: the page's now plus a little (more if the clock got there first)
      for (const ahead of [20, 100, 400]) {
        try { await page.clock.pauseAt((await page.evaluate(() => Date.now())) + ahead); break; } catch (err) {
          if (ahead === 400 || !/past/.test(String(err))) throw err;
        }
      }
      await page.waitForTimeout(100);
    };
    // a stop that shoots the moment its expect holds is paused from before its steps: the pose or line they start
    // can't come and go while the tour is still getting to its first check (a slow evaluate on a busy machine)
    // (with "clicks" the game must run for him to walk there: those stops are polled instead, frozen and checked every
    // 100 ms after the last click, so a deed played away from the thing (the engine's own interact never walks him) is
    // never the shot: Blackmarsh's polish round 10 caught Gus palming the air in the middle of the yard)
    const stepped = !!(stop.expect && stop.capture === 'on_expect' && !stop.until_end_card && !stop.clicks);   // the end card needs the game running
    const polled = !!(stop.expect && stop.capture === 'on_expect' && !stop.until_end_card && stop.clicks);
    if (stepped) await freeze();
    // "clicks": true plays the stop's steps through the player's own click handlers after the state is set, as
    // play.cjs does: he walks to his stand spot (and into look and talk range) before the thing answers, so the shot
    // shows him there, not across the room. Each step waits until the game is at rest (the words left on screen); after
// the last one the tour waits only until he has arrived, then the stop's `wait` as usual.
    const clickSteps = !!stop.clicks && !stepped && (stop.steps || []).length > 0;
    const r = await page.evaluate(async ({ effects, steps, until, advance, phase_on_enter: phaseOnEnter, code_banner: codeBanner }) => {
      const e = window.__engine;
      const said = [];
      const bad = [];
      e.dismissMessages();
      if (effects) {
        e.cancelDelays();   // a jump in state drops the opening's (or any) timed lines still waiting
        // a state's phase is where the game is, not a change the player sees now: set it first and silently (its
        // on_enter's lines were said when the player got there, and what it shows or hides is in the state already),
        // so the room is drawn as a player arrives in it; "phase_on_enter": true runs the phase change as the game does
        if (!phaseOnEnter) for (const x of effects) if (x && x.type === 'advance_phase' && x.phase) e._currentPhaseId = x.phase;
        e.runEffects(phaseOnEnter ? effects : effects.filter((x) => !(x && x.type === 'advance_phase')));
        // the same for a password the state has reached: its banner came up when the player got there, not now
        // ("code_banner": true keeps it); a code the stop's steps reach still shows
        if (!codeBanner && e.takePasswordReveals) { if (e.checkPasswords) e.checkPasswords(); e.takePasswordReveals(); }
      }
      for (let n = 0; until && n < 60 && e.getCyclePhase(until[0]) !== until[1]; n++) e.advanceClock(0.5);
      for (let n = 0; advance && n < advance * 2; n++) e.advanceClock(0.5);
      for (const s of steps || []) {
        try {
          if (s.do === 'interact') e.interact(s.obj, s.verb, s.item);
          else if (s.do === 'combine') e.combineItems(s.a, s.b);
          else if (s.do === 'examine') e.examineItem(s.item, s.verb || 'look');
          else if (s.do === 'back') e.navigateBack();
          // a keypad the stop's effects opened: its keys entered as a player presses them (submitted every code length)
          else if (s.do === 'keypad') {
            const w = e.getActiveWidget(); if (!w) { bad.push('no keypad is open'); continue; }
            const sol = w.config?.solution; const len = (typeof sol === 'string' ? sol.split('') : sol ?? []).length || s.keys.length;
            for (let i = 0; i + len <= s.keys.length && e.getActiveWidget(); i += len) e.submitWidget(s.keys.slice(i, i + len).map(String));
          } else if (s.do === 'choose') {
            const d = e.getDialogue();
            const i = d ? d.choices.findIndex((c) => c.label.toLowerCase().includes(s.label.toLowerCase())) : -1;
            if (i >= 0) e.selectDialogueChoice(i); else bad.push(`no choice containing "${s.label}"`);
          } else if (s.do === 'walk') bad.push('a walk step needs "clicks": true');
          else bad.push(`unknown step "do": ${JSON.stringify(s.do)}`);
        } catch (err) { bad.push(String(err)); }
      }
      window.__playPending && window.__playPending();   // the voices start with their lines, as after a click
      // as after a click: a traverse or walk-in the steps started is drawn (__bump alone left the hero at the route's end)
      if (window.__engineChanged) window.__engineChanged(); else if (window.__bump) window.__bump();
      said.push(...e.getMessages());
      const over = e.isGameOver() ? e.getGameOverResult() : null;
      if (over) said.push(`GAME OVER (${over.won ? 'win' : 'lose'}): ${over.title || ''} ${over.text || ''}`);
      return { said, bad };
    }, { ...stop, effects, steps: clickSteps ? [] : stop.steps });
    if (clickSteps) {
      let clickBefore = '';
      for (const [k, st] of stop.steps.entries()) {
        if (k > 0) await idle(page, { maxMs: 30000, lines: 'last', timers: stop.wait_timers !== false });
        // a choice waits for its conversation to be on screen (a Talk walks him over and says hello first)
        if (st.do === 'choose') {
          const why = await waitDrawn(page, 'dialogue', 15000, stepped);
          if (why) r.bad.push(`choose "${st.label}": the conversation ${why}`);
        }
        clickBefore = await page.evaluate(() => {
          const e = window.__engine; e.dismissMessages();
          return JSON.stringify([e.getMessages(), e.getCurrentView().id, e.getHeroPosesShown ? e.getHeroPosesShown() : [], e.isGameOver(), !!e.getDialogue(), !!e.getActiveWidget(), e.getCharacterPlacement()?.sprite_set ?? null, !!(e.getCutscene && e.getCutscene())]);
        });
        const bad = await page.evaluate((st) => {
          const e = window.__engine; const w = window;
          if (st.do === 'interact') return w.__playerClick(st.obj, st.item ? 'use_item' : st.verb, st.item) ? null : `the click on ${st.obj} was refused`;
          if (st.do === 'combine') { const res = w.__playerCombine(st.a, st.b); return res && res.success === false ? `${st.a} and ${st.b} don't combine` : null; }
          if (st.do === 'examine') { w.__playerExamine(st.item); return null; }
          if (st.do === 'back') { w.__playerBack(); return null; }
          // a walk to a spot on the floor, as a player's click there (a floor zone that sets a flag: the Marguerite's moray)
          if (st.do === 'walk') return w.__playerWalk && w.__playerWalk(st.to[0], st.to[1]) ? null : `the walk to ${st.to} was refused`;
          if (st.do === 'choose') {
            const d = e.getDialogue(); const i = d ? d.choices.findIndex((c) => c.label.toLowerCase().includes(st.label.toLowerCase())) : -1;
            if (i < 0) return `no choice containing "${st.label}"`;
            w.__playerChoose(i); return null;
          }
          return `unknown step "do": ${JSON.stringify(st.do)}`;
        }, st);
        if (bad) r.bad.push(bad);
      }
      // the last step: only until he has walked there and the thing answers (its pose or line is the shot's moment;
      // since Halfmoon's round 24 one of his own sets played on him, or a cutscene, answers too: a climax with no line)
      // the stop's own `wait` and `wait_for` then apply as usual)
      // a stop that ends on a walk (a hover check beside him) waits only for the walk to end: a walk says nothing
      const lastWalk = stop.steps[stop.steps.length - 1]?.do === 'walk';
      if (lastWalk) await idle(page, { maxMs: 30000, lines: 'last' });
      else await page.waitForFunction((before) => {
        const e = window.__engine;
        const now = JSON.stringify([e.getMessages(), e.getCurrentView().id, e.getHeroPosesShown ? e.getHeroPosesShown() : [], e.isGameOver(), !!e.getDialogue(), !!e.getActiveWidget(), e.getCharacterPlacement()?.sprite_set ?? null, !!(e.getCutscene && e.getCutscene())]);
        return now !== before;
      }, clickBefore, { timeout: 15000, polling: 50 }).catch(() => r.bad.push('clicks: nothing answered within 15 s of the last click'));
      r.said.push(...await page.evaluate(() => window.__engine.getMessages()));
    }
    r.bad.unshift(...pre);
    for (const w of [].concat(stop.wait_for || [])) {
      const why = await waitDrawn(page, w, stop.wait_for_ms ?? 10000, stepped);
      if (why) r.bad.push(`wait_for ${w}: ${why}`);
    }
    if (stop.film) {
      // "film": a frame every few seconds of a moment that plays out (a climax, a finale), its captions logged, until
      // the game is at rest (no line said or waiting, no timed work, no voice) or the film's cap; then the stop's shot
      const { every, max } = filmOf(stop.film);
      if (stepped) r.bad.push('film: not with capture "on_expect" (the film needs the game running)');
      else {
        const frames = [];
        const t0 = Date.now();
        for (let n = 1; ; n++) {
          const f = `${stop.name}_film_${String(n).padStart(2, '0')}.png`;
          await page.screenshot({ path: path.join(out, f) });
          const at = ((Date.now() - t0) / 1000).toFixed(1);
          frames.push(`${f} (${at} s)${(await subsNow()) ? `: "${(await subsNow()).slice(0, 90)}"` : ''}`);
          const busy = await page.evaluate(() => {
            const e = window.__engine;
            return !!(e && ((e.isTalking && e.isTalking()) || (e.getQueuedLines && e.getQueuedLines().length) || e.isBusy({ lines: false })));
          }).catch(() => false);
          if (!busy || Date.now() - t0 >= max * 1000) break;
          await page.waitForTimeout(every * 1000);
        }
        index.push(`- **${stop.name}** film, ${frames.length} frame(s) every ${every} s:`, ...frames.map((x) => `  - ${x}`));
      }
    }
    if (stop.until_end_card) {
      // The card waits for the ending's last line to be read, so first wait while a voice is still playing (or a line
      // is being said, waits its turn, or timed work is pending), then for the card itself; both within the cap
      const secs = typeof stop.until_end_card === 'number' ? stop.until_end_card : 90;
      const t0 = Date.now();
      const talking = () => page.evaluate(() => {
        const e = window.__engine;
        if (document.querySelector('[data-game-over]')) return false;
        return !!(e && ((e.isTalking && e.isTalking()) || (e.getQueuedLines && e.getQueuedLines().length) || e.isBusy({ lines: false })));
      });
      while (Date.now() - t0 < secs * 1000 && await talking()) await page.waitForTimeout(200);
      const left = Math.max(1000, secs * 1000 - (Date.now() - t0));
      await page.waitForSelector('[data-game-over]', { timeout: left })
        .catch(() => r.bad.push(`until_end_card: no end card within ${secs} s (voices and lines ended after ${((Date.now() - t0 - left) / 1000).toFixed(1)} s)`));
    }
    // a win card that reads "Score: 0" in a scored game is a staged ending, not one a player reaches: start the stop
    // from a password, a dev_skip or effects that give the real score ("score_ok": true when 0 is the point)
    if (!stop.score_ok) {
      const zero = await page.evaluate(() => {
        const e = window.__engine;
        const over = e.isGameOver() ? e.getGameOverResult() : null;
        return !!(over && over.won && e.getAdventure().setting.max_score && e.getScore() === 0 && document.querySelector('[data-game-over]'));
      });
      if (zero) r.bad.push('the win card says Score: 0: start the stop from a password or dev_skip with the real score, or set "score_ok": true');
    }
    // "hover": "hero" (or an object id): the mouse rests on the middle of the hero's body (or the thing) before the
    // check, so expect "hover_name" can read the name shown beside the cursor (Halfmoon's first-room panel round 2:
    // "Table" was named over Amos's coat); the label shows only for a mouse, never on touch
    if (stop.hover) {
      // "hold": an item id in hand first (the name a hover shows depends on it: an item he answers himself)
      if (stop.hold) await page.evaluate((id) => { window.__holdItem && window.__holdItem(id); }, stop.hold);
      if (stop.hold) await page.waitForTimeout(200);
      const at = await page.evaluate((h) => {
        if (Array.isArray(h)) {   // [x, y]: a point of the picture, 960x720 (a thing beside the hero, not his middle)
          const v = document.querySelector('[data-game-view]');
          const r = v && v.getBoundingClientRect();
          return r && r.width ? { x: r.x + (h[0] / 960) * r.width, y: r.y + (h[1] / 720) * r.height } : null;
        }
        const n = document.querySelector(h === 'hero' ? '[data-character]' : `[data-object-id="${h}"]`);
        const b = n && n.getBoundingClientRect();
        return b && b.width ? { x: b.x + b.width / 2, y: b.y + b.height * (h === 'hero' ? 0.4 : 0.5) } : null;
      }, stop.hover);
      if (!at) r.bad.push(`hover: ${stop.hover} is not drawn`);
      else {
        await page.mouse.move(at.x, at.y); await page.waitForTimeout(300);
        // "hover_click": true: then a real mouse click there, so expect "line" reads what that click answers (with the
        // item in hand: Halfmoon's first-room panel round 4, the matches on his coat answered as the table behind him)
        if (stop.hover_click) {
          const name = await page.evaluate(() => document.querySelector('[data-hover-name]')?.textContent?.trim() || null);
          await page.mouse.click(at.x, at.y);
          await page.waitForTimeout(stop.hover_click_wait ?? 1200);
          r.said.push(...await page.evaluate(() => window.__engine.getMessages()));
          await page.mouse.move(at.x, at.y);   // the label shows again for the hover_name check
          await page.waitForTimeout(300);
          // the name is checked before the click (the line said over him hides the label)
          const want = stop.expect?.hover_name;
          if (want !== undefined && name !== want) r.bad.push(`expect: the hover name is ${JSON.stringify(name)}, expected ${JSON.stringify(want)}`);
        }
      }
    }
    const ex = stop.hover_click && stop.expect ? { ...stop.expect, hover_name: undefined } : stop.expect;   // checked before the click
    const check = () => page.evaluate(({ x, before, said, heroMatch }) => {
      const e = window.__engine;
      const shown = new Set(e.getVisibleObjects().map((o) => o.id));
      const subs = [...document.querySelectorAll('[data-subtitle-style]')].map((n) => n.innerText).join(' ').replace(/\s+/g, ' ');
      const miss = [];
      if (x.line && !subs.includes(x.line)) miss.push(`line "${x.line}" not on screen${subs ? ` (showing "${subs.slice(0, 60)}")` : ''}`);
      else if (x.line && before.includes(x.line) && !said.some((l) => l.includes(x.line))) miss.push(`line "${x.line}" was already on screen before the stop (left over from the load), not said by it`);
      for (const id of [x.pose, ...(x.visible || [])].filter(Boolean)) if (!shown.has(id)) miss.push(`${id} not shown`);
      for (const id of x.hidden || []) if (shown.has(id)) miss.push(`${id} still shown`);
      if (x.game_over !== undefined && x.game_over !== false) {
        const over = e.isGameOver() ? e.getGameOverResult() : null;
        if (!over) miss.push(`no game over (expected ${x.game_over === true ? 'one' : `a ${x.game_over}`})`);
        else if (x.game_over === 'win' && !over.won) miss.push(`a death, not the win: ${over.title || ''} ${String(over.text || '').slice(0, 60)}`);
        else if (x.game_over === 'lose' && over.won) miss.push('the win, not a death');
        else if (x.reason && !String(over.text || '').includes(x.reason) && !String(over.title || '').includes(x.reason)) miss.push(`the end line is not "${x.reason}" (it is "${String(over.text || '').slice(0, 60)}")`);
      }
      // hover_name: the name beside the cursor (with "hover"); null: no name at all
      if (x.hover_name !== undefined) {
        const n = document.querySelector('[data-hover-name]');
        const got = n ? n.textContent.trim() : null;
        if (got !== x.hover_name) miss.push(`the hover name is ${JSON.stringify(got)}, expected ${JSON.stringify(x.hover_name)}`);
      }
      // exit_hint: a substring of the way-out pill shown under the cursor (with "hover" on an exit: an exit shows
      // its pill, "↓ The Swath", instead of a hover name)
      if (x.exit_hint !== undefined) {
        const got = [...document.querySelectorAll('[data-exit-hint]')].map((n) => n.textContent.trim()).join(' ');
        if (!got.includes(x.exit_hint)) miss.push(`the exit hint is ${JSON.stringify(got || null)}, expected ${JSON.stringify(x.exit_hint)}`);
      }
      // facing: the way the hero faces at the shot ("down": she says her line to us, Ground Rule 27; the Marguerite's
      // first room, Dec 27 2026: catch-alls were said side-on or with her back to us)
      if (x.facing) {
        const f = e.getCharacterPlacement() && e.getCharacterPlacement().facing;
        if (f !== x.facing) miss.push(`the hero faces "${f}", expected "${x.facing}"`);
      }
      // sprite_set: the set the hero is drawn in at the shot (a stop afloat must show her floating, not standing)
      if (x.sprite_set) {
        const set = e.getCharacterPlacement() && e.getCharacterPlacement().sprite_set;
        if (set !== x.sprite_set) miss.push(`the hero is drawn in "${set}", expected "${x.sprite_set}"`);
      }
      // hero_sheet: a substring of the sheet the hero is drawn from at the shot ([data-character]'s picture): a carry
      // drawn with a pose set (the falls' `tumble_over`), which the placement's sprite_set doesn't name
      const heroEl = document.querySelector('[data-character]');
      if (x.hero_sheet) {
        const sheets = heroEl ? [heroEl, ...heroEl.querySelectorAll('*')].map((n) => (n.getAttribute('src') || '') + n.style.backgroundImage).join(' ') : '';
        if (!sheets.includes(x.hero_sheet)) miss.push(`the hero is not drawn from "${x.hero_sheet}"`);
      }
      // foreground_over_hero: false: no view.foreground mask drawn now whose polygon's box meets the hero's box (the
      // falls' fern cut Nell in two as she went over the lip, Dec 27 2026)
      if (x.foreground_over_hero === false) {
        const masks = e.getForeground();
        const hr = heroEl && heroEl.getBoundingClientRect();
        for (const img of document.querySelectorAll('[data-foreground]')) {
          const m = masks[Number(img.getAttribute('data-foreground'))];
          if (!m || !hr) continue;
          const r = img.getBoundingClientRect();
          const xs = m.polygon.map(([px]) => r.left + (px / 960) * r.width), ys = m.polygon.map(([, py]) => r.top + (py / 720) * r.height);
          if (Math.min(hr.right, Math.max(...xs)) > Math.max(hr.left, Math.min(...xs)) && Math.min(hr.bottom, Math.max(...ys)) > Math.max(hr.top, Math.min(...ys))) {
            miss.push(`foreground mask ${img.getAttribute('data-foreground')} is drawn over the hero`);
          }
        }
      }
      // hero_near: [x, y, within]: where she stands at the shot (960x720), so a reach can't play a room away from
      // what it reaches for (the Marguerite's log page, polish round 2)
      if (Array.isArray(x.hero_near)) {
        const [hx, hy, within = 24] = x.hero_near;
        const at = e.getCharacterPosition ? e.getCharacterPosition() : null;
        if (!at) miss.push('no hero position');
        else if (Math.hypot(at.x - hx, at.y - hy) > within) miss.push(`the hero stands at (${Math.round(at.x)}, ${Math.round(at.y)}), expected within ${within} of (${hx}, ${hy})`);
      }
      // frames (also checked after the shot): with capture "on_expect" the shot waits for the frame, so a pose's shot
      // lands on its hands-down frame, not the stoop it opens on (Halfmoon's first-room panel round 2)
      for (const [oid, want] of Object.entries(x.frames || {})) {
        const n = document.querySelector(`[data-frame][data-object-id="${oid}"], [data-sprite-object="${oid}"]`);
        const got = n ? Number(n.getAttribute('data-frame')) : null;
        if (!(Array.isArray(want) ? want.includes(got) : got === want)) miss.push(`${oid} shows frame ${got === null ? '(not drawn)' : got}, expected ${JSON.stringify(want)}`);
      }
      // in_view: CSS selectors each of which must match an element drawn wholly inside the window (Follow the Water's
      // polish round 10: a phone's long question list, its way out and its scroll cue: "[data-choice-leave]")
      for (const sel of x.in_view || []) {
        const n = document.querySelector(sel); const r = n && n.getBoundingClientRect();
        if (!r || !r.width || !r.height) miss.push(`${sel} not drawn`);
        else if (r.top < 0 || r.left < 0 || r.bottom > innerHeight + 0.5 || r.right > innerWidth + 0.5) miss.push(`${sel} not wholly in the window`);
      }
      if (x.heroes !== undefined) {
        const re = (x.hero_match || heroMatch) ? new RegExp(x.hero_match || heroMatch) : null;
        const poses = new Set([...(e.getHeroPosesShown ? e.getHeroPosesShown() : []), ...[...shown].filter((id) => re && re.test(id))].filter((id) => shown.has(id)));
        const n = (e.isHiding() ? 0 : 1) + poses.size;
        if (n !== x.heroes) miss.push(`${n} heroes drawn, expected ${x.heroes} (${e.isHiding() ? '' : 'the character, '}${[...poses].join(', ') || 'no poses'})`);
      }
      return miss;
    }, { x: ex, before, said: r.said, heroMatch });
    const missed = async () => {
      if (!ex) return [];
      const miss = (await check()).map((m) => `expect: ${m}`);
      for (const oid of [ex.pose, ...(ex.visible || [])].filter((x) => x && sprited.has(x))) {
        const why = await drawn(page, `[data-frame][data-object-id="${oid}"], [data-sprite-object="${oid}"]`);
        if (why) miss.push(`expect: ${oid} is shown by the engine but not drawn in the picture (${why})`);
      }
      // clear_of: {"hero" or object id: largest share}: the line's words and portrait cover at most that share of the
      // figure's drawn box (Follow the Water's polish round 8: on a phone Don Tito's answer and face hid Nell and him)
      for (const [who, most] of Object.entries(ex.clear_of || {})) {
        const got = await page.evaluate(([w]) => {
          // "items": the items column must keep off the words, the portrait and an open conversation panel (Follow the
          // Water's polish round 9: on a phone 'Items ›' and the Lighter lay over Don Tito's questions)
          if (w === 'items' || w === 'chip') {
            // "chip": the status chip, which fades out under them (Blackmarsh's polish round 9: on a phone it drew
            // over the top-left corner of Ruiz's dialogue panel); faded, it covers nothing
            const tray = document.querySelector(w === 'chip' ? '[data-status-line]' : '[data-items-tray]');
            if (tray && w === 'chip' && Number(getComputedStyle(tray).opacity) < 0.05) return 0;
            const t = tray && tray.getBoundingClientRect();
            if (!t || t.width < 1) return 0;
            let worst = 0;
            for (const n of document.querySelectorAll('[data-subtitle-style], [data-lines] [data-portrait], [data-dialogue-panel], [data-dialogue] [data-portrait]')) {
              const r = n.getBoundingClientRect();
              if (r.width < 1) continue;
              const hid = Math.max(0, Math.min(t.right, r.right) - Math.max(t.left, r.left)) * Math.max(0, Math.min(t.bottom, r.bottom) - Math.max(t.top, r.top));
              worst = Math.max(worst, hid / Math.max(1, Math.min(t.width * t.height, r.width * r.height)));
            }
            return worst;
          }
          // an object id also matches the props that stand in for it (tito_sprite__react_tito_nod while he answers)
          const fig = w === 'hero' ? document.querySelector('[data-character]')
            : [...document.querySelectorAll(`[data-frame][data-object-id^="${w}"], [data-sprite-object^="${w}"]`)].find((n) => { const r = n.getBoundingClientRect(); return r.width > 1 && getComputedStyle(n).visibility !== 'hidden' && Number(getComputedStyle(n).opacity) > 0.05; });
          if (!fig) return null;
          const f = fig.getBoundingClientRect();
          const parts = [...document.querySelectorAll('[data-subtitle-style], [data-lines] [data-portrait]')].map((n) => n.getBoundingClientRect());
          let hid = 0;
          for (const r of parts) hid += Math.max(0, Math.min(f.right, r.right) - Math.max(f.left, r.left)) * Math.max(0, Math.min(f.bottom, r.bottom) - Math.max(f.top, r.top));
          return hid / Math.max(1, f.width * f.height);
        }, [who]);
        if (got === null) miss.push(`expect: clear_of: ${who} is not drawn`);
        else if (got > most && who === 'chip') miss.push(`expect: clear_of: the status chip covers ${(got * 100).toFixed(0)}% of the line or the conversation panel (at most ${(most * 100).toFixed(0)}%)`);
        else if (got > most && who === 'items') miss.push(`expect: clear_of: the items column covers ${(got * 100).toFixed(0)}% of the line or the conversation panel (at most ${(most * 100).toFixed(0)}%)`);
        else if (got > most) miss.push(`expect: clear_of: the line covers ${(got * 100).toFixed(0)}% of ${who} (at most ${(most * 100).toFixed(0)}%)`);
      }
      // frames: {object: frame or [frames]}: the sheet column the sprite shows at the shot (a reaction played by
      // play_animation `frames`: the crab's claws up, Sully pointing), read off the drawn element's data-frame
      for (const [oid, want] of Object.entries(ex.frames || {})) {
        const got = await page.evaluate((id) => {
          const n = document.querySelector(`[data-frame][data-object-id="${id}"], [data-sprite-object="${id}"]`);
          return n ? Number(n.getAttribute('data-frame')) : null;
        }, oid);
        const ok = Array.isArray(want) ? want.includes(got) : got === want;
        if (!ok) miss.push(`expect: ${oid} shows frame ${got === null ? '(not drawn)' : got}, expected ${JSON.stringify(want)}`);
      }
      // in_front: [[a, b], …]: where sprite a's and sprite b's boxes overlap, a is the one drawn on top (the browser's
      // own answer, elementsFromPoint), so a chair can't be drawn over the cat eating beside it
      for (const [a, b] of ex.in_front || []) {
        const why = await page.evaluate(([a, b]) => {
          const el = (id) => document.querySelector(`[data-frame][data-object-id="${id}"], [data-sprite-object="${id}"]`);
          const A = el(a), B = el(b);
          if (!A || !B) return `${!A ? a : b} is not drawn`;
          const ra = A.getBoundingClientRect(), rb = B.getBoundingClientRect();
          const x0 = Math.max(ra.left, rb.left), x1 = Math.min(ra.right, rb.right), y0 = Math.max(ra.top, rb.top), y1 = Math.min(ra.bottom, rb.bottom);
          if (x1 <= x0 || y1 <= y0) return null;   // they don't overlap: nothing to be behind
          const saved = [A, B].map((n) => n.style.pointerEvents);
          A.style.pointerEvents = B.style.pointerEvents = 'auto';
          const first = document.elementsFromPoint((x0 + x1) / 2, (y0 + y1) / 2).find((n) => n === A || n === B || A.contains(n) || B.contains(n));
          [A, B].forEach((n, i) => { n.style.pointerEvents = saved[i]; });
          return first && (first === A || A.contains(first)) ? null : `${b} is drawn over ${a}`;
        }, [a, b]);
        if (why) miss.push(`expect: in_front: ${why}`);
      }
      return miss;
    };
    let miss;
    if (stepped) {
      // step the paused game (paused before the steps) 100 ms at a time (up to `wait` of game time) and check after each step, so a moment
      // no shorter than a step can't slip between two checks however slow the machine is (polling a running game
      // could: one check took longer than Tilly's 0.8 s climb down on a busy machine)
      const now = () => page.evaluate(() => Date.now());
      const until = (await now()) + (stop.wait ?? 1500);
      for (;;) {
        miss = await missed();
        if (!miss.length || (await now()) >= until) break;
        await page.clock.runFor(100);
        await page.waitForTimeout(30);   // the page draws what the step changed (React renders off the clock)
      }
      // the game stays paused on the moment; the room's fade up from black runs on the page's own (CSS) time
      const fadeWhy = await roomFadeDone(page, stop.wait_for_ms ?? 10000);
      if (fadeWhy) r.bad.push(fadeWhy);
    } else if (polled) {
      // a clicks stop shot as soon as its expect holds: the game runs (he walks), frozen for each check so the shot is
      // the state checked, resumed while it doesn't hold yet, up to `wait` after the last click's answer
      const t0 = Date.now();
      for (;;) {
        await freeze();
        miss = await missed();
        if (!miss.length || Date.now() - t0 >= (stop.wait ?? 1500)) break;
        await page.clock.resume();
        await page.waitForTimeout(100);
      }
      const fadeWhy = await roomFadeDone(page, stop.wait_for_ms ?? 10000);
      if (fadeWhy) r.bad.push(fadeWhy);
    } else {
      await page.waitForTimeout(stop.wait ?? 1500);
      // a room change fades up from black (view.enter_fade, 1.8 s): wait it out, or the shot is a black frame
      const fadeWhy = await roomFadeDone(page, stop.wait_for_ms ?? 10000);
      if (fadeWhy) r.bad.push(fadeWhy);
      await freeze();
      miss = await missed();
    }
    // every picture on the page loaded: an <img> whose src just changed keeps drawing the old picture until the new
    // one arrives, so a stop that changes room and shoots at once (capture "on_expect") showed the new room's pose
    // over the old room's painting (Follow the Water's bamboo chop over the crash, round 17)
    await page.waitForFunction(() => [...document.images].every((i) => i.complete), null, { timeout: 5000 }).catch(() => {});
    const file = `${stop.name}.png`;
    const shot = await page.screenshot({ path: path.join(out, file) });
    // a near-black frame shows nothing to judge (a fade caught mid-way, a dark room no light reached) unless the stop
    // says the dark is the point ("dark": true)
    const lum = await meanBrightness(shot);
    if (lum !== null && lum < DARK_FRAME && !stop.dark) miss.push(`the frame is ${(lum * 100).toFixed(1)}% bright (under ${DARK_FRAME * 100}%): a fade or an unlit room; mark the stop "dark": true if the dark is the point`);
    // boxes that cover each other in the shot (subtitle, password banner, keypad, HUD) are a step error
    for (const o of await overlaps(page)) miss.push(`overlap: ${o}`);
    for (const o of (await itemsCover(page)).errors) miss.push(`items cover the room: ${o}`);
    await page.clock.resume();
    r.bad.push(...miss);
    for (const b of r.bad) stepErrors.push(`${stop.name}: ${b}`);
    index.push(`- **${stop.name}** (${file})${r.said.length ? `: ${r.said.join(' / ')}` : ''}${r.bad.length ? ` STEP ERROR: ${r.bad.join('; ')}` : ''}`);
  }
  for (const w of warnings) console.log(`warning: ${w}`);
  index.push('', `Page errors: ${errors.length ? errors.join(' | ') : 'none'}. Step errors: ${stepErrors.length}.${warnings.length ? ` Warnings: ${warnings.join('; ')}.` : ''}`);
  fs.writeFileSync(path.join(out, 'index.md'), index.join('\n') + '\n');
  console.log(`${id} tour: ${tour.length} stops, page errors ${errors.length}, step errors ${stepErrors.length}${warnings.length ? `, ${warnings.length} warning(s) (stops with no expect, allowed by --lenient)` : ''}`);
  for (const m of stepErrors) console.log(`  step error: ${m}`);
  await browser.close();
  return { pageErrors: errors.length, stepErrors: stepErrors.length };
}

module.exports = { main };
if (require.main === module) {
  main(process.argv.slice(2)).then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; })
    .catch((e) => { console.error(e); process.exit(1); });
}
