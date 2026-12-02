// A screenshot of every room in every state it can be in, every person and pose, every death and the win,
// for the review panel's Art and Sound Director (and everyone else). Each stop starts from a fresh load.
//
//   node scenarios/tilly-and-the-attic-door/scripts/playthrough/tour.cjs <out-dir> [tour.json]
//
// tour.json: a list of stops { "name": "cell-night-dummy", "effects": [ ...engine effects to set the state... ],
//   "steps": [ ...optional play.cjs-style steps to run after (an action that kills, a pose) ... ], "wait": ms,
//   "until": ["camera_sweep", "watching"]: advance the game clock until that cycle is in that phase first,
//   "settle": ms to wait after load before setting the state (default 20000: the spoken opening; 0 to catch the opening itself),
//   "patrols": true (load with patrols on, unused in Tilly), "advance": seconds to run the game clock first }
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const out = process.argv[2] || 'tour-out';
const tour = JSON.parse(fs.readFileSync(process.argv[3] || path.join(__dirname, 'tour.json'), 'utf8'));
fs.mkdirSync(out, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const index = ['# Tilly and the Attic Door tour', ''];
  for (const stop of tour) {
    await page.goto(`http://localhost:5173/?play=tilly-and-the-attic-door${stop.patrols ? '' : '&noPatrols'}`);
    await page.waitForFunction(() => window.__engine, null, { timeout: 15000 });
    // Tilly's opening is three voiced lines on timers (about 19 s): let them finish so they don't land on the stop's picture.
    await page.waitForTimeout(stop.settle ?? 20000);
    await page.addStyleTag({ content: '[data-nudge-calls]{display:none!important}' });
    const lines = await page.evaluate(async ({ effects, steps, until, advance }) => {
      const e = window.__engine;
      const said = [];
      e.dismissMessages();
      if (effects) e.runEffects(effects);
      for (let n = 0; until && n < 60 && e.getCyclePhase(until[0]) !== until[1]; n++) e.advanceClock(0.5);
      for (let n = 0; advance && n < advance * 2; n++) e.advanceClock(0.5);
      for (const s of steps || []) {
        if (s.do === 'interact') e.interact(s.obj, s.verb, s.item);
        else if (s.do === 'combine') e.combineItems(s.a, s.b);
        else if (s.do === 'choose') {
          const d = e.getDialogue();
          const i = d ? d.choices.findIndex((c) => c.label.toLowerCase().includes(s.label.toLowerCase())) : -1;
          if (i >= 0) e.selectDialogueChoice(i);
        }
      }
      window.__bump && window.__bump();
      said.push(...e.getMessages());
      const over = e.isGameOver() ? e.getGameOverResult() : null;
      if (over) said.push(`GAME OVER (${over.won ? 'win' : 'lose'}): ${over.title || ''} ${over.text || ''}`);
      return said;
    }, stop);
    await page.waitForTimeout(stop.wait ?? 1500);
    const file = `${stop.name}.png`;
    await page.screenshot({ path: path.join(out, file) });
    index.push(`- **${stop.name}** (${file})${lines.length ? `: ${lines.join(' / ')}` : ''}`);
  }
  index.push('', `Page errors: ${errors.length ? errors.join(' | ') : 'none'}.`);
  fs.writeFileSync(path.join(out, 'index.md'), index.join('\n') + '\n');
  console.log(`tour: ${tour.length} stops, page errors ${errors.length}`);
  await browser.close();
})();
