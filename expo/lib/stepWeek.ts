import { localDateKey } from '@/lib/stepTally';

/**
 * Pas des 7 jours de la semaine en cours (lundi à dimanche), sans dépendance native (testable).
 * Le lundi suivant, une nouvelle semaine vide remplace la précédente.
 */
export const DAYS_IN_WEEK = 7;

export interface StepWeek {
  /** Date locale du lundi, au format AAAA-MM-JJ. */
  weekStart: string;
  /** Pas par jour, du lundi (0) au dimanche (6). */
  days: number[];
}

/** Rang du jour dans la semaine : lundi = 0, dimanche = 6. */
export function weekdayIndex(date: Date): number {
  return (date.getDay() + 6) % DAYS_IN_WEEK;
}

/** Minuit, heure locale, du jour `index` de la semaine de `now` (7 : lundi suivant). */
export function dayOfWeekStart(now: Date, index: number): Date {
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() - weekdayIndex(now) + index);
}

export function emptyWeek(now: Date): StepWeek {
  return { weekStart: localDateKey(dayOfWeekStart(now, 0)), days: new Array<number>(DAYS_IN_WEEK).fill(0) };
}

/** La semaine donnée si elle est encore en cours, sinon une semaine vide. */
export function currentWeek(week: StepWeek, now: Date): StepWeek {
  return week.weekStart === localDateKey(dayOfWeekStart(now, 0)) ? week : emptyWeek(now);
}

/** Enregistre le total d'un jour. Un total ne baisse jamais ; une date hors de la semaine en cours est ignorée. */
export function recordDay(week: StepWeek, dateKey: string, steps: number, now: Date): StepWeek {
  const base = currentWeek(week, now);
  if (!Number.isFinite(steps) || steps < 0) return base;
  const index = base.days.findIndex((_, i) => localDateKey(dayOfWeekStart(now, i)) === dateKey);
  const total = Math.floor(steps);
  if (index === -1 || total <= base.days[index]) return base;
  return { ...base, days: base.days.map((value, i) => (i === index ? total : value)) };
}

export function weekTotal(week: StepWeek): number {
  return week.days.reduce((sum, value) => sum + value, 0);
}

/** Vérifie qu'une valeur lue dans le stockage a la forme attendue. */
export function parseStoredWeek(value: unknown): StepWeek | null {
  if (!value || typeof value !== 'object') return null;
  const { weekStart, days } = value as Record<string, unknown>;
  if (typeof weekStart !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(weekStart)) return null;
  if (!Array.isArray(days) || days.length !== DAYS_IN_WEEK) return null;
  if (!days.every((n): n is number => typeof n === 'number' && Number.isFinite(n) && n >= 0)) return null;
  return { weekStart, days: days.map(Math.floor) };
}

/** Écriture courte pour le diagramme : 850, 5.2k, 12k. */
export function compactSteps(steps: number): string {
  if (steps < 1000) return String(steps);
  const thousands = Math.floor(steps / 100) / 10;
  return `${thousands >= 10 ? Math.floor(thousands) : thousands}k`;
}
