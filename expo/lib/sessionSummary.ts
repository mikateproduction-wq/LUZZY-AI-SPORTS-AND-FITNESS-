import { daysBetween } from '@/lib/plan';

/** XP d'une séance terminée (formule unique, utilisée pour le gain et pour le bilan). */
export function computeSessionXp(durationMinutes: number, calories: number): number {
  return Math.round(durationMinutes * 0.5 + calories * 0.1);
}

export interface SessionComparison {
  /** Numéro de cette séance parmi celles du même exercice (1 = première). */
  sessionNumber: number;
  /** Vrai quand l'historique a atteint sa limite de lecture : le numéro est alors un minimum. */
  truncated: boolean;
  /** Jours depuis la séance précédente du même exercice, null à la première. */
  daysSinceLast: number | null;
}

/** `previous` : dates des séances antérieures du même exercice, de la plus récente à la plus ancienne. */
export function compareWithHistory(
  previous: readonly string[],
  now: Date,
  limit: number
): SessionComparison {
  const toLocalKey = (date: Date): string =>
    `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  const last = previous.length > 0 ? new Date(previous[0]) : null;
  const gap = last && !Number.isNaN(last.getTime()) ? daysBetween(toLocalKey(last), toLocalKey(now)) : null;
  return {
    sessionNumber: previous.length + 1,
    truncated: previous.length >= limit,
    daysSinceLast: gap === null ? null : Math.max(0, gap),
  };
}
