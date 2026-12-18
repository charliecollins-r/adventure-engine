import { describe, expect, it } from 'vitest';
import { CHOOSING_MAX_MS, inviteStep, RETURN_GRACE_MS, WAITING_MS, type InviteSeat } from './inviteSeat';

const open = (now = 1000, seated = 1) => inviteStep(null, { t: 'opened', now, seated })!;

describe('the invited seat', () => {
  it('spins while Steam\'s invite window is open', () => {
    expect(open()).toEqual({ phase: 'choosing', since: 1000, seatedAt: 1 });
  });

  it('stops spinning once the player is back in the game (the window was closed, invited or not)', () => {
    const s = inviteStep(open(), { t: 'input', now: 1000 + RETURN_GRACE_MS });
    expect(s?.phase).toBe('waiting');
  });

  it('ignores the click that opened the window', () => {
    expect(inviteStep(open(), { t: 'input', now: 1000 + RETURN_GRACE_MS - 1 })?.phase).toBe('choosing');
  });

  it('never spins longer than a minute, even with no input at all', () => {
    let s: InviteSeat | null = open();
    s = inviteStep(s, { t: 'tick', now: 1000 + CHOOSING_MAX_MS - 1 });
    expect(s?.phase).toBe('choosing');
    s = inviteStep(s, { t: 'tick', now: 1000 + CHOOSING_MAX_MS });
    expect(s?.phase).toBe('waiting');
  });

  it('a waiting seat clears itself after three minutes', () => {
    let s = inviteStep(open(), { t: 'input', now: 5000 });
    s = inviteStep(s, { t: 'tick', now: 5000 + WAITING_MS - 1 });
    expect(s).not.toBeNull();
    expect(inviteStep(s, { t: 'tick', now: 5000 + WAITING_MS })).toBeNull();
  });

  it('clears when the friend sits down, not when someone leaves', () => {
    const s = open(1000, 2);
    expect(inviteStep(s, { t: 'seated', n: 2 })).toBe(s);
    expect(inviteStep(s, { t: 'seated', n: 1 })).toBe(s);
    expect(inviteStep(s, { t: 'seated', n: 3 })).toBeNull();
  });

  it('clears on ✕ and when Steam would not open the window', () => {
    expect(inviteStep(open(), { t: 'cancel' })).toBeNull();
    expect(inviteStep(open(), { t: 'failed' })).toBeNull();
  });

  it('a second Invite starts the window again', () => {
    const s = inviteStep(open(), { t: 'input', now: 9000 });
    expect(inviteStep(s, { t: 'opened', now: 20000, seated: 1 })).toEqual({ phase: 'choosing', since: 20000, seatedAt: 1 });
  });

  it('nothing happens to no seat', () => {
    for (const e of [{ t: 'input', now: 1 }, { t: 'tick', now: 1 }, { t: 'seated', n: 4 }] as const) expect(inviteStep(null, e)).toBeNull();
  });
});
