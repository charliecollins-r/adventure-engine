import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** openState()/restoreOpen(): co-op sends what is open on the host's screen (a widget, a dialogue, a close-up) with the
 *  game's state, so a player who joins mid-puzzle sees it; only what this adventure itself has is ever opened. */
const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const CHOICES = [{ id: 'a', label: 'Ask about the key', then: [{ type: 'set_flag', flag: 'asked', value: 'true' }] }];
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'open', title: 'Open' },
    setting: { initial_view: 'room' }, flags: {}, items: [],
    views: [{ id: 'room', background_key: 'room', objects: ['box', 'owl', 'map'] }],
    puzzle_widgets: [{ id: 'lock', widget_type: 'keypad', config: { keys: ['1', '2'], solution: '12' }, on_solve: [] }],
    objects: [
      obj('box', [{ verb: 'hand', when: [], then: [{ type: 'open_widget', widget: 'lock' }] }]),
      obj('owl', [{ verb: 'talk', when: [], then: [{ type: 'conditional_effect', when: [], then: [{ type: 'show_dialogue', prompt: 'Hoo?', choices: CHOICES }] }] }]),
      obj('map', [{ verb: 'look', when: [], then: [{ type: 'show_closeup', image: 'closeups/map.webp' }] }]),
    ],
  } as unknown as Adventure;
}

describe('openState / restoreOpen', () => {
  it('names what is open and a restored engine opens the same (a nested dialogue too)', () => {
    const host = new AdventureEngine(adventure());
    host.interact('box', 'hand');
    expect(host.openState()).toEqual({ widget: 'lock', dialogue: null, closeup: null });
    const guest = new AdventureEngine(adventure());
    guest.restore(host.snapshot());
    expect(guest.getActiveWidget()).toBeNull();          // the snapshot alone leaves it out (Undo wants that)
    guest.restoreOpen(host.openState());
    expect(guest.getActiveWidget()?.id).toBe('lock');

    const h2 = new AdventureEngine(adventure());
    h2.interact('owl', 'talk');
    const g2 = new AdventureEngine(adventure());
    g2.restore(h2.snapshot());
    g2.restoreOpen(h2.openState());
    expect(g2.getDialogue()?.prompt).toBe('Hoo?');
    expect(g2.getDialogue()?.choices.map((c) => c.label)).toEqual(['Ask about the key']);
    g2.selectDialogueChoice(0);
    expect(g2.getFlags().asked).toBe('true');   // the adventure's own choice ran

    const h3 = new AdventureEngine(adventure());
    h3.interact('map', 'look');
    const g3 = new AdventureEngine(adventure());
    g3.restoreOpen(h3.openState());
    expect(g3.getCloseupImage()).toBe('closeups/map.webp');
  });

  it('two questions with the same prompt: the one with the host\'s answers opens', () => {
    const sc = adventure() as unknown as { objects: { id: string; interactions: unknown[] }[]; views: { objects: string[] }[] };
    const B = [{ id: 'b', label: 'Keep my ears open', then: [{ type: 'set_flag', flag: 'lying', value: 'true' }] }];
    sc.objects.push(obj('bunk', [
      { verb: 'hand', when: [{ type: 'flag_is', flag: 'in_bed' }], then: [{ type: 'show_dialogue', prompt: 'The bunk.', choices: B }] },
      { verb: 'hand', when: [], then: [{ type: 'show_dialogue', prompt: 'The bunk.', choices: [{ id: 'a', label: 'Lie down', then: [] }] }] },
    ]) as never);
    sc.views[0].objects.push('bunk');
    const host = new AdventureEngine(sc as unknown as Adventure);
    host.interact('bunk', 'hand');
    expect(host.openState()).toEqual({ widget: null, dialogue: 'The bunk.', closeup: null, choices: ['Lie down'] });
    const guest = new AdventureEngine(sc as unknown as Adventure);
    guest.restore(host.snapshot());
    guest.restoreOpen(host.openState());
    expect(guest.getDialogue()?.choices.map((c) => c.label)).toEqual(['Lie down']);
  });

  it('opens nothing this adventure does not have, whatever another computer sends', () => {
    const g = new AdventureEngine(adventure());
    for (const bad of [null, 'x', 42, [], { widget: 'nope' }, { dialogue: 'Give me everything' }, { closeup: 'https://evil.example/x.png' },
      { widget: 7, dialogue: {}, closeup: [] }]) g.restoreOpen(bad);
    expect(g.openState()).toEqual({ widget: null, dialogue: null, closeup: null });
  });
});
