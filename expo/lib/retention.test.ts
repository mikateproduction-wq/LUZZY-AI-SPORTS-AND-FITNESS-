import { describe, expect, test } from 'bun:test';

import { NOTIFICATION_COPY, pluralCategory, reminderText } from '@/constants/notificationCopy';
import { EXERCISES } from '@/data/exercises';
import { buildQuickSession, buildWeekPlan, daysSinceLastSession, planDayNumber, weeklySessionCount } from '@/lib/plan';
import { lateReminderId, planReminders, REMINDER_HORIZON_DAYS, reminderId } from '@/lib/reminderPlanner';
import { compareWithHistory, computeSessionXp } from '@/lib/sessionSummary';

const now = new Date(2026, 11, 22, 8, 0);
const base = { now, hour: 18, minute: 0 };

describe('rappels', () => {
  test('série vivante, entraînement à faire', () => {
    const plan = planReminders({ ...base, trainedToday: false, streakDays: 4 });
    expect(plan).toHaveLength(REMINDER_HORIZON_DAYS);
    expect(plan.slice(0, 3).map((r) => r.kind)).toEqual(['streak', 'streak', 'resume']);
    expect(plan[0].days).toBe(4);
  });
  test("aucun rappel le jour déjà entraîné", () => {
    const plan = planReminders({ ...base, trainedToday: true, streakDays: 1 });
    expect(plan[0].date.getDate()).toBe(23);
    expect(plan[0].kind).toBe('streak');
  });
  test('sans série, message de départ', () => {
    expect(planReminders({ ...base, trainedToday: false, streakDays: 0 })[0].kind).toBe('start');
  });
  test("un rappel en retard n'est pas annulé à l'ouverture de l'app", () => {
    const due = new Date(2026, 11, 22, 18, 0);
    const input = { hour: 18, minute: 0, trainedToday: false };
    expect(lateReminderId({ ...input, now: new Date(2026, 11, 22, 18, 20) })).toBe(reminderId(due));
    expect(lateReminderId({ ...input, now: new Date(2026, 11, 22, 17, 59) })).toBeNull();
    expect(lateReminderId({ ...input, now: new Date(2026, 11, 22, 20, 1) })).toBeNull();
    expect(lateReminderId({ ...input, now: new Date(2026, 11, 22, 18, 20), trainedToday: true })).toBeNull();
  });
  test('retard qui passe minuit', () => {
    const now = new Date(2026, 11, 23, 0, 10);
    expect(lateReminderId({ now, hour: 23, minute: 30, trainedToday: false })).toBe('reminder-2026-12-22-2330');
  });
  test('identifiants uniques sur tout le plan', () => {
    const ids = planReminders({ ...base, trainedToday: false, streakDays: 0 }).map((r) => reminderId(r.date));
    expect(new Set(ids).size).toBe(REMINDER_HORIZON_DAYS);
  });
  test('16 langues et pluriels', () => {
    expect(Object.keys(NOTIFICATION_COPY)).toHaveLength(16);
    expect(pluralCategory('ru', 21)).toBe('one');
    expect(pluralCategory('ru', 12)).toBe('many');
    expect(pluralCategory('ar', 5)).toBe('few');
    expect(reminderText('fr', 'streak', 3).body).toContain('3 jours');
  });
});

describe('parcours et bilan', () => {
  test('7 jours sans répétition, au niveau débutant', () => {
    const plan = buildWeekPlan('beginner', EXERCISES, 'user');
    expect(plan).toHaveLength(7);
    expect(new Set(plan.map((d) => d.exercise.id)).size).toBe(7);
    expect(plan.every((d) => d.exercise.difficulty === 'beginner')).toBe(true);
  });
  test('séance courte disponible à chaque niveau', () => {
    for (const level of ['beginner', 'intermediate', 'expert'] as const) {
      expect(buildQuickSession(level, EXERCISES, 'x')!.duration).toBeLessThanOrEqual(10);
    }
  });
  test('jours, semaine et reprise', () => {
    expect(planDayNumber('2026-12-20', '2026-12-22')).toBe(3);
    expect(planDayNumber('2026-12-01', '2026-12-22')).toBeNull();
    const days = [
      { dateKey: '2026-12-20', exercisesCompleted: 2 },
      { dateKey: '2026-12-21', exercisesCompleted: 1 },
    ];
    expect(weeklySessionCount(days, '2026-12-22')).toBe(1);
    expect(daysSinceLastSession(days, '2026-12-24')).toBe(3);
  });
  test('XP et comparaison', () => {
    expect(computeSessionXp(20, 200)).toBe(30);
    expect(compareWithHistory([], now, 50).daysSinceLast).toBeNull();
    expect(compareWithHistory([new Date(2026, 11, 21, 9).toISOString()], now, 50)).toEqual({
      sessionNumber: 2,
      truncated: false,
      daysSinceLast: 1,
    });
  });
});
