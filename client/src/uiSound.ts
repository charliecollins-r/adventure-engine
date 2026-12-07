/**
 * The menu's UI sounds: a soft tick when a control is hovered or keyboard-focused, and a sound when one is chosen
 * (a harp pluck to select, a whoosh and arpeggio when a door opens, two falling notes to go back, a harp run on the
 * splash's first click). The files are made by code (tools/make-menu-sfx.py → public/menu/sfx/) and mastered like
 * the game's effects, so they play at the effect gain (0.5).
 *
 * - Nothing plays before the first click or key (browsers would refuse it anyway, and a menu shouldn't start talking).
 * - Hover ticks are rate-limited, so sweeping the mouse across the cards doesn't machine-gun.
 * - They pass the audio gate the way the title music does (data-menu-audio, audioBus.ts): a game that just closed
 *   has shut the gate, and the menu still answers.
 * - Only the menu calls these, and the password screen (PasswordScreen.tsx), which a game opens from its ☰ menu. `setUiSoundMuted` silences them (nothing in the app mutes the menu yet).
 */
export type UiSound = 'hover' | 'select' | 'open' | 'back' | 'begin';

const NAMES: UiSound[] = ['hover', 'select', 'open', 'back', 'begin'];
/** The game's effect gain (tools/advkit/audio.py GAIN): the files are mastered for it. */
const VOLUME = 0.5;
/** Per-sound trims on VOLUME (owner, Dec 5 2026: the splash's harp run and the select pluck were "loud and jarring",
 *  so both play at a third). */
const TRIM: Partial<Record<UiSound, number>> = { begin: 1 / 3, select: 1 / 3 };
const volumeOf = (name: UiSound) => VOLUME * (TRIM[name] ?? 1);
/** Copies of each sound, so a quick second hover or click doesn't cut the first one off. */
const POOL = 3;
/** The least time between two hover ticks, in ms. */
export const HOVER_GAP_MS = 90;

const pools = new Map<UiSound, HTMLAudioElement[]>();
const next = new Map<UiSound, number>();
const lastPlayed = new Map<UiSound, number>();
let muted = false;
let gestured = false;
let listening = false;
let lastHover = -Infinity;

const url = (name: UiSound) => `/menu/sfx/${name}.mp3`;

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
  for (const name of NAMES) {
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

/** Play one UI sound now (after the first gesture, unless muted). */
export function playUiSound(name: UiSound): void {
  if (muted || !hasGesture()) return;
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
  try {
    a.currentTime = 0;
    a.volume = volumeOf(name);
    void a.play()?.catch(() => {});
  } catch { /* no audio here */ }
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
  if (is('[data-menu-back], [data-menu-exit], [data-construction-back], [data-made-close], [data-package-error-close], [data-prompt-close], [data-code-close]')) return 'back';
  return 'select';
}

/** The controls that tick on hover and sound when chosen. */
export const UI_CONTROL = 'button, a[href], [role="button"], [role="tab"], [data-card-cover]';
