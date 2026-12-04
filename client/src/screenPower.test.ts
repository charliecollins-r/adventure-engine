import { describe, expect, it } from 'vitest';
import { powerOnLook, POWER_ON_SECONDS } from './screenPower';

describe('screen_feed.power_on', () => {
  it('starts as a dark screen with a growing line and no picture', () => {
    const at0 = powerOnLook(0, 1)!;
    expect(at0.bandX).toBe(0);
    expect(at0.picture).toBe(0);
    const line = powerOnLook(0.1, 1)!;
    expect(line.bandX).toBeGreaterThan(0.5);
    expect(line.bandY).toBeLessThan(0.1);   // still a thin line
  });

  it('opens into full static before the picture shows', () => {
    const snow = powerOnLook(0.5, 1)!;
    expect(snow.bandX).toBe(1);
    expect(snow.bandY).toBe(1);
    expect(snow.staticOpacity).toBe(1);
    expect(snow.picture).toBe(0);
  });

  it('fades the picture in over the static, then is simply on', () => {
    const fading = powerOnLook(0.85, 1)!;
    expect(fading.picture).toBeGreaterThan(0.4);
    expect(fading.picture).toBeLessThan(0.6);
    expect(fading.staticOpacity + fading.picture).toBeCloseTo(1);
    expect(powerOnLook(1, 1)).toBeNull();
    expect(powerOnLook(5, 1)).toBeNull();
  });

  it('uses the default length when none (or nonsense) is given', () => {
    expect(powerOnLook(POWER_ON_SECONDS - 0.01)).not.toBeNull();
    expect(powerOnLook(POWER_ON_SECONDS)).toBeNull();
    expect(powerOnLook(POWER_ON_SECONDS, 0)).toBeNull();
  });
});
