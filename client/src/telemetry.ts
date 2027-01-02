/**
 * Anonymous, cookie-free play telemetry (owner, Jan 2027: "get insight into who is engaging with our app … how deeply,
 * how long"), sent to PostHog Cloud (US) with no SDK: a small queue of whitelisted events, POSTed in batches to the
 * capture API's /batch/ endpoint every 10 s and with navigator.sendBeacon as the tab hides or closes.
 *
 * Privacy, by construction (the menu's Privacy panel says the same in plain words; TECHNICAL_DEEP_DIVE → Telemetry):
 * - No identifier outlives the visit: `distinct_id` and `$session_id` are one crypto.randomUUID() held in a module
 *   variable. Never a cookie, localStorage or sessionStorage; a reload is a new visit. `$process_person_profile: false`
 *   keeps PostHog from making a person profile, `$geoip_disable: true` from looking up a place from the address, and the
 *   project discards client IPs. No user agent string: only a coarse screen class and the language's primary subtag.
 * - Never a word a player, builder or Workshop item wrote: every event has a fixed schema (EVENTS) of allowed property
 *   names and value kinds, and anything else is dropped. Ids must match /^[a-z0-9_-]{1,64}$/i. An adventure is named by
 *   its id only when it is one of ours (SHIPPED_IDS) and was read from where we serve it (markServed), never from a
 *   dropped package or a Workshop item (those are `package` / `workshop`, with no room, death or secret ids). The one
 *   free text is the end card's optional feedback box, sent only on its Send click, cleaned (untrustedText.ts) and cut to
 *   500 characters.
 * - Off when the page says `telemetry=off`, when the browser sends Do Not Track or Global Privacy Control, when the
 *   player turns "Share anonymous play data" off (localStorage `ae.telemetry` = "off": a preference, not an identifier),
 *   and on the dev server / localhost unless the address says `telemetry=dev` (or `telemetry=harness`). Our own
 *   automation (`telemetry=harness`) is the one thing that overrides Do Not Track and the preference: it is a test
 *   browser of ours, not a person.
 * - It never throws into the game and never storms: a capped queue (QUEUE_MAX), a per-minute cap (RATE_PER_MIN), no
 *   retries, and after FAIL_LIMIT failed sends in a row it stops for the visit.
 */
import { cleanPackageText } from './untrustedText';

declare const __AE_BUILD__: string;

export const POSTHOG = {
  host: 'https://us.i.posthog.com',
  /** The project's public ingestion token: write-only, meant to be in pages (it can't read anything back). */
  key: 'phc_n9oD3SyAsoC7Q4CcaYbL8BUGFkCWHBfWT58KytfDFAZW',
} as const;
export const PREF_KEY = 'ae.telemetry';
export const FLUSH_MS = 10_000;
export const QUEUE_MAX = 200;
export const BATCH_MAX = 50;
export const RATE_PER_MIN = 120;
export const FAIL_LIMIT = 3;
export const FEEDBACK_MAX = 500;
/** A time longer than this (ms) is not a real play time: dropped. */
const MS_MAX = 24 * 3600 * 1000;

/** The adventures that are ours: the only ones named by id (with their rooms, deaths and secrets). tools/test checks
 *  it against adventures/. */
export const SHIPPED_IDS: ReadonlySet<string> = new Set([
  'follow-the-water', 'wreck-of-the-marguerite', 'halfmoon-ledge', 'blackmarsh', 'tilly-and-the-attic-door',
  'as-big-as-it-looks', 'moon-in-the-millpond', 'wren-and-the-frozen-flame', 'the-harvest', 'the-tinker-and-the-stolen-tick',
]);

