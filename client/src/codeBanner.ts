/**
 * The reached-code banner (setting.passwords): when it may show, and when it goes away.
 *
 * It shows only at rest (AdventurePlayer waits for engine.isAtRest() about a second), never over a conversation, a
 * puzzle widget (the keypad), a close-up or the end card. Once up, it goes at the first of: the player's next action
 * (any click or key), a new line said that isn't part of the moment that earned it (a line already on screen as it
 * appeared is that moment's), something opening over the picture, or `CODE_BANNER_MS` on screen. The panel saw it
 * linger across three or four actions while unrelated lines played (Blackmarsh) and sit over the keypad (Tilly).
 */

/** How long the banner stays up at rest, untouched (ms). The code is also pinned in the journal and ☰ → Codes. */
export const CODE_BANNER_MS = 6000;

/** What is open over the picture: the banner never shows over (and goes away under) any of it. */
export interface CodeBannerCover {
  dialogue: boolean;
  widget: boolean;
  closeup: boolean;
  gameOver: boolean;
  /** A staged moment (staged.ts: a pose, a locked moment such as a death's catch or the pipe chase's climb): the
   *  banner waits it out (Blackmarsh's round 25 saw it over the chase and over deaths). */
  staged?: boolean;
}

/** May the banner show now (nothing open over the picture)? */
export function codeBannerMayShow(c: CodeBannerCover): boolean {
  return !c.dialogue && !c.widget && !c.closeup && !c.gameOver && !c.staged;
}

/** What the banner saw as it appeared. `lines`: the lines on screen then (the moment that earned it). */
export interface CodeBannerWatch {
  shownAt: number;
  lines: string[];
}

/** Now: the time, the lines on screen, whether the player has acted since it appeared, what is open. */
export interface CodeBannerNow extends CodeBannerCover {
  now: number;
  lines: string[];
  acted: boolean;
}

export type CodeBannerClose = 'action' | 'line' | 'covered' | 'timeout';

/** Should the banner go now, and why (null: it stays)? */
export function codeBannerClose(w: CodeBannerWatch, n: CodeBannerNow, holdMs = CODE_BANNER_MS): CodeBannerClose | null {
  if (n.acted) return 'action';
  if (!codeBannerMayShow(n)) return 'covered';
  if (n.lines.some((l) => !w.lines.includes(l))) return 'line';
  if (n.now - w.shownAt >= holdMs) return 'timeout';
  return null;
}
