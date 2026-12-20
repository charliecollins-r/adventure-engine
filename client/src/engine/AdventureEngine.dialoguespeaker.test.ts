import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** One portrait at a time: a dialogue that opens drops its own speaker's line still on screen (Follow the Water round 11:
 *  Don Tito's name line and his question list showed his face twice). */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = (speaker: string) => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'ds', title: 'DS' }, setting: { initial_view: 'camp', speakers: { tito: { name: 'Tito', portrait: 'p.png' } } },
  flags: {}, items: [],
  views: [{ id: 'camp', name: 'Camp', background_key: 'camp', objects: ['tito'] }],
  objects: [obj('tito', [{ verb: 'talk', when: [], then: [{ type: 'sequence', beats: [
    { effects: [{ type: 'message', text: 'Tito, they call me.', speaker: 'tito' }] },
    { wait: 0.5, effects: [{ type: 'show_dialogue', prompt: 'Sit, sit.', speaker, choices: [{ label: 'Hello.', then: [] }] }] }] }] }])],
} as unknown as Adventure);

afterEach(() => { vi.useRealTimers(); });

describe("a dialogue and its speaker's last line", () => {
  it("drops the speaker's own line as the questions open", () => {
    vi.useFakeTimers();
    const e = make('tito');
    e.interact('tito', 'talk');
    expect(e.getMessages()).toContain('Tito, they call me.');
    vi.advanceTimersByTime(10000);
    expect(e.getDialogue()).not.toBeNull();
    expect(e.getMessages()).not.toContain('Tito, they call me.');
  });
  it('keeps the line when someone else asks', () => {
    vi.useFakeTimers();
    const e = make('boatman');
    e.interact('tito', 'talk');
    vi.advanceTimersByTime(10000);
    expect(e.getDialogue()).not.toBeNull();
    expect(e.getMessages()).toContain('Tito, they call me.');
  });
});