// ── The whitelist ────────────────────────────────────────────────────────────────────────────────────────────────────
type Kind = 'id' | 'bool' | 'int' | 'feedback' | readonly string[];
const ID = /^[a-z0-9_-]{1,64}$/i;
const HOW = ['fresh', 'code', 'save', 'continue'] as const;
const WHERE = ['death', 'win'] as const;
/** Every event and the properties it may carry. Nothing else is ever sent. */
export const EVENTS: Record<string, Record<string, Kind>> = {
  visit: {},
  splash_done: {},
  menu_door: { door: ['play', 'build'] },
  menu_pill: { pill: ['sound', 'cursors', 'credits', 'privacy', 'exit'] },
  build_tab: { tab: 'id' },
  guide_open: { guide: 'id' },
  workshop_browse: {},
  file_loaded: { kind: ['zip', 'json'] },
  code_entered: { ok: 'bool', adventure: 'id' },
  adventure_start: { adventure: 'id', how: HOW, coop: 'bool' },
  room: { adventure: 'id', room: 'id', from: 'id', ms_since_last_room: 'int', ms_since_start: 'int' },
  hint: { adventure: 'id', room: 'id' },
  death: { adventure: 'id', room: 'id', title_id: 'id', ms_since_start: 'int' },
  undo: { adventure: 'id' },
  restore: { adventure: 'id' },
  checkpoint_restart: { adventure: 'id' },
  secret: { adventure: 'id', secret_id: 'id' },
  score: { adventure: 'id', points_total: 'int' },
  win: { adventure: 'id', ms_since_start: 'int', score: 'int', max_score: 'int', secrets_found: 'int', coop: 'bool' },
  quit: { adventure: 'id', room: 'id', ms_since_start: 'int', how: ['menu', 'tab_hidden', 'closed'] },
  skip_intro: { adventure: 'id' },
  feedback: { adventure: 'id', where: WHERE, rating: 'int', feedback_text: 'feedback' },
};
/** At most this many of an event in one visit (the rest are dropped). */
const PER_VISIT: Record<string, number> = { visit: 1, splash_done: 3, feedback: 5, code_entered: 30, workshop_browse: 20 };

/** `v` as `kind` allows, or undefined (dropped). */
export function cleanValue(kind: Kind, v: unknown): string | number | boolean | undefined {
  if (Array.isArray(kind)) return typeof v === 'string' && kind.includes(v) ? v : undefined;
  switch (kind) {
    case 'id': return typeof v === 'string' && ID.test(v) ? v : undefined;
    case 'bool': return typeof v === 'boolean' ? v : undefined;
    case 'int': return typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= MS_MAX ? Math.round(v) : undefined;
    case 'feedback': {
      if (typeof v !== 'string') return undefined;
      const t = cleanPackageText(v, FEEDBACK_MAX + 1).trim();
      const cut = Array.from(t).slice(0, FEEDBACK_MAX).join('');
      return cut ? cut : undefined;
    }
  }
  return undefined;
}

/** The properties of `event` the whitelist allows, or null for an unknown event. */
export function cleanProps(event: string, props: Record<string, unknown> = {}): Record<string, string | number | boolean> | null {
  const schema = Object.prototype.hasOwnProperty.call(EVENTS, event) ? EVENTS[event] : null;
  if (!schema) return null;
  const out: Record<string, string | number | boolean> = {};
  for (const k of Object.keys(schema)) {
    if (!Object.prototype.hasOwnProperty.call(props, k)) continue;
    const v = cleanValue(schema[k], props[k]);
    if (v !== undefined) out[k] = v;
  }
  if (event === 'feedback' && typeof out.rating === 'number' && (out.rating < 1 || out.rating > 5)) delete out.rating;
  return out;
}

// ── Where we are ─────────────────────────────────────────────────────────────────────────────────────────────────────
export type Source = 'player' | 'harness' | 'owner' | 'dev';
export interface TelemetryEnv {
  search: string;
  hostname: string;
  protocol: string;
  /** Vite's dev server (import.meta.env.DEV). */
  devServer: boolean;
  doNotTrack: boolean;
  /** localStorage `ae.telemetry`, or null. */
  pref: string | null;
  width: number;
  height: number;
  language: string;
  build: string;
  uuid: () => string;
  now: () => number;
  send: (url: string, body: string, beacon: boolean) => Promise<boolean> | boolean;
  setTimer: (fn: () => void, ms: number) => unknown;
  clearTimer: (t: unknown) => void;
}

export interface Decision { on: boolean; source: Source; tool?: string; why: string }

const LOCAL = /^(localhost|127(?:\.\d{1,3}){3}|\[?::1\]?|0\.0\.0\.0|.*\.localhost)$/i;
export function isLocalHost(hostname: string): boolean { return LOCAL.test(hostname) || hostname === ''; }

