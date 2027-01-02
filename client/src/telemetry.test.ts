import { describe, expect, it } from 'vitest';
import fs from 'fs';
import path from 'path';
import { adventureRef, BATCH_MAX, cleanProps, decide, EVENTS, FAIL_LIMIT, GameTracker, langTag, markServed, POSTHOG, QUEUE_MAX, RATE_PER_MIN, screenClass, SHIPPED_IDS, Telemetry, titleSlug, type TelemetryEnv } from './telemetry';

interface Sent { url: string; body: string; beacon: boolean }
function env(over: Partial<TelemetryEnv> = {}) {
  const sent: Sent[] = [];
  const timers: (() => void)[] = [];
  let now = 1_700_000_000_000;
  const e: TelemetryEnv = {
    search: '', hostname: 'adventureengine.example', protocol: 'https:', devServer: false, doNotTrack: false, pref: null,
    width: 1440, height: 900, language: 'en-GB', build: 'abc123def',
    uuid: () => '4b3f9a2c-1d2e-4f50-8a6b-0c1d2e3f4a5b', now: () => now,
    send: (url, body, beacon) => { sent.push({ url, body, beacon }); return true; },
    setTimer: (fn) => { timers.push(fn); return timers.length; }, clearTimer: () => {},
    ...over,
  };
  return { e, sent, timers, tick: (ms: number) => { now += ms; } };
}
const batch = (s: Sent) => JSON.parse(s.body) as { api_key: string; batch: { event: string; properties: Record<string, unknown>; timestamp: string }[] };

describe('decide: who sends', () => {
  const base = { search: '', hostname: 'adventureengine.example', protocol: 'https:', devServer: false, doNotTrack: false, pref: null };
  it('a player on the site sends', () => expect(decide(base)).toMatchObject({ on: true, source: 'player' }));
  it('telemetry=off, Do Not Track / GPC and the Privacy toggle send nothing', () => {
    expect(decide({ ...base, search: '?telemetry=off' }).on).toBe(false);
    expect(decide({ ...base, doNotTrack: true }).on).toBe(false);
    expect(decide({ ...base, doNotTrack: true, search: '?telemetry=owner' }).on).toBe(false);   // DNT beats the owner link
    expect(decide({ ...base, pref: 'off' }).on).toBe(false);
  });
  it('localhost and the dev server send nothing unless telemetry=dev', () => {
    for (const hostname of ['localhost', '127.0.0.1', '::1', '[::1]', '0.0.0.0', 'app.localhost']) expect(decide({ ...base, hostname }).on).toBe(false);
    expect(decide({ ...base, devServer: true }).on).toBe(false);
    expect(decide({ ...base, hostname: 'localhost', search: '?telemetry=owner' }).on).toBe(false);
    expect(decide({ ...base, hostname: 'localhost', search: '?telemetry=dev&play=x' })).toMatchObject({ on: true, source: 'dev' });
  });
  it('source tags: owner, dev, harness (with its tool); harness alone overrides DNT and the toggle', () => {
    expect(decide({ ...base, search: '?telemetry=owner' }).source).toBe('owner');
    expect(decide({ ...base, search: '?dev' }).source).toBe('dev');
    expect(decide({ ...base, search: '?telemetry=harness&tool=play' })).toMatchObject({ on: true, source: 'harness', tool: 'play' });
    expect(decide({ ...base, hostname: 'localhost', doNotTrack: true, pref: 'off', search: '?telemetry=harness&tool=bad tool!' })).toEqual({ on: true, source: 'harness', why: 'our own automation' });
  });
  it('the desktop app (app://game) sends as a player', () => expect(decide({ ...base, protocol: 'app:', hostname: 'game' })).toMatchObject({ on: true, source: 'player' }));
});

