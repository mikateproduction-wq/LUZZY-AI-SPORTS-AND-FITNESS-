import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, test } from 'bun:test';

import { EXERCISES } from '@/data/exercises';
import { hexToRgba, monthChart, weekChart, weekdayIndex } from '@/lib/activityChart';
import { displayedXp, parsePending, PENDING_MAX_AGE_MS, secondsSince } from '@/lib/pendingSessions';
import { computeSessionXp } from '@/lib/sessionSummary';
import type { ActivityDayStats } from '@/types/fitness';

const day = (dateKey: string, exerciseMinutes: number): ActivityDayStats => ({
  dateKey,
  exerciseMinutes,
  exercisesCompleted: 1,
  caloriesFromExercises: 0,
  totalCalories: 0,
});
const days = (start: string, count: number): ActivityDayStats[] =>
  Array.from({ length: count }, (_, i) => {
    const d = new Date(`${start}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + i);
    return day(d.toISOString().slice(0, 10), i + 1);
  });

describe('barème XP', () => {
  const sql = readFileSync(
    join(import.meta.dir, '../../supabase/migrations/20261227171217_xp_computed_from_sessions.sql'),
    'utf8'
  );
  const rows = [...sql.matchAll(/\('([a-z0-9]+)', (\d+), (\d+)\)/g)].map((m) => [m[1], Number(m[2]), Number(m[3])]);

  test('le barème Supabase contient exactement les exercices de l’app', () => {
    expect(rows).toEqual(EXERCISES.map((e) => [e.id, e.duration, e.caloriesBurn]));
  });

  test('la formule SQL et celle de l’app donnent la même XP', () => {
    for (const e of EXERCISES) {
      expect(computeSessionXp(e.duration, e.caloriesBurn)).toBe(Math.floor((e.duration * 5 + e.caloriesBurn) / 10 + 0.5));
    }
  });
});

describe('séances en attente', () => {
  const session = { id: 'a', userId: 'u1', exerciseKey: 'b05', xp: 11, completedAt: 1_000_000 };

  test('écarte les entrées abîmées, trop anciennes ou illisibles', () => {
    const raw = JSON.stringify([session, { id: 1 }, null, { ...session, id: 'vieux', completedAt: -PENDING_MAX_AGE_MS }]);
    expect(parsePending(raw, 1_000_000)).toEqual([session]);
    expect(parsePending('{oups', 0)).toEqual([]);
    expect(parsePending('{}', 0)).toEqual([]);
    expect(parsePending(null, 0)).toEqual([]);
  });

  test('n’ajoute que les séances du compte connecté', () => {
    expect(displayedXp(100, [session, { ...session, userId: 'u2' }], 'u1')).toBe(111);
  });

  test('un délai négatif (horloge reculée) vaut zéro', () => {
    expect(secondsSince(5_000, 1_000)).toBe(0);
    expect(secondsSince(1_000, 61_500)).toBe(60);
  });
});

describe('graphiques d’activité', () => {
  const labels = ['L', 'Ma', 'Me', 'J', 'V', 'S', 'D'];

  test('chaque barre porte le nom de son vrai jour', () => {
    expect(weekdayIndex('2026-12-28')).toBe(0);
    expect(weekdayIndex('2026-12-27')).toBe(6);
    // Mercredi 30 décembre 2026 : la fenêtre commence un jeudi.
    expect(weekChart(days('2026-12-24', 7), labels).labels).toEqual(['J', 'V', 'S', 'D', 'L', 'Ma', 'Me']);
  });

  test('le mois couvre les 30 jours sans en perdre un', () => {
    const month = days('2026-11-28', 30);
    const chart = monthChart(month);
    expect(chart.labels).toEqual(['28/11', '3/12', '8/12', '13/12', '18/12', '23/12']);
    expect(chart.values.reduce((a, b) => a + b, 0)).toBe(465);
    expect(monthChart([])).toEqual({ labels: [], values: [] });
  });

  test('la couleur suit le thème', () => {
    expect(hexToRgba('#2D6A4F', 0.5)).toBe('rgba(45, 106, 79, 0.5)');
    expect(hexToRgba('red', 1)).toBe('red');
  });
});
