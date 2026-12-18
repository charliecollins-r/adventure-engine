/**
 * store.cjs against a fake steamworks.js `apps` and `overlay` namespace: DLC owned, not owned, a Steam call that
 * throws or never answers (bounded: "not owned", never a hang), a product with no App ID yet (the placeholder), the
 * stand-in ADVENTURE_STEAM_FAKE_DLC, Buy in the overlay and in Steam, and the IPC handlers (who may call, what they
 * answer, that they never reject).
 * Run: node test/store-unit.cjs   (plain Node; exit 1 on a failure)
 */
const h = require('./steam-harness.cjs');
const S = require('../store.cjs');

const t = h.makeCheck('store-unit');
const { check } = t;

const DLC = 2_000_123;
const PRODUCTS = { 'supporter-pack': { appId: DLC }, 'second-set': { appId: null } };

/** A fake client: `owned` is a Set of app ids; knobs: throws, hangs, noApps, overlayThrows, subscribedOnly. */
function fakeClient(owned = new Set(), knobs = {}) {
  const calls = [];
  const answer = (name, id) => {
    calls.push(`${name} ${id}`);
    if (knobs.throws) throw new Error('Steam gone');
    if (knobs.hangs) return new Promise(() => {});
    if (knobs.promise) return Promise.resolve(owned.has(id));
    if (knobs.subscribedOnly && name === 'isDlcInstalled') return false;
    if (knobs.truthy) return 1; // not exactly true: not owned
    return owned.has(id);
  };
  const c = {
    calls,
    pages: [],
    apps: knobs.noApps ? undefined : {
      isDlcInstalled: (id) => answer('isDlcInstalled', id),
      isSubscribedApp: (id) => answer('isSubscribedApp', id),
    },
    overlay: {
      activateToStore: (id, flag) => { if (knobs.overlayThrows) throw new Error('overlay off'); c.pages.push([id, flag]); },
    },
  };
  return c;
}

function make(client, opts = {}) {
  const opened = [];
  const logs = [];
  const store = S.createStore({
    getClient: () => (opts.getClientThrows ? (() => { throw new Error('boom'); })() : client),
    getWindow: () => opts.win || null,
    openExternal: (u) => { if (opts.openThrows) throw new Error('no shell'); opened.push(u); },
    log: (m) => logs.push(m),
    fakeDlc: opts.fakeDlc ?? null,
    products: opts.products ?? PRODUCTS,
    timeoutMs: 40,
  });
  return { store, opened, logs };
}