describe('the whitelist', () => {
  it('drops unknown events and properties, and text anywhere but feedback', () => {
    expect(cleanProps('keylogger', { a: 1 })).toBeNull();
    expect(cleanProps('__proto__', {})).toBeNull();
    expect(cleanProps('room', { adventure: 'blackmarsh', room: 'cell', chat: 'hello', name: 'Ann', ms_since_start: 12.6 })).toEqual({ adventure: 'blackmarsh', room: 'cell', ms_since_start: 13 });
    expect(cleanProps('adventure_start', { adventure: 'My <b>Game</b>', how: 'sideways', coop: 'yes' })).toEqual({});
    expect(cleanProps('room', { room: 'x'.repeat(65), ms_since_start: -5 })).toEqual({});
    expect(cleanProps('room', { ms_since_start: Infinity, ms_since_last_room: 1e12 })).toEqual({});
    expect(cleanProps('code_entered', { ok: true, code: 'HALFMOON' })).toEqual({ ok: true });
  });
  it('feedback text is cleaned of control, bidi and zero-width characters and capped at 500', () => {
    const p = cleanProps('feedback', { where: 'death', rating: 9, feedback_text: 'a\u202Eb\u200Bc\u0007 ' + 'z'.repeat(900) });
    expect(p!.rating).toBeUndefined();
    expect(String(p!.feedback_text).startsWith('abc z')).toBe(true);
    expect(Array.from(String(p!.feedback_text)).length).toBe(500);
    expect(cleanProps('feedback', { where: 'win', rating: 4, feedback_text: '   ' })).toEqual({ where: 'win', rating: 4 });
  });
  it('every schema key is a plain name', () => {
    for (const [ev, props] of Object.entries(EVENTS)) { expect(ev).toMatch(/^[a-z_]+$/); for (const k of Object.keys(props)) expect(k).toMatch(/^[a-z_]+$/); }
  });
});

describe('Telemetry: the client', () => {
  it('sends nothing when off', () => {
    const { e, sent, timers } = env({ doNotTrack: true });
    const t = new Telemetry(e);
    t.track('visit'); t.flush(true);
    expect(t.enabled).toBe(false);
    expect(sent).toEqual([]); expect(timers).toEqual([]);
  });
  it('one random id per visit, as distinct_id and $session_id, no person profile, no GeoIP, never stored', () => {
    const store: string[] = [];
    const g = globalThis as unknown as { localStorage?: unknown; sessionStorage?: unknown; document?: unknown };
    g.localStorage = { setItem: (k: string) => store.push(k), getItem: () => null, removeItem: () => {} };
    g.sessionStorage = { setItem: (k: string) => store.push(k), getItem: () => null };
    try {
      const { e, sent } = env();
      const t = new Telemetry(e);
      t.track('visit'); t.track('menu_door', { door: 'play' }); t.flush(false);
      const b = batch(sent[0]);
      expect(sent[0].url).toBe(`${POSTHOG.host}/batch/`);
      expect(b.api_key).toBe(POSTHOG.key);
      expect(b.batch.map((x) => x.event)).toEqual(['visit', 'menu_door']);
      const p = b.batch[1].properties;
      expect(p).toEqual({ door: 'play', source: 'player', build: 'abc123def', app: 'web', screen: 'laptop', lang: 'en',
        distinct_id: t.visitId, $session_id: t.visitId, $process_person_profile: false, $geoip_disable: true });
      expect(t.visitId).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
      expect(Object.keys(p)).not.toContain('$ip');
      expect(b.batch[0].timestamp).toMatch(/^\d{4}-\d\d-\d\dT/);
      expect(store).toEqual([]);
      // a new client (a reload) is a new id
      const t2 = new Telemetry(env({ uuid: () => '0f0e0d0c-0b0a-4908-8706-050403020100' }).e);
      expect(t2.visitId).not.toBe(t.visitId);
    } finally { delete g.localStorage; delete g.sessionStorage; }
  });
  it('an unusable id turns it off', () => expect(new Telemetry(env({ uuid: () => 'nope' }).e).enabled).toBe(false));
  it('the harness tag rides on every event; desktop says app desktop', () => {
    const { e, sent } = env({ search: '?telemetry=harness&tool=tour', protocol: 'app:', hostname: 'game', width: 390, height: 844, language: 'x' });
    const t = new Telemetry(e); t.track('visit'); t.flush(false);
    expect(batch(sent[0]).batch[0].properties).toMatchObject({ source: 'harness', tool: 'tour', app: 'desktop', screen: 'phone', lang: 'other' });
  });
  it('flushes on a timer, at BATCH_MAX, and by beacon when the tab hides', () => {
    const { e, sent, timers } = env();
    const t = new Telemetry(e);
    t.track('visit');
    expect(timers.length).toBe(1);
    timers[0]();
    expect(sent.length).toBe(1);
    for (let i = 0; i < BATCH_MAX; i++) t.track('score', { adventure: 'blackmarsh', points_total: i });
    expect(sent.length).toBe(2);
    expect(batch(sent[1]).batch.length).toBe(BATCH_MAX);
    t.track('undo', { adventure: 'blackmarsh' }); t.flush(true);
    expect(sent[2].beacon).toBe(true);
  });
  it('caps: the queue, the minute and once-a-visit events', () => {
    const { e, tick } = env({ send: () => true, setTimer: () => 1 });
    const t = new Telemetry(e);
    t.track('visit'); t.track('visit');
    expect(t.pending().length).toBe(1);
    for (let i = 0; i < RATE_PER_MIN + 10; i++) t.track('hint', { adventure: 'blackmarsh' });
    expect(t.dropped).toBeGreaterThan(10);
    tick(61_000);
    t.track('hint', { adventure: 'blackmarsh' });
    expect(t.pending().length + t.sent).toBeLessThanOrEqual(RATE_PER_MIN + 1);
    expect(QUEUE_MAX).toBeGreaterThanOrEqual(BATCH_MAX);
  });
  it('no retry storm: failed sends are dropped, and it stops after FAIL_LIMIT in a row', async () => {
    let calls = 0;
    const { e } = env({ send: () => { calls++; return Promise.resolve(false); } });
    const t = new Telemetry(e);
    for (let i = 0; i < FAIL_LIMIT + 2; i++) { t.track('undo', { adventure: 'blackmarsh' }); t.flush(false); await Promise.resolve(); await Promise.resolve(); }
    expect(calls).toBe(FAIL_LIMIT);
    expect(t.enabled).toBe(false);
  });
  it('a throwing sender never reaches the game', () => {
    const t = new Telemetry(env({ send: () => { throw new Error('boom'); } }).e);
    expect(() => { t.track('visit'); t.flush(true); }).not.toThrow();
  });
  it('the Privacy toggle off drops the queue at once', () => {
    const { e, sent } = env();
    const t = new Telemetry(e);
    t.track('visit'); t.setEnabled(false); t.flush(true); t.track('splash_done');
    expect(sent).toEqual([]); expect(t.pending().length).toBe(0);
  });
});