/** Whether this page sends, and as whom (see the file's head). */
export function decide(env: Pick<TelemetryEnv, 'search' | 'hostname' | 'protocol' | 'devServer' | 'doNotTrack' | 'pref'>): Decision {
  let q: URLSearchParams;
  try { q = new URLSearchParams(env.search); } catch { q = new URLSearchParams(); }
  const t = q.get('telemetry');
  const desktop = env.protocol === 'app:';
  const local = !desktop && (env.devServer || isLocalHost(env.hostname) || env.protocol === 'file:');
  if (t === 'off') return { on: false, source: 'player', why: 'telemetry=off' };
  if (t === 'harness') {
    const tool = q.get('tool');
    return { on: true, source: 'harness', ...(tool && ID.test(tool) ? { tool } : {}), why: 'our own automation' };
  }
  if (env.doNotTrack) return { on: false, source: 'player', why: 'Do Not Track or Global Privacy Control' };
  if (env.pref === 'off') return { on: false, source: 'player', why: 'turned off in Privacy' };
  if (local) return t === 'dev' ? { on: true, source: 'dev', why: 'telemetry=dev' } : { on: false, source: 'dev', why: 'the dev server sends nothing' };
  if (t === 'owner') return { on: true, source: 'owner', why: 'telemetry=owner' };
  if (t === 'dev' || q.has('dev')) return { on: true, source: 'dev', why: 'dev' };
  return { on: true, source: 'player', why: 'on' };
}

export function screenClass(w: number, h: number): 'phone' | 'tablet' | 'laptop' | 'desktop' {
  const short = Math.min(w, h), long = Math.max(w, h);
  if (short < 500) return 'phone';
  if (long < 1100) return 'tablet';
  if (long < 1700) return 'laptop';
  return 'desktop';
}
export function langTag(language: string): string {
  const p = String(language || '').split(/[-_]/)[0].toLowerCase();
  return /^[a-z]{2,3}$/.test(p) ? p : 'other';
}

// ── The client ───────────────────────────────────────────────────────────────────────────────────────────────────────
interface Queued { event: string; properties: Record<string, unknown>; timestamp: string }

export class Telemetry {
  private env: TelemetryEnv;
  private decision: Decision;
  private readonly id: string;
  private queue: Queued[] = [];
  private timer: unknown = null;
  private fails = 0;
  private stopped = false;
  private minute = { start: 0, n: 0 };
  private counts = new Map<string, number>();
  private base: Record<string, unknown>;
  /** Dropped by a cap (the queue, the minute, the visit): shown in tests and on `__telemetry`. */
  dropped = 0;
  sent = 0;

  constructor(env: TelemetryEnv) {
    this.env = env;
    this.decision = decide(env);
    let id = '';
    try { id = env.uuid(); } catch { /* none */ }
    this.id = /^[0-9a-f-]{36}$/i.test(id) ? id : '';
    if (!this.id) this.decision = { ...this.decision, on: false, why: 'no random id' };
    const build = /^[0-9a-f]{4,40}$/i.test(env.build) ? env.build : 'unknown';
    this.base = {
      source: this.decision.source, build, app: env.protocol === 'app:' ? 'desktop' : 'web',
      screen: screenClass(env.width, env.height), lang: langTag(env.language),
      ...(this.decision.tool ? { tool: this.decision.tool } : {}),
    };
  }

  get enabled(): boolean { return this.decision.on && !this.stopped; }
  get why(): string { return this.decision.why; }
  get source(): Source { return this.decision.source; }
  /** The visit's id (tests only; never shown or stored). */
  get visitId(): string { return this.id; }

  /** Turn sending off (or back on) for the rest of the visit, as the Privacy toggle does. Off drops what is queued. */
  setEnabled(on: boolean, envPatch: Partial<TelemetryEnv> = {}): void {
    if (!on) { this.decision = { ...this.decision, on: false, why: 'turned off in Privacy' }; this.queue = []; this.clear(); return; }
    this.env = { ...this.env, ...envPatch, pref: null };
    const d = decide(this.env);
    this.decision = this.id ? d : { ...d, on: false };
    this.base.source = this.decision.source;
  }

