/**
 * screen_feed.power_on: how a dark monitor warms up, as a pure function of the time since it was switched on.
 * A thin bright line grows across the glass, opens into static, the static holds, then the picture fades in over it.
 */
export interface PowerOnLook {
  /** The glow band's width and height as fractions of the glass (the CRT line opening up). */
  bandX: number;
  bandY: number;
  /** How much of the static shows (0-1). */
  staticOpacity: number;
  /** How much of the live picture shows (0-1). */
  picture: number;
}

export const POWER_ON_SECONDS = 1.4;

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

/** The look `elapsed` seconds into a warm-up of `seconds`; null once it is over (the screen is simply on). */
export function powerOnLook(elapsed: number, seconds = POWER_ON_SECONDS): PowerOnLook | null {
  const T = seconds > 0 ? seconds : POWER_ON_SECONDS;
  const f = elapsed / T;
  if (f >= 1) return null;
  if (f < 0) return { bandX: 0, bandY: 0, staticOpacity: 0, picture: 0 };
  // 0-15%: the line grows across; 15-35%: it opens top to bottom; 35-70%: static; 70-100%: the picture fades in
  const bandX = clamp01(f / 0.15);
  const bandY = f < 0.15 ? 0.03 : 0.03 + 0.97 * clamp01((f - 0.15) / 0.2);
  const picture = clamp01((f - 0.7) / 0.3);
  return { bandX, bandY, staticOpacity: 1 - picture, picture };
}
