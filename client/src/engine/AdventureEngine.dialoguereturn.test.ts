import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** show_dialogue.return: a conversation comes back after each answer's words, with a way out, until an answer ends it. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const talk = (extra: object = {}) => ({ type: 'show_dialogue', prompt: 'Teo leans on the pump.', return: true, ...extra, choices: [
  { label: 'What do I need to know?', then: [{ type: 'message', text: 'Mind your hose.' }] },
  { label: 'Tell me about the reef.', when: [{ type: 'flag_not', flag: 'asked_reef' }], then: [{ type: 'set_flag', flag: 'asked_reef' }, { type: 'message', text: 'Sharp.' }] },
  { label: "I'm going down.", ends: true, then: [{ type: 'message', text: 'Off you go.' }] },
  { label: 'Down the ladder.', then: [{ type: 'set_view', view: 'deck' }] },
] });
const make = (d: object = talk(), setting: object = {}) => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'dr', title: 'DR' }, setting: { initial_view: 'boat', ...setting },
  flags: {}, items: [],
  views: [{ id: 'boat', name: 'Boat', background_key: 'boat', objects: ['teo', 'wall'] }, { id: 'deck', name: 'Deck', background_key: 'deck', objects: [] }],
  objects: [obj('teo', [{ verb: 'talk', when: [], then: [d] }]), obj('wall', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'Wet.' }] }])],
} as unknown as Adventure);

describe('returning conversations', () => {
  it('offers a way out and brings the menu back after an answer, with one-shot choices gone', () => {
    const e = make();
    e.interact('teo', 'talk');
    expect(e.getDialogue()?.leave).toBe('Goodbye.');
    e.selectDialogueChoice(1);                       // the reef: a one-shot question
    expect(e.getDialogue()).toBeNull();
    expect(e.hasDialogueReturn()).toBe(true);
    expect(e.reopenDialogue()).toBe(true);
    expect(e.getDialogue()?.choices.map((c) => c.label)).toEqual(['What do I need to know?', "I'm going down.", 'Down the ladder.']);
  });

  it('closes on the way out, an ending answer, or a room change', () => {
    const e = make();
    e.interact('teo', 'talk');
    expect(e.selectDialogueChoice(e.getDialogue()!.choices.length)).toEqual([]);   // Goodbye.
    expect(e.getDialogue()).toBeNull();
    expect(e.hasDialogueReturn()).toBe(false);
    e.interact('teo', 'talk');
    e.selectDialogueChoice(2);                       // "I'm going down." ends it
    expect(e.hasDialogueReturn()).toBe(false);
    e.interact('teo', 'talk');
    e.selectDialogueChoice(3);                       // leaves the room
    expect(e.getCurrentView().id).toBe('deck');
    expect(e.hasDialogueReturn()).toBe(false);
  });

  it('a new action drops a conversation waiting to come back', () => {
    const e = make();
    e.interact('teo', 'talk');
    e.selectDialogueChoice(0);
    e.interact('wall', 'look');
    expect(e.hasDialogueReturn()).toBe(false);
    expect(e.reopenDialogue()).toBe(false);
  });

  it('an answer that arrives before the menu came back brings it back and answers it', () => {
    const e = make();
    e.interact('teo', 'talk');
    e.selectDialogueChoice(0);
    e.selectDialogueChoice(1);                       // the reef, straight away
    expect(e.getFlags().asked_reef).toBe('true');
  });

  it('a one-off question (no return) has no way out and never comes back; labels come from the dialogue or the setting', () => {
    const e = make({ ...talk(), return: undefined });
    e.interact('teo', 'talk');
    expect(e.getDialogue()?.leave).toBeUndefined();
    e.selectDialogueChoice(0);
    expect(e.hasDialogueReturn()).toBe(false);
    const f = make(talk(), { dialogue_leave_label: 'Never mind.' });
    f.interact('teo', 'talk');
    expect(f.getDialogue()?.leave).toBe('Never mind.');
    const g = make(talk({ leave_label: 'See you up top.' }), { dialogue_leave_label: 'Never mind.' });
    g.interact('teo', 'talk');
    expect(g.getDialogue()?.leave).toBe('See you up top.');
  });

  it("an author's own leave choice is the way out: no generic one, Esc picks it, it never comes back", () => {
    const own = talk(); (own.choices as unknown[]).push({ label: 'Goodbye for now.', leave: true, then: [{ type: 'message', text: 'Bye, love.' }] });
    const e = make(own);
    e.interact('teo', 'talk');
    const d = e.getDialogue()!;
    expect(d.leave).toBeUndefined();
    expect(d.choices[d.escape!].label).toBe('Goodbye for now.');
    e.selectDialogueChoice(d.escape!);
    expect(e.hasDialogueReturn()).toBe(false);
  });
  it("a one-time menu's own leave choice is what Esc picks; a menu without one has no Esc", () => {
    const menu = { type: 'show_dialogue', prompt: 'Morning, D-14!', choices: [
      { label: 'Any news?', then: [{ type: 'message', text: 'Kroll wrote up D-9.' }] },
      { label: 'See you, Shoes.', leave: true, then: [{ type: 'message', text: 'Keep your head up.' }] }] };
    const e = make(menu);
    e.interact('teo', 'talk');
    const d = e.getDialogue()!;
    expect(d.leave).toBeUndefined();
    expect(d.choices[d.escape!].label).toBe('See you, Shoes.');
    const plain = make({ ...menu, choices: [menu.choices[0]] });
    plain.interact('teo', 'talk');
    expect(plain.getDialogue()?.escape).toBeUndefined();
  });
  it('marks the choices already asked, kept in a snapshot, never the way out, and not with dialogue_mark_asked false', () => {
    const e = make();
    e.interact('teo', 'talk');
    expect(e.getDialogue()?.asked).toBeUndefined();   // nothing asked yet
    e.selectDialogueChoice(0);
    expect(e.reopenDialogue()).toBe(true);
    expect(e.getDialogue()?.asked).toEqual([true, false, false, false]);
    const snap = e.snapshot();
    const fresh = make();
    fresh.restore(snap);
    fresh.interact('teo', 'talk');
    expect(fresh.getDialogue()?.asked?.[0]).toBe(true);
    const off = make(talk(), { dialogue_mark_asked: false });
    off.interact('teo', 'talk');
    off.selectDialogueChoice(0);
    off.reopenDialogue();
    expect(off.getDialogue()?.asked).toBeUndefined();
  });
});
