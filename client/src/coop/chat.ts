/**
 * The lobby's text chat (coop/lobby.ts carries it): what a chat line is, how its text is cleaned, and the per-player
 * rate limit. The host is the authority: a guest sends its text (`lchat`), the host stamps the sender's slot from the
 * transport id, cleans and caps the text, rate-limits each player, and relays the line to everyone (`lchatmsg`).
 *
 * Text is only ever shown as plain React text (never innerHTML, never markdown, links not clickable).
 */

/** The longest chat line, in characters (code points). */
export const MAX_CHAT_CHARS = 200;
/** A chat message on the wire may carry at most this much text before cleaning (anything longer is refused outright). */
export const MAX_CHAT_RAW = 1000;
/** How many lines a lobby keeps (in memory only). */
export const CHAT_KEEP = 50;
/** Each player may send this many lines per CHAT_WINDOW_MS; the excess is dropped. */
export const CHAT_BURST = 5;
export const CHAT_WINDOW_MS = 10_000;

/** One line of chat as every player sees it. `id` and `rx` are this computer's (a counter and the time it arrived). */
export interface ChatLine { id: number; slot: number; name: string; text: string; at: number; rx: number }

/**
 * Chat text made safe to show: tabs and line breaks become spaces, control, bidi-override and zero-width characters
 * are removed (the same class as protocol.ts cleanName), runs of spaces fold, the ends are trimmed and the length is
 * capped by code points (never splitting a surrogate pair). Empty means nothing to say.
 */
export function cleanChat(s: string): string {
  if (typeof s !== 'string') return '';
  const t = s.slice(0, MAX_CHAT_RAW)
    .replace(/[\t\n\r\u2028\u2029]+/g, ' ')
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u001f\u007f-\u009f\u061c\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g, '')
    .replace(/ {2,}/g, ' ')
    .trim();
  return Array.from(t).slice(0, MAX_CHAT_CHARS).join('').trim();
}

/** A sliding-window limit per key (a transport id): CHAT_BURST lines per CHAT_WINDOW_MS. */
export class ChatLimiter {
  private sent = new Map<string, number[]>();
  constructor(private burst = CHAT_BURST, private windowMs = CHAT_WINDOW_MS) {}
  /** Whether `key` may send a line now (and, if so, counts it). */
  take(key: string, now = Date.now()): boolean {
    const recent = (this.sent.get(key) ?? []).filter((t) => now - t < this.windowMs);
    if (recent.length >= this.burst) { this.sent.set(key, recent); return false; }
    recent.push(now);
    this.sent.set(key, recent);
    return true;
  }
  forget(key: string) { this.sent.delete(key); }
}
