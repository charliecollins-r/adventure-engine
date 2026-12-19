/**
 * What the Play an adventure page (the lobby) shows, handed to AdventureLoader by App.tsx (docs/STEAM.md → Part 3).
 * Every player goes through the lobby: alone it is the adventure grid with Play on each card; once a friend is seated
 * the host chooses and begins for everyone, and guests suggest and wait. Absent, the page behaves as role 'solo' with
 * no invite (the empty seats say "Desktop app").
 */
import type { ChatLine } from '../coop/chat';
import type { HaveState, HaveWhy, LobbyMode } from '../coop/lobby';
/** Where a guest is with the host's pick (null: no word yet). */
export interface SeatHave { state: HaveState; progress?: number; why?: HaveWhy }
export interface LobbySeat { slot: number; name: string; you: boolean; host: boolean; have?: SeatHave | null }

export interface LobbyView {
  role: 'solo' | 'host' | 'guest';
  /** filled seats, in slot order (solo: just you) */
  seats: LobbySeat[];
  /** how many empty seats show "invited, waiting" (host only) */
  invited: number;
  /** the invited seat: 'choosing' while Steam's invite window is open (spins), 'waiting' after (still, with ✕) */
  inviting?: 'choosing' | 'waiting' | null;
  /** ✕ on a waiting seat: stop waiting */
  onCancelInvite?(): void;
  /** Steam is available here (the desktop app) */
  canInvite: boolean;
  /** guest: the host's name */
  hostName?: string;
  /** the host's chosen adventure id (host and guests see it) */
  pick: string | null;
  /** the pick's title as the host sent it (a guest may not have the adventure yet) */
  pickTitle?: string;
  /** every guest has the pick, at the host's version (Begin waits for it) */
  pickReady?: boolean;
  /** guest: this computer with the host's pick (getting it, ready, or why not) */
  myHave?: (SeatHave & { adventure: string; detail?: string }) | null;
  /** guests' suggestions */
  suggestions: { slot: number; adventure: string }[];
  /** guest: what I suggested */
  mySuggestion?: string | null;
  /** a game is being played right now (a guest who left it: Rejoin) */
  gameOn: boolean;
  /** a guest's computer is loading the adventure the host began (a moment; the game opens on its own) */
  starting?: boolean;
  /** a line shown as a toast over the lobby (e.g. "Sam doesn't have this adventure") */
  status?: { text: string; tone: 'info' | 'error' } | null;
  onInvite(): void;
  onChoose(id: string): void;
  onSuggest(id: string): void;
  onBegin(): void;
  onLeave(): void;
  onRejoin(): void;
  /** how the group will play (the host chooses: one driver, or everyone drives); absent: the default, one driver */
  mode?: LobbyMode;
  /** host: choose the mode */
  onMode?(mode: LobbyMode): void;
  /** the lobby's chat, oldest first (shown with friends in) */
  chat?: readonly ChatLine[];
  /** say something in the chat; false when it wasn't sent (empty, or too many lines too fast) */
  onChat?(text: string): boolean;
}

/** More than one person in the lobby (or a guest in someone's): the host chooses and begins for everyone. */
export function lobbyTogether(l?: LobbyView | null): boolean {
  return !!l && (l.role === 'guest' || (l.role === 'host' && l.seats.length > 1));
}

/** Why a player can't play the host's pick, in a few words after their name ("Bo …"), or for "You …". */
export function haveWhyWords(why: HaveWhy | undefined, you = false): string {
  switch (why) {
    case 'no-steam': return you ? 'need Steam running to get Workshop adventures' : 'needs Steam running to get it';
    case 'missing': return you ? "don't have it" : "doesn't have it";
    case 'different': return you ? 'have a different version' : 'has a different version';
    case 'newer-here': return you ? 'have a newer version (the host’s Steam will update theirs)' : 'has a newer version (your Steam will update yours)';
    case 'refused': return you ? 'have a copy that can’t be played' : 'has a copy that can’t be played';
    case 'not-found': return you ? "couldn't get it from Steam" : "couldn't get it from Steam";
    case 'too-many': return you ? 'have fetched too many Workshop adventures this session (restart the app)' : 'has fetched too many Workshop adventures this session';
    default: return you ? "couldn't get it" : "couldn't get it";
  }
}

/** A seat's short status under the name: Ready, Getting 42%, Can't play it. */
export function seatHaveWords(h: SeatHave | null | undefined): string | null {
  if (h === undefined) return null;
  if (h === null) return 'Checking…';
  if (h.state === 'ready') return 'Ready';
  if (h.state === 'getting') return typeof h.progress === 'number' ? `Getting ${Math.floor(h.progress * 100)}%` : 'Getting it…';
  return 'Can’t play it';
}
