import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** Cutscenes (play_cutscene), message delivery styles and a playable prologue (`mini()`'s `space`), headless. */
function mini(): Adventure {
  return {
    metadata: { id: 't', title: 'T' },
    setting: {
      initial_view: 'ship', ambient_text: '', room_style: { background_color: '', wall_color: '', floor_color: '' },
      cutscenes: { taken: [{ lines: [{ text: 'gone' }] }] },
      prologue: { view: 'space' },
    },
    views: [
      { id: 'ship', background_key: 'ship', objects: [] },
      { id: 'space', background_key: 'space', objects: ['panel'] },
    ],
    objects: [{
      id: 'panel', name: 'Panel', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, initial_state: 'default',
      interactions: [{ verb: 'look', then: [
        { type: 'message', text: 'Control, come in.', voice: 'v/p.mp3', style: 'comms' },
        { type: 'play_cutscene', cutscene: 'taken', wake: true, then: [{ type: 'set_flag', flag: 'taken', value: 'true' }, { type: 'set_view', view: 'ship' }] },
      ] }],
    }],
    items: [],
  } as unknown as Adventure;
}

describe('cutscenes', () => {
  it('play_cutscene waits for the UI; finishing it applies `then` and reports the wake-up', () => {
    const e = new AdventureEngine(mini());
    e.navigateToView('space');
    e.interact('panel', 'look');
    expect(e.getCutscene()).toEqual({ id: 'taken', wake: true });
    expect(e.getFlags().taken).toBeUndefined();
    expect(e.finishCutscene()).toEqual({ wake: true });
    expect(e.getCutscene()).toBeNull();
    expect(e.getFlags().taken).toBe('true');
    expect(e.currentViewId).toBe('ship');
    expect(e.finishCutscene()).toEqual({ wake: false });   // nothing pending
  });

  it('headless runs (autoCutscenes) apply the cutscene at once', () => {
    const e = new AdventureEngine(mini());
    e.autoCutscenes = true;
    e.navigateToView('space');
    e.interact('panel', 'look');
    expect(e.getCutscene()).toBeNull();
    expect(e.currentViewId).toBe('ship');
  });

  it('a message remembers how it is delivered, by text and by voice clip', () => {
    const e = new AdventureEngine(mini());
    e.navigateToView('space');
    e.interact('panel', 'look');
    expect(e.getLineStyle('Control, come in.')).toEqual({ style: 'comms', static: undefined });
    expect(e.getLineStyle('v/p.mp3')?.style).toBe('comms');
    expect(e.getLineStyle('something else')).toBeNull();
  });

  it('a delayed message shows once (it used to be added twice)', async () => {
    const e = new AdventureEngine(mini());
    e.runEffects([{ type: 'delay_then', seconds: 0.01, effects: [{ type: 'message', text: 'later' }] }]);
    await new Promise((r) => setTimeout(r, 40));
    expect(e.getMessages().filter((m) => m === 'later')).toHaveLength(1);
  });

  it('a death can carry its own sound (a path, or a setting.sounds key)', () => {
    const e = new AdventureEngine(mini());
    e.runEffects([{ type: 'game_over', result: 'lose', reason: 'x', sound: 'audio/deaths/fan.mp3' }]);
    expect(e.getGameOverResult()?.sound).toBe('audio/deaths/fan.mp3');
    const f = new AdventureEngine(mini());
    f.runEffects([{ type: 'game_over', result: 'lose', reason: 'x' }]);
    expect(f.getGameOverResult()?.sound).toBeUndefined();
  });

  it('an ending can carry its own picture (image, image_fit) onto the end screen', () => {
    const e = new AdventureEngine(mini());
    e.runEffects([{ type: 'game_over', result: 'win', reason: 'Cocoa.', image: 'closeups/kitchen.webp', image_fit: 'contain' }]);
    expect(e.getGameOverResult()).toMatchObject({ won: true, image: 'closeups/kitchen.webp', imageFit: 'contain' });
    const f = new AdventureEngine(mini());
    f.runEffects([{ type: 'game_over', result: 'lose', reason: 'x', image: 'deaths/fall.webp' }]);
    expect(f.getGameOverResult()?.image).toBe('deaths/fall.webp');
    expect(f.getGameOverResult()?.imageFit).toBeUndefined();
    const g = new AdventureEngine(mini());
    g.runEffects([{ type: 'game_over', result: 'lose', reason: 'x' }]);
    expect(g.getGameOverResult()?.image).toBeUndefined();
  });

  it('setting.narration first_person turns the engine\'s own lines into the hero\'s thoughts', () => {
    const sc = mini();
    expect(new AdventureEngine(sc).narrate("You can't go that way.")).toBe("You can't go that way.");
    sc.setting.narration = 'first_person';
    const e = new AdventureEngine(sc);
    expect(e.narrate("You can't go that way.")).toBe("I can't go that way.");
    expect(e.narrate('Your hand finds only empty air. Nothing catches your eye.')).toBe('My hand finds only empty air. Nothing catches my eye.');
  });

  it('finishing a cutscene cancels anything still timed from before it', async () => {
    const e = new AdventureEngine(mini());
    e.navigateToView('space');
    e.runEffects([{ type: 'delay_then', seconds: 0.02, effects: [{ type: 'set_flag', flag: 'late', value: 'true' }] }]);
    e.interact('panel', 'look');
    e.finishCutscene();
    await new Promise((r) => setTimeout(r, 50));
    expect(e.getFlags().late).toBeUndefined();
  });
});
