/**
 * preload.cjs against a fake contextBridge and ipcRenderer (no Electron): what it exposes, the argument checks on
 * every function, that no promise it hands the game ever rejects, that events from main with bad shapes are dropped
 * and a throwing listener doesn't stop the others, and that a pending invitation is asked for and handed over once.
 * Then the whole path: the preload wired to steam.cjs (its fake Steam from steam-harness.cjs) through the fake IPC.
 * Run: node test/preload-unit.cjs   (plain Node; exit 1 on a failure)
 */
const Module = require('node:module');
const path = require('node:path');
const h = require('./steam-harness.cjs');
const { ME, HOST, GUEST2, lobbyBig } = h;
const t = h.makeCheck('preload-unit');
const { check } = t;

const PRELOAD = path.join(__dirname, '..', 'preload.cjs');
let fakeElectron = null;
const load = Module._load;
Module._load = function (req, ...rest) {
  if (req === 'electron' && fakeElectron) return fakeElectron;
  return load.call(this, req, ...rest);
};

/**
 * A fresh preload with a fake IPC. `answer(channel, args)` answers invoke (a value, a promise, or throws);
 * answers { api, invoked, sent, emit(channel, ...args), exposed }.
 */
function loadPreload(answer = () => undefined) {
  const p = { invoked: [], sent: [], on: {}, exposed: {} };
  fakeElectron = {
    contextBridge: { exposeInMainWorld: (name, api) => { p.exposed[name] = api; } },
    ipcRenderer: {
      invoke: (channel, ...args) => {
        p.invoked.push([channel, ...args]);
        try { return Promise.resolve(answer(channel, args)); } catch (e) { return Promise.reject(e); }
      },
      send: (channel, ...args) => { p.sent.push([channel, ...args]); },
      on: (channel, fn) => { (p.on[channel] = p.on[channel] || []).push(fn); },
    },
  };
  const ipc = fakeElectron.ipcRenderer;
  delete require.cache[require.resolve(PRELOAD)];
  const errors = console.error;
  console.error = () => {}; // the preload logs listener errors; quiet here
  try { require(PRELOAD); } finally { fakeElectron = null; console.error = errors; }
  p.api = p.exposed.adventureSteam;
  p.ipc = ipc;
  p.emit = (channel, ...args) => {
    const quiet = console.error; console.error = () => {};
    try { for (const fn of p.on[channel] || []) fn({ sender: 'main' }, ...args); } finally { console.error = quiet; }
  };
  return p;
}

const tick = () => new Promise((r) => setImmediate(r));
const L = lobbyBig(42).toString();
const H = HOST.toString();

