#!/usr/bin/env node
/**
 * What players did, from the anonymous play telemetry (client/src/telemetry.ts) in PostHog.
 *
 *   node tools/telemetry-report.mjs [--since 7d|48h] [--source player|harness|owner|dev|all] [--adventure <id>] [--json]
 *
 * Reads the events through PostHog's HogQL query API (https://us.posthog.com/api/projects/860321/query/). No key is in
 * this file: in the project's cloud sessions the network proxy adds the read-only key; elsewhere set POSTHOG_API_KEY
 * (a personal API key with read access; sent as a Bearer header, never printed). Behind an HTTPS proxy the tool
 * re-runs itself with NODE_USE_ENV_PROXY=1 so Node's fetch uses it.
 *
 * Prints: visits, how many started an adventure, and per adventure the starts (by how), the room funnel in order of
 * first reach (visits reaching each room), median and p75 time in each room, where sessions ended, deaths by title,
 * hints by room, wins, median minutes to win against the card's metadata.play_time, secrets found and the feedback
 * (untrusted player text: printed escaped, clearly marked).
 *
 * Anti-junk: anything not from this project's client is ignored: unknown events, rooms that aren't in that adventure's
 * adventure.json, negative or absurd times, builds that aren't a commit on main (listed), and visits that flood (more
 * than FLOOD_PER_MIN events in a minute: dropped whole, counted).
 */
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROJECT = 860321;
export const API = `https://us.posthog.com/api/projects/${PROJECT}/query/`;
export const FLOOD_PER_MIN = 60;
const MS_MAX = 24 * 3600 * 1000;
const ID = /^[a-z0-9_-]{1,64}$/i;
export const EVENTS = new Set(['visit', 'splash_done', 'menu_door', 'menu_pill', 'build_tab', 'guide_open', 'workshop_browse', 'file_loaded', 'code_entered',
  'adventure_start', 'room', 'hint', 'death', 'undo', 'restore', 'checkpoint_restart', 'secret', 'score', 'win', 'quit', 'skip_intro', 'feedback']);
/** The columns read, in order: only properties the client sends. */
export const COLUMNS = ['uuid', 'event', 'timestamp', 'distinct_id', 'source', 'build', 'app', 'adventure', 'room', 'from', 'ms_since_last_room', 'ms_since_start',
  'how', 'title_id', 'secret_id', 'score', 'max_score', 'points_total', 'rating', 'feedback_text', 'where'];
const SOURCES = new Set(['player', 'harness', 'owner', 'dev', 'all']);

export function parseArgs(argv) {
  const o = { since: '7d', source: 'player', adventure: null, json: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--since') o.since = argv[++i];
    else if (a === '--source') o.source = argv[++i];
    else if (a === '--adventure') o.adventure = argv[++i];
    else if (a === '--json') o.json = true;
    else if (a === '-h' || a === '--help') o.help = true;
    else throw new Error(`unknown argument ${a}`);
  }
  if (!/^\d{1,4}[dh]$/.test(o.since ?? '')) throw new Error('--since takes a number and d or h: 7d, 48h');
  if (!SOURCES.has(o.source)) throw new Error('--source is player, harness, owner, dev or all');
  if (o.adventure !== null && !ID.test(o.adventure)) throw new Error('--adventure takes an adventure id');
  return o;
}

const TS = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?(Z|[+-]\d\d:\d\d)?$/;
/** The HogQL for one page of events, from `after` (the last page's last timestamp: keyset paging, as PostHog asks of
 *  a personal key). Every value in it is checked: no text from outside reaches the query. */
export function buildQuery(o, after, limit) {
  const n = Number(o.since.slice(0, -1)), unit = o.since.endsWith('d') ? 'DAY' : 'HOUR';
  const where = [`event IN (${[...EVENTS].map((e) => `'${e}'`).join(', ')})`, `timestamp > now() - INTERVAL ${n} ${unit}`];
  if (o.source !== 'all') where.push(`properties.source = '${o.source}'`);
  if (o.adventure) where.push(`properties.adventure = '${o.adventure}'`);
  if (after != null) { if (!TS.test(after)) throw new Error('bad page timestamp'); where.push(`timestamp >= parseDateTime64BestEffort('${after}', 6)`); }
  const cols = COLUMNS.map((c) => (['uuid', 'event', 'timestamp', 'distinct_id'].includes(c) ? c : `properties.${c}`)).join(', ');
  return `SELECT ${cols} FROM events WHERE ${where.join(' AND ')} ORDER BY timestamp ASC LIMIT ${Number(limit)}`;
}

