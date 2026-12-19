/**
 * How co-op messages travel. A session only needs to send text to a peer and hear text back:
 *  - LoopbackTransport: browser tabs on one machine (BroadcastChannel). For building and testing co-op without Steam.
 *  - SteamTransport: Steam peer-to-peer messages through the desktop app's bridge (window.adventureSteam, preload.cjs).
 * Peers are named by an opaque id (a tab's random id, or a Steam id as a decimal string).
 */

export interface Transport {
  readonly selfId: string;
  /** Text to one peer. `reliable` false for cursors (may be dropped; never queued behind other messages). */
  send(to: string, data: string, reliable: boolean): void;
  /** Every message for this player: (who sent it, the text). Returns a function that stops listening. */
  onMessage(cb: (from: string, data: string) => void): () => void;
  close(): void;
}

/** Tabs of one browser: each tab a player. `room` keeps separate games apart. */
export class LoopbackTransport implements Transport {
  readonly selfId: string;
  private ch: BroadcastChannel;
  private listeners = new Set<(from: string, data: string) => void>();
  /** Simulated network: delay and jitter in ms, and the share of unreliable messages dropped (tests). */
  constructor(room: string, opts: { selfId?: string; delayMs?: number; jitterMs?: number; dropUnreliable?: number } = {}) {
    this.selfId = opts.selfId ?? `tab-${Math.random().toString(36).slice(2, 10)}`;
    this.ch = new BroadcastChannel(`adventure-coop:${room}`);
    const { delayMs = 0, jitterMs = 0, dropUnreliable = 0 } = opts;
    let lastDue = 0;
    this.ch.onmessage = (ev: MessageEvent) => {
      const m = ev.data as { from?: unknown; to?: unknown; data?: unknown; reliable?: unknown };
      if (typeof m?.from !== 'string' || typeof m.data !== 'string' || m.to !== this.selfId) return;
      if (!m.reliable && dropUnreliable > 0 && Math.random() < dropUnreliable) return;
      const deliver = () => { for (const l of this.listeners) l(m.from as string, m.data as string); };
      if (!delayMs && !jitterMs) { deliver(); return; }
      // reliable messages keep their order, as a real reliable channel does
      let due = Date.now() + delayMs + Math.random() * jitterMs;
      if (m.reliable) { due = Math.max(due, lastDue); lastDue = due; }
      setTimeout(deliver, Math.max(0, due - Date.now()));
    };
  }
  send(to: string, data: string, reliable: boolean): void {
    this.ch.postMessage({ from: this.selfId, to, data, reliable });
  }
  onMessage(cb: (from: string, data: string) => void): () => void {
    this.listeners.add(cb);
    return () => this.listeners.delete(cb);
  }
  close(): void { this.listeners.clear(); this.ch.close(); }
}

/** The desktop app's Steam bridge (desktop/preload.cjs). Absent in a browser. */
export interface SteamBridge {
  available(): Promise<{ ok: boolean; name?: string; id?: string; reason?: string }>;
  /** A friends-only lobby for four; with no adventure yet (the pre-game lobby), or naming one. */
  hostLobby(info?: { adventure?: string; hash?: string }): Promise<{ ok: boolean; lobby?: string; reason?: string }>;
  /** Host only: the adventure the lobby is playing (null: none), so a late joiner knows. */
  setLobbyAdventure(info: { adventure: string; hash: string } | null): Promise<boolean>;
  /** Host only: the adventure chosen before Begin (null: none), in lobby data: a guest's app fetches a Workshop pick only
   * when its lobby names it (desktop/steam.cjs lobbyNames). Absent in an older app. */
  setLobbyPick?(adventure: string | null): Promise<boolean>;
  invite(): Promise<boolean>;
  joinLobby(lobby: string): Promise<{ ok: boolean; host?: string; adventure?: string; hash?: string; reason?: string }>;
  leaveLobby(): Promise<void>;
  send(to: string, data: string, reliable: boolean): void;
  onMessage(cb: (from: string, data: string) => void): () => void;
  onJoinRequest(cb: (lobby: string) => void): () => void;
  onMembers(cb: (members: string[]) => void): () => void;
}

export function steamBridge(): SteamBridge | null {
  return (globalThis as unknown as { adventureSteam?: SteamBridge }).adventureSteam ?? null;
}

/**
 * Steam peer-to-peer through the bridge. The bridge (main process) decides who may talk to whom; this only passes
 * text on. close() stops every listener it added and leaves the Steam lobby, once; after it, sends go nowhere and
 * new listeners hear nothing. send() throws a TypeError for a bad id or an oversized message, as the bridge does
 * (the sessions catch it).
 */
export class SteamTransport implements Transport {
  readonly selfId: string;
  private offs = new Set<() => void>();
  private closed = false;
  constructor(private bridge: SteamBridge, selfId: string) { this.selfId = selfId; }
  send(to: string, data: string, reliable: boolean): void {
    if (this.closed) return;
    this.bridge.send(to, data, reliable);
  }
  onMessage(cb: (from: string, data: string) => void): () => void {
    if (this.closed) return () => {};
    const off = this.bridge.onMessage((from, data) => { if (!this.closed) cb(from, data); });
    let done = false;
    const stop = () => {
      if (done) return;
      done = true;
      this.offs.delete(stop);
      try { off(); } catch { /* the bridge is gone */ }
    };
    this.offs.add(stop);
    return stop;
  }
  close(): void {
    if (this.closed) return;
    this.closed = true;
    for (const stop of [...this.offs]) stop();
    try { void Promise.resolve(this.bridge.leaveLobby()).catch(() => {}); } catch { /* the bridge is gone */ }
  }
}
