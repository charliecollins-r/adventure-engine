import { describe, expect, it } from 'vitest';
import type { Adventure } from '../engine/types';
import { portraitImages } from './PortraitFrame';

describe('portraitImages', () => {
  it('lists every face an adventure can show, once: speakers, their variants and portraits on lines', () => {
    const adventure = {
      setting: { speakers: { teo: { portrait: 'portraits/teo.png' }, odile: { portrait: { image: 'portraits/odile.png' },
        variants: [{ when: [], portrait: 'portraits/odile_night.png' }] } } },
      objects: [{ id: 'a', interactions: [{ verb: 'talk', then: [{ type: 'message', text: 'Hi', portrait: 'portraits/teo.png' },
        { type: 'show_dialogue', prompt: '?', portrait: { image: 'portraits/sully.png' }, choices: [] }] }] }],
      views: [], phases: [], items: [],
    } as unknown as Adventure;
    expect(portraitImages(adventure).sort()).toEqual(['portraits/odile.png', 'portraits/odile_night.png', 'portraits/sully.png', 'portraits/teo.png']);
  });
});
