/**
 * What the Play an adventure page (the lobby) shows, handed to ScenarioLoader by App.tsx (docs/STEAM.md → Part 3).
 * Every player goes through the lobby: alone it is the adventure grid with Play on each card; once a friend is seated
 * the host chooses and begins for everyone, and guests suggest and wait. Absent, the page behaves as role 'solo' with
 * no invite (the empty seats say "Desktop app").
 */
import type { ChatLine } from '../coop/chat';
import type { LobbyMode } from '../coop/lobby';
export interface LobbySeat { slot: number; name: string; you: boolean; host: boolean }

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
  /** guests' suggestions */
  suggestions: { slot: number; scenario: string }[];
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
