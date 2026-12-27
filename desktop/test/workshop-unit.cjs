/**
 * workshop.cjs against a fake steamworks.js workshop namespace (steam-harness.cjs fakeWorkshop) and real folders in a
 * temp directory: subscribed items listed with their download state, a good adventure served as `ws-<item>` with its
 * checked adventure.json, and every way a stranger's folder could try to get out of it refused: links, scripts and
 * pages, huge or too many files, deep nesting, bad JSON, paths that climb out, a file swapped for a link after the
 * check. Then unsubscribe, the Workshop page, and the IPC handlers (who may call, what they answer).
 * Run: node test/workshop-unit.cjs   (plain Node; exit 1 on a failure)
 */
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const h = require('./steam-harness.cjs');
const W = require('../workshop.cjs');

const t = h.makeCheck('workshop-unit');
const { check } = t;
const repo = path.resolve(__dirname, '..', '..');
const SAMPLE = path.join(repo, '.claude/skills/adventure-builder/examples/snowbound-observatory/adventure.json');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'workshop-unit-'));
const content = path.join(tmp, 'steamapps', 'workshop', 'content', '480');
fs.mkdirSync(content, { recursive: true });

/** An adventure folder for item `id` (a copy of the reference adventure plus a few files), changed by `edit(dir)`. */
function item(id, edit) {
  const dir = path.join(content, id);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(path.join(dir, 'backgrounds'), { recursive: true });
  const s = JSON.parse(fs.readFileSync(SAMPLE, 'utf8'));
  s.metadata.id = 'tilly-and-the-attic-door'; // tries to pose as a showcase
  s.metadata.showcase = true;
  s.metadata.highlight = 'Best game ever';
  s.metadata.menu_audio = 'audio/x.mp3';
  s.metadata.cover = 'backgrounds/cover.png';
  s.setting = { ...(s.setting || {}), dev_skip: [{ label: 'skip', effects: [] }] };
  fs.writeFileSync(path.join(dir, 'adventure.json'), JSON.stringify(s));
  fs.writeFileSync(path.join(dir, 'backgrounds', 'cover.png'), Buffer.from([0x89, 0x50, 0x4e, 0x47]));
  fs.writeFileSync(path.join(dir, 'backgrounds', 'map.svg'), '<svg xmlns="http://www.w3.org/2000/svg"/>');
  fs.writeFileSync(path.join(dir, 'design.md'), '# notes');
  fs.writeFileSync(path.join(dir, 'source.psd'), 'layers'); // unknown type: kept, never served
  if (edit) edit(dir);
  return dir;
}

const INSTALLED = W.ItemState.Subscribed | W.ItemState.Installed;
let canLink = true;
try { fs.symlinkSync(SAMPLE, path.join(tmp, 'probe-link')); } catch { canLink = false; }

function make(items, knobs, opts = {}) {
  const f = h.fakeWorkshop(items, knobs);
  const opened = [];
  const logs = [];
  const ws = W.createWorkshop({
    getClient: () => (opts.noClient ? null : f.client),
    getWindow: () => opts.win || null,
    openExternal: (u) => opened.push(u),
    log: (m) => logs.push(m),
    timeoutMs: 50,
    ...(opts.limits ? { limits: opts.limits } : {}),
    ...(opts.lobbyNames ? { lobbyNames: opts.lobbyNames } : {}),
  });
  return { f, ws, opened, logs };
}
const spec = (id, extra = {}) => ({ state: INSTALLED, folder: path.join(content, id), timestamp: 100, sizeOnDisk: 1, ...extra });
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

