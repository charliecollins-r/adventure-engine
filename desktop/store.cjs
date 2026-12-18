/**
 * The store in the desktop app's main process (docs/STEAM.md → Part 5: The store and the rules): which store
 * products (DLC) this Steam account owns, and the way to buy one in the Steam overlay. preload.cjs exposes it to the
 * game as window.adventureSteam.storeOwned / storeBuy; client/src/cursorChoice.ts reads it.
 *
 * A product unlocks a cursor set (client/src/cursorSets.ts names each set's product). Everything bought is cosmetic:
 * nothing here, and nothing a product unlocks, changes how a game plays.
 *
 * Trust model:
 *  - The page asks only about the products listed in PRODUCTS (it can't make Steam answer for any other app, so a
 *    page playing a stranger's adventure learns nothing about what else this player owns), and only opens their own
 *    store pages.
 *  - Ownership is Steam's word, asked fresh on every call (nothing is cached or written to disk), so a refund drops
 *    the set at the next launch.
 *  - Nothing Steam does may throw into the main process or leave the page waiting: every call is caught and bounded
 *    (a call that doesn't answer within `timeoutMs` counts as "not owned"), and the IPC handlers never reject (a
 *    caller that isn't the game's main frame is refused, as steam.cjs does).
 *
 * ADVENTURE_STEAM_FAKE_DLC stands in for Steam's answer, for tests and play without a Steam account:
 *   'all'                 every product owned
 *   'none'                nothing owned (every product on sale)
 *   'supporter-pack,...'  those products owned (unknown names are ignored)
 * With it set, Buy opens nothing and answers true (logged), and every product counts as on sale.
 */

/**
 * The products and their DLC App IDs.
 *
 * PLACEHOLDER: `appId: null` until the game has its own App ID and the owner has made the DLC in Steamworks
 * (docs/STEAM.md → What needs the owner). Set it to the DLC's App ID then (a number). With null, nobody owns the
 * product, it is not on sale, and Buy answers false. Valve's test app 480 has no DLC of ours to check.
 */
const PRODUCTS = Object.freeze({
  'supporter-pack': Object.freeze({ appId: null }),
});

const PRODUCT_ID = /^[a-z0-9][a-z0-9-]{0,31}$/;
const CALL_TIMEOUT_MS = 5_000;
// steamworks.js 0.4.0 overlay.StoreFlag (client.d.ts, a const enum: a number at run time)
const StoreFlag = { None: 0 };

const errText = (e) => (e && typeof e.message === 'string' ? e.message : String(e));
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

/** A DLC App ID: a whole number Steam could use (1 to 2^32-1), or null. */
function appIdOf(v) {
  return Number.isInteger(v) && v > 0 && v <= 0xffffffff ? v : null;
}

/** A product id the store knows, or null. */
function productOf(v, products = PRODUCTS) {
  return typeof v === 'string' && PRODUCT_ID.test(v) && own(products, v) ? v : null;
}

/** ADVENTURE_STEAM_FAKE_DLC as the set of products owned, or null when it isn't set. */
function parseFakeDlc(v, products = PRODUCTS) {
  if (typeof v !== 'string' || !v.trim()) return null;
  const s = v.trim().toLowerCase();
  if (s === 'all') return new Set(Object.keys(products));
  if (s === 'none') return new Set();
  return new Set(s.split(',').map((x) => x.trim()).filter((x) => productOf(x, products)));
}

/** A promise that settles within `ms` or rejects; a value that isn't a promise settles at once. */
function bounded(fn, ms) {
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('Steam did not answer')), ms);
    Promise.resolve().then(fn).then((v) => { clearTimeout(t); resolve(v); }, (e) => { clearTimeout(t); reject(e); });
  });
}

/**
 * `getClient()` answers steamworks.js's client (or null while Steam is down); `openExternal(url)` opens a steam://
 * store link (Electron's shell, checked again by main.cjs); `fakeDlc` is ADVENTURE_STEAM_FAKE_DLC.
 */
