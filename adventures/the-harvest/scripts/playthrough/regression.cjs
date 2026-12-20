// Browser regression tests: one check per bug found in playtesting, so each stays fixed.
// Usage: node regression.cjs   (dev server on :5173)
const { chromium } = require('playwright');
const { passSplash } = require('./lib.cjs');
let failures = 0; const fail = (m) => { failures++; console.log('  FAIL', m); }; const ok = (m) => console.log('ok   ' + m);
const URL = require('./lib.cjs').BASE + '/';
const PLAY = URL + '?play=the-harvest';

async function page(b, { audioHang = false } = {}) {
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  p.on('pageerror', (e) => fail('page error: ' + e.message));
  await p.addInitScript(() => {
    window.__plays = []; const op = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { window.__plays.push({ src: this.src.split('/').pop(), t: performance.now(), el: this }); return op.call(this); };
  });
  // A browser that never reports the narration clip's length (Safari-like): hang that request forever.
  if (audioHang) await p.route('**/intro/audio/v2/voice/w01.mp3', () => {});
  return p;
}
const eyeState = (p) => p.evaluate(() => { const e = document.querySelector('[data-eye-open]'); return e ? +getComputedStyle(e).opacity : -1; });
const inRoom = (p) => p.evaluate(() => !document.querySelector('[data-intro-cinematic]') && !!window.__engine);

