import { describe, expect, it } from 'vitest';
import { menuWaits } from './dialogueHold';

describe('menuWaits', () => {
  it('holds the menu while its own speaker\'s line is on screen', () => {
    expect(menuWaits([{ portrait: { image: 'portraits/tito.png', name: 'The old man' }, speaker: 'The old man' }])).toBe(true);
  });
  it('holds it under another speaker\'s line too (no two portraits at once)', () => {
    expect(menuWaits([{ speaker: 'Dunleavy', portrait: { image: 'portraits/dunleavy.png' } }])).toBe(true);
  });
  it('holds it under the hero\'s own line or the narrator\'s', () => {
    expect(menuWaits([{ speaker: null, portrait: null }])).toBe(true);
  });
  it('shows it with nothing on screen, or only a blank line', () => {
    expect(menuWaits([])).toBe(false);
    expect(menuWaits([{ text: '  ' }])).toBe(false);
  });
});
