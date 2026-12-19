import { describe, expect, test } from 'bun:test';

import { clampProgress, confettiPieces, isoWeekId, rankIncreased } from './motion';

const ORDER = ['bronze', 'silver', 'gold', 'diamond'] as const;

describe('confettiPieces', () => {
  test('produit le nombre demandé de pièces avec des angles uniques et déterministes', () => {
    const pieces = confettiPieces(18);
    expect(pieces).toHaveLength(18);
    expect(confettiPieces(18)).toEqual(pieces);
    expect(new Set(pieces.map((p) => p.color)).size).toBeGreaterThan(1);
  });

  test('gère un compte nul', () => {
    expect(confettiPieces(0)).toEqual([]);
  });
});

describe('rankIncreased', () => {
  test('détecte une montée de rang', () => {
    expect(rankIncreased('silver', 'gold', ORDER)).toBe(true);
  });

  test('ignore une descente, une égalité ou une première visite', () => {
    expect(rankIncreased('gold', 'silver', ORDER)).toBe(false);
    expect(rankIncreased('gold', 'gold', ORDER)).toBe(false);
    expect(rankIncreased(null, 'gold', ORDER)).toBe(false);
  });

  test('ignore un rang inconnu', () => {
    expect(rankIncreased('unknown', 'gold', ORDER)).toBe(false);
  });
});

describe('clampProgress', () => {
  test('borne la valeur entre 0 et 1 et neutralise les valeurs non finies', () => {
    expect(clampProgress(-0.2)).toBe(0);
    expect(clampProgress(1.4)).toBe(1);
    expect(clampProgress(0.5)).toBe(0.5);
    expect(clampProgress(Number.NaN)).toBe(0);
    expect(clampProgress(Number.POSITIVE_INFINITY)).toBe(0);
  });
});

describe('isoWeekId', () => {
  test('calcule la semaine ISO, y compris en début et fin d\'année', () => {
    expect(isoWeekId(new Date(2026, 0, 1))).toBe('2026-W01');
    expect(isoWeekId(new Date(2026, 11, 31))).toBe('2026-W53');
    expect(isoWeekId(new Date(2027, 0, 1))).toBe('2026-W53');
    expect(isoWeekId(new Date(2026, 5, 15))).toBe('2026-W25');
  });

  test('deux jours d\'une même semaine ont le même identifiant', () => {
    expect(isoWeekId(new Date(2026, 5, 15))).toBe(isoWeekId(new Date(2026, 5, 19)));
    expect(isoWeekId(new Date(2026, 5, 15))).not.toBe(isoWeekId(new Date(2026, 5, 22)));
  });
});
