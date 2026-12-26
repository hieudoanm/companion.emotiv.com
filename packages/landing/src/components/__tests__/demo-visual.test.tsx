import { describe, expect, it, vi } from 'vitest';

// jsdom has no canvas 2d context — stub enough of it for the animation loop.
const ctx2d = new Proxy(
  {},
  {
    get: (_t, prop) => {
      if (prop === 'canvas') return null;
      if (prop === 'measureText') return () => ({ width: 10 });
      if (prop === 'createLinearGradient' || prop === 'createRadialGradient') {
        return () => ({ addColorStop: () => {} });
      }
      if (prop === 'getImageData')
        return () => ({ data: new Uint8ClampedArray(4) });
      return typeof prop === 'string' ? () => {} : undefined;
    },
    set: () => true,
  }
);

HTMLCanvasElement.prototype.getContext = function () {
  return ctx2d;
} as never;

import { act, render } from '@testing-library/react';
import DemoVisual from '../demo-visual';

describe('DemoVisual', () => {
  it('runs the animation loop with a mocked canvas', async () => {
    vi.useFakeTimers();
    render(<DemoVisual />);
    await act(async () => {
      vi.advanceTimersByTime(2000);
    });
    // toggle play/pause
    const btn = document.querySelector('button');
    if (btn) {
      btn.click();
      await act(async () => {
        vi.advanceTimersByTime(500);
      });
      btn.click();
      await act(async () => {
        vi.advanceTimersByTime(500);
      });
    }
    vi.useRealTimers();
    expect(document.body.innerHTML.length).toBeGreaterThan(0);
  });
});