  /** Queue one event (whitelisted and capped); never throws. */
  track(event: string, props: Record<string, unknown> = {}): void {
    try {
      if (!this.enabled) return;
      const clean = cleanProps(event, props);
      if (!clean) return;
      const now = this.env.now();
      if (now - this.minute.start >= 60_000) this.minute = { start: now, n: 0 };
      const per = this.counts.get(event) ?? 0;
      if (this.minute.n >= RATE_PER_MIN || per >= (PER_VISIT[event] ?? Infinity) || this.queue.length >= QUEUE_MAX) { this.dropped++; return; }
      this.minute.n++;
      this.counts.set(event, per + 1);
      this.queue.push({
        event,
        properties: { ...clean, ...this.base, distinct_id: this.id, $session_id: this.id, $process_person_profile: false, $geoip_disable: true },
        timestamp: new Date(now).toISOString(),
      });
      if (this.queue.length >= BATCH_MAX) this.flush(false);
      else if (this.timer === null) this.timer = this.env.setTimer(() => { this.timer = null; this.flush(false); }, FLUSH_MS);
    } catch { /* telemetry never breaks the game */ }
  }

  /** The request body for a batch (PostHog's /batch/ format). */
  static body(batch: Queued[]): string {
    return JSON.stringify({ api_key: POSTHOG.key, batch });
  }

  /** Send what is queued: a fetch, or with `beacon` (the tab hiding or closing) navigator.sendBeacon. */
  flush(beacon: boolean): void {
    try {
      this.clear();
      if (!this.enabled || !this.queue.length) return;
      while (this.queue.length) {
        const batch = this.queue.splice(0, BATCH_MAX);
        const result = this.env.send(`${POSTHOG.host}/batch/`, Telemetry.body(batch), beacon);
        const settle = (ok: boolean) => {
          if (ok) { this.fails = 0; this.sent += batch.length; return; }
          if (++this.fails >= FAIL_LIMIT) { this.stopped = true; this.queue = []; }
        };
        if (typeof result === 'boolean') settle(result);
        else result.then(settle, () => settle(false));
        if (this.stopped) break;
      }
    } catch { /* never */ }
  }

  private clear() { if (this.timer !== null) { this.env.clearTimer(this.timer); this.timer = null; } }

  /** Queued events (tests). */
  pending(): readonly Queued[] { return this.queue; }
}

// ── The page's one client ────────────────────────────────────────────────────────────────────────────────────────────
function readPref(): string | null { try { return globalThis.localStorage?.getItem(PREF_KEY) ?? null; } catch { return null; } }

/** The real page's env, or null outside a browser (tests, Node). */
function browserEnv(): TelemetryEnv | null {
  const w = globalThis as unknown as Window & typeof globalThis;
  if (typeof window === 'undefined' || typeof w.location === 'undefined' || typeof w.fetch !== 'function') return null;
  const nav = w.navigator as Navigator & { globalPrivacyControl?: boolean; msDoNotTrack?: string };
  const dnt = nav?.doNotTrack === '1' || nav?.doNotTrack === 'yes' || (w as unknown as { doNotTrack?: string }).doNotTrack === '1' || nav?.globalPrivacyControl === true;
  let build = 'unknown';
  try { build = typeof __AE_BUILD__ === 'string' ? __AE_BUILD__ : 'unknown'; } catch { /* not defined */ }
  let dev = false;
  try { dev = !!import.meta.env?.DEV; } catch { /* none */ }
  return {
    search: w.location.search, hostname: w.location.hostname, protocol: w.location.protocol, devServer: dev,
    doNotTrack: dnt, pref: readPref(), width: w.innerWidth || 0, height: w.innerHeight || 0, language: nav?.language ?? '',
    build, uuid: () => w.crypto.randomUUID(), now: () => Date.now(),
    send: (url, body, beacon) => {
      // text/plain is a CORS-safelisted type, so this is a "simple" request: no preflight, sendBeacon accepts it
      // everywhere, and no-cors works from any origin (app://game included). The answer is opaque: a request that
      // went out counts as sent; a network failure is a failure.
      if (beacon && typeof nav.sendBeacon === 'function') {
        try { if (nav.sendBeacon(url, new Blob([body], { type: 'text/plain' }))) return true; } catch { /* fall through to fetch */ }
      }
      return w.fetch(url, { method: 'POST', body, headers: { 'Content-Type': 'text/plain' }, keepalive: true, credentials: 'omit', mode: 'no-cors', cache: 'no-store', referrerPolicy: 'no-referrer' })
        .then((r) => r.ok || r.type === 'opaque', () => false);
    },
    setTimer: (fn, ms) => w.setTimeout(fn, ms), clearTimer: (t) => w.clearTimeout(t as number),
  };
}