/** Every event row, paged. `fetchImpl` is fetch (tests pass a fake). */
export async function fetchRows(o, { fetchImpl = fetch, key = process.env.POSTHOG_API_KEY, pageSize = 10000, maxRows = 200000 } = {}) {
  const rows = [];
  const seen = new Set();
  let after = null;
  while (rows.length < maxRows) {
    const headers = { 'Content-Type': 'application/json' };
    if (key) headers.Authorization = `Bearer ${key}`;
    const r = await fetchImpl(API, { method: 'POST', headers, body: JSON.stringify({ query: { kind: 'HogQLQuery', query: buildQuery(o, after, pageSize) } }) });
    if (!r.ok) {
      let detail = '';
      try { detail = String((await r.json())?.detail ?? '').slice(0, 200); } catch { /* none */ }
      throw new Error(`PostHog answered ${r.status}${detail ? `: ${detail}` : ''}`);
    }
    const data = await r.json();
    const page = Array.isArray(data?.results) ? data.results : [];
    let fresh = 0;
    for (const row of page) {
      if (!Array.isArray(row)) continue;
      const rec = Object.fromEntries(COLUMNS.map((c, i) => [c, row[i]]));
      if (seen.has(rec.uuid)) continue;   // the page boundary's timestamp is read again (>=): once only
      seen.add(rec.uuid); rows.push(rec); fresh++;
    }
    const last = page.length ? page[page.length - 1][COLUMNS.indexOf('timestamp')] : null;
    if (page.length < pageSize || !fresh || typeof last !== 'string') break;
    after = last;
  }
  return rows;
}

// ── What is real ────────────────────────────────────────────────────────────────────────────────────────────────────
/** Each adventure's rooms, title and card play time, read from adventures/<id>/adventure.json. */
export function loadAdventures(root = ROOT) {
  const out = {};
  const dir = path.join(root, 'adventures');
  for (const id of fs.readdirSync(dir)) {
    const f = path.join(dir, id, 'adventure.json');
    if (!fs.existsSync(f)) continue;
    try {
      const s = JSON.parse(fs.readFileSync(f, 'utf8'));
      out[id] = { title: s.metadata?.title ?? id, rooms: new Set((s.views ?? []).map((v) => v.id)), playTime: s.metadata?.play_time ?? null };
    } catch { /* unreadable: no rooms known */ }
  }
  return out;
}

/** The first 9 characters of every commit on main (the build tag the client sends). */
export function knownBuilds(root = ROOT) {
  for (const ref of ['main', 'origin/main', 'HEAD']) {
    try {
      const out = execFileSync('git', ['log', '--format=%H', ref], { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 64 << 20 });
      return new Set(out.split('\n').filter(Boolean).map((h) => h.slice(0, 9)));
    } catch { /* try the next */ }
  }
  return new Set();
}

/** "15-25 min", "1.5-2 hours" → [15, 25] / [90, 120] minutes, or null. */
export function playTimeMinutes(s) {
  const m = /^\s*(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?))?\s*(min|minutes?|hours?|h)\b/i.exec(String(s ?? ''));
  if (!m) return null;
  const k = /^h/i.test(m[3]) ? 60 : 1;
  return [Number(m[1]) * k, Number(m[2] ?? m[1]) * k];
}

const quantile = (xs, q) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  const i = (s.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i);
  return Math.round(s[lo] + (s[hi] - s[lo]) * (i - lo));
};
const num = (v) => { const n = typeof v === 'string' && v !== '' ? Number(v) : v; return typeof n === 'number' && Number.isFinite(n) && n >= 0 && n <= MS_MAX ? n : null; };
const str = (v) => (typeof v === 'string' && ID.test(v) ? v : null);

/** Player text made safe to print: no control, bidi or zero-width characters, quoted and escaped, capped. */
export function safeText(s) {
  const t = String(s ?? '').replace(/[\p{Cc}\p{Cf}\u2028\u2029]/gu, ' ').slice(0, 500);
  return JSON.stringify(t);
}

