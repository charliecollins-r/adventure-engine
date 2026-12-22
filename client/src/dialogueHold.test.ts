import { describe, expect, it } from 'vitest';
import { menuWaits } from './dialogueHold';

const tito = { image: 'portraits/tito.png', name: 'Don Tito' };

describe('menuWaits', () => {
  it('holds the menu while its own speaker\'s line is on screen (by picture)', () => {
    expect(menuWaits(tito, [{ portrait: { image: 'portraits/tito.png', name: 'The old man' }, speaker: 'The old man' }])).toBe(true);
  });
  it('holds it by name too', () => {
    expect(menuWaits(tito, [{ speaker: 'don tito' }])).toBe(true);
  });
  it('shows it under the hero\'s own line or another speaker\'s', () => {
    expect(menuWaits(tito, [{ speaker: null, portrait: null }])).toBe(false);
    expect(menuWaits(tito, [{ speaker: 'Boatman', portrait: { image: 'portraits/boatman.png' } }])).toBe(false);
  });
  it('shows it with nothing on screen, or for a menu with no portrait', () => {
    expect(menuWaits(tito, [])).toBe(false);
    expect(menuWaits(null, [{ speaker: 'Don Tito' }])).toBe(false);
  });
});
