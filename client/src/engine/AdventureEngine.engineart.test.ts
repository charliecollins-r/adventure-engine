import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { fractionAtX, lineRoute, linePath, loadedPoint, restPoint } from './lines';
import { placeWearable } from './wearables';
import type { ObjectLine, Adventure, SpriteSet, WearableOverlay } from './types';

/**
 * Engine features that replace baked art: sprite.glow (a pulse), object.line + traverse.along (a rope that sinks under
 * him), view.foreground (painted scenery in front of sprites) and wearables that follow a sprite set's anchors.
 */
const box = { position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true };
const LINE: ObjectLine = { from: [100, 500], to: [300, 400], sag: 20, dip: 18 };
const adventure = () => ({
  schema_version: '1.0', metadata: { id: 'art', title: 'Art' }, setting: { initial_view: 'room' },
  flags: { armed: 'false', open: 'false' }, items: [],
  character: { frame_width: 100, frame_height: 200, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1 } } },
  views: [{
    id: 'room', background_key: 'r', background_file: 'r.png', objects: ['button', 'rope'],
    character: { x: 90, y: 600 },
    walk_area: { floor: [[0, 550], [960, 550], [960, 720], [0, 720]] },
    foreground: [{ polygon: [[10, 10], [50, 10], [50, 20]], baseline: 300 }, { polygon: [[0, 0], [5, 0], [5, 5]], when: [{ type: 'flag_is', flag: 'open' }] }],
  }],
  objects: [
    { ...box, id: 'button', name: 'Button', description: '', interactions: [],
      sprite: { file: 'b.png', frame_width: 10, frame_height: 10, columns: 1, rows: 1, frame_rate: 0, scale: 1,
        glow: { color: [255, 0, 0], when: [{ type: 'flag_is', flag: 'armed' }] } } },
    { ...box, id: 'rope', name: 'Rope', description: '', line: LINE, interactions: [
      { verb: 'hand', when: [], then: [{ type: 'traverse', along: 'rope', grip: 24, seconds: 2, sprite_set: 'idle',
        get_on: [[80, 520]], get_off: [[320, 380]], at: { x: 320, y: 450, facing: 'right' } }] }] },
  ],
}) as unknown as Adventure;

afterEach(() => { vi.useRealTimers(); });

describe('object.line geometry', () => {
  it('hangs `sag` below the chord at its middle and passes through both ends', () => {
    expect(restPoint(LINE, 0)).toEqual([100, 500]);
    expect(restPoint(LINE, 1)).toEqual([300, 400]);
    const [x, y] = restPoint(LINE, 0.5);
    expect(x).toBeCloseTo(200);
    expect(y).toBeCloseTo(450 + 20);
  });
  it('sinks most in the middle under his weight and not at all at the ends', () => {
    expect(loadedPoint(LINE, 0)[1]).toBeCloseTo(500);
    expect(loadedPoint(LINE, 0.5)[1] - restPoint(LINE, 0.5)[1]).toBeCloseTo(18);
    expect(fractionAtX(LINE, 200)).toBeCloseTo(0.5, 1);
  });
  it('a route runs from the end nearer him, `grip` above the loaded line', () => {
    const fwd = lineRoute(LINE, { x: 90, y: 600 }, 24);
    expect(fwd[0]).toEqual([100, 476]);
    expect(fwd[fwd.length - 1]).toEqual([300, 376]);
    const back = lineRoute(LINE, { x: 320, y: 420 }, 0);
    expect(back[0]).toEqual([300, 400]);
  });
  it('draws one curve at rest and two meeting under him when loaded', () => {
    expect(linePath(LINE, 1, 0.75).match(/Q/g)?.length).toBe(1);
    expect(linePath(LINE, 1, 0.75, 0.5).match(/Q/g)?.length).toBe(2);
  });
});

