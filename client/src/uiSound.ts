/**
 * The menu's UI sounds: a soft tick when a control is hovered or keyboard-focused, and one sound when anything is
 * chosen: the splash's harp run (owner, Dec 10 2026: "clicking on anything should be the same sound as clicking to
 * continue in the splash screen", a little quieter). The choice names (select, open, back, begin) are kept so callers
 * say what happened; they all play begin.mp3. The files are made by code (tools/make-menu-sfx.py → public/menu/sfx/)
 * and mastered like the game's effects, so they play at the effect gain (0.5).
 *
 * - Nothing plays before the first click or key (browsers would refuse it anyway, and a menu shouldn't start talking).
 * - Hover ticks are rate-limited, so sweeping the mouse across the cards doesn't machine-gun; a click's harp run
 *   fades out the one before it (FADE_MS), so quick clicks never stack into a wash.
 * - They pass the audio gate the way the title music does (data-menu-audio, audioBus.ts): a game that just closed
 *   has shut the gate, and the menu still answers.
 * - Only the menu calls these, and the password screen (PasswordScreen.tsx), which a game opens from its ☰ menu. `setUiSoundMuted` silences them (nothing in the app mutes the menu yet).
 */
import { publicUrl } from './publicUrl';
export type UiSound = 'hover' | 'select' | 'open' | 'back' | 'begin';

/** The game's effect gain (tools/advkit/audio.py GAIN): the files are mastered for it. */
const VOLUME = 0.5;
/** The sound file each one plays: every choice is the splash's harp run. */
type UiFile = 'hover' | 'begin';
const FILES: UiFile[] = ['hover', 'begin'];
const fileOf = (name: UiSound): UiFile => (name === 'hover' ? 'hover' : 'begin');
/** Per-file trims on VOLUME (owner, Dec 5 2026: the harp run was "loud and jarring", so a third; Dec 10 2026: now that
 *  it answers every click, "volume down a little", 0.7 of that, about -3 dB). */
const TRIM: Partial<Record<UiFile, number>> = { begin: 0.7 / 3 };
const volumeOf = (f: UiFile) => VOLUME * (TRIM[f] ?? 1);
/** Copies of each sound, so a quick second hover or click doesn't cut the first one off. */
const POOL = 3;
/** The least time between two hover ticks, in ms. */
export const HOVER_GAP_MS = 90;

const pools = new Map<UiFile, HTMLAudioElement[]>();
const next = new Map<UiFile, number>();
const lastPlayed = new Map<UiFile, number>();
let muted = false;
let gestured = false;
let listening = false;
let lastHover = -Infinity;

const url = (f: UiFile) => publicUrl(`/menu/sfx/${f}.mp3`);

function hasGesture(): boolean {
  if (gestured) return true;
  const ua = (navigator as Navigator & { userActivation?: { hasBeenActive: boolean } }).userActivation;
  return !!ua?.hasBeenActive;
}

/** Load every sound (no playing) and start watching for the first click or key. Safe to call more than once. */
export function preloadUiSounds(): void {
  if (typeof Audio === 'undefined') return;
  if (!listening) {
    listening = true;
    // capture phase: this runs before the click or key that the menu answers, so that first gesture gets its sound
    const mark = () => { gestured = true; };
    window.addEventListener('pointerdown', mark, { capture: true, once: true });
    window.addEventListener('keydown', mark, { capture: true, once: true });
  }
  for (const name of FILES) {
    if (pools.has(name)) continue;
    const list: HTMLAudioElement[] = [];
    for (let i = 0; i < POOL; i++) {
      const a = new Audio();
      a.preload = 'auto';
      a.volume = volumeOf(name);
      a.dataset.menuAudio = '1';   // past the audio gate, like the title music
      a.dataset.uiSound = name;
      a.src = url(name);
      list.push(a);
    }
    pools.set(name, list);
    next.set(name, 0);
  }
}

/** The file a UI sound plays (every choice plays the splash's harp run). */
export function uiSoundFile(name: UiSound): string { return url(fileOf(name)); }

/** Play one UI sound now (after the first gesture, unless muted). */
export function playUiSound(sound: UiSound): void {
  if (muted || !hasGesture()) return;
  const name = fileOf(sound);
  // one choice, one sound: a click and the key shortcut or callback behind it don't both play
  const now = performance.now();
  if (name !== 'hover' && now - (lastPlayed.get(name) ?? -Infinity) < 80) return;
  lastPlayed.set(name, now);
  // a choice changes the page under a still mouse: no tick for whatever is under it now
  if (name !== 'hover') holdUiHover(300, now);
  if (!pools.has(name)) preloadUiSounds();
  const list = pools.get(name);
  if (!list) return;
  const k = next.get(name) ?? 0;
  next.set(name, (k + 1) % list.length);
  const a = list[k];
  // runs never stack: the harp run still sounding from the last click fades out (FADE_MS) as this one starts
  if (name !== 'hover') for (const b of list) if (b !== a && !b.paused) fadeOut(b);
  try {
    a.currentTime = 0;
    a.volume = volumeOf(name);
    void a.play()?.catch(() => {});
  } catch { /* no audio here */ }
}

/** How long an earlier harp run takes to fade when a new one starts, in ms. */
export const FADE_MS = 80;

/** Fade one playing sound out over FADE_MS, then stop it (its volume is set again when it next plays). */
export function fadeOut(a: HTMLAudioElement, ms: number = FADE_MS): void {
  const from = a.volume, start = performance.now();
  const step = () => {
    const t = Math.min(1, (performance.now() - start) / ms);
    try { a.volume = from * (1 - t); } catch { /* ignore */ }
    if (t < 1 && !a.paused) requestAnimationFrame(step);
    else { try { a.pause(); } catch { /* ignore */ } }
  };
  if (typeof requestAnimationFrame === 'undefined') { try { a.pause(); } catch { /* ignore */ } return; }
  requestAnimationFrame(step);
}

/** The hover tick, at most once every HOVER_GAP_MS. `now` is for tests. */
export function playUiHover(now: number = performance.now()): boolean {
  if (!shouldTick(now)) return false;
  playUiSound('hover');
  return true;
}

/** The rate limit on its own: true (and the clock moves on) when a tick may play at `now`. */
export function shouldTick(now: number): boolean {
  if (now - lastHover < HOVER_GAP_MS) return false;
  lastHover = now;
  return true;
}

/** No hover ticks for the next `ms` (the menu just appeared under a mouse that hasn't moved). */
export function holdUiHover(ms: number, now: number = performance.now()): void {
  lastHover = Math.max(lastHover, now + ms - HOVER_GAP_MS);
}

export function setUiSoundMuted(on: boolean): void { muted = on; }

/**
 * Which sound choosing a control makes, from what it is (its data attributes and role), or null for none.
 * `is(selector)` answers whether the control matches a CSS selector.
 */
export function chooseSound(is: (selector: string) => boolean): UiSound | null {
  if (is('[disabled], [aria-disabled="true"], [data-splash]')) return null;   // the splash plays 'begin' itself
  if (is('[data-door]')) return 'open';
  // turning the adventures row is browsing, not choosing: the quiet hover tick, not the harp run (owner, Dec 16 2026)
  if (is('[data-carousel-prev], [data-carousel-next]')) return 'hover';
  if (is('[data-menu-back], [data-menu-exit], [data-construction-back], [data-made-close], [data-package-error-close], [data-prompt-close], [data-code-close]')) return 'back';
  return 'select';
}

/** The controls that tick on hover and sound when chosen. */
export const UI_CONTROL = 'button, a[href], [role="button"], [role="tab"], [data-card-cover]';