let client: Telemetry | null = null;
let started = false;

/** The page's client (created once; a no-op client outside a browser). */
export function telemetry(): Telemetry {
  if (!client) {
    const env = browserEnv();
    client = new Telemetry(env ?? {
      search: '', hostname: '', protocol: 'file:', devServer: true, doNotTrack: true, pref: 'off', width: 0, height: 0, language: '',
      build: 'unknown', uuid: () => '', now: () => 0, send: () => false, setTimer: () => null, clearTimer: () => {},
    });
  }
  return client;
}

/** Start: the visit event, the 10 s flushes, and a beacon as the tab hides or the page goes. Called once by main.tsx. */
export function startTelemetry(): void {
  if (started) return;
  started = true;
  const t = telemetry();
  t.track('visit');
  try {
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') t.flush(true); });
    window.addEventListener('pagehide', () => t.flush(true));
    Object.defineProperty(window, '__telemetry', { value: { get enabled() { return t.enabled; }, get source() { return t.source; }, get why() { return t.why; } } });
  } catch { /* no document */ }
}

/** Queue an event on the page's client. */
export function track(event: string, props: Record<string, unknown> = {}): void { telemetry().track(event, props); }

/** The Privacy toggle: the player's preference (localStorage `ae.telemetry`), applied at once. */
export function telemetryPref(): boolean { return readPref() !== 'off'; }
export function setTelemetryPref(on: boolean): void {
  try { if (on) globalThis.localStorage?.removeItem(PREF_KEY); else globalThis.localStorage?.setItem(PREF_KEY, 'off'); } catch { /* private window */ }
  telemetry().setEnabled(on);
}

// ── Adventures ───────────────────────────────────────────────────────────────────────────────────────────────────────
/** Adventures read from where we serve them (adventureJson.ts fetchAdventureJson), not from a dropped package. */
const served = new WeakSet<object>();
export function markServed(adventure: object): void { served.add(adventure); }

/** What an adventure is called in events: its id if it is ours and served, else `workshop` or `package`. */
export function adventureRef(adventure: { metadata?: { id?: unknown } } | null | undefined): { ref: string; ours: boolean } {
  const id = adventure?.metadata?.id;
  if (typeof id === 'string' && id.startsWith('ws-')) return { ref: 'workshop', ours: false };
  if (adventure && typeof id === 'string' && SHIPPED_IDS.has(id) && served.has(adventure)) return { ref: id, ours: true };
  return { ref: 'package', ours: false };
}

/** A stable slug of a death's title ("Water Lily" → "water-lily"), for our own adventures. */
export function titleSlug(title: string | undefined): string | undefined {
  if (!title) return undefined;
  const s = String(title).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 64).replace(/-+$/, '');
  return s || undefined;
}

/** The parts of the engine a game's events read. */
export interface TrackedEngine {
  currentViewId: string;
  getScore(): number;
  getGameOverResult(): { won: boolean; title?: string } | null;
}

/**
 * One game's events (AdventurePlayer owns one): adventure_start, each room reached, deaths, the win, score rises,
 * hints, undo/restore/checkpoint restarts, secrets, Skip intro and where the player left. observe() is called on every
 * render with the current engine; reseed() after the engine is replaced or put back, so a restored state isn't a move.
 */
export class GameTracker {
  private t: Telemetry;
  private readonly ref: string;
  private readonly ours: boolean;
  private readonly coop: boolean;
  private readonly maxScore: number | undefined;
  private startAt = 0;
  private lastRoomAt = 0;
  private view: string | null = null;
  private over: object | null = null;
  private score = 0;
  private seeded = false;
  private won = false;
  private quitSent = false;
  private hiddenSent = false;
  private started = false;
  private now: () => number;

  constructor(adventure: { metadata?: { id?: unknown }; setting?: { max_score?: number } }, opts: { coop?: boolean; client?: Telemetry; now?: () => number } = {}) {
    this.t = opts.client ?? telemetry();
    const r = adventureRef(adventure);
    this.ref = r.ref; this.ours = r.ours;
    this.coop = !!opts.coop;
    this.maxScore = typeof adventure?.setting?.max_score === 'number' ? adventure.setting.max_score : undefined;
    this.now = opts.now ?? (() => (typeof performance !== 'undefined' ? performance.now() : Date.now()));
  }

