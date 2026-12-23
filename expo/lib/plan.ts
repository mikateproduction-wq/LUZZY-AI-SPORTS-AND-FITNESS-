import type { Exercise, FitnessLevel } from '@/types/fitness';

export const PLAN_LENGTH_DAYS = 7;
export const QUICK_SESSION_MINUTES = 10;
/** Nombre de jours d'écart à partir duquel la reprise est proposée (2 jours pleins sans séance). */
export const RETURN_AFTER_DAYS = 3;
export const DEFAULT_WEEKLY_GOAL = 3;
export const MIN_WEEKLY_GOAL = 1;
export const MAX_WEEKLY_GOAL = 7;

const MS_PER_DAY = 86_400_000;
const RECOVERY_DAYS: readonly number[] = [3, 6];

function dayIndex(dateKey: string): number {
  const time = Date.parse(`${dateKey.slice(0, 10)}T00:00:00Z`);
  return Number.isNaN(time) ? Number.NaN : Math.floor(time / MS_PER_DAY);
}

/** Écart en jours calendaires entre deux clés YYYY-MM-DD (négatif si `to` précède `from`). */
export function daysBetween(fromKey: string, toKey: string): number {
  return dayIndex(toKey) - dayIndex(fromKey);
}

function hashSeed(seed: string): number {
  let hash = 0;
  for (let i = 0; i < seed.length; i++) hash = (hash * 31 + seed.charCodeAt(i)) >>> 0;
  return hash;
}

function allowedForLevel(level: FitnessLevel, exercise: Exercise): boolean {
  if (level === 'beginner') return exercise.difficulty === 'beginner';
  if (level === 'intermediate') return exercise.difficulty !== 'expert';
  return true;
}

export interface PlanDay {
  day: number;
  exercise: Exercise;
}

/** Parcours des 7 premiers jours : déterministe, sans répétition, jours 3 et 6 en récupération active. */
export function buildWeekPlan(level: FitnessLevel, exercises: readonly Exercise[], seed: string): PlanDay[] {
  const pool = exercises.filter((exercise) => allowedForLevel(level, exercise));
  if (pool.length === 0) return [];
  const used = new Set<string>();
  const offset = hashSeed(seed);

  return Array.from({ length: PLAN_LENGTH_DAYS }, (_, index) => {
    const day = index + 1;
    const recovery = RECOVERY_DAYS.includes(day);
    const themed = pool.filter(
      (exercise) => (exercise.category === 'yoga' || exercise.category === 'stretching') === recovery
    );
    const fresh = themed.filter((exercise) => !used.has(exercise.id));
    const candidates = fresh.length > 0 ? fresh : themed.length > 0 ? themed : pool;
    const exercise = candidates[(offset + day * 7) % candidates.length];
    used.add(exercise.id);
    return { day, exercise };
  });
}

/** Numéro du jour du parcours (1 à 7), ou null hors du parcours. */
export function planDayNumber(startKey: string | undefined, todayKey: string): number | null {
  if (!startKey) return null;
  const elapsed = daysBetween(startKey, todayKey);
  if (!Number.isFinite(elapsed) || elapsed < 0 || elapsed >= PLAN_LENGTH_DAYS) return null;
  return elapsed + 1;
}

/** Séance courte de reprise, au niveau du joueur (ou niveau débutant à défaut). */
export function buildQuickSession(
  level: FitnessLevel,
  exercises: readonly Exercise[],
  seed: string,
  maxMinutes: number = QUICK_SESSION_MINUTES
): Exercise | null {
  const short = exercises.filter((exercise) => exercise.duration <= maxMinutes);
  const matching = short.filter((exercise) => allowedForLevel(level, exercise));
  const pool = matching.length > 0 ? matching : short.filter((exercise) => exercise.difficulty === 'beginner');
  if (pool.length === 0) return null;
  return pool[hashSeed(seed) % pool.length];
}

export interface DaySessions {
  dateKey: string;
  exercisesCompleted: number;
}

/** Jours écoulés depuis la dernière séance, ou null si aucune séance connue. */
export function daysSinceLastSession(days: readonly DaySessions[], todayKey: string): number | null {
  let best: number | null = null;
  for (const day of days) {
    if (day.exercisesCompleted <= 0) continue;
    const gap = daysBetween(day.dateKey, todayKey);
    if (gap >= 0 && (best === null || gap < best)) best = gap;
  }
  return best;
}

/** Séances de la semaine calendaire en cours (du lundi à aujourd'hui). */
export function weeklySessionCount(days: readonly DaySessions[], todayKey: string): number {
  const today = dayIndex(todayKey);
  // Le 1er janvier 1970 était un jeudi : +3 ramène le lundi à 0.
  const monday = today - ((today + 3) % 7);
  return days.reduce((total, day) => {
    const index = dayIndex(day.dateKey);
    return index >= monday && index <= today ? total + Math.max(0, day.exercisesCompleted) : total;
  }, 0);
}

export function clampWeeklyGoal(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) return DEFAULT_WEEKLY_GOAL;
  return Math.min(Math.max(Math.round(value), MIN_WEEKLY_GOAL), MAX_WEEKLY_GOAL);
}