describe('traverse.along', () => {
  it('carries him over the line with get_on/get_off, ends at `at`, and the line is loaded until the route ends', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.interact('rope', 'hand');
    const t = e.takeTraverse()!;
    expect(t.along).toBe('rope');
    expect(t.path[0]).toEqual({ x: 80, y: 520 });
    expect(t.path[1]).toEqual({ x: 100, y: 476 });
    expect(t.path[t.path.length - 1]).toEqual({ x: 320, y: 380 });
    expect(e.getCharacterPlacement()).toMatchObject({ x: 320, y: 450 });
    expect(e.getLineRider()).toBe('rope');
    vi.advanceTimersByTime(2100);
    expect(e.getLineRider()).toBeNull();
  });
  it('crossing back starts at the far end', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.runEffects([{ type: 'set_character', x: 310, y: 420 }]);
    e.interact('rope', 'hand');
    const t = e.takeTraverse()!;
    expect(t.path[1]).toEqual({ x: 300, y: 376 });
  });
});

describe('traverse.fade_out', () => {
  it('hands the player the fade (presentation only) and still hides him at the end with hide_at_end', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'traverse', path: [[90, 600], [90, 560]], seconds: 1, fade_out: 0.5, hide_at_end: true }]);
    const t = e.takeTraverse()!;
    expect(t.fade_out).toBe(0.5);
    expect(e.isHiding()).toBe(false);
    vi.advanceTimersByTime(1100);
    expect(e.isHiding()).toBe(true);
  });
  it('leaves it off a route that has none', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'traverse', path: [[90, 600], [90, 560]], seconds: 1 }]);
    expect(e.takeTraverse()!.fade_out).toBeUndefined();
  });
});

describe('sprite.glow and view.foreground follow their conditions', () => {
  it('glows only while `when` holds', () => {
    const e = new AdventureEngine(adventure());
    const button = e.getAdventure().objects.find((o) => o.id === 'button')!;
    expect(e.isGlowing(button)).toBe(false);
    e.runEffects([{ type: 'set_flag', flag: 'armed', value: 'true' }]);
    expect(e.isGlowing(button)).toBe(true);
  });
  it('lists the masks whose `when` holds', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getForeground().map((m) => m.baseline)).toEqual([300]);
    e.runEffects([{ type: 'set_flag', flag: 'open', value: 'true' }]);
    expect(e.getForeground()).toHaveLength(2);
  });
});

describe('wearables follow the body', () => {
  const set: SpriteSet = { file: 'w.png', columns: 2, rows: 2, directions: ['right', 'up'],
    anchors: { head: [[[50, 20], [52, 24]], [[50, 22], [50, 22]]] } };
  const helmet: WearableOverlay = { slot: 'head', sprite_file: 'h.png', frame_width: 40, frame_height: 30, anchor: 'head', pivot: [20, 10],
    back: { sprite_file: 'hb.png', frame_width: 30, frame_height: 30, pivot: [15, 5] } };
  const at = { row: 0, column: 1, facing: 'right', mirrored: false, frameLeft: 1000, frameTop: 2000, frameWidth: 100, scale: 0.5 };
  it("puts the pivot on this frame's anchor", () => {
    expect(placeWearable(helmet, set, at)).toEqual({ file: 'h.png', left: 1000 + 26 - 10, top: 2000 + 12 - 5, width: 20, height: 15, mirrored: false });
  });
  it('mirrors the point and the pivot when the frame is mirrored', () => {
    const b = placeWearable(helmet, set, { ...at, mirrored: true })!;
    expect(b.left).toBe(1000 + (100 - 52) * 0.5 - (40 - 20) * 0.5);
  });
  it('uses the side picture facing left or right, mirrored for left', () => {
    const torch = { ...helmet, side: { sprite_file: 'hs.png', frame_width: 30, frame_height: 10 } };
    expect(placeWearable(torch, set, { ...at, facing: 'right' })!.file).toBe('hs.png');
    const l = placeWearable(torch, set, { ...at, facing: 'left', mirrored: true })!;
    expect(l).toMatchObject({ file: 'hs.png', mirrored: true, width: 15 });
    expect(placeWearable(torch, set, { ...at, facing: 'down' })!.file).toBe('h.png');   // facing down: the front picture
  });
  it('uses the back picture facing up', () => {
    const b = placeWearable(helmet, set, { ...at, row: 1, facing: 'up' })!;
    expect(b.file).toBe('hb.png');
    expect(b.top).toBe(2000 + 11 - 2.5);
  });
  it('is not drawn in a set without the point (and no fixed offset)', () => {
    expect(placeWearable(helmet, { file: 'p.png', columns: 1, rows: 1 }, at)).toBeNull();
    expect(placeWearable({ ...helmet, offset_x: 4, offset_y: 6 }, { file: 'p.png', columns: 1, rows: 1 }, at)).toMatchObject({ left: 1002, top: 2003 });
  });
});