(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });

  // 1. Skipping the intro reaches a visible first room (the eyes open; nothing stays black)
  {
    const p = await page(b);
    await p.goto(PLAY); await p.waitForSelector('[data-skip-intro]'); await p.waitForTimeout(1500); await p.click('[data-skip-intro]');
    await p.waitForTimeout(11000);
    const eye = await eyeState(p);
    if (!(await inRoom(p)) || (eye !== -1 && eye > 0.05)) fail(`after skipping, the room is still dark (eye overlay ${eye})`); else ok('skip intro: the first room is visible within 11 s');
    await p.close();
  }
  // 2. Same, when the browser never reports the narration's length (the wake-up must not wait forever)
  {
    const p = await page(b, { audioHang: true });
    await p.goto(PLAY); await p.waitForSelector('[data-skip-intro]'); await p.waitForTimeout(1000); await p.click('[data-skip-intro]');
    await p.waitForTimeout(13000);
    const eye = await eyeState(p);
    if (eye !== -1 && eye > 0.05) fail(`audio length never known: the screen stays black (eye overlay ${eye})`); else ok('narration length unknown: the wake-up still opens the eyes');
    await p.close();
  }
  // 3. Wake-up order: black, the eyes open, the narrator, he stands, then the verb nudge; the message is the spoken text
  {
    const p = await page(b);
    await p.goto(PLAY); await p.waitForSelector('[data-skip-intro]'); await p.click('[data-skip-intro]');
    // the black hold is 0.4 s since the crash moved next to the wake-up: catch the overlay as soon as it mounts
    let firstEye = -1;
    for (let i = 0; i < 60 && firstEye < 0; i++) { firstEye = await eyeState(p); if (firstEye < 0) await p.waitForTimeout(25); }
    if (firstEye < 0.95) fail('no black hold before the eyes open'); else ok('wake-up starts black');
    // the whole screen is black during the hold: no subtitle of the line about to be spoken
    if (/Why am I wet/.test(await p.evaluate(() => document.body.innerText))) fail('the wake-up line shows over the black hold'); else ok('no subtitle over the black hold');
    await p.waitForTimeout(2300);   // the line starts 0.6 s in; he is still lying there
    const tipEarly = await p.evaluate(() => document.querySelector('[data-verb-nudge]')?.dataset.verbNudge === 'shown');
    if (tipEarly) fail('the verb nudge shows while he is still lying down'); else ok('no verb nudge while he lies there');
    const msg = await p.evaluate(() => document.body.innerText);
    if (!/Why am I wet/.test(msg)) fail('wake-up message is not the narrated text'); else ok('wake-up message matches the narration clip');
    const voiced = await p.evaluate(() => window.__plays.some((x) => x.src === 'w01.mp3'));
    if (!voiced) fail('the wake-up narration did not play'); else ok('the wake-up narration plays');
    await p.waitForTimeout(22000);
    const tip = await p.evaluate(() => document.querySelector('[data-verb-nudge]')?.dataset.verbNudge === 'shown');
    if (!tip) fail('the verb nudge never shows after he stands'); else ok('the verb nudge shows once he is standing');
    await p.close();
  }
  // 4. The opening never plays a voice line twice at once, and no Stasis Hold ambience leaks into the spacewalk
  {
    const p = await page(b);
    await p.goto(PLAY);
    let bad = null;
    for (let i = 0; i < 16 && !bad; i++) {
      bad = await p.evaluate(() => {
        const live = window.__plays.filter((x) => !x.el.paused && /\/v2\/[cp]\d/.test(x.src)).map((x) => x.src);
        if (live.length !== new Set(live).size) return 'a voice line plays twice at once: ' + live;
        const room = window.__plays.filter((x) => /haunted|ambient_ship_drone|ambient_lab|ambient_industrial|music_stasis/.test(x.src)).map((x) => x.src);
        return room.length ? 'Stasis Hold sound under the spacewalk: ' + room : null;
      });
      await p.waitForTimeout(1000);
    }
    if (bad) fail(bad); else ok('opening: no doubled voice lines, no room ambience from elsewhere');
    await p.close();
  }
  // 5. Main menu: the play door opens Community, where the showcase's Play starts the intro; the Menu button comes back to the menu
  {
    const p = await page(b);
    await p.goto(URL); await p.waitForTimeout(2000);
    if (!(await passSplash(p))) fail('the splash would not let the menu through');
    const title = await p.evaluate(() => document.querySelector('[data-title-screen]')?.innerText || '');
    if (!/The Harvest/i.test(title) || !(await p.$('[data-door="community"]'))) fail('the title screen has no Harvest and no way in to play');
    else {
      await p.click('[data-door="community"]'); await p.waitForTimeout(800);
      const card = await p.evaluate(() => document.querySelector('[data-adventure-card="the-harvest"]')?.innerText || '');
      if (!/The Harvest/.test(card) || !/Made by/i.test(card) || !(await p.$('[data-menu-page="community"] [data-adventure-card="the-harvest"] [data-play-community]'))) fail('Community has no Harvest showcase card with a Play button');
      else {
        ok('Community leads with The Harvest as the showcase');
        // the voices' credit is in the card's About panel (credits moved off the menu page into AdventureCard)
        await p.click('[data-adventure-card="the-harvest"] [data-made-toggle]'); await p.waitForTimeout(400);
        const credits = await p.evaluate(() => document.querySelector('[data-adventure-card="the-harvest"] [data-card-credits]')?.innerText || '');
        if (!/elevenlabs\.io/i.test(credits)) fail(`ElevenLabs credit missing from the card's About (${credits.slice(0, 80)})`); else ok('the ElevenLabs credit shows in the card\'s About');
        await p.click('[data-adventure-card="the-harvest"] [data-made-close]'); await p.waitForTimeout(300);
        // metadata.status "under_construction": the card says so, and Play shows a notice first (Escape backs out, Play anyway starts)
        const building = await p.$('[data-adventure-card="the-harvest"][data-under-construction] [data-card-construction]');
        await p.click('[data-adventure-card="the-harvest"] [data-play-community]'); await p.waitForTimeout(600);
        if (building) {
          if (!(await p.$('[data-construction-notice="the-harvest"]'))) fail('Play on an under-construction adventure showed no notice');
          else {
            await p.keyboard.press('Escape'); await p.waitForTimeout(300);
            if ((await p.$('[data-construction-notice]')) || !(await p.$('[data-menu-page="community"]'))) fail('Escape did not close the under-construction notice back to Community');
            else ok('the under-construction notice shows on Play and Escape backs out');
            await p.click('[data-adventure-card="the-harvest"] [data-play-community]'); await p.waitForTimeout(600);
            await p.click('[data-construction-play]');
          }
        }
        await p.waitForTimeout(1500);
      }
    }
    if (!(await p.evaluate(() => !!document.querySelector('[data-intro-cinematic]') || window.__engine?.currentViewId === 'intro_spacewalk'))) fail('Play did not start the opening'); else ok('main menu: Play starts the opening (the narrated lead-in, then the spacewalk)');
    if ((await p.evaluate(() => window.__audioSources())).some((x) => /^menu_(ambience|stargazer)/.test(x))) fail('the menu ambience plays on into the game'); else ok('Play stops the menu ambience');
    await p.click('[data-skip-intro]'); await p.waitForTimeout(1500);
    await p.click('[data-hud-menu]'); await p.waitForTimeout(300);
    await p.click('[data-hud-menu-panel] button:has-text("Menu")'); await p.waitForTimeout(1500);
    if (!(await p.$('[data-title-screen]'))) fail('Menu did not return to the title screen'); else ok('the Menu button returns to the title screen');
    const notMenu = (xs) => xs.filter((x) => !/^menu_(ambience|stargazer)/.test(x));
    const left = notMenu(await p.evaluate(() => window.__audioSources()));
    if (left.length) fail(`sound still playing on the menu: ${left.join(', ')}`); else ok('Main menu cuts every sound');
    await p.waitForTimeout(4000);
    const later = await p.evaluate(() => window.__audioSources());
    if (notMenu(later).length) fail(`a sound started on the menu after leaving: ${notMenu(later).join(', ')}`); else ok('nothing from the old game starts on the menu');
    // the title theme is the menu's own <audio data-menu-audio> (never tracked by audioBus), fading back in after a game
    const theme = await p.evaluate(() => window.__plays.filter((x) => x.el.dataset.menuAudio === '1' && !x.el.paused).map((x) => x.el.src.split('/').pop()));
    if (!theme.length) fail('the title theme is not playing on the menu'); else ok(`the menu plays its title theme (${theme[theme.length - 1]})`);
    await p.close();
  }
  // 6. A delayed death shows on screen without another click, and Undo works
  {
    const p = await page(b);
    await p.goto(URL + '?dev'); await p.waitForTimeout(3000);
    await p.evaluate(() => window.__engine.applyEffects([{ type: 'delay_then', seconds: 0.3, effects: [{ type: 'game_over', result: 'lose', title: 'Caught', reason: 'test' }] }]));
    await p.waitForTimeout(1200);
    if (!/caught/i.test(await p.evaluate(() => document.body.innerText))) fail('a delayed game over did not appear until the next click'); else ok('delayed effects redraw the screen');
    const death = await p.evaluate(() => window.__plays.some((x) => x.src === 'death_sting.mp3'));
    if (!death) fail('no death sound'); else ok('death plays its sound');
    await p.close();
  }

  // 7. A death with its own sound plays that sound, not the generic sting (the gap jump: the fall)
  {
    const p = await page(b);
    await p.goto(URL + '?dev'); await p.waitForTimeout(3000);
    await p.evaluate(() => { window.__engine.applyEffects([{ type: 'game_over', result: 'lose', title: 'Sliced', reason: 'test', sound: 'audio/deaths/fan.mp3' }]); window.__bump(); });
    await p.waitForTimeout(800);
    const own = await p.evaluate(() => window.__plays.some((x) => x.src === 'fan.mp3'));
    const generic = await p.evaluate(() => window.__plays.some((x) => x.src === 'death_sting.mp3'));
    if (!own || generic) fail(`a death with its own sound played ${own ? '' : 'nothing of its own'}${generic ? ' and the generic sting' : ''}`); else ok('a death plays its own sound');
    await p.close();
  }

  // 8. Restart cuts the old game's sound (the death sting) and starts the room's ambience afresh
  {
    const p = await page(b);
    await p.goto(URL + '?dev'); await p.waitForTimeout(3000);
    await p.evaluate(() => { window.__engine.applyEffects([{ type: 'game_over', result: 'lose', title: 'Sliced', reason: 'test', sound: 'audio/deaths/fan.mp3' }]); window.__bump(); });
    await p.waitForTimeout(500);
    await p.click('button:has-text("Restart")'); await p.waitForTimeout(400);
    const after = await p.evaluate(() => window.__audioSources());
    if (after.includes('fan.mp3')) fail('the death sound plays on after Restart'); else ok('Restart cuts the death sound');
    await p.waitForTimeout(1500);
    const amb = await p.evaluate(() => window.__audioSources());
    if (!amb.length) fail('no room ambience after Restart'); else ok(`the room's sound starts again after Restart (${amb.join(', ')})`);
    await p.close();
  }

  console.log(failures ? `\n${failures} FAILURE(S)` : '\nALL REGRESSION TESTS PASSED');
  await b.close(); process.exit(failures ? 1 : 0);
})();
