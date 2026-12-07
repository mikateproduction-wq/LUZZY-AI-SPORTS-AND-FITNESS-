import { describe, expect, test } from 'bun:test';

import { ensureMinTouchTarget, touchHitSlop } from '@/lib/a11y';

describe('ensureMinTouchTarget', () => {
  test('renvoie 44 pour une taille inférieure au minimum', () => {
    expect(ensureMinTouchTarget(20)).toBe(44);
    expect(ensureMinTouchTarget(30)).toBe(44);
    expect(ensureMinTouchTarget(43)).toBe(44);
  });

  test('conserve une taille déjà suffisante', () => {
    expect(ensureMinTouchTarget(44)).toBe(44);
    expect(ensureMinTouchTarget(64)).toBe(64);
  });
});

describe('touchHitSlop', () => {
  test('complète un élément de 30 dp jusqu à 48 dp de chaque côté', () => {
    const slop = touchHitSlop(30);
    expect(slop).toEqual({ top: 9, bottom: 9, left: 9, right: 9 });
    expect(30 + slop.left + slop.right).toBe(48);
    expect(30 + slop.top + slop.bottom).toBe(48);
  });

  test('ne retire jamais de marge à une cible déjà assez grande', () => {
    expect(touchHitSlop(48)).toEqual({ top: 0, bottom: 0, left: 0, right: 0 });
    expect(touchHitSlop(64)).toEqual({ top: 0, bottom: 0, left: 0, right: 0 });
  });
});