describe('isBusy: the game has come to rest', () => {
  it('is busy while a line is read, a delay or a traverse is pending, and idle after', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    expect(e.isBusy()).toBe(false);
    e.runEffects([{ type: 'delay_then', seconds: 2, effects: [{ type: 'set_flag', flag: 'armed', value: 'true' }] }]);
    expect(e.isBusy()).toBe(true);
    vi.advanceTimersByTime(2100);
    expect(e.getFlags().armed).toBe('true');
    expect(e.isBusy()).toBe(false);
    e.runEffects([{ type: 'message', text: 'A line long enough to take a moment to read out loud.' }]);
    expect(e.isBusy()).toBe(true);
    expect(e.isBusy({ lines: false })).toBe(false);
    vi.advanceTimersByTime(20000);
    expect(e.isBusy()).toBe(false);
    e.interact('rope', 'hand');
    expect(e.isBusy({ lines: false })).toBe(true);   // the UI hasn't taken the route, and he is on the line
    e.takeTraverse();
    vi.advanceTimersByTime(2100);
    expect(e.isBusy({ lines: false })).toBe(false);
  });
  it('is busy while a cutscene waits for the UI, and idle once it has played', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'play_cutscene', cutscene: 'glimpse', then: [{ type: 'set_flag', flag: 'open', value: 'true' }] }]);
    expect(e.getCutscene()?.id).toBe('glimpse');
    expect(e.isBusy({ lines: false })).toBe(true);
    e.finishCutscene();
    expect(e.getFlags().open).toBe('true');
    expect(e.isBusy({ lines: false })).toBe(false);
  });
  it('counts a sequence beat waiting for a voice (after_voice, at_voice) even without the words', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: 'One.', voice: 'a.mp3' }] },
      { after_voice: true, effects: [{ type: 'message', text: 'Two.', voice: 'b.mp3' }] },
      { at_voice: 0.5, effects: [{ type: 'set_flag', flag: 'open', value: 'true' }] }] }]);
    expect(e.isBusy()).toBe(true);
    expect(e.isBusy({ lines: false })).toBe(true);   // the second beat waits for clip a
    e.voiceEnded('a.mp3');
    expect(e.isBusy({ lines: false })).toBe(true);   // the mark half a second into clip b
    e.voiceStarted('b.mp3');
    vi.advanceTimersByTime(600);
    expect(e.getFlags().open).toBe('true');
    expect(e.isBusy({ lines: false })).toBe(false);
    e.voiceEnded('b.mp3');
    vi.advanceTimersByTime(20000);
    expect(e.isBusy()).toBe(false);
  });
  it('counts sequence beats that are still to come', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'sequence', beats: [{ effects: [] }, { wait: 1.5, effects: [{ type: 'set_flag', flag: 'open', value: 'true' }] }] }]);
    expect(e.isBusy({ lines: false })).toBe(true);
    vi.advanceTimersByTime(1600);
    expect(e.getFlags().open).toBe('true');
    expect(e.isBusy({ lines: false })).toBe(false);
  });
});