// ── The report ──────────────────────────────────────────────────────────────────────────────────────────────────────
export function report(rows, { adventures, builds, since, source }) {
  const junk = { unknownEvent: 0, unknownBuild: 0, unknownRoom: 0, badTime: 0, floodVisits: 0, floodEvents: 0 };
  const unknownBuilds = new Map();
  // floods: a visit with more than FLOOD_PER_MIN events in one minute is dropped whole
  const perVisitMinute = new Map();
  for (const r of rows) {
    const t = Date.parse(r.timestamp);
    if (!r.distinct_id || !Number.isFinite(t)) continue;
    const k = `${r.distinct_id}|${Math.floor(t / 60000)}`;
    perVisitMinute.set(k, (perVisitMinute.get(k) ?? 0) + 1);
  }
  const flooded = new Set([...perVisitMinute].filter(([, n]) => n > FLOOD_PER_MIN).map(([k]) => k.split('|')[0]));
  junk.floodVisits = flooded.size;
  const clean = [];
  for (const r of rows) {
    if (!EVENTS.has(r.event) || typeof r.distinct_id !== 'string' || !r.distinct_id) { junk.unknownEvent++; continue; }
    if (flooded.has(r.distinct_id)) { junk.floodEvents++; continue; }
    if (builds.size && !builds.has(r.build)) { junk.unknownBuild++; unknownBuilds.set(String(r.build).slice(0, 20), (unknownBuilds.get(String(r.build).slice(0, 20)) ?? 0) + 1); continue; }
    const adv = str(r.adventure);
    const known = adv && adventures[adv];
    for (const k of ['room', 'from']) {
      if (r[k] == null) continue;
      if (!known || !str(r[k]) || !known.rooms.has(r[k])) { if (k === 'room') junk.unknownRoom++; r[k] = null; }
    }
    for (const k of ['ms_since_last_room', 'ms_since_start']) {
      if (r[k] == null) continue;
      const n = num(r[k]);
      if (n === null) junk.badTime++;
      r[k] = n;
    }
    clean.push(r);
  }
  const visits = new Set(clean.map((r) => r.distinct_id));
  const startedVisits = new Set(clean.filter((r) => r.event === 'adventure_start').map((r) => r.distinct_id));
  const per = {};
  const A = (id) => (per[id] ??= { starts: {}, startVisits: new Set(), firstReach: new Map(), roomMs: new Map(), ended: {}, deaths: {}, hints: {}, wins: 0, winMs: [], secrets: {}, feedback: [], ratings: [], last: new Map(), won: new Set() });
  for (const r of clean) {
    const id = str(r.adventure);
    if (!id) continue;
    const a = A(id);
    const v = r.distinct_id;
    switch (r.event) {
      case 'adventure_start': { const how = str(r.how) ?? '?'; a.starts[how] = (a.starts[how] ?? 0) + 1; a.startVisits.add(v); break; }
      case 'room': {
        if (r.room) {
          const fr = a.firstReach.get(r.room) ?? new Map();
          if (!fr.has(v)) fr.set(v, r.ms_since_start ?? Infinity);
          a.firstReach.set(r.room, fr);
          a.last.set(v, r.room);
        }
        if (r.from && r.ms_since_last_room != null) { const l = a.roomMs.get(r.from) ?? []; l.push(r.ms_since_last_room); a.roomMs.set(r.from, l); }
        break;
      }
      case 'quit': if (r.room) a.last.set(v, r.room); break;
      case 'death': { const t = str(r.title_id) ?? '(untitled)'; a.deaths[t] = (a.deaths[t] ?? 0) + 1; break; }
      case 'hint': { const room = r.room ?? '(unknown room)'; a.hints[room] = (a.hints[room] ?? 0) + 1; break; }
      case 'win': a.wins++; a.won.add(v); if (r.ms_since_start != null) a.winMs.push(r.ms_since_start); break;
      case 'secret': { const s = str(r.secret_id) ?? '(unnamed)'; a.secrets[s] = (a.secrets[s] ?? 0) + 1; break; }
      case 'feedback': {
        const rating = num(r.rating);
        if (rating !== null && rating >= 1 && rating <= 5) a.ratings.push(rating);
        if (typeof r.feedback_text === 'string' && r.feedback_text.trim()) a.feedback.push({ where: r.where === 'win' ? 'win' : 'death', rating: rating ?? null, text: String(r.feedback_text).slice(0, 500) });
        break;
      }
      default: break;
    }
  }
  const out = {
    window: since, source, events: clean.length, visits: visits.size, startedAdventure: startedVisits.size, junk,
    unknownBuilds: Object.fromEntries(unknownBuilds), adventures: {},
  };
  for (const [id, a] of Object.entries(per)) {
    const info = adventures[id];
    const funnel = [...a.firstReach].map(([room, m]) => ({ room, visits: m.size, firstAtMs: quantile([...m.values()].filter(Number.isFinite), 0.5) }))
      .sort((x, y) => (x.firstAtMs ?? Infinity) - (y.firstAtMs ?? Infinity) || y.visits - x.visits);
    const rooms = Object.fromEntries([...a.roomMs].map(([room, l]) => [room, { n: l.length, medianMs: quantile(l, 0.5), p75Ms: quantile(l, 0.75) }]));
    const ended = {};
    for (const [v, room] of a.last) if (!a.won.has(v)) ended[room] = (ended[room] ?? 0) + 1;
    const card = playTimeMinutes(info?.playTime);
    out.adventures[id] = {
      title: info?.title ?? id, startVisits: a.startVisits.size, starts: a.starts, funnel, rooms, endedIn: ended, deaths: a.deaths, hints: a.hints,
      wins: a.wins, medianMinutesToWin: a.winMs.length ? Math.round(quantile(a.winMs, 0.5) / 600) / 100 : null, cardPlayTime: info?.playTime ?? null, cardMinutes: card,
      secrets: a.secrets, ratings: { n: a.ratings.length, mean: a.ratings.length ? Math.round((a.ratings.reduce((s, x) => s + x, 0) / a.ratings.length) * 10) / 10 : null },
      feedback: a.feedback,
    };
  }
  return out;
}

