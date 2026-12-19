import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** show_dialogue.voice (the prompt said aloud as the box opens) and random_message.voices (each line's clip), and
 *  random_message said as a message is: its speaker, and its turn in a sequence beat that waits for a voice. */
const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const NEWS = ['"Kroll wrote up D-9 for humming."', '"Dunleavy owes somebody."'];
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'vp', title: 'VP' }, setting: { initial_view: 'cell', speakers: { Shoes: { portrait: 'portraits/shoes.png' } } },
    character: { name: 'Gus', sprite_sets: {} },
    flags: { asked: 'false' }, items: [],
    views: [{ id: 'cell', background_key: 'cell', objects: ['face', 'gossip', 'tier'] }],
    objects: [
      obj('face', [{ verb: 'talk', when: [], then: [{ type: 'show_dialogue', prompt: '"Morning, D-14! What you need?"', speaker: 'Shoes',
        voice: 'audio/voice/shoes_morning.mp3', choices: [{ label: 'Nothing.', then: [{ type: 'set_flag', flag: 'asked', value: 'true' }] }] }] }]),
      obj('gossip', [{ verb: 'talk', when: [], then: [{ type: 'random_message', speaker: 'Shoes', messages: NEWS,
        voices: ['audio/voice/news_0.mp3', null] }] }]),
      // the tier-news shape after advkit.voice.chain: his spoken choice, then the news in a beat after his voice
      obj('tier', [{ verb: 'talk', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: '"Any news on the tier?"', speaker: 'Gus', voice: 'audio/voice/ch_news.mp3' }] },
        { after_voice: true, wait: 0.5, effects: [{ type: 'random_message', speaker: 'Shoes', messages: NEWS, voices: ['audio/voice/news_0.mp3', 'audio/voice/news_1.mp3'] }] },
      ] }] }]),
    ],
  } as unknown as Adventure;
}

describe('show_dialogue.voice', () => {
  it('plays the prompt as the box opens and drops it when a choice is taken', () => {
    const e = new AdventureEngine(adventure());
    e.interact('face', 'talk');
    expect(e.getPendingSounds()).toContain('audio/voice/shoes_morning.mp3');
    expect(e.getDialogue()?.voice).toBe('audio/voice/shoes_morning.mp3');
    e.clearPendingSounds();
    e.selectDialogueChoice(0);
    expect(e.getDialogue()).toBeNull();
    expect(e.getFlags().asked).toBe('true');
    expect(e.getPendingSounds()).not.toContain('audio/voice/shoes_morning.mp3');
  });
  it('a prompt with no voice has none', () => {
    const s = adventure();
    delete (s.objects[0].interactions[0].then[0] as { voice?: string }).voice;
    const e = new AdventureEngine(s);
    e.interact('face', 'talk');
    expect(e.getDialogue()?.voice).toBeUndefined();
  });
});

describe('random_message', () => {
  afterEach(() => { vi.restoreAllMocks(); });

  it("says the picked line with that line's voice and the speaker's portrait", () => {
    vi.spyOn(Math, 'random').mockReturnValue(0.1);   // the first line
    const e = new AdventureEngine(adventure());
    e.interact('gossip', 'talk');
    expect(e.getMessages()).toEqual([NEWS[0]]);
    expect(e.getPendingSounds()).toContain('audio/voice/news_0.mp3');
    expect(e.getPortrait(NEWS[0])?.image).toBe('portraits/shoes.png');
  });
  it('a line with no clip is said silently', () => {
    vi.spyOn(Math, 'random').mockReturnValue(0.9);   // the second line: null voice
    const e = new AdventureEngine(adventure());
    e.interact('gossip', 'talk');
    expect(e.getMessages()).toEqual([NEWS[1]]);
    expect(e.getPendingSounds().filter((x) => x.includes('voice/'))).toEqual([]);
  });
});

describe('random_message in a talk (the tier news)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

  it('waits for the spoken choice, then says the news with its voice', () => {
    vi.spyOn(Math, 'random').mockReturnValue(0.9);
    const e = new AdventureEngine(adventure());
    e.interact('tier', 'talk');
    expect(e.getMessages()).toEqual(['"Any news on the tier?"']);
    e.clearPendingSounds();
    e.voiceEnded('audio/voice/ch_news.mp3');
    vi.advanceTimersByTime(600);
    expect(e.getMessages()).toEqual([NEWS[1]]);
    expect(e.getPendingSounds()).toContain('audio/voice/news_1.mp3');
  });
});
