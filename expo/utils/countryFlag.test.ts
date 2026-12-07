import { describe, expect, test } from 'bun:test';

import { countryFlag } from './countryFlag';

describe('countryFlag', () => {
  test('convertit un code ISO en drapeau', () => {
    expect(countryFlag('CD')).toBe('\u{1F1E8}\u{1F1E9}');
    expect(countryFlag('fr')).toBe('\u{1F1EB}\u{1F1F7}');
  });

  test('renvoie une chaîne vide pour un code invalide', () => {
    expect(countryFlag(null)).toBe('');
    expect(countryFlag(undefined)).toBe('');
    expect(countryFlag('')).toBe('');
    expect(countryFlag('C1')).toBe('');
    expect(countryFlag('FRA')).toBe('');
  });
});
