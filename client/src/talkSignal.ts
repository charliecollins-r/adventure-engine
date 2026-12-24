/**
 * How open the player character's mouth is while his voice plays: null when he isn't speaking, else 0 (closed)
 * to 1 (wide open). AdventurePlayer sets it from the voice's loudness; CharacterSprite reads it to show his sprite
 * set's `talk` frames. A tiny store, so the mouth can move every animation frame without re-rendering the game.
 */
type Listener = () => void;
let mouth: number | null = null;
const listeners = new Set<Listener>();

export const talkSignal = {
  get: (): number | null => mouth,
  set(value: number | null) {
    if (value === mouth) return;
    mouth = value;
    listeners.forEach((l) => l());
  },
  subscribe(l: Listener) {
    listeners.add(l);
    return () => { listeners.delete(l); };
  },
};

/** Is this line said out loud? `spoken` decides; otherwise a quotation mark in the text means speech, and anything
 *  else is a thought (no mouth movement). */
export function isSpoken(text: string | undefined, spoken?: boolean): boolean {
  if (spoken !== undefined) return spoken;
  return !!text && /["“”]/.test(text);
}

/** A voiced line, as far as lip movement cares (a message effect, or any {text, voice} line). */
export interface MouthLine {
  text?: string;
  spoken?: boolean;
  speaker?: string;
  portrait?: string | { name?: string };
  style?: string;
  lip_sync?: boolean;
}

/**
 * Does the player character's mouth move while this line's voice plays? Only for his own lines:
 * - `lip_sync: true/false` on the line decides outright;
 * - radio and telepathic lines never move it;
 * - a line someone else says (a `speaker`, else a `portrait`, that isn't the hero's `name`) never moves it;
 * - otherwise `lip_sync: "always"` moves it on every line, and the default ("spoken") only on lines said out loud.
 */
export function heroMouthMoves(line: MouthLine, character?: { name?: string; lip_sync?: 'spoken' | 'always' }): boolean {
  if (typeof line.lip_sync === 'boolean') return line.lip_sync;
  if (line.style === 'radio' || line.style === 'telepathic') return false;
  const hero = character?.name?.trim().toLowerCase();
  const portrait = line.portrait;
  const who = line.speaker ?? (portrait === undefined ? undefined : typeof portrait === 'string' ? '' : portrait.name ?? '');
  if (who !== undefined && (!hero || who.trim().toLowerCase() !== hero)) return false;
  if (character?.lip_sync === 'always') return true;
  return isSpoken(line.text, line.spoken);
}

/**
 * Does his mouth move on a voice clip no line names (no message, prompt or random line carries it)? Only the
 * opening's `setting.sounds.intro_voice`, and only with `lip_sync: "always"`: the other unnamed clips are a death
 * card's or end card's `voice` and a patrol's `warn_voice`, said by a narrator or a guard, never by him in the room
 * (a lip_sync "always" hero's mouth once moved on Blackmarsh's guard warning).
 */
export function unnamedClipMoves(file: string, character?: { lip_sync?: 'spoken' | 'always' }, introVoice?: string): boolean {
  return character?.lip_sync === 'always' && !!introVoice && file === introVoice;
}

/** setting.speakers, as far as naming goes: each speaker's id, its `name`, its portrait's and its variants' portrait names. */
export type SpeakerNames = Record<string, { name?: string; portrait?: string | { name?: string }; variants?: { portrait: string | { name?: string } }[] }>;

const norm = (s: string) => s.trim().toLowerCase();

/** Every name a speaker goes by (lower case): the name itself, and when it is a `setting.speakers` id or one of the
 *  names that entry shows (its `name`, a portrait's or a variant's portrait's `name`), all of that entry's names. So
 *  Follow the Water's "tito" (shown as "The old man" until he says "Don Tito") is one person to a sprite naming any. */
export function speakerAliases(who: string, speakers?: SpeakerNames): string[] {
  const n = norm(who);
  const out = new Set([n]);
  for (const [id, def] of Object.entries(speakers ?? {})) {
    const names = [id, def?.name, typeof def?.portrait === 'object' ? def.portrait?.name : undefined,
      ...(def?.variants ?? []).map((v) => (typeof v?.portrait === 'object' ? v.portrait?.name : undefined))]
      .filter((x): x is string => typeof x === 'string' && !!x.trim()).map(norm);
    if (names.includes(n)) names.forEach((x) => out.add(x));
  }
  return [...out];
}

/**
 * Whose mouth, other than the hero's, moves while this line's voice plays: the names (lower case, every alias) of
 * the person it is said by, or null. Someone else's line (a `speaker`, else a portrait's `name`, that isn't the
 * hero's `name`) is said out loud by default, quotation marks or not; `lip_sync: false` or `spoken: false` keeps
 * it still, and radio and telepathic lines never move a mouth in the room. A line that moves the hero's mouth
 * (heroMouthMoves) moves nobody else's.
 */
export function npcMouthNames(line: MouthLine, character?: { name?: string; lip_sync?: 'spoken' | 'always' },
  speakers?: SpeakerNames): string[] | null {
  if (line.lip_sync === false || line.spoken === false) return null;
  if (line.style === 'radio' || line.style === 'telepathic') return null;
  if (heroMouthMoves(line, character)) return null;
  const portrait = line.portrait;
  const who = line.speaker ?? (portrait && typeof portrait === 'object' ? portrait.name : undefined);
  if (!who || !who.trim()) return null;
  const hero = character?.name?.trim().toLowerCase();
  if (hero && norm(who) === hero) return null;
  return speakerAliases(who, speakers);
}

/**
 * How open another person's mouth is while their voice plays: who is speaking (every name they go by, lower case)
 * and the openness, or null when no one else is. A sprite with `speaker` reads it through useSpeakerMouth.
 */
type NpcTalk = { who: Set<string>; open: number } | null;
let npc: NpcTalk = null;
const npcListeners = new Set<Listener>();
export const npcTalkSignal = {
  get: (): NpcTalk => npc,
  set(who: string[] | null, value: number | null) {
    const next: NpcTalk = who && value !== null ? { who: npc && sameNames(npc.who, who) ? npc.who : new Set(who), open: value } : null;
    if (next === npc || (next && npc && next.who === npc.who && next.open === npc.open)) return;
    npc = next;
    npcListeners.forEach((l) => l());
  },
  subscribe(l: Listener) {
    npcListeners.add(l);
    return () => { npcListeners.delete(l); };
  },
  /** The openness for a sprite naming these speakers (any of them), or null while none of them speaks. */
  openFor(names: string | string[] | undefined): number | null {
    if (!npc || names === undefined) return null;
    const list = Array.isArray(names) ? names : [names];
    return list.some((n) => typeof n === 'string' && npc!.who.has(norm(n))) ? npc.open : null;
  },
};
function sameNames(a: Set<string>, b: string[]) { return a.size === b.length && b.every((x) => a.has(x)); }

let stopCurrent: (() => void) | null = null;

/**
 * Drive the mouth from a playing voice (the hero's, or with `who` another person's): `read()` returns the voice's RMS level right now (from a Web Audio
 * AnalyserNode). Every animation frame the level becomes an openness (quick to open, slower to close, in quarters).
 * Stops by itself when the clip ends, pauses or fails, or when another line starts.
 */
export function startMouth(audio: HTMLAudioElement, read: () => number, who: string[] | null = null): () => void {
  stopCurrent?.();
  let raf = 0, level = 0, done = false;
  // who: another person's names (their sprite's mouth moves, never the hero's); null: the hero's
  const setOpen = (v: number | null) => { if (who) npcTalkSignal.set(v === null ? null : who, v); else talkSignal.set(v); };
  const stop = () => {
    if (done) return;
    done = true; cancelAnimationFrame(raf); setOpen(null);
    if (stopCurrent === stop) stopCurrent = null;
  };
  stopCurrent = stop;
  audio.addEventListener('ended', stop); audio.addEventListener('pause', stop); audio.addEventListener('error', stop);
  const tick = () => {
    if (done) return;
    if (!audio.paused) {
      const target = Math.max(0, Math.min(1, (read() - 0.012) / 0.09));
      level += (target - level) * (target > level ? 0.6 : 0.35);
      setOpen(Math.round(level * 3) / 3);
    }
    raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
  return stop;
}

/** An AnalyserNode tapped off `src` (kept alive through a silent gain to the destination) and its RMS reader. */
export function tapLevel(ctx: AudioContext, src: AudioNode): () => number {
  const an = ctx.createAnalyser(); an.fftSize = 1024;
  const mute = ctx.createGain(); mute.gain.value = 0;
  src.connect(an); an.connect(mute); mute.connect(ctx.destination);
  const buf = new Float32Array(an.fftSize);
  return () => { an.getFloatTimeDomainData(buf); let sum = 0; for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i]; return Math.sqrt(sum / buf.length); };
}

/** A timer-driven stand-in when there is no Web Audio: the mouth flaps while the clip plays. */
export function flapLevel(): () => number {
  const t0 = performance.now();
  return () => 0.06 * (0.5 + 0.5 * Math.sin((performance.now() - t0) / 70));
}
