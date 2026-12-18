/**
 * steam.cjs's peer-to-peer trust: whose sessions are accepted, whose packets reach the page, what a packet must look
 * like, the per-tick caps that keep a flood from freezing the main process, and where sends may go and how.
 * Run: node test/steam-p2p.cjs   (plain Node, no Electron or Steam; exit 1 on a failure)
 */
const h = require('./steam-harness.cjs');
const { ME, HOST, GUEST2, GUEST3, STRANGER, lobbyBig } = h;
const { MAX_MESSAGE_BYTES, UNRELIABLE_MAX, MAX_PACKETS_PER_TICK, MAX_BYTES_PER_TICK } = h.steamCjs;
const t = h.makeCheck('steam-p2p');
const { check } = t;
const MAGIC = Buffer.from([0xae, 0x01]);
const raw = (from, bytes) => ({ steamId: h.sid(from), data: Buffer.from(bytes) });

/** A host world with GUEST2 and GUEST3 in its lobby. */
async function hostWorld() {
  const w = h.world();
  w.createSpec = { members: [ME, GUEST2, GUEST3], owner: ME, data: {} };
  await w.call('steam:host', {});
  return [w, w.lobbies[0]];
}

/** A guest world in HOST's lobby with GUEST2 also in it. */
async function guestWorld() {
  const w = h.world();
  const id = w.offerLobby(1, { members: [HOST, ME, GUEST2] });
  await w.call('steam:join', id);
  return [w, w.lobbies[0]];
}

