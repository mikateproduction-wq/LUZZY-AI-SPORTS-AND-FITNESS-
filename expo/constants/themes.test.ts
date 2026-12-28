import { describe, expect, test } from 'bun:test';

import { DEFAULT_THEME, resolveTheme, THEMES } from '@/constants/themes';

const channel = (value: number) => (value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
const luminance = (color: number[]) => 0.2126 * channel(color[0]) + 0.7152 * channel(color[1]) + 0.0722 * channel(color[2]);
const contrast = (a: number[], b: number[]) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
/** Pastille teintée : l'app pose une couleur à 12 % ('20') sur la surface, puis le texte de la même couleur dessus. */
const tint = (color: string, base: string) => rgb(color).map((c, i) => c * (0x20 / 255) + rgb(base)[i] * (1 - 0x20 / 255));

describe('thèmes', () => {
  test('deux thèmes, clair par défaut', () => {
    expect(Object.keys(THEMES)).toEqual(['light', 'dark']);
    expect(DEFAULT_THEME.id).toBe('light');
  });

  for (const { id, colors } of Object.values(THEMES)) {
    const inks = ['text', 'textSecondary', 'primary', 'success', 'warning', 'error', 'steps', 'info', 'gold', 'streak'] as const;
    for (const ink of inks) {
      test(`${id} : ${ink} lisible sur le fond et les cartes (AA)`, () => {
        expect(contrast(rgb(colors[ink]), rgb(colors.background))).toBeGreaterThanOrEqual(4.5);
        expect(contrast(rgb(colors[ink]), rgb(colors.surface))).toBeGreaterThanOrEqual(4.5);
      });
    }
    test(`${id} : texte lisible sur l'orange de la marque (AA)`, () => {
      expect(contrast(rgb(colors.onAccent), rgb(colors.accent))).toBeGreaterThanOrEqual(4.5);
    });
    for (const fill of ['success', 'warning', 'error'] as const) {
      test(`${id} : texte lisible sur l'aplat ${fill} (AA)`, () => {
        expect(contrast(rgb(colors.onStatus), rgb(colors[fill]))).toBeGreaterThanOrEqual(4.5);
      });
    }
    for (const ink of ['primary', 'success', 'warning', 'gold', 'steps'] as const) {
      test(`${id} : ${ink} lisible sur sa pastille teintée (AA)`, () => {
        expect(contrast(rgb(colors[ink]), tint(colors[ink], colors.surface))).toBeGreaterThanOrEqual(4.5);
      });
    }
  }

  test('les anciens thèmes gardent leur ambiance', () => {
    for (const old of ['energetic', 'ocean', 'forest', 'sunset']) expect(resolveTheme(old).id).toBe('light');
    for (const old of ['dark', 'cyber', 'neon', 'matrix', 'midnightPulse', 'auroraGrid']) expect(resolveTheme(old).id).toBe('dark');
    for (const unknown of [null, undefined, '', 'inconnu', 'constructor']) expect(resolveTheme(unknown).id).toBe('light');
  });
});
