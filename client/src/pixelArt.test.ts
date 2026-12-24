import { describe, expect, it } from 'vitest';
import { closeupPixelWidth, pixelPushZoom } from './pixelArt';

describe('closeupPixelWidth', () => {
  const pa = { width: 480, height: 270 };
  it('is null for a painted game', () => {
    expect(closeupPixelWidth(undefined, 1920, 1080, 1)).toBeNull();
  });
  it('is a whole number of device pixels per game pixel', () => {
    expect(closeupPixelWidth(pa, 1920, 1080, 1)).toBe(960);     // 1100 cap: two per game pixel
    expect(closeupPixelWidth(pa, 1280, 720, 1)).toBe(960);      // 75% of 1280
    expect(closeupPixelWidth(pa, 1366, 657, 1)).toBe(480);      // 80% of 657 tall allows 934 wide: one per game pixel
    expect(closeupPixelWidth(pa, 1440, 900, 2)).toBe(960);      // 1080 CSS px allowed, 2160 device: four per game pixel
  });
  it('never goes under one device pixel per game pixel', () => {
    expect(closeupPixelWidth(pa, 400, 300, 1)).toBe(480);
  });
});

describe('pixelPushZoom', () => {
  it('lands a push of 2x or more on a whole number', () => {
    expect(pixelPushZoom(2.4)).toBe(2);
    expect(pixelPushZoom(2.2)).toBe(2);
    expect(pixelPushZoom(2.6)).toBe(3);
    expect(pixelPushZoom(3)).toBe(3);
  });
  it('leaves a gentle push under 2x as written', () => {
    expect(pixelPushZoom(1.25)).toBe(1.25);
    expect(pixelPushZoom(1.7)).toBe(1.7);
  });
});