describe('adventures: only ours are named', () => {
  it('a served shipped adventure by id; a package claiming the id, a Workshop item, a local folder: not', () => {
    const served = { metadata: { id: 'blackmarsh' } }; markServed(served);
    expect(adventureRef(served)).toEqual({ ref: 'blackmarsh', ours: true });
    expect(adventureRef({ metadata: { id: 'blackmarsh' } })).toEqual({ ref: 'package', ours: false });
    const ws = { metadata: { id: 'ws-123' } }; markServed(ws);
    expect(adventureRef(ws).ref).toBe('workshop');
    const local = { metadata: { id: 'my-secret-game' } }; markServed(local);
    expect(adventureRef(local).ref).toBe('package');
  });
  it('SHIPPED_IDS are the folders in adventures/', () => {
    const dir = path.resolve(__dirname, '../../adventures');
    const folders = fs.readdirSync(dir).filter((f) => fs.existsSync(path.join(dir, f, 'adventure.json')));
    expect([...SHIPPED_IDS].sort()).toEqual(folders.sort());
  });
  it('titleSlug', () => {
    expect(titleSlug('Water Lily')).toBe('water-lily');
    expect(titleSlug('Éclair! <b>x</b>')).toBe('eclair-b-x-b');
    expect(titleSlug(undefined)).toBeUndefined();
    expect(titleSlug('!!!')).toBeUndefined();
  });
  it('screen and language', () => {
    expect(screenClass(390, 844)).toBe('phone'); expect(screenClass(844, 390)).toBe('phone');
    expect(screenClass(1024, 768)).toBe('tablet'); expect(screenClass(1440, 900)).toBe('laptop'); expect(screenClass(2560, 1440)).toBe('desktop');
    expect(langTag('pt-BR')).toBe('pt'); expect(langTag('')).toBe('other');
  });
});

