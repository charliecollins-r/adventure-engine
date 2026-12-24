import { describe, expect, it, vi } from 'vitest';
import { keySkip } from './keySkip';

describe('keySkip', () => {
  it('alone: skips on this screen', () => {
    const local = vi.fn(() => true);
    expect(keySkip(true, null, local)).toBe(true);
    expect(local).toHaveBeenCalledOnce();
  });
  it('in co-op: asks the host to skip, never skips this screen alone', () => {
    const local = vi.fn(() => true);
    const send = vi.fn();
    expect(keySkip(true, send, local)).toBe(true);
    expect(send).toHaveBeenCalledOnce();
    expect(local).not.toHaveBeenCalled();
  });
  it('in co-op with nothing said: the key is left alone', () => {
    const local = vi.fn(() => true);
    const send = vi.fn();
    expect(keySkip(false, send, local)).toBe(false);
    expect(send).not.toHaveBeenCalled();
    expect(local).not.toHaveBeenCalled();
  });
});