function createStore({ getClient, getWindow, openExternal = () => {}, log = () => {}, fakeDlc = null, products = PRODUCTS, timeoutMs = CALL_TIMEOUT_MS }) {
  const fake = parseFakeDlc(fakeDlc, products);

  function client() {
    try { return getClient() || null; } catch { return null; }
  }

  /** Whether Steam says this account owns `appId` (a DLC). Never rejects: a failure or no answer is false. */
  async function ownsApp(apps, appId, product) {
    const ask = async (name) => {
      if (typeof apps[name] !== 'function') return false;
      try { return (await bounded(() => apps[name](appId), timeoutMs)) === true; } catch (e) { log(`Store: ${name} for ${product} failed (${errText(e)})`); return false; }
    };
    // isDlcInstalled is Steam's DLC check (owned, and installed: a DLC without files is installed once owned);
    // isSubscribedApp answers ownership alone, for a DLC Steam hasn't marked installed yet.
    return (await ask('isDlcInstalled')) || (await ask('isSubscribedApp'));
  }

  /** { ok: true, owned, forSale } (product ids), or { ok: false, reason } when Steam isn't there. */
  async function owned() {
    const ids = Object.keys(products);
    if (fake) return { ok: true, owned: ids.filter((p) => fake.has(p)), forSale: ids };
    const c = client();
    if (!c || !c.apps) return { ok: false, reason: 'Steam is not running' };
    const out = [], forSale = [];
    for (const p of ids) {
      const appId = appIdOf(products[p] && products[p].appId);
      if (appId === null) continue; // not made in Steamworks yet: nobody owns it, it isn't on sale
      forSale.push(p);
      if (await ownsApp(c.apps, appId, p)) out.push(p);
    }
    return { ok: true, owned: out, forSale };
  }

  /** Opens a product's store page: in the Steam overlay, or in Steam itself. Answers whether it opened. */
  function buy(product, how) {
    const p = productOf(product, products);
    if (!p || (how !== 'overlay' && how !== 'steam')) return false;
    if (fake) { log(`Store: (stand-in) would open the store page for ${p}`); return true; }
    const appId = appIdOf(products[p].appId);
    if (appId === null) return false;
    if (how === 'overlay') {
      const c = client();
      if (!c || !c.overlay || typeof c.overlay.activateToStore !== 'function') return false;
      try { c.overlay.activateToStore(appId, StoreFlag.None); return true; } catch (e) { log(`Store: overlay failed (${errText(e)})`); return false; }
    }
    try { openExternal(`steam://store/${appId}`); return true; } catch (e) { log(`Store: couldn't open Steam (${errText(e)})`); return false; }
  }

  // ---- IPC ----
  function trusted(event) {
    try {
      const win = getWindow();
      const frame = event && event.senderFrame;
      return !!(win && !win.isDestroyed() && event.sender === win.webContents && !event.sender.isDestroyed() && frame
        && frame === event.sender.mainFrame && typeof frame.url === 'string' && frame.url.startsWith('app://game/'));
    } catch { return false; }
  }

  let listening = false;
  function listen(ipcMain) {
    if (listening) return;
    listening = true;
    const handle = (channel, fallback, fn) => ipcMain.handle(channel, async (event, ...args) => {
      if (!trusted(event)) throw new Error('refused');
      try { return await fn(...args); } catch (e) { log(`Store: ${channel} failed (${errText(e)})`); return fallback; }
    });
    handle('store:owned', { ok: false, reason: 'Steam is not responding' }, () => owned());
    handle('store:buy', false, (product, how) => buy(product, how));
  }

  return { owned, buy, listen, get fake() { return !!fake; } };
}

module.exports = { createStore, parseFakeDlc, productOf, appIdOf, PRODUCTS, CALL_TIMEOUT_MS };
