import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { currentMusic } from './music';
import type { Adventure } from './types';

const adventure = (setting: Record<string, unknown>) => ({
  schema_version: '1.0', metadata: { id: 'm', title: 'M' }, setting: { initial_view: 'a', music: 'audio/theme.mp3', ...setting },
  flags: {}, items: [], objects: [],
  views: [{ id: 'a', background_key: 'a', objects: [] }, { id: 'quiet', background_key: 'q', objects: [], music: null },
    { id: 'own', background_key: 'o', objects: [], music: 'audio/own.mp3' }],
}) as unknown as Adventure;

describe('setting.music_when', () => {
  it('absent: the music always plays', () => {
    expect(currentMusic(new AdventureEngine(adventure({})))).toBe('audio/theme.mp3');
  });
  it('plays only while the conditions hold', () => {
    const e = new AdventureEngine(adventure({ music_when: [{ type: 'flag_is', flag: 'lid_open', value: 'true' }] }));
    expect(currentMusic(e)).toBeNull();
    e.runEffects([{ type: 'set_flag', flag: 'lid_open', value: 'true' }]);
    expect(currentMusic(e)).toBe('audio/theme.mp3');
    e.runEffects([{ type: 'set_flag', flag: 'lid_open', value: 'false' }]);
    expect(currentMusic(e)).toBeNull();
  });
  it("a view's own music still wins", () => {
    const e = new AdventureEngine(adventure({ music_when: [{ type: 'flag_is', flag: 'never', value: 'true' }] }));
    e.navigateToView('own');
    expect(currentMusic(e)).toBe('audio/own.mp3');
    e.navigateToView('quiet');
    expect(currentMusic(e)).toBeNull();
  });
});

describe('setting.music_variants', () => {
  const alarm = { when: [{ type: 'flag_is', flag: 'alarm' }, { type: 'any_of', conditions: [{ type: 'view_is', view: 'a' }, { type: 'view_is', view: 'own' }] }], music: 'audio/alarm.mp3' };
  it('the first variant that holds plays over the setting and a view’s own music', () => {
    const e = new AdventureEngine(adventure({ music_variants: [alarm] }));
    expect(currentMusic(e)).toBe('audio/theme.mp3');
    e.runEffects([{ type: 'set_flag', flag: 'alarm', value: 'true' }]);
    expect(currentMusic(e)).toBe('audio/alarm.mp3');
    e.navigateToView('own');
    expect(currentMusic(e)).toBe('audio/alarm.mp3');
  });
  it('none holds: the room decides again', () => {
    const e = new AdventureEngine(adventure({ music_variants: [alarm] }));
    e.runEffects([{ type: 'set_flag', flag: 'alarm', value: 'true' }]);
    e.navigateToView('quiet');
    expect(currentMusic(e)).toBeNull();
  });
});
