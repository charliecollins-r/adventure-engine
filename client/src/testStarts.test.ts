import { describe, expect, it } from 'vitest';
import { startHoldsItems, type TestStart } from './testStarts';

const start = (inventory: string[]) => ({ snap: { inventory } as unknown as TestStart['snap'] });

describe('startHoldsItems (round 30: the item tip after a test start)', () => {
  it('a start with items in hand retires the one-time item tip', () => {
    expect(startHoldsItems(start(['machete', 'mirror']))).toBe(true);
  });
  it('a start with empty hands leaves it for the first item found', () => {
    expect(startHoldsItems(start([]))).toBe(false);
    expect(startHoldsItems({ snap: {} as TestStart['snap'] })).toBe(false);
  });
});
