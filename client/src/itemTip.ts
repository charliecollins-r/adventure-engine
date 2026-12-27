/**
 * setting.item_tip's words and voice for this screen (AdventurePlayer). On a touch screen there is no mouse to click
 * with (Follow the Water's first-room panel, round 3: "click an item … Click it on me" read on a phone): the tip's own
 * `touch_text` (with its `touch_voice`) is shown, or, for a tip without one, its "click" words read as "tap" when
 * nothing is said aloud (a voiced tip keeps its words, so the caption never disagrees with the voice).
 */
import type { Setting as AdventureSetting } from './engine/types';

/** "Click an item" → "Tap an item", "right-click it" → "press and hold it", "double-click" → "double-tap". */
export function tapWords(text: string): string {
  return text
    .replace(/\bright-click(ing|ed|s)?\b/gi, (m) => (/^R/.test(m) ? 'Press and hold' : 'press and hold'))
    .replace(/\bdouble-click/gi, (m) => (m[0] === 'D' ? 'Double-tap' : 'double-tap'))
    .replace(/\bclick(ing|ed|s)?\b/gi, (m, end: string | undefined) => {
      const tap = `tap${end === 'ing' ? 'ping' : end === 'ed' ? 'ped' : end ?? ''}`;
      return m[0] === 'C' ? tap[0].toUpperCase() + tap.slice(1) : tap;
    });
}

export function itemTipFor(setting: Pick<AdventureSetting, 'item_tip' | 'simple_verbs'>, touch: boolean): { text: string; voice?: string } {
  const tip = setting.item_tip;
  const own = typeof tip === 'string' ? { text: tip } : typeof tip === 'object' && tip ? tip : null;
  if (own) {
    if (touch && own.touch_text) return { text: own.touch_text, ...(own.touch_voice ? { voice: own.touch_voice } : {}) };
    const voice = 'voice' in own ? own.voice : undefined;
    return touch && !voice ? { text: tapWords(own.text) } : { text: own.text, ...(voice ? { voice } : {}) };
  }
  const text = setting.simple_verbs
    ? 'Click an item, then click something in the room to use it. Click another item to put them together.'
    : 'Click an item to use it on something, or on another item to combine. Right-click it to look.';
  return { text: touch ? tapWords(text) : text };
}
