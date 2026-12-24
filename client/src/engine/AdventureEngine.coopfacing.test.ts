import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { stateHash } from '../coop/stateHash';
import type { Adventure } from './types';

// character.talk_facing "camera" in co-op: whether a timed line of his waits its turn hangs on each screen's own voice
// (local presentation), so the host may say it after his pose has ended while a guest says it during the pose. The
// turn it brings must land at the host's moment on every screen, or the two end facing different ways (Blackmarsh,
// the Marguerite and Halfmoon: "down" vs "right" after a line over a pose, the guest taking the host's state).

const V1 = 'audio/voice/v1.mp3';
function adventure(then: unknown[] = [{ type: 'set_character', facing: 'up' }]): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'coop-facing', title: 'Facing' }, setting: { initial_view: 'room' },
    character: { name: 'Nell', talk_facing: 'camera', sprite_sets: {
      idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'], talk: 'talk' },
      talk: { file: 't.png', columns: 4, rows: 1, directions: ['down'] },
      kneel: { file: 'k.png', columns: 1, frame_rate: 0, directions: ['right'] },
    } },
    flags: {}, items: [],
    views: [{ id: 'room', background_key: 'room', objects: ['heap', 'bunk'], character: { x: 300, y: 600, facing: 'right', sprite_set: 'idle' } }],
    objects: [{
      id: 'bunk', name: 'bunk', description: '', position: { x: 50, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true, interactions: [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A bunk.', speaker: 'Tito' }] }],
    }, {
      id: 'heap', name: 'heap', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true,
      interactions: [{ verb: 'hand', when: [], then: [
        { type: 'message', text: 'Mind the ants.', voice: V1, speaker: 'Tito' },
        { type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 3.5 }], then },
        { type: 'delay_then', seconds: 2.5, effects: [{ type: 'message', text: 'I heap the crumbs.' }] },
      ] }],
    }],
  } as unknown as Adventure;
}

describe('co-op: talk_facing turns land at the host\'s moment', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a line the guest says during the pose and the host after it leaves both facing the same way', () => {
    const host = new AdventureEngine(adventure()), guest = new AdventureEngine(adventure());
    const beats: { id: string; v: number }[] = [];
    host.setTiming('lead', (id, v) => beats.push({ id, v }));
    guest.setTiming('follow');
    const deliver = () => { for (const b of beats.splice(0)) guest.hostRan(b.id, b.v); };
    for (const e of [host, guest]) {
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      e.withGateScope('c1', () => e.interact('heap', 'hand'));
    }
    host.voiceStarted(V1);                         // the host's clip runs long …
    guest.voiceStarted(V1); guest.voiceEnded(V1);  // … the guest's ends at once
    vi.advanceTimersByTime(2600); deliver();       // the delay: the host queues its line, the guest says it in the pose
    expect(host.getQueuedLines()).toEqual(['I heap the crumbs.']);
    vi.advanceTimersByTime(1000); deliver();       // the pose ends on both
    host.voiceEnded(V1);                           // the host says the line now, after the pose
    vi.advanceTimersByTime(2000); deliver();
    vi.advanceTimersByTime(5000); deliver();
    expect(host.getQueuedLines()).toEqual([]);
    expect(guest.getCharacterPlacement()?.facing).toBe(host.getCharacterPlacement()?.facing);
    expect(stateHash(guest.snapshot())).toBe(stateHash(host.snapshot()));
  });

  it('a line the guest says during the pose and the host only after the next command turns both at the host\'s moment', () => {
    const host = new AdventureEngine(adventure([])), guest = new AdventureEngine(adventure([]));
    const beats: { id: string; v: number }[] = [];
    host.setTiming('lead', (id, v) => beats.push({ id, v }));
    guest.setTiming('follow');
    const deliver = () => { for (const b of beats.splice(0)) guest.hostRan(b.id, b.v); };
    for (const e of [host, guest]) {
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      e.withGateScope('c1', () => e.interact('heap', 'hand'));
    }
    host.voiceStarted(V1);
    guest.voiceStarted(V1); guest.voiceEnded(V1);
    vi.advanceTimersByTime(2600); deliver();
    vi.advanceTimersByTime(1000); deliver();       // the pose ends; the host's line still waits for its voice
    for (const e of [host, guest]) e.withGateScope('c2', () => { e.cutTalk(); e.interact('bunk', 'look'); });
    expect(guest.getCharacterPlacement()?.facing).toBe('right');   // said here in the pose: no turn of its own yet
    host.voiceEnded(V1);
    vi.advanceTimersByTime(5000); deliver();
    expect(host.getCharacterPlacement()?.facing).toBe('down');     // the host says it now, side-on art has no mouth
    expect(guest.getCharacterPlacement()?.facing).toBe('down');
    expect(stateHash(guest.snapshot())).toBe(stateHash(host.snapshot()));
  });

  it('alone, he still says it over the pose and turns to us once the pose ends, before its then', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
    e.interact('heap', 'hand');
    e.voiceStarted(V1); e.voiceEnded(V1);
    vi.advanceTimersByTime(2600);
    expect(e.getCharacterPlacement()?.facing).toBe('right');   // the deed plays side-on
    vi.advanceTimersByTime(1000);
    expect(e.getCharacterPlacement()?.facing).toBe('up');      // she turned to us, then the pose's `then` turned her
  });
});
