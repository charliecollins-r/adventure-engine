// tools/telemetry-report.mjs: the HogQL it sends, keyset paging, and the report's anti-junk and aggregation, on a fake fetch.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { API, buildQuery, COLUMNS, fetchRows, format, parseArgs, playTimeMinutes, report, safeText } from '../telemetry-report.mjs';

const T0 = Date.parse('2027-01-02T10:00:00Z');
let n = 0;
const ev = (event, v, at, props = {}) => ({ uuid: `u${++n}`, event, timestamp: new Date(T0 + at).toISOString(), distinct_id: v, source: 'player', build: 'abcdef123', ...props });
const adventures = { 'halfmoon-ledge': { title: 'The Light at Halfmoon Ledge', rooms: new Set(['keepers_room', 'watch_room', 'lamp_room']), playTime: '15-25 min' } };
const ctx = { adventures, builds: new Set(['abcdef123']), since: '7d', source: 'player' };

test('parseArgs checks every value that reaches the query', () => {
  assert.deepEqual(parseArgs([]), { since: '7d', source: 'player', adventure: null, json: false });
  assert.throws(() => parseArgs(['--since', "7d'; drop"]));
  assert.throws(() => parseArgs(['--source', 'everyone']));
  assert.throws(() => parseArgs(['--adventure', "x' OR 1=1"]));
  const q = buildQuery(parseArgs(['--since', '48h', '--adventure', 'halfmoon-ledge']), null, 100);
  assert.match(q, /INTERVAL 48 HOUR/);
  assert.match(q, /properties\.adventure = 'halfmoon-ledge'/);
  assert.match(q, /properties\.source = 'player'/);
  assert.doesNotMatch(q, /OFFSET/);
  assert.throws(() => buildQuery(parseArgs([]), "2027'; --", 10));
  assert.match(buildQuery(parseArgs(['--source', 'all']), '2027-01-02T10:00:00.123000Z', 10), /timestamp >= parseDateTime64BestEffort\('2027-01-02T10:00:00.123000Z', 6\)/);
});

test('fetchRows: no auth header unless POSTHOG_API_KEY, keyset pages, the boundary row once', async () => {
  const calls = [];
  const rows = [ev('visit', 'a', 0), ev('visit', 'b', 1000), ev('visit', 'c', 2000)];
  const asRow = (r) => COLUMNS.map((c) => r[c] ?? null);
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    const q = JSON.parse(init.body).query.query;
    const after = /parseDateTime64BestEffort\('([^']+)'/.exec(q)?.[1];
    const page = rows.filter((r) => !after || r.timestamp >= after).slice(0, 2);
    return { ok: true, json: async () => ({ results: page.map(asRow) }) };
  };
  const got = await fetchRows(parseArgs([]), { fetchImpl: fakeFetch, key: undefined, pageSize: 2 });
  assert.deepEqual(got.map((r) => r.distinct_id), ['a', 'b', 'c']);
  assert.equal(calls[0].url, API);
  assert.equal(calls[0].init.headers.Authorization, undefined);
  await fetchRows(parseArgs([]), { fetchImpl: fakeFetch, key: 'k', pageSize: 5 });
  assert.equal(calls.at(-1).init.headers.Authorization, 'Bearer k');
  await assert.rejects(fetchRows(parseArgs([]), { fetchImpl: async () => ({ ok: false, status: 403, json: async () => ({ detail: 'nope' }) }) }), /403: nope/);
});

test('report: the funnel, room times, endings, deaths, hints, wins against the card, feedback; junk ignored', () => {
  const A = { adventure: 'halfmoon-ledge' };
  const rows = [
    ev('visit', 'v1', 0), ev('adventure_start', 'v1', 1, { ...A, how: 'fresh' }),
    ev('room', 'v1', 2, { ...A, room: 'keepers_room', ms_since_start: 0 }),
    ev('room', 'v1', 60_000, { ...A, room: 'watch_room', from: 'keepers_room', ms_since_last_room: 60_000, ms_since_start: 60_000 }),
    ev('hint', 'v1', 61_000, { ...A, room: 'watch_room' }),
    ev('death', 'v1', 70_000, { ...A, room: 'watch_room', title_id: 'regulation-fifteen' }),
    ev('room', 'v1', 90_000, { ...A, room: 'lamp_room', from: 'watch_room', ms_since_last_room: 30_000, ms_since_start: 90_000 }),
    ev('win', 'v1', 1_200_000, { ...A, ms_since_start: 1_200_000, score: 26, max_score: 26 }),
    ev('feedback', 'v1', 1_210_000, { ...A, where: 'win', rating: 5, feedback_text: 'Loved it \u001b[31m\u202Eevil' }),
    ev('visit', 'v2', 0), ev('adventure_start', 'v2', 5, { ...A, how: 'code' }),
    ev('room', 'v2', 6, { ...A, room: 'keepers_room', ms_since_start: 0 }),
    ev('room', 'v2', 7, { ...A, room: 'my_house', ms_since_start: 10 }),          // not in the adventure
    ev('room', 'v2', 8, { ...A, room: 'watch_room', from: 'keepers_room', ms_since_last_room: -5, ms_since_start: 9e12 }),   // bad times
    ev('quit', 'v2', 9, { ...A, room: 'watch_room', how: 'menu' }),
    ev('visit', 'v3', 0, { build: 'zzzzzzzzz' }),                              // a build not on main
    ev('pwned', 'v4', 0),                                                      // not our event
    ...Array.from({ length: 70 }, (_, i) => ev('hint', 'flood', i, A)),       // a flood
  ];
  const r = report(rows, ctx);
  assert.equal(r.visits, 2);
  assert.equal(r.startedAdventure, 2);
  assert.deepEqual(r.junk, { unknownEvent: 1, unknownBuild: 1, unknownRoom: 1, badTime: 2, floodVisits: 1, floodEvents: 70 });
  const h = r.adventures['halfmoon-ledge'];
  assert.deepEqual(h.starts, { fresh: 1, code: 1 });
  assert.deepEqual(h.funnel.map((f) => [f.room, f.visits]), [['keepers_room', 2], ['watch_room', 2], ['lamp_room', 1]]);
  assert.equal(h.rooms.keepers_room.medianMs, 60_000);
  assert.equal(h.rooms.keepers_room.n, 1);
  assert.deepEqual(h.endedIn, { watch_room: 1 });
  assert.deepEqual(h.deaths, { 'regulation-fifteen': 1 });
  assert.deepEqual(h.hints, { watch_room: 1 });
  assert.equal(h.wins, 1);
  assert.equal(h.medianMinutesToWin, 20);
  assert.deepEqual(h.cardMinutes, [15, 25]);
  const text = format(r);
  assert.match(text, /UNTRUSTED player text/);
  assert.doesNotMatch(text, /[\u001b\u202E]/);
  assert.match(text, /\[win 5\/5\] "Loved it/);
});

test('playTimeMinutes and safeText', () => {
  assert.deepEqual(playTimeMinutes('1.5-2 hours'), [90, 120]);
  assert.deepEqual(playTimeMinutes('10-20 min'), [10, 20]);
  assert.equal(playTimeMinutes('a while'), null);
  assert.equal(safeText('a\u0007b\u200Bc"'), '"a b c\\""');
});