const sec = (ms) => (ms == null ? '-' : ms >= 60000 ? `${(ms / 60000).toFixed(1)} min` : `${Math.round(ms / 1000)} s`);
const sorted = (o) => Object.entries(o).sort((a, b) => b[1] - a[1]);

export function format(r) {
  const L = [];
  L.push(`Adventure Engine telemetry · last ${r.window} · source ${r.source}`);
  L.push(`${r.visits} visits · ${r.startedAdventure} started an adventure · ${r.events} events`);
  const j = r.junk;
  const junkBits = [['unknown events', j.unknownEvent], ['unknown builds', j.unknownBuild], ['rooms not in the adventure', j.unknownRoom], ['bad times', j.badTime], ['flooding visits dropped', j.floodVisits]].filter(([, n]) => n);
  if (junkBits.length) L.push(`Ignored: ${junkBits.map(([k, n]) => `${n} ${k}`).join(', ')}${Object.keys(r.unknownBuilds).length ? ` (builds: ${Object.keys(r.unknownBuilds).map((b) => safeText(b)).join(', ')})` : ''}`);
  for (const [id, a] of Object.entries(r.adventures)) {
    L.push('', `== ${id}${a.title && a.title !== id ? ` (${a.title})` : ''}`);
    L.push(`Starts: ${a.startVisits} visits · ${sorted(a.starts).map(([k, n]) => `${k} ${n}`).join(', ') || 'none'}`);
    if (a.funnel.length) {
      L.push('Rooms, in order of first reach (visits · median / p75 time there):');
      for (const f of a.funnel) { const t = a.rooms[f.room]; L.push(`  ${f.room.padEnd(28)} ${String(f.visits).padStart(5)}   ${sec(t?.medianMs)} / ${sec(t?.p75Ms)}`); }
    }
    const ended = sorted(a.endedIn);
    if (ended.length) L.push(`Ended (not won) in: ${ended.map(([k, n]) => `${k} ${n}`).join(', ')}`);
    const d = sorted(a.deaths); if (d.length) L.push(`Deaths: ${d.map(([k, n]) => `${k} ${n}`).join(', ')}`);
    const h = sorted(a.hints); if (h.length) L.push(`Hints by room: ${h.map(([k, n]) => `${k} ${n}`).join(', ')}`);
    L.push(`Wins: ${a.wins}${a.medianMinutesToWin != null ? ` · median ${a.medianMinutesToWin} min to win` : ''}${a.cardPlayTime ? ` (card says ${a.cardPlayTime})` : ''}`);
    const s = sorted(a.secrets); if (s.length) L.push(`Secrets found: ${s.map(([k, n]) => `${k} ${n}`).join(', ')}`);
    if (a.ratings.n) L.push(`Ratings: ${a.ratings.n}, mean ${a.ratings.mean} of 5`);
    if (a.feedback.length) {
      L.push('Feedback (UNTRUSTED player text, shown escaped):');
      for (const f of a.feedback) L.push(`  [${f.where}${f.rating ? ` ${f.rating}/5` : ''}] ${safeText(f.text)}`);
    }
  }
  if (!Object.keys(r.adventures).length) L.push('', 'No adventure events in this window.');
  return L.join('\n');
}

async function main() {
  // Node's fetch ignores HTTPS_PROXY unless NODE_USE_ENV_PROXY is set at start: run again with it
  if ((process.env.HTTPS_PROXY || process.env.https_proxy) && !process.env.NODE_USE_ENV_PROXY) {
    const r = spawnSync(process.execPath, process.argv.slice(1), { stdio: 'inherit', env: { ...process.env, NODE_USE_ENV_PROXY: '1', NODE_NO_WARNINGS: '1' } });
    process.exit(r.status ?? 1);
  }
  let o;
  try { o = parseArgs(process.argv.slice(2)); } catch (e) { console.error(e.message); process.exit(2); }
  if (o.help) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('*/')[0].replace(/^#!.*\n\/\*\*?/, '').replace(/^ \* ?/gm, '')); return; }
  const rows = await fetchRows(o);
  const r = report(rows, { adventures: loadAdventures(), builds: knownBuilds(), since: o.since, source: o.source });
  console.log(o.json ? JSON.stringify(r, (k, v) => (v instanceof Set ? [...v] : v), 2) : format(r));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((e) => { console.error(`telemetry-report: ${e.message}`); process.exit(1); });
}