  private since() { return this.now() - this.startAt; }
  private room(id: string | null) { return this.ours && id ? id : undefined; }

  /** A game begins (at mount, and on Restart or a code typed in the game). */
  start(how: (typeof HOW)[number]): void {
    this.startAt = this.lastRoomAt = this.now();
    this.started = true; this.won = false; this.quitSent = false; this.hiddenSent = false;
    this.view = null; this.over = null; this.score = 0; this.seeded = false;
    this.t.track('adventure_start', { adventure: this.ref, how, coop: this.coop });
  }

  private leaving: unknown = null;
  /** The player's screen mounted: the game's start (once; StrictMode's remount only cancels the pending quit). */
  attach(how: (typeof HOW)[number]): void {
    if (this.leaving !== null) { clearTimeout(this.leaving as number); this.leaving = null; }
    if (!this.started) this.start(how);
  }
  /** It unmounted: left to the menu (a lobby's way back, a key change), unless a remount follows at once. */
  detach(): void {
    if (this.leaving !== null) clearTimeout(this.leaving as number);
    this.leaving = setTimeout(() => { this.leaving = null; this.quit('menu'); }, 0);
  }
  /** A code typed in the game's ☰ → Enter a code (never the code). */
  code(ok: boolean): void { this.t.track('code_entered', { ok, adventure: this.ref }); }

  /** After Undo, a restore or a checkpoint: the engine's state now is where play goes on from, not a move. */
  reseed(): void { this.seeded = false; }

  observe(engine: TrackedEngine): void {
    if (!this.started) return;
    try {
      const view = engine.currentViewId;
      const over = engine.getGameOverResult();
      const score = engine.getScore();
      if (!this.seeded) {
        this.seeded = true;
        const first = this.view === null;
        this.over = over; this.score = score;
        if (first) this.enter(view); else this.view = view;
        return;
      }
      if (view !== this.view) this.enter(view);
      if (score > this.score) this.t.track('score', { adventure: this.ref, points_total: score });
      this.score = score;
      if (over && over !== this.over) {
        if (over.won) {
          this.won = true;
          this.t.track('win', { adventure: this.ref, ms_since_start: this.since(), score, coop: this.coop, ...(this.maxScore != null ? { max_score: this.maxScore } : {}), secrets_found: this.secrets });
        } else {
          this.t.track('death', { adventure: this.ref, room: this.room(view), ms_since_start: this.since(), ...(this.ours ? { title_id: titleSlug(over.title) } : {}) });
        }
      }
      this.over = over;
    } catch { /* never */ }
  }

  private enter(view: string) {
    const now = this.now();
    this.t.track('room', { adventure: this.ref, room: this.room(view), from: this.room(this.view), ms_since_last_room: now - this.lastRoomAt, ms_since_start: now - this.startAt });
    this.view = view; this.lastRoomAt = now;
  }

  private secrets = 0;
  secret(id: string): void { this.secrets++; this.t.track('secret', { adventure: this.ref, ...(this.ours ? { secret_id: id } : {}) }); }
  hint(): void { this.t.track('hint', { adventure: this.ref, room: this.room(this.view) }); }
  undo(): void { this.t.track('undo', { adventure: this.ref }); this.reseed(); }
  restore(): void { this.t.track('restore', { adventure: this.ref }); this.reseed(); }
  checkpoint(): void { this.t.track('checkpoint_restart', { adventure: this.ref }); this.reseed(); }
  skipIntro(): void { this.t.track('skip_intro', { adventure: this.ref }); }
  feedback(where: (typeof WHERE)[number], rating?: number, text?: string): void {
    this.t.track('feedback', { adventure: this.ref, where, ...(rating ? { rating } : {}), ...(text ? { feedback_text: text } : {}) });
    this.t.flush(false);
  }

  /** The player left: to the menu (once), or the tab hidden after 30 s of play (once a game), or the page closing. */
  quit(how: 'menu' | 'tab_hidden' | 'closed'): void {
    if (!this.started || this.won || this.quitSent) return;
    if (how === 'tab_hidden') { if (this.hiddenSent || this.since() < 30_000) return; this.hiddenSent = true; }
    else this.quitSent = true;
    this.t.track('quit', { adventure: this.ref, room: this.room(this.view), ms_since_start: this.since(), how });
    if (how !== 'menu') this.t.flush(true);   // the page is hiding or going: now, by beacon
  }
}
