/**
 * steam.cjs's lobbies under failure: hosting and joining when Steam rejects, hangs, throws or answers oddly; the old
 * lobby kept on every failure and left only after a success; the one-at-a-time queue; the invitation hand-over
 * (held until the page listens, after a reload, duplicates, junk ids, +connect_lobby parsing).
 * Run: node test/steam-lobby.cjs   (plain Node, no Electron or Steam; exit 1 on a failure)
 */
const h = require('./steam-harness.cjs');
const { ME, HOST, GUEST2, GUEST3, GUEST4, STRANGER, lobbyBig } = h;
const { connectLobbyArg, lobbyId, steamId, adventureArg } = h.steamCjs;
const t = h.makeCheck('steam-lobby');
const { check } = t;

/** A world that is a guest in lobby 1 (host HOST): answers [world, lobby]. */
async function guestWorld(opts) {
  const w = h.world(opts);
  const id = w.offerLobby(1);
  const r = await w.call('steam:join', id);
  if (!r.ok) throw new Error(`setup join failed: ${JSON.stringify(r)}`);
  return [w, w.lobbies[w.lobbies.length - 1]];
}

/** A failed join from guestWorld: the first lobby is kept (not left, still talking to its host). */
async function failedJoinKeepsOld(name, setupRemote, opts) {
  const [w, first] = await guestWorld(opts);
  const id = lobbyBig(2).toString();
  w.remote[id] = { members: [GUEST2, ME], owner: GUEST2, data: { protocol: '3', host: GUEST2.toString() } };
  setupRemote(w.remote[id], w);
  w.steam.offer(id);
  const r = await h.settle(w.call('steam:join', id));
  const second = w.lobbies.find((l) => l.id.toString() === id);
  check(r.ok && r.value && r.value.ok === false && typeof r.value.reason === 'string',
    `${name}: join answers { ok: false } (${r.ok ? JSON.stringify(r.value) : r.error})`);
  check(first.left === 0 && w.canSendTo(HOST), `${name}: the old lobby is kept`);
  if (second) check(second.left >= 1, `${name}: the refused lobby is left again`);
  return w;
}