(async () => {
  // ---- sessions ----
  {
    const [w, l] = await hostWorld();
    for (const who of [STRANGER, ME, GUEST2, GUEST3]) w.cb.session({ remote: who });
    check(JSON.stringify(w.accepted.map(String)) === JSON.stringify([GUEST2, GUEST3].map(String)), 'a host accepts sessions from members only (not strangers, not itself)');
    // a member Steam hasn't told us about yet: the session request refreshes the members first
    l.spec.members.push(STRANGER);
    w.cb.session({ remote: STRANGER });
    check(w.accepted.length === 3, 'a new member is accepted at once (the members are re-read on a session request)');
    for (const v of [undefined, null, {}, { remote: '76561197960000003' }, { remote: 76561197960000003 }]) {
      let threw = false;
      try { w.cb.session(v); } catch { threw = true; }
      check(!threw && w.accepted.length === 3, `a session request with remote ${JSON.stringify(v && typeof v.remote === 'bigint' ? 'bigint' : v && v.remote)} is ignored`);
    }
    w.acceptThrows = true;
    let threw = false;
    try { w.cb.session({ remote: GUEST2 }); } catch { threw = true; }
    check(!threw, 'acceptP2PSession throwing does not throw out of the callback');
    w.acceptThrows = false;
    l.spec.membersThrow = true;
    threw = false;
    try { w.cb.session({ remote: GUEST2 }); } catch { threw = true; }
    check(!threw, 'a session request when the members are unreadable does not throw');
    l.spec.membersThrow = false;
  }
  {
    const [w, l] = await guestWorld();
    for (const who of [STRANGER, GUEST2, ME, HOST]) w.cb.session({ remote: who });
    check(w.accepted.length === 1 && w.accepted[0] === HOST, 'a guest accepts a session from its host only');
    // the host leaves and Steam hands the lobby to GUEST2: still not a peer of ours
    l.spec.members = [GUEST2, ME]; l.spec.owner = GUEST2;
    w.cb.chat({ lobby: l.id });
    w.cb.session({ remote: GUEST2 });
    w.inbox.push(h.pkt(GUEST2, 'i am the host now'));
    w.pump();
    check(w.accepted.length === 1 && w.messages().length === 0, "a guest doesn't trust the member Steam makes the new owner after the host leaves");
    w.send(GUEST2.toString(), 'x', true);
    check(w.sent.length === 0, '... and sends nothing to them');
  }
  {
    const w = h.world();
    w.cb.session({ remote: HOST });
    check(w.accepted.length === 0, 'no lobby: no session is accepted');
  }

  // ---- packets: who ----
  {
    const [w] = await guestWorld();
    w.inbox.push(h.pkt(STRANGER, 'stranger'), h.pkt(GUEST2, 'guest2'), h.pkt(ME, 'self'), h.pkt(HOST, 'ok'));
    w.inbox.push({ steamId: { steamId64: 76561197960000002 }, data: Buffer.concat([MAGIC, Buffer.from('number id')]) });
    w.inbox.push({ steamId: { steamId64: '76561197960000002' }, data: Buffer.concat([MAGIC, Buffer.from('string id')]) });
    w.inbox.push({ steamId: {}, data: Buffer.concat([MAGIC, Buffer.from('no id')]) });
    w.inbox.push({ steamId: null, data: Buffer.concat([MAGIC, Buffer.from('null id')]) });
    w.inbox.push({ data: Buffer.concat([MAGIC, Buffer.from('no steamId')]) });
    w.inbox.push({ steamId: h.sid(HOST), data: 'not a buffer', size: 12 });
    w.inbox.push({ steamId: h.sid(HOST), data: new Uint8Array([0xae, 1, 0x41]), size: 3 });
    w.inbox.push({ steamId: h.sid(HOST), size: 4 });
    w.inbox.push(null);
    w.inbox.push(h.pkt(HOST, 'ok2'));
    let threw = false;
    try { w.pump(); } catch { threw = true; }
    check(!threw, 'odd packets (ids that are numbers, strings, missing; data that is not a Buffer; null) do not throw');
    check(JSON.stringify(w.messages()) === JSON.stringify([`${HOST}:ok`, `${HOST}:ok2`]), `a guest hears only its host's well-formed packets (${w.messages().join(' | ')})`);
    check(w.inbox.length === 0, 'every packet is read (dropped ones too), so the queue drains');
  }
  {
    const [w] = await hostWorld();
    w.inbox.push(h.pkt(GUEST2, 'a'), h.pkt(GUEST3, 'b'), h.pkt(STRANGER, 'c'), h.pkt(HOST, 'd'));
    w.pump();
    check(JSON.stringify(w.messages()) === JSON.stringify([`${GUEST2}:a`, `${GUEST3}:b`]), 'a host hears every member, no one else');
  }

  // ---- packets: what ----
  {
    const [w] = await guestWorld();
    const cases = [
      ['no magic', h.pkt(HOST, 'plain', false), null],
      ['wrong magic', raw(HOST, [0xae, 0x02, 0x41]), null],
      ['magic reversed', raw(HOST, [0x01, 0xae, 0x41]), null],
      ['one byte', raw(HOST, [0xae]), null],
      ['empty', { steamId: h.sid(HOST), data: Buffer.alloc(0), size: 1 }, null],
      ['the magic alone (an empty message)', raw(HOST, [0xae, 0x01]), ''],
      ['not UTF-8', raw(HOST, [0xae, 0x01, 0xff, 0xfe]), null],
      ['a lone surrogate encoded', raw(HOST, [0xae, 0x01, 0xed, 0xa0, 0x80]), null],
      ['an overlong encoding', raw(HOST, [0xae, 0x01, 0xc0, 0xaf]), null],
      ['a cut-off character', raw(HOST, [0xae, 0x01, 0x41, 0xe2, 0x82]), null],
      ['multi-byte UTF-8', h.pkt(HOST, 'héllo ✓ 😀'), 'héllo ✓ 😀'],
      ['a NUL inside', h.pkt(HOST, 'a\u0000b'), 'a\u0000b'],
      ['exactly the limit', h.pkt(HOST, 'x'.repeat(MAX_MESSAGE_BYTES)), 'x'.repeat(MAX_MESSAGE_BYTES)],
      ['one byte over the limit', h.pkt(HOST, 'x'.repeat(MAX_MESSAGE_BYTES + 1)), null],
      ['over the limit in UTF-8 bytes', h.pkt(HOST, 'é'.repeat(MAX_MESSAGE_BYTES / 2 + 1)), null],
    ];
    for (const [name, p, want] of cases) {
      w.page.length = 0;
      w.inbox.push(p);
      w.pump();
      const got = w.page.filter((m) => m[0] === 'steam:message');
      const ok = want === null ? got.length === 0 : got.length === 1 && got[0][1] === HOST.toString() && got[0][2] === want;
      check(ok, `a packet: ${name} → ${want === null ? 'dropped' : 'delivered'}`);
    }
  }

  // ---- read errors ----
  {
    const [w] = await guestWorld();
    w.inbox.push(h.pkt(HOST, 'one'), h.pkt(HOST, 'two'));
    for (const err of [new Error('read failed'), null, 'a string', { message: 7 }]) {
      w.readThrows = err;
      let threw = false;
      try { w.pump(); } catch { threw = true; }
      check(!threw, `readP2PPacket throwing ${err === null ? 'null' : typeof err} does not throw out of the pump`);
    }
    w.readThrows = null; delete w.readThrows;
    w.pump();
    check(w.messages().length === 2, 'once reads work again the waiting packets arrive');
    w.availableThrows = true;
    let threw = false;
    try { w.pump(); } catch { threw = true; }
    check(!threw, 'isP2PPacketAvailable throwing does not throw out of the pump');
    w.availableThrows = false;
    w.selfThrows = true;
    w.inbox.push(h.pkt(HOST, 'x'));
    threw = false;
    try { w.pump(); } catch { threw = true; }
    check(!threw, "the player's own id throwing mid-pump does not throw out of the pump");
    w.selfThrows = false;
    w.sendThrows = true;
    w.inbox.push(h.pkt(HOST, 'y'));
    threw = false;
    try { w.pump(); } catch { threw = true; }
    check(!threw, 'delivering to a window that is going away does not throw out of the pump');
    w.sendThrows = false;
    for (const size of [NaN, -1, '12', null, undefined, Infinity]) {
      w.client.networking.isP2PPacketAvailable = () => size;
      const r0 = w.reads || 0;
      w.pump();
      check((w.reads || 0) === r0 || size === Infinity, `isP2PPacketAvailable answering ${String(size)} reads nothing`);
    }
  }

  // ---- per-tick caps ----
  {
    const [w] = await guestWorld();
    for (let i = 0; i < MAX_PACKETS_PER_TICK + 44; i++) w.inbox.push(h.pkt(STRANGER, `s${i}`));
    w.inbox.push(h.pkt(HOST, 'after the flood'));
    w.pump();
    check(w.inbox.length === 45, `one tick reads at most ${MAX_PACKETS_PER_TICK} packets (left ${w.inbox.length})`);
    w.pump();
    check(w.inbox.length === 0 && JSON.stringify(w.messages()) === JSON.stringify([`${HOST}:after the flood`]), "the next tick reads the rest: the host's packet behind a flood of strangers still arrives");
  }
  {
    const [w] = await guestWorld();
    const big = 1024 * 1024;
    const n = Math.ceil(MAX_BYTES_PER_TICK / big) + 3;
    for (let i = 0; i < n; i++) w.inbox.push({ steamId: h.sid(STRANGER), data: Buffer.alloc(4), size: big });
    w.pump();
    check(w.inbox.length === n - MAX_BYTES_PER_TICK / big, `one tick reads at most ${MAX_BYTES_PER_TICK / big} MB (read ${n - w.inbox.length} of ${n} 1 MB packets)`);
  }
  {
    // members refresh is rate-limited however many strangers knock
    const [w, l] = await hostWorld();
    let reads = 0;
    const getMembers = l.getMembers.bind(l);
    l.getMembers = () => { reads++; return getMembers(); };
    for (let i = 0; i < 200; i++) w.inbox.push(h.pkt(STRANGER, 'x'));
    w.pump();
    check(reads <= 1, `200 strangers' packets as host re-read the members at most once (${reads})`);
    for (let i = 0; i < 50; i++) w.send(STRANGER.toString(), 'x', true);
    check(reads <= 1 && w.sent.length === 0, `50 sends to a stranger don't re-read the members again within 250 ms (${reads})`);
  }
  {
    const [w, l] = await guestWorld();
    let reads = 0;
    const getMembers = l.getMembers.bind(l);
    l.getMembers = () => { reads++; return getMembers(); };
    for (let i = 0; i < 200; i++) w.inbox.push(h.pkt(STRANGER, 'x'));
    for (let i = 0; i < 50; i++) w.cb.session({ remote: STRANGER });
    w.pump();
    check(reads === 0, `as a guest, strangers' packets and session requests never re-read the members (${reads})`);
  }

  // ---- after leave ----
  {
    const [w] = await guestWorld();
    await w.call('steam:leave');
    w.inbox.push(h.pkt(HOST, 'late'));
    w.pump();
    w.send(HOST.toString(), 'x', true);
    w.cb.session({ remote: HOST });
    check(w.messages().length === 0 && w.sent.length === 0 && w.accepted.length === 0, 'after leaving: nothing delivered, sent or accepted');
    check(w.inbox.length === 0, 'after leaving the packets are still drained (and dropped)');
  }
  {
    const [w] = await hostWorld();
    w.steam.shutdown();
    w.inbox.push(h.pkt(GUEST2, 'late'));
    w.send(GUEST2.toString(), 'x', true);
    check(w.sent.length === 0, 'after shutdown nothing is sent');
  }

  // ---- members events ----
  {
    const [w, l] = await hostWorld();
    w.page.length = 0;
    w.cb.chat({ lobby: lobbyBig(999) });
    w.cb.chat(undefined);
    w.cb.chat({ lobby: String(l.id) });
    check(w.membersEvents().length === 0, 'lobby updates for another lobby (or junk) are ignored');
    l.spec.members = Array.from({ length: 20 }, (_, i) => 76561197960001000n + BigInt(i));
    w.cb.chat({ lobby: l.id });
    check(w.membersEvents().length === 1 && w.membersEvents()[0].length === 8, 'the members list handed to the page is capped at 8');
    l.spec.membersThrow = true;
    let threw = false;
    try { w.cb.chat({ lobby: l.id }); } catch { threw = true; }
    check(!threw, 'a lobby update when the members are unreadable does not throw');
  }

  // ---- sends ----
  {
    const [w] = await guestWorld();
    const H = HOST.toString();
    const bad = [
      [5, 'x', true, 'a number id'], [HOST, 'x', true, 'a bigint id'], ['0', 'x', true, 'id 0'], [` ${H}`, 'x', true, 'a padded id'],
      ['18446744073709551616', 'x', true, 'an id over 2^64'], [H, 5, true, 'number data'], [H, null, true, 'null data'],
      [H, Buffer.from('x'), true, 'Buffer data'], [H, 'x', 1, 'reliable 1'], [H, 'x', 'true', "reliable 'true'"], [H, 'x', undefined, 'reliable missing'],
      [H, 'x'.repeat(MAX_MESSAGE_BYTES + 1), true, 'over the limit'],
      [H, 'é'.repeat(MAX_MESSAGE_BYTES / 2 + 1), true, 'over the limit in UTF-8 bytes (under it in characters)'],
      [H, '😀'.repeat(MAX_MESSAGE_BYTES / 4 + 1), true, 'over the limit in 4-byte characters'],
    ];
    for (const [to, text, rel, name] of bad) {
      let threw = false;
      try { w.send(to, text, rel); } catch { threw = true; }
      check(!threw && w.sent.length === 0, `a send with ${name} is dropped quietly`);
    }
    w.send(GUEST2.toString(), 'x', true);
    w.send(STRANGER.toString(), 'x', true);
    w.send(ME.toString(), 'x', true);
    check(w.sent.length === 0, "a guest's sends to another guest, a stranger or itself are dropped");
    w.send(H, 'é'.repeat(MAX_MESSAGE_BYTES / 2), true);
    w.send(H, '😀'.repeat(MAX_MESSAGE_BYTES / 4), true);
    check(w.sent.length === 2 && w.sent.every((s) => s.buf.length === MAX_MESSAGE_BYTES + 2 && s.type === 2), 'exactly the limit in multi-byte UTF-8 is sent, reliably');
    w.sent.length = 0;
    // the unreliable boundary: 1200 bytes with the magic
    const room = UNRELIABLE_MAX - MAGIC.length;
    w.send(H, 'x'.repeat(room), false);
    w.send(H, 'x'.repeat(room + 1), false);
    w.send(H, 'é'.repeat(room / 2), false);
    w.send(H, 'é'.repeat(room / 2 + 1), false);
    w.send(H, 'tiny', true);
    w.send(H, '', false);
    const types = w.sent.map((s) => s.type).join(',');
    check(types === '1,2,1,2,2,1', `unreliable up to ${UNRELIABLE_MAX} bytes with the magic, counted in bytes; reliable when asked (${types})`);
    check(w.sent.every((s) => s.id === HOST && typeof s.id === 'bigint' && s.buf[0] === 0xae && s.buf[1] === 0x01), 'every packet goes to the host as a bigint id, with the magic prefix');
    check(w.sent[2].buf.subarray(2).toString('utf8') === 'é'.repeat(room / 2), 'the text is sent as UTF-8');
    check(w.sent[5].buf.length === 2, 'an empty message is just the magic');
    w.sent.length = 0;
    w.sendP2PThrows = true;
    let threw = false;
    try { w.send(H, 'x', true); } catch { threw = true; }
    check(!threw && w.logs.some((m) => /send failed/.test(m)), 'sendP2PPacket throwing is caught and logged');
    w.sendP2PThrows = false; w.sendP2PFalse = true;
    w.send(H, 'x', true);
    check(w.logs.some((m) => /not queued/.test(m)), 'sendP2PPacket answering false is logged');
    w.sendP2PFalse = false;
  }
  {
    const [w] = await hostWorld();
    w.send(GUEST2.toString(), 'a', true); w.send(GUEST3.toString(), 'b', true); w.send(STRANGER.toString(), 'c', true); w.send(HOST.toString(), 'd', true);
    check(w.sent.length === 2 && w.sent[0].id === GUEST2 && w.sent[1].id === GUEST3, 'a host sends to its members, no one else');
    const l = w.lobbies[0];
    l.spec.members = [ME, GUEST3];
    w.cb.chat({ lobby: l.id });
    w.sent.length = 0;
    w.send(GUEST2.toString(), 'gone', true);
    check(w.sent.length === 0, 'a member who left is no longer sent to');
  }

  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