describe('GameTracker', () => {
  function game(adventure: object, coop = false) {
    const { e, sent } = env({ send: (url, body, beacon) => { sent.push({ url, body, beacon }); return true; } });
    const t = new Telemetry(e);
    let clock = 0;
    const g = new GameTracker(adventure as never, { client: t, coop, now: () => clock });
    const eng = { currentViewId: 'crash', score: 0, over: null as { won: boolean; title?: string } | null,
      getScore() { return this.score; }, getGameOverResult() { return this.over; } };
    const events = () => { t.flush(false); return sent.flatMap((s) => batch(s).batch); };
    return { g, eng, events, at: (ms: number) => { clock = ms; } };
  }
  const ours = () => { const a = { metadata: { id: 'follow-the-water' }, setting: { max_score: 22 } }; markServed(a); return a; };

  it('start, rooms with times, a score rise, a death with its title slug, undo, a win, no quit after it', () => {
    const { g, eng, events, at } = game(ours());
    g.start('fresh'); g.observe(eng);
    at(5000); eng.currentViewId = 'creek'; g.observe(eng);
    at(6000); eng.score = 2; g.observe(eng);
    at(9000); eng.over = { won: false, title: 'Water Lily' }; g.observe(eng); g.observe(eng);
    g.undo(); eng.over = null; g.observe(eng);
    at(20000); eng.over = { won: true, title: 'Rescued' }; eng.score = 22; g.observe(eng);
    g.secret('ate_everything');
    g.quit('menu');
    const ev = events();
    expect(ev.map((x) => x.event)).toEqual(['adventure_start', 'room', 'room', 'score', 'death', 'undo', 'score', 'win', 'secret']);
    expect(ev[0].properties).toMatchObject({ adventure: 'follow-the-water', how: 'fresh', coop: false });
    expect(ev[1].properties).toMatchObject({ room: 'crash', ms_since_start: 0 });
    expect(ev[1].properties.from).toBeUndefined();
    expect(ev[2].properties).toMatchObject({ room: 'creek', from: 'crash', ms_since_last_room: 5000, ms_since_start: 5000 });
    expect(ev[4].properties).toMatchObject({ room: 'creek', title_id: 'water-lily', ms_since_start: 9000 });
    expect(ev[7].properties).toMatchObject({ score: 22, max_score: 22, ms_since_start: 20000, coop: false });
    expect(ev[8].properties).toMatchObject({ secret_id: 'ate_everything' });
  });
  it('a package or Workshop game: no rooms, titles or secret ids, ever', () => {
    const { g, eng, events } = game({ metadata: { id: 'follow-the-water' } }, true);
    g.start('fresh'); g.observe(eng); eng.currentViewId = 'my house at 12 Elm St'; g.observe(eng);
    eng.over = { won: false, title: 'Killed by John Smith' }; g.observe(eng);
    g.secret('secret'); g.hint(); g.quit('closed');
    for (const x of events()) {
      expect(x.properties.adventure).toBe('package');
      for (const k of ['room', 'from', 'title_id', 'secret_id']) expect(x.properties[k]).toBeUndefined();
    }
  });
  it('quit: the menu once, a hidden tab only after 30 s and once, then the close', () => {
    const { g, eng, events, at } = game(ours());
    g.start('code'); g.observe(eng);
    at(10_000); g.quit('tab_hidden');
    at(40_000); g.quit('tab_hidden'); g.quit('tab_hidden');
    g.quit('closed'); g.quit('menu');
    const q = events().filter((x) => x.event === 'quit').map((x) => x.properties.how);
    expect(q).toEqual(['tab_hidden', 'closed']);
  });
  it('a restore reseeds: the put-back room is not a move', () => {
    const { g, eng, events } = game(ours());
    g.start('continue'); g.observe(eng);
    g.restore(); eng.currentViewId = 'ridge'; g.observe(eng);
    eng.currentViewId = 'fig'; g.observe(eng);
    expect(events().filter((x) => x.event === 'room').map((x) => x.properties.room)).toEqual(['crash', 'fig']);
  });
  it('attach/detach: a StrictMode remount starts once and leaves no quit', async () => {
    const { g, eng, events } = game(ours());
    g.attach('fresh'); g.detach(); g.attach('fresh'); g.observe(eng);
    await new Promise((r) => setTimeout(r, 5));
    expect(events().map((x) => x.event)).toEqual(['adventure_start', 'room']);
    g.detach();
    await new Promise((r) => setTimeout(r, 5));
    expect(events().filter((x) => x.event === 'quit').length).toBe(1);
  });
});
