import { describe, expect, it } from 'vitest';
import { TRAY_FOLD_START, trayFoldTurn } from './trayFold';

describe('the item tray folds through a staged moment (the Marguerite\'s round 18: it hid the finale)', () => {
  it('folds a pinned tray as the moment begins and pins it again as it ends', () => {
    const a = trayFoldTurn(TRAY_FOLD_START, { locked: true, pinned: true });
    expect(a.act).toBe('fold');
    const b = trayFoldTurn(a.next, { locked: true, pinned: false });   // folded: nothing more while it plays
    expect(b.act).toBe(null);
    const c = trayFoldTurn(b.next, { locked: false, pinned: false });
    expect(c.act).toBe('repin');
    expect(c.next).toEqual(TRAY_FOLD_START);
  });
  it('a tray folded to its tab when the moment began stays folded after it', () => {
    const a = trayFoldTurn(TRAY_FOLD_START, { locked: true, pinned: false });
    expect(a.act).toBe('fold');                                         // a peek (hover-open) closes too
    expect(trayFoldTurn(a.next, { locked: false, pinned: false }).act).toBe(null);
  });
  it('nothing happens outside a moment', () => {
    expect(trayFoldTurn(TRAY_FOLD_START, { locked: false, pinned: true }).act).toBe(null);
  });
});
