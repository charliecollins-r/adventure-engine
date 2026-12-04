// Shared by play.cjs and tour.cjs: arguments, the scenario's title, loading the game in a browser.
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
    else if (argv[i].startsWith('--') && argv[i].slice(2) in numeric) opts[argv[i].slice(2)] = Number(argv[++i]);
    else if (argv[i] === '-h' || argv[i] === '--help') { console.log(usage); process.exit(0); }
    else pos.push(argv[i]);
  }
  if (!pos[0]) { console.error(usage); process.exit(1); }
  return { pos, opts, base: base.replace(/\/$/, '') };
}

function scenarioInfo(id) {
  const file = path.join(ROOT, 'scenarios', id, 'scenario.json');
  if (!fs.existsSync(file)) { console.error(`no scenario at ${path.relative(ROOT, file)}`); process.exit(1); }
  const s = JSON.parse(fs.readFileSync(file, 'utf8'));
  return { dir: path.dirname(file), title: (s.metadata && s.metadata.title) || id };
}

// the scenario's own route.json / tour.json, if none was named
const defaultFile = (id, name) => path.join(ROOT, 'scenarios', id, 'scripts', 'playthrough', name);

async function load(page, base, id, patrols, settle) {
  await page.goto(`${base}/?play=${encodeURIComponent(id)}${patrols ? '' : '&noPatrols'}`);
  await page.waitForFunction(() => window.__engine, null, { timeout: 15000 });
  await page.waitForTimeout(settle);
  await page.addStyleTag({ content: '[data-nudge-calls]{display:none!important}' });   // the right-click badge covers the top of the picture
}

/**
 * Wait until the game has come to rest instead of sleeping a fixed time: the engine has nothing scheduled
 * (engine.isBusy(): lines being said or waiting, delays, sequence beats, a cutscene or traverse to start) and the
 * player is animating nothing (window.__uiBusy(): a walk, a traverse, a lock_input line, a cinematic).
 * `lines: false` doesn't wait for the words (read a line while it is still on screen). Resolves true once it has been
 * at rest for `still` ms, false if `maxMs` passes first (a looping delay, a long cutscene): the caller decides.
 */
async function idle(page, { maxMs = 15000, lines = true, still = 200 } = {}) {
  const t0 = Date.now(); let restSince = 0;
  while (Date.now() - t0 < maxMs) {
    const busy = await page.evaluate((lines) => {
      const e = window.__engine;
      return !e || e.isBusy({ lines }) || !!(window.__uiBusy && window.__uiBusy());
    }, lines);
    if (busy) restSince = 0;
    else if (!restSince) restSince = Date.now();
    else if (Date.now() - restSince >= still) return true;
    await page.waitForTimeout(50);
  }
  return false;
}

module.exports = { ROOT, parseArgs, scenarioInfo, defaultFile, load, idle };
