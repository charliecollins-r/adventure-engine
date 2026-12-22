import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { BackBar } from './GameView';

// The back bar is its own component so the player can draw it outside the camera moves (enter_camera, camera_zoom,
// camera_drift): inside them it was scaled with the picture (round 18, Follow the Water's "Climb down").
describe('BackBar', () => {
  it('draws the view\'s back label as one fixed, clickable bar', () => {
    const html = renderToStaticMarkup(createElement(BackBar, { label: 'Climb down' }));
    expect(html).toContain('data-back-bar');
    expect(html).toContain('Climb down');
    expect(html).toContain('position:absolute');
    expect(html).not.toContain('transform');
  });
});