(async () => {
  // ---- what is exposed ----
  {
    const p = loadPreload();
    check(Object.keys(p.exposed).join() === 'adventureSteam', 'exactly one global is exposed: adventureSteam');
    const keys = Object.keys(p.api).sort().join(',');
    check(keys === 'available,hostLobby,invite,joinLobby,leaveLobby,onJoinRequest,onMembers,onMessage,send,setLobbyAdventure,setLobbyPick,storeBuy,storeOwned,workshopBrowse,workshopFetch,workshopList,workshopOpen,workshopPreview,workshopSubscribe,workshopUnsubscribe', `only the SteamBridge functions (${keys})`);
    check(Object.values(p.api).every((f) => typeof f === 'function'), 'every member is a function (no ipcRenderer, no objects)');
    check(JSON.stringify(Object.keys(p.on).sort()) === JSON.stringify(['steam:join-request', 'steam:members', 'steam:message']), 'it listens on exactly three event channels');
    check(p.invoked.length === 0 && p.sent.length === 0, 'loading it calls nothing in main');
  }

  // ---- argument checks: nothing bad reaches main ----
  {
    const p = loadPreload(() => ({ ok: true, lobby: L }));
    const hostBad = [null, 5, 'tilly', [], { adventure: '../x', hash: 'a' }, { adventure: 'tilly' }, { hash: 'abc' },
      { adventure: 'tilly', hash: 'a'.repeat(33) }, { adventure: 'tilly', hash: 'ab-c' }, { adventure: '', hash: 'a' }, { adventure: 5, hash: 'a' },
      { get adventure() { throw new Error('getter'); }, hash: 'a' }];
    for (const a of hostBad) {
      const r = await p.api.hostLobby(a);
      check(r && r.ok === false && r.reason === 'bad request', `hostLobby(${(() => { try { return JSON.stringify(a); } catch { return 'a throwing getter'; } })()}) is refused in the preload`);
    }
    check(p.invoked.length === 0, 'no bad hostLobby reaches main');
    await p.api.hostLobby(); await p.api.hostLobby({}); await p.api.hostLobby({ adventure: 'tilly', hash: 'abc', extra: 'dropped', __proto__: { x: 1 } });
    check(JSON.stringify(p.invoked) === JSON.stringify([['steam:host', {}], ['steam:host', {}], ['steam:host', { adventure: 'tilly', hash: 'abc' }]]), `good hostLobby calls send only adventure and hash (${JSON.stringify(p.invoked)})`);
    p.invoked.length = 0;
    for (const a of [undefined, 5, 'x', [], { adventure: 'a' }, { adventure: 'a', hash: '!' }]) {
      check(await p.api.setLobbyAdventure(a) === false, `setLobbyAdventure(${JSON.stringify(a)}) is false in the preload`);
    }
    check(p.invoked.length === 0, 'no bad setLobbyAdventure reaches main');
    await p.api.setLobbyAdventure({}); await p.api.setLobbyAdventure(null);
    check(JSON.stringify(p.invoked) === JSON.stringify([['steam:set-adventure', null], ['steam:set-adventure', null]]), 'setLobbyAdventure({}) and (null) both clear the adventure');
    p.invoked.length = 0;
    for (const a of [5, null, undefined, '', 'abc', `${L} `, '1'.repeat(21), [L], { toString: () => L }]) {
      const r = await p.api.joinLobby(a);
      check(r.ok === false && r.reason === 'bad lobby id', `joinLobby(${JSON.stringify(a)}) is refused in the preload`);
    }
    check(p.invoked.length === 0, 'no bad joinLobby reaches main');
    const throws = (f) => { try { f(); return false; } catch (e) { return e instanceof TypeError; } };
    const sendBad = [[5, 'x', true], ['abc', 'x', true], [H, 5, true], [H, null, true], [H, 'x', 'yes'], [H, 'x'], [H, 'x'.repeat(900_001), true], [H, 'é'.repeat(450_001), true]];
    check(sendBad.every((a) => throws(() => p.api.send(...a))), 'send() throws a TypeError for a bad id, non-text, a non-boolean reliable or an oversized message');
    check(p.sent.length === 0, 'no bad send reaches main');
    p.api.send(H, 'é'.repeat(450_000), false);
    check(p.sent.length === 1 && p.sent[0][0] === 'steam:send' && p.sent[0][3] === false, 'a send of exactly 900,000 UTF-8 bytes goes through');
    for (const name of ['onMessage', 'onMembers', 'onJoinRequest']) {
      check([undefined, null, 'f', {}, 5].every((v) => throws(() => p.api[name](v))), `${name} needs a function`);
    }
  }

  // ---- no promise ever rejects; main's answers are reshaped to what SteamBridge promises ----
  {
    const refuse = () => { throw new Error('refused'); };
    const p = loadPreload(refuse);
    const all = await Promise.all([
      h.settle(p.api.available()), h.settle(p.api.hostLobby({})), h.settle(p.api.setLobbyAdventure(null)),
      h.settle(p.api.invite()), h.settle(p.api.joinLobby(L)), h.settle(p.api.leaveLobby()),
    ]);
    check(all.every((r) => r.ok), 'with main refusing every call, no promise rejects');
    const [a, ho, se, inv, jo, le] = all.map((r) => r.value);
    check(a.ok === false && typeof a.reason === 'string', `available() → { ok: false, reason } (${JSON.stringify(a)})`);
    check(ho.ok === false && typeof ho.reason === 'string', 'hostLobby → { ok: false, reason }');
    check(se === false && inv === false, 'setLobbyAdventure and invite → false');
    check(jo.ok === false && typeof jo.reason === 'string', 'joinLobby → { ok: false, reason }');
    check(le === undefined, 'leaveLobby → undefined');
  }
  {
    // ipcRenderer.invoke itself throwing synchronously
    const p = loadPreload();
    p.ipc.invoke = () => { throw new Error('no ipc'); };
    const all = await Promise.all([p.api.available(), p.api.hostLobby({}), p.api.setLobbyAdventure(null), p.api.invite(), p.api.joinLobby(L), p.api.leaveLobby()].map(h.settle));
    check(all.every((r) => r.ok), 'invoke throwing synchronously: no call throws or rejects');
    check(all[3].value === false && all[0].value.ok === false, 'invoke throwing synchronously: invite() is false, available() { ok: false }');
    const got = [];
    let threw = false;
    try { p.api.onJoinRequest((l) => got.push(l)); } catch { threw = true; }
    check(!threw, 'invoke throwing synchronously: onJoinRequest still subscribes');
  }
  {
    const answers = {
      'steam:available': { ok: true, id: 'not-an-id', name: 'X' },
      'steam:host': { ok: true, lobby: L, evil: () => 1, extra: 'x' },
      'steam:set-adventure': 'yes',
      'steam:invite': 1,
      'steam:join': { ok: true, host: 'nobody', adventure: 'tilly' },
    };
    const p = loadPreload((c) => answers[c]);
    const a = await p.api.available();
    check(a.ok === false, 'available() with a bad id from main is { ok: false }');
    const ho = await p.api.hostLobby({});
    check(JSON.stringify(ho) === JSON.stringify({ ok: true, lobby: L }), `hostLobby passes on only ok and lobby (${JSON.stringify(ho)})`);
    check(await p.api.setLobbyAdventure(null) === false && await p.api.invite() === false, 'only true counts as true');
    const jo = await p.api.joinLobby(L);
    check(jo.ok === false, 'a join answer without a Steam id for its host is { ok: false }');
  }
  {
    const p = loadPreload((c) => (c === 'steam:available' ? { ok: true, id: ME.toString(), name: 'n'.repeat(300), x: 1 } : c === 'steam:join' ? { ok: true, host: H, adventure: 'tilly', hash: 'abc', x: 1 } : undefined));
    const a = await p.api.available();
    check(a.ok === true && a.id === ME.toString() && a.name.length === 64 && !('x' in a), 'available() passes on ok, id and name (cut to 64)');
    const jo = await p.api.joinLobby(L);
    check(JSON.stringify(jo) === JSON.stringify({ ok: true, host: H, adventure: 'tilly', hash: 'abc' }), 'joinLobby passes on ok, host, adventure and hash only');
    const p2 = loadPreload((c) => (c === 'steam:available' ? { ok: true, id: ME.toString(), name: '' } : undefined));
    check((await p2.api.available()).name === 'Player', 'an empty name becomes "Player"');
  }

  // ---- events from main ----
  {
    const p = loadPreload();
    const got = [];
    const offA = p.api.onMessage(() => { throw new Error('a listener that throws'); });
    p.api.onMessage((from, data) => got.push(`${from}:${data}`));
    p.emit('steam:message', H, 'hello');
    check(JSON.stringify(got) === JSON.stringify([`${H}:hello`]), "a listener that throws doesn't stop the next one");
    for (const args of [[5, 'x'], ['abc', 'x'], [H, 5], [H, null], [H], [], [H, 'x'.repeat(900_001)], [H, 'é'.repeat(450_001)]]) p.emit('steam:message', ...args);
    check(got.length === 1, 'messages with a bad sender or data from main are dropped');
    offA();
    const off = p.api.onMessage((f, d) => got.push(`second:${d}`));
    off(); off();
    p.emit('steam:message', H, 'again');
    check(JSON.stringify(got) === JSON.stringify([`${H}:hello`, `${H}:again`]), 'unsubscribing stops a listener (twice is harmless)');
    // a listener that unsubscribes another mid-dispatch: the dispatch runs on a copy
    const order = [];
    let offC = null;
    p.api.onMessage(() => { order.push('b'); offC(); });
    offC = p.api.onMessage(() => order.push('c'));
    p.emit('steam:message', H, 'x');
    check(order.join('') === 'bc', 'a listener removed during a dispatch still gets that message, not the next');

    const members = [];
    p.api.onMembers((m) => members.push(m));
    p.emit('steam:members', [H, ME.toString()]);
    for (const bad of [[], 'x', [5], [H, 'abc'], Array(9).fill(H), null, undefined, { 0: H, length: 1 }]) p.emit('steam:members', bad);
    check(members.length === 2 && members[0].length === 2 && members[1].length === 0, 'members lists with bad shapes are dropped (an empty list is fine)');
    const joins = [];
    p.api.onJoinRequest((l) => joins.push(l));
    for (const bad of [5, null, '', 'abc', [L]]) p.emit('steam:join-request', bad);
    p.emit('steam:join-request', L);
    check(JSON.stringify(joins) === JSON.stringify([L]), 'join requests with bad ids are dropped');
  }

  // ---- the pending invitation: asked for once, handed over once ----
  {
    let asks = 0;
    const d = h.deferred();
    const p = loadPreload((c) => { if (c === 'steam:pending-join') { asks++; return d.promise; } return undefined; });
    const a = [], b = [];
    const offA = p.api.onJoinRequest((l) => a.push(l));
    offA(); // React's strict mode: subscribe, unsubscribe, subscribe again
    p.api.onJoinRequest((l) => b.push(l));
    p.api.onJoinRequest(() => {});
    check(asks === 1, 'the pending invitation is asked for once, however many listeners');
    d.resolve(L);
    await tick();
    check(a.length === 0 && JSON.stringify(b) === JSON.stringify([L]), 'it goes to whoever listens when it arrives (not a listener that left)');
    p.api.onJoinRequest(() => {});
    check(asks === 1, 'a later listener does not ask again');
  }
  {
    const p = loadPreload((c) => (c === 'steam:pending-join' ? Promise.reject(new Error('refused')) : undefined));
    const got = [];
    p.api.onJoinRequest((l) => got.push(l));
    await tick();
    check(got.length === 0, 'a refused pending-join hands nothing over and does not throw');
    const p2 = loadPreload((c) => (c === 'steam:pending-join' ? 'not a lobby' : undefined));
    const got2 = [];
    p2.api.onJoinRequest((l) => got2.push(l));
    await tick();
    check(got2.length === 0, 'a pending-join answer that is not an id is dropped');
    const p3 = loadPreload((c) => (c === 'steam:pending-join' ? null : undefined));
    const got3 = [];
    p3.api.onJoinRequest((l) => got3.push(l));
    await tick();
    check(got3.length === 0, 'no pending invitation: nothing handed over');
  }

  // ---- the whole path: preload ↔ steam.cjs (fake Steam) ----
  {
    const w = h.world();
    let p = null;
    // main's events reach the preload's listeners; the page's calls reach main's handlers, as structured clones
    const clone = (v) => (v === undefined ? undefined : structuredClone(v));
    w.webContents.send = (channel, ...args) => p.emit(channel, ...args.map(clone));
    p = loadPreload((channel, args) => w.handlers[channel](w.goodEvent, ...args.map(clone)).then(clone));
    fakeElectron = null;
    // ipcRenderer.send → main's listener
    const pSend = p.api.send;
    const sendThrough = () => { for (const s of p.sent.splice(0)) w.listeners[s[0]](w.goodEvent, ...s.slice(1).map(clone)); };

    const a = await p.api.available();
    check(a.ok && a.id === ME.toString(), 'through the bridge: available()');
    check(await p.api.invite() === false, 'through the bridge: invite() with no lobby resolves false');
    w.createSpec = { members: [ME], owner: ME, data: {} };
    const made = await p.api.hostLobby();
    check(made.ok && /^\d+$/.test(made.lobby), 'through the bridge: hostLobby()');
    check(await p.api.invite() === true, 'through the bridge: invite() as host');
    w.lobbies[0].spec.inviteThrows = true;
    check(await p.api.invite() === false, 'through the bridge: invite() resolves false when the overlay fails');
    w.mainFrame.url = 'https://evil.example/';
    const refused = await h.settle(p.api.invite());
    check(refused.ok && refused.value === false, 'through the bridge: a refused invite() resolves false (useLobby clears its seat)');
    const avail = await p.api.available();
    check(avail.ok === false, 'through the bridge: a refused available() is { ok: false }');
    w.mainFrame.url = 'app://game/index.html';
    check(await p.api.setLobbyAdventure({ adventure: 'tilly', hash: 'abc' }) === true && w.lobbies[0].spec.data.adventure === 'tilly', 'through the bridge: setLobbyAdventure()');

    const members = [];
    p.api.onMembers((m) => members.push(m));
    w.lobbies[0].spec.members = [ME, GUEST2];
    w.cb.chat({ lobby: w.lobbies[0].id });
    check(members.length === 1 && members[0].includes(GUEST2.toString()), 'through the bridge: a member joining reaches the page');
    const msgs = [];
    p.api.onMessage((f, d) => msgs.push(`${f}:${d}`));
    w.inbox.push(h.pkt(GUEST2, 'hi host'));
    w.pump();
    check(JSON.stringify(msgs) === JSON.stringify([`${GUEST2}:hi host`]), 'through the bridge: a member’s message reaches the page');
    pSend(GUEST2.toString(), 'hi guest', true);
    sendThrough();
    check(w.sent.length === 1 && w.sent[0].buf.subarray(2).toString() === 'hi guest', 'through the bridge: a send reaches Steam');

    // an invitation that arrived before the page listened
    w.steam.pageReset();
    const L2 = lobbyBig(77).toString();
    w.remote[L2] = { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: H } };
    w.cb.join({ lobby_steam_id: BigInt(L2) });
    const joins = [];
    p.api.onJoinRequest((l) => joins.push(l));
    await tick(); await tick();
    check(JSON.stringify(joins) === JSON.stringify([L2]), 'through the bridge: an invitation held before the page listened is handed over once');
    const j = await p.api.joinLobby(L2);
    check(j.ok && j.host === H, 'through the bridge: the offered lobby is joined');
    check(w.lobbies[0].left === 1, 'through the bridge: the old lobby is left after the join');
    check(await p.api.joinLobby(lobbyBig(78).toString()).then((r) => r.ok) === false, 'through the bridge: a lobby Steam never offered is refused');
    check(await p.api.leaveLobby() === undefined, 'through the bridge: leaveLobby() resolves undefined');
    check(await p.api.invite() === false, 'through the bridge: no lobby after leaving');
  }

  // ---- the Workshop calls: arguments checked, answers reshaped, nothing rejects ----
  {
    const p = loadPreload((channel, args) => {
      if (channel === 'workshop:list') return {
        ok: true,
        items: [
          { item: '123', id: 'ws-123', state: 'installed', title: 'T'.repeat(300), extra: 'dropped', progress: 0.5 },
          { item: '124', id: 'ws-999', state: 'installed' }, // id not the item's own: dropped
          { item: '../x', id: 'ws-../x', state: 'installed' }, // bad id: dropped
          { item: '125', id: 'ws-125', state: 'running' }, // unknown state: dropped
          { item: '126', id: 'ws-126', state: 'downloading', progress: 7 }, // progress out of range: left off
          null, 5, 'x',
          { item: '127', id: 'ws-127', state: 'invalid', reason: 'r'.repeat(500) },
        ],
      };
      if (channel === 'workshop:unsubscribe') return args[0] === '123';
      if (channel === 'workshop:open') return 'yes'; // not exactly true: false
      return undefined;
    });
    const r = await p.api.workshopList();
    check(r.ok === true && r.items.length === 3, `workshopList keeps only well-formed items (${JSON.stringify(r.items && r.items.map((x) => x.id))})`);
    check(r.items[0].title.length === 128 && !('extra' in r.items[0]) && r.items[0].progress === 0.5, 'a title is cut to 128 characters, unknown fields dropped');
    check(!('progress' in r.items[1]), 'a progress outside 0..1 is left off');
    check(r.items[2].reason.length === 200, 'a reason is cut to 200 characters');
    check(await p.api.workshopUnsubscribe('123') === true && await p.api.workshopUnsubscribe('124') === false, 'workshopUnsubscribe answers main’s true/false');
    p.invoked.length = 0;
    for (const bad of [undefined, null, 5, '', 'abc', '1'.repeat(21), '-1', ['123']]) check(await p.api.workshopUnsubscribe(bad) === false, `workshopUnsubscribe(${JSON.stringify(bad)}) is refused in the preload`);
    for (const [a, b] of [['123', 'web'], [5, 'overlay'], ['x', 'steam'], [undefined, 'overlay'], [null, undefined]]) check(await p.api.workshopOpen(a, b) === false, `workshopOpen(${JSON.stringify(a)}, ${JSON.stringify(b)}) is refused in the preload`);
    check(p.invoked.length === 0, 'no bad Workshop call reaches main');
    check(await p.api.workshopOpen(null, 'overlay') === false, 'workshopOpen answers false unless main says exactly true');
    const q = loadPreload(() => { throw new Error('main gone'); });
    const lr = await q.api.workshopList();
    check(lr.ok === false && typeof lr.reason === 'string', 'workshopList never rejects (main failed)');
    check(await q.api.workshopUnsubscribe('1') === false && await q.api.workshopOpen(null, 'steam') === false, 'unsubscribe and open never reject');
    const z = loadPreload(() => ({ ok: true, items: 'nope' }));
    check((await z.api.workshopList()).ok === false, 'a list answer without an items array is not ok');
  }

  // ---- browsing the Workshop: the request checked, the answer reshaped, the preview a data: URL or null ----
  {
    const PNG = 'data:image/png;base64,iVBORw0KGgo=';
    const p = loadPreload((channel, args) => {
      if (channel === 'workshop:browse') return {
        ok: true, sort: args[0].sort, page: 2, pages: 9, total: 410, tags: ['Cozy'], tagList: ['Cozy', 'Pixel art', 'bad\u0007tag'],
        items: [
          { item: '9001', title: 'A'.repeat(400), description: 'D'.repeat(900), tags: ['Cozy', 'x'.repeat(40), 7, 'Bell\u0007'], preview: true, subscribers: 12, upvotes: 3, downvotes: 1, updated: 1766000000, previewUrl: 'https://evil.example/', html: '<b>' },
          { item: '../9', title: 'bad id' }, null, 'x',
          { item: '9002', title: 'Ctrl\u0000char', subscribers: -1, upvotes: 1.5, updated: 'soon', preview: 'yes' },
        ],
      };
      if (channel === 'workshop:subscribe') return args[0] === '9001' ? { ok: true, extra: 1 } : { ok: false, reason: 'not-listed' };
      if (channel === 'workshop:preview') return args[0] === '9001' ? PNG : args[0] === '9002' ? 'javascript:alert(1)' : 'data:image/svg+xml;base64,PHN2Zz4=';
      return undefined;
    });
    const r = await p.api.workshopBrowse({ sort: 'popular', tags: ['Cozy'], page: 2 });
    check(r.ok === true && r.items.length === 2 && r.page === 2 && r.pages === 9 && r.total === 410, `workshopBrowse keeps well-formed items (${JSON.stringify(r.items && r.items.map((x) => x.item))})`);
    const a = r.items[0], b = r.items[1];
    check(a.title.length === 128 && a.description.length === 300 && JSON.stringify(a.tags) === JSON.stringify(['Cozy', 'x'.repeat(24)]), `text and tags are cut, odd tags dropped (${JSON.stringify(a.tags)})`);
    check(!('previewUrl' in a) && !('html' in a) && a.preview === true, 'no URL and no unknown field reaches the page');
    check(b.title === 'Workshop adventure 9002' && !('subscribers' in b) && !('upvotes' in b) && !('updated' in b) && b.preview === false, 'a title with a control character falls back; bad numbers are left off');
    check(JSON.stringify(r.tagList) === '["Cozy","Pixel art"]', 'the tag list keeps only plain tags');
    p.invoked.length = 0;
    for (const bad of [undefined, null, 'popular', { sort: 'evil' }, { sort: 'popular', page: 0 }, { sort: 'popular', page: 201 }, { sort: 'popular', page: 1.5 },
      { sort: 'popular', tags: 'Cozy' }, { sort: 'popular', tags: ['a', 'b', 'c', 'd', 'e', 'f'] }, { sort: 'popular', tags: ['x'.repeat(25)] }, { sort: 'popular', tags: [{}] }]) {
      const res = await p.api.workshopBrowse(bad);
      check(res.ok === false && res.reason === 'bad-request', `workshopBrowse(${JSON.stringify(bad)}) is refused in the preload`);
    }
    for (const bad of [undefined, 5, 'abc', '-1', '1'.repeat(21)]) {
      check((await p.api.workshopSubscribe(bad)).reason === 'bad-item', `workshopSubscribe(${JSON.stringify(bad)}) is refused`);
      check(await p.api.workshopPreview(bad) === null, `workshopPreview(${JSON.stringify(bad)}) is refused`);
    }
    check(p.invoked.length === 0, 'no bad browse call reaches main');
    check(JSON.stringify(await p.api.workshopSubscribe('9001')) === '{"ok":true}' && (await p.api.workshopSubscribe('9003')).reason === 'not-listed', 'workshopSubscribe answers ok or a known reason');
    check(await p.api.workshopPreview('9001') === PNG, 'a preview is a data: URL of a picture');
    check(await p.api.workshopPreview('9002') === null && await p.api.workshopPreview('9003') === null, 'anything else (a script URL, an SVG) is null');
    const q = loadPreload(() => { throw new Error('main gone'); });
    check((await q.api.workshopBrowse({ sort: 'newest' })).reason === 'failed' && (await q.api.workshopSubscribe('1')).reason === 'failed' && await q.api.workshopPreview('1') === null, 'browse, subscribe and preview never reject');
    const big = loadPreload(() => `data:image/png;base64,${'A'.repeat(1_600_000)}`);
    check(await big.api.workshopPreview('1') === null, 'a preview over the size cap is null');
  }

  // ---- the store (store.cjs) ----
  {
    const p = loadPreload((channel, args) => {
      if (channel === 'store:owned') return { ok: true, owned: ['supporter-pack', 'Bad Name', 5, '../x', 'x'.repeat(40)], forSale: ['supporter-pack', null], extra: 'dropped' };
      if (channel === 'store:buy') return args[0] === 'supporter-pack' && args[1] === 'overlay' ? true : 'yes';
      return undefined;
    });
    const r = await p.api.storeOwned();
    check(r.ok === true && JSON.stringify(r.owned) === '["supporter-pack"]' && JSON.stringify(r.forSale) === '["supporter-pack"]' && !('extra' in r),
      `storeOwned keeps only product ids (${JSON.stringify(r)})`);
    check(await p.api.storeBuy('supporter-pack', 'overlay') === true, 'storeBuy answers main’s true');
    check(await p.api.storeBuy('supporter-pack', 'steam') === false, 'storeBuy answers false unless main says exactly true');
    p.invoked.length = 0;
    for (const [a, b] of [['supporter-pack', 'web'], [5, 'overlay'], ['Supporter', 'overlay'], ['../x', 'steam'], [undefined, 'overlay'], ['x'.repeat(40), 'overlay'], [{ toString: () => 'supporter-pack' }, 'overlay']]) {
      check(await p.api.storeBuy(a, b) === false, `storeBuy(${JSON.stringify(a)}, ${JSON.stringify(b)}) is refused in the preload`);
    }
    check(p.invoked.length === 0, 'no bad store call reaches main');
    const q = loadPreload(() => { throw new Error('main gone'); });
    const qr = await q.api.storeOwned();
    check(qr.ok === false && typeof qr.reason === 'string' && await q.api.storeBuy('supporter-pack', 'overlay') === false, 'storeOwned and storeBuy never reject (main failed)');
    for (const bad of [null, 5, { ok: 'yes' }, { ok: false, reason: 'r'.repeat(500) }]) {
      const z = loadPreload(() => bad);
      const zr = await z.api.storeOwned();
      check(zr.ok === false && zr.reason.length <= 200, `a bad owned answer (${JSON.stringify(bad).slice(0, 40)}) is not ok`);
    }
    const w = loadPreload(() => ({ ok: true, owned: 'supporter-pack', forSale: {} }));
    const wr = await w.api.storeOwned();
    check(wr.ok === true && wr.owned.length === 0 && wr.forSale.length === 0, 'owned lists that aren’t arrays count as empty');
  }

  // ---- a lobby's Workshop pick: setLobbyPick and workshopFetch (milestone 8) ----
  {
    const p = loadPreload((channel, args) => {
      if (channel === 'steam:set-pick') return true;
      if (channel === 'workshop:fetch') {
        if (args[0] === '77') return { ok: true, item: { item: '77', id: 'ws-77', state: 'installed', title: 'T', updated: 1700000000, extra: 'x', progress: 7 } };
        if (args[0] === '78') return { ok: true, item: { item: '79', id: 'ws-79', state: 'installed' } };
        if (args[0] === '80') return { ok: false, reason: '<b>not a code</b>' };
        if (args[0] === '81') return { ok: true, item: { item: '81', id: 'ws-81', state: 'downloading', progress: 0.5, updated: 5 } };
        return { ok: false, reason: 'not-named' };
      }
      return undefined;
    });
    check(await p.api.setLobbyPick('ws-77') === true && await p.api.setLobbyPick(null) === true, 'setLobbyPick passes an adventure id or null');
    const before = p.invoked.length;
    for (const bad of [undefined, '', '../x', 'ws 1', 5, {}, 'a'.repeat(65)]) check(await p.api.setLobbyPick(bad) === false, `setLobbyPick(${JSON.stringify(bad)}) is refused in the preload`);
    check(p.invoked.length === before, 'no bad pick reaches main');
    const ok = await p.api.workshopFetch('77');
    check(ok.ok === true && JSON.stringify(ok.item) === JSON.stringify({ item: '77', id: 'ws-77', state: 'installed', title: 'T', updated: 1700000000 }), `workshopFetch keeps only an item's known fields (${JSON.stringify(ok)})`);
    const other = await p.api.workshopFetch('78');
    check(other.ok === false && other.reason === 'failed', 'an answer about another item is refused');
    const junk = await p.api.workshopFetch('80');
    check(junk.ok === false && junk.reason === 'failed', 'a reason that is not a known code becomes "failed"');
    const dl = await p.api.workshopFetch('81');
    check(dl.ok === true && dl.item.progress === 0.5 && dl.item.updated === undefined, 'a downloading item has progress and no version yet');
    check((await p.api.workshopFetch('82')).reason === 'not-named', 'not-named passes through');
    const n = p.invoked.length;
    for (const bad of [undefined, null, '', 'ws-1', '-1', '1'.repeat(21), 12, '0x1']) {
      const r = await p.api.workshopFetch(bad);
      check(r.ok === false && r.reason === 'bad-item', `workshopFetch(${JSON.stringify(bad)}) is refused in the preload`);
    }
    check(p.invoked.length === n, 'no bad item id reaches main');
    const q = loadPreload(() => { throw new Error('main gone'); });
    const qr = await q.api.workshopFetch('77');
    check(qr.ok === false && qr.reason === 'failed' && await q.api.setLobbyPick('x') === false, 'workshopFetch and setLobbyPick never reject');
  }

  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