(async () => {
  // ---- hosting under failure ----
  {
    const w = h.world({ create: () => Promise.reject(new Error('k_EResultFail')) });
    const r = await w.call('steam:host', {});
    check(r.ok === false && /Couldn't make/.test(r.reason), 'createLobby rejects: { ok: false }');
    check(await w.call('steam:invite') === false, 'createLobby rejects: no lobby to invite to');
  }
  for (const [name, knob] of [['mergeFullData answers false', 'mergeFails'], ['mergeFullData throws', 'mergeThrows'],
    ['setJoinable throws', 'joinableThrows'], ['setJoinable answers false', 'joinableFalse']]) {
    const w = h.world();
    w.createSpec = { members: [ME], owner: ME, data: {}, [knob]: true };
    const r = await w.call('steam:host', {});
    check(r.ok === false && w.lobbies[0].left === 1, `${name}: { ok: false } and the half-made lobby is left`);
    check(await w.call('steam:invite') === false, `${name}: no lobby afterwards`);
  }
  {
    const w = h.world({ create: () => Promise.resolve(null) });
    check((await w.call('steam:host', {})).ok === false, 'createLobby resolving nothing: { ok: false }');
  }
  {
    const w = h.world();
    w.createSpec = { members: [ME], owner: ME, data: {}, membersThrow: true, ownerThrows: true };
    const r = await w.call('steam:host', { adventure: 'tilly', hash: 'abc' });
    check(r.ok === true, 'a lobby whose members are unreadable is still hosted');
    check(await w.call('steam:invite') === true, "we made it, so we're its host even when Steam can't name the owner");
    check(await w.call('steam:set-adventure', null) === true, '... and we can change its adventure');
  }
  {
    // hosting while a guest: the new lobby first, then the old one left; a failed host keeps the old one
    const [w, first] = await guestWorld();
    w.createSpec = { members: [ME], owner: ME, data: {}, mergeFails: true };
    check((await w.call('steam:host', {})).ok === false && first.left === 0 && w.canSendTo(HOST), 'a failed host keeps the guest in its lobby');
    const r = await w.call('steam:host', { adventure: 'blackmarsh', hash: 'z9' });
    const made = w.lobbies[w.lobbies.length - 1];
    check(r.ok && first.left === 1 && made.left === 0, 'a host while a guest leaves the old lobby only after the new one stands');
    check(w.events.indexOf(`leave ${first.id}`) > w.events.findIndex((e) => e.startsWith('create')), 'the old lobby is left after the create');
    check(made.spec.data.protocol === '3' && made.spec.data.host === ME.toString() && made.spec.data.adventure === 'blackmarsh' && made.spec.data.hash === 'z9', 'the new lobby carries protocol, host and adventure');
    check(!w.canSendTo(HOST), 'the old host is no longer a peer');
    check(w.events.includes('create 1 4'), 'the lobby is friends-only (type 1) for 4');
  }
  {
    // hosting while hosting keeps the lobby
    const w = h.world();
    const a = await w.call('steam:host', {});
    const b = await w.call('steam:host', { adventure: 'tilly', hash: 'q1' });
    check(a.ok && b.ok && a.lobby === b.lobby && w.lobbies.length === 1 && w.lobbies[0].spec.data.adventure === 'tilly', 'hosting again keeps one lobby and updates its adventure');
  }
  {
    // createLobby that never answers: the call gives up, and a late lobby is left at once
    const d = h.deferred();
    const w = h.world({ timeoutMs: 40, create: () => d.promise });
    const t0 = Date.now();
    const r = await w.call('steam:host', {});
    check(r.ok === false && Date.now() - t0 < 2000, `a createLobby that hangs times out (${Date.now() - t0} ms)`);
    const late = h.fakeLobby(w, lobbyBig(55), { members: [ME], owner: ME, data: {} });
    d.resolve(late);
    await h.tick(5);
    check(late.left === 1, 'a lobby that arrives after the timeout is left at once');
    check(await w.call('steam:invite') === false, '... and is never used');
  }

  // ---- joining under failure (the old lobby kept every time) ----
  await failedJoinKeepsOld('joinLobby rejects', (_s, w) => { w.remote = {}; });
  await failedJoinKeepsOld('protocol mismatch', (s) => { s.data.protocol = '1'; });
  await failedJoinKeepsOld('no protocol', (s) => { delete s.data.protocol; });
  await failedJoinKeepsOld("host data isn't the owner", (s) => { s.data.host = GUEST3.toString(); });
  await failedJoinKeepsOld('no host data', (s) => { delete s.data.host; });
  await failedJoinKeepsOld('owner is ourselves', (s) => { s.owner = ME; s.data.host = ME.toString(); });
  await failedJoinKeepsOld('lobby full (5 members)', (s) => { s.members = [GUEST2, ME, GUEST3, GUEST4, STRANGER]; });
  await failedJoinKeepsOld('bad adventure id', (s) => { s.data.adventure = '../../etc/passwd'; s.data.hash = 'abc'; });
  await failedJoinKeepsOld('adventure without hash', (s) => { s.data.adventure = 'tilly'; });
  await failedJoinKeepsOld('hash without adventure', (s) => { s.data.hash = 'abc'; });
  await failedJoinKeepsOld('bad hash', (s) => { s.data.adventure = 'tilly'; s.data.hash = 'ab-c'; });
  await failedJoinKeepsOld('overlong hash', (s) => { s.data.adventure = 'tilly'; s.data.hash = 'a'.repeat(33); });
  await failedJoinKeepsOld('getOwner throws', (s) => { s.ownerThrows = true; });
  await failedJoinKeepsOld('getMembers throws', (s) => { s.membersThrow = true; });
  await failedJoinKeepsOld('getData throws', (s) => { s.getDataThrows = true; });
  await failedJoinKeepsOld('leave throws on the refused lobby', (s) => { s.data.protocol = '9'; s.leaveThrows = true; });
  await failedJoinKeepsOld('joinLobby resolves nothing', (_s, w) => { w.client.matchmaking.joinLobby = () => Promise.resolve(undefined); });
  await failedJoinKeepsOld('joinLobby throws synchronously', (_s, w) => { w.client.matchmaking.joinLobby = () => { throw new Error('sync'); }; });
  {
    // exactly four is fine
    const w = h.world();
    const id = w.offerLobby(3, { members: [HOST, ME, GUEST2, GUEST3] });
    check((await w.call('steam:join', id)).ok === true, 'a lobby of exactly four (us included) is joined');
  }
  {
    // the full answer
    const w = h.world();
    const id = w.offerLobby(4, { data: { protocol: '3', host: HOST.toString(), adventure: 'the-harvest', hash: 'k3j9' } });
    const r = await w.call('steam:join', id);
    check(JSON.stringify(r) === JSON.stringify({ ok: true, host: HOST.toString(), adventure: 'the-harvest', hash: 'k3j9' }), `a join answers the host and adventure only (${JSON.stringify(r)})`);
    check(w.membersEvents().length === 1 && w.membersEvents()[0].includes(HOST.toString()), 'a join tells the page who is in');
    check((await w.call('steam:join', id)).ok === true && w.lobbies.length === 1, 'joining the lobby we are in answers again without a second join');
    // the host leaves, Steam makes someone else the owner: rejoining "the same lobby" no longer answers ok
    w.lobbies[0].spec.owner = GUEST2; w.lobbies[0].spec.members = [GUEST2, ME]; w.lobbies[0].spec.data.host = GUEST2.toString();
    w.cb.chat({ lobby: w.lobbies[0].id });
    const again = await w.call('steam:join', id);
    check(again.ok === false, `after the host left, the same lobby is not answered as joined (${JSON.stringify(again)})`);
    w.lobbies[0].spec.getDataThrows = true;
    const r2 = await h.settle(w.call('steam:join', id));
    check(r2.ok && r2.value.ok === false, 'joining the lobby we are in when Steam throws on its data: { ok: false }, no rejection');
  }
  {
    // joining our own lobby (host) by id
    const w = h.world();
    const made = await w.call('steam:host', {});
    w.steam.offer(made.lobby);
    const r = await w.call('steam:join', made.lobby);
    check(r.ok === false && w.lobbies[0].left === 0, 'joining the lobby we host is refused and keeps it');
  }
  {
    // a join that hangs then resolves
    let d = null;
    const w = h.world({ timeoutMs: 40, join: () => { d = h.deferred(); return d.promise; } });
    const id = lobbyBig(5).toString();
    w.steam.offer(id);
    const r = await w.call('steam:join', id);
    check(r.ok === false, 'a joinLobby that hangs times out with { ok: false }');
    const late = h.fakeLobby(w, BigInt(id), { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } });
    d.resolve(late);
    await h.tick(5);
    check(late.left === 1 && !w.canSendTo(HOST), 'the lobby that arrives late is left, not used');
  }
  {
    // a join that hangs a while but answers in time is fine
    const w = h.world({ timeoutMs: 500, join: (ww, idBig) => new Promise((res) => setTimeout(() => res(h.fakeLobby(ww, idBig, { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } })), 30)) });
    const id = lobbyBig(6).toString();
    w.steam.offer(id);
    check((await w.call('steam:join', id)).ok === true, 'a slow join that answers before the timeout succeeds');
  }

  // ---- joinLobby only for lobbies Steam offered ----
  {
    const w = h.world();
    const id = lobbyBig(8).toString();
    w.remote[id] = { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } };
    const r = await w.call('steam:join', id);
    check(r.ok === false && !w.events.some((e) => e.startsWith('join')), 'a lobby Steam never offered is refused without asking Steam');
    for (const bad of [HOST.toString(), '0', '-1', '1e5', `${id} `, ` ${id}`, `${id}0`, 5, null, undefined, {}, [id], '18446744073709551616', '0x10']) {
      const rr = await w.call('steam:join', bad);
      check(rr.ok === false, `join(${JSON.stringify(typeof bad === 'bigint' ? String(bad) : bad)}) is refused`);
    }
    check(!w.events.some((e) => e.startsWith('join')), 'no bad id ever reaches Steam');
    // offered, joined: the offer is used up
    w.steam.offer(id);
    check((await w.call('steam:join', id)).ok === true, 'an offered lobby is joined');
    await w.call('steam:leave');
    check((await w.call('steam:join', id)).ok === false, 'an offer is used once: after leaving, the same id is refused until Steam offers it again');
    w.steam.offer(id);
    check((await w.call('steam:join', id)).ok === true, 'offered again, it can be joined again');
    // a failed join keeps the offer (so the player can try again)
    const id2 = lobbyBig(9).toString();
    w.steam.offer(id2);
    w.remote[id2] = { members: [GUEST2, ME], owner: GUEST2, data: { protocol: '1', host: GUEST2.toString() } };
    check((await w.call('steam:join', id2)).ok === false, 'a join refused for its protocol');
    w.remote[id2].data.protocol = '3';
    check((await w.call('steam:join', id2)).ok === true, 'the same offer works once the lobby checks out');
  }

  // ---- the serial queue ----
  {
    // host + join + leave sent together run in that order; the end state is no lobby
    const d = h.deferred();
    const w = h.world({ create: () => d.promise });
    const id = lobbyBig(10).toString();
    w.remote[id] = { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } };
    w.steam.offer(id);
    const pHost = w.call('steam:host', {});
    const pJoin = w.call('steam:join', id);
    const pLeave = w.call('steam:leave');
    await h.tick(5);
    check(!w.events.some((e) => e.startsWith('join')), 'a join waits for the pending host');
    d.resolve(h.fakeLobby(w, lobbyBig(11), { members: [ME], owner: ME, data: {} }));
    const [rh, rj] = await Promise.all([pHost, pJoin, pLeave]);
    check(rh.ok && rj.ok, 'host then join both succeed in order');
    const order = w.events.filter((e) => /^(create|join|leave)/.test(e));
    check(JSON.stringify(order) === JSON.stringify(['create 1 4', `join ${id}`, `leave ${lobbyBig(11)}`, `leave ${id}`]), `the calls ran in order (${order.join(' → ')})`);
    check(await w.call('steam:invite') === false && !w.canSendTo(HOST), 'the leave sent last wins: no lobby');
  }
  {
    // a leave during a pending join is not undone by the join finishing
    let d = null;
    const w = h.world({ join: () => { d = h.deferred(); return d.promise; } });
    const id = lobbyBig(12).toString();
    w.steam.offer(id);
    const pJoin = w.call('steam:join', id);
    const pLeave = w.call('steam:leave');
    await h.tick(5);
    const l = h.fakeLobby(w, BigInt(id), { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } });
    d.resolve(l);
    const rj = await pJoin; await pLeave;
    check(rj.ok === true && l.left === 1, 'the pending join finishes, then the leave leaves it');
    check(!w.canSendTo(HOST), 'end state: in no lobby');
    w.inbox.push(h.pkt(HOST, 'late'));
    w.pump();
    check(w.messages().length === 0, 'nothing from the old host reaches the page after the leave');
  }
  {
    // a rejected host doesn't jam the queue
    let n = 0;
    const w = h.world({ create: (ww) => (++n === 1 ? Promise.reject(new Error('busy')) : Promise.resolve(h.fakeLobby(ww, lobbyBig(13), { members: [ME], owner: ME, data: {} }))) });
    const [a, b] = await Promise.all([w.call('steam:host', {}), w.call('steam:host', {})]);
    check(a.ok === false && b.ok === true, 'a failed call in the queue does not block the next');
  }
  {
    // a hung join doesn't jam the queue past its timeout
    const w = h.world({ timeoutMs: 40, join: () => new Promise(() => {}) });
    const id = lobbyBig(14).toString();
    w.steam.offer(id);
    const pJoin = w.call('steam:join', id);
    const pLeave = w.call('steam:leave');
    const done = await Promise.race([Promise.all([pJoin, pLeave]).then(() => 'done'), h.tick(2000).then(() => 'stuck')]);
    check(done === 'done', 'a leave behind a join that never answers still runs (after the timeout)');
  }

  // ---- 4. the join hand-over ----
  {
    const w = h.world();
    const A = lobbyBig(20).toString(), B = lobbyBig(21).toString();
    // via the Steam callback, before the page listens
    w.cb.join({ lobby_steam_id: BigInt(A), friend_steam_id: HOST });
    check(w.joinRequests().length === 0, 'an invite accepted before the page listens is held');
    check(await w.call('steam:pending-join') === A, '... and handed over when the page asks');
    check(await w.call('steam:pending-join') === null, '... once');
    // after: sent straight to the page
    w.cb.join({ lobby_steam_id: BigInt(B), friend_steam_id: HOST });
    check(JSON.stringify(w.joinRequests()) === JSON.stringify([B]), 'an invite once the page listens goes straight to it');
    // duplicates: each acceptance is passed on (the page decides); joining twice is idempotent
    w.cb.join({ lobby_steam_id: BigInt(B), friend_steam_id: HOST });
    check(w.joinRequests().length === 2, 'a second acceptance of the same invite is passed on again');
    // a page reload: held again until the new page asks
    w.steam.pageReset();
    w.cb.join({ lobby_steam_id: BigInt(A), friend_steam_id: HOST });
    w.cb.join({ lobby_steam_id: BigInt(B), friend_steam_id: HOST });
    check(w.joinRequests().length === 2, 'after a reload, invites are held');
    check(await w.call('steam:pending-join') === B && await w.call('steam:pending-join') === null, 'after a reload, the latest held invite is handed over once');
    // junk in the callback
    const before = w.joinRequests().length;
    for (const v of [undefined, null, {}, { lobby_steam_id: HOST }, { lobby_steam_id: 0n }, { lobby_steam_id: 'abc' }, { lobby_steam_id: -1n }, { lobby_steam_id: 1n << 64n }, { lobby_steam_id: { toString() { throw new Error('x'); } } }]) {
      let threw = false;
      try { w.cb.join(v); } catch { threw = true; }
      check(!threw, `a join callback with ${v && typeof v.lobby_steam_id === 'object' ? 'a throwing object' : String(v && v.lobby_steam_id)} does not throw`);
    }
    check(w.joinRequests().length === before, 'non-lobby ids in the join callback are ignored');
    // both offered (A via callback before, B now) can be joined; a never-offered id can't
    w.remote[B] = { members: [HOST, ME], owner: HOST, data: { protocol: '3', host: HOST.toString() } };
    check((await w.call('steam:join', B)).ok === true, 'a lobby offered through the join callback can be joined');
    check((await w.call('steam:join', lobbyBig(22).toString())).ok === false, 'one never offered cannot');
  }
  {
    // the window is gone when an invite arrives: held is not possible, but it must not throw
    const w = h.world();
    await w.call('steam:pending-join');
    w.windowGone = true;
    let threw = false;
    try { w.cb.join({ lobby_steam_id: lobbyBig(23) }); } catch { threw = true; }
    check(!threw, 'an invite with no window does not throw');
  }

  // ---- +connect_lobby parsing ----
  {
    const L = lobbyBig(12345).toString();
    const U = HOST.toString();
    const cases = [
      [['app', '+connect_lobby', L], L, '+connect_lobby <id>'],
      [['app', `+connect_lobby=${L}`], L, '+connect_lobby=<id>'],
      [['app', '+connect_lobby', U], null, 'a person id'],
      [['app', '+connect_lobby'], null, 'no value'],
      [['app', '+connect_lobby='], null, 'an empty value'],
      [['app', '+connect_lobby', ''], null, 'an empty argument'],
      [['app', '+connect_lobby', `${L} `], null, 'a trailing space'],
      [['app', '+connect_lobby', `-${L}`], null, 'a sign'],
      [['app', '+connect_lobby', '0'], null, 'zero'],
      [['app', '+connect_lobby', '99999999999999999999'], null, 'over 2^64'],
      [['app', '+connect_lobby', `0x${BigInt(L).toString(16)}`], null, 'hex'],
      [['app', '+connect_lobby', U, '+connect_lobby', L], L, 'a bad one then a good one: the good one'],
      [['app', '+connect_lobby', L, '+connect_lobby', lobbyBig(1).toString()], L, 'two good ones: the first'],
      [['app', '+CONNECT_LOBBY', L], null, 'the flag is case-sensitive'],
      [['app', '--connect_lobby', L], null, 'another flag'],
      [['app', `+connect_lobby ${L}`], null, 'one argument with a space'],
      [['app', L], null, 'a bare id'],
      [[], null, 'an empty command line'],
      ['+connect_lobby ' + L, null, 'a string, not an array'],
      [undefined, null, 'undefined'],
      [['app', '+connect_lobby', Number(L)], null, 'a number (precision lost)'],
      [['app', '+connect_lobby', BigInt(L)], null, 'a bigint (not a string)'],
      [['app', { toString: () => '+connect_lobby' }, L], null, 'an object that prints as the flag'],
      [['app', '+connect_lobby', '٧' + L.slice(1)], null, 'a non-ASCII digit'],
    ];
    for (const [argv, want, name] of cases) check(connectLobbyArg(argv) === want, `+connect_lobby: ${name}`);
  }

  // ---- the host's pick in lobby data, and lobbyNames for a guest's Workshop fetch (milestone 8) ----
  {
    const w = h.world();
    const made = await w.call('steam:host', {});
    check(made.ok === true, 'a host makes a lobby');
    check(await w.call('steam:set-pick', 'ws-4242') === true && w.lobbies[0].spec.data.pick === 'ws-4242', 'the host writes its pick into lobby data');
    check(w.steam.lobbyNames('ws-4242') === false, 'the host itself is never vouched to (only a guest fetches)');
    for (const bad of ['', '../x', 'a'.repeat(65), 5, {}, undefined, 'ws 1']) check(await w.call('steam:set-pick', bad) === false, `a bad pick (${JSON.stringify(bad)}) is refused`);
    check(w.lobbies[0].spec.data.pick === 'ws-4242', 'a refused pick leaves the lobby data alone');
    check(await w.call('steam:set-pick', null) === true && !('pick' in w.lobbies[0].spec.data), 'null clears the pick');
    const g = h.world();
    check(await g.call('steam:set-pick', 'ws-1') === false, 'no lobby: the pick is not written');
    const id = g.offerLobby(41, { data: { protocol: '3', host: HOST.toString(), pick: 'ws-4242' } });
    check((await g.call('steam:join', id)).ok === true, 'a guest joins');
    check(g.steam.lobbyNames('ws-4242') === true, 'the joined lobby names its host’s pick');
    check(g.steam.lobbyNames('ws-4243') === false && g.steam.lobbyNames('../x') === false && g.steam.lobbyNames(5) === false, 'and nothing else');
    check(await g.call('steam:set-pick', 'ws-9') === false, 'a guest can’t write the pick');
    const spec = g.lobbies[g.lobbies.length - 1].spec;
    spec.data.pick = 'tilly'; spec.data.adventure = 'ws-4242';
    check(g.steam.lobbyNames('ws-4242') === true, 'the game the host began counts too');
    spec.owner = STRANGER;
    check(g.steam.lobbyNames('ws-4242') === false, 'once someone else owns the lobby (the host left), nothing is vouched for');
    spec.owner = HOST; spec.data.host = STRANGER.toString();
    check(g.steam.lobbyNames('ws-4242') === false, 'lobby data naming another host vouches for nothing');
    spec.data.host = HOST.toString(); spec.getDataThrows = true;
    check(g.steam.lobbyNames('ws-4242') === false, 'lobby data that can’t be read vouches for nothing');
    spec.getDataThrows = false;
    await g.call('steam:leave');
    check(g.steam.lobbyNames('ws-4242') === false, 'after leaving, nothing');
  }

  // ---- the id and argument checks ----
  check(lobbyId(lobbyBig(1).toString()) !== null && lobbyId(HOST.toString()) === null, 'lobbyId tells a lobby from a person');
  check(steamId('18446744073709551615') !== null && steamId('18446744073709551616') === null && steamId('00000000000000000001') !== null, 'steamId takes 1 … 2^64-1 (20 digits)');
  check(steamId('٣') === null && steamId('１') === null, 'steamId refuses non-ASCII digits');
  check(adventureArg({}, false).adventure === null && adventureArg(null, true).adventure === null && adventureArg(null, false).bad, 'adventureArg: none chosen, or null where allowed');
  check(adventureArg(Object.create({ adventure: 'x', hash: 'y' }), false).adventure === null, 'adventureArg ignores inherited keys');
  check(!!adventureArg({ adventure: 'a', hash: 'b', __proto__: { x: 1 } }, false).adventure, 'adventureArg with a plain prototype key');
  check(!!adventureArg({ adventure: 'a'.repeat(65), hash: 'b' }, false).bad && !!adventureArg({ adventure: 'a'.repeat(64), hash: 'b' }, false).adventure, 'adventureArg: adventure ids up to 64 characters');
  check(!!adventureArg({ adventure: 'a\nb', hash: 'b' }, false).bad && !!adventureArg({ adventure: 'a', hash: 'b\n' }, false).bad, 'adventureArg refuses newlines');

  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
