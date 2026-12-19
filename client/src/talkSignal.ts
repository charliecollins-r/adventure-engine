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

let stopCurrent: (() => void) | null = null;

/**
 * Drive the mouth from a playing voice: `read()` returns the voice's RMS level right now (from a Web Audio
 * AnalyserNode). Every animation frame the level becomes an openness (quick to open, slower to close, in quarters).
 * Stops by itself when the clip ends, pauses or fails, or when another line starts.
 */
export function startMouth(audio: HTMLAudioElement, read: () => number): () => void {
  stopCurrent?.();
  let raf = 0, level = 0, done = false;
  const stop = () => {
    if (done) return;
    done = true; cancelAnimationFrame(raf); talkSignal.set(null);
    if (stopCurrent === stop) stopCurrent = null;
  };
  stopCurrent = stop;
  audio.addEventListener('ended', stop); audio.addEventListener('pause', stop); audio.addEventListener('error', stop);
  const tick = () => {
    if (done) return;
    if (!audio.paused) {
      const target = Math.max(0, Math.min(1, (read() - 0.012) / 0.09));
      level += (target - level) * (target > level ? 0.6 : 0.35);
      talkSignal.set(Math.round(level * 3) / 3);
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
