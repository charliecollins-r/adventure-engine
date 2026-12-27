/**
 * Crisp sizes for a pixel-art picture shown in the UI (a puzzle widget's reference card): a picture drawn at any
 * size between whole steps loses or doubles columns of its pixels (the Marguerite's Morse card lost the "C" of CODE
 * at 0.49x, polish round 8). The allowed sizes are whole multiples of the file (1x, 2x, 3x …) and whole fractions
 * of it (1/2, 1/3, 1/4): a card saved at 2x its game pixels is exact at 1/2.
 */
export const CRISP_STEPS = [8, 7, 6, 5, 4, 3, 2, 1, 1 / 2, 1 / 3, 1 / 4] as const;

/** The largest crisp step whose width and height (in device pixels) fit `maxW` x `maxH`; the smallest step if none
 *  fits. `slack` lets the picture run a hair past the box (1.08: 364 px in a 360 px box). */
export function crispStep(naturalW: number, naturalH: number, maxW: number, maxH: number, slack = 1): number {
  if (!(naturalW > 0) || !(naturalH > 0)) return 1;
  for (const s of CRISP_STEPS) if (naturalW * s <= maxW * slack && naturalH * s <= maxH * slack) return s;
  return CRISP_STEPS[CRISP_STEPS.length - 1];
}
