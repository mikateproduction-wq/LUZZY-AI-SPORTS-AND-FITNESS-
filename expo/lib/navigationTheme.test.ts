import { describe, expect, test } from 'bun:test';

import { TAB_CROSS_FADE } from '@/lib/navigationTheme';

describe('TAB_CROSS_FADE', () => {
  const opacityAt = (progress: number): number => {
    const { inputRange, outputRange } = TAB_CROSS_FADE;
    const i = Math.max(1, inputRange.findIndex((value) => value >= progress));
    const ratio = (progress - inputRange[i - 1]) / (inputRange[i] - inputRange[i - 1]);
    return outputRange[i - 1] + ratio * (outputRange[i] - outputRange[i - 1]);
  };

  test('un des deux onglets est toujours opaque pendant la transition', () => {
    for (let step = 0; step <= 100; step++) {
      const p = step / 100;
      expect(Math.max(opacityAt(p), opacityAt(1 - p))).toBe(1);
      expect(Math.max(opacityAt(-p), opacityAt(1 - p))).toBe(1);
    }
  });

  test('l’onglet affiché est visible et l’onglet quitté est masqué à la fin', () => {
    expect(opacityAt(0)).toBe(1);
    expect(opacityAt(1)).toBe(0);
    expect(opacityAt(-1)).toBe(0);
  });
});