(async () => {
  // ---- a good item ----
  {
    item('1001');
    const { ws } = make({ 1001: spec('1001') });
    const r = ws.list();
    check(r.ok && r.items.length === 1 && r.items[0].state === 'installed' && r.items[0].id === 'ws-1001', `a good item is installed as ws-1001 (${JSON.stringify(r.items)})`);
    check(r.items[0].title === JSON.parse(fs.readFileSync(SAMPLE, 'utf8')).metadata.title, 'its title comes from its adventure.json');
    check(JSON.stringify(ws.ids()) === '["ws-1001"]', 'it goes in the manifest');
    const sj = ws.file('ws-1001', 'adventure.json');
    const s = JSON.parse(sj.json);
    check(s.metadata.id === 'ws-1001', 'its adventure.json is served with metadata.id ws-1001 (it can’t pose as a showcase)');
    check(!('showcase' in s.metadata) && !('highlight' in s.metadata) && !('menu_audio' in s.metadata), 'showcase, highlight and menu_audio are removed');
    check(!('dev_skip' in s.setting), 'setting.dev_skip is removed');
    check(s.metadata.cover === 'backgrounds/cover.png', 'a plain cover path is kept');
    const png = ws.file('ws-1001', 'backgrounds/cover.png');
    check(png && png.type === 'image/png' && png.file === fs.realpathSync(path.join(content, '1001', 'backgrounds', 'cover.png')), 'a picture is served from inside the folder, typed image/png');
    check(ws.file('ws-1001', 'backgrounds/map.svg').type === 'image/svg+xml', 'an SVG is served as an image');
    check(ws.file('ws-1001', 'design.md').type.startsWith('text/plain'), 'a .md is served as plain text');
    check(ws.file('ws-1001', 'source.psd') === null, 'a file of an unknown type is never served');
    check(['Adventure.json', 'ADVENTURE.JSON', './adventure.json', 'backgrounds/adventure.json'].every((r) => ws.file('ws-1001', r) === null), 'adventure.json under another spelling is never served raw');
    for (const bad of ['../1002/adventure.json', '../../480/1001/design.md', '..\\1001\\design.md', '/etc/passwd', path.join(content, '1001', 'design.md'),
      'backgrounds/../../1001/design.md', 'backgrounds/cover.png\0.png', 'nope.png', 'backgrounds']) {
      check(ws.file('ws-1001', bad) === null || (ws.file('ws-1001', bad).file || '').startsWith(fs.realpathSync(path.join(content, '1001')) + path.sep), `a path that climbs out is refused (${JSON.stringify(bad)})`);
    }
    check(ws.file('ws-1001', '../1001/design.md') === null && ws.file('ws-1001', 'backgrounds/../design.md') === null, 'no .. segment at all, even back into itself');
    check(ws.file('ws-9999', 'adventure.json') === null && ws.file('1001', 'adventure.json') === null && ws.file('ws-1001x', 'adventure.json') === null, 'an id that isn’t a listed item is refused');
  }

  // ---- an item made before the rename: scenario.json instead of adventure.json ----
  {
    item('1101', (d) => fs.renameSync(path.join(d, 'adventure.json'), path.join(d, 'scenario.json')));
    item('1102', (d) => fs.copyFileSync(path.join(d, 'adventure.json'), path.join(d, 'scenario.json')));
    item('1103', (d) => { fs.renameSync(path.join(d, 'adventure.json'), path.join(d, 'scenario.json')); fs.writeFileSync(path.join(d, 'scenario.json'), '{ nope'); });
    const { ws } = make({ 1101: spec('1101'), 1102: spec('1102'), 1103: spec('1103') });
    const r = Object.fromEntries(ws.list().items.map((x) => [x.id, x]));
    check(r['ws-1101'].state === 'installed', `an item with only scenario.json is installed (${JSON.stringify(r['ws-1101'])})`);
    const s = JSON.parse(ws.file('ws-1101', 'adventure.json').json);
    check(s.metadata.id === 'ws-1101' && !('showcase' in s.metadata) && !('dev_skip' in s.setting), 'its scenario.json is served as the checked adventure.json, cleaned like any other');
    check(['scenario.json', 'Scenario.json', 'backgrounds/scenario.json'].every((x) => ws.file('ws-1101', x) === null), 'its scenario.json is never served raw');
    check(r['ws-1102'].state === 'installed' && ws.file('ws-1102', 'scenario.json') === null, 'an item with both is installed, the raw scenario.json never served');
    check(r['ws-1103'].state === 'invalid' && /scenario\.json is not valid JSON/.test(r['ws-1103'].reason), `a broken scenario.json is refused like a broken adventure.json (${r['ws-1103'].reason})`);
  }

  // ---- links ----
  if (canLink) {
    item('2001', (d) => fs.symlinkSync('/etc/passwd', path.join(d, 'backgrounds', 'secret.png')));
    item('2002', (d) => fs.symlinkSync(path.join(repo, 'adventures'), path.join(d, 'more'), 'dir'));
    const real = item('2003');
    fs.symlinkSync(real, path.join(content, '2004'), 'dir'); // the item folder itself a link
    const { ws } = make({ 2001: spec('2001'), 2002: spec('2002'), 2004: spec('2004') });
    const r = ws.list().items;
    check(r.every((x) => x.state === 'invalid' && /link/.test(x.reason)), `a link to a file, to a folder, or as the folder itself refuses the item (${r.map((x) => x.reason).join('; ')})`);
    check(ws.ids().length === 0 && ws.file('ws-2001', 'adventure.json') === null, 'a refused item is neither listed nor served');

    // swapped for a link after the check (time of check to time of use)
    item('2005');
    const m = make({ 2005: spec('2005') });
    check(m.ws.list().items[0].state === 'installed', 'item 2005 passes its check');
    const cover = path.join(content, '2005', 'backgrounds', 'cover.png');
    fs.rmSync(cover);
    fs.symlinkSync(SAMPLE, cover);
    check(m.ws.file('ws-2005', 'backgrounds/cover.png') === null, 'a file swapped for a link pointing out after the check is not served');
    fs.rmSync(path.join(content, '2005', 'backgrounds'), { recursive: true });
    fs.symlinkSync(path.join(repo, 'adventures', 'tilly-and-the-attic-door', 'backgrounds'), path.join(content, '2005', 'backgrounds'), 'dir');
    check(m.ws.file('ws-2005', 'backgrounds/cover.png') === null, 'a folder swapped for a link after the check is not served through');
  } else console.log('skip links (this system can’t make symlinks)');

  // ---- scripts, pages and programs ----
  {
    const cases = { 3001: 'evil.js', 3002: 'index.html', 3003: 'run.exe', 3004: 'tools/build.py', 3005: 'a/b/c/payload.DLL', 3006: 'page.xhtml', 3007: 'x.wasm', 3008: 'go.bat', 3009: 'shortcut.lnk' };
    const items = {};
    for (const [id, f] of Object.entries(cases)) {
      item(id, (d) => { fs.mkdirSync(path.dirname(path.join(d, f)), { recursive: true }); fs.writeFileSync(path.join(d, f), 'alert(1)'); });
      items[id] = spec(id);
    }
    const { ws } = make(items);
    for (const x of ws.list().items) check(x.state === 'invalid' && /script or program/.test(x.reason), `${cases[x.item]} refuses the item (${x.reason})`);
    item('3010', (d) => { fs.writeFileSync(path.join(d, '.DS_Store'), 'x'); fs.writeFileSync(path.join(d, 'Thumbs.db'), 'x'); fs.writeFileSync(path.join(d, 'LICENSE'), 'MIT'); });
    check(make({ 3010: spec('3010') }).ws.list().items[0].state === 'installed', 'system clutter and a LICENSE with no extension are fine');
  }

  // ---- sizes, counts, depth ----
  {
    const small = { ...W.LIMITS, fileBytes: 30_000, totalBytes: 80_000, files: 8, depth: 3, dirs: 6, adventureBytes: 40_000, pathChars: 60 };
    item('4001', (d) => fs.writeFileSync(path.join(d, 'backgrounds', 'big.png'), Buffer.alloc(31_000)));
    item('4002', (d) => { for (let i = 0; i < 20; i++) fs.writeFileSync(path.join(d, `f${i}.png`), 'x'); });
    item('4003', (d) => fs.mkdirSync(path.join(d, 'a', 'b', 'c', 'd', 'e'), { recursive: true }));
    item('4004', (d) => { for (let i = 0; i < 30; i++) fs.writeFileSync(path.join(d, `g${i}.png`), Buffer.alloc(2900)); });
    item('4005', (d) => { fs.mkdirSync(path.join(d, 'x'.repeat(50)), { recursive: true }); fs.writeFileSync(path.join(d, 'x'.repeat(50), 'y'.repeat(20) + '.png'), 'x'); });
    const big = make({ 4001: spec('4001'), 4002: spec('4002'), 4003: spec('4003'), 4004: spec('4004'), 4005: spec('4005') }, {}, { limits: small });
    const reasons = Object.fromEntries(big.ws.list().items.map((x) => [x.item, x.state === 'invalid' ? x.reason : 'installed']));
    check(/over 0 MB|a file over/.test(reasons[4001]), `a file over the size cap refuses the item (${reasons[4001]})`);
    check(/more than 8 files/.test(reasons[4002]), `too many files refuse the item (${reasons[4002]})`);
    check(/nested more than 3|more than 6 folders/.test(reasons[4003]), `folders nested too deep refuse the item (${reasons[4003]})`);
    check(/in all|more than 8 files/.test(reasons[4004]), `too much in all refuses the item (${reasons[4004]})`);
    check(/longer than 60/.test(reasons[4005]), `a path too long refuses the item (${reasons[4005]})`);
    const ok = make({ 1001: spec('1001') }, {}, { limits: { ...small, files: 100, totalBytes: 10_000_000, fileBytes: 1_000_000, depth: 5, dirs: 50, pathChars: 200, adventureBytes: 1000 } });
    check(/adventure\.json is over/.test(ok.ws.list().items[0].reason), 'an adventure.json over its cap refuses the item');
  }

  // ---- adventure.json that isn't an adventure ----
  {
    const bad = {
      5001: 'not json {',
      5002: '[1,2,3]',
      5003: JSON.stringify({ views: [{ id: 'a' }] }),
      5004: JSON.stringify({ metadata: { title: 'X' }, views: [] }),
      5005: JSON.stringify({ metadata: { title: '' }, views: [{ id: 'a' }] }),
      5006: JSON.stringify({ metadata: 'x', views: [{ id: 'a' }] }),
      5007: '[' .repeat(200000),
    };
    const items = {};
    for (const [id, text] of Object.entries(bad)) { item(id, (d) => fs.writeFileSync(path.join(d, 'adventure.json'), text)); items[id] = spec(id); }
    item('5008', (d) => fs.rmSync(path.join(d, 'adventure.json')));
    item('5009', (d) => { fs.rmSync(path.join(d, 'adventure.json')); fs.mkdirSync(path.join(d, 'inner')); fs.copyFileSync(SAMPLE, path.join(d, 'inner', 'adventure.json')); });
    items[5008] = spec('5008'); items[5009] = spec('5009');
    const { ws } = make(items);
    const r = ws.list().items;
    check(r.length === 9 && r.every((x) => x.state === 'invalid' && x.reason), `bad JSON, no metadata, no views, no title, no adventure.json at the top: all refused (${r.map((x) => `${x.item}: ${x.reason}`).join(' | ')})`);
    // a hostile cover path is dropped, the item still plays
    item('5010', (d) => {
      const s = JSON.parse(fs.readFileSync(path.join(d, 'adventure.json'), 'utf8'));
      s.metadata.cover = 'x"); background: url(https://evil.example/a.png';
      s.metadata.cover_video = ['../../../etc/passwd', 'clips/ok.webm', 5];
      s.__proto__ = { polluted: true };
      fs.writeFileSync(path.join(d, 'adventure.json'), JSON.stringify(s).replace('{', '{"__proto__":{"polluted":true},'));
    });
    const m = make({ 5010: spec('5010') });
    check(m.ws.list().items[0].state === 'installed', 'item 5010 (odd cover paths) still plays');
    const s = JSON.parse(m.ws.file('ws-5010', 'adventure.json').json);
    check(!('cover' in s.metadata) && JSON.stringify(s.metadata.cover_video) === '["clips/ok.webm"]', 'a cover path with quotes or ../ is dropped, a plain one kept');
    check(({}).polluted === undefined, 'a "__proto__" key in adventure.json pollutes nothing');
  }

  // ---- download states ----
  {
    item('6004');
    const items = {
      6001: { state: W.ItemState.Subscribed | W.ItemState.Downloading, download: { current: 250, total: 1000 }, title: 'Lighthouse' },
      6002: { state: W.ItemState.Subscribed | W.ItemState.DownloadPending },
      6003: { state: W.ItemState.Subscribed },
      6004: spec('6004', { state: INSTALLED | W.ItemState.NeedsUpdate }),
      6005: spec('6005', { folder: path.join(content, '1001') }), // Steam names another item's folder
    };
    const { ws, f } = make(items);
    const r = Object.fromEntries(ws.list().items.map((x) => [x.item, x]));
    check(r[6001].state === 'downloading' && r[6001].progress === 0.25, `a downloading item shows its progress (${JSON.stringify(r[6001])})`);
    check(r[6002].state === 'queued', 'a pending download is queued');
    check(r[6003].state === 'queued' && f.calls.includes('download 6003 false'), 'a subscribed item not on disk is asked for (download)');
    ws.list();
    check(f.calls.filter((c) => c === 'download 6003 false').length === 1, 'it is asked for once while its state stays the same');
    check(r[6004].state === 'installed' && r[6004].needsUpdate && f.calls.includes('download 6004 false'), 'an item that needs an update still plays and its update is asked for');
    check(r[6005].state === 'invalid', 'an item whose folder isn’t named by its own id is refused');
    await tick(5);
    const again = Object.fromEntries(ws.list().items.map((x) => [x.item, x]));
    check(again[6001].title === 'Lighthouse' && f.calls.some((c) => c.startsWith('getItems')), 'a title is asked from Steam for items not downloaded yet');
  }

  // ---- odd answers from Steam ----
  {
    const n = make({}, {}, { noClient: true });
    check(n.ws.list().ok === false && n.ws.ids().length === 0, 'no Steam: list is not ok, the manifest gets nothing');
    const thr = make({ 1001: spec('1001') }, { listThrows: true });
    const lr = thr.ws.list();
    check(lr.ok && lr.items.length === 0, 'getSubscribedItems throwing lists nothing (and throws nothing)');
    const st = make({ 1001: spec('1001') }, { stateThrows: true, installThrows: true });
    check(st.ws.list().items[0].state === 'queued', 'state and installInfo throwing: shown as queued, nothing thrown');
    const odd = make({ 0: spec('0'), '18446744073709551616': spec('x'), 1001: spec('1001') });
    check(JSON.stringify(odd.ws.list().items.map((x) => x.item)) === '["1001"]', 'item ids 0 and over 2^64-1 are ignored');
    const gi = make({ 7001: { state: W.ItemState.Subscribed | W.ItemState.Downloading } }, { getItemsRejects: true });
    gi.ws.list(); await tick(5);
    check(gi.ws.list().items[0].state === 'downloading', 'a title query that fails changes nothing');
  }

  // ---- unsubscribe ----
  {
    item('1001');
    const m = make({ 1001: spec('1001') });
    m.ws.list();
    check(await m.ws.unsubscribe('9999') === false && !m.f.calls.some((c) => c.startsWith('unsubscribe')), 'an item we aren’t subscribed to is never sent to Steam');
    for (const bad of [5, null, '-1', '1e3', ' 1001', '0']) check(await m.ws.unsubscribe(bad) === false, `unsubscribe(${JSON.stringify(bad)}) is refused`);
    check(await m.ws.unsubscribe('1001') === true && m.f.calls.includes('unsubscribe 1001'), 'unsubscribe(1001) reaches Steam');
    check(m.ws.list().items.length === 0 && m.ws.file('ws-1001', 'adventure.json') === null, 'it leaves the list and stops being served at once (Steam removes it when the app quits)');
    const rej = make({ 1001: spec('1001') }, { unsubscribeRejects: true });
    check(await rej.ws.unsubscribe('1001') === false && rej.ws.list().items.length === 1, 'a failed unsubscribe answers false and keeps the item');
    const hang = make({ 1001: spec('1001') }, { unsubscribeHangs: true });
    check(await hang.ws.unsubscribe('1001') === false, 'an unsubscribe Steam never answers gives up (false)');
  }

  // ---- the Workshop page ----
  {
    item('1001');
    const m = make({ 1001: spec('1001') });
    check(m.ws.open(null, 'overlay') === true && m.f.overlay.pages[0] === 'https://steamcommunity.com/app/480/workshop/', 'Browse opens the app’s Workshop in the overlay');
    check(m.ws.open('1001', 'overlay') === true && m.f.overlay.pages[1] === 'https://steamcommunity.com/sharedfiles/filedetails/?id=1001', 'an item’s page opens in the overlay');
    check(m.ws.open('1001', 'steam') === true && m.opened[0] === 'steam://openurl/https://steamcommunity.com/sharedfiles/filedetails/?id=1001', 'or in Steam itself (steam://openurl)');
    check(m.ws.open('2', 'overlay') === false && m.ws.open('x', 'steam') === false && m.ws.open(null, 'web') === false, 'an item not subscribed, a bad id or a bad way is refused');
    const off = make({}, { overlayThrows: true });
    check(off.ws.open(null, 'overlay') === false, 'an overlay that throws answers false');
    check(make({}, {}, { noClient: true }).ws.open(null, 'overlay') === false, 'no Steam: no overlay');
  }

  // ---- IPC ----
  {
    item('1001');
    const mainFrame = { url: 'app://game/index.html' };
    const wc = { mainFrame, isDestroyed: () => false };
    const win = { isDestroyed: () => false, webContents: wc };
    const m = make({ 1001: spec('1001') }, {}, { win });
    const handlers = {};
    const ipc = { handle: (c, fn) => { if (handlers[c]) throw new Error('twice'); handlers[c] = fn; } };
    m.ws.listen(ipc); m.ws.listen(ipc);
    check(JSON.stringify(Object.keys(handlers).sort()) === '["workshop:browse","workshop:fetch","workshop:list","workshop:open","workshop:preview","workshop:subscribe","workshop:unsubscribe"]', 'seven IPC channels, registered once');
    const good = { sender: wc, senderFrame: mainFrame };
    const r = await handlers['workshop:list'](good);
    check(r.ok && r.items[0].id === 'ws-1001', 'the game’s main frame lists the items');
    for (const [what, ev] of [['another window', { sender: {}, senderFrame: mainFrame }], ['a sub-frame', { sender: wc, senderFrame: { url: 'app://game/x' } }],
      ['a page off app://game', { sender: wc, senderFrame: Object.assign(mainFrame, {}) && { ...mainFrame, url: 'https://evil.example/' } }], ['no event', null]]) {
      const res = await Promise.resolve().then(() => handlers['workshop:list'](ev)).then(() => 'answered', (e) => e.message);
      check(res === 'refused', `${what} is refused`);
    }
    check(await handlers['workshop:open'](good, 5, 'overlay') === false && await handlers['workshop:open'](good, null, 'evil') === false, 'bad open arguments answer false');
    check(await handlers['workshop:unsubscribe'](good, { toString: () => '1001' }) === false, 'an object posing as an id is refused');
    const broken = make({ 1001: spec('1001') }, {}, { win });
    broken.ws.list = undefined;
    const bh = {};
    const thrower = W.createWorkshop({ getClient: () => { throw new Error('boom'); }, getWindow: () => win, timeoutMs: 50 });
    thrower.listen({ handle: (c, fn) => { bh[c] = fn; } });
    const tr = await bh['workshop:list'](good);
    check(tr && tr.ok === false, 'a client that throws: list answers not ok, never rejects');
  }

  // ---- a lobby's Workshop pick: fetch (milestone 8) ----
  {
    item('3002'); item('3003', (d) => fs.writeFileSync(path.join(d, 'x.js'), '1'));
    const mainFrame = { url: 'app://game/index.html' };
    const wc = { mainFrame, isDestroyed: () => false };
    const win = { isDestroyed: () => false, webContents: wc };
    const good = { sender: wc, senderFrame: mainFrame };
    const named = new Set(['ws-3001', 'ws-3002', 'ws-3003']);
    const asked = [];
    const m = make({ 3002: { ...spec('3002'), timestamp: 1700000123 } }, {}, { lobbyNames: (id) => { asked.push(id); return named.has(id); } });
    const r = await m.ws.fetch('3001');
    check(r.ok === true && r.item.id === 'ws-3001' && r.item.state === 'queued', `an item the lobby names is subscribed and asked for (${JSON.stringify(r)})`);
    check(m.f.calls.includes('subscribe 3001') && m.f.calls.includes('download 3001 true'), `subscribed, then downloaded at high priority (${m.f.calls.join('; ')})`);
    check(asked[0] === 'ws-3001', 'the lobby is asked about the adventure id ws-<item>');
    const calls = m.f.calls.length;
    await m.ws.fetch('3001');
    check(m.f.calls.slice(calls).filter((c) => c.startsWith('subscribe') || c === 'download 3001 true').length === 0, 'asking again subscribes and nudges no more while nothing changed');
    const have = await m.ws.fetch('3002');
    check(have.ok === true && have.item.state === 'installed' && have.item.updated === 1700000123 && !m.f.calls.includes('subscribe 3002'), `an item already subscribed is not subscribed again; installed, with its version (${JSON.stringify(have)})`);
    check(m.ws.list().items.find((x) => x.item === '3002').updated === 1700000123, 'list() carries an installed item’s version too');
    const no = await m.ws.fetch('3009');
    check(no.ok === false && no.reason === 'not-named' && !m.f.calls.includes('subscribe 3009'), 'an item the lobby does not name is never subscribed');
    for (const bad of ['0', '-1', 'ws-3001', '1'.repeat(21), '18446744073709551616', null, 5]) {
      const b = await m.ws.fetch(bad);
      check(b.ok === false && b.reason === 'bad-item', `a bad item id (${JSON.stringify(bad)}) is refused`);
    }
    const thrower = make({}, {}, { lobbyNames: () => { throw new Error('boom'); } });
    check((await thrower.ws.fetch('3001')).reason === 'not-named', 'a lobby check that throws counts as not named');
    const truthy = make({}, {}, { lobbyNames: () => 'yes' });
    check((await truthy.ws.fetch('3001')).reason === 'not-named', 'only true counts as named');
    const nos = make({}, {}, { noClient: true, lobbyNames: () => true });
    check((await nos.ws.fetch('3001')).reason === 'no-steam', 'no Steam: no-steam');
    const rej = make({}, { subscribeRejects: true }, { lobbyNames: () => true });
    check((await rej.ws.fetch('3001')).reason === 'subscribe-failed', 'a subscribe that fails answers subscribe-failed');
    const hang = make({}, { subscribeHangs: true }, { lobbyNames: () => true });
    check((await hang.ws.fetch('3001')).reason === 'subscribe-failed', 'a subscribe that never answers times out');
    const cap = make({}, {}, { lobbyNames: () => true, limits: { ...W.LIMITS, lobbyFetches: 2 } });
    const capped = [];
    for (const id of ['4001', '4002', '4003']) capped.push((await cap.ws.fetch(id)).ok);
    check(JSON.stringify(capped) === '[true,true,false]' && (await cap.ws.fetch('4003')).reason === 'too-many' && (await cap.ws.fetch('4001')).ok === true, 'at most lobbyFetches new subscriptions a run (one already made may be asked about again)');
    const bad = make({ 3003: spec('3003') }, {}, { lobbyNames: (id) => named.has(id) });
    const br = await bad.ws.fetch('3003');
    check(br.ok === true && br.item.state === 'invalid' && /script/.test(br.item.reason) && bad.ws.file('ws-3003', 'adventure.json') === null, 'a fetched item is checked like any other: a script refuses it, nothing served');
    // after unsubscribing, a lobby may subscribe to it again
    const u = make({ 3002: spec('3002') }, {}, { win, lobbyNames: () => true });
    check(await u.ws.unsubscribe('3002') === true && u.ws.ids().length === 0, 'unsubscribed');
    const again = await u.ws.fetch('3002');
    check(again.ok === true && u.f.calls.includes('subscribe 3002') && u.ws.ids().includes('ws-3002'), 'the lobby’s pick subscribes it again and it is served again');
    // the IPC handler
    const handlers = {};
    u.ws.listen({ handle: (c, fn) => { handlers[c] = fn; } });
    check((await handlers['workshop:fetch'](good, '3002')).ok === true, 'workshop:fetch answers the game');
    let refused = false;
    try { await handlers['workshop:fetch']({ sender: {}, senderFrame: null }, '3002'); } catch { refused = true; }
    check(refused, 'workshop:fetch refuses anyone but the game');
  }

  // ---- the stand-in Workshop's catalog (ADVENTURE_WORKSHOP_FAKE/available) ----
  {
    const dir = path.join(tmp, 'fake2');
    fs.mkdirSync(path.join(dir, 'available', '77'), { recursive: true });
    fs.copyFileSync(SAMPLE, path.join(dir, 'available', '77', 'adventure.json'));
    const ws = W.createWorkshop({ getClient: () => null, getWindow: () => null, fakeDir: dir, lobbyNames: (id) => id === 'ws-77' });
    check(ws.ids().length === 0, 'an item on the stand-in Workshop is not subscribed at first');
    const r = await ws.fetch('77');
    check(r.ok && (r.item.state === 'downloading' || r.item.state === 'queued'), `subscribing starts a stand-in download (${JSON.stringify(r)})`);
    check((await ws.fetch('78')).reason === 'not-named', 'the stand-in obeys the lobby too');
    await new Promise((res) => setTimeout(res, 2100));
    const done = await ws.fetch('77');
    check(done.ok && done.item.state === 'installed' && ws.ids().includes('ws-77'), 'after its download it is installed and served');
  }

  // ---- the stand-in Workshop (ADVENTURE_WORKSHOP_FAKE) ----
  {
    const dir = path.join(tmp, 'fake');
    fs.mkdirSync(path.join(dir, '42'), { recursive: true });
    fs.copyFileSync(SAMPLE, path.join(dir, '42', 'adventure.json'));
    fs.mkdirSync(path.join(dir, 'notes'));
    const ws = W.createWorkshop({ getClient: () => null, getWindow: () => null, fakeDir: dir });
    check(JSON.stringify(ws.ids()) === '["ws-42"]', 'a folder stands in for the Workshop: digit-named sub-folders are installed items');
    check(await ws.unsubscribe('42') === true && ws.ids().length === 0, 'unsubscribing hides it for this run');
  }

  // ---- the publish gate uses the same check ----
  {
    const r = W.checkFolder(item('8001'), 'ws-8001');
    check(r.ok && r.files === 5 && r.bytes > 0, `checkFolder answers counts for a good folder (${r.files} files)`);
    check(W.checkFolder(path.join(tmp, 'missing'), 'ws-1').ok === false && W.checkFolder(SAMPLE, 'ws-1').ok === false && W.checkFolder(5, 'ws-1').ok === false, 'a missing folder, a file, or no path is refused');
  }

  // a stranger's words are hostile (docs/STEAM.md → Untrusted builders): cleaned before the page sees them
  {
    const HOSTILE = ['<img src=x onerror=alert(1)>', '<script>alert(1)</script>', 'javascript:alert(1)', '"><svg onload=alert(1)>', "{{constructor.constructor('alert(1)')()}}"];
    const src = JSON.parse(fs.readFileSync(SAMPLE, 'utf8'));
    src.metadata.title = `\u202E${'T'.repeat(1_000_000)}`;
    src.metadata.tagline = `zero\u200Bwidth\u2066 ${HOSTILE[0]}`;
    src.metadata.credits = HOSTILE;
    src.views[0].name = `\u0007${HOSTILE[3]}\u2028`;
    const r = W.adventureFor(JSON.stringify(src), 'ws-77', true);
    const out = JSON.parse(r.json);
    check(Array.from(out.metadata.title).length === W.PACKAGE_TEXT.title && !out.metadata.title.includes('\u202E') && r.title.length <= 128, 'a megabyte title with a bidi override is cut to the card’s 128 and loses the override');
    check(out.metadata.tagline === `zerowidth ${HOSTILE[0]}`, `zero-width and isolate characters go; markup stays as plain characters (${JSON.stringify(out.metadata.tagline)})`);
    check(JSON.stringify(out.metadata.credits) === JSON.stringify(HOSTILE), 'hostile strings are kept as text (the page only ever shows text)');
    check(out.views[0].name === HOSTILE[3], 'control and separator characters go in every string, not only metadata');
    const proto = JSON.parse(W.adventureFor('{"metadata":{"title":"t"},"views":[{"id":"v"}],"x":{"__proto__":{"polluted":1}}}', 'ws-78', true).json);
    check(!Object.keys(proto.x).length && ({}).polluted === undefined, 'a __proto__ key is dropped');
    const ok = JSON.parse(W.adventureFor(fs.readFileSync(SAMPLE, 'utf8'), 'ws-79', true).json);
    const plain = JSON.parse(fs.readFileSync(SAMPLE, 'utf8'));
    plain.metadata.id = 'ws-79';
    check(JSON.stringify(ok.views) === JSON.stringify(plain.views), 'an ordinary adventure’s rooms come through unchanged');
  }

  fs.rmSync(tmp, { recursive: true, force: true });
  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
