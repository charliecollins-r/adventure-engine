import { describe, expect, it } from 'vitest';
import { itemTipFor, tapWords } from './itemTip';

describe('item tip on a touch screen', () => {
  it('reads click words as tap words', () => {
    expect(tapWords('Click an item, then click something. Right-click it to look. Double-click a door.'))
      .toBe('Tap an item, then tap something. Press and hold it to look. Double-tap a door.');
    expect(tapWords('clicking, clicked, clicks')).toBe('tapping, tapped, taps');
  });
  it("shows a voiced tip's own touch words and voice on touch, its words and voice elsewhere", () => {
    const setting = { item_tip: { text: 'click an item', voice: 'a.mp3', touch_text: 'tap an item', touch_voice: 'b.mp3' } };
    expect(itemTipFor(setting, true)).toEqual({ text: 'tap an item', voice: 'b.mp3' });
    expect(itemTipFor(setting, false)).toEqual({ text: 'click an item', voice: 'a.mp3' });
  });
  it('keeps a voiced tip with no touch words as recorded, and swaps an unvoiced one', () => {
    expect(itemTipFor({ item_tip: { text: 'click an item', voice: 'a.mp3' } }, true)).toEqual({ text: 'click an item', voice: 'a.mp3' });
    expect(itemTipFor({ item_tip: 'Click an item.' }, true)).toEqual({ text: 'Tap an item.' });
    expect(itemTipFor({}, true).text).toMatch(/^Tap an item/);
    expect(itemTipFor({}, false).text).toMatch(/^Click an item/);
  });
});
