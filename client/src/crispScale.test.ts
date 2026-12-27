import { describe, expect, it } from 'vitest';
import { crispStep } from './crispScale';

describe('crispStep', () => {
  it('shows a 728 px card at 1x on a big screen and 1/2 on a laptop, never in between', () => {
    expect(crispStep(728, 492, 760, 900)).toBe(1);
    expect(crispStep(728, 492, 486, 600)).toBe(0.5);
    expect(crispStep(728, 492, 700, 900)).toBe(0.5);   // 0.96x would drop columns
  });
  it('lets the picture run past the box by the slack only', () => {
    expect(crispStep(728, 492, 360, 400, 1.08)).toBe(0.5);
    expect(crispStep(728, 492, 360, 400)).toBe(1 / 3);
  });
  it('takes whole multiples for a small file and the smallest step when nothing fits', () => {
    expect(crispStep(100, 50, 350, 400)).toBe(3);
    expect(crispStep(4000, 3000, 10, 10)).toBe(0.25);
    expect(crispStep(0, 10, 100, 100)).toBe(1);
  });
});