(async () => {
  // ---- the real config: a clear placeholder until the owner makes the DLC ----
  {
    check(Object.isFrozen(S.PRODUCTS) && Object.keys(S.PRODUCTS).join() === 'supporter-pack', 'one product, the Supporter Pack, in a frozen config');
    check(S.PRODUCTS['supporter-pack'].appId === null, 'its DLC App ID is the placeholder null until Steamworks has one');
    const m = make(fakeClient(new Set([DLC])), { products: S.PRODUCTS });
    const r = await m.store.owned();
    check(r.ok && r.owned.length === 0 && r.forSale.length === 0, 'with no App ID nobody owns it and it isn’t on sale');
    check(m.store.buy('supporter-pack', 'overlay') === false, 'and Buy answers false');
  }

  // ---- owned, not owned ----
  {
    const own = make(fakeClient(new Set([DLC])));
    const r = await own.store.owned();
    check(r.ok && JSON.stringify(r.owned) === '["supporter-pack"]' && JSON.stringify(r.forSale) === '["supporter-pack"]', `an owned DLC is listed (${JSON.stringify(r)})`);
    const c = fakeClient(new Set());
    const not = make(c);
    const n = await not.store.owned();
    check(n.ok && n.owned.length === 0 && n.forSale.length === 1, 'a DLC not owned is on sale, not owned');
    check(!c.calls.some((x) => x.includes('null')), 'a product without an App ID is never asked about');
    check(c.calls.every((x) => x.endsWith(` ${DLC}`)), 'Steam is asked only about the listed DLC App ID');
    const sub = await make(fakeClient(new Set([DLC]), { subscribedOnly: true })).store.owned();
    check(sub.owned.length === 1, 'owned but not marked installed yet: isSubscribedApp says so');
    const pr = await make(fakeClient(new Set([DLC]), { promise: true })).store.owned();
    check(pr.owned.length === 1, 'an answer that comes as a promise is awaited');
    const tr = await make(fakeClient(new Set([DLC]), { truthy: true })).store.owned();
    check(tr.owned.length === 0, 'only exactly true counts as owned');
  }

  // ---- Steam failing ----
  {
    const th = make(fakeClient(new Set([DLC]), { throws: true }));
    const r = await th.store.owned();
    check(r.ok && r.owned.length === 0 && th.logs.some((l) => /failed/.test(l)), 'a call that throws: not owned, logged, no throw');
    const hang = make(fakeClient(new Set([DLC]), { hangs: true }));
    const t0 = Date.now();
    const hr = await hang.store.owned();
    check(hr.ok && hr.owned.length === 0 && Date.now() - t0 < 1000, `a call that never answers: not owned within the bound (${Date.now() - t0} ms)`);
    check(hang.logs.some((l) => /did not answer/.test(l)), 'the hang is logged');
    const none = await make(null).store.owned();
    check(none.ok === false && /not running/.test(none.reason), 'Steam down: not ok, with a reason');
    const noApps = await make(fakeClient(new Set(), { noApps: true })).store.owned();
    check(noApps.ok === false, 'a client without apps: not ok');
    const boom = await make(null, { getClientThrows: true }).store.owned();
    check(boom.ok === false, 'a client getter that throws: not ok, no throw');
  }

  // ---- Buy ----
  {
    const c = fakeClient();
    const m = make(c);
    check(m.store.buy('supporter-pack', 'overlay') === true && c.pages[0][0] === DLC && c.pages[0][1] === 0, 'Buy opens the DLC’s store page in the overlay (StoreFlag.None)');
    check(m.store.buy('supporter-pack', 'steam') === true && m.opened[0] === `steam://store/${DLC}`, 'or in Steam itself (steam://store/<id>)');
    for (const [p, how] of [['second-set', 'overlay'], ['nope', 'overlay'], ['supporter-pack', 'web'], [5, 'overlay'], ['__proto__', 'overlay'], ['constructor', 'steam'], [{ toString: () => 'supporter-pack' }, 'overlay']]) {
      check(m.store.buy(p, how) === false, `buy(${JSON.stringify(p)}, ${JSON.stringify(how)}) is refused`);
    }
    check(c.pages.length === 1 && m.opened.length === 1, 'nothing else opened');
    check(make(fakeClient(new Set(), { overlayThrows: true })).store.buy('supporter-pack', 'overlay') === false, 'an overlay that throws answers false');
    check(make(null).store.buy('supporter-pack', 'overlay') === false, 'no Steam: no overlay');
    check(make(c, { openThrows: true }).store.buy('supporter-pack', 'steam') === false, 'a shell that throws answers false');
  }

  // ---- ADVENTURE_STEAM_FAKE_DLC ----
  {
    check(S.parseFakeDlc('') === null && S.parseFakeDlc(undefined) === null, 'unset: no stand-in');
    check(S.parseFakeDlc('none').size === 0 && S.parseFakeDlc('all', PRODUCTS).size === 2, "'none' and 'all'");
    check([...S.parseFakeDlc(' Supporter-Pack , evil,../x', PRODUCTS)].join() === 'supporter-pack', 'a list keeps only known products');
    const own = make(null, { fakeDlc: 'supporter-pack' });
    const r = await own.store.owned();
    check(r.ok && r.owned.join() === 'supporter-pack' && r.forSale.length === 2 && own.store.fake, 'the stand-in owns what it names, with no Steam at all');
    const not = await make(null, { fakeDlc: 'none' }).store.owned();
    check(not.ok && not.owned.length === 0, "'none' owns nothing");
    check(own.store.buy('supporter-pack', 'overlay') === true && own.logs.some((l) => /stand-in/.test(l)) && own.opened.length === 0, 'its Buy opens nothing and says so');
  }

  // ---- IPC ----
  {
    const mainFrame = { url: 'app://game/index.html' };
    const wc = { mainFrame, isDestroyed: () => false };
    const win = { isDestroyed: () => false, webContents: wc };
    const m = make(fakeClient(new Set([DLC])), { win });
    const handlers = {};
    const ipc = { handle: (ch, fn) => { if (handlers[ch]) throw new Error('twice'); handlers[ch] = fn; } };
    m.store.listen(ipc); m.store.listen(ipc);
    check(JSON.stringify(Object.keys(handlers).sort()) === '["store:buy","store:owned"]', 'two IPC channels, registered once');
    const good = { sender: wc, senderFrame: mainFrame };
    const r = await handlers['store:owned'](good);
    check(r.ok && r.owned[0] === 'supporter-pack', 'the game’s main frame asks what is owned');
    check(await handlers['store:buy'](good, 'supporter-pack', 'overlay') === true, 'and opens the store page');
    for (const [what, ev] of [['another window', { sender: {}, senderFrame: mainFrame }], ['a sub-frame', { sender: wc, senderFrame: { url: 'app://game/x' } }],
      ['a page off app://game', { sender: wc, senderFrame: { ...mainFrame, url: 'https://evil.example/' } }], ['no event', null]]) {
      const res = await Promise.resolve().then(() => handlers['store:owned'](ev)).then(() => 'answered', (e) => e.message);
      const res2 = await Promise.resolve().then(() => handlers['store:buy'](ev, 'supporter-pack', 'overlay')).then(() => 'answered', (e) => e.message);
      check(res === 'refused' && res2 === 'refused', `${what} is refused`);
    }
    check(await handlers['store:buy'](good, 'nope', 'overlay') === false && await handlers['store:buy'](good) === false, 'bad buy arguments answer false');
    const bh = {};
    const thrower = S.createStore({ getClient: () => ({ get apps() { throw new Error('boom'); } }), getWindow: () => win, timeoutMs: 40 });
    thrower.listen({ handle: (ch, fn) => { bh[ch] = fn; } });
    const tr = await bh['store:owned'](good);
    check(tr && tr.ok === false, 'a client that throws: owned answers not ok, never rejects');
  }

  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
