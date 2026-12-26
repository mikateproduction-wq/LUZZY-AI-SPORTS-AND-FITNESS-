import { describe, expect, test } from 'bun:test';

import { compactSteps, currentWeek, emptyWeek, parseStoredWeek, recordDay, weekTotal } from '@/lib/stepWeek';

// Lundi 21 au dimanche 27 décembre 2026.
const SATURDAY = new Date(2026, 11, 26, 6, 30);
const SUNDAY_NIGHT = new Date(2026, 11, 27, 23, 59);
const NEXT_MONDAY = new Date(2026, 11, 28, 0, 1);

describe('semaine de pas', () => {
  test('commence le lundi', () => {
    expect(emptyWeek(SATURDAY).weekStart).toBe('2026-12-21');
    expect(emptyWeek(SUNDAY_NIGHT).weekStart).toBe('2026-12-21');
    expect(emptyWeek(NEXT_MONDAY).weekStart).toBe('2026-12-28');
  });

  test('range chaque total au bon jour et ne le fait jamais baisser', () => {
    let week = recordDay(emptyWeek(SATURDAY), '2026-12-21', 4000, SATURDAY);
    week = recordDay(week, '2026-12-26', 1200, SATURDAY);
    week = recordDay(week, '2026-12-26', 900, SATURDAY);
    expect(week.days).toEqual([4000, 0, 0, 0, 0, 1200, 0]);
    expect(weekTotal(week)).toBe(5200);
  });

  test('conserve les 7 jours jusqu’au dimanche soir puis revient à zéro le lundi', () => {
    const week = recordDay(emptyWeek(SATURDAY), '2026-12-22', 7000, SATURDAY);
    expect(currentWeek(week, SUNDAY_NIGHT)).toBe(week);
    expect(weekTotal(currentWeek(week, NEXT_MONDAY))).toBe(0);
  });

  test('ignore une date hors semaine et un total invalide', () => {
    const week = emptyWeek(SATURDAY);
    expect(recordDay(week, '2026-12-20', 5000, SATURDAY)).toBe(week);
    expect(recordDay(week, '2026-12-26', Number.NaN, SATURDAY)).toBe(week);
  });

  test('refuse un stockage abîmé', () => {
    expect(parseStoredWeek({ weekStart: '2026-12-21', days: [1, 2, 3, 4, 5, 6, 7] })?.days[6]).toBe(7);
    expect(parseStoredWeek({ weekStart: '2026-12-21', days: [1, 2] })).toBeNull();
    expect(parseStoredWeek({ weekStart: 'x', days: [0, 0, 0, 0, 0, 0, 0] })).toBeNull();
    expect(parseStoredWeek({ weekStart: '2026-12-21', days: [0, 0, 0, -1, 0, 0, 0] })).toBeNull();
    expect(parseStoredWeek(null)).toBeNull();
  });

  test('écriture courte', () => {
    expect([0, 850, 1000, 5290, 9999, 12_345].map(compactSteps)).toEqual(['0', '850', '1k', '5.2k', '9.9k', '12k']);
  });
});
